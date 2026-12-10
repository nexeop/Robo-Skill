---
name: "environments-sets-assets"
description: "Build, dress or fix Blender sets and assets for Roblox-style Shorts: PBR materials, props, realistic ceilings, optimisation, credits. Character looks are in roblox-characters."
---

# Environments, Sets & Assets

Character looks (clothing textures, shoes, caps, hair, face marks) live in the **roblox-characters** skill.

Follow roblox-short-pipeline:
- Back up first; preserve cameras, characters, lighting and composition.
- Check in EEVEE; compare against the reference side by side.
- Respect licences and keep credits.

## Set dressing pipeline
- **`41_env_lib.py`:**
  - `ph_tex` / `pbr_world`: Poly Haven textures with world-space box mapping, handling col_1 variants.
  - `bk_search` / `bk_import` for BlenderKit.
  - `optimize(root, max_faces, tex_px=1024)`.
  - `place / hang / on_wall / surface_z`.
  - `cam_clearance` and `char_overlaps` checks.
- **`45_set_env.py` + `art/<set>.json` plans:**
  - Stages: materials (swaps keep `obj["orig_mats"]`), arch (boxes, baseboards, windows, image decals with alpha, rugs, bunting), props (keep / drop for multi-variant assets, copies, hang, wall, place), check.
  - `46_inspect_set.py` lists set objects, shot cameras and character spots.
- **Lessons:**
  - **Multi-variant downloads** (plants, cones, hydrants): keep or drop by name, iterating over names, never the live collection (avoids "StructRNA removed").
  - **Check that Sketchfab models are what you think** before placing them (a whole miniature field came in instead of a goalpost); delete them and their credits if wrong.
  - **Decimate scans** (a tree went from 1.07M to 161k faces) and keep the original mesh with a fake user.
  - **Image decals** need an alpha material, or they show black backgrounds.
  - **Floors:** dirty marble looked bad; clean interior tiles at roughness 0.2 worked.
  - **Clipping:** check props against character paths (e.g. move a hydrant that clips a runner).

## Story dressing per video (`11_vN_dressing.py`, Video 3 and 4 pattern)
- **Inventory first:** list objects per `SET_<Name>` by keyword (desk, bus, table, clock, ...) and their bounds, so you only build what's missing (Video 4: the kitchen already had a dining set with 4 chairs; the classroom has 12 desks in 4 columns x 3 rows facing the chalkboard at +Y).
- **Procedural, blocky, no downloads:** bmesh boxes/cylinders/ellipsoids/metaballs + simple materials read as Roblox. One root empty `V<N>_<Prop>` per prop with parts parented, so blocking animates the root. Give story-facing data as custom props (e.g. `glasses_local`, mannequin `home_loc/home_rz` + `circle_loc/circle_rz`, `v4state = messy/clean`).
- **Characters are R6 at 1.12 m tall**; size story props to them (a skeleton with an R6-size skull so the teacher's `Teacher_Glasses` object fits; mannequins = blank R6 bodies). Front of a character = +Y.
- **Hiding set furniture** (living room -> bedroom): set `hide_render/hide_viewport` and flag `v<N>_hidden`; the re-run clean-up un-hides only flagged objects.
- **Re-runnable clean-up:** collect `V<N>_*` collection NAMES first, then remove by name (deleting while iterating the live list raised "StructRNA of type Collection has been removed").
- **Doors in walls:** a hidden wire cutter + `BOOLEAN` DIFFERENCE (EXACT) modifiers named `V<N>_DoorCut` on the wall and baseboards it crosses; door slab under a hinge empty; a short hallway box with its own point light behind it.
- **Clash check after placing crowds:** bounding-box test of every new object against non-V<N> set meshes (Video 4: the outer mannequin arcs first stood inside the mall corridor planters; narrowing the arc to 26-154 deg fixed it).
- **Multiple states** (messy/clean room, standing/seated skeleton): build both, hide the later state; blocking keys visibility.

## Story objects keyed after blocking (`24c_v4_story.py`)
- Desks spun 180 deg round each desk/chair pair: key location+rotation with a 90 deg mid key on the swing arc (straight
  interpolation passes through the pivot), same frames as the seated kids' turn; include the notebooks on each desk.
- **Material tint on a story beat** (a character splattered red): insert a Mix (RGBA) before Base Color and KEY its Factor
  on every material of that character. A driver on the node-tree Factor stayed `is_valid = False` in Blender 5.2.
  **Shared materials first** (`MAT_V2_ShoeTread` had 14 users, `MAT_V2_Chrome`): give the character its own copy or the
  whole cast changes colour.
- **Don't reuse a bone-parented mesh on another object** (the teacher's glasses on a skeleton skull sat sideways and inside
  the skull): build the accessory in the target's own frame (front = +Y), sized to it.
- Door frozen mid-action: check the camera can still see past the slab (35 deg hid Mom; 68 deg works).
- Seated payoff props must be visible over furniture: a seated R6 skeleton behind a 0.9 m desk showed only its skull;
  the chair moved beside the desk.
- Viewport stills per shot through the blocking camera: `26b_v4_shot_viewport.py` (AT frames, CAMS overrides).

## Realistic ceilings (`56_ceilings.py`, STAGE apply / restore)
- **The old fake:** one plane with emission 0.35, a flat grey sheet. Drop the emission to about 0.08-0.10 and build the realism instead.
- **Plaster rooms (kitchen, living room):**
  - Keep the Poly Haven painted-plaster maps.
  - Base colour x warm tint (1, 0.955, 0.89) x wall-junction falloff x AO^0.6 x faint mottling:
    - falloff: smoothstep of the distance to the nearest wall, strength 0.45 over 1.2 m;
    - AO distance 0.6;
    - mottling: noise scale 0.8, 0.94-1.04.
  - A coved crown moulding is swept round the room as 4 mitred profile rings.
  - Recessed downlights (satin trim plus a warm emissive lens) placed away from pendants.
- **Classroom and mall:** a suspended acoustic-tile material in world space:
  - a 0.6 m grid of raised white T-bars (fract plus map range);
  - fissured tiles (Voronoi edge specks plus a noise tint);
  - a bump, and the wall falloff.
  - Fluorescent troffers aligned to the grid (classroom 0.6 x 1.2, mall 1.2 x 1.2), with a frame, an emissive diffuser and louvres. Plus a wall-angle trim.
- **Room bounds:** raycast from the ceiling centre at ceiling height minus 0.15 m in ±x/±y.
- **Re-runnable:** it removes its own `CEIL_*` nodes and the `<Set>_CeilingDetail` collection.

## Character looks
See the **roblox-characters** skill (clothing templates, sneakers, backwards cap, hair locks, face marks, user-supplied parts, saving character assets).


## Procedural sets + PBR (Video 5)
- `10_v5_build_sets.py`: six new locations built from bmesh boxes/cones/lathes (volcano by spinning a profile), story
  props as root empties (`V5_<Prop>`) with parts parented, character marks as `SPOT_<Set>_<Who>` empties.
- `11_v5_pbr.py`: swaps the placeholder materials for Poly Haven sets via `41_env_lib.pbr_world` (world-space box
  mapping, tint), and adds emissive Voronoi lava cracks on top of the PBR rock (`add_cracks`).
- World: sky colour for camera rays only (Light Path mix) with a low ambient, so indoor sets aren't lit by the sky.
- Lava: colour from emission only, dark base colour, or the set lights blow it out to white.
- Volume fog boxes, embers, glow halos must be excluded from the floor maps (`SKIP_WORDS`), the camera search
  (`globally_excluded`) and the QA ray checks: they are not walls.
- Round rooms: the convex hull of a cylinder wall is the whole floor - skip `_Walls` in the floor-map outlines.
- `10c_v5_bat_redesign.py`: kid-friendly creature (big eyes with pupil and shine, fangs, ears, scalloped wings with a
  glowing edge); face creatures toward the camera while they hover so the eyes read, and keep swarms off the
  camera-to-face line.
- `85_v5_vibrance.py`: the vibrant pass (see roblox-short-pipeline).
