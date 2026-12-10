"""Video 3 camera pass, logged to renders/_pipeline_log.json:
27 camera search (all shots; fixed ones keep their blocking camera) -> 24 again (faces turned to the found cameras)
-> 33 dolly (one Dolly Camera for the whole Short) -> 33b (two keys per shot) -> a mid-shot check sheet (52b)."""
# BUILD_TAG = v4-97-a
import json
import os
import time
import traceback

import bpy

S = r"D:\Nexe\Roblox Video 5\08_short\scripts"
R = r"D:\Nexe\Roblox Video 5\08_short\renders"
LOG = os.path.join(R, "_pipeline_log.json")
state = {"steps": []}


def log(step, info=None):
    state["steps"].append({"step": step, "t": time.strftime("%H:%M:%S"), "info": info})
    json.dump(state, open(LOG, "w"), indent=1, default=str)


def run(name, **glob):
    g = {"__name__": "__main__", **glob}
    t = time.time()
    try:
        exec(open(os.path.join(S, name), encoding="utf-8").read(), g)
    except Exception:
        log(name + " FAILED", traceback.format_exc()[-1800:])
        raise
    log(name, {"sec": round(time.time() - t, 1)})
    return g.get("result")


log("start")
r27 = run("27_camera_search.py", **({"SHOT_IDS": globals()["SHOT_IDS"]} if globals().get("SHOT_IDS") else {}))
log("27 result", {k: (v.get("status"), v.get("valid")) if isinstance(v, dict) else v
                  for k, v in (r27 or {}).get("shots", r27 or {}).items()} if isinstance(r27, dict) else str(r27)[:1500])
r24 = run("24_animate.py")
log("24 qa", [(q["shot"], q["who"], q["at"], q["face_angle"], q["blocked_by"], q["in_frame"]) for q in r24["qa_problems"]][:80])
r33 = run("33_dolly_camera.py")
log("33", str(r33)[:1500])
r33b = run("33b_dolly_two_keys.py")
log("33b", str(r33b)[:600])
bpy.ops.wm.save_mainfile()
marks = sorted(bpy.context.scene.timeline_markers, key=lambda m: m.frame)
mids = []
for i, m in enumerate(marks):
    end = marks[i + 1].frame - 1 if i + 1 < len(marks) else bpy.context.scene.frame_end
    mids.append((m.frame + end) // 2)
sc = bpy.context.scene
if hasattr(sc.eevee, "use_raytracing"):
    sc.eevee.use_raytracing = False
run("52b_fast_frames.py", FRAMES=mids, OUT_DIR=os.path.join(R, "block_check"), PREFIX="mid", PCT=30, SAMPLES=4,
    SHEET=os.path.join(R, "block_sheet.png"))
log("ALL DONE")
result = state
