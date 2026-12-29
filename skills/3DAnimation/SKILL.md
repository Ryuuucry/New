---
name: 3DAnimation
description: Standalone, HF-resumable, self-improving Blender 5.2+ GPU workflow for vertical 9:16 (1080x1920, 30fps) mythic/cosmic 3D storytelling animations. Uses reference-first locked CC0 rigged hero characters (never rebuilt from scratch), hybrid 2D ASS captions + focal 3D elements, multi-source CC0/PD PBR & 3D assets, Cycles GPU + AgX, resumable PNG frame chunks synced to private HF dataset, and closed-loop EVOLUTION.md self-improvement.
---

# `3DAnimation` — Self-Improving Mythic/Cosmic 3D Animation Skill

> **Commands for the current video: `HOW_TO_USE.md`.** Working files are `checkpoints/audio_final`, `checkpoints/frames_final`, `checkpoints/scene_final.blend`.

> **Resuming? Read `HANDOFF.md` first:** current state, open question, next steps and the user's rules.

> **Strict Isolation Rule:** This skill is completely standalone. Do NOT load or mix rules from legacy Shorts/stickman/Remotion/Three.js skills when working in `3DAnimation`.

---

## 0. CURRENT PIPELINE (v3; sections below are v1 background, v3 wins on conflict)

| Step | Command |
|---|---|
| 1 Pull | `python3 scripts/bootstrap.py` (HF -> local; needs `HF_TOKEN`, `FISH_API_KEY` in the environment, never on disk) |
| 2 Voice + word stamps | `python3 scripts/audio_engine.py vo --script checkpoints/audio_v3/script.json --work checkpoints/audio_v3` |
| 3 Hero in use: classic blue (only if the character changes) | `blender -b --python scripts/character_classic.py -- prep assets/characters/candidates/thingiverse_3438672 WORK`, `python3 scripts/character_classic_regions.py WORK`, `blender -b archive_new52/hero_char.blend --python scripts/character_classic.py -- build WORK assets/characters/hero_char.blend assets/characters/hero_char.glb`. CC BY: credit JoshSTLsharer in the video description |
| 3a Earlier New 52 hero (kept in `archive_new52/`) | `blender -b archive_v3/hero_char.blend --python scripts/character_asset_pass.py -- assets/characters/hero_char.blend assets/characters/hero_char.glb` (`archive_v3` = output of `character_new52.py`) |
| 3b Turnaround gate | `blender -b HERO --python scripts/turnaround.py -- OUT_DIR`, then compose beside the user's picture |
| 4 Rig gate | `blender -b HERO --python scripts/rig_and_anim.py -- verify` **and look at** `scripts/rig_stress_test.py` (6 poses x 2 views) |
| 5 Build scene | `blender -b --python scripts/build_preview_v3.py -- --timeline checkpoints/audio_v3/timeline.json --out S.blend` (prints `ANIM_JOINTS ALL_OK`) |
| 5b Roulette | `blender -b --python scripts/roulette_build.py -- --cards assets/decals/roulette_v4 --out assets/props/roulette.blend --render RDIR --frames 1-117` (transparent PNGs; pass RDIR as `--hero-card` in step 10) |
| 6 Captions + SFX markers (**re-run after EVERY scene build**) | `python3 scripts/timing_v3.py --work checkpoints/audio_v3 --scene S.json --ass checkpoints/audio_v3/caps.ass` |
| 7 Mix | `python3 scripts/audio_engine.py mix3 --work checkpoints/audio_v3 --out checkpoints/mix_30s_v3.wav` |
| 8 Gate (0 FAIL before any render) | `python3 scripts/checker.py --scene-check S.blend --out-dir checkpoints/check_v3` |
| 9 Render | `python3 scripts/render_fast.py --blend S.blend --frames-dir checkpoints/frames_v3 --workers 4 --scale 67` (nothing else on the box: 2 cores) |
| 10 Assemble | `python3 scripts/overlay_2d.py --frames checkpoints/frames_v3 --scene S.json --ass checkpoints/audio_v3/caps.ass --audio checkpoints/mix_30s_v3.wav --hero-card RDIR --out renders/preview_30s_v3.mp4` |
| 11 Check | `python3 scripts/checker.py --v2 --video X.mp4 --ass .. --timeline .. --cues checkpoints/audio_v3/sfx_markers.json --scene S.json --out-dir checkpoints/check_v3 --label v3` |

### Rules learned in v3
- **Fit bones to the mesh before posing.** `rig_and_anim.fit_joints()` puts each joint where the parent and child weights cross. If a hand looks broken, measure this first; constraints cannot hide a misplaced pivot.
- **Never aim bones one by one.** Pose with `rg.solve(arm, left, right, ...)` (IK + pole + limits + three forearm twist bones) and animate with `rg.act(...)` (anticipation, overshoot, settle, 4 % drift). Add poses to `rg.ARM` as direction vectors.
- **A numeric rig pass is not enough:** v3's first pass was `RIG_VERIFY PASS` with visibly broken fingers. Always open the stress sheet.
- **Every shot has three layers** from `world_kit.py`: `foreground()` debris at the frame edge, `dais()` + `terrain()`, `skyline()` + `ridge()` + `mist()`. Environment meshes are named `ENV_*` and must carry colour + normal + roughness maps.
- **Rock is geometry, not bump:** `character_new52.py` subdivides the bare skin and carves cracks, chips and the scowl into the mesh; bump (<= .45, gated) only adds grain.
- **Bulk the bones with the skin:** fit the joints on the clean mesh, then pass bones and vertices through the same `bulk()` field. Fitting after bulking misplaces the knuckles. Scale hands evenly in all axes or the thumb splays.
- **Close-up the hands** (`middle_01_*` at ~1 m) for every fist pose; the 12-up stress sheet is too small to show a loose thumb.
- **Big arms rule out crossed-arm poses:** `cross` clips the chest on this body; use `stance`.
- **SFX come from the animation:** `play()` in the builder calls `mark(kind, frame)`; `timing_v3.py` turns those marks into layered sounds.

- **A new hero in old cameras needs test stills, not only the gate.** The scene check passed 11 of 11 while a hand covered his face, a fist left the frame and a hand sank into the brother. Render two small frames per shot and look (`render_fast.py --frames 60,100,... --scale 40 --no-sync --frames-dir /tmp/stills`).

### RULE: beats first, on one frame timeline (from `12valor`, MIT, rules only; no Three.js, no browser, no 2D sprites)
1. **Block before you pose.** Write `shots` and `beats` first. Each beat has an `action`, a `look` (what the eyes are on) and, when something happens to the character, a `react`. Shots and beats each cover every frame exactly once.
2. **The voice is the clock.** `rig_and_anim.plan_from_audio(timeline, cuts, beats)` puts every beat on the measured frame of its spoken word. `check_plan(plan)` must return `[]` before anything is keyed.
3. **Every beat has an eyeline.** Aim with `gaze_angles(arm, bone, target)` at a real point in the scene. Eyes lead, the head follows, the chest turns about a third as far.
4. **Reactions have four parts:** small move the other way (5 frames), fast hit with overshoot (4), hold (14 or more, still drifting), settle to about 70 %. Use `reaction(at, end)` for people from the pack and `react(...)` + `act(...)` for the hero. A second person reacts 3 frames later, never on the same frame.
5. **Leave room:** a beat with a reaction needs at least 21 frames.

### RULE: contact sheet before any full render (enforced)
`python3 scripts/contact_sheet.py make --blend S.blend --scene S.json --out checkpoints/qa`, open the sheet, look at **every** picture (framing, clipping, eyelines, readable reactions, captions), fix, make it again, then `approve --note "what was checked"`. `render_fast.py` refuses more than 60 frames of a `.blend` without an approved sheet; any change to the file needs a new one. Never approve a sheet you did not open. Do not run it while another `render_fast.py` is running (they share a job folder).

### RULE: background people come from the NPC pack
`assets/npcs/npc_pack.blend`: `NPC_Mom`, `NPC_Kid` (red balloon), `NPC_Grandpa` (beanie), `NPC_Scarf`. Built by `scripts/npc_factory.py` from CC0 KayKit parts.
```python
import npc_factory as nf
N = nf.load_pack(["NPC_Mom", "NPC_Kid"]); N["NPC_Mom"].location = (-1.2, 0, 0)
nf.outfit(N["NPC_Mom"], top="#7a3b8f", hair="#222222")            # skin hair top trim pants shoes acc (+ socks on the kid)
nf.play(N["NPC_Kid"], "startled_recoil", f0=1, at=40, end=90, target=hero_head)   # idle_look | point_up_awe | walk_stroll | startled_recoil
```
Keep them simpler than the hero: satin (roughness 0.45-0.60), no bump, no textures. Real heights: adults 1.38-1.48 m, kid 0.98 m, hero 2.05 m. `walk_stroll` walks on the spot: move the armature as well. New person = new row in `CAST`, then `build`, `npc_check.py`, and a new proof sheet for the user.

### RULE: every finished video gets its post text
Follow `references/posting.md` and write `renders/<video name>.post.md`: 3 titles, description with credits, hashtags, tags, pinned comment, cover time, TikTok/Reels caption. Take the credits from `references/ASSET_SOURCES.md`. A video is not finished without it.

### RULE: recorded sound effects, not formulas
Use `mix3 --real CUES.json` with clips from `assets/sfx/catalog.json` (see `assets/sfx/README.md`). After each mix, transcribe it and compare with the script: every word must still be recognised. The music bed is still synthetic.

### RULE: ASSET-FIRST (never build from scratch by default)
1. Before writing ANY custom mesh code for a character, prop, or world piece, search for an existing CC0 / public-domain model, material or HDRI: Poly Haven, Sketchfab (`license=cc0`), Quaternius, ambientCG, NASA 3D, Smithsonian, OpenGameArt, Blender Studio.
2. Fetch the closest match, look at it, then reshape or retexture it. Build custom parts only where nothing close exists, and write down what was searched and why it was rejected.
3. Log every fetched model in `references/ASSET_SOURCES.md` (source, id, licence, where it is used). Check the licence on the asset's own page: fan models of known characters are often marked CC0 without the right to do so, so do not use them.

### RULE: 360 turnaround gate
Before any full render: Front, 3/4, Side, Back and Face (`scripts/turnaround.py`) beside the user's picture. List every mismatch, do one targeted fix pass, render it again, and send it to the user. STOP until they approve.

### RULE: how the roulette works (measured on the reference `pDLYkPK_T3A`)
Fast spin that eases out -> runs PAST the hero card and stops on the decoy -> decoy card pops, needle behind it -> needle turns orange and leans, strip sags and tilts -> strip is dragged BACK one card -> hero card pops, title fades in under the strip while it is still on screen. The hero stands behind the strip as a dark silhouette from frame 1 and lights up on the slip. Cards are pictures of real 3D models; the rails stay still.

### RULE: ask the user for a reference picture FIRST
Before designing or changing any character, ask: "Do you have a reference photo, and which version of the character do you want (comic era, film, game)?" The user's picture beats web refs and beats "canon". Only fall back to the web search below if they have none. Write the look into `references/character_dna.json` -> `user_look_ref`.

### RULE: pass the likeness check before any full render
Read `references/CHARACTER_ACCURACY.md`. Render the hero in **the same crop and angle as the user's picture**, compare the head part by part (skull, helmet line, eyes, brow, nose, mouth, chin, neck, light lines, emblem), and send the user the side-by-side. Matching armour does not count as a match. Fix every "off" row first: the render is 30 minutes, the check is one.

### RULE: check how names are pronounced
Listen for / ASR-check every proper name in the narration. Put the phonetic spelling in the script line's `say` field and bump `take` (the cache key uses `text`, not `say`). Darkseid is said **"Dark-side"**, never "dark-sed". Test names with NO script hint: v2 passed because the ASR was prompted with the script and "heard" the right name. The video check now does this for every line with a `say`.

### RULE: search the web for how a character looks BEFORE building or refining it
1. Run `python3 scripts/char_refs.py --name NAME --fandom WIKI --page "PAGE"` and also do a web image/text search (front, side, face, costume, colours). Never model a known character from memory.
2. Open the sheet. Write down in `references/character_dna.json` -> `web_look_refs`: silhouette, face, costume pieces, colours, signature items, which era/version was picked, and the source URLs.
3. Put the real look in the first row of `target_char_sheet.jpg` / `character_compare_vN.jpg`; list every mismatch as must-fix or accepted before locking `hero_char.blend`.
4. Same rule for side characters, props, places and symbols (villains, weapons, planets, logos).
5. Look reference only: do not paste or trace downloaded art into the video. Known characters are someone's IP; tell the user.

---

## 1. HF Auto-Resume & Live Checkpointing (`scripts/sync_hf.py`)
- **Private HF Dataset:** `Ryuuxxz/colab-mcp-storage` · Prefix: `skills/3DAnimation/`
- **On every session start:** Verify `HF_TOKEN` is set (NEVER print it), run `python3 scripts/sync_hf.py --pull`, read `STATE.json`, and skip every completed phase/locked character/valid rendered frame PNG.
- **Auto-Save:** Atomically update `STATE.json` and run `sync_hf.py --push` after every completed step; during any render >2 min, run `sync_hf.py --push-frames` every **~30–60 frames** (~8 min max loss window).
- **Security:** Strictly exclude `.env*`, `*token*`, `*secret*`, `*key*`, `/tmp` logs, and `__pycache__`.

---

## 2. Core Production Spec (`references/REFERENCE_DNA.md`)
- **Format:** `720 × 1280` (9:16 vertical) · `24 fps` · `H.264 (libx264, yuv420p, crf 18)` · `AAC 192k 48kHz stereo`
- **Hybrid Captions + 3D Elements (`caption_dna.json` + `elements_3d_dna.json`):**
  - **2D Screen-Space Captions (`scripts/caption_engine.py`):** SIL OFL `Montserrat ExtraBold` (body, 64px, `#FFFFFF` + `#FFD54F` gold / `#FF6B6B` crimson emphasis) and `Montserrat Black` (hook, 76px uppercase), `PlayRes 720×1280`, `WrapStyle: 2`, `5.2px` black outline + subtle translucent dark scrim (`C1`), balanced zero-orphan wraps in `>=18%` bottom safe zone (`C2`), 2-stage overshoot pop `90% -> 105% -> 100%` in `140ms` (`C3`), burned via FFmpeg `ass=...:fontsdir=fonts/` after scaling with NO `force_style` wipe.
  - **Focal 3D Elements ("The 3D Thing", `scripts/elements_3d.py`):** True 3D lit Intro Roulette Carousel (`E1`), deeply beveled metallic `Cinzel-Bold.ttf` 3D Hero Title Card (`E2`), world-anchored lit Mother Box palm artifact (`E3`), monumental Sacred Omega Portal Ring (`E4`), and world-anchored zigzag 3D Omega Beams striking real NASA 3D asteroid debris (`E5`).
- **Character Pipeline (`references/character_dna.json` + `scripts/character_builder.py`):**
  - **NO scratch primitive rebuilds!** Always adapt verified CC0 rigged base meshes (`assets/models/quaternius_superhero_male.glb`, 65-bone humanoid + articulated fingers), derive fitted armature-deforming armor from base topology (`Solidify` `use_even_offset=False`, NO un-clamped Bevel on open tri-shells), add custom high-res decals (`FaceDecalUV` stone cracks + `omega_crest_decal.png`), pack all textures, and **LOCK** `assets/characters/hero_char.blend` + `.glb`.
  - All scene scripts MUST load `assets/characters/hero_char.blend` via `scene_helpers.load_locked_hero_character()`.
- **Render Engine (Blender 5.2+ on Tesla T4 / NVIDIA GPU):**
  - `CYCLES` + `GPU` (`CUDA` preferred on Tesla T4 Turing without RT cores to skip OptiX JIT stalls; `OPTIX` on RTX) + `OPENIMAGEDENOISE` GPU (`RGB_ALBEDO_NORMAL`) + `use_persistent_data = True`
  - **Parallel GPU Workers:** Run `render_preview_30s.py --workers 4` (`--threads 1` per Blender worker, ~4.3 GiB / 15.3 GiB VRAM, ~4.6 GiB / 12 GiB RAM) to keep Tesla T4 at `100%` utilization / `70W` TDP across CPU compositor/PNG bubbles (`~2.13s/f` effective).
  - Resumable PNG sequence (`checkpoints/frames/frame_0001.png ...`) skipping existing valid PNGs!
  - `AgX` (`AgX - Medium High Contrast`) + Blender 5.2 `scene.compositing_node_group` (`compositor_device='CPU'`, `Glare Type='Bloom'`)
- **Audio:** Zero voice cloning. Procedural sub-weighted cinematic drone + cut-locked hits mastered via `loudnorm=I=-16:TP=-1.5:LRA=7`, low-passed `<1.85 kHz` (`>2 kHz` pause floor `<= -50 dBFS`).
- **Scratch & Log Hygiene:** Keep all temporary files and verbose logs in `/tmp/wkflw_3DAnimation/*.log 2>&1`.

---

## 3. Mandatory Multi-Source Asset Pipeline (`scripts/asset_fetcher.py`)
Live verified CC0/Public Domain sources: `polyhaven` (HDRIs/PBR/models), `ambientcg` (1K/2K PBR + ORM packing), `nasa3d` (Public Domain asteroids/spacecraft GLB), `smithsonian` (CC0 scanned artifacts GLB), plus local `assets/models/` CC0 rigged humanoids (`Quaternius`) and `assets/decals/`.
- **Color Space & Imported GLB Sanitization Law:** `albedo` = `sRGB`, `normal`/`roughness`/`metallic`/`ao`/`orm` = `Non-Color`, `HDRI` = `Linear Rec.709`. Use `BOX` triplanar projection (`projection_blend=0.25`) on procedural meshes and dedicated `FaceDecalUV` on character facial decals. On imported NASA/LWO `.glb` meshes, always strip broken `custom_normal` attributes, bake scale into vertices, verify outward radial normals, and generate a `UVMap` so Tangent-space `NormalMap` never collapses to black.

---

## 4. Mandatory Closed-Loop QA & Self-Improvement (`EVOLUTION.md`)
```text
1. RESUME     -> sync_hf.py --pull -> trust STATE.json + locked hero_char.blend
2. BUILD      -> Build .blend loading locked hero + elements_3d.py + multi-source PBR
3. PRE-CHECK  -> python3 scripts/checker.py --scene-check scene.blend --out-dir qa_pre
                 (Fix ANY FAIL before spending GPU render time!)
4. RENDER     -> Resumable PNG sequence (skip valid PNGs) + sync_hf.py --push-frames every ~45-60 frames
5. ASSEMBLE   -> FFmpeg libx264 + clean mastered audio + burn 2D ASS captions via caption_engine.py
6. POST-CHECK -> python3 scripts/checker.py --video preview_30s.mp4 --ass preview_30s.ass --out-dir checkpoints/sheets
7. INSPECT    -> Visually inspect preview_sheet.jpg, compare_vs_ref.jpg, caption_compare.jpg, elements_3d_compare.jpg
8. CRITIQUE & FIX -> Re-render ONLY affected frames for 1 targeted fix pass, re-check, log Before/After in EVOLUTION.md, promote wins to SKILL.md
9. AUTO-SAVE  -> Update STATE.json atomically + sync_hf.py --push -> HARD STOP at 30s Preview Gate!
```
