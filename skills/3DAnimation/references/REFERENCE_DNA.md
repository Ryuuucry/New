# Reference DNA v2 (2026-12) - Ref 1 `pDLYkPK_T3A` + Ref 2 `6LRA2ibyIlM`

**Signature shared by both:** one glossy hero floating in a painted navy/violet starfield or crimson nebula, thin gold astrolabe ring behind, hard blue rim, coloured eye halo, fat white/yellow captions, card-roulette hook, serif title at ~4 s.

| Parameter | Ref 1 | Ref 2 | v2 target |
|---|---|---|---|
| Format | 1080x1920 24 fps, 112 s | 1080x1920 24 fps, 120 s | 1080x1920 30 fps (project rule), 30 s |
| Mean luma | 60 | 56 | 40-70 |
| p5 / p50 / p95 luma | 15/43/164 | 16/42/140 | p5<=20, p50 25-60, p95>=115 |
| Saturation (0-255) | 174 | 169 | >=150 |
| Clipped white / black % | 0.5/3.24 | 1.73/3.71 | <=2.5 / <=20 |
| Cuts | 40 shots, ASL 2.8 (med 2.38) | 16 hard cuts found, ASL 7.5; many flash/dissolve cuts are missed by the detector, so true ASL is lower | ASL 1.8-3.2 |
| Sky | #070F3C, #051C56, violet clouds | #6C0E29, #4C1018, #0A1850 | same |
| Speech | 175 wpm in speech, pauses between lines | 169 wpm | 150-175 |
| Loudness | -14.2 LUFS, -1.0 dBTP | -14.3 LUFS, -1.1 dBTP | -15 LUFS, <= -1.2 dBTP |
| Pause bed | -17 dBFS | -20 dBFS | present, but quieter |

## Why they look rich
- **Exposure:** median luma ~43 with highlights at 140-164. Dark frame, small bright areas. v1 was mid-grey orange everywhere (luma 96).
- **Bloom:** eyes are near-white in the core with a wide halo in the *emitter's own hue*; the frame around them stays dark. Threshold is high, spread is wide, saturation is kept.
- **Key:fill ~6:1**, neutral-warm key from upper left, near-black fill. **Blue rim** on one side of nearly every shot, even in red worlds.
- **Specular contrast:** glossy suit/metal (roughness .2-.4) against matte skin and hair.
- **Depth:** hero sharp, ring slightly soft, sky painted. No floor in most shots. Vignette, darker lower third under captions.
- **Transitions:** light flashes and white dissolves between acts.

## Stronger in each
- **Ref 1:** scale and variety (planets, hourglass, gauntlet), eye bloom, metal response, clearer cuts.
- **Ref 2:** crimson act colour, surface wear and face detail, silhouette-to-reveal hook, panel layouts.

---
<details><summary>v1 DNA (older references)</summary>

# Reference 3D Style DNA (`3DAnimation`)

Quantified reverse-engineering across BOTH Hugging Face reference videos (`75` total analyzed shots):
- **Ref A (`lucifer`):** *What If You Were Born as Lucifer Morningstar* — `720×1280` (9:16), `24.0 fps`, `78.07s`, `29 shots`
- **Ref B (`beyonder`):** *What If You Were Born as the Pre-Retcon Beyonder* — `720×1280` (9:16), `24.0 fps`, `151.07s`, `46 shots`

---

## 1. One-Line Style Spec
**Vertical 9:16 (24fps) stylized comic-mythic 3D storytelling: sculpted mid-poly heroic characters framed inside bold color-coded cosmic/architectural worlds, high-contrast warm-vs-cool rim lighting + strong emissive bloom, brisk 2.7–3.3s cut rhythm locked within ~75ms of punchy second-person narration.**

---

## 2. Geometry & Modeling Craft
- **Character Proportions & Sculpting:** Stylized mid-poly comic-heroic anatomy (Arcane-lite / Fortnite-adjacent): chiseled angular jawlines, recessed scowling brow planes, sculpted hair/wings/armor pauldrons, broad V-tapered shoulders, clean uncluttered silhouettes that read instantly on mobile screens.
- **Hard-Surface & Environment Scale:** Monumental symmetrical staging (colossal golden circular throne arches, towering gothic citadel spires, floating Saturn/Earth globes, shattered planetary debris, glowing cube/gateway props) with beveled hard edges so rim lights catch silhouettes clearly.
- **Secondary Cast & Props:** Simplified mid/low-poly silhouettes (e.g., ornate key, grand piano keys, glowing star-orb, press badge, toy-like background pedestrians) prioritizing fast visual legibility over clutter.

---

## 3. Materials & Shading
- **Base Look:** Clean semi-stylized PBR — matte-satin skin/cloth (`roughness 0.45–0.70`) sharply contrasted against **high-gloss/metallic accents** (`roughness 0.15–0.35`, chrome armor, tuxedo lapels, gold skyscraper, reflective ocean water) and **incandescent emissives** (glowing eyes, star-orbs, lightning, portals).
- **Texture Frequency:** Low-to-medium frequency surface detail on characters so facial planes read crisply at 720px width; higher frequency reserved for cosmic starfields, stone monoliths, and planetary surfaces.
- **Observed Reference Gaps (Fixed in `UPGRADE_PLAN.md`):** Some fabrics/suits look flat-plastic (missing micro-roughness/normal variation), and feathered wings/background architecture lack ambient occlusion crevice grounding.

---

## 4. Lighting, Exposure & Color Palette

| Metric | Ref A (`lucifer`) | Ref B (`beyonder`) | Combined Baseline |
|---|---|---|---|
| **Mean Luma (0–255)** | `65.2` (std `26.7`) | `109.4` (std `42.6`) | `87.3` (dark mythic target: `45–85`) |
| **Contrast Span (p5–p95)** | `142.8` | `162.4` | `152.6` (target `>= 100`) |
| **Mean Saturation (0–255)** | `151.9` | `116.2` | `134.1` |
| **Highlight Clipping (`>=250`)** | `0.04%` | `0.71%` (spikes in white voids) | `<= 3.0%` |
| **Shadow Clipping (`<=5`)** | `5.07%` | `0.10%` | `<= 25.0%` (dark themes) |

- **Color-Coded Act Worlds (Dominant Extracted Hexes):**
  - *Abyssal Cosmic / Space:* `#0A0B1C` (31.8% Lucifer) · `#1A1A38` (18.4% Beyonder) · `#30366A` (17.5%) · `#52578F` (13.2%)
  - *Infernal / Chaos Crimson:* `#4B1519` (16.4%) · `#89301E` (9.3%) · `#893D40` (12.3%)
  - *Divine Gold / Accent Highlights:* `#B88B61` (8.4%) · `#D9C39E` (5.3%) · `#D3AC72` (5.7%)
- **Lighting Signature:** Strong 3-point key + opposing colored rim light (e.g., fiery amber/crimson uplight vs. deep indigo/violet sky; warm key vs. cool cosmic edge rim), soft directional shadows, pronounced **Bloom/Glare** around emissive eyes, orbs, and portals.

---

## 5. Camera Grammar, Lens & Editing Rhythm

| Metric | Ref A (`lucifer`) | Ref B (`beyonder`) | Combined Baseline |
|---|---|---|---|
| **Shot Count** | `29` (`78.1s`) | `46` (`151.1s`) | `75` total |
| **Average Shot Length (ASL)** | `2.69s` (med `2.67s`) | `3.28s` (med `3.00s`) | `3.06s` (med `2.83s`) |
| **Min / Max Shot Length** | `0.83s` / `4.17s` | `0.67s` / `8.00s` | `0.67s` / `8.00s` |
| **Cuts per Minute** | `21.52` (`3–5` / 10s) | `17.87` (`2–4` / 10s) | `~19.7` / min |

- **Core Shot Archetypes (9:16 Vertical Framing):**
  1. **Low-Angle Monumental Push-In (`28–42mm`):** Hero centered against a giant circular halo/gateway/cosmic backdrop; eyes ignite mid-shot.
  2. **Center-Axis Reactive Portrait / ECU (`55–80mm`):** Tight chest-up or eyes/brow framing; slow push-in while head turns or expression hardens.
  3. **Macro Prop-in-Palm / Object Insert (`50–75mm`):** Floating glowing orb, ornate key, piano hands, badge, blooming rose — breaks talking-head fatigue.
  4. **Wide Architectural / Cosmic Scale Reveal (`24–35mm`):** Pull-back or high crane establishing giant towers, throne room, planetary construction, or galaxy.
  5. **Power / Action Demonstration (`35–40mm`):** Dynamic falling tumble, energy beams/lightning arcs between character and target.
  6. **Bookend Symmetry Finale (`28–38mm`):** Returns visually to opening icon motif for narrative closure.
- **Transitions:** Primarily crisp hard cuts locked to speech/SFX transients (`78.6–86.7%` within `200ms` of a word onset, median `72–80ms`); occasional white-flash/iris energy transitions on cosmic transformations.

---

## 6. Audio & Storytelling Telemetry (No Voice Cloning)

| Metric | Ref A (`lucifer`) | Ref B (`beyonder`) | Combined Target |
|---|---|---|---|
| **Integrated Loudness** | `-14.0 LUFS` | `-14.0 LUFS` | `-16.0 to -14.0 LUFS` |
| **Loudness Range (LRA)** | `2.9 LU` | `4.3 LU` | `3.0–7.0 LU` |
| **True Peak** | `-1.6 dBTP` | `-0.6 dBTP` (too hot!) | `<= -1.5 dBTP` |
| **Pause Floor (`>2 kHz`)** | `-51.6 dBFS` | `-54.9 dBFS` | `<= -48.0 dBFS` (zero hiss) |
| **Stereo Width (`S/M`)** | `0.306` | `0.143` | `0.18–0.35` |
| **Transient Density / 10s** | `8.58` | `10.46` | `6–10` motivated hits / 10s |
| **Narration WPM** | `149.1 WPM` | `137.4 WPM` | `135–155 WPM` |
| **Avg Sentence Length** | `7.19 words` (`48.1% <= 6w`) | `6.51 words` (`49.1% <= 6w`) | `6.0–7.5 words` (`~50% <= 6w`) |

- **Music & SFX Character:** Continuous dark cinematic synth/pad bed (`music_bed_detected: true`) layered with cut-locked whooshes, low impacts, energy hums, and risers. Spectral energy is heavily mid-bass (`100–1000Hz` = `78–83%`), with relatively light true sub-bass (`20–100Hz` = `1.5–4.7%`).

---

## 7. Verified Blender 5.2 LTS Stack Mapping (Tesla T4 16GB)
- **Render Engine:** **Cycles GPU (`OPTIX` primary on Turing Tesla T4, `CUDA` automatic fallback)** — real soft shadows, metallic reflections, cavity AO, and optical DOF bokeh in `~1.0–2.2s/frame` at `720×1280` (`20–28 samples`, adaptive `0.05`, `OpenImageDenoise` GPU with `RGB_ALBEDO_NORMAL`, `use_persistent_data=True`, max bounces `4`).
- **Color Management:** `AgX` (`AgX - Medium High Contrast`), `exposure` tuned per act (`+0.15` to `+0.30`) so emissives glow richly without clipping to flat white.
- **Compositor (Blender 5.2 Native):** `scene.compositing_node_group` (`CompositorNodeTree`, `compositor_device='CPU'` for headless safety) -> `CompositorNodeRLayers` -> `CompositorNodeGlare` (`Type='Bloom'`, `Threshold=1.1–1.25`, `Strength=0.25–0.35`, `Size=0.72`) -> `CompositorNodeBrightContrast` -> `NodeGroupOutput`.
- **World Shading:** **Light-Path Separated Dual World** (`Is Camera Ray` switches between real CC0 Poly Haven 2K EXR HDRI for metallic/diffuse lighting reflections and clean custom procedural storm-sky / cosmic starfield nebula for camera rays — zero accidental trees/buildings in space!).

</details>
