STAGE 3. Slug: <SLUG> | No edits to GLBs, scene, faces, or audio. Shot starts: <SHOT_STARTS>

1. `node "$ENGINE/production/render-production.cjs" --quality master --prune-cache --audio "$PROD/audio/mix.wav" > /tmp/render_master.log 2>&1`. Keep caches in `/tmp` if configurable.
2. Captions + single AAC encode (no double captions; encode once from lossless 48 kHz `mix.wav`):
   - If unburned: burn continuous pure-white bold 1-2 word `libass` captions (crisp black outline, ~72% height) from `$PROD/audio/vo_words.json`:
     * `$PROD/final.mp4` (`1080x1920`, `30fps`, `libx264`, `crf 16`, `preset slow`, `-c:a aac -b:a 192k -ar 48000 -movflags +faststart -shortest`)
     * `$PROD/final_phone.mp4` (`720x1280`, `crf 27`, same audio flags, `+faststart`)
   - If already burned: skip `libass`, mux straight from lossless `mix.wav`.
3. Final QA (log `/tmp/qa_final.log`):
   - `measure.py "$PROD/final.mp4" --out /tmp/gauge_final --jobs 2 --shots <SHOT_STARTS>` (`--jobs 1` on OOM) + `vo_words_to_checker.py` + `compare.py`
   - `ffprobe`, `freezedetect=n=0.001:d=0.2`, `ebur128` (`~-15.0 LUFS`, TP `<=-1.0 dBTP`), and non-speech floor dBFS check on `final.mp4`.
4. Delete `$TMP`, `/tmp/gauge_out`, `/tmp/gauge_final` ONLY after `final.mp4` passes.

Reply ONLY: paths, render time, res/fps/dur, freeze count, caption check (single), LUFS/dBTP, non-speech floor dBFS, top `report.md` lines, file sizes.
