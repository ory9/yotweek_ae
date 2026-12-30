import json, os, tempfile, threading, unittest
from datetime import datetime, timedelta, timezone
from http.server import ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock, patch

import requests
from PIL import Image

import app
from art import IMAGE_SIZE
from content import TOPICS, card_png, check_ollama, classify, format_card_headline
from guides import GUIDES


class YotweekTest(unittest.TestCase):
    def setUp(self):
        app.paused.clear()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        os.environ["STATE_DB"] = folder.name + "/t.db"
        self.db = app.database()
        self.addCleanup(self.db.close)
        app.seed_guides(self.db)
        server = ThreadingHTTPServer(("127.0.0.1", 0), app.Site)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.url = app.Site.base = f"http://127.0.0.1:{server.server_port}"

    def test_pages(self):
        first = self.db.execute("SELECT id FROM items").fetchone()[0]
        for path in ("/", "/learn", "/latest", "/about", "/government", "/private", "/status", "/healthz", "/sitemap.xml", "/?q=prompt",
                     "/topic/safety", f"/item/{first}", f"/card/{first}.png"):
            self.assertEqual(requests.get(self.url + path).status_code, 200, path)
        home = requests.get(self.url + "/").text
        self.assertIn('class="site-nav"', home)
        self.assertIn('class="hero-visual"', home)
        self.assertIn("Search tips, news, or a topic", home)
        self.assertEqual(requests.get(self.url + "/item/99999").status_code, 404)
        self.assertNotIn("<script>", requests.get(self.url + "/?q=<script>").text)
        self.assertTrue(all(g[1] in TOPICS for g in GUIDES))

    def test_artwork_for_every_topic(self):
        for topic in TOPICS:
            with self.subTest(topic=topic):
                response = requests.get(f"{self.url}/art/{topic}.png")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.headers["Content-Type"], "image/png")
                self.assertEqual(Image.open(BytesIO(response.content)).size, IMAGE_SIZE)
                self.assertLess(len(response.content), 8_000)

    def test_card_image_size_and_ollama_headline_formatting(self):
        image_bytes = card_png("A short headline", "chatbots")
        self.assertEqual(Image.open(BytesIO(image_bytes)).size, IMAGE_SIZE)
        self.assertLess(len(image_bytes), 20_000)

        format_card_headline.cache_clear()
        self.addCleanup(format_card_headline.cache_clear)
        response = Mock()
        response.json.return_value = {"response": json.dumps({"headline": "A shorter card title"})}
        with patch.dict(os.environ, {"OLLAMA_URL": "http://ollama.test", "OLLAMA_MODEL": "format-model"}):
            with patch("content.requests.post", return_value=response) as post:
                self.assertEqual(format_card_headline("A longer headline to shorten"), "A shorter card title")
        self.assertEqual(post.call_args.kwargs["json"]["model"], "format-model")
        self.assertEqual(post.call_args.kwargs["timeout"], (5, 20))

    def test_card_text_falls_back_when_ollama_is_unavailable(self):
        headline = "Keep this title if the model is unavailable"
        format_card_headline.cache_clear()
        self.addCleanup(format_card_headline.cache_clear)
        with patch.dict(os.environ, {"OLLAMA_URL": "http://ollama.test", "OLLAMA_MODEL": "format-model"}):
            with patch("content.requests.post", side_effect=requests.ConnectionError("offline")):
                self.assertEqual(format_card_headline(headline), headline)

    def test_ollama_check_uses_configured_model(self):
        response = Mock()
        response.json.return_value = {"models": [{"name": "format-model"}]}
        with patch.dict(os.environ, {"OLLAMA_URL": "http://ollama.test", "OLLAMA_MODEL": "format-model"}):
            with patch("content.requests.get", return_value=response) as get:
                self.assertTrue(check_ollama())
        self.assertEqual(get.call_args.args[0], "http://ollama.test/api/tags")

    def test_research_feed_skips_unrelated_items(self):
        self.assertEqual(classify({
            "title": "MIT at COP31",
            "excerpt": "Climate finance and clean energy innovation.",
            "category": "research",
        }), "skip")
        self.assertNotEqual(classify({
            "title": "Gemini safeguards",
            "excerpt": "New artificial intelligence safety research.",
            "category": "research",
        }), "skip")

    def test_legacy_guide_without_source_line(self):
        row = self.db.execute("SELECT id FROM items WHERE category = 'guide'").fetchone()
        self.db.execute("UPDATE items SET body = ? WHERE id = ?", ("Try this\nTake care", row["id"]))
        self.db.commit()
        response = requests.get(f"{self.url}/item/{row['id']}")
        self.assertEqual(response.status_code, 200)
        self.assertIn("<b>Try this</b>", response.text)

    def test_feed_is_newest_first_and_recent(self):
        now = datetime(2026, 12, 29, tzinfo=timezone.utc)
        item = "<item><title>{0}</title><link>https://x/{0}</link><pubDate>{1} Dec 2026 00:00:00 GMT</pubDate></item>"
        rss = f"<rss><channel>{item.format('older', 25)}{item.format('new', 28)}{item.format('stale', 1)}</channel></rss>"
        self.assertEqual([x[0] for x in app.parse_feed(rss, now)], ["new", "older"])
        atom = ('<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>a</title><link href="https://x/a"/>'
                '<updated>2026-12-28T10:00:00Z</updated></entry></feed>')
        self.assertEqual(app.parse_feed(atom, now)[0][3][:10], "2026-12-28")

    def test_news_items_are_searchable_and_publishable_pages(self):
        now = datetime.now(timezone.utc).isoformat()
        cursor = self.db.execute(
            "INSERT INTO items (url, title, excerpt, source, category, added, published, topic, headline, simple, "
            "why, body, sector) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            ("https://example.test/news", "AI security update", "New privacy tools explained.",
             "Example Research", "private", now, now, "security", "AI security update",
             "New privacy tools explained.", "", "Details about privacy tools.", "private"))
        item_id = cursor.lastrowid
        self.db.commit()

        response = requests.get(self.url, params={"q": "AI privacy"})
        self.assertEqual(response.status_code, 200)
        self.assertIn(f"/item/{item_id}", response.text)
        self.assertIn(f"/item/{item_id}", requests.get(f"{self.url}/latest").text)
        self.assertIn(f"/item/{item_id}", requests.get(f"{self.url}/topic/security").text)
        self.assertIn(f"/item/{item_id}", requests.get(f"{self.url}/private").text)
        self.assertEqual(requests.get(f"{self.url}/item/{item_id}").status_code, 200)
        self.assertIn(f"/item/{item_id}", requests.get(f"{self.url}/sitemap.xml").text)
        self.assertNotIn(f"/item/{item_id}", requests.get(self.url, params={"q": "%"}).text)

    def test_collect_uses_configured_feeds(self):
        sources = json.loads((Path(__file__).parent / "sources.json").read_text())
        self.assertTrue(sources)
        now = datetime.now(timezone.utc)
        rss = (f"<rss><channel><item><title>AI research update</title><link>https://example.test/{now.timestamp()}</link>"
               f"<description>Artificial intelligence research</description><pubDate>{now.strftime('%a, %d %b %Y %H:%M:%S GMT')}</pubDate>"
               "</item></channel></rss>")
        response = Mock()
        response.content = rss.encode()
        response.raise_for_status.return_value = None
        with patch.object(app.requests, "get", return_value=response) as get:
            app.collect(self.db)
        self.assertEqual(get.call_count, len(sources))
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM health").fetchone()[0], len(sources))
        self.assertTrue(self.db.execute("SELECT 1 FROM items WHERE url LIKE 'https://example.test/%'").fetchone())

    def test_one_lesson_per_morning_slot_for_both_channels(self):
        sent = {"whatsapp": [], "facebook": []}
        keys = ("SITE_URL", "WHATSAPP", "FACEBOOK")
        previous = {key: os.environ.get(key) for key in keys}
        self.addCleanup(lambda: [
            os.environ.pop(key, None) if value is None else os.environ.__setitem__(key, value)
            for key, value in previous.items()])
        os.environ.update(SITE_URL=self.url, WHATSAPP="on", FACEBOOK="on")
        original_whatsapp, original_facebook = app.send_whatsapp, app.send_facebook
        app.send_whatsapp = lambda text, png: sent["whatsapp"].append(text)
        app.send_facebook = lambda text, png: sent["facebook"].append(text)
        self.addCleanup(setattr, app, "send_whatsapp", original_whatsapp)
        self.addCleanup(setattr, app, "send_facebook", original_facebook)
        day = (datetime.now(app.UAE) + timedelta(days=1)).replace(hour=8, minute=0)
        now = datetime.now(timezone.utc).isoformat()
        self.db.execute(
            "INSERT INTO items (url, title, excerpt, source, category, added, published, topic, headline, simple, "
            "why, body, sector) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            ("https://example.test/ai-news", "AI news headline", "A recent AI update.",
             "Example Research", "private", now, now, "innovation", "AI news headline",
             "A recent AI update.", "", "Details.", "private"))
        self.db.commit()
        for minutes in (0, 5, 24 * 60, 28 * 60):
            app.publish(self.db, day + timedelta(minutes=minutes))
        expected = [GUIDES[0][2], GUIDES[1][2], "AI news headline"]
        for channel in sent:
            self.assertEqual([text.split("\n")[0] for text in sent[channel]], expected)


if __name__ == "__main__":
    unittest.main()
