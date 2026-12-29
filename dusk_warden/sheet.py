"""sheet.py DIR OUT.jpg - Front | 3/4 | Side | Back | Face Close-up on one picture"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
d, out = sys.argv[1:3]; H = 1100
SK = os.environ.get("SKILL_DIR", os.path.expanduser("~/skills/3DAnimation"))
X = [("front", "FRONT"), ("q34", "3/4"), ("side", "SIDE"), ("back", "BACK"), ("face", "FACE CLOSE-UP")]
I = [Image.open(f"{d}/{n}.png").convert("RGB") for n, _ in X]
S = Image.new("RGB", (sum(i.width for i in I) + 32, H + 110), (10, 12, 15)); D = ImageDraw.Draw(S); F = lambda s: ImageFont.truetype(SK + "/fonts/Montserrat-ExtraBold.ttf", s)
D.text((24, 12), "OVREN KAEL, THE DUSK WARDEN", font=F(34), fill="#FFD84D"); x = 0
for i, (_, t) in zip(I, X):
    S.paste(i, (x, 62)); D.text((x + i.width / 2, H + 86), t, font=F(26), fill="white", anchor="mm"); x += i.width + 8
S.save(out, quality=93); print(out, S.size)
