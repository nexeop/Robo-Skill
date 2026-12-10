"""Animation step 7: re-measure every shot at its FINAL camera and write the results into build.json.

Run last (after 24 -> 27 -> 33 -> 24 -> 33). Checks the Dolly Camera Rig, the one camera of the short. For every shot, on every 3rd frame plus first/last:
  - everyone (still in the shot) fully inside the 9:16 frame (every corner of every body part and prop),
  - every face within 40 deg of the camera (60 while running), measured from the Head bone,
  - five points across each face + chest centre: nothing in front of them,
  - camera >= 1.3 m from everyone,
  - smallest face height on screen (% of frame height) - to flag shots that read too small on a phone.
Adds "verify" to each shot in build.json and returns the shots that fail.
"""
import json
import math
import os

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

S = r"D:\Nexe\Roblox Video 1\08_short\scripts"
g = {"SHOT_IDS": [-1]}          # load helpers from 27 without searching anything
src = open(os.path.join(S, "27_camera_search.py"), encoding="utf-8").read()
src = src.split("try:\n    report = json.load")[0]
exec(src, g)
scene = bpy.context.scene
BUILD = r"D:\Nexe\Roblox Video 1\08_short\build.json"
report = json.load(open(BUILD, encoding="utf-8"))
shots, actors_in, probe_points, face_dir, blocked_by, points_of = (g[k] for k in (
    "shots", "actors_in", "probe_points", "face_dir", "blocked_by", "points_of"))
DOLLY = bpy.data.objects["Dolly_Camera"]          # the short is filmed with one Dolly Camera Rig
scene.camera = DOLLY
for sh in shots:
    sh["cam"] = DOLLY



def part_corners(name):
    """Corners of each body part's own box and of anything in their hands (tighter than one box around all)."""
    rig = bpy.data.objects[f"RIG_{name}"]
    objs = [bpy.data.objects[f"{name}_{p}"] for p in ("Head", "Torso", "RightArm", "LeftArm", "RightLeg", "LeftLeg")]
    objs += [o for o in bpy.data.objects if o.name.startswith("PROP_") and o.type == "MESH" and not o.hide_render
             and o.parent and o.parent.parent == rig]
    return [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]


fails = {}
for sh in shots:
    key = f"SH{sh['id']:02d}"
    cam = sh["cam"]
    names = actors_in(sh)
    EX = json.loads(scene.get("shot_exits", "{}")).get(str(sh["id"]), {})
    frames = sorted(set([sh["f0"], sh["f1"]] + list(range(sh["f0"], sh["f1"], 3))))
    scene.frame_set(frames[0])
    loc0 = {n: bpy.data.objects[f"RIG_{n}"].matrix_world.translation.copy() for n in names}
    scene.frame_set(frames[-1])
    moving = {n: (bpy.data.objects[f"RIG_{n}"].matrix_world.translation - loc0[n]).to_2d().length > 2.0 for n in names}
    worst_face, problems, min_face_pct, min_dist = {}, [], 100.0, 99.0
    for f in frames:
        scene.frame_set(f)
        P = cam.matrix_world.translation.copy()
        for n in names:
            if n in EX and f >= EX[n]:
                continue
            for c in part_corners(n):
                v = world_to_camera_view(scene, cam, Vector(c))
                if not (0.0 <= v.x <= 1.0 and 0.0 <= v.y <= 1.0 and v.z > 0):
                    problems.append((f, n, "outside frame")); break
            pp = probe_points(n)
            fd = face_dir(n); fd = fd / (np.linalg.norm(fd) + 1e-9)
            t = np.array(P)[:2] - np.array(pp[0])[:2]; t /= np.linalg.norm(t)
            ang = math.degrees(math.acos(max(-1, min(1, float(fd @ t)))))
            worst_face[n] = round(max(worst_face.get(n, 0), ang), 1)
            if ang > (60 if moving[n] else 40):
                problems.append((f, n, f"face turned {ang:.0f} deg"))
            for q in pp:
                b = blocked_by(np.array(P), q, n)
                if b:
                    problems.append((f, n, f"face/chest behind {b}")); break
            rig = bpy.data.objects[f"RIG_{n}"]
            min_dist = min(min_dist, (rig.matrix_world.translation - P).to_2d().length)
            head = bpy.data.objects[f"{n}_Head"]
            zs = [world_to_camera_view(scene, cam, head.matrix_world @ Vector(c)).y for c in head.bound_box]
            min_face_pct = min(min_face_pct, (max(zs) - min(zs)) * 100)
    if min_dist < 1.3:
        problems.append((None, None, f"camera {min_dist:.2f} m from someone"))
    entry = report["shots"].setdefault(key, {})
    entry["verify"] = {"ok": not problems, "face_angle_max_deg": worst_face,
                       "smallest_face_pct_of_frame_height": round(min_face_pct, 1),
                       "closest_person_m": round(min_dist, 2),
                       "problems": [{"frame": a, "who": b, "what": c} for a, b, c in problems[:20]],
                       "frames_checked": len(frames)}
    if problems:
        fails[key] = problems[:5]

scene.frame_set(1)
open(BUILD, "w", encoding="utf-8").write(json.dumps(report, indent=1, default=float))
result = {"fails": fails, "small": {k: v["verify"]["smallest_face_pct_of_frame_height"]
                                     for k, v in sorted(report["shots"].items())}}
