"""83_char_lights.py — cinematic 3-point light rig per main character, light-linked (and shadow-linked) to that
character only, following the character.

Per character <N>:
  collection LIGHTING_CHAR/LGT_<N>:
    LGT_<N>_Pivot  empty. Child Of -> RIG_<N> bone "Head" (location only = parented, follows walks/sits),
                   Locked Track: +Y toward the scene camera, Z locked -> the rig stays camera-relative on every frame
                   (rim always behind the character, key always on camera-left) through orbits and cuts.
    LGT_<N>_Key    warm soft area, camera-left 45 deg front, ~30 deg up
    LGT_<N>_Fill   cool large area, camera-right, low, ~1:4 to the key
    LGT_<N>_Rim    bright narrow strip behind the character, screen-right (opposite the key), 35-40 deg up
  lights are children of the pivot (Track To the pivot).
  light linking: receiver_collection = blocker_collection = LL_<N> (all meshes under RIG_<N> / CHR_<N>), so each rig
  lights and shadows only its own character; walls behind cannot block the rim.
Globals: CSTAGE = "build" | "remove", CHARS (default the 7 mains), PARAMS overrides.
"""
# BUILD_TAG = v5-83-a
import math

import bpy
from mathutils import Vector

CSTAGE = globals().get("CSTAGE", "build")
MAINS = ["Narrator", "Max", "Mom"]
CHARS = globals().get("CHARS", MAINS)
sc = bpy.context.scene

# position in pivot space: +Y = toward camera, +X = screen-LEFT, Z up (metres, world scale)
BASE = {
    # key: 65 deg off camera-left, 35 deg up, smallish = sculpted falloff across the block faces
    "Key":  dict(pos=(2.00, 0.95, 1.45), power=80.0, size=(0.7, 0.7), shape="SQUARE", color=(1.0, 0.90, 0.78)),
    # fill: near the lens axis and low, only lifts the front faces (bounce does the rest), ~1:6
    "Fill": dict(pos=(-0.60, 2.40, 0.00), power=3.2, size=(2.0, 2.0), shape="SQUARE", color=(0.74, 0.84, 1.0)),
    # rim: behind / screen-right, high -> edge on the visible side face, hair and shoulder tops
    "Rim":  dict(pos=(-1.45, -1.35, 1.55), power=1300.0, size=(0.45, 1.8), shape="RECTANGLE", color=(0.92, 0.96, 1.0)),
}
# per-set look, keyed (CONSTANT) at every shot start from the set the camera is in: gain + colour per light
SETS = {-1000: "volcano", 100: "lavasea", 200: "cave", 300: "rocks", 400: "pearl", 1500: "backyard"}   # Video 5 x-slots
LOOK = globals().get("LOOK", {
    # outside on the volcano: daylight key, blue sky fill, hot orange rim from the crater
    "volcano":  {"Key": (0.55, (1.0, 0.93, 0.84)), "Fill": (1.3, (0.70, 0.82, 1.0)), "Rim": (0.95, (1.0, 0.62, 0.30))},
    # inside the lava: warm orange key, red-hot low fill, bright lava rim
    "lavasea":  {"Key": (0.85, (1.0, 0.66, 0.38)), "Fill": (1.1, (1.0, 0.45, 0.25)), "Rim": (1.15, (1.0, 0.55, 0.20))},
    "cave":     {"Key": (0.80, (1.0, 0.68, 0.40)), "Fill": (1.0, (1.0, 0.48, 0.28)), "Rim": (1.10, (1.0, 0.55, 0.22))},
    # the sinking-rock corridor is darker, lava from below: lower key, stronger rim
    "rocks":    {"Key": (0.65, (1.0, 0.62, 0.34)), "Fill": (1.2, (1.0, 0.42, 0.22)), "Rim": (1.25, (1.0, 0.52, 0.18))},
    # the pearl chamber: golden pearl key, cool-ish fill so the gold reads
    "pearl":    {"Key": (0.85, (1.0, 0.78, 0.45)), "Fill": (0.9, (0.80, 0.70, 0.80)), "Rim": (1.05, (1.0, 0.60, 0.25))},
    # backyard: same as Video 4's football field (daylight)
    "backyard": {"Key": (0.35, (1.0, 0.93, 0.84)), "Fill": (1.4, (0.70, 0.82, 1.0)), "Rim": (0.85, (1.0, 0.90, 0.72))},
})
ENV_EXCLUDE = globals().get("ENV_EXCLUDE", True)     # set lights no longer hit the main characters (their rig does)
# per-character trims: pale / white outfits (Grandma's white hair + lavender) clip under the default key and rim
PARAMS = globals().get("PARAMS", {})


def coll(name, parent=None):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if parent is not None and c.name not in [x.name for x in parent.children]:
        parent.children.link(c)
    return c


def members(name):
    rig = bpy.data.objects[f"RIG_{name}"]
    S = set()
    for o in bpy.data.objects:
        if o.type not in ("MESH", "CURVE", "FONT"):
            continue
        p = o
        while p:
            if p == rig:
                S.add(o); break
            p = p.parent
    c = bpy.data.collections.get(f"CHR_{name}")
    if c:
        S |= {o for o in c.all_objects if o.type in ("MESH", "CURVE", "FONT")}
    return [o for o in S if not o.name.startswith(("Circle", "Cube", "Plane", "Gear"))]   # skip rig widget shapes


def clear():
    top = bpy.data.collections.get("LIGHTING_CHAR")
    if top:
        for c in list(top.children_recursive) + [top]:
            for o in list(c.objects):
                d = o.data
                bpy.data.objects.remove(o, do_unlink=True)
                if d is not None and d.users == 0 and isinstance(d, bpy.types.Light):
                    bpy.data.lights.remove(d)
        for c in list(top.children_recursive):
            bpy.data.collections.remove(c)
        bpy.data.collections.remove(top)
    for o in bpy.data.objects:
        if o.light_linking.receiver_collection and o.light_linking.receiver_collection.name.startswith("LL_ENV"):
            o.light_linking.receiver_collection = None
    for c in [c for c in bpy.data.collections if c.name.startswith("LL_") and not c.name.startswith("LL_SUN")]:
        bpy.data.collections.remove(c)


report = {}
clear()
if CSTAGE == "build":
    top = coll("LIGHTING_CHAR", sc.collection)
    cam = sc.camera
    for n in CHARS:
        rig = bpy.data.objects.get(f"RIG_{n}")
        if rig is None:
            report[n] = "no rig"; continue
        P = {k: dict(v, **PARAMS.get(n, {}).get(k, {})) for k, v in BASE.items()}
        lc = coll(f"LGT_{n}", top)
        ll = bpy.data.collections.new(f"LL_{n}")             # link-only collection (not in the scene tree)
        mem = members(n)
        for o in mem:
            ll.objects.link(o)
        pv = bpy.data.objects.new(f"LGT_{n}_Pivot", None); lc.objects.link(pv)
        pv.empty_display_type = "SPHERE"; pv.empty_display_size = 0.15
        co = pv.constraints.new("CHILD_OF"); co.name = "Parent_Head"; co.target = rig; co.subtarget = "Head"
        co.use_rotation_x = co.use_rotation_y = co.use_rotation_z = False
        co.use_scale_x = co.use_scale_y = co.use_scale_z = False
        co.set_inverse_pending = False; co.inverse_matrix.identity()
        lt = pv.constraints.new("LOCKED_TRACK"); lt.name = "Face_Camera"; lt.target = cam
        lt.track_axis = "TRACK_Y"; lt.lock_axis = "LOCK_Z"
        pv.location = (0, 0, 0.12)                           # aim a little above the neck (face / head top)
        for k, p in P.items():
            ld = bpy.data.lights.new(f"LGT_{n}_{k}", "AREA")
            ld.energy = p["power"]; ld.color = p["color"]; ld.shape = p["shape"]
            ld.size = p["size"][0]
            if p["shape"] == "RECTANGLE":
                ld.size_y = p["size"][1]
            ld.use_shadow = True
            if hasattr(ld, "cycles"):
                ld.cycles.is_caustics_light = False
            lo = bpy.data.objects.new(f"LGT_{n}_{k}", ld); lc.objects.link(lo)
            lo.parent = pv; lo.location = p["pos"]
            tt = lo.constraints.new("TRACK_TO"); tt.target = pv; tt.track_axis = "TRACK_NEGATIVE_Z"; tt.up_axis = "UP_Y"
            lo.visible_camera = False
            lo.light_linking.receiver_collection = ll
            lo.light_linking.blocker_collection = ll
            lo["source"] = "83_char_lights.py"
        report[n] = len(mem)
    # ---- per-shot set look (energy + colour keys, CONSTANT)
    ms = sorted((m.frame, m.name) for m in sc.timeline_markers if m.name.startswith("SH"))
    shot_set = {}
    for i, (f0, nm) in enumerate(ms):
        f1 = ms[i + 1][0] - 1 if i + 1 < len(ms) else sc.frame_end
        sc.frame_set((f0 + f1) // 2)
        x = sc.camera.matrix_world.translation.x
        st = SETS[min(SETS, key=lambda k: abs(k - x))]
        shot_set[nm] = st
        for n in CHARS:
            for k in BASE:
                lo = bpy.data.objects.get(f"LGT_{n}_{k}")
                if not lo:
                    continue
                g_, col = LOOK[st][k]
                base_p = PARAMS.get(n, {}).get(k, {}).get("power", BASE[k]["power"])
                lo.data.energy = base_p * g_; lo.data.keyframe_insert("energy", frame=f0)
                lo.data.color = col; lo.data.keyframe_insert("color", frame=f0)
    for ld in [l for l in bpy.data.lights if l.name.startswith("LGT_") and l.animation_data and l.animation_data.action]:
        a = ld.animation_data.action
        for lay in a.layers:
            for stp in lay.strips:
                for cb in stp.channelbags:
                    for fc in cb.fcurves:
                        for kp in fc.keyframe_points:
                            kp.interpolation = "CONSTANT"
    report["sets"] = shot_set
    # ---- environment lights skip the main characters
    if ENV_EXCLUDE:
        ex = bpy.data.collections.new("LL_ENV_NoMains")
        for n in CHARS:
            llc = bpy.data.collections.get(f"LL_{n}")
            for o in llc.objects:
                if o.name not in ex.objects:
                    ex.objects.link(o)
        for co_ in ex.collection_objects:
            co_.light_linking.link_state = "EXCLUDE"
        envl = [o for o in sc.objects if o.type == "LIGHT" and not o.name.startswith("LGT_")]
        # emissive set meshes (troffers, window views, downlights, signs...) are light sources in Cycles too
        mains = set(ex.objects.keys())

        def emissive(m):
            if not m or not m.node_tree:
                return False
            for nd in m.node_tree.nodes:
                if nd.type == "EMISSION" and nd.outputs[0].is_linked and nd.inputs["Strength"].default_value > 0.05:
                    return True
                if nd.type == "BSDF_PRINCIPLED" and nd.inputs["Emission Strength"].default_value > 0.05 and (
                        nd.inputs["Emission Color"].is_linked or max(nd.inputs["Emission Color"].default_value[:3]) > 0.01):
                    return True
            return False
        emo = [o for o in sc.objects if o.type == "MESH" and o.name not in mains and not o.name.startswith(("PFX_", "FX_", "NAV_"))
               and any(emissive(sl.material) for sl in o.material_slots)]
        envl += emo
        report["emissive_meshes_excluding_mains"] = len(emo)
        for o in envl:
            rc = o.light_linking.receiver_collection
            if rc and not rc.name.startswith("LL_ENV"):
                continue                     # has its own include list (84 per-set suns), mains are not in it
            o.light_linking.receiver_collection = ex
        report["env_lights_excluding_mains"] = len(envl)
sc.frame_set(sc.frame_current)
result = {"stage": CSTAGE, "chars": report}
