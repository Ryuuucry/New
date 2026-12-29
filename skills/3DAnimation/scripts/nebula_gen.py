#!/usr/bin/env python3
"""Painted equirect skies matching the refs: navy/violet starfield + crimson cloud nebula (camera-ray world only)."""
import sys, numpy as np, cv2
from pathlib import Path
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
W, H = 8192, 4096; w, h = 4096, 2048

def fbm(rng, base, octv, gain=.55):
    a = np.zeros((h, w), np.float32); amp = 1; tot = 0
    for o in range(octv):
        n = base * 2 ** o; g = rng.random((n, 2 * n + 4)).astype(np.float32); g[:, -4:] = g[:, :4]
        a += amp * cv2.resize(g, (int(w * (2 * n + 4) / (2 * n)), h), interpolation=cv2.INTER_CUBIC)[:, :w]; tot += amp; amp *= gain
    a /= tot; lo, hi = np.percentile(a, [1, 99]); return np.clip((a - lo) / (hi - lo), 0, 1)

def warp(img, rng, amt):
    x, y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    return cv2.remap(img, ((x + (fbm(rng, 5, 5) - .5) * amt) % w).astype(np.float32), (y + (fbm(rng, 5, 5) - .5) * amt).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

def stars(rng, n, dim=1.0):
    s = np.zeros((H, W, 3), np.float32)
    cols = np.array([[1, 1, 1], [.65, .78, 1], [1, .82, .55], [1, .55, .38], [.8, .7, 1]], np.float32)
    for r, cnt, b in ((1.0, n, .75), (1.7, n // 5, 1.1), (3.0, n // 45, 1.6)):
        k = int(r * 5) | 1; g = np.exp(-((np.arange(2 * k + 1) - k)[:, None] ** 2 + (np.arange(2 * k + 1) - k)[None] ** 2) / (2 * r * r)).astype(np.float32)
        if r > 2: g += .10 * np.exp(-((np.arange(2 * k + 1) - k)[:, None] ** 2 + (np.arange(2 * k + 1) - k)[None] ** 2) / (2 * (3 * r) ** 2)).astype(np.float32)
        for x, y, c, m in zip(rng.integers(k, W - k - 1, cnt), rng.integers(int(H * .06), int(H * .94), cnt), rng.integers(0, 5, cnt), rng.random(cnt) ** 2.2):
            s[y - k:y + k + 1, x - k:x + k + 1] += g[..., None] * cols[c] * (b * (.25 + m) * dim)
    return s

def make(name, seed, pal, nst, dim):
    rng = np.random.default_rng(seed)
    a = warp(fbm(rng, 3, 8), rng, 520); b = warp(fbm(rng, 4, 8, .6), rng, 700); c = fbm(rng, 2, 3)
    img = np.zeros((h, w, 3), np.float32) + np.array(pal["bg"], np.float32)
    for (col, src, lo, hi, p) in pal["l"]:
        f = {"a": a, "b": b, "ab": a * b * 1.6, "c": c}[src]
        img += np.clip((f - lo) / (hi - lo), 0, 1)[..., None] ** p * np.array(col, np.float32)
    img *= (1 - .55 * np.clip((.5 - fbm(rng, 6, 7)) * 3, 0, 1))[..., None]
    img = cv2.resize(img, (W, H), interpolation=cv2.INTER_CUBIC) + stars(rng, nst, dim)
    img = np.clip(img, 0, 1)
    cv2.imwrite(str(out / name), (img[..., ::-1] * 255).astype(np.uint8), [1, 95])

# colours are display-referred sRGB sampled from the refs (#070F3C, #0A1850, #2B1550 / #6C0E29, #4C1018, #8E1A2C)
make("sky_navy.jpg", 3, dict(bg=(.012, .022, .085), l=[((.02, .07, .27), "a", .30, 1, 1.3), ((.17, .07, .34), "b", .45, 1, 1.5), ((.10, .16, .36), "ab", .42, 1.1, 1.6)]), 15000, 1)
make("sky_crimson.jpg", 11, dict(bg=(.085, .008, .022), l=[((.36, .025, .065), "a", .22, 1, 1.2), ((.34, .07, .10), "ab", .30, 1.1, 1.4), ((.06, .015, .11), "b", .55, 1, 1.4)]), 3500, .55)
print("SKIES_OK")
