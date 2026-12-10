"""Video 2 additions to the pose library (21_pose_lib.py), shared by 24_animate.py and 47_performance.py.
Degrees, Euler XYZ per pose bone (rig facts in 21_pose_lib / the character-animation skill):
Head X+ = look up, Uppertorso X+ = lean back, Upperarm X+ = raise forward (R out = -Z, L out = +Z),
Lowerarm bends +X (0..140), Upperleg X+ = thigh forward, Lowerleg bends -X.

    exec(open(r"D:\\Nexe\\Roblox Video 5\\08_short\\scripts\\21b_v2_poses.py", encoding="utf-8").read())
"""
POSES.update({
    # two-hand cake hold at the belly (forearms level, hands in against the plate) and the lift ("holds up")
    # (low enough that the cake and its "10" candle stay under the chin from the camera; tilted a little to show the top)
    "hold_cake": {"Uppertorso": (-2, 0, 0), "Head": (-4, 0, 0), "Upperarm.R": (10, 0, 24), "Lowerarm.R": (66, 0, 0),
                  "Upperarm.L": (10, 0, -24), "Lowerarm.L": (66, 0, 0)},
    # presenting it: arms push the cake out towards the camera, a lean in (never up in front of the face)
    "cake_up": {"Uppertorso": (-7, 0, 0), "Head": (5, 0, 0), "Upperarm.R": (46, 0, 22), "Lowerarm.R": (26, 0, 0),
                "Upperarm.L": (46, 0, -22), "Lowerarm.L": (26, 0, 0)},
    # charging up a power: hunched, fists pulled in to the chest (anticipation before the "cheer" burst)
    "charge": {"Uppertorso": (-14, 0, 0), "Head": (-8, 0, 0), "Upperarm.R": (34, 0, 26), "Lowerarm.R": (112, 0, 0),
               "Upperarm.L": (34, 0, -26), "Lowerarm.L": (112, 0, 0)},
    # hanging from the balloon rope by the right hand: left arm flailing, legs dangling
    "hang_r": {"Uppertorso": (2, 0, 0), "Head": (10, 0, 0), "Upperarm.R": (176, 0, -2), "Lowerarm.R": (2, 0, 0),
               "Upperarm.L": (40, 0, 60), "Lowerarm.L": (40, 0, 0),
               "Upperleg.R": (18, 0, 0), "Lowerleg.R": (-40, 0, 0), "Upperleg.L": (-8, 0, 0), "Lowerleg.L": (-12, 0, 0)},
    # gripping the rope overhead with one hand, flexing the other arm (show-off)
    "grip_up_r": {"Uppertorso": (6, 0, 0), "Head": (8, 0, 0), "Upperarm.R": (176, 0, -2), "Lowerarm.R": (2, 0, 0),
                  "Upperarm.L": (30, 0, 40), "Lowerarm.L": (120, 0, 0)},
    # dozing off sitting on the pillow: slumped to one side, head tilted
    "nap": {"Uppertorso": (-6, 0, 12), "Head": (-16, 0, 22), "Upperarm.R": (24, 0, 6), "Lowerarm.R": (70, 0, 0),
            "Upperarm.L": (24, 0, -6), "Lowerarm.L": (70, 0, 0)},
    # lying flat on the back (with root pitch 90): arms out, legs straight
    "lying": {"Upperarm.R": (0, 0, -40), "Upperarm.L": (0, 0, 40), "Head": (-6, 0, 0)},
    # both arms held up under something heavy overhead (the bus)
    "lift_over": {"Uppertorso": (4, 0, 0), "Head": (12, 0, 0), "Upperarm.R": (168, 0, -14), "Lowerarm.R": (14, 0, 0),
                  "Upperarm.L": (168, 0, 14), "Lowerarm.L": (14, 0, 0),
                  "Upperleg.R": (6, 0, 0), "Lowerleg.R": (-10, 0, 0), "Upperleg.L": (6, 0, 0), "Lowerleg.L": (-10, 0, 0)},
    # both arms up in a V ("superpower!", "one power!") - reads from the front, unlike arms straight up
    "cheer": {"Uppertorso": (5, 0, 0), "Head": (8, 0, 0), "Upperarm.R": (150, 0, -38), "Lowerarm.R": (16, 0, 0),
              "Upperarm.L": (150, 0, 38), "Lowerarm.L": (16, 0, 0)},
    # presenting "this town": both palms open and out
    "palm_both_wide": {"Uppertorso": (4, 0, 0), "Head": (3, 0, 0), "Upperarm.R": (48, 0, -48), "Lowerarm.R": (30, 0, 0),
                       "Upperarm.L": (48, 0, 48), "Lowerarm.L": (30, 0, 0)},
    # thumb over the left shoulder at something behind ("only lasts ten seconds" -> the countdown)
    "thumb_back_l": {"Uppertorso": (2, -10, -4), "Head": (4, 0, 0), "Upperarm.L": (72, 0, 26), "Lowerarm.L": (136, 0, 0),
                     "Upperarm.R": (0, 0, -8)},
    # superhero stand: chest out, chin up, fists by the hips
    "hero": {"Uppertorso": (6, 0, 0), "Head": (8, 0, 0), "Upperarm.R": (-4, 0, -26), "Lowerarm.R": (34, 0, 0),
             "Upperarm.L": (-4, 0, 26), "Lowerarm.L": (34, 0, 0)},
    # take-off crouch (24_animate lowers the root so the feet stay on the ground)
    "crouch": {"Uppertorso": (-16, 0, 0), "Head": (14, 0, 0), "Upperarm.R": (-38, 0, -10), "Lowerarm.R": (24, 0, 0),
               "Upperarm.L": (-38, 0, 10), "Lowerarm.L": (24, 0, 0),
               "Upperleg.R": (58, 0, 0), "Lowerleg.R": (-92, 0, 0), "Upperleg.L": (58, 0, 0), "Lowerleg.L": (-92, 0, 0)},
    # superman flight: right fist out in front, left arm back along the body, legs trailing (the root pitches forward)
    "flying": {"Uppertorso": (2, 0, 0), "Head": (50, 0, 0), "Upperarm.R": (172, 0, 4), "Lowerarm.R": (0, 0, 0),
               "Upperarm.L": (-14, 0, 10), "Lowerarm.L": (8, 0, 0),
               "Upperleg.R": (-6, 0, 0), "Lowerleg.R": (-34, 0, 0), "Upperleg.L": (6, 0, 0), "Lowerleg.L": (-6, 0, 0)},
    # landing: knees soak it up, arms out for balance
    "landing": {"Uppertorso": (-20, 0, 0), "Head": (16, 0, 0), "Upperarm.R": (48, 0, -52), "Lowerarm.R": (20, 0, 0),
                "Upperarm.L": (48, 0, 52), "Lowerarm.L": (20, 0, 0),
                "Upperleg.R": (62, 0, 0), "Lowerleg.R": (-98, 0, 0), "Upperleg.L": (62, 0, 0), "Lowerleg.L": (-98, 0, 0)},
    # leaning in to stare at something low in front, hands together at the chest
    "stare_in": {"Uppertorso": (-12, 0, 0), "Head": (-8, 0, 0), "Upperarm.R": (34, 0, 18), "Lowerarm.R": (96, 0, 0),
                 "Upperarm.L": (34, 0, -18), "Lowerarm.L": (96, 0, 0)},
})
POSES.setdefault("arms_crossed", {"Uppertorso": (3, 0, 0), "Head": (2, 0, 0), "Upperarm.R": (48, 0, 20), "Lowerarm.R": (118, 0, 0),
                                  "Upperarm.L": (44, 0, -20), "Lowerarm.L": (122, 0, 0)})
POSES.setdefault("lean_in", {"Uppertorso": (-9, 0, 0), "Head": (-2, 0, 0), "Upperarm.R": (6, 0, -6), "Lowerarm.R": (20, 0, 0),
                             "Upperarm.L": (6, 0, 6), "Lowerarm.L": (20, 0, 0)})
POSES.setdefault("scheme", {"Uppertorso": (-6, 0, 0), "Head": (-5, 0, 0), "Upperarm.R": (38, 0, 16), "Lowerarm.R": (98, 0, 0),
                            "Upperarm.L": (38, 0, -16), "Lowerarm.L": (98, 0, 0)})
POSE_MOTION.setdefault("flying", [("Lowerleg.R", 0, 6, 3.0), ("Upperleg.L", 0, 4, 3.0)])
