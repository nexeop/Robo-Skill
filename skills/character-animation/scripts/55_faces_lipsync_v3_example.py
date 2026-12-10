"""New expression system for every character: line-art upper faces (eyes/brows/extras, faces_seq 401+) + a separate
MOUTH layer (tex/mouths_seq, driven by rig["mouth"]) so expressions and lip-sync combine.
STAGE "setup": Mouth image node + mix on every MAT_<Name> (before the cheek-mark overlays), rig["mouth"] + driver,
               faces_index.csv rows for the new faces.
STAGE "key"  : per shot / actor: emotions timed to the voiceover words (EXPR), random + scripted blinks, rest mouth of
               the emotion, and lip-sync visemes from the VO words inside each speaking window (TALK). CONSTANT keys.
               Replaces ["face"] keys inside every shot the actor is in; old keys are backed up as <action>_PREFACES.
Globals: STAGE, SHOTS_ONLY."""
# BUILD_TAG = v3-55-d
import csv
import json
import math
import os
import random
import re

import bpy

STAGE = globals().get("STAGE", "key")
SHOTS_ONLY = globals().get("SHOTS_ONLY")
SHORT = r"D:\Nexe\Roblox Video 3\08_short"
TEX = os.path.join(SHORT, "tex")
EM = json.load(open(os.path.join(TEX, "expr_map.json"), encoding="utf-8"))
build = json.load(open(os.path.join(SHORT, "build.json"), encoding="utf-8"))
WORDS = json.load(open(r"D:\Nexe\Roblox Video 3\03_audio\narration_words.json", encoding="utf-8"))["words"]
FPS = 30                     # the Short runs at 30 fps (blinks: every 48-105 frames = 1.6-3.5 s, 4 frames long)
WF = [(int(round(w["start"] * FPS)) + 1, int(round(w["end"] * FPS)) + 1, w["word"].strip()) for w in WORDS]
CAST = ["Narrator", "Mom", "Max", "Teacher", "Coach", "MallMan"]
rep = {}
rig = lambda n: bpy.data.objects["RIG_" + n]


def bag(r):
    ad = r.animation_data
    for l in ad.action.layers:
        for s in l.strips:
            for cb in s.channelbags:
                if cb.slot == ad.action_slot:
                    return cb

# ------------------------------------------------------------------ the performance of the faces (Video 3)
# (frame, emotion). Held, motivated changes only (story beats: a lie, a shock, a realisation) - never more often
# than the moment needs. Frames are word onsets (narration_words.json, 30 fps).
EXPR = {
 "SH01": {"Narrator": [(1, "smug"), (33, "sideeye"), (56, "smug")]},
 "SH02": {"Max": [(75, "smug"), (96, "wink"), (138, "shocked"), (158, "cocky"), (200, "shocked")]},
 "SH03": {"Narrator": [(217, "sideeye")], "MallMan": [(217, "neutral")], "Coach": [(217, "neutral")]},
 "SH04": {"MallMan": [(276, "cocky"), (302, "excited"), (340, "smug")]},
 "SH05": {"Coach": [(431, "nervous"), (455, "cocky"), (478, "nervous")]},
 "SH06": {"Max": [(509, "cocky")]},
 "SH07": {"MallMan": [(624, "bored")], "Coach": [(624, "bored")], "Teacher": [(624, "bored")]},
 "SH08": {"Mom": [(680, "happy"), (774, "excited")], "Narrator": [(680, "happy")]},
 "SH09": {"Narrator": [(804, "smug"), (864, "skeptical"), (924, "bored")]},
 "SH10": {"Max": [(960, "annoyed"), (1043, "excited"), (1097, "annoyed")], "Narrator": [(960, "bored"), (1097, "smug")]},
 "SH11": {"Narrator": [(1119, "happy")], "Teacher": [(1119, "happy")], "Max": [(1119, "cocky")]},
 "SH12": {"Max": [(1187, "cocky"), (1244, "shocked")]},
 "SH13": {"Max": [(1278, "worried")]},
 "SH14": {"Teacher": [(1368, "worried")], "Narrator": [(1368, "worried"), (1392, "sad")], "Coach": [(1368, "confused")]},
 "SH15": {"Teacher": [(1418, "worried"), (1450, "realize"), (1494, "sad")], "Coach": [(1418, "confused"), (1494, "sad")]},
 "SH16": {"Narrator": [(1527, "worried"), (1568, "nervous")], "Teacher": [(1527, "worried")], "Coach": [(1527, "worried")]},
 "SH17": {"Narrator": [(1652, "nervous")]},
 "SH18": {"Narrator": [(1700, "nervous"), (1716, "shocked")]},
 "SH19": {"Narrator": [(1836, "neutral")], "Max": [(1836, "worried"), (1877, "happy")]},
 "SH20": {"Narrator": [(1899, "angry"), (1946, "excited")], "Teacher": [(1899, "angry"), (1946, "excited")],
          "Coach": [(1899, "angry"), (1946, "excited")], "Max": [(1899, "nervous"), (1946, "stunned"), (1994, "happy")]},
 "SH21": {"Mom": [(2015, "annoyed")], "Narrator": [(2015, "bored"), (2090, "annoyed")]},
 "SH22": {"Max": [(2123, "happy")], "Narrator": [(2123, "neutral"), (2211, "shocked")], "Teacher": [(2123, "neutral"), (2228, "happy")]},
 "SH23": {"Max": [(2269, "happy")], "Narrator": [(2269, "stunned")], "Teacher": [(2269, "stunned")]},
 "SH24": {"Narrator": [(2349, "smug"), (2414, "happy")], "Max": [(2349, "excited")]},
}
# who is speaking (start, end[, mood]) - lips follow the VO words inside the window. Buzz is the narrator: he talks
# whenever he is on screen and the line is his; quoted lines belong to whoever says them.
TALK = {   # DIALOGUE ONLY (quoted lines in the script). Narration is not lip-synced: the narrator thinks / reacts.
 "SH04": {"MallMan": [(305, 338, "shout")]},                 # "Best prices in town"
 "SH05": {"Coach": [(458, 476)]},                            # "I'm not tired"
 "SH10": {"Max": [(1045, 1090, "happy")]},                   # "Come on, Buzz, tell one little lie"
 "SH17": {"Narrator": [(1652, 1698, "shout")]},              # "I love homework more than summer"
 "SH22": {"Max": [(2211, 2262, "happy")]},                   # "Buzz is the bravest kid in this town"
}
MOUTH_OVERRIDE = {"SH18": {"Narrator": [(1716, 1835, "o_open")]}, "SH21": {"Mom": [(2043, 2090, "grimace")]},
                  "SH16": {"Narrator": [(1570, 1589, "pursed")]}}
FORCED_BLINKS = {"SH17": {"Narrator": list(range(1652, 1700, 4))}}      # eyes squeezed shut while he says the lie
NO_BLINK = {}


NUM = {"10": "ten", "10th": "tenth", "3": "three", "20": "twenty", "30": "thirty"}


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
    # frame for everybody (the lip-sync never showed)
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
                f = f0 + rnd.randint(8, 38)
                while f < f1 - 4:
                    blinks.add(f)
                    f += rnd.randint(48, 105)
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
                closed = any(b0 <= f < b0 + 4 for b0 in blinks) and emo not in ("happy", "laughing")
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
    # gotcha: new ["face"] / ["mouth"] curves and the material drivers only evaluate after the action is
    # re-assigned and the drivers are marked valid
    for n in CAST:
        r = rig(n); ad = r.animation_data
        if ad and ad.action:
            act, slot = ad.action, ad.action_slot
            ad.action = None; ad.action = act
            if slot is not None:
                ad.action_slot = slot
        nt = bpy.data.materials["MAT_" + n].node_tree
        for d in (nt.animation_data.drivers if nt.animation_data else []):
            d.driver.is_valid = True
    result = {"keyed": count}
