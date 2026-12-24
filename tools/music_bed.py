"""Clean ducked music bed (pitched synth notes only, no noise sources) under voice + SFX, two-pass linear loudnorm, optional copy-only remux.

music_bed.py <PROD> [--remux]
Reads  public/audio/voice.wav, audio/vo_words.json, audio/mix_plan.json (engine audio.py SFX plan) and audio/music.json:
       {"progression": ["Am", "F", ...one chord per bar, 4 beats], "melody": {"8": [72, 76, 77], ...bar: up to 3 MIDI notes}, "rest_for": ["cue id prefix", ...]}
Writes audio/mix.wav (first run keeps the old one as mix_no_music.wav); --remux also swaps the audio of final.mp4 and final_phone.mp4 with -c:v copy.
"""
import json, os, shutil, subprocess, sys
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfiltfilt
SR = 48000; P = Path(sys.argv[1]).resolve(); T = Path(f"/tmp/music_bed_{P.name}"); T.mkdir(exist_ok=True)
sys.path.insert(0, os.path.expanduser("~/tools/stickman-engine/.claude/skills/claude-3d-animated-shorts/engine/production"))
import audio as eng
W = json.load(open(P / "audio/vo_words.json")); plan = json.load(open(P / "audio/mix_plan.json")); DUR = plan["duration"]; N = round(DUR * SR)
M = json.load(open(P / "audio/music.json")); PROG = M["progression"]; TUNE = {int(k): v for k, v in M.get("melody", {}).items()}
BARS = len(PROG); B = DUR / (BARS * 4)  # whole bars, so the bed loops with the video
DUCK_DB, BED_LUFS = -5.75, -26.0
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
bed = np.zeros((N, 2))

def add(t, x, g, pan):
    i = (int(t * SR) + np.arange(len(x))) % N  # tails wrap to the start for a seamless loop
    bed[i] += x[:, None] * g * np.sqrt([1 - pan, 1 + pan])
def note(m, d, dec, harm, a=.004):
    n = int(d * SR); t = np.arange(n) / SR
    x = sum(g * np.sin(2 * np.pi * hz(m) * k * t) * np.exp(-t * (1 + .5 * (k - 1)) / dec) for k, g in harm)
    return x * np.minimum(t / a, 1) * np.minimum((d - t) / .04, 1)
PLUCK, BASS, BELL = ((1, 1), (2, .45), (3, .22), (4, .1)), ((1, 1), (2, .5), (3, .2)), ((1, 1), (2.76, .22), (4, .1))
def pad(m, d):
    n = int(d * SR); t = np.arange(n) / SR
    return sum(np.sin(2 * np.pi * hz(m) * (1 + c) * t) + .3 * np.sin(4 * np.pi * hz(m) * (1 + c) * t) for c in (-.0012, .0012)) * np.minimum(t / .5, 1) * np.minimum((d - t) / .6, 1)
def thump():
    t = np.arange(int(.22 * SR)) / SR; return np.sin(2 * np.pi * (52 * t + 1.6 * (1 - np.exp(-t / .03)))) * np.exp(-t / .07) * np.minimum(t / .004, 1) * np.minimum((.22 - t) / .02, 1)

CH = {"Em": (40, 55, 59, 64), "Am": (45, 57, 60, 64), "F": (41, 57, 60, 65), "E": (40, 56, 59, 64), "Dm": (38, 57, 62, 65), "C": (48, 55, 60, 64), "G": (43, 55, 59, 62)}
rests = [(c["start"] / 30, c["end"] / 30) for c in plan["tracks"]["audio"] if c["id"].startswith(tuple(M.get("rest_for", ())))]
free = lambda t: not any(a - .15 < t < b for a, b in rests)  # stay out of the way of melodic cues
for b, name in enumerate(PROG):
    t0 = b * 4 * B; root, *tri = CH[name];
    for m in tri: add(t0, pad(m, 4 * B + .6), .07, (-.12, .08, .12)[tri.index(m)])
    for beat, m in ((0, root), (2, root + 7 if root < 43 else root - 5)):
        if free(t0 + beat * B): add(t0 + beat * B, note(m, 1.0, .35, BASS, .008), .5, 0); add(t0 + beat * B, thump(), .3, 0)
    for k, i in enumerate((None, 0, 1, 2, None, 1, 2, 1)):  # sneaky off-beat pizzicato
        t = t0 + k * B / 2
        if i is not None and free(t): add(t, note(tri[i] + 12, .5, .13, PLUCK), .30 if k % 2 else .22, -.18 if k % 2 else .15)
    for m, beat in zip(TUNE.get(b, ()), (0, 1.5, 3)):
        t = t0 + beat * B
        if free(t): add(t, note(m, 1.4, .4, BELL), .17, .18)
dry = bed.copy()
for d, g in ((.031, .10), (.047, .08), (.083, .06), (.131, .04)): bed += g * np.roll(dry[:, ::-1], int(d * SR), 0)  # short room taps
bed = sosfiltfilt(butter(2, 4500, "low", fs=SR, output="sos"), np.tile(bed, (3, 1)), axis=0)[N:2 * N]

def wav(path, x, codec="pcm_f32le"):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", codec, str(path)], input=x.astype("<f4").tobytes(), check=True)
def ln(f, extra=""):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(f), "-af", f"loudnorm=I=-15.0:TP=-1.2:LRA=9{extra}:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    return json.loads(r[r.rindex("{"):r.rindex("}") + 1])
wav(T / "bed.wav", bed); bed *= 10 ** ((BED_LUFS - float(ln(T / "bed.wav")["input_i"])) / 20)
on = np.zeros(N); spans = []
for w in W:
    if spans and w["s"] - spans[-1][1] < .15: spans[-1][1] = w["e"]
    else: spans.append([w["s"], w["e"]])
tt = np.arange(N) / SR
for s, e in spans: on = np.maximum(on, np.clip(np.minimum((tt - s + .06) / .06, (e + .20 - tt) / .20), 0, 1))
bed *= 10 ** (DUCK_DB * (.5 - .5 * np.cos(np.pi * on)) / 20)[:, None]
fg = np.asarray(eng.mix_plan(plan, P / "audio", P / "public/audio/voice.wav", include_music=False, sfx_mode="minimal"), float)
fg = np.pad(fg, ((0, max(0, N - len(fg))), (0, 0)))[:N]
v0 = float(ln(P / "public/audio/voice.wav")["input_i"]); bed *= 10 ** ((v0 + 15) / 20)  # BED_LUFS holds when the voice sits at -15
raw, src, new = T / "raw.wav", T / "lim.wav", T / "mix.wav"; wav(raw, fg + bed)
gain = -15 - float(ln(raw)["input_i"]); lim = min(1, 10 ** ((-1.9 - gain) / 20))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", f"aresample=192000,alimiter=limit={lim:.5f}:attack=2:release=40:level=false:latency=true,aresample={SR}", "-c:a", "pcm_f32le", str(src)], check=True)
m = ln(src); par = f":measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
mode = ln(src, par)["normalization_type"]; assert mode == "linear", mode
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-af", f"loudnorm=I=-15.0:TP=-1.2:LRA=9{par},aresample={SR}", "-t", f"{DUR:.6f}", "-ar", str(SR), "-c:a", "pcm_s24le", str(new)], check=True)
f = ln(new); print(mode, "mix LUFS", f["input_i"], "dBTP", f["input_tp"], "voice.wav LUFS", v0)

def read(p): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], check=True, stdout=subprocess.PIPE).stdout, "<f4").reshape(-1, 2).astype(float)[:N]
dB = lambda x: 20 * np.log10(np.sqrt(np.mean(np.square(x))) + 1e-12)
cues = [(c["start"] / 30, c["end"] / 30) for c in plan["tracks"]["audio"]]
gaps = [(a["e"] + .03, c["s"] - .03) for a, c in zip(W, W[1:]) if c["s"] - a["e"] >= .15 and not any(s < c["s"] and e > a["e"] for s, e in cues)]
sp = np.zeros(N, bool)
for w in W: sp[int(w["s"] * SR):int(w["e"] * SR)] = 1
def gap_report(name, y):
    y = y[:N]; y = np.pad(y, ((0, N - len(y)), (0, 0))); pre = fg + bed
    hi = sosfiltfilt(butter(8, 8000, "high", fs=SR, output="sos"), y, axis=0); q = np.concatenate([np.arange(int(a * SR), int(b * SR)) for a, b in gaps])
    g = (pre[q] * y[q]).sum() / (pre[q] ** 2).sum()
    print(f"{name}: {len(gaps)} gaps | level (music) {dB(y[q]):.1f} dBFS | above 8 kHz {dB(hi[q]):.1f} | left after removing voice+SFX+music {dB(y[q] - g * pre[q]):.1f}")
print(f"speech: voice {dB(fg[sp]):.1f}, music {dB(bed[sp]):.1f} dBFS -> voice leads by {dB(fg[sp]) - dB(bed[sp]):.1f} dB | bed L/R balance {dB(bed[:, 0]) - dB(bed[:, 1]):+.2f} dB")
gap_report("mix.wav", read(new))
keep = P / "audio/mix_no_music.wav"
if not keep.exists(): shutil.copyfile(P / "audio/mix.wav", keep)
shutil.copyfile(new, P / "audio/mix.wav")
if "--remux" in sys.argv:
    vmd5 = lambda p: subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-map", "0:v", "-c", "copy", "-f", "md5", "-"], capture_output=True, text=True, check=True).stdout.strip()
    for n in ("final.mp4", "final_phone.mp4"):
        out = T / n; old = vmd5(P / n)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(P / n), "-i", str(new), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-shortest", str(out)], check=True)
        assert vmd5(out) == old, "video stream changed"
        r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(out), "-map", "0:a", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Summary:")[1].split()
        lufs, tp = float(r[r.index("I:") + 1]), float(r[r.index("Peak:") + 1]); assert abs(lufs + 15) < .3 and tp <= -1.2, (lufs, tp)
        gap_report(n, read(out)); shutil.copyfile(out, P / n); assert vmd5(P / n) == old
        pr = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v", "-show_entries", "stream=nb_read_packets,duration", "-of", "csv=p=0", str(P / n)], capture_output=True, text=True).stdout.strip()
        print(n, "LUFS", lufs, "dBTP", tp, "| video identical, dur,frames", pr, "| bytes", (P / n).stat().st_size)
