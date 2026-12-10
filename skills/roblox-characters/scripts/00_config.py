"""Shared settings for the cast build. Every other script in this folder exec()s this file.

Run any step from Blender's Python console or Text Editor:
    exec(open(r"D:\\Nexe\\Roblox Video 1\\08_short\\scripts\\03_build_cast.py", encoding="utf-8").read())
Or rebuild everything with 99_build_all.py.
"""
import os

ROOT = r"D:\Nexe"
SHORT = os.path.join(ROOT, "08_short")
SCRIPTS = os.path.join(SHORT, "scripts")
TEX = os.path.join(SHORT, "tex")
RENDERS = os.path.join(SHORT, "renders")
CAST_BLEND = os.path.join(SHORT, "cast.blend")

RIG_BLEND = os.path.join(ROOT, r"Roblox Starter Rigs v1.2\Roblox Starter Rigs\Rigs\Starter_Blocky_Rig.blend")
RIG_COLLECTION = "Starter Blocky Rig"
RIG_UNIT_SCALE = 0.27          # rig is ~6.2 units tall -> ~1.67 m at scale 1.0

HD_FACES_DIR = os.path.join(ROOT, r"Roblox HD Faces\Roblox HD Faces")
FACE_SEQ_DIR = os.path.join(TEX, "faces_seq")          # face_0001.png ... (made by 01)
FACE_INDEX_CSV = os.path.join(TEX, "faces_index.csv")  # number -> original face name

# Real Roblox templates (from 04_blender/scripts/download_clothing.py) win over placeholders.
REAL_CLOTHING_DIR = os.path.join(ROOT, r"04_blender\tex\clothing")
PLACEHOLDER_DIR = os.path.join(TEX, "clothing_placeholder")
ACCESSORY_DIR = os.path.join(ROOT, r"04_blender\tex\accessories")  # <assetId>.obj / .fbx

# Official Roblox clothing template: 585 x 559 px, regions as (x, y, w, h), origin top-left.
TEMPLATE_W, TEMPLATE_H = 585, 559
TORSO_REGIONS = {
    "F": (231, 74, 128, 128), "B": (427, 74, 128, 128),
    "R": (165, 74, 64, 128),  "L": (361, 74, 64, 128),
    "U": (231, 8, 128, 64),   "D": (231, 204, 128, 64),
}
RIGHT_LIMB_REGIONS = {  # Right Arm (shirt) / Right Leg (pants)
    "L": (19, 355, 64, 128), "B": (85, 355, 64, 128), "R": (151, 355, 64, 128),
    "F": (217, 355, 64, 128), "U": (217, 289, 64, 64), "D": (217, 485, 64, 64),
}
LEFT_LIMB_REGIONS = {   # Left Arm (shirt) / Left Leg (pants)
    "F": (308, 355, 64, 128), "L": (374, 355, 64, 128), "B": (440, 355, 64, 128),
    "R": (506, 355, 64, 128), "U": (308, 289, 64, 64), "D": (308, 485, 64, 64),
}

# Which template each body part reads: (shirt weight, pants weight, face weight)
PART_WEIGHTS = {
    "Torso": (1, 1, 0), "Right Arm": (1, 0, 0), "Left Arm": (1, 0, 0),
    "Right Leg": (0, 1, 0), "Left Leg": (0, 1, 0), "Head": (0, 0, 1),
}

# Placeholder looks, used only until the real template PNG exists.
# shirt: body colour, sleeve colour, sleeve length (0-1 of arm), front panel colour or None
# pants: leg colour, shoe colour or None
CAST = [
    dict(name="Narrator", key="narrator", scale=0.90, skin="F2C9A0",
         shirt_id=None, pants_id=None, accessories=[], face="Friendly Smile.png",
         ph_shirt=("8A8F98", "8A8F98", 0.35, None), ph_pants=("2B3550", "FFFFFF")),
    dict(name="LittleBrother", key="little_brother", scale=0.80, skin="F2C9A0",
         shirt_id=855760101, pants_id=398633812, accessories=[], face="Know It All Grin.png",
         ph_shirt=("2F6FD8", "2F6FD8", 0.35, None), ph_pants=("1E1E22", "FFFFFF")),
    dict(name="Mom", key="mom", scale=1.05, skin="EAB892",
         shirt_id=7724798674, pants_id=398634487, accessories=[], face="Joyful Smile.png",
         ph_shirt=("B79AD9", "B79AD9", 1.0, "F4F1EA"), ph_pants=("3E64A8", "FFFFFF")),
    dict(name="Max", key="max", scale=0.95, skin="CC8E69",
         shirt_id=6726897383, pants_id=6705273678, accessories=[], face="Awkward Grin.png",
         ph_shirt=("18181B", "C8202A", 1.0, "C8202A"), ph_pants=("18181B", "C8202A")),
    dict(name="Teacher", key="teacher", scale=1.10, skin="FFCC99",
         shirt_id=6554200369, pants_id=398634487, accessories=[], face="Default Roblox Face.png",
         ph_shirt=("7E8187", "7E8187", 1.0, "1C1C1F"), ph_pants=("3E64A8", "FFFFFF")),
    dict(name="Coach", key="coach", scale=1.15, skin="7C5C46",
         shirt_id=382538059, pants_id=398633812, accessories=[], face="Check It.png",
         ph_shirt=("2E9E4A", "2E9E4A", 0.35, None), ph_pants=("1E1E22", "FFFFFF")),
    dict(name="MallMan", key="mall_man", scale=1.10, skin="EAB892",
         shirt_id=398633584, pants_id=398634487, accessories=[], face="Friendly Grin.png",
         ph_shirt=("4F7299", "4F7299", 1.0, "F2F2F2"), ph_pants=("3E64A8", "FFFFFF")),
    dict(name="Grandma", key="grandma", scale=0.95, skin="F5D3BE",
         shirt_id=7724798674, pants_id=4803442134, accessories=[], face="Rosey Smile.png",
         ph_shirt=("B79AD9", "B79AD9", 1.0, "F4F1EA"), ph_pants=("6E6A66", "3A2A20")),
]

SPACING = 1.6   # metres between characters in the line-up


def hex_rgb(h):
    """sRGB hex -> linear RGB tuple for shader inputs."""
    def lin(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return tuple(lin(int(h[i:i + 2], 16)) for i in (0, 2, 4))


def clothing_path(key, kind):
    """Real template if downloaded, else the placeholder."""
    real = os.path.join(REAL_CLOTHING_DIR, f"{key}_{kind}.png")
    return real if os.path.exists(real) else os.path.join(PLACEHOLDER_DIR, f"{key}_{kind}.png")
