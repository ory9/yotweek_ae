# Yotweek
Plain-English AI lessons and news: a website that also shares to a WhatsApp channel and a Facebook Page.

## Run
`pip install -r requirements.txt`, copy `.env.example` to `.env`, then `python app.py`. Test with `python -m unittest`.

## Turn on the channel and Page posts
Posting is off until you add the settings in your host's variables (or `.env`):
- Both: `SITE_URL`, the public HTTPS address of this site.
- WhatsApp channel: `WHATSAPP=on`, `MY_WAHA_BASE_URL`, `WAHA_API_KEY`, `MY_CHANNEL_ID` (ends with `@newsletter`).
- Facebook Page: `FACEBOOK=on`, `MY_FB_PAGE_ID`, `MY_FB_PAGE_TOKEN` (a Page access token).

Run `python app.py --check` to test the settings without posting. Run `python app.py --post-now` to send one item to each enabled destination straight away (this posts publicly).
Optional: `WHATSAPP_CHANNEL_URL` and `FACEBOOK_PAGE_URL` add follow buttons to the site.

## Go live
1. Deploy the Dockerfile with one instance, a volume at `/data` (on Railway, attach it in the service settings; without it, posting history is lost on each deploy and items can repeat) and a public HTTPS domain.
2. Set `SITE_URL` to that domain. Keep `WHATSAPP=off` and `FACEBOOK=off`.
3. Review the site, then enter the WhatsApp and Facebook settings and switch each on.
4. Point an uptime monitor at `/healthz`, and back up `/data/yotweek.db` regularly.

## Daily use
The server checks configured feeds every 15 minutes; items older than 7 days are ignored. Open home, Latest, Government and Private sector pages update themselves about every 5 minutes. See `/status` for feed problems.
WhatsApp and Facebook each post at most once per slot: 08:00 (an unsent lesson first), 12:00 (UAE items first), 16:00, 18:00 and 22:00 UAE time.
Keep `SITE_URL` pointed at the live server and verify each page is reachable before enabling either channel. Hide an item with `python app.py --hide ID`. Add lessons in `tips.json`, in your own words, with the source link.

## Hosting
Run `python app.py` on one always-on instance for automatic feed refresh, server-side search, and scheduled channel/page posts. It listens on port 8080 by default; hosting platforms can set `PORT`.
Artwork is drawn locally (`art.py`); fonts in `static/` are under the SIL Open Font License.
For static hosting, `python build.py` fetches and includes current feed content at build time, but has no server-side search or scheduled posts. Schedule recurring builds if the static site should refresh regularly.
