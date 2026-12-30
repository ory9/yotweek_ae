"""Yotweek: collect feeds, show them on the site, then share them to WhatsApp and Facebook."""
import base64, html, json, logging, os, re, sqlite3, sys, threading, time
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from http.server import ThreadingHTTPServer
from pathlib import Path

import requests

from art import motif_for
from content import card_png, explain, label_for
from guides import GUIDES
from web import Site
from errors import Fatal, PostFailed, PostUncertain
from facebook import FacebookPage, Throttled

ROOT = Path(__file__).parent
UAE = timezone(timedelta(hours=4))
SLOTS = (8, 12, 16, 18, 22)  # UAE hours, each open for one hour
UAE_SLOT = 12                # the others rotate through the AI topics
log = logging.getLogger("yotweek")
paused: dict = {}


def env(name, default=""):
    return (os.getenv(name) or default).strip()


def database():
    path = Path(env("STATE_DB", str(ROOT / "yotweek.db")))
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=30)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("""CREATE TABLE IF NOT EXISTS items (id INTEGER PRIMARY KEY, url TEXT UNIQUE, title TEXT,
        excerpt TEXT, source TEXT, category TEXT, added TEXT, hidden INTEGER DEFAULT 0,
        whatsapp TEXT DEFAULT '', facebook TEXT DEFAULT '')""")
    have = {r["name"] for r in db.execute("PRAGMA table_info(items)")}
    for column in ("topic", "headline", "simple", "why", "body", "published", "sector"):
        if column not in have:
            db.execute(f"ALTER TABLE items ADD COLUMN {column} TEXT DEFAULT ''")
    db.execute("CREATE TABLE IF NOT EXISTS health (source TEXT PRIMARY KEY, checked TEXT, recent INTEGER, error TEXT)")
    for source, sector in (("UAE Ministry of Justice", "government"), ("Abu Dhabi Media Office", "government"),
                           ("Zapier Blog", "private"), ("MIT News: AI", "research"), ("MIT News: Innovation", "research")):
        db.execute("UPDATE items SET sector = ? WHERE source = ? AND sector = ''", (sector, source))
    db.commit()
    if db.execute("PRAGMA user_version").fetchone()[0] < 3:  # re-check older items against the new focus
        db.execute("UPDATE items SET topic = '' WHERE NOT hidden")
        db.execute("PRAGMA user_version = 3")
        db.commit()
    if db.execute("PRAGMA user_version").fetchone()[0] < 4:
        db.execute("UPDATE items SET topic = '' WHERE category = 'research' AND NOT hidden")
        db.execute("PRAGMA user_version = 4")
        db.commit()
    return db


def seed_guides(db):
    """Add or refresh the built-in lessons; posting history is kept."""
    now = datetime.now(timezone.utc).isoformat()
    for slug, topic, title, what, tryit, care in GUIDES:
        db.execute("INSERT INTO items (url, title, excerpt, source, category, added, topic, headline, simple, why, body) "
                   "VALUES (?, ?, ?, 'Yotweek', 'guide', ?, ?, ?, ?, '', ?) ON CONFLICT(url) DO UPDATE SET "
                   "topic = excluded.topic, headline = excluded.headline, simple = excluded.simple, body = excluded.body",
                   (f"guide:{slug}", title, what, now, topic, title, what, f"{tryit}\n{care}"))
    db.commit()


def simplify(db, limit=100):
    """Explain new items. One that fails stays off the site and is retried next time."""
    for row in db.execute("SELECT * FROM items WHERE topic = '' AND NOT hidden ORDER BY id DESC LIMIT ?",
                          (limit,)).fetchall():
        try:
            x = explain(row)
        except Exception as exc:
            log.warning("Could not explain item %s: %s", row["id"], exc)
            continue
        db.execute("UPDATE items SET topic = ?, headline = ?, simple = ?, why = ?, hidden = ? WHERE id = ?",
                   (x["topic"], x["headline"], x["simple"], x["why"], x["topic"] == "skip", row["id"]))
        db.commit()


Site.database = staticmethod(database)


def plain(text, words=25):
    """Feed HTML to a short plain excerpt; the full article stays with its publisher."""
    parts = html.unescape(re.sub(r"<[^>]+>", " ", text or "")).split()
    return " ".join(parts[:words]) + ("…" if len(parts) > words else "")


def published_at(fields):
    """The entry's date in UTC, or None when the feed gives none."""
    for tag in ("pubDate", "published", "updated", "date"):
        text = fields.get(tag, "")
        for read in (parsedate_to_datetime, lambda t: datetime.fromisoformat(t.replace("Z", "+00:00"))):
            try:
                when = read(text)
                return (when if when.tzinfo else when.replace(tzinfo=timezone.utc)).astimezone(timezone.utc)
            except (ValueError, TypeError, IndexError):
                pass
    return None


def parse_feed(content, now, limit=5):
    """The newest recent entries as (title, link, excerpt, published)."""
    found = []
    max_age = timedelta(days=int(env("MAX_AGE_DAYS", "7")))
    for node in ET.fromstring(content).iter():
        if node.tag.split("}")[-1] not in ("item", "entry"):
            continue
        f = {}
        for child in node:
            tag = child.tag.split("}")[-1]
            if tag == "link" and child.get("rel", "alternate") != "alternate":
                continue
            f.setdefault(tag, (child.text or "").strip() or child.get("href", ""))
        when = published_at(f)
        if when and (now - when > max_age or when - now > timedelta(days=1)):
            continue
        title, link = plain(f.get("title"), 30), f.get("link", "")
        if title and link.startswith(("https://", "http://")):
            found.append((title, link, plain(f.get("description") or f.get("summary")),
                          when.isoformat() if when else ""))
    return sorted(found, key=lambda x: x[3], reverse=True)[:limit]  # feeds are not always in order


def collect(db):
    now = datetime.now(timezone.utc)
    for source in json.loads((ROOT / "sources.json").read_text()):
        count, error = 0, ""
        try:
            r = requests.get(source["url"], timeout=20, headers={"User-Agent": "YotweekBot/1.0"})
            r.raise_for_status()
            if len(r.content) > 8_000_000:
                raise ValueError("feed too large")
            entries = parse_feed(r.content, now)
            count = len(entries)
            for title, link, excerpt, published in entries:
                db.execute("INSERT OR IGNORE INTO items (url, title, excerpt, source, category, added, published, sector) "
                           "VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (link, title, excerpt, source["name"], source["category"],
                                                               now.isoformat(), published, source["sector"]))
        except Exception as exc:  # one bad source must not stop the rest
            error = str(exc)[:200]
            log.warning("%s: %s", source["name"], error)
        db.execute("INSERT OR REPLACE INTO health VALUES (?, ?, ?, ?)", (source["name"], now.isoformat(), count, error))
        db.commit()


def send_whatsapp(text, png):
    base = env("MY_WAHA_BASE_URL").rstrip("/")
    common = {"session": env("WAHA_SESSION", "default"), "chatId": env("MY_CHANNEL_ID")}
    picture = {"mimetype": "image/png", "filename": "yotweek.png", "data": base64.b64encode(png).decode()}
    for endpoint, payload in (("sendImage", {"file": picture, "caption": text}), ("sendText", {"text": text})):
        try:
            r = requests.post(f"{base}/api/{endpoint}", timeout=(10, 60), headers={"X-Api-Key": env("WAHA_API_KEY")},
                              json={**common, **payload})
        except requests.ConnectTimeout as exc:
            raise PostFailed(str(exc))
        except requests.RequestException as exc:
            raise PostUncertain(str(exc))
        if r.ok:
            return
        if r.status_code >= 500 and r.status_code != 501:
            raise PostUncertain(f"WAHA HTTP {r.status_code}")
        log.warning("WAHA %s refused: HTTP %s", endpoint, r.status_code)  # try plain text
    raise PostFailed(f"WAHA HTTP {r.status_code}")


def send_facebook(text, png):
    FacebookPage(env("MY_FB_PAGE_ID"), env("MY_FB_PAGE_TOKEN"), env("FB_GRAPH_VERSION", "v27.0")).post(
        text, png, "image/png")


def channel_problems():
    """What stops each destination from posting. An empty string means it is ready."""
    needs = {"whatsapp": ("WHATSAPP", "MY_WAHA_BASE_URL", "MY_CHANNEL_ID", "WAHA_API_KEY"),
             "facebook": ("FACEBOOK", "MY_FB_PAGE_ID", "MY_FB_PAGE_TOKEN")}
    problems = {}
    for channel, (switch, *keys) in needs.items():
        missing = [key for key in ("SITE_URL", *keys) if not env(key)]
        if env(switch, "off").lower() != "on":
            problems[channel] = f"switched off (set {switch}=on)"
        else:
            problems[channel] = f"missing {', '.join(missing)}" if missing else ""
    return problems


def check():
    """Test the channel and Page settings without posting anything. True if everything is ready."""
    ready = True
    site = env("SITE_URL").rstrip("/")
    for channel, problem in channel_problems().items():
        try:
            if problem:
                raise Fatal(problem)
            if not requests.get(f"{site}/healthz", timeout=20).ok:
                raise Fatal(f"SITE_URL is not serving this site: {site}")
            if channel == "facebook":
                page = FacebookPage(env("MY_FB_PAGE_ID"), env("MY_FB_PAGE_TOKEN"), env("FB_GRAPH_VERSION", "v27.0"))
                print(f"facebook: ready, Page '{page.check()}'")
                continue
            if not env("MY_CHANNEL_ID").endswith("@newsletter"):
                raise Fatal("MY_CHANNEL_ID must end with @newsletter")
            session = env("WAHA_SESSION", "default")
            r = requests.get(f"{env('MY_WAHA_BASE_URL').rstrip('/')}/api/sessions/{session}", timeout=20,
                             headers={"X-Api-Key": env("WAHA_API_KEY")})
            r.raise_for_status()
            status = r.json().get("status")
            if status != "WORKING":
                raise Fatal(f"WAHA session '{session}' is {status}, not WORKING")
            print("whatsapp: ready, WAHA session is working")
        except (Fatal, PostFailed, PostUncertain, requests.RequestException, ValueError) as exc:
            ready = False
            print(f"{channel}: not ready: {exc}")
    return ready


def publish(db, now, force=False):
    """One item per destination per slot, only after its page is live on the site.

    force posts the next item straight away, outside the timetable."""
    now = now.astimezone(UAE)
    if now.hour not in SLOTS and not force:
        return
    site, slot = env("SITE_URL").rstrip("/"), now.strftime("%Y-%m-%d %H:%M" if force else "%Y-%m-%d %H")
    uae_first = now.hour == UAE_SLOT
    wait = 0 if force else int(env("HOLD_MINUTES", "60"))
    hold = (now - timedelta(minutes=wait)).astimezone(timezone.utc).isoformat()
    fresh = (now - timedelta(days=7)).astimezone(timezone.utc).isoformat()
    for channel, switch, send in (("whatsapp", "WHATSAPP", send_whatsapp), ("facebook", "FACEBOOK", send_facebook)):
        if env(switch, "off").lower() != "on" or not site or (channel in paused and now < paused[channel]):
            continue
        # The column holds the slot an item went out in; that also limits each slot to one post.
        if db.execute(f"SELECT 1 FROM items WHERE {channel} = ?", (slot,)).fetchone():
            continue
        lesson = None
        if now.hour == SLOTS[0]:  # first slot of the day: a lesson not yet sent here
            lesson = db.execute(f"SELECT * FROM items WHERE {channel} = '' AND NOT hidden AND category = 'guide' "
                                "AND added <= ? ORDER BY id LIMIT 1", (hold,)).fetchone()
        row = lesson or db.execute(f"SELECT * FROM items WHERE category != 'guide' AND {channel} = '' AND NOT hidden AND topic != '' AND added <= ? AND COALESCE(NULLIF(published, ''), added) >= ? "
                         "ORDER BY (topic = 'uae') != ?, "
                         f"(SELECT COALESCE(MAX({channel}), '') FROM items o WHERE o.topic = items.topic), "
                         "COALESCE(NULLIF(published, ''), added) DESC LIMIT 1", (hold, fresh, uae_first)).fetchone()
        if not row and force:  # no news waiting: send the next lesson
            row = db.execute(f"SELECT * FROM items WHERE {channel} = '' AND NOT hidden AND category = 'guide' "
                             "ORDER BY id LIMIT 1").fetchone()
        if not row:
            continue
        link = f"{site}/item/{row['id']}"
        try:
            if not requests.get(link, timeout=20).ok:
                raise requests.RequestException("page not found")
        except requests.RequestException as exc:
            log.warning("Not posting, the site page is not reachable: %s", exc)
            continue
        def mark(value):
            db.execute(f"UPDATE items SET {channel} = ? WHERE id = ?", (value, row["id"]))
            db.commit()
        mark(slot)  # before sending, so a crash never causes a repost
        try:
            why = f"\n\n💡 {row['why']}" if row["why"] else ""
            if row["category"] == "guide":
                why = "\n\n✅ " + row["body"].split("\n")[0]
            send(f"{row['headline']}\n\n{row['simple']}{why}\n\n{link}", card_png(row["headline"], row["topic"], motif_for(row),
                                                                label_for(row["topic"], row["category"])))
            log.info("Posted to %s: %s", channel, row["title"])
        except PostUncertain as exc:
            log.warning("%s delivery unknown, will not resend: %s", channel, exc)
        except (PostFailed, Fatal) as exc:
            mark("")
            paused[channel] = now + timedelta(hours=exc.hours if isinstance(exc, Throttled) else 1)
            log.error("%s: %s", channel, exc)


def worker():
    collected = 0.0
    while True:
        try:
            db = database()
            try:
                publish(db, datetime.now(UAE))
                if time.time() - collected >= int(env("COLLECT_MINUTES", "15")) * 60:
                    collected = time.time()
                    collect(db)
                simplify(db)
            finally:
                db.close()
        except Exception:
            log.exception("Worker pass failed")
        time.sleep(60)


def main():
    logging.basicConfig(level=logging.INFO, stream=sys.stdout, format="%(asctime)s %(levelname)s %(message)s")
    if (ROOT / ".env").exists():
        for line in (ROOT / ".env").read_text().splitlines():
            if "=" in line and not line.startswith("#"):
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip())
    if sys.argv[1:2] == ["--hide"]:
        db = database()
        db.execute("UPDATE items SET hidden = 1 WHERE id = ?", (sys.argv[2],))
        db.commit()
        return
    if sys.argv[1:2] == ["--check"]:
        sys.exit(0 if check() else 1)
    db = database()
    seed_guides(db)
    if sys.argv[1:2] == ["--post-now"]:
        publish(db, datetime.now(UAE), force=True)
        db.close()
        return
    db.close()
    Site.base = env("SITE_URL").rstrip("/")
    Site.follow = tuple((label, env(key)) for label, key in (("Follow on WhatsApp", "WHATSAPP_CHANNEL_URL"),
                        ("Follow on Facebook", "FACEBOOK_PAGE_URL")) if env(key).startswith("https://"))
    for channel, problem in channel_problems().items():
        log.info("Posting to %s: %s", channel, problem or "on")
    threading.Thread(target=worker, daemon=True).start()
    ThreadingHTTPServer(("0.0.0.0", int(env("PORT", "8080"))), Site).serve_forever()


if __name__ == "__main__":
    main()
