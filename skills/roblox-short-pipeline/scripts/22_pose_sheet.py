"""Animation check: render every library pose on the cast, from the front, in the empty mall.

Output: 08_short/renders/pose_sheet_1.png and pose_sheet_2.png. Changes nothing that the
animation keeps (the animation script re-keys every rig).
"""
import math
import os

import bpy

exec(open(r"D:\Nexe\Roblox Video 1\08_short\scripts\21_pose_lib.py", encoding="utf-8").read())
scene = bpy.context.scene
OUT = r"D:\Nexe\Roblox Video 1\08_short\renders"
RIGS = ["Narrator", "LittleBrother", "Mom", "Max", "Teacher", "Coach", "MallMan", "Grandma"]
SHEETS = [["proud", "pointing_r", "shocked", "crying", "waving", "panicking", "laughing", "hands_up"],
          ["sitting", "holding_r", "holding_up_r", "grabbing_r", "pointing_l", "neutral", "proud", "neutral"]]


def apply(rig, pose):
    for pb in rig.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = (0, 0, 0)
        pb.location = (0, 0, 0)
    for b, v in POSES[pose].items():
        rig.pose.bones[b].rotation_euler = tuple(math.radians(a) for a in v)


for c in bpy.data.collections:
    if c.name.startswith("SET_"):
        c.hide_render = c.name != "SET_Mall"
cam = bpy.data.objects.get("CAM_PoseSheet")
if cam is None:
    cam = bpy.data.objects.new("CAM_PoseSheet", bpy.data.cameras.new("CAM_PoseSheet"))
    scene.collection.objects.link(cam)
cam.data.type = "ORTHO"; cam.data.ortho_scale = 14.5
cam.location = (400.0, 3.0, 0.95)
cam.rotation_euler = (math.radians(90), 0, math.radians(180))
scene.camera = cam
r = scene.render
r.resolution_x, r.resolution_y, r.resolution_percentage = 1600, 520, 100
saved = {}
for k, sheet in enumerate(SHEETS, start=1):
    for i, (name, pose) in enumerate(zip(RIGS, sheet)):
        rig = bpy.data.objects[f"RIG_{name}"]
        saved.setdefault(name, (tuple(rig.location), tuple(rig.rotation_euler)))
        rig.animation_data_clear()
        rig.location = (400 + 6.3 - i * 1.8, -4.3, 0.6 if pose == "sitting" else 0.0)
        rig.rotation_euler = (0, 0, math.radians(40))  # three-quarter view shows forward/back as well
        apply(rig, pose)
    bpy.context.view_layer.update()
    r.filepath = os.path.join(OUT, f"pose_sheet_{k}.png")
    bpy.ops.render.render(write_still=True)
for c in bpy.data.collections:
    if c.name.startswith("SET_"):
        c.hide_render = False
result = {"sheets": [os.path.join(OUT, f"pose_sheet_{k}.png") for k in (1, 2)]}
