"""Step 1: number every Roblox HD face as an image sequence (face_0001.png ...).

One image-sequence texture can then show any face, picked by a single integer.
Writes tex/faces_index.csv so you can look up which number is which face.
"""
import csv
import os
import shutil

exec(open(os.path.join(r"D:\Nexe\Roblox Video 1\08_short\scripts", "00_config.py"), encoding="utf-8").read())

os.makedirs(FACE_SEQ_DIR, exist_ok=True)
faces = sorted((f for f in os.listdir(HD_FACES_DIR) if f.lower().endswith(".png")), key=str.lower)

with open(FACE_INDEX_CSV, "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["face", "name"])
    for i, f in enumerate(faces, start=1):
        dst = os.path.join(FACE_SEQ_DIR, f"face_{i:04d}.png")
        if not os.path.exists(dst) or os.path.getsize(dst) != os.path.getsize(os.path.join(HD_FACES_DIR, f)):
            shutil.copyfile(os.path.join(HD_FACES_DIR, f), dst)
        w.writerow([i, os.path.splitext(f)[0]])

FACE_NUMBERS = {f: i for i, f in enumerate(faces, start=1)}
result = {"faces": len(faces), "index": FACE_INDEX_CSV}
print(f"[01] {len(faces)} faces -> {FACE_SEQ_DIR}")
