"""npc_factory.py - chunky toy background people, made from the CC0 KayKit Adventurers parts (Kay Lousberg). Pure Blender.
  blender -b --python scripts/npc_factory.py -- build assets/npcs/npc_pack.blend
  blender -b assets/characters/hero_char.blend --python scripts/npc_factory.py -- proof OUT_DIR
In a scene script:
  import npc_factory as nf; N = nf.load_pack(["NPC_Mom", "NPC_Kid"]); nf.outfit(N["NPC_Mom"], top="#7a3b8f"); nf.play(N["NPC_Kid"], "startled_recoil", at=40, end=90)
Angles: arm = (raise, forward, yaw to front, elbow) in degrees, head = (pitch, yaw, roll); pitch < 0 looks up."""
import bpy, bmesh, sys, os, math, random
import numpy as np
from mathutils import Vector as V, Matrix, Euler
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
HERE = os.path.dirname(os.path.abspath(__file__)); SKILL = os.path.dirname(HERE); sys.path.insert(0, HERE)
BASE = os.path.join(SKILL, "assets/npcs/base"); PACK = os.path.join(SKILL, "assets/npcs/npc_pack.blend")
KEEP = ["root", "hips", "spine", "chest", "head"] + [f"{b}.{s}" for s in "lr" for b in ("upperarm", "lowerarm", "wrist", "hand", "handslot", "upperleg", "lowerleg", "foot", "toes")]
LEG = .53                       # top of the legs in the base mesh; legs are stretched below this line
# head, body, leg = which base file the part comes from; leg_k = leg stretch; h = real height in metres; colours are swappable slots
CAST = {
 "NPC_Mom":     dict(head="Rogue", body="Mage", leg="Mage", leg_k=1.55, head_k=.80, h=1.42, wear=("bun",), col=dict(skin="#e8b08c", hair="#5a2f1e", top="#d9942b", trim="#f3e3c3", pants="#33506e", shoes="#7b4028", acc="#c94f3d")),
 "NPC_Kid":     dict(head="Knight", body="Rogue", leg="Rogue", leg_k=1.12, head_k=.98, h=.98, wear=("balloon",), col=dict(skin="#f0bd98", hair="#8a5a2b", top="#2f9e8f", trim="#f2c14e", pants="#3d4a7a", shoes="#d8483a", socks="#f4efe6", acc="#d7261e")),
 "NPC_Grandpa": dict(head="Barbarian", body="Rogue", leg="Mage", leg_k=1.42, head_k=.80, h=1.38, wear=("beanie",), col=dict(skin="#dca07e", hair="#d9d4cc", top="#6b7f4a", trim="#c9b48a", pants="#5b4a3e", shoes="#3a2a22", acc="#b5402f")),
 "NPC_Scarf":   dict(head="Mage", body="Knight", leg="Mage", leg_k=1.62, head_k=.80, h=1.48, wear=("scarf",), col=dict(skin="#8d5a3c", hair="#1d1816", top="#7a4a94", trim="#5f3776", pants="#2c2f3a", shoes="#e9e4da", acc="#f0b429")),
}


# ------------------------------------------------------------------------------------------------ materials
def lin(h): return tuple((c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))) + (1,)
ROUGH = dict(skin=.52, hair=.50, top=.58, trim=.56, pants=.60, shoes=.48, socks=.60, acc=.55, eye=.45, mouth=.60)
def satin(name, slot, col):
    m = bpy.data.materials.new(f"{name}_{slot}"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = lin(col); b.inputs["Roughness"].default_value = ROUGH[slot]; b.inputs["Specular IOR Level"].default_value = .42
    if slot == "skin": b.inputs["Subsurface Weight"].default_value = 0
    m.diffuse_color = lin(col); m["npc_slot"] = slot; return m
def top_material(name, col, M):
    """shirt = one smooth mesh; collar and hem are painted by the vertex mask 'trim', seat by 'seat' (clean contour, no texture)"""
    m = M["top"]; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; prev = None
    for key in ("top", "trim", "seat"):
        r = nt.nodes.new("ShaderNodeRGB"); r.outputs[0].default_value = lin(col["pants" if key == "seat" else key]); r.name = "COL_" + ("pants" if key == "seat" else key)
        if prev is None: prev = r.outputs[0]; continue
        a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = key; c = nt.nodes.new("ShaderNodeMapRange"); c.inputs[1].default_value = .46; c.inputs[2].default_value = .54; nt.links.new(a.outputs["Fac"], c.inputs[0])
        x = nt.nodes.new("ShaderNodeMix"); x.data_type = "RGBA"; nt.links.new(c.outputs[0], x.inputs[0]); nt.links.new(prev, x.inputs[6]); nt.links.new(r.outputs[0], x.inputs[7]); prev = x.outputs[2]
    nt.links.new(prev, b.inputs["Base Color"])
def outfit(arm, **colors):
    """swap colours: outfit(npc, top="#rrggbb", hair=..., pants=..., acc=...)"""
    for m in {m for o in arm.children_recursive if o.type in ("MESH", "CURVE") for m in o.data.materials if m}:
        s = m.get("npc_slot")
        if s in colors: m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = lin(colors[s]); m.diffuse_color = lin(colors[s])
        for n in m.node_tree.nodes:
            if n.name[:4] == "COL_" and n.name[4:] in colors: n.outputs[0].default_value = lin(colors[n.name[4:]])


# ------------------------------------------------------------------------------------------------ base parts
def load_base(who):
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f"{BASE}/{who}.glb"); new = [o for o in bpy.data.objects if o not in old]; arm = next(o for o in new if o.type == "ARMATURE"); P = {}
    for o in new:
        if o.type != "MESH" or not o.name.startswith(who): continue
        k = o.name.split(".")[0].split("_")[-1]
        if k not in ("Head", "Body", "ArmLeft", "ArmRight", "LegLeft", "LegRight"): continue
        bm = bmesh.new(); bm.from_mesh(o.data); L = bm.loops.layers.uv[0]; dl = bm.verts.layers.deform.active; cell = bm.faces.layers.int.new("cell")
        for f in bm.faces: u = sum((l[L].uv for l in f.loops), V((0, 0))) / len(f.loops); f[cell] = int(u.x * 8) * 10 + int((1 - u.y) * 8)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); comp = {}; cid = 0
        for f in bm.faces:
            if f.index in comp: continue
            st = [f]; comp[f.index] = cid
            while st:
                for e in st.pop().edges:
                    for h in e.link_faces:
                        if h.index not in comp: comp[h.index] = cid; st.append(h)
            cid += 1
        n = {g.index: g.name for g in o.vertex_groups}
        P[k] = dict(v=[v.co.copy() for v in bm.verts], f=[[v.index for v in f.verts] for f in bm.faces], cell=[f[cell] for f in bm.faces], comp=[comp[f.index] for f in bm.faces], w=[{n[i]: w for i, w in v[dl].items() if w > 1e-3} for v in bm.verts]); bm.free()
    bones = {b.name: b.head_local.copy() for b in arm.data.bones}
    for o in new: bpy.data.objects.remove(o)
    return P, bones
def sel(P, keep):
    """keep only faces where keep(i) is true"""
    fi = [i for i in range(len(P["f"])) if keep(i)]; use = sorted({v for i in fi for v in P["f"][i]}); m = {v: k for k, v in enumerate(use)}
    return dict(v=[P["v"][i] for i in use], w=[P["w"][i] for i in use], f=[[m[v] for v in P["f"][i]] for i in fi], cell=[P["cell"][i] for i in fi], comp=[P["comp"][i] for i in fi])
def cut(P, z):
    """add a clean edge loop at height z so colours change on a straight line"""
    bm = bmesh.new(); vs = [bm.verts.new(v) for v in P["v"]]; L = bm.faces.layers.int.new("c")
    for f, c in zip(P["f"], P["cell"]): bm.faces.new([vs[i] for i in f])[L] = c
    bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=(0, 0, z), plane_no=(0, 0, 1)); bm.verts.index_update(); o = dict(v=[v.co.copy() for v in bm.verts], f=[[v.index for v in f.verts] for f in bm.faces], cell=[f[L] for f in bm.faces]); bm.free(); return o
def new_obj(name, vs, fs, mats, mi=None, sub=0):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in vs], [], fs); [me.materials.append(m) for m in mats]
    if mi: me.polygons.foreach_set("material_index", mi)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.update(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    if sub: subdivide(o, sub)
    return o
def apply_mods(o):
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); old = o.data; o.modifiers.clear(); o.data = me; bpy.data.meshes.remove(old)
def subdivide(o, n): m = o.modifiers.new("s", "SUBSURF"); m.levels = m.render_levels = n; apply_mods(o)
def weight(o, vs, ws, only=None):
    """copy skin weights from the base part by distance (4 nearest)"""
    kd = KDTree(len(vs)); [kd.insert(v, i) for i, v in enumerate(vs)]; kd.balance(); G = {}
    for v in o.data.vertices:
        if only: G.setdefault(only, []).append((v.index, 1)); continue
        acc = {}; tot = 0
        for _, i, d in kd.find_n(v.co, 4):
            k = 1 / (d + 1e-4)
            for b, w in ws[i].items(): acc[b] = acc.get(b, 0) + w * k
        tot = sum(acc.values()) or 1
        for b, w in acc.items(): G.setdefault(b, []).append((v.index, w / tot))
    for b, L in G.items():
        g = o.vertex_groups.new(name=b)
        for i, w in L: g.add([i], w, "REPLACE")


# ------------------------------------------------------------------------------------------------ rig
def aim_rest(b, z): b.align_roll(V(z))
LIMITS = {"hips": ((-25, 25), (-25, 25), (-15, 15)), "spine": ((-18, 22), (-20, 20), (-14, 14)), "chest": ((-18, 22), (-25, 25), (-14, 14)), "head": ((-38, 30), (-62, 62), (-22, 22)),
          "upperarm": ((-72, 88), (-75, 75), (-95, 95)), "lowerarm": ((0, 0), (-60, 60), (-135, 135)), "wrist": ((-35, 35), (-60, 60), (-40, 40)), "upperleg": ((-45, 70), (-20, 20), (-18, 18)), "lowerleg": ((-95, 0), (0, 0), (0, 0)), "foot": ((-35, 35), (-10, 10), (-12, 12))}
def make_rig(name, bones, fit):
    a = bpy.data.objects.new(name, bpy.data.armatures.new(name)); bpy.context.collection.objects.link(a); bpy.context.view_layer.objects.active = a; bpy.ops.object.select_all(action="DESELECT"); a.select_set(True); bpy.ops.object.mode_set(mode="EDIT"); E = a.data.edit_bones; H = {b: fit(p, b) for b, p in bones.items() if b in KEEP}
    par = {"hips": "root", "spine": "hips", "chest": "spine", "head": "chest"}; tail = {"root": V((0, 0, .15)), "hips": H["spine"], "spine": H["chest"], "chest": H["head"], "head": H["head"] + V((0, 0, .5))}
    for s, sg in (("l", 1), ("r", -1)):
        for c, p, t in (("upperarm", "chest", "lowerarm"), ("lowerarm", "upperarm", "wrist"), ("wrist", "lowerarm", "hand"), ("hand", "wrist", None), ("handslot", "hand", None), ("upperleg", "hips", "lowerleg"), ("lowerleg", "upperleg", "foot"), ("foot", "lowerleg", "toes"), ("toes", "foot", None)):
            k = f"{c}.{s}"; par[k] = p if p in ("chest", "hips") else f"{p}.{s}"; tail[k] = H[f"{t}.{s}"] if t else H[k] + (V((0, -.1, 0)) if c == "toes" else V((sg * .1, 0, 0)))
    for b in KEEP: e = E.new(b); e.head = H[b]; e.tail = tail[b] if (tail[b] - H[b]).length > .01 else H[b] + V((0, 0, .1))
    for b, p in par.items(): E[b].parent = E[p]
    for e in E:
        k = e.name.split(".")[0]
        if k in ("upperarm", "lowerarm", "wrist", "hand", "handslot"): e.tail.z = e.head.z; e.tail.y = e.head.y; e.align_roll(V((0, 0, 1)))
        elif k in ("foot", "toes"): e.align_roll(V((0, 0, 1)))
        else: e.align_roll(V((0, -1, 0)))
        e.use_deform = k not in ("root", "handslot")
    bpy.ops.object.mode_set(mode="OBJECT")
    for b in a.pose.bones:
        b.rotation_mode = "XYZ"; L = LIMITS.get(b.name.split(".")[0])
        if not L: continue
        c = b.constraints.new("LIMIT_ROTATION"); c.owner_space = "LOCAL"; c.use_transform_limit = True
        for ax, (lo, hi) in zip("xyz", L): setattr(c, f"use_limit_{ax}", True); setattr(c, f"min_{ax}", math.radians(lo)); setattr(c, f"max_{ax}", math.radians(hi))
    return a


# ------------------------------------------------------------------------------------------------ one person
def build(name, B):
    C = CAST[name]; col = C["col"]; lk = C["leg_k"]; hk = C["head_k"]; up = LEG * (lk - 1); neck = 1.24
    def fit(p, b=""):                                                    # same reshaping for bones and vertices
        return V((p.x, p.y, p.z * lk if p.z < LEG else p.z + up))
    def fit_head(p): q = V((p.x * hk, p.y * hk, neck + (p.z - neck) * hk + .02)); return V((q.x, q.y, q.z + up))
    cl = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(cl); bpy.context.view_layer.active_layer_collection = bpy.context.view_layer.layer_collection.children[name]
    M = {s: satin(name, s, c) for s, c in dict(col, eye="#17181c", mouth="#5b1f1c").items()}; top_material(name, col, M); arm = make_rig(name, B[C["head"]][1], fit); parts = []
    def add(o, bone=None): o.parent = arm; m = o.modifiers.new("Armature", "ARMATURE"); m.object = arm; parts.append(o); return o
    # head: skin, hair, dot eyes, brows (loose parts, so shape keys can move them)
    P = B[C["head"]][0]["Head"]; P = sel(P, lambda i: P["cell"][i] // 10 not in ((2, 3) if C["head"] in ("Rogue", "Mage") else (3,))); sz = {}
    if C["head"] in ("Rogue", "Mage"): K = B["Knight"][0]["Head"]; K = sel(K, lambda i: K["cell"][i] // 10 == 2); n0 = len(P["v"]); P = dict(v=P["v"] + [v + V((0, .004, 0)) for v in K["v"]], w=P["w"] + K["w"], f=P["f"] + [[i + n0 for i in f] for f in K["f"]], cell=P["cell"] + K["cell"], comp=P["comp"] + [c + 1000 for c in K["comp"]])
    for i, c in enumerate(P["comp"]): sz.setdefault(c, []).append(i)
    kind = {}
    for c, F in sz.items():
        ce = [P["cell"][i] // 10 for i in F]; vs = {v for i in F for v in P["f"][i]}; mid = sum((P["v"][v] for v in vs), V()) / len(vs)
        kind[c] = "eye" if ce.count(2) > len(ce) / 2 else "brow" if len(F) < 110 and ce.count(1) > len(ce) / 2 and mid.y < -.2 else "main" if len(F) > 300 else "bit"
    slot = [("eye" if kind[c] == "eye" else "hair" if k // 10 == 1 else "skin") for c, k in zip(P["comp"], P["cell"])]; order = ["skin", "hair", "eye"]
    head = new_obj(name + "_Head", P["v"], P["f"], [M[s] for s in order], [order.index(s) for s in slot]); at = head.data.attributes.new("part", "INT", "FACE"); at.data.foreach_set("value", [{"main": 0, "bit": 0, "eye": 1, "brow": 2}[kind[c]] for c in P["comp"]]); subdivide(head, 1)
    me = head.data; part = [0] * len(me.vertices); pa = me.attributes["part"].data
    for p in me.polygons:
        for v in p.vertices: part[v] = max(part[v], pa[p.index].value)
    bvh = BVHTree.FromPolygons(P["v"], [f for f, c in zip(P["f"], P["comp"]) if kind[c] == "main"])
    co = [v.co.copy() for v in me.vertices]; grp = {}
    for i, c in enumerate(co):
        if part[i]: grp.setdefault((part[i], c.x > 0), []).append(i)
    ctr = {k: sum((co[i] for i in I), V()) / len(I) for k, I in grp.items()}
    for (k, l), I in grp.items():                                         # friendly face: brows up and inner ends lifted, eyes a little bigger and rounder
        s = 1 if l else -1; m = ctr[(k, l)]
        for i in I:
            d = co[i] - m
            if k == 2: a = math.radians(13 * s); d = V((d.x * .86, d.y, d.z * .72)); co[i] = m + V((d.x * math.cos(a) + d.z * math.sin(a), d.y, -d.x * math.sin(a) + d.z * math.cos(a))) + V((0, -.004, .045))
            else: co[i] = m + V((d.x * 1.12, d.y * 1.05, d.z * 1.06))
    for i, c in enumerate(co): me.vertices[i].co = fit_head(c)
    def key(n, fn):
        if not me.shape_keys: head.shape_key_add(name="Basis")
        k = head.shape_key_add(name=n); k.value = 0
        for (g, l), I in grp.items():
            for i in I: k.data[i].co = fit_head(fn(g, l, co[i], ctr[(g, l)]))
    def on_face(c, d): return V((c.x + d.x, c.y + d.y, c.z + d.z))
    key("startled", lambda g, l, c, m: c + V((0, -.012, .075)) if g == 2 else m + V(((c.x - m.x) * 1.28, (c.y - m.y) * 1.1, (c.z - m.z) * 1.30)))
    key("blink", lambda g, l, c, m: c + V((0, 0, -.02)) if g == 2 else V((c.x, c.y, m.z + (c.z - m.z) * .12)))
    for n, d in (("gaze_left", (.045, .010, 0)), ("gaze_right", (-.045, .010, 0)), ("gaze_up", (0, .012, .045)), ("gaze_down", (0, 0, -.04))): key(n, lambda g, l, c, m, d=V(d): c + (d if g == 1 else V((0, 0, d.z * .5))))
    weight(head, [], [], "head"); add(head)
    # mouth: small smile that closes, round O that opens with 'startled'
    def front(x, z): h = bvh.ray_cast(V((x, -2, z)), V((0, 1, 0)))[0]; return h.y if h else -.45
    beard = C["head"] == "Barbarian"; mz = 1.425 if not beard else 1.40; vs, fs = [], []; n = 13; R = .0125
    if not beard:
        for a in range(n):
            t = a / (n - 1) * 2 - 1; x = t * .085; z = mz - .030 * (1 - t * t); r = R * (1 - .55 * t ** 4); y = front(x, z) - .002
            for b in range(8): g = b * math.tau / 8; vs.append(V((x, y + r * .8 * math.cos(g), z + r * math.sin(g))))
        fs = [[a * 8 + b, a * 8 + (b + 1) % 8, a * 8 + 8 + (b + 1) % 8, a * 8 + 8 + b] for a in range(n - 1) for b in range(8)] + [list(range(8))[::-1], list(range(len(vs) - 8, len(vs)))]
    ns = len(vs); oc = V((0, front(0, mz - .02) + .012, mz - .025)); no = 14
    for a in range(1, 7):
        for b in range(no): p = a * math.pi / 7; g = b * math.tau / no; vs.append(oc + V((.052 * math.sin(p) * math.cos(g), .030 * math.cos(p), .066 * math.sin(p) * math.sin(g))))
    fs += [[ns + a * no + b, ns + a * no + (b + 1) % no, ns + a * no + no + (b + 1) % no, ns + a * no + no + b] for a in range(5) for b in range(no)] + [[ns + b for b in range(no)], [ns + 5 * no + b for b in range(no)][::-1]]
    mouth = new_obj(name + "_Mouth", [fit_head(v if i < ns else oc + V((0, .06, 0)) + (v - oc) * .02) for i, v in enumerate(vs)], fs, [M["mouth"]]); mouth.shape_key_add(name="Basis"); k = mouth.shape_key_add(name="startled")
    for i, v in enumerate(vs): k.data[i].co = fit_head(v if i >= ns else V((v.x * .3, v.y + .05, mz)))
    weight(mouth, [], [], "head"); add(mouth)
    # body: belt, buckle and pouches taken off, remeshed into one soft shirt
    P = B[C["body"]][0]["Body"]; cn = {}
    for c in P["comp"]: cn[c] = cn.get(c, 0) + 1
    P = sel(P, lambda i: cn[P["comp"][i]] > 300); vs = [v.copy() for v in P["v"]]; Z = np.array([v.z for v in vs]); Rr = np.array([math.hypot(v.x, v.y) for v in vs]); cs = {"Mage": (5, 7, 2, 3, 4), "Rogue": (5, 6, 3, 7), "Knight": (6, 7, 0, 1)}[C["body"]]; plain = np.zeros(len(vs), bool)
    for f, c in zip(P["f"], P["cell"]):
        if c // 10 not in cs or (C["body"] == "Mage" and c == 72): plain[f] = True
    zs = np.linspace(Z.min(), Z.max(), 24); prof = []
    for z in zs: q = Rr[(abs(Z - z) < .05) & plain & (Rr > .12)]; prof.append(np.median(q) if len(q) > 3 else np.nan)
    prof = np.array(prof); ok = ~np.isnan(prof); prof = np.interp(zs, zs[ok], prof[ok]); q = zs < .80; prof[q] = np.maximum(np.interp(zs[q], [zs[0], .80], [np.median(prof[q]) * 1.03, np.interp(.80, zs, prof)]), 0)
    for v in vs:
        r = math.hypot(v.x, v.y); m = float(np.interp(v.z, zs, prof)) * 1.0
        if v.z < 1.0 and (r > m or (r > m * .80 and v.z > zs[0] + .04)): v.x *= m / r; v.y *= m / r
    bm = bmesh.new(); bv = [bm.verts.new(v) for v in vs]; bm.verts.index_update()
    for f in P["f"]:
        try: bm.faces.new([bv[i] for i in f])
        except ValueError: pass
    bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=(0, 0, zs[0] + .085), plane_no=(0, 0, 1), clear_inner=True)      # straight hem
    bmesh.ops.holes_fill(bm, edges=bm.edges, sides=0); bmesh.ops.triangulate(bm, faces=bm.faces); me0 = bpy.data.meshes.new(name + "_Body"); bm.to_mesh(me0); bm.free(); body = bpy.data.objects.new(name + "_Body", me0); cl.objects.link(body)
    m = body.modifiers.new("r", "REMESH"); m.mode = "VOXEL"; m.voxel_size = .019; m.use_smooth_shade = True; s = body.modifiers.new("s", "SMOOTH"); s.factor = .5; s.iterations = 26; apply_mods(body); me = body.data; me.materials.clear(); me.materials.append(M["top"])
    tree = BVHTree.FromPolygons(vs, P["f"]); collar = {"Mage": (), "Rogue": (12, 13), "Knight": ()}[C["body"]]; zc = {"Mage": 1.17, "Rogue": 9, "Knight": 1.17}[C["body"]]; lo = min(v.co.z for v in me.vertices); T = np.zeros(len(me.vertices)); Q = np.zeros(len(me.vertices)); nb = [[] for _ in me.vertices]
    for e in me.edges: a, b = e.vertices; nb[a].append(b); nb[b].append(a)
    for v in me.vertices:
        h = tree.find_nearest(v.co); T[v.index] = float(h[2] is not None and P["cell"][h[2]] in collar) or max(0, min(1, .5 + (v.co.z - zc) * 12)); T[v.index] = max(T[v.index], max(0, min(1, .5 + (lo + .085 - v.co.z) * 12))); Q[v.index] = max(0, min(1, .5 + (lo + .022 - v.co.z) * 14))
    for _ in range(4): T = np.array([.4 * T[i] + .6 * T[n].mean() if n else T[i] for i, n in enumerate(nb)])
    for n, D in (("trim", T), ("seat", Q)): a = me.attributes.new(n, "FLOAT", "POINT"); a.data.foreach_set("value", D.astype(np.float32))
    weight(body, P["v"], P["w"])
    for v in me.vertices: v.co = fit(v.co) if v.co.z >= LEG else V((v.co.x, v.co.y, v.co.z + up))
    add(body)
    # arms (plain sleeve with cuff, mitten hand + thumb) and legs
    for S, s in (("Left", "l"), ("Right", "r")):
        P = B["Mage"][0]["Arm" + S]; sg = 1 if s == "l" else -1; order = ["top", "trim", "skin"]; sl = ["skin" if c // 10 == 7 else "trim" if c // 10 == 4 else "top" for c in P["cell"]]
        o = new_obj(f"{name}_Arm.{s}", P["v"], P["f"], [M[x] for x in order], [order.index(x) for x in sl]); subdivide(o, 1); weight(o, P["v"], P["w"])
        for n in ("trim", "seat"): o.data.attributes.new(n, "FLOAT", "POINT")
        for v in o.data.vertices: v.co = fit(v.co)
        add(o); bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1); t = bpy.context.object; t.name = f"{name}_Thumb.{s}"; t.data.materials.append(M["skin"]); t.data.polygons.foreach_set("use_smooth", [True] * len(t.data.polygons)); hc = V((sg * .845, -.118, 1.120 + up)); rot = Euler((0, 0, sg * math.radians(-24))).to_matrix()
        for v in t.data.vertices: v.co = hc + rot @ V((v.co.x * .078, v.co.y * .040, v.co.z * .044))
        weight(t, [], [], f"hand.{s}"); add(t)
        P0 = B[C["leg"]][0]["Leg" + S]; P = cut(P0, .150); order = ["pants", "shoes", "skin"] + (["socks"] if "socks" in col else []); sl = []
        for f, c in zip(P["f"], P["cell"]):
            z = sum(P["v"][i].z for i in f) / len(f); sl.append("shoes" if z < .150 else ("skin" if c == 1 else "socks" if c // 10 == 3 else "pants") if C["leg"] == "Rogue" else "pants")
        o = new_obj(f"{name}_Leg.{s}", P["v"], P["f"], [M[x] for x in order], [order.index(x) for x in sl]); subdivide(o, 1); weight(o, P0["v"], P0["w"])
        for v in o.data.vertices: v.co = fit(v.co)
        add(o)
    for w in C["wear"]: WEAR[w](arm, name, M, dict(bvh=bvh, fit=fit, fit_head=fit_head, up=up, add=add))
    top = max((o.matrix_world @ v.co).z for o in parts if o.name.startswith((name + "_Head", name + "_Arm", name + "_Leg")) for v in o.data.vertices); k = C["h"] / top; arm.scale = (k,) * 3
    arm["character_asset"] = "npc_pack"; arm["npc"] = name; arm["height_m"] = C["h"]; arm["license"] = "CC0 base: KayKit Adventurers 1.0, Kay Lousberg"; cl["npc"] = name
    print("NPC", name, "tris~", sum(len(o.data.polygons) for o in parts if o.type == "MESH") * 2, "h", C["h"]); return arm


# ------------------------------------------------------------------------------------------------ accessories (wear slots)
def grid(name, F, nu, nv, mat, close=True):
    vs = [F(i, j) for i in range(nu) for j in range(nv)]; fs = [[i * nv + j, i * nv + (j + 1) % nv, (i + 1) * nv + (j + 1) % nv, (i + 1) * nv + j] for i in range(nu - 1) for j in range(nv if close else nv - 1)]
    return new_obj(name, vs, fs, [mat])
def beanie(arm, name, M, X):
    c = V((0, .0, 1.66)); n = 72; m = 20
    def skull(d): h = X["bvh"].ray_cast(c + d * 3, -d)[0]; return (h - c).length if h else .5
    def F(i, j):
        g = j * math.tau / n; e0 = math.radians(20 - 17 * (.5 + .5 * math.sin(g)));  t = i / (m - 1)                     # rim: higher at the front, lower at the back
        if t < .28: u = t / .28; e = e0 + math.radians(17) * u; off = .045 + .040 * math.sin(math.pi * min(1, u * 1.02)) + .007 * math.sin(g * 30)
        else: u = (t - .28) / .72; e = e0 + math.radians(17) + (math.pi / 2 - e0 - math.radians(17)) * u; off = .040 + .055 * u ** 2
        d = V((math.cos(e) * math.cos(g), math.cos(e) * math.sin(g), math.sin(e))); return X["fit_head"](c + d * (skull(d) + off))
    o = grid(name + "_Beanie", F, m, n, M["acc"]); weight(o, [], [], "head"); X["add"](o); bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=.095, location=X["fit_head"](V((0, 0, 1.66 + skull(V((0, 0, 1))) + .14)))); p = bpy.context.object; p.name = name + "_Pompom"
    loc = p.location.copy(); [setattr(v, "co", v.co + loc) for v in p.data.vertices]; p.location = (0, 0, 0); p.data.materials.append(M["trim"]); p.data.polygons.foreach_set("use_smooth", [True] * len(p.data.polygons)); weight(p, [], [], "head"); X["add"](p); [p.data.attributes.new(a, "FLOAT", "POINT") for a in ("trim", "seat")]
def scarf(arm, name, M, X):
    up = X["up"]; n = 56; k = 14
    def F(i, j): g = i / (n - 1) * math.tau; a = j * math.tau / k; r = .092 + .010 * math.sin(3 * g + 1); R = .275 + r * math.cos(a); return V((R * math.cos(g), R * math.sin(g) * 1.02 - .01, 1.215 + up + r * .85 * math.sin(a) + .02 * math.sin(g)))
    o = grid(name + "_Scarf", F, n, k, M["acc"]); weight(o, [], [], "chest"); X["add"](o)
    for q, (x, L, tw) in enumerate(((.07, .44, .05), (.15, .32, .07))):                                                    # two soft tails lying on the chest
        def T(i, j, x=x, L=L, tw=tw):
            u = i / 29; t = .5 - .5 * math.cos(math.pi * u); a = j * math.tau / 24; w = .070 + .012 * t; e = max(.02, 1 - abs(2 * u - 1) ** 6) ** .5; z = 1.21 - L * t; y = -.345 - .075 * min(1, t * 2.2) ** .8 - .022 * q; return V((x + tw * t + w * e * math.cos(a), y + .036 * e * math.sin(a), z + up))
        o = grid(f"{name}_ScarfTail{q}", T, 30, 24, M["acc"]); weight(o, [], [], "chest"); X["add"](o)
def bun(arm, name, M, X):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=18, radius=1); o = bpy.context.object; o.name = name + "_Bun"; o.data.materials.append(M["hair"]); o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons)); c = V((0, .30, 2.17))
    for v in o.data.vertices: a = math.atan2(v.co.y, v.co.x); k = 1 + .035 * math.sin(4 * a + 5 * v.co.z); v.co = X["fit_head"](c + V((v.co.x * .185 * k, v.co.y * .185 * k, v.co.z * .165)))
    weight(o, [], [], "head"); X["add"](o)
    def F(i, j): g = i / 35 * math.tau; a = j * math.tau / 10; R = .135 + .030 * math.cos(a); p = Matrix.Rotation(math.radians(-32), 3, "X") @ V((R * math.cos(g), R * math.sin(g), .030 * math.sin(a))); return X["fit_head"](V((0, .225, 2.065)) + p)
    b = grid(name + "_HairTie", F, 36, 10, M["acc"]); weight(b, [], [], "head"); X["add"](b)
def balloon(arm, name, M, X):
    """hangs on an upright empty that follows the left hand, so it never tips over with the arm"""
    e = bpy.data.objects.new(name + "_BalloonHold", None); bpy.context.collection.objects.link(e); e.parent = arm; e.empty_display_size = .05; c = e.constraints.new("COPY_LOCATION"); c.target = arm; c.subtarget = "handslot.l"; H = 1.62; R = .34
    def F(i, j): t = i / 23; a = t * math.pi; g = j * math.tau / 32; r = R * math.sin(a) * (1 - .16 * max(0, math.cos(math.pi - a)) ** 1.5); z = -R * 1.14 * math.cos(a); r = max(r, .0005); return V((r * math.cos(g), r * math.sin(g), H + R * 1.14 + z)) + V((.16, 0, 0))
    b = grid(name + "_Balloon", F, 24, 32, M["acc"]); b.parent = e; bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=.045, radius2=.008, depth=.07, location=(0, 0, 0)); k = bpy.context.object; k.name = name + "_BalloonKnot"; k.data.materials.append(M["acc"]); k.parent = e; k.location = (.16, 0, H - .020)
    cu = bpy.data.curves.new(name + "_String", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = .0065; s = cu.splines.new("BEZIER"); s.bezier_points.add(2)
    for p, q in zip(s.bezier_points, ((0, 0, -.10), (.02, .015, .75), (.16, 0, H - .04))): p.co = q; p.handle_left_type = p.handle_right_type = "AUTO"
    w = satin(name, "socks", "#f4efe6"); w["npc_slot"] = "string"; cu.materials.append(w); o = bpy.data.objects.new(name + "_String", cu); bpy.context.collection.objects.link(o); o.parent = e
WEAR = dict(beanie=beanie, scarf=scarf, bun=bun, balloon=balloon)


# ------------------------------------------------------------------------------------------------ acting
def A(l, r=None):
    """arms: (raise, forward, yaw to front, elbow[, wrist]) for left and right"""
    o = {}
    for s, sg, a in (("l", 1, l), ("r", -1, r or l)): o[f"upperarm.{s}"] = (a[0], -sg * a[1], -sg * a[2]); o[f"lowerarm.{s}"] = (0, 0, -sg * a[3]); o[f"wrist.{s}"] = (a[4] if len(a) > 4 else 0, 0, 0)
    return o
def G(l, r=None):
    """legs: (forward, knee, out)"""
    o = {}
    for s, sg, a in (("l", 1, l), ("r", -1, r or l)): o[f"upperleg.{s}"] = (a[0], 0, sg * a[2]); o[f"lowerleg.{s}"] = (-a[1], 0, 0); o[f"foot.{s}"] = (a[1] - a[0], 0, 0)
    return o
def P_(arms, legs, head=(0, 0, 0), chest=(0, 0, 0), hips=(0, 0, 0), spine=(0, 0, 0), face=None): return dict(bones={**A(*arms), **G(*legs), "head": head, "chest": chest, "hips": hips, "spine": spine}, face=face or {})
HOLD = (-32, 18, 25, 78)                                                  # arm that holds the balloon string
REST = P_([(-61, 6, 0, 16)], [(0, 0, 3)])
PRESETS = {
 "idle_look": REST,
 "point_up_awe": P_([(-46, 10, 20, 62), (60, 0, 14, 6)], [(-4, 0, 4), (6, 4, 4)], head=(-26, -10, 4), chest=(-7, -6, 0), spine=(-4, 0, 0), face=dict(startled=.85, gaze_up=1)),
 "walk_stroll": REST,
 "startled_recoil": P_([(-14, 8, 58, 98, 18), (-8, 8, 62, 104, 18)], [(10, 22, 7), (-14, 14, 7)], head=(-9, 0, -4), chest=(-11, 0, 0), spine=(-7, 0, 0), hips=(-4, 0, 0), face=dict(startled=1)),
}
def blend(a, b, u): z = (0, 0, 0); return dict(bones={k: tuple(x + (y - x) * u for x, y in zip(a["bones"].get(k, z), b["bones"].get(k, z))) for k in {*a["bones"], *b["bones"]}}, face={k: max(0, min(1, a["face"].get(k, 0) + (b["face"].get(k, 0) - a["face"].get(k, 0)) * u)) for k in {*a["face"], *b["face"]}})
def tweak(p, **k): return dict(bones={**p["bones"], **k.get("bones", {})}, face={**p["face"], **k.get("face", {})})
def carry(arm, p):
    """keep the balloon hand up in every pose"""
    if not any(o.name.startswith(arm["npc"] + "_BalloonHold") for o in arm.children): return p
    return tweak(p, bones={k: v for k, v in A(HOLD).items() if k.endswith(".l")})
def pose(arm, p, frame=None):
    p = carry(arm, PRESETS[p] if isinstance(p, str) else p)
    for b, v in p["bones"].items():
        L = LIMITS.get(b.split(".")[0]); v = [max(lo, min(hi, x)) for x, (lo, hi) in zip(v, L)] if L else v; b = arm.pose.bones[b]; b.rotation_euler = [math.radians(x) for x in v]        # overshoot stays inside the joint limits
        if frame is not None: b.keyframe_insert("rotation_euler", frame=frame)
    for o in arm.children:
        if o.type == "MESH" and o.data.shape_keys:
            for k in o.data.shape_keys.key_blocks[1:]:
                k.value = p["face"].get(k.name, 0)
                if frame is not None: k.keyframe_insert("value", frame=frame)
    bpy.context.view_layer.update(); L = [arm.pose.bones[f"{b}.{s}"].head.z - arm.data.bones[f"{b}.{s}"].head_local.z for s in "lr" for b in ("foot", "toes")]; r = arm.pose.bones["root"]; dz = min(L); r.location = r.bone.matrix_local.to_3x3().inverted() @ (r.bone.matrix_local.to_3x3() @ r.location - V((0, 0, dz)))     # plant the lower foot
    if frame is not None: r.keyframe_insert("location", frame=frame)
def look(arm, p, target, k=1):
    """turn the head and the eyes to a world point; the chest follows by a third"""
    import rig_and_anim as rg
    yaw, pitch = rg.gaze_angles(arm, "head", target); f = {"gaze_left": max(0, min(1, yaw / 25)), "gaze_right": max(0, min(1, -yaw / 25)), "gaze_up": max(0, min(1, -pitch / 18)), "gaze_down": max(0, min(1, pitch / 18))}
    c = p["bones"].get("chest", (0, 0, 0)); y = max(-58, min(58, yaw * k)); return tweak(p, bones={"head": (max(-36, min(28, pitch * k)), y * .7, 0), "chest": (c[0], c[1] + y * .3, c[2])}, face=f)
def play(arm, preset, f0=1, at=None, end=60, target=None, base=None):
    """key one preset. idle_look / walk_stroll loop from f0 to end; the two reactions use rig_and_anim.reaction() (anticipation, hit, hold, settle) at frame `at`"""
    import rig_and_anim as rg
    rnd = random.Random(arm["npc"]); ph = rnd.random() * math.tau; b0 = base or REST
    if preset == "idle_look":
        for f in range(f0, end + 1, 6): t = f / 30; s = math.sin(t * 1.1 + ph); e = math.sin((t + .1) * 1.1 + ph); pose(arm, tweak(b0, bones={"head": (2 * math.sin(t * 1.7), 24 * s, 3 * s), "chest": (1.4 * math.sin(t * 2), 5 * s, 0)}, face={"gaze_left": max(0, e), "gaze_right": max(0, -e), "blink": float((f // 6 + int(ph * 3)) % 13 == 0)}), f)
    elif preset == "walk_stroll":
        for f in range(f0, end + 1, 3):
            w = (f - f0) / 32 * math.tau; s, c = math.sin(w), math.cos(w); pose(arm, dict(bones={**A((-56, 22 * -s, 0, 20), (-56, 22 * s, 0, 20)), **G((24 * s, 10 + 26 * max(0, c), 2), (-24 * s, 10 + 26 * max(0, -c), 2)), "chest": (3, 5 * s, 0), "hips": (0, -4 * s, 2 * c), "head": (0, 3 * math.sin(w / 2), 1.5 * s)}, face={}), f)
    else:
        hit = PRESETS[preset]; hit = look(arm, hit, target) if target is not None else hit
        for f, u in rg.reaction(at or f0 + 12, end): pose(arm, blend(b0, hit, u), f)


# ------------------------------------------------------------------------------------------------ pack
def load_pack(names=None):
    with bpy.data.libraries.load(PACK, link=False) as (s, d): d.collections = [c for c in s.collections if c.startswith("NPC_") and (not names or c in names)]
    out = {}
    for c in d.collections: bpy.context.scene.collection.children.link(c); a = next(o for o in c.objects if o.type == "ARMATURE"); out[a["npc"]] = a
    return out
def build_pack(path):
    bpy.ops.wm.read_factory_settings(use_empty=True); B = {w: load_base(w) for w in ("Rogue", "Mage", "Knight", "Barbarian")}
    for i, n in enumerate(CAST): a = build(n, B); a.location.x = (i - 1.5) * 1.3; pose(a, "idle_look")
    for _ in range(3): bpy.ops.outliner.orphans_purge(do_recursive=True)
    os.makedirs(os.path.dirname(path), exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path), compress=True); print("PACK_OK", path)


if __name__ == "__main__" and "--" in sys.argv:
    av = sys.argv[sys.argv.index("--") + 1:]
    if av[0] == "build": build_pack(av[1])
    elif av[0] == "proof": import npc_proof; npc_proof.run(av[1], *av[2:])
