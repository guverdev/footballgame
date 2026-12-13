"""Hackathon Ready Set Go! (13-12-2026): start screen, main menu title and the
in-match overlays of the surprise criteria (see src/onthepitch/hackathon.cpp).

Run: tools/.venv/bin/python tools/hack_gen.py  (then tools/sync_data.sh)

Overlay sizes follow the widgets in hackathon.cpp (percent of the 5:4 menu area,
1280x1024), drawn at twice that size. If a widget moves there, move it here too.
"""
import os

from PIL import Image, ImageDraw, ImageFont

import assets

MEDIA = assets.MEDIA
MENU = os.path.join(MEDIA, "menu")
OUT = os.path.join(MENU, "hackathon")
CONDENSED = assets.FONT_CONDENSED
WIDE = assets.FONT_WIDE
HEAVY, BOLD = assets.HEAVY, assets.BOLD

NIGHT = (9, 20, 16)        # the pitch at night; also the bars around the menu (mainmenu.cpp)
PANEL = (12, 26, 22)
CHALK = (236, 240, 232)
LIME = assets.LIME
GREY = (150, 164, 156)
CHIP = (255, 190, 40)      # Benchips: there is no logo file, so a wordmark in this colour
RED = (232, 60, 52)


# The game's own family (media/fonts/barlow, OFL): the same letters in the images as in the
# buttons and the score board. The sponsor tiles keep the fonts of tools/assets.py.
BARLOW = os.path.join(MEDIA, "fonts", "barlow")
OWN_FONTS = {
    (CONDENSED, HEAVY): "BarlowCondensed-ExtraBold.ttf",
    (CONDENSED, BOLD): "BarlowCondensed-Bold.ttf",
    (WIDE, HEAVY): "Barlow-Bold.ttf",
    (WIDE, BOLD): "Barlow-SemiBold.ttf",
}


def font(path, index, size):
    own = OWN_FONTS.get((path, index))
    if own:
        return ImageFont.truetype(os.path.join(BARLOW, own), size)
    return ImageFont.truetype(path, size, index=index)


def text(d, xy, s, f, fill, anchor="la"):
    d.text(xy, s, font=f, fill=fill, anchor=anchor)


def width(d, s, f):
    return d.textbbox((0, 0), s, font=f)[2]


def panel(size, radius, fill=PANEL + (236,), edge=LIME + (255,), edge_w=4):
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius, fill=fill, outline=edge, width=edge_w)
    return img


def tile(name, h, colour=(255, 255, 255), pad=None):
    logo = assets.sponsor_logo(name)
    if name == "holistec.png":
        logo = assets.trim_background(Image.open(os.path.join(assets.SPONSORS_DIR, name)).convert("RGBA"), assets.TILE_NAVY)
        colour = assets.TILE_NAVY
    pad = pad if pad is not None else h // 7
    return assets.logo_tile(logo, colour, h, pad + h // 10, pad)


def pjg_tile(h):
    pad = h // 7
    return assets.text_beside(assets.sponsor_logo("pjgsystem.png"), "PJG SYSTEM", (255, 255, 255), assets.PJG_INK,
                              h, pad + h // 10, pad, WIDE, HEAVY)


def chalk_box(d, w, h, alpha):
    """The penalty area seen from above, goal at the top: the whole point of the day."""
    c = CHALK + (alpha,)
    cx = w // 2
    k = h / 34.0                       # px per metre; the drawing covers about 34 m
    top = int(h * 0.14)
    line = max(2, int(k * 0.16))
    d.line((0, top, w, top), fill=c, width=line)                                           # goal line
    d.rectangle((cx - 20.16 * k, top, cx + 20.16 * k, top + 16.5 * k), outline=c, width=line)  # penalty area
    d.rectangle((cx - 9.16 * k, top, cx + 9.16 * k, top + 5.5 * k), outline=c, width=line)     # goal area
    d.rectangle((cx - 3.66 * k, top - 2.0 * k, cx + 3.66 * k, top), outline=c, width=line)     # goal
    spot_y = top + 11 * k
    d.ellipse((cx - k * 0.32, spot_y - k * 0.32, cx + k * 0.32, spot_y + k * 0.32), fill=c)    # the spot
    d.arc((cx - 9.15 * k, spot_y - 9.15 * k, cx + 9.15 * k, spot_y + 9.15 * k), 37, 143, fill=c, width=line)


def background(w, h):
    img = Image.new("RGBA", (w, h), NIGHT + (255,))
    over = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    chalk_box(ImageDraw.Draw(over), w, h, 34)
    img.alpha_composite(over)
    return img


def menu_background():
    """The texture of the 3D plane behind the menus (objects/menu/background01.ase): a pitch
    at night seen from above, with the hackathon painted on the grass and the sponsors'
    boards. The camera drifts over it, so everything repeats and nothing depends on one spot."""
    n = 4096
    img = Image.new("RGBA", (n, n), (7, 30, 20, 255))
    d = ImageDraw.Draw(img)
    stripe = 256
    for i in range(0, n, stripe * 2):           # mowing stripes
        d.rectangle((i, 0, i + stripe - 1, n), fill=(9, 38, 25, 255))
    chalk = (96, 118, 100, 255)
    for cx, cy in ((1024, 1024), (3072, 1024), (1024, 3072), (3072, 3072)):
        d.ellipse((cx - 420, cy - 420, cx + 420, cy + 420), outline=chalk, width=10)
        d.ellipse((cx - 16, cy - 16, cx + 16, cy + 16), fill=chalk)
    for v in (1024, 3072):
        d.line((0, v, n, v), fill=chalk, width=10)
        d.line((v, 0, v, n), fill=chalk, width=10)
    # The camera flies close: about a seventh of the texture fills the screen. So only quiet
    # things here (a white logo tile floods the whole screen); the sponsors go in their own
    # row under the buttons (sponsors.png).
    words = [("HACKATHON", (13, 50, 33, 255)), ("READY SET GO!", (20, 62, 30, 255))]
    f = font(CONDENSED, HEAVY, 300)
    for row, y in enumerate(range(140, n, 512)):
        word, colour = words[row % 2]
        wd = width(d, word, f)
        x = 140 + (row * 310) % 700
        while x < n:
            text(d, (x, y), word, f, colour)
            x += wd + 520
    img.convert("RGB").save(os.path.join(MENU, "backgrounds", "megabackground01.jpg"), quality=88)


def sponsor_row(h, names):
    tiles = []
    for n in names:
        if n == "pjg":
            tiles.append(pjg_tile(h))
        elif n == "anthony":
            photo = Image.open(os.path.join(assets.SPONSORS_DIR, "anthony.jpg")).convert("RGBA")
            tiles.append(assets.text_beside(photo, "ANTHONY BALDOCEDA", assets.TILE_DARK, (255, 255, 255), h,
                                            h // 4, h // 7, CONDENSED, HEAVY, round_icon=True))
        elif n == "gperu.png":
            tiles.append(tile(n, h, assets.TILE_DARK))
        else:
            tiles.append(tile(n, h))
    return tiles


def paste_row(img, tiles, y, gap, max_w=None):
    total = sum(t.width for t in tiles) + gap * (len(tiles) - 1)
    x = (img.width - total) // 2
    for t in tiles:
        img.alpha_composite(t, (x, y))
        x += t.width + gap


def sponsors():
    # mainmenu.cpp: image_main_sponsors at 10, 88, 80 x 7 percent
    w, h = 2048, 180
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    tiles = sponsor_row(104, ["pragmatic.png", "holistec.png", "gperu.png", "pjg", "importking.png", "anthony"])
    total = sum(t.width for t in tiles)
    gap = min(40, (w - total) // (len(tiles) - 1))
    assert gap >= 8, gap
    paste_row(img, tiles, (h - 104) // 2, gap)
    img.save(os.path.join(MENU, "main", "sponsors.png"))


PX, PY = 27.0, 21.6   # px per percent of the 5:4 menu page, at three times a 900 x 720 page


def page_sheet(x, y, w, h):
    """A transparent image for a widget at that percent box, and a function page percent -> px."""
    img = Image.new("RGBA", (int(round(w * PX)), int(round(h * PY))), (0, 0, 0, 0))
    return img, (lambda px, py: (int(round((px - x) * PX)), int(round((py - y) * PY))))


def fit(d, s, path, index, size, max_w):
    f = font(path, index, size)
    while width(d, s, f) > max_w and size > 20:
        size -= 2
        f = font(path, index, size)
    return f


def menu_panel():
    # mainmenu.cpp: image_main_panel at 12, 45, 76 x 41 percent; the grid starts at 15.2, 53.5
    box = (12, 45, 76, 41)
    img, at = page_sheet(*box)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, img.width - 1, img.height - 1), 30, fill=PANEL + (176,), outline=CHALK + (46,), width=3)
    head = font(WIDE, BOLD, 50)
    for x, label in ((15.6, "Partido"), (50.4, "Criterios sorpresa")):
        text(d, at(x, 47.3), label, head, LIME)
        x0, y0 = at(x, 52.1)
        d.line((x0, y0, x0 + int(34 * PX), y0), fill=CHALK + (70,), width=3)
    note = font(WIDE, BOLD, 37)
    for k, line in enumerate(("Cada criterio se juega solo: la computadora",
                              "maneja a los dos equipos y la jugada llega",
                              "a los pocos segundos de empezar.")):
        text(d, at(50.4, 70.6 + k * 2.7), line, note, GREY)
    hint = "Flechas para moverte     Enter para elegir     Esc para volver"
    text(d, at(50, 82.2), hint, note, GREY, "ma")
    img.save(os.path.join(MENU, "main", "panel.png"))


def key_cap(d, box, radius=16):
    x0, y0, x1, y1 = box
    d.rounded_rectangle((x0, y0 + 7, x1, y1 + 7), radius, fill=(128, 142, 132, 255))   # the lip under the key
    d.rounded_rectangle(box, radius, fill=CHALK + (255,))


def controls():
    # mainmenu.cpp ControlsPage: image_controls_sheet at 4, 4, 92 x 82 percent; key names are
    # written by the game on each cap (9 x 5 percent, columns at 7, 36.5, 66; rows from 33, step 7.4)
    box = (4, 4, 92, 82)
    img, at = page_sheet(*box)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, img.width - 1, img.height - 1), 34, fill=PANEL + (222,), outline=CHALK + (46,), width=3)
    text(d, at(7, 6.2), "CONTROLES", font(CONDENSED, HEAVY, 190), CHALK)
    text(d, at(7, 17.6), "Teclado. Las mismas teclas hacen otra cosa según tengas o no la pelota.", font(WIDE, BOLD, 40), GREY)
    columns = (
        (7.0, "Siempre", ("Mover al jugador", "Correr", "Regate", "Pausa y menú")),
        (36.5, "Con la pelota", ("Pase corto", "Pase largo", "Pase alto o centro", "Tiro al arco", "Pedir desmarque")),
        (66.0, "Sin la pelota", ("Presionar", "Barrida", "Presión de equipo", "Sacar al arquero", "Cambiar de jugador")),
    )
    head = font(WIDE, BOLD, 50)
    for x, title, rows in columns:
        text(d, at(x, 24.6), title, head, LIME)
        x0, y0 = at(x, 29.6)
        d.line((x0, y0, x0 + int(27 * PX), y0), fill=CHALK + (70,), width=3)
        for k, label in enumerate(rows):
            y = 33.0 + k * 7.4
            cx0, cy0 = at(x, y)
            cx1, cy1 = at(x + 9, y + 5)
            key_cap(d, (cx0, cy0, cx1, cy1))
            f = fit(d, label, WIDE, BOLD, 43, int(17.5 * PX))
            text(d, (cx1 + int(1.4 * PX), (cy0 + cy1) // 2 + 3), label, f, CHALK, "lm")
    text(d, at(7.0, 33.0 + 4 * 7.4 + 1.2), "Correr y Regate a la vez: toque largo", font(WIDE, BOLD, 36), GREY)
    x0, y0 = at(7, 72.6)
    d.line((x0, y0, x0 + int(86 * PX), y0), fill=CHALK + (70,), width=3)
    small = font(WIDE, BOLD, 38)
    cap_font = font(WIDE, HEAVY, 36)
    for x, key, label in ((7.0, "F11", "guarda una captura"), (36.5, "F12", "cierra el juego"), (66.0, "ESC", "vuelve atrás")):
        cx0, cy0 = at(x, 75.4)
        cx1, cy1 = at(x + 6.2, 75.4 + 3.9)
        key_cap(d, (cx0, cy0, cx1, cy1), 12)
        text(d, ((cx0 + cx1) // 2, (cy0 + cy1) // 2), key, cap_font, PANEL, "mm")
        text(d, (cx1 + int(1.4 * PX), (cy0 + cy1) // 2 + 3), label, small, CHALK, "lm")
    img.save(os.path.join(MENU, "main", "controls.png"))


def intro():
    w, h = 1280, 1024
    img = background(w, h)
    d = ImageDraw.Draw(img)
    left = 96
    text(d, (left, 86), "JMD LEARNING PRESENTA", font(WIDE, BOLD, 26), GREY)
    text(d, (left, 156), "HACKATHON", font(CONDENSED, HEAVY, 178), CHALK)
    text(d, (left, 338), "READY SET GO!", font(CONDENSED, HEAVY, 178), LIME)
    text(d, (left, 552), "Domingo 13 de diciembre de 2026  ·  Football Lab", font(WIDE, BOLD, 30), CHALK)
    f = font(WIDE, BOLD, 23)
    text(d, (left, 610), "Criterios sorpresa en la cancha: de sol a lluvia, el penal de Baggio en 1994,", f, GREY)
    text(d, (left, 642), "el penal de Pragmatic y Holistec, PJG System en el marcador y el Gol Benchips.", f, GREY)
    paste_row(img, sponsor_row(84, ["pragmatic.png", "holistec.png", "gperu.png"]), 716, 28)
    paste_row(img, sponsor_row(84, ["pjg", "importking.png", "anthony"]), 822, 28)
    text(d, (w // 2, 962), "Presiona una tecla para empezar", font(WIDE, BOLD, 28), LIME, "ma")
    os.makedirs(os.path.join(MENU, "backgrounds"), exist_ok=True)
    img.convert("RGB").save(os.path.join(MENU, "backgrounds", "intro01.png"))


def title():
    # mainmenu.cpp: image_main_title at 12, 7, 76 x 40 percent
    w, h = 1946, 820
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    text(d, (w // 2, 0), "HACKATHON", font(CONDENSED, HEAVY, 300), CHALK, "ma")
    text(d, (w // 2, 286), "READY SET GO!", font(CONDENSED, HEAVY, 300), LIME, "ma")
    text(d, (w // 2, 624), "JMD Learning  ·  13 de diciembre de 2026", font(WIDE, BOLD, 50), CHALK, "ma")
    text(d, (w // 2, 712), "Elige un criterio sorpresa o juega el partido completo", font(WIDE, BOLD, 40), GREY, "ma")
    img.save(os.path.join(MENU, "main", "title01.png"))


def penal():
    # widget 60 x 12 percent
    w, h = 1536, 246
    img = panel((w, h), 34)
    d = ImageDraw.Draw(img)
    text(d, (48, h // 2), "PENAL", font(CONDENSED, HEAVY, 168), LIME, "lm")
    x = 48 + width(d, "PENAL", font(CONDENSED, HEAVY, 168)) + 34
    small = font(WIDE, BOLD, 36)
    text(d, (x, h // 2 - 22), "presentado", small, CHALK, "lm")
    text(d, (x, h // 2 + 22), "por", small, CHALK, "lm")
    x += width(d, "presentado", small) + 30
    for t in (tile("pragmatic.png", 160), tile("holistec.png", 160)):
        img.alpha_composite(t, (x, (h - t.height) // 2))
        x += t.width + 22
    assert x <= w - 12, x
    img.save(os.path.join(OUT, "penal.png"))


def gol_pjg():
    # widget 64 x 16 percent; the lower strip is where hackathon.cpp writes the score
    w, h = 1638, 328
    img = panel((w, h), 34)
    d = ImageDraw.Draw(img)
    upper = 196
    text(d, (52, upper // 2 + 4), "¡GOL DE PENAL!", font(CONDENSED, HEAVY, 150), LIME, "lm")
    t = pjg_tile(128)
    img.alpha_composite(t, (w - 46 - t.width, (upper - t.height) // 2 + 4))
    d.rectangle((4, upper, w - 5, upper + 3), fill=LIME + (255,))
    img.save(os.path.join(OUT, "gol_pjg.png"))


def marcador_por():
    # tag beside the in-match score board (scoreboard.cpp): 21 x 4 percent of the menu area
    w, h = 840, 128
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 22, fill=PANEL + (225,))
    d.rectangle((0, 20, 7, h - 21), fill=LIME + (255,))
    f = font(CONDENSED, BOLD, 62)
    label = "MARCADOR POR"
    text(d, (34, h // 2 + 2), label, f, CHALK, "lm")
    t = pjg_tile(96)
    room = w - 34 - width(d, label, f) - 26 - 18
    if t.width > room:
        t = t.resize((room, max(1, round(t.height * room / t.width))), Image.LANCZOS)
    img.alpha_composite(t, (w - 18 - t.width, (h - t.height) // 2))
    img.save(os.path.join(OUT, "marcador_por.png"))


def benchips():
    # widget 36 x 36 percent at y 30; values are captions at y 41 + i * 4.85, 2.6 tall
    w, h = 922, 738
    img = panel((w, h), 34, edge=CHIP + (255,))
    d = ImageDraw.Draw(img)
    text(d, (46, 30), "BENCHIPS", font(CONDENSED, HEAVY, 112), CHIP)
    text(d, (46, 150), "Estadísticas del penal", font(WIDE, BOLD, 36), CHALK)
    d.rectangle((46, 204, w - 46, 207), fill=CHIP + (255,))
    f = font(WIDE, BOLD, 34)
    for i, label in enumerate(["Pateador", "Velocidad", "Colocación", "Tiempo al arco", "Penales anotados"]):
        cy = ((41.0 + i * 4.85 + 1.3) - 30.0) / 36.0 * h
        text(d, (46, cy), label, f, GREY, "lm")
    img.save(os.path.join(OUT, "benchips.png"))


def gol_benchips(label="Grabando la repetición para compartir", name="gol_benchips.png", dot=True):
    # widget 56 x 14 percent, over the replay
    w, h = 1434, 286
    img = panel((w, h), 34, edge=CHIP + (255,))
    d = ImageDraw.Draw(img)
    text(d, (w // 2, 22), "¡GOL BENCHIPS!", font(CONDENSED, HEAVY, 178), CHIP, "ma")
    f = font(WIDE, BOLD, 34)
    lw = width(d, label, f)
    if dot:
        x = (w - lw - 44) // 2
        d.ellipse((x, 222, x + 26, 248), fill=RED + (255,))
        text(d, (x + 44, 235), label, f, CHALK, "lm")
    else:
        text(d, (w // 2, 235), label, f, CHALK, "mm")
    img.save(os.path.join(OUT, name))


def usa1994():
    # widget 100 x 16 percent: the lower third of the 1994 moment
    w, h = 2560, 328
    img = Image.new("RGBA", (w, h), (8, 8, 8, 214))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, w, 5), fill=(214, 190, 140, 255))
    text(d, (150, 44), "USA 1994  ·  LA FINAL  ·  PASADENA, 17 DE JULIO", font(WIDE, BOLD, 44), (214, 190, 140))
    text(d, (150, 112), "El hombre que murió de pie", font(CONDENSED, HEAVY, 156), (244, 238, 224))
    img.save(os.path.join(OUT, "usa1994.png"))


def penal_strip():
    """LED boards while a penalty is taken (StadiumFX loads it as the extra strip)."""
    t = [tile("pragmatic.png", 112), tile("holistec.png", 112)]
    items = ["PENAL", t[0], "PRESENTADO POR", t[1], "PENAL", t[0], "PRESENTADO POR", t[1]]
    strip = assets.mixed_strip(items, assets.FL_BG, assets.FL_FG, 128)
    strip.save(os.path.join(MEDIA, "textures", "led", "strip_penal.png"))


def build():
    os.makedirs(OUT, exist_ok=True)
    intro()
    menu_background()
    title()
    menu_panel()
    controls()
    sponsors()
    penal()
    gol_pjg()
    marcador_por()
    benchips()
    gol_benchips()
    gol_benchips("La repetición del gol, desde otra cámara", "gol_benchips_web.png", dot=False)
    usa1994()
    penal_strip()
    print("hackathon: intro, menu background, title, panel, controls, 5 overlays, strip_penal")


if __name__ == "__main__":
    build()
