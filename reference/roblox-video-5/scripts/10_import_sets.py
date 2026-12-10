"""Sets step 1: a clean Video 3 sets.blend with the locations this video's shot list uses.

Appends the finished (dressed, ceilings, lighting) SET_<Name> collections from Video 1's short.blend for every
name in SETS (00_config), at the same X slots, plus LIB_Assets (excluded from the view layer, kept for copies)
and the MiddaySky world. Then:
- drops anything that came along only as a dependency (characters, rigs, cameras) and clears Video 1 animation;
- copies the scene's EEVEE test settings and colour management from Video 1, so test renders match;
- copies every texture / decal that lived in the Video 1 folder into Video 3 (shared D:\\Nexe and BlenderKit
  data stay where they are) and the art plans of these sets;
- writes 08_short/assets/credits.json + CREDITS.md with only the assets these sets still use;
- saves 08_short/sets.blend with relative paths.

Run in an empty file, sets.blend, or any saved (clean) file - it starts a new empty file first.
"""
# BUILD_TAG = v4sets-10-b
import json
import os
import shutil

import bpy

exec(open(r"D:\Nexe\Roblox Video 5\08_short\scripts\00_config.py", encoding="utf-8").read())

# ---------------------------------------------------------------- fresh file
if os.path.normcase(bpy.data.filepath) != os.path.normcase(SETS_BLEND):
    if bpy.data.is_dirty and bpy.data.filepath:
        raise RuntimeError(f"Save or close {bpy.data.filepath} first (unsaved changes).")
    bpy.ops.wm.read_homefile(use_empty=True)
scene = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for c in list(bpy.data.collections):
    bpy.data.collections.remove(c)
os.makedirs(SHORT, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=SETS_BLEND)
scene = bpy.context.scene
scene.name = "SETS"

# ---------------------------------------------------------------- append
wanted = [f"SET_{n}" for n in SETS] + ["LIB_Assets"]
with bpy.data.libraries.load(SOURCE_BLEND, link=False) as (src, dst):
    dst.collections = [c for c in wanted if c in src.collections]
    dst.worlds = [w for w in ("MiddaySky",) if w in src.worlds]
for c in dst.collections:
    scene.collection.children.link(c)
if dst.worlds:
    scene.world = dst.worlds[0]
vl = bpy.context.view_layer
for lc in vl.layer_collection.children:
    if lc.name == "LIB_Assets":
        lc.exclude = True

# ---------------------------------------------------------------- dependencies / animation
in_sets = set()
for c in dst.collections:
    in_sets.update(o.name for o in c.all_objects)
dropped = []
for o in list(bpy.data.objects):
    if o.name not in in_sets or o.type in {"ARMATURE", "CAMERA"}:
        dropped.append(o.name)
        bpy.data.objects.remove(o, do_unlink=True)
unparented = []
for o in bpy.data.objects:
    if o.parent is None and o.parent_type == "OBJECT":
        pass
    if o.parent and o.parent.name not in in_sets:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
        unparented.append(o.name)
anim = 0
for o in bpy.data.objects:
    if o.animation_data and o.animation_data.action:
        o.animation_data.action = None
        anim += 1
for block in (bpy.data.actions, bpy.data.armatures, bpy.data.cameras):
    for d in list(block):
        if d.users == 0:
            block.remove(d)

# ---------------------------------------------------------------- render settings from Video 1
def copy_rna(src_s, dst_s, skip=()):
    for p in src_s.bl_rna.properties:
        if p.identifier in skip or p.is_readonly or p.type in {"POINTER", "COLLECTION"}:
            continue
        try:
            setattr(dst_s, p.identifier, getattr(src_s, p.identifier))
        except Exception:
            pass


with bpy.data.libraries.load(SOURCE_BLEND, link=True) as (src, dst2):
    dst2.scenes = ["SHORT"]
v1 = dst2.scenes[0]
copy_rna(v1.eevee, scene.eevee)
copy_rna(v1.view_settings, scene.view_settings)
copy_rna(v1.display_settings, scene.display_settings)
r, r1 = scene.render, v1.render
for a in ("resolution_x", "resolution_y", "resolution_percentage", "fps", "fps_base", "film_transparent",
          "use_motion_blur", "pixel_aspect_x", "pixel_aspect_y"):
    setattr(r, a, getattr(r1, a))
r.engine = r1.engine
eng = r1.engine
lib = v1.library
bpy.data.scenes.remove(v1)
if lib:
    bpy.data.libraries.remove(lib)

# ---------------------------------------------------------------- textures into Video 3
video1 = os.path.dirname(SOURCE_SHORT)
copied, kept_shared, missing = 0, set(), []


def target_for(path):
    p = os.path.normcase(os.path.abspath(path))
    if p.startswith(os.path.normcase(SOURCE_SHORT) + os.sep):
        return os.path.join(SHORT, os.path.relpath(path, SOURCE_SHORT))
    if p.startswith(os.path.normcase(video1) + os.sep):
        return os.path.join(VIDEO, os.path.relpath(path, video1))
    return None


for img in bpy.data.images:
    if img.packed_file or img.source not in {"FILE", "SEQUENCE", "TILED"} or not img.filepath:
        continue
    sp = os.path.abspath(bpy.path.abspath(img.filepath))
    dp = target_for(sp)
    if dp is None:
        (kept_shared.add(os.path.dirname(sp)) if os.path.exists(sp) else missing.append(sp))
        continue
    if not os.path.exists(sp):
        missing.append(sp)
        continue
    os.makedirs(os.path.dirname(dp), exist_ok=True)
    if not os.path.exists(dp):
        shutil.copy2(sp, dp)
    img.filepath = dp
    copied += 1

art_src, art_dst = os.path.join(SOURCE_SHORT, "art"), os.path.join(SHORT, "art")
os.makedirs(art_dst, exist_ok=True)
for n in SETS:
    f = os.path.join(art_src, f"{n.lower()}.json")
    if os.path.exists(f):
        shutil.copy2(f, art_dst)

# ---------------------------------------------------------------- credits for what these sets use
_g = {"__name__": "__main__"}
exec(open(os.path.join(SCRIPTS, "10b_credits.py"), encoding="utf-8").read(), _g)
credit_report = _g["result"]

bpy.ops.file.make_paths_relative()
bpy.ops.wm.save_mainfile()

summary = {}
for n in SETS:
    col = bpy.data.collections.get(f"SET_{n}")
    summary[n] = {"objects": len(col.all_objects) if col else None,
                  "children": [c.name for c in col.children] if col else None}
result = {"blend": bpy.data.filepath, "engine": eng, "world": scene.world.name if scene.world else None,
          "sets": summary, "dropped_deps": len(dropped), "dropped_sample": dropped[:12],
          "unparented": unparented[:12], "actions_cleared": anim, "textures_copied": copied,
          "kept_shared": sorted(kept_shared)[:8], "missing": missing[:10],
          "credits_kept": credit_report["kept"], "credits_dropped": credit_report["dropped"],
          "libraries": [l.filepath for l in bpy.data.libraries]}
print("[10] sets imported:", list(summary))
