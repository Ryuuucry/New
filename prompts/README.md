# Stage prompts
Replace `<TOPIC>`, `<SLUG>` and `<SHOT_STARTS>`, then send one stage at a time. Wait for approval between stages.

Audio mix notes (`audio.py` / `make_audio.py`):
- Default: voice + clean SFX only (`--no-music --minimal-sfx`). Use `tools/music_bed.py` only when the prompt says `BG Music: on`.
- With `make_audio.py`'s own groove: disable `brush()`, set `make_ir()` wet `<=0.06` and lowpass `<=4500Hz`.
- Use `--minimal-sfx`: its default `ambience` preset is continuous white noise, heard as static.
- Finish with `tools/loudnorm_two_pass.py`. Single-pass or `dynamic` loudnorm lifts the noise floor in pauses.
- If the peaks block linear mode, limit them first, then rerun. Flag a non-speech floor above -55 dBFS.
