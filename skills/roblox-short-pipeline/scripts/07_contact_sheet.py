"""Step 7: render a front contact sheet of the whole cast and save cast.blend.

Orthographic camera on +Y looking back at the characters (they face +Y).
Output: 08_short/renders/contact_sheet_front.png
"""
import math
import os

import bpy

exec(open(os.path.join(r"D:\Nexe\Roblox Video 1\08_short\scripts", "00_config.py"), encoding="utf-8").read())

scene = bpy.context.scene
os.makedirs(RENDERS, exist_ok=True)

sheet = bpy.data.collections.get("CONTACT_SHEET")
if sheet:
    for o in list(sheet.objects):
        bpy.data.objects.remove(o, do_unlink=True)
else:
    sheet = bpy.data.collections.new("CONTACT_SHEET")
    scene.collection.children.link(sheet)

n = len(CAST)
cx = -(n - 1) * SPACING / 2
if "LBL_MAT" in bpy.data.materials:
    bpy.data.materials.remove(bpy.data.materials["LBL_MAT"])

# Name labels under each character, facing the camera
for i, c in enumerate(CAST):
    cu = bpy.data.curves.new(f"LBL_{c['name']}", "FONT")
    cu.body = c["name"]; cu.align_x = "CENTER"; cu.size = 0.22
    lbl = bpy.data.objects.new(f"LBL_{c['name']}", cu)
    lbl.location = (-i * SPACING, 0.0, -0.32)
    lbl.rotation_euler = (math.radians(90), 0, math.radians(180))
    m = bpy.data.materials.get("LBL_MAT")
    if m is None:
        m = bpy.data.materials.new("LBL_MAT")
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.02, 0.02, 0.025, 1)
        m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1.0
    cu.materials.append(m)
    sheet.objects.link(lbl)

cam_data = bpy.data.cameras.new("CAM_contact")
cam_data.type = "ORTHO"
cam_data.ortho_scale = n * SPACING + 0.6
cam = bpy.data.objects.new("CAM_contact", cam_data)
cam.location = (cx, 20.0, 0.75)
cam.rotation_euler = (math.radians(90), 0, math.radians(180))
sheet.objects.link(cam)
scene.camera = cam

key = bpy.data.lights.new("KEY_contact", "SUN"); key.energy = 3.0
key_o = bpy.data.objects.new("KEY_contact", key)
key_o.rotation_euler = (math.radians(55), 0, math.radians(160))
sheet.objects.link(key_o)
fill = bpy.data.lights.new("FILL_contact", "SUN"); fill.energy = 1.2
fill_o = bpy.data.objects.new("FILL_contact", fill)
fill_o.rotation_euler = (math.radians(70), 0, math.radians(215))
sheet.objects.link(fill_o)

world = scene.world or bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.82, 0.84, 0.88, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0

scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 2400
scene.render.resolution_y = int(2400 * 2.6 / (n * SPACING + 0.6))
scene.render.resolution_percentage = 100
scene.render.film_transparent = False
scene.view_settings.view_transform = "Standard"
scene.frame_set(1)

out = os.path.join(RENDERS, "contact_sheet_front.png")
scene.render.filepath = out
bpy.ops.render.render(write_still=True)

bpy.ops.wm.save_as_mainfile(filepath=CAST_BLEND)
result = {"render": out, "blend": CAST_BLEND}
print(f"[07] contact sheet -> {out}")
