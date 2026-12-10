"""Video 3: transcribe an audio file with faster-whisper (word timestamps) -> json. Run with system python.
usage: python 18_transcribe_check.py <audio> <out.json>"""
# BUILD_TAG = v4-18-a
import json, sys
from faster_whisper import WhisperModel
src, out = sys.argv[1], sys.argv[2]
m = WhisperModel("small", device="cpu", compute_type="int8")
segs, info = m.transcribe(src, word_timestamps=True, language="en")
words, text = [], []
for s in segs:
    text.append(s.text.strip())
    for w in s.words:
        words.append({"word": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)})
json.dump({"duration": info.duration, "text": " ".join(text), "words": words}, open(out, "w", encoding="utf-8"), indent=1)
print("done", len(words))
