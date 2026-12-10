# BUILD_TAG = v4-48-a
"""Contact/aim lock after 47_performance: for every hold window of an aimed point or a reach
(beat frame + move time .. next beat), re-solves that arm ON THE FINAL POSE of each keyed frame
(torso twist, look-at, overlays and idle included), so a point stays on its target and a prop or
hand stays on the mouth/ears/face while the body keeps moving. Only corrects beyond a tolerance
(points 4 deg, contacts 2.5 cm), so jabs and idle noise survive. Globals: SHOTS_ONLY."""
import json, math, os
import bpy
from mathutils import Euler, Vector
G = {"STAGE": "lib", "SHOTS_ONLY": None}
exec(open(r"D:\\Nexe\\Roblox Video 5\\08_short\\scripts\\47_performance.py", encoding="utf-8").read(), G)
PERF, STYLE, build, solve_arm, target_point = G["PERF"], G["STYLE"], G["build"], G["solve_arm"], G["target_point"]
SHOTS_ONLY = globals().get("SHOTS_ONLY")
sc = bpy.context.scene
rigs = {o.name[4:]: o for o in bpy.data.objects if o.type == "ARMATURE" and o.name.startswith("RIG_")}


def head_pt(n):
    r = rigs[n]
    return r.matrix_world @ r.pose.bones["Head"].head + Vector((0, 0, 0.12))


def tgt_pt(t):
    if t == "cam":
        return sc.camera.matrix_world.translation.copy()
    if isinstance(t, (tuple, list)) and t[0] == "pt":
        return Vector(t[1:])
    if t.endswith("_hand"):
        r = rigs[t[:-5]]
        return r.matrix_world @ r.pose.bones["Hand.R"].tail
    return head_pt(t)


def fcs(rig):
    return G["channelbag"](rig).fcurves


def read_vals(rig, f):
    out = {}
    for b in G["BONES"]:
        pb = rig.pose.bones[b]
        out[b] = [math.degrees(a) for a in pb.rotation_euler]
    return out


def write_arm(rig, side, f, vals):
    fc_all = fcs(rig)
    for b in (f"Upperarm.{side}", f"Lowerarm.{side}"):
        for i in range(3):
            fc = fc_all.find(f'pose.bones["{b}"].rotation_euler', index=i)
            for kp in fc.keyframe_points:
                if int(round(kp.co[0])) == f:
                    kp.co[1] = math.radians(vals[b][i])
                    break


rep = {}
for sid, actors in PERF.items():
    if SHOTS_ONLY and sid not in SHOTS_ONLY:
        continue
    f0, f1 = build["shots"][sid]["frames"]
    for who, spec in actors.items():
        rig = rigs[who]
        beats = spec["beats"]
        keeps = spec.get("keep", [])
        jobs = []
        for i, (bf, pose, style) in enumerate(beats):
            if isinstance(pose, str):
                continue
            dur = int(round(STYLE[style][0] * G["TS"]))          # 30 fps: style frames are 24-fps counts
            nxt = beats[i + 1] if i + 1 < len(beats) else None
            a = max(f0, bf + dur)
            b = (nxt[0] - max(1, int(round(STYLE[nxt[2]][3] * G["TS"]))) - 1) if nxt else f1
            if b < a:
                continue
            jobs.append((a, min(b, f1), pose))
        worst = 0.0
        touched = set()
        contact = {}
        for a, b, pose in jobs:
            for f in range(a, b + 1):
                if (f - f0) % 2 and f != f1:
                    continue
                if any(k0 <= f <= k1 for k0, k1 in keeps):
                    continue
                sc.frame_set(f)
                vals = read_vals(rig, f)
                kind = pose[0]
                if kind == "aim":
                    side, tgt = pose[1], pose[2]
                    tp = tgt_pt(tgt)
                    sh = lambda s=side: rig.matrix_world @ rig.pose.bones[f"Upperarm.{s}"].head
                    hd = lambda s=side: rig.matrix_world @ rig.pose.bones[f"Hand.{s}"].tail
                    obj = lambda: max(0.0, math.degrees((hd() - sh()).angle(tp - sh())) - 4.0)
                    sides = [(side, obj)]
                else:
                    if kind == "reach":
                        side, where = pose[1], pose[2]
                        prop = pose[4] if len(pose) > 4 else None
                        sl = [side]
                    else:
                        where, prop, sl = pose[1], None, ["R", "L"]
                    sides = []
                    for s in sl:
                        tp = target_point(where, rig, s)
                        if prop and prop in bpy.data.objects:
                            po = bpy.data.objects[prop]
                            pt = lambda po=po: po.matrix_world.translation
                        else:
                            pt = lambda s=s: rig.matrix_world @ rig.pose.bones[f"Hand.{s}"].tail
                        sides.append((s, (lambda pt=pt, tp=tp: max(0.0, (pt() - tp).length - 0.025))))
                if kind == "reach" and pose[2] == "mouth" and prop:
                    s = side
                    names = [(f"Upperarm.{s}", 0), (f"Upperarm.{s}", 2), (f"Lowerarm.{s}", 0), ("Head", 0), ("Head", 1),
                             ("Uppertorso", 0), ("Uppertorso", 1), ("Uppertorso", 2)]
                    lo = [-40, -150, 0, -30, -35, -15, -25, -12]; hi = [175, 45, 140, 12, 35, 8, 25, 12]
                    x0 = [vals[b][i] for b, i in names]; x = list(x0)
                    P = rig.pose.bones; po = bpy.data.objects[prop]

                    def ev(p):
                        for (bn, i), v in zip(names, p):
                            e = list(P[bn].rotation_euler); e[i] = math.radians(v); P[bn].rotation_euler = Euler(e, "XYZ")
                        bpy.context.view_layer.update()
                        tp = target_point("mouth", rig, s)
                        pb = P["Head"]; m = rig.matrix_world.to_3x3() @ pb.matrix.to_3x3()
                        face = (-(m @ Vector((0, 0, 1)))).normalized()
                        cd = (sc.camera.matrix_world.translation - (rig.matrix_world @ pb.head)).normalized()
                        fa = math.degrees(face.angle(cd))
                        reg = sum((c - d) ** 2 for c, d in zip(p[3:], x0[3:])) * 0.00002
                        return max(0.0, (po.matrix_world.translation - tp).length - 0.02) + 0.004 * max(0.0, fa - 30) + reg
                    best = ev(x)
                    for step in (16, 8, 4, 2, 1):
                        for _ in range(8):
                            imp = False
                            for k in range(len(x)):
                                for sg in (1, -1):
                                    c = list(x); c[k] = min(hi[k], max(lo[k], c[k] + sg * step))
                                    v = ev(c)
                                    if v < best - 1e-7:
                                        best, x, imp = v, c, True
                            if not imp:
                                break
                    for (bn, i), v in zip(names, x):
                        vals[bn][i] = v
                    contact[f] = {bn: list(vals[bn]) for bn in G["BONES"]}
                    worst = max(worst, best)
                    continue
                for s, obj in sides:
                    if obj() <= 0:
                        continue
                    # local search from the keyed pose (small steps only)
                    ua, la = f"Upperarm.{s}", f"Lowerarm.{s}"
                    x = [vals[ua][0], vals[ua][2], vals[la][0]]

                    def ev(p):
                        rig.pose.bones[ua].rotation_euler = Euler((math.radians(p[0]), math.radians(vals[ua][1]), math.radians(p[1])), "XYZ")
                        rig.pose.bones[la].rotation_euler = Euler((math.radians(p[2]), math.radians(vals[la][1]), math.radians(vals[la][2])), "XYZ")
                        bpy.context.view_layer.update()
                        return obj()
                    best = ev(x)
                    for step in (8, 4, 2, 1, 0.5):
                        for _ in range(6):
                            imp = False
                            for k in range(3):
                                for sg in (1, -1):
                                    c = list(x); c[k] += sg * step
                                    if k == 2:
                                        c[k] = max(0.0, min(140.0, c[k]))
                                    v = ev(c)
                                    if v < best - 1e-7:
                                        best, x, imp = v, c, True
                            if not imp or best <= 0:
                                break
                        if best <= 0:
                            break
                    ev(x)
                    vals[ua][0], vals[ua][2], vals[la][0] = x
                    write_arm(rig, s, f, vals)
                    touched.add(s)
                    worst = max(worst, best)
        if contact:
            ks = sorted(contact)
            sm = {}
            for j, f in enumerate(ks):
                nb = [contact[ks[q]] for q in (j - 1, j, j + 1) if 0 <= q < len(ks) and abs(ks[q] - f) <= 2]
                sm[f] = {b: [sum(v[b][i] for v in nb) / len(nb) for i in range(3)] for b in G["BONES"]}
            # deltas vs the keyed pose at window edges, ramped over 4 frames outside the window
            def keyed(f):
                sc.frame_set(f); return read_vals(rig, f)
            groups = []
            for f in ks:
                if groups and f - groups[-1][-1] <= 2:
                    groups[-1].append(f)
                else:
                    groups.append([f])
            edge = {}
            for g in groups:
                for fe, rng in ((g[0], range(g[0] - 4, g[0], 2)), (g[-1], range(g[-1] + 2, g[-1] + 6, 2))):
                    kv = keyed(fe)
                    d = {b: [sm[fe][b][i] - kv[b][i] for i in range(3)] for b in G["BONES"]}
                    for f in rng:
                        if f in sm:
                            continue
                        u = 1 - abs(f - fe) / 5.0
                        kf = keyed(f)
                        edge[f] = {b: [kf[b][i] + d[b][i] * u for i in range(3)] for b in G["BONES"]}
            for f, v in list(sm.items()) + list(edge.items()):
                for b in G["BONES"]:
                    for i in range(3):
                        fc = fcs(rig).find(f'pose.bones["{b}"].rotation_euler', index=i)
                        for kp in fc.keyframe_points:
                            if int(round(kp.co[0])) == f:
                                kp.co[1] = math.radians(v[b][i]); break
        for fc in fcs(rig):
            fc.update()
        rep[f"{sid}/{who}"] = {"jobs": len(jobs), "residual": round(worst, 3)}
result = {"refined": rep}
