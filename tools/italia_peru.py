# Italia vs Peru for the hackathon build: own emblems (not the federations' crests), classic kits,
# and the back of Baggio's shirt (name and 10) as an overlay for the "messi" GLB body.
# Usage: cd tools && .venv/bin/python italia_peru.py     (then tools/sync_data.sh)
import os
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
TEAMS = os.path.join(ROOT, "databases", "default", "images_teams", "selecciones")
FONTS = os.path.join(ROOT, "media", "fonts", "barlow")
GLB = os.path.join(ROOT, "media", "objects", "players", "glb", "messi")
os.makedirs(TEAMS, exist_ok=True)

BLUE, WHITE, RED, GREEN, INK = (24, 84, 196), (250, 250, 250), (214, 28, 40), (0, 140, 70), (14, 22, 40)


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


def shield(size=512):
    mask = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(mask)
    s = size
    d.polygon([(s * .12, s * .08), (s * .88, s * .08), (s * .88, s * .56), (s * .5, s * .95), (s * .12, s * .56)], fill=255)
    return mask


def emblem(name, base, word, word_fill, decorate):
    s = 512
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    body = Image.new("RGBA", (s, s), base + (255,))
    decorate(ImageDraw.Draw(body), s)
    d = ImageDraw.Draw(body)
    f = font("BarlowCondensed-ExtraBold.ttf", 96)
    d.text((s // 2, int(s * .20)), word, font=f, fill=word_fill, anchor="mm")
    m = shield(s)
    edge = Image.new("RGBA", (s, s), INK + (255,))
    grown = m.resize((s + 28, s + 28)).crop((14, 14, s + 14, s + 14))
    img.paste(edge, (0, 0), grown)
    img.paste(body, (0, 0), m)
    img.resize((128, 128), Image.LANCZOS).save(os.path.join(TEAMS, name))


def italy(d, s):
    w = s * .76 / 3
    for i, c in enumerate((GREEN, WHITE, RED)):
        d.rectangle((s * .12 + i * w, s * .34, s * .12 + (i + 1) * w, s * .62), fill=c + (255,))


def peru(d, s):
    d.polygon([(s * .12, s * .34), (s * .30, s * .34), (s * .88, s * .86), (s * .88, s * 1.0), (s * .70, s * 1.0), (s * .12, s * .50)], fill=RED + (255,))


emblem("italia_logo.png", BLUE, "ITALIA", WHITE, italy)
emblem("peru_logo.png", WHITE, "PERÚ", RED, peru)

# league tile
tile = Image.new("RGBA", (256, 256), INK + (255,))
d = ImageDraw.Draw(tile)
d.text((128, 104), "ITALIA", font=font("BarlowCondensed-ExtraBold.ttf", 64), fill=WHITE, anchor="mm")
d.text((128, 164), "PERÚ", font=font("BarlowCondensed-ExtraBold.ttf", 64), fill=(191, 255, 100), anchor="mm")
tile.save(os.path.join(ROOT, "databases", "default", "images_competitions", "selecciones.png"))

# classic (non GLB) kits: the old kits in the national colours
old = os.path.join(ROOT, "databases", "default", "images_teams", "primeradivision")
for n in ("01", "02"):
    src = Image.open(os.path.join(old, "fcbarcelona_kit_%s.png" % n)).convert("RGBA")
    grey = ImageOps.grayscale(src.convert("RGB"))
    tint = ImageOps.colorize(grey, (6, 20, 60), (60, 130, 255))
    tint.putalpha(src.getchannel("A"))
    tint.save(os.path.join(TEAMS, "italia_kit_%s.png" % n))
    Image.open(os.path.join(old, "realmadrid_kit_%s.png" % n)).save(os.path.join(TEAMS, "peru_kit_%s.png" % n))

# Baggio's back. messi_kit1.png stores the shirt upside down: its own print (number over name in
# the file) sits in x 660-880, y 315-560. Drawn upright here, then turned over.
box_w, box_h = 320, 290
up = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
d = ImageDraw.Draw(up)
d.text((box_w // 2, 36), "BAGGIO", font=font("BarlowCondensed-ExtraBold.ttf", 84), fill=WHITE + (255,), anchor="mm")
d.text((box_w // 2, 182), "10", font=font("BarlowCondensed-ExtraBold.ttf", 230), fill=WHITE + (255,), anchor="mm")
overlay = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
overlay.paste(ImageOps.flip(up), (770 - box_w // 2, 290))
overlay.save(os.path.join(GLB, "baggio_back.png"))
print("italia_peru: emblems, league tile, classic kits, baggio_back.png")
