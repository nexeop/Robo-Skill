"""Environment dressing helpers (used by 40_<set>_env.py). Load AFTER 10_assets_lib.py:

    exec(open(S + "10_assets_lib.py", encoding="utf-8").read(), g)
    exec(open(S + "41_env_lib.py", encoding="utf-8").read(), g)

What it adds:
- PBR materials from Poly Haven in true world size (dims read from the asset), world-space box mapping,
  optional colour tint, so tiles and planks look the same size on every object.
- Painted versions of existing glTF materials (keeps their normal map and metal parts).
- swap_material(): reversible material swaps (originals kept in obj["orig_mats"]; restore_materials()).
- BlenderKit search/import straight from its web API with the add-on's own login
  (key read from the add-on prefs, never printed). Only free, royalty_free or cc_zero assets.
- optimize(): decimate to a face budget, shrink textures to TEX_PX and save them to assets/opt.
- Placement: surface_z() ray casts down onto counters/tables; place(); hang(); on_wall().
- Safety: cam_path() and cam_clearance() keep props away from the dolly camera; char_overlaps()
  finds props touching any character body part during the shot frames.
"""
import json
import math
import os
import urllib.parse
import urllib.request
import uuid

import bmesh
import bpy
from mathutils import Matrix, Vector

OPT_DIR = os.path.join(ASSETS, "opt")
BK_DIR = os.path.join(ASSETS, "blenderkit")
for _d in (OPT_DIR, BK_DIR):
    os.makedirs(_d, exist_ok=True)
TEX_PX = 1024
BK_ALLOWED = {"royalty_free": "Royalty Free (BlenderKit)", "cc_zero": "CC0 (BlenderKit)"}


# ---------------------------------------------------------------- collections
def sub_collection(parent, name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
    if c.name not in [x.name for x in parent.children]:
        parent.children.link(c)
    return c


def clear_collection(c):
    for o in list(c.all_objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for ch in list(c.children):
        clear_collection(ch)
        bpy.data.collections.remove(ch)


# ---------------------------------------------------------------- materials
def ph_size_m(asset_id, default=2.0):
    try:
        d = polyhaven_info(asset_id).get("dimensions")
        if d:
            return max(d[0], d[1]) / 1000.0
    except Exception:
        pass
    return default


def ph_tex(asset_id, res="2k", colour_key=None):
    """Like polyhaven_texture, but also handles sets that ship colour variants (col_1, col_2...)."""
    f = polyhaven_files(asset_id)
    keys = [colour_key] if colour_key else []
    keys += ["Diffuse"] + sorted(k for k in f if k.lower().startswith("col"))
    out = {}
    for key, alias in [(k, "diff") for k in keys] + [("nor_gl", "nor"), ("Rough", "rough")]:
        if alias in out or key not in f or res not in f[key]:
            continue
        fmt = "jpg" if "jpg" in f[key][res] else ("png" if "png" in f[key][res] else next(iter(f[key][res])))
        url = f[key][res][fmt]["url"]
        out[alias] = download(url, os.path.join(POLYHAVEN_DIR, asset_id, os.path.basename(url)))
    _ph_credit(asset_id)
    return out


def pbr_world(name, asset_id, size_m=None, tint=None, roughness=None, nor=0.6, res="2k",
              rot_deg=0.0, colour_key=None):
    """Poly Haven texture set as a material, box-mapped in WORLD metres (size_m per repeat)."""
    tex = ph_tex(asset_id, res, colour_key)
    size_m = size_m or ph_size_m(asset_id)
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (700, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (400, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    geo = nt.nodes.new("ShaderNodeNewGeometry"); geo.location = (-1000, 0)
    mp = nt.nodes.new("ShaderNodeMapping"); mp.location = (-800, 0)
    mp.inputs["Scale"].default_value = (1 / size_m,) * 3
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot_deg))
    nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])

    def img(path, y, colour=True):
        t = nt.nodes.new("ShaderNodeTexImage"); t.location = (-450, y)
        t.image = bpy.data.images.load(path, check_existing=True)
        t.image.colorspace_settings.name = "sRGB" if colour else "Non-Color"
        t.projection = "BOX"; t.projection_blend = 0.15
        nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
        return t

    d = img(tex["diff"], 300)
    col_out = d.outputs["Color"]
    if tint:
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
        mix.location = (100, 300)
        mix.inputs[0].default_value = 1.0
        nt.links.new(col_out, mix.inputs[6])
        mix.inputs[7].default_value = (*tint, 1)
        col_out = mix.outputs[2]
    nt.links.new(col_out, bsdf.inputs["Base Color"])
    if "rough" in tex and roughness is None:
        r = img(tex["rough"], 0, colour=False)
        nt.links.new(r.outputs["Color"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = 0.55 if roughness is None else roughness
    if "nor" in tex and nor > 0:
        n = img(tex["nor"], -300, colour=False)
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.location = (100, -300)
        nm.inputs["Strength"].default_value = nor
        nt.links.new(n.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    m["env_source"] = f"polyhaven:{asset_id}"
    return m


def painted_copy(src_name, new_name, rgb, roughness=0.42, grain=0.25):
    """Copy of a glTF material repainted in rgb. Keeps its normal map; metal parts (metallic map)
    keep their original colour, so handles stay steel. grain = how much of the old texture shows."""
    src = bpy.data.materials[src_name]
    m = bpy.data.materials.get(new_name)
    if m is None:
        m = src.copy(); m.name = new_name
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    for n in [n for n in nt.nodes if n.name.startswith("ENV_")]:
        nt.nodes.remove(n)
    base_link = bsdf.inputs["Base Color"].links
    orig = base_link[0].from_socket if base_link else None
    paint = nt.nodes.new("ShaderNodeRGB"); paint.name = "ENV_Paint"; paint.location = (-300, 600)
    paint.outputs[0].default_value = (*rgb, 1)
    col = paint.outputs[0]
    if orig is not None:
        bw = nt.nodes.new("ShaderNodeRGBToBW"); bw.name = "ENV_BW"; bw.location = (-300, 450)
        nt.links.new(orig, bw.inputs[0])
        ov = nt.nodes.new("ShaderNodeMix"); ov.name = "ENV_Grain"; ov.data_type = "RGBA"
        ov.blend_type = "OVERLAY"; ov.location = (-100, 600)
        ov.inputs[0].default_value = grain
        nt.links.new(paint.outputs[0], ov.inputs[6])
        nt.links.new(bw.outputs[0], ov.inputs[7])
        col = ov.outputs[2]
        met = bsdf.inputs["Metallic"].links
        if met:
            keep = nt.nodes.new("ShaderNodeMix"); keep.name = "ENV_KeepMetal"; keep.data_type = "RGBA"
            keep.location = (100, 600)
            nt.links.new(met[0].from_socket, keep.inputs[0])
            nt.links.new(col, keep.inputs[6])
            nt.links.new(orig, keep.inputs[7])
            col = keep.outputs[2]
    nt.links.new(col, bsdf.inputs["Base Color"])
    if not bsdf.inputs["Roughness"].links:
        bsdf.inputs["Roughness"].default_value = roughness
    m["env_source"] = f"painted:{src_name}"
    return m


def flat_mat(name, rgb, roughness=0.5, metallic=0.0, emission=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = roughness
    b.inputs["Metallic"].default_value = metallic
    if emission:
        b.inputs["Emission Color"].default_value = (*rgb, 1)
        b.inputs["Emission Strength"].default_value = emission
    m.diffuse_color = (*rgb, 1)
    return m


def image_mat(name, path, roughness=0.8, emission=0.0, alpha=False):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (500, 0)
    b = nt.nodes.new("ShaderNodeBsdfPrincipled"); b.location = (200, 0)
    nt.links.new(b.outputs[0], out.inputs[0])
    t = nt.nodes.new("ShaderNodeTexImage"); t.location = (-200, 0)
    t.image = bpy.data.images.load(path, check_existing=True)
    t.image.reload()
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    if alpha:
        nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
    if emission:
        nt.links.new(t.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emission
    b.inputs["Roughness"].default_value = roughness
    return m


def window_view_mat(name, hdri_path, heading_deg=0.0, strength=1.0, tint=(1, 1, 1)):
    """Exterior seen through a window: the HDRI sampled along the camera ray, so the view moves
    with real parallax as the camera dollies. Emissive, like the old sky planes."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (600, 0)
    em = nt.nodes.new("ShaderNodeEmission"); em.location = (350, 0)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs[0], out.inputs[0])
    geo = nt.nodes.new("ShaderNodeNewGeometry"); geo.location = (-800, 0)
    neg = nt.nodes.new("ShaderNodeVectorMath"); neg.operation = "SCALE"; neg.location = (-600, 0)
    neg.inputs["Scale"].default_value = -1.0
    nt.links.new(geo.outputs["Incoming"], neg.inputs[0])
    rot = nt.nodes.new("ShaderNodeVectorRotate"); rot.rotation_type = "Z_AXIS"; rot.location = (-400, 0)
    rot.inputs["Angle"].default_value = math.radians(heading_deg)
    nt.links.new(neg.outputs[0], rot.inputs["Vector"])
    env = nt.nodes.new("ShaderNodeTexEnvironment"); env.location = (-150, 0)
    env.image = bpy.data.images.load(hdri_path, check_existing=True)
    nt.links.new(rot.outputs[0], env.inputs["Vector"])
    mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"
    mul.location = (100, 0); mul.inputs[0].default_value = 1.0
    nt.links.new(env.outputs["Color"], mul.inputs[6])
    mul.inputs[7].default_value = (*tint, 1)
    nt.links.new(mul.outputs[2], em.inputs["Color"])
    return m


def swap_material(obj, new_mat, slot=None):
    """Assign new_mat to every slot (or one slot). The first swap stores the originals."""
    if "orig_mats" not in obj:
        obj["orig_mats"] = json.dumps([s.material.name if s.material else None for s in obj.material_slots])
    slots = range(len(obj.material_slots)) if slot is None else [slot]
    for i in slots:
        obj.material_slots[i].link = "OBJECT"
        obj.material_slots[i].material = new_mat


def restore_materials(objs):
    for o in objs:
        if "orig_mats" in o:
            for i, n in enumerate(json.loads(o["orig_mats"])):
                if i < len(o.material_slots):
                    o.material_slots[i].material = bpy.data.materials.get(n) if n else None
                    o.material_slots[i].link = "DATA"
            del o["orig_mats"]


# ---------------------------------------------------------------- BlenderKit
def _bk_key():
    for name, a in bpy.context.preferences.addons.items():
        if "blenderkit" in name:
            return a.preferences.api_key
    raise RuntimeError("BlenderKit add-on not found")


def _bk_json(url):
    h = dict(UA); h["Authorization"] = "Bearer " + _bk_key()
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=60) as r:
        return json.load(r)


def bk_search(query, asset_type="model", max_faces=40000, count=10):
    q = f"{query} asset_type:{asset_type} is_free:true order:-score"
    r = _bk_json("https://www.blenderkit.com/api/v1/search/?" + urllib.parse.urlencode({"query": q, "page_size": count}))
    out = []
    for a in r.get("results", []):
        faces = (a.get("dictParameters") or {}).get("faceCount") or 0
        if a.get("license") in BK_ALLOWED and a.get("isFree") and (not faces or faces <= max_faces):
            out.append({"id": a["assetBaseId"], "name": a["name"], "faces": faces,
                        "author": (a.get("author") or {}).get("fullName"), "license": a["license"]})
    return out


def bk_import(base_id, label, collection, res="resolution_1K"):
    """Download a free BlenderKit model (.blend) and append its objects under AST_<label>."""
    r = _bk_json("https://www.blenderkit.com/api/v1/search/?" + urllib.parse.urlencode({"query": f"asset_base_id:{base_id}"}))
    a = r["results"][0]
    if a.get("license") not in BK_ALLOWED or not a.get("isFree"):
        raise RuntimeError(f"Refused BlenderKit {base_id}: licence {a.get('license')}, free={a.get('isFree')}")
    folder = os.path.join(BK_DIR, base_id)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "asset.blend")
    if not os.path.exists(path):
        files = {f["fileType"]: f for f in a["files"]}
        f = files.get(res) or files.get("resolution_1K") or files["blend"]
        d = _bk_json(f["downloadUrl"] + "?" + urllib.parse.urlencode({"scene_uuid": str(uuid.uuid4())}))
        download(d["filePath"], path)
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = list(src.objects)
    root = bpy.data.objects.new(f"AST_{label}", None)
    collection.objects.link(root)
    new = [o for o in dst.objects if o is not None]
    for o in new:
        collection.objects.link(o)
    for o in new:
        if o.parent is None:
            o.parent = root
    for o in list(new):
        if o.type in ("CAMERA", "LIGHT"):
            bpy.data.objects.remove(o, do_unlink=True)
    root["asset_label"] = label
    author = (a.get("author") or {}).get("fullName") or "BlenderKit author"
    record_credit(f"blenderkit:{base_id}", source="BlenderKit", name=a["name"], author=author,
                  license=BK_ALLOWED[a["license"]], url=f"https://www.blenderkit.com/asset-gallery-detail/{a.get('id', base_id)}/")
    return root


# ---------------------------------------------------------------- optimisation
def mesh_children(root):
    return [o for o in [root] + list(root.children_recursive) if o.type == "MESH"]


def face_count(root):
    return sum(len(o.data.polygons) for o in mesh_children(root))


def optimize(root, max_faces=12000, tex_px=TEX_PX):
    """Decimate every mesh under root so the total fits max_faces; shrink its images to tex_px."""
    before = face_count(root)
    if before > max_faces:
        ratio = max(0.02, max_faces / before)
        done = set()
        for o in mesh_children(root):
            if o.data.name in done or len(o.data.polygons) < 60:
                continue
            done.add(o.data.name)
            if o.data.users > 1:
                o.data = o.data.copy()
            mod = o.modifiers.new("ENV_Decimate", "DECIMATE")
            mod.ratio = ratio
            mod.use_collapse_triangulate = False
            dg = bpy.context.evaluated_depsgraph_get()
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            o.modifiers.remove(mod)
            old = o.data
            o.data = me
            if old.users == 0:
                bpy.data.meshes.remove(old)
    imgs = set()
    for o in mesh_children(root):
        for s in o.material_slots:
            if s.material and s.material.use_nodes:
                for n in s.material.node_tree.nodes:
                    if n.type == "TEX_IMAGE" and n.image:
                        imgs.add(n.image)
    shrunk = 0
    for im in imgs:
        w, h = im.size
        if max(w, h) > tex_px and not im.name.startswith("ENVOPT_"):
            s = tex_px / max(w, h)
            im.scale(max(1, int(w * s)), max(1, int(h * s)))
            path = os.path.join(OPT_DIR, bpy.path.clean_name(im.name) + ".png")
            im.filepath_raw = path
            im.file_format = "PNG"
            im.save()
            im.name = "ENVOPT_" + im.name
            shrunk += 1
    return {"faces_before": before, "faces_after": face_count(root), "images_shrunk": shrunk}


# ---------------------------------------------------------------- placement
def _ignored(o, ignore_prefixes):
    return any(o.name.startswith(p) for p in ignore_prefixes) or any(
        c.name.startswith("CHR_") for c in o.users_collection)


def surface_z(x, y, z_from=1.7, z_min=-0.1, ignore=("NAV_", "KL_", "AST_")):
    """Top surface under (x, y), ray cast down from z_from, ignoring characters and NAV planes."""
    dg = bpy.context.evaluated_depsgraph_get()
    sc = bpy.context.scene
    o = Vector((x, y, z_from))
    for _ in range(12):
        hit, loc, nor, idx, ob, _m = sc.ray_cast(dg, o, Vector((0, 0, -1)))
        if not hit or loc.z < z_min:
            return 0.0
        if _ignored(ob, ignore) or nor.z < 0.3:
            o = loc - Vector((0, 0, 0.002)); continue
        return loc.z
    return 0.0


def place(root, x, y, z=None, rot_z=0.0, height=None, longest=None, width=None, z_from=1.7, lift=0.0):
    if z is None:
        z = surface_z(x, y, z_from)
    fit(root, height=height, longest=longest, width=width, loc=(x, y, z + lift), rot_z=rot_z)
    return root


def hang(root, x, y, ceiling=3.0, drop=None, longest=None, height=None):
    """Hang from the ceiling: top of the object touches the ceiling."""
    fit(root, height=height, longest=longest, loc=(x, y, 0), rot_z=0)
    lo, hi = world_bbox(root)
    root.location.z += ceiling - hi.z
    bpy.context.view_layer.update()
    return root


def on_wall(root, wall, along, z_centre, longest=None, height=None, gap=0.005, extra_rot=0.0):
    """Mount on a wall. wall = ('x', -4.5, +1) means the plane x=-4.5 with the room on the +x side.
    Assumes the model's front faces Blender -Y (glTF default); extra_rot fixes models that don't."""
    axis, plane, side = wall
    rot = {("y", -1): 0, ("x", 1): 90, ("y", 1): 180, ("x", -1): -90}[(axis, side)] + extra_rot
    fit(root, height=height, longest=longest, loc=(0, 0, 0), rot_z=rot)
    lo, hi = world_bbox(root)
    c = (lo + hi) / 2
    if axis == "x":
        back = lo.x if side > 0 else hi.x
        root.location.x += plane + side * gap - back
        root.location.y += along - c.y
    else:
        back = lo.y if side > 0 else hi.y
        root.location.y += plane + side * gap - back
        root.location.x += along - c.x
    root.location.z += z_centre - c.z
    bpy.context.view_layer.update()
    return root


def tag(root, **kw):
    for o in [root] + list(root.children_recursive):
        o["env_prop"] = True
        for k, v in kw.items():
            o[k] = v


# ---------------------------------------------------------------- safety checks
def cam_path(f0, f1, step=2, cam_name="Dolly_Camera"):
    sc = bpy.context.scene
    cur = sc.frame_current
    cam = bpy.data.objects[cam_name]
    pts = []
    for f in range(f0, f1 + 1, step):
        sc.frame_set(f)
        pts.append((f, cam.matrix_world.translation.copy()))
    sc.frame_set(cur)
    return pts


def _box_dist(p, lo, hi):
    d = Vector((max(lo.x - p.x, 0, p.x - hi.x), max(lo.y - p.y, 0, p.y - hi.y), max(lo.z - p.z, 0, p.z - hi.z)))
    return d.length


def cam_clearance(root, path):
    lo, hi = world_bbox(root)
    best = min(((_box_dist(p, lo, hi), f) for f, p in path), key=lambda t: t[0])
    return round(best[0], 3), best[1]


def char_parts():
    return [o for c in bpy.data.collections if c.name.startswith("CHR_") for o in c.all_objects
            if o.type == "MESH" and not o.hide_render]


def char_overlaps(roots, f0, f1, step=3, pad=0.01):
    """Props whose bounding box meets a character body part's box during frames f0..f1."""
    sc = bpy.context.scene
    cur = sc.frame_current
    boxes = {r.name: world_bbox(r) for r in roots}
    parts = char_parts()
    hits = {}
    for f in range(f0, f1 + 1, step):
        sc.frame_set(f)
        for p in parts:
            if p.hide_get():
                continue
            cs = [p.matrix_world @ Vector(c) for c in p.bound_box]
            plo = Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs)))
            phi = Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs)))
            for n, (lo, hi) in boxes.items():
                if all(lo[i] - pad < phi[i] and plo[i] < hi[i] + pad for i in range(3)):
                    hits.setdefault(n, set()).add(f"{p.name}@{f}")
    sc.frame_set(cur)
    return {k: sorted(v)[:4] for k, v in hits.items()}


# ================================================================ shared builders (sets)
def box_obj(name, lo, hi, mat, col):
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


def plane_obj(name, w, h, mat, col):
    me = bpy.data.meshes.new(name)
    hw, hh = w / 2, h / 2
    me.from_pydata([(-hw, 0, -hh), (hw, 0, -hh), (hw, 0, hh), (-hw, 0, hh)], [], [(0, 1, 2, 3)])
    me.uv_layers.new(name="UVMap")
    for li, uv in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        me.uv_layers[0].data[li].uv = uv
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    o.data.materials.append(mat)
    o["env_prop"] = True
    return o


WALL_ROT = {("y", -1): 0, ("x", 1): 90, ("y", 1): 180, ("x", -1): -90}


def wall_place(o, wall, along, z, off=0.012):
    axis, pv, sd = wall
    o.rotation_euler = (0, 0, math.radians(WALL_ROT[(axis, sd)]))
    o.location = (pv + sd * off, along, z) if axis == "x" else (along, pv + sd * off, z)


def curtain_obj(name, width, height, folds, depth, mat, col):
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


def bunting_obj(name, p0, p1, n, colours, sag, col, size=0.16):
    """Pennant garland between two points: a thin string plus n triangular flags."""
    p0, p1 = Vector(p0), Vector(p1)
    bm = bmesh.new()
    mats = []
    for i, c in enumerate(colours):
        mats.append(flat_mat(f"ENV_Bunting_{c[0]:.2f}_{c[1]:.2f}_{c[2]:.2f}", c, roughness=0.7))
    mats.append(flat_mat("ENV_BuntingString", (0.9, 0.9, 0.85), roughness=0.6))
    d = (p1 - p0)
    side = d.cross(Vector((0, 0, 1)))
    side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0))
    def pt(t):
        return p0 + d * t - Vector((0, 0, sag * 4 * t * (1 - t)))
    segs = 24
    prev = None
    for k in range(segs + 1):
        a = pt(k / segs)
        if prev is not None:
            seg = bmesh.ops.create_cone(bm, cap_ends=False, segments=5, radius1=0.004, radius2=0.004, depth=(a - prev).length)
            rot = (a - prev).to_track_quat("Z", "Y").to_matrix().to_4x4()
            bmesh.ops.transform(bm, matrix=Matrix.Translation((a + prev) / 2) @ rot, verts=seg["verts"])
            for f in {f for v in seg["verts"] for f in v.link_faces}:
                f.material_index = len(mats) - 1
        prev = a
    along = d.normalized()
    for i in range(n):
        t = (i + 0.5) / n
        c = pt(t)
        w = size * 0.5
        v0 = bm.verts.new(c - along * w); v1 = bm.verts.new(c + along * w)
        v2 = bm.verts.new(c - Vector((0, 0, size * 1.2)) + side * 0.01)
        f = bm.faces.new((v0, v1, v2))
        f.material_index = i % (len(mats) - 1)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    for m in mats:
        me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    o["env_prop"] = True
    return o


def copy_hierarchy(root, name, col):
    """Linked duplicate (shares mesh data) of an imported asset root and its children."""
    new_root = root.copy()
    new_root.name = name
    col.objects.link(new_root)
    mapping = {root: new_root}
    for o in root.children_recursive:
        c = o.copy()
        col.objects.link(c)
        mapping[o] = c
    for o, c in mapping.items():
        if o is not root and o.parent in mapping:
            c.parent = mapping[o.parent]
            c.matrix_parent_inverse = o.matrix_parent_inverse.copy()
    return new_root
