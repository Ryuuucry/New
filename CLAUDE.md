# CLAUDE.md

## Runtime
- Target runtime: Google Colab Tesla T4 GPU (Linux, headless Blender 5.2.6 LTS, Python 3).
- Never try to run Blender or heavy renders inside the Claude cloud container; only syntax-check (`python3 -m py_compile`) and push to git.

## Output
- Format: 9:16 vertical YouTube Shorts (1080x1920, 30fps, H.264/AAC MP4) saved to `./renders/`.

## Rendering
- Use Cycles GPU (`CUDA` or `OPTIX`) with denoising enabled.
- Use relative paths only (no hardcoded `/content/drive` paths).

## Companion tools (on Colab, not in this repo)
- `~/tools/ricks-clip-skill`
- `~/tools/blender-skills`
- `~/tools/stickman-engine`
- `~/tools/ricks-clips-checker`
- `~/tools/vo_words_to_checker.py`

## Workflow
- For the 3D animation / Darkseid video, read `skills/3DAnimation/HANDOFF.md` first.
- Keep replies short and commit + push when done.
