STAGE 3. Slug: <SLUG> | No edits to GLBs, scene, faces, or audio. Shot starts: <SHOT_STARTS>

1. `node "$ENGINE/production/render-production.cjs" --quality master --prune-cache --audio "$PROD/audio/mix.wav" > /tmp/render_master.log 2>&1`. Keep caches in `/tmp` if configurable.
2. No captions. `tools/finalize.sh <master.mp4> "$PROD"` (single AAC encode from lossless 48 kHz `mix.wav`):
   - Saves the clean master to `$PROD/renders/master_clean.mp4` first.
   - `$PROD/final.mp4` (`1080x1920`, `30fps`, `-c:v copy`) and `$PROD/final_phone.mp4` (`720x1280`, `crf 27`), both `aac 192k 48000 +faststart`.
3. Final QA (log `/tmp/qa_final.log`):
   - `measure.py "$PROD/final.mp4" --out /tmp/gauge_final --jobs 2 --shots <SHOT_STARTS>` (`--jobs 1` on OOM) + `vo_words_to_checker.py` + `compare.py`
   - `ffprobe`, `freezedetect=n=0.001:d=0.2`, `ebur128` (`~-15.0 LUFS`, TP `<=-1.0 dBTP`), and non-speech floor dBFS check on `final.mp4`.
4. Delete `$TMP`, `/tmp/gauge_out`, `/tmp/gauge_final` ONLY after `final.mp4` passes.

Reply ONLY: paths, render time, res/fps/dur, freeze count, caption check (none), LUFS/dBTP, non-speech floor dBFS, top `report.md` lines, file sizes.
