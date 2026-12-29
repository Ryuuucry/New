# Verified Multi-Source Asset Registry (`3DAnimation`)

_Last updated: 2026-12-27 11:46 UTC_

## Live Verified Free / CC0 APIs Wired in `scripts/asset_fetcher.py`

| Source | Asset Types | API / Download Method | License | Notes |
|---|---|---|---|---|
| **Poly Haven** | HDRIs (EXR/HDR), PBR Materials, 3D Models (glTF) | `https://api.polyhaven.com/files/{id}` (`User-Agent` header) | **CC0** | Fastest 1K/2K EXR HDRIs + architectural PBR maps; *Powered by Poly Haven* API credit |
| **ambientCG** | PBR Materials (JPG/PNG), Decals, HDRIs | `https://ambientcg.com/api/v2/full_json?id={id}&include=downloadData` | **CC0** | Massive 1K/2K photogrammetry stone/metal PBR packs + auto ORM packing |
| **NASA 3D Resources** | Celestial Bodies, Asteroids, Spacecraft (`.glb`) | Raw GitHub `nasa/NASA-3D-Resources` + GitHub API fallback | **Public Domain** | Real scientific asteroid/planet/spacecraft meshes (avoid official NASA insignia misuse) |
| **Smithsonian 3D Open Access** | Scanned Sculptures, Fossils, Historical Artifacts (`.glb`) | `https://3d-api.si.edu/api/v1.0/content/file/search` | **CC0** | Photogrammetry-scanned hero statues/relics in Low/Medium Web3D `.glb` |

## Cached & Verified Assets

| Source | Asset ID | Kind | Preset | License | URL | Local Cache Path |
|---|---|---|---|---|---|---|
| ambientcg | Fabric030 | material | fast | CC0 | [Fabric030](https://ambientcg.com/a/Fabric030) | `/content/agy_workspace/assets/3DAnimation_cache/ambientcg/material/Fabric030_1K` |
| ambientcg | Metal034 | material | fast | CC0 | [Metal034](https://ambientcg.com/a/Metal034) | `/tmp/wkflw_3DAnimation/asset_cache/ambientcg/material/Metal034_1K` |
| ambientcg | Metal064 | material | hero | CC0 | [Metal064](https://ambientcg.com/a/Metal064) | `/tmp/wkflw_3DAnimation/asset_cache/ambientcg/material/Metal064_2K` |
| ambientcg | Rock058 | material | hero | CC0 | [Rock058](https://ambientcg.com/a/Rock058) | `/tmp/wkflw_3DAnimation/asset_cache/ambientcg/material/Rock058_2K` |
| ambientcg | Rock064 | material | fast | CC0 | [Rock064](https://ambientcg.com/a/Rock064) | `/tmp/wkflw_3DAnimation/asset_cache/ambientcg/material/Rock064_1K` |
| nasa3d | 1999_RQ36_asteroid | model | fast | NASA Open / Public Domain | [1999_RQ36_asteroid](https://github.com/nasa/NASA-3D-Resources/blob/master/3D%20Models/1999%20RQ36%20asteroid/1999%20RQ36%20asteroid.glb) | `/tmp/asset_cache/nasa3d/model/1999_RQ36_asteroid/1999_RQ36_asteroid.glb` |
| nasa3d | 1999_RQ36_asteroid | model | hero | Public Domain (NASA 3D Resources) | [1999_RQ36_asteroid](https://github.com/nasa/NASA-3D-Resources/blob/master/3D%20Models/1999%20RQ36%20asteroid/1999%20RQ36%20asteroid.glb) | `/tmp/wkflw_3DAnimation/asset_cache/nasa3d/model/1999_RQ36_asteroid/1999_RQ36_asteroid.glb` |
| polyhaven | dark_rock | material | fast | CC0 | [dark_rock](https://polyhaven.com/a/dark_rock) | `/tmp/wkflw_3DAnimation/asset_cache/polyhaven/material/dark_rock_1k` |
| polyhaven | dikhololo_night | hdri | hero | CC0 | [dikhololo_night](https://polyhaven.com/a/dikhololo_night) | `/tmp/wkflw_3DAnimation/asset_cache/polyhaven/hdri/dikhololo_night_2k/dikhololo_night_2k.exr` |
| polyhaven | worn_corrugated_iron | material | fast | CC0 | [worn_corrugated_iron](https://polyhaven.com/a/worn_corrugated_iron) | `/tmp/wkflw_3DAnimation/asset_cache/polyhaven/material/worn_corrugated_iron_1k` |
| smithsonian | statue | model | fast | CC0 (Smithsonian Open Access) | [statue](https://3d-api.si.edu/content/document/3d_package:789cf90a-4387-4ac1-9e96-c7d6a7b9d26f/george-washington-greenough-statue-(1840)-150k-1024-low.glb) | `/content/agy_workspace/assets/3DAnimation_cache/smithsonian/model/statue/statue.glb` |


## Asset-first pass (2026-12-28)

| Source | Asset | License | Used for | File |
|---|---|---|---|---|
| Sketchfab (Smithsonian) | Ski boots worn by Seba Johnson, `40f4bc1670064912b0fe82a19d979613` | CC0 | Hero boots (cut, reshaped, repainted) | `assets/models/cc0/boot_smithsonian_ski.blend` |
| ambientCG | PaintedMetal004 | CC0 | Chipped paint on the armour plates | `assets/env/paintedmetal004_*.jpg` |
| NASA 3D | Saturn_1_120536 | Public domain | Card SATURN (tinted warmer) | `assets/models/cc0/nasa_saturn.glb` |
| NASA 3D | Earth_1_12756 | Public domain | Card EARTH | `assets/models/cc0/nasa_earth.glb` |
| NASA 3D | Moon_1_3474 | Public domain | Card THE MOON | `assets/models/cc0/nasa_moon.glb` |
| NASA 3D | Sun_1_1391000 | Public domain | Card THE SUN | `assets/models/cc0/nasa_sun.glb` |
| Poly Haven | moon_rock_03 | CC0 | Card A PEBBLE (decoy) | `assets/models/cc0/polyhaven_moon_rock_03/` |
| Sketchfab (WirtualneMuzeaMalopolski) | A royal crown, a prop, `fcd365eacab747d58b8a54ccd178bcb4` | CC0 | Card A KING | `assets/models/cc0/crown.glb` |
| Sketchfab (DigitalAtlasOfAncientLife) | T. rex skull, `cf48487de55d454b8adc92dce2840a0d` | CC0 | Card A DINOSAUR | `assets/models/cc0/trex_skull.glb` |

Sketchfab files were downloaded through the Objaverse mirror (`allenai/objaverse` on Hugging Face). The large GLBs are on Hugging Face only, not in git.

**Fetched, looked at, rejected:** Cleveland Museum armour for man and horse, Saturn prop/globe (WirtualneMuzea), Morasko meteorite, NASA Mars, Poly Haven namaqualand_boulder_05, ambientCG Metal061B, OpenGameArt lava golem / golem knight / ogre head / foot, Wiz boots, Blender Studio base meshes (hero body already rigged and closer).

**Built by hand because no close CC0 model exists:** roulette strip, rails, needle and card frames (`scripts/roulette_build.py`), cuffs, black yoke, Omega emblem.

## Character candidates: classic blue Darkseid (2026-12-28, user chose A)

| # | Source | License | State | File |
|---|---|---|---|---|
| A | [Thingiverse 3438672 "Darksied"](https://www.thingiverse.com/thing:3438672), JoshSTLsharer, fetched from the [archive.org copy](https://archive.org/details/thingiverse-3438672) | CC BY (credit needed) | STL, 3.15 M faces, no rig, no UV, no colour; also split into 9 body parts + base | `assets/characters/candidates/thingiverse_3438672/` |
| B | [Sketchfab 18d23b "Darkseid - Rigged (Ray Porter)"](https://sketchfab.com/3d-models/none-18d23b4e26d64c33826f3b277583799d), DavidA3D, fetched through the Objaverse mirror | CC BY-NC (no commercial use) | GLB, 3,958 faces, 102 bones, 1 action, UVs, no image textures | `assets/characters/candidates/sketchfab_18d23b_rigged.glb` |
| - | [Sketchfab 15fc56 "Darkseid(Textured)(Rigged)"](https://sketchfab.com/3d-models/none-15fc568b5d364e289e2770991691afe1), 3dworldz | CC BY claimed by the uploader | NOT downloaded, Sketchfab login needed | - |
| - | [Printables 1881793](https://www.printables.com/model/1881793-darkseid-the-lord-of-apokolips), Minus One | CC BY-NC | Fetched and viewed; dropped: fixed action pose on a rock base | - |

Darkseid belongs to DC. The licence covers the uploader's mesh only, not the character, and uploader authorship was not verified.

**In use:** candidate A is now `assets/characters/hero_char.blend` (built by `scripts/character_classic.py`). **Every video with him must credit in the description:** `Darkseid model based on "Darksied" by JoshSTLsharer, thingiverse.com/thing:3438672, CC BY, modified`. Hands come from the earlier hero (CC0 Quaternius base). Candidate B is not used.

## Background people (NPC pack, 2026-12-28)

| Source | Id | Licence | Used for | File |
|---|---|---|---|---|
| [KayKit Adventurers Character Pack 1.0](https://github.com/KayKit-Game-Assets/KayKit-Character-Pack-Adventures-1.0), Kay Lousberg (kaylousberg.com) | Rogue, Mage, Knight, Barbarian | CC0 1.0 (licence file kept beside the models; credit not required, welcome) | heads, bodies, arms, legs and skin weights of all four NPCs | `assets/npcs/base/*.glb` |

**Changed:** weapons, belts, pouches and capes removed; body remeshed into a soft shirt; legs lengthened; heads made smaller on adults; eyes unified; new satin materials; new light rig with limits.
**Added by hand (simple accessories, no close CC0 match searched for):** beanie, scarf, hair bun, balloon with string, thumbs, mouth shapes.

**Looked at, not used:** [kayquer/low-poly-characters-rigged-animated](https://github.com/kayquer/low-poly-characters-rigged-animated) (CC0; casual clothes but thin, realistic bodies), [Vuena/free-low-poly-characters-cc0](https://github.com/Vuena/free-low-poly-characters-cc0) (CC0; cube people). **Not reachable from Colab:** Quaternius Animated Men / Women (Google Drive folder download failed), Kenney (site answered 403).

**Workflow rules only, no code or assets:** [12valor/3d-stickman-animation-engine](https://github.com/12valor/3d-stickman-animation-engine) (MIT).
