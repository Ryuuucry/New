"""roulette_build.py - the card roulette as a real, animated .blend, timed and moved like the reference (youtube pDLYkPK_T3A):
spin runs PAST the hero card, stops on a decoy, decoy pops ("A PEBBLE?"), the needle turns orange and bends, the strip is dragged BACK one card, the hero card pops, title hits.
blender -b --python scripts/roulette_build.py -- --cards assets/decals/roulette_v4 --out assets/props/roulette.blend [--fake 1.93 --twist 2.66 --land 3.0 --end 3.95] [--render DIR --frames 1,40,...|1-120]
Units: 1 = 100 px of the 1080x1920 frame. Film is transparent: composite the PNGs over the shot."""
import bpy, sys, math, os, argparse
from mathutils import Vector as V
ap = argparse.ArgumentParser(); [ap.add_argument(a, default=d, type=t) for a, d, t in (("--cards", "", str), ("--out", "", str), ("--fake", 1.93, float), ("--twist", 2.66, float), ("--land", 3.0, float), ("--end", 3.85, float), ("--render", "", str), ("--frames", "", str), ("--y", 9.6 - 6.95, float))]; A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:]); C = os.path.abspath(A.cards)
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.fps = 30; F = lambda t: t * 30 + 1; col = S.collection
NAMES = ["saturn", "pebble", "darkseid", "fossil", "sun", "crown", "earth", "moon"]; COOL = {"fossil", "crown", "moon"}; FAKE, HERO, PITCH, CW, CH = 1, 2, 3.30, 2.97, 4.08
def mat(name, img=None, c=(1, 1, 1), e=1.0, alpha=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links.new; N.clear(); o = N.new("ShaderNodeOutputMaterial"); em = N.new("ShaderNodeEmission"); em.inputs[0].default_value = (*c, 1); em.inputs[1].default_value = e
    if img: t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(f"{C}/{img}", check_existing=True); L(t.outputs[0], em.inputs[0])
    if alpha:      # glow sprite: grayscale image = opacity
        t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(f"{C}/{alpha}", check_existing=True); t.image.colorspace_settings.name = "Non-Color"; tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader"); mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; oc = N.new("ShaderNodeObjectInfo"); L(t.outputs[0], mu.inputs[0]); L(oc.outputs["Alpha"], mu.inputs[1]); L(mu.outputs[0], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(em.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs[0])
    else: L(em.outputs[0], o.inputs[0])
    return m
def rr(w, h, r, n=8): return [(sx * (w / 2 - r) + r * math.cos(a), sy * (h / 2 - r) + r * math.sin(a)) for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for i in range(n + 1) for a in [math.radians(a0 + 90 * i / n)]]
def poly(name, pts, w, h, m, par=None, z=0, xy=(0, 0)):      # flat rounded card with 0-1 UVs, faces the camera (-Y), depth = y
    me = bpy.data.meshes.new(name); me.from_pydata([(x, 0, y) for x, y in pts], [], [tuple(range(len(pts)))][::1]); uv = me.uv_layers.new()
    for l in me.loops: v = me.vertices[l.vertex_index].co; uv.data[l.index].uv = (v.x / w + .5, v.z / h + .5)
    me.materials.append(m); o = bpy.data.objects.new(name, me); o.location = (xy[0], z, xy[1]); o.parent = par; col.objects.link(o); return o
def quad(name, w, h, m, par=None, z=0, xy=(0, 0)): return poly(name, [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], w, h, m, par, z, xy)
def ring(name, w, h, r, rad, m, par, z):      # solid bevelled frame
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = rad; cu.bevel_resolution = 3; sp = cu.splines.new("POLY"); P = rr(w, h, r); sp.points.add(len(P) - 1); sp.use_cyclic_u = True
    for p, (x, y) in zip(sp.points, P): p.co = (x, 0, y, 1)
    cu.materials.append(m); o = bpy.data.objects.new(name, cu); o.location.y = z; o.parent = par; col.objects.link(o); return o
def empty(n, par=None, loc=(0, 0, 0)): o = bpy.data.objects.new(n, None); o.parent = par; o.location = loc; col.objects.link(o); return o
def k(o, path, t, v, i=-1, itp="BEZIER"):
    if i < 0: setattr(o, path, v)
    else: getattr(o, path)[i] = v
    o.keyframe_insert(path, index=i, frame=F(t))
def vis(o, spans):      # [(t0, t1)] seconds on screen
    for t, h in [(-.1, True)] + [q for a, b in spans for q in ((a, False), (b, True))]: o.hide_render = h; o.keyframe_insert("hide_render", frame=round(F(t)))
WARM, COLD, GOLD = (1, .86, .62), (.62, .86, 1), (1, .70, .16); root = empty("Roulette", None, (0, 0, A.y)); strip = empty("Cards", root)
BACK = mat("BandBack", c=(.006, .005, .012)); quad("Band", 13, 4.98, BACK, root, .30); RAIL = mat("Rail", "rail.png")
for s in (1, -1): quad(f"Rail_{s}", 21.6 * .62, .78 * .62, RAIL, root, .05, (0, s * 2.40))
FW, FC, FG = mat("FrameWarm", c=WARM, e=.95), mat("FrameCool", c=COLD, e=.95), mat("FrameGold", c=(1, .80, .34), e=1.25)
fm = {n: mat("Card_" + n, f"card_{n}.png") for n in NAMES}; pts = rr(CW, CH, .17)
for i in range(-13, 8):
    n = NAMES[i % 8]; p = empty(f"Slot_{i:03d}_{n}", strip, (i * PITCH, 0, 0)); poly(f"Card_{i:03d}", pts, CW, CH, fm[n], p, 0); ring(f"Frame_{i:03d}", CW, CH, .17, .028, FC if n in COOL else FW, p, -.02)
# strip travel: offset in cards (reference measured: 9.5 cards in 1.8 s, exponent 1.7, content moves right, then is dragged back left by one)
tf, tw, tl, te = A.fake, A.twist, A.land, A.end; fake_pos = FAKE - 8; start = fake_pos + 9.5; hero_pos = fake_pos + 1
def pos(t):
    if t < tf - .10: return start - 9.5 * (1 - (1 - max(0, t) / (tf - .10)) ** 1.7)
    if t < tw: return fake_pos
    u = (t - tw) / (tl - tw)
    return fake_pos if u <= 0 else hero_pos if u >= 1.18 else fake_pos + (.10 * (u / .45) if u < .45 else .10 + .94 * (lambda q: q * q * (3 - 2 * q))((u - .45) / .55) if u < 1 else 1.04 - .04 * (u - 1) / .18)
fr = 1
while fr <= F(te) + 2: strip.location.x = -pos((fr - 1) / 30) * PITCH; strip.keyframe_insert("location", index=0, frame=fr); fr += 1
# selected cards: pop out of the strip with a tilt, gold glow, corner sparkles
HA = mat("GlowGold", c=(1, .72, .22), e=1.5, alpha="glow_card.png"); HR = mat("GlowHero", c=(1, .42, .14), e=1.6, alpha="glow_card.png"); SPK = mat("Spark", c=(1, .96, .80), e=2.2, alpha="spark.png")
for n, a, b, hm in (("pebble", tf, tw, HA), ("darkseid", tl + .03, te, HR)):
    p = empty("Pop_" + n, root); parts = [quad("PopGlow_" + n, 4.75, 5.90, hm, p, -.10), poly("PopCard_" + n, pts, CW, CH, mat("Sel_" + n, f"card_{n}_sel.png"), p, -.20), ring("PopFrame_" + n, CW, CH, .17, .060, FG, p, -.22)] + [quad(f"Spark_{n}_{j}", 1.5, 1.5, SPK, p, -.30, (x, y)) for j, (x, y) in enumerate(((-CW / 2 + .06, CH / 2 - .06), (CW / 2 - .06, CH / 2 - .06), (CW / 2 - .2, -CH / 2 + .1)))]
    for o in parts: vis(o, [(a, b)])
    for t, s in ((a - .01, 1.0), (a + .07, 1.24), (a + .15, 1.12), (a + .26, 1.16), (b - .05, 1.15)): k(p, "scale", t, (s, s, s))
    for t, r in ((a - .01, 0), (a + .08, math.radians(-3.0)), (a + .22, math.radians(-1.6)), (b - .05, math.radians(-1.2))): k(p, "rotation_euler", t, r, 1)
    for j, o in enumerate(parts[3:]):
        for q in range(9): t = a + q * .09; z_ = .5 + .5 * math.sin(q * 2.1 + j * 2); k(o, "scale", t, (z_, z_, z_))
    for q in range(8): g = parts[0]; g.color = (1, 1, 1, .95 if q == 0 else .72 + .10 * math.sin(q * 1.7)); g.keyframe_insert("color", frame=F(a + q * .11))
# needle: cream rod in front of the cards, hides behind a popped card; orange and bent while it drags the strip
def rod(name, m):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = .085; cu.bevel_resolution = 4; cu.use_fill_caps = True; sp = cu.splines.new("POLY"); sp.points.add(24); [setattr(q, "co", (0, 0, -2.80 + 5.6 * i / 24, 1)) for i, q in enumerate(sp.points)]; cu.materials.append(m); o = bpy.data.objects.new(name, cu); o.location.y = -.12; o.parent = root; col.objects.link(o); return o
n1 = rod("Needle", mat("NeedleCream", c=(1, .93, .72), e=1.0)); n2 = rod("NeedleHot", mat("NeedleHot", c=(1, .52, .26), e=1.25)); g1 = quad("NeedleGlow", 1.1, 13.0 * .53, mat("NG", c=(1, .80, .42), e=1.2, alpha="glow_needle.png"), root, -.08); g2 = quad("NeedleGlowHot", 1.3, 13.0 * .53, mat("NGH", c=(1, .34, .10), e=1.3, alpha="glow_needle.png"), root, -.08)
for g in (g1, g2): g.color = (1, 1, 1, .5)
vis(n1, [(0, tw)]); vis(g1, [(0, tf)]); vis(n2, [(tw, te)]); vis(g2, [(tw, tl + .03)])
for o in (n1, n2):      # drops behind the popped card
    for t, y in ((-.1, -.12), (tf, .02), (tw, -.12), (tl + .03, .02)): k(o, "location", t, y, 1)
    for fc in ([c for l in o.animation_data.action.layers for s in l.strips for b in s.channelbags for c in b.fcurves] if hasattr(o.animation_data.action, "layers") else o.animation_data.action.fcurves):
        if fc.data_path == "location": [setattr(p, "interpolation", "CONSTANT") for p in fc.keyframe_points]
for o in (n2, g2):
    for t, r in ((tw, 0), (tw + (tl - tw) * .45, 3.6), (tl - .05, 3.0), (tl + .02, -1.4), (tl + .10, 0)): k(o, "rotation_euler", t, math.radians(r), 1)
# whole strip: ratchet ticks, sag and dutch tilt while it is dragged, slam on the landing
for t, y, r in ((0, 0, 0), (tw, 0, 0), (tw + .16, -.42, .9), (tl - .06, -.55, 1.5), (tl + .03, .16, -.5), (tl + .12, -.05, .15), (tl + .22, 0, 0), (te - .14, 0, 0)): k(root, "location", t, A.y + y, 2); k(root, "rotation_euler", t, math.radians(r), 1)
k(root, "scale", te - .14, (1, 1, 1)); k(root, "scale", te, (1.9, 1, .02)); vis(quad("SlamFlash", 13, 5.4, mat("Flash", c=(1, .86, .62), e=1.3, alpha="glow_card.png"), root, -.4), [(tl, tl + .10)])
STK = mat("Streak", c=(.80, .88, 1), e=.55); import random; random.seed(3)
for i in range(26): o = quad(f"Streak_{i:02d}", random.uniform(1, 3.4), .018, STK, root, -.05, (random.uniform(-5.4, 5.4), random.uniform(-1.9, 1.9))); a = random.uniform(0, .5); vis(o, [(a + j * .28, a + j * .28 + .10) for j in range(5) if a + j * .28 < tf - .75])
cd = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cd); col.objects.link(cam); S.camera = cam; cd.type = "ORTHO"; cd.ortho_scale = 19.2; cam.location = (0, -20, 0); cam.rotation_euler = (math.pi / 2, 0, 0)
R = S.render; R.engine = "CYCLES"; R.resolution_x, R.resolution_y = 1080, 1920; R.film_transparent = True; R.image_settings.file_format = "PNG"; R.image_settings.color_mode = "RGBA"; R.use_motion_blur = True; R.motion_blur_shutter = .10; S.view_settings.view_transform = "Standard"; S.cycles.samples = 24; S.cycles.use_denoising = False; S.cycles.max_bounces = 0; S.cycles.transparent_max_bounces = 16; S.frame_start = 1; S.frame_end = math.ceil(F(te))
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A.out), compress=True); print("ROULETTE_OK", len(bpy.data.objects), "end", S.frame_end)
if A.render:
    p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "CUDA"; p.get_devices(); [setattr(d, "use", True) for d in p.devices]; S.cycles.device = "GPU"
    fl = range(*(lambda a, b: (int(a), int(b) + 1))(*A.frames.split("-"))) if "-" in A.frames else [int(x) for x in A.frames.split(",")]
    for f in fl: S.frame_set(f); R.filepath = os.path.join(os.path.abspath(A.render), f"r_{f:04d}.png"); bpy.ops.render.render(write_still=True)
