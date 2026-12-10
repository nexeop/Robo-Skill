"""Brother v2 clothing templates (Roblox shirt/pants layout at 4x: 2340x2236) + cheek bandage overlay.
White hoodie (V hood collar, blue drawstrings, pixel game-pad print, kangaroo pocket, ribbed hem),
blue backpack straps on the front and the blue backpack on the back, short blue sleeves with rolled cuffs,
black wristband on the left wrist; black cargo shorts with flap pockets, skin, white socks with blue stripes."""
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = sys.argv[1] if len(sys.argv) > 1 else "/mnt/user-data/outputs/Nexe/08_short/tex/brother_v2"
os.makedirs(OUT, exist_ok=True)
S = 4
W, H = 585 * S, 559 * S
TORSO = {"F": (231, 74, 128, 128), "B": (427, 74, 128, 128), "R": (165, 74, 64, 128), "L": (361, 74, 64, 128),
         "U": (231, 8, 128, 64), "D": (231, 204, 128, 64)}
RLIMB = {"L": (19, 355, 64, 128), "B": (85, 355, 64, 128), "R": (151, 355, 64, 128), "F": (217, 355, 64, 128),
         "U": (217, 289, 64, 64), "D": (217, 485, 64, 64)}
LLIMB = {"F": (308, 355, 64, 128), "L": (374, 355, 64, 128), "B": (440, 355, 64, 128), "R": (506, 355, 64, 128),
         "U": (308, 289, 64, 64), "D": (308, 485, 64, 64)}
rng = np.random.default_rng(7)

WHITE = (234, 235, 238)
BLUE = (30, 72, 205)
BLUE_D = (18, 46, 150)
NAVY = (24, 38, 92)
BLACK = (26, 26, 29)
GREY = (150, 152, 160)
SOCK = (240, 240, 243)


def box(r):
    x, y, w, h = r
    return x * S, y * S, w * S, h * S


def fabric(w, h, base, amp=7, ribs=None):
    """Base colour with fine weave noise and soft darkening towards the edges."""
    a = np.zeros((h, w, 3), np.float32) + np.array(base, np.float32)
    n = rng.normal(0, amp, (h, w, 1)).astype(np.float32)
    n += rng.normal(0, amp * 0.6, (h // 2 + 1, w // 2 + 1, 1)).repeat(2, 0).repeat(2, 1)[:h, :w]
    a += n
    if ribs:
        xs = np.arange(w)
        a += (np.sin(xs * 2 * math.pi / ribs) * 6)[None, :, None]
    yy, xx = np.mgrid[0:h, 0:w]
    edge = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)).astype(np.float32)
    a *= (0.90 + 0.10 * np.clip(edge / (0.10 * min(w, h)), 0, 1))[..., None]
    return np.clip(a, 0, 255)


def paste_arr(canvas, arr, x, y, alpha=None):
    h, w = arr.shape[:2]
    im = Image.fromarray(arr.astype(np.uint8), "RGB").convert("RGBA")
    if alpha is not None:
        im.putalpha(alpha)
    canvas.alpha_composite(im, (x, y))


def layer(w, h):
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def shade_poly(d, pts, fill, outline=None, width=0):
    d.polygon(pts, fill=fill)
    if outline:
        d.line(pts + [pts[0]], fill=outline, width=width, joint="curve")


# ---------------------------------------------------------------- game-pad pixel art (navy outline, pale fill)
PAD = [
    "....NNNNNNNNNNNN....",
    "..NNPPPPPPPPPPPPNN..",
    ".NPPPPPPPPPPPPPPPPN.",
    "NPPPNPPPPPPPPPPNPPPN",
    "NPPNNNPPPPPPPPNPNPPN",
    "NPPPNPPPPPPPPPPNPPPN",
    "NPPPPPPPNNNNPPPPPPPN",
    "NPPPPPPNN..NNPPPPPPN",
    "NPPPPPNN....NNPPPPPN",
    ".NNNNNN......NNNNNN.",
]


def draw_pad(d, cx, cy, cell):
    w = len(PAD[0]) * cell; h = len(PAD) * cell
    x0, y0 = cx - w // 2, cy - h // 2
    for j, row in enumerate(PAD):
        for i, ch in enumerate(row):
            if ch == ".":
                continue
            col = NAVY if ch == "N" else (206, 216, 242)
            if ch == "P" and j <= 2:
                col = (226, 232, 248)
            d.rectangle([x0 + i * cell, y0 + j * cell, x0 + (i + 1) * cell - 1, y0 + (j + 1) * cell - 1], fill=col + (255,))


# ---------------------------------------------------------------- shirt
shirt = Image.new("RGBA", (W, H), (0, 0, 0, 0))
# torso faces
for k in "FBRLUD":
    x, y, w, h = box(TORSO[k])
    paste_arr(shirt, fabric(w, h, WHITE, ribs=6 if k == "D" else None), x, y)

# front
x, y, w, h = box(TORSO["F"])
L = layer(w, h); d = ImageDraw.Draw(L)
# hood collar: V neck with the hood roll around it
shade_poly(d, [(118, 0), (256, 150), (394, 0)], (226, 227, 231, 255))
shade_poly(d, [(168, 0), (256, 104), (344, 0)], (204, 205, 212, 255))
d.line([(118, 0), (256, 150), (394, 0)], fill=(196, 197, 204, 255), width=6)
d.line([(160, 0), (256, 112), (352, 0)], fill=(246, 246, 248, 255), width=10)
# eyelets + drawstrings + aglets
for sx, ex in ((214, 206), (298, 306)):
    d.ellipse([sx - 9, 128, sx + 9, 146], fill=(70, 72, 80, 255))
    d.line([(sx, 137), (ex, 202)], fill=BLUE + (255,), width=15)
    d.line([(sx + 3, 140), (ex + 3, 198)], fill=(80, 120, 235, 255), width=4)
    d.rounded_rectangle([ex - 9, 198, ex + 9, 232], 4, fill=(160, 162, 172, 255), outline=(110, 112, 120, 255), width=2)
# backpack straps: blue padded shoulder part, grey buckle, black webbing under the arms
for side in (0, 1):
    def X(v):
        return v if side == 0 else w - v
    pad = [(X(8), 0), (X(84), 0), (X(78), 210), (X(14), 216)]
    shade_poly(d, pad, BLUE + (255,), BLUE_D + (255,), 6)
    d.line([(X(46), 6), (X(46), 204)], fill=(20, 54, 170, 255), width=3)
    for yy in range(26, 200, 34):
        d.line([(X(18), yy), (X(74), yy - 4)], fill=(48, 92, 222, 255), width=2)
    d.rounded_rectangle([min(X(18), X(74)), 212, max(X(18), X(74)), 240], 5,
                        fill=(120, 122, 130, 255), outline=(70, 72, 78, 255), width=4)
    web = [(X(30), 238), (X(62), 238), (X(40), 360), (X(4), 372)]
    shade_poly(d, web, BLACK + (255,))
    d.line([(X(30), 244), (X(12), 362)], fill=(60, 60, 66, 255), width=2)
# print
draw_pad(d, 256, 318, 12)
# kangaroo pocket
pk = [(146, 390), (366, 390), (398, 474), (114, 474)]
shade_poly(d, pk, (224, 225, 230, 255), (196, 197, 205, 255), 5)
d.line([(146, 390), (114, 474)], fill=(180, 181, 190, 255), width=8)
d.line([(366, 390), (398, 474)], fill=(180, 181, 190, 255), width=8)
d.line([(150, 400), (362, 400)], fill=(206, 207, 214, 255), width=3)
# ribbed hem
d.rectangle([0, 474, w, h], fill=(222, 223, 228, 255))
for xx in range(0, w, 7):
    d.line([(xx, 476), (xx, h)], fill=(206, 207, 214, 255), width=2)
L = L.filter(ImageFilter.GaussianBlur(0.8))
shirt.alpha_composite(L, (x, y))

# back: hood drape + blue backpack
x, y, w, h = box(TORSO["B"])
L = layer(w, h); d = ImageDraw.Draw(L)
d.ellipse([110, -120, 402, 120], fill=(214, 215, 221, 255))
d.ellipse([140, -110, 372, 90], fill=(232, 233, 237, 255))
d.rounded_rectangle([54, 46, 458, 462], 70, fill=BLUE + (255,), outline=BLUE_D + (255,), width=8)
d.arc([84, 70, 428, 330], 195, 345, fill=(150, 154, 166, 255), width=7)        # main zip
d.rounded_rectangle([118, 262, 394, 440], 46, fill=(26, 64, 186, 255), outline=BLUE_D + (255,), width=6)
d.line([(140, 292), (372, 292)], fill=(150, 154, 166, 255), width=6)            # pocket zip
d.rounded_rectangle([238, 284, 254, 316], 4, fill=(190, 192, 200, 255))
d.rounded_rectangle([206, 28, 306, 58], 12, fill=BLACK + (255,))                 # grab handle
for xx in (92, 420):
    d.line([(xx, 90), (xx, 430)], fill=(22, 56, 170, 255), width=3)
L = L.filter(ImageFilter.GaussianBlur(0.8))
shirt.alpha_composite(L, (x, y))

# sides: strap webbing wraps to the back, backpack side band at the back edge
for k, back_left in (("R", True), ("L", False)):
    x, y, w, h = box(TORSO[k])
    L = layer(w, h); d = ImageDraw.Draw(L)
    bx0, bx1 = (0, 64) if back_left else (w - 64, w)
    d.rectangle([bx0, 50, bx1, 460], fill=BLUE + (255,))
    d.line([((bx0 + bx1) // 2, 60), ((bx0 + bx1) // 2, 450)], fill=(150, 154, 166, 255), width=5)
    d.polygon([(0, 360), (w, 372), (w, 404), (0, 392)] if not back_left else [(0, 372), (w, 360), (w, 392), (0, 404)],
              fill=BLACK + (255,))
    d.rectangle([0, 474, w, h], fill=(222, 223, 228, 255))
    for xx in range(0, w, 7):
        d.line([(xx, 476), (xx, h)], fill=(206, 207, 214, 255), width=2)
    shirt.alpha_composite(L.filter(ImageFilter.GaussianBlur(0.8)), (x, y))

# top: the straps over the shoulders, hood roll at the back
x, y, w, h = box(TORSO["U"])
L = layer(w, h); d = ImageDraw.Draw(L)
d.ellipse([120, -60, 392, 120], fill=(214, 215, 221, 255))
for xx in ((8, 84), (w - 84, w - 8)):
    d.rectangle([xx[0], 0, xx[1], h], fill=BLUE + (255,))
shirt.alpha_composite(L.filter(ImageFilter.GaussianBlur(0.8)), (x, y))

# sleeves (top 50 % of the arm, rolled cuff), black wristband on the LEFT wrist
for regions, left in ((RLIMB, False), (LLIMB, True)):
    for k, r in regions.items():
        x, y, w, h = box(r)
        if k == "U":
            paste_arr(shirt, fabric(w, h, BLUE, 6), x, y)
            continue
        if k == "D":
            continue
        sl = int(h * 0.50)
        paste_arr(shirt, fabric(w, sl, BLUE, 6), x, y)
        L = layer(w, h); d = ImageDraw.Draw(L)
        d.rectangle([0, sl - 46, w, sl], fill=(26, 64, 190, 255))
        d.line([(0, sl - 46), (w, sl - 46)], fill=(62, 104, 228, 255), width=5)
        d.line([(0, sl - 3), (w, sl - 3)], fill=BLUE_D + (255,), width=5)
        if left:
            d.rectangle([0, int(h * 0.80), w, int(h * 0.875)], fill=BLACK + (255,))
            d.line([(0, int(h * 0.80) + 4), (w, int(h * 0.80) + 4)], fill=(58, 58, 64, 255), width=3)
        shirt.alpha_composite(L, (x, y))
shirt.save(os.path.join(OUT, "brother_shirt_v2.png"))

# ---------------------------------------------------------------- pants
pants = Image.new("RGBA", (W, H), (0, 0, 0, 0))
for k in "FBRL":
    x, y, w, h = box(TORSO[k])
    y0 = int(h * 0.78)
    paste_arr(pants, fabric(w, h - y0, BLACK, 5), x, y + y0)
x, y, w, h = box(TORSO["D"])
paste_arr(pants, fabric(w, h, BLACK, 5), x, y)
SH, SK, SO = 0.55, 0.66, 1.0       # shorts end, sock start
for regions, right in ((RLIMB, True), (LLIMB, False)):
    outer = "R" if right else "L"
    for k, r in regions.items():
        x, y, w, h = box(r)
        if k == "U":
            paste_arr(pants, fabric(w, h, BLACK, 5), x, y)
            continue
        if k == "D":
            paste_arr(pants, fabric(w, h, SOCK, 4), x, y)
            continue
        sh = int(h * SH)
        paste_arr(pants, fabric(w, sh, BLACK, 5), x, y)
        sk = int(h * SK)
        paste_arr(pants, fabric(w, h - sk, SOCK, 4, ribs=8), x, y + sk)
        L = layer(w, h); d = ImageDraw.Draw(L)
        d.rectangle([0, sh - 26, w, sh], fill=(18, 18, 20, 255))
        d.line([(0, sh - 30), (w, sh - 30)], fill=(52, 52, 58, 255), width=3)
        for f0, f1 in ((0.685, 0.705), (0.72, 0.732)):
            d.rectangle([0, int(h * f0), w, int(h * f1)], fill=BLUE + (255,))
        d.rectangle([0, sk, w, sk + 10], fill=(222, 222, 228, 255))
        # cargo pockets: outer side, and on the outer half of the front
        if k == outer or k == "F":
            if k == outer:
                px0, px1 = 26, w - 26
            else:
                px0, px1 = (14, 150) if right else (w - 150, w - 14)
            d.rounded_rectangle([px0, 96, px1, 262], 10, fill=(34, 34, 38, 255), outline=(12, 12, 14, 255), width=5)
            d.rounded_rectangle([px0 - 4, 90, px1 + 4, 140], 8, fill=(40, 40, 45, 255), outline=(12, 12, 14, 255), width=5)
            d.line([(px0 + 10, 248), (px1 - 10, 248)], fill=(58, 58, 64, 255), width=2)
        if k == "F":
            d.line([(w // 2, 0), (w // 2, sh - 30)], fill=(16, 16, 18, 255), width=3)
        pants.alpha_composite(L, (x, y))
pants.save(os.path.join(OUT, "brother_pants_v2.png"))

# ---------------------------------------------------------------- bandage over every expression (face UV, 2000 px)
band = Image.new("RGBA", (2000, 2000), (0, 0, 0, 0))
B = Image.new("RGBA", (300, 120), (0, 0, 0, 0)); d = ImageDraw.Draw(B)
d.rounded_rectangle([4, 14, 296, 106], 44, fill=(226, 172, 132, 255), outline=(188, 132, 98, 255), width=6)
d.rounded_rectangle([108, 20, 192, 100], 14, fill=(242, 206, 172, 255), outline=(206, 156, 120, 255), width=4)
for px in (36, 60, 84, 216, 240, 264):
    for py in (44, 76):
        d.ellipse([px - 4, py - 4, px + 4, py + 4], fill=(196, 140, 104, 255))
B = B.rotate(-32, resample=Image.BICUBIC, expand=True)
band.alpha_composite(B, (560 - B.width // 2, 1000 - B.height // 2))
band.save(os.path.join(OUT, "brother_bandage.png"))
print("ok", OUT)
