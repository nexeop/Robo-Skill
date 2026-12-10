"""Asset helpers for the sets: download, licence check, import, fit to size, credits.

Allowed sources (all monetizable):
- Sketchfab: only "CC Attribution" (by) or "CC0" (cc0). Every model's licence is re-checked
  on its own page before download; NonCommercial, NoDerivs, ShareAlike, Standard, Editorial
  are refused.
- Poly Haven: everything is CC0 (textures, HDRI skies, models).
- BlenderKit: Royalty Free or CC0 (checked by the BlenderKit add-on, which only offers those).

The Sketchfab token is read from D:/Nexe/.sketchfab_token.txt and never printed or saved.
Every downloaded asset is logged in 08_short/assets/credits.json and CREDITS.md
(CC Attribution needs the author credited in your video description).

Other scripts load this with:
    exec(open(r"D:\\Nexe\\Roblox Video 5\\08_short\\scripts\\10_assets_lib.py", encoding="utf-8").read())
"""
import json
import os
import shutil
import urllib.parse
import urllib.request
import zipfile

import bpy
from mathutils import Vector

SHORT = r"D:\Nexe\Roblox Video 5\08_short"
ASSETS = os.path.join(SHORT, "assets")
SKETCHFAB_DIR = os.path.join(ASSETS, "sketchfab")
POLYHAVEN_DIR = os.path.join(ASSETS, "polyhaven")
CREDITS_JSON = os.path.join(ASSETS, "credits.json")
CREDITS_MD = os.path.join(ASSETS, "CREDITS.md")
TOKEN_FILE = r"D:\Nexe\.sketchfab_token.txt"
SKETCHFAB_ALLOWED = {"by": "CC Attribution", "cc0": "CC0 Public Domain"}
UA = {"User-Agent": "Mozilla/5.0 (NexeShortBuilder)"}

for d in (ASSETS, SKETCHFAB_DIR, POLYHAVEN_DIR):
    os.makedirs(d, exist_ok=True)


# ---------------------------------------------------------------- http
def _token():
    with open(TOKEN_FILE, encoding="utf-8") as fh:
        return fh.read().strip()


def http_json(url, auth=False):
    h = dict(UA)
    if auth:
        h["Authorization"] = "Token " + _token()
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=60) as r:
        return json.load(r)


def download(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".part"
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300) as r, open(tmp, "wb") as fh:
        shutil.copyfileobj(r, fh)
    os.replace(tmp, path)
    return path


# ---------------------------------------------------------------- credits
def _load_credits():
    if os.path.exists(CREDITS_JSON):
        with open(CREDITS_JSON, encoding="utf-8") as fh:
            return json.load(fh)
    return {}


def record_credit(key, **info):
    c = _load_credits()
    c[key] = info
    write_credits(c)


def write_credits(c):
    with open(CREDITS_JSON, "w", encoding="utf-8") as fh:
        json.dump(c, fh, indent=2, ensure_ascii=False)
    lines = ["# Asset credits", "",
             "Put the CC Attribution lines in your video description.", ""]
    for k, v in sorted(c.items(), key=lambda kv: (kv[1].get("source", ""), kv[1].get("name", ""))):
        lines.append(f"- \"{v.get('name')}\" by {v.get('author')} ({v.get('source')}), "
                     f"licence: {v.get('license')}, {v.get('url')}")
    with open(CREDITS_MD, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


# ---------------------------------------------------------------- sketchfab
def sketchfab_info(uid):
    m = http_json(f"https://api.sketchfab.com/v3/models/{uid}")
    lic = m.get("license") or {}
    slug = lic.get("slug") if isinstance(lic, dict) else None
    if not slug and isinstance(lic, dict) and lic.get("label"):
        slug = {"CC Attribution": "by", "CC0 Public Domain": "cc0"}.get(lic["label"])
    return {"uid": uid, "name": m.get("name"), "author": (m.get("user") or {}).get("username"),
            "license_slug": slug, "license": (lic or {}).get("label") if isinstance(lic, dict) else str(lic),
            "url": m.get("viewerUrl"), "faces": m.get("faceCount") or 0,
            "downloadable": m.get("isDownloadable")}


def sketchfab_search(query, count=24):
    out = []
    for lic in ("cc0", "by"):
        p = {"type": "models", "q": query, "downloadable": "true", "license": lic,
             "count": count, "sort_by": "-likeCount"}
        try:
            out += http_json("https://api.sketchfab.com/v3/search?" + urllib.parse.urlencode(p))["results"]
        except Exception:
            pass
    seen, uniq = set(), []
    for m in out:
        if m["uid"] not in seen:
            seen.add(m["uid"]); uniq.append(m)
    return uniq


def sketchfab_pick(queries, max_faces=80000, avoid=(), words=()):
    """First model across the queries whose OWN page says CC-BY or CC0 and that is light enough."""
    for q in queries:
        for m in sketchfab_search(q):
            if m["uid"] in avoid or (m.get("faceCount") or 0) > max_faces:
                continue
            name = (m.get("name") or "").lower()
            if words and not any(w in name for w in words):
                continue
            info = sketchfab_info(m["uid"])
            if info["license_slug"] in SKETCHFAB_ALLOWED and info["downloadable"]:
                return info
    raise RuntimeError(f"No CC-BY/CC0 model found for {queries}")


def sketchfab_import(uid, label, collection):
    """Download (cached) and import a Sketchfab model under one parent empty AST_<label>."""
    info = sketchfab_info(uid)
    if info["license_slug"] not in SKETCHFAB_ALLOWED:
        raise RuntimeError(f"Refused {uid}: licence is {info['license']}")
    folder = os.path.join(SKETCHFAB_DIR, uid)
    glb = os.path.join(folder, "model.glb")
    gltf = None
    if not os.path.exists(glb):
        for root, _, files in os.walk(folder) if os.path.isdir(folder) else []:
            for f in files:
                if f.endswith(".gltf"):
                    gltf = os.path.join(root, f)
    if not os.path.exists(glb) and not gltf:
        links = http_json(f"https://api.sketchfab.com/v3/models/{uid}/download", auth=True)
        if "glb" in links:
            download(links["glb"]["url"], glb)
        else:
            z = download(links["gltf"]["url"], os.path.join(folder, "model.zip"))
            with zipfile.ZipFile(z) as zf:
                zf.extractall(folder)
            for root, _, files in os.walk(folder):
                for f in files:
                    if f.endswith(".gltf"):
                        gltf = os.path.join(root, f)
    path = glb if os.path.exists(glb) else gltf
    objs = import_gltf(path, label, collection)
    record_credit(f"sketchfab:{uid}", source="Sketchfab", name=info["name"], author=info["author"],
                  license=info["license"], url=info["url"])
    return objs


# ---------------------------------------------------------------- import + fit
def import_gltf(path, label, collection):
    before = set(bpy.data.objects)
    win = bpy.context.window or bpy.context.window_manager.windows[0]
    area = next((a for a in win.screen.areas if a.type == "VIEW_3D"), win.screen.areas[0])
    with bpy.context.temp_override(window=win, area=area, screen=win.screen,
                                   scene=bpy.context.scene, view_layer=bpy.context.view_layer):
        bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(f"AST_{label}", None)
    collection.objects.link(root)
    for o in new:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        collection.objects.link(o)
    for o in new:
        if o.parent is None:
            o.parent = root
    for o in new:  # glTF imports can bring cameras/lights; drop them
        if o.type in ("CAMERA", "LIGHT"):
            bpy.data.objects.remove(o, do_unlink=True)
    root["asset_label"] = label
    return root


def world_bbox(root):
    bpy.context.view_layer.update()
    lo = Vector((1e9, 1e9, 1e9)); hi = Vector((-1e9, -1e9, -1e9))
    for o in [root] + list(root.children_recursive):
        if o.type != "MESH":
            continue
        for c in o.bound_box:
            p = o.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, p)); hi = Vector(map(max, hi, p))
    return lo, hi


def fit(root, height=None, width=None, depth=None, longest=None, loc=(0, 0, 0), rot_z=0.0):
    """Scale uniformly so one dimension matches (metres), stand it on z=loc.z, centre it on loc."""
    import math
    root.rotation_euler = (0, 0, math.radians(rot_z))
    root.location = (0, 0, 0)
    root.scale = (1, 1, 1)
    lo, hi = world_bbox(root)
    size = hi - lo
    if height:
        s = height / max(size.z, 1e-6)
    elif width:
        s = width / max(size.x, 1e-6)
    elif depth:
        s = depth / max(size.y, 1e-6)
    elif longest:
        s = longest / max(size.x, size.y, size.z, 1e-6)
    else:
        s = 1.0
    root.scale = (s, s, s)
    lo, hi = world_bbox(root)
    c = (lo + hi) / 2
    root.location = (loc[0] - c.x, loc[1] - c.y, loc[2] - lo.z)
    bpy.context.view_layer.update()
    return root


# ---------------------------------------------------------------- poly haven
def polyhaven_files(asset_id):
    return http_json(f"https://api.polyhaven.com/files/{asset_id}")


def polyhaven_info(asset_id):
    return http_json(f"https://api.polyhaven.com/info/{asset_id}")


def _ph_credit(asset_id):
    try:
        info = polyhaven_info(asset_id)
        author = ", ".join(info.get("authors", {}).keys())
        name = info.get("name", asset_id)
    except Exception:
        author, name = "Poly Haven", asset_id
    record_credit(f"polyhaven:{asset_id}", source="Poly Haven", name=name, author=author,
                  license="CC0", url=f"https://polyhaven.com/a/{asset_id}")


def polyhaven_texture(asset_id, res="2k"):
    f = polyhaven_files(asset_id)
    out = {}
    for key, alias in (("Diffuse", "diff"), ("nor_gl", "nor"), ("Rough", "rough")):
        if key in f and res in f[key]:
            fmt = "jpg" if "jpg" in f[key][res] else next(iter(f[key][res]))
            url = f[key][res][fmt]["url"]
            out[alias] = download(url, os.path.join(POLYHAVEN_DIR, asset_id, os.path.basename(url)))
    _ph_credit(asset_id)
    return out


def polyhaven_hdri(asset_id, res="2k"):
    f = polyhaven_files(asset_id)
    url = f["hdri"][res]["hdr"]["url"]
    p = download(url, os.path.join(POLYHAVEN_DIR, asset_id, os.path.basename(url)))
    _ph_credit(asset_id)
    return p


def polyhaven_model(asset_id, label, collection, res="1k"):
    f = polyhaven_files(asset_id)
    entry = f["gltf"][res]["gltf"]
    folder = os.path.join(POLYHAVEN_DIR, asset_id)
    main = download(entry["url"], os.path.join(folder, os.path.basename(entry["url"])))
    for rel, inc in entry.get("include", {}).items():
        download(inc["url"], os.path.join(folder, rel))
    _ph_credit(asset_id)
    return import_gltf(main, label, collection)


def pbr_material(name, tex, scale=1.0, tint=None, roughness=None):
    """Material from a Poly Haven texture set, tiled in world-space metres (box mapping)."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (300, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-900, 0)
    mp = nt.nodes.new("ShaderNodeMapping"); mp.location = (-700, 0)
    mp.inputs["Scale"].default_value = (1 / scale, 1 / scale, 1 / scale)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    def img(path, y, colour=True):
        t = nt.nodes.new("ShaderNodeTexImage"); t.location = (-400, y)
        t.image = bpy.data.images.load(path, check_existing=True)
        t.image.colorspace_settings.name = "sRGB" if colour else "Non-Color"
        t.projection = "BOX"; t.projection_blend = 0.2
        nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
        return t

    if "diff" in tex:
        d = img(tex["diff"], 300)
        if tint:
            mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
            mix.location = (0, 300)
            next(s for s in mix.inputs if s.identifier == "Factor_Float").default_value = 1.0
            nt.links.new(d.outputs["Color"], next(s for s in mix.inputs if s.identifier == "A_Color"))
            next(s for s in mix.inputs if s.identifier == "B_Color").default_value = (*tint, 1)
            nt.links.new(next(s for s in mix.outputs if s.identifier == "Result_Color"), bsdf.inputs["Base Color"])
        else:
            nt.links.new(d.outputs["Color"], bsdf.inputs["Base Color"])
    if "rough" in tex and roughness is None:
        r = img(tex["rough"], 0, colour=False)
        nt.links.new(r.outputs["Color"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = roughness if roughness is not None else 0.6
    if "nor" in tex:
        n = img(tex["nor"], -300, colour=False)
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.location = (0, -300)
        nm.inputs["Strength"].default_value = 0.6
        nt.links.new(n.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def flat_material(name, rgb, roughness=0.6, emission=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = roughness
    if emission:
        b.inputs["Emission Color"].default_value = (*rgb, 1)
        b.inputs["Emission Strength"].default_value = emission
    m.diffuse_color = (*rgb, 1)
    return m
