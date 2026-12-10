"""Story objects (Video 5), keyed after 24_animate.py - same role as 24c_v4_story.py.

Lava fish school (shot 4), chips toss + octopus catch/slide (10), stepping rocks sinking behind Buzz and the lava
rising (11-12), flame bats out of the dark and screamed into the ceiling (13-14), fire pearl taken / plugged into the
crack (16-19), ceiling crack opening and widening, lava pour, falling rock chunks (16-19), back door (22), Buzz
turning orange (from the burp, shot 20, onward: Mix RGBA before Base Color on his own materials).
Visibility = root scale keys (CONSTANT), never hide flags (character-animation skill). Re-runnable.
"""
# BUILD_TAG = v5-24c-k
import math
import random

import bpy
from mathutils import Vector

exec(open(r"D:\Nexe\Roblox Video 5\08_short\scripts\v4_timing.py", encoding="utf-8").read())
scene = bpy.context.scene
OB = bpy.data.objects
log = {}


def fcs(idb):
    ad = idb.animation_data
    if not ad or not ad.action:
        return []
    a = ad.action
    if hasattr(a, "layers") and len(a.layers):
        return [fc for l in a.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves]
    return list(a.fcurves)


def reset(o):
    o.animation_data_clear()


def key(o, path, frame, value=None, interp=None):
    if value is not None:
        setattr(o, path, value)
    o.keyframe_insert(path, frame=frame)
    if interp:
        for fc in fcs(o):
            if fc.data_path == path:
                for kp in fc.keyframe_points:
                    if abs(kp.co.x - frame) < 0.5:
                        kp.interpolation = interp


def show(o, f_on, f_off=None, base=None):
    """Root-scale visibility: 0 before f_on, base from f_on, 0 again from f_off."""
    base = base or tuple(o.scale) if max(o.scale) > 0 else (1, 1, 1)
    key(o, "scale", 1, (0, 0, 0), "CONSTANT")
    key(o, "scale", f_on, base, "CONSTANT")
    if f_off:
        key(o, "scale", f_off, (0, 0, 0), "CONSTANT")


def fz(spec):
    return F(T(spec))


# ------------------------------------------------------------------ 4: lava fish shoot past (left -> right)
fish = sorted([o for o in OB if o.get("v5prop") == "lava_fish"], key=lambda o: o.name)
t0, t1 = T("L4") + 0.2, T("w4:screaming") + 1.2
for i, o in enumerate(fish):
    reset(o)
    rnd = random.Random(40 + i)
    home = Vector(o.location)
    if "home" not in o:
        o["home"] = list(home)
    home = Vector(o["home"])
    ts = t0 + (t1 - t0 - 1.6) * rnd.random()
    dur = rnd.uniform(1.1, 1.7)
    y, z = home.y + rnd.uniform(-2, 2), home.z + rnd.uniform(-1.5, 0.5)
    pa, pb = Vector((86.0, y, z)), Vector((114.0, y - 1.0, z - 0.4))
    key(o, "location", 1, pa, "CONSTANT")
    key(o, "location", F(ts), pa, "LINEAR")
    for k in range(1, 5):
        u = k / 5
        key(o, "location", F(ts + dur * u), pa.lerp(pb, u) + Vector((0, 0, 0.25 * math.sin(6 * u + i))), "LINEAR")
    key(o, "location", F(ts + dur), pb, "CONSTANT")
log["fish"] = len(fish)

# ------------------------------------------------------------------ 10: chips toss, octopus catches and slides away
bag, octo, prop = OB["V5_ChipsBag"], OB["V5_LavaOctopus"], OB.get("PROP_Chips")
reset(bag); reset(octo)
f_toss, f_catch, f_slid, f_way = fz("w10:tossed+0.05"), fz("w10:caught"), fz("w10:slid"), fz("w10:way+0.3")
scene.frame_set(f_toss - 1)
start = prop.matrix_world.translation.copy() if prop else Vector((200.9, 2.8, 1.2))
catch = Vector((200.0, 4.95, 2.55))   # chest height, inside the hugging arms
show(bag, f_toss)
bag.rotation_euler = (0, 0, 0)
key(bag, "location", f_toss, start, "LINEAR")
for k in range(1, 4):
    u = k / 4
    key(bag, "location", f_toss + round((f_catch - f_toss) * u), start.lerp(catch, u) + Vector((0, 0, 1.4 * math.sin(math.pi * u))), "LINEAR")
key(bag, "location", f_catch, catch, "CONSTANT")
key(bag, "rotation_euler", f_toss, (0, 0, 0)); key(bag, "rotation_euler", f_catch, (2.5, 0.4, 1.2), "CONSTANT")
slide = Vector((4.6, 0.6, 0))
OCTO_HOME = Vector((200.0, 6.6, 0.0))           # guarding the door (re-runs used to add the slide again every time)
octo.location = OCTO_HOME
key(octo, "location", 1, OCTO_HOME, "CONSTANT")
key(octo, "location", f_slid, OCTO_HOME)
key(octo, "location", f_way, OCTO_HOME + slide)
key(bag, "location", f_slid, catch); key(bag, "location", f_way, catch + slide)
log["chips"] = (f_toss, f_catch, f_way)

# ------------------------------------------------------------------ 9-10: the octopus acts the VO
#  L9  guarding / arms crossed: breathing idle, leans in + scowls on "guarding", squeezes its crossed arms on "crossed"
#  L10 tossed: eyes follow the bag, the top arms open wide (anticipation) | caught: arms hug the bag, angry -> happy,
#      happy bounce | slid: slides away holding the bag with a wobble
def part(nm):
    o = OB[f"V5_LavaOctopus_{nm}"]
    if "rest" not in o:
        o["rest"] = {"loc": list(o.location), "rot": list(o.rotation_euler), "scl": list(o.scale)}
    o.animation_data_clear()
    o.location, o.rotation_euler, o.scale = o["rest"]["loc"], o["rest"]["rot"], o["rest"]["scl"]
    return o


def rest(o, k):
    return Vector(o["rest"][k])


fa, fz_ = fz("L9"), fz("E10")
f_guard, f_cross = fz("w9:guarding"), fz("w9:crossed")
mantle = part("Mantle")
for f in range(fa, fz_ + 1, 15):                           # breathing
    s_ = 1.0 + 0.04 * math.sin((f - fa) / 15 * math.pi)
    mantle.scale = (rest(mantle, "scl").x * (2 - s_) ** 0.5, rest(mantle, "scl").y, rest(mantle, "scl").z * s_)
    mantle.keyframe_insert("scale", frame=f)
for f, rx in ((fa, 0.0), (f_guard - 4, 0.0), (f_guard + 4, -0.16), (f_guard + 30, -0.08), (f_toss - 8, -0.08),
              (f_toss, 0.04), (f_catch + 3, 0.12), (f_catch + 9, -0.04), (f_catch + 15, 0.0)):
    mantle.rotation_euler.x = rest(mantle, "rot").x + rx; mantle.keyframe_insert("rotation_euler", index=0, frame=f)
key(mantle, "scale", f_catch + 2, tuple(rest(mantle, "scl") * 1.12))     # happy "yum" bounce
key(mantle, "scale", f_catch + 8, tuple(rest(mantle, "scl") * 0.96))
key(mantle, "scale", f_catch + 14, tuple(rest(mantle, "scl")))
for k in range(4):                                         # floor arms sway (never frozen)
    o = part(f"FloorArm{k}")
    for f in range(fa, fz_ + 1, 18):
        o.rotation_euler.z = rest(o, "rot").z + 0.09 * math.sin((f - fa) / 18 * 1.7 + k)
        o.keyframe_insert("rotation_euler", index=2, frame=f)
brows = [part("BrowL"), part("BrowR")]
for sx, b in zip((-1, 1), brows):                          # scowl, then happy (brows flip up-out)
    r0, l0 = rest(b, "rot"), rest(b, "loc")
    for f, ry, dz in ((fa, 0.0, 0.0), (f_guard, 0.0, 0.0), (f_guard + 5, -sx * 0.25, -0.06), (f_catch, -sx * 0.25, -0.06),
                      (f_catch + 4, sx * 0.75, 0.1)):
        b.rotation_euler = (r0.x, r0.y + ry, r0.z); b.keyframe_insert("rotation_euler", frame=f)
        b.location = l0 + Vector((0, 0, dz)); b.keyframe_insert("location", frame=f)
apex = f_toss + (f_catch - f_toss) // 2
for nm in ("PupilL", "PupilR"):                            # eyes follow the bag, then go big and happy
    o = part(nm); l0, s0 = rest(o, "loc"), rest(o, "scl")
    for f, d in ((fa, (0, 0, 0)), (f_toss - 4, (0, 0, 0)), (f_toss, (-0.1, 0, -0.06)), (apex, (-0.04, 0, 0.12)),
                 (f_catch, (0, 0, -0.04)), (f_catch + 6, (0, 0, 0))):
        o.location = l0 + Vector(d); o.keyframe_insert("location", frame=f)
    key(o, "scale", f_catch, tuple(s0)); key(o, "scale", f_catch + 4, tuple(s0 * 1.3))
for k in range(4):                                         # crossed arms: squeeze on "crossed"; the top pair opens to catch
    arm, curl = part(f"CrossArm{k}"), part(f"CrossCurl{k}")
    side = 1 if k in (0, 3) else -1
    for o in (arm, curl):
        l0 = rest(o, "loc")
        key(o, "location", fa, tuple(l0)); key(o, "location", f_cross - 3, tuple(l0))
        key(o, "location", f_cross + 2, tuple(l0 + Vector((0, 0.05, 0)))); key(o, "location", f_cross + 8, tuple(l0))
    if k < 2:
        r0 = rest(arm, "rot"); l0a, l0c = rest(arm, "loc"), rest(curl, "loc")
        # open: the arm points 45 deg up-and-out from the shoulder, its curl stays on the tip
        ry = side * math.pi / 4
        axis = Vector((math.sin(ry), 0, math.cos(ry)))
        thick = Vector((side * 0.85, l0a.y, 2.05))
        a_loc = thick + axis * 1.25
        c_loc = thick + axis * 2.5 + Vector((0, 0.05, 0.08))
        open_rot = (r0.x, ry, r0.z)
        key(arm, "rotation_euler", f_toss - 6, tuple(r0)); key(arm, "location", f_toss - 6, tuple(l0a))
        key(curl, "location", f_toss - 6, tuple(l0c))
        for f in (f_toss + 4, f_catch - 2):
            key(arm, "rotation_euler", f, open_rot); key(arm, "location", f, tuple(a_loc)); key(curl, "location", f, tuple(c_loc))
        key(arm, "rotation_euler", f_catch + 3, tuple(r0))        # hug the bag to its chest
        key(arm, "location", f_catch + 3, tuple(l0a + Vector((0, 0.08, 0))))
        key(curl, "location", f_catch + 3, tuple(l0c + Vector((0, 0.08, 0))))
for k, (f, rz) in enumerate(((f_slid - 2, 0.0), (f_slid + 4, 0.18), (f_slid + 9, -0.15), (f_way - 6, 0.12), (f_way, 0.0))):
    octo.rotation_euler.z = math.pi + rz; octo.keyframe_insert("rotation_euler", index=2, frame=f)   # slide wobble
log["octopus_acting"] = {"guard": f_guard, "crossed": f_cross, "tossed": f_toss, "caught": f_catch, "slid": f_slid}


# ------------------------------------------------------------------ 11-12: stepping rocks sink behind Buzz, lava rises
rocks = sorted([o for o in OB if o.get("v5prop") == "sink_rock"], key=lambda o: o.get("sink_order", 0))
ta, tb = T("w12:jumped+0.35"), T("w12:slipped")
dt = (tb - ta) / len(rocks)
for i, o in enumerate(rocks):
    reset(o)
    z0 = o.location.z = 0.0
    land = ta + dt * (i + 1)
    s = land + 0.25 if i < len(rocks) - 1 else T("w12:slipped") - 0.05
    key(o, "location", 1, (o.location.x, o.location.y, z0), "CONSTANT")
    key(o, "location", F(s), (o.location.x, o.location.y, z0))
    key(o, "location", F(s + 0.6), (o.location.x, o.location.y, z0 - 1.3), "CONSTANT")
lava = OB["V5_RisingLava"]; reset(lava)
key(lava, "location", fz("w11:rising"), (lava.location.x, lava.location.y, 0.1))
key(lava, "location", fz("E12"), (lava.location.x, lava.location.y, 0.55))
log["rocks"] = len(rocks)

# ------------------------------------------------------------------ 13-14: flame bats
bats = sorted([o for o in OB if o.get("v5prop") == "flame_bat"], key=lambda o: o.name)
f_out, f_face, f_scr, f_end = fz("w13:screeching-0.1"), fz("w13:faces"), fz("w14:screamed+0.15"), fz("w14:ceiling")
for i, o in enumerate(bats):
    reset(o)
    for w in [c for c in o.children if "_Wing" in c.name]:
        reset(w)
    rnd = random.Random(130 + i)
    if "home" not in o:
        o["home"] = list(o.location); o["home_rz"] = o.rotation_euler.z
    home = Vector(o["home"])
    # spread round their heads (not one clump), each one turned to the camera so the big eyes read
    # around and above their heads, off the camera->face line (camera is at x ~303): faces stay visible
    side = -1 if i % 3 else 1
    face = Vector((299.2 + side * rnd.uniform(0.8, 1.9) if side < 0 else 301.3 + rnd.uniform(0.0, 0.6),
                   13.9 + rnd.uniform(0.0, 1.3), rnd.uniform(2.4, 3.7) if side > 0 else rnd.uniform(1.3, 3.5)))
    to_cam = Vector((303.4, 15.0)) - face.to_2d()
    face_rz = math.atan2(-to_cam.x, to_cam.y)
    roost = Vector((300 + rnd.uniform(-5, 5), rnd.uniform(15.0, 24.0), 9.75))
    key(o, "location", 1, home, "CONSTANT")
    key(o, "location", f_out + rnd.randint(0, 6), home)
    key(o, "location", f_face + rnd.randint(-4, 4), face)
    for k, f in enumerate(range(f_face + 6, f_scr, 9)):
        key(o, "location", f, face + Vector((rnd.uniform(-0.15, 0.15), rnd.uniform(-0.15, 0.15), 0.12 * math.sin(k + i))))
    key(o, "location", f_scr + rnd.randint(0, 5), face)
    key(o, "location", f_scr + 22 + rnd.randint(0, 6), roost, "CONSTANT")
    key(o, "rotation_euler", 1, (0, 0, o["home_rz"]), "CONSTANT")
    key(o, "rotation_euler", f_out + 4, (0, 0, o["home_rz"]))
    key(o, "rotation_euler", f_face, (0, 0, face_rz))
    key(o, "rotation_euler", f_scr + 4, (0, 0, face_rz))
    key(o, "rotation_euler", f_scr + 18, (0, 0, o["home_rz"]))
    key(o, "rotation_euler", f_scr + 26, (math.pi, 0, o["home_rz"]), "CONSTANT")   # stuck upside down in the ceiling
    for w in [c for c in o.children if "_Wing" in c.name]:                        # flapping, cycled
        sgn = 1 if w.name.endswith("R") else -1
        base = w.rotation_euler.y
        w.rotation_euler.y = base + sgn * 0.6; w.keyframe_insert("rotation_euler", index=1, frame=1)
        w.rotation_euler.y = base - sgn * 0.5; w.keyframe_insert("rotation_euler", index=1, frame=3)
        w.rotation_euler.y = base + sgn * 0.6; w.keyframe_insert("rotation_euler", index=1, frame=5)
        for fc in fcs(w):
            fc.modifiers.new("CYCLES")
log["bats"] = len(bats)

# ------------------------------------------------------------------ 16-19: pearl, crack, pour, falling rocks
pearl = OB["V5_FirePearl"]; reset(pearl)
if "home" not in pearl:
    pearl["home"] = list(pearl.location)
f_grab, f_stuck = fz("w16:grabbed"), fz("w19:stuck")
key(pearl, "scale", 1, (1, 1, 1), "CONSTANT"); key(pearl, "scale", f_grab, (0, 0, 0), "CONSTANT")
key(pearl, "scale", f_stuck, (1, 1, 1), "CONSTANT")
key(pearl, "location", 1, Vector(pearl["home"]), "CONSTANT")
key(pearl, "location", f_stuck, (400.0, 0.1, 15.62), "CONSTANT")            # plugged into the crack
crack = OB["V5_CeilingCrack"]; reset(crack)
f_rip = fz("w16:crack")
key(crack, "scale", 1, (0, 0, 0), "CONSTANT")
key(crack, "scale", f_rip, (0.15, 1, 1)); key(crack, "scale", f_rip + 9, (1, 1.4, 1))
key(crack, "scale", fz("L18"), (1, 1.6, 1)); key(crack, "scale", fz("E18"), (1.05, 3.4, 1))
key(crack, "scale", f_stuck, (1.05, 3.4, 1)); key(crack, "scale", f_stuck + 12, (1.0, 1.2, 1), "CONSTANT")
pour = OB["V5_LavaPour"]; reset(pour)
for o in [pour] + list(pour.children_recursive):
    o.hide_viewport = False; o.hide_render = False; o["v5_hidden"] = False
pour.location = (397.8, 0.3, 15.6)        # west end of the crack, clear of the swim-up
f_pour = fz("w16:poured")
key(pour, "scale", 1, (0, 0, 0), "CONSTANT")
key(pour, "scale", f_pour, (1, 1, 0.05)); key(pour, "scale", f_pour + 10, (1, 1, 1))
key(pour, "scale", f_stuck, (1, 1, 1)); key(pour, "scale", f_stuck + 8, (0, 0, 0), "CONSTANT")
col = bpy.data.collections["V5_PearlChamber"]
for o in [o for o in OB if o.name.startswith("V5_FallingRock_")]:
    bpy.data.objects.remove(o, do_unlink=True)
src = OB["V5_PearlRock_C"]
for i in range(7):
    rnd = random.Random(180 + i)
    o = bpy.data.objects.new(f"V5_FallingRock_{i:02d}", src.data); col.objects.link(o)
    o["v5prop"] = "falling_rock"
    s = rnd.uniform(0.35, 0.6); o.scale = (s, s, s)
    x, y = 400 + rnd.uniform(-3.5, 3.5), rnd.uniform(-2.5, 2.5)
    if abs(x - 400.2) < 1.3 and abs(y) < 1.2:
        x += 2.2
    tf = T("L18") + 0.3 + i * 0.7
    key(o, "location", 1, (x, y, 16.5), "CONSTANT")
    key(o, "location", F(tf), (x, y, 15.6), "LINEAR")
    key(o, "location", F(tf + 1.4), (x, y, 0.3), "CONSTANT")
    key(o, "rotation_euler", F(tf), (0, 0, 0)); key(o, "rotation_euler", F(tf + 1.4), (rnd.uniform(2, 5), rnd.uniform(-2, 2), 0))
log["pearl"] = (f_grab, f_stuck)

# ------------------------------------------------------------------ 22: back door opens
hinge = OB["V5_BackDoor_Hinge"]; reset(hinge)
f_open = fz("w22:opened-0.2")
key(hinge, "rotation_euler", 1, (0, 0, 0), "CONSTANT")
key(hinge, "rotation_euler", f_open, (0, 0, 0))
key(hinge, "rotation_euler", f_open + 14, (0, 0, math.radians(-100)))
log["door"] = f_open

# ------------------------------------------------------------------ 20+: Buzz turns orange (own material copies first)
f_orange = fz("w20:shot")
nar_objs = [o for o in OB if o.type == "MESH" and (o.name.startswith("Narrator_") or
                                                    (o.parent and o.parent.name == "RIG_Narrator"))]
tinted = []
for o in nar_objs:
    for slot in o.material_slots:
        m = slot.material
        if m is None or m.name.startswith("PFX_"):
            continue
        if m.users > 1 and not m.name.startswith(("MAT_Narrator", "NAR_")):
            m2 = m.copy(); m2.name = "NAR_" + m.name; slot.material = m2; m = m2
        if m.get("v5_orange"):
            tinted.append(m.name); continue
        nt = m.node_tree
        b = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if b is None:
            continue
        if not b.inputs["Base Color"].is_linked:            # plain colour (StyleV2 skin): feed it from an RGB node
            rgb = nt.nodes.new("ShaderNodeRGB"); rgb.name = "V5_OrangeBase"
            rgb.outputs[0].default_value = b.inputs["Base Color"].default_value
            nt.links.new(rgb.outputs[0], b.inputs["Base Color"])
        link = b.inputs["Base Color"].links[0]
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MIX"; mix.name = "V5_Orange"
        mix.inputs[7].default_value = (1.0, 0.42, 0.08, 1)
        nt.links.new(link.from_socket, mix.inputs[6]); nt.links.new(mix.outputs[2], b.inputs["Base Color"])
        m["v5_orange"] = True; tinted.append(m.name)
for m in [bpy.data.materials[n] for n in set(tinted)]:
    nd = m.node_tree.nodes.get("V5_Orange")
    if nd is None:
        continue
    nd.blend_type = "MIX"                                  # MULTIPLY vanished on dark clothes: blend toward orange
    nd.inputs[7].default_value = (1.0, 0.38, 0.05, 1)
    fac = nd.inputs[0]
    fac.default_value = 0.0; fac.keyframe_insert("default_value", frame=1)
    fac.default_value = 0.0; fac.keyframe_insert("default_value", frame=f_orange)
    fac.default_value = 0.5; fac.keyframe_insert("default_value", frame=f_orange + 6)
log["orange_mats"] = sorted(set(tinted))

bpy.ops.wm.save_mainfile()
result = log
