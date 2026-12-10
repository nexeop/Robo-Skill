"""Video 4 additions to the pose library (21_pose_lib.py + Video 2's 21b + Video 3's 21b), shared by 24_animate.py
and 47_performance.py. Also makes a seated twin "sit_<pose>" of every pose (the pose's upper body on sitting legs),
for the classmates at their desks and the family at dinner.

Rig facts: faces +Y. Upperarm +X raises it forward; R out = -Z, L out = +Z. Lowerarm bends +X only, Lowerleg -X only.
Uppertorso X+ = lean back (so lean forward = negative X); Head X+ = look up.
"""
# BUILD_TAG = v4-21b-b
exec(open(r"D:\Nexe\Roblox Video 5\08_short\scripts\21b_v3_poses.py", encoding="utf-8").read())

POSES.update({
    # classroom
    "writing_board": {"Head": (-6, 0, 0), "Upperarm.R": (128, 0, -14), "Lowerarm.R": (38, 0, 0), "Upperarm.L": (0, 0, 8)},
    "hiccup": {"Uppertorso": (12, 0, 0), "Head": (14, 0, 0), "Upperarm.R": (22, 0, -26), "Lowerarm.R": (20, 0, 0),
               "Upperarm.L": (22, 0, 26), "Lowerarm.L": (20, 0, 0)},
    "look_around": {"Uppertorso": (-3, 0, 0), "Upperarm.R": (10, 0, -10), "Lowerarm.R": (25, 0, 0),
                    "Upperarm.L": (10, 0, 10), "Lowerarm.L": (25, 0, 0)},
    "wave_face": {"Uppertorso": (-6, 0, 6), "Upperarm.R": (96, 0, -8), "Lowerarm.R": (55, 0, 0), "Upperarm.L": (0, 0, 8)},
    "rub_hands": {"Uppertorso": (-8, 0, 0), "Head": (-6, 0, 0), "Upperarm.R": (58, 0, 22), "Lowerarm.R": (70, 0, 0),
                  "Upperarm.L": (58, 0, -22), "Lowerarm.L": (70, 0, 0)},
    "push": {"Uppertorso": (-14, 0, 0), "Upperarm.R": (82, 0, -8), "Lowerarm.R": (15, 0, 0),
             "Upperarm.L": (82, 0, 8), "Lowerarm.L": (15, 0, 0)},
    "drag_pull": {"Uppertorso": (10, 0, 0), "Head": (-4, 0, 0), "Upperarm.R": (62, 0, -6), "Lowerarm.R": (10, 0, 0),
                  "Upperarm.L": (62, 0, 6), "Lowerarm.L": (10, 0, 0), "Upperleg.R": (18, 0, 0), "Upperleg.L": (-14, 0, 0)},
    "place_glasses": {"Uppertorso": (-6, 0, 0), "Upperarm.R": (112, 0, -4), "Lowerarm.R": (30, 0, 0),
                      "Upperarm.L": (112, 0, 4), "Lowerarm.L": (30, 0, 0)},
    "drop_shock": {"Uppertorso": (8, 0, 0), "Head": (10, 0, 0), "Upperarm.R": (40, 0, -30), "Lowerarm.R": (95, 0, 0),
                   "Upperarm.L": (40, 0, 30), "Lowerarm.L": (95, 0, 0)},
    "scream": {"Uppertorso": (14, 0, 0), "Head": (18, 0, 0), "Upperarm.R": (158, 0, -52), "Lowerarm.R": (8, 0, 0),
               "Upperarm.L": (158, 0, 52), "Lowerarm.L": (8, 0, 0)},       # QA: arms wide in a V so they never cover the face
    "angry_point": {"Uppertorso": (-6, 0, 6), "Head": (-4, 0, 0), "Upperarm.R": (92, 0, -4), "Upperarm.L": (-10, 0, 30),
                    "Lowerarm.L": (100, 0, 0)},
    "innocent": {"Head": (0, 0, 10), "Upperarm.R": (-6, 0, -6), "Upperarm.L": (-6, 0, 6)},
    "not_me": {"Uppertorso": (6, 0, 0), "Upperarm.R": (40, 0, -24), "Lowerarm.R": (80, 0, 0),
               "Upperarm.L": (40, 0, 24), "Lowerarm.L": (80, 0, 0)},
    # bus stop / field / mall
    "eat": {"Head": (-4, 0, 0), "Upperarm.R": (118, 0, -24), "Lowerarm.R": (112, 0, 0), "Upperarm.L": (0, 0, 8)},
    "lunch_hold": {"Upperarm.R": (30, 0, -8), "Lowerarm.R": (60, 0, 0), "Upperarm.L": (0, 0, 8)},
    "kick_windup": {"Uppertorso": (6, 0, 0), "Upperleg.R": (-38, 0, 0), "Lowerleg.R": (-55, 0, 0),
                    "Upperarm.R": (30, 0, -40), "Upperarm.L": (-25, 0, 30)},
    "kick": {"Uppertorso": (14, 0, 0), "Upperleg.R": (78, 0, 0), "Lowerleg.R": (-6, 0, 0),
             "Upperarm.R": (-30, 0, -45), "Upperarm.L": (45, 0, 40)},
    "yell": {"Uppertorso": (-10, 0, 0), "Head": (6, 0, 0), "Upperarm.R": (95, 0, -10), "Lowerarm.R": (10, 0, 0),
             "Upperarm.L": (40, 0, 20), "Lowerarm.L": (90, 0, 0)},
    "turn_push": {"Uppertorso": (-10, 0, -10), "Upperarm.R": (85, 0, -20), "Lowerarm.R": (35, 0, 0),
                  "Upperarm.L": (85, 0, 20), "Lowerarm.L": (35, 0, 0)},
    "dripping": {"Uppertorso": (6, 0, 0), "Head": (-4, 0, 0), "Upperarm.R": (12, 0, -30), "Lowerarm.R": (25, 0, 0),
                 "Upperarm.L": (12, 0, 30), "Lowerarm.L": (25, 0, 0)},
    "jump_high": {"Uppertorso": (10, 0, 0), "Head": (14, 0, 0), "Upperarm.R": (170, 0, -24), "Upperarm.L": (170, 0, 24),
                  "Upperleg.R": (40, 0, 0), "Lowerleg.R": (-70, 0, 0), "Upperleg.L": (30, 0, 0), "Lowerleg.L": (-60, 0, 0)},
    "back_wall": {"Uppertorso": (6, 0, 0), "Head": (6, 0, 0), "Upperarm.R": (-16, 0, -18), "Upperarm.L": (-16, 0, 18)},
    "give_cash": {"Uppertorso": (6, 0, 0), "Upperarm.R": (72, 0, -6), "Lowerarm.R": (18, 0, 0), "Upperarm.L": (-16, 0, 18)},
    "no_refunds": {"Uppertorso": (-6, 0, 0), "Head": (-6, 0, 0), "Upperarm.R": (60, 0, -30), "Lowerarm.R": (70, 0, 0),
                   "Upperarm.L": (-6, 0, 30), "Lowerarm.L": (95, 0, 0)},
    "browse": {"Head": (-14, 0, 0), "Upperarm.R": (20, 0, -6), "Lowerarm.R": (60, 0, 0), "Upperarm.L": (0, 0, 8)},
    # home
    "finger_wag": {"Head": (0, 0, -6), "Upperarm.R": (96, 0, -12), "Lowerarm.R": (72, 0, 0), "Upperarm.L": (-8, 0, 24),
                   "Lowerarm.L": (95, 0, 0)},
    "door_pull": {"Uppertorso": (6, 0, 0), "Upperarm.R": (55, 0, -20), "Lowerarm.R": (25, 0, 0), "Upperarm.L": (0, 0, 8)},
    "fold": {"Uppertorso": (-12, 0, 0), "Head": (-14, 0, 0), "Upperarm.R": (46, 0, 10), "Lowerarm.R": (62, 0, 0),
             "Upperarm.L": (46, 0, -10), "Lowerarm.L": (62, 0, 0)},
    "sit_floor": {"Uppertorso": (4, 0, 0), "Head": (-8, 0, 0), "Upperarm.R": (10, 0, -20), "Upperarm.L": (10, 0, 20),
                  "Upperleg.R": (90, 0, 0), "Lowerleg.R": (-6, 0, 0), "Upperleg.L": (90, 0, 0), "Lowerleg.L": (-6, 0, 0)},
    "spoon_up": {"Upperarm.R": (105, -30, -45), "Lowerarm.R": (60, 0, 0), "Upperarm.L": (12, 0, 10), "Lowerarm.L": (40, 0, 0)},   # QA: searched so the hand is in front of her chin (was out sideways, through Buzz)
    "reach_table": {"Uppertorso": (-16, 0, 0), "Upperarm.R": (78, 0, 2), "Lowerarm.R": (10, 0, 0), "Upperarm.L": (8, 0, 10)},
    "grab_wrist": {"Uppertorso": (-12, 0, 0), "Upperarm.R": (84, 0, 10), "Lowerarm.R": (16, 0, 0), "Upperarm.L": (6, 0, 10)},   # QA: above the plate
    "reach_table_l": {"Uppertorso": (-16, 0, 0), "Upperarm.L": (84, 0, 4), "Lowerarm.L": (10, 0, 0), "Upperarm.R": (8, 0, -10)},   # QA: Buzz reaches with the arm nearest the plate
    "hold_cookie": {"Upperarm.R": (70, 0, -12), "Lowerarm.R": (88, 0, 0), "Upperarm.L": (8, 0, 10)},
    "chew": {"Head": (4, 0, 0), "Upperarm.R": (40, 0, -14), "Lowerarm.R": (95, 0, 0), "Upperarm.L": (8, 0, 10)},
    "confused_palm": {"Uppertorso": (4, 0, 0), "Head": (0, 0, 10), "Upperarm.R": (36, 0, -40), "Lowerarm.R": (70, 0, 0),
                      "Upperarm.L": (36, 0, 40), "Lowerarm.L": (70, 0, 0)},
})

POSE_MOTION.update({
    "rub_hands": [("Lowerarm.R", 0, 10.0, 3.0), ("Lowerarm.L", 0, -10.0, 3.0)],
    "scream": [("Head", 2, 6.0, 6.0), ("Upperarm.R", 2, 8.0, 5.0), ("Upperarm.L", 2, -8.0, 5.0)],
    "eat": [("Lowerarm.R", 0, 8.0, 2.2)],
    "chew": [("Head", 0, 3.0, 2.4)],
    "fold": [("Lowerarm.R", 0, 12.0, 2.5), ("Lowerarm.L", 0, 12.0, 2.5)],
})

# seated twin of every standing pose (upper body from the pose, legs from "sitting")
_SIT_LEGS = {b: v for b, v in POSES["sitting"].items() if b.startswith(("Upperleg", "Lowerleg"))}
for _n in list(POSES):
    if _n.startswith("sit") or _n in ("sitting", "sit_floor", "running", "walking", "walk_carry", "flying", "strut",
                                      "kick", "kick_windup", "jump_high", "lying", "crouch", "drag_pull"):
        continue
    _p = {b: v for b, v in POSES[_n].items() if not b.startswith(("Upperleg", "Lowerleg"))}
    _p.update(_SIT_LEGS)
    POSES["sit_" + _n] = _p
    if _n in POSE_MOTION:
        POSE_MOTION["sit_" + _n] = POSE_MOTION[_n]
