# BUILD_TAG = v4-25-a
"""Animation step 4: fast preview video with the narration (EEVEE 4 samples, no raytracing, 324x576, 30 fps).

Renders frames scene.frame_start..frame_end (or PREVIEW_END) to
08_short/renders/preview_<end>f.mp4 with the voiceover muxed in. Cameras switch on the shot markers.
"""
import os

import bpy

scene = bpy.context.scene
END = globals().get("PREVIEW_END", scene.frame_end)
OUT = os.path.join(r"D:\Nexe\Roblox Video 5\08_short\renders", f"preview_{END}f.mp4")
for c in bpy.data.collections:          # everything on; parked characters are far away
    if c.name.startswith("SET_"):
        c.hide_render = False
lib = bpy.data.collections.get("LIB_Assets")
if lib:
    lib.hide_render = True
r = scene.render
r.engine = "BLENDER_EEVEE"
r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, 30
scene.eevee.taa_render_samples = 4          # user: EEVEE, 4 samples, raytracing off, 30 %
if hasattr(scene.eevee, "use_raytracing"):
    scene.eevee.use_raytracing = False
r.use_motion_blur = False
scene.view_settings.view_transform = "AgX"
scene.frame_start, scene.frame_end = 1, END
fmt = r.image_settings
if hasattr(fmt, "media_type"):
    fmt.media_type = "VIDEO"
fmt.file_format = "FFMPEG"
r.ffmpeg.format = "MPEG4"
r.ffmpeg.codec = "H264"
r.ffmpeg.constant_rate_factor = "MEDIUM"
r.ffmpeg.ffmpeg_preset = "REALTIME" if "REALTIME" in [i.identifier for i in r.ffmpeg.bl_rna.properties["ffmpeg_preset"].enum_items] else "GOOD"
scene.use_audio = True           # sequencer sound ON in the render (False mutes it)
r.use_sequencer = True           # needed for the sound to reach the video; the sequencer holds only
                                 # the sound strip, so the picture is still the 3D scene
r.ffmpeg.audio_codec = "AAC"
r.ffmpeg.audio_bitrate = 192
r.filepath = OUT
bpy.ops.render.render(animation=True)
result = {"video": OUT, "frames": END}
