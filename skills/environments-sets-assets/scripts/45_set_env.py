"""Generic set dressing driven by art/<set>.json (the kitchen used 40_kitchen_env.py; same ideas).

Globals:  SET = "Classroom" | "LivingRoom" | "Mall" | "BusStop" | "FootballField"
          STAGE = "materials" | "arch" | "props" | "check" | "restore"
          ONLY = [prop keys]  (props stage, optional)
Plan json keys:
  palette   {name: [r,g,b] linear}
  defs      {name: material spec}   reusable materials for arch/rugs:
            {"ph": id, "target": palette key | [r,g,b], "flatten": 0..1, "size_m", "nor", "roughness", "colour_key"}
            {"flat": [r,g,b], "roughness", "metallic", "emission"}   {"image": file in art/, "emission"}
  materials [ {"objects": [...] | "material": original name, "def": defs key}  |
              {"material": original name, "paint": [r,g,b], "grain": 0.2} ]
  window_views [ {"objects": [...], "hdri": id, "heading": deg, "strength": x} ]
  arch      {"boxes": [{"name","lo","hi","def"}],
             "baseboards": {"def", "height", "walls": [[axis, plane, side, a0, a1]]},
             "windows": [{"axis","plane","side","span","z","curtains": both|left|none,"curtain_def","frame_def"}],
             "images": [{"name","image","wall":[axis,plane,side],"along","z","size":[w,h],"frame_def"|null,"emission"}],
             "rugs": [{"name","x","y","def","h"}],
             "bunting": [{"name","p0","p1","n","colours":[[r,g,b]..],"sag","size"}]}
  props     same as kitchen + "copies": [[x, y, rot], ...] linked duplicates of the first placement
Everything new goes into SET_<Set>/<Set>_Env; material swaps keep obj["orig_mats"].
"""
import json
import math
import os

import bpy
from mathutils import Vector

ART = r"D:\Nexe\Roblox Video 1\08_short\art"
SET = globals()["SET"]
STAGE = globals().get("STAGE", "materials")
ONLY = globals().get("ONLY")
plan = json.load(open(os.path.join(ART, f"{SET.lower()}.json"), encoding="utf-8"))
P = plan.get("palette", {})
DEFS = plan.get("defs", {})
set_col = bpy.data.collections[f"SET_{SET}"]
env = sub_collection(set_col, f"{SET}_Env")
build = json.load(open(bpy.path.abspath("//build.json"), encoding="utf-8"))
ranges = [v["frames"] for v in build["shots"].values() if v["set"] == SET]
report = {"set": SET, "stage": STAGE}
PFX = f"ENV_{SET[:3]}_"


def colour(c):
    return tuple(P[c]) if isinstance(c, str) else tuple(c)


def image_mean_lin(path):
    import numpy as np
    im = bpy.data.images.load(path, check_existing=True)
    px = np.empty(len(im.pixels), dtype=np.float32)
    im.pixels.foreach_get(px)
    return [float(v) for v in px.reshape(-1, 4)[::7, :3].mean(0)]


_made = {}


def mat_def(key):
    if key in _made:
        return _made[key]
    spec = DEFS[key]
    name = PFX + key
    if "ph" in spec:
        tint = None
        if spec.get("target"):
            tex = ph_tex(spec["ph"], "2k", spec.get("colour_key"))
            mean = image_mean_lin(tex["diff"])
            tint = tuple(t / max(m, 1e-3) for t, m in zip(colour(spec["target"]), mean))
        m = pbr_world(name, spec["ph"], size_m=spec.get("size_m"), tint=tint, roughness=spec.get("roughness"),
                      nor=spec.get("nor", 0.6), colour_key=spec.get("colour_key"))
        if spec.get("flatten") and spec.get("target"):
            nt = m.node_tree
            b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
            src = b.inputs["Base Color"].links[0].from_socket
            mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.location = (250, 450)
            mx.inputs[0].default_value = spec["flatten"]
            nt.links.new(src, mx.inputs[6]); mx.inputs[7].default_value = (*colour(spec["target"]), 1)
            nt.links.new(mx.outputs[2], b.inputs["Base Color"])
        if spec.get("emission"):
            bb = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            bb.inputs["Emission Color"].default_value = (*colour(spec.get("target", [1, 1, 1])), 1)
            bb.inputs["Emission Strength"].default_value = spec["emission"]
    elif "image" in spec:
        m = image_mat(name, os.path.join(ART, spec["image"]), roughness=spec.get("roughness", 0.8),
                      emission=spec.get("emission", 0.0))
    else:
        m = flat_mat(name, colour(spec["flat"]), roughness=spec.get("roughness", 0.5),
                     metallic=spec.get("metallic", 0.0), emission=spec.get("emission", 0.0))
    _made[key] = m
    return m


def set_meshes():
    return [o for o in set_col.all_objects if o.type == "MESH" and env.name not in [c.name for c in o.users_collection]
            and not any(c.name.startswith(f"{SET}_Env") for c in o.users_collection)]


# ======================================================================== materials
if STAGE == "materials":
    n = 0
    for spec in plan.get("materials", []):
        if "paint" in spec:
            m = painted_copy(spec["material"], PFX + "Paint_" + spec["material"], colour(spec["paint"]), grain=spec.get("grain", 0.2))
        else:
            m = mat_def(spec["def"])
        if "objects" in spec:
            for on in spec["objects"]:
                o = bpy.data.objects.get(on)
                if o:
                    swap_material(o, m); n += 1
        else:
            for o in set_meshes():
                for i, s in enumerate(o.material_slots):
                    base = json.loads(o["orig_mats"])[i] if "orig_mats" in o else (s.material.name if s.material else None)
                    if base == spec["material"]:
                        swap_material(o, m, i); n += 1
    for wv in plan.get("window_views", []):
        hdri = polyhaven_hdri(wv["hdri"], "2k")
        for on in wv["objects"]:
            o = bpy.data.objects.get(on)
            if o:
                m = window_view_mat(PFX + "View_" + on, hdri, heading_deg=wv.get("heading", 0), strength=wv.get("strength", 1.8))
                swap_material(o, m); n += 1
    report["swaps"] = n

# ======================================================================== arch
if STAGE == "arch":
    arch = sub_collection(env, f"{SET}_Env_Arch")
    clear_collection(arch)
    A = plan.get("arch", {})
    for b in A.get("boxes", []):
        box_obj(PFX + b["name"], b["lo"], b["hi"], mat_def(b["def"]), arch)
    bb = A.get("baseboards")
    if bb:
        m = mat_def(bb["def"]); h = bb.get("height", 0.1); d = 0.015
        for i, (ax, pv, sd, a0, a1) in enumerate(bb["walls"]):
            if ax == "x":
                lo, hi = (min(pv, pv + sd * d), a0, 0), (max(pv, pv + sd * d), a1, h)
            else:
                lo, hi = (a0, min(pv, pv + sd * d), 0), (a1, max(pv, pv + sd * d), h)
            box_obj(f"{PFX}Baseboard_{i}", lo, hi, m, arch)
    for k, w in enumerate(A.get("windows", [])):
        ax, pv, sd = w["axis"], w["plane"], w["side"]
        s0, s1 = w["span"]; z0, z1 = w["z"]
        fm = mat_def(w.get("frame_def", "trim")); dep = w.get("depth", 0.05); t = 0.07

        def wb(nm, a0, a1, zz0, zz1, d=dep, off=0.0):
            lo = (pv + sd * off, a0, zz0) if ax == "x" else (a0, pv + sd * off, zz0)
            hi = (pv + sd * (off + d), a1, zz1) if ax == "x" else (a1, pv + sd * (off + d), zz1)
            return box_obj(f"{PFX}Window{k}_{nm}", [min(p, q) for p, q in zip(lo, hi)], [max(p, q) for p, q in zip(lo, hi)], fm, arch)
        wb("FrameTop", s0 - t, s1 + t, z1, z1 + t); wb("FrameBot", s0 - t, s1 + t, z0 - t, z0)
        wb("FrameL", s0 - t, s0, z0, z1); wb("FrameR", s1, s1 + t, z0, z1)
        nb = w.get("bars", 1)
        for j in range(1, nb + 1):
            m_ = s0 + (s1 - s0) * j / (nb + 1)
            wb(f"BarV{j}", m_ - 0.02, m_ + 0.02, z0, z1, d=0.03)
        wb("BarH", s0, s1, (z0 + z1) / 2 - 0.02, (z0 + z1) / 2 + 0.02, d=0.03)
        if w.get("curtains", "none") != "none":
            cm = mat_def(w["curtain_def"])
            rz = z1 + 0.16
            wb("Rod", s0 - 0.45, s1 + 0.45, rz - 0.012, rz + 0.012, d=0.024, off=0.10)
            panels = [(s0 - 0.28, 0.65), (s1 + 0.28, 0.65)] if w["curtains"] == "both" else [(s0 - 0.28, 0.6)]
            for j, (c, wd) in enumerate(panels):
                cu = curtain_obj(f"{PFX}Window{k}_Curtain{j}", wd, rz - w.get("curtain_bottom", z0 - 0.12), 4, 0.035, cm, arch)
                if ax == "x":
                    cu.location = (pv + sd * 0.13, c, rz); cu.rotation_euler = (0, 0, math.radians(90 if sd > 0 else -90))
                else:
                    cu.location = (c, pv + sd * 0.13, rz); cu.rotation_euler = (0, 0, math.radians(180 if sd > 0 else 0))
    for im in A.get("images", []):
        mat = image_mat(PFX + "Img_" + im["name"], os.path.join(ART, im["image"]), roughness=im.get("roughness", 0.8),
                        emission=im.get("emission", 0.0), alpha=im.get("alpha", True))
        w_, h_ = im["size"]
        p = plane_obj(PFX + "Img_" + im["name"], w_, h_, mat, arch)
        if "loc" in im:   # free-hanging (banners): plane faces -Y rotated by rot degrees about Z
            p.location = im["loc"]; p.rotation_euler = (0, 0, math.radians(im.get("rot", 0)))
            continue
        wall_place(p, im["wall"], im["along"], im["z"], off=im.get("off", 0.012))
        if im.get("frame_def"):
            fm = mat_def(im["frame_def"]); fw = im.get("frame_w", 0.035)
            ax, pv, sd = im["wall"]
            for nm, (a0, a1, zz0, zz1) in {"T": (-w_ / 2 - fw, w_ / 2 + fw, h_ / 2, h_ / 2 + fw),
                                           "B": (-w_ / 2 - fw, w_ / 2 + fw, -h_ / 2 - fw, -h_ / 2),
                                           "L": (-w_ / 2 - fw, -w_ / 2, -h_ / 2, h_ / 2),
                                           "R": (w_ / 2, w_ / 2 + fw, -h_ / 2, h_ / 2)}.items():
                lo = (pv, im["along"] + a0, im["z"] + zz0) if ax == "x" else (im["along"] + a0, pv, im["z"] + zz0)
                hi = (pv + sd * 0.03, im["along"] + a1, im["z"] + zz1) if ax == "x" else (im["along"] + a1, pv + sd * 0.03, im["z"] + zz1)
                box_obj(f"{PFX}Img_{im['name']}_F{nm}", [min(a, b) for a, b in zip(lo, hi)], [max(a, b) for a, b in zip(lo, hi)], fm, arch)
    af = A.get("auto_frames")
    if af:
        # white frames + sills round every window pane that uses af["material"], all in one mesh
        import bmesh as _bm
        fm = mat_def(af["def"]); w_ = af.get("w", 0.08); d_ = af.get("d", 0.06)
        bnd = set_col.get("bounds") or [0, 0, 0, 0]
        cx, cy = (bnd[0] + bnd[2]) / 2, (bnd[1] + bnd[3]) / 2
        bm = _bm.new(); n_win = 0

        def cube(lo, hi):
            r = _bm.ops.create_cube(bm, size=1.0)
            c = [(a_ + b_) / 2 for a_, b_ in zip(lo, hi)]; sz = [max(b_ - a_, 1e-4) for a_, b_ in zip(lo, hi)]
            _bm.ops.scale(bm, vec=sz, verts=r["verts"]); _bm.ops.translate(bm, vec=c, verts=r["verts"])
        for o in set_meshes():
            if not any(sl.material and sl.material.name == af["material"] for sl in o.material_slots) and \
               not ("orig_mats" in o and af["material"] in json.loads(o["orig_mats"])):
                continue
            cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
            lo = Vector([min(c[i] for c in cs) for i in range(3)]); hi = Vector([max(c[i] for c in cs) for i in range(3)])
            ex = hi - lo
            ax = 0 if ex.x < ex.y else 1            # thin horizontal axis = facade normal
            along = 1 - ax
            centre = (lo + hi) / 2
            sd = 1 if (cx, cy)[ax] > centre[ax] else -1
            face = hi[ax] if sd > 0 else lo[ax]
            def B(a0, a1, z0, z1, dd):
                l = [0, 0, z0]; h = [0, 0, z1]
                l[along], h[along] = a0, a1
                l[ax], h[ax] = sorted((face, face + sd * dd))
                cube(l, h)
            a0, a1, z0, z1 = lo[along], hi[along], lo.z, hi.z
            B(a0 - w_, a1 + w_, z1, z1 + w_, d_); B(a0 - w_, a1 + w_, z0 - w_, z0, d_)
            B(a0 - w_, a0, z0, z1, d_); B(a1, a1 + w_, z0, z1, d_)
            B(a0 - 1.6 * w_, a1 + 1.6 * w_, z0 - 1.6 * w_, z0 - w_, d_ * 2.2)      # sill
            n_win += 1
        me = bpy.data.meshes.new(PFX + "WindowFrames")
        bm.to_mesh(me); bm.free()
        me.materials.append(fm)
        ob = bpy.data.objects.new(PFX + "WindowFrames", me); arch.objects.link(ob); ob["env_prop"] = True
        report["window_frames"] = n_win
    for r in A.get("rugs", []):
        box_obj(f"{PFX}Rug_{r['name']}", (r["x"][0], r["y"][0], r.get("z", 0.0)), (r["x"][1], r["y"][1], r.get("z", 0.0) + r.get("h", 0.006)),
                mat_def(r["def"]), arch)
    for bu in A.get("bunting", []):
        bunting_obj(f"{PFX}Bunting_{bu['name']}", bu["p0"], bu["p1"], bu["n"], [colour(c) for c in bu["colours"]],
                    bu.get("sag", 0.25), arch, size=bu.get("size", 0.16))
    report["arch_objects"] = len(arch.all_objects)

# ======================================================================== props
if STAGE == "props":
    props_col = sub_collection(env, f"{SET}_Env_Props")
    path = []
    for f0, f1 in ranges:
        path += cam_path(f0, f1, step=3)
    done, failed = {}, {}
    for spec in plan.get("props", []):
        if ONLY and spec["key"] not in ONLY:
            continue
        name = f"AST_{SET[:3]}_{spec['key']}"
        for old in [o for o in bpy.data.objects if o.name == name or o.name.startswith(name + "_c")]:
            for o in [old] + list(old.children_recursive):
                if o.name in bpy.data.objects:
                    bpy.data.objects.remove(o, do_unlink=True)
        try:
            if spec["src"] == "polyhaven":
                root = polyhaven_model(spec["id"], f"{SET[:3]}_{spec['key']}", props_col, res="1k")
            elif spec["src"] == "blenderkit":
                root = bk_import(spec["id"], f"{SET[:3]}_{spec['key']}", props_col)
            else:
                info = sketchfab_pick(spec["q"], max_faces=spec.get("max_faces", 20000), words=tuple(spec.get("words", ())))
                root = sketchfab_import(info["uid"], f"{SET[:3]}_{spec['key']}", props_col)
            root.name = name
            if spec.get("keep"):
                for o in list(root.children):
                    if spec["keep"] not in o.name:
                        for x in [o] + list(o.children_recursive):
                            bpy.data.objects.remove(x, do_unlink=True)
            if spec.get("drop"):
                for nm in [o.name for o in root.children_recursive]:
                    o = bpy.data.objects.get(nm)
                    if o is None or not any(d in nm for d in spec["drop"]):
                        continue
                    for xn in [o.name] + [c.name for c in o.children_recursive]:
                        x = bpy.data.objects.get(xn)
                        if x is not None:
                            bpy.data.objects.remove(x, do_unlink=True)
            opt = optimize(root, max_faces=spec.get("max_faces", 12000))
            if "hang" in spec:
                hang(root, *spec["hang"][:2], ceiling=spec.get("ceiling", 3.0), longest=spec.get("longest"), height=spec.get("height"))
            elif "wall" in spec:
                on_wall(root, tuple(spec["wall"]), spec["along"], spec["z"], longest=spec.get("longest"),
                        height=spec.get("height"), extra_rot=spec.get("rot", 0))
            else:
                place(root, spec["at"][0], spec["at"][1], z=spec.get("z"), rot_z=spec.get("rot", 0),
                      height=spec.get("height"), longest=spec.get("longest"), width=spec.get("width"),
                      z_from=spec.get("z_from", 1.7))
            tag(root, obstacle=bool(spec.get("floor")))
            roots = [root]
            for j, cp in enumerate(spec.get("copies", [])):
                c = copy_hierarchy(root, f"{name}_c{j}", props_col)
                z = spec.get("z")
                lo, hi = world_bbox(root)
                c.rotation_euler = (0, 0, math.radians(cp[2] if len(cp) > 2 else spec.get("rot", 0)))
                bpy.context.view_layer.update()
                clo, chi = world_bbox(c)
                cc = (clo + chi) / 2
                zz = z if z is not None else surface_z(cp[0], cp[1], spec.get("z_from", 1.7))
                c.location += Vector((cp[0] - cc.x, cp[1] - cc.y, zz - clo.z))
                bpy.context.view_layer.update()
                roots.append(c)
            lo, hi = world_bbox(root)
            done[spec["key"]] = {"faces": opt["faces_after"], "from": opt["faces_before"], "n": len(roots),
                                 "cam_m": min(cam_clearance(r, path)[0] for r in roots) if path else None,
                                 "size": [round(v, 2) for v in (hi - lo)]}
        except Exception as e:
            failed[spec["key"]] = str(e)[:200]
    report["done"], report["failed"] = done, failed

# ======================================================================== check
if STAGE == "check":
    path = []
    for f0, f1 in ranges:
        path += cam_path(f0, f1, step=1)
    roots = [o for o in env.all_objects if o.parent is None]
    near = {}
    for r in roots:
        d, f = cam_clearance(r, path)
        if d < 0.30:
            near[r.name] = {"m": d, "frame": f}
    report["camera_near"] = near
    ov = {}
    for f0, f1 in ranges:
        ov.update(char_overlaps([r for r in roots if "Rug" not in r.name], f0, f1, step=2))
    report["char_overlaps"] = ov
    report["env_faces"] = sum(len(o.data.polygons) for o in env.all_objects if o.type == "MESH")
    report["env_objects"] = len(env.all_objects)

if STAGE == "restore":
    restore_materials(list(set_col.all_objects))

result = report
