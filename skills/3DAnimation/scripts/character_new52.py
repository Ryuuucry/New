"""character_new52.py - Darkseid, New 52 / Prime Earth look, built to the USER'S reference picture (references/character_dna.json -> user_look_ref).
Huge shoulders, arms and fists on a small head; craggy brown-grey rock skin with a bare crown; charcoal segmented armour; white-hot Omega with a red orb, glowing belt frame and helmet edge.
  blender -b archive_v2/hero_char.blend --python character_new52.py -- OUT.blend [OUT.glb]     (runs rig_and_anim.upgrade at the end)"""
import bpy, bmesh, math, os, sys
from mathutils import Vector as V
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import rig_and_anim as rg
argv = sys.argv[sys.argv.index("--") + 1:]; O = bpy.data.objects; M = bpy.data.materials; body, arm = O["Darkseid_Body"], O["Hero_Armature"]; col = body.users_collection[0]
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(max(0, min(1, (x - a) / (b - a))))

# ------------------------------------------------------------------ geometry
for n in ("Darkseid_ChestPlate", "Darkseid_BeltBuckle", "Darkseid_Leggings", "Darkseid_Tasset_Front", "Darkseid_Tasset_Back"):
    if n in O: O.remove(O[n], do_unlink=True)
def ip(x, xs, ys):
    for a, b, p, q in zip(xs, xs[1:], ys, ys[1:]):
        if x <= b: return p + (q - p) * max(0, (x - a) / (b - a))
    return ys[-1]
def bulk(c):      # one smooth field for skin and clothes; the skeleton is refitted to the result afterwards
    ax, y, z = abs(c.x), c.y, c.z; g = 1 if c.x >= 0 else -1
    if z < 1.0:                                                # legs, around each leg's axis
        k = ip(z, (0, .10, .14, .32, .50, .62, .82, 1.0), (.30, .26, .22, .40, .30, .40, .42, .08)); cx, cy = .125, .045; nx = max(.008 if ax > .004 else 0, cx + (ax - cx) * (1 + k)); return V((g * nx, cy + (y - cy) * (1 + k * .9), z))
    if z > 1.60 and ax < .13: return c
    t = smooth(.17, .25, ax) * smooth(1.26, 1.32, z); s0 = 1 + .37 * smooth(1.10, 1.36, z) * (1 - smooth(1.52, 1.60, z)) + .09 * (1 - smooth(1.05, 1.2, z)) * smooth(1.0, 1.05, z)
    nx = (ax * s0) * (1 - t) + (ax + .070) * t + max(0, ax - .79) * .62; k = ip(ax, (.18, .26, .36, .50, .60, .74, .80, 1.1), (0, .62, .72, .56, .72, .62, .62, .62)) * t
    dy = .24 * smooth(1.08, 1.34, z) * (1 - smooth(1.50, 1.58, z)) * (1 - t); ny = .04 + (y - .04) * (1 + dy); ny = .088 + (ny - .088) * (1 + k); nz = z if not k else 1.448 + (z - 1.448) * (1 + k)
    if ax < .20 and 1.44 < z < 1.60: nz += .066 * math.exp(-((ax - .11) / .055) ** 2) * smooth(1.44, 1.50, z) * (1 - smooth(1.55, 1.60, z)) * smooth(-.05, .02, y); q = .26 * smooth(1.48, 1.52, z) * (1 - smooth(1.57, 1.60, z)) * (ax < .13) * smooth(-.075, -.05, y); nx *= 1 + q; ny = .04 + (ny - .04) * (1 + q)
    return V((g * nx, ny, nz))
# joints are fitted on the clean mesh, then carried through the same bulk field as the skin (fitting on the carved rock mesh misplaces the knuckles)
bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="EDIT"); print("FIT", rg.fit_joints(arm, body)); ARMS = [b for b in arm.data.edit_bones if b.head.z > 1.2 and (abs(b.head.x) > .15 or b.name.startswith("clavicle"))]
con = {b.name: b.use_connect for b in ARMS}; NP = {b.name: (b.head.copy() if b.name.startswith("clavicle") else bulk(b.head), bulk(b.tail), b.z_axis.copy()) for b in ARMS}
for b in ARMS: b.use_connect = False
for b in ARMS: b.head, b.tail = NP[b.name][:2]; b.align_roll(NP[b.name][2])
for b in ARMS: b.use_connect = con[b.name]
bpy.ops.object.mode_set(mode="OBJECT")
for n_ in ("Darkseid_Body", "Darkseid_Tunic", "Darkseid_Boots", "Darkseid_Sabaton_l", "Darkseid_Sabaton_r"):
    for v in O[n_].data.vertices: v.co = bulk(v.co)
for v in body.data.vertices:
    c = v.co; ax = abs(c.x)
    if c.y < -.03 and 1.58 < c.z < 1.68: g_ = math.exp(-((c.z - 1.627) / .016) ** 2); c.z += g_ * (.004 * math.exp(-(ax / .012) ** 2) - .0125 * math.exp(-((ax - .036) / .015) ** 2))
for v in O["Darkseid_Eyes"].data.vertices: v.co.z = 1.6985 + (v.co.z - 1.6985) * .60; v.co.y += .002      # deep, narrow stare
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
        c.y -= .017 * br + .012 * ck + .017 * ch - .012 * ho + .004 * ns; c.x += math.copysign(.005 * ck, c.x); c.z -= .005 * ch + .003 * br
bm = bmesh.new(); bm.from_mesh(body.data)      # close the open lips and relax the crease around them
bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary and all(v.co.z > 1.55 for v in e.verts)], sides=0); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
mz = {v: smooth(1.633, 1.637, v.co.z) * (1 - smooth(1.652, 1.660, v.co.z)) * (1 - smooth(.035, .055, abs(v.co.x))) for v in bm.verts if v.co.y < -.05 and 1.60 < v.co.z < 1.68}
for _ in range(4):
    q = {v: v.co.lerp(sum((e.other_vert(v).co for e in v.link_edges), V()) / len(v.link_edges), .55 * k) for v, k in mz.items() if k > 0 and v.link_edges}
    for v, c in q.items(): v.co = c
bm.to_mesh(body.data); bm.free()
for n in ("Darkseid_OmegaBacking", "Darkseid_OmegaDecal"): O.remove(O[n], do_unlink=True)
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
bm = bmesh.new(); bm.from_mesh(tu.data)
for _ in range(14):
    q = {v: v.co.lerp(sum((e.other_vert(v).co for e in v.link_edges), V()) / len(v.link_edges), .5 * smooth(1.40, 1.47, v.co.z)) for v in bm.verts if v.co.z > 1.40 and v.link_edges and not v.is_boundary}
    for v, c in q.items(): v.co = c
bm.to_mesh(tu.data); bm.free()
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
def headshape(c):      # proportions read off the user's close-up: tall wide dome, heavy jaw, broad nose, wide downturned mouth, V brow
    ax, y, z = abs(c.x), c.y, c.z; g = 1 if c.x >= 0 else -1
    if z < 1.553 or ax > .125: return c
    G = lambda v, m, w: math.exp(-((v - m) / w) ** 2); fr = smooth(-.03, -.05, y) if False else 1 - smooth(-.055, -.035, y); w = smooth(1.70, 1.77, z)
    x = ax * (1 + .13 * w + .15 * smooth(1.555, 1.60, z) * (1 - smooth(1.645, 1.69, z))); gm = G(z, 1.627, .015) * fr; gn = G(z, 1.667, .017) * (1 - smooth(.013, .030, ax)) * fr; gb = G(z, 1.721, .015) * fr
    if y > -.015 and 1.60 < z < 1.76: x = min(x, .079)                      # ears lie flat under the helmet
    x *= 1 + .30 * gm * (1 - smooth(.040, .062, ax)) + .55 * gn; y -= .008 * gn + .011 * gb * G(ax, .028, .030) - .05 * w * (y - .01) * 0
    ch = (1 - smooth(1.572, 1.606, z)) * smooth(1.553, 1.566, z) * (1 - smooth(-.045, -.015, y)) * (1 - smooth(.045, .07, ax)); z -= .013 * ch; y -= .011 * ch
    z += .021 * smooth(1.725, 1.80, z) - .011 * gm * G(ax, .034, .014) - .011 * gb * G(ax, 0, .017) + .004 * gb * G(ax, .052, .015); return V((g * x, y, z))
for n_ in ("Darkseid_Body", "Darkseid_Eyebrows", "Darkseid_Eyes"):
    for v in O[n_].data.vertices: v.co = headshape(v.co)
for v in O["Darkseid_Eyes"].data.vertices: v.co.z = 1.6965 + (v.co.z - 1.6985) * .62; v.co.y += .0025      # narrow slits, deep under the brow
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
    c0 = V((0, .004, 1.685)); bt = OLD["Darkseid_Body"]; rows = []; els = lin(89.6, 32, 20) + lin(28, -48, 24); nc = 34
    for el in els:
        a0 = ip(el, (-48, -40, -26, -12, 4, 25, 60, 90), (20, 25, 38, 58, 65, 72, 78, 80)); row = []
        for k in range(nc):
            az = math.radians(a0 + (180 - a0) * k / (nc - 1)); e = math.radians(el); d = V((math.sin(az) * math.cos(e), -math.cos(az) * math.cos(e), math.sin(e))); tl = math.radians(46 * smooth(12, 80, el)); d = V((d.x, d.y * math.cos(tl) + d.z * math.sin(tl), d.z * math.cos(tl) - d.y * math.sin(tl))); h = bt.ray_cast(c0 + d * .20, -d, .2); r = .20 - h[3] if h[0] is not None else .09; row.append([d, min(r, .100 + .070 * smooth(15, 60, el)) + .0105 - .0055 * smooth(10, 40, el) + .0045 * smooth(5, 25, -el)])
        rows.append(row)
    for _ in range(5):
        q = [[(rows[max(i - 1, 0)][k][1] + rows[min(i + 1, len(rows) - 1)][k][1] + rows[i][max(k - 1, 0)][1] + rows[i][min(k + 1, nc - 1)][1] + 2 * rows[i][k][1]) / 6 for k in range(nc)] for i in range(len(rows))]
        for i in range(len(rows)):
            for k in range(nc): rows[i][k][1] = q[i][k]
    global RIM; RIM = [(el, c0 + row[0][0] * (row[0][1] + .0115)) for el, row in zip(els, rows)]
    bm = bmesh.new(); top = None
    for g in (1, -1):
        G = [[bm.verts.new((c0 + d * r).to_tuple() if g > 0 else ((-(d.x * r)), c0.y + d.y * r, c0.z + d.z * r)) for d, r in row] for row in rows]
        for a, b in zip(G, G[1:]):
            for k in range(nc - 1): bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0012); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
O.remove(O["Darkseid_Cowl"], do_unlink=True); CW = skinned("Darkseid_Cowl", helmet(), M["Mat_Darkseid_ArmorNavy"], lambda v: {"Head": 1}, 0); clean_rims(CW, 3); m = CW.modifiers.new("Solidify", "SOLIDIFY"); m.thickness = .006; m.offset = 1; CW.modifiers.move(len(CW.modifiers) - 1, 0)
skinned("Darkseid_NeckSleeve", lathe("n", lambda z: V((0, .030 - .02 * smooth(1.52, 1.60, z), z)), Z, X, Y, [(z, 0) for z in lin(1.510, 1.566, 8)], [OLD["Darkseid_Body"]], .008, None, None, 48, 1), M["Mat_Darkseid_TunicFabric"], lambda v: {"Head": smooth(1.555, 1.61, v.co.z), "neck_01": 1 - smooth(1.555, 1.61, v.co.z)}, .004)
for v in O['Darkseid_Tunic'].data.vertices: v.co.z -= .016 * smooth(1.47, 1.50, v.co.z) * (1 - smooth(.165, .205, abs(v.co.x)))      # stays under the collar plate
A0_ = lambda el: ip(el, (-48, -40, -26, -12, 4, 25, 60, 90), (20, 25, 38, 58, 65, 72, 78, 80))      # skin under the helmet shrinks away from it
for v in body.data.vertices:
    d_ = v.co - V((0, .004, 1.685))
    if abs(v.co.x) < .13 and v.co.z > 1.585 and d_.length > .02:
        el_ = math.degrees(math.asin(d_.z / d_.length)); az_ = math.degrees(math.atan2(abs(d_.x), -d_.y))
        if el_ < 12: v.co -= d_ * .15 * smooth(2, 9, az_ - A0_(max(-48, el_)))
# --- rock: subdivide the bare skin once or twice and carve real cracks, chips and an old man's scowl into it
from mathutils import noise as NZ
for v in body.data.vertices:      # chest/trap skin hides well below the armour
    if abs(v.co.x) < .235 and 1.08 < v.co.z < 1.60 and not (v.co.z > 1.53 and abs(v.co.x) < .105): v.co = V((v.co.x * .93, .04 + (v.co.y - .04) * .86, v.co.z - .030 * smooth(1.40, 1.50, v.co.z)))
bm = bmesh.new(); bm.from_mesh(body.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if 1.36 < f.calc_center_median().z < 1.74 and abs(f.calc_center_median().x) < (.225 if f.calc_center_median().z > 1.455 else .195) and not (f.calc_center_median().z > 1.53 and abs(f.calc_center_median().x) < .100)], context="FACES"); bm.to_mesh(body.data); bm.free()
SKIN = lambda c: (c.z > 1.555 and abs(c.x) < .105) or abs(c.x) > .20 and c.z > 1.15
bm = bmesh.new(); bm.from_mesh(body.data)
for lim in (.011, .0065):
    ed = [e for e in bm.edges if SKIN(e.verts[0].co) and SKIN(e.verts[1].co) and e.calc_length() > (lim if abs(e.verts[0].co.x) > .16 else lim * .5)]; bmesh.ops.subdivide_edges(bm, edges=ed, cuts=1, use_grid_fill=True, smooth=.35)
bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); bm.normal_update()
FOLD = [([(.008, 1.700), (.010, 1.722), (.005, 1.748)], .0055, .0036), ([(.022, 1.672), (.036, 1.650), (.050, 1.622), (.053, 1.594)], .0080, .0052), ([(.0, 1.760), (.026, 1.764), (.058, 1.752)], .0040, .0036), ([(.0, 1.782), (.028, 1.785), (.060, 1.772)], .0036, .0036), ([(.018, 1.681), (.036, 1.673), (.056, 1.682)], .0046, .0032), ([(.0, 1.606), (.018, 1.605), (.036, 1.597)], .0030, .0040), ([(.062, 1.664), (.068, 1.640), (.064, 1.610)], .0050, .0050), ([(.0, 1.626), (.020, 1.625), (.036, 1.617), (.046, 1.607)], .0060, .0026)]
def seg(p, a, b): dx, dz = b[0] - a[0], b[1] - a[1]; t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / (dx * dx + dz * dz + 1e-12))); return math.hypot(p[0] - a[0] - dx * t, p[1] - a[1] - dz * t)
mv = {}
for v in bm.verts:
    c = v.co
    if not SKIN(c): continue
    head = abs(c.x) < .16; ax = abs(c.x); w = V((c.x * 1.0, c.y, c.z * .8)); w = w + NZ.noise_vector(w * 9) * .035; sc = 19 if head else 11; D, P_ = NZ.voronoi(w * sc); e = D[1] - D[0]
    ck_ = (1 - smooth(0, .16, e)); cell = NZ.cell(P_[0] * 7.3); rg_ = NZ.ridged_multi_fractal(c * (44 if head else 24), .9, 2.1, 4, 1.0, 2.0)
    if head:
        eye = smooth(.012, .026, math.hypot((ax - .035) * .8, c.z - 1.699)) if c.y < -.02 else 1; d = -.0030 * ck_ + .0020 * (cell - .5) + .0011 * (rg_ - 1.2); d *= eye * (.45 + .55 * smooth(1.60, 1.63, c.z) if c.z < 1.63 else 1) * (.55 if c.y < -.03 and c.z < 1.74 else 1.35)
        if c.y < -.025:
            for pl, dep, wd in FOLD: q = min(seg((ax, c.z), a, b) for a, b in zip(pl, pl[1:])); d += -dep * math.exp(-(q / wd) ** 2) + .35 * dep * math.exp(-((q - wd * 2.1) / wd) ** 2)
    else: k_ = smooth(.20, .25, ax) * (1 - .80 * smooth(.88, .96, ax)); d = (-.0105 * ck_ + .0085 * (cell - .5) + .0034 * (rg_ - 1.2)) * k_
    mv[v] = v.normal * d
for v, d in mv.items(): v.co += d
bm.to_mesh(body.data); bm.free(); print("CRAG", len(mv), len(body.data.polygons))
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
    def rng_lin(s, f, a, b): x = s.n("ShaderNodeMapRange"); s.l(f, x.inputs[0]); x.inputs[1].default_value = a; x.inputs[2].default_value = b; return x.outputs[0]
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
            else: i.default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 else v

# --- skin: chiselled slate. Clean planes, sparse long fissures, micro-grain only
s = Sh("Mat_Darkseid_StoneSkin"); tone = s.mix(s.rng(s.noise(6.5, 6, .62), .36, .64), (.078, .064, .061), (.240, .202, .188))
def fissure(sc, stretch, width, lo, hi):      # stretched voronoi edges, kept only inside noise patches -> directional cracks, not a pebble net
    wv = s.n("ShaderNodeTexNoise"); wv.inputs["Scale"].default_value = 7; wv.inputs["Detail"].default_value = 4; s.l(s.V, wv.inputs["Vector"]); off = s.n("ShaderNodeVectorMath", operation="SCALE"); s.l(wv.outputs[1], off.inputs[0]); off.inputs[3].default_value = .10
    ad = s.n("ShaderNodeVectorMath", operation="ADD"); s.l(s.scaled(stretch), ad.inputs[0]); s.l(off.outputs[0], ad.inputs[1]); vo = s.n("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE"); vo.inputs["Scale"].default_value = sc; s.l(ad.outputs[0], vo.inputs["Vector"])
    return s.mth("MULTIPLY", s.rng(vo.outputs[0], 0, width, 1, 0), s.rng(s.noise(4.3, 2), lo, hi))
f1 = fissure(7.0, (1.5, 1.2, .55), .022, .40, .54); f2 = fissure(15, (1.3, 1.3, .7), .026, .42, .54); cr = s.mth("MAXIMUM", f1, s.mth("MULTIPLY", f2, .75))
cav = s.rng(s.point(), .43, .505, .38, 1); c = s.mix(1, tone, s.mix(0, (1, 1, 1), (1, 1, 1)), "MULTIPLY"); dark = s.n("ShaderNodeHueSaturation"); s.l(tone, dark.inputs["Color"]); s.l(cav, dark.inputs["Value"]); c = s.mix(s.mth("MULTIPLY", cr, .86), dark.outputs[0], (.012, .008, .008))
img = next((i for i in bpy.data.images if "face_detail" in i.name), None)
if img: uv = s.n("ShaderNodeUVMap"); uv.uv_map = "FaceDecalUV"; tx = s.n("ShaderNodeTexImage", image=img, extension="CLIP"); s.l(uv.outputs[0], tx.inputs[0]); c = s.mix(s.mth("MULTIPLY", tx.outputs["Alpha"], .0), c, tx.outputs["Color"])
grain = s.noise(150, 4, .6); facet = s.n("ShaderNodeTexVoronoi", feature="SMOOTH_F1"); facet.inputs["Scale"].default_value = 26; facet.inputs["Smoothness"].default_value = .25; s.l(s.scaled((1.2, 1.2, .8)), facet.inputs["Vector"]); h = s.mth("SUBTRACT", s.mth("ADD", s.mth("MULTIPLY", grain, .20), s.mth("MULTIPLY", facet.outputs[0], .55)), s.mth("MULTIPLY", cr, 1.0)); s.bump(h, .42, .010)
s.set(Base_Color=c, Roughness=s.mth("ADD", s.rng(s.noise(9, 4), .3, .7, .42, .54), s.mth("MULTIPLY", cr, .15)), Coat_Weight=.04, Coat_Roughness=.4, Specular_IOR_Level=.4)
s = Sh("Mat_Darkseid_StoneBrow"); s.set(Base_Color=s.mix(s.noise(20), (.045, .034, .031), (.090, .070, .063)), Roughness=s.rng(s.noise(40), .3, .7, .45, .6)); s.bump(s.noise(120), .12, .003)
def plate(name, a, b, wear, metal, r0, r1, coat, bump=.05, wearamt=.22, weave=0):
    s = Sh(name); w = s.mth("MULTIPLY", s.rng(s.point(), .53, .60), s.rng(s.noise(26, 5), .38, .62)); w = s.mth("MULTIPLY", w, wearamt)
    base = s.mix(s.rng(s.noise(4, 4), .3, .7), a, b); s.set(Base_Color=s.mix(w, base, wear), Metallic=metal, Roughness=s.rng(s.noise(12, 6, .6), .3, .7, r0, r1), Coat_Weight=coat, Coat_Roughness=.10); g = s.noise(260 if weave else 90, 3); s.bump(g, bump, .0015); return s.m
NAVY = plate("Mat_Darkseid_ArmorNavy", (.070, .073, .086), (.135, .140, .160), (.55, .56, .60), .70, .30, .46, .10)      # gauntlets, boots, helmet
STEEL = plate("Mat_Darkseid_ArmorSteel", (.10, .102, .112), (.17, .172, .185), (.55, .56, .60), .92, .24, .36, .15)
TRIM = plate("Mat_Darkseid_Trim", (.16, .162, .175), (.24, .242, .26), (.70, .70, .74), 1.0, .22, .32, .2)
TAB = plate("Mat_Darkseid_Tabard", (.050, .024, .022), (.085, .040, .036), (.2, .12, .1), .05, .60, .80, 0, .20, .25, 1)
s = Sh("Mat_Darkseid_TunicFabric"); CLOTH = s.m      # segmented chest / abs / thigh plates from the front-projected panel map
sp = s.n("ShaderNodeSeparateXYZ"); s.l(s.V, sp.inputs[0]); cb = s.n("ShaderNodeCombineXYZ"); s.l(s.rng_lin(sp.outputs[0], -.42, .42), cb.inputs[0]); s.l(s.rng_lin(sp.outputs[2], .50, 1.62), cb.inputs[1]); im = s.n("ShaderNodeTexImage", image=bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../assets/decals/new52_armor_map.png")), extension="EXTEND"); im.image.colorspace_settings.name = "Non-Color"; s.l(cb.outputs[0], im.inputs[0]); rgb = s.n("ShaderNodeSeparateColor"); s.l(im.outputs[0], rgb.inputs[0]); hh, ed = rgb.outputs[0], rgb.outputs[1]
pl = s.mix(s.rng(s.noise(5, 6, .65), .32, .68), (.120, .130, .158), (.255, .270, .310)); pl = s.mix(s.mth("MULTIPLY", ed, s.rng(s.noise(30, 5), .35, .60)), pl, (.62, .64, .68)); pl = s.mix(hh, (.004, .004, .005), pl)
s.set(Base_Color=pl, Metallic=.48, Roughness=s.rng(s.noise(14, 6, .65), .3, .7, .32, .52), Coat_Weight=.08, Coat_Roughness=.15); s.bump(s.mth("ADD", hh, s.mth("MULTIPLY", s.noise(60, 4), .035)), .95, .030)
def banded(name, axis_foot):      # boots / feet / cuffs: overlapping plates
    s = Sh(name); q = s.n("ShaderNodeSeparateXYZ"); s.l(s.V, q.inputs[0]); hi = s.rng(q.outputs[2], .125, .135) if axis_foot else 0; co = s.mix(hi, (0, 0, 0), (1, 1, 1)) if axis_foot else None
    a_ = s.mth("FRACT", s.mth("DIVIDE", q.outputs[2], .078), None); b_ = s.mth("FRACT", s.mth("DIVIDE", s.mth("SUBTRACT", q.outputs[1], s.mth("MULTIPLY", q.outputs[2], .5)), .052), None); f = s.mth("ADD", s.mth("MULTIPLY", a_, hi), s.mth("MULTIPLY", b_, s.mth("SUBTRACT", 1, hi)))
    gr = s.mth("MULTIPLY", s.rng(f, 0, .07), s.rng(f, .90, 1.0, 1, 0)); hh_ = s.mth("ADD", gr, s.mth("MULTIPLY", f, .5)); pl = s.mix(s.rng(s.noise(7, 6, .65), .32, .68), (.075, .080, .098), (.165, .172, .200)); ed = s.mth("MULTIPLY", s.rng(f, .78, .90), s.rng(s.noise(30, 5), .35, .6)); pl = s.mix(s.mth("MULTIPLY", ed, .7), pl, (.55, .57, .62)); pl = s.mix(gr, (.006, .006, .008), pl)
    s.set(Base_Color=pl, Metallic=.55, Roughness=s.rng(s.noise(14, 6, .65), .3, .7, .32, .52)); s.bump(hh_, .9, .020); return s.m
BOOT = banded("Mat_Darkseid_Boot", True)
def glowm(n, c, e): s = Sh(n); s.set(Base_Color=c, Emission_Color=c, Emission_Strength=e, Roughness=.4); return s.m
GLOW = glowm("Mat_Darkseid_Glow", (1, .40, .11), 8.0); ORB = glowm("Mat_Darkseid_Orb", (.42, .003, .002), .30); n_ = ORB.node_tree.nodes; tn = n_.new("ShaderNodeTexNoise"); tn.inputs["Scale"].default_value = 60; mr_ = n_.new("ShaderNodeMapRange"); mr_.inputs[3].default_value = .04; mr_.inputs[4].default_value = .16; bp_ = n_.new("ShaderNodeBump"); bp_.inputs["Strength"].default_value = .06; bp_.inputs["Distance"].default_value = .001; tl_ = ORB.node_tree.links.new; tl_(tn.outputs[0], mr_.inputs[0]); tl_(mr_.outputs[0], n_["Principled BSDF"].inputs["Roughness"]); tl_(tn.outputs[0], bp_.inputs["Height"]); tl_(bp_.outputs[0], n_["Principled BSDF"].inputs["Normal"]); COL_ = plate("Mat_Darkseid_Collar", (.016, .016, .020), (.034, .035, .042), (.30, .31, .34), .5, .34, .5, .1)
for q in M["Mat_Darkseid_OmegaEyes"].node_tree.nodes:
    if q.type == "BSDF_PRINCIPLED": q.inputs["Emission Color"].default_value = (1, .010, .004, 1); q.inputs["Base Color"].default_value = (.25, .002, .001, 1); q.inputs["Emission Strength"].default_value = 1.6; ORB.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 1; ORB.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .08

# --- belt band, tabard, collar
old = O["Darkseid_Belt"]; O.remove(old, do_unlink=True); BT = OLD["Darkseid_Body"]
wb = lambda v: {"pelvis": 1 - smooth(1.00, 1.09, v.co.z) * .6, "spine_01": smooth(1.00, 1.09, v.co.z) * .6}
def girth(z, pad, seg=72):
    o_ = V((0, .035, z)); row = []
    for i in range(seg): a = math.tau * i / seg; d = V((math.cos(a), math.sin(a), 0)); h = BT.ray_cast(o_, d, .4); row.append(h[3] if h[0] is not None else .17)
    for _ in range(6): row = [(row[i - 1] + 2 * row[i] + row[(i + 1) % seg]) / 4 for i in range(seg)]
    return [o_ + V((math.cos(math.tau * i / seg), math.sin(math.tau * i / seg), 0)) * (r + pad) for i, r in enumerate(row)]
bm = bmesh.new(); RR = [[bm.verts.new(p) for p in girth(z, pd)] for z, pd in ((1.105, -.02), (1.100, .018), (1.092, .026), (1.062, .028), (1.058, .022), (1.054, .028), (1.000, .030), (.996, .024), (.992, .030), (.972, .028), (.966, .010))]
for a, b in zip(RR, RR[1:]):
    for i in range(72): bm.faces.new((a[i], a[(i + 1) % 72], b[(i + 1) % 72], b[i]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); BELT_O = skinned("Darkseid_Belt", bm, STEEL, wb, 0)
def tab(sgn):
    bm = bmesh.new(); G_ = []
    for j in range(16):
        z = .99 - .40 * j / 15; hs = [h[0].y for x in (-.12, -.08, -.04, 0, .04, .08, .12) for h in [BT.ray_cast(V((x, .035 + sgn * .5, z)), V((0, -sgn, 0)), .6)] if h[0] is not None]; y = (min(hs) if sgn < 0 else max(hs)) if hs else .035 + sgn * .11; w = .070 - .016 * j / 15; G_.append((y + sgn * (.022 + .010 * j / 15), w, z))
    ys = [g[0] for g in G_]
    for _ in range(6): ys = [ys[0]] + [(a + 2 * b + c) / 4 for a, b, c in zip(ys, ys[1:], ys[2:])] + [ys[-1]]
    V_ = [[bm.verts.new((w * (i - 4) / 4, y + .006 * math.cos(i * 1.6) * (j / 15), z - (.018 * (1 - abs(i - 4) / 4) if j == 15 else 0))) for i in range(9)] for j, ((_, w, z), y) in enumerate(zip(G_, ys))]
    for a, b in zip(V_, V_[1:]):
        for i in range(8): bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    return bm
wt = lambda v: (lambda k: {"pelvis": 1 - k, "thigh_l": k / 2, "thigh_r": k / 2})(.62 * (1 - smooth(.62, .95, v.co.z)))
# (no cloth: the user's picture has none)
bm = bmesh.new(); CR_ = [[bm.verts.new((g_ * rx * math.sin(a), .048 - ry * math.cos(a), z + .018 * smooth(1.2, 3.1, a))) for g_, a in [(-1, math.pi - (math.pi - 1.05) * i / 17) if False else ((1 if i > 17 else -1), 1.05 + (math.pi - 1.05) * (1 - abs(i - 17) / 17)) for i in range(35)]] for z, rx, ry in ((1.478, .186, .146), (1.500, .160, .132), (1.520, .136, .118), (1.545, .112, .108), (1.572, .106, .106))]
for a, b in zip(CR_, CR_[1:]):
    for i in range(34): bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); skinned("Darkseid_Collar", bm, COL_, lambda v: {"spine_03": .6, "neck_01": .4}, .012)
cl = [i for i, m in enumerate(body.data.materials) if m and "Tunic" in m.name][0]
for p in body.data.polygons:
    if p.center.z < 1.03 and abs(p.center.x) < .33: p.material_index = cl

# --- canon wrist cuffs and closed over-the-knee boots, lathed onto the limbs
def merge(name, bms, mat, wf):
    me = bpy.data.meshes.new("t"); bm = bmesh.new()
    for b in bms: b.to_mesh(me); b.free(); bm.from_mesh(me)
    return skinned(name, bm, mat, wf, .006)
merge("Darkseid_Vambraces", [lathe("c", lambda t, g=g: V((t * g, .100 - .024 * (t - .65) / .20, 1.446)), X, Y, Z, [(t, .010 * max(0, 1 - (t - .675) / .02) + .006 * max(0, 1 - (.842 - t) / .012) + (.007 if int((t - .675) / .042) % 2 else 0)) for t in lin(.675, .842, 26)], [OLD["Darkseid_Body"]], .010, NAVY, None) for g in (1, -1)], NAVY, lambda v: {f"lowerarm_{'l' if v.co.x > 0 else 'r'}": 1})
wl = lambda v: (lambda s, k: {f"thigh_{s}": k, f"calf_{s}": 1 - k})("l" if v.co.x > 0 else "r", smooth(.485, .600, v.co.z))
merge("Darkseid_Boots", [lathe("b", lambda z, g=g: V((.128 * g, .072 - .02 * smooth(.45, .60, z), z)), Z, X, Y, [(z, .012 * smooth(.50, .53, z) + (.006 if int(z / .07) % 2 else 0)) for z in lin(.088, .535, 34)], [OLD["Darkseid_Boots"], OLD["Darkseid_Body"]], .006, BOOT, None, 44, 3) for g in (1, -1)], BOOT, wl)
for n in ('Darkseid_Sabaton_l', 'Darkseid_Sabaton_r'):
    O[n].data.materials.clear(); O[n].data.materials.append(NAVY); m = O[n].modifiers.new('Round', 'SUBSURF'); m.levels = m.render_levels = 2; O[n].modifiers.move(len(O[n].modifiers) - 1, 0); [setattr(p, 'use_smooth', True) for p in O[n].data.polygons]

# --- metal trims: a beaded edge along every open rim, skinned with the rim's own weights
def trims(o, r, out, mat_=None):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update(); dl = bm.verts.layers.deform.active; E = {e for e in bm.edges if e.is_boundary and not ("Tunic" in o.name and (min(abs(v.co.x) for v in e.verts) < .20 or max(v.co.z for v in e.verts) < 1.12))}; loops = []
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
    b2 = bmesh.new(); W = [b2.verts.new(v) for v in vs]; [b2.faces.new([W[i] for i in f]) for f in fs]; bmesh.ops.recalc_face_normals(b2, faces=b2.faces); skinned(o.name + "_Trim", b2, mat_ or TRIM, lambda v: ws_[v.index])
for n, r, k in (("Darkseid_Cowl", .0027, .010), ("Darkseid_Tunic", .0085, .006), ("Darkseid_Vambraces", .0062, .002), ("Darkseid_Boots", .0066, .002)): trims(O[n], r, k)
for n in ():      # curved plates without facets
    if not O[n].modifiers.get("Smooth2"): m = O[n].modifiers.new("Smooth2", "SUBSURF"); m.levels = m.render_levels = 1
# --- glowing line work, laid onto the armour by raycast and skinned with the nearest armour weights
from mathutils.kdtree import KDTree
SF = [BVHTree.FromPolygons([v.co for v in o.data.vertices], [p.vertices for p in o.data.polygons]) for o in (O["Darkseid_Tunic"], body, BELT_O)]
KD = []; 
for o in (O["Darkseid_Tunic"], body):
    nm = {g.index: g.name for g in o.vertex_groups}; KD += [(v.co.copy(), {nm[g.group]: g.weight for g in v.groups}) for v in o.data.vertices if v.co.z > 1.0 and abs(v.co.x) < .30]
kd = KDTree(len(KD)); [kd.insert(c, i) for i, (c, _) in enumerate(KD)]; kd.balance()
def surf(x, z, out):
    hs = [h[0].y - (.012 if k == 0 else 0) for k, t in enumerate(SF) for h in [t.ray_cast(V((x, -.7, z)), V((0, 1, 0)), .8)] if h[0] is not None]; return V((x, (min(hs) if hs else -.1) - out, z))
def near(v): 
    w = {}
    for co, i, d in kd.find_n(v.co, 4):
        for k, x in KD[i][1].items(): w[k] = w.get(k, 0) + x / (d + .004)
    return w
def line(name, pts, r, out=.004, closed=False, mat_=None, belt=False):
    P = []; q = pts + [pts[0]] if closed else pts
    for a, b in zip(q, q[1:]): n = max(2, int(math.dist(a, b) / .006)); P += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    if not closed: P.append(pts[-1])
    P = [surf(x, z, out) for x, z in P]; n = len(P); ys = [p.y for p in P]
    for _ in range(5): ys = [(ys[i - 1 if i or closed else 0] + 2 * ys[i] + ys[(i + 1) % n if closed else min(i + 1, n - 1)]) / 4 for i in range(n)]
    for p, y in zip(P, ys): p.y = min(y, p.y)
    bm = bmesh.new(); RG = []
    for i in range(n):
        t = (P[(i + 1) % n if closed else min(i + 1, n - 1)] - P[i - 1 if i or closed else 0]).normalized(); a = V((0, 1, 0)); a = (a - t * a.dot(t)).normalized(); b = t.cross(a); RG.append([bm.verts.new(P[i] + a * math.cos(math.tau * k / 8) * r * .55 + b * math.sin(math.tau * k / 8) * r) for k in range(8)])
    for i in range(n if closed else n - 1):
        for k in range(8): bm.faces.new((RG[i][k], RG[i][(k + 1) % 8], RG[(i + 1) % n][(k + 1) % 8], RG[(i + 1) % n][k]))
    if not closed: bm.faces.new(RG[0]); bm.faces.new(RG[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return skinned("Darkseid_Glow_" + name, bm, mat_ or GLOW, wb if belt else near)
def omega(cx, cz, R_, feet): A = [(cx + R_ * math.cos(math.radians(a)), cz + R_ * .98 * math.sin(math.radians(a))) for a in range(-58, 239, 9)]; return [(-x, z) for x, z in reversed(feet)] + list(reversed(A)) + feet if False else [(x, z) for x, z in reversed(feet)] + A + [(-x, z) for x, z in feet]
line("OmegaChest", omega(0, 1.424, .062, [(.050, 1.362), (.120, 1.356), (.185, 1.366), (.226, 1.394)]), .0086)
line("OmegaBelt", omega(0, 1.036, .031, [(.024, 1.004), (.052, 1.002)]), .0050, .005, belt=True); line("BeltFrame", [(.052, 1.002), (.120, 1.000), (.158, 1.086), (0, 1.092), (-.158, 1.086), (-.120, 1.000), (-.052, 1.002)], .0055, .005, belt=True)
def ribbon(name, pts, out=.010, mat_=None):      # pts = [(x, z, half width)] mitred flat blade on the armour
    P = []
    for a, b in zip(pts, pts[1:]): P += [tuple(a[k] + (b[k] - a[k]) * i / 6 for k in range(3)) for i in range(6)]
    P.append(pts[-1]); bm = bmesh.new(); L = []
    for i, p in enumerate(P):
        a, b = P[max(i - 1, 0)], P[min(i + 1, len(P) - 1)]; t = V((b[0] - a[0], 0, b[1] - a[1])).normalized(); n = V((-t.z, 0, t.x)); L.append([surf(p[0] + n.x * p[2] * u, p[1] + n.z * p[2] * u, out) for u in (-1, 0, 1)])
    for _ in range(4):
        Y_ = [[q.y for q in r_] for r_ in L]
        for i in range(len(L)):
            for k in range(3): L[i][k].y = min(Y_[i][k], (Y_[max(i - 1, 0)][k] + Y_[min(i + 1, len(L) - 1)][k] + Y_[i][k] + Y_[i][1]) / 4)
    L = [[bm.verts.new(q) for q in r_] for r_ in L]
    for a, b in zip(L, L[1:]):
        for k in range(2): bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return skinned("Darkseid_Glow_" + name, bm, mat_ or GLOW, near, .004)
for g_, nm_ in ((1, "l"), (-1, "r")): ribbon("Strap_" + nm_, [(g_ * .128, 1.505, .0125), (g_ * .165, 1.478, .0125), (g_ * .197, 1.446, .0120), (g_ * .186, 1.418, .0070), (g_ * .176, 1.394, .0015)])
def tube(name, P, rad, wf):
    bm = bmesh.new(); RG = []; n = len(P)
    for i in range(n):
        t = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized(); a = (P[i] - V((0, .02, 1.66))); a = (a - t * a.dot(t)).normalized(); b = t.cross(a); r = rad * min(1, .25 + min(i, n - 1 - i) / 1.5); RG.append([bm.verts.new(P[i] + a * math.cos(math.tau * k / 8) * r * .6 + b * math.sin(math.tau * k / 8) * r) for k in range(8)])
    for i in range(n - 1):
        for k in range(8): bm.faces.new((RG[i][k], RG[i][(k + 1) % 8], RG[i + 1][(k + 1) % 8], RG[i + 1][k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); skinned("Darkseid_Glow_" + name, bm, GLOW, wf)
CG = [p for el, p in RIM if -41 < el < 9]
for g_, nm_ in ((1, "l"), (-1, "r")): tube("Helm_" + nm_, [V((g_ * p.x, p.y, p.z)) for p in CG], .0040, lambda v: {"Head": 1})
def orb(name, x, z, r, belt):
    c = surf(x, z, -.004); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=16, radius=r); [setattr(v, "co", V((v.co.x, v.co.y * .7, v.co.z)) + c) for v in bm.verts]; skinned("Darkseid_Glow_" + name, bm, ORB, (lambda v: wb(type("q", (), dict(co=c)))) if belt else (lambda w: (lambda v: w))(near(type("q", (), dict(co=c)))))
orb("OrbChest", 0, 1.436, .036, False); orb("OrbBelt", 0, 1.044, .023, True)
for o in col.objects:
    if o.type == "MESH" and not o.data.attributes.get("rest"): a = o.data.attributes.new("rest", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", [c for v in o.data.vertices for c in v.co])
def sink(c): k = smooth(1.515, 1.600, c.z); return V((c.x, c.y - .030 * k, c.z - .046 * k))
for o in col.objects:
    if o.type == "MESH":
        for v in o.data.vertices: v.co = sink(v.co)
bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="EDIT")
for b in arm.data.edit_bones:
    if b.name == "Head" or any(p.name == "Head" for p in b.parent_recursive): b.head += V((0, -.030, -.046)); b.tail += V((0, -.030, -.046))
bpy.ops.object.mode_set(mode="OBJECT")
arm.data.pose_position = "POSE"; bpy.context.view_layer.update(); print("RIG", rg.upgrade(arm, body)); rg.apply(arm, rg.solve(arm, "stance", "stance")); O_ = [o.name for o in col.objects]
bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=argv[0], compress=True)
if len(argv) > 1: bpy.ops.export_scene.gltf(filepath=argv[1], export_format="GLB", export_image_format="JPEG", export_apply=False)
print("POLISH_OK polys", sum(len(o.data.polygons) for o in col.objects if o.type == "MESH"), O_)
