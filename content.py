"""Plain-language explanations and picture cards."""
import re, textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from art import CARD_SIZE, MOTIFS, TOPIC_MOTIF, draw, to_png


# key: (label, keywords). The first topic with the most matches wins; add your own freely.
_T = {
 "agents": ("AI agents and automation", "agent|agents|automat|workflow"),
 "chatbots": ("Chatbots and generative AI", "chatbot|chatgpt|claude|gemini|copilot|generative|llm|language model"),
 "guides": ("How-to guides", "how to|guide|tutorial|tips|step-by-step|trick|life hack|productivity hack|prompt"),
 "tools": ("AI tools and apps", "tool|tools|app|apps|software|platform"),
 "work": ("Work and careers", "job|jobs|career|worker|workplace|productivity|employee"),
 "grow": ("Learning and self-improvement", "learn|skill|course|training|habit|self-improvement"),
 "education": ("Education", "school|student|teacher|university|education|classroom"),
 "health": ("Health and medicine", "health|medical|patient|disease|drug|doctor|cancer"),
 "business": ("Business and startups", "business|startup|company|entrepreneur|market|customer"),
 "finance": ("Money and finance", "bank|finance|financial|payment|invest|economy"),
 "creative": ("Art, media and design", "art|music|video|image|design|writing|media"),
 "coding": ("Coding and developers", "code|coding|developer|programming"),
 "security": ("Security and privacy", "security|cyber|privacy|scam|deepfake|fraud"),
 "safety": ("Ethics and safety", "ethic|safety|bias|trust|risk|misinformation"),
 "policy": ("Laws and policy", "law|regulation|policy|court|legislation|governance"),
 "robotics": ("Robots and vehicles", "robot|drone|autonomous|self-driving|vehicle"),
 "hardware": ("Chips and computing", "chip|hardware|semiconductor|quantum|data cent"),
 "environment": ("Energy and environment", "energy|climate|environment|water|farm"),
 "science": ("Science and research", "research|scientist|study|discover|physics|biology"),
 "innovation": ("Innovation and tech", "innovation|invention|invent|breakthrough|prototype|technology|digital|smart"),
 "uae": ("AI and innovation in the UAE", ""),
 "jobs": ("Jobs", ""),
 "students": ("Students", ""),
 "daily": ("Daily life", ""),
 "cyber": ("Cyber security", ""),
 "skills": ("Tech skills", ""),
 "aware": ("Stay informed", ""),
}
TOPICS = {key: label for key, (label, _) in _T.items()}
GLOSSARY = {
 "AI agent": "software that carries out a task in steps for you",
 "chatbot": "a program you can talk to by typing or speaking",
 "generative AI": "AI that creates text, pictures, sound or code",
 "LLM": "the kind of AI model behind most chatbots",
 "machine learning": "computers learning patterns from examples",
 "prompt": "the instruction you give an AI",
 "automation": "letting software do a repeated task",
 "algorithm": "a set of steps a computer follows",
 "deepfake": "fake video or audio made to look real",
 "open source": "code that anyone can view and use under its licence",
 "API": "a way for two programs to talk to each other",
 "neural network": "a computer model loosely inspired by brain cells",
}
SIMPLER = {"utilize": "use", "utilise": "use", "leverage": "use", "facilitate": "help", "commence": "start",
           "approximately": "about", "demonstrate": "show", "numerous": "many", "enhance": "improve",
           "implement": "put in place", "endeavour": "effort", "prior to": "before", "in order to": "to"}
CEREMONY = r"\b(receives|condolences|congratulat|state visit|greetings|wedding|funeral)"

# The site's test: does this help someone learn, improve, or keep up with AI and new inventions?
FOCUS = (r"\b(ai\b|artificial intelligence|machine learning|innovat|invent|research|learn|training|skills?\b|"
         r"course|student|digital|technolog|smart|robot)")
AI_SIGNAL = r"\b(ai|artificial intelligence|machine learning|llm|chatgpt|claude|gemini|copilot|openai|deepmind)\b"
CORPORATE = r"\b(funding round|raises \$|earnings|quarterly results|appoints|acquisition|acquires|shareholding)"

def classify(row):
    text = f"{row['title']} {row['excerpt']}".lower()
    ai = re.search(r"\b(ai|artificial intelligence|machine learning|llm)\b", text)
    if re.search(r"[\u0600-\u06ff]", row["title"]):
        return "skip"  # English only
    if row["category"] == "research" and not re.search(AI_SIGNAL, text):
        return "skip"
    if row["category"] == "uae" and (re.search(CEREMONY, text) or not re.search(FOCUS, text)):
        return "skip"
    if row["category"] not in ("uae", "guide") and re.search(CORPORATE, text):
        return "skip"
    if row["category"] == "uae" and not ai:
        return "uae"
    scores = {key: len(re.findall(rf"\b(?:{words})", text)) for key, (_, words) in _T.items() if words}
    best = max(scores, key=scores.get)
    return best if scores[best] else ("uae" if row["category"] == "uae" else "innovation")


def plain_words(text):
    for hard, easy in SIMPLER.items():
        text = re.sub(rf"\b{hard}\b", easy, text, flags=re.I)
    return " ".join(re.split(r"(?<=[.!?])\s+", text.strip())[:2])


def glossary(text):
    """Up to two hard words in the item, each with a one-line meaning."""
    found = [f"{term}: {meaning}" for term, meaning in GLOSSARY.items()
             if re.search(rf"\b{term}s?\b", text, re.I)]
    return "; ".join(found[:2])


def explain(row):
    """Sort an item into a subject and shorten its text, using fixed rules."""
    return {"topic": classify(row), "headline": row["title"], "simple": plain_words(row["excerpt"]),
            "why": glossary(f"{row['title']} {row['excerpt']}")}


def _font(name, size):
    try:
        font = ImageFont.truetype(str(Path(__file__).parent / "static" / f"{name}.woff2"), size)
        if name == "body":
            font.set_variation_by_axes([600])
        return font
    except OSError:  # Pillow built without WOFF2 support
        return ImageFont.load_default(size)


LESSON_AREAS = {"jobs": "Jobs", "students": "Students", "safety": "AI scams", "daily": "Daily life",
                "cyber": "Cyber security", "skills": "Tech skills", "aware": "Stay informed"}


def label_for(topic, category=""):
    """The subject shown to readers. Lessons use their area name."""
    return (category == "guide" and LESSON_AREAS.get(topic)) or TOPICS[topic]


def card_png(headline, topic, motif=None, label=None):
    """The picture that goes with a social post: the headline beside the item's drawing."""
    motif = motif or TOPIC_MOTIF.get(topic, "spark")
    colour = MOTIFS[motif][1]
    headline = textwrap.shorten(headline, width=84, placeholder="…")
    img = Image.new("RGB", CARD_SIZE, colour)
    img.paste(draw(motif, 400, circle=False), (CARD_SIZE[0] - 400, 52))
    d = ImageDraw.Draw(img)
    d.text((52, 44), label or TOPICS[topic], font=_font("body", 27), fill="#ffc247")
    for size, width in ((60, 16), (50, 19), (42, 23)):
        font = _font("display", size)
        lines = textwrap.wrap(headline, width)
        if len(lines) <= 4 and all(d.textlength(line, font=font) <= 490 for line in lines):
            break
    d.multiline_text((52, 110), "\n".join(lines[:5]), font=font, fill="#ffffff", spacing=12)
    d.text((52, 442), "Yotweek", font=_font("display", 34), fill="#ffffff")
    return to_png(img, 128)
