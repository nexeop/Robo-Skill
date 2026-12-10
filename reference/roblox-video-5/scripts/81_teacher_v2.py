"""Teacher ("Ma'am") v2 look from the user's reference (Video 4): long layered dark-brown hair with curtain bangs,
white cat-eye sunglasses pushed up on her head, a white star clip in her hair, star necklace, white ribbed crop tank,
black off-shoulder cropped track jacket with two white stripes per sleeve, bare midriff, black studded belt with a
silver buckle and chain, black wide cargo pants, chunky white sneakers and a soft blush.
Clothes are Roblox shirt/pants TEXTURES (81a); hair, sunglasses and star clip are MESHES.
Keeps the rig, every action, the face/expression system and the props.
The sunglasses are built INTO the existing Teacher_Glasses object (same name, parent and keys), so the story
("I took Ma'am's glasses" -> Buzz's hand -> the skeleton) keeps working; 24c builds the skull's copy with the same
v4_sunglasses.py builder.
Hair = Teacher_HairV2_Cap (on the Head: crown shell, bangs, face-framing locks) + Teacher_HairV2_Long (on the
Uppertorso bone: the long locks over the shoulders and down the back, so head turns don't swing them through her body).
STAGE (global TSTAGE): "look" (re-runnable) | "preview" (front, 3/4, side, back, head close-up) | "restore"."""
# BUILD_TAG = v4-81-e
import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

STAGE = globals().get("TSTAGE", "look")
SHORT = r"D:\Nexe\Roblox Video 5\08_short"
S = os.path.join(SHORT, "scripts")
TEX = os.path.join(SHORT, "tex", "teacher_v2")
exec(open(os.path.join(S, "v4_sunglasses.py"), encoding="utf-8").read())
rig = bpy.data.objects["RIG_Teacher"]
col = bpy.data.collections["CHR_Teacher"]
mat = bpy.data.materials["MAT_Teacher"]
nt = mat.node_tree
head = bpy.data.objects["Teacher_Head"]
torso = bpy.data.objects["Teacher_Torso"]
old_hair = bpy.data.objects["Teacher_Hair"]
glasses = bpy.data.objects["Teacher_Glasses"]
report = {"stage": STAGE}


def frame_basis(c, R, F, U):
    M = Matrix.Identity(4)
    for i in range(3):
        M[i][0], M[i][1], M[i][2], M[i][3] = R[i], F[i], U[i], c[i]
    return M


def oriented(o, Rt, F, U):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    xs, ys, zs = [], [], []
    for v in me.vertices:
        p = ev.matrix_world @ v.co
        xs.append(p.dot(Rt)); ys.append(p.dot(F)); zs.append(p.dot(U))
    ev.to_mesh_clear()
    c = Rt * (min(xs) + max(xs)) / 2 + F * (min(ys) + max(ys)) / 2 + U * (min(zs) + max(zs)) / 2
    return c, ((max(xs) - min(xs)) / 2, (max(ys) - min(ys)) / 2, (max(zs) - min(zs)) / 2)


def parent_keep(o, parent_obj=None, bone=None):
    mw = o.matrix_world.copy()
    if bone:
        o.parent = rig; o.parent_type = "BONE"; o.parent_bone = bone
    else:
        o.parent = parent_obj; o.parent_type = "OBJECT"
    bpy.context.view_layer.update()
    o.matrix_world = mw


def principled(name, rgb, rough=0.5, metal=0.0, coat=0.0, spec=0.5):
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
    m = bpy.data.materials.get("MAT_TV2_Hair") or bpy.data.materials.new("MAT_TV2_Hair")
    m.use_nodes = True
    t = m.node_tree; t.nodes.clear()
    out = t.nodes.new("ShaderNodeOutputMaterial"); out.location = (700, 0)
    b = t.nodes.new("ShaderNodeBsdfPrincipled"); b.location = (400, 0)
    b.inputs["Roughness"].default_value = 0.42
    b.inputs["Coat Weight"].default_value = 0.12
    b.inputs["Coat Roughness"].default_value = 0.25
    b.inputs["Sheen Weight"].default_value = 0.25
    t.links.new(b.outputs[0], out.inputs[0])
    tip = t.nodes.new("ShaderNodeAttribute"); tip.attribute_name = "tip"; tip.location = (-600, 100)
    lv = t.nodes.new("ShaderNodeAttribute"); lv.attribute_name = "lockv"; lv.location = (-600, -150)
    ramp = t.nodes.new("ShaderNodeValToRGB"); ramp.location = (-300, 100)
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0.030, 0.014, 0.008, 1)      # dark roots
    e[1].position, e[1].color = 0.85, (0.105, 0.052, 0.030, 1)     # chocolate lengths
    mix = t.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.location = (100, 50)
    mix.inputs[0].default_value = 1.0
    t.links.new(tip.outputs["Fac"], ramp.inputs[0])
    t.links.new(ramp.outputs[0], mix.inputs[6])
    vr = t.nodes.new("ShaderNodeMapRange"); vr.location = (-300, -150)
    vr.inputs["To Min"].default_value = 0.72; vr.inputs["To Max"].default_value = 1.28
    t.links.new(lv.outputs["Fac"], vr.inputs["Value"])
    cmb = t.nodes.new("ShaderNodeCombineColor"); cmb.location = (-100, -150)
    for i in range(3):
        t.links.new(vr.outputs[0], cmb.inputs[i])
    t.links.new(cmb.outputs[0], mix.inputs[7])
    t.links.new(mix.outputs[2], b.inputs["Base Color"])
    m.diffuse_color = (0.09, 0.045, 0.026, 1)
    return m


def catmull(P, n_per=6):
    out = []
    Q = [P[0] + (P[0] - P[1])] + P + [P[-1] + (P[-1] - P[-2])]
    for i in range(1, len(Q) - 2):
        p0, p1, p2, p3 = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
        for k in range(n_per):
            t = k / n_per
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(P[-1])
    return out


def lock(bm, L_tip, L_var, HB, pts, w0, tr=0.42, sides=10, var=0.5, taper=1.3, wave=0.0, waves=2.5):
    P = [Vector(p) for p in pts]
    cs = catmull(P, 6)
    n = len(cs) - 1
    rings, prevB = [], None
    for i, c in enumerate(cs):
        t = i / n
        T = (cs[min(i + 1, n)] - cs[max(i - 1, 0)]).normalized()
        N = Vector((c.x, c.y, max(c.z, 0.0) * 0.8))
        if N.length < 1e-6:
            N = Vector((0, 1, 0))
        N.normalize()
        N = (N - T * N.dot(T))
        if N.length < 1e-6:
            N = Vector((0, 0, 1))
        N.normalize()
        B = T.cross(N).normalized()
        if prevB is not None and B.dot(prevB) < 0:
            B = -B
        prevB = B
        c2 = c + B * (wave * math.sin(t * waves * 2 * math.pi) * min(1.0, t * 3))
        w = w0 * (1 - t ** taper) * (1 + 0.18 * math.sin(math.pi * t)) + 0.002
        th = w * tr
        ring = []
        for k in range(sides):
            a = 2 * math.pi * k / sides
            ca, sa = math.cos(a), math.sin(a)
            off = B * (ca * w / 2) + N * (sa * th / 2 * (1.2 if sa > 0 else 0.8) + th * 0.3)
            v = bm.verts.new(HB @ (c2 + off))
            v[L_tip] = t; v[L_var] = var
            ring.append(v)
        rings.append(ring)
    for i in range(n):
        for k in range(sides):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % sides], rings[i + 1][(k + 1) % sides], rings[i + 1][k]))
    bm.faces.new(list(reversed(rings[0])))
    tv = bm.verts.new(HB @ (cs[-1] + (cs[-1] - cs[-2]).normalized() * 0.008)); tv[L_tip] = 1.0; tv[L_var] = var
    for k in range(sides):
        bm.faces.new((rings[-1][k], rings[-1][(k + 1) % sides], tv))


def star_bm(bm, r, ri, depth, M, mat_index=0):
    top, bot = [], []
    for i in range(10):
        a = math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else ri
        top.append(bm.verts.new(M @ Vector((rr * math.cos(a), depth / 2, rr * math.sin(a)))))
        bot.append(bm.verts.new(M @ Vector((rr * math.cos(a), -depth / 2, rr * math.sin(a)))))
    f = bm.faces.new(top); f.material_index = mat_index
    f = bm.faces.new(list(reversed(bot))); f.material_index = mat_index
    for i in range(10):
        j = (i + 1) % 10
        f = bm.faces.new((top[j], top[i], bot[i], bot[j])); f.material_index = mat_index


def head_frame():
    RM = rig.matrix_world.to_3x3()
    hb = rig.data.bones["Head"]
    F = -(RM @ hb.matrix_local.to_3x3() @ Vector((0, 0, 1))).normalized()
    U = (RM @ Vector((0, 0, 1))).normalized()
    F = (F - U * F.dot(U)).normalized()
    Rt = F.cross(U).normalized()
    C, (hx, hy, hz) = oriented(head, Rt, F, U)
    return frame_basis(C, Rt, F, U), (hx, hy, hz), (Rt, F, U)


# ======================================================================== look
if STAGE == "look":
    bpy.context.scene.frame_set(1)          # glasses are scale-keyed to 0 later in the film (taken by Buzz)
    # ---- clothes + blush
    for node, fn in (("Shirt", "teacher_shirt_v2.png"), ("Pants", "teacher_pants_v2.png")):
        n = nt.nodes[node]
        if f"v1_{node}" not in mat:
            mat[f"v1_{node}"] = n.image.filepath
        img = bpy.data.images.load(os.path.join(TEX, fn), check_existing=True)
        img.reload(); img.alpha_mode = "STRAIGHT"
        n.image = img; n.interpolation = "Cubic"
    for fcd in nt.animation_data.drivers:
        if fcd.data_path == 'nodes["Face"].image_user.frame_offset':
            fcd.driver.expression = "face + 39 if face > 400.5 and face < 440.5 else face - 1"
            report["face_driver_simple"] = fcd.driver.is_simple_expression
    bsdf = nt.nodes["Principled BSDF"]
    for nm in ("TV2_Blush", "TV2_BlushMul", "TV2_BlushMix"):
        if nm in nt.nodes:
            nt.nodes.remove(nt.nodes[nm])
    if not bsdf.inputs["Base Color"].links and "v1_basecolor_from" in mat:   # re-run: blush mix was removed above
        fn_ = nt.nodes[mat["v1_basecolor_from"]]
        sock_ = next(o for o in fn_.outputs if o.enabled and o.type == "RGBA")
        nt.links.new(sock_, bsdf.inputs["Base Color"])
    src_link = bsdf.inputs["Base Color"].links[0]
    src_sock = src_link.from_socket
    if "v1_basecolor_from" not in mat:
        mat["v1_basecolor_from"] = src_link.from_node.name
    bl = nt.nodes.new("ShaderNodeTexImage"); bl.name = "TV2_Blush"; bl.location = (bsdf.location.x - 500, bsdf.location.y - 600)
    bl.image = bpy.data.images.load(os.path.join(TEX, "teacher_blush.png"), check_existing=True)
    bl.image.reload(); bl.image.alpha_mode = "STRAIGHT"; bl.extension = "CLIP"
    nt.links.new(nt.nodes["UV Map.001"].outputs["UV"], bl.inputs["Vector"])
    mul = nt.nodes.new("ShaderNodeMath"); mul.name = "TV2_BlushMul"; mul.operation = "MULTIPLY"
    mul.location = (bsdf.location.x - 250, bsdf.location.y - 600)
    nt.links.new(bl.outputs["Alpha"], mul.inputs[0])
    nt.links.new(nt.nodes["Attribute.002"].outputs["Fac"], mul.inputs[1])
    mix = nt.nodes.new("ShaderNodeMix"); mix.name = "TV2_BlushMix"; mix.data_type = "RGBA"
    mix.location = (bsdf.location.x - 150, bsdf.location.y - 300)
    nt.links.new(mul.outputs[0], mix.inputs[0])
    nt.links.new(src_sock, mix.inputs[6])
    nt.links.new(bl.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])

    # ---- chunky white sneakers (existing shoe meshes, recoloured; sole a touch thicker)
    for nm, rgb, rough in (("MAT_Teacher_ShoeUpper", (0.86, 0.86, 0.85), 0.45), ("MAT_Teacher_ShoeSole", (0.93, 0.93, 0.92), 0.6),
                           ("MAT_Teacher_ShoeAccent", (0.80, 0.80, 0.80), 0.45), ("MAT_Teacher_ShoeLace", (0.95, 0.95, 0.95), 0.7)):
        m = bpy.data.materials.get(nm)
        if m:
            if "v1_color" not in m:
                m["v1_color"] = list(m.diffuse_color)
            b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if b:
                b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough
            m.diffuse_color = (*rgb, 1)

    # ---- accessories at the REST pose
    acc = bpy.data.collections.get("Teacher_V2_Acc") or bpy.data.collections.new("Teacher_V2_Acc")
    if acc.name not in [c.name for c in col.children]:
        col.children.link(acc)
    for o in list(bpy.data.objects):
        if o.name.startswith(("Teacher_HairV2", "Teacher_StarClip")):
            bpy.data.objects.remove(o, do_unlink=True)
    for me_ in list(bpy.data.meshes):
        if me_.users == 0 and me_.name.startswith(("Teacher_HairV2", "Teacher_StarClip")):
            bpy.data.meshes.remove(me_)
    old_hair.hide_viewport = True; old_hair.hide_render = True; old_hair.hide_set(True)
    old_hair["v2_hidden"] = True

    pose_was = rig.data.pose_position
    rig.data.pose_position = "REST"
    bpy.context.view_layer.update()
    try:
        HB, (hx, hy, hz), (Rt, Fw, Uw) = head_frame()
        u = hz
        report["head_half"] = [round(hx, 3), round(hy, 3), round(hz, 3)]
        HU = HB @ Matrix.Scale(u, 4)          # head frame in head units
        hm = hair_material()
        rnd = random.Random(11)

        # ---------- cap part (on the head)
        bm = bmesh.new()
        L_tip = bm.verts.layers.float.new("tip"); L_var = bm.verts.layers.float.new("lockv")
        RX, RY, TOP = hx / u + 0.16, hy / u + 0.16, 1.0 + 0.24

        def sq(c, p):
            return math.copysign(abs(c) ** p, c)

        # crown shell: superellipse dome over the head, down to a hairline (front high, sides/back low)
        sph = bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=28, radius=1.0)["verts"]
        orig = {v: v.co.copy() for v in sph}
        def hairline(x, y):
            if y > 0.35:
                return 0.70 + 0.25 * (1 - abs(x))           # forehead: high in the middle (part), lower at the temples
            return -0.25 - 0.55 * max(0.0, -y)                 # sides at the jaw, back lower
        kill = []
        for v, o in orig.items():
            z = o.z * TOP if o.z > 0 else o.z * 1.05
            if z < hairline(o.x, o.y) - 0.02:
                kill.append(v)
        bmesh.ops.delete(bm, geom=kill, context="VERTS")
        for v, o in orig.items():
            if v.is_valid:
                z = (sq(o.z, 0.7) * TOP) if o.z > 0 else o.z * 1.05
                v.co = HU @ Vector((sq(o.x, 0.55) * RX, sq(o.y, 0.55) * RY, z))
                v[L_tip] = 0.12; v[L_var] = 0.45
        # centre part line: a slight groove is implied by the bangs falling both ways
        # curtain bangs: from the centre part, over the forehead to the brows, longer and swept out at the sides
        FR = hy / u + 0.15                                         # just in front of the face
        for sx in (1, -1):
            for k in range(7):
                x0 = 0.03 + 0.05 * k
                zt = 0.34 - 0.17 * k
                pts = [(sx * x0, 0.45, 1.21), (sx * (0.26 + 0.05 * k), FR - 0.05, 1.00), (sx * (0.60 + 0.05 * k), FR + 0.01, 0.66),
                       (sx * (0.78 + 0.045 * k), FR - 0.03 - 0.03 * k, 0.30 - 0.05 * k), (sx * (0.80 + 0.05 * k), FR - 0.06 - 0.04 * k, zt)]
                lock(bm, L_tip, L_var, HU, pts, 0.46 if k < 3 else 0.52, 0.30, var=rnd.uniform(0.3, 0.85), taper=1.7)
        # volume over the sides and back of the head (layered, slightly lifted)
        for az in range(0, 360, 15):
            a = math.radians(az)
            x, y = math.sin(a), math.cos(a)
            if y > 0.62:
                continue
            pts = [(x * 0.5, y * 0.5, 1.22), (x * 1.18, y * 1.14, 0.70), (x * 1.28, y * 1.24, -0.05), (x * 1.26, y * 1.24, -0.70)]
            lock(bm, L_tip, L_var, HU, pts, 0.72, 0.30, var=rnd.uniform(0.25, 0.9), taper=1.1)
        me = bpy.data.meshes.new("Teacher_HairV2_Cap"); bm.to_mesh(me); bm.free()
        me.materials.append(hm)
        cap = bpy.data.objects.new("Teacher_HairV2_Cap", me); acc.objects.link(cap)

        # ---------- long part (on the upper torso): solid curtains + layered locks on top
        bm = bmesh.new()
        L_tip = bm.verts.layers.float.new("tip"); L_var = bm.verts.layers.float.new("lockv")
        TF = 0.85 + 0.12                                           # just in front of the torso

        def sheet(P, var=0.5, thick=0.10):
            """grid of points P[row][col] (head units) -> a thick sheet with the tip attribute down the rows."""
            rows, cols = len(P), len(P[0])
            V = []
            for i in range(rows):
                rowv = []
                for j in range(cols):
                    v = bm.verts.new(HU @ Vector(P[i][j])); v[L_tip] = i / (rows - 1); v[L_var] = var + 0.25 * math.sin(j * 2.3)
                    rowv.append(v)
                V.append(rowv)
            faces = []
            for i in range(rows - 1):
                for j in range(cols - 1):
                    faces.append(bm.faces.new((V[i][j], V[i][j + 1], V[i + 1][j + 1], V[i + 1][j])))
            bmesh.ops.solidify(bm, geom=faces, thickness=thick * u)

        # back curtain: wraps the back of the head, flattens behind the back, wavy jagged ends at the waist
        NR, NC = 22, 25
        P = []
        for i in range(NR):
            t = i / (NR - 1)
            row = []
            for j in range(NC):
                ph = math.radians(-115 + 230 * j / (NC - 1))
                ah = (1.18 * math.sin(ph), -1.18 * math.cos(ph))                      # around the head
                ab = (1.48 * math.sin(ph) * (1 - 0.1 * abs(math.sin(ph))), -1.02 - 0.12 * math.cos(ph))   # flat behind the back
                k = min(1.0, t / 0.28); k = k * k * (3 - 2 * k)
                x = ah[0] * (1 - k) + ab[0] * k
                y = ah[1] * (1 - k) + ab[1] * k
                y = max(y, -1.20) if t > 0.3 else y
                if abs(math.sin(ph)) > 0.82 and t > 0.25:                           # side edges stay behind the arm line
                    y = min(y, -0.95)
                zt = -3.75 - 0.35 * abs(math.sin(j * 1.37)) - 0.2 * math.cos(ph * 2)
                z = -0.25 + (zt + 0.25) * t
                x += 0.05 * math.sin(t * 9 + j * 0.8) * min(1, t * 3)
                row.append((x, y, z))
            P.append(row)
        sheet(P, var=0.45, thick=0.12)
        # front curtains over the shoulders down to the chest
        for sx in (1, -1):
            C = [Vector((sx * 0.98, 0.42, -0.45)), Vector((sx * 1.10, 0.78, -1.0)), Vector((sx * 1.22, TF + 0.02, -1.7)),
                 Vector((sx * 1.28, TF + 0.05, -2.4)), Vector((sx * 1.22, TF + 0.02, -2.9))]
            cs = catmull(C, 4)
            P = []
            for i, c in enumerate(cs):
                t = i / (len(cs) - 1)
                wdt = 0.50 + 0.25 * t
                row = []
                for j in range(7):
                    s_ = j / 6 - 0.5
                    x = c.x + sx * s_ * wdt
                    y = c.y - 0.06 * abs(s_) - (0.10 if (sx * x) > 1.55 else 0.0)
                    z = c.z - (0.35 * abs(math.sin(j * 2.1)) * t ** 4)
                    row.append((x, y, z + 0.04 * math.sin(t * 8 + j)))
                P.append(row)
            sheet(P, var=0.55, thick=0.10)
        # layered locks over the curtains (texture and ends)
        for sx in (1, -1):
            for k, (xr, xt, zt) in enumerate(((0.95, 1.00, -2.7), (1.10, 1.25, -3.05), (1.28, 1.50, -2.85), (1.05, 1.38, -3.25))):
                pts = [(sx * xr, 0.40, -0.50), (sx * (xr + 0.12), 0.78, -1.05), (sx * (xt - 0.05), TF + 0.09, -1.7),
                       (sx * xt, TF + 0.11, -2.3), (sx * (xt - 0.08), TF + 0.06, zt)]
                lock(bm, L_tip, L_var, HU, pts, 0.62, 0.30, var=rnd.uniform(0.25, 0.95), taper=1.3, wave=0.07, waves=2.0)
            for k, yb in enumerate((0.20, -0.15, -0.50)):
                pts = [(sx * 1.05, yb, -0.40), (sx * 1.40, yb - 0.05, -1.02), (sx * 1.52, yb - 0.25, -1.8), (sx * 1.46, yb - 0.45, -2.8),
                       (sx * 1.38, yb - 0.55, -3.4)]
                lock(bm, L_tip, L_var, HU, pts, 0.66, 0.30, var=rnd.uniform(0.25, 0.95), taper=1.2, wave=0.06, waves=2.2)
        for i in range(13):
            x = -1.35 + i * 0.225
            pts = [(x * 0.82, -1.10, -0.25), (x * 1.0, -1.25, -1.0), (x * 1.05, -1.16, -2.0), (x * 1.08, -1.14, -3.0),
                   (x * 1.05, -1.12, -3.95 - 0.3 * abs(math.sin(i * 1.7)))]
            lock(bm, L_tip, L_var, HU, pts, 0.55, 0.30, var=rnd.uniform(0.2, 0.95), taper=1.2, wave=0.06, waves=2.4)
        me = bpy.data.meshes.new("Teacher_HairV2_Long"); bm.to_mesh(me); bm.free()
        me.materials.append(hm)
        lng = bpy.data.objects.new("Teacher_HairV2_Long", me); acc.objects.link(lng)
        for o in (cap, lng):
            for p in o.data.polygons:
                p.use_smooth = True
            sub = o.modifiers.new("Smooth", "SUBSURF"); sub.levels = 1; sub.render_levels = 2
            o["user_hair"] = True; o["source"] = "81_teacher_v2.py"
        parent_keep(cap, head)
        parent_keep(lng, bone="Uppertorso")

        # ---------- sunglasses pushed up on the head (rebuild the Teacher_Glasses mesh in place)
        m_frame = principled("MAT_Teacher_Glasses", (0.90, 0.90, 0.89), 0.22, coat=0.3)
        m_lens = principled("MAT_Teacher_Lens", (0.015, 0.015, 0.018), 0.06)
        bm = bmesh.new()
        sunglasses_bm(bm, width=2 * hx + 0.02)
        # canonical (x right, y front, z up) -> lying back on the head top: tilt the front up ~62 deg
        Mt = HB @ Matrix.Translation(Vector((0.0, hy * 0.50, hz + 0.22 * u))) @ Matrix.Rotation(math.radians(34), 4, "X")
        bmesh.ops.transform(bm, matrix=glasses.matrix_world.inverted() @ Mt, verts=bm.verts)
        if "v1_mesh" not in glasses:
            glasses["v1_mesh"] = glasses.data.name
            glasses.data.use_fake_user = True
        gme = bpy.data.meshes.new("Teacher_SunGlasses_V2")
        bm.to_mesh(gme); bm.free()
        gme.materials.append(m_frame); gme.materials.append(m_lens)
        for p in gme.polygons:
            p.use_smooth = False
        glasses.data = gme
        if not any(md.type == "BEVEL" for md in glasses.modifiers):
            bv = glasses.modifiers.new("Bevel", "BEVEL"); bv.width = 0.002; bv.segments = 2; bv.limit_method = "ANGLE"

        # ---------- white star hair clip on her right side of the bangs
        bm = bmesh.new()
        Ms = HU @ Matrix.Translation(Vector((0.74, hy / u + 0.40, 0.66))) @ Matrix.Rotation(math.radians(-18), 4, "Y") \
            @ Matrix.Rotation(math.radians(12), 4, "Z") @ Matrix.Scale(1.0, 4)
        star_bm(bm, 0.24, 0.10, 0.07, Ms)
        sme = bpy.data.meshes.new("Teacher_StarClip"); bm.to_mesh(sme); bm.free()
        sme.materials.append(principled("MAT_TV2_StarClip", (0.92, 0.92, 0.94), 0.2, metal=0.3, coat=0.4))
        st = bpy.data.objects.new("Teacher_StarClip", sme); acc.objects.link(st)
        bv = st.modifiers.new("Bevel", "BEVEL"); bv.width = 0.004; bv.segments = 2
        parent_keep(st, head)
        report["objects"] = {o.name: len(o.data.polygons) for o in (cap, lng, glasses, st)}
    finally:
        rig.data.pose_position = pose_was
        bpy.context.view_layer.update()

# ======================================================================== preview
if STAGE == "preview":
    TAG = globals().get("TTAG", "v2a")
    OUTD = os.path.join(SHORT, "renders", "teacher_v2"); os.makedirs(OUTD, exist_ok=True)
    sc = bpy.context.scene; r = sc.render
    win = bpy.context.window_manager.windows[0]
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    space = area.spaces.active; region = next(rg for rg in area.regions if rg.type == "WINDOW"); sh = space.shading
    keep = (r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath, sc.camera, sc.frame_current,
            sh.type, sh.use_scene_world, sh.use_scene_lights, space.overlay.show_overlays, space.region_3d.view_perspective,
            rig.data.pose_position)
    camd = bpy.data.cameras.new("V4_QACam"); cam = bpy.data.objects.new("V4_QACam", camd); sc.collection.objects.link(cam)
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1440, 40
    r.image_settings.media_type = "IMAGE"; r.image_settings.file_format = "PNG"
    sh.type = "MATERIAL"; sh.use_scene_world = False; sh.use_scene_lights = False; space.overlay.show_overlays = False
    rig.data.pose_position = "REST"; bpy.context.view_layer.update()
    keepset = {o.name for o in rig.children_recursive} | {rig.name}
    hidden = [o for o in sc.objects if o.type in ("MESH", "CURVE", "FONT") and o.name not in keepset and not o.hide_get()]
    for o in hidden:
        o.hide_set(True)
    files = []
    try:
        HB, (hx, hy, hz), (Rt, Fw, Uw) = head_frame()
        hc = HB.translation
        body_c = hc - Uw * (hz * 3.6)
        views = [("front", 0, 3.3, body_c, 30), ("q34", 35, 3.3, body_c, 30), ("side", 90, 3.3, body_c, 30),
                 ("back", 180, 3.3, body_c, 30), ("head", 20, 1.2, hc - Uw * 0.06, 40), ("headback", 160, 1.3, hc - Uw * 0.3, 35)]
        for nm, az, dist, tgt, lens in views:
            a = math.radians(az)
            d = (Fw * math.cos(a) + Rt * math.sin(a)).normalized()
            cam.location = tgt + d * dist + Uw * 0.05
            cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
            camd.lens = lens; sc.camera = cam; space.region_3d.view_perspective = "CAMERA"
            r.filepath = os.path.join(OUTD, f"{TAG}_{nm}.png")
            with bpy.context.temp_override(window=win, area=area, region=region, space_data=space):
                bpy.ops.render.opengl(write_still=True, view_context=True)
            files.append(r.filepath)
    finally:
        for o in hidden:
            o.hide_set(False)
        bpy.data.objects.remove(cam, do_unlink=True); bpy.data.cameras.remove(camd)
        (r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath, sc.camera, fc, sh.type, sh.use_scene_world,
         sh.use_scene_lights, space.overlay.show_overlays, space.region_3d.view_perspective, pp) = keep
        rig.data.pose_position = pp
        sc.frame_set(fc)
    report["files"] = files

# ======================================================================== restore
if STAGE == "restore":
    for node in ("Shirt", "Pants"):
        if f"v1_{node}" in mat:
            nt.nodes[node].image = bpy.data.images.load(bpy.path.abspath(mat[f"v1_{node}"]), check_existing=True)
    for nm in ("TV2_Blush", "TV2_BlushMul", "TV2_BlushMix"):
        if nm in nt.nodes:
            nt.nodes.remove(nt.nodes[nm])
    if "v1_basecolor_from" in mat:
        src = nt.nodes[mat["v1_basecolor_from"]]
        nt.links.new(src.outputs[2] if src.type == "MIX" else src.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    for fcd in nt.animation_data.drivers:
        if fcd.data_path == 'nodes["Face"].image_user.frame_offset':
            fcd.driver.expression = "face - 1"
    for o in [o for o in bpy.data.objects if o.name.startswith(("Teacher_HairV2", "Teacher_StarClip"))]:
        o.hide_viewport = True; o.hide_render = True
    old_hair.hide_viewport = False; old_hair.hide_render = False; old_hair.hide_set(False)
    if "v1_mesh" in glasses:
        glasses.data = bpy.data.meshes[glasses["v1_mesh"]]
result = report
