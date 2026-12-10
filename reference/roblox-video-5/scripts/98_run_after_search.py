"""Video 3: every animation step after the camera search, logged to renders/_pipeline_log.json:
[27 for SHOT_IDS] -> 24 -> 33 dolly -> 33b two keys -> 47 performance -> 48 refine -> 54 facing (-> 47/48 again)
-> 55 faces + lip-sync -> 57 story FX (if present) -> 24b viewport visibility -> 52b mid-shot check sheet
-> 25 preview (unless SKIP_PREVIEW). Globals: SHOT_IDS (cams to re-search), SKIP_PREVIEW, PREVIEW_END."""
# BUILD_TAG = v4-98-b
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
IDS = globals().get("SHOT_IDS")
if IDS:
    run("24_animate.py")
    run("27_camera_search.py", SHOT_IDS=IDS)
r24 = run("24_animate.py")
log("24 qa", [(q["shot"], q["who"], q["at"], q["face_angle"], q["blocked_by"], q["in_frame"]) for q in r24["qa_problems"]][:60])
if not globals().get("SKIP_CAM"):
    if os.path.exists(os.path.join(S, "60_vo_camera.py")):      # the voiceover-driven camera replaces 33 / 33b
        log("60", str(run("60_vo_camera.py"))[:1500])
    else:
        log("33", str(run("33_dolly_camera.py", **({"SHOT_IDS": IDS} if IDS else {})))[:1500])
        log("33b", str(run("33b_dolly_two_keys.py"))[:400])
cache = r"D:\Nexe\Roblox Video 5\08_short\perf_cache.json"
if os.path.exists(cache):
    os.remove(cache)
run("47_performance.py")
run("48_perf_refine.py")
r54 = run("54_fix_facing_all.py")
log("54 fixed", r54)
if r54 and r54.get("shots"):
    run("47_performance.py", SHOTS_ONLY=r54["shots"])
    run("48_perf_refine.py", SHOTS_ONLY=r54["shots"])
run("55_faces_lipsync.py", STAGE="key")
if os.path.exists(os.path.join(S, "57_story_fx.py")):
    log("57 fx", run("57_story_fx.py"))
log("24b", str(run("24b_viewport_visibility.py"))[:400])
bpy.ops.wm.save_mainfile()
sc = bpy.context.scene
if hasattr(sc.eevee, "use_raytracing"):
    sc.eevee.use_raytracing = False
marks = sorted(sc.timeline_markers, key=lambda m: m.frame)
mids = []
for i, m in enumerate(marks):
    end = marks[i + 1].frame - 1 if i + 1 < len(marks) else sc.frame_end
    mids.append((m.frame + end) // 2)
run("52b_fast_frames.py", FRAMES=mids, OUT_DIR=os.path.join(R, "full_check"), PREFIX="mid", PCT=30, SAMPLES=4,
    SHEET=os.path.join(R, "full_sheet.png"))
if not globals().get("SKIP_PREVIEW"):
    f_end = sc.frame_end
    run("25_preview.py", PREVIEW_END=globals().get("PREVIEW_END", sc.frame_end))
    sc.frame_end = f_end                      # a short preview must not cut the timeline
    bpy.ops.wm.save_mainfile()
log("ALL DONE")
result = state
