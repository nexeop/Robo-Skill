"""Viewport check views for the Video 5 sets (Material Preview with scene lights + world, overlays off).
Use: exec this file, then setview("LavaSea")."""
import bpy
from mathutils import Vector, Euler
VIEWS = {"VolcanoTop": ((-1000, 0, 14), 100, (1.27, 0, 0)), "Rim": ((-1000, -6, 30), 12, (1.15, 0, 0)),
         "LavaSea": ((100, 0, 4), 13, (1.42, 0, 0)), "CaveEntrance": ((200, 6, 6), 22, (1.4, 0, 0)),
         "SinkingRocks": ((300, 0, 3), 15, (1.3, 0, 0)), "Bats": ((300, 16, 3.5), 9, (1.42, 0, 0)),
         "PearlChamber": ((400, 2, 4), 8.5, (1.35, 0, 0)), "Backyard": ((1500, 4, 2), 18, (1.35, 0, 0)),
         "Town": ((1500, -60, 5), 90, (1.2, 0, 0))}


def setview(n, shading="MATERIAL"):
    for a in bpy.context.screen.areas:
        if a.type == "VIEW_3D":
            sp = a.spaces.active; sp.shading.type = shading
            sp.shading.use_scene_lights = True; sp.shading.use_scene_world = True
            sp.overlay.show_overlays = False; sp.clip_end = 3000; sp.lens = 35
            r = sp.region_3d; r.view_perspective = "PERSP"
            loc, d, rot = VIEWS[n]
            r.view_location = Vector(loc); r.view_distance = d; r.view_rotation = Euler(rot).to_quaternion()
            a.tag_redraw()
