"""The public website."""
import functools, html, logging, re
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlsplit

from art import IMAGE_SIZE, art_png
from content import TOPICS, card_png

TAGLINE = ("Learn AI, improve yourself and keep up with new inventions. Simple lessons, tips, tricks "
           "and useful AI news from the UAE and the world.")
VISIBLE = "SELECT * FROM items WHERE NOT hidden AND topic != ''"
LIVE = VISIBLE + " AND category = 'guide'"
AREAS = (("jobs", "Jobs"), ("students", "Students"), ("safety", "Stay safe from AI scams"), ("daily", "Daily life"),
         ("cyber", "Cyber security"), ("skills", "Tech skills"), ("aware", "Stay informed"))
SEARCH_FIELDS = ("headline", "simple", "body", "why", "source", "topic", "title", "excerpt")
PAGE = 24
e = html.escape
card_image = functools.lru_cache(maxsize=200)(card_png)
CSS = """:root{color-scheme:light;--bg:#f5f6fa;--surface:#fff;--ink:#17172b;--muted:#676b80;--line:#e5e7ef;--brand:#5145d8;--brand-dark:#3930a7;--lime:#d9f99d;--shadow:0 16px 42px #24245112}
@media(prefers-color-scheme:dark){:root{color-scheme:dark;--bg:#11111b;--surface:#1b1b29;--ink:#f3f3fb;--muted:#b0b2c5;--line:#303044;--brand:#b6adff;--brand-dark:#d4ceff;--lime:#30421c;--shadow:0 16px 42px #0004}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
a{color:var(--brand);text-underline-offset:.2em}a:focus-visible,button:focus-visible,input:focus-visible{outline:3px solid #a3e635;outline-offset:3px}
.wrap{width:min(100% - 2rem,74rem);margin-inline:auto}
header{position:sticky;top:0;z-index:2;background:var(--surface);border-bottom:1px solid var(--line)}
header .wrap{min-height:4.25rem;display:flex;align-items:center;justify-content:space-between;gap:1.5rem}
.logo{display:flex;align-items:center;gap:.65rem;color:var(--ink);font-size:1.15rem;font-weight:800;text-decoration:none;letter-spacing:-.03em}
.logo-mark{display:grid;place-items:center;width:2rem;height:2rem;border-radius:.7rem;background:var(--brand);color:#fff;font-size:1rem}
.site-nav{display:flex;align-items:center;gap:.25rem;overflow-x:auto;white-space:nowrap}
.site-nav a{padding:.5rem .72rem;border-radius:999px;color:var(--muted);font-size:.92rem;font-weight:600;text-decoration:none}
.site-nav a:hover,.site-nav a:focus-visible{background:var(--bg);color:var(--ink)}
main.wrap{padding-top:1.6rem;padding-bottom:2rem}
.hero{position:relative;isolation:isolate;display:grid;grid-template-columns:minmax(0,1.25fr) minmax(15rem,.75fr);align-items:center;gap:2rem;overflow:hidden;margin-bottom:2.6rem;padding:clamp(2rem,6vw,4.3rem);border:1px solid #ffffff24;border-radius:1.8rem;background:radial-gradient(circle at 82% 15%,#7c72eb 0,transparent 33%),linear-gradient(125deg,#19192f,#302f65 68%,#5145d8);box-shadow:var(--shadow);color:#fff}
.hero-copy{position:relative;z-index:1;max-width:42rem}
.eyebrow{display:inline-flex;align-items:center;gap:.45rem;margin:0 0 .9rem;color:var(--brand-dark);font-size:.74rem;font-weight:800;letter-spacing:.11em;text-transform:uppercase}
.hero .eyebrow{padding:.38rem .7rem;border:1px solid #ffffff30;border-radius:999px;background:#ffffff12;color:#e5e2ff}
h1{max-width:12ch;margin:0;font-size:clamp(2.5rem,6vw,4.5rem);line-height:.98;letter-spacing:-.065em}
.hero-copy>p:not(.eyebrow){max-width:38rem;margin:1rem 0 1.35rem;color:#e3e1f6;font-size:1.05rem}
.hero-visual{position:relative;display:grid;place-items:center;min-height:15rem}
.visual-orbit{position:absolute;width:15rem;aspect-ratio:1;border:1px solid #ffffff55;border-radius:50%;box-shadow:0 0 0 2rem #ffffff08,0 0 0 4rem #ffffff06}
.visual-card{position:relative;display:grid;gap:.7rem;width:min(100%,17rem);padding:1.3rem;border:1px solid #ffffff45;border-radius:1.2rem;background:#ffffff18;box-shadow:0 20px 50px #09091f55;backdrop-filter:blur(8px);transform:rotate(3deg)}
.visual-card span{color:#e5e2ff;font-size:.78rem;font-weight:700;letter-spacing:.08em;text-transform:uppercase}
.visual-card strong{font-size:1.5rem;line-height:1.15;letter-spacing:-.04em}
.visual-card i{width:3.2rem;height:.35rem;border-radius:1rem;background:var(--lime)}
.search-form{display:flex;gap:.45rem;max-width:37rem;margin-top:1.2rem;padding:.38rem;border:1px solid #ffffff65;border-radius:999px;background:#fff;box-shadow:0 12px 30px #09091f30}
.search-form input{flex:1;min-width:0;padding:.65rem .95rem;border:0;border-radius:999px;background:transparent;color:#17172b;font:inherit}
.search-form button{display:inline-flex;align-items:center;gap:.55rem;padding:.65rem 1.1rem;border:0;border-radius:999px;background:#5145d8;color:#fff;font:inherit;font-weight:700;cursor:pointer}
.search-form button:hover{background:#3930a7}
.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
.content-section{margin:0 0 2.6rem}
.section-head{display:flex;align-items:end;justify-content:space-between;gap:1rem;margin-bottom:.9rem}
.section-head .eyebrow{margin-bottom:.2rem}
h2{margin:0;font-size:clamp(1.35rem,3vw,1.8rem);line-height:1.2;letter-spacing:-.04em}
.section-link{flex:none;padding:.45rem .7rem;border-radius:999px;color:var(--brand);font-size:.9rem;font-weight:700;text-decoration:none}
.section-link:hover{background:var(--surface)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(17rem,100%),1fr));gap:1rem}
article{overflow:hidden;border:1px solid var(--line);border-radius:1rem;background:var(--surface);box-shadow:0 3px 12px #24245108;transition:transform .18s ease,box-shadow .18s ease}
.grid article:hover{transform:translateY(-3px);box-shadow:var(--shadow)}
article>a{display:block;overflow:hidden;background:var(--line)}
article img{display:block;width:100%;aspect-ratio:1200/630;object-fit:cover;transition:transform .25s ease}
.grid article:hover img{transform:scale(1.025)}
article div{padding:.9rem 1rem 1rem}
article small{display:block;color:var(--muted);font-size:.75rem;font-weight:650;letter-spacing:.02em}
h3{margin:.45rem 0;font-size:1.12rem;line-height:1.3;letter-spacing:-.02em}
h3 a{color:var(--ink);text-decoration:none}h3 a:hover{color:var(--brand)}
article p{margin:.35rem 0 0;color:var(--muted);font-size:.93rem}
.read{max-width:47rem;margin:1rem auto 2rem}
.read article{box-shadow:var(--shadow)}.read article div{padding:1.2rem 1.35rem}
.read article p{margin:.8rem 0;color:var(--ink)}
.empty-state{padding:1.2rem;border:1px dashed var(--line);border-radius:1rem;background:var(--surface);color:var(--muted)}
footer{display:flex;justify-content:space-between;gap:1rem;padding:1.5rem 0 2rem;border-top:1px solid var(--line);color:var(--muted);font-size:.9rem}
footer p{margin:0}footer a{font-weight:700}
@media(max-width:760px){header .wrap{align-items:flex-start;flex-direction:column;gap:.35rem;padding-block:.7rem}.site-nav{width:100%;padding-bottom:.1rem}.site-nav a{padding:.45rem .62rem}.hero{grid-template-columns:1fr;padding:clamp(1.6rem,7vw,2.6rem)}.hero-visual{display:none}}
@media(max-width:480px){.wrap{width:min(100% - 1.2rem,74rem)}main.wrap{padding-top:.8rem}.hero{border-radius:1.25rem;margin-bottom:1.8rem}.search-form{align-items:stretch}.search-form button{padding-inline:.8rem}.grid{gap:.75rem}.section-head{align-items:center}footer{flex-direction:column}}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{scroll-behavior:auto!important;transition:none!important}}"""


def search_rows(db, query):
    terms = re.findall(r"\w+", query.casefold())[:8]
    if not terms:
        return []
    clauses, params = [], []
    for term in terms:
        like = "%" + term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        clauses.append("(" + " OR ".join(f"{field} LIKE ? ESCAPE '\\'" for field in SEARCH_FIELDS) + ")")
        params.extend([like] * len(SEARCH_FIELDS))
    return db.execute(VISIBLE + " AND " + " AND ".join(clauses) +
                      " ORDER BY COALESCE(NULLIF(published, ''), added) DESC, id DESC LIMIT ?",
                      (*params, PAGE)).fetchall()


def card(row, full=False):
    link = f"/item/{row['id']}"
    guide = row["category"] == "guide"
    more = ""
    if full and guide:
        parts = row["body"].split("\n", 2)
        tryit = parts[0]
        care = parts[1] if len(parts) > 1 else ""
        more = f"<p><b>{e(tryit)}</b></p><p>{e(care)}</p>"
        if len(parts) > 2:
            name, separator, url = parts[2].partition("|")
            if separator:
                more += f'<p><a href="{e(url)}" rel="noopener">Source: {e(name)}</a></p>'
    elif full:
        if row["why"]:
            more = f"<p><b>Words explained:</b> {e(row['why'])}</p>"
        more += (f'<p><a href="{e(row["url"])}" rel="noopener">Read the original at {e(row["source"])}</a></p>'
                 "<p><small>The text may be shortened or auto-simplified. Check the original before acting.</small></p>")
    return (f'<article><a href="{link}"><img src="/art/{row["topic"]}.png" alt="" width="{IMAGE_SIZE[0]}" height="{IMAGE_SIZE[1]}" loading="lazy">'
            f'</a><div><small>{e(TOPICS[row["topic"]])} · {"Lesson" if guide else e(row["source"]) + " · " + (row["published"] or row["added"])[:10]}</small>'
            f'<h3><a href="{link}">{e(row["headline"])}</a></h3><p>{e(row["simple"])}</p>{more}</div></article>')


def grid(rows):
    return f'<div class="grid">{"".join(map(card, rows))}</div>' if rows else "<p>Nothing here yet.</p>"


class Site(BaseHTTPRequestHandler):
    database = None  # set by app.py
    base = ""
    timeout = 30

    def page(self, title, body, description=TAGLINE, image="", live=False):
        meta = f'<meta name="description" content="{e(description)}"><meta property="og:title" content="{e(title)}">'
        meta += f'<meta property="og:description" content="{e(description)}">'
        if live:
            meta += '<meta http-equiv="refresh" content="600">'
        if image:
            meta += f'<meta property="og:image" content="{e(self.base + image)}">'
        return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                f'<title>{e(title)}</title>{meta}<style>{CSS}</style></head><body><header><div class="wrap">'
                '<a class="logo" href="/"><span class="logo-mark" aria-hidden="true">Y</span><span>Yotweek</span></a>'
                '<nav class="site-nav" aria-label="Main navigation"><a href="/learn">Learn</a><a href="/latest">Latest</a>'
                '<a href="/government">Government</a><a href="/private">Private sector</a><a href="/about">About</a></nav>'
                f'</div></header><main class="wrap">{body}</main><footer class="wrap"><p>{e(TAGLINE)}</p>'
                '<a href="/status">Source status</a></footer></body></html>')

    def send(self, data, kind="text/html; charset=utf-8", status=200, cache=60):
        data = data.encode() if isinstance(data, str) else data
        self.send_response(status)
        for key, value in (("Content-Type", kind), ("Content-Length", str(len(data))),
                           ("Cache-Control", f"public, max-age={cache}"), ("X-Content-Type-Options", "nosniff"),
                           ("Referrer-Policy", "strict-origin-when-cross-origin"),
                           ("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; img-src 'self'; "
                                                       "form-action 'self'; frame-ancestors 'none'; base-uri 'none'")):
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

    def route(self, db):
        url = urlsplit(self.path)
        path, query = url.path, parse_qs(url.query)
        parts = path.strip("/").split("/")
        number = parts[-1].removesuffix(".png")
        if path == "/healthz":
            return self.send("ok", "text/plain", cache=0)
        if path == "/robots.txt":
            return self.send(f"User-agent: *\nAllow: /\nSitemap: {self.base}/sitemap.xml\n", "text/plain")
        if path == "/sitemap.xml":
            links = "".join(f"<url><loc>{e(self.base)}/item/{r['id']}</loc></url>" for r in db.execute(VISIBLE + " LIMIT 5000"))
            return self.send(f'<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{links}</urlset>', "application/xml")
        if len(parts) == 2 and parts[0] == "art" and number in TOPICS:
            return self.send(art_png(number), "image/png", cache=86400)
        if len(parts) == 2 and parts[0] in ("item", "card") and number.isdigit() and len(number) < 12:
            row = db.execute(VISIBLE + " AND id = ?", (number,)).fetchone()
            if not row:
                return self.missing()
            if parts[0] == "card":
                return self.send(card_image(row["headline"], row["topic"]), "image/png", cache=86400)
            return self.send(self.page(row["headline"], f'<div class="read">{card(row, True)}</div>',
                                       row["simple"], f"/card/{row['id']}.png"))
        chips = ""
        newest = " ORDER BY COALESCE(NULLIF(published, ''), added) DESC, id DESC LIMIT ?"
        if path == "/":
            q = query.get("q", [""])[0].strip()[:80]
            search = (f'<form action="/" class="search-form" role="search"><label class="sr-only" for="site-search">Search tips and news</label>'
                      f'<input id="site-search" name="q" value="{e(q)}" placeholder="Search tips, news, or a topic">'
                      '<button type="submit">Search <span aria-hidden="true">→</span></button></form>')
            body = (f'<section class="hero"><div class="hero-copy"><p class="eyebrow">Practical AI, made clear</p>'
                    '<h1>Understand AI.<br>Use it well.</h1>'
                    f'<p>{e(TAGLINE)}</p>{search}</div><div class="hero-visual" aria-hidden="true">'
                    '<div class="visual-orbit"></div><div class="visual-card"><span>Everyday AI</span>'
                    '<strong>Learn.<br>Try.<br>Check.</strong><i></i></div></div></section>')
            if q:
                rows = search_rows(db, q)
                result_content = grid(rows) if rows else '<p class="empty-state">No matches yet. Try a shorter search or different words.</p>'
                body += (f'<section class="content-section"><div class="section-head"><div><p class="eyebrow">Search</p>'
                         f'<h2>Results for “{e(q)}”</h2></div></div>{result_content}</section>')
            else:
                for key, heading in AREAS:
                    rows = db.execute(f"{LIVE} AND topic = ?{newest}", (key, 6)).fetchall()
                    body += (f'<section class="content-section"><div class="section-head"><div><p class="eyebrow">Explore</p>'
                             f'<h2>{e(heading)}</h2></div><a class="section-link" href="/topic/{key}">See all <span aria-hidden="true">→</span></a>'
                             f'</div>{grid(rows)}</section>')
            return self.send(self.page("Yotweek: AI Tips & Digital Safety", body, live=not q))
        if path == "/learn":
            rows = db.execute(LIVE + " AND category = 'guide' ORDER BY id").fetchall()
            return self.send(self.page("Learn AI", f"<h1>Learn AI in plain English</h1>{grid(rows)}"))
        if path == "/about":
            body = ('<div class="read"><h1>About Yotweek</h1><p>Lessons are written for everyday readers. News items link to '
                    "their publishers and may be shortened or auto-simplified. Nothing here is medical, legal or financial "
                    "advice.</p><h2>Privacy</h2><p>This site sets no cookies and has no trackers. The hosting provider "
                    "may keep server logs.</p></div>")
            return self.send(self.page("About Yotweek", body))
        if path in ("/government", "/private"):
            title = "Government" if path == "/government" else "Private sector"
            rows = db.execute(VISIBLE + " AND sector = ?" + newest, (path[1:], PAGE)).fetchall()
            return self.send(self.page(title, f"<h1>{title}: latest</h1>{grid(rows)}", live=True))
        if path == "/status":
            lines = "".join(f"<li>{e(r['source'])}: {'problem' if r['error'] else str(r['recent']) + ' recent'}, "
                            f"checked {e(r['checked'][:16])} UTC</li>" for r in db.execute("SELECT * FROM health ORDER BY source"))
            return self.send(self.page("Source status", f"<h1>Source status</h1><ul>{lines}</ul>"))
        topic = parts[1] if len(parts) == 2 and parts[0] == "topic" else ""
        if path == "/latest" or topic in TOPICS:
            raw = query.get("page", ["1"])[0]
            number = max(int(raw), 1) if raw.isdigit() and len(raw) < 6 else 1
            rule, args = (" AND topic = ?", (topic,)) if topic else (" AND category != 'guide'", ())
            rows = db.execute(VISIBLE + rule + newest + " OFFSET ?", (*args, PAGE + 1, (number - 1) * PAGE)).fetchall()
            title = TOPICS.get(topic, "Latest")
            older = f'<p><a href="{path}?page={number + 1}">Older items →</a></p>' if len(rows) > PAGE else ""
            return self.send(self.page(title, f"{chips}<h1>{e(title)}</h1>{grid(rows[:PAGE])}{older}"))
        self.missing()

    def log_message(self, *args):
        pass
