"""Little Brother v2 look (from the user's reference): white game-pad hoodie with blue sleeves and blue backpack
straps, black cargo shorts, white socks with blue stripes - all as Roblox shirt/pants TEXTURES (51a makes them);
backwards white/red cap and brown spiky hair (meshes, fabric-textured materials); 3D sneakers (white leather,
blue side stripes and heel, laces, tread sole) as MESHES on the feet; a bandage on the cheek over every expression.

Keeps the rig, all animation and the face-expression system. STAGE:
    "look"     apply (re-runnable; rebuilds the accessories)
    "preview"  front / 3-quarter / back-3-quarter (+ CLOSEUP=True for the head) in a temporary scene
    "restore"  back to the v1 look (old shirt/pants, no bandage, accessories hidden)
Accessories live in CHR_LittleBrother/Brother_V2_Acc, parented to the Head object and Foot bones.
"""
import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

S = r"D:\Nexe\Roblox Video 1\08_short\scripts"
_src = open(os.path.join(S, "43_narrator_v2.py"), encoding="utf-8").read()
_src = _src.split("# ======================================================================== look")[0]
exec(_src.replace('STAGE = globals().get("STAGE", "look")', 'STAGE = "none"'))     # shared helpers only
STAGE = globals().get("BSTAGE", "look")

SHORT = r"D:\Nexe\Roblox Video 1\08_short"
TEX = os.path.join(SHORT, "tex", "brother_v2")
rig = bpy.data.objects["RIG_LittleBrother"]
col = bpy.data.collections["CHR_LittleBrother"]
mat = bpy.data.materials["MAT_LittleBrother"]
nt = mat.node_tree
head = bpy.data.objects["LittleBrother_Head"]
torso = bpy.data.objects["LittleBrother_Torso"]
legR, legL = bpy.data.objects["LittleBrother_RightLeg"], bpy.data.objects["LittleBrother_LeftLeg"]
report = {"stage": STAGE}


def fabric_mat(name, rgb, rough=0.85, scale=260, strength=0.18, sheen=0.3):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree; t.nodes.clear()
    out = t.nodes.new("ShaderNodeOutputMaterial"); out.location = (500, 0)
    b = t.nodes.new("ShaderNodeBsdfPrincipled"); b.location = (200, 0)
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Sheen Weight"].default_value = sheen
    t.links.new(b.outputs[0], out.inputs[0])
    tc = t.nodes.new("ShaderNodeTexCoord"); tc.location = (-800, -200)
    wv1 = t.nodes.new("ShaderNodeTexWave"); wv1.location = (-550, -100)       # canvas weave, two directions
    wv1.wave_type = "BANDS"; wv1.bands_direction = "X"; wv1.inputs["Scale"].default_value = scale
    wv2 = t.nodes.new("ShaderNodeTexWave"); wv2.location = (-550, -350)
    wv2.wave_type = "BANDS"; wv2.bands_direction = "Y"; wv2.inputs["Scale"].default_value = scale
    for w_ in (wv1, wv2):
        t.links.new(tc.outputs["Object"], w_.inputs["Vector"])
    mx = t.nodes.new("ShaderNodeMath"); mx.operation = "ADD"; mx.location = (-300, -200)
    t.links.new(wv1.outputs["Fac"], mx.inputs[0]); t.links.new(wv2.outputs["Fac"], mx.inputs[1])
    bump = t.nodes.new("ShaderNodeBump"); bump.location = (-80, -200)
    bump.inputs["Strength"].default_value = strength; bump.inputs["Distance"].default_value = 0.0004
    t.links.new(mx.outputs[0], bump.inputs["Height"])
    t.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    m.diffuse_color = (*rgb, 1)
    return m


def brown_hair_material():
    m = bpy.data.materials.get("MAT_BV2_Hair") or bpy.data.materials.new("MAT_BV2_Hair")
    m.use_nodes = True
    t = m.node_tree; t.nodes.clear()
    out = t.nodes.new("ShaderNodeOutputMaterial"); out.location = (500, 0)
    b = t.nodes.new("ShaderNodeBsdfPrincipled"); b.location = (200, 0)
    b.inputs["Roughness"].default_value = 0.45
    b.inputs["Coat Weight"].default_value = 0.1
    t.links.new(b.outputs[0], out.inputs[0])
    attr = t.nodes.new("ShaderNodeAttribute"); attr.attribute_name = "tip"; attr.location = (-500, 0)
    ramp = t.nodes.new("ShaderNodeValToRGB"); ramp.location = (-250, 0)
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0.075, 0.032, 0.012, 1)
    e[1].position, e[1].color = 1.0, (0.30, 0.135, 0.05, 1)
    t.links.new(attr.outputs["Fac"], ramp.inputs[0])
    t.links.new(ramp.outputs[0], b.inputs["Base Color"])
    m.diffuse_color = (0.2, 0.09, 0.035, 1)
    return m


def strip(bm, pts_a, pts_b, mat_index=0):
    va = [bm.verts.new(p) for p in pts_a]; vb = [bm.verts.new(p) for p in pts_b]
    for i in range(len(va) - 1):
        f = bm.faces.new((va[i], va[i + 1], vb[i + 1], vb[i])); f.material_index = mat_index


# ======================================================================== look
if STAGE == "look":
    # ---- clothing templates + bandage overlay
    for node, fn in (("Shirt", "brother_shirt_v2.png"), ("Pants", "brother_pants_v2.png")):
        n = nt.nodes[node]
        if f"v1_{node}" not in mat:
            mat[f"v1_{node}"] = n.image.filepath
        img = bpy.data.images.load(os.path.join(TEX, fn), check_existing=True)
        img.reload(); img.alpha_mode = "STRAIGHT"
        n.image = img; n.interpolation = "Cubic"
    for nm in ("BV2_Mark", "BV2_MarkMul", "BV2_MarkMix"):
        if nm in nt.nodes:
            nt.nodes.remove(nt.nodes[nm])
    mk = nt.nodes.new("ShaderNodeTexImage"); mk.name = "BV2_Mark"; mk.location = (200, -600)
    mk.image = bpy.data.images.load(os.path.join(TEX, "brother_bandage.png"), check_existing=True)
    mk.image.reload(); mk.image.alpha_mode = "STRAIGHT"; mk.extension = "CLIP"
    nt.links.new(nt.nodes["UV Map.001"].outputs["UV"], mk.inputs["Vector"])
    mul = nt.nodes.new("ShaderNodeMath"); mul.name = "BV2_MarkMul"; mul.operation = "MULTIPLY"; mul.location = (450, -600)
    nt.links.new(mk.outputs["Alpha"], mul.inputs[0])
    nt.links.new(nt.nodes["Attribute.002"].outputs["Fac"], mul.inputs[1])
    mix = nt.nodes.new("ShaderNodeMix"); mix.name = "BV2_MarkMix"; mix.data_type = "RGBA"; mix.location = (650, -400)
    nt.links.new(mul.outputs[0], mix.inputs[0])
    nt.links.new(nt.nodes["Mix.002"].outputs[2], mix.inputs[6])
    nt.links.new(mk.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], nt.nodes["Principled BSDF"].inputs["Base Color"])

    # ---- accessories at the rest pose
    acc = bpy.data.collections.get("Brother_V2_Acc") or bpy.data.collections.new("Brother_V2_Acc")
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
        Rt = F.cross(U).normalized()
        C, (hx, hy, hz), _, _ = oriented(head, Rt, F, U)
        HB = frame_basis(C, Rt, F, U)

        m_cap = fabric_mat("MAT_BV2_CapWhite", (0.80, 0.80, 0.80), 0.82, 300, 0.15)
        m_capred = fabric_mat("MAT_BV2_CapRed", (0.26, 0.008, 0.014), 0.62, 300, 0.12, 0.05)
        m_capred_d = fabric_mat("MAT_BV2_CapRedUnder", (0.11, 0.006, 0.01), 0.7, 300, 0.1, 0.02)
        m_hair = brown_hair_material()
        m_leather = principled("MAT_BV2_ShoeWhite", (0.86, 0.86, 0.87), rough=0.38, coat=0.25)
        m_sole = principled("MAT_BV2_ShoeSole", (0.93, 0.93, 0.92), rough=0.55)
        m_blue = principled("MAT_BV2_ShoeBlue", (0.03, 0.12, 0.62), rough=0.4, coat=0.2)
        m_tread = principled("MAT_BV2_ShoeTread", (0.30, 0.31, 0.34), rough=0.8)
        m_lace = principled("MAT_BV2_ShoeLace", (0.95, 0.95, 0.96), rough=0.7)

        def sq(c, pw=0.55):
            return math.copysign(abs(c) ** pw, c)

        RX, RY = hx + 0.03, hy + 0.03
        TOP = hz + 0.105

        def zb(y):                                  # rim height: higher at the front (cap tilted back)
            return 0.060 + 0.028 * y

        def crown_pt(x, y, z, out=0.0):
            """unit-sphere point -> boxy crown in head space (x right, y front, z up)."""
            b = zb(y)
            return Vector((sq(x) * (RX + out), sq(y) * (RY + out), b + sq(max(z, 0.0), 0.6) * (TOP + out - b)))

        # ---- cap crown with the snapback opening at the front (the cap is worn backwards)
        bm = bmesh.new()
        sph = bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=20, radius=1.0)["verts"]
        orig = {v: v.co.copy() for v in sph}
        kill = [v for v in sph if orig[v].z < -0.02]
        bmesh.ops.delete(bm, geom=kill, context="VERTS")
        hole = [f for f in bm.faces if (lambda c: c.y > 0.55 and c.z < 0.40 and abs(c.x) < 0.62)(
            sum((orig[v] for v in f.verts), Vector()) / len(f.verts))]
        bmesh.ops.delete(bm, geom=hole, context="FACES")
        for v in bm.verts:
            o = orig[v]
            v.co = HB @ crown_pt(o.x, o.y, o.z)
        for f in bm.faces:
            f.material_index = 0
        cap = new_obj("Brother_Cap", bm, [m_cap, m_capred], acc)
        for p in cap.data.polygons:
            p.use_smooth = True
        so = cap.modifiers.new("Thick", "SOLIDIFY"); so.thickness = 0.008; so.offset = -1
        cap.modifiers.new("Smooth", "SUBSURF").levels = 1
        parent_keep(cap, head)

        # ---- red adjuster strap over the opening + top button
        bm = bmesh.new()
        a_pts, b_pts = [], []
        for i in range(15):
            az = math.radians(-34 + 68 * i / 14)
            x, y = math.sin(az), math.cos(az)
            for lst, z in ((a_pts, 0.40), (b_pts, 0.52)):
                r = math.sqrt(max(0.0, 1 - z * z))
                lst.append(HB @ crown_pt(x * r, y * r, z, out=0.006))
        strip(bm, a_pts, b_pts, 0)
        btn = bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=1.0)["verts"]
        bmesh.ops.transform(bm, matrix=HB @ Matrix.Translation((0, 0, TOP + 0.002)) @ Matrix.Diagonal((0.02, 0.02, 0.011, 1)), verts=btn)
        strap = new_obj("Brother_CapStrap", bm, [m_capred], acc)
        so = strap.modifiers.new("Thick", "SOLIDIFY"); so.thickness = 0.005
        for p in strap.data.polygons:
            p.use_smooth = True
        parent_keep(strap, head)

        # ---- brim: points back and to the character's right, curved, red top / dark red under
        bm = bmesh.new()
        dang = math.radians(180 - 38)               # azimuth from the front, towards +x (right)
        dirv = Vector((math.sin(dang), math.cos(dang), 0))
        side = Vector((dirv.y, -dirv.x, 0))
        rim = crown_pt(dirv.x, dirv.y, 0.0)
        root = rim - dirv * 0.08 + Vector((0, 0, 0.006))
        rows = []
        NA, NB = 16, 8
        for j in range(NB + 1):
            u = j / NB                                # 0 at the root line, 1 at the brim tip
            row = []
            for i in range(NA + 1):
                s = -1 + 2 * i / NA
                half = 0.15 * math.sqrt(max(0.0, 1 - (u * 0.9) ** 2)) + 0.003
                p = root + dirv * (0.24 * u) + side * (s * half)
                p.z += -0.016 * (s * s) * (0.4 + 0.6 * u) - 0.014 * u * u
                row.append(bm.verts.new(HB @ p))
            rows.append(row)
        for j in range(NB):
            for i in range(NA):
                bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
        brim = new_obj("Brother_CapBrim", bm, [m_capred, m_capred_d], acc)
        so = brim.modifiers.new("Thick", "SOLIDIFY"); so.thickness = 0.013; so.offset = -1
        so.material_offset = 1; so.use_rim = True
        brim.modifiers.new("Smooth", "SUBSURF").levels = 1
        for p in brim.data.polygons:
            p.use_smooth = True
        parent_keep(brim, head)

        # ---- hair: band under the cap rim + bangs, tufts through the opening, side tufts, nape
        bm = bmesh.new()
        tip = bm.verts.layers.float.new("tip")
        NS = 48
        lo_ring, hi_ring = [], []
        for i in range(NS + 1):
            az = 2 * math.pi * i / NS
            x, y = math.sin(az), math.cos(az)
            zlo = 0.096 if y > 0.55 else (0.022 + 0.06 * max(0.0, y) / 0.55)
            for lst, z, out in ((lo_ring, zlo, 0.008), (hi_ring, zb(y) + 0.03, 0.016)):
                v = bm.verts.new(HB @ Vector((sq(x) * (hx + out), sq(y) * (hy + out), z)))
                v[tip] = 0.0
                lst.append(v)
        for i in range(NS):
            bm.faces.new((lo_ring[i], lo_ring[i + 1], hi_ring[i + 1], hi_ring[i]))
        rnd = random.Random(23)

        def L(x, y, z):
            return HB @ Vector((x, y, z))

        def D(x, y, z):
            return (Rt * x + F * y + U * z).normalized()
        n_sp = 0
        # bangs: chunky swept clumps from under the front rim, tips just above the brows
        for i, x in enumerate((-0.095, -0.057, -0.019, 0.019, 0.057, 0.095)):
            sweep = (-0.6 if x > 0 else 0.6) * rnd.uniform(0.6, 1.0)
            spike(bm, L(x, hy + 0.006, 0.112), D(sweep, 0.45, -0.85), rnd.uniform(0.05, 0.062),
                  0.046, 0.018, rnd.uniform(0.4, 0.8) * (1 if i % 2 else -1), Rt, tip, segs=6); n_sp += 1
        # clumps pushing out of the snapback opening, flowing forward over the strap
        for x in (-0.07, -0.025, 0.025, 0.07):
            spike(bm, L(x, hy - 0.03, 0.13), D(x * 3, 0.85, 0.25), rnd.uniform(0.07, 0.085), 0.048, 0.02,
                  rnd.uniform(-0.6, 0.6), Rt, tip, segs=6); n_sp += 1
        # wide flaring side tufts under the cap
        for s in (-1, 1):
            for y, z in ((-0.075, 0.05), (-0.02, 0.058), (0.035, 0.066), (0.09, 0.076)):
                spike(bm, L(s * (hx + 0.006), y, z), D(s * 0.85, 0.1, -0.45), rnd.uniform(0.055, 0.075),
                      0.042, 0.016, 0.5 * s, F, tip, segs=5); n_sp += 1
        # nape, below the rim at the back
        for x in (-0.1, -0.05, 0.0, 0.05, 0.1):
            spike(bm, L(x, -(hy + 0.006), 0.04), D(x * 2, -0.7, -0.65), rnd.uniform(0.055, 0.07), 0.044, 0.017,
                  rnd.uniform(-0.5, 0.5), Rt, tip, segs=5); n_sp += 1
        # hair mass filling the snapback opening (just inside the crown)
        sph2 = bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=20, radius=1.0)["verts"]
        o2 = {v: v.co.copy() for v in sph2}
        drop = [v for v in sph2 if not (o2[v].y > 0.30 and -0.05 < o2[v].z < 0.62 and abs(o2[v].x) < 0.80)]
        bmesh.ops.delete(bm, geom=drop, context="VERTS")
        for v in o2:
            if v.is_valid:
                o = o2[v]
                v.co = HB @ crown_pt(o.x, o.y, o.z, out=-0.012)
                v[tip] = 0.45
        if user_hair:
            bm.free(); report["hair"] = "user hair kept"
        else:
            hair = new_obj("Brother_Hair", bm, [m_hair], acc)
            for p in hair.data.polygons:
                p.use_smooth = True
            hair.modifiers.new("Smooth", "SUBSURF").levels = 1
            parent_keep(hair, head)
            report["hair_spikes"] = n_sp

        # ---- sneakers (mesh): sole + tread, white upper, toe, tongue, laces, blue side stripes and heel
        for leg, sd, fb in ((legR, 1, "Foot.R"), (legL, -1, "Foot.L")):
            Lc, (lx, ly, lz), lbot, ltop = oriented(leg, Rt, F, U)
            P0 = Lc + U * (lbot - Lc.dot(U))
            def B(x, y, z):
                return frame_basis(P0 + Rt * x + F * y + U * z, Rt, F, U)
            bm = bmesh.new()
            rounded_box(bm, B(0, 0.012, 0.016), 2 * lx + 0.02, 2 * ly + 0.055, 0.034, 1)          # sole
            rounded_box(bm, B(0, 0.012, 0.0015), 2 * lx + 0.014, 2 * ly + 0.048, 0.005, 3)        # tread
            rounded_box(bm, B(0, 0.004, 0.062), 2 * lx + 0.014, 2 * ly + 0.022, 0.062, 0)         # upper
            rounded_box(bm, B(0, ly + 0.012, 0.048), 2 * lx + 0.012, 0.045, 0.036, 0)            # toe box
            rounded_box(bm, B(0, ly + 0.006, 0.099), 0.10, 0.018, 0.03, 0)                        # tongue
            for z in (0.072, 0.084):
                rounded_box(bm, B(0, ly + 0.0165, z), 0.085, 0.006, 0.0065, 4)                    # laces
            for k in range(2):
                rounded_box(bm, B(0, ly + 0.006 + k * 0.014, 0.0665), 0.08, 0.007, 0.005, 4)
            rounded_box(bm, B(0, -(ly + 0.0105), 0.062), 2 * lx + 0.016, 0.008, 0.056, 2)          # heel counter
            for s in (-1, 1):                                                                       # blue side panels
                rot = Matrix.Rotation(math.radians(22), 4, "X")
                rounded_box(bm, B(s * (lx + 0.0085), -0.01, 0.06) @ rot, 0.005, 2 * ly * 0.7, 0.034, 2)
                rounded_box(bm, B(s * (lx + 0.0075), ly + 0.012, 0.05), 0.006, 0.05, 0.032, 2)    # toe-side panel
                rounded_box(bm, B(s * (lx - 0.02), ly + 0.034, 0.05), 0.04, 0.006, 0.03, 2)      # wraps the toe corner
            shoe = new_obj(f"Brother_Sneaker_{'R' if sd > 0 else 'L'}", bm, [m_leather, m_sole, m_blue, m_tread, m_lace], acc)
            bevel_mod(shoe, 0.005, 3)
            for p in shoe.data.polygons:
                p.use_smooth = True
            shoe.modifiers.new("WN", "WEIGHTED_NORMAL").keep_sharp = True
            parent_keep(shoe, bone=fb)
        report["head_half"] = [round(hx, 3), round(hy, 3), round(hz, 3)]
    finally:
        rig.data.pose_position = pose_was
        bpy.context.view_layer.update()
    for o in acc.objects:
        o.hide_render = False; o.hide_viewport = False
    report["accessories"] = sorted(o.name for o in acc.objects)
    report["acc_faces"] = sum(len(o.data.polygons) for o in acc.objects)

# ======================================================================== preview
if STAGE == "preview":
    OUT = os.path.join(SHORT, "renders", "brother_v2")
    os.makedirs(OUT, exist_ok=True)
    src = bpy.context.scene
    pv = bpy.data.scenes.new("BROTHER_PREVIEW")
    pv.collection.children.link(col)
    pv.render.engine = "CYCLES"
    pv.cycles.samples = globals().get("SAMPLES", 64)
    pv.cycles.use_denoising = True
    pv.render.resolution_x, pv.render.resolution_y = 1080, 1350
    pv.render.resolution_percentage = 60
    pv.view_settings.view_transform = src.view_settings.view_transform
    pv.view_settings.look = src.view_settings.look
    pv.frame_current = src.frame_current
    w = bpy.data.worlds.new("BV2_PreviewWorld"); w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.78, 0.80, 0.84, 1); bg.inputs[1].default_value = 0.35
    pv.world = w
    made = []
    fcs = face_fcurves()
    for fc in fcs:
        fc.mute = True
    pose_was = rig.data.pose_position
    rig.data.pose_position = "REST"
    face_was = rig.get("face")
    rig["face"] = globals().get("PFACE", 183)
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
            if o.type == "MESH" and not o.hide_render and len(o.data.polygons) and (o.name.startswith("LittleBrother_") or o.name.startswith("Brother_")):
                a, b = bbox_world(o)
                lo = Vector(map(min, lo, a)); hi = Vector(map(max, hi, b))
        ctr = (lo + hi) / 2
        floor = bpy.data.objects.new("BV2_Floor", bpy.data.meshes.new("BV2_Floor"))
        bmf = bmesh.new(); bmesh.ops.create_grid(bmf, x_segments=1, y_segments=1, size=6); bmf.to_mesh(floor.data); bmf.free()
        floor.location = (ctr.x, ctr.y, lo.z)
        floor.data.materials.append(principled("MAT_BV2_PreviewFloor", (0.62, 0.64, 0.68), rough=0.7))
        pv.collection.objects.link(floor); made.append(floor)

        def light(name, pos, energy, size, temp):
            ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy; ld.size = size
            ld.use_temperature = True; ld.temperature = temp
            lo_ = bpy.data.objects.new(name, ld); pv.collection.objects.link(lo_); made.append(lo_)
            lo_.location = pos
            lo_.rotation_euler = (ctr - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        light("BV2_Key", ctr + F * 2.2 - Rt * 1.6 + U * 1.6, 110, 1.4, 5200)
        light("BV2_Fill", ctr + F * 2.4 + Rt * 2.0 + U * 0.4, 35, 2.0, 6000)
        light("BV2_Rim", ctr - F * 2.0 + Rt * 1.0 + U * 1.8, 120, 1.0, 6500)
        cd = bpy.data.cameras.new("BV2_PreviewCam"); cd.lens = 70
        cam = bpy.data.objects.new("BV2_PreviewCam", cd); pv.collection.objects.link(cam); made.append(cam)
        pv.camera = cam
        height = hi.z - lo.z
        dist = height * 2.6
        aim = ctr
        views = (("front", 0), ("three_quarter", 35), ("back_quarter", 150))
        if globals().get("CLOSEUP"):
            hc = sum((head.matrix_world @ Vector(c) for c in head.bound_box), Vector()) / 8
            aim = hc + U * 0.04; dist = 1.0; height = 0.0
            views = (("head_front", 0), ("head_left", -40), ("head_right", 50), ("head_back", 180))
            pv.render.resolution_x = pv.render.resolution_y = 900
        views = globals().get("VIEWS", views)
        for tag, ang in views:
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
    if "BV2_MarkMix" in nt.nodes:
        nt.links.new(nt.nodes["Mix.002"].outputs[2], nt.nodes["Principled BSDF"].inputs["Base Color"])
    acc = bpy.data.collections.get("Brother_V2_Acc")
    if acc:
        for o in acc.objects:
            o.hide_render = True; o.hide_viewport = True

result = report
