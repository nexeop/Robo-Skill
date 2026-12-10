# BUILD_TAG = v1-54b-c
"""Video 1 facing fix (no camera changes): any standing actor whose BODY is turned more than 75 deg away from the
(user-animated, moving) camera at some frame of a shot gets a new held Master-Y yaw:
  - one held yaw that keeps the body within the limit for the whole shot (camera direction sampled every 2 frames,
    min-max solve), turned up to 50 deg toward whoever the actor points at / looks at;
  - if the camera swings too far for one yaw, the actor turns once during the shot (6-frame eased turn at the frame
    where the camera passes half its swing).
Skips travelling actors and intentional backs (runners, the man running out). CONSTANT at the cuts.
Backs up actions as <action>_PRE54B. Then run 47 + 48 (head looks / arm solves) for the reported shots."""
import json
import math
import os

import bpy
from mathutils import Euler, Vector

sc = bpy.context.scene
SHORT = r"D:\Nexe\Roblox Video 1\08_short"
G = {"STAGE": "lib"}
exec(open(os.path.join(SHORT, "scripts", "47_performance.py"), encoding="utf-8").read(), G)
PERF, build = G["PERF"], G["build"]
KEEP_AWAY = {("SH03", "LittleBrother"),          # over-the-shoulder on the brother pointing at Mom (camera orbits behind him)
             ("SH17", "LittleBrother"), ("SH17", "Max"), ("SH17", "Narrator"), ("SH20", "MallMan"), ("SH10", "Max"),
             # pointing at someone behind them: 54c turns these toward the target instead
             ("SH06", "Narrator"), ("SH12", "LittleBrother"), ("SH16", "LittleBrother"), ("SH19", "LittleBrother"),
             ("SH22", "LittleBrother"), ("SH26", "Narrator")}
LIMIT = math.radians(75)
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


def target_of(sid, who):
    spec = PERF.get(sid, {}).get(who, {})
    for bf, pose, st in spec.get("beats", []):
        if not isinstance(pose, str) and pose[0] == "aim" and isinstance(pose[2], str) and pose[2] != "cam" \
                and not pose[2].endswith("_hand") and bpy.data.objects.get("RIG_" + pose[2]):
            return pose[2], math.radians(50)
    for lf, lt_ in spec.get("look", []):
        if isinstance(lt_, str) and lt_ != "cam" and bpy.data.objects.get("RIG_" + lt_):
            return lt_, math.radians(40)
    return None, 0


def circ_mean(angles):
    return math.atan2(sum(math.sin(a) for a in angles), sum(math.cos(a) for a in angles))


def best_yaw(cams, tgt_yaw, lim):
    """yaw minimising the max deviation to the camera directions, pulled toward the target within lim."""
    base = circ_mean(cams)
    best = None
    for d in range(-90, 91, 2):
        y = base + math.radians(d)
        dev = max(abs(wrap(c - y)) for c in cams)
        if tgt_yaw is not None:
            pull = abs(wrap(tgt_yaw - y))
            dev = max(dev, pull - lim + LIMIT * 0.6) if pull > lim else dev
        if best is None or dev < best[0]:
            best = (dev, y)
    return best[1], best[0]


todo = []
for sid, v in sorted(build["shots"].items(), key=lambda kv: kv[1]["frames"][0]):
    f0, f1 = v["frames"]
    for who in v.get("characters", []):
        if (sid, who) in KEEP_AWAY:
            continue
        r = bpy.data.objects["RIG_" + who]
        sc.frame_set(f0); p0 = r.matrix_world @ r.pose.bones["Master"].head
        sc.frame_set(f1); p1 = r.matrix_world @ r.pose.bones["Master"].head
        if (p1 - p0).to_2d().length > 0.3:
            continue
        samples = []
        for f in range(f0, f1 + 1, 2):
            sc.frame_set(f)
            cd = sc.camera.matrix_world.translation - head_of(who)
            samples.append((f, math.atan2(cd.y, cd.x), body_yaw(r)))
        worst = max(abs(wrap(c - b)) for _, c, b in samples)
        if worst > LIMIT:
            todo.append((sid, who, f0, f1, samples, worst))

for sid, who, f0, f1, samples, worst in todo:
    r = bpy.data.objects["RIG_" + who]
    M = r.pose.bones["Master"]
    a = r.animation_data.action
    if a.name + "_PRE54B" not in bpy.data.actions:
        c = a.copy(); c.name = a.name + "_PRE54B"; c.use_fake_user = True
    tgt, lim = target_of(sid, who)
    sc.frame_set((f0 + f1) // 2)
    tyaw = None
    if tgt:
        td = head_of(tgt) - head_of(who); tyaw = math.atan2(td.y, td.x)
    cams = [c for _, c, _ in samples]
    y1, dev1 = best_yaw(cams, tyaw, lim)
    plan = [(f0, y1)]
    if dev1 > LIMIT:                         # camera swings too far: turn once during the shot
        half = len(samples) // 2
        ya, _ = best_yaw(cams[:half], tyaw, lim)
        yb, _ = best_yaw(cams[half:], tyaw, lim)
        ft = samples[half][0]
        turn = wrap(yb - ya)
        if abs(turn) > math.radians(90):     # never spin a character round mid-shot: at most a 90 deg turn
            yb = ya + math.copysign(math.radians(90), turn)
        plan = [(f0, ya), (max(f0 + 1, ft - 3), ya), (min(f1, ft + 3), yb)]
    # convert desired body yaw -> Master Y (solve numerically, Master Y axis = world up)
    sc.frame_set(f0)
    y_cur = M.rotation_euler[1]
    by0 = body_yaw(r)

    def solve(want):
        y = y_cur
        for _ in range(8):
            M.rotation_euler = Euler((0, y, 0)); bpy.context.view_layer.update()
            e0 = wrap(want - body_yaw(r))
            if abs(e0) < math.radians(0.5):
                break
            M.rotation_euler = Euler((0, y + 0.1, 0)); bpy.context.view_layer.update()
            e1 = wrap(want - body_yaw(r))
            k = (e0 - e1) / 0.1 if abs(e0 - e1) > 1e-6 else 1.0
            y = y + e0 / k
        return y

    masters = [(f, solve(w)) for f, w in plan]
    cb = bag(r)
    fc = cb.fcurves.find('pose.bones["Master"].rotation_euler', index=1)
    if fc is None:
        fc = cb.fcurves.new('pose.bones["Master"].rotation_euler', index=1, group_name="Master")
    after = fc.evaluate(f1 + 1)                     # whatever the next shot had, keep it
    has_after = any(abs(k.co[0] - (f1 + 1)) < 0.5 for k in fc.keyframe_points)
    for k in [k for k in fc.keyframe_points if f0 <= k.co[0] <= f1][::-1]:
        fc.keyframe_points.remove(k)
    if len(masters) == 1:
        keys = [(f0, masters[0][1], "CONSTANT"), (f1, masters[0][1], "CONSTANT")]
    else:
        (fa, ya_), (ft0, _), (ft1, yb_) = masters
        keys = [(f0, ya_, "CONSTANT"), (ft0, ya_, "BEZIER"), (ft1, yb_, "CONSTANT"), (f1, yb_, "CONSTANT")]
    for f, y, it in keys:
        k = fc.keyframe_points.insert(f, y, options={"FAST"}); k.interpolation = it
    if not has_after and f1 + 1 <= sc.frame_end:
        k = fc.keyframe_points.insert(f1 + 1, after, options={"FAST"}); k.interpolation = "CONSTANT"
    fc.update()
    rep[f"{sid}/{who}"] = {"worst_before": round(math.degrees(worst)), "plan": [(f, round(math.degrees(y))) for f, y in plan],
                           "target": tgt}

cp = os.path.join(SHORT, "perf_cache.json")
if os.path.exists(cp):
    os.remove(cp)
sc.frame_set(1)
result = {"fixed": rep, "shots": sorted({s for s, *_ in todo})}
