# Shorts pipeline
Makes 9:16 YouTube Shorts on a Colab T4: Blender GLB assets, Styx stickman scenes, Fish Audio narration and a measured quality check.

## Setup (Colab)
Needs Blender 5.2 LTS, Node, ffmpeg, Playwright Chromium, and `pip install faster-whisper requests numpy scipy pandas pillow`.
Run from this repo's root:

```bash
mkdir -p ~/tools ~/.claude/skills ~/.agents/skills
git clone https://github.com/EL4CTEO/blender-skills ~/tools/blender-skills
git clone https://github.com/12valor/3d-stickman-animation-engine ~/tools/stickman-engine
git clone https://github.com/Beerwerd/ricks-clips-checker ~/tools/ricks-clips-checker
```

Symlinks, one line per repo:

```bash
for d in ~/.claude/skills ~/.agents/skills; do ln -sfn ~/tools/blender-skills/skills/* "$d"/; done
for d in ~/.claude/skills ~/.agents/skills; do ln -sfn ~/tools/stickman-engine/.claude/skills/claude-3d-animated-shorts "$d"/; done
for d in ~/.claude/skills ~/.agents/skills; do ln -sfn ~/tools/ricks-clips-checker "$d"/; done
```

Then install the engine and link this repo's helpers:

```bash
(cd ~/tools/stickman-engine/.claude/skills/claude-3d-animated-shorts/engine && npm install && npm run styx:setup)
ln -sf "$PWD"/tools/polyhaven_fetch.py "$PWD"/tools/vo_words_to_checker.py ~/tools/
bash tools/setup_gpu_chrome.sh && export CHROME=/tmp/gpu/chrome
```

Set `STICKMAN_PRODUCTIONS_DIR`, `FISH_API_KEY` and `FISH_VOICE_ID` in the environment (Colab Secrets). Never commit them.
`tools/gen_voice.py` also imports two text-alignment helpers from https://github.com/JosuaZxz/ricks-clip-skill, cloned to `~/tools/ricks-clip-skill`.

## Stages
| Stage | Prompt | Result |
|---|---|---|
| 0 | `prompts/stage0_hook.md` | `hook_lock.md` |
| 1 | `prompts/stage1_script_audio.md` | script, beat sheet, voice, mix |
| 2 | `prompts/stage2_scene_preview.md` | assets, scene, preview |
| 2B | `prompts/stage2b_checker.md` | one measured fix pass |
| 3 | `prompts/stage3_master.md` | `final.mp4`, `final_phone.mp4` |

## Tools
| File | Use |
|---|---|
| `polyhaven_fetch.py` | Search and download CC0 assets |
| `gen_voice.py` | Narration, anti-static chain, word timings |
| `music_bed.py` | Optional (`BG Music: on`): ducked music bed, final mix, copy-only remux |
| `loudnorm_two_pass.py` | Linear two-pass loudness |
| `gauge.sh`, `vo_words_to_checker.py` | Checker without transcription |
| `finalize.sh` | Saves the clean master, makes `final.mp4` and `final_phone.mp4` |
| `setup_gpu_chrome.sh` | WebGL on the T4 |

`productions/christmas/` is a worked example. Rules: `CLAUDE.md`, `ANTIGRAVITY.md`.
