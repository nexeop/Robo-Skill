"""Animation step 1: make short.blend = sets.blend + the cast + the narration + the Dolly Camera Rig.

sets.blend and cast.blend stay untouched (short.blend is a "save as" of sets.blend). Run with sets.blend or
short.blend open. If short.blend already exists it is backed up first as short_backup_before_assemble.blend.
The Dolly Camera Rig (Dolly_Rig / Dolly_Camera + WGT- bone shapes, collection CAMERA_RIG) comes from the
Video 1 short.blend; 33_dolly_camera.py clears its old moves and keys new ones for this short.
"""
# BUILD_TAG = v5-20-a
import os
import shutil

import bpy

ROOT = r"D:\Nexe"
SHORT = os.path.join(ROOT, r"Roblox Video 5\08_short")
SETS_BLEND = os.path.join(SHORT, "sets.blend")
CAST_BLEND = os.path.join(SHORT, "cast.blend")
SHORT_BLEND = os.path.join(SHORT, "short.blend")
DOLLY_SRC = os.path.join(ROOT, r"Roblox Video 1\08_short\short.blend")
# WAV copy of the narration (19_narration_wav.py) - Blender's mixer played the MP3 back silent
AUDIO = os.path.join(ROOT, r"Roblox Video 5\03_audio\narration.wav")
CAST = ["Narrator", "Max", "Mom"]

if bpy.data.filepath.lower() != SHORT_BLEND.lower():
    if os.path.exists(SHORT_BLEND):
        shutil.copy2(SHORT_BLEND, os.path.join(SHORT, "short_backup_before_assemble.blend"))
    if bpy.data.filepath.lower() != SETS_BLEND.lower() or bpy.data.is_dirty:
        bpy.ops.wm.open_mainfile(filepath=SETS_BLEND)          # the saved sets, never unsaved edits
    bpy.ops.wm.save_as_mainfile(filepath=SHORT_BLEND)

scene = bpy.context.scene
scene.name = "SHORT"
cast_col = bpy.data.collections.get("CAST") or bpy.data.collections.new("CAST")
if cast_col.name not in scene.collection.children:
    scene.collection.children.link(cast_col)

# ---- the cast: CHR_<Name> (+ <Name>_V2_Acc accessories, WGT_<Name> bone shapes), whatever nesting cast.blend has
missing = [n for n in CAST if f"RIG_{n}" not in bpy.data.objects]
if missing:
    with bpy.data.libraries.load(CAST_BLEND, link=False) as (src, dst):
        want = [c for c in src.collections if c.startswith("CHR_") or c.endswith("_V2_Acc") or c.startswith("WGT_")]
        dst.collections = want
    loaded = [c for c in dst.collections if c is not None]
    nested = {ch.name for c in loaded for ch in c.children_recursive}
    for c in loaded:
        if c.name not in nested:
            cast_col.children.link(c)
for c in [c for c in bpy.data.collections if c.name.startswith("WGT_")]:          # rig bone shapes: never render
    c.hide_render = True
    for o in [o for o in c.all_objects if o is not None]:
        o.hide_render = True

# ---- the one camera: Dolly Camera Rig
if "Dolly_Rig" not in bpy.data.objects:
    with bpy.data.libraries.load(DOLLY_SRC, link=False) as (src, dst):
        dst.collections = [c for c in src.collections if c == "CAMERA_RIG"]
    rigc = dst.collections[0]
    scene.collection.children.link(rigc)
for o in [o for o in bpy.data.objects if o.type == "CAMERA" and o.name != "Dolly_Camera"]:
    cd = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if cd.users == 0:
        bpy.data.cameras.remove(cd)
scene.camera = bpy.data.objects["Dolly_Camera"]

# ---- narration on the timeline
scene.render.fps = 30          # the Short runs at 30 fps
scene.render.fps_base = 1.0
seq = scene.sequence_editor or scene.sequence_editor_create()
strips = seq.strips if hasattr(seq, "strips") else seq.sequences
for s in list(strips):
    if s.name == "NARRATION":
        strips.remove(s)
snd = strips.new_sound("NARRATION", AUDIO, channel=1, frame_start=1)
scene.frame_start = 1
scene.frame_end = int(round(snd.frame_final_duration)) + 1
scene.use_audio = True               # sound ON (False mutes it)
scene.render.use_sequencer = True    # only a sound strip lives there: picture = 3D scene, plus the sound

bpy.ops.wm.save_mainfile()
result = {"file": bpy.data.filepath, "cast": [n for n in CAST if f"RIG_{n}" in bpy.data.objects],
          "audio": AUDIO, "frame_end": scene.frame_end,
          "camera_rig": [o.name for o in bpy.data.collections["CAMERA_RIG"].objects]}
