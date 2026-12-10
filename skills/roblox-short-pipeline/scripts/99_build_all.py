"""Rebuild the whole cast from scratch: run every step in order.

In Blender: Scripting tab > Python console:
    exec(open(r"D:\\Nexe\\Roblox Video 1\\08_short\\scripts\\99_build_all.py", encoding="utf-8").read())
"""
import os

STEPS = ["01_faces_sequence.py", "02_placeholder_clothing.py", "03_build_cast.py",
         "04_clothing_uv.py", "05_materials.py", "06_accessories.py", "07_contact_sheet.py"]
for step in STEPS:
    path = os.path.join(r"D:\Nexe\Roblox Video 1\08_short\scripts", step)
    print(f"--- {step}")
    exec(open(path, encoding="utf-8").read(), {"__name__": "__main__"})
