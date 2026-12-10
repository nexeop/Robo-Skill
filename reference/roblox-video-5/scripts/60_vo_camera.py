# BUILD_TAG = v5-60-m
"""Video 5 ("I jumped inside a volcano"): voiceover-driven Dolly_Rig camera (Video 2 hand-animated style; voiceover-camera-animation skill),
from 08_short/camera_plan.md. Same frame-to-fit engine as Video 3's 60_vo_camera.py (close-ups at 0.60 height,
head fill <= 0.28, candidate search for clear line of sight / no clipping / no foreground blocking, arc keys on
big orbits, FREE handles at cuts). Base direction per shot = the blocking camera (scene["shot_blocking"]) unless
BASE_AZ gives an absolute azimuth (kitchen, ending). Log: renders/_cam60_log.json. Globals: SHOTS_ONLY, NO_SAVE."""
import json
import math
import os
import time

import bpy
from mathutils import Matrix, Vector

SHORT = r"D:\Nexe\Roblox Video 5\08_short"
LOG = os.path.join(SHORT, "renders", "_cam60_log.json")
SHOTS_ONLY = globals().get("SHOTS_ONLY")
DRY_CANDS = globals().get("DRY_CANDS") or {}
NO_SAVE = globals().get("NO_SAVE")
state = {"t0": time.strftime("%H:%M:%S"), "steps": []}


def log(k, v=None):
    state["steps"].append([time.strftime("%H:%M:%S"), k, v])
    json.dump(state, open(LOG, "w"), indent=1, default=str)


sc = bpy.context.scene
rig = bpy.data.objects["Dolly_Rig"]
cam = bpy.data.objects["Dolly_Camera"]
ad = rig.animation_data
OFF_C, OFF_A = Vector((0, 0, 1.7)), Vector((0, 10, 1.7))
Z = Vector((0, 0, 1))
CAST = ["Narrator", "Max", "Mom"]
ROLL = 0.014


def K(f, focus, fill=0.7, az=0.0, el=10.0, lens=26.0):
    """f = a frame, a timing spec ('w9:octopus', 'L4+0.5'), 'S' (shot start) or 'E' (shot end)."""
    return dict(f=f, focus=focus if isinstance(focus, list) else [focus], fill=fill, az=az, el=el, lens=lens)


def X(f, cam_, aim, lens):
    return dict(f=f, cam=cam_, aim=aim, lens=lens)


exec(open(os.path.join(SHORT, "scripts", "v4_timing.py"), encoding="utf-8").read())
hN, hX, hM = ("head:" + n for n in ("Narrator", "Max", "Mom"))
bN, bX, bM = ("body:" + n for n in ("Narrator", "Max", "Mom"))
VX = -1000.0
OCTO, FACE, PEARLROCK, CRATER = "obj:V5_LavaOctopus", "obj:V5_LavaKingFace", "obj:V5_PearlRock", "obj:VolcanoTop_CraterLava"
BASE_AZ = {}

# camera plan (camera_plan.md): move type per shot, keyed on the words that name what it shows
PLAN = {
 # pull-back reveal: low hero CU on the rim -> the crater as he jumps
 "SH01": [K("S", hN, 0.26, 0, -3, 30), K("w1:jumped", bN, 0.5, 20, 5, 26), K("w1:mouth", [bN, CRATER], 0.55, 40, 30, 18),
          K("E", [bN, CRATER], 0.55, 45, 32, 18)],
 # vertical follow down the shaft: aerial on "deep", splash on the lava
 "SH02": [X("S", (VX + 3.0, -9.0, 33.0), (VX, -4.5, 30.0), 24), X("w2:deep", (VX + 2.0, -6.0, 36.0), (VX, -1.0, 22.0), 20),
          X("w2:splash", (VX + 1.5, -4.5, 26.0), (VX, -0.6, 16.5), 22), X("E", (VX + 1.3, -4.2, 25.0), (VX, -0.6, 16.0), 22)],
 # push-in on "warm", then pull out and orbit as he swims
 "SH03": [K("S", hN, 0.28, 0, 0, 32), K("w3:warm", hN, 0.24, 15, -3, 34), K("w3:swimming", bN, 0.6, 30, 5, 28),
          K("E", bN, 0.6, 40, 5, 28)],
 # wide for the fish school, push in to his face on "screaming"
 "SH04": [K("S", bN, 0.4, 0, 5, 28), K("w4:fish", bN, 0.18, 0, 8, 18), K("w4:screaming", hN, 0.3, 20, 0, 30),
          K("E", hN, 0.28, 25, 0, 30)],
 # dive with him to the bottom, land on Max waving
 "SH05": [X("S", (101.8, -6.6, 6.4), (100.0, -3.4, 5.4), 28), X("w5:bottom", (101.4, -3.9, 3.4), (100.0, -2.2, 1.2), 26),
          X("w5:Max", (101.9, -2.0, 1.4), (100.0, -0.7, 0.8), 28), X("w5:waving", (101.6, -1.1, 1.3), (100.0, -0.1, 0.9), 30),
          X("E", (101.55, -1.05, 1.3), (100.0, -0.1, 0.9), 30)],
 # dialogue: slow push to Max's MCU
 "SH06": [X("S", (100.9, -2.6, 1.3), (99.9, -0.4, 0.85), 30), X("w6:volcano", (100.75, -2.2, 1.25), (99.95, -0.2, 0.9), 31),
          X("w6:fire", (100.5, -1.7, 1.15), (100.0, 0.0, 0.95), 34), X("E", (100.45, -1.6, 1.15), (100.0, 0.0, 0.95), 35)],
 # pull-back reveal of the stone face on "pointed"; back to Max for his line
 # SH07: the grab on the mound edge, the pull, the cork pop and Max landing on his head (explicit, from the solved spots)
 "SH07": [X("S", (102.2, -1.9, 1.7), (100.0, -0.3, 1.0), 28), X("w7:pulled", (102.0, -1.7, 1.6), (100.0, -0.3, 1.05), 30),
          X("w7:popped", (103.2, -2.8, 2.2), (100.0, -0.3, 1.6), 24), X("w7:cork", (103.4, -3.0, 2.6), (100.0, -0.3, 2.2), 24),
          X("w7:landed", (102.4, -2.6, 2.0), (100.0, -0.6, 1.75), 28), X("E", (102.2, -2.5, 2.0), (100.0, -0.6, 1.75), 30)],
 "SH08": [K("S", [hX, hN], 0.5, 0, 2, 30), K("w8:pointed", [bX, FACE], 0.8, 0, -5, 22), K("w8:said", hX, 0.3, 10, 0, 32),
          K("E", hX, 0.28, 14, 0, 32)],
 # truck with the race, extreme-wide punch on the octopus (scale reveal, once per video)
 "SH09": [K("S", [bN, bX], 0.6, 0, 8, 26), K("w9:raced", [bN, bX], 0.7, 10, 8, 26), K("w9:octopus", OCTO, 0.75, 0, -8, 14),
          K("w9:crossed", OCTO, 0.7, 10, -6, 16), K("E", OCTO, 0.7, 12, -6, 16)],
 # orbit round the toss / catch / slide, end on Max's "Four minutes"
 "SH10": [X("S", (203.2, 0.0, 2.2), (200.3, 4.2, 2.2), 22), X("w10:tossed", (202.9, 0.3, 2.3), (200.2, 4.6, 2.5), 24),
          X("w10:caught", (201.9, 1.2, 2.9), (200.0, 5.0, 2.7), 30), X("w10:slid", (203.6, 1.0, 2.6), (202.4, 5.6, 2.4), 24),
          X("w10:yelled", (202.2, -0.4, 1.4), (200.7, 2.4, 1.15), 32), X("E", (202.15, -0.45, 1.4), (200.7, 2.4, 1.15), 32)],

 # crane up to show the rock floor, orbit to the rising lava behind
 "SH11": [K("S", [bN, bX], 0.7, 0, 8, 26), K("w11:rocks", [bN, bX], 0.6, 20, 20, 22), K("w11:behind", [bN, bX], 0.75, -30, 10, 24),
          K("E", [bN, bX], 0.75, -35, 10, 24)],
 # truck alongside the hops, close on the slip, the yank onto the ledge
 "SH12": [K("S", [bN, bX], 0.7, 0, 10, 24), K("w12:jumped", [bN, bX], 0.75, 0, 12, 22), K("w12:melted", [bN, bX], 0.75, 5, 12, 22),
          K("w12:slipped", bN, 0.55, 10, 6, 26), K("w12:grabbed", [bN, bX], 0.65, 15, 6, 26), K("w12:ledge", [bN, bX], 0.7, 20, 8, 26),
          K("E", [bN, bX], 0.7, 22, 8, 26)],
 # pull back for the wall of bats, push to faces, Max's line
 "SH13": [X("S", (303.4, 16.2, 2.4), (300.2, 14.6, 2.0), 24), X("w13:bats", (303.8, 17.5, 2.8), (300.3, 16.5, 2.2), 20),
          X("w13:faces", (303.6, 15.2, 2.25), (300.2, 13.7, 2.0), 36), X("w13:shouted", (303.4, 14.9, 2.25), (300.7, 13.6, 2.05), 44),
          X("E", (303.35, 14.85, 2.25), (300.7, 13.6, 2.05), 44)],
 # push-in low on the scream, then look up as the bats hit the ceiling
 "SH14": [X("S", (303.4, 14.9, 2.25), (300.7, 13.6, 2.05), 44), X("w14:ears", (303.8, 15.8, 2.3), (300.2, 13.6, 1.95), 36),
          X("w14:screamed", (303.2, 14.6, 2.05), (300.7, 13.5, 2.1), 45), X("w14:ceiling", (302.5, 15.5, 1.6), (300.1, 15.5, 7.0), 18),
          X("E", (302.4, 15.6, 1.6), (300.1, 15.5, 7.5), 18)],
 # reveal the pearl on its rock, orbit out to the cracking walls
 "SH15": [X("S", (402.8, 3.6, 1.7), (400.0, -3.0, 1.2), 26), X("w15:pearl", (402.5, 0.5, 2.2), (400.0, 4.0, 2.8), 26),
          X("w15:glowing", (401.8, 2.2, 2.9), (400.0, 4.0, 3.1), 30), X("w15:walls", (404.5, -4.0, 3.5), (400.0, 2.0, 3.0), 20),
          X("E", (404.6, -4.2, 3.5), (400.0, 2.0, 3.0), 20)],
 # the grab, the shake, tilt up to the crack
 "SH16": [X("S", (402.9, -0.6, 1.9), (400.1, 2.2, 1.7), 24), X("w16:grabbed", (401.6, 1.4, 2.6), (399.95, 3.0, 2.9), 30),
          X("w16:shook", (403.5, -2.5, 2.2), (400.2, 1.8, 1.4), 24), X("w16:crack", (402.5, -3.5, 1.4), (400.0, 0.0, 9.0), 18),
          X("E", (402.4, -3.6, 1.4), (400.0, 0.0, 10.0), 18)],
 # Max's line, then vertical follow as they swim up
 "SH17": [X("S", (402.3, -1.6, 1.7), (400.9, 1.0, 1.75), 32), X("w17:pointed", (403.2, -2.6, 1.8), (400.8, 0.8, 2.6), 26),
          X("w17:swam", (403.5, -3.5, 2.5), (400.3, 0.6, 3.5), 22), X("E", (403.5, -3.8, 4.5), (400.3, 0.4, 7.0), 22)],
 # from below, looking up at them and the widening crack
 "SH18": [X("S", (401.0, -4.5, 7.5), (400.1, 0.1, 11.5), 22), X("w18:roared", (402.5, -4.0, 9.0), (400.2, 0.0, 13.5), 20),
          X("w18:chunks", (403.5, -2.5, 10.5), (400.2, 0.0, 13.5), 22), X("E", (403.7, -2.0, 11.0), (400.2, 0.0, 14.0), 22)],
 # the countdown, the push, the plugged pearl, quiet
 "SH19": [X("S", (402.6, -2.8, 14.4), (400.3, -0.2, 14.9), 28), X("w19:ten", (402.4, -1.8, 14.6), (400.9, -0.6, 14.9), 32),
          X("w19:pushed", (401.6, -2.6, 14.2), (399.9, 0.15, 15.2), 30), X("w19:stuck", (401.2, -2.2, 14.0), (400.0, 0.1, 15.5), 30),
          X("w19:quiet", (403.4, -3.6, 13.8), (400.3, -0.2, 14.6), 24), X("E", (403.5, -3.7, 13.8), (400.3, -0.2, 14.6), 24)],
 # aerial: the burp, the two rockets out of the top (explicit: the volcano is 84 m wide)
 "SH20": [X("S", (VX + 38, -55, 26), (VX, 0, 25), 24), X("w20:burp", (VX + 34, -50, 30), (VX, 0, 32), 24),
          X("w20:shot", (VX + 28, -42, 40), (VX, -1, 45), 26), X("E", (VX + 18, -30, 55), (VX - 1, -5, 66), 26)],
 # truck with the flight over the town, past the mall, down onto the trampoline
 "SH21": [X(3132, (1505.60, -127.50, 35.74), (1500.90, -135.50, 34.04), 26),
          X(3142, (1506.87, -119.79, 29.74), (1502.17, -127.79, 28.04), 26),
          X(3152, (1507.44, -100.76, 27.39), (1502.74, -108.76, 25.69), 26),
          X(3162, (1507.59, -76.59, 26.42), (1502.89, -84.59, 24.72), 26),
          X(3172, (1507.55, -53.31, 24.62), (1502.85, -61.31, 22.92), 26),
          X(3182, (1507.19, -34.02, 21.25), (1502.49, -42.02, 19.55), 26),
          X(3192, (1506.62, -18.83, 16.96), (1501.92, -26.83, 15.26), 26),
          X(3202, (1506.02, -7.73, 12.49), (1501.32, -15.73, 10.79), 26),
          X(3212, (1505.54, -0.73, 8.57), (1500.84, -8.73, 6.87), 26),
          X(3222, (1505.26, 3.01, 5.81), (1500.56, -4.99, 4.11), 26),
          X(3232, (1505.12, 4.98, 4.17), (1500.42, -3.02, 2.47), 26),
          X(3238, (1505.07, 5.55, 3.60), (1500.37, -2.45, 1.90), 26),
          X("w21:trampoline", (1504.5, 5.0, 3.0), (1500.0, -2.5, 1.6), 24),
          X("E", (1503.5, 3.5, 2.0), (1500.0, -2.0, 1.4), 26)],
 # boys -> Mom in the doorway -> her line
 "SH22": [X("S", (1500.2, 1.6, 2.0), (1500.0, -2.1, 1.5), 28), K("w22:opened", bM, 0.55, 0, 4, 28), K("w22:said", hM, 0.3, 5, 0, 32),
          K("E", hM, 0.29, 7, 0, 32)],
 "SH23": [X("S", (1499.6, -0.75, 1.95), (1499.5, -2.0, 1.72), 32), X("E", (1499.6, -0.85, 1.93), (1499.5, -2.0, 1.72), 34)],
 # ending orbit
 "SH24": [K("S", [bN, bX], 0.7, -30, 6, 26), K("w24:town", [bN, bX], 0.7, 0, 4, 26), K("w24:tomorrow", [bN, bX], 0.75, 30, 6, 26),
          K("w24:chips", [hN, hX], 0.55, 45, 2, 30), K("E", [hN, hX], 0.55, 50, 2, 30)],
}

# candidate adjustments per key: (d-azimuth, d-elevation, fill scale)
CANDS = [(0, 0, 1), (15, 0, 1), (-15, 0, 1), (30, 0, 1), (-30, 0, 1), (0, 0, 0.85), (45, 0, 1), (-45, 0, 1),
         (15, 0, 0.85), (-15, 0, 0.85), (60, 0, 1), (-60, 0, 1), (0, -6, 1), (0, 8, 1), (30, 8, 1), (-30, 8, 1),
         (90, 0, 1), (-90, 0, 1), (0, 0, 0.7), (45, 8, 0.85), (-45, 8, 0.85), (120, 0, 1), (-120, 0, 1),
         (0, 15, 1), (180, 0, 1), (0, 25, 1)]

# ----------------------------------------------------------------------------------------------- setup
log("start")
if not os.path.exists(os.path.join(SHORT, "short_backup_before_cam60.blend")):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SHORT, "short_backup_before_cam60.blend"), copy=True)
src = ad.action
bk = bpy.data.actions.get(globals().get("BASE_ACTION") or (src.name + "_PRE60"))
if bk is None:
    bk = src.copy(); bk.name = src.name + "_PRE60"; bk.use_fake_user = True


def bag_of(action):
    for l in action.layers:
        for s in l.strips:
            for cb in s.channelbags:
                if cb.slot.identifier == ad.action_slot.identifier:
                    return cb


CH = [('pose.bones["Camera"].location', i) for i in range(3)] + [('pose.bones["Aim"].location', i) for i in range(3)] + \
     [('pose.bones["Camera"]["lens"]', 0), ('pose.bones["Camera_Offset"].rotation_euler', 1)]


def curves(cb):
    return [cb.fcurves.find(p, index=i) or cb.fcurves.new(p, index=i) for p, i in CH]


CUR, BASE = curves(bag_of(src)), curves(bag_of(bk))


def pose_from(fcs, f):
    c = Vector([fcs[i].evaluate(f) for i in range(3)]) + OFF_C
    a = Vector([fcs[3 + i].evaluate(f) for i in range(3)]) + OFF_A
    return c, a, fcs[6].evaluate(f)


cd = cam.data
if cd.clip_start > 0.01:
    cd.clip_start = 0.01
rx, ry = sc.render.resolution_x * sc.render.pixel_aspect_x, sc.render.resolution_y * sc.render.pixel_aspect_y
fit_ = cd.sensor_fit if cd.sensor_fit != "AUTO" else ("HORIZONTAL" if rx >= ry else "VERTICAL")
if fit_ == "HORIZONTAL":
    SW = cd.sensor_width; SHH = SW * ry / rx
else:
    SHH = cd.sensor_height if cd.sensor_fit == "VERTICAL" else cd.sensor_width; SW = SHH * rx / ry


def basis(c, a):
    fw = (a - c).normalized()
    r = fw.cross(Z)
    r = Vector((1, 0, 0)) if r.length < 1e-6 else r.normalized()
    return fw, r, r.cross(fw)


def proj(c, a, lens, p):
    fw, r, u = basis(c, a)
    v = p - c; z = v.dot(fw)
    if z < 0.05:
        return None
    return 0.5 + (v.dot(r) / z) * lens / SW, 0.5 + (v.dot(u) / z) * lens / SHH


markers = sorted(sc.timeline_markers, key=lambda m: m.frame)
SHOTS = {m.name: (m.frame, markers[i + 1].frame - 1 if i + 1 < len(markers) else sc.frame_end) for i, m in enumerate(markers)}
todo = [s for s in sorted(PLAN) if not SHOTS_ONLY or s in SHOTS_ONLY]


def _snap(f, f0, f1):
    """Word keys on tidy frames: nearest multiple of 5 within +/-3, inside the shot."""
    best = min(range(f - 3, f + 4), key=lambda x: (x % 5 != 0, abs(x - f)))
    return max(f0 + 1, min(f1 - 1, best))


for _sid, _keys in PLAN.items():
    _f0, _f1 = SHOTS[_sid]
    for _k in _keys:
        if _k["f"] == "S":
            _k["f"] = _f0
        elif _k["f"] == "E":
            _k["f"] = _f1
        elif isinstance(_k["f"], str):
            _k["f"] = _snap(F(T(_k["f"])), _f0, _f1)
    _keys.sort(key=lambda k: k["f"])
    for _a, _b in zip(_keys, _keys[1:]):      # two keys on one frame: nudge the later one
        if _b["f"] <= _a["f"]:
            _b["f"] = min(_f1, _a["f"] + 2)

# ----------------------------------------------------------------------------------------------- targets
DRAWABLE = ("MESH", "CURVE", "FONT", "SURFACE")


def tgt_objs(spec):
    kind, name = spec.split(":", 1)
    if kind == "head":
        root = bpy.data.objects[name + "_Head"]
        objs = [root] + list(root.children_recursive)
    elif kind == "body":
        r = bpy.data.objects["RIG_" + name]
        objs = [o for o in r.children_recursive if max(o.dimensions) < 3.0]
    else:
        root = bpy.data.objects.get(name)
        objs = ([root] + list(root.children_recursive)) if root else []
    return [o for o in objs if o.type in DRAWABLE]


def owners(spec):
    kind, name = spec.split(":", 1)
    if kind in ("head", "body"):
        r = bpy.data.objects["RIG_" + name]
        return {r.name} | {o.name for o in r.children_recursive}
    return {o.name for o in tgt_objs(spec)}


def visible(o):
    if o.hide_render or not o.visible_get():
        return False
    s = o.matrix_world.to_scale()
    return min(abs(s.x), abs(s.y), abs(s.z)) > 1e-3


def bbox_now(spec):
    pts = []
    for o in tgt_objs(spec):
        if visible(o):
            pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    if not pts:
        return None
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


need = {}
for sid in todo:
    f0, f1 = SHOTS[sid]
    specs = {t for k in PLAN[sid] if "focus" in k for t in k["focus"]}
    for f in set(range(f0, f1 + 1, 2)) | {f1} | {k["f"] for k in PLAN[sid]}:
        need.setdefault(f, set()).update(specs)
BOX = {}
t = time.time()
for f in sorted(need):
    sc.frame_set(f)
    for spec in need[f]:
        BOX[(spec, f)] = bbox_now(spec)
log("sampled", {"frames": len(need), "sec": round(time.time() - t, 1)})
OWN = {}


def own(spec):
    if spec not in OWN:
        OWN[spec] = owners(spec)
    return OWN[spec]


def union(specs, f):
    lo = hi = None
    for s in specs:
        b = BOX.get((s, f))
        if b is None:
            continue
        lo = b[0].copy() if lo is None else Vector((min(lo.x, b[0].x), min(lo.y, b[0].y), min(lo.z, b[0].z)))
        hi = b[1].copy() if hi is None else Vector((max(hi.x, b[1].x), max(hi.y, b[1].y), max(hi.z, b[1].z)))
    return None if lo is None else (lo, hi)


def corners(b):
    lo, hi = b
    return [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]


# ----------------------------------------------------------------------------------------------- ray tests
dg = bpy.context.evaluated_depsgraph_get()
EXC = {}


def globally_excluded(o):
    n = o.name
    if n.startswith(("PFX_", "FX_", "WGT")) or "cutter" in n.lower():
        return True
    # Video 5: fog volumes, embers, glow halos and the moving story creatures/debris are not walls
    if any(w in n for w in ("Fog", "Embers", "Halo", "LavaFish", "FlameBat", "FallingRock", "LavaPour", "_Light")):
        return True
    if "hair" in n.lower() and not n.startswith(tuple(c + "_" for c in CAST)):
        return True                     # the hair mountain / clippings (dressing that is meant to overlap)
    return False


def hit_ok(ob, skip):
    if ob.name in skip:
        return True
    if ob.name not in EXC:
        EXC[ob.name] = globally_excluded(ob)
    return EXC[ob.name]


def blocked(p, q, skip):
    d = q - p; dist = d.length
    if dist < 1e-4:
        return False
    d.normalize(); o = p.copy(); travelled = 0.0
    for _ in range(12):
        hit, loc, nrm, idx, ob, mtx = sc.ray_cast(dg, o, d, distance=dist - travelled)
        if not hit:
            return False
        if not hit_ok(ob, skip):
            return True
        step = (loc - o).length + 0.003
        travelled += step; o = o + d * step
        if travelled >= dist:
            return False
    return False


DIRS = [Vector(v).normalized() for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1),
                                         (1, 1, 1), (1, -1, 1), (-1, 1, 1), (-1, -1, 1), (1, 1, -1), (1, -1, -1),
                                         (-1, 1, -1), (-1, -1, -1))]
NOSKIP = frozenset()


def near(c):
    return any(blocked(c, c + d * 0.3, NOSKIP) for d in DIRS)


def los(c, b, skip):
    lo, hi = b
    ctr = (lo + hi) / 2
    top = Vector((ctr.x, ctr.y, lo.z + (hi.z - lo.z) * 0.85))
    return not (blocked(ctr, c, skip) and blocked(top, c, skip))


GRID = [(-0.8 + 0.4 * i, -0.8 + 0.4 * j) for i in range(5) for j in range(5)]


def foreground(c, a, lens, skip):
    """big things between the camera and the subject (walls, signs, desks, other people) covering the frame."""
    fw, r, u = basis(c, a)
    dist = (a - c).length * 0.85
    tx, ty = (SW / 2) / lens, (SHH / 2) / lens
    n = 0
    for sx, sy in GRID:
        d = (fw + r * (sx * tx) + u * (sy * ty)).normalized()
        o = c.copy(); left = dist
        for _ in range(8):
            hit, loc, nrm, idx, ob, mtx = sc.ray_cast(dg, o, d, distance=left)
            if not hit:
                break
            if hit_ok(ob, skip) or nrm.z > 0.7:         # excluded, or floor / ground / table tops seen from above
                step = (loc - o).length + 0.003; o = o + d * step; left -= step
                if left <= 0:
                    break
                continue
            n += 1
            break
    return n


def each_visible(c, specs, f):
    """every focus item must be seen on its own (another focus character in front of it counts as blocking)."""
    for s_ in specs:
        b = BOX.get((s_, f))
        if b is not None and not los(c, b, own(s_)):
            return False
    return True


def above_ground(c):
    hit, *_ = sc.ray_cast(dg, c, Vector((0, 0, -1)), distance=60)
    return hit


# ----------------------------------------------------------------------------------------------- placing keys
_BLK = json.loads(sc["shot_blocking"])


def base_az(sid):
    if sid in BASE_AZ:
        return BASE_AZ[sid]
    c, a, _ = _BLK[str(int(sid[2:]))]
    return math.degrees(math.atan2(c[1] - a[1], c[0] - a[0]))


def place(k, sid, cand):
    if "cam" in k:
        return Vector(k["cam"]), Vector(k["aim"]), k["lens"]
    f = k["f"]
    b = union(k["focus"], f)
    if b is None:
        return None
    daz, delv, fs = cand
    az = math.radians(base_az(sid) + k["az"] + daz)
    el = math.radians(max(-20, min(80, k["el"] + delv)))
    fill = k["fill"] * fs
    ctr = (b[0] + b[1]) / 2
    d = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    fw = -d
    r = fw.cross(Z); r = Vector((1, 0, 0)) if r.length < 1e-6 else r.normalized(); u = r.cross(fw)
    closeup = not any(s_.startswith("body:") for s_ in k["focus"]) and not k["focus"][0].startswith(("obj:V4_SchoolBus", "obj:V4_Bed", "obj:V4_Door", "obj:V4_Clean", "obj:V4_ToyShelf", "obj:V4_CeilingFan", "obj:AST_"))
    if all(s_.startswith("head:") for s_ in k["focus"]):
        fill = min(fill, 0.28)              # user pulled the tightest head CUs back (head <= ~25-28 % of frame height)
    tx, ty = (SW / 2) / k["lens"], (SHH / 2) / k["lens"]
    D = 0.6
    for p in corners(b):
        v = p - ctr
        D = max(D, max(abs(v.dot(r)) / (tx * 0.88), abs(v.dot(u)) / (ty * fill)) - v.dot(fw))
    cam_p = ctr + d * D
    aim = ctr.copy()
    if closeup and k.get("compose", True):
        # head / hair / prop close-ups: subject in the UPPER part of the portrait frame (centre at ~0.60 of the
        # height, head top ~0.70) - no empty sky above the hair, shoulders/body fill the bottom. Aim drops below
        # the subject's centre by the matching amount.
        yc = min(0.60, 0.94 - fill / 2)
        aim = ctr - u * ((yc - 0.5) * 2 * ty * D)
    return cam_p, aim, k["lens"]


def key_ok(k, sid, cand):
    pl = place(k, sid, cand)
    if pl is None:
        return False, None
    c, a, l = pl
    if "cam" in k:
        return True, pl
    if c.z < 0.25 or not above_ground(c) or near(c):
        return False, pl
    skip = set().union(*[own(s) for s in k["focus"]])
    if not each_visible(c, k["focus"], k["f"]) or foreground(c, a, l, skip) > 3:
        return False, pl
    return True, pl


def add_arc_keys(placed):
    out = [placed[0]]
    for (fa, (ca, aa, la)), (fb, (cb, ab, lb)) in zip(placed, placed[1:]):
        va, vb = ca - aa, cb - ab
        ha, hb = Vector((va.x, va.y, 0)), Vector((vb.x, vb.y, 0))
        if ha.length > 1e-3 and hb.length > 1e-3 and fb - fa >= 8:
            ang = math.degrees(ha.angle(hb))
            n = int(ang // 60)
            for i in range(1, n + 1):
                t = i / (n + 1)
                sgn = 1 if ha.cross(hb).z >= 0 else -1
                rot = Matrix.Rotation(math.radians(ang * t) * sgn, 3, "Z")
                hv = rot @ ha.normalized() * (ha.length * (1 - t) + hb.length * t)
                zc = va.z * (1 - t) + vb.z * t + 0.35 * math.sin(math.pi * t)
                aim = aa.lerp(ab, t)
                out.append((round(fa + (fb - fa) * t), (aim + Vector((hv.x, hv.y, zc)), aim, la + (lb - la) * t)))
        out.append((fb, (cb, ab, lb)))
    return out


def key_shot(sid, placed, roll_sign):
    f0, f1 = SHOTS[sid]
    placed = add_arc_keys(placed)
    for fc in CUR:
        for kp in [kp for kp in fc.keyframe_points if f0 <= kp.co[0] <= f1][::-1]:
            fc.keyframe_points.remove(kp, fast=True)
    for f, (c, a, l) in placed:
        vals = list(c - OFF_C) + list(a - OFF_A) + [l]
        for fc, val in zip(CUR[:7], vals):
            kp = fc.keyframe_points.insert(f, val, options={"FAST"})
            kp.interpolation = "BEZIER"; kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
    for f, rv in ((f0, ROLL * roll_sign), (f1, -ROLL * roll_sign)):
        kp = CUR[7].keyframe_points.insert(f, rv, options={"FAST"})
        kp.interpolation = "BEZIER"; kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
    for fc in CUR:
        fc.update()
        ks = sorted([kp for kp in fc.keyframe_points if f0 <= kp.co[0] <= f1], key=lambda kp: kp.co[0])
        if len(ks) < 2:
            continue
        a, b = ks[0], ks[1]                       # cut: start in motion (not shaped by the previous shot)
        dx = b.co[0] - a.co[0]; sl = 0.8 * (b.co[1] - a.co[1]) / dx
        a.handle_left_type = a.handle_right_type = "FREE"
        a.handle_right = (a.co[0] + dx / 3, a.co[1] + sl * dx / 3); a.handle_left = (a.co[0] - 0.3, a.co[1])
        y, z = ks[-2], ks[-1]                     # last key: land settled
        dx = z.co[0] - y.co[0]; sl = 0.15 * (z.co[1] - y.co[1]) / dx
        z.handle_left_type = z.handle_right_type = "FREE"
        z.handle_left = (z.co[0] - dx / 3, z.co[1] - sl * dx / 3); z.handle_right = (z.co[0] + 0.3, z.co[1])


def shot_qa(sid):
    f0, f1 = SHOTS[sid]
    keys = PLAN[sid]
    probs = []
    prev_c = None
    for f in sorted(set(range(f0, f1 + 1, 2)) | {f1}):
        c, a, l = pose_from(CUR, f)
        k = min(keys, key=lambda k: abs(k["f"] - f))
        if prev_c is not None and blocked(prev_c, c, NOSKIP):
            probs.append((f, "path"))
        prev_c = c
        if "cam" in k:
            continue
        b = union(k["focus"], f)
        if b is None:
            continue
        pr = proj(c, a, l, (b[0] + b[1]) / 2)
        if pr is None or not (0.08 <= pr[0] <= 0.92 and 0.08 <= pr[1] <= 0.92):
            probs.append((f, "frame"))
        skip = set().union(*[own(s) for s in k["focus"]])
        if not each_visible(c, k["focus"], f):
            probs.append((f, "blocked"))
        elif (f - f0) % 4 == 0 and foreground(c, a, l, skip) > 4:
            probs.append((f, "foreground"))
        if c.z < 0.25 or near(c):
            probs.append((f, "near"))
    return probs


# ----------------------------------------------------------------------------------------------- run
report = {}
for idx, sid in enumerate(todo):
    t = time.time()
    keys = PLAN[sid]
    if sid in DRY_CANDS:
        placed = []
        for k, cand in zip(keys, DRY_CANDS[sid]):
            pl = place(k, sid, tuple(cand)) if cand else None
            if pl is None:
                alt = dict(k); alt["focus"] = [s_ for kk in keys for s_ in kk.get("focus", []) if s_.startswith(("head", "body"))][:1]
                pl = place(alt, sid, tuple(cand or (0, 0, 1)))
            if pl is not None:
                placed.append((k["f"], pl))
        key_shot(sid, placed, 1 if idx % 2 == 0 else -1)
        report[sid] = {"dry": True}
        continue
    options = []
    for k in keys:
        good, bad = [], []
        for cand in ([(0, 0, 1)] if "cam" in k else CANDS):
            ok, pl = key_ok(k, sid, cand)
            if pl is None:
                continue
            (good if ok else bad).append((cand, pl))
        if not good and not bad:      # focus invisible at this key: use the shot's first focus instead
            alt = dict(k); alt["focus"] = [s for kk in keys for s in kk.get("focus", []) if s.startswith(("head", "body"))][:1]
            for cand in CANDS:
                ok, pl = key_ok(alt, sid, cand)
                if pl is None:
                    continue
                (good if ok else bad).append((cand, pl))
                if ok:
                    break
        options.append(good if good else bad[:1])
    choice = [0] * len(keys)
    best = None
    for rnd in range(16):
        placed = [(keys[i]["f"], options[i][choice[i]][1]) for i in range(len(keys)) if options[i]]
        key_shot(sid, placed, 1 if idx % 2 == 0 else -1)
        probs = shot_qa(sid)
        if best is None or len(probs) < best[0]:
            best = (len(probs), list(choice), probs[:8])
        if not probs:
            break
        pf = probs[0][0]
        order = sorted(range(len(keys)), key=lambda i: abs(keys[i]["f"] - pf))
        for i in order[:2]:
            if options[i] and choice[i] + 1 < len(options[i]):
                choice[i] += 1
                break
        else:
            break
    choice = best[1]
    placed = [(keys[i]["f"], options[i][choice[i]][1]) for i in range(len(keys)) if options[i]]
    key_shot(sid, placed, 1 if idx % 2 == 0 else -1)
    report[sid] = {"problems": best[0], "first": best[2],
                   "cands": [options[i][choice[i]][0] if options[i] else None for i in range(len(keys))],
                   "n_good": [len(o) for o in options], "sec": round(time.time() - t, 1)}
    log(sid, report[sid])

sc.frame_set(1)
if not NO_SAVE:
    bpy.ops.wm.save_mainfile()
log("DONE")
result = report
