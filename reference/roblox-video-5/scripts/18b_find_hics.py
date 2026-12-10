"""VO step 1b (Video 4): exact times of the "Hic." lines.

align_words.py can't time them: Whisper drops the hiccup sound or folds it into the next word, so their line
times come out estimated. This re-transcribes a short clip around each estimated Hic (and every spoken
"hiccup/hiccuped" line, for reference) with a prompt that tells Whisper to expect "Hic", and records the word it
finds there. Writes 03_audio/hic_times.json. Run with system Python:
    python "D:\\Nexe\\Roblox Video 5\\08_short\\scripts\\18b_find_hics.py"
"""
# BUILD_TAG = v4-18b-b
import json
import os
import re
import sys

import av
import numpy as np
from faster_whisper import WhisperModel

VIDEO = r"D:\Nexe\Roblox Video 5"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

words = json.load(open(os.path.join(VIDEO, "03_audio", "narration_words.json"), encoding="utf-8"))
audio = os.path.join(VIDEO, words["audio"])
lines = [l.strip() for l in open(os.path.join(VIDEO, "02_script", "script.txt"), encoding="utf-8-sig") if l.strip()]

# the estimated line times come from the same matcher 23_line_times.py uses
import importlib.util, types
sys.modules.setdefault("faster_whisper_stub", types.SimpleNamespace())
spec = importlib.util.spec_from_file_location("aw", os.path.join(VIDEO, r"04_blender\scripts\align_words.py"))
aw = importlib.util.module_from_spec(spec); spec.loader.exec_module(aw)
res, _, _ = aw.align(words["words"], lines, words["duration"])

# decode once, 16 kHz mono float32
c = av.open(audio)
rs = av.AudioResampler(format="flt", layout="mono", rate=16000)
chunks = []
for fr in c.decode(c.streams.audio[0]):
    for r in rs.resample(fr):
        chunks.append(r.to_ndarray().ravel())
x = np.concatenate(chunks).astype(np.float32)
SR = 16000

model = WhisperModel("medium", device="cpu", compute_type="int8")
HIC = re.compile(r"^\W*(h?[iae]c+k?|hick|hic|ick|hik|hiccup)\W*$", re.I)
# "Buh -hic!": a breath word glued to the hic -> the hic starts at the breath word

out = []
for i, (text, s, e, clean) in enumerate(res, start=1):
    if text.lower().strip(". ") != "hic":
        continue
    prev_text = res[i - 2][0]
    next_text = res[i][0] if i < len(res) else ""
    a = max(0.0, s - 1.6)
    b = min(len(x) / SR, e + 1.6)
    clip = x[int(a * SR):int(b * SR)]
    prompt = f"{prev_text} Hic. {next_text}"
    segs, _ = model.transcribe(clip, language="en", word_timestamps=True, beam_size=5,
                               initial_prompt=prompt, vad_filter=False, condition_on_previous_text=False)
    got = []
    for sg in segs:
        for w in sg.words or []:
            got.append({"word": w.word.strip(), "start": round(a + w.start, 3), "end": round(a + w.end, 3)})
    hits = []
    for k, g in enumerate(got):
        if HIC.match(g["word"]):
            prev = got[k - 1] if k else None
            if prev and g["word"].lstrip().startswith("-") and g["start"] - prev["end"] < 0.05:
                g = dict(g, start=prev["start"], word=prev["word"] + " " + g["word"])
            hits.append(g)
    hit = min(hits, key=lambda g: abs(g["start"] - s)) if hits else None
    out.append({"line": i, "estimated_start": s, "estimated_end": e,
                "start": hit["start"] if hit else None, "end": hit["end"] if hit else None,
                "heard_as": hit["word"] if hit else None, "clip_words": got})
    print(f"line {i:>2}: est {s:7.2f}  ->  {hit['start'] if hit else '-':>7}  ({hit['word'] if hit else 'not found'})"
          f"   | {' '.join(g['word'] for g in got)}", flush=True)

json.dump({"audio": words["audio"], "hics": out}, open(os.path.join(VIDEO, "03_audio", "hic_times.json"), "w",
                                                       encoding="utf-8"), indent=1)
print("saved hic_times.json")
