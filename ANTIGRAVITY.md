# 3-Tool Shorts Pipeline for Antigravity (`agy`, Colab T4)

Same rules as `CLAUDE.md`. If the two differ, `CLAUDE.md` wins; update both together.

## Using `agy` on Colab T4
- Run one stage per task, using `prompts/`. Stop at the end of each stage and wait for approval.
- Redirect verbose output: `<command> > /tmp/<name>.log 2>&1; echo "exit $?"`. Read `tail -n 25` only on failure.
- Run renders and bakes in the background and poll the log. At most 2 heavy jobs at once (2 CPU cores).
- Judge visuals from `<output>.shots.jpg`, never from raw frames.
- Use `--preview` until Stage 2 is approved. Run `--quality master` only after that approval.
- Keep frames, bakes, scratch `.blend` files, caches and logs in `/tmp/`. Copy only finished files to `$PROD`.
- Before a render, check that the capture log names the Tesla T4 (`Capture GPU:`), not SwiftShader or llvmpipe.
- Stop only processes you started, by PID. `pkill -f <pattern>` can match your own shell.
- Never print secret values; check them with `[ -n "$FISH_API_KEY" ] && echo set`.

## Runtime & Output
- Target: Google Colab Tesla T4 (Linux, headless Blender 5.2.6 LTS, Python 3).
- Never run Blender or heavy renders inside the Claude cloud container; only syntax-check there (`python3 -m py_compile`) and push to git.
- Output: 9:16 vertical YouTube Shorts (1080x1920, 30fps, H.264/AAC MP4), final MP4 in `./renders/`.
- No hardcoded `/content/drive` paths; use relative paths or the variables below.

## Paths
- `ENGINE=$HOME/tools/stickman-engine/.claude/skills/claude-3d-animated-shorts/engine`
- `RUN=$HOME/.agents/skills/blender-core/scripts/run_in_blender.py` (never Drive FUSE copy; if `readlink -f "$RUN"` is under `/content/drive`, copy the skill's `scripts/` to `/tmp` and run that)
- `PH=$HOME/tools/polyhaven_fetch.py` (cache: `/tmp/polyhaven_cache`)
- `CHK=$HOME/tools/ricks-clips-checker/scripts`
- Repo helpers: `tools/` (canonical `polyhaven_fetch.py`, `vo_words_to_checker.py`, voice, loudness, music, finalize, checker); stage prompts: `prompts/`
- `CHROME=/tmp/gpu/chrome` from `tools/setup_gpu_chrome.sh` (T4 WebGL; plain headless Chrome renders on CPU)
- `PROD=$STICKMAN_PRODUCTIONS_DIR/<slug>`
- `TMP=/tmp/stickman_frames/<slug>` (all temp frames, scratch `.blend`, bakes, logs in `/tmp`)

## Hard Rules
- Use ONLY: `EL4CTEO/blender-skills`, `12valor/3d-stickman-animation-engine`, `Beerwerd/ricks-clips-checker`, `polyhaven_fetch.py`, plus Fish Audio + `faster-whisper`.
- Never use `/roblox`, 2D `/stick-figure`, `ricks-clip-skill` `blender_render.py`, `openai-whisper`, PyTorch, or `--transcribe`.
- Never pass bare `--preset final` to `render_batch.py` on T4 (override `--samples`, `--device GPU`, EEVEE raytracing OFF).
- Never modify approved `audio/mix.wav`, `public/audio/voice.wav`, `audio/vo_words.json`, `public/audio/words.json`, or `script.txt`. Exception: the user asks for that change.
- **No captions (permanent):** never burn voice-to-text captions or `libass`/engine text overlays. Keep `vo_words.json` strictly for animation timing, `talk` sync, and `ricks-clips-checker`.

## Face, Expression, Gaze & Talk Accuracy
- ONLY 12 expression presets exist: `neutral`, `angry`, `surprised`, `worried`, `sad`, `happy`, `proud`, `smug`, `smirk`, `tired`, `closed`, `wink`. Set these directly on `actor.state.expr`.
- Aliases work ONLY through `styxExpression()` (legacy `face()`/`styxMood`), not `actor.state.expr`: `calm`, `mad`, `wide`/`shocked`/`shock`/`startled`, `scared`/`nervous`/`pale`/`stress`/`confusion`, `unhappy`, `smile`/`grin`, `asleep`.
- `styxExpression('surprised')` returns `neutral` (missing key): on the legacy path pass `shocked` instead.
- Unmapped words (e.g., `confused`, `fear`, `panic`, `excited`, `frustration`, `disbelief`, `realization`, `laugh`, `bored`) silently fall back to `neutral` in `styxExpression()`. Never pass raw `acting.mjs` preset names into `expr`; always map them to the 12 presets.
- Switch `expr` per shot phase (`anticipation -> peak -> reaction -> settle`) to match the actual action and emotion (no stuck `neutral` on reaction beats).
- `talk: true` ONLY on the active speaker inside `vo_words.json` word spans (`false` on listeners and pauses).
- Drive `gaze` toward the active speaker, subject, or prop. Keep face-reaction shots within `<60°` yaw delta (`>=60°` flips side, `>=120°` hides face) and keep faces lit with `setStyxFaceKey`.
- Use `bigArms: false` for new characters, `actor.state.hands` (`relaxed|grip|fist|open|point|thumb`), and `actor.attachProp('head'|'leftHand'|'rightHand'|'leftFoot'|'rightFoot', prop)`.

## Materials, Poly Haven & GLB Baking
- Fetch CC0 HDRIs/textures/models on demand (`2k` hero closeups only):
  - `python3 "$PH" search <query> --type hdris|textures|models`
  - `python3 "$PH" get <asset_id> --res 1k --out /tmp/polyhaven_cache` (always pass `--res`; the default is `2k`)
- Log license + source URL in `assets-manifest.json` -> `ASSET_SOURCES.md` via `assets-manifest.cjs`. Copy only used files into `$PROD`.
- Do not export raw procedural Blender node trees or flat solid colors to `.glb` (they flatten to plastic). Use CC0 PBR maps or `build_pbr_material` (`sRGB` Base Color/Emissive, `Non-Color` Roughness/Metallic/AO/Normal `+Y`), then bake procedural shaders via `bake_maps --maps basecolor normal ao roughness metallic --res 1024 --margin-px 8 --pack-orm` (`glTF Material Output` ORM: R=AO, G=Roughness, B=Metallic; verify no blank maps).
- Maintain physical roughness contrast (matte `0.70-0.92`, painted/plastic `0.35-0.55`, bare metal `0.15-0.38` metallic `1.0`) and layer separation `>=0.05m` (no Z-fighting).
- Styx lighting: pair GLBs with `applyHdriEnvironment(renderer, scene, hdrUrl)`, `configureShadowLight(sun, { mapSize: 2048, extent: 12 })`, and `makeEpisodePost(..., { litCharacters: true, vignette: false, bloom: 0.05 })`.
- **Hidden in-world credit:** embed `Drayn` subtly inside exactly **one** secondary/background Blender material or prop texture per Short (tiny manufacturer stamp, equipment serial plate, console decal, book spine, mug/crate label), low-to-medium contrast. Never an on-screen watermark, HUD overlay, or distracting foreground sign: it must blend into the 3D world as a hidden signature.

## Geometry, Grounding & Natural Motion
- Avoid crude boxy placeholders for curved or organic subjects; use clean smooth geometry (or matching CC0 `.glb` assets logged in `assets-manifest.json`, scrubbed deterministically via `mixer.setTime(t)` if rigged) with baked PBR maps and clean pivots.
- Keep movement grounded and natural: tie walk/move cycles to **actual distance traveled** (no sliding or idle `sin` wobble), keep grounded feet and resting props flush at `floorY` (no floating or clipping), align facing yaw with travel direction, and use natural anticipation, weight, and settle easing on actions, drops, or interactions.
- Use `seatStyxActor`, `placeStyxRoot`, `actor.state.staging = { floorY, radius, obstacles }`, and `reactionBeats`/`samplePerformance` (`acting.mjs`).

## Hook, Ending & Anti-Static Audio
- If `$PROD/hook_lock.md` exists, copy Line 1, Frame-0 visual, audio hit, and escalation bridge verbatim (`0-3.5s`). Include 1 mid-video re-hook (`~12-18s`). Verify Frame `0` & Frame `15` read muted as a thumbnail (above bottom 30% Shorts UI area, no captions).
- Default ending: **no spoken CTA/outro**; end cleanly on the punchline/loop (`0.04-0.52s` tail).
- **Anti-static audio & optional BG music:** default mix is **voice + clean tonal/FLAC SFX only** (`audio.py --no-music --minimal-sfx`; never the continuous white-noise `ambience` presets). BG music is **OFF by default**: add it only when `BG Music: on` is explicitly requested (clean tonal bed, `brush()` noise disabled, `make_ir()` wet `<=0.06` with `lowpass<=4500Hz`, ducked `-5.5` to `-6 dB` under speech). Light voice denoise before `acompressor`: `afftdn=nr=8:nf=-45:tn=1,lowpass=f=15000`. Use **two-pass `linear=true` `loudnorm`** (`-15.0 LUFS`, TP `<=-1.2 dBTP`), never single-pass dynamic.
- Tools: `tools/music_bed.py` (only with `BG Music: on`) builds the bed, ducking, mix and copy-only remux; `tools/finalize.sh` saves the clean master to `$PROD/renders/` first (`/tmp` is lost on a Colab reset), then makes both finals; `tools/loudnorm_two_pass.py` does loudness alone (exits if ffmpeg falls back to `dynamic`). Audio-only fixes never re-render video (`-c:v copy`). Encode AAC once from 48 kHz `mix.wav` (`-c:a aac -b:a 192k -ar 48000`).

## Token Rules
- Redirect verbose stdout (`npm`, `blender`, `ffmpeg`, `render-production.cjs`, `measure.py`) to `/tmp/*.log 2>&1`; print exit code + summary line (`tail -n 25` on failure).
- Never read `node_modules/`, full `report.json`, or whole repos; read target files only.
- Inspect `.shots.jpg` (1 contact sheet) instead of loading raw frames.
- Reply in compact bullets/tables only, no prose recaps.

## Scene Checks
- `qa_check.py` and the exporter default to the last selected object: pass explicit `--objects`.
- `camera_frame.py`: read the `pass` field (`ok` only means it ran).
- Render from a local productions dir, not Drive FUSE; sync results back to `$PROD`.
- Depth offsets and props must give the same frame in any render order.

## Workflow
- Commit + push when done.
- This repo is public: never commit API keys, tokens, `.env*`, voice IDs, or media (`*.mp4`, `*.wav`, `*.mp3`, `*.blend`). `FISH_API_KEY` and `FISH_VOICE_ID` come from the environment.
