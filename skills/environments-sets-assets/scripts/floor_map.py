"""Floor-map helpers (from 13_floor_maps.py) for placing and moving characters.

    exec(open(r"D:\\Nexe\\Roblox Video 1\\08_short\\scripts\\floor_map.py", encoding="utf-8").read())
    is_free("Kitchen", 1.0, -2.0)          -> True / False  (world metres)
    nearest_free("Kitchen", 1.0, -2.0)     -> (x, y) closest spot where a character fits
    path_is_clear("Mall", (395, 0), (405, 2))  -> True if a straight walk never touches furniture
"""
import json
import os

import bpy
import numpy as np

_MAPS = {}
_DIR = r"D:\Nexe\Roblox Video 1\08_short\floor_maps"


def _load(name):
    if name not in _MAPS:
        meta = json.load(open(os.path.join(_DIR, f"{name}.json"), encoding="utf-8"))
        img = bpy.data.images.load(meta["png"], check_existing=False)
        w, h = img.size
        px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
        bpy.data.images.remove(img)
        free = (px[:, :, 1] > 0.95) & (px[:, :, 2] > 0.95)  # white cells only
        _MAPS[name] = (meta, free)
    return _MAPS[name]


def is_free(name, x, y):
    meta, free = _load(name)
    i = int((x - meta["origin"][0]) / meta["cell"]); j = int((y - meta["origin"][1]) / meta["cell"])
    return 0 <= j < free.shape[0] and 0 <= i < free.shape[1] and bool(free[j, i])


def nearest_free(name, x, y):
    meta, free = _load(name)
    js, is_ = np.nonzero(free)
    cx = meta["origin"][0] + (is_ + 0.5) * meta["cell"]
    cy = meta["origin"][1] + (js + 0.5) * meta["cell"]
    k = int(np.argmin((cx - x) ** 2 + (cy - y) ** 2))
    return float(cx[k]), float(cy[k])


def path_is_clear(name, a, b, step=0.05):
    n = max(2, int(np.hypot(b[0] - a[0], b[1] - a[1]) / step))
    return all(is_free(name, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in np.linspace(0, 1, n))
