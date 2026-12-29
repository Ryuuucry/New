# HANDOFF: start here in a new chat (written 2026-12-28)

**Say this to a new chat:** "Read `skills/3DAnimation/HANDOFF.md` and continue the Darkseid video."

## Where things stand
- Project: 30 s vertical preview, "What If You Were Born as Darkseid", made with this skill only.
- Preview v3 is finished (`renders/preview_30s_v3.mp4` on Hugging Face) but shows an **older Darkseid**, not the current one.
- The user then picked a new look, **classic blue Darkseid**. He is built, coloured, rigged, without cape, and is now `assets/characters/hero_char.blend` / `.glb`.
- **HARD STOP: the user has not approved him yet. Do not render the 30 s video before a clear yes.**

## User decisions (2026-12-28)
Keep the blue gauntlets. Smooth the shoulders and arms: done (`blend_muscles()`, sheet `checkpoints/sheets/classic_arms_before_after.jpg`, previous hero in `archive_classic_v1/`). Still open: final approval of the smoothed hero.

## Next steps, in order
1. Get the approval of the smoothed hero.
2. Colab runtime must have a **T4 GPU** (the last one was CPU only). Pull everything: `python3 scripts/bootstrap.py`.
3. Re-render the roulette hero card: `assets/decals/roulette_v4/a_hero.png` still shows the old hero (`scripts/roulette_thumbs.py`, then `roulette_cards.py`, `roulette_build.py`).
4. Rebuild the scene with the new hero. **`build_preview_v3.py` has not been run with him yet**: the brother figure's part names were updated, but untested. Check cameras, eye beams, and that no hand or gauntlet cuts into the body.
5. Follow the pipeline table in `SKILL.md` section 0: captions and sound markers, mix, gate (0 FAIL), show the user stills, and only then render, assemble and check.

## The look the user asked for
The picture was a comic drawing of classic Darkseid sent in chat. It is copyrighted, so it is **not saved anywhere: ask for it again** if a side-by-side is needed. In words: muted steel-blue sleeveless tunic, short skirt with a front flap, blue helmet with a pale edge around a grey stone face, red eyes, dark sinewy neck, bare grey muscular arms held behind the back, pale slate belt of three bands with upright blocks, a strip of bare grey thigh, thigh-high blue boots with knee pads. The yellow edge light from the left is lighting, not costume.

**Known differences from the picture:** gauntlets; one-piece belt with a buckle; neck mostly hidden by the helmet; slimmer legs; a small skin crease on the shoulder when the arms are fully raised.

## How this hero was made
- Source: Thingiverse 3438672 "Darksied" by JoshSTLsharer, CC BY. Files in `assets/characters/candidates/thingiverse_3438672/` (Hugging Face).
- Scripts: `scripts/character_classic.py` and `scripts/character_classic_regions.py`. Commands are in `SKILL.md`, step 3. Rebuild takes under a minute; saved work files are in `checkpoints/classic_work/`.
- The right hand was fused to the cape, so the right arm and gauntlet are the left ones mirrored. The left boot is the right one mirrored. The short boots were extended up the leg. Hands come from the previous hero because the sculpted fists cannot open.
- Same skeleton and pose library as before, plus shoulder helper bones. `RIG_VERIFY PASS`, 6 of 6 test poses OK.
- Sheets: `checkpoints/sheets/classic_turnaround.jpg`, `classic_poses.jpg`. What went wrong and why: `references/CHARACTER_ACCURACY.md`, `EVOLUTION.md`.
- Previous New 52 hero: `archive_new52/hero_char.blend` (also the input the build needs: do not delete).

## Must be in the video description
`Darkseid model based on "Darksied" by JoshSTLsharer, thingiverse.com/thing:3438672, CC BY, modified`
Darkseid himself belongs to DC; the licence covers the mesh only.

## Rules the user set
- Ask for a reference photo and which version of the character, before building one.
- Look first, then build: find an existing free model before making geometry. Do not rebuild from scratch what already works.
- Turnaround and pose sheet beside the user's picture before any video render.
- Darkseid is spoken "Dark-side" (put it in the script line's `say` field).
- Never write, print or upload tokens or keys. Do not upload the user's comic pictures.
- Output 1080x1920, 30 fps, MP4 in `renders/`. Where older sections of `SKILL.md` say 720x1280 or 24 fps, this wins.
- Keep this skill separate from the stickman and Ricks tools. Short replies.

## Background people (2026-12-28, waiting for the user's approval)
- Proof: `npc_pack_proof.jpg`. Do not put the NPCs in a video or render 30 s with them before the user says yes.
- Pure Blender only: no Three.js, browser rendering or 2D sprite cards. Only the workflow rules of `12valor` were adopted.
- `render_fast.py` now needs an approved contact sheet for renders over 60 frames.

## Where things are saved
- **Hugging Face** (private dataset `Ryuuxxz/colab-mcp-storage`, folder `skills/3DAnimation/`): everything, including models, audio, scene and videos.
- **GitHub** (`Ryuuucry/New`, branch `claude/modest-cerf-6k6dag`): scripts and notes only, no pull request opened. The repo was publicly readable on 2026-12-28.

## Working tips
- The Colab connector gets a new name after each restart, and calls are cut off after about 60 s: start long jobs in the background and poll.
- Quick close-ups of any part in any pose: `scripts/look.py` (works on CPU, about 15 s per view). On CPU the turnaround takes about 70 s per view.
- Look at arms from the side and back, not only the front.
