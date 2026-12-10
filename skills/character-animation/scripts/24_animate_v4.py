"""Animation step 3 (Video 4, "I hiccup and the whole world freezes"): block, pose and key every shot.

Timing: 03_audio/line_times.json (hiccups from 18b_find_hics) + narration_words.json, 30 fps, via v4_timing.py.
Per shot: only its characters are on set (everyone else is parked far away), library poses + an idle layer,
a starting expression (55_faces_lipsync keys the face performance), hand props, paths, turns.
FREEZES: inside a set's freeze window every actor except the exempt ones holds the exact pose it had when the
world froze - no idle, no gait (the root can still be moved by the Narrator: Max lifted, Coach turned).
Story objects (desks, skeleton, glasses, fan, chalk, bus, ball/watermelon, mannequins, shoes, door, mess/clean,
clocks, cookie) are keyed by 24c_v4_story.py after this. Shots are timeline markers SH##.
Prop visibility = root scale keys (CONSTANT), never hide flags (character-animation skill).
"""
# BUILD_TAG = v4-24-c
import json
import math
import os
import random
import re

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Euler, Matrix, Vector

ROOT = r"D:\Nexe\Roblox Video 4"
S = ROOT + r"\08_short\scripts"
exec(open(os.path.join(S, "21_pose_lib.py"), encoding="utf-8").read())
exec(open(os.path.join(S, "21b_v4_poses.py"), encoding="utf-8").read())
exec(open(os.path.join(S, "floor_map.py"), encoding="utf-8").read())
exec(open(os.path.join(S, "v4_timing.py"), encoding="utf-8").read())

scene = bpy.context.scene
scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
scene.render.fps, scene.render.fps_base = FPS, 1.0
LAST_FRAME = globals().get("LAST_FRAME", F_LAST)
EM = json.load(open(ROOT + r"\08_short\tex\expr_map.json", encoding="utf-8"))
MAIN = ["Narrator", "Teacher", "Max", "Coach", "MallMan", "Mom", "Grandma"]
KIDS = [f"Kid{i:02d}" for i in range(1, 11)]
CAST = MAIN + KIDS
GROUND = {"Kitchen": 0.0, "BusStop": 0.15, "Classroom": 0.0, "FootballField": 0.0, "Mall": 0.0, "LivingRoom": 0.0}
MOVING_POSES = {"running", "walking", "walk_carry", "flying", "strut"}
N, TE, MX, CO, MM, MO, G = "Narrator", "Teacher", "Max", "Coach", "MallMan", "Mom", "Grandma"
K, B, C_, FF, ML, LR = "Kitchen", "BusStop", "Classroom", "FootballField", "Mall", "LivingRoom"

LINE_SUBJECTS = {1: [N, TE], 2: [TE], 4: [N], 5: [N], 6: [N, TE], 7: [N, MX], 8: [N], 9: [N], 10: [N], 11: [N], 12: [N],
                 14: [TE], 17: [TE], 18: [MX], 19: [TE], 21: [N], 22: [N], 23: [MX, N], 24: [MX], 25: [N], 26: [N],
                 27: [N], 28: [N, MX], 30: [MX], 31: [MX], 32: [N], 33: [CO], 34: [N], 35: [N], 36: [N, CO], 38: [MX],
                 39: [CO], 40: [CO], 41: [CO], 42: [MM], 43: [MM], 44: [MM], 45: [N], 46: [N], 48: [N], 50: [MM],
                 51: [MM], 52: [MM], 53: [MM], 54: [MM], 55: [MO], 57: [N], 58: [N], 59: [N], 61: [MO], 62: [MO],
                 63: [MO], 64: [MO], 65: [N], 67: [MO], 69: [N], 70: [N, G], 72: [N], 73: [G], 74: [G], 75: [G],
                 76: [G], 77: [G], 78: [G], 81: [G], 82: [MO], 83: [G]}

# freeze windows: (from, to, set, exempt) - from the hiccup to the next hiccup
FREEZES = [("w1:froze", "L13", C_, {N}), ("L25", "L29", B, {N}), ("L34", "L37", FF, {N}), ("L45", "L49", ML, {N}),
           ("L56", "L60", LR, {N}), ("w65:hiccuped+0.25", "L79", K, {N})]


def seat_lift(who, seat_z):
    """Root height so the rig's thighs rest on a seat (calibrated on Max: lift 0.127 on a 0.479 m classroom seat)."""
    s = bpy.data.objects[f"RIG_{who}"].scale.x
    return round(seat_z - 0.025 - 0.324 * s / 0.2565, 3)


CLA_SEAT, DIN_SEAT = 0.479, 0.534
# ---------------------------------------------------------------- classroom seats (12 desks, 4 columns x 3 rows)
COLS, ROWS = (197.0, 199.0, 201.0, 203.0), (1.01, -1.09, -3.19)
SEATS = [(x, r) for r in ROWS for x in COLS]                     # desk order = the order Buzz turns them (shot 7)
SEAT_OF = {N: (199.0, -1.09), MX: (201.0, -1.09)}
_free = [s for s in SEATS if s not in SEAT_OF.values()]
for k, kid in enumerate(KIDS):
    SEAT_OF[kid] = _free[k]
TURN_T0 = T("L9") + 0.06
DESK_TURN = {s: TURN_T0 + k * 0.155 for k, s in enumerate(SEATS)}   # turn start (s); each turn takes 0.12 s


def chair_before(seat):
    return (seat[0], seat[1] - 0.59 + 0.03)


def chair_after(seat):
    return (seat[0], seat[1] - 0.03)


def seated(who, phase, emotion=None, poses=None, **kw):
    """A seated actor at their desk: phase 'before' (facing the board) or 'after' (desk turned to the back wall)."""
    seat = SEAT_OF[who]
    x, y = chair_before(seat) if phase == "before" else chair_after(seat)
    d = dict(who=who, at=(x, y, seat_lift(who, CLA_SEAT)), look=("dir", 0 if phase == "before" else 180),
             emotion=emotion or bpy.data.objects[f"RIG_{who}"].get("face_default_emotion", "neutral"),
             poses=poses or [(0, "sit_neutral" if KIDS.index(who) % 2 == 0 else "sit_holding_r") if who in KIDS else (0, "sit_neutral")])
    d.update(kw)
    return d


def class_extras(phase, skip=()):
    return [seated(k, phase) for k in KIDS if k not in skip]


def turning(who, extra_poses=None, emotion=None):
    """A seated actor whose desk Buzz spins round in shot 7."""
    seat = SEAT_OF[who]
    t = DESK_TURN[seat]
    a0, a1 = chair_before(seat), chair_after(seat)
    z = seat_lift(who, CLA_SEAT)
    d = seated(who, "before", emotion=emotion)
    d["path"] = [(t, (a0[0], a0[1], z)), (t + 0.12, (a1[0], a1[1], z))]
    d["turns"] = [(0, ("dir", 0)), (t, ("dir", 0)), (t + 0.12, ("dir", 180))]
    return d


TEACH_BOARD = (198.6, 3.95)
TEACHER_AT_BOARD = dict(who=TE, at=TEACH_BOARD, look=("dir", -35), emotion="neutral",
                        poses=[(0, "writing_board")], props=["PROP_Chalk"])
SKELETON = (204.35, 2.2)
CHAIR_T = (196.3, 3.15)          # Ma'am's chair, beside her desk (west side) so the seated skeleton reads

# ---------------------------------------------------------------- bus: drives off +X with Max on the roof
BUS0 = Vector((101.0, -3.4, 0.0))
BUS_GO, BUS_DUR, BUS_DIST = T("L30"), 6.0, 34.0
ROOF_REL = 2.47 - GROUND[B]


def bus_dx(t):
    u = max(0.0, min(1.0, (t - BUS_GO) / BUS_DUR))
    return BUS_DIST * u * u


def max_on_bus(t0, t1, n=7):
    pts = []
    for i in range(n + 1):
        t = t0 + (t1 - t0) * i / n
        pts.append((t, (101.3 + bus_dx(t), -3.35, ROOF_REL)))
    return pts


# ---------------------------------------------------------------- field / mall / home spots
BALL = (300.0, -42.0)
MAX_KICK = (300.0, -41.25)
COACH0, COACH1 = (302.6, -42.4), (300.0, -43.4)
MM_SPOT = (400.0, -1.0)
DOOR_IN, DOOR_OUT = (500.05, -4.45), (500.05, -5.25)
SEAT_N, SEAT_MO, SEAT_G = (-2.09, -2.21), (-2.71, -2.21), (-2.09, -1.39)


def din(who, at, facing, poses, emotion, **kw):
    d = dict(who=who, at=(at[0], at[1], seat_lift(who, DIN_SEAT)), look=("dir", facing), emotion=emotion, poses=poses)
    d.update(kw)
    return d


def mom_floor_z():
    s = bpy.data.objects["RIG_Mom"].scale.x
    return round(-(0.511 - 0.187) * s / 0.2565, 3)


# ---------------------------------------------------------------- the shots (02_script/shots.csv; 37 split in two)
SHOTS = [
    # 1 - L1 maths class; on "froze" the whole world stops (freeze FX #1); Buzz is the only one who notices
    dict(id=1, lines=[1], set=C_, cam=((202.9, 3.6, 1.9), (199.6, -1.3, 0.7), 20),
         actors=[TEACHER_AT_BOARD,
                 seated(N, "before", "neutral", [(0, "sit_neutral"), ("w1:even", "sit_look_around")]),
                 seated(MX, "before", "bored")] + class_extras("before")),
    # 2 - L2-3 the chalk hangs in mid-air at the board; the fan has stopped
    dict(id=2, lines=[2, 3], set=C_, cam=((199.9, 2.85, 1.55), (198.9, 4.35, 1.65), 30),
         actors=[TEACHER_AT_BOARD]),
    # 3 - L4-5 Buzz gets up - the only one moving - and hiccups
    dict(id=3, lines=[4, 5], set=C_, cam=((200.0, 0.85, 1.35), (200.0, -1.9, 0.95), 28),
         actors=[dict(who=N, at=(199.0, -1.68, seat_lift(N, CLA_SEAT)), look=("dir", 0), emotion="confused",
                      poses=[(0, "sit_look_around"), ("w4:only", "look_around"), ("w5:hiccup-0.12", "hiccup"),
                             ("w5:hiccup+0.35", "look_around")],
                      path=[("w4:only", (199.0, -1.68, seat_lift(N, CLA_SEAT))), ("w4:only+0.35", (200.0, -1.85, 0.0))],
                      turns=[(0, ("dir", 0)), ("w4:only+0.35", "cam"), ("w4:me", ("cam", 0.0, 35)), ("w5:hiccup", "cam")]),
                 seated(MX, "before", "bored")] + class_extras("before")),
    # 4 - L6 Buzz waves his hand in front of Ma'am's face: nothing
    dict(id=4, lines=[6], set=C_, cam=((199.85, 4.6, 1.5), (198.85, 3.95, 1.2), 24),     # from the board side: her blank face
         actors=[TEACHER_AT_BOARD,
                 dict(who=N, at=(199.4, 4.2), look=("Teacher", 0.55), emotion="skeptical",
                      poses=[(0, "neutral"), ("w6:waved-0.1", "wave_face"), ("w6:nothing", "hands_hips")])]),
    # 5 - L7 Buzz pokes Max on the nose: nothing
    dict(id=5, lines=[7], set=C_, cam=((200.6, 0.05, 1.35), (200.75, -1.6, 0.95), 26),
         actors=[dict(who=N, at=(200.35, -1.55), look=("dir_to", (201.0, -1.66)), emotion="smug",
                      poses=[(0, "neutral"), ("w7:poked-0.1", "poke_r"), ("w7:nothing", "hands_hips")]),
                 seated(MX, "before", "bored")] + class_extras("before")),
    # 6 - L8 Buzz rubs his hands: "what any genius would do"
    dict(id=6, lines=[8], set=C_, cam=((200.0, 3.55, 1.35), (200.0, 1.95, 1.0), 32),
         actors=[dict(who=N, at=(200.0, 1.95), look="cam", emotion="smug", poses=[(0, "rub_hands")]),
                 seated(MX, "before", "bored")] + class_extras("before")),
    # 7 - L9 super-speed montage: every desk spun round to face the back wall (kids and all)
    dict(id=7, lines=[9], set=C_, cam=((204.2, 4.0, 2.7), (199.6, -1.6, 0.3), 18),
         actors=[dict(who=N, at=(197.55, 1.8), look="move", emotion="excited", poses=[(0, "push")],
                      path=[(DESK_TURN[s] - 0.03, (s[0] + 0.55, s[1] - 0.3)) for s in SEATS] + [("E9", (200.0, -4.3))])]
         + [turning(MX, emotion="bored")] + [turning(k) for k in KIDS]),
    # 8 - L10-11 Ma'am's glasses onto the skeleton; then the skeleton dragged into her chair
    dict(id=8, lines=[10, 11], set=C_, cam=((201.6, -0.4, 1.6), (201.2, 3.0, 1.1), 20),
         actors=[TEACHER_AT_BOARD,
                 dict(who=N, at=(199.45, 3.65), look="move", emotion="smug",
                      poses=[(0, "place_glasses"), ("w10:glasses+0.2", "holding_up_r"), ("w10:skeleton-0.15", "place_glasses"),
                             ("L11", "drag_pull"), ("w11:chair+0.15", "proud")],
                      path=[("w10:glasses+0.2", (199.45, 3.65)), ("w10:skeleton-0.15", (203.75, 2.2)), ("L11", (203.75, 2.2)),
                            ("L11+0.6", (200.6, 2.2)), ("w11:chair-0.25", (197.4, 2.25)), ("w11:chair+0.15", (196.95, 2.5))],
                      turns=[(0, ("dir_to", TEACH_BOARD)), ("w10:glasses+0.25", "move"), ("w10:skeleton-0.15", ("dir", -90)),
                             ("L11", ("dir", 90)), ("w11:chair+0.15", ("dir_to", CHAIR_T))])]),
    # 9 - L12-13 Buzz back in his (turned) seat hiccups again: everything starts moving
    dict(id=9, lines=[12, 13], set=C_, cam=((200.0, -4.4, 1.5), (199.8, 0.2, 0.95), 20),
         actors=[seated(N, "after", "smug", [(0, "sit_innocent"), ("w12:hiccuped-0.12", "sit_hiccup"), ("L13", "sit_innocent")]),
                 seated(MX, "after", "bored"), TEACHER_AT_BOARD] + class_extras("after")),
    # 10 - L14-16 Ma'am turns round: thirty kids staring at the wall, the skeleton in her chair in her glasses
    dict(id=10, lines=[14, 15, 16], set=C_, cam=((199.3, 1.0, 1.5), (197.5, 3.4, 1.05), 22),
         actors=[dict(who=TE, at=TEACH_BOARD, look=("dir", -35), emotion="confused",
                      poses=[(0, "writing_board"), ("w14:turned", "neutral"), ("L15", "stunned"), ("w16:skeleton", "drop_shock")],
                      turns=[(0, ("dir", -35)), ("w14:turned-0.1", ("dir", -35)), ("w14:turned+0.35", ("dir", 180)),
                             ("w16:skeleton", ("dir_to", CHAIR_T))], props=["PROP_Chalk"])]),
    # 11 - L17 the chalk slips out of her fingers (24c drops it)
    dict(id=11, lines=[17], set=C_, cam=((198.15, 2.95, 1.25), (198.55, 4.05, 0.8), 35),
         actors=[dict(who=TE, at=TEACH_BOARD, look=("dir_to", CHAIR_T), emotion="shocked",
                      poses=[(0, "drop_shock")], props=[("PROP_Chalk", None, "w17:dropped")])]),
    # 12 - L18 Max sees the skeleton and screams; the windows shake
    dict(id=12, lines=[18], set=C_, cam=((201.0, -3.0, 1.25), (201.0, -1.1, 1.0), 28),
         actors=[seated(MX, "after", "shocked", [(0, "sit_neutral"), ("w18:screamed-0.1", "sit_scream")]),
                 seated(N, "after", "smug", [(0, "sit_innocent")])] + class_extras("after")),
    # 13 - L19-21 "Who did this?" - thirty kids: "Not me." Twenty-nine of them telling the truth
    dict(id=13, lines=[19, 20, 21], set=C_, cam=((200.4, -4.45, 1.65), (200.0, 0.9, 0.95), 20),
         actors=[dict(who=TE, at=(200.0, 2.35), look="cam", emotion="angry",
                      poses=[(0, "hands_hips"), ("w19:who-0.15", "angry_point"), ("L20", "hands_hips")]),
                 seated(N, "after", "smug", [(0, "sit_innocent"), ("w20:not-0.1", "sit_not_me"), ("L21", "sit_innocent")]),
                 seated(MX, "after", "nervous", [(0, "sit_neutral"), ("w20:not-0.1", "sit_not_me")])]
         + [seated(k, "after", poses=[(0, "sit_neutral"), ("w20:not-0.1", "sit_not_me")]) for k in KIDS]),
    # 14 - L22-24 the bus stop: Max grabs Buzz's lunch - "Thanks, loser."
    dict(id=14, lines=[22, 23, 24], set=B, cam=((102.4, -1.9, 1.45), (100.6, -0.7, 1.0), 24),
         actors=[dict(who=N, at=(100.2, -0.8), look=("cam", 0.0, -25), emotion="happy",
                      poses=[(0, "lunch_hold"), ("w23:grabbed", "shocked"), ("L24", "neutral")],
                      props=[("PROP_LunchN", None, "w23:grabbed")]),
                 dict(who=MX, at=(102.6, 0.4), look="move", emotion="cocky",
                      poses=[(0, "strut"), ("w23:grabbed-0.1", "grabbing_r"), ("w23:lunch", "lunch_hold")],
                      path=[(0, (102.6, 0.4)), ("w23:grabbed-0.1", (100.95, -0.75))],
                      turns=[(0, "move"), ("w23:grabbed-0.1", ("dir_to", (100.2, -0.8))), ("L24", ("cam", 0.0, 20))],
                      props=[("PROP_LunchM", "w23:grabbed", None)])]),
    # 15 - L25-27 Hic (freeze FX #2): Buzz takes his lunch back and eats Max's chocolate
    dict(id=15, lines=[25, 26, 27], set=B, cam=((99.1, -1.7, 1.35), (100.5, -0.75, 1.05), 28),
         actors=[dict(who=N, at=(100.2, -0.8), look=("dir_to", (100.95, -0.75)), emotion="smug",
                      poses=[(0, "hiccup"), ("L25+0.25", "neutral"), ("L26", "grabbing_r"), ("w26:back", "lunch_hold"),
                             ("w27:ate-0.1", "eat")],
                      turns=[(0, "cam"), ("L25+0.3", ("dir_to", (100.95, -0.75))), ("L27", "cam")],
                      props=[("PROP_LunchN", "w26:back", None), ("PROP_Choc", "w27:ate-0.1", None)]),
                 dict(who=MX, at=(100.95, -0.75), look=("cam", 0.0, 20), emotion="cocky", poses=[(0, "lunch_hold")],
                      props=[("PROP_LunchM", None, "L26+0.1")])]),
    # 16 - L28 Buzz lifts frozen Max onto the roof of the bus
    dict(id=16, lines=[28], set=B, cam=((105.8, 2.6, 2.1), (101.0, -2.0, 1.6), 24),
         actors=[dict(who=N, at=(100.6, -1.25), look=("dir", 180), emotion="determined" if "determined" in EM["emotions"] else "smug",
                      poses=[(0, "lift_over")]),
                 dict(who=MX, at=(100.6, -0.65), look=("cam", 0.0, 20), emotion="cocky", poses=[(0, "lunch_hold")],
                      path=[("w28:lifted", (100.6, -0.65, 0.0)), ("w28:max", (100.6, -1.25, 1.35)),
                            ("w28:roof", (101.2, -2.6, ROOF_REL + 0.5)), ("w28:bus", (101.3, -3.35, ROOF_REL))])]),
    # 17 - L29-31 Hic (unfreeze): the bus drives off with Max on top, screaming
    dict(id=17, lines=[29, 30, 31], set=B, cam=((95.5, 0.6, 1.9), (104.0, -3.4, 2.0), 24),
         actors=[dict(who=MX, at=(101.3, -3.35, ROOF_REL), look=("cam", 0.0, 0), emotion="shocked",
                      poses=[(0, "lunch_hold"), ("L29+0.15", "scream")], path=max_on_bus(T("L30"), T("E31") + 1.0)),
                 dict(who=N, at=(100.2, -0.8), look=("dir_to", (104.0, -3.4)), emotion="smug", poses=[(0, "hiccup"), ("L29+0.25", "proud")])]),
    # 18 - L32 "Bro, enjoy the window seat." (Buzz waves after the bus)
    dict(id=18, lines=[32], set=B, cam=((100.2, -2.6, 1.45), (100.2, -0.8, 1.1), 30),
         actors=[dict(who=N, at=(100.2, -0.8), look=("cam", 0.0, -30), emotion="smug", poses=[(0, "waving")]),
                 dict(who=MX, at=(101.3 + bus_dx(T("L32")), -3.35, ROOF_REL), look=("dir", 90), emotion="shocked",
                      poses=[(0, "scream")], path=max_on_bus(T("L32"), T("E32") + 0.5, 4))]),
    # 19 - L33 Coach: "Max, kick it!" - Max lines up behind the ball
    dict(id=19, lines=[33], set=FF, cam=((296.3, -39.2, 1.4), (300.9, -42.3, 0.85), 24),
         actors=[dict(who=CO, at=COACH0, look=("dir_to", MAX_KICK), emotion="angry", poses=[(0, "hands_hips"), ("w33:yelled", "yell")]),
                 dict(who=MX, at=MAX_KICK, look=("dir", 180), emotion="determined" if "determined" in EM["emotions"] else "cocky",
                      poses=[(0, "neutral"), ("w33:kick", "kick_windup")]),
                 dict(who=N, at=(297.9, -41.0), look=("dir_to", BALL), emotion="smug", poses=[(0, "neutral")])]),
    # 20 - L34-35 Hic (freeze FX #3): Buzz swaps the football for a watermelon
    dict(id=20, lines=[34, 35], set=FF, cam=((298.0, -43.9, 0.9), (300.0, -42.1, 0.35), 26),
         actors=[dict(who=N, at=(297.9, -41.0), look="move", emotion="smug",
                      poses=[(0, "hiccup"), ("L34+0.25", "neutral"), ("w35:swapped-0.1", "grabbing_r"), ("w35:football", "holding_r")],
                      path=[("L34+0.3", (297.9, -41.0)), ("w35:swapped-0.1", (299.42, -42.05))],
                      turns=[(0, "cam"), ("L34+0.3", "move"), ("w35:swapped-0.1", ("dir", -90))],
                      props=[("PROP_BallN", "w35:swapped", None)]),
                 dict(who=MX, at=MAX_KICK, look=("dir", 180), emotion="cocky", poses=[(0, "kick_windup")])]),
    # 21 - L36 ... and turns Coach round to face the wrong goal - right in front of the ball
    dict(id=21, lines=[36], set=FF, cam=((303.8, -44.6, 1.55), (300.8, -42.9, 0.85), 24),
         actors=[dict(who=CO, at=COACH0, look=("dir_to", MAX_KICK), emotion="angry", poses=[(0, "yell")],
                      path=[("w36:turned", COACH0), ("w36:wrong", COACH1)],
                      turns=[(0, ("dir_to", MAX_KICK)), ("w36:turned", ("dir_to", MAX_KICK)), ("w36:wrong", ("dir", 0))]),
                 dict(who=N, at=(301.9, -42.1), look=("dir_to", COACH0), emotion="smug",
                      poses=[(0, "turn_push"), ("w36:goal", "proud")],
                      path=[("w36:turned", (301.9, -42.1)), ("w36:wrong", (300.9, -43.0)), ("w36:goal", (301.6, -42.2))],
                      turns=[(0, ("dir_to", COACH0)), ("w36:turned", ("dir_to", COACH0)), ("w36:wrong", ("dir_to", COACH1)),
                             ("w36:goal", "cam")]),
                 dict(who=MX, at=MAX_KICK, look=("dir", 180), emotion="cocky", poses=[(0, "kick_windup")])]),
    # 22 - L37-39 Hic (unfreeze): Max kicks as hard as he can - SPLAT
    dict(id=22, lines=[37, 38, 39], set=FF, cam=((305.2, -42.6, 1.35), (300.2, -42.6, 0.85), 24),
         actors=[dict(who=MX, at=MAX_KICK, look=("dir", 180), emotion="cocky",
                      poses=[(0, "kick_windup"), ("w38:kicked-0.12", "kick"), ("w39:splat", "shocked")]),
                 dict(who=CO, at=COACH1, look=("dir", 0), emotion="angry", poses=[(0, "yell"), ("w39:splat", "dripping")]),
                 dict(who=N, at=(298.0, -41.6), look=("dir_to", COACH1), emotion="smug", poses=[(0, "hiccup"), ("L37+0.25", "proud")])]),
    # 23 - L40-41 Coach red from head to shoes; he blows his whistle and seeds come out
    dict(id=23, lines=[40, 41], set=FF, cam=((300.25, -41.3, 1.5), (300.0, -43.4, 1.15), 30),
         actors=[dict(who=CO, at=COACH1, look="cam", emotion="stunned",
                      poses=[(0, "dripping"), ("w41:blew-0.15", "whistle"), ("w41:seeds+0.3", "dripping")]),
                 dict(who=MX, at=(298.6, -42.2), look=("dir_to", COACH1), emotion="shocked", poses=[(0, "shocked")])]),
    # 24 - L42-44 the mall man to a kid who is only looking: "No refunds."
    dict(id=24, lines=[42, 43, 44], set=ML, cam=((401.9, -4.6, 1.4), (400.2, -1.4, 1.15), 26),
         actors=[dict(who=MM, at=MM_SPOT, look=("cam", 0.0, 15), emotion="bored",
                      poses=[(0, "neutral"), ("w42:no-0.1", "no_refunds"), ("L43", "arms_crossed" if "arms_crossed" in POSES else "hands_hips")]),
                 dict(who="Kid03", at=(400.55, -2.9), look=("dir", 0), emotion="confused", poses=[(0, "browse")]),
                 dict(who=N, at=(398.3, -3.4), look=("dir_to", MM_SPOT), emotion="annoyed", poses=[(0, "neutral")])]),
    # 25 - L45-48 Hic (freeze FX #4): Buzz carries all fifty mannequins into a circle behind him
    dict(id=25, lines=[45, 46, 47, 48], set=ML, cam=((406.5, -6.2, 4.4), (400.0, 1.0, 0.5), 18),
         actors=[dict(who=N, at=(398.3, -3.4), look="move", emotion="excited", poses=[(0, "hiccup"), ("L46", "walk_carry")],
                      path=[("L46", (398.3, -3.4)), ("L46+0.45", (389.5, 6.2)), ("L46+0.95", (396.2, 2.2)), ("L47", (404.4, 6.2)),
                            ("L47+0.45", (402.5, 3.0)), ("L48", (392.0, -6.2)), ("L48+0.6", (397.0, 1.0)), ("E48", (398.0, -3.4))]),
                 dict(who=MM, at=MM_SPOT, look=("cam", 0.0, 15), emotion="bored", poses=[(0, "no_refunds")]),
                 dict(who="Kid03", at=(400.55, -2.9), look=("dir", 0), emotion="confused", poses=[(0, "browse")])]),
    # 26 - L49-51 Hic (unfreeze): he turns round - fifty plastic faces staring at him
    dict(id=26, lines=[49, 50, 51], set=ML, cam=((400.35, -2.7, 1.45), (400.0, 2.4, 0.95), 22),
         actors=[dict(who=MM, at=MM_SPOT, look=("dir", 180), emotion="bored",
                      poses=[(0, "no_refunds"), ("w50:turned", "neutral"), ("L51", "stunned")],
                      turns=[(0, ("dir", 180)), ("w50:turned", ("dir", 180)), ("w50:around", ("dir", 0))])]),
    # 27 - L52 he jumps so high his shoes stay on the floor
    dict(id=27, lines=[52], set=ML, cam=((400.0, 5.8, 2.4), (400.0, -0.9, 1.3), 26),
         actors=[dict(who=MM, at=MM_SPOT, look=("dir", 0), emotion="shocked", poses=[(0, "stunned"), ("w52:jumped-0.1", "jump_high"),
                                                                                       ("w52:floor", "shocked")],
                      path=[("w52:jumped-0.05", (MM_SPOT[0], MM_SPOT[1], 0.0)), ("w52:high", (MM_SPOT[0], MM_SPOT[1], 1.35)),
                            ("w52:stayed", (MM_SPOT[0], MM_SPOT[1], 1.2)), ("w52:floor", (MM_SPOT[0], MM_SPOT[1], 0.0))])]),
    # 28 - L53-54 now: back pressed to the wall, handing refunds to everyone (in his socks)
    dict(id=28, lines=[53, 54], set=ML, cam=((389.6, -2.2, 1.45), (386.6, 0.0, 1.1), 26),
         actors=[dict(who=MM, at=(386.35, 0.0), look=("dir", -90), emotion="nervous",
                      poses=[(0, "back_wall"), ("w54:gives-0.1", "give_cash")], props=[("PROP_Cash", "w54:gives-0.1", None)]),
                 dict(who="Kid03", at=(387.45, -0.15), look=("dir", 90), emotion="happy", poses=[(0, "neutral")]),
                 dict(who="Kid05", at=(388.25, -0.35), look=("dir", 90), emotion="happy", poses=[(0, "neutral")])]),
    # 29 - L55-56 Mom at the door: "Clean your room in ten minutes." Hic (freeze FX #5) as she pulls the door
    dict(id=29, lines=[55, 56], set=LR, cam=((500.7, 0.6, 1.5), (500.1, -3.8, 1.2), 26),
         actors=[dict(who=MO, at=DOOR_IN, look=("dir", 0), emotion="annoyed", poses=[(0, "finger_wag"), ("E55", "door_pull")]),
                 dict(who=N, at=(501.1, -1.9), look=("dir_to", DOOR_IN), emotion="bored", poses=[(0, "neutral"), ("L56", "hiccup")])]),
    # 30 - L57-60 three hours of cleaning in no time; Hic (unfreeze) - Mom finishes pulling the door shut
    dict(id=30, lines=[57, 58, 59, 60], set=LR, cam=((503.4, 3.4, 2.1), (499.6, -1.3, 0.5), 20),
         actors=[dict(who=N, at=(501.1, -1.9), look="move", emotion="excited",
                      poses=[(0, "fold"), ("L60", "hiccup"), ("L60+0.25", "proud")],
                      path=[("L57+0.1", (501.1, -1.9)), ("L57+0.6", (498.0, 2.2)), ("L58", (502.4, 1.6)), ("L58+0.6", (499.0, -1.0)),
                            ("L59", (497.6, -3.0)), ("L59+0.8", (498.4, -3.0)), ("E59", (500.9, -1.6))]),
                 dict(who=MO, at=DOOR_IN, look=("dir", 0), emotion="annoyed", poses=[(0, "door_pull")],
                      path=[("L60+0.05", DOOR_IN), ("L60+0.3", DOOR_OUT)], turns=[(0, ("dir", 0)), ("L60+0.05", ("dir", 0)), ("L60+0.3", ("dir", 180))])]),
    # 31 - L61-64 Mom opens the door one second later; looks at the room, at Buzz; sits down on the floor
    dict(id=31, lines=[61, 62, 63, 64], set=LR, cam=((501.2, 0.8, 1.35), (500.2, -3.6, 0.9), 24),
         actors=[dict(who=MO, at=DOOR_OUT, look=("dir", 0), emotion="neutral",
                      poses=[(0, "door_pull"), ("L62", "stunned"), ("w64:sat", "sit_floor")],
                      path=[("w61:opened", DOOR_OUT), ("w61:door", DOOR_IN), ("L62", (500.05, -3.75)),
                            ("w64:sat", (500.05, -3.75, 0.0)), ("w64:floor", (500.05, -3.75, mom_floor_z()))],
                      turns=[(0, ("dir", 0)), ("L62", ("dir", 25)), ("w63:looked", ("dir_to", (501.1, -1.5)))]),
                 dict(who=N, at=(501.1, -1.5), look=("dir_to", (500.05, -3.75)), emotion="smug", poses=[(0, "innocent")])]),
    # 32 - L65-68 dinner; Buzz hiccups - everyone freezes (FX #6); Mom's spoon halfway; the clock stops
    dict(id=32, lines=[65, 66, 67, 68], set=K, cam=((-1.15, -0.35, 1.5), (-2.4, -1.8, 0.95), 24),
         actors=[din(N, SEAT_N, 0, [(0, "sit_neutral"), ("w65:hiccuped-0.12", "sit_hiccup"), ("w65:hiccuped+0.4", "sit_look_around")], "neutral"),
                 din(MO, SEAT_MO, 0, [(0, "sit_spoon_up")], "happy", props=["PROP_Spoon"]),
                 din(G, SEAT_G, 180, [(0, "sit_neutral")], "happy")]),
    # 33 - L69-71 he reaches for the last cookie - a cold hand grabs his wrist
    dict(id=33, lines=[69, 70, 71], set=K, cam=((-1.55, -1.15, 1.3), (-2.2, -1.85, 0.95), 28),
         actors=[din(N, SEAT_N, 0, [(0, "sit_neutral"), ("w69:reached-0.1", "sit_reach_table"), ("w70:hand+0.1", "sit_shocked")], "smug"),
                 din(MO, SEAT_MO, 0, [(0, "sit_spoon_up")], "happy", props=["PROP_Spoon"]),
                 din(G, SEAT_G, 180, [(0, "sit_neutral"), ("w70:hand-0.12", "sit_grab_wrist")], "blank", nofreeze=True)]),
    # 34 - L72-75 he looks up: Grandma looking right at him; only her eyes move
    dict(id=34, lines=[72, 73, 74, 75], set=K, cam=((-2.45, -2.75, 1.3), (-2.09, -1.39, 1.05), 40),
         actors=[din(N, SEAT_N, 0, [(0, "sit_shocked")], "shocked"),
                 din(MO, SEAT_MO, 0, [(0, "sit_spoon_up")], "happy", props=["PROP_Spoon"]),
                 din(G, SEAT_G, 180, [(0, "sit_grab_wrist")], "blank", nofreeze=True, still=True)]),
    # 35 - L76-78 she smiles: "I hiccup too, sweetie." - and takes the cookie
    dict(id=35, lines=[76, 77, 78], set=K, cam=((-1.5, -1.0, 1.3), (-2.09, -1.5, 1.0), 30),
         actors=[din(G, SEAT_G, 180, [(0, "sit_grab_wrist"), ("w78:took-0.15", "sit_reach_table"), ("w78:cookie+0.1", "sit_hold_cookie")],
                     "smug", nofreeze=True, props=[("PROP_CookieG", "w78:cookie", None)]),
                 din(N, SEAT_N, 0, [(0, "sit_shocked")], "stunned"),
                 din(MO, SEAT_MO, 0, [(0, "sit_spoon_up")], "happy", props=["PROP_Spoon"])]),
    # 36 - L79-83 Hic (Grandma's - unfreeze); she's chewing; Mom: "Where did the last cookie go?"; Grandma winks
    dict(id=36, lines=[79, 80, 81, 82, 83], set=K, cam=((-1.15, -0.35, 1.5), (-2.4, -1.8, 0.95), 24),
         actors=[din(G, SEAT_G, 180, [(0, "sit_hiccup"), ("L79+0.3", "sit_hold_cookie"), ("w81:chewing-0.2", "sit_chew")], "happy",
                     nofreeze=True, props=[("PROP_CookieG", None, "w81:chewing")]),
                 din(MO, SEAT_MO, 0, [(0, "sit_spoon_up"), ("L82", "sit_confused_palm")], "confused",
                     props=[("PROP_Spoon", None, "L82")]),
                 din(N, SEAT_N, 0, [(0, "sit_neutral")], "stunned")]),
    # 37 - L84 Grandma's cookie jar - never empty
    dict(id=37, lines=[84], set=K, cam=((-0.1, -2.35, 1.35), (-0.1, -1.3, 1.12), 35), actors=[]),
    # 38 - L85 ... and why his homework is always done when he wakes up
    dict(id=38, lines=[85], set=LR, cam=((503.0, -1.2, 1.15), (501.0, 1.0, 0.75), 24),
         actors=[dict(who=N, at=(497.9, 2.95, seat_lift(N, 0.47)), look=("dir_to", (503.5, -0.35)), emotion="realize",
                      poses=[(0, "sit_neutral")])]),
]
for sh in SHOTS:
    for a in sh["actors"]:
        if a.get("emotion") not in EM["emotions"]:
            a["emotion"] = "neutral"

# Shot frame ranges: a shot starts with its first line (shot 1 at frame 1), ends before the next.
for i, sh in enumerate(SHOTS):
    sh["f0"] = 1 if sh["id"] == 1 else LT[sh["lines"][0]]["f_start"]
for i, sh in enumerate(SHOTS):
    nxt_line = sh["lines"][-1] + 1
    sh["f1"] = (SHOTS[i + 1]["f0"] - 1) if i + 1 < len(SHOTS) else F_LAST
SHOTS = [sh for sh in SHOTS if sh["f0"] <= LAST_FRAME]
SHOTS[-1]["f1"] = min(SHOTS[-1]["f1"], LAST_FRAME)
CUTS = [sh["f0"] for sh in SHOTS[1:]]
FREEZE_F = [(F(T(a)), F(T(b)), s, ex) for a, b, s, ex in FREEZES]
scene["desk_turns"] = json.dumps({f"{x:.1f},{r:.2f}": F(t) for (x, r), t in DESK_TURN.items()})
scene["seat_of"] = json.dumps({k: list(v) for k, v in SEAT_OF.items()})
scene["freezes"] = json.dumps([(a, b, s) for a, b, s, ex in FREEZE_F])


def frozen_at(name, sh, f, a):
    if a.get("nofreeze"):
        return None
    for fa, fb, s, ex in FREEZE_F:
        if s == sh["set"] and name not in ex and fa <= f < fb:
            return fa
    return None


# ------------------------------------------------------------------ props
def copy_prop(col, src_name, prop_name, scale, only=None):
    """A hand prop: a copy (shared meshes) of a set piece's parts, under one root empty, hidden until keyed."""
    src = bpy.data.objects[src_name]
    root = bpy.data.objects.new(prop_name, None); col.objects.link(root)
    root.empty_display_size = 0.15
    inv = src.matrix_world.inverted()
    for ch in src.children_recursive:
        c = ch.copy(); c.name = prop_name + "_" + ch.name.replace("V4_", "")
        col.objects.link(c)
        c.animation_data_clear()
        c.parent = root
        c.matrix_parent_inverse = Matrix.Identity(4)
        c.matrix_basis = inv @ ch.matrix_world
    root.scale = (scale, scale, scale)
    root["prop_scale"] = scale
    for o in [root] + list(root.children):
        o.hide_render = False; o.hide_viewport = False
    return root


def build_props():
    col = bpy.data.collections.get("PROPS") or bpy.data.collections.new("PROPS")
    if col.name not in scene.collection.children:
        scene.collection.children.link(col)
    for o in list(col.all_objects):
        bpy.data.objects.remove(o, do_unlink=True)
    copy_prop(col, "V4_Chalk", "PROP_Chalk", 1.0)               # Ma'am's chalk (shots 1-11)
    copy_prop(col, "V4_LunchBox", "PROP_LunchN", 1.0)           # Buzz's lunch (shots 14-15)
    copy_prop(col, "V4_LunchBox", "PROP_LunchM", 1.0)           # ... in Max's hand
    copy_prop(col, "V4_ChocolateBar", "PROP_Choc", 1.0)         # Max's chocolate (shot 15)
    copy_prop(col, "AST_Foo_ball", "PROP_BallN", 1.0)           # the football Buzz takes away (shot 20)
    copy_prop(col, "V4_RefundCash", "PROP_Cash", 1.0)           # refunds (shot 28)
    copy_prop(col, "V4_Spoon", "PROP_Spoon", 1.0)               # Mom's spoon (shots 32-36)
    copy_prop(col, "V4_Cookie", "PROP_CookieG", 1.0)            # the last cookie in Grandma's hand (shots 35-36)
    return col


# ------------------------------------------------------------------ helpers
def fcurves_of(action):
    if action is None:
        return []
    if hasattr(action, "layers") and len(action.layers):
        out = []
        for layer in action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out += list(cb.fcurves)
        return out
    return list(action.fcurves)


def clear_anim(idb):
    ad = idb.animation_data
    if ad and ad.action:
        a = ad.action
        ad.action = None
        if a.users == 0:
            bpy.data.actions.remove(a)


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def pose_at(poses, f, blend=5):
    """(pose name now, rotation dict blended from the previous pose)."""
    keyed = [(F(T(t)) if t != 0 else -10 ** 6, name) for t, name in poses]
    cur = 0
    for k, (fk, _) in enumerate(keyed):
        if f >= fk:
            cur = k
    name = keyed[cur][1]
    vals = {b: Vector(v) for b, v in POSES[name].items()}
    if cur > 0 and f - keyed[cur][0] < blend:
        w = smooth((f - keyed[cur][0]) / blend)
        prev = {b: Vector(v) for b, v in POSES[keyed[cur - 1][1]].items()}
        bones = set(vals) | set(prev)
        vals = {b: prev.get(b, Vector()) * (1 - w) + vals.get(b, Vector()) * w for b in bones}
    return name, vals


# ------------------------------------------------------------------ reset the cast, props, FX
props_col = build_props()
PARK = {n: (2000.0 + 12 * i, 2000.0, 0.0) for i, n in enumerate(CAST)}   # main cast + classmates
for i, name in enumerate(CAST):
    rig = bpy.data.objects[f"RIG_{name}"]
    clear_anim(rig)
    rig.location = PARK[name]
    rig.rotation_euler = (0, 0, 0)
    for pb in rig.pose.bones:
        pb.rotation_mode = "XYZ"; pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0)
bpy.context.view_layer.update()

# ONE camera for the whole short: the Dolly Camera Rig (animated by 33_dolly_camera.py).
for o in [o for o in bpy.data.objects if o.type == "CAMERA" and o.name != "Dolly_Camera"]:
    cd = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if cd.users == 0:
        bpy.data.cameras.remove(cd)
_BUILD = bpy.path.abspath("//build.json")
FRAMING = json.load(open(_BUILD, encoding="utf-8"))["shots"] if os.path.exists(_BUILD) else {}
scene["shot_blocking"] = json.dumps({str(sh["id"]): [list(sh["cam"][0]), list(sh["cam"][1]), sh["cam"][2]] for sh in SHOTS})
scene["line_subjects"] = json.dumps({str(k): v for k, v in LINE_SUBJECTS.items()})
scene["frame_extra"] = json.dumps({str(sh["id"]): sh.get("frame_extra", []) for sh in SHOTS})
scene["shot_angles"] = json.dumps({str(sh["id"]): list(sh["cam_az"]) for sh in SHOTS if sh.get("cam_az")})
scene["cam_fixed"] = json.dumps([sh["id"] for sh in SHOTS if sh.get("fixed")])      # hand-placed cameras (sky / close-ups)
scene.timeline_markers.clear()


def shot_view(sh):
    """(camera position, aim, lens) of a shot: the searched framing if there is one, else the blocking."""
    fr = FRAMING.get(f"SH{sh['id']:02d}")
    if fr and fr.get("status") == "ok":
        return tuple(fr["camera_end"]), tuple(fr["aim"]), fr["lens_mm"]
    return sh["cam"]


def leg_min_z(name):
    return min((o.matrix_world @ Vector(c)).z for o in (bpy.data.objects[f"{name}_RightLeg"], bpy.data.objects[f"{name}_LeftLeg"])
               for c in o.bound_box)


qa_paths = []
for sh in SHOTS:
    f0, f1, setn = sh["f0"], sh["f1"], sh["set"]
    ground = GROUND[setn]
    (cp, ct, lens) = shot_view(sh)
    scene.timeline_markers.new(f"SH{sh['id']:02d}", frame=f0)      # shot boundary (no camera binding)
    acts = {a["who"]: a for a in sh["actors"]}
    start = {a["who"]: Vector((a["at"][0], a["at"][1], ground + (a["at"][2] if len(a["at"]) > 2 else 0.0))) for a in sh["actors"]}
    for name in CAST:
        rig = bpy.data.objects[f"RIG_{name}"]
        if name not in acts:                                       # off-stage
            rig.location = PARK[name]; rig.rotation_euler = (0, 0, 0)
            for f in (f0, f1):
                rig.keyframe_insert("location", frame=f); rig.keyframe_insert("rotation_euler", frame=f)
            continue
        a = acts[name]
        pts = [(f0, start[name])]
        for t, p in a.get("path", []):
            pts.append((max(f0, min(f1, F(T(t)))), Vector((p[0], p[1], ground + (p[2] if len(p) > 2 else 0.0)))))
        pts.append((f1, pts[-1][1]))
        pts = sorted({f: v for f, v in pts}.items())

        def pos_at(f):
            prev = pts[0]
            for ff, v in pts:
                if ff >= f:
                    if ff == prev[0]:
                        return v
                    u = (f - prev[0]) / (ff - prev[0])
                    return prev[1].lerp(v, u)
                prev = (ff, v)
            return pts[-1][1]

        def facing(spec, p, f):
            to_cam = (Vector(cp) - p).to_2d().normalized()
            if spec == "cam":
                return to_cam
            if spec == "move":
                nxt = next(((ff, v) for ff, v in pts if ff > f), None)
                if nxt is None or (nxt[1] - p).to_2d().length < 0.05:
                    return to_cam
                return (nxt[1] - p).to_2d().normalized()
            if spec[0] == "cam":
                return Matrix.Rotation(math.radians(spec[2]), 2) @ to_cam
            if spec[0] == "dir":                                     # fixed heading (0 = +Y)
                return Vector((-math.sin(math.radians(spec[1])), math.cos(math.radians(spec[1]))))
            if spec[0] == "dir_to":                                  # towards a fixed point
                return (Vector(spec[1]) - p.to_2d()).normalized() if (Vector(spec[1]) - p.to_2d()).length > 0.05 else to_cam
            to_t = (start[spec[0]] - p).to_2d().normalized()           # (actor, weight): between camera and actor
            return (to_cam * (1 - spec[1]) + to_t * spec[1]).normalized()

        # rotation keys: explicit turns, else face per path point
        turns = [(max(f0, min(f1, F(T(t)) if t != 0 else f0)), spec) for t, spec in a["turns"]] if a.get("turns") else \
            [(f, a["look"]) for f, _ in pts]
        pitch = {max(f0, min(f1, F(T(t)) if t != 0 else f0)): v for t, v in a.get("pitch", [])}
        rot_frames = sorted(set([f for f, _ in turns] + list(pitch) + [f0, f1]))

        def turn_spec(f):
            cur = turns[0][1]
            for ff, s in turns:
                if ff <= f:
                    cur = s
            return cur

        def pitch_at(f):
            if not pitch:
                return 0.0
            ks = sorted(pitch.items())
            if f <= ks[0][0]:
                return ks[0][1]
            for (fa, va), (fb, vb) in zip(ks, ks[1:]):
                if fa <= f <= fb:
                    return va + (vb - va) * smooth((f - fa) / max(1, fb - fa))
            return ks[-1][1]

        prev_yaw = None
        for f in rot_frames:
            p = pos_at(f)
            fv = facing(turn_spec(f), p, f)
            yaw = math.atan2(-fv[0], fv[1])                          # rig faces +Y
            if prev_yaw is not None:                                 # turn the short way round
                yaw = prev_yaw + ((yaw - prev_yaw + math.pi) % (2 * math.pi) - math.pi)
            rig.rotation_euler = (math.radians(pitch_at(f)), 0, yaw)
            rig.keyframe_insert("rotation_euler", frame=f)
            prev_yaw = yaw
        for f, p in pts:
            rig.location = p
            rig.keyframe_insert("location", frame=f)
            qa_paths.append((sh["id"], name, f, p.copy(), False))
        # pose + idle (every 3 frames, every 2 while moving)
        seed = CAST.index(name) * 1.0 + 0.37 * sh["id"]
        moving = any(n in MOVING_POSES for _, n in a["poses"]) or len(pts) > 2
        step = 2 if moving else 3
        key_frames = sorted(set(list(range(f0, f1 + 1, step)) + [f1]))
        # gait from the distance actually travelled (no foot sliding): sample the keyed root path
        _lf = sorted([fc for fc in fcurves_of(rig.animation_data.action) if fc.data_path == "location"], key=lambda c: c.array_index)
        _root = lambda ff: Vector([c.evaluate(ff) for c in _lf])
        dist, speed, on_floor = {}, {}, {}
        acc, prevp = 0.0, _root(f0)
        for ff in range(f0, f1 + 2):
            pnow = _root(ff)
            acc += (pnow - prevp).to_2d().length
            dist[ff] = acc
            speed[ff] = (_root(ff + 1) - _root(ff - 1)).to_2d().length * FPS / 2
            on_floor[ff] = abs(_root(ff + 1).z - _root(ff - 1).z) < 0.02
            prevp = pnow
        STRIDE = 0.78 * rig.matrix_world.to_scale().x / 0.2565          # metres per full walk cycle (scaled rigs)
        fz_cache = {}
        fz_frames = sorted({fz for fz in (frozen_at(name, sh, ff, a) for ff in key_frames) if fz})
        for fz in fz_frames:                                       # extra keys exactly at the freeze start/end
            key_frames = sorted(set(key_frames + [max(f0, fz)]))
        for f in key_frames:
            fz = frozen_at(name, sh, f, a)
            if fz is not None:                                     # FROZEN: the exact pose of the freeze moment, nothing moves
                if fz not in fz_cache:
                    tf = max(f0, fz)
                    pn, vv = pose_at(a["poses"], tf)
                    idl = idle_offsets((fz - 1) / FPS, CAST.index(name) * 1.0, "neutral" if pn in MOVING_POSES else pn)
                    fz_cache[fz] = {b: vv.get(b, Vector()) + Vector(idl.get(b, (0, 0, 0))) for b in POSE_BONES}
                for b in POSE_BONES:
                    v = Vector(fz_cache[fz][b])
                    if b.startswith("Lowerleg"):
                        v.x = min(v.x, 0.0)
                    if b.startswith("Lowerarm"):
                        v.x = max(v.x, 0.0)
                    pb = rig.pose.bones[b]
                    pb.rotation_euler = tuple(math.radians(c) for c in v)
                    pb.keyframe_insert("rotation_euler", frame=f)
                continue
            pname, vals = pose_at(a["poses"], f)
            walking = on_floor.get(f, True) and speed.get(f, 0.0) > 0.12
            idle = {} if a.get("still") else idle_offsets((f - 1) / FPS, seed, "neutral" if pname in MOVING_POSES else pname)
            gait = {}
            if walking or pname in MOVING_POSES:
                w = max(0.0, min(1.0, speed.get(f, 0.0) / 0.45)) if on_floor.get(f, True) else 0.0
                ph = 2 * math.pi * dist.get(f, 0.0) / STRIDE
                big = 1.15 if pname == "strut" else 1.0
                gait = {"Upperleg.R": (26 * big * w * math.sin(ph), 0, 0), "Upperleg.L": (-26 * big * w * math.sin(ph), 0, 0),
                        "Lowerleg.R": (-22 * w * (0.5 + 0.5 * math.sin(ph + 1.3)), 0, 0),
                        "Lowerleg.L": (-22 * w * (0.5 + 0.5 * math.sin(ph + 1.3 + math.pi)), 0, 0),
                        "Upperarm.R": (-20 * big * w * math.sin(ph), 0, 0), "Upperarm.L": (20 * big * w * math.sin(ph), 0, 0)}
            for b in POSE_BONES:
                v = vals.get(b, Vector((0, 0, 0))) + Vector(idle.get(b, (0, 0, 0))) + Vector(gait.get(b, (0, 0, 0)))
                if b.startswith("Lowerleg"):
                    v.x = min(v.x, 0.0)          # lower legs bend on -X only
                if b.startswith("Lowerarm"):
                    v.x = max(v.x, 0.0)          # lower arms bend on +X only
                pb = rig.pose.bones[b]
                pb.rotation_euler = tuple(math.radians(c) for c in v)
                pb.keyframe_insert("rotation_euler", frame=f)
        # feet on the ground: lower the root wherever a bent-leg pose would lift the feet (on-ground frames only)
        if a.get("ground_lock"):
            locfc = [fc for fc in fcurves_of(rig.animation_data.action) if fc.data_path == "location"]
            locfc = sorted(locfc, key=lambda fc: fc.array_index)
            fixes = []
            for f in key_frames:
                z_path = locfc[2].evaluate(f)
                if z_path - ground > 0.02:
                    continue
                scene.frame_set(f)
                dz = leg_min_z(name) - ground
                if abs(dz) > 0.004:
                    fixes.append((f, Vector((locfc[0].evaluate(f), locfc[1].evaluate(f), z_path - dz))))
            for f, p in fixes:
                rig.location = p; rig.keyframe_insert("location", frame=f)
        # starting expression (55_faces_lipsync keys the whole face performance)
        emo = a.get("emotion", rig.get("face_default_emotion", "neutral"))
        rig["face"] = EM["emotions"][emo][0]; rig.keyframe_insert('["face"]', frame=f0)
        rig["mouth"] = EM["mouths"][EM["rest_mouth"][emo]]; rig.keyframe_insert('["mouth"]', frame=f0)
    for a in sh["actors"]:
        for pr in a.get("props", []):
            pname, t_on, t_off = (pr, None, None) if isinstance(pr, str) else pr
            on = F(T(t_on)) if t_on else f0
            off = F(T(t_off)) if t_off else f1 + 1
            a["_prop_on"] = a.get("_prop_on", []) + [(pname, on, off)]

# Prop visibility = ROOT SCALE keys (base <-> 0, CONSTANT): children inherit it in viewport, playblast and render.
windows = {}
for sh in SHOTS:
    for a in sh["actors"]:
        for pname, on, off in a.get("_prop_on", []):
            windows.setdefault(pname, []).append((on, off, a["who"]))
for root in [o for o in props_col.objects if o.name.startswith("PROP_") and o.name.count("_") == 1]:
    base = root.get("prop_scale", 1.0)
    for o in [root] + list(root.children_recursive):
        o.hide_render = False; o.hide_viewport = False
    root.scale = (0, 0, 0); root.keyframe_insert("scale", frame=1)
    for on, off, _ in windows.get(root.name, []):
        root.scale = (base,) * 3; root.keyframe_insert("scale", frame=on)
        root.scale = (0, 0, 0); root.keyframe_insert("scale", frame=off)
    for fc in fcurves_of(root.animation_data.action if root.animation_data else None):
        for kp in fc.keyframe_points:
            kp.interpolation = "CONSTANT"

# Parent each prop to its holder's right hand, placed on the first frame it shows
for pname, wins in windows.items():
    on, off, who = wins[0]
    rig = bpy.data.objects[f"RIG_{who}"]
    scene.frame_set(on)
    bpy.context.view_layer.update()
    pb = rig.pose.bones["Hand.R"]
    tail = rig.matrix_world @ pb.tail
    tl = rig.matrix_world @ rig.pose.bones["Hand.L"].tail
    root = bpy.data.objects[pname]
    sh = next(s for s in SHOTS if s["f0"] <= on <= s["f1"])
    to_cam = (Vector(shot_view(sh)[0]) - tail); to_cam.z = 0; to_cam.normalize()
    if pname in ("PROP_LunchN", "PROP_LunchM"):       # held by the handle, upright
        rot = (-to_cam).to_track_quat("Y", "Z").to_matrix().to_4x4()
        mw = Matrix.Translation(tail + Vector((0, 0, -0.2))) @ rot @ Matrix.Scale(root.get("prop_scale", 1.0), 4)
    else:                                             # upright in the fist, facing the camera
        rot = (-to_cam).to_track_quat("Y", "Z").to_matrix().to_4x4()
        mw = Matrix.Translation(tail + Vector((0, 0, 0.02))) @ rot @ Matrix.Scale(root.get("prop_scale", 1.0), 4)
    root.parent = rig
    root.parent_type = "BONE"
    root.parent_bone = "Hand.R"
    root.matrix_parent_inverse = Matrix.Identity(4)
    bpy.context.view_layer.update()
    root.matrix_world = mw

# CONSTANT on the last key before every cut (and on all face / mouth / visibility keys)
touched = 0
for idb in [bpy.data.objects[f"RIG_{n}"] for n in CAST] + list(props_col.objects):
    ad = idb.animation_data
    for fc in fcurves_of(ad.action if ad else None):
        kps = fc.keyframe_points
        if fc.data_path in ('["face"]', '["mouth"]', "hide_render"):
            for k in kps:
                k.interpolation = "CONSTANT"
            continue
        for c in CUTS:
            before = [k for k in kps if k.co.x < c]
            if before:
                before[-1].interpolation = "CONSTANT"; touched += 1
scene.frame_start, scene.frame_end = 1, SHOTS[-1]["f1"]

# ------------------------------------------------------------------ QA
qa = []
_qcd = bpy.data.cameras.new("QA_TMP_CAM"); _qcd.clip_start = 0.05; _qcd.sensor_fit = "AUTO"; _qcd.sensor_width = 36
_qcam = bpy.data.objects.new("QA_TMP_CAM", _qcd); scene.collection.objects.link(_qcam)
for sh in SHOTS:
    _cp, _ct, _lens = shot_view(sh)
    _qcam.location = _cp; _qcd.lens = _lens
    _qcam.rotation_euler = (Vector(_ct) - Vector(_cp)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    cam = _qcam
    names = [a["who"] for a in sh["actors"]]
    for label, fm in (("start", sh["f0"] + 1), ("mid", (sh["f0"] + sh["f1"]) // 2), ("end", sh["f1"] - 1)):
        scene.frame_set(fm)
        dg = bpy.context.evaluated_depsgraph_get()
        for a in sh["actors"]:
            rig = bpy.data.objects[f"RIG_{a['who']}"]
            head = bpy.data.objects[f"{a['who']}_Head"]
            hc = head.matrix_world @ (sum((Vector(c) for c in head.bound_box), Vector()) / 8)
            feet = rig.matrix_world.translation
            v1 = world_to_camera_view(scene, cam, hc); v2 = world_to_camera_view(scene, cam, feet)
            inframe = all(0.03 < v.x < 0.97 and 0.02 < v.y < 0.98 and v.z > 0 for v in (v1, v2))
            fwd = -((rig.matrix_world.to_3x3() @ rig.pose.bones["Head"].matrix.to_3x3()) @ Vector((0, 0, 1)))
            fwd = fwd.to_2d().normalized()
            tc = (cam.matrix_world.translation - hc).to_2d().normalized()
            facing_deg = math.degrees(fwd.angle(tc))
            moving = len(a.get("path", [])) > 0
            torso = bpy.data.objects[f"{a['who']}_Torso"]
            tcn = torso.matrix_world @ (sum((Vector(c) for c in torso.bound_box), Vector()) / 8)
            clear_view, blocker = True, None
            for target in (hc, tcn):
                d = (target - cam.matrix_world.translation)
                hit, loc, nrm, idx, obj, mx = scene.ray_cast(dg, cam.matrix_world.translation, d.normalized(), distance=d.length + 0.3)
                own = obj is not None and (obj.name.startswith(a["who"] + "_") or f"RIG_{a['who']}" in
                                           [pp.name for pp in (obj.parent, obj.parent.parent if obj.parent else None,
                                                               obj.parent.parent.parent if obj.parent and obj.parent.parent else None) if pp])
                if hit and not own and not obj.name.startswith(("PROP_", "PFX_")):
                    clear_view, blocker = False, obj.name
                    break
            free = True if feet.z - GROUND[sh["set"]] > 0.05 else is_free(sh["set"], feet.x, feet.y)
            near = [b for b in names if b != a["who"] and
                    (bpy.data.objects[f"RIG_{b}"].matrix_world.translation - feet).to_2d().length < 0.7]
            cam_dist = (cam.matrix_world.translation - feet).to_2d().length
            ok = inframe and (facing_deg < (60 if moving else 40)) and clear_view and free and not near and cam_dist >= 1.3
            if not ok:
                qa.append({"shot": sh["id"], "at": label, "frame": fm, "who": a["who"], "in_frame": inframe,
                           "head_xy": (round(v1.x, 2), round(v1.y, 2)), "feet_xy": (round(v2.x, 2), round(v2.y, 2)),
                           "face_angle": round(facing_deg, 1), "blocked_by": blocker, "free_floor": free,
                           "too_close": near, "cam_dist": round(cam_dist, 2)})
path_bad = [(sid, n, f, (round(p.x, 2), round(p.y, 2))) for sid, n, f, p, seat in qa_paths
            if p.z < 0.3 and not is_free(next(s for s in SHOTS if s["id"] == sid)["set"], p.x, p.y)]
subject_bad = []
for sh in SHOTS:
    names = {a["who"] for a in sh["actors"]}
    for ln in sh["lines"]:
        miss = [n for n in LINE_SUBJECTS.get(ln, []) if n not in names]
        if miss:
            subject_bad.append({"line": ln, "shot": sh["id"], "missing": miss})
scene.frame_set(1)
bpy.data.objects.remove(_qcam, do_unlink=True); bpy.data.cameras.remove(_qcd)
scene.camera = bpy.data.objects["Dolly_Camera"]
scene["shot_exits"] = json.dumps({str(sh["id"]): {a["who"]: F(T(a["path"][0][0])) - 4 for a in sh["actors"] if a.get("exits")}
                                  for sh in SHOTS if any(a.get("exits") for a in sh["actors"])})
bpy.ops.wm.save_mainfile()
result = {"shots": [(s["id"], s["f0"], s["f1"]) for s in SHOTS], "cuts": CUTS, "constant_keys": touched,
          "qa_problems": qa, "path_problems": path_bad, "subject_problems": subject_bad}
