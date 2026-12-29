"""npc_sheet.py OUT_DIR npc_pack_proof.jpg - puts the pictures of npc_proof.py on one sheet"""
import sys, os
from PIL import Image, ImageDraw, ImageFont
SK = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D, out = sys.argv[1:3]; ft = lambda s: ImageFont.truetype(f"{SK}/fonts/ArchivoBlack-Regular.ttf", s)
W = 1920; top = Image.open(f"{D}/lineup.png").convert("RGB"); act = [Image.open(f"{D}/act_{f:03d}.png").convert("RGB") for f in (12, 47, 92)]
S = Image.new("RGB", (W, 70 + top.height + 70 + 800), "#14161c"); d = ImageDraw.Draw(S)
d.text((30, 18), "NPC PACK beside the locked hero", font=ft(30), fill="#f2efe8"); S.paste(top, (0, 70)); y = 70 + top.height
for x, t in ((188, "GRANDPA 1.38 m"), (510, "MOM 1.42 m"), (960, "HERO 2.05 m"), (1355, "KID 0.98 m"), (1660, "SCARF 1.48 m")): d.text((x, y - 44), t, font=ft(20), fill="#f2efe8", stroke_width=2, stroke_fill="black", anchor="ma")
d.text((30, y + 18), "ACTING: idle  >  startled  >  look up", font=ft(30), fill="#f2efe8")
for i, (im, t) in enumerate(zip(act, ("1  IDLE  (frame 12)", "2  STARTLED  (frame 47)", "3  LOOK UP  (frame 92)"))): S.paste(im, (i * 640, y + 70)); d.text((i * 640 + 20, y + 90), t, font=ft(22), fill="#ffe45c", stroke_width=2, stroke_fill="black")
S.save(out, quality=92); print("SHEET", out, S.size)
