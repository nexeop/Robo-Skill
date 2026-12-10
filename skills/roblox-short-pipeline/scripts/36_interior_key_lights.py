"""Per-shot key / rim / fill for the indoor sets: direction and visible shadows in every shot.

A fixed key cannot work for every camera direction (the rig camera looks a different way each shot),
and a low window key throws the characters' shadows out of the narrow 9:16 frame. So, like a film crew
re-setting lights for each set-up, each indoor room gets three lights that are re-placed per shot
(keys only on the cut frames, CONSTANT, the same way the camera rig jumps):

  KEY  0.5 m panel, 45 deg to camera-left (camera-right if that side is blocked), 50 deg up, about
       2.6 m from the main character -> modelling on the face and a soft-edged shadow on the floor next
       to and behind the character, inside the frame. ~6 W/m2 at the character.
  RIM  1 m warm panel high behind the character (opposite the camera) -> separates head and shoulders
       from the background. ~2 W/m2.
  FILL 2 x 2 m soft panel just above and behind the camera -> lifts the shadow side. ~1 W/m2.

"Main character" = the point the camera rig aims at in the middle of the shot.
Power from distance: P = E * pi * d^2. Lights are hidden from the camera.
The rooms' original ceiling panels are dimmed to AMBIENT_SCALE (originals kept in ["orig_energy"]).
Each room's lights live in "<Room>_KeyLights" inside its SET_ collection, rebuilt on every run.
"""
import json
import math

import bpy
from mathutils import Vector

scene = bpy.context.scene
BUILD = bpy.path.abspath("//build.json")
ROOMS = {"Kitchen": 3.0, "Classroom": 3.2, "Mall": 6.0, "LivingRoom": 2.8}       # ceiling heights
KEY_E, RIM_E, FILL_E = 2.6, 1.0, 0.35    # W/m2 at the character; ~4:1 key to fill
KEY_SPREAD, RIM_SPREAD = 75.0, 70.0      # narrower beams: crisper shadows, no bright patches on the ceiling
# The rooms' original big soft ceiling panels flattened everything (they filled in every shadow).
# They are turned down to this share of their original power; the original is stored on each light
# as ["orig_energy"], so AMBIENT_SCALE = 1.0 puts them back exactly.
AMBIENT_SCALE = 0.2
AMBIENT = ["Kitchen_Area1", "Kitchen_Area2", "Classroom_Area1", "Classroom_Area2",
           "Mall_Area1", "Mall_Area2", "Living_Area1", "Living_Area2"]
KEY_DIST, KEY_ELEV, KEY_SIDE_DEG = 2.6, 50.0, 45.0
KEY_K, RIM_K, FILL_K = 4800, 3600, 5200

rig = bpy.data.objects["Dolly_Rig"]
cam = bpy.data.objects["Dolly_Camera"]
shots = json.load(open(BUILD, encoding="utf-8"))["shots"]


def bounds(room):
    c = bpy.data.collections[f"SET_{room}"]
    return c["bounds"] if "bounds" in c else None


def inside(room, p, margin=0.35):
    b = bounds(room)
    return b is None or (b[0] + margin < p.x < b[2] - margin and b[1] + margin < p.y < b[3] - margin)


def clear(a, b):
    """Nothing but characters/props between two points (and the light is not inside furniture)."""
    dg = bpy.context.evaluated_depsgraph_get()
    d = b - a
    hit, loc, n, i, obj, m = scene.ray_cast(dg, a, d.normalized(), distance=d.length - 0.05)
    if hit and obj is not None and not (obj.type == "MESH" and (obj.name.split("_")[0] in
            {"Narrator", "LittleBrother", "Mom", "Max", "Teacher", "Coach", "MallMan", "Grandma"}
            or obj.name.startswith("PROP_"))):
        return False
    for dv in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1)):
        if scene.ray_cast(dg, b, Vector(dv), distance=0.15)[0]:
            return False
    return True


def rotz(v, deg):
    a = math.radians(deg)
    return Vector((v.x * math.cos(a) - v.y * math.sin(a), v.x * math.sin(a) + v.y * math.cos(a), 0))


def make(col, name, size, kelvin, spread=180.0):
    ld = bpy.data.lights.new(name, "AREA")
    ld.spread = math.radians(spread)
    if isinstance(size, tuple):
        ld.shape, ld.size, ld.size_y = "RECTANGLE", size[0], size[1]
    else:
        ld.shape, ld.size = "SQUARE", size
    ld.use_temperature, ld.temperature, ld.color = True, kelvin, (1, 1, 1)
    o = bpy.data.objects.new(name, ld)
    col.objects.link(o)
    o.visible_camera = False
    return o


def key_at(o, f, pos, target, irr):
    o.location = pos
    o.rotation_euler = (target - pos).to_track_quat("-Z", "Y").to_euler()
    o.data.energy = irr * math.pi * (target - pos).length_squared
    o.keyframe_insert("location", frame=f)
    o.keyframe_insert("rotation_euler", frame=f)
    o.data.keyframe_insert("energy", frame=f)


def fcurves(idb):
    ad = idb.animation_data
    act = ad.action if ad else None
    out = []
    if act is None:
        return out
    if hasattr(act, "layers") and len(act.layers):
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out += list(cb.fcurves)
        return out
    return list(act.fcurves)


report = {"ambient_panels": {}}
for n in AMBIENT:
    o = bpy.data.objects.get(n)
    if o is not None:
        if "orig_energy" not in o:
            o["orig_energy"] = o.data.energy
        o.data.energy = o["orig_energy"] * AMBIENT_SCALE
        report["ambient_panels"][n] = (round(o["orig_energy"], 1), round(o.data.energy, 1))
for room, ceil in ROOMS.items():
    setc = bpy.data.collections[f"SET_{room}"]
    cname = f"{room}_KeyLights"
    col = bpy.data.collections.get(cname)
    if col is None:
        col = bpy.data.collections.new(cname)
        setc.children.link(col)
    for o in list(col.objects):
        ld = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if ld and ld.users == 0:
            bpy.data.lights.remove(ld)
    key = make(col, f"{room}_Key", 0.5, KEY_K, KEY_SPREAD)
    rim = make(col, f"{room}_Rim", 1.0, RIM_K, RIM_SPREAD)
    fill = make(col, f"{room}_Fill", (2.0, 2.0), FILL_K)
    report[room] = {}
    for sid in sorted(k for k, v in shots.items() if v.get("set") == room):
        f0, f1 = shots[sid]["frames"]
        mid = (f0 + f1) // 2
        scene.frame_set(mid)
        S = rig.matrix_world @ rig.pose.bones["Aim"].head          # what the camera is aimed at
        P = cam.matrix_world.translation.copy()
        v = Vector((P.x - S.x, P.y - S.y, 0)).normalized()        # from the character towards the camera
        h = KEY_DIST * math.cos(math.radians(KEY_ELEV))
        z = min(S.z + KEY_DIST * math.sin(math.radians(KEY_ELEV)), ceil - 0.5)
        kpos, side = None, None
        for deg, label in ((KEY_SIDE_DEG, "camera-left"), (-KEY_SIDE_DEG, "camera-right"),
                           (KEY_SIDE_DEG + 20, "camera-left wide"), (-KEY_SIDE_DEG - 20, "camera-right wide"),
                           (0, "over the camera")):
            for hh in (h, h * 0.75, h * 0.5):
                p = S + rotz(v, deg) * hh
                p.z = z
                if inside(room, p) and clear(S, p):
                    kpos, side = p, label
                    break
            if kpos:
                break
        if kpos is None:
            kpos, side = S + Vector((0, 0, ceil - 0.25 - S.z)), "overhead (fallback)"
        rpos = S - v * 1.6
        rpos.z = min(S.z + 1.3, ceil - 0.6)
        if not (inside(room, rpos) and clear(S, rpos)):
            rpos = S - v * 0.8; rpos.z = min(S.z + 1.4, ceil - 0.6)
        fpos = P + v * 0.4
        fpos.z = min(P.z + 0.7, ceil - 0.3)
        if not inside(room, fpos, 0.2):
            fpos = P.copy(); fpos.z = min(P.z + 0.7, ceil - 0.3)
        key_at(key, f0, kpos, S, KEY_E)
        key_at(rim, f0, rpos, S, RIM_E)
        key_at(fill, f0, fpos, S, FILL_E)
        report[room][sid] = {"key": side, "key_W": round(key.data.energy), "key_pos": [round(c, 2) for c in kpos]}
    for o in (key, rim, fill):                 # jump on the cut frames only
        for idb in (o, o.data):
            for fc in fcurves(idb):
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"

scene.frame_set(1)
result = report
