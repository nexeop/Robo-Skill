# BUILD_TAG = v1-60-a
"""Video 1 diagnostics (character animation only): per shot / actor every 2 frames - face angle to the camera, body
angle to the camera, arm pointing (extended arm direction vs every other actor's head), prop distance to the holding
hand and prop visibility (render vs viewport). Writes renders/_diag_chars.json."""
import json
import math
import os

import bpy
from mathutils import Vector

SHORT = r"D:\Nexe\Roblox Video 1\08_short"
sc = bpy.context.scene
build = json.load(open(os.path.join(SHORT, "build.json"), encoding="utf-8"))
CAST = ["Narrator", "LittleBrother", "Mom", "Max", "Teacher", "Coach", "MallMan", "Grandma"]
Z = Vector((0, 0, 1))


def rig(n):
    return bpy.data.objects["RIG_" + n]


def head(n):
    r = rig(n); return r.matrix_world @ r.pose.bones["Head"].head


def face_fwd(n):
    r = rig(n)
    return -((r.matrix_world.to_3x3() @ r.pose.bones["Head"].matrix.to_3x3()) @ Z).normalized()


def body_fwd(n):
    r = rig(n); lt = r.pose.bones["Lowertorso"]
    return (r.matrix_world.to_3x3() @ lt.matrix.to_3x3() @ r.data.bones["Lowertorso"].matrix_local.to_3x3().inverted() @ Vector((0, 1, 0))).normalized()


def ang(a, b):
    return math.degrees(a.angle(b)) if a.length > 1e-6 and b.length > 1e-6 else 0.0


props = [o for o in bpy.data.objects if o.name.startswith("PROP_") and o.parent and o.parent.type == "ARMATURE"]
out = {"shots": {}}
for sid, v in sorted(build["shots"].items(), key=lambda kv: kv[1]["frames"][0]):
    f0, f1 = v["frames"]
    chars = [c for c in v.get("characters", []) if bpy.data.objects.get("RIG_" + c)]
    rows = []
    for f in range(f0, f1 + 1, 2):
        sc.frame_set(f)
        cam = sc.camera.matrix_world.translation
        row = {"f": f}
        for n in chars:
            r = rig(n); hp = head(n)
            to_cam = cam - hp
            d = {"face_cam": round(ang(face_fwd(n), to_cam), 1),
                 "body_cam": round(ang(Vector((body_fwd(n).x, body_fwd(n).y, 0)), Vector((to_cam.x, to_cam.y, 0))), 1)}
            for side in ("R", "L"):
                pb = r.pose.bones
                sh = r.matrix_world @ pb["Upperarm." + side].head
                el = r.matrix_world @ pb["Lowerarm." + side].head
                hd = r.matrix_world @ pb["Hand." + side].tail
                ext = ang(el - sh, hd - el)
                arm = hd - sh
                raised = ang(arm, Vector((0, 0, -1)))
                if ext < 35 and raised > 55:
                    best = None
                    for m in chars:
                        if m == n:
                            continue
                        a_ = ang(arm, head(m) - sh)
                        if best is None or a_ < best[1]:
                            best = (m, round(a_, 1))
                    d["point_" + side] = {"raised": round(raised), "best": best,
                                          "cam_ang": round(ang(arm, cam - sh), 1)}
            row[n] = d
        pv = {}
        for p in props:
            vis_r = not p.hide_render
            kids_r = [c.name for c in p.children_recursive if not c.hide_render]
            kids_v = [c.name for c in p.children_recursive if c.visible_get()]
            hand = p.parent.matrix_world @ p.parent.pose.bones[p.parent_bone].tail if p.parent_bone else None
            pv[p.name] = {"root_render": vis_r, "kids_render": len(kids_r), "kids_view": len(kids_v),
                          "dist_hand": round((p.matrix_world.translation - hand).length, 3) if hand else None,
                          "scale": round(p.matrix_world.to_scale().x, 3)}
        row["props"] = pv
        rows.append(row)
    out["shots"][sid] = {"f": [f0, f1], "chars": chars, "rows": rows}
sc.frame_set(1)
json.dump(out, open(os.path.join(SHORT, "renders", "_diag_chars.json"), "w"))
result = {"shots": len(out["shots"])}
