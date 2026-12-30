"""The public website."""
import functools, html, logging, re
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit

from art import MOTIFS, art_png, motif_for
from content import LESSON_AREAS, TOPICS, card_png, label_for

TAGLINE = ("Learn AI, improve yourself and keep up with new inventions. Simple lessons, tips, tricks "
           "and useful AI news from the UAE and the world.")
VISIBLE = "SELECT * FROM items WHERE NOT hidden AND topic != ''"
NEWS = VISIBLE + " AND category != 'guide'"
LIVE = VISIBLE + " AND category = 'guide'"
NEWEST = " ORDER BY COALESCE(NULLIF(published, ''), added) DESC, id DESC LIMIT ?"
AREAS = tuple(LESSON_AREAS.items())
NAV = (("/latest", "Latest"), ("/learn", "Lessons"), ("/government", "Government"),
       ("/private", "Private sector"), ("/about", "About"))
SEARCH_FIELDS = ("headline", "simple", "body", "why", "source", "topic", "title", "excerpt")
PAGE = 24
UAE = timezone(timedelta(hours=4))
STATIC = Path(__file__).parent / "static"
FILES = {"site.css": "text/css; charset=utf-8", "live.js": "text/javascript; charset=utf-8",
         "display.woff2": "font/woff2", "body.woff2": "font/woff2"}
CSP = ("default-src 'none'; style-src 'self'; script-src 'self'; connect-src 'self'; img-src 'self'; "
       "font-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
e = html.escape
card_image = functools.lru_cache(maxsize=200)(card_png)


def search_rows(db, query):
    terms = re.findall(r"\w+", query.casefold())[:8]
    if not terms:
        return []
    clauses, params = [], []
    for term in terms:
        like = "%" + term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        clauses.append("(" + " OR ".join(f"{field} LIKE ? ESCAPE '\\'" for field in SEARCH_FIELDS) + ")")
        params.extend([like] * len(SEARCH_FIELDS))
    return db.execute(VISIBLE + " AND " + " AND ".join(clauses) + NEWEST, (*params, PAGE)).fetchall()


def when(row):
    """The item's time in the UAE."""
    try:
        t = datetime.fromisoformat(row["published"] or row["added"])
    except ValueError:
        return None
    return (t if t.tzinfo else t.replace(tzinfo=timezone.utc)).astimezone(UAE)


def day_name(t, today):
    days = (today - t.date()).days
    if days <= 0:
        return "Today"
    if days == 1:
        return "Yesterday"
    return f"{t:%A} {t.day} {t:%B}"


def picture(row, size, lazy=True):
    loading = ' loading="lazy"' if lazy else ""
    return f'<img src="/art/{motif_for(row)}.png" alt="" width="{size}" height="{size}"{loading}>'


def meta_line(row, dated=False):
    if row["category"] == "guide":
        return f'<p class="meta"><span>{e(label_for(row["topic"], "guide"))}</span><span>Lesson</span></p>'
    t = when(row)
    shown = (f"{t.day} {t:%B %Y}, {t:%H:%M}" if dated else f"{t:%H:%M}") if t else ""
    stamp = f'<time datetime="{t.isoformat()}">{shown}</time>' if t else ""
    return f'<p class="meta"><span>{e(row["source"])}</span><span>{e(TOPICS[row["topic"]])}</span>{stamp}</p>'


def item(row, lead=False):
    link = f"/item/{row['id']}"
    return (f'<article class="{"story lead" if lead else "story"}">'
            f'<a class="thumb" href="{link}" tabindex="-1" aria-hidden="true">{picture(row, 200 if lead else 88, not lead)}</a>'
            f'<div><h3><a href="{link}">{e(row["headline"])}</a></h3>'
            f'<p class="summary">{e(row["simple"])}</p>{meta_line(row)}</div></article>')


def stories(rows, empty="Nothing here yet. New items are collected every few minutes.", lead=False):
    """Items grouped under the day they were published."""
    if not rows:
        return f'<p class="empty">{e(empty)}</p>'
    out, day, today = [], None, datetime.now(UAE).date()
    for index, row in enumerate(rows):
        t = when(row)
        name = day_name(t, today) if t else "Earlier"
        if name != day:
            out.append(f'<h2 class="day">{name}</h2>')
            day = name
        out.append(item(row, lead and index == 0))
    return "".join(out)


def lessons(rows):
    if not rows:
        return '<p class="empty">No lessons here yet.</p>'
    return f'<div class="lessons">{"".join(map(item, rows))}</div>'


def article(row, link):
    guide = row["category"] == "guide"
    more = ""
    if guide:
        parts = row["body"].split("\n", 2)
        more = f'<p class="try">{e(parts[0])}</p>'
        if len(parts) > 1:
            more += f"<p>{e(parts[1])}</p>"
        if len(parts) > 2:
            name, separator, url = parts[2].partition("|")
            if separator:
                more += f'<p><a href="{e(url)}" rel="noopener">Source: {e(name)}</a></p>'
    else:
        if row["why"]:
            more = f"<p><b>Words explained:</b> {e(row['why'])}</p>"
        more += (f'<p><a href="{e(row["url"])}" rel="noopener">Read the original at {e(row["source"])}</a></p>'
                 '<p class="note">The text may be shortened or auto-simplified. Check the original before acting.</p>')
    share = "https://wa.me/?text=" + quote(f"{row['headline']} {link}")
    return (f'<article class="read">{picture(row, 160, False)}<h1>{e(row["headline"])}</h1>{meta_line(row, True)}'
            f'<p class="standfirst">{e(row["simple"])}</p>{more}'
            f'<p><a class="button" href="{e(share)}" rel="noopener">Share on WhatsApp</a></p></article>')


class Site(BaseHTTPRequestHandler):
    database = None  # set by app.py
    base = ""
    follow = ()      # (label, url) for the WhatsApp channel and Facebook Page
    timeout = 30

    def page(self, title, body, description=TAGLINE, image="", live=False, path="", query=""):
        meta = f'<meta name="description" content="{e(description)}"><meta property="og:title" content="{e(title)}">'
        meta += f'<meta property="og:description" content="{e(description)}">'
        if live:  # the script updates the list in place; without it the page reloads
            meta += ('<noscript><meta http-equiv="refresh" content="600"></noscript>'
                     '<script src="/live.js" defer></script>')
        if image:
            meta += f'<meta property="og:image" content="{e(self.base + image)}">'
        current = ' aria-current="page"'
        nav = "".join(f'<a href="{href}"{current if href == path else ""}>{label}</a>' for href, label in NAV)
        follow = "".join(f'<a class="button" href="{e(url)}" rel="noopener">{e(label)}</a>'
                         for label, url in self.follow)
        return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                f'<title>{e(title)}</title>{meta}<link rel="preload" href="/display.woff2" as="font" type="font/woff2" crossorigin>'
                '<link rel="stylesheet" href="/site.css"></head><body><header class="top"><div class="wrap">'
                '<a class="logo" href="/">Yotweek</a>'
                '<form action="/" class="search" role="search"><label class="sr-only" for="q">Search tips and news</label>'
                f'<input id="q" name="q" type="search" value="{e(query)}" placeholder="Search tips, news, or a topic">'
                '<button type="submit">Search</button></form>'
                f'<nav class="site-nav" aria-label="Main navigation">{nav}</nav></div></header>'
                f'<main class="wrap">{body}</main><footer class="wrap"><p>{e(TAGLINE)}</p>'
                f'<div class="follow">{follow}</div><a href="/status">Source status</a></footer></body></html>')

    def send(self, data, kind="text/html; charset=utf-8", status=200, cache=60):
        data = data.encode() if isinstance(data, str) else data
        self.send_response(status)
        for key, value in (("Content-Type", kind), ("Content-Length", str(len(data))),
                           ("Cache-Control", f"public, max-age={cache}"), ("X-Content-Type-Options", "nosniff"),
                           ("Referrer-Policy", "strict-origin-when-cross-origin"),
                           ("Content-Security-Policy", CSP)):
            self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def missing(self):
        self.send(self.page("Not found", '<h1>Page not found</h1><p><a href="/">Back to the home page</a></p>'), status=404)

    def do_GET(self):
        try:
            db = self.database()
            try:
                self.route(db)
            finally:
                db.close()
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            logging.getLogger("yotweek").exception("Request failed")
            self.send("Something went wrong.", "text/plain", 500, 0)

    do_HEAD = do_GET

    def checked(self, db):
        """When the feeds were last read."""
        latest = db.execute("SELECT MAX(checked) FROM health").fetchone()[0]
        if not latest:
            return ""
        t = datetime.fromisoformat(latest).astimezone(UAE)
        return f'<p class="checked">Checked for news at <time datetime="{t.isoformat()}">{t:%H:%M}</time> UAE time</p>'

    def home(self, db, q):
        if q:
            rows = search_rows(db, q)
            body = (f'<h1 class="title">Results for “{e(q)}”</h1><div class="feed">'
                    f'{stories(rows, "No matches yet. Try a shorter search or different words.")}</div>')
            return self.send(self.page("Search Yotweek", body, query=q))
        news = db.execute(NEWS + NEWEST, (14,)).fetchall()
        every = db.execute(LIVE + " ORDER BY id").fetchall()
        today = []
        if every:  # a different set of lessons each day
            start = datetime.now(UAE).toordinal() * 4 % len(every)
            today = (every[start:] + every[:start])[:4]
        chips = "".join(f'<a href="/topic/{key}">{e(label)}</a>' for key, label in AREAS)
        body = ('<h1 class="sr-only">Yotweek: AI tips and news</h1><div class="home">'
                f'<section class="feed" id="live" aria-label="Latest news">{self.checked(db)}'
                f'{stories(news, lead=True)}<p><a class="button" href="/latest">All news</a></p></section>'
                '<aside><h2>Lessons for today</h2>'
                f'{lessons(today)}<h2>Pick a subject</h2><nav class="chips" aria-label="Subjects">{chips}</nav></aside></div>')
        self.send(self.page("Yotweek: AI Tips & Digital Safety", body, live=True, path="/"))

    def listing(self, db, path, query, title, rule, args, live):
        raw = query.get("page", ["1"])[0]
        number = max(int(raw), 1) if raw.isdigit() and len(raw) < 6 else 1
        rows = db.execute(VISIBLE + rule + NEWEST + " OFFSET ?", (*args, PAGE + 1, (number - 1) * PAGE)).fetchall()
        older = f'<p><a class="button" href="{path}?page={number + 1}">Older items</a></p>' if len(rows) > PAGE else ""
        body = (f'<h1 class="title">{e(title)}</h1><section class="feed" id="live">'
                f'{self.checked(db) if live else ""}{stories(rows[:PAGE])}{older}</section>')
        self.send(self.page(title, body, live=live and number == 1, path=path))

    def route(self, db):
        url = urlsplit(self.path)
        path, query = url.path, parse_qs(url.query)
        parts = path.strip("/").split("/")
        number = parts[-1].removesuffix(".png")
        if path.lstrip("/") in FILES:
            name = path.lstrip("/")
            return self.send((STATIC / name).read_bytes(), FILES[name],
                             cache=86400 if name.endswith("woff2") else 300)
        if path == "/healthz":
            return self.send("ok", "text/plain", cache=0)
        if path == "/robots.txt":
            return self.send(f"User-agent: *\nAllow: /\nSitemap: {self.base}/sitemap.xml\n", "text/plain")
        if path == "/sitemap.xml":
            links = "".join(f"<url><loc>{e(self.base)}/item/{r['id']}</loc></url>" for r in db.execute(VISIBLE + " LIMIT 5000"))
            return self.send(f'<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{links}</urlset>', "application/xml")
        if len(parts) == 2 and parts[0] == "art" and (number in MOTIFS or number in TOPICS):
            return self.send(art_png(number), "image/png", cache=86400)
        if len(parts) == 2 and parts[0] in ("item", "card") and number.isdigit() and len(number) < 12:
            row = db.execute(VISIBLE + " AND id = ?", (number,)).fetchone()
            if not row:
                return self.missing()
            if parts[0] == "card":
                return self.send(card_image(row["headline"], row["topic"], motif_for(row),
                                            label_for(row["topic"], row["category"])), "image/png", cache=86400)
            return self.send(self.page(row["headline"], article(row, f"{self.base}/item/{row['id']}"),
                                       row["simple"], f"/card/{row['id']}.png"))
        if path == "/":
            return self.home(db, query.get("q", [""])[0].strip()[:80])
        if path == "/learn":
            rows = db.execute(LIVE + " ORDER BY id").fetchall()
            sections = "".join(f'<h2 class="day">{e(label)}</h2>{lessons([r for r in rows if r["topic"] == key])}'
                               for key, label in AREAS if any(r["topic"] == key for r in rows))
            return self.send(self.page("Lessons", f'<h1 class="title">Learn AI in plain English</h1>'
                                       f'<div class="feed">{sections}</div>', path=path))
        if path == "/about":
            body = ('<div class="read"><h1>About Yotweek</h1><p>Lessons are written for everyday readers. News items link to '
                    "their publishers and may be shortened or auto-simplified. Nothing here is medical, legal or financial "
                    "advice.</p><h2>Privacy</h2><p>This site sets no cookies and has no trackers. The hosting provider "
                    "may keep server logs.</p></div>")
            return self.send(self.page("About Yotweek", body, path=path))
        if path == "/latest":
            return self.listing(db, path, query, "Latest news", " AND category != 'guide'", (), True)
        if path in ("/government", "/private"):
            title = "Government" if path == "/government" else "Private sector"
            return self.listing(db, path, query, title, " AND sector = ?", (path[1:],), True)
        if len(parts) == 2 and parts[0] == "topic" and parts[1] in TOPICS:
            label = LESSON_AREAS.get(parts[1], TOPICS[parts[1]])
            return self.listing(db, path, query, label, " AND topic = ?", (parts[1],), False)
        if path == "/status":
            lines = "".join(f"<li>{e(r['source'])}: {'problem' if r['error'] else str(r['recent']) + ' recent'}, "
                            f"checked {e(r['checked'][:16])} UTC</li>" for r in db.execute("SELECT * FROM health ORDER BY source"))
            return self.send(self.page("Source status", f'<h1 class="title">Source status</h1><ul>{lines}</ul>'))
        self.missing()

    def log_message(self, *args):
        pass
