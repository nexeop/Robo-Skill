"""Step 7: front contact sheet of the whole cast (EEVEE), then save cast.blend.

Orthographic camera on +Y looking back at the line-up (characters face +Y), name labels under
each character, every rig at rest with its default face (rig prop "face_default", else neutral).
Globals you can set before exec: OUT_NAME (default "contact_sheet_front.png"), SAVE (default True).
Output: 08_short/renders/<OUT_NAME>
"""
# BUILD_TAG = v4cast-07-a
import json
import math
import os

import bpy

exec(open(r"D:\Nexe\Roblox Video 5\08_short\scripts\00_config.py", encoding="utf-8").read())
OUT_NAME = globals().get("OUT_NAME", "contact_sheet_front.png")
SAVE = globals().get("SAVE", True)

scene = bpy.context.scene
os.makedirs(RENDERS, exist_ok=True)
emap = json.load(open(os.path.join(TEX, "expr_map.json"), encoding="utf-8"))

# Faces: default expression with its resting mouth
for n in CAST:
    rig = bpy.data.objects[f"RIG_{n}"]
    emo = rig.get("face_default_emotion", "neutral")
    rig["face"] = emap["emotions"][emo][0]
    rig["mouth"] = emap["mouths"][emap["rest_mouth"][emo]]
    rig.update_tag()

sheet = bpy.data.collections.get("CONTACT_SHEET")
if sheet:
    for o in list(sheet.objects):
        bpy.data.objects.remove(o, do_unlink=True)
else:
    sheet = bpy.data.collections.new("CONTACT_SHEET")
    scene.collection.children.link(sheet)

n = len(CAST)
cx = -(n - 1) * SPACING / 2

mat = bpy.data.materials.get("LBL_MAT") or bpy.data.materials.new("LBL_MAT")
mat.use_nodes = True
bsdf = mat.node_tree.nodes.get("Principled BSDF")
bsdf.inputs["Base Color"].default_value = (0.02, 0.02, 0.025, 1)
bsdf.inputs["Roughness"].default_value = 1.0

for i, name in enumerate(CAST):
    cu = bpy.data.curves.get(f"LBL_{name}") or bpy.data.curves.new(f"LBL_{name}", "FONT")
    cu.body = LABELS.get(name, name)
    cu.align_x = "CENTER"
    cu.size = 0.2
    cu.materials.clear()
    cu.materials.append(mat)
    lbl = bpy.data.objects.new(f"LBL_{name}", cu)
    lbl.location = (-i * SPACING, 0.0, -0.3)
    lbl.rotation_euler = (math.radians(90), 0, math.radians(180))
    sheet.objects.link(lbl)

floor_me = bpy.data.meshes.get("SHEET_floor") or bpy.data.meshes.new("SHEET_floor")
if not floor_me.vertices:
    floor_me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
floor = bpy.data.objects.new("SHEET_floor", floor_me)
floor.scale = (n * SPACING, 3.0, 1.0)
floor.location = (cx, 0.0, 0.0)
fm = bpy.data.materials.get("SHEET_floor_mat") or bpy.data.materials.new("SHEET_floor_mat")
fm.use_nodes = True
fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.55, 0.57, 0.6, 1)
fm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
floor_me.materials.clear()
floor_me.materials.append(fm)
sheet.objects.link(floor)

cam_data = bpy.data.cameras.new("CAM_contact")
cam_data.type = "ORTHO"
cam_data.ortho_scale = n * SPACING + 0.4
cam = bpy.data.objects.new("CAM_contact", cam_data)
cam.location = (cx, 20.0, 0.85)
cam.rotation_euler = (math.radians(90), 0, math.radians(180))
sheet.objects.link(cam)
scene.camera = cam

for nm, energy, rot in (("KEY_contact", 3.2, (50, 0, 150)), ("FILL_contact", 1.3, (65, 0, 215)),
                        ("RIM_contact", 1.5, (60, 0, 20))):
    ld = bpy.data.lights.new(nm, "SUN")
    ld.energy = energy
    ld.angle = math.radians(8)
    lo = bpy.data.objects.new(nm, ld)
    lo.rotation_euler = tuple(math.radians(a) for a in rot)
    sheet.objects.link(lo)

world = scene.world or bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.80, 0.83, 0.88, 1)
bg.inputs["Strength"].default_value = 0.9

r = scene.render
r.engine = "BLENDER_EEVEE"
r.resolution_x = 3200
r.resolution_y = int(3200 * 2.7 / (n * SPACING + 0.4))
r.resolution_percentage = 100
r.film_transparent = False
r.image_settings.media_type = "IMAGE"
r.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
try:
    scene.view_settings.look = "AgX - Medium High Contrast"
except TypeError:
    pass
scene.frame_set(1)

out = os.path.join(RENDERS, OUT_NAME)
r.filepath = out
bpy.ops.render.render(write_still=True)

if SAVE:
    bpy.ops.wm.save_mainfile()
result = {"render": out, "blend": bpy.data.filepath, "size": [r.resolution_x, r.resolution_y]}
print(f"[07] contact sheet -> {out}")
