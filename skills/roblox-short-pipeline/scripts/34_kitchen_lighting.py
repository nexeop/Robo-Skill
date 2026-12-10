"""Lighting pass for the kitchen set (SET_Kitchen) - bright, soft, realistic, warm accents.

Adds lights only; never touches the existing objects, camera, materials or render engine.
Everything this script makes lives in the collection "Kitchen_Lighting" (inside SET_Kitchen) and is
rebuilt from scratch on every run, so it can be tuned and re-run safely.

Room (measured): 9 x 9 m, floor z 0, ceiling z 3.0, windows on the west (left) and south walls.
Action area: characters stand at x -1.7..0.6, y -0.35..2.55; counters + upper cabinets on the north
and north-east walls. The rig camera mostly looks north/north-east from the south half of the room.
The two original panels (Kitchen_Area1/2, 183 W, 3x3 m) stay on; the wattages below allow for them.

1. Ceiling grid: 4 area lights (1.5 m), centred on the action area, pointing down, ~4200 K.
2. Front fill (kept low; the key comes from 36_interior_key_lights.py): 6 x 2.4 m panel high on the south side (behind the camera in most shots), aimed at the
   characters and the kitchen run, neutral white.
3. (Side fill removed: the window KEY light in 36_interior_key_lights.py replaces it.)
4. Under-cabinet strips: thin warm (3200 K) strips under every upper cabinet, onto the countertops.
5. Ceiling fixtures: round flush-mount meshes with a glowing diffuser above each grid light.
Area lights are hidden from the camera (and the ceiling ones from reflections) so only the fixtures
are seen; the light itself comes from the area lights.
"""
import math

import bmesh
import bpy
from mathutils import Vector

scene = bpy.context.scene
SET = bpy.data.collections["SET_Kitchen"]
NAME = "Kitchen_Lighting"

# ---------------------------------------------------------------- tunables (W, K, m)
CEIL_W, CEIL_SIZE, CEIL_K, CEIL_Z = 10.0, 1.5, 4200, 2.94
CEIL_XY = [(-2.05, -0.4), (0.95, -0.4), (-2.05, 2.6), (0.95, 2.6)]     # 3 m grid over the action area
FRONT_W, FRONT_SIZE, FRONT_K = 5.0, (6.0, 2.4), 5200
FRONT_POS, FRONT_AIM = (-0.8, -4.05, 2.35), (-0.4, 1.2, 0.9)
SIDE_W, SIDE_SIZE, SIDE_K = 35.0, (3.0, 2.0), 5200
SIDE_POS, SIDE_AIM = (-4.15, 0.5, 1.75), (-0.4, 1.4, 0.9)
UNDER_W, UNDER_K = 16.0, 3200
FIXTURE_R, FIXTURE_EMIT = 0.28, 3.5

# upper cabinets (measured): (x0, x1, y_front, z_bottom); the front faces the room (south, -y)
UPPER_CABINETS = [(-1.27, -0.47, 3.58, 1.88), (-0.47, 0.53, 3.58, 1.88), (1.53, 2.45, 3.23, 1.88),
                  (1.87, 2.53, 2.58, 1.88), (2.53, 3.53, 2.58, 2.38), (3.53, 4.33, 2.58, 1.88)]

# ---------------------------------------------------------------- rebuild the lighting collection
col = bpy.data.collections.get(NAME)
if col is None:
    col = bpy.data.collections.new(NAME)
    SET.children.link(col)
for o in list(col.objects):                       # only things this script made
    data = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if data is not None and data.users == 0:
        (bpy.data.lights if isinstance(data, bpy.types.Light) else bpy.data.meshes).remove(data)


def aim_rot(pos, target):
    """Rotation that points an area light's -Z at the target."""
    return (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()


def area(name, pos, power, kelvin, size, rot=None, target=None, cam=False, glossy=True):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = power
    if isinstance(size, tuple):
        ld.shape, ld.size, ld.size_y = "RECTANGLE", size[0], size[1]
    else:
        ld.shape, ld.size = "SQUARE", size
    ld.use_temperature, ld.temperature = True, kelvin
    ld.color = (1, 1, 1)
    o = bpy.data.objects.new(name, ld)
    col.objects.link(o)
    o.location = pos
    o.rotation_euler = aim_rot(pos, target) if target else (rot or (0, 0, 0))
    o.visible_camera = cam
    o.visible_glossy = glossy
    return o


# 1. ceiling grid
for i, (x, y) in enumerate(CEIL_XY, 1):
    area(f"KL_Ceiling_{i}", (x, y, CEIL_Z), CEIL_W, CEIL_K, CEIL_SIZE, glossy=False)

# 2. front fill, 3. side fill
area("KL_FrontFill", FRONT_POS, FRONT_W, FRONT_K, FRONT_SIZE, target=FRONT_AIM)
# side fill replaced by the window KEY light in 36_interior_key_lights.py (gives direction + shadows)

# 4. under-cabinet strips: 1 cm under the cabinet, 10 cm behind its front edge, shining down
for i, (x0, x1, yf, zb) in enumerate(UPPER_CABINETS, 1):
    area(f"KL_UnderCab_{i}", ((x0 + x1) / 2, yf + 0.10, zb - 0.01), UNDER_W, UNDER_K,
         (max(0.2, x1 - x0 - 0.12), 0.05))

# 5. visible ceiling fixtures: white rim + glowing diffuser, flush under the ceiling above each grid light
rim = bpy.data.materials.get("M_KL_FixtureRim") or bpy.data.materials.new("M_KL_FixtureRim")
rim.use_nodes = True
b = rim.node_tree.nodes["Principled BSDF"]
b.inputs["Base Color"].default_value = (0.9, 0.9, 0.88, 1); b.inputs["Roughness"].default_value = 0.35
glow = bpy.data.materials.get("M_KL_FixtureGlow") or bpy.data.materials.new("M_KL_FixtureGlow")
glow.use_nodes = True
b = glow.node_tree.nodes["Principled BSDF"]
b.inputs["Base Color"].default_value = (1, 0.95, 0.88, 1)
b.inputs["Emission Color"].default_value = (1.0, 0.86, 0.70, 1)          # ~4200 K warm white
b.inputs["Emission Strength"].default_value = FIXTURE_EMIT
for i, (x, y) in enumerate(CEIL_XY, 1):
    me = bpy.data.meshes.new(f"KL_Fixture_{i}")
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=FIXTURE_R, radius2=FIXTURE_R, depth=0.04)
    for f in bm.faces:
        f.material_index = 1 if f.normal.z < -0.9 else 0              # bottom face = diffuser
    bm.to_mesh(me); bm.free()
    me.materials.append(rim); me.materials.append(glow)
    for p in me.polygons:
        p.use_smooth = False
    o = bpy.data.objects.new(f"KL_Fixture_{i}", me)
    col.objects.link(o)
    o.location = (x, y, 3.0 - 0.02)
    o.visible_shadow = False                    # the fixture never shades the room

result = {"lights": [o.name for o in col.objects if o.type == "LIGHT"],
          "fixtures": [o.name for o in col.objects if o.type == "MESH"]}
