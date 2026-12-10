"""Sets step 1b: credits for exactly the assets the open Video 3 blend still uses.

Starts from Video 1's assets/credits.json and keeps an entry when the asset is found in this file:
- Poly Haven / BlenderKit: the asset id appears in a datablock name, custom property or file path;
- Sketchfab: the model's own mesh / material / node names (read from the cached model.glb or .gltf in
  Video 1's assets/sketchfab/<uid>) match datablocks here, or its uid appears anywhere in the file.
Generic glTF names (Object_2, Material.001, Image_0, RootNode...) are ignored.
Writes 08_short/assets/credits.json and CREDITS.md (merging with entries already there), so later steps that
download new assets can keep calling record_credit().
"""
# BUILD_TAG = v4sets-10b-b
import json
import os
import re
import struct

import bpy

exec(open(r"D:\Nexe\Roblox Video 5\08_short\scripts\00_config.py", encoding="utf-8").read())

GENERIC = re.compile(r"^(gltf_scenerootnode|scene_-_root|\d+_+default|metal|wood|glass|plastic|"
                     r"object|material|image|mesh|node|sketchfab|rootnode|root|gltf|default|defaultmaterial|scene|"
                     r"texture|lambert|phong|blinn|standard|none|untitled|body|polysurface|group|cube|plane|cylinder|"
                     r"sphere|null|geometry|model)[\s_\-.\d]*(material|mesh|node|model)?[\s_\-.\d]*$", re.I)


def strip(n):
    return re.sub(r"\.\d{3}$", "", n).strip().lower()


def gltf_names(folder):
    names = set()
    if not os.path.isdir(folder):
        return names
    for root, _, files in os.walk(folder):
        for f in files:
            p = os.path.join(root, f)
            doc = None
            try:
                if f.lower().endswith(".glb"):
                    with open(p, "rb") as fh:
                        fh.read(12)
                        ln, kind = struct.unpack("<II", fh.read(8))
                        doc = json.loads(fh.read(ln).decode("utf-8", "replace"))
                elif f.lower().endswith(".gltf"):
                    doc = json.load(open(p, encoding="utf-8", errors="replace"))
            except Exception:
                doc = None
            if not doc:
                continue
            for key in ("meshes", "materials", "nodes"):
                for item in doc.get(key, []):
                    n = item.get("name")
                    if n and len(n) > 4 and not GENERIC.match(n):
                        names.add(strip(n))
    return names


here = set()
blob = []
for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.collections,
             bpy.data.node_groups, bpy.data.worlds):
    for d in coll:
        here.add(strip(d.name))
        blob.append(d.name)
        for k in d.keys():
            v = d[k]
            blob.append(f"{k}={v}" if isinstance(v, (str, int, float)) else k)
        if getattr(d, "filepath", None):
            blob.append(d.filepath)
blob = "\n".join(blob).lower()

# Video 1's core Sketchfab picks: label -> uid (objects are named <Set>_<label>, e.g. Classroom_chalkboard)
LABELS = {}
imp = os.path.join(SOURCE_SHORT, "scripts", "11_import_assets.py")
if os.path.exists(imp):
    for lab, uid in re.findall(r'"(\w+)":\s*"([0-9a-f]{32})"', open(imp, encoding="utf-8").read()):
        LABELS[uid] = lab
picks = os.path.join(SOURCE_SHORT, "assets", "picks.json")
if os.path.exists(picks):
    for lab, uid in json.load(open(picks, encoding="utf-8")).items():
        LABELS[uid] = lab
obj_names = [o.name.lower() for o in bpy.data.objects]

src = json.load(open(os.path.join(SOURCE_SHORT, "assets", "credits.json"), encoding="utf-8"))
dst_path = os.path.join(ASSETS, "credits.json")
kept = json.load(open(dst_path, encoding="utf-8")) if os.path.exists(dst_path) else {}
kept = {k: v for k, v in kept.items() if k not in src}       # keep only Video 3's own additions
dropped, how = [], {}
for key, c in src.items():
    kind, _, ident = key.partition(":")
    hit = None
    if kind == "assets":
        hit = "meta"
    elif ident.lower() in blob:
        hit = "id"
    elif kind == "sketchfab" and ident in LABELS and any(
            re.search(rf"(^|_){re.escape(LABELS[ident].lower())}(\.\d{{3}})?$", n) for n in obj_names):
        hit = "label:" + LABELS[ident]
    elif kind == "sketchfab":
        names = gltf_names(os.path.join(SOURCE_SHORT, "assets", "sketchfab", ident))
        common = sorted(names & here)
        if common:
            hit = "glb:" + ", ".join(common[:3])
    if hit:
        kept[key] = c
        how[key] = hit
    else:
        dropped.append(f'{key}  {c.get("name", "") if isinstance(c, dict) else ""}')

os.makedirs(ASSETS, exist_ok=True)
json.dump(kept, open(dst_path, "w", encoding="utf-8"), indent=1)
lines = ["# Asset credits (Roblox Video 5)", "", "Put the CC Attribution lines in your video description.", ""]
rows = [c for c in kept.values() if isinstance(c, dict) and c.get("name")]
for c in sorted(rows, key=lambda c: (c.get("source", ""), c.get("name", ""))):
    lines.append(f'- "{c["name"]}" by {c.get("author", "?")} ({c.get("source", "?")}), '
                 f'licence: {c.get("license", "?")}, {c.get("url", "")}')
open(os.path.join(ASSETS, "CREDITS.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
result = {"kept": len(kept), "dropped": dropped, "sketchfab_matches": {k: v for k, v in how.items() if k.startswith("sketchfab")}}
print(f"[10b] credits kept {len(kept)}, dropped {len(dropped)}")
