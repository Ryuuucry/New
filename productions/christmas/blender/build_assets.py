"""Build one stage 2 asset: run_in_blender.py --empty build_assets.py -- <asset> <out.blend>
Viewer space: x right, y up, z toward the camera. Metres. Origins sit on the floor (sets) or at the grip (props)."""
import json, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *  # noqa: F401,F403

name, out = sys.argv[sys.argv.index("--") + 1:][:2]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
R = random.Random(6)

STEEL = lambda: paint("steel", "#b9bfc4", .27, 1.0, vary=.1)
BRASS = lambda: paint("brass", "#d9a441", .22, 1.0, vary=.12)
DARK = lambda: paint("dark", "#2b3036", .48)
BLACK = lambda: paint("black", "#17191c", .55)
CREAM = lambda: paint("cream", "#ece6d6", .5)
WHITE = lambda: paint("white", "#f1f0ea", .5)
RED = lambda: paint("red", "#c22a22", .42)
AMBER = lambda: paint("amber", "#e89a2c", .4)
GREEN = lambda: paint("green", "#3f9a63", .4)
BLUE = lambda: paint("blue", "#2f5f9e", .42)
GOLD = lambda: paint("gold", "#e2b04a", .26, 1.0, vary=.1)


def arc(R0, R1, z0, z1, a0, a1, mat, cy=1.0, n=56):
    def f(b):
        rows = []
        for i in range(n + 1):
            a = math.radians(a0 + (a1 - a0) * i / n)
            rows.append([b.verts.new(V((r * math.cos(a), cy + r * math.sin(a), z))) for r, z in ((R0, z0), (R0, z1), (R1, z1), (R1, z0))])
        for p, q in zip(rows, rows[1:]):
            for k in range(4):
                j = (k + 1) % 4
                b.faces.new((p[k], p[j], q[j], q[k]))
        b.faces.new(rows[0]); b.faces.new(rows[-1])
    ob = lib_bm(f, mat, name="arc")
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.set_sharp_from_angle(angle=math.radians(40))
    return ob


import lib as _lib
lib_bm = _lib._bm


def toggles(x, y, z, nx, ny, dx, dy, mats=None):
    for i in range(nx):
        for j in range(ny):
            px, py = x + (i - (nx - 1) / 2) * dx, y + (j - (ny - 1) / 2) * dy
            k = R.random()
            if k < .5:
                cyl((px, py, z - .01), (px, py, z + .008), .013, STEEL(), seg=12)
                cyl((px, py, z), (px, py + R.choice((-.018, .018)), z + .034), .0045, STEEL(), seg=8)
            elif k < .8:
                cyl((px, py, z - .01), (px, py, z + .016), .016, R.choice([AMBER, GREEN, RED, CREAM])(), seg=16)
            else:
                cyl((px, py, z - .01), (px, py, z + .026), .02, BLACK(), r2=.016, seg=16)


def gauge(x, y, z, r):
    cyl((x, y, z - .02), (x, y, z + .014), r * 1.14, STEEL(), seg=32)
    cyl((x, y, z), (x, y, z + .018), r, CREAM(), seg=32)
    a = R.uniform(-1, 1)
    box((x + math.sin(a) * r * .3, y + math.cos(a) * r * .3, z + .019), (r * .09, r * .85, .008), RED(), r=(0, 0, -math.degrees(a)), hard=False)
    for i in range(9):
        t = math.radians(-120 + 30 * i)
        box((x + math.sin(t) * r * .8, y + math.cos(t) * r * .8, z + .0185), (r * .06, r * .2, .005), BLACK(), r=(0, 0, -math.degrees(t)), hard=False)


def bolts(pts, z, r=.012):
    for x, y in pts:
        cyl((x, y, z - .01), (x, y, z + .008), r, STEEL(), seg=10)


def sign(t, c, w, h, th, plate, ink):
    box(c, (w, h, .05), plate)
    text(t, (c[0], c[1], c[2] + .026), th, ink, depth=.016)
    bolts([(c[0] + sx * (w / 2 - .02), c[1]) for sx in (-1, 1)], c[2] + .025, .007)


# ------------------------------------------------------------------ sets
def set_capsule():
    hull = cc0("hull", "metal_plate_02", tint="#8ea39c", metal=0, tile=.8)
    panel = cc0("panel", "metal_plate_02", tint="#5d6f74", metal=0, tile=1.6)
    rib = paint("rib", "#6d7f80", .46)
    group("cap-shell")
    arc(1.72, 1.80, -1.16, 1.2, -35.4, 215.4, hull)
    for z in (-.62, .1, .82):
        arc(1.65, 1.74, z - .04, z + .04, -35.0, 215.0, rib)
    for a in (8, 34, 60, 120, 146, 172):
        t = math.radians(a)
        cyl((1.68 * math.cos(t), 1 + 1.68 * math.sin(t), -1.1), (1.68 * math.cos(t), 1 + 1.68 * math.sin(t), 1.15), .022, STEEL() if a in (34, 146) else CREAM(), seg=12)
    box((0, -.05, 0), (2.9, .1, 2.3), cc0("floorplate", "metal_plate_02", tint="#4c5558", metal=0, tile=2))
    for s in (-1, 1):
        x, y = 1.665 * math.cos(math.radians(47)) * s, 1 + 1.665 * math.sin(math.radians(47))
        box((x, y, -.28), (.46, .10, .52), panel, r=(0, 0, 43 * -s))
    finish("cap-shell", width=.012, res=1024)

    group("cap-bulkhead")
    b = cyl((0, 1.0, -1.14), (0, 1.0, -1.04), 1.76, hull, seg=96)
    b.data.set_sharp_from_angle(angle=math.radians(30))
    cs = []
    for s in (-1, 1):
        c = cyl((0, 0, -.3), (0, 0, .3), 1, hull, seg=48)
        c.data.transform(Matrix.Translation(V((s * 1.24, 1.55, -1.09))) @ Matrix.Diagonal((.27, 1, .30, 1)))
        cs.append(c)
    cut(b, cs, width=.012)
    for s in (-1, 1):
        ring((s * 1.24, 1.55, -1.035), 1, .032, STEEL(), sx=.285, sy=.315)
        bolts([(s * 1.24 + .335 * math.cos(k * math.pi / 5), 1.55 + .365 * math.sin(k * math.pi / 5)) for k in range(10)], -1.04, .012)
        box((s * 1.18, .74, -.96), (.52, .58, .22), panel)
        cyl((s * 1.18 - .1, .74, -.83), (s * 1.18 + .1, .74, -.83), .014, STEEL(), seg=12)
        for k in (-.1, .1):
            cyl((s * 1.18 + k, .74, -.86), (s * 1.18 + k, .74, -.825), .012, STEEL(), seg=10)
        box((s * .60, .55, -.98), (.5, .9, .16), rib)
    box((0, 1.52, -1.0), (.92, .74, .12), panel)
    for x, y, r in ((-.28, 1.72, .1), (0, 1.72, .1), (.28, 1.72, .1)):
        gauge(x, y, -.94, r)
    toggles(0, 1.45, -.94, 8, 3, .1, .085)
    box((0, 1.24, -.945), (.8, .05, .04), AMBER())
    sign("GEMINI 6", (-.46, 2.10, -1.02), .92, .21, .135, CREAM(), BLACK())
    box((.52, 2.10, -1.02), (.62, .21, .07), panel)
    toggles(.52, 2.10, -.985, 6, 2, .09, .085)
    for s in (-1, 1):
        tube([(s * .5, 1.9, -1.02), (s * .72, 1.96, -.98), (s * .9, 1.98, -.99), (s * 1.0, 2.2, -1.03)], .016, BLACK())
    finish("cap-bulkhead", width=.01, res=2048)

    group("cap-couches")
    fab = cc0("fab", "fabric_pattern_05", tint="#4a5a70", tile=3, metal=0)
    fab2 = cc0("fab2", "fabric_pattern_05", tint="#c8683a", tile=3, metal=0)
    for x in (-.57, .57):
        box((x, .92, -.05), (.60, .86, .16), fab)
        box((x, 1.40, -.05), (.44, .2, .13), fab2)
        for s in (-1, 1):
            box((x + s * .28, .98, .03), (.085, .62, .12), fab2)
            cyl((x + s * .32, .66, -.08), (x + s * .32, .66, .22), .028, DARK(), seg=16)
            cyl((x + s * .32, .66, .08), (x + s * .27, .42, .08), .02, STEEL(), seg=12)
        box((x, .425, .06), (.60, .09, .34), fab)
        box((x, .20, .03), (.38, .42, .24), DARK())
    finish("cap-couches", width=.03, seg=4, res=1024)

    group("cap-stowage")
    box((0, .55, -.05), (.34, 1.10, .42), panel)
    box((0, .79, .165), (.29, .40, .05), CREAM())
    sign("STOWAGE", (0, 1.045, .16), .31, .085, .05, AMBER(), BLACK())
    box((0, .81, .20), (.25, .25, .03), cc0("velcro", "fabric_pattern_05", tint="#39424c", tile=8, metal=0))
    bolts([(sx * .125, .79 + sy * .175) for sx in (-1, 1) for sy in (-1, 1)], .19, .009)
    cyl((-.07, .45, .20), (.07, .45, .20), .011, STEEL(), seg=12)
    for k in (-.07, .07):
        cyl((k, .45, .15), (k, .45, .205), .01, STEEL(), seg=10)
    box((0, 1.11, -.05), (.30, .03, .36), DARK())
    toggles(0, 1.128, 0, 1, 1, .1, .1)
    finish("cap-stowage", width=.008, res=1024)

    group("cap-dash")
    box((0, -.72, 1.06), (3.0, 2.04, .30), panel)
    box((0, .31, 1.04), (2.6, .05, .26), DARK())
    for i in range(17):
        x = -1.2 + i * .15
        cyl((x, .32, 1.04), (x, .36, 1.04), .022, [AMBER, CREAM, RED, STEEL, GREEN][i % 5](), seg=16)
    for i in range(7):
        gauge(-1.08 + i * .36, .10, 1.21, .11)
    for y in (-.12, -.62, -1.12):
        toggles(0, y, 1.21, 17, 2, .15, .1)
        box((0, y - .14, 1.215), (2.6, .02, .03), STEEL(), hard=False)
    for i in range(5):
        box((-1.0 + i * .5, y + .75, 1.215), (.40, .16, .04), DARK())
    finish("cap-dash", width=.012, res=1024)


def set_mission_control():
    wall = cc0("mwall", "beige_wall_001", tint="#8b9a99", tile=.6)
    group("mc-room")
    box((0, -.05, .65), (8, .1, 9.7), cc0("mfloor", "concrete_floor_painted", tint="#6f7d7c", tile=.7))
    box((0, 1.9, -3.75), (8, 3.8, .16), wall)
    for s in (-1, 1):
        box((s * 3.9, 1.9, -1.2), (.16, 3.8, 5.2), wall)
    slat = paint("slat", "#4d5b60", .6)
    for i in range(18):
        x = -3.7 + i * .435
        if abs(x) > 2.0:
            box((x, 1.7, -3.655), (.09, 3.0, .07), slat)
    box((0, .12, -3.655), (7.7, .24, .07), slat)
    box((0, 3.66, -3.4), (7.8, .18, .8), slat)
    finish("mc-room", width=.012, res=1024, ao_dist=.6)

    group("mc-screen")
    f = paint("frame", "#39444a", .42)
    for y in (1.20, 2.92):
        box((0, y, -3.56), (3.5, .12, .34), f)
    for x in (-1.69, 1.69):
        box((x, 2.06, -3.56), (.115, 1.62, .30), f)
    box((0, 2.06, -3.68), (3.3, 1.64, .06), BLACK())
    sign("MISSION CONTROL", (0, 3.21, -3.5), 2.5, .34, .21, CREAM(), BLACK())
    box((0, 3.03, -3.55), (.5, .12, .1), f)
    for i in range(6):
        cyl((-1.4 + i * .56, 1.20, -3.42), (-1.4 + i * .56, 1.20, -3.37), .03, [AMBER, GREEN, RED][i % 3](), seg=16)
    finish("mc-screen", width=.012, res=1024)

    group("mc-consoles")
    body = cc0("cbody", "metal_plate_02", tint="#7f9490", metal=0, tile=1.2)
    trim = paint("trim", "#39474b", .45)
    for x in (-1.15, 0, 1.15):
        box((x, .32, .50), (1.10, .58, .56), body)
        box((x, .635, .48), (1.14, .055, .74), trim)
        box((x, .345, .79), (.96, .37, .05), trim)
        for k in range(5):
            box((x, .20 + k * .05, .82), (.76, .018, .03), BLACK(), hard=False)
        toggles(x, .485, .815, 10, 1, .085, .08)
        box((x, .05, .5), (1.12, .1, .60), DARK())
        box((x - .28, .68, .30), (.42, .04, .18), DARK())
        toggles_top(x - .28, .70, .30)
    for x, t in ((0, "CAPCOM"), (-1.15, "FIDO"), (1.15, "RETRO")):
        box((x, .69, .76), (.40, .07, .09), DARK())
        sign(t, (x, .785, .76), .52, .15, .098, CREAM(), BLACK())
    sign("MISSION CONTROL", (0, .345, .85), .94, .17, .085, CREAM(), BLACK())
    finish("mc-consoles", width=.012, res=2048)


def toggles_top(x, y, z):
    for i in range(6):
        for j in range(2):
            cyl((x - .16 + i * .064, y - .01, z - .035 + j * .07), (x - .16 + i * .064, y + .012, z - .035 + j * .07), .018,
                [AMBER, CREAM, GREEN, RED][(i + j) % 4](), seg=14)


def set_crew_quarters():
    wall = cc0("qwall", "beige_wall_001", tint="#e2d3b4", tile=.6, gain=1.05)
    dado = paint("dado", "#7fa3a0", .6)
    wood = paint("woodt", "#a56f42", .5, scale=5)
    group("cq-room")
    box((0, -.05, .65), (6.4, .1, 9.9), cc0("qfloor", "concrete_floor_painted", tint="#b59a78", tile=.7))
    w = box((0, 1.6, -1.9), (6.4, 3.2, .16), wall)
    cut(w, [box((-1.42, 1.62, -1.9), (1.0, 1.05, .5), wall, hard=False), box((0, .98, -1.9), (.92, 2.1, .5), wall, hard=False)], width=.008)
    for s in (-1, 1):
        box((s * 3.1, 1.6, -.2), (.16, 3.17, 4.6), wall)
    box((0, 1.6, -4.0), (6.4, 3.2, .16), wall)
    for a, b_ in ((-3.0, -.56), (.56, 3.0)):
        box(((a + b_) / 2, .50, -1.815), (b_ - a, .98, .05), dado)
        box(((a + b_) / 2, 1.0, -1.79), (b_ - a - .02, .06, .08), wood)
    box((0, .5, -3.90), (6.2, .98, .05), dado)
    for s in (-1, 1):
        box((s * .51, 1.02, -1.80), (.11, 2.08, .11), wood)
    box((0, 2.07, -1.80), (1.15, .11, .12), wood)
    sign("CREW QUARTERS", (0, 2.32, -1.80), 1.32, .22, .125, BLUE(), WHITE())
    finish("cq-room", width=.012, res=2048, ao_dist=.5)

    group("cq-blinds")
    for y in (1.10, 2.16):
        box((-1.42, y, -1.80), (1.14, .09, .12), wood)
    for s in (-1, 1):
        box((-1.42 + s * .53, 1.63, -1.80), (.09, 1.1, .12), wood)
        cyl((-1.42 + s * .32, 1.12, -1.86), (-1.42 + s * .32, 2.14, -1.86), .005, CREAM(), seg=8)
    for i in range(15):
        box((-1.42, 1.18 + i * .066, -1.86), (1.0, .007, .055), CREAM(), r=(38, 0, 0), hard=False)
    finish("cq-blinds", width=.006, res=1024)

    group("cq-locker")
    m = cc0("lock", "metal_plate_02", tint="#6f8f8a", metal=0, tile=1)
    for k in range(2):
        x = 1.22 + k * .52
        box((x, .92, -1.52), (.51, 1.84, .46), m)
        box((x, .94, -1.29), (.45, 1.70, .05), m)
        for j in range(5):
            box((x, 1.50 + j * .045, -1.262), (.24, .014, .02), BLACK(), hard=False)
        box((x + .15, .98, -1.255), (.03, .13, .04), STEEL())
    # suit on a hanger rail
    cyl((.72, 1.72, -1.60), (.99, 1.72, -1.60), .014, STEEL(), seg=12)
    cyl((.72, 1.72, -1.60), (.72, 1.72, -1.84), .014, STEEL(), seg=12)
    finish("cq-locker", width=.012, res=1024)

    group("cq-doorframe")      # foreground jambs for the opening peek
    for s in (-1, 1):
        box((s * .62, 1.35, 2.6), (.18, 2.7, .16), dado)
        box((s * .54, 1.34, 2.6), (.05, 2.64, .10), wood)
    box((0, 2.63, 2.6), (1.46, .18, .135), dado)
    finish("cq-doorframe", width=.012, res=1024)


def set_orbit():
    group("orb-earth")
    m = bpy.data.materials.new("earth"); nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); N, L = nt.nodes.new, nt.links.new
    co = N("ShaderNodeTexCoord")
    def noise(s, d, dist=0):
        n = N("ShaderNodeTexNoise"); n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = s, d
        n.inputs["Distortion"].default_value = dist; L(co.outputs["Object"], n.inputs["Vector"]); return n.outputs[0]
    def ramp(src, stops):
        r = N("ShaderNodeValToRGB"); e = r.color_ramp.elements
        e[0].position, e[0].color = stops[0][0], (*lin(stops[0][1]), 1); e[1].position, e[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
        for p, c in stops[1:-1]:
            k = e.new(p); k.color = (*lin(c), 1)
        L(src, r.inputs[0]); return r.outputs[0]
    land = ramp(noise(.10, 9, .4), [(0, "#0d3f7d"), (.47, "#1c66ad"), (.52, "#3f9bc9"), (.535, "#9b8a56"), (.6, "#5d7a45"), (1, "#7e6a44")])
    cl = ramp(noise(.23, 12, 1.6), [(0, "#000000"), (.50, "#000000"), (.66, "#ffffff"), (1, "#ffffff")])
    mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; rg = [s for s in mx.inputs if s.type == "RGBA"]
    L(cl, mx.inputs["Factor"]); L(land, rg[0]); rg[1].default_value = (.93, .95, .98, 1)
    L([s for s in mx.outputs if s.type == "RGBA"][0], b.inputs["Base Color"])
    bp = N("ShaderNodeBump"); bp.inputs["Distance"].default_value = .25; bp.inputs["Strength"].default_value = .5
    L(cl, bp.inputs["Height"]); L(bp.outputs[0], b.inputs["Normal"])
    mr = N("ShaderNodeMapRange"); mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = .42, .85
    L(cl, mr.inputs["Value"]); L(mr.outputs[0], b.inputs["Roughness"])
    n = 48; prof = [(30 * math.sin(math.radians(56 * i / n)), 30 * math.cos(math.radians(56 * i / n)) - 30) for i in range(n + 1)]
    lathe(prof, m, seg=128)
    finish("orb-earth", res=2048, ao_dist=2)

    group("orb-cloud")
    c = paint("cloudm", "#f4f3f7", .85, vary=.10, scale=2.2, bump=.5)
    for x, y, z, r in ((0, .1, 0, .95), (.9, 0, .2, .72), (-.95, -.02, .1, .78), (1.65, -.12, 0, .5), (-1.7, -.14, 0, .52), (.42, .5, -.1, .62),
                       (-.45, .46, -.15, .66), (.1, -.05, .6, .6), (-.7, -.1, .6, .45), (.85, -.12, .62, .42), (2.1, -.2, .1, .3), (-2.15, -.2, .1, .32)):
        ball((x, y + 1, z + .0), r, c, seg=32, s=(1, .8, .9))
    finish("orb-cloud", res=1024, ao_dist=.8)


# ------------------------------------------------------------------ props
def prop_capsule_ext():
    shingle = cc0("shingle", "metal_plate_02", tint="#3b4148", metal=0, tile=.7, gain=.9)
    white = cc0("adapter", "metal_plate_02", tint="#e6e5df", metal=0, tile=.5, gain=.95)
    group("ext-hull")
    h = lathe([(0, 2.72), (.40, 2.72), (.46, 2.66), (.46, 1.98), (.56, 1.90), (1.50, -.62), (1.56, -.70), (1.56, -.86), (1.58, -.88),
               (1.96, -2.34), (1.90, -2.40), (0, -2.40)], [shingle, white, STEEL()], axis="x", seg=72,
              mats=[2, 2, 0, 0, 0, 2, 2, 2, 1, 2, 2])
    c = cyl((0, 0, .72), (0, 0, 2.4), 1, DARK(), seg=48)
    c.data.transform(Matrix.Translation(V((-.12, .02, 0))) @ Matrix.Diagonal((.36, 1, .34, 1)))
    cut(h, [c], width=.012)
    finish("ext-hull", width=.012, res=2048, ao_dist=.5)
    group("ext-trim")
    # window bezel follows the cone: slope (1.50-.56)/(1.90+.62) per metre of x
    k = (1.50 - .56) / 2.52
    def surf(x, y):
        r = 1.50 - (x + .62) * k
        return math.sqrt(max(.01, r * r - y * y))
    pts = []
    for i in range(48):
        a = 2 * math.pi * i / 48
        x, y = -.12 + .385 * math.cos(a), .02 + .365 * math.sin(a)
        pts.append((x, y, surf(x, y)))
    tube(pts, .036, STEEL(), closed=True)
    for i in range(7):      # corrugation beads on the nose section
        cy_x = .9 + i * .14
        rr = 1.50 - (cy_x + .62) * k
        ring((cy_x, 0, 0), rr, .012, DARK(), axis="x", n=48)
    for x, r in ((-1.18, 1.66), (-2.02, 1.876)):
        ring((x, 0, 0), r, .016, STEEL(), axis="x", n=48)
    sl = math.degrees(math.atan((1.96 - 1.58) / 1.46))
    for t, y in (("UNITED", .20), ("STATES", -.12)):
        xc = -1.60; r = 1.58 + (-.88 - xc) * (1.96 - 1.58) / 1.46
        z = math.sqrt(r * r - y * y)
        text(t, (xc, y, z - .004), .23, paint("ink", "#1b2a55", .5), depth=.05, r=(-math.degrees(math.asin(y / r)), sl, 0))
    for a in (60, 120, 240, 300):
        t = math.radians(a); r = 1.86
        p = (-1.96, r * math.sin(t), r * math.cos(t))
        cyl(p, (p[0], p[1] * 1.07, p[2] * 1.07), .07, BLACK(), r2=.1, seg=20)
    cyl((-2.38, 0, 0), (-2.62, 0, 0), .5, DARK(), r2=.7, seg=36)
    finish("ext-trim", width=.008, res=1024)


def prop_pods():
    group("pod")
    hull = cc0("phull", "metal_plate_02", tint="#c9764a", metal=0, tile=2)
    lathe([(0, .56), (.09, .56), (.115, .53), (.115, .36), (.33, -.16), (.35, -.19), (.35, -.36), (.31, -.42), (0, -.42)],
          [hull, WHITE(), DARK()], axis="x", seg=40, mats=[2, 2, 0, 0, 2, 1, 2, 2])
    cyl((-.40, 0, 0), (-.52, 0, 0), .12, DARK(), r2=.19, seg=24)
    ring((-.10, .07, .268), .085, .014, STEEL(), n=20)
    cyl((-.10, .07, .20), (-.10, .07, .272), .085, paint("lit", "#ffd98a", .3), seg=24)
    wood = paint("antler", "#8a5a34", .62)
    for s in (-1, 1):
        z = s * .07
        base = (.10, .20, z)
        tube([base, (.08, .34, z + s * .05), (.0, .46, z + s * .14), (.03, .62, z + s * .18)], .022, wood, taper=.6)
        tube([(.07, .36, z + s * .06), (.16, .44, z + s * .09), (.19, .55, z + s * .10)], .016, wood, taper=.6)
        tube([(.0, .47, z + s * .14), (-.10, .53, z + s * .16), (-.12, .64, z + s * .17)], .015, wood, taper=.6)
    ring((.36, 0, 0), .125, .02, GOLD(), axis="x", n=24)
    finish("pod", res=1024, ao_dist=.15)


def catmull(P, n=6):
    o = []
    for i in range(len(P)):
        a, b, c, d = P[i - 1], P[i], P[(i + 1) % len(P)], P[(i + 2) % len(P)]
        for k in range(n):
            t = k / n
            o.append(tuple(.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in (0, 1)))
    return o


def prop_sleigh():
    group("sleigh")
    red = paint("sred", "#b3241f", .4); red2 = paint("sred2", "#8c1a1c", .5)
    P = [(-1.05, .34), (-1.24, .68), (-1.33, .96), (-1.27, 1.17), (-1.08, 1.17), (-.92, .90), (-.55, .70), (0, .66), (.50, .70), (.86, .92), (1.06, 1.06),
         (1.20, .92), (1.10, .56), (.86, .30), (0, .24), (-.75, .24)]
    side = catmull(P)
    for z in (-.44, .38):
        prism(side, z, z + .06, red)
    box((-.05, .32, 0), (1.70, .08, .82), red2)
    box((-1.12, .74, 0), (.07, .70, .80), red2, r=(0, 0, 4))
    box((.96, .66, 0), (.07, .60, .78), red2, r=(0, 0, -22))
    box((-.42, .47, 0), (.56, .16, .76), cc0("cush", "fabric_pattern_05", tint="#3d6b4a", tile=3, metal=0))
    top = [(-1.33, .96), (-1.27, 1.17), (-1.08, 1.17), (-.92, .90), (-.55, .705), (0, .665), (.50, .705), (.86, .925), (1.06, 1.065), (1.17, 1.0)]
    for z in (-.41, .41):
        tube([(x, y, z) for x, y in top], .034, GOLD())
        r = z * .88
        tube([(-1.30, .03, r), (-.6, .03, r), (.4, .03, r), (.95, .04, r), (1.36, .20, r), (1.46, .52, r), (1.28, .68, r), (1.16, .56, r)], .03, GOLD())
        for x in (-.75, 0, .7):
            cyl((x, .02, r), (x, .30, r), .02, GOLD(), seg=12)
    text("NORTH POLE", (-.02, .455, .442), .185, GOLD(), depth=.03)
    for z in (-.41, .41):
        cyl((1.13, 1.0, z), (1.13, 1.16, z), .018, GOLD(), seg=12)
        ball((1.13, 1.24, z), .085, paint("lamp", "#ffdf9a", .25), seg=24)
        cyl((1.13, 1.30, z), (1.13, 1.36, z), .06, GOLD(), r2=.015, seg=20)
    # sack of toys behind the seat
    ball((-.80, .88, 0), .30, cc0("sack", "fabric_pattern_05", tint="#9a7a4c", tile=4, metal=0), seg=32, s=(.95, 1.12, 1))
    cyl((-.78, 1.16, 0), (-.76, 1.27, 0), .09, cc0("sack", "fabric_pattern_05"), r2=.15, seg=20)
    ring((-.78, 1.18, 0), .095, .018, GOLD(), axis="y", n=24)
    finish("sleigh", width=.005, seg=2, res=2048)


def prop_bells():
    group("bells")
    tube([(-.19, .012, 0), (-.1, 0, 0), (0, -.004, 0), (.1, 0, 0), (.19, .012, 0)], .0065, paint("cord", "#b3322b", .75))
    slot = []
    for i in range(5):
        x, y = -.15 + i * .075, -.040
        b = lathe([(0, .034), (.013, .031), (.024, .024), (.032, .011), (.0342, .002), (.0342, -.002), (.032, -.011), (.024, -.024), (.013, -.031), (0, -.034)],
                  BRASS(), origin=(x, y, 0), seg=32)
        cut(b, [box((x, y - .030, 0), (.05, .022, .007), DARK(), hard=False), box((x, y - .030, 0), (.007, .022, .05), DARK(), hard=False)], width=.0012, seg=1)
        ring((x, y, 0), .0345, .0032, BRASS(), axis="y", n=28)
        ring((x, y + .040, 0), .009, .003, BRASS(), axis="x", n=16)
    finish("bells", res=2048, ao_dist=.03)


def prop_floss():
    m = paint("floss", "#f6f6ee", .6, bump=.02)
    pad = cc0("pad", "fabric_pattern_05", tint="#d8dbd6", tile=20, metal=0)
    ln = [((-.115, .085), (.115, .03)), ((-.115, .02), (.115, .075)), ((-.115, -.075), (.115, -.01)), ((-.115, -.015), (.115, -.085))]
    for i, (a, b) in enumerate(ln):
        g = f"floss_{i + 1}"; group(g)
        z = .052 + .003 * i
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        tube([(a[0], a[1], .004), (a[0] * .7, a[1] * .7 + mid[1] * .3, z), (mid[0], mid[1], z + .004), (b[0] * .7, b[1] * .7 + mid[1] * .3, z), (b[0], b[1], .004)], .0026, m)
        for p in (a, b):
            box((p[0], p[1], .004), (.022, .016, .010), pad)
        finish(g, width=.001, res=512, ao_dist=.03)


def prop_harmonica():
    group("harmonica")
    box((0, 0, 0), (.150, .016, .036), paint("comb", "#7a3f22", .5, scale=20))
    holes = [box((-.048 + i * .032, 0, .018), (.020, .010, .030), BLACK(), hard=False) for i in range(4)]
    cut(bpy.data.objects[PARTS["harmonica"][0]], holes, width=.001, seg=1)
    for s in (-1, 1):
        prof = [(-.071, .0077), (-.071, .012), (-.064, .019), (-.05, .021), (.05, .021), (.064, .019), (.071, .012), (.071, .0077)]
        prism([(x, s * y) for x, y in prof], -.0145, .014, STEEL())
        box((0, s * .0218, -.002), (.085, .004, .014), GOLD(), hard=False)
        for x in (-.073, .073):
            cyl((x * .99, s * .004, -.004), (x * .99, s * .0098, -.004), .004, BRASS(), seg=10)
    finish("harmonica", width=.0015, res=2048, ao_dist=.02)


def prop_mic():
    group("mic")
    lathe([(0, -.060), (.020, -.058), (.025, -.05), (.023, 0), (.027, .046), (.027, .056)], DARK(), seg=32)
    lathe([(.027, .052), (.040, .064), (.043, .086), (.036, .108), (.018, .120), (0, .122)], paint("grille", "#9aa3a8", .36, 1.0, scale=60, bump=.6), seg=36)
    ring((0, .056, 0), .030, .0045, STEEL(), axis="y", n=28)
    box((0, .010, .024), (.016, .032, .010), RED())
    tube([(0, -.055, 0), (.004, -.10, .002), (.03, -.15, .004), (.055, -.13, .004), (.075, -.17, .004), (.10, -.24, .0)], .0055, BLACK())
    finish("mic", width=.002, res=1024, ao_dist=.04)


def prop_headset():
    group("headset")
    pts = [(.272 * math.cos(math.radians(a)), .006 + .286 * math.sin(math.radians(a)), 0) for a in range(0, 181, 12)]
    tube(pts, .0125, DARK())
    for s in (-1, 1):
        cyl((s * .235, 0, 0), (s * .285, 0, 0), .072, DARK(), seg=32)
        cyl((s * .280, 0, 0), (s * .298, 0, 0), .050, paint("cupring", "#c9ced2", .3, 1.0), seg=32)
        ring((s * .242, 0, 0), .064, .016, cc0("pad2", "fabric_pattern_05", tint="#3a3f45", tile=12, metal=0), axis="x", n=28)
    tube([(.272, -.05, .01), (.262, -.13, .05), (.225, -.185, .07), (.165, -.205, .075)], .0065, STEEL())
    ball((.155, -.207, .075), .020, BLACK(), seg=20, s=(1.4, 1, 1))
    finish("headset", res=1024, ao_dist=.05)


def prop_neckring():
    group("neckring")
    m = paint("nblue", "#2c62b0", .32, .0) if name.endswith("blue") else paint("nsteel", "#c3c8cc", .26, 1.0)
    lathe([(.148, .018), (.163, .014), (.170, 0), (.163, -.016), (.148, -.020), (.138, -.012), (.138, .012), (.148, .018)], m, seg=56)
    for k in range(8):
        a = math.radians(45 * k + 22)
        box((.169 * math.cos(a), 0, .169 * math.sin(a)), (.016, .018, .016), STEEL(), r=(0, -math.degrees(a), 0))
    finish("neckring", width=.002, res=512, ao_dist=.05)


def prop_santahat():
    group("santahat")
    fur = cc0("fur", "fabric_pattern_05", tint="#f7f4ee", tile=10, metal=0)
    red = cc0("redfab", "fabric_pattern_05", tint="#c4201f", tile=5, metal=0)
    ring((0, .150, 0), .232, .052, fur, axis="y", n=36, sy=.45)
    c = [(0, .13), (.0, .26), (.05, .38), (.14, .45), (.245, .44), (.315, .37)]
    rr = [.225, .19, .14, .10, .065, .035]
    bm = bmesh.new(); rows = []
    for (x, y), r in zip(c, rr):
        rows.append([bm.verts.new(V((x + r * math.cos(2 * math.pi * i / 36), y + (x > .02) * r * .35 * math.cos(2 * math.pi * i / 36), .45 * r * math.sin(2 * math.pi * i / 36)))) for i in range(36)])
    for a, b in zip(rows, rows[1:]):
        for i in range(36):
            bm.faces.new((a[i], a[(i + 1) % 36], b[(i + 1) % 36], b[i]))
    bm.faces.new(rows[0]); bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("cone"); bm.to_mesh(me); bm.free(); _lib._add(me, red, smooth=True)
    ball((.335, .335, 0), .060, fur, seg=28)
    finish("santahat", res=1024, ao_dist=.08)


def prop_beard():
    group("beard")
    fur = cc0("fur", "fabric_pattern_05", tint="#f7f4ee", tile=10, metal=0)
    for x, y, r in ((-.205, -.115, .055), (.205, -.115, .055), (-.185, -.185, .072), (.185, -.185, .072), (-.125, -.245, .085), (.125, -.245, .085),
                    (-.05, -.285, .092), (.05, -.285, .092), (0, -.35, .075), (-.075, -.33, .065), (.075, -.33, .065)):
        ball((x, y, .03), r, fur, seg=28, s=(1, 1, .45))
    finish("beard", res=1024, ao_dist=.06)


def prop_checklist():
    group("checklist")
    paper = paint("paper", "#f3eedd", .8, vary=.05, bump=.04); ink = paint("ink", "#20262e", .7)
    box((0, .13, 0), (.27, .36, .016), BLUE())
    box((0, .125, .010), (.236, .310, .010), paper)
    text("REENTRY", (0, .245, .0155), .040, paint("rink", "#b3221d", .6), depth=.006)
    for i in range(5):
        y = .195 - i * .042
        box((-.092, y, .015), (.020, .020, .005), ink, hard=False)
        box((.018, y, .015), (.168 - (i % 3) * .030, .010, .005), ink, hard=False)
    cyl((-.045, .308, .008), (.045, .308, .008), .013, STEEL(), seg=16)
    box((0, .296, .014), (.12, .032, .016), STEEL())
    finish("checklist", width=.002, res=1024, ao_dist=.04)


def prop_mug():
    group("mug")
    wh = paint("mugw", "#eeeae0", .35)
    lathe([(0, 0), (.038, 0), (.043, .006), (.043, .100), (.040, .104), (.037, .100), (.037, .078), (0, .078)], [wh, paint("coffee", "#3a2013", .2), BLUE()],
          seg=48, mats=[0, 0, 0, 0, 0, 0, 1])
    ring((0, .072, 0), .0434, .004, BLUE(), axis="y", n=36)
    tube([(.040, .082, 0), (.066, .084, 0), (.078, .056, 0), (.066, .026, 0), (.040, .022, 0)], .0075, wh)
    finish("mug", res=1024, ao_dist=.05)


def prop_sketch():
    group("sketch")
    paper = paint("paper", "#f7f1df", .82, vary=.05, bump=.04); ink = paint("pencil", "#23365e", .7); red = paint("rpen", "#c02a22", .65)
    box((0, .19, 0), (.52, .38, .010), paper)
    text("DON'T TELL", (0, .325, .0065), .058, red, depth=.005)
    text("HOUSTON", (0, .255, .0065), .058, red, depth=.005)
    z = .0065
    tube([(-.17, .10, z), (-.18, .175, z), (-.14, .16, z), (-.11, .12, z), (.02, .115, z), (.09, .15, z), (.13, .20, z), (.155, .17, z), (.12, .10, z), (.05, .07, z), (-.12, .07, z), (-.17, .10, z)], .0042, ink)
    tube([(-.20, .035, z), (-.05, .033, z), (.11, .035, z), (.185, .07, z), (.165, .105, z)], .0042, ink)
    for x in (-.11, .06):
        cyl((x, .034, z), (x, .072, z), .0036, ink, seg=8)
    for k in range(3):
        x, y = .195 + (k % 2) * .025, .13 + k * .045
        tube([(x - .014, y, z), (x, y + .014, z), (x + .014, y, z), (x, y - .014, z), (x - .014, y, z)], .003, red)
    finish("sketch", width=.002, res=1024, ao_dist=.03)


BUILD = {"set-capsule": set_capsule, "set-mission-control": set_mission_control, "set-crew-quarters": set_crew_quarters, "set-orbit": set_orbit,
         "prop-capsule-ext": prop_capsule_ext, "prop-pods": prop_pods, "prop-sleigh": prop_sleigh, "prop-bells": prop_bells, "prop-floss": prop_floss,
         "prop-harmonica": prop_harmonica, "prop-mic": prop_mic, "prop-headset": prop_headset, "prop-neckring": prop_neckring, "prop-neckring-blue": prop_neckring,
         "prop-santahat": prop_santahat, "prop-beard": prop_beard, "prop-checklist": prop_checklist, "prop-mug": prop_mug, "prop-sketch": prop_sketch}
BUILD[name]()
for me in list(bpy.data.meshes):
    if not me.users:
        bpy.data.meshes.remove(me)
objs = [o.name for o in bpy.data.objects if o.type == "MESH"]
lo = [min((o.matrix_world @ Vector(c))[i] for o in bpy.data.objects if o.type == "MESH" for c in o.bound_box) for i in range(3)]
hi = [max((o.matrix_world @ Vector(c))[i] for o in bpy.data.objects if o.type == "MESH" for c in o.bound_box) for i in range(3)]
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print("@@JSON@@" + json.dumps({"ok": True, "asset": name, "objects": objs, "min": [round(x, 3) for x in lo], "max": [round(x, 3) for x in hi]}))
