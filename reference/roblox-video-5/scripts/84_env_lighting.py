"""84_env_lighting.py — cinematic environment pass for Video 4 (Cycles). ESTAGE = "apply" | "restore".
- Per interior set a SUN through its real windows (ENV_Sun_<Set>), light-linked to that set (+ the kids in the
  classroom) via LL_SUN_<Set>; window view planes stop casting shadows so the sun gets in -> sun patches, contrast.
- Less flat fill: ceiling troffers / fake-bounce ceiling glow / big room areas turned down (Cycles does real bounce).
- AgX "Medium High Contrast" look.
Originals stored in "v4_orig" custom props; restore puts them back. Run 83_char_lights.py after this (it keeps the
suns' own include lists and adds the "no main characters" exclusion to every other set light/emitter)."""
# BUILD_TAG = v4-84-a
import math

import bpy
from mathutils import Vector

ESTAGE = globals().get("ESTAGE", "apply")
sc = bpy.context.scene
SUNS = {   # set: (direction the light travels, strength, colour, extra receiver collections)
    "Classroom":  ((1.0, -0.35, -0.62), 4.0, (1.0, 0.86, 0.68), ["KIDS.001"]),
    "Kitchen":    ((0.75, 0.55, -0.55), 3.2, (1.0, 0.80, 0.58), []),
    "LivingRoom": ((0.55, -0.70, -0.55), 3.4, (1.0, 0.85, 0.66), []),
}
GAIN_LIGHTS = {"Classroom_Area1": 0.55, "Classroom_Area2": 0.55, "Classroom_Fill": 0.6, "Kitchen_Area1": 0.7,
               "Living_Area1": 0.6, "Living_Area2": 0.6, "Living_Area1.001": 0.6, "Mall_Area1": 0.7, "Mall_Area2": 0.7,
               "Mall_Fill": 0.6, "LivingRoom_Fill": 0.6}
MAT_EMIT = {"CEIL_TrofferDiffuser": 4.0, "CEIL_Tiles_Classroom": 0.03, "CEIL_Tiles_Mall": 0.04, "M_Ceiling": 0.10,
            "ENV_K_Ceiling": 0.03, "ENV_Liv_ceiling": 0.03, "CEIL_Cornice": 0.03}
NO_SHADOW = ["Classroom_Window0", "Classroom_Window1", "Kitchen_Window0", "Kitchen_Window1", "LivingRoom_Window0",
             "LivingRoom_Window1"]
LOOK = "AgX - Medium High Contrast"


def emit_socket(m):
    for n in m.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            return n.inputs["Emission Strength"]
        if n.type == "EMISSION":
            return n.inputs["Strength"]


rep = {}
# ---------- restore (also the first half of apply: always start from the originals)
for o in bpy.data.objects:
    if "v4_orig" in o:
        d = o["v4_orig"]
        if o.type == "LIGHT" and "energy" in d:
            o.data.energy = d["energy"]
        if "shadow" in d:
            o.visible_shadow = bool(d["shadow"])
        del o["v4_orig"]
for m in bpy.data.materials:
    if "v4_orig_emit" in m:
        emit_socket(m).default_value = m["v4_orig_emit"]; del m["v4_orig_emit"]
for o in [o for o in bpy.data.objects if o.name.startswith("ENV_Sun_")]:
    d = o.data; bpy.data.objects.remove(o, do_unlink=True); bpy.data.lights.remove(d)
for c in [c for c in bpy.data.collections if c.name.startswith("LL_SUN_")]:
    bpy.data.collections.remove(c)
if "v4_orig_look" in sc:
    sc.view_settings.look = sc["v4_orig_look"]; del sc["v4_orig_look"]

if ESTAGE == "apply":
    for nm, g in GAIN_LIGHTS.items():
        o = bpy.data.objects.get(nm)
        if o:
            o["v4_orig"] = {"energy": o.data.energy}; o.data.energy *= g
    for mn, v in MAT_EMIT.items():
        m = bpy.data.materials.get(mn)
        if m and emit_socket(m):
            m["v4_orig_emit"] = emit_socket(m).default_value; emit_socket(m).default_value = v
    for nm in NO_SHADOW:
        o = bpy.data.objects.get(nm)
        if o:
            o["v4_orig"] = {"shadow": int(o.visible_shadow)}; o.visible_shadow = False
    for st, (dv, s, col, extra) in SUNS.items():
        setc = bpy.data.collections[f"SET_{st}"]
        rc = bpy.data.collections.new(f"LL_SUN_{st}")
        rc.children.link(setc)
        for e in extra:
            if bpy.data.collections.get(e):
                rc.children.link(bpy.data.collections[e])
        ld = bpy.data.lights.new(f"ENV_Sun_{st}", "SUN"); ld.energy = s; ld.color = col; ld.angle = math.radians(1.2)
        o = bpy.data.objects.new(f"ENV_Sun_{st}", ld)
        lc = next(c for c in setc.children if c.name.endswith(("_Lights", "_Lighting")))
        lc.objects.link(o)
        o.rotation_euler = (-Vector(dv)).normalized().to_track_quat("Z", "Y").to_euler()   # sun shines along -Z
        o.light_linking.receiver_collection = rc
        o["source"] = "84_env_lighting.py"
        rep[st] = lc.name
    sc["v4_orig_look"] = sc.view_settings.look
    try:
        sc.view_settings.look = LOOK
    except TypeError:
        rep["look_error"] = LOOK
result = {"stage": ESTAGE, "suns": rep, "look": sc.view_settings.look}
