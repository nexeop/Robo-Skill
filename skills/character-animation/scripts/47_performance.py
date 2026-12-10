"""Performance pass: rebuilds the UPPER-BODY acting (Uppertorso, Head, both arms) of every actor in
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
import json
import math
import os

import bpy
from mathutils import Euler, Vector

S = r"D:\Nexe\Roblox Video 1\08_short\scripts"
exec(open(os.path.join(S, "21_pose_lib.py"), encoding="utf-8").read())
STAGE = globals().get("STAGE", "apply")
SHOTS_ONLY = globals().get("SHOTS_ONLY")
FACE_MAX = 34.0
BONES = ["Uppertorso", "Head", "Upperarm.R", "Lowerarm.R", "Upperarm.L", "Lowerarm.L"]
ARMS = ["Upperarm.R", "Lowerarm.R", "Upperarm.L", "Lowerarm.L"]
sc = bpy.context.scene
build = json.load(open(bpy.path.abspath("//build.json"), encoding="utf-8"))
WORDS = json.load(open(r"D:\Nexe\Roblox Video 1\03_audio\narration_words.json", encoding="utf-8"))["words"]
WF = [(int(round(w["start"] * 24)) + 1, int(round(w["end"] * 24)) + 1, w["word"].strip()) for w in WORDS]
CACHE = os.path.join(r"D:\Nexe\Roblox Video 1\08_short", "perf_cache.json")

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

KIDS3 = ["LittleBrother", "Narrator", "Max"]
# ------------------------------------------------------------------ the performance (frames = word onsets)
PERF = {
 "SH01": {"LittleBrother": dict(mood="energetic",
          beats=[(1, "proud", "normal"), (13, "scheme", "normal"), (31, "neutral", "quick"),
                 (35, ("aim", "R", "cam", "pointing_r"), "snap")],
          look=[(1, "cam"), (14, ("off", 0, -14)), (20, "cam")],
          ov=[("nod", 8, 5), ("bob", 16, 26), ("jab", "R", 42, 7)])},
 "SH02": {"Narrator": dict(beats=[(50, "holding_r", "normal"), (56, "holding_up_r", "normal")],
                           look=[(50, "cam"), (56, ("off", -14, 8)), (63, "cam")], ov=[("jab", "R", 66, 6), ("talk", 50, 74, "head", 0.6)]),
          "LittleBrother": dict(beats=[(50, "arms_crossed", "normal")], look=[(50, "cam"), (58, "Narrator"), (66, "cam")],
                                ov=[("tilt", 61, 8), ("nod", 67, 5)])},
 "SH03": {"Mom": dict(beats=[(78, "neutral", "normal"), (81, ("reach", "R", "mouth_side", "holding_up_r"), "normal"),
                             (92, "waving", "normal"), (101, "neutral", "slow"), (106, "palm_r", "normal")],
                      look=[(78, "cam"), (103, "LittleBrother")],
                      ov=[("talk", 84, 99, "head", 1.0), ("wave", 93, 101), ("tilt", 108, 10)]),
          "LittleBrother": dict(beats=[(78, "neutral", "normal"), (100, ("aim", "R", "Mom", "pointing_r"), "quick")],
                                look=[(78, "Mom")], ov=[("jab", "R", 110, 6), ("nod", 110, 4)])},
 "SH04": {"LittleBrother": dict(mood="energetic",
          beats=[(114, "scheme", "normal"), (119, "lean_back", "normal"), (124, ("reach2", "cup", "lean_in"), "quick"),
                 (137, "laughing", "normal")],
          look=[(114, "cam"), (122, "Mom"), (137, "cam")],
          ov=[("punch", 129, 9), ("laugh", 139, 152)]),
          "Mom": dict(beats=[(114, "stirring", "normal"), (131, "stunned_holding_r", "hard")],
                      look=[(114, ("off", 0, -22)), (131, "LittleBrother")],
                      ov=[("stir", 114, 130), ("flinch", 131, 7), ("tilt", 142, 9)])},
 "SH05": {"Mom": dict(mood="tense",
          beats=[(153, "stirring", "normal"), (157, "stunned_holding_r", "hard"),
                 (165, "show_spoon", "slow")],
          look=[(153, ("off", 0, -18)), (157, "cam"), (168, ("off", -6, -4)), (176, "cam")],
          ov=[("stir", 153, 156), ("flinch", 157, 9), ("tremble", 160, 166, 0.4), ("tremble", 172, 188, 0.8)])},
 "SH06": {"Narrator": dict(beats=[(189, "holding_r", "normal"), (201, ("aim", "R", "Max", "holding_r"), "snap"),
                                  (205, "stunned", "normal"), (211, "sad", "slow")],
                           look=[(189, "Max"), (211, ("off", 0, -14))], ov=[("flinch", 201, 5)]),
          "Max": dict(beats=[(189, "proud", "normal"), (194, "lean_back", "normal"),
                             (197, ("aim", "R", "Narrator_hand", "grabbing_r"), "quick"), (203, "holding_r", "quick"),
                             (209, "proud", "normal")],
                      look=[(189, "Narrator"), (210, "cam")], ov=[("laugh", 212, 220, 0.6)])},
 "SH07": {"LittleBrother": dict(beats=[(221, "neutral", "normal"), (222, ("aim", "R", "Max", "pointing_r"), "quick")],
                                look=[(221, "Max")], ov=[("jab", "R", 230, 6)]),
          "Max": dict(beats=[(221, "holding_r", "normal"), (228, "lean_back", "normal")],
                      look=[(221, "cam"), (225, "LittleBrother")], ov=[("tilt", 231, 8)])},
 "SH08": {"Max": dict(mood="tense",
          beats=[(240, "holding_r", "normal"), (261, "stunned_holding_r", "hard"),
                 (270, ("aim", "R", "cam", "holding_r"), "slow"), (283, ("reach", "L", "mouth", "prev"), "quick")],
          look=[(240, "cam"), (262, ("off", -10, -12)), (270, ("off", -5, -10)), (284, "cam")],
          ov=[("talk", 243, 259, "L", 0.8), ("flinch", 261, 9), ("tremble", 274, 282, 0.8), ("flinch", 284, 6)])},
 "SH09": {"Narrator": dict(beats=[(292, "proud", "normal"), (300, ("aim", "R", "Max", "palm_r"), "normal"),
                                  (311, ("aim", "R", "Max", "pointing_r"), "quick"), (318, "shrug", "normal"),
                                  (324, "arms_crossed", "normal")],
                           look=[(292, "Max"), (323, "cam")],
                           ov=[("talk", 294, 316, "L", 0.7), ("talk", 294, 330, "head", 0.8), ("nod", 325, 6)]),
          "Max": dict(beats=[(292, "shocked_holding_r", "normal"), (330, "sad", "slow")],
                      look=[(292, "Narrator"), (326, ("off", -5, -20)), (333, "Narrator")], ov=[("flinch", 321, 8)])},
 "SH11": {"Teacher": dict(mood="energetic",
          beats=[(361, "neutral", "normal"), (364, "lean_back", "normal"), (372, "palm_both", "normal"),
                 (377, ("aim", "R", "LittleBrother", "pointing_r"), "snap"), (381, "push_down", "snap"),
                 (386, "palm_both", "quick"), (392, "neutral", "slow")],
          look=[(361, "LittleBrother"), (372, "Narrator"), (385, "Max")],
          ov=[("talk", 367, 392, "head", 1.2), ("punch", 379, 6), ("punch", 382, 6)]),
          "LittleBrother": dict(beats=[(361, "arms_crossed", "normal")], look=[(361, "Teacher"), (390, "cam")],
                                ov=[("tilt", 372, 8), ("nod", 387, 4)]),
          "Narrator": dict(beats=[(361, "neutral", "normal"), (370, "shocked", "snap"), (378, "stunned", "slow")],
                           look=[(361, "cam"), (368, "Teacher")], ov=[("flinch", 370, 8), ("flinch", 380, 5)]),
          "Max": dict(beats=[(361, "neutral", "normal"), (372, "shocked", "snap"), (380, "stunned", "slow")],
                      look=[(361, "cam"), (369, "Teacher")], ov=[("flinch", 372, 8)])},
 "SH12": {"LittleBrother": dict(beats=[(399, "neutral", "normal"), (400, ("aim", "R", "Teacher", "pointing_r"), "quick")],
                                look=[(399, "Teacher")], ov=[("jab", "R", 410, 6)]),
          "Teacher": dict(beats=[(399, "neutral", "normal"), (406, "palm_r", "normal")],
                          look=[(399, "cam"), (403, "LittleBrother")], ov=[("tilt", 409, 10)])},
 "SH13": {"LittleBrother": dict(beats=[(416, "neutral", "normal"), (424, "sitting", "quick")], look=[(416, "cam")],
                                ov=[("flinch", 428, 5), ("nod", 438, 5)]),
          "Narrator": dict(beats=[(416, "neutral", "normal"), (424, "sitting", "quick")],
                           look=[(416, "cam"), (433, "LittleBrother")], ov=[("flinch", 429, 7)]),
          "Max": dict(beats=[(416, "neutral", "normal"), (424, "sitting", "quick")],
                      look=[(416, "cam"), (434, "Narrator")], ov=[("flinch", 430, 7)])},
 "SH14": {"Teacher": dict(mood="tense", beats=[(448, "stunned", "normal"), (466, "shocked", "quick")], look=[(448, "cam")],
                          ov=[("flinch", 453, 4), ("flinch", 459, 4), ("flinch", 463, 4), ("flinch", 467, 7)])},
 "SH15": {"Coach": dict(beats=[(477, "holding_r", "normal"),
                               (478, ("reach", "R", "mouth", "whistle", "PROP_Whistle"), "quick"), (497, "holding_r", "normal"),
                               (499, ("aim", "L", ("pt", 312.0, -9.0, 1.4), "pointing_l"), "quick")],
                        look=[(477, "cam"), (498, ("off", 28, 0)), (503, "cam")], ov=[("blow", [482, 487, 493])]),
          "Narrator": dict(mood="sad", beats=[(477, "sad", "normal"), (486, ("reach2", "ears", "neutral"), "snap"),
                                              (498, "sad", "slow")],
                           look=[(477, "Coach")], ov=[("flinch", 486, 6)]),
          "LittleBrother": dict(beats=[(477, "neutral", "normal"), (487, "lean_back", "snap"), (493, "scheme", "normal")],
                                look=[(477, "Coach"), (495, "cam")], ov=[("flinch", 487, 6), ("tilt", 495, 8)]),
          "Max": dict(beats=[(477, "arms_crossed", "normal")], look=[(477, "Coach")], ov=[("flinch", 488, 7)])},
 "SH16": {"LittleBrother": dict(beats=[(505, "neutral", "normal"), (506, ("aim", "R", "Coach", "pointing_r"), "quick")],
                                look=[(505, "Coach")], ov=[("jab", "R", 515, 6)]),
          "Coach": dict(beats=[(505, "holding_r", "normal"),
                               (513, "palm_l", "normal")],
                        look=[(505, "cam"), (509, "LittleBrother")], ov=[("tilt", 515, 10)])},
 "SH17": {"Coach": dict(beats=[(523, "holding_r", "normal"), (526, ("reach", "R", "mouth", "whistle", "PROP_Whistle"), "quick"),
                               (552, "neutral", "quick")],
                        look=[(523, "cam")], keep=[(555, 575)], ov=[("blow", [532, 538, 543, 548])])},
 "SH18": {"MallMan": dict(beats=[(576, "neutral", "normal"), (584, "lean_in", "normal"),
                                 (595, ("aim", "R", "LittleBrother", "pointing_r"), "quick"), (606, "palm_l", "normal")],
                          look=[(576, "Narrator"), (597, "LittleBrother"), (604, "Narrator")],
                          ov=[("talk", 586, 594, "L", 0.8), ("talk", 586, 608, "head", 1.0)]),
          "Narrator": dict(beats=[(576, "neutral", "normal"), (590, "arms_crossed", "slow")],
                           look=[(576, "cam"), (587, "MallMan"), (600, "cam")], ov=[("shake", 605, 615)]),
          "LittleBrother": dict(beats=[(576, "proud", "normal"), (603, ("reach", "R", "chest", "proud"), "quick")],
                                look=[(576, "cam"), (590, "MallMan"), (603, "cam")], ov=[("bob", 604, 610)])},
 "SH19": {"LittleBrother": dict(beats=[(611, "neutral", "normal"), (612, ("aim", "R", "MallMan", "pointing_r"), "quick")],
                                look=[(611, "MallMan")], ov=[("jab", "R", 622, 6)]),
          "MallMan": dict(beats=[(611, "neutral", "normal"), (618, "lean_back", "normal")],
                          look=[(611, "cam"), (615, "LittleBrother")], ov=[("flinch", 617, 5)])},
 "SH20": {**{who: dict(beats=[(630, "neutral", "normal"), (644 + k, ("aim", side, "MallMan", f"pointing_{side.lower()}"), "quick"),
                              (668 + k, after, "normal")],
                       look=[(630, "cam"), (633 + k, "MallMan")],
                       ov=[("talk", 645, 664, "head", 1.0)] + ([("laugh", 670, 682)] if after == "laughing" else []))
             for who, side, k, after in (("Max", "R", 0, "laughing"), ("Coach", "L", 1, "laughing"),
                                         ("Teacher", "L", 2, "shocked"), ("Mom", "R", 3, "laughing"))},
          "MallMan": dict(beats=[(630, "neutral", "normal"), (647, "shocked", "snap"), (655, "panicking", "quick")],
                          look=[(630, "cam"), (636, ("off", 28, 0)), (641, ("off", -28, 0)), (646, "Teacher"), (650, "cam")],
                          keep=[(662, 682)], ov=[("flinch", 647, 8)])},
 "SH21": {"Grandma": dict(beats=[(683, "walk_carry", "normal"), (703, "offer_tray", "normal")],
                          look=[(683, ("off", 20, 0)), (692, "cam")], keep=[(683, 701)], ov=[("tilt", 706, 8)])},
 "SH22": {"LittleBrother": dict(beats=[(711, "neutral", "normal"), (712, ("aim", "R", "Grandma", "pointing_r"), "quick"),
                                       (726, "look_hand_r", "normal")],
                                look=[(711, "Grandma"), (726, ("off", -15, -20))],
                                ov=[("jab", "R", 721, 6), ("tilt", 727, 10), ("handshake", 729, 736)]),
          "Grandma": dict(beats=[(711, "carrying", "normal")], look=[(711, "cam"), (714, "LittleBrother")],
                          ov=[("tilt", 722, 8), ("laugh", 729, 737, 0.5)])},
 "SH23": {"Grandma": dict(beats=[(738, "carrying", "normal"), (756, "offer_tray", "normal")], look=[(738, "cam")],
                          ov=[("tilt", 741, 9), ("talk", 751, 775, "head", 1.0), ("nod", 769, 7)])},
 "SH24": {"Narrator": dict(beats=[(778, "holding_r", "normal"), (789, "holding_up_r", "normal")],
                           look=[(778, "cam"), (789, ("off", -14, 8)), (797, "cam")], ov=[("jab", "R", 799, 6)]),
          "LittleBrother": dict(beats=[(778, "proud", "normal"), (786, "shocked", "snap"), (795, "sad", "slow")],
                                look=[(778, "cam"), (790, "Narrator"), (797, ("off", 0, -15))], ov=[("flinch", 786, 8)])},
 "SH25": {"LittleBrother": dict(mood="energetic",
          beats=[(810, "proud", "normal"), (815, "palm_r", "normal"), (834, ("aim", "R", "Narrator", "palm_r"), "normal"),
                 (842, "palm_both", "quick")],
          look=[(810, "cam"), (830, "Narrator"), (843, "cam")],
          ov=[("talk", 816, 841, "L", 1.0), ("pat", 836, 841), ("bob", 844, 852)]),
          "Narrator": dict(beats=[(810, "neutral", "normal"), (826, ("reach", "R", "face", "neutral"), "normal"),
                                  (844, "arms_crossed", "normal")],
                           look=[(810, "LittleBrother"), (826, ("off", 0, -15)), (844, "cam")], ov=[("shake", 846, 855)])},
 "SH26": {"Narrator": dict(beats=[(856, "shrug", "normal"), (860, ("aim", "L", "LittleBrother", "pointing_l"), "quick"),
                                  (867, "palm_r", "normal"), (875, ("aim", "R", "cam", "pointing_r"), "quick"),
                                  (881, "point_down_r", "quick")],
                           look=[(856, "cam"), (861, "LittleBrother"), (867, "cam")],
                           ov=[("jab", "L", 865, 6), ("jab", "R", 883, 6), ("jab", "R", 890, 5), ("talk", 856, 890, "head", 1.0)]),
          "LittleBrother": dict(mood="energetic", beats=[(856, "proud", "normal"), (866, "scheme", "normal"), (870, "waving", "normal")],
                                look=[(856, "Narrator"), (867, "cam")], ov=[("bob", 862, 866), ("wave", 872, 898)])},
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
    d = f - f0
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
        _, f0, amp = ov; A("Head", 2, amp * min(1.0, max(0.0, (f - f0) / 5.0)) * (1 if f < f0 + 30 else max(0, 1 - (f - f0 - 30) / 10)))
    elif k == "shake":
        _, a, b = ov
        if a <= f <= b:
            env = math.sin(math.pi * (f - a) / max(1, b - a)); A("Head", 1, 10 * env * math.sin(2 * math.pi * (f - a) / 9.0))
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
            t = (f - a) / 24.0; w = 2 * math.pi * 1.1
            A("Upperarm.R", 0, 7 * math.sin(w * t)); A("Upperarm.R", 2, 7 * math.cos(w * t)); A("Lowerarm.R", 0, 6 * math.sin(w * t + 1.2))
            A("Uppertorso", 1, 2 * math.sin(w * t))
    elif k == "wave":
        _, a, b = ov
        if a <= f <= b:
            t = (f - a) / 24.0; e = min(1, (f - a) / 4.0); A("Lowerarm.R", 0, 22 * e * math.sin(2 * math.pi * 2.2 * t)); A("Upperarm.R", 2, 7 * e * math.sin(2 * math.pi * 2.2 * t))
    elif k == "laugh":
        a, b = ov[1], ov[2]; amp = ov[3] if len(ov) > 3 else 1.0
        if a <= f <= b:
            t = (f - a) / 24.0; e = min(1, (f - a) / 4.0) * min(1, (b - f) / 4.0 + 0.2)
            v = abs(math.sin(2 * math.pi * 3.0 * t)) * amp * e
            A("Uppertorso", 0, 4 * v); A("Head", 0, 6 * v); A("Upperarm.R", 2, -2 * v); A("Upperarm.L", 2, 2 * v)
    elif k == "tremble":
        _, a, b, amp = ov
        if a <= f <= b:
            t = f / 24.0
            for bn, ax, ph in (("Head", 1, 0.3), ("Upperarm.R", 0, 1.1), ("Upperarm.L", 0, 2.2), ("Lowerarm.R", 0, 0.7)):
                A(bn, ax, amp * 1.4 * math.sin(2 * math.pi * 7.3 * t + ph) * (0.6 + 0.4 * math.sin(2 * math.pi * 1.7 * t)))
    elif k == "bob":
        _, a, b = ov
        if a <= f <= b:
            v = abs(math.sin(2 * math.pi * 2.5 * (f - a) / 24.0)); A("Uppertorso", 0, -3 * v); A("Head", 0, -2.5 * v)
    elif k == "pat":
        _, a, b = ov
        if a <= f <= b:
            A("Lowerarm.R", 0, 12 * max(0, math.sin(2 * math.pi * 2.6 * (f - a) / 24.0)))
    elif k == "handshake":
        _, a, b = ov
        if a <= f <= b:
            t = (f - a) / 24.0; A("Lowerarm.R", 0, 14 * math.sin(2 * math.pi * 4 * t)); A("Upperarm.R", 2, 5 * math.sin(2 * math.pi * 4 * t + 1))


# ------------------------------------------------------------------ the pass
def run():
    cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
    rigs = {o.name[4:]: o for o in bpy.data.objects if o.type == "ARMATURE" and o.name.startswith("RIG_")}
    cam = bpy.data.objects["Dolly_Camera"]
    rep = {}
    for sid, actors in PERF.items():
        if SHOTS_ONLY and sid not in SHOTS_ONLY:
            continue
        f0, f1 = build["shots"][sid]["frames"]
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
            data[f] = d

        def point_of(tgt, f):
            if tgt == "cam":
                return data[f]["cam"]
            if isinstance(tgt, tuple) and tgt[0] == "pt":
                return Vector(tgt[1:])
            if isinstance(tgt, str) and tgt.endswith("_hand"):
                return data[f][tgt]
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
                beats.append((bf, vals, STYLE[style]))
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
                t = f / 24.0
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
                gl = 6.0 * noise(t * 0.35, seed + 17) + 4.0 * math.copysign(1, math.sin(t * 0.9 + seed)) * (abs(math.sin(t * 0.9 + seed)) > 0.93)
                want_yaw += math.radians(gl * mood * 0.6)
                cd = data[f]["cam"] - me_head
                cam_yaw = math.atan2(cd.y, cd.x)
                dyaw = math.atan2(math.sin(want_yaw - cam_yaw), math.cos(want_yaw - cam_yaw))
                lim = math.radians(FACE_MAX)
                away = abs(math.atan2(math.sin(cam_yaw - body_yaw), math.cos(cam_yaw - body_yaw)))
                if away < math.radians(100):          # face can be seen: keep it readable for the camera
                    want_yaw = cam_yaw + max(-lim, min(lim, dyaw))
                rel = math.atan2(math.sin(want_yaw - body_yaw), math.cos(want_yaw - body_yaw))
                rel = max(-math.radians(60), min(math.radians(60), rel))
                pit = max(-math.radians(22), min(math.radians(16), want_pitch))
                if yaw_s is None:
                    yaw_s, pitch_s = rel, pit
                else:
                    a = 0.32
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
