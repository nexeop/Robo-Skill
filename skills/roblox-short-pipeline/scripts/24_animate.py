"""Animation step 3 (Video 5, "I jumped inside a volcano"): block, pose and key every shot (Video 4 engine).

Timing: 03_audio/line_times.json (hiccups from 18b_find_hics) + narration_words.json, 30 fps, via v4_timing.py.
Per shot: only its characters are on set (everyone else is parked far away), library poses + an idle layer,
a starting expression (55_faces_lipsync keys the face performance), hand props, paths, turns.
FREEZES: inside a set's freeze window every actor except the exempt ones holds the exact pose it had when the
world froze - no idle, no gait (the root can still be moved by the Narrator: Max lifted, Coach turned).
Story objects (desks, skeleton, glasses, fan, chalk, bus, ball/watermelon, mannequins, shoes, door, mess/clean,
clocks, cookie) are keyed by 24c_v4_story.py after this. Shots are timeline markers SH##.
Prop visibility = root scale keys (CONSTANT), never hide flags (character-animation skill).
"""
# BUILD_TAG = v5-24-i
import json
import math
import os
import random
import re

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Euler, Matrix, Vector

ROOT = r"D:\Nexe\Roblox Video 5"
S = ROOT + r"\08_short\scripts"
exec(open(os.path.join(S, "21_pose_lib.py"), encoding="utf-8").read())
exec(open(os.path.join(S, "21b_v4_poses.py"), encoding="utf-8").read())
exec(open(os.path.join(S, "21b_v5_poses.py"), encoding="utf-8").read())
exec(open(os.path.join(S, "floor_map.py"), encoding="utf-8").read())
_is_free_map = is_free


def is_free(name, x, y):
    try:
        return _is_free_map(name, x, y)
    except Exception:          # no floor map for this set
        return True
exec(open(os.path.join(S, "v4_timing.py"), encoding="utf-8").read())

scene = bpy.context.scene
scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
scene.render.fps, scene.render.fps_base = FPS, 1.0
LAST_FRAME = globals().get("LAST_FRAME", F_LAST)
EM = json.load(open(ROOT + r"\08_short\tex\expr_map.json", encoding="utf-8"))
MAIN = ["Narrator", "Max", "Mom"]
KIDS = []
CAST = MAIN + KIDS
# QA (70): StyleV2 shoes reach 4 cm below the leg bottom -> every set lifts its actors 4 cm
GROUND = {"VolcanoTop": 0.04, "LavaSea": 0.04, "CaveEntrance": 0.04, "SinkingRocks": 0.04, "PearlChamber": 0.04, "Backyard": 0.04}
MOVING_POSES = {"running", "walking", "walk_carry", "flying", "strut"}
N, MX, MO = "Narrator", "Max", "Mom"
VT, LS, CE, SR, PC, BY = "VolcanoTop", "LavaSea", "CaveEntrance", "SinkingRocks", "PearlChamber", "Backyard"
VX = -1000.0                                   # VolcanoTop slot (outdoor sets sit far from the indoor ones)

LINE_SUBJECTS = {1: [N], 2: [N], 3: [N], 4: [N], 5: [N, MX], 6: [MX], 7: [N, MX], 8: [MX], 9: [N, MX], 10: [MX],
                 11: [N, MX], 12: [N, MX], 13: [MX], 14: [MX, N], 15: [N, MX], 16: [N], 17: [MX], 18: [N, MX],
                 19: [MX, N], 20: [N, MX], 21: [N, MX], 22: [MO, N], 23: [N], 24: [N, MX]}
FREEZES = []                                   # no time-stop in this story

ROCKS = [(298.8, -9.0), (301.2, -6.0), (299.0, -3.0), (301.3, 0.0), (298.8, 3.0), (301.0, 6.0), (299.6, 9.5)]
ROCK_Z, LEDGE_Z, TRAMP_Z = 1.1, 1.2, 0.88
PEARL = (400.0, 4.0, 3.25)


def hops(start, pts, t0, t1, z=ROCK_Z, h=0.55):
    """Hop path over stepping stones: an arc (mid point h above) between every pair, landing on each stone."""
    t0, t1 = T(t0), T(t1)
    out, prev, dt = [], start, (t1 - t0) / len(pts)
    for i, p in enumerate(pts):
        ta, tb = t0 + dt * i, t0 + dt * (i + 1)
        out.append((ta, (prev[0], prev[1], prev[2] if len(prev) > 2 else z)))
        out.append(((ta + tb) / 2, ((prev[0] + p[0]) / 2, (prev[1] + p[1]) / 2, z + h)))
        out.append((tb - 0.02, (p[0], p[1], z)))
        prev = (p[0], p[1], z)
    return out


SHOTS = [
    # 1 - L1 on the rim of the volcano: faces us, then turns and jumps in
    dict(id=1, lines=[1], set=VT, cam=((VX + 5.2, -4.6, 32.6), (VX - 0.2, -7.4, 31.2), 24),
         actors=[dict(who=N, at=(VX, -8.3, 30.6), look="cam", emotion="excited",
                      poses=[(0, "hero"), ("w1:jumped-0.25", "crouch"), ("w1:jumped", "jump_high"), ("w1:volcano", "falling")],
                      path=[("w1:jumped", (VX, -8.3, 30.6)), ("w1:volcano", (VX, -6.4, 32.3)), ("E1", (VX, -4.2, 31.2))],
                      turns=[(0, "cam"), ("w1:jumped-0.3", ("dir", 0))], nogait=True)]),
    # 2 - L2 fifty feet down into the lava: giant splash
    dict(id=2, lines=[2], set=VT, cam=((VX + 4.0, -5.5, 34.5), (VX, -1.5, 21.0), 20),
         actors=[dict(who=N, at=(VX, -3.4, 30.2), look="cam", emotion="shocked",
                      poses=[(0, "falling")],
                      path=[("w2:fell", (VX, -3.0, 29.0)), ("w2:splash", (VX, -0.6, 15.7)), ("w2:splash+0.35", (VX, -0.6, 13.6))],
                      turns=[(0, "cam")], nogait=True)]),
    # 3 - L3 inside the lava: done for... warm like a bath... starts swimming
    dict(id=3, lines=[3], set=LS, cam=((101.7, -9.6, 6.4), (100.0, -5.7, 5.8), 30),
         actors=[dict(who=N, at=(100.0, -6.0, 5.5), look="cam", emotion="worried",
                      poses=[(0, "tread"), ("w3:warm", "relax_float"), ("w3:swimming-0.15", "swim")],
                      path=[("w3:swimming", (100.0, -6.0, 5.5)), ("E3", (100.0, -4.8, 5.5))],
                      turns=[(0, "cam"), ("w3:swimming-0.2", ("dir", 0))],
                      pitch=[(0, 0), ("w3:swimming-0.2", 0), ("w3:swimming+0.3", -75)], nogait=True)]),
    # 4 - L4 hundreds of lava fish shoot past him, screaming (fish keyed by 24c_v5_story.py)
    dict(id=4, lines=[4], set=LS, cam=((100.9, 0.6, 6.0), (100.0, -4.0, 5.6), 26),
         actors=[dict(who=N, at=(100.0, -4.8, 5.5), look=("dir", 0), emotion="happy",
                      poses=[(0, "swim"), ("w4:screaming", "tread")],
                      path=[("w4:screaming", (100.0, -3.6, 5.4)), ("E4", (100.0, -3.4, 5.4))],
                      turns=[(0, ("dir", 0))], pitch=[(0, -75), ("w4:screaming-0.2", -75), ("w4:screaming+0.3", 0)],
                      nogait=True)]),
    # 5 - L5 down to the bottom: Max stuck to his waist in hardened lava, waving both arms
    dict(id=5, lines=[5], set=LS, cam=((101.7, -4.3, 1.8), (100.0, -0.6, 0.9), 28),
         actors=[dict(who=N, at=(100.0, -3.4, 5.4), look=("dir", 0), emotion="confused",
                      poses=[(0, "swim"), ("w5:there", "tread")],
                      path=[("w5:followed", (100.0, -3.4, 5.4)), ("w5:bottom", (100.0, -2.4, 1.2)), ("w5:Max", (99.7, -1.9, 0.5))],
                      turns=[(0, ("dir", 0)), ("w5:there", ("dir_to", (100.0, 0.0)))],
                      pitch=[(0, -75), ("w5:bottom", -60), ("w5:there", 0)], nogait=True),
                 dict(who=MX, at=(100.0, 0.0, 0.0), look=("dir", 180), emotion="excited",
                      poses=[(0, "neutral"), ("w5:there", "wave_both")], turns=[(0, ("dir", 180))], still=False)]),
    # 6 - L6 Max: "Dude, the volcano erupts in five minutes ... only the fire pearl can stop it"
    dict(id=6, lines=[6], set=LS, cam=((99.1, -2.9, 1.25), (100.0, 0.0, 0.85), 32),
         actors=[dict(who=MX, at=(100.0, 0.0, 0.0), look=("dir", 180), emotion="worried",
                      poses=[(0, "palm_both"), ("w6:five", "count_up"), ("w6:town", "palm_both_wide"), ("w6:fire", "point_up"),
                             ("w6:stop", "palm_both")],
                      turns=[(0, ("dir_to", (99.4, -1.5)))]),
                 dict(who=N, at=(99.4, -1.5, 0.3), look=("dir_to", (100.0, 0.0)), emotion="worried",
                      poses=[(0, "tread")], turns=[(0, ("dir_to", (100.0, 0.0)))])]),
    # 7 - L7 grabbed his hands (solved hand contact) and pulled; Max pops out like a cork and lands sitting on his head
    dict(id=7, lines=[7], set=LS, cam=((102.3, -2.3, 1.5), (100.0, -0.4, 1.0), 28),
         actors=[dict(who=N, at=(100.0, -0.6, 0.6), look=("dir", 0), emotion="angry",
                      poses=[(0, "reach_both_fwd"), ("w7:grabbed-0.15", "grab_down_both"), ("w7:pulled", "pull_up_both"),
                             ("w7:popped", "shocked"), ("w7:head", "stunned")],
                      turns=[(0, ("dir", 0))]),
                 dict(who=MX, at=(100.0, 0.0, 0.0), look=("dir", 180), emotion="worried",
                      poses=[(0, "wave_both"), ("w7:grabbed-0.2", "reach_up_both"), ("w7:popped", "jump_high"),
                             ("w7:landed-0.1", "sit_on_head")],
                      path=[("w7:popped", (100.0, 0.0, 0.0)), ("w7:cork", (100.0, -0.3, 2.7)),
                            ("w7:landed", (100.0, -0.6, 1.43))],          # seat on Buzz's head (QA: 1.51 floated, 1.38 sank 5 cm)
                      # hold facing Buzz until the pop (the turn used to drift 40 deg through the hand-grab)
                      turns=[(0, ("dir", 180)), ("w7:popped", ("dir", 180)), ("w7:head", "cam")], nogait=True)]),
    # 8 - L8 Max points at the cave with the stone face: "The lava king keeps the pearl in there..."
    dict(id=8, lines=[8], set=CE, cam=((203.6, -8.6, 2.1), (200.0, 1.5, 4.0), 22),
         actors=[dict(who=MX, at=(200.6, -5.5), look="cam", emotion="worried",
                      poses=[(0, "neutral"), ("w8:pointed", "pointing_r"), ("w8:said+0.2", "palm_both"), ("w8:nobody", "finger_wag")],
                      turns=[(0, ("dir_to", (200.0, 9.6))), ("w8:said", ("Narrator", 0.5))]),
                 dict(who=N, at=(199.4, -5.5), look=("dir_to", (200.0, 9.6)), emotion="worried",
                      poses=[(0, "neutral"), ("w8:stone", "look_up"), ("w8:said+0.2", "neutral")],
                      turns=[(0, ("dir_to", (200.0, 9.6))), ("w8:said+0.3", ("Max", 0.5))])]),
    # 9 - L9 they race over: a huge lava octopus guards the door, all eight arms crossed
    dict(id=9, lines=[9], set=CE, cam=((196.6, -0.6, 2.4), (200.2, 4.8, 2.9), 22),
         actors=[dict(who=N, at=(199.4, -5.5), look="move", emotion="excited",
                      poses=[(0, "running"), ("w9:huge", "stunned")],
                      path=[("L9", (199.4, -5.5)), ("w9:over+0.9", (199.4, 2.4))], turns=[(0, "move"), ("w9:huge", ("dir", 0))]),
                 dict(who=MX, at=(200.6, -5.5), look="move", emotion="excited",
                      poses=[(0, "running"), ("w9:huge", "shocked")],
                      path=[("L9", (200.6, -5.5)), ("w9:over+0.9", (200.7, 2.4))], turns=[(0, "move"), ("w9:huge", ("dir", 0))])]),
    # 10 - L10 Max tosses the octopus a bag of chips; it slides away; "Four minutes."
    dict(id=10, lines=[10], set=CE, cam=((203.0, 0.2, 2.0), (200.2, 4.8, 2.3), 24),
         actors=[dict(who=MX, at=(200.7, 2.4), look=("dir", 0), emotion="smug",
                      poses=[(0, "neutral"), ("w10:tossed-0.3", "throw_windup"), ("w10:tossed", "throw_release"),
                             ("w10:yelled", "yell")],
                      turns=[(0, ("dir", 0)), ("w10:yelled", ("Narrator", 0.5))],
                      props=[("PROP_Chips", None, "w10:tossed+0.05")]),
                 dict(who=N, at=(199.4, 2.4), look=("dir", 0), emotion="skeptical",
                      poses=[(0, "neutral"), ("w10:caught", "shrug"), ("w10:yelled", "neutral")],
                      turns=[(0, ("dir", 0)), ("w10:yelled", ("Max", 0.5))])]),
    # 11 - L11 inside: a floor of lava rocks, and the lava behind them already rising
    dict(id=11, lines=[11], set=SR, cam=((302.6, -8.8, 3.0), (300.0, -13.3, 1.9), 24),
         actors=[dict(who=N, at=(299.4, -13.5, LEDGE_Z), look=("dir", 0), emotion="worried",
                      poses=[(0, "look_around"), ("w11:sank", "shocked"), ("w11:behind", "panicking")],
                      turns=[(0, ("dir", 0)), ("w11:behind", ("dir", 160)), ("w11:rising+0.2", ("dir", 0))]),
                 dict(who=MX, at=(300.6, -13.5, LEDGE_Z), look=("dir", 0), emotion="nervous",
                      poses=[(0, "look_around"), ("w11:behind", "panicking")],
                      turns=[(0, ("dir", 0)), ("w11:behind+0.1", ("dir", -160)), ("w11:rising+0.3", ("dir", 0))])]),
    # 12 - L12 rock to rock as they melt; he slips on the last one; Max yanks him onto the ledge by the hood
    dict(id=12, lines=[12], set=SR, cam=((305.2, -3.0, 4.2), (300.0, 1.5, 1.4), 18),
         actors=[dict(who=MX, at=(300.6, -13.5, LEDGE_Z), look="move", emotion="nervous",
                      poses=[(0, "jump_high"), ("w12:slipped-0.4", "neutral"), ("w12:grabbed-0.15", "grab_wrist"),
                             ("w12:yanked", "pull_hands")],
                      path=hops((300.6, -13.5, LEDGE_Z), ROCKS, "w12:jumped", "w12:slipped-0.7")
                      + [("w12:slipped-0.35", (300.6, 12.6, LEDGE_Z))],
                      turns=[(0, "move"), ("w12:slipped-0.3", ("dir", 180))], nogait=True),
                 dict(who=N, at=(299.4, -13.5, LEDGE_Z), look="move", emotion="worried",
                      poses=[(0, "jump_high"), ("w12:slipped", "slip"), ("w12:yanked", "jump_high"), ("w12:ledge", "panting")],
                      path=hops((299.4, -13.5, LEDGE_Z), ROCKS, "w12:jumped+0.35", "w12:slipped")
                      + [("w12:slipped+0.35", (299.7, 9.6, 0.75)), ("w12:yanked", (299.7, 9.8, 0.75)),
                         ("w12:ledge", (299.8, 12.0, LEDGE_Z))],
                      turns=[(0, "move"), ("w12:slipped", ("dir", 0)), ("w12:ledge", "cam")], nogait=True)]),
    # 13 - L13 a wall of flame bats out of the dark, right at their faces; Max: "Three minutes."
    dict(id=13, lines=[13], set=SR, cam=((300.2, 19.3, 2.6), (300.1, 13.3, 1.8), 26),
         actors=[dict(who=N, at=(299.6, 13.2, LEDGE_Z), look=("dir", 0), emotion="shocked",
                      poses=[(0, "neutral"), ("w13:screeching", "shocked")], turns=[(0, ("dir", 0))]),
                 dict(who=MX, at=(300.7, 13.4, LEDGE_Z), look=("dir", 0), emotion="shocked",
                      poses=[(0, "neutral"), ("w13:screeching", "panicking"), ("w13:shouted", "yell")], turns=[(0, ("dir", 0))])]),
    # 14 - L14 Max: "Cover your ears," and screams the bats back into the ceiling
    dict(id=14, lines=[14], set=SR, cam=((297.9, 16.6, 2.1), (300.3, 13.3, 1.8), 24),
         actors=[dict(who=MX, at=(300.7, 13.4, LEDGE_Z), look=("dir", 0), emotion="angry",
                      poses=[(0, "yell"), ("w14:screamed", "scream")], turns=[(0, ("Narrator", 0.4)), ("w14:screamed", ("dir", 0))]),
                 dict(who=N, at=(299.6, 13.2, LEDGE_Z), look=("dir", 0), emotion="nervous",
                      poses=[(0, "shocked"), ("w14:ears", "cover_ears")], turns=[(0, ("dir", 0))])]),
    # 15 - L15 the fire pearl on a tall rock, glowing like a tiny sun; the walls cracking around it
    dict(id=15, lines=[15], set=PC, cam=((402.9, -2.6, 2.1), (400.0, 3.0, 2.5), 22),
         actors=[dict(who=N, at=(399.3, -6.0), look="move", emotion="stunned",
                      poses=[(0, "walking"), ("w15:glowing", "look_up")],
                      path=[("L15", (399.3, -6.0)), ("w15:pearl", (399.4, 1.3))], turns=[(0, "move"), ("w15:pearl", ("dir_to", PEARL[:2]))]),
                 dict(who=MX, at=(400.9, -6.3), look="move", emotion="excited",
                      poses=[(0, "walking"), ("w15:glowing", "look_up")],
                      path=[("L15", (400.9, -6.3)), ("w15:pearl+0.2", (400.9, 1.0))], turns=[(0, "move"), ("w15:pearl", ("dir_to", PEARL[:2]))])]),
    # 16 - L16 he jumps and grabs it: the cave shakes, a crack rips across the ceiling, lava pours through
    dict(id=16, lines=[16], set=PC, cam=((397.2, -1.2, 2.4), (400.0, 2.6, 2.6), 22),
         actors=[dict(who=N, at=(399.4, 1.3), look=("dir_to", PEARL[:2]), emotion="excited",
                      poses=[(0, "look_up_reach"), ("w16:grabbed-0.2", "jump_high"), ("w16:grabbed+0.4", "hold_pearl"),
                             ("w16:shook", "panicking"), ("w16:crack", "look_up")],
                      path=[("L16", (399.4, 1.3)), ("w16:grabbed-0.3", (399.9, 2.85, 0.0)), ("w16:grabbed", (399.95, 2.9, 1.6)),
                            ("w16:grabbed+0.45", (399.6, 2.3, 0.0))],
                      turns=[(0, ("dir_to", PEARL[:2])), ("w16:grabbed+0.5", "cam")],
                      props=[("PROP_Pearl", "w16:grabbed", None)], nogait=True),
                 dict(who=MX, at=(400.9, 1.0), look=("dir_to", PEARL[:2]), emotion="excited",
                      poses=[(0, "look_up"), ("w16:shook", "panicking"), ("w16:crack", "look_up")],
                      turns=[(0, ("dir_to", PEARL[:2])), ("w16:shook", "cam")])]),
    # 17 - L17 Max points up: "That's the leak, two minutes, plug it" - they swim straight up
    dict(id=17, lines=[17], set=PC, cam=((403.2, -3.4, 2.6), (400.3, 1.0, 3.6), 22),
         actors=[dict(who=MX, at=(400.9, 1.0), look="cam", emotion="angry",
                      poses=[(0, "neutral"), ("w17:pointed", "point_up"), ("w17:leak", "yell"), ("w17:swam", "swim_up")],
                      path=[("w17:swam", (400.9, 1.0, 0.0)), ("E17", (400.7, 0.0, 6.0))], turns=[(0, "cam")], nogait=True),
                 dict(who=N, at=(399.6, 2.3), look="cam", emotion="worried",
                      poses=[(0, "hold_pearl"), ("w17:swam", "swim_up")],
                      path=[("w17:swam", (399.6, 2.3, 0.0)), ("E17", (399.6, 0.6, 6.2))], turns=[(0, "cam")],
                      props=["PROP_Pearl"], nogait=True)]),
    # 18 - L18 the crack keeps widening, the lava roars, chunks of rock fall past their heads
    dict(id=18, lines=[18], set=PC, cam=((400.4, -4.6, 9.2), (400.0, 0.0, 13.8), 22),
         actors=[dict(who=N, at=(399.6, 0.6, 9.5), look="cam", emotion="nervous", poses=[(0, "swim_up")],
                      path=[("L18", (399.6, 0.6, 9.5)), ("E18", (399.8, 0.2, 13.3))], turns=[(0, "cam")],
                      props=["PROP_Pearl"], nogait=True),
                 dict(who=MX, at=(400.7, -0.2, 9.2), look="cam", emotion="nervous", poses=[(0, "swim_up")],
                      path=[("L18", (400.7, -0.2, 9.2)), ("E18", (400.8, -0.5, 13.0))], turns=[(0, "cam")], nogait=True)]),
    # 19 - L19 "Ten, nine, eight" - the pearl pushed into the crack with both hands; stuck on three; quiet
    dict(id=19, lines=[19], set=PC, cam=((402.4, -3.6, 12.2), (400.2, 0.0, 14.4), 24),
         actors=[dict(who=N, at=(399.9, 0.15, 13.6), look="cam", emotion="angry",          # QA: head was inside the pearl glow
                      poses=[(0, "hold_pearl"), ("w19:pushed-0.2", "push_up_both"), ("w19:quiet", "dive_up")],
                      turns=[(0, "cam")], props=[("PROP_Pearl", None, "w19:stuck")], nogait=True),
                 dict(who=MX, at=(400.9, -0.6, 13.6), look="cam", emotion="nervous",
                      poses=[(0, "count_up"), ("w19:pushed", "point_up"), ("w19:quiet", "neutral")],
                      turns=[(0, ("Narrator", 0.4))], nogait=True)]),
    # 20 - L20 one giant burp shoots them out of the top like two rockets
    dict(id=20, lines=[20], set=VT, cam=((VX + 28.0, -48.0, 22.0), (VX, 0.0, 38.0), 26),
         actors=[dict(who=N, at=(VX - 0.6, 0.0, 12.0), look="cam", emotion="shocked", poses=[(0, "dive_up")],
                      path=[("w20:shot", (VX - 0.6, 0.0, 15.8)), ("E20", (VX - 3.0, -6.0, 70.0))], turns=[(0, "cam")], nogait=True),
                 dict(who=MX, at=(VX + 0.6, 0.0, 11.6), look="cam", emotion="shocked", poses=[(0, "dive_up")],
                      path=[("w20:shot+0.1", (VX + 0.6, 0.0, 15.6)), ("E20", (VX + 1.8, -6.5, 67.0))], turns=[(0, "cam")], nogait=True)]),
    # 21 - L21 over the whole town, waving at the mall, down onto the backyard trampoline
    dict(id=21, lines=[21], set=BY, cam=((1508.0, -24.0, 9.0), (1501.0, -50.0, 14.0), 24),
         actors=[dict(who=N, at=(1500.0, -135.0, 34.0), look="move", emotion="excited",
                      poses=[(0, "flying"), ("w21:waved", "waving"), ("w21:trampoline-0.3", "flying"), ("w21:trampoline", "landing")],
                      path=[("w21:waved-0.3", (1502.0, -72.0, 24.0)), ("w21:backyard-0.3", (1500.0, -8.0, 6.0)),
                            ("w21:trampoline", (1499.5, -2.0, TRAMP_Z))],
                      turns=[(0, "move"), ("w21:waved", ("dir_to", (1520.0, -70.0))), ("w21:backyard-0.3", "move"),
                             ("w21:trampoline", ("dir", 0))], nogait=True),
                 dict(who=MX, at=(1501.2, -136.0, 33.0), look="move", emotion="excited",
                      poses=[(0, "flying"), ("w21:waved", "waving"), ("w21:trampoline-0.3", "flying"), ("w21:trampoline", "landing")],
                      path=[("w21:waved-0.3", (1503.2, -73.0, 23.0)), ("w21:backyard-0.3", (1501.0, -8.5, 6.0)),
                            ("w21:trampoline+0.1", (1500.6, -2.2, TRAMP_Z))],
                      turns=[(0, "move"), ("w21:waved", ("dir_to", (1520.0, -70.0))), ("w21:backyard-0.3", "move"),
                             ("w21:trampoline", ("dir", 0))], nogait=True)]),
    # 22 - L22 Mom opens the back door: "Why are you orange?"
    dict(id=22, lines=[22], set=BY, cam=((1503.4, 2.8, 1.8), (1500.0, 4.5, 1.5), 26),
         actors=[dict(who=MO, at=(1500.0, 8.6), look=("dir", 180), emotion="neutral",
                      poses=[(0, "door_pull"), ("w22:looked", "neutral"), ("w22:said", "hands_hips"), ("w22:orange", "confused_palm")],
                      turns=[(0, ("dir", 180))]),
                 dict(who=N, at=(1499.5, -2.0, TRAMP_Z), look=("dir", 0), emotion="happy",
                      poses=[(0, "neutral"), ("w22:orange", "innocent")], turns=[(0, ("dir", 0))]),
                 dict(who=MX, at=(1500.6, -2.2, TRAMP_Z), look=("dir", 0), emotion="happy",
                      poses=[(0, "neutral")], turns=[(0, ("dir", 0))])]),
    # 23 - L23 "I jumped inside a volcano," I said.
    dict(id=23, lines=[23], set=BY, cam=((1500.4, 1.2, 1.65), (1499.5, -2.0, 1.55), 30),
         actors=[dict(who=N, at=(1499.5, -2.0, TRAMP_Z), look="cam", emotion="smug",
                      poses=[(0, "shrug"), ("w23:volcano", "palm_both")], turns=[(0, ("Mom", 0.6))]),
                 dict(who=MX, at=(1500.6, -2.2, TRAMP_Z), look=("dir", 0), emotion="happy", poses=[(0, "neutral")],
                      turns=[(0, ("dir", 0))]),
                 dict(who=MO, at=(1500.0, 8.6), look=("dir", 180), emotion="confused", poses=[(0, "hands_hips")],
                      turns=[(0, ("dir", 180))])]),
    # 24 - L24 saved the whole town with three seconds left; tomorrow back for the chips
    dict(id=24, lines=[24], set=BY, cam=((1500.1, 3.0, 1.7), (1500.0, -2.1, 1.5), 26),
         actors=[dict(who=N, at=(1499.5, -2.0, TRAMP_Z), look="cam", emotion="cocky",
                      poses=[(0, "hero"), ("w24:tomorrow", "cheer")], turns=[(0, "cam")]),
                 dict(who=MX, at=(1500.6, -2.2, TRAMP_Z), look="cam", emotion="excited",
                      poses=[(0, "proud"), ("w24:chips", "cheer")], turns=[(0, "cam")])]),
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
    _keep_scale = tuple(src.scale)              # story objects can be keyed to scale 0 (hidden) on this frame
    if min(abs(v) for v in _keep_scale) < 1e-6:
        src.scale = (1, 1, 1); bpy.context.view_layer.update()
    root = bpy.data.objects.new(prop_name, None); col.objects.link(root)
    root.empty_display_size = 0.15
    inv = src.matrix_world.inverted()
    for ch in src.children_recursive:
        c = ch.copy(); c.name = prop_name + "_" + ch.name.replace("V4_", "").replace("V5_", "")
        col.objects.link(c)
        c.animation_data_clear()
        c.parent = root
        c.matrix_parent_inverse = Matrix.Identity(4)
        c.matrix_basis = inv @ ch.matrix_world
    src.scale = _keep_scale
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
    copy_prop(col, "V5_ChipsBag", "PROP_Chips", 1.0)            # Max's bag of chips (shot 10, tossed to the octopus)
    copy_prop(col, "V5_FirePearl", "PROP_Pearl", 1.0)           # the fire pearl in Buzz's hand (shots 16-19)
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
            if not a.get("nogait") and (walking or pname in MOVING_POSES):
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
