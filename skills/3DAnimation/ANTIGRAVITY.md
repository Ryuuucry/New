# Using `3DAnimation` from Antigravity

**First message of every session:** "Read ANTIGRAVITY.md in the 3DAnimation skill, then resume."

1. Need: the Colab T4 connected (MCP or terminal), `HF_TOKEN` and `FISH_API_KEY` set in its environment. Never print or save them. Never render on the user's own computer.
2. Skill folder not on the machine? Download `skills/3DAnimation/` from the private HF dataset `Ryuuxxz/colab-mcp-storage`.
3. Run `python3 scripts/resume.py --status`. If a render is running, leave it alone. Never start a second one: both crash on GPU memory.
4. Not running and frames missing? Run `python3 scripts/resume.py`. It pulls from HF, unpacks saved frames and continues only the missing ones.
5. Read `STATE.json` -> `next_step`, then `SKILL.md` section 0 (v3 pipeline). Before any new or changed character: `references/CHARACTER_ACCURACY.md`, and ask the user for a reference picture and a face close-up.

## Lost connection
| What dropped | What survives | Do this |
|---|---|---|
| Antigravity chat or wifi, Colab still alive | Everything; a detached render keeps going | `resume.py --status` |
| Colab itself | Whatever was pushed to HF (frames every 60) | New Colab, then `resume.py` |

## Rules that make this work
- Start anything over a minute detached (`resume.py`, or `setsid nohup CMD > /tmp/x.log 2>&1 &`), never as a plain foreground command.
- After every finished step: update `next_step` in `STATE.json`, then `python3 scripts/sync_hf.py --skill-dir . --push`.
- The chat's memory is not a save. If it isn't in `STATE.json` or on HF, the next session won't know it.
