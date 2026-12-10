"""Quick check stills with the scene's own (EEVEE test) render settings - only the output format is switched to PNG
and restored. Globals: FRAMES, OUT_DIR, PREFIX."""
import os
import bpy
sc = bpy.context.scene; R = sc.render; im = R.image_settings
FRAMES = globals().get("FRAMES", [1]); OUT = globals().get("OUT_DIR", r"D:\Nexe\Roblox Video 1\08_short\renders\eevee_check")
PREFIX = globals().get("PREFIX", "f")
os.makedirs(OUT, exist_ok=True)
keep = (R.filepath, im.media_type, im.file_format, sc.frame_current)
im.media_type = "IMAGE"; im.file_format = "PNG"
done = []
try:
    for f in FRAMES:
        sc.frame_set(f); R.filepath = os.path.join(OUT, f"{PREFIX}_{f:04d}.png")
        bpy.ops.render.render(write_still=True); done.append(f)
finally:
    R.filepath = keep[0]; im.media_type = keep[1]
    try:
        im.file_format = keep[2]
    except Exception:
        pass
    sc.frame_set(keep[3])
result = {"done": done}
