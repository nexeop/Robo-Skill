"""Step 4: add a "RobloxTemplate" UV map to torso, arms and legs.

Each polygon is sorted to a side by its normal in rig space (rig faces +Y, character's
right is +X) and projected into that side's rectangle of the official 585 x 559 template.
The existing "Face"/"Faceless" UV maps are left untouched.
"""
import os

import bpy

exec(open(os.path.join(r"D:\Nexe\Roblox Video 1\08_short\scripts", "00_config.py"), encoding="utf-8").read())

UV_NAME = "RobloxTemplate"
REGIONS_FOR = {
    "Torso": TORSO_REGIONS,
    "Right Arm": RIGHT_LIMB_REGIONS, "Right Leg": RIGHT_LIMB_REGIONS,
    "Left Arm": LEFT_LIMB_REGIONS, "Left Leg": LEFT_LIMB_REGIONS,
}
INSET = 0.5  # pixels, keeps samples inside each region


def side_of(n):
    ax = max(range(3), key=lambda k: abs(n[k]))
    return {(0, 1): "R", (0, -1): "L", (1, 1): "F", (1, -1): "B", (2, 1): "U", (2, -1): "D"}[
        (ax, 1 if n[ax] >= 0 else -1)]


def fractions(side, p, lo, hi):
    """(u from region left, v from region top) in 0..1 for point p on that side."""
    x, y, z = p
    W, D, H = hi.x - lo.x, hi.y - lo.y, hi.z - lo.z
    if side == "F":
        return (hi.x - x) / W, (hi.z - z) / H
    if side == "B":
        return (x - lo.x) / W, (hi.z - z) / H
    if side == "R":
        return (y - lo.y) / D, (hi.z - z) / H
    if side == "L":
        return (hi.y - y) / D, (hi.z - z) / H
    if side == "U":
        return (hi.x - x) / W, (y - lo.y) / D
    return (hi.x - x) / W, (hi.y - y) / D  # "D"


done = []
for col in [c for c in bpy.data.collections if c.name.startswith("CHR_")]:
    rig = next(o for o in col.objects if o.type == "ARMATURE")
    for o in col.objects:
        part = o.get("part")
        if o.type != "MESH" or part not in REGIONS_FOR:
            continue
        regions = REGIONS_FOR[part]
        me = o.data
        to_rig = rig.matrix_world.inverted() @ o.matrix_world
        rot = to_rig.to_3x3().normalized()
        co = [to_rig @ v.co for v in me.vertices]
        lo = co[0].copy(); hi = co[0].copy()
        for p in co:
            for k in range(3):
                lo[k] = min(lo[k], p[k]); hi[k] = max(hi[k], p[k])

        uv = me.uv_layers.get(UV_NAME) or me.uv_layers.new(name=UV_NAME)
        for poly in me.polygons:
            side = side_of(rot @ poly.normal)
            rx, ry, rw, rh = regions[side]
            for li in poly.loop_indices:
                fu, fv = fractions(side, co[me.loops[li].vertex_index], lo, hi)
                fu = min(max(fu, 0.0), 1.0); fv = min(max(fv, 0.0), 1.0)
                px = rx + INSET + fu * (rw - 2 * INSET)
                py = ry + INSET + fv * (rh - 2 * INSET)
                uv.data[li].uv = (px / TEMPLATE_W, 1.0 - py / TEMPLATE_H)
        done.append(o.name)

result = {"uv_maps": len(done)}
print(f"[04] RobloxTemplate UV on {len(done)} meshes")
