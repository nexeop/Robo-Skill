"""Animation step 3b (Video 4): key the story objects after 24_animate.py (run it with short.blend open, after 24).

Classroom  desks + chairs + their notebooks spin 180 deg round each desk pair (shot 7, same times as the kids' turn);
           ceiling fan spins, stops in the freeze, spins again; Teacher_Glasses -> Buzz's hand -> the skeleton's skull;
           the skeleton dragged to Ma'am's chair, then swapped for the seated one (same glasses); the chalk drops.
Bus stop   V4_SchoolBus drives off +X (same curve as Max on the roof in 24).
Field      FX_Ball on the penalty spot -> swapped for FX_Melon; kicked into Coach (arc) -> SPLAT: Coach's materials
           go red (driver on RIG_Coach["splat"]); FX_Seeds burst from his whistle.
Mall       50 mannequins: shop windows -> the arcs behind the mall man during the montage (shot 25);
           FX_ShoeL/R stay on the floor when he jumps (his own shoes scale to 0 from then on).
Bedroom    V4_Door_Hinge opens/closes; mess -> clean during the 3-hour clean-up; the wall clock spins 3 hours.
Kitchen    the clock's second hand ticks, stops in the freeze, ticks again; the last cookie vanishes when Grandma takes it.
Visibility everywhere = scale keys (CONSTANT); hide flags cleared on everything this script shows/hides.
"""
# BUILD_TAG = v4-24c-i
import json
import math
import os
import random

import bpy
from mathutils import Matrix, Vector

ROOT = r"D:\Nexe\Roblox Video 5"
S = ROOT + r"\08_short\scripts"
exec(open(os.path.join(S, "v4_timing.py"), encoding="utf-8").read())
scene = bpy.context.scene
rnd = random.Random(44)
report = {}
FX = bpy.data.collections.get("FX_STORY") or bpy.data.collections.new("FX_STORY")
if FX.name not in scene.collection.children:
    scene.collection.children.link(FX)
for o in list(FX.all_objects):
    bpy.data.objects.remove(o, do_unlink=True)


def fcurves_of(idb):
    ad = idb.animation_data
    if not ad or not ad.action:
        return []
    a = ad.action
    if hasattr(a, "layers") and len(a.layers):
        return [fc for l in a.layers for st in l.strips for cb in st.channelbags for fc in cb.fcurves]
    return list(a.fcurves)


def clear_keys(o, paths=None):
    ad = o.animation_data
    if not ad or not ad.action:
        return
    for fc in list(fcurves_of(o)):
        if paths is None or fc.data_path in paths:
            try:
                fc.id_data.fcurves.remove(fc)
            except Exception:
                for l in ad.action.layers:
                    for st in l.strips:
                        for cb in st.channelbags:
                            if fc in list(cb.fcurves):
                                cb.fcurves.remove(fc)


def interp(o, path, mode):
    for fc in fcurves_of(o):
        if fc.data_path == path:
            for k in fc.keyframe_points:
                k.interpolation = mode


def vis(o, windows, base=None):
    """Show o (by root scale) only inside [on, off) windows; everything else scale 0. Clears hide flags."""
    base = base if base is not None else tuple(o.scale) if max(o.scale) > 0 else (1, 1, 1)
    for x in [o] + list(o.children_recursive):
        x.hide_render = False; x.hide_viewport = False
        if "v4_hidden" in x:
            del x["v4_hidden"]
    clear_keys(o, {"scale"})
    o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=1)
    for on, off in windows:
        o.scale = base; o.keyframe_insert("scale", frame=on)
        if off:
            o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=off)
    interp(o, "scale", "CONSTANT")


def key_tf(o, f, loc=None, rz=None, rot=None):
    if loc is not None:
        o.location = loc; o.keyframe_insert("location", frame=f)
    if rz is not None:
        r = list(o.rotation_euler); r[2] = rz; o.rotation_euler = r; o.keyframe_insert("rotation_euler", frame=f)
    if rot is not None:
        o.rotation_euler = rot; o.keyframe_insert("rotation_euler", frame=f)


def hand_world(who, f, side="R"):
    scene.frame_set(f)
    rig = bpy.data.objects[f"RIG_{who}"]
    return rig.matrix_world @ rig.pose.bones[f"Hand.{side}"].tail


def copy_tree(src_name, new_name, col=FX):
    src = bpy.data.objects[src_name]
    root = bpy.data.objects.new(new_name, None); col.objects.link(root); root.empty_display_size = 0.1
    inv = src.matrix_world.inverted()
    for ch in [src] + list(src.children_recursive):
        if ch.type == "EMPTY" and ch is src:
            continue
        c = ch.copy(); c.name = new_name + "_" + ch.name.replace("V4_", ""); col.objects.link(c)
        c.animation_data_clear(); c.parent = root; c.matrix_parent_inverse = Matrix.Identity(4)
        c.matrix_basis = inv @ ch.matrix_world
        c.hide_render = False; c.hide_viewport = False
    return root


def parent_to_bone(o, who, bone, f, mw):
    rig = bpy.data.objects[f"RIG_{who}"]
    scene.frame_set(f)
    o.parent = rig; o.parent_type = "BONE"; o.parent_bone = bone; o.matrix_parent_inverse = Matrix.Identity(4)
    bpy.context.view_layer.update()
    o.matrix_world = mw


SHOT_F0 = sorted(m.frame for m in scene.timeline_markers if m.name.startswith("SH"))
MK = {m.name: m.frame for m in scene.timeline_markers}


def shot_range(i):
    f0 = MK[f"SH{i:02d}"]
    nxt = [f for f in SHOT_F0 if f > f0]
    return f0, (nxt[0] - 1 if nxt else F_LAST)


# ======================================================================== CLASSROOM
turns = {tuple(map(float, k.split(","))): v for k, v in json.loads(scene["desk_turns"]).items()}
cla = bpy.data.collections["SET_Classroom"]
roots = [o for o in cla.all_objects if o.parent is None]
desk_groups = {}
for (x, r), ft in turns.items():
    pivot = Vector((x, r - 0.295, 0.0))
    grp = []
    for o in roots:
        p = o.matrix_world.translation
        if o.name.startswith(("Classroom_school_desk", "Classroom_school_chair")) and abs(p.x - x) < 0.3 and (abs(p.y - r) < 0.1 or abs(p.y - (r - 0.59)) < 0.1):
            grp.append(o)
        elif o.name.startswith("AST_Cla_notebook") and abs(p.x - x) < 0.55 and abs(p.y - r) < 0.35 and p.z > 0.5:
            grp.append(o)
    for o in grp:
        clear_keys(o, {"location", "rotation_euler"})
        p0, rz0 = o.location.copy(), o.rotation_euler.z
        p1 = Vector((2 * pivot.x - p0.x, 2 * pivot.y - p0.y, p0.z))
        key_tf(o, 1, loc=p0, rz=rz0); key_tf(o, ft, loc=p0, rz=rz0)
        mid = pivot + (p0 - pivot).to_2d().orthogonal().to_3d() * 1.0; mid.z = p0.z    # swing round, not through
        key_tf(o, ft + 2, loc=Vector((mid.x, mid.y, p0.z)), rz=rz0 + math.pi / 2)
        key_tf(o, ft + 4, loc=p1, rz=rz0 + math.pi)
        interp(o, "location", "LINEAR"); interp(o, "rotation_euler", "LINEAR")
    desk_groups[f"{x},{r}"] = [o.name for o in grp]
report["desks_turned"] = {k: len(v) for k, v in desk_groups.items()}

# fan: spins (1.6 rev/s), stops in the freeze, spins again
FZ = json.loads(scene["freezes"])
cla_fz = next(z for z in FZ if z[2] == "Classroom")
spin = bpy.data.objects["V4_CeilingFan_Spin"]
clear_keys(spin, {"rotation_euler"})
w = 2 * math.pi * 1.6 / FPS
a_fz = w * (cla_fz[0] - 1)
for f, a in ((1, 0.0), (cla_fz[0], a_fz), (cla_fz[1], a_fz), (cla_fz[1] + 900, a_fz + w * 900)):
    key_tf(spin, f, rz=a)
interp(spin, "rotation_euler", "LINEAR")

# glasses: off Ma'am's face into Buzz's hand, onto the standing skeleton, then the seated one
tg = bpy.data.objects["Teacher_Glasses"]
f_take, f_put, f_seat = F(T("w10:glasses+0.2")), F(T("w10:skeleton")), F(T("w11:chair"))
clear_keys(tg, {"scale"})
base_tg = tuple(tg.scale) if max(tg.scale) > 0 else (1, 1, 1)
tg.scale = base_tg; tg.keyframe_insert("scale", frame=1)
tg.scale = (0, 0, 0); tg.keyframe_insert("scale", frame=f_take)
interp(tg, "scale", "CONSTANT")
scene.frame_set(f_take - 1)
gw = tg.matrix_world.copy()
# Buzz's copy: the same white cat-eye sunglasses (v4_sunglasses.py) built at the origin, held at his right hand with the
# lenses turned to the camera (tg.data now sits up on her head in her local space, so it can't be reused here)
import bmesh as _bmh
_ns = {}; exec(open(os.path.join(S, "v4_sunglasses.py"), encoding="utf-8").read(), _ns)
_gb = _bmh.new(); _ns["sunglasses_bm"](_gb, width=0.34)
_gme = bpy.data.meshes.new("FX_GlassesHand"); _gb.to_mesh(_gme); _gb.free()
for _mn in ("MAT_Teacher_Glasses", "MAT_Teacher_Lens"):
    _gme.materials.append(bpy.data.materials.get(_mn) or bpy.data.materials.new(_mn))
gN = bpy.data.objects.new("FX_GlassesHand", _gme); FX.objects.link(gN)
hw = hand_world("Narrator", f_take)
_cp = scene.camera.matrix_world.translation
_d = Vector((_cp.x - hw.x, _cp.y - hw.y, 0.0)).normalized()
_rg = bpy.data.objects["RIG_Narrator"]; _pb = _rg.pose.bones["Hand.R"]
_dir = ((_rg.matrix_world @ _pb.tail) - (_rg.matrix_world @ _pb.head)).normalized()   # past the fist, clear of his face
parent_to_bone(gN, "Narrator", "Hand.R", f_take, Matrix.Translation(hw + _dir * 0.13) @ _d.to_track_quat("Y", "Z").to_matrix().to_4x4())
vis(gN, [(f_take, f_put)], base=tuple(gN.scale))
sk, sks = bpy.data.objects["V4_Skeleton"], bpy.data.objects["V4_Skeleton_Seated"]
# glasses relative to Ma'am's head frame (head centre, body yaw, head size) -> the same offset on the R6 skull
th = bpy.data.objects["Teacher_Head"]
trig = bpy.data.objects["RIG_Teacher"]
scene.frame_set(f_take - 1)
_hw = [th.matrix_world @ Vector(c) for c in th.bound_box]
_hc = sum(_hw, Vector()) / 8
_hsz = max((max(v.x for v in _hw) - min(v.x for v in _hw)), (max(v.y for v in _hw) - min(v.y for v in _hw)))
_yaw = Matrix.Rotation(trig.matrix_world.to_euler().z, 4, "Z")
H_t = Matrix.Translation(_hc) @ _yaw @ Matrix.Scale(_hsz, 4)
REL = H_t.inverted() @ gw
# the skull's glasses: built here, round red frames like Ma'am's, in the skull's own frame (front = +Y), so they
# sit right whatever the teacher mesh's bone-parented axes are (reusing her mesh left them sideways).
import bmesh as _bm


def skull_glasses(name, parent):
    """Ma'am's white cat-eye sunglasses (same builder as her head copy, v4_sunglasses.py) sized for the skull."""
    ns = {}
    exec(open(os.path.join(S, "v4_sunglasses.py"), encoding="utf-8").read(), ns)
    bm = _bm.new()
    ns["sunglasses_bm"](bm, width=0.27)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for mn, col in (("MAT_Teacher_Glasses", (0.90, 0.90, 0.89, 1)), ("MAT_Teacher_Lens", (0.015, 0.015, 0.018, 1))):
        m = bpy.data.materials.get(mn)
        if m is None:
            m = bpy.data.materials.new(mn); m.diffuse_color = col
        me.materials.append(m)
    g = bpy.data.objects.new(name, me); FX.objects.link(g)
    g.parent = parent; g.matrix_parent_inverse = Matrix.Identity(4)
    g.location = (0.0, 0.1175 + 0.012, 1.0)
    return g


for skel, nm, win in ((sk, "FX_GlassesSkel", (f_put, f_seat)), (sks, "FX_GlassesSkelSeated", (f_seat, None))):
    g = skull_glasses(nm, skel)
    vis(g, [win], base=(1, 1, 1))

# skeleton dragged behind Buzz to the chair, then swapped for the seated one
nar = bpy.data.objects["RIG_Narrator"]
clear_keys(sk, {"location", "rotation_euler"})
p_home = sk.location.copy()
f_drag0, f_drag1 = F(T("L11")), f_seat
key_tf(sk, 1, loc=p_home, rz=math.radians(90)); key_tf(sk, f_drag0, loc=p_home, rz=math.radians(90))
for f in range(f_drag0 + 2, f_drag1 + 1, 2):
    scene.frame_set(f)
    np_ = nar.matrix_world.translation
    tgt = Vector((np_.x + 0.62, np_.y + 0.05, 0.0)) if f < f_drag1 - 4 else Vector((196.3, 2.7, 0.0))
    key_tf(sk, f, loc=tgt, rz=math.radians(90))
vis(sk, [(1, f_seat)], base=(1, 1, 1))
vis(sks, [(f_seat, None)], base=(1, 1, 1))
report["glasses"] = {"take": f_take, "on_skeleton": f_put, "seated": f_seat}

# chalk: drops from Ma'am's fingers to the floor and bounces (shot 11-13)
f_drop = F(T("w17:dropped"))
ch = copy_tree("V4_Chalk", "FX_ChalkDrop")
h0 = hand_world("Teacher", f_drop)
ch.location = h0
end_f = f_drop + 10
for f, p in ((f_drop, h0), (f_drop + 7, Vector((h0.x + 0.05, h0.y - 0.08, 0.01))), (f_drop + 9, Vector((h0.x + 0.07, h0.y - 0.12, 0.05))),
             (end_f + 1, Vector((h0.x + 0.09, h0.y - 0.15, 0.01)))):
    key_tf(ch, f, loc=p)
key_tf(ch, f_drop, rot=(0, 0, 0)); key_tf(ch, end_f + 1, rot=(math.radians(90), 0, math.radians(40)))
vis(ch, [(f_drop, shot_range(13)[1] + 1)])

# ======================================================================== BUS
bus = bpy.data.objects["V4_SchoolBus"]
clear_keys(bus, {"location"})
x0 = 101.0
GO, DUR, DIST = T("L30"), 6.0, 34.0
key_tf(bus, 1, loc=(x0, -3.4, 0.0))
for i in range(0, 25):
    t = GO + DUR * i / 24
    u = (t - GO) / DUR
    key_tf(bus, F(t), loc=(x0 + DIST * u * u, -3.4, 0.0))
interp(bus, "location", "LINEAR")
report["bus"] = {"go": F(GO), "gone": F(GO + DUR)}

# ======================================================================== FIELD
BALL = Vector((300.0, -42.0, 0.0))
f19 = shot_range(19)[0]
f_swap, f_kick, f_splat = F(T("w35:swapped")), F(T("w38:kicked")), F(T("w39:splat"))
ball = copy_tree("AST_Foo_ball", "FX_Ball")
ball.location = BALL
vis(ball, [(f19, f_swap)])
mel = copy_tree("V4_Watermelon", "FX_Melon")
key_tf(mel, 1, loc=BALL)
key_tf(mel, f_kick, loc=BALL)
coach_chest = Vector((300.0, -43.3, 0.95))
n_air = max(2, f_splat - f_kick)
for i in range(1, n_air + 1):
    u = i / n_air
    p = BALL.lerp(coach_chest, u); p.z += 0.55 * math.sin(math.pi * u) * (1 - u * 0.4)
    key_tf(mel, f_kick + i, loc=p)
    key_tf(mel, f_kick + i, rot=(u * 6.0, u * 2.0, 0))
interp(mel, "location", "LINEAR")
vis(mel, [(f_swap, f_splat)])
# Coach goes red from head to shoes: a mix on every Coach material, factor driven by RIG_Coach["splat"]
rc = bpy.data.objects["RIG_Coach"]
rc["splat"] = 0.0
ui = rc.id_properties_ui("splat"); ui.update(min=0.0, max=1.0)
clear_keys(rc, {'["splat"]'})
for f, v in ((1, 0.0), (f_splat - 1, 0.0), (f_splat + 1, 0.85), (f_splat + 40, 0.75)):
    rc["splat"] = v; rc.keyframe_insert('["splat"]', frame=f)
interp(rc, '["splat"]', "CONSTANT")
# Coach's materials: shared ones (MAT_V2_*: shoe tread on 14 objects, chrome) get Coach-only copies first,
# then a V4_SplatMix (red) with its Factor KEYED (a driver on the node tree stayed is_valid=False in 5.2).
for o in bpy.data.collections["CHR_Coach"].all_objects:
    if o.type != "MESH":
        continue
    for sl in o.material_slots:
        m = sl.material
        if m and not m.name.startswith("MAT_Coach") and m.users > 1:
            cpn = m.name.replace("MAT_V2_", "MAT_Coach_V2_") if m.name.startswith("MAT_V2_") else "MAT_Coach_" + m.name
            sl.material = bpy.data.materials.get(cpn) or m.copy()
            sl.material.name = cpn
coach_mats = {s.material for o in bpy.data.collections["CHR_Coach"].all_objects if o.type == "MESH"
              for s in o.material_slots if s.material}
tinted = 0
for m in coach_mats:
    nt = m.node_tree
    mix = nt.nodes.get("V4_SplatMix")
    if mix is None:
        b = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if b is None:
            continue
        inp = b.inputs["Base Color"]
        mix = nt.nodes.new("ShaderNodeMix"); mix.name = "V4_SplatMix"; mix.data_type = "RGBA"; mix.blend_type = "MIX"
        if inp.is_linked:
            nt.links.new(inp.links[0].from_socket, mix.inputs["A"])
        else:
            mix.inputs["A"].default_value = inp.default_value
        mix.inputs["B"].default_value = (0.75, 0.03, 0.06, 1.0)
        nt.links.new(mix.outputs["Result"], inp)
    if m.name == "MAT_Coach":            # QA: the skin/face material multiplies, so his face lines stay readable
        mix.blend_type = "MULTIPLY"; mix.inputs["B"].default_value = (1.0, 0.13, 0.13, 1.0)
    fac = mix.inputs["Factor"]
    fac.driver_remove("default_value")
    for f, v in ((1, 0.0), (f_splat - 1, 0.0), (f_splat + 1, 0.85), (f_splat + 40, 0.75)):
        fac.default_value = v; fac.keyframe_insert("default_value", frame=f)
    tinted += 1
# seeds burst out of the whistle
f_seeds = F(T("w41:seeds"))
whistle = bpy.data.objects["Coach_Whistle"]
scene.frame_set(f_seeds)
wp = whistle.matrix_world.translation.copy()
seed_m = bpy.data.materials.get("M_V4_Seed") or bpy.data.materials.new("M_V4_Seed")
seed_m.diffuse_color = (0.02, 0.015, 0.01, 1.0)
seeds = []
for i in range(14):
    me = bpy.data.meshes.new(f"FX_Seed{i:02d}")
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=5, radius=0.012); bm.to_mesh(me); bm.free()
    me.materials.append(seed_m)
    o = bpy.data.objects.new(f"FX_Seed{i:02d}", me); FX.objects.link(o)
    o.scale = (1.0, 0.7, 1.4)
    d = Vector((rnd.uniform(-0.6, 0.6), rnd.uniform(0.6, 1.3), rnd.uniform(0.1, 0.8)))
    for k in range(0, 13, 2):
        t = k / FPS
        p = wp + d * t * 2.2; p.z -= 4.9 * t * t
        key_tf(o, f_seeds + k, loc=p)
    vis(o, [(f_seeds, f_seeds + 14)], base=(1.0, 0.7, 1.4))
    seeds.append(o.name)
report["field"] = {"swap": f_swap, "kick": f_kick, "splat": f_splat, "coach_mats_tinted": tinted, "seeds": len(seeds)}

# ======================================================================== MALL
mqs = sorted([o for o in bpy.data.objects if o.name.startswith("V4_Mannequin_")], key=lambda o: o.name)
m0, m1 = T("L46"), T("E48") - 0.15
for i, o in enumerate(mqs):
    clear_keys(o, {"location", "rotation_euler"})
    home, hrz = Vector(o["home_loc"]), math.radians(o["home_rz"])
    circ, crz = Vector(o["circle_loc"]), math.radians(o["circle_rz"])
    fm = F(m0 + (m1 - m0) * (i / max(1, len(mqs) - 1)))
    key_tf(o, 1, loc=home, rz=hrz); key_tf(o, fm, loc=home, rz=hrz)
    key_tf(o, fm + 3, loc=circ, rz=crz)
    interp(o, "location", "LINEAR"); interp(o, "rotation_euler", "LINEAR")
# the mall man's shoes stay on the floor when he jumps
f_jump = F(T("w52:jumped"))
shoes = []
for side in ("L", "R"):
    so = bpy.data.objects[f"MallMan_Shoe_{side}"]
    scene.frame_set(f_jump - 1)
    mw = so.matrix_world.copy()
    c = bpy.data.objects.new(f"FX_MallManShoe_{side}", so.data); FX.objects.link(c)
    c.matrix_world = mw
    vis(c, [(f_jump, shot_range(27)[1] + 1)], base=tuple(c.scale))
    clear_keys(so, {"scale"})
    bs = tuple(so.scale)
    so.scale = bs; so.keyframe_insert("scale", frame=1)
    so.scale = (0, 0, 0); so.keyframe_insert("scale", frame=f_jump)
    interp(so, "scale", "CONSTANT")
    shoes.append(c.name)
report["mall"] = {"mannequins": len(mqs), "montage": (F(m0), F(m1) + 3), "shoes": shoes}

# ======================================================================== BEDROOM
hinge = bpy.data.objects["V4_Door_Hinge"]
clear_keys(hinge, {"rotation_euler"})
OPEN, HALF = math.radians(80), math.radians(68)   # frozen mid-pull: still open enough to see Mom
f29 = shot_range(29)[0]
for f, a in ((1, 0.0), (f29, OPEN), (F(T("E55")), OPEN), (F(T("L56")), HALF), (F(T("L60+0.05")), HALF), (F(T("L60+0.3")), 0.0),
             (F(T("w61:opened")), 0.0), (F(T("w61:door")), math.radians(85))):
    key_tf(hinge, f, rz=a)
interp(hinge, "rotation_euler", "LINEAR")
c0, c1 = T("L57") + 0.1, T("E59") - 0.1
mess = [o for o in bpy.data.collections["V4_Bedroom_Mess"].all_objects if o.parent and o.type == "MESH"]
clean = [o for o in bpy.data.collections["V4_Bedroom_Clean"].all_objects if o.parent and o.type == "MESH"]
for x in list(bpy.data.collections["V4_Bedroom_Clean"].all_objects) + list(bpy.data.collections["V4_Bedroom_Mess"].all_objects):
    x.hide_render = False; x.hide_viewport = False
for i, o in enumerate(mess):
    fo = F(c0 + (c1 - c0) * i / max(1, len(mess) - 1))
    vis(o, [(1, fo)], base=tuple(o.scale) if max(o.scale) > 0 else (1, 1, 1))
for i, o in enumerate(clean):
    fo = F(c0 + (c1 - c0) * i / max(1, len(clean) - 1)) + 1
    vis(o, [(fo, None)], base=tuple(o.scale) if max(o.scale) > 0 else (1, 1, 1))


def clock_hands(center_obj_name, radius=0.4):
    c = bpy.data.objects[center_obj_name].matrix_world.translation
    hands = {}
    for o in bpy.data.objects:
        if o.name.startswith("wall_clock_") and (o.matrix_world.translation - c).length < radius:
            kind = "second" if "second" in o.name else "minute" if "minute" in o.name else "hours" if "hours" in o.name else None
            if kind:
                hands[kind] = o
    return hands


def hand_axis(o, normal):
    m = o.matrix_world.to_3x3().normalized()
    dots = [abs(m.col[i].dot(normal)) for i in range(3)]
    i = max(range(3), key=lambda k: dots[k])
    return i, (1 if m.col[i].dot(normal) > 0 else -1)


def spin_hand(o, normal, keys):
    """keys: [(frame, clockwise angle in rad from now)]"""
    i, sgn = hand_axis(o, normal)
    clear_keys(o, {"rotation_euler"})
    base = o.rotation_euler[i]
    for f, a in keys:
        r = list(o.rotation_euler); r[i] = base - sgn * a; o.rotation_euler = r
        o.keyframe_insert("rotation_euler", index=i, frame=f)
    interp(o, "rotation_euler", "LINEAR")


lv = clock_hands("AST_Liv_clock")
f30a, f30b = F(T("L57")), F(T("E59"))
if "minute" in lv:
    spin_hand(lv["minute"], Vector((0, 1, 0)), [(f30a, 0.0), (f30b, 3 * 2 * math.pi)])
if "hours" in lv:
    spin_hand(lv["hours"], Vector((0, 1, 0)), [(f30a, 0.0), (f30b, math.radians(90))])
if "second" in lv:
    spin_hand(lv["second"], Vector((0, 1, 0)), [(f30a, 0.0), (f30b, 180 * 2 * math.pi)])
report["bedroom"] = {"mess": len(mess), "clean": len(clean), "clock_hands": sorted(lv)}

# ======================================================================== KITCHEN
kc = clock_hands("AST_K_clock")
k_fz = next(z for z in FZ if z[2] == "Kitchen")
if "second" in kc:
    step = 2 * math.pi / 60
    keys = []
    f32 = shot_range(32)[0]
    f_end = F_LAST
    a = 0.0
    f = f32
    while f < f_end:
        if k_fz[0] <= f < k_fz[1]:
            keys.append((f, a)); f = k_fz[1]; continue
        keys.append((f, a)); keys.append((f + 2, a + step)); a += step; f += FPS
    spin_hand(kc["second"], Vector((0, -1, 0)), keys)
    interp(kc["second"], "rotation_euler", "CONSTANT")
lc = bpy.data.objects["V4_LastCookie"]
vis(lc, [(1, F(T("w78:cookie")))], base=(1, 1, 1))
report["kitchen"] = {"clock_hands": sorted(kc), "cookie_gone": F(T("w78:cookie"))}

scene.frame_set(1)
bpy.ops.wm.save_mainfile()
result = report
