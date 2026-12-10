# BUILD_TAG = v1-61-a
"""Video 1 hand props (PROP_* empties parented to a hand bone + their child meshes / text): visibility was keyed only
on hide_render of some objects, so in the viewport / playblast every prop showed in every shot (e.g. the 10s timer
and both lunch bags in the narrator's hands everywhere) and PROP_Timer10_Text had no keys at all (visible in renders
in every shot). Now: the prop is visible exactly where its root was render-visible before; visibility is driven by
the ROOT's scale (0 = hidden, CONSTANT keys) which the children inherit in viewport AND render; the static
hide_render / hide_viewport flags and their keys are cleared on the root and all children."""
import bpy

sc = bpy.context.scene
F0, F1 = sc.frame_start, sc.frame_end
rep = {}


def bag(o):
    ad = o.animation_data
    if not ad or not ad.action:
        return None
    for l in ad.action.layers:
        for s in l.strips:
            for cb in s.channelbags:
                if cb.slot == ad.action_slot:
                    return cb


roots = [o for o in bpy.data.objects if o.name.startswith("PROP_") and o.parent and o.parent.type == "ARMATURE"]
# 1. sample the intended visibility (root render flag and existing scale) for every frame
vis = {o.name: [] for o in roots}
base = {}
for f in range(F0, F1 + 1):
    sc.frame_set(f)
    for o in roots:
        s = o.scale.x
        if s > 1e-4:
            base[o.name] = max(base.get(o.name, 0), s)
        vis[o.name].append((not o.hide_render) and s > 1e-4)
# 2. rebuild
for o in roots:
    objs = [o] + list(o.children_recursive)
    for x in objs:
        cb = bag(x)
        if cb:
            for fc in [fc for fc in cb.fcurves if fc.data_path in ("hide_render", "hide_viewport")]:
                cb.fcurves.remove(fc)
        x.hide_render = False; x.hide_viewport = False
    cb = bag(o)
    if cb:
        for fc in [fc for fc in cb.fcurves if fc.data_path == "scale"]:
            cb.fcurves.remove(fc)
    b = base.get(o.name, o.scale.x or 1.0)
    v = vis[o.name]
    ranges = []
    prev = None
    for i, on in enumerate(v):
        f = F0 + i
        if on != prev:
            o.scale = (b, b, b) if on else (0.0, 0.0, 0.0)
            o.keyframe_insert("scale", frame=f)
            if on:
                ranges.append([f, f])
            prev = on
        if on:
            ranges[-1][1] = f
    cb = bag(o)
    for fc in cb.fcurves:
        if fc.data_path == "scale":
            for k in fc.keyframe_points:
                k.interpolation = "CONSTANT"
    rep[o.name] = ranges
sc.frame_set(1)
result = rep
