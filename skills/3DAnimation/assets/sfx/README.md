# Real SFX library

47 recorded clips, 48 kHz mono WAV, from FSD50K (Freesound). `catalog.json` lists title, uploader, source link, licence, sha256 and hit times.
All are CC0 by the data set's own licence list; the Freesound pages were not re-checked one by one.

- Rebuild: `python3 scripts/sfx_library.py fetch` (no key). Add an id in `IDS` to extend it. Anything not CC0 is refused.
- Cue sheet: `scripts/sfx_cues_darkseid.py`.
- Mix: `python3 scripts/audio_engine.py mix3 --work checkpoints/audio_final --real checkpoints/audio_final/sfx_real.json --out checkpoints/mix_30s_sfx_v2.wav`
