"""Full-quality test frames for approval: 1080x1920, EEVEE with raytracing and high samples.

FRAMES global: list of (frame, label). Writes renders/final_test/<label>_f###.png.
Render settings are restored afterwards, so the preview settings in short.blend stay as they were.
"""
import os
import time

import bpy

scene = bpy.context.scene
r, ee = scene.render, scene.eevee
FRAMES = globals().get("FRAMES") or [(170, "SH05_kitchen"), (265, "SH08_busstop"),
                                     (407, "SH12_classroom"), (757, "SH23_livingroom")]
OUT = bpy.path.abspath("//renders/final_test")
os.makedirs(OUT, exist_ok=True)


def grab(obj, names):
    return {n: getattr(obj, n) for n in names if hasattr(obj, n)}


R_KEYS = ["engine", "resolution_x", "resolution_y", "resolution_percentage", "filepath", "use_motion_blur",
          "film_transparent"]
E_KEYS = ["taa_render_samples", "use_raytracing", "use_shadows", "shadow_ray_count", "shadow_step_count",
          "use_gtao", "fast_gi_method", "use_fast_gi", "volumetric_samples"]
saved_r, saved_e = grab(r, R_KEYS), grab(ee, E_KEYS)
fmt = r.image_settings
saved_fmt = (getattr(fmt, "media_type", None), fmt.file_format, fmt.color_mode)
saved_frame = scene.frame_current

r.engine = "BLENDER_EEVEE"
r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, 100
r.use_motion_blur = False
r.film_transparent = False
if hasattr(fmt, "media_type"):          # Blender 5: pick "image" before the image format
    fmt.media_type = "IMAGE"
fmt.file_format = "PNG"
fmt.color_mode = "RGB"
for k, v in (("taa_render_samples", 128), ("use_raytracing", True), ("use_shadows", True),
             ("shadow_ray_count", 3), ("shadow_step_count", 12), ("volumetric_samples", 64)):
    if hasattr(ee, k):
        setattr(ee, k, v)
if hasattr(ee, "ray_tracing_options"):
    rto = ee.ray_tracing_options
    for k, v in (("resolution_scale", "1"), ("use_denoise", True)):
        if hasattr(rto, k):
            try:
                setattr(rto, k, v)
            except (TypeError, ValueError):
                pass

done = []
try:
    for f, label in FRAMES:
        t = time.time()
        scene.frame_set(f)
        r.filepath = os.path.join(OUT, f"{label}_f{f:03d}.png")
        bpy.ops.render.render(write_still=True)
        done.append((label, f, round(time.time() - t, 1)))
finally:
    for k, v in saved_r.items():
        setattr(r, k, v)
    for k, v in saved_e.items():
        setattr(ee, k, v)
    if saved_fmt[0] is not None:
        fmt.media_type = saved_fmt[0]
    fmt.file_format, fmt.color_mode = saved_fmt[1], saved_fmt[2]
    scene.frame_set(saved_frame)

result = {"rendered": done, "out": OUT}
