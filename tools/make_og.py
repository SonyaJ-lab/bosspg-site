"""Make assets/og.png, the image shown when a bosspg.com link is shared."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
W, H = 1200, 630
INK, PURPLE, GRAY, WHITE = (20, 20, 20), (214, 169, 255), (152, 160, 172), (255, 255, 255)
FONTS = Path("C:/Windows/Fonts")


def font(names, size):
    for n in names:
        p = FONTS / n
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


img = Image.new("RGB", (W, H), INK)
d = ImageDraw.Draw(img)
d.rectangle([0, 0, W, 14], fill=PURPLE)
serif = font(["georgiab.ttf", "georgia.ttf"], 78)
sans = font(["segoeuib.ttf", "arialbd.ttf"], 34)
small = font(["segoeui.ttf", "arial.ttf"], 30)
d.text((80, 150), "Boss Property Group", font=serif, fill=WHITE)
d.rectangle([80, 270, 150, 276], fill=PURPLE)
d.text((80, 310), "Sell direct for cash, or list with a licensed broker.", font=sans, fill=WHITE)
d.text((80, 368), "Fulton, Gwinnett, Cobb, Hall and Forsyth counties", font=small, fill=GRAY)
d.text((80, 500), "bosspg.com   |   Call or text (470) 570-3320", font=small, fill=PURPLE)
img.save(ROOT / "assets" / "og.png", optimize=True)
print("saved", ROOT / "assets" / "og.png")
