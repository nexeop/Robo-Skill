"""Animation check: one still from the middle of every shot (EEVEE, 30%).

Output: 08_short/renders/shot_checks/SH##_f###.png
"""
import os

import bpy

scene = bpy.context.scene
r = scene.render
r.engine = "BLENDER_EEVEE"
r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, 30
scene.eevee.taa_render_samples = 16
fmt = r.image_settings
if hasattr(fmt, "media_type"):
    fmt.media_type = "IMAGE"
fmt.file_format = "PNG"
lib = bpy.data.collections.get("LIB_Assets")
if lib:
    lib.hide_render = True
out = r"D:\Nexe\Roblox Video 1\08_short\renders\shot_checks"
os.makedirs(out, exist_ok=True)
for f in os.listdir(out):
    os.remove(os.path.join(out, f))
marks = sorted(scene.timeline_markers, key=lambda m: m.frame)
files = []
for i, m in enumerate(marks):
    end = marks[i + 1].frame - 1 if i + 1 < len(marks) else scene.frame_end
    f = (m.frame + end) // 2
    scene.frame_set(f)
    scene.camera = bpy.data.objects["Dolly_Camera"]          # the one camera: Dolly Camera Rig (33_dolly_camera.py)
    r.filepath = os.path.join(out, f"{m.name}_f{f}.png")
    bpy.ops.render.render(write_still=True)
    files.append(r.filepath)
scene.frame_set(1)
result = {"files": files}
