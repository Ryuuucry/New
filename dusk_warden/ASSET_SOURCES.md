# Asset sources: Ovren Kael, the Dusk Warden (original character)

| Part | Source | Licence | Changes |
|---|---|---|---|
| Body, hands, 65-bone skeleton | Quaternius superhero male (`assets/models/quaternius_superhero_male.glb` in the 3DAnimation skill) | CC0 | Feet hidden by boots, face flattened behind the mask, IK controls added by `rig_and_anim.py` |
| Mask, hood, coat, cape, plates, sundial, lantern, belt, boots | Made for this project in `build_hero.py` | own work | - |
| Sheet lettering | Montserrat ExtraBold | SIL OFL | - |

Rebuild (Colab): `blender -b --python build_hero.py -- hero_ovren.blend sheet && python3 sheet.py sheet new_char_turnaround.jpg`
