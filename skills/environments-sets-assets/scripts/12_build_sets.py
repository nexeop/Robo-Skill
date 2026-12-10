"""Sets step 2: build every location of the Short in sets.blend, 100 m apart along X.

SET_Kitchen (x=0), SET_BusStop (x=100), SET_Classroom (x=200), SET_FootballField (x=300),
SET_Mall (x=400), SET_LivingRoom (x=500).
Furniture = linked copies of LIB_Assets (from 11_import_assets.py), tagged obstacle=True for the
floor maps. Walls, floors, roads and buildings are built here with Poly Haven CC0 textures.
Lighting: one clear midday sky (Poly Haven HDRI) + sun for outdoor sets; every indoor room gets
exactly two area lights (power is tuned later by 14_render_tests.py so nothing is dark or blown out).
"""
import math
import os

import bpy
from mathutils import Vector

exec(open(r"D:\Nexe\Roblox Video 1\08_short\scripts\10_assets_lib.py", encoding="utf-8").read())

scene = bpy.context.scene
SETS = {"Kitchen": 0, "BusStop": 100, "Classroom": 200, "FootballField": 300, "Mall": 400, "LivingRoom": 500}
INDOOR = {"Kitchen", "Classroom", "Mall", "LivingRoom"}

# ------------------------------------------------------------------ reset
for name in SETS:
    col = bpy.data.collections.get(f"SET_{name}")
    if col:
        for o in list(col.all_objects):
            bpy.data.objects.remove(o, do_unlink=True)
        for ch in list(col.children_recursive):
            bpy.data.collections.remove(ch)
        bpy.data.collections.remove(col)
for o in list(bpy.data.objects):
    if o.name.startswith("SUN_"):
        bpy.data.objects.remove(o, do_unlink=True)

# ------------------------------------------------------------------ materials
def tex_mat(name, ph_id, scale, **kw):
    return pbr_material(name, polyhaven_texture(ph_id), scale=scale, **kw)

M = {
    "kitchen_floor": tex_mat("M_KitchenFloor", "floor_tiles_02", 1.5),
    "wall_beige": tex_mat("M_WallBeige", "beige_wall_001", 2.5),
    "class_floor": tex_mat("M_ClassFloor", "laminate_floor", 2.0),
    "parquet": tex_mat("M_Parquet", "herringbone_parquet", 2.0),
    "mall_floor": tex_mat("M_MallFloor", "floor_tiles_02", 3.0, roughness=0.18),
    "asphalt": tex_mat("M_Asphalt", "asphalt_02", 5.0),
    "sidewalk": tex_mat("M_Sidewalk", "concrete_tiles", 2.0),
    "grass": tex_mat("M_Grass", "leafy_grass", 4.0, tint=(0.38, 0.95, 0.26)),
    "grass_dark": tex_mat("M_GrassDark", "leafy_grass", 4.0, tint=(0.3, 0.78, 0.2)),
    "ceiling": flat_material("M_Ceiling", (0.92, 0.92, 0.9), 0.9, emission=0.35),
    "white": flat_material("M_White", (0.9, 0.9, 0.88), 0.5),
    "trim": flat_material("M_Trim", (0.35, 0.25, 0.18), 0.6),
    "window": flat_material("M_WindowSky", (0.62, 0.8, 1.0), 0.3, emission=1.1),
    "road_line": flat_material("M_RoadLine", (0.95, 0.95, 0.9), 0.5),
    "curb": flat_material("M_Curb", (0.62, 0.62, 0.6), 0.8),
    "dark_glass": flat_material("M_DarkGlass", (0.12, 0.18, 0.25), 0.15),
    "rug": flat_material("M_Rug", (0.55, 0.16, 0.14), 0.95),
    "class_wall": flat_material("M_ClassWall", (0.93, 0.88, 0.74), 0.9),
    "skylight": flat_material("M_Skylight", (0.9, 0.95, 1.0), 0.3, emission=0.45),
}
glass = bpy.data.materials.get("M_ShopGlass") or bpy.data.materials.new("M_ShopGlass")
glass.use_nodes = True
gb = glass.node_tree.nodes["Principled BSDF"]
gb.inputs["Base Color"].default_value = (0.85, 0.95, 1.0, 1)
gb.inputs["Roughness"].default_value = 0.03
gb.inputs["Transmission Weight"].default_value = 1.0
gb.inputs["Alpha"].default_value = 0.25
glass.surface_render_method = "BLENDED"
M["glass"] = glass

# ------------------------------------------------------------------ helpers
def sub(parent, name):
    c = bpy.data.collections.new(name)
    parent.children.link(c)
    return c


def box(name, size, loc, mat, col, obstacle=False):
    """Axis-aligned box: size (x, y, z) metres, loc = centre of its bottom face."""
    me = bpy.data.meshes.new(name)
    sx, sy, sz = size[0] / 2, size[1] / 2, size[2]
    v = [(-sx, -sy, 0), (sx, -sy, 0), (sx, sy, 0), (-sx, sy, 0),
         (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me.from_pydata(v, [], f)
    me.update()
    o = bpy.data.objects.new(name, me)
    o.location = loc
    if mat:
        me.materials.append(mat)
    col.objects.link(o)
    if obstacle:
        o["obstacle"] = True
    return o


def plane(name, sx, sy, loc, mat, col):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-sx / 2, -sy / 2, 0), (sx / 2, -sy / 2, 0), (sx / 2, sy / 2, 0), (-sx / 2, sy / 2, 0)],
                   [], [(0, 1, 2, 3)])
    me.update()
    o = bpy.data.objects.new(name, me)
    o.location = loc
    me.materials.append(mat)
    col.objects.link(o)
    return o


_BAKED = {}


def place(label, col, loc, rot_z=0.0, parts=None, exclude=("Drop Shadow", "Icosphere", "Plane_laminat"),
          obstacle=True, **size):
    """Linked copy of a library asset (optionally only some parts), fitted and placed.

    Every mesh is copied flat under one root, keeping its exact pose from the library copy
    (glTF hierarchies can carry offsets that break if their empties are dropped)."""
    src = bpy.data.objects[f"AST_{label}"]
    root = bpy.data.objects.new(f"{col.name.split('_')[0]}_{label}", None)
    col.objects.link(root)
    inv = src.matrix_world.inverted()
    for o in src.children_recursive:
        if o.type != "MESH" or any(o.name.startswith(e) for e in exclude):
            continue
        if parts and not any(o.name.startswith(p) for p in parts):
            continue
        n = o.copy()
        n.constraints.clear()
        if any(m.type == "ARMATURE" for m in o.modifiers):
            # Skinned glTF prop: bake its posed shape once so the copy doesn't follow the library armature
            if o.name not in _BAKED:
                dg = bpy.context.evaluated_depsgraph_get()
                _BAKED[o.name] = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            n.data = _BAKED[o.name]
            for m in list(n.modifiers):
                n.modifiers.remove(m)
        col.objects.link(n)
        n.parent = root
        n.matrix_parent_inverse.identity()
        n.matrix_basis = inv @ o.matrix_world
    fit(root, loc=loc, rot_z=rot_z, **size)
    if obstacle:
        root["obstacle"] = True
    root["asset"] = label
    return root


def camera(name, col, pos, target, lens=22):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_start = 0.05
    cd.clip_end = 400
    c = bpy.data.objects.new(name, cd)
    c.location = pos
    d = Vector(target) - Vector(pos)
    c.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    col.objects.link(c)
    return c


def area_light(name, col, loc, size, power):
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = "RECTANGLE"
    ld.size, ld.size_y = size
    ld.energy = power
    ld.color = (1.0, 0.97, 0.92)
    o = bpy.data.objects.new(name, ld)
    o.location = loc
    col.objects.link(o)
    o["room_light"] = True
    return o


def room(set_name, col, C, w, d, h, floor_mat, wall_mat, windows=()):
    """Closed room centred at C, interior w x d x h. windows: (wall, centre_along, width, z0, z1)."""
    x0, y0 = C[0], C[1]
    t = 0.2
    plane(f"{set_name}_Floor", w, d, (x0, y0, 0.0), floor_mat, col)
    ceil = plane(f"{set_name}_Ceiling", w, d, (x0, y0, h), M["ceiling"], col)
    ceil.rotation_euler = (math.pi, 0, 0)
    walls = {
        "N": ((w + 2 * t, t, h), (x0, y0 + d / 2 + t / 2, 0)),
        "S": ((w + 2 * t, t, h), (x0, y0 - d / 2 - t / 2, 0)),
        "E": ((t, d, h), (x0 + w / 2 + t / 2, y0, 0)),
        "W": ((t, d, h), (x0 - w / 2 - t / 2, y0, 0)),
    }
    for k, (size, loc) in walls.items():
        box(f"{set_name}_Wall{k}", size, loc, wall_mat, col)
    for i, (wall, along, ww, z0, z1) in enumerate(windows):
        if wall in "NS":
            y = y0 + (d / 2 - 0.01 if wall == "N" else -d / 2 + 0.01)
            p = plane(f"{set_name}_Window{i}", ww, z1 - z0, (x0 + along, y, (z0 + z1) / 2), M["window"], col)
            p.rotation_euler = (math.pi / 2, 0, 0 if wall == "S" else math.pi)
            box(f"{set_name}_WindowSill{i}", (ww + 0.2, 0.18, 0.06), (x0 + along, y + (-0.08 if wall == "N" else 0.08), z0 - 0.06), M["white"], col)
        else:
            x = x0 + (w / 2 - 0.01 if wall == "E" else -w / 2 + 0.01)
            p = plane(f"{set_name}_Window{i}", ww, z1 - z0, (x, y0 + along, (z0 + z1) / 2), M["window"], col)
            p.rotation_euler = (math.pi / 2, 0, -math.pi / 2 if wall == "W" else math.pi / 2)
            box(f"{set_name}_WindowSill{i}", (0.18, ww + 0.2, 0.06), (x + (0.08 if wall == "W" else -0.08), y0 + along, z0 - 0.06), M["white"], col)
    return (x0 - w / 2, y0 - d / 2, x0 + w / 2, y0 + d / 2)


def finish(col, bounds, indoor):
    col["bounds"] = list(bounds)
    col["indoor"] = indoor


# ------------------------------------------------------------------ world: clear midday sky
world = bpy.data.worlds.get("MiddaySky") or bpy.data.worlds.new("MiddaySky")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes; wn.clear()
env = wn.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(polyhaven_hdri("kloofendal_48d_partly_cloudy_puresky"), check_existing=True)
bg = wn.new("ShaderNodeBackground"); bg.inputs["Strength"].default_value = 1.0
wo = wn.new("ShaderNodeOutputWorld")
world.node_tree.links.new(env.outputs["Color"], bg.inputs["Color"])
world.node_tree.links.new(bg.outputs["Background"], wo.inputs["Surface"])

sun_d = bpy.data.lights.new("SUN_Midday", "SUN")
sun_d.energy = 4.0
sun_d.angle = math.radians(1.5)
sun_d.color = (1.0, 0.98, 0.94)
sun = bpy.data.objects.new("SUN_Midday", sun_d)
sun.rotation_euler = (math.radians(32), math.radians(8), math.radians(35))  # ~58 deg elevation
scene.collection.objects.link(sun)

built = {}

# ================================================================== KITCHEN  (x = 0)
C = (SETS["Kitchen"], 0)
col = bpy.data.collections.new("SET_Kitchen"); scene.collection.children.link(col)
props = sub(col, "Kitchen_Props"); arch = sub(col, "Kitchen_Arch"); cams = sub(col, "Kitchen_Cams"); lights = sub(col, "Kitchen_Lights")
b = room("Kitchen", arch, C, 9, 9, 3.0, M["kitchen_floor"], M["wall_beige"],
         windows=[("W", 0.5, 2.4, 1.0, 2.2), ("S", -2.0, 1.8, 1.0, 2.2)])
place("kitchen_pack", props, (C[0] + 0.85, C[1] + 1.15, 0))
place("dining_set", props, (C[0] - 2.4, C[1] - 1.8, 0), width=1.4)
place("potted_plant", props, (C[0] - 4.0, C[1] + 4.0, 0), height=0.9)
area_light("Kitchen_Area1", lights, (C[0] + 1.5, C[1] + 1.0, 2.9), (3.0, 3.0), 350)
area_light("Kitchen_Area2", lights, (C[0] - 2.2, C[1] - 2.0, 2.9), (3.0, 3.0), 350)
camera("CAM_Kitchen_1_wide", cams, (C[0] - 4.0, C[1] - 4.1, 1.7), (C[0] + 1.2, C[1] + 2.0, 1.0), 20)
camera("CAM_Kitchen_2_stove", cams, (C[0] - 1.6, C[1] - 0.6, 1.5), (C[0] + 2.5, C[1] + 3.2, 1.1), 22)
camera("CAM_Kitchen_3_reverse", cams, (C[0] + 3.9, C[1] - 3.9, 1.6), (C[0] - 2.2, C[1] + 1.0, 1.0), 20)
finish(col, b, True); built["Kitchen"] = col

# ================================================================== BUS STOP  (x = 100)
C = (SETS["BusStop"], 0)
col = bpy.data.collections.new("SET_BusStop"); scene.collection.children.link(col)
props = sub(col, "BusStop_Props"); arch = sub(col, "BusStop_Street"); cams = sub(col, "BusStop_Cams")
plane("BusStop_Grass", 96, 90, (C[0], C[1], -0.02), M["grass"], arch)
plane("BusStop_Road", 96, 8, (C[0], C[1] - 6, 0.0), M["asphalt"], arch)
for i in range(-11, 12):
    box(f"BusStop_Lane{i}", (2.0, 0.15, 0.01), (C[0] + i * 4.2, C[1] - 6, 0.0), M["road_line"], arch)
box("BusStop_SidewalkN", (96, 5, 0.15), (C[0], C[1] + 0.5, 0), M["sidewalk"], arch)
box("BusStop_SidewalkS", (96, 3, 0.15), (C[0], C[1] - 11.5, 0), M["sidewalk"], arch)
box("BusStop_CurbN", (96, 0.2, 0.16), (C[0], C[1] - 2.0, 0), M["curb"], arch)
box("BusStop_CurbS", (96, 0.2, 0.16), (C[0], C[1] - 10.0, 0), M["curb"], arch)
palette = [(0.93, 0.55, 0.45), (0.55, 0.75, 0.9), (0.95, 0.85, 0.5), (0.6, 0.85, 0.6),
           (0.85, 0.6, 0.85), (0.95, 0.7, 0.4), (0.7, 0.7, 0.8)]
import random
rnd = random.Random(7)
for side, yb, face in (("N", 6.0, -1), ("S", -16.0, 1)):
    x = -46.0
    i = 0
    while x < 46:
        w = rnd.choice([8, 10, 12]); h = rnd.choice([7, 10, 13, 16]); d = 10
        cx = x + w / 2
        cy = C[1] + yb + (d / 2 if face < 0 else -d / 2)
        m = flat_material(f"M_Bldg{i % len(palette)}", palette[i % len(palette)], 0.8)
        box(f"BusStop_Bldg{side}{i}", (w - 0.6, d, h), (C[0] + cx, cy, 0), m, arch)
        fy = C[1] + yb - 0.04 if face < 0 else C[1] + yb + 0.04
        for row in range(int((h - 1.5) // 3)):
            for k in range(int((w - 1.5) // 2.2)):
                wx = C[0] + x + 1.4 + k * 2.2
                box(f"BusStop_Win{side}{i}_{row}_{k}", (1.2, 0.08, 1.5), (wx, fy, 1.4 + row * 3.0), M["dark_glass"], arch)
        x += w
        i += 1
place("bus_stop", props, (C[0], C[1] + 1.2, 0.15), rot_z=90, longest=4.2)
place("school_bus", props, (C[0] - 14, C[1] - 4.3, 0), rot_z=90, longest=10.5)
for k, lx in enumerate((-18, 6, 26)):
    place("lamp_post", props, (C[0] + lx, C[1] + 2.6, 0.15), height=4.6)
place("park_bench", props, (C[0] + 6.5, C[1] + 1.8, 0.15), rot_z=180, width=1.9)
for k, tx in enumerate((-30, -9, 15, 36)):
    place("tree_a", props, (C[0] + tx, C[1] + 3.6, 0.15), height=6.5)
for k, tx in enumerate((-24, 0, 22)):
    place("shrub_a", props, (C[0] + tx, C[1] - 12.4, 0.15), height=1.2)
camera("CAM_BusStop_1_wide", cams, (C[0] - 2.5, C[1] - 12.5, 1.6), (C[0] + 0.5, C[1] + 1.0, 1.6), 20)
camera("CAM_BusStop_2_street", cams, (C[0] + 13.0, C[1] - 0.6, 1.5), (C[0] - 10.0, C[1] - 2.5, 1.3), 24)
camera("CAM_BusStop_3_bus", cams, (C[0] - 4.5, C[1] - 1.2, 1.4), (C[0] - 14.0, C[1] - 4.3, 1.6), 22)
finish(col, (C[0] - 48, C[1] - 13, C[0] + 48, C[1] + 3), False); built["BusStop"] = col

# ================================================================== CLASSROOM  (x = 200)
C = (SETS["Classroom"], 0)
col = bpy.data.collections.new("SET_Classroom"); scene.collection.children.link(col)
props = sub(col, "Classroom_Props"); arch = sub(col, "Classroom_Arch"); cams = sub(col, "Classroom_Cams"); lights = sub(col, "Classroom_Lights")
b = room("Classroom", arch, C, 10, 10, 3.2, M["class_floor"], M["class_wall"],
         windows=[("W", -2.5, 2.2, 1.0, 2.5), ("W", 1.5, 2.2, 1.0, 2.5)])
place("chalkboard", props, (C[0], C[1] + 4.88, 0.85), width=4.2, obstacle=False)
place("teacher_desk", props, (C[0] - 2.6, C[1] + 3.1, 0), rot_z=180, width=1.4)
for xi, x in enumerate((-3.0, -1.0, 1.0, 3.0)):
    for yi, y in enumerate((1.0, -1.1, -3.2)):
        place("school_desk", props, (C[0] + x, C[1] + y, 0), width=0.9)
        place("school_chair", props, (C[0] + x, C[1] + y - 0.62, 0), rot_z=-90, height=0.82)
box("Classroom_Door", (0.08, 1.0, 2.1), (C[0] + 4.96, C[1] + 3.5, 0), M["trim"], arch)
for k, (px, pc) in enumerate(((-3.0, (0.9, 0.35, 0.3)), (3.2, (0.3, 0.6, 0.9)))):
    box(f"Classroom_Poster{k}", (1.0, 0.03, 0.7), (C[0] + px, C[1] + 4.97, 1.6), flat_material(f"M_Poster{k}", pc, 0.8), arch)
area_light("Classroom_Area1", lights, (C[0] - 1.5, C[1] + 1.5, 3.1), (3.5, 3.5), 420)
area_light("Classroom_Area2", lights, (C[0] + 1.5, C[1] - 2.0, 3.1), (3.5, 3.5), 420)
camera("CAM_Classroom_1_back", cams, (C[0] + 4.2, C[1] - 4.6, 2.0), (C[0] - 1.0, C[1] + 3.0, 1.0), 20)
camera("CAM_Classroom_2_teacher", cams, (C[0] + 0.3, C[1] + 4.2, 1.65), (C[0], C[1] - 3.0, 0.7), 20)
camera("CAM_Classroom_3_side", cams, (C[0] - 4.5, C[1] - 0.2, 1.3), (C[0] + 2.0, C[1] + 1.2, 1.0), 22)
finish(col, b, True); built["Classroom"] = col

# ================================================================== FOOTBALL FIELD  (x = 300)
C = (SETS["FootballField"], 0)
col = bpy.data.collections.new("SET_FootballField"); scene.collection.children.link(col)
props = sub(col, "Field_Props"); arch = sub(col, "Field_Ground"); cams = sub(col, "Field_Cams")
plane("Field_Grass", 96, 150, (C[0], C[1], -0.02), M["grass"], arch)
L, Wf, lw = 105.0, 68.0, 0.12  # pitch length (y), width (x), line width
for i in range(0, 10, 2):  # mowing stripes
    plane(f"Field_Stripe{i}", Wf, L / 10, (C[0], C[1] - L / 2 + (i + 0.5) * L / 10, -0.01), M["grass_dark"], arch)
line_m = M["road_line"]
def fline(name, sx, sy, cx, cy):
    box(f"Field_Line_{name}", (sx, sy, 0.01), (C[0] + cx, C[1] + cy, 0.0), line_m, arch)
fline("SideW", lw, L, -Wf / 2, 0); fline("SideE", lw, L, Wf / 2, 0)
fline("EndS", Wf, lw, 0, -L / 2); fline("EndN", Wf, lw, 0, L / 2); fline("Half", Wf, lw, 0, 0)
for sgn, tag in ((-1, "S"), (1, "N")):
    ey = sgn * L / 2
    for nm, bw, bd in (("Pen", 40.3, 16.5), ("Goal", 18.3, 5.5)):
        fline(f"{nm}{tag}_Front", bw, lw, 0, ey - sgn * bd)
        fline(f"{nm}{tag}_L", lw, bd, -bw / 2, ey - sgn * bd / 2)
        fline(f"{nm}{tag}_R", lw, bd, bw / 2, ey - sgn * bd / 2)
    place("soccer_goal", props, (C[0], C[1] + ey + sgn * 1.0, 0), rot_z=90 if sgn > 0 else -90, height=2.44)
for i in range(72):
    a = 2 * math.pi * i / 72
    seg = box(f"Field_Line_Circle{i}", (0.85, lw, 0.01), (C[0] + 9.15 * math.cos(a), C[1] + 9.15 * math.sin(a), 0.0), line_m, arch)
    seg.rotation_euler = (0, 0, a + math.pi / 2)
for k, by in enumerate((-13.0, -6.5, 0.0, 6.5, 13.0)):
    place("bleacher", props, (C[0] + 32.0, C[1] + by, 0), rot_z=90, longest=6.0)
for k, (tx, ty) in enumerate([(-42, -60), (-42, -20), (-42, 20), (-42, 60), (42, -60), (42, -30), (42, 30), (42, 60)]):
    place("tree_a", props, (C[0] + tx, C[1] + ty, 0), height=7.0)
camera("CAM_Field_1_bleachers", cams, (C[0] + 16, C[1] - 12, 1.6), (C[0] + 31, C[1] + 1, 1.6), 22)
camera("CAM_Field_2_goal", cams, (C[0] + 5, C[1] - 37, 1.5), (C[0], C[1] - 48.7, 1.2), 22)
camera("CAM_Field_3_midfield", cams, (C[0] - 14, C[1] + 8, 1.7), (C[0] + 30, C[1] - 10, 2.0), 20)
finish(col, (C[0] - 34, C[1] - 55, C[0] + 34, C[1] + 55), False); built["FootballField"] = col

# ================================================================== MALL  (x = 400)
C = (SETS["Mall"], 0)
col = bpy.data.collections.new("SET_Mall"); scene.collection.children.link(col)
props = sub(col, "Mall_Props"); arch = sub(col, "Mall_Arch"); cams = sub(col, "Mall_Cams"); lights = sub(col, "Mall_Lights")
H = 6.0
room("Mall", arch, C, 28, 22, H, M["mall_floor"], M["white"])
shops = [("PIXEL TOYS", (0.95, 0.35, 0.35)), ("SNACK STOP", (0.98, 0.7, 0.2)), ("SHOE CUBE", (0.3, 0.6, 0.95)),
         ("BOOK NOOK", (0.45, 0.8, 0.45)), ("BRICK TECH", (0.6, 0.45, 0.9)), ("SUNNY WEAR", (0.98, 0.55, 0.75)),
         ("GAME ZONE", (0.25, 0.8, 0.85)), ("SWEET CO", (0.95, 0.5, 0.3))]
k = 0
for side in (1, -1):
    yf = C[1] + 7.0 * side
    for sx in (-10.5, -3.5, 3.5, 10.5):
        name, colr = shops[k]; k += 1
        x = C[0] + sx
        sign_m = flat_material(f"M_Sign{k}", colr, 0.4, emission=1.2)
        box(f"Mall_Pillar{k}a", (0.5, 0.5, H), (x - 3.25, yf, 0), M["white"], arch, obstacle=True)
        box(f"Mall_Header{k}", (6.0, 0.4, H - 3.8), (x, yf, 3.8), M["white"], arch)
        box(f"Mall_Sign{k}", (4.6, 0.12, 0.7), (x, yf - 0.26 * side, 3.0), sign_m, arch)
        cu = bpy.data.curves.new(f"Mall_SignText{k}", "FONT"); cu.body = name; cu.size = 0.45; cu.align_x = "CENTER"; cu.align_y = "CENTER"
        t = bpy.data.objects.new(f"Mall_SignText{k}", cu)
        t.location = (x, yf - 0.33 * side, 3.35)
        t.rotation_euler = (math.pi / 2, 0, 0 if side > 0 else math.pi)
        cu.materials.append(flat_material("M_SignWhite", (1, 1, 1), 0.4, emission=2.0))
        arch.objects.link(t)
        g = plane(f"Mall_Glass{k}", 6.0, 2.9, (x, yf, 1.45), M["glass"], arch)
        g.rotation_euler = (math.pi / 2, 0, 0)
        g["obstacle"] = True
        box(f"Mall_ShopSide{k}", (0.2, 4.0, H), (x - 3.0, yf + 2.0 * side, 0), M["white"], arch)
        for s in range(3):
            box(f"Mall_Shelf{k}_{s}", (1.4, 0.5, 1.8), (x - 1.8 + s * 1.8, yf + 3.3 * side, 0),
                flat_material(f"M_Goods{(k + s) % 5}", [(0.9, 0.3, 0.3), (0.3, 0.7, 0.9), (0.95, 0.8, 0.3), (0.4, 0.8, 0.5), (0.8, 0.5, 0.9)][(k + s) % 5], 0.7), arch)
    box(f"Mall_PillarEnd{side}", (0.5, 0.5, H), (C[0] + 13.75, yf, 0), M["white"], arch, obstacle=True)
plane("Mall_SkylightA", 20, 2.0, (C[0], C[1], H - 0.02), M["skylight"], arch).rotation_euler = (math.pi, 0, 0)
place("plants", props, (C[0] - 6, C[1], 0), parts=("Pot_3_",), width=2.6)
place("plants", props, (C[0] + 6, C[1], 0), parts=("Pot_7_",), width=2.6)
for px, py in ((-12.8, 5.6), (12.8, -5.6), (-0.5, 5.6), (0.5, -5.6)):
    place("plants", props, (C[0] + px, C[1] + py, 0), parts=("Pot_4_",), height=2.0)
place("park_bench", props, (C[0] - 6, C[1] + 2.2, 0), rot_z=180, width=1.9)
place("park_bench", props, (C[0] + 6, C[1] - 2.2, 0), width=1.9)
place("vending", props, (C[0] + 13.3, C[1] + 3.5, 0), rot_z=90, height=1.95)
area_light("Mall_Area1", lights, (C[0] - 7, C[1], H - 0.1), (10, 7), 1600)
area_light("Mall_Area2", lights, (C[0] + 7, C[1], H - 0.1), (10, 7), 1600)
camera("CAM_Mall_1_wide", cams, (C[0] - 13.0, C[1] - 1.0, 1.7), (C[0] + 4.0, C[1] + 1.0, 2.0), 20)
camera("CAM_Mall_2_shops", cams, (C[0] + 1.5, C[1] - 3.5, 1.5), (C[0] + 5.0, C[1] + 7.0, 2.0), 22)
camera("CAM_Mall_3_bench", cams, (C[0] + 9.0, C[1] + 4.0, 1.5), (C[0] - 6.0, C[1] - 3.0, 1.2), 22)
finish(col, (C[0] - 14, C[1] - 7, C[0] + 14, C[1] + 7), True); built["Mall"] = col

# ================================================================== LIVING ROOM  (x = 500)
C = (SETS["LivingRoom"], 0)
col = bpy.data.collections.new("SET_LivingRoom"); scene.collection.children.link(col)
props = sub(col, "Living_Props"); arch = sub(col, "Living_Arch"); cams = sub(col, "Living_Cams"); lights = sub(col, "Living_Lights")
b = room("LivingRoom", arch, C, 8, 8, 2.8, M["parquet"], M["wall_beige"],
         windows=[("N", 0.0, 2.4, 1.1, 2.3), ("W", -1.0, 1.6, 1.0, 2.2)])
rug = plane("LivingRoom_Rug", 3.0, 2.2, (C[0], C[1] + 1.6, 0.006), M["rug"], arch)
place("living_pack", props, (C[0], C[1] + 3.25, 0), parts=("Object_12",), width=2.4)
place("coffee_table", props, (C[0], C[1] + 1.5, 0), width=1.15)
place("armchair", props, (C[0] - 2.6, C[1] + 1.4, 0), rot_z=-60, height=1.05)
place("living_pack", props, (C[0], C[1] - 3.45, 0), parts=("Object_8",), rot_z=180, width=1.6)
place("living_pack", props, (C[0], C[1] - 3.45, 0.47), parts=("Object_4",), rot_z=180, width=0.75)
place("bookcases", props, (C[0] + 3.4, C[1] + 3.6, 0), parts=("Victorian Bookcase Tall",), height=1.9)
place("living_pack", props, (C[0] - 3.4, C[1] + 3.4, 0), parts=("Object_10",), height=1.6)
place("potted_plant", props, (C[0] + 3.4, C[1] - 3.4, 0), height=0.9)
area_light("Living_Area1", lights, (C[0] - 1.0, C[1] + 1.5, 2.7), (2.5, 2.5), 260)
area_light("Living_Area2", lights, (C[0] + 1.0, C[1] - 1.8, 2.7), (2.5, 2.5), 260)
camera("CAM_Living_1_wide", cams, (C[0] + 1.6, C[1] - 3.6, 1.5), (C[0] - 0.6, C[1] + 2.6, 0.9), 20)
camera("CAM_Living_2_sofa", cams, (C[0] - 1.9, C[1] + 0.1, 1.2), (C[0] + 0.4, C[1] + 3.0, 0.8), 24)
camera("CAM_Living_3_tv", cams, (C[0] - 0.9, C[1] + 2.5, 1.3), (C[0] + 0.3, C[1] - 3.5, 0.9), 22)
finish(col, b, True); built["LivingRoom"] = col

bpy.context.view_layer.update()
bpy.ops.wm.save_mainfile()
result = {k: len(v.all_objects) for k, v in built.items()}
print(f"[12] built sets: {result}")
