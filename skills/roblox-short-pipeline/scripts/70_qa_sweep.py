"""Video 4 full QA sweep (no renders). Per shot (SH markers), every STEP frames:
 - char_env  : a character's body mesh penetrating a set mesh (desk, chair, table, wall, bus, door...) - depth = how far
               the deepest vertex is behind the surface; floors are excluded here (see feet)
 - char_char : two characters' body meshes overlapping
 - prop_body : a held prop sunk into its holder's torso / head / legs
 - feet      : lowest point of each leg vs the ground under it (sink < -3 cm, float > 6 cm)
 - cam_near  : camera closer than 0.12 m to any surface / 0.45 m to a head (near-plane cuts)
and every frame:
 - pop       : one-frame position spikes of heads / camera inside a shot (not at cuts)
Each issue carries onscreen = the point projects inside the camera frame. Writes renders/_70_qa.json.
Globals: STEP (3), SHOTS_ONLY (['SH05', ...])."""
# BUILD_TAG = v4-70-a
import json
import math
import time

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree

STEP = globals().get("STEP", 3)
ONLY = globals().get("SHOTS_ONLY")
LOG = r"D:\Nexe\Roblox Video 5\08_short\renders\_70_qa.json"
sc = bpy.context.scene
cam = bpy.data.objects["Dolly_Camera"]
MK = sorted((m.frame, m.name) for m in sc.timeline_markers if m.name.startswith("SH"))
SHOT_FR = {n: (f, (MK[i + 1][0] - 1) if i + 1 < len(MK) else sc.frame_end) for i, (f, n) in enumerate(MK)}
RIGS = [o for o in bpy.data.objects if o.name.startswith("RIG_")]
OWNER = {}
for r in RIGS:
    for c in r.children_recursive:
        OWNER[c.name] = r.name[4:]
SKIP_PREFIX = ("PFX_", "FX_", "PROP_", "NAV", "V4_Prop", "Dolly", "V4_QACam", "V4_DoorCutter")


def bag(r):
    ad = r.animation_data
    if not ad or not ad.action:
        return None
    for l in ad.action.layers:
        for s in l.strips:
            for cb in s.channelbags:
                if cb.slot == ad.action_slot:
                    return cb


def actors_of(f0):
    out = []
    for r in RIGS:
        cb = bag(r)
        fc = cb.fcurves.find('["face"]') if cb else None
        if fc and any(int(round(k.co[0])) == f0 for k in fc.keyframe_points):
            out.append(r.name[4:])
    return out


def visible(o):
    if not o.visible_get() or o.hide_render:
        return False
    m = o.matrix_world
    return abs(m.to_3x3().determinant()) > 1e-9


def has_anim(o):
    while o:
        if (o.animation_data and (o.animation_data.action or o.animation_data.drivers)) or o.constraints:
            return True
        o = o.parent
    return False


ENV = [o for o in bpy.data.objects if o.type == "MESH" and o.name not in OWNER and not o.name.startswith(SKIP_PREFIX)
       and len(o.data.polygons) > 0]
DYN = {o.name for o in ENV if has_anim(o)}


def wbbox(o):
    ws = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return (Vector((min(v.x for v in ws), min(v.y for v in ws), min(v.z for v in ws))),
            Vector((max(v.x for v in ws), max(v.y for v in ws), max(v.z for v in ws))))


STATIC_BB = {o.name: wbbox(o) for o in ENV if o.name not in DYN}


def is_floor(bb):
    return (bb[1].z - bb[0].z) < 0.25 and bb[1].z < 0.25


def bb_hit(a, b, pad=0.0):
    return all(a[0][i] - pad <= b[1][i] and b[0][i] - pad <= a[1][i] for i in range(3))


STATIC_BVH = {}


def bvh_world(o, dg, cache=None):
    if cache is not None and o.name in cache:
        return cache[o.name]
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    mw = o.matrix_world
    vs = [mw @ v.co for v in me.vertices]
    ps = [tuple(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    t = (BVHTree.FromPolygons(vs, ps, epsilon=0.0), vs)
    if cache is not None:
        cache[o.name] = t
    return t


def parts_of(who):
    r = bpy.data.objects["RIG_" + who]
    out = []
    for c in r.children_recursive:
        if c.type != "MESH" or c.name.startswith(("PROP_", "FX_")) or "Hair" in c.name or not visible(c):
            continue
        out.append(c)
    return out


def kind(name):
    for k in ("Torso", "LeftArm", "RightArm", "LeftLeg", "RightLeg", "Head"):
        if k in name:
            return k
    return "acc"


def onscreen(p):
    v = world_to_camera_view(sc, cam, p)
    return 0.0 <= v.x <= 1.0 and 0.0 <= v.y <= 1.0 and v.z > 0.0


def ground_below(p, dg):
    o = Vector((p.x, p.y, p.z + 1.2))
    for _ in range(8):
        hit, loc, nrm, idx, ob, mtx = sc.ray_cast(dg, o, Vector((0, 0, -1)), distance=6)
        if not hit:
            return None
        if ob.name in OWNER or ob.name.startswith(SKIP_PREFIX) or ob.name.startswith("PROP_"):
            o = loc - Vector((0, 0, 0.002))
            continue
        return loc.z
    return None


def depth_in(vs, tree, limit=0.25):
    """deepest vertex of vs behind tree's surface (by the nearest face normal)."""
    best, at = 0.0, None
    for v in vs:
        loc, nrm, idx, dist = tree.find_nearest(v, limit)
        if loc is None:
            continue
        s = (v - loc).dot(nrm)
        if s < -0.005 and dist > best:
            best, at = dist, v
    return best, at


issues = []
pos_track = {}
t0 = time.time()
DIRS = [Vector(d).normalized() for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1),
                                         (1, 1, 0), (1, -1, 0), (-1, 1, 0), (-1, -1, 0), (1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1))]
for sid, (f0, f1) in sorted(SHOT_FR.items()):
    if ONLY and sid not in ONLY:
        continue
    acts = actors_of(f0)
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        for who in acts:
            h = bpy.data.objects.get(who + "_Head")
            if h is not None:
                pos_track.setdefault((sid, who), []).append((f, tuple(h.matrix_world.translation)))
        pos_track.setdefault((sid, "CAM"), []).append((f, tuple(cam.matrix_world.translation)))
        if (f - f0) % STEP and f != f1:
            continue
        dg = bpy.context.evaluated_depsgraph_get()
        P, BB, TREES = {}, {}, {}
        for who in acts:
            ps = [p for p in parts_of(who)]
            if not ps:
                continue
            P[who] = ps
            bbs = [wbbox(p) for p in ps]
            BB[who] = (Vector((min(b[0].x for b in bbs), min(b[0].y for b in bbs), min(b[0].z for b in bbs))),
                       Vector((max(b[1].x for b in bbs), max(b[1].y for b in bbs), max(b[1].z for b in bbs))))
            for p in ps:
                TREES[p.name] = bvh_world(p, dg)
        # character vs environment
        for who, ps in P.items():
            cands = []
            for o in ENV:
                if o.name in DYN:
                    if not visible(o):
                        continue
                    bb = wbbox(o)
                else:
                    bb = STATIC_BB[o.name]
                if is_floor(bb) or not bb_hit(BB[who], bb, 0.01):
                    continue
                if o.name in DYN and not visible(o):
                    continue
                if o.name not in DYN and not visible(o):
                    continue
                cands.append(o)
            for o in cands:
                et, _ = bvh_world(o, dg, None if o.name in DYN else STATIC_BVH)
                for p in ps:
                    pt, pv = TREES[p.name]
                    if pt.overlap(et):
                        d, at = depth_in(pv, et)
                        if d > 0.015:
                            issues.append(dict(k="char_env", s=sid, f=f, a=who, part=kind(p.name), b=o.name,
                                               d=round(d, 3), on=onscreen(at) if at else None))
        # character vs character
        names = list(P)
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                a, b = names[i], names[j]
                if not bb_hit(BB[a], BB[b]):
                    continue
                for pa in P[a]:
                    for pb in P[b]:
                        ta, va = TREES[pa.name]; tb, vb = TREES[pb.name]
                        if ta.overlap(tb):
                            d1, at1 = depth_in(va, tb); d2, at2 = depth_in(vb, ta)
                            d, at = (d1, at1) if d1 >= d2 else (d2, at2)
                            issues.append(dict(k="char_char", s=sid, f=f, a=f"{a}.{kind(pa.name)}", b=f"{b}.{kind(pb.name)}",
                                               d=round(d, 3), on=onscreen(at) if at else onscreen(pa.matrix_world.translation)))
        # held props vs own body
        for who in P:
            r = bpy.data.objects["RIG_" + who]
            for c in r.children_recursive:
                if c.type == "MESH" and c.name.startswith("PROP_") and visible(c):
                    ct, cv = bvh_world(c, dg)
                    for p in P[who]:
                        if kind(p.name) in ("Torso", "Head", "LeftLeg", "RightLeg"):
                            pt, pv = TREES[p.name]
                            if ct.overlap(pt):
                                d, at = depth_in(cv, pt)
                                if d > 0.01:
                                    issues.append(dict(k="prop_body", s=sid, f=f, a=who, b=c.name, part=kind(p.name),
                                                       d=round(d, 3), on=onscreen(at) if at else None))
        # feet
        for who, ps in P.items():
            for side in ("LeftLeg", "RightLeg"):
                legs = [p for p in ps if kind(p.name) == side]
                if not legs:
                    continue
                pv = TREES[legs[0].name][1]
                low = min(pv, key=lambda v: v.z)
                gz = ground_below(low, dg)
                if gz is None:
                    continue
                dz = low.z - gz
                if dz < -0.03 or dz > 0.06:
                    issues.append(dict(k="feet", s=sid, f=f, a=who, part=side, d=round(dz, 3), on=onscreen(low)))
        # camera near-clip
        cp = cam.matrix_world.translation.copy()
        near = 9.0; nob = None
        for dvec in DIRS:
            hit, loc, nrm, idx, ob, mtx = sc.ray_cast(dg, cp, dvec, distance=2.0)
            if hit and not ob.name.startswith(("PFX_",)) and (loc - cp).length < near:
                near, nob = (loc - cp).length, ob.name
        if near < 0.12:
            issues.append(dict(k="cam_near", s=sid, f=f, b=nob, d=round(near, 3)))
        for who in acts:
            h = bpy.data.objects.get(who + "_Head")
            if h and visible(h) and (h.matrix_world.translation - cp).length < 0.45:
                issues.append(dict(k="cam_head", s=sid, f=f, a=who, d=round((h.matrix_world.translation - cp).length, 3)))
    json.dump({"at": sid, "sec": round(time.time() - t0), "n": len(issues)}, open(LOG + ".progress", "w"))

# pops: a one-frame spike (the step there is much bigger than on both neighbours)
for (sid, who), seq in pos_track.items():
    for i in range(1, len(seq) - 2):
        p0, p1, p2, p3 = (Vector(seq[k][1]) for k in (i - 1, i, i + 1, i + 2))
        a, b, c = (p1 - p0).length, (p2 - p1).length, (p3 - p2).length
        if b > 0.12 and b > 4 * max(a, c, 0.01):
            issues.append(dict(k="pop", s=sid, f=seq[i + 1][0], a=who, d=round(b, 3)))
json.dump({"done": True, "sec": round(time.time() - t0), "issues": issues}, open(LOG, "w"))
result = {"n": len(issues), "sec": round(time.time() - t0)}
