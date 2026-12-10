"""Performance pass (Video 4; PERF below, poses from 21_pose_lib + 21b_v2_poses): rebuilds the UPPER-BODY acting (Uppertorso, Head, both arms) of every actor in
every shot, timed to the narration words, on top of the blocking made by 24_animate.py.

Kept as is: root motion / paths / yaw, Hips + legs (walk, run, sit), faces, prop visibility and swaps,
camera, lighting, sets. Running/walking spans can be kept entirely ("keep": arms + torso untouched).

Per actor and shot (PERF table below):
  beats    [(frame, pose, style)]   pose = library name | ("aim", side, target, base) |
           ("reach", side, where, base[, prop]) | ("reach2", where, base)
           style = snap | quick | normal | slow | hard  (anticipation, move, overshoot + settle)
  look     [(frame, target)]  target = "cam" | actor name | ("off", yaw, pitch) | ("pt", x, y, z)
  ov       overlays: talk / nod / tilt / shake / flinch / punch / jab / blow / stir / wave / laugh /
           tremble / bob / pat / handshake  (all word-timed)
  keep     [(a, b)] frames where only the head is re-keyed (locomotion)
  mood     calm | energetic | tense | sad  (scales the secondary motion)
Secondary motion everywhere (non-looping noise): breathing, sway, twist, head drift, arm drift,
plus glances. Head look-at is clamped so the face stays within FACE_MAX deg of the camera
(30_verify_build limit is 40). Keys every 2 frames, Bezier auto-clamped, CONSTANT at every cut.
Each rig's action is backed up once as <action>_PREPERF (fake user) - restore with STAGE="restore".

Globals: SHOTS_ONLY = ["SH01", ...] (default all), STAGE = "apply" | "restore".
"""
# BUILD_TAG = v4-47-b
import json
import math
import os

import bpy
from mathutils import Euler, Vector

S = r"D:\Nexe\Roblox Video 5\08_short\scripts"
exec(open(os.path.join(S, "21_pose_lib.py"), encoding="utf-8").read())
exec(open(os.path.join(S, "21b_v4_poses.py"), encoding="utf-8").read())
exec(open(os.path.join(S, "v4_timing.py"), encoding="utf-8").read())
STAGE = globals().get("STAGE", "apply")
SHOTS_ONLY = globals().get("SHOTS_ONLY")
FACE_MAX = 34.0
BONES = ["Uppertorso", "Head", "Upperarm.R", "Lowerarm.R", "Upperarm.L", "Lowerarm.L"]
ARMS = ["Upperarm.R", "Lowerarm.R", "Upperarm.L", "Lowerarm.L"]
sc = bpy.context.scene
_mk = sorted((m.frame, m.name) for m in bpy.context.scene.timeline_markers if m.name.startswith("SH"))
SHOT_FR = {n: (f, (_mk[i + 1][0] - 1) if i + 1 < len(_mk) else bpy.context.scene.frame_end) for i, (f, n) in enumerate(_mk)}
TS = FPS / 24.0              # frame counts below (styles, pulses, ramps) are tuned in 24-fps frames: scale by TS
WF = [(int(round(w["start"] * FPS)) + 1, int(round(w["end"] * FPS)) + 1, w["word"].strip()) for w in WORDS]
CACHE = os.path.join(r"D:\Nexe\Roblox Video 5\08_short", "perf_cache.json")

# ------------------------------------------------------------------ extra poses (degrees; signs measured on the rig)
# Head X+ = look up, Head/Uppertorso Y+ = turn CCW (seen from above), Uppertorso X+ = lean back,
# Upperarm X+ = raise forward, R out = -Z / L out = +Z, Lowerarm bends on +X.
POSES.update({
    "stirring": {"Uppertorso": (-5, 0, 0), "Head": (-12, 0, 0), "Upperarm.R": (45, 0, -6), "Lowerarm.R": (45, 0, 0),
                 "Upperarm.L": (0, 0, 6)},
    "shocked_holding_r": {"Uppertorso": (5, 0, 0), "Head": (4, 0, 0), "Upperarm.R": (55, 0, -20), "Lowerarm.R": (60, 0, 0),
                          "Upperarm.L": (35, 0, 38), "Lowerarm.L": (75, 0, 0)},
    "scheme": {"Uppertorso": (-6, 0, 0), "Head": (-5, 0, 0), "Upperarm.R": (38, 0, 16), "Lowerarm.R": (98, 0, 0),
               "Upperarm.L": (38, 0, -16), "Lowerarm.L": (98, 0, 0)},
    "arms_crossed": {"Uppertorso": (3, 0, 0), "Head": (2, 0, 0), "Upperarm.R": (48, 0, 20), "Lowerarm.R": (118, 0, 0),
                     "Upperarm.L": (44, 0, -20), "Lowerarm.L": (122, 0, 0)},
    "shrug": {"Uppertorso": (2, 0, 0), "Head": (2, 0, 7), "Upperarm.R": (24, 0, -26), "Lowerarm.R": (78, 0, 0),
              "Upperarm.L": (24, 0, 26), "Lowerarm.L": (78, 0, 0)},
    "palm_r": {"Uppertorso": (-3, 0, 0), "Upperarm.R": (58, 0, -20), "Lowerarm.R": (42, 0, 0), "Upperarm.L": (2, 0, 6)},
    "palm_l": {"Uppertorso": (-3, 0, 0), "Upperarm.L": (58, 0, 20), "Lowerarm.L": (42, 0, 0), "Upperarm.R": (2, 0, -6)},
    "palm_both": {"Uppertorso": (-4, 0, 0), "Upperarm.R": (52, 0, -24), "Lowerarm.R": (40, 0, 0),
                  "Upperarm.L": (52, 0, 24), "Lowerarm.L": (40, 0, 0)},
    "push_down": {"Uppertorso": (-9, 0, 0), "Head": (-5, 0, 0), "Upperarm.R": (44, 0, -12), "Lowerarm.R": (14, 0, 0),
                  "Upperarm.L": (44, 0, 12), "Lowerarm.L": (14, 0, 0)},
    "sad": {"Uppertorso": (-10, 0, 0), "Head": (-17, 0, 0), "Upperarm.R": (-3, 0, -3), "Lowerarm.R": (6, 0, 0),
            "Upperarm.L": (-3, 0, 3), "Lowerarm.L": (6, 0, 0)},
    "stunned": {"Uppertorso": (4, 0, 0), "Head": (3, 0, 0), "Upperarm.R": (-4, 0, -8), "Lowerarm.R": (4, 0, 0),
                "Upperarm.L": (-4, 0, 8), "Lowerarm.L": (4, 0, 0)},
    "stunned_holding_r": {"Uppertorso": (4, 0, 0), "Head": (3, 0, 0), "Upperarm.R": (45, 0, -6), "Lowerarm.R": (45, 0, 0),
                          "Upperarm.L": (-4, 0, 8), "Lowerarm.L": (4, 0, 0)},
    "lean_back": {"Uppertorso": (7, 0, 0), "Head": (4, 0, 0), "Upperarm.R": (-2, 0, -6), "Upperarm.L": (-2, 0, 6)},
    "lean_in": {"Uppertorso": (-9, 0, 0), "Head": (-2, 0, 0), "Upperarm.R": (6, 0, -6), "Lowerarm.R": (20, 0, 0),
                "Upperarm.L": (6, 0, 6), "Lowerarm.L": (20, 0, 0)},
    "offer_tray": {"Uppertorso": (-6, 0, 0), "Head": (-3, 0, 0), "Upperarm.R": (90, 0, 10), "Lowerarm.R": (10, 0, 0),
                   "Upperarm.L": (90, 0, -10), "Lowerarm.L": (10, 0, 0)},
    "show_spoon": {"Uppertorso": (4, 0, 0), "Head": (2, 0, 0), "Upperarm.R": (70, 0, -30), "Lowerarm.R": (44, 0, 0),
                   "Upperarm.L": (-4, 0, 8), "Lowerarm.L": (4, 0, 0)},
    "look_hand_r": {"Uppertorso": (-4, 0, 0), "Head": (-18, -14, -6), "Upperarm.R": (55, 0, -10), "Lowerarm.R": (80, 0, 0),
                    "Upperarm.L": (0, 0, 6)},
    "point_down_r": {"Uppertorso": (-7, 0, 0), "Head": (-8, 0, 0), "Upperarm.R": (34, 0, -12), "Lowerarm.R": (2, 0, 0),
                     "Upperarm.L": (0, 0, 6)},
})
STYLE = {"snap": (3, 0.0, 1.4, 1), "quick": (4, 0.07, 1.0, 2), "normal": (6, 0.08, 0.8, 3),
         "slow": (11, 0.04, 0.4, 3), "hard": (2, 0.0, 0.0, 1)}       # (dur, anticip, overshoot c, anticip frames)
MOOD = {"calm": 1.0, "energetic": 1.45, "tense": 0.6, "sad": 0.7}

# ------------------------------------------------------------------ the performance (Video 4; frames from word onsets via v4_timing)
def W(spec):
    return F(T(spec))


def FR(sid):
    return SHOT_FR[sid]


def QUOTE(a, b, who_side="head", en=1.0):
    """talk overlay over a quoted line: first quoted word onset -> line end + 2 frames"""
    return ("talk", W(a), W(b) + 2, who_side, en)


PERF = {
 "SH01": {"Narrator": dict(beats=[(1, "neutral", "normal"), (W("w1:froze") + 3, "shocked", "snap"), (W("w1:even"), "look_around", "normal")],
                           look=[(1, ("off", 10, -8)), (W("w1:froze") + 4, "Teacher"), (W("w1:even"), ("off", -40, 0)), (W("w1:even") + 10, "Teacher")],
                           ov=[("flinch", W("w1:froze") + 3, 8)])},
 "SH03": {"Narrator": dict(mood="energetic",
          beats=[(FR("SH03")[0], "look_around", "normal"), (W("w4:me"), "hand_chest", "quick"), (W("w5:hiccup") - 3, "hiccup", "snap"),
                 (W("w5:hiccup") + 12, "look_around", "normal")],
          look=[(FR("SH03")[0], ("off", 30, 0)), (FR("SH03")[0] + 20, ("off", -35, 0)), (W("w4:me"), "cam"), (W("w5:hiccup") + 14, ("off", 0, -14))],
          ov=[("flinch", W("w5:hiccup"), 10), ("nod", W("w4:me"), 5)])},
 "SH04": {"Narrator": dict(beats=[(FR("SH04")[0], "neutral", "normal"), (W("w6:waved") - 2, "wave_face", "quick"), (W("w6:nothing"), "hands_hips", "normal")],
                           look=[(FR("SH04")[0], "Teacher"), (W("w6:nothing"), "cam")],
                           ov=[("wave", W("w6:waved"), W("w6:nothing") - 3), ("shake", W("w6:nothing"), W("w6:nothing") + 14)])},
 "SH05": {"Narrator": dict(beats=[(FR("SH05")[0], "neutral", "normal"), (W("w7:poked") - 2, "poke_r", "quick"), (W("w7:nothing"), "hands_hips", "normal")],
                           look=[(FR("SH05")[0], "Max"), (W("w7:nothing"), "cam")],
                           ov=[("jab", "R", W("w7:poked"), 8), ("jab", "R", W("w7:nose"), 6), ("shake", W("w7:nothing"), W("w7:nothing") + 12)])},
 "SH06": {"Narrator": dict(mood="energetic", beats=[(FR("SH06")[0], "rub_hands", "normal")],
                           look=[(FR("SH06")[0], "cam")], ov=[("tilt", W("w8:genius") - 4, 7), ("nod", W("w8:genius"), 6)])},
 "SH08": {"Narrator": dict(keep=[(W("L11"), W("w11:chair"))],
                           beats=[(FR("SH08")[0], "place_glasses", "normal"), (W("w10:glasses") + 6, "holding_up_r", "quick"),
                                  (W("w10:skeleton") - 4, "place_glasses", "quick"), (W("w11:chair") + 4, "proud", "normal")],
                           look=[(FR("SH08")[0], "Teacher"), (W("w10:glasses") + 8, ("off", 0, 0)), (W("w10:skeleton") - 6, "V4_Skeleton"),
                                 (W("w11:chair") + 4, "V4_Skeleton_Seated")],
                           ov=[("nod", W("w11:chair") + 6, 5)])},
 "SH09": {"Narrator": dict(beats=[(FR("SH09")[0], "innocent", "normal"), (W("w12:hiccuped") - 3, "hiccup", "snap"), (W("L13"), "innocent", "normal")],
                           look=[(FR("SH09")[0], "cam"), (W("L13") + 4, ("off", -20, 4))], ov=[("flinch", W("w12:hiccuped"), 9)])},
 "SH10": {"Teacher": dict(beats=[(FR("SH10")[0], "writing_board", "normal"), (W("w14:turned"), "neutral", "normal"), (W("L15"), "stunned", "slow"),
                                 (W("w16:skeleton"), "drop_shock", "snap")],
                          look=[(FR("SH10")[0], ("off", 0, 10)), (W("w14:turned") + 10, "Kid04"), (W("w16:skeleton") - 2, "V4_Skeleton_Seated")],
                          ov=[("flinch", W("w16:skeleton"), 9), ("tremble", W("w16:glasses"), FR("SH10")[1], 0.5)])},
 "SH11": {"Teacher": dict(beats=[(FR("SH11")[0], "drop_shock", "normal")], look=[(FR("SH11")[0], "V4_Skeleton_Seated")],
                          ov=[("tremble", FR("SH11")[0], FR("SH11")[1], 0.8), ("flinch", W("w17:dropped"), 6)])},
 "SH12": {"Max": dict(mood="energetic", beats=[(FR("SH12")[0], "neutral", "normal"), (W("w18:screamed") - 3, "scream", "snap")],
                      look=[(FR("SH12")[0], ("pt", 196.3, 3.15, 1.0)), (W("w18:screamed"), "cam")],
                      ov=[("flinch", W("w18:screamed") - 2, 12), ("tremble", W("w18:screamed"), FR("SH12")[1], 1.2)])},
 "SH13": {"Teacher": dict(mood="energetic",
                          beats=[(FR("SH13")[0], "hands_hips", "normal"), (W("w19:who") - 3, "angry_point", "quick"), (W("L20"), "hands_hips", "normal")],
                          look=[(FR("SH13")[0], "Kid05"), (W("w19:who"), "cam"), (W("L20"), "Narrator")],
                          ov=[QUOTE("w19:who", "E19"), ("punch", W("w19:who"), 8), ("jab", "R", W("w19:this"), 7)]),
          "Max": dict(beats=[(FR("SH13")[0], "neutral", "normal"), (W("w20:not") - 3, "not_me", "quick")], look=[(FR("SH13")[0], "Teacher")],
                      ov=[QUOTE("w20:not", "E20"), ("shake", W("w20:not"), W("E20"))]),
          "Narrator": dict(beats=[(FR("SH13")[0], "innocent", "normal"), (W("w20:not") - 3, "not_me", "quick"), (W("L21"), "innocent", "normal")],
                           look=[(FR("SH13")[0], "Teacher"), (W("L21") + 6, "cam")],
                           ov=[QUOTE("w20:not", "E20"), ("tilt", W("L21") + 6, 8)])},
 "SH14": {"Max": dict(mood="energetic", keep=[(FR("SH14")[0], W("w23:grabbed") - 6)],
                      beats=[(W("w23:grabbed") - 4, "grabbing_r", "quick"), (W("w23:lunch"), "lunch_hold", "normal"), (W("L24"), "proud", "normal")],
                      look=[(FR("SH14")[0], ("off", 0, 0)), (W("w23:grabbed") - 6, "Narrator"), (W("L24"), "cam")],
                      ov=[QUOTE("w24:thanks", "E24"), ("nod", W("w24:loser"), 6)]),
          "Narrator": dict(beats=[(FR("SH14")[0], "lunch_hold", "normal"), (W("w23:grabbed") + 2, "shocked", "snap"), (W("L24"), "neutral", "normal")],
                           look=[(FR("SH14")[0], "cam"), (W("w23:max"), "Max")], ov=[("flinch", W("w23:grabbed") + 2, 8)])},
 "SH15": {"Narrator": dict(beats=[(FR("SH15")[0], "hiccup", "snap"), (FR("SH15")[0] + 8, "neutral", "normal"), (W("L26") - 3, "grabbing_r", "quick"),
                                  (W("w26:back"), "lunch_hold", "normal"), (W("w27:ate") - 3, "eat", "quick")],
                           look=[(FR("SH15")[0], "cam"), (FR("SH15")[0] + 8, "Max"), (W("w27:ate"), "cam")],
                           ov=[("flinch", FR("SH15")[0] + 1, 8), ("bob", W("w27:ate"), FR("SH15")[1])])},
 "SH17": {"Max": dict(mood="energetic", beats=[(FR("SH17")[0], "lunch_hold", "normal"), (FR("SH17")[0] + 5, "scream", "snap")],
                      look=[(FR("SH17")[0], ("off", 0, -10)), (W("w30:drove"), "cam")],
                      ov=[("tremble", FR("SH17")[0] + 5, FR("SH17")[1], 1.2)]),
          "Narrator": dict(beats=[(FR("SH17")[0], "hiccup", "snap"), (FR("SH17")[0] + 8, "proud", "normal")],
                           look=[(FR("SH17")[0], "V4_SchoolBus")], ov=[("flinch", FR("SH17")[0] + 1, 8), ("laugh", W("w31:screamed"), FR("SH17")[1], 0.8)])},
 "SH18": {"Narrator": dict(beats=[(FR("SH18")[0], "waving", "normal")], look=[(FR("SH18")[0], ("off", -40, 6)), (W("w32:bro"), "cam")],
                           ov=[QUOTE("w32:bro", "E32", "head", 1.0), ("wave", FR("SH18")[0], FR("SH18")[1])])},
 "SH19": {"Coach": dict(mood="energetic", beats=[(FR("SH19")[0], "hands_hips", "normal"), (W("w33:yelled") - 2, "yell", "quick")],
                        look=[(FR("SH19")[0], "Max")], ov=[QUOTE("w33:max", "E33", "head", 1.3), ("punch", W("w33:kick"), 10)]),
          "Max": dict(beats=[(FR("SH19")[0], "neutral", "normal"), (W("w33:kick"), "kick_windup", "quick")],
                      look=[(FR("SH19")[0], "Coach"), (W("w33:kick"), ("pt", 300.0, -42.0, 0.1))])},
 "SH20": {"Narrator": dict(beats=[(FR("SH20")[0], "hiccup", "snap"), (FR("SH20")[0] + 8, "neutral", "normal"),
                                  (W("w35:swapped") - 3, "grabbing_r", "quick"), (W("w35:football"), "holding_r", "normal")],
                           look=[(FR("SH20")[0], "cam"), (FR("SH20")[0] + 8, ("pt", 300.0, -42.0, 0.1)), (W("w35:watermelon"), "cam")],
                           ov=[("flinch", FR("SH20")[0] + 1, 8), ("nod", W("w35:watermelon"), 6)])},
 "SH21": {"Narrator": dict(beats=[(FR("SH21")[0], "turn_push", "normal"), (W("w36:goal"), "proud", "normal")],
                           look=[(FR("SH21")[0], "Coach"), (W("w36:goal"), "cam")], ov=[("tilt", W("w36:goal"), 7)])},
 "SH22": {"Max": dict(mood="energetic", beats=[(FR("SH22")[0], "kick_windup", "normal"), (W("w38:kicked") - 3, "kick", "snap"),
                                               (W("w39:splat"), "shocked", "quick")],
                      look=[(FR("SH22")[0], ("pt", 300.0, -42.0, 0.1)), (W("w38:kicked") + 4, "Coach")], ov=[("flinch", W("w39:splat") + 2, 8)]),
          "Coach": dict(beats=[(FR("SH22")[0], "yell", "normal"), (W("w39:splat"), "dripping", "hard")],
                        look=[(FR("SH22")[0], "Max"), (W("w39:splat") + 3, ("off", 0, -18))], ov=[("flinch", W("w39:splat"), 14)])},
 "SH23": {"Coach": dict(beats=[(FR("SH23")[0], "dripping", "normal"), (W("w41:blew") - 3, "whistle", "quick"), (W("w41:seeds") + 9, "dripping", "slow")],
                        look=[(FR("SH23")[0], "cam"), (W("w40:head"), ("off", 0, -20)), (W("w40:shoes") + 6, "cam")],
                        ov=[("blow", [W("w41:blew"), W("w41:seeds")]), ("tremble", FR("SH23")[0], W("w41:blew") - 4, 0.5)])},
 "SH24": {"MallMan": dict(beats=[(FR("SH24")[0], "neutral", "normal"), (W("w42:no") - 3, "no_refunds", "quick"),
                                 (W("L43"), "arms_crossed", "normal")],
                          look=[(FR("SH24")[0], "Kid03"), (W("L43") + 6, "cam")],
                          ov=[QUOTE("w42:no", "E42", "head", 1.2), ("shake", W("w42:no"), W("E42") + 4), ("nod", W("w44:looking"), 5)])},
 "SH26": {"MallMan": dict(beats=[(FR("SH26")[0], "no_refunds", "normal"), (W("w50:turned"), "neutral", "normal"), (W("L51"), "stunned", "slow")],
                          look=[(FR("SH26")[0], "cam"), (W("w50:around") + 6, "V4_Mannequin_02")],
                          ov=[("flinch", W("w51:faces"), 12), ("tremble", W("w51:faces") + 4, FR("SH26")[1], 0.9)])},
 "SH28": {"MallMan": dict(beats=[(FR("SH28")[0], "back_wall", "normal"), (W("w54:gives") - 3, "give_cash", "quick")],
                          look=[(FR("SH28")[0], ("off", 25, 0)), (W("w54:gives"), "Kid03")],
                          ov=[("tremble", FR("SH28")[0], FR("SH28")[1], 0.6)])},
 "SH29": {"Mom": dict(beats=[(FR("SH29")[0], "finger_wag", "normal"), (W("E55"), "door_pull", "normal")],
                      look=[(FR("SH29")[0], "Narrator")], ov=[QUOTE("w55:clean", "E55", "R", 1.0), ("nod", W("w55:ten"), 6)],
                      frozen=[(W("L56"), FR("SH29")[1] + 1)]),
          "Narrator": dict(beats=[(FR("SH29")[0], "neutral", "normal"), (W("L56") - 2, "hiccup", "snap")],
                           look=[(FR("SH29")[0], "Mom"), (W("L56") + 6, "cam")], ov=[("flinch", W("L56"), 9)])},
 "SH31": {"Mom": dict(beats=[(FR("SH31")[0], "door_pull", "normal"), (W("L62"), "stunned", "slow"), (W("w64:sat"), "sad", "slow")],
                      look=[(FR("SH31")[0], ("off", 0, 0)), (W("w62:looked"), ("off", 30, -8)), (W("w63:looked"), "Narrator"),
                            (W("w64:sat") + 10, ("off", 0, -12))]),
          "Narrator": dict(beats=[(FR("SH31")[0], "innocent", "normal")], look=[(FR("SH31")[0], "Mom"), (W("w64:sat") + 6, "cam")],
                           ov=[("tilt", W("w63:me"), 8)])},
 "SH32": {"Narrator": dict(beats=[(FR("SH32")[0], "neutral", "normal"), (W("w65:hiccuped") - 3, "hiccup", "snap"), (W("w65:hiccuped") + 12, "look_around", "normal")],
                           look=[(FR("SH32")[0], "cam"), (W("L66"), "Mom"), (W("L68"), ("pt", -3.55, 4.49, 2.2))],
                           ov=[("flinch", W("w65:hiccuped"), 9)])},
 "SH33": {"Narrator": dict(beats=[(FR("SH33")[0], "neutral", "normal"), (W("w69:reached") - 3, "reach_table_l", "normal"), (W("w70:hand") + 3, "shocked", "snap")],
                           look=[(FR("SH33")[0], "V4_LastCookie"), (W("w70:hand") + 4, "Grandma")], ov=[("flinch", W("w70:hand") + 3, 12)]),
          "Grandma": dict(beats=[(FR("SH33")[0], "neutral", "normal"), (W("w70:hand") - 4, "grab_wrist", "snap")],
                          look=[(FR("SH33")[0], ("off", 0, -14)), (W("w70:hand") - 4, "Narrator")])},
 "SH34": {"Narrator": dict(beats=[(FR("SH34")[0], "shocked", "normal")], look=[(FR("SH34")[0], ("off", 0, -16)), (W("w72:looked"), "Grandma")],
                           ov=[("tremble", FR("SH34")[0], FR("SH34")[1], 0.8)])},
 "SH35": {"Grandma": dict(beats=[(FR("SH35")[0], "grab_wrist", "normal"), (W("w78:took") - 4, "reach_table", "normal"), (W("w78:cookie") + 3, "hold_cookie", "normal")],
                          look=[(FR("SH35")[0], "Narrator"), (W("w78:took") - 4, "V4_LastCookie"), (W("w78:cookie") + 6, "Narrator")],
                          ov=[("tilt", W("w76:smiled"), 8), QUOTE("w77:i", "E77", "head", 0.5)]),
          "Narrator": dict(beats=[(FR("SH35")[0], "shocked", "normal")], look=[(FR("SH35")[0], "Grandma")],
                           ov=[("tremble", FR("SH35")[0], FR("SH35")[1], 0.6)])},
 "SH36": {"Grandma": dict(beats=[(FR("SH36")[0], "hiccup", "snap"), (FR("SH36")[0] + 8, "hold_cookie", "normal"), (W("w81:chewing") - 4, "chew", "normal")],
                          look=[(FR("SH36")[0], "cam"), (W("L82"), "Mom"), (W("w83:winked") - 2, "Narrator")],
                          ov=[("flinch", FR("SH36")[0] + 1, 7), ("bob", W("w81:chewing"), W("L82")), ("tilt", W("w83:winked"), 9)]),
          "Mom": dict(beats=[(FR("SH36")[0], "spoon_up", "normal"), (W("L82") - 3, "confused_palm", "quick")],
                      look=[(FR("SH36")[0], ("off", 0, -10)), (W("L82"), ("pt", -2.4, -1.77, 0.95)), (W("w82:go"), "Grandma")],
                      ov=[QUOTE("w82:where", "E82", "head", 1.0)]),
          "Narrator": dict(beats=[(FR("SH36")[0], "neutral", "normal")], look=[(FR("SH36")[0], "Grandma"), (W("w83:winked") + 6, "cam")],
                           ov=[("nod", W("w83:winked") + 8, 5)])},
 "SH38": {"Narrator": dict(beats=[(FR("SH38")[0], "neutral", "normal")], look=[(FR("SH38")[0], ("pt", 503.5, -0.35, 0.8))],
                           ov=[("nod", W("w85:homework"), 6), ("tilt", W("w85:done"), 8)])},
}

# ------------------------------------------------------------------ action access
def channelbag(rig):
    ad = rig.animation_data
    act = ad.action
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                if getattr(ad, "action_slot", None) is None or cb.slot == ad.action_slot:
                    return cb
    raise RuntimeError(f"no channelbag for {rig.name}")


def backup(rig):
    act = rig.animation_data.action
    name = act.name + "_PREPERF"
    if name not in bpy.data.actions:
        c = act.copy(); c.name = name; c.use_fake_user = True


def restore(rig):
    act = rig.animation_data.action
    b = bpy.data.actions.get(act.name + "_PREPERF")
    if b:
        slot = getattr(rig.animation_data, "action_slot", None)
        new = b.copy(); new.name = act.name + "_restored"
        rig.animation_data.action = new
        if slot is not None and new.slots:
            rig.animation_data.action_slot = new.slots[0]


# ------------------------------------------------------------------ helpers
def deg(v):
    return [math.degrees(a) for a in v]


def pose_full(name):
    p = POSES[name]
    return {b: list(p.get(b, (0, 0, 0))) for b in BONES}


def noise(t, seed, f=1.0):
    return (math.sin(2 * math.pi * 0.131 * f * t + seed * 1.3) * 0.5 + math.sin(2 * math.pi * 0.297 * f * t + seed * 2.1) * 0.3
            + math.sin(2 * math.pi * 0.473 * f * t + seed * 0.7) * 0.2)


def ease_back(u, c):
    u = min(max(u, 0.0), 1.0)
    return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2


def pulse(f, f0, rise=2.0, decay=5.0):
    d = (f - f0) / TS
    if d < 0:
        return 0.0
    return d / rise if d < rise else math.exp(-(d - rise) / decay)


def head_world(rig):
    return rig.matrix_world @ rig.pose.bones["Head"].head


def head_frame(rig):
    pb = rig.pose.bones["Head"]
    m = rig.matrix_world.to_3x3() @ pb.matrix.to_3x3()
    up = (m @ Vector((0, 1, 0))).normalized()
    face = (-(m @ Vector((0, 0, 1)))).normalized()
    right = face.cross(up).normalized()
    base = rig.matrix_world @ pb.head
    L = ((rig.matrix_world @ pb.tail) - base).length
    return base, up, face, right, L


def target_point(where, rig, side):
    base, up, face, right, L = head_frame(rig)
    s = 1 if side == "R" else -1
    return {"mouth": base + up * L * 0.30 + face * L * 0.62,
            "mouth_side": base + up * L * 0.32 + face * L * 0.55 + right * s * L * 0.30,
            "cup": base + up * L * 0.30 + face * L * 0.60 + right * s * L * 0.22,
            "ears": base + up * L * 0.45 + right * s * L * 0.62,
            "face": base + up * L * 0.62 + face * L * 0.55,
            "chest": base - up * L * 0.75 + face * L * 0.55 + right * s * L * 0.1,
            "show_up": base + up * L * 0.55 + face * L * 0.55 + right * s * L * 0.85,
            "show_front": base + up * L * 0.05 + face * L * 1.05 + right * s * L * 0.25}[where]


def set_pose(rig, vals):
    for b, v in vals.items():
        rig.pose.bones[b].rotation_euler = Euler([math.radians(a) for a in v], "XYZ")


def solve_arm(rig, side, vals, objective, iters=4):
    """Coordinate descent on (upperarm x, upperarm z, lowerarm x) to minimise objective()."""
    ua, la = f"Upperarm.{side}", f"Lowerarm.{side}"
    x = [vals[ua][0], vals[ua][2], vals[la][0]]
    lo = [-40, -150 if side == "R" else -45, 0]
    hi = [175, 45 if side == "R" else 150, 140]

    def ev(p):
        vals[ua] = [p[0], 0, p[1]]; vals[la] = [p[2], 0, 0]
        set_pose(rig, {ua: vals[ua], la: vals[la]})
        bpy.context.view_layer.update()
        return objective()
    best = ev(x)
    for step in (24, 12, 6, 3, 1.5):
        for _ in range(iters):
            improved = False
            for i in range(3):
                for sgn in (1, -1):
                    c = list(x); c[i] = min(hi[i], max(lo[i], c[i] + sgn * step))
                    v = ev(c)
                    if v < best - 1e-6:
                        best, x, improved = v, c, True
            if not improved:
                break
    ev(x)
    return vals, best


def resolve_beat(rig, spec, frame, prev_vals, ctx):
    if isinstance(spec, str):
        return pose_full(spec)
    kind = spec[0]
    if kind == "aim":
        _, side, tgt, base = spec
        vals = {b: list(v) for b, v in (prev_vals if base == "prev" else pose_full(base)).items()}
        sc.frame_set(frame)
        set_pose(rig, vals); bpy.context.view_layer.update()
        tp = ctx["point_of"](tgt, frame)
        sh = lambda: rig.matrix_world @ rig.pose.bones[f"Upperarm.{side}"].head
        hand = lambda: rig.matrix_world @ rig.pose.bones[f"Hand.{side}"].tail
        bend = vals[f"Lowerarm.{side}"][0]
        bend = min(bend, 45 if "palm" in base or "holding" in base else 12)
        vals[f"Lowerarm.{side}"] = [bend, 0, 0]

        def obj():
            d1 = (hand() - sh()).normalized(); d2 = (tp - sh()).normalized()
            return 1 - d1.dot(d2)
        vals, err = solve_arm(rig, side, vals, obj)
        vals[f"Lowerarm.{side}"] = [min(vals[f"Lowerarm.{side}"][0], max(bend, 15)), 0, 0]
        return vals
    if kind in ("reach", "reach2"):
        if kind == "reach":
            _, side, where, base, *rest = spec
            sides, prop = [side], (rest[0] if rest else None)
        else:
            _, where, base = spec
            sides, prop = ["R", "L"], None
        vals = {b: list(v) for b, v in (prev_vals if base == "prev" else pose_full(base)).items()}
        sc.frame_set(frame)
        for side in sides:
            set_pose(rig, vals); bpy.context.view_layer.update()
            tp = target_point(where, rig, side)
            if prop and bpy.data.objects.get(prop):
                po = bpy.data.objects[prop]
                pt = lambda: po.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.translation
            else:
                pt = lambda s=side: rig.matrix_world @ rig.pose.bones[f"Hand.{s}"].tail
            if vals[f"Upperarm.{side}"][0] < 60:
                vals[f"Upperarm.{side}"] = [110, 0, -25 if side == "R" else 25]
                vals[f"Lowerarm.{side}"] = [100, 0, 0]
            vals, err = solve_arm(rig, side, vals, lambda: (pt() - tp).length)
        return vals
    raise ValueError(spec)


# ------------------------------------------------------------------ overlays
def overlay(ov, f, add, words):
    k = ov[0]

    def A(b, i, v):
        add[b][i] += v
    if k == "talk":
        _, a, b, side, en = ov
        for (w0, w1, w) in words:
            if a <= w0 <= b:
                strong = 1.0 if len(w.strip(".,!?\"")) >= 4 else 0.55
                g = pulse(f, w0 - 1, 2.0, 4.5) * strong * en
                A("Head", 0, -3.5 * g); A("Uppertorso", 0, -1.5 * g)
                if side in ("R", "L"):
                    s = 1 if side == "R" else -1
                    A(f"Upperarm.{side}", 0, 11 * g); A(f"Lowerarm.{side}", 0, 16 * g); A(f"Upperarm.{side}", 2, -6 * s * g)
    elif k == "nod":
        _, f0, amp = ov; A("Head", 0, -amp * pulse(f, f0, 3, 4))
    elif k == "tilt":
        _, f0, amp = ov; A("Head", 2, amp * min(1.0, max(0.0, (f - f0) / (5.0 * TS))) * (1 if f < f0 + 30 * TS else max(0, 1 - (f - f0 - 30 * TS) / (10 * TS))))
    elif k == "shake":
        _, a, b = ov
        if a <= f <= b:
            env = math.sin(math.pi * (f - a) / max(1, b - a)); A("Head", 1, 10 * env * math.sin(2 * math.pi * (f - a) / (9.0 * TS)))
    elif k == "flinch":
        _, f0, amp = ov; p = pulse(f, f0, 1.5, 6)
        A("Uppertorso", 0, amp * p); A("Head", 0, amp * 0.8 * p); A("Upperarm.R", 2, -amp * 0.6 * p); A("Upperarm.L", 2, amp * 0.6 * p)
    elif k == "punch":
        _, f0, amp = ov; p = pulse(f, f0 - 1, 1.5, 4); A("Uppertorso", 0, -amp * p); A("Head", 0, amp * 0.5 * p)
    elif k == "jab":
        _, side, f0, amp = ov; p = pulse(f, f0 - 1, 1.5, 4); A(f"Upperarm.{side}", 0, amp * p); A("Uppertorso", 0, -2 * p)
    elif k == "blow":
        for fb in ov[1]:
            p = pulse(f, fb - 1, 1.5, 3.5); A("Uppertorso", 0, -5 * p); A("Head", 0, 6 * p)
    elif k == "stir":
        _, a, b = ov
        if a <= f <= b:
            t = (f - a) / FPS; w = 2 * math.pi * 1.1
            A("Upperarm.R", 0, 7 * math.sin(w * t)); A("Upperarm.R", 2, 7 * math.cos(w * t)); A("Lowerarm.R", 0, 6 * math.sin(w * t + 1.2))
            A("Uppertorso", 1, 2 * math.sin(w * t))
    elif k == "wave":
        _, a, b = ov
        if a <= f <= b:
            t = (f - a) / FPS; e = min(1, (f - a) / (4.0 * TS)); A("Lowerarm.R", 0, 22 * e * math.sin(2 * math.pi * 2.2 * t)); A("Upperarm.R", 2, 7 * e * math.sin(2 * math.pi * 2.2 * t))
    elif k == "laugh":
        a, b = ov[1], ov[2]; amp = ov[3] if len(ov) > 3 else 1.0
        if a <= f <= b:
            t = (f - a) / FPS; e = min(1, (f - a) / (4.0 * TS)) * min(1, (b - f) / (4.0 * TS) + 0.2)
            v = abs(math.sin(2 * math.pi * 3.0 * t)) * amp * e
            A("Uppertorso", 0, 4 * v); A("Head", 0, 6 * v); A("Upperarm.R", 2, -2 * v); A("Upperarm.L", 2, 2 * v)
    elif k == "tremble":
        _, a, b, amp = ov
        if a <= f <= b:
            t = f / FPS
            for bn, ax, ph in (("Head", 1, 0.3), ("Upperarm.R", 0, 1.1), ("Upperarm.L", 0, 2.2), ("Lowerarm.R", 0, 0.7)):
                A(bn, ax, amp * 1.4 * math.sin(2 * math.pi * 7.3 * t + ph) * (0.6 + 0.4 * math.sin(2 * math.pi * 1.7 * t)))
    elif k == "bob":
        _, a, b = ov
        if a <= f <= b:
            v = abs(math.sin(2 * math.pi * 2.5 * (f - a) / FPS)); A("Uppertorso", 0, -3 * v); A("Head", 0, -2.5 * v)
    elif k == "pat":
        _, a, b = ov
        if a <= f <= b:
            A("Lowerarm.R", 0, 12 * max(0, math.sin(2 * math.pi * 2.6 * (f - a) / FPS)))
    elif k == "handshake":
        _, a, b = ov
        if a <= f <= b:
            t = (f - a) / FPS; A("Lowerarm.R", 0, 14 * math.sin(2 * math.pi * 4 * t)); A("Upperarm.R", 2, 5 * math.sin(2 * math.pi * 4 * t + 1))


# ------------------------------------------------------------------ the pass
OBJ_TARGETS = sorted({t for acts in PERF.values() for sp in acts.values() for _, t in sp.get("look", [])
                      if isinstance(t, str) and t != "cam" and t in bpy.data.objects})


def run():
    cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
    rigs = {o.name[4:]: o for o in bpy.data.objects if o.type == "ARMATURE" and o.name.startswith("RIG_")}
    cam = bpy.data.objects["Dolly_Camera"]
    rep = {}
    for sid, actors in PERF.items():
        if SHOTS_ONLY and sid not in SHOTS_ONLY:
            continue
        f0, f1 = SHOT_FR[sid]
        words = [w for w in WF if f0 - 2 <= w[0] <= f1]
        # per-frame world data for the shot
        data = {}
        for f in range(f0, f1 + 1):
            sc.frame_set(f)
            d = {"cam": cam.matrix_world.translation.copy()}
            for n, r in rigs.items():
                hw = head_world(r)
                # body facing = Lowertorso's posed frame (includes a turned Master/FlipBone, e.g. LittleBrother)
                lt = r.pose.bones["Lowertorso"]
                fwd = r.matrix_world.to_3x3() @ lt.matrix.to_3x3() @ r.data.bones["Lowertorso"].matrix_local.to_3x3().inverted() @ Vector((0, 1, 0))
                d[n] = (hw + Vector((0, 0, 0.12)), math.atan2(fwd.y, fwd.x))
                d[n + "_hand"] = r.matrix_world @ r.pose.bones["Hand.R"].tail
            for on in OBJ_TARGETS:
                d["obj:" + on] = bpy.data.objects[on].matrix_world.translation.copy()
            data[f] = d

        def point_of(tgt, f):
            if tgt == "cam":
                return data[f]["cam"]
            if isinstance(tgt, tuple) and tgt[0] == "pt":
                return Vector(tgt[1:])
            if isinstance(tgt, str) and tgt.endswith("_hand"):
                return data[f][tgt]
            if isinstance(tgt, str) and tgt not in data[f] and tgt in bpy.data.objects:
                return data[f]["obj:" + tgt]                      # a prop / set piece (e.g. PROP_Cake)
            return data[f][tgt][0]
        ctx = {"point_of": point_of}
        for who, spec in actors.items():
            rig = rigs[who]
            backup(rig)
            mood = MOOD[spec.get("mood", "calm")]
            seed = (sum(map(ord, who)) % 97) * 0.37
            # resolve beats (cached by shot/actor/index)
            beats = []
            prev = None
            for i, (bf, pose, style) in enumerate(spec["beats"]):
                key = f"{sid}|{who}|{i}|{json.dumps(pose)}"
                if key in cache and not isinstance(pose, str):
                    vals = cache[key]
                else:
                    vals = resolve_beat(rig, pose, max(bf, f0), prev, ctx)
                    if not isinstance(pose, str):
                        cache[key] = vals
                dur, ant, over, ap = STYLE[style]
                beats.append((bf, vals, (dur * TS, ant, over, max(1, int(round(ap * TS))))))
                prev = vals
            sc.frame_set(f0)
            # per-frame values
            looks = sorted(spec.get("look", [(f0, "cam")]), key=lambda x: x[0])
            yaw_s = pitch_s = None
            frames = list(range(f0, f1 + 1))
            out = {}
            for f in frames:
                # beats
                val = {b: list(v) for b, v in beats[0][1].items()}
                for (bf, vals, (dur, ant, over, ap)) in beats[1:]:
                    if f < bf - ap:
                        break
                    if f < bf:
                        e = -ant * math.sin(math.pi * (f - (bf - ap)) / ap)
                    else:
                        e = ease_back((f - bf) / dur, over) if over > 0 else min(1.0, (f - bf) / dur)
                    for b in BONES:
                        for i in range(3):
                            val[b][i] += (vals[b][i] - val[b][i]) * e
                add = {b: [0.0, 0.0, 0.0] for b in BONES}
                for ov in spec.get("ov", []):
                    overlay(ov, f, add, words)
                # secondary motion (never frozen, never the same loop)
                t = f / FPS
                add["Uppertorso"][0] += 1.2 * mood * math.sin(2 * math.pi * 0.27 * t + seed)
                add["Uppertorso"][2] += 1.1 * mood * noise(t * 0.7, seed + 1)
                add["Uppertorso"][1] += 1.4 * mood * noise(t * 0.6, seed + 3)
                add["Head"][0] += 1.4 * mood * noise(t * 1.1, seed + 5)
                add["Head"][2] += 1.8 * mood * noise(t * 0.9, seed + 7)
                for s, sg in (("R", 1), ("L", -1)):
                    add[f"Upperarm.{s}"][0] += 2.0 * mood * noise(t * 0.8, seed + 9 + sg)
                    add[f"Upperarm.{s}"][2] += -sg * 1.0 * mood * abs(noise(t * 0.7, seed + 11 + sg))
                    add[f"Lowerarm.{s}"][0] += 2.2 * mood * noise(t * 0.9, seed + 13 + sg)
                # head look-at (yaw/pitch relative to the body), glances, camera clamp
                tgt = looks[0][1]
                for lf, lt in looks:
                    if f >= lf:
                        tgt = lt
                me_head, body_yaw = data[f][who]
                if isinstance(tgt, tuple) and tgt[0] == "off":
                    want_yaw, want_pitch = body_yaw + math.radians(tgt[1]), math.radians(tgt[2])
                else:
                    tp = point_of(tgt, f) if tgt != who else data[f]["cam"]
                    d = tp - me_head
                    want_yaw = math.atan2(d.y, d.x)
                    want_pitch = math.atan2(d.z, max(0.05, Vector((d.x, d.y)).length))
                at_someone = not (tgt == "cam" or (isinstance(tgt, tuple) and tgt[0] == "off"))
                gl = 6.0 * noise(t * 0.35, seed + 17) + 4.0 * math.copysign(1, math.sin(t * 0.9 + seed)) * (abs(math.sin(t * 0.9 + seed)) > 0.93)
                want_yaw += math.radians(gl * mood * (0.08 if at_someone else 0.25))      # small, slow eye drift only
                cd = data[f]["cam"] - me_head
                cam_yaw = math.atan2(cd.y, cd.x)
                dyaw = math.atan2(math.sin(want_yaw - cam_yaw), math.cos(want_yaw - cam_yaw))
                # looking AT someone / something: really turn to them (up to 75 deg off the camera), else stay readable
                lim = math.radians(75.0 if at_someone else FACE_MAX)
                away = abs(math.atan2(math.sin(cam_yaw - body_yaw), math.cos(cam_yaw - body_yaw)))
                if away < math.radians(100):          # face can be seen: keep it readable for the camera
                    want_yaw = cam_yaw + max(-lim, min(lim, dyaw))
                rel = math.atan2(math.sin(want_yaw - body_yaw), math.cos(want_yaw - body_yaw))
                rel = max(-math.radians(70), min(math.radians(70), rel))
                pit = max(-math.radians(22), min(math.radians(16), want_pitch))
                if yaw_s is None:
                    yaw_s, pitch_s = rel, pit
                else:
                    a = 1 - (1 - 0.32) ** (1 / TS)
                    yaw_s += (rel - yaw_s) * a; pitch_s += (pit - pitch_s) * a
                add["Uppertorso"][1] += math.degrees(yaw_s) * 0.25
                add["Head"][1] += math.degrees(yaw_s) * 0.75
                add["Head"][0] += math.degrees(pitch_s) * 0.6
                res = {}
                for b in BONES:
                    v = [val[b][i] + add[b][i] for i in range(3)]
                    if b.startswith("Lowerarm"):
                        v[0] = max(0.0, min(140.0, v[0]))
                    res[b] = v
                out[f] = res
            # frozen in time (someone else stopped it): hold the pose exactly from that frame on
            fz = spec.get("freeze_from")
            if fz and f0 <= fz <= f1:
                for f in frames:
                    if f > fz:
                        out[f] = {b: list(v) for b, v in out[fz].items()}
            # Video 4: frozen windows inside the shot [(a, b)] -> the pose at a held exactly until b
            for a_, b_ in spec.get("frozen", []):
                a_, b_ = max(f0, a_), min(f1 + 1, b_)
                for f in frames:
                    if a_ < f < b_:
                        out[f] = {bb: list(v) for bb, v in out[a_].items()}
            # write keys
            cb = channelbag(rig)
            keeps = spec.get("keep", [])
            key_frames = sorted(set(list(range(f0, f1 + 1, 2)) + [f1]))
            for b in BONES:
                path = f'pose.bones["{b}"].rotation_euler'
                for i in range(3):
                    fc = cb.fcurves.find(path, index=i) or cb.fcurves.new(path, index=i, group_name=b)
                    kept = lambda f: b != "Head" and any(a <= f <= z for a, z in keeps)
                    for kp in sorted([kp for kp in fc.keyframe_points if f0 <= kp.co[0] <= f1 and not kept(kp.co[0])],
                                     key=lambda k: -k.co[0]):
                        fc.keyframe_points.remove(kp, fast=True)
                    for f in key_frames:
                        if kept(f):
                            continue
                        k = fc.keyframe_points.insert(f, math.radians(out[f][b][i]), options={"FAST"})
                        k.interpolation = "BEZIER"; k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"
                    for kp in fc.keyframe_points:
                        if int(round(kp.co[0])) == f1:
                            kp.interpolation = "CONSTANT"
                    fc.update()
            rep[f"{sid}/{who}"] = len(beats)
    json.dump(cache, open(CACHE, "w", encoding="utf-8"), indent=0)
    return rep


if STAGE == "lib":
    result = {}
elif STAGE == "restore":
    for o in bpy.data.objects:
        if o.type == "ARMATURE" and o.name.startswith("RIG_") and o.animation_data and o.animation_data.action:
            restore(o)
    result = {"restored": True}
else:
    result = {"done": run()}
