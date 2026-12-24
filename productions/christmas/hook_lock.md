# HOOK LOCK: Christmas (0.0-3.5s)
Angle: E, High-Stakes Anomaly. Copy verbatim into script and scene.

## Line 1 (0.0-1.8s)
This astronaut just reported a UFO.

## Escalation Bridge (1.8-3.5s)
But he's hiding something from Houston.
- Do not name or show the hidden item.

## Frame-0 Visual (0.0-0.4s)
- Action: astronaut already mid-point at the capsule window, other hand gripping the headset mic; red glow outside the window lights the face.
- Hands: pointing hand `point`, mic hand `grip`.
- Face: `expr: 'surprised'` (set on `actor.state.expr`, NOT through `styxExpression()`); gaze to the glow.
- Framing: 3/4 view, yaw delta about 35 deg (<60), headroom 15-20%, face + hand + window all above the bottom 30% caption zone.
- Camera: push-in already moving on frame 1.
- Talk: `false` (narrator VO, not character dialogue).
- Muted check at frames 0 and 15: reads as "astronaut sees something outside".

## Bridge Visual (1.8-3.5s)
- Camera slides behind the astronaut to a closed fist behind the back (`fist`), item unseen.
- Face flips on "hiding": `surprised` -> `smirk`; gaze to the crewmate. Keep yaw delta <60 deg while the face is the subject.

## Audio Hit (0.0-0.4s)
- First consonant ("Th") lands <=0.10s; no lead-in silence.
- One clean 880 Hz sine radio ping at 0.00s, 0.18s decay, ducked under the voice.
- No static, hiss, whoosh or noise bed.

## Mid Re-hook (12-18s)
Then he reaches for what he smuggled aboard.
- Hold on the closed fist; reveal the instrument only on the next beat.

## Locks
- Figures used in hook + re-hook: 0 (script budget <=3). Years spoken: 0 (P013).
- "Prank", "Jingle Bells", "harmonica", "bells" and "Christmas" must not be spoken or shown before the re-hook.
- The red glow is what the astronaut claims to see, not a real object; pay it off as Santa.
- Facts and sources: see `beat_sheet.md`.
