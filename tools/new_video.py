"""Start a new Roblox Short: python tools/new_video.py 6   (run from the repo folder, on the PC with D:\Nexe)

Creates D:\Nexe\Roblox Video <N>\ with 02_script, 03_audio, 04_blender\scripts, 08_short\scripts, Claude outputs;
copies every pipeline script from reference/roblox-video-5/scripts and rewrites "Roblox Video 5" -> "Roblox Video <N>"
inside them; copies the expression/mouth textures (assets/tex) to 08_short\tex if they are not there yet.
Then put script.txt in 02_script and narration.mp3 in 03_audio and follow README.md from step 1.
"""
import os
import shutil
import sys

ROOT = os.environ.get("NEXE_ROOT", r"D:\Nexe")
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
n = sys.argv[1] if len(sys.argv) > 1 else input("Video number: ").strip()
V = os.path.join(ROOT, f"Roblox Video {n}")
for d in ("02_script", "03_audio", r"04_blender\scripts", r"08_short\scripts", "Claude outputs"):
    os.makedirs(os.path.join(V, d), exist_ok=True)
src = os.path.join(REPO, "reference", "roblox-video-5", "scripts")
for f in os.listdir(src):
    t = open(os.path.join(src, f), encoding="utf-8").read().replace("Roblox Video 5", f"Roblox Video {n}")
    dst = os.path.join(V, r"04_blender\scripts" if f == "align_words.py" else r"08_short\scripts", f)
    open(dst, "w", encoding="utf-8").write(t)
tex = os.path.join(V, "08_short", "tex")
if not os.path.isdir(tex):
    shutil.copytree(os.path.join(REPO, "assets", "tex"), tex)
print("Ready:", V)
print("Next: copy your script to 02_script\\script.txt and the voiceover to 03_audio\\narration.mp3, then README step 1.")
