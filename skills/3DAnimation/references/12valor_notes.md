# 12valor rule analysis (pure Blender only)

Source read: `12valor/3d-stickman-animation-engine` (MIT): `PRODUCTION_STANDARDS.md`, its `SKILL.md`, `production-workflow.md`, `production/SCHEMA.md`. Only workflow rules were taken. No code, no Three.js, no Chrome, no Styx cards.

| 12valor rule | Our Blender version | State |
|---|---|---|
| Narration is the timing master | `rig_and_anim.plan_from_audio(timeline, cuts, beats)`: a beat starts on the frame of its spoken word | function tested on the Darkseid timeline (14 shots, 14 beats) |
| `shots` and `beats` are ordered, contiguous and cover the film | `rig_and_anim.check_plan(plan)` returns a list of problems, must be `[]` | tested, also with errors made on purpose |
| Each beat names action and attention target | `action`, `look`, optional `react` per beat | checked by `check_plan` |
| Eyes lead, then head, then torso | `gaze_angles(arm, bone, target)`; `npc_factory.look()` splits it 70 % head, 30 % chest, plus eye shape keys | angle tested on an NPC. Eyes start slightly early only in `idle_look`; in the reactions eyes and head move together |
| Anticipation, action, contact, reaction, settle | NPC: `reaction(at, end)` = 5 frames back, 4 frames hit with overshoot, hold 14, settle to 72 %. Hero: `react(...)` + `act(...)` | NPC tested and seen on the proof. **Hero `react()` only compiled, never run** |
| Vary crowd timing | second person starts 3 frames later | rule in `SKILL.md`, done by hand in `npc_proof.py`, not automatic |
| Plant feet before a reach | `npc_factory.pose()` puts the lower foot on the floor on every key | tested, feet within 5 mm |
| Animatic and contact sheet before export | `scripts/contact_sheet.py` make / approve; `render_fast.py` refuses more than 60 frames without approval | refusal tested. **`make` and `approve` never run end to end** |
| Hold for the reaction, a beat needs room | `check_plan` wants 21 frames or more for a beat with `react` | in code |

Not taken: Styx characters, `styx/*.mjs`, HTML runner, `.shots.jpg` renderer, `assets-manifest.cjs` (we use `references/ASSET_SOURCES.md`).

## Still to wire
1. `build_preview_v3.py` does not use `plan_from_audio`, `check_plan` or `react` yet. Use them in the **next** video's builder; do not change the finished Darkseid scene.
2. Run `react()` once on the hero and look at it.
3. Run `contact_sheet.py make` once on a real scene (never while another `render_fast.py` runs: shared job folder).
4. Optional in `npc_factory.play()`: let the eyes start 2 frames before the head in the two reactions, and add a `delay` for crowds.
