"""Banners (trapos), barra flags and the giant tifo, ported from Football Lab.

Writes:
  data/media/objects/stadiums/fx/fx.ase      quads in world coordinates
  data/media/objects/stadiums/fx/fx.object   object file the match loads
  data/media/textures/tifo/<name>.png        what the mesh loads (RGBA)
  data/media/textures/tifo/<name>_mask.png   team-colour mask (L): 255 primary,
                                             200 secondary, 150 lettering on
                                             white (primary unless too pale),
                                             0 keep the pixel
The game recolours the masked pixels with the real team colours and animates
them (src/onthepitch/stadiumfx.cpp): banners ripple, flags wave, the tifo is
raised row by row.

Stadium measurements (from test.ase): front fence at x = +-64 (ends, y in
+-39) and y = +-44 (sides, x in +-59), 0.3 to 1.3 m high. End-stand rows go
from x = 64 to 80.8 rising 0.3 m every 0.8 m.
"""
import math
import os

from PIL import Image, ImageDraw, ImageFont, ImageOps

GREY = 205
FONT = "/System/Library/Fonts/Avenir Next Condensed.ttc"
HEAVY = 8

# Football Lab banner colours: fans: [primary, secondary, primary, white]
WHITE = (255, 255, 255)


def font(size):
    return ImageFont.truetype(FONT, size, index=HEAVY)


def fit(draw, text, max_w, max_h):
    size = max_h
    while size > 10:
        f = font(size)
        b = draw.textbbox((0, 0), text, font=f, stroke_width=max(2, size // 12))
        if b[2] - b[0] <= max_w and b[3] - b[1] <= max_h:
            return f
        size -= 2
    return font(10)


def text_centered(draw, box, text, f, fill, stroke, sw=None):
    x0, y0, x1, y1 = box
    if sw is None:
        sw = max(2, f.size // 12)
    b = draw.textbbox((0, 0), text, font=f, stroke_width=sw)
    w, h = b[2] - b[0], b[3] - b[1]
    draw.text((x0 + (x1 - x0 - w) / 2 - b[0], y0 + (y1 - y0 - h) / 2 - b[1]), text, font=f,
              fill=fill, stroke_width=sw, stroke_fill=stroke)


def banner(text, fixed=None, w=1024, h=192):
    """Six vertical stripes (primary, secondary, primary, white...) and white text
    with a black outline, as in Football Lab's makeBanners()."""
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(img)
    m = ImageDraw.Draw(mask)
    n = 6
    for i in range(n):
        x0, x1 = i * w // n, (i + 1) * w // n
        slot = i % 4  # primary, secondary, primary, white
        if fixed:
            col = fixed[slot % len(fixed)]
            d.rectangle([x0, 4, x1, h - 5], fill=col + (255,))
        elif slot == 3:
            d.rectangle([x0, 4, x1, h - 5], fill=WHITE + (255,))
        else:
            d.rectangle([x0, 4, x1, h - 5], fill=(GREY, GREY, GREY, 255))
            m.rectangle([x0, 4, x1, h - 5], fill=255 if slot != 1 else 200)
    # hem and rope eyelets
    d.rectangle([0, 4, w, 12], fill=(240, 240, 236, 255))
    m.rectangle([0, 4, w, 12], fill=0)
    for x in range(20, w, 120):
        d.ellipse([x - 5, 3, x + 5, 13], fill=(60, 60, 60, 255))
    f = fit(d, text, w - 80, int(h * 0.62))
    text_centered(d, (0, 10, w, h - 4), text, f, WHITE + (255,), (0, 0, 0, 255))
    # text pixels keep their colour
    tm = Image.new("L", (w, h), 0)
    td = ImageDraw.Draw(tm)
    text_centered(td, (0, 10, w, h - 4), text, f, 255, 255)
    mask.paste(0, (0, 0), tm)
    return img, mask


def flag(w=256, h=288, cloth_h=180, stripes="h"):
    """A barra flag on a pole. The pole runs down the left edge below the cloth
    so it reaches the fans' hands."""
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(img)
    m = ImageDraw.Draw(mask)
    pole = 8
    d.rectangle([2, 2, 2 + pole, h - 3], fill=(225, 225, 220, 255))
    x0, x1, y0, y1 = 2 + pole, w - 3, 3, 3 + cloth_h
    bands = 3
    for i in range(bands):
        if stripes == "h":
            box = [x0, y0 + i * cloth_h // bands, x1, y0 + (i + 1) * cloth_h // bands]
        else:
            box = [x0 + i * (x1 - x0) // bands, y0, x0 + (i + 1) * (x1 - x0) // bands, y1]
        d.rectangle(box, fill=(GREY, GREY, GREY, 255))
        m.rectangle(box, fill=255 if i % 2 == 0 else 200)
    return img, mask


def tifo(text, w=2048, h=512):
    """The giant card mosaic: big diagonal stripes in the two team colours,
    a white band with the slogan, stars along the edges."""
    img = Image.new("RGBA", (w, h), (GREY, GREY, GREY, 255))
    mask = Image.new("L", (w, h), 255)
    d = ImageDraw.Draw(img)
    m = ImageDraw.Draw(mask)
    step = 220
    for k in range(-h // step - 2, w // step + 3):
        if k % 2:
            poly = [(k * step, h), (k * step + step, h), (k * step + step + h * 0.6, 0), (k * step + h * 0.6, 0)]
            m.polygon(poly, fill=200)
    band_y0, band_y1 = int(h * 0.30), int(h * 0.72)
    d.rectangle([0, band_y0, w, band_y1], fill=WHITE + (255,))
    m.rectangle([0, band_y0, w, band_y1], fill=0)
    f = fit(d, text, w - 200, int((band_y1 - band_y0) * 0.92))
    text_centered(d, (0, band_y0, w, band_y1), text, f, (GREY, GREY, GREY, 255), (GREY, GREY, GREY, 255), sw=0)
    tm = Image.new("L", (w, h), 0)
    text_centered(ImageDraw.Draw(tm), (0, band_y0, w, band_y1), text, f, 255, 255, sw=0)
    mask.paste(150, (0, 0), tm)   # slogan letters: the game picks a colour that reads on white
    # stars in white along the top and bottom stripes
    for row_y in (int(h * 0.14), int(h * 0.86)):
        for x in range(80, w, 160):
            pts = []
            for i in range(10):
                a = -math.pi / 2 + i * math.pi / 5
                r = 34 if i % 2 == 0 else 14
                pts.append((x + math.cos(a) * r, row_y + math.sin(a) * r))
            d.polygon(pts, fill=WHITE + (255,))
            m.polygon(pts, fill=0)
    # a faint card grid, so it reads as cards held up by people
    grid = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    g = ImageDraw.Draw(grid)
    for x in range(0, w, 16):
        g.line([(x, 0), (x, h)], fill=(0, 0, 0, 40))
    for y in range(0, h, 16):
        g.line([(0, y), (w, y)], fill=(0, 0, 0, 40))
    img = Image.alpha_composite(img, grid)
    return img, mask


CARD = 16  # one fan's card; must match `card` in TifoAnimator::DrawTifo
FRAME = (20, 20, 24)  # dark cards around panels, so they stand out whatever the kit colours


def dark_frame(img, mask, box, border, radius=0):
    x0, y0, x1, y1 = box
    r = (x0 - border, y0 - border, x1 + border - 1, y1 + border - 1)
    ImageDraw.Draw(img).rounded_rectangle(r, radius, fill=FRAME + (255,))
    ImageDraw.Draw(mask).rounded_rectangle(r, radius, fill=0)


def team_stripes(w, h):
    """Base of a tifo: diagonal stripes in the two team colours (grey + mask)."""
    img = Image.new("RGBA", (w, h), (GREY, GREY, GREY, 255))
    mask = Image.new("L", (w, h), 255)
    m = ImageDraw.Draw(mask)
    step = 220
    for k in range(-h // step - 2, w // step + 3):
        if k % 2:
            m.polygon([(k * step, h), (k * step + step, h), (k * step + step + h * 0.6, 0), (k * step + h * 0.6, 0)],
                      fill=200)
    return img, mask


def card_grid(img, alpha, box=None):
    """Dark lines between the cards (aligned with the reveal animation)."""
    w, h = img.size
    x0, y0, x1, y1 = box or (0, 0, w, h)
    grid = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    g = ImageDraw.Draw(grid)
    for x in range(x0 - x0 % CARD, x1 + 1, CARD):
        if x0 <= x <= x1:
            g.line([(x, y0), (x, y1)], fill=(0, 0, 0, alpha))
    for y in range(y0 - y0 % CARD, y1 + 1, CARD):
        if y0 <= y <= y1:
            g.line([(x0, y), (x1, y)], fill=(0, 0, 0, alpha))
    return Image.alpha_composite(img, grid)


def tifo_face(photo_path, first, last, w=2048, h=512):
    """Football Lab's portrait tifo: the face as a card mosaic (one colour per
    card, real colours, mask 0) between the two words of the name on white
    panels (lettering in the team colour); team stripes around it."""
    img, mask = team_stripes(w, h)
    d = ImageDraw.Draw(img)
    m = ImageDraw.Draw(mask)
    # face: 28 x 28 cards in the middle, every card one flat colour
    cards = 28
    side = cards * CARD
    fx, fy = (w - side) // 2 // CARD * CARD, (h - side) // 2 // CARD * CARD
    photo = Image.open(photo_path).convert("RGB")
    s = min(photo.size)
    photo = photo.crop(((photo.width - s) // 2, (photo.height - s) // 2,
                        (photo.width + s) // 2, (photo.height + s) // 2))
    # a light contrast stretch: the stand is in shade and the photo is dark
    photo = ImageOps.autocontrast(photo, cutoff=1)
    mosaic = photo.resize((cards, cards), Image.BOX).resize((side, side), Image.NEAREST)
    frame = CARD // 2
    dark_frame(img, mask, (fx, fy, fx + side, fy + side), frame)
    img.paste(mosaic, (fx, fy))
    # the two words, one on each side of the face
    pad = 2 * CARD
    py0, py1 = 6 * CARD, h - 6 * CARD
    for word, (x0, x1) in ((first, (pad, fx - frame - pad)), (last, (fx + side + frame + pad, w - pad))):
        dark_frame(img, mask, (x0, py0, x1, py1), frame)
        d.rectangle([x0, py0, x1 - 1, py1 - 1], fill=WHITE + (255,))
        m.rectangle([x0, py0, x1 - 1, py1 - 1], fill=0)
        f = fit(d, word, x1 - x0 - 2 * CARD, int((py1 - py0) * 0.8))
        text_centered(d, (x0, py0, x1, py1), word, f, (GREY, GREY, GREY, 255), (GREY, GREY, GREY, 255), sw=0)
        tm = Image.new("L", (w, h), 0)
        text_centered(ImageDraw.Draw(tm), (x0, py0, x1, py1), word, f, 255, 255, sw=0)
        mask.paste(150, (0, 0), tm)
    img = card_grid(img, 40)
    img = card_grid(img, 55, (fx, fy, fx + side, fy + side))  # the face reads as cards, like the reference
    return img, mask


def tifo_sponsors(rows, w=2048, h=512):
    """Sponsor logos on their tiles (real colours, mask 0) over team stripes."""
    img, mask = team_stripes(w, h)
    m = ImageDraw.Draw(mask)
    gap = 2 * CARD
    tile_h = (h - gap * (len(rows) + 1)) // len(rows)
    y = gap
    for row in rows:
        widths = [t.width for t in row]
        free = w - sum(widths)
        step = free // (len(row) + 1)
        x = step
        for t in row:
            dark_frame(img, mask, (x, y, x + t.width, y + t.height), CARD // 2, radius=t.height // 14 + CARD // 2)
            img.alpha_composite(t, (x, y))
            m.bitmap((x, y), t.getchannel("A").point(lambda a: 255 if a > 0 else 0), fill=0)
            x += t.width + step
        y += tile_h + gap
    img = card_grid(img, 40)
    return img, mask


# --- ASE writer -----------------------------------------------------------------

class Quad:
    def __init__(self, name, corners, material):
        """corners: bottom-left, bottom-right, top-right, top-left (seen from the
        front, i.e. from the pitch)."""
        self.name = name
        self.c = corners
        self.material = material


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def norm(v):
    l = math.sqrt(sum(x * x for x in v)) or 1.0
    return tuple(x / l for x in v)


def ase_material(i, name, bitmap, selfillum=0.0):
    return f"""	*MATERIAL {i} {{
		*MATERIAL_NAME "{name}"
		*MATERIAL_CLASS "Standard"
		*MATERIAL_AMBIENT 0.5882	0.5882	0.5882
		*MATERIAL_DIFFUSE 0.5882	0.5882	0.5882
		*MATERIAL_SPECULAR 0.9000	0.9000	0.9000
		*MATERIAL_SHINE 0.1000
		*MATERIAL_SHINESTRENGTH 0.0500
		*MATERIAL_TRANSPARENCY 0.0000
		*MATERIAL_WIRESIZE 1.0000
		*MATERIAL_SHADING Blinn
		*MATERIAL_XP_FALLOFF 0.0000
		*MATERIAL_SELFILLUM {selfillum:.4f}
		*MATERIAL_FALLOFF In
		*MATERIAL_XP_TYPE Filter
		*MAP_DIFFUSE {{
			*MAP_NAME "{name}"
			*MAP_CLASS "Bitmap"
			*MAP_SUBNO 1
			*MAP_AMOUNT 1.0000
			*BITMAP "{bitmap}"
			*MAP_TYPE Screen
			*BITMAP_FILTER Pyramidal
		}}
	}}
"""


def ase_geom(q):
    bl, br, tr, tl = q.c
    n = norm(cross(sub(br, bl), sub(tl, bl)))
    # every quad must face the pitch (the renderer culls back faces); if it
    # does not, swap left and right so the front and the text read correctly
    cx, cy = (bl[0] + tr[0]) / 2, (bl[1] + tr[1]) / 2
    if n[0] * -cx + n[1] * -cy < 0:
        bl, br, tr, tl = br, bl, tl, tr
        n = norm(cross(sub(br, bl), sub(tl, bl)))
    v = [bl, br, tr, tl]
    t = [(0, 0), (1, 0), (1, 1), (0, 1)]
    faces = [(0, 1, 2), (0, 2, 3)]
    out = [f"""*GEOMOBJECT {{
	*NODE_NAME "{q.name}"
	*NODE_TM {{
		*NODE_NAME "{q.name}"
		*INHERIT_POS 0 0 0
		*INHERIT_ROT 0 0 0
		*INHERIT_SCL 0 0 0
		*TM_ROW0 1.0000	0.0000	0.0000
		*TM_ROW1 0.0000	1.0000	0.0000
		*TM_ROW2 0.0000	0.0000	1.0000
		*TM_ROW3 0.0000	0.0000	0.0000
		*TM_POS 0.0000	0.0000	0.0000
	}}
	*MESH {{
		*TIMEVALUE 0
		*MESH_NUMVERTEX 4
		*MESH_NUMFACES 2
		*MESH_VERTEX_LIST {{
"""]
    for i, p in enumerate(v):
        out.append(f"			*MESH_VERTEX {i}	{p[0]:.4f}	{p[1]:.4f}	{p[2]:.4f}\n")
    out.append("		}\n		*MESH_FACE_LIST {\n")
    for i, f in enumerate(faces):
        out.append(f"			*MESH_FACE {i}:    A: {f[0]} B: {f[1]} C: {f[2]} AB: 1 BC: 1 CA: 0	 *MESH_SMOOTHING 1 	*MESH_MTLID 0\n")
    out.append("		}\n		*MESH_NUMTVERTEX 4\n		*MESH_TVERTLIST {\n")
    for i, (u, vv) in enumerate(t):
        out.append(f"			*MESH_TVERT {i}	{u:.4f}	{vv:.4f}	0.0000\n")
    out.append("		}\n		*MESH_NUMTVFACES 2\n		*MESH_TFACELIST {\n")
    for i, f in enumerate(faces):
        out.append(f"			*MESH_TFACE {i}	{f[0]}	{f[1]}	{f[2]}\n")
    out.append("		}\n		*MESH_NUMCVERTEX 0\n		*MESH_NORMALS {\n")
    for i, f in enumerate(faces):
        out.append(f"			*MESH_FACENORMAL {i}	{n[0]:.4f}	{n[1]:.4f}	{n[2]:.4f}\n")
        for k in f:
            out.append(f"				*MESH_VERTEXNORMAL {k}	{n[0]:.4f}	{n[1]:.4f}	{n[2]:.4f}\n")
    out.append(f"""		}}
	}}
	*PROP_MOTIONBLUR 0
	*PROP_CASTSHADOW 0
	*PROP_RECVSHADOW 1
	*MATERIAL_REF {q.material}
}}
""")
    return "".join(out)


def end_quad(name, side, y0, y1, z0, z1, x, material):
    """Vertical quad facing the pitch on an end (side = -1 home end, +1 away end)."""
    if side < 0:   # faces +x: seen from the pitch, left is +y
        return Quad(name, [(x, y1, z0), (x, y0, z0), (x, y0, z1), (x, y1, z1)], material)
    return Quad(name, [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)], material)


def sponsor_rows():
    """Two rows of sponsor tiles for the away tifo (same tiles as the LED boards)."""
    import assets
    t = assets.sponsor_tiles(208)
    pragmatic, holistec, gperu, pjg, importking = t[:5]
    return [[pragmatic, holistec, gperu], [pjg, importking]]


# --- banderolas (cloths hung on the stand fronts) ----------------------------------

CLOTH_H = 1.4           # metres, every horizontal banderola
PX_PER_M = 160 / CLOTH_H


def cloth_px(length_m, height_m=CLOTH_H):
    return int(round(length_m * PX_PER_M)), int(round(height_m * PX_PER_M))


def hem(img, mask):
    """Top hem and rope eyelets, as on the fan banners."""
    w = img.width
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w, 7], fill=(240, 240, 236, 255))
    ImageDraw.Draw(mask).rectangle([0, 0, w, 7], fill=0)
    for x in range(20, w, 120):
        d.ellipse([x - 4, 0, x + 4, 8], fill=(60, 60, 60, 255))


def sponsor_cloth(tile, length_m, height_m=CLOTH_H):
    """A sponsor's tile on a cloth of its own background colour: real colours
    (mask 0), logo keeps its aspect ratio."""
    w, h = cloth_px(length_m, height_m)
    bg = tile.getpixel((2, tile.height // 2))[:3]
    img = Image.new("RGBA", (w, h), bg + (255,))
    mask = Image.new("L", (w, h), 0)
    s = min((w - 60) / tile.width, (h - 30) / tile.height)
    t = tile.resize((int(tile.width * s), int(tile.height * s)), Image.LANCZOS)
    # short logos repeat along the cloth (up to three times), evenly spaced
    count = max(1, min(3, int((w - 60) // (t.width * 1.8))))
    for k in range(count):
        cx = w * (2 * k + 1) // (2 * count)
        img.alpha_composite(t, (cx - t.width // 2, 8 + (h - 8 - t.height) // 2))
    hem(img, mask)
    return img, mask


def fan_cloth(text, length_m, fixed=None):
    """Football Lab fan banner (team stripes, white outlined text), any length."""
    w, h = cloth_px(length_m)
    return banner(text, fixed=fixed, w=w, h=h)


def drop_cloth(w_m, h_m, icon=None, lines=(), bg=None, ink=WHITE, round_icon=False, team_lines=None):
    """A vertical drop banner hung from the upper tier. Sponsor drops: icon and
    lines on a flat background with real colours (mask 0). Fan drops
    (team_lines): horizontal team-colour bands and white outlined words."""
    w, h = int(round(w_m * PX_PER_M)), int(round(h_m * PX_PER_M))
    img = Image.new("RGBA", (w, h), (bg or (GREY, GREY, GREY)) + (255,))
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(img)
    if team_lines:
        m = ImageDraw.Draw(mask)
        bands = 5
        for i in range(bands):
            box = [0, i * h // bands, w, (i + 1) * h // bands]
            m.rectangle(box, fill=255 if i % 2 == 0 else 200)
        row = (h - 24) // len(team_lines)
        for k, word in enumerate(team_lines):
            box = (0, 12 + k * row, w, 12 + (k + 1) * row)
            f = fit(d, word, w - 36, int(row * 0.7))
            text_centered(d, box, word, f, WHITE + (255,), (0, 0, 0, 255))
            tm = Image.new("L", (w, h), 0)
            text_centered(ImageDraw.Draw(tm), box, word, f, 255, 255)
            mask.paste(0, (0, 0), tm)
    else:
        pad = 24
        text_h = int(h * 0.13) * len(lines)
        ic_box = (w - 2 * pad, h - 2 * pad - text_h - (pad if lines else 0))
        s = min(ic_box[0] / icon.width, ic_box[1] / icon.height)
        ic = icon.resize((int(icon.width * s), int(icon.height * s)), Image.LANCZOS)
        if round_icon:
            cm = Image.new("L", (ic.width * 4, ic.height * 4), 0)
            ImageDraw.Draw(cm).ellipse((0, 0, cm.width - 1, cm.height - 1), fill=255)
            ic.putalpha(cm.resize(ic.size, Image.LANCZOS))
        img.alpha_composite(ic, ((w - ic.width) // 2, pad + (ic_box[1] - ic.height) // 2))
        y = pad + ic_box[1] + pad
        for word in lines:
            box = (0, y, w, y + int(h * 0.13))
            f = fit(d, word, w - 2 * pad, int(h * 0.13 * 0.9))
            text_centered(d, box, word, f, ink + (255,), ink + (255,), sw=0)
            y += int(h * 0.13)
    hem(img, mask)
    return img, mask


def sponsor_icons():
    """Logos for the drops, from the sponsor folder."""
    import assets
    sp = os.path.join(assets.SPONSORS_DIR)
    hol = assets.trim_background(Image.open(os.path.join(sp, "holistec.png")).convert("RGBA"), assets.TILE_NAVY)
    ik = assets.trim_background(Image.open(os.path.join(sp, "importking.png")).convert("RGBA"), (255, 255, 255))
    face = Image.open(os.path.join(sp, "anthony.jpg")).convert("RGBA")
    return {
        "holistec": (hol, assets.TILE_NAVY),
        "importking": (ik, (255, 255, 255)),
        "pjg": (assets.sponsor_logo("pjgsystem.png"), (255, 255, 255)),
        "anthony": (face, assets.TILE_DARK),
    }


def side_quad(name, side, x0, x1, z0, z1, y, material):
    """Vertical quad on a long side (side = -1 main stand, +1 far stand);
    ase_geom turns it to face the pitch."""
    return Quad(name, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], material)


def row_positions(lengths, gap, centre=0.0):
    """Centres for cloths laid side by side with a gap, the row centred."""
    total = sum(lengths) + gap * (len(lengths) - 1)
    x = centre - total / 2
    out = []
    for L in lengths:
        out.append(x + L / 2)
        x += L + gap
    return out


def build(media):
    import assets
    tex_dir = os.path.join(media, "textures", "tifo")
    obj_dir = os.path.join(media, "objects", "stadiums", "fx")
    os.makedirs(tex_dir, exist_ok=True)
    os.makedirs(obj_dir, exist_ok=True)
    for name in os.listdir(tex_dir):
        if name.endswith(".png") or name == "fx_items.txt":
            os.remove(os.path.join(tex_dir, name))

    SPON_M = 10.0   # sponsor cloth length
    FAN_M = 12.0    # short slogan cloth
    LONG_M = 15.0   # long slogan cloth
    tiles = assets.sponsor_tiles(160)
    spon_names = ["pragmatic", "holistec", "gperu", "pjg", "importking", "anthony"]
    icons = sponsor_icons()
    # name -> (image, mask, kind, team, hideWith, length_m)
    items = {}

    def add(name, im_mask, kind, team, hide=-1, length=None):
        items[name] = (im_mask[0], im_mask[1], kind, team, hide, length)

    for n, t in zip(spon_names, tiles):
        add("spon_" + n, sponsor_cloth(t, SPON_M), "banner", -1, length=SPON_M)
    add("banner_vamos_local", fan_cloth("VAMOS LOCAL", FAN_M), "banner", 0, length=FAN_M)
    add("banner_barra_local", fan_cloth("LA BARRA LOCAL", FAN_M), "banner", 0, length=FAN_M)
    add("banner_pasion_local", fan_cloth("PASIÓN LOCAL", FAN_M), "banner", 0, length=FAN_M)
    add("banner_rival", fan_cloth("RIVAL", FAN_M), "banner", 1, length=FAN_M)
    add("banner_aguante_rival", fan_cloth("AGUANTE RIVAL", FAN_M), "banner", 1, length=FAN_M)
    add("banner_rival_de_corazon", fan_cloth("RIVAL DE CORAZÓN", LONG_M), "banner", 1, length=LONG_M)
    add("banner_local_de_mi_vida", fan_cloth("LOCAL DE MI VIDA", LONG_M), "banner", 0, length=LONG_M)
    # Football Lab keeps these yellow / lime on dark green whoever plays
    add("banner_siempre_contigo", fan_cloth("SIEMPRE CONTIGO", LONG_M, fixed=[(244, 211, 60), (23, 78, 65)]),
        "banner", -1, length=LONG_M)
    add("banner_juego_limpio", fan_cloth("JUEGO LIMPIO", FAN_M, fixed=[(23, 78, 65), (191, 255, 100)]),
        "banner", -1, length=FAN_M)
    # upper end cloths (hidden while that end's tifo is up: they would cover its top rows)
    add("upper_home", fan_cloth("LA BARRA LOCAL", 20.0), "banner", 0, hide=0, length=20.0)
    add("upper_away", fan_cloth("AGUANTE RIVAL", 20.0), "banner", 1, hide=1, length=20.0)
    add("upper_spon_home", sponsor_cloth(tiles[5], 14.0), "banner", -1, hide=0, length=14.0)
    add("upper_spon_away", sponsor_cloth(tiles[3], 14.0), "banner", -1, hide=1, length=14.0)
    # vertical drops from the upper tier on the long sides
    DROP_W, DROP_H = 4.2, 3.3
    add("drop_holistec", drop_cloth(DROP_W, DROP_H, icon=icons["holistec"][0], bg=icons["holistec"][1]), "banner", -1)
    add("drop_importking", drop_cloth(DROP_W, DROP_H, icon=icons["importking"][0], bg=icons["importking"][1]),
        "banner", -1)
    add("drop_pjg", drop_cloth(DROP_W, DROP_H, icon=icons["pjg"][0], lines=["PJG", "SYSTEM"], bg=(255, 255, 255),
                               ink=assets.PJG_INK), "banner", -1)
    add("drop_anthony", drop_cloth(DROP_W, DROP_H, icon=icons["anthony"][0], lines=["ANTHONY", "BALDOCEDA"],
                                   bg=assets.TILE_DARK, round_icon=True), "banner", -1)
    add("drop_home", drop_cloth(DROP_W, DROP_H, team_lines=["VAMOS", "LOCAL"]), "banner", 0)
    add("drop_away", drop_cloth(DROP_W, DROP_H, team_lines=["AGUANTE", "RIVAL"]), "banner", 1)
    add("flag_home", flag(stripes="h"), "flag", 0)
    add("flag_away", flag(stripes="v"), "flag", 1)
    # hackathon Ready Set Go!: Anthony Baldoceda's face at the home end,
    # the sponsor logos at the away end (files in media/textures/sponsors)
    add("tifo_home", tifo_face(os.path.join(media, "textures", "sponsors", "anthony.jpg"), "ANTHONY", "BALDOCEDA"),
        "tifo", 0)
    add("tifo_away", tifo_sponsors(sponsor_rows()), "tifo", 1)

    names = list(items)
    for name, (img, mask, kind, team, hide, _) in items.items():
        img.save(os.path.join(tex_dir, name + ".png"))
        mask.save(os.path.join(tex_dir, name + "_mask.png"))
    with open(os.path.join(tex_dir, "fx_items.txt"), "w") as f:
        f.write("# written by tools/tifo_gen.py: name kind team [hidden while this team's tifo is up]\n")
        for name, (_, _, kind, team, hide, _) in items.items():
            f.write(f"{name} {kind} {team}" + (f" {hide}" if hide >= 0 else "") + "\n")
    mat = {name: i for i, name in enumerate(names)}
    length = {name: v[5] for name, v in items.items()}

    quads = []
    LOW_Z0, LOW_Z1 = 0.85, 0.85 + CLOTH_H     # tied to the front fence, above the LED boards
    UP_Z1 = 9.15                              # just under the ring between the tiers
    UP_Z0 = UP_Z1 - CLOTH_H
    # ends, lower: tied to the fence behind the goal
    for side, row in ((-1, ["spon_pragmatic", "banner_vamos_local", "spon_anthony", "banner_barra_local", "spon_holistec"]),
                      (1, ["spon_gperu", "banner_rival", "spon_pjg", "banner_aguante_rival", "spon_importking"])):
        tag = "home" if side < 0 else "away"
        ys = row_positions([length[n] for n in row], 1.0)
        for k, (n, yc) in enumerate(zip(row, ys)):
            L = length[n]
            quads.append(end_quad(f"fx_low_{tag}_{k}", side, yc - L / 2, yc + L / 2, LOW_Z0, LOW_Z1, side * 63.9, mat[n]))
    # ends, upper tier front
    for side, row in ((-1, ["upper_home", "upper_spon_home", "upper_home"]),
                      (1, ["upper_away", "upper_spon_away", "upper_away"])):
        tag = "home" if side < 0 else "away"
        ys = row_positions([length[n] for n in row], 2.0)
        for k, (n, yc) in enumerate(zip(row, ys)):
            L = length[n]
            quads.append(end_quad(f"fx_up_{tag}_{k}", side, yc - L / 2, yc + L / 2, UP_Z0, UP_Z1, side * 78.7, mat[n]))
    # long sides, lower: tied to the fence behind the LED boards
    for side, row in ((1, ["spon_pragmatic", "banner_local_de_mi_vida", "spon_gperu", "spon_anthony", "spon_pjg",
                           "banner_siempre_contigo", "spon_holistec"]),
                      (-1, ["spon_importking", "banner_pasion_local", "spon_pragmatic", "banner_juego_limpio",
                            "spon_gperu", "banner_rival_de_corazon", "spon_pjg"])):
        tag = "far" if side > 0 else "main"
        xs = row_positions([length[n] for n in row], 1.5)
        for k, (n, xc) in enumerate(zip(row, xs)):
            L = length[n]
            quads.append(side_quad(f"fx_low_{tag}_{k}", side, xc - L / 2, xc + L / 2, LOW_Z0, LOW_Z1, side * 43.9, mat[n]))
    # long sides, upper tier front: cloths with drop banners between them
    for side, row, drops in ((1, ["banner_vamos_local", "spon_importking", "banner_juego_limpio", "spon_holistec",
                                  "banner_aguante_rival"],
                              ["drop_anthony", "drop_home", "drop_away", "drop_pjg"]),
                             (-1, ["spon_gperu", "banner_barra_local", "spon_pragmatic", "banner_rival",
                                   "spon_anthony"],
                              ["drop_holistec", "drop_home", "drop_away", "drop_importking"])):
        tag = "far" if side > 0 else "main"
        y = side * 58.7
        for k, (n, xc) in enumerate(zip(row, (-56.0, -28.0, 0.0, 28.0, 56.0))):
            L = length[n]
            quads.append(side_quad(f"fx_up_{tag}_{k}", side, xc - L / 2, xc + L / 2, UP_Z0, UP_Z1, y, mat[n]))
        for k, (n, xc) in enumerate(zip(drops, (-42.0, -14.0, 14.0, 42.0))):
            quads.append(side_quad(f"fx_drop_{tag}_{k}", side, xc - DROP_W / 2, xc + DROP_W / 2,
                                   UP_Z1 - DROP_H, UP_Z1, y - side * 0.05, mat[n]))
    # big flags in the barras, above the fans' heads
    flag_spots = [(66.4, -27), (69.6, -9), (66.4, 9), (69.6, 27), (73.6, -18), (73.6, 18), (76.8, 0)]
    for side, fname in ((-1, "flag_home"), (1, "flag_away")):
        for k, (xa, yc) in enumerate(flag_spots):
            row_z = (xa - 64.0) / 0.8 * 0.3
            z0 = row_z + 1.2
            quads.append(end_quad(f"fx_flag_{'home' if side < 0 else 'away'}_{k}", side,
                                  yc - 1.5, yc + 1.5, z0, z0 + 3.4, side * xa, mat[fname]))
    # the giant tifo lies on the end-stand rows, just above the fans' heads
    for side, tname in ((-1, "tifo_home"), (1, "tifo_away")):
        xb, xt = 64.6 * side, 80.4 * side
        zb, zt = 2.0, 2.0 + (80.4 - 64.6) * 0.375
        y0, y1 = -36.0, 36.0
        if side < 0:
            corners = [(xb, y1, zb), (xb, y0, zb), (xt, y0, zt), (xt, y1, zt)]
        else:
            corners = [(xb, y0, zb), (xb, y1, zb), (xt, y1, zt), (xt, y0, zt)]
        quads.append(Quad(f"fx_{tname}", corners, mat[tname]))

    with open(os.path.join(obj_dir, "fx.ase"), "w") as f:
        f.write("*3DSMAX_ASCIIEXPORT	200\n*COMMENT \"tools/tifo_gen.py\"\n")
        f.write("*SCENE {\n	*SCENE_FILENAME \"fx\"\n	*SCENE_FIRSTFRAME 0\n	*SCENE_LASTFRAME 100\n	*SCENE_FRAMESPEED 30\n	*SCENE_TICKSPERFRAME 160\n	*SCENE_BACKGROUND_STATIC 0.0000	0.0000	0.0000\n	*SCENE_AMBIENT_STATIC 0.0000	0.0000	0.0000\n}\n")
        f.write(f"*MATERIAL_LIST {{\n	*MATERIAL_COUNT {len(names)}\n")
        for name in names:
            f.write(ase_material(mat[name], name, f"media/textures/tifo/{name}.png"))
        f.write("}\n")
        for q in quads:
            f.write(ase_geom(q))
    with open(os.path.join(obj_dir, "fx.object"), "w") as f:
        f.write("""<object>

	<geometry>
		<filename>fx.ase</filename>
		<name>stadium fx</name>
		<position>0, 0, 0</position>
		<rotation>0, 0, 0, 0</rotation>
		<properties>
			<physicable>false</physicable>
			<movable>false</movable>
		</properties>
	</geometry>

</object>
""")
    return names, len(quads)
