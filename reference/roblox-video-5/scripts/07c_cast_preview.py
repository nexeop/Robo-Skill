"""Cast QA (Video 3): EEVEE stills of every character - full body front, head 3/4 and back - and one sheet.
Run with cast.blend open. EEVEE 4 samples, raytracing off. Restores render settings."""
# BUILD_TAG = v4cast-07c-b
import os
import subprocess

import bpy
from mathutils import Vector

exec(open(r"D:\Nexe\Roblox Video 5\08_short\scripts\00_config.py", encoding="utf-8").read())
PCT = globals().get("PCT", 35)
TAG = globals().get("TAG", "cast")
WHO = globals().get("WHO") or CAST
OUT = os.path.join(RENDERS, "cast_v3")
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
r, ee = sc.render, sc.eevee
keep = (r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath, sc.camera, ee.taa_render_samples, ee.use_raytracing)
r.engine = "BLENDER_EEVEE"; r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, PCT
r.image_settings.media_type = "IMAGE"; r.image_settings.file_format = "PNG"
ee.taa_render_samples = 4; ee.use_raytracing = False
camd = bpy.data.cameras.new("V3_CastCam"); cam = bpy.data.objects.new("V3_CastCam", camd)
sc.collection.objects.link(cam); sc.camera = cam; camd.clip_start = 0.02
added_light = None
if not any(o.type == "LIGHT" for o in sc.objects):
    ld = bpy.data.lights.new("V3_CastSun", "SUN"); ld.energy = 3.0
    added_light = bpy.data.objects.new("V3_CastSun", ld); sc.collection.objects.link(added_light)
    added_light.rotation_euler = (0.9, 0.0, 0.5)
files = []
for n in WHO:
    rig = bpy.data.objects["RIG_" + n]
    h = bpy.data.objects[n + "_Head"]
    ws = [h.matrix_world @ Vector(c) for c in h.bound_box]
    hc = sum(ws, Vector()) / 8
    base = rig.matrix_world.translation
    tall = hc.z + 0.2
    for view, eye, tgt, lens in (
            ("body", base + Vector((0.0, 3.4, tall * 0.55)), base + Vector((0, 0, tall * 0.5)), 50),
            ("head", hc + Vector((0.75, 1.35, 0.1)), hc + Vector((0, 0, -0.08)), 50),
            ("back", base + Vector((-1.2, -2.6, tall * 0.6)), base + Vector((0, 0, tall * 0.5)), 50)):
        cam.location = eye
        cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
        camd.lens = lens
        r.filepath = os.path.join(OUT, f"{TAG}_{n}_{view}.png")
        bpy.ops.render.render(write_still=True)
        files.append(r.filepath)
bpy.data.objects.remove(cam, do_unlink=True); bpy.data.cameras.remove(camd)
if added_light:
    ld = added_light.data; bpy.data.objects.remove(added_light, do_unlink=True); bpy.data.lights.remove(ld)
(r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath, sc.camera, ee.taa_render_samples, ee.use_raytracing) = keep
sheet = os.path.join(RENDERS, f"{TAG}_sheet.png")
cp = subprocess.run(["python", os.path.join(SCRIPTS, "sheet.py"), sheet, "--cols", "9", "--h", "420"] + files, capture_output=True, text=True)
result = {"sheet": sheet, "n": len(files), "log": (cp.stdout + cp.stderr)[-300:]}
