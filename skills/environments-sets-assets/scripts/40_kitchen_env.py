"""Kitchen environment upgrade (scene 1, shots SH01-SH05): PBR materials, window views, architecture
details, story set dressing and optimised props, all driven by art/kitchen.json.

Run in stages (each is safe to re-run; it rebuilds only its own part):
    STAGE = "materials"  floor, walls, ceiling, counter tops, painted cabinets, window views
    STAGE = "arch"       backsplash, baseboards, window frames + curtains, chalkboard sign,
                         fridge drawings, rugs
    STAGE = "props"      download (Poly Haven / BlenderKit / Sketchfab), optimise, place.
                         ONLY = ["key", ...] limits it to some props (default: all)
    STAGE = "check"      camera clearance + character overlap report for every env object
    STAGE = "restore"    put every original material back (props/arch stay; delete
                         the Kitchen_Env collection to remove them)
Nothing that existed before is deleted or edited: materials are swapped per object (originals in
obj["orig_mats"]), new objects live in SET_Kitchen/Kitchen_Env.
"""
import json
import math
import os

import bmesh
import bpy
from mathutils import Vector

S = r"D:\Nexe\Roblox Video 1\08_short\scripts" + os.sep
ART = r"D:\Nexe\Roblox Video 1\08_short\art"
STAGE = globals().get("STAGE", "materials")
ONLY = globals().get("ONLY")
F0, F1 = 1, 188

plan = json.load(open(os.path.join(ART, "kitchen.json"), encoding="utf-8"))
P = plan["palette"]
MAT = plan["materials"]
A = plan["arch"]

set_col = bpy.data.collections["SET_Kitchen"]
env = sub_collection(set_col, "Kitchen_Env")
report = {"stage": STAGE}


def obj(n):
    return bpy.data.objects[n]


def image_mean_lin(path):
    import numpy as np
    im = bpy.data.images.load(path, check_existing=True)
    px = np.empty(len(im.pixels), dtype=np.float32)
    im.pixels.foreach_get(px)
    px = px.reshape(-1, 4)[::7, :3]
    return [float(v) for v in px.mean(0)]


def ph_mat(name, spec):
    tint = None
    if spec.get("target"):
        tex = ph_tex(spec["ph"], "2k", spec.get("colour_key"))
        mean = image_mean_lin(tex["diff"])
        tgt = P[spec["target"]]
        tint = tuple(t / max(m, 1e-3) for t, m in zip(tgt, mean))
    m = pbr_world(name, spec["ph"], size_m=spec.get("size_m"), tint=tint,
                  roughness=spec.get("roughness"), nor=spec.get("nor", 0.6),
                  colour_key=spec.get("colour_key"))
    if spec.get("flatten") and spec.get("target"):
        # keep only some of the texture's colour blotches: mix towards the flat palette colour
        nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        src = b.inputs["Base Color"].links[0].from_socket
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.location = (250, 450)
        mx.inputs[0].default_value = spec["flatten"]
        nt.links.new(src, mx.inputs[6])
        mx.inputs[7].default_value = (*P[spec["target"]], 1)
        nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    return m


def box(name, lo, hi, mat, col):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    o.location = [(a + b) / 2 for a, b in zip(lo, hi)]
    o.scale = [max(b - a, 1e-4) for a, b in zip(lo, hi)]
    o.data.materials.append(mat)
    o["env_prop"] = True
    return o


def plane(name, w, h, mat, col, uv=True):
    me = bpy.data.meshes.new(name)
    hw, hh = w / 2, h / 2
    me.from_pydata([(-hw, 0, -hh), (hw, 0, -hh), (hw, 0, hh), (-hw, 0, hh)], [], [(0, 1, 2, 3)])
    me.uv_layers.new(name="UVMap")
    for li, (u, v) in zip(range(4), [(0, 0), (1, 0), (1, 1), (0, 1)]):
        me.uv_layers[0].data[li].uv = (u, v)
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    o.data.materials.append(mat)
    o["env_prop"] = True
    return o


def wall_frame(axis, plane_v, side, along, z, rot_extra=0.0):
    """Location + rotation for a plane facing into the room (plane() faces -Y by default)."""
    rot = {("y", -1): 0, ("x", 1): 90, ("y", 1): 180, ("x", -1): -90}[(axis, side)] + rot_extra
    if axis == "x":
        loc = (plane_v + side * 0.012, along, z)
    else:
        loc = (along, plane_v + side * 0.012, z)
    return loc, (math.radians(90) * 0, 0, math.radians(rot))


def curtain_mesh(name, width, height, folds, depth, mat, col):
    """Wavy fabric panel (front faces -Y), top edge at z=0, hanging down."""
    nx, nz = folds * 8, 6
    verts, faces = [], []
    for j in range(nz + 1):
        z = -height * j / nz
        for i in range(nx + 1):
            x = width * i / nx - width / 2
            y = depth * math.sin(i / nx * folds * 2 * math.pi) * (1 + 0.25 * j / nz)
            verts.append((x, y, z))
    for j in range(nz):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    o.data.materials.append(mat)
    o["env_prop"] = True
    return o


# ======================================================================== materials
if STAGE == "materials":
    m_floor = ph_mat("ENV_K_Floor", MAT["floor"])
    for n in MAT["floor"]["objects"]:
        swap_material(obj(n), m_floor)
    m_wall = ph_mat("ENV_K_Walls", MAT["walls"])
    for n in MAT["walls"]["objects"]:
        swap_material(obj(n), m_wall)
    m_ceil = ph_mat("ENV_K_Ceiling", MAT["ceiling"])
    for n in MAT["ceiling"]["objects"]:
        swap_material(obj(n), m_ceil)

    m_top = ph_mat("ENV_K_CounterTop", MAT["counter"])
    up = painted_copy(MAT["upper_cab"]["material"], "ENV_K_CabUpper", P["upper_cabinets"], grain=0.18)
    low = painted_copy(MAT["lower_cab"]["material"], "ENV_K_CabLower", P["lower_cabinets"], grain=0.22)
    swapped = {"top": 0, "upper": 0, "lower": 0}
    for o in set_col.all_objects:
        if o.type != "MESH":
            continue
        for i, s in enumerate(o.material_slots):
            if not s.material:
                continue
            base = json.loads(o["orig_mats"])[i] if "orig_mats" in o else s.material.name
            if base == MAT["counter"]["material"]:
                swap_material(o, m_top, i); swapped["top"] += 1
            elif base == MAT["upper_cab"]["material"]:
                swap_material(o, up, i); swapped["upper"] += 1
            elif base == MAT["lower_cab"]["material"]:
                swap_material(o, low, i); swapped["lower"] += 1

    hdri = polyhaven_hdri(MAT["window_view"]["hdri"], "2k")
    for w in A["windows"]:
        m = window_view_mat(f"ENV_K_View_{w['obj']}", hdri, heading_deg=w["heading"],
                            strength=MAT["window_view"]["strength"])
        swap_material(obj(w["obj"]), m)
    report["swapped"] = swapped

# ======================================================================== arch
if STAGE == "arch":
    arch = sub_collection(env, "Kitchen_Env_Arch")
    clear_collection(arch)
    white = flat_mat("ENV_K_Trim", P["trim"], roughness=0.35)
    m_back = ph_mat("ENV_K_Backsplash", MAT["backsplash"])
    for i, b in enumerate(A["backsplash"]):
        box(f"ENV_K_Backsplash_{i}", (b["x"][0], b["y"] - 0.006, b["z"][0]), (b["x"][1], b["y"] + 0.006, b["z"][1]), m_back, arch)

    # baseboards on the four inner wall faces
    bh, bd = A["baseboard"]["height"], A["baseboard"]["depth"]
    box("ENV_K_Baseboard_N", (-4.5, 4.5 - bd, 0), (4.5, 4.5, bh), white, arch)
    box("ENV_K_Baseboard_S", (-4.5, -4.5, 0), (4.5, -4.5 + bd, bh), white, arch)
    box("ENV_K_Baseboard_E", (4.5 - bd, -4.5, 0), (4.5, 4.5, bh), white, arch)
    box("ENV_K_Baseboard_W", (-4.5, -4.5, 0), (-4.5 + bd, 4.5, bh), white, arch)

    # windows: frame, cross bars, rod and curtains
    m_curt = ph_mat("ENV_K_Curtain", MAT["curtain"])
    rod_mat = flat_mat("ENV_K_Rod", (0.55, 0.42, 0.25), roughness=0.3, metallic=0.8)
    for k, w in enumerate(A["windows"]):
        ax, pv, sd = w["axis"], w["plane"], w["side"]
        s0, s1 = w["span"]; z0, z1 = w["z"]
        dep = 0.05 if k == 0 else 0.02
        t = 0.07

        def wb(nm, a0, a1, zz0, zz1, d=dep, off=0.0):
            if ax == "x":
                lo = (pv + sd * off, a0, zz0); hi = (pv + sd * (off + d), a1, zz1)
            else:
                lo = (a0, pv + sd * off, zz0); hi = (a1, pv + sd * (off + d), zz1)
            lo, hi = [min(p, q) for p, q in zip(lo, hi)], [max(p, q) for p, q in zip(lo, hi)]
            return box(f"ENV_K_Window{k}_{nm}", lo, hi, white, arch)

        wb("FrameTop", s0 - t, s1 + t, z1, z1 + t)
        wb("FrameL", s0 - t, s0, z0, z1)
        wb("FrameR", s1, s1 + t, z0, z1)
        mid = (s0 + s1) / 2
        wb("BarV", mid - 0.02, mid + 0.02, z0, z1, d=0.03)
        wb("BarH", s0, s1, (z0 + z1) / 2 - 0.02, (z0 + z1) / 2 + 0.02, d=0.03)
        # rod
        rz = z1 + 0.16
        r0, r1 = (s0 - 0.45, s1 + 0.45) if w["curtains"] == "both" else (s0 - 0.45, s1 + 0.05)
        wb("Rod", r0, r1, rz - 0.012, rz + 0.012, d=0.024, off=0.10)
        # curtains (cafe length, to 12 cm under the sill)
        panels = []
        if w["curtains"] == "both":
            panels = [(s0 - 0.25, 0.62), (s1 + 0.25, 0.62)]
        else:
            panels = [(s0 - 0.22, 0.55)]
        for j, (c, wd) in enumerate(panels):
            cu = curtain_mesh(f"ENV_K_Window{k}_Curtain{j}", wd, rz - (z0 - 0.12), 4, 0.035, m_curt, arch)
            if ax == "x":
                cu.location = (pv + sd * 0.13, c, rz)
                cu.rotation_euler = (0, 0, math.radians(90 if sd > 0 else -90))
            else:
                cu.location = (c, pv + sd * 0.13, rz)
                cu.rotation_euler = (0, 0, math.radians(180 if sd > 0 else 0))
        if w["curtains"] == "left_valance":
            va = curtain_mesh(f"ENV_K_Window{k}_Valance", (s1 - s0) + 0.3, 0.22, 6, 0.025, m_curt, arch)
            if ax == "x":
                va.location = (pv + sd * 0.12, mid, rz); va.rotation_euler = (0, 0, math.radians(90 if sd > 0 else -90))
            else:
                va.location = (mid, pv + sd * 0.12, rz); va.rotation_euler = (0, 0, math.radians(180 if sd > 0 else 0))

    # chalkboard story sign
    sg = A["sign"]
    board = image_mat("ENV_K_Chalkboard", os.path.join(ART, sg["image"]), roughness=0.85)
    wood = flat_mat("ENV_K_SignFrame", P["chalkboard_frame"], roughness=0.5)
    sw, sh_ = sg["size"]
    ax, pv, sd = sg["wall"]
    loc, rot = wall_frame(ax, pv, sd, sg["along"], sg["z"])
    p = plane("ENV_K_Sign_Rules", sw, sh_, board, arch)
    p.location = loc; p.rotation_euler = rot
    fw = 0.04
    for nm, (a0, a1, zz0, zz1) in {"T": (-sw / 2 - fw, sw / 2 + fw, sh_ / 2, sh_ / 2 + fw),
                                   "B": (-sw / 2 - fw, sw / 2 + fw, -sh_ / 2 - fw, -sh_ / 2),
                                   "L": (-sw / 2 - fw, -sw / 2, -sh_ / 2, sh_ / 2),
                                   "R": (sw / 2, sw / 2 + fw, -sh_ / 2, sh_ / 2)}.items():
        if ax == "x":
            lo = (pv, sg["along"] + a0, sg["z"] + zz0); hi = (pv + sd * 0.03, sg["along"] + a1, sg["z"] + zz1)
        else:
            lo = (sg["along"] + a0, pv, sg["z"] + zz0); hi = (sg["along"] + a1, pv + sd * 0.03, sg["z"] + zz1)
        box(f"ENV_K_Sign_Frame{nm}", [min(a, b) for a, b in zip(lo, hi)], [max(a, b) for a, b in zip(lo, hi)], wood, arch)
    tray = box("ENV_K_Sign_Tray", (pv, sg["along"] - sw / 2, sg["z"] - sh_ / 2 - 0.06),
               (pv + sd * 0.07, sg["along"] + sw / 2, sg["z"] - sh_ / 2 - 0.04), wood, arch)

    # fridge drawings with magnets
    fy = A["fridge_front_y"]
    mag_cols = [(0.9, 0.1, 0.1), (0.1, 0.45, 0.9), (1.0, 0.75, 0.05), (0.1, 0.7, 0.25)]
    for i, fa in enumerate(A["fridge_art"]):
        m = image_mat(f"ENV_K_FridgeArt{i}", os.path.join(ART, fa["image"]), roughness=0.9)
        ar = 1100 / 800
        p = plane(f"ENV_K_FridgeArt{i}", fa["w"], fa["w"] * ar, m, arch)
        p.location = (fa["x"], fy - 0.002, fa["z"])
        p.rotation_euler = (0, math.radians(fa["rot"]), 0)
        for j in range(2):
            mm = flat_mat(f"ENV_K_Magnet{(i * 2 + j) % 4}", mag_cols[(i * 2 + j) % 4], roughness=0.3)
            bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.018, depth=0.012,
                                                location=(fa["x"] + (j - 0.5) * fa["w"] * 0.7, fy - 0.008, fa["z"] + fa["w"] * ar / 2 - 0.02),
                                                rotation=(math.radians(90), 0, 0))
            mg = bpy.context.active_object
            mg.name = f"ENV_K_Magnet_{i}_{j}"
            for c in list(mg.users_collection):
                c.objects.unlink(mg)
            arch.objects.link(mg)
            mg.data.materials.append(mm)
            mg["env_prop"] = True

    # rugs (5 mm thick, rounded look from the texture only)
    for r in A["rugs"]:
        m = ph_mat(f"ENV_K_Rug_{r['name']}", MAT[r["mat"]])
        box(f"ENV_K_Rug_{r['name']}", (r["x"][0], r["y"][0], 0.0), (r["x"][1], r["y"][1], 0.006), m, arch)
    report["arch_objects"] = len(arch.all_objects)

# ======================================================================== props
if STAGE == "props":
    props_col = sub_collection(env, "Kitchen_Env_Props")
    path = cam_path(F0, F1, step=2)
    done, failed = {}, {}
    for spec in plan["props"]:
        if ONLY and spec["key"] not in ONLY:
            continue
        name = f"AST_K_{spec['key']}"
        old = bpy.data.objects.get(name)
        if old:
            for o in [old] + list(old.children_recursive):
                bpy.data.objects.remove(o, do_unlink=True)
        try:
            if spec["src"] == "polyhaven":
                root = polyhaven_model(spec["id"], f"K_{spec['key']}", props_col, res="1k")
            elif spec["src"] == "blenderkit":
                root = bk_import(spec["id"], f"K_{spec['key']}", props_col)
            else:
                info = sketchfab_pick(spec["q"], max_faces=spec.get("max_faces", 20000), words=tuple(spec.get("words", ())))
                root = sketchfab_import(info["uid"], f"K_{spec['key']}", props_col)
            root.name = name
            if spec.get("keep") or spec.get("drop"):
                for o in list(root.children):
                    if (spec.get("keep") and spec["keep"] not in o.name) or any(d in o.name for d in spec.get("drop", [])):
                        for x in [o] + list(o.children_recursive):
                            bpy.data.objects.remove(x, do_unlink=True)
            opt = optimize(root, max_faces=spec.get("max_faces", 12000))
            if "hang" in spec:
                hang(root, *spec["hang"], longest=spec.get("longest"), height=spec.get("height"))
            elif "wall" in spec:
                on_wall(root, tuple(spec["wall"]), spec["along"], spec["z"], longest=spec.get("longest"),
                        height=spec.get("height"), extra_rot=spec.get("rot", 0))
            else:
                place(root, spec["at"][0], spec["at"][1], z=spec.get("z"), rot_z=spec.get("rot", 0),
                      height=spec.get("height"), longest=spec.get("longest"), z_from=spec.get("z_from", 1.7))
            tag(root, obstacle=bool(spec.get("floor")))
            lo, hi = world_bbox(root)
            done[spec["key"]] = {"faces": opt["faces_after"], "from": opt["faces_before"],
                                 "cam_m": cam_clearance(root, path)[0],
                                 "box": [[round(v, 2) for v in lo], [round(v, 2) for v in hi]]}
        except Exception as e:
            failed[spec["key"]] = str(e)[:200]
    report["done"], report["failed"] = done, failed

# ======================================================================== check
if STAGE == "check":
    path = cam_path(F0, F1, step=1)
    roots = [o for o in env.all_objects if o.parent is None]
    near = {}
    for r in roots:
        d, f = cam_clearance(r, path)
        if d < 0.30:
            near[r.name] = {"m": d, "frame": f}
    report["camera_near"] = near
    report["char_overlaps"] = char_overlaps([r for r in roots if "Rug" not in r.name], F0, F1, step=2)
    report["env_faces"] = sum(len(o.data.polygons) for o in env.all_objects if o.type == "MESH")
    report["env_objects"] = len(env.all_objects)

if STAGE == "restore":
    restore_materials(list(set_col.all_objects))

result = report
