"""Quick lighting preview: render FRAMES through the scene camera to renders/lighting/<TAG>_f###.png.

Uses the scene's own engine (Cycles), at 40% size and SAMPLES samples with denoising, and puts every
render setting back afterwards. Globals: FRAMES (list of ints), TAG (str), SAMPLES (int, default 96).
Returns the brightness stats of each image (mean, % of pixels clipped near white, % near black).
"""
import os

import bpy
import numpy as np

scene = bpy.context.scene
r = scene.render
FRAMES = globals().get("FRAMES") or [scene.frame_current]
TAG = globals().get("TAG", "light")
SAMPLES = globals().get("SAMPLES", 96)
OUT = bpy.path.abspath("//renders/lighting")
os.makedirs(OUT, exist_ok=True)

fmt = r.image_settings
saved = (r.resolution_percentage, r.filepath, scene.cycles.samples, scene.cycles.use_denoising,
         getattr(fmt, "media_type", None), fmt.file_format, fmt.color_mode, scene.frame_current)
stats = {}
try:
    r.resolution_percentage = 40
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = True
    if hasattr(fmt, "media_type"):
        fmt.media_type = "IMAGE"
    fmt.file_format, fmt.color_mode = "PNG", "RGB"
    for f in FRAMES:
        scene.frame_set(f)
        path = os.path.join(OUT, f"{TAG}_f{f:03d}.png")
        r.filepath = path
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(path, check_existing=False)
        px = np.array(img.pixels[:]).reshape(-1, 4)[:, :3]
        lum = px @ np.array([0.2126, 0.7152, 0.0722])
        stats[f] = {"mean": round(float(lum.mean()), 3), "clipped_pct": round(float((px.max(1) > 0.985).mean() * 100), 2),
                    "dark_pct": round(float((lum < 0.04).mean() * 100), 2)}
        bpy.data.images.remove(img)
finally:
    (r.resolution_percentage, r.filepath, scene.cycles.samples, scene.cycles.use_denoising) = saved[:4]
    if saved[4] is not None:
        fmt.media_type = saved[4]
    fmt.file_format, fmt.color_mode = saved[5], saved[6]
    scene.frame_set(saved[7])

result = stats
