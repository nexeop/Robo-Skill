"""QA (Video 4): one viewport still (Material Preview, no render) per shot through its BLOCKING camera
(scene["shot_blocking"], or the Dolly_Camera when CAM="dolly"), at the frame given in AT (default: the shot's key
moment, else its middle), + one labelled sheet. Restores view, shading, camera and frame.
Globals: SHOTS_ONLY (list of ids), AT {id: frame}, PCT, TAG, CAM ("blocking" | "dolly").
"""
# BUILD_TAG = v4-26b-b
import json
import os
import subprocess

import bpy
from mathutils import Vector

ROOT = r"D:\Nexe\Roblox Video 5\08_short"
OUT = os.path.join(ROOT, "renders", "shots_v4")
os.makedirs(OUT, exist_ok=True)
PCT = globals().get("PCT", 25)
TAG = globals().get("TAG", "block")
CAMMODE = globals().get("CAM", "blocking")
ONLY = globals().get("SHOTS_ONLY")
AT = globals().get("AT", {})
sc = bpy.context.scene
blk = json.loads(sc["shot_blocking"])
blk.update({str(k): v for k, v in globals().get("CAMS", {}).items()})   # optional per-shot camera override
mk = sorted((m.frame, m.name) for m in sc.timeline_markers if m.name.startswith("SH"))
ranges = {}
for i, (f, n) in enumerate(mk):
    ranges[int(n[2:])] = (f, (mk[i + 1][0] - 1) if i + 1 < len(mk) else sc.frame_end)

r = sc.render
win = bpy.context.window_manager.windows[0]
area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
space = area.spaces.active
region = next(rg for rg in area.regions if rg.type == "WINDOW")
rv3d = space.region_3d
keep = (r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath, sc.camera, sc.frame_current,
        space.shading.type, rv3d.view_perspective, space.overlay.show_overlays)
r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, PCT
r.image_settings.media_type = "IMAGE"; r.image_settings.file_format = "PNG"
camd = bpy.data.cameras.new("V4_QACam"); cam = bpy.data.objects.new("V4_QACam", camd)
sc.collection.objects.link(cam); camd.clip_start = 0.03; camd.clip_end = 500
space.shading.type = "MATERIAL"; space.overlay.show_overlays = False
files = []
try:
    for sid in sorted(ranges):
        if ONLY and sid not in ONLY:
            continue
        f0, f1 = ranges[sid]
        f = int(AT.get(sid, AT.get(str(sid), (f0 + f1) // 2)))
        sc.frame_set(f)
        if CAMMODE == "dolly":
            sc.camera = bpy.data.objects["Dolly_Camera"]
        else:
            p, t, lens = blk[str(sid)]
            cam.location = p
            cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
            camd.lens = lens
            sc.camera = cam
        rv3d.view_perspective = "CAMERA"
        r.filepath = os.path.join(OUT, f"{TAG}_SH{sid:02d}_f{f}.png")
        with bpy.context.temp_override(window=win, area=area, region=region, space_data=space):
            bpy.ops.render.opengl(write_still=True, view_context=True)
        files.append(r.filepath)
finally:
    bpy.data.objects.remove(cam, do_unlink=True); bpy.data.cameras.remove(camd)
    (r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath, sc.camera, fc,
     space.shading.type, rv3d.view_perspective, space.overlay.show_overlays) = keep
    sc.frame_set(fc)
sheet = os.path.join(ROOT, "renders", f"{TAG}_sheet.png")
py = r"C:\Users\marvel\AppData\Local\Python\pythoncore-3.14-64\python.exe"
cp = subprocess.run([py, os.path.join(ROOT, "scripts", "sheet.py"), sheet, "--cols", "10", "--h", "480"] + files,
                    capture_output=True, creationflags=0x08000000)
result = {"sheet": sheet, "n": len(files), "log": (cp.stdout + cp.stderr).decode("utf-8", "replace")[-200:]}
