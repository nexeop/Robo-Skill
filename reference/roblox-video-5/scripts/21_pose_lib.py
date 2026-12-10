"""Pose library + idle layer for the Starter Blocky Rig (FK).

Rig facts: faces +Y. Upper arm +X raises it forward; right arm out to the side is -Z,
left is +Z. Lower arm bends on +X only, lower leg on -X only.
Values are Euler XYZ in degrees per pose bone. Bones not listed stay at rest.

    exec(open(r"D:\\Nexe\\Roblox Video 5\\08_short\\scripts\\21_pose_lib.py", encoding="utf-8").read())
    pose_values("pointing_r")  -> {bone: (x, y, z)}
"""
import math

POSE_BONES = ["Hips", "Lowertorso", "Uppertorso", "Head", "Upperarm.R", "Lowerarm.R", "Upperarm.L", "Lowerarm.L",
              "Upperleg.R", "Lowerleg.R", "Upperleg.L", "Lowerleg.L"]

POSES = {
    "neutral": {"Upperarm.R": (0, 0, -4), "Upperarm.L": (0, 0, 4)},
    "proud": {"Uppertorso": (-6, 0, 0), "Head": (-10, 0, 0),
              "Upperarm.R": (-8, 0, -14), "Upperarm.L": (-8, 0, 14)},
    "pointing_r": {"Uppertorso": (0, 0, 8), "Upperarm.R": (88, 0, -6), "Upperarm.L": (0, 0, 6)},
    "pointing_l": {"Uppertorso": (0, 0, -8), "Upperarm.L": (88, 0, 6), "Upperarm.R": (0, 0, -6)},
    "shocked": {"Uppertorso": (-6, 0, 0), "Head": (-10, 0, 0),
                "Upperarm.R": (35, 0, -38), "Lowerarm.R": (75, 0, 0),
                "Upperarm.L": (35, 0, 38), "Lowerarm.L": (75, 0, 0)},
    "crying": {"Uppertorso": (10, 0, 0), "Head": (14, 0, 0),
               "Upperarm.R": (112, 0, -12), "Lowerarm.R": (70, 0, 0),
               "Upperarm.L": (112, 0, 12), "Lowerarm.L": (70, 0, 0)},
    "sitting": {"Upperleg.R": (90, 0, 0), "Lowerleg.R": (-90, 0, 0),
                "Upperleg.L": (90, 0, 0), "Lowerleg.L": (-90, 0, 0),
                "Upperarm.R": (0, 0, -12), "Upperarm.L": (0, 0, 12)},   # arms by the sides: clear of the desk
    "waving": {"Upperarm.R": (10, 0, -150), "Lowerarm.R": (25, 0, 0), "Upperarm.L": (0, 0, 6), "Head": (0, 0, 6)},
    "panicking": {"Uppertorso": (-4, 0, 0), "Head": (-12, 0, 0),
                  "Upperarm.R": (155, 0, -25), "Lowerarm.R": (25, 0, 0),
                  "Upperarm.L": (155, 0, 25), "Lowerarm.L": (25, 0, 0)},
    "laughing": {"Uppertorso": (-10, 0, 0), "Head": (-18, 0, 0),
                 "Upperarm.R": (22, 0, -12), "Lowerarm.R": (85, 0, 0),
                 "Upperarm.L": (22, 0, 12), "Lowerarm.L": (85, 0, 0)},
    "hands_up": {"Head": (-6, 0, 0), "Upperarm.R": (172, 0, -14), "Upperarm.L": (172, 0, 14)},
    # Prop holds (still from the same library)
    "holding_r": {"Upperarm.R": (45, 0, -6), "Lowerarm.R": (45, 0, 0), "Upperarm.L": (0, 0, 6)},
    "holding_up_r": {"Upperarm.R": (100, 0, -10), "Lowerarm.R": (55, 0, 0), "Upperarm.L": (0, 0, 6)},
    "grabbing_r": {"Uppertorso": (6, 0, 10), "Upperarm.R": (75, 0, -14), "Lowerarm.R": (10, 0, 0),
                   "Upperarm.L": (0, 0, 8)},
}

# Locomotion bases (the leg swing comes from POSE_MOTION below)
POSES.update({
    "running": {"Uppertorso": (8, 0, 0), "Upperarm.R": (15, 0, -8), "Lowerarm.R": (80, 0, 0),
                "Upperarm.L": (15, 0, 8), "Lowerarm.L": (80, 0, 0),
                "Upperleg.R": (8, 0, 0), "Lowerleg.R": (-32, 0, 0), "Upperleg.L": (8, 0, 0), "Lowerleg.L": (-32, 0, 0)},
    "walking": {"Upperarm.R": (0, 0, -5), "Lowerarm.R": (12, 0, 0), "Upperarm.L": (0, 0, 5), "Lowerarm.L": (12, 0, 0),
                "Lowerleg.R": (-14, 0, 0), "Lowerleg.L": (-14, 0, 0)},
    "carrying": {"Upperarm.R": (78, 0, 10), "Lowerarm.R": (18, 0, 0), "Upperarm.L": (78, 0, -10), "Lowerarm.L": (18, 0, 0)},
    "walk_carry": {"Upperarm.R": (78, 0, 10), "Lowerarm.R": (18, 0, 0), "Upperarm.L": (78, 0, -10), "Lowerarm.L": (18, 0, 0),
                   "Lowerleg.R": (-14, 0, 0), "Lowerleg.L": (-14, 0, 0)},
    "whistle": {"Upperarm.R": (128, 0, -4), "Lowerarm.R": (95, 0, 0), "Upperarm.L": (0, 0, 8), "Head": (-6, 0, 0)},
})

# Pose-specific motion on top of the still pose: (bone, axis, amplitude deg, cycles per second)
POSE_MOTION = {
    "waving": [("Lowerarm.R", 0, 22, 2.2), ("Upperarm.R", 2, 8, 2.2)],
    "panicking": [("Upperarm.R", 0, 12, 4.0), ("Upperarm.L", 0, -12, 4.0), ("Head", 2, 10, 3.0)],
    "laughing": [("Uppertorso", 0, 5, 3.5), ("Head", 0, 6, 3.5)],
    "crying": [("Uppertorso", 0, 3, 2.0), ("Head", 2, 4, 1.0)],
    "pointing_r": [("Upperarm.R", 0, 3, 1.6)],
    "pointing_l": [("Upperarm.L", 0, 3, 1.6)],
    # legs/arms in opposite phase (negative amplitude = opposite); lower legs stay on -X
    "running": [("Upperleg.R", 0, 38, 2.8), ("Upperleg.L", 0, -38, 2.8), ("Lowerleg.R", 0, 22, 2.8),
                ("Lowerleg.L", 0, -22, 2.8), ("Upperarm.R", 0, -32, 2.8), ("Upperarm.L", 0, 32, 2.8)],
    "walking": [("Upperleg.R", 0, 22, 1.7), ("Upperleg.L", 0, -22, 1.7), ("Lowerleg.R", 0, 12, 1.7),
                ("Lowerleg.L", 0, -12, 1.7), ("Upperarm.R", 0, -16, 1.7), ("Upperarm.L", 0, 16, 1.7)],
    "walk_carry": [("Upperleg.R", 0, 20, 1.6), ("Upperleg.L", 0, -20, 1.6), ("Lowerleg.R", 0, 11, 1.6),
                   ("Lowerleg.L", 0, -11, 1.6)],
    "whistle": [("Head", 0, 3, 3.0)],
}


def pose_values(name):
    return POSES[name]


def idle_offsets(t, seed, pose_name):
    """Breathing, head drift and arm sway (+ the pose's own motion), in degrees, at time t (s)."""
    s = seed * 1.7
    off = {
        "Uppertorso": (1.6 * math.sin(2 * math.pi * 0.28 * t + s), 0, 0),                      # breathing
        "Head": (2.0 * math.sin(2 * math.pi * 0.17 * t + s * 1.3),
                 0, 3.5 * math.sin(2 * math.pi * 0.11 * t + s * 0.7)),                            # head drift
        "Upperarm.R": (2.5 * math.sin(2 * math.pi * 0.23 * t + s), 0, 1.5 * math.sin(2 * math.pi * 0.19 * t + s)),
        "Upperarm.L": (2.5 * math.sin(2 * math.pi * 0.21 * t + s + 1.1), 0, -1.5 * math.sin(2 * math.pi * 0.2 * t + s)),
    }
    for bone, axis, amp, hz in POSE_MOTION.get(pose_name, []):
        v = list(off.get(bone, (0, 0, 0)))
        v[axis] += amp * math.sin(2 * math.pi * hz * t + s)
        off[bone] = tuple(v)
    return off
