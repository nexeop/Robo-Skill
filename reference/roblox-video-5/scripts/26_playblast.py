# BUILD_TAG = v4-26-c
"""Viewport playblast of the whole Short (no EEVEE/Cycles render): Material Preview shading with the scene's own
lights + world, camera view, overlays off, 50 % (540x960), 30 fps, voiceover muxed in.
-> 08_short/renders/playblast_<end>f.mp4. Globals: PB_END, PB_PCT, PB_SHADING ("MATERIAL" | "SOLID")."""
import os

import bpy

sc = bpy.context.scene
END = globals().get("PB_END", sc.frame_end)
START = globals().get("PB_START", 1)
PCT = globals().get("PB_PCT", 50)
SHADING = globals().get("PB_SHADING", "MATERIAL")
OUT = globals().get("PB_OUT") or os.path.join(r"D:\Nexe\Roblox Video 5\08_short\renders", f"playblast_{END}f.mp4")

win = bpy.context.window_manager.windows[0]
areas = [a for a in win.screen.areas if a.type == "VIEW_3D"]
area = max(areas, key=lambda a: a.width * a.height)
space = area.spaces.active
region = next(r for r in area.regions if r.type == "WINDOW")
sh = space.shading
r = sc.render
fmt = r.image_settings
keep = dict(stype=sh.type, sw=getattr(sh, "use_scene_world", False), sl=getattr(sh, "use_scene_lights", False),
            ov=space.overlay.show_overlays, gz=space.show_gizmo, persp=space.region_3d.view_perspective,
            pct=r.resolution_percentage, fp=r.filepath, fs=sc.frame_start, fe=sc.frame_end,
            media=getattr(fmt, "media_type", None), ff=fmt.file_format)

for c in bpy.data.collections:
    if c.name.startswith("SET_"):
        c.hide_viewport = False
for o in bpy.data.objects:                      # never show the NAV_ floor-map planes (red/green patches on the grounds)
    if o.name.startswith("NAV_"):
        o.hide_viewport = True; o.hide_set(True)
sh.type = SHADING
if SHADING == "MATERIAL":
    sh.use_scene_world = True
    sh.use_scene_lights = True
space.overlay.show_overlays = False
space.show_gizmo = False
space.region_3d.view_perspective = "CAMERA"
r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, PCT
sc.frame_start, sc.frame_end = START, END
if hasattr(fmt, "media_type"):
    fmt.media_type = "VIDEO"
fmt.file_format = "FFMPEG"
r.ffmpeg.format = "MPEG4"
r.ffmpeg.codec = "H264"
r.ffmpeg.constant_rate_factor = "HIGH"
sc.use_audio = True
r.ffmpeg.audio_codec = "AAC"
r.ffmpeg.audio_bitrate = 192
r.filepath = OUT
with bpy.context.temp_override(window=win, area=area, region=region):
    bpy.ops.render.opengl(animation=True, view_context=True)

# restore (media_type before file_format, or the enum lookup fails)
if keep["media"] is not None:
    fmt.media_type = keep["media"]
fmt.file_format = keep["ff"]
r.resolution_percentage, r.filepath = keep["pct"], keep["fp"]
sc.frame_start, sc.frame_end = keep["fs"], keep["fe"]
sh.type = keep["stype"]
if hasattr(sh, "use_scene_world"):
    sh.use_scene_world, sh.use_scene_lights = keep["sw"], keep["sl"]
space.overlay.show_overlays, space.show_gizmo = keep["ov"], keep["gz"]
space.region_3d.view_perspective = keep["persp"]
result = {"video": OUT, "frames": END, "shading": SHADING, "pct": PCT}
