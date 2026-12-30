"""Write the whole site to ./public as plain files, for any static host. No server or cron to fall asleep."""
import os, re, shutil, tempfile, threading
from http.server import ThreadingHTTPServer
from pathlib import Path

import requests

folder = tempfile.mkdtemp()
os.environ["STATE_DB"] = folder + "/build.db"
import app
from art import MOTIFS
from content import TOPICS
from web import AREAS, FILES

db = app.database()
app.seed_guides(db)
app.collect(db)
app.simplify(db)
ids = [r[0] for r in db.execute("SELECT id FROM items WHERE NOT hidden AND topic != '' ORDER BY id")]
db.close()
app.Site.base = os.getenv("SITE_URL", "").rstrip("/")
server = ThreadingHTTPServer(("127.0.0.1", 0), app.Site)
threading.Thread(target=server.serve_forever, daemon=True).start()
out = Path(__file__).parent / "public"
shutil.rmtree(out, ignore_errors=True)
paths = ["/", "/learn", "/latest", "/government", "/private", "/status", "/about", "/robots.txt", "/sitemap.xml"]
paths += [f"/topic/{k}" for k, _ in AREAS] + [f"/art/{k}.png" for k in (*MOTIFS, *TOPICS)] + [f"/{name}" for name in FILES]
paths += [f"/item/{i}" for i in ids] + [f"/card/{i}.png" for i in ids]
for path in paths:
    r = requests.get(f"http://127.0.0.1:{server.server_port}{path}", timeout=30)
    r.raise_for_status()
    name = path.strip("/")
    target = out / (name if "." in name else f"{name}/index.html" if name else "index.html")
    target.parent.mkdir(parents=True, exist_ok=True)
    data = r.content
    if r.headers["Content-Type"].startswith("text/html"):  # search needs a server, so the plain-file copy leaves it out
        data = re.sub(rb"<form.*?</form>", b"", data, flags=re.S)
    target.write_bytes(data)
server.shutdown()
print(f"Wrote {len(paths)} files to {out}")
