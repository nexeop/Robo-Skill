"""LittleBrother's body turn is driven by keys on his Master bone (Y = turn about world up). Old keys there
left him with his back to the camera in many shots (and spinning across SH02/SH03 because Bezier keys spanned
a cut). This re-keys Master Y once per shot (held, CONSTANT at the cut) so the body faces the camera, turned
up to 45 deg toward whoever he points at (25 deg toward whoever he only looks at). Shots where he travels are
left as they are. Original keys are in the action backup <action>_PREFACING (fake user).
Run 47_performance + 48_perf_refine for his shots afterwards (his cached arm solves are cleared here)."""
import json, math, os
import bpy
from mathutils import Vector, Euler
sc = bpy.context.scene
G = {"STAGE": "lib"}
exec(open(r"D:\Nexe\Roblox Video 1\08_short\scripts\47_performance.py", encoding="utf-8").read(), G)
PERF, build = G["PERF"], G["build"]
r = bpy.data.objects["RIG_LittleBrother"]; M = r.pose.bones["Master"]
act = r.animation_data.action
if act.name + "_PREFACING" not in bpy.data.actions:
    c = act.copy(); c.name = act.name + "_PREFACING"; c.use_fake_user = True
fc = G["channelbag"](r).fcurves.find('pose.bones["Master"].rotation_euler', index=1)
wrap = lambda a: math.atan2(math.sin(a), math.cos(a))


def body_yaw():
    lt = r.pose.bones["Lowertorso"]
    f = r.matrix_world.to_3x3() @ lt.matrix.to_3x3() @ r.data.bones["Lowertorso"].matrix_local.to_3x3().inverted() @ Vector((0, 1, 0))
    return math.atan2(f.y, f.x)


def head_of(n):
    o = bpy.data.objects["RIG_" + n]
    return o.matrix_world @ o.pose.bones["Head"].head


plan = {}
for sid, v in sorted(build["shots"].items()):
    f0, f1 = v["frames"]
    sc.frame_set(f0); p0 = r.matrix_world.translation.copy()
    sc.frame_set(f1); p1 = r.matrix_world.translation.copy()
    sc.frame_set((f0 + f1) // 2)
    if r.matrix_world.translation.x > 1500 or "LittleBrother" not in v.get("characters", []):
        continue
    keep = (p1 - p0).to_2d().length > 0.3
    plan[sid] = {"f0": f0, "f1": f1, "keep": keep, "val": M.rotation_euler[1]}
    if keep:
        continue
    spec = PERF.get(sid, {}).get("LittleBrother", {})
    tgt, lim = None, math.radians(25)
    for bf, pose, st in spec.get("beats", []):
        if not isinstance(pose, str) and pose[0] == "aim" and pose[2] != "cam":
            tgt, lim = pose[2], math.radians(45)
    if tgt is None:
        for lf, lt in spec.get("look", []):
            if isinstance(lt, str) and lt != "cam":
                tgt = lt
    me = head_of("LittleBrother")
    cd = sc.camera.matrix_world.translation - me
    cam_yaw = math.atan2(cd.y, cd.x)
    want = cam_yaw
    if tgt:
        td = head_of(tgt) - me
        want = cam_yaw + max(-lim, min(lim, wrap(math.atan2(td.y, td.x) - cam_yaw)))
    # solve Master Y numerically (sign-agnostic secant on the wrapped error)
    y = M.rotation_euler[1]
    for _ in range(6):
        e0 = wrap(want - body_yaw())
        if abs(e0) < math.radians(0.5):
            break
        M.rotation_euler = Euler((0, y + 0.1, 0)); bpy.context.view_layer.update()
        e1 = wrap(want - body_yaw())
        k = (e0 - e1) / 0.1 if abs(e0 - e1) > 1e-6 else 1.0
        y = y + e0 / k
        M.rotation_euler = Euler((0, y, 0)); bpy.context.view_layer.update()
    plan[sid].update(val=y, target=tgt)

# rewrite the Master Y curve: two held keys per shot, CONSTANT at each cut
old = {int(round(k.co[0])): k.co[1] for k in fc.keyframe_points}
for k in list(fc.keyframe_points)[::-1]:
    fc.keyframe_points.remove(k, fast=True)
for sid, p in plan.items():
    for f in (p["f0"], p["f1"]):
        k = fc.keyframe_points.insert(f, p["val"], options={"FAST"})
        k.interpolation = "CONSTANT" if f == p["f1"] else "BEZIER"
# keep the old value wherever no planned shot covers (brother off-stage)
covered = [(p["f0"], p["f1"]) for p in plan.values()]
for f, val in old.items():
    if not any(a <= f <= b for a, b in covered):
        k = fc.keyframe_points.insert(f, val, options={"FAST"}); k.interpolation = "CONSTANT"
for k in fc.keyframe_points:
    if k.interpolation != "CONSTANT":
        k.interpolation = "CONSTANT"     # a held turn per shot: never spin across a cut
fc.update()
# his cached arm solves were made with the old body turn
cache_p = os.path.join(r"D:\Nexe\Roblox Video 1\08_short", "perf_cache.json")
if os.path.exists(cache_p):
    cache = json.load(open(cache_p, encoding="utf-8"))
    cache = {k: v for k, v in cache.items() if "|LittleBrother|" not in k}
    json.dump(cache, open(cache_p, "w", encoding="utf-8"), indent=0)
sc.frame_set(1)
result = {s: {"deg": round(math.degrees(p["val"]), 1), "keep": p["keep"], "target": p.get("target")} for s, p in plan.items()}
