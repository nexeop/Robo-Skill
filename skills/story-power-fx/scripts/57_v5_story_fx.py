"""Video 5 story / power FX (story-power-fx skill). One look per moment, never repeated; anticipation before the hit.
SH02 splash: lava droplet crown | SH07 "popped like a cork": comic star burst + POP! | SH12 slip: sweat drops |
SH14 scream: sound-wave rings toward the bats | SH16 grab: gold glint star + light spike | SH19 "stuck": frost hexes
crawl over the ceiling from the pearl | SH20 burp: gas puffs + BURP! | SH20 "like two rockets": foot flames |
SH21 landing: dust puffs. All in FX_POWER as PFX_*, world space, scale/fade keys only. Re-runnable."""
# BUILD_TAG = v5-57-b
import math
import random

import bmesh
import bpy
from mathutils import Vector

exec(open(r"D:\Nexe\Roblox Video 5\08_short\scripts\v4_timing.py", encoding="utf-8").read())
sc = bpy.context.scene
col = bpy.data.collections.get("FX_POWER") or bpy.data.collections.new("FX_POWER")
if col.name not in sc.collection.children:
    sc.collection.children.link(col)
for o in list(col.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for m in [m for m in bpy.data.materials if m.name.startswith("M_PFX_")]:
    bpy.data.materials.remove(m)
VX = -1000.0
LOG = {}


def material(name, rgb, strength):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rgb, 1); em.inputs["Strength"].default_value = strength
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mix = nt.nodes.new("ShaderNodeMixShader")
    fade = nt.nodes.new("ShaderNodeValue"); fade.name = "fade"; fade.outputs[0].default_value = 1.0
    nt.links.new(fade.outputs[0], mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs["Surface"])
    m.surface_render_method = "BLENDED"; m.use_backface_culling = False
    m.diffuse_color = (*rgb, 1)
    return m


def key_fade(m, keys):
    v = m.node_tree.nodes["fade"].outputs[0]
    for f, a in keys:
        v.default_value = a; v.keyframe_insert("default_value", frame=f)


def key_scale(o, keys, base=(1, 1, 1)):
    for f, s in keys:
        o.scale = tuple(b * s for b in base); o.keyframe_insert("scale", frame=f)


def obj(name, bm, m, smooth=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    me.materials.append(m); o = bpy.data.objects.new(name, me); col.objects.link(o)
    o.visible_shadow = False
    return o


def sphere(r, seg=12):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r); return bm


def torus(R, r, seg=32, sides=8):
    bm = bmesh.new(); rings = []
    for i in range(seg):
        a = 2 * math.pi * i / seg; ring = []
        for j in range(sides):
            b = 2 * math.pi * j / sides
            ring.append(bm.verts.new(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b))))
        rings.append(ring)
    for i in range(seg):
        for j in range(sides):
            bm.faces.new((rings[i][j], rings[(i + 1) % seg][j], rings[(i + 1) % seg][(j + 1) % sides], rings[i][(j + 1) % sides]))
    return bm


def star(n, r_out, r_in, depth=0.03):
    bm = bmesh.new()
    pts = [Vector(((r_out if k % 2 == 0 else r_in) * math.cos(math.pi * k / n), (r_out if k % 2 == 0 else r_in) * math.sin(math.pi * k / n), 0))
           for k in range(2 * n)]
    vs = [bm.verts.new(p) for p in pts]
    f = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(0, 0, depth), verts=[e for e in ext["geom"] if isinstance(e, bmesh.types.BMVert)])
    return bm


def hexagon(r):
    bm = bmesh.new()
    vs = [bm.verts.new((r * math.cos(math.pi / 3 * k), r * math.sin(math.pi / 3 * k), 0)) for k in range(6)]
    bm.faces.new(vs)
    return bm


def text(name, body, size, m, extrude=0.06):
    cu = bpy.data.curves.new(name, "FONT"); cu.body = body; cu.size = size
    cu.align_x = cu.align_y = "CENTER"; cu.extrude = extrude; cu.bevel_depth = size * 0.02
    cu.materials.append(m); o = bpy.data.objects.new(name, cu); col.objects.link(o)
    o.visible_shadow = False
    return o


def head_top(who, f):
    sc.frame_set(f)
    h = bpy.data.objects[who + "_Head"]
    ws = [h.matrix_world @ Vector(c) for c in h.bound_box]
    return Vector((sum(v.x for v in ws) / 8, sum(v.y for v in ws) / 8, max(v.z for v in ws)))


def head_ctr(who, f):
    sc.frame_set(f)
    h = bpy.data.objects[who + "_Head"]
    ws = [h.matrix_world @ Vector(c) for c in h.bound_box]
    return sum(ws, Vector()) / 8


def face_cam(o, f):
    sc.frame_set(f); d = sc.camera.matrix_world.translation - o.location
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()


def ballistic(o, p0, v, f0, f1, step=2, g=-9.8, spin=None):
    for f in list(range(f0, f1, step)) + [f1]:
        t = (f - f0) / FPS
        o.location = p0 + v * t + Vector((0, 0, 0.5 * g * t * t)); o.keyframe_insert("location", frame=f)
        if spin:
            o.rotation_euler = tuple(s * t for s in spin); o.keyframe_insert("rotation_euler", frame=f)


fr = lambda s: F(T(s))

# 1 SH02 splash: crown of lava droplets (anticipation: a bulge of the surface 4 frames before)
f = fr("w2:splash"); c = Vector((VX, -0.6, 15.65))
m = material("M_PFX_Splash", (1.0, 0.45, 0.05), 6.0)
bulge = obj("PFX_02_Bulge", sphere(1.0, 16), m); bulge.location = c; bulge.scale = (1, 1, 0.3)
key_scale(bulge, [(f - 5, 0.0), (f - 4, 0.3), (f, 1.2), (f + 6, 0.0)], base=(1, 1, 0.35))
rnd = random.Random(2)
for i in range(22):
    d = obj(f"PFX_02_Drop{i:02d}", sphere(rnd.uniform(0.18, 0.35), 8), m)
    a = 2 * math.pi * i / 22 + rnd.uniform(-0.1, 0.1); sp = rnd.uniform(2.0, 4.5)
    v = Vector((math.cos(a) * sp, math.sin(a) * sp, rnd.uniform(7, 12)))
    key_scale(d, [(f - 1, 0.0), (f, 1.0)])
    ballistic(d, c, v, f, f + 50)
    key_scale(d, [(f + 50, 1.0), (f + 51, 0.0)])
LOG["SH02 splash"] = f

# 2 SH07 popped like a cork: comic star burst + POP!
f = fr("w7:popped"); p = Vector((100.0, 0.0, 0.75))
m = material("M_PFX_Pop", (1.0, 0.9, 0.15), 4.0); mt = material("M_PFX_PopText", (1.0, 0.25, 0.15), 3.0)
s = obj("PFX_07_Star", star(9, 0.9, 0.45), m, False); s.location = p; face_cam(s, f + 2)
key_scale(s, [(f - 1, 0.0), (f, 0.4), (f + 4, 1.3), (f + 14, 1.1), (f + 16, 0.0)])
key_fade(m, [(f, 1.0), (f + 10, 1.0), (f + 16, 0.0)])
t = text("PFX_07_POP", "POP!", 0.55, mt); t.location = p + Vector((0.6, -0.3, 0.9)); face_cam(t, f + 2)
key_scale(t, [(f - 1, 0.0), (f + 1, 0.2), (f + 5, 1.2), (f + 8, 1.0), (f + 24, 1.0), (f + 25, 0.0)])
LOG["SH07 pop"] = f

# 3 SH12 slip: sweat drops flying off his head
f = fr("w12:slipped"); m = material("M_PFX_Sweat", (0.55, 0.8, 1.0), 2.0); rnd = random.Random(12)
top = head_top("Narrator", f)
for i in range(7):
    d = obj(f"PFX_12_Sweat{i}", sphere(0.045, 8), m); d.scale = (1, 1, 1.5)
    a = rnd.uniform(0, 2 * math.pi)
    v = Vector((math.cos(a) * 1.4, math.sin(a) * 1.4, rnd.uniform(1.8, 2.8)))
    key_scale(d, [(f - 1, 0.0), (f, 1.0)], base=(1, 1, 1.5))
    ballistic(d, top, v, f, f + 18)
    key_scale(d, [(f + 18, 1.0), (f + 19, 0.0)], base=(1, 1, 1.5))
LOG["SH12 sweat"] = f

# 4 SH14 scream: sound-wave rings from Max's mouth toward the bats (charge: a small pulse on "loud")
f = fr("w14:screamed"); m = material("M_PFX_Scream", (0.6, 0.95, 1.0), 3.0)
mouth = head_ctr("Max", f) + Vector((0, 0.18, -0.05))
for i in range(6):
    r = obj(f"PFX_14_Wave{i}", torus(0.25, 0.025, 32, 6), m)
    r.rotation_euler = (math.pi / 2, 0, 0)
    fa = f + i * 5
    r.location = mouth; r.keyframe_insert("location", frame=fa)
    r.location = mouth + Vector((0, 4.5, 1.6)); r.keyframe_insert("location", frame=fa + 22)
    key_scale(r, [(fa - 1, 0.0), (fa, 1.0), (fa + 22, 7.0), (fa + 23, 0.0)])
key_fade(m, [(f, 1.0), (f + 40, 0.9), (f + 50, 0.0)])
LOG["SH14 scream"] = f

# 5 SH16 grab: gold glint star + light spike on the pearl
f = fr("w16:grabbed"); m = material("M_PFX_Glint", (1.0, 0.82, 0.35), 8.0)
pp = Vector((400.0, 4.0, 3.25))
g = obj("PFX_16_Glint", star(4, 0.9, 0.08), m, False); g.location = pp; face_cam(g, f)
key_scale(g, [(f - 4, 0.0), (f - 3, 0.2), (f, 1.0), (f + 6, 0.6), (f + 9, 0.0)])
g.rotation_euler.z += 0.0; g.keyframe_insert("rotation_euler", frame=f - 3)
g.rotation_euler.z += 1.2; g.keyframe_insert("rotation_euler", frame=f + 9)
ld = bpy.data.lights.new("PFX_16_Flash", "POINT"); ld.color = (1.0, 0.75, 0.35); ld.shadow_soft_size = 0.3
lo = bpy.data.objects.new("PFX_16_Flash", ld); col.objects.link(lo); lo.location = pp
for ff, e in ((f - 4, 0), (f, 4000), (f + 15, 0)):
    ld.energy = e; ld.keyframe_insert("energy", frame=ff)
LOG["SH16 glint"] = f

# 6 SH19 "it stuck": frost hexes crawl over the ceiling from the pearl, the lava cools to stone
f = fr("w19:stuck"); m = material("M_PFX_Frost", (0.55, 0.85, 1.0), 1.6)
ctr = Vector((400.0, 0.1, 15.74)); rnd = random.Random(19); n = 0
for ring in range(1, 9):
    k = 6 * ring
    for j in range(k):
        a = 2 * math.pi * j / k + rnd.uniform(-0.08, 0.08); rr = ring * 0.85
        h = obj(f"PFX_19_Hex{n:03d}", hexagon(0.42), m, False)
        h.location = ctr + Vector((math.cos(a) * rr, math.sin(a) * rr, 0)); h.rotation_euler = (math.pi, 0, rnd.uniform(0, 1))
        fa = f + ring * 3 + rnd.randint(0, 2)
        key_scale(h, [(fa - 1, 0.0), (fa, 0.3), (fa + 4, 1.0)])
        n += 1
key_fade(m, [(f, 1.0), (f + 50, 1.0), (f + 75, 0.0)])
for h in [o for o in col.objects if o.name.startswith("PFX_19_Hex")]:
    key_scale(h, [(f + 75, 1.0), (f + 76, 0.0)])
LOG["SH19 frost"] = (f, n)

# 7 SH20 burp: gas puffs out of the crater + BURP!
f = fr("w20:burp"); m = material("M_PFX_Gas", (0.65, 0.85, 0.25), 1.2); mt = material("M_PFX_BurpText", (0.85, 1.0, 0.3), 3.0)
top = Vector((VX, 0.0, 31.0)); rnd = random.Random(20)
for i in range(9):
    b = obj(f"PFX_20_Gas{i}", sphere(1.0, 12), m)
    p0 = top + Vector((rnd.uniform(-3, 3), rnd.uniform(-3, 3), 0))
    b.location = p0; b.keyframe_insert("location", frame=f - 2)
    b.location = p0 + Vector((rnd.uniform(-4, 4), rnd.uniform(-4, 4), rnd.uniform(10, 16))); b.keyframe_insert("location", frame=f + 30)
    key_scale(b, [(f - 3, 0.0), (f - 2, 1.0), (f + 30, rnd.uniform(5, 8)), (f + 31, 0.0)])
key_fade(m, [(f - 2, 0.9), (f + 20, 0.6), (f + 30, 0.0)])
t = text("PFX_20_BURP", "BURP!", 11.0, mt); t.location = top + Vector((0, 0, 12)); face_cam(t, f + 4)
key_scale(t, [(f - 1, 0.0), (f + 2, 0.3), (f + 7, 1.25), (f + 10, 1.0), (f + 32, 1.0), (f + 33, 0.0)])
LOG["SH20 burp"] = f

# 8 SH20 like two rockets: flame cones under their feet (follow the rig root), flicker
f0, f1 = fr("w20:shot"), fr("E20")
m = material("M_PFX_Rocket", (1.0, 0.55, 0.12), 7.0)
for who in ("Narrator", "Max"):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.0, radius2=0.45, depth=2.6)
    bmesh.ops.translate(bm, vec=(0, 0, -1.3), verts=bm.verts)
    o = obj(f"PFX_20_Flame_{who}", bm, m)
    c_ = o.constraints.new("COPY_LOCATION"); c_.target = bpy.data.objects["RIG_" + who]
    key_scale(o, [(f0 - 3, 0.0), (f0 - 2, 0.3), (f0, 1.0)])
    for k, ff in enumerate(range(f0 + 2, f1, 2)):
        key_scale(o, [(ff, 1.0 + (0.15 if k % 2 else -0.12))])
    key_scale(o, [(f1, 1.0), (f1 + 1, 0.0)])
LOG["SH20 rockets"] = (f0, f1)

# 9 SH21 landing on the trampoline: dust puffs burst sideways
f = fr("w21:trampoline"); m = material("M_PFX_Dust", (0.85, 0.8, 0.7), 0.6); rnd = random.Random(21)
c = Vector((1500.0, -2.1, 0.95))
for i in range(10):
    d = obj(f"PFX_21_Dust{i}", sphere(0.22, 10), m)
    a = 2 * math.pi * i / 10
    d.location = c; d.keyframe_insert("location", frame=f)
    d.location = c + Vector((math.cos(a) * 2.2, math.sin(a) * 2.2, rnd.uniform(0.1, 0.5))); d.keyframe_insert("location", frame=f + 14)
    key_scale(d, [(f - 1, 0.0), (f, 0.6), (f + 14, 2.0), (f + 15, 0.0)])
key_fade(m, [(f, 0.9), (f + 14, 0.0)])
LOG["SH21 dust"] = f


# ------------------------------------------------------------------ closing passes
def fcs(idb):
    ad = idb.animation_data
    if not ad or not ad.action:
        return []
    a = ad.action
    if hasattr(a, "layers") and len(a.layers):
        return [fc for l in a.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves]
    return list(a.fcurves)


for o in col.objects:
    for fc in fcs(o):
        kps = fc.keyframe_points
        if fc.data_path == "scale" and len(kps) and abs(kps[-1].co.y) > 1e-6:
            kps.insert(kps[-1].co.x + 1, 0.0)
        if len(kps):
            kps[0].interpolation = "CONSTANT"
    if o.data is not None:
        for fc in fcs(o.data):
            if len(fc.keyframe_points):
                fc.keyframe_points[0].interpolation = "CONSTANT"
    if not fcs(o):
        o.scale = (0, 0, 0)
sc.frame_set(1)
bpy.ops.wm.save_mainfile()
result = LOG
