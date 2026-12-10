"""Sets QA (Video 4): viewport stills (Material Preview, no EEVEE/Cycles) of the Video 4 dressing, 9:16,
plus one labelled sheet. Temporarily shows the hidden states (seated skeleton, clean bedroom, prop library) for
their own stills only. Restores the view, shading and visibility it touched. Run with sets.blend (or short.blend) open."""
# BUILD_TAG = v4sets-12-b
import os
import subprocess

import bpy
from mathutils import Vector

exec(open(r"D:\Nexe\Roblox Video 4\08_short\scripts\00_config.py", encoding="utf-8").read())
PCT = globals().get("PCT", 40)
OUT = os.path.join(RENDERS, "sets_v4")
os.makedirs(OUT, exist_ok=True)

ONLY = globals().get("ONLY")   # optional list of view names
VIEWS = [  # name, eye, target, lens, show (objects/collections to show for this still), hide
    ("cla_wide", (203.6, -4.6, 2.1), (199.6, 2.0, 0.9), 20, [], []),
    ("cla_skeleton", (202.5, 1.2, 1.05), (204.35, 2.2, 0.65), 35, [], []),
    ("cla_seated_skeleton", (195.7, 2.9, 1.15), (197.4, 3.85, 0.6), 30, ["V4_Skeleton_Seated"], []),
    ("cla_fan", (198.2, -3.0, 1.4), (200.0, -1.1, 2.75), 28, [], []),
    ("bus_front", (109.5, 3.0, 2.2), (101.5, -3.4, 1.3), 24, [], []),
    ("bus_rear", (93.0, -0.6, 1.8), (100.0, -3.4, 1.4), 22, [], []),
    ("mall_circle", (399.1, -5.0, 2.5), (400.0, 1.4, 0.6), 20, [], []),
    ("mall_kiosk", (401.6, -4.2, 1.3), (400.0, -1.6, 0.9), 30, [], []),
    ("bed_messy", (503.4, -3.4, 1.9), (498.6, 2.2, 0.4), 20, [], []),
    ("bed_clean", (503.4, -3.4, 1.9), (498.6, 2.2, 0.4), 20, ["V4_Bedroom_Clean"], ["V4_Bedroom_Mess"]),
    ("bed_door", (500.6, 2.2, 1.3), (500.05, -4.0, 1.0), 24, [], []),
    ("bed_desk", (502.2, 0.6, 1.3), (503.55, -0.3, 0.75), 30, [], []),
    ("kit_dinner", (-2.4, -0.2, 1.65), (-2.4, -1.8, 0.9), 26, [], []),
    ("kit_cookiejar", (-0.1, -2.35, 1.35), (-0.1, -1.3, 1.12), 35, [], []),
    ("proplib", (602.6, 3.0, 1.5), (600.0, 3.0, 1.05), 24, ["V4_PropLib"], []),
]

sc = bpy.context.scene
r = sc.render
win = bpy.context.window_manager.windows[0]
area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
space = area.spaces.active
region = next(rg for rg in area.regions if rg.type == "WINDOW")
rv3d = space.region_3d
keep_r = (r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath, sc.camera)
keep_v = (space.shading.type, rv3d.view_perspective, space.overlay.show_overlays, space.clip_end)
r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, PCT
r.image_settings.media_type = "IMAGE"; r.image_settings.file_format = "PNG"
camd = bpy.data.cameras.new("V4_SetCam"); cam = bpy.data.objects.new("V4_SetCam", camd)
sc.collection.objects.link(cam); sc.camera = cam; camd.clip_start = 0.02; camd.clip_end = 400
space.shading.type = "MATERIAL"; space.overlay.show_overlays = False; rv3d.view_perspective = "CAMERA"


def layer_col(name, lc=None):
    lc = lc or bpy.context.view_layer.layer_collection
    if lc.name == name:
        return lc
    for ch in lc.children:
        f = layer_col(name, ch)
        if f:
            return f
    return None


def objs_of(name):
    if name in bpy.data.collections:
        return list(bpy.data.collections[name].all_objects)
    o = bpy.data.objects.get(name)
    return [o] + list(o.children_recursive) if o else []


files = []
if ONLY:
    VIEWS = [v for v in VIEWS if v[0] in ONLY]
try:
    for name, eye, tgt, lens, show, hide_ in VIEWS:
        undo = []
        for n in show:
            lc = layer_col(n)
            if lc and lc.hide_viewport:
                lc.hide_viewport = False; undo.append(("lc", lc, True))
            for o in objs_of(n):
                if o.hide_viewport:
                    o.hide_viewport = False; undo.append(("ob", o, True))
        for n in hide_:
            for o in objs_of(n):
                if not o.hide_viewport:
                    o.hide_viewport = True; undo.append(("ob", o, False))
        cam.location = eye
        cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
        camd.lens = lens
        r.filepath = os.path.join(OUT, f"v4set_{name}.png")
        with bpy.context.temp_override(window=win, area=area, region=region, space_data=space):
            bpy.ops.render.opengl(write_still=True, view_context=True)
        files.append(r.filepath)
        for kind, x, val in undo:
            x.hide_viewport = val
finally:
    bpy.data.objects.remove(cam, do_unlink=True); bpy.data.cameras.remove(camd)
    (r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath, sc.camera) = keep_r
    (space.shading.type, rv3d.view_perspective, space.overlay.show_overlays, space.clip_end) = keep_v

sheet = os.path.join(RENDERS, "sets_v4_sheet.png")
py = r"C:\Users\marvel\AppData\Local\Python\pythoncore-3.14-64\python.exe"
cp = subprocess.run([py, os.path.join(SCRIPTS, "sheet.py"), sheet, "--cols", "8", "--h", "560"] + files,
                    capture_output=True, creationflags=0x08000000)
result = {"sheet": sheet, "n": len(files), "log": (cp.stdout + cp.stderr).decode("utf-8", "replace")[-300:]}
