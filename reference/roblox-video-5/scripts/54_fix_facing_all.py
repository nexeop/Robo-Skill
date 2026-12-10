"""Turn any standing actor whose BODY has its back to the camera (> 95 deg at some frame of the shot) back towards
the camera, up to 45 deg towards whoever they point at / 30 deg towards whoever they look at (PERF targets).
The turn is a held Master-bone Y value for that shot (CONSTANT at the cuts), so root motion, paths and the rest of
the blocking are untouched. Skips actors that travel in the shot and the shots in KEEP_AWAY (intentional
over-the-shoulder / running away). Clears their cached arm solves. Run 47 + 48 for the reported shots after."""
import json
import math
import os

import bpy
from mathutils import Euler, Vector

sc = bpy.context.scene
G = {"STAGE": "lib"}
exec(open(r"D:\Nexe\Roblox Video 5\08_short\scripts\47_performance.py", encoding="utf-8").read(), G)
PERF, build = G["PERF"], G["build"]
KEEP_AWAY = {("SH19", "Narrator"), ("SH19", "Max"), ("SH13", "Max"), ("SH20", "Narrator"), ("SH20", "Teacher"), ("SH20", "Coach"), ("SH06", "Max")}   # Video 3: top-down well shots, pulling the hair rope
wrap = lambda a: math.atan2(math.sin(a), math.cos(a))
rep = {}


def bag(rig):
    ad = rig.animation_data
    for l in ad.action.layers:
        for s in l.strips:
            for cb in s.channelbags:
                if cb.slot == ad.action_slot:
                    return cb


def body_yaw(r):
    lt = r.pose.bones["Lowertorso"]
    f = r.matrix_world.to_3x3() @ lt.matrix.to_3x3() @ r.data.bones["Lowertorso"].matrix_local.to_3x3().inverted() @ Vector((0, 1, 0))
    return math.atan2(f.y, f.x)


def head_of(n):
    o = bpy.data.objects["RIG_" + n]
    return o.matrix_world @ o.pose.bones["Head"].head


todo = []
for sid, v in sorted(build["shots"].items()):
    f0, f1 = v["frames"]
    for who in v.get("characters", []):
        if (sid, who) in KEEP_AWAY:
            continue
        r = bpy.data.objects["RIG_" + who]
        sc.frame_set(f0); p0 = r.matrix_world.translation.copy()
        sc.frame_set(f1); p1 = r.matrix_world.translation.copy()
        if (p1 - p0).to_2d().length > 0.3:
            continue
        worst = 0.0
        for f in range(f0, f1 + 1, 4):
            sc.frame_set(f)
            hp = head_of(who); cd = sc.camera.matrix_world.translation - hp
            worst = max(worst, abs(wrap(math.atan2(cd.y, cd.x) - body_yaw(r))))
        if math.degrees(worst) > 95:
            todo.append((sid, who, f0, f1))

for sid, who, f0, f1 in todo:
    r = bpy.data.objects["RIG_" + who]
    M = r.pose.bones["Master"]
    a = r.animation_data.action
    if a.name + "_PREFACEALL" not in bpy.data.actions:
        c = a.copy(); c.name = a.name + "_PREFACEALL"; c.use_fake_user = True
    spec = PERF.get(sid, {}).get(who, {})
    tgt, lim = None, math.radians(30)
    for bf, pose, st in spec.get("beats", []):
        if not isinstance(pose, str) and pose[0] == "aim" and isinstance(pose[2], str) and pose[2] not in ("cam",) and not pose[2].endswith("_hand"):
            tgt, lim = pose[2], math.radians(45)
    if tgt is None:
        for lf, lt_ in spec.get("look", []):
            if isinstance(lt_, str) and lt_ != "cam":
                tgt = lt_; break
    fm = (f0 + f1) // 2
    sc.frame_set(fm)
    me = head_of(who); cd = sc.camera.matrix_world.translation - me
    cam_yaw = math.atan2(cd.y, cd.x)
    want = cam_yaw
    if tgt and bpy.data.objects.get("RIG_" + tgt):
        td = head_of(tgt) - me
        want = cam_yaw + max(-lim, min(lim, wrap(math.atan2(td.y, td.x) - cam_yaw)))
    y = M.rotation_euler[1]
    for _ in range(6):
        e0 = wrap(want - body_yaw(r))
        if abs(e0) < math.radians(0.5):
            break
        M.rotation_euler = Euler((0, y + 0.1, 0)); bpy.context.view_layer.update()
        e1 = wrap(want - body_yaw(r))
        k = (e0 - e1) / 0.1 if abs(e0 - e1) > 1e-6 else 1.0
        y = y + e0 / k
        M.rotation_euler = Euler((0, y, 0)); bpy.context.view_layer.update()
    cb = bag(r)
    fc = cb.fcurves.find('pose.bones["Master"].rotation_euler', index=1)
    if fc is None:
        fc = cb.fcurves.new('pose.bones["Master"].rotation_euler', index=1, group_name="Master")
        for sid2, v2 in build["shots"].items():                 # hold 0 everywhere else
            for f in v2["frames"]:
                k = fc.keyframe_points.insert(f, 0.0, options={"FAST"}); k.interpolation = "CONSTANT"
    for f in (f0, f1):
        k = fc.keyframe_points.insert(f, y, options={"REPLACE"}); k.interpolation = "CONSTANT"
    for k in fc.keyframe_points:
        k.interpolation = "CONSTANT"
    fc.update()
    rep[f"{sid}/{who}"] = {"master_deg": round(math.degrees(y), 1), "target": tgt}

cp = r"D:\Nexe\Roblox Video 5\08_short\perf_cache.json"
if os.path.exists(cp) and todo:
    cache = json.load(open(cp, encoding="utf-8"))
    kill = {f"{s}|{w}|" for s, w, _, _ in todo}
    cache = {k: v for k, v in cache.items() if not any(k.startswith(p) for p in kill)}
    json.dump(cache, open(cp, "w", encoding="utf-8"), indent=0)
sc.frame_set(1)
result = {"fixed": rep, "shots": sorted({s for s, _, _, _ in todo})}
