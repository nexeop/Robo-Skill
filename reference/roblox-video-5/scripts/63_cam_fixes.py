"""Video 4 camera fixes from the full QA (63 runs after 60_vo_camera.py and the manual bus fixes; re-runnable).
Each entry replaces the Dolly_Rig keys (camera / aim location + lens; roll untouched) inside a frame window with
explicit keys X(frame|spec, camera_world, aim_world, lens). Frames may be v4_timing specs ('w85:homework').
 SH03  opened with Kid02's head 0.39 m from the lens (a giant eye) -> from the board-side aisle: Buzz gets up, push in on "Me"
 SH14  the bus-stop sign filled the frame on the crane down -> crane from the west side of the sign pole
 SH19  Coach's "Max, kick it!" was a speck behind Max -> wide, then push to Coach's face on "yelled"
 SH25  the crane grazed a hanging mall header (8 cm from the lens) -> lower through the middle keys
 SH28  a classmate's back filled the frame -> from the +Y side, both kids beside the mall man
 SH32  "Mom froze with her spoon halfway" showed the back of Mom's head -> across the table onto her face
 SH33  the wrist grab happened behind Grandma's back -> table side view, push in on "hand"
 SH38  Buzz was cut off and the shot hunted the floor -> starts on Buzz on his bed, pans to the homework on "homework"
"""
# BUILD_TAG = v4-63-f
import os

import bpy
from mathutils import Vector

S = r"D:\Nexe\Roblox Video 5\08_short\scripts"
exec(open(os.path.join(S, "v4_timing.py"), encoding="utf-8").read())
sc = bpy.context.scene
rig = bpy.data.objects["Dolly_Rig"]
OFF_C, OFF_A = Vector((0, 0, 1.7)), Vector((0, 10, 1.7))
MK = sorted((m.frame, m.name) for m in sc.timeline_markers if m.name.startswith("SH"))
SH = {n: (f, (MK[i + 1][0] - 1) if i + 1 < len(MK) else sc.frame_end) for i, (f, n) in enumerate(MK)}


def FR(x):
    return x if isinstance(x, int) else F(T(x))


def X(f, cam, aim, lens):
    return (f, cam, aim, lens)


FIX = {   # shot: (window or None = whole shot, keys)
 "SH03": (None, [X(169, (200.05, 0.05, 1.38), (199.1, -1.7, 0.92), 24), X(196, (200.05, -0.2, 1.36), (199.3, -1.8, 0.95), 26),
                 X("w4:me", (200.12, -0.78, 1.3), (199.72, -2.02, 1.0), 30), X("w5:hiccup", (200.1, -0.86, 1.27), (199.72, -2.02, 1.0), 32),
                 X(277, (200.08, -0.92, 1.26), (199.72, -2.02, 1.0), 33)]),
 "SH14": ((1109, 1190), [X(1109, (101.6, -1.95, 3.6), (100.4, -0.6, 0.9), 26), X(1185, (101.75, -1.95, 1.65), (100.6, -0.75, 1.0), 26)]),
 "SH19": (None, [X(1566, (303.9, -39.6, 1.6), (301.3, -41.9, 0.9), 22), X(1582, (303.2, -40.3, 1.55), (301.6, -42.0, 0.95), 23),
                 X("w33:yelled", (301.75, -40.95, 1.5), (302.55, -42.35, 1.2), 28), X(1641, (301.82, -41.08, 1.48), (302.55, -42.35, 1.2), 30)]),
 "SH28": (None, [X(2392, (389.0, 1.9, 1.3), (386.9, -0.05, 1.05), 26), X("w54:gives", (388.75, 1.45, 1.27), (386.7, 0.0, 1.05), 30),
                 X(2501, (388.65, 1.3, 1.26), (386.7, 0.0, 1.06), 32)]),
 "SH34": (None, [X(3208, (-1.02, -2.6, 1.42), (-2.0, -1.4, 1.12), 30), X("w74:eyes", (-1.08, -2.52, 1.4), (-2.02, -1.4, 1.15), 35),
                 X(3325, (-1.1, -2.5, 1.39), (-2.02, -1.4, 1.15), 37)]),     # over Buzz's shoulder - his head hid Grandma's eyes
 "SH10": ((776, 853), [X(780, (195.9, 1.65, 1.32), (196.3, 3.1, 0.85), 24), X(835, (195.85, 1.95, 1.15), (196.3, 3.1, 0.92), 30),
                       X(853, (195.83, 2.0, 1.15), (196.3, 3.1, 0.92), 30)]),     # the whip ended 0.2 m from Kid01's head
 "SH32": ((2996, 3058), [X(3000, (-3.05, -0.95, 1.45), (-2.95, -2.21, 1.0), 26), X(3045, (-3.03, -1.05, 1.42), (-2.95, -2.21, 1.0), 29)]),
 "SH33": (None, [X(3087, (-0.7, -1.8, 2.15), (-2.35, -1.8, 0.95), 24), X("w70:hand", (-0.9, -1.8, 2.05), (-2.38, -1.8, 0.95), 28),
                 X(3207, (-0.95, -1.8, 2.02), (-2.38, -1.8, 0.96), 30)]),
 "SH38": (None, [X(3660, (499.3, 2.15, 1.1), (497.9, 2.95, 0.95), 28), X(3671, (499.2, 2.22, 1.1), (497.9, 2.95, 0.96), 30),
                 X(3682, (500.9, 1.4, 1.2), (502.6, 0.4, 0.9), 24),
                 X("w85:done", (502.05, 0.75, 1.2), (503.5, -0.35, 0.78), 28), X(3737, (502.35, 0.5, 1.15), (503.5, -0.35, 0.76), 32)]),
}


SHIFT = {"SH25": ((2140, 2185), Vector((0, 0.8, -0.45)))}   # y off the header sign (it spans y -7.2..-6.8)   # the crane grazed Mall_Header7: lower these keys


def bag():
    ad = rig.animation_data
    for l in ad.action.layers:
        for s in l.strips:
            for cb in s.channelbags:
                if cb.slot == ad.action_slot:
                    return cb


cb = bag()
if "Dolly_RigAction_PRE63" not in bpy.data.actions:
    c = rig.animation_data.action.copy(); c.name = "Dolly_RigAction_PRE63"; c.use_fake_user = True
CH = [('pose.bones["Camera"].location', i) for i in range(3)] + [('pose.bones["Aim"].location', i) for i in range(3)] + \
     [('pose.bones["Camera"]["lens"]', 0)]
pc, pa = rig.pose.bones["Camera"], rig.pose.bones["Aim"]
rep = {}
for sid, (win, keys) in FIX.items():
    f0, f1 = SH[sid]
    a, b = (f0, f1) if win is None else win
    for path, idx in CH:
        fc = cb.fcurves.find(path, index=idx)
        if fc:
            for k in [k for k in fc.keyframe_points if a <= k.co[0] <= b][::-1]:
                fc.keyframe_points.remove(k, fast=True)
            fc.update()
    done = []
    for f, cam, aim, lens in keys:
        f = max(f0, min(f1, FR(f)))
        pc.location = Vector(cam) - OFF_C; pc.keyframe_insert("location", frame=f)
        pa.location = Vector(aim) - OFF_A; pa.keyframe_insert("location", frame=f)
        pc["lens"] = float(lens); pc.keyframe_insert('["lens"]', frame=f)
        done.append(f)
    rep[sid] = done
for sid, ((a, b), dv) in SHIFT.items():
    for idx in range(3):
        fc = cb.fcurves.find('pose.bones["Camera"].location', index=idx)
        for k in fc.keyframe_points:
            if a <= k.co[0] <= b and abs(dv[idx]) > 0:
                if f"qa63_{sid}_{int(k.co[0])}_{idx}" not in rig:
                    rig[f"qa63_{sid}_{int(k.co[0])}_{idx}"] = k.co[1]
                k.co[1] = rig[f"qa63_{sid}_{int(k.co[0])}_{idx}"] + dv[idx]
        fc.update()
    rep[sid] = "shifted"
# handles: Bezier auto-clamped inside shots; at every cut the shot's first key starts in motion and its last key settles
cuts = {f for f, _ in MK}
for path, idx in CH:
    fc = cb.fcurves.find(path, index=idx)
    kps = sorted(fc.keyframe_points, key=lambda k: k.co[0])
    for k in kps:
        k.interpolation = "BEZIER"; k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"
    fc.update()
    for i, k in enumerate(kps):
        f = int(round(k.co[0]))
        if f in cuts and i + 1 < len(kps):
            n = kps[i + 1]
            k.handle_left_type = k.handle_right_type = "FREE"
            k.handle_right = (k.co[0] + (n.co[0] - k.co[0]) / 3, k.co[1] + (n.co[1] - k.co[1]) / 3 * 0.8)
            k.handle_left = (k.co[0] - 0.3, k.co[1])
        if (f + 1) in cuts and i > 0:
            p = kps[i - 1]
            k.handle_left_type = k.handle_right_type = "FREE"
            k.handle_left = (k.co[0] - (k.co[0] - p.co[0]) / 3, k.co[1] - (k.co[1] - p.co[1]) / 3 * 0.15)
            k.handle_right = (k.co[0] + 0.3, k.co[1])
    fc.update()
result = {"keys": rep}
