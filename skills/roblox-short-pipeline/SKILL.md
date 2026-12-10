---
name: "roblox-short-pipeline"
description: "Make or fix a vertical Roblox-style blocky Short in Blender end to end (D:\\Nexe\\Roblox Video N pipeline): working rules, production order, camera, lighting, EEVEE QA, saving and skills."
---

# Roblox Short Pipeline (Blender, 9:16, voiceover-driven)

This is the master workflow. Detail lives in two sibling skills:
- **character-animation:** acting, head and facing fixes, expressions, lip-sync.
- **environments-sets-assets:** sets, props, ceilings, materials, character looks.

Load the one that fits the task.

## What the user wants (defaults, do these without asking)
- **Do the work in the real .blend** through the Blender MCP; never just give advice. Finish fully.
- **"I'm going afk" / "don't ask questions":** take the most reasonable reading, keep going, report decisions at the end.
- **"Check before fixing":** measure and find the actual cause first, then change only what is wrong. No unnecessary changes, and preserve everything that works (rigs, animation, camera, lighting, composition, sets, the user's own edits such as their hair and turns).
- **Previews are viewport stills/playblasts in shading mode, not renders** (user rule, Dec 2026): `bpy.ops.render.opengl(write_still=True, view_context=True)` from the biggest VIEW_3D area (temp_override window/area/region/space_data) with `shading.type = "MATERIAL"`, overlays off, `region_3d.view_perspective = "CAMERA"`; restore shading/view after. Examples: `07d_cast_viewport.py` (cast: body/head/back per character) and `12_v4_sets_viewport.py` (one still per story prop; can temporarily show hidden states). EEVEE (`52_eevee_frames.py`) or Cycles only when asked.
- **Always show proof:** before/after contact sheets of all shots, close-ups of what changed, and a reference-vs-result side by side for look work.
- **Make it match the reference exactly.** Iterate visually: render, compare side by side, fix, until it matches.
- **Exaggerate for Shorts:** faces, props and actions must read on a phone from far away.
- **After every task, save or update the skills by topic** (this one, character-animation, environments-sets-assets).
- **Licences:**
  - Sketchfab: CC-BY or CC0 only; token from `D:\Nexe\.sketchfab_token.txt`, never printed.
  - BlenderKit: free, Royalty Free or CC0 only; key from the add-on prefs, never printed.
  - Poly Haven is CC0.
  - Record credits in `<video folder>\08_short\assets\CREDITS.md` and `credits.json`, and remove them for assets you drop.

## Project layout
- **One folder per video:** `D:\Nexe\Roblox Video N` (the first is `D:\Nexe\Roblox Video 1`), containing `02_script`, `03_audio`, `04_blender`, `08_short` and `Claude outputs`. Start each new video in a new `Roblox Video N` folder.
- **Shared resources stay in `D:\Nexe`:** `Roblox HD Faces`, `Roblox Starter Rigs v1.2`, `SFX`, `characters` (saved character assets), `.sketchfab_token.txt`, `Updated Skill` (skill zip exports), `Scripts` (upcoming scripts).
- **Short:** `<video folder>\08_short\short.blend` (scene SHORT, 30 fps, one frame per 1/30 s of narration, about 25-40 shots, sets placed at x = 0 / 100 / 200 / 300 / 400 / 500).
- **All .blend paths are relative** (`bpy.ops.file.make_paths_relative()` on every .blend, using background `blender -b` for the files that aren't open), so a video folder can be moved or renamed.
  - To move a video folder: `os.rename` the subfolders, then `save_as_mainfile(new_path, relative_remap=False)`.
  - A sound the VSE has open stays locked: copy the folder, load a new sound datablock from the copy, assign it to the strip, and delete the old copy after Blender restarts.
  - Then replace the absolute `D:\Nexe\<sub>` strings in the scripts and json (raw, double-backslash and forward-slash forms).
- **Audio:** `<video folder>\03_audio\narration_words.json` (word timings) and `line_times.json` (sentence times). Word frame = round(t*30) + 1 (Videos 2-4 run at 30 fps; Video 1 was 24).
- **Shots:** `<video folder>\08_short\build.json` (shot frames, characters, camera data).
- **Textures:** `tex/faces_seq` and `tex/mouths_seq`, plus `expr_map.json`.
- **Characters:** `characters/<Name>/<Name>.blend` (saved assets).
- **Scripts** (`<video folder>\08_short\scripts`; copy them into the next video's folder and update the base path):
  - `04_blender/scripts/align_words.py` VO transcription; 18b non-word sound times; 19 narration WAV; 21 pose library; 23 line times; 24 blocking (SHOTS); 27 camera search; 33 dolly camera; 30 verify.
  - 40 / 41 / 45 / 46 environment library, set dresser and inspect; 56 ceilings.
  - 43 Narrator v2 look; 51 / 51a / 51c Brother v2 look, textures and hair locks.
  - 47 / 48 performance and refine; 53 / 54 facing fixes; 55a / 55 faces and lip-sync.
  - 49 Cycles stills; 52 EEVEE stills.

## Step 1 for every new video: VO word timings (ALWAYS first, ALWAYS reported)
Do this before anything else (folders, cast, sets), as its own visible step, and report it to the user.
1. `04_blender/scripts/align_words.py` (copy from the last video; `scripts/align_words.py` in this skill) uses
   **faster-whisper** (free, runs on the user's PC, CPU int8, model `small`) to transcribe `03_audio/narration.mp3`
   with word-level timestamps. It finds the audio ignoring case and doubled extensions (`narration.mp3.mp3` works).
2. It saves every word with start/end seconds to `03_audio/narration_words.json`.
3. It prints each line of `02_script/script.txt` with its start and end time (`*` = some words estimated).
4. Install what's missing first (`python -m pip install faster-whisper`; PyAV decodes the MP3, no ffmpeg needed).
   The user's system Python is `C:\Users\marvel\AppData\Local\Python\pythoncore-3.14-64\python.exe`.
   The sandbox can't download Whisper models (Hugging Face is blocked), so always run it on the PC: from Blender
   start it with `subprocess.Popen(..., cwd=<video folder>, creationflags=0x08000000)` and log to
   `03_audio/align_words_log.txt` (the first model download can take minutes; poll the log, don't re-run).
5. **Tell the user the exact command** and show the full sentence table so they can check it:
   `python "D:\Nexe\Roblox Video N\04_blender\scripts\align_words.py"` (run from `D:\Nexe\Roblox Video N`).
6. Then `19_narration_wav.py` (WAV copy for Blender's sound strip) and `23_line_times.py` (`line_times.json` with frames).

**Non-word sounds (hiccups, gasps, laughs):** Whisper drops them or folds them into the next word, so their
lines come out estimated and the next line starts too early. Video 4 fix: `18b_find_hics.py` re-transcribes a short
clip around each one with the `medium` model and a prompt that expects the sound ("Hic."), and writes
`03_audio/hic_times.json` (catch forms like "Buh -hic!"). `23_line_times.py` then uses those times plus a
`HIC_MANUAL` dict for any checked by hand, and clamps the lines on either side so nothing overlaps.
Check: zero overlaps, and every effect-trigger sound has a real (not estimated) time.

## Production order for a new video
1. **VO:** align_words.py (step above), hiccup/sound pass if the script has non-word sounds, 19 WAV, 23 line times.
2. **Cast:** `01_copy_cast.py` copies the newest cast.blend that has the looks you need (Video 4 used Video 2's: normal hair + Grandma; Video 3's had story-only lie-hair) and drops unused characters; check with `07d_cast_viewport.py`.
3. **Sets** (environments-sets-assets): `10_import_sets.py` (six sets from Video 1's short.blend) → **`13b_hide_nav.py` right away** (Video 1's NAV floor-map planes show as red/pink patches in viewport stills) → inventory what the story needs vs what the sets have → `11_vN_dressing.py` (procedural story props) → viewport stills → `13_floor_maps.py` → `20_assemble_short.py` (put every cast name in its CAST list).
4. **Blocking:** `24_animate.py`, SHOTS with actors, positions, looks, poses, props and paths (character-animation:
   freeze windows, seated twins, seat lifts, extras); then `24c_vN_story.py` keys the story objects
   (environments-sets-assets); proof = `26b_v4_shot_viewport.py` stills of every shot at its key frame.
5. **Camera:** `60_vo_camera.py` (voiceover-camera-animation skill): a PLAN of word-keyed moves per shot, frame-to-fit
   engine, explicit X keys where it can't fit. One Dolly_Camera for the whole Short. Then the **inside-geometry sweep**
   (camera rules below) and stills of every shot.
6. **Performance:** `47_performance.py` (PERF table on word specs; `frozen` windows hold the pose), 48 only if there are
   aim/reach beats (character-animation).
7. **Facing and head check:** 53 / 54 (character-animation) when the stills show a problem.
8. **Faces:** `55_faces_lipsync.py` key stage (character-animation): held emotions, blinks, frozen faces, hiccups,
   lip-sync on quoted dialogue only.
9. **Story FX:** `57_vN_*_fx.py` (story-power-fx): one unique look per power moment, with anticipation; HUD tints
   parented to the camera. Check with viewport stills at each trigger frame ± a few.
10. **Deep QA (always before the playblast):** `70_qa_sweep.py` (clipping, feet, camera near/inside, pops) + a
    contact-sheet review of every 9th frame of the last playblast; fixes go into the scripts (24 / 21b / 47 / 63 / 72)
    and the chain 72 → 24 → 24c → 47 → 55 → 57 → 63 is re-run, then the sweep again until only intended contacts remain.
    Bump the BUILD_TAG on every edit and assert it in Blender: a commit right after writing can send the old file.
11. **QA + preview:** viewport stills sheets, then the full playblast with the voice (`26_playblast.py`, Material
    Preview, 50 %, H.264 + AAC) -> `renders/playblast_<N>f.mp4`; send it to the user.
12. **Final render** only when asked (blender-render-farm skill), then save and update the skills.

Video 4 ran this whole order unattended ("don't ask, continue all steps"): back up `short.blend` before every pass
(`short_backup_before_<pass>.blend`), run long passes with a JSON log in `renders/_NN_log.json` and poll it.

## Camera rules
- Every face within about 40 deg of the camera (60 deg while running). The camera stays at least 1.3 m from everyone and must never sit inside a character.
- If someone vanishes in a shot, check whether the camera is inside them: test with `world_to_camera_view` and the distance to their head.
- Over-the-shoulder points are fine. Otherwise faces must be readable.
- **Inside-geometry sweep after every camera pass** (Video 4: the auto pass parked SH14/SH15 *inside the school bus*
  and SH30 went through a wall, and its own QA missed it because the bus was "background"): every 3-5 frames cast
  rays in 6 directions from the camera; if 3+ hits are back faces (`normal · dir > 0`) within 8 m, the camera is inside
  a mesh. Fix the key (move it outside with ≥0.3 m clearance; keep the aim), then re-run the sweep and look at stills.
  Also check the shot doesn't open on a character's back or on a big foreground object (bus shelter glass).
- Hold a CONSTANT key at every cut. Never let Bezier keys span a cut, on cameras, roots or Master bones.
- **`30_verify_build.py`** builds shots from timeline markers. The file may have none: add temporary markers from `build.json`, run it, then remove them. Compare against a run on the backup actions, so you only report problems you introduced.

- **NAV_<Set> floor-map planes** (red/green blocking maps 3 cm above each floor) must be hidden at object level
  (`hide_viewport = True` + `hide_set(True)`, render/camera/shadow off - `13b_hide_nav.py`). A view-layer hide alone got
  lost in Video 4 and the user saw red patches on every ground in the viewport. `26_playblast.py` re-hides them.

## Lighting rules (cinematic Cycles pass, Video 4: `83_char_lights.py`, `84_env_lighting.py`, `82_cycles_stills.py`)
- **Check first:** Cycles stills of every shot's mid frame at 40% (`82_cycles_stills.py`, about 3 s each on OptiX). Never a video render for lighting checks.
- **Why everything looked flat:** in Cycles the emissive meshes (ceiling troffers 7.0, fake-bounce ceilings 0.35, big window-view planes 1.8) lit the characters evenly from above.
  - Proof test: hide all lamps and set the world to 0. The room stays bright, so the emissive meshes are lighting it.
  - Light-link the characters out of them, not only out of the lamps.
- **Per main character, a 3-point rig** in `LIGHTING_CHAR/LGT_<Name>`:
  - **Pivot empty:**
    - Child Of `RIG_<Name>` bone `Head`, location only. This is the parenting: the rig follows walks and sits without tilting with the head.
    - Locked Track: +Y to the scene camera, Z locked, so the rig stays camera-relative through orbits and cuts.
  - **Lights** (children of the pivot, each with Track To the pivot; pivot space: +Y toward the camera, +X screen-left):
    - Key: (2.0, 0.95, 1.45), 80 W, 0.7 m, warm.
    - Fill: (-0.6, 2.4, 0.0), 3.2 W, 2 m, cool. Keep it near the lens axis; a side fill flattens the rim side.
    - Rim: (-1.45, -1.35, 1.55), 1300 W, 0.45×1.8 strip. On blocky characters the rim shows on the visible side face, hair and shoulder tops, so it must be high and about 130° off camera.
    - `visible_camera` off.
  - **Light linking:** `receiver_collection` = `blocker_collection` = `LL_<Name>`, holding every mesh under the rig and `CHR_<Name>` (skip the rig widget shapes). Each rig lights and shadows only its own character, and walls can't block the rim.
- **Every other set lamp and emissive mesh** gets `receiver_collection` = `LL_ENV_NoMains` (all main characters, link_state EXCLUDE). Indirect bounce still reaches them, so they still sit in the room.
- **Per-set look keyed CONSTANT at each shot start** (set = nearest set x to the camera). Gains on Key / Fill / Rim plus a colour per set:
  - Outdoors: the sun is the key, so set the rig Key to 0.35 (0.7 under the bus-stop shelter) and Rim 0.75-0.85.
  - Kitchen: warm key 0.75, rim 0.6.
  - Pale or white outfits clip, so trim them per character. Grandma: key 46 W, rim 600 W.
- **Environment (84):**
  - A per-set SUN through the real windows, light-linked (include) to `SET_<Set>` plus the kids.
  - The window-view planes get `visible_shadow` off, so the sun gets in.
  - Troffers 7 → 4, ceiling glow and tile emission down to about 0.03-0.1, big room areas ×0.55-0.7.
  - AgX look "Medium High Contrast".
  - Originals are stored in `v4_orig` props; `ESTAGE="restore"` puts them back.
- **Order:** 84 (apply), then 83 (build). 83 leaves any lamp that already has its own include list alone.
- **Backup:** `short_backup_before_lighting.blend`.

## Mechanics (Blender MCP on the user's PC)
- **Code:** `execute_blender_code` with the result in a dict. The 140 s timeout keeps the job running on the PC: sleep, then check, never blindly re-run. Batch about 10 shots per call.
- **Sandbox → PC:** write to `/mnt/user-data/outputs/...`, sleep 8-10 s, `device_commit_files` with force (at most 50 files per call). Assert a unique new string inside Blender before you exec a committed script.
- **PC → sandbox:** `device_stage_files`. The sandbox proxy blocks asset sites, so download inside Blender with urllib.
- **Backups:**
  - The .blend via `bpy.ops.wm.save_as_mainfile(filepath=..., copy=True)`, which keeps the user's unsaved settings.
  - Actions via `<action>_PRE<STEP>` copies with a fake user.
  - Restore stages in scripts.
- **Inspect an older backup without opening it:** `bpy.data.libraries.load(path, link=True)`, read the data, then remove the library.
- **Blender 5.2:**
  - Layered actions: `action.layers → strips → channelbags`; pick the bag whose slot equals `animation_data.action_slot`. `ActionSlot` has no `.name`.
  - After adding new property fcurves or drivers, re-assign the action and set `driver.is_valid = True`.
  - Custom-property UI ranges clamp values; raise the max.
  - Image stills need `image_settings.media_type = "IMAGE"`.
- **Contact sheets:** PIL in the sandbox, with labelled shot numbers and frames.
- **Save** `short.blend` at the end of each task.


## Lessons from Roblox Video 5 ("I jumped inside a volcano"): read before a new video
- **Script order that made the whole Short** (all in `reference/roblox-video-5/scripts`):
  `align_words.py` → `19_narration_wav.py` → `23_line_times.py` → `01_copy_cast.py` (or `01b_v5_swap_styleV2.py`) →
  `10_v5_build_sets.py` (+ `11_v5_pbr.py`, `13_floor_maps.py`) → `20_assemble_short.py` → `24_animate.py` →
  `24c_v5_story.py` → `60_vo_camera.py` → `55_faces_lipsync.py` → `57_v5_story_fx.py` → `84_v5_env_lighting.py` →
  `83_char_lights.py` → `85_v5_vibrance.py` → `70_qa_sweep.py` → `26_playblast.py`.
  After ANY change to `24_animate.py`, re-run 24 → 24c → 55 → 57 (24 clears every rig action) and re-check the camera of
  the shots whose positions moved.
- **Brand-new locations** (no earlier set to reuse): build them procedurally (blocky, Roblox style), then give them PBR
  materials (`11_v5_pbr.py`). Outdoor sets with huge ground planes go to far x-slots (VolcanoTop -1000, Backyard 1500)
  so their ground never cuts through the indoor sets at 100-400.
- **Story/creature scripts must be idempotent.** Store a `home` position on every object a story script moves and key
  from it. The octopus slide was added on top of its current position on every re-run and ended up 32 m away, outside
  the set ("octopus not visible guarding the door").
- **Editing PLAN / SHOTS tables by script:** never replace "from this shot to the next `],`": an inline comment after a
  closing bracket made the replace eat the next shot (SH07 vanished from the camera plan). After every edit assert that
  the table still has one entry per shot.
- **Characters that do not move** although their action is keyed: check `rig.data.pose_position` - StyleV2 assets were
  saved in REST position (see roblox-characters).
- **Checking pictures when the PC screen is locked:** viewport screenshots come back black, but OpenGL renders still
  work. Composite them into a sheet (`26d_v5_cam_sheet.py`, `SHEET_FRAMES`), save as a small JPEG and read it back as
  base64 through the Blender tool.
- **Long jobs** (QA sweep ~18 min, playblast ~10 min) block Blender: start them, wait with `sleep`, then read the
  output file. Don't re-run them while they are still going.
- **Kids' look ("too dark, not vibrant"):** `85_v5_vibrance.py` - Khronos PBR Neutral view transform (AgX washed the lava
  out to salmon), more ambient for the indoor sets, coloured accent lights and glowing crystals so a lava set is not one
  single orange, saturated sky/grass/houses, cyan rims on the characters against the orange lava.
