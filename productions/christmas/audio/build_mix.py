"""Tonal SFX (no noise sources) + engine audio.py mix_plan (minimal sfx) + two-pass linear loudnorm + pause-floor report."""
import json, os, re, subprocess, sys
from pathlib import Path
import numpy as np
SR = 48000; P = Path(__file__).resolve().parent.parent; SFX = P / "assets/sfx"; SFX.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, os.path.expanduser("~/tools/stickman-engine/.claude/skills/claude-3d-animated-shorts/engine/production"))
import audio as eng
W = json.load(open(P / "audio/vo_words.json")); meta = json.load(open(P / "public/audio/words.json")); DUR = meta["totalFrames"] / 30

def wav(path, x):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_f32le" if str(path).startswith("/tmp") else "pcm_s24le", str(path)], input=x.astype("<f4").tobytes(), check=True)
def env(n, a, d): t = np.arange(n) / SR; return np.minimum(t / a, 1) * np.exp(-t / d) * np.minimum((n - np.arange(n)) / (.01 * SR), 1)
def pan(x, p): return x[:, None] * np.sqrt([(1 - p), (1 + p)])
def tone(f, d, dec, a=.003, h=(1,)):
    n = int(d * SR); t = np.arange(n) / SR; return sum(g * np.sin(2 * np.pi * f * (k + 1) * t) for k, g in enumerate(h)) * env(n, a, dec)
def jingle(d=.5, hits=(0, .09, .18)):
    x = np.zeros(int(d * SR))
    for j, h in enumerate(hits):
        for m, g in ((3150, .5), (4230, .35), (5480, .2), (6900, .1)):
            y = tone(m * (1 + .013 * j), min(.3, d - h), .07, .001) * g; o = int(h * SR); y = y[:len(x) - o]; x[o:o + len(y)] += y
    return x
def reed(f, d):
    n = int(d * SR); t = np.arange(n) / SR; ph = 2 * np.pi * f * t + .04 * np.sin(2 * np.pi * 5.5 * t)
    return sum(np.sin(k * ph) * g for k, g in ((1, 1), (2, .55), (3, .4), (4, .2), (5, .12))) * np.minimum(t / .02, 1) * np.minimum((d - t) / .04, 1)
wav(SFX / "ping.wav", pan(tone(880, .18, .06), .08)); wav(SFX / "tense.wav", pan(tone(220, .5, .2, .02, (1, .3)), -.12))
wav(SFX / "beep.wav", pan(tone(660, .16, .06), .12)); wav(SFX / "jingle.wav", pan(jingle(), .15)); wav(SFX / "blip.wav", pan(reed(659.3, .28) * .5, -.12))
E5, b = 659.26, .29; song = np.zeros((int(2.35 * SR), 2)); t = 0
for L in (1, 1, 2, 1, 1, 2):  # public-domain chorus opening
    for y in (pan((reed(E5, b * L * .92) + .5 * reed(E5 * .7937, b * L * .92)) * .4, -.12), pan(jingle(.3, (0,)) * .5, .15)):
        o = int(t * SR); y = y[:len(song) - o]; song[o:o + len(y)] += y
    t += b * L
wav(SFX / "jingle_bells.wav", song)
at = lambda word: next(w["s"] for w in W if re.sub(r"[^a-z]", "", w["w"].lower()) == word)
cues = [("ping", 0, .2, .30), ("tense", at("tense"), .5, .22), ("beep", at("radio"), .16, .20), ("jingle", at("bells"), .5, .28), ("blip", at("harmonica"), .28, .22),
        ("jingle", at("red"), .5, .16), ("jingle_bells", at("jingle") - .1, 2.35, .15), ("jingle", at("fake"), .5, .26)]
plan = {"fps": 30, "duration": DUR, "tracks": {"audio": [{"id": f"{n}-{i}", "layer": "object", "essential": True, "path": f"../assets/sfx/{n}.wav", "start": round(s * 30), "end": min(meta["totalFrames"], round(s * 30) + int(np.ceil(d * 30))), "gain": g} for i, (n, s, d, g) in enumerate(cues)]}}
json.dump(plan, open(P / "audio/mix_plan.json", "w"), indent=1)
raw, src = Path("/tmp/christmas_pre.wav"), Path("/tmp/christmas_lim.wav")
wav(raw, eng.mix_plan(plan, P / "audio", P / "public/audio/voice.wav", include_music=False, sfx_mode="minimal"))

def ln(f, extra=""):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(f), "-af", f"loudnorm=I=-15.0:TP=-1.2:LRA=9{extra}:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    return json.loads(r[r.rindex("{"):r.rindex("}") + 1])
gain = -15 - float(ln(raw)["input_i"]); lim = min(1, 10 ** ((-1.7 - gain) / 20))  # peak headroom so pass 2 can stay linear
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", f"aresample=192000,alimiter=limit={lim:.5f}:attack=2:release=40:level=false:latency=true,aresample={SR}", "-c:a", "pcm_f32le", str(src)], check=True)
m = ln(src); par = f":measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-af", f"loudnorm=I=-15.0:TP=-1.2:LRA=9{par},aresample={SR}", "-t", f"{DUR:.6f}", "-ar", str(SR), "-c:a", "pcm_s24le", str(P / "audio/mix.wav")], check=True)
f = ln(P / "audio/mix.wav"); print("pass2:", ln(src, par)["normalization_type"], "| mix LUFS", f["input_i"], "dBTP", f["input_tp"], "LRA", f["input_lra"])

dB = lambda v: 20 * np.log10(np.asarray(v) + 1e-10); sp = [(c["start"] / 30, c["end"] / 30) for c in plan["tracks"]["audio"]]
for name in ("public/audio/voice.wav", "audio/mix.wav"):
    y = eng.read_audio(P / name).astype(float); mono = y.mean(1); inner, line, worst = [], [], []
    for a, c in zip(W, W[1:]):
        if c["s"] - a["e"] < .15: continue
        if "mix" in name and any(s < c["s"] and e > a["e"] for s, e in sp): continue  # pauses holding an intended cue
        seg = mono[int(a["e"] * SR):int(c["s"] * SR)]; k = len(seg) // 960; r = np.sqrt((seg[:k * 960].reshape(-1, 960) ** 2).mean(1))
        (line if r.min() < 1e-6 else inner).append(r); worst.append((a["w"], round(float(dB(r.min())), 1)))
    everything = np.concatenate(inner + line); q = np.array([r.min() for r in inner])
    print(name, f"dur={len(y)/SR:.3f} corr={np.corrcoef(y[:,0], y[:,1])[0,1]:.4f} pauses={len(inner)+len(line)} (digital silence in {len(line)})",
          f"| raw pooled RMS {dB(np.sqrt((everything**2).mean())):.1f}", f"| quietest-20ms per inner pause: median {np.median(dB(q)) if len(q) else float('nan'):.1f}, all: {[x for x in worst if x[1] > -140]}")
