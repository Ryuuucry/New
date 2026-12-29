"""roulette_cards.py - card faces, rail and glow decals for the roulette, matched to the reference (youtube pDLYkPK_T3A). OUT_DIR holds a_*.png art from roulette_thumbs.py.
python3 scripts/roulette_cards.py assets/decals/roulette_v4"""
import sys, os, math; import numpy as np; from PIL import Image, ImageDraw, ImageFilter, ImageFont
D = sys.argv[1]; W, H = 594, 816; BAND = 664; rng = np.random.default_rng(4); FT = next(p for p in (os.path.expanduser("~/.fonts/ArchivoBlack-Regular.ttf"), "/usr/share/fonts/truetype/archivo/ArchivoBlack-Regular.ttf", *__import__("glob").glob("/usr/share/fonts/**/ArchivoBlack-Regular.ttf", recursive=True), *__import__("glob").glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../**/ArchivoBlack-Regular.ttf"), recursive=True)) if os.path.exists(p))
# name, art, label, dark bg, light bg, name band, art centre y, art size
CARDS = [("saturn", "a_saturn", "SATURN", (38, 12, 14), (122, 46, 36), (150, 66, 40), .42, 1.16), ("pebble", "a_pebble", "A PEBBLE", (52, 34, 14), (156, 108, 48), (166, 98, 36), .42, .92), ("darkseid", "a_hero", "DARKSEID", (24, 6, 10), (120, 22, 26), (132, 26, 24), 0, 0),
         ("fossil", "a_trex", "A DINOSAUR", (10, 30, 24), (40, 104, 80), (34, 100, 78), .43, 1.02), ("sun", "a_sun", "THE SUN", (54, 10, 26), (140, 34, 48), (120, 30, 44), .42, 1.0), ("crown", "a_crown", "A KING", (20, 22, 62), (58, 74, 156), (44, 66, 150), .43, .98), ("earth", "a_earth", "EARTH", (42, 10, 40), (112, 36, 84), (104, 38, 90), .42, 1.0), ("moon", "a_moon", "THE MOON", (6, 34, 46), (22, 112, 126), (20, 106, 122), .42, 1.0)]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
def face(c, sel=False):
    n, art, lab, dk, lt, band, cy, sz = c; cy_ = max(cy, .42) * H; r = np.clip(np.hypot((xx - W / 2) / (W * .72), (yy - cy_) / (H * .62)), 0, 1)[..., None]; hot = np.array((255, 214, 128), np.float32)
    bg = np.array(lt, np.float32) * (1 - r) + np.array(dk, np.float32) * r
    if sel:
        a = np.arctan2(yy - cy_, xx - W / 2); ray = np.clip(np.sin(a * 11) * 6 + .5, 0, 1)[..., None]; base = np.array(lt, np.float32) * .45 + hot * .55 if n != "darkseid" else np.array((206, 44, 30), np.float32); bg = base * (1.02 - .42 * r) * (1 - .30 * ray * (1 - r * .3))
    bg += rng.normal(0, 3, (H, W, 1)); im = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8)).convert("RGBA"); d = ImageDraw.Draw(im, "RGBA")
    for _ in range(26): x, y, s = rng.integers(20, W - 20), rng.integers(20, BAND - 20), rng.choice([1, 1, 2, 3]); d.ellipse([x - s, y - s, x + s, y + s], fill=(255, 235, 215, int(rng.integers(60, 190))))
    A = Image.open(f"{D}/{art}.png")
    if n == "darkseid": s = W / A.width; A = A.resize((W, round(A.height * s)), Image.LANCZOS); pos = (0, BAND - A.height + 10)
    else:
        s = round(W * .94 * sz); A = A.resize((s, s), Image.LANCZOS); pos = (W // 2 - s // 2, round(cy * H) - s // 2)
        if n in ("pebble", "sun"):      # the reference ringed its star card: thin orbit rings + ticks
            for k, al in ((.40, 150), (.43, 80)): d.ellipse([W / 2 - W * k, cy_ - W * k, W / 2 + W * k, cy_ + W * k], outline=(255, 226, 160, al), width=2)
            for i in range(24): t = i * math.tau / 24; k0, k1 = .445, .47 + .03 * (i % 2); d.line([W / 2 + math.cos(t) * W * k0, cy_ + math.sin(t) * W * k0, W / 2 + math.cos(t) * W * k1, cy_ + math.sin(t) * W * k1], fill=(255, 226, 160, 150), width=3)
    if n in ("sun",): g = Image.new("RGBA", (W, H)); g.paste(Image.new("RGBA", A.size, (255, 150, 40, 200)), pos, A.split()[3]); im.alpha_composite(g.filter(ImageFilter.GaussianBlur(34)))
    sh = Image.new("RGBA", (W, H)); sh.paste(Image.new("RGBA", A.size, (0, 0, 0, 150)), (pos[0] + 8, pos[1] + 14), A.split()[3]); im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14))); L_ = Image.new("RGBA", (W, H)); L_.paste(A, pos, A); im.alpha_composite(L_)
    v = np.linspace(1.12, .72, H - BAND)[:, None, None] * np.array(band, np.float32); im.paste(Image.fromarray(np.clip(np.repeat(v, W, 1), 0, 255).astype(np.uint8)).convert("RGBA"), (0, BAND)); d = ImageDraw.Draw(im, "RGBA"); d.rectangle([0, BAND - 5, W, BAND], fill=(14, 8, 10, 255))
    fs = 88
    while ImageFont.truetype(FT, fs).getlength(lab) > W - 84: fs -= 2
    f = ImageFont.truetype(FT, fs); d.text((W / 2 + 3, BAND + 77), lab, font=f, fill=(0, 0, 0, 200), anchor="mm", stroke_width=9, stroke_fill=(0, 0, 0, 200)); d.text((W / 2, BAND + 72), lab, font=f, fill=(255, 255, 255, 255), anchor="mm", stroke_width=6, stroke_fill=(18, 12, 14, 255))
    d.rounded_rectangle([6, 6, W - 7, H - 7], 30, outline=(12, 8, 12, 255), width=10); im.convert("RGB").save(f"{D}/card_{n}{'_sel' if sel else ''}.png")
for c in CARDS: face(c)
face(CARDS[1], True); face(CARDS[2], True)
# rail with the reference's engraved symbol row (own drawing): triangle, arrow, diamond, phi, hourglass, crescent
rw, rh, P = 2160, 78, 116; im = Image.new("RGB", (rw, rh), (44, 20, 16)); a = np.asarray(im, np.float32) * np.linspace(1.35, .7, rh)[:, None, None]; im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); g_ = (236, 214, 176)
d.rectangle([0, 0, rw, 4], fill=(226, 178, 108)); d.rectangle([0, rh - 5, rw, rh], fill=(226, 178, 108))
for i in range(rw // P + 1):
    x, y, k = i * P + P // 2, rh // 2, i % 6
    if k == 0: d.polygon([(x - 14, y + 13), (x + 14, y + 13), (x, y - 14)], outline=g_, width=4)
    elif k == 1: d.line([x, y - 16, x, y + 14], fill=g_, width=4); d.line([x - 14, y - 4, x, y + 14, x + 14, y - 4], fill=g_, width=4)
    elif k == 2: d.polygon([(x - 15, y), (x, y - 15), (x + 15, y), (x, y + 15)], outline=g_, width=4)
    elif k == 3: d.ellipse([x - 11, y - 10, x + 11, y + 10], outline=g_, width=4); d.line([x, y - 18, x, y + 18], fill=g_, width=4)
    elif k == 4: d.polygon([(x - 13, y - 15), (x + 13, y - 15), (x - 13, y + 15), (x + 13, y + 15)], outline=g_, width=4)
    else: d.arc([x - 14, y - 15, x + 14, y + 13], -30, 190, fill=g_, width=5)
im.save(f"{D}/rail.png")
def soft(w, h, bw, bh, blur, fn): m = Image.new("L", (w, h)); ImageDraw.Draw(m).rounded_rectangle([w / 2 - bw / 2, h / 2 - bh / 2, w / 2 + bw / 2, h / 2 + bh / 2], 34, fill=255); m = np.asarray(m.filter(ImageFilter.GaussianBlur(blur)), np.float32); m = m / m.max(); Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).save(f"{D}/{fn}")
soft(840, 1060, 600, 822, 46, "glow_card.png"); soft(200, 1300, 26, 1120, 26, "glow_needle.png")
n = 300; y, x = np.mgrid[-1:1:n * 1j, -1:1:n * 1j]; s = np.clip(.055 / (np.abs(x * y) * 14 + .05 + np.hypot(x, y) ** 2 * .6) - .06, 0, 1) * np.clip(1 - np.hypot(x, y), 0, 1); Image.fromarray((np.clip(s * 1.3, 0, 1) * 255).astype(np.uint8)).save(f"{D}/spark.png")
F = [Image.open(f"{D}/card_{c[0]}.png").resize((297, 408)) for c in CARDS] + [Image.open(f"{D}/card_{c}_sel.png").resize((297, 408)) for c in ("pebble", "darkseid")]; S = Image.new("RGB", (5 * 307, 2 * 418)); [S.paste(q, ((i % 5) * 307, (i // 5) * 418)) for i, q in enumerate(F)]; S.save(f"{D}/sheet.png"); print("CARDS_OK", FT)
