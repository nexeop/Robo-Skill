"""Quick check frames (fast EEVEE: preview quality, like 25_preview / 26_shot_stills) for animation QA.
Renders FRAMES to OUT_DIR/<PREFIX>_<frame>.png at PCT % of 1080x1920, then restores every render setting it changed.
Optional SHEET: a PIL contact sheet (system Python) of the frames, labelled with frame number and shot.
Globals: FRAMES, OUT_DIR, PREFIX, PCT (default 30), SAMPLES (default 12), SHEET (path or None)."""
# BUILD_TAG = v4-52b-a
import json
import os
import subprocess

import bpy

sc = bpy.context.scene
R = sc.render
im = R.image_settings
FRAMES = globals().get("FRAMES", [1])
OUT = globals().get("OUT_DIR", r"D:\Nexe\Roblox Video 5\08_short\renders\checks")
PREFIX = globals().get("PREFIX", "f")
PCT = globals().get("PCT", 30)
SAMPLES = globals().get("SAMPLES", 4)          # user: EEVEE, 4 samples, raytracing off, 30 %
SHEET = globals().get("SHEET")
os.makedirs(OUT, exist_ok=True)
keep = dict(fp=R.filepath, mt=getattr(im, "media_type", None), ff=im.file_format, frame=sc.frame_current, pct=R.resolution_percentage,
            eng=R.engine, smp=sc.eevee.taa_render_samples, rt=getattr(sc.eevee, "use_raytracing", None), mb=R.use_motion_blur,
            seq=R.use_sequencer)
lib = bpy.data.collections.get("LIB_Assets")
lib_keep = lib.hide_render if lib else None
done = []
try:
    if hasattr(im, "media_type"):
        im.media_type = "IMAGE"
    im.file_format = "PNG"
    R.engine = "BLENDER_EEVEE"
    R.resolution_x, R.resolution_y, R.resolution_percentage = 1080, 1920, PCT
    sc.eevee.taa_render_samples = SAMPLES
    if keep["rt"] is not None:
        sc.eevee.use_raytracing = False
    R.use_motion_blur = False
    R.use_sequencer = False
    if lib:
        lib.hide_render = True
    sc.camera = bpy.data.objects["Dolly_Camera"]
    for f in FRAMES:
        sc.frame_set(f)
        R.filepath = os.path.join(OUT, f"{PREFIX}_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        done.append(R.filepath)
finally:
    R.filepath = keep["fp"]
    if keep["mt"] is not None:
        im.media_type = keep["mt"]
    try:
        im.file_format = keep["ff"]
    except Exception:
        pass
    R.resolution_percentage = keep["pct"]; R.engine = keep["eng"]; sc.eevee.taa_render_samples = keep["smp"]
    if keep["rt"] is not None:
        sc.eevee.use_raytracing = keep["rt"]
    R.use_motion_blur = keep["mb"]; R.use_sequencer = keep["seq"]
    if lib:
        lib.hide_render = lib_keep
    sc.frame_set(keep["frame"])
marks = sorted(sc.timeline_markers, key=lambda m: m.frame)
labels = []
for f in FRAMES:
    sh = [m.name for m in marks if m.frame <= f]
    labels.append(f"{sh[-1] if sh else ''}  f{f}")
sheet = None
if SHEET and done:
    code = ("import sys,json\nfrom PIL import Image, ImageDraw, ImageFont\n"
            "files, labels, out = json.loads(sys.argv[1]), json.loads(sys.argv[2]), sys.argv[3]\n"
            "ims=[Image.open(f).convert('RGB') for f in files]\nw,h=ims[0].size\ncols=min(6,len(ims))\nrows=(len(ims)+cols-1)//cols\n"
            "S=Image.new('RGB',(cols*w,rows*(h+30)),(24,24,24))\nd=ImageDraw.Draw(S)\n"
            "try:\n f=ImageFont.truetype('arialbd.ttf',20)\nexcept Exception:\n f=ImageFont.load_default()\n"
            "for i,(im,l) in enumerate(zip(ims,labels)):\n x,y=(i%cols)*w,(i//cols)*(h+30)\n S.paste(im,(x,y+30))\n d.text((x+8,y+4),l,fill=(255,220,90),font=f)\n"
            "S.save(out)\nprint(out)\n")
    p = subprocess.run(["python", "-c", code, json.dumps(done), json.dumps(labels), SHEET], capture_output=True, text=True, timeout=120)
    sheet = p.stdout.strip() or p.stderr[-400:]
result = {"done": len(done), "sheet": sheet}
