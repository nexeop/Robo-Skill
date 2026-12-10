"""Cast step 1 (Video 5): reuse Video 4's finished cast. Copies Video 4's tex folder + cast.blend into Video 5,
removes every character not in CAST (00_config), purges, saves with relative paths."""
# BUILD_TAG = v5cast-01-a
import os
import shutil

import bpy

exec(open(r"D:\Nexe\Roblox Video 5\08_short\scripts\00_config.py", encoding="utf-8").read())
if bpy.data.is_dirty and bpy.data.filepath:
    raise RuntimeError(f"Save or close {bpy.data.filepath} first")
os.makedirs(SHORT, exist_ok=True)
for sub in ("tex",):
    src, dst = os.path.join(CAST_SOURCE, sub), os.path.join(SHORT, sub)
    if os.path.isdir(src) and not os.path.isdir(dst):
        shutil.copytree(src, dst)
shutil.copy2(os.path.join(CAST_SOURCE, "cast.blend"), CAST_BLEND)
bpy.ops.wm.open_mainfile(filepath=CAST_BLEND)
removed = []
for n in [c.name[4:] for c in bpy.data.collections if c.name.startswith("CHR_") and c.name[4:] not in CAST]:
    col = bpy.data.collections.get(f"CHR_{n}")
    if not col:
        continue
    for o in list(col.all_objects):
        removed.append(o.name); bpy.data.objects.remove(o, do_unlink=True)
    for c in list(col.children_recursive):
        bpy.data.collections.remove(c)
    bpy.data.collections.remove(col)
for c in [c for c in bpy.data.collections if c.name.startswith("Brother_")]:
    for o in list(c.all_objects):
        removed.append(o.name); bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(c)
bpy.data.orphans_purge(do_recursive=True)
# any image still pointing into Video 4 -> the copy in Video 5
fixed, missing = 0, []
v2 = os.path.normcase(CAST_SOURCE)
for img in bpy.data.images:
    if not img.filepath or img.packed_file:
        continue
    p = os.path.abspath(bpy.path.abspath(img.filepath))
    if os.path.normcase(p).startswith(v2 + os.sep):
        img.filepath = os.path.join(SHORT, os.path.relpath(p, CAST_SOURCE)); fixed += 1
        p = img.filepath
    if not os.path.exists(bpy.path.abspath(p)):
        missing.append(p)
bpy.ops.file.make_paths_relative()
bpy.ops.wm.save_mainfile()
result = {"blend": bpy.data.filepath, "removed": len(removed), "rigs": sorted(o.name for o in bpy.data.objects if o.type == "ARMATURE"),
          "repointed": fixed, "missing": missing[:10]}
