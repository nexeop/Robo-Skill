"""Check 1: three stills per shot (start, middle, end) at 25% resolution.

Output: 08_short/renders/check_stills/SH##_a_start.png, _b_mid.png, _c_end.png
(contact sheets are assembled from these). SHOT_IDS limits which shots.
"""
import os

import bpy

scene = bpy.context.scene
r = scene.render
r.engine = "BLENDER_EEVEE"
r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, 25
scene.eevee.taa_render_samples = 12
r.use_sequencer = False
fmt = r.image_settings
if hasattr(fmt, "media_type"):
    fmt.media_type = "IMAGE"
fmt.file_format = "PNG"
lib = bpy.data.collections.get("LIB_Assets")
if lib:
    lib.hide_render = True
OUT = r"D:\Nexe\Roblox Video 1\08_short\renders\check_stills"
os.makedirs(OUT, exist_ok=True)
SHOT_IDS = globals().get("SHOT_IDS")
marks = sorted(scene.timeline_markers, key=lambda m: m.frame)
files = []
for i, m in enumerate(marks):
    sid = int(m.name[2:])
    if SHOT_IDS and sid not in SHOT_IDS:
        continue
    end = marks[i + 1].frame - 1 if i + 1 < len(marks) else scene.frame_end
    for tag, f in (("a_start", m.frame), ("b_mid", (m.frame + end) // 2), ("c_end", end)):
        scene.frame_set(f)
        scene.camera = bpy.data.objects["Dolly_Camera"]          # the one camera: Dolly Camera Rig (33_dolly_camera.py)
        r.filepath = os.path.join(OUT, f"{m.name}_{tag}_f{f}.png")
        bpy.ops.render.render(write_still=True)
        files.append(r.filepath)
scene.frame_set(1)
result = {"stills": len(files)}
