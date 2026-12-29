# `3DAnimation` Evolution & Self-Improvement Log

Tracks every versioned build, root-cause failure lesson, QA score, visual critique, targeted fix pass, and promoted engineering rule so future Colab sessions never repeat solved mistakes.

---

## Baseline Targets (`REFERENCE_DNA.md` + `UPGRADE_PLAN.md`)
- **Pre-Render Gate:** `9/9 PASS` (Cycles GPU + OIDN, locked `hero_char_v2_locked` loaded with `>=50` bones, `>=2` 3D elements hold `>=1.0s`, `0` grounding drift `>6cm`, `0` distorted bevel scales, `0` missing textures, `0` flat plastic mats, `>=2` lights + Dual World + Bloom, `<=1.2M` polys)
- **Post-Render Gate:** `720×1280 @ 24fps`, `0` freezes, `min M >= 0.006`, `Luma 35–135`, `Contrast >= 90`, `Hi Clip <= 5%`, `Lo Clip <= 32%`, `Flicker <= 2`, verified SIL OFL captions (`0` orphans, safe `>=18%`), `-18..-13 LUFS`, `<= -1.0 dBTP`, `>2 kHz` floor `<= -50 dBFS`

---

## `v1.0` — Initial Skill Scaffold & Phase 1–2 Reverse-Engineering (2026-12-26)
- **Environment Verified:** Linux x86_64 · NVIDIA Tesla T4 (15,360 MiB VRAM) · Blender `5.2.6 LTS` · FFmpeg `6.1.1` (`libass`, `libx264`, `h264_nvenc`).
- **References Analyzed:** `Lucifer Morningstar` (`78.1s`, `29 shots`, `ASL 2.69s`) + `Pre-Retcon Beyonder` (`151.1s`, `46 shots`, `ASL 3.28s`).
- **Promoted Engineering Fixes:**
  1. **Blender 5.2 Compositor API:** Use `bpy.data.node_groups.new(..., "CompositorNodeTree")`, `scene.compositing_node_group`, `NodeGroupOutput`, `compositor_device='CPU'`, and socket-based `CompositorNodeGlare` (`Type='Bloom'`).
  2. **Blender 5.2 Slotted Actions:** Iterate `action.layers -> strips -> channelbags -> fcurves`.
  3. **Tesla T4 CUDA vs OptiX:** Prefer `CUDA` on Turing T4 (no RT cores) to bypass 150s+ OptiX PTX JIT stalls; frames render in `0.4–1.8s` immediately.
  4. **ambientCG Map Classification:** Exclude preview thumbnail PNGs so `Metal064_2K-JPG_Metalness.jpg` maps accurately.

---

## `v1.1` — Root-Cause Lessons: Colab Disconnects & Scratch Character Failure (2026-12-27)
- **Root Cause #1 (Colab 90-min Disconnect Loss):** Running a monolithic render without incremental persistence risked losing completed phases and frames on instance recycle.
  - **Fix Promoted:** Implemented atomic `STATE.json` + `scripts/sync_hf.py` (`--pull`, `--push`, `--push-frames` chunk tars every ~45–60 frames) backed by private HF dataset `Ryuuxxz/colab-mcp-storage/skills/3DAnimation/`.
- **Root Cause #2 (Scratch-Built v1 Darkseid Looked Like a Boxy Robot):** Earlier `darkseid_v1.blend` built anatomy from bare spheres/cubes/lofts (`OLD SCRATCH v1` on `character_ref_sheet.jpg`), resulting in uncanny boxy limbs, copper-pot helmet, and unposable hands.
  - **Fix Promoted:** Built `scripts/character_builder.py` on verified CC0 `quaternius_superhero_male.glb` (12.5k-poly stylized superhero anatomy + 65-bone full humanoid/finger rig), reshaped tyrant proportions, derived fitted armor shells directly from base topology (inheriting exact vertex weights!), added dedicated `FaceDecalUV` orthographic granite-crack decal + glowing Omega chest decal, and froze `assets/characters/hero_char.blend` (37MB packed) + `.glb` (30MB) as `LOCKED`.
- **Root Cause #3 (Bevel Modifier Spikes & GLB OOM on First v2 Pass):** Pass 1 of `character_builder.py` applied `Solidify(use_even_offset=True) + Bevel + Subsurf` to 6 duplicated open-boundary shells, creating acute miter spikes shooting out of the cowl/pauldrons/boots (`153k` polys) and triggering exit 137 OOM during GLB export.
  - **Fix Promoted:** Disabled `use_even_offset` and removed un-clamped `Bevel` + redundant `Subsurf` on duplicated open-boundary shells (base Quaternius mesh is already smooth), added `use_clamp_overlap=True` on custom hard-surface bevels, deepened cool slate granite (`tint_factor=0.84`) + midnight navy armor (`tint_factor=0.88`) + blazing crimson eyes, and exported JPEG-compressed GLB. Result: **0 spikes**, build time dropped **3m27s -> 12s**, polys **153,023 -> 34,369**, clean visual approval on `character_compare.jpg`.

---

## `v1.2` — Phase 5: 30s Preview Gate (`preview_30s.mp4`) — Complete + Targeted Fix Pass (2026-12-27)
- **HF Auto-Resume Verified:** Pulled 58 files & 240 cached frames (`chunk_0001_0060.tar`..`chunk_0181_0240.tar`) from `Ryuuxxz/colab-mcp-storage`, verified pixel-identical continuity at `frame_0240.png` (`MAE 0.03 / 255.0`), and resumed rendering from frame 241 without rebuilding `hero_char.blend` or re-running Phases 0–4.
- **Parallel GPU Render Speedup Promoted (`scripts/render_preview_30s.py --workers 4`):** Single-worker Cycles left Tesla T4 VRAM at `1.49 / 15.36 GiB` (`42W`, idle GPU bubbles during CPU compositor + PNG save). Adding `--workers 4` (`--threads 1` per Blender worker) saturated T4 to `100%` utilization (`71.4W`, `4.35 / 15.36 GiB` VRAM, `4.6 / 12 GiB` RAM) and cut effective frame time from **`2.69s/f` -> `2.13s/f`** (`~21%` faster).
- **Visual Critique of First Full Pass (`v1.2-before`) & Targeted Fix Pass (`v1.2-after`, re-rendered ONLY Shot S06 `frames 439–576` = 138/720 frames):**
  1. **NASA Bennu `.glb` Black-Silhouette Bug (`scripts/elements_3d.py`):** `1999_RQ36_asteroid.glb` (LightWave LWO conversion) imported with `uvs: []`, broken `custom_normal` split normals, and 500m unapplied scale (`sf=0.0024`), causing Tangent-space `ShaderNodeNormalMap` to collapse the asteroid to pitch black. **Fix:** Strip `custom_normal` attributes, bake normalized scale into vertices, verify outward radial normals, and generate spherical `UVMap` on asteroid + craggy faceted rock shards.
  2. **Shot S06 Framing & Crimson Beams (`scripts/build_preview_30s.py`, `scripts/elements_3d.py`):** Widened S06 framing so full Darkseid (left) + cratered NASA Bennu asteroid (right) remain inside safe bounds from START to END, started beam eruption at `f439`, calibrated `E5_ImpactFlash` (`2400W -> 420W`), and deepened crimson beam colors. Shot S06 contrast jumped **`157.8 -> 170.5`**.
  3. **2D Caption Scale & Scrim (`references/caption_dna.json`, `scripts/caption_engine.py`):** Raised body `56 -> 64px` and hook `72 -> 76px` to match reference visual cap-height under libass, brightened danger crimson `#FF5252 -> #FF6B6B`, and refined scrim blur (`4.0 -> 3.0`) with zero orphans and zero font fallback (`Montserrat-ExtraBold` / `Montserrat-Black` confirmed in `libass` logs).
  4. **Checker Comparison Sampling Bugs (`scripts/checker.py`):** Fixed `make_caption_compare` midpoint formula `(start + end) * 0.55` -> `start + (end - start) * 0.55` (eliminated black 4th tile at `31.6s`) and updated S05 `compare_vs_ref.jpg` sample to `86%` duration (`17.7s` ECU Glowing Eyes peak).
- **Before vs. After QA Metrics (`scripts/checker.py`):**
  - Pre-Render Scene Gate: `9 PASS | 0 WARN | 0 FAIL` (Before & After; `43,446` polys, `hero_char_v2_locked` 65 bones loaded, 5 3D elements)
  - Post-Render Video Gate: `9 PASS | 0 WARN | 0 FAIL` -> **`9 PASS | 0 WARN | 0 FAIL`** (`Luma 96.2 -> 95.7`, `Contrast 174.0 -> 176.5`, `S06 Contrast 157.8 -> 170.5`, `Hi Clip 0.18% -> 0.22%`, `Lo Clip 1.03% -> 1.04%`, `Flicker 0 -> 0`, `Audio -15.8 LUFS / -1.4 dBTP / -93.0 dBFS >2kHz`, `0` freezes, `0` caption orphans).
- **Status:** `preview_30s: "READY_FOR_REVIEW"` — HARD STOP reached; awaiting user review before any full-length production.

---

## `v2.0` - audit + 2-ref upgrade of the 30 s preview (2026-12-28)
Full audit: `references/AGY_AUDIT.md`. v1 is preserved in `archive_agy_v1/`.

**Scores (new checker):** v1 5 PASS / 2 WARN / 6 FAIL | v2 before fix pass 15 PASS / 0 WARN / 1 FAIL | v2 after 15 PASS / 1 WARN / 0 FAIL

| Check | Target | v1 | v2 pass 1 | v2 final |
|---|---|---|---|---|
| Format | 1080x1920 30fps h264 | 720x1280 24fps h264 (FAIL) | 1080x1920 30fps h264 (PASS) | 1080x1920 30fps h264 (PASS) |
| Duration | 30s +/-0.5 | 30.00s (PASS) | 30.00s (PASS) | 30.00s (PASS) |
| Luma mean / median | 35-75 / 18-62 | 96 / 81 (FAIL) | 36 / 24 (PASS) | 51 / 40 (PASS) |
| Luma span p5-p95 | p5<=22, p95>=112 | 25-204 (WARN) | 6-115 (PASS) | 11-142 (PASS) |
| Saturation | >=145 (refs 169-174) | 126 (WARN) | 205 (PASS) | 186 (PASS) |
| Clipped white / black | <=2.5% / <=20% | 0.27% / 1.2% (PASS) | 0.19% / 15.9% (PASS) | 0.18% / 6.0% (PASS) |
| Bloom halo (falloff, hue) | ratio>=1.35, sat>=90 | 1.19, 147 (FAIL) | 1.40, 190 (PASS) | 1.22, 166 (WARN) |
| Freeze | 0 holds >0.7s | 0 (PASS) | 0 (PASS) | 0 (PASS) |
| Pacing (ASL) | 1.8-3.2s | 7 shots, 4.29s (FAIL) | 14 shots, 2.14s (PASS) | 14 shots, 2.14s (PASS) |
| Narration (ASR of final mix) | >=85% of script heard | 0 words, no VO script (FAIL) | 74 words, match 97% (PASS) | 74 words, match 97% (PASS) |
| Loudness / peak | -15 +/-1 LUFS, <=-1.0 dBTP | -15.8 / -1.4 (PASS) | -14.9 / -4.8 (PASS) | -14.9 / -4.8 (PASS) |
| >2kHz pause floor | <=-55 dBFS | -93.0 (PASS) | -81.0 (PASS) | -81.0 (PASS) |
| SFX density | max gap <=3.0s | none (FAIL) | 49 cues, max gap 1.9s (PASS) | 49 cues, max gap 1.9s (PASS) |
| Word-sync drift | median<=90ms, p90<=220ms | - | 17 / 128 ms (PASS) | 17 / 128 ms (PASS) |
| Caption font (libass) | Archivo Black | - | ['ArchivoBlack-Regular'] (PASS) | ['ArchivoBlack-Regular'] (PASS) |
| Caption safe zone / overlap | <=980px, y<=82%, 0 overlap | - | 1005px, y 79%, 0 (FAIL) | 950px, y 79%, 0 (PASS) |

**One targeted fix pass (217 of 900 frames, picked by eye, not by the checker):**
1. Hook 1-90: hero's legs dangled under the roulette strip -> hero is off stage until the title.
2. Omega core 333-393: flat red disc -> molten crust shader (`omega_core_fx.py`).
3. Throne 614-679: hero stood inside the seat block, hidden from the waist down -> stands on the plinth in front of the throne.
4. Title line "LORD OF APOKOLIPS" ran to the frame edge -> 64 px; hook caption 1005 -> 950 px.
5. Grade (post only): v2 pass 1 passed the luma gate but averaged 36 vs refs 56-60 -> gamma .72, saturation -12%: luma, saturation now close to the refs. Cost: bloom falloff 1.40 -> 1.22 (WARN), because the background is brighter.

**Lessons promoted**
- A checker that only tests validity passes ugly video (v1 scored 9/9 on the old one). Gates must compare with the refs, and a person or model must still LOOK at one frame per shot.
- Search the web for how a character looks before modelling it (`char_refs.py`, rule in SKILL.md). v2's look was built first and checked against canon after; do it first next time.
- With 2 CPU cores extra Blender workers gain about 10%; pixels cost more than samples. Lower `--scale`, keep the 2D layer native.
- `stop_job` on the MCP kills only the wrapper: stop the `render_fast.py` PID.
- Do not run the overlay encoder while rendering on 2 cores (8 min; 3.4 min alone with the 2-process overlay).

**Open for the next version**
- Canon Darkseid has bare grey thighs between skirt and boots and a plain belt band; v2 has blue legs and a gold buckle.
- 3D is rendered at 723x1286 and upscaled. On a machine with more CPU cores render at `--scale 100`.
- Bloom WARN: raise Glare strength ~20% in the render instead of relying on the grade.
- Prince shot (137-197): flat ground slab and hard horizon.
- Performance is simple: no lip or face animation.

---

## `v3.0` - Rig refit, canon costume, three-layer worlds, layered SFX (2026-12-28)
Starting point: `preview_30s_v2.mp4` (archived in `archive_v2/`). Kept: v2 cameras, cuts, skies, AgX + bloom, captions, narration, `render_fast.py`, `sync_hf.py`.

### Why the arms and hands looked bent (measured, not guessed)
1. **The skeleton did not fit the mesh (main cause, present since v1).** `character_builder.py` lengthened the arm mesh about 15 % but left the bones. Weight cross-over vs bone head: shoulder 20 mm, elbow 43 mm, **wrist 96 mm, knuckles and finger joints 90-124 mm, thumb 97-104 mm** too far in. Hands hinged inside the forearm and fingers folded inside the palm.
2. **`aim()` pointed every bone separately** by shortest arc from the T-pose, so forearm roll ignored the upper arm and the elbow bent off its hinge axis.
3. **Twist was dumped on the wrist:** up to 180 deg on the hand and 50 % on the forearm, with no twist bones.
4. **No IK, poles or limits**, and only two linear keys per shot.

Bone rolls themselves were consistent and mirrored; weights were normalised but had about 900 stray influences, now removed.

**Fix:** `scripts/rig_and_anim.py`: joints refitted to the weights, 2-bone IK + pole targets on arms and legs, local `LIMIT_ROTATION` on clavicles, shoulders, elbows (1 axis), wrists, fingers, thumbs, spine, neck, head, knees; three driven forearm twist bones per arm; 16-pose arm library; bezier actions with anticipation, overshoot and settle.

### Dead ends (do not repeat)
- First rig pass verified numerically while the fingers still folded past the wrist: the audit measured bones, not mesh. The scene gate now measures wrist-bone-to-mesh distance (limit 25 mm).
- Smoothing the lips to remove a crease opened a hole in the mouth. Fixed with a stone strip behind the lips.
- `pkill -f render_fast` from a shell whose own command line contains that text kills the shell. Match on the exact PID.
- A second Blender next to four render workers stalls on 2 cores. Render extras before or after.

### Character
Bare grey thighs, over-the-knee boots, short ridged skirt, plain banded belt (leggings and gold buckle removed), wrist cuffs, smooth helmet and one-piece tunic. Heavier brow, cheekbones and jaw. Skin bump .60 -> .20 with sparse fissures.

### v3 final character: New 52, from the user's picture
| Problem | Cause | Fix |
|---|---|---|
| Wrong costume (classic Kirby) | Built from web refs; the user was never asked which version | Rebuilt in `character_new52.py`; SKILL.md now says: ask for a reference picture first |
| "Darksed" in the voice-over | Raw spelling sent to TTS; the ASR check was prompted with the script, so it "heard" the right name | `say: "Dark side."`, new take; unprompted ASR hears "Dark Side"; new checker row |
| Thumb floating 4 cm off the fist | Thumb angles were guessed; the earlier stress sheet was too small to show it | Angles solved against target points on the finger fronts |
| Smooth face, smirk | Bump-only stone; upturned mouth corners | Carved cracks, brow and mouth folds in the mesh; mouth corners pulled down |
| Earth hid his face | World held at chin height | 13 cm lower, 21 % smaller |
| Shards at the neck | Trap skin pushed through the armour | Hidden skin deleted, tunic tucked under the collar |

Known limits: crossed arms clip the chest (pose not used), LRA is 4.8 (target 9; a 30 s dense narration cannot reach it without quiet gaps).

### v3 likeness check (the user's side-by-side)
The first New 52 render was stopped at frame 359: costume right, head wrong. Rebuilt: skull, brow, eyes, nose, mouth, chin, helmet shell and light lines, collar, shoulder blades, orb, plus a firestorm behind him. Cause: only full-body frames were compared with the picture, never the same face crop. Prevention: `references/CHARACTER_ACCURACY.md` and a new rule in SKILL.md.

### v3 delivered
Checker 17 PASS / 1 WARN / 0 FAIL. Render 810 frames in 31.2 min on a T4 (4 workers, scale 67). One fix pass: the roulette card used a side-on frame and cut off half the face; use a centred front frame (~478) for the portrait card. Open warning: bloom halo falloff 1.27 (target 1.35).

### Asset-first pass + roulette fix
| Problem | Cause | Fix |
|---|---|---|
| Roulette stopped on the pebble and cut away | Mechanic guessed, not measured | Reference stepped frame by frame; real animated prop `assets/props/roulette.blend` with decoy, slip, pull-back and lock |
| Cards looked like flat clip art | Painted in 2D | Card art rendered from CC0 / public-domain 3D models |
| Hero missing during the hook | Hidden because his legs showed under the strip | He now stands behind the strip as a dark silhouette and lights up on the slip |
| Cone feet, skinny wrists, cup cuffs, quilted armour, no yoke, eyelash slash | Only the front was checked | Turnaround gate, one fix pass |

### Classic blue hero from the CC BY sculpt
| Problem | Cause | Fix |
|---|---|---|
| Ledge and stretching on the upper arm | Sculpt sliced flat where the arm met the torso | Slice replaced by a smooth bulge that grows from its rim |
| Fin at the back of the arm | Lower triceps weighted to the collarbone | Collarbone weight limited to the crown |
| Hole on top of a raised shoulder | Shoulder crown rotated out of the armhole | Half-way helper bone, crown anchored |
| Elbow IK had no fold direction | Dead straight rest arm | 8 degree pre-bend |
| Shoulder, biceps and elbow looked like separate round lumps | Deep notches in the sculpt between the muscle groups, jagged elbow | `blend_muscles()` in `character_classic_regions.py`: volume envelope fills notches (up to 28 mm) and trims knobs, stone detail put back. Volume +4 %. Previous hero: `archive_classic_v1/` |

Dead end: plain mesh smoothing (even strong) moved the notches only 8-13 mm; work on the arm as a volume instead.

## NPC pack (2026-12-28)
| Seen on the test sheet | Cause | Fix |
|---|---|---|
| Adults looked bigger than Darkseid | Toy bodies are as wide as they are tall | Heights cut to 1.38-1.48 m, adult heads x0.80 |
| Shirts showed belt and pouch dents | Fantasy gear is part of the base mesh | Vertices pulled to the shirt profile, remeshed, smoothed, straight-cut hem |
| Chipped eyes on two faces | Lash notch in the base eyes | One round eye shape for everybody |
| Jagged shoe line | Colour chosen per face | Clean cut at the shoe height before colouring |
| Animation keys 3-10 degrees past the joint limits | Overshoot was added after the limits | `pose()` clamps every key |
