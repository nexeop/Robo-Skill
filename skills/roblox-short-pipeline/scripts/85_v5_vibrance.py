"""85_v5_vibrance.py - kids-friendly vibrant pass for Video 5 (user: "too dark, not vibrant").
Brighter + more saturated everywhere, re-runnable (originals in "vib_orig" props; VSTAGE = apply | restore):
look AgX Punchy + exposure, higher ambient for the indoor sets, stronger set lights and lava glow, coloured rock tints
(maroon/purple cave rock against the orange lava), saturated sky / grass / houses, bright creatures, and the character
light rig re-run (83) with stronger keys and cyan rims in the lava sets."""
# BUILD_TAG = v5-85-d
import bpy

VSTAGE = globals().get("VSTAGE", "apply")
sc = bpy.context.scene
rep = {}


def keep(idb, key, val):
    d = dict(idb.get("vib_orig", {}))
    if key not in d:
        d[key] = val
    idb["vib_orig"] = d


def orig(idb, key, cur):
    return idb.get("vib_orig", {}).get(key, cur)


def bsdf(m):
    return next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m and m.node_tree else None


# ---------------- look
keep(sc, "look", sc.view_settings.look); keep(sc, "exposure", sc.view_settings.exposure)
if VSTAGE == "apply":
    # Khronos PBR Neutral keeps bright colours saturated (AgX washed the lava out to salmon)
    keep(sc, "view_transform", sc.view_settings.view_transform)
    try:
        sc.view_settings.view_transform = "Khronos PBR Neutral"; sc.view_settings.look = "None"
    except TypeError:
        sc.view_settings.look = "AgX - Punchy"
    sc.view_settings.exposure = 0.0
else:
    sc.view_settings.view_transform = orig(sc, "view_transform", "AgX")
    sc.view_settings.look = orig(sc, "look", sc.view_settings.look); sc.view_settings.exposure = orig(sc, "exposure", 0.0)

# ---------------- world: saturated sky for the camera, much more ambient for the indoor sets
w = sc.world
bgs = [n for n in w.node_tree.nodes if n.type == "BACKGROUND"]
mix = next(n for n in w.node_tree.nodes if n.type == "MIX_SHADER")
amb = next(n for n in bgs if mix.inputs[1].links and mix.inputs[1].links[0].from_node == n)
sky = next(n for n in bgs if n is not amb)
for nd, tag in ((amb, "amb"), (sky, "sky")):
    keep(w, tag + "_col", list(nd.inputs["Color"].default_value)); keep(w, tag + "_str", nd.inputs["Strength"].default_value)
if VSTAGE == "apply":
    sky.inputs["Color"].default_value = (0.18, 0.48, 1.0, 1); sky.inputs["Strength"].default_value = 1.35
    amb.inputs["Color"].default_value = (1.0, 0.62, 0.45, 1); amb.inputs["Strength"].default_value = 0.28
else:
    for nd, tag in ((amb, "amb"), (sky, "sky")):
        nd.inputs["Color"].default_value = orig(w, tag + "_col", None); nd.inputs["Strength"].default_value = orig(w, tag + "_str", 1)

# ---------------- set lights per set (not the character rig, not the suns' own direction)
GAIN = {"LavaSea": 1.6, "CaveEntrance": 1.6, "SinkingRocks": 2.0, "PearlChamber": 1.9, "VolcanoTop": 1.4, "Backyard": 1.2}
n_l = 0
for st, g in GAIN.items():
    c = bpy.data.collections.get(f"SET_{st}")
    for o in [o for o in c.all_objects if o.type == "LIGHT"]:
        keep(o, "energy", o.data.energy)
        o.data.energy = orig(o, "energy", o.data.energy) * (g if VSTAGE == "apply" else 1.0)
        n_l += 1
rep["set_lights"] = n_l

# ---------------- materials
TINT = {   # PBR multiply tints (pbr_world's Mix node): saturated, brighter
    "V5P_Rock": (1.3, 0.5, 0.45), "V5P_RockDark": (0.8, 0.32, 1.1), "V5P_StoneFace": (1.25, 0.95, 0.70),
    "V5P_Ash": (0.95, 0.62, 0.50), "V5P_VolcanoRock": (1.15, 0.72, 0.58), "V5P_LavaCrust": (0.7, 0.3, 0.9),
    "V5P_Grass": (0.55, 1.35, 0.35), "V5P_Plaster": (0.75, 0.95, 1.25),
}
CRACK = {"V5P_VolcanoRock": 6.0, "V5P_LavaCrust": 4.5}
EMIT = {"V5_Lava": 2.4, "V5_LavaBright": 7.0, "V5_FishFin": 4.0, "V5_Flame": 6.0, "V5_GlowEye": 14.0, "V5_Ember": 10.0,
        "V5_BatWing": 2.2, "V5_MallSign": 5.0, "V5_FirePearl": 9.0, "V5_Window": 0.6}
BASE = {"V5_FishSkin": (1.0, 0.55, 0.05), "V5_OctoSkin": (1.0, 0.12, 0.35), "V5_OctoSpot": (1.0, 0.85, 0.2),
        "V5_BatBody": (0.35, 0.08, 0.55), "V5_TrampPad": (0.0, 0.55, 1.0), "V5_Roof": (0.95, 0.15, 0.12),
        "V5_ChipsBag": (1.0, 0.85, 0.0)}
HOUSES = [(1.0, 0.55, 0.7), (0.35, 0.75, 1.0), (1.0, 0.85, 0.25), (0.45, 0.95, 0.5), (0.95, 0.5, 0.25), (0.7, 0.5, 1.0)]
for mn, t in TINT.items():
    m = bpy.data.materials.get(mn)
    mx = next((n for n in m.node_tree.nodes if n.type == "MIX" and n.data_type == "RGBA" and n.blend_type == "MULTIPLY"), None) if m else None
    if mx:
        keep(m, "tint", list(mx.inputs[7].default_value))
        mx.inputs[7].default_value = (*t, 1) if VSTAGE == "apply" else orig(m, "tint", None)
for mn, es in CRACK.items():
    m = bpy.data.materials.get(mn)
    b = bsdf(m)
    if not b or not b.inputs["Emission Strength"].is_linked:
        continue
    mul = b.inputs["Emission Strength"].links[0].from_node
    keep(m, "crack", mul.inputs[1].default_value)
    mul.inputs[1].default_value = es if VSTAGE == "apply" else orig(m, "crack", 2.0)
for mn, es in EMIT.items():
    b = bsdf(bpy.data.materials.get(mn))
    if b:
        m = bpy.data.materials[mn]; keep(m, "emit", b.inputs["Emission Strength"].default_value)
        b.inputs["Emission Strength"].default_value = es if VSTAGE == "apply" else orig(m, "emit", 0.0)
for mn, col in list(BASE.items()) + [(f"V5_House_{i}", c) for i, c in enumerate(HOUSES)]:
    m = bpy.data.materials.get(mn); b = bsdf(m)
    if b and not b.inputs["Base Color"].is_linked:
        keep(m, "base", list(b.inputs["Base Color"].default_value))
        b.inputs["Base Color"].default_value = (*col, 1) if VSTAGE == "apply" else orig(m, "base", None)
        m.diffuse_color = b.inputs["Base Color"].default_value
fog = bpy.data.materials.get("V5_LavaFog")
if fog:
    v = next(n for n in fog.node_tree.nodes if n.type == "PRINCIPLED_VOLUME")
    keep(fog, "fog_em", v.inputs["Emission Strength"].default_value); keep(fog, "fog_col", list(v.inputs["Emission Color"].default_value))
    if VSTAGE == "apply":
        v.inputs["Emission Strength"].default_value = 0.012; v.inputs["Emission Color"].default_value = (1.0, 0.35, 0.1, 1)
    else:
        v.inputs["Emission Strength"].default_value = orig(fog, "fog_em", 0.008)


# ---------------- colour variety in the lava sets: glowing crystals, magenta/purple accent glow, yellower lava
import math
import random

import bmesh
from mathutils import Vector

for o in [o for o in bpy.data.objects if o.name.startswith("V5_Crystal_")]:
    bpy.data.objects.remove(o, do_unlink=True)
for m in [m for m in bpy.data.materials if m.name.startswith("V5_CrystalMat_")]:
    bpy.data.materials.remove(m)
CRY_COL = [(0.1, 0.9, 1.0), (0.65, 0.2, 1.0), (1.0, 0.2, 0.75), (0.3, 1.0, 0.45)]
lava_m = bpy.data.materials.get("V5_Lava")
ramp = next((n for n in lava_m.node_tree.nodes if n.type == "VALTORGB"), None) if lava_m else None
if ramp:
    els = sorted(ramp.color_ramp.elements, key=lambda e: e.position)
    keep(lava_m, "ramp", [list(e.color) for e in els])
for st in ("LavaSea", "CaveEntrance", "SinkingRocks", "PearlChamber"):
    for i, o in enumerate(sorted([o for o in bpy.data.collections[f"SET_{st}"].all_objects if o.type == "LIGHT" and "Glow" in o.name],
                                 key=lambda o: o.name)):
        keep(o, "color", list(o.data.color))
        o.data.color = ((0.85, 0.3, 1.0) if i % 2 else (1.0, 0.45, 0.15)) if VSTAGE == "apply" else orig(o, "color", o.data.color)
if VSTAGE == "apply":
    if ramp:
        els[0].color = (0.25, 0.0, 0.02, 1); els[-1].color = (1.0, 0.85, 0.1, 1)
        for e in els[1:-1]:
            e.color = (1.0, 0.25, 0.0, 1)
    mats = []
    for k, c in enumerate(CRY_COL):
        m = bpy.data.materials.new(f"V5_CrystalMat_{k}")
        b = bsdf(m)
        b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = 0.15
        b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = 3.0
        m.diffuse_color = (*c, 1); mats.append(m)

    def crystal(name, col, loc, h, tilt, rz, m):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=h * 0.22, radius2=0.0, depth=h)
        bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m)
        o = bpy.data.objects.new(name, me); col.objects.link(o)
        o.location = loc; o.rotation_euler = (tilt, 0, rz); o["v5prop"] = "crystal"
        return o

    def cluster(tag, col, base, rnd, n=4):
        m = mats[rnd.randrange(len(mats))]
        for j in range(n):
            off = Vector((rnd.uniform(-0.35, 0.35), rnd.uniform(-0.35, 0.35), 0))
            crystal(f"V5_Crystal_{tag}_{j}", col, base + off, rnd.uniform(0.5, 1.4), rnd.uniform(-0.45, 0.45),
                    rnd.uniform(0, 6.28), m)

    rnd = random.Random(85); nc = 0
    spots = {
        "LavaSea": [Vector((100 + 13.8 * math.cos(a), 13.8 * math.sin(a), 0.0)) for a in [i * 0.52 for i in range(12)]],
        "CaveEntrance": [Vector((200 + x, 9.2, 0.0)) for x in (-15, -11, -7, 5, 9, 13)] +
                        [Vector((200 + sx * 23.5, y, 0.0)) for sx in (-1, 1) for y in (-14, -4, 6)],
        "SinkingRocks": [Vector((300 + sx * 5.6, y, 1.2)) for sx in (-1, 1) for y in (-16.5, 14.5, 18.5, 22.5)],
        "PearlChamber": [Vector((400 + 8.6 * math.cos(a), 8.6 * math.sin(a), 0.0)) for a in [i * 0.63 + 0.2 for i in range(10)]],
    }
    for st, pts in spots.items():
        col = bpy.data.collections[f"V5_{st}"]
        for i, b in enumerate(pts):
            cluster(f"{st}_{i:02d}", col, b, rnd); nc += 1
    rep["crystal_clusters"] = nc
elif ramp:
    for e, c in zip(els, orig(lava_m, "ramp", [list(e.color) for e in els])):
        e.color = c

# ---------------- character light rig: stronger key, cyan rims against the orange lava (re-run 83 with this LOOK)
LOOK = {
    "volcano":  {"Key": (0.8, (1.0, 0.93, 0.84)), "Fill": (1.6, (0.62, 0.80, 1.0)), "Rim": (1.2, (1.0, 0.62, 0.30))},
    "lavasea":  {"Key": (1.3, (1.0, 0.78, 0.50)), "Fill": (1.6, (1.0, 0.55, 0.70)), "Rim": (1.5, (0.35, 0.90, 1.0))},
    "cave":     {"Key": (1.3, (1.0, 0.80, 0.52)), "Fill": (1.5, (0.95, 0.55, 0.85)), "Rim": (1.5, (0.35, 0.90, 1.0))},
    "rocks":    {"Key": (1.2, (1.0, 0.76, 0.48)), "Fill": (1.7, (0.90, 0.50, 0.90)), "Rim": (1.6, (0.35, 0.90, 1.0))},
    "pearl":    {"Key": (1.3, (1.0, 0.85, 0.50)), "Fill": (1.3, (0.75, 0.70, 1.0)), "Rim": (1.4, (0.40, 0.95, 1.0))},
    "backyard": {"Key": (0.6, (1.0, 0.93, 0.84)), "Fill": (1.8, (0.62, 0.80, 1.0)), "Rim": (1.1, (1.0, 0.85, 0.55))},
}
if VSTAGE == "apply":
    g = {"__name__": "__main__", "LOOK": LOOK}
    p = r"D:\Nexe\Roblox Video 5\08_short\scripts\83_char_lights.py"
    exec(compile(open(p, encoding="utf-8").read(), p, "exec"), g)
    rep["char_rig"] = list(g["result"]["chars"].keys())[:3]
bpy.ops.wm.save_mainfile()
result = rep
