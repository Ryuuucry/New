#!/usr/bin/env python3
"""v3 scene: v2 cameras, skies, astrolabe and cuts + IK-rig performance (rig_and_anim) + three-layer textured worlds (world_kit).
  blender -b --python build_preview_v3.py -- --timeline T.json --hero hero_char.blend --out scene.blend"""
import argparse, json, math, sys, random
from pathlib import Path
import bpy, bmesh
from mathutils import Matrix, Vector, noise as mnoise
SK = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(SK / "scripts"))
import scene_helpers as sh, rig_and_anim as rg, world_kit as wk
V = Vector
ap = argparse.ArgumentParser(); ap.add_argument("--timeline", required=True); ap.add_argument("--hero", default=str(SK / "assets/characters/hero_char.blend"))
ap.add_argument("--out", required=True); ap.add_argument("--dur", type=float, default=30.0); ap.add_argument("--samples", type=int, default=16)
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
FPS = 30; T = json.loads(Path(A.timeline).read_text()); L = {l["id"]: l for l in T["lines"]}
random.seed(4)

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
backend = sh.configure_cycles_gpu(S, 1080, 1920, FPS, "preview")
S.cycles.samples = A.samples; S.cycles.adaptive_threshold = .06; S.cycles.max_bounces = 4; S.cycles.diffuse_bounces = 1; S.cycles.glossy_bounces = 2
S.cycles.sample_clamp_indirect = 4; S.cycles.sample_clamp_direct = 0; S.cycles.caustics_reflective = S.cycles.caustics_refractive = False
S.render.image_settings.file_format = "PNG"; S.render.image_settings.color_mode = "RGB"; S.render.image_settings.compression = 15
S.frame_start, S.frame_end = 1, int(A.dur * FPS)
look = sh.apply_ref_look(S)
for g_ in bpy.data.node_groups:
    for n_ in g_.nodes:
        if n_.type == 'GLARE' and 'Strength' in n_.inputs: n_.inputs['Strength'].default_value *= 1.25

# ------------------------------------------------------------------ materials
def emis(n, c, s): return sh.build_emissive_material(n, (*c, 1), s)
def pbr(n, c, r=.4, m=0., bump=0, scale=6, e=None, es=0, coat=0):
    x = bpy.data.materials.new(n); x.use_nodes = True; nt = x.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Metallic"].default_value = m; b.inputs["Coat Weight"].default_value = coat
    g = nt.nodes.new("ShaderNodeTexCoord"); no = nt.nodes.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = scale; no.inputs["Detail"].default_value = 8
    nt.links.new(g.outputs["Object"], no.inputs["Vector"]); mr = nt.nodes.new("ShaderNodeMapRange"); nt.links.new(no.outputs[0], mr.inputs[0])
    mr.inputs[1].default_value = .3; mr.inputs[2].default_value = .7; mr.inputs[3].default_value = max(.05, r - .12); mr.inputs[4].default_value = r + .12; nt.links.new(mr.outputs[0], b.inputs["Roughness"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = .03; nt.links.new(no.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    if e: b.inputs["Emission Color"].default_value = (*e, 1); b.inputs["Emission Strength"].default_value = es
    return x
GOLD = pbr("Mat_AstrolabeGold", (.95, .58, .16), .28, 1, .05, 3, (1, .55, .14), .55)
GOLDHOT = emis("Mat_AstrolabeNode", (1, .72, .28), 3.2)
BASALT = wk.tex_mat("Mat_Basalt", "slate", (.62, .56, .70), .55, (.32, .70), 1.0); IRON = pbr("Mat_SpireIron", (.022, .016, .022), .7, .2, .3, .4)
FIRE = emis("Mat_Fire", (1, .045, .006), 3.2); EMBER = emis("Mat_Ember", (1, .20, .03), 9)
BEAM = emis("Mat_BeamCore", (1, .030, .010), 7); ROCK = pbr("Mat_Rock", (.12, .10, .115), .8, 0, 1, 3)
OCORE = emis("Mat_OmegaCore", (1, .035, .008), 4.5)
import omega_core_fx; omega_core_fx.apply()
GLYPH = emis("Mat_Glyph", (1, .62, .18), 2.6)

def link(o, name=None):
    if name: o.name = name
    for c in list(o.users_collection): c.objects.unlink(o)
    S.collection.objects.link(o); return o
def mesh(name, build, mat, smooth=False):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); build(bm); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); S.collection.objects.link(o); me.materials.append(mat)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return o
def empty(name, el=None, hold=0):
    o = bpy.data.objects.new(name, None); S.collection.objects.link(o)
    if el: o["element_3d_id"] = el; o["hold_frames"] = hold
    return o
def torus(name, R, r, mat, par):
    bpy.ops.mesh.primitive_torus_add(major_segments=160, minor_segments=8, major_radius=R, minor_radius=r); o = link(bpy.context.object, name)
    o.data.transform(Matrix.Rotation(math.pi / 2, 4, "X")); o.data.materials.append(mat); o.parent = par
    for p in o.data.polygons: p.use_smooth = True
    return o

# ------------------------------------------------------------------ sky (camera rays) + dim fill (everything else)
w = bpy.data.worlds.new("RefSky"); S.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); N = nt.nodes.new; K = nt.links.new
tc = N("ShaderNodeTexCoord"); mp = N("ShaderNodeMapping"); K(tc.outputs["Generated"], mp.inputs[0])
ims = []
for f in ("sky_navy.jpg", "sky_crimson.jpg"):
    e = N("ShaderNodeTexEnvironment"); e.image = bpy.data.images.load(str(SK / "assets/decals/skies" / f)); e.interpolation = "Cubic"; K(mp.outputs[0], e.inputs[0]); ims.append(e)
SKYMIX = N("ShaderNodeValue"); SKYMIX.name = "SkyMix"
mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; K(SKYMIX.outputs[0], mx.inputs[0]); K(ims[0].outputs[0], mx.inputs[6]); K(ims[1].outputs[0], mx.inputs[7])
cam_bg = N("ShaderNodeBackground"); cam_bg.inputs[1].default_value = 2.1; K(mx.outputs[2], cam_bg.inputs[0])
fc = N("ShaderNodeMix"); fc.data_type = "RGBA"; K(SKYMIX.outputs[0], fc.inputs[0]); fc.inputs[6].default_value = (.05, .09, .34, 1); fc.inputs[7].default_value = (.24, .035, .08, 1)
fl = N("ShaderNodeBackground"); fl.inputs[1].default_value = .42; K(fc.outputs[2], fl.inputs[0])
lp = N("ShaderNodeLightPath"); ms = N("ShaderNodeMixShader"); K(lp.outputs["Is Camera Ray"], ms.inputs[0]); K(fl.outputs[0], ms.inputs[1]); K(cam_bg.outputs[0], ms.inputs[2]); o = N("ShaderNodeOutputWorld"); K(ms.outputs[0], o.inputs[0])

# ------------------------------------------------------------------ heroes
root, arm, eye = sh.load_locked_hero_character(A.hero); hero_scale = root.scale.copy()
root["character_asset"] = "hero_char_v3_locked"
eyeS = next(n for n in eye.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"]
root2, arm2, _ = sh.load_locked_hero_character(A.hero) if False else (None, None, None)
before = set(bpy.data.objects); 
with bpy.data.libraries.load(A.hero, link=False) as (src, dst): dst.collections = ["Hero_Darkseid"]
S.collection.children.link(dst.collections[0]); dst.collections[0].name = "Brother"
new = [o for o in bpy.data.objects if o not in before]
root2 = next(o for o in new if o.name.startswith("Hero_Darkseid_Root")); arm2 = next(o for o in new if o.type == "ARMATURE"); root2.name = "Brother_Root"; arm2.name = "Brother_Armature"
BSK = pbr("Mat_Brother", (.030, .060, .15), .55, 0, .25, 14); BCL = pbr("Mat_BrotherCloth", (.016, .018, .035), .6, .1, .2, 12); BEY = emis("Mat_BrotherEyes", (.25, .65, 1), 6)
for o in new:
    if o.type != "MESH": continue
    if any(k in o.name for k in ("Cowl", "Omega", "Trim", "Glow")): bpy.data.objects.remove(o); continue
    o.data.materials.clear(); o.data.materials.append(BEY if "Eyes" in o.name else BSK if any(k in o.name for k in ("Body", "Head", "brow", "Arm_", "Hands")) else BCL)
brother = [root2] + [c for c in root2.children_recursive]

def bone_at(ar, name, fr, tail=False):
    S.frame_set(fr); bpy.context.view_layer.update(); e = ar.evaluated_get(bpy.context.evaluated_depsgraph_get()); p = e.pose.bones[name]; return e.matrix_world @ (p.tail if tail else p.head)

# ------------------------------------------------------------------ lights: soft neutral-warm key, hard saturated rims (ref ratio ~6:1 key:fill)
def area(n, loc, tgt, col, e, size, par=None):
    d = bpy.data.lights.new(n, "AREA"); d.color = col; d.energy = e; d.size = size; o = bpy.data.objects.new(n, d); S.collection.objects.link(o); o.location = loc; sh._point_at(o, V(tgt)); o.visible_camera = False
    if par: o.parent = par
    return o
RIG = empty("LightRig")
KEY = area("Key_Neutral", (-2.3, -3.6, 3.7), (0, 0, 1.6), (1, .84, .68), 1, 1.5, RIG); RB = area("Rim_Blue", (2.5, 1.7, 2.7), (0, 0, 1.55), (.10, .28, 1), 1, 1.1, RIG)
RC = area("Rim_Crimson", (-2.4, 1.9, 2.3), (0, 0, 1.5), (1, .20, .045), 1, 1.1, RIG); UP = area("Under_Fire", (.3, -1.8, -.6), (0, 0, 1.4), (1, .22, .04), 1, 1.8, RIG)
FI = area("Fill_Blue", (3.2, -3.4, 1.4), (0, 0, 1.4), (.22, .36, 1), 1, 2.4, RIG)

# ------------------------------------------------------------------ 3D elements
RING = empty("E4_Astrolabe", "E4_astrolabe_halo", 900); R1 = empty("Astro_A"); R2 = empty("Astro_B"); R1.parent = R2.parent = RING
for n, R, r, p in (("a", 1.62, .010, R1), ("b", 1.70, .022, R1), ("c", 1.76, .007, R1), ("d", 2.02, .010, R2), ("e", 2.62, .004, R2)): torus("Ring_" + n, R, r, GOLD, p)
def polar(bm, a, r, dims): bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Rotation(a, 4, "Y") @ Matrix.Translation((r, 0, 0)) @ Matrix.Diagonal((*dims, 1)))
def ticks(bm):
    for i in range(144): polar(bm, i * math.tau / 144, 1.86, (.10 if i % 6 else .17, .008, .007))
    for i in range(12): polar(bm, (i + .5) * math.tau / 12, 2.24 if i % 3 else 2.42, (.40 if i % 3 else .78, .008, .008))
mesh("Ring_ticks", ticks, GOLD).parent = R1
mesh("Ring_nodes", lambda bm: [bmesh.ops.create_cube(bm, size=.085, matrix=Matrix.Rotation(i * math.tau / 12, 4, "Y") @ Matrix.Translation((2.02, 0, 0)) @ Matrix.Rotation(math.pi / 4 * (i % 2), 4, "Y")) for i in range(12)], GOLDHOT).parent = R2
# equation halo (new focal element for "Anti-Life Equation")
EQ = empty("E6_Equation", "E6_anti_life_equation_halo", 60); fnt = None
fnt = bpy.data.fonts.load(str(SK / "fonts/DejaVuSans-Bold.ttf"))
eqs = ["Ω = ∫ will dt → 0", "∀x : life(x) = −x", "Σ fear ≥ ∞", "∂hope / ∂t < 0", "love ÷ lies = 0", "self ∉ Ω"] if fnt else ["W = 0"] * 6
for ringi, (R, z, sz, k) in enumerate(((.86, 2.30, .15, 3), (1.02, 1.30, .15, 4), (.90, .72, .14, 3))):
    e = empty(f"EqRing{ringi}"); e.parent = EQ; e.location.z = z
    for i in range(k):
        c = bpy.data.curves.new("eq", "FONT"); c.body = eqs[(i + ringi * 2) % 6]; c.size = sz; c.extrude = .004; c.align_x = "CENTER"; c.materials.append(GLYPH)
        if fnt: c.font = fnt
        o = bpy.data.objects.new("Eq_%d_%d" % (ringi, i), c); S.collection.objects.link(o); a = i * math.tau / k; o.parent = e; o.location = (R * math.sin(a), -R * math.cos(a), 0); o.rotation_euler = (math.pi / 2, 0, a)
# throne (v1 asset, re-shaded + tapered crown fins)
THR = empty("Throne", "E2_throne", 60)
for n, d, l, m in (("Plinth", (2.6, 1.5, .3), (0, 0, .15), BASALT), ("Seat", (1.6, 1.05, .6), (0, 0, .6), BASALT), ("Back", (1.45, .3, 3.6), (0, .56, 2.1), BASALT), ("ArmL", (.3, 1.15, 1.2), (.92, 0, .9), IRON), ("ArmR", (.3, 1.15, 1.2), (-.92, 0, .9), IRON), ("TL", (.05, .12, 3.7), (.74, .42, 2.2), GOLD), ("TR", (.05, .12, 3.7), (-.74, .42, 2.2), GOLD)):
    o = mesh("Throne_" + n, lambda bm: bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Diagonal((*d, 1))), m); o.location = l; o.parent = THR; wk.uv_box(o.data, .8); sh.apply_smooth_bevel(o, .03, 2)
def fins(bm):
    for i in range(-4, 5):
        hgt = 2.0 - abs(i) * .30; bmesh.ops.create_cone(bm, cap_ends=True, segments=4, radius1=.17, radius2=.012, depth=hgt, matrix=Matrix.Translation((i * .165, .56, 3.55 + hgt / 2)) @ Matrix.Rotation(i * .06, 4, "Y") @ Matrix.Diagonal((.9, .5, 1, 1)))
o = mesh("Throne_Fins", fins, IRON); o.parent = THR; sh.apply_smooth_bevel(o, .015, 2)
THR.location.y = .95; pl = bpy.data.objects["Throne_Plinth"]; pl.scale.y = 2; pl.location.y = -.5      # he stands before the throne, not inside the seat
mesh("Throne_Glow", lambda bm: bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation((0, .40, 2.6)) @ Matrix.Diagonal((.035, .02, 2.4, 1))), FIRE).parent = THR
# Apokolips: fire pits + spires seen over his shoulder; distance fades to crimson haze
CITY = empty("Apokolips", "E7_apokolips_vista", 60)
def haze(m, col=(.17, .010, .022), d0=18, d1=130):
    nt = m.node_tree; out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); s = out.inputs[0].links[0].from_socket; cd = nt.nodes.new("ShaderNodeCameraData"); mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = d0; mr.inputs[2].default_value = d1; nt.links.new(cd.outputs["View Distance"], mr.inputs[0])
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*col, 1); mm = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(mr.outputs[0], mm.inputs[0]); nt.links.new(s, mm.inputs[1]); nt.links.new(e.outputs[0], mm.inputs[2]); nt.links.new(mm.outputs[0], out.inputs[0]); return m
def firepit():
    m = emis("Mat_FirePit", (1, .10, .012), 4); nt = m.node_tree; e = next(n for n in nt.nodes if n.type == "EMISSION"); t = nt.nodes.new("ShaderNodeTexCoord"); n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = .35; n.inputs["Detail"].default_value = 7; nt.links.new(t.outputs["Object"], n.inputs[0])
    rr = nt.nodes.new("ShaderNodeValToRGB"); q = rr.color_ramp.elements; q[0].position = .38; q[0].color = (.10, .003, .001, 1); q[1].position = .66; q[1].color = (1, .24, .03, 1); x = q.new(.52); x.color = (.9, .05, .006, 1); nt.links.new(n.outputs[0], rr.inputs[0]); nt.links.new(rr.outputs[0], e.inputs[0]); return m
GR = wk.tex_mat("Mat_ApokGround", "lava", (.5, .35, .38), .8, (.5, .95), 1.2, 0, ((.20, .016, .026), 14, 125), None, 2.0, None); SP = wk.tex_mat("Mat_ApokSpire", "cliff", (.42, .34, .40), .5, (.35, .8), 1.0, .1, ((.20, .016, .026), 16, 130), ((-.5, .3, -.6), (1, .10, .02), .5)); PIT = haze(firepit(), (.10, .006, .012), 30, 170)
def vista(bm):
    n = 110; W_ = [[bm.verts.new((-95 + 190 * i / n, 4 - 185 * (j / n) ** 1.4, -16 + 2.6 * mnoise.fractal(V((i * .11, j * .11, 3)), 1, 2, 5))) for i in range(n + 1)] for j in range(n + 1)]
    for j in range(n):
        for i in range(n): bm.faces.new((W_[j][i], W_[j][i + 1], W_[j + 1][i + 1], W_[j + 1][i]))
o = mesh("ENV_ApokVista", vista, GR, True); wk.uv_box(o.data, .060); o.parent = CITY
def pits(bm):
    for (x, y, r) in ((-9, -34, 5.2), (13, -52, 7), (-24, -70, 9), (4, -92, 10), (34, -88, 9), (-46, -112, 13), (22, -130, 13), (-12, -140, 12), (60, -140, 14)):
        bmesh.ops.create_circle(bm, cap_ends=True, segments=40, radius=r, matrix=Matrix.Translation((x, y, -15.9)))
mesh("Apok_Pits", pits, PIT).parent = CITY; bpy.data.objects['Apok_Pits'].location.z = .9
def spires(bm):
    for i in range(60):
        x = random.uniform(-80, 80); y = random.uniform(-30, -165)
        if abs(x) < 7 and y > -70: x += 14 * (1 if x > 0 else -1)
        hh = random.uniform(12, 40); wk.tower(bm, x, y, -17, hh, hh * random.uniform(.08, .15), i, random.uniform(-.03, .03))
o = mesh("ENV_ApokSpires", spires, SP); wk.uv_box(o.data, .10); o.parent = CITY
def slits(bm):      # lit windows on the near spires
    rr = random.Random(8)
    for i in range(90): x = rr.uniform(-60, 60); y = rr.uniform(-34, -120); bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation((x, y, rr.uniform(-13, 8))) @ Matrix.Diagonal((.10, .10, rr.uniform(.5, 1.8), 1)))
mesh("Apok_Slits", slits, FIRE).parent = CITY
LEDGE = wk.tex_mat("Mat_Ledge", "rock35", (.62, .50, .54), .6, (.4, .9), 1.2, 0, None, None, 0, "slate")
def ledge(bm):      # broken cliff he walks out on, flat where he steps
    n = 90; Rr = [.02 + 3.6 * (i / 40) for i in range(41)]; rows = []
    for r in Rr:
        row = []
        for k in range(n):
            a = math.tau * k / n; e = 1.55 + .55 * mnoise.noise(V((math.cos(a) * 1.7, math.sin(a) * 1.7, 4))) + 1.6 * max(0, math.sin(a)); t = min(1, r / e); d = max(0, r - e); x, y = min(r, e + d * .22) * math.cos(a), min(r, e + d * .22) * math.sin(a); row.append(bm.verts.new((x, y, -.012 - .02 * abs(mnoise.noise(V((x * 3, y * 3, 0)))) - d * 2.6 - .25 * d * mnoise.noise(V((x * 2, y * 2, d))))))
        rows.append(row)
    bm.faces.new(rows[0])
    for a, b in zip(rows, rows[1:]):
        for k in range(n): bm.faces.new((a[k], b[k], b[(k + 1) % n], a[(k + 1) % n]))
o = mesh("ENV_ApokLedge", ledge, LEDGE, True); wk.uv_box(o.data, .5); o.parent = CITY
# ------------------------------------------------------------------ three-layer worlds: WN = void plateau (navy), WC = Apokolips plateau (crimson)
HZN, HZC = (.020, .040, .165), (.190, .014, .026)
def world(nm, tint, hz, rimc, lava, sd):
    W = empty(nm); gr = wk.tex_mat("Mat_Ground_" + nm, "lava" if lava else "rocks", tint, .62, (.38, .92), 1.1, 0, (hz, 6, 62), None, lava, "rock35" if lava else "cliff", True)
    ob = wk.tex_mat("Mat_Obelisk_" + nm, "cliff", tint, .42, (.30, .75), 1.0, .05, (hz, 9, 78), rimc); ri = wk.tex_mat("Mat_Ridge_" + nm, "rocks", tint, .35, (.5, .9), .8, 0, (tuple(h * .80 for h in hz), 20, 120), rimc); da = wk.tex_mat("Mat_Dais_" + nm, "slate", tint, .85, (.16, .62), .9, 0, None, None, 0, None, False)
    wk.terrain(gr, W, sd); wk.dais(da, None, W); wk.skyline(ob, W, sd, 36); wk.ridge(ri, W, sd)
    t = torus("Inlay_" + nm, 1.355, .010, GOLD if not lava else FIRE, W); t.data.transform(Matrix.Rotation(math.pi / 2, 4, "X")); t.location.z = -.010; t2 = torus("Inlay2_" + nm, 3.12, .008, GOLD if not lava else FIRE, W); t2.data.transform(Matrix.Rotation(math.pi / 2, 4, "X")); t2.location.z = -.02
    wk.mist(W, tuple(min(1, h * 2.6) for h in hz), [(0, 7.5, -.6, 26, 3.2, 0), (-5, 15, -.8, 40, 6, .15), (8, 28, -1, 70, 11, -.1), (9.5, 2, -.6, 22, 3.4, -1.5), (17, 4, -.8, 40, 7, -1.45)], .55); return W
WN = world("WorldNavy", (.62, .74, 1.12), HZN, ((-.7, -.25, .5), (.10, .30, 1), .30), 0, 3.1); WC = world("WorldCrimson", (.72, .56, .62), HZC, ((.55, -.3, -.35), (1, .13, .03), .42), 1.5, 7.7)
# Omega force core above the palm
CORE = empty("E3_OmegaCore", "E3_palm_omega_core", 60); mesh("Core_ball", lambda bm: bmesh.ops.create_icosphere(bm, subdivisions=4, radius=.062), OCORE, True).parent = CORE
CR = []
for i, (R, t) in enumerate(((.115, (.5, .2, 0)), (.15, (-.6, .5, .3)), (.185, (1.2, -.3, .6)))): o = torus(f"Core_ring{i}", R, .0035, GOLDHOT if i == 1 else GOLD, CORE); o.rotation_euler = t; CR.append((o, t))
CL = bpy.data.lights.new("CoreLight", "POINT"); CL.color = (1, .10, .03); CL.energy = 13; CL.shadow_soft_size = .08; o = bpy.data.objects.new("CoreLight", CL); S.collection.objects.link(o); o.parent = CORE
# moon target + debris
MOON = empty("E5_Moon", "E5_omega_beams_target", 60)
def rockm(rad, sub, amp, sd):
    def f(bm):
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=rad)
        for v in bm.verts: q = v.co.normalized(); v.co *= 1 + amp * mnoise.fractal(q * 1.7 + V((sd, 0, 0)), 1, 2, 5) - amp * .8 * max(0, mnoise.noise(q * 3.1 + V((0, sd, 0))) - .25)
    return f
mb = mesh("Moon_body", rockm(.95, 6, .16, 3), ROCK, True); mb.parent = MOON
SH = []
for i in range(26):
    o = mesh(f"Shard{i}", rockm(random.uniform(.03, .12), 3, .7, i), ROCK); o.parent = MOON; d = V((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized(); SH.append((o, d, random.uniform(1.2, 3.4)))
FLB = mesh("Moon_flash", lambda bm: bmesh.ops.create_icosphere(bm, subdivisions=4, radius=.55), emis("Mat_ImpactFlash", (1, .22, .05), 12), True); FLB.parent = MOON
FL = bpy.data.lights.new("ImpactLight", "POINT"); FL.color = (1, .16, .04); FL.energy = 0; o = bpy.data.objects.new("ImpactLight", FL); S.collection.objects.link(o); o.parent = MOON; o.location = (-.3, -1.6, .3)
# world he unmakes
EARTH = empty("E8_World", "E8_world_goes_dark", 60); em = bpy.data.materials.new("Mat_World"); em.use_nodes = True; nt = em.node_tree; b = nt.nodes["Principled BSDF"]; N = nt.nodes.new; K = nt.links.new
tc = N("ShaderNodeTexCoord"); n1 = N("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 2.6; n1.inputs["Detail"].default_value = 11; K(tc.outputs["Object"], n1.inputs[0]); r1 = N("ShaderNodeValToRGB"); K(n1.outputs[0], r1.inputs[0]); e = r1.color_ramp.elements
e[0].position = .47; e[0].color = (.006, .05, .26, 1); e[1].position = .56; e[1].color = (.16, .15, .06, 1); q = e.new(.515); q.color = (.02, .13, .05, 1); q = e.new(.505); q.color = (.02, .20, .40, 1)
n2 = N("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 3.6; n2.inputs["Detail"].default_value = 10; n2.inputs["Distortion"].default_value = 1.1; K(tc.outputs["Object"], n2.inputs[0]); r2 = N("ShaderNodeValToRGB"); K(n2.outputs[0], r2.inputs[0]); r2.color_ramp.elements[0].position = .52; r2.color_ramp.elements[1].position = .70
m1 = N("ShaderNodeMix"); m1.data_type = "RGBA"; K(r2.outputs[0], m1.inputs[0]); K(r1.outputs[0], m1.inputs[6]); m1.inputs[7].default_value = (.85, .9, 1, 1)
DEAD = N("ShaderNodeValue"); DEAD.name = "Dead"; vo = N("ShaderNodeTexVoronoi"); vo.feature = "DISTANCE_TO_EDGE"; vo.inputs["Scale"].default_value = 4.5; wn = N("ShaderNodeMix"); wn.data_type = "RGBA"; wn.inputs[0].default_value = .14; K(tc.outputs["Object"], wn.inputs[6]); K(n1.outputs[1], wn.inputs[7]); K(wn.outputs[2], vo.inputs["Vector"])
m2 = N("ShaderNodeMix"); m2.data_type = "RGBA"; K(DEAD.outputs[0], m2.inputs[0]); K(m1.outputs[2], m2.inputs[6]); m2.inputs[7].default_value = (.012, .010, .013, 1); K(m2.outputs[2], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .45
cr = N("ShaderNodeMapRange"); K(vo.outputs[0], cr.inputs[0]); cr.inputs[1].default_value = 0; cr.inputs[2].default_value = .05; cr.inputs[3].default_value = 9; cr.inputs[4].default_value = 0; mu = N("ShaderNodeMath"); mu.operation = "MULTIPLY"; K(cr.outputs[0], mu.inputs[0]); K(DEAD.outputs[0], mu.inputs[1])
lw = N("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .25; at = N("ShaderNodeMath"); at.operation = "MULTIPLY_ADD"; K(lw.outputs["Facing"], at.inputs[0]); at.inputs[1].default_value = 0; K(mu.outputs[0], at.inputs[2]); b.inputs["Emission Color"].default_value = (1, .09, .015, 1); K(at.outputs[0], b.inputs["Emission Strength"])
mesh("World_ball", lambda bm: bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=48, radius=.265), em, True).parent = EARTH
# embers
EMB = empty("Embers"); 
def emb(bm):
    for i in range(150): a = random.uniform(0, math.tau); r = random.uniform(.8, 4.2); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=random.choice((.004, .006, .010)), matrix=Matrix.Translation((r * math.cos(a), r * math.sin(a) + 1.0, random.uniform(-2.5, 5.5))))
mesh("Embers_mesh", emb, EMBER).parent = EMB

# ------------------------------------------------------------------ shots (all boundaries from VO)
st = lambda i: L[i]["start"]; wd = lambda i, k: L[i]["words"][k][1]
twist = L["fake"]["end"] + .28
B = dict(hook=0, title=st("name") - .10, prince=st("prince") - .10, fire=st("fire") - .08, brother=st("brother") - .10, steal=st("steal") - .06, stone=st("stone") - .08, eyes=st("eyes") - .08,
         beams=st("beams") - .10, hit=wd("beams", 6) - .05, throne=st("throne") - .12, anti=st("anti") - .08, solve=st("solve") - .10, cta=st("cta") - .16)
order = list(B); ends = [B[k] for k in order[1:]] + [A.dur]; F = {k: (int(round(B[k] * FPS)) + 1, int(round(e * FPS))) for k, e in zip(order, ends)}
ez = lambda u: 1 - (1 - u) ** 1.7
# cam pos0,pos1, look0,look1, lens0,lens1, f-stop, focus point | sky | lights key,rimB,rimC,under,fill | pose l,r + (yaw,pitch,torso,lean) start->end | ring(loc,scale) | visible
SHOT = {
 "hook":   dict(c=((0, -3.7, 1.15), (0, -3.1, 1.20)), l=((0, 0, .81), (0, 0, .97)), z=(40, 42), f=5.6, sky=0, li=(26, 200, 40, 0, 10), p=("behind", "behind"), h=((0, 8, 0, 0), (0, -3, 0, -2)), ring=((0, 1.6, 1.75), 1), v=("WN",)),
 "title":  dict(c=((.62, -2.55, 1.10), (.10, -2.15, 1.28)), l=((0, 0, 1.05), (0, 0, 1.25)), z=(36, 39), f=4, sky=1, li=(520, 420, 260, 16, 60), p=("behind", "behind"), h=((-10, 5, -10, 0), (0, -2, 0, -4)), ring=((.05, 1.5, 1.95), .95), v=("WC","EMB",)),
 "prince": dict(c=((.66, 2.9, 2.55), (.38, 3.4, 2.90)), l=((-.35, -8, -.6), (0, -8, -.3)), z=(30, 28), f=8, sky=1, li=(30, 330, 420, 90, 40), p=("behind", "behind"), h=((12, 0, 0, 0), (-6, -3, 0, -3)), ring=None, v=("CITY", "EMB"), foc=(0, 0, 1.7)),
 "fire":   dict(c=((-.80, -1.85, .95), (-.42, -1.70, 1.22)), l=((-.06, 0, 1.62), (-.15, 0, 1.74)), z=(32, 32), f=3.5, sky=1, li=(230, 420, 330, 170, 50), p=("fist", "stand"), h=((14, 6, 8, 0), (2, 0, 0, -3)), ring=None, v=("WC","EMB",)),
 "brother":dict(c=((-2.75, -1.55, 1.52), (-2.45, -1.25, 1.66)), l=((0, -.62, 1.66), (0, -.80, 1.72)), z=(32, 32), f=5.6, sky=1, li=(300, 420, 420, 40, 60), p=("stand", "reach"), h=((0, 2, 0, 0), (0, -2, 10, 2)), ring=None, v=("WC","BRO", "EMB")),
 "steal":  dict(c=((-.75, -1.95, 1.62), (-.50, -1.55, 1.64)), l=((-.27, -.45, 1.60), (-.25, -.40, 1.66)), z=(42, 46), f=2.8, sky=0, li=(300, 380, 120, 0, 50), p=("stand", "palm"), h=((-10, 14, 0, 0), (-6, 6, 0, 0)), ring=((.2, 1.7, 1.7), 1), v=("WN","CORE",)),
 "stone":  dict(c=((-1.15, -.85, 1.81), (-.72, -1.15, 1.91)), l=((0, -.07, 1.875), (0, -.08, 1.885)), z=(66, 74), f=2.8, sky=0, li=(420, 460, 110, 0, 40), p=("behind", "behind"), h=((0, 4, 0, 0), (0, 0, 0, 0)), ring=None, v=("WN",)),
 "eyes":   dict(c=((0, -1.36, 1.875), (0, -.96, 1.91)), l=((0, 0, 1.875), (0, 0, 1.90)), z=(62, 74), f=2.8, sky=0, li=(230, 400, 230, 0, 30), p=("stand", "stand"), h=((0, 9, 0, 0), (0, 0, 0, 0)), ring=None, v=("WN",)),
 "beams":  dict(c=((.55, -4.3, 1.30), (.20, -3.6, 1.38)), l=((0, 0, 1.55), (0, 0, 1.62)), z=(34, 33), f=5.6, sky=1, li=(400, 420, 380, 30, 50), p=("flare", "flare"), h=((0, 5, 0, 2), (0, 1, 0, -4)), ring=((0, 1.6, 1.7), 1.1), v=("WC","BEAMA",)),
 "hit":    dict(c=((.5, -4.9, .2), (.2, -5.6, .3)), l=((0, 0, 0), (0, 0, 0)), z=(38, 36), f=8, sky=1, li=(170, 380, 200, 0, 20), p=("flare", "flare"), h=((0, 0, 0, 0), (0, 0, 0, 0)), ring=None, v=("MOON", "BEAMB"), off=(0, 0, 0), hero=(0, 0, -60)),
 "throne": dict(hero=(0, 0, .3), c=((1.35, -3.0, .75), (.70, -3.7, 1.05)), l=((.0, .4, 1.72), (0, .5, 1.88)), z=(30, 28), f=5.6, sky=1, li=(330, 330, 230, 30, 14), p=("stand", "fist"), h=((-14, 4, -8, 0), (6, 0, 0, 0)), ring=((0, 3.4, 2.6), 1.35), v=("WC","THR", "EMB")),
 "anti":   dict(c=((-.35, -4.1, 1.35), (.15, -3.3, 1.55)), l=((0, 0, 1.45), (0, 0, 1.55)), z=(36, 33), f=5.6, sky=0, li=(460, 420, 150, 0, 60), p=("spread", "spread"), h=((0, 8, 0, 0), (0, -8, 0, -6)), ring=((0, 1.7, 1.6), 1.1), v=("WN","EQ",)),
 "solve":  dict(c=((.35, -2.75, 1.42), (0, -2.35, 1.50)), l=((0, -.2, 1.52), (0, -.2, 1.55)), z=(38, 41), f=5.6, sky=0, li=(270, 330, 160, 0, 16), p=("cup", "cup"), h=((0, 13, 0, 3), (0, 3, 0, 0)), ring=None, v=("WN","EARTH",)),
 "cta":    dict(c=((0, -3.7, 1.40), (.12, -5.6, 1.62)), l=((0, 0, 1.45), (0, 0, 1.25)), z=(38, 36), f=5.6, sky=0, li=(500, 440, 200, 0, 60), p=("behind", "behind"), h=((0, 3, 0, 0), (0, -2, 0, -3)), ring=((0, 1.6, 1.6), 1.1), v=("WN","EMB",)),
}
cam, tgt = sh.create_camera_rig("MainCam", 36, 4, True)
for c in list(cam.constraints): cam.constraints.remove(c)
cam.data.dof.focus_object = tgt
MARK = []; fr_ = lambda t: int(round(t * FPS)) + 1
def mark(kind, fr, pan=0, g=1): MARK.append(dict(kind=kind, t=round((fr - 1) / FPS, 3), pan=pan, g=g))
s_ = lambda *a, **k: rg.solve(arm, *a, **k)
def play(k):
    f0, f1 = F[k]; A_ = lambda beats, **kw: rg.act(arm, f0, f1, beats, **kw)
    if k in ("hook", "hit"): A_([(f0, s_("stance", "stance"), "hold")])
    elif k == "title":      # looks up, squares the shoulders on the title hit
        A_([(f0, s_("relax", "relax", yaw=-12, pitch=15, torso=-6, lean=4, legs="wide"), "hold"), (f0 + 13, s_("stance", "stance", yaw=0, pitch=-3, lean=-4, legs="wide"), "move")]); mark("armor", f0 + 9); mark("armor", f0 + 14, .2, .8)
    elif k == "prince":     # one heavy step onto the ledge; the root travels exactly with the planted foot
        at = f0 + 20; rg.key(arm, s_("swing_b", "swing_f", legs="stride", lean=5, pitch=3, torso=6), f0); rg.key(arm, s_("stance", "stance", legs="wide", lean=5, pitch=6, drop=.015), at); rg.key(arm, s_("stance", "stance", legs="wide", lean=0, pitch=0), at + 12); rg.key(arm, s_("stance", "stance", legs="wide", lean=-4, pitch=-5, yaw=-8), f1); mark("step", at - 1, -.15); mark("cloth", f0 + 6, .15); mark("armor", at + 2, .1)
    elif k == "fire":
        at = fr_(wd("fire", 2)); A_([(f0, s_("stance", "stance", yaw=14, pitch=9, torso=8), "hold"), (at, s_("stance", "fist", yaw=2, pitch=-2, lean=-3), "move")]); mark("armor", at - 4, -.2); mark("fist", at, -.15)
    elif k == "brother":
        at = HIT_BRO; A_([(f0, s_("stance", "windup", torso=-10, pitch=3, legs="brace"), "hold"), (at, s_("stance", "reach", torso=12, lean=5, legs="brace"), "move")], over=.03); mark("cloth", at - 6, -.2); mark("grab", at, .1)
    elif k == "steal":
        A_([(f0, s_("stance", "cup", yaw=-6, pitch=4), "hold"), (f0 + 11, s_("stance", "palm", yaw=-10, pitch=13), "move"), (f1 - 12, s_("stance", "palm", yaw=-4, pitch=4, lean=-2), "ease")], over=.03); mark("armor", f0 + 7, -.2)
    elif k == "stone":
        at = fr_(wd("stone", 3)); A_([(f0, s_("stance", "stance", yaw=-16, pitch=9), "hold"), (at, s_("stance", "stance", yaw=2, pitch=0), "move")], over=.03); mark("stone", at - 2)
    elif k == "eyes": A_([(f0, s_("stance", "stance", pitch=12), "hold"), (fr_(ign), s_("stance", "stance", pitch=-1), "move")], over=.02)
    elif k == "beams":      # braces, the head snaps up, the shot kicks him back
        A_([(f0, s_("flare", "flare", pitch=9, lean=8, legs="brace"), "hold"), (f0 + 7, s_("flare", "flare", pitch=-2, lean=-7, legs="brace", drop=.02), "move")], over=.03); mark("armor", f0 + 3); mark("step", f0 + 7, .1, .7)
    elif k == "throne":
        at = fr_(wd("throne", 5)); A_([(f0, s_("stance", "stance", yaw=-14, pitch=5, torso=-7, legs="wide"), "hold"), (at, s_("stance", "point", yaw=4, pitch=0, torso=7, legs="wide"), "move")]); mark("cloth", at - 6, -.25); mark("armor", at, -.15)
    elif k == "anti":
        A_([(f0, s_("relax", "relax", pitch=12, lean=4, legs="wide"), "hold"), (f0 + 14, s_("spread", "spread", pitch=-8, lean=-6, legs="wide"), "move")]); mark("cloth", f0 + 8, .2); mark("armor", f0 + 14, -.2)
    elif k == "solve": A_([(f0, s_("cup", "cup", pitch=13, lean=3, legs="wide"), "hold"), (fr_(solve_die), s_("crush", "crush", pitch=5, lean=5, legs="wide"), "move")], over=.03); mark("fist", fr_(solve_die))
    elif k == "cta": A_([(f0, s_("relax", "relax", pitch=9, legs="wide"), "hold"), (f0 + 16, s_("stance", "stance", pitch=-3, legs="wide", lean=-4), "move")], over=.03); mark("cloth", f0 + 9, .15); mark("armor", f0 + 17)
solve_die = wd("solve", 5); ign = wd("eyes", 4); HIT_BRO = fr_(wd("brother", 2))
bpy.context.view_layer.update()
for k in order: play(k)
cuts = {F[k][1] for k in order}; rg.finish(arm, cuts)
f0, f1 = F["brother"]; b_ = lambda *a, **k: rg.solve(arm2, *a, **k)
rg.act(arm2, f0, f1, [(f0, b_("relax", "relax", pitch=2), "hold"), (HIT_BRO + 2, b_("swing_b", "swing_b", pitch=-24, lean=-12), "move")]); rg.finish(arm2, cuts)
GRAB = bone_at(arm, "middle_01_r", HIT_BRO + 6); S.frame_set(HIT_BRO + 6); NECK = arm2.matrix_world @ arm2.pose.bones["neck_01"].head - root2.matrix_world.translation; print("GRAB", GRAB, NECK)
rep = {}
for k in order:
    if k in ("hook", "hit"): continue
    for fr in range(F[k][0], F[k][1] + 1, 6): S.frame_set(fr); j = rg.joints(arm); [rep.setdefault(k, []).append((fr, x, j[x])) for x in j if not j[x]["ok"]]
print("ANIM_JOINTS", "ALL_OK" if not rep else {k: (len(v), v[0]) for k, v in rep.items()})
PALM = {fr: (bone_at(arm, "middle_01_r", fr) + bone_at(arm, "hand_r", fr)) / 2 for fr in range(F["steal"][0], F["steal"][1] + 1)}; palm0 = PALM[F["steal"][0] + 20]
fw = F["solve"][0] + 6; pl_, pr_ = [(bone_at(arm, "middle_01_" + x, fw) + bone_at(arm, "hand_" + x, fw)) / 2 for x in "lr"]; WC_ = (pl_ + pr_) / 2 - V((0, 0, .13)); WR = min(.225, max(.15, (pl_ - pr_).length / 2 - .035)); print("WORLD", WC_, WR)
eyes_ob = bpy.data.objects["Darkseid_Eyes"]; S.frame_set(F["beams"][0] + 14); ev = eyes_ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh(); P = [ev.matrix_world @ v.co for v in me.vertices]
E = [sum((p for p in P if p.x * s > 0), V()) / max(1, sum(p.x * s > 0 for p in P)) for s in (1, -1)]
def poly(name, pts, r, grp):
    c = bpy.data.curves.new(name, "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = 3; c.use_fill_caps = True; sp = c.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts): p.co = (*q, 1)
    c.materials.append(BEAM); o = bpy.data.objects.new(name, c); S.collection.objects.link(o); o.parent = grp; return c
BA = empty("E5_BeamsA", "E5_zigzag_omega_beams", 60); BM = empty("BeamsB"); beamsA, beamsB = [], []
for i, s in enumerate((1, -1)):     # right-angle turns (the signature move), first toward camera then around it
    e = E[i] + V((0, -.02, 0)); beamsA.append(poly(f"BeamA{i}", [e, e + V((.05 * s, -1.0, -.04)), e + V((.62 * s, -1.05, -.10)), e + V((.66 * s, -1.10, .62)), e + V((-.10 * s, -1.5, .66 + .10 * i)), e + V((-.14 * s, -2.0, .10 + .22 * i)), e + V((-1.3 * s, -2.3, -.05 - .3 * i))], .013, BA))
    beamsB.append(poly(f"BeamB{i}", [(3.0 * s, -1.2, 2.6), (1.7 * s, -1.2, 2.3), (1.55 * s, -1.3, .9 + .3 * i), (.75 * s, -1.4, .85 + .2 * i), (.55 * s, -1.4, .15), (.12 * s, -.80, .05)], .030, BM))
FGE = {}
FG = {  # (kind, x, y in frame -1..1, distance, size)
 "title": [("rock", -.98, -.90, 1.5, .26), ("pillar", 1.08, .1, 1.7, .12), ("shard", -.80, .72, 1.4, .035), ("shard", .72, .86, 1.6, .03)], "prince": [("pillar", -1.05, .1, 1.5, .13), ("rock", .95, -.95, 1.3, .22), ("shard", .6, .8, 1.6, .04)],
 "fire": [("rock", 1.02, -.92, .95, .16), ("shard", -.85, .75, .9, .03), ("shard", .85, .55, 1.1, .035)], "brother": [("pillar", -1.12, 0, 1.2, .11), ("rock", .98, -.98, 1.3, .20)], "steal": [("shard", .88, .70, .9, .035), ("shard", -.9, -.75, .8, .035), ("rock", 1.05, -1.0, 1.0, .12)],
 "stone": [("shard", -.86, .62, .75, .028), ("shard", .85, -.72, .7, .03), ("shard", .7, .85, .9, .02)], "eyes": [("shard", -.92, -.75, .62, .022), ("shard", .9, .8, .66, .020), ("shard", .95, -.35, .8, .015)],
 "beams": [("rock", -1.0, -.95, 1.6, .30), ("rock", 1.02, -.98, 1.4, .20), ("shard", .85, -.35, 1.8, .05)], "hit": [("shard", -.9, -.75, 1.6, .10), ("shard", .95, .82, 1.7, .11), ("rock", .92, -.95, 2.0, .22)],
 "throne": [("rock", -.98, -.98, 1.3, .24), ("pillar", 1.10, .15, 1.8, .15)], "anti": [("pillar", -1.10, .1, 1.5, .11), ("rock", 1.0, -.98, 1.5, .24)], "solve": [("shard", -.9, .7, 1.1, .035), ("shard", .9, -.85, .95, .04), ("shard", .82, .85, 1.2, .03)], "cta": [("rock", -.98, -.95, 1.5, .26), ("pillar", 1.10, .1, 1.7, .13)]}
FGM = wk.tex_mat("Mat_Foreground", "rock35", (.55, .55, .72), .45, (.4, .9), 1.0)
for k in order:
    s = SHOT[k]; FGE[k] = empty("FG_" + k); c0, c1 = V(s["c"][0]), V(s["c"][1]); l0, l1 = V(s["l"][0]), V(s["l"][1]); back = (c1 - l1).length > (c0 - l0).length + .2; uu = .85 if back else .30; p = c0.lerp(c1, uu); lk = l0.lerp(l1, uu)
    wk.foreground(k, FGE[k], FGM, Matrix.Translation(p) @ (lk - p).to_track_quat("-Z", "Y").to_matrix().to_4x4(), s["z"][0] + (s["z"][1] - s["z"][0]) * uu, FG.get(k, []))
# firestorm behind him: a white-hot core fading through orange, only in the crimson world (the user's picture)
FM = bpy.data.materials.new("Mat_FireBurst"); FM.use_nodes = True; nt_ = FM.node_tree; nt_.nodes.clear(); N_ = lambda k_, **kw: (lambda x: ([setattr(x, a, b) for a, b in kw.items()], x)[1])(nt_.nodes.new(k_)); lk = nt_.links.new
tc_ = N_("ShaderNodeTexCoord"); mp_ = N_("ShaderNodeMapping"); mp_.inputs["Location"].default_value = (-1, -1, 0); mp_.inputs["Scale"].default_value = (2, 2, 0); lk(tc_.outputs["UV"], mp_.inputs[0]); nz_ = N_("ShaderNodeTexNoise"); nz_.inputs["Scale"].default_value = 1.7; nz_.inputs["Detail"].default_value = 6; nz_.inputs["Roughness"].default_value = .62; lk(mp_.outputs[0], nz_.inputs["Vector"])
ln_ = N_("ShaderNodeVectorMath", operation="LENGTH"); lk(mp_.outputs[0], ln_.inputs[0]); ad_ = N_("ShaderNodeMath", operation="ADD"); lk(ln_.outputs["Value"], ad_.inputs[0]); ml_ = N_("ShaderNodeMath", operation="MULTIPLY_ADD"); lk(nz_.outputs[0], ml_.inputs[0]); ml_.inputs[1].default_value = 1.5; ml_.inputs[2].default_value = -.75; lk(ml_.outputs[0], ad_.inputs[1])
rp_ = N_("ShaderNodeValToRGB"); E_ = rp_.color_ramp.elements; E_[0].position = .0; E_[0].color = (1, .62, .30, 1); E_[1].position = .62; E_[1].color = (.30, .012, .004, 1); e_ = E_.new(.28); e_.color = (1, .22, .035, 1); lk(ad_.outputs[0], rp_.inputs[0])
al_ = N_("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); lk(ad_.outputs[0], al_.inputs[0]); [setattr(al_.inputs[i], "default_value", v) for i, v in ((1, .15), (2, .72), (3, .95), (4, 0))]; em_ = N_("ShaderNodeEmission"); em_.inputs[1].default_value = 1.5; lk(rp_.outputs[0], em_.inputs[0]); tr_ = N_("ShaderNodeBsdfTransparent"); mx_ = N_("ShaderNodeMixShader"); lk(al_.outputs[0], mx_.inputs[0]); lk(tr_.outputs[0], mx_.inputs[1]); lk(em_.outputs[0], mx_.inputs[2]); lk(mx_.outputs[0], N_("ShaderNodeOutputMaterial").inputs[0])
bpy.ops.mesh.primitive_plane_add(size=1); FB = bpy.context.object; FB.name = "ENVFX_FireBurst"; [setattr(v, 'co', (v.co.x * 15, v.co.y * 12, 0)) for v in FB.data.vertices]; FB.rotation_euler = (math.pi / 2, 0, 0); FB.location = (0, 15, 4.2); FB.data.materials.append(FM); FB.visible_shadow = False
for c_ in list(FB.users_collection): c_.objects.unlink(FB)
S.collection.objects.link(FB); FB.parent = WC
G = dict(EMB=[EMB], CITY=[CITY], BRO=[root2], CORE=[CORE], BEAMA=[BA], MOON=[MOON], BEAMB=[BM], THR=[THR], EQ=[EQ], EARTH=[EARTH], RING=[RING], WN=[WN], WC=[WC], **{"FG_" + k: [FGE[k]] for k in order})
vis_objs = {g: [x for r in rs for x in [r] + list(r.children_recursive) if x.type != "EMPTY"] for g, rs in G.items()}
hero_m = [x for x in root.children_recursive if x.type == "MESH"]
tw_f = int(twist * FPS) + 1; SKY = {}
nz = lambda t, k: mnoise.noise(V((t * .55, k * 7.3, 1.7)))
def kf(o, p, fr, idx=-1): o.keyframe_insert(p, index=idx, frame=fr)
def eye_e(k, t, u): return eye_raw(k, t, u) * (.34 if not (k == 'eyes' and t > ign) else .60)      # deep red slits, not lamps
def eye_raw(k, t, u):
    if k == "hook": return .15 if t < twist else 5 * min(1, (t - twist) / .12)
    if k == "eyes": return .9 + (0 if t < ign else 8 * min(1, (t - ign) / .10) * (.8 + .2 * math.cos((t - ign) * 9)))
    if k == "stone": return 2.5
    return {"brother": 7, "beams": 9, "title": 5, "cta": 6}.get(k, 5)
# ------------------------------------------------------------------ bake every frame -> cuts are exact, no interpolation bleed
for k in order:
    s = SHOT[k]; f0, f1 = F[k]; n = max(1, f1 - f0)
    for g, obs in vis_objs.items():
        on = (g in s["v"]) or g == "FG_" + k or (g == "RING" and s["ring"] is not None)
        for o in obs:
            o.hide_render = o.hide_viewport = not on; kf(o, "hide_render", f0); kf(o, "hide_viewport", f0)
    for o, e in zip((KEY, RB, RC, UP, FI), s["li"]): o.data.energy = e; kf(o.data, "energy", f0)
    root.location = V(s.get("hero", (0, 0, 0))); kf(root, "location", f0)
    cam.data.dof.aperture_fstop = s["f"]; kf(cam.data.dof, "aperture_fstop", f0)
    if s["ring"]: RING.location = s["ring"][0]; RING.scale = [s["ring"][1]] * 3; kf(RING, "location", f0); kf(RING, "scale", f0)
    if k == "hit": KEY.parent
    for fr in range(f0, f1 + 1):
        u = (fr - f0) / n; t = (fr - 1) / FPS; q = ez(u) * .55 + u * .45; lk = V(s["l"][0]).lerp(V(s["l"][1]), q)
        p = V(s["c"][0]).lerp(V(s["c"][1]), q) + V((nz(t, 1), nz(t, 2), nz(t, 3))) * .022; shake = 0
        if k == "hit": ti = (t - B["hit"]) - .30; shake = .10 * math.exp(-ti * 5) if ti > 0 else 0
        if k == "title": shake = .05 * math.exp(-(t - B["title"]) * 7)
        if k == "eyes" and t > ign: shake = .012 * math.exp(-(t - ign) * 5)
        p += V((math.sin(t * 71), 0, math.cos(t * 83))) * shake
        cam.location = p; cam.rotation_euler = (lk - p).to_track_quat("-Z", "Y").to_euler(); cam.rotation_euler.rotate_axis("Z", math.radians(nz(t, 5) * .8)); cam.data.lens = s["z"][0] + (s["z"][1] - s["z"][0]) * q
        eyes = V((0, -.13, 1.93)); fo = V(s["foc"]) if "foc" in s else (V((0, 0, 0)) - V((0, 1, 0)) if k == "hit" else palm0 if k == "steal" else V((0, -.8, 1.6)) if k == "solve" else eyes); tgt.location = fo
        kf(cam, "location", fr); kf(cam, "rotation_euler", fr); kf(cam.data, "lens", fr); kf(tgt, "location", fr)
        eyeS.default_value = eye_e(k, t, u); eyeS.keyframe_insert("default_value", frame=fr)
        sm = s["sky"] if k != "hook" else (0 if t < twist else min(1, (t - twist) / .2)); SKY[fr] = round(sm, 3)
        if s["ring"]: R1.rotation_euler = (0, t * .16, 0); R2.rotation_euler = (0, -t * .24, 0); kf(R1, "rotation_euler", fr); kf(R2, "rotation_euler", fr)
        if "EMB" in s["v"]: EMB.location = (.15 * math.sin(t), 0, (t * .45) % 2); EMB.rotation_euler = (0, 0, t * .08); kf(EMB, "location", fr); kf(EMB, "rotation_euler", fr)
        if k == "hook": RB.data.energy = 200 if t < twist else 330; kf(RB.data, "energy", fr); KEY.data.energy = 34 if t < twist else 330; kf(KEY.data, "energy", fr)
        if k == "brother": tb = max(0, (fr - HIT_BRO) / FPS); lift = min(1, tb / .5); lift = lift * lift * (3 - 2 * lift); base = V((GRAB.x, GRAB.y - .21, 0)); root2.location = base + V((0, -.03 * lift, max(-.04, GRAB.z - NECK.z - .06) * 0 + .10 * lift)); root2.rotation_euler = (0, 0, math.pi); kf(root2, "location", fr); kf(root2, "rotation_euler", fr)
        if k == "steal":
            CORE.location = PALM[fr] + V((0, -.02, .19 + .012 * math.sin(t * 4))); sc = min(1, .05 + max(0, u - .16) * 3.4); CORE.scale = [sc] * 3; kf(CORE, "location", fr); kf(CORE, "scale", fr)
            for i, (o, r0) in enumerate(CR): o.rotation_euler = (r0[0] + t * (2 + i), r0[1] - t * 1.7, r0[2] + t); kf(o, "rotation_euler", fr)
        if k == "beams":
            for c in beamsA: c.bevel_factor_end = min(1, .02 + max(0, (t - B["beams"] - .22)) / .85); kf(c, "bevel_factor_end", fr)
        if k == "hit":
            for c in beamsB: c.bevel_factor_end = min(1, (t - B["hit"]) / .30 + .1); kf(c, "bevel_factor_end", fr)
            x = max(0, ti); mb.rotation_euler = (.2, .1, t * .5); kf(mb, "rotation_euler", fr); sc = 1 if ti < 0 else max(.001, 1 - x * 1.6) if x < .12 else .62; mb.scale = [sc] * 3; kf(mb, "scale", fr)
            FL.energy = 0 if ti < 0 else 900 * math.exp(-x * 5) + 40; kf(FL, "energy", fr); fs = .001 if ti < -.02 else .35 + 1.5 * (1 - math.exp(-x * 9)); fs = fs * max(.001, 1 - x / .42) if x > .1 else fs; FLB.scale = [max(.001, fs)] * 3; kf(FLB, "scale", fr)
            for i, (o, d, sp) in enumerate(SH): o.location = d * (.55 + (0 if ti < 0 else sp * (1 - math.exp(-x * 2.3)))); o.rotation_euler = (x * 3 + i, x * 2.4, i); kf(o, "location", fr); kf(o, "rotation_euler", fr)
        if k == "anti":
            for i in range(3): e = bpy.data.objects[f"EqRing{i}"]; e.rotation_euler = (0, 0, (t - B["anti"]) * (.8 - .55 * i) * (1 if i != 1 else -1.2)); kf(e, "rotation_euler", fr)
            EQ.scale = [min(1, .55 + (t - B["anti"]) * 1.5)] * 3; EQ.scale[2] = 1; kf(EQ, "scale", fr)
        if k == "solve":
            EARTH.location = WC_ + V((0, -.02, .02 + .006 * math.sin(t * 2))); EARTH.scale = [WR / .265 * (1 - .10 * min(1, max(0, t - solve_die + .1) / .3))] * 3; kf(EARTH, "scale", fr); EARTH.rotation_euler = (.2, .1, t * .35); kf(EARTH, "location", fr); kf(EARTH, "rotation_euler", fr)
            DEAD.outputs[0].default_value = min(1, max(0, (t - solve_die + .08) / .45)); DEAD.outputs[0].keyframe_insert("default_value", frame=fr)
S["sky_by_frame"] = json.dumps(SKY)     # NOT keyframed: an animated world rebuilds its 8K importance map every frame (+2 s/frame)
w.cycles.sampling_method = "NONE"
KF_CONST = {"hide_render", "hide_viewport", "aperture_fstop"}
blocks = [o for o in bpy.data.objects] + [o.data for o in bpy.data.objects if o.data] + [em.node_tree, eye.node_tree]
pose_ends = {F[k][1] for k in order}
for bl in blocks:
    if isinstance(bl, bpy.types.Object) and bl.type == "ARMATURE": continue
    for fcv in sh.get_object_fcurves(bl):
        for kp in fcv.keyframe_points:
            if fcv.data_path.startswith("pose"): continue
            else: kp.interpolation = "CONSTANT" if (fcv.data_path in KF_CONST or fcv.data_path == "energy" or bl in (root, RING)) else "LINEAR"
for fcv in sh.get_object_fcurves(root):      
    if fcv.data_path == "location" and fcv.array_index == 2:
        for kp in fcv.keyframe_points:
            if int(kp.co.x) == F["hook"][0]: kp.co.y = 0      # the reference keeps the hero standing BEHIND the strip as a dark silhouette; he lights up on the slip
f0 = F["prince"][0]
for fr, y in ((f0, .30), (f0 + 20, 0)): root.location = (0, y, 0); root.keyframe_insert("location", frame=fr)
for fcv in sh.get_object_fcurves(root):
    if fcv.data_path == "location":
        for kp in fcv.keyframe_points: kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"; kp.interpolation = "BEZIER" if int(kp.co.x) == f0 else "CONSTANT"
cam.data.dof.focus_object = tgt; S.camera = cam
GLM = bpy.data.materials.get("Mat_Darkseid_Glow")      # suit lights stay almost off until the roulette slips, as the reference keeps its hero dark
if GLM:
    q = next(n for n in GLM.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"]; full = q.default_value
    for fr, v in ((1, full * .10), (int(twist * FPS) + 1, full * .10), (int(twist * FPS) + 5, full)): q.default_value = v; q.keyframe_insert("default_value", frame=fr)
S.render.use_simplify = False
S.frame_set(F["title"][0]); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=A.out, compress=False)
Path(A.out).with_suffix(".json").write_text(json.dumps(dict(markers=sorted(MARK, key=lambda m: m["t"]), shots={k: [B[k], e] for k, e in zip(order, ends)}, frames=F, twist=twist, ignite=ign, die=solve_die, impact=B["hit"] + .30, fps=FPS, duration=A.dur, look=look, backend=backend), indent=1))
print("SCENE_V3_OK", backend, look, {k: v for k, v in F.items()})
