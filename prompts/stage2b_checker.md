STAGE 2B. Run checker (no `--transcribe`, no Whisper) on Stage 2 preview MP4:
1. `python3 "$CHK/measure.py" <preview.mp4> --out /tmp/gauge_out --jobs 2 --shots <SHOT_STARTS>` (`--jobs 1` on OOM). Log `/tmp/measure.log`.
2. Bridge words: `tools/vo_words_to_checker.py "$PROD/audio/vo_words.json" /tmp/gauge_out/words.json` (inline Python fallback if missing: `{"model":"faster-whisper","text":...,"words":[{"w","s","e"}]}`).
3. `python3 "$CHK/compare.py" /tmp/gauge_out`.
4. Read ONLY `/tmp/gauge_out/report.md` and `to_judge.md`. Check P136, P128, pacing, headroom, bottom 30% UI area, occlusion, PBR reflections, silhouette/motion/grounding quality, Frame-0 hook, VO match, and **face accuracy** (no mismatched/deadpan faces, wrong `talk`, or missing gaze).
5. My notes: [none]. Fix all justified issues in ONE pass (re-export only changed GLBs via `RUN` + `qa_check.py`), re-run `--preview` + `measure/compare`.

STOP. Reply ONLY: table `Check/Shot | Before | Fix | After` + updated `.shots.jpg` & preview MP4 paths.
