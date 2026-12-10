"""Checks 2 and 3, on EVERY frame (no rendering needed):

- subject: the person the current line talks about is inside the frame and nothing covers their head;
- table:   nobody stands inside furniture (floor maps), except while seated or hopping into a seat;
- clip:    no body part of anyone intersects the set (furniture, walls, props of the set) or another
           character; feet never sink below the floor.
Results: 08_short/frame_checks.json. FRAMES = (first, last) limits the range (default all).
"""
import json
import math
import os

import bmesh
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree

S = r"D:\Nexe\Roblox Video 1\08_short\scripts"
exec(open(os.path.join(S, "floor_map.py"), encoding="utf-8").read())
scene = bpy.context.scene
LT = json.load(open(r"D:\Nexe\Roblox Video 1\03_audio\line_times.json", encoding="utf-8"))["lines"]
OUT = r"D:\Nexe\Roblox Video 1\08_short\frame_checks.json"
CAST = ["Narrator", "LittleBrother", "Mom", "Max", "Teacher", "Coach", "MallMan", "Grandma"]
KIDS = ["Narrator", "LittleBrother", "Max"]
BODY = ("Head", "Torso", "RightArm", "LeftArm", "RightLeg", "LeftLeg")
GROUND = {"Kitchen": 0.0, "BusStop": 0.15, "Classroom": 0.0, "FootballField": 0.0, "Mall": 0.0, "LivingRoom": 0.0}
GROUND_WORDS = ("Floor", "Ceiling", "Grass", "Road", "Lane", "Rug", "Ground", "Sidewalk", "Curb", "Stripe",
                "Field_Line", "NAV_", "Window", "Skylight")
LINE_SUBJECTS = {1: ["LittleBrother"], 2: ["LittleBrother"], 3: ["Mom"], 4: ["LittleBrother", "Mom"],
                 5: ["LittleBrother", "Mom"], 6: ["Mom"], 7: ["Max"], 8: ["LittleBrother", "Max"], 9: ["Max"],
                 10: ["Narrator", "Max"], 11: ["Max"], 12: ["Teacher"], 13: ["LittleBrother", "Teacher"],
                 14: KIDS, 15: ["Teacher"], 16: ["Coach"], 17: ["LittleBrother", "Coach"], 18: KIDS,
                 19: ["Coach"], 20: ["MallMan"], 21: ["LittleBrother", "MallMan"], 22: ["MallMan"], 23: ["MallMan"],
                 24: ["Grandma"], 25: ["LittleBrother", "Grandma"], 26: ["LittleBrother", "Grandma"],
                 27: ["Grandma"], 28: ["LittleBrother"], 29: ["LittleBrother"], 30: ["LittleBrother"]}
F0, F1 = globals().get("FRAMES", (scene.frame_start, scene.frame_end))

marks = sorted(scene.timeline_markers, key=lambda m: m.frame)


def cam_at(f):
    m = [m for m in marks if m.frame <= f][-1]
    return bpy.data.objects["Dolly_Camera"], m.name     # one camera for the whole short


def line_at(f):
    cur = None
    for d in LT:
        if d["f_start"] <= f <= d["f_end"] + 4:
            cur = d["line"]
    return cur


def set_at(p):
    for c in bpy.data.collections:
        if c.name.startswith("SET_") and "bounds" in c:
            x0, y0, x1, y1 = c["bounds"]
            if x0 - 20 <= p.x <= x1 + 20 and y0 - 20 <= p.y <= y1 + 20:
                return c.name[4:], c
    return None, None


_env = {}


def obj_box(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return (min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts),
            max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts))


def env_bvh(shot, col, region):
    """BVH of the set objects near the characters of this shot (ground, floors, windows left out)."""
    if shot in _env:
        return _env[shot]
    x0, y0, x1, y1 = region
    dg = bpy.context.evaluated_depsgraph_get()
    verts, polys, owners = [], [], []
    for o in col.all_objects:
        if o is None or o.type != "MESH" or o.hide_render or any(w in o.name for w in GROUND_WORDS):
            continue
        b = obj_box(o)
        if b[3] < x0 or b[0] > x1 or b[4] < y0 or b[1] > y1 or b[2] > 2.5:
            continue
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        mw = o.matrix_world
        base = len(verts)
        verts += [mw @ v.co for v in me.vertices]
        for p in me.polygons:
            polys.append([base + i for i in p.vertices]); owners.append(o.name)
        ev.to_mesh_clear()
    _env[shot] = (BVHTree.FromPolygons(verts, polys) if polys else None, owners)
    return _env[shot]


def shot_region(f_from, f_to, names):
    xs, ys = [], []
    for f in (f_from, (f_from + f_to) // 2, f_to):
        scene.frame_set(f)
        for n in names:
            p = bpy.data.objects[f"RIG_{n}"].matrix_world.translation
            xs.append(p.x); ys.append(p.y)
    return (min(xs) - 1.5, min(ys) - 1.5, max(xs) + 1.5, max(ys) + 1.5)


def body_bvh_world(name, dg):
    res = []
    for part in BODY:
        o = bpy.data.objects[f"{name}_{part}"]
        me = o.evaluated_get(dg).to_mesh()
        bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world)
        res.append((part, BVHTree.FromBMesh(bm), min(v.co.z for v in bm.verts)))
        bm.free(); o.evaluated_get(dg).to_mesh_clear()
    return res


subject_bad, table_bad, clip_bad, sink_bad = [], [], [], []
for f in range(F0, F1 + 1):
    scene.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    cam, shot = cam_at(f)
    present = [n for n in CAST if bpy.data.objects[f"RIG_{n}"].matrix_world.translation.x < 1500]
    if not present:
        continue
    setname, col = set_at(bpy.data.objects[f"RIG_{present[0]}"].matrix_world.translation)
    ground = GROUND.get(setname, 0.0)
    # subject on screen
    ln = line_at(f)
    for n in LINE_SUBJECTS.get(ln, []):
        if n not in present:
            subject_bad.append({"frame": f, "shot": shot, "line": ln, "who": n, "why": "not in the shot"})
            continue
        head = bpy.data.objects[f"{n}_Head"]
        hc = head.matrix_world @ (sum((Vector(c) for c in head.bound_box), Vector()) / 8)
        v = world_to_camera_view(scene, cam, hc)
        if not (0.0 < v.x < 1.0 and 0.0 < v.y < 1.0 and v.z > 0):
            subject_bad.append({"frame": f, "shot": shot, "line": ln, "who": n, "why": "out of frame"})
    # standing inside furniture
    for n in present:
        loc = bpy.data.objects[f"RIG_{n}"].matrix_world.translation
        if loc.z > ground + 0.05:   # seated or mid-hop
            continue
        if setname and not is_free(setname, loc.x, loc.y):
            table_bad.append({"frame": f, "shot": shot, "who": n, "at": [round(loc.x, 2), round(loc.y, 2)]})
    # clipping
    if not setname:
        continue
    if shot not in _env:
        mi = [i for i, m in enumerate(marks) if m.name == shot][0]
        s_end = marks[mi + 1].frame - 1 if mi + 1 < len(marks) else scene.frame_end
        reg = shot_region(marks[mi].frame, s_end, present)
        scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
    else:
        reg = None
    ebvh, owners = env_bvh(shot, col, reg)
    bodies = {n: body_bvh_world(n, dg) for n in present}
    for n, parts in bodies.items():
        seated = bpy.data.objects[f"RIG_{n}"].matrix_world.translation.z > ground + 0.05
        for part, b, zmin in parts:
            hits = b.overlap(ebvh) if ebvh else []
            if hits:
                objs = sorted({owners[j] for _, j in hits})
                kind = "seat contact" if seated and part.endswith("Leg") else "clip"
                clip_bad.append({"frame": f, "shot": shot, "who": n, "part": part, "into": objs[:3], "kind": kind})
            if not seated and part.endswith("Leg") and zmin < ground - 0.03:
                sink_bad.append({"frame": f, "shot": shot, "who": n, "part": part, "below_floor_m": round(ground - zmin, 3)})
    names = list(bodies)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            for pa, ba, _ in bodies[names[i]]:
                for pb, bb, _ in bodies[names[j]]:
                    if ba.overlap(bb):
                        clip_bad.append({"frame": f, "shot": shot, "who": names[i], "part": pa,
                                         "into": [f"{names[j]}_{pb}"], "kind": "clip"})

prev = {}
if os.path.exists(OUT):
    try:
        prev = json.load(open(OUT, encoding="utf-8"))
    except ValueError:
        prev = {}
chunk = {"subject": subject_bad, "table": table_bad, "clip": clip_bad, "sink": sink_bad}
key = f"{F0}-{F1}"
prev[key] = chunk
open(OUT, "w", encoding="utf-8").write(json.dumps(prev, indent=1))
scene.frame_set(1)


def summarize(items, keyf):
    out = {}
    for it in items:
        k = keyf(it)
        out.setdefault(k, [it["frame"], it["frame"]])
        out[k][1] = it["frame"]
    return out


result = {"frames": key,
          "subject": summarize(subject_bad, lambda i: f"{i['shot']} {i['who']} {i['why']}"),
          "table": summarize(table_bad, lambda i: f"{i['shot']} {i['who']}"),
          "clip": summarize([c for c in clip_bad if c["kind"] == "clip"], lambda i: f"{i['shot']} {i['who']}.{i['part']} -> {i['into'][0]}"),
          "seat_contact": len([c for c in clip_bad if c["kind"] == "seat contact"]),
          "sink": summarize(sink_bad, lambda i: f"{i['shot']} {i['who']}.{i['part']}")}
