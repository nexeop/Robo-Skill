"""Animation step 5: find every shot's camera by search instead of guessing.
(Video 2: same search as Video 1, plus scene["frame_extra"] - set pieces a shot must show, e.g. the countdown
digits behind the Narrator in shot 1 or the puddle in shot 3 - are framed with the characters.)

For each shot, around the characters, test every 5 degrees (72 angles) x 3 heights x 6 lenses.
For each, take the closest distance at which every character (and anything in their hands) is fully
inside the vertical 9:16 frame on every sampled frame of the shot. Keep the best candidate where also:
  - every face points at the camera (within 40 deg; 60 deg while running/walking - measured from the
    HEAD bone, so idle head turns count; at 70 deg a flat blocky face reads as the back of the head) and the rays from
    the camera to each head and chest hit nothing else,
  - the camera stays inside the room (indoor sets) / on open ground (outdoor), never over furniture,
  - the camera is at least 1.3 m from everyone, all shot long.
"Best" = fills the frame most, then stays closest to the blocking angle from 24_animate.py.
Then: a slow push-in (camera moves ~8% closer over the shot) and a quick zoom on each line's key word
(as strong as possible up to 1.3x while everyone stays in frame).
Writes 08_short/build.json. Run after 24_animate.py. SHOT_IDS limits which shots (default all).
"""
# BUILD_TAG = v4-27-f
import json
import math
import os

import bpy
import numpy as np
from mathutils import Vector

S = r"D:\Nexe\Roblox Video 5\08_short\scripts"
exec(open(os.path.join(S, "floor_map.py"), encoding="utf-8").read())
scene = bpy.context.scene
FPS = 30
LT = {d["line"]: d for d in json.load(open(r"D:\Nexe\Roblox Video 5\03_audio\line_times.json", encoding="utf-8"))["lines"]}
WORDS = json.load(open(r"D:\Nexe\Roblox Video 5\03_audio\narration_words.json", encoding="utf-8"))["words"]
BUILD = r"D:\Nexe\Roblox Video 5\08_short\build.json"
CAST = ["Narrator", "Mom", "Max", "Teacher", "Coach", "MallMan"]
INDOOR = {"Kitchen", "Classroom", "LivingRoom"}
BODY = ("Head", "Torso", "RightArm", "LeftArm", "RightLeg", "LeftLeg")
ANGLES = range(0, 360, 5)
HEIGHTS = (1.3, 1.6, 1.95)
LENSES = (18, 22, 26, 30, 35, 40)
MARGIN = 0.03            # keep 3% of the frame clear on every side
PUSH = 0.08              # push-in: start 8% further away
ZOOM_ROOM = 0.18         # framing leaves room for a 1.15x key-word zoom
FACE_STATIC = 40         # max angle between where a face points and the camera (deg)
FACE_MOVING = 60


def face_dir(name):
    """2D world direction the face points: the Head bone's -Z axis (checked: equals the rig's +Y at rest)."""
    rig = bpy.data.objects[f"RIG_{name}"]
    m = rig.matrix_world.to_3x3() @ rig.pose.bones["Head"].matrix.to_3x3()
    v = -(m @ Vector((0, 0, 1)))
    return np.array((v.x, v.y))
KEYWORDS = {}    # no key-word lens zooms: emphasis comes from the dolly moves (33_dolly_camera.py)
SHOT_IDS = globals().get("SHOT_IDS")
FRAME_STEP = globals().get("FRAME_STEP", 6)    # test every Nth frame (2 for shots with quick moves like a hop)

marks = sorted(scene.timeline_markers, key=lambda m: m.frame)
shots = []
for i, m in enumerate(marks):
    f1 = marks[i + 1].frame - 1 if i + 1 < len(marks) else scene.frame_end
    shots.append({"id": int(m.name[2:]), "f0": m.frame, "f1": f1, "cam": None})


def set_of(cam_obj):
    p = cam_obj.location
    best = None
    for c in bpy.data.collections:
        if c.name.startswith("SET_") and "bounds" in c:
            x0, y0, x1, y1 = c["bounds"]
            d = max(x0 - p.x, p.x - x1, y0 - p.y, p.y - y1, 0)
            if best is None or d < best[0]:
                best = (d, c.name[4:], c)
    return best[1], best[2]


def actors_in(sh):
    out = []
    scene.frame_set((sh["f0"] + sh["f1"]) // 2)
    for n in CAST:
        rig = bpy.data.objects[f"RIG_{n}"]
        if rig.matrix_world.translation.x < 1500:
            out.append(n)
    return out


def extra_points(sid):
    """Corners of the set pieces this shot must keep in frame (24_animate.py frame_extra)."""
    names = json.loads(scene.get("frame_extra", "{}")).get(str(sid), [])
    pts = [tuple(bpy.data.objects[n].matrix_world @ Vector(c)) for n in names if n in bpy.data.objects
           for c in bpy.data.objects[n].bound_box]
    return np.array(pts) if pts else np.zeros((0, 3))


def points_of(name):
    """Corners of each body part and any visible prop in their hands."""
    rig = bpy.data.objects[f"RIG_{name}"]
    objs = [bpy.data.objects[f"{name}_{p}"] for p in BODY]
    objs += [o for o in bpy.data.objects if o.name.startswith("PROP_") and o.type == "MESH" and not o.hide_render
             and o.parent and o.parent.parent == rig]
    # every corner of every body part / prop: tight (one box around a diagonal character is far too big)
    return np.array([tuple(o.matrix_world @ Vector(c)) for o in objs for c in o.bound_box])


def probe_points(name):
    """Five points across the face (middle, left, right, brow, chin) and the chest centre: none may be hidden."""
    head = bpy.data.objects[f"{name}_Head"]
    hw = [head.matrix_world @ Vector(c) for c in head.bound_box]
    hc = sum(hw, Vector()) / 8
    hz = (max(v.z for v in hw) - min(v.z for v in hw)) / 2
    fd = face_dir(name); fd = Vector((fd[0], fd[1], 0)).normalized()
    side = Vector((-fd.y, fd.x, 0))
    front = hc + fd * hz * 0.85
    pts = [front, front + side * hz * 0.5, front - side * hz * 0.5,
           front + Vector((0, 0, hz * 0.45)), front - Vector((0, 0, hz * 0.45))]
    torso = bpy.data.objects[f"{name}_Torso"]
    pts.append(torso.matrix_world @ (sum((Vector(c) for c in torso.bound_box), Vector()) / 8))
    return pts


def fcurves_of(action):
    """F-curves of an action (Blender 5 layered actions or the old flat list)."""
    out = []
    if action is None:
        return out
    if hasattr(action, "layers") and len(action.layers):
        for layer in action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out += list(cb.fcurves)
        return out
    return list(getattr(action, "fcurves", []))


def basis(P, A):
    f = A - P; f /= np.linalg.norm(f)
    r = np.cross(f, (0, 0, 1)); r /= np.linalg.norm(r)
    u = np.cross(r, f)
    return f, r, u


def fits(P, A, lens, pts):
    f, r, u = basis(P, A)
    d = pts - P
    z = d @ f
    if (z <= 0.05).any():
        return False
    th = 18.0 / lens * (1 - 2 * MARGIN)          # sensor 36 mm on the long (vertical) side
    tw = th * 9 / 16
    return bool((np.abs((d @ r) / z) <= tw).all() and (np.abs((d @ u) / z) <= th).all())


def word_frame(line, word):
    s, e = LT[line]["start"] - 0.05, LT[line]["end"] + 0.05
    for w in WORDS:
        if s <= w["start"] <= e and word in w["word"].lower().strip(".,!?\"'"):
            return int(round(w["start"] * FPS)) + 1
    return None


def blocked_by(P, target, own):
    dg = bpy.context.evaluated_depsgraph_get()
    d = target - Vector(P)
    hit, loc, nrm, idx, obj, mx = scene.ray_cast(dg, Vector(P), d.normalized(), distance=d.length - 0.02)
    if not hit or obj is None:
        return None
    if obj.name.startswith(own + "_") or obj.name.startswith(("PROP_", "PFX_", "WGT")):
        return None                      # props in hands and power FX never count as blockers
    p = obj.parent                       # accessories (hair, cap, glasses: "Brother_Cap") hang off the rig
    while p is not None:
        if p.name == f"RIG_{own}":
            return None
        p = p.parent
    return obj.name


try:
    report = json.load(open(BUILD, encoding="utf-8"))
except (OSError, ValueError):
    report = {"shots": {}}
# The search needs a camera per shot, but the short is filmed with ONE Dolly Camera Rig
# (33_dolly_camera.py). So each shot gets a temporary camera at its blocking position, and
# all of them are deleted again below; only the framing numbers are kept (build.json).
BLOCK = json.loads(scene.get("shot_blocking", "{}"))
TMP = []
for sh in shots:
    cp, ct, lens0 = BLOCK[str(sh["id"])]
    cd = bpy.data.cameras.new(f"TMP_SEARCH_{sh['id']:02d}"); cd.lens = lens0; cd.clip_start = 0.05
    o = bpy.data.objects.new(cd.name, cd); scene.collection.objects.link(o)
    o.location = cp
    o.rotation_euler = (Vector(ct) - Vector(cp)).to_track_quat("-Z", "Y").to_euler()
    sh["cam"] = o; TMP.append(o)
bpy.context.view_layer.update()

_PROG = os.path.join(os.path.dirname(BUILD), "renders", "_search_progress.json")
_prog = {}
for sh in shots:
    if SHOT_IDS and sh["id"] not in SHOT_IDS:
        continue
    _prog[sh["id"]] = __import__("time").strftime("%H:%M:%S")
    json.dump(_prog, open(_PROG, "w"))
    cam = sh["cam"]
    setn, setcol = set_of(cam)
    names = actors_in(sh)
    if sh["id"] in json.loads(scene.get("cam_fixed", "[]")):
        # hand-placed camera (sky shots, close-ups): keep the blocking camera as the framing
        cp, ct, lens0 = BLOCK[str(sh["id"])]
        report["shots"][f"SH{sh['id']:02d}"] = {"set": setn, "frames": [sh["f0"], sh["f1"]], "characters": names, "status": "ok",
                                                 "fixed": True, "lens_mm": lens0, "camera_start": list(cp), "camera_end": list(cp),
                                                 "aim": list(ct), "angle_deg": None, "distance_m": None, "zooms": [], "hidden_parts": []}
        continue
    # someone who runs out of the shot on purpose only has to be framed until they start to leave
    EX = json.loads(scene.get("shot_exits", "{}")).get(str(sh["id"]), {})
    act = lambda n, f: not (n in EX and f >= EX[n])
    frames = sorted(set([sh["f0"] + 1, sh["f1"] - 1] + list(range(sh["f0"], sh["f1"], FRAME_STEP))))
    geo = {}
    for f in frames:
        scene.frame_set(f)
        geo[f] = {n: {"box": points_of(n), "loc": np.array(bpy.data.objects[f"RIG_{n}"].matrix_world.translation),
                      "fwd": face_dir(n)}
                  for n in names}
    # only real walkers/runners get the wider face allowance (a 1 m hop into a chair does not)
    moving = {n: np.linalg.norm(geo[frames[-1]][n]["loc"][:2] - geo[frames[0]][n]["loc"][:2]) > 2.0 for n in names}
    allpts = np.vstack([geo[f][n]["box"] for f in frames for n in names if act(n, f)] + [extra_points(sh["id"])])
    G = allpts.mean(0)
    zc = (allpts[:, 2].min() + allpts[:, 2].max()) / 2
    A = np.array((G[0], G[1], zc))
    ground = min(geo[f][n]["loc"][2] for f in frames for n in names)
    orig = np.array(cam.location)
    orig_ang = math.degrees(math.atan2(orig[1] - G[1], orig[0] - G[0])) % 360
    bounds = list(setcol["bounds"])

    def place_ok(P):
        """Inside the room (or on open ground) and in free air: nothing within 0.35 m of the lens.
        Hovering above low furniture (desks, tables) is fine; being inside anything is not."""
        x0, y0, x1, y1 = bounds
        if setn in INDOOR and not (x0 + 0.3 < P[0] < x1 - 0.3 and y0 + 0.3 < P[1] < y1 - 0.3):
            return False
        dg = bpy.context.evaluated_depsgraph_get()
        o = Vector(P)
        for dv in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1),
                   (0.7, 0.7, 0), (-0.7, 0.7, 0), (0.7, -0.7, 0), (-0.7, -0.7, 0)):
            hit, *_ = scene.ray_cast(dg, o, Vector(dv), distance=0.35)
            if hit:
                return False
        hit, loc, *_ = scene.ray_cast(dg, o, Vector((0, 0, -1)), distance=5.0)   # something solid below
        return (not hit) or (o.z - loc.z) > 0.5

    AZ = json.loads(scene.get("shot_angles", "{}")).get(str(sh["id"]))   # optional allowed camera azimuths (24_animate)

    def search(room):
        cands = []
        for ang in ANGLES:
            if AZ and not (AZ[0] <= ang <= AZ[1]):
                continue
            dirv = np.array((math.cos(math.radians(ang)), math.sin(math.radians(ang))))
            # faces: everyone must look roughly at this side
            ok_face = True
            for f in frames:
                for n in names:
                    if not act(n, f):
                        continue
                    fw = geo[f][n]["fwd"]; fw = fw / (np.linalg.norm(fw) + 1e-9)
                    if math.degrees(math.acos(max(-1, min(1, float(fw @ dirv))))) > (FACE_MOVING if moving[n] else FACE_STATIC) + 10:
                        ok_face = False; break
                if not ok_face:
                    break
            if not ok_face:
                continue
            for h in HEIGHTS:
                for lens in LENSES:
                    for d in np.arange(1.6, 16.0, 0.2):
                        P = np.array((G[0] + dirv[0] * d, G[1] + dirv[1] * d, ground + h))
                        if fits(P, A, lens, allpts):
                            d = d * (1 + room)          # leave room for the key-word zoom
                            P = np.array((G[0] + dirv[0] * d, G[1] + dirv[1] * d, ground + h))
                            cands.append((lens / d, ang, h, lens, round(float(d), 2), P))
                            break
        # best first: tightest framing, then closest to the blocked angle
        def angdiff(a):
            return min(abs(a - orig_ang), 360 - abs(a - orig_ang))
        cands.sort(key=lambda c: (-round(c[0], 2), angdiff(c[1])))
        def hidden_count(P):
            n_hidden = 0
            for f in (frames[0], frames[len(frames) // 2], frames[-1]):
                scene.frame_set(f)
                for n in names:
                    for part in BODY:
                        o = bpy.data.objects[f"{n}_{part}"]
                        c = o.matrix_world @ (sum((Vector(v) for v in o.bound_box), Vector()) / 8)
                        if blocked_by(P, c, n):
                            n_hidden += 1
            return n_hidden

        valid, tried = [], 0
        why = {"inside_something_or_outside_room": 0, "closer_than_1.3m": 0, "face_turned_away": 0, "face_or_chest_covered": 0}
        why_by = {}
        # speed (Video 2, 25 shots): validate on 5 key frames only, stop at 12 valid or 90 tried
        vframes = sorted(set(frames[int(i * (len(frames) - 1) / 4)] for i in range(5)))
        for score, ang, h, lens, d, P in cands:
            if len(valid) >= 12 or tried >= 90:
                break
            tried += 1
            if not place_ok(P):
                why["inside_something_or_outside_room"] += 1
                continue
            Pstart = A + (P - A) * (1 + PUSH)
            push = PUSH if place_ok(Pstart) else 0.0
            Pstart = A + (P - A) * (1 + push)
            bad = False
            for f in frames:
                for n in names:
                    for Q in (P, Pstart):
                        if np.linalg.norm(Q[:2] - geo[f][n]["loc"][:2]) < 1.3:
                            bad = True
                if bad:
                    break
            if bad:
                why["closer_than_1.3m"] += 1
                continue
            # face angle exact + nothing in front of head / chest, on the key frames
            for f in vframes:
                scene.frame_set(f)
                for n in names:
                    if not act(n, f):
                        continue
                    pp = probe_points(n)
                    hc = pp[0]
                    fw = geo[f][n]["fwd"] / (np.linalg.norm(geo[f][n]["fwd"]) + 1e-9)
                    tcam = (P[:2] - np.array(hc)[:2]); tcam /= np.linalg.norm(tcam)
                    if math.degrees(math.acos(max(-1, min(1, float(fw @ tcam))))) > (FACE_MOVING if moving[n] else FACE_STATIC):
                        bad = True; why["face_turned_away"] += 1; break
                    bb = None
                    for q in pp:
                        bb = blocked_by(P, q, n)
                        if bb:
                            break
                    if bb:
                        bad = True; why["face_or_chest_covered"] += 1
                        why_by[bb] = why_by.get(bb, 0) + 1; break
                if bad:
                    break
            if bad:
                continue
            valid.append((hidden_count(P), -round(score, 2), angdiff(ang), (ang, h, lens, d, P, Pstart, push)))
        # within 80% of the tightest valid framing, take the one hiding the fewest body parts
        if valid:
            best_s = max(-v[1] for v in valid)
            pool = [v for v in valid if -v[1] >= 0.8 * best_s]
            chosen = min(pool, key=lambda v: (v[0], v[1], v[2]))[3]
        else:
            chosen = None

        search.why = (why, dict(sorted(why_by.items(), key=lambda kv: -kv[1])[:5]))
        return cands, valid, tried, chosen

    cands, valid, tried, chosen = search(ZOOM_ROOM)
    why_a = search.why
    headroom = ZOOM_ROOM
    # Framing beats zoom room: also try without the headroom and keep that if it frames much tighter
    c2, v2, t2, ch2 = search(0.0)
    tight = lambda ch: (ch[2] / ch[3]) if ch else 0.0          # lens / distance
    if ch2 is not None and (chosen is None or tight(ch2) > 1.3 * tight(chosen)):
        cands, valid, tried, chosen, headroom = c2, v2, t2, ch2, 0.0
    else:
        search.why = why_a
    entry = {"set": setn, "frames": [sh["f0"], sh["f1"]], "characters": names, "candidates_fitting": len(cands),
             "candidates_tried": tried, "candidates_valid": len(valid), "zoom_headroom": headroom,
             "rejected_because": search.why[0], "covered_by": search.why[1]}
    if chosen is None:
        entry["status"] = "NO VALID ANGLE - kept the blocking camera"
        report["shots"][f"SH{sh['id']:02d}"] = entry
        continue
    ang, h, lens, d, P, Pstart, push = chosen
    # camera keys: push-in over the whole shot
    cam.animation_data_clear()
    cam.data.animation_data_clear()
    rot = (Vector(A) - Vector(P)).to_track_quat("-Z", "Y").to_euler()
    cam.rotation_euler = rot
    cam.data.lens = lens
    cam.location = Vector(Pstart); cam.keyframe_insert("location", frame=sh["f0"])
    cam.location = Vector(P); cam.keyframe_insert("location", frame=sh["f1"])
    for fc in fcurves_of(cam.animation_data.action):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"           # a steady push; the zoom check below assumes it
    # quick zoom on the key word of each line in the shot
    zooms = []
    lines = [ln for ln, d_ in LT.items() if sh["f0"] <= d_["f_start"] <= sh["f1"] or (ln == 1 and sh["f0"] == 1)]
    cam.data.keyframe_insert("lens", frame=sh["f0"])
    for ln in lines:
        w = KEYWORDS.get(ln)
        fk = word_frame(ln, w) if w else None
        if not fk or fk + 3 > sh["f1"] - 2:
            zooms.append({"line": ln, "word": w, "zoom": None, "why": "word not found in shot"})
            continue
        f_in, f_hold, f_out = fk + 3, min(fk + 14, sh["f1"] - 8), min(fk + 20, sh["f1"] - 1)
        best = None
        for z in (1.3, 1.22, 1.15, 1.08):
            okz = True
            for f in range(fk - 1, min(f_out, sh["f1"]) + 1):
                scene.frame_set(f)
                Pf = np.array(cam.matrix_world.translation)      # the real (keyed) camera position
                if not all(fits(Pf, A, lens * z, points_of(n)) for n in names if act(n, f)):
                    okz = False; break
            if okz:
                best = z; break
        if best is None:
            zooms.append({"line": ln, "word": w, "frame": fk, "zoom": None, "why": "zooming would cut someone out"})
            continue
        for f, L in ((fk - 1, lens), (f_in, lens * best), (f_hold, lens * best), (f_out, lens)):
            if sh["f0"] <= f <= sh["f1"]:
                cam.data.lens = L; cam.data.keyframe_insert("lens", frame=f)
        cam.data.lens = lens
        zooms.append({"line": ln, "word": w, "frame": fk, "zoom": best})
    cam.data.keyframe_insert("lens", frame=sh["f1"])
    # what is (partly) hidden, at the chosen camera: hands and feet too, for the report
    hidden = []
    for f in (sh["f0"] + 1, (sh["f0"] + sh["f1"]) // 2, sh["f1"] - 1):
        scene.frame_set(f)
        Pf = np.array(cam.matrix_world.translation)
        for n in names:
            rig = bpy.data.objects[f"RIG_{n}"]
            for part in ("Head", "Torso", "RightArm", "LeftArm", "RightLeg", "LeftLeg"):
                o = bpy.data.objects[f"{n}_{part}"]
                c = o.matrix_world @ (sum((Vector(v) for v in o.bound_box), Vector()) / 8)
                b = blocked_by(Pf, c, n)
                if b:
                    hidden.append({"frame": f, "who": n, "part": part, "behind": b})
    worst = {}
    for f in frames:
        scene.frame_set(f)
        for n in names:
            if not act(n, f):
                continue
            hc = probe_points(n)[0]
            fw = face_dir(n); fw = fw / (np.linalg.norm(fw) + 1e-9)
            t = np.array(cam.matrix_world.translation)[:2] - np.array(hc)[:2]; t /= np.linalg.norm(t)
            worst[n] = max(worst.get(n, 0), round(math.degrees(math.acos(max(-1, min(1, float(fw @ t))))), 1))
    entry["face_angle_max_deg"] = worst
    entry.update({"status": "ok", "angle_deg": ang, "height_m": round(h, 2), "lens_mm": lens,
                  "distance_m": d, "push_in": f"{int(push * 100)}%", "blocking_angle_deg": round(orig_ang, 1),
                  "camera_start": [round(float(v), 2) for v in Pstart], "camera_end": [round(float(v), 2) for v in P],
                  "aim": [round(float(v), 2) for v in A], "zooms": zooms, "hidden_parts": hidden})
    report["shots"][f"SH{sh['id']:02d}"] = entry
    open(BUILD, "w", encoding="utf-8").write(json.dumps(report, indent=1, default=float))     # keep each shot as it's found

for o in TMP:
    cd = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.cameras.remove(cd)
scene.camera = bpy.data.objects.get("Dolly_Camera")
scene.frame_set(1)
txt = json.dumps(report, indent=1, default=float)
open(BUILD, "w", encoding="utf-8").write(txt)
bpy.ops.wm.save_mainfile()
result = {k: (v.get("status"), v.get("angle_deg"), v.get("lens_mm"), v.get("distance_m"), len(v.get("hidden_parts", [])))
          for k, v in report["shots"].items() if not SHOT_IDS or int(k[2:]) in SHOT_IDS}
