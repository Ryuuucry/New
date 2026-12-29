"""build_hero.py - Ovren Kael, the Dusk Warden (original character).
Anatomy + skeleton: Quaternius superhero male (CC0), unchanged. Only the costume is made here.
SKILL_DIR=<3DAnimation skill> blender -b --python build_hero.py -- OUT.blend SHEET_DIR [front,q34,side,back,face]"""
import bpy, bmesh, sys, os, math
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
SK = os.environ.get("SKILL_DIR", os.path.expanduser("~/skills/3DAnimation"))
sys.path.insert(0, SK + "/scripts")
import rig_and_anim as rg, scene_helpers as sh
A = sys.argv[sys.argv.index("--") + 1:]
OUT, SHEET = os.path.abspath(A[0]), os.path.abspath(A[1]); WANT = A[2].split(",") if len(A) > 2 else None
os.makedirs(SHEET, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SK + "/assets/models/quaternius_superhero_male.glb")
S = bpy.context.scene
for n in ("Eyebrows", "Eyes", "Icosphere"): bpy.data.objects.remove(bpy.data.objects[n])
arm = bpy.data.objects["Armature"]; body = bpy.data.objects["SuperHero_Male"]; arm.name = "Ovren_Rig"; body.name = "Ovren_Body"
arm.animation_data_clear()


# ---------------------------------------------------------------- materials (satin, bump <= .12)
def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(((x + .055) / 1.055) ** 2.4 if x > .04045 else x / 12.92 for x in c) + (1,)


def mat(n, c, rough=.45, metal=0, coat=0, sheen=0, weave=0, edge=None):
    m = bpy.data.materials.new(n); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = N["Principled BSDF"]
    for k, v in (("Base Color", lin(c)), ("Roughness", rough), ("Metallic", metal), ("Coat Weight", coat), ("Coat Roughness", .18), ("Sheen Weight", sheen)): b.inputs[k].default_value = v
    if weave:
        t = N.new("ShaderNodeTexWave"); t.inputs["Scale"].default_value = 95; t.inputs["Distortion"].default_value = .6; g = N.new("ShaderNodeTexCoord")
        u = N.new("ShaderNodeBump"); u.inputs["Strength"].default_value = weave; u.inputs["Distance"].default_value = .002
        L.new(g.outputs["Object"], t.inputs["Vector"]); L.new(t.outputs["Fac"], u.inputs["Height"]); L.new(u.outputs["Normal"], b.inputs["Normal"])
    if edge:      # lighter worn edges
        g = N.new("ShaderNodeNewGeometry"); r = N.new("ShaderNodeMapRange"); r.inputs[1].default_value = .52; r.inputs[2].default_value = .62; x = N.new("ShaderNodeMix"); x.data_type = "RGBA"
        x.inputs[6].default_value = lin(c); x.inputs[7].default_value = lin(edge); L.new(g.outputs["Pointiness"], r.inputs[0]); L.new(r.outputs[0], x.inputs[0]); L.new(x.outputs[2], b.inputs["Base Color"])
    return m


def glow(n, c, s):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(c); b.inputs["Emission Color"].default_value = lin(c); b.inputs["Emission Strength"].default_value = s; return m


M = dict(suit=mat("suit", "#131c21", .52), coat=mat("coat", "#0a3a40", .46, sheen=.15), lining=mat("lining", "#5a2415", .55, sheen=.2),
         bone=mat("bone", "#d9cdb4", .34, coat=.35, edge="#f6efdf"), copper=mat("copper", "#b5623a", .28, metal=1, edge="#f0a878"), boot=mat("boot", "#3a2117", .36, coat=.3),
         ember=glow("ember", "#ff8a1c", 14), sand=glow("sand", "#ffb347", 5))


# ---------------------------------------------------------------- helpers
def ss(a, b, x): t = max(0, min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def circ(k): return [2 * math.pi * i / k for i in range(k)]


def link(o, m, bevel=0, sub=0, solid=0, off=0, m2=None):
    o.data.materials.clear(); o.data.materials.append(M[m])
    if m2: o.data.materials.append(M[m2])
    if o.name not in S.collection.all_objects: S.collection.objects.link(o)
    o.parent = arm
    for p in o.data.polygons: p.use_smooth = True; p.material_index = 0
    if not any(q.type == "ARMATURE" for q in o.modifiers): q = o.modifiers.new("Arm", "ARMATURE"); q.object = arm
    if solid: q = o.modifiers.new("Solid", "SOLIDIFY"); q.thickness = solid; q.offset = off; q.use_even_offset = False; q.material_offset = 1 if m2 else 0
    if bevel: q = o.modifiers.new("Bev", "BEVEL"); q.width = bevel; q.segments = 3; q.limit_method = "ANGLE"; q.angle_limit = math.radians(40)
    if sub: q = o.modifiers.new("Sub", "SUBSURF"); q.levels = 1; q.render_levels = sub
    return o


def weigh(o, f):
    for v in o.data.vertices:
        w = f(v.co) if callable(f) else {f: 1}; t = sum(w.values())
        for k, x in w.items():
            if x > .004: (o.vertex_groups.get(k) or o.vertex_groups.new(name=k)).add([v.index], x / t, "REPLACE")
    return o


def mesh(n, vs, fs):
    d = bpy.data.meshes.new(n); d.from_pydata([tuple(v) for v in vs], [], fs); b = bmesh.new(); b.from_mesh(d); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(d); b.free()
    return bpy.data.objects.new(n, d)


def grid(n, rows, close=False):
    k = len(rows[0]); vs = [p for r in rows for p in r]; fs = []
    for i in range(len(rows) - 1):
        for j in range(k if close else k - 1): a, b = i * k + j, i * k + (j + 1) % k; fs.append((a, b, b + k, a + k))
    return mesh(n, vs, fs)


def tube(n, pts, r, seg=10, close=False):
    """round cord along a path; a closed path wraps its last ring onto the first"""
    P = [V(p) for p in pts]; K = len(P); vs = []; fs = []; u = None
    for i, p in enumerate(P):
        t = ((P[(i + 1) % K] - P[i - 1]) if close else (P[min(i + 1, K - 1)] - P[max(i - 1, 0)])).normalized()
        u = (u - t * u.dot(t)) if u else t.orthogonal(); u.normalize(); w = t.cross(u); q = r(i / max(1, K - 1)) if callable(r) else r
        vs += [p + (u * math.cos(a) + w * math.sin(a)) * q for a in circ(seg)]
    for i in range(K if close else K - 1):
        for j in range(seg): a, b, c, d = i * seg + j, i * seg + (j + 1) % seg, (i + 1) % K * seg + (j + 1) % seg, (i + 1) % K * seg + j; fs.append((a, b, c, d))
    if not close: fs += [tuple(range(seg)), tuple(range((K - 1) * seg, K * seg))]
    return mesh(n, vs, fs)


def shell(n, keep, off, it=0):
    """garment cut from the body itself: same topology and skin weights, pushed out along the normals"""
    o = body.copy(); o.data = body.data.copy(); o.name = n; b = bmesh.new(); b.from_mesh(o.data); b.normal_update(); nr = [(v, v.normal.copy()) for v in b.verts]
    for v, q in nr: v.co += q * off
    bmesh.ops.delete(b, geom=[v for v in b.verts if not keep(v.co)], context="VERTS")
    for _ in range(it): bmesh.ops.smooth_vert(b, verts=[v for v in b.verts if not v.is_boundary], factor=.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    b.to_mesh(o.data); b.free(); return o


def tree(o): b = bmesh.new(); b.from_mesh(o.data); return BVHTree.FromBMesh(b)
def wrap(T, c, u, w, off, k=48, n=3):
    """closed loop that hugs surface T: rays from c in the plane u,w, then smoothed"""
    c, u, w = V(c), V(u), V(w); R = []
    for t in circ(k): h = T.ray_cast(c, u * math.cos(t) + w * math.sin(t)); R.append(h[3] if h[0] else R[-1] if R else .06)
    for _ in range(n): R = [(R[i - 1] + 2 * R[i] + R[(i + 1) % k]) / 4 for i in range(k)]
    return [c + (u * math.cos(t) + w * math.sin(t)) * (r + off) for t, r in zip(circ(k), R)]


# ---------------------------------------------------------------- body + fitted garments
b = bmesh.new(); b.from_mesh(body.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5); b.to_mesh(body.data); b.free()
S.view_layers[0].objects.active = body
if body.data.has_custom_normals: bpy.ops.mesh.customdata_custom_splitnormals_clear()
BC = [v.co.copy() for v in body.data.vertices]
BT = tree(body)
coat = link(shell("Ovren_Coat", lambda c: .955 < c.z < 1.535 and abs(c.x) < .30, .016, 3), "coat", solid=.010, off=1, sub=2); CT = tree(coat)
link(shell("Ovren_Gauntlets", lambda c: .515 < abs(c.x) < .70 and c.z > 1.3, .013, 2), "bone", solid=.010, off=1, sub=2)
link(shell("Ovren_BootShaft", lambda c: .07 < c.z < .47, .012, 6), "boot", solid=.008, off=1, sub=2)
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
def mid(f): P = [c for c in BC if f(c)]; return [sum(p[k] for p in P) / len(P) for k in range(3)]
for g, s in ((1, "l"), (-1, "r")):      # copper bands that hug the limb
    for i, (x, o, b) in enumerate(((.520, .024, "lowerarm"), (.605, .025, "lowerarm"), (.694, .024, "lowerarm"), (.292, .028, "upperarm"))):
        q = mid(lambda c: abs(c.x * g - x) < .02 and c.z > 1.3); link(weigh(tube(f"Ovren_Cuff_{s}{i}", wrap(BT, (x * g, q[1], q[2]), Y, Z, o), .0075, close=True), f"{b}_{s}"), "copper")
    for i, (z, b) in enumerate(((.455, "calf"), (.120, "calf"))):
        q = mid(lambda c: abs(c.z - z) < .02 and c.x * g > 0); link(weigh(tube(f"Ovren_BootBand_{s}{i}", wrap(BT, (q[0], q[1], z), X, Y, .022), .0085, close=True), f"{b}_{s}"), "copper")
    rows = []                           # closed boot over the foot: no toes
    for i in range(17):
        t = i / 16; y = .160 - .335 * t; e = math.sqrt(max(0, 1 - abs(2 * t - 1) ** 5)); hw = (.046 + .013 * ss(.35, .75, t)) * e + .001; h = .020 + (.112 - .062 * ss(.30, .85, t)) * e
        rows.append([V((.114 * g + hw * math.copysign(abs(math.cos(a)) ** .75, math.cos(a)), y, -.006 + h * max(0, .5 + .5 * math.copysign(abs(math.sin(a)) ** .6, math.sin(a))))) for a in circ(20)])
    link(weigh(grid(f"Ovren_BootFoot_{s}", rows, True), lambda c, s=s: {f"foot_{s}": ss(-.09, -.03, c.y) + .001, f"ball_{s}": 1.001 - ss(-.09, -.03, c.y)}), "boot", sub=2)
b = bmesh.new(); b.from_mesh(body.data); bmesh.ops.delete(b, geom=[v for v in b.verts if v.co.z < .085], context="VERTS")
for v in b.verts:                       # the head under the mask is never seen: flatten it so no nose or lips push through
    if v.co.z > 1.57: v.co.y = max(v.co.y, -.052)
b.to_mesh(body.data); b.free(); link(body, "suit", sub=2)
# belt with copper edges, buckle, chest piping
BELT = [(1.082, .020), (1.076, .030), (1.040, .033), (1.004, .034), (.998, .024)]; belt = [wrap(CT, (0, .02, z), X, Y, o, 64, 6) for z, o in BELT]; low = {"pelvis": .6, "spine_01": .4}
link(weigh(grid("Ovren_Belt", belt, True), lambda c: low), "bone", solid=.006, sub=1)
for i, r in enumerate((belt[0], belt[-1])): link(weigh(tube(f"Ovren_BeltEdge_{i}", r, .0055, 8, True), lambda c: low), "copper")
def front(x, z, d): h = CT.ray_cast(V((x, -1, z)), V((0, 1, 0)))[0]; return h + V((0, -d, 0))
by = min(p.y for r in belt for p in r) - .004
link(weigh(tube("Ovren_Buckle", [(.040 * math.cos(t), by, 1.040 + .040 * math.sin(t)) for t in circ(40)], .008, 10, True), lambda c: low), "copper"); link(weigh(tube("Ovren_BuckleCore", [(.022 * math.cos(t), by - .002, 1.040 + .022 * math.sin(t)) for t in circ(32)], .0035, 8, True), lambda c: low), "ember")
def chestw(c): q = ss(1.10, 1.36, c.z); return {"spine_01": max(0, 1 - 2 * q) + .001, "spine_02": 1 - abs(2 * q - 1), "spine_03": max(0, 2 * q - 1)}
for g in (1, -1): link(weigh(tube(f"Ovren_Piping_{'l' if g > 0 else 'r'}", [front(g * (.030 + .055 * (i / 20) ** 1.6), 1.095 + .325 * i / 20, .013) for i in range(21)], .0042, 8), chestw), "copper")

# ---------------------------------------------------------------- mask: smooth bone face, slanted ember eyes, one seam
rows = []
for r in range(25):                     # one smooth plate: rounded brow, tapering to a pointed chin
    t = r / 24; z = 1.798 - .232 * t; w = .079 * min(1, .74 + 1.2 * t) * (1 - .62 * ss(.45, 1, t) ** 1.25); dp = .108 * (1 - .22 * (1 - ss(0, .28, t))) * (1 - .05 * ss(.75, 1, t)); row = []
    for k in range(21): a = math.radians(-78 + 156 * k / 20); row.append(V((w * math.sin(a), .006 - dp * (.62 + .38 * math.cos(a)) + .010, z + .012 * (1 - t) * (math.cos(a) - 1) + .010 * t * (1 - math.cos(a)))))
    rows.append(row)
print("FACE_Y", round(min(c.y for c in BC if 1.58 < c.z < 1.79), 3), "MASK_Y", round(min(p.y for r in rows for p in r), 3))
mask = grid("Ovren_Mask", rows); link(weigh(mask, "Head"), "bone", solid=.007, off=0, sub=2)
link(weigh(tube("Ovren_MaskRim", [r[0] for r in rows] + rows[-1][1:-1] + [r[-1] for r in reversed(rows)] + rows[0][-2:0:-1], .0036, 8, True), "Head"), "copper")
MT = tree(mask)
def on(x, z, d): h = MT.ray_cast(V((x, -1, z)), V((0, 1, 0)))[0]; return (h if h else V((x, -.08, z))) + V((0, -d, 0))
for g, s in ((1, "l"), (-1, "r")):
    rows = []
    for i in range(13):
        t = i / 12; x = g * (.013 + .043 * t); z = 1.688 + .020 * t ** 1.3; h = .0085 * math.sin(math.pi * (.10 + t * .86)) ** .7 * (1 - .35 * t)
        rows.append([on(x, z + h * k, .0065) for k in (-1, -.5, 0, .5, 1)])
    link(weigh(grid(f"Ovren_Eye_{s}", rows), "Head"), "ember", solid=.004)
link(weigh(tube("Ovren_MaskSeam", [on(0, 1.668 - .0055 * i, .0045) for i in range(17)], lambda t: .0024 * (1 - .7 * t), 8), "Head"), "ember")

# ---------------------------------------------------------------- hood: cut from the head, drawn back into a point; cowl below
hood = shell("Ovren_Hood", lambda c: c.z > 1.50 and abs(c.x) < .17, .038, 10); b = bmesh.new(); b.from_mesh(hood.data)
bmesh.ops.delete(b, geom=[v for v in b.verts if v.co.y < -.052 and v.co.z < 1.80], context="VERTS")
for v in b.verts:
    t = ss(1.70, 1.86, v.co.z); k = ss(-.02, .13, v.co.y); v.co.y += .055 * t * k; v.co.z += .045 * t * (.3 + k); v.co.x *= (1 - .30 * t * k) * (1 + .10 * (1 - ss(1.52, 1.62, v.co.z)))
for _ in range(5): bmesh.ops.smooth_vert(b, verts=b.verts[:], factor=.4, use_axis_x=True, use_axis_y=True, use_axis_z=True)
b.to_mesh(hood.data); b.free(); hood.vertex_groups.clear()
for v in hood.data.vertices:           # drawn-back point, after the smoothing so it survives
    t = ss(1.76, 1.87, v.co.z) * ss(.0, .16, v.co.y); v.co.y += .105 * t; v.co.z += .030 * t; v.co.x *= 1 - .45 * t
link(weigh(hood, lambda c: {"Head": ss(1.52, 1.62, c.z) + .01, "spine_03": 1.01 - ss(1.52, 1.62, c.z)}), "coat", solid=.012, off=1, sub=2, m2="lining")
for i, (z, rx, ry, r, tilt) in enumerate(((1.540, .118, .112, .030, .048), (1.505, .158, .135, .032, .054))):
    link(weigh(tube(f"Ovren_Cowl_{i}", [(rx * math.sin(t), .012 - ry * math.cos(t), z - tilt * math.cos(t) + .006 * math.sin(3 * t + i)) for t in circ(48)], r, 14, True), "spine_03"), "coat", sub=1)

# ---------------------------------------------------------------- split coat skirt: seven tapering panels, uneven lengths
def legw(c): q = .62 * ss(0, 1, (1.0 - c.z) / .45); l = ss(-.09, .09, c.x); return {"pelvis": 1 - q, "thigh_l": q * l, "thigh_r": q * (1 - l)}
for i, (a0, a1, zb) in enumerate(((-24, 24, .56), (30, 70, .40), (76, 122, .34), (128, 178, .26), (184, 232, .30), (238, 284, .42), (290, 330, .50))):
    rows = []
    for r in range(15):
        t = r / 14; w = 1 - .52 * ss(.55, 1, t); z = 1.03 + (zb - 1.03) * t; row = []
        for k in range(11):
            u = k / 10; a = math.radians((a0 + a1) / 2 + (u - .5) * (a1 - a0) * w); fl = .026 + .154 * t ** .85 + .010 * math.sin(u * math.pi * 3 + i) * t
            row.append(V(((.150 + fl) * math.sin(a), .022 - (.112 + fl) * math.cos(a), z - .05 * t * (1 - abs(2 * u - 1)))))
        rows.append(row)
    link(weigh(grid(f"Ovren_Panel_{i}", rows), legw), "coat", solid=.009, sub=1, m2="lining")
    link(weigh(tube(f"Ovren_PanelTrim_{i}", [r[0] for r in rows] + rows[-1][1:-1] + [r[-1] for r in reversed(rows)], .0042, 6), legw), "copper")

# ---------------------------------------------------------------- half cape from the left shoulder across the back
rows = []
for r in range(25):
    t = r / 24; row = []
    for k in range(29):
        u = k / 28; a = math.radians(62 + 128 * u); R = .205 + .15 * t ** .9; f = .022 * math.sin(u * 26 + .8) * ss(0, .5, t) + .012 * math.sin(u * 11 + t * 3)
        row.append(V(((R + f) * math.sin(a) * (1 + .10 * t), .035 - (R * .82 + f) * math.cos(a), 1.500 - .045 * abs(math.sin(a)) * (1 - t) - (1.16 - .30 * u) * t)))
    rows.append(row)
def capew(c): q = .45 * ss(0, 1, (1.35 - c.z) / .55); return {"spine_03": 1 - q, "pelvis": q}
link(weigh(grid("Ovren_HalfCape", rows), capew), "coat", solid=.010, sub=2, m2="lining")
link(weigh(tube("Ovren_CapeHem", rows[-1], .006, 8), capew), "copper")
Q = front(.128, 1.425, .020); link(weigh(tube("Ovren_Clasp", [Q + V((.034 * math.cos(t), .012 * math.cos(t), .034 * math.sin(t))) for t in circ(32)], .008, close=True), "spine_03"), "copper")
link(weigh(tube("Ovren_ClaspCore", [Q + V((.014 * math.cos(t), .004 * math.cos(t), .014 * math.sin(t))) for t in circ(24)], .007, close=True), "spine_03"), "ember")

# ---------------------------------------------------------------- right shoulder: four overlapping bone plates
for i, w in enumerate(({"clavicle_r": .8, "upperarm_r": .2}, {"clavicle_r": .5, "upperarm_r": .5}, {"clavicle_r": .25, "upperarm_r": .75}, {"upperarm_r": 1})):
    rows = []; x0 = -.150 - .052 * i; R = .112 - .008 * i
    for r in range(9):
        t = r / 8; row = []
        for k in range(17):
            u = k / 16; a = math.radians(-105 + 210 * u); q = R + .016 * (1 - t); pk = .030 * (1 - abs(2 * u - 1)) ** 1.5 * t
            row.append(V((x0 - .085 * t - pk, .066 + q * math.sin(a), 1.482 + q * math.cos(a) * (1 - .10 * t) - .012 * i)))
        rows.append(row)
    link(weigh(grid(f"Ovren_Plate_{i}", rows), lambda c, w=w: w), "bone", solid=.011, bevel=.003, sub=2)
    link(weigh(tube(f"Ovren_PlateRim_{i}", rows[-1], .0045, 8), lambda c, w=w: w), "copper")

# ---------------------------------------------------------------- broken sundial behind the head
HC, HR = V((0, .175, 1.735)), .285
def hp(a, r): return HC + V((r * math.sin(a), 0, r * math.cos(a)))
g0, g1 = math.radians(52), math.radians(338); arc = [g0 + (g1 - g0) * i / 90 for i in range(91)]      # the gap is the missing slice of the day
for n, r0, r1, m, th in (("Dial", HR - .030, HR, "copper", .016), ("DialInner", HR - .046, HR - .039, "ember", .006)):
    link(weigh(grid(f"Ovren_{n}", [[hp(a, r0), hp(a, r1)] for a in arc]), "spine_03"), m, solid=th, bevel=.003 if m == "copper" else 0)
for i in range(12):
    a = math.radians(i * 30 + 8); big = i % 3 == 0; L0, w = (.095, .085) if big else (.050, .055)
    if g0 < a < g1: link(weigh(mesh(f"Ovren_Ray_{i}", [hp(a - w, HR + .010), hp(a + w, HR + .010), hp(a, HR + .010 + L0)], [(0, 1, 2)]), "spine_03"), "bone" if big else "copper", solid=.014, bevel=.003)
for i, (a, r, s) in enumerate(((2, .300, .024), (16, .318, .030), (33, .305, .021), (44, .335, .014))):      # loose pieces drifting in the gap
    a = math.radians(a); link(weigh(mesh(f"Ovren_Shard_{i}", [hp(a - .05, r - s), hp(a + .07, r - s * .4), hp(a + .03, r + s), hp(a - .06, r + s * .5)], [(0, 1, 2, 3)]), "spine_03"), "copper", solid=.013, bevel=.003)

# ---------------------------------------------------------------- hourglass lantern on the belt
C = V((-.205, -.105, .930)); LW = lambda c: {"pelvis": .75, "thigh_r": .25}
def lathe(n, prof, m, **k): return link(weigh(grid(n, [[C + V((r * math.cos(t), r * math.sin(t), z)) for t in circ(24)] for r, z in prof], True), LW), m, **k)
lathe("Ovren_Glass", [(.001, .050), (.026, .048), (.030, .034), (.022, .014), (.006, 0), (.022, -.014), (.030, -.034), (.026, -.048), (.001, -.050)], "sand", sub=1)
for i, z in enumerate((.055, -.055)): lathe(f"Ovren_Cap_{i}", [(.001, z + .007), (.036, z + .007), (.040, z), (.036, z - .007), (.001, z - .007)], "copper")
for k in range(3): t = 2.1 * k + .5; p = C + V((.036 * math.cos(t), .036 * math.sin(t), 0)); link(weigh(tube(f"Ovren_Post_{k}", [p + V((0, 0, -.052)), p, p + V((0, 0, .052))], .004, 8), LW), "copper")

# ---------------------------------------------------------------- rig, save, turnaround
print("RIG", rg.upgrade(arm, body))
arm["character"] = "Ovren Kael, the Dusk Warden"; arm["source"] = "Quaternius superhero male (CC0) + original costume"
bpy.ops.wm.save_as_mainfile(filepath=OUT); print("SAVED", len([o for o in S.objects if o.type == "MESH"]))
rg.apply(arm, rg.solve(arm, "relax", "relax", legs="stance"))
print("GPU", sh.configure_cycles_gpu(S, 640, 1100, 30, "hero")); print("LOOK", sh.apply_ref_look(S, exposure=.35, bloom=(1.0, .55, .45, 1.2)))
w = bpy.data.worlds.new("st"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.020, .024, .030, 1); S.world = w
RL = bpy.data.objects.new("LightRig", None); S.collection.objects.link(RL)
for p, e, s, c in (((-2.2, -3.4, 3.0), 230, 1.6, (1, .95, .88)), ((2.8, -2.8, 1.2), 70, 2.4, (.75, .88, 1)), ((2.3, 2.0, 2.6), 330, 1.0, (.35, .85, 1)), ((-2.3, 2.0, 2.4), 330, 1.0, (1, .50, .22))):
    l = bpy.data.lights.new("k", "AREA"); l.energy = e; l.size = s; l.color = c; o = bpy.data.objects.new("k", l); o.location = p; o.rotation_euler = (V((0, 0, 1.15)) - V(p)).to_track_quat("-Z", "Y").to_euler(); o.parent = RL; S.collection.objects.link(o)
cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); S.collection.objects.link(cam); S.camera = cam; cd.lens = 100; cd.sensor_fit = "VERTICAL"; cd.sensor_height = 36
T = (0, 0, 1.03)
for n, az, t, d, res in (("front", 0, T, 6.5, (640, 1100)), ("q34", -38, T, 6.5, (640, 1100)), ("side", -90, T, 6.5, (640, 1100)), ("back", 180, T, 6.5, (640, 1100)), ("face", -14, (0, .02, 1.69), 2.25, (1100, 1100))):
    if WANT and n not in WANT: continue
    a = math.radians(az); RL.rotation_euler = (0, 0, a); q = V((math.sin(a) * d, -math.cos(a) * d, .03 * d)); cam.location = V(t) + q; cam.rotation_euler = (-q).to_track_quat("-Z", "Y").to_euler()
    S.render.resolution_x, S.render.resolution_y = res; S.render.filepath = f"{SHEET}/{n}.png"; bpy.ops.render.render(write_still=True); print("VIEW", n)
