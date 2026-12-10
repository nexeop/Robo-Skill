"""Sets step 4: render 3 test stills per location, with an exposure check.

Vertical 1080x1920 frames at 50% (EEVEE). Only the set being rendered is visible.
For indoor sets the two area lights are scaled until the frame is neither dark nor blown out:
  mean brightness between 0.36 and 0.60, and under 2% of pixels clipped to white.
Results: 08_short/renders/sets/<Set>_<n>.png and exposure.json
"""
import json
import os

import bpy
import numpy as np

OUT = r"D:\Nexe\Roblox Video 1\08_short\renders\sets"
os.makedirs(OUT, exist_ok=True)
scene = bpy.context.scene
SETS = ["Kitchen", "BusStop", "Classroom", "FootballField", "Mall", "LivingRoom"]
ONLY = globals().get("ONLY_SETS") or SETS

r = scene.render
r.engine = "BLENDER_EEVEE"
r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, 50
r.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = 0.0
scene.eevee.taa_render_samples = 48
if hasattr(scene.eevee, "use_raytracing"):
    scene.eevee.use_raytracing = True
if hasattr(scene.eevee, "use_shadows"):
    scene.eevee.use_shadows = True


def stats(path):
    img = bpy.data.images.load(path, check_existing=False)
    px = np.array(img.pixels[:], dtype=np.float32).reshape(-1, 4)[:, :3]
    bpy.data.images.remove(img)
    lum = px @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    return float(lum.mean()), float((px.min(axis=1) > 0.985).mean())


def show_only(name):
    for s in SETS:
        c = bpy.data.collections.get(f"SET_{s}")
        if c:
            c.hide_render = (s != name)
    lib = bpy.data.collections.get("LIB_Assets")
    if lib:
        lib.hide_render = True


def cams_of(name):
    c = bpy.data.collections[f"SET_{name}"]
    return sorted((o for o in c.all_objects if o.type == "CAMERA"), key=lambda o: o.name)


def render(cam, path):
    scene.camera = cam
    r.filepath = path
    bpy.ops.render.render(write_still=True)
    return stats(path)


report = {}
for name in ONLY:
    show_only(name)
    col = bpy.data.collections[f"SET_{name}"]
    lights = [o for o in col.all_objects if o.type == "LIGHT" and o.get("room_light")]
    cams = cams_of(name)
    tries = []
    if lights:  # tune on the wide shot
        for _ in range(4):
            mean, clip = render(cams[0], os.path.join(OUT, f"{name}_1.png"))
            tries.append((round(mean, 3), round(clip, 4), round(lights[0].data.energy, 1)))
            if 0.36 <= mean <= 0.60 and clip < 0.02:
                break
            factor = 0.45 / max(mean, 0.05)
            if clip >= 0.02:
                factor = min(factor, 0.7)
            factor = max(0.4, min(factor, 3.0))
            for l in lights:
                l.data.energy *= factor
    shots = {}
    for i, cam in enumerate(cams, start=1):
        p = os.path.join(OUT, f"{name}_{i}.png")
        mean, clip = render(cam, p)
        shots[cam.name] = {"file": p, "mean": round(mean, 3), "clipped": round(clip, 4)}
    report[name] = {"tuning": tries, "light_power_W": [round(l.data.energy, 1) for l in lights], "shots": shots}

for s in SETS:
    c = bpy.data.collections.get(f"SET_{s}")
    if c:
        c.hide_render = False
json.dump(report, open(os.path.join(OUT, "exposure.json"), "w"), indent=2)
bpy.ops.wm.save_mainfile()
result = report
