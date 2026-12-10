"""Fix body turns found in the head check (EEVEE sheet):
1. Narrator: Master-Y keys at 50 / 292 / 778 were Bezier, so he slowly spun ~170 deg across SH02-SH09 and kept his
   back to the camera in SH06/SH11/SH13/SH15/SH17. Re-keyed as one held value per shot (CONSTANT at every cut),
   keeping the existing values where they work (SH02 -13.3, SH09/SH18 -183.9, SH24+ -367.5) and 0 elsewhere.
2. LittleBrother: a Master location key at 856 dropped him 1.6 m under the floor for all of SH26. Master
   location/scale keys removed; in SH26 he is placed beside the Narrator inside the camera view (the camera sat
   inside him at his old SH26 spot), then 50_fix_brother_facing re-turns him to the camera.
3. Cached arm solves for the affected actors are cleared so 47/48 re-solve them.
Backup of the actions: <action>_PRETURNFIX (fake user)."""
import json
import math
import os

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sc = bpy.context.scene
build = json.load(open(r"D:\Nexe\Roblox Video 1\08_short\build.json", encoding="utf-8"))
SH = {k: v["frames"] for k, v in build["shots"].items()}
rep = {}


def bag(rig):
    ad = rig.animation_data
    for l in ad.action.layers:
        for s in l.strips:
            for cb in s.channelbags:
                if cb.slot == ad.action_slot:
                    return cb


def backup(rig):
    a = rig.animation_data.action
    if a.name + "_PRETURNFIX" not in bpy.data.actions:
        c = a.copy(); c.name = a.name + "_PRETURNFIX"; c.use_fake_user = True


def held(fc, plan):
    """plan: [(f0, f1, value)] -> two keys per range, CONSTANT."""
    for k in list(fc.keyframe_points)[::-1]:
        fc.keyframe_points.remove(k, fast=True)
    for f0, f1, v in plan:
        for f in (f0, f1):
            k = fc.keyframe_points.insert(f, v, options={"FAST"}); k.interpolation = "CONSTANT"
    fc.update()


# ---- 1. narrator
nar = bpy.data.objects["RIG_Narrator"]; backup(nar)
fc = bag(nar).fcurves.find('pose.bones["Master"].rotation_euler', index=1)
deg = {"SH02": -13.3, "SH09": -183.9, "SH10": -183.9, "SH18": -183.9, "SH19": -183.9, "SH20": -183.9,
       "SH21": -183.9, "SH22": -183.9, "SH23": -183.9, "SH24": -367.5, "SH25": -367.5, "SH26": -367.5}
plan = []
for sid in sorted(SH):
    f0, f1 = SH[sid]
    plan.append((f0, f1, math.radians(deg.get(sid, 0.0))))
held(fc, plan)
rep["narrator_master"] = {s: deg.get(s, 0.0) for s in sorted(SH)}

# ---- 2. brother: drop the stray Master location/scale keys, place him in SH26
bro = bpy.data.objects["RIG_LittleBrother"]; backup(bro)
cb = bag(bro)
for f in [f for f in cb.fcurves if f.data_path in ('pose.bones["Master"].location', 'pose.bones["Master"].scale')]:
    cb.fcurves.remove(f)
pb = bro.pose.bones["Master"]; pb.location = (0, 0, 0); pb.scale = (1, 1, 1)

f0, f1 = SH["SH26"]
fm = (f0 + f1) // 2
sc.frame_set(fm)
cam = sc.camera
cm = cam.matrix_world
fwd = -(cm.to_3x3() @ Vector((0, 0, 1))); fwd.z = 0; fwd.normalize()
right = fwd.cross(Vector((0, 0, 1))).normalized()
npos = nar.matrix_world.translation.copy()
loc_fc = [cb.fcurves.find("location", index=i) for i in range(3)]
best = None
for side in (1, -1):
    for off in (0.55, 0.7, 0.85, 0.45):
        for depth in (0.0, 0.25, -0.15):
            p = npos + right * (side * off) + fwd * depth
            # head and feet inside the frame, not too close to the camera
            ok = True
            for z in (0.05, 1.15):
                v = world_to_camera_view(sc, cam, Vector((p.x, p.y, npos.z + z)))
                if not (0.08 < v.x < 0.92 and 0.04 < v.y < 0.96 and v.z > 1.3):
                    ok = False
            if ok:
                best = p; break
        if best:
            break
    if best:
        break
if best is None:
    best = npos + right * 0.6
for i in (0, 1):
    for k in loc_fc[i].keyframe_points:
        if f0 <= k.co[0] <= f1:
            k.co[1] = best[i]; k.handle_left[1] = k.handle_right[1] = best[i]
    loc_fc[i].update()
rep["brother_SH26"] = [round(best.x, 3), round(best.y, 3)]

# ---- 3. clear cached solves for the narrator and the brother
cp = r"D:\Nexe\Roblox Video 1\08_short\perf_cache.json"
if os.path.exists(cp):
    cache = json.load(open(cp, encoding="utf-8"))
    cache = {k: v for k, v in cache.items() if "|Narrator|" not in k and not k.startswith("SH26|")}
    json.dump(cache, open(cp, "w", encoding="utf-8"), indent=0)
sc.frame_set(1)
result = rep
