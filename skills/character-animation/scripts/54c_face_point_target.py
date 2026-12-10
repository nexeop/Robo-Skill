# BUILD_TAG = v1-54c-a
"""Video 1: a character who points at someone must TURN TOWARD that person (camera untouched).
54b turned bodies toward the moving camera; where the pointed-at person stands behind the actor (as seen from the
camera) that left the actor pointing backwards over the shoulder with the body facing the opposite way.
Rule here: while pointing, body yaw stays within LIM of the target direction, choosing inside that cone the yaw
closest to the camera (so we keep as much of the front as possible). Whole-shot holds where the actor points/looks
at the target for the whole shot; otherwise a quick turn in, hold, and turn back.
Backs up actions as <action>_PRE54C. Then run 47 + 48 for SHOTS (perf_cache cleared)."""
import json
import math
import os

import bpy
from mathutils import Euler, Vector

sc = bpy.context.scene
SHORT = r"D:\Nexe\Roblox Video 1\08_short"
wrap = lambda a: math.atan2(math.sin(a), math.cos(a))
# (shot, actor, target, span start, span end, whole_shot, cone deg)
JOBS = [("SH03", "LittleBrother", "Mom", 78, 113, True, 30),
        ("SH06", "Narrator", "Max", 189, 220, True, 30),
        ("SH12", "LittleBrother", "Teacher", 399, 415, True, 30),
        ("SH16", "LittleBrother", "Coach", 505, 522, True, 30),
        ("SH19", "LittleBrother", "MallMan", 611, 629, True, 30),
        ("SH22", "LittleBrother", "Grandma", 711, 737, True, 30),
        ("SH26", "Narrator", "LittleBrother", 860, 867, False, 40)]
SHOTS = sorted({j[0] for j in JOBS})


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


rep = {}
for sid, who, tgt, a, b, whole, cone in JOBS:
    r = bpy.data.objects["RIG_" + who]
    M = r.pose.bones["Master"]
    act = r.animation_data.action
    if act.name + "_PRE54C" not in bpy.data.actions:
        c = act.copy(); c.name = act.name + "_PRE54C"; c.use_fake_user = True
    cams, tys = [], []
    for f in range(a, b + 1, 2):
        sc.frame_set(f)
        h = head_of(who)
        cd = sc.camera.matrix_world.translation - h; cams.append(math.atan2(cd.y, cd.x))
        td = head_of(tgt) - h; tys.append(math.atan2(td.y, td.x))
    ty = math.atan2(sum(math.sin(t) for t in tys), sum(math.cos(t) for t in tys))
    best = min((sum(abs(wrap(c - (ty + math.radians(d)))) for c in cams), ty + math.radians(d))
               for d in range(-cone, cone + 1, 2))
    want = best[1]

    fc = bag(r).fcurves.find('pose.bones["Master"].rotation_euler', index=1)
    if fc is None:
        fc = bag(r).fcurves.new('pose.bones["Master"].rotation_euler', index=1, group_name="Master")
    f0, f1 = (a, b) if whole else (a - 3, b + 4)
    sc.frame_set(f0)
    y_cur = M.rotation_euler[1]
    before_body = body_yaw(r)

    def solve(w):
        y = y_cur
        for _ in range(10):
            M.rotation_euler = Euler((0, y, 0)); bpy.context.view_layer.update()
            e0 = wrap(w - body_yaw(r))
            if abs(e0) < math.radians(0.3):
                break
            M.rotation_euler = Euler((0, y + 0.1, 0)); bpy.context.view_layer.update()
            e1 = wrap(w - body_yaw(r))
            k = (e0 - e1) / 0.1 if abs(e0 - e1) > 1e-6 else 1.0
            y = y + e0 / k
        return y

    ym = solve(want)
    y_out = fc.evaluate(b + 4) if not whole else None
    after = fc.evaluate(b + 1)
    has_after = any(abs(k.co[0] - (b + 1)) < 0.5 for k in fc.keyframe_points)
    for k in [k for k in fc.keyframe_points if f0 <= k.co[0] <= f1][::-1]:
        fc.keyframe_points.remove(k)
    if whole:
        keys = [(a, ym, "CONSTANT"), (b, ym, "CONSTANT")]
        if not has_after and b + 1 <= sc.frame_end:
            keys.append((b + 1, after, "CONSTANT"))
    else:
        keys = [(a - 3, y_cur, "BEZIER"), (a + 1, ym, "BEZIER"), (b - 1, ym, "BEZIER"), (b + 4, y_out, "BEZIER")]
    for f, y, it in keys:
        k = fc.keyframe_points.insert(f, y, options={"FAST"}); k.interpolation = it
    fc.update()
    sc.frame_set((a + b) // 2)
    h = head_of(who); td = head_of(tgt) - h; cd = sc.camera.matrix_world.translation - h
    by = body_yaw(r)
    rep[f"{sid}/{who}->{tgt}"] = {"turned_deg": round(math.degrees(wrap(by - before_body))),
                                  "body_vs_target": round(math.degrees(wrap(by - math.atan2(td.y, td.x)))),
                                  "body_vs_cam": round(math.degrees(wrap(by - math.atan2(cd.y, cd.x))))}

cp = os.path.join(SHORT, "perf_cache.json")
if os.path.exists(cp):
    os.remove(cp)
sc.frame_set(1)
result = {"fixed": rep, "shots": SHOTS}
