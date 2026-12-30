"""Original flat artwork for each area, drawn in code so there are no image rights to clear."""
import io
from PIL import Image, ImageDraw

IMAGE_SIZE = (960, 504)
COLOURS = {"jobs": "#4338ca", "students": "#047857", "safety": "#b91c1c", "daily": "#b45309",
           "cyber": "#0e7490", "skills": "#6d28d9", "aware": "#be185d"}
W = "#ffffff"


def art_png(area):
    c = COLOURS.get(area, "#4338ca")
    img = Image.new("RGB", (1200, 630), c)
    d = ImageDraw.Draw(img, "RGBA")
    for box in ((-150, 330, 350, 830), (850, -220, 1400, 330), (760, 420, 940, 600)):
        d.ellipse(box, fill=(255, 255, 255, 32))
    if area == "jobs":
        d.rounded_rectangle((500, 160, 700, 280), 30, outline=W, width=28)
        d.rounded_rectangle((390, 220, 810, 490), 36, fill=W)
        d.rectangle((390, 325, 810, 345), fill=c)
    elif area == "students":
        d.polygon([(600, 190), (900, 300), (600, 410), (300, 300)], fill=W)
        d.pieslice((440, 300, 760, 500), 0, 180, fill=W)
        d.line((850, 320, 850, 450), fill=W, width=16)
    elif area in ("safety", "cyber"):
        d.polygon([(600, 130), (800, 200), (780, 390), (600, 510), (420, 390), (400, 200)], fill=W)
        d.line((510, 310, 575, 375, 700, 250), fill=c, width=38, joint="curve")
    elif area == "daily":
        d.rounded_rectangle((370, 170, 830, 430), 70, fill=W)
        d.polygon([(460, 420), (440, 520), (560, 425)], fill=W)
        for x in (490, 600, 710):
            d.ellipse((x - 30, 270, x + 30, 330), fill=c)
    elif area == "skills":
        d.rounded_rectangle((390, 180, 810, 440), 24, fill=W)
        d.line((470, 250, 540, 310, 470, 370), fill=c, width=28, joint="curve")
        d.line((580, 375, 720, 375), fill=c, width=28)
        d.rounded_rectangle((320, 450, 880, 490), 20, fill=W)
    else:
        d.ellipse((420, 140, 700, 420), outline=W, width=44)
        d.line((660, 380, 800, 510), fill=W, width=60)
    out = io.BytesIO()
    img.resize(IMAGE_SIZE, Image.Resampling.LANCZOS).quantize(
        colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE
    ).save(out, "PNG", optimize=True)
    return out.getvalue()
