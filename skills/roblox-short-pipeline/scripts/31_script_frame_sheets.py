"""Check 2: every 6th frame of the preview next to the script line the voice is saying at that moment.

Usage: python 31_script_frame_sheets.py preview.mp4 line_times.json out_dir
Writes script_frames_N.jpg sheets and script_frames.json (frame, line, text, brightness, dark flag).
Brightness = mean luma (0-255) of the frame; < 85 is flagged as dark.
"""
import json
import os
import subprocess
import sys
import tempfile
import textwrap

from PIL import Image, ImageDraw, ImageStat

video, lt_path, out = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(out, exist_ok=True)
LT = json.load(open(lt_path, encoding="utf-8"))["lines"]
tmp = tempfile.mkdtemp()
# frame index n (0-based) = Blender frame n+1; keep n = 0, 6, 12, ...
subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", r"select=not(mod(n\,6))", "-vsync", "0",
                os.path.join(tmp, "f_%04d.png")], check=True)
files = sorted(os.listdir(tmp))
DARK = 85


def line_at(frame):
    cur = None
    for l in LT:
        if l["f_start"] <= frame <= l["f_end"]:
            return l
        if l["f_start"] <= frame:
            cur = l
    return cur and {"line": cur["line"], "text": "(pause after) " + cur["text"]}


rows = []
for i, fn in enumerate(files):
    frame = i * 6 + 1
    im = Image.open(os.path.join(tmp, fn)).convert("RGB")
    luma = ImageStat.Stat(im.convert("L")).mean[0]
    l = line_at(frame)
    rows.append({"frame": frame, "file": fn, "line": l["line"] if l else None, "text": l["text"] if l else "",
                 "brightness": round(luma, 1), "dark": luma < DARK})

TW, TH, CAP = 135, 240, 92
COLS, ROWS = 6, 5
per = COLS * ROWS
for k in range(0, len(rows), per):
    chunk = rows[k:k + per]
    sheet = Image.new("RGB", (COLS * (TW + 6) + 6, ROWS * (TH + CAP + 6) + 6), (22, 22, 26))
    d = ImageDraw.Draw(sheet)
    for j, r in enumerate(chunk):
        x, y = 6 + (j % COLS) * (TW + 6), 6 + (j // COLS) * (TH + CAP + 6)
        sheet.paste(Image.open(os.path.join(tmp, r["file"])).convert("RGB").resize((TW, TH)), (x, y))
        col = (255, 90, 90) if r["dark"] else (255, 230, 0)
        d.text((x + 2, y + TH + 2), f"f{r['frame']}  L{r['line']}  lum {r['brightness']:.0f}", fill=col)
        for n, ln in enumerate(textwrap.wrap(r["text"], 24)[:6]):
            d.text((x + 2, y + TH + 15 + n * 12), ln, fill=(225, 225, 225))
    sheet.save(os.path.join(out, f"script_frames_{k // per + 1}.jpg"), quality=86)

for r in rows:
    r.pop("file")
json.dump({"every_nth": 6, "dark_threshold": DARK, "frames": rows,
           "dark_frames": [r["frame"] for r in rows if r["dark"]],
           "brightness_min": min(r["brightness"] for r in rows),
           "brightness_mean": round(sum(r["brightness"] for r in rows) / len(rows), 1)},
          open(os.path.join(out, "script_frames.json"), "w"), indent=1)
print(len(rows), "frames;", "dark:", [r["frame"] for r in rows if r["dark"]],
      "min", min(r["brightness"] for r in rows))
