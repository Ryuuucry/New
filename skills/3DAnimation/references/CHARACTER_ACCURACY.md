# Character accuracy: key notes (read before building or changing any character)

**Rule: the armour can be right and the character still wrong. The head decides.** v3 matched the costume, but the user put the two heads side by side and the likeness failed. The render was stopped at frame 359 and the head rebuilt.

## Order of work
1. Ask the user for a reference picture and the version (comic era, film, game). Then search the web for other angles.
2. Ask for, or crop, a **face close-up**. A full-body picture hides the head shape, helmet line and mouth.
3. Write the checklist below for this character, in words, before modelling.
4. Match in this order: head silhouette -> helmet/hair line -> brow, eyes, mouth, nose, chin -> neck and shoulders -> emblem -> materials -> world light.
5. Render **the same crop as the reference** (same angle, same framing) and put them side by side. A full-body test frame is not a face check.
6. Any row below at "off" means fix it. Do NOT start the full render, and show the user the side-by-side first.

## Face checklist
| Part | Question | v3 mistake -> fix |
|---|---|---|
| Skull | Height and width against the jaw? | Small, flat -> tall wide cracked dome (`headshape()`) |
| Helmet / hair | Where does its edge run? How thick? | Bulky "headphones" -> thin shell, rim on the skull's outline, angled cheek guards |
| Eyes | Size, colour, how deep? | Big pink lamps -> narrow dark-red slits under the brow |
| Brow | Shape and shadow? | Soft -> heavy V, lowest at the nose |
| Nose / mouth | Width? Mouth corners up or down? | Small, slight smile -> broad nose, wide frown, deep folds beside it |
| Chin / jaw | Longer or wider than normal? | Short -> longer, forward, square |
| Neck | Visible, or sunk in the shoulders? | Flat plate -> dark collar, sunk head |
| Light lines | Where do they START and STOP? Straight or curved? | Wavy all-round line -> angular, temple to jaw only |
| Emblem / gems | Size, height, colour in shadow? | Pale pink ball -> bigger dark-red glass |

## Technical notes
- **Saturated colours wash out to pink under AgX and bloom.** Keep red emission at 0.3-2 with a near-pure red; let bloom do the glow. Check in the graded render, never in a raw one.
- Shape first, then detail: change proportions with one smooth field over face, brows and eyes together, then carve cracks and folds into the mesh.
- Skin under a helmet or armour must shrink away from it, or it pokes through in close-ups.
- Lay glow shapes on the armour with raycasts and smooth their depth, or they sink in and break up.
- Match the reference's backlight too (Darkseid: firestorm behind the head).

## Darkseid, New 52 (user's pictures, 2026-12-28)
Build script: `scripts/character_new52.py`. Tall cracked dome, bare crown; thin dark helmet rim; orange-white lines from temple to jaw; small red eyes; huge frown; dark collar; bold angled shoulder blades; large Omega around a dark-red orb; Omega belt frame; charcoal segmented plates; bare rock arms, banded gauntlets and boots.

**Accepted differences:** the user's picture is inked comic art, this is a 3D render; forehead cracks are longer and finer than the drawn plates; no rain or lightning on the body; feet are plain because the picture hides them.

## 360 turnaround lessons (asset-first pass, `scripts/character_asset_pass.py`)
- Check the BACK and SIDE too: cone feet, open boot tops and a floating collar were invisible from the front.
- A stray part? Render an object-ID pass to find its owner before deleting anything. The "floating collar" was the tunic's own neck rim; the dark slash over the eyes was leftover eyelash strips from the base model.
- Fists, wrists and cuffs are one proportion: enlarge the hand and its finger bones together, then fit a straight cuff over it.
- Shape edits use REST coordinates (world height / 1.155), or they silently miss.
- Still different from the picture: his arms are bare stone where the comic draws them almost black; mouth is closed where the comic shows a wider open snarl; boots are a guess (the picture hides them) and still show ski-boot buckles.

## Classic blue Darkseid from a sculpt (`scripts/character_classic.py`)
- A sculpt cut into print parts has flat slices and peg holes where parts touched. They show as ledges and fins as soon as a limb moves: close them (`close_arm`, `soften_slices` in `character_classic_regions.py`) before rigging.
- Check raised, crossed and standing arms from the SIDE and BACK. The front view hid every arm fault.
- A fin at the back of a turned arm means a wrong bone holds it: print the weights of the farthest vertices instead of guessing.
- Shoulders need two helpers that follow the arm's direction without its twist (full and half way); the crown of the shoulder stays with the collarbone.
- Bake a small elbow bend into the rest pose, or IK does not know which way to fold.
- **Accepted differences:** sculpt had short boots, so the tall part is painted and raised on its legs; right arm, gauntlet and left boot are mirrored; hands are our own because the sculpted fists cannot open; small skin crease on the shoulder at full raise.
