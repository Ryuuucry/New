# AGY v1 audit (`archive_agy_v1/preview_30s.mp4`)

v1 self-scored 9/9 PASS yet rated 3-4/10 by the user: the checker measured technical validity, not resemblance.

## Worked - kept in v2
- Quaternius CC0 body, 65-bone rig, skin weights, FaceDecalUV + Omega crest art (same mesh edited, never rebuilt)
- Concept and beats: roulette fake-out, title slam, throne, palm artifact, ECU eyes, zigzag beams, halo ring, bookend
- Low-angle push-ins, ECU at 60-75 mm, continuous camera drift, Cycles CUDA on T4, HF chunk checkpoints

## Failed
| Sev | Area | Mistake | Root cause | v2 fix |
|---|---|---|---|---|
| High | Audio | No narration at all; sub-bass drone + ticks | Fish step skipped, "dummy word-beat timeline"; master low-passed at 1.75 kHz | `audio_engine.py`: Fish s2-pro, word-aligned, SFX, two-pass loudnorm |
| High | Colour | Whole frame peach/orange, stone skin reads as tan human skin | (1,.56,.30) key + orange fill + orange HDRI + 14-strength orange ring all on at once | neutral-warm key, saturated blue/crimson rims, navy + crimson skies |
| High | Emissives/bloom | Eyes, crest, ring, title, beams clip to pale pink with no coloured halo | orange emission colours at strength 14-34 through AgX MHC (hue-shifts to white); glare strength .26 at default saturation | hue-pure reds at 3-9, Bloom .85/.85/.60 sat 1.45, AgX Punchy |
| High | World | Boxy rock slabs, flat floor, fat neon ring in every shot | one set built for all shots | painted skies, thin gold astrolabe, one location per beat (14 shots) |
| High | Armour | Sawtooth rims on cowl, vambraces, chest, collar | shells cut from triangles by a centre-point test, never relaxed | boundary-loop relaxation on the same shells |
| High | Hook | Roulette cards washed out behind haze, no contrast | cards lit by scene lights + emission + AgX | display-referred 2D strip like both refs |
| Med | Captions | Montserrat, grey boxes, crimson third colour, synced to nothing | font guessed; checker only tested that the font existed | Archivo Black, white -> #FFDC59, no box, real word stamps |
| Med | Beams | Flat pink ribbons, tiny hero, empty frame (S06, 5.75 s) | r=.068 tube with no falloff, 22 mm wide lens | thin hot core + bloom, right-angle turns, impact shot |
| Med | Palm shot | Hand faces down, box floats by the shoulder | additive Euler guesses on wrong axes | direction-vector `aim()` posing, prop placed from evaluated bones |
| Med | Boots | Bare toes in metal | boot shell copied from a barefoot mesh | sealed sabaton from the foot hull |
| Med | Pacing | 7 shots, ASL 4.29 s | shots timed to a beat list | 14 shots cut on VO, ASL 2.1 s |
| Med | Render | 720p; every frame rebuilt world importance map | animated world node | world only touched on change (-2 s/frame) |
| Low | Title | Low-contrast gold over a busy torso | 3D metal text lit by the same orange | serif gradient title with shadow, rule, star |
| Low | Metal | Blotchy brown patina | 2K scratched-metal albedo over navy tint | clean navy PBR, roughness .20-.40, coat .5 |
