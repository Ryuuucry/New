# How to use the 3D animation skill

Makes a 30 s vertical video (1080x1920, 30 fps, MP4) with a locked 3D hero, voice-over, captions and sound. Needs a Colab **T4 GPU** runtime with Blender 5.2 and FFmpeg.
Skill folder: `$HOME/skills/3DAnimation` (Hugging Face: `skills/3DAnimation/`). Run every command from inside it.

## 1. Restore on a fresh Colab (one command)

Set two environment variables first. Never write them into a file.

| Variable | Used for |
|---|---|
| `HF_TOKEN` | backup and restore |
| `FISH_API_KEY` | new voice-over lines |

```bash
python3 -c "import os; from huggingface_hub import snapshot_download as d; d('Ryuuxxz/colab-mcp-storage', repo_type='dataset', token=os.environ['HF_TOKEN'], allow_patterns=['skills/3DAnimation/**'], local_dir=os.path.expanduser('~'))" && cd ~/skills/3DAnimation && python3 bootstrap.py --hf-repo ""
```
About 5 GB, 1-2 minutes. `--hf-repo ""` checks the machine without downloading everything twice.
To also unpack saved frames so a half-finished render continues: `python3 scripts/sync_hf.py --pull` (slower, downloads again).

## 2. Make the video, start to finish

`W` = the working folder of this video, `S` = the scene. Each step can be repeated safely.
To render the current video again without rebuilding, skip step 2 and use `S=checkpoints/scene_final`.

```bash
cd ~/skills/3DAnimation; W=checkpoints/audio_final; S=/root/fin/scene_final; mkdir -p /root/fin

# 1 voice + word timing (unchanged lines come from the cache and cost nothing)
python3 scripts/audio_engine.py vo --script $W/script.json --work $W
# 2 scene
blender -b --python scripts/build_preview_v3.py -- --timeline $W/timeline.json --out $S.blend
cp $S.json $W/scene_final.json; cp $S.blend checkpoints/scene_final.blend
# 3 captions + sound cues (repeat after EVERY scene build), then the mix
python3 scripts/timing_v3.py --work $W --scene $W/scene_final.json --ass $W/caps.ass
python3 scripts/audio_engine.py mix3 --work $W --out checkpoints/mix_30s_final.wav
# 4 opening card roulette
blender -b --python scripts/roulette_build.py -- --cards assets/decals/roulette_v4 --out assets/props/roulette.blend --render /root/fin/roul --frames 1-117
# 5 gate: must say 0 FAIL before you render
python3 scripts/checker.py --scene-check $S.blend --out-dir checkpoints/check_final
# 6 look before you render: open checkpoints/qa/contact_sheet.jpg, check every picture, then approve
python3 scripts/contact_sheet.py make --blend $S.blend --scene $W/scene_final.json --out checkpoints/qa
python3 scripts/contact_sheet.py approve --blend $S.blend --out checkpoints/qa --note "framing, hands, eyelines, captions checked"
# 7 render (skips finished frames, saves to Hugging Face every 60 frames)
python3 scripts/render_fast.py --blend $S.blend --frames-dir checkpoints/frames_final --frames 1-900 --workers 4 --scale 67 --sync-every 60
# 8 put it together
python3 scripts/overlay_2d.py --frames checkpoints/frames_final --scene $W/scene_final.json --ass $W/caps.ass --audio checkpoints/mix_30s_final.wav --hero-card /root/fin/roul --out renders/preview_30s_final.mp4
# 9 check the video
python3 scripts/checker.py --v2 --video renders/preview_30s_final.mp4 --ass $W/caps.ass --timeline $W/timeline.json --cues $W/sfx_markers.json --scene $W/scene_final.json --out-dir checkpoints/check_final --label final
# 10 back up
python3 scripts/sync_hf.py --push --message "what changed"
```
Use a **new frames folder for every new scene**. The renderer skips frames that already exist, so an old folder mixes two videos.
Fixing a few frames: add `--frames 333-393 --force` to step 7, then repeat steps 8-10.

## 3. Make a new video

Copy `checkpoints/audio_final` to a new folder and use that as `W`. Then change only what you need:

| Change | Where | Notes |
|---|---|---|
| Words | `script.json` -> `text` | Keep the line `id`s: shots, captions and sounds are tied to them. About 73 words fill 30 s. |
| Name said wrong | same line -> `say` | Write it as it sounds ("Dark side.") and raise `take` by 1. |
| Voice | `script.json` -> `voice` | Fish voice ID. Every line is generated again. |
| Speed, pauses | `speed`, `gap` | The end must stay under 30 s: check `END` in the output of step 1. |
| Title | step 8: `--title-top "..." --title-main "..."` | |
| Opening cards | `CARDS` list in `scripts/roulette_cards.py` | Pictures come from `scripts/roulette_thumbs.py`. |
| Hero | step 2: `--hero path/to/hero.blend` | See below. |
| Props, cameras, poses | `SHOT` table and `play()` in `scripts/build_preview_v3.py` | |

**The current shots tell the Darkseid story** (brother, Omega core, eye beams, Anti-Life Equation). New words alone work for a similar story. A different story also needs new entries in `SHOT` and `play()`, and new sounds in `timing_v3.py` if you change the line ids: copy those scripts under a new name first.

**A new hero** must be a `.blend` with a collection named `Hero_Darkseid`, a root named `Hero_Darkseid_Root`, and the same bone names. A plain `.glb` has no controls, so rig it first (`scripts/character_classic.py` is the example). Then look at him before rendering:
```bash
blender -b HERO.blend --python scripts/rig_and_anim.py -- verify            # must say RIG_VERIFY PASS
blender -b HERO.blend --python scripts/turnaround.py -- /tmp/turn            # all sides
blender -b HERO.blend --python scripts/rig_stress_test.py -- /tmp/poses      # six poses
```

**Leave these alone:** `assets/characters/hero_char.blend` (copy it, do not edit it), AgX + bloom, the loudness settings, `fonts/`.

**Background people:** `assets/npcs/npc_pack.blend` has a mom, a kid with a balloon, a grandpa and a woman with a scarf. How to load, recolour and animate them: `SKILL.md`, "background people come from the NPC pack".

## 4. When something goes wrong

| Problem | What to do |
|---|---|
| Colab disconnected mid-render | Restore (section 1), run `python3 scripts/sync_hf.py --pull`, run step 4 again if `/root/fin` is gone (use `S=checkpoints/scene_final`), then step 7. Finished frames are skipped. You lose about 60-90 frames at most. |
| `OOM -> workers 2` | Nothing: the renderer halves the workers and carries on. If it still fails, use `--workers 1`. |
| `No NVIDIA GPU visible` | Runtime > Change runtime type > T4 GPU. It refuses to render on CPU. |
| `QA GATE: no approved contact sheet` | Do step 6. Any change to the `.blend` needs a new sheet. |
| Stop a render | Stop the `render_fast.py` process itself. Killing only the wrapper leaves Blender running. |
| Captions or sounds are late | Repeat step 3: it was skipped after a scene build. |
| `Fish TTS failed` | Key missing or no credit. Cached lines still work. |
| Loudness fails | Target -15 LUFS, peak under -1 dBTP. Run `mix3` again, do not turn the volume up by hand. |
| Hiss (>2 kHz floor above -55 dBFS) | A noisy sound was added: keep new sounds tonal or below 2 kHz. |
| Bloom WARN | Glow is softer than the reference. Raise the `GLARE` strength in `build_preview_v3.py` about 10 % and render the bright shots again. |
| Eyes or beams look pink | Emission is too strong. Lower it, let the bloom do the glow. |

## 5. Posting
Titles, description, tags and pinned comment are in `renders/<video name>.post.md`, ready to copy. How to write them for a new video: `references/posting.md`.

## 6. Credit for the video description
`Darkseid model based on "Darksied" by JoshSTLsharer, thingiverse.com/thing:3438672, CC BY, modified`

Darkseid belongs to DC. The licence covers the 3D model only.
