"""Step 7b: tile the head close-ups (made by 03_cast_looks.py with STAGE="closeup") into one labelled sheet.

Run with the PC's normal Python (Pillow):
    python "D:\\Nexe\\Roblox Video 5\\08_short\\scripts\\07b_heads_sheet.py"
Output: 08_short/renders/contact_sheet_heads.png
"""
# BUILD_TAG = v4cast-07b-a
import os

from PIL import Image, ImageDraw, ImageFont

RENDERS = r"D:\Nexe\Roblox Video 5\08_short\renders"
NAMES = ["Narrator", "Mom", "Max", "Teacher", "Coach", "MallMan"]
LABELS = {"LittleBrother": "Brother", "MallMan": "Mall man"}

font = None
for f in ("arial.ttf", "segoeui.ttf", "DejaVuSans.ttf"):
    try:
        font = ImageFont.truetype(f, 22)
        break
    except OSError:
        pass
sheet = Image.new("RGB", (1600, 880), (235, 236, 240))
d = ImageDraw.Draw(sheet)
for i, n in enumerate(NAMES):
    x, y = (i % 4) * 400, (i // 4) * 440
    sheet.paste(Image.open(os.path.join(RENDERS, "closeups", f"{n}.png")).convert("RGB").resize((400, 400)), (x, y))
    d.text((x + 200, y + 418), LABELS.get(n, n), fill=(20, 20, 25), font=font, anchor="mm")
out = os.path.join(RENDERS, "contact_sheet_heads.png")
sheet.save(out)
print(out)
