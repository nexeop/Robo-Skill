"""Video 5 additions to the pose library ("I jumped inside a volcano"). exec'd after 21b_v4_poses.py by 24_animate.py
and 47_performance.py. Swimming uses the root pitch (-80 = prone, head along +Y) plus these upper-body poses; the
stroke / flail / wave cycles live in POSE_MOTION so the idle pass animates them.

Rig facts: faces +Y. Upperarm +X raises it forward; R out = -Z, L out = +Z. Lowerarm bends +X only, Lowerleg -X only.
Uppertorso X+ = lean back; Head X+ = look up.
"""
# BUILD_TAG = v5-21b-d
POSES.update({
    # in the lava
    "swim": {"Head": (38, 0, 0), "Upperarm.R": (168, 0, -14), "Lowerarm.R": (10, 0, 0), "Upperarm.L": (96, 0, 26),
             "Lowerarm.L": (20, 0, 0), "Upperleg.R": (14, 0, 0), "Lowerleg.R": (-22, 0, 0), "Upperleg.L": (-12, 0, 0),
             "Lowerleg.L": (-8, 0, 0)},
    "swim_up": {"Head": (22, 0, 0), "Upperarm.R": (176, 0, -10), "Upperarm.L": (176, 0, 10),
                "Upperleg.R": (10, 0, 0), "Lowerleg.R": (-18, 0, 0), "Upperleg.L": (-10, 0, 0), "Lowerleg.L": (-6, 0, 0)},
    "tread": {"Upperarm.R": (28, 0, -48), "Lowerarm.R": (25, 0, 0), "Upperarm.L": (28, 0, 48), "Lowerarm.L": (25, 0, 0),
              "Upperleg.R": (16, 0, 0), "Lowerleg.R": (-36, 0, 0), "Upperleg.L": (-6, 0, 0), "Lowerleg.L": (-16, 0, 0)},
    "relax_float": {"Uppertorso": (20, 0, 0), "Head": (14, 0, 0), "Upperarm.R": (158, 0, -38), "Lowerarm.R": (95, 0, 0),
                    "Upperarm.L": (158, 0, 38), "Lowerarm.L": (95, 0, 0), "Upperleg.R": (30, 0, 0), "Lowerleg.R": (-10, 0, 0),
                    "Upperleg.L": (34, 0, 0), "Lowerleg.L": (-6, 0, 0)},
    "falling": {"Uppertorso": (-6, 0, 0), "Head": (16, 0, 0), "Upperarm.R": (150, 0, -55), "Upperarm.L": (150, 0, 55),
                "Upperleg.R": (40, 0, 0), "Lowerleg.R": (-62, 0, 0), "Upperleg.L": (8, 0, 0), "Lowerleg.L": (-28, 0, 0)},
    "dive_up": {"Head": (8, 0, 0), "Upperarm.R": (180, 0, -4), "Upperarm.L": (180, 0, 4)},
    # Max stuck in the hardened lava, waving both arms
    "wave_both": {"Head": (6, 0, 0), "Upperarm.R": (158, 0, -42), "Lowerarm.R": (10, 0, 0), "Upperarm.L": (158, 0, 42),
                  "Lowerarm.L": (10, 0, 0)},
    # SH07 hand-grab, solved numerically on the evaluated arm meshes (hand gap 2-6 cm): Buzz on the mound edge
    # (y -0.60) leaning in, Max reaching up out of the hardened lava
    "grab_down_both": {"Uppertorso": (-35, 0, 0), "Upperarm.R": (76, 0, -8), "Upperarm.L": (76, 0, 8)},
    # pulling keeps the solved grab (any lean change breaks the hand contact); the strain is a tremble + head back
    "pull_up_both": {"Uppertorso": (-35, 0, 0), "Head": (14, 0, 0), "Upperarm.R": (76, 0, -8), "Upperarm.L": (76, 0, 8)},
    "reach_up_both": {"Uppertorso": (-5, 0, 0), "Head": (14, 0, 0), "Upperarm.R": (134, 0, -2), "Upperarm.L": (134, 0, 2)},
    "reach_both_fwd": {"Uppertorso": (-6, 0, 0), "Upperarm.R": (92, 0, -8), "Upperarm.L": (92, 0, 8)},
    "pull_hands": {"Uppertorso": (16, 0, 0), "Head": (-6, 0, 0), "Upperarm.R": (74, 0, -6), "Upperarm.L": (74, 0, 6),
                   "Upperleg.R": (28, 0, 0), "Lowerleg.R": (-30, 0, 0), "Upperleg.L": (-8, 0, 0)},
    # cave
    "cover_ears": {"Uppertorso": (-6, 0, 0), "Head": (-8, 0, 0), "Upperarm.R": (164, 0, -30), "Lowerarm.R": (30, 0, 0),
                   "Upperarm.L": (164, 0, 30), "Lowerarm.L": (30, 0, 0)},
    "point_up": {"Head": (24, 0, 0), "Upperarm.R": (170, 0, -12), "Upperarm.L": (10, 0, 10)},
    "count_up": {"Upperarm.R": (148, 0, -22), "Lowerarm.R": (20, 0, 0), "Upperarm.L": (12, 0, 10)},
    "push_up_both": {"Uppertorso": (12, 0, 0), "Head": (34, 0, 0), "Upperarm.R": (178, 0, -6), "Upperarm.L": (178, 0, 6),
                     "Upperleg.R": (12, 0, 0), "Lowerleg.R": (-20, 0, 0)},
    "hold_pearl": {"Head": (-6, 0, 0), "Upperarm.R": (64, 0, -6), "Lowerarm.R": (60, 0, 0), "Upperarm.L": (58, 0, 14),
                   "Lowerarm.L": (66, 0, 0)},
    # legs straddle Buzz's head (QA: legs at +-10 deg went 13 cm into his head)
    "sit_on_head": {"Upperarm.R": (40, 0, -40), "Upperarm.L": (40, 0, 40), "Upperleg.R": (88, 0, -38),
                    "Lowerleg.R": (-85, 0, 0), "Upperleg.L": (88, 0, 38), "Lowerleg.L": (-85, 0, 0)},
})

POSE_MOTION.update({
    "swim": [("Upperarm.R", 0, -34.0, 1.3), ("Upperarm.L", 0, 34.0, 1.3), ("Upperleg.R", 0, 14.0, 2.6),
             ("Upperleg.L", 0, -14.0, 2.6)],
    "swim_up": [("Upperarm.R", 2, -22.0, 1.5), ("Upperarm.L", 2, 22.0, 1.5), ("Upperleg.R", 0, 14.0, 2.8),
                ("Upperleg.L", 0, -14.0, 2.8)],
    "tread": [("Upperarm.R", 2, 14.0, 1.1), ("Upperarm.L", 2, -14.0, 1.1), ("Upperleg.R", 0, 12.0, 1.4),
              ("Upperleg.L", 0, -12.0, 1.4)],
    "falling": [("Upperarm.R", 2, 26.0, 3.0), ("Upperarm.L", 2, -26.0, 3.2), ("Upperleg.R", 0, 22.0, 2.6),
                ("Upperleg.L", 0, -18.0, 2.4)],
    "wave_both": [("Upperarm.R", 2, 22.0, 2.6), ("Upperarm.L", 2, -22.0, 2.6)],
    "pull_hands": [("Uppertorso", 0, 5.0, 2.0)],
    "pull_up_both": [("Uppertorso", 2, 2.5, 7.0), ("Head", 2, 3.0, 6.0)],
    "cover_ears": [("Head", 2, 4.0, 5.0)],
    "count_up": [("Upperarm.R", 0, 8.0, 1.4)],
    "push_up_both": [("Uppertorso", 0, 3.0, 3.0)],
})
