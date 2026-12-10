"""Video 4 shared timing: line / word times -> frames (30 fps). exec() it from 24_animate.py, 24c_v4_story.py, 47, 55.

Time specs: 'L4' = start of line 4, 'L4+0.3' = 0.3 s after it, 'E4' = end of line 4, 'f218' = frame 218,
a number = seconds, 'w2:chalk' = onset of the word "chalk" in line 2 ('w5:best#2' = 2nd one, '+0.2' offsets).
"""
# BUILD_TAG = v4-timing-a
import json
import re

_V4 = r"D:\Nexe\Roblox Video 5"
FPS = 30
_LTJ = json.load(open(_V4 + r"\03_audio\line_times.json", encoding="utf-8"))
LT = {d["line"]: d for d in _LTJ["lines"]}
F_LAST = _LTJ["f_last"]
WORDS = json.load(open(_V4 + r"\03_audio\narration_words.json", encoding="utf-8"))["words"]
_ONES = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
         "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
_TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]


def _norm(w):
    w = re.sub(r"[^a-z0-9']", "", w.lower()).strip("'")
    if w.isdigit() and int(w) < 100:
        n = int(w)
        w = _ONES[n] if n < 20 else (_TENS[n // 10] + ("" if n % 10 == 0 else _ONES[n % 10]))
    return w


def word_frame(line, word, nth=1):
    a, b = LT[line]["start"] - 0.08, LT[line]["end"] + 0.05
    k = 0
    for w in WORDS:
        if a <= w["start"] <= b and _norm(w["word"]) == _norm(word):
            k += 1
            if k == nth:
                return max(w["start"], LT[line]["start"])
    raise KeyError(f"word {word!r} #{nth} not in line {line}")


def T(spec):
    if isinstance(spec, (int, float)):
        return float(spec)
    if spec.startswith("f"):
        return (int(spec[1:]) - 1) / FPS
    m = re.match(r"^(.*?)([+-]\d+(?:\.\d+)?)?$", spec[1:])
    body, off = m.group(1), float(m.group(2)) if m.group(2) else 0.0
    if spec.startswith("w"):
        line, _, word = body.partition(":")
        word, _, nth = word.partition("#")
        return word_frame(int(line), word, int(nth or 1)) + off
    if spec.startswith("E"):
        return LT[int(body)]["end"] + off
    return LT[int(body)]["start"] + off


def F(t):
    return int(round(t * FPS)) + 1
