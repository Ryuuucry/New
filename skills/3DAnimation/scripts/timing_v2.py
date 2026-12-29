#!/usr/bin/env python3
"""timing_v2.py - one clock for everything: VO word stamps + scene cuts -> captions (.ass), SFX cues, flash list.
  timing_v2.py --work checkpoints/audio_v2 --scene scene.json --ass caps.ass"""
import argparse, json, sys
from pathlib import Path
SK = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(SK / "scripts"))
import caption_engine as ce
a = argparse.ArgumentParser(); a.add_argument("--work", required=True); a.add_argument("--scene", required=True); a.add_argument("--ass", required=True); A = a.parse_args()
W = Path(A.work); T = json.loads((W / "timeline.json").read_text()); sc = json.loads(Path(A.scene).read_text()); L = {l["id"]: l for l in T["lines"]}; S = {k: v[0] for k, v in sc["shots"].items()}
wd = lambda i, k: L[i]["words"][k][1]
sc["fake_start"] = L["fake"]["start"]; sc["flashes"] = [[S["title"], .75], [S["brother"], .22], [sc["ignite"], .30], [S["hit"], .25], [sc["impact"], .80], [S["anti"], .45], [sc["die"], .28], [S["cta"], .35]]
Path(A.scene).write_text(json.dumps(sc, indent=1))
ce.generate_ass_from_words(T, A.ass, dna=json.loads((SK / "references/caption_dna.json").read_text()), hook_ids=("hook", "fake"), skip_ids=("name",), cta_ids=("cta",))
C = []; add = lambda s, t, **k: C.append(dict(s=s, t=round(t, 3), **k))
t, st = .03, .085                                          # roulette ticks decelerate into the fake-out
while t < sc["fake_start"] - .12: add("click", t, a=[1500 if len(C) % 2 else 1750], g=.75, p=.25 if len(C) % 2 else -.25); t += st; st *= 1.16
add("thump", sc["fake_start"] - .03, g=.8); add("chime", sc["fake_start"], a=[740], g=.7)
add("click", sc["twist"], a=[1200], g=1.6); add("riser", S["title"] - .62, a=[.62]); add("boom", S["title"]); add("swell", S["title"] + .1, a=[1.6]); add("chime", S["title"] + .42, a=[988], g=.45)
add("whoosh", S["prince"] - .12, p=-.3); add("thump", S["prince"] + .02, g=.6); add("whoosh", S["fire"] - .10, p=.3); add("ignite", wd("fire", 2), g=.8)
add("whoosh", S["brother"] - .10); add("thump", wd("brother", 2), g=1.1); add("rock", wd("brother", 2) + .04, g=.6)
add("chime", S["steal"] + .05, a=[523], g=.8); add("ignite", wd("steal", 3), g=.7); add("rock", wd("stone", 3), g=1.0); add("rock", wd("stone", 5), g=.8, p=.3)
add("riser", sc["ignite"] - .55, a=[.55], g=.8); add("ignite", sc["ignite"], g=1.3); add("thump", sc["ignite"], g=.7)
add("beam", S["beams"] + .20, a=[1.5]); add("click", S["beams"] + .55, a=[900], p=.4); add("click", S["beams"] + .85, a=[760], p=-.4); add("whoosh", S["hit"] - .08); add("boom", sc["impact"], g=1.15); add("rock", sc["impact"] + .06, a=[.9], g=1.0)
add("whoosh", S["throne"] - .10, p=-.2); add("thump", wd("throne", 5), g=.9); add("swell", S["anti"], a=[2.0], g=1.1); add("chime", wd("anti", 3), a=[659], g=.8); add("chime", wd("anti", 3) + .16, a=[988], g=.6)
add("whoosh", S["solve"] - .10); add("thump", sc["die"], g=1.2); add("rock", sc["die"] + .05, g=.8); add("whoosh", S["cta"] - .10); add("thump", S["cta"] + .02, g=.8); add("chime", wd("cta", 6), a=[784], g=.7)
D = sc["duration"]; Am, F, G, E = (110, 164.8, 220, 261.6), (87.3, 174.6, 220, 261.6), (98, 146.8, 196, 246.9), (82.4, 164.8, 207.7, 246.9)
mus = [(S["title"], S["fire"] + .5, Am), (S["fire"] - .4, S["steal"] + .4, F), (S["steal"] - .4, S["beams"] + .4, Am), (S["beams"] - .4, S["throne"] + .4, F), (S["throne"] - .4, S["solve"] + .4, G), (S["solve"] - .4, S["cta"] + .4, E), (S["cta"] - .4, D, Am)]
json.dump(dict(duration=D, cues=C, dips=[S["title"], sc["ignite"], sc["impact"], sc["die"]], music=mus), open(W / "cues.json", "w"), indent=1); print("CUES", len(C), "FLASH", len(sc["flashes"]))
