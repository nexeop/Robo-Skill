"""Animation step 6: film the whole short with ONE camera - the Dolly Camera Rig (Dolly_Rig / Dolly_Camera).

Camera language taken from the reference channel's top Shorts (Xenost):
  - one subject framed at a time, aim always on whoever the voice is talking about,
  - the camera never sits dead still: slow dolly push-in (or pull-out on reveals), a slow arc of a few
    degrees around the subject, a slight crane down and a tiny roll,
  - it dollies along with anyone who walks or runs,
  - no lens punch-zooms; the lens only drifts a few percent.

Per shot (frames from the shot markers; framing from build.json, found by 27_camera_search.py):
  Camera bone -> camera position, Aim bone -> look-at point (the rig's Track To aims the camera),
  Camera_Offset bone -> roll, Camera bone ["lens"] -> focal length (drives the camera through the rig).
At every cut Camera AND Aim jump together: the last key of each shot is CONSTANT.

Every shot is then checked on every 2nd frame - everyone fully in the 9:16 frame, every face within
40 deg (60 running), nothing in front of any face or chest, camera >= 1.3 m from everyone, inside the
room and in free air. If a shot fails, its motion is toned down step by step (and the shot may swing
a few degrees round its aim) until it passes.
Finally the keys are thinned to the ones that shape the move (KEY_TOL).
Writes the moves into build.json ("dolly") and saves short.blend.
"""
# BUILD_TAG = v4-33-b
import json
import math
import os

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

S = r"D:\Nexe\Roblox Video 5\08_short\scripts"
g = {"SHOT_IDS": [-1]}
exec(open(os.path.join(S, "27_camera_search.py"), encoding="utf-8").read()
     .split("try:\n    report = json.load")[0], g)
scene = bpy.context.scene
shots, actors_in, probe_points, face_dir, blocked_by, extra_points = (g[k] for k in (
    "shots", "actors_in", "probe_points", "face_dir", "blocked_by", "extra_points"))
INDOOR = g["INDOOR"]
BUILD = r"D:\Nexe\Roblox Video 5\08_short\build.json"
report = json.load(open(BUILD, encoding="utf-8"))
LT = json.load(open(r"D:\Nexe\Roblox Video 5\03_audio\line_times.json", encoding="utf-8"))["lines"]
SUBJ = json.loads(scene["line_subjects"])
EXITS = json.loads(scene.get("shot_exits", "{}"))

SHOT_IDS = globals().get("SHOT_IDS")     # redo only these shots (default: all, from scratch)
REVEAL = {4, 18}              # pull out instead of pushing in: the hair down to his shoes / the 30-foot waterfall
PUSH, ORBIT_DEG, CRANE, ROLL_DEG, LENS_DRIFT = 0.07, 3.0, 0.06, 0.8, 0.04
ZOOM_ONLY = 0.09               # lens-only move when every dolly move fails: 9 % zoom over the shot
AIM_W = 0.35                   # how far the aim leans from the framing centre onto the line's subject
TRACK_K = 0.5                  # camera follows this share of a walker's / runner's travel
# tried in order until the shot passes every check: (motion amount, aim lean)
TIERS = [(1.0, AIM_W), (0.6, AIM_W), (0.6, 0.2), (0.3, 0.15), (0.0, 0.1), (0.0, 0.0)]
SWING = (0, 6, -6, 12, -12)   # if a move fails, also try swinging the whole shot this many degrees round the aim

# ------------------------------------------------------------------ rig set-up
rig = bpy.data.objects["Dolly_Rig"]
cam = bpy.data.objects["Dolly_Camera"]
coll = bpy.data.collections.get("CAMERA_RIG") or bpy.data.collections.new("CAMERA_RIG")
if coll.name not in scene.collection.children:
    scene.collection.children.link(coll)
for o in [rig, cam] + [o for o in bpy.data.objects if o.name.startswith("WGT-")]:
    for c in list(o.users_collection):
        c.objects.unlink(o)
    coll.objects.link(o)
for o in bpy.data.objects:
    if o.name.startswith("WGT-"):                      # bone-shape widgets: never in a render or ray test
        o.hide_render = True; o.hide_viewport = True
rig.location = (0, 0, 0); rig.rotation_euler = (0, 0, 0); rig.scale = (1, 1, 1)
if not SHOT_IDS and rig.animation_data and rig.animation_data.action:
    act = rig.animation_data.action
    rig.animation_data.action = None
    if act.users == 0:
        bpy.data.actions.remove(act)
cd = cam.data
cd.sensor_fit, cd.sensor_width = "AUTO", 36.0     # 36 mm on the long (vertical) side, as the search assumed
cd.clip_start, cd.clip_end = 0.05, 1000.0
cd.dof.use_dof = False
# the lens follows the Camera bone ["lens"]: drop stale lens keys on the camera data (they override it) and drive it
if cd.animation_data and cd.animation_data.action:
    _a = cd.animation_data.action
    cd.animation_data.action = None
    if _a.users == 0:
        bpy.data.actions.remove(_a)
try:
    cd.driver_remove("lens")
except Exception:
    pass
_dr = cd.driver_add("lens").driver
_dr.type = "SCRIPTED"
_v = _dr.variables.new(); _v.name = "lens"; _v.type = "SINGLE_PROP"
_v.targets[0].id_type = "OBJECT"; _v.targets[0].id = rig; _v.targets[0].data_path = 'pose.bones["Camera"]["lens"]'
_dr.expression = "lens"
pbC, pbA, pbO = (rig.pose.bones[n] for n in ("Camera", "Aim", "Camera_Offset"))
for pb in rig.pose.bones:
    pb.rotation_mode = "XYZ"; pb.location = (0, 0, 0); pb.rotation_euler = (0, 0, 0)
pbC["lens_breathing_scale"] = 0.0
scene.camera = cam
bpy.context.view_layer.update()


def bone_loc(pb, world):
    """Pose location that puts this bone's head at a world point (Camera/Aim hang off an un-posed Root)."""
    M = pb.bone.matrix_local
    local = rig.matrix_world.inverted() @ Vector(world)
    return M.to_3x3().inverted() @ (local - M.translation)


def fcurves():
    ad = rig.animation_data
    return g["fcurves_of"](ad.action if ad else None)


def clear_range(f0, f1):
    for fc in fcurves():
        for k in [k for k in fc.keyframe_points if f0 - 0.5 <= k.co.x <= f1 + 0.5][::-1]:
            fc.keyframe_points.remove(k)


def line_at(f):
    cur = None
    for l in LT:
        if l["f_start"] <= f <= l["f_end"] + 4:
            return l["line"]
        if l["f_start"] <= f:
            cur = l["line"]
    return cur


def chest_head(n):
    h = bpy.data.objects[f"{n}_Head"]; t = bpy.data.objects[f"{n}_Torso"]
    hc = h.matrix_world @ (sum((Vector(c) for c in h.bound_box), Vector()) / 8)
    tc = t.matrix_world @ (sum((Vector(c) for c in t.bound_box), Vector()) / 8)
    return np.array(hc * 0.6 + tc * 0.4)


def part_corners(n):
    objs = [bpy.data.objects[f"{n}_{p}"] for p in ("Head", "Torso", "RightArm", "LeftArm", "RightLeg", "LeftLeg")]
    r = bpy.data.objects[f"RIG_{n}"]
    objs += [o for o in bpy.data.objects if o.name.startswith("PROP_") and o.type == "MESH" and not o.hide_render
             and o.parent and o.parent.parent == r]
    return [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]


def rotz(v, deg):
    a = math.radians(deg)
    c, s_ = math.cos(a), math.sin(a)
    return np.array((v[0] * c - v[1] * s_, v[0] * s_ + v[1] * c, v[2]))


def smoothstep(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def shot_data(sh):
    """Everything the moves need that does not depend on the move itself (sampled once per shot)."""
    key = f"SH{sh['id']:02d}"
    fr = report["shots"][key]
    f0, f1 = sh["f0"], sh["f1"]
    names = actors_in(sh)
    EX = EXITS.get(str(sh["id"]), {})
    frames = sorted(set(list(range(f0, f1 + 1, 2)) + [f1]))
    pos, subj_c = {}, {}
    for f in frames:
        scene.frame_set(f)
        pos[f] = {n: np.array(bpy.data.objects[f"RIG_{n}"].matrix_world.translation) for n in names}
        sub = [n for n in SUBJ.get(str(line_at(f)), []) if n in names and not (n in EX and f >= EX[n])]
        subj_c[f] = (np.mean([chest_head(n) for n in sub], axis=0) if sub else None, sub)
    moving = {n: float(np.linalg.norm((pos[frames[-1]][n] - pos[frames[0]][n])[:2])) > 2.0 for n in names}
    return {"key": key, "fr": fr, "f0": f0, "f1": f1, "names": names, "EX": EX, "frames": frames,
            "pos": pos, "subj": subj_c, "moving": moving}


def plan(d, s, w, swing=0):
    """Camera, aim, roll and lens for every sampled frame of a shot."""
    fr, f0, f1 = d["fr"], d["f0"], d["f1"]
    P1, A0, L = np.array(fr["camera_end"]), np.array(fr["aim"]), fr["lens_mm"]
    P1 = A0 + rotz(P1 - A0, swing)
    sid = int(d["key"][2:])
    sign = 1 if sid % 2 else -1
    reveal = sid in REVEAL
    frames = d["frames"]
    # aim: lean towards the current line's subject, smoothed so it glides between lines
    raw = [d["subj"][f][0] if d["subj"][f][0] is not None else A0 for f in frames]
    sm = []
    for i in range(len(frames)):
        lo, hi = max(0, i - 5), min(len(frames), i + 6)
        sm.append(np.mean(raw[lo:hi], axis=0))
    # tracking: follow the walkers / runners who are on the line (or anyone moving if the line names nobody)
    movers = [n for n in d["names"] if d["moving"][n] and n not in d["EX"]]
    keys = []
    for i, f in enumerate(frames):
        u = (f - f0) / max(1, f1 - f0)
        e = smoothstep(u)
        k = 1 + PUSH * s * (e if reveal else (1 - e))
        theta = sign * s * ORBIT_DEG * (1 - 2 * e)
        V = rotz(P1 - A0, theta) * k
        track = np.zeros(3)
        if movers and s > 0:
            disp = np.mean([d["pos"][f][n] - d["pos"][frames[0]][n] for n in movers], axis=0)
            track = np.array((disp[0], disp[1], 0.0)) * TRACK_K * s
        P = A0 + V + np.array((0, 0, CRANE * s * (1 - e))) + track
        A = A0 + w * (sm[i] - A0) + track
        roll = sign * s * ROLL_DEG * (1 - 2 * e)
        lens = L * (1 - LENS_DRIFT * s * (e if reveal else (1 - e)))
        keys.append((f, P, A, roll, lens))
    return keys


def apply(keys, f0, f1):
    clear_range(f0, f1)
    for f, P, A, roll, lens in keys:
        pbC.location = bone_loc(pbC, P); pbC.keyframe_insert("location", frame=f)
        pbA.location = bone_loc(pbA, A); pbA.keyframe_insert("location", frame=f)
        pbO.rotation_euler = (0.0, math.radians(roll), 0.0)
        pbO.keyframe_insert("rotation_euler", index=1, frame=f)      # roll only (X/Z stay 0, never keyed)
        pbC["lens"] = float(lens); pbC.keyframe_insert('["lens"]', frame=f)
    for fc in fcurves():
        for kp in fc.keyframe_points:
            if f0 - 0.5 <= kp.co.x <= f1 + 0.5:
                kp.interpolation = "BEZIER"; kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
                if abs(kp.co.x - f1) < 0.5:
                    kp.interpolation = "CONSTANT"      # the cut: camera and aim jump together
        fc.update()


# Key reduction: the moves are planned on every 2nd frame, then thinned to the keys that matter.
# Each shot keeps its first and last key (the last one CONSTANT, for the cut); an in-between key is
# only added back where the curve would otherwise drift from the planned move by more than this:
KEY_TOL = {'pose.bones["Camera"].location': 0.004,                  # m
           'pose.bones["Aim"].location': 0.01,                      # m
           'pose.bones["Camera_Offset"].rotation_euler': math.radians(0.05),
           'pose.bones["Camera"]["lens"]': 0.05}                    # mm


def set_shot_handles(fc, f0, f1):
    ks = sorted([k for k in fc.keyframe_points if f0 - 0.5 <= k.co.x <= f1 + 0.5], key=lambda k: k.co.x)
    for k in ks:
        k.interpolation = "BEZIER"
        k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"
    if ks:
        ks[-1].interpolation = "CONSTANT"                            # the cut
    fc.update()
    # the shot's first and last key get flat handles (ease in / ease out) set by hand, so the far-away key
    # of the previous/next shot cannot bend the curve; keys in between stay auto-clamped
    for i in (0, len(ks) - 1) if ks else ():
        k = ks[i]
        nb = ks[1] if i == 0 and len(ks) > 1 else (ks[-2] if len(ks) > 1 else None)
        dx = abs(nb.co.x - k.co.x) / 3 if nb else 1.0
        k.handle_left_type = k.handle_right_type = "FREE"
        k.handle_left = (k.co.x - dx, k.co.y)
        k.handle_right = (k.co.x + dx, k.co.y)
    fc.update()


def reduce_keys(f0, f1):
    """Thin a shot's keys; channels of one bone property keep their keys on the same frames."""
    groups = {}
    for fc in fcurves():
        groups.setdefault(fc.data_path, []).append(fc)
    frames = list(range(f0, f1 + 1))
    kept = 0
    for path, chans in groups.items():
        tol = KEY_TOL.get(path, 0.001)
        orig = [[fc.evaluate(f) for f in frames] for fc in chans]
        keep = {f0, f1}
        while True:
            for ci, fc in enumerate(chans):
                for k in [k for k in fc.keyframe_points if f0 - 0.5 <= k.co.x <= f1 + 0.5][::-1]:
                    fc.keyframe_points.remove(k)
                for f in sorted(keep):
                    fc.keyframe_points.insert(f, orig[ci][f - f0], options={"FAST"})
                set_shot_handles(fc, f0, f1)
            err = [max(abs(fc.evaluate(f) - orig[ci][i]) for ci, fc in enumerate(chans)) for i, f in enumerate(frames)]
            worst = max(range(len(frames)), key=lambda i: err[i])
            if err[worst] <= tol or len(keep) >= len(frames):
                break
            keep.add(frames[worst])
        kept += len(keep) * len(chans)
    return kept


def place_ok(P, setn):
    col = bpy.data.collections.get(f"SET_{setn}")
    if setn in INDOOR and col is not None and "bounds" in col:
        x0, y0, x1, y1 = col["bounds"]
        if not (x0 + 0.3 < P.x < x1 - 0.3 and y0 + 0.3 < P.y < y1 - 0.3):
            return "outside the room"
    dg = bpy.context.evaluated_depsgraph_get()
    for dv in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1),
               (0.7, 0.7, 0), (-0.7, 0.7, 0), (0.7, -0.7, 0), (-0.7, -0.7, 0)):
        hit, *_ = scene.ray_cast(dg, P, Vector(dv), distance=0.35)
        if hit:
            return "too close to a wall / object"
    return None


def check(d):
    """Problems on every 2nd frame of the shot through the animated Dolly camera."""
    probs = []
    setn = d["fr"].get("set")
    for f in range(d["f0"], d["f1"] + 1, 2):
        scene.frame_set(f)
        P = cam.matrix_world.translation.copy()
        bad = place_ok(P, setn)
        if bad:
            probs.append((f, None, bad)); continue
        ex = extra_points(int(d["key"][2:]))                # set pieces the shot must show (frame_extra)
        if len(ex) and any(not (0.005 <= v.x <= 0.995 and 0.005 <= v.y <= 0.995 and v.z > 0)
                           for v in (world_to_camera_view(scene, cam, Vector(c)) for c in ex)):
            probs.append((f, None, "set piece outside frame"))
        for n in d["names"]:
            if n in d["EX"] and f >= d["EX"][n]:
                continue
            if any(not (0.005 <= v.x <= 0.995 and 0.005 <= v.y <= 0.995 and v.z > 0)
                   for v in (world_to_camera_view(scene, cam, c) for c in part_corners(n))):
                probs.append((f, n, "outside frame")); break
            pp = probe_points(n)
            fd = face_dir(n); fd = fd / (np.linalg.norm(fd) + 1e-9)
            t = np.array(P)[:2] - np.array(pp[0])[:2]; t /= np.linalg.norm(t)
            ang = math.degrees(math.acos(max(-1, min(1, float(fd @ t)))))
            if ang > (60 if d["moving"][n] else 40):
                probs.append((f, n, f"face turned {ang:.0f} deg")); break
            b = next((b for b in (blocked_by(np.array(P), q, n) for q in pp) if b), None)
            if b:
                probs.append((f, n, f"face/chest behind {b}")); break
            if (bpy.data.objects[f"RIG_{n}"].matrix_world.translation - P).to_2d().length < 1.3:
                probs.append((f, n, "camera closer than 1.3 m")); break
        if len(probs) > 3:
            break
    return probs


out, tried = {}, {}
for sh in shots:
    if SHOT_IDS and sh["id"] not in SHOT_IDS:
        continue
    d = shot_data(sh)
    if d["fr"].get("status") != "ok":
        out[d["key"]] = "no framing in build.json"; continue
    chosen = None
    for s, w in TIERS:
        for sw in SWING:
            apply(plan(d, s, w, sw), d["f0"], d["f1"])
            probs = check(d)
            tried.setdefault(d["key"], []).append(((s, w, sw), probs[:2]))
            if not probs:
                dense = plan(d, s, w, sw)
                nkeys = reduce_keys(d["f0"], d["f1"])
                if check(d):                       # thinning changed something visible: keep every key
                    apply(dense, d["f0"], d["f1"]); nkeys = None
                chosen = (s, w, sw); break
        if chosen:
            break
    fr = d["fr"]
    sid = sh["id"]
    L = fr["lens_mm"]
    zoom_only = False
    if not chosen:
        # every dolly move failed a check (walls, faces, framing): keep the camera where the search put it and move
        # only the lens (a slow zoom) + a whisper of roll, like Video 2's push-ins - it can never hit a wall or lose
        # anyone, because the end (or start, for reveals) frame is exactly the checked framing
        zoom_only = True
        keys = []
        P1, A0 = np.array(fr["camera_end"]), np.array(fr["aim"])
        sign = 1 if sid % 2 else -1
        for f in d["frames"]:
            e = smoothstep((f - d["f0"]) / max(1, d["f1"] - d["f0"]))
            k = e if sid in REVEAL else (1 - e)
            keys.append((f, P1, A0, sign * 0.9 * (1 - 2 * e), L * (1 - ZOOM_ONLY * k)))
        apply(keys, d["f0"], d["f1"])
    s, w, sw = chosen if chosen else (TIERS[-1] + (0,))
    fr["dolly"] = {
        "ok": chosen is not None,
        "move": ("pull-out" if sid in REVEAL else "push-in") if s > 0 else (("lens pull-out" if sid in REVEAL else "lens push-in") + " (dolly moves failed the checks)" if zoom_only else "locked off"),
        "motion_amount": s, "aim_lean_to_subject": w, "swung_from_search_angle_deg": sw,
        "dolly_percent": round(PUSH * s * 100, 1), "arc_deg": round(2 * ORBIT_DEG * s, 1),
        "crane_m": round(CRANE * s, 2), "roll_deg": round(2 * ROLL_DEG * s, 1),
        "lens_mm": [round(L * (1 - LENS_DRIFT * s), 1), L] if sid not in REVEAL else [L, round(L * (1 - LENS_DRIFT * s), 1)],
        "tracks": [n for n in d["names"] if d["moving"][n] and n not in d["EX"]] if s > 0 else [],
        "keys_on_rig": nkeys if chosen else None,
        "subjects_aimed_at": sorted({n for f in d["frames"] for n in d["subj"][f][1]}),
        "problems": [] if chosen else [{"frame": a, "who": b, "what": c} for a, b, c in probs[:10]],
    }
    fr["zooms"] = []          # no key-word zooms any more
    fr.pop("push_in", None)
    out[d["key"]] = chosen if chosen else ("FAIL", probs[:3])

report["camera"] = ("One camera for the whole short: Dolly Camera Rig (Dolly_Rig/Dolly_Camera), "
                    "Camera + Aim keyed per shot, both jump together at each cut (CONSTANT keys).")
scene.frame_set(1)
open(BUILD, "w", encoding="utf-8").write(json.dumps(report, indent=1, default=float))
bpy.ops.wm.save_mainfile()
result = {"chosen": out, "attempts": tried} if SHOT_IDS else out
