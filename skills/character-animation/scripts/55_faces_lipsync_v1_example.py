# BUILD_TAG = v1-55-d (calm held expressions, dialogue-only lip-sync, per-material mouth images)
"""New expression system for every character: line-art upper faces (eyes/brows/extras, faces_seq 401+) + a separate
MOUTH layer (tex/mouths_seq, driven by rig["mouth"]) so expressions and lip-sync combine.
STAGE "setup": Mouth image node + mix on every MAT_<Name> (before the cheek-mark overlays), rig["mouth"] + driver,
               faces_index.csv rows for the new faces.
STAGE "key"  : per shot / actor: emotions timed to the voiceover words (EXPR), random + scripted blinks, rest mouth of
               the emotion, and lip-sync visemes from the VO words inside each speaking window (TALK). CONSTANT keys.
               Replaces ["face"] keys inside every shot the actor is in; old keys are backed up as <action>_PREFACES.
Globals: STAGE, SHOTS_ONLY."""
import csv
import json
import math
import os
import random
import re

import bpy

STAGE = globals().get("STAGE", "key")
SHOTS_ONLY = globals().get("SHOTS_ONLY")
SHORT = r"D:\Nexe\Roblox Video 1\08_short"
TEX = os.path.join(SHORT, "tex")
EM = json.load(open(os.path.join(TEX, "expr_map.json"), encoding="utf-8"))
build = json.load(open(os.path.join(SHORT, "build.json"), encoding="utf-8"))
WORDS = json.load(open(r"D:\Nexe\Roblox Video 1\03_audio\narration_words.json", encoding="utf-8"))["words"]
WF = [(int(round(w["start"] * 24)) + 1, int(round(w["end"] * 24)) + 1, w["word"].strip()) for w in WORDS]
CAST = ["Narrator", "LittleBrother", "Mom", "Max", "Teacher", "Coach", "MallMan", "Grandma"]
rep = {}

# ------------------------------------------------------------------ the performance of the faces
# (frame, emotion); frames are word onsets from narration_words.json
EXPR = {   # held, motivated: 1-3 changes per shot on story beats (frames = word onsets, 24 fps)
 "SH01": {"LittleBrother": [(1, "cocky"), (37, "smug")]},
 "SH02": {"Narrator": [(50, "neutral"), (61, "bored")], "LittleBrother": [(50, "smug")]},
 "SH03": {"Mom": [(78, "happy"), (107, "confused")], "LittleBrother": [(78, "skeptical"), (102, "cocky")]},
 "SH04": {"LittleBrother": [(114, "smug"), (128, "excited"), (139, "laughing")], "Mom": [(114, "neutral"), (131, "shocked")]},
 "SH05": {"Mom": [(153, "stunned"), (174, "nervous")]},
 "SH06": {"Max": [(189, "cocky"), (209, "laughing")], "Narrator": [(189, "neutral"), (204, "annoyed")]},
 "SH07": {"LittleBrother": [(221, "smug")], "Max": [(221, "cocky"), (229, "skeptical")]},
 "SH08": {"Max": [(240, "confused"), (261, "shocked"), (277, "worried")]},
 "SH09": {"Narrator": [(292, "skeptical"), (325, "smug")], "Max": [(292, "worried"), (321, "sad")]},
 "SH10": {"Max": [(338, "worried")]},
 "SH11": {"Teacher": [(361, "annoyed"), (377, "angry")], "LittleBrother": [(361, "smug")],
          "Narrator": [(361, "neutral"), (380, "shocked")], "Max": [(361, "bored"), (380, "shocked")]},
 "SH12": {"LittleBrother": [(399, "smug")], "Teacher": [(399, "annoyed"), (408, "confused")]},
 "SH13": {"LittleBrother": [(416, "smug"), (432, "happy")], "Narrator": [(416, "neutral"), (431, "shocked")],
          "Max": [(416, "bored"), (431, "stunned")]},
 "SH14": {"Teacher": [(448, "confused")]},
 "SH15": {"Coach": [(477, "annoyed")], "Narrator": [(477, "neutral"), (486, "annoyed")],
          "LittleBrother": [(477, "excited"), (493, "smug")], "Max": [(477, "bored"), (488, "annoyed")]},
 "SH16": {"LittleBrother": [(505, "smug")], "Coach": [(505, "neutral"), (511, "confused")]},
 "SH17": {"Coach": [(523, "cocky"), (554, "shocked")], "Narrator": [(523, "worried")],
          "Max": [(523, "annoyed"), (543, "sad")], "LittleBrother": [(523, "smug"), (538, "laughing")]},
 "SH18": {"MallMan": [(576, "happy"), (597, "excited")], "Narrator": [(576, "neutral"), (603, "annoyed")],
          "LittleBrother": [(576, "cocky")]},
 "SH19": {"LittleBrother": [(611, "smug")], "MallMan": [(611, "confused"), (617, "shocked")]},
 "SH20": {**{w: [(630, "neutral"), (645 + k, "confused"), (668 + k, "laughing" if w != "Teacher" else "shocked")]
             for k, w in enumerate(("Max", "Coach", "Teacher", "Mom"))},
          "MallMan": [(630, "confused"), (647, "shocked"), (656, "worried")]},
 "SH21": {"Grandma": [(683, "happy")]},
 "SH22": {"LittleBrother": [(711, "cocky"), (725, "confused")], "Grandma": [(711, "happy"), (722, "wink")]},
 "SH23": {"Grandma": [(738, "happy"), (751, "smug"), (769, "wink")]},
 "SH24": {"Narrator": [(778, "neutral"), (799, "smug")], "LittleBrother": [(778, "cocky"), (786, "shocked"), (797, "sad")]},
 "SH25": {"LittleBrother": [(810, "happy"), (836, "wink")], "Narrator": [(810, "bored"), (826, "annoyed")]},
 "SH26": {"Narrator": [(856, "smug"), (877, "excited")], "LittleBrother": [(856, "excited"), (870, "happy")]},
}
# speaking windows (start, end[, mood]) - DIALOGUE ONLY: the quoted lines of the script. Narration (incl. the narrator
# on screen and reported speech like "Mom was calling us", "Max's own voice orders him", "the whole mall asks him that")
# gets no lip-sync - those characters think / react with held expressions and their rest mouth.
TALK = {
 "SH04": {"LittleBrother": [(128, 135, "shout")]},       # "Dinner!"
 "SH09": {"Narrator": [(301, 333)]},                     # "Bro, you just robbed yourself."
 "SH11": {"Teacher": [(378, 394, "shout")]},             # "Sit down, class!"
 "SH18": {"MallMan": [(596, 609)]},                      # "Is that your kid?"
 "SH23": {"Grandma": [(757, 774, "happy")]},             # "Nice try, sweetie."
 "SH25": {"LittleBrother": [(824, 841, "happy")]},       # "Nice try, sweetie"
}
MOUTH_OVERRIDE = {"SH15": {"Coach": [(481, 496, "pursed")]}, "SH17": {"Coach": [(527, 552, "pursed")]}}
FORCED_BLINKS = {"SH14": {"Teacher": [453, 457, 461]}}
NO_BLINK = {("SH05", "Mom"): (157, 188)}          # frozen


# ------------------------------------------------------------------ helpers
def rig(n):
    return bpy.data.objects["RIG_" + n]


def bag(r):
    ad = r.animation_data
    for l in ad.action.layers:
        for s in l.strips:
            for cb in s.channelbags:
                if cb.slot == ad.action_slot:
                    return cb


NUM = {"10": "ten", "3": "three"}


def word_visemes(word):
    w = NUM.get(word.strip(".,!?\"'"), word).lower()
    w = re.sub("[^a-z]", "", w)
    if not w:
        return []
    if len(w) > 2 and w.endswith("e") and w[-2] not in "aeiouy":
        w = w[:-1]                                           # silent e
    units = re.findall(r"[aeiouy]+|[^aeiouy]+", w)
    out = []
    for u in units:
        if u[0] in "aeiouy":
            if u in ("o", "u", "oo", "ou", "ow", "au", "aw", "oa", "ue") or u.startswith("o") or u.startswith("u"):
                out.append(("O", 2))
            elif u.startswith("a") and u not in ("ai", "ay"):
                out.append(("AI", 2))
            else:
                out.append(("E", 2))
        else:
            if any(c in u for c in "mbp"):
                out.append(("MBP", 1))
            elif any(c in u for c in "fv"):
                out.append(("FV", 1))
            elif "w" in u:
                out.append(("O", 1))
            elif any(c in u for c in "szc") or "sh" in u or "ch" in u:
                out.append(("E", 1))
            else:
                out.append(("small", 1))
    return out


def lipsync(a, b, mood):
    """{frame: viseme} for a talk window, from the VO words inside it."""
    res = {}
    ws = [x for x in WF if a <= x[0] <= b]
    for i, (s0, s1, w) in enumerate(ws):
        s1 = max(s1, s0 + 2)
        nxt = ws[i + 1][0] if i + 1 < len(ws) else b
        s1 = min(s1, max(nxt, s0 + 2))
        units = word_visemes(w) or [("small", 1)]
        tot = sum(k for _, k in units)
        span = s1 - s0
        f = s0
        for v, k in units:
            n = max(1, int(round(span * k / tot)))
            for g in range(f, min(f + n, s1)):
                res[g] = v
            f += n
        for g in range(s1, nxt):
            res.setdefault(g, "rest" if nxt - s1 >= 3 else "small")
    # minimum 2 frames per shape (merge single-frame flickers into the previous shape)
    fr = sorted(res)
    for i in range(1, len(fr) - 1):
        if res[fr[i]] != res[fr[i - 1]] and res[fr[i]] != res[fr[i + 1]]:
            res[fr[i]] = res[fr[i - 1]]
    return {f: f"{mood}:{v}" for f, v in res.items()}


# ======================================================================== setup
if STAGE == "setup":
    img = bpy.data.images.get("mouth_0001.png") or bpy.data.images.load(os.path.join(TEX, "mouths_seq", "mouth_0001.png"))
    img.source = "SEQUENCE"; img.alpha_mode = "STRAIGHT"
    for n in CAST:
        r = rig(n)
        if "mouth" not in r:
            r["mouth"] = EM["mouths"]["line"]
        m = bpy.data.materials["MAT_" + n]; nt = m.node_tree
        for nm in ("Mouth", "MouthMul", "MouthMix"):
            if nm in nt.nodes:
                nt.nodes.remove(nt.nodes[nm])
        mo = nt.nodes.new("ShaderNodeTexImage"); mo.name = "Mouth"; mo.location = (-200, -900)
        mo.image = img; mo.interpolation = "Cubic"; mo.extension = "CLIP"
        iu = mo.image_user; iu.frame_duration = 1; iu.frame_start = 1; iu.use_auto_refresh = True; iu.use_cyclic = False
        nt.links.new(nt.nodes["UV Map.001"].outputs["UV"], mo.inputs["Vector"])
        mul = nt.nodes.new("ShaderNodeMath"); mul.name = "MouthMul"; mul.operation = "MULTIPLY"; mul.location = (100, -900)
        nt.links.new(mo.outputs["Alpha"], mul.inputs[0])
        nt.links.new(nt.nodes["Attribute.002"].outputs["Fac"], mul.inputs[1])
        mx = nt.nodes.new("ShaderNodeMix"); mx.name = "MouthMix"; mx.data_type = "RGBA"; mx.location = (420, -700)
        src = nt.nodes["Mix.002"].outputs[2]
        targets = [(l.to_node, l.to_socket) for l in src.links]
        for tn, ts in targets:
            nt.links.new(mx.outputs[2], ts)
        nt.links.new(mul.outputs[0], mx.inputs[0])
        nt.links.new(src, mx.inputs[6])
        nt.links.new(mo.outputs["Color"], mx.inputs[7])
        # driver: mouth index -> sequence frame
        try:
            nt.driver_remove('nodes["Mouth"].image_user.frame_offset')
        except Exception:
            pass
        d = nt.driver_add('nodes["Mouth"].image_user.frame_offset').driver
        d.type = "SCRIPTED"
        v = d.variables.new(); v.name = "mouth"; v.type = "SINGLE_PROP"
        v.targets[0].id_type = "OBJECT"; v.targets[0].id = r; v.targets[0].data_path = '["mouth"]'
        d.expression = "mouth - 1"
        rep[n] = [tn.name for tn, _ in targets]
    # index rows for the new faces
    idx = os.path.join(TEX, "faces_index.csv")
    rows = list(csv.reader(open(idx, encoding="utf-8")))
    have = {int(r[0]) for r in rows[1:]}
    with open(idx, "a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        for e, (o, b) in EM["emotions"].items():
            for i_, tag in ((o, ""), (b, " (blink)")):
                if i_ not in have:
                    w.writerow([i_, f"EX {e}{tag}"])
    for im in bpy.data.images:
        if im.name.startswith("face_") and im.source == "SEQUENCE":
            im.reload()
    result = {"setup": rep}

# ======================================================================== key
if STAGE == "key":
    # every material needs its OWN mouth image datablock: with one shared image sequence the render shows a single
    # frame for everybody (lip-sync invisible in renders)
    for n in CAST:
        m = bpy.data.materials.get("MAT_" + n)
        nd = m.node_tree.nodes.get("Mouth") if m else None
        if nd and nd.image and nd.image.name != f"MOUTHS_{n}":
            im = bpy.data.images.get(f"MOUTHS_{n}") or nd.image.copy()
            im.name = f"MOUTHS_{n}"
            nd.image = im
    for n in CAST:
        a = rig(n).animation_data.action
        if a.name + "_PREFACES" not in bpy.data.actions:
            c = a.copy(); c.name = a.name + "_PREFACES"; c.use_fake_user = True
    rnd = random.Random(42)
    count = {}
    for sid, v in sorted(build["shots"].items()):
        if SHOTS_ONLY and sid not in SHOTS_ONLY:
            continue
        f0, f1 = v["frames"]
        actors = set(v.get("characters", [])) | set(EXPR.get(sid, {}))
        for who in sorted(actors):
            r = rig(who)
            cb = bag(r)
            ff = cb.fcurves.find('["face"]') or cb.fcurves.new('["face"]')
            fm = cb.fcurves.find('["mouth"]') or cb.fcurves.new('["mouth"]')
            ex = sorted(EXPR.get(sid, {}).get(who, [(f0, "neutral")]))
            if ex[0][0] > f0:
                ex.insert(0, (f0, ex[0][1]))
            talks = TALK.get(sid, {}).get(who, [])
            # blinks
            blinks = set(FORCED_BLINKS.get(sid, {}).get(who, []))
            if not blinks:
                f = f0 + rnd.randint(6, 30)
                while f < f1 - 3:
                    blinks.add(f)
                    f += rnd.randint(38, 84)
                for fe, _ in ex[1:]:                     # blink with some expression changes
                    if rnd.random() < 0.35:
                        blinks.add(fe + 1)
            nb = NO_BLINK.get((sid, who))
            vis = {}
            for (a_, b_, *mood) in talks:
                emo_at = lambda f: [e for fr, e in ex if fr <= f][-1]
                md = mood[0] if mood else EM["talk_mood"][emo_at(a_)]
                vis.update(lipsync(a_, b_, md))
            over = MOUTH_OVERRIDE.get(sid, {}).get(who, [])
            face_vals, mouth_vals = {}, {}
            for f in range(f0, f1 + 1):
                emo = [e for fr, e in ex if fr <= f][-1]
                o, bl = EM["emotions"][emo]
                closed = any(b0 <= f < b0 + 3 for b0 in blinks) and emo not in ("happy", "laughing")
                if nb and nb[0] <= f <= nb[1] and not FORCED_BLINKS.get(sid, {}).get(who):
                    closed = False
                face_vals[f] = bl if closed else o
                mname = EM["rest_mouth"][emo]
                for a_, b_, mo in over:
                    if a_ <= f <= b_:
                        mname = mo
                if f in vis:
                    mname = vis[f]
                mouth_vals[f] = EM["mouths"][mname]
            for fc, vals in ((ff, face_vals), (fm, mouth_vals)):
                for k in [k for k in fc.keyframe_points if f0 <= k.co[0] <= f1][::-1]:
                    fc.keyframe_points.remove(k, fast=True)
                prev = None
                for f in range(f0, f1 + 1):
                    if vals[f] != prev or f in (f0, f1):
                        k = fc.keyframe_points.insert(f, vals[f], options={"FAST"}); k.interpolation = "CONSTANT"
                        prev = vals[f]
                fc.update()
            count[f"{sid}/{who}"] = (len(set(face_vals.values())), len(vis))
    result = {"keyed": count}
