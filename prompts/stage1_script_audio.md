STAGE 1 ONLY (9:16, 1080x1920, 30fps). Topic: <TOPIC> | Slug: <SLUG> | CTA: [none (default, loop ending) | 4-word question | pinned comment only]

1. Scaffold: `node "$ENGINE/production/new-episode.cjs" <SLUG>` -> `$PROD`. Read only `assets-manifest.json` schema + needed `production-workflow.md` sections.
2. Write `$PROD/script.txt`, `beat_sheet.md`, `assets-manifest.json`:
   - Follow `$PROD/hook_lock.md` verbatim (`0-3.5s` + `12-18s` re-hook); zero filler intro; end cleanly on punchline/loop.
   - Explicit shot starts (`S01..Snn`) for `measure.py --shots`. Per shot specify:
     * VO anchor, set, lighting (`luma span >=69`, `>=1 shot <70` for P136)
     * Exact blocking (`start->end`, facing yaw `<60°` for key face beats, seated/standing, held props, natural motion/interaction cues where relevant)
     * **Per-character Face Timeline:** exact valid Styx preset (`neutral|angry|surprised|worried|sad|happy|proud|smug|smirk|tired|closed|wink` — no unmapped words), phase switches (`anticipation -> peak -> reaction -> settle`), `talk` flag (`true` only on speaker), and `gaze` target
     * 3-layer dressing and exact readable sign text
   - Targets: `201-235 wpm` (`3.35-3.92 w/s`), `12.3-20.6` sent/min, median `9-18.5` words, `<=3` figures, 0 years (`P013`).
   - Name the one secondary/background prop that carries the hidden `Drayn` credit.
   - Tag every set/prop/HDRI as `blender_glb`, `polyhaven_cc0`, or `styx_builtin` (`bigArms: false`). Validate via `assets-manifest.cjs` -> `ASSET_SOURCES.md`.
3. Audio (`audio.py` has NO TTS): reuse matching `$PROD/audio/` or `/workspace/<SLUG>/audio/` if present; else run `tools/gen_voice.py`:
   - Fish Audio `POST https://api.fish.audio/v1/tts`, `Bearer $FISH_API_KEY`, header `model: s2-pro` (402 -> `s2.1-pro-free`, report), ref `$FISH_VOICE_ID`, `mp3`, `normalize:true`, `latency:"normal"`, `temperature:0.58`, `top_p:0.68`, `prosody:{"speed":1.16}`, timeout 45s, cache `public/audio/_lines_fish/`.
   - Per-line ffmpeg (anti-static): `silenceremove=-55dB` (0.03s/0.05s) -> `atempo [1.0,1.22]` -> `highpass=75` (60 non-EN) -> `afftdn=nr=8:nf=-45:tn=1,lowpass=f=15000` -> `acompressor=-17dB:2.4:4:55` -> `48k` -> `15ms` fades.
   - Align: `faster-whisper` (`small`, CPU `int8`, `word_timestamps=True`, `initial_prompt=text`, `en`), exact script spelling, monotonic `>=0.05s`. Lead-in `0.08s` (`<=0.10s`), tail `0.04-0.52s`, `20-35` pauses `>=0.15s/min`, 0 gaps `>=0.42s`.
   - Export identical timestamps: `public/audio/voice.wav` (48k/24-bit stereo), `public/audio/words.json` (`voice,model,durationSec,totalFrames,lines,words`), `audio/vo_words.json` (`[{"w","s","e"}]`), `audio/voice_preview.mp3`.
   - BG Music: [off (default) | on]. Only when on: write `audio/music.json` (one chord per bar, mood per beat sheet), then run `tools/music_bed.py "$PROD"` after the SFX plan (`audio/mix_plan.json`) exists; ducked `-5.5..-6 dB`, no `ambience`, no `brush()`.
   - Mix `audio/mix.wav` (48k/24-bit stereo, pan `±0.08..±0.18` for P128): `audio.py --no-music --minimal-sfx` (no continuous white-noise `ambience`) + **two-pass `linear=true` `loudnorm`** (`I=-15.0:TP=-1.2:LRA=9`, pass 1 JSON -> pass 2 measured). Fallback `make_audio.py`: cut `brush()` noise, `make_ir()` wet `0.06` (`lowpass<=4500Hz`), same two-pass `loudnorm`.
   - Report non-speech RMS floor dBFS of `voice.wav` & `mix.wav` (flag if > `-55 dBFS`).

STOP. Reply ONLY: `$PROD` paths, stats (dur, words, wpm/w/s, sent/min, nums, lead/tail/pauses/maxGap, model, LUFS/dBTP, non-speech floor dBFS), shot-starts CSV, and `script.txt`.
