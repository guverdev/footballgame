#!/usr/bin/env python3
"""Generates the stadium textures that replace the stock ones.

Run with the project venv:
    tools/.venv/bin/python tools/assets.py [ads|crowd|tifo|all]

Everything is written under data/media/. Copy data/ into build/ afterwards
(tools/sync_data.sh does that).
"""
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MEDIA = os.path.join(ROOT, "data", "media")

FONT_CONDENSED = "/System/Library/Fonts/Avenir Next Condensed.ttc"
FONT_WIDE = "/System/Library/Fonts/Avenir Next.ttc"
# Index 0 of the Avenir Next collections is Bold; 8 is Heavy.
HEAVY = 8
BOLD = 0

LIME = (191, 255, 100)
WHITE = (255, 255, 255)
INK = (10, 12, 14)


def font(path, index, size):
    return ImageFont.truetype(path, size, index=index)


def fit_font(draw, text, path, index, max_w, max_h):
    size = max_h
    while size > 8:
        f = font(path, index, size)
        x0, y0, x1, y1 = draw.textbbox((0, 0), text, font=f)
        if x1 - x0 <= max_w and y1 - y0 <= max_h:
            return f
        size -= 2
    return font(path, index, 8)


def draw_centered(draw, box, text, f, fill):
    x0, y0, x1, y1 = box
    bx0, by0, bx1, by1 = draw.textbbox((0, 0), text, font=f)
    w, h = bx1 - bx0, by1 - by0
    draw.text((x0 + (x1 - x0 - w) / 2 - bx0, y0 + (y1 - y0 - h) / 2 - by0), text, font=f, fill=fill)


def led_finish(img, glow=True):
    """Glow, then a faint LED dot grid so the board reads as a screen up close."""
    if glow:
        blur = img.filter(ImageFilter.GaussianBlur(6))
        img = Image.blend(img, Image.eval(blur, lambda v: min(255, int(v * 1.4))), 0.25)
        img = Image.composite(img, blur, Image.new("L", img.size, 200))
    px = img.load()
    w, h = img.size
    for y in range(h):
        row_dim = 0.88 if y % 4 == 3 else 1.0
        for x in range(0, w, 4):
            for dx in (3,):
                if x + dx < w:
                    r, g, b = px[x + dx, y]
                    px[x + dx, y] = (int(r * 0.88), int(g * 0.88), int(b * 0.88))
        if row_dim < 1.0:
            for x in range(w):
                r, g, b = px[x, y]
                px[x, y] = (int(r * row_dim), int(g * row_dim), int(b * row_dim))
    return img


# --- ad boards (Football Lab style: scrolling LED text) --------------------

# Football Lab, render/stadium.js: dark green LED, lime / white / yellow text,
# and "¡GOOOOL!" in yellow and white on black after a goal.
FL_LINES = ["FOOTBALL LAB", "7 VS 7", "JUEGO LIMPIO", "VAMOS LOCAL", "RIVAL PRESENTE", "FÚTBOL Y FÍSICA"]
FL_BG = (6, 35, 27)
FL_FG = [(191, 255, 100), (255, 255, 255), (244, 211, 60)]
GOAL_LINES = ["¡GOOOOL!"]
GOAL_BG = (11, 11, 11)
GOAL_FG = [(255, 225, 74), (255, 255, 255)]

BOARD_PX_PER_M = 128  # boards are 1 m tall, 128 px


def led_strip(lines, bg, fg, height, width):
    """A seamless strip: text repeats until the strip is full, then the
    strip is cut where the pattern restarts so it can wrap around."""
    probe = Image.new("RGB", (10, 10))
    pd = ImageDraw.Draw(probe)
    f = font(FONT_CONDENSED, HEAVY, int(height * 0.62))
    gap = int(height * 1.1)
    widths = [pd.textbbox((0, 0), t, font=f)[2] for t in lines]
    period = sum(widths) + gap * len(lines)
    reps = max(1, round(width / period))
    width = period * reps
    img = Image.new("RGB", (width, height), bg)
    d = ImageDraw.Draw(img)
    x = gap // 2
    i = 0
    for _ in range(reps):
        for t, w in zip(lines, widths):
            col = fg[i % len(fg)]
            bx0, by0, bx1, by1 = d.textbbox((0, 0), t, font=f)
            d.text((x - bx0, (height - (by1 - by0)) / 2 - by0), t, font=f, fill=col)
            x += w + gap
            i += 1
    return led_finish(img)


# --- sponsors (hackathon Ready Set Go!, logos from the user's flyer) -------

SPONSORS_DIR = os.path.join(MEDIA, "textures", "sponsors")
TILE_WHITE = (255, 255, 255)
TILE_NAVY = (1, 1, 53)      # Holistec's own background
TILE_DARK = (27, 27, 32)    # flyer's dark tile (#1b1b20)
PJG_INK = (12, 24, 48)      # flyer's PJG text colour (#0c1830)


def sponsor_logo(name):
    im = Image.open(os.path.join(SPONSORS_DIR, name)).convert("RGBA")
    return im.crop(im.getchannel("A").getbbox())


def trim_background(im, bg, tol=24):
    """Crop the margin of a logo that carries its own flat background."""

    a = np.asarray(im.convert("RGB")).astype(int)
    diff = np.abs(a - np.array(bg)).sum(axis=2) > tol
    ys, xs = np.nonzero(diff)
    return im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))


def fit(im, max_w, max_h):
    s = min(max_w / im.width, max_h / im.height)
    return im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)


def rounded_tile(w, h, colour, radius):
    tile = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(tile).rounded_rectangle((0, 0, w - 1, h - 1), radius, fill=colour + (255,))
    return tile


def logo_tile(logo, colour, h, pad_x, pad_y, aspect_max=None):
    """A logo on a coloured tile; the logo keeps its aspect ratio."""
    inner_h = h - 2 * pad_y
    lg = fit(logo, 10 ** 6 if aspect_max is None else inner_h * aspect_max, inner_h)
    tile = rounded_tile(lg.width + 2 * pad_x, h, colour, max(2, h // 14))
    tile.alpha_composite(lg, (pad_x, (h - lg.height) // 2))
    return tile


def text_beside(icon, text, colour, ink, h, pad_x, pad_y, font_path, font_index, round_icon=False):
    """Icon (or round portrait) followed by one line of text, on a tile."""
    inner_h = h - 2 * pad_y
    ic = fit(icon, inner_h, inner_h)
    if round_icon:
        mask = Image.new("L", (ic.width * 4, ic.height * 4), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, mask.width - 1, mask.height - 1), fill=255)
        ic.putalpha(mask.resize(ic.size, Image.LANCZOS))
    probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    f = font(font_path, font_index, max(8, int(h * 0.46)))
    x0, y0, x1, y1 = probe.textbbox((0, 0), text, font=f)
    gap = max(3, h // 10)
    w = pad_x + ic.width + gap + (x1 - x0) + pad_x
    tile = rounded_tile(w, h, colour, max(2, h // 14))
    tile.alpha_composite(ic, (pad_x, (h - ic.height) // 2))
    d = ImageDraw.Draw(tile)
    d.text((pad_x + ic.width + gap - x0, (h - (y1 - y0)) / 2 - y0), text, font=f, fill=ink)
    return tile


def sponsor_tiles(h):
    """One tile per sponsor, h pixels tall, in the order of the flyer."""
    pad_y = max(2, h // 9)
    pad_x = max(4, h // 6)
    holistec = Image.open(os.path.join(SPONSORS_DIR, "holistec.png")).convert("RGBA")
    holistec = trim_background(holistec, TILE_NAVY)
    importking = Image.open(os.path.join(SPONSORS_DIR, "importking.png")).convert("RGBA")
    importking = trim_background(importking, (255, 255, 255))
    anthony = Image.open(os.path.join(SPONSORS_DIR, "anthony.jpg")).convert("RGBA")
    return [
        logo_tile(sponsor_logo("pragmatic.png"), TILE_WHITE, h, pad_x, pad_y),
        logo_tile(holistec, TILE_NAVY, h, pad_x, max(1, pad_y // 2)),
        logo_tile(sponsor_logo("gperu.png"), TILE_DARK, h, pad_x, pad_y),
        text_beside(sponsor_logo("pjgsystem.png"), "PJG SYSTEM", TILE_WHITE, PJG_INK, h, pad_x, pad_y,
                    FONT_WIDE, HEAVY),
        logo_tile(importking, TILE_WHITE, h, pad_x, max(1, pad_y // 2)),
        text_beside(anthony, "ANTHONY BALDOCEDA", TILE_DARK, WHITE, h, pad_x, pad_y,
                    FONT_CONDENSED, HEAVY, round_icon=True),
    ]


def led_grid(img, dim=0.88, box=None):
    """LED dot grid only (no glow): every 4th column and row dimmed."""

    a = np.asarray(img.convert("RGB")).astype(np.float32)
    x0, y0, x1, y1 = box or (0, 0, img.width, img.height)
    sub = a[y0:y1, x0:x1]
    sub[:, 3::4] *= dim
    sub[3::4, :] *= dim
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def mixed_strip(items, bg, fg, height, width=None, min_gap=None):
    """Seamless strip of sponsor tiles (RGBA images) and LED text lines (str).
    With width=None the strip takes its natural length; with a width the gaps
    stretch so the items fill it exactly and the strip wraps cleanly."""
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    f = font(FONT_CONDENSED, HEAVY, int(height * 0.62))
    gap = min_gap if min_gap is not None else int(height * 0.5)
    widths = []
    for it in items:
        if isinstance(it, str):
            widths.append(probe.textbbox((0, 0), it, font=f)[2])
        else:
            widths.append(it.width)
    natural = sum(widths) + gap * len(items)
    if width is None:
        width = natural
    reps = max(1, width // natural)
    seq = list(zip(items, widths)) * reps
    spare = width - sum(w for _, w in seq)
    gaps = [spare * (i + 1) // len(seq) - spare * i // len(seq) for i in range(len(seq))]

    img = Image.new("RGB", (width, height), bg)
    d = ImageDraw.Draw(img)
    tiles = []
    x = gaps[-1] // 2  # half a gap before the first item, half after the last
    i = 0
    for (it, w), g in zip(seq, gaps):
        if isinstance(it, str):
            bx0, by0, bx1, by1 = d.textbbox((0, 0), it, font=f)
            d.text((x - bx0, (height - (by1 - by0)) / 2 - by0), it, font=f, fill=fg[i % len(fg)])
            i += 1
        else:
            tiles.append((it, x))
        x += w + g
    img = led_finish(img)  # glow + dot grid on the text only
    img = img.convert("RGBA")
    for tile, tx in tiles:
        img.alpha_composite(tile, (tx, (height - tile.height) // 2))
    img = img.convert("RGB")
    # a much fainter grid on the logos so they read as part of the screen but stay crisp
    for tile, tx in tiles:
        img = led_grid(img, 0.94, (tx, 0, tx + tile.width, height))
    return img


def build_ads():
    out = os.path.join(MEDIA, "textures", "led")
    os.makedirs(out, exist_ok=True)
    for name in os.listdir(out):
        if name.endswith(".png"):
            os.remove(os.path.join(out, name))
    # Strips are wider than one board (16 m = 2048 px); the game scrolls a
    # 2048 px window over them. Two sponsors, then a Football Lab line, so any
    # 16 m window shows three or four sponsors.
    t = sponsor_tiles(112)
    normal = [t[0], t[1], FL_LINES[0], t[2], t[3], FL_LINES[2], t[4], t[5], FL_LINES[1],
              t[0], t[1], FL_LINES[3], t[2], t[3], FL_LINES[4], t[4], t[5], FL_LINES[5]]
    mixed_strip(normal, FL_BG, FL_FG, 128).save(os.path.join(out, "strip_normal.png"))
    led_strip(GOAL_LINES * 2, GOAL_BG, GOAL_FG, 128, 4096).save(os.path.join(out, "strip_goal.png"))
    # the texture the board meshes load; the game overwrites it while scrolling
    Image.open(os.path.join(out, "strip_normal.png")).crop((0, 0, 2048, 128)).save(os.path.join(out, "board.png"))
    # this function clears the folder: put the hackathon's penalty strip back
    import hack_gen
    hack_gen.penal_strip()

    # upper ring between the tiers: 0.8 m tall ribbon; one texture repeat
    # covers about 132 m (measured from the mesh UVs), so 165:1 keeps letters square.
    # The game also uses this file as its own scrolling window, so it stays 5280x32.
    r = sponsor_tiles(30)
    ring_items = [r[0], r[1], r[2], "FOOTBALL LAB", r[3], r[4], r[5], "HACKATHON READY SET GO!"]
    ring = mixed_strip(ring_items, FL_BG, FL_FG, 32, 5280, min_gap=24)
    ring.save(os.path.join(MEDIA, "objects", "stadiums", "test", "abstractads.png"))
    print("ads: strip_normal (%d px), strip_goal, upper ring (%d tiles)" % (
        Image.open(os.path.join(out, "strip_normal.png")).width, len(ring_items)))


def main():
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    random.seed(7)
    if what in ("ads", "all"):
        build_ads()
    if what in ("crowd", "all"):
        import crowd_gen
        stadium = os.path.join(MEDIA, "textures", "stadium")
        crowd_gen.build(os.path.join(MEDIA, "textures", "crowd"),
                        [os.path.join(stadium, n) for n in ("crowd_home.png", "crowd_away.png", "crowd_mixed.png")])
        print("crowd: 8 frames")
    if what in ("tifo", "all"):
        import tifo_gen
        names, quads = tifo_gen.build(MEDIA)
        print("tifo:", len(names), "textures,", quads, "quads")


if __name__ == "__main__":
    main()
