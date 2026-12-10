---
name: "character-animation"
description: "Animate, fix or polish blocky Roblox-style (R6) characters in Blender: VO-timed acting, props, gaze, head/facing fixes, bold meme-style expressions, blinks and lip-sync."
---

# Character Animation (R6, voiceover-driven Shorts)

Follow the working rules in roblox-short-pipeline: check before fixing, change only what's wrong, test in EEVEE, show before/after. Back up actions as `<action>_PRE<STEP>`.

## The acting brief (always)
1. **Whole timeline: every character, every shot.**
2. **Actions land on the word that names them:** anticipation, action, follow-through. Never before the VO; reactions 3-6 frames after the event.
3. **Real prop contact:**
   - A whistle reaches the mouth and blows on the blow words.
   - A prop is raised into view when it's named.
   - Grabs, holds and hand-overs read clearly.
4. **Gaze and points aim at the actual target:** a head, the camera, an object.
5. **Never frozen:** breathing, sway, head drift, arm settle and glances, using non-looping noise.
6. **Talking and listening:** the speaker of a quoted line gets beats, nods, tilts and palms plus the `talk` overlay; listeners react. Narration is not talking: an on-screen narrator acts the meaning (gestures, looks, thinking tilts, reactions) with no `talk` overlay and no lip-sync.
7. **Emotion with the whole body:** surprise, confusion, anger, excitement, sadness, suspicion, fear, realisation.
8. **Eased moves** with overshoot and overlap. CONSTANT keys at every cut.
9. **Preserve** models, rigs, sets, camera, lighting and good animation.

## Body pass
- **`47_performance.py`:** a PERF table per shot and actor.
  - `beats` [(frame, pose, style)], where pose = a library name, ("aim", side, target, base), ("reach", side, where, base, prop) or ("reach2", where, base). Styles: snap / quick / normal / slow / hard.
  - `look` [(frame, target)], `ov` (word-timed overlays: talk, nod, tilt, shake, flinch, punch, jab, blow, stir, wave, laugh, tremble, bob, pat, handshake), `keep` (locomotion ranges), `mood`.
  - It rewrites only Uppertorso, Head and the arms, keyed every 2 frames.
  - A numeric FK solver (coordinate descent with `view_layer.update`) handles aims and reaches, cached in `perf_cache.json`.
  - Start each beat a few frames before its word.
- **`48_perf_refine.py`:** re-solves the arm on the final pose inside every hold window (4 deg / 2.5 cm tolerance).
  - A whistle at the mouth also solves head and torso, with a face-to-camera penalty: an R6 arm (about 0.45 m) can't reach the mouth (about 0.63 m from the shoulder) alone.
- **Held props:** keep the forearm about 110-120 deg from down (upperarm X + lowerarm X), or the prop swings behind the head and vanishes.
- **Prop visibility (the "parenting issue"):** a PROP_* empty parented to `Hand.R` with child meshes/text must be shown/hidden by keying the ROOT's scale (base <-> 0, CONSTANT) - children inherit it in the viewport, playblast AND render. Never use hide_render/hide_viewport for this: children do NOT inherit hide flags, hide_render keys alone leave every prop visible in the viewport/playblast in every shot, and an unkeyed child (a "10" text on a timer) shows in renders everywhere. Rebuild from the intended per-frame visibility and clear all hide flags/keys on root + children (`61_props_visibility.py`). Check each visible prop's root stays within ~0.1 m of its hand (trays ~0.4 m, held with both hands).

## Blocking with 24_animate.py (Video 4 additions)
- **Data-driven SHOTS table** (actors: at / path / turns / look / poses / props / emotion / ground_lock); timing via a shared
  `v4_timing.py` (`T("w12:hiccuped+0.2")`, `"L13"`, `"E55"`, `F(t)`), also exec'd by the story-object and face scripts.
  Validate every word anchor against `narration_words.json` in the sandbox before running (a clamped hiccup line lost "took").
- **Freeze windows** (time-stop stories): per set `(from, to, set, exempt)`; inside, every non-exempt actor keys the EXACT pose
  + idle of the freeze frame (no idle, no gait) while its root can still be moved (lifted, turned). `nofreeze=True` per actor
  for the twist (Grandma moves in the freeze); `still=True` = no idle noise (only the eyes move).
- **Seated actors:** `sit_<pose>` twins of every pose (upper body + sitting legs) are generated in `21b_v4_poses.py`.
  Root lift = `seat_z - 0.025 - 0.324 * rig_scale / 0.2565` (calibrated: Max sits at +0.127 on the 0.479 m classroom seat;
  his thigh bottom is 0.187 below the hip). Sitting on the floor: root z = `-(0.511 - 0.187) * scale / 0.2565`.
- **Background extras** (`05_v4_classmates.py`): append `CHR_<Base>` from cast.blend again (drivers, face/mouth system come
  along), rename `<Base>` -> `KidNN` on objects/collections/materials, scale to kid size, hue-shift Shirt/Pants with a
  Hue/Saturation node, recolour the hair's ColorRamp (a COLOR-blend mix keeps the old luminance - no visible change),
  set the Skin RGB node, drop tell-tale accessories (glasses, whistle, cap). Clones of a lead (Max) need a different
  shirt image too (swap the Shirt image to another character's sleeved design) or they read as the lead.
- **Hand props held by different people** need one PROP copy per holder (the engine parents a prop to the first holder's hand).
- Prop visibility here is keyed on the PROP root's scale from the start (no hide flags).

## Head and facing check (the "heads turned opposite" fix): measure first
1. **Head mesh vs bone, first and cheapest:**
   - Each `<Name>_Head` object should be at local rotation (90, 0, 0), with its -Z yaw equal to the Head bone's -Z yaw.
   - A stray manual rotation (e.g. Z 70 deg) puts the face texture on the side of the head while the bone, hair and body look correct.
   - Fix by resetting the rotation; attached accessories follow back.
   - Audit every rig child's local loc/rot/scale against an older backup (link it).
2. **Body facing:**
   - Body yaw = the posed Lowertorso frame (`mw3 @ lt.matrix3 @ lt_rest3^-1 @ (0,1,0)`), never the object rotation.
   - For each actor and shot, every 4 frames: face-to-camera, body-to-camera and head-relative angles. Flag faces over 60 deg and bodies over 95 deg.
3. **Stray Master-bone keys** (often from the user's manual fixes):
   - Bezier Y-rotation keys spanning shots cause slow spins across cuts.
   - Location keys can bury a character under the floor.
   - Fix with one held Master-Y per shot (CONSTANT at the cuts): keep the user's values where they work; elsewhere solve so the body faces the camera, turned up to 45 deg toward a point target or 30 deg toward a look target (`53_fix_turns.py`, `54_fix_facing_all.py`).
   - Keep intentional over-the-shoulder points and run-aways.
   - Clear those actors' cached solves, then rerun 47 and 48 for the shots.
4. **If the camera sits inside a character,** move that root in that shot beside the main actor, inside the frustum.
5. **Moving (hand-animated) cameras** (`54b_fix_facing_v1.py`, Roblox Video 1):
   - Sample the camera direction from the actor's head every 2 frames over the WHOLE shot (not just the mid frame) and solve the held yaw that minimises the worst deviation (min-max), pulled up to 50 deg toward a point target / 40 deg toward a look target.
   - Trigger only where the body is > 75 deg from the camera at some frame; travelling actors and intentional backs (runners, over-the-shoulder points) are skipped.
   - If the camera orbits too far for one yaw, the actor turns ONCE mid-shot (6-frame eased turn at the half-swing frame), **never more than 90 deg** - a 170 deg spin reads as a glitch; leave the over-the-shoulder instead.
   - Key a restore value at f1+1 so the change never leaks into the next shot; back up as `<action>_PRE54B`; then delete the perf cache and rerun 47 + 48.
6. **Pointing beats beat camera-facing** (`54c_face_point_target.py`, Roblox Video 1 - user: "turned opposite direction while pointing at mom / grandma"):
   - Whoever points at (or hands something to) a character must have the BODY turned toward that character: hold body yaw within 30 deg of the target, picking inside that cone the yaw closest to the camera samples. Never solve such an actor toward the camera - with the target behind them that leaves a backwards over-the-shoulder point with the chest facing away, which reads as "turned the wrong way".
   - If the camera sees the target behind the pointer, the result is a 3/4-back over-the-shoulder on the pointer with the target's face to camera - that is correct staging; keep it.
   - Point/look covers the whole shot -> one held yaw (CONSTANT at cuts, restore key at f1+1). A short point inside a shot -> turn in over 4 frames, hold, turn back over 5 (cone 40-45 deg so the turn stays small).
   - Exclude these (shot, actor) pairs from the camera-facing fixer (54b KEEP_AWAY), back up `<action>_PRE54C`, delete the perf cache, rerun 47 + 48 for the shots.
   - QA numbers: per aim beat, worst body-vs-target <= 45 deg and arm-vs-target < 8 deg from beat+6 to the beat end.
7. **Gaze toward people:** when the look target is a character/object, allow the head up to 75 deg off the camera (camera-readable clamp FACE_MAX ~34 deg only for looks at the camera / "off" looks), body-relative yaw clamp +/-70 deg, eye-drift noise x0.08 (x0.25 otherwise). A 34 deg clamp made characters "look the wrong way" in two-shots.
8. **Pointing QA (numeric, no render):** for every shot, every 2 frames, flag an extended arm (elbow bend < 35 deg, raised > 55 deg from down) and measure its angle to every other actor's head and to the camera. Every "he pointed at X" beat must hold < 8 deg on X from the point word to the end of the shot; a point that lands late or drops (stale perf cache after a facing change) -> clear cache, rerun 47 + 48 for that shot (`60_diag_chars.py`).

## Faces: expressions, blinks, lip-sync
- **System (`55a_expression_faces.py` draws the images; `55_faces_lipsync.py` setup and keys):**
  - Upper face (eyes, brows, nose, extras) in `tex/faces_seq/face_NNNN.png` (401+), every emotion as an open and a blink frame, driven by `rig["face"]`.
  - Mouth layer in `tex/mouths_seq/mouth_NNNN.png`, driven by `rig["mouth"]`: an image node with driver `mouth - 1` on `image_user.frame_offset`, mixed after `Mix.002` and before the cheek-mark overlays.
  - `tex/expr_map.json` holds emotion → [open, blink], mouth indices, the rest mouth per emotion, and the talk mood per emotion.
- **Style:** original meme-style Roblox line art (heavy lids, tapered brows, small sclera with pupils, L nose, sweat drops, wrinkles, vein, blush, tears). Never copy the user's reference screenshots; draw originals in that style.
- **Readable from far (most important):**
  - Tall eyes, height 70 + 120*open px at a half-width of 175 px on the 2000 px face.
  - Big pupils, about 78 px radius.
  - Lines and brows: lids about 55 px, brows about 75 px thick; mouth scale 1.75 with lines x1.45.
  - Exaggerate with half-lids: the sclera is clipped by a straight or angled heavy lid line with a thin crease above. Smug, bored, sideeye, annoyed, cocky, skeptical (one eye), angry (slanting down toward the nose) and sad (outward-down) are made this way.
  - **Test:** all emotions in a 36 px thumbnail strip must stay distinct.
  - When redrawing, regenerate over the same numbers and `image.reload()`; no rekeying needed.
- **20 emotions:** neutral, smug, skeptical, shocked, angry, worried, nervous, bored, happy, excited, sideeye, confused, laughing, stunned, sad, cocky, wink, realize, annoyed, blank.
- **Mouths:**
  - 18 rest shapes: line, flat, flat_down, smirk, smile, frown, crooked, wavy, grimace, grin_teeth, big_grin, laugh, o_open, o_small, shout, smirk_teeth, pursed, pout.
  - Plus 3 moods (neutral / happy / shout) x 7 visemes (MBP, small, E, AI, O, FV, rest).
- **Keying (all CONSTANT):**
  - **EXPR:** (frame, emotion) per shot and actor, on VO words. Every character in a shot gets a track.
    - **Held and motivated: 1-3 changes per shot**, only on a story beat (a lie, a shock, a realisation, a joke landing). Never change every few frames: the user called that "randomly changing very frequently / not realistic".
    - Reactions land 3-6 frames after the event word; an expression holds at least about 1 s.
  - **Blinks:** random every 48-105 frames (30 fps), 4 frames long, plus about 35% of expression changes; never during happy/laughing eyes. Forced blinks when the VO says it (e.g. "blinked three times"), none while a character is frozen. Squeezed-shut eyes for a whole line = forced blink frames every 4 frames across it (e.g. a kid forcing out a lie).
  - **Lip-sync TALK windows (start, end[, mood]) ONLY for DIALOGUE: the quoted lines in the script**, on the character who says them (e.g. The mall man says, "Best prices in town" -> the mall man's mouth moves on those words only).
    - **Narration is never lip-synced**, even when the narrator is on screen or is the main character telling his own story ("Me, I've never told a lie..."). During narration the on-screen narrator *thinks and reacts*: held expressions that fit the line (smug, sideeye, skeptical, worried, sad...), the emotion's closed rest mouth, a thoughtful head tilt, nods - no talking head-bob overlay either (performance pass: no "talk" overlay outside dialogue).
    - Build the list from the script: every pair of quote marks = one window, start at the first quoted word's onset, end at the last quoted word's end + 2 frames. Reported speech without quotes ("Max says I'm the most boring kid alive") is narration -> no lip-sync.
    - Visemes come from the VO word text: vowel groups weigh 2 (a→AI, e/i/y→E, o/u→O); consonants weigh 1 (m/b/p→MBP, f/v→FV, w→O, s/z/c/sh/ch→E, else small).
    - Drop silent e, spell numbers out, at least 2 frames per shape, rest in gaps of 3 frames or more.
  - **Overrides (MOUTH_OVERRIDE):** a held mouth shape over a range, e.g. pursed lips while blowing a whistle, o_open while the hair shoots out, grimace while cutting hair. Overrides only change the mouth, not the eyes.
- **Gotchas:**
  - The rig `["face"]` UI max was 382 and silently clamped new indices; raise it to 999.
  - New `["mouth"]` fcurves or drivers didn't evaluate until the action was re-assigned and `driver.is_valid = True` was set.
  - Verify the Face and Mouth `frame_offset` values change between frames.
  - **Lip-sync invisible in renders (but fine in the viewport / in the driver values):** every MAT_<Name> was using ONE shared mouth image-sequence datablock, so the render evaluated a single frame for all characters. Give every material its own copy (`MOUTHS_<Name>` = `img.copy()`) at the start of the key stage; same for any per-character face sequence.
  - QA lip-sync with close-up renders at frames inside each TALK window AND inside narration (narration close-ups must show a closed / rest mouth).


### Faces for a freeze story (Video 4, `55_faces_lipsync.py` v4-55-e)
- **No setup stage needed** when the cast comes from an earlier video: the Mouth node, drivers and UI max 999 travel with `cast.blend`. Run the key stage only.
- **Shots from the timeline markers** (`SH01`..), not `build.json`. **Actors in a shot** = every rig whose `["face"]` curve has a key on the shot's first frame (the blocking pass keys one per actor), plus anyone named in EXPR/TALK. Unlisted actors (classmates, extras) keep the emotion the blocking gave them, decoded back from the face index, and still get blinks.
- **Specs, not frames:** EXPR/TALK/overrides use the shared `v4_timing.py` specs (`0` = shot start, `"w33:max"`, `"E19"`, `"L60+0.35"`). Validate every spec offline against `line_times.json` + `narration_words.json` before sending the script to Blender.
- **Frozen actors hold their face:** for each `scene["freezes"]` window on the shot's set, every non-exempt actor (not the hero, not `nofreeze` characters such as Grandma in her reveal) holds the exact face + rest mouth of the freeze's first frame — no blinks, no expression change, and a warning if a TALK window falls inside.
- **Hiccups (or any non-word sound):** a HICS list per shot = eyes squeezed shut + `o_small` mouth for the sound's time span.
- **Chewing:** a CHEW range cycles neutral MBP / small / AI / small every 3 frames.
- **Stare = NO_BLINK** for a character who must look frozen while secretly awake; the payoff ("her eyes moved") is one emotion change (sideeye) on the word.
- **Group dialogue** ("Thirty kids said, 'Not me.'"): give the same TALK window to every speaker in the shot, including the narrator if he says it too.
- Kids copied from a base character already have their own `mouth_0001.png.00N` image; rename a single-user image to `MOUTHS_<Name>` instead of copying it.


### Clipping QA and fixes (Video 4 deep QA, `70_qa_sweep.py` + `71_qa_view.py`)
- **Run `70_qa_sweep.py` after every blocking/performance pass** (about 11 min for 3737 frames at STEP 3, log + poll). Per shot and sampled frame it builds world BVH trees of every on-set character's body parts and reports: `char_env` (deepest vertex behind a set mesh's surface; floors excluded), `char_char`, `prop_body`, `feet` (lowest leg point vs the ground ray), `cam_near` (< 0.12 m to a surface), `cam_head` (< 0.45 m to a head) and one-frame `pop` spikes, each flagged `on`-screen or not. Summarise by (kind, shot, actor, object) with max depth; ignore < 3 cm.
- **Known false positives:** `feet` for seated characters (the ground ray hits the seat/table) and for one-leg poses (kick wind-up); depth 0.25 = the search limit, not a measured depth. Confirm anything doubtful with `71_qa_view.py` ISO views (all meshes hidden except the named objects, temporary camera).
- **Fixes that worked (prefer moving the set or the spot, not the rig):**
  - Kids on adult chairs: legs 9–10 cm in the cushion and shoes on the cross-bar → scale the chair roots to Z 0.81 about the floor (kid-size chairs). Raising the kids instead would push their thighs into the desk tops.
  - R6 sitting legs stick straight forward; check the seat-top height of every set's chairs (`seat_lift` uses a per-set seat Z).
  - **R6 arms are rigid blocks** (no elbow): `Lowerarm` rotation moves the `Hand` bone but not the mesh. Aim a reach/spoon/grab with `Upperarm` only and verify with the evaluated arm mesh, never with bone tails. Search the angles numerically when it must land on a point (Mom's spoon: Upperarm.R (105, -30, -45)).
  - Wide characters (Mom 0.283, shoulders 0.43 m off centre): seats side by side need ≥ 1.1 m between centres; 0.62 m put her arm through Buzz for the whole dinner.
  - Reach with the arm on the object's side (`reach_table_l`); a grab across a table needs both hands' shoulder lines near the object, and the reaching arm a few degrees higher than the plate.
  - Pushing someone along a path: give the pusher a parallel path offset ≥ 1.0 m along the motion direction (0.74 m still hit the turning Coach's arm).
  - Doorways: stand outside the wall's thickness (hallway side) so arms don't sink into the frame.
  - Super-speed runs between furniture: route along aisles and the free lanes between rows (`desk_run_path`), never straight lines between targets.
  - Off-stage characters are parked: a shot whose line describes a crowd ("thirty kids were staring at the wall") must list the crowd as actors, or the room is empty.
- **Scream poses:** arms up in a wide V (Upperarm 158°, ±52° out) so the hands never cover the face.

## QA
- **No render waiting.** Verify numerically (facing / pointing / prop / lip-sync values per frame) and, only when needed, with a few viewport OpenGL stills (Material Preview, 20 %). A full preview is always a viewport playblast in shading mode, and only when the user wants one.
- **Contact sheets:** EEVEE mid-frame of every shot, before and after.
- **Head close-ups** at 100% cropped to the projected head bbox, for every character.
- **Checks:**
  - no actor static for more than 6 frames;
  - whistle-to-mouth distance;
  - point error under 5 deg;
  - per-frame jumps only on intended snaps.

## Rig facts (Starter Blocky R6, measured)
- Head X+ = look up; Head and Uppertorso Y+ = turn CCW; Head Z = tilt. Uppertorso X+ = lean back; Z+ = lean to the character's left.
- Upperarm X+ = raise forward; R out = -Z, L out = +Z. Lowerarm bends on +X (0-140).
- Face = -Z of the Head bone. Master Y axis = world up.
- Head objects are bone-parented to `Head.001` (Stretch-To "Head Stretcher") at (90, 0, 0). Props are parented to `Hand.R`; the hand point is the `Hand.R` tail.


## Lessons from Video 5
- **Hand-to-hand contact ("I grabbed his hands"):** solve it numerically on the evaluated arm meshes, not by eye: the
  arm tip = the arm-mesh vertex farthest from the `Upperarm` head. Coordinate-descent over the grabber's spot,
  Uppertorso lean and both characters' Upperarm X/Z until both hand pairs are under ~6 cm (Video 5: Buzz on the mound
  edge y -0.60, lean -35, arms 76; Max's arms 134). Keep that same pose while "pulling" (any lean change broke the
  contact) and sell the strain with a POSE_MOTION tremble, head back and a grimace.
- **Turns drift across a whole shot** when the only turn keys are at the shot start and a late word: hold the facing
  with an extra key on the action word (`("w7:popped", ("dir", 180))`), or a held grip slowly slides apart.
- **Sitting on someone's head:** measure the head top of the standing character at that spot, then
  root z = head top - 0.025 - 0.324 * scale / 0.2565 (minus the set GROUND offset the engine adds), legs spread
  (Upperleg Z +-38) to straddle the head. Key the landing on the word that says it ("landed"), not on a later word.
- **Swimming / flying:** `pitch` keys on the root (-75 = prone, swimming along +Y), `nogait=True` so the walk cycle
  doesn't run, and POSE_MOTION cycles for the strokes (`swim`, `swim_up`, `tread`, `falling`, `wave_both`).
- **Creatures act the VO too** (octopus in `24c_v5_story.py`): breathing idle, a lean-in and scowl on "guarding", a
  squeeze on "crossed", eyes following the thrown bag, arms opening on "tossed" (anticipation) and hugging on
  "caught", angry -> happy brows and a happy bounce, a wobble while it slides away. Keep loose parts (arm curls) on
  the arm tips when an arm moves.
