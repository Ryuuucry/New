STAGE 2 ONLY. Slug: <SLUG> | Preview: full `--preview`
Read `$PROD/hook_lock.md`, `beat_sheet.md`, `assets-manifest.json`, `audio/vo_words.json` (do not alter audio/script).

0. Preflight: verify `$ENGINE/node_modules`, `$CHROME` (from `/tmp/ms-playwright`), `$BLENDER_EXE`, `$PH`. Check `kit.mjs` only for available face presets if needed. If `styx:setup` or `animated-shorts-kit.zip` missing, STOP & report exact missing file.
1. Poly Haven CC0 (`python3 "$PH"` -> `/tmp/polyhaven_cache`, copy only used files into `$PROD`):
   - Fetch at least 1 matching `1k` `.hdr` environment map + needed `1k` PBR texture sets / models (`2k` hero closeups only). Record CC0 provenance/URLs in `assets-manifest.json` -> `assets-manifest.cjs`.
2. Blender GLBs (via `python3 "$RUN"`, scratch in `$TMP`):
   - Build hard-surface sets/props with `apply_stack.py` (`--preset midpoly|render`, explicit `--width` on thin props, `--cutters`, `--apply`).
   - For any curved or organic subject in the scene, avoid crude boxy primitives — use a matching CC0 `.glb` (if available) or clean smooth geometry with well-placed pivots and readable silhouette.
   - Hidden credit: bake `Drayn` into one secondary/background prop texture (serial plate, stamp, decal), low-to-medium contrast; never a watermark, HUD or foreground sign.
   - PBR & bake: `build_pbr_material` (`sRGB` Base Color, `Non-Color` Roughness/Metallic/AO/Normal `+Y`) -> `bake_maps --maps basecolor normal ao roughness metallic --res 1024 --margin-px 8 --pack-orm` (`2048` hero closeup only; verify no blank maps; `glTF Material Output` ORM).
   - `qa_check.py --profile render` via `--require-pass` before exporting `.glb`s (origin at floor or grip, layer gap `>=0.05m`).
3. Styx Scene, Faces, Motion & Framing:
   - `loadStyxSet`/`loadStyxProp`, `applyHdriEnvironment`, `configureShadowLight(sun, { mapSize: 2048, extent: 12 })`, `makeEpisodePost(..., { litCharacters: true, vignette: false, bloom: 0.05 })`.
   - Cast: `bigArms: false`, `seatStyxActor`, `placeStyxRoot`, `actor.state.staging={floorY,radius,obstacles}` (`>=1.1m` actor gap, `>=0.75m` obstacle gap), `actor.state.hands`, `actor.attachProp(...)` + detach fn, `reactionBeats`/`samplePerformance`.
   - **Face Verification (no silent `'neutral'` fallback):** bind every actor's `expr` strictly via `styxExpression()` using the 12 valid moods matching `beat_sheet.md` action/reaction phases. Sync `talk: true` strictly to speaker word spans in `vo_words.json`; set active `gaze` targets; keep face-reaction shots `<60°` yaw delta so faces stay visible and lit.
   - **Natural Motion & Grounding:** tie walk/move cycles to actual distance traveled (no sliding or idle `sin` wobble), keep grounded feet/props flush at `floorY` with contact shadows, align facing yaw to travel direction, and use natural easing/weight/settling for any lifts, drops, or interactions (scrub any rigged GLB clips deterministically via `mixer.setTime(t)`).
   - Deterministic `window.DUR`, `window.ready`, `window.frame(t)` (no rAF/`Date.now`/`Math.random`).
   - Framing: `camera_frame.py --safe 0.05 0.30 0.95 0.95` + separate raycast camera->hero head/chest/feet (`0` occlusions). `15-20%` headroom, `45-60°` low side-profile for foot/hand closeups, luma span `>=69` (`>=1` shot `<70`).
4. Preview (log `/tmp/render_prev.log`):
   - `5s clip first`: trim `mix.wav` to `0-5s` in `$TMP` (or use frame flag from `--help`) for fast motion test + `.shots.jpg` + `.qa.json`.
   - `full --preview`: `node "$ENGINE/production/render-production.cjs" --preview --audio "$PROD/audio/mix.wav"`.
   - Inspect `.shots.jpg` + `.qa.json` (plus 1 hero material/silhouette crop & Frame `0`/`15` muted hook check). Audit every visible character's rendered face against `beat_sheet.md` and fix any deadpan, wrong, clipped, floating, or occluded shot once before re-previewing.

STOP (no `--quality master`). Reply ONLY:
- Asset table (`Asset | Source/PH ID | Maps Baked (BC/N/ORM) | QA`)
- Face table (`Shot | Char | Action | Expr | Talk | Gaze | FacingDeg | Visual Match PASS/FIX`)
- Raycast=0, Chrome GPU/CPU mode, Frame-0 hook check, paths (`.shots.jpg`, `.qa.json`, preview MP4).
