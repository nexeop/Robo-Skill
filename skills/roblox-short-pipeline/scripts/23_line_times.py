"""Animation step 2: start/end time of every script line, from 03_audio/narration_words.json.

Reuses the matcher in 04_blender/scripts/align_words.py (no transcription happens here).
Writes 03_audio/line_times.json: [{"line": 1, "text": ..., "start": s, "end": s, "f_start": f, "f_end": f}]
with frame = round(t * 30) + 1 (the Short runs at 30 fps). Runs in Blender or system Python.
"""
# BUILD_TAG = v5-23-a
import importlib.util
import json
import sys
import types

ROOT = r"D:\Nexe\Roblox Video 5"
FPS = 30
sys.modules.setdefault("faster_whisper", types.SimpleNamespace(WhisperModel=None))
spec = importlib.util.spec_from_file_location("align_words_v2", ROOT + r"\04_blender\scripts\align_words.py")
aw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(aw)

data = json.load(open(ROOT + r"\03_audio\narration_words.json", encoding="utf-8"))
lines = [l.strip() for l in open(ROOT + r"\02_script\script.txt", encoding="utf-8-sig") if l.strip()]
res, matched, total = aw.align(data["words"], lines, data["duration"])

# Video 4: Whisper drops the hiccup sound, so the "Hic." lines come from 18b_find_hics.py (03_audio/hic_times.json);
# HIC_MANUAL holds hics checked by hand (line 49 was heard as "Buh -hic!").
import os
HIC_MANUAL = {}  # Video 5: no non-word sounds in the script
hic_path = ROOT + r"\03_audio\hic_times.json"
hic = {h["line"]: (h["start"], h["end"]) for h in json.load(open(hic_path, encoding="utf-8"))["hics"]
       if h["start"] is not None} if os.path.exists(hic_path) else {}
hic.update(HIC_MANUAL)
res = [(t, *hic[i], True) if i in hic else (t, s, e, c) for i, (t, s, e, c) in enumerate(res, start=1)]
# Whisper folded each hic into the next spoken word, so the line after a hic can start before the hic ends,
# and the line before can end after it starts: clamp both sides to the hic.
for i in sorted(hic):
    hs, he = hic[i]
    if i >= 2:
        t, s_, e_, c = res[i - 2]
        res[i - 2] = (t, s_, min(e_, hs), c)
    if i < len(res):
        t, s_, e_, c = res[i]
        res[i] = (t, max(s_, round(he + 0.02, 3)), max(e_, round(he + 0.1, 3)), c)


def frame(t):
    return int(round(t * FPS)) + 1


out = [{"line": i, "text": t, "start": round(s, 3), "end": round(e, 3), "f_start": frame(s), "f_end": frame(e),
        "estimated": not clean}
       for i, (t, s, e, clean) in enumerate(res, start=1)]
json.dump({"fps": FPS, "duration": data["duration"], "f_last": frame(data["duration"]), "lines": out},
          open(ROOT + r"\03_audio\line_times.json", "w", encoding="utf-8"), indent=1)
result = {"hics": {i: hic[i] for i in sorted(hic)}, "still_estimated": [o["line"] for o in out if o["estimated"]], "lines": len(out), "matched": f"{matched}/{total}", "f_last": frame(data["duration"])}
print(result)
