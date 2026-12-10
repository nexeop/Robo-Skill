"""Video 3 additions to the pose library (21_pose_lib.py + Video 2's 21b), shared by 24_animate.py and 47_performance.py.
Degrees, Euler XYZ per pose bone. Head X+ = look up, Uppertorso X+ = lean back, Upperarm X+ = raise forward
(R out = -Z, L out = +Z), Lowerarm bends +X, Upperleg X+ = thigh forward, Lowerleg bends -X."""
# BUILD_TAG = v4-21b-b
exec(open(r"D:\Nexe\Roblox Video 5\08_short\scripts\21b_v2_poses.py", encoding="utf-8").read())
POSES.update({
    # (from 47_performance's extra poses, needed by the blocking too)
    "shrug": {"Uppertorso": (2, 0, 0), "Head": (2, 0, 7), "Upperarm.R": (24, 0, -26), "Lowerarm.R": (78, 0, 0),
              "Upperarm.L": (24, 0, 26), "Lowerarm.L": (78, 0, 0)},
    "palm_both": {"Uppertorso": (-4, 0, 0), "Upperarm.R": (52, 0, -24), "Lowerarm.R": (40, 0, 0),
                  "Upperarm.L": (52, 0, 24), "Lowerarm.L": (40, 0, 0)},
    "stunned": {"Uppertorso": (4, 0, 0), "Head": (3, 0, 0), "Upperarm.R": (-4, 0, -8), "Lowerarm.R": (4, 0, 0),
                "Upperarm.L": (-4, 0, 8), "Lowerarm.L": (4, 0, 0)},
    "sad": {"Uppertorso": (-10, 0, 0), "Head": (-17, 0, 0), "Upperarm.R": (-3, 0, -3), "Lowerarm.R": (6, 0, 0),
            "Upperarm.L": (-3, 0, 3), "Lowerarm.L": (6, 0, 0)},
    # right hand up on top of the head ("my hair", rubbing the buzz cut)
    "hand_on_head_r": {"Uppertorso": (-2, 0, 0), "Head": (-6, 0, 4), "Upperarm.R": (158, 0, 26), "Lowerarm.R": (112, 0, 0),
                       "Upperarm.L": (0, 0, 6)},
    # pointing a thumb/finger up at his own hair
    "point_own_hair": {"Uppertorso": (2, 0, 0), "Head": (6, 0, 0), "Upperarm.R": (148, 0, 12), "Lowerarm.R": (78, 0, 0),
                       "Upperarm.L": (0, 0, 6)},
    # arms straight out for balance (walking the well's edge)
    "balance": {"Uppertorso": (0, 0, 0), "Head": (-6, 0, 0), "Upperarm.R": (6, 0, -86), "Lowerarm.R": (6, 0, 0),
                "Upperarm.L": (6, 0, 86), "Lowerarm.L": (6, 0, 0)},
    # slipping: arms flung up, leaning back
    "slip": {"Uppertorso": (16, 0, 6), "Head": (18, 0, 0), "Upperarm.R": (150, 0, -60), "Lowerarm.R": (20, 0, 0),
             "Upperarm.L": (120, 0, 70), "Lowerarm.L": (30, 0, 0),
             "Upperleg.R": (40, 0, 0), "Lowerleg.R": (-30, 0, 0), "Upperleg.L": (-10, 0, 0), "Lowerleg.L": (-6, 0, 0)},
    # patting the pockets of the trousers (no rope?)
    "pat_pockets": {"Uppertorso": (-8, 0, 0), "Head": (-16, 0, 0), "Upperarm.R": (8, 0, -14), "Lowerarm.R": (34, 0, 0),
                    "Upperarm.L": (8, 0, 14), "Lowerarm.L": (34, 0, 0)},
    # leaning over the well, hands on the rim, looking down into it
    "look_down_in": {"Uppertorso": (-30, 0, 0), "Head": (-34, 0, 0), "Upperarm.R": (42, 0, -14), "Lowerarm.R": (18, 0, 0),
                     "Upperarm.L": (42, 0, 14), "Lowerarm.L": (18, 0, 0)},
    # shouting with eyes shut, fists clenched down by the hips
    "shout_lie": {"Uppertorso": (-10, 0, 0), "Head": (4, 0, 0), "Upperarm.R": (-12, 0, -22), "Lowerarm.R": (24, 0, 0),
                  "Upperarm.L": (-12, 0, 22), "Lowerarm.L": (24, 0, 0)},
    # a big breath in: chest up, shoulders up
    "deep_breath": {"Uppertorso": (9, 0, 0), "Head": (10, 0, 0), "Upperarm.R": (4, 0, -22), "Lowerarm.R": (14, 0, 0),
                    "Upperarm.L": (4, 0, 22), "Lowerarm.L": (14, 0, 0)},
    # pulling a rope: both hands forward and low, leaning back, one leg braced forward
    "pull_rope": {"Uppertorso": (16, 0, 0), "Head": (2, 0, 0), "Upperarm.R": (66, 0, 10), "Lowerarm.R": (12, 0, 0),
                  "Upperarm.L": (66, 0, -10), "Lowerarm.L": (12, 0, 0),
                  "Upperleg.R": (22, 0, 0), "Lowerleg.R": (-18, 0, 0), "Upperleg.L": (-14, 0, 0), "Lowerleg.L": (-4, 0, 0)},
    # out of breath: bent over, hands on the knees
    "panting": {"Uppertorso": (-34, 0, 0), "Head": (26, 0, 0), "Upperarm.R": (40, 0, -8), "Lowerarm.R": (8, 0, 0),
                "Upperarm.L": (40, 0, 8), "Lowerarm.L": (8, 0, 0),
                "Upperleg.R": (24, 0, 0), "Lowerleg.R": (-30, 0, 0), "Upperleg.L": (24, 0, 0), "Lowerleg.L": (-30, 0, 0)},
    # wind-up and throw (right arm)
    "throw_windup": {"Uppertorso": (8, 0, 14), "Head": (4, 0, 0), "Upperarm.R": (150, 0, -22), "Lowerarm.R": (60, 0, 0),
                     "Upperarm.L": (30, 0, 20), "Lowerarm.L": (30, 0, 0)},
    "throw_release": {"Uppertorso": (-16, 0, -6), "Head": (-14, 0, 0), "Upperarm.R": (64, 0, -8), "Lowerarm.R": (4, 0, 0),
                      "Upperarm.L": (-10, 0, 12), "Lowerarm.L": (10, 0, 0)},
    # looking straight up from the bottom of the well, one hand reaching up
    "look_up_reach": {"Uppertorso": (12, 0, 0), "Head": (40, 0, 0), "Upperarm.R": (172, 0, -10), "Lowerarm.R": (8, 0, 0),
                      "Upperarm.L": (30, 0, 24), "Lowerarm.L": (40, 0, 0)},
    "look_up": {"Uppertorso": (10, 0, 0), "Head": (40, 0, 0), "Upperarm.R": (20, 0, -20), "Lowerarm.R": (30, 0, 0),
                "Upperarm.L": (20, 0, 20), "Lowerarm.L": (30, 0, 0)},
    # hanging on to a rope with both hands overhead (being pulled up)
    "hang_both": {"Uppertorso": (4, 0, 0), "Head": (20, 0, 0), "Upperarm.R": (174, 0, 4), "Lowerarm.R": (6, 0, 0),
                  "Upperarm.L": (174, 0, -4), "Lowerarm.L": (6, 0, 0),
                  "Upperleg.R": (14, 0, 0), "Lowerleg.R": (-24, 0, 0), "Upperleg.L": (-4, 0, 0), "Lowerleg.L": (-10, 0, 0)},
    # holding a sheet of paper up at chest height with both hands, showing it off
    "hold_up_both": {"Uppertorso": (-3, 0, 0), "Head": (-2, 0, 0), "Upperarm.R": (86, 0, 18), "Lowerarm.R": (38, 0, 0),
                     "Upperarm.L": (86, 0, -18), "Lowerarm.L": (38, 0, 0)},
    # hand on the chest (making a speech)
    "hand_chest": {"Uppertorso": (4, 0, 0), "Head": (6, 0, 0), "Upperarm.R": (40, 0, 30), "Lowerarm.R": (112, 0, 0),
                   "Upperarm.L": (0, 0, 8)},
    # cutting with big garden shears held in front with both hands
    "shears": {"Uppertorso": (-8, 0, 0), "Head": (-10, 0, 0), "Upperarm.R": (58, 0, 8), "Lowerarm.R": (30, 0, 0),
               "Upperarm.L": (58, 0, -8), "Lowerarm.L": (30, 0, 0)},
    # showing off: fists on the hips, chest out
    "hands_hips": {"Uppertorso": (6, 0, 0), "Head": (6, 0, 0), "Upperarm.R": (-10, 0, -34), "Lowerarm.R": (96, 0, 0),
                   "Upperarm.L": (-10, 0, 34), "Lowerarm.L": (96, 0, 0)},
    # strut walk with arms swinging wide (cocky)
    "strut": {"Uppertorso": (5, 0, 0), "Head": (6, 0, 0), "Upperarm.R": (0, 0, -16), "Lowerarm.R": (16, 0, 0),
              "Upperarm.L": (0, 0, 16), "Lowerarm.L": (16, 0, 0), "Lowerleg.R": (-14, 0, 0), "Lowerleg.L": (-14, 0, 0)},
    # one finger poking forward at someone at chest height
    "poke_r": {"Uppertorso": (-6, 0, 8), "Head": (-2, 0, 0), "Upperarm.R": (74, 0, 6), "Lowerarm.R": (10, 0, 0),
               "Upperarm.L": (0, 0, 8)},
    # hands together begging ("come on, just one!")
    "beg": {"Uppertorso": (-8, 0, 0), "Head": (-6, 0, 6), "Upperarm.R": (58, 0, 22), "Lowerarm.R": (92, 0, 0),
            "Upperarm.L": (58, 0, -22), "Lowerarm.L": (92, 0, 0)},
    # holding something up with the right hand at shoulder height (the wallet)
    "show_r": {"Uppertorso": (2, 0, 0), "Head": (0, 0, 0), "Upperarm.R": (62, 0, -18), "Lowerarm.R": (72, 0, 0),
               "Upperarm.L": (0, 0, 8)},
})
POSE_MOTION.update({
    "strut": [("Upperleg.R", 0, 24, 1.6), ("Upperleg.L", 0, -24, 1.6), ("Lowerleg.R", 0, 12, 1.6), ("Lowerleg.L", 0, -12, 1.6),
              ("Upperarm.R", 0, -24, 1.6), ("Upperarm.L", 0, 24, 1.6), ("Uppertorso", 2, 6, 1.6)],
    "panting": [("Uppertorso", 0, 4, 2.8), ("Head", 0, 3, 2.8)],
    "pat_pockets": [("Lowerarm.R", 0, 16, 3.2), ("Lowerarm.L", 0, -16, 3.2)],
    "pull_rope": [("Uppertorso", 0, 7, 1.3), ("Upperarm.R", 0, -10, 1.3), ("Upperarm.L", 0, -10, 1.3)],
    "shears": [("Lowerarm.R", 0, 12, 3.0), ("Lowerarm.L", 0, -12, 3.0)],
    "hand_on_head_r": [("Upperarm.R", 2, 8, 2.2), ("Lowerarm.R", 0, 8, 2.2)],
    "balance": [("Uppertorso", 1, 6, 0.9), ("Upperarm.R", 2, 10, 0.9), ("Upperarm.L", 2, 10, 0.9)],
    "look_up_reach": [("Upperarm.R", 2, 10, 2.0)],
    "hang_both": [("Upperleg.R", 0, 14, 1.8), ("Upperleg.L", 0, -14, 1.8)],
    "deep_breath": [("Uppertorso", 0, 2, 0.7)],
    "beg": [("Lowerarm.R", 0, 6, 3.0), ("Lowerarm.L", 0, 6, 3.0)],
})
