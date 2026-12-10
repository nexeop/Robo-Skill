"""84_v5_env_lighting.py - environment pass for Video 5 (same job as Video 4's 84_env_lighting.py). ESTAGE = apply | restore.
- The one global Outdoor_Sun becomes per-set suns (ENV_Sun_VolcanoTop, ENV_Sun_Backyard), light-linked to their own set
  (LL_SUN_<Set>), so no sun leaks into the indoor lava sets through gaps.
- Less flat fill in the lava sets: surface keys / fills turned down (Cycles bounce from the emissive lava does the rest).
- AgX "Medium High Contrast" look.
Originals stored in "v4_orig" props (same keys as Video 4, so one restore works). Run 83_char_lights.py after this."""
# BUILD_TAG = v5-84-a
import math

import bpy
from mathutils import Vector

ESTAGE = globals().get("ESTAGE", "apply")
sc = bpy.context.scene
SUNS = {   # set: (direction the light travels, strength, colour)
    "VolcanoTop": ((0.55, 0.65, -0.52), 4.2, (1.0, 0.92, 0.80)),
    "Backyard":   ((0.45, 0.70, -0.55), 4.0, (1.0, 0.94, 0.84)),
}
GAIN_LIGHTS = {"Outdoor_Sun": 0.0, "LavaSea_SurfaceKey": 0.6, "CaveEntrance_SurfaceKey": 0.6, "SinkingRocks_Fill": 0.6,
               "PearlChamber_CoolFill": 0.7}
LOOK = "AgX - Medium High Contrast"

rep = {}
for o in bpy.data.objects:
    if "v4_orig" in o:
        d = o["v4_orig"]
        if o.type == "LIGHT" and "energy" in d:
            o.data.energy = d["energy"]
        del o["v4_orig"]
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
    for st, (dv, s, col) in SUNS.items():
        setc = bpy.data.collections[f"SET_{st}"]
        rc = bpy.data.collections.new(f"LL_SUN_{st}")
        rc.children.link(setc)
        ld = bpy.data.lights.new(f"ENV_Sun_{st}", "SUN"); ld.energy = s; ld.color = col; ld.angle = math.radians(1.2)
        o = bpy.data.objects.new(f"ENV_Sun_{st}", ld)
        lc = next(c for c in setc.children if c.name.endswith(("_Lights", "_Lighting")))
        lc.objects.link(o)
        o.rotation_euler = (-Vector(dv)).normalized().to_track_quat("Z", "Y").to_euler()
        o.light_linking.receiver_collection = rc
        o["source"] = "84_v5_env_lighting.py"
        rep[st] = lc.name
    sc["v4_orig_look"] = sc.view_settings.look
    try:
        sc.view_settings.look = LOOK
    except TypeError:
        rep["look_error"] = LOOK
result = {"stage": ESTAGE, "suns": rep, "look": sc.view_settings.look}
