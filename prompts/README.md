# Stage prompts
Replace `<TOPIC>`, `<SLUG>` and `<SHOT_STARTS>`, then send one stage at a time. Wait for approval between stages.

Audio mix notes (`audio.py`):
- Use `--minimal-sfx`: its default `ambience` preset is continuous white noise, heard as static.
- Finish with `tools/loudnorm_two_pass.py`. Single-pass or `dynamic` loudnorm lifts the noise floor in pauses.
- If the peaks block linear mode, limit them first, then rerun. Flag a non-speech floor above -55 dBFS.
