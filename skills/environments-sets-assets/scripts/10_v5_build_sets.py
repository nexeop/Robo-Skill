"""Sets step 1 (Video 5, "I jumped inside a volcano"): builds all six sets procedurally (blocky Roblox style,
no downloads) into 08_short/sets.blend. Re-run = full rebuild.
Slots (x): VolcanoTop -1000, LavaSea 100, CaveEntrance 200, SinkingRocks 300, PearlChamber 400, Backyard 1500
(outdoor sets far away so their ground planes never overlap the indoor sets).
Front of a character = +Y; characters are R6, 1.12 m tall.
Collections per set: SET_<Set> > V5_<Set> (story props, one root empty V5_<Prop> each), <Set>_Lights, <Set>_Spots
(SPOT_<Set>_<Who> empties = where characters stand / face).
"""
# BUILD_TAG = v5sets-10-k
import bpy, bmesh, math, random, os
from mathutils import Vector, Matrix

exec(open(r"D:\Nexe\Roblox Video 5\08_short\scripts\00_config.py", encoding="utf-8").read())
PI = math.pi

if bpy.data.is_dirty and bpy.data.filepath and os.path.normcase(bpy.data.filepath) != os.path.normcase(SETS_BLEND):
    raise RuntimeError("Save or close " + bpy.data.filepath + " first (unsaved changes).")
bpy.ops.wm.read_homefile(use_empty=True)
os.makedirs(SHORT, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=SETS_BLEND)
scene = bpy.context.scene
scene.name = "SETS"
scene.render.fps = FPS
scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
scene.render.resolution_percentage = 30
for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try:
        scene.render.engine = eng
        break
    except Exception:
        pass
for k, v in (("taa_render_samples", 4), ("use_raytracing", False)):
    try:
        setattr(scene.eevee, k, v)
    except Exception:
        pass
try:
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass

# EEVEE / colour management copied from Video 4's short.blend (pipeline: test renders must match)
with bpy.data.libraries.load(os.path.join(ROOT, r"Roblox Video 4\08_short\short.blend"), link=True) as (_sf, _df):
    _df.scenes = list(_sf.scenes)[:1]
_v4 = _df.scenes[0]
scene.render.engine = _v4.render.engine
for _k in ("taa_render_samples", "taa_samples", "use_raytracing", "use_shadows", "shadow_ray_count", "shadow_step_count",
           "fast_gi_method", "volumetric_tile_size", "volumetric_samples"):
    try:
        setattr(scene.eevee, _k, getattr(_v4.eevee, _k))
    except Exception:
        pass
for _k in ("view_transform", "look", "exposure", "gamma"):
    setattr(scene.view_settings, _k, getattr(_v4.view_settings, _k))
scene.render.resolution_percentage = _v4.render.resolution_percentage
bpy.data.libraries.remove(_v4.library)

# ------------------------------------------------------------------ world
w = bpy.data.worlds.new("V5_Sky")
try:
    w.use_nodes = True
except Exception:
    pass
bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs["Color"].default_value = (0.42, 0.58, 0.85, 1)
bg.inputs["Strength"].default_value = 1.0
# sky colour for camera rays only; ambient light is low so the indoor lava sets stay warm and dark
wn, wl = w.node_tree.nodes, w.node_tree.links
amb = wn.new("ShaderNodeBackground"); amb.inputs["Color"].default_value = (0.42, 0.58, 0.85, 1); amb.inputs["Strength"].default_value = 0.12
lp = wn.new("ShaderNodeLightPath"); mixw = wn.new("ShaderNodeMixShader")
wout = next(n for n in wn if n.type == "OUTPUT_WORLD")
wl.new(lp.outputs["Is Camera Ray"], mixw.inputs[0]); wl.new(amb.outputs[0], mixw.inputs[1]); wl.new(bg.outputs[0], mixw.inputs[2])
wl.new(mixw.outputs[0], wout.inputs["Surface"])
scene.world = w

# ------------------------------------------------------------------ materials
def nt(m):
    try:
        m.use_nodes = True
    except Exception:
        pass
    return m.node_tree

def principled(m):
    t = nt(m)
    b = next((n for n in t.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if b is None:
        b = t.nodes.new("ShaderNodeBsdfPrincipled")
        out = next((n for n in t.nodes if n.type == "OUTPUT_MATERIAL"), None) or t.nodes.new("ShaderNodeOutputMaterial")
        t.links.new(b.outputs[0], out.inputs[0])
    return t, b

def M(name, col, rough=0.75, emit=None, es=0.0, metal=0.0):
    m = bpy.data.materials.new(name)
    t, b = principled(m)
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = es
    m.diffuse_color = (*col, 1)
    return m

def rock_mat(name, col, scale=1.5):
    m = bpy.data.materials.new(name)
    t, b = principled(m)
    N, L = t.nodes, t.links
    tc = N.new("ShaderNodeTexCoord")
    n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = 8
    L.new(tc.outputs["Object"], n.inputs["Vector"])
    r = N.new("ShaderNodeValToRGB"); e = r.color_ramp.elements
    e[0].color = (col[0] * 0.55, col[1] * 0.55, col[2] * 0.55, 1)
    e[1].color = (min(1, col[0] * 1.7), min(1, col[1] * 1.6), min(1, col[2] * 1.5), 1)
    L.new(n.outputs["Fac"], r.inputs["Fac"]); L.new(r.outputs["Color"], b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.45
    L.new(n.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = 0.9
    m.diffuse_color = (*col, 1)
    return m

def lava_mat(name, scale=2.5, es=4.0):
    m = bpy.data.materials.new(name)
    t, b = principled(m)
    N, L = t.nodes, t.links
    tc = N.new("ShaderNodeTexCoord")
    n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = 6
    L.new(tc.outputs["Object"], n.inputs["Vector"])
    r = N.new("ShaderNodeValToRGB"); e = r.color_ramp.elements
    e[0].position = 0.35; e[0].color = (0.08, 0.01, 0.0, 1)
    e[1].position = 0.75; e[1].color = (1.0, 0.55, 0.06, 1)
    mid = e.new(0.55); mid.color = (0.85, 0.12, 0.0, 1)
    L.new(n.outputs["Fac"], r.inputs["Fac"])
    # colour comes from emission only, so set lights never blow the lava out to white
    b.inputs["Base Color"].default_value = (0.04, 0.008, 0.0, 1); L.new(r.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = es
    b.inputs["Roughness"].default_value = 0.35
    m.diffuse_color = (1, 0.35, 0.02, 1)
    return m

def crust_mat(name, scale=1.2, es=3.0, base=(0.045, 0.035, 0.03), width=0.06, mask=0.0):
    m = bpy.data.materials.new(name)
    t, b = principled(m)
    N, L = t.nodes, t.links
    tc = N.new("ShaderNodeTexCoord")
    v = N.new("ShaderNodeTexVoronoi"); v.feature = "DISTANCE_TO_EDGE"; v.inputs["Scale"].default_value = scale
    L.new(tc.outputs["Object"], v.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.0; mr.inputs["From Max"].default_value = width
    mr.inputs["To Min"].default_value = 1.0; mr.inputs["To Max"].default_value = 0.0
    L.new(v.outputs["Distance"], mr.inputs["Value"])
    mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = es
    L.new(mul.outputs[0], b.inputs["Emission Strength"])
    if mask:
        mn = N.new("ShaderNodeTexNoise"); mn.inputs["Scale"].default_value = mask; mn.inputs["Detail"].default_value = 2
        L.new(tc.outputs["Object"], mn.inputs["Vector"])
        mm = N.new("ShaderNodeMapRange")
        mm.inputs["From Min"].default_value = 0.48; mm.inputs["From Max"].default_value = 0.62
        L.new(mn.outputs["Fac"], mm.inputs["Value"])
        mx = N.new("ShaderNodeMath"); mx.operation = "MULTIPLY"
        L.new(mr.outputs["Result"], mx.inputs[0]); L.new(mm.outputs["Result"], mx.inputs[1]); L.new(mx.outputs[0], mul.inputs[0])
    else:
        L.new(mr.outputs["Result"], mul.inputs[0])
    b.inputs["Base Color"].default_value = (*base, 1)
    b.inputs["Emission Color"].default_value = (1.0, 0.32, 0.02, 1)
    b.inputs["Roughness"].default_value = 0.85
    m.diffuse_color = (*base, 1)
    return m

def fog_mat(name, col, dens, es=0.03):
    m = bpy.data.materials.new(name)
    t = nt(m); N = t.nodes
    for n in list(N):
        if n.type == "BSDF_PRINCIPLED":
            N.remove(n)
    out = next((n for n in N if n.type == "OUTPUT_MATERIAL"), None) or N.new("ShaderNodeOutputMaterial")
    v = N.new("ShaderNodeVolumePrincipled")
    v.inputs["Color"].default_value = (*col, 1)
    v.inputs["Density"].default_value = dens
    v.inputs["Emission Color"].default_value = (1.0, 0.35, 0.05, 1)
    v.inputs["Emission Strength"].default_value = es
    t.links.new(v.outputs[0], out.inputs["Volume"])
    return m

MAT = {
    "rock": rock_mat("V5_Rock", (0.13, 0.1, 0.09)),
    "rockdark": rock_mat("V5_RockDark", (0.07, 0.055, 0.05)),
    "stone": rock_mat("V5_StoneFace", (0.32, 0.26, 0.21), 0.8),
    "ash": rock_mat("V5_Ash", (0.16, 0.14, 0.13), 0.3),
    "lava": lava_mat("V5_Lava", 2.5, 1.6),
    "lavabright": lava_mat("V5_LavaBright", 4.0, 4.0),
    "crust": crust_mat("V5_Crust", 0.5, 2.0, width=0.025, mask=0.15),
    "volcano": crust_mat("V5_VolcanoCrust", 0.18, 3.0, (0.11, 0.085, 0.075), 0.018, 0.06),
    "fish": M("V5_FishSkin", (0.55, 0.06, 0.02), 0.5),
    "fishfin": M("V5_FishFin", (1, 0.55, 0.05), 0.5, (1, 0.5, 0.05), 2.0),
    "flame": M("V5_Flame", (1, 0.45, 0.05), 0.4, (1, 0.38, 0.03), 4.0),
    "batwing": M("V5_BatWing", (0.55, 0.12, 0.02), 0.4, (1, 0.3, 0.03), 1.2),   # dimmer: a swarm at the camera blew out
    "white": M("V5_White", (0.95, 0.95, 0.92), 0.4),
    "black": M("V5_Black", (0.01, 0.01, 0.01), 0.6),
    "octo": M("V5_OctoSkin", (0.6, 0.06, 0.02), 0.45),
    "octospot": M("V5_OctoSpot", (0.95, 0.55, 0.12), 0.5),
    "bat": M("V5_BatBody", (0.07, 0.03, 0.03), 0.7),
    "gloweye": M("V5_GlowEye", (1, 0.8, 0.2), 0.4, (1, 0.7, 0.1), 12.0),
    "pearl": M("V5_FirePearl", (1, 0.6, 0.15), 0.2, (1, 0.5, 0.08), 6.0),
    "chips": M("V5_ChipsBag", (1, 0.8, 0.05), 0.3),
    "chipsband": M("V5_ChipsBand", (0.85, 0.05, 0.03), 0.4),
    "ember": M("V5_Ember", (1, 0.35, 0.05), 0.5, (1, 0.3, 0.03), 6.0),
    "grass": M("V5_Grass", (0.12, 0.35, 0.08), 0.9),
    "wood": M("V5_FenceWood", (0.45, 0.3, 0.18), 0.8),
    "wall": M("V5_HouseWall", (0.85, 0.75, 0.6), 0.8),
    "roof": M("V5_Roof", (0.45, 0.12, 0.08), 0.7),
    "door": M("V5_Door", (0.9, 0.9, 0.85), 0.5),
    "window": M("V5_Window", (0.55, 0.75, 0.95), 0.1, (0.6, 0.8, 1.0), 0.2),
    "hall": M("V5_Hallway", (0.8, 0.6, 0.42), 0.8),
    "pad": M("V5_TrampPad", (0.1, 0.35, 0.9), 0.6),
    "tmat": M("V5_TrampMat", (0.02, 0.02, 0.02), 0.7),
    "metal": M("V5_Metal", (0.5, 0.5, 0.52), 0.35, metal=0.8),
    "road": M("V5_Road", (0.12, 0.12, 0.13), 0.9),
    "leaf": M("V5_Leaf", (0.15, 0.45, 0.1), 0.8),
    "trunk": M("V5_Trunk", (0.3, 0.18, 0.1), 0.9),
    "mall": M("V5_Mall", (0.75, 0.75, 0.78), 0.6),
    "sign": M("V5_MallSign", (0.95, 0.2, 0.1), 0.4, (1, 0.2, 0.1), 3.0),
    "fog": fog_mat("V5_LavaFog", (1.0, 0.4, 0.12), 0.004, 0.008),
}
HOUSE_COLS = [M("V5_House_%d" % i, c, 0.8) for i, c in enumerate(
    [(0.9, 0.85, 0.7), (0.7, 0.85, 0.95), (0.95, 0.7, 0.65), (0.75, 0.9, 0.7), (0.95, 0.9, 0.5), (0.85, 0.75, 0.95)])]

# ------------------------------------------------------------------ geometry helpers
def newcol(name, parent):
    c = bpy.data.collections.new(name); parent.children.link(c); return c

def mk(name, bm, col, mat, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, smooth=False):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if mat:
        me.materials.append(mat)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    o = bpy.data.objects.new(name, me); col.objects.link(o)
    if parent:
        o.parent = parent
    o.location = loc; o.rotation_euler = rot
    return o

def jitter(bm, amt, seed):
    rnd = random.Random(seed)
    for v in bm.verts:
        v.co += Vector((rnd.uniform(-amt, amt), rnd.uniform(-amt, amt), rnd.uniform(-amt, amt) * 0.5))

def box(name, col, loc, size, mat, rot=(0, 0, 0), parent=None):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    return mk(name, bm, col, mat, loc, rot, parent)

def cone(name, col, loc, r1, r2, d, mat, seg=8, rot=(0, 0, 0), parent=None, jit=0.0, seed=0, caps=True, smooth=False):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=seg, radius1=r1, radius2=r2, depth=d)
    if jit:
        jitter(bm, jit, seed)
    return mk(name, bm, col, mat, loc, rot, parent, smooth)

def ball(name, col, loc, r, mat, scale=(1, 1, 1), seg=12, ring=8, rot=(0, 0, 0), parent=None, smooth=False):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=ring, radius=r)
    bmesh.ops.scale(bm, vec=Vector(scale), verts=bm.verts)
    return mk(name, bm, col, mat, loc, rot, parent, smooth)

def empty(name, col, loc, rot=(0, 0, 0), size=0.5, parent=None, etype="PLAIN_AXES"):
    o = bpy.data.objects.new(name, None); o.empty_display_type = etype; o.empty_display_size = size
    col.objects.link(o)
    if parent:
        o.parent = parent
    o.location = loc; o.rotation_euler = rot
    return o

def light(name, col, kind, loc, energy, color, size=1.0, rot=(0, 0, 0)):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = color
    if kind == "AREA":
        ld.size = size
    elif kind in ("POINT", "SPOT"):
        ld.shadow_soft_size = size
    o = bpy.data.objects.new(name, ld); col.objects.link(o); o.location = loc; o.rotation_euler = rot
    return o

def boulder(name, col, loc, r, h, mat, seed):
    return cone(name, col, loc, r, r * 0.65, h, mat, seg=7, jit=r * 0.18, seed=seed)

def volcano(name, col, loc, prof, mat, steps=32, disp=1.4, seed=1):
    pts = []
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        for k in range(3):
            t = k / 3.0; pts.append((r0 + (r1 - r0) * t, z0 + (z1 - z0) * t))
    pts.append(prof[-1])
    bm = bmesh.new()
    vs = [bm.verts.new((r, 0, z)) for r, z in pts]
    es = [bm.edges.new((a, b)) for a, b in zip(vs, vs[1:])]
    bmesh.ops.spin(bm, geom=vs + es, cent=(0, 0, 0), axis=(0, 0, 1), angle=2 * PI, steps=steps, use_duplicate=False)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.02)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mk(name, bm, col, mat, loc)
    if disp:
        tex = bpy.data.textures.new(name + "_Noise", "CLOUDS"); tex.noise_scale = 5.0
        md = o.modifiers.new("Rough", "DISPLACE"); md.texture = tex; md.strength = disp
    return o

def embers(name, col, center, radius, z0, z1, n, seed, size=0.04):
    rnd = random.Random(seed); bm = bmesh.new()
    for _ in range(n):
        a = rnd.uniform(0, 2 * PI); r = radius * math.sqrt(rnd.random())
        p = Vector((center[0] + r * math.cos(a), center[1] + r * math.sin(a), rnd.uniform(z0, z1)))
        bmesh.ops.create_cube(bm, size=size * rnd.uniform(0.6, 1.4), matrix=Matrix.Translation(p))
    return mk(name, bm, col, MAT["ember"])

def prop_root(name, col, loc, rz=0.0, kind="", s=1.0):
    r = empty(name, col, loc, (0, 0, rz), 0.6)
    r.scale = (s, s, s); r["v5prop"] = kind or name
    return r

def spot(sname, who, loc, rz=0.0):
    o = empty("SPOT_%s_%s" % (sname, who), SPOTS[sname], loc, (0, 0, rz), 0.5, etype="ARROWS")
    o["who"] = who
    return o

# ------------------------------------------------------------------ story props
def lava_fish(name, col, loc, rz, s=1.8):
    root = prop_root(name, col, loc, rz, "lava_fish", s)
    box(name + "_Body", col, (0, 0, 0), (0.24, 0.5, 0.26), MAT["fish"], parent=root)
    for sx, tag in ((-1, "L"), (1, "R")):
        box(name + "_Eye" + tag, col, (sx * 0.125, 0.15, 0.06), (0.02, 0.12, 0.1), MAT["white"], parent=root)
        box(name + "_Pupil" + tag, col, (sx * 0.137, 0.17, 0.06), (0.01, 0.05, 0.05), MAT["black"], parent=root)
        box(name + "_Fin" + tag, col, (sx * 0.16, -0.02, -0.05), (0.1, 0.14, 0.03), MAT["fishfin"], (0, sx * 0.5, 0), root)
    box(name + "_Mouth", col, (0, 0.251, -0.05), (0.13, 0.02, 0.11), MAT["black"], parent=root)
    cone(name + "_Tail", col, (0, -0.46, 0), 0.15, 0.0, 0.42, MAT["flame"], seg=6, rot=(PI / 2, 0, 0), parent=root)
    cone(name + "_Dorsal", col, (0, -0.05, 0.2), 0.07, 0.0, 0.18, MAT["flame"], seg=5, parent=root)
    return root

def flame_bat(name, col, loc, rz, s=1.25):
    root = prop_root(name, col, loc, rz, "flame_bat", s)
    ball(name + "_Body", col, (0, 0, 0), 0.16, MAT["bat"], (1, 1, 1.15), 10, 6, parent=root)
    for sx, tag in ((-1, "L"), (1, "R")):
        box(name + "_Wing" + tag, col, (sx * 0.38, -0.02, 0.06), (0.5, 0.28, 0.025), MAT["batwing"], (0, -sx * 0.35, 0), root)
        cone(name + "_Ear" + tag, col, (sx * 0.07, 0.02, 0.2), 0.05, 0.0, 0.12, MAT["bat"], seg=4, parent=root)
        box(name + "_Eye" + tag, col, (sx * 0.06, 0.15, 0.05), (0.04, 0.02, 0.03), MAT["gloweye"], parent=root)
    return root

def octopus(name, col, loc, rz):
    root = prop_root(name, col, loc, rz, "lava_octopus", 1.0)
    root["arms_crossed"] = True
    ball(name + "_Mantle", col, (0, 0, 2.9), 1.3, MAT["octo"], (1, 0.95, 1.25), 16, 10, parent=root)
    rnd = random.Random(7)
    for i in range(7):
        a = rnd.uniform(0, 2 * PI); z = rnd.uniform(2.9, 4.2)
        ball("%s_Spot%d" % (name, i), col, (1.05 * math.cos(a) * 0.95, 1.0 * math.sin(a) * 0.95, z), 0.2,
             MAT["octospot"], (1, 1, 0.5), 8, 4, parent=root)
    for sx, tag in ((-1, "L"), (1, "R")):
        ball(name + "_Eye" + tag, col, (sx * 0.5, 1.05, 2.65), 0.32, MAT["white"], parent=root)
        ball(name + "_Pupil" + tag, col, (sx * 0.5, 1.33, 2.6), 0.16, MAT["black"], parent=root)
        box(name + "_Brow" + tag, col, (sx * 0.5, 1.22, 3.02), (0.6, 0.14, 0.14), MAT["octospot"], (0, -sx * 0.4, 0), root)
    for i, a in enumerate((PI * 0.25, PI * 0.75, PI * 1.25, PI * 1.75)):
        d = Vector((math.cos(a), math.sin(a), 0))
        c = d * 1.9 + Vector((0, 0, 0.3))
        cone("%s_FloorArm%d" % (name, i), col, c, 0.38, 0.1, 2.6, MAT["octo"], seg=8, rot=(PI / 2, 0, a + PI / 2), parent=root)
        ball("%s_FloorCurl%d" % (name, i), col, d * 3.2 + Vector((0, 0, 0.25)), 0.2, MAT["octo"], parent=root)
    # folded "bouncer" arms: near-horizontal pairs across the front, overlapping, curled tips at the sides
    for i, (z, y, ang, side) in enumerate(((2.0, 1.3, 0.12, 1), (1.82, 1.42, -0.12, -1), (1.45, 1.35, 0.1, -1), (1.28, 1.47, -0.1, 1))):
        cone("%s_CrossArm%d" % (name, i), col, (0, y, z), 0.34, 0.16, 2.7, MAT["octo"], seg=8, rot=(0, PI / 2 * side + ang, 0), parent=root)
        ball("%s_CrossCurl%d" % (name, i), col, (side * 1.38, y + 0.05, z + 0.12), 0.2, MAT["octo"], parent=root)
    return root

def chips_bag(name, col, loc):
    root = prop_root(name, col, loc, 0, "chips_bag")
    box(name + "_Bag", col, (0, 0, 0.21), (0.32, 0.12, 0.42), MAT["chips"], parent=root)
    box(name + "_Band", col, (0, 0, 0.24), (0.33, 0.13, 0.12), MAT["chipsband"], parent=root)
    box(name + "_Crimp", col, (0, 0, 0.44), (0.33, 0.05, 0.04), MAT["chipsband"], parent=root)
    return root

def jagged(name, col, parent, n, seg_len, width, mat, seed, axis_angle=0.0):
    rnd = random.Random(seed); p = Vector((0, 0, 0)); ang = axis_angle
    for i in range(n):
        ang_i = ang + rnd.uniform(-0.6, 0.6)
        d = Vector((math.cos(ang_i), math.sin(ang_i), 0))
        c = p + d * seg_len * 0.5
        box("%s_%02d" % (name, i), col, tuple(c), (seg_len, width, 0.08), mat, (0, 0, ang_i), parent)
        p = p + d * seg_len * 0.95

# ------------------------------------------------------------------ sets
SETCOL, STORY, LIGHTS, SPOTS = {}, {}, {}, {}
for sname in SETS:
    c = newcol("SET_" + sname, scene.collection)
    SETCOL[sname] = c
    STORY[sname] = newcol("V5_" + sname, c)
    LIGHTS[sname] = newcol(sname + "_Lights", c)
    SPOTS[sname] = newcol(sname + "_Spots", c)

sun = light("Outdoor_Sun", LIGHTS["VolcanoTop"], "SUN", (0, -20, 60), 4.5, (1.0, 0.95, 0.88), rot=(math.radians(50), 0, math.radians(35)))

# 1 VolcanoTop -------------------------------------------------------
S, X0 = "VolcanoTop", SETS["VolcanoTop"]; C = SETCOL[S]
prof = [(42, 0), (36, 3), (30, 7), (24, 12), (18, 18), (13, 24), (9.5, 28.5), (8.5, 30), (7.6, 30.2), (7.0, 29),
        (6.6, 24), (6.3, 19), (6.0, 15.0), (0.0, 15.0)]
volcano("VolcanoTop_Volcano", C, (X0, 0, 0), prof, MAT["volcano"], 32, 1.4, 1)
box("VolcanoTop_Ground", C, (X0, 0, -0.25), (1500, 1500, 0.5), MAT["ash"])
cone("VolcanoTop_CraterLava", C, (X0, 0, 15.3), 6.7, 6.7, 0.6, MAT["lavabright"], seg=24)
box("VolcanoTop_RimLedge", C, (X0, -8.3, 30.25), (2.4, 1.8, 0.7), MAT["rock"])
for i in range(14):
    rnd = random.Random(100 + i); a = rnd.uniform(0, 2 * PI); r = rnd.uniform(46, 90)
    boulder("VolcanoTop_Boulder%02d" % i, C, (X0 + r * math.cos(a), r * math.sin(a), 0.6), rnd.uniform(1.0, 3.0), rnd.uniform(1.2, 3.0), MAT["rock"], 100 + i)
embers("VolcanoTop_Embers", C, (X0, 0), 6, 16, 34, 120, 11)
light("VolcanoTop_CraterGlow", LIGHTS[S], "POINT", (X0, 0, 17.5), 60000, (1.0, 0.42, 0.1), 3.0)
light("VolcanoTop_RimGlow", LIGHTS[S], "POINT", (X0, -3, 31.5), 3000, (1.0, 0.5, 0.15), 1.5)
spot(S, "Narrator", (X0, -8.3, 30.6), 0.0)
spot(S, "Splash", (X0, 0, 15.6), 0.0)

# 2 LavaSea ------------------------------------------------------------
S, X0 = "LavaSea", SETS["LavaSea"]; C = SETCOL[S]; ST = STORY[S]
cone("LavaSea_Walls", C, (X0, 0, 6.5), 16, 16, 16, MAT["rockdark"], seg=14, jit=1.0, seed=21, caps=False)
cone("LavaSea_Floor", C, (X0, 0, -0.2), 18, 18, 0.4, MAT["crust"], seg=14)
cone("LavaSea_LavaSurface", C, (X0, 0, 14.2), 18, 18, 0.5, MAT["lava"], seg=14)
box("LavaSea_LavaFog", C, (X0, 0, 7), (30, 30, 14), MAT["fog"])
embers("LavaSea_Embers", C, (X0, 0), 14, 1, 13, 160, 22)
for i in range(12):
    rnd = random.Random(200 + i); a = rnd.uniform(0, 2 * PI); r = rnd.uniform(4, 13)
    boulder("LavaSea_Rock%02d" % i, C, (X0 + r * math.cos(a), r * math.sin(a), 0.4), rnd.uniform(0.6, 1.6), rnd.uniform(0.6, 1.8), MAT["rockdark"], 200 + i)
mound = prop_root("V5_MaxMound", ST, (X0, 0, 0), 0, "max_mound")
cone("V5_MaxMound_Base", ST, (0, 0, 0.3), 1.3, 0.85, 0.6, MAT["crust"], seg=10, jit=0.08, seed=23, parent=mound)
for i in range(5):
    rnd = random.Random(300 + i); a = rnd.uniform(0, 2 * PI)
    boulder("V5_MaxMound_Lump%d" % i, ST, (1.3 * math.cos(a), 1.3 * math.sin(a), 0.15), 0.35, 0.35, MAT["crust"], 300 + i).parent = mound
for i in range(26):
    rnd = random.Random(400 + i)
    lava_fish("V5_LavaFish_%02d" % (i + 1), ST, (X0 + rnd.uniform(-10, 10), rnd.uniform(1.5, 8), rnd.uniform(3, 8.5)),
              -PI / 2 + rnd.uniform(-0.25, 0.25))
for i, (x, y) in enumerate(((-9, -9), (9, -9), (-9, 9), (9, 9))):
    light("LavaSea_Glow%d" % i, LIGHTS[S], "POINT", (X0 + x, y, 9), 1200, (1.0, 0.4, 0.12), 2.0)
light("LavaSea_SurfaceKey", LIGHTS[S], "AREA", (X0, 0, 13.4), 2500, (1.0, 0.5, 0.18), 20.0)
spot(S, "Narrator", (X0, -6, 6), 0.0)
spot(S, "Max", (X0, 0, 0), PI)

# 3 CaveEntrance -------------------------------------------------------
S, X0 = "CaveEntrance", SETS["CaveEntrance"]; C = SETCOL[S]; ST = STORY[S]
box("CaveEntrance_Floor", C, (X0, 0, -0.2), (50, 50, 0.4), MAT["crust"])
box("CaveEntrance_LavaSurface", C, (X0, 0, 16.25), (50, 50, 0.5), MAT["lava"])
box("CaveEntrance_WallL", C, (X0 - 9.5, 12, 8), (15, 4, 16), MAT["rock"])
box("CaveEntrance_WallR", C, (X0 + 9.5, 12, 8), (15, 4, 16), MAT["rock"])
box("CaveEntrance_Lintel", C, (X0, 12, 10.75), (4, 4, 10.5), MAT["rock"])
box("CaveEntrance_Darkness", C, (X0, 14.05, 2.75), (4, 0.1, 5.5), MAT["black"])
for nm, loc, size in (("WallW", (X0 - 25, 0, 8), (1, 50, 17)), ("WallE", (X0 + 25, 0, 8), (1, 50, 17)),
                      ("WallS", (X0, -25, 8), (50, 1, 17))):
    box("CaveEntrance_" + nm, C, loc, size, MAT["rockdark"])
box("CaveEntrance_LavaFog", C, (X0, 0, 8), (50, 24, 16), MAT["fog"])
embers("CaveEntrance_Embers", C, (X0, 0), 14, 1, 15, 140, 31)
for i in range(16):
    rnd = random.Random(500 + i); x = rnd.uniform(-16, 16)
    if abs(x) < 3.0:
        x += 6 if x >= 0 else -6
    boulder("CaveEntrance_Rock%02d" % i, C, (X0 + x, rnd.uniform(8.5, 10), 0.5), rnd.uniform(0.6, 1.8), rnd.uniform(0.8, 2.2), MAT["rock"], 500 + i)
face = prop_root("V5_LavaKingFace", ST, (X0, 9.6, 10.2), 0, "lava_king_face")
box("V5_LavaKingFace_Plate", ST, (0, 0, 0), (7, 0.8, 5.5), MAT["stone"], parent=face)
for sx, tag in ((-1, "L"), (1, "R")):
    box("V5_LavaKingFace_Brow" + tag, ST, (sx * 1.6, -0.55, 1.4), (2.4, 0.5, 0.5), MAT["stone"], (0, -sx * 0.3, 0), face)
    box("V5_LavaKingFace_Eye" + tag, ST, (sx * 1.5, -0.45, 0.55), (1.4, 0.3, 0.6), MAT["gloweye"], parent=face)
box("V5_LavaKingFace_Nose", ST, (0, -0.75, -0.4), (1.0, 1.0, 1.6), MAT["stone"], parent=face)
box("V5_LavaKingFace_Mouth", ST, (0, -0.45, -1.85), (3.6, 0.3, 0.75), MAT["black"], parent=face)
for i in range(5):
    box("V5_LavaKingFace_Tooth%d" % i, ST, (-1.4 + i * 0.7, -0.55, -1.6), (0.35, 0.2, 0.3), MAT["stone"], parent=face)
    cone("V5_LavaKingFace_Crown%d" % i, ST, (-2.6 + i * 1.3, 0, 3.4), 0.55, 0.0, 1.4, MAT["stone"], seg=4, parent=face)
light("V5_LavaKingFace_EyeGlow", LIGHTS[S], "POINT", (X0, 8.0, 10.8), 2500, (1.0, 0.5, 0.1), 1.0)
octopus("V5_LavaOctopus", ST, (X0, 6.6, 0), PI).scale = (1.4, 1.4, 1.4)
chips_bag("V5_ChipsBag", ST, (X0 + 1.4, -4.0, 0.0))
for i, (x, y) in enumerate(((-10, -8), (10, -8), (-6, 6), (6, 6))):
    light("CaveEntrance_Glow%d" % i, LIGHTS[S], "POINT", (X0 + x, y, 9), 1200, (1.0, 0.4, 0.12), 2.0)
light("CaveEntrance_SurfaceKey", LIGHTS[S], "AREA", (X0, -2, 15.5), 2800, (1.0, 0.5, 0.18), 24.0)
spot(S, "Narrator", (X0 - 0.8, -4, 0), 0.0)
spot(S, "Max", (X0 + 0.8, -4, 0), 0.0)

# 4 SinkingRocks -------------------------------------------------------
S, X0 = "SinkingRocks", SETS["SinkingRocks"]; C = SETCOL[S]; ST = STORY[S]
box("V5_RisingLava", ST, (X0, 2, 0.1), (12, 34, 0.4), MAT["lava"])["v5prop"] = "rising_lava"
box("SinkingRocks_StartLedge", C, (X0, -15, 0.6), (12, 6, 1.2), MAT["rock"])
box("SinkingRocks_EndLedge", C, (X0, 19, 0.6), (12, 14, 1.2), MAT["rock"])
box("SinkingRocks_WallL", C, (X0 - 6.5, 4, 5), (1, 44, 10), MAT["rockdark"])
box("SinkingRocks_WallR", C, (X0 + 6.5, 4, 5), (1, 44, 10), MAT["rockdark"])
box("SinkingRocks_Ceiling", C, (X0, 4, 10.3), (14, 44, 0.6), MAT["rockdark"])
box("SinkingRocks_BackWall", C, (X0, 26.3, 5), (14, 0.6, 10), MAT["rockdark"])
box("SinkingRocks_FrontWall", C, (X0, -18.3, 5), (14, 0.6, 10), MAT["rockdark"])
for i in range(20):
    rnd = random.Random(600 + i)
    cone("SinkingRocks_Stalactite%02d" % i, C, (X0 + rnd.uniform(-5.5, 5.5), rnd.uniform(-16, 25), 9.4),
         rnd.uniform(0.25, 0.6), 0.0, rnd.uniform(1.0, 2.4), MAT["rockdark"], seg=5, rot=(PI, 0, 0), jit=0.05, seed=600 + i)
for i, (x, y) in enumerate(((-1.2, -9), (1.2, -6), (-1.0, -3), (1.3, 0), (-1.2, 3), (1.0, 6), (-0.4, 9.5))):
    rr = prop_root("V5_SinkRock_%02d" % (i + 1), ST, (X0 + x, y, 0), 0, "sink_rock")
    rr["sink_order"] = i + 1
    cone("V5_SinkRock_%02d_Mesh" % (i + 1), ST, (0, 0, 0.6), 0.8, 0.6, 1.0, MAT["rock"], seg=7, jit=0.1, seed=700 + i, parent=rr)
for i in range(22):
    rnd = random.Random(800 + i)
    flame_bat("V5_FlameBat_%02d" % (i + 1), ST, (X0 + rnd.uniform(-4, 4), rnd.uniform(20, 24), rnd.uniform(2.5, 6.5)), PI + rnd.uniform(-0.3, 0.3))
for i, y in enumerate((-13, -5, 3, 11)):
    light("SinkingRocks_LavaGlow%d" % i, LIGHTS[S], "POINT", (X0, y, 3.5), 1600, (1.0, 0.42, 0.12), 1.5)
light("SinkingRocks_Fill", LIGHTS[S], "AREA", (X0, -4, 9.6), 600, (1.0, 0.6, 0.35), 8.0)
spot(S, "Narrator", (X0 - 0.6, -13.5, 1.2), 0.0)
spot(S, "Max", (X0 + 0.6, -13.5, 1.2), 0.0)
spot(S, "Ledge", (X0, 13.2, 1.2), 0.0)

# 5 PearlChamber -------------------------------------------------------
S, X0 = "PearlChamber", SETS["PearlChamber"]; C = SETCOL[S]; ST = STORY[S]
cone("PearlChamber_Walls", C, (X0, 0, 7.5), 10, 10, 18, MAT["rockdark"], seg=16, jit=0.8, seed=41, caps=False)
cone("PearlChamber_Floor", C, (X0, 0, -0.2), 11.5, 11.5, 0.4, MAT["crust"], seg=16)
cone("PearlChamber_Ceiling", C, (X0, 0, 16.2), 11.5, 11.5, 0.8, MAT["rockdark"], seg=16)
ped = prop_root("V5_PearlRock", ST, (X0, 4, 0), 0, "pearl_rock")
cone("V5_PearlRock_A", ST, (0, 0, 0.6), 1.0, 0.7, 1.2, MAT["rock"], seg=7, jit=0.08, seed=42, parent=ped)
cone("V5_PearlRock_B", ST, (0, 0, 1.7), 0.72, 0.5, 1.0, MAT["rock"], seg=7, jit=0.06, seed=43, parent=ped)
cone("V5_PearlRock_C", ST, (0, 0, 2.6), 0.5, 0.35, 0.8, MAT["rock"], seg=7, jit=0.05, seed=44, parent=ped)
pearl = prop_root("V5_FirePearl", ST, (X0, 4, 3.25), 0, "fire_pearl")
ball("V5_FirePearl_Mesh", ST, (0, 0, 0), 0.32, MAT["pearl"], seg=24, ring=12, parent=pearl, smooth=True)
halo = bpy.data.materials.new("V5_PearlHalo"); ht = nt(halo); hn, hl = ht.nodes, ht.links
for n in list(hn):
    if n.type == "BSDF_PRINCIPLED":
        hn.remove(n)
hout = next(n for n in hn if n.type == "OUTPUT_MATERIAL")
hem = hn.new("ShaderNodeEmission"); hem.inputs["Color"].default_value = (1, 0.45, 0.05, 1); hem.inputs["Strength"].default_value = 3.0
htr = hn.new("ShaderNodeBsdfTransparent"); hmx = hn.new("ShaderNodeMixShader"); hmx.inputs[0].default_value = 0.25
hlw = hn.new("ShaderNodeLayerWeight"); hlw.inputs["Blend"].default_value = 0.6
hinv = hn.new("ShaderNodeMath"); hinv.operation = "MULTIPLY"; hinv.inputs[1].default_value = 0.55
hl.new(hlw.outputs["Facing"], hinv.inputs[0]); hl.new(hinv.outputs[0], hmx.inputs[0])
hl.new(htr.outputs[0], hmx.inputs[1]); hl.new(hem.outputs[0], hmx.inputs[2]); hl.new(hmx.outputs[0], hout.inputs["Surface"])
ball("V5_FirePearl_Halo", ST, (0, 0, 0), 0.6, halo, seg=24, ring=12, parent=pearl, smooth=True)
pl = light("V5_FirePearl_Light", ST, "POINT", (0, 0, 0), 600, (1.0, 0.65, 0.25), 0.25); pl.parent = pearl
cr = prop_root("V5_WallCracks", ST, (X0, 0, 0), 0, "wall_cracks")
for i in range(22):
    rnd = random.Random(900 + i); a = rnd.uniform(0, 2 * PI); z = rnd.uniform(1.0, 10)
    sub = empty("V5_WallCrack_%02d" % i, ST, (9.3 * math.cos(a), 9.3 * math.sin(a), z), (PI / 2, 0, a + PI / 2), 0.3, parent=cr)
    jagged("V5_WallCrack_%02d_Seg" % i, ST, sub, 4, 0.9, 0.1, MAT["lavabright"], 900 + i, PI / 2)
cc = prop_root("V5_CeilingCrack", ST, (X0 - 2.5, 0, 15.75), 0, "ceiling_crack")
jagged("V5_CeilingCrack_Seg", ST, cc, 6, 1.0, 0.18, MAT["lavabright"], 950, 0.0)
pour = prop_root("V5_LavaPour", ST, (X0, 0, 15.6), 0, "lava_pour")
cone("V5_LavaPour_Mesh", ST, (0, 0, -7.6), 0.9, 0.6, 15.2, MAT["lavabright"], seg=12, parent=pour)
for o in [pour] + list(pour.children):
    o.hide_viewport = True; o.hide_render = True; o["v5_hidden"] = True
for i, a in enumerate((0.3, 2.4, 4.4)):
    light("PearlChamber_Glow%d" % i, LIGHTS[S], "POINT", (X0 + 7 * math.cos(a), 7 * math.sin(a), 4), 2500, (1.0, 0.42, 0.12), 1.5)
light("PearlChamber_CoolFill", LIGHTS[S], "AREA", (X0, -5, 14.5), 800, (0.6, 0.7, 1.0), 6.0)
spot(S, "Narrator", (X0 - 0.6, 1.4, 0), 0.0)
spot(S, "Max", (X0 + 0.8, 1.1, 0), 0.0)

# 6 Backyard -------------------------------------------------------------
S, X0 = "Backyard", SETS["Backyard"]; C = SETCOL[S]; ST = STORY[S]
box("Backyard_Grass", C, (X0, -100, -0.1), (900, 900, 0.2), MAT["grass"])
box("Backyard_HouseL", C, (X0 - 3.8, 11.15, 3), (6.4, 6, 6), MAT["wall"])
box("Backyard_HouseR", C, (X0 + 3.8, 11.15, 3), (6.4, 6, 6), MAT["wall"])
box("Backyard_HouseMid", C, (X0, 11.15, 4.2), (1.2, 6, 3.6), MAT["wall"])
box("Backyard_HallBack", C, (X0, 10.6, 1.2), (1.2, 0.3, 2.4), MAT["hall"])
box("Backyard_HallFloor", C, (X0, 9.3, 0.02), (1.2, 2.6, 0.04), MAT["hall"])
for sx in (-1, 1):
    box("Backyard_Roof" + ("L" if sx < 0 else "R"), C, (X0, 11.15 + sx * 1.6, 7.1), (14.6, 3.6, 0.3), MAT["roof"], (-sx * 0.55, 0, 0))
    box("Backyard_Window" + ("L" if sx < 0 else "R"), C, (X0 + sx * 4, 8.13, 3.2), (2, 0.05, 1.4), MAT["window"])
hinge = prop_root("V5_BackDoor_Hinge", ST, (X0 - 0.6, 8.1, 0), 0, "back_door")
box("V5_BackDoor", ST, (0.6, 0, 1.1), (1.2, 0.08, 2.2), MAT["door"], parent=hinge)
ball("V5_BackDoor_Knob", ST, (1.05, -0.07, 1.05), 0.05, MAT["metal"], parent=hinge)
light("Backyard_HallLight", LIGHTS[S], "POINT", (X0, 9.6, 2.0), 150, (1.0, 0.8, 0.6), 0.3)
for i in range(13):
    box("Backyard_FenceL%02d" % i, C, (X0 - 12, -14 + i * 1.75, 0.7), (0.15, 1.6, 1.4), MAT["wood"])
    box("Backyard_FenceR%02d" % i, C, (X0 + 12, -14 + i * 1.75, 0.7), (0.15, 1.6, 1.4), MAT["wood"])
for i in range(14):
    box("Backyard_FenceB%02d" % i, C, (X0 - 11.4 + i * 1.75, -14.5, 0.7), (1.6, 0.15, 1.4), MAT["wood"])
tr = prop_root("V5_Trampoline", ST, (X0, -2, 0), 0, "trampoline")
cone("V5_Trampoline_Pad", ST, (0, 0, 0.8), 1.9, 1.9, 0.1, MAT["pad"], seg=24, parent=tr)
cone("V5_Trampoline_Mat", ST, (0, 0, 0.86), 1.55, 1.55, 0.04, MAT["tmat"], seg=24, parent=tr)
for i in range(6):
    a = i * PI / 3
    box("V5_Trampoline_Leg%d" % i, ST, (1.7 * math.cos(a), 1.7 * math.sin(a), 0.38), (0.08, 0.08, 0.76), MAT["metal"], parent=tr)
for i, (x, y) in enumerate(((-9, 4), (9, 3), (-9, -11))):
    cone("Backyard_TreeTrunk%d" % i, C, (X0 + x, y, 1.2), 0.3, 0.3, 2.4, MAT["trunk"], seg=6)
    ball("Backyard_TreeTop%d" % i, C, (X0 + x, y, 3.5), 1.8, MAT["leaf"], seg=8, ring=6)
box("Backyard_RoadA", C, (X0, -52, 0.03), (120, 5, 0.06), MAT["road"])
box("Backyard_RoadB", C, (X0, -86, 0.03), (120, 5, 0.06), MAT["road"])
box("Backyard_RoadC", C, (X0 - 6, -70, 0.03), (5, 50, 0.06), MAT["road"])
k = 0
for gx in range(-5, 6):
    for gy, yy in enumerate((-44, -60, -78, -96)):
        x = gx * 10
        if 6 <= x <= 34 and -80 <= yy <= -58:
            continue
        if abs(x + 6) < 5:
            continue
        rnd = random.Random(1000 + k); k += 1
        w_, d_, h_ = rnd.uniform(5, 7.5), rnd.uniform(5, 7), rnd.uniform(3.5, 6)
        box("Town_House%02d" % k, C, (X0 + x, yy, h_ / 2), (w_, d_, h_), HOUSE_COLS[k % len(HOUSE_COLS)])
        box("Town_Roof%02d" % k, C, (X0 + x, yy, h_ + 0.4), (w_ + 0.5, d_ + 0.5, 0.8), MAT["roof"])
box("Town_Mall", C, (X0 + 20, -70, 4), (24, 14, 8), MAT["mall"])
cu = bpy.data.curves.new("V5_MallSign", "FONT"); cu.body = "MALL"; cu.size = 3.0; cu.extrude = 0.15; cu.align_x = "CENTER"
sign = bpy.data.objects.new("V5_MallSign", cu); STORY[S].objects.link(sign)
sign.location = (X0 + 20, -62.85, 5.0); sign.rotation_euler = (PI / 2, 0, PI); cu.materials.append(MAT["sign"])
far = [(30, 0), (24, 8), (16, 18), (9, 24), (6.5, 25), (5.5, 23), (0, 23)]
volcano("Backyard_FarVolcano", C, (X0, -190, 0), far, MAT["volcano"], 24, 1.0, 2)
cone("Backyard_FarVolcanoLava", C, (X0, -190, 23.2), 5.6, 5.6, 0.3, MAT["lavabright"], seg=16)
spot(S, "Narrator", (X0 - 0.5, -2, 0.88), PI)
spot(S, "Max", (X0 + 0.6, -2.2, 0.88), PI)
spot(S, "Mom", (X0, 8.7, 0), PI)

# PBR pass (environments-sets-assets): Poly Haven materials + lava cracks, credits
_pbr = {"__name__": "lib"}
exec(open(r"D:\Nexe\Roblox Video 5\08_short\scripts\11_v5_pbr.py", encoding="utf-8").read(), _pbr)
PBR_DONE, PBR_FAILED = _pbr["apply_pbr"]()
bpy.ops.file.make_paths_relative()
bpy.ops.wm.save_mainfile()
result = {s: len(SETCOL[s].all_objects) for s in SETS}
result["pbr_failed"] = PBR_FAILED
result["props"] = sorted({o.name for s in SETS for o in STORY[s].objects if "v5prop" in o and o.parent is None and not o.name[-2:].isdigit()})
result["fish"] = len([o for o in bpy.data.objects if o.get("v5prop") == "lava_fish"])
result["bats"] = len([o for o in bpy.data.objects if o.get("v5prop") == "flame_bat"])
result["file"] = bpy.data.filepath
