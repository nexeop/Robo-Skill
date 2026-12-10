---
name: "voiceover-camera-animation"
description: "Animate a Blender Dolly_Rig camera for a narrated Short so each shot moves on the voiceover words (reveals, push-ins, orbits, follows), in the style of the Roblox Video 2 hand animation."
---

# Voiceover-driven camera animation (Dolly_Rig, Blender 5.x)

Use this skill when a Short has shot markers plus a word-timed voiceover (`narration_words.json`), and the camera must move *with the story*. It also covers analysing a hand-animated camera from another .blend so it can be matched.

The reference is the user's hand-keyed camera in `D:\Nexe\Roblox Video 2\08_short\short.blend` (25 shots, 79 s, 30 fps). Everything below was measured from it. Matching it is the quality bar.

## Core rules (learned from the reference)
1. **The camera moves to the word.** Every in-between key sits on a VO word onset: on average 2 frames off, rounded to tidy frame numbers (…, 135, 150, 255, 1390). Key the word that *names* the thing the camera reveals or follows.
2. **Moves are big and readable.**
   - The camera travels 30–100%+ of its distance to the subject.
   - Orbits sweep 40–90°.
   - A 5–10% creep is NOT this style. Use near-static only for explanatory or dialogue beats (about 1 in 5 shots), with a slow 10–15% push.
3. **Every move shows something the VO names:**
   - **Pull-back reveal:** start tight on the character, end on the story object. Examples: the timer sign, the bus overhead, the giant balloon.
   - **Push-in on the key word:** start wide, land in a medium close-up (MCU) on the subject or the transformed object.
   - **Orbit:** aim locked on the subject while the camera arcs 40–90°. Use for group scenes, character intros and the ending shot.
   - **Truck/follow:** the camera travels alongside a moving character. Or it travels through a room and lands on the last person the line names ("even our teacher…").
   - **Vertical follow:** tilt the aim up or down with flight or falling, or crane the camera up or down ("pulled him up into the sky", "pointed down at our teacher").
   - **Hold, then move:** stay still until a dialogue word ("he said…"), then dolly in.
   - **Dolly zoom:** once per video at most. The camera pulls far away while the lens zooms in (about 14 → 30 mm).
4. **The aim and the camera have separate jobs.**
   - The Aim bone stays on the subject and the Camera bone travels, which gives parallax.
   - Move the aim only to follow vertical action or to hand over to a new subject.
5. **Lens:**
   - Normal range is 22–40 mm.
   - Use an extreme wide punch (8–13 mm) only for scale reveals (bus, balloon), keyed on the reveal word.
   - Default gentle zoom: start the lens at 0.96× its end value.
6. **Speed shape:**
   - Push-ins: start fast and settle (ease-out).
   - Reveals: accelerate into the final composition.
   - All keys are Bezier, AUTO_CLAMPED.
   - Shape a hero reveal's handles by hand with ALIGNED handles if it needs it.
7. **Height:**
   - Normal: 1.2–2.1 m, looking down 5–15°.
   - Hero or "up into the sky" beats: go low, 0.4–0.9 m, looking up.
   - Aerials: high, with a 35–57° down tilt.
8. **Roll:** a tiny alternating drift of ±0.8° (±0.014 rad) on Camera_Offset Y, start to end. Never more.
9. **Cuts:** one continuous camera per shot. Key the first and last frame of every shot, plus 0–5 word keys between. Hard cut on the marker, with no blend across the cut.
10. **The last frame of a shot is a composed frame.** The subject is fully in frame, with no cropped heads or limbs.
11. **What the VO names is the subject of that key.** On the word, centre that thing (tuft, ponytail, backpack, curl, drawing, ruler, the well) and frame it large. Never crop it, and never zoom so far that its owner or its context is lost: frame the object plus its owner's head.

## Composition (learned from the user's hand corrections, Roblox Video 3)
The user re-keyed 18 of 24 shots after the automatic pass. Measured differences, which are now the defaults:
- **Close-ups (head, hair or prop, no full body): the subject sits in the UPPER part of the portrait frame, not dead centre.**
  - Focus centre at about 0.60 of the frame height (0.56 to 0.66), so the top of the head or hair is at about 0.70.
  - Headroom (space above the subject) is 0.25 to 0.33 of the frame. The auto pass gave 0.38 to 0.43, which left empty sky above the hair.
  - Do it by dropping the aim about 0.15 to 0.30 m below the subject's centre, to the chin or upper chest. Formula: aim = centre − up × ((0.60 − 0.5) × 2 × tan_half_v × D).
  - When a tall prop shares the frame (the ruler), the top can go to about 0.88.
  - Full bodies, groups and wides stay centred at 0.5.
- **Camera height for close-ups is eye level, or slightly below for hero lines.**
  - Camera height = subject eye height −0.3 to +0.1 m, tilt −7° to +12°.
  - For strong statements ("bravest kid", "biggest lie", "didn't grow one inch"), use a slight low angle (−3° to −7°).
  - The user lowered every high-angle close-up (20 to 45°) the auto pass produced. Only go high when the VO asks for it ("you can see my head" gets a top view; establishing and aerial shots).
- **Size:**
  - Head CU: head 20 to 26% of frame height (fill ≤ 0.28). The user pulled the tightest CUs back, from 0.26 to 0.15.
  - Object mention: object plus owner's head fills 45 to 60%.
  - Reveal or wide: subject 15 to 40%, and don't push the camera further than needed. The user brought several wides 25 to 40% closer.
  - Something important (the hair down to his shoes) must be shown whole: pull back rather than crop it.
- **Off-centre two-shots.** With two subjects, put the one speaking or acting near the centre and the other to the side. The user had them at x ≈ 0.55 to 0.75, not with their union centred. When a character emerges from or acts on a prop (Max climbing out of the well), aim at the character, not at character plus prop.
- **Big orbits travel on an arc.** When two consecutive keys are more than 60° apart, add an in-between key on the arc at the same distance and about 0.3 m higher. Never let the straight chord between keys cut close to or through the subject. (The user added this by hand in the backpack orbit.)
- **"At the bottom / way down" means dive.** For something deep down (Max at the bottom of the well), dive the camera down the shaft close to the subject on the mention, hold, then rise back up. For "grabbed on", drop toward him again. A slow crane is not enough. Add a few cm of x/y drift so a straight-down shot isn't perfectly rigid.
- **Camera clip start** about 0.01 for close moves.
- **Fallback order when a key is blocked:** try other azimuths first (±15, ±30, ±45, ±60, ±90°), then a slightly smaller fill, then a slightly lower angle. Raise the camera last. The user rejected the high-angle fallbacks.

## Rig facts (Dolly_Rig from the Camera Rigs add-on)
- **Object:** `Dolly_Rig` (armature, at the world origin). The camera is `Dolly_Camera`, parented to the bone `Camera_Offset`.
- **Bones:**
  - `Root`.
  - `Camera`: rest head (0, 0, 1.7). It has a Track To constraint to `Aim`.
  - `Aim`: rest head (0, 10, 1.7).
  - `Camera_Offset`: carries the roll.
- **World positions from the keyed location values:**
  - Camera world = (loc.x, loc.y, loc.z + 1.7).
  - Aim world = (loc.x, loc.y + 10, loc.z + 1.7).
- **Lens:** key `pose.bones["Camera"]["lens"]`. Drivers copy it to `Dolly_Camera.data.lens` (`focus_distance` and `aperture_fstop` the same way). Never key the camera data directly.
- **Channels to key:**
  - `pose.bones["Camera"].location` (3)
  - `pose.bones["Aim"].location` (3)
  - `pose.bones["Camera"]["lens"]`
  - `pose.bones["Camera_Offset"].rotation_euler[1]` (roll)
- **F-curve access in Blender 5.x:** `action.layers → strips → channelbags`, using the channelbag whose `slot == ad.action_slot`. Note `ActionSlot` has `.identifier`, not `.name`.
- **Before overwriting:** back the action up as `<action>_PRE<step>` with `use_fake_user = True`.

## Workflow
1. **Gather timing.**
   - Markers give shot ranges.
   - From `narration_words.json`, each word's frame is `round(start * fps) + 1`.
   - Use `build.json` for each shot's characters, positions and props.
   - Print each shot's words with their frames.
2. **Write a camera plan table before keying.** Columns: shot | move type | trigger word(s) and frames | start framing → end framing | lens | height.
   - Pick the move from the rules above, so the camera reveals what the line names.
   - Vary the move types across neighbouring shots.
   - Use one dolly zoom and one or two extreme-wide punches per video at most.
   - Show the user the plan when they asked to approve it first.
3. **Compute the poses from scene data, never guess them (frame-to-fit).**
   - Each key says WHAT it frames. Use a focus list such as `head:Max`, `body:Coach`, `obj:Max_HairBackpack`, plus fill, azimuth offset, elevation and lens.
   - Per key frame, take the union bounding box of the visible focus objects. Skip hidden or zero-scale objects, and anything over 3 m in a body.
   - **Distance:** choose it so the focus fills `fill` of the frame HEIGHT. Width is only kept under 0.88, because in a portrait frame a fill measured on width makes heads far too small.
   - **Aim:** the focus centre, then apply the composition rules above (close-ups sit at 0.60).
   - **Direction:** azimuth relative to the shot's tested base camera, plus elevation.
   - **Dolly zoom:** keep fill fixed and change the lens; the distance follows automatically.
   - Use explicit camera and aim positions only where frame-to-fit can't work, such as top-down shots inside a shaft or a set crowded with hanging signs.
   - Snap word keys to the nearest frame divisible by 5 within ±3 frames of the onset, staying inside the shot.
4. **Key it.** Clear the old keys inside each shot range, then insert the plan keys (see the helper below). Use BEZIER interpolation and AUTO_CLAMPED handles throughout.
5. **QA, all of it automated before the user sees anything:**
   - **Frame checks:** for every shot and every 3rd frame, project each speaking or named character's head and feet with `world_to_camera_view`. Both must be inside 0.04–0.96 on x and y. Flag any frame where they aren't.
   - **Occlusion:** ray-cast from the camera to the head. Ignore `PFX_*`, FX and hair-strand objects.
   - **Near-clip:** the camera must stay more than 0.3 m from walls and props.
   - **Every focus item visible on its own:** ray-cast to each item's centre and top. Other characters count as blockers, so Max can't hide behind Buzz. A ray to the union centre alone misses this.
   - **Foreground blocking:** cast a 5×5 grid of rays across the frame up to 0.85× the subject distance. Ignore floor or table-top hits (normal.z > 0.7). More than 3 or 4 hits means a sign, wall, desk or person is covering the frame.
   - **Path:** ray between consecutive camera samples, so the move can't pass through a wall or prop.
   - **Ground:** the camera stays above ground (a downward ray must hit) and at least 0.3 m from every surface in 14 directions. Characters count here too.
   - **Fix loop:** per key, try the candidate directions in the fallback order above. Per shot, check every 2nd frame; at a problem frame, move the nearest key to its next passing candidate. Log the chosen candidates, so the exact result can be rebuilt later.
6. **Preview as a playblast, never EEVEE/Cycles.**
   - `bpy.ops.render.opengl(animation=True, view_context=True)` in a VIEW_3D with Material Preview, scene world and lights, and overlays off.
   - Camera view, 50%, H.264 plus AAC voiceover.
   - Restore the settings afterwards, setting `media_type` before `file_format`.
   - Also render a contact sheet of each shot's start, mid-key and end frames.

## Keying helper
```python
import bpy
from mathutils import Vector
rig = bpy.data.objects["Dolly_Rig"]
OFF_C, OFF_A = Vector((0, 0, 1.7)), Vector((0, 10, 1.7))

def bag(r):
    ad = r.animation_data
    for l in ad.action.layers:
        for s in l.strips:
            for cb in s.channelbags:
                if cb.slot == ad.action_slot:
                    return cb

def clear_range(f0, f1):
    for fc in bag(rig).fcurves:
        for k in [k for k in fc.keyframe_points if f0 <= k.co[0] <= f1][::-1]:
            fc.keyframe_points.remove(k, fast=True)
        fc.update()

def key_cam(f, cam_world=None, aim_world=None, lens=None, roll=None):
    pc, pa, po = rig.pose.bones["Camera"], rig.pose.bones["Aim"], rig.pose.bones["Camera_Offset"]
    if cam_world is not None:
        pc.location = Vector(cam_world) - OFF_C; pc.keyframe_insert("location", frame=f)
    if aim_world is not None:
        pa.location = Vector(aim_world) - OFF_A; pa.keyframe_insert("location", frame=f)
    if lens is not None:
        pc["lens"] = lens; pc.keyframe_insert('["lens"]', frame=f)
    if roll is not None:
        po.rotation_mode = "XYZ"; po.rotation_euler[1] = roll; po.keyframe_insert("rotation_euler", index=1, frame=f)

def finish_curves():
    for fc in bag(rig).fcurves:
        for k in fc.keyframe_points:
            k.interpolation = "BEZIER"; k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"
        fc.update()

def orbit(center, start_cam, deg):            # rotate a camera position around the subject (Z axis)
    from mathutils import Matrix
    v = Vector(start_cam) - Vector(center)
    return Vector(center) + Matrix.Rotation(__import__("math").radians(deg), 3, "Z") @ v
```
The pattern for one shot:
1. `clear_range(f0, f1)`.
2. Key `f0` with the start pose, lens ×0.96 and roll ±0.014.
3. Key the word keys with only the channels that change.
4. Key `f1` with the end pose, the end lens and the opposite roll.
5. After all shots, call `finish_curves()`.

## Analysing an existing hand-keyed camera (to learn a reference)
1. Dump every F-curve key of the rig action: frame, value, interpolation, handle types.
2. Sample the camera's world matrix, the lens and the aim position on every frame into JSON.
3. Per shot, report:
   - the keys per channel;
   - each in-between key's nearest VO word and its offset;
   - the move as a % of camera-to-aim distance;
   - the yaw change (orbit degrees) and the lens start → end;
   - the speed per quarter of the shot (ease shape);
   - the camera height and tilt.
4. Compare with any backup action (`*_PRE*`) to separate hand edits from automatic passes.
5. Render the start, middle and end frame of every shot with the viewport opengl render, and read them as a contact sheet.
6. Don't save the reference file.

## Learning from the user's hand tweaks
When the user adjusts the camera after a pass, measure what they changed before writing new rules.
1. **Fingerprint the whole scene first.** Run a background Blender on a pre-pass backup (`blender -b backup.blend --python fp.py`) and compare per-action key hashes, object transforms, parents, visibility, markers and camera data. This shows everything they touched. In Video 3 it was only the camera keys plus the clip start.
2. **Rebuild your own pass exactly.** Re-run the camera script with the logged candidate choices (a DRY mode with no search) into a copy action, `<action>_MINE`. Force the base action by name, so the copy doesn't create its own `_PRE` backup and change the base. Back up the user's action as `_USER1`. Never overwrite theirs, and don't save their file.
3. **Compare per shot:** keys added or removed per channel, then at every key frame the focus centre, top and bottom in screen space (headroom, size, x/y), camera elevation, distance and height.
4. **Turn consistent differences into defaults** (the Composition section above). Leave one-off creative choices as plan-level notes.

## Pitfalls
- **Re-check the camera after any blocking change.** Adding the class to a shot (Video 4 SH10) put a kid's head 0.18 m from a whip path that was clear before. Whips through occupied rooms travel above head height.
- **Big hanging props** (mall headers, signs) are inside-geometry traps for high cranes: keep the camera out of their XY footprint, not just below them.
- **Story beats need the actor's face, not the back of the head** (Mom's spoon, the wrist grab): for a two-person table beat, shoot from the table's end, high (≈2 m), so both hands and both faces read.
- **Hold on the subject before a pan:** a key on the subject and the next on the new target 18 frames later never shows the subject — add a hold key a few frames before the whip.
- Camera corrections live in `63_cam_fixes.py` (explicit X keys per window + SHIFT offsets for existing keys), run after `60_vo_camera.py`, so the whole camera can be rebuilt.
- **Lens never changed although `["lens"]` was keyed** (Video 4: every close-up looked wide): the copied camera data had its own hand-keyed action (10.4 mm from Video 1) and no driver. Unassign/rename that action (`_V1LENS`, fake user) and add a driver on `Dolly_Camera.data.lens`: SCRIPTED `lens`, SINGLE_PROP `pose.bones["Camera"]["lens"]` on Dolly_Rig. Check `cam.data.lens` changes between two keys.
- **Camera inside a set prop** (Video 4: SH14/SH15 started inside the parked school bus, SH30 slid through a wall). The frame-to-fit QA only tested characters; after keying, sweep every 3–5 frames with 6 rays from the camera — 3+ back-face hits within 8 m = inside a mesh. Move the key out with ≥0.3 m clearance and re-check with stills. Big transparent or glass props (bus shelter) also block the view: avoid putting the camera behind them.
- **Don't open a shot on a back.** At a hard cut the first frames are read first: put the start key on the side the speaking / acting character faces, and keep the second character from walking between the camera and the subject on the key word.
- Explicit `X(f, cam, aim, lens)` keys are normal for interiors and crowded sets (Video 4 used them in 12 of 38 shots); log them with the plan.
- An automatic "two keys per shot, tiny push" pass looks lifeless next to this style. Always plan word-motivated moves.
- A fallback that only changes the lens on fixed shots can crop characters at the frame edge. Re-run the framing QA after any lens change.
- Very wide lenses (under 14 mm) distort blocky characters near the frame edge. Keep them centred and use these lenses only for scale reveals.
- Cross-shot blending: never leave a shot without a key on its first and last frame, or the Bezier will drift across the cut.
- Execution calls over the device bridge time out at 140 s but keep running. Log progress to a JSON file and poll it.
- Centring a hair or prop mention leaves empty sky above it in a portrait frame. Push the subject up (centre at 0.60) instead.
- High-angle fallbacks chosen only to dodge an obstruction look wrong to the user. Change azimuth or fill before raising the camera.
- Bezier keys with auto handles across a cut make the first frames of a shot whip. Set the boundary keys' handles to FREE: start in motion (0.8 × slope) and settle at the end (0.15 × slope).
- A copied action keeps its slot identifier, but a script that names its backup after `action.name` will create a new backup for the copy. Pass the base action name explicitly.


## Lessons from Video 5
- Keys can be written as timing specs: `"S"` / `"E"` (shot start/end) and `"w9:octopus"`, `"L4+0.5"`; they are snapped to
  tidy frames inside the shot. Validate every spec against `narration_words.json` before running.
- Frame-to-fit fails in small round rooms (the camera ends up outside the wall) and with flying subjects: use explicit
  `X(frame, cam, aim, lens)` keys there. For a fast flight, sample the actors' root every 10-12 frames and key the
  camera at a fixed offset from them (truck), then the landing framing.
- Fog volumes, embers and halos count as "foreground" in the search unless excluded.
- A camera key that ended inside a character (over-the-shoulder on a close-up) shows as a pink/white frame in the
  contact sheet: move the camera beside the shoulder, never through it.
