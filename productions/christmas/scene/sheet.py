"""Contact sheet with frame labels and mean luma: sheet.py <dir> <out.jpg> [cols] [cell width]"""
import sys, glob
from PIL import Image, ImageDraw, ImageStat
d, out = sys.argv[1:3]; cols = int(sys.argv[3]) if len(sys.argv) > 3 else 6; cw = int(sys.argv[4]) if len(sys.argv) > 4 else 216
fs = sorted(glob.glob(d + "/f*.jpg")); ch = cw * 16 // 9
im = Image.new("RGB", (cols * cw, -(-len(fs) // cols) * ch)); g = ImageDraw.Draw(im)
for i, f in enumerate(fs):
    a = Image.open(f).convert("RGB"); l = ImageStat.Stat(a.convert("L")).mean[0]
    x, y = i % cols * cw, i // cols * ch; im.paste(a.resize((cw, ch)), (x, y))
    g.rectangle((x, y, x + 92, y + 13), fill="black"); g.text((x + 2, y + 1), f"{f[-8:-4]} L{l:.0f}", fill="yellow")
im.save(out, quality=88)
