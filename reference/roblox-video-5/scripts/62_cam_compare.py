# BUILD_TAG = v4-62-b
"""Compare the user's hand-tweaked camera (current Dolly_RigAction) with Claude's last camera pass (rebuilt exactly
from the logged candidate choices into Dolly_RigAction_MINE, the user's action untouched and backed up as
Dolly_RigAction_USER1). Also dumps a fingerprint of every action / object / scene setting so other edits made by the
user after Claude's pass can be found (compared against short_backup_before_cam60.blend in a background Blender).
Writes renders/_cam_compare.json and renders/_scene_fp_live.json. Never saves the file."""
import hashlib
import json
import os
import subprocess

import bpy
from mathutils import Vector

SHORT = r"D:\Nexe\Roblox Video 5\08_short"
S = os.path.join(SHORT, "scripts"); R = os.path.join(SHORT, "renders")
DRY = globals().get("DRY_CANDS")
sc = bpy.context.scene
rig = bpy.data.objects["Dolly_Rig"]; ad = rig.animation_data
user = ad.action
user_slot_id = ad.action_slot.identifier

ub = bpy.data.actions.get("Dolly_RigAction_USER1")
if ub is None:
    ub = user.copy(); ub.name = "Dolly_RigAction_USER1"; ub.use_fake_user = True
old = bpy.data.actions.get("Dolly_RigAction_MINE")
if old:
    bpy.data.actions.remove(old)
mine = user.copy(); mine.name = "Dolly_RigAction_MINE"; mine.use_fake_user = True
ad.action = mine
if ad.action_slot is None or ad.action_slot.identifier != user_slot_id:
    ad.action_slot = [s for s in mine.slots if s.identifier == user_slot_id][0]
g = {"__name__": "__main__", "DRY_CANDS": DRY, "NO_SAVE": True, "BASE_ACTION": "Dolly_RigAction_PRE60"}
_x = bpy.data.actions.get("Dolly_RigAction_MINE_PRE60")
if _x:
    bpy.data.actions.remove(_x)
try:
    exec(open(os.path.join(S, "60_vo_camera.py"), encoding="utf-8").read(), g)
finally:
    ad.action = user
    ad.action_slot = [s for s in user.slots if s.identifier == user_slot_id][0]

CH = g["CH"]


def bag(action):
    for l in action.layers:
        for s in l.strips:
            for cb in s.channelbags:
                if cb.slot.identifier == user_slot_id:
                    return cb


def curves(action):
    cb = bag(action)
    return [cb.fcurves.find(p, index=i) for p, i in CH]


CU, CM = curves(user), curves(mine)
pose_from, proj, union, BOX, PLAN, SHOTS = g["pose_from"], g["proj"], g["union"], g["BOX"], g["PLAN"], g["SHOTS"]
out = {"shots": {}}
names = ["cx", "cy", "cz", "ax", "ay", "az", "lens", "roll"]
for sid in sorted(PLAN):
    f0, f1 = SHOTS[sid]
    d = {"f": (f0, f1), "keys_user": {}, "keys_mine": {}, "plan": [{k_: (v if not isinstance(v, tuple) else list(v))
                                                                    for k_, v in k.items()} for k in PLAN[sid]], "frames": []}
    for nm, fu, fm in zip(names, CU, CM):
        d["keys_user"][nm] = [[round(k.co[0], 2), round(k.co[1], 4), k.interpolation, k.handle_left_type, k.handle_right_type,
                               [round(k.handle_left[0], 2), round(k.handle_left[1], 4)], [round(k.handle_right[0], 2), round(k.handle_right[1], 4)]]
                              for k in fu.keyframe_points if f0 - 0.5 <= k.co[0] <= f1 + 0.5]
        d["keys_mine"][nm] = [[round(k.co[0], 2), round(k.co[1], 4)] for k in fm.keyframe_points if f0 - 0.5 <= k.co[0] <= f1 + 0.5]
    for f in range(f0, f1 + 1, 2):
        cu, au, lu = pose_from(CU, f)
        cm, am, lm = pose_from(CM, f)
        row = {"f": f, "user": [list(map(lambda x: round(x, 3), cu)), list(map(lambda x: round(x, 3), au)), round(lu, 2)],
               "mine": [list(map(lambda x: round(x, 3), cm)), list(map(lambda x: round(x, 3), am)), round(lm, 2)]}
        k = min(PLAN[sid], key=lambda k: abs(k["f"] - f))
        if "focus" in k:
            row["focus"] = k["focus"]
            b = union(k["focus"], f)
            if b:
                lo, hi = b; ctr = (lo + hi) / 2
                top = Vector((ctr.x, ctr.y, hi.z)); bot = Vector((ctr.x, ctr.y, lo.z))
                for who, (c, a, l) in (("u", (cu, au, lu)), ("m", (cm, am, lm))):
                    row["p_" + who] = [proj(c, a, l, p) for p in (ctr, top, bot)]
                # per head on screen (all heads in this shot's focus list)
                heads = {}
                for s_ in {s for kk in PLAN[sid] for s in kk.get("focus", []) if s.startswith(("head:", "body:"))}:
                    bb = BOX.get((s_, f))
                    if bb:
                        hc = (bb[0] + bb[1]) / 2
                        heads[s_] = {"u": proj(cu, au, lu, Vector((hc.x, hc.y, bb[1].z))), "m": proj(cm, am, lm, Vector((hc.x, hc.y, bb[1].z)))}
                row["tops"] = heads
        d["frames"].append(row)
    out["shots"][sid] = d
json.dump(out, open(os.path.join(R, "_cam_compare.json"), "w"), default=lambda o: list(o) if hasattr(o, "__iter__") else str(o))

# ------------------------------------------------------------------ scene fingerprint (live) + backup (background)
FP = r'''
import bpy, json, hashlib, sys
out = {"actions": {}, "objects": {}, "scene": {}, "markers": []}
def akeys(a):
    h = hashlib.md5(); n = 0
    for l in a.layers:
        for s in l.strips:
            for cb in s.channelbags:
                for fc in cb.fcurves:
                    for k in fc.keyframe_points:
                        h.update(f"{fc.data_path}{fc.array_index}{k.co[0]:.2f}{k.co[1]:.4f}".encode()); n += 1
    return n, h.hexdigest()
for a in bpy.data.actions:
    out["actions"][a.name] = akeys(a)
for o in bpy.data.objects:
    out["objects"][o.name] = {"type": o.type, "parent": o.parent.name if o.parent else None, "pb": o.parent_bone,
        "mb": [round(x, 4) for r in o.matrix_basis for x in r], "hide": [o.hide_render, o.hide_viewport],
        "act": o.animation_data.action.name if o.animation_data and o.animation_data.action else None,
        "data": o.data.name if o.data else None, "mods": [m.type for m in o.modifiers],
        "cols": [c.name for c in o.users_collection]}
sc = bpy.context.scene
out["scene"] = {"fs": sc.frame_start, "fe": sc.frame_end, "fps": sc.render.fps, "res": [sc.render.resolution_x, sc.render.resolution_y],
                "cam": sc.camera.name if sc.camera else None, "engine": sc.render.engine}
out["markers"] = sorted([(m.name, m.frame) for m in sc.timeline_markers], key=lambda x: x[1])
for c in bpy.data.cameras:
    out["scene"]["camdata_" + c.name] = [c.lens, c.sensor_width, c.sensor_fit, c.clip_start, c.clip_end, c.dof.use_dof, c.shift_x, c.shift_y]
json.dump(out, open(sys.argv[-1], "w"))
'''
fp_py = os.path.join(R, "_fp.py")
open(fp_py, "w").write(FP)
g2 = {"__name__": "__main__"}
import sys
_argv = sys.argv
sys.argv = ["x", os.path.join(R, "_scene_fp_live.json")]
exec(FP, g2)
sys.argv = _argv
subprocess.run([bpy.app.binary_path, "-b", os.path.join(SHORT, "short_backup_before_cam60.blend"), "--python", fp_py, "--",
                os.path.join(R, "_scene_fp_backup.json")], capture_output=True, timeout=300)
result = {"ok": True}
