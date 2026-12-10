"""Visibility fix (Video 2): things keyed on/off with hide_render (hand props, the table cake / mug / cookie while held,
the teacher's desk -> pillow swap, the giant pillow, countdown digits, lightning) were right in renders but always
visible in the viewport (hide_viewport is never animated - it can stall EEVEE renders). This mirrors every hide_render
window onto a scale key (scale 0 while hidden, CONSTANT), so the viewport/playblast shows exactly what the render shows.
Run after 24_animate.py and 57_power_fx.py (98_run_after_search.py does). Re-runnable."""
# BUILD_TAG = v4-24b-c
import bpy

sc = bpy.context.scene
TAG = "vis_scale"


def fcurves(idb):
    ad = idb.animation_data
    if not ad or not ad.action:
        return []
    out = []
    for layer in ad.action.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                out += list(cb.fcurves)
    return out


def channelbag(o):
    a = o.animation_data.action
    return a.layers[0].strips[0].channelbags[0]


# (Video 3 has no set-piece swaps here: 24_animate keys every hide_render window itself)


def hidden_windows(o, f_end):
    fc = next((fc for fc in fcurves(o) if fc.data_path == "hide_render"), None)
    if not fc:
        return None
    keys = sorted((int(round(k.co.x)), k.co.y > 0.5) for k in fc.keyframe_points)
    wins, start = [], None
    state = keys[0][1]
    if state:
        start = -100000
    for f, hid in keys:
        if hid and start is None:
            start = f
        elif not hid and start is not None:
            wins.append((start, f)); start = None
    if start is not None:
        wins.append((start, f_end + 100000))
    return wins


f_end = sc.frame_end
done = {}
cands = [o for o in bpy.data.objects if any(fc.data_path == "hide_render" for fc in fcurves(o))]
tops = [o for o in cands if not (o.parent and o.parent in cands)]
for o in tops:
    wins = hidden_windows(o, f_end)
    if not wins:
        continue
    o.hide_viewport = False
    for c in o.children_recursive:
        c.hide_viewport = False
    base = tuple(o.get(TAG + "_base", tuple(o.scale)))
    o[TAG + "_base"] = base
    scf = [fc for fc in fcurves(o) if fc.data_path == "scale"]
    # sample the existing scale animation (or the static scale) before editing
    orig = lambda f, i: (next(fc for fc in scf if fc.array_index == i).evaluate(f) if scf else base[i])
    samples = {}
    for a, b in wins:
        for f in (a - 1, b):
            if -1000 < f < f_end + 1000:
                samples[f] = [orig(f, i) for i in range(3)]
    if not o.animation_data:
        o.animation_data_create()
    for a, b in wins:
        if a > -1000:
            o.scale = samples[a - 1]; o.keyframe_insert("scale", frame=a - 1)
        o.scale = (0.0, 0.0, 0.0); o.keyframe_insert("scale", frame=max(a, 0))
        if b < f_end + 1000:
            o.scale = samples[b]; o.keyframe_insert("scale", frame=b)
    for fc in fcurves(o):
        if fc.data_path != "scale":
            continue
        for k in fc.keyframe_points:
            f = int(round(k.co.x))
            if any(f == a - 1 or (a <= f < b) for a, b in wins):
                k.interpolation = "CONSTANT"
        fc.update()
    done[o.name] = wins[:4]
sc.frame_set(1)
bpy.ops.wm.save_mainfile()
result = {"objects": len(done), "sample": dict(list(done.items())[:12])}
