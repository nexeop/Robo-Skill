---
name: "story-power-fx"
description: "Add superpower / magic / impact graphics to a Blender character Short, timed to narration words, with anticipation, one unique look per moment and no repeats."
---

# Story Power FX (Blender, scripted)

Use this skill when a Short needs power, magic or impact graphics on top of the character animation. Typical cases: someone gets a power, uses it, copies it, loses it, crashes, or something transforms. The approach comes from Roblox Video 2 (`57_power_fx.py`), and it works for any rigged blocky or toon cast.

## Rules from the client (non-negotiable)
1. **Examples are examples.** If the brief names two moments, find every moment in the script that needs graphics, not just those two.
2. **Never repeat an effect.** Each power moment gets its own look: a different shape language, colour and motion. Re-using a ring or burst on a second character counts as a repeat.
3. **Don't overuse effects.** Only use FX where the script names or uses a power, or where a physical gag lands. Quiet acting shots get nothing.
4. **Anticipation first.** Charge or build-up on the lead-in words, then the payoff on the key word. Never pop in cold.
5. **Fit the power.** Flight should look like wind and contrails, not glowing orbs. Time-stop should look cold, frozen and clock-like. Strength should be cracks and a THUD. Sleep should be a poof and Zzz.

## Workflow
1. **Read the script and timing.** Use `shots.csv` and `narration_words.json`, or the shot markers. List every moment: shot, who, the word to hit, and the frame (`round(t*fps)+1`).
2. **Make an FX plan table.** Columns: shot, trigger word, frame, effect concept, palette, and why it fits. Check the table for repeats and overuse before you build anything.
3. **Build everything in one re-runnable script** (for example `57_power_fx.py`, with a BUILD_TAG):
   - Put all objects in a dedicated collection, `FX_POWER`, and name them `PFX_<shot>_<part>`.
   - Each re-run deletes the collection's objects and the `M_PFX_*` materials, then rebuilds them.
   - Run it after animation, performance and facing passes, because it reads posed rigs and the camera.
4. **Place in world space; don't parent to rigs.** Rig scale or visibility keys would otherwise affect the FX.
   - Sample positions at the needed frame with `bone_pt`, `head_top` and `cam_pos`.
   - When something must follow a hand, use a Copy Location constraint to the bone's tail.
5. **Run the final passes** (see the closing passes under Core helpers):
   - Every FX object must end at scale 0 after its last key. Invisible-but-present objects still block camera ray checks and QA.
   - Make the first key CONSTANT so the effect cuts in hard.
6. **Check with viewport stills, not renders.** Material Preview OpenGL stills (25 %) through the shot camera on each trigger frame plus or minus a few frames, as a contact sheet; look at it before calling the job done.

## Effect catalogue (each used once per video; invent new ones beyond this)
| Moment type | Look |
|---|---|
| Gaining a power | Hand orbs plus aura shell; sparks spiral in while charging; then a camera-facing shock ring, 12 chest rays and a point light flare on the burst |
| Birthday or gift power | Star sparks stream from the candle or object into the character, then a confetti pop |
| Flight | Wind-swirl rings spin up on "fly"; dust burst and air ring at take-off; a glowing contrail draws itself from the chest; speed lines; impact ring and dust on landing |
| Time stop | Clock-face ripple; a cold blue tint card just in front of the lens; dust frozen mid-air |
| Object transform | Soft poof cloud at the swap frame, then a sleepy Zzz (or a mood text that fits the object) |
| Super speed | Afterimage copies along the dash path, plus crumbs or debris on the grab |
| Super strength | Ground cracks and strain lines while lifting; a THUD text and flying chunks (ballistic) on the drop |
| Copying a power | Scan sweep over the source, or a COPY badge flash, or comic letters dropping in one by one; pick a different one each time |
| Power running out | Empty battery blinking over the head, or sputtering black smoke puffs |
| Crash | Objects explode ballistically, then dizzy stars circle the head |
| Struggle or slip | Sweat drops flying off the head on each slip |
| Zap | Jagged lightning bolt from the fingertip |
| Rocket take-off | Flame cones from the feet, plus a crowd count popping up as text |
| Beam | Rainbow beam from the sky down to the target |
| Giant transform | Feather (or material-matched) storm bursting outward |

## Core helpers (copy into the script)
```python
import math, bmesh, bpy
from mathutils import Vector
sc = bpy.context.scene; FPS = sc.render.fps
col = bpy.data.collections.get("FX_POWER") or bpy.data.collections.new("FX_POWER")
if col.name not in sc.collection.children: sc.collection.children.link(col)
for o in list(col.objects): bpy.data.objects.remove(o, do_unlink=True)
for m in [m for m in bpy.data.materials if m.name.startswith("M_PFX_")]: bpy.data.materials.remove(m)

def material(name, rgb, strength):            # emission/transparent mix, keyable 'fade' value
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rgb, 1); em.inputs["Strength"].default_value = strength
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mix = nt.nodes.new("ShaderNodeMixShader")
    fade = nt.nodes.new("ShaderNodeValue"); fade.name = "fade"; fade.outputs[0].default_value = 0.0
    nt.links.new(fade.outputs[0], mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs["Surface"])
    m.surface_render_method = "BLENDED"; m.use_backface_culling = False
    return m

def key_fade(m, keys):
    v = m.node_tree.nodes["fade"].outputs[0]
    for f, a in keys: v.default_value = a; v.keyframe_insert("default_value", frame=f)

def key_scale(o, keys, base=(1, 1, 1)):
    for f, s in keys: o.scale = tuple(b * s for b in base); o.keyframe_insert("scale", frame=f)

def show_between(o, f_on, f_off, s=1.0):
    key_scale(o, [(f_on - 1, 0.0), (f_on, s), (f_off, s), (f_off + 1, 0.0)])

def obj(name, bm, m):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(m); o = bpy.data.objects.new(name, me); col.objects.link(o)
    o.visible_shadow = False; return o

def sphere(r, seg=16):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r); return bm

def text(name, body, size, m, extrude=0.02):
    cu = bpy.data.curves.new(name, "FONT"); cu.body = body; cu.size = size
    cu.align_x = cu.align_y = "CENTER"; cu.extrude = extrude; cu.bevel_depth = size * 0.02
    cu.materials.append(m); o = bpy.data.objects.new(name, cu); col.objects.link(o)
    o.visible_shadow = False; return o

def bone_pt(who, bone, tail=True, f=None):
    if f is not None: sc.frame_set(f)
    r = bpy.data.objects["RIG_" + who]; pb = r.pose.bones[bone]
    return r.matrix_world @ (pb.tail if tail else pb.head)

def head_top(who, f=None):
    if f is not None: sc.frame_set(f)
    ws = [bpy.data.objects[who + "_Head"].matrix_world @ Vector(c) for c in bpy.data.objects[who + "_Head"].bound_box]
    return Vector((sum(v.x for v in ws) / 8, sum(v.y for v in ws) / 8, max(v.z for v in ws)))

def face_cam(o, f):
    sc.frame_set(f); d = sc.camera.matrix_world.translation - o.location
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()

def ballistic(o, p0, v, f0, f1, step=2, g=-9.8, spin=None):   # chunks, crumbs, snacks, sweat
    for f in list(range(f0, f1, step)) + [f1]:
        t = (f - f0) / FPS
        o.location = p0 + v * t + Vector((0, 0, 0.5 * g * t * t)); o.keyframe_insert("location", frame=f)
        if spin: o.rotation_euler = tuple(s * t for s in spin); o.keyframe_insert("rotation_euler", frame=f)
```
Closing passes, run at the end of the script:
- For each scale F-curve, if the last key isn't 0, insert a 0 key one frame later with CONSTANT interpolation.
- Set the first key of every F-curve (object, plus light, curve and font data) to CONSTANT.
- Then call `frame_set(1)` and save.

In Blender 5.x, reach the F-curves through `action.layers → strips → channelbags`.

## Charge to burst recipe (gaining a power)
- **Charge** (lead-in word to key word):
  - Hand orbs grow with a flicker of plus or minus 15% every 2–3 frames.
  - The aura shell fades in and flickers.
  - 8 sparks spiral in toward the chest.
- **Burst** (key word):
  - The orbs flare to about 1.6× size, then shrink away.
  - A ring facing the camera expands to about 3× size while fading out.
  - 12 rays shoot from the chest.
  - A point light spikes, then decays over about 15 frames.
- **Colour:** use a hot core of `rgb*0.4 + 0.6`. Each character gets its own hue.


## Freeze / time-stop stories (Video 4, `scripts/57_v4_freeze_fx.py`)
When the same power fires many times (six hiccup freezes), every freeze AND every unfreeze still needs its own look.
Video 4's set, as a menu to vary from (never reuse one in the same video):
| Moment | Anticipation | Payoff | Unfreeze |
|---|---|---|---|
| Classroom | soft frost vignette creeps in from the frame edges on the lead-in word | cold-blue HUD tint; 36 dust specks stop mid-fall | the blue cracks into 15 HUD shards that fall away; dust falls again |
| Bus stop | 3 rings suck into the hero's chest during the "Hic" | white flash card + 3 rings fly out, grey-green tint | rings collapse back into him, tint pops off |
| Field | dust swirls tighten round his feet | one ground shockwave ring to 16 m, sky dims (dark teal card) | a warm ring rolls back in to his feet |
| Mall | HUD clock appears, hands wind backwards | hands whip 2 turns and overshoot-stop, amber hush | hands spin backwards, ticks shatter out of frame |
| Bedroom | soft sepia vignette closes in | old-film sepia + flickering vertical scratches | the sepia slides off sideways like a slide |
| Dinner | candle flickers harder | purple bubble swells from the hero through the room; flame + steam stop | the purple sucks back into Grandma (her hiccup) + gold star pops |
- **HUD cards:** parent planes/rings to `Dolly_Camera` (matrix_parent_inverse = identity, local z = −0.05 … −0.3, inside the camera's clip range). One card covers every cut inside the freeze window. Size them from the lens at that frame: half-height = d·(sensor/2)/lens, half-width = ×9/16 (portrait, sensor fit AUTO).
- **Alpha material with a keyable `fade` Value node** (emission ⨉ transparent mix, BLENDED). Keys on the same frame overwrite each other: a fade that ends on the frame it starts falling makes the whole hold fade linearly — always put the "hold" key at least one frame before the "out" key.
- **Hard-edged vignettes look cheap** (a sharp oval in the middle of the frame). Build a soft one from 6 stacked rings (inner radius 1 … 1.55) on one material at low alpha (0.12–0.26) under a HUD empty, and key the empty.
- **Frozen ambient motion** (steam, flame, fan, clock): drive it from an *effective time* `te(f)` that stops inside the freeze and resumes after, so it freezes and restarts exactly in sync with the characters. Give looping pieces a scale-0 key before their first shot.
- **Gag accents stay few:** scream (shout lines + the windows jitter ±2 cm), SPLAT! text + juice drops, jump streaks, a wink twinkle. Quiet shots get nothing.
- Check with viewport stills (Material Preview, 25 %) at every anticipation / payoff / unfreeze frame, through the Dolly camera.

## Pitfalls learned
- Animated `hide_viewport` can stall EEVEE renders. Show and hide FX with scale keys (and fade), never with viewport hide keys.
- Exclude `PFX_` objects from camera-search ray-blocking checks.
- A tint card in front of the lens must sit inside the camera clip start range and turn off exactly at the cut.
- Keep particle-like counts low (8–40 pieces). These are graphic accents, not simulations.
- Re-running must be idempotent: rebuild from zero, and keep a backup .blend before the first run.
- Report the result as a short table (shot, effect, frames) plus the check contact sheet.


## Video 5 FX table (`57_v5_story_fx.py`) - one look per moment
| Shot | Word | Effect |
|---|---|---|
| SH02 | splash | lava droplet crown (ballistic) + surface bulge |
| SH07 | popped (like a cork) | comic star burst + "POP!" |
| SH12 | slipped | sweat drops off the head |
| SH14 | screamed | sound-wave rings toward the bats |
| SH16 | grabbed | gold glint star + light spike on the pearl |
| SH19 | stuck | frost hexagons crawling over the ceiling |
| SH20 | burp / shot | gas puffs + "BURP!", rocket flame cones on the feet |
| SH21 | trampoline | dust puffs on the landing |
