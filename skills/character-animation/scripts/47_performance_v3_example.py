"""Performance pass (Video 3; PERF below, poses from 21_pose_lib + 21b_v2_poses): rebuilds the UPPER-BODY acting (Uppertorso, Head, both arms) of every actor in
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
# BUILD_TAG = v3-47-c
import json
import math
import os

import bpy
from mathutils import Euler, Vector

S = r"D:\Nexe\Roblox Video 3\08_short\scripts"
exec(open(os.path.join(S, "21_pose_lib.py"), encoding="utf-8").read())
exec(open(os.path.join(S, "21b_v3_poses.py"), encoding="utf-8").read())
STAGE = globals().get("STAGE", "apply")
SHOTS_ONLY = globals().get("SHOTS_ONLY")
FACE_MAX = 34.0
BONES = ["Uppertorso", "Head", "Upperarm.R", "Lowerarm.R", "Upperarm.L", "Lowerarm.L"]
ARMS = ["Upperarm.R", "Lowerarm.R", "Upperarm.L", "Lowerarm.L"]
sc = bpy.context.scene
build = json.load(open(bpy.path.abspath("//build.json"), encoding="utf-8"))
WORDS = json.load(open(r"D:\Nexe\Roblox Video 3\03_audio\narration_words.json", encoding="utf-8"))["words"]
FPS = 30                     # the Short runs at 30 fps
TS = FPS / 24.0              # frame counts below (styles, pulses, ramps) are tuned in 24-fps frames: scale by TS
WF = [(int(round(w["start"] * FPS)) + 1, int(round(w["end"] * FPS)) + 1, w["word"].strip()) for w in WORDS]
CACHE = os.path.join(r"D:\Nexe\Roblox Video 3\08_short", "perf_cache.json")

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

# ------------------------------------------------------------------ the performance (frames = word onsets at 30 fps, Video 3)
# L1 In(1) this(6) town(11) every(26) lie(33) makes(44) your(52) hair(56) grow(63)
# L2 You(75) see(77) a(87) small(90) lie(98) makes(108) your(115) hair(119) grow(125) one(131) inch(140)
# L3 A(152) big(156) lie(162) makes(171) it(178) grow(181) one(187) whole(197) foot(202)
# L4 So(217) you(220) can(224) tell(227) who(232) lies(237) just(245) by(252) looking(257) at(262) them(270)
# L5 The(276) mall(278) man(282) says(289) best(305) prices(308) in(320) town(326) every(340) single(349) day(358)
# L6 His(371) hair(373) goes(379) all(384) the(393) way(397) down(401) to(406) his(410) shoes(414)
PERF = {
 "SH01": {"Narrator": dict(mood="energetic",
          beats=[(1, "palm_both_wide", "normal"), (31, "point_own_hair", "quick"), (60, "proud", "normal")],
          look=[(1, "cam"), (52, ("off", -26, 6)), (64, "cam")],
          ov=[("tilt", 40, 6), ("jab", "R", 33, 6), ("nod", 63, 6)])},
 "SH02": {"Max": dict(mood="energetic",
          beats=[(75, "hands_hips", "normal"), (96, "scheme", "quick"), (138, "shocked", "snap"), (154, "hands_hips", "normal"),
                 (160, "scheme", "quick"), (200, "shocked", "snap"), (209, "panicking", "quick")],
          look=[(75, "cam"), (139, ("off", 0, 30)), (150, "cam"), (201, ("off", 0, 36)), (214, "cam")],
          ov=[("nod", 98, 5), ("flinch", 140, 8), ("flinch", 202, 11), ("tremble", 205, 216, 1.0)])},
 "SH03": {"Narrator": dict(beats=[(217, "neutral", "normal"), (230, "pointing_r", "quick"), (262, "arms_crossed", "normal")],
                           look=[(217, "cam"), (230, "MallMan"), (250, "cam")],
                           ov=[("jab", "R", 237, 6), ("nod", 270, 5)])},
 "SH04": {"MallMan": dict(mood="energetic",
          beats=[(276, "proud", "normal"), (296, "charge", "quick"), (305, "palm_both_wide", "snap"), (338, "hands_hips", "normal"),
                 (371, "proud", "normal"), (399, "point_down_r", "quick"), (418, "hands_hips", "normal")],
          look=[(276, "cam"), (400, ("off", 0, -36)), (418, "cam")],
          ov=[("talk", 305, 336, "head", 1.0), ("punch", 305, 9), ("nod", 340, 5), ("nod", 349, 5), ("nod", 358, 6)])},
 # L7 Coach(431) always(435) says(444) I'm(458) not(462) tired(466)  L8 he(482) has(484) a(488) ponytail(491)
 "SH05": {"Coach": dict(beats=[(431, "panting", "normal"), (455, "hands_hips", "quick"), (476, "panting", "normal")],
                        look=[(431, ("off", 0, -10)), (452, "cam"), (478, ("off", 0, -12))],
                        ov=[("tremble", 431, 452, 0.6), ("talk", 458, 476, "head", 1.0), ("nod", 466, 7), ("bob", 478, 508)])},
 # L9 Max(509) says(513) he's(521) never(528) been(536) scared(541) of(548) anything(554)  L10 He(570) carries(573) ... backpack(606)
 "SH06": {"Max": dict(mood="energetic", keep=[(509, 573)],
                      beats=[(575, "hands_hips", "normal"), (598, "thumb_back_l", "quick"), (616, "hands_hips", "normal")],
                      look=[(509, ("off", 0, 4)), (574, "cam")],
                      ov=[("nod", 554, 6), ("jab", "L", 606, 6)])},
 # L11 Barbers(624) are(635) the(641) richest(644) people(652) in(662) town(668)
 "SH07": {"MallMan": dict(mood="calm", beats=[(624, "show_r", "normal"), (668, "show_r", "slow")],
                          look=[(624, "cam"), (646, ("off", 32, 4)), (662, "cam")],
                          ov=[("tilt", 641, 8), ("pat", 652, 664)])},
 # L12 Mom's(680) hair(689) is(692) short(696) too(702)  L13 Except(713) for(719) one(725) long(731) curl(738) ... loved(778) my(784) drawing(790)
 "SH08": {"Mom": dict(beats=[(680, "neutral", "normal"), (687, "hand_on_head_r", "quick"), (710, "neutral", "normal"),
                             (729, "palm_l", "quick"), (750, "neutral", "normal"), (774, "hold_up_both", "quick")],
                      look=[(680, "cam"), (733, ("off", 22, -6)), (746, "cam"), (777, ("off", 0, -6))],
                      ov=[("nod", 702, 6), ("tilt", 738, 8), ("nod", 790, 5)]),
          "Narrator": dict(beats=[(680, "neutral", "normal"), (778, "proud", "normal")],
                           look=[(680, "Mom"), (700, "cam"), (731, "Mom"), (790, "cam")], ov=[("tilt", 740, 5), ("nod", 792, 6)])},
 # L14 Me(804) I've(815) never(819) told(824) a(830) lie(834) in(840) my(843) whole(847) life(855)
 # L15 My(864) hair(873) is(878) so(882) short(886) you(897) can(899) see(902) my(906) head(911)  L16 The(924) kids(926) call(930) me(936) Buzz(942)
 "SH09": {"Narrator": dict(beats=[(804, "hand_chest", "normal"), (832, "shrug", "quick"), (871, "hand_on_head_r", "normal"),
                                  (922, "proud", "normal"), (940, "arms_crossed", "quick")],
                           look=[(804, "cam"), (906, ("off", 0, -8)), (916, "cam")],
                           ov=[("tilt", 886, -6), ("shake", 819, 834), ("nod", 855, 6), ("nod", 942, 7)])},
 # L17 Max(960) says(964) I'm(972) the(980) most(983) boring(987) kid(999) alive(1007)
 # L18 He(1022) always(1025) says(1029) come(1045) on(1047) Buzz(1052) tell(1065) one(1070) little(1077) lie(1082)  L19 I(1097) never(1100) did(1106)
 "SH10": {"Max": dict(mood="energetic",
                      beats=[(960, "poke_r", "normal"), (985, "laughing", "quick"), (1012, "poke_r", "normal"), (1043, "beg", "quick"),
                             (1097, "hands_hips", "normal")],
                      look=[(960, "Narrator"), (985, "cam"), (1010, "Narrator"), (1043, "Narrator")],
                      ov=[("jab", "R", 972, 7), ("jab", "R", 987, 8), ("laugh", 988, 1008, 1.0), ("talk", 1045, 1090, "head", 1.0),
                          ("nod", 1077, 5)]),
          "Narrator": dict(mood="calm", beats=[(960, "arms_crossed", "normal")],
                           look=[(960, "cam"), (1045, "Max"), (1095, "cam")], ov=[("shake", 1097, 1116), ("tilt", 987, -7)])},
 # L20 Then(1119) came(1122) the(1128) school(1133) picnic(1139) next(1148) to(1157) the(1161) football(1164) field(1170)
 "SH11": {"Narrator": dict(beats=[(1119, "neutral", "normal"), (1137, "palm_both_wide", "quick"), (1168, "proud", "normal")],
                           look=[(1119, "cam")], ov=[("nod", 1139, 5)]),
          "Teacher": dict(beats=[(1119, "palm_both", "normal"), (1160, "neutral", "slow")], look=[(1119, "cam"), (1150, "Narrator")],
                          ov=[("nod", 1133, 5)]),
          "Max": dict(mood="energetic", beats=[(1119, "hands_hips", "normal"), (1160, "thumb_back_l", "quick")],
                      look=[(1119, "cam")], ov=[("nod", 1164, 6)])},
 # L21 Max(1187) was(1191) showing(1196) off(1202) on(1211) the(1214) edge(1217) of(1221) the(1224) old(1226) well(1232)
 # L22 He(1244) slipped(1246) and(1254) fell(1261) in(1267)
 "SH12": {"Max": dict(mood="energetic", beats=[(1187, "balance", "normal"), (1202, "cheer", "quick"), (1214, "balance", "normal"),
                                             (1243, "slip", "snap")],
                      look=[(1187, "cam"), (1216, ("off", 0, -28)), (1230, "cam"), (1246, ("off", 0, 20))],
                      ov=[("tremble", 1217, 1242, 0.7), ("flinch", 1246, 10)])},
 # L23 He(1278) wasn't(1280) hurt(1287)  L24 but(1297) he(1299) was(1302) stuck(1305) at(1312) the(1316) bottom(1319) way(1333) down(1338) in(1348) the(1353) dark(1355)
 "SH13": {"Max": dict(beats=[(1278, "look_up", "normal"), (1286, "shrug", "quick"), (1303, "look_up_reach", "normal")],
                      look=[(1278, "cam")], ov=[("wave", 1305, 1365), ("nod", 1287, 5)])},
 # L25 We(1368) needed(1370) a(1377) rope(1382)  L26 Nobody(1392) had(1398) a(1406) rope(1409)
 "SH14": {"Teacher": dict(beats=[(1368, "pat_pockets", "normal"), (1395, "shrug", "quick")], look=[(1368, ("off", 0, -20)), (1392, "cam")],
                          ov=[("pat", 1368, 1392)]),
          "Narrator": dict(beats=[(1368, "pat_pockets", "normal"), (1400, "shrug", "quick")], look=[(1368, ("off", 0, -22)), (1395, "cam")],
                           ov=[("pat", 1370, 1396), ("tilt", 1405, -6)]),
          "Coach": dict(beats=[(1368, "shrug", "normal"), (1392, "palm_both", "quick")], look=[(1368, "Teacher"), (1392, "cam")],
                        ov=[("shake", 1392, 1410)])},
 # L27 Everybody(1418) looked(1426) for(1434) Max's(1438) backpack(1450) full(1458) of(1468) hair(1471)  L28 but(1482) Max(1486) was(1494) at(1499) the(1503) bottom(1506) with(1514) it(1520)
 "SH15": {"Teacher": dict(beats=[(1418, "neutral", "normal"), (1448, "palm_both", "quick"), (1492, "look_down_in", "normal")],
                          look=[(1418, ("off", -34, 0)), (1436, ("off", 30, 0)), (1452, "cam"), (1494, ("off", 0, -40))],
                          ov=[("nod", 1506, 6)]),
          "Coach": dict(beats=[(1418, "shrug", "normal"), (1448, "palm_both", "quick"), (1492, "look_down_in", "normal")],
                        look=[(1418, ("off", 30, 0)), (1438, ("off", -30, 0)), (1456, "cam"), (1494, ("off", 0, -40))],
                        ov=[("shake", 1506, 1522)])},
 # L29 Then(1527) everybody(1533) looked(1544) at(1553) me(1557)  L30 I(1568) took(1570) a(1574) deep(1578) breath(1582)
 # L31 and(1590) I(1598) told(1601) the(1605) biggest(1611) lie(1619) of(1631) my(1635) life(1640)
 "SH16": {"Narrator": dict(mood="tense", beats=[(1527, "neutral", "normal"), (1572, "deep_breath", "slow"), (1596, "neutral", "normal"),
                                               (1609, "shout_lie", "quick"), (1640, "neutral", "slow")],
                           look=[(1527, "cam"), (1548, ("off", -24, 0)), (1556, ("off", 24, 0)), (1566, "cam")],
                           ov=[("tremble", 1527, 1570, 0.6), ("tilt", 1600, 5), ("nod", 1619, 6)]),
          "Teacher": dict(beats=[(1527, "neutral", "normal"), (1544, "palm_both", "quick")], look=[(1527, "Narrator")]),
          "Coach": dict(beats=[(1527, "neutral", "normal"), (1550, "arms_crossed", "normal")], look=[(1527, "Narrator")])},
 # L32 I(1652) love(1658) homework(1666) more(1678) than(1685) summer(1690)
 "SH17": {"Narrator": dict(mood="tense", beats=[(1652, "shout_lie", "snap")], look=[(1652, "cam")],
                           ov=[("talk", 1652, 1698, "head", 1.2), ("tremble", 1652, 1699, 0.9), ("punch", 1666, 8), ("punch", 1690, 8)])},
 # L33 My(1700) hair(1709) shot(1716) out(1724) of(1729) my(1731) head(1735) like(1740) a(1745) waterfall(1748)
 # L34 It(1767) grew(1771) 10(1776) feet(1785) then(1798) 20(1802) then(1817) 30(1821)
 "SH18": {"Narrator": dict(mood="energetic",
                           beats=[(1700, "stunned", "normal"), (1714, "shocked", "snap"), (1746, "hands_up", "quick"), (1774, "shocked", "snap"),
                                  (1800, "panicking", "quick"), (1819, "hands_up", "snap")],
                           look=[(1700, "cam"), (1716, ("off", 0, 32)), (1742, "cam"), (1776, ("off", 0, 30)), (1790, "cam")],
                           ov=[("flinch", 1716, 12), ("flinch", 1776, 9), ("flinch", 1802, 9), ("flinch", 1821, 11)])},
 # L35 I(1836) threw(1839) it(1846) down(1850) the(1855) well(1859)  L36 Max(1870) grabbed(1877) on(1885)
 "SH19": {"Narrator": dict(beats=[(1836, "throw_windup", "normal"), (1846, "throw_release", "snap")], look=[(1836, ("off", 0, -40))]),
          "Max": dict(beats=[(1836, "look_up", "normal"), (1872, "hang_both", "quick")], look=[(1836, "cam")],
                      ov=[("wave", 1840, 1870)])},
 # L37 The(1899) whole(1902) class(1908) pulled(1917)  L38 Up(1935) came(1940) Max(1946) covered(1961) in(1967) mud(1973)  L39 Everybody(1985) cheered(1994)
 "SH20": {"Narrator": dict(mood="energetic", beats=[(1899, "pull_rope", "normal"), (1983, "cheer", "snap")], look=[(1899, ("off", 0, -6)), (1946, "Max")],
                           ov=[("punch", 1917, 8), ("bob", 1990, 2014)]),
          "Teacher": dict(mood="energetic", beats=[(1899, "pull_rope", "normal"), (1985, "cheer", "snap")], look=[(1899, ("off", 0, -6)), (1946, "Max")],
                          ov=[("punch", 1917, 8), ("bob", 1992, 2014)]),
          "Coach": dict(mood="energetic", beats=[(1899, "pull_rope", "normal"), (1987, "cheer", "snap")], look=[(1899, ("off", 0, -6)), (1946, "Max")],
                        ov=[("punch", 1917, 8), ("bob", 1994, 2014)]),
          "Max": dict(beats=[(1899, "hang_both", "normal"), (1944, "stunned", "quick")], look=[(1899, "cam")], ov=[("tremble", 1950, 1975, 0.7)])},
 # L40 That(2015) night(2019) mom(2031) had(2035) to(2040) cut(2043) my(2048) hair(2053) with(2060) garden(2064) scissors(2073)
 # L41 It(2090) took(2092) three(2096) hours(2105)
 "SH21": {"Mom": dict(mood="tense", beats=[(2015, "shears", "normal")], look=[(2015, ("off", 0, -20)), (2090, "cam"), (2105, ("off", 0, -20))],
                      ov=[("pat", 2043, 2090), ("shake", 2096, 2112)]),
          "Narrator": dict(mood="calm", beats=[(2015, "neutral", "normal")], look=[(2015, "cam"), (2060, "Mom"), (2075, "cam")],
                           ov=[("tilt", 2096, -8)])},
 # L42 The(2123) next(2126) day(2129) at(2135) school(2137) Max(2151) stood(2156) up(2162) in(2166) front(2170) of(2174) everyone(2178)
 # L43 He(2196) said(2198) Buzz(2211) is(2216) the(2223) bravest(2228) kid(2241) in(2247) this(2250) town(2255)
 "SH22": {"Max": dict(beats=[(2123, "neutral", "normal"), (2160, "proud", "normal"), (2209, "hand_chest", "quick"), (2226, "palm_both_wide", "quick"),
                             (2252, "proud", "normal")],
                      look=[(2123, "cam"), (2211, "Narrator"), (2230, "cam")],
                      ov=[("talk", 2211, 2262, "head", 1.0), ("nod", 2228, 6), ("nod", 2255, 6)]),
          "Narrator": dict(beats=[(2123, "neutral", "normal"), (2210, "shocked", "snap"), (2240, "stunned", "slow")],
                           look=[(2123, "Max"), (2230, "cam"), (2245, "Max")], ov=[("flinch", 2211, 8)]),
          "Teacher": dict(beats=[(2123, "neutral", "normal"), (2230, "palm_both", "quick")], look=[(2123, "Max")], ov=[("nod", 2241, 6)])},
 # L44 Everybody(2269) looked(2277) at(2285) his(2289) hair(2293)  L45 It(2304) didn't(2307) grow(2316) one(2321) inch(2331)
 "SH23": {"Max": dict(beats=[(2269, "proud", "normal")], look=[(2269, "cam"), (2312, ("off", 20, 18)), (2324, "cam")], ov=[("nod", 2331, 6)]),
          "Narrator": dict(beats=[(2269, "stunned", "normal")], look=[(2269, "Max")], ov=[("tilt", 2316, 8)]),
          "Teacher": dict(beats=[(2269, "stunned", "normal")], look=[(2269, "Max")], ov=[("tilt", 2316, -8)])},
 # L46 Now(2349) nobody(2354) calls(2364) me(2373) boring(2378)  L47 and(2393) Max(2395) wants(2403) a(2409) Buzz(2414) cut(2419) too(2426)
 "SH24": {"Narrator": dict(beats=[(2349, "proud", "normal"), (2376, "arms_crossed", "quick")], look=[(2349, "cam")],
                           ov=[("nod", 2378, 6), ("nod", 2426, 5)]),
          "Max": dict(mood="energetic", beats=[(2349, "neutral", "normal"), (2393, "hand_on_head_r", "quick"), (2412, "pointing_r", "snap")],
                      look=[(2349, "Narrator"), (2395, "cam"), (2414, "Narrator")], ov=[("jab", "R", 2419, 7), ("bob", 2422, 2437)])},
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
