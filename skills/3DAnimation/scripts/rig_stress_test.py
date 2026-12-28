"""rig_stress_test.py - 6 library poses x (front, 3/4) on neutral grey, for eyeballing arms / wrists / hands.
  blender -b hero_char.blend --python rig_stress_test.py -- OUT_DIR [px]      then: python3 rig_stress_test.py sheet OUT_DIR OUT.jpg"""
import sys, os
if sys.argv[1:2] == ["sheet"]:
    from PIL import Image, ImageDraw, ImageFont
    d, out = sys.argv[2:4]; fs = sorted(f for f in os.listdir(d) if f.startswith("st_")); im = [Image.open(f"{d}/{f}").convert("RGB") for f in fs]; w, h = im[0].size; S = Image.new("RGB", (w * 6, (h + 26) * 2)); D = ImageDraw.Draw(S)
    F = ImageFont.truetype(next(__import__('pathlib').Path(__file__).resolve().parent.parent.glob('fonts/**/*.ttf')).as_posix(), 17)
    for i, (f, m) in enumerate(zip(fs, im)): x, y = (i // 2) * w, (i % 2) * (h + 26); S.paste(m, (x, y + 26)); D.text((x + 8, y + 4), f[5:-4].replace("_", " "), font=F, fill="white")
    S.save(out, quality=92); sys.exit()
import bpy, math
from mathutils import Vector as V
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import rig_and_anim as rg, scene_helpers as sh
av = sys.argv[sys.argv.index("--") + 1:]; px = int(av[1]) if len(av) > 1 else 380; sc = bpy.context.scene; arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
for o in bpy.data.objects:
    if o.type in ("LIGHT", "CAMERA"): o.hide_render = True
sc.render.engine = "CYCLES"; sh.configure_cycles_gpu(sc) if "scene" in sh.configure_cycles_gpu.__code__.co_varnames[:1] else sh.configure_cycles_gpu()
sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = px, int(px * 1.62), 100
w = bpy.data.worlds.new("st"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.16, .17, .19, 1); sc.world = w
bpy.ops.mesh.primitive_plane_add(size=30); bpy.context.object.data.materials.append(m := bpy.data.materials.new("g")); m.diffuse_color = (.2, .2, .2, 1)
def area(p, e, s, c=(1, 1, 1)):
    l = bpy.data.lights.new("k", "AREA"); l.energy = e; l.size = s; l.color = c; o = bpy.data.objects.new("k", l); o.location = p; o.rotation_euler = (V((0, 0, 1.1)) - V(p)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o)
area((-2.6, -3.4, 3.6), 260, 1.6); area((3, -2, 1.6), 60, 2, (.7, .8, 1)); area((1.5, 3, 3), 300, 1.2, (.75, .85, 1))
cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.lens = 62
P = [("arms_raised", dict(l="raise", r="raise", pitch=-4)), ("crossed", dict(l="cross", r="cross_b", pitch=3)), ("fist_clench", dict(l="stance", r="fist", yaw=-6)), ("pointing", dict(l="stance", r="point", torso=6)), ("mid_stride", dict(l="swing_f", r="swing_b", legs="stride", lean=5)), ("palm_reach", dict(l="reach", r="palm", legs="wide"))]
os.makedirs(av[0], exist_ok=True)
for i, (n, k) in enumerate(P):
    rg.apply(arm, rg.solve(arm, **k)); bpy.context.view_layer.update(); print("ST", n, all(j["ok"] for j in rg.joints(arm).values()))
    for j, (vn, a) in enumerate((("front", 0), ("3q", -48))):
        a = math.radians(a); d = 6.6; t = V((0, -.1, 1.22)); cam.location = t + V((math.sin(a) * d, -math.cos(a) * d, .15)); cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = f"{os.path.abspath(av[0])}/st_{i}{j}_{n}_{vn}.png"; bpy.ops.render.render(write_still=True)
