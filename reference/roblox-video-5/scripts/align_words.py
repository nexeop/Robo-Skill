#!/usr/bin/env python3
"""Transcribe the narration with word-level timestamps, then time each script sentence.

Uses faster-whisper, which runs locally on this computer (free, no API key).
Paths are relative to the video folder (two levels above this file), e.g.
D:\\Nexe\\Roblox Video 5.

    python "D:\\Nexe\\Roblox Video 5\\04_blender\\scripts\\align_words.py"
    python align_words.py --audio 03_audio/narration.mp3 --model medium

Writes 03_audio/narration_words.json:
    {"audio", "language", "duration", "model", "words": [{"word", "start", "end"}, ...]}
then prints every line of 02_script/script.txt with its start and end time in seconds.

Requires: pip install faster-whisper   (ffmpeg is not needed; MP3 is decoded by PyAV)
"""

import argparse
import difflib
import json
import re
import sys
from pathlib import Path

ONES = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
        "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen",
        "seventeen", "eighteen", "nineteen"]
TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]


def number_to_words(n):
    if n < 20:
        return ONES[n]
    tens, ones = divmod(n, 10)
    return TENS[tens] if ones == 0 else f"{TENS[tens]} {ONES[ones]}"


def tokens(text):
    """Lowercase word tokens with punctuation removed and small numbers spelled out,
    so '10' in the script matches 'ten' in the transcript and the reverse."""
    text = text.lower().replace("\u2019", "'")
    text = re.sub(r"[^a-z0-9']+", " ", text)
    out = []
    for raw in text.split():
        raw = raw.strip("'")
        if not raw:
            continue
        if raw.isdigit() and int(raw) < 100:
            out.extend(number_to_words(int(raw)).split())
        else:
            out.append(raw)
    return out


def find_audio(root, wanted):
    """Return the audio file, ignoring letter case and doubled extensions
    (Narration.MP3, narration.mp3.MP3 and narration.mp3 all match)."""
    path = root / wanted
    if path.exists():
        return path
    folder = path.parent
    stem = path.name.lower().split(".")[0]
    if folder.is_dir():
        for f in sorted(folder.iterdir()):
            name = f.name.lower()
            if f.is_file() and name.startswith(stem) and name.endswith((".mp3", ".wav", ".m4a")):
                return f
    return None


def transcribe(audio_path, model_name, device, compute_type):
    from faster_whisper import WhisperModel  # imported here so align() can be reused without it

    print(f"Loading model '{model_name}' ({device}, {compute_type})...", flush=True)
    model = WhisperModel(model_name, device=device, compute_type=compute_type)
    print(f"Transcribing {audio_path.name}...", flush=True)
    segments, info = model.transcribe(
        str(audio_path),
        language="en",
        word_timestamps=True,
        beam_size=5,
        vad_filter=False,
    )
    words = []
    for segment in segments:  # a generator: decoding happens during this loop
        for w in segment.words or []:
            words.append({
                "word": w.word.strip(),
                "start": round(w.start, 3),
                "end": round(w.end, 3),
            })
    return words, info


def align(words, script_sentences, audio_duration):
    """Give every script sentence a start and end time taken from the transcript.
    Returns ([(sentence, start, end, clean)], matched_tokens, total_tokens)."""
    script_tokens, script_sentence = [], []
    for s_idx, sentence in enumerate(script_sentences):
        for tok in tokens(sentence):
            script_tokens.append(tok)
            script_sentence.append(s_idx)

    trans_tokens, trans_word = [], []
    for w_idx, w in enumerate(words):
        for tok in tokens(w["word"]):
            trans_tokens.append(tok)
            trans_word.append(w_idx)

    # times[k] = (start, end, matched) for script token k
    times = [None] * len(script_tokens)
    matcher = difflib.SequenceMatcher(None, script_tokens, trans_tokens, autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                w = words[trans_word[j1 + k]]
                times[i1 + k] = (w["start"], w["end"], True)

    # Script tokens the transcript did not match get times spread between their neighbours.
    n = len(times)
    i = 0
    last_end = 0.0
    while i < n:
        if times[i] is not None:
            last_end = times[i][1]
            i += 1
            continue
        j = i
        while j < n and times[j] is None:
            j += 1
        next_start = times[j][0] if j < n else max(audio_duration, last_end)
        step = (next_start - last_end) / (j - i)
        for g in range(j - i):
            times[i + g] = (round(last_end + step * g, 3),
                            round(last_end + step * (g + 1), 3), False)
        last_end = next_start
        i = j

    results = []
    for s_idx, sentence in enumerate(script_sentences):
        idxs = [k for k, s in enumerate(script_sentence) if s == s_idx]
        if not idxs:
            results.append((sentence, None, None, True))
            continue
        start = min(times[k][0] for k in idxs)
        end = max(times[k][1] for k in idxs)
        clean = all(times[k][2] for k in idxs)
        results.append((sentence, start, end, clean))

    matched = sum(1 for t in times if t[2])
    return results, matched, len(times)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--audio", default="03_audio/narration.mp3")
    parser.add_argument("--script", default="02_script/script.txt")
    parser.add_argument("--out", default="03_audio/narration_words.json")
    parser.add_argument("--model", default="small",
                        help="tiny, base, small, medium, large-v3 (default: small)")
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--compute-type", default="int8")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[2]
    audio_path = find_audio(root, args.audio)
    script_path = root / args.script
    out_path = root / args.out

    if audio_path is None:
        sys.exit(f"Audio not found: {root / args.audio}")
    if not script_path.exists():
        sys.exit(f"Script not found: {script_path}")

    words, info = transcribe(audio_path, args.model, args.device, args.compute_type)
    duration = round(info.duration, 3)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps({
        "audio": str(audio_path.relative_to(root)),
        "language": info.language,
        "duration": duration,
        "model": args.model,
        "words": words,
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {len(words)} words to {out_path}")

    sentences = [line.strip()
                 for line in script_path.read_text(encoding="utf-8").splitlines()
                 if line.strip()]
    results, matched, total = align(words, sentences, duration)

    print(f"\nAudio length {duration:.2f} s. Matched {matched} of {total} script words.\n")
    print(f"{'#':>3} {'start':>7} {'end':>7}  sentence")
    for n, (text, start, end, clean) in enumerate(results, start=1):
        if start is None:
            print(f"{n:>3} {'-':>7} {'-':>7}  {text}  (no words)")
        else:
            flag = "" if clean else "  *"
            print(f"{n:>3} {start:7.2f} {end:7.2f}  {text}{flag}")
    print("\n* = some words were not heard in the narration; their times are estimated.")


if __name__ == "__main__":
    main()
