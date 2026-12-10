"""Narrator v2 look (red hoodie, black cargo pants, red/white sneakers, spiky black-red hair,
sunglasses on the head, headphones round the neck, red X on the cheek, signature grin).

Keeps the rig, the animation and the face-expression system. Run with STAGE:
    "look"     textures, signature face, cheek mark, 3D accessories (re-runnable)
    "preview"  renders front / 3-quarter / back-3-quarter in a temporary scene to
               renders/narrator_v2/preview_*.png, then removes that scene
    "restore"  back to the v1 look (old shirt/pants images, face 51, accessories hidden)
Accessories live in CHR_Narrator/Narrator_V2_Acc and are parented to the Head / torso / leg / foot
bones, so they follow every pose.
"""
import csv
import math
import os
import random
import shutil

import bmesh
import bpy
from mathutils import Matrix, Vector

STAGE = globals().get("STAGE", "look")
SHORT = r"D:\Nexe\Roblox Video 1\08_short"
TEX = os.path.join(SHORT, "tex", "narrator_v2")
SEQ = os.path.join(SHORT, "tex", "faces_seq")
IDX = os.path.join(SHORT, "tex", "faces_index.csv")
OLD_GRIN = 51          # "Cheerful Grin", the narrator's default happy face
SIG_NAME = "Narrator Signature Grin"

rig = bpy.data.objects["RIG_Narrator"]
col = bpy.data.collections["CHR_Narrator"]
mat = bpy.data.materials["MAT_Narrator"]
nt = mat.node_tree
head = bpy.data.objects["Narrator_Head"]
torso = bpy.data.objects["Narrator_Torso"]
legR, legL = bpy.data.objects["Narrator_RightLeg"], bpy.data.objects["Narrator_LeftLeg"]
report = {"stage": STAGE}


def face_fcurves():
    out = []
    act = rig.animation_data.action
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                out += [fc for fc in cb.fcurves if fc.data_path == '["face"]']
    return out


def signature_index():
    rows = list(csv.reader(open(IDX, encoding="utf-8")))
    for r in rows[1:]:
        if r[1] == SIG_NAME:
            return int(r[0])
    n = max(int(r[0]) for r in rows[1:]) + 1
    shutil.copyfile(os.path.join(TEX, "face_narrator_signature.png"), os.path.join(SEQ, f"face_{n:04d}.png"))
    with open(IDX, "a", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerow([n, SIG_NAME])
    return n


# ------------------------------------------------------------------ materials for accessories
def principled(name, rgb, rough=0.5, metal=0.0, coat=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    m.diffuse_color = (*rgb, 1)
    return m


def hair_material():
    m = bpy.data.materials.get("MAT_NV2_Hair") or bpy.data.materials.new("MAT_NV2_Hair")
    m.use_nodes = True
    t = m.node_tree; t.nodes.clear()
    out = t.nodes.new("ShaderNodeOutputMaterial"); out.location = (500, 0)
    b = t.nodes.new("ShaderNodeBsdfPrincipled"); b.location = (200, 0)
    b.inputs["Roughness"].default_value = 0.5
    b.inputs["Coat Weight"].default_value = 0.08
    t.links.new(b.outputs[0], out.inputs[0])
    attr = t.nodes.new("ShaderNodeAttribute"); attr.attribute_name = "tip"; attr.location = (-500, 0)
    ramp = t.nodes.new("ShaderNodeValToRGB"); ramp.location = (-250, 0)
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.52, (0.012, 0.010, 0.012, 1)
    e[1].position, e[1].color = 0.92, (0.62, 0.015, 0.02, 1)
    t.links.new(attr.outputs["Fac"], ramp.inputs[0])
    t.links.new(ramp.outputs[0], b.inputs["Base Color"])
    return m


def knit_red():
    m = bpy.data.materials.get("MAT_NV2_HoodKnit") or bpy.data.materials.new("MAT_NV2_HoodKnit")
    m.use_nodes = True
    t = m.node_tree; t.nodes.clear()
    out = t.nodes.new("ShaderNodeOutputMaterial"); out.location = (500, 0)
    b = t.nodes.new("ShaderNodeBsdfPrincipled"); b.location = (200, 0)
    b.inputs["Base Color"].default_value = (0.40, 0.008, 0.012, 1)
    b.inputs["Roughness"].default_value = 0.8
    b.inputs["Sheen Weight"].default_value = 0.4
    t.links.new(b.outputs[0], out.inputs[0])
    tex = t.nodes.new("ShaderNodeTexNoise"); tex.location = (-400, -200)
    tex.inputs["Scale"].default_value = 180
    bump = t.nodes.new("ShaderNodeBump"); bump.location = (-100, -200)
    bump.inputs["Strength"].default_value = 0.25
    t.links.new(tex.outputs["Fac"], bump.inputs["Height"])
    t.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


# ------------------------------------------------------------------ geometry helpers
def new_obj(name, bm, mats, parent_col):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    for m in mats:
        me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    parent_col.objects.link(o)
    o["nv2"] = True
    return o


def frame_basis(o_center, R, F, U):
    """Matrix whose x=R, y=F, z=U columns, origin o_center."""
    M = Matrix.Identity(4)
    for i in range(3):
        M[i][0], M[i][1], M[i][2] = R[i], F[i], U[i]
        M[i][3] = o_center[i]
    return M


def rounded_box(bm, M, sx, sy, sz, mat_index=0):
    res = bmesh.ops.create_cube(bm, size=1.0)
    vs = res["verts"]
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=vs)
    bmesh.ops.transform(bm, matrix=M, verts=vs)
    for f in {f for v in vs for f in v.link_faces}:
        f.material_index = mat_index
    return vs


def cylinder(bm, M, r, depth, segs=24, mat_index=0):
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r, depth=depth)
    vs = res["verts"]
    bmesh.ops.transform(bm, matrix=M, verts=vs)
    for f in {f for v in vs for f in v.link_faces}:
        f.material_index = mat_index
    return vs


def bevel_mod(o, w=0.006, segs=3):
    m = o.modifiers.new("Bevel", "BEVEL"); m.width = w; m.segments = segs; m.limit_method = "ANGLE"
    return m


def parent_keep(o, parent_obj=None, bone=None):
    mw = o.matrix_world.copy()
    if bone:
        o.parent = rig; o.parent_type = "BONE"; o.parent_bone = bone
    else:
        o.parent = parent_obj; o.parent_type = "OBJECT"
    bpy.context.view_layer.update()
    o.matrix_world = mw


def bbox_world(o):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg)
    cs = [ev.matrix_world @ Vector(c) for c in ev.bound_box]
    lo = Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs)))
    hi = Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs)))
    return lo, hi


def oriented(o, Rt, F, U):
    """Centre (world) and half sizes along the character's right / front / up axes."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    M = ev.matrix_world
    xs, ys, zs = [], [], []
    for v in me.vertices:
        p = M @ v.co
        xs.append(p.dot(Rt)); ys.append(p.dot(F)); zs.append(p.dot(U))
    ev.to_mesh_clear()
    cx, cy, cz = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2
    return (Rt * cx + F * cy + U * cz), (max(xs) - cx, max(ys) - cy, max(zs) - cz), min(zs), max(zs)


def spike(bm, base, direction, length, width, depth, bend, curl_axis, tip_attr, segs=7, sides=6):
    """Flattened, curved, tapering strand. 'tip' attribute 0 at base -> 1 at the tip."""
    d = direction.normalized()
    side = d.cross(curl_axis)
    if side.length < 1e-4:
        side = d.orthogonal()
    side.normalize()
    up = side.cross(d).normalized()
    rings = []
    for i in range(segs + 1):
        t = i / segs
        ang = bend * t * t
        dd = (d * math.cos(ang) + up * math.sin(ang)).normalized()
        c = base + d * (length * t) + up * (length * 0.5 * math.sin(ang) * t)
        rad_w = width * (1 - t) ** 0.9 + 0.0015
        rad_d = depth * (1 - t) ** 0.9 + 0.001
        ring = []
        for k in range(sides):
            a = 2 * math.pi * k / sides
            p = c + side * (math.cos(a) * rad_w) + up * (math.sin(a) * rad_d)
            v = bm.verts.new(p)
            v[tip_attr] = t
            ring.append(v)
        rings.append(ring)
    for i in range(segs):
        for k in range(sides):
            a, b = rings[i][k], rings[i][(k + 1) % sides]
            c2, d2 = rings[i + 1][(k + 1) % sides], rings[i + 1][k]
            bm.faces.new((a, b, c2, d2))
    bm.faces.new(list(reversed(rings[0])))
    tipv = bm.verts.new(base + d * length * 1.02 + up * (length * 0.5 * math.sin(bend)))
    tipv[tip_attr] = 1.0
    for k in range(sides):
        bm.faces.new((rings[-1][k], rings[-1][(k + 1) % sides], tipv))


# ======================================================================== look
if STAGE == "look":
    # ---- signature face: replaces the old default grin in the narrator's keys
    sig = signature_index()
    changed = 0
    for fc in face_fcurves():
        for k in fc.keyframe_points:
            if int(round(k.co[1])) == OLD_GRIN:
                k.co[1] = sig; k.handle_left[1] = sig; k.handle_right[1] = sig; changed += 1
        fc.update()
    rig["face_v1_default"] = OLD_GRIN
    rig["face_v2_default"] = sig
    report["signature_face"] = sig
    report["face_keys_swapped"] = changed

    # ---- clothing templates
    for node, fn in (("Shirt", "narrator_shirt_v2.png"), ("Pants", "narrator_pants_v2.png")):
        n = nt.nodes[node]
        if "v1_image" not in mat:
            mat[f"v1_{node}"] = n.image.filepath
        img = bpy.data.images.load(os.path.join(TEX, fn), check_existing=True)
        img.reload()
        img.alpha_mode = "STRAIGHT"
        n.image = img
        n.interpolation = "Cubic"
    mat["v1_image"] = True

    # ---- cheek mark over every expression (face UV, head only)
    for nm in ("NV2_Mark", "NV2_MarkMul", "NV2_MarkMix"):
        if nm in nt.nodes:
            nt.nodes.remove(nt.nodes[nm])
    mk = nt.nodes.new("ShaderNodeTexImage"); mk.name = "NV2_Mark"; mk.location = (200, -600)
    mk.image = bpy.data.images.load(os.path.join(TEX, "narrator_cheek_mark.png"), check_existing=True)
    mk.image.reload(); mk.image.alpha_mode = "STRAIGHT"
    mk.extension = "CLIP"
    nt.links.new(nt.nodes["UV Map.001"].outputs["UV"], mk.inputs["Vector"])
    mul = nt.nodes.new("ShaderNodeMath"); mul.name = "NV2_MarkMul"; mul.operation = "MULTIPLY"; mul.location = (450, -600)
    nt.links.new(mk.outputs["Alpha"], mul.inputs[0])
    nt.links.new(nt.nodes["Attribute.002"].outputs["Fac"], mul.inputs[1])
    mix = nt.nodes.new("ShaderNodeMix"); mix.name = "NV2_MarkMix"; mix.data_type = "RGBA"; mix.location = (650, -400)
    bsdf = nt.nodes["Principled BSDF"]
    nt.links.new(mul.outputs[0], mix.inputs[0])
    nt.links.new(nt.nodes["Mix.002"].outputs[2], mix.inputs[6])
    nt.links.new(mk.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])

    # ---- 3D accessories, built at the rest pose
    acc = bpy.data.collections.get("Narrator_V2_Acc") or bpy.data.collections.new("Narrator_V2_Acc")
    if acc.name not in [c.name for c in col.children]:
        col.children.link(acc)
    user_hair = [o for o in acc.objects if o.get("user_hair")]
    for o in list(acc.objects):
        if not o.get("user_hair"):
            bpy.data.objects.remove(o, do_unlink=True)
    pose_was = rig.data.pose_position
    rig.data.pose_position = "REST"
    bpy.context.view_layer.update()
    try:
        RM = rig.matrix_world.to_3x3()
        hb = rig.data.bones["Head"]
        F = -(RM @ hb.matrix_local.to_3x3() @ Vector((0, 0, 1))).normalized()
        U = (RM @ Vector((0, 0, 1))).normalized()
        F = (F - U * F.dot(U)).normalized()
        Rt = F.cross(U).normalized()               # character's right
        C, (hx, hy, hz), _, _ = oriented(head, Rt, F, U)
        T, (tx, ty, tz), _, ttop = oriented(torso, Rt, F, U)
        report["head"] = {"half": [round(hx, 3), round(hy, 3), round(hz, 3)], "torso": [round(tx, 3), round(ty, 3), round(tz, 3)], "F": [round(v, 2) for v in F]}

        m_hair = hair_material()
        m_lens = principled("MAT_NV2_Lens", (0.01, 0.01, 0.012), rough=0.06, coat=1.0)
        m_frame = principled("MAT_NV2_GlassFrame", (0.05, 0.05, 0.055), rough=0.3, metal=0.6)
        m_white = principled("MAT_NV2_PhoneWhite", (0.86, 0.86, 0.86), rough=0.32, coat=0.4)
        m_black = principled("MAT_NV2_PhoneBlack", (0.015, 0.015, 0.017), rough=0.45)
        m_hood = knit_red()
        m_cargo = principled("MAT_NV2_Cargo", (0.022, 0.022, 0.025), rough=0.85)
        m_sole = principled("MAT_NV2_Sole", (0.80, 0.80, 0.78), rough=0.6)
        m_shoe = principled("MAT_NV2_ShoeRed", (0.45, 0.01, 0.015), rough=0.45)

        # ---- hair: scalp cap + ~60 spikes (skipped when the user's hair is on; see 44_narrator_hair.py)
        bm = bmesh.new()
        tip = bm.verts.layers.float.new("tip")
        HB = frame_basis(C, Rt, F, U)
        # cap
        cap = bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=16, radius=1.0)["verts"]
        keep = []
        for v in cap:
            x, y, z = v.co
            v[tip] = 0.0
            zmin = 0.1 + 0.42 * max(y, 0) - 0.85 * max(-y, 0)
            keep.append(z >= zmin)
        bmesh.ops.delete(bm, geom=[v for v, k in zip(cap, keep) if not k], context="VERTS")
        capv = [v for v in bm.verts]
        def sq(c, pw=0.6):
            return math.copysign(abs(c) ** pw, c)
        for v in capv:
            v.co = HB @ Vector((sq(v.co.x) * (hx + 0.022), sq(v.co.y) * (hy + 0.022), sq(v.co.z) * (hz + 0.014) + 0.012))
        rnd = random.Random(11)

        def P(az, el, out=0.0):
            """point on the cap: azimuth around U from the front (deg), elevation (deg)."""
            a, e = math.radians(az), math.radians(el)
            local = Vector((sq(math.sin(a) * math.cos(e)) * (hx + 0.02 + out), sq(math.cos(a) * math.cos(e)) * (hy + 0.02 + out),
                            sq(math.sin(e)) * (hz + 0.012 + out) + 0.012))
            n = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
            return HB @ local, (Rt * n.x + F * n.y + U * n.z).normalized()

        n_sp = 0
        # crown and back spikes: up and backwards, fanned
        for i in range(30):
            az = rnd.uniform(-180, 180)
            if abs(az) < 50:
                continue
            el = rnd.uniform(5, 70)
            base, nrm = P(az, el, -0.015)
            d = (nrm * 0.75 + U * 0.5 - F * 0.45).normalized()
            spike(bm, base, d, rnd.uniform(0.12, 0.19), rnd.uniform(0.05, 0.068), rnd.uniform(0.018, 0.026),
                  rnd.choice((-1, 1)) * rnd.uniform(0.5, 1.1), U, tip); n_sp += 1
        # back and nape: swept down and back so no bare cap shows
        for i in range(16):
            az = 180 + rnd.uniform(-60, 60); el = rnd.uniform(-50, 15)
            base, nrm = P(az, el, -0.015)
            d = (nrm * 0.7 - U * 0.45 - F * 0.35).normalized()
            spike(bm, base, d, rnd.uniform(0.09, 0.14), rnd.uniform(0.055, 0.07), 0.022, rnd.uniform(-0.8, 0.8), U, tip); n_sp += 1
        # top spikes pointing up and slightly forward
        for i in range(10):
            az = rnd.uniform(-55, 55); el = rnd.uniform(55, 85)
            base, nrm = P(az, el, -0.012)
            d = (U * 0.85 + nrm * 0.35 + F * 0.15).normalized()
            spike(bm, base, d, rnd.uniform(0.11, 0.17), 0.058, 0.022, rnd.uniform(-0.5, 0.5), Rt, tip); n_sp += 1
        # side spikes over the ears: outwards and down
        for s in (-1, 1):
            for i in range(5):
                az = s * rnd.uniform(70, 115); el = rnd.uniform(-5, 30)
                base, nrm = P(az, el, -0.012)
                d = (nrm * 0.8 - U * 0.45 - F * 0.1).normalized()
                spike(bm, base, d, rnd.uniform(0.08, 0.11), 0.05, 0.02, 0.4 * s, F, tip); n_sp += 1
        # bangs: forward and down over the forehead, tips stop above the eyebrows
        for i, az in enumerate((-46, -30, -14, 2, 18, 34, 48)):
            base, nrm = P(az, 40, -0.008)
            d = (F * 0.75 - U * 0.55 + Rt * (0.25 if az < 0 else -0.25) * (1 if i % 2 else -0.5)).normalized()
            spike(bm, base, d, rnd.uniform(0.06, 0.08), 0.05, 0.018, rnd.uniform(0.6, 1.0), Rt, tip); n_sp += 1
        if user_hair:
            bm.free()
            report["hair"] = "user hair kept (44_narrator_hair.py)"
        else:
            hair = new_obj("Narrator_Hair", bm, [m_hair], acc)
            for p in hair.data.polygons:
                p.use_smooth = True
            hair.modifiers.new("Smooth", "SUBSURF").levels = 1
            hair.modifiers["Smooth"].render_levels = 1
            parent_keep(hair, head)
            report["hair_spikes"] = n_sp

        # ---- sunglasses pushed up on the hair, above the forehead
        bm = bmesh.new()
        tilt = Matrix.Rotation(math.radians(14), 4, Rt)   # lenses lean back, arms run down the hair
        gc = C + F * (hy + 0.05) + U * (hz * 0.82)
        GB = Matrix.Translation(gc) @ tilt @ frame_basis(Vector((0, 0, 0)), Rt, F, U)
        for s in (-1, 1):
            rounded_box(bm, GB @ Matrix.Translation((s * 0.052, 0.0, 0)), 0.088, 0.012, 0.042, 0)
            rounded_box(bm, GB @ Matrix.Translation((s * 0.052, -0.004, 0.022)), 0.094, 0.016, 0.01, 1)
            rounded_box(bm, GB @ Matrix.Translation((s * 0.101, -0.07, 0.012)), 0.008, 0.14, 0.01, 1)
        rounded_box(bm, GB @ Matrix.Translation((0, -0.002, 0.016)), 0.03, 0.012, 0.008, 1)
        glasses = new_obj("Narrator_Sunglasses", bm, [m_lens, m_frame], acc)
        bevel_mod(glasses, 0.004, 2)
        parent_keep(glasses, head)

        # ---- headphones round the neck (on the torso)
        bm = bmesh.new()
        neck_c = T + U * (ttop - T.dot(U)) + F * 0.03
        for s in (-1, 1):
            cup_c = neck_c + Rt * (s * 0.105) + F * (ty * 0.55) - U * 0.035
            yaw = Matrix.Rotation(math.radians(s * 58), 4, U)
            CB = Matrix.Translation(cup_c) @ yaw @ frame_basis(Vector((0, 0, 0)), Rt, F, U) @ Matrix.Rotation(math.radians(90), 4, "Y")
            cylinder(bm, CB, 0.062, 0.05, mat_index=0)                                       # white cup
            cylinder(bm, CB @ Matrix.Translation((0, 0, s * 0.027)), 0.050, 0.008, mat_index=1)  # black ring
            cylinder(bm, CB @ Matrix.Translation((0, 0, s * 0.032)), 0.040, 0.006, mat_index=0)  # white cap
            rounded_box(bm, CB @ Matrix.Translation((0, 0, s * 0.036)), 0.034, 0.034, 0.004, 1)  # square ring
            rounded_box(bm, CB @ Matrix.Translation((0, 0, s * 0.038)), 0.020, 0.020, 0.004, 0)
            cylinder(bm, CB @ Matrix.Translation((0, 0, -s * 0.028)), 0.052, 0.012, mat_index=1)  # cushion
        # band behind the neck
        band = bmesh.ops.create_circle(bm, segments=32, radius=1.0)["verts"]
        bmesh.ops.delete(bm, geom=band, context="VERTS")
        bverts = []
        for i in range(17):
            a = math.radians(-10 + 200 * i / 16)
            p = neck_c + Rt * (math.cos(a) * 0.12) - F * (math.sin(a) * 0.10 - 0.035) + U * (-0.01 + 0.025 * math.sin(a))
            bverts.append(p)
        for i in range(len(bverts) - 1):
            seg = bmesh.ops.create_cone(bm, cap_ends=False, segments=10, radius1=0.013, radius2=0.013,
                                        depth=(bverts[i + 1] - bverts[i]).length)
            mid = (bverts[i] + bverts[i + 1]) / 2
            rot = (bverts[i + 1] - bverts[i]).to_track_quat("Z", "Y").to_matrix().to_4x4()
            bmesh.ops.transform(bm, matrix=Matrix.Translation(mid) @ rot, verts=seg["verts"])
            for f in {f for v in seg["verts"] for f in v.link_faces}:
                f.material_index = 0 if 3 < i < 12 else 1
        phones = new_obj("Narrator_Headphones", bm, [m_white, m_black], acc)
        for p in phones.data.polygons:
            p.use_smooth = True
        bevel_mod(phones, 0.003, 2)
        parent_keep(phones, bone="Uppertorso")

        # ---- hood rolled round the back of the neck
        bm = bmesh.new()
        tor = bmesh.ops.create_cone(bm, cap_ends=False, segments=1, radius1=0.1, radius2=0.1, depth=0.1)
        bmesh.ops.delete(bm, geom=tor["verts"], context="VERTS")
        rings = []
        NS, NR = 20, 10
        for i in range(NS + 1):
            a = math.radians(-35 + 250 * i / NS)       # wraps the back and sides
            ctr = neck_c + Rt * (math.cos(a) * 0.15) - F * (math.sin(a) * 0.11 + 0.02) + U * 0.015
            tang = (Rt * -math.sin(a) - F * math.cos(a)).normalized()
            outv = (ctr - neck_c); outv = (outv - U * outv.dot(U)).normalized()
            r = 0.042 * (0.55 + 0.45 * math.sin(math.pi * i / NS))
            ring = []
            for k in range(NR):
                b = 2 * math.pi * k / NR
                ring.append(bm.verts.new(ctr + outv * (math.cos(b) * r) + U * (math.sin(b) * r * 0.8)))
            rings.append(ring)
        for i in range(NS):
            for k in range(NR):
                bm.faces.new((rings[i][k], rings[i][(k + 1) % NR], rings[i + 1][(k + 1) % NR], rings[i + 1][k]))
        hood = new_obj("Narrator_Hood", bm, [m_hood], acc)
        for p in hood.data.polygons:
            p.use_smooth = True
        parent_keep(hood, bone="Uppertorso")

        # ---- cargo pockets (outer thighs) and sneaker soles / toe caps
        for leg, side, ub, fb in ((legR, 1, "Upperleg.R", "Foot.R"), (legL, -1, "Upperleg.L", "Foot.L")):
            Lc, (lx, ly, lz), lbot, ltop = oriented(leg, Rt, F, U)
            bm = bmesh.new()
            pc = Lc + Rt * (side * (lx + 0.010)) + U * (lz * 0.05)
            PB = frame_basis(pc, Rt, F, U)
            rounded_box(bm, PB, 0.022, ly * 1.05, 0.13, 0)
            rounded_box(bm, PB @ Matrix.Translation((side * 0.004, 0, 0.07)), 0.028, ly * 1.12, 0.035, 0)
            pocket = new_obj(f"Narrator_CargoPocket_{'R' if side > 0 else 'L'}", bm, [m_cargo], acc)
            bevel_mod(pocket, 0.005, 2)
            parent_keep(pocket, bone=ub)
            bm = bmesh.new()
            sc = Lc + U * (lbot - Lc.dot(U)) + F * 0.012
            SB = frame_basis(sc + U * 0.016, Rt, F, U)
            rounded_box(bm, frame_basis(sc + U * 0.012, Rt, F, U), lx * 2 + 0.010, ly * 2 + 0.022, 0.026, 0)
            sole = new_obj(f"Narrator_Sneaker_{'R' if side > 0 else 'L'}", bm, [m_sole, m_shoe], acc)
            bevel_mod(sole, 0.008, 3)
            parent_keep(sole, bone=fb)
    finally:
        rig.data.pose_position = pose_was
        bpy.context.view_layer.update()
    for o in acc.objects:
        o.hide_render = False; o.hide_viewport = False
    report["accessories"] = sorted(o.name for o in acc.objects)
    report["acc_faces"] = sum(len(o.data.polygons) for o in acc.objects)

# ======================================================================== preview
if STAGE == "preview":
    OUT = os.path.join(SHORT, "renders", "narrator_v2")
    os.makedirs(OUT, exist_ok=True)
    src = bpy.context.scene
    pv = bpy.data.scenes.new("NARRATOR_PREVIEW")
    pv.collection.children.link(col)
    pv.render.engine = "CYCLES"
    pv.cycles.samples = globals().get("SAMPLES", 96)
    pv.cycles.use_denoising = True
    pv.render.resolution_x, pv.render.resolution_y = 1080, 1350
    pv.render.resolution_percentage = 60
    pv.view_settings.view_transform = src.view_settings.view_transform
    pv.view_settings.look = src.view_settings.look
    pv.frame_current = src.frame_current
    w = bpy.data.worlds.new("NV2_PreviewWorld"); w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.55, 0.62, 0.72, 1); bg.inputs[1].default_value = 0.3
    pv.world = w
    made = []
    fcs = face_fcurves()
    for fc in fcs:
        fc.mute = True
    pose_was = rig.data.pose_position
    rig.data.pose_position = "REST"
    face_was = rig.get("face")
    rig["face"] = rig.get("face_v2_default", 51)
    stats = {}
    try:
        win = bpy.context.window or bpy.context.window_manager.windows[0]
        win.scene = pv
        bpy.context.view_layer.update()
        RM = rig.matrix_world.to_3x3()
        F = -(RM @ rig.data.bones["Head"].matrix_local.to_3x3() @ Vector((0, 0, 1))).normalized()
        U = Vector((0, 0, 1)); F = (F - U * F.dot(U)).normalized(); Rt = F.cross(U)
        lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
        for o in col.all_objects:
            if o.type == "MESH" and not o.hide_render and o.name.startswith("Narrator_") and len(o.data.polygons):
                a, b = bbox_world(o)
                lo = Vector(map(min, lo, a)); hi = Vector(map(max, hi, b))
        ctr = (lo + hi) / 2
        floor = bpy.data.objects.new("NV2_Floor", bpy.data.meshes.new("NV2_Floor"))
        bmf = bmesh.new(); bmesh.ops.create_grid(bmf, x_segments=1, y_segments=1, size=6); bmf.to_mesh(floor.data); bmf.free()
        floor.location = (ctr.x, ctr.y, lo.z)
        floor.data.materials.append(principled("MAT_NV2_PreviewFloor", (0.5, 0.55, 0.62), rough=0.7))
        pv.collection.objects.link(floor); made.append(floor)

        def light(name, pos, energy, size, temp):
            ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy; ld.size = size
            ld.use_temperature = True; ld.temperature = temp
            lo_ = bpy.data.objects.new(name, ld); pv.collection.objects.link(lo_); made.append(lo_)
            lo_.location = pos
            lo_.rotation_euler = (ctr - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
            return lo_
        light("NV2_Key", ctr + F * 2.2 - Rt * 1.6 + U * 1.6, 130, 1.4, 5200)
        light("NV2_Fill", ctr + F * 2.4 + Rt * 2.0 + U * 0.4, 35, 2.0, 6000)
        light("NV2_Rim", ctr - F * 2.0 + Rt * 1.0 + U * 1.8, 150, 1.0, 6500)
        cd = bpy.data.cameras.new("NV2_PreviewCam"); cd.lens = 70
        cam = bpy.data.objects.new("NV2_PreviewCam", cd); pv.collection.objects.link(cam); made.append(cam)
        pv.camera = cam
        height = hi.z - lo.z
        dist = height * 2.45
        aim = ctr + U * (height * 0.02)
        views = (("front", 0), ("three_quarter", 35), ("back_quarter", 150))
        if globals().get("CLOSEUP"):
            hc = sum((head.matrix_world @ Vector(c) for c in head.bound_box), Vector()) / 8
            aim = hc + U * 0.06
            dist = 1.25
            height = 0.0
            views = (("head_front", 0), ("head_left", -40), ("head_right", 50), ("head_side", 90), ("head_back", 180))
            pv.render.resolution_x = pv.render.resolution_y = 1000
        views = globals().get("VIEWS", views)
        for tag, ang in views:
            tag = globals().get("TAGP", "") + tag
            d = (F * math.cos(math.radians(ang)) + Rt * math.sin(math.radians(ang))).normalized()
            cam.location = aim + d * dist + U * (height * 0.08)
            cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
            pv.render.filepath = os.path.join(OUT, f"preview_{tag}.png")
            pv.render.image_settings.media_type = "IMAGE"
            pv.render.image_settings.file_format = "PNG"
            bpy.ops.render.render(write_still=True, scene=pv.name)
            stats[tag] = pv.render.filepath
    finally:
        (bpy.context.window or bpy.context.window_manager.windows[0]).scene = src
        for fc in fcs:
            fc.mute = False
        rig.data.pose_position = pose_was
        if face_was is not None:
            rig["face"] = face_was
        for o in made:
            data = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            if data and data.users == 0:
                if isinstance(data, bpy.types.Camera): bpy.data.cameras.remove(data)
                elif isinstance(data, bpy.types.Light): bpy.data.lights.remove(data)
                elif isinstance(data, bpy.types.Mesh): bpy.data.meshes.remove(data)
        pv.collection.children.unlink(col)
        bpy.data.scenes.remove(pv)
        bpy.data.worlds.remove(w)
        src.frame_set(src.frame_current)
    report["renders"] = stats

if STAGE == "restore":
    for node in ("Shirt", "Pants"):
        p = mat.get(f"v1_{node}")
        if p:
            nt.nodes[node].image = bpy.data.images.load(p, check_existing=True)
    if "NV2_MarkMix" in nt.nodes:
        nt.links.new(nt.nodes["Mix.002"].outputs[2], nt.nodes["Principled BSDF"].inputs["Base Color"])
    sig = rig.get("face_v2_default")
    if sig:
        for fc in face_fcurves():
            for k in fc.keyframe_points:
                if int(round(k.co[1])) == sig:
                    k.co[1] = OLD_GRIN; k.handle_left[1] = OLD_GRIN; k.handle_right[1] = OLD_GRIN
    acc = bpy.data.collections.get("Narrator_V2_Acc")
    if acc:
        for o in acc.objects:
            o.hide_render = True; o.hide_viewport = True

result = report
