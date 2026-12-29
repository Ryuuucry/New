# Full upgrade audit: Darkseid 30 s (2026-12-29)

Analysis only. No scene was edited and nothing was rendered.

- **Ours:** `renders/preview_30s_final.mp4`, 900 frames, 14 shots.
- **New reference:** "What If You Were Born as the Chaos King?", thestoriesofmany, 86 s, 37 shots, 24 fps (`youtube.com/shorts/A4r12C-5DXQ`). Look at it for craft, do not copy its character, layout or jokes.
- **Method:** every frame measured, 56 of our frames and 74 of theirs looked at. Scores are the auditor's judgement. The sound was measured, not listened to by a person.

## 1. The main finding

The hook is strong because something changes every few frames. After 4.5 s three things go wrong together:

1. **The voice says something happens and the picture does not show it.** The "murder" is a hand on a chest. "Turns your skin to stone" shows skin that is already stone. The moon that is hit keeps its shape.
2. **Shots run out of energy.** 12 of 14 shots have less motion at their end than at their start. Only `eyes` and `solve` build up.
3. **The picture gets soft and pale.** Fine detail falls from 36 in the hook to about 14 in the middle. The reference averages 35.

## 2. Measurements

| | Ours | New reference | Meaning |
|---|---|---|---|
| Fine detail (Laplacian, same size) | 21 (hook 36, middle 14) | 35 | smooth skin, blurred nebula, soft ground |
| Very dark pixels | 23 % | 58 % | they use black to make the hero pop |
| Mean brightness | 59 | 36 | same reason |
| Saturation | 164 | 110 | they save strong colour for rims and effects |
| Average shot | 2.14 s | 2.33 s | our cut rate is fine, the inside of the shots is not |
| Left/right sound similarity | 0.99 | 0.84 | ours is practically mono |

The reference went through YouTube compression and ours did not, so the real detail gap is not smaller than shown.

| Shot | Start s | Detail | Motion start > end | Loudness dB | Score |
|---|---|---|---|---|---|
| hook | 0.0 | 36 | 18 > 7 | -18 | 9.5 |
| title | 3.0 | 28 | 18 > 9 | -14 | 9.2 |
| prince | 4.6 | 17 | 6 > 2 | -21 | 6.3 |
| fire | 6.6 | 14 | 7 > 5 | -20 | 6.8 |
| brother | 8.8 | 16 | 8 > 3 | -16 | 5.0 |
| steal | 11.1 | 14 | 10 > 9 | -18 | 8.2 |
| stone | 13.1 | 15 | 9 > 4 | -21 | 6.8 |
| eyes | 15.3 | 14 | 8 > 16 | -18 | 8.8 |
| beams | 17.1 | 27 | 6 > 5 | -15 | 6.5 |
| hit | 19.1 | 14 | 95 > 7 | -13 | 5.0 |
| throne | 20.4 | 24 | 8 > 4 | -20 | 6.5 |
| anti | 22.6 | 28 | 16 > 7 | -17 | 6.5 |
| solve | 24.9 | 15 | 5 > 15 | -15 | 7.0 |
| cta | 27.3 | 28 | 14 > 8 | -21 | 5.0 |

The loudest moment is the moon hit at 19 s. The real climax, "free will dies" at 26.6 s, is quieter. The video peaks too early.

## 3. What the new reference does better

- **The face fills the frame** in roughly a third of its shots. We have two such shots (`stone`, `eyes`).
- **Dark skin with small relief and two rim colours** (violet and red). Ours is pale blue with even light, which reads as a plastic figure.
- **Air full of sharp pieces** (shards, cards, debris) at three depths. Ours has a few blurred rocks.
- **Black shots** as a pause before a big moment.
- **Things break in the picture:** the planet cracks open between the fingers, the stolen power bursts into shards.
- **One huge word or number** on key beats ("98.76%").

Where it is weak, and we can win: simple toy bodies, long quiet stretches (one shot of 6.6 s in the dark), an ending that is a plain follow card, no story objects of its own.

## 4. The seven upgrades with the most effect

| # | Upgrade | Shots | How |
|---|---|---|---|
| 1 | **Show every story beat** | brother, stone, hit, solve | See section 5. Rule: the picture changes on the frame of the key word. |
| 2 | **Get closer** | prince, beams, throne, anti, cta | Hero at least 60 % of frame height, or a face shot. Never two small full-body shots in a row. |
| 3 | **Darker, richer hero** | all | Suit about 40 % darker, dirt in the folds, small stone relief, wet edges on chrome. One warm and one cold rim, front light down by half. |
| 4 | **Second half of each shot gets a new event** | 12 shots | Camera punch-in, light change, debris or a reaction at 55-65 % of the shot. Fast start, no slow fade-out of motion. |
| 5 | **A real Apokolips** | prince, fire, brother | Flames that are visible (now "Only fire" has none), smoke layers, lit windows in the spires, sharp nebula, tiny marching figures for scale. NPCs only after the user approves them. |
| 6 | **Climax at the right place** | hit, solve | Make `solve` the biggest: silence, crack, explosion of the world, darkness. Keep `hit` one level smaller. |
| 7 | **An ending that loops** | cta | 2.7 s to about 1.8 s. He turns to the viewer, eyes flare, the card wheel spins up again and the last frame matches the first frame of the hook. |

**Our own signature** (not in the reference): right-angle Omega beams as the visual rule. Use them for transitions, for the cracks in the moon and the world, and to draw the card wheel at the end. Gold dial and cards stay.

## 5. Shot list for the next version

| Shot | Exact flaw | Fix |
|---|---|---|
| prince | small, seen from behind, stands still after one step, spires are flat red shapes | start on the boot landing, rise past his shoulder, fire pits flare on "Apokolips" |
| fire | no flame anywhere, only an orange cloud | flame wall erupts behind him on "fire", light flickers on armour |
| brother | touches a chest, then 1.3 s without change; both look alike | three cuts: grab at the throat, brother's face with eyes going out, body cracks and falls to ash. No blood needed |
| steal | good; the power comes from nowhere | pull the glowing core out of the brother's ash: links the two lines |
| stone | already stone before the line | begin with blue living skin, a crack line runs over the face on "stone", dust falls |
| eyes | strong; the white flash at 16.4 s washes the face out | shorter flash, keep black around the eyes |
| beams | hero is small, beams are flat pink tubes, arms do not move | cut 1: face, beams leave the eyes. Cut 2: camera flies along one corner. White core, red edge, light on the ground |
| hit | grey rock, few pieces, moon keeps its shape, beams end in front of it | crack along a right-angle Omega line, then real fracture into 60+ pieces, pressure wave, one piece flies at the camera |
| throne | says he does not want it, but he only points | he walks past it and backhands it, throne splits |
| anti | mirrored formulas are unreadable, "love + lies = 0" sits behind the caption | formulas always face the camera, none in the caption zone, letters stream into his eyes |
| solve | hands still for 1.5 s, world only changes colour | fingers press in, cracks grow with the voice, world bursts, lights and crowd sound go out |
| cta | smallest hero of the video, empty stage, quietest part | see upgrade 7 |

Captions: keep the style. On five key words (FIRE, BROTHER, STONE, NEVER MISS, DIES) go to about 160 % size for the length of the word.

Technical: frames were rendered at 723x1286 and enlarged. Render at 1080x1920, or at least test two close-ups that way before choosing. Depth of field: keep face, hands and the object sharp.

Bloom: the one failed check (1.11, target 1.35) belongs to upgrade 3, because a darker surrounding also makes the glow visible.

## 6. Sound: what is synthetic now

**All of it except the voice.** `scripts/audio_engine.py` has no recorded sound file. 104 layers in 61 events come from 19 small formulas (17 are used in this mix).

| Layer | Uses | How it is made | Why it sounds cheap |
|---|---|---|---|
| click | 16 | two sine tones | every wheel tick and beam corner is the same beep |
| cloth | 14 | filtered noise | hiss, no fabric |
| armor | 9 | four sine tones | small bell, not heavy metal |
| sub, boom | 11 | falling sine | phone speakers lose it, no body above 120 Hz |
| tick, mid | 17 | short noise | same shape on every hit |
| whoosh | 7 | one noise shape, 0.28 s | all shots change with the same "shh" |
| chime | 6 | sine tones | sounds like a menu |
| swellup, swell | 6 | sine tones plus noise | tension without instruments |
| gravel, rock, tail | 10 | noise grains | paper, not stone |
| creak | 4 | chopped sawtooth | buzzing |
| ignite, beam | 4 | sawtooth | old video game laser |
| music | whole video | sine drone and pulse | no melody, no instrument, no build to the climax |

Also: left and right are almost the same, there is no shared room, and the strongest sound comes 7 s before the climax.

## 7. Real sound sources, tested on 2026-12-29

| Source | Real? | Script may download? | Licence | Use |
|---|---|---|---|---|
| **FSD50K** (Freesound clips on Hugging Face, `Fhrozen/FSD50k`) | yes, uploaded by people, checked by hand labels | **yes**, 63 clips downloaded and measured | per clip; **19,873 clips are CC0**. Use only those | main source |
| **FreePD archive** (`archive.org/details/freepd`, 1,025 tracks) | music; may include software instruments | **yes**, downloads tested | FreePD called it public domain. The archive page has no licence field; FreePD.com itself has closed | music |
| **BigSoundBank** | yes, field recordings | **no**: the owner asks that scripts and AI do not fetch audio. The user can: favourites, then one zip, free account | CC0 (each page must say "Free and Royalty Free") | best stone, chain and whoosh recordings |
| **Freesound website** | yes | with a free API key; originals need a login (OAuth2) | per clip, filter CC0 | stereo originals of FSD50K clips |
| **Kenney** | partly recorded | GitHub copies of the interface packs: yes. Card and impact packs: by hand on kenney.nl | CC0 | card clicks |
| **OpenGameArt** | mixed | **no**: robots.txt bars AI agents. By hand is fine | per pack, many CC0 | optional |
| **Sonniss GDC bundles** | yes, professional | refused our script (403). By hand, many GB | royalty-free, not CC0; do not pass the raw files on | optional, best quality |
| Wyzowl SFX Kit | **no**: "every sound is synthesised by code" | yes | CC0 | not for this |
| SFXMint | **no**: AI-generated | yes | CC0 | not for this |
| Internet Archive "Lucasfilm", "Universal" sets | yes | yes | marked public domain by uploaders, not believable | **never use** |

Note on the test: some OpenGameArt pages and packs were fetched before its robots.txt was read. That was stopped, nothing from there is in this skill, and it must not be repeated.

FSD50K clips are mono, 44.1 kHz, 16 bit. That is fine for layers; width comes from placing two different takes left and right.

## 8. Sound palette for our beats

Numbers are Freesound / FSD50K ids, all CC0 by the data set's own list. Measured for length, range, noise and clipping. **Someone still has to listen before they are locked.**

| Beat | Real layers |
|---|---|
| wheel ticks | ratchet `386203`, cut into single clicks, different one each time; cards `412550` |
| pebble | rock drop `381156`, small stones `174788` |
| tension before hits | cymbal rise `153401`, timpani roll `428611` |
| title, big hits | timpani `373914`, gong `375530`, air explosion `401609`, thunder tail `424136` |
| steps | stone steps `422756`, `422762`, low thud `332668` |
| armour and cloth | chain `431156`, anvil `386117` (soft), jacket `381656`, clothing `396429` |
| fire | ignition `386380`, large fire `387924` |
| brother | thud `332668`, crack `395423`, falling stones `174798` |
| Omega core, eyes | electric sparks `396240`, ignition `386379`, choir chord `274121` (pitched down) |
| skin to stone | fine cracks `400653`, stones `174798`; scrape `390858` only after noise cleaning |
| beams | sparks `396240`, furnace `395883`; anvil `386117` on each corner |
| moon | explosion with rubble `132929`, debris `367622`, concrete and glass `321143` |
| throne | tuba `374259`, trombone `375081` |
| Anti-Life | choir `394226`, cello tremolo `372862` |
| free will dies | crowd `421168` that stops dead, then glass `389804`, concrete `321143`, then 0.4 s of silence |
| transitions | swooshes `402262`, `394099`, `394103`, `392404`: never the same one twice in a row |
| last shot | timpani roll `373939` into the wheel ratchet, so the loop has no seam |

Rejected: `388329` and `378174` (clipped), `433861` (almost only rumble), `427417` (dull).

**Music candidates** in the FreePD archive, all downloaded and measured (44.1 kHz stereo, 320 kbit/s):

- `epic/Evil Incoming`, Kevin MacLeod: **first choice**. The file itself says "dedicated to the Public Domain October 2015". Rises about 4 dB in the first 25 s, then stays full.
- `epic/Black Knight`, Rafael Krux: longest build, about 11 dB over 105 s, so cut the part that ends at the climax.
- `epic/Ancient Rite` (Kevin MacLeod), `epic/Kings Trailer`, `epic/Night Attack` (drops by 12 dB in the middle).

Pick by ear. Avoid titles that point to film music (`Cornfield Chase`, `Requiem: Titanic`). Upload the video as unlisted first to see whether YouTube reports a music claim.

**Wish list for BigSoundBank** (user, one zip): `s0580` tombstone opening, `s1022` fall of stone, `s1023` explosion far away, `s0359` heavy chain, `s0606` step on stone staircase, `s1795`, `s1796`, `s1797` whooshes.

## 9. How to wire it (no plugins)

1. `assets/sfx/manifest.json`: name, id, source link, uploader, licence, sha256, start, length, gain, role.
2. `scripts/sfx_fetcher.py`: `huggingface_hub` (already installed) for FSD50K, `requests` for the music. It refuses every clip whose licence is not CC0, checks the sha256, trims, removes rumble below 30 Hz, evens out the level and saves 48 kHz WAV into `assets/sfx/`.
3. `audio_engine.py`: each layer name looks up 3-5 recorded takes and never plays the same take twice in a row. The formulas stay only as a quiet sub layer. No silent fallback to synthetic sound: a missing file stops the mix.
4. Mix: two takes left and right, one shared room, a harmonic layer at 150-300 Hz on every sub hit for phones, music that dips under the voice and builds to 26.6 s.
5. New checks in `checker.py`: share of recorded layers (target 90 % or more), left/right similarity (0.85 or less), loudest second inside `solve`, no take repeated back to back.

## 10. Order of work

| Step | What | Render? | Done when |
|---|---|---|---|
| **1** | Real sound and music on the finished picture (sections 7-9) | none, only a new mix and a new export | user prefers the new mix in an A/B, sound checks pass |
| **2** | Hero look, closer cameras, and the real events in `brother`, `stone`, `beams`, `hit`, `solve` (upgrades 1, 2, 3, 6) | test stills only, two per shot | user approves the contact sheet; detail of 28 or more in the middle; hero big enough in every shot |
| **3** | World, mid-shot events, throne, formulas, looping end (upgrades 4, 5, 7), then **one** full render | 900 frames, about 48 min at the current size, longer at 1080x1920 | checker without FAIL, motion no longer falls in most shots, last frame meets first frame |

Step 1 is first because it improves all 30 seconds without a render. Steps 2 and 3 share one full render, since the new hero look changes every shot.
