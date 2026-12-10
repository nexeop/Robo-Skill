"""Video 4 QA set fixes (idempotent: originals stored on each object as ["qa_orig_*"]).
1. Classroom chairs are kid-size: every Classroom_school_chair root scaled to Z 0.81 about the floor - the seated kids'
   legs were 9-10 cm inside the seat cushion and their shoes hit the cross-bar (QA sweep 70).
2. Dinner: Mom's and Buzz's chairs were 0.62 m apart and Mom's spoon arm went through Buzz's shoulder for the whole
   dinner - Mom's chair -> x -2.83, Buzz's -> x -1.99 (bowls / spoon follow); the candle moves to the table's left end.
"""
# BUILD_TAG = v4-72-d
import bpy
from mathutils import Vector

out = {}


def keep(o, key, val):
    if f"qa_orig_{key}" not in o:
        o[f"qa_orig_{key}"] = val
    return o[f"qa_orig_{key}"]


# 1 classroom chairs
K = 0.81
n = 0
for o in bpy.data.objects:
    if o.name.startswith("Classroom_school_chair") and o.parent is None:
        s0 = list(keep(o, "scale", list(o.scale)))
        o.scale = (s0[0], s0[1], s0[2] * K)
        n += 1
out["chairs_scaled"] = n
out["chair_root_z"] = sorted({round(o.matrix_world.translation.z, 3) for o in bpy.data.objects if o.name.startswith("Classroom_school_chair") and o.parent is None})


# 2 dinner seats
def move_x(name, new_x=None, dx=None, new_y=None):
    o = bpy.data.objects[name]
    mw0 = keep(o, "mw_t", list(o.matrix_world.translation))
    t = Vector(mw0)
    if new_x is not None:
        t.x = new_x
    if dx is not None:
        t.x += dx
    if new_y is not None:
        t.y = new_y
    mw = o.matrix_world.copy(); mw.translation = t
    o.matrix_world = mw
    return [round(v, 3) for v in t]


for nm in ("Object_6.003", "Object_8.002"):
    out[nm] = move_x(nm, dx=-0.239)
for nm in ("Object_10.002", "Object_12.002"):
    out[nm] = move_x(nm, dx=+0.269)
out["bowl_mom"] = move_x("V4_SoupBowl_Mom", new_x=-2.95)
out["bowl_n"] = move_x("V4_SoupBowl_Narrator", new_x=-1.82)
out["candle"] = move_x("V4_Candle", new_x=-2.6, new_y=-1.5)      # off the camera line onto Mom (SH32)
out["table_plate"] = move_x("V4_DinnerTable", new_x=-2.3, new_y=-1.8)    # plate between Buzz's left hand and Grandma's right
out["last_cookie"] = move_x("V4_LastCookie", new_x=-2.3, new_y=-1.8)
result = out
