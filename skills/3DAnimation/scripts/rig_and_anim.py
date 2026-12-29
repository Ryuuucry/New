"""rig_and_anim.py - reusable rig + animation system for the locked hero (65-bone humanoid, any <side>-suffixed UE-style skeleton).

  blender -b hero.blend --python rig_and_anim.py -- upgrade OUT.blend [OUT.glb]     add IK / poles / limits / twist bones, clean weights
  blender -b hero.blend --python rig_and_anim.py -- verify                            numeric joint audit of every library pose

Axes (rest = T-pose, facing -Y, palms down): local X is the hinge of every elbow / knee / finger and +X always FLEXES, on both sides.
Arms : IK (lowerarm -> CTRL_hand_*, pole CTRL_elbow_*), elbow locked to 1 axis, 2..145 deg.   Legs: IK (calf -> CTRL_foot_*, pole CTRL_knee_*).
Hands: Euler ZXY on the hand bone = (deviation X, forearm pronation Y, wrist flex Z). Three twist bones spread Y along the forearm, so a palm-up
       hand rolls the whole forearm like radius/ulna instead of wringing the wrist.
Animate with: st = solve(rig, "fist", "stance", yaw=5); act(rig, f0, f1, [(0, a), (.6, b)]) -> anticipation + overshoot + settle, bezier only."""
import bpy, math, sys
from mathutils import Vector as V, Matrix, Euler
D2R = math.radians; SIDES = ("l", "r")
FING = ("index", "middle", "ring", "pinky")
# local-space limits in degrees: (min, max) per axis
LIM = {"clavicle": ((-18, 28), (-12, 12), (-28, 28)), "upperarm": ((-60, 135), (-95, 95), (-100, 100)), "lowerarm": ((0, 145), (0, 0), (0, 0)),
       "spine_01": ((-12, 22), (-16, 16), (-10, 10)), "spine_02": ((-14, 24), (-18, 18), (-12, 12)), "spine_03": ((-14, 20), (-16, 16), (-12, 12)),
       "neck_01": ((-22, 26), (-32, 32), (-16, 16)), "Head": ((-26, 28), (-42, 42), (-18, 18)),
       "thigh": ((-110, 35), (-40, 40), (-45, 45)), "calf": ((0, 140), (0, 0), (0, 0)), "ball": ((-35, 30), (0, 0), (0, 0))}
HAND = {"l": ((-20, 20), (-165, 25), (-62, 58)), "r": ((-20, 20), (-25, 165), (-58, 62))}          # X deviation, Y pronation, Z flex
FL = {"01": ((-12, 92), (-6, 6), (-14, 14)), "02": ((0, 108), (0, 0), (0, 0)), "03": ((0, 82), (0, 0), (0, 0))}
TH = {"01": ((-52, 20), (-25, 25), (-30, 30)), "02": ((-20, 58), (0, 0), (-55, 55)), "03": ((-24, 75), (0, 0), (-45, 45))}
clamp = lambda x, a, b: max(a, min(b, x))


# ------------------------------------------------------------------------------------------------ build
def _limit(pb, lim, order="AUTO"):
    c = pb.constraints.get("LimitRot") or pb.constraints.new("LIMIT_ROTATION"); c.name = "LimitRot"; c.owner_space = "LOCAL"; c.euler_order = order
    for ax, (a, b) in zip("xyz", lim): setattr(c, f"use_limit_{ax}", True); setattr(c, f"min_{ax}", D2R(a)); setattr(c, f"max_{ax}", D2R(b))
    c.use_transform_limit = True


def fit_joints(arm, body):
    """Move every arm / hand joint to where the MESH bends: the weight cross-over of parent and child. (v1/v2 bones were 15 % shorter than the
    arm mesh - wrist 95 mm, knuckles 90-120 mm inside it - so hands folded in the wrong place whatever the pose.) Returns {bone: shift in mm}."""
    if arm.get("fit_v3"): return "already fitted"
    N = {g.index: g.name for g in body.vertex_groups}; W = [{N[g.group]: g.weight for g in v.groups} for v in body.data.vertices]; C = [v.co.copy() for v in body.data.vertices]; T = {}; out = {}
    chain = ["upperarm", "lowerarm", "hand"] + [f"{f}_{k}" for f in FING + ("thumb",) for k in ("01", "02", "03", "04_leaf")]
    for n in chain:
        acc = V(); t = 0
        for s in SIDES:                                       # both sides averaged -> perfectly mirrored skeleton
            b = arm.data.bones[f"{n}_{s}"]; p = b.parent.name
            for w, c in zip(W, C):
                m = min(w.get(p, 0), w.get(b.name, 0))
                if m > .12: acc += V((abs(c.x), c.y, c.z)) * m; t += m
        q = acc / t
        if n in ("upperarm", "lowerarm", "hand"):             # big joints: centre of the limb's cross-section
            sl = [c for c in C if abs(abs(c.x) - q.x) < .035 and c.z > 1.3]; q.y = (min(c.y for c in sl) + max(c.y for c in sl)) / 2; q.z = 1.448
            if n == "upperarm": q.x -= .012
        T[n] = q
    tip = {f: max((abs(c.x), c) for c, w in zip(C, W) if w.get(f"{f}_04_leaf_l", 0) > .5)[1] for f in FING + ("thumb",)}
    for s in SIDES:
        g = 1 if s == "l" else -1; m = lambda v: V((abs(v.x) * g, v.y, v.z)); eb = arm.data.edit_bones
        for n in chain: out[n] = round((m(T[n]) - eb[f"{n}_{s}"].head).length * 1000)
        for n in chain: eb[f"{n}_{s}"].head = m(T[n])
        eb[f"upperarm_{s}"].tail = m(T["lowerarm"]); eb[f"lowerarm_{s}"].tail = m(T["hand"]); eb[f"hand_{s}"].tail = m(T["hand"]) + V((.06 * g, 0, 0)); eb[f"clavicle_{s}"].tail = m(T["upperarm"])
        for n in ("upperarm", "lowerarm", "hand"): eb[f"{n}_{s}"].align_roll(V((0, -1, 0)))
        for f in FING + ("thumb",):
            z = eb[f"{f}_01_{s}"].z_axis.copy()
            for a, b in (("01", "02"), ("02", "03"), ("03", "04_leaf")): eb[f"{f}_{a}_{s}"].tail = m(T[f"{f}_{b}"])
            eb[f"{f}_04_leaf_{s}"].tail = m(tip[f])
            for a in ("01", "02", "03"): eb[f"{f}_{a}_{s}"].align_roll(z)
    arm["fit_v3"] = 1; return out


def upgrade(arm, body=None):
    """Idempotent. Returns a report dict."""
    vl = bpy.context.view_layer; sc = bpy.context.scene
    if arm.name not in vl.objects: sc.collection.objects.link(arm)
    vl.objects.active = arm; arm.data.pose_position = "POSE"; rep = {}
    bpy.ops.object.mode_set(mode="EDIT"); body = body or max((o for o in bpy.data.objects if o.type == "MESH" and "hand_l" in o.vertex_groups), key=lambda o: len(o.data.vertices)); rep["fit_mm"] = fit_joints(arm, body); eb = arm.data.edit_bones
    def ctrl(n, p, parent, ln=.08, like=None):
        b = eb.get(n) or eb.new(n); b.head = p; b.tail = V(p) + V((0, 0, ln))
        if like: b.tail = eb[like].tail; b.head = eb[like].head; b.roll = eb[like].roll
        b.parent = eb[parent]; b.use_deform = False; b.use_connect = False
    for s in SIDES:
        g = 1 if s == "l" else -1; lo, up, th, ca = eb[f"lowerarm_{s}"], eb[f"upperarm_{s}"], eb[f"thigh_{s}"], eb[f"calf_{s}"]
        for n in ("upperarm", "lowerarm", "hand"): assert abs(eb[f"{n}_{s}"].x_axis.z + g) < .05, f"roll of {n}_{s}: hinge axis is not vertical in the T-pose"
        ctrl(f"CTRL_hand_{s}", lo.tail, "spine_03"); ctrl(f"CTRL_elbow_{s}", up.tail + V((0, .5, 0)), "spine_03")
        ctrl(f"CTRL_foot_{s}", eb[f"foot_{s}"].head, "root", like=f"foot_{s}"); ctrl(f"CTRL_knee_{s}", th.tail + V((0, -.6, 0)), "root")
        for i in (1, 2, 3):
            n = f"lowerarm_twist_{i:02d}_{s}"; b = eb.get(n) or eb.new(n); b.head, b.tail, b.roll = lo.head, lo.tail, lo.roll; b.parent = lo; b.use_deform = True; b.use_connect = False
    bpy.ops.object.mode_set(mode="POSE"); pb = arm.pose.bones
    for b in pb: b.rotation_mode = "XYZ"
    for s in SIDES:
        h = pb[f"hand_{s}"]; h.rotation_mode = "ZXY"; _limit(h, HAND[s], "ZXY")
        for tip, tgt, pole, lim in ((f"lowerarm_{s}", f"CTRL_hand_{s}", f"CTRL_elbow_{s}", LIM["lowerarm"]), (f"calf_{s}", f"CTRL_foot_{s}", f"CTRL_knee_{s}", LIM["calf"])):
            p = pb[tip]; c = p.constraints.get("IK") or p.constraints.new("IK"); c.name = "IK"; c.target = c.pole_target = arm; c.subtarget, c.pole_subtarget = tgt, pole; c.chain_count = 2; c.iterations = 200; c.use_stretch = False
            p.lock_ik_y = p.lock_ik_z = True; p.use_ik_limit_x = True; p.ik_min_x, p.ik_max_x = D2R(2), D2R(145)
        f = pb[f"foot_{s}"]; c = f.constraints.get("FootFlat") or f.constraints.new("COPY_ROTATION"); c.name = "FootFlat"; c.target = arm; c.subtarget = f"CTRL_foot_{s}"
        for i in (1, 2, 3):
            t = pb[f"lowerarm_twist_{i:02d}_{s}"]; t.driver_remove("rotation_euler", 1); d = t.driver_add("rotation_euler", 1).driver; d.type = "SCRIPTED"; v = d.variables.new(); v.name = "v"; v.targets[0].id = arm
            v.targets[0].data_path = f'pose.bones["hand_{s}"].rotation_euler[1]'; d.expression = f"v*{i / 3:.4f}"
        for n in FING:
            for k in ("01", "02", "03"): _limit(pb[f"{n}_{k}_{s}"], FL[k])
        for k in ("01", "02", "03"): _limit(pb[f"thumb_{k}_{s}"], TH[k])
        for n in ("clavicle", "upperarm", "lowerarm", "thigh", "calf", "ball"): _limit(pb[f"{n}_{s}"], LIM[n])
    for n in ("spine_01", "spine_02", "spine_03", "neck_01", "Head"): _limit(pb[n], LIM[n])
    bpy.ops.object.mode_set(mode="OBJECT"); rep["pole"] = _calibrate_poles(arm); rep["weights"] = clean_weights(arm); arm["rig_version"] = "ik_v3"; return rep


def _calibrate_poles(arm):
    """pole_angle is found by measurement: the elbow must land on the pole side and the hinge must stay pure."""
    out = {}; pb = arm.pose.bones; ups = bpy.context.view_layer.update
    for s in SIDES:
        g = 1 if s == "l" else -1
        for tip, root, ctl, pole, off in ((f"lowerarm_{s}", f"upperarm_{s}", f"CTRL_hand_{s}", f"CTRL_elbow_{s}", V((-.18 * g, -.2, 0))), (f"calf_{s}", f"thigh_{s}", f"CTRL_foot_{s}", f"CTRL_knee_{s}", V((0, 0, .25)))):
            c = pb[tip].constraints["IK"]; best = None; set_ctrl(arm, ctl, arm.data.bones[ctl].head_local + off)
            for a in range(-180, 180, 15):
                c.pole_angle = D2R(a); ups(); h, m, t = pb[root].head, pb[tip].head, pb[tip].tail; mid = (h + t) / 2; e = (m - mid).normalized(); p = (pb[pole].head - mid); ax = (t - h).normalized(); p = (p - ax * p.dot(ax)).normalized()
                sc = e.dot(p) - .02 * abs(hinge(arm, tip)[1]) - .02 * abs(hinge(arm, tip)[2]) - (2 if hinge(arm, tip)[0] < 3 else 0)
                if best is None or sc > best[0]: best = (sc, a)
            c.pole_angle = D2R(best[1]); set_ctrl(arm, ctl, arm.data.bones[ctl].head_local); out[tip] = (best[1], round(best[0], 3))
    ups(); return out


def hinge(arm, bone):
    """evaluated local rotation of a bone (deg, XYZ euler) relative to its parent, constraints included"""
    b = arm.data.bones[bone]; p = arm.pose.bones[bone]; L = (p.parent.bone.matrix_local.inverted() @ b.matrix_local).to_3x3(); m = L.inverted() @ (p.parent.matrix.inverted() @ p.matrix).to_3x3()
    return [math.degrees(x) for x in m.to_euler("XYZ")]


def clean_weights(arm):
    """4 influences max, normalised, no cross-body strays; forearm weight handed to the twist bones along its length"""
    n_stray = n_tw = 0; col = [o for o in bpy.data.objects if o.type == "MESH" and any(m.type == "ARMATURE" and m.object == arm for m in o.modifiers)]
    for o in col:
        vg = o.vertex_groups; name = {g.index: g.name for g in vg}
        for s in SIDES:
            for i in (1, 2, 3):
                if f"lowerarm_{s}" in vg and f"lowerarm_twist_{i:02d}_{s}" not in vg: vg.new(name=f"lowerarm_twist_{i:02d}_{s}")
        rigid = "Vambrace" in o.name
        for v in o.data.vertices:
            w = {name.get(g.group): g.weight for g in v.groups if name.get(g.group)}
            for k in list(w):
                if (k.endswith("_l") and v.co.x < -.045) or (k.endswith("_r") and v.co.x > .045) or w[k] < .004: vg[k].remove([v.index]); w.pop(k); n_stray += 1
            for s in SIDES:
                k = f"lowerarm_{s}"
                if k not in w: continue
                b = arm.data.bones[k]; ax = b.tail_local - b.head_local; u = clamp((v.co - b.head_local).dot(ax) / ax.length_squared, 0, 1); u = clamp((u - .12) / .80, 0, 1) * 3
                if rigid: u = 1.6
                i = min(2, int(u)); f = u - i; sh = [(k if j == 0 else f"lowerarm_twist_{j:02d}_{s}", q) for j, q in ((i, 1 - f), (i + 1, f)) if q > .01]; tot = w.pop(k); vg[k].remove([v.index]); n_tw += 1
                for m, q in sh: w[m] = w.get(m, 0) + tot * q
            top = sorted(w.items(), key=lambda x: -x[1])[:4]; tot = sum(x[1] for x in top)
            for k in w:
                if k not in dict(top): vg[k].remove([v.index])
            if tot > 0:
                for k, x in top: vg[k].add([v.index], x / tot, "REPLACE")
    return dict(stray_removed=n_stray, forearm_verts=n_tw, meshes=len(col))


# ------------------------------------------------------------------------------------------------ pose library
# left-side vectors, armature space: +x outward, -y forward, +z up. (upper arm, forearm, hand direction, palm normal, finger curl, index curl, clavicle lift)
ARM = {
 "stance": ((.66, .06, -1), (.16, -.34, -1), (.06, -.36, -1), (-1, -.12, 0), 88, 88, 0),       # fists at the hips, arms clear of the torso
 "relax":  ((.60, .06, -1), (.14, -.24, -1), (.05, -.22, -1), (-1, -.05, 0), 30, 24, 0),
 "fist":   ((.62, -.50, -.85), (.04, -.55, .95), (.02, -.50, 1), (-.45, .80, .3), 88, 88, 4),
 "palm":   ((.55, -.30, -1), (-.02, -1, .16), (-.04, -1, .06), (0, .05, 1), 20, 12, 2),
 "reach":  ((.16, -1, .02), (-.10, -1, .24), (-.05, -1, .50), (-.1, -.45, -1), 38, 34, 6),
 "windup": ((.62, .35, -.75), (.05, -1, .30), (0, -1, .35), (-.5, -.2, -.8), 55, 50, 2),
 "spread": ((1, -.22, -.34), (.62, -.62, .72), (.50, -.55, .85), (-.20, -.75, .62), 24, 14, 6),
 "cup":    ((.60, -.70, -.72), (-.02, -1, .10), (-.16, -1, .10), (-1, .08, .28), 26, 20, 2),
 "crush":  ((.56, -.68, -.74), (-.10, -1, .12), (-.24, -1, .12), (-1, .10, .2), 86, 86, 4),
 "flare":  ((.80, .10, -.85), (.55, -.42, -.80), (.45, -.45, -.85), (-.55, -.80, .05), 40, 30, 0),
 "point":  ((.12, -1, -.10), (-.06, -1, .04), (-.05, -1, .02), (-.30, 0, -1), 92, 3, 8),
 "raise":  ((.62, -.22, .80), (.18, -.34, 1), (.12, -.28, 1), (-.25, -1, -.2), 18, 10, 24),
 "cross":  ((.34, -.52, -.95), (-1, -.42, .16), (-1, -.10, .05), (0, 1, .1), 34, 30, 4),
 "cross_b": ((.30, -.74, -.80), (-1, -.40, .02), (-1, -.05, -.05), (0, 1, .1), 34, 30, 4),
 "swing_f": ((.55, -.45, -1), (.06, -.85, -.70), (.04, -.80, -.75), (-1, -.1, 0), 74, 74, 0),
 "swing_b": ((.58, .45, -1), (.12, .10, -1), (.10, .05, -1), (-1, 0, 0), 74, 74, 0),
}
# feet: (x out, y, z lift, toe-out deg) ; pelvis drop
LEGS = {"stance": ((.180, 0, 0, 16), (.180, 0, 0, 16), .014), "wide": ((.235, -.03, 0, 20), (.235, .04, 0, 20), .048), "stride": ((.115, -.30, .0, 5), (.115, .27, .055, 8), .075), "brace": ((.17, -.12, 0, 10), (.18, .16, 0, 22), .045)}


def set_ctrl(arm, n, p): b = arm.data.bones[n]; arm.pose.bones[n].location = b.matrix_local.to_3x3().inverted() @ (V(p) - b.head_local)


def _hand_euler(arm, s, H, P):
    """desired hand matrix (direction H, palm normal P) -> clamped ZXY euler relative to the solved forearm"""
    g = 1 if s == "l" else -1; pb = arm.pose.bones; y = V(H).normalized(); x = V(P) - y * V(P).dot(y); x = x.normalized() * g; z = x.cross(y); Dm = Matrix((x, y, z)).transposed()
    lo, h = arm.data.bones[f"lowerarm_{s}"], arm.data.bones[f"hand_{s}"]; R = (pb[f"lowerarm_{s}"].matrix.to_3x3() @ (lo.matrix_local.inverted() @ h.matrix_local).to_3x3()).inverted() @ Dm; e = [math.degrees(a) for a in R.to_euler("ZXY")]; best = None
    for c in ((e[0], e[1], e[2]), (180 - e[0], e[1] + 180, e[2] + 180)):
        c = [(c[0] + 180) % 360 - 180, c[1], (c[2] + 180) % 360 - 180]; mid = sum(HAND[s][1]) / 2; c[1] = (c[1] - mid + 180) % 360 - 180 + mid; q = [clamp(a, *l) for a, l in zip(c, HAND[s])]; err = sum(abs(a - b) for a, b in zip(c, q))
        if best is None or err < best[0]: best = (err, q)
    return best


def solve(arm, l="stance", r="stance", yaw=0, pitch=0, torso=0, lean=0, legs="stance", roll=0, drop=0, shift=(0, 0)):
    """-> channel dict {(bone, 'loc'|'rot'): (x, y, z)}. Deterministic; every joint clamped to its anatomical limit."""
    pb = arm.pose.bones; B = arm.data.bones; C = {}; up = bpy.context.view_layer.update
    def rt(b, x=0, y=0, z=0):
        n = b[:-2] if b[-2:] in ("_l", "_r") else b; q = [clamp(a, *m) for a, m in zip((x, y, z), LIM.get(n, ((-180, 180),) * 3))]; C[(b, "rot")] = tuple(D2R(a) for a in q); pb[b].rotation_euler = C[(b, "rot")]
    rt("spine_01", lean * .3, torso * .3); rt("spine_02", lean * .4, torso * .4); rt("spine_03", lean * .3, torso * .3); rt("neck_01", pitch * .35, yaw * .35); rt("Head", pitch * .65, yaw * .65, roll)
    Ll, Lr, dr = LEGS[legs]; pb["pelvis"].location = B["pelvis"].matrix_local.to_3x3().inverted() @ V((shift[0], shift[1], -dr - drop)); C[("pelvis", "loc")] = tuple(pb["pelvis"].location)
    for s, (fx, fy, fz, to), g in (("l", Ll, 1), ("r", Lr, -1)):
        n = f"CTRL_foot_{s}"; b = B[n]; set_ctrl(arm, n, (fx * g, b.head_local.y + fy, b.head_local.z + fz)); C[(n, "loc")] = tuple(pb[n].location)
        W = Matrix.Rotation(D2R(to * g), 3, "Z") @ Matrix.Rotation(D2R(28 if fz > .02 else 0), 3, "X"); M = b.matrix_local.to_3x3(); e = (M.inverted() @ W @ M).to_euler("XYZ"); pb[n].rotation_euler = e; C[(n, "rot")] = tuple(e)
        k = f"CTRL_knee_{s}"; set_ctrl(arm, k, (fx * g * 1.25 + .12 * g * to / 14, -.75 + fy * .5, .56)); C[(k, "loc")] = tuple(pb[k].location)
    for s, p, g in (("l", l, 1), ("r", r, -1)):
        U, F, H, P, cu, ci, cl = ARM[p]; m = lambda d: V((d[0] * g, d[1], d[2])); rt(f"clavicle_{s}", 0, 0, 0)
        # clavicle: lift about the axis that raises the shoulder, found from the rest matrix
        ax = B[f"clavicle_{s}"].matrix_local.to_3x3().inverted() @ V((0, -g, 0)); e = Matrix.Rotation(D2R(cl), 3, ax).to_euler("XYZ"); rt(f"clavicle_{s}", *[math.degrees(a) for a in e])
        cb = B[f"clavicle_{s}"]; R = cb.matrix_local.to_3x3() @ Euler(C[(f"clavicle_{s}", "rot")]).to_matrix() @ cb.matrix_local.to_3x3().inverted()
        sh = cb.head_local + R @ (B[f"upperarm_{s}"].head_local - cb.head_local); LU, LF = B[f"upperarm_{s}"].length, B[f"lowerarm_{s}"].length
        el = sh + m(U).normalized() * LU; wr = el + m(F).normalized() * LF; md = (sh + wr) / 2; out = el - md; out = out.normalized() if out.length > .012 else V((g * .5, .6, -.6)).normalized()
        if (wr - sh).length > (LU + LF) * .992: wr = sh + (wr - sh).normalized() * (LU + LF) * .992
        for n, q in ((f"CTRL_hand_{s}", wr), (f"CTRL_elbow_{s}", md + out * .55)): set_ctrl(arm, n, q); C[(n, "loc")] = tuple(pb[n].location)
        up(); S3 = pb["spine_03"].matrix.to_3x3() @ B["spine_03"].matrix_local.to_3x3().inverted()           # hands are chest-relative: they follow the torso
        err, e = _hand_euler(arm, s, S3 @ m(H), S3 @ m(P)); C[(f"hand_{s}", "rot")] = tuple(D2R(a) for a in e); pb[f"hand_{s}"].rotation_euler = C[(f"hand_{s}", "rot")]
        for f in FING:
            c = ci if f == "index" else cu * {"middle": 1, "ring": 1.04, "pinky": 1.08}[f]; sp = {"index": -5, "middle": -1, "ring": 3, "pinky": 7}[f] * (1 - min(1, c / 60)) * -g
            for k, q in (("01", 1.0), ("02", 1.2), ("03", .85)) if f == "index" else (("01", .92), ("02", 1.12), ("03", .72)): n = f"{f}_{k}_{s}"; C[(n, "rot")] = tuple(D2R(clamp(a, *l)) for a, l in zip((c * q, 0, sp if k == "01" else 0), FL[k])); pb[n].rotation_euler = C[(n, "rot")]
        # thumb angles are solved so it lies across the index and middle finger of a closed fist
        tc = cu / 90
        for k, q in (("01", (-26 * tc, 0, -5 * tc * g)), ("02", (-13 * tc, 0, 46 * tc * g)), ("03", (-19 * tc, 0, 34 * tc * g))): n = f"thumb_{k}_{s}"; C[(n, "rot")] = tuple(D2R(clamp(a, *l)) for a, l in zip(q, TH[k])); pb[n].rotation_euler = C[(n, "rot")]
    up(); return C


def apply(arm, C):
    for (b, c), v in C.items(): setattr(arm.pose.bones[b], "location" if c == "loc" else "rotation_euler", v)
def mix(a, b, u):
    """u outside 0..1 = anticipation / overshoot; limits keep it anatomical"""
    o = {}
    for k in a:
        v = [x + (y - x) * u for x, y in zip(a[k], b[k])]
        if k[1] == "rot" and (u < 0 or u > 1):
            n = k[0]; s = n[-1]; L = HAND[s] if n.startswith("hand_") else FL.get(n.split("_")[1]) if n.split("_")[0] in FING else TH.get(n.split("_")[1]) if n.startswith("thumb") else LIM.get(n[:-2] if n[-2:] in ("_l", "_r") else n)
            if L: v = [clamp(x, D2R(p), D2R(q)) for x, (p, q) in zip(v, L)]
        o[k] = tuple(v)
    return o


# ------------------------------------------------------------------------------------------------ actions
def key(arm, C, fr):
    apply(arm, C)
    for (b, c) in C: arm.pose.bones[b].keyframe_insert("location" if c == "loc" else "rotation_euler", frame=fr)
def act(arm, f0, f1, beats, antic=.12, over=.06, hit=5):
    """beats = [(frame, channels, kind)]. kind: 'move' (anticipation, fast travel, overshoot, settle) | 'ease' (slow drift) | 'hold'.
    The first beat is the opening pose at f0; the last pose keeps drifting 4 % to f1, so nothing ever freezes."""
    beats = sorted(beats, key=lambda b: b[0]); cur = beats[0][1]; key(arm, cur, f0); last = f0
    for fr, C, kind in beats[1:]:
        fr = int(round(fr))
        if kind == "move":
            a = max(last + 1, fr - hit - 4); st = max(a + 1, fr - hit)
            if a > last + 1: key(arm, cur, a - 1 if a - 1 > last else a)
            if st < fr: key(arm, mix(cur, C, -antic), st)
            key(arm, mix(cur, C, 1 + over), min(f1, fr))
            if fr + 6 < f1: key(arm, mix(cur, C, 1 - over * .3), fr + 6); last = fr + 6
            else: last = fr
            if fr + 13 < f1: key(arm, C, fr + 13); last = fr + 13
        else: key(arm, C, min(f1, fr)); last = min(f1, fr)
        prev, cur = cur, C
    if last < f1: key(arm, cur if len(beats) == 1 else mix(prev, cur, 1.03), f1)


def finish(arm, cuts):
    """bezier + auto-clamped handles (no overshoot spikes), constant only on the last frame before a cut; adds breathing"""
    import scene_helpers as sh
    for fc in sh.get_object_fcurves(arm):
        if not fc.data_path.startswith("pose"): continue
        for k in fc.keyframe_points: k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"; k.interpolation = "CONSTANT" if int(round(k.co.x)) in cuts else "BEZIER"
        amp = {('pose.bones["spine_03"].rotation_euler', 0): (-.017, 0), ('pose.bones["spine_02"].rotation_euler', 0): (.008, 0), ('pose.bones["neck_01"].rotation_euler', 0): (.009, .5), ('pose.bones["Head"].rotation_euler', 2): (.007, 1.1)}.get((fc.data_path, fc.array_index))
        if amp and not fc.modifiers: m = fc.modifiers.new("FNGENERATOR"); m.function_type = "SIN"; m.use_additive = True; m.amplitude = amp[0]; m.phase_multiplier = math.tau / (30 * 3.1); m.phase_offset = amp[1]      # idle_breath: 3.1 s cycle
        fc.update()


# named helpers: each returns beats for act()
def idle_breath(a, f0, f1, **k): c = solve(a, "stance", "stance", **k); return [(f0, c, "hold")]
def power_stance(a, f0, f1, legs="wide", y0=-8, y1=0, p0=7, p1=-2): return [(f0, solve(a, yaw=y0, pitch=p0, legs=legs, torso=y0 * .5), "hold"), (f1 - 2, solve(a, yaw=y1, pitch=p1, legs=legs, lean=-3), "ease")]
def arm_raise(a, f0, f1, at, frm="relax", to="spread", **k): return [(f0, solve(a, frm, frm, pitch=6), "hold"), (at, solve(a, to, to, **k), "move")]
def fist_clench(a, f0, f1, at, side="r", **k): x = ("stance", "fist") if side == "r" else ("fist", "stance"); y = ("stance", "palm") if side == "r" else ("palm", "stance"); return [(f0, solve(a, *y, pitch=8), "hold"), (at, solve(a, *x, **k), "move")]
def point_command(a, f0, f1, at, side="r", **k): x = ("stance", "point") if side == "r" else ("point", "stance"); return [(f0, solve(a, "stance", "stance", pitch=3), "hold"), (at, solve(a, *x, **k), "move")]
def head_turn(a, f0, f1, y0, y1, at, arms="stance", p0=4, p1=0): return [(f0, solve(a, arms, arms, yaw=y0, pitch=p0), "hold"), (at, solve(a, arms, arms, yaw=y1, pitch=p1, torso=y1 * .25), "move")]
def heavy_step(a, f0, f1, at):
    s0 = solve(a, "swing_b", "swing_f", legs="stride", lean=5, pitch=3, torso=6); s1 = solve(a, "stance", "stance", legs="wide", lean=2, drop=.012); s2 = solve(a, "stance", "stance", legs="wide", lean=-3, pitch=-2)
    return [(f0, s0, "hold"), (at, s1, "ease"), (at + 12, s2, "ease")]
def recoil(a, f0, f1, at, pose=("flare", "flare"), **k): return [(f0, solve(a, *pose, pitch=8, lean=6, legs="brace"), "hold"), (at, solve(a, *pose, pitch=-6, lean=-9, legs="brace", drop=.02, **k), "move")]


# ------------------------------------------------------------------------------------------------ beats, gaze, reactions
# Workflow rules adopted from 12valor/3d-stickman-animation-engine (MIT, rules only, no code): one frame timeline, explicit eyelines, anticipation -> hold -> settle.
def plan_from_audio(timeline, cuts, beats, fps=30):
    """frame-addressed plan from the measured voice timing. timeline = checkpoints/audio_*/timeline.json (dict),
    cuts = [(shot_id, line_id or seconds)], beats = [(beat_id, shot_id, line_id, word or None, dict(action=, look=, react=))]; a beat starts on its spoken word"""
    L = {l["id"]: l for l in timeline["lines"]}; T = int(round(timeline.get("duration", 30) * fps)); at = lambda x: 1 if x in (0, None) else int(round((L[x]["words"][0][1] if isinstance(x, str) else x) * fps)) + 1
    def close(R): return [dict(r, end=(R[i + 1]["start"] - 1 if i + 1 < len(R) else T)) for i, r in enumerate(R)]
    def word(l, w): return next((x[1] for x in L[l]["words"] if w and x[0].lower().strip(".,!?") == w.lower()), L[l]["words"][0][1])
    S = close([dict(id=n, start=1 if i == 0 else at(x)) for i, (n, x) in enumerate(cuts)]); B = close([dict(k, id=b, shot=s_, start=1 if i == 0 else int(round(word(l, w) * fps)) + 1) for i, (b, s_, l, w, k) in enumerate(beats)])
    return dict(fps=fps, total=T, shots=S, beats=B)
def check_plan(plan):
    """list of problems; must be empty before anything is keyed. Shots and beats each cover every frame once; every beat names an action and an eyeline"""
    e = []; ids = {s["id"] for s in plan["shots"]}
    for k in ("shots", "beats"):
        f = 1
        for r in plan[k]:
            if r["start"] != f: e.append(f"{k} {r['id']}: starts at {r['start']}, expected {f}")
            if r["end"] < r["start"]: e.append(f"{k} {r['id']}: ends before it starts")
            f = r["end"] + 1
        if f != plan["total"] + 1: e.append(f"{k}: covers {f - 1} of {plan['total']} frames")
    for b in plan["beats"]:
        if b.get("shot") not in ids: e.append(f"beat {b['id']}: unknown shot {b.get('shot')}")
        e += [f"beat {b['id']}: no '{k}'" for k in ("action", "look") if not b.get(k)]
        if b.get("react") and b["end"] - b["start"] < 20: e.append(f"beat {b['id']}: {b['end'] - b['start'] + 1} frames is too short for a reaction (needs 21)")
    return e
def gaze_angles(arm, bone, target):
    """(yaw, pitch) in degrees that point the face (armature -Y) from the head bone to a world point; yaw > 0 = the character's left, pitch < 0 = up"""
    d = arm.matrix_world.inverted() @ V(target) - arm.data.bones[bone].tail_local; return math.degrees(math.atan2(d.x, -d.y)), -math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))
def reaction(at, end, antic=5, hit=4, hold=14, rest=.72):
    """[(frame, amount)] for a reaction that lands on frame `at`: still -> small move the other way -> fast hit with overshoot -> hold (still drifting) -> settle at `rest`"""
    k = [(at - hit - antic, 0), (at - hit, -.14), (at, 1.10), (at + 4, .97), (at + 4 + hold, 1.0), (at + 4 + hold + 12, rest), (end, rest * .96)]; o = []
    for f, u in k:
        f = max(1, f)
        if f <= end and (not o or f > o[-1][0]): o.append((f, u))
    return o
def react(arm, f0, f1, at, rest, hit, target=None, settle=.72):
    """hero version for act(): rest and hit are solve(...) channels; with a target the head turns to it (yaw / pitch limits still apply)"""
    if target is not None:
        y, p = gaze_angles(arm, "Head", target); hit = dict(hit); h = hit[("Head", "rot")]; hit[("Head", "rot")] = (h[0] + D2R(clamp(p, -25, 25)) * .8, h[1] + D2R(clamp(y, -50, 50)) * .8, h[2])
    return [(f0, rest, "hold"), (at, hit, "move"), (min(f1 - 1, at + 18), hit, "ease"), (min(f1, at + 30), mix(rest, hit, settle), "ease")]


# ------------------------------------------------------------------------------------------------ verify
def joints(arm):
    """evaluated joint metrics; ok when the elbow is a pure hinge, the wrist is inside its limits and no segment twists > 60 deg against its neighbour"""
    pb = arm.pose.bones; o = {}
    for s in SIDES:
        e = hinge(arm, f"lowerarm_{s}"); k = hinge(arm, f"calf_{s}"); h = [math.degrees(x) for x in pb[f"hand_{s}"].rotation_euler]; q = pb[f"hand_{s}"].head - pb[f"lowerarm_{s}"].tail
        gap = (pb[f"lowerarm_{s}"].tail - pb[f"CTRL_hand_{s}"].head).length
        o[s] = dict(elbow=round(e[0]), off_axis=round(max(abs(e[1]), abs(e[2])), 1), knee=round(k[0]), wrist=[round(x) for x in h], twist_step=round(abs(h[1]) / 3), ik_gap_mm=round(gap * 1160), wrist_split=round(q.length * 1000, 1),
                    ok=e[0] > -1 and e[0] < 146 and max(abs(e[1]), abs(e[2])) < 2 and abs(h[1]) / 3 < 60 and gap < .02 and all(a - .5 <= x <= b + .5 for x, (a, b) in zip(h, HAND[s])))
    return o


if __name__ == "__main__" and "--" in sys.argv:
    av = sys.argv[sys.argv.index("--") + 1:]; arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    if av[0] == "upgrade":
        print("RIG", upgrade(arm)); bpy.ops.wm.save_as_mainfile(filepath=av[1], compress=True)
        if len(av) > 2: bpy.ops.export_scene.gltf(filepath=av[2], export_format="GLB", export_image_format="JPEG", export_apply=False)
    bad = 0
    for n in ARM:
        apply(arm, solve(arm, n, "cross_b" if n == "cross" else n, legs="stride" if n.startswith("swing") else "stance")); bpy.context.view_layer.update()
        for s, j in joints(arm).items(): bad += not j["ok"]; print("POSE", f"{n:8}", s, "OK " if j["ok"] else "BAD", j)
    print("RIG_VERIFY", "PASS" if not bad else f"FAIL {bad}")
