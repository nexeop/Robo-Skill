"""Labelled contact sheet from PNGs (grid). python sheet.py out.png [--cols N] [--h H] a.png b.png ... (labels = file stems)."""
import os, sys
from PIL import Image, ImageDraw, ImageFont
args = sys.argv[1:]
out = args.pop(0)
cols, H = 9, 520
while args and args[0].startswith("--"):
    k = args.pop(0); v = int(args.pop(0))
    if k == "--cols": cols = v
    if k == "--h": H = v
ims = [Image.open(f).convert("RGB") for f in args]
ims = [im.resize((int(im.width * H / im.height), H)) for im in ims]
cw = max(i.width for i in ims)
rows = (len(ims) + cols - 1) // cols
sheet = Image.new("RGB", (cw * min(cols, len(ims)), rows * (H + 30)), (24, 24, 24))
d = ImageDraw.Draw(sheet)
try:
    f = ImageFont.truetype("arialbd.ttf", 18)
except Exception:
    f = ImageFont.load_default()
for i, (im, fn) in enumerate(zip(ims, args)):
    x, y = (i % cols) * cw, (i // cols) * (H + 30)
    sheet.paste(im, (x, y + 30)); d.text((x + 6, y + 6), os.path.splitext(os.path.basename(fn))[0], fill=(255, 210, 60), font=f)
sheet.save(out)
print(out)
