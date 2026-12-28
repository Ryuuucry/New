# Agent Entry Pointer — `3DAnimation`

- **Skill Root:** `$HOME/skills/3DAnimation` (synced to `hf://datasets/Ryuuxxz/colab-mcp-storage/skills/3DAnimation/`)
- **Master Instructions:** Read `STATE.json` and `SKILL.md` before executing any step.
- **After any disconnect:** `python3 scripts/resume.py --status`, then `python3 scripts/resume.py`. Current pipeline: `SKILL.md` section 0; the list below is partly v1.
- **Core Scripts:**
  - `scripts/sync_hf.py` — HF private dataset auto-resume (`--pull`, `--push`, `--push-frames`, `--status`)
  - `scripts/analyze_ref.py` — reverse-engineer reference `.mp4` videos
  - `scripts/asset_fetcher.py` — parallel CC0/PD asset fetcher (`polyhaven`, `ambientcg`, `nasa3d`, `smithsonian`)
  - `scripts/character_builder.py` — reference-first hero builder & freezer (`assets/characters/hero_char.blend/.glb`)
  - `scripts/caption_engine.py` — 2D ASS generator (`Montserrat ExtraBold/Black`), verifier & FFmpeg `libass` burner
  - `scripts/elements_3d.py` — focal 3D elements (`E1` Roulette, `E2` Cinzel 3D Title, `E3` Mother Box, `E4` Omega Portal, `E5` Omega Beams)
  - `scripts/scene_helpers.py` — Blender 5.2+ Cycles GPU, AgX, Bloom, Dual World, PBR triplanar, locked character loader & poser
  - `scripts/checker.py` — pre-render Blender audit + post-render video/audio/caption/3D QA + comparison contact sheets
- **Hard Guardrails:** Never rebuild a LOCKED hero character; no voice cloning; no secrets committed; log every QA/fix cycle in `EVOLUTION.md`.
