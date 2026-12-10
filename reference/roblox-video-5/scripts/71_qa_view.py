"""QA close-up stills from temporary cameras (viewport, Material Preview). Globals: VIEWS = [(tag, frame, cam_xyz,
target_xyz, lens)], PCT (30). Writes renders/qa_v4/<tag>.png and returns the file list."""
# BUILD_TAG = v4-71-b
import os

import bpy
from mathutils import Vector

VIEWS = globals().get("VIEWS", [])
ISO = globals().get("ISO", {})      # tag -> object names to keep (with children / parents); all other meshes hidden
PCT = globals().get("PCT", 30)
OUT = r"D:\Nexe\Roblox Video 5\08_short\renders\qa_v4"
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene; r = sc.render
win = bpy.context.window_manager.windows[0]
area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
space = area.spaces.active; region = next(rg for rg in area.regions if rg.type == "WINDOW"); rv3d = space.region_3d
keep = (r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath, sc.camera, sc.frame_current,
        space.shading.type, rv3d.view_perspective, space.overlay.show_overlays)
camd = bpy.data.cameras.new("V4_QACam"); cam = bpy.data.objects.new("V4_QACam", camd)
sc.collection.objects.link(cam); camd.clip_start = 0.02
r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, PCT
r.image_settings.media_type = "IMAGE"; r.image_settings.file_format = "PNG"
space.shading.type = "MATERIAL"; space.overlay.show_overlays = False
files = []
try:
    for tag, f, p, t, lens in VIEWS:
        sc.frame_set(f)
        if p is None:
            sc.camera = bpy.data.objects["Dolly_Camera"]
        else:
            cam.location = p; cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
            camd.lens = lens; sc.camera = cam
        rv3d.view_perspective = "CAMERA"
        iso = ISO.get(tag)
        hidden = []
        if iso:
            keepset = set()
            for n in iso:
                o = bpy.data.objects.get(n)
                if o:
                    keepset |= {o.name} | {c.name for c in o.children_recursive}
                    p = o.parent
                    while p:
                        keepset.add(p.name); p = p.parent
            for o in sc.objects:
                if o.type in ("MESH", "CURVE", "FONT") and o.name not in keepset and not o.hide_get():
                    o.hide_set(True); hidden.append(o)
        r.filepath = os.path.join(OUT, f"{tag}.png")
        with bpy.context.temp_override(window=win, area=area, region=region, space_data=space):
            bpy.ops.render.opengl(write_still=True, view_context=True)
        files.append(r.filepath)
        for o in hidden:
            o.hide_set(False)
finally:
    bpy.data.objects.remove(cam, do_unlink=True); bpy.data.cameras.remove(camd)
    (r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath, sc.camera, fc,
     space.shading.type, rv3d.view_perspective, space.overlay.show_overlays) = keep
    sc.frame_set(fc)
result = {"files": files}
