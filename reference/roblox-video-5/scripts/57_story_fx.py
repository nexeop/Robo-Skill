"""Story FX (Video 3, "every lie makes your hair grow"): one look per moment, never repeated, timed to the words.
All objects in FX_POWER as PFX_SH##_<part>, world space (sampled from the posed rigs / the Dolly Camera), emission
materials, shown and hidden with scale keys (scale 0 outside their window). Re-running rebuilds everything.

SH02 small lie   purple fib-wisp curls round Max's head on "lie" -> "+1 INCH!" pops + tiny sparkles on "inch"
SH02 big lie     steam puffs out of his ears on "lie" -> tall upward speed lines + "+1 FOOT!!" on "foot"
SH04 shout lie   wind-in lines on "says" -> comic "BEST PRICES!" burst from his mouth on "best"; dust where the hair hits his shoes
SH05 tired lie   breath puffs while panting -> "NOT TIRED!" wobbles over him, sweat flicks off on "tired"
SH06 brave lie   the backpack pops bigger on "anything" with a ring of tiny pop-stars
SH07 barbers     gold coins rain + "$" signs float up round the BARBER sign on "richest"
SH08 white lie   hearts float up round Mom on "loved"
SH09 nickname    "BUZZ" letters drop in one by one with buzz lines on "Buzz"
SH12 the fall    downward speed streaks + a dust puff off the rim on "slipped"/"fell"
SH14 no rope     "?" marks pop over all three on "Nobody"
SH15 realize     a "!" springs up over the Teacher on "backpack"
SH16 deep breath swirls of air pulled into Buzz's mouth on "deep breath"
SH17 the lie     jagged shout burst behind his head + "I LOVE HOMEWORK!" shakes on screen
SH18 waterfall   "10 FT" / "20 FT" / "30 FT" pop on the numbers + hair splashes out on "shot"
SH19 the throw   a whoosh arc follows the hair rope down on "down"
SH20 the pull    "HEAVE!" effort lines on "pulled"; mud splats fly when Max pops out; confetti on "cheered"
SH21 haircut     "SNIP!" texts + flying hair snippets on every "cut"/"scissors"
"""
raise RuntimeError("Video 4 template: still holds Video 3 shot data - rewrite for Video 4 before running")  # V4_TEMPLATE_GUARD
# BUILD_TAG = v4-57-b
import json
import math
import random
import re

import bmesh
import bpy
from mathutils import Matrix, Vector

sc = bpy.context.scene
FPS = sc.render.fps
rnd = random.Random(31)
WORDS = json.load(open(r"D:\Nexe\Roblox Video 5\03_audio\narration_words.json", encoding="utf-8"))["words"]
LT = {d["line"]: d for d in json.load(open(r"D:\Nexe\Roblox Video 5\03_audio\line_times.json", encoding="utf-8"))["lines"]}
_ONES = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]


def _n(w):
    w = re.sub(r"[^a-z0-9']", "", w.lower())
    return {"10": "ten", "20": "twenty", "30": "thirty"}.get(w, w)


def W(line, word, nth=1):
    a, b = LT[line]["start"] - 0.05, LT[line]["end"] + 0.05
    k = 0
    for w in WORDS:
        if a <= w["start"] <= b and _n(w["word"]) == _n(word):
            k += 1
            if k == nth:
                return int(round(w["start"] * FPS)) + 1
    raise KeyError((line, word))


col = bpy.data.collections.get("FX_POWER") or bpy.data.collections.new("FX_POWER")
if col.name not in sc.collection.children:
    sc.collection.children.link(col)
for o in list(col.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for m in [m for m in bpy.data.materials if m.name.startswith("M_PFX_")]:
    bpy.data.materials.remove(m)
for d in (bpy.data.meshes, bpy.data.curves):
    for x in [x for x in d if x.users == 0]:
        d.remove(x)
MATS = {}


def mat(hexcol, strength=2.0):
    if (hexcol, strength) in MATS:
        return MATS[(hexcol, strength)]
    rgb = tuple(((int(hexcol[i:i + 2], 16) / 255) ** 2.2) for i in (0, 2, 4))
    m = bpy.data.materials.new(f"M_PFX_{hexcol}_{strength}")
    m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*rgb, 1); em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    m.diffuse_color = (*rgb, 1)
    MATS[(hexcol, strength)] = m
    return m


def obj(name, bm, m):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(m)
    o = bpy.data.objects.new(name, me); col.objects.link(o)
    o.visible_shadow = False
    o.scale = (0, 0, 0)
    return o


def text(name, body, size, m, extrude=0.025):
    cu = bpy.data.curves.new(name, "FONT"); cu.body = body; cu.size = size
    cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.extrude = extrude; cu.bevel_depth = size * 0.03
    cu.materials.append(m)
    o = bpy.data.objects.new(name, cu); col.objects.link(o)
    o.visible_shadow = False
    o.scale = (0, 0, 0)
    return o


def key_scale(o, keys):
    for f, s in keys:
        o.scale = s if isinstance(s, (tuple, list)) else (s, s, s)
        o.keyframe_insert("scale", frame=f)


def key_loc(o, keys):
    for f, p in keys:
        o.location = p; o.keyframe_insert("location", frame=f)


def cam_at(f):
    sc.frame_set(f)
    return sc.camera.matrix_world.copy()


def face(o, f):
    """Rotate o so its +Z faces the camera (texts / cards read from the front)."""
    cm = cam_at(f)
    d = cm.translation - o.location
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    o.keyframe_insert("rotation_euler", frame=max(1, f - 1))


def cam_axes(f):
    cm = cam_at(f)
    right = (cm.to_3x3() @ Vector((1, 0, 0))).normalized()
    up = (cm.to_3x3() @ Vector((0, 1, 0))).normalized()
    fwd = (cm.to_3x3() @ Vector((0, 0, -1))).normalized()
    return cm.translation.copy(), right, up, fwd


def head(who, f):
    sc.frame_set(f)
    h = bpy.data.objects[who + "_Head"]
    ws = [h.matrix_world @ Vector(c) for c in h.bound_box]
    c = sum(ws, Vector()) / 8
    return c, max(v.z for v in ws)


def bone(who, b, f, tail=True):
    sc.frame_set(f)
    r = bpy.data.objects["RIG_" + who]
    pb = r.pose.bones[b]
    return r.matrix_world @ (pb.tail if tail else pb.head)


def pop_text(name, body, color, pos, f_on, f_off, size=0.22, wobble=0.0):
    o = text(name, body, size, mat(color, 3.0))
    o.location = pos
    face(o, f_on)
    key_scale(o, [(f_on - 1, 0.0), (f_on, 0.2), (f_on + 3, 1.3), (f_on + 6, 0.9), (f_on + 9, 1.0), (f_off - 3, 1.0), (f_off, 0.0)])
    if wobble:
        r0 = o.rotation_euler.copy()
        for f in range(f_on, f_off, 3):
            o.rotation_euler = (r0.x, r0.y, r0.z + math.radians(wobble) * math.sin((f - f_on) * 1.3))
            o.keyframe_insert("rotation_euler", frame=f)
    return o


def star_bm(r_out, r_in, n=5, depth=0.01):
    bm = bmesh.new()
    vs = []
    for i in range(2 * n):
        a = math.pi * i / n
        r = r_out if i % 2 == 0 else r_in
        vs.append(bm.verts.new((r * math.cos(a), r * math.sin(a), 0)))
    f = bm.faces.new(vs)
    ex = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(0, 0, depth), verts=[v for v in ex["geom"] if isinstance(v, bmesh.types.BMVert)])
    return bm


def heart_bm(s):
    bm = bmesh.new()
    vs = []
    for i in range(40):
        t = 2 * math.pi * i / 40
        x = 16 * math.sin(t) ** 3; y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        vs.append(bm.verts.new((x * s / 16, y * s / 16, 0)))
    f = bm.faces.new(vs)
    ex = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(0, 0, s * 0.3), verts=[v for v in ex["geom"] if isinstance(v, bmesh.types.BMVert)])
    return bm


def streak_bm(length, width):
    bm = bmesh.new()
    vs = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    bmesh.ops.scale(bm, vec=(width, width, length), verts=vs)
    return bm


def sph_bm(r, seg=12):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(4, seg // 2), radius=r); return bm


def scatter(name, mk, color, center, n, f0, dur, speed, spread_up=0.5, grav=-3.0, size=1.0, spin=True, plane=None):
    """n small pieces fly out from center at f0 (ballistic, light gravity), shrink away over dur frames."""
    out = []
    for i in range(n):
        o = obj(f"{name}_{i}", mk(), mat(color, 2.5))
        a = 2 * math.pi * i / n + rnd.uniform(-0.3, 0.3)
        if plane is not None:                                            # spread in the camera plane
            r_, u_ = plane
            v = (r_ * math.cos(a) + u_ * (math.sin(a) + spread_up)) * speed * rnd.uniform(0.7, 1.2)
        else:
            v = Vector((math.cos(a), math.sin(a), spread_up + rnd.uniform(0, 0.6))) * speed * rnd.uniform(0.7, 1.2)
        for f in range(f0, f0 + dur + 1, 2):
            t = (f - f0) / FPS
            o.location = center + v * t + Vector((0, 0, 0.5 * grav * t * t))
            o.keyframe_insert("location", frame=f)
            if spin:
                o.rotation_euler = (t * 6 + i, t * 4, t * 5); o.keyframe_insert("rotation_euler", frame=f)
        key_scale(o, [(f0 - 1, 0.0), (f0, size), (f0 + int(dur * 0.6), size), (f0 + dur, 0.0)])
        out.append(o)
    return out


def radial_lines(name, center, color, f0, f1, n=12, r0=0.25, r1=0.6, inward=False, f_axis=None, length=0.22, width=0.018):
    """Lines radiating around a point in the camera plane (shout / wind-in / impact)."""
    _, right, up, fwd = cam_axes(f0)
    for i in range(n):
        a = 2 * math.pi * i / n + rnd.uniform(-0.12, 0.12)
        d = (right * math.cos(a) + up * math.sin(a)).normalized()
        o = obj(f"{name}_{i}", streak_bm(length, width), mat(color, 3.0))
        o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        a_, b_ = (r1, r0) if inward else (r0, r1)
        key_loc(o, [(f0, center + d * a_), (f1, center + d * b_)])
        key_scale(o, [(f0 - 1, 0.0), (f0, 0.4), (f0 + 2, 1.0), (f1 - 2, 1.0), (f1, 0.0)])


rep = {}
marks = sorted(sc.timeline_markers, key=lambda m: m.frame)
SH = {m.name: (m.frame, (marks[i + 1].frame - 1) if i + 1 < len(marks) else sc.frame_end) for i, m in enumerate(marks)}

# ---------------------------------------------------------------- SH02 Max: small lie -> one inch; big lie -> one foot
if "SH02" in SH:
    f_lie1, f_inch, f_lie2, f_foot = W(2, "lie"), W(2, "inch"), W(3, "lie"), W(3, "foot")
    # fib wisp: 6 purple blobs orbiting the head from "lie" to "inch"
    for i in range(6):
        o = obj(f"PFX_SH02_Wisp_{i}", sph_bm(0.035), mat("B45CFF", 3.0))
        for f in range(f_lie1, f_inch + 1, 2):
            c, top = head("Max", f)
            a = 2 * math.pi * i / 6 + (f - f_lie1) * 0.22
            o.location = c + Vector((math.cos(a) * 0.3, math.sin(a) * 0.3, 0.05 + 0.03 * math.sin(a * 2)))
            o.keyframe_insert("location", frame=f)
        key_scale(o, [(f_lie1 - 1, 0), (f_lie1 + 4, 1.0), (f_inch - 2, 1.2), (f_inch + 2, 0.0)])
    c, top = head("Max", f_inch)
    _, right, up, fwd = cam_axes(f_inch)
    pop_text("PFX_SH02_Inch", "+1 INCH!", "FFE14D", Vector((c.x, c.y, top + 0.3)) + right * 0.35, f_inch, f_lie2 - 4, 0.13)
    scatter("PFX_SH02_Spark", lambda: star_bm(0.03, 0.013), "FFFFFF", Vector((c.x, c.y, top + 0.05)), 8, f_inch, 12, 1.2,
            spread_up=1.0, grav=-1.0, plane=(right, up))
    # big lie: steam puffs out of the ears, then upward speed lines + "+1 FOOT!!"
    for i in range(8):
        side = 1 if i % 2 else -1
        o = obj(f"PFX_SH02_Steam_{i}", sph_bm(0.05), mat("F2F2F2", 1.5))
        f0 = f_lie2 + i * 4
        c, top = head("Max", f0)
        _, right, up, fwd = cam_axes(f0)
        p0 = c + right * side * 0.2
        key_loc(o, [(f0, p0), (f0 + 12, p0 + right * side * 0.25 + Vector((0, 0, 0.25)))])
        key_scale(o, [(f0 - 1, 0), (f0, 0.3), (f0 + 6, 1.1), (f0 + 12, 0.0)])
    c, top = head("Max", f_foot)
    _, right, up, fwd = cam_axes(f_foot)
    for i in range(10):
        o = obj(f"PFX_SH02_Up_{i}", streak_bm(0.35, 0.012), mat("FFFFFF", 3.0))
        x = (i - 4.5) * 0.07
        p0 = Vector((c.x, c.y, top - 0.1)) + right * x
        key_loc(o, [(f_foot, p0), (f_foot + 10, p0 + Vector((0, 0, 0.9)))])
        key_scale(o, [(f_foot - 1, 0), (f_foot, 1.0), (f_foot + 8, 1.0), (f_foot + 10, 0)])
    pop_text("PFX_SH02_Foot", "+1 FOOT!!", "FF7A1A", Vector((c.x, c.y, top + 0.55)) - right * 0.25, f_foot + 2, SH["SH02"][1], 0.17, wobble=6)
    rep["SH02"] = {"wisp": (f_lie1, f_inch), "inch": f_inch, "steam": f_lie2, "foot": f_foot}

# ---------------------------------------------------------------- SH04 mall man: "BEST PRICES!" shout, dust at his shoes
if "SH04" in SH:
    f_says, f_best, f_shoes = W(5, "says"), W(5, "best"), W(6, "shoes")
    c, top = head("MallMan", f_says)
    radial_lines("PFX_SH04_In", c, "9EE7FF", f_says, f_best - 1, n=10, r0=0.18, r1=0.55, inward=True)
    c, top = head("MallMan", f_best)
    _, right, up, fwd = cam_axes(f_best)
    radial_lines("PFX_SH04_Out", c, "FF3B30", f_best, f_best + 16, n=14, r0=0.22, r1=0.75, length=0.28)
    pop_text("PFX_SH04_Shout", "BEST PRICES!", "FFD60A", Vector((c.x, c.y, top + 0.25)) - fwd * 0.2, f_best, W(5, "every") + 6, 0.16, wobble=8)
    feet = bpy.data.objects["RIG_MallMan"].matrix_world.translation.copy()
    for i in range(7):
        o = obj(f"PFX_SH04_Dust_{i}", sph_bm(0.06), mat("D8CBB0", 1.0))
        a = math.pi * (0.1 + 0.8 * i / 6)
        p0 = feet + Vector((math.cos(a) * 0.2, -math.sin(a) * 0.05 - 0.15, 0.05))
        key_loc(o, [(f_shoes, p0), (f_shoes + 14, p0 + Vector((math.cos(a) * 0.3, -0.1, 0.12)))])
        key_scale(o, [(f_shoes - 1, 0), (f_shoes, 0.4), (f_shoes + 6, 1.2), (f_shoes + 14, 0)])
    rep["SH04"] = {"wind_in": f_says, "shout": f_best, "dust": f_shoes}

# ---------------------------------------------------------------- SH05 Coach: breath puffs, "NOT TIRED!" wobble, sweat flick
if "SH05" in SH:
    f0, f1 = SH["SH05"]
    f_tired = W(7, "tired")
    for i, f in enumerate(range(f0 + 4, W(7, "I'm") - 4, 10)):
        c, top = head("Coach", f)
        _, right, up, fwd = cam_axes(f)
        o = obj(f"PFX_SH05_Huff_{i}", sph_bm(0.05), mat("EAF6FF", 1.2))
        p0 = c - fwd * 0.22 - Vector((0, 0, 0.06))
        key_loc(o, [(f, p0), (f + 10, p0 - fwd * 0.2 + right * 0.1 + Vector((0, 0, 0.04)))])
        key_scale(o, [(f - 1, 0), (f, 0.4), (f + 5, 1.0), (f + 10, 0)])
    c, top = head("Coach", f_tired)
    _, right, up, fwd = cam_axes(f_tired)
    pop_text("PFX_SH05_Text", "NOT TIRED!", "7CFF6B", Vector((c.x, c.y, top + 0.3)), W(7, "I'm"), W(8, "he") + 4, 0.13, wobble=12)
    scatter("PFX_SH05_Sweat", lambda: sph_bm(0.022), "7FD3FF", Vector((c.x, c.y, top - 0.02)), 6, f_tired, 14, 1.3,
            spread_up=0.8, grav=-6.0, spin=False, plane=(right, up))
    rep["SH05"] = {"huffs": f0, "text": W(7, "I'm"), "sweat": f_tired}

# ---------------------------------------------------------------- SH06 Max: the backpack pops bigger on "anything"
if "SH06" in SH:
    f_any = W(9, "anything")
    bp = bpy.data.objects.get("Max_HairBackpack")
    sc.frame_set(f_any)
    if bp:
        ctr = bp.matrix_world.translation.copy()
        dg = bpy.context.evaluated_depsgraph_get(); ev = bp.evaluated_get(dg)
        ctr = sum((ev.matrix_world @ Vector(c) for c in ev.bound_box), Vector()) / 8
        _, right, up, fwd = cam_axes(f_any)
        scatter("PFX_SH06_Pop", lambda: star_bm(0.035, 0.015, 4), "FF4FA3", ctr, 10, f_any, 12, 1.4, spread_up=0.3, grav=-1.0,
                plane=(right, up))
        pop_text("PFX_SH06_Boing", "BOING!", "FF4FA3", ctr + Vector((0, 0, 0.45)) + right * 0.25, f_any, f_any + 22, 0.11, wobble=10)
        rep["SH06"] = {"backpack_pop": f_any}

# ---------------------------------------------------------------- SH07 barbers are rich: gold coins + "$" round the sign
if "SH07" in SH:
    f_rich = W(11, "richest")
    sign = bpy.data.objects.get("Mall_SignText4")
    sp = sign.matrix_world.translation.copy() if sign else Vector((410.5, 6.6, 3.3))
    for i in range(16):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.07, radius2=0.07, depth=0.015)
        o = obj(f"PFX_SH07_Coin_{i}", bm, mat("FFC21A", 2.0))
        f0 = f_rich - 6 + rnd.randint(0, 14)
        p0 = sp + Vector((rnd.uniform(-2.2, 2.2), rnd.uniform(-1.6, -0.2), 0.6))
        for f in range(f0, f0 + 31, 2):
            t = (f - f0) / FPS
            o.location = p0 + Vector((0, 0, -4.5 * t * t - 0.4 * t))
            o.rotation_euler = (1.2 + t * 9, t * 5, 0)
            o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
        key_scale(o, [(f0 - 1, 0), (f0, 1.0), (f0 + 26, 1.0), (f0 + 30, 0)])
    for i in range(5):
        f0 = f_rich + i * 5
        o = pop_text(f"PFX_SH07_Dollar_{i}", "$", "3DDC84", sp + Vector(((i - 2) * 0.6, -0.4, -0.6)), f0, f0 + 26, 0.3)
        key_loc(o, [(f0, o.location.copy()), (f0 + 26, o.location + Vector((0, 0, 0.7)))])
    rep["SH07"] = {"coins": f_rich}

# ---------------------------------------------------------------- SH08 Mom: hearts on "loved"
if "SH08" in SH:
    f_love = W(13, "loved")
    c, top = head("Mom", f_love)
    _, right, up, fwd = cam_axes(f_love)
    for i in range(6):
        f0 = f_love + i * 3
        o = obj(f"PFX_SH08_Heart_{i}", heart_bm(0.06 + 0.02 * (i % 2)), mat("FF4D7A", 2.5))
        p0 = Vector((c.x, c.y, top - 0.1)) + right * ((i - 2.5) * 0.12) - fwd * 0.1
        o.location = p0
        face(o, f0)
        key_loc(o, [(f0, p0), (f0 + 30, p0 + Vector((0, 0, 0.6)) + right * 0.05 * math.sin(i))])
        key_scale(o, [(f0 - 1, 0), (f0, 0.3), (f0 + 4, 1.2), (f0 + 8, 1.0), (f0 + 24, 1.0), (f0 + 30, 0)])
    rep["SH08"] = {"hearts": f_love}

# ---------------------------------------------------------------- SH09 "BUZZ" drops in letter by letter, buzz lines
if "SH09" in SH:
    f_b = W(16, "buzz")
    c, top = head("Narrator", f_b)
    _, right, up, fwd = cam_axes(f_b)
    for i, ch in enumerate("BUZZ"):
        f0 = f_b - 4 + i * 3
        p = Vector((c.x, c.y, top + 0.2)) + right * ((i - 1.5) * 0.16) - fwd * 0.1
        o = pop_text(f"PFX_SH09_{i}", ch, "FFD60A" if i % 2 == 0 else "111111", p + Vector((0, 0, 0.4)), f0, SH["SH09"][1] + 1, 0.2)
        key_loc(o, [(f0, p + Vector((0, 0, 0.4))), (f0 + 4, p - Vector((0, 0, 0.03))), (f0 + 7, p)])
    for i in range(3):
        o = obj(f"PFX_SH09_Line_{i}", streak_bm(0.3, 0.012), mat("111111", 1.0))
        p = Vector((c.x, c.y, top + 0.15 + i * 0.05)) - right * 0.55 - fwd * 0.1
        o.rotation_euler = right.to_track_quat("Z", "Y").to_euler()
        f0 = f_b + 8
        key_loc(o, [(f0, p)] + [(f0 + k * 3, p + up * 0.02 * (1 if k % 2 else -1)) for k in range(1, 8)])
        key_scale(o, [(f0 - 1, 0), (f0, 1.0), (f0 + 20, 1.0), (f0 + 24, 0)])
    rep["SH09"] = {"buzz": f_b}

# ---------------------------------------------------------------- SH12 the fall: downward streaks + rim dust
if "SH12" in SH:
    f_slip, f_fell = W(22, "slipped"), W(22, "fell")
    rim = Vector((258.5, 2.0, 1.0))
    for i in range(7):
        o = obj(f"PFX_SH12_Dust_{i}", sph_bm(0.07), mat("CDBB98", 1.0))
        a = rnd.uniform(0, 6.28)
        p0 = rim + Vector((math.cos(a) * 0.25, math.sin(a) * 0.1, 0.05))
        key_loc(o, [(f_slip, p0), (f_slip + 14, p0 + Vector((math.cos(a) * 0.4, math.sin(a) * 0.2, 0.25)))])
        key_scale(o, [(f_slip - 1, 0), (f_slip, 0.4), (f_slip + 6, 1.3), (f_slip + 14, 0)])
    for i in range(8):
        o = obj(f"PFX_SH12_Streak_{i}", streak_bm(0.5, 0.014), mat("FFFFFF", 2.5))
        x = (i - 3.5) * 0.12
        p0 = Vector((258.5 + x, 3.0 + rnd.uniform(-0.2, 0.2), 1.8))
        key_loc(o, [(f_fell, p0), (f_fell + 10, p0 - Vector((0, 0, 1.6)))])
        key_scale(o, [(f_fell - 1, 0), (f_fell, 1.0), (f_fell + 8, 1.0), (f_fell + 10, 0)])
    rep["SH12"] = {"dust": f_slip, "streaks": f_fell}

# ---------------------------------------------------------------- SH14 "?" over everyone on "Nobody"
if "SH14" in SH:
    f_nb = W(26, "nobody")
    for i, who in enumerate(("Teacher", "Narrator", "Coach")):
        c, top = head(who, f_nb + i * 3)
        pop_text(f"PFX_SH14_Q_{i}", "?", ("FF9F0A", "64D2FF", "FFD60A")[i], Vector((c.x, c.y, top + 0.22)), f_nb + i * 3, SH["SH14"][1] + 1, 0.2, wobble=15)
    rep["SH14"] = {"question_marks": f_nb}

# ---------------------------------------------------------------- SH15 "!" springs up over the Teacher
if "SH15" in SH:
    f_bp = W(27, "backpack")
    c, top = head("Teacher", f_bp)
    o = pop_text("PFX_SH15_Bang", "!", "FF453A", Vector((c.x, c.y, top + 0.25)), f_bp, W(28, "bottom") + 10, 0.26)
    rep["SH15"] = {"realize": f_bp}

# ---------------------------------------------------------------- SH16 deep breath: air swirls into his mouth
if "SH16" in SH:
    f_d = W(30, "deep")
    for i in range(9):
        o = obj(f"PFX_SH16_Air_{i}", streak_bm(0.12, 0.012), mat("BDEBFF", 2.5))
        for f in range(f_d - 6, f_d + 22, 2):
            c, top = head("Narrator", f)
            _, right, up, fwd = cam_axes(f)
            u = (f - (f_d - 6)) / 28
            a = 2 * math.pi * i / 9 + u * 5
            r = 0.55 * (1 - u) + 0.05
            o.location = c - fwd * 0.18 - Vector((0, 0, 0.07)) + (right * math.cos(a) + up * math.sin(a)) * r
            o.rotation_euler = (right * -math.sin(a) + up * math.cos(a)).to_track_quat("Z", "Y").to_euler()
            o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
        key_scale(o, [(f_d - 7, 0), (f_d - 6, 1.0), (f_d + 18, 1.0), (f_d + 22, 0)])
    rep["SH16"] = {"breath": f_d}

# ---------------------------------------------------------------- SH17 the big lie: jagged burst + shaking text
if "SH17" in SH:
    f0, f1 = SH["SH17"]
    c, top = head("Narrator", f0 + 2)
    _, right, up, fwd = cam_axes(f0 + 2)
    bm = bmesh.new()                                                   # jagged comic burst
    vs = []
    for i in range(24):
        a = 2 * math.pi * i / 24
        r = 0.55 if i % 2 == 0 else 0.34
        vs.append(bm.verts.new((r * math.cos(a), r * math.sin(a), 0)))
    bm.faces.new(vs)
    burst = obj("PFX_SH17_Burst", bm, mat("FF2D55", 2.0))
    burst.location = c + fwd * 0.35
    face(burst, f0 + 2)
    key_scale(burst, [(f0, 0), (f0 + 3, 1.25), (f0 + 6, 1.0)] + [(f, 1.0 + 0.06 * ((f // 2) % 2)) for f in range(f0 + 8, f1 - 2, 2)] + [(f1, 0)])
    o = pop_text("PFX_SH17_Text", "I LOVE HOMEWORK!", "FFFFFF", Vector((c.x, c.y, top + 0.28)) - fwd * 0.15, W(32, "love"), f1, 0.085, wobble=4)
    p = o.location.copy()
    key_loc(o, [(f, p + right * 0.012 * (1 if (f // 2) % 2 else -1)) for f in range(W(32, "love") + 8, f1, 2)])
    rep["SH17"] = {"burst": f0, "text": W(32, "love")}

# ---------------------------------------------------------------- SH18 hair waterfall: 10 / 20 / 30 FT counters + splash
if "SH18" in SH:
    f_shot = W(33, "shot")
    c, top = head("Narrator", f_shot)
    _, right, up, fwd = cam_axes(f_shot)
    scatter("PFX_SH18_Splash", lambda: sph_bm(0.03), "3A3A40", Vector((c.x, c.y, top + 0.1)), 14, f_shot, 16, 2.2,
            spread_up=1.4, grav=-6.0, spin=False, plane=(right, up))
    for i, (wd, label, col_) in enumerate((("ten", "10 FT", "FFD60A"), ("twenty", "20 FT", "FF9F0A"), ("thirty", "30 FT!", "FF453A"))):
        f0 = W(34, wd)
        f_end = W(34, ("twenty", "thirty", "thirty")[i]) - 1 if i < 2 else SH["SH18"][1] + 1
        c, top = head("Narrator", f0)
        pop_text(f"PFX_SH18_{label.split()[0]}", label, col_, Vector((c.x, c.y, top + 0.45 + 0.2 * i)) + right * (0.55 - 0.55 * i) - fwd * 0.6, f0, f_end,
                 0.2 + 0.05 * i, wobble=5)
    rep["SH18"] = {"splash": f_shot, "counts": [W(34, w) for w in ("ten", "twenty", "thirty")]}

# ---------------------------------------------------------------- SH19 whoosh arc down the well
if "SH19" in SH:
    f_d = W(35, "down")
    for i in range(6):
        o = obj(f"PFX_SH19_Whoosh_{i}", streak_bm(0.4, 0.016), mat("FFFFFF", 2.5))
        p0 = Vector((258.5 + (i - 2.5) * 0.09, 2.2, 1.4))
        key_loc(o, [(f_d - 2 + i, p0), (f_d + 10 + i, p0 + Vector((0, 0.8, -2.8)))])
        key_scale(o, [(f_d - 3 + i, 0), (f_d - 2 + i, 1.0), (f_d + 8 + i, 1.0), (f_d + 10 + i, 0)])
    rep["SH19"] = {"whoosh": f_d}

# ---------------------------------------------------------------- SH20 HEAVE! / mud splats / confetti
if "SH20" in SH:
    f_pull, f_up, f_max, f_cheer = W(37, "pulled"), W(38, "up"), W(38, "max"), W(39, "cheered")
    c, top = head("Teacher", f_pull)
    _, right, up, fwd = cam_axes(f_pull)
    pop_text("PFX_SH20_Heave", "HEAVE!", "FFD60A", Vector((c.x, c.y, top + 0.4)), f_pull - 6, f_up + 2, 0.18, wobble=10)
    for who in ("Narrator", "Teacher", "Coach"):
        cc, tt = head(who, f_pull)
        radial_lines(f"PFX_SH20_Eff_{who}", cc, "FFFFFF", f_pull - 4, f_pull + 10, n=5, r0=0.2, r1=0.35, length=0.1, width=0.012)
    mud = Vector((258.6, 3.0, 1.5))
    scatter("PFX_SH20_Mud", lambda: sph_bm(0.045), "4A3220", mud, 14, f_max - 4, 20, 2.0, spread_up=1.2, grav=-8.0, spin=False)
    c, top = head("Max", f_cheer)
    for i in range(24):
        bm = streak_bm(0.05, 0.02)
        o = obj(f"PFX_SH20_Conf_{i}", bm, mat(("FF453A", "FFD60A", "30D158", "0A84FF", "BF5AF2")[i % 5], 2.0))
        f0 = f_cheer + rnd.randint(0, 6)
        p0 = Vector((258.6 + rnd.uniform(-1.6, 1.6), rnd.uniform(-1.5, 2.5), 3.0))
        for f in range(f0, f0 + 41, 3):
            t = (f - f0) / FPS
            o.location = p0 + Vector((0.2 * math.sin(t * 6 + i), 0, -1.1 * t))
            o.rotation_euler = (t * 8 + i, t * 6, t * 7)
            o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
        key_scale(o, [(f0 - 1, 0), (f0, 1.0), (f0 + 36, 1.0), (f0 + 40, 0)])
    rep["SH20"] = {"heave": f_pull, "mud": f_max, "confetti": f_cheer}

# ---------------------------------------------------------------- SH21 SNIP! + flying hair snippets
if "SH21" in SH:
    f0, f1 = SH["SH21"]
    hits = [W(40, "cut"), W(40, "scissors"), W(41, "took"), W(41, "hours")]
    for k, fh in enumerate(hits):
        p = bone("Mom", "Hand.R", fh)
        _, right, up, fwd = cam_axes(fh)
        pop_text(f"PFX_SH21_Snip_{k}", "SNIP!", "FFFFFF", p + Vector((0, 0, 0.35)) + right * (0.25 if k % 2 else -0.15), fh, fh + 14, 0.1, wobble=12)
        scatter(f"PFX_SH21_Hair_{k}", lambda: streak_bm(0.09, 0.008), "2A2A2E", p + Vector((0, 0, 0.05)), 8, fh, 16, 1.1,
                spread_up=0.9, grav=-4.0)
    rep["SH21"] = {"snips": hits}

# ---------------------------------------------------------------- closing passes
def fcurves_of(idb):
    ad = idb.animation_data
    if not ad or not ad.action:
        return []
    out = []
    for layer in ad.action.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                out += list(cb.fcurves)
    return out


for o in col.objects:
    for fc in fcurves_of(o):
        if fc.data_path == "scale":
            last = max(fc.keyframe_points, key=lambda k: k.co.x)
            if abs(last.co.y) > 1e-6:
                fc.keyframe_points.insert(last.co.x + 1, 0.0)
        kps = sorted(fc.keyframe_points, key=lambda k: k.co.x)
        if kps:
            kps[0].interpolation = "CONSTANT"
        fc.update()
sc.frame_set(1)
bpy.ops.wm.save_mainfile()
result = {"fx": rep, "objects": len(col.objects)}
