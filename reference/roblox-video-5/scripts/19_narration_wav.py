"""Animation step 0: WAV copy of the narration for Blender's sound strip (Blender's mixer played the MP3 back silent
in Video 1). Decodes the MP3 that align_words.py transcribed (narration_words.json "audio") with PyAV, 48 kHz 16-bit.
Run with system Python:  python "D:\\Nexe\\Roblox Video 5\\08_short\\scripts\\19_narration_wav.py"
"""
import json
import os
import wave

import av
import numpy as np

VIDEO = r"D:\Nexe\Roblox Video 5"
words = json.load(open(os.path.join(VIDEO, "03_audio", "narration_words.json"), encoding="utf-8"))
src = os.path.join(VIDEO, words["audio"])
dst = os.path.join(VIDEO, "03_audio", "narration.wav")
c = av.open(src)
st = c.streams.audio[0]
rs = av.AudioResampler(format="s16", layout="stereo", rate=48000)
chunks = []
for fr in c.decode(st):
    for r in rs.resample(fr):
        chunks.append(r.to_ndarray())
for r in rs.resample(None):
    chunks.append(r.to_ndarray())
pcm = np.concatenate(chunks, axis=1).astype(np.int16).ravel()
with wave.open(dst, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(48000)
    w.writeframes(pcm.tobytes())
print(json.dumps({"src": src, "wav": dst, "seconds": round(len(pcm) / 2 / 48000, 3), "mp3_words_duration": words["duration"]}))
