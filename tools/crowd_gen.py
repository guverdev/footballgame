"""Crowd textures for the stadium seat strips.

Each seat strip in the stadium mesh is a vertical plane 1 m tall; the texture
repeats every 4 m. A frame is 1024 x 256 px (8 fans, 0.5 m each).

For every frame two images are written:
  frame_NN_base.png  RGBA. Team clothing is drawn in grey; its brightness is
                     the shading the game multiplies with the team colour.
  frame_NN_mask.png  L. Which team colour goes on each pixel:
                     0 none, 255 role A primary, 200 role A secondary,
                     150 role B primary, 100 role B secondary.
The game composites them with the real team colours at match start
(src/onthepitch/stadiumfx.cpp). Frames 0-3 are the waiting loop, 4-7 the
celebration loop.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

W, H = 1024, 256
SS = 2                       # supersampling
FANS = 8
CELL = W * SS // FANS        # 256 px at 2x = 0.5 m
CH = H * SS                  # 512 px at 2x = 1 m

MASK_A1, MASK_A2, MASK_B1, MASK_B2 = 255, 200, 150, 100

SKIN = [(236, 196, 160), (222, 172, 130), (198, 140, 100), (176, 120, 84),
        (150, 98, 66), (120, 78, 52), (226, 184, 148), (204, 156, 118)]
HAIR = [(24, 18, 14), (36, 26, 20), (58, 40, 28), (84, 60, 40), (30, 22, 18),
        (120, 90, 60), (150, 150, 150), (200, 170, 110)]
CLOTHES = [(40, 44, 58), (70, 70, 74), (24, 24, 26), (220, 220, 214), (96, 70, 52),
           (60, 84, 60), (130, 30, 36), (36, 60, 110), (180, 160, 120), (90, 90, 120)]
PANTS = [(40, 46, 70), (30, 30, 34), (70, 70, 76)]

GREY_SHIRT = 205   # base brightness for team-coloured cloth


def lerp(a, b, t):
    return a + (b - a) * t


class Fan:
    def __init__(self, rng, index):
        self.index = index
        self.empty = rng.random() < 0.03
        self.role = "A" if rng.random() < 0.5 else "B"
        self.team_shirt = rng.random() < 0.68
        self.scarf_neck = self.team_shirt and rng.random() < 0.35 or (not self.team_shirt and rng.random() < 0.3)
        self.long_sleeves = rng.random() < 0.45
        self.shirt = rng.choice(CLOTHES)
        self.skin = rng.choice(SKIN)
        self.hair = rng.choice(HAIR)
        self.hair_style = rng.choices(["short", "long", "bald", "curly", "cap", "beanie"],
                                      [40, 20, 6, 14, 14, 6])[0]
        self.cap_team = rng.random() < 0.6
        self.cap_colour = rng.choice(CLOTHES)
        self.seated = rng.random() < 0.72
        self.width = rng.uniform(0.88, 1.12)
        self.height = rng.uniform(-14, 14)
        self.x_jitter = rng.uniform(-14, 14)
        self.idle = rng.choice(["still", "clap", "sway", "talk", "still", "clap"])
        self.cheer = rng.choice(["jump", "scarf", "wave", "fist", "jump", "scarf"])
        self.phase = rng.randrange(4)
        self.lean = rng.choice([-1, 1])

    def codes(self):
        if self.role == "A":
            return MASK_A1, MASK_A2
        return MASK_B1, MASK_B2


def arm_points(sx, sy, upper_angle, fore_angle, upper=150, fore=135):
    """Angles in degrees, 0 = straight down, positive = towards +x."""
    ux = sx + math.sin(math.radians(upper_angle)) * upper
    uy = sy + math.cos(math.radians(upper_angle)) * upper
    hx = ux + math.sin(math.radians(fore_angle)) * fore
    hy = uy + math.cos(math.radians(fore_angle)) * fore
    return (ux, uy), (hx, hy)


def pose(fan, frame):
    """Returns (y_offset, standing, left_arm, right_arm, scarf_up).
    Arm = (upper_angle, fore_angle) for the fan's left (image right) and right side."""
    celebrating = frame >= 4
    t = (frame % 4 + fan.phase) % 4
    down_l, down_r = (-12, -6), (12, 6)
    if not celebrating:
        standing = not fan.seated
        if fan.idle == "clap":
            apart = 26 if t % 2 else 6
            return 0, standing, (-30, 150 - apart), (30, -150 + apart), False
        if fan.idle == "sway":
            return 0, standing, down_l, down_r, False
        if fan.idle == "talk":
            return 0, standing, (-18, 120), down_r, False
        return 0, standing, down_l, down_r, False
    # celebration: everybody up
    if fan.cheer == "jump":
        dy = [0, -22, -34, -14][t]
        return dy, True, (-150, -165), (150, 165), False
    if fan.cheer == "scarf":
        sw = [-10, 0, 10, 0][t]
        return 0, True, (-125 + sw, -165 + sw), (125 + sw, 165 + sw), True
    if fan.cheer == "wave":
        a = [150, 165, 180, 165][t]
        return 0, True, (-25, 140), (a, a + 10), False
    # fist pump
    up = t % 2 == 0
    return (-8 if up else 0), True, (-20, 145), ((165, 178) if up else (120, 200)), False


def draw_poly(d, m, pts, colour, code=None):
    d.polygon(pts, fill=colour)
    if m is not None:
        m.polygon(pts, fill=code if code is not None else 0)


def draw_limb(d, m, p0, p1, width, colour, code=0):
    d.line([p0, p1], fill=colour, width=int(width))
    r = width / 2
    for p in (p0, p1):
        d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=colour)
    if m is not None:
        m.line([p0, p1], fill=code, width=int(width))
        for p in (p0, p1):
            m.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=code)


def scarf_colours(code1, code2):
    return [(GREY_SHIRT, GREY_SHIRT, GREY_SHIRT, 255), code1], [(GREY_SHIRT, GREY_SHIRT, GREY_SHIRT, 255), code2]


def draw_fan(fan, frame, rng):
    layer = Image.new("RGBA", (CELL, CH), (0, 0, 0, 0))
    mask = Image.new("L", (CELL, CH), 0)
    if fan.empty:
        return layer, mask
    d = ImageDraw.Draw(layer)
    m = ImageDraw.Draw(mask)
    dy, standing, larm, rarm, scarf_up = pose(fan, frame)
    sway = 0
    if frame < 4 and fan.idle == "sway":
        sway = [-8, 0, 8, 0][(frame + fan.phase) % 4]
    if frame < 4 and fan.idle == "talk":
        sway = 6 * fan.lean
    cx = CELL / 2 + fan.x_jitter + sway
    head_r = 47 * fan.width
    if frame >= 4:
        head_cy = 112 + fan.height + dy   # standing, a bit lower so raised arms fit
    else:
        head_cy = (68 if standing else 218) + fan.height + dy
    shoulder_y = head_cy + head_r + 26
    half = 98 * fan.width
    code1, code2 = fan.codes()
    team = fan.team_shirt
    shirt_rgb = (GREY_SHIRT,) * 3 if team else fan.shirt
    shirt_code = code1 if team else 0
    trim_rgb = (GREY_SHIRT,) * 3 if team else tuple(max(0, c - 30) for c in fan.shirt)
    trim_code = code2 if team else 0

    # long hair behind the head
    if fan.hair_style == "long":
        d.ellipse([cx - head_r * 1.08, head_cy - head_r * 1.05, cx + head_r * 1.08, head_cy + head_r * 1.6], fill=fan.hair)

    # torso (to the bottom of the strip; the row in front hides the rest)
    torso = [(cx - half, shoulder_y + 14), (cx - half * 0.9, shoulder_y), (cx - 22, shoulder_y - 8),
             (cx + 22, shoulder_y - 8), (cx + half * 0.9, shoulder_y), (cx + half, shoulder_y + 14),
             (cx + half * 0.92, CH + 10), (cx - half * 0.92, CH + 10)]
    draw_poly(d, m, torso, shirt_rgb + (255,), shirt_code)
    # side shading and a stripe of the second colour on team shirts
    d.polygon([(cx + half * 0.55, shoulder_y + 4), (cx + half, shoulder_y + 14), (cx + half * 0.92, CH + 10), (cx + half * 0.5, CH + 10)],
              fill=tuple(int(c * 0.82) for c in shirt_rgb) + (255,))
    if team:
        m.polygon([(cx + half * 0.55, shoulder_y + 4), (cx + half, shoulder_y + 14), (cx + half * 0.92, CH + 10), (cx + half * 0.5, CH + 10)], fill=shirt_code)
        # collar in the second colour
        draw_poly(d, m, [(cx - 30, shoulder_y - 8), (cx + 30, shoulder_y - 8), (cx + 14, shoulder_y + 18), (cx - 14, shoulder_y + 18)],
                  trim_rgb + (255,), trim_code)
    # neck
    d.rectangle([cx - 16, head_cy + head_r * 0.6, cx + 16, shoulder_y], fill=tuple(int(c * 0.9) for c in fan.skin) + (255,))
    m.rectangle([cx - 16, head_cy + head_r * 0.6, cx + 16, shoulder_y], fill=0)

    # scarf round the neck
    if fan.scarf_neck and not scarf_up:
        y0 = shoulder_y - 6
        for k in range(6):
            col_code = code1 if k % 2 == 0 else code2
            rgb = (GREY_SHIRT,) * 3
            if not team and fan.role == "B":
                pass
            x0 = cx - 60 + k * 20
            draw_poly(d, m, [(x0, y0), (x0 + 20, y0), (x0 + 20, y0 + 26), (x0, y0 + 26)], rgb + (255,), col_code)
        # hanging end
        for k in range(5):
            col_code = code1 if k % 2 == 0 else code2
            draw_poly(d, m, [(cx + 30, y0 + 20 + k * 26), (cx + 56, y0 + 20 + k * 26), (cx + 56, y0 + 46 + k * 26), (cx + 30, y0 + 46 + k * 26)],
                      (GREY_SHIRT,) * 3 + (255,), col_code)

    # arms
    arm_w = 34 * fan.width
    sleeve_rgb = shirt_rgb + (255,)
    for side, (ua, fa) in ((-1, larm), (1, rarm)):
        sx = cx + side * (half * 0.88)
        sy = shoulder_y + 16
        elbow, hand = arm_points(sx, sy, ua, fa)
        draw_limb(d, m, (sx, sy), elbow, arm_w, sleeve_rgb, shirt_code)
        fore_rgb = sleeve_rgb if fan.long_sleeves else fan.skin + (255,)
        fore_code = shirt_code if fan.long_sleeves else 0
        draw_limb(d, m, elbow, hand, arm_w * 0.88, fore_rgb, fore_code)
        r = arm_w * 0.55
        d.ellipse([hand[0] - r, hand[1] - r, hand[0] + r, hand[1] + r], fill=fan.skin + (255,))
        m.ellipse([hand[0] - r, hand[1] - r, hand[0] + r, hand[1] + r], fill=0)
        if side == -1:
            left_hand = hand
        else:
            right_hand = hand

    # scarf held up between the hands
    if scarf_up:
        x0, x1 = min(left_hand[0], right_hand[0]), max(left_hand[0], right_hand[0])
        y = max(26, (left_hand[1] + right_hand[1]) / 2 - 10)
        n = 8
        for k in range(n):
            xa = lerp(x0 - 20, x1 + 20, k / n)
            xb = lerp(x0 - 20, x1 + 20, (k + 1) / n)
            col_code = code1 if k % 2 == 0 else code2
            draw_poly(d, m, [(xa, y - 18), (xb, y - 18), (xb, y + 18), (xa, y + 18)], (GREY_SHIRT,) * 3 + (255,), col_code)

    # head
    d.ellipse([cx - head_r * 0.92, head_cy - head_r, cx + head_r * 0.92, head_cy + head_r * 1.05], fill=fan.skin + (255,))
    m.ellipse([cx - head_r * 0.92, head_cy - head_r, cx + head_r * 0.92, head_cy + head_r * 1.05], fill=0)
    # ears and a soft shadow on one side of the face
    for s in (-1, 1):
        d.ellipse([cx + s * head_r * 0.92 - 9, head_cy - 6, cx + s * head_r * 0.92 + 9, head_cy + 20], fill=tuple(int(c * 0.92) for c in fan.skin) + (255,))
    d.chord([cx - head_r * 0.92, head_cy - head_r, cx + head_r * 0.92, head_cy + head_r * 1.05], 300, 60,
            fill=tuple(int(c * 0.9) for c in fan.skin) + (255,))
    # eyes / brows as a darker band so faces read from a distance
    d.rectangle([cx - head_r * 0.5, head_cy - 4, cx - head_r * 0.18, head_cy + 4], fill=(40, 30, 26, 255))
    d.rectangle([cx + head_r * 0.18, head_cy - 4, cx + head_r * 0.5, head_cy + 4], fill=(40, 30, 26, 255))
    if frame >= 4:
        # open mouth while celebrating
        d.ellipse([cx - 11, head_cy + head_r * 0.45, cx + 11, head_cy + head_r * 0.75], fill=(70, 30, 30, 255))

    # hair / caps
    hs = fan.hair_style
    top = [cx - head_r * 0.98, head_cy - head_r * 1.12, cx + head_r * 0.98, head_cy + head_r * 0.15]
    if hs in ("short", "long"):
        d.chord(top, 180, 360, fill=fan.hair + (255,))
        m.chord(top, 180, 360, fill=0)
    elif hs == "curly":
        for k in range(9):
            a = math.pi + k * math.pi / 8
            px, py = cx + math.cos(a) * head_r * 0.85, head_cy - head_r * 0.25 + math.sin(a) * head_r * 0.85
            d.ellipse([px - 20, py - 20, px + 20, py + 20], fill=fan.hair + (255,))
            m.ellipse([px - 20, py - 20, px + 20, py + 20], fill=0)
    elif hs in ("cap", "beanie"):
        rgb = (GREY_SHIRT,) * 3 if fan.cap_team else fan.cap_colour
        code = (code1 if hs == "cap" else code2) if fan.cap_team else 0
        cap = [cx - head_r, head_cy - head_r * 1.18, cx + head_r, head_cy + head_r * 0.3]
        d.chord(cap, 180, 360, fill=rgb + (255,))
        m.chord(cap, 180, 360, fill=code)
        if hs == "cap":
            brim = [(cx - head_r * 1.05, head_cy - head_r * 0.42), (cx + head_r * 1.05, head_cy - head_r * 0.42),
                    (cx + head_r * 0.9, head_cy - head_r * 0.3), (cx - head_r * 0.9, head_cy - head_r * 0.3)]
            draw_poly(d, m, brim, tuple(int(c * 0.8) for c in rgb) + (255,), code)
    return layer, mask


def outline(layer):
    alpha = layer.split()[3]
    grown = alpha.filter(ImageFilter.MaxFilter(7))
    edge = Image.new("RGBA", layer.size, (22, 20, 20, 255))
    out = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    out.paste(edge, (0, 0), grown)
    out.alpha_composite(layer)
    return out


def build(out_dir, preview_paths, seed=11):
    rng = random.Random(seed)
    os.makedirs(out_dir, exist_ok=True)
    fans = [Fan(rng, i) for i in range(FANS)]
    for frame in range(8):
        big = Image.new("RGBA", (W * SS, CH), (0, 0, 0, 0))
        big_mask = Image.new("L", (W * SS, CH), 0)
        for i, fan in enumerate(fans):
            layer, mask = draw_fan(fan, frame, rng)
            layer = outline(layer)
            big.alpha_composite(layer, (i * CELL, 0))
            # mask: paste only where the fan was drawn
            big_mask.paste(mask, (i * CELL, 0), mask.point(lambda v: 255 if v else 0))
        small = big.convert("RGBa").resize((W, H), Image.LANCZOS).convert("RGBA")
        small_mask = big_mask.resize((W, H), Image.NEAREST)
        small.save(os.path.join(out_dir, f"frame_{frame:02d}_base.png"))
        small_mask.save(os.path.join(out_dir, f"frame_{frame:02d}_mask.png"))
    # textures the stadium mesh loads (frame 0, neutral colours); the game
    # overwrites them with the team colours as soon as the match starts
    base = Image.open(os.path.join(out_dir, "frame_00_base.png"))
    mask = Image.open(os.path.join(out_dir, "frame_00_mask.png"))
    demo = composite(base, mask, (200, 40, 40), (250, 250, 250), (40, 70, 160), (250, 210, 40))
    for p in preview_paths:
        demo.save(p)
    return fans


def composite(base, mask, a1, a2, b1, b2):
    """Same maths as the game: team colour x (grey / GREY_SHIRT)."""
    out = base.copy()
    px = out.load()
    mk = mask.load()
    table = {MASK_A1: a1, MASK_A2: a2, MASK_B1: b1, MASK_B2: b2}
    for y in range(base.size[1]):
        for x in range(base.size[0]):
            code = mk[x, y]
            if code in table:
                r, g, b, a = px[x, y]
                col = table[code]
                s = r / GREY_SHIRT
                px[x, y] = (min(255, int(col[0] * s)), min(255, int(col[1] * s)), min(255, int(col[2] * s)), a)
    return out
