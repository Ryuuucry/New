#!/usr/bin/env python3
"""overlay_2d.py - ref-matched 2D layer + final assembly (roulette strip, serif title, flash cuts, grade, captions, audio).
  overlay_2d.py --frames DIR --scene scene.json --ass caps.ass --audio mix.wav --out preview.mp4 [--hero-card portrait.jpg] [--still t1,t2 out.jpg]"""
import argparse, json, math, os, subprocess
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
SK = Path(__file__).resolve().parent.parent; FD = SK / "fonts"; W, H = 1080, 1920
rng = np.random.default_rng(5)
def font(n, s, wt=None):
    f = ImageFont.truetype(str(FD / n), s)
    if wt: f.set_variation_by_axes([wt])
    return f
def fbm(n, base, o=6):
    a = np.zeros((n, n), np.float32)
    for k in range(o): m = min(n, base * 2 ** k); a += cv2.resize(rng.random((m, m)).astype(np.float32), (n, n), interpolation=cv2.INTER_CUBIC) * .55 ** k
    a -= a.min(); return a / a.max()
def ball(n, col, light=(-.5, -.6, .65), rough=False, emis=False):
    y, x = np.mgrid[-1:1:n * 1j, -1:1:n * 1j].astype(np.float32); f = fbm(n, 4)
    r = np.sqrt(x * x + y * y) / ((.86 + .16 * f) if rough else 1.0); z = np.sqrt(np.clip(1 - r * r, 0, 1)); c = col(x, y, f)
    if rough: gx, gy = np.gradient(cv2.GaussianBlur(f, (0, 0), 3)); x = x + gy * 28; y = y + gx * 28
    l = np.array(light) / np.linalg.norm(light); d = np.clip(x * l[0] + y * l[1] + z * l[2], 0, 1)
    sh = np.ones_like(d) * .75 + z * .3 if emis else .08 + d ** 1.1 * 1.05 + np.clip(d - .93, 0, 1) * 2
    rgb = np.clip(c * sh[..., None], 0, 1); a = np.clip((1 - r) * n / 3, 0, 1); return Image.fromarray((np.dstack([rgb, a]) * 255).astype(np.uint8), "RGBA")
def ramp(f, stops): p = [s[0] for s in stops]; return np.dstack([np.interp(f, p, [s[1][i] for s in stops]) for i in range(3)])

def art(kind, w, h, hero=None):
    G = {"sun": ((70, 28, 10), (196, 104, 20)), "sat": ((24, 12, 20), (112, 48, 30)), "earth": ((10, 16, 46), (38, 74, 132)), "peb": ((46, 34, 22), (196, 142, 62)), "hero": ((28, 4, 12), (150, 18, 28)), "com": ((8, 18, 50), (30, 92, 138)), "moon": ((16, 14, 34), (74, 60, 128))}[kind]
    y, x = np.mgrid[0:h, 0:w]; r = np.clip(np.hypot((x - w / 2) / w, (y - h * .44) / h) * 1.55, 0, 1)[..., None]
    bg = np.array(G[1]) * (1 - r) + np.array(G[0]) * r
    if kind in ("sun", "peb"): bg = bg * (1 + .16 * (np.sin(np.arctan2(y - h * .44, x - w / 2) * 16) > 0))[..., None]
    im = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8)).convert("RGBA"); n = int(w * .74); c = (w // 2, int(h * .44))
    if kind == "hero" and hero is not None:
        p = Image.open(hero).convert("RGB"); s = max(w / p.width, h / p.height); p = p.resize((int(p.width * s), int(p.height * s))); im = p.crop(((p.width - w) // 2, 0, (p.width - w) // 2 + w, h)).convert("RGBA"); return im
    if kind == "sun": b = ball(n, lambda x, y, f: ramp(f, [(0, (.8, .25, .02)), (.45, (1, .62, .08)), (.7, (1, .9, .35)), (1, (1, 1, .8))]), emis=True)
    elif kind == "sat": b = ball(int(n * .82), lambda x, y, f: ramp((np.sin(y * 17 + f * 2.5) + 1) / 2, [(0, (.42, .24, .15)), (.5, (.80, .56, .36)), (1, (.95, .80, .60))]))
    elif kind == "earth": b = ball(n, lambda x, y, f: np.where((fbm(len(f), 3) > .62)[..., None], .92, ramp(f, [(0, (.02, .10, .38)), (.52, (.04, .26, .60)), (.56, (.16, .42, .18)), (1, (.48, .42, .22))])))
    elif kind == "peb": b = ball(int(n * .80), lambda x, y, f: ramp(f, [(0, (.30, .28, .27)), (.5, (.58, .55, .52)), (1, (.86, .82, .76))]), rough=True)
    elif kind == "moon": b = ball(n, lambda x, y, f: ramp(f, [(0, (.30, .30, .40)), (1, (.82, .82, .92))]))
    else: b = ball(int(n * .34), lambda x, y, f: ramp(f, [(0, (.6, .85, 1)), (1, (1, 1, 1))]), emis=True)
    if kind in ("sun", "com"): g = Image.new("RGBA", im.size); ImageDraw.Draw(g).ellipse([c[0] - b.width * .62, c[1] - b.width * .62, c[0] + b.width * .62, c[1] + b.width * .62], fill=(255, 190, 70, 170) if kind == "sun" else (120, 210, 255, 170)); im.alpha_composite(g.filter(ImageFilter.GaussianBlur(w * .07)))
    if kind == "com":
        g = Image.new("RGBA", im.size); ImageDraw.Draw(g).polygon([(c[0] - 14, c[1] - 26), (c[0] + 30, c[1] + 12), (w * 1.05, -h * .05), (w * .8, -h * .1)], fill=(130, 215, 255, 190)); im.alpha_composite(g.filter(ImageFilter.GaussianBlur(9)))
    pos = (c[0] - b.width // 2, c[1] - b.height // 2)
    if kind == "sat":
        for half in (0, 1):
            g = Image.new("RGBA", im.size); d = ImageDraw.Draw(g)
            for k, a in ((.62, 230), (.55, 170), (.49, 120)): d.arc([c[0] - w * k, c[1] - w * k * .26, c[0] + w * k, c[1] + w * k * .26], 180 * (1 - half), 180 * (2 - half), fill=(226, 190, 140, a), width=9)
            im.alpha_composite(g.rotate(14, center=c, resample=Image.BICUBIC)); 
            if not half: im.alpha_composite(b, pos)
    else: im.alpha_composite(b, pos)
    return im

CW, CH, GAP = 330, 440, 356
def card(label, kind, hero, sel=False):
    S = 2; w, h = CW * S, CH * S; im = art(kind, w, h, hero); d = ImageDraw.Draw(im)
    sh = Image.new("RGBA", (w, h)); a = np.zeros((h, w, 4), np.uint8); a[int(h * .68):, :, 3] = np.linspace(0, 235, h - int(h * .68))[:, None]; im.alpha_composite(Image.fromarray(a, "RGBA"))
    fs = 78 if len(label) < 8 else 64; f = font("ArchivoBlack-Regular.ttf", fs); d.text((w / 2, h * .885), label, font=f, fill="white", anchor="mm", stroke_width=7, stroke_fill=(0, 0, 0))
    m = Image.new("L", (w, h)); ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], 44, fill=255); out = Image.new("RGBA", (w, h)); out.paste(im, (0, 0), m); d = ImageDraw.Draw(out)
    d.rounded_rectangle([5, 5, w - 6, h - 6], 40, outline=(255, 214, 110) if sel else (196, 168, 108), width=16 if sel else 9); d.rounded_rectangle([20, 20, w - 21, h - 21], 30, outline=(0, 0, 0, 150), width=5)
    return out.resize((CW, CH), Image.LANCZOS)
SEQ = [("SATURN", "sat"), ("EARTH", "earth"), ("DARKSEID", "hero"), ("A COMET", "com"), ("THE SUN", "sun"), ("THE MOON", "moon"), ("SATURN", "sat"), ("EARTH", "earth"), ("A COMET", "com"), ("THE SUN", "sun"), ("SATURN", "sat"), ("A PEBBLE", "peb"), ("DARKSEID", "hero"), ("EARTH", "earth"), ("THE MOON", "moon"), ("A COMET", "com")]
FAKE, HERO = 11, 12
class Roulette:
    Y = 880; BH = CH + 78
    def __init__(s, sc, hero):
        s.t, s.tw, s.end = 0, sc["twist"], sc["shots"]["title"][0]; s.fk = sc["fake_start"]; cards = [np.array(card(l, k, hero)) for l, k in SEQ]
        s.big = {i: np.array(card(*SEQ[i], hero, True).resize((int(CW * 1.14), int(CH * 1.14)), Image.LANCZOS)) for i in (FAKE, HERO)}
        n = len(SEQ) * GAP; s.strip = np.zeros((s.BH, n + 2 * W, 4), np.float32); b = s.strip; b[..., 3] = 1; b[..., :3] = np.array([14, 12, 26])
        for yy in (0, s.BH - 36):
            b[yy:yy + 36, :, :3] = (26, 20, 34); b[(yy + 33 if yy == 0 else yy):(yy + 36 if yy == 0 else yy + 3), :, :3] = (214, 168, 84)
            for q in range(20, b.shape[1], 46): cv2.drawMarker(im := b[yy:yy + 36, q - 10:q + 10, :3].copy(), (10, 17), (206, 164, 90), cv2.MARKER_DIAMOND, 11, 2); b[yy:yy + 36, q - 10:q + 10, :3] = im
        for i, c in enumerate(cards): x = W + i * GAP + (GAP - CW) // 2; a = c[..., 3:] / 255; r = b[39:39 + CH, x:x + CW]; r[..., :3] = r[..., :3] * (1 - a) + c[..., :3] * a
    def off(s, t):
        cx = lambda i: W + i * GAP + GAP / 2 - W / 2; stop = s.fk - .04
        if t < stop: u = t / stop; return cx(1.6) + (cx(FAKE) - cx(1.6)) * (1 - (1 - u) ** 2.6)
        if t < s.tw: return cx(FAKE)
        u = min(1, (t - s.tw) / .20); c = 1.9; return cx(FAKE) + (cx(HERO) - cx(FAKE)) * (1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2)
    def draw(s, f, t):
        if t >= s.end + .10: return f
        o = s.off(t); v = abs(s.off(t + 1 / 30) - o); x0 = int(round(o)); seg = s.strip[:, x0:x0 + W].copy()
        if v > 14: k = int(min(150, v * .75)) | 1; seg[36:-36] = cv2.blur(seg[36:-36], (k, 1))
        sc, al, dy = 1.0, 1.0, 0
        if t > s.end - .12: u = (t - s.end + .12) / .22; sc = 1 + u * .5; al = 1 - u
        pre = s.tw - t
        if 0 < pre < .16: dy = int(10 * math.sin(t * 90))
        lay = np.zeros((s.BH + 200, W, 4), np.float32); lay[100:100 + s.BH] = seg; lay[100:100 + s.BH, :, 3] = .97
        sel = FAKE if s.fk - .02 <= t < s.tw else HERO if t > s.tw + .17 else None
        if sel is not None:
            c = s.big[sel]; h, w = c.shape[:2]; y = 100 + s.BH // 2 - h // 2; x = W // 2 - w // 2; g = np.zeros((lay.shape[0], W), np.float32); cv2.rectangle(g, (x - 4, y - 4), (x + w + 4, y + h + 4), 1, -1); g = cv2.GaussianBlur(g, (0, 0), 26)[..., None]
            gc = np.array([255, 196, 84] if sel == FAKE else [255, 66, 40], np.float32); lay[..., :3] = lay[..., :3] * (1 - g * .75) + gc * g * .9; lay[..., 3:] = np.maximum(lay[..., 3:], g * .85); a = c[..., 3:] / 255.; r = lay[y:y + h, x:x + w]; r[..., :3] = r[..., :3] * (1 - a) + c[..., :3] * a; r[..., 3:] = np.maximum(r[..., 3:], a)
        nc = np.array([255, 236, 190] if t < s.tw - .16 else [130, 226, 255], np.float32)
        if sel is None: g = np.zeros((lay.shape[0], W), np.float32); g[52:-52, W // 2 - 4:W // 2 + 4] = 1; gl = cv2.GaussianBlur(g, (0, 0), 13) * 1.5; m = np.clip(g + gl, 0, 1)[..., None]; lay[..., :3] = lay[..., :3] * (1 - m) + nc * m; lay[..., 3:] = np.maximum(lay[..., 3:], m)
        if sc != 1: M = np.float32([[sc, 0, W / 2 * (1 - sc)], [0, sc, lay.shape[0] / 2 * (1 - sc)]]); lay = cv2.warpAffine(lay, M, (W, lay.shape[0]))
        y0 = s.Y - lay.shape[0] // 2 + dy; a = lay[..., 3:] * al; r = f[y0:y0 + lay.shape[0]].astype(np.float32); f[y0:y0 + lay.shape[0]] = np.clip(r * (1 - a) + lay[..., :3] * a, 0, 255).astype(np.uint8); return f

def title_layers(top, main):
    def line(txt, size, track, cols, wt, y):
        f = font("Gelasio-var.ttf", size, wt); ws = [f.getlength(c) for c in txt]; tot = sum(ws) + track * (len(txt) - 1); x = (W - tot) / 2; m = Image.new("L", (W, H)); d = ImageDraw.Draw(m)
        for c, w in zip(txt, ws): d.text((x, y), c, font=f, fill=255, anchor="ls"); x += w + track
        a = np.asarray(m, np.float32) / 255; ys = np.where(a.max(1) > .1)[0]; g = np.zeros((H, 3), np.float32); u = np.linspace(0, 1, ys[-1] - ys[0] + 1); g[ys[0]:ys[-1] + 1] = np.stack([np.interp(u, [0, .45, .62, 1], [c[i] for c in cols]) for i in range(3)], 1)
        sh = cv2.GaussianBlur(np.roll(a, (5, 3), (0, 1)), (0, 0), 6) * .95; hi = np.clip(a - np.roll(a, 2, 0), 0, 1)[..., None]; rgb = np.repeat(g[:, None], W, 1) + hi * 90; al = np.maximum(a, sh); rgb = rgb * a[..., None]; return np.clip(rgb, 0, 255), al
    A = line(top, 64, 10, [(255, 255, 250), (255, 244, 220), (240, 214, 160), (216, 176, 106)], 600, 1300); sz = 208
    while font("Gelasio-var.ttf", sz, 700).getlength(main) + 5 * len(main) > 960: sz -= 4
    B = line(main, sz, 5, [(255, 252, 236), (255, 232, 170), (236, 182, 88), (176, 112, 40)], 700, 1300 + int(sz * .88))
    r = np.zeros((H, W), np.float32); y = 1300 + int(sz * .88) + 62; xx = np.abs(np.arange(W) - W / 2); r[y - 1:y + 2] = np.clip(1 - xx / 330, 0, 1) ** .5 * .85
    yy, x2 = np.mgrid[0:H, 0:W]; dx, dyy = np.abs(x2 - W / 2), np.abs(yy - y); st = np.clip(1 - (dx / 34) ** .5 - (dyy / 40) ** .5, 0, 1) ** .7; r = np.clip(np.maximum(r, st * 1.6) + .55 * np.exp(-(dx ** 2 + dyy ** 2) / 340), 0, 1); return A, B, (r[..., None] * np.array([255, 226, 158], np.float32), r)
def over(f, L, a, sweep=None):
    rgb, al = L; ys = np.where(al.max(1) > .004)[0]; s = slice(ys[0], ys[-1] + 1); c = rgb[s]
    if sweep is not None: c = np.clip(c * (1 + 1.1 * np.exp(-((np.arange(W) - sweep) / 60) ** 2))[None, :, None], 0, 255)
    A = al[s][..., None] * a; f[s] = np.clip(f[s] * (1 - A) + c * a, 0, 255).astype(np.uint8)

class RouletteSeq:      # rendered from assets/props/roulette.blend (scripts/roulette_build.py --render): transparent PNGs r_0001.png ...
    def __init__(s, d): s.d = d
    def draw(s, f, t):
        p = os.path.join(s.d, f"r_{int(round(t * 30)) + 1:04d}.png")
        if not os.path.exists(p): return f
        r = np.asarray(Image.open(p).convert("RGBA"), np.float32); a = r[..., 3:] / 255; return np.clip(f * (1 - a) + r[..., :3] * a, 0, 255).astype(np.uint8)
def build(sc, hero, top="LORD OF APOKOLIPS", main="DARKSEID"): return RouletteSeq(hero) if os.path.isdir(hero or "") else Roulette(sc, hero), title_layers(top, main)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); VIG = (1 - .34 * np.clip(np.hypot((xx - W / 2) / (W * .86), (yy - H * .46) / (H * .66)) - .38, 0, 1) ** 1.4); VIG *= 1 - .30 * np.clip((yy - H * .70) / (H * .30), 0, 1); VIG = np.repeat(VIG[..., None], 3, 2)
q = (np.arange(256) / 255) ** .72; CURVE = (np.clip(q + .05 * np.sin((q - .5) * math.tau) * (q > 0) , 0, 1) * 255).astype(np.uint8)
SAT = np.float32([[.88 + .12 * w if i == j else .12 * w for j, w in enumerate((.299, .587, .114))] for i in range(3)])      # lifted + desaturated to the refs' luma 56-60 / sat 170
def compose(f, t, sc, R, TL):
    r, g, b = (f[..., i].astype(np.float32) for i in range(3))      # AgX turns hot red salmon: restore hue on red-dominant highlights only
    k = np.clip((r - np.maximum(g, b) - 45) / 70, 0, 1) * np.clip((r - 165) / 55, 0, 1) * (np.abs(g - b) < 60)
    if k.any(): f = np.dstack([r, g * (1 - .62 * k), b * (1 - .74 * k)]).astype(np.uint8)
    f = cv2.transform(cv2.LUT(f, CURVE), SAT); f = cv2.multiply(f, VIG, dtype=cv2.CV_8U); S = sc["shots"]; t0, t1 = S["title"]
    if t < t0 + (1.2 if isinstance(R, RouletteSeq) else .10): f = R.draw(f, t)
    if t0 <= t < t1:
        out = 1 - np.clip((t - t1 + .22) / .2, 0, 1); a = np.clip((t - t0 - .05) / .16, 0, 1) * out; b = np.clip((t - t0 - .20) / .14, 0, 1) * out
        if b > 0: over(f, TL[1], b, -200 + (t - t0) * 1150)
        if a > 0: over(f, TL[0], a)
        if t - t0 > .4: over(f, TL[2], np.clip((t - t0 - .4) / .25, 0, 1) * out)
    fl = 0; col = np.array([255, 226, 190], np.float32)
    for c, g in sc["flashes"]:
        d = t - c
        if 0 <= d < .22: fl = max(fl, g * (1 - d / .22) ** 2)
        elif -.10 < d < 0: fl = max(fl, g * .55 * (1 + d / .10))
    if fl > .01: f = np.clip(f + (255 - f.astype(np.float32)) * col / 255 * fl, 0, 255).astype(np.uint8)
    return f

def load(p):      # frames may be rendered below 1080p (render_fast --scale): Lanczos up + light unsharp, 2D layer stays native
    f = cv2.cvtColor(cv2.imread(p), cv2.COLOR_BGR2RGB)
    if f.shape[:2] != (H, W): f = cv2.resize(f, (W, H), interpolation=cv2.INTER_LANCZOS4); f = cv2.addWeighted(f, 1.35, cv2.GaussianBlur(f, (7, 7), 1.4), -.35, 0)
    return f
G = {}
def one(i): return compose(load(f"{G['d']}/frame_{i:04d}.png"), (i - 1) / G["fps"], G["sc"], G["R"], G["TL"]).tobytes()
def main():
    a = argparse.ArgumentParser(); [a.add_argument(x) for x in ("--frames", "--scene", "--ass", "--audio", "--out", "--hero-card")]; a.add_argument("--still"); a.add_argument("--title-top", default="LORD OF APOKOLIPS"); a.add_argument("--title-main", default="DARKSEID"); A = a.parse_args()
    sc = json.loads(Path(A.scene).read_text()); R, TL = build(sc, A.hero_card, A.title_top, A.title_main); FPS = sc["fps"]; n = int(sc["duration"] * FPS); fr = lambda i: load(f"{A.frames}/frame_{i:04d}.png")
    if A.still:
        ims = [compose(fr(int(float(t) * FPS) + 1), float(t), sc, R, TL) for t in A.still.split(",")]; Image.fromarray(np.hstack([cv2.resize(i, (432, 768), interpolation=cv2.INTER_AREA) for i in ims])).save(A.out, quality=90); return
    nv = subprocess.run("ffmpeg -v error -f lavfi -i color=s=256x256:d=0.2 -c:v h264_nvenc -f null -", shell=True, stderr=subprocess.DEVNULL).returncode == 0
    enc = ["-c:v", "h264_nvenc", "-preset", "p7", "-tune", "hq", "-rc", "vbr", "-cq", "17", "-b:v", "0", "-maxrate", "32M", "-bufsize", "48M", "-spatial-aq", "1"] if nv else ["-c:v", "libx264", "-preset", "medium", "-crf", "16"]
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", A.audio, "-vf", f"ass={A.ass}:fontsdir={FD},format=yuv420p", *enc, "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                          "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-shortest", A.out], stdin=subprocess.PIPE)
    import multiprocessing as mp; cv2.setNumThreads(1); G.update(d=A.frames, fps=FPS, sc=sc, R=R, TL=TL)
    with mp.get_context("fork").Pool(max(2, mp.cpu_count())) as pool:
        for b in pool.imap(one, range(1, n + 1), chunksize=2): p.stdin.write(b)
    p.stdin.close(); rc = p.wait(); print("ASSEMBLED", A.out, "encoder", "h264_nvenc" if nv else "libx264", "rc", rc); raise SystemExit(rc)
if __name__ == "__main__": main()
