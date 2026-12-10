"""Video 4 freeze / unfreeze FX ("I hiccup and the whole world freezes") + a few physical-gag accents.
Six freezes, six different looks (shape language, colour, motion), each with its own anticipation and its own unfreeze:
 #1 Classroom  "froze"  frost creeps in from the frame edges -> cold-blue world, dust specks hang mid-air;
               unfreeze "Everything started moving": the blue cracks into shards that fall out of frame, dust falls again
 #2 Bus stop   "Hic."   rings suck into Buzz's chest -> white flash + 3 rings fly out, world grey-green;
               unfreeze "Hic.": the rings collapse back into him and the tint pops off
 #3 Field      "Hic."   dust swirls at his feet -> one slow ground shockwave across the grass, sky dims;
               unfreeze "Hic.": the wave rolls back in to his feet, light returns
 #4 Mall       "Hic."   a clock winds up over the frame -> hands whip round and stop, warm amber hush;
               unfreeze "Hic.": hands spin backwards and the clock shatters into flying ticks
 #5 Bedroom    "Hic."   sepia vignette creeps in -> old-film sepia with flickering scratches;
               unfreeze "Hic.": the sepia wipes off sideways like a slide
 #6 Dinner     "hiccuped" candle flickers harder -> purple bubble swells from Buzz through the room, flame + steam stop;
               unfreeze = Grandma's "Hic.": the purple sucks back into Grandma with gold sparkles, steam + flame resume
Gags: SH12 Max's scream (shout lines + the windows shake), SH22 "SPLAT!" + juice drops, SH27 jump streaks,
SH36 Grandma's wink twinkle.
All FX in FX_POWER as PFX_<id>_<part>; world space or parented to Dolly_Camera (HUD cards inside the clip range);
shown/hidden with scale keys only. Re-running rebuilds everything."""
# BUILD_TAG = v4-57-e
import json
import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

V4 = r"D:\Nexe\Roblox Video 5"
S = os.path.join(V4, "08_short", "scripts")
exec(open(os.path.join(S, "v4_timing.py"), encoding="utf-8").read())
sc = bpy.context.scene
rnd = random.Random(41)
CAM = bpy.data.objects["Dolly_Camera"]
W = lambda spec: F(T(spec))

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


# ---------------------------------------------------------------- extra helpers (alpha cards, HUD, rings)
def mat_a(name, hexcol, strength=1.0):
    """Emission over transparent with a keyable 'fade' (0 = invisible, 1 = solid)."""
    rgb = tuple(((int(hexcol[i:i + 2], 16) / 255) ** 2.2) for i in (0, 2, 4))
    m = bpy.data.materials.new("M_PFX_A_" + name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rgb, 1); em.inputs["Strength"].default_value = strength
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader")
    fd = nt.nodes.new("ShaderNodeValue"); fd.name = "fade"; fd.outputs[0].default_value = 0.0
    nt.links.new(fd.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs["Surface"])
    m.surface_render_method = "BLENDED"; m.use_backface_culling = False
    m.diffuse_color = (*rgb, 0.3)
    return m


def key_fade(m, keys):
    v = m.node_tree.nodes["fade"].outputs[0]
    for f, a in keys:
        v.default_value = a; v.keyframe_insert("default_value", frame=f)


def plane_bm(sx, sy):
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    bmesh.ops.scale(bm, vec=(sx, sy, 1), verts=bm.verts); return bm


def ring_bm(r_in, r_out, seg=48, rx=1.0):
    bm = bmesh.new(); vi, vo = [], []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        vi.append(bm.verts.new((r_in * math.cos(a) * rx, r_in * math.sin(a), 0)))
        vo.append(bm.verts.new((r_out * math.cos(a) * rx, r_out * math.sin(a), 0)))
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((vi[i], vi[j], vo[j], vo[i]))
    return bm


def frame_half(f, d):
    """half width / height of the camera view at distance d (portrait 9:16, sensor fit to height)."""
    sc.frame_set(f)
    hh = d * (CAM.data.sensor_width / 2) / CAM.data.lens
    return hh * 9 / 16, hh


def hud(name, bm, m, d, xy=(0, 0)):
    o = obj(name, bm, m)
    o.parent = CAM; o.matrix_parent_inverse = Matrix.Identity(4)
    o.location = (xy[0], xy[1], -d)
    return o


def show(o, f_on, f_off, s=1.0):
    key_scale(o, [(f_on - 1, 0.0), (f_on, s), (f_off, s), (f_off + 1, 0.0)])


def tint_card(name, hexcol, f_in, f_full, f_out0, f_out1, alpha, strength=1.0, d=0.05):
    m = mat_a(name, hexcol, strength)
    o = hud(f"PFX_{name}", plane_bm(1.0, 1.0), m, d)
    show(o, f_in, f_out1)
    key_fade(m, [(f_in, 0.0), (f_full, alpha), (f_out0, alpha), (f_out1, 0.0)])
    return o, m



def soft_ring(name, m, d, n=6, step=0.11, rx=0.62):
    """A soft-edged vignette: n stacked rings (inner radius 1 .. 1+n*step) under one HUD empty (key the empty)."""
    root = bpy.data.objects.new(name, None); col.objects.link(root)
    root.parent = CAM; root.matrix_parent_inverse = Matrix.Identity(4)
    root.location = (0, 0, -d); root.scale = (0, 0, 0)
    for i in range(n):
        o = obj(f"{name}_{i}", ring_bm(1.0 + i * step, 6.0, 64, rx=rx), m)
        o.parent = root; o.location = (0, 0, i * 0.0004); o.scale = (1, 1, 1)
    return root


def head_c(who, f):
    c, top = head(who, f)
    return c


def ground_z(p):
    dg = bpy.context.evaluated_depsgraph_get()
    hit, loc, nrm, idx, ob, mtx = sc.ray_cast(dg, p + Vector((0.6, 0.6, 1.5)), Vector((0, 0, -1)))
    return loc.z if hit else 0.0


def toward_cam(p, f, k):
    cm = cam_at(f)
    return p + (cm.translation - p).normalized() * k


# ================================================================ #1 CLASSROOM: frost -> cold blue + hanging dust; shards
FA, FB = W("w1:froze"), W("L13")
ant = W("w1:world")
w_, h_ = frame_half(FA, 0.06)
frost_m = mat_a("frost", "CFEFFF", 1.4)
frost = soft_ring("PFX_C1_Frost", frost_m, 0.06)
r_start, r_end = h_ * 1.25, h_ * 0.45
key_scale(frost, [(ant - 1, 0.0), (ant, r_start), (FA, r_end), (FA + 5, h_ * 1.4), (FA + 6, 0.0)])
key_fade(frost_m, [(ant, 0.0), (FA - 2, 0.22), (FA, 0.26), (FA + 5, 0.0)])
blue, blue_m = tint_card("C1_Blue", "2F7BFF", FA, FA + 4, FB - 2, FB - 1, 0.24, 1.0)
# shards on the unfreeze: the blue cracks and falls out of the frame
w9, h9 = frame_half(FB, 0.05)
nx, ny = 3, 5
sh_m = mat_a("shard", "2F7BFF", 1.0)
key_fade(sh_m, [(FB, 0.24), (FB + 14, 0.0)])
for i in range(nx):
    for j in range(ny):
        cx = -w9 + (i + 0.5) * 2 * w9 / nx; cy = -h9 + (j + 0.5) * 2 * h9 / ny
        bm = bmesh.new()
        sw, shh = w9 / nx * 1.04, h9 / ny * 1.04
        pts = [(-sw, -shh), (sw * rnd.uniform(0.6, 1), -shh), (sw, shh * rnd.uniform(0.3, 1)), (-sw * rnd.uniform(0.2, 1), shh)]
        bm.faces.new([bm.verts.new((x, y, 0)) for x, y in pts])
        o = hud(f"PFX_C1_Shard{i}{j}", bm, sh_m, 0.05, (cx, cy))
        vx, vy = cx * rnd.uniform(1.5, 3), rnd.uniform(0.0, 0.02)
        for k, f in enumerate(range(FB, FB + 15, 2)):
            t = (f - FB) / FPS
            o.location = (cx + vx * t, cy + vy * t - 0.35 * t * t, -0.05)
            o.rotation_euler = (0, 0, (i - 1 + j * 0.3) * t * 3)
            o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
        show(o, FB, FB + 14)
# dust specks in the classroom air: drift down, hang during the freeze, then fall again
dust_m = mat("E8F4FF", 2.5)
for i in range(36):
    p0 = Vector((rnd.uniform(196.5, 203.8), rnd.uniform(-4.2, 4.6), rnd.uniform(0.9, 2.7)))
    o = obj(f"PFX_C1_Dust{i:02d}", sph_bm(0.011, 8), dust_m)
    v = Vector((rnd.uniform(-0.02, 0.02), rnd.uniform(-0.02, 0.02), -rnd.uniform(0.04, 0.09)))
    for f in list(range(1, FA + 1, 6)) + [FA]:
        o.location = p0 + v * ((f - FA) / FPS); o.keyframe_insert("location", frame=f)
    o.location = p0; o.keyframe_insert("location", frame=FB)
    for f in range(FB, FB + 121, 6):
        t = (f - FB) / FPS
        o.location = p0 + v * t * 1.6; o.keyframe_insert("location", frame=f)
    show(o, 1, FB + 120)
rep["#1 classroom"] = {"anticipation": ant, "freeze": FA, "unfreeze": FB}

# ================================================================ #2 BUS STOP: rings in -> flash + rings out, grey-green
FA, FB = W("L25"), W("L29")
hit = W("E25")
chest = head_c("Narrator", FA) - Vector((0, 0, 0.32))
ring_m = mat("F4FFE8", 3.0)
for k in range(3):
    o = obj(f"PFX_B2_RingIn{k}", ring_bm(0.92, 1.0, 48), ring_m)
    o.location = chest; face(o, FA)
    key_scale(o, [(FA - 1, 0.0), (FA, 0.9 - k * 0.2), (hit, 0.05)])
    o2 = obj(f"PFX_B2_RingOut{k}", ring_bm(0.95, 1.0, 64), ring_m)
    o2.location = chest; face(o2, hit)
    key_scale(o2, [(hit + k * 3 - 1, 0.0), (hit + k * 3, 0.1), (hit + k * 3 + 14, 3.2 + k), (hit + k * 3 + 15, 0.0)])
fl, fl_m = tint_card("B2_Flash", "FFFFFF", hit, hit, hit + 1, hit + 6, 0.8, 2.0, d=0.045)
gg, gg_m = tint_card("B2_GreyGreen", "7F9A7A", hit, hit + 3, FB + 3, FB + 4, 0.34, 0.9)
# unfreeze: rings collapse back into him, then the tint pops off
chest2 = head_c("Narrator", FB) - Vector((0, 0, 0.32))
for k in range(2):
    o = obj(f"PFX_B2_RingBack{k}", ring_bm(0.94, 1.0, 64), ring_m)
    o.location = chest2; face(o, FB)
    key_scale(o, [(FB - 1, 0.0), (FB + k * 2, 3.0 - k), (FB + 4 + k * 2, 0.08)])
rep["#2 bus"] = {"freeze": hit, "unfreeze": FB + 4}

# ================================================================ #3 FIELD: dust swirl -> ground shockwave, sky dims
FA, FB = W("L34"), W("L37")
hit = W("E34")
feet = head_c("Narrator", FA)
gz = ground_z(feet)
feet = Vector((feet.x, feet.y, gz + 0.03))
dm = mat("D9C9A0", 1.6)
for i in range(10):                                        # anticipation: dust swirls round his feet
    o = obj(f"PFX_F3_Swirl{i}", sph_bm(0.035, 8), dm)
    a0 = 2 * math.pi * i / 10
    for f in range(FA, hit + 1):
        u = (f - FA) / max(1, hit - FA)
        a = a0 + u * 5
        r = 0.55 - 0.35 * u
        o.location = feet + Vector((r * math.cos(a), r * math.sin(a), 0.05 + 0.25 * u)); o.keyframe_insert("location", frame=f)
    show(o, FA, hit)
wave_m = mat_a("wave", "EFFFE0", 2.2)
wave = obj("PFX_F3_Wave", ring_bm(0.9, 1.0, 96), wave_m)
wave.location = feet
key_scale(wave, [(hit - 1, 0.0), (hit, 0.3), (hit + 26, 16.0), (hit + 27, 0.0)])
key_fade(wave_m, [(hit, 0.95), (hit + 18, 0.7), (hit + 26, 0.0)])
dim, dim_m = tint_card("F3_Dim", "0A2430", hit + 4, hit + 16, FB + 6, FB + 12, 0.38, 0.6)
feet2 = head_c("Narrator", FB); feet2 = Vector((feet2.x, feet2.y, ground_z(feet2) + 0.03))
back_m = mat_a("waveback", "FFF6C8", 2.2)
back = obj("PFX_F3_WaveBack", ring_bm(0.85, 1.0, 96), back_m)
back.location = feet2
key_scale(back, [(FB - 1, 0.0), (FB, 14.0), (FB + 12, 0.2), (FB + 13, 0.0)])
key_fade(back_m, [(FB, 0.0), (FB + 4, 0.9), (FB + 12, 0.9)])
rep["#3 field"] = {"anticipation": FA, "freeze": hit, "unfreeze": FB}

# ================================================================ #4 MALL: clock winds up -> hands whip and stop; shatter back
FA, FB = W("L45"), W("L49")
hit = W("E45")
d = 0.3
w_, h_ = frame_half(FA, d)
R = w_ * 0.82
cm_ = mat_a("clock", "FFD36B", 2.6)
key_fade(cm_, [(FA, 0.0), (FA + 3, 0.9), (hit + 26, 0.9), (hit + 40, 0.0), (FB, 0.0), (FB + 1, 0.9), (FB + 16, 0.0)])
rim = hud("PFX_M4_Rim", ring_bm(R * 0.94, R, 72), cm_, d, (0, h_ * 0.12))
show(rim, FA, hit + 40)
ticks = []
for i in range(12):
    a = 2 * math.pi * i / 12
    bm = plane_bm(R * 0.035, R * 0.14)
    o = hud(f"PFX_M4_Tick{i:02d}", bm, cm_, d, (0.82 * R * math.sin(a), h_ * 0.12 + 0.82 * R * math.cos(a)))
    o.rotation_euler = (0, 0, -a)
    o.keyframe_insert("rotation_euler", frame=FA)
    key_scale(o, [(FA - 1, 0.0), (FA, 1.0), (hit + 40, 1.0), (hit + 41, 0.0), (FB - 1, 0.0), (FB, 1.0), (FB + 16, 0.0)])
    ticks.append((o, a))
for nm, ln, wd, turns in (("Min", 0.78, 0.05, 2.0), ("Hr", 0.5, 0.075, 0.5)):
    bm = plane_bm(R * wd, R * ln); bmesh.ops.translate(bm, vec=(0, R * ln / 2, 0), verts=bm.verts)
    o = hud(f"PFX_M4_{nm}", bm, cm_, d, (0, h_ * 0.12))
    ang = [(FA, 0.0), (hit, -0.4 * turns), (hit + 3, 0.3 * turns), (hit + 14, 2 * math.pi * turns), (hit + 16, 2 * math.pi * turns - 0.1)]
    ang += [(FB, 2 * math.pi * turns - 0.1), (FB + 10, -1.5 * math.pi * turns)]
    for f, v in ang:                                         # wind-up (anticipation) -> whip -> overshoot stop
        o.rotation_euler = (0, 0, -v); o.keyframe_insert("rotation_euler", frame=f)
    key_scale(o, [(FA - 1, 0.0), (FA, 1.0), (hit + 40, 1.0), (hit + 41, 0.0), (FB - 1, 0.0), (FB, 1.0), (FB + 10, 1.0), (FB + 11, 0.0)])
rim2 = hud("PFX_M4_Rim2", ring_bm(R * 0.94, R, 72), cm_, d, (0, h_ * 0.12))
show(rim2, FB, FB + 8)
for o, a in ticks:                                           # unfreeze: the ticks fly out of the frame
    x0, y0 = 0.82 * R * math.sin(a), h_ * 0.12 + 0.82 * R * math.cos(a)
    o.location = (x0, y0, -d); o.keyframe_insert("location", frame=FB + 8)
    o.location = (x0 * 3.2, y0 * 1.2 + (y0 - h_ * 0.12) * 2.2, -d); o.keyframe_insert("location", frame=FB + 16)
amb, amb_m = tint_card("M4_Amber", "C8862A", hit + 10, hit + 24, FB, FB + 6, 0.22, 0.9)
rep["#4 mall"] = {"anticipation": FA, "freeze": hit, "unfreeze": FB}

# ================================================================ #5 BEDROOM: sepia vignette -> old film; slide wipe
FA, FB = W("L56"), W("L60")
hit = W("E56") + 2
d = 0.06
w_, h_ = frame_half(FA, d)
vg_m = mat_a("sepiavig", "5A3A1A", 0.7)
vg = soft_ring("PFX_R5_Vignette", vg_m, d)
key_scale(vg, [(FA - 1, 0.0), (FA, h_ * 1.3), (hit, h_ * 0.7), (FB, h_ * 0.85), (FB + 6, h_ * 0.85), (FB + 7, 0.0)])
key_fade(vg_m, [(FA, 0.0), (hit, 0.2), (hit + 8, 0.12), (FB, 0.12)])
sep, sep_m = tint_card("R5_Sepia", "B07A3E", hit - 2, hit + 3, FB + 5, FB + 6, 0.33, 0.9, d=0.05)
w5, h5 = frame_half(FB, 0.05)
for f, x in ((FB, 0.0), (FB + 6, -w5 * 2.4)):               # unfreeze: the sepia slides off like a slide
    sep.location = (x, 0, -0.05); sep.keyframe_insert("location", frame=f)
    vg.location = (x, 0, -d); vg.keyframe_insert("location", frame=f)
scr_m = mat_a("scratch", "F2E3C0", 1.2)
key_fade(scr_m, [(hit, 0.5), (FB, 0.5), (FB + 1, 0.0)])
for i in range(4):                                           # flickering film scratches
    o = hud(f"PFX_R5_Scratch{i}", plane_bm(w_ * 0.012, h_ * 2.2), scr_m, d * 0.98, (0, 0))
    keys = [(hit - 1, 0.0)]
    f = hit + rnd.randint(0, 8)
    while f < FB - 3:
        o.location = (rnd.uniform(-w_ * 0.9, w_ * 0.9), 0, -d * 0.98); o.keyframe_insert("location", frame=f)
        keys += [(f, 1.0), (f + 2, 1.0), (f + 3, 0.0)]
        f += rnd.randint(7, 15)
    key_scale(o, keys + [(FB, 0.0)])
rep["#5 bedroom"] = {"anticipation": FA, "freeze": hit, "unfreeze": FB}

# ================================================================ #6 DINNER: flame flicker -> purple bubble; Grandma pulls it back
FA, FB = W("w65:hiccuped"), W("L79")
frz = W("w65:hiccuped+0.25")
SHIFT = FB - frz


def te(f):                                                    # effective time: stops during the freeze
    return f if f < frz else (frz if f < FB else f - SHIFT)


flame = bpy.data.objects["V4_Candle_Flame"]
fl_base = flame.scale.copy()
light = bpy.data.objects["V4_CandleLight"].data
li_base = light.energy
if flame.animation_data:
    flame.animation_data_clear()
if light.animation_data:
    light.animation_data_clear()
for f in range(2925, 3601, 2):
    t = te(f)
    amp = 0.12 + (0.25 if FA - 12 <= f < frz else 0.0)           # anticipation: it flickers harder before the freeze
    s = 1 + amp * math.sin(t * 1.7) * math.sin(t * 0.63 + 1)
    flame.scale = (fl_base.x * (2 - s), fl_base.y * (2 - s), fl_base.z * s); flame.keyframe_insert("scale", frame=f)
    light.energy = li_base * (0.85 + 0.15 * s); light.keyframe_insert("energy", frame=f)
steam_m = mat_a("steam", "FFFFFF", 1.2)
key_fade(steam_m, [(2925, 0.45)])
for b in ("Grandma", "Mom", "Narrator"):
    bw = bpy.data.objects[f"V4_SoupBowl_{b}"].matrix_world.translation
    for i in range(4):
        o = obj(f"PFX_D6_Steam_{b}{i}", sph_bm(0.028, 10), steam_m)
        ph = i * 11
        o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=2924)
        for f in range(2925, 3601, 2):
            u = ((te(f) + ph) % 44) / 44
            o.location = bw + Vector((0.03 * math.sin(u * 7 + i), 0.02 * math.cos(u * 5), 0.06 + 0.3 * u))
            o.keyframe_insert("location", frame=f)
            s = math.sin(u * math.pi)
            o.scale = (s, s, s); o.keyframe_insert("scale", frame=f)
hc = head_c("Narrator", frz)
bub_m = mat_a("bubble", "A23BFF", 1.4)
bub = obj("PFX_D6_Bubble", sph_bm(1.0, 32), bub_m)
bub.location = hc
key_scale(bub, [(frz - 1, 0.0), (frz, 0.05), (frz + 4, 0.6), (frz + 14, 6.0), (frz + 15, 0.0)])
key_fade(bub_m, [(frz, 0.7), (frz + 14, 0.25)])
pur, pur_m = tint_card("D6_Purple", "5B1A9A", frz + 8, frz + 14, FB + 2, FB + 10, 0.27, 1.0)
gc = head_c("Grandma", FB)
bub2_m = mat_a("bubble2", "A23BFF", 1.4)
bub2 = obj("PFX_D6_BubbleBack", sph_bm(1.0, 32), bub2_m)
bub2.location = gc
key_scale(bub2, [(FB - 1, 0.0), (FB, 5.0), (FB + 10, 0.06), (FB + 11, 0.0)])
key_fade(bub2_m, [(FB, 0.2), (FB + 10, 0.8)])
scatter("PFX_D6_Gold", lambda: star_bm(0.035, 0.015), "FFD54A", toward_cam(gc, FB + 10, 0.2), 7, FB + 10, 16, 1.0,
        spread_up=0.4, grav=-1.0)
rep["#6 dinner"] = {"anticipation": FA - 12, "freeze": frz, "unfreeze (Grandma)": FB}

# ================================================================ gags
# SH12 Max's scream: shout lines from his mouth + the windows shake
f0 = W("w18:screamed"); f1 = W("E18")
mc = toward_cam(head_c("Max", f0 + 3) + Vector((0, 0, 0.05)), f0 + 3, 0.3)
radial_lines("PFX_G12_Shout", mc, "FFE45C", f0, f1, n=12, r0=0.24, r1=0.62, length=0.16, width=0.016)
win = [o for o in bpy.data.objects if ("Window" in o.name) and 185 < o.matrix_world.translation.x < 215]
for o in win:
    if o.animation_data:
        o.animation_data_clear()
    base = o.location.copy()
    o.keyframe_insert("location", frame=f0 - 1)
    for f in range(f0, f1 + 1, 2):
        o.location = base + Vector((rnd.uniform(-0.012, 0.012), rnd.uniform(-0.025, 0.025), rnd.uniform(-0.015, 0.015)))
        o.keyframe_insert("location", frame=f)
    o.location = base; o.keyframe_insert("location", frame=f1 + 2)
rep["SH12 scream"] = {"frames": [f0, f1], "windows": len(win)}
# SH22 SPLAT
f0 = W("w39:splat")
cc, ctop = head("Coach", f0 + 1)
pop_text("PFX_G22_Splat", "SPLAT!", "FF2E3A", toward_cam(Vector((cc.x, cc.y, ctop + 0.3)), f0, 0.3), f0, f0 + 22, size=0.3, wobble=8)
scatter("PFX_G22_Juice", lambda: sph_bm(0.03, 8), "E8202E", toward_cam(cc, f0, 0.15), 14, f0, 18, 2.2, spread_up=0.8, grav=-6.0)
rep["SH22 splat"] = f0
# SH27 jump streaks under the mall man
f0 = W("w52:jumped"); f1 = W("w52:stayed")
for i in range(7):
    o = obj(f"PFX_G27_Streak{i}", streak_bm(0.5, 0.02), mat("FFFFFF", 3.0))
    mm = bpy.data.objects["RIG_MallMan"].matrix_world.translation if sc.frame_set(f0) is None else None
    p = Vector((mm.x + rnd.uniform(-0.35, 0.35), mm.y + rnd.uniform(-0.25, 0.25), 0))
    key_loc(o, [(f0, p + Vector((0, 0, 0.4))), (f1, p + Vector((0, 0, 1.4)))])
    key_scale(o, [(f0 + i % 3 - 1, 0.0), (f0 + i % 3, 1.0), (f1 - 3, 1.0), (f1, 0.0)])
rep["SH27 jump"] = [f0, f1]
# SH36 Grandma's wink twinkle
f0 = W("w83:winked")
gc, gtop = head("Grandma", f0 + 2)
cm = cam_at(f0 + 2)
rgt = (cm.to_3x3() @ Vector((1, 0, 0))).normalized()
tw = obj("PFX_G36_Twinkle", star_bm(0.07, 0.02, n=4), mat("FFF3A0", 4.0))
tw.location = toward_cam(gc + rgt * 0.11 + Vector((0, 0, 0.05)), f0 + 2, 0.22); face(tw, f0 + 2)
key_scale(tw, [(f0 - 1, 0.0), (f0 + 1, 0.3), (f0 + 4, 1.4), (f0 + 7, 0.9), (f0 + 12, 1.1), (f0 + 16, 0.0)])
for f, r in ((f0, 0.0), (f0 + 16, 1.6)):
    tw.rotation_euler.z = r; tw.keyframe_insert("rotation_euler", index=2, frame=f)
rep["SH36 wink"] = f0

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
