# Handoff to agy (2026-12-28)

**FINISHED (2026-12-28 12:53 UTC): the Darkseid MP4 is assembled and checked: `renders/preview_30s_final.mp4`.** Do not assemble or render it again.

- Check: 17 PASS, 0 WARN, **1 FAIL: bloom halo 1.11, target 1.35** (glow softer than the reference). Report: `checkpoints/check_final/check_final.json`. 32 frames looked at: no other fault seen.
- The user saw the video, accepted it and is posting it: `status` is `PRODUCTION_READY`. Post text: `renders/preview_30s_final.post.md`.
- **Next version:** plan in `references/FULL_UPGRADE_AUDIT.md` (2026-12-29). Do not start before the user says yes.
- **Next step:** nothing left on this video. The NPC pack still waits for the user's approval.

## Darkseid 30 s
- Frames: **900 of 900, 0 missing**, all opened and checked (723x1286), in `checkpoints/frames_final/` (HF: `chunk_*.tar`, unpacked by `sync_hf.py --pull`).
- Scene: `checkpoints/scene_final.blend`, gate 11 PASS, 0 FAIL. Timing: `checkpoints/audio_final/scene_final.json` (use this one, it holds the caption timing).
- Audio: done, `checkpoints/mix_30s_final.wav`, Fish s2-pro, -14.78 LUFS, -1.44 dBTP, over 2 kHz floor -80.3 dBFS. Voice lines are the cached v3 takes, not newly generated.
- Captions: done, `checkpoints/audio_final/caps.ass`. Opening card roulette: done, 117 pictures in `checkpoints/roulette_final/`.
- MP4 and video check: done, see the top. Commands used:

```bash
cd ~/skills/3DAnimation            # fresh Colab: restore with HOW_TO_USE.md section 1, then python3 scripts/sync_hf.py --pull
W=checkpoints/audio_final
python3 scripts/overlay_2d.py --frames checkpoints/frames_final --scene $W/scene_final.json --ass $W/caps.ass --audio checkpoints/mix_30s_final.wav --hero-card checkpoints/roulette_final --out renders/preview_30s_final.mp4
python3 scripts/checker.py --v2 --video renders/preview_30s_final.mp4 --ass $W/caps.ass --timeline $W/timeline.json --cues $W/sfx_markers.json --scene $W/scene_final.json --out-dir checkpoints/check_final --label final
```
## 12valor rules
In `SKILL.md`, `rig_and_anim.py`, `contact_sheet.py` and `npc_factory.py`. What is tested and what is left: `references/12valor_notes.md`. Nothing is left for `SKILL.md` itself.

## Waiting for the user
- **NPC pack is not approved yet** (`npc_pack_proof.jpg`). Do not use it in a video before a yes. `walk_stroll` has not been seen in a picture; `point_up_awe` reads as a raised fist.

## Warnings
- Run the checker with `--v2`. Plain `--video` tests old 720p / 24 fps targets.
- `render_fast.py` now needs an approved contact sheet for more than 60 frames. To redo a few flagged frames use `--frames A-B --force` with 60 or fewer.
- Do not run `build_preview_v3.py` into `scene_final.blend`: a new scene no longer matches the finished frames.
- Skill folder is `3DAnimation` (no space), on disk and on Hugging Face.
- Video description needs: `Darkseid model based on "Darksied" by JoshSTLsharer, thingiverse.com/thing:3438672, CC BY, modified`.
- HF folders `checkpoints/arm_smooth/` and `checkpoints/npc_review/` hold only old review pictures and can go.
