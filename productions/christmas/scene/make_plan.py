"""Write plan.json from vo_words.json and the locked shot starts. make_plan.py <PROD> [short_seconds]"""
import json, sys
from pathlib import Path
prod = Path(sys.argv[1]); short = float(sys.argv[2]) if len(sys.argv) > 2 else None
FPS, TOTAL = 30, 1506
starts = [round(float(x) * FPS) for x in (prod / "shots.txt").read_text().replace(",", " ").split()]
assert starts == [0, 118, 238, 335, 425, 483, 549, 774, 851, 1001, 1210, 1316, 1379], starts
words = json.loads((prod / "audio/vo_words.json").read_text())
rows, prev = [], 0
for w in words:
    a = max(prev, round(w["s"] * FPS)); b = max(a + 1, round(w["e"] * FPS)); prev = b
    r = {"text": w["w"], "start": a, "end": b}
    if 43.7 <= w["s"] < 44.6:           # quoted line "You're too much"
        r["speaker"] = "capcom"
    rows.append(r)
assert [r["text"] for r in rows if r.get("speaker")] == ["\"You're", "too", "much,\""], [r for r in rows if r.get("speaker")]
E = lambda i, h: {"id": i, "path": f"assets/set-{i}.glb", "hdri": f"assets/polyhaven/{h}"}
night, room = "qwantani_night_puresky_1k.hdr", "small_empty_room_3_1k.hdr"
ph = lambda i, a: {"id": i, "path": f"assets/polyhaven/{a}/{a}_1k.gltf"}
props = [{"id": f"prop-{p}", "path": f"assets/prop-{p}.glb"} for p in ("mic", "bells", "harmonica", "floss", "checklist", "mug", "sketch", "capsule-ext",
         "sleigh", "pods", "headset", "neckring", "neckring-blue", "santahat", "beard")]
props += [ph("mdl-desk", "metal_office_desk"), ph("mdl-lamp", "desk_lamp_arm_01"), ph("mdl-clipboard", "clipboard"), ph("mdl-monitor", "television_02"),
          ph("mdl-chair", "SchoolChair_01"), ph("mdl-table", "WoodenTable_01"), ph("mdl-toolbox", "metal_toolbox"),
          {"id": "tex-moon", "path": "assets/polyhaven/moon_01/moon_01_Diffuse_1k.jpg"}]
P = "prop-"
INFO = [  # env, cast, props, framing, movement, [(beat start, purpose)]
 ("capsule", ["pilot", "cmdr"], ["mic"], "medium-close-up", "dolly-push", [(0, "Pilot points at a red glow"), (71, "He is hiding something")]),
 ("orbit", ["pilot"], ["capsule-ext"], "wide", "tracking", [(118, "Red light paces the capsule"), (182, "It drops toward the atmosphere")]),
 ("capsule", ["pilot", "cmdr"], ["checklist"], "medium", "dolly-push", [(238, "Reentry checklist"), (308, "Pilot checks the window")]),
 ("mission-control", ["capcom", "fc1", "fc2", "fc3"], ["mug"], "wide", "tracking", [(335, "Quiet control room"), (397, "Every head turns")]),
 ("mission-control", ["capcom", "fc2", "fc3"], ["mug"], "close-up", "dolly-push", [(425, "What is up there"), (460, "He looks up")]),
 ("capsule", ["pilot"], [], "medium-close-up", "dolly-push", [(483, "He reaches behind him"), (525, "Hold on the closed fist")]),
 ("capsule", ["pilot", "cmdr"], ["bells", "floss", "harmonica"], "macro", "follow", [(549, "Closed fist"), (605, "Bells revealed"), (685, "Harmonica revealed")]),
 ("capsule", ["pilot", "cmdr"], ["mic"], "medium", "dolly-push", [(774, "Back on the radio"), (822, "The story gets stranger")]),
 ("orbit", ["cmdr", "santa"], ["capsule-ext", "pods", "sleigh"], "environmental-reveal", "whip-pan", [(851, "Commander tells it"), (893, "Eight ships"), (931, "Sleigh and red suit")]),
 ("crew-quarters", ["cmdr", "pilot", "fc1"], ["sketch", "harmonica", "bells"], "medium", "parallax", [(1001, "The plan"), (1091, "Rehearsal"), (1142, "Freeze and hide"), (1183, "Relief")]),
 ("capsule", ["pilot", "cmdr"], ["mic", "bells", "harmonica", "checklist"], "medium", "orbit", [(1210, "Ready"), (1244, "The duet")]),
 ("mission-control", ["capcom", "fc1", "fc2", "fc3"], ["mug"], "medium", "dolly-pull", [(1316, "You're too much"), (1345, "Room relaxes")]),
 ("capsule", ["pilot", "cmdr"], ["bells", "harmonica", "mic"], "medium-close-up", "tracking", [(1379, "Instruments drift"), (1438, "Bells hidden"), (1475, "Back to the opening pose")]),
]
end = round(short * FPS) if short else TOTAL
shots, beats = [], []
for i, (env, cast, pr, fr, mv, bs) in enumerate(INFO):
    a, b = starts[i], (starts + [TOTAL])[i + 1]
    if a >= end:
        break
    b = min(b, end); sid = f"S{i + 1:02d}"
    shots.append({"id": sid, "start": a, "end": b, "environment": env, "characters": cast, "props": [P + p for p in pr], "framing": fr, "movement": mv})
    bs = [x for x in bs if x[0] < b]
    for k, (s, t) in enumerate(bs):
        beats.append({"id": f"{sid}-{k + 1}", "start": s, "end": bs[k + 1][0] if k + 1 < len(bs) else b, "shot": sid, "purpose": t})
plan = {"title": "The Christmas UFO", "duration": end / FPS, "fps": FPS, "width": 1080, "height": 1920, "page": "short.html" if short else "index.html", "profile": "balanced", "mode": "comedy",
        "narration": {"required": False, "words": [r for r in rows if r["end"] <= end]},
        "assets": {"environments": [E("capsule", night), E("mission-control", room), E("crew-quarters", room), E("orbit", night)],
                   "characters": [{"id": c} for c in ("pilot", "cmdr", "capcom", "fc1", "fc2", "fc3", "santa")], "props": props},
        "beats": beats, "shots": shots, "tracks": {"animation": [], "camera": [], "vfx": [], "audio": [], "captions": []}}
out = prod / "scene" / ("plan-short.json" if short else "plan.json")
out.write_text(json.dumps(plan, indent=1)); print(out, len(shots), "shots", end, "frames")
