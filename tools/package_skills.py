"""Package every skill as <name>.skill (a zip with the skill folder at the top) into dist/, ready to upload to Claude.
python tools/package_skills.py"""
import os
import zipfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = os.path.join(REPO, "dist"); os.makedirs(out, exist_ok=True)
for s in sorted(os.listdir(os.path.join(REPO, "skills"))):
    base = os.path.join(REPO, "skills", s)
    with zipfile.ZipFile(os.path.join(out, s + ".skill"), "w", zipfile.ZIP_DEFLATED) as z:
        for a, _, fs in os.walk(base):
            for f in fs:
                p = os.path.join(a, f)
                z.write(p, os.path.join(s, os.path.relpath(p, base)))
    print("dist/" + s + ".skill")
