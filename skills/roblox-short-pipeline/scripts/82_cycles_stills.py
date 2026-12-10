"""82_cycles_stills.py — Cycles preview stills of chosen frames (NO video). Globals: FRAMES = [(tag, frame)],
TAG (prefix), PCT (40), SAMPLES (None = scene), OUT dir. Writes renders/light_v4/<TAG>_<tag>.png and a progress
log renders/light_v4/_log.json (poll it: calls over the device bridge time out at 140 s but keep running)."""
# BUILD_TAG = v4-82-a
import json, os, time

import bpy

sc = bpy.context.scene; r = sc.render
FRAMES = globals().get("FRAMES", [])
TAG = globals().get("TAG", "base")
PCT = globals().get("PCT", 40)
SAMPLES = globals().get("SAMPLES", None)
OUT = globals().get("OUT", r"D:\Nexe\Roblox Video 4\08_short\renders\light_v4")
os.makedirs(OUT, exist_ok=True)
LOG = os.path.join(OUT, "_log.json")
keep = (r.engine, r.resolution_percentage, r.filepath, sc.frame_current, r.image_settings.media_type,
        r.image_settings.file_format, sc.cycles.samples)
r.engine = "CYCLES"; r.resolution_percentage = PCT
r.image_settings.media_type = "IMAGE"; r.image_settings.file_format = "PNG"
if SAMPLES:
    sc.cycles.samples = SAMPLES
done = []
t0 = time.time()
try:
    for tag, f in FRAMES:
        sc.frame_set(f)
        r.filepath = os.path.join(OUT, f"{TAG}_{tag}.png")
        t = time.time()
        bpy.ops.render.render(write_still=True)
        done.append([tag, f, round(time.time() - t, 1), r.filepath])
        json.dump({"state": "running", "tag": TAG, "done": done, "n": len(FRAMES), "t": round(time.time() - t0, 1)}, open(LOG, "w"))
    json.dump({"state": "done", "tag": TAG, "done": done, "n": len(FRAMES), "t": round(time.time() - t0, 1)}, open(LOG, "w"))
finally:
    (r.engine, r.resolution_percentage, r.filepath, fc, r.image_settings.media_type, r.image_settings.file_format,
     sc.cycles.samples) = keep
    sc.frame_set(fc)
result = {"done": done}
