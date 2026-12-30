"""Short tips written in our own words, each linked to its outside source. Edit tips.json."""
import json
from pathlib import Path

GUIDES = [(t["slug"], t["area"], t["title"], t["tip"], ("Copy this: " if t["area"] in ("jobs", "students", "daily") else "Do this: ") + t["prompt"],
           f"Why it helps: {t['why']} Watch out: {t['watch']}\n{t['source']}|{t['url']}")
          for t in json.loads((Path(__file__).parent / "tips.json").read_text(encoding="utf-8"))]
