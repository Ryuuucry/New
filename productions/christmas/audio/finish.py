"""Re-time the beat sheet to the real voice and write shot starts."""
import json, re
from pathlib import Path
import numpy as np
P = Path(__file__).resolve().parent.parent; W = json.load(open(P / "audio/vo_words.json")); M = json.load(open(P / "public/audio/words.json")); N = M["totalFrames"]
first = {q["line"]: q["s"] for q in reversed(M["words"])}
OLD = [0, 118, 238, 335, 425, 483, 549, 774, 851, 1002, 1211, 1316, 1379, 1506]
NEW = [0] + [round((first[f"L{l:02d}"] + .12) * 30) for l in (3, 4, 5, 6, 7, 8, 10, 11, 12, 14, 15, 16)] + [N]
KEY = """2 but 2.112|2 hiding 2.372|3 low 4.243|3 drop 6.063|3 atmosphere 6.963|4 home 9.338|4 sky 10.258|5 voice 12.325|5 tense 13.225|6 earth 14.674|6 there 15.334|7 reaches 16.352|7 smuggled 17.112|7 aboard 17.512|8 bells 20.151|8 strapped 20.751|8 floss 21.911|9 commander 22.818|9 harmonica 23.718|9 thumb 25.018|10 radio 26.271|10 stranger 27.411|11 eight 29.763|11 front 31.043|11 red 32.343|12 planned 34.061|12 launch 35.481|13 practiced 36.376|13 didnt 38.076|13 ground 39.436|14 jingle 41.55|14 orbit 43.01|15 youre 43.733|15 much 44.133|15 says 44.633|16 smuggled 47.932|16 fake 48.992|16 ufo 49.172"""
norm = lambda s: re.sub(r"[^a-z]", "", s.lower()); pts = dict(zip(OLD, NEW))
for k in KEY.split("|"):
    l, w, s = k.split(); pts[float(s) * 30] = 30 * next(q["s"] for q in M["words"] if q["line"] == f"L{int(l):02d}" and norm(q["w"]) == w)
xs = sorted(pts); ys = [pts[x] for x in xs]; assert all(b > a for a, b in zip(ys, ys[1:])), ys
f = lambda n: int(round(np.interp(int(n), xs, ys)))
t = (P / "audio/beat_sheet.tmpl.md").read_text(); head, body = t.split("## Shots\n", 1); body, tail = body.split("## Style math\n", 1)
body = re.sub(r"\bf(\d+)(?:-(\d+))?\b(?: \([\d.]+-[\d.]+\))?", lambda m: f"f{f(m[1])}" + (f"-{f(m[2])}" if m[2] else "") + (f" ({f(m[1])/30:.3f}-{f(m[2])/30:.3f})" if "(" in m[0] else ""), body)
starts = ",".join(f"{x/30:.4f}".rstrip("0").rstrip(".") for x in NEW[:-1]); d = np.diff(NEW) / 30
head = head.replace("1506 frames, 50.200s", f"{N} frames, {N/30:.3f}s"); head = re.sub(r"`0,3\.9333.*?`", f"`{starts}`", head)
tail = re.sub(r"- 13 shots.*", f"- 13 shots, {13*60/(N/30):.1f}/min. Shots >=5s: {', '.join(f'S{i+1:02d}' for i, x in enumerate(d) if x >= 5)} = {100*d[d>=5].sum()/(N/30):.0f}% of the runtime.", tail)
(P / "beat_sheet.md").write_text(head + "## Shots\n" + body + "## Style math\n" + tail); (P / "shots.txt").write_text(starts.replace(",", "\n") + "\n")
on = np.array([q["s"] for q in W]); print("STARTS", starts); print("words per shot", [int(((on >= a/30) & (on < b/30)).sum()) for a, b in zip(NEW, NEW[1:])], "dur", d.round(2).tolist())
