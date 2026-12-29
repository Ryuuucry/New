"""character_classic.py - classic blue Darkseid from the CC BY sculpt "Darksied" (Thingiverse 3438672, JoshSTLsharer).
No body geometry is modelled here: the sculpt is cleaned, coloured, skinned and moved onto the locked rig.
1  blender -b --python scripts/character_classic.py -- prep SCULPT_DIR WORK          parts -> hero scale and facing, right side mirrored from the left, cape dropped
2  python3 scripts/character_classic_regions.py WORK                                 colour borders along the sculpt's own grooves
3  blender -b archive_new52/hero_char.blend --python scripts/character_classic.py -- build WORK OUT.blend [OUT.glb]     rig, skin, paint"""
import bpy, bmesh, sys, os, math, numpy as np
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); A = sys.argv[sys.argv.index("--") + 1:]; MODE = A[0]
if MODE == "prep":
    T, W = os.path.abspath(A[1]), os.path.abspath(A[2]); os.makedirs(W, exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True); D = {}
    M = Matrix.Scale(.0068, 4) @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Translation((-102.7, -83, -44))
    for n, t in (("head", 148000), ("body", 80000), ("left_arm", 22000), ("left_hand", 24000), ("legs", 76000), ("right_boot", 24000)):
        bpy.ops.wm.stl_import(filepath=f"{T}/{n}.stl"); o = bpy.context.object; o.name = n; m = o.data; m.transform(M); f = len(m.polygons)
        if f > t * 1.05: d = o.modifiers.new("D", "DECIMATE"); d.ratio = t / f; bpy.ops.object.modifier_apply(modifier="D"); m = o.data
        if n == "legs":      # clean edge loops where the tall boots end (the sculpt has none there)
            bm = bmesh.new(); bm.from_mesh(m)
            for z in (.822, .816, .782, .776): bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=(0, 0, z), plane_no=(0, 0, 1))
            bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.to_mesh(m); bm.free()
        c = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", c); q = np.empty(len(m.loops), np.int32); m.loops.foreach_get("vertex_index", q); D["co_" + n] = c.reshape(-1, 3); D["f_" + n] = q.reshape(-1, 3); print("PREP", n, f, "->", len(q) // 3)
    np.savez(f"{W}/geo.npz", **D); sys.exit()

import rig_and_anim as rg
W = os.path.abspath(A[1]); G = np.load(f"{W}/geo.npz"); R = np.load(f"{W}/regions.npz"); S = bpy.context.scene; vl = bpy.context.view_layer
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); col = bpy.data.collections["Hero_Darkseid"]; old = bpy.data.objects["Darkseid_Body"]; K, Z0 = 1.16, .034
for b in arm.pose.bones: b.matrix_basis.identity()
vl.update(); L = lambda p: (np.asarray(p, float) - (0, 0, Z0)) / K; ss = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)); U = lambda v: np.asarray(v, float) / np.linalg.norm(v)
# ---------------------------------------------------------------- joints measured on the sculpt (metres, left side)
sh, el, wr = np.array((.285, .075, 1.714)), np.array((.375, .135, 1.468)), np.array((.545, -.085, 1.285)); hip, kn, an = np.array((.130, .0, 1.150)), np.array((.195, -.005, .640)), np.array((.222, .108, .130))
LU, LF, LT, LC = (np.linalg.norm(b - a) for a, b in ((sh, el), (el, wr), (hip, kn), (kn, an)))
sole = G["co_right_boot"]; sole = sole[sole[:, 2] < .03][:, :2] * (-1, 1); c = sole - sole.mean(0); ax = np.linalg.eigh(c.T @ c)[1][:, 1]; ax = ax * -np.sign(ax[1]); toe = np.array((ax[0], ax[1], 0)); print("TOE_OUT", round(math.degrees(math.atan2(toe[0], -toe[1])), 1))
def frame(d, h): y = U(d); z = np.asarray(h, float) - y * np.dot(h, y); z = U(z); return np.stack([np.cross(y, z), y, z], 1)
def rigid(Fs, Fr, ps, pr): M = np.eye(4); M[:3, :3] = Fr @ Fs.T; M[:3, 3] = pr - M[:3, :3] @ ps; return M      # sculpt pose -> T-pose rest
# X2: 8 deg elbow pre-bend in the rest pose, IK needs to know which way to fold
h = np.cross(el - sh, wr - el); X, X2, DN, FW = (1, 0, 0), (.9903, -.1392, 0), (0, 0, -1), np.array((0, -1, 0)); r_sh = sh.copy(); r_el = r_sh + np.array((LU, 0, 0)); r_wr = r_el + np.array(X2) * LF; r_an = np.array((.133, .102, .135)); r_kn = r_an + U((0, -.060, .528)) * LC; r_hip = r_kn + np.array((0, 0, LT)); fw2 = U(FW + toe)
TL = {"upperarm": rigid(frame(el - sh, h), frame(X, DN), sh, r_sh), "lowerarm": rigid(frame(wr - el, h), frame(X2, DN), el, r_el), "thigh": rigid(frame(kn - hip, fw2), frame(DN, FW), hip, r_hip), "calf": rigid(frame(an - kn, fw2), frame(r_an - r_kn, FW), kn, r_kn), "foot": rigid(frame((0, 0, 1), toe), frame((0, 0, 1), FW), an, r_an)}
TL["ball"] = TL["foot"]; TL["upperarm_swing"] = np.eye(4); q_ = np.array(V(U(el - sh)).rotation_difference(V(X)).to_matrix()); TL["upperarm_swing"][:3, :3] = q_; TL["upperarm_swing"][:3, 3] = r_sh - q_ @ sh; q_ = np.array(V(U(el - sh)).rotation_difference(V(X)).slerp(Matrix.Identity(3).to_quaternion(), .5).to_matrix()); TL["upperarm_half"] = np.eye(4); TL["upperarm_half"][:3, :3] = q_; TL["upperarm_half"][:3, 3] = r_sh - q_ @ sh; MIR = np.diag((-1, 1, 1, 1)).astype(float); TR = {k: MIR @ m @ MIR for k, m in TL.items()}
def unpose(co, w):      # exact inverse skinning: posing the rig back into the sculpt pose returns the sculpt
    B = np.zeros((len(co), 4, 4)); t = np.zeros(len(co))
    for n, x in w.items(): B += x[:, None, None] * np.linalg.inv((TL if n.endswith("_l") else TR).get(n[:-2], np.eye(4)) if n[-2:] in ("_l", "_r") else np.eye(4)); t += x
    B /= t[:, None, None]; return np.einsum("nij,nj->ni", np.linalg.inv(B), np.c_[co, np.ones(len(co))])[:, :3]
# ---------------------------------------------------------------- skeleton: same bones, controls and limits, new lengths
bpy.ops.object.select_all(action="DESELECT"); vl.objects.active = arm; HS = .68; CUT = .93; a0 = {b.name: (np.array(b.head_local), np.array(b.tail_local)) for b in arm.data.bones}; bpy.ops.object.mode_set(mode="EDIT"); eb = arm.data.edit_bones; hand0 = a0["hand_l"][0]; hand1 = L(r_wr)
for s, g in (("l", 1), ("r", -1)):
    m = lambda p: V((p[0] * g, p[1], p[2])); J = {k: L(v) for k, v in dict(sh=r_sh, el=r_el, wr=r_wr, hip=r_hip, kn=r_kn, an=r_an).items()}
    for n, q, t in (("clavicle", None, J["sh"]), ("upperarm", J["sh"], J["el"]), ("lowerarm", J["el"], J["wr"]), ("thigh", J["hip"], J["kn"]), ("calf", J["kn"], J["an"])):
        b = eb[f"{n}_{s}"]
        if q is not None: b.head = m(q)
        b.tail = m(t)
    for n in [b.name for b in eb if b.name.endswith("_" + s) and (b.name.startswith(rg.FING) or b.name.startswith(("thumb", "hand")))]:
        ro = eb[n].roll
        for end, p in zip(("head", "tail"), a0[n]): q = (p - (hand0[0] * g, hand0[1], hand0[2])) * HS + (hand1[0] * g, hand1[1], hand1[2]); setattr(eb[n], end, V(q))
        eb[n].roll = ro
    for n in ("upperarm", "lowerarm", "hand"): eb[f"{n}_{s}"].align_roll(V((0, -1, 0)))
for s, hn in [(s, hn) for s in "lr" for hn in ("upperarm_swing_", "upperarm_half_")]:      # shoulder helpers: follow where the upper arm points (fully / half way) but not its twist, so the deltoid stays in the armhole
    b = eb.new(hn + s); u_ = eb["upperarm_" + s]; b.head, b.tail, b.roll, b.parent, b.use_connect, b.use_deform = u_.head, u_.tail, u_.roll, u_.parent, False, True
for n, p, q in (("neck_01", (0, .060, 1.800), (0, .035, 1.885)), ("Head", (0, .035, 1.885), (0, .035, 1.985))): eb[n].head, eb[n].tail = V(L(p)), V(L(q))
bpy.ops.object.mode_set(mode="OBJECT"); arm["fit_v3"] = 1
for s, hn in [(s, hn) for s in "lr" for hn in ("upperarm_swing_", "upperarm_half_")]: k_ = arm.pose.bones[hn + s].constraints.new("DAMPED_TRACK"); k_.influence = .5 if "half" in hn else 1.; k_.name = "Swing"; k_.target = arm; k_.subtarget = "lowerarm_" + s; k_.track_axis = "TRACK_Y"
# ---------------------------------------------------------------- material: painted vertex colour + procedural stone / cloth detail on a rest-pose coordinate
STONE, BLUE, HELM, TRIM, BOOT, SOLE, NECK = (.150, .160, .155), (.013, .066, .150), (.012, .058, .135), (.27, .35, .47), (.012, .058, .130), (.018, .022, .030), (.045, .045, .048)
FACE = (.151, .161, .156); PROP = {FACE: (0, .70, .55), STONE: (0, .72, 1), BLUE: (0, .62, 0), HELM: (.55, .36, 0), TRIM: (.55, .38, 0), BOOT: (.10, .46, 0), SOLE: (0, .7, 0), NECK: (0, .8, .6)}      # metal, roughness, stone mask
mt = bpy.data.materials.new("Mat_Darkseid_Classic"); mt.use_nodes = True; N, LK = mt.node_tree.nodes, mt.node_tree.links.new; bs = N["Principled BSDF"]
def nd(t, **k):
    n = N.new(t)
    for a, v in k.items(): n.inputs[a].default_value = v if not isinstance(v, bpy.types.NodeSocket) else n.inputs[a].default_value; isinstance(v, bpy.types.NodeSocket) and LK(v, n.inputs[a])
    return n
def mth(op, a, b=0., c=None):
    n = N.new("ShaderNodeMath"); n.operation = op
    for i, v in enumerate((a, b) if c is None else (a, b, c)): LK(v, n.inputs[i]) if isinstance(v, bpy.types.NodeSocket) else setattr(n.inputs[i], "default_value", v)
    return n.outputs[0]
def att(n): a = N.new("ShaderNodeAttribute"); a.attribute_name = n; return a
def mixc(f, a, b, mode="MIX"):
    n = N.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = mode
    for i, v in ((0, f), (6, a), (7, b)): LK(v, n.inputs[i]) if isinstance(v, bpy.types.NodeSocket) else setattr(n.inputs[i], "default_value", v if i == 0 else (*v, 1))
    return n.outputs[2]
rc = att("rest_co").outputs["Vector"]; pr = N.new("ShaderNodeSeparateXYZ"); LK(att("props").outputs["Vector"], pr.inputs[0]); metal, rough, stone = pr.outputs; cav = att("cav").outputs["Fac"]
n1 = nd("ShaderNodeTexNoise", Vector=rc, Scale=9., Detail=8., Roughness=.62).outputs[0]; n2 = nd("ShaderNodeTexNoise", Vector=rc, Scale=60., Detail=6., Roughness=.7).outputs[0]; warp = nd("ShaderNodeTexNoise", Vector=rc, Scale=14., Detail=3.); wv = N.new("ShaderNodeVectorMath"); wv.operation = "MULTIPLY_ADD"; LK(warp.outputs[1], wv.inputs[0]); wv.inputs[1].default_value = (.05,) * 3; LK(rc, wv.inputs[2])
vo = N.new("ShaderNodeTexVoronoi"); vo.feature = "DISTANCE_TO_EDGE"; vo.inputs["Scale"].default_value = 17; LK(wv.outputs[0], vo.inputs["Vector"]); crack = mth("SUBTRACT", 1., mth("MINIMUM", mth("DIVIDE", vo.outputs[0], .022), 1.)); crack = mth("MULTIPLY", crack, mth("MULTIPLY", stone, mth("GREATER_THAN", n1, .53)))
base = mixc(mth("MULTIPLY", mth("SUBTRACT", n1, .30), 1.0), mixc(1., att("Col").outputs["Color"], (.62, .58, .55), "MULTIPLY"), mixc(1., att("Col").outputs["Color"], (1.18, 1.18, 1.16), "MULTIPLY"))
dark = mth("MULTIPLY", mth("MAXIMUM", mth("MULTIPLY", cav, -1.), 0.), .85); lite = mth("MULTIPLY", mth("MAXIMUM", cav, 0.), mth("SUBTRACT", .55, mth("MULTIPLY", stone, .25))); base = mixc(dark, base, mixc(stone, (.006, .012, .022), (.040, .030, .024))); base = mixc(lite, base, mixc(stone, (.05, .13, .24), (.26, .265, .25))); base = mixc(mth("MULTIPLY", crack, .55), base, (.030, .024, .020)); LK(base, bs.inputs["Base Color"])
LK(metal, bs.inputs["Metallic"]); LK(mth("ADD", rough, mth("MULTIPLY", mth("SUBTRACT", n2, .5), .35)), bs.inputs["Roughness"]); hgt = mth("SUBTRACT", mth("MULTIPLY", n2, mth("ADD", .25, mth("MULTIPLY", stone, .75))), mth("MULTIPLY", crack, .9)); bp = nd("ShaderNodeBump", Strength=.35, Distance=.004); LK(hgt, bp.inputs["Height"]); LK(bp.outputs[0], bs.inputs["Normal"])
def add(name, co, f, w, color, mirror=False, tint=None):
    """co in sculpt pose (left side); w = {bone: weight array}; returns the rigged object in T-pose rest"""
    if mirror: co = co * (-1, 1, 1); f = f[:, ::-1]; w = {(n[:-2] + "_r" if n.endswith("_l") else n): x for n, x in w.items()}
    # cavity / edge mask from the sculpt itself
    e = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); e = np.vstack([e, e[:, ::-1]]); fn = np.cross(co[f[:, 1]] - co[f[:, 0]], co[f[:, 2]] - co[f[:, 0]]); vn = np.zeros_like(co, float); [np.add.at(vn, f[:, i], fn) for i in range(3)]; vn /= np.linalg.norm(vn, axis=1)[:, None] + 1e-12
    dg = np.bincount(e[:, 0], minlength=len(co))[:, None].clip(1); avg = lambda x: np.stack([np.bincount(e[:, 0], x[e[:, 1], i], len(co)) for i in range(x.shape[1])], 1) / dg; s = co.astype(float)
    for _ in range(12): s = avg(s)
    cv = ((co - s) * vn).sum(1); cv = np.clip(cv / .0032, -1, 1)[:, None]; cv = avg(avg(cv))[:, 0]
    r = unpose(co, w); me = bpy.data.meshes.new(name); me.from_pydata(L(r).tolist(), [], f.tolist()); me.shade_smooth(); me.materials.append(mt); rgb = np.ones((len(co), 4), np.float32); prp = np.zeros((len(co), 3), np.float32)
    for q, m in color: rgb[m, :3] = q; prp[m] = PROP[q]
    if tint is not None: rgb[:, :3] *= tint[:, None]
    for _ in range(1): rgb[:, :3] = .5 * rgb[:, :3] + .5 * avg(rgb[:, :3]); prp = (.5 * prp + .5 * avg(prp)).astype(np.float32)
    for n, t, k, d in (("Col", None, "color", rgb), ("props", "FLOAT_VECTOR", "vector", prp), ("rest_co", "FLOAT_VECTOR", "vector", r.astype(np.float32)), ("cav", "FLOAT", "value", cv.astype(np.float32))): (me.color_attributes.new(n, "FLOAT_COLOR", "POINT") if t is None else me.attributes.new(n, t, "POINT")).data.foreach_set(k, d.ravel())
    o = bpy.data.objects.new(name, me); col.objects.link(o); o.parent = arm; md = o.modifiers.new("Armature", "ARMATURE"); md.object = arm
    for n, x in w.items():
        g = o.vertex_groups.new(name=n); q = np.round(x, 3); idx = np.where(q > .004)[0]
        for v in np.unique(q[idx]): g.add(idx[q[idx] == v].tolist(), float(v), "REPLACE")
    return o
one = lambda n: np.ones(n); every = lambda c: np.ones(len(c), bool); lrs = lambda x: ss(x, -.04, .04)
KEEP = {"Darkseid_Eyes": None}; handsrc = old
# ---------------------------------------------------------------- head, torso
c, f, r = G["co_head"], G["f_head"], R["head"]; sock = 1 - .72 * np.maximum(*[(1 - ss(np.hypot((c[:, 0] - x) / .034, (c[:, 2] - z_) / .0185), .40, 1.)) * (c[:, 1] < -.05) * (r == 1) for x, z_ in ((-.037, 1.9665), (.040, 1.9665))])      # shadowed eye sockets
add("Darkseid_Head", c, f, {"Head": one(len(c))}, [(HELM, r == 0), (FACE, r == 1), (TRIM, r == 2)], tint=sock); headT = BVHTree.FromPolygons(c.tolist(), f.tolist())
c, f, r = R["co_body"], G["f_body"], R["body"]; z = c[:, 2]; n3, n2_, n1_ = ss(z, 1.50, 1.62), ss(z, 1.40, 1.49), ss(z, 1.33, 1.41); nk = ss(z, 1.835, 1.90) * (1 - ss(np.hypot(c[:, 0], c[:, 1] - .06), .10, .16)); n1_ = np.where(r == 1, 0, n1_); cl = ss(np.abs(c[:, 0]), .13, .27) * ss(z, 1.62, 1.72) * .45 * (1 - nk)
w = {"pelvis": 1 - n1_, "spine_01": n1_ * (1 - n2_), "spine_02": n1_ * n2_ * (1 - n3), "spine_03": n1_ * n2_ * n3 * (1 - nk - cl).clip(0), "neck_01": n1_ * n2_ * n3 * nk, "clavicle_l": n1_ * n2_ * n3 * cl * (c[:, 0] > 0), "clavicle_r": n1_ * n2_ * n3 * cl * (c[:, 0] < 0)}
neck = (z > 1.83) & (np.hypot(c[:, 0], c[:, 1] - .045) < .088) & (c[:, 1] < .05); add("Darkseid_Torso", c, f, w, [(BLUE, every(c)), (NECK, neck), (TRIM, r == 1)])
# ---------------------------------------------------------------- arms and gauntlets: the right side is the left one mirrored (the sculpt's right hand is fused to the cape)
c, f = R["co_left_arm"], G["f_left_arm"]; t = (c - el) @ U(U(el - sh) + U(wr - el)); lo = ss(t, -.055, .055); cl = .92 * (1 - ss(c[:, 0], .245, .335)) * ss(c[:, 2], 1.57, 1.68); cl = np.maximum(cl, .96 * (1 - ss((c - sh) @ U(el - sh), -.125, .035))); tw = ss((c - sh) @ U(el - sh), .03, .20); ar_ = (1 - lo) * (1 - cl) ** 2; w = {"upperarm_l": ar_ * tw, "upperarm_swing_l": ar_ * (1 - tw), "upperarm_half_l": (1 - lo) * 2 * cl * (1 - cl), "clavicle_l": (1 - lo) * cl ** 2, "lowerarm_l": lo}
e_ = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); e_ = np.vstack([e_, e_[:, ::-1]]); dg = np.bincount(e_[:, 0], minlength=len(c))
for _ in range(50): w = {k: .5 * x + .5 * np.bincount(e_[:, 0], x[e_[:, 1]], len(c)) / dg for k, x in w.items()}      # soft skin around the shoulder and elbow
for m, s in ((False, "l"), (True, "r")): add(f"Darkseid_Arm_{s}", c, f, w, [(STONE, every(c))], m)
c, f = G["co_left_hand"], G["f_left_hand"]; fa = U(wr - el)
bm = bmesh.new(); vs = [bm.verts.new(q) for q in c.tolist()]; [bm.faces.new([vs[i] for i in q]) for q in f.tolist()]; bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=V(el + fa * LF * CUT), plane_no=V(fa), clear_outer=True); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.verts.index_update(); c = np.array([v.co for v in bm.verts]); f = np.array([[v.index for v in q.verts] for q in bm.faces]); bm.free()
u = (c - el) @ U(wr - el) / LF; band = (u < .33) | (u > .83)
for m, s in ((False, "l"), (True, "r")): add(f"Darkseid_Vambrace_{s}", c, f, {"lowerarm_l": one(len(c))}, [(HELM, every(c))], m)
# ---------------------------------------------------------------- legs: skirt, bare thigh, tall boots painted and raised 1 cm on the sculpt's own legs
c, f, r = G["co_legs"].astype(float), G["f_legs"], R["legs"]; z = c[:, 2]; ed = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); ed = np.vstack([ed, ed[:, ::-1]]); dg = np.bincount(ed[:, 0], minlength=len(c)); bare = r == 0
for _ in range(3): bare = bare & ~((np.bincount(ed[:, 0], ~bare[ed[:, 1]], len(c)) > 0) & (z > .85))
boot = bare & (z < .8195); fn = np.cross(c[f[:, 1]] - c[f[:, 0]], c[f[:, 2]] - c[f[:, 0]]); vn = np.zeros_like(c); [np.add.at(vn, f[:, i], fn) for i in range(3)]; vn /= np.linalg.norm(vn, axis=1)[:, None] + 1e-12
sm = vn.copy(); 
for _ in range(25): sm = np.stack([np.bincount(ed[:, 0], sm[ed[:, 1], i], len(c)) for i in range(3)], 1) / dg[:, None]
sm[:, 2] = 0; sm /= np.linalg.norm(sm, axis=1)[:, None] + 1e-9; fade = ss(z, .40, .50); kp = np.hypot((np.abs(c[:, 0]) - .200) / .060, (z - .655) / .062); pad = (1 - ss(kp, .82, 1.)) * (vn[:, 1] < -.15); off = bare * (1 - ss(z, .8155, .8225)) * fade * (.008 + .005 * ss(z, .7755, .7825) + .011 * pad); c = c + sm * off[:, None]
al = np.where(c[:, 0] > 0, 1, -1); q = c * np.stack([al, one(len(c)), one(len(c))], 1); t = (q - kn) @ U(U(kn - hip) + U(an - kn)); lo = ss(t, -.075, .075); sd = lrs(c[:, 0]); th = np.where(bare, ss(-z, -1.17, -1.02), .62 * ss(-z, -1.14, -.90)); 
for _ in range(60): th = .5 * th + .5 * np.bincount(ed[:, 0], th[ed[:, 1]], len(c)) / dg
w = {"pelvis": 1 - th}
for s, x in (("l", sd), ("r", 1 - sd)): w["thigh_" + s] = th * x * (1 - lo * bare); w["calf_" + s] = th * x * lo * bare
add("Darkseid_Legs", c, f, w, [(BLUE, every(c)), (STONE, bare), (BOOT, boot)])
c, f = G["co_right_boot"] * (-1, 1, 1), G["f_right_boot"][:, ::-1]; z = c[:, 2]; ft = 1 - ss(z, .11, .20); tl = ss((c - an) @ toe, .17, .24) * ft; w = {"calf_l": 1 - ft, "foot_l": ft - tl, "ball_l": tl}
for m, s in ((False, "l"), (True, "r")): add(f"Darkseid_Boot_{s}", c, f, w, [(BOOT, every(c)), (SOLE, z < .034)], m)
# ---------------------------------------------------------------- hands with working fingers: ours, scaled into the sculpt's cuffs
bpy.ops.object.select_all(action="DESELECT"); hd = old.copy(); hd.data = old.data.copy(); col.objects.link(hd); hd.name = "Darkseid_Hands"; me = hd.data; gn = {g.index: g.name for g in hd.vertex_groups}; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[v for v in bm.verts if abs(v.co.x) < hand0[0] - .15], context="VERTS"); bm.to_mesh(me); bm.free()
co = np.array([v.co for v in me.vertices]); g = np.sign(co[:, 0]); co[:, 0] *= g; co = co - hand0; k = 1 - .38 * (1 - ss(co[:, 0], -.07, .025)); co[:, 1:] *= k[:, None]; co = co * HS + hand1; co[:, 0] *= g; me.vertices.foreach_set("co", co.ravel()); me.materials.clear(); me.materials.append(mt); [setattr(p, "material_index", 0) for p in me.polygons]; me.shade_smooth()
for k in list(me.color_attributes): me.color_attributes.remove(k)
n = len(co); D = me.attributes
for nm, t, k, d in (("Col", "FLOAT_COLOR", "color", np.tile((*STONE, 1), (n, 1))), ("props", "FLOAT_VECTOR", "vector", np.tile(PROP[STONE], (n, 1))), ("rest_co", "FLOAT_VECTOR", "vector", co * K), ("cav", "FLOAT", "value", np.zeros(n))):
    if nm in D: D.remove(D[nm])
    D.new(nm, t, "POINT").data.foreach_set(k, d.astype(np.float32).ravel())
# ---------------------------------------------------------------- eyes: thin glowing lids laid on the sculpted eyeballs
ey = bpy.data.objects["Darkseid_Eyes"]; EM = ey.data.materials[0]; P = [[(-.0510, 1.9655), (-.0440, 1.9692), (-.0340, 1.9676), (-.0215, 1.9622), (-.0300, 1.9606), (-.0440, 1.9610)], [(.0220, 1.9612), (.0400, 1.9672), (.0570, 1.9712), (.0572, 1.9660), (.0490, 1.9592), (.0400, 1.9570), (.0290, 1.9588)]]; vv, ff = [], []
for q in P:
    q = np.array(q); m = q.mean(0); q = m + (q - m) * (.93, .80); n_ = len(q); ring = np.array([.5 * ((2 * q[i]) + (q[(i + 1) % n_] - q[i - 1]) * t + (2 * q[i - 1] - 5 * q[i] + 4 * q[(i + 1) % n_] - q[(i + 2) % n_]) * t * t + (-q[i - 1] + 3 * q[i] - 3 * q[(i + 1) % n_] + q[(i + 2) % n_]) * t ** 3) for i in range(n_) for t in np.linspace(0, 1, 9)[:-1]]); b0 = len(vv); nr = len(ring)
    for k in np.linspace(1, .001, 7):
        for x, z_ in m + (ring - m) * k: hit = headT.ray_cast(V((x, -1, z_)), V((0, 1, 0)))[0]; vv.append((x, hit.y - .0005, z_))
    ff += [(b0 + k * nr + i, b0 + k * nr + (i + 1) % nr, b0 + (k + 1) * nr + (i + 1) % nr, b0 + (k + 1) * nr + i) for k in range(6) for i in range(nr)]
me = bpy.data.meshes.new("Darkseid_Eyes"); me.from_pydata(L(vv).tolist(), [], ff); me.materials.append(EM); me.shade_smooth(); bmx = bmesh.new(); bmx.from_mesh(me); bmesh.ops.recalc_face_normals(bmx, faces=bmx.faces[:]); bmx.to_mesh(me); bmx.free(); ey.vertex_groups.clear(); ey.data = me; ey.vertex_groups.new(name="Head").add(range(len(vv)), 1, "REPLACE")
NEW = {"Darkseid_" + x for x in ("Head", "Torso", "Arm_l", "Arm_r", "Vambrace_l", "Vambrace_r", "Legs", "Boot_l", "Boot_r", "Hands", "Eyes")}
for o in [o for o in bpy.data.objects if o.type == "MESH"]:      # everything of the previous costume goes (new parts may carry a .001 suffix until then)
    if o.data.materials and (mt.name in [m.name for m in o.data.materials if m] or o == ey): continue
    bpy.data.objects.remove(o)
for o in [o for o in bpy.data.objects if o.type == "MESH"]: o.name = o.name.split(".")[0]; o.data.name = o.name
assert {o.name for o in bpy.data.objects if o.type == "MESH"} == NEW, {o.name for o in bpy.data.objects if o.type == "MESH"} ^ NEW
for x in "lr":      # irons out skinning folds at shoulder and elbow in extreme poses, leaves the rest shape alone
    md = bpy.data.objects["Darkseid_Arm_" + x].modifiers.new("FoldSmooth", "CORRECTIVE_SMOOTH"); md.factor = .5; md.iterations = 40; md.smooth_type = "LENGTH_WEIGHTED"; md.rest_source = "ORCO"
print("RIG", rg.upgrade(arm, bpy.data.objects["Darkseid_Hands"])); arm["hero_look"] = "classic_blue"; bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A[2]), compress=True); print("CLASSIC_OK polys", sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH"))
if len(A) > 3:      # GLB: painted colours travel as vertex colours
    LK(att("Col").outputs["Color"], bs.inputs["Base Color"]); q = N.new("ShaderNodeVertexColor"); q.layer_name = "Col"; LK(q.outputs[0], bs.inputs["Base Color"]); [bs.inputs[k].links and mt.node_tree.links.remove(bs.inputs[k].links[0]) for k in ("Metallic", "Roughness", "Normal")]; bs.inputs["Metallic"].default_value = 0; bs.inputs["Roughness"].default_value = .55
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(A[3]), export_format="GLB", export_apply=False, export_animations=False); print("GLB_OK")
