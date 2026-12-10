"""Cast step 2 (Video 4): ten background classmates for the classroom (shots 1-13).

Each kid is an appended copy of a cast character from cast.blend (rig + drivers + face/mouth system intact),
renamed Kid01..Kid10 (RIG_Kid01, Kid01_Head, MAT_Kid01, ...), scaled to kid size, with:
- shirt / pants hue-shifted (a Hue/Saturation node after the Shirt and Pants images),
- its own skin tone (the material's "Skin" RGB node) and hair colour (MAT_KidNN_Hair),
- the source character's tell-tale accessories removed (Teacher_Glasses, Coach_Whistle, optionally the cap),
so nobody reads as Max / the Narrator / an adult. Parked far away; 24_animate.py seats them.
Re-runnable: removes CHR_Kid* first. Run with short.blend open.
"""
# BUILD_TAG = v4-05-b
import json
import os

import bpy

exec(open(r"D:\Nexe\Roblox Video 5\08_short\scripts\00_config.py", encoding="utf-8").read())
assert bpy.data.filepath.lower().endswith(r"roblox video 4\08_short\short.blend"), bpy.data.filepath

KIDS = [  # name, base, hue shift (0-1), skin hex, hair hex, drop cap
    ("Kid01", "Mom", 0.33, "E8B48F", "2B1B12", False),
    ("Kid02", "Mom", 0.60, "F2C9A5", "D9B35A", False),
    ("Kid03", "Mom", 0.85, "8D5A3B", "1A1210", False),
    ("Kid04", "Teacher", 0.15, "C68B62", "1E1612", False),
    ("Kid05", "Teacher", 0.55, "5C3A26", "2A1A10", False),
    ("Kid06", "Coach", 0.50, "D9A27E", "3B2414", False),
    ("Kid07", "Coach", 0.25, "6B4430", "141010", True),
    ("Kid08", "Max", 0.45, "F0C7A2", "6B4226", False),
    ("Kid09", "Max", 0.70, "B97A55", "E0C070", False),
    ("Kid10", "Max", 0.10, "7A4E35", "8A3B1E", False),
]
KID_SCALE = 0.245
DROP = {"Teacher": ["Teacher_Glasses"], "Coach": ["Coach_Whistle"], "Mom": [], "Max": []}

# ---- remove an earlier run
for cn in [c.name for c in bpy.data.collections if c.name.startswith(("CHR_Kid", "Kid", "WGT_Kid"))]:
    c = bpy.data.collections.get(cn)
    if c is None:
        continue
    for o in list(c.all_objects):
        bpy.data.objects.remove(o, do_unlink=True)
for cn in [c.name for c in bpy.data.collections if c.name.startswith(("CHR_Kid", "Kid", "WGT_Kid"))]:
    c = bpy.data.collections.get(cn)
    if c:
        bpy.data.collections.remove(c)
for m in [m for m in bpy.data.materials if m.name.startswith("MAT_Kid") and m.users == 0]:
    bpy.data.materials.remove(m)
bpy.data.orphans_purge(do_recursive=True)

cast_col = bpy.data.collections["CAST"]
kids_col = bpy.data.collections.new("KIDS")
cast_col.children.link(kids_col)


def hex_lin(h):
    return (*hex_rgb(h), 1.0)


def hue_node(mat, img_node_name, hue):
    nt = mat.node_tree
    img = nt.nodes.get(img_node_name)
    if img is None:
        return False
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.name = f"KidHue_{img_node_name}"
    hsv.inputs["Hue"].default_value = (0.5 + hue) % 1.0
    hsv.inputs["Saturation"].default_value = 1.05
    links = [l for l in nt.links if l.from_node == img and l.from_socket.name == "Color"]
    for l in links:
        to = l.to_socket
        nt.links.remove(l)
        nt.links.new(hsv.outputs["Color"], to)
    nt.links.new(img.outputs["Color"], hsv.inputs["Color"])
    return True


def tint_hair(mat, hexcol):
    """Recolour the hair's own colour ramp (root darker, tips = the colour); a COLOR-blend mix kept the old luminance."""
    nt = mat.node_tree
    ramp = next((n for n in nt.nodes if n.bl_idname == "ShaderNodeValToRGB"), None)
    tip = hex_lin(hexcol)
    if ramp:
        els = ramp.color_ramp.elements
        for k, el in enumerate(els):
            u = k / max(1, len(els) - 1)
            f = 0.45 + 0.55 * u
            el.color = (tip[0] * f, tip[1] * f, tip[2] * f, 1.0)
        for n in [n for n in nt.nodes if n.bl_idname == "ShaderNodeMix"]:     # bypass any old tint mix
            if n.inputs["A"].is_linked and n.outputs["Result"].is_linked:
                dst = n.outputs["Result"].links[0].to_socket
                nt.links.new(ramp.outputs["Color"], dst)
    else:
        b = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if b and not b.inputs["Base Color"].is_linked:
            b.inputs["Base Color"].default_value = tip
    mat.diffuse_color = tip


# Max-based kids wear another character's (sleeved) shirt design, so they don't read as Max (tank top + lightning)
SHIRT_SWAP = {"Kid08": "Coach", "Kid09": "Mom", "Kid10": "Coach"}
FACE_DEFAULT = ["happy", "neutral", "happy", "neutral", "bored", "happy", "neutral", "happy", "bored", "neutral"]
_EM = json.load(open(os.path.join(TEX, "expr_map.json"), encoding="utf-8"))


report = []
for i, (kid, base, hue, skin, hair, drop_cap) in enumerate(KIDS):
    before = set(bpy.data.objects.keys())
    with bpy.data.libraries.load(CAST_BLEND, link=False) as (src, dst):
        dst.collections = [f"CHR_{base}"]
    chr_col = dst.collections[0]
    kids_col.children.link(chr_col)
    new_objs = [bpy.data.objects[n] for n in set(bpy.data.objects.keys()) - before]
    # rename collections and objects: <Base>_X.001 -> KidNN_X, RIG_<Base>.001 -> RIG_KidNN
    for c in [chr_col] + list(chr_col.children_recursive):
        c.name = c.name.split(".")[0].replace(base, kid)
    for o in new_objs:
        nm = o.name.rsplit(".", 1)[0] if o.name.rsplit(".", 1)[-1].isdigit() else o.name
        if base in nm:
            o.name = nm.replace(base, kid)
    rig = bpy.data.objects[f"RIG_{kid}"]
    rig.scale = (KID_SCALE,) * 3
    rig.location = (2100.0 + 6 * i, 2100.0, 0.0)
    rig["kid"] = True
    emo = FACE_DEFAULT[i]
    rig["face_default_emotion"] = emo
    rig["face"] = _EM["emotions"][emo][0]
    rig["mouth"] = _EM["mouths"][_EM["rest_mouth"][emo]]
    # accessories that would read as the source character
    drops = [f"{kid}{n[len(base):]}" for n in DROP[base]]
    if drop_cap:
        drops += [f"{kid}_Cap", f"{kid}_CapBrim"]
    for n in drops:
        o = bpy.data.objects.get(n)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)
    # materials: own copies, renamed, tinted
    mats = {}
    for o in [o for o in chr_col.all_objects if o.type == "MESH"]:
        for slot in o.material_slots:
            m = slot.material
            if m is None:
                continue
            if m.name not in mats:
                stem = m.name.rsplit(".", 1)[0] if m.name.rsplit(".", 1)[-1].isdigit() else m.name
                newname = stem.replace(base, kid)
                if m.users > 1 and not stem.startswith(f"MAT_{base}"):
                    mats[m.name] = m                          # shared non-character material: leave it
                    continue
                m.name = newname
                mats[m.name] = m
    body = bpy.data.materials.get(f"MAT_{kid}")
    if body and kid in SHIRT_SWAP:
        src_m = bpy.data.materials.get(f"MAT_{SHIRT_SWAP[kid]}")
        sh_node, src_node = body.node_tree.nodes.get("Shirt"), src_m.node_tree.nodes.get("Shirt") if src_m else None
        if sh_node and src_node:
            sh_node.image = src_node.image
    if body:
        hue_node(body, "Shirt", hue); hue_node(body, "Pants", (hue + 0.12) % 1.0)
        sk = body.node_tree.nodes.get("Skin")
        if sk:
            sk.outputs[0].default_value = hex_lin(skin)
    hm = bpy.data.materials.get(f"MAT_{kid}_Hair")
    if hm:
        tint_hair(hm, hair)
    cap = bpy.data.objects.get(f"{kid}_Cap")
    if cap and cap.material_slots and cap.material_slots[0].material:
        cm = cap.material_slots[0].material.copy(); cm.name = f"MAT_{kid}_Cap"
        cap.material_slots[0].material = cm
        brim = bpy.data.objects.get(f"{kid}_CapBrim")
        if brim and brim.material_slots:
            brim.material_slots[0].material = cm
        b = next((n for n in cm.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if b and not b.inputs["Base Color"].is_linked:
            b.inputs["Base Color"].default_value = hex_lin(["C62828", "2E7D32", "F9A825"][i % 3])
    report.append({"kid": kid, "base": base, "rig": rig.name, "objs": len(list(chr_col.all_objects)),
                   "mats": sorted(m for m in mats if "Kid" in m), "dropped": drops})

bpy.ops.file.make_paths_relative()
bpy.ops.wm.save_mainfile()
result = {"kids": report, "rigs": sorted(o.name for o in bpy.data.objects if o.name.startswith("RIG_"))}
