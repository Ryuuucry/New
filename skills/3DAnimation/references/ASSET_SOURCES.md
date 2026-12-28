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
