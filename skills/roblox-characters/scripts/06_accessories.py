"""Step 6: hair / hats / accessories, parented to each rig's Head bone.

Put each downloaded accessory mesh in 04_blender/tex/accessories/ as <assetId>.obj or
<assetId>.fbx (with <assetId>.png next to it if it has a texture), list the IDs in
CAST[...]["accessories"] in 00_config.py, then run this script.
The current cast lists no accessory IDs, so this step changes nothing yet.
"""
import os

import bpy

exec(open(os.path.join(r"D:\Nexe\Roblox Video 1\08_short\scripts", "00_config.py"), encoding="utf-8").read())

added, missing = [], []
for c in CAST:
    rig = bpy.data.objects[f"RIG_{c['name']}"]
    col = bpy.data.collections[f"CHR_{c['name']}"]
    for aid in c["accessories"]:
        src = next((os.path.join(ACCESSORY_DIR, f"{aid}{ext}") for ext in (".fbx", ".obj")
                    if os.path.exists(os.path.join(ACCESSORY_DIR, f"{aid}{ext}"))), None)
        if not src:
            missing.append(aid)
            continue
        before = set(bpy.data.objects)
        if src.endswith(".fbx"):
            bpy.ops.import_scene.fbx(filepath=src)
        else:
            bpy.ops.wm.obj_import(filepath=src)
        new = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
        for o in new:
            o.name = f"{c['name']}_ACC_{aid}"
            for uc in list(o.users_collection):
                uc.objects.unlink(o)
            col.objects.link(o)
            mw = o.matrix_world.copy()
            o.parent = rig
            o.parent_type = "BONE"
            o.parent_bone = "Head"
            o.matrix_world = mw
            tex = os.path.join(ACCESSORY_DIR, f"{aid}.png")
            if os.path.exists(tex):
                m = bpy.data.materials.new(f"ACC_{aid}"); m.use_nodes = True
                t = m.node_tree.nodes.new("ShaderNodeTexImage")
                t.image = bpy.data.images.load(tex, check_existing=True)
                m.node_tree.links.new(t.outputs["Color"], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
                o.data.materials.clear(); o.data.materials.append(m)
            added.append(o.name)

result = {"added": added, "missing_files": missing}
print(f"[06] accessories added: {len(added)}, missing files: {missing}")
