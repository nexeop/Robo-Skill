"""Fix (Video 2): the NAV_<Set> floor-map preview planes (13_floor_maps.py) lie 3 cm above each floor.
They were render-hidden but still visible in the viewport, covering the football field etc. with the red/green map.
Hide them everywhere (render, viewport eye, camera/shadow rays), with no animation, for the whole video."""
# BUILD_TAG = v4-13b-b
import bpy

out = {}
for o in [o for o in bpy.data.objects if o.name.startswith("NAV_")]:
    if o.animation_data:
        o.animation_data_clear()
    o.hide_render = True
    o.visible_camera = o.visible_shadow = False
    o.display_type = "TEXTURED"   # shows the map if someone unhides it to check a blocking
    o.hide_set(True)
    o.hide_viewport = True        # object-level too: the view-layer hide alone got lost (red patches on the grounds, Video 4)
    out[o.name] = {"hide_render": o.hide_render, "hidden_viewport": o.hide_get()}
bpy.ops.wm.save_mainfile()
result = out
