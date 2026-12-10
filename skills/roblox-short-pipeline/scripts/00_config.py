"""Shared settings for Roblox Video 5 ("I jumped inside a volcano"). Every other script exec()s this file."""
# BUILD_TAG = v5-00-a
import os

ROOT = r"D:\Nexe"
VIDEO = os.path.join(ROOT, "Roblox Video 5")
SHORT = os.path.join(VIDEO, "08_short")
SCRIPTS = os.path.join(SHORT, "scripts")
TEX = os.path.join(SHORT, "tex")
RENDERS = os.path.join(SHORT, "renders")
CAST_BLEND = os.path.join(SHORT, "cast.blend")
FPS = 30

# Cast: StyleV2 restyled characters (D:\\Nexe\\characters\\<Name>\\<Name>_StyleV2.blend), swapped into short.blend by
# 01b_v5_swap_styleV2.py (animation kept). cast.blend = StyleV2; cast_v4look.blend = the Video 4 look. tex/ (expr_map,
# faces_seq incl. 401+ expressions) still comes from Video 4: StyleV2 Narrator's own faces_seq has no expression frames.
CAST_SOURCE = os.path.join(ROOT, r"Roblox Video 4\08_short")

CAST = ["Narrator", "Max", "Mom"]
LABELS = {}
ROLES = {
    "Narrator": "jumps into the volcano, swims the lava, grabs the fire pearl and plugs the crack; lands orange",
    "Max": "stuck in hardened lava at the bottom; counts down the minutes; bribes the octopus with chips; scream blasts the bats",
    "Mom": "back door at the end - 'Why are you orange?'",
}
CREATURES = ["LavaFish (many, flame tails)", "LavaOctopus (arms crossed, takes the chips)", "FlameBats (swarm)", "LavaKingFace (stone face over the cave door)"]
SPACING = 1.6

SETS_BLEND = os.path.join(SHORT, "sets.blend")
ASSETS = os.path.join(SHORT, "assets")
# Outdoor sets sit far from the indoor ones so their big ground planes never overlap them.
SETS = {"VolcanoTop": -1000, "LavaSea": 100, "CaveEntrance": 200, "SinkingRocks": 300, "PearlChamber": 400, "Backyard": 1500}
SHOT_LOCATIONS = {"Volcano mouth": "VolcanoTop", "Inside the lava": "LavaSea", "Stone-face cave door": "CaveEntrance",
                  "Sinking rock floor / bat tunnel": "SinkingRocks", "Pearl chamber + ceiling crack": "PearlChamber",
                  "Flight over town / backyard trampoline": "Backyard"}

# Power / story FX: one unique look per moment, never repeated (filled in at the FX step).
STORY_FX = {}


def hex_rgb(h):
    def lin(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return tuple(lin(int(h[i:i + 2], 16)) for i in (0, 2, 4))
