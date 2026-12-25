"""Shared builders. All coordinates are in viewer space: x right, y up, z toward the camera."""
import math, os, sys
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

SK = os.environ.get("BSKILLS", "/root/work/skills")
for s in ("blender-core", "blender-hardsurface-modeling", "blender-pbr-materials", "blender-texture-baking"):
    sys.path.insert(0, f"{SK}/{s}/scripts")
import apply_stack, bake_maps, build_pbr_material  # noqa: E402

PH = "/tmp/polyhaven_cache"
FONT = next((f for f in ("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
                         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf") if os.path.exists(f)), None)


def V(p):
    return Vector((p[0], -p[2], p[1]))


def lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)


# ---------- materials (procedural or CC0 maps; always baked before export) ----------
def paint(name, color, rough=.45, metal=0.0, vary=.16, scale=9.0, bump=.12):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    N = nt.nodes.new
    co, no, fine = N("ShaderNodeTexCoord"), N("ShaderNodeTexNoise"), N("ShaderNodeTexNoise")
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = scale, 6
    fine.inputs["Scale"].default_value, fine.inputs["Detail"].default_value = scale * 9, 4
    ramp, rr, bp = N("ShaderNodeValToRGB"), N("ShaderNodeMapRange"), N("ShaderNodeBump")
    c = lin(color)
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .3, .72
    ramp.color_ramp.elements[0].color = (*[x * (1 - vary) for x in c], 1)
    ramp.color_ramp.elements[1].color = (*[min(1, x * (1 + vary * .6)) for x in c], 1)
    rr.inputs["From Min"].default_value, rr.inputs["From Max"].default_value = .3, .7
    rr.inputs["To Min"].default_value, rr.inputs["To Max"].default_value = max(.05, rough - .07), min(1, rough + .07)
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = bump, .01
    L = nt.links.new
    L(co.outputs["Object"], no.inputs["Vector"]); L(co.outputs["Object"], fine.inputs["Vector"])
    L(no.outputs[0], ramp.inputs[0]); L(ramp.outputs[0], b.inputs["Base Color"])
    L(fine.outputs[0], rr.inputs["Value"]); L(rr.outputs[0], b.inputs["Roughness"])
    L(fine.outputs[0], bp.inputs["Height"]); L(bp.outputs[0], b.inputs["Normal"])
    b.inputs["Metallic"].default_value = metal
    return m


def cc0(name, tex, tint=None, tile=1.0, metal=None, gain=1.0):
    """CC0 Poly Haven maps through build_pbr_material, optionally recoloured."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    d = f"{PH}/{tex}/textures/{tex}_"
    files = [d + s for s in ("Diffuse_1k.jpg", "nor_gl_1k.jpg", "arm_1k.jpg") if os.path.exists(d + s)]
    if len(files) < 3:
        alt = [f"{PH}/{tex}/textures/{f}" for f in os.listdir(f"{PH}/{tex}/textures")]
        files += [f for f in alt if any(k in f.lower() for k in ("_col", "diff")) and f not in files][:1]
    build_pbr_material.run(name=name, textures=files, tile=tile)
    m = bpy.data.materials[name]
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    if tint and b.inputs["Base Color"].is_linked:
        src = b.inputs["Base Color"].links[0].from_socket
        hs = nt.nodes.new("ShaderNodeHueSaturation")
        hs.inputs["Saturation"].default_value, hs.inputs["Value"].default_value = 0, 1.7 * gain
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
        mx.inputs["Factor"].default_value = 1
        cs = [s for s in mx.inputs if s.type == "RGBA"]
        nt.links.new(src, hs.inputs["Color"]); nt.links.new(hs.outputs[0], cs[0])
        cs[1].default_value = (*lin(tint), 1)
        nt.links.new([s for s in mx.outputs if s.type == "RGBA"][0], b.inputs["Base Color"])
    elif tint:      # map set ships without a colour map: noise-varied tint
        no, mp = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeValToRGB")
        no.inputs["Scale"].default_value = 14
        for e, k in zip(mp.color_ramp.elements, (.78, 1.15)):
            e.color = (*[min(1, x * k) for x in lin(tint)], 1)
        nt.links.new(no.outputs[0], mp.inputs[0]); nt.links.new(mp.outputs[0], b.inputs["Base Color"])
    if metal is not None:
        for l in list(b.inputs["Metallic"].links):
            nt.links.remove(l)
        b.inputs["Metallic"].default_value = metal
    return m


# ---------- geometry ----------
PARTS = {}      # group -> [object names]
HARD = {}       # group -> [names that get the bevel stack]
_g = ["x"]


def group(n):
    _g[0] = n
    PARTS.setdefault(n, []); HARD.setdefault(n, [])


def _add(me, mat, smooth=False, hard=False, name="p"):
    ob = bpy.data.objects.new(f"{_g[0]}_{name}_{len(PARTS[_g[0]]):03d}", me)
    bpy.context.collection.objects.link(ob)
    me.materials.clear(); me.materials.append(mat)
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    PARTS[_g[0]].append(ob.name)
    if hard:
        HARD[_g[0]].append(ob.name)
    return ob


def _bm(fn, mat, xf=None, **k):
    bm = bmesh.new(); fn(bm)
    if xf is not None:
        bmesh.ops.transform(bm, matrix=xf, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("m"); bm.to_mesh(me); bm.free()
    return _add(me, mat, **k)


def rotm(r):
    """three-space euler (deg, XYZ) -> blender matrix"""
    rx, ry, rz = [math.radians(a) for a in r]
    return Matrix.Rotation(rx, 4, "X") @ Matrix.Rotation(ry, 4, "Z") @ Matrix.Rotation(-rz, 4, "Y")


def box(c, s, mat, r=(0, 0, 0), hard=True):
    xf = Matrix.Translation(V(c)) @ rotm(r) @ Matrix.Diagonal((s[0], s[2], s[1], 1))
    return _bm(lambda b: bmesh.ops.create_cube(b, size=1), mat, xf, hard=hard, name="box")


def cyl(p, q, r1, mat, r2=None, seg=24, smooth=True):
    a, b = V(p), V(q)
    d = b - a
    xf = Matrix.Translation((a + b) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    ob = _bm(lambda m: bmesh.ops.create_cone(m, cap_ends=True, segments=seg, radius1=r1,
             radius2=r1 if r2 is None else r2, depth=d.length), mat, xf, name="cyl")
    if smooth:
        for f in ob.data.polygons:
            f.use_smooth = len(f.vertices) == 4
    return ob


def ball(c, r, mat, seg=24, s=(1, 1, 1), rot=(0, 0, 0)):
    xf = Matrix.Translation(V(c)) @ rotm(rot) @ Matrix.Diagonal((s[0], s[2], s[1], 1))
    return _bm(lambda b: bmesh.ops.create_uvsphere(b, u_segments=seg, v_segments=max(8, seg // 2), radius=r), mat, xf,
               smooth=True, name="ball")


def tube(pts, r, mat, closed=False, res=4, smooth=True, taper=None):
    cu = bpy.data.curves.new("c", "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = r, res, True
    sp = cu.splines.new("NURBS" if len(pts) > 2 and smooth else "POLY")
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (*V(p), 1)
        sp.points[i].radius = 1 if taper is None else 1 + (taper - 1) * i / (len(pts) - 1)
    sp.use_cyclic_u, sp.use_endpoint_u = closed, not closed
    if sp.type == "NURBS":
        sp.order_u, sp.resolution_u = 4, 6
    ob = bpy.data.objects.new("c", cu); bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob)
    return _add(me, mat, smooth=True, name="tube")


def ring(c, R, r, mat, axis="z", n=40, sx=1, sy=1):
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        u, v = math.cos(a) * R * sx, math.sin(a) * R * sy
        pts.append({"z": (c[0] + u, c[1] + v, c[2]), "y": (c[0] + u, c[1], c[2] + v), "x": (c[0], c[1] + u, c[2] + v)}[axis])
    return tube(pts, r, mat, closed=True, res=3)


def lathe(prof, mat, origin=(0, 0, 0), axis="y", seg=48, mats=None):
    """prof: [(radius, height)], closed at the axis when radius is 0. mats: material per profile segment."""
    bm = bmesh.new(); rows = []
    for r, h in prof:
        if r < 1e-6:
            rows.append([bm.verts.new((0, 0, h))])
        else:
            rows.append([bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), h)) for i in range(seg)])
    fm = []
    for k, (a, b) in enumerate(zip(rows, rows[1:])):
        for i in range(seg):
            j = (i + 1) % seg
            f = [a[i % len(a)], a[j % len(a)], b[j % len(b)], b[i % len(b)]]
            f = list(dict.fromkeys(f))
            if len(f) > 2:
                fc = bm.faces.new(f); fc.smooth = True
                fc.material_index = mats[k] if mats else 0
    A = {"y": Matrix.Identity(4), "z": Matrix.Rotation(math.radians(90), 4, "X"), "x": Matrix.Rotation(math.radians(90), 4, "Y")}[axis]
    bmesh.ops.transform(bm, matrix=Matrix.Translation(V(origin)) @ A, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("m"); bm.to_mesh(me); bm.free()
    ml = mat if isinstance(mat, (list, tuple)) else [mat]
    idx = [p.material_index for p in me.polygons]
    ob = _add(me, ml[0], name="lathe")
    for m in ml[1:]:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", idx)
    me.polygons.foreach_set("use_smooth", [True] * len(idx))
    me.set_sharp_from_angle(angle=math.radians(38))
    return ob


def prism(pts, z0, z1, mat, hard=True):
    """Extrude a closed 2D outline (x,y) between z0 and z1."""
    def f(b):
        lo = [b.verts.new(V((x, y, z0))) for x, y in pts]
        hi = [b.verts.new(V((x, y, z1))) for x, y in pts]
        b.faces.new(lo); b.faces.new(hi)
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            b.faces.new((lo[i], lo[j], hi[j], hi[i]))
    return _bm(f, mat, hard=hard, name="prism")


def text(t, c, h, mat, depth=.02, r=(0, 0, 0), track=1.0):
    cu = bpy.data.curves.new("t", "FONT"); cu.body = t
    if FONT:
        cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    cu.align_x, cu.align_y, cu.size, cu.extrude, cu.space_character = "CENTER", "CENTER", h * 1.38, depth / 2, track
    cu.resolution_u = 3
    ob = bpy.data.objects.new("t", cu); bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob)
    me.transform(Matrix.Translation(V(c)) @ rotm(r) @ Matrix.Rotation(math.radians(90), 4, "X"))
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
    bm.to_mesh(me); bm.free()
    return _add(me, mat, name="text")


def cut(ob, cutters, width=.01, seg=2, solver="EXACT"):
    names = [c.name for c in cutters]
    apply_stack.run(objects=[ob.name], preset="midpoly", width=width, segments=seg, cutters=names, solver=solver, apply=True)
    for g in (PARTS, HARD):
        g[_g[0]] = [n for n in g[_g[0]] if n not in names and (g is PARTS or n != ob.name)]
    for n in names:
        bpy.data.objects.remove(bpy.data.objects[n])
    return ob


# ---------- join, bake, final material ----------
def finish(name, width=.008, seg=2, res=1024, ao_dist=.35, stack="midpoly", out="/tmp/bake", tile_uv=1.0):
    hard = [n for n in HARD[name] if n in PARTS[name]]
    if hard:
        apply_stack.run(objects=hard, preset=stack, width=width, segments=seg, apply=True)
    obs = [bpy.data.objects[n] for n in PARTS[name]]
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = ob.data.name = name
    me = ob.data
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
    me.uv_layers.new(name="Tile"); me.uv_layers.new(name="Atlas")
    me.uv_layers.active = me.uv_layers["Tile"]; me.uv_layers["Tile"].active_render = True
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.cube_project(cube_size=tile_uv, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    me.uv_layers.active = me.uv_layers["Atlas"]
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.004, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    sc = bpy.context.scene
    if sc.world is None:
        sc.world = bpy.data.worlds.new("W")
    sc.world.light_settings.distance = ao_dist
    d = f"{out}/{name}"
    tag = "".join(w.capitalize() for w in name.replace("-", "_").split("_"))
    rep = bake_maps.run(low=name, maps=["basecolor", "normal", "ao", "roughness", "metallic"], res=res, samples=24,
                        margin_px=8, out=d, name=tag, pack_orm=True, device="GPU", uv_layer="Atlas")
    stats = {}
    for k in ("BC", "N", "ORM"):
        im = bpy.data.images[f"T_{tag}_{k}"]
        a = np.empty(res * res * 4, dtype=np.float32); im.pixels.foreach_get(a)
        a = a.reshape(-1, 4)[:, :3]
        stats[k] = [round(float(x), 4) for x in a.std(0)]
    if max(stats["BC"]) < .003 or max(stats["N"]) < .0005 or stats["ORM"][0] < .001:
        raise RuntimeError(f"blank map in {name}: {stats}")
    me.uv_layers.remove(me.uv_layers["Tile"])
    me.materials.clear()
    build_pbr_material.run(name=f"M_{tag}", textures=[f"{d}/T_{tag}_{k}.png" for k in ("BC", "N", "ORM")], objects=[name])
    me.polygons.foreach_set("material_index", [0] * len(me.polygons))
    print("BAKED", name, rep["device"], "tris", sum(len(p.vertices) - 2 for p in me.polygons), stats, flush=True)
    return ob
