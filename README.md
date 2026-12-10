# Robo-Skill: make a Roblox-style animated Short in Blender, start to finish

Six Claude skills and every script used to make the "Roblox Video" Shorts (vertical 1080x1920, 30 fps, voiceover-driven,
blocky R6 characters) in Blender 5.x, driven by Claude through the Blender MCP add-on. Roblox Video 5
("I jumped inside a volcano") was made exactly this way; its full script set is in `reference/roblox-video-5`.

## What is in the repo
| Folder | What |
|---|---|
| `skills/roblox-short-pipeline` | **Start here.** The master workflow: working rules, folder layout, production order, camera, lighting, QA, saving |
| `skills/roblox-characters` | Build / restyle R6 characters (clothing textures, shoes, caps, hair, faces), StyleV2 swap |
| `skills/environments-sets-assets` | Sets: procedural blocky sets, Poly Haven PBR, story props, floor maps, ceilings, vibrance |
| `skills/character-animation` | Blocking, acting on the VO words, hand contact, facing fixes, expressions, blinks, lip-sync |
| `skills/voiceover-camera-animation` | The Dolly camera that moves on the voiceover words (reveals, push-ins, orbits, follows) |
| `skills/story-power-fx` | Power / impact / gag graphics, one unique look per moment |
| `reference/roblox-video-5/` | The complete script set of Video 5 (the newest, most complete pipeline), its script.txt, line times, expr_map |
| `assets/tex/` | Expression faces 401-480 (`faces_seq`), mouth shapes (`mouths_seq`) and `expr_map.json` |
| `tools/new_video.py` | Creates a new `Roblox Video N` folder with every script ready (paths rewritten) |
| `tools/package_skills.py` | Builds `dist/<skill>.skill` files to add the skills to Claude |

## One-time setup
1. **Blender 5.2** with the **Blender MCP add-on** (server on `localhost:9876`) and the **Claude desktop app** connected
   to Blender, so Claude can run code in your Blender.
2. **Python 3** on the PC with `pip install faster-whisper numpy` (word timings of the voiceover; models download on
   the first run).
3. A working folder `D:\Nexe` (or set `NEXE_ROOT`) with:
   - `Roblox Starter Rigs v1.2` - the R6 rigs by Softy & Paribes. **Not included here: their licence forbids
     redistributing the rigs.** Get them from the authors.
   - `Roblox HD Faces` - the base face sheet sequence (faces 1-383). Not included (no redistribution licence found);
     faces 401+ (the meme-style expressions) ARE included in `assets/tex`.
   - `characters\<Name>\<Name>.blend` - your cast, built on the Starter Rigs with the **roblox-characters** skill
     (not included for the same licence reason).
   - Optional: `.sketchfab_token.txt` (Sketchfab CC-BY/CC0 downloads), BlenderKit add-on (free assets).
4. Add the skills to Claude: run `python tools/package_skills.py` and upload the six `dist/*.skill` files as skills
   in Claude (or copy the `skills/*` folders into your skills folder).

## Make a new video (start to end)
1. `python tools/new_video.py 6` -> `D:\Nexe\Roblox Video 6` with all scripts. Put the script in
   `02_script\script.txt` (one sentence per line, dialogue in quotes) and the voiceover in `03_audio\narration.mp3`.
2. Open Blender (MCP on), and tell Claude: *"Use the roblox-short-pipeline skill and make Roblox Video 6"*.
   Claude follows this order (each script is in `08_short\scripts`; the skill says what to change per video):

| # | Step | Script(s) | Skill |
|---|---|---|---|
| 1 | Word timings of the VO (always first; check the sentence table) | `04_blender\scripts\align_words.py`, `19_narration_wav.py`, `23_line_times.py` | pipeline |
| 2 | Cast (copy the last video's cast, or swap in restyled characters) | `00_config.py`, `01_copy_cast.py` / `01b_v5_swap_styleV2.py` | characters |
| 3 | Sets: reuse earlier sets, or build new ones procedurally + PBR | `10_v5_build_sets.py`, `11_v5_pbr.py`, `13_floor_maps.py` | environments |
| 4 | Assemble `short.blend` (sets + cast + narration + Dolly camera rig) | `20_assemble_short.py` | pipeline |
| 5 | Blocking: a SHOTS table (one shot per line), poses, paths, turns, props | `21b_v5_poses.py`, `24_animate.py` | animation |
| 6 | Story objects and creatures acting on the VO | `24c_v5_story.py` | animation / environments |
| 7 | Voiceover camera (plan per shot, keys on words, QA, fixes) | `60_vo_camera.py`, check with `26d_v5_cam_sheet.py` | camera |
| 8 | Faces: expressions on story beats, blinks, lip-sync ONLY on quoted dialogue | `55_faces_lipsync.py` | animation |
| 9 | FX: one unique graphic per power / gag moment | `57_v5_story_fx.py` | fx |
| 10 | Lighting: set pass + light-linked 3-point rig per character | `84_v5_env_lighting.py`, `83_char_lights.py` | pipeline |
| 11 | Kids-vibrant pass | `85_v5_vibrance.py` | environments |
| 12 | QA: clipping / feet / camera-near sweep, then fix and re-run | `70_qa_sweep.py` | animation |
| 13 | Preview = viewport playblast with the voiceover (no renders) | `26_playblast.py` | pipeline |

   After any change to blocking (step 5), re-run steps 6, 8 and 9 (blocking clears the rig actions) and re-check the
   camera of the shots that moved.
3. Final render only when you want it (Cycles/EEVEE settings come from the previous video), then the sound mix.

## House rules the skills enforce
- Work in the real .blend, back up before every big step (`short_backup_before_<step>.blend`).
- Previews are viewport playblasts in Material Preview, never full renders.
- Every camera move and every action lands on the VO word that names it; dialogue (quotes) is lip-synced, narration
  never.
- FX: never repeat an effect, anticipation first, only where the script names a power or a gag lands.
- Store "home" positions in story scripts so re-runs never drift; one SHOTS / PLAN entry per shot, always.
