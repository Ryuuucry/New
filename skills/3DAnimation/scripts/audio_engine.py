#!/usr/bin/env python3
"""audio_engine.py - Fish Audio narration + word alignment + tonal SFX/ambience mix (NO silent previews).

  audio_engine.py vo   --script S.json --work DIR   # TTS (cached per line), clean, align -> timeline.json
  audio_engine.py mix  --work DIR --out mix.wav     # SFX + ambience + two-pass linear loudnorm (48k/24-bit)

The key is read from $FISH_API_KEY only and is never printed or stored.
"""
import argparse, difflib, hashlib, json, math, os, re, subprocess, sys
from pathlib import Path
import numpy as np, requests
from scipy import signal
from scipy.io import wavfile

SR = 48000
URL = "https://api.fish.audio/v1/tts"
CLEAN = ("silenceremove=start_periods=1:start_threshold=-55dB:start_silence=0.03:detection=peak,areverse,"
         "silenceremove=start_periods=1:start_threshold=-55dB:start_silence=0.06:detection=peak,areverse,"
         "highpass=f=75,afftdn=nr=8:nf=-45:tn=1,lowpass=f=15000,"
         "acompressor=threshold=-17dB:ratio=2.4:attack=4:release=55,aresample=48000")


def sh(cmd):
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if p.returncode:
        raise RuntimeError(p.stdout[-500:])
    return p.stdout


def tts(text, voice, speed, out: Path, model="s2-pro"):
    key = os.environ.get("FISH_API_KEY")
    if not key:
        raise SystemExit("FISH_API_KEY missing")
    body = dict(text=text, reference_id=voice, format="mp3", normalize=True, latency="normal",
                temperature=0.58, top_p=0.68, prosody={"speed": speed})
    for m in (model, "s3-pro-free"):
        r = requests.post(URL, json=body, headers={"Authorization": f"Bearer {key}", "model": m}, timeout=90)
        if r.status_code == 200 and len(r.content) > 1500:
            out.write_bytes(r.content)
            return m
        print(f"  fish model={m} HTTP {r.status_code} {r.text[:160] if r.status_code != 200 else 'tiny body'}")
        if r.status_code != 402:
            break
    raise SystemExit("Fish TTS failed")


def load(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


def align(model, wav, text):
    a = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                                     capture_output=True).stdout, np.float32)
    pad = np.zeros(int(.4 * 16000), np.float32); a = np.concatenate([pad, a * (.5 / max(np.abs(a).max(), 1e-6)), pad])
    norm = lambda q: re.sub(r"[^a-z]", "", q.lower())
    best = None
    for prompt in (text, None):           # short clips can hallucinate with/without a prompt: keep the closer pass
        segs, _ = model.transcribe(a, language="en", word_timestamps=True, initial_prompt=prompt, beam_size=5, condition_on_previous_text=False)
        hd = [(w.word.strip(), max(0, float(w.start) - .4), max(0, float(w.end) - .4)) for s in segs for w in s.words]
        sc = difflib.SequenceMatcher(None, norm("".join(h[0] for h in hd)), norm(text)).ratio()
        if best is None or sc > best[0]: best = (sc, hd)
        if sc > .93: break
    heard = []
    for h in best[1]:                     # re-join split tokens ("Anti -Life")
        if heard and h[0].startswith("-"): heard[-1] = (heard[-1][0] + h[0], heard[-1][1], h[2])
        else: heard.append(h)
    want = text.split()
    dur = len(a) / 16000 - .8
    if len(heard) == len(want):
        return [[w, h[1], min(h[2], dur)] for w, h in zip(want, heard)], f"[{best[0]:.2f}] " + " ".join(h[0] for h in heard)
    # map script words onto heard time by character share, anchored to first/last heard word
    t0, t1 = (heard[0][1], heard[-1][2]) if heard else (0, dur)
    c = np.cumsum([0] + [len(w) + 1 for w in want]) / sum(len(w) + 1 for w in want)
    return [[w, t0 + c[i] * (t1 - t0), t0 + c[i + 1] * (t1 - t0)] for i, w in enumerate(want)], f"[{best[0]:.2f} MAPPED] " + " ".join(h[0] for h in heard)


def cmd_vo(a):
    S = json.loads(Path(a.script).read_text()); W = Path(a.work); W.mkdir(parents=True, exist_ok=True)
    wm = None
    t, out, models = S.get("lead", 0.12), [], set()
    for i, L in enumerate(S["lines"]):
        sp = L.get("speed", S["speed"])
        h = hashlib.sha1(json.dumps([L["text"], S["voice"], sp, L.get("take", 0)]).encode()).hexdigest()[:12]
        mp3, wav, meta = W / f"{h}.mp3", W / f"{h}.wav", W / f"{h}.model"
        if not mp3.exists():
            meta.write_text(tts(L.get("say", L["text"]), S["voice"], sp, mp3))
        models.add(meta.read_text() if meta.exists() else "cached")
        sh(["ffmpeg", "-y", "-v", "error", "-i", str(mp3), "-af", CLEAN, "-ac", "1", "-c:a", "pcm_f32le", str(wav)])
        d = len(load(wav)) / SR
        ac = W / f"{h}.align.json"
        if not ac.exists():
            if wm is None:
                from faster_whisper import WhisperModel
                wm = WhisperModel("small", device="cpu", compute_type="int8")
            ac.write_text(json.dumps(align(wm, wav, L["text"])))
        words, heard = json.loads(ac.read_text())
        t = max(t, L.get("at", 0))
        out.append(dict(id=L["id"], text=L["text"], say=L.get("say", L["text"]), wav=str(wav), start=round(t, 3), end=round(t + d, 3),
                        words=[[w, round(t + s, 3), round(t + e, 3)] for w, s, e in words], heard=heard))
        print(f"{L['id']:>4} {t:6.2f}-{t + d:6.2f} ({d:.2f}s) heard: {heard}")
        t += d + L.get("gap", S.get("gap", 0.12))
    n = sum(len(o["words"]) for o in out)
    speech = sum(o["end"] - o["start"] for o in out)
    TL = dict(fish_model=sorted(models), voice=S["voice"], lines=out, words=n, wpm=round(n / speech * 60, 1), vo_end=out[-1]["end"])
    (W / "timeline.json").write_text(json.dumps(TL, indent=1))
    print("MODEL", TL["fish_model"], "WORDS", n, "WPM", TL["wpm"], "END", TL["vo_end"])


# ---------------------------------------------------------------- synth (all tonal; noise accents <= 6.5 kHz)
rng = np.random.default_rng(7)
tt = lambda d: np.arange(int(d * SR)) / SR
def fade(x, a=0.004, b=0.02):
    n, m = int(a * SR), int(b * SR); x = x.copy()
    x[:n] *= np.linspace(0, 1, n); x[-m:] *= np.linspace(1, 0, m); return x
def lp(x, f, o=4): return signal.sosfilt(signal.butter(o, f, "low", fs=SR, output="sos"), x)
def bp(x, a, b): return signal.sosfilt(signal.butter(2, [a, b], "band", fs=SR, output="sos"), x)
def thump(d=0.7, hi=120, lo=42, k=7): t = tt(d); return fade(np.sin(2 * np.pi * np.cumsum(lo + (hi - lo) * np.exp(-t * 14)) / SR) * np.exp(-t * k))
def click(f=1900): t = tt(0.05); return fade((np.sin(2 * np.pi * f * t) + .5 * np.sin(2 * np.pi * f * 1.51 * t)) * np.exp(-t * 130), .0008)
def chime(f=880, d=1.1): t = tt(d); return fade(sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * k) for r, a, k in [(1, 1, 4), (2.01, .5, 6), (2.76, .35, 8), (5.4, .12, 14)]), .002, .1)
def whoosh(d=0.28):
    t = tt(d); n = rng.standard_normal(len(t)); e = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2
    return fade(lp(bp(n, 250, 2600), 5000) * e, .01, .03)
def boom(d=1.5): t = tt(d); return fade(np.tanh(2.2 * thump(d, 170, 34, 3)) + .28 * lp(rng.standard_normal(len(t)), 420) * np.exp(-t * 6), .002, .2)
def riser(d=0.9): t = tt(d); u = t / d; return fade(np.sin(2 * np.pi * np.cumsum(90 + 420 * u ** 2.2) / SR) * u ** 2 + .4 * np.sin(2 * np.pi * np.cumsum(135 + 630 * u ** 2.2) / SR) * u ** 2, .01, .012)
def beam(d=1.6):
    t = tt(d); f = 105 + 8 * np.sin(2 * np.pi * 6 * t)
    x = signal.sawtooth(2 * np.pi * np.cumsum(f) / SR) + .7 * signal.sawtooth(2 * np.pi * np.cumsum(f * 1.503) / SR)
    return fade(lp(x, 1500) * (1 - .35 * np.sin(2 * np.pi * 13 * t) ** 2) * np.minimum(1, t / .04), .004, .3)
def ignite(d=0.75): t = tt(d); return fade(lp(signal.sawtooth(2 * np.pi * np.cumsum(70 + 260 * np.exp(-t * 5)) / SR), 1900) * np.exp(-t * 4) + .5 * chime(1240, d)[:len(t)], .002, .1)
def rock(d=0.6):
    x = np.zeros(int(d * SR))
    for k in range(9):
        o = int(rng.uniform(0, d * .55) * SR); g = lp(rng.standard_normal(int(.05 * SR)), 1800) * np.exp(-tt(.05) * 70); x[o:o + len(g)] += g * rng.uniform(.4, 1)
    return fade(x, .001, .05)
def swell(d=1.6): t = tt(d); u = t / d; return fade(sum(np.sin(2 * np.pi * f * t) for f in (73.4, 110, 146.8, 174.6)) / 4 * np.sin(np.pi * u) ** 1.4, .02, .1)
SYN = dict(thump=(thump, .50), click=(click, .16), chime=(chime, .17), whoosh=(whoosh, .34), boom=(boom, .62), riser=(riser, .20),
           beam=(beam, .22), ignite=(ignite, .34), rock=(rock, .34), swell=(swell, .20))


def cmd_mix(a):
    W = Path(a.work); T = json.loads((W / "timeline.json").read_text()); C = json.loads((W / "cues.json").read_text())
    D = C["duration"]; N = int(D * SR); vo = np.zeros(N); fx = np.zeros((N, 2)); n15 = int(.015 * SR)
    for L in T["lines"]:
        x = load(L["wav"]); x[:n15] *= np.linspace(0, 1, n15); x[-n15:] *= np.linspace(1, 0, n15)
        i = int(L["start"] * SR); x = x[:N - i]; vo[i:i + len(x)] += x
    vr = np.sqrt(np.mean(vo[np.abs(vo) > .01] ** 2)); vo *= .16 / vr
    for c in C["cues"]:
        f, g = SYN[c["s"]]; x = f(*c.get("a", [])); x = x / np.max(np.abs(x)) * g * c.get("g", 1)
        i = int(c["t"] * SR)
        if i < 0: x = x[-i:]; i = 0
        x = x[:max(0, N - i)]; p = c.get("p", 0)
        fx[i:i + len(x), 0] += x * math.cos((p + 1) * math.pi / 4) * 1.3; fx[i:i + len(x), 1] += x * math.sin((p + 1) * math.pi / 4) * 1.3
    env = np.sqrt(np.maximum(signal.sosfiltfilt(signal.butter(2, 5, "low", fs=SR, output="sos"), vo ** 2), 0))
    fx *= (1 - .42 * np.clip(env / .10, 0, 1))[:, None]                      # sidechain SFX under speech
    t = np.arange(N) / SR                                                    # tonal ambience ~55-180 Hz, LP 380 Hz
    amb = np.stack([sum(g * np.sin(2 * np.pi * (f + dt) * t + ph) * (1 + .3 * np.sin(2 * np.pi * r * t + ph))
                    for f, g, r, ph in [(55, 1, .11, 0), (82.4, .7, .07, 1), (110, .5, .13, 2), (164.8, .22, .09, 3)]) for dt in (0, .35)], 1)
    amb = signal.sosfilt(signal.butter(4, 380, "low", fs=SR, output="sos"), amb, axis=0)
    amb *= 10 ** (-40 / 20) / np.sqrt(np.mean(amb ** 2)); g = np.ones(N)
    for d in C.get("dips", []):
        i, j = int((d - .3) * SR), int(d * SR); g[max(i, 0):j] = .12
    g = signal.sosfiltfilt(signal.butter(2, 12, "low", fs=SR, output="sos"), g); amb *= g[:, None]
    bed = np.zeros((N, 2))
    if C.get("music"):                                                       # sparse minor pad, no percussion, -6 dB duck
        for t0, t1, fs_ in C["music"]:
            i, j = int(t0 * SR), min(N, int(t1 * SR)); u = np.arange(j - i) / SR; d = u[-1]
            e = np.minimum(1, u / .8) * np.minimum(1, (d - u) / .8)
            for k, f in enumerate(fs_):
                for ch in (0, 1):
                    q = f * (1 + (.0015 if ch else -.0015) * (k + 1))
                    bed[i:j, ch] += e * (np.sin(2 * np.pi * q * u) + .35 * np.sin(4 * np.pi * q * u) + .12 * np.sin(6 * np.pi * q * u)) / (k + 1.5)
        bed = signal.sosfilt(signal.butter(2, 1400, "low", fs=SR, output="sos"), bed, axis=0)
        bed *= .030 / (np.sqrt(np.mean(bed ** 2)) + 1e-9); bed *= (1 - .5 * np.clip(env / .06, 0, 1))[:, None]
    mix = vo[:, None] + fx + amb * 1.0 + bed
    e = int(.35 * SR); mix[-e:] *= np.linspace(1, 0, e)[:, None]
    mix = np.tanh(mix * 1.05) / 1.05
    raw = W / "raw.wav"; wavfile.write(raw, SR, mix.astype(np.float32))
    pre = "alimiter=limit=0.60:attack=2:release=60:level=false"              # headroom so pass 2 can stay linear
    LN = "loudnorm=I=-15.0:TP=-1.2:LRA=9"
    m = json.loads(re.findall(r"\{[^{}]+\}", sh(["ffmpeg", "-hide_banner", "-i", str(raw), "-af", f"{pre},{LN}:print_format=json", "-f", "null", "-"]))[-1])
    o = sh(["ffmpeg", "-y", "-hide_banner", "-i", str(raw), "-af",
            f"{pre},{LN}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true:print_format=json",
            "-ar", str(SR), "-c:a", "pcm_s24le", a.out])
    r = json.loads(re.findall(r"\{[^{}]+\}", o)[-1])
    # pause floor: >2 kHz RMS in windows with no speech and no SFX
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", a.out, "-ac", "1", "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
    hf = signal.sosfilt(signal.butter(4, 2000, "high", fs=SR, output="sos"), x); w = int(.05 * SR)
    busy = env > .004
    for c in C["cues"]:
        i = int(max(0, c["t"]) * SR); busy[i:i + int(.6 * SR)] = True
    ps = [np.sqrt(np.mean(hf[i:i + w] ** 2)) for i in range(0, len(hf) - w, w) if not busy[i:i + w].any()]
    q = np.sort([np.sqrt(np.mean(hf[i:i + w] ** 2)) for i in range(0, len(hf) - w, w)])
    fl = 20 * np.log10((np.median(ps) if len(ps) > 3 else np.median(q[:max(3, len(q) // 20)])) + 1e-9)
    rep = dict(lufs=float(r["output_i"]), dbtp=float(r["output_tp"]), lra=float(r["output_lra"]), norm=r["normalization_type"], pause_floor_gt2k=round(float(fl), 1),
               pause_windows=len(ps), sfx_cues=len(C["cues"]), ambience="55-165 Hz tonal, LP 380 Hz, -40 dBFS", music=bool(C.get("music")), fish_model=T["fish_model"], words=T["words"], wpm=T["wpm"])
    (W / "mix_report.json").write_text(json.dumps(rep, indent=1)); print(json.dumps(rep))


# ---------------------------------------------------------------- v3: layered, keyframe-locked sound design
def shape(x, a, b): return fade(x, a, b)
def L_sub(d=.9, hi=90, lo=45, k=5): return thump(d, hi, lo, k)
def L_mid(d=.35, k=16): t = tt(d); return fade(np.tanh(2.5 * bp(rng.standard_normal(len(t)), 200, 1200) * np.exp(-t * k)), .001, .05)
def L_tick(d=.05, k=120): t = tt(d); return fade(lp(bp(rng.standard_normal(len(t)), 2000, 5200), 6000) * np.exp(-t * k), .0006, .02)
def L_tail(d=1.6, k=2.6): t = tt(d); return fade(lp(rng.standard_normal(len(t)), 260) * np.exp(-t * k), .02, .4)
def L_gravel(d=.32): return rock(d)
def L_cloth(d=.30): t = tt(d); return fade(bp(rng.standard_normal(len(t)), 350, 2300) * np.sin(np.pi * t / d) ** 2 * (.6 + .4 * np.sin(2 * np.pi * 17 * t)), .02, .05)
def L_armor(f=640, d=.38): t = tt(d); return fade(sum(a * np.sin(2 * np.pi * f * r * t + r) * np.exp(-t * k) for r, a, k in ((1, 1, 16), (1.71, .6, 22), (2.43, .45, 30), (3.9, .2, 42))), .001, .05)
def L_creak(d=.28): t = tt(d); f = 130 + 60 * t / d; return fade(lp(signal.sawtooth(2 * np.pi * np.cumsum(f) / SR), 1100) * (np.sin(2 * np.pi * 31 * t) > .1) * np.sin(np.pi * t / d), .01, .05)
def L_swellup(d=.9, f=73.4): t = tt(d); u = t / d; return fade((sum(np.sin(2 * np.pi * f * r * t * (1 + .02 * u)) for r in (1, 1.5, 2, 3)) / 4 + .30 * bp(rng.standard_normal(len(t)), 300, 2400)) * u ** 2.6, .02, .012)
LAY = dict(sub=(L_sub, .62), mid=(L_mid, .34), tick=(L_tick, .20), tail=(L_tail, .22), gravel=(L_gravel, .22), cloth=(L_cloth, .10), armor=(L_armor, .07), creak=(L_creak, .08), swellup=(L_swellup, .30), **SYN)


def real_fx(cues, N):
    """Recorded clips only (assets/sfx/catalog.json). A missing file stops the mix: there is no synthetic fallback."""
    root = Path(__file__).resolve().parent.parent; cat = {c["id"]: c for c in json.loads((root / "assets/sfx/catalog.json").read_text())["clips"]}; cache = {}; fx = np.zeros((N, 2)); used = []
    for c in cues:
        k = c["id"]
        if k not in cache: cache[k] = load(root / cat[k]["file"])
        pit = c.get("pit", 1); need = int(c["d"] * SR); y = cache[k][int(c["ss"] * SR):]
        if c.get("end") and not c.get("rev") and not c.get("raw"):                    # riser: stop at the loudest point of the clip
            e = np.convolve(np.abs(cache[k]), np.ones(960) / 960, "same"); q = int(np.argmax(e)); y = cache[k][max(0, q - int(need * pit)):q]
        elif not c.get("raw"):                                                         # hit: put the attack exactly on the frame
            h = np.abs(y[:int(.12 * SR)]); y = y[max(0, int(np.argmax(h > .3 * h.max())) - int(.002 * SR)):]
        y = y[:int(need * pit)]
        if len(y) < 100: raise SystemExit(f"empty cue {c}")
        if pit != 1: y = np.interp(np.arange(0, len(y) - 1, pit), np.arange(len(y)), y)
        if c.get("rev"): y = y[::-1]
        y = y - y.mean()
        for kind, f in (("high", c.get("hp")), ("low", c.get("lp"))):
            if f: y = signal.sosfilt(signal.butter(2, f, kind, fs=SR, output="sos"), y)
        rise = c.get("end"); y = fade(y, min(c.get("atk", len(y) / SR * .7 if rise else .0015), len(y) / SR * .9), min(c.get("rel", .012 if rise else min(.4, len(y) / SR * .45)), len(y) / SR * .9)); y *= c["g"] / (np.abs(y).max() + 1e-9)
        i = int(c["t"] * SR) - (len(y) if rise else 0)
        if i < 0: y = y[-i:]; i = 0
        y = y[:max(0, N - i)]; p = np.linspace(c["pan"], c.get("pan2", c["pan"]), len(y)); fx[i:i + len(y), 0] += y * np.cos((p + 1) * np.pi / 4) * 1.3; fx[i:i + len(y), 1] += y * np.sin((p + 1) * np.pi / 4) * 1.3; used.append(cat[k]["file"])
    r = np.random.default_rng(3); L = int(.5 * SR); u = np.arange(L) / SR                  # one shared stone-hall space for every clip, different left and right
    for ch in (0, 1):
        ir = signal.sosfilt(signal.butter(2, [220, 4200], "band", fs=SR, output="sos"), r.standard_normal(L) * np.exp(-u * 11) * (u > .012)); ir /= np.sqrt((ir ** 2).sum()); fx[:, ch] += .16 * signal.fftconvolve(fx.mean(1), ir)[:N]
    return fx, sorted(set(used))


def cmd_mix3(a):
    """VO | SFX layers with moving pan | drone + pulse arc | pre-impact dips | two-pass linear loudnorm"""
    W = Path(a.work); T = json.loads((W / "timeline.json").read_text()); C = json.loads((W / "sfx_markers.json").read_text()); D = C["duration"]; N = int(D * SR); vo = np.zeros(N); fx = np.zeros((N, 2)); n15 = int(.015 * SR); t = np.arange(N) / SR
    for L in T["lines"]:
        x = load(L["wav"]); x[:n15] *= np.linspace(0, 1, n15); x[-n15:] *= np.linspace(1, 0, n15); i = int(L["start"] * SR); x = x[:N - i]; vo[i:i + len(x)] += x * 10 ** (C.get("vo_arc", {}).get(L["id"], 0) / 20)
    vo *= .16 / np.sqrt(np.mean(vo[np.abs(vo) > .01] ** 2)); peak_ev = np.zeros(N)
    real = getattr(a, "real", None); files = []
    if real:
        C["layers"] = json.loads(Path(real).read_text())["cues"]; fx, files = real_fx(C["layers"], N)
    for c in [] if real else C["layers"]:
        f, g = LAY[c["layer"]]; x = f(*c.get("a", [])); x = x / (np.max(np.abs(x)) + 1e-9) * g * c.get("g", 1); i = int(c["t"] * SR)
        if i < 0: x = x[-i:]; i = 0
        x = x[:max(0, N - i)]; p0 = c.get("pan", 0); p = np.linspace(p0, c.get("pan_to", p0), len(x)); fx[i:i + len(x), 0] += x * np.cos((p + 1) * np.pi / 4) * 1.3; fx[i:i + len(x), 1] += x * np.sin((p + 1) * np.pi / 4) * 1.3
    env = np.sqrt(np.maximum(signal.sosfiltfilt(signal.butter(2, 5, "low", fs=SR, output="sos"), vo ** 2), 0)); sp = np.clip(env / .07, 0, 1)
    arc = np.interp(t, *zip(*C["arc"])); ph = 2 * np.pi * np.cumsum(np.interp(t, *zip(*C["bpm"])) / 60) / SR; beat = np.exp(-((ph % (2 * np.pi)) / (2 * np.pi)) * 6.5) + .55 * np.exp(-(((ph - .55 * np.pi) % (2 * np.pi)) / (2 * np.pi)) * 8) * (((ph - .55 * np.pi) % (2 * np.pi)) < np.pi)
    beat = signal.sosfiltfilt(signal.butter(2, 40, "low", fs=SR, output="sos"), beat); root = np.interp(t, *zip(*C["root"])); pr = 2 * np.pi * np.cumsum(root) / SR; bed = np.zeros((N, 2))
    for ch, dt in ((0, .9985), (1, 1.0015)):
        drone = np.sin(pr * dt) + .55 * np.sin(1.5 * pr * dt + 1 + 1.4 * ch) * (1 + .3 * np.sin(2 * np.pi * .13 * t)) + .30 * np.sin(2 * pr * dt) + .16 * arc * np.sin(3 * pr * dt); pulse = np.sin(pr) * beat + .35 * np.sin(2 * pr) * beat; bed[:, ch] = arc * (.022 * drone + .070 * pulse)
    if C.get("music"):
        pad = np.zeros((N, 2))
        for t0, t1, fs_ in C["music"]:
            i, j = int(t0 * SR), min(N, int(t1 * SR)); u = np.arange(j - i) / SR; d = u[-1]; e = np.minimum(1, u / .8) * np.minimum(1, (d - u) / .8)
            for k, f in enumerate(fs_):
                for ch in (0, 1): q = f * (1 + (.002 if ch else -.002) * (k + 1)); pad[i:j, ch] += e * (np.sin(2 * np.pi * q * u + ch * 1.7 * k) + .35 * np.sin(4 * np.pi * q * u) + .12 * np.sin(6 * np.pi * q * u)) / (k + 1.5)
        pad = signal.sosfilt(signal.butter(2, 1400, "low", fs=SR, output="sos"), pad, axis=0); bed += pad * (.026 / (np.sqrt(np.mean(pad ** 2)) + 1e-9)) * (.35 + .65 * arc)[:, None]
    duck = 10 ** (-7.0 / 20); bed *= (1 - (1 - duck) * sp)[:, None]; fx *= (1.5 - .75 * sp)[:, None]
    if real:                                                                                # second, faster duck only where words live (0.7-5.5 kHz): lows keep their weight
        q = np.convolve(np.abs(vo) > .012, np.ones(int(.09 * SR)), "same") > 0; q = signal.sosfiltfilt(signal.butter(2, 14, "low", fs=SR, output="sos"), q.astype(float)).clip(0, 1)
        fx -= signal.sosfiltfilt(signal.butter(2, [700, 5500], "band", fs=SR, output="sos"), fx, axis=0) * (.62 * q)[:, None]
    g = np.ones(N)
    for t0, t1 in C["dips"]: g[int(max(0, t0) * SR):int(t1 * SR)] = .03
    k = int(.012 * SR); g = np.convolve(np.pad(g, k, mode="edge"), np.hanning(2 * k + 1) / np.hanning(2 * k + 1).sum(), "valid")[:N]
    for t0, t1 in C["dips"]: g[int(t1 * SR):int((t1 + .02) * SR)] = 1
    mix = vo[:, None] + (fx + bed) * g[:, None]; e = int(.30 * SR); mix[-e:] *= np.linspace(1, 0, e)[:, None]; mix = np.tanh(mix * 1.05) / 1.05; raw = W / ("raw_real.wav" if real else "raw.wav"); wavfile.write(raw, SR, mix.astype(np.float32))
    if real: wavfile.write(W / "stem_sfx_real.wav", SR, (fx * g[:, None]).astype(np.float32)); wavfile.write(W / "stem_vo.wav", SR, vo.astype(np.float32))
    pre = "alimiter=limit=0.93:attack=2:release=60:level=false"; LN = "loudnorm=I=-15.0:TP=-1.2:LRA=9"; m = json.loads(re.findall(r"\{[^{}]+\}", sh(["ffmpeg", "-hide_banner", "-i", str(raw), "-af", f"{pre},{LN}:print_format=json", "-f", "null", "-"]))[-1])
    o = sh(["ffmpeg", "-y", "-hide_banner", "-i", str(raw), "-af", f"{pre},{LN}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true:print_format=json", "-ar", str(SR), "-c:a", "pcm_s24le", a.out]); r = json.loads(re.findall(r"\{[^{}]+\}", o)[-1])
    st = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", a.out, "-f", "f32le", "-"], capture_output=True).stdout, np.float32).reshape(-1, 2); x = st.mean(1); hf = signal.sosfilt(signal.butter(4, 2000, "high", fs=SR, output="sos"), x); w = int(.05 * SR); busy = env > .004
    for c in [] if real else C["layers"]: i = int(max(0, c["t"]) * SR); busy[i:i + int(.6 * SR)] = True
    if real: busy |= np.convolve(np.abs(fx * g[:, None]).max(1) > .003, np.ones(int(.1 * SR)), "same")[:len(busy)] > 0      # recorded tails are longer: use the stem itself
    db = lambda q: 20 * np.log10(np.sqrt(np.mean(q ** 2)) + 1e-9); n = min(len(hf), N); ps = [db(hf[i:i + w]) for i in range(0, n - w, w) if not busy[i:i + w].any()]; q = np.sort([db(hf[i:i + w]) for i in range(0, n - w, w)]); fl = np.median(ps) if len(ps) > 3 else np.median(q[:max(3, len(q) // 20)])
    dips = [round(float(db(x[int((t1 + .005) * SR):int((t1 + .12) * SR)]) - db(x[int((t0 + .03) * SR):int((t1 - .02) * SR)])), 1) for t0, t1 in C["dips"]]
    corr = float(np.corrcoef(st[:, 0], st[:, 1])[0, 1]); secs = [db(x[int(q0 * SR):int((q0 + 1) * SR)]) for q0 in range(int(D))]
    rep = dict(lufs=float(r["output_i"]), dbtp=float(r["output_tp"]), lra=float(r["output_lra"]), norm=r["normalization_type"], pause_floor_gt2k=round(float(fl), 1), pause_windows=len(ps), sfx_layers=len(C["layers"]), sfx_events=len({c["event"] for c in C["layers"]}), layers_per_s=round(len(C["layers"]) / D, 2), dips=len(C["dips"]), dip_contrast_db=dips, stereo_corr=round(corr, 3), duck_db=-7.0, music="drone + pulse arc", fish_model=T["fish_model"], words=T["words"], wpm=T["wpm"])
    if real: rep.update(sfx_source="recorded, CC0 (FSD50K)", recorded_files=len(files), synthetic_sfx_layers=0)
    (W / ("mix_report_real.json" if real else "mix_report.json")).write_text(json.dumps(rep, indent=1)); print(json.dumps(rep))


if __name__ == "__main__":
    p = argparse.ArgumentParser(); s = p.add_subparsers(dest="c", required=True)
    v = s.add_parser("vo"); v.add_argument("--script", required=True); v.add_argument("--work", required=True); v.set_defaults(f=cmd_vo)
    m = s.add_parser("mix"); m.add_argument("--work", required=True); m.add_argument("--out", required=True); m.set_defaults(f=cmd_mix)
    m = s.add_parser("mix3"); m.add_argument("--work", required=True); m.add_argument("--out", required=True); m.add_argument("--real", help="cue sheet JSON: recorded clips replace every synthetic SFX"); m.set_defaults(f=cmd_mix3)
    a = p.parse_args(); a.f(a)
