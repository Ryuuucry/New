"""character_polish_v3.py - v2 hero -> v3: canon Darkseid costume + chiselled stone skin + satin plates with metal trims. Same mesh, same bones.
  blender -b hero_v2.blend --python character_polish_v3.py -- OUT.blend [OUT.glb]     (runs rig_and_anim.upgrade at the end)
Canon fixes: bare grey thighs between a short banded skirt and the boots; plain grey banded belt, no gold buckle; heavier jaw."""
import bpy, bmesh, math, os, sys
from mathutils import Vector as V
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import rig_and_anim as rg
argv = sys.argv[sys.argv.index("--") + 1:]; O = bpy.data.objects; M = bpy.data.materials; body, arm = O["Darkseid_Body"], O["Hero_Armature"]; col = body.users_collection[0]
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(max(0, min(1, (x - a) / (b - a))))

# ------------------------------------------------------------------ geometry
for n in ("Darkseid_ChestPlate", "Darkseid_BeltBuckle", "Darkseid_Leggings", "Darkseid_Tasset_Front", "Darkseid_Tasset_Back"):
    if n in O: O.remove(O[n], do_unlink=True)
# heavier, squarer jaw + neck: one smooth field applied to everything on the head, so cowl and face stay fitted
for o in col.objects:
    if o.type != "MESH" or "Sabaton" in o.name: continue
    for v in o.data.vertices:
        c = v.co
        if 1.52 < c.z < 1.72 and abs(c.x) < .16: k = smooth(1.52, 1.60, c.z) * (1 - smooth(1.63, 1.72, c.z)); c.x *= 1 + .20 * k; c.y -= .008 * k * (c.y < -.03)
bump_ = lambda x, c, w: math.exp(-((x - c) / w) ** 2)
for n_ in ("Darkseid_Body", "Darkseid_Eyebrows"):
    for v in O[n_].data.vertices:
        c = v.co
        if c.y > -.035 or c.z < 1.585 or c.z > 1.76: continue
        ax = abs(c.x); br = bump_(c.z, 1.728, .012) * bump_(ax, .030, .034); ck = bump_(c.z, 1.672, .013) * bump_(ax, .055, .016); ch = bump_(c.z, 1.590, .012) * bump_(ax, 0, .034); ho = bump_(c.z, 1.643, .016) * bump_(ax, .050, .013); ns = bump_(c.z, 1.690, .022) * bump_(ax, 0, .010)
        c.y -= .012 * br + .009 * ck + .015 * ch - .008 * ho + .004 * ns; c.x += math.copysign(.005 * ck, c.x); c.z -= .005 * ch + .003 * br
bm = bmesh.new(); bm.from_mesh(body.data)      # close the open lips and relax the crease around them
bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary and all(v.co.z > 1.55 for v in e.verts)], sides=0); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
mz = {v: smooth(1.633, 1.637, v.co.z) * (1 - smooth(1.652, 1.660, v.co.z)) * (1 - smooth(.035, .055, abs(v.co.x))) for v in bm.verts if v.co.y < -.05 and 1.60 < v.co.z < 1.68}
for _ in range(4):
    q = {v: v.co.lerp(sum((e.other_vert(v).co for e in v.link_edges), V()) / len(v.link_edges), .55 * k) for v, k in mz.items() if k > 0 and v.link_edges}
    for v, c in q.items(): v.co = c
bm.to_mesh(body.data); bm.free()
for n in ("Darkseid_OmegaBacking", "Darkseid_OmegaDecal"):
    for v in O[n].data.vertices: v.co.y += .012
def skinned(name, bm, mat, wf, sol=0, bev=0):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = O.new(name, me); col.objects.link(o); o.parent = arm; me.materials.append(mat)
    for v in me.vertices:
        w = wf(v); t = sum(w.values())
        for b, x in w.items():
            if x > .01: (o.vertex_groups.get(b) or o.vertex_groups.new(name=b)).add([v.index], x / t, "REPLACE")
    for p in me.polygons: p.use_smooth = True
    if sol: m = o.modifiers.new("Solidify", "SOLIDIFY"); m.thickness = sol; m.offset = 0
    if bev: m = o.modifiers.new("Bevel", "BEVEL"); m.width = bev; m.segments = 2; m.limit_method = "ANGLE"
    o.modifiers.new("Armature", "ARMATURE").object = arm; return o
def band(rows, seg=72):      # rows = [(z, rx, ry, cy)]
    bm = bmesh.new(); R = []
    for z, rx, ry, cy in rows: R.append([bm.verts.new((rx * math.copysign(abs(math.cos(a)) ** .86, math.cos(a)), cy + ry * math.copysign(abs(math.sin(a)) ** .92, math.sin(a)), z)) for a in (math.tau * i / seg for i in range(seg))])
    for a, b in zip(R, R[1:]):
        for i in range(seg): bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

from mathutils.bvhtree import BVHTree
def clean_rims(o, it=14):      # cut sawtooth ears off open edges, then relax the rim along itself
    bm = bmesh.new(); bm.from_mesh(o.data)
    for _ in range(3): bmesh.ops.delete(bm, geom=[f for f in bm.faces if sum(e.is_boundary for e in f.edges) >= (2 if len(f.verts) < 5 else 3)], context="FACES"); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    nb = {v: [e.other_vert(v) for e in v.link_edges if e.is_boundary] for v in bm.verts if v.is_boundary}
    for _ in range(it):
        q = {v: v.co.lerp((n[0].co + n[1].co) / 2, .6) for v, n in nb.items() if len(n) == 2}
        for v, c in q.items(): v.co = c
    bm.to_mesh(o.data); bm.free()
tu = O["Darkseid_Tunic"]; bm = bmesh.new(); bm.from_mesh(tu.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z < 1.045], context="FACES"); bm.to_mesh(tu.data); bm.free()
for n in ("Darkseid_Tunic", "Darkseid_Cowl"): clean_rims(O[n])
dg = bpy.context.evaluated_depsgraph_get(); arm.data.pose_position = "REST"; bpy.context.view_layer.update()
tree = lambda *n: [BVHTree.FromPolygons([v.co for v in O[x].data.vertices], [p.vertices for p in O[x].data.polygons]) for x in n]
X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1)); lin = lambda a, b, n: [a + (b - a) * i / (n - 1) for i in range(n)]
def lathe(name, origin, axis, u, w, stations, trees, pad, mat, wf, seg=40, smooth_it=2, far=.112):
    """clean shell of revolution around a limb: outside-in raycasts against the old surfaces, holes interpolated, then relaxed"""
    R = []
    for st, extra in stations:
        c = origin(st); row = []
        for i in range(seg):
            a = math.tau * i / seg; d = u * math.cos(a) + w * math.sin(a); r = [far - h[3] for t in trees for h in [t.ray_cast(c + d * far, -d, far)] if h[0] is not None and t is not OLD["Darkseid_Body"]] + [h[3] for t in trees for h in [t.ray_cast(c, d, .16)] if h[0] is not None and t is OLD["Darkseid_Body"]]; row.append(max(r) if r else None)
        ok = [i for i in range(seg) if row[i] is not None]; row = [row[i] if row[i] is not None else (row[max((k for k in ok if k <= i), default=ok[-1])] + row[min((k for k in ok if k >= i), default=ok[0])]) / 2 for i in range(seg)]
        for _ in range(3): row = [(row[i - 1] + 2 * row[i] + row[(i + 1) % seg]) / 4 for i in range(seg)]
        R.append([r + pad + extra for r in row])
    for _ in range(smooth_it): R = [R[0]] + [[(a + 2 * b + c) / 4 for a, b, c in zip(R[k - 1], R[k], R[k + 1])] for k in range(1, len(R) - 1)] + [R[-1]]
    bm = bmesh.new(); rings = []
    for (st, _), row in zip(stations, R): c = origin(st); rings.append([bm.verts.new(c + (u * math.cos(math.tau * i / seg) + w * math.sin(math.tau * i / seg)) * row[i]) for i in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for i in range(seg): bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
# the skin under the tunic shrinks away from it, so the tunic's own clean rim is the only visible border (no sawtooth material edge)
tt_ = tree("Darkseid_Tunic"); NV = [v.normal.copy() for v in body.data.vertices]
for v in body.data.vertices:
    if v.co.z > 1.03 and any((h := t.find_nearest(v.co, .03))[0] is not None for t in tt_): v.co -= NV[v.index] * .011
for p_ in body.data.polygons:
    if p_.center.z > 1.03: p_.material_index = 0
OLD = {n: tree(n)[0] for n in ("Darkseid_Body", "Darkseid_Boots")}
for n in ("Darkseid_Vambraces", "Darkseid_Boots"): O.remove(O[n], do_unlink=True)

# --- closed mouth: a stone strip right behind the lips, so the gap reads as a tight dark line instead of a hole
bt_ = OLD["Darkseid_Body"]; bm = bmesh.new(); G_ = []
hit = lambda x, z: (lambda h: h[0].y if h[0] is not None else 0)(bt_.ray_cast(V((x, -.3, z)), V((0, 1, 0)), .3))
for i in range(25):
    x = -.036 + .003 * i; y0 = min(hit(x, 1.612 + .003 * j) for j in range(9)); G_.append([bm.verts.new((x, y0 + .0022 + .012 * abs(j - 3) / 3, 1.611 + .004 * j)) for j in range(7)])
for a, b in zip(G_, G_[1:]):
    for j in range(6): bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))
skinned("Darkseid_LipSeal", bm, M["Mat_Darkseid_StoneSkin"], lambda v: {"Head": 1})
# --- helmet: one smooth shell with a clean face opening (replaces the lumpy hair-derived cowl) + neck sleeve
def helmet():
    c0 = V((0, .004, 1.685)); bt = OLD["Darkseid_Body"]; rows = []; els = lin(88, 32, 16) + lin(30.5, 8, 14) + lin(4, -48, 15); nc = 34
    for el in els:
        a0 = 0 if el > 31 else 60 * math.sqrt(max(0, 1 - ((el - 8) / 23) ** 2)) if el > 8 else 60 - 6 * (8 - el) / 56; row = []
        for k in range(nc):
            az = math.radians(a0 + (180 - a0) * k / (nc - 1)); e = math.radians(el); d = V((math.sin(az) * math.cos(e), -math.cos(az) * math.cos(e), math.sin(e))); h = bt.ray_cast(c0 + d * .20, -d, .2); r = .20 - h[3] if h[0] is not None else .09; row.append([d, min(r, .125) + .011])
        rows.append(row)
    for _ in range(9):
        q = [[(rows[max(i - 1, 0)][k][1] + rows[min(i + 1, len(rows) - 1)][k][1] + rows[i][max(k - 1, 0)][1] + rows[i][min(k + 1, nc - 1)][1] + 2 * rows[i][k][1]) / 6 for k in range(nc)] for i in range(len(rows))]
        for i in range(len(rows)):
            for k in range(nc): rows[i][k][1] = q[i][k]
    bm = bmesh.new(); top = None
    for g in (1, -1):
        G = [[bm.verts.new((c0 + d * r).to_tuple() if g > 0 else ((-(d.x * r)), c0.y + d.y * r, c0.z + d.z * r)) for d, r in row] for row in rows]
        for a, b in zip(G, G[1:]):
            for k in range(nc - 1): bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0012); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary and all(v.co.z > 1.78 for v in e.verts)], sides=80); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
O.remove(O["Darkseid_Cowl"], do_unlink=True); CW = skinned("Darkseid_Cowl", helmet(), M["Mat_Darkseid_ArmorNavy"], lambda v: {"Head": 1}, 0); m = CW.modifiers.new("Solidify", "SOLIDIFY"); m.thickness = .008; m.offset = 1; CW.modifiers.move(len(CW.modifiers) - 1, 0)
skinned("Darkseid_NeckSleeve", lathe("n", lambda z: V((0, .030 - .02 * smooth(1.52, 1.60, z), z)), Z, X, Y, [(z, 0) for z in lin(1.510, 1.566, 8)], [OLD["Darkseid_Body"]], .008, None, None, 48, 1), M["Mat_Darkseid_TunicFabric"], lambda v: {"Head": smooth(1.555, 1.61, v.co.z), "neck_01": 1 - smooth(1.555, 1.61, v.co.z)}, .004)
# ------------------------------------------------------------------ shaders (all in rest space, so nothing swims)
for o in col.objects:
    if o.type == "MESH": a = o.data.attributes.get("rest") or o.data.attributes.new("rest", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", [c for v in o.data.vertices for c in v.co])
class Sh:
    def __init__(s, name):
        s.m = M.get(name) or M.new(name); s.m.use_nodes = True; s.nt = s.m.node_tree; s.nt.nodes.clear(); s.b = s.n("ShaderNodeBsdfPrincipled"); s.l(s.b.outputs[0], s.n("ShaderNodeOutputMaterial").inputs[0]); a = s.n("ShaderNodeAttribute"); a.attribute_name = "rest"; s.V = a.outputs["Vector"]
    def n(s, t, **k):
        x = s.nt.nodes.new(t); [setattr(x, a, v) for a, v in k.items()]; return x
    def l(s, a, b): s.nt.links.new(a, b)
    def scaled(s, v): x = s.n("ShaderNodeVectorMath", operation="MULTIPLY"); s.l(s.V, x.inputs[0]); x.inputs[1].default_value = v; return x.outputs[0]
    def noise(s, sc, d=5, r=.55, vec=None, dist=0): x = s.n("ShaderNodeTexNoise"); x.inputs["Scale"].default_value = sc; x.inputs["Detail"].default_value = d; x.inputs["Roughness"].default_value = r; x.inputs["Distortion"].default_value = dist; s.l(vec or s.V, x.inputs["Vector"]); return x.outputs[0]
    def rng(s, f, a, b, c=0, d=1): x = s.n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); s.l(f, x.inputs[0]); [setattr(x.inputs[i], "default_value", v) for i, v in zip((1, 2, 3, 4), (a, b, c, d))]; return x.outputs[0]
    def mth(s, op, a, b, c=None):
        x = s.n("ShaderNodeMath", operation=op)
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if hasattr(v, "is_output"): s.l(v, x.inputs[i])
            else: x.inputs[i].default_value = v
        return x.outputs[0]
    def mix(s, f, a, b, mode="MIX"):
        x = s.n("ShaderNodeMix", data_type="RGBA", blend_type=mode)
        for i, v in ((0, f), (6, a), (7, b)):
            if hasattr(v, "is_output"): s.l(v, x.inputs[i])
            else: x.inputs[i].default_value = v if i == 0 else (*v, 1)
        return x.outputs[2]
    def point(s): return s.n("ShaderNodeNewGeometry").outputs["Pointiness"]
    def bump(s, h, st, d): x = s.n("ShaderNodeBump"); x.inputs["Strength"].default_value = st; x.inputs["Distance"].default_value = d; s.l(h, x.inputs["Height"]); s.l(x.outputs[0], s.b.inputs["Normal"])
    def set(s, **k):
        for a, v in k.items():
            i = s.b.inputs[a.replace("_", " ")]
            if hasattr(v, "is_output"): s.l(v, i)
            else: i.default_value = v

# --- skin: chiselled slate. Clean planes, sparse long fissures, micro-grain only
s = Sh("Mat_Darkseid_StoneSkin"); tone = s.mix(s.rng(s.noise(6.5, 6, .62), .36, .64), (.105, .112, .132), (.215, .224, .252))
def fissure(sc, stretch, width, lo, hi):      # stretched voronoi edges, kept only inside noise patches -> directional cracks, not a pebble net
    wv = s.n("ShaderNodeTexNoise"); wv.inputs["Scale"].default_value = 7; wv.inputs["Detail"].default_value = 4; s.l(s.V, wv.inputs["Vector"]); off = s.n("ShaderNodeVectorMath", operation="SCALE"); s.l(wv.outputs[1], off.inputs[0]); off.inputs[3].default_value = .10
    ad = s.n("ShaderNodeVectorMath", operation="ADD"); s.l(s.scaled(stretch), ad.inputs[0]); s.l(off.outputs[0], ad.inputs[1]); vo = s.n("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE"); vo.inputs["Scale"].default_value = sc; s.l(ad.outputs[0], vo.inputs["Vector"])
    return s.mth("MULTIPLY", s.rng(vo.outputs[0], 0, width, 1, 0), s.rng(s.noise(4.3, 2), lo, hi))
f1 = fissure(7.0, (1.5, 1.2, .55), .026, .40, .52); f2 = fissure(15, (1.3, 1.3, .7), .030, .44, .55); cr = s.mth("MAXIMUM", f1, s.mth("MULTIPLY", f2, .75))
cav = s.rng(s.point(), .43, .505, .38, 1); c = s.mix(1, tone, s.mix(0, (1, 1, 1), (1, 1, 1)), "MULTIPLY"); dark = s.n("ShaderNodeHueSaturation"); s.l(tone, dark.inputs["Color"]); s.l(cav, dark.inputs["Value"]); c = s.mix(s.mth("MULTIPLY", cr, .86), dark.outputs[0], (.030, .031, .038))
img = next((i for i in bpy.data.images if "face_detail" in i.name), None)
if img: uv = s.n("ShaderNodeUVMap"); uv.uv_map = "FaceDecalUV"; tx = s.n("ShaderNodeTexImage", image=img, extension="CLIP"); s.l(uv.outputs[0], tx.inputs[0]); c = s.mix(s.mth("MULTIPLY", tx.outputs["Alpha"], .0), c, tx.outputs["Color"])
grain = s.noise(150, 4, .6); facet = s.n("ShaderNodeTexVoronoi", feature="SMOOTH_F1"); facet.inputs["Scale"].default_value = 26; facet.inputs["Smoothness"].default_value = .25; s.l(s.scaled((1.2, 1.2, .8)), facet.inputs["Vector"]); h = s.mth("SUBTRACT", s.mth("ADD", s.mth("MULTIPLY", grain, .20), s.mth("MULTIPLY", facet.outputs[0], .55)), s.mth("MULTIPLY", cr, 1.0)); s.bump(h, .20, .007)
s.set(Base_Color=c, Roughness=s.mth("ADD", s.rng(s.noise(9, 4), .3, .7, .42, .54), s.mth("MULTIPLY", cr, .15)), Coat_Weight=.10, Coat_Roughness=.35, Specular_IOR_Level=.55)
s = Sh("Mat_Darkseid_StoneBrow"); s.set(Base_Color=s.mix(s.noise(20), (.045, .048, .058), (.080, .084, .10)), Roughness=s.rng(s.noise(40), .3, .7, .45, .6)); s.bump(s.noise(120), .12, .003)
def plate(name, a, b, wear, metal, r0, r1, coat, bump=.05, wearamt=.22, weave=0):
    s = Sh(name); w = s.mth("MULTIPLY", s.rng(s.point(), .53, .60), s.rng(s.noise(26, 5), .38, .62)); w = s.mth("MULTIPLY", w, wearamt)
    base = s.mix(s.rng(s.noise(4, 4), .3, .7), a, b); s.set(Base_Color=s.mix(w, base, wear), Metallic=metal, Roughness=s.rng(s.noise(12, 6, .6), .3, .7, r0, r1), Coat_Weight=coat, Coat_Roughness=.10); g = s.noise(260 if weave else 90, 3); s.bump(g, bump, .0015); return s.m
NAVY = plate("Mat_Darkseid_ArmorNavy", (.008, .038, .185), (.011, .050, .240), (.24, .34, .62), .62, .20, .32, .55)
STEEL = plate("Mat_Darkseid_ArmorSteel", (.20, .22, .27), (.30, .32, .38), (.62, .66, .74), .90, .22, .35, .15)
CLOTH = plate("Mat_Darkseid_TunicFabric", (.008, .036, .185), (.011, .046, .225), (.04, .10, .34), .12, .38, .50, .10, .10, .35, 1)
TRIM = plate("Mat_Darkseid_Trim", (.34, .38, .48), (.46, .51, .62), (.80, .84, .94), 1.0, .18, .28, .3)
BELT = plate("Mat_Darkseid_BeltGrey", (.22, .225, .25), (.29, .295, .325), (.55, .56, .62), .35, .30, .42, .25)

# --- canon belt (three plain bands, no buckle) and short horizontally-ridged skirt
old = O["Darkseid_Belt"]; O.remove(old, do_unlink=True)
wb = lambda v: {"pelvis": 1 - smooth(1.00, 1.09, v.co.z) * .6, "spine_01": smooth(1.00, 1.09, v.co.z) * .6}
rows = [(1.081, .135, .110, .029)]
for i in range(3):
    z0 = 1.078 - i * .036
    for dz, dr in ((0, 0), (.003, .0075), (.016, .0095), (.030, .0075), (.0335, 0)): t = (1.078 - z0 + dz) / .108; rows.append((z0 - dz, .183 + .010 * t + dr, .155 + .008 * t + dr, .029))
skinned("Darkseid_Belt", band(rows), BELT, wb, .006)
def ws(v):
    t = smooth(.97, .78, v.co.z) if False else 1 - smooth(.78, .97, v.co.z); side = smooth(-.09, .09, v.co.x); k = .55 * t; return {"pelvis": 1 - k, "thigh_l": k * side, "thigh_r": k * (1 - side)}
rows = []; n = 7; zt, zb = .985, .775
for i in range(n):
    for u, dr in ((0, 0), (.12, .0055), (.80, .0065), (.97, .001)): t = (i + u) / n; rows.append((zt + (zb - zt) * t, .186 + .046 * t ** .8 + dr, .160 + .036 * t ** .8 + dr, .029))
skinned("Darkseid_Skirt", band(rows, 84), NAVY, ws, .008)
# bare stone thighs; briefs under the skirt
cl = [i for i, m in enumerate(body.data.materials) if m and "Tunic" in m.name][0]
for p in body.data.polygons:
    if p.center.z < .845 and abs(p.center.x) < .27: p.material_index = 0
    elif p.center.z < 1.0 and abs(p.center.x) < .27: p.material_index = cl

# --- canon wrist cuffs and closed over-the-knee boots, lathed onto the limbs
def merge(name, bms, mat, wf):
    me = bpy.data.meshes.new("t"); bm = bmesh.new()
    for b in bms: b.to_mesh(me); b.free(); bm.from_mesh(me)
    return skinned(name, bm, mat, wf, .006)
merge("Darkseid_Vambraces", [lathe("c", lambda t, g=g: V((t * g, .098 - .022 * (t - .60) / .19, 1.446)), X, Y, Z, [(t, .007 * max(0, 1 - (t - .625) / .03) + .003 * max(0, 1 - (.79 - t) / .02)) for t in lin(.625, .79, 12)], [OLD["Darkseid_Body"]], .007, NAVY, None) for g in (1, -1)], NAVY, lambda v: {f"lowerarm_{'l' if v.co.x > 0 else 'r'}": 1})
wl = lambda v: (lambda s, k: {f"thigh_{s}": k, f"calf_{s}": 1 - k})("l" if v.co.x > 0 else "r", smooth(.485, .600, v.co.z))
merge("Darkseid_Boots", [lathe("b", lambda z, g=g: V((.119 * g, .070 - .02 * smooth(.45, .60, z), z)), Z, X, Y, [(z, .010 * smooth(.60, .645, z)) for z in lin(.088, .645, 30)], [OLD["Darkseid_Boots"], OLD["Darkseid_Body"]], .006, NAVY, None, 44, 3) for g in (1, -1)], NAVY, wl)

# --- metal trims: a beaded edge along every open rim, skinned with the rim's own weights
def trims(o, r, out):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update(); dl = bm.verts.layers.deform.active; E = {e for e in bm.edges if e.is_boundary and not ("Tunic" in o.name and (min(abs(v.co.x) for v in e.verts) < .10 or max(v.co.z for v in e.verts) < 1.12))}; loops = []
    while E:
        e = E.pop(); L = [e.verts[0], e.verts[1]]
        while True:
            q = next((x for x in L[-1].link_edges if x in E), None)
            if q is None: break
            E.discard(q); L.append(q.other_vert(L[-1]))
        if L[0] == L[-1]: L.pop()
        if len(L) > 7: loops.append(L)
    vs, fs, ws_ = [], [], []; names = {g.index: g.name for g in o.vertex_groups}
    for L in loops:
        P = [v.co + v.normal * out for v in L]; n = len(P); N = [v.normal.copy() for v in L]; G = [{names[k]: x for k, x in v[dl].items()} for v in L]
        for _ in range(3): P = [(P[i - 1] + P[i] * 2 + P[(i + 1) % n]) / 4 for i in range(n)]
        b0 = len(vs)
        for i in range(n):
            t = (P[(i + 1) % n] - P[i - 1]).normalized(); a = (N[i] - t * N[i].dot(t)).normalized(); b = t.cross(a)
            for k in range(8): an = math.tau * k / 8; vs.append(P[i] + a * math.cos(an) * r + b * math.sin(an) * r * 1.25); ws_.append(G[i])
        for i in range(n):
            for k in range(8): fs.append((b0 + i * 8 + k, b0 + i * 8 + (k + 1) % 8, b0 + ((i + 1) % n) * 8 + (k + 1) % 8, b0 + ((i + 1) % n) * 8 + k))
    bm.free()
    if not vs: return
    b2 = bmesh.new(); W = [b2.verts.new(v) for v in vs]; [b2.faces.new([W[i] for i in f]) for f in fs]; bmesh.ops.recalc_face_normals(b2, faces=b2.faces); skinned(o.name + "_Trim", b2, TRIM, lambda v: ws_[v.index])
for n, r, k in (("Darkseid_Cowl", .0062, .004), ("Darkseid_Tunic", .0080, .006), ("Darkseid_Vambraces", .0058, .002), ("Darkseid_Boots", .0062, .002)): trims(O[n], r, k)
for n in ():      # curved plates without facets
    if not O[n].modifiers.get("Smooth2"): m = O[n].modifiers.new("Smooth2", "SUBSURF"); m.levels = m.render_levels = 1
O["Darkseid_OmegaBacking"].data.materials[0] = STEEL
for o in col.objects:
    if o.type == "MESH" and not o.data.attributes.get("rest"): a = o.data.attributes.new("rest", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", [c for v in o.data.vertices for c in v.co])
arm.data.pose_position = "POSE"; bpy.context.view_layer.update(); print("RIG", rg.upgrade(arm, body)); rg.apply(arm, rg.solve(arm, "stance", "stance")); O_ = [o.name for o in col.objects]
bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=argv[0], compress=True)
if len(argv) > 1: bpy.ops.export_scene.gltf(filepath=argv[1], export_format="GLB", export_image_format="JPEG", export_apply=False)
print("POLISH_OK polys", sum(len(o.data.polygons) for o in col.objects if o.type == "MESH"), O_)
