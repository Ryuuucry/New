"""character_classic_regions.py - split the sculpt into colour regions along its own grooves (geodesic watershed from seed points).
python3 scripts/character_classic_regions.py WORK_DIR      reads WORK_DIR/geo.npz (co_*, f_*), writes WORK_DIR/regions.npz (one label per vertex)"""
import sys, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
W = sys.argv[1]; G = np.load(f"{W}/geo.npz"); OUT = {}
AX = {"F": (0, 2, 1, -1), "B": (0, 2, 1, 1), "L": (1, 2, 0, 1), "R": (1, 2, 0, -1), "T": (0, 1, 2, 1), "U": (0, 1, 2, -1)}      # view -> plane axes, depth axis, side of the surface that is hit first
def pick(co, view, a, b, r=.006):
    i, j, k, s = AX[view]; d = np.hypot(co[:, i] - a, co[:, j] - b)
    for q in (r, 2 * r, 4 * r):
        m = np.where(d < q)[0]
        if len(m): return m[np.argmax(co[m, k] * s)]
    raise SystemExit(f"seed {view} {a} {b} hits nothing")
def water(name, seeds, smooth=3, k=30., deg=10., p=2):
    co, f = G["co_" + name].astype(float), G["f_" + name]; N = len(co); e = np.sort(np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1); fi = np.tile(np.arange(len(f)), 3); o = np.lexsort((e[:, 1], e[:, 0])); e, fi = e[o], fi[o]
    A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (N, N)).tocsr(); A = A + A.T; A.data[:] = 1; dg = np.asarray(A.sum(1)).ravel(); s = co.copy()
    for _ in range(smooth): s = .5 * s + .5 * (A @ s) / np.maximum(dg, 1)[:, None]
    n = np.cross(s[f[:, 1]] - s[f[:, 0]], s[f[:, 2]] - s[f[:, 0]]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
    m = np.where((e[1:] == e[:-1]).all(1))[0]; ang = np.degrees(np.arccos(np.clip((n[fi[m]] * n[fi[m + 1]]).sum(1), -1, 1))); E = e[m]; va = np.zeros(N); np.maximum.at(va, E[:, 0], ang); np.maximum.at(va, E[:, 1], ang)
    w = np.linalg.norm(co[E[:, 0]] - co[E[:, 1]], axis=1) * (1 + k * (np.maximum(ang, .5 * (va[E[:, 0]] + va[E[:, 1]])) / deg) ** p); M = coo_matrix((w, (E[:, 0], E[:, 1])), (N, N)).tocsr()
    S, L = [], []
    for lab, pts in seeds.items():
        for v in pts: S.append(pick(co, *v)); L.append(lab)
    _, _, src = dijkstra(M, directed=False, indices=S, min_only=True, return_predecessors=True); d = dict(zip(S, L)); lab = np.array([d.get(q, 0) for q in src], np.int8)
    for _ in range(4):      # majority vote smooths the jagged border
        H = np.stack([A @ (lab == q).astype(float) + .5 * (lab == q) for q in range(lab.max() + 1)]); lab = H.argmax(0).astype(np.int8)
    OUT[name] = lab; print("REGION", name, np.bincount(lab).tolist())
mir = lambda P: [q for v, a, b in P for q in ((v, a, b), (v, -a, b))]; lr = lambda P: [q for a, b in P for q in (("L", a, b), ("R", a, b))]
def path(P, n=9, off=0): return [(P[i][0] + (P[i + 1][0] - P[i][0]) * t + off, P[i][1] + (P[i + 1][1] - P[i][1]) * t) for i in range(len(P) - 1) for t in np.linspace(0, 1, n)[:-1]]
BAND = [(-.073, 2.071), (-.069, 2.055), (-.046, 2.034), (-.0365, 1.992), (-.042, 1.972), (-.062, 1.948), (-.072, 1.92), (-.0785, 1.878)]; OUTER = [(-.056, 2.078), (-.052, 2.058), (-.034, 2.045), (-.021, 1.992), (-.028, 1.960), (-.046, 1.940), (-.056, 1.915), (-.063, 1.872)]
# head: 0 helmet, 1 stone face, 2 pale trim
water("head", {0: lr([(.05, 2.0), (0, 1.95), (0, 2.06), (-.03, 1.91), (-.055, 1.90), (0, 1.88), (-.06, 1.855), (-.02, 2.02), (-.09, 1.845), (.09, 1.96)] + path(OUTER)) + [("T", 0, 0), ("F", 0, 2.075), ("T", .04, 0), ("T", -.04, 0), ("F", .035, 2.075), ("F", -.035, 2.075), ("U", 0, -.10), ("U", 0, 0), ("B", 0, 2.0)] + mir([("F", .07, 2.085)]),
      1: mir([("F", .03, 2.05), ("F", .03, 2.02), ("F", .058, 2.0), ("F", .055, 1.93), ("F", .03, 1.94), ("F", .02, 1.90), ("F", .045, 1.90), ("F", .045, 1.98), ("F", .038, 1.955), ("F", .04, 1.86), ("F", .03, 1.83), ("F", .045, 1.885), ("F", .068, 1.965)]) + [("F", 0, z) for z in (2.05, 2.02, 1.99, 1.95, 1.935, 1.91, 1.896, 1.885, 1.87, 1.85, 1.83)],
      2: lr(path(BAND))})
# body: 0 tunic, 1 belt
water("body", {0: mir([("F", .1, 1.5), ("F", .05, 1.40), ("F", .15, 1.40), ("B", .1, 1.5), ("B", .1, 1.42)]) + lr([(0, 1.45), (.05, 1.44), (-.08, 1.42)]) + [("F", 0, 1.4), ("B", 0, 1.42)] + mir([("F", x, 1.338) for x in (0, .02, .04, .06, .08)]),
      1: mir([("F", .05, 1.27), ("F", .11, 1.27), ("F", .17, 1.28), ("B", .05, 1.33), ("B", .15, 1.33), ("F", .1, 1.31)]) + [("F", 0, 1.26), ("F", 0, 1.29), ("B", 0, 1.33), ("B", 0, 1.30)] + lr([(0, 1.31), (.1, 1.32), (-.1, 1.29), (.05, 1.32), (-.05, 1.30)])})
# legs: 0 bare thigh, 1 skirt
water("legs", {1: [("F", 0, z) for z in (1.2, 1.1, 1.0, .92)] + mir([("F", .12, .92), ("F", .16, 1.0), ("F", .15, 1.1), ("F", .2, 1.2), ("B", .1, 1.1), ("B", .2, .95), ("B", .1, .95), ("B", .2, 1.1), ("B", .03, 1.0), ("F", .18, .98), ("F", .172, 1.05)]) + lr([(.1, 1.1), (.05, .95), (.05, 1.05), (-.05, 1.2), (.1, .95), (0, 1.13), (-.10, 1.17)]),
      0: lr([(-.08, .9), (-.05, 1.0), (-.10, 1.08), (-.05, 1.08), (-.13, .95), (-.03, .93), (.05, .85), (-.1, .7), (-.14, 1.02)]) + mir([("F", .15, .85), ("B", .15, .85), ("F", .24, 1.0), ("F", .24, .93), ("F", .18, .5), ("B", .18, .5)])})
# gauntlet part: 0 gauntlet, 1 sculpted fist (replaced)
water("left_hand", {0: [("F", .45, 1.40), ("F", .42, 1.45), ("F", .50, 1.31), ("F", .47, 1.27), ("B", .45, 1.40), ("B", .50, 1.30), ("F", .53, 1.34), ("B", .53, 1.33), ("U", .46, .02), ("F", .553, 1.325), ("F", .54, 1.312), ("F", .527, 1.297), ("F", .513, 1.282), ("F", .50, 1.268), ("B", .545, 1.318), ("B", .52, 1.285)], 1: [("F", .60, 1.25), ("F", .55, 1.18), ("F", .56, 1.28), ("F", .52, 1.21), ("B", .60, 1.25), ("U", .56, -.15), ("F", .62, 1.22), ("L", -.12, 1.28), ("U", .54, -.10), ("T", .56, -.10)]})
# ---- upper arm: close the flat slice
import scipy.sparse as sp, scipy.sparse.linalg as sl
from scipy.sparse.csgraph import connected_components, dijkstra
def close_arm(c, f, log=print):
    """the sculpt's upper arm is sliced flat where it met the torso: replace slice and peg hole by a smooth bulge that grows from the rim"""
    c = c.astype(float); n = len(c); e = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); W = sp.coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); W.data[:] = 1; Dg = sp.diags(1 / np.asarray(W.sum(1)).ravel()); P = Dg @ W
    fn = np.cross(c[f[:, 1]] - c[f[:, 0]], c[f[:, 2]] - c[f[:, 0]]); vn = np.zeros_like(c); [np.add.at(vn, f[:, i], fn) for i in range(3)]; vn /= np.linalg.norm(vn, axis=1)[:, None] + 1e-12
    n0 = np.array((-1., 0, 0)); s = vn.copy()
    for _ in range(6): s = P @ s
    m = (s @ n0 > .72) & (c[:, 2] > 1.50)
    for _ in range(3): n0 = vn[m & (vn @ n0 > .9)].mean(0); n0 /= np.linalg.norm(n0); m = (s @ n0 > .72) & (c[:, 2] > 1.46)
    hole = (c[:, 2] > 1.60) & (np.hypot(c[:, 1] - c[m][:, 1].mean(), c[:, 2] - 1.70) < .055) & (c[:, 0] < .30); m |= hole
    k, lab = connected_components(W[m][:, m]); big = np.argmax(np.bincount(lab)); idx = np.where(m)[0][lab == big]; m[:] = False; m[idx] = True
    k, lab = connected_components(W[~m][:, ~m]); big = np.argmax(np.bincount(lab)); m[np.where(~m)[0][lab != big]] = True      # swallow islands
    for _ in range(3): m = m | ((W @ m) > 0)      # include the ragged rim itself
    el = np.linalg.norm(c[e[:, 0]] - c[e[:, 1]], axis=1); 
    I = np.where(m)[0]; O = np.where(~m)[0]; L = sp.eye(n) - P; A = L[I][:, I].tocsc(); lu = sl.splu(A); c[I] = np.stack([lu.solve(-(L[I][:, O] @ c[O])[:, i]) for i in range(3)], 1)      # membrane
    h = lu.solve(np.ones(len(I))); h = np.sqrt(h / h.max()); up = np.clip((c[I][:, 2] - 1.45) / .30, 0, 1); c[I] += n0 * (h * (.050 + .030 * up))[:, None]; log("ARM_CLOSE", len(I), "verts, slice normal", n0.round(2))
    D = dijkstra(sp.coo_matrix((el, (e[:, 0], e[:, 1])), (n, n)).tocsr(), directed=False, indices=np.where(m & ((W @ ~m) > 0))[0], min_only=True, limit=.05); a = np.clip(1 - D / .032, 0, 1); a[~np.isfinite(D)] = 0; a = (a * a * (3 - 2 * a))[:, None]
    for _ in range(140): c = c + a * .6 * (P @ c - c)      # roll the hard edge over
    b = (m * 1.)[:, None]
    for _ in range(25): c = c + np.maximum(a, b) * .5 * (P @ c - c)
    return c.astype(np.float32), m
def blend_muscles(c, f, R=.20, fill=.95, trim=.045, log=print):
    """the sculpt's shoulder, biceps / triceps and elbow are separate round lumps with deep notches between them: join them into one arm
    R = notches narrower than this radius (metres) are filled, fill = share of the depth that is filled, trim = knobs thinner than this radius are taken off. Fine stone detail is put back; the part inside the gauntlet stays."""
    from scipy import ndimage as nd
    c = c.astype(float); n = len(c); e = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); W = sp.coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); W.data[:] = 1; P = sp.diags(1 / np.asarray(W.sum(1)).ravel()) @ W
    def nrm(x): fn = np.cross(x[f[:, 1]] - x[f[:, 0]], x[f[:, 2]] - x[f[:, 0]]); v = np.zeros_like(x); [np.add.at(v, f[:, i], fn) for i in range(3)]; return v / (np.linalg.norm(v, axis=1)[:, None] + 1e-12)
    vx = .003; o = c.min(0) - R - .03; dim = np.ceil((c.max(0) + R + .03 - o) / vx).astype(int); g = np.zeros(dim, bool); k = int(np.ceil(2 * np.linalg.norm(c[e[:, 0]] - c[e[:, 1]], axis=1).max() / vx))      # solid volume: dense surface samples, then fill the inside
    for i in range(k + 1):
        for j in range(k + 1 - i): q = (c[f[:, 0]] * i + c[f[:, 1]] * j + c[f[:, 2]] * (k - i - j)) / k; q = np.round((q - o) / vx).astype(int); g[q[:, 0], q[:, 1], q[:, 2]] = True
    g = nd.binary_fill_holes(g); vol = np.einsum('ij,ij->i', c[f[:, 0]], np.cross(c[f[:, 1]], c[f[:, 2]])).sum() / 6; assert .9 < g.sum() * vx ** 3 / vol < 1.35, ('arm volume leaks', g.sum() * vx ** 3, vol); out = lambda m: nd.distance_transform_edt(~m) * vx; ins = lambda m: nd.distance_transform_edt(m) * vx
    m = out(g) < R; m = ins(m) > R; m |= g; m = ins(m) > trim; m = out(m) < trim      # close the notches, then open away the knobs
    sd = nd.gaussian_filter(out(m) - ins(m), .008 / vx); G_ = np.stack(np.gradient(sd, vx), -1); at = lambda F, x: nd.map_coordinates(F, ((x - o) / vx).T, order=1, mode="nearest")
    sm = c.copy()
    for _ in range(8): sm = .5 * sm + .5 * (P @ sm)
    det = np.clip(((c - sm) * nrm(sm)).sum(1), -.0025, .0025); t = sm.copy()
    for _ in range(30):      # walk every vertex to the envelope, spreading the mesh evenly on the way
        gr = np.stack([at(G_[..., i], t) for i in range(3)], 1); gr /= np.linalg.norm(gr, axis=1)[:, None] + 1e-9; t = t - gr * (at(sd, t) * .5)[:, None]; l = P @ t - t; t = t + .5 * (l - gr * (l * gr).sum(1)[:, None])
    el, wr = np.array((.375, .135, 1.468)), np.array((.545, -.085, 1.285)); u = (c - el) @ (wr - el) / ((wr - el) @ (wr - el)); x = np.clip((u - .16) / .16, 0, 1); keep = (1 - x * x * (3 - 2 * x))[:, None]      # u: 0 elbow, 1 wrist
    d = (t - sm) * keep * fill; r = sm + d; r = r + nrm(r) * det[:, None]; r = keep * r + (1 - keep) * c; h = ((r - c) * nrm(sm)).sum(1); log("ARM_BLEND filled up to %.0f mm, lowered up to %.0f mm, volume %+.0f %%" % (h.max() * 1000, -h.min() * 1000, 100 * (m.sum() / g.sum() - 1)))
    return r.astype(np.float32)
OUT["co_left_arm"], _ = close_arm(np.load(f"{W}/geo.npz")["co_left_arm"], np.load(f"{W}/geo.npz")["f_left_arm"])
OUT["co_left_arm"] = blend_muscles(OUT["co_left_arm"], G["f_left_arm"], *map(float, sys.argv[2:5]))
def soften_slices(c, f, log=print):
    """torso side of the same slices: iron out the ragged border under the armpits (belt, chest and armhole ring stay untouched)"""
    c = c.astype(float); n = len(c); e = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); W = sp.coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); W.data[:] = 1; P = sp.diags(1 / np.asarray(W.sum(1)).ravel()) @ W
    a = np.clip((c[:, 2] - 1.42) / .03, 0, 1) * np.clip((1.60 - c[:, 2]) / .04, 0, 1) * np.clip((np.abs(c[:, 0]) - .175) / .02, 0, 1) * (np.abs(c[:, 1] - .07) < .11); a = a[:, None]
    for _ in range(15): a = P @ a
    for _ in range(160): c = c + a * .6 * (P @ c - c)
    log("BODY_SOFTEN", int((a > .3).sum())); return c.astype(np.float32)
OUT["co_body"] = soften_slices(np.load(f"{W}/geo.npz")["co_body"], np.load(f"{W}/geo.npz")["f_body"])
np.savez_compressed(f"{W}/regions.npz", **OUT)
