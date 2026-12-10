"""Camera cleanup (Video 2): the Dolly Camera Rig gets exactly two keys per shot.
Key 1 on the shot's first frame, key 2 on its last frame (the frame before the cut), with the values 33_dolly_camera
had there - so each shot keeps its slight push-in / arc / roll / lens move as one smooth ease between the two keys,
and nothing in between. The last key of every shot is CONSTANT, so the cut is clean.
Backs the old action up as <action>_PRE33B (once). Run after 33_dolly_camera.py (and again whenever 33 is re-run)."""
# BUILD_TAG = v4-33b-a
import bpy

sc = bpy.context.scene
rig = bpy.data.objects["Dolly_Rig"]
act = rig.animation_data.action
if act.name + "_PRE33B" not in bpy.data.actions:
    bk = act.copy(); bk.name = act.name + "_PRE33B"; bk.use_fake_user = True


def fcurves(a):
    out = []
    for layer in a.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                out += list(cb.fcurves)
    return out


marks = sorted(sc.timeline_markers, key=lambda m: m.frame)
shots = [(m.frame, (marks[i + 1].frame - 1) if i + 1 < len(marks) else sc.frame_end) for i, m in enumerate(marks)]
fcs = fcurves(act)
# sample the existing move at each shot's first and last frame before touching anything
vals = {id(fc): [(f0, fc.evaluate(f0), f1, fc.evaluate(f1)) for f0, f1 in shots] for fc in fcs}
before = sum(len(fc.keyframe_points) for fc in fcs)
for fc in fcs:
    while len(fc.keyframe_points):
        fc.keyframe_points.remove(fc.keyframe_points[0], fast=True)
    for f0, v0, f1, v1 in vals[id(fc)]:
        k0 = fc.keyframe_points.insert(f0, v0, options={"FAST"})
        k0.interpolation = "BEZIER"; k0.easing = "AUTO"
        k1 = fc.keyframe_points.insert(f1, v1, options={"FAST"})
        k1.interpolation = "CONSTANT"                 # hold to the cut
    for k in fc.keyframe_points:
        k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"
    fc.update()
after = sum(len(fc.keyframe_points) for fc in fcs)
sc.frame_set(1)
bpy.ops.wm.save_mainfile()
result = {"shots": len(shots), "fcurves": len(fcs), "keys_before": before, "keys_after": after,
          "keys_per_curve": after // max(1, len(fcs))}
