"""81b_teacher_faces.py (v4-81b-c) — FEMININE variant of 55a_expression_faces.py for Ma'am (Video 4 teacher v2):
slim arched brows, bigger brown irises with a black pupil + two catch-lights, eyeliner flick and three curled lashes
on every eye (open and blink). Writes only faces_seq/face_<START..START+39>.png (no mouths, no expr_map).
Args: out_dir start_index (441).  MAT_Teacher's face driver adds +40 to EX faces (81_teacher_v2.py look).
---- original header:
Original line-art expression set (meme-style Roblox faces: heavy lids, tapered brows, sweat drops, wrinkles),
drawn as two layers on the 2000 px face UV:
  upper faces  -> faces_seq/face_NNNN.png   (eyes, brows, nose, extras), every emotion with an open + blink frame
  mouths       -> mouths_seq/mouth_NNNN.png (rest mouths per emotion + 3 moods x 7 visemes for lip-sync)
Writes expr_map.json {emotions: {name: [open, blink]}, mouths: {name: idx}, rest_mouth: {...}, talk_mood: {...}}.
Args: out_dir start_index"""
import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

OUT = sys.argv[1]
START = int(sys.argv[2])
SS = 2
N = 2000 * SS
BLACK = (18, 16, 18, 255)
os.makedirs(os.path.join(OUT, "faces_seq"), exist_ok=True)
os.makedirs(os.path.join(OUT, "mouths_seq"), exist_ok=True)


def S(v):
    return v * SS


def canvas():
    return Image.new("RGBA", (N, N), (0, 0, 0, 0))


def save(im, path):
    im.resize((2000, 2000), Image.LANCZOS).save(path)


def bez(p0, p1, p2, p3, n=40):
    out = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        out.append((p0[0] * u ** 3 + 3 * p1[0] * u * u * t + 3 * p2[0] * u * t * t + p3[0] * t ** 3,
                    p0[1] * u ** 3 + 3 * p1[1] * u * u * t + 3 * p2[1] * u * t * t + p3[1] * t ** 3))
    return out


LW = 2.35


def stroke(d, pts, w0, w1=None, wmid=None, col=BLACK):
    """Tapered stroke as a filled polygon (widths in 2000-px units)."""
    w1 = w0 if w1 is None else w1
    w0, w1 = w0 * LW, w1 * LW
    wmid = None if wmid is None else wmid * LW
    n = len(pts)
    left, right = [], []
    for i, (x, y) in enumerate(pts):
        t = i / (n - 1)
        w = (w0 * (1 - t) + w1 * t)
        if wmid is not None:
            w += (wmid - (w0 + w1) / 2) * math.sin(math.pi * t)
        a = pts[max(i - 1, 0)]; b = pts[min(i + 1, n - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L, dx / L
        left.append((S(x + nx * w / 2), S(y + ny * w / 2))); right.append((S(x - nx * w / 2), S(y - ny * w / 2)))
    d.polygon(left + right[::-1], fill=col)
    for (x, y), w in ((pts[0], w0), (pts[-1], w1)):
        r = S(w / 2)
        d.ellipse([S(x) - r, S(y) - r, S(x) + r, S(y) + r], fill=col)


def line(d, pts, w, col=BLACK):
    stroke(d, pts, w, w, None, col)


# ------------------------------------------------------------------ eyes / brows
EYE = {"L": 640, "R": 1360}
EY = 790
EW = 175
BS = 1.45


BROWN = (92, 52, 34, 255)
BROWN_D = (52, 28, 20, 255)


def lashes(d, X, yof, sgn_unused=None, ext=1.0):
    """three curled lashes fanning out from the outer end of the upper lid; X(u) maps lid u to x, yof(u) to y.
    The path is integrated (direction turns upward along the lash) so it flicks out and up without hooking back."""
    for u, ang, ln in ((0.78, 18, 80), (0.96, 34, 98), (1.12, 50, 86)):
        x, y = X(u), yof(u)
        sx = 1 if X(u + 0.01) > X(u) else -1
        pts = [(x, y)]
        n = 12
        for i in range(1, n + 1):
            t = i / n
            a = math.radians(ang + 28 * t)
            x += sx * (ln * ext / n) * math.cos(a); y -= (ln * ext / n) * math.sin(a)
            pts.append((x, y))
        stroke(d, pts, 11, 2.5, 10)


def eye(im, side, open_=0.55, tilt=0.0, pdx=0.0, pdy=0.0, pr=40, low=0.45, heavy=26, bags=False,
        closed=None, wide=False, small_pupil=False, lid=0.0, lid_tilt=0.0):
    """side 'L' = viewer's left. u = -1 inner corner (towards the nose) .. +1 outer corner."""
    d = ImageDraw.Draw(im)
    cx = EYE[side]; sgn = -1 if side == "L" else 1          # x = cx + sgn*u*w
    w = EW
    X = lambda u: cx + sgn * u * w
    pr = pr * 1.95
    if closed:
        if closed == "happy":                                 # ^ arch
            pts = [(X(u), EY + 20 - 85 * (1 - u * u) ** 0.9 - tilt * u) for u in [i / 20 * 2 - 1 for i in range(21)]]
            stroke(d, pts, 16, 16, 28)
            lashes(d, X, lambda u: EY + 20 - 85 * max(0.0, 1 - u * u) ** 0.9 - tilt * u, ext=0.8)
        elif closed == "squint":                              # > <
            pts = [(X(-1.0), EY - 80), (X(0.8), EY), (X(-1.0), EY + 75)]
            stroke(d, bez(pts[0], ((pts[0][0] + pts[1][0]) / 2, EY - 30), ((pts[0][0] + pts[1][0]) / 2, EY - 10), pts[1], 20), 22, 18)
            stroke(d, bez(pts[1], ((pts[2][0] + pts[1][0]) / 2, EY + 10), ((pts[2][0] + pts[1][0]) / 2, EY + 28), pts[2], 20), 18, 22)
        else:                                                 # blink: lid line with lashes
            pts = [(X(u), EY + 10 + 40 * (1 - u * u) - tilt * u * 0.6) for u in [i / 20 * 2 - 1 for i in range(21)]]
            stroke(d, pts, 14, 22, 26)
            line(d, [(X(0.95), EY + 4 - tilt * 0.6), (X(1.18), EY - 14 - tilt * 0.6)], 10)
            # closed lashes hang down-out
            for u, ln in ((0.55, 46), (0.8, 54), (1.02, 50)):
                y0 = EY + 10 + 40 * (1 - u * u) - tilt * u * 0.6
                stroke(d, [(X(u), y0), (X(u + 0.12), y0 + ln * 0.55), (X(u + 0.22), y0 + ln * 0.8)], 11, 3, 10)
        return
    hu = 70 + 120 * open_ + (40 if wide else 0)
    hl = 55 + 90 * low
    us = [i / 40 * 2 - 1 for i in range(41)]
    up = [(X(u), EY - hu * (1 - u * u) ** 0.75 - tilt * u) for u in us]
    lo = [(X(u), EY + hl * (1 - u * u) ** 1.1 - tilt * u * 0.5) for u in us]
    # sclera + clipped pupil
    mask = Image.new("L", (N, N), 0)
    md = ImageDraw.Draw(mask)
    md.polygon([(S(x), S(y)) for x, y in up + lo[::-1]], fill=255)
    top, bot = EY - hu, EY + hl
    ylid = lambda u: top + lid * (hu + hl) - lid_tilt * u
    if lid > 0:
        cut = [(X(u), ylid(u)) for u in [i / 20 * 2.6 - 1.3 for i in range(21)]]
        md.polygon([(S(x), S(y)) for x, y in cut] + [(S(cut[-1][0]), 0), (S(cut[0][0]), 0)], fill=0)
    layer = Image.new("RGBA", (N, N), (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
    ld.polygon([(S(x), S(y)) for x, y in up + lo[::-1]], fill=(250, 250, 248, 255))
    pr2 = pr * (0.72 if small_pupil else 1.22)
    px, py = cx + pdx * 85, EY + pdy * 40 + 4
    ld.ellipse([S(px - pr2), S(py - pr2), S(px + pr2), S(py + pr2)], fill=BROWN_D)
    ld.ellipse([S(px - pr2 * 0.86), S(py - pr2 * 0.86), S(px + pr2 * 0.86), S(py + pr2 * 0.86)], fill=BROWN)
    ld.ellipse([S(px - pr2 * 0.70), S(py + pr2 * 0.05 - pr2 * 0.55), S(px + pr2 * 0.70), S(py + pr2 * 0.05 + pr2 * 0.80)], fill=(150, 92, 58, 255))
    ld.ellipse([S(px - pr2 * 0.48), S(py - pr2 * 0.48), S(px + pr2 * 0.48), S(py + pr2 * 0.48)], fill=BLACK)
    hr = pr2 * 0.30
    ld.ellipse([S(px + pr2 * 0.28 - hr), S(py - pr2 * 0.36 - hr), S(px + pr2 * 0.28 + hr), S(py - pr2 * 0.36 + hr)], fill=(255, 255, 255, 255))
    hr2 = pr2 * 0.13
    ld.ellipse([S(px - pr2 * 0.35 - hr2), S(py + pr2 * 0.40 - hr2), S(px - pr2 * 0.35 + hr2), S(py + pr2 * 0.40 + hr2)], fill=(255, 255, 255, 230))
    clipped = Image.new("RGBA", (N, N), (0, 0, 0, 0)); clipped.paste(layer, (0, 0), mask)
    im.alpha_composite(clipped)
    d = ImageDraw.Draw(im)
    # heavy upper lid (+ flick past the outer corner), thin lower lid
    if lid > 0:
        stroke(d, up, 5, 5, 8)                                                  # crease
        lu = [u for u in us if ylid(u) <= EY + hl * (1 - u * u) ** 1.1 - tilt * u * 0.5]
        if lu:
            lpts = [(X(u), max(ylid(u), EY - hu * (1 - u * u) ** 0.75 - tilt * u)) for u in lu]
            stroke(d, lpts + [(X(1.18), ylid(1.18) - 6)], 18, 14, heavy * 1.15)
        stroke(d, lo[10:38], 5, 8, 9)
        if bags:
            stroke(d, [(X(u), EY + hl + 26 + 16 * (1 - u * u) - tilt * u * 0.5) for u in us[12:36]], 3, 5, 7)
        lashes(d, X, lambda u: max(ylid(min(u, 1.18)), EY - hu * max(0.0, 1 - u * u) ** 0.75 - tilt * u) - 4)
        return
    ext = up + [(X(1.16), EY - tilt * 1.16 - 10)]
    stroke(d, ext, 12, 10, heavy)
    lashes(d, X, lambda u: EY - hu * max(0.0, 1 - u * u) ** 0.75 - tilt * u - 4)
    if heavy >= 24:
        stroke(d, [(X(u), y - heavy * 0.35) for (x, y), u in zip(up[6:36], us[6:36])], 6, 6, 10)   # double lid line
    stroke(d, lo[10:38], 5, 8, 9)
    if bags:
        stroke(d, [(X(u), EY + hl + 26 + 16 * (1 - u * u) - tilt * u * 0.5) for u in us[12:36]], 3, 5, 7)


def brow(im, side, inner=150, outer=150, arch=18, thick=34, wave=0.0):
    thick = thick * 0.78
    arch = arch + 14
    """heights above the eye centre at the inner and outer end."""
    d = ImageDraw.Draw(im)
    cx = EYE[side]; sgn = -1 if side == "L" else 1
    pts = []
    for i in range(31):
        t = i / 30; u = -1.05 + 2.25 * t
        y = EY - BS * (inner * (1 - t) + outer * t) - arch * math.sin(math.pi * t) + wave * math.sin(3 * math.pi * t) * 8
        pts.append((cx + sgn * u * EW, y))
    stroke(d, pts, thick * 0.95, thick * 0.35, thick * 1.08)


def nose(im, kind=1):
    d = ImageDraw.Draw(im)
    if kind == 1:
        line(d, bez((1015, 960), (1035, 1030), (1048, 1080), (1000, 1105), 20), 10)
    elif kind == 2:
        line(d, bez((960, 975), (975, 995), (1000, 1000), (1018, 985), 12), 8)
        line(d, bez((1040, 975), (1030, 995), (1012, 1000), (1000, 992), 12), 7)


def sweat(im, x, y, s=1.0):
    d = ImageDraw.Draw(im)
    pts = bez((x, y - 70 * s), (x - 45 * s, y), (x - 40 * s, y + 40 * s), (x, y + 42 * s), 20) + \
          bez((x, y + 42 * s), (x + 40 * s, y + 40 * s), (x + 45 * s, y), (x, y - 70 * s), 20)
    d.polygon([(S(a), S(b)) for a, b in pts], fill=(176, 218, 255, 255))
    line(d, pts, 7, (40, 70, 120, 255))
    d.ellipse([S(x - 12 * s), S(y + 4 * s), S(x + 2 * s), S(y + 22 * s)], fill=(255, 255, 255, 255))


def wrinkles(im, y0=300, n=3):
    d = ImageDraw.Draw(im)
    for k in range(n):
        y = y0 + k * 34
        pts = [(760 + i * 24, y + 7 * math.sin(i * 0.9 + k)) for i in range(21)]
        stroke(d, pts, 3, 3, 7)


def knit(im):
    d = ImageDraw.Draw(im)
    for x in (975, 1025):
        line(d, bez((x, 560), (x + (8 if x > 1000 else -8), 590), (x, 620), (x + (6 if x > 1000 else -6), 650), 12), 7)


def vein(im, x=1560, y=330):
    d = ImageDraw.Draw(im)
    red = (210, 30, 40, 255)
    for a in (0, 90, 180, 270):
        r = math.radians(a + 45)
        p = (x + math.cos(r) * 30, y + math.sin(r) * 30)
        q = (x + math.cos(r) * 100, y + math.sin(r) * 100)
        line(d, bez(p, ((p[0] + q[0]) / 2 + 10, (p[1] + q[1]) / 2 - 10), ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), q, 8), 13, red)


def blush(im):
    lay = Image.new("RGBA", (N, N), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for cx in (600, 1400):
        d.ellipse([S(cx - 150), S(1010), S(cx + 150), S(1110)], fill=(255, 110, 125, 150))
        for k in range(3):
            line(d, [(cx - 70 + k * 55, 1030), (cx - 90 + k * 55, 1085)], 6, (220, 80, 95, 220))
    im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(S(4))))


def tears(im):
    d = ImageDraw.Draw(im)
    for x in (520, 1480):
        pts = bez((x, 820), (x - 10, 960), (x + 12, 1120), (x - 5, 1300), 20)
        stroke(d, pts, 34, 18, 40, (150, 205, 255, 230))
        stroke(d, pts, 8, 5, 10, (60, 110, 180, 255))


# ------------------------------------------------------------------ emotions (upper face)
def upper(name, blink=False):
    im = canvas()
    cl = None
    E = dict(L={}, R={})
    B = dict(L={}, R={})
    extra = []
    if name == "neutral":
        E = {"L": dict(open_=0.6, lid=0.18), "R": dict(open_=0.6, lid=0.18)}; B = {"L": dict(inner=150, outer=150), "R": dict(inner=150, outer=150)}
    elif name == "smug":
        E = {"L": dict(open_=0.7, pdx=0.75, heavy=30, lid=0.42, lid_tilt=8), "R": dict(open_=0.7, pdx=0.75, heavy=30, lid=0.38, lid_tilt=-4)}
        B = {"L": dict(inner=125, outer=150, arch=8), "R": dict(inner=200, outer=250, arch=40)}
    elif name == "skeptical":
        E = {"L": dict(open_=0.6, heavy=32, lid=0.55, lid_tilt=10), "R": dict(open_=0.9, wide=True, small_pupil=True)}
        B = {"L": dict(inner=105, outer=140, arch=6, thick=38), "R": dict(inner=190, outer=210, arch=34)}
    elif name == "shocked":
        E = {"L": dict(open_=1.0, wide=True, small_pupil=True, low=0.8, heavy=18), "R": dict(open_=1.0, wide=True, small_pupil=True, low=0.8, heavy=18)}
        B = {"L": dict(inner=250, outer=230, arch=36, thick=30), "R": dict(inner=250, outer=230, arch=36, thick=30)}
        extra = ["wrinkles"]
    elif name == "angry":
        E = {"L": dict(open_=0.7, heavy=32, small_pupil=True, lid=0.4, lid_tilt=-40), "R": dict(open_=0.7, heavy=32, small_pupil=True, lid=0.4, lid_tilt=-40)}
        B = {"L": dict(inner=70, outer=200, arch=-6, thick=48), "R": dict(inner=70, outer=200, arch=-6, thick=48)}
        extra = ["knit", "vein"]
    elif name == "worried":
        E = {"L": dict(open_=0.8, pdy=0.3, lid=0.2, lid_tilt=24), "R": dict(open_=0.8, pdy=0.3, lid=0.2, lid_tilt=24)}
        B = {"L": dict(inner=200, outer=140, arch=10, thick=30), "R": dict(inner=200, outer=140, arch=10, thick=30)}
        extra = ["sweat_r", "wrinkles"]
    elif name == "nervous":
        E = {"L": dict(open_=0.72, pdx=-0.7, small_pupil=True, tilt=-8), "R": dict(open_=0.72, pdx=-0.7, small_pupil=True, tilt=-8)}
        B = {"L": dict(inner=210, outer=160, arch=12), "R": dict(inner=210, outer=160, arch=12)}
        extra = ["sweat_l", "sweat_r"]
    elif name == "bored":
        E = {"L": dict(open_=0.6, heavy=30, bags=True, pdy=0.5, lid=0.6), "R": dict(open_=0.6, heavy=30, bags=True, pdy=0.5, lid=0.6)}
        B = {"L": dict(inner=140, outer=125, arch=4), "R": dict(inner=140, outer=125, arch=4)}
    elif name == "happy":
        cl = "happy"; B = {"L": dict(inner=180, outer=175, arch=30), "R": dict(inner=180, outer=175, arch=30)}
        extra = ["blush"]
    elif name == "excited":
        E = {"L": dict(open_=0.95, wide=True, pr=50, low=0.65), "R": dict(open_=0.95, wide=True, pr=50, low=0.65)}
        B = {"L": dict(inner=230, outer=215, arch=40), "R": dict(inner=230, outer=215, arch=40)}
    elif name == "sideeye":
        E = {"L": dict(open_=0.6, pdx=1.0, heavy=30, lid=0.5, lid_tilt=-6), "R": dict(open_=0.6, pdx=1.0, heavy=30, lid=0.5, lid_tilt=-6)}
        B = {"L": dict(inner=120, outer=135, arch=6, thick=38), "R": dict(inner=130, outer=150, arch=8, thick=38)}
    elif name == "confused":
        E = {"L": dict(open_=0.75, small_pupil=True), "R": dict(open_=0.45, tilt=-6)}
        B = {"L": dict(inner=215, outer=200, arch=32), "R": dict(inner=120, outer=165, arch=-6, wave=1.0)}
        extra = ["sweat_r"]
    elif name == "laughing":
        cl = "squint"; B = {"L": dict(inner=200, outer=150, arch=20), "R": dict(inner=200, outer=150, arch=20)}
        extra = ["tears", "wrinkles"]
    elif name == "stunned":
        E = {"L": dict(open_=0.85, small_pupil=True, pr=22, heavy=14), "R": dict(open_=0.85, small_pupil=True, pr=22, heavy=14)}
        B = {"L": dict(inner=205, outer=205, arch=20, thick=26), "R": dict(inner=205, outer=205, arch=20, thick=26)}
    elif name == "sad":
        E = {"L": dict(open_=0.7, pdy=0.6, heavy=24, lid=0.35, lid_tilt=30), "R": dict(open_=0.7, pdy=0.6, heavy=24, lid=0.35, lid_tilt=30)}
        B = {"L": dict(inner=230, outer=110, arch=0, thick=32), "R": dict(inner=230, outer=110, arch=0, thick=32)}
        extra = ["tears_small"]
    elif name == "cocky":
        E = {"L": dict(open_=0.65, heavy=30, lid=0.42, lid_tilt=-18), "R": dict(open_=0.65, heavy=30, lid=0.42, lid_tilt=-18)}
        B = {"L": dict(inner=110, outer=185, arch=10, thick=40), "R": dict(inner=110, outer=185, arch=10, thick=40)}
    elif name == "wink":
        E = {"L": dict(open_=0.6), "R": {}}
        B = {"L": dict(inner=170, outer=185, arch=26), "R": dict(inner=150, outer=140, arch=12)}
        extra = ["wink_r", "blush"]
    elif name == "realize":
        E = {"L": dict(open_=0.9, wide=True, pr=30), "R": dict(open_=0.9, wide=True, pr=30)}
        B = {"L": dict(inner=240, outer=220, arch=24), "R": dict(inner=240, outer=220, arch=24)}
        extra = ["wrinkles", "sweat_l"]
    elif name == "annoyed":
        E = {"L": dict(open_=0.6, heavy=32, lid=0.55, lid_tilt=-14, pdy=0.2), "R": dict(open_=0.6, heavy=32, lid=0.55, lid_tilt=-14, pdy=0.2)}
        B = {"L": dict(inner=110, outer=150, arch=-2, thick=42), "R": dict(inner=110, outer=150, arch=-2, thick=42)}
        extra = ["knit"]
    elif name == "blank":
        E = {"L": dict(open_=0.55, pr=16, heavy=14, low=0.6), "R": dict(open_=0.55, pr=16, heavy=14, low=0.6)}
        B = {"L": dict(inner=170, outer=170, arch=10, thick=22), "R": dict(inner=170, outer=170, arch=10, thick=22)}
    for side in ("L", "R"):
        brow(im, side, **B[side])
    for side in ("L", "R"):
        if name == "wink" and side == "R":
            eye(im, "R", closed="happy")
        elif cl:
            eye(im, side, closed=cl)
        elif blink:
            eye(im, side, closed="blink", tilt=E[side].get("tilt", 0))
        else:
            eye(im, side, **E[side])
    nose(im, 1)
    for x in extra:
        if x == "wrinkles": wrinkles(im)
        elif x == "knit": knit(im)
        elif x == "vein": vein(im)
        elif x == "sweat_r": sweat(im, 1560, 560, 1.6)
        elif x == "sweat_l": sweat(im, 420, 600, 1.3)
        elif x == "blush": blush(im)
        elif x == "tears": tears(im)
        elif x == "tears_small":
            d = ImageDraw.Draw(im)
            for xx in (560, 1440):
                stroke(d, bez((xx, 900), (xx - 6, 960), (xx + 6, 1020), (xx, 1080), 12), 26, 14, 28, (150, 205, 255, 230))
    return im


EMOTIONS = ["neutral", "smug", "skeptical", "shocked", "angry", "worried", "nervous", "bored", "happy", "excited",
            "sideeye", "confused", "laughing", "stunned", "sad", "cocky", "wink", "realize", "annoyed", "blank"]


# ------------------------------------------------------------------ mouths
MX, MY = 1000, 1400
MS = 1.75


def mouth_line(d, w=200, lc=0, rc=0, sag=20, thick=16, ticks=False):
    w, lc, rc, sag = w * MS, lc * MS, rc * MS, sag * MS
    thick = thick * 1.45
    pts = bez((MX - w, MY + lc), (MX - w * 0.4, MY + sag + lc * 0.3), (MX + w * 0.4, MY + sag + rc * 0.3), (MX + w, MY + rc), 30)
    stroke(d, pts, thick * 0.6, thick * 0.6, thick * 1.1)
    if ticks:
        for sx, c in ((-1, lc), (1, rc)):
            if c < -20:
                x = MX + sx * w; y = MY + c
                line(d, bez((x + sx * 6, y - 26), (x + sx * 22, y - 6), (x + sx * 22, y + 14), (x + sx * 8, y + 34), 10), 8)


def mouth_open(im, w=170, top=-30, bot=80, lc=0, rc=0, teeth_top=0.3, teeth_bot=0.0, tongue=False, round_=False):
    w, top, bot, lc, rc = w * MS, top * MS, bot * MS, lc * MS, rc * MS
    d = ImageDraw.Draw(im)
    if round_:
        box = [MX - w, MY + top, MX + w, MY + bot]
        d.ellipse([S(v) for v in box], fill=(54, 14, 20, 255))
        if tongue:
            d.ellipse([S(MX - w * 0.55), S(MY + bot - (bot - top) * 0.45), S(MX + w * 0.55), S(MY + bot + 10)], fill=(230, 110, 120, 255))
        d.ellipse([S(v) for v in box], outline=BLACK, width=S(26))
        return
    upper = bez((MX - w, MY + lc), (MX - w * 0.45, MY + top), (MX + w * 0.45, MY + top), (MX + w, MY + rc), 30)
    lower = bez((MX + w, MY + rc), (MX + w * 0.45, MY + bot), (MX - w * 0.45, MY + bot), (MX - w, MY + lc), 30)
    poly = upper + lower
    mask = Image.new("L", (N, N), 0); ImageDraw.Draw(mask).polygon([(S(x), S(y)) for x, y in poly], fill=255)
    lay = Image.new("RGBA", (N, N), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    ld.polygon([(S(x), S(y)) for x, y in poly], fill=(54, 14, 20, 255))
    h = bot - top
    if tongue:
        ld.ellipse([S(MX - w * 0.6), S(MY + bot - h * 0.42), S(MX + w * 0.6), S(MY + bot + h * 0.3)], fill=(232, 112, 122, 255))
        ld.line([S(MX), S(MY + bot - h * 0.3), S(MX), S(MY + bot)], fill=(190, 70, 85, 255), width=S(5))
    if teeth_top > 0:
        tt = [(x, y + h * teeth_top) for x, y in upper[::-1]]
        ld.polygon([(S(x), S(y)) for x, y in upper + tt], fill=(252, 252, 248, 255))
        for k in range(1, 6):
            x = MX - w + 2 * w * k / 6
            ld.line([S(x), S(MY + top - 10), S(x), S(MY + top + h * teeth_top + 6)], fill=(150, 150, 150, 255), width=S(3))
    if teeth_bot > 0:
        bt = [(x, y - h * teeth_bot) for x, y in lower[::-1]]
        ld.polygon([(S(x), S(y)) for x, y in lower + bt], fill=(245, 245, 240, 255))
    cl = Image.new("RGBA", (N, N), (0, 0, 0, 0)); cl.paste(lay, (0, 0), mask)
    im.alpha_composite(cl)
    d = ImageDraw.Draw(im)
    stroke(d, poly + [poly[0]], 16, 16, 17)


def mouth_teeth(im, w=170, h=60, lc=0, rc=0):
    w, h, lc, rc = w * MS, h * MS, lc * MS, rc * MS
    d = ImageDraw.Draw(im)
    poly = bez((MX - w, MY + lc), (MX - w * 0.4, MY - h / 2), (MX + w * 0.4, MY - h / 2), (MX + w, MY + rc), 20) + \
        bez((MX + w, MY + rc), (MX + w * 0.4, MY + h / 2 + 10), (MX - w * 0.4, MY + h / 2 + 10), (MX - w, MY + lc), 20)
    d.polygon([(S(x), S(y)) for x, y in poly], fill=(250, 250, 246, 255))
    line(d, [(MX - w * 0.9, MY + (lc + rc) / 4), (MX + w * 0.9, MY + (lc + rc) / 4)], 5)
    for k in range(1, 7):
        x = MX - w + 2 * w * k / 7
        line(d, [(x, MY - h / 2 + 8), (x, MY + h / 2 + 2)], 4)
    stroke(d, poly + [poly[0]], 16, 16, 16)


def mouth_wavy(d, w=180):
    w = w * MS
    pts = [(MX - w + i * 2 * w / 40, MY + 12 * math.sin(i / 40 * 4 * math.pi)) for i in range(41)]
    stroke(d, pts, 10, 10, 14)


def mouth_pursed(im):
    d = ImageDraw.Draw(im)
    d.ellipse([S(MX - 52), S(MY - 34), S(MX + 52), S(MY + 38)], fill=(70, 22, 28, 255))
    d.ellipse([S(MX - 52), S(MY - 34), S(MX + 52), S(MY + 38)], outline=BLACK, width=S(14))
    for a in (200, 250, 290, 340):
        r = math.radians(a)
        line(d, [(MX + math.cos(r) * 70, MY + math.sin(r) * 55), (MX + math.cos(r) * 95, MY + math.sin(r) * 75)], 6)


def mouth(name):
    im = canvas(); d = ImageDraw.Draw(im)
    if name == "line": mouth_line(d, 190, 0, 0, 8)
    elif name == "flat": mouth_line(d, 150, 4, 4, 2, 14)
    elif name == "flat_down": mouth_line(d, 160, 26, 18, -18, 16)
    elif name == "smirk": mouth_line(d, 180, 10, -48, 12, 16, ticks=True)
    elif name == "smile": mouth_line(d, 200, -36, -36, 46, 18, ticks=True)
    elif name == "frown": mouth_line(d, 170, 40, 40, -38, 18)
    elif name == "crooked": mouth_line(d, 150, -10, 22, 6, 14); line(d, [(MX + 150, MY + 22), (MX + 185, MY + 2)], 10)
    elif name == "wavy": mouth_wavy(d)
    elif name == "grimace": mouth_teeth(im, 175, 64, 10, 10)
    elif name == "grin_teeth": mouth_open(im, 200, -40, 70, -40, -40, 0.55, 0.0)
    elif name == "big_grin": mouth_open(im, 220, -30, 130, -50, -50, 0.3, 0.0, tongue=True)
    elif name == "laugh": mouth_open(im, 210, -50, 170, -40, -40, 0.25, 0.0, tongue=True)
    elif name == "o_open": mouth_open(im, 85, -60, 110, round_=True)
    elif name == "o_small": mouth_open(im, 48, -30, 50, round_=True)
    elif name == "shout": mouth_open(im, 190, -70, 170, 20, 20, 0.22, 0.12, tongue=True)
    elif name == "smirk_teeth": mouth_open(im, 170, -20, 30, 8, -50, 0.6, 0.0)
    elif name == "pursed": mouth_pursed(im)
    elif name == "pout": mouth_line(d, 110, 22, 22, -26, 20); mouth_line(d, 70, 30, 30, 14, 10)
    return im


REST = ["line", "flat", "flat_down", "smirk", "smile", "frown", "crooked", "wavy", "grimace", "grin_teeth",
        "big_grin", "laugh", "o_open", "o_small", "shout", "smirk_teeth", "pursed", "pout"]
MOODS = {"neutral": 0, "happy": -34, "shout": 22}
VIS = ["MBP", "small", "E", "AI", "O", "FV", "rest"]


def viseme(mood, v):
    c = MOODS[mood]; k = 1.3 if mood == "shout" else 1.0
    im = canvas(); d = ImageDraw.Draw(im)
    if v == "rest":
        if mood == "happy": mouth_line(d, 190, c, c, 30, 16, ticks=True)
        elif mood == "shout": mouth_line(d, 160, c, c, -20, 18)
        else: mouth_line(d, 170, 0, 0, 6, 15)
    elif v == "MBP": mouth_line(d, 150, c * 0.6, c * 0.6, 4, 22)
    elif v == "small": mouth_open(im, 150, -22, 62 * k, c, c, 0.35, 0.0)
    elif v == "E": mouth_open(im, 195, -30, 72 * k, c, c, 0.45, 0.16)
    elif v == "AI": mouth_open(im, 175, -44, 140 * k, c, c, 0.2, 0.0, tongue=True)
    elif v == "O": mouth_open(im, 78, -56, 96 * k, round_=True)
    elif v == "FV": mouth_open(im, 150, -10, 34, c, c, 0.7, 0.0); line(d, [(MX - 120, MY + 30), (MX + 120, MY + 30)], 14)
    return im


REST_FOR = {"neutral": "line", "smug": "smirk", "skeptical": "flat_down", "shocked": "o_open", "angry": "shout",
            "worried": "wavy", "nervous": "grimace", "bored": "flat", "happy": "smile", "excited": "big_grin",
            "sideeye": "flat", "confused": "crooked", "laughing": "laugh", "stunned": "o_small", "sad": "frown",
            "cocky": "smirk_teeth", "wink": "smirk", "realize": "o_open", "annoyed": "flat_down", "blank": "line"}
TALK_MOOD = {e: ("happy" if e in ("smug", "happy", "excited", "cocky", "wink", "laughing") else
                 "shout" if e in ("angry", "annoyed") else "neutral") for e in EMOTIONS}

idx = START
for e in EMOTIONS:
    for blink in (False, True):
        save(upper(e, blink), os.path.join(OUT, "faces_seq", f"face_{idx:04d}.png")); idx += 1
print("teacher faces", START, "->", idx - 1)
