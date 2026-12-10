"""Video 5 faces + lip-sync (Video 4 engine; setup stage travels with the cast copied from Video 4).
Per shot (timeline markers SH01-SH38) and actor: held emotions on VO words (EXPR), random + forced blinks, rest
mouth of the emotion, MOUTH_OVERRIDE, hiccup faces, and lip-sync visemes ONLY on quoted dialogue (TALK).
Frozen actors (scene["freezes"], same set, not exempt) hold the exact face + mouth of the freeze moment: no blinks.
Actors in a shot = rigs whose ["face"] curve has a key on the shot's first frame (24_animate keys one per actor),
plus any named in EXPR/TALK. Unlisted actors keep the emotion the blocking gave them.
Old keys are backed up as <action>_PREFACES. Globals: SHOTS_ONLY (list of 'SHnn')."""
# BUILD_TAG = v5-55-a
import json
import os
import random
import re

import bpy

SHOTS_ONLY = globals().get("SHOTS_ONLY")
V4 = r"D:\Nexe\Roblox Video 5"
SHORT = os.path.join(V4, "08_short")
S = os.path.join(SHORT, "scripts")
TEX = os.path.join(SHORT, "tex")
exec(open(os.path.join(S, "v4_timing.py"), encoding="utf-8").read())
EM = json.load(open(os.path.join(TEX, "expr_map.json"), encoding="utf-8"))
WF = [(int(round(w["start"] * FPS)) + 1, int(round(w["end"] * FPS)) + 1, w["word"].strip()) for w in WORDS]
KIDS = []
CAST = ["Narrator", "Max", "Mom"] + KIDS
sc = bpy.context.scene
rig = lambda n: bpy.data.objects["RIG_" + n]
MK = sorted((m.frame, m.name) for m in sc.timeline_markers if re.match(r"SH\d\d$", m.name))
SHOT_FR = {n: (f, (MK[i + 1][0] - 1) if i + 1 < len(MK) else F_LAST) for i, (f, n) in enumerate(MK)}
_SETS = ["VolcanoTop", "VolcanoTop", "LavaSea", "LavaSea", "LavaSea", "LavaSea", "LavaSea", "CaveEntrance", "CaveEntrance",
         "CaveEntrance", "SinkingRocks", "SinkingRocks", "SinkingRocks", "SinkingRocks", "PearlChamber", "PearlChamber",
         "PearlChamber", "PearlChamber", "PearlChamber", "VolcanoTop", "Backyard", "Backyard", "Backyard", "Backyard"]
SET_OF = {f"SH{i:02d}": s for i, s in enumerate(_SETS, start=1)}
FREEZES = json.loads(sc["freezes"])                     # [(f_a, f_b, set)]
EXEMPT = {"Narrator"}
NOFREEZE = set()
OPEN2EMO = {v[0]: k for k, v in EM["emotions"].items()}


def W(spec):
    return spec if isinstance(spec, int) else F(T(spec))


def bag(r):
    ad = r.animation_data
    for l in ad.action.layers:
        for s in l.strips:
            for cb in s.channelbags:
                if cb.slot == ad.action_slot:
                    return cb


# ------------------------------------------------------------------ the faces of Video 4 (specs: 0 = shot start)
EXPR = {
 "SH01": {"Narrator": [(0, "cocky"), ("w1:jumped", "excited")]},
 "SH02": {"Narrator": [(0, "shocked"), ("w2:splash", "stunned")]},
 "SH03": {"Narrator": [(0, "worried"), ("w3:warm", "happy")]},
 "SH04": {"Narrator": [(0, "happy"), ("w4:screaming", "shocked")]},
 "SH05": {"Narrator": [(0, "confused"), ("w5:Max", "shocked")], "Max": [(0, "worried"), ("w5:waving", "excited")]},
 "SH06": {"Max": [(0, "worried"), ("w6:fire", "nervous")], "Narrator": [(0, "worried")]},
 "SH07": {"Narrator": [(0, "angry"), ("w7:popped", "shocked"), ("w7:head", "annoyed")],
          "Max": [(0, "worried"), ("w7:popped", "laughing")]},
 "SH08": {"Max": [(0, "worried"), ("w8:nobody", "nervous")], "Narrator": [(0, "realize"), ("w8:nobody", "nervous")]},
 "SH09": {"Narrator": [(0, "excited"), ("w9:octopus", "shocked")], "Max": [(0, "excited"), ("w9:octopus", "stunned")]},
 "SH10": {"Max": [(0, "smug"), ("w10:yelled", "angry")], "Narrator": [(0, "skeptical"), ("w10:slid", "stunned")]},
 "SH11": {"Narrator": [(0, "worried"), ("w11:behind", "shocked")], "Max": [(0, "nervous"), ("w11:rising", "shocked")]},
 "SH12": {"Narrator": [(0, "worried"), ("w12:slipped", "shocked"), ("w12:ledge", "happy")],
          "Max": [(0, "nervous"), ("w12:grabbed", "angry")]},
 "SH13": {"Narrator": [(0, "neutral"), ("w13:screeching", "shocked")],
          "Max": [(0, "neutral"), ("w13:screeching", "shocked"), ("w13:shouted", "angry")]},
 "SH14": {"Max": [(0, "angry")], "Narrator": [(0, "nervous"), ("w14:screamed", "worried")]},
 "SH15": {"Narrator": [(0, "stunned"), ("w15:cracking", "worried")], "Max": [(0, "excited"), ("w15:glowing", "stunned")]},
 "SH16": {"Narrator": [(0, "excited"), ("w16:shook", "shocked")], "Max": [(0, "excited"), ("w16:shook", "shocked")]},
 "SH17": {"Max": [(0, "angry")], "Narrator": [(0, "worried"), ("w17:swam", "angry")]},
 "SH18": {"Narrator": [(0, "nervous")], "Max": [(0, "nervous"), ("w18:chunks", "shocked")]},
 "SH19": {"Narrator": [(0, "angry"), ("w19:quiet", "stunned")], "Max": [(0, "nervous"), ("w19:quiet", "happy")]},
 "SH20": {"Narrator": [(0, "shocked"), ("w20:rockets", "excited")], "Max": [(0, "shocked"), ("w20:rockets", "excited")]},
 "SH21": {"Narrator": [(0, "excited"), ("w21:waved", "happy")], "Max": [(0, "laughing"), ("w21:landed", "happy")]},
 "SH22": {"Mom": [(0, "neutral"), ("w22:looked", "skeptical"), ("w22:orange", "confused")],
          "Narrator": [(0, "happy"), ("w22:orange", "smug")], "Max": [(0, "happy")]},
 "SH23": {"Narrator": [(0, "smug")], "Max": [(0, "happy")], "Mom": [(0, "stunned")]},
 "SH24": {"Narrator": [(0, "cocky"), ("w24:tomorrow", "excited")], "Max": [(0, "excited"), ("w24:chips", "laughing")]},
}
# lip-sync ONLY on the quoted lines, on whoever says them (narration is never lip-synced)
TALK = {
 "SH06": {"Max": [("w6:dude", "w6:he-0.05", "neutral")]},
 "SH08": {"Max": [("w8:lava-0.15", "E8", "neutral")]},
 "SH10": {"Max": [("w10:four", "E10", "shout")]},
 "SH13": {"Max": [("w13:three", "E13", "shout")]},
 "SH14": {"Max": [("w14:cover", "w14:ears+0.3", "shout")]},
 "SH17": {"Max": [("w17:that's", "w17:so-0.1", "shout")]},
 "SH19": {"Max": [("w19:ten", "w19:eight+0.3", "shout")]},
 "SH22": {"Mom": [("w22:why", "E22", "neutral")]},
 "SH23": {"Narrator": [("L23", "w23:volcano+0.45", "happy")]},
}
MOUTH_OVERRIDE = {
 "SH02": {"Narrator": [(0, "w2:splash", "o_open")]},
 "SH07": {"Narrator": [("w7:pulled", "w7:popped", "grimace")]},
 "SH09": {"Narrator": [("w9:octopus", "E9", "o_small")]},
 "SH12": {"Narrator": [("w12:slipped", "w12:yanked", "o_open")]},
 "SH13": {"Narrator": [("w13:screeching", "E13", "o_open")]},
 "SH14": {"Max": [("w14:screamed", "E14", "shout")]},
 "SH16": {"Narrator": [("w16:shook", "w16:crack", "o_open")], "Max": [("w16:shook", "w16:crack", "o_open")]},
 "SH19": {"Narrator": [("w19:pushed", "w19:stuck", "grimace")]},
 "SH20": {"Narrator": [("w20:burp", "E20", "shout")], "Max": [("w20:burp", "E20", "shout")]},
}
HICS = {}
CHEW = {}
NO_BLINK = set()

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



# ======================================================================== key
for n in CAST:                      # every material its own mouth image (a shared sequence shows one frame for all)
    m = bpy.data.materials.get("MAT_" + n)
    nd = m.node_tree.nodes.get("Mouth") if m else None
    if nd and nd.image and nd.image.name != f"MOUTHS_{n}":
        im = bpy.data.images.get(f"MOUTHS_{n}") or (nd.image if nd.image.users == 1 else nd.image.copy())
        im.name = f"MOUTHS_{n}"
        nd.image = im
for n in CAST:
    a = rig(n).animation_data.action
    if a.name + "_PREFACES" not in bpy.data.actions:
        c = a.copy(); c.name = a.name + "_PREFACES"; c.use_fake_user = True
rnd = random.Random(44)
count, warn = {}, []
for sid, (f0, f1) in sorted(SHOT_FR.items()):
    if SHOTS_ONLY and sid not in SHOTS_ONLY:
        continue
    R = lambda s: f0 if s == 0 else max(f0, min(f1, W(s)))
    actors = set(EXPR.get(sid, {})) | set(TALK.get(sid, {}))
    for n in CAST:
        fc = bag(rig(n)).fcurves.find('["face"]')
        if fc and any(int(round(k.co[0])) == f0 for k in fc.keyframe_points):
            actors.add(n)
    for who in sorted(actors):
        r = rig(who)
        cb = bag(r)
        ff = cb.fcurves.find('["face"]') or cb.fcurves.new('["face"]')
        fm = cb.fcurves.find('["mouth"]') or cb.fcurves.new('["mouth"]')
        if who in EXPR.get(sid, {}):
            ex = sorted((R(s), e) for s, e in EXPR[sid][who])
        else:
            ex = [(f0, OPEN2EMO.get(int(round(ff.evaluate(f0))), r.get("face_default_emotion", "neutral")))]
        if ex[0][0] > f0:
            ex.insert(0, (f0, ex[0][1]))
        emo_at = lambda f: [e for fr, e in ex if fr <= f][-1]
        # frozen windows for this actor inside this shot
        frz = []
        if who not in EXEMPT and (sid, who) not in NOFREEZE:
            for fa, fb, st in FREEZES:
                if st == SET_OF[sid] and fa < f1 + 1 and fb > f0:
                    frz.append((max(fa, f0), min(fb - 1, f1)))
        blinks = set()
        f = f0 + rnd.randint(8, 38)
        while f < f1 - 4:
            blinks.add(f); f += rnd.randint(48, 105)
        for fe, _ in ex[1:]:
            if rnd.random() < 0.35:
                blinks.add(fe + 1)
        hics = [(R(a_), R(b_)) for w_, a_, b_ in HICS.get(sid, []) if w_ == who]
        squeeze = set()
        for a_, b_ in hics:
            squeeze |= set(range(a_, b_ + 1))
        vis = {}
        for (a_, b_, *mood) in TALK.get(sid, {}).get(who, []):
            a_, b_ = R(a_), R(b_)
            md = mood[0] if mood else EM["talk_mood"][emo_at(a_)]
            vis.update(lipsync(a_, b_, md))
        over = [(R(a_), R(b_), mo) for a_, b_, mo in MOUTH_OVERRIDE.get(sid, {}).get(who, [])]
        over += [(a_, b_, "o_small") for a_, b_ in hics]
        chew = {}
        for a_, b_ in CHEW.get(sid, {}).get(who, []):
            seq = ["neutral:MBP", "neutral:small", "neutral:AI", "neutral:small"]
            for i, g in enumerate(range(R(a_), R(b_) + 1)):
                chew[g] = seq[(i // 3) % 4]

        def vals(f, allow_blink=True):
            emo = emo_at(f)
            o, bl = EM["emotions"][emo]
            closed = allow_blink and (f in squeeze or (any(b0 <= f < b0 + 4 for b0 in blinks)
                                                      and emo not in ("happy", "laughing", "wink")))
            if allow_blink and (sid, who) in NO_BLINK and f not in squeeze:
                closed = False
            mname = EM["rest_mouth"][emo]
            for a_, b_, mo in over:
                if a_ <= f <= b_:
                    mname = mo
            mname = chew.get(f, mname)
            mname = vis.get(f, mname)
            return (bl if closed else o), EM["mouths"][mname]

        face_vals, mouth_vals = {}, {}
        for f in range(f0, f1 + 1):
            hold = next((a_ for a_, b_ in frz if a_ <= f <= b_), None)
            fv, mv = vals(hold, False) if hold is not None else vals(f)
            face_vals[f], mouth_vals[f] = fv, mv
            if hold is not None and f in vis:
                warn.append(f"{sid}/{who} talks while frozen @{f}")
        for fc, vv in ((ff, face_vals), (fm, mouth_vals)):
            for k in [k for k in fc.keyframe_points if f0 <= k.co[0] <= f1][::-1]:
                fc.keyframe_points.remove(k, fast=True)
            prev = None
            for f in range(f0, f1 + 1):
                if vv[f] != prev or f in (f0, f1):
                    k = fc.keyframe_points.insert(f, vv[f], options={"FAST"}); k.interpolation = "CONSTANT"
                    prev = vv[f]
            fc.update()
        count[f"{sid}/{who}"] = [len(set(face_vals.values())), len(vis), len(frz)]
for n in CAST:     # gotcha: re-assign the action + mark the material drivers valid so new keys evaluate
    r = rig(n); ad = r.animation_data
    if ad and ad.action:
        act, slot = ad.action, ad.action_slot
        ad.action = None; ad.action = act
        if slot is not None:
            ad.action_slot = slot
    nt = bpy.data.materials["MAT_" + n].node_tree
    for d in (nt.animation_data.drivers if nt.animation_data else []):
        d.driver.is_valid = True
result = {"keyed": count, "warn": warn[:20], "n_warn": len(warn)}
