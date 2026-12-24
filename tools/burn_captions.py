"""Burn 1-2 word captions onto the cached master frames, then encode final.mp4 and final_phone.mp4.

burn_captions.py <PROD> <frame_cache_dir> <outdir> [--ass-only]
Encoding from the frame cache skips one lossy generation; audio is encoded once per file from audio/mix.wav.
"""
import json, re, subprocess, sys, time, wave
from pathlib import Path
D, C, O = map(Path, sys.argv[1:4]); O.mkdir(parents=True, exist_ok=True)
words = json.loads((D / "audio/vo_words.json").read_text())
clean = lambda w: re.sub(r'["\u201c\u201d,.:;]', "", w)
chunks, cur = [], []
for w in words:
    if cur and (len(cur) == 2 or re.search(r'[,.:;?!]"?$', cur[-1]["w"]) or w["s"] - cur[-1]["e"] > .25 or len(clean(cur[-1]["w"]) + clean(w["w"])) > 15):
        chunks.append(cur); cur = []
    cur.append(w)
chunks.append(cur)
with wave.open(str(D / "audio/mix.wav")) as wv:
    END = wv.getnframes() / wv.getframerate()
def ts(t):
    c = round(t * 100); return f"{c // 360000}:{c // 6000 % 60:02d}:{c // 100 % 60:02d}.{c % 100:02d}"
ass = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes
WrapStyle: 2
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Liberation Sans,128,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,12,0,5,40,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
for i, c in enumerate(chunks):
    a = 0 if i == 0 else c[0]["s"]; b = chunks[i + 1][0]["s"] if i + 1 < len(chunks) else END
    ass += f"Dialogue: 0,{ts(a)},{ts(b)},Cap,,0,0,0,,{{\\pos(540,1382)}}{' '.join(clean(w['w']) for w in c)}\n"
(O / "captions.ass").write_text(ass)
print(len(words), "words", len(chunks), "captions, max words", max(map(len, chunks)))
if "--ass-only" in sys.argv:
    sys.exit()
frames = round(END * 30); have = len(list(C.glob("frame-*.jpg")))
assert have == frames, f"{have} cached frames, expected {frames}"
base = f"scale=in_color_matrix=bt601:in_range=full:out_color_matrix=bt709:out_range=tv,format=yuv420p,ass={O}/captions.ass"
tags = "-colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv".split()
for name, crf, vf in (("final.mp4", 16, base), ("final_phone.mp4", 27, base + ",scale=720:1280:flags=lanczos")):
    t = time.time()
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", "30", "-start_number", "0", "-i", f"{C}/frame-%06d.jpg", "-i", str(D / "audio/mix.wav"),
                    "-map", "0:v:0", "-map", "1:a:0", "-vf", vf, "-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-pix_fmt", "yuv420p", *tags,
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-shortest", str(O / name)], check=True)
    print(name, round(time.time() - t), "s", (O / name).stat().st_size)
