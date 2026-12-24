"""Fish Audio narration + faster-whisper alignment with the anti-static voice chain.

gen_voice.py <PROD>   reads <PROD>/script.txt (one sentence per line), writes public/audio/{voice.wav,words.json} and audio/vo_words.json
Env: FISH_API_KEY and FISH_VOICE_ID (required, never commit them), RATE (words/s), GAP (s between lines).
Needs ffmpeg, numpy, requests, faster-whisper and ~/tools/ricks-clip-skill (align_tokens, norm_word only).
"""
from difflib import SequenceMatcher
import json, os, re, subprocess, sys
from pathlib import Path
import numpy as np, requests
sys.path.insert(0, os.path.expanduser("~/tools/ricks-clip-skill/skills/ricks-clips-animation/assets/starter/scripts"))
from gen_voice import align_tokens, norm_word
from faster_whisper import WhisperModel

SR = 48000
PROD = Path(sys.argv[1]).resolve()
OUT = PROD / "public/audio"; CACHE = OUT / "_lines_fish"; CACHE.mkdir(parents=True, exist_ok=True)
REF = os.environ["FISH_VOICE_ID"]
RATE = float(os.environ.get("RATE", "3.95"))
GAP = float(os.environ.get("GAP", "0.24"))
LEAD, TAIL = 0.08, 0.22
HOOK_MAX = {0: 1.55, 1: 1.50}
lines = [l.strip() for l in (PROD / "script.txt").read_text().splitlines() if l.strip()]
models_used = set()

def tts(i, text):
    mp3, meta = CACHE / f"{i:02d}.mp3", CACHE / f"{i:02d}.json"
    if mp3.exists() and meta.exists() and json.loads(meta.read_text())["text"] == text:
        models_used.add(json.loads(meta.read_text())["model"]); return mp3
    for model in ("s2-pro", "s2.1-pro-free"):
        r = requests.post("https://api.fish.audio/v1/tts", timeout=45,
            headers={"Authorization": "Bearer " + os.environ["FISH_API_KEY"], "Content-Type": "application/json", "model": model},
            json={"text": text, "reference_id": REF, "format": "mp3", "normalize": True, "latency": "normal",
                  "temperature": 0.58, "top_p": 0.68, "prosody": {"speed": 1.16}})
        if r.status_code == 402: print("402 on", model, flush=True); continue
        r.raise_for_status(); break
    else: raise SystemExit("Fish Audio: 402 on both models")
    mp3.write_bytes(r.content); meta.write_text(json.dumps({"text": text, "model": model})); models_used.add(model)
    return mp3

def decode(src, af):
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", str(src), "-af", af, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], check=True, stdout=subprocess.PIPE).stdout
    return np.frombuffer(b, "<f4").astype(float)

def pcm16(p):
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], check=True, stdout=subprocess.PIPE).stdout
    return np.frombuffer(b, "<f4").copy()

def save(path, st):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_s24le", str(path)], input=st.astype("<f4").tobytes(), check=True)

TRIM = "silenceremove=start_periods=1:start_threshold=-55dB:start_silence=0.03,areverse,silenceremove=start_periods=1:start_threshold=-55dB:start_silence=0.05,areverse"
w = WhisperModel("small", device="cpu", compute_type="int8")
segs = []
def bounds(x):
    """Acoustic onset/offset: first/last 10 ms frame above -38 dB relative to the line's loud level."""
    h = SR // 100; r = np.sqrt((x[:len(x)//h*h].reshape(-1, h) ** 2).mean(1)); on = np.where(r > np.percentile(r, 95) * 10 ** (-38 / 20))[0]
    return on[0] * h, (on[-1] + 1) * h
for i, text in enumerate(lines):
    mp3 = tts(i, text); n = len(text.split())
    raw = len(decode(mp3, TRIM)) / SR
    tempo = max(1.0, min(1.22, raw / min(n / RATE, HOOK_MAX.get(i, 99))))
    x = decode(mp3, f"{TRIM},atempo={tempo:.4f},highpass=f=75,afftdn=nr=8:nf=-45:tn=1,lowpass=f=15000,acompressor=threshold=-17dB:ratio=2.4:attack=4:release=55,aresample={SR}").copy()
    f = int(.015 * SR); o, z = bounds(x); x = x[max(0, o - f):z + 2 * f].copy()
    x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f)
    fit = CACHE / f"{i:02d}_fit.wav"; save(fit, np.repeat(x[:, None], 2, 1))
    pad = 0.4; y = np.concatenate([np.zeros(int(pad * 16000), "f4"), pcm16(fit), np.zeros(int(pad * 16000), "f4")])
    best = (-1, [])
    for prompt in (text, None):  # keep whichever pass matches the script; guards against Whisper hallucinations
        sg, _ = w.transcribe(y, language="en", initial_prompt=prompt, word_timestamps=True)
        rw = [(q.word.strip(), max(0, q.start - pad), max(0, q.end - pad)) for s in sg for q in (s.words or [])]
        sim = SequenceMatcher(None, [norm_word(t) for t in text.split()], [norm_word(q[0]) for q in rw]).ratio()
        if sim > best[0]: best = (sim, rw)
        if sim > .95: break
    sim, rw = best
    al = align_tokens(text.split(), rw, len(x) / SR)
    al[0]["s"] = min(al[0]["s"], .015); al[-1]["e"] = len(x) / SR - .03
    for k in range(len(al) - 1):  # shorten long inner pauses, cutting only the quiet middle
        cut = al[k + 1]["s"] - al[k]["e"] - .34
        if cut > .02:
            m = int((al[k]["e"] + al[k + 1]["s"]) / 2 * SR); c = int(cut * SR); q = int(.008 * SR)
            l, r = x[:m - c // 2].copy(), x[m + c // 2:].copy(); l[-q:] *= np.linspace(1, 0, q); r[:q] *= np.linspace(0, 1, q)
            x = np.concatenate([l, r])
            for t in al[k + 1:]: t["s"] -= cut; t["e"] -= cut
    segs.append((x, al)); print(f"[{i:02d}] raw={raw:.2f} fit={len(x)/SR:.2f} tempo={tempo:.3f} match={sim:.2f} heard: {' '.join(q[0] for q in rw)}", flush=True)

pieces, words, spans, pos = [], [], {}, 0
def put(k): pieces.append(np.zeros(k))
for i, (x, al) in enumerate(segs):
    on = int(al[0]["s"] * SR)
    target = LEAD if i == 0 else words[-1]["e"] + (.16 if i == 1 else GAP)
    start = max(pos, int(target * SR) - on)
    put(start - pos); pieces.append(x); t0 = start / SR; pos = start + len(x)
    for q in al: words.append({"w": q["w"], "s": t0 + q["s"], "e": t0 + q["e"], "line": f"L{i+1:02d}"})
    spans[f"L{i+1:02d}"] = [t0, pos / SR]
for a, b in zip(words, words[1:]):
    b["s"] = max(b["s"], a["s"] + .05); a["e"] = min(a["e"], b["s"])
frames = int(np.ceil((max(pos / SR, words[-1]["e"]) + TAIL) * 30)); dur = frames / 30
v = np.concatenate(pieces); v = np.pad(v, (0, int(round(dur * SR)) - len(v)))
pk = np.abs(v).max(); v *= min(1, .89 / pk)
save(OUT / "voice.wav", np.repeat(v[:, None], 2, 1))
for q in words: q["s"], q["e"] = round(q["s"], 3), round(q["e"], 3); q["startMs"], q["endMs"] = round(q["s"] * 1000), round(q["e"] * 1000)
json.dump({"voice": "fish-audio", "model": "+".join(sorted(models_used)), "durationSec": round(dur, 4), "totalFrames": frames,
  "lines": {k: {"s": round(a, 3), "e": round(b, 3), "f0": round(a * 30), "f1": round(b * 30)} for k, (a, b) in spans.items()}, "words": words}, open(OUT / "words.json", "w"), indent=1)
(PROD / "audio").mkdir(exist_ok=True)
json.dump([{"w": q["w"], "s": q["s"], "e": q["e"]} for q in words], open(PROD / "audio/vo_words.json", "w"), indent=0)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(OUT / "voice.wav"), "-b:a", "192k", str(PROD / "audio/voice_preview.mp3")], check=True)

S, cur = [], []
for q in words:
    cur.append(q)
    if re.search(r"[.!?][\"')]*$", q["w"]): S.append(cur); cur = []
g = np.array([b["s"] - a["e"] for a, b in zip(words, words[1:])]); L = [len(s) for s in S]
print(f"dur={dur:.3f} frames={frames} words={len(words)} wpm={60*len(words)/dur:.1f} wps={len(words)/dur:.2f} sents={len(S)} spm={60*len(S)/dur:.1f} median={np.median(L)} lead={words[0]['s']} tail={dur-words[-1]['e']:.3f} pauses/min={60*(g>=.15).sum()/dur:.1f} maxgap={g.max():.3f} model={models_used}")
for i, d in enumerate(g):
    if d >= .30: print("gap", round(d, 3), words[i]["w"], "->", words[i+1]["w"], words[i]["e"])
for q in (k for k in words if k["line"] in spans and k is next(z for z in words if z["line"] == k["line"])): print(q["line"], q["s"], q["w"])
