"""Quick low-res Cycles stills of chosen frames (QA contact sheets). Globals: FRAMES, OUT_DIR, PCT, SAMPLES, PREFIX."""
import os
import bpy
sc = bpy.context.scene; R = sc.render; cy = sc.cycles; im = R.image_settings
FRAMES = globals().get("FRAMES", [1]); OUT = globals().get("OUT_DIR", r"D:\Nexe\Roblox Video 1\08_short\renders\perf_check")
PCT = globals().get("PCT", 30); SAMPLES = globals().get("SAMPLES", 12); PREFIX = globals().get("PREFIX", "f")
os.makedirs(OUT, exist_ok=True)
keep = (R.resolution_percentage, cy.samples, R.filepath, im.media_type, im.file_format)
R.resolution_percentage = PCT; cy.samples = SAMPLES; im.media_type = "IMAGE"; im.file_format = "PNG"
done = []
try:
    for f in FRAMES:
        sc.frame_set(f); R.filepath = os.path.join(OUT, f"{PREFIX}_{f:04d}.png")
        bpy.ops.render.render(write_still=True); done.append(f)
finally:
    R.resolution_percentage, cy.samples, R.filepath = keep[:3]
    im.media_type = keep[3]
    try:
        im.file_format = keep[4]
    except Exception:
        pass
    sc.frame_set(1)
result = {"done": done}
