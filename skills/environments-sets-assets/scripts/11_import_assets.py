"""Sets step 1: start sets.blend and import every chosen asset once into a hidden library.

LIB_Assets holds one copy of each asset (AST_<label> empty + its meshes), far from the sets.
12_build_sets.py places linked copies of these into the sets.
All Sketchfab picks below were checked as CC Attribution or CC0 on their own model page,
and the licence is checked again at download time (10_assets_lib.py refuses anything else).
"""
import os

import bpy

LIB = r"D:\Nexe\Roblox Video 1\08_short\scripts\10_assets_lib.py"
exec(open(LIB, encoding="utf-8").read())

SETS_BLEND = r"D:\Nexe\Roblox Video 1\08_short\sets.blend"

SKETCHFAB = {
    "kitchen_pack": "1b4df6f81f5d48bc81df0560734292d3",   # Low Poly Kitchen Assets
    "dining_set": "4db08c2a400246e9870961c50c22b25e",     # Dining Table
    "bus_stop": "fe4d132434c24e1c8447a6d1190e8c6d",       # bus stop shelter
    "school_bus": "08f1dfe418d2431bb1a6f48316208e88",     # school bus
    "lamp_post": "c466684e819a4428b6d8ed50537615e4",      # lamp post
    "park_bench": "e53ad46c604c44e59a98bad27041cb19",     # wooden park bench
    "school_desk": "09dcc64a1b2542628defe9d274985a1d",    # school desk
    "teacher_desk": "ea5bffad284d4e4284e39346a06d9a3c",   # teacher desk
    "chalkboard": "7ca01a2834384d1a9205e2919a7acb30",     # chalkboard
    "soccer_goal": "39ba53e66e9244b88b4e58dcc81fdf9f",    # soccer goal
    "bleacher": "4960023d1ea340bfb07625aaa7f9713b",       # bleacher
    "vending": "f7d43b9e673b4784946fbd7fe53d8077",        # drinks vending machine
    "plants": "967b4bf23fac4098993776fcfc2d3318",         # potted plants pack
    "living_pack": "1c30b758a8624600818547d4634b47ad",    # vintage living room pack
    "coffee_table": "8dcb87c24b1e48ea9c253f3e37eff413",   # coffee table
    "bookcases": "d0618ac16b2a4a87b9b6c7d5e6765626",      # bookcases
    "armchair": "8ab8caf90a0b4d47ac2dc7911febfa66",       # armchair
}
SKETCHFAB_SEARCH = {  # picked at first build, then frozen in assets/picks.json
    "school_chair": (["low poly school chair", "school chair"], ("chair",)),
}
POLYHAVEN_MODELS = {
    "tree_a": "island_tree_02",
    "shrub_a": "shrub_02",
    "shrub_b": "shrub_04",
    "potted_plant": "potted_plant_02",
}

# Fresh file (keeps the cast file untouched)
if bpy.data.filepath.lower() != SETS_BLEND.lower():
    if bpy.data.is_dirty and bpy.data.filepath:
        bpy.ops.wm.save_mainfile()
    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.ops.wm.save_as_mainfile(filepath=SETS_BLEND)

scene = bpy.context.scene
scene.name = "SETS"
lib = bpy.data.collections.get("LIB_Assets") or bpy.data.collections.new("LIB_Assets")
if lib.name not in scene.collection.children:
    scene.collection.children.link(lib)

import json
picks_path = os.path.join(ASSETS, "picks.json")
picks = json.load(open(picks_path, encoding="utf-8")) if os.path.exists(picks_path) else {}
for label, (queries, words) in SKETCHFAB_SEARCH.items():
    if label not in picks:
        picks[label] = sketchfab_pick(queries, words=words, max_faces=20000)["uid"]
json.dump(picks, open(picks_path, "w", encoding="utf-8"), indent=2)

# Assets tried and dropped (removed from the library and the credits list)
DROPPED = {"soccer_field": "a9afa5381d2147d9a355cdd708b4b98d"}  # author name unsuitable for a credit line
for label, uid in DROPPED.items():
    r = bpy.data.objects.get(f"AST_{label}")
    if r:
        for o in list(r.children_recursive) + [r]:
            bpy.data.objects.remove(o, do_unlink=True)
    c = _load_credits()
    if c.pop(f"sketchfab:{uid}", None) is not None:
        write_credits(c)

report = {}
x = max([o.location.x for o in lib.objects if o.name.startswith("AST_")] + [0.0]) + 30.0
for label, uid in list(SKETCHFAB.items()) + list(picks.items()):
    if bpy.data.objects.get(f"AST_{label}"):
        continue
    root = sketchfab_import(uid, label, lib)
    fit(root, loc=(x, -300.0, 0.0))  # keep native size, just park it in the library row
    lo, hi = world_bbox(root)
    report[label] = [round(v, 2) for v in (hi - lo)]
    x += max(hi.x - lo.x, 2) + 2

for label, pid in POLYHAVEN_MODELS.items():
    if bpy.data.objects.get(f"AST_{label}"):
        continue
    root = polyhaven_model(pid, label, lib)
    fit(root, loc=(x, -300.0, 0.0))
    lo, hi = world_bbox(root)
    report[label] = [round(v, 2) for v in (hi - lo)]
    x += max(hi.x - lo.x, 2) + 2

lib.hide_render = True
bpy.ops.wm.save_mainfile()
result = {"imported_native_size_m": report}
print(f"[11] imported {len(report)} assets into LIB_Assets")
