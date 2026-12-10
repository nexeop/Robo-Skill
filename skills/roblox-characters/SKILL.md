---
name: roblox-characters
description: Build or restyle blocky Roblox-style (R6) characters in Blender from a reference image: clothing textures, mesh shoes/caps, hair, face marks, user-supplied parts, saving character assets.
---

# Roblox Characters (R6, Blender)

Use this skill when the user says "make <character> look like this" (an image) or wants a new cast member. Follow roblox-short-pipeline (check first, EEVEE, before/after). For expressions and lip-sync, use character-animation. The scripts referred to below are in this skill's `scripts/` folder (on the user's PC they live in the video's folder, e.g. `D:\Nexe\Roblox Video 1\08_short\scripts`).

## Rules from the user
- **Match the reference exactly.** Iterate with side-by-side renders until it does: reference | front | 3/4 | back, plus head close-ups.
- **"Shoes as mesh, cap and cloth in texture":** clothes go on the shirt/pants templates; shoes are real geometry; the cap is geometry (it needs a brim) with a fabric texture.
- **Keep the rig, every action, the face/expression system, props and prop parenting.**
- **If the user supplies a part** (hair, an accessory), use theirs, fit it, and never replace it. When they say "I've set it properly", don't touch the character again; just check and save.
- **Reusable characters** are saved as assets in `D:\Nexe\characters\<Name>\<Name>.blend`: the collection `CHR_<Name>` marked as an asset, at the rest pose, with textures copied to `characters/<Name>/tex`.
- **Back up first:** `short_backup_before_<char>_v2.blend`.

## How the characters are built
- **Rig:** Starter Blocky R6 at object scale 0.216.
  - Parts: `<Name>_Head` (bone-parented to `Head.001` at local rotation 90, 0, 0), `_Torso`, `_RightArm`, `_LeftArm`, `_RightLeg`, `_LeftLeg` (Armature modifier).
  - Alternate heads `_ManHead` / `_WomanHead` are switched by drivers; leave them alone.
- **Sizes:** the head is 0.258 m; limbs are 0.216 x 0.216 x 0.432 m. Measure with `oriented(obj, Rt, F, U)` at `pose_position = "REST"`, never with world AABBs.
- **Material `MAT_<Name>`:** Skin → Pants → Shirt → Face (`Mix.002`) → MouthMix → [cheek-mark overlay] → BSDF.
  - Layer weights come from the per-object attributes `shirt_w / pants_w / face_w` ("Attribute.002" = face).
  - Shirt and Pants use the classic 585x559 template on UV `RobloxTemplate`. Face and Mouth use UV "UV Map.001".
  - Transparent template pixels show the skin; the shirt draws over the pants.
- **Template regions** (x, y, w, h) at 1x. Paint at 4x (2340x2236):
  - Torso: F (231,74,128,128), B (427,74), R (165,74,64,128), L (361,74,64,128), U (231,8,128,64), D (231,204,128,64).
  - Right limb: L (19,355), B (85,355), R (151,355), F (217,355), each 64x128; U (217,289,64,64), D (217,485).
  - Left limb: F (308,355), L (374,355), B (440,355), R (506,355); U (308,289), D (308,485).
  - Limb faces run from the top of the limb downward.
  - On the torso, R adjoins F on its right edge and the back on its left edge (mirrored for L).

## Workflow (scripts in `scripts/`)
1. **Read the reference:** list every element (garments, colours, prints, straps, backpack, sleeve length, wristband, shorts length, socks, shoes, cap, hair, face marks), and decide texture vs mesh per the user's rule.
2. **Textures with PIL in the sandbox (`51a_brother_textures.py` as the example):**
   - Fabric = colour + fine noise + edge darkening (+ ribs for cuffs, hems, socks).
   - Details drawn as layers with a slight blur: hood V collar, drawstrings with aglets, a pixel-art print from a character grid, kangaroo pocket, ribbed hem, straps with buckles, a backpack on the back face with a strap band on the sides, sleeves to about 50% with rolled cuffs, wristband, cargo pockets with flaps (outer side plus the outer half of the front), sock stripes.
   - Commit to `tex/<char>_v2/`.
3. **Look script (`51_brother_v2.py` as the example; `BSTAGE` = look / preview / restore):**
   - Swap the Shirt/Pants images, keeping the v1 paths in material props.
   - Add the face-mark overlay (bandage, X scar) on the Face UV, multiplied by `face_w`.
   - Build the accessories at REST into `CHR_<Name>/<Name>_V2_Acc`, parented to the Head object or the `Foot` bones with keep-transform.
   - Helpers come from the first half of `43_narrator_v2.py`.
4. **Sneakers (mesh):**
   - sole + tread, an upper wrapping the leg bottom with 7 mm clearance, toe box, tongue, laces;
   - side, toe-corner and heel panels in the accent colour, visible from the front;
   - 5 mm bevel plus weighted normals.
   - Keep the sole bottom at the leg bottom so the feet don't sink.
5. **Backwards cap (mesh):**
   - Crown: a superellipse dome (power 0.55 in x/y, 0.6 in z, +3 cm margin so the head corners don't poke through, top = head half-height + 0.105). Rim higher at the front: `zb = 0.060 + 0.028*y`.
   - A snapback opening at the front with a strap strip and a top button.
   - Brim: a curved plate pointing back and 38 deg to the side, 15 cm half-width, 24 cm long, with Solidify `material_offset` for a darker underside.
   - Fabric weave bump. Deep reds (about 0.26, 0.008, 0.014 linear); light reds read pink.
6. **Hair that matches a reference (`51c_brother_hair_locks.py`):**
   - Hand-placed locks: cubic Bezier centre-lines in head-local metres (x right, y front, z up), a flattened section (thickness 0.48 x width), width `w0*(1-t^1.4)*(1+0.25 sin pi t)`, roots 6-9 cm wide.
   - About 28 locks: 7 bangs fanned across the forehead to just above the brows (brows at about +0.067 m from the head centre), 3 puffs out of the cap opening, 2 temple locks, a 5-lock side fan per side with tips flicking up, 6 nape locks.
   - Plus a hair shell under the rim and a hair mass filling the snapback opening.
   - **Roots go below the cap rim** at that azimuth (rim minus 1-1.5 cm) and inside the head, or the locks pierce the cap. Don't squeeze hair into the crown afterwards; it crumples.
   - Colour: dark chocolate ramp on the `tip` attribute (roots 0.02/0.008/0.004 → tips 0.09/0.04/0.017, linear), coat 0.1, Subsurf 2 at render.
   - Flag the object `user_hair` so look rebuilds keep it.
   - **What failed:** thin procedural spikes looked fake. Free Sketchfab "Roblox hair" models (CC-BY) were wispy or long; compare thumbnails before importing, and drop their credits if unused.
7. **Preview:** `BSTAGE="preview"` (temporary scene, removed after). Iterate 2-3 rounds for clothes and 4-6 for hair.
8. **In-shot check:**
   - Accessory offset to its head/foot bone over the whole timeline under 2 mm.
   - Head mesh -Z equals the Head bone -Z for every character (a stray head rotation puts the face on the side).
   - EEVEE stills of every shot with the character.
   - Then save.

## Long hair, girl looks and shared props (Video 4 teacher "Ma'am", `81_teacher_v2.py`, `81a`, `81b`, `v4_sunglasses.py`)
- **Long hair = two objects:**
  - `<Name>_HairV2_Cap` on the Head: crown superellipse shell, 7 bangs per side, side/back volume locks.
  - `<Name>_HairV2_Long` on the `Uppertorso` bone (not the head), so head turns don't swing it through the body: a back curtain sheet (22x25 grid, `bmesh.ops.solidify`, wraps the head then flattens behind the back, jagged wavy ends at the waist), two front curtains over the shoulders to the chest, and layered locks on top for texture.
  - Locks alone look stringy and gappy; solid sheets plus locks read as full hair.
- **Curtain bangs must frame the face, never cover the eyes.** Strands run from the centre part, arc out to x 0.6-0.9 head-units at brow height, then fall down the sides of the face. Eyes sit at about x +/-0.36 (outer corner +/-0.56) on the face UV.
- **Feminine faces:** the expression faces are shared, so make a parallel set instead of editing them.
  - `81b_teacher_faces.py` is the 55a generator patched for slim arched brows (thick x0.78, arch +14), bigger brown irises with a black pupil and two catch-lights, and three curled lashes (integrated path, so they never hook back) on open, happy and blink eyes. It writes `face_0441..0480`.
  - Only her material's Face driver changes: `face + 39 if face > 400.5 and face < 440.5 else face - 1`. This is still a simple expression, and all expression and lip-sync keys stay the same.
  - Erosion/morphology on the finished PNGs failed: brows and lids merge in angry and closed faces. Regenerate from the generator instead.
- **Blush:** a soft-oval PNG on the Face UV, multiplied in before the BSDF Base Color. On a re-run, relink Base Color from the stored `v1_basecolor_from` before inserting it again, or `links[0]` is empty (IndexError).
- **One builder for a story prop that changes hands** (`v4_sunglasses.py`, `sunglasses_bm(bm, width)` in a canonical x-right / y-front / z-up frame):
  - Used on her head (lenses tilted 34 deg up, just above the bangs), in Buzz's hand and on the skeleton, so it reads as the same object.
  - Make the frame chunky (rim 5.5%, depth 6% of the width) or it reads as a wire on a phone.
  - Never reuse `obj.data` for a copy in another hand when the mesh sits off-origin in the wearer's local space. The copy flies metres away (the v1 hand copy was 6 m off). Build it at the origin and place it past the fist along the hand bone.
- **Hair clip and accessories:** put them in front of the bang surface (+0.40 head-units forward), or the bangs hide them.
- **Iteration that worked:** at least 5 preview rounds (front / 3/4 / side / back / head / head-back). Then camera-view stills of every shot with her, plus the prop hand-off frames.

## Fitting user-supplied parts
- Append the object; if it's rigged, re-target its Armature modifier to `RIG_<Name>` and parent its bones under `Head.001`.
- Check it stays within about 2 mm of the head across all frames, and keep it flagged `user_hair` (or similar).
- Don't re-fit it once the user says it's set.

## Licences
- Sketchfab: CC-BY or CC0 only; token from `D:\Nexe\.sketchfab_token.txt`, never printed.
- BlenderKit: free, Royalty Free or CC0 only. Poly Haven is CC0.
- Credits go in `<video folder>\08_short\assets\CREDITS.md` and `credits.json`. Shared assets (`D:\Nexe\characters`, the token) stay in `D:\Nexe`, outside the video folders.


## StyleV2 swap into a finished Short (Video 5, `01b_v5_swap_styleV2.py`)
- Rigs, bones and scales of the StyleV2 assets match the old ones, so the swap keeps every animation: rename the old
  character data OLD_*, append `CHR_<Name>` from `<Name>_StyleV2.blend`, give the new rig the old action and slot,
  re-parent hand props and re-target FX constraints, delete the old data.
- **Set `rig.data.pose_position = "POSE"`.** The StyleV2 assets were saved in REST position: Max and Mom never moved in
  the playblast although all their keys were there.
- **StyleV2 Narrator had no mouth system:** no `["mouth"]` property (add it, UI max 999) and no Mouth node. Add the
  Mouth image node (mouth sequence, own `MOUTHS_<Name>` copy) after `Mix.002` and before the cheek-mark mix, with a
  `mouth - 1` driver on `image_user.frame_offset`; re-assign the action afterwards.
- **His own `faces_seq` has no expression frames (401+):** point his Face image at the video's `tex/faces_seq`.
- **StyleV2 shoes reach about 4 cm below the leg:** lift every actor 4 cm (`GROUND` in 24_animate.py).
- A story tint ("Why are you orange?"): MIX blend toward orange at 0.5, not MULTIPLY (multiply vanished on dark clothes);
  plain-colour materials (the StyleV2 skin) need an RGB node feeding Base Color first.
