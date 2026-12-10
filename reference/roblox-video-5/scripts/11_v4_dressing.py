"""Sets step 2 (Video 4, "I hiccup and the whole world freezes"): story dressing from 02_script/shots.csv.

Everything goes into V4_<Set> collections inside SET_<Set>; each prop is one root empty V4_<Name> with its parts
parented to it, so blocking can animate it. Re-running removes every V4 prop, the door cut, and un-hides what it hid.
Built in Blender (blocky, Roblox-style), no downloads.

Classroom      V4_Skeleton (R6-proportioned, on a rolling stand, east wall); V4_Skeleton_Seated (hidden, in
               V4_TeacherChair behind Ma'am's desk) - skull = R6 head size so Teacher_Glasses fit
               (glasses_local prop); V4_CeilingFan (spin V4_CeilingFan_Spin)                  - shots 1-13
Bus stop       V4_SchoolBus at the curb, front +X, roof top z 2.47 (Max rides on it)         - shots 14-18
Mall           V4_NoRefundsKiosk (mall man at (400,-1.0) facing -Y); 50 V4_Mannequin_NN in 5 arcs behind him,
               facing him; each stores home_loc/home_rz (shop windows) + circle_loc/circle_rz  - shots 24-28
Living room -> Narrator's bedroom: living furniture hidden (v4_hidden); V4_Bed, V4_KidDesk + V4_Homework (A+),
               V4_KidChair, V4_ToyShelf, V4_Door (Boolean cut in the south wall, V4_Door_Hinge) + V4_Hallway;
               V4_Bedroom_Mess (visible) / V4_Bedroom_Clean (hidden, toys by colour, folded socks) - shots 29-31, 37
Kitchen        dinner on the existing dining set: V4_CookiePlate + V4_LastCookie, 3 V4_SoupBowl_<who>, V4_Candle
               (+ light); V4_CookieJar overflowing on the counter                            - shots 32-37
V4_PropLib     (x=600, hidden) hand props: Chalk, LunchBox, ChocolateBar, Watermelon, Cookie, Spoon, RefundCash
"""
# BUILD_TAG = v4sets-11-f
import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

exec(open(r"D:\Nexe\Roblox Video 5\08_short\scripts\00_config.py", encoding="utf-8").read())
if os.path.normcase(bpy.data.filepath) != os.path.normcase(SETS_BLEND):
    raise RuntimeError("Open 08_short\\sets.blend first")
rnd = random.Random(4)
report = {}

# ======================================================================== helpers (from Video 3's 11_v3_dressing.py)
# ======================================================================== helpers
def mat(name, hexcol, rough=0.45, metal=0.0, emit=0.0, alpha=1.0, coat=0.15):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    rgb = hex_rgb(hexcol)
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Emission Color"].default_value = (*rgb, 1)
    b.inputs["Emission Strength"].default_value = emit
    b.inputs["Alpha"].default_value = alpha
    if alpha < 1 and hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    m.diffuse_color = (*rgb, 1)
    return m


def V4col(set_name):
    parent = bpy.data.collections[f"SET_{set_name}"]
    name = f"V4_{set_name}"
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        parent.children.link(c)
    return c


def clear(col):
    for o in list(col.all_objects):
        bpy.data.objects.remove(o, do_unlink=True)


def root(name, loc, col, rz=0.0, **props):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = "PLAIN_AXES"
    e.empty_display_size = 0.3
    e.matrix_world = Matrix.Translation(loc) @ Matrix.Rotation(math.radians(rz), 4, "Z")
    col.objects.link(e)
    e["v4set"] = True
    for k, v in props.items():
        e[k] = v
    return e


def mesh(name, bm, mats, col, parent=None, smooth=True, subsurf=0, bevel=0.0):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    o["v4set"] = True
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    if bevel:
        b = o.modifiers.new("Bevel", "BEVEL")
        b.width, b.segments, b.limit_method = bevel, 2, "ANGLE"
    if subsurf:
        o.modifiers.new("Smooth", "SUBSURF").levels = subsurf
    if parent:
        o.parent = parent            # geometry is in the root's local space
    return o


def _tag(vs, mi):
    for f in {f for v in vs for f in v.link_faces}:
        f.material_index = mi
    return vs


def box(bm, c, s, mi=0, rz=0.0):
    vs = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    bmesh.ops.scale(bm, vec=s, verts=vs)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(c) @ Matrix.Rotation(math.radians(rz), 4, "Z"), verts=vs)
    return _tag(vs, mi)


def cyl(bm, c, r1, r2, h, mi=0, segs=24, stripes=None, M=None):
    """Vertical frustum with its base at c; stripes=(mi_a, mi_b) alternates side faces."""
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r1, radius2=r2, depth=h)
    vs = res["verts"]
    T = (M or Matrix.Identity(4)) @ Matrix.Translation(Vector(c) + Vector((0, 0, h / 2)))
    bmesh.ops.transform(bm, matrix=T, verts=vs)
    faces = sorted({f for v in vs for f in v.link_faces}, key=lambda f: f.index)
    side = [f for f in faces if len(f.verts) == 4]
    for f in faces:
        f.material_index = mi
    if stripes:
        for i, f in enumerate(side):
            f.material_index = stripes[i % 2]
    return vs


def ell(bm, c, r, mi=0, segs=16):
    vs = bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=max(6, segs // 2), radius=1.0)["verts"]
    bmesh.ops.transform(bm, matrix=Matrix.Translation(c) @ Matrix.Diagonal((*r, 1)), verts=vs)
    return _tag(vs, mi)


def torus(bm, c, R, r, mi=0, segs=24, sides=10, M=None):
    rings = []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        ring = []
        for k in range(sides):
            b = 2 * math.pi * k / sides
            p = Vector(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b)))
            ring.append(bm.verts.new((M or Matrix.Identity(4)) @ (Vector(c) + p)))
        rings.append(ring)
    for i in range(segs):
        for k in range(sides):
            f = bm.faces.new((rings[i][k], rings[i][(k + 1) % sides], rings[(i + 1) % segs][(k + 1) % sides],
                              rings[(i + 1) % segs][k]))
            f.material_index = mi


def rope(bm, p0, p1, r, mi=0, segs=8):
    d = Vector(p1) - Vector(p0)
    q = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r, depth=d.length)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((Vector(p0) + Vector(p1)) / 2) @ q, verts=res["verts"])
    return _tag(res["verts"], mi)


def pillow(bm, c, L, W, H, mi=0, n=24):
    """Puffy pillow: thickest in the middle, thin flat seam at the edge."""
    top, bot = [], []
    for j in range(n + 1):
        rt, rb = [], []
        for i in range(n + 1):
            u, v = -1 + 2 * i / n, -1 + 2 * j / n
            z = (H / 2) * max(0.0, (1 - abs(u) ** 5)) ** 0.5 * max(0.0, (1 - abs(v) ** 5)) ** 0.5
            x, y = u * L / 2 * (1 - 0.05 * (1 - v * v)), v * W / 2 * (1 - 0.05 * (1 - u * u))
            rt.append(bm.verts.new(Vector(c) + Vector((x, y, H / 2 + z))))
            rb.append(bm.verts.new(Vector(c) + Vector((x, y, H / 2 - z))) if 0 < i < n and 0 < j < n else None)
        top.append(rt)
        bot.append(rb)
    for j in range(n + 1):                      # share the seam ring
        for i in range(n + 1):
            if bot[j][i] is None:
                bot[j][i] = top[j][i]
    for j in range(n):
        for i in range(n):
            f = bm.faces.new((top[j][i], top[j][i + 1], top[j + 1][i + 1], top[j + 1][i]))
            f.material_index = mi
            g = (bot[j][i], bot[j + 1][i], bot[j + 1][i + 1], bot[j][i + 1])
            if len(set(g)) == 4:
                bm.faces.new(g).material_index = mi
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)


def text(name, body, size, loc, rot_deg, m, col, parent=None, extrude=0.02, align="CENTER"):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.align_x = align
    cu.align_y = "CENTER"
    cu.size = size
    cu.extrude = extrude
    cu.bevel_depth = extrude * 0.25
    cu.materials.append(m)
    o = bpy.data.objects.new(name, cu)
    o.location = loc
    o.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    col.objects.link(o)
    o["v4set"] = True
    if parent:
        o.parent = parent
        o.matrix_parent_inverse = parent.matrix_world.inverted()
    return o


def metaball_mesh(name, elements, m, col, parent=None, res=0.12):
    """elements: (co, radius, (sx, sy, sz)) ellipsoids -> one smooth blobby mesh."""
    mb = bpy.data.metaballs.new(name + "_mb")
    mb.resolution = mb.render_resolution = res
    for co, rad, s in elements:
        e = mb.elements.new(type="ELLIPSOID")
        e.co, e.radius = co, rad
        e.size_x, e.size_y, e.size_z = s
    tmp = bpy.data.objects.new(name + "_mbtmp", mb)
    col.objects.link(tmp)
    bpy.context.view_layer.update()
    ev = tmp.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = bpy.data.meshes.new_from_object(ev)
    me.name = name
    bpy.data.objects.remove(tmp, do_unlink=True)
    bpy.data.metaballs.remove(mb)
    me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    o["v4set"] = True
    if parent:
        o.parent = parent
    return o


def ring_wall(bm, c, r_in, r_out, z0, z1, mi=0, segs=32):
    """Hollow cylinder (tube) between z0 and z1."""
    c = Vector(c)
    rows = []
    for z in (z0, z1):
        ri = [bm.verts.new(c + Vector((r_in * math.cos(2 * math.pi * i / segs), r_in * math.sin(2 * math.pi * i / segs), z))) for i in range(segs)]
        ro = [bm.verts.new(c + Vector((r_out * math.cos(2 * math.pi * i / segs), r_out * math.sin(2 * math.pi * i / segs), z))) for i in range(segs)]
        rows.append((ri, ro))
    (ib, ob), (it, ot) = rows
    for i in range(segs):
        j = (i + 1) % segs
        for f in ((ob[i], ob[j], ot[j], ot[i]), (ib[j], ib[i], it[i], it[j]), (it[i], ot[i], ot[j], it[j]), (ib[j], ob[j], ob[i], ib[i])):
            bm.faces.new(f).material_index = mi


def image_mat(name, path):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tx = next((n for n in nt.nodes if n.type == "TEX_IMAGE"), None) or nt.nodes.new("ShaderNodeTexImage")
    tx.image = bpy.data.images.load(path, check_existing=True)
    nt.links.new(tx.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.9
    return m


def checker_mat(name, a_hex, b_hex, scale=6.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    ck = next((n for n in nt.nodes if n.type == "TEX_CHECKER"), None) or nt.nodes.new("ShaderNodeTexChecker")
    ck.inputs["Color1"].default_value = (*hex_rgb(a_hex), 1)
    ck.inputs["Color2"].default_value = (*hex_rgb(b_hex), 1)
    ck.inputs["Scale"].default_value = scale
    tc = next((n for n in nt.nodes if n.type == "TEX_COORD"), None) or nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tc.outputs["Generated"], ck.inputs["Vector"])
    nt.links.new(ck.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.85
    return m


def stone_mat():
    m = bpy.data.materials.get("M_V4_WellStone") or bpy.data.materials.new("M_V4_WellStone")
    m.use_nodes = True
    nt = m.node_tree
    for n in [n for n in nt.nodes if n.type not in ("BSDF_PRINCIPLED", "OUTPUT_MATERIAL")]:
        nt.nodes.remove(n)
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 3.2
    tco = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tco.outputs["Object"], vor.inputs["Vector"])
    vor.feature = "DISTANCE_TO_EDGE"
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (*hex_rgb("3F3A33"), 1)
    ramp.color_ramp.elements[1].position = 0.06; ramp.color_ramp.elements[1].color = (*hex_rgb("857A6A"), 1)
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.6
    nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = 0.9
    m.diffuse_color = (*hex_rgb("8A847B"), 1)
    return m



# ======================================================================== V4 utilities
def V4clear_all():
    """Re-runnable: remove every V4 prop and the door cut, un-hide what an earlier run hid."""
    names = [c.name for c in bpy.data.collections if c.name.startswith("V4_")]   # by name: removal shifts the list
    for n in names:
        c = bpy.data.collections.get(n)
        if c is None:
            continue
        for o in list(c.all_objects):
            bpy.data.objects.remove(o, do_unlink=True)
        for chn in [ch.name for ch in c.children_recursive]:
            ch = bpy.data.collections.get(chn)
            if ch:
                bpy.data.collections.remove(ch)
        bpy.data.collections.remove(c)
    for me in [m for m in bpy.data.meshes if m.name.startswith(("V4_", "V4_Mannequin")) and m.users == 0]:
        bpy.data.meshes.remove(me)
    for o in bpy.data.objects:
        if o.get("v4_hidden"):
            o.hide_render = False; o.hide_viewport = False
            del o["v4_hidden"]
        for md in list(getattr(o, "modifiers", [])):
            if md.name.startswith("V4_"):
                o.modifiers.remove(md)


def hide(o):
    o["v4_hidden"] = True
    o.hide_render = True
    o.hide_viewport = True


def hide_tree(name):
    o = bpy.data.objects.get(name)
    if not o:
        return 0
    n = 0
    for x in [o] + list(o.children_recursive):
        hide(x); n += 1
    return n


def subcol(parent_col, name):
    c = bpy.data.collections.new(name)
    parent_col.children.link(c)
    return c


def surface_z(x, y, z_from=2.5, ignore_v4=True):
    dg = bpy.context.evaluated_depsgraph_get()
    origin = Vector((x, y, z_from))
    for _ in range(8):
        hit, loc, nor, idx, ob, M = bpy.context.scene.ray_cast(dg, origin, Vector((0, 0, -1)))
        if not hit:
            return 0.0
        if ignore_v4 and ob.get("v4set"):
            origin = loc - Vector((0, 0, 0.001)); continue
        return loc.z
    return 0.0


def stripe_ell(bm, c, r, mi_a, mi_b, segs=24, bands=12):
    """Ellipsoid along X with alternating longitudinal stripes (watermelon)."""
    vs = bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=segs // 2, radius=1.0)["verts"]
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, "Y"), verts=vs)
    for f in {f for v in vs for f in v.link_faces}:
        cc = f.calc_center_median()
        a = math.atan2(cc.z, cc.y)
        f.material_index = mi_a if int((a + math.pi) / (2 * math.pi) * bands) % 2 else mi_b
    bmesh.ops.transform(bm, matrix=Matrix.Translation(c) @ Matrix.Diagonal((*r, 1)), verts=vs)


# shared materials
bone = mat("M_V4_Bone", "EFE6CF", 0.55, coat=0.2)
bone_dark = mat("M_V4_BoneShadow", "2A2420", 0.8)
chrome = mat("M_V4_Chrome", "C9CCD1", 0.18, metal=1.0)
dark = mat("M_V4_Dark", "1C1C1F", 0.6)
white = mat("M_V4_White", "F4F2EE", 0.5)
wood = mat("M_V4_Wood", "9A6A3E", 0.55, coat=0.25)
wood_dk = mat("M_V4_WoodDark", "5E3B22", 0.55, coat=0.25)
glass = mat("M_V4_Glass", "9CC7E0", 0.05, alpha=0.28, coat=0.6)

V4clear_all()
for n in SETS:
    V4col(n)

# ======================================================================== CLASSROOM
cla = V4col("Classroom")


def skeleton(name, loc, rz, col, seated=False, stand=True):
    """Roblox-proportioned (R6) skeleton, front = +Y, origin at the feet (standing) / under the hips (seated).
    The skull is R6 head size (0.258) so Ma'am's glasses fit it."""
    r = root(name, loc, col, rz=rz, prop="skeleton", seated=seated)
    bm = bmesh.new()
    hip = 0.44
    # skull: rounded box + jaw, dark sockets/nose/teeth gaps
    box(bm, (0, 0, 0.995), (0.235, 0.235, 0.2), 0)
    box(bm, (0, 0.012, 0.87), (0.17, 0.17, 0.07), 0)
    for sx in (-1, 1):
        box(bm, (0.055 * sx, 0.115, 1.0), (0.07, 0.02, 0.07), 1)
    box(bm, (0, 0.115, 0.945), (0.03, 0.02, 0.04), 1)
    for i in range(5):
        box(bm, (-0.05 + i * 0.025, 0.094, 0.885), (0.012, 0.012, 0.03), 1)
    # neck + spine
    for i in range(7):
        box(bm, (0, -0.04, 0.83 - i * 0.055), (0.05, 0.05, 0.04), 0)
    # clavicle bar
    box(bm, (0, 0.0, 0.84), (0.46, 0.05, 0.035), 0)
    # rib cage: 5 open rings (each = front-left, front-right, sides, back)
    for i in range(5):
        z = 0.79 - i * 0.05
        w = 0.36 - i * 0.012
        d = 0.19 - i * 0.01
        box(bm, (0, -d / 2 + 0.01, z), (w, 0.03, 0.025), 0)                    # back
        for sx in (-1, 1):
            box(bm, (sx * w / 2, 0.0, z), (0.03, d, 0.025), 0)                  # side
            box(bm, (sx * w * 0.3, d / 2 - 0.01, z), (w * 0.38, 0.03, 0.025), 0)  # front, sternum gap
    box(bm, (0, 0.09, 0.7), (0.035, 0.025, 0.2), 0)                              # sternum
    # pelvis
    box(bm, (0, -0.01, hip + 0.03), (0.34, 0.14, 0.07), 0)
    box(bm, (0, 0.04, hip + 0.03), (0.12, 0.06, 0.05), 1)
    # arms (hanging; seated arms rest forward on the thighs)
    for sx in (-1, 1):
        x = 0.3 * sx
        box(bm, (x, 0, 0.84), (0.09, 0.09, 0.07), 0)                            # shoulder knob
        if seated:
            box(bm, (x, 0.02, 0.73), (0.055, 0.055, 0.2), 0)
            box(bm, (x, 0.13, 0.62), (0.05, 0.2, 0.05), 0)
            box(bm, (x, 0.26, 0.6), (0.08, 0.08, 0.04), 0)                       # hand on knee
        else:
            box(bm, (x, 0, 0.735), (0.055, 0.055, 0.2), 0)                       # humerus
            box(bm, (x, 0, 0.63), (0.07, 0.07, 0.05), 0)                         # elbow
            box(bm, (x, 0, 0.53), (0.05, 0.05, 0.17), 0)                         # forearm
            box(bm, (x, 0.0, 0.415), (0.075, 0.035, 0.08), 0)                    # hand
            for k in range(3):
                box(bm, (x - 0.02 + k * 0.02, 0.0, 0.36), (0.012, 0.012, 0.05), 0)
    # legs
    for sx in (-1, 1):
        x = 0.1 * sx
        if seated:
            box(bm, (x, 0.11, hip), (0.07, 0.2, 0.065), 0)                       # femur forward
            box(bm, (x, 0.22, hip), (0.085, 0.07, 0.08), 0)                      # knee
            box(bm, (x, 0.22, hip - 0.13), (0.055, 0.055, 0.2), 0)               # shin hanging
            box(bm, (x, 0.26, hip - 0.24), (0.09, 0.13, 0.04), 0)                # foot
        else:
            box(bm, (x, 0, 0.33), (0.07, 0.07, 0.19), 0)
            box(bm, (x, 0, 0.225), (0.085, 0.08, 0.05), 0)
            box(bm, (x, 0, 0.12), (0.055, 0.055, 0.17), 0)
            box(bm, (x, 0.03, 0.025), (0.09, 0.14, 0.04), 0)
    o = mesh(name + "_Bones", bm, [bone, bone_dark], col, r, smooth=False, bevel=0.008)
    if stand:
        bm = bmesh.new()
        cyl(bm, (0, -0.16, 0.0), 0.2, 0.2, 0.03, 0, segs=20)
        for k in range(5):
            a = 2 * math.pi * k / 5
            box(bm, (0.2 * math.cos(a), -0.16 + 0.2 * math.sin(a), -0.0), (0.04, 0.04, 0.03), 1)
        cyl(bm, (0, -0.16, 0.03), 0.015, 0.015, 0.97, 0, segs=10)
        box(bm, (0, -0.1, 0.99), (0.03, 0.12, 0.03), 0)
        mesh(name + "_Stand", bm, [chrome, dark], col, r)
    return r


# standing skeleton by the east wall (clear of the door at y 3-4), facing into the room
sk = skeleton("V4_Skeleton", (204.35, 2.2, 0.0), 90, cla)
# Ma'am's chair behind her desk, facing the class (-Y) + the seated skeleton (hidden until shot 10)
ch = root("V4_TeacherChair", (196.3, 3.15, 0.0), cla, rz=180, prop="teacher chair (beside her desk, west side)")
bm = bmesh.new()
box(bm, (0, 0, 0.42), (0.46, 0.44, 0.06), 0)
box(bm, (0, -0.21, 0.72), (0.44, 0.05, 0.5), 0)
for sx in (-1, 1):
    for sy in (-1, 1):
        box(bm, (0.2 * sx, 0.19 * sy, 0.2), (0.04, 0.04, 0.4), 1)
mesh("V4_TeacherChair_Body", bm, [mat("M_V4_ChairBlue", "2F5D9E", 0.5), chrome], cla, ch, bevel=0.01)
sks = skeleton("V4_Skeleton_Seated", (196.3, 3.15, 0.0), 180, cla, seated=True, stand=False)
for o in [sks] + list(sks.children_recursive):
    o["v4state"] = "after_prank"
    hide(o)
# glasses slot: where Teacher_Glasses go on the skull (local to the skeleton roots)
sk["glasses_local"] = (0.0, 0.13, 1.01)
sks["glasses_local"] = (0.0, 0.13, 1.01)

# ceiling fan over the middle of the desks (between the troffer rows)
fan = root("V4_CeilingFan", (200.0, -1.1, 3.2), cla, prop="ceiling fan; spin V4_CeilingFan_Spin around Z")
bm = bmesh.new()
cyl(bm, (0, 0, -0.06), 0.09, 0.09, 0.06, 0, segs=20)
cyl(bm, (0, 0, -0.42), 0.018, 0.018, 0.36, 0, segs=10)
mesh("V4_CeilingFan_Mount", bm, [white], cla, fan)
spin = bpy.data.objects.new("V4_CeilingFan_Spin", None)
spin.empty_display_size = 0.2
cla.objects.link(spin); spin["v4set"] = True
spin.parent = fan; spin.location = (0, 0, -0.5)
bm = bmesh.new()
cyl(bm, (0, 0, -0.08), 0.13, 0.11, 0.12, 0, segs=24)
for k in range(4):
    vs = box(bm, (0.42, 0, -0.03), (0.62, 0.15, 0.012), 1)
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90 * k + 8), 3, "Z"), verts=vs)
cyl(bm, (0, 0, -0.17), 0.05, 0.03, 0.09, 2, segs=16)
mesh("V4_CeilingFan_Blades", bm, [white, wood, mat("M_V4_FanGlow", "FFF3D6", 0.3, emit=2.0)], cla, spin, bevel=0.004)
report["Classroom"] = ["V4_Skeleton", "V4_Skeleton_Seated (hidden)", "V4_TeacherChair", "V4_CeilingFan"]

# ======================================================================== BUS STOP: school bus
bus_col = V4col("BusStop")
bus = root("V4_SchoolBus", (101.0, -3.4, 0.0), bus_col, prop="school bus, front = +X; animate this root to drive off; roof top z 2.47")
yellow = mat("M_V4_BusYellow", "FFB300", 0.4, coat=0.45)
bglass = mat("M_V4_BusGlass", "1D2A33", 0.08, coat=0.8)
red = mat("M_V4_Red", "D8241F", 0.4, coat=0.3)
amber = mat("M_V4_Amber", "FF9A1A", 0.3, emit=0.6)
lamp = mat("M_V4_HeadLamp", "FFF6D8", 0.2, emit=3.0)
tyre = mat("M_V4_Tyre", "151515", 0.85)
bm = bmesh.new()
box(bm, (-0.25, 0, 1.45), (8.9, 2.4, 2.0), 0)                       # body
box(bm, (4.75, 0, 0.95), (1.0, 2.2, 1.0), 0)                         # hood
box(bm, (5.3, 0, 0.55), (0.14, 2.3, 0.28), 2)                        # front bumper
box(bm, (-4.75, 0, 0.55), (0.14, 2.4, 0.28), 2)                      # rear bumper
for z in (1.02, 1.32):                                               # black side rails
    box(bm, (-0.25, 0, z), (8.94, 2.44, 0.06), 2)
for sy in (-1, 1):                                                   # side windows
    for i in range(8):
        box(bm, (-3.85 + i * 0.95, sy * 1.205, 1.85), (0.82, 0.02, 0.6), 1)
box(bm, (4.21, 0, 1.85), (0.02, 2.1, 0.62), 1)                       # windscreen
box(bm, (3.55, 1.205, 1.2), (0.7, 0.025, 1.5), 1)                    # door (curb side, +Y)
box(bm, (-4.71, 0, 1.75), (0.02, 1.0, 0.7), 1)                       # rear window
for sy in (-1, 1):
    box(bm, (5.25, sy * 0.8, 1.05), (0.05, 0.25, 0.18), 3)           # headlights
    box(bm, (-4.71, sy * 0.95, 1.0), (0.05, 0.22, 0.28), 4)          # tail lights
    for sx in (-1, 1):
        box(bm, (sx * 3.9 - 0.25, sy * 0.85, 2.5), (0.18, 0.12, 0.1), 5 if sx > 0 else 4)   # roof lamps
cyl(bm, (0, 0, -0.015), 0.22, 0.22, 0.03, 4, segs=8, M=Matrix.Translation((2.2, -1.32, 1.55)) @ Matrix.Rotation(math.radians(90), 4, "X"))  # stop arm
mesh("V4_SchoolBus_Body", bm, [yellow, bglass, dark, lamp, red, amber], bus_col, bus, smooth=False, bevel=0.035)
bm = bmesh.new()
for sx in (-3.1, 3.4):
    for sy in (-1.05, 1.05):
        W = Matrix.Translation((sx, sy, 0.45)) @ Matrix.Rotation(math.radians(90), 4, "X")
        cyl(bm, (0, 0, -0.16), 0.45, 0.45, 0.32, 0, segs=24, M=W)
        cyl(bm, (0, 0, -0.17), 0.24, 0.24, 0.34, 1, segs=16, M=W)
mesh("V4_SchoolBus_Wheels", bm, [tyre, chrome], bus_col, bus)
bus_txt = mat("M_V4_BusText", "111111", 0.5)
text("V4_SchoolBus_TextFront", "SCHOOL BUS", 0.26, (4.235 + 101.0, -3.4, 2.32), (90, 0, 90), bus_txt, bus_col, parent=bus, extrude=0.01)
for sy, rz in ((-1, 0), (1, 180)):
    text(f"V4_SchoolBus_TextSide{'L' if sy < 0 else 'R'}", "SCHOOL BUS", 0.42, (101.0 - 0.6, -3.4 + sy * 1.215, 1.17),
         (90, 0, rz), bus_txt, bus_col, parent=bus, extrude=0.01)
report["BusStop"] = ["V4_SchoolBus (root V4_SchoolBus, roof z 2.47)"]

# ======================================================================== MALL: kiosk + 50 mannequins
mall = V4col("Mall")
MALLMAN_SPOT = Vector((400.0, -1.0, 0.0))      # he stands here facing -Y; the arcs fill the +Y side behind him
k = root("V4_NoRefundsKiosk", (400.0, -1.75, 0.0), mall, prop="mall man's counter; he stands at (400,-1.0) facing -Y")
bm = bmesh.new()
box(bm, (0, 0, 0.45), (1.5, 0.55, 0.9), 0)
box(bm, (0, 0, 0.92), (1.6, 0.65, 0.05), 1)
box(bm, (0.45, 0.05, 1.05), (0.4, 0.32, 0.22), 2)                    # cash register
box(bm, (0.45, -0.05, 1.18), (0.36, 0.05, 0.12), 2)
mesh("V4_NoRefundsKiosk_Body", bm, [mat("M_V4_KioskRed", "B3262C", 0.45, coat=0.3), white, dark], mall, k, bevel=0.012)
sign_m = mat("M_V4_SignWhite", "FFFFFF", 0.4, emit=0.3)
bm = bmesh.new()
box(bm, (0, -0.29, 0.5), (1.3, 0.02, 0.42), 0)
mesh("V4_NoRefundsKiosk_SignBoard", bm, [sign_m], mall, k)
text("V4_NoRefundsKiosk_Text", "NO REFUNDS", 0.2, (400.0, -1.75 - 0.31, 0.5), (90, 0, 0), red, mall, parent=k, extrude=0.008)
bm = bmesh.new()
box(bm, (0, 0.0, 1.62), (0.9, 0.04, 0.32), 0)
box(bm, (-0.4, 0.0, 1.25), (0.03, 0.03, 0.5), 1)
box(bm, (0.4, 0.0, 1.25), (0.03, 0.03, 0.5), 1)
mesh("V4_NoRefundsKiosk_TopSign", bm, [red, chrome], mall, k)
text("V4_NoRefundsKiosk_TopText", "NO REFUNDS!", 0.15, (400.0, -1.75 - 0.025, 1.62), (90, 0, 0), sign_m, mall, parent=k, extrude=0.006)

plastic = mat("M_V4_MannequinPlastic", "F1ECE3", 0.28, coat=0.6)
stand_m = mat("M_V4_MannequinStand", "3A3A3E", 0.35, metal=0.6)


def mannequin_mesh(pose):
    """R6-proportioned blank mannequin (front +Y, origin at the floor) - pose 0 arms down, 1 hands on hips,
    2 one arm up waving. Blank face = 'fifty plastic faces'."""
    bm = bmesh.new()
    s = 0.216
    base = 0.03
    for sx in (-1, 1):
        box(bm, (s / 2 * sx, 0, base + s), (s * 0.96, s * 0.96, 2 * s), 0)                 # legs
    box(bm, (0, 0, base + 3 * s), (2 * s, s, 2 * s), 0)                                    # torso
    box(bm, (0, 0, base + 4 * s + 0.02), (0.1, 0.1, 0.04), 0)                              # neck
    box(bm, (0, 0, base + 4 * s + 0.04 + 0.125), (0.25, 0.25, 0.25), 0)                    # head (no face)
    for sx in (-1, 1):
        x = 1.5 * s * sx
        if pose == 0 or (pose == 2 and sx < 0):
            box(bm, (x, 0, base + 3 * s), (s * 0.96, s * 0.96, 2 * s), 0)
        elif pose == 1:
            vs = box(bm, (x, 0, base + 3 * s), (s * 0.96, s * 0.96, 2 * s), 0)
            bmesh.ops.rotate(bm, cent=Vector((x, 0, base + 4 * s)), matrix=Matrix.Rotation(math.radians(-28 * sx), 3, "Y"), verts=vs)
        else:
            vs = box(bm, (x, 0, base + 3 * s), (s * 0.96, s * 0.96, 2 * s), 0)
            bmesh.ops.rotate(bm, cent=Vector((x, 0, base + 4 * s - 0.05)), matrix=Matrix.Rotation(math.radians(160), 3, "Y"), verts=vs)
    cyl(bm, (0, 0, 0), 0.2, 0.2, base, 1, segs=24)
    me = bpy.data.meshes.new(f"V4_MannequinMesh_{pose}")
    bm.normal_update(); bm.to_mesh(me); bm.free()
    me.materials.append(plastic); me.materials.append(stand_m)
    return me


mq_meshes = [mannequin_mesh(p) for p in range(3)]
for me in mq_meshes:
    me.use_fake_user = False
mq_col = subcol(mall, "V4_Mall_Mannequins")
# 'home' spots: behind the shop glass (north shops face -Y, south shops face +Y), 6 per shop + 2 by the doors
homes = []
for shop in range(8):
    north = shop < 4
    x0 = 386.5 + (shop % 4) * 7.0
    for i in range(6):
        homes.append(((x0 + 0.6 + i * 0.95, 7.55 if north else -7.55, 0.0), 180.0 if north else 0.0))
homes.append(((386.6, 5.8, 0.0), 270.0)); homes.append(((386.6, -5.8, 0.0), 270.0))
# final arcs behind the mall man, all facing him
rings = [(1.5, 5), (2.3, 8), (3.1, 10), (3.9, 13), (4.7, 14)]
mi = 0
for R, n in rings:
    for j in range(n):
        a0, a1 = (12, 168) if R < 3.5 else (26, 154)        # outer rings clear the corridor planters (x 392.7-395.3 / 404.7-407.3)
        a = math.radians(a0 + ((a1 - a0) * (j + 0.5) / n))
        p = MALLMAN_SPOT + Vector((R * math.cos(a), R * math.sin(a), 0))
        face = math.degrees(math.atan2(MALLMAN_SPOT.y - p.y, MALLMAN_SPOT.x - p.x)) - 90
        o = bpy.data.objects.new(f"V4_Mannequin_{mi:02d}", mq_meshes[mi % 3])
        mq_col.objects.link(o)
        o.location = p
        o.rotation_euler = (0, 0, math.radians(face))
        o["v4set"] = True
        o["home_loc"] = homes[mi][0]
        o["home_rz"] = homes[mi][1]
        o["circle_loc"] = tuple(p)
        o["circle_rz"] = face
        for poly in o.data.polygons:
            poly.use_smooth = False
        mi += 1
report["Mall"] = {"kiosk": "V4_NoRefundsKiosk", "mannequins": mi, "mall_man_spot": tuple(MALLMAN_SPOT)}

# ======================================================================== LIVING ROOM -> NARRATOR'S BEDROOM
bed_col = V4col("LivingRoom")
hidden = 0
for n in ("Living_living_pack", "Living_living_pack.001", "Living_living_pack.002", "Living_living_pack.003",
          "Living_coffee_table", "Living_armchair", "AST_Liv_vase", "AST_Liv_books", "AST_Liv_duck",
          "AST_Liv_sidetable", "AST_Liv_sideplant", "AST_Liv_pillows", "AST_Liv_pendant", "LivingRoom_Rug"):
    hidden += hide_tree(n)
blanket = mat("M_V4_BlanketBlue", "2F6FD1", 0.8)
sheet = mat("M_V4_Sheet", "F3F1EA", 0.85)
# bed against the north-west corner, head at the west wall
b = root("V4_Bed", (497.25, 3.35, 0.0), bed_col, prop="kid bed")
bm = bmesh.new()
box(bm, (0, 0, 0.18), (2.2, 1.15, 0.24), 0)                          # frame
box(bm, (-1.08, 0, 0.55), (0.08, 1.15, 0.9), 0)                      # headboard
box(bm, (1.08, 0, 0.35), (0.08, 1.15, 0.5), 0)                       # footboard
for sx in (-1, 1):
    for sy in (-1, 1):
        box(bm, (1.04 * sx, 0.53 * sy, 0.05), (0.1, 0.1, 0.1), 0)
mesh("V4_Bed_Frame", bm, [wood], bed_col, b, bevel=0.015)
bm = bmesh.new()
box(bm, (0.02, 0, 0.38), (2.06, 1.05, 0.18), 0)
mesh("V4_Bed_Mattress", bm, [sheet], bed_col, b, bevel=0.03)
bm = bmesh.new()
pillow(bm, (-0.78, 0, 0.47), 0.36, 0.7, 0.14)
mesh("V4_Bed_Pillow", bm, [sheet], bed_col, b)
bm = bmesh.new()
box(bm, (0.25, 0, 0.49), (1.5, 1.1, 0.06), 0)
mesh("V4_Bed_Blanket", bm, [blanket], bed_col, b, bevel=0.025)
# homework desk + chair on the east wall
d = root("V4_KidDesk", (503.55, -0.3, 0.0), bed_col, rz=90, prop="Narrator's desk; homework on top")
bm = bmesh.new()
box(bm, (0, 0, 0.72), (1.2, 0.6, 0.05), 0)
for sx in (-1, 1):
    box(bm, (0.56 * sx, 0, 0.36), (0.05, 0.56, 0.7), 0)
box(bm, (0.33, 0, 0.55), (0.48, 0.55, 0.3), 1)                       # drawer block
mesh("V4_KidDesk_Body", bm, [wood, mat("M_V4_DeskGreen", "3FAF6A", 0.5)], bed_col, d, bevel=0.01)
hw = root("V4_Homework", (503.5, -0.35, 0.745), bed_col, rz=90, prop="finished homework (shot 37)")
bm = bmesh.new()
box(bm, (0, 0, 0.012), (0.3, 0.22, 0.024), 0)
box(bm, (0.32, 0.02, 0.01), (0.24, 0.32, 0.02), 1)
box(bm, (-0.2, 0.15, 0.008), (0.14, 0.012, 0.012), 2)
mesh("V4_Homework_Stack", bm, [white, mat("M_V4_NotebookRed", "C33A3A", 0.6), mat("M_V4_Pencil", "F2C230", 0.5)], bed_col, hw)
text("V4_Homework_Mark", "A+", 0.08, (503.5, -0.35, 0.775), (0, 0, 90), red, bed_col, parent=hw, extrude=0.002)
c2 = root("V4_KidChair", (502.95, -0.3, 0.0), bed_col, rz=-90, prop="desk chair")
bm = bmesh.new()
box(bm, (0, 0, 0.42), (0.42, 0.42, 0.05), 0)
box(bm, (0, -0.2, 0.68), (0.42, 0.04, 0.45), 0)
for sx in (-1, 1):
    for sy in (-1, 1):
        box(bm, (0.18 * sx, 0.18 * sy, 0.2), (0.035, 0.035, 0.4), 0)
mesh("V4_KidChair_Body", bm, [mat("M_V4_ChairRed", "D8432F", 0.5)], bed_col, c2, bevel=0.008)
# toy shelf (cubbies) on the south wall
ts = root("V4_ToyShelf", (497.6, -3.78, 0.0), bed_col, prop="toy shelf; clean state lines toys up by colour on top")
bm = bmesh.new()
W, H, D = 1.6, 0.9, 0.36
box(bm, (0, 0, 0.015), (W, D, 0.03), 0); box(bm, (0, 0, H), (W, D, 0.03), 0); box(bm, (0, 0, H / 2), (W, D, 0.03), 0)
for i in range(4):
    box(bm, (-W / 2 + i * W / 3, 0, H / 2), (0.03, D, H), 0)
box(bm, (0, -D / 2 + 0.01, H / 2), (W, 0.01, H), 0)
mesh("V4_ToyShelf_Body", bm, [white], bed_col, ts, bevel=0.005)
# round rug, dresser and a beanbag so the 8 x 8 m room reads as a kid's bedroom
rug = root("V4_KidRug", (499.9, 0.2, 0.0), bed_col, prop="round kid rug")
bm = bmesh.new()
for i, (rr, h) in enumerate(((1.35, "1E88E5"), (1.0, "FDD835"), (0.65, "E53935"), (0.3, "43A047"))):
    cyl(bm, (0, 0, 0.004 + i * 0.002), rr, rr, 0.006, i, segs=48)
mesh("V4_KidRug_Mesh", bm, [mat(f"M_V4_Rug_{h}", h, 0.95) for h in ("1E88E5", "FDD835", "E53935", "43A047")], bed_col, rug)
dz = root("V4_Dresser", (502.4, 3.72, 0.0), bed_col, rz=180, prop="dresser")
bm = bmesh.new()
box(bm, (0, 0, 0.5), (1.1, 0.48, 1.0), 0)
for k in range(3):
    box(bm, (0, 0.245, 0.2 + k * 0.3), (1.0, 0.02, 0.26), 1)
    box(bm, (0, 0.265, 0.2 + k * 0.3), (0.14, 0.03, 0.04), 2)
mesh("V4_Dresser_Body", bm, [white, mat("M_V4_DrawerBlue", "64B5F6", 0.5), chrome], bed_col, dz, bevel=0.008)
bb_ = root("V4_Beanbag", (502.6, -2.4, 0.0), bed_col, prop="beanbag")
metaball_mesh("V4_Beanbag_Mesh", [((0, 0, 0.22), 0.45, (1.0, 1.0, 0.55)), ((0, -0.18, 0.42), 0.3, (1.0, 0.6, 0.7))],
              mat("M_V4_Beanbag", "FB8C00", 0.8), bed_col, bb_, res=0.06)

# the door on the south wall: Boolean cut + frame + hinged slab + a short hallway behind it
DX0, DX1, DZ = 499.6, 500.5, 2.05
cut = bpy.data.objects.new("V4_DoorCutter", bpy.data.meshes.new("V4_DoorCutter"))
bm = bmesh.new(); box(bm, ((DX0 + DX1) / 2, -4.1, DZ / 2 - 0.01), (DX1 - DX0, 0.6, DZ + 0.02), 0); bm.to_mesh(cut.data); bm.free()
bed_col.objects.link(cut); cut["v4set"] = True
cut.display_type = "WIRE"; cut.hide_render = True; cut.visible_camera = False
cut.hide_set(True)          # never in viewport stills/playblasts; the Boolean still cuts
cut_n = 0
for o in bpy.data.collections["SET_LivingRoom"].all_objects:
    if o.type != "MESH" or o.get("v4set"):
        continue
    ws = [o.matrix_world @ Vector(c) for c in o.bound_box]
    if min(v.y for v in ws) < -3.9 and max(v.y for v in ws) > -4.3 and min(v.x for v in ws) < DX1 and max(v.x for v in ws) > DX0 \
            and min(v.z for v in ws) < DZ and (o.name.startswith(("LivingRoom_WallS", "ENV_Liv_Baseboard", "LivingRoom_Cornice"))):
        md = o.modifiers.new("V4_DoorCut", "BOOLEAN"); md.object = cut; md.operation = "DIFFERENCE"; md.solver = "EXACT"
        cut_n += 1
dr = root("V4_Door", ((DX0 + DX1) / 2, -4.0, 0.0), bed_col, prop="bedroom door; rotate V4_Door_Hinge Z to open (into the room = negative)")
bm = bmesh.new()
for x in (DX0 - 0.04, DX1 + 0.04):
    box(bm, (x - (DX0 + DX1) / 2, 0.0, DZ / 2 + 0.02), (0.08, 0.26, DZ + 0.04), 0)
box(bm, (0, 0, DZ + 0.06), ((DX1 - DX0) + 0.16, 0.26, 0.08), 0)
mesh("V4_Door_Frame", bm, [white], bed_col, dr, bevel=0.006)
hinge = bpy.data.objects.new("V4_Door_Hinge", None); hinge.empty_display_size = 0.15
bed_col.objects.link(hinge); hinge["v4set"] = True; hinge.parent = dr; hinge.location = (-(DX1 - DX0) / 2, 0.0, 0.0)
bm = bmesh.new()
box(bm, ((DX1 - DX0) / 2, 0, DZ / 2), (DX1 - DX0 - 0.02, 0.045, DZ - 0.02), 0)
box(bm, ((DX1 - DX0) - 0.1, 0.04, 1.0), (0.06, 0.05, 0.03), 1)
box(bm, ((DX1 - DX0) - 0.1, -0.04, 1.0), (0.06, 0.05, 0.03), 1)
for zz in (0.55, 1.45):
    box(bm, ((DX1 - DX0) / 2, 0.026, zz), (DX1 - DX0 - 0.22, 0.01, 0.6), 2)
mesh("V4_Door_Slab", bm, [mat("M_V4_DoorWhite", "F2EFE8", 0.45, coat=0.3), chrome, mat("M_V4_DoorPanel", "E3DED3", 0.5)], bed_col, hinge, bevel=0.006)
hall = root("V4_Hallway", ((DX0 + DX1) / 2, -4.2, 0.0), bed_col, prop="short hallway behind the bedroom door")
bm = bmesh.new()
box(bm, (0, -0.8, -0.01), (1.8, 1.6, 0.02), 0)
box(bm, (0, -1.62, 1.4), (1.8, 0.04, 2.8), 1)
for sx in (-1, 1):
    box(bm, (sx * 0.92, -0.8, 1.4), (0.04, 1.6, 2.8), 1)
box(bm, (0, -0.8, 2.8), (1.8, 1.6, 0.02), 1)
mesh("V4_Hallway_Shell", bm, [wood_dk, mat("M_V4_HallWall", "E9DCC4", 0.85)], bed_col, hall, smooth=False)
hl = bpy.data.lights.new("V4_HallwayLight", "POINT"); hl.energy = 60; hl.color = (1.0, 0.88, 0.7); hl.shadow_soft_size = 0.3
hlo = bpy.data.objects.new("V4_HallwayLight", hl); bed_col.objects.link(hlo); hlo["v4set"] = True
hlo.parent = hall; hlo.location = (0, -0.9, 2.4)

# messy and clean states (keyed by blocking: mess visible until the clean-up, clean after)
mess = subcol(bed_col, "V4_Bedroom_Mess")
clean = subcol(bed_col, "V4_Bedroom_Clean")
toy_cols = ["E53935", "FB8C00", "FDD835", "43A047", "1E88E5", "8E24AA"]
toy_ms = [mat(f"M_V4_Toy_{h}", h, 0.45, coat=0.4) for h in toy_cols]
sock_ms = [mat(f"M_V4_Sock_{h}", h, 0.85) for h in ("F4F4F4", "E57373", "64B5F6", "FFD54F", "81C784")]
rm = root("V4_Mess", (500.0, 0.0, 0.0), mess, prop="messy room")
for i in range(14):                                   # socks on the floor
    x, y = rnd.uniform(497.4, 503.0), rnd.uniform(-3.2, 2.4)
    bm = bmesh.new()
    box(bm, (0, 0, 0.02), (0.09, 0.22, 0.035), 0); box(bm, (0.04, 0.1, 0.02), (0.15, 0.08, 0.035), 0)
    o = mesh(f"V4_Mess_Sock{i:02d}", bm, [sock_ms[i % 5]], mess, None, bevel=0.012)
    o.location = (x, y, 0.0); o.rotation_euler = (0, 0, rnd.uniform(0, 6.28)); o.parent = rm; o.matrix_parent_inverse = rm.matrix_world.inverted()
for i in range(18):                                   # toy blocks scattered
    x, y = rnd.uniform(497.2, 503.0), rnd.uniform(-3.3, 2.2)
    bm = bmesh.new(); s = rnd.uniform(0.08, 0.14)
    box(bm, (0, 0, s / 2), (s, s, s), 0)
    o = mesh(f"V4_Mess_Toy{i:02d}", bm, [toy_ms[i % 6]], mess, None, smooth=False, bevel=0.01)
    o.location = (x, y, 0.0); o.rotation_euler = (0, 0, rnd.uniform(0, 6.28)); o.parent = rm; o.matrix_parent_inverse = rm.matrix_world.inverted()
pile = metaball_mesh("V4_Mess_ClothesPile", [((0, 0, 0.08), 0.32, (1.4, 1.0, 0.45)), ((0.25, 0.15, 0.16), 0.24, (1.0, 1.0, 0.6)),
                                              ((-0.2, 0.1, 0.12), 0.22, (1.1, 0.9, 0.5))], blanket, mess, rm, res=0.06)
pile.location = (501.2, 1.9, 0.0); pile.matrix_parent_inverse = rm.matrix_world.inverted()
bm = bmesh.new()
box(bm, (0, 0, 0.6), (1.6, 1.15, 0.1), 0)
o = mesh("V4_Mess_BlanketOff", bm, [blanket], mess, None, bevel=0.03)   # blanket half pulled off the bed
o.location = (498.2, 2.6, 0.0); o.rotation_euler = (math.radians(-35), 0, 0); o.parent = rm; o.matrix_parent_inverse = rm.matrix_world.inverted()
for o in mess.all_objects:
    o["v4state"] = "messy"

rc = root("V4_Clean", (500.0, 0.0, 0.0), clean, prop="clean room")
for i, h in enumerate(toy_cols):                      # toys lined up by colour on top of the toy shelf
    for j in range(3):
        bm = bmesh.new(); box(bm, (0, 0, 0.06), (0.11, 0.11, 0.12), 0)
        o = mesh(f"V4_Clean_Toy{i}{j}", bm, [toy_ms[i]], clean, None, smooth=False, bevel=0.01)
        o.location = (497.6 - 0.75 + (i * 3 + j) * 0.085, -3.75, 0.915); o.parent = rc; o.matrix_parent_inverse = rc.matrix_world.inverted()
for i in range(10):                                   # folded sock stacks on the bed
    bm = bmesh.new(); box(bm, (0, 0, 0.015), (0.14, 0.1, 0.03), 0)
    o = mesh(f"V4_Clean_Sock{i:02d}", bm, [sock_ms[i % 5]], clean, None, bevel=0.008)
    o.location = (497.6 + (i // 5) * 0.2, 3.05 + (i % 5) * 0.0, 0.52 + (i % 5) * 0.03); o.parent = rc; o.matrix_parent_inverse = rc.matrix_world.inverted()
for o in clean.all_objects:
    o["v4state"] = "clean"
    hide(o)
report["Bedroom"] = {"hidden_living_room_objects": hidden, "door_cuts": cut_n,
                     "mess": len(mess.all_objects), "clean": len(clean.all_objects)}

# ======================================================================== KITCHEN: dinner table + cookie jar
kit = V4col("Kitchen")
for n in ("AST_K_vase_table", "AST_K_bowl_table", "AST_K_lemon2", "AST_K_lime"):
    hide_tree(n)
TZ = 0.92
cookie_m = mat("M_V4_Cookie", "C8873F", 0.75)
chip_m = mat("M_V4_Choc", "3B2416", 0.5)
plate_m = mat("M_V4_Plate", "FAFAF7", 0.25, coat=0.5)
soup_m = mat("M_V4_Soup", "E07A2C", 0.3, coat=0.4)


def cookie_bm(bm, c, r=0.045, mi_c=0, mi_k=1):
    cyl(bm, c, r, r * 0.95, 0.016, mi_c, segs=16)
    for k in range(5):
        a = k * 1.3
        box(bm, (c[0] + 0.55 * r * math.cos(a), c[1] + 0.55 * r * math.sin(a), c[2] + 0.017), (0.012, 0.012, 0.008), mi_k)


t = root("V4_DinnerTable", (-2.4, -1.77, TZ), kit, prop="dinner: plate with the LAST cookie, 3 soup bowls, candle")
bm = bmesh.new()
cyl(bm, (0, 0, 0), 0.16, 0.13, 0.025, 0, segs=32)
mesh("V4_CookiePlate", bm, [plate_m], kit, t)
lc = root("V4_LastCookie", (-2.4, -1.77, TZ + 0.025), kit, prop="the last cookie - Grandma takes it (shot 35)")
bm = bmesh.new(); cookie_bm(bm, (0, 0, 0))
mesh("V4_LastCookie_Mesh", bm, [cookie_m, chip_m], kit, lc)
seats = {"Narrator": (-2.09, -2.23), "Mom": (-2.71, -2.23), "Grandma": (-2.09, -1.37)}
for who, (sx, sy) in seats.items():
    by = sy + (0.24 if sy < -1.77 else -0.24)
    bw = root(f"V4_SoupBowl_{who}", (sx, by, TZ), kit, prop=f"{who}'s soup bowl (steam FX at dinner)")
    bm = bmesh.new()
    ring_wall(bm, (0, 0, 0), 0.075, 0.085, 0.0, 0.07, 0, segs=24)
    cyl(bm, (0, 0, 0.0), 0.075, 0.075, 0.012, 0, segs=24)
    cyl(bm, (0, 0, 0.05), 0.076, 0.076, 0.005, 1, segs=24)
    mesh(f"V4_SoupBowl_{who}_Mesh", bm, [plate_m, soup_m], kit, bw)
    if who != "Mom":                                  # Mom's spoon is a hand prop (V4_Spoon)
        bm = bmesh.new()
        box(bm, (0.12, 0, 0.004), (0.15, 0.018, 0.006), 0); ell(bm, (0.035, 0, 0.008), (0.03, 0.022, 0.008), 0, segs=10)
        mesh(f"V4_TableSpoon_{who}", bm, [chrome], kit, bw)
cdl = root("V4_Candle", (-2.85, -1.77, TZ), kit, prop="candle - flame stops in the freeze")
bm = bmesh.new()
cyl(bm, (0, 0, 0), 0.05, 0.05, 0.012, 0, segs=16)
cyl(bm, (0, 0, 0.012), 0.022, 0.022, 0.14, 1, segs=16)
mesh("V4_Candle_Body", bm, [chrome, mat("M_V4_Wax", "F7EBD0", 0.6)], kit, cdl)
bm = bmesh.new(); ell(bm, (0, 0, 0.18), (0.012, 0.012, 0.03), 0, segs=10)
mesh("V4_Candle_Flame", bm, [mat("M_V4_Flame", "FFB347", 0.3, emit=12.0)], kit, cdl)
fl = bpy.data.lights.new("V4_CandleLight", "POINT"); fl.energy = 8; fl.color = (1.0, 0.72, 0.4); fl.shadow_soft_size = 0.02
flo = bpy.data.objects.new("V4_CandleLight", fl); kit.objects.link(flo); flo["v4set"] = True; flo.parent = cdl; flo.location = (0, 0, 0.2)
# cookie jar on the counter, overflowing
jx, jy = -0.1, -1.3
jz = surface_z(jx, jy)
j = root("V4_CookieJar", (jx, jy, jz), kit, prop="Grandma's cookie jar - never empty (shot 37)")
bm = bmesh.new()
ring_wall(bm, (0, 0, 0), 0.11, 0.12, 0.0, 0.26, 0, segs=32)
cyl(bm, (0, 0, 0), 0.12, 0.12, 0.012, 0, segs=32)
mesh("V4_CookieJar_Glass", bm, [glass], kit, j)
bm = bmesh.new()
for i in range(26):
    a, rr = rnd.uniform(0, 6.28), rnd.uniform(0, 0.06)
    cookie_bm(bm, (rr * math.cos(a), rr * math.sin(a), 0.015 + i * 0.0105))
for i in range(7):                                    # overflowing heap on top + a couple on the counter
    a = rnd.uniform(0, 6.28)
    cookie_bm(bm, (0.05 * math.cos(a), 0.05 * math.sin(a), 0.29 + i * 0.016))
for p in ((0.2, 0.05), (0.17, -0.12)):
    cookie_bm(bm, (p[0], p[1], 0.0))
mesh("V4_CookieJar_Cookies", bm, [cookie_m, chip_m], kit, j)
bm = bmesh.new()
cyl(bm, (0, 0, 0), 0.125, 0.115, 0.03, 0, segs=32); ell(bm, (0, 0, 0.045), (0.03, 0.03, 0.025), 0, segs=12)
o = mesh("V4_CookieJar_Lid", bm, [mat("M_V4_JarLid", "D9534F", 0.4, coat=0.4)], kit, j)
o.location = (0.24, 0.12, 0.0); o.rotation_euler = (math.radians(70), 0, 0.4)   # knocked off by the overflow
text("V4_CookieJar_Label", "COOKIES", 0.045, (jx, jy - 0.125, jz + 0.13), (90, 0, 0), red, kit, parent=j, extrude=0.003)
report["Kitchen"] = ["V4_DinnerTable", "V4_LastCookie", "V4_SoupBowl x3", "V4_Candle", f"V4_CookieJar on counter z={jz:.3f}"]

# ======================================================================== PROP LIBRARY (hand props, x = 600, hidden)
lib = bpy.data.collections.new("V4_PropLib")
bpy.context.scene.collection.children.link(lib)
r = root("V4_Chalk", (600.0, 0.0, 1.0), lib, hand="Ma'am (frozen mid-air shot 2, dropped shot 11)")
bm = bmesh.new(); cyl(bm, (0, 0, -0.04), 0.008, 0.008, 0.08, 0, segs=10)
mesh("V4_Chalk_Mesh", bm, [white], lib, r)
r = root("V4_LunchBox", (600.0, 1.0, 1.0), lib, hand="Narrator's lunch (shots 14-15)")
bm = bmesh.new()
box(bm, (0, 0, 0.09), (0.28, 0.12, 0.18), 0); box(bm, (0, 0, 0.185), (0.29, 0.13, 0.02), 1)
box(bm, (0, 0, 0.23), (0.12, 0.025, 0.02), 1); box(bm, (-0.055, 0, 0.21), (0.02, 0.025, 0.04), 1); box(bm, (0.055, 0, 0.21), (0.02, 0.025, 0.04), 1)
mesh("V4_LunchBox_Body", bm, [mat("M_V4_LunchRed", "E53935", 0.4, coat=0.4), white], lib, r, bevel=0.01)
r = root("V4_ChocolateBar", (600.0, 2.0, 1.0), lib, hand="Max's chocolate (shot 15)")
bm = bmesh.new()
box(bm, (0, 0, 0), (0.16, 0.07, 0.015), 0); box(bm, (0.07, 0, 0), (0.03, 0.072, 0.017), 1)
mesh("V4_ChocolateBar_Body", bm, [mat("M_V4_Wrapper", "6A1B9A", 0.35, coat=0.5), mat("M_V4_Foil", "D6D6D6", 0.2, metal=1.0)], lib, r, bevel=0.003)
r = root("V4_Watermelon", (600.0, 3.0, 1.0), lib, hand="swapped for the football (shot 20); kicked at Coach (shot 22)")
bm = bmesh.new(); stripe_ell(bm, (0, 0, 0.13), (0.2, 0.15, 0.14), 0, 1, segs=32, bands=14)
mesh("V4_Watermelon_Body", bm, [mat("M_V4_MelonDark", "1E5E2A", 0.35, coat=0.5), mat("M_V4_MelonLight", "6DB24A", 0.35, coat=0.5)], lib, r)
r = root("V4_Cookie", (600.0, 4.0, 1.0), lib, hand="spare cookie for hands")
bm = bmesh.new(); cookie_bm(bm, (0, 0, 0))
mesh("V4_Cookie_Mesh", bm, [cookie_m, chip_m], lib, r)
r = root("V4_Spoon", (600.0, 5.0, 1.0), lib, hand="Mom's spoon, frozen halfway to her mouth (shot 32)")
bm = bmesh.new(); box(bm, (0.08, 0, 0), (0.15, 0.018, 0.006), 0); ell(bm, (-0.005, 0, 0.004), (0.03, 0.022, 0.008), 0, segs=10)
mesh("V4_Spoon_Mesh", bm, [chrome], lib, r)
r = root("V4_RefundCash", (600.0, 6.0, 1.0), lib, hand="mall man hands out refunds (shot 28)")
bm = bmesh.new()
for i in range(4):
    box(bm, (0, 0, i * 0.004), (0.16, 0.07, 0.003), 0, rz=rnd.uniform(-8, 8))
mesh("V4_RefundCash_Mesh", bm, [mat("M_V4_Cash", "7FC46B", 0.7)], lib, r)
lib.hide_render = True
for lc in bpy.context.view_layer.layer_collection.children:
    if lc.name == "V4_PropLib":
        lc.hide_viewport = True
report["PropLib"] = ["V4_Chalk", "V4_LunchBox", "V4_ChocolateBar", "V4_Watermelon", "V4_Cookie", "V4_Spoon", "V4_RefundCash"]

bpy.ops.file.make_paths_relative()
bpy.ops.wm.save_mainfile()
result = report
