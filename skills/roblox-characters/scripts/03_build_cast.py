"""Step 3: append one Starter Blocky Rig per character into a clean cast scene.

CHR_<Name> collection, RIG_<Name> armature, meshes <Name>_<Part>.
Armature scale = 0.27 x character scale. Characters stand in a row along -X,
so from the front camera (+Y looking back at them) they read left to right in CAST order.
Adds integer custom property "face" on every rig (set up in step 5).
"""
import os
import re

import bpy

exec(open(os.path.join(r"D:\Nexe\Roblox Video 1\08_short\scripts", "00_config.py"), encoding="utf-8").read())

face_names = sorted((f for f in os.listdir(HD_FACES_DIR) if f.lower().endswith(".png")), key=str.lower)
FACE_NUMBERS = {f: i for i, f in enumerate(face_names, start=1)}

scene = bpy.context.scene
scene.name = "CAST"

# Clear anything from an earlier build (and the default cube/camera/light).
for col in [c for c in bpy.data.collections if c.name.startswith(("CHR_", "WGT_"))]:
    for o in list(col.all_objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(col)
for o in list(bpy.data.objects):
    if o.name in ("Cube", "Camera", "Light") and not any(
            c.name.startswith(("CHR_", "WGT_")) for c in o.users_collection):
        bpy.data.objects.remove(o, do_unlink=True)
for block in (bpy.data.meshes, bpy.data.armatures, bpy.data.materials, bpy.data.images):
    for d in list(block):
        if d.users == 0:
            block.remove(d)


def base(n):
    return re.sub(r"\.\d{3}$", "", n)


built = []
for i, c in enumerate(CAST):
    name = c["name"]
    with bpy.data.libraries.load(RIG_BLEND, link=False) as (src, dst):
        dst.collections = [RIG_COLLECTION]
    col = dst.collections[0]
    col.name = f"CHR_{name}"
    scene.collection.children.link(col)

    for child in list(col.children):          # bone-shape widgets: keep, hide
        child.name = f"WGT_{name}"
        child.hide_viewport = True
        child.hide_render = True

    rig = next(o for o in col.objects if o.type == "ARMATURE")
    rig.name = f"RIG_{name}"
    rig.data.name = f"RIG_{name}"
    rig.location = (-i * SPACING, 0.0, 0.0)
    s = RIG_UNIT_SCALE * c["scale"]
    rig.scale = (s, s, s)

    for o in col.objects:
        if o.type == "MESH":
            part = base(o.name)
            o["part"] = part
            o.name = f"{name}_{part.replace(' ', '')}"
            o.data.name = o.name

    rig["character"] = name
    rig["face"] = FACE_NUMBERS.get(c["face"], 1)
    ui = rig.id_properties_ui("face")
    ui.update(min=1, max=len(face_names), soft_min=1, soft_max=len(face_names),
              description="Roblox HD face number (see 08_short/tex/faces_index.csv)")
    built.append({"name": name, "scale": round(s, 4), "face": rig["face"]})

bpy.context.view_layer.update()
result = {"built": built}
print(f"[03] built {len(built)} characters")
