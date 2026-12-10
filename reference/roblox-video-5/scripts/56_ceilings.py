"""Realistic ceilings for the four interior sets (checked in EEVEE).
Kitchen / Living room: painted plaster (existing Poly Haven maps) with the 0.35 fake-bounce glow cut to a hint,
  soft darkening into the wall junction + ambient occlusion, a coved crown moulding round the room, and recessed
  downlights (satin trim + warm emissive lens) avoiding the pendant lamps.
Classroom / Mall: suspended acoustic-tile ceiling (0.6 m grid, raised white T-bars, fissured tiles) with
  fluorescent troffers (classroom 0.6 x 1.2, mall 1.2 x 1.2 panels) aligned to the grid.
Re-runnable: removes its own nodes (CEIL_*) and objects (collection <Set>_CeilingDetail) first.
Original emission is stored on the material as ["ceil_orig_emission"]. STAGE="restore" undoes it."""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

STAGE = globals().get("STAGE", "apply")
ROOMS = {  # ceiling object, x0, x1, y0, y1, z, style
    "Kitchen": ("Kitchen_Ceiling", -4.5, 4.5, -4.5, 4.5, 3.0, "plaster"),
    "LivingRoom": ("LivingRoom_Ceiling", 496.0, 504.0, -4.0, 4.0, 2.8, "plaster"),
    "Classroom": ("Classroom_Ceiling", 195.0, 205.0, -5.0, 5.0, 3.2, "tiles"),
    "Mall": ("Mall_Ceiling", 386.0, 414.0, -11.0, 11.0, 6.0, "tiles"),
}
DOWNLIGHTS = {"Kitchen": [(-2.6, 2.4), (0.0, 2.4), (2.6, 2.4), (-0.6, -3.0), (3.2, -3.0), (-3.4, 0.4)],
              "LivingRoom": [(497.6, -2.2), (502.4, -2.2), (497.6, 2.6), (502.4, 2.6)]}
TROFFERS = {"Classroom": [(x, y, 0.6, 1.2) for x in (197.7, 202.5) for y in (-3.0, 0.0, 3.0)],
            "Mall": [(x, y, 1.2, 1.2) for x in (389.4, 394.2, 399.0, 403.8, 408.6) for y in (-7.2, -2.4, 2.4, 7.2)]}
rep = {}


def link_obj(o, col):
    col.objects.link(o)


def detail_col(room, ceil_obj):
    name = f"{room}_CeilingDetail"
    c = bpy.data.collections.get(name)
    if c:
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
    else:
        c = bpy.data.collections.new(name)
        ceil_obj.users_collection[0].children.link(c)
    return c


def principled(name, rgb, rough=0.5, metal=0.0, emit=None, estr=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree; t.nodes.clear()
    o = t.nodes.new("ShaderNodeOutputMaterial"); b = t.nodes.new("ShaderNodeBsdfPrincipled")
    t.links.new(b.outputs[0], o.inputs[0])
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = estr
    m.diffuse_color = (*rgb, 1)
    return m


def wall_shade(t, x0, x1, y0, y1, color_socket, out_socket, strength=0.3, reach=0.9):
    """colour * (1 - strength * (1 - smoothstep(dist to nearest wall / reach))) * AO^0.6"""
    N = t.nodes; L = t.links
    geo = N.new("ShaderNodeNewGeometry"); geo.name = "CEIL_Geo"; geo.location = (-1400, -700)
    sep = N.new("ShaderNodeSeparateXYZ"); sep.name = "CEIL_Sep"; sep.location = (-1200, -700)
    L.new(geo.outputs["Position"], sep.inputs[0])

    def M(op, a, b, nm, loc):
        n = N.new("ShaderNodeMath"); n.operation = op; n.name = nm; n.location = loc
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]
    dx = M("MINIMUM", M("SUBTRACT", sep.outputs[0], x0, "CEIL_a", (-1000, -600)),
           M("SUBTRACT", x1, sep.outputs[0], "CEIL_b", (-1000, -680)), "CEIL_dx", (-820, -640))
    dy = M("MINIMUM", M("SUBTRACT", sep.outputs[1], y0, "CEIL_c", (-1000, -760)),
           M("SUBTRACT", y1, sep.outputs[1], "CEIL_d", (-1000, -840)), "CEIL_dy", (-820, -800))
    d = M("MINIMUM", dx, dy, "CEIL_d2", (-650, -720))
    mr = N.new("ShaderNodeMapRange"); mr.name = "CEIL_MR"; mr.location = (-480, -720)
    mr.interpolation_type = "SMOOTHSTEP"
    mr.inputs["From Min"].default_value = 0.0; mr.inputs["From Max"].default_value = reach
    mr.inputs["To Min"].default_value = 1 - strength; mr.inputs["To Max"].default_value = 1.0
    L.new(d, mr.inputs["Value"])
    ao = N.new("ShaderNodeAmbientOcclusion"); ao.name = "CEIL_AO"; ao.location = (-480, -950)
    ao.inputs["Distance"].default_value = 0.6
    aop = M("POWER", ao.outputs["AO"], 0.6, "CEIL_AOpow", (-300, -950))
    f = M("MULTIPLY", mr.outputs[0], aop, "CEIL_fac", (-160, -800))
    # warm paint tint + large, faint paint mottling
    tint = N.new("ShaderNodeMix"); tint.data_type = "RGBA"; tint.blend_type = "MULTIPLY"; tint.name = "CEIL_Tint"
    tint.location = (-160, -400); tint.inputs[0].default_value = 1.0
    tint.inputs[7].default_value = (1.0, 0.955, 0.89, 1)
    L.new(color_socket, tint.inputs[6])
    mot = N.new("ShaderNodeTexNoise"); mot.name = "CEIL_Mottle"; mot.location = (-480, -1150)
    mot.inputs["Scale"].default_value = 0.8; mot.inputs["Detail"].default_value = 3.0
    L.new(geo.outputs["Position"], mot.inputs["Vector"])
    mot_r = N.new("ShaderNodeMapRange"); mot_r.name = "CEIL_MotR"; mot_r.location = (-300, -1150)
    mot_r.inputs["To Min"].default_value = 0.94; mot_r.inputs["To Max"].default_value = 1.04
    L.new(mot.outputs["Fac"], mot_r.inputs["Value"])
    f = M("MULTIPLY", f, mot_r.outputs[0], "CEIL_fac2", (-60, -900))
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.name = "CEIL_Mul"
    mix.location = (0, -500); mix.inputs[0].default_value = 1.0
    L.new(tint.outputs[2], mix.inputs[6])
    L.new(f, mix.inputs[7])
    L.new(mix.outputs[2], out_socket)


def strip_ceil_nodes(t):
    for n in list(t.nodes):
        if n.name.startswith("CEIL_"):
            t.nodes.remove(n)


def plaster(room, mat, x0, x1, y0, y1):
    t = mat.node_tree
    strip_ceil_nodes(t)
    b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    if "ceil_orig_emission" not in mat:
        mat["ceil_orig_emission"] = b.inputs["Emission Strength"].default_value
    b.inputs["Emission Strength"].default_value = 0.08
    src = t.nodes["Mix.001"].outputs["Result"] if "Mix.001" in t.nodes else None
    if src is None:
        return
    wall_shade(t, x0, x1, y0, y1, src, b.inputs["Base Color"], 0.45, 1.2)


def tiles_mat(name, x0, x1, y0, y1, tile=0.6):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree; t.nodes.clear(); N, L = t.nodes, t.links
    out = N.new("ShaderNodeOutputMaterial"); out.location = (700, 0)
    b = N.new("ShaderNodeBsdfPrincipled"); b.location = (400, 0)
    L.new(b.outputs[0], out.inputs[0])
    b.inputs["Emission Color"].default_value = (1, 1, 1, 1); b.inputs["Emission Strength"].default_value = 0.10
    geo = N.new("ShaderNodeNewGeometry"); geo.location = (-1400, 200)
    sep = N.new("ShaderNodeSeparateXYZ"); sep.location = (-1200, 200)
    L.new(geo.outputs["Position"], sep.inputs[0])

    def M(op, a, b_, loc):
        n = N.new("ShaderNodeMath"); n.operation = op; n.location = loc
        for i, v in enumerate((a, b_)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            elif v is not None:
                L.new(v, n.inputs[i])
        return n.outputs[0]
    bars = []
    for k, ax in enumerate((0, 1)):
        q = M("DIVIDE", sep.outputs[ax], tile, (-1000, 300 - k * 200))
        fr = M("FRACT", q, None, (-850, 300 - k * 200))
        dd = M("MINIMUM", fr, M("SUBTRACT", 1.0, fr, (-850, 220 - k * 200)), (-700, 300 - k * 200))
        mr = N.new("ShaderNodeMapRange"); mr.location = (-550, 300 - k * 200)
        mr.inputs["From Min"].default_value = 0.012 / tile; mr.inputs["From Max"].default_value = 0.022 / tile
        mr.inputs["To Min"].default_value = 1.0; mr.inputs["To Max"].default_value = 0.0
        L.new(dd, mr.inputs["Value"])
        bars.append(mr.outputs[0])
    bar = M("MAXIMUM", bars[0], bars[1], (-380, 200))
    # fissured acoustic tile: specks + soft mottling
    nz = N.new("ShaderNodeTexNoise"); nz.location = (-700, -150); nz.inputs["Scale"].default_value = 420.0
    nz.inputs["Detail"].default_value = 6.0
    L.new(geo.outputs["Position"], nz.inputs["Vector"])
    vor = N.new("ShaderNodeTexVoronoi"); vor.location = (-700, -400); vor.inputs["Scale"].default_value = 160.0
    vor.feature = "DISTANCE_TO_EDGE"
    L.new(geo.outputs["Position"], vor.inputs["Vector"])
    specks = N.new("ShaderNodeMapRange"); specks.location = (-500, -400)
    specks.inputs["From Min"].default_value = 0.0; specks.inputs["From Max"].default_value = 0.06
    specks.inputs["To Min"].default_value = 0.72; specks.inputs["To Max"].default_value = 1.0
    L.new(vor.outputs["Distance"], specks.inputs["Value"])
    tcol = N.new("ShaderNodeMix"); tcol.data_type = "RGBA"; tcol.location = (-300, -250)
    tcol.inputs[0].default_value = 0.25
    tcol.inputs[6].default_value = (0.80, 0.79, 0.76, 1); tcol.inputs[7].default_value = (0.70, 0.69, 0.66, 1)
    L.new(nz.outputs["Fac"], tcol.inputs[0])
    tsp = N.new("ShaderNodeMix"); tsp.data_type = "RGBA"; tsp.blend_type = "MULTIPLY"; tsp.location = (-120, -250)
    tsp.inputs[0].default_value = 1.0
    L.new(tcol.outputs[2], tsp.inputs[6]); L.new(specks.outputs[0], tsp.inputs[7])
    cmix = N.new("ShaderNodeMix"); cmix.data_type = "RGBA"; cmix.location = (60, 0)
    L.new(bar, cmix.inputs[0]); L.new(tsp.outputs[2], cmix.inputs[6])
    cmix.inputs[7].default_value = (0.93, 0.93, 0.93, 1)
    rough = N.new("ShaderNodeMix"); rough.data_type = "FLOAT"; rough.location = (60, -200)
    L.new(bar, rough.inputs[0]); rough.inputs[2].default_value = 0.95; rough.inputs[3].default_value = 0.35
    L.new(rough.outputs[0], b.inputs["Roughness"])
    hgt = M("ADD", M("MULTIPLY", bar, 1.0, (-200, 400)), M("MULTIPLY", specks.outputs[0], 0.15, (-200, 480)), (-60, 420))
    bump = N.new("ShaderNodeBump"); bump.location = (200, 300)
    bump.inputs["Strength"].default_value = 0.6; bump.inputs["Distance"].default_value = 0.004
    L.new(hgt, bump.inputs["Height"]); L.new(bump.outputs["Normal"], b.inputs["Normal"])
    wall_shade(t, x0, x1, y0, y1, cmix.outputs[2], b.inputs["Base Color"], 0.28, 1.2)
    m.diffuse_color = (0.8, 0.8, 0.78, 1)
    return m


def cornice(room, col, x0, x1, y0, y1, z, mat):
    prof = [(0.0, 0.0), (0.0, -0.025), (0.012, -0.038), (0.03, -0.055), (0.055, -0.075), (0.085, -0.088),
            (0.11, -0.092), (0.11, -0.1), (0.0, -0.1)]
    corners = [((x0, y0), (1, 1)), ((x1, y0), (-1, 1)), ((x1, y1), (-1, -1)), ((x0, y1), (1, -1))]
    bm = bmesh.new()
    rings = []
    for (cx, cy), (sx, sy) in corners:
        rings.append([bm.verts.new((cx + sx * o, cy + sy * o, z + dz)) for o, dz in prof])
    n = len(prof)
    for i in range(4):
        a, b = rings[i], rings[(i + 1) % 4]
        for k in range(n - 1):
            bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
    me = bpy.data.meshes.new(f"{room}_Cornice"); bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    o = bpy.data.objects.new(f"{room}_Cornice", me); link_obj(o, col)
    for p in me.polygons:
        p.use_smooth = True
    return o


def downlight(room, col, x, y, z, trim, lens, i):
    bm = bmesh.new()
    r = bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=0.085, radius2=0.085, depth=0.014)["verts"]
    bmesh.ops.translate(bm, vec=(x, y, z - 0.007), verts=r)
    l_ = bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=0.06, radius2=0.06, depth=0.004)["verts"]
    bmesh.ops.translate(bm, vec=(x, y, z - 0.0155), verts=l_)
    for f in {f for v in l_ for f in v.link_faces}:
        f.material_index = 1
    me = bpy.data.meshes.new(f"{room}_Downlight_{i}"); bm.to_mesh(me); bm.free()
    me.materials.append(trim); me.materials.append(lens)
    o = bpy.data.objects.new(me.name, me); link_obj(o, col)
    for p in me.polygons:
        p.use_smooth = True


def troffer(room, col, x, y, w, h, z, frame, diff, i):
    bm = bmesh.new()
    rim = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    bmesh.ops.scale(bm, vec=(w, h, 0.02), verts=rim); bmesh.ops.translate(bm, vec=(x, y, z - 0.008), verts=rim)
    d = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    bmesh.ops.scale(bm, vec=(w - 0.06, h - 0.06, 0.006), verts=d); bmesh.ops.translate(bm, vec=(x, y, z - 0.017), verts=d)
    for f in {f for v in d for f in v.link_faces}:
        f.material_index = 1
    # louvre bars across the diffuser
    for k in range(1, 4):
        lv = bmesh.ops.create_cube(bm, size=1.0)["verts"]
        bmesh.ops.scale(bm, vec=(w - 0.06, 0.012, 0.012), verts=lv)
        bmesh.ops.translate(bm, vec=(x, y - (h - 0.06) / 2 + k * (h - 0.06) / 4, z - 0.024), verts=lv)
    me = bpy.data.meshes.new(f"{room}_Troffer_{i}"); bm.to_mesh(me); bm.free()
    me.materials.append(frame); me.materials.append(diff)
    o = bpy.data.objects.new(me.name, me); link_obj(o, col)


if STAGE == "apply":
    trim = principled("CEIL_TrimSatin", (0.86, 0.86, 0.85), 0.3, 0.2)
    lens = principled("CEIL_DownlightLens", (1.0, 0.95, 0.88), 0.2, 0.0, (1.0, 0.86, 0.68), 9.0)
    corn = principled("CEIL_Cornice", (0.84, 0.83, 0.80), 0.45, 0.0, (1, 1, 1), 0.08)
    frame = principled("CEIL_TrofferFrame", (0.88, 0.88, 0.88), 0.35, 0.3)
    diff = principled("CEIL_TrofferDiffuser", (0.95, 0.96, 1.0), 0.3, 0.0, (0.92, 0.96, 1.0), 7.0)
    for room, (cn, x0, x1, y0, y1, z, style) in ROOMS.items():
        ceil = bpy.data.objects[cn]
        col = detail_col(room, ceil)
        if style == "plaster":
            mat = ceil.material_slots[0].material
            plaster(room, mat, x0, x1, y0, y1)
            cornice(room, col, x0, x1, y0, y1, z, corn)
            for i, (x, y) in enumerate(DOWNLIGHTS.get(room, [])):
                downlight(room, col, x, y, z, trim, lens, i)
        else:
            if "ceil_orig_mat" not in ceil:
                ceil["ceil_orig_mat"] = ceil.material_slots[0].material.name
            ceil.material_slots[0].material = tiles_mat(f"CEIL_Tiles_{room}", x0, x1, y0, y1)
            for i, (x, y, w, h) in enumerate(TROFFERS.get(room, [])):
                troffer(room, col, x, y, w, h, z, frame, diff, i)
            if room == "Classroom":
                cornice(room, col, x0, x1, y0, y1, z, frame)     # wall-angle trim
        rep[room] = len(col.objects)
    result = {"ceilings": rep}

if STAGE == "restore":
    for room, (cn, *_r) in ROOMS.items():
        ceil = bpy.data.objects[cn]
        c = bpy.data.collections.get(f"{room}_CeilingDetail")
        if c:
            for o in list(c.objects):
                bpy.data.objects.remove(o, do_unlink=True)
        if "ceil_orig_mat" in ceil:
            ceil.material_slots[0].material = bpy.data.materials[ceil["ceil_orig_mat"]]
        mat = ceil.material_slots[0].material
        strip_ceil_nodes(mat.node_tree)
        if "ceil_orig_emission" in mat:
            b = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            b.inputs["Emission Strength"].default_value = mat["ceil_orig_emission"]
            if "Mix.001" in mat.node_tree.nodes:
                mat.node_tree.links.new(mat.node_tree.nodes["Mix.001"].outputs["Result"], b.inputs["Base Color"])
    result = {"restored": True}
