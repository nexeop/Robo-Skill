r"""Cast swap (Video 5): replace the Video 4-look characters in short.blend with the StyleV2 restyled characters
(D:\Nexe\characters\<Name>\<Name>_StyleV2.blend), keeping ALL animation: the old rig's action (root, pose, face, mouth
keys) is re-assigned to the new rig; hand props are re-parented, FX constraints re-targeted; the orange tint is
rebuilt by 24c_v5_story.py afterwards. Old character data is renamed OLD_* then deleted. Backup first.
Rigs, bones and scales are identical (checked), so poses and contacts carry over 1:1."""
# BUILD_TAG = v5-01b-b
import os

import bpy

SHORT = r"D:\Nexe\Roblox Video 5\08_short"
NAMES = ["Narrator", "Max", "Mom"]
sc = bpy.context.scene
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SHORT, "short_backup_before_styleV2.blend"), copy=True)
cast_col = bpy.data.collections["CAST"]
log = {}

for n in NAMES:
    old_rig = bpy.data.objects["RIG_" + n]
    act = old_rig.animation_data.action
    slot_id = old_rig.animation_data.action_slot.identifier if old_rig.animation_data.action_slot else None
    # 1) rename every old datablock of this character out of the way
    old_cols = [c for c in bpy.data.collections if c.name in ("CHR_" + n, "WGT_" + n, n + "_V2_Acc")]
    old_objs = set()
    for c in old_cols:
        old_objs |= set(c.all_objects)
    old_objs |= {old_rig} | set(old_rig.children_recursive)
    old_objs = {o for o in old_objs if not o.name.startswith(("PROP_", "PFX_"))}
    mats = set()
    for o in old_objs:
        if o.type == "MESH":
            for s in o.material_slots:
                if s.material and not s.material.name.startswith("OLD_"):
                    mats.add(s.material)
    for m in mats:
        m.name = "OLD_" + m.name
    for o in old_objs:
        o.name = "OLD_" + o.name
        if o.data is not None and o.data.users == 1:
            o.data.name = "OLD_" + o.data.name
    for c in old_cols:
        c.name = "OLD_" + c.name
    # 2) append the StyleV2 character
    p = os.path.join(r"D:\Nexe\characters", n, n + "_StyleV2.blend")
    with bpy.data.libraries.load(p, link=False) as (src, dst):
        dst.collections = [c for c in src.collections if c == "CHR_" + n]
    new_col = dst.collections[0]
    cast_col.children.link(new_col)
    new_rig = bpy.data.objects["RIG_" + n]
    # StyleV2 assets are saved with the armature in REST position: the mesh would not follow the animation
    new_rig.data.pose_position = "POSE"
    # 3) the animation: same action, same slot
    stray = new_rig.animation_data.action if new_rig.animation_data else None
    new_rig.animation_data_create()
    new_rig.animation_data.action = act
    if hasattr(new_rig.animation_data, "action_slot"):
        slot = next((s for s in act.slots if s.identifier == slot_id), None) or act.slots[0]
        new_rig.animation_data.action_slot = slot
    if stray and stray != act and stray.users == 0:
        bpy.data.actions.remove(stray)
    for k in ("face", "mouth"):                    # custom props the face system drives from (Narrator V2 had no mouth)
        if k not in new_rig:
            new_rig[k] = 1
        ui = new_rig.id_properties_ui(k); ui.update(min=0, max=999)
    if "face_default_emotion" in old_rig:
        new_rig["face_default_emotion"] = old_rig["face_default_emotion"]
    # 4) hand props + FX constraints
    moved = []
    for o in list(bpy.data.objects):
        if o.parent == old_rig and o.name.startswith("PROP_"):
            mpi, mb, pb, pt = o.matrix_parent_inverse.copy(), o.matrix_basis.copy(), o.parent_bone, o.parent_type
            o.parent = new_rig; o.parent_type = pt; o.parent_bone = pb
            o.matrix_parent_inverse = mpi; o.matrix_basis = mb
            moved.append(o.name)
        for c in o.constraints:
            if getattr(c, "target", None) == old_rig:
                c.target = new_rig; moved.append(o.name + ":" + c.name)
    # 5) bone shapes never render
    for c in [c for c in bpy.data.collections if c.name.startswith("WGT_" + n)]:
        c.hide_render = True
        for o in c.all_objects:
            o.hide_render = True
    # 6) delete the old character
    for o in old_objs:
        bpy.data.objects.remove(o, do_unlink=True)
    for c in old_cols:
        bpy.data.collections.remove(c)
    log[n] = {"action": act.name, "slot": slot_id, "moved": moved,
              "mouth_img": [nd.image.name for o in new_col.all_objects if o.type == "MESH"
                            for s in o.material_slots if s.material for nd in s.material.node_tree.nodes
                            if nd.name == "Mouth" and nd.image][:1]}
bpy.data.orphans_purge(do_recursive=True)
# per-character mouth image (render lip-sync gotcha)
for n in NAMES:
    m = bpy.data.materials.get("MAT_" + n)
    nd = m.node_tree.nodes.get("Mouth") if m else None
    if nd and nd.image and nd.image.users > 1 and nd.image.name != "MOUTHS_" + n:
        nd.image = nd.image.copy(); nd.image.name = "MOUTHS_" + n
bpy.ops.file.make_paths_relative()
bpy.ops.wm.save_mainfile()
missing = [i.filepath for i in bpy.data.images if i.filepath and not i.packed_file and i.source in ("FILE", "SEQUENCE")
           and not os.path.exists(bpy.path.abspath(i.filepath))]
result = {"log": log, "missing_images": missing[:10]}
