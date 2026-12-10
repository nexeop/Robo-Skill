"""Step 2: make flat-colour shirt and pants PNGs in the official Roblox template layout.

These stand in until the real templates are downloaded to 04_blender/tex/clothing/.
Transparent pixels show the skin colour, exactly like real Roblox clothing.
"""
import os

import bpy
import numpy as np

exec(open(os.path.join(r"D:\Nexe\Roblox Video 1\08_short\scripts", "00_config.py"), encoding="utf-8").read())


def rgba(h, a=1.0):
    return [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)] + [a]


def fill(img, region, colour, top=0.0, bottom=1.0):
    """Fill a template region (x, y, w, h) between fractions top..bottom of its height."""
    x, y, w, h = region
    y0, y1 = y + int(round(h * top)), y + int(round(h * bottom))
    img[y0:y1, x:x + w] = colour


def save(img, path):
    name = os.path.basename(path)
    if name in bpy.data.images:
        bpy.data.images.remove(bpy.data.images[name])
    im = bpy.data.images.new(name, TEMPLATE_W, TEMPLATE_H, alpha=True)
    im.pixels.foreach_set(np.flipud(img).astype(np.float32).ravel())  # Blender rows go bottom-up
    im.filepath_raw = path
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)


os.makedirs(PLACEHOLDER_DIR, exist_ok=True)
made = []
for c in CAST:
    body, sleeve, sleeve_len, panel = c["ph_shirt"]
    leg, shoe = c["ph_pants"]

    shirt = np.zeros((TEMPLATE_H, TEMPLATE_W, 4))
    for k, r in TORSO_REGIONS.items():
        fill(shirt, r, rgba(body))
    if panel:
        x, y, w, h = TORSO_REGIONS["F"]
        fill(shirt, (x + w // 3, y, w // 3, h), rgba(panel))
    for regions in (RIGHT_LIMB_REGIONS, LEFT_LIMB_REGIONS):
        for k, r in regions.items():
            if k in "FBLR":
                fill(shirt, r, rgba(sleeve), 0.0, sleeve_len)
            elif k == "U":
                fill(shirt, r, rgba(sleeve))

    pants = np.zeros((TEMPLATE_H, TEMPLATE_W, 4))
    for k in "FBLR":
        fill(pants, TORSO_REGIONS[k], rgba(leg), 0.78, 1.0)
    fill(pants, TORSO_REGIONS["D"], rgba(leg))
    for regions in (RIGHT_LIMB_REGIONS, LEFT_LIMB_REGIONS):
        for k, r in regions.items():
            if k in "FBLR":
                fill(pants, r, rgba(leg))
                if shoe:
                    fill(pants, r, rgba(shoe), 0.86, 1.0)
            elif k == "U":
                fill(pants, r, rgba(leg))
            elif k == "D":
                fill(pants, r, rgba(shoe or leg))

    for kind, img in (("shirt", shirt), ("pants", pants)):
        p = os.path.join(PLACEHOLDER_DIR, f"{c['key']}_{kind}.png")
        save(img, p)
        made.append(os.path.basename(p))

result = {"placeholders": made}
print(f"[02] {len(made)} placeholder templates -> {PLACEHOLDER_DIR}")
