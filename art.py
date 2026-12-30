"""Original artwork, drawn in code so there are no image rights to clear.

Each picture shows what its item is about: every lesson has its own drawing, and news is matched
by the words in its headline.
"""
import functools, io, re
from PIL import Image, ImageDraw

THUMB_SIZE = (240, 240)   # shown at 72-200 px on the site
CARD_SIZE = (960, 504)    # social posts and link previews

W, A = "#ffffff", "#ffc247"  # figure and accent
TEAL, BLUE, PLUM, RUST, GREEN, SLATE, ROSE = "#0b6e62", "#2457a6", "#66408f", "#a9461f", "#3d6b2c", "#3b4a5a", "#9e2f55"


# Every motif draws on a 400 x 400 canvas: d is the drawer, c is the background colour.
def _line(d, pts, fill=W, width=22):
    d.line(pts, fill=fill, width=width, joint="curve")
    for x, y in (pts[0], pts[-1]):  # round ends
        d.ellipse((x - width / 2, y - width / 2, x + width / 2, y + width / 2), fill=fill)


def _box(d, xy, r=24, fill=W):
    d.rounded_rectangle(xy, r, fill=fill)


def _dot(d, x, y, r, fill=W):
    d.ellipse((x - r, y - r, x + r, y + r), fill=fill)


def document(d, c):
    _box(d, (105, 60, 295, 340))
    _dot(d, 155, 115, 24, c)
    for y, x in ((165, 260), (205, 240), (245, 260), (285, 210)):
        _line(d, [(140, y), (x, y)], c, 14)
    _dot(d, 295, 320, 46, A)
    _line(d, [(275, 320), (290, 335), (318, 305)], c, 12)


def quiz(d, c):
    _box(d, (70, 90, 250, 320))
    _box(d, (150, 60, 330, 290), fill=A)
    d.arc((200, 110, 280, 190), 180, 90, fill=c, width=22)
    _line(d, [(240, 188), (240, 212)], c)
    _dot(d, 240, 250, 14, c)


def voice(d, c):
    for i, h in enumerate((50, 110, 190, 90, 150, 70)):
        _line(d, [(80 + i * 48, 200 - h / 2), (80 + i * 48, 200 + h / 2)], A if i == 2 else W, 26)


def target(d, c):
    for r, fill in ((140, W), (100, c), (65, W), (28, A)):
        _dot(d, 190, 210, r, fill)
    _line(d, [(190, 210), (325, 75)], A, 16)
    d.polygon([(300, 60), (345, 55), (340, 100)], fill=A)


def mic(d, c):
    _box(d, (155, 55, 245, 235), 45)
    d.arc((115, 110, 285, 280), 0, 180, fill=A, width=22)
    _line(d, [(200, 280), (200, 335)], A)
    _line(d, [(140, 340), (260, 340)])


def sliders(d, c):
    for y, x in ((110, 260), (200, 130), (290, 225)):
        _line(d, [(70, y), (330, y)], W, 16)
        _dot(d, x, y, 34, A)


def bulb(d, c):
    _dot(d, 200, 165, 100)
    _box(d, (155, 235, 245, 290), 8)
    for y in (312, 345):
        _line(d, [(165, y), (235, y)], A, 18)
    _line(d, [(170, 165), (200, 200), (230, 165)], c, 14)
    _line(d, [(200, 200), (200, 260)], c, 14)


def magnifier(d, c):
    _dot(d, 170, 170, 112)
    _dot(d, 170, 170, 78, c)
    _line(d, [(252, 252), (335, 335)], A, 44)
    _line(d, [(130, 170), (160, 200), (212, 140)], W, 20)


def loop(d, c):
    d.arc((80, 80, 320, 320), 20, 160, fill=W, width=30)
    d.arc((80, 80, 320, 320), 200, 340, fill=A, width=30)
    d.polygon([(270, 120), (345, 90), (335, 180)], fill=A)
    d.polygon([(130, 280), (55, 310), (65, 220)], fill=W)


def key(d, c):
    _dot(d, 140, 200, 85)
    _dot(d, 120, 200, 30, c)
    _line(d, [(200, 200), (345, 200)], W, 36)
    _line(d, [(295, 205), (295, 260)], A, 30)
    _line(d, [(345, 205), (345, 245)], A, 30)


def mail(d, c):
    _box(d, (55, 105, 345, 300))
    _line(d, [(75, 125), (200, 220), (325, 125)], c, 18)
    _dot(d, 310, 285, 55, A)
    _box(d, (285, 280, 335, 318), 6, c)
    d.arc((292, 248, 328, 300), 180, 360, fill=c, width=10)


def hook(d, c):
    _box(d, (60, 70, 240, 185), 20)
    _line(d, [(80, 90), (150, 140), (220, 90)], c, 14)
    _line(d, [(290, 50), (290, 260)], A)
    d.arc((195, 195, 301, 345), 0, 180, fill=A, width=22)
    d.polygon([(178, 285), (212, 230), (232, 292)], fill=A)


def update(d, c):
    _dot(d, 200, 200, 135)
    _line(d, [(200, 280), (200, 125)], c, 32)
    _line(d, [(140, 180), (200, 120), (260, 180)], c, 32)


def cloud(d, c):
    for x, y, r in ((140, 200, 70), (225, 160, 90), (290, 215, 60)):
        _dot(d, x, y, r)
    _box(d, (80, 195, 345, 275), 40)
    _line(d, [(210, 345), (210, 215)], A, 28)
    _line(d, [(168, 255), (210, 212), (252, 255)], A, 28)


def pin(d, c):
    d.polygon([(105, 180), (295, 180), (200, 345)], fill=W)
    _dot(d, 200, 150, 105)
    _dot(d, 200, 150, 48, c)
    _dot(d, 200, 150, 22, A)


def share(d, c):
    _line(d, [(105, 200), (285, 95)], W, 20)
    _line(d, [(105, 200), (285, 305)], W, 20)
    for x, y, fill in ((105, 200, A), (290, 95, W), (290, 305, W)):
        _dot(d, x, y, 52, fill)


def lock(d, c):
    d.arc((125, 60, 275, 240), 180, 360, fill=A, width=34)
    _line(d, [(142, 150), (142, 200)], A, 34)
    _line(d, [(258, 150), (258, 200)], A, 34)
    _box(d, (90, 175, 310, 345))
    _dot(d, 200, 245, 28, c)
    _line(d, [(200, 255), (200, 300)], c, 20)


def wifi(d, c):
    for r, fill in ((170, W), (115, W), (60, A)):
        d.arc((200 - r, 290 - r, 200 + r, 290 + r), 222, 318, fill=fill, width=30)
    _dot(d, 200, 292, 26, A)


def phone(d, c):
    _box(d, (115, 40, 285, 360), 36)
    _box(d, (132, 80, 268, 310), 10, c)
    _line(d, [(175, 335), (225, 335)], c, 10)


def otp(d, c):
    phone(d, c)
    _box(d, (70, 150, 330, 230), 22, A)
    for x in (115, 172, 229, 286):
        _dot(d, x, 190, 15, c)


def sim(d, c):
    d.polygon([(100, 60), (250, 60), (310, 120), (310, 340), (100, 340)], fill=W)
    _box(d, (140, 160, 270, 290), 16, A)
    _line(d, [(140, 225), (270, 225)], c, 8)
    _line(d, [(205, 160), (205, 290)], c, 8)


def second_check(d, c):
    _line(d, [(55, 205), (120, 270), (245, 130)], W, 34)
    _line(d, [(160, 250), (195, 285), (340, 130)], A, 34)


def shield(d, c):
    d.polygon([(200, 45), (335, 95), (320, 245), (200, 355), (80, 245), (65, 95)], fill=W)
    _line(d, [(135, 200), (185, 250), (270, 150)], c, 30)


def scam(d, c):
    d.polygon([(200, 55), (355, 325), (45, 325)], fill=A)
    _line(d, [(200, 150), (200, 232)], c, 32)
    _dot(d, 200, 282, 18, c)


def chat(d, c):
    _box(d, (55, 75, 275, 230), 40)
    d.polygon([(90, 215), (80, 285), (160, 225)], fill=W)
    _box(d, (140, 180, 345, 310), 40, A)
    d.polygon([(320, 295), (330, 355), (260, 305)], fill=A)
    for x in (195, 243, 291):
        _dot(d, x, 245, 13, c)


def robot(d, c):
    _line(d, [(200, 120), (200, 65)], W, 14)
    _dot(d, 200, 62, 24, A)
    _box(d, (80, 115, 320, 315), 50)
    for x in (148, 252):
        _dot(d, x, 195, 30, c)
    _line(d, [(160, 262), (240, 262)], c, 18)
    for x in (58, 342):
        _line(d, [(x, 190), (x, 240)], A, 24)


def chip(d, c):
    for v in (140, 200, 260):
        _line(d, [(v, 55), (v, 345)], W, 16)
        _line(d, [(55, v), (345, v)], W, 16)
    _box(d, (95, 95, 305, 305), 28)
    _box(d, (150, 150, 250, 250), 14, A)


def health(d, c):
    _box(d, (150, 60, 250, 340), 30)
    _box(d, (60, 150, 340, 250), 30)
    _line(d, [(85, 200), (150, 200), (175, 155), (220, 250), (245, 200), (315, 200)], c, 14)


def money(d, c):
    for x, top in ((110, 230), (200, 170), (290, 110)):
        for y in range(330, top - 1, -40):
            d.ellipse((x - 42, y - 22, x + 42, y + 14), fill=A if y - 40 < top else W, outline=c, width=6)


def briefcase(d, c):
    d.rounded_rectangle((145, 75, 255, 170), 22, outline=W, width=24)
    _box(d, (60, 125, 340, 330), 32)
    _line(d, [(60, 215), (340, 215)], c, 14)
    _box(d, (175, 190, 225, 245), 10, A)


def cap(d, c):
    d.pieslice((105, 140, 295, 310), 0, 180, fill=W)
    d.polygon([(200, 85), (370, 165), (200, 245), (30, 165)], fill=W, outline=c)
    _line(d, [(320, 188), (320, 290)], A, 14)
    _dot(d, 320, 305, 24, A)


def leaf(d, c):
    top = [(80 + 250 * t, 320 - 250 * t - 110 * (4 * t * (1 - t)) ** .8) for t in (i / 40 for i in range(41))]
    bottom = [(80 + 250 * t + 110 * (4 * t * (1 - t)) ** .8, 320 - 250 * t) for t in (i / 40 for i in range(41))]
    d.polygon(top + bottom[::-1], fill=W)
    _line(d, [(70, 340), (270, 130)], c, 16)
    for x, y in ((150, 256), (205, 198)):
        _line(d, [(x, y), (x - 5, y - 55)], c, 11)
        _line(d, [(x, y), (x + 55, y + 3)], c, 11)
    _line(d, [(55, 355), (90, 320)], A, 20)


def code(d, c):
    _line(d, [(135, 115), (55, 200), (135, 285)], W, 30)
    _line(d, [(265, 115), (345, 200), (265, 285)], W, 30)
    _line(d, [(230, 90), (170, 310)], A, 28)


def picture(d, c):
    _box(d, (55, 80, 345, 320))
    _dot(d, 265, 150, 32, A)
    d.polygon([(75, 300), (165, 165), (235, 260), (270, 220), (325, 300)], fill=c)


def scales(d, c):
    _line(d, [(200, 75), (200, 320)])
    _line(d, [(80, 115), (320, 115)])
    _line(d, [(130, 335), (270, 335)])
    for x in (80, 320):
        _line(d, [(x - 48, 215), (x, 115), (x + 48, 215)], W, 8)
        d.pieslice((x - 55, 170, x + 55, 260), 0, 180, fill=A)


def car(d, c):
    d.polygon([(110, 200), (140, 120), (260, 120), (300, 200)], fill=W)
    _box(d, (50, 185, 350, 280), 36)
    for x in (120, 280):
        _dot(d, x, 285, 40, A)
        _dot(d, x, 285, 15, c)


def flask(d, c):
    d.polygon([(165, 70), (235, 70), (235, 165), (325, 320), (310, 345), (90, 345), (75, 320), (165, 165)], fill=W)
    d.polygon([(128, 250), (272, 250), (315, 325), (85, 325)], fill=A)
    _line(d, [(145, 68), (255, 68)])


def chart(d, c):
    for x, top in ((90, 250), (170, 195), (250, 140)):
        _box(d, (x, top, x + 55, 335), 10)
    _line(d, [(70, 215), (165, 140), (215, 165), (325, 70)], A, 18)
    d.polygon([(290, 55), (350, 48), (342, 108)], fill=A)


def spark(d, c):
    for cx, cy, r, fill in ((180, 210, 150, W), (310, 90, 62, A)):
        k = r * .22
        d.polygon([(cx, cy - r), (cx + k, cy - k), (cx + r, cy), (cx + k, cy + k),
                   (cx, cy + r), (cx - k, cy + k), (cx - r, cy), (cx - k, cy - k)], fill=fill)


def city(d, c):
    for x, top, width in ((55, 220, 60), (125, 150, 55), (290, 190, 60)):
        _box(d, (x, top, x + width, 340), 8)
    d.polygon([(190, 340), (205, 130), (228, 50), (250, 130), (275, 340)], fill=W)
    _dot(d, 90, 100, 38, A)
    _line(d, [(40, 345), (360, 345)], A, 14)


MOTIFS = {f.__name__.replace("_", "-"): (f, colour) for f, colour in (
    (document, TEAL), (quiz, PLUM), (voice, ROSE), (target, BLUE), (mic, TEAL), (sliders, PLUM), (bulb, RUST),
    (magnifier, SLATE), (loop, TEAL), (key, BLUE), (mail, TEAL), (hook, RUST), (update, GREEN), (cloud, BLUE),
    (pin, ROSE), (share, PLUM), (lock, SLATE), (wifi, TEAL), (phone, SLATE), (otp, BLUE), (sim, PLUM),
    (second_check, GREEN), (shield, TEAL), (scam, RUST), (chat, TEAL), (robot, BLUE), (chip, SLATE),
    (health, ROSE), (money, GREEN), (briefcase, BLUE), (cap, PLUM), (leaf, GREEN), (code, SLATE),
    (picture, RUST), (scales, SLATE), (car, BLUE), (flask, PLUM), (chart, TEAL), (spark, ROSE), (city, RUST))}

LESSONS = {
    "cv-bullets": "document", "quiz-me": "quiz", "voice-clone": "voice", "be-specific": "target",
    "mock-interview": "mic", "set-tone": "sliders", "explain-simply": "bulb", "check-story": "magnifier",
    "refine": "loop", "passkeys": "key", "email-lock": "mail", "phishing": "hook", "auto-updates": "update",
    "backups": "cloud", "find-device": "pin", "verify-share": "share", "unique-passwords": "lock",
    "public-wifi": "wifi", "otp": "otp", "sim-swap": "sim", "second-check": "second-check",
}

TOPIC_MOTIF = {
    "agents": "robot", "chatbots": "chat", "guides": "bulb", "tools": "spark", "work": "briefcase",
    "grow": "target", "education": "cap", "health": "health", "business": "chart", "finance": "money",
    "creative": "picture", "coding": "code", "security": "lock", "safety": "shield", "policy": "scales",
    "robotics": "car", "hardware": "chip", "environment": "leaf", "science": "flask", "innovation": "spark",
    "uae": "city", "jobs": "briefcase", "students": "cap", "daily": "chat", "cyber": "shield",
    "skills": "code", "aware": "magnifier",
}

# Checked in order against the headline; the first match wins.
WORDS = [(motif, re.compile(rf"\b(?:{words})\b", re.I)) for motif, words in (
    ("scam", "scams?|fraud|deepfakes?|phishing|fake"),
    ("lock", "passwords?|privacy|encrypt\\w*"),
    ("shield", "cyber\\w*|security|hack\\w*|safety|safeguards?"),
    ("health", "health\\w*|medical|medicine|hospitals?|patients?|disease|cancer|doctors?|food"),
    ("car", "cars?|vehicles?|self-driving|robotaxi|transport|drones?|flights?|spaceflight"),
    ("robot", "robots?|robotics|agents?|agentic"),
    ("chip", "chips?|gpus?|semiconductors?|data cent(?:re|er)s?|compute|quantum"),
    ("cap", "schools?|students?|universit\\w*|education|teachers?|classroom"),
    ("leaf", "climate|energy|water|environment\\w*|sustainab\\w*|solar|farm\\w*"),
    ("scales", "laws?|court|lawsuit|sues?|regulat\\w*|policy|government|justice"),
    ("money", "bank\\w*|financ\\w*|payments?|invest\\w*|fund\\w*|econom\\w*|pric\\w*"),
    ("briefcase", "jobs?|careers?|workers?|workplace|hiring|employ\\w*"),
    ("code", "code|coding|developers?|programming|open[- ]source|api"),
    ("voice", "voice|audio|speech|music"),
    ("picture", "images?|video|photo\\w*|art|design"),
    ("flask", "research\\w*|scien\\w*|scientists?|study|discover\\w*"),
    ("chat", "chatbots?|chatgpt|claude|gemini|copilot|assistant"),
)]


def motif_for(row):
    """The drawing that matches an item."""
    url = row["url"]
    if url.startswith("guide:") and url[6:] in LESSONS:
        return LESSONS[url[6:]]
    text = f"{row['title']} {row['headline']}"
    for motif, pattern in WORDS:
        if pattern.search(text):
            return motif
    return TOPIC_MOTIF.get(row["topic"], "spark")


def draw(motif, size=800, circle=True):
    """The drawing on its own background, as a square image."""
    paint, colour = MOTIFS[motif]
    img = Image.new("RGB", (400, 400), colour)
    d = ImageDraw.Draw(img)
    if circle:
        d.ellipse((230, -90, 490, 170), fill=_lighten(colour))
    paint(d, colour)
    if size == 400:
        return img
    return img.resize((size, size), Image.Resampling.LANCZOS)


def _lighten(colour, amount=.09):
    return "#" + "".join(f"{round(v + (255 - v) * amount):02x}" for v in bytes.fromhex(colour[1:]))


def to_png(img, colors=64):
    out = io.BytesIO()
    img.quantize(colors=colors, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(
        out, "PNG", optimize=True)
    return out.getvalue()


@functools.lru_cache(maxsize=None)
def art_png(name):
    """A small thumbnail by motif name, or by topic name for old links."""
    motif = name if name in MOTIFS else TOPIC_MOTIF.get(name, "spark")
    return to_png(draw(motif, 800).resize(THUMB_SIZE, Image.Resampling.LANCZOS))
