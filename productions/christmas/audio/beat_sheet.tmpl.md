# Beat Sheet: christmas (1080x1920, 30fps, 1506 frames, 50.200s)
CTA: none (loop ending). Shot cuts land about 0.12s after the sentence onset. Frames are half-open `[f0,f1)`.

**Shot starts:** `0,3.9333,7.9333,11.1667,14.1667,16.1,18.3,25.8,28.3667,33.4,40.3667,43.8667,45.9667`

## Cast (all `styx_builtin`, `bigArms: false`)
| ID | Role | Look | Seat / stance |
|---|---|---|---|
| PILOT | Hero, makes the radio call (Tom Stafford) | off-white pressure suit, headset, helmet off | right couch = screen LEFT from the front camera |
| CMDR | Commander, planned the prank (Wally Schirra) | off-white suit, blue neck ring, headset | left couch = screen RIGHT |
| CAPCOM | Houston voice (Elliot See) | white shirt, thin dark tie, headset | seated at console |
| FC1, FC2, FC3 | Flight controllers | white shirts, headsets | seated / standing behind |
| SANTA | Imagined pilot of the "UFO" | red suit, white trim | seated in sleigh, S09 only |

Names stay out of VO and signs. Faces are drawn Styx presets, no likeness attempt.

## Global rules
- `talk` is `false` for everyone except CAPCOM in S12 (narrator VO everywhere else). PILOT at the mic holds the grip with his mouth shut.
- Seated actors: `seatStyxActor`, hips flush on couch/chair, straps on. Free props (bells, checklist) drift on one slow linear path plus slow roll, never a `sin` bob.
- Key face beats keep yaw delta <60 deg to camera, lit with `setStyxFaceKey`. Faces and signs stay above the bottom 30%.
- Camera never locks off except the final settle. Red glow = light on faces only until S09.
- `hold` = same expr to end of shot.

## Shots
### S01 f0-118 (0.000-3.933) HOOK, `hook_lock.md` verbatim
- **VO:** "This astronaut just reported a UFO." / "But he's hiding something from Houston."
- **Set / light:** CAPSULE. Dim cabin, red glow through the window, warm face key. Target luma 85.
- **Camera:** 3/4 front on PILOT, headroom 15-20%, push-in moving on f0; from f63 slides round his shoulder to the hidden hand.
- **Blocking:** PILOT seated, already mid-point at window (`right: point`), `left: grip` on headset mic. f63-90 left hand drops from the mic to behind his back and closes (`fist`) over something strapped to the wall. Item not visible. CMDR seated, soft in background.
- **Yaw:** PILOT 35 deg -> 45 deg.
- **Faces:** PILOT f0 `surprised` (gaze window glow) -> f71 "hiding" `smirk` (gaze CMDR) -> hold. CMDR f0 `neutral` (gaze panel) -> f80 `smug` (gaze PILOT).
- **Layers:** FG hatch-frame edge / MG PILOT, window / BG switch panel, CMDR. **Sign:** `GEMINI 6`

### S02 f118-238 (3.933-7.933)
- **VO:** "It's flying low, he says, and it looks ready to drop straight into the atmosphere."
- **Set / light:** ORBIT exterior. Black sky, blue Earth limb, red point of light. Target luma 60.
- **Camera:** tracks alongside the capsule, then tilts down after the light.
- **Blocking:** capsule cruises left to right. Red light starts upper right, f182 "drop" sinks toward the limb, f209 flares on the edge. PILOT's face in the capsule window.
- **Yaw:** PILOT 30 deg.
- **Faces:** PILOT f118 `surprised` (gaze light) -> f182 `worried` (gaze follows it down) -> hold.
- **Layers:** FG capsule nose / MG red light / BG Earth limb, stars. **Sign:** `UNITED STATES` on hull

### S03 f238-335 (7.933-11.167)
- **VO:** "His own capsule is about to come home through that same sky."
- **Set / light:** CAPSULE two-shot, cool panel light with red rim. Target luma 90.
- **Camera:** slow push between the couches.
- **Blocking:** both seated. CMDR lifts a checklist into view (`left: grip`), f280 "home" taps it (`right: point`). PILOT looks from the card to the window at f308.
- **Yaw:** PILOT 30 deg, CMDR -30 deg.
- **Faces:** CMDR f238 `neutral` (gaze checklist) -> f280 `worried` (gaze PILOT) -> f315 `smirk` (gaze PILOT). PILOT f238 `worried` (gaze checklist) -> f308 `surprised` (gaze window) -> f325 `smirk` (gaze CMDR).
- **Layers:** FG checklist / MG both men / BG panel, windows. **Sign:** `REENTRY` on checklist

### S04 f335-425 (11.167-14.167) darkest shot
- **VO:** "Down in Mission Control, every voice on the line goes tense."
- **Set / light:** MISSION CONTROL wide. Lights low, screen glow only. Target luma 52 (P136 shot <70).
- **Camera:** lateral travel along the console row, easing in on CAPCOM.
- **Blocking:** FC1, FC2, CAPCOM seated; FC3 standing with a coffee mug (`right: grip`). f370 pens stop. f397 "tense" all heads turn to the main screen, FC3's mug stops halfway to his mouth.
- **Yaw:** CAPCOM 40 deg, FC1 25 deg, FC2 -35 deg, FC3 20 deg.
- **Faces:** CAPCOM f335 `neutral` (gaze console) -> f370 `worried` (gaze screen) -> f397 `surprised` -> f415 `worried`. FC1 f335 `tired` (gaze papers) -> f397 `surprised` (gaze screen). FC2 f335 `neutral` (gaze console) -> f385 `worried` (gaze CAPCOM). FC3 f335 `happy` (gaze mug) -> f397 `surprised` (gaze screen).
- **Layers:** FG desk lamp, clipboard / MG console row / BG world-map screen. **Signs:** `MISSION CONTROL`, `CAPCOM`

### S05 f425-483 (14.167-16.100)
- **VO:** "So what on Earth is up there?"
- **Set / light:** MISSION CONTROL close on CAPCOM, green screen glow and warm lamp key. Target luma 78.
- **Camera:** quick push-in to a head-and-shoulders close-up.
- **Blocking:** CAPCOM seated, leans in, `right: grip` presses headset to ear, `left: open` on desk. f460 looks up to the ceiling.
- **Yaw:** 20 deg.
- **Faces:** CAPCOM f425 `worried` (gaze screen) -> f440 `surprised` (gaze screen) -> f460 `worried` (gaze ceiling) -> hold.
- **Layers:** FG microphone / MG CAPCOM / BG FC2, map glow. **Sign:** `CAPCOM`

### S06 f483-549 (16.100-18.300) MID RE-HOOK, verbatim
- **VO:** "Then he reaches for what he smuggled aboard."
- **Set / light:** CAPSULE, tight on wall and hand. Dim, one warm practical. Target luma 72.
- **Camera:** pushes along PILOT's arm to the closed fist.
- **Blocking:** PILOT seated, leans back. f491 left arm reaches behind him to the wall, f513 fingers close (`left: fist`) and he tugs once. Hold on the fist from f525; item still unseen.
- **Yaw:** 40 deg.
- **Faces:** PILOT f483 `neutral` (gaze mic) -> f491 `smug` (gaze own hand) -> f525 `smirk` (gaze CMDR).
- **Layers:** FG couch edge / MG arm, fist / BG wall stowage, floss ends. **Sign:** `STOWAGE`

### S07 f549-774 (18.300-25.800) long travel
- **VO:** "It isn't a weapon: it's a handful of tiny bells, strapped to the wall with dental floss." / "His commander pulls out a harmonica no bigger than a thumb."
- **Set / light:** CAPSULE, warmer. Target luma 105.
- **Camera:** macro on the bells -> f640 pulls back to PILOT -> f685 travels across to CMDR -> f740 pushes to the harmonica.
- **Blocking:** f605 "bells" fist opens (`left: open`): five small brass bells. f623-657 floss snaps strand by strand, bells drift free; PILOT pinches the string (`left: grip`). f685 CMDR unzips a leg pocket, f712 lifts the harmonica (`right: grip`), f751 "thumb" holds it beside his raised thumb (`left: thumb`).
- **Yaw:** PILOT 35 deg, CMDR -30 deg.
- **Faces:** PILOT f549 `smug` (gaze fist) -> f605 `proud` (gaze bells) -> f657 `happy` (gaze bells) -> f700 `happy` (gaze CMDR). CMDR f549 `neutral` (gaze window) -> f685 `smirk` (gaze pocket) -> f712 `proud` (gaze harmonica) -> f751 `smug` (gaze PILOT).
- **Layers:** FG floss strands / MG hands, props / BG panel, window. **Sign:** `STOWAGE`

### S08 f774-851 (25.800-28.367)
- **VO:** "So back on the radio, the UFO gets stranger."
- **Set / light:** CAPSULE two-shot, red glow returns. Target luma 88.
- **Camera:** low 3/4, push toward the mic.
- **Blocking:** PILOT brings the mic to his mouth (`right: grip`), bells hidden low (`left: fist`). CMDR covers his own mouth to hold in a laugh.
- **Yaw:** PILOT 25 deg, CMDR -35 deg.
- **Faces:** PILOT f774 `smirk` (gaze CMDR) -> f788 `worried` (gaze window, play-acting) -> f822 `surprised` -> f843 `smirk` (gaze CMDR). CMDR f774 `smug` (gaze PILOT) -> f822 `happy` -> hold.
- **Layers:** FG mic / MG both men / BG window, red glow. **Sign:** `GEMINI 6`

### S09 f851-1002 (28.367-33.400) imagination
- **VO:** "The way the commander tells it, eight smaller ships fly in front, and the pilot wears a red suit."
- **Set / light:** ORBIT, storybook version. Moonlit cloud tops, warm sleigh lamps. Target luma 118.
- **Camera:** starts on CMDR's face in the window, whips out along the line of eight, lands on SANTA.
- **Blocking:** f893 "eight" capsule-shaped pods with antler antennas pass in pairs, evenly spaced, all facing travel direction. f931 sleigh enters behind. f970 "red" SANTA, seated, reins (`left: grip`), turns and gives a thumbs up (`right: thumb`).
- **Yaw:** CMDR 25 deg, SANTA 40 deg.
- **Faces:** CMDR f851 `smug` (gaze mic) -> f880 `proud` (gaze window). SANTA f931 `neutral` (gaze ahead) -> f970 `happy` (gaze camera) -> f990 `wink`.
- **Layers:** FG lead pod / MG pod pairs, sleigh / BG Earth limb, moon. **Sign:** `NORTH POLE` on sleigh

### S10 f1002-1211 (33.400-40.367) flashback, brightest shot
- **VO:** "You see, the commander planned the whole thing weeks before launch." / "They practiced it a few times, and they didn't tell a soul on the ground."
- **Set / light:** CREW QUARTERS on Earth. Daylight through blinds. Target luma 135.
- **Camera:** doorway peek -> f1064 arcs to the table -> f1142 pushes to the door.
- **Blocking:** CMDR standing at a table, f1022 slides a sketch of a sleigh to PILOT (seated). f1091 rehearsal: CMDR plays harmonica (`right: grip`), PILOT shakes bells (`left: grip`) on the beat. f1142 FC1 walks past the open door, feet matched to distance; both freeze and hide the props behind their backs. f1183 FC1 is gone, shoulders drop.
- **Yaw:** CMDR 30 deg, PILOT -25 deg, FC1 profile (no face beat).
- **Faces:** CMDR f1002 `smug` (gaze sketch) -> f1022 `proud` (gaze PILOT) -> f1091 `happy` (gaze bells) -> f1142 `surprised` (gaze door) -> f1183 `smirk` (gaze PILOT). PILOT f1002 `neutral` (gaze sketch) -> f1040 `happy` (gaze CMDR) -> f1142 `worried` (gaze door) -> f1183 `happy` (gaze CMDR). FC1 `neutral` (gaze ahead).
- **Layers:** FG door frame / MG table, both men / BG blinds, locker, suit rack. **Signs:** `CREW QUARTERS`, `DON'T TELL HOUSTON` on the sketch

### S11 f1211-1316 (40.367-43.867) PAYOFF
- **VO:** "Then Houston hears it: "Jingle Bells," live from orbit."
- **Set / light:** CAPSULE, warm and bright. Target luma 112.
- **Camera:** push-in, then small arc with the tune.
- **Blocking:** f1244 CMDR plays harmonica at the mic (`right: grip`), PILOT rings the bells (`left: grip`) on the audible beats, about every 0.29s from f1244. Checklist drifts past.
- **Yaw:** PILOT 25 deg, CMDR -25 deg.
- **Faces:** CMDR f1211 `smug` (gaze mic) -> f1244 `closed` (playing) -> f1300 `happy` (gaze PILOT). PILOT f1211 `smirk` (gaze CMDR) -> f1244 `happy` (gaze bells) -> f1290 `proud` (gaze window).
- **Layers:** FG mic, drifting checklist / MG duet / BG window with Earth. **Sign:** `GEMINI 6`

### S12 f1316-1379 (43.867-45.967)
- **VO:** "You're too much," says Mission Control. (VO starts f1312, 4 frames before the cut)
- **Set / light:** MISSION CONTROL, house lights up. Target luma 95.
- **Camera:** medium on CAPCOM, slight pull back to show the room relaxing.
- **Blocking:** CAPCOM seated, leans back, headset `right: grip`, `left: open`. FC3 finally drinks his coffee; FC1 and FC2 slump in relief.
- **Yaw:** CAPCOM 20 deg.
- **Faces:** CAPCOM f1316 `surprised` (gaze screen) -> f1322 `happy` (gaze mic), **`talk: true` f1316-1339 only** -> f1345 `smirk` (gaze FC1). FC1 f1316 `surprised` -> f1335 `happy` (gaze CAPCOM). FC2 f1316 `worried` -> f1340 `happy` (gaze screen). FC3 f1316 `tired` (gaze mug) -> f1350 `happy` (gaze CAPCOM).
- **Layers:** FG microphone, clipboard / MG CAPCOM / BG controllers, map. **Signs:** `CAPCOM`, `MISSION CONTROL`

### S13 f1379-1506 (45.967-50.200) LOOP
- **VO:** "And the first instruments ever played in space were smuggled up there for a fake UFO."
- **Set / light:** CAPSULE, same as S01; red glow back from f1470. Target luma 88.
- **Camera:** starts on the drifting harmonica and bells, travels to PILOT, settles at S01 framing, almost still for the last 15 frames (no fade).
- **Blocking:** bells and harmonica drift in linear paths. f1438 PILOT tucks the bells behind his back (`left: fist`). f1470 "fake" he raises the mic and points at the window again: exact S01 f0 pose by f1500.
- **Yaw:** PILOT 35 deg.
- **Faces:** PILOT f1379 `proud` (gaze bells) -> f1438 `smirk` (gaze CMDR) -> f1475 `surprised` (gaze window, matches S01 f0). CMDR f1379 `happy` (gaze harmonica) -> f1475 `smug` (gaze PILOT).
- **Layers:** FG drifting props / MG PILOT, window / BG panel, CMDR. **Sign:** `GEMINI 6`

## Style math
- 13 shots, 15.5/min. Shots >=5s: S07, S09, S10 = 39% of the runtime.
- Planned luma 52-135: span 83 (>=69), S02 and S04 below 70 (P136). To be measured on the render.

## Asset tags (IDs match `assets-manifest.json`)
| Set | blender_glb | polyhaven_cc0 | styx_builtin |
|---|---|---|---|
| CAPSULE | set-capsule, prop-bells, prop-harmonica, prop-floss, prop-mic, prop-checklist | tex-metal-panel, tex-suit-fabric, hdri-night | cast |
| ORBIT | set-orbit, prop-capsule-ext, prop-sleigh, prop-pods | hdri-night | cast, sky-dome |
| MISSION CONTROL | set-mission-control, prop-mug | tex-floor, mdl-desk, mdl-lamp, mdl-clipboard, hdri-room | cast |
| CREW QUARTERS | set-crew-quarters, prop-sketch | tex-floor, hdri-room | cast |

## Facts
- Radio call by the pilot (object, very low, may reenter soon), "You're too much" from the capsule communicator, instruments held with dental floss and Velcro: Smithsonian magazine, citing NASA audio.
- The commander's idea, practiced a few times, ground not told, voices getting tense: Stafford interview, Smithsonian magazine.
- "Eight smaller ships" and "red suit" come from Schirra's later memoir, NOT the NASA transcript excerpt, so the VO credits the commander's telling.
- First instruments played in space: museum curator and Guinness.
- "No bigger than a thumb" is descriptive; the source says tiny, four-hole Hohner "Little Lady".
- Sources: https://www.smithsonianmag.com/smithsonian-institution/sixty-years-ago-when-instruments-were-played-in-space-for-the-first-time-it-was-jingle-bells-all-the-way-180987851/ , https://www.smithsonianmag.com/history/christmas-cards-109444898/ , https://en.wikipedia.org/wiki/Gemini_6A
