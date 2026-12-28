#!/usr/bin/env python3
"""timing_v3.py - one clock: VO word stamps + scene cuts + ANIMATION markers -> captions (.ass), flash list, layered sfx_markers.json
  timing_v3.py --work checkpoints/audio_v3 --scene scene.json --ass caps.ass"""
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
C = []; EV = [0]
def add(layer, t, ev=None, **k):
    if ev: EV[0] += 1; add.n = f"{EV[0]:02d}_{ev}"
    C.append(dict(event=add.n, layer=layer, t=round(t, 3), **k))
def impact(t, ev, g=1.0, pan=0, tail=True):          # sub 45-90 Hz + mid crunch 200-1200 Hz + 2-6 kHz transient (rolled off) + tail
    add("sub", t, ev, g=g); add("mid", t, g=.9 * g, pan=pan); add("tick", t, g=.8 * g, pan=pan)
    if tail: add("tail", t + .02, g=g, pan=-pan)
def whoosh(t, ev, a, b): add("whoosh", t, ev, pan=a, pan_to=b)
DIPS = []
def dip(t, d): DIPS.append([round(t - d, 3), round(t, 3)])
def reveal(t, d=.9, dp=.2, g=1.0, f=73.4): add("swellup", t - dp - d, "tension_swell", a=[d, f], g=g, pan=-.25, pan_to=.25); dip(t, dp)
FM = sc["markers"]
# hook: decelerating roulette, fake-out, snap
t, st = .03, .085
while t < sc["fake_start"] - .12: add("click", t, "roulette_tick", a=[1500 if len(C) % 2 else 1750], g=.8, pan=.25 if len(C) % 2 else -.25); t += st; st *= 1.16
add("sub", sc["fake_start"] - .03, "fake_out", g=.6); add("chime", sc["fake_start"], a=[740], g=.7); add("click", sc["twist"], "snap", a=[1200], g=1.6)
reveal(S["title"], .42, .15, 1.0); impact(S["title"], "title_hit", 1.0, 0); add("boom", S["title"], g=.6); add("chime", S["title"] + .42, a=[988], g=.4, pan=.2)
whoosh(S["prince"] - .14, "whoosh_in", -.35, .2); whoosh(S["fire"] - .10, "whoosh_in", .35, -.2); add("ignite", wd("fire", 2), "fire_flare", g=.7, pan=-.2); whoosh(S["brother"] - .10, "whoosh_in", -.3, .3)
add("chime", S["steal"] + .05, "omega_core", a=[523], g=.7, pan=-.2); add("ignite", wd("steal", 3), "omega_force", g=.8, pan=-.2); add("gravel", wd("stone", 3), "skin_to_stone", g=1.1, pan=-.15); add("gravel", wd("stone", 5), g=1.0, pan=.3); add("creak", wd("stone", 4), g=.8)
reveal(sc["ignite"], .7, .18, .9, 82.4); impact(sc["ignite"], "eyes_ignite", .75, 0, False); add("ignite", sc["ignite"], g=1.2)
add("swellup", S["beams"] - .45, "tension_swell", a=[.42, 98], g=.6, pan=.2, pan_to=-.2); add("beam", S["beams"] + .22, "omega_beams", a=[1.45], pan=-.2, pan_to=.2); add("tick", S["beams"] + .22, g=1.0); [add("click", S["beams"] + .45 + .16 * i, "beam_corner", a=[900 - 60 * i], g=.9, pan=(-1) ** i * .35) for i in range(4)]
whoosh(S["hit"] - .08, "whoosh_in", .3, -.3); reveal(sc["impact"], .4, .15, .8, 110); impact(sc["impact"], "moon_impact", 1.25, .1); add("boom", sc["impact"], g=1.0); add("rock", sc["impact"] + .05, a=[.9], g=1.1, pan=-.3); add("rock", sc["impact"] + .22, a=[.7], g=.7, pan=.35)
whoosh(S["throne"] - .10, "whoosh_in", -.3, .2); impact(wd("throne", 5), "point_command", .55, -.15, False); add("swell", S["anti"], "equation_rise", a=[2.0], g=1.1, pan=-.2, pan_to=.2); add("chime", wd("anti", 3), a=[659], g=.7, pan=.25); add("chime", wd("anti", 3) + .16, a=[988], g=.5, pan=-.25)
whoosh(S["solve"] - .10, "whoosh_in", .3, -.2); reveal(sc["die"], 1.0, .26, 1.0, 65.4); impact(sc["die"], "free_will_dies", 1.15); add("rock", sc["die"] + .04, a=[.8], g=.9, pan=.2); whoosh(S["cta"] - .10, "whoosh_in", -.25, .25); add("chime", wd("cta", 6), "cta_chime", a=[784], g=.7)
for m in FM:                                                     # body foley straight from the animation keyframes
    k, u, p, g = m["kind"], m["t"], m["pan"], m["g"]
    if k == "step": add("sub", u, "footstep", a=[.45, 75, 45, 9], g=.75 * g, pan=p); add("gravel", u + .01, a=[.25], g=.7 * g, pan=p); add("tick", u, g=.35 * g, pan=p)
    elif k == "cloth": add("cloth", u, "cloth", g=1.0 * g, pan=p, pan_to=-p)
    elif k == "armor": add("armor", u, "armor_shift", a=[560 + 37 * (int(u * 10) % 7)], g=1.0 * g, pan=p); add("cloth", u - .03, a=[.18], g=.5 * g, pan=p)
    elif k == "fist": add("creak", u - .06, "fist_clench", g=1.0, pan=p); add("mid", u, a=[.16, 30], g=.35, pan=p)
    elif k == "grab": impact(u, "grab_hit", .6, p, False)
    elif k == "stone": add("creak", u, "stone_neck", g=.7)
D = sc["duration"]; Am, F, G, E = (110, 164.8, 220, 261.6), (87.3, 174.6, 220, 261.6), (98, 146.8, 196, 246.9), (82.4, 164.8, 207.7, 246.9)
mus = [(S["title"], S["fire"] + .5, Am), (S["fire"] - .4, S["steal"] + .4, F), (S["steal"] - .4, S["beams"] + .4, Am), (S["beams"] - .4, S["throne"] + .4, F), (S["throne"] - .4, S["solve"] + .4, G), (S["solve"] - .4, S["cta"] + .4, E), (S["cta"] - .4, D, Am)]
arc = [(0, .30), (S["title"], .45), (S["fire"], .55), (S["steal"], .62), (S["eyes"], .80), (sc["impact"] - .2, 1.25), (sc["impact"] + .6, .70), (S["anti"], .72), (sc["die"] - .3, 1.30), (sc["die"] + .5, .60), (S["cta"] + 1, .38), (D, .10)]
bpm = [(0, 62), (S["fire"], 68), (S["eyes"], 84), (sc["impact"], 100), (S["throne"], 76), (sc["die"], 98), (S["cta"], 60), (D, 56)]; root = [(0, 55), (S["fire"] - .3, 55), (S["fire"], 43.65), (S["steal"] - .3, 43.65), (S["steal"], 55), (S["beams"] - .3, 55), (S["beams"], 43.65), (S["throne"], 49), (S["solve"] - .3, 49), (S["solve"], 41.2), (S["cta"] - .3, 41.2), (S["cta"], 55), (D, 55)]
C.sort(key=lambda c: c["t"]); VO = dict(hook=0, fake=-1, name=1.5, prince=-3, fire=-2, brother=0, steal=-1, stone=-4, eyes=-1, beams=2, throne=-3.5, anti=0, solve=2, cta=-2.5)      # dB: intimate lines drop, climaxes lift
json.dump(dict(duration=D, vo_arc=VO, layers=C, dips=DIPS, arc=arc, bpm=bpm, root=root, music=mus, source="animation keyframes: scene.json markers + VO word stamps", cues=C), open(W / "sfx_markers.json", "w"), indent=1); print("LAYERS", len(C), "EVENTS", EV[0], "DIPS", len(DIPS), "FLASH", len(sc["flashes"]))
