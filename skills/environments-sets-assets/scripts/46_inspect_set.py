"""Inspect a set before dressing: objects (bbox, materials, faces), cameras per shot, characters' spots.
Global SET. Returns a compact dict. Skips objects smaller than MIN (m) unless named Wall/Window/Floor."""
import json

import bpy
from mathutils import Vector

SET = globals()["SET"]
MIN = globals().get("MIN", 0.25)
col = bpy.data.collections[f"SET_{SET}"]
b = json.load(open(bpy.path.abspath("//build.json"), encoding="utf-8"))
sc = bpy.context.scene
cur = sc.frame_current
objs = []
for o in col.all_objects:
    if o.type != "MESH" or any(c.name.endswith("_Env") or "_Env_" in c.name for c in o.users_collection):
        continue
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = [min(c[i] for c in cs) for i in range(3)]; hi = [max(c[i] for c in cs) for i in range(3)]
    size = max(h - l for l, h in zip(lo, hi))
    if size < MIN and not any(w in o.name for w in ("Wall", "Window", "Floor", "Ceiling")):
        continue
    objs.append(f"{o.name}|{','.join(s.material.name for s in o.material_slots if s.material)[:60]}|"
                f"{[round(v, 2) for v in lo]}|{[round(v, 2) for v in hi]}|{len(o.data.polygons)}")
cam = bpy.data.objects["Dolly_Camera"]
cams = {}
for k, v in sorted(b["shots"].items()):
    if v["set"] != SET:
        continue
    f0, f1 = v["frames"]
    row = []
    for f in (f0, (f0 + f1) // 2, f1):
        sc.frame_set(f)
        mw = cam.matrix_world
        fwd = -(mw.to_3x3().col[2])
        row.append([f, [round(x, 2) for x in mw.translation], [round(x, 2) for x in fwd], round(cam.data.lens, 1)])
    cams[k] = row
chars = {}
for rig in [o for o in bpy.data.objects if o.name.startswith("RIG_") and o.type == "ARMATURE"]:
    pts = []
    for k, v in b["shots"].items():
        if v["set"] != SET:
            continue
        sc.frame_set((v["frames"][0] + v["frames"][1]) // 2)
        p = rig.matrix_world.translation
        if col.get("bounds") and col["bounds"][0] - 1 < p.x < col["bounds"][2] + 1 and col["bounds"][1] - 1 < p.y < col["bounds"][3] + 1:
            pts.append([k, round(p.x, 2), round(p.y, 2)])
    if pts:
        chars[rig.name[4:]] = pts
sc.frame_set(cur)
result = {"bounds": list(col.get("bounds", [])), "n": len(objs), "objs": objs[:160], "cams": cams, "chars": chars}
