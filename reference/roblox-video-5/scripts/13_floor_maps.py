"""Sets step 3: floor map of every set, so characters never stand inside furniture.

For each SET_<Name>:
- Everything solid that a character could walk into (any mesh with geometry between 0.2 m and
  1.8 m high: furniture, walls, pillars, fences, buildings, trees, the bus...) is projected onto
  the floor as convex outlines.
- The map is rasterised at 10 cm and grown by a 0.35 m character radius.
- Saves 08_short/floor_maps/<Name>.png (white = free, red = blocked, pink = too close)
  and <Name>.json (origin, cell size, grid size, outlines).
- Adds NAV_<Name>, a flat preview of the map on the floor: never rendered, and hidden in the viewport too
  (it lay over the real floor in playblasts); unhide it (H / eye icon) only to inspect the map.

Use it from any script:
    exec(open(r"D:\\Nexe\\Roblox Video 5\\08_short\\scripts\\floor_map.py", encoding="utf-8").read())
    is_free("Kitchen", x, y)  /  nearest_free("Kitchen", x, y)
"""
import json
import os

import bpy
import numpy as np
from mathutils import Vector

OUT = r"D:\Nexe\Roblox Video 5\08_short\floor_maps"
os.makedirs(OUT, exist_ok=True)
CELL = 0.10
RADIUS = 0.35
LOW, HIGH = 0.2, 1.8
SKIP_WORDS = ("Floor", "Ceiling", "Grass", "Road", "Lane", "Rug", "Ground_0", "Window", "Skylight",
              "Sign", "Header", "NAV_",
              # Video 5: round chamber walls (their convex hull = the whole floor), fog volumes, lava, glow, fish/bats
              "_Walls", "Fog", "Lava", "Embers", "Darkness", "Halo", "Ground", "Volcano", "Fish", "Bat", "Crack", "Pour",
              "Stalactite", "Town_", "Pearl")


def hull(points):
    pts = sorted(set(points))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def _thicken(pts, pad=0.05):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return [(min(xs) - pad, min(ys) - pad), (max(xs) + pad, min(ys) - pad),
            (max(xs) + pad, max(ys) + pad), (min(xs) - pad, max(ys) + pad)]


def _area(poly):
    return 0.5 * abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
                         for i in range(len(poly))))


def outlines(col):
    """Floor outlines of everything solid. Compact objects use their convex outline; big hollow
    ones (fences, U-shaped counters) are traced triangle by triangle so their inside stays free."""
    dg = bpy.context.evaluated_depsgraph_get()
    res = []
    for o in col.all_objects:
        if o.type != "MESH" or o.hide_render or any(w in o.name for w in SKIP_WORDS):
            continue
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        n = len(me.vertices)
        if n == 0:
            ev.to_mesh_clear(); continue
        co = np.empty(n * 3, dtype=np.float32); me.vertices.foreach_get("co", co)
        me.calc_loop_triangles()
        tri = np.empty(len(me.loop_triangles) * 3, dtype=np.int32)
        me.loop_triangles.foreach_get("vertices", tri)
        ev.to_mesh_clear()
        M = np.array(o.matrix_world, dtype=np.float32)
        w = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        tri = tri.reshape(-1, 3)
        tz = w[tri][:, :, 2]
        hit = (tz.max(1) > LOW) & (tz.min(1) < HIGH)
        if not hit.any():
            continue
        used = np.unique(tri[hit])
        pts = [(round(float(x), 2), round(float(y), 2)) for x, y in w[used][:, :2]]
        h = hull(pts)
        if len(h) < 3:
            h = _thicken(pts)
        if _area(h) <= 25.0:
            res.append({"name": o.name, "outline": h})
            continue
        for t in tri[hit]:
            tp = [(round(float(w[v][0]), 2), round(float(w[v][1]), 2)) for v in t]
            th = hull(tp)
            res.append({"name": o.name, "outline": th if len(th) == 3 and _area(th) > 1e-4 else _thicken(tp)})
    return res


def raster(bounds, polys):
    x0, y0, x1, y1 = bounds
    nx, ny = int(np.ceil((x1 - x0) / CELL)), int(np.ceil((y1 - y0) / CELL))
    grid = np.zeros((ny, nx), dtype=bool)
    xs = x0 + (np.arange(nx) + 0.5) * CELL
    ys = y0 + (np.arange(ny) + 0.5) * CELL
    for p in polys:
        P = np.array(p["outline"], dtype=np.float64)
        bx0, by0 = P.min(0); bx1, by1 = P.max(0)
        i0, i1 = max(0, int((bx0 - x0) / CELL)), min(nx, int((bx1 - x0) / CELL) + 1)
        j0, j1 = max(0, int((by0 - y0) / CELL)), min(ny, int((by1 - y0) / CELL) + 1)
        if i0 >= i1 or j0 >= j1:
            continue
        gx, gy = np.meshgrid(xs[i0:i1], ys[j0:j1])
        inside = np.ones(gx.shape, dtype=bool)
        for k in range(len(P)):
            a, b = P[k], P[(k + 1) % len(P)]
            inside &= ((b[0] - a[0]) * (gy - a[1]) - (b[1] - a[1]) * (gx - a[0])) >= -1e-9
        grid[j0:j1, i0:i1] |= inside
    # walls of the set boundary
    grid[0, :] = grid[-1, :] = True
    grid[:, 0] = grid[:, -1] = True
    r = int(round(RADIUS / CELL))
    grown = grid.copy()
    for dj in range(-r, r + 1):
        for di in range(-r, r + 1):
            if di * di + dj * dj <= r * r:
                grown |= np.roll(np.roll(grid, dj, 0), di, 1)
    return grid, grown


def save_png(name, grid, grown):
    ny, nx = grid.shape
    rgba = np.ones((ny, nx, 4), dtype=np.float32)
    rgba[grown] = (1.0, 0.75, 0.75, 1.0)
    rgba[grid] = (0.85, 0.1, 0.1, 1.0)
    for im in [i for i in bpy.data.images if i.name.startswith(f"FLOORMAP_{name}")]:
        bpy.data.images.remove(im)
    img = bpy.data.images.new(f"FLOORMAP_{name}", nx, ny, alpha=True)
    img.pixels.foreach_set(rgba.ravel())  # row 0 = lowest y, which is Blender's bottom row too
    path = os.path.join(OUT, f"{name}.png")
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    return img, path


def nav_plane(name, col, bounds, img):
    old = bpy.data.objects.get(f"NAV_{name}")
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    x0, y0, x1, y1 = bounds
    me = bpy.data.meshes.new(f"NAV_{name}")
    me.from_pydata([(x0, y0, 0.03), (x1, y0, 0.03), (x1, y1, 0.03), (x0, y1, 0.03)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for li, u in zip(range(4), [(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[li].uv = u
    m = bpy.data.materials.get(f"M_NAV_{name}") or bpy.data.materials.new(f"M_NAV_{name}")
    m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = img; t.interpolation = "Closest"
    e = nt.nodes.new("ShaderNodeEmission"); o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(t.outputs["Color"], e.inputs["Color"]); nt.links.new(e.outputs["Emission"], o.inputs["Surface"])
    me.materials.append(m)
    ob = bpy.data.objects.new(f"NAV_{name}", me)
    ob.hide_render = True
    ob.visible_camera = ob.visible_shadow = False
    ob.display_type = "TEXTURED"
    col.objects.link(ob)
    ob.hide_set(True)  # turn on in the outliner to check a blocking


report = {}
# Video 5: walkable area of each set (x0, y0, x1, y1)
BOUNDS_V5 = {"VolcanoTop": (-1012, -14, -988, 10), "LavaSea": (84, -16, 116, 16), "CaveEntrance": (176, -24, 224, 12),
             "SinkingRocks": (294, -18, 306, 26), "PearlChamber": (390, -10, 410, 10), "Backyard": (1488, -14, 1512, 9)}
for name in BOUNDS_V5:
    col = bpy.data.collections[f"SET_{name}"]
    col["bounds"] = BOUNDS_V5[name]
    bounds = list(col["bounds"])
    polys = outlines(col)
    grid, grown = raster(bounds, polys)
    img, path = save_png(name, grid, grown)
    meta = {"set": name, "origin": bounds[:2], "cell": CELL, "radius": RADIUS,
            "size": [grid.shape[1], grid.shape[0]], "bounds": bounds, "png": path,
            "free_ratio": round(float((~grown).mean()), 3), "outlines": polys}
    json.dump(meta, open(os.path.join(OUT, f"{name}.json"), "w"), indent=1)
    nav_plane(name, col, bounds, img)
    report[name] = {"obstacles": len(polys), "free_ratio": meta["free_ratio"]}

bpy.ops.wm.save_mainfile()
result = report
print(f"[13] floor maps: {report}")
