"""Flame bats, kid-friendly redesign (Video 5). Keeps every V5_FlameBat_NN root (its flight keys from 24c) and rebuilds
its parts: round purple body + lighter belly, pointy ears, big white eyes with pupils and a highlight, two little fangs,
a flame tuft on the head, and scalloped bat wings (purple -> glowing orange) pivoting at the shoulder, named
_WingL/_WingR so 24c_v5_story.py keys the flap on them. Run 24c after this. Re-runnable."""
# BUILD_TAG = v5-10c-a
import bmesh
import bpy
from mathutils import Vector


def mat(name, col, rough=0.5, emit=None, es=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
    b.inputs["Emission Strength"].default_value = es
    m.diffuse_color = (*col, 1)
    return m


M = {"body": mat("V5_Bat2_Body", (0.42, 0.1, 0.72), 0.45), "belly": mat("V5_Bat2_Belly", (0.78, 0.5, 0.95), 0.5),
     "white": mat("V5_Bat2_EyeWhite", (1, 1, 1), 0.2), "pupil": mat("V5_Bat2_Pupil", (0.01, 0.01, 0.02), 0.2),
     "shine": mat("V5_Bat2_Shine", (1, 1, 1), 0.1, (1, 1, 1), 3.0), "fang": mat("V5_Bat2_Fang", (1, 1, 0.95), 0.3),
     "ear": mat("V5_Bat2_EarIn", (1.0, 0.4, 0.75), 0.5),
     "wing": None, "flame": mat("V5_Bat2_Flame", (1.0, 0.55, 0.05), 0.4, (1.0, 0.45, 0.05), 5.0)}

# wing: purple membrane with a glowing orange edge (gradient along local X)
wm = bpy.data.materials.get("V5_Bat2_Wing") or bpy.data.materials.new("V5_Bat2_Wing")
nt = wm.node_tree; N, L = nt.nodes, nt.links
for n in [n for n in N if n.type != "OUTPUT_MATERIAL"]:
    N.remove(n)
out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
b = N.new("ShaderNodeBsdfPrincipled"); L.new(b.outputs[0], out.inputs[0])
tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
ab = N.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"; L.new(sep.outputs[0], ab.inputs[0])
mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.2; mr.inputs["From Max"].default_value = 0.55
L.new(ab.outputs[0], mr.inputs["Value"])
rp = N.new("ShaderNodeValToRGB"); e = rp.color_ramp.elements
e[0].color = (0.45, 0.12, 0.8, 1); e[1].color = (1.0, 0.45, 0.08, 1)
L.new(mr.outputs["Result"], rp.inputs["Fac"]); L.new(rp.outputs["Color"], b.inputs["Base Color"])
L.new(rp.outputs["Color"], b.inputs["Emission Color"])
em = N.new("ShaderNodeMath"); em.operation = "MULTIPLY"; em.inputs[1].default_value = 2.5
L.new(mr.outputs["Result"], em.inputs[0]); L.new(em.outputs[0], b.inputs["Emission Strength"])
b.inputs["Roughness"].default_value = 0.5
wm.diffuse_color = (0.6, 0.2, 0.8, 1)
M["wing"] = wm


def mk(name, bm, m, col, parent, loc=(0, 0, 0), rot=(0, 0, 0), smooth=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    me.materials.append(m)
    o = bpy.data.objects.new(name, me); col.objects.link(o)
    o.parent = parent; o.location = loc; o.rotation_euler = rot
    return o


def ball(r, sx=1, sy=1, sz=1, seg=16):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts); return bm


def cone(r, d, seg=8, down=False):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=0.0, depth=d)
    bmesh.ops.translate(bm, vec=(0, 0, d / 2), verts=bm.verts)
    if down:
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=__import__("mathutils").Matrix.Rotation(3.14159, 3, "X"))
    return bm


WING = [(0.0, 0.10), (0.16, 0.20), (0.34, 0.26), (0.52, 0.16), (0.58, 0.04), (0.47, -0.02), (0.42, 0.05),
        (0.33, -0.05), (0.27, 0.03), (0.18, -0.06), (0.11, 0.01), (0.0, -0.04)]


def wing(side):
    bm = bmesh.new()
    vs = [bm.verts.new((side * x, 0.0, z)) for x, z in WING]
    f = bm.faces.new(vs if side > 0 else vs[::-1])
    ex = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(0, 0.012, 0), verts=[v for v in ex["geom"] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


bats = sorted([o for o in bpy.data.objects if o.get("v5prop") == "flame_bat"], key=lambda o: o.name)
for root in bats:
    col = root.users_collection[0]
    for ch in list(root.children_recursive):
        d = ch.data
        bpy.data.objects.remove(ch, do_unlink=True)
        if d and d.users == 0:
            bpy.data.meshes.remove(d)
    n = root.name
    mk(n + "_Body", ball(0.17, 1, 0.95, 1.08), M["body"], col, root)
    mk(n + "_Belly", ball(0.12, 0.85, 0.4, 0.9), M["belly"], col, root, (0, 0.11, -0.04))
    for sx, t in ((-1, "L"), (1, "R")):
        mk(n + "_Ear" + t, cone(0.065, 0.17, 4), M["body"], col, root, (sx * 0.08, 0.0, 0.13), (0, sx * 0.35, 0), False)
        mk(n + "_EarIn" + t, cone(0.035, 0.1, 4), M["ear"], col, root, (sx * 0.08, 0.035, 0.16), (0, sx * 0.35, 0), False)
        mk(n + "_Eye" + t, ball(0.058, 1, 0.6, 1.1), M["white"], col, root, (sx * 0.065, 0.13, 0.05))
        mk(n + "_Pupil" + t, ball(0.03, 1, 0.5, 1.1), M["pupil"], col, root, (sx * 0.06, 0.165, 0.045))
        mk(n + "_Shine" + t, ball(0.011), M["shine"], col, root, (sx * 0.05, 0.18, 0.065))
        mk(n + "_Fang" + t, cone(0.016, 0.045, 6, down=True), M["fang"], col, root, (sx * 0.025, 0.155, -0.03), smooth=False)
        mk(n + "_Wing" + t, wing(sx), M["wing"], col, root, (sx * 0.12, -0.01, 0.03), smooth=False)
    mk(n + "_Flame", cone(0.05, 0.14, 8), M["flame"], col, root, (0, -0.02, 0.18), (-0.3, 0, 0))
bpy.ops.wm.save_mainfile()
result = {"bats": len(bats)}
