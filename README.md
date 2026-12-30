# Yotweek
Plain-English AI lessons and news: a website that also shares to a WhatsApp channel and a Facebook Page.

## Run
`pip install -r requirements.txt`, copy `.env.example` to `.env`, then `python app.py`. Test with `python -m unittest`.

## Go live
1. Deploy the Dockerfile with one instance, a volume at `/data` and a public HTTPS domain.
2. Set `SITE_URL` to that domain. Keep `WHATSAPP=off` and `FACEBOOK=off`.
3. Review the site, then enter the WhatsApp and Facebook settings and switch each on.
4. Point an uptime monitor at `/healthz`, and back up `/data/yotweek.db` regularly.

## Daily use
The server checks configured feeds every 15 minutes; items older than 7 days are ignored. See `/status` for feed problems.
WhatsApp and Facebook each post at most once per slot: 08:00 (an unsent lesson first), 12:00 (UAE items first), 16:00, 18:00 and 22:00 UAE time.
Keep `SITE_URL` pointed at the live server and verify each page is reachable before enabling either channel. Hide an item with `python app.py --hide ID`. Add lessons in `tips.json`, in your own words, with the source link.

## Hosting
Run `python app.py` on one always-on instance for automatic feed refresh, server-side search, and scheduled channel/page posts. It listens on port 8080 by default; hosting platforms can set `PORT`.
Set `OLLAMA_URL` to the Ollama base URL (normally `http://localhost:11434`) and `OLLAMA_MODEL` to an installed model to rewrite article text and fit card headlines. On startup, the app checks connectivity and model availability; install a missing model with `ollama pull <model>`. Artwork remains locally drawn; without Ollama, built-in text formatting and original card headlines are used. In Docker, use an address reachable from the app container, not its own `localhost`.
For static hosting, `python build.py` fetches and includes current feed content at build time, but has no server-side search or scheduled posts. Schedule recurring builds if the static site should refresh regularly.
