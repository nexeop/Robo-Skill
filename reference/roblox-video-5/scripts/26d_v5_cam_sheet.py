"""Viewport contact sheet of the Dolly camera (voiceover-camera-animation QA): start / mid-key / end of every shot,
OpenGL render in Material Preview (scene world + lights, overlays off), composited with numpy into
renders/sheet_<a>-<b>.png (4 shots x 3 frames per row). Usage: SHEET_SHOTS = (1, 12); exec this file."""
# BUILD_TAG = v5-26d-b
import os

import bpy
import numpy as np

sc = bpy.context.scene
OUT = bpy.path.abspath("//renders")
os.makedirs(OUT, exist_ok=True)
A, B = globals().get("SHEET_SHOTS", (1, 12))
mk = sorted(sc.timeline_markers, key=lambda m: m.frame)
shots = [(m.name, m.frame, (mk[i + 1].frame - 1) if i + 1 < len(mk) else sc.frame_end) for i, m in enumerate(mk)]
shots = [s for s in shots if A <= int(s[0][2:]) <= B]

area = next(a for a in bpy.context.screen.areas if a.type == "VIEW_3D")
sp = area.spaces.active
old = (sp.shading.type, sp.overlay.show_overlays, sp.region_3d.view_perspective, sc.render.resolution_percentage,
       sc.render.image_settings.file_format)
sp.shading.type = "MATERIAL"; sp.shading.use_scene_lights = True; sp.shading.use_scene_world = True
sp.overlay.show_overlays = False; sp.region_3d.view_perspective = "CAMERA"
sc.render.resolution_percentage = globals().get('SHEET_PCT', 15)
sc.render.image_settings.media_type = "IMAGE"; sc.render.image_settings.file_format = "PNG"
win = bpy.context.window
reg = next(r for r in area.regions if r.type == "WINDOW")
tiles = []
FRAMES = globals().get("SHEET_FRAMES")            # optional: explicit frames (FX checks) instead of start/mid/end
_jobs = [f for f in FRAMES] if FRAMES else [f for name, f0, f1 in shots for f in (f0 + 1, (f0 + f1) // 2, f1 - 1)]
for f in _jobs:
    if True:
        sc.frame_set(f)
        with bpy.context.temp_override(window=win, area=area, region=reg):
            bpy.ops.render.opengl(write_still=False, view_context=True)
        img = bpy.data.images["Render Result"]
        path = os.path.join(OUT, "_tile.png")
        img.save_render(path)
        t = bpy.data.images.load(path, check_existing=False)
        w, h = t.size
        px = np.array(t.pixels[:], dtype=np.float32).reshape(h, w, 4)
        bpy.data.images.remove(t)
        px[:3, :, :3] = 0.0; px[:, :3, :3] = 0.0            # thin black border
        tiles.append(px)
h, w = tiles[0].shape[:2]
cols = min(12, len(tiles))
rows = (len(tiles) + cols - 1) // cols
sheet = np.ones((rows * h, cols * w, 4), dtype=np.float32) * 0.15
for i, t in enumerate(tiles):
    r, c = divmod(i, cols)
    r = rows - 1 - r                                       # first row at the top
    sheet[r * h:(r + 1) * h, c * w:(c + 1) * w] = t[:h, :w]
nm = "SHEET_FX" if FRAMES else f"SHEET_{A}-{B}"
im = bpy.data.images.get(nm) or bpy.data.images.new(nm, cols * w, rows * h, alpha=True)
if tuple(im.size) != (cols * w, rows * h):
    im.scale(cols * w, rows * h)
im.pixels.foreach_set(sheet.ravel())
im.filepath_raw = os.path.join(OUT, f"sheet_{A}-{B}.png"); im.file_format = "PNG"; im.save()
sp.shading.type, sp.overlay.show_overlays, sp.region_3d.view_perspective = old[0], old[1], old[2]
sc.render.resolution_percentage = old[3]
result = {"sheet": im.filepath_raw, "tiles": len(tiles), "size": (cols * w, rows * h)}
