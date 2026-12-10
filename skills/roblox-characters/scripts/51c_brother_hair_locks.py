"""Brother v2 hair, hand-placed stylised locks matching the reference (short, voluminous, swept brown hair under a
backwards cap): wide flat tapered locks swept along the head surface (cubic Bezier centre-lines, flattened
elliptical sections, pointed tips), plus a hair shell under the cap rim and a mass filling the snapback opening.
Coordinates are head-local metres: x = character's right, y = front, z = up, origin = head centre.
Replaces any Brother_Hair* object and is flagged user_hair so 51 'look' keeps it. Global: SHOW_ONLY (debug)."""
import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

_src = open(r"D:\Nexe\Roblox Video 1\08_short\scripts\51_brother_v2.py", encoding="utf-8").read()
exec(_src.replace('STAGE = globals().get("BSTAGE", "look")', 'STAGE = "none"'))
rep = {}

# (root, c1, c2, tip, root width, thickness ratio)
LOCKS = [
    # bangs out of the opening, fanned across the forehead (character's left = -x is the viewer's right)
    ((0.000, 0.120, 0.160), (-0.030, 0.174, 0.130), (-0.075, 0.170, 0.092), (-0.112, 0.154, 0.072), 0.088, 0.48),
    ((-0.055, 0.120, 0.155), (-0.095, 0.166, 0.125), (-0.130, 0.152, 0.092), (-0.160, 0.128, 0.082), 0.082, 0.48),
    ((0.035, 0.120, 0.162), (0.030, 0.180, 0.122), (0.008, 0.174, 0.088), (-0.020, 0.162, 0.070), 0.080, 0.48),
    ((0.075, 0.120, 0.158), (0.095, 0.174, 0.120), (0.118, 0.166, 0.090), (0.140, 0.148, 0.074), 0.080, 0.48),
    ((0.104, 0.115, 0.070), (0.150, 0.150, 0.070), (0.178, 0.130, 0.058), (0.196, 0.104, 0.070), 0.070, 0.48),
    ((-0.104, 0.115, 0.070), (-0.150, 0.150, 0.070), (-0.180, 0.128, 0.060), (-0.198, 0.100, 0.074), 0.070, 0.48),
    ((-0.025, 0.122, 0.164), (-0.045, 0.182, 0.126), (-0.060, 0.176, 0.090), (-0.072, 0.166, 0.066), 0.070, 0.48),
    # puff out of the window, under the strap, flowing forward and down
    ((-0.060, 0.090, 0.182), (-0.050, 0.172, 0.178), (-0.030, 0.192, 0.150), (-0.006, 0.190, 0.122), 0.088, 0.5),
    ((0.050, 0.090, 0.182), (0.052, 0.174, 0.176), (0.066, 0.192, 0.148), (0.088, 0.184, 0.120), 0.084, 0.5),
    ((-0.005, 0.090, 0.186), (0.000, 0.176, 0.182), (0.020, 0.196, 0.155), (0.040, 0.192, 0.128), 0.080, 0.5),
    # locks down in front of the ears
    ((0.108, 0.098, 0.068), (0.150, 0.130, 0.052), (0.158, 0.138, 0.024), (0.154, 0.134, 0.000), 0.058, 0.48),
    ((-0.108, 0.098, 0.068), (-0.150, 0.130, 0.052), (-0.158, 0.138, 0.028), (-0.152, 0.132, 0.006), 0.058, 0.48),
]
# sides: a fan of wide locks sweeping outward and back under the rim, tips flicking up
for sx in (1, -1):
    for y0 in (0.07, 0.03, -0.02, -0.07, -0.11):
        z0 = 0.060 + 0.028 * max(-1.0, min(1.0, y0 / 0.16)) - 0.014       # start under the cap rim
        LOCKS.append(((sx * 0.100, y0, z0), (sx * 0.172, y0 - 0.006, z0 - 0.016), (sx * 0.212, y0 - 0.022, z0 - 0.032),
                      (sx * 0.238, y0 - 0.038, z0 - 0.004), 0.078, 0.48))
# back / nape under the rim
for x in (-0.11, -0.066, -0.022, 0.022, 0.066, 0.11):
    LOCKS.append(((x, -0.100, 0.022), (x * 1.1, -0.158, 0.010), (x * 1.2, -0.182, -0.012), (x * 1.32, -0.190, -0.008), 0.074, 0.48))


def bez(p0, p1, p2, p3, t):
    u = 1 - t
    return p0 * u ** 3 + p1 * 3 * u * u * t + p2 * 3 * u * t * t + p3 * t ** 3


def lock(bm, tip_layer, HB, pts, w0, tr, segs=16, sides=10):
    P = [Vector(p) for p in pts]
    cs = [bez(*P, i / segs) for i in range(segs + 1)]
    rings = []
    prevB = None
    for i, c in enumerate(cs):
        t = i / segs
        T = (cs[min(i + 1, segs)] - cs[max(i - 1, 0)]).normalized()
        N = Vector((c.x, c.y, c.z - 0.02)).normalized()          # outward from the head centre
        N = (N - T * N.dot(T)).normalized()
        B = T.cross(N).normalized()
        if prevB is not None and B.dot(prevB) < 0:
            B = -B
        prevB = B
        w = w0 * (1 - t ** 1.4) * (1 + 0.25 * math.sin(math.pi * t)) + 0.0012
        th = w * tr
        ring = []
        for k in range(sides):
            a = 2 * math.pi * k / sides
            ca, sa = math.cos(a), math.sin(a)
            # flattened, slightly crowned section (fuller on the outside)
            off = B * (ca * w / 2) + N * (sa * th / 2 * (1.25 if sa > 0 else 0.75) + th * 0.35)
            v = bm.verts.new(HB @ (c + off))
            v[tip_layer] = t
            ring.append(v)
        rings.append(ring)
    for i in range(segs):
        for k in range(sides):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % sides], rings[i + 1][(k + 1) % sides], rings[i + 1][k]))
    bm.faces.new(list(reversed(rings[0])))
    tipv = bm.verts.new(HB @ (cs[-1] + (cs[-1] - cs[-2]).normalized() * 0.006))
    tipv[tip_layer] = 1.0
    for k in range(sides):
        bm.faces.new((rings[-1][k], rings[-1][(k + 1) % sides], tipv))


acc = bpy.data.collections["Brother_V2_Acc"]
for o in list(acc.objects):
    if o.name.startswith("Brother_Hair"):
        bpy.data.objects.remove(o, do_unlink=True)
for m in list(bpy.data.meshes):
    if m.users == 0 and m.name.startswith("Brother_Hair"):
        bpy.data.meshes.remove(m)

pose_was = rig.data.pose_position
rig.data.pose_position = "REST"; bpy.context.view_layer.update()
try:
    RM = rig.matrix_world.to_3x3()
    Fh = -(RM @ rig.data.bones["Head"].matrix_local.to_3x3() @ Vector((0, 0, 1))).normalized()
    U = (RM @ Vector((0, 0, 1))).normalized(); Fh = (Fh - U * Fh.dot(U)).normalized(); Rt = Fh.cross(U).normalized()
    C, (hx, hy, hz), _, _ = oriented(head, Rt, Fh, U)
    HB = frame_basis(C, Rt, Fh, U)
    RX, RY, TOP = hx + 0.03, hy + 0.03, hz + 0.105
    zb = lambda yu: 0.060 + 0.028 * yu

    def sq(c, pw=0.55):
        return math.copysign(abs(c) ** pw, c)

    def crown_pt(x, y, z, out=0.0):
        b = zb(y)
        return Vector((sq(x) * (RX + out), sq(y) * (RY + out), b + sq(max(z, 0.0), 0.6) * (TOP + out - b)))

    bm = bmesh.new()
    tip = bm.verts.layers.float.new("tip")
    # shell: from the hairline up under the cap (no skin between the locks)
    NS = 56
    lo_r, hi_r = [], []
    for i in range(NS + 1):
        az = 2 * math.pi * i / NS
        x, y = math.sin(az), math.cos(az)
        zlo = 0.098 if y > 0.6 else (0.012 + 0.07 * max(0.0, y) / 0.6)
        for lst, z, out in ((lo_r, zlo, 0.010), (hi_r, zb(y) + 0.035, 0.022)):
            v = bm.verts.new(HB @ Vector((sq(x, 0.4) * (hx + out), sq(y, 0.4) * (hy + out), z)))
            v[tip] = 0.05
            lst.append(v)
    for i in range(NS):
        bm.faces.new((lo_r[i], lo_r[i + 1], hi_r[i + 1], hi_r[i]))
    # mass filling the snapback opening
    sph = bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=20, radius=1.0)["verts"]
    o2 = {v: v.co.copy() for v in sph}
    bmesh.ops.delete(bm, geom=[v for v in sph if not (o2[v].y > 0.30 and -0.05 < o2[v].z < 0.62 and abs(o2[v].x) < 0.80)],
                     context="VERTS")
    for v, o in o2.items():
        if v.is_valid:
            v.co = HB @ crown_pt(o.x, o.y, o.z, out=-0.010)
            v[tip] = 0.2
    rnd = random.Random(5)
    for L in LOCKS:
        *pts, w0, tr = L
        jit = [Vector(p) + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * 0.002 for p in pts]
        lock(bm, tip, HB, jit, w0, tr)
    # keep every lock under the cap: above the rim and outside the snapback opening -> pull inside the crown
    HBi = HB.inverted()
    squeezed = 0
    for v in (bm.verts if globals().get("SQUEEZE", False) else []):
        q = HBi @ v.co
        X, Y, Z = q
        a = abs(X / RX) ** (1 / 0.55); b_ = abs(Y / RY) ** (1 / 0.55)
        r = math.hypot(a, b_) + 1e-9
        yu = (b_ / r) * (1 if Y >= 0 else -1); xu = (a / r) * (1 if X >= 0 else -1)
        base = zb(yu)
        if Z <= base + 0.004:
            continue
        zz = min(0.97, max(0.0, (Z - base) / (TOP - base)) ** (1 / 0.6))
        if yu > 0.5 and zz < 0.42 and abs(xu) < 0.66:
            continue                                   # comes out through the opening: allowed
        cap_r = math.sqrt(max(1e-6, 1 - zz * zz)) * 0.99
        if r > cap_r:
            k = (cap_r / r) ** 0.55
            v.co = HB @ Vector((X * k, Y * k, min(Z, TOP - 0.01)))
            squeezed += 1
    rep["squeezed_under_cap"] = squeezed
    me = bpy.data.meshes.new("Brother_Hair")
    bm.to_mesh(me); bm.free()
finally:
    rig.data.pose_position = pose_was; bpy.context.view_layer.update()

m = bpy.data.materials.get("MAT_BV2_HairLocks") or bpy.data.materials.new("MAT_BV2_HairLocks")
m.use_nodes = True
t = m.node_tree; t.nodes.clear()
out = t.nodes.new("ShaderNodeOutputMaterial"); out.location = (600, 0)
b = t.nodes.new("ShaderNodeBsdfPrincipled"); b.location = (300, 0)
b.inputs["Roughness"].default_value = 0.38
b.inputs["Coat Weight"].default_value = 0.1
b.inputs["Coat Roughness"].default_value = 0.22
t.links.new(b.outputs[0], out.inputs[0])
attr = t.nodes.new("ShaderNodeAttribute"); attr.attribute_name = "tip"; attr.location = (-400, 0)
ramp = t.nodes.new("ShaderNodeValToRGB"); ramp.location = (-150, 0)
e = ramp.color_ramp.elements
e[0].position, e[0].color = 0.0, (0.020, 0.008, 0.004, 1)
e[1].position, e[1].color = 0.9, (0.090, 0.040, 0.017, 1)
t.links.new(attr.outputs["Fac"], ramp.inputs[0])
t.links.new(ramp.outputs[0], b.inputs["Base Color"])
m.diffuse_color = (0.10, 0.045, 0.02, 1)
me.materials.append(m)
hair = bpy.data.objects.new("Brother_Hair", me)
acc.objects.link(hair)
for p in me.polygons:
    p.use_smooth = True
sub = hair.modifiers.new("Smooth", "SUBSURF"); sub.levels = 1; sub.render_levels = 2
hair["user_hair"] = True
hair["source"] = "51c_brother_hair_locks.py (hand-placed locks)"
parent_keep(hair, head)

# the Sketchfab hair tried before is no longer used: drop its credit
import json
cj, cm = r"D:\Nexe\Roblox Video 1\08_short\assets\credits.json", r"D:\Nexe\Roblox Video 1\08_short\assets\CREDITS.md"
url = "roblox-hair-0565ef1e6c7547d8b8ae407e71b9fef2"
try:
    data = json.load(open(cj, encoding="utf-8"))
    lst = data if isinstance(data, list) else data.get("assets", [])
    keep = [d for d in lst if not (isinstance(d, dict) and url in str(d.get("url", "")))]
    if len(keep) != len(lst):
        if isinstance(data, list):
            data = keep
        else:
            data["assets"] = keep
        json.dump(data, open(cj, "w", encoding="utf-8"), indent=1)
    lines = open(cm, encoding="utf-8").read().splitlines(True)
    open(cm, "w", encoding="utf-8").write("".join(l for l in lines if url not in l))
    rep["credit_removed"] = True
except Exception as ex:
    rep["credit"] = str(ex)[:120]
rep.update(locks=len(LOCKS), faces=len(me.polygons))
result = rep
