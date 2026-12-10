"""Step 5: one material per character: skin -> pants -> shirt -> face.

- Shirt and pants templates are read through the RobloxTemplate UV and mixed over the skin
  colour by their alpha (pants first, then shirt), like Roblox does.
- Each body part says which layers it uses through object properties shirt_w / pants_w / face_w
  (arms: shirt only, legs: pants only, torso: both, head: face only).
- All 382 HD faces live in ONE image-sequence texture. Its frame offset is driven by the
  integer property "face" on RIG_<Name>, so keyframing that one number changes the expression.
"""
import os

import bpy

exec(open(os.path.join(r"D:\Nexe\Roblox Video 1\08_short\scripts", "00_config.py"), encoding="utf-8").read())

face_first = os.path.join(FACE_SEQ_DIR, "face_0001.png")
if not os.path.exists(face_first):
    raise RuntimeError("Run 01_faces_sequence.py first")


def sock(sockets, ident):
    return next(s for s in sockets if s.identifier == ident)


def load_image(path, colour=True):
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = "sRGB" if colour else "Non-Color"
    img.alpha_mode = "STRAIGHT"
    return img


def face_sequence(name):
    """Each character needs its own image datablock: the renderer keeps one frame per image,
    so a shared sequence would show the same face on everyone."""
    img = bpy.data.images.get(f"HD_FACES_{name}")
    if img is None:
        img = bpy.data.images.load(face_first, check_existing=False)
        img.name = f"HD_FACES_{name}"
    img.source = "SEQUENCE"
    img.alpha_mode = "STRAIGHT"
    return img


report = []
for c in CAST:
    name = c["name"]
    rig = bpy.data.objects[f"RIG_{name}"]
    col = bpy.data.collections[f"CHR_{name}"]

    mat = bpy.data.materials.get(f"MAT_{name}") or bpy.data.materials.new(f"MAT_{name}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    N, L = nt.nodes, nt.links

    out = N.new("ShaderNodeOutputMaterial"); out.location = (1400, 0)
    bsdf = N.new("ShaderNodeBsdfPrincipled"); bsdf.location = (1100, 0)
    bsdf.inputs["Roughness"].default_value = 0.55
    L.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    skin = N.new("ShaderNodeRGB"); skin.name = skin.label = "Skin"; skin.location = (-200, 300)
    skin.outputs[0].default_value = (*hex_rgb(c["skin"]), 1.0)

    uv_t = N.new("ShaderNodeUVMap"); uv_t.uv_map = "RobloxTemplate"; uv_t.location = (-800, 0)
    uv_f = N.new("ShaderNodeUVMap"); uv_f.uv_map = "Face"; uv_f.location = (-800, -500)

    def tex(label, img, uvnode, y):
        t = N.new("ShaderNodeTexImage"); t.name = t.label = label; t.location = (-550, y)
        t.image = img; t.extension = "CLIP"; t.interpolation = "Linear"
        L.new(uvnode.outputs["UV"], t.inputs["Vector"])
        return t

    pants = tex("Pants", load_image(clothing_path(c["key"], "pants")), uv_t, 150)
    shirt = tex("Shirt", load_image(clothing_path(c["key"], "shirt")), uv_t, -150)
    face = tex("Face", face_sequence(name), uv_f, -500)
    face.image_user.frame_duration = 1
    face.image_user.frame_start = 1
    face.image_user.use_cyclic = False
    face.image_user.use_auto_refresh = True

    prev = skin.outputs[0]
    x = 200
    for label, t in (("pants_w", pants), ("shirt_w", shirt), ("face_w", face)):
        attr = N.new("ShaderNodeAttribute"); attr.attribute_type = "OBJECT"
        attr.attribute_name = label; attr.location = (x - 250, -650)
        mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.location = (x - 100, -450)
        L.new(t.outputs["Alpha"], mul.inputs[0]); L.new(attr.outputs["Fac"], mul.inputs[1])
        mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.label = f"+{label[:-2]}"
        mix.location = (x, 100)
        L.new(mul.outputs[0], sock(mix.inputs, "Factor_Float"))
        L.new(prev, sock(mix.inputs, "A_Color"))
        L.new(t.outputs["Color"], sock(mix.inputs, "B_Color"))
        prev = sock(mix.outputs, "Result_Color")
        x += 280
    L.new(prev, bsdf.inputs["Base Color"])

    # Driver: face number on the rig -> sequence frame
    path = 'nodes["Face"].image_user.frame_offset'
    try:
        nt.driver_remove(path)
    except TypeError:
        pass
    fc = nt.driver_add(path)
    drv = fc.driver; drv.type = "SCRIPTED"; drv.expression = "face - 1"
    v = drv.variables.new(); v.name = "face"; v.type = "SINGLE_PROP"
    v.targets[0].id_type = "OBJECT"; v.targets[0].id = rig; v.targets[0].data_path = '["face"]'

    for o in col.objects:
        if o.type != "MESH":
            continue
        part = o.get("part", "")
        sw, pw, fw = PART_WEIGHTS.get(part, (0, 0, 1) if "Head" in part else (0, 0, 0))
        o["shirt_w"], o["pants_w"], o["face_w"] = float(sw), float(pw), float(fw)
        o.data.materials.clear()
        o.data.materials.append(mat)

    report.append({"name": name,
                   "shirt": os.path.basename(os.path.dirname(clothing_path(c["key"], "shirt"))),
                   "pants": os.path.basename(os.path.dirname(clothing_path(c["key"], "pants")))})

for m in list(bpy.data.materials):
    if m.users == 0:
        bpy.data.materials.remove(m)

result = {"materials": report}
print(f"[05] {len(report)} materials")
