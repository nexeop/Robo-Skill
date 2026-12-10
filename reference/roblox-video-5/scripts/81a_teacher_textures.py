"""Teacher v2 ("Ma'am") clothing textures from the user's reference (run in the sandbox with PIL):
white ribbed crop tank top with a star necklace, black off-shoulder cropped track jacket (open, silver zip,
two white stripes down each sleeve, ribbed cuffs and hem), bare midriff, black studded belt with a silver buckle
and a hanging chain, black wide cargo pants with flap pockets and buckle straps; a soft blush overlay for the face.
Classic Roblox templates at 4x (2340x2236). Transparent shirt pixels show the pants / skin underneath."""
import math
import random

from PIL import Image, ImageDraw, ImageFilter

OUT = "/mnt/user-data/outputs/v4/tex/teacher_v2"
S = 4
W, H = 585 * S, 559 * S
rnd = random.Random(7)

TORSO = {"F": (231, 74, 128, 128), "B": (427, 74, 128, 128), "R": (165, 74, 64, 128), "L": (361, 74, 64, 128),
         "U": (231, 8, 128, 64), "D": (231, 204, 128, 64)}
RLIMB = {"L": (19, 355), "B": (85, 355), "R": (151, 355), "F": (217, 355), "U": (217, 289), "D": (217, 485)}
LLIMB = {"F": (308, 355), "L": (374, 355), "B": (440, 355), "R": (506, 355), "U": (308, 289), "D": (308, 485)}
BLACK = (22, 22, 25)
BLACK2 = (34, 34, 38)
WHITE = (236, 236, 232)
SILVER = (196, 198, 204)


def box(r):
    x, y, w, h = r
    return x * S, y * S, (x + w) * S, (y + h) * S


def limb_box(pos, w=64, h=128):
    return pos[0] * S, pos[1] * S, (pos[0] + w) * S, (pos[1] + h) * S


def fabric(img, b, col, noise=7, ribs=0, vertical_ribs=0):
    x0, y0, x1, y1 = [int(v) for v in b]
    d = ImageDraw.Draw(img)
    d.rectangle((x0, y0, x1 - 1, y1 - 1), fill=col + (255,))
    px = img.load()
    for y in range(y0, y1, 2):
        for x in range(x0, x1, 2):
            n = rnd.randint(-noise, noise)
            if vertical_ribs and ((x - x0) // vertical_ribs) % 2:
                n -= 9
            if ribs and ((y - y0) // ribs) % 2:
                n -= 9
            c = tuple(max(0, min(255, v + n)) for v in col) + (255,)
            for dy in (0, 1):
                for dx in (0, 1):
                    if x + dx < x1 and y + dy < y1:
                        px[x + dx, y + dy] = c


def edge_dark(img, b, k=26, w=10):
    x0, y0, x1, y1 = [int(v) for v in b]
    px = img.load()
    for y in range(y0, y1):
        for x in range(x0, x1):
            e = min(x - x0, x1 - 1 - x, y - y0, y1 - 1 - y)
            if e < w:
                r, g, bb, a = px[x, y]
                if a:
                    f = int(k * (1 - e / w))
                    px[x, y] = (max(0, r - f), max(0, g - f), max(0, bb - f), a)


def sub(b, fx0, fy0, fx1, fy1):
    x0, y0, x1, y1 = b
    return x0 + (x1 - x0) * fx0, y0 + (y1 - y0) * fy0, x0 + (x1 - x0) * fx1, y0 + (y1 - y0) * fy1


def star(cx, cy, r, ri=None):
    ri = ri or r * 0.45
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else ri
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


# ============================================================ SHIRT
shirt = Image.new("RGBA", (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(shirt)
F = box(TORSO["F"]); B_ = box(TORSO["B"]); R = box(TORSO["R"]); L = box(TORSO["L"]); U = box(TORSO["U"])
# --- crop tank top (front): straps + scoop + body to 60 %
tank = Image.new("RGBA", (W, H), (0, 0, 0, 0))
fabric(tank, sub(F, 0.18, 0.13, 0.82, 0.61), WHITE, 5, vertical_ribs=7)
td = ImageDraw.Draw(tank)
x0, y0, x1, y1 = F
fw, fh = x1 - x0, y1 - y0
td.ellipse((x0 + fw * 0.33, y0 + fh * 0.03, x0 + fw * 0.67, y0 + fh * 0.23), fill=(0, 0, 0, 0))      # scoop neck
for sx in (0.22, 0.70):                                                                        # straps
    fabric(tank, sub(F, sx, 0.0, sx + 0.08, 0.16), WHITE, 4, vertical_ribs=6)
# soft shading under the bust and at the hem
for i in range(18):
    a = int(40 * (1 - i / 18))
    td.line((x0 + fw * 0.2, y0 + fh * (0.585 + i * 0.0014), x0 + fw * 0.8, y0 + fh * (0.585 + i * 0.0014)), fill=(200, 200, 196, 255), width=2)
td.arc((x0 + fw * 0.22, y0 + fh * 0.22, x0 + fw * 0.5, y0 + fh * 0.48), 20, 160, fill=(205, 205, 200, 255), width=6)
td.arc((x0 + fw * 0.5, y0 + fh * 0.22, x0 + fw * 0.78, y0 + fh * 0.48), 20, 160, fill=(205, 205, 200, 255), width=6)
shirt.alpha_composite(tank)
# back of the tank (white, plain) and the straps on the shoulder tops
fabric(shirt, sub(B_, 0.18, 0.12, 0.82, 0.61), WHITE, 5, vertical_ribs=7)
for sx in (0.22, 0.70):
    fabric(shirt, sub(B_, sx, 0.0, sx + 0.08, 0.14), WHITE, 4)
    fabric(shirt, sub(U, sx, 0.0, sx + 0.08, 1.0), WHITE, 4)
# --- star necklace (silver chain V + star pendant)
nk = Image.new("RGBA", (W, H), (0, 0, 0, 0))
nd = ImageDraw.Draw(nk)
pts = [(x0 + fw * (0.36 + 0.14 * t), y0 + fh * (0.02 + 0.2 * math.sin(math.pi * t / 2))) for t in [i / 20 for i in range(21)]]
pts += [(x0 + fw * (0.5 + 0.14 * t), y0 + fh * (0.22 - 0.2 * (1 - math.cos(math.pi * t / 2)))) for t in [i / 20 for i in range(1, 21)]]
for i in range(len(pts) - 1):
    if i % 2 == 0:
        nd.line((pts[i], pts[i + 1]), fill=SILVER + (255,), width=5)
cx, cy = x0 + fw * 0.5, y0 + fh * 0.265
nd.line((cx, y0 + fh * 0.215, cx, cy - fw * 0.03), fill=SILVER + (255,), width=4)
nd.polygon(star(cx, cy, fw * 0.045), fill=(225, 228, 235, 255), outline=(120, 124, 132, 255))
nd.polygon(star(cx, cy, fw * 0.018), fill=(250, 250, 252, 255))
shirt.alpha_composite(nk.filter(ImageFilter.GaussianBlur(0.6)))

# --- cropped track jacket: open front panels, sides, back (off the shoulders: starts at 24 %), ribbed hem
def jacket_panel(b, ribbed_hem=True):
    fabric(shirt, b, BLACK, 6)
    if ribbed_hem:
        x0_, y0_, x1_, y1_ = b
        fabric(shirt, (x0_, y1_ - (y1_ - y0_) * 0.11, x1_, y1_), BLACK2, 5, vertical_ribs=6)


jacket_panel(sub(F, 0.0, 0.24, 0.21, 0.80))
jacket_panel(sub(F, 0.79, 0.24, 1.0, 0.80))
jacket_panel(sub(R, 0.0, 0.24, 1.0, 0.80))
jacket_panel(sub(L, 0.0, 0.24, 1.0, 0.80))
jacket_panel(sub(B_, 0.0, 0.22, 1.0, 0.80))
# bunched collar / hood folds at the shoulders (off-shoulder neckline)
for b in (sub(F, 0.0, 0.2, 0.26, 0.31), sub(F, 0.74, 0.2, 1.0, 0.31)):
    fabric(shirt, b, BLACK2, 6)
    bx0, by0, bx1, by1 = b
    d.line((bx0, by1, bx1, by1), fill=(8, 8, 10, 255), width=5)
for b in (sub(R, 0.0, 0.2, 1.0, 0.3), sub(L, 0.0, 0.2, 1.0, 0.3), sub(B_, 0.0, 0.18, 1.0, 0.27)):
    fabric(shirt, b, BLACK2, 6)
# silver zip teeth along the inner edges + pulls
for zx in (0.21, 0.79):
    X = x0 + fw * zx
    for y in range(int(y0 + fh * 0.31), int(y0 + fh * 0.78), 7):
        d.rectangle((X - 5, y, X + 5, y + 3), fill=SILVER + (255,))
    d.rectangle((X - 4, y0 + fh * 0.77, X + 4, y0 + fh * 0.84), fill=(210, 212, 218, 255))
# the jacket's own white stripe trim at the shoulder folds (seen in the reference at the top of the sleeves)
for b in (F, B_, R, L):
    edge_dark(shirt, b, 22, 10)

# --- sleeves (both arms): black, two white stripes on the outer face near the front edge, ribbed cuff, hands bare
def sleeve(limb, outer, front_side):
    for face, pos in limb.items():
        if face == "D":
            continue
        if face == "U":
            b = limb_box(pos, 64, 64)
            fabric(shirt, b, BLACK, 6)
            # stripes run over the shoulder top too
            bx0, by0, bx1, by1 = b
            for k, off in enumerate((0.10, 0.27)):
                xx = bx0 + (bx1 - bx0) * (off if front_side == "right" else 1 - off - 0.10)
                fabric(shirt, (xx, by0, xx + (bx1 - bx0) * 0.10, by1), WHITE, 4)
            edge_dark(shirt, b, 18, 8)
            continue
        b = limb_box(pos)
        bx0, by0, bx1, by1 = b
        fabric(shirt, (bx0, by0, bx1, by0 + (by1 - by0) * 0.70), BLACK, 6)
        fabric(shirt, (bx0, by0 + (by1 - by0) * 0.70, bx1, by0 + (by1 - by0) * 0.80), BLACK2, 5, ribs=6)   # cuff
        # loose fabric folds
        for i in range(3):
            yy = by0 + (by1 - by0) * (0.25 + 0.15 * i + rnd.uniform(-0.03, 0.03))
            d.line((bx0 + 6, yy, bx1 - 6, yy + rnd.uniform(-10, 10)), fill=(12, 12, 14, 255), width=4)
        if face == outer:
            for off in (0.12, 0.34):
                xx = bx0 + (bx1 - bx0) * (off if front_side == "right" else 1 - off - 0.15)
                fabric(shirt, (xx, by0, xx + (bx1 - bx0) * 0.15, by0 + (by1 - by0) * 0.70), WHITE, 4)
                fabric(shirt, (xx, by0 + (by1 - by0) * 0.70, xx + (bx1 - bx0) * 0.15, by0 + (by1 - by0) * 0.80), (220, 220, 216), 4, ribs=6)
        edge_dark(shirt, (bx0, by0, bx1, by0 + (by1 - by0) * 0.80), 20, 8)


# right arm: outer = R, which adjoins F on its right edge -> stripes near the right edge;
# left arm: outer = L, which adjoins F on its left edge -> stripes near the left edge
sleeve(RLIMB, "R", "left")
sleeve(LLIMB, "L", "right")
shirt.save(f"{OUT}/teacher_shirt_v2.png")

# ============================================================ PANTS
pants = Image.new("RGBA", (W, H), (0, 0, 0, 0))
pd = ImageDraw.Draw(pants)
for face in ("F", "B", "R", "L"):
    b = box(TORSO[face])
    fabric(pants, sub(b, 0, 0.885, 1, 1.0), BLACK, 6)              # pants top
    fabric(pants, sub(b, 0, 0.80, 1, 0.885), (16, 16, 18), 4)       # belt
    bx0, by0, bx1, by1 = sub(b, 0, 0.80, 1, 0.885)
    for i in range(int((bx1 - bx0) / 34)):                          # double row of grommets
        gx = bx0 + 17 + i * 34
        for gy in (by0 + (by1 - by0) * 0.32, by0 + (by1 - by0) * 0.68):
            pd.ellipse((gx - 6, gy - 6, gx + 6, gy + 6), fill=SILVER + (255,), outline=(90, 92, 98, 255), width=2)
fabric(pants, box(TORSO["D"]), BLACK, 6)
# belt buckle (front centre) + belt loop end
F = box(TORSO["F"]); x0, y0, x1, y1 = F; fw, fh = x1 - x0, y1 - y0
bx0, by0 = x0 + fw * 0.42, y0 + fh * 0.785
pd.rectangle((bx0, by0, bx0 + fw * 0.16, by0 + fh * 0.115), fill=(0, 0, 0, 0), outline=(215, 218, 224, 255), width=9)
pd.rectangle((bx0 + fw * 0.07, by0 + 8, bx0 + fw * 0.09, by0 + fh * 0.115 - 8), fill=(200, 202, 208, 255))
# chain from the belt (character's left = image right) down over the hip, continued on the left leg
chain = Image.new("RGBA", (W, H), (0, 0, 0, 0))
cd = ImageDraw.Draw(chain)


def chain_line(p0, p1, sag, links=18):
    pts = []
    for i in range(links + 1):
        t = i / links
        x = p0[0] + (p1[0] - p0[0]) * t
        y = p0[1] + (p1[1] - p0[1]) * t + sag * math.sin(math.pi * t)
        pts.append((x, y))
    for i in range(links):
        (ax, ay), (bx, by) = pts[i], pts[i + 1]
        mx, my = (ax + bx) / 2, (ay + by) / 2
        r = math.hypot(bx - ax, by - ay) * 0.62
        if i % 2:
            cd.ellipse((mx - r, my - r * 0.55, mx + r, my + r * 0.55), outline=(210, 212, 218, 255), width=5)
        else:
            cd.ellipse((mx - r * 0.55, my - r, mx + r * 0.55, my + r), outline=(180, 182, 190, 255), width=5)


chain_line((x0 + fw * 0.64, y0 + fh * 0.86), (x0 + fw * 0.80, y1), 18, 6)
LF = limb_box(LLIMB["F"])
lx0, ly0, lx1, ly1 = LF
chain_line((lx0 + (lx1 - lx0) * 0.10, ly0), (lx1 - (lx1 - lx0) * 0.04, ly0 + (ly1 - ly0) * 0.04), (ly1 - ly0) * 0.24, 22)
pants.alpha_composite(chain.filter(ImageFilter.GaussianBlur(0.5)))


def leg(limb, outer, front_side):
    for face, pos in limb.items():
        if face in ("U", "D"):
            fabric(pants, limb_box(pos, 64, 64), BLACK, 6)
            continue
        b = limb_box(pos)
        bx0, by0, bx1, by1 = b
        fabric(pants, b, BLACK, 7)
        # wide-leg folds
        for i in range(4):
            xx = bx0 + (bx1 - bx0) * rnd.uniform(0.15, 0.85)
            pd.line((xx, by0 + (by1 - by0) * rnd.uniform(0.05, 0.4), xx + rnd.uniform(-12, 12), by1 - 10), fill=(12, 12, 14, 255), width=4)
        pd.line((bx0 + 6, by1 - (by1 - by0) * 0.06, bx1 - 6, by1 - (by1 - by0) * 0.05), fill=(10, 10, 12, 255), width=6)   # hem bunch
        # cargo pocket: on the outer face and the outer half of the front
        if face == outer or face == "F":
            if face == outer:
                px0, px1 = 0.14, 0.86
            else:
                px0, px1 = (0.52, 0.96) if front_side == "right" else (0.04, 0.48)
            p = (bx0 + (bx1 - bx0) * px0, by0 + (by1 - by0) * 0.36, bx0 + (bx1 - bx0) * px1, by0 + (by1 - by0) * 0.66)
            fabric(pants, p, (30, 30, 34), 6)
            pd.rectangle(p, outline=(8, 8, 10, 255), width=4)
            fl = (p[0] - 4, p[1] - 4, p[2] + 4, p[1] + (p[3] - p[1]) * 0.3)
            fabric(pants, fl, (38, 38, 42), 5)
            pd.rectangle(fl, outline=(6, 6, 8, 255), width=4)
            # strap + silver buckle hanging from the flap
            sx = (p[0] + p[2]) / 2
            pd.rectangle((sx - 10, fl[3] - 6, sx + 10, p[3] - 24), fill=(14, 14, 16, 255))
            pd.rectangle((sx - 18, fl[3] + 26, sx + 18, fl[3] + 66), outline=(210, 212, 218, 255), width=6)
        edge_dark(pants, b, 22, 10)


leg(RLIMB, "R", "left")
leg(LLIMB, "L", "right")
pants.alpha_composite(chain.filter(ImageFilter.GaussianBlur(0.5)))     # chain stays on top of the left leg
pants.save(f"{OUT}/teacher_pants_v2.png")

# ============================================================ BLUSH (face UV, 2000x2000; image left = her right)
bl = Image.new("RGBA", (2000, 2000), (0, 0, 0, 0))
b2 = Image.new("RGBA", (2000, 2000), (0, 0, 0, 0))
bd = ImageDraw.Draw(bl)
for cx in (590, 1410):
    bd.ellipse((cx - 150, 900 - 70, cx + 150, 900 + 70), fill=(242, 120, 130, 150))
bl = bl.filter(ImageFilter.GaussianBlur(40))
sd = ImageDraw.Draw(b2)
for cx in (590, 1410):                                     # little anime blush strokes
    for k in range(3):
        x = cx - 60 + k * 50
        sd.line((x, 935, x + 24, 875), fill=(222, 92, 104, 230), width=10)
bl.alpha_composite(b2.filter(ImageFilter.GaussianBlur(1.5)))
bl.save(f"{OUT}/teacher_blush.png")

prev = Image.new("RGBA", (W * 2, H), (120, 98, 86, 255))
prev.alpha_composite(pants, (0, 0)); prev.alpha_composite(shirt, (0, 0))
prev.alpha_composite(pants, (W, 0))
prev.convert("RGB").resize((W // 2, H // 4)).save("/tmp/teacher_tex_preview.png")
print("ok")
