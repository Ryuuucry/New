#!/usr/bin/env python3
"""Real-SFX cue sheet for the Darkseid 30 s video -> checkpoints/audio_final/sfx_real.json
Cue: (event, time, clip id, start in clip, length, peak gain, pan, options)
options: end=1 the clip ENDS at `time` (risers) | rev=1 reversed | pit=0.8 slower+deeper | hp/lp filter Hz | pan2 pan target | atk/rel fades | raw=1 no snap to the attack"""
import json
from pathlib import Path
C = []
def c(ev, t, i, ss, d, g, pan=0, **o): C.append(dict(event=ev, t=t, id=i, ss=ss, d=d, g=g, pan=pan, **o))
R = "386203"
for k, t in enumerate((.03, .115, .214, .328, .461, .615, .793, 1.0, 1.24, 1.519, 1.842)):      # 11 different ratchet teeth, getting heavier
    c("roulette_tick", t, R, .06 + .115 * k, .075, .20 + .012 * k, (-.35, .35)[k % 2], hp=250)
    if k > 6: c("roulette_tick", t, "392070", (1.26, 1.88, 2.46, 2.8)[k - 7], .12, .09, (-.35, .35)[k % 2], hp=600)
c("fake_out", 1.95, "381156", .15, .6, .34, .1); c("fake_out", 2.10, "174788", .28, .5, .13, -.3, hp=300)
c("riser_title", 2.85, "153401", 0, .75, .26, -.3, end=1, pan2=.3); c("riser_title", 2.85, "375530", .1, .8, .20, 0, end=1, rev=1)
c("snap", 2.92, "386117", 0, .10, .16, 0, hp=500)
def impact(ev, t, g, tail=1.6):
    c(ev, t, "332668", .02, .5, .80 * g); c(ev, t, "400997", 11.05, .16, .45 * g, 0, lp=160); c(ev, t, "401609", 0, tail, .50 * g, -.15)
impact("title_hit", 3.0, 1.0); c("title_hit", 3.0, "373914", 0, 2.2, .42, .1); c("title_hit", 3.0, "375530", .08, 2.6, .20, -.3, rel=1.4); c("title_hit", 3.02, "174788", .28, 1.2, .20, .45)
ARM = [("431156", .08, .30), ("392070", 2.16, .22), ("431156", 1.30, .26), ("392070", 4.48, .22), ("431156", 3.30, .30), ("392070", 6.60, .22), ("431156", .40, .24), ("431156", 5.02, .28), ("392070", 7.96, .2)]
CLO = [("396429", .33, .45), ("381656", 6.55, .5), ("396429", .78, .45), ("381656", 21.9, .5), ("381656", 23.35, .5), ("396429", .5, .5)]
def armor(k, t, pan, g=1): i, s, d = ARM[k % 9]; c("armor", t, i, s, d, .15 * g, pan, pit=.82, lp=6500); i, s, d = CLO[k % 6]; c("armor", t - .03, i, s, .3, .09 * g, -pan, lp=6000)
def cloth(k, t, pan): i, s, d = CLO[k % 6]; c("cloth", t, i, s, d, .16, pan, pan2=-pan, raw=1, atk=.05, rel=.15, lp=7000)
def whoosh(k, t, a, b):
    i, s, d, p = [("402262", 0, .45, .85), ("394099", 0, .5, .7), ("392404", 9.2, .5, .9), ("394103", 0, .45, .7), ("392404", 4.2, .5, .8), ("394103", .80, .3, .6), ("392404", 1.4, .5, .85)][k]
    c("whoosh", t, i, s, d, .30, a, pan2=b, pit=p, raw=1, atk=.05, rel=.12, hp=130, lp=8000); c("whoosh", t + .02, "392404", 5.2 + k * .3, .4, .10, b, pan2=a, pit=.6, raw=1, atk=.08, rel=.15, hp=130)
armor(0, 3.30, .3); armor(1, 3.467, -.3, .8); whoosh(0, 4.41, -.5, .4); cloth(1, 4.767, .3)
def step(t, g, p, i): c("footstep", t, i, .02, .30, .42 * g, p); c("footstep", t, "332668", .02, .4, .40 * g, p, pit=.9, lp=300); c("footstep", t + .02, "363114", .02, .4, .14 * g, -p)
step(5.2, 1, -.2, "422756"); armor(2, 5.30, .3); whoosh(1, 6.471, .5, -.4)
armor(3, 7.567, -.35); c("fist", 7.66, "381656", 6.58, .25, .15, -.2, pit=.7); c("fist", 7.70, "395423", .24, .25, .12, .2, lp=5000)
c("fire_flare", 7.691, "386380", 0, .7, .26, -.4, lp=4500); c("fire_flare", 7.72, "387924", .3, 1.0, .24, .3, raw=1, atk=.15, rel=.5, lp=5000); c("fire_flare", 7.70, "395883", 4.0, 1.0, .18, -.4, raw=1, atk=.2, rel=.5)
whoosh(2, 8.672, -.5, .5); cloth(3, 9.2, -.3)
c("grab_hit", 9.40, "332668", .02, .5, .52); c("grab_hit", 9.40, "381656", 21.93, .3, .24, .3); c("grab_hit", 9.41, "395423", .10, .42, .24, -.25); c("grab_hit", 9.47, "174798", .28, .5, .13, .4)
c("omega_core", 11.106, "386379", 0, .7, .26, -.3); c("omega_core", 11.10, "396240", .28, .6, .13, .35, lp=7000); c("omega_core", 11.106, "274121", 1.0, 1.4, .16, 0, pit=.6, raw=1, atk=.05, rel=.8)
armor(4, 11.30, -.3); c("omega_force", 11.976, "386380", 0, .7, .24, -.4, pit=.6, lp=3500); c("omega_force", 11.976, "396240", .74, .7, .12, .5, lp=8000); c("omega_force", 11.976, "431390", .4, .9, .22, 0, rel=.5, lp=250)
for k, (t, s) in enumerate(((13.833, .13), (13.98, .36), (14.11, 1.30), (14.233, 5.82), (14.36, 6.22), (14.46, 8.40))): c("skin_to_stone", t, "400653", s, .14, .13 + .015 * k, (-.5, .4, -.2, .5, -.4, .2)[k], pit=.7)
c("skin_to_stone", 13.893, "363114", 1.05, .6, .24, -.35); c("skin_to_stone", 14.233, "174798", .28, .5, .20, .35); c("skin_to_stone", 14.513, "174788", .28, .9, .36, -.2, pit=.8); c("skin_to_stone", 14.513, "332668", .02, .5, .42)
c("riser_eyes", 16.118, "153401", 0, .9, .24, .4, end=1, pan2=-.4); c("riser_eyes", 16.118, "386379", 0, .7, .20, -.3, end=1, rev=1)
c("eyes_ignite", 16.298, "332668", .02, .5, .58); c("eyes_ignite", 16.298, "386380", 0, .75, .50, -.2); c("eyes_ignite", 16.30, "396240", 1.04, .7, .22, .35, lp=8000); c("eyes_ignite", 16.298, "401609", 0, 1.0, .26, .1, rel=.6)
c("riser_beams", 17.10, "387924", 11.0, .5, .16, 0, end=1, raw=1, atk=.4); armor(5, 17.167, .3)
c("omega_beams", 17.276, "396240", .28, 1.5, .20, -.4, pan2=.4, lp=6500, rel=.5); c("omega_beams", 17.276, "395883", 5.0, 1.5, .22, .4, pan2=-.4, raw=1, atk=.03, rel=.5, pit=.7); c("omega_beams", 17.276, "424136", 5.75, 1.2, .24, 0, rel=.7, hp=60, lp=3000)
step(17.30, .55, .2, "422762")
for k, t in enumerate((17.506, 17.666, 17.826, 17.986)): c("beam_corner", t, ("386113", "386117")[k % 2], 0, .20, .13, (.5, -.5)[k % 2], pit=1 - .07 * k, hp=300, lp=7000); c("beam_corner", t, "396240", (1.05, 1.98, 2.27, 3.05)[k], .10, .11, (.5, -.5)[k % 2])
c("riser_moon", 19.276, "375530", .1, .65, .24, -.3, end=1, rev=1, pan2=.3); c("riser_moon", 19.276, "153401", 0, .5, .20, .3, end=1); whoosh(3, 18.95, .5, -.5)
impact("moon_impact", 19.426, 1.35, 1.9); c("moon_impact", 19.426, "373914", 0, 1.8, .40, 0, pit=.75, rel=1.0); c("moon_impact", 19.426, "132929", 0, 1.3, .60, -.45, rel=.6); c("moon_impact", 19.44, "321143", 0, 1.3, .44, .45, rel=.6); c("moon_impact", 19.52, "174798", .28, .9, .42, -.6); c("moon_impact", 19.70, "367622", 3.45, .8, .36, .6); c("moon_impact", 19.92, "174788", .28, .6, .20, -.3)
whoosh(4, 20.327, -.5, .4); cloth(4, 21.70, -.35); armor(6, 21.90, -.3)
c("point_command", 21.907, "332668", .02, .5, .46); c("point_command", 21.907, "373914", 0, 1.3, .28, -.15, rel=.8); c("point_command", 21.91, "422756", .02, .2, .16, .2)
c("equation_rise", 22.621, "372862", 1.8, 2.0, .16, -.35, pan2=.2, raw=1, atk=.7, rel=.7); c("equation_rise", 22.70, "394226", .5, 1.9, .16, .35, raw=1, atk=.5, rel=.8, pit=.75)
cloth(5, 22.9, .3); armor(7, 23.10, -.3)
c("equation_card", 23.421, "412550", 1.94, .25, .22, .4); c("equation_card", 23.581, "412550", 1.94, .25, .18, -.4, pit=1.12)
whoosh(5, 24.797, .5, -.4); c("riser_climax", 26.317, "428611", 5.3, 1.2, .30, 0, end=1, raw=1, atk=1.0); c("riser_climax", 26.317, "153401", 0, 1.0, .28, -.5, end=1, pan2=.5); c("riser_climax", 26.317, "363114", 1.1, .9, .14, .3, end=1, raw=1, atk=.5)
c("fist", 26.507, "381656", 6.58, .25, .15, .2, pit=.7)
impact("free_will_dies", 26.577, 1.0, 2.0); c("free_will_dies", 26.577, "389804", .29, .7, .40, .45); c("free_will_dies", 26.59, "321143", 0, 1.5, .42, -.45, rel=.8); c("free_will_dies", 26.577, "373914", 0, 2.0, .40, .1, pit=.8, rel=1.2); c("free_will_dies", 26.75, "174798", .28, 1.0, .26, .4); c("free_will_dies", 26.6, "424136", 5.75, 1.6, .28, -.3, rel=1.0)
whoosh(6, 27.42, -.5, .5); cloth(0, 27.6, .3); armor(8, 27.867, -.3)
c("cta", 28.98, "386203", .30, .075, .22, -.3, hp=250); c("cta", 28.98, "375530", .1, 1.0, .20, .2, rel=.8); c("cta", 29.0, "412550", 1.94, .25, .20, .3)
p = Path(__file__).resolve().parent.parent / "checkpoints/audio_final/sfx_real.json"; p.write_text(json.dumps(dict(cues=C), indent=0)); print(len(C), "cues,", len({x["id"] for x in C}), "clips")
