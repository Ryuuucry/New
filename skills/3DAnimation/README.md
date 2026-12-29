# 3D animation skill

Makes 30 s vertical videos (1080x1920, 30 fps, H.264) in Blender 5.2 on a Colab T4: locked 3D hero, Fish Audio voice, word-timed captions, layered sound, automatic checks, and a render that survives Colab disconnects.

**Start with [HOW_TO_USE.md](HOW_TO_USE.md):** restore, make a video, change the script, voice or hero, fix problems.

| File | For |
|---|---|
| `HOW_TO_USE.md` | commands and troubleshooting |
| `STATE.json` | what is finished |
| `SKILL.md` | full rules for an AI agent |
| `EVOLUTION.md` | what went wrong before, and the fix |
| `renders/preview_30s_final.mp4` | the current result |

> **Security:** Zero API keys, tokens, `.env` files, or credentials are stored in this package. HF persistence reads `HF_TOKEN` at runtime only.

---

## Restore

Set `HF_TOKEN` and `FISH_API_KEY` in the environment, then run the one command in `HOW_TO_USE.md`, section 1.

---

## Package Layout

```text
$HOME/skills/3DAnimation/
├── SKILL.md                     # Master workflow, hybrid captions/3D rules, QA & self-improvement loop
├── STATE.json                   # Atomic resume state (phases, locked character, rendered frame range)
├── EVOLUTION.md                 # Versioned root-cause lessons, QA scores, fix passes & promotions
├── ANTIGRAVITY.md / AGENTS.md   # Lightweight agent auto-discovery pointers
├── bootstrap.py                 # 1-command env audit, dependency check & HF restore
├── README.md                    # Setup & portability guide (zero secrets)
├── assets/
│   ├── characters/              # LOCKED hero_char.blend (packed) + hero_char.glb
│   ├── decals/                  # Custom FaceDecalUV granite cracks, Omega crest, 7 roulette cards
│   └── models/                  # Verified CC0 humanoid base meshes (Quaternius, Ostef)
├── fonts/                       # Verified SIL OFL TTFs (Montserrat ExtraBold/Black, Cinzel Bold)
├── checkpoints/
│   ├── frames/                  # Resumable PNGs + chunk_XXXX_YYYY.tar synced to HF
│   └── sheets/                  # Visual QA contact sheets (character/caption/elements_3d/compare_vs_ref)
├── scripts/
│   ├── sync_hf.py               # HF pull/push/push-frames with atomic STATE.json & secret guard
│   ├── analyze_ref.py           # Adaptive shot detection, contact sheets, audio DNA, Whisper timing
│   ├── asset_fetcher.py         # Parallel 4-source CC0/PD fetcher (Poly Haven, ambientCG, NASA, Smithsonian)
│   ├── character_builder.py     # Reference-first Darkseid hero builder & turnaround comparison
│   ├── caption_engine.py        # 2D ASS generator, font verifier & libass burner
│   ├── elements_3d.py           # Focal 3D builders (E1 Roulette, E2 Cinzel Title, E3 Mother Box, E4 Portal, E5 Beams)
│   ├── scene_helpers.py         # Blender 5.2+ Cycles GPU, AgX, Bloom, Dual World, PBR, locked hero loader/poser
│   └── checker.py               # Pre-render Blender audit + post-render video/audio/caption/3D QA
└── references/
    ├── REFERENCE_DNA.md         # Quantified geometry, PBR, lighting, camera, motion & Blender stack DNA
    ├── UPGRADE_PLAN.md          # Honest critique + 14 measurable upgrades (Visual, Caption, 3D, Character)
    ├── character_dna.json       # Proportions, build strategy selection, materials, decals & rig spec
    ├── caption_dna.json         # Hybrid 2D/3D classification, fonts, hexes, safe zones & overshoot anim
    ├── elements_3d_dna.json     # 5 focal 3D elements ENTER/HOLD/EXIT craft specs
    ├── story_examples.md        # Original structural narrative templates (zero verbatim copy)
    ├── shot_map.json            # Reference shot boundaries, ASL, luma, contrast, cut density
    ├── audio_dna.json           # LUFS, LRA, dBTP, >2kHz floor, stereo width, transient density
    └── ASSET_SOURCES.md         # Verified multi-source CC0/PD registry
```
