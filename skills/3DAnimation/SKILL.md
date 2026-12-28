---
name: 3DAnimation
description: Standalone, HF-resumable, self-improving Blender 5.2+ GPU workflow for vertical 9:16 (1080x1920, 30fps) mythic/cosmic 3D storytelling animations. Uses reference-first locked CC0 rigged hero characters (never rebuilt from scratch), hybrid 2D ASS captions + focal 3D elements, multi-source CC0/PD PBR & 3D assets, Cycles GPU + AgX, resumable PNG frame chunks synced to private HF dataset, and closed-loop EVOLUTION.md self-improvement.
---

# `3DAnimation` — Self-Improving Mythic/Cosmic 3D Animation Skill

> **Strict Isolation Rule:** This skill is completely standalone. Do NOT load or mix rules from legacy Shorts/stickman/Remotion/Three.js skills when working in `3DAnimation`.

---

## 0. CURRENT PIPELINE (v2 - use this; sections below are v1 background, v2 wins on conflict)
| Step | Command (from the skill dir) |
|---|---|
| 1 Session start | `python3 scripts/bootstrap.py` |
| 1b Character look | `python3 scripts/char_refs.py --name NAME --fandom WIKI --page "PAGE"` (rule below) |
| 2 Voice + word stamps | `python3 scripts/audio_engine.py vo --script checkpoints/audio_v2/script.json --work checkpoints/audio_v2` |
| 3 Build scene | `blender -b --python scripts/build_preview_v2.py -- --timeline checkpoints/audio_v2/timeline.json --hero assets/characters/hero_char.blend --out S.blend` |
| 4 Captions + cues (**re-run after EVERY scene build**) | `python3 scripts/timing_v2.py --work checkpoints/audio_v2 --scene S.json --ass checkpoints/audio_v2/caps.ass` |
| 5 Mix | `python3 scripts/audio_engine.py mix --work checkpoints/audio_v2 --out checkpoints/mix_30s.wav` |
| 6 Gate (0 FAIL before any render) | `python3 scripts/checker.py --scene-check S.blend --out-dir checkpoints/check_v2` |
| 7 Render | `python3 scripts/render_fast.py --blend S.blend [--scale 67] [--frames 1-90 --force]` |
| 8 Assemble | `python3 scripts/overlay_2d.py --frames checkpoints/frames_v2 --scene S.json --ass checkpoints/audio_v2/caps.ass --audio checkpoints/mix_30s.wav --hero-card portrait.jpg --out renders/preview_30s_v2.mp4` |
| 9 Check vs refs | `python3 scripts/checker.py --v2 --video X.mp4 --ass .. --timeline .. --cues .. --scene S.json --out-dir checkpoints/check_v2 --label v2` |

- **Format:** 1080x1920, 30 fps, H.264/AAC, -14 to -16 LUFS. **Look:** AgX Punchy, exposure .25, Bloom .85/.85/.60 sat 1.45, hue-pure red emission at 3-9 (never 14+), navy or crimson painted sky, thin gold astrolabe rings.
- **Captions:** Archivo Black, white -> `#FFDC59`, black stroke, no box, 76% down, real word stamps. **Every VO line needs a real voice: no dummy timelines.**
- **Speed (Tesla T4 Colab, 2 cores, `checkpoints/hw_profile.json`):** at 1080p 16 spp the box is CPU-bound (GPU ~28%): 1/2/4 workers = 16.1/15.9/17.7 f/min. Extra workers do not help; `--scale 67` + 4 workers = 41.4 f/min (2.3x, 900 frames in 21.7 min), Lanczos-upscaled in `overlay_2d.py`; captions/title/roulette stay native 1080p. Above 2 cores, run at `--scale 100` and let the benchmark choose workers.
- Look at one frame per shot AS SOON AS its chunk lands (`overlay_2d.py --still t1,t2 --out x.jpg`), queue fixes while the rest renders, then do one `--frames a-b --force` pass.
- Never animate a world node (importance map rebuild, +2 s/frame): use `scene["sky_by_frame"]`. GPU compositor fails headless (EGL): keep it on CPU.
- To stop a render, kill the `render_fast.py` PID (it terminates its workers).

---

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
