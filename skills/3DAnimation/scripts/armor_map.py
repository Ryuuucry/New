"""armor_map.py OUT.png - front-projected panel map for the segmented New 52 armour. R = plate height (0 groove), G = worn plate edge. Covers x -.42..42, z .50..1.62 (rest space)."""
import sys; from PIL import Image, ImageDraw, ImageFilter, ImageChops
W, H = 1536, 2048; S = lambda x, z: ((x + .42) / .84 * W, (1.62 - z) / 1.12 * H)
def cr(p, n=10):      # catmull-rom
    p = [p[0]] + p + [p[-1]]; o = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(n): t = i / n; o.append(tuple(.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3) for k in (0, 1)))
    return o + [p[-1]]
L = [[(0, 1.52), (0, 1.32)], [(0, 1.335), (.07, 1.312), (.16, 1.312), (.25, 1.345), (.30, 1.41)], [(0, 1.478), (.10, 1.468), (.20, 1.492), (.28, 1.52)], [(.185, 1.315), (.175, 1.39), (.20, 1.49)], [(0, 1.33), (0, 1.07)], [(0, 1.272), (.05, 1.266), (.098, 1.276)], [(0, 1.212), (.05, 1.206), (.100, 1.214)], [(0, 1.152), (.05, 1.146), (.095, 1.152)],
     [(.10, 1.315), (.106, 1.22), (.092, 1.13), (.07, 1.07)], [(.104, 1.285), (.15, 1.300), (.21, 1.335)], [(.106, 1.232), (.15, 1.245), (.215, 1.28)], [(.100, 1.180), (.15, 1.190), (.21, 1.222)], [(.088, 1.128), (.14, 1.134), (.20, 1.160)], [(.21, 1.335), (.205, 1.20), (.185, 1.07)],
     [(.135, .97), (.150, .82), (.130, .63)], [(.055, .93), (.085, .78), (.10, .62)], [(.225, .95), (.225, .80), (.18, .62)], [(.03, .80), (.10, .765), (.17, .775), (.26, .82)], [(.04, .645), (.13, .625), (.24, .645)], [(.05, .575), (.13, .555), (.23, .575)]]
g = Image.new("L", (W, H), 255); d = ImageDraw.Draw(g)
for l in L:
    for s in (1, -1): d.line([S(s * x, z) for x, z in cr(l)], fill=0, width=13, joint="curve")
import numpy as np; from scipy.ndimage import distance_transform_edt as distance_transform, gaussian_filter
D = distance_transform(np.asarray(g) > 128); h = Image.fromarray((np.clip(gaussian_filter(1 - np.exp(-D / 8.0), 2), 0, 1) * 255).astype('uint8'))      # flat hard plates with a short bevel (comic plates are flat, not padded)
wide = g.filter(ImageFilter.GaussianBlur(13)); edge = ImageChops.multiply(ImageChops.invert(wide).point(lambda v: min(255, int(v * 2.6))), g.filter(ImageFilter.GaussianBlur(3)).point(lambda v: 255 if v > 235 else 0).filter(ImageFilter.GaussianBlur(2)))
dk = Image.new('L', (W, H), 0); dd = ImageDraw.Draw(dk)      # B = black undersuit: upper yoke, flanks, inner thigh
for s in (1, -1):
    for q in ([(0, 1.478), (.10, 1.468), (.20, 1.492), (.28, 1.52), (.42, 1.62), (0, 1.62)], [(.21, 1.335), (.205, 1.20), (.185, 1.07), (.42, 1.07), (.42, 1.33), (.30, 1.36)], [(0, .97), (.055, .93), (.085, .78), (.10, .62), (0, .62)]): dd.polygon([S(s * x, z) for x, z in q], fill=255)
Image.merge("RGB", (h, edge, dk.filter(ImageFilter.GaussianBlur(2)))).save(sys.argv[1])
