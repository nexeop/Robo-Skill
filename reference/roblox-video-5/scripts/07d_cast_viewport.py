"""Cast QA (Video 4): viewport stills (Material Preview shading, no EEVEE/Cycles render) of every character -
full body front, head 3/4 and back - plus one labelled sheet. Run with cast.blend open (or short.blend).
Restores the viewport shading, view and render settings it touched."""
# BUILD_TAG = v4cast-07d-a
import os
import subprocess

import bpy
from mathutils import Vector

exec(open(r"D:\Nexe\Roblox Video 5\08_short\scripts\00_config.py", encoding="utf-8").read())
PCT = globals().get("PCT", 35)
TAG = globals().get("TAG", "cast")
WHO = globals().get("WHO") or CAST
OUT = os.path.join(RENDERS, "cast_v4")
os.makedirs(OUT, exist_ok=True)

sc = bpy.context.scene
r = sc.render
win = bpy.context.window_manager.windows[0]
area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
space = area.spaces.active
region = next(rg for rg in area.regions if rg.type == "WINDOW")
rv3d = space.region_3d
keep_r = (r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath, sc.camera, r.film_transparent)
keep_v = (space.shading.type, rv3d.view_perspective, space.overlay.show_overlays)

r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, PCT
r.image_settings.media_type = "IMAGE"; r.image_settings.file_format = "PNG"
camd = bpy.data.cameras.new("V4_CastCam"); cam = bpy.data.objects.new("V4_CastCam", camd)
sc.collection.objects.link(cam); sc.camera = cam; camd.clip_start = 0.02
space.shading.type = "MATERIAL"
space.overlay.show_overlays = False
rv3d.view_perspective = "CAMERA"

files = []
try:
    for n in WHO:
        rig = bpy.data.objects["RIG_" + n]
        h = bpy.data.objects[n + "_Head"]
        ws = [h.matrix_world @ Vector(c) for c in h.bound_box]
        hc = sum(ws, Vector()) / 8
        base = rig.matrix_world.translation
        tall = hc.z + 0.2
        for view, eye, tgt in (
                ("body", base + Vector((0.0, 3.4, tall * 0.55)), base + Vector((0, 0, tall * 0.5))),
                ("head", hc + Vector((0.75, 1.35, 0.1)), hc + Vector((0, 0, -0.08))),
                ("back", base + Vector((-1.2, -2.6, tall * 0.6)), base + Vector((0, 0, tall * 0.5)))):
            cam.location = eye
            cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
            camd.lens = 50
            r.filepath = os.path.join(OUT, f"{TAG}_{n}_{view}.png")
            with bpy.context.temp_override(window=win, area=area, region=region, space_data=space):
                bpy.ops.render.opengl(write_still=True, view_context=True)
            files.append(r.filepath)
finally:
    bpy.data.objects.remove(cam, do_unlink=True); bpy.data.cameras.remove(camd)
    (r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath, sc.camera, r.film_transparent) = keep_r
    (space.shading.type, rv3d.view_perspective, space.overlay.show_overlays) = keep_v

sheet = os.path.join(RENDERS, f"{TAG}_sheet.png")
py = r"C:\Users\marvel\AppData\Local\Python\pythoncore-3.14-64\python.exe"
cp = subprocess.run([py, os.path.join(SCRIPTS, "sheet.py"), sheet, "--cols", "9", "--h", "420"] + files,
                    capture_output=True, creationflags=0x08000000)
result = {"sheet": sheet, "n": len(files), "log": (cp.stdout + cp.stderr).decode("utf-8", "replace")[-300:]}
