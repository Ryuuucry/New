"""character_asset_pass.py - ASSET-FIRST fix pass on the New 52 hero, driven by the 360 turnaround (scripts/turnaround.py).
blender -b archive_v3/hero_char.blend --python scripts/character_asset_pass.py -- OUT.blend [OUT.glb]
Fetched parts: assets/models/cc0/boot_smithsonian_ski.blend (Smithsonian, CC0) -> armoured boots; ambientCG PaintedMetal004 (CC0) -> chipped armour paint."""
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); AS = os.path.join(HERE, "../assets"); sys.path.insert(0, HERE); import rig_and_anim as rg
argv = sys.argv[sys.argv.index("--") + 1:]; O = bpy.data.objects; M = bpy.data.materials; arm = O["Hero_Armature"]; body = O["Darkseid_Body"]; col = body.users_collection[0]
arm.data.pose_position = "REST"; bpy.context.view_layer.update(); sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(max(0, min(1, (x - a) / (b - a))))
def tree(*os_): vs, fs = [], []; [(fs.extend([tuple(i + len(vs) for i in p.vertices) for p in o.data.polygons]), vs.extend([v.co.copy() for v in o.data.vertices])) for o in os_]; return BVHTree.FromPolygons(vs, fs)
def skin(name, me, mat, wf, smooth=True):
    if name in O: O.remove(O[name], do_unlink=True)
    o = O.new(name, me); col.objects.link(o); o.parent = arm; me.materials.clear(); me.materials.append(mat); g = {}
    for v in me.vertices:
        for k, w in wf(v.co).items():
            if w > .001: g.setdefault(k, o.vertex_groups.new(name=k) if k not in g else g[k]).add([v.index], w, "REPLACE")
    for p in me.polygons: p.use_smooth = smooth
    a = me.attributes.get("rest") or me.attributes.new("rest", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", [c for v in me.vertices for c in v.co]); m = o.modifiers.new("Armature", "ARMATURE"); m.object = arm; return o
def etree(o):      # surface as rendered (solidify included)
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh(); t = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); e.to_mesh_clear(); return t
def drop(*n): [O.remove(O[k], do_unlink=True) for k in n if k in O]

# 1 --- fists and wrists: the picture has huge fists on thick wrists
W = V((.879, .050, 1.455))
def hand(c):
    x = abs(c.x)
    if x < .70: return c.copy()
    g = 1 if c.x > 0 else -1; r = 1 + .10 * sm(.70, .78, x) + .22 * sm(.76, .845, x) - .04 * sm(.87, .93, x); r *= 1 - (.31 - .15 * sm(.70, .81, x)) * sm(.652, .680, x) * (1 - sm(.828, .866, x)); X = x if x < W.x else W.x + (x - W.x) * 1.22; cy = W.y + (.10 - W.y) * sm(.86, .68, x) if x < .86 else W.y; cz = W.z - .012 * sm(.86, .72, x)
    return V((g * X, cy + (c.y - cy) * r, cz + (c.z - cz) * r))
def knee(c):      # fill the boot tops
    if not (.38 < c.z < .64 and abs(c.x) < .30): return c
    g = 1 if c.x > 0 else -1; k = 1 + .17 * (1 - sm(.50, .63, c.z)) * sm(.44, .52, c.z) - .34 * (1 - sm(.40, .49, c.z)); return V((g * .128 + (c.x - g * .128) * k, .060 + (c.y - .060) * k, c.z))
def frown(c):     # mouth corners pulled down, centre held
    if c.y > -.02 or abs(c.x) > .085: return c
    k = max(0, 1 - ((c.z - 1.588) / .032) ** 2) ** 2; return V((c.x, c.y, c.z + k * (.004 - .019 * min(1, abs(c.x) / .046) ** 2 * (1 - sm(.055, .085, abs(c.x))))))
for v in body.data.vertices: v.co = frown(knee(hand(v.co)))
for v in O["Darkseid_LipSeal"].data.vertices: v.co = frown(v.co)
bm = bmesh.new(); bm.from_mesh(O["Darkseid_Eyebrows"].data); left = set(bm.verts); kill = []      # the base model's eyelash strips drew a dark slash across each eye
while left:
    st = [left.pop()]; isl = []
    while st:
        q = st.pop(); isl.append(q)
        for e in q.link_edges:
            w_ = e.other_vert(q)
            if w_ in left: left.discard(w_); st.append(w_)
    zs = [w_.co.z for w_ in isl]; ys = [w_.co.y for w_ in isl]; print("BROW_ISLAND", len(isl), round(sum(zs) / len(zs), 4), round(max(zs) - min(zs), 4)); kill.append((sum(zs) / len(zs), isl))
zm = max(k[0] for k in kill); [bmesh.ops.delete(bm, geom=i_, context="VERTS") for z_, i_ in kill if z_ < zm - .004]; bm.to_mesh(O["Darkseid_Eyebrows"].data); bm.free()
bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="EDIT")
for b in arm.data.edit_bones:
    s = b.name[-1]
    if b.name.startswith("hand_"): b.tail = hand(b.tail)
    elif any(p.name in ("hand_l", "hand_r") for p in b.parent_recursive): b.head, b.tail = hand(b.head), hand(b.tail)
bpy.ops.object.mode_set(mode="OBJECT")

# 2 --- materials: chipped paint from a fetched PBR set on every armour surface
img = {k: bpy.data.images.load(os.path.join(AS, f"env/paintedmetal004_{k}.jpg")) for k in ("Metalness", "Roughness", "NormalGL")}
for i in img.values(): i.colorspace_settings.name = "Non-Color"
def chips(m, amt, scale=2.6, rough=.0):
    t = m.node_tree; N, L = t.nodes, t.links.new; b = next(n for n in N if n.type == "BSDF_PRINCIPLED"); at = N.new("ShaderNodeAttribute"); at.attribute_name = "rest"; mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale,) * 3; L(at.outputs["Vector"], mp.inputs[0])
    tx = N.new("ShaderNodeTexImage"); tx.image = img["Metalness"]; tx.projection = "BOX"; tx.projection_blend = .25; L(mp.outputs[0], tx.inputs[0]); mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = amt; L(tx.outputs[0], mu.inputs[0]); und = N.get("Undersuit")
    if und: z = N.new("ShaderNodeMath"); z.operation = "MULTIPLY"; iv = N.new("ShaderNodeMath"); iv.operation = "SUBTRACT"; iv.inputs[0].default_value = 1; L(und.outputs[2], iv.inputs[1]); L(mu.outputs[0], z.inputs[0]); L(iv.outputs[0], z.inputs[1]); mu = z
    for sock, val in (("Base Color", (.42, .44, .48, 1)), ("Metallic", .95), ("Roughness", .34)):
        i = b.inputs[sock]; x = N.new("ShaderNodeMix"); x.data_type = "RGBA" if sock == "Base Color" else "FLOAT"; a_, b_, o_ = (6, 7, 2) if sock == "Base Color" else (2, 3, 0); L(mu.outputs[0], x.inputs[0])
        if i.links: L(i.links[0].from_socket, x.inputs[a_])
        else: x.inputs[a_].default_value = i.default_value[:] if sock == "Base Color" else i.default_value
        x.inputs[b_].default_value = val; L(x.outputs[o_], i)
def cloth(m):      # flat hard plates + black undersuit areas from the map's B channel
    t = m.node_tree; N, L = t.nodes, t.links.new; b = next(n for n in N if n.type == "BSDF_PRINCIPLED"); im = next(n for n in N if n.type == "TEX_IMAGE" and "armor_map" in n.image.name); f = im.image; im.image = bpy.data.images.load(os.path.join(AS, "decals/new52_armor_map.png")); im.image.colorspace_settings.name = "Non-Color"; bpy.data.images.remove(f)
    sp = N.new("ShaderNodeSeparateColor"); sp.name = "Undersuit"; L(im.outputs[0], sp.inputs[0]); x = N.new("ShaderNodeMix"); x.data_type = "RGBA"; L(sp.outputs[2], x.inputs[0]); dk = N.new("ShaderNodeHueSaturation"); dk.inputs["Value"].default_value = .62; L(b.inputs["Base Color"].links[0].from_socket, dk.inputs["Color"]); L(dk.outputs[0], x.inputs[6]); x.inputs[7].default_value = (.012, .012, .015, 1); L(x.outputs[2], b.inputs["Base Color"])
    for n in N:
        if n.type == "BUMP": n.inputs["Distance"].default_value = .011; n.inputs["Strength"].default_value = 1
    b.inputs["Coat Weight"].default_value = .03
    mt = N.new("ShaderNodeMath"); mt.operation = "ADD"; mt.inputs[1].default_value = .10; L(b.inputs["Roughness"].links[0].from_socket, mt.inputs[0]); L(mt.outputs[0], b.inputs["Roughness"])
cloth(M["Mat_Darkseid_TunicFabric"])
B = M["Mat_Darkseid_ArmorNavy"].copy(); B.name = "Mat_Darkseid_PlateTwoTone"; t = B.node_tree; N, L = t.nodes, t.links.new; b = next(n for n in N if n.type == "BSDF_PRINCIPLED"); at = N.new("ShaderNodeAttribute"); at.attribute_name = "plate"; mr = N.new("ShaderNodeMapRange"); mr.inputs[1].default_value = .20; mr.inputs[2].default_value = .42; L(at.outputs["Fac"], mr.inputs[0]); x = N.new("ShaderNodeMix"); x.data_type = "RGBA"; L(mr.outputs[0], x.inputs[0]); x.inputs[6].default_value = (.020, .020, .025, 1); x.inputs[7].default_value = (.185, .195, .225, 1); L(x.outputs[2], b.inputs["Base Color"])
for n, a in (("Mat_Darkseid_TunicFabric", .55), ("Mat_Darkseid_PlateTwoTone", .60), ("Mat_Darkseid_ArmorNavy", .35), ("Mat_Darkseid_ArmorSteel", .45)): chips(M[n], a)

# 3 --- boots: the CC0 scan replaces the cone feet and thin lathed shins
drop("Darkseid_Sabaton_l", "Darkseid_Sabaton_r", "Darkseid_Boots", "Darkseid_Boots_Trim")
with bpy.data.libraries.load(os.path.join(AS, "models/cc0/boot_smithsonian_ski.blend")) as (src, dst): dst.meshes = ["CC0_Boot"]
src = dst.meshes[0]; S_ = .425
A_ = np.empty(len(src.vertices)); src.attributes["plate"].data.foreach_get("value", A_); E = np.empty(len(src.edges) * 2, int); src.edges.foreach_get("vertices", E); E = E.reshape(-1, 2)
for _ in range(14): s = A_.copy(); n = np.ones(len(A_)); np.add.at(s, E[:, 0], A_[E[:, 1]]); np.add.at(s, E[:, 1], A_[E[:, 0]]); np.add.at(n, E[:, 0], 1); np.add.at(n, E[:, 1], 1); A_ = s / n      # average the maker's lettering away, keep the panels
src.attributes["plate"].data.foreach_set("value", A_)
for s, g in (("l", 1), ("r", -1)):
    me = src.copy(); me.name = "Darkseid_Boot_" + s
    for v in me.vertices:
        x, y, z = v.co; x, y, z = x * S_ * -g, y * S_ - .222, z * S_; k = sm(.12, .27, z); top = sm(.34, .50, z); x *= 1.16 + .14 * k - .20 * top; c = .066 + .012 * k; y = c + (y - c) * (1 + .14 * k - .22 * top); v.co = (x + g * (.128 + .002 * k), y, z)
    if g > 0: me.flip_normals()
    f = lambda c, s=s: (lambda k: {f"calf_{s}": k, f"foot_{s}": 1 - k})(sm(.085, .20, c.z)); skin(me.name, me, B, f)

# 4 --- forearm guards: hexagonal, closed at both ends, sitting on the muscle instead of flaring off it
drop("Darkseid_Vambraces", "Darkseid_Vambraces_Trim"); T = tree(body); SEG = 48
ST = [(.664, -.012, 0), (.668, .006, 0), (.676, .013, 1), (.734, .012, 1), (.738, .005, 0), (.744, .005, 0), (.748, .013, 1), (.800, .012, 1), (.804, .005, 0), (.810, .005, 0), (.814, .013, 1), (.858, .012, 1), (.866, .006, 0), (.870, -.012, 0)]
for s, g in (("l", 1), ("r", -1)):
    bm = bmesh.new(); at_ = bm.verts.layers.float.new("plate"); R = []; LIM = lambda x: .099 - .013 * sm(.66, .87, x)      # a straight guard: the muscle bulges over it, never the other way round
    for x, pad, pl in ST:
        c = V((g * x, .100 - .050 * sm(.68, .87, x), 1.440 + .015 * sm(.68, .87, x))); r = []
        for i in range(SEG): a = math.tau * i / SEG; d = V((0, math.cos(a), math.sin(a))); h = T.ray_cast(c + d * .3, -d, .3); r.append(.3 - h[3] if h[0] is not None else .08)
        for _ in range(5): r = [(r[i - 1] + 2 * r[i] + r[(i + 1) % SEG]) / 4 for i in range(SEG)]
        m = max(r); q = []
        for i in range(SEG): a = math.tau * i / SEG; hx = 1 / math.cos(((a + math.pi / 6) % (math.pi / 3)) - math.pi / 6); rr = LIM(x); vv = bm.verts.new(c + V((0, math.cos(a), math.sin(a))) * (rr * (1 + (hx - 1) * .60) + pad * .75)); vv[at_] = pl * .30; q.append(vv)
        R.append(q)
    for a, b_ in zip(R, R[1:]):
        for i in range(SEG): bm.faces.new((a[i], a[(i + 1) % SEG], b_[(i + 1) % SEG], b_[i]))
    for v in body.data.vertices:
        x = v.co.x * g
        if .660 < x < .868:
            c = V((v.co.x, .100 - .050 * sm(.68, .87, x), 1.440 + .015 * sm(.68, .87, x))); d = v.co - c; k = sm(.655, .672, x) * (1 - sm(.856, .870, x)); lim = LIM(x) - .004
            if d.length > lim: v.co = c + d * (1 + (lim / d.length - 1) * k)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new("Darkseid_Vambrace_" + s); bm.to_mesh(me); bm.free(); o = skin(me.name, me, B, lambda c, s=s: {f"lowerarm_{s}": 1}, True); m = o.modifiers.new("Bevel", "BEVEL"); m.width = .003; m.segments = 2; m.limit_method = "ANGLE"; m.angle_limit = .45; o.modifiers.move(1, 0)

# 5 --- yoke: black slope from the trapezius into the helmet; the tunic's curled neck rim is pressed down under it
drop("Darkseid_Collar", "Darkseid_NeckSleeve", "Darkseid_Tunic_Trim")
for v in O["Darkseid_Tunic"].data.vertices:
    e = math.hypot(v.co.x / .20, (v.co.y - .05) / .14)
    if v.co.z > 1.44 and e < 1.12: v.co.z -= .030 * sm(1.12, .92, e)
bpy.context.view_layer.update(); TT = etree(O["Darkseid_Tunic"]); TB = tree(body); bm = bmesh.new(); RG = []; NA = 72; YK = M["Mat_Darkseid_Collar"]
OUT = []
for i in range(NA):
    a = math.tau * i / NA; x, y = .222 * math.sin(a), .050 - .150 * math.cos(a); hs = [h[0].z for t in (TT, TB) for h in [t.ray_cast(V((x, y, 1.56)), V((0, 0, -1)), .3)] if h[0] is not None]; OUT.append(max(hs) if hs else 1.44)
for _ in range(6): OUT = [(OUT[i - 1] + 2 * OUT[i] + OUT[(i + 1) % NA]) / 4 for i in range(NA)]
for j in range(12):
    u = j / 11; q = []
    for i in range(NA):
        a = math.tau * i / NA; zi = 1.548 - .016 * max(0, math.cos(a)) ** 2; x = (.222 + (.116 - .222) * u) * math.sin(a); y = .050 - (.150 + (.100 - .150) * u) * math.cos(a) - .006 * u; z = OUT[i] + (zi - OUT[i]) * u ** 1.35; hs = [h[0].z for h in [TT.ray_cast(V((x, y, 1.60)), V((0, 0, -1)), .3)] if h[0] is not None]
        if hs: z = max(z, hs[0] + (.007 if j else -.004))
        q.append([x, y, z])
    RG.append(q)
for _ in range(3): RG = [RG[0]] + [[[p[0], p[1], max(p[2], (RG[j][i - 1][2] + RG[j][(i + 1) % NA][2] + RG[j - 1][i][2] + RG[min(11, j + 1)][i][2]) / 4)] for i, p in enumerate(RG[j])] for j in range(1, 12)]
RG = [[bm.verts.new(p) for p in q] for q in RG]
for a, b_ in zip(RG, RG[1:]):
    for i in range(NA): bm.faces.new((a[i], a[(i + 1) % NA], b_[(i + 1) % NA], b_[i]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); next(n for n in YK.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Coat Weight"].default_value = 0; me = bpy.data.meshes.new("Darkseid_Collar"); bm.to_mesh(me); bm.free()
o = skin("Darkseid_Collar", me, YK, lambda c: (lambda k: {"spine_03": 1 - k, "neck_01": k})(.55 * sm(1.48, 1.55, c.z))); m = o.modifiers.new("Solidify", "SOLIDIFY"); m.thickness = .008; m.offset = -1; o.modifiers.move(1, 0)

# 6 --- chest Omega: one even, thick band like the picture (it thinned out over the top)
TA = TT; old = O["Darkseid_Glow_OmegaChest"]; K = [(v.co.copy(), {old.vertex_groups[g.group].name: g.weight for g in v.groups}) for v in old.data.vertices]; GL = M["Mat_Darkseid_Glow"]
R_ = .066; cz = 1.420; ft = [(.226, 1.392), (.205, 1.374), (.170, 1.361), (.120, 1.355), (.052, 1.358)]; P = ft + [(R_ * math.cos(math.radians(a)), cz + R_ * math.sin(math.radians(a))) for a in range(-52, 233, 6)] + [(-x, z) for x, z in reversed(ft)]
Q = []
for a, b_ in zip(P, P[1:]): n = max(1, round(math.dist(a, b_) / .006)); Q += [(a[0] + (b_[0] - a[0]) * i / n, a[1] + (b_[1] - a[1]) * i / n) for i in range(n)]
Q.append(P[-1]); H = []
for i, p in enumerate(Q):
    a, b_ = Q[max(0, i - 1)], Q[min(len(Q) - 1, i + 1)]; t = V((b_[0] - a[0], b_[1] - a[1])).normalized(); w = .0105 * min(1, .35 + min(i, len(Q) - 1 - i) / 7); r = []
    for u in (-1, 0, 1): x, z = p[0] - t.y * w * u, p[1] + t.x * w * u; h = TA.ray_cast(V((x, -.7, z)), V((0, 1, 0)), .9); r.append(V((x, (h[0].y if h[0] is not None else -.14) - .011, z)))
    H.append(r)
for _ in range(4):
    Y = [[q.y for q in r] for r in H]
    for i in range(len(H)):
        for k in range(3): H[i][k].y = min(Y[i][k], (Y[max(0, i - 1)][k] + Y[min(len(H) - 1, i + 1)][k] + Y[i][1] + Y[i][k]) / 4)
bm = bmesh.new(); H = [[bm.verts.new(q) for q in r] for r in H]; [bm.faces.new((a[k], a[k + 1], b_[k + 1], b_[k])) for a, b_ in zip(H, H[1:]) for k in (0, 1)]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new("Darkseid_Glow_OmegaChest"); bm.to_mesh(me); bm.free(); drop("Darkseid_Glow_OmegaChest")
o = skin("Darkseid_Glow_OmegaChest", me, GL, lambda c: min(K, key=lambda k: (k[0] - c).length)[1]); m = o.modifiers.new("Solidify", "SOLIDIFY"); m.thickness = .008; m.offset = 0; o.modifiers.move(1, 0)
for v in O["Darkseid_Glow_OrbChest"].data.vertices: v.co.z -= .012; v.co.y -= .010
ev = O["Darkseid_Eyes"].data.vertices; ez = sum(v.co.z for v in ev) / len(ev)
for v in ev: v.co.z = ez + (v.co.z - ez) * .72      # narrow glare, not round lamps
next(n for n in GL.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"].default_value = 5.5

arm.data.pose_position = "POSE"; bpy.context.view_layer.update(); rg.apply(arm, rg.solve(arm, "stance", "stance"))
bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(argv[0]), compress=True)
if len(argv) > 1: bpy.ops.export_scene.gltf(filepath=os.path.abspath(argv[1]), export_format="GLB", export_image_format="JPEG", export_apply=False)
print("ASSET_PASS_OK polys", sum(len(o.data.polygons) for o in col.objects if o.type == "MESH"))
