"""world_kit.py - three-layer Cycles worlds, cheap enough for a T4. Every ENV_* mesh carries real CC0 image maps (assets/env, 1k: colour + normal + roughness).
  background = ridge line + obelisks / spires faded by view-distance haze;  midground = stone dais + displaced terrain;  foreground = out-of-focus debris at the frame edge.
Background light is baked into the shader (a fake rim from one direction), so far geometry costs no lamps and never spills on the hero."""
import bpy, bmesh, math, random
from pathlib import Path
from mathutils import Vector as V, Matrix, noise as mn
ENV = Path(__file__).resolve().parent.parent / "assets/env"
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(max(0, min(1, (x - a) / (b - a))))


def tex_mat(name, tex, tint=(1, 1, 1), gain=1.0, rough=(.35, .9), normal=.8, metal=0, haze=None, rim=None, lava=0, mix=None, two_scale=False):
    """haze = (colour, near, far) by view distance; rim = (direction, colour, strength) emissive edge light; lava = emission strength of the crack map; mix = second texture blended by big noise"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; b = nt.nodes["Principled BSDF"]; uv = N("ShaderNodeTexCoord").outputs["UV"]
    def im(t, k, vec, cs="Non-Color"): n = N("ShaderNodeTexImage"); n.image = bpy.data.images.load(str(ENV / f"{t}_{k}.jpg"), check_existing=True); n.image.colorspace_settings.name = cs; L(vec, n.inputs[0]); return n.outputs[0]
    def mx(f, a, c, mode="MIX"):
        x = N("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = mode
        for i, v in ((0, f), (6, a), (7, c)):
            if hasattr(v, "is_output"): L(v, x.inputs[i])
            else: x.inputs[i].default_value = v if i == 0 else (*v, 1)
        return x.outputs[2]
    def rg(f, a, c, d, e): x = N("ShaderNodeMapRange"); x.interpolation_type = "SMOOTHSTEP"; L(f, x.inputs[0]); [setattr(x.inputs[i + 1], "default_value", v) for i, v in enumerate((a, c, d, e))]; return x.outputs[0]
    no = N("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = .37; no.inputs["Detail"].default_value = 4; L(uv, no.inputs["Vector"]); big = no.outputs[0]
    col, nor, rgh = im(tex, "col", uv, "sRGB"), im(tex, "nor", uv), im(tex, "rgh", uv)
    if two_scale:      # the same rock again, rotated and 3.7x larger, hides the repeat
        mp = N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (.27, .27, .27); mp.inputs["Rotation"].default_value = (0, 0, .9); L(uv, mp.inputs[0]); col = mx(.45, col, im(mix or tex, "col", mp.outputs[0], "sRGB"))
    elif mix: f = rg(big, .45, .58, 0, 1); col, nor, rgh = mx(f, col, im(mix, "col", uv, "sRGB")), mx(f, nor, im(mix, "nor", uv)), mx(f, rgh, im(mix, "rgh", uv))
    var = N("ShaderNodeHueSaturation"); L(mx(1, col, tuple(t * gain for t in tint), "MULTIPLY"), var.inputs["Color"]); L(rg(big, .3, .7, .55, 1.25), var.inputs["Value"]); L(var.outputs[0], b.inputs["Base Color"])
    L(rg(rgh, .1, .9, *rough), b.inputs["Roughness"]); nm = N("ShaderNodeNormalMap"); nm.inputs[0].default_value = normal; L(nor, nm.inputs[1]); L(nm.outputs[0], b.inputs["Normal"]); b.inputs["Metallic"].default_value = metal
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); s = b.outputs[0]; em = None
    if lava: q = N("ShaderNodeMath"); q.operation = "MULTIPLY"; L(rg(big, .46, .62, 0, lava), q.inputs[0]); q.inputs[1].default_value = 1; L(im("lava", "emi", uv, "sRGB"), b.inputs["Emission Color"]); L(q.outputs[0], b.inputs["Emission Strength"])
    def add(sh, colour, f):
        e = N("ShaderNodeEmission"); e.inputs[0].default_value = (*colour, 1); L(f, e.inputs[1]); a = N("ShaderNodeAddShader"); L(sh, a.inputs[0]); L(e.outputs[0], a.inputs[1]); return a.outputs[0]
    if rim:
        d, c, k = rim; vm = N("ShaderNodeVectorMath"); vm.operation = "DOT_PRODUCT"; L(nm.outputs[0], vm.inputs[0]); vm.inputs[1].default_value = V(d).normalized(); s = add(s, c, rg(vm.outputs["Value"], .15, 1, 0, k))
    if haze:
        c, n0, n1 = haze; cd = N("ShaderNodeCameraData"); e = N("ShaderNodeEmission"); e.inputs[0].default_value = (*c, 1); ms = N("ShaderNodeMixShader"); L(rg(cd.outputs["View Distance"], n0, n1, 0, .94), ms.inputs[0]); L(s, ms.inputs[1]); L(e.outputs[0], ms.inputs[2]); s = ms.outputs[0]
    L(s, out.inputs[0]); return m


def uv_box(me, sc=1.0):
    uv = me.uv_layers.new(name="UVMap") if not me.uv_layers else me.uv_layers[0]
    for p in me.polygons:
        n = p.normal; a = max(range(3), key=lambda i: abs(n[i])); u, v = [(1, 2), (0, 2), (0, 1)][a]
        for li in p.loop_indices: c = me.vertices[me.loops[li].vertex_index].co; uv.data[li].uv = (c[u] * sc, c[v] * sc)


def add(name, bm, mat, par, sc=1.0, sm=False):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat); uv_box(me, sc); o.parent = par
    for p in me.polygons: p.use_smooth = sm
    return o


def terrain(mat, par, seed, z0=-.30, flat=4.2, amp=1.5, rmax=150):
    """polar grid: dense under the camera, sparse at the horizon"""
    bm = bmesh.new(); R = [2.6 * (rmax / 2.6) ** (i / 62) for i in range(63)]; n = 150; rows = []
    for r in R:
        row = []
        for k in range(n):
            a = math.tau * k / n; x, y = r * math.cos(a), r * math.sin(a); q = V((x * .16 + seed, y * .16, seed)); f = smooth(flat, 13, r); fine = mn.fractal(V((x * 1.7, y * 1.7, seed)), 1, 2, 4) * .035
            h = (mn.ridged_multi_fractal(q, .9, 2.1, 5, 1, 2) - 1.1) * amp * f * (.35 + .65 * smooth(8, 50, r)); front = 1 - .92 * smooth(2.5, 7, -y) * (1 - smooth(2, 9, abs(x))); row.append(bm.verts.new((x, y, z0 + fine + h * front)))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for k in range(n): bm.faces.new((a[k], b[k], b[(k + 1) % n], a[(k + 1) % n]))
    return add(f"ENV_Terrain_{par.name}", bm, mat, par, .30, True)


def dais(mat, trim, par, R=3.15):
    prof = [(0, 0), (R * .42, 0), (R * .425, -.012), (R * .44, -.012), (R * .445, 0), (R - .05, 0), (R, -.03), (R, -.13), (R + .28, -.13), (R + .33, -.16), (R + .33, -.42)]; bm = bmesh.new(); n = 96; rows = [[bm.verts.new((r * math.cos(math.tau * k / n), r * math.sin(math.tau * k / n), z)) for k in range(n)] for r, z in prof[1:]]; bm.faces.new(rows[0])
    for a, b in zip(rows, rows[1:]):
        for k in range(n): bm.faces.new((a[k], b[k], b[(k + 1) % n], a[(k + 1) % n]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = add(f"ENV_Dais_{par.name}", bm, mat, par, .55); return o


def tower(bm, x, y, z, h, r, seed, lean=0):
    """tapered, stepped monolith with set-backs and a broken crown"""
    rnd = random.Random(seed); n = rnd.choice((4, 5, 6)); lv = [(0, 1.0), (.10, .96), (.11, .84), (.46, .72), (.47, .62), (.78, .46), (.80, .36), (1.0, .05 + .2 * rnd.random())]; a0 = rnd.random() * 3; rows = []
    for t, k in lv: rows.append([bm.verts.new((x + r * k * math.cos(a0 + math.tau * i / n) + lean * t * h, y + r * k * math.sin(a0 + math.tau * i / n), z + h * t + (rnd.uniform(-.05, .05) * h if t == 1 else 0))) for i in range(n)])
    for a, b in zip(rows, rows[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(rows[-1])


def skyline(mat, par, seed, count=34, r0=11, r1=80, hk=1.0, z=-1.5, keep=lambda x, y: True):
    bm = bmesh.new(); rnd = random.Random(seed); i = 0
    while i < count:
        a = rnd.uniform(-.32 * math.pi, 1.32 * math.pi); r = r0 * (r1 / r0) ** rnd.random(); x, y = r * math.cos(a), r * math.sin(a)
        if not keep(x, y): continue
        h = (2.2 + r * .27) * rnd.uniform(.55, 1.5) * hk; tower(bm, x, y, z, h, h * rnd.uniform(.09, .17), seed * 100 + i, rnd.uniform(-.04, .04)); i += 1
    return add(f"ENV_Skyline_{par.name}", bm, mat, par, .22)


def ridge(mat, par, seed, r=105, h=15, z=-3):
    bm = bmesh.new(); n = 220; lo, mi, hi = [], [], []
    for k in range(n):
        a = math.tau * k / n; t = mn.fractal(V((math.cos(a) * 4 + seed, math.sin(a) * 4, seed)), .8, 2.1, 6); H = h * (.55 + .8 * t); c, s = math.cos(a), math.sin(a)
        lo.append(bm.verts.new((r * .8 * c, r * .8 * s, z))); mi.append(bm.verts.new((r * .9 * c, r * .9 * s, z + max(1, H) * .5 + 2 * mn.noise(V((k * .4, seed, 0)))))); hi.append(bm.verts.new((r * c, r * s, z + max(1.5, H))))
    for A, B in ((lo, mi), (mi, hi)):
        for k in range(n): bm.faces.new((A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return add(f"ENV_Ridge_{par.name}", bm, mat, par, .06)


def mist(par, colour, cards, strength=.6):
    """soft emissive cards between the layers: atmosphere without a volume"""
    m = bpy.data.materials.new(f"Mat_Mist_{par.name}"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new; tc = N("ShaderNodeTexCoord"); no = N("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 2.4; no.inputs["Detail"].default_value = 5; mp = N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (2.2, 1, 1); L(tc.outputs["UV"], mp.inputs[0]); L(mp.outputs[0], no.inputs["Vector"])
    sx = N("ShaderNodeSeparateXYZ"); L(tc.outputs["UV"], sx.inputs[0])
    def rg(f, a, b, c, d): x = N("ShaderNodeMapRange"); x.interpolation_type = "SMOOTHSTEP"; L(f, x.inputs[0]); [setattr(x.inputs[i + 1], "default_value", v) for i, v in enumerate((a, b, c, d))]; return x.outputs[0]
    def mul(a, b): x = N("ShaderNodeMath"); x.operation = "MULTIPLY"; L(a, x.inputs[0]); L(b, x.inputs[1]); return x.outputs[0]
    f = mul(mul(rg(sx.outputs[1], 0, .25, 0, 1), rg(sx.outputs[1], .25, 1, 1, 0)), mul(mul(rg(sx.outputs[0], 0, .2, 0, 1), rg(sx.outputs[0], .8, 1, 1, 0)), rg(no.outputs[0], .35, .7, .12, strength)))
    e = N("ShaderNodeEmission"); e.inputs[0].default_value = (*colour, 1); t = N("ShaderNodeBsdfTransparent"); ms = N("ShaderNodeMixShader"); L(f, ms.inputs[0]); L(t.outputs[0], ms.inputs[1]); L(e.outputs[0], ms.inputs[2]); o = N("ShaderNodeOutputMaterial"); L(ms.outputs[0], o.inputs[0])
    for i, (x, y, z, w, h, yaw) in enumerate(cards):
        me = bpy.data.meshes.new("mist"); me.from_pydata([(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h)], [], [(0, 1, 2, 3)]); u = me.uv_layers.new(name="UVMap")
        for d, c in zip(u.data, ((0, 0), (1, 0), (1, 1), (0, 1))): d.uv = c
        o = bpy.data.objects.new(f"Mist_{par.name}_{i}", me); bpy.context.scene.collection.objects.link(o); me.materials.append(m); o.parent = par; o.location = (x, y, z); o.rotation_euler = (0, 0, yaw); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False


def rock_bm(size, seed, stretch=(1, 1, 1), sub=4):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1); rnd = random.Random(seed); pl = [(V((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized(), rnd.uniform(.45, .85)) for _ in range(9)]
    for v in bm.verts:
        q = v.co.normalized()
        for n, d in pl:                                     # chiselled facets
            k = q.dot(n) * v.co.length
            if k > d: v.co -= n * (k - d) * .92
        v.co += q * (.10 * mn.fractal(q * 2.3 + V((seed, 0, 0)), 1, 2, 4)); v.co = V((v.co.x * stretch[0], v.co.y * stretch[1], v.co.z * stretch[2])) * size
    return bm


def foreground(name, par, mat, cam_m, lens, items, aspect=9 / 16, sensor=36):
    """items = [(kind, ndc_x, ndc_y, distance, size)] in the frame of one camera pose; kind rock | pillar | shard. They stay in the world, so the camera move gives real parallax."""
    hv = sensor / 2 / lens
    for i, (kind, nx, ny, d, s) in enumerate(items):
        p = cam_m @ V((nx * hv * aspect * d, ny * hv * d, -d)); bm = rock_bm(s, hash((name, i)) % 97 if False else sum(map(ord, name)) + i * 7, dict(rock=(1.2, 1, .8), pillar=(.55, .55, 16), shard=(.6, .5, 1.3))[kind]); o = add(f"ENV_FG_{name}_{i}", bm, mat, par, 1.6 / max(s, .05) * .12, True); o.location = p; o.rotation_euler = (0, 0, i * 1.7) if kind != "shard" else (i * 1.3, .6, i)
