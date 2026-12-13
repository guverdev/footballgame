"""Start screen: white, with the hackathon sponsors' logos (replaces the
engine's intro01.png, which showed library logos and a beta disclaimer).

Run: tools/.venv/bin/python tools/intro_gen.py  (then tools/sync_data.sh)
Logos come from data/media/textures/sponsors/ (see CREDITOS.txt there).
"""
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SPONSORS = os.path.join(ROOT, "data", "media", "textures", "sponsors")
OUT = os.path.join(ROOT, "data", "media", "menu", "backgrounds", "intro01.png")
FONT = "/System/Library/Fonts/Avenir Next Condensed.ttc"
HEAVY = 8  # Avenir Next Condensed Heavy

# the menu draws pages in a 5:4 area (Gui2WindowManager), white bars around it
W, H = 1280, 1024
DARK = (14, 18, 28)


def logo(name):
    img = Image.open(os.path.join(SPONSORS, name))
    return img.convert("RGBA")


def fit(img, max_w, max_h):
    k = min(max_w / img.width, max_h / img.height)
    return img.resize((max(1, int(img.width * k)), max(1, int(img.height * k))), Image.LANCZOS)


def rounded_tile(size, colour, radius=28):
    tile = Image.new("RGBA", size, (0, 0, 0, 0))
    ImageDraw.Draw(tile).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius, fill=colour)
    return tile


def text_img(text, size, colour):
    f = ImageFont.truetype(FONT, size, index=HEAVY)
    box = f.getbbox(text)
    img = Image.new("RGBA", (box[2] - box[0] + 4, box[3] - box[1] + 4), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((2 - box[0], 2 - box[1]), text, font=f, fill=colour)
    return img


def side_by_side(a, b, gap):
    h = max(a.height, b.height)
    img = Image.new("RGBA", (a.width + gap + b.width, h), (0, 0, 0, 0))
    img.alpha_composite(a, (0, (h - a.height) // 2))
    img.alpha_composite(b, (a.width + gap, (h - b.height) // 2))
    return img


def round_photo(img, d):
    img = img.resize((d, d), Image.LANCZOS)
    mask = Image.new("L", (d, d), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, d - 1, d - 1), fill=255)
    img.putalpha(mask)
    return img


def build():
    cell_w, cell_h = 400, 270
    art_w, art_h = 350, 180
    # (artwork, tile colour or None for straight on white): as on the flyer
    pjg = side_by_side(fit(logo("pjgsystem.png"), 160, 160), text_img("PJG SYSTEM", 74, (20, 40, 90, 255)), 26)
    # Anthony: round photo, name on two lines, as on the flyer
    first = text_img("ANTHONY", 54, (20, 20, 24, 255))
    surname = text_img("BALDOCEDA", 54, (20, 20, 24, 255))
    two = Image.new("RGBA", (150 + 22 + max(first.width, surname.width), 150), (0, 0, 0, 0))
    two.alpha_composite(round_photo(logo("anthony.jpg"), 150), (0, 0))
    two.alpha_composite(first, (172, 75 - first.height - 5))
    two.alpha_composite(surname, (172, 80))
    sponsors = [
        (logo("pragmatic.png"), None),
        (logo("holistec.png"), None),          # navy square, keeps its own background
        (logo("gperu.png"), DARK),            # white lettering: on a dark tile
        (pjg, None),
        (logo("importking.png"), None),
        (two, None),
    ]
    img = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    x0 = (W - 3 * cell_w) // 2
    y0 = (H - 2 * cell_h) // 2
    for i, (art, tile) in enumerate(sponsors):
        cx = x0 + (i % 3) * cell_w + cell_w // 2
        cy = y0 + (i // 3) * cell_h + cell_h // 2
        art = fit(art, art_w - (60 if tile else 0), art_h - (60 if tile else 0))
        if tile:
            t = rounded_tile((art_w, art_h), tile + (255,))
            t.alpha_composite(art, ((art_w - art.width) // 2, (art_h - art.height) // 2))
            art = t
        img.alpha_composite(art, (cx - art.width // 2, cy - art.height // 2))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    img.convert("RGB").save(OUT)
    print("intro:", OUT)


if __name__ == "__main__":
    build()
