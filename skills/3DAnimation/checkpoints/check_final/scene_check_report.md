# 3DAnimation Pre-Render Scene QA Report

**Overall Summary:** `11 PASS` | `0 WARN` | `0 FAIL`

| Check | Target | Measured | Status | Fix Advice |
|---|---|---|---|---|
| Render Engine / GPU | CYCLES + GPU + OIDN | CYCLES / GPU (OPENIMAGEDENOISE, 16 spp) | **PASS** | - |
| Locked Hero Asset Loaded | hero_char_v*_locked (>=50 bones) | heroes=['Brother_Root', 'Hero_Darkseid_Root'], bones=83 | **PASS** | - |
| 3D Elements ('The 3D Thing') | >=2 elements, hold >=1.0s | 8 elements: ['E7(2.0s)', 'E3(2.0s)', 'E4(30.0s)', 'E5(2.0s)', 'E5(2.0s)', 'E6(2.0s)', 'E8(2.0s)', 'E2(2.0s)'] | **PASS** | - |
| Hero Grounding / Contact | 0 float/clip (>6cm) | 0 issues | **PASS** | - |
| Beveled / Hero Scales | 0 distorted scales | 0 meshes | **PASS** | - |
| Texture & Decal Integrity | 0 missing/blank | 0 missing | **PASS** | - |
| PBR Material Detail | 0 flat plastic mats | 0 flat mats | **PASS** | - |
| Lighting, Dual World & Bloom | >=2 lights + World + Comp | 7 lights, world=True, comp=True | **PASS** | - |
| Rig: IK + Poles + LIMIT_ROTATION | all arms/legs/wrists, wrist fit <=25 mm | 2 rigs, fit [1, 1] mm, 0 issues | **PASS** | - |
| Surface: Skin Bump / Env PBR Maps | skin <=0.45, env = colour+normal+roughness | skin 0.35, env 47/47 textured | **PASS** | - |
| Scene Poly Budget | <=1.2M polys | 495,257 (max: Darkseid_Head=147,834) | **PASS** | - |
