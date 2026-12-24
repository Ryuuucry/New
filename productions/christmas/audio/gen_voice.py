"""Fish Audio narration + faster-whisper alignment (gen_voice.py logic, anti-static chain)."""
import json, os, re, subprocess
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
from pathlib import Path
import numpy as np, requests
from faster_whisper import WhisperModel

SR = 48000
PROD = Path(__file__).resolve().parent.parent
OUT = PROD / "public/audio"; CACHE = OUT / "_lines_fish"; CACHE.mkdir(parents=True, exist_ok=True)
REF = "b0204e37cbc94a16954c78697b844af2"
RATE, GAP, HOOK_GAP, LEAD, TAIL = 3.95, 0.24, 0.16, 0.08, 0.22
TAKES = {0: 8, 1: 6}; HOOK_MAX = {0: 1.72, 1: 1.40}
TRIM = "silenceremove=start_periods=1:start_threshold=-55dB:start_silence=0.03,areverse,silenceremove=start_periods=1:start_threshold=-55dB:start_silence=0.05,areverse"
lines = [l.strip() for l in (PROD / "script.txt").read_text().splitlines() if l.strip()]
norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())

def tts(job):
    i, k = job; text = lines[i]; mp3 = CACHE / f"{i:02d}_{k}.mp3"; meta = mp3.with_suffix(".json")
    if mp3.exists() and meta.exists() and json.loads(meta.read_text())["text"] == text: return
    for model in ("s2-pro", "s2.1-pro-free"):
        r = requests.post("https://api.fish.audio/v1/tts", timeout=45,
            headers={"Authorization": "Bearer " + os.environ["FISH_API_KEY"], "Content-Type": "application/json", "model": model},
            json={"text": text, "reference_id": REF, "format": "mp3", "normalize": True, "latency": "normal",
                  "temperature": 0.58, "top_p": 0.68, "prosody": {"speed": 1.16}})
        if r.status_code == 402: print("402 on", model, flush=True); continue
        r.raise_for_status(); break
    else: raise SystemExit("Fish Audio: 402 on both models")
    mp3.write_bytes(r.content); meta.write_text(json.dumps({"text": text, "model": model}))

def decode(src, af="anull", sr=SR):
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", str(src), "-af", af, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], check=True, stdout=subprocess.PIPE).stdout
    return np.frombuffer(b, "<f4").copy()

def save(path, mono):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_s24le", str(path)],
                   input=np.repeat(mono[:, None], 2, 1).astype("<f4").tobytes(), check=True)

def bounds(x):
    """Acoustic onset/offset: first/last 10 ms frame above -38 dB relative to the line's loud level."""
    h = SR // 100; r = np.sqrt((x[:len(x)//h*h].reshape(-1, h) ** 2).mean(1)); on = np.where(r > np.percentile(r, 95) * 10 ** (-38 / 20))[0]
    return on[0] * h, (on[-1] + 1) * h

w = WhisperModel("small", device="cpu", compute_type="int8")
def hear(path, text):
    pad = .4; z = np.zeros(int(pad * 16000), "f4"); y = np.concatenate([z, decode(path, sr=16000), z]); best = (-1, [])
    for prompt in (text, None):  # guards against hallucinated transcripts
        sg, _ = w.transcribe(y, language="en", initial_prompt=prompt, word_timestamps=True)
        rw = [(q.word.strip(), max(0, q.start - pad), max(0, q.end - pad)) for s in sg for q in (s.words or [])]
        sim = SequenceMatcher(None, [norm(t) for t in text.split()], [norm(q[0]) for q in rw]).ratio()
        if sim > best[0]: best = (sim, rw)
        if sim > .95: break
    return best

def align(tok, rw, dur):
    """Exact script spelling on Whisper times; unmatched words are interpolated."""
    S = [None] * len(tok)
    for a, b, n in SequenceMatcher(None, [norm(t) for t in tok], [norm(q[0]) for q in rw], autojunk=False).get_matching_blocks():
        for k in range(n): S[a + k] = (rw[b + k][1], rw[b + k][2])
    out = []
    for i, t in enumerate(tok):
        if S[i] is None:
            j = next((j for j in range(i, len(tok)) if S[j]), len(tok)); lo = out[-1]["e"] if out else 0; hi = S[j][0] if j < len(tok) else dur
            for k in range(i, j): S[k] = (lo + (hi - lo) * (k - i) / (j - i), lo + (hi - lo) * (k - i + 1) / (j - i))
        s = max(S[i][0], out[-1]["s"] + .05 if out else 0); out.append({"w": t, "s": s, "e": max(s + .05, S[i][1])})
    return out

with ThreadPoolExecutor(3) as ex: list(ex.map(tts, [(i, k) for i in range(len(lines)) for k in range(TAKES.get(i, 1))]))
segs, models = [], set()
for i, text in enumerate(lines):
    def alen(p): a, b = bounds(decode(p, TRIM)); return (b - a) / SR
    takes = sorted((alen(p), p) for p in CACHE.glob(f"{i:02d}_?.mp3"))
    for raw, mp3 in takes:  # hook lines: shortest take that still transcribes correctly
        tempo = max(1.0, min(1.22, raw / min(len(text.split()) / RATE, HOOK_MAX.get(i, 99))))
        x = decode(mp3, f"{TRIM},atempo={tempo:.4f},highpass=f=75,afftdn=nr=8:nf=-45:tn=1,lowpass=f=15000,acompressor=threshold=-17dB:ratio=2.4:attack=4:release=55,aresample={SR}")
        f = int(.015 * SR); o, z = bounds(x); x = x[max(0, o - f):z + 2 * f].copy()
        x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f)
        fit = CACHE / f"{i:02d}_fit.wav"; save(fit, x); sim, rw = hear(fit, text)
        if sim > .9: break
    models.add(json.loads(mp3.with_suffix(".json").read_text())["model"])
    al = align(text.split(), rw, len(x) / SR); al[0]["s"] = min(al[0]["s"], .015); al[-1]["e"] = len(x) / SR - .03
    for k in range(len(al) - 1):  # shorten long inner pauses, cutting only the quiet middle
        cut = al[k + 1]["s"] - al[k]["e"] - .34
        if cut > .02:
            m = int((al[k]["e"] + al[k + 1]["s"]) / 2 * SR); c = int(cut * SR); q = int(.008 * SR)
            l, r = x[:m - c // 2].copy(), x[m + c // 2:].copy(); l[-q:] *= np.linspace(1, 0, q); r[:q] *= np.linspace(0, 1, q); x = np.concatenate([l, r])
            for t in al[k + 1:]: t["s"] -= cut; t["e"] -= cut
    segs.append((x, al)); print(f"[{i:02d}] takes={len(takes)} raw={raw:.2f} fit={len(x)/SR:.2f} tempo={tempo:.3f} match={sim:.2f} heard: {' '.join(q[0] for q in rw)}", flush=True)

pieces, words, spans, pos = [], [], {}, 0
for i, (x, al) in enumerate(segs):
    target = LEAD if i == 0 else words[-1]["e"] + (HOOK_GAP if i == 1 else GAP); start = max(pos, int((target - al[0]["s"]) * SR))
    pieces += [np.zeros(start - pos), x]; t0 = start / SR; pos = start + len(x)
    words += [{"w": q["w"], "s": t0 + q["s"], "e": t0 + q["e"], "line": f"L{i+1:02d}"} for q in al]; spans[f"L{i+1:02d}"] = (t0, pos / SR)
for a, b in zip(words, words[1:]): a["e"] = min(a["e"], b["s"])
frames = int(np.ceil((max(pos / SR, words[-1]["e"]) + TAIL) * 30)); dur = frames / 30
v = np.concatenate(pieces); v = np.pad(v, (0, int(round(dur * SR)) - len(v))); v *= min(1, .89 / np.abs(v).max()); save(OUT / "voice.wav", v)
for q in words: q["s"], q["e"] = round(q["s"], 3), round(q["e"], 3); q["startMs"], q["endMs"] = round(q["s"] * 1000), round(q["e"] * 1000)
json.dump({"voice": f"fish-audio:{REF}", "model": "+".join(sorted(models)), "durationSec": round(dur, 4), "totalFrames": frames,
  "lines": {k: {"s": round(a, 3), "e": round(b, 3), "f0": round(a * 30), "f1": round(b * 30)} for k, (a, b) in spans.items()}, "words": words}, open(OUT / "words.json", "w"), indent=1)
json.dump([{"w": q["w"], "s": q["s"], "e": q["e"]} for q in words], open(PROD / "audio/vo_words.json", "w"), indent=0)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(OUT / "voice.wav"), "-b:a", "192k", str(PROD / "audio/voice_preview.mp3")], check=True)

L, n = [], 0
for q in words:
    n += 1
    if re.search(r"[.!?][\"')]*$", q["w"]): L.append(n); n = 0
g = np.array([b["s"] - a["e"] for a, b in zip(words, words[1:])]); st = np.diff([q["s"] for q in words]); first = {q["line"]: q["s"] for q in reversed(words)}
print(f"dur={dur:.3f} frames={frames} words={len(words)} wpm={60*len(words)/dur:.1f} wps={len(words)/dur:.2f} sents={len(L)} spm={60*len(L)/dur:.1f} median={np.median(L)} nums={sum(bool(re.search(r'[0-9]', q['w'])) for q in words)} lead={words[0]['s']} tail={dur-words[-1]['e']:.3f} pauses/min={60*(g>=.15).sum()/dur:.1f} maxgap={g.max():.3f} minstep={st.min():.3f} model={sorted(models)}")
print("line1 end", words[5]["e"], "bridge", words[6]["s"], words[11]["e"], "rehook", first["L07"])
print("DONE", first)
