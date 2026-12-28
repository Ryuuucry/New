#!/usr/bin/env python3
"""Surgical v3 refinement of the EXISTING locked hero .blend (same body mesh, rig, weights - no rebuild).
  blender -b archive_agy_v1/character/hero_char.blend --python scripts/character_refine_v2.py -- OUT.blend [OUT.glb]
Fixes: sawtooth armour rims, exposed-toe boots, patchy metal, tan/flat skin, blown-out crest, stray helmet block."""
import sys
from pathlib import Path
import bpy, bmesh
from mathutils import Vector

O = bpy.data.objects
argv = sys.argv[sys.argv.index("--") + 1:]


def edit(ob, fn):
    bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    r = fn(bm); bm.normal_update(); bm.to_mesh(ob.data); bm.free(); ob.data.update()
    for p in ob.data.polygons: p.use_smooth = True
    return r


def smooth_rims(iters):
    """Trim single-face teeth, then relax each open boundary loop along itself -> clean curved rim."""
    def f(bm):
        for _ in range(3):
            teeth = [fc for fc in bm.faces if sum(e.is_boundary for e in fc.edges) >= 2]
            if not teeth: break
            bmesh.ops.delete(bm, geom=teeth, context="FACES")
        lone = [v for v in bm.verts if not v.link_faces]
        if lone: bmesh.ops.delete(bm, geom=lone, context="VERTS")
        B = [v for v in bm.verts if v.is_boundary]
        nb = {v: [e.other_vert(v) for e in v.link_edges if e.is_boundary] for v in B}
        for _ in range(iters):
            new = {v: v.co * .4 + (n[0].co + n[1].co) * .3 for v, n in nb.items() if len(n) == 2}
            for v, c in new.items(): v.co = c
        ring = {w for v in B for e in v.link_edges for w in [e.other_vert(v)]} - set(B)
        for _ in range(4):
            new = {v: v.co * .5 + sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges) * .5 for v in ring}
            for v, c in new.items(): v.co = c
    return f


for n, it in [("Darkseid_Cowl", 22), ("Darkseid_ChestPlate", 26), ("Darkseid_Tunic", 16), ("Darkseid_Belt", 20),
              ("Darkseid_Vambraces", 22), ("Darkseid_Boots", 18), ("Darkseid_Leggings", 8)]:
    edit(O[n], smooth_rims(it))
O["Darkseid_Cowl"].modifiers["Solidify"].thickness = 0.016

if "Darkseid_HelmetCrest" in O: O.remove(O["Darkseid_HelmetCrest"])

# --- boots: hide sculpted bare toes under a sealed sabaton (hull of the existing foot, same foot/ball weights)
body, boots, arm = O["Darkseid_Body"], O["Darkseid_Boots"], O["Hero_Armature"]
col = body.users_collection[0]
def cut_feet(bm):
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z < 0.46], context="FACES")
foot_pts = {s: [v.co.copy() for v in boots.data.vertices if v.co.z < 0.125 and v.co.x * s > 0] for s in (1, -1)}
def cut_boot(bm):
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z < 0.085], context="FACES")
edit(body, cut_feet); edit(boots, cut_boot); edit(boots, smooth_rims(10))
for s, side in ((1, "l"), (-1, "r")):
    bm = bmesh.new(); P = foot_pts[s]; cx = sum(p.x for p in P) / len(P); cy = sum(p.y for p in P) / len(P)
    for p in P: bm.verts.new((cx + (p.x - cx) * 1.34, cy + (p.y - cy) * 1.10, max(p.z, 0.0) * 1.22))
    r = bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=0.16, verts=bm.verts, edges=bm.edges)
    me = bpy.data.meshes.new(f"Sabaton_{side}"); bm.to_mesh(me); bm.free()
    ob = O.new(f"Darkseid_Sabaton_{side}", me); col.objects.link(ob); ob.parent = arm
    vg = ob.vertex_groups.new(name=f"foot_{side}"); vg.add(range(len(me.vertices)), 1, "REPLACE")
    b = ob.modifiers.new("Bevel", "BEVEL"); b.width = .014; b.segments = 3; b.use_clamp_overlap = True
    ob.modifiers.new("Armature", "ARMATURE").object = arm
    for p in me.polygons: p.use_smooth = True
    ob.data.materials.append(None)

for s in "LR": O.remove(O[f"Darkseid_Pauldron_{s}"])      # paper-thin wings; the target design has bare stone shoulders

# --- every shader samples a stored rest-pose position, so detail never swims while the mesh deforms
for ob in list(col.objects):
    if ob.type == "MESH":
        a = ob.data.attributes.get("rest") or ob.data.attributes.new("rest", "FLOAT_VECTOR", "POINT")
        a.data.foreach_set("vector", [c for v in ob.data.vertices for c in v.co])


def mat(name, base, base2, rough=(.24, .46), metal=0.0, coat=.35, scale=9, bump=.12, cracks=None, sheen=0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    out = N("ShaderNodeOutputMaterial"); b = N("ShaderNodeBsdfPrincipled"); L(b.outputs[0], out.inputs[0])
    at = N("ShaderNodeAttribute"); at.attribute_name = "rest"; V = at.outputs["Vector"]
    def noise(s, d=6, r=.6):
        n = N("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = s; n.inputs["Detail"].default_value = d
        n.inputs["Roughness"].default_value = r; L(V, n.inputs["Vector"]); return n.outputs[0]
    def ramp(f, stops):
        r = N("ShaderNodeValToRGB"); L(f, r.inputs[0]); e = r.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for x, (p, c) in zip(e, stops): x.position = p; x.color = (*c, 1) if len(c) == 3 else c
        return r.outputs[0]
    n1 = noise(scale); cl = ramp(n1, [(.32, base2), (.66, base)])
    h = noise(scale * 5, 8, .7)
    if cracks:
        v = N("ShaderNodeTexVoronoi"); v.feature = "DISTANCE_TO_EDGE"; v.inputs["Scale"].default_value = cracks
        warp = N("ShaderNodeVectorMath"); warp.operation = "ADD"; sc = N("ShaderNodeVectorMath"); sc.operation = "SCALE"; sc.inputs[3].default_value = .05
        nn = N("ShaderNodeTexNoise"); nn.inputs["Scale"].default_value = 11; nn.inputs["Detail"].default_value = 5; L(V, nn.inputs["Vector"])
        L(nn.outputs[1], sc.inputs[0]); L(V, warp.inputs[0]); L(sc.outputs[0], warp.inputs[1]); L(warp.outputs[0], v.inputs["Vector"])
        cr = ramp(v.outputs[0], [(0.0, (0, 0, 0)), (.055, (1, 1, 1))])
        mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = .62; L(cl, mx.inputs[6]); L(cr, mx.inputs[7]); cl = mx.outputs[2]
        ad = N("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; L(cr, ad.inputs[0]); ad.inputs[1].default_value = 1.1; L(h, ad.inputs[2]); h = ad.outputs[0]
    b.inputs["Base Color"].default_value = (*base, 1); L(cl, b.inputs["Base Color"])
    rr = N("ShaderNodeMapRange"); L(noise(scale * 2.3), rr.inputs[0]); rr.inputs[1].default_value = .3; rr.inputs[2].default_value = .7
    rr.inputs[3].default_value, rr.inputs[4].default_value = rough; L(rr.outputs[0], b.inputs["Roughness"])
    b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = .16
    bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = .006; L(h, bp.inputs["Height"]); L(bp.outputs[0], b.inputs["Normal"])
    return m, nt, b, cl, bp


NAVY = mat("Mat_Darkseid_ArmorNavy", (.012, .052, .27), (.005, .020, .115), (.20, .40), .55, .5, 7, .10)[0]
STEEL = mat("Mat_Darkseid_ArmorSteel", (.045, .10, .30), (.018, .04, .13), (.18, .36), .8, .5, 8, .10)[0]
CLOTH = mat("Mat_Darkseid_TunicFabric", (.010, .040, .21), (.004, .016, .09), (.34, .58), .1, .18, 10, .22)[0]
GOLD = mat("Mat_Darkseid_GoldTrim", (.80, .42, .09), (.55, .24, .04), (.16, .34), 1.0, .2, 9, .08)[0]
SKIN, nt, bs, cl, bp = mat("Mat_Darkseid_StoneSkin", (.185, .200, .240), (.085, .094, .122), (.36, .62), 0, .22, 12, .60, cracks=17)
# keep v1's face decal (creases / sockets), now layered over the stone
uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "FaceDecalUV"
img = next((i for i in bpy.data.images if "face_detail" in i.name), None)
if img:
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img; tx.extension = "CLIP"; nt.links.new(uvn.outputs[0], tx.inputs[0])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; ml = nt.nodes.new("ShaderNodeMath"); ml.operation = "MULTIPLY"; ml.inputs[1].default_value = .85
    nt.links.new(tx.outputs["Alpha"], ml.inputs[0]); nt.links.new(ml.outputs[0], mx.inputs[0]); nt.links.new(cl, mx.inputs[6]); nt.links.new(tx.outputs["Color"], mx.inputs[7]); nt.links.new(mx.outputs[2], bs.inputs["Base Color"])
BROW = mat("Mat_Darkseid_StoneBrow", (.060, .066, .085), (.03, .033, .045), (.45, .65), 0, .1, 14, .5)[0]
body.data.materials.append(CLOTH)                             # suit under the armour: no skin slivers at waist/hips
for p in body.data.polygons:
    c = p.center
    if c.z < 1.50 and abs(c.x) < .235: p.material_index = len(body.data.materials) - 1
for s in "lr": O[f"Darkseid_Sabaton_{s}"].data.materials[0] = NAVY


def emit(name, strength, core=(1, .055, .012), edge=(1, .006, .002)):
    m = bpy.data.materials[name]; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    out = N("ShaderNodeOutputMaterial"); b = N("ShaderNodeBsdfPrincipled"); L(b.outputs[0], out.inputs[0]); b.inputs["Base Color"].default_value = (.05, .0, .0, 1); b.inputs["Roughness"].default_value = .15
    lw = N("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .35; mx = N("ShaderNodeMix"); mx.data_type = "RGBA"
    mx.inputs[6].default_value = (*core, 1); mx.inputs[7].default_value = (*edge, 1); L(lw.outputs["Facing"], mx.inputs[0]); L(mx.outputs[2], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = strength
emit("Mat_Darkseid_OmegaEyes", 9.0)
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import eye_detail; eye_detail.apply()

# crest: only the red strokes emit (v1 let the whole gold/grey plate glow -> peach smear)
m = bpy.data.materials["Mat_Darkseid_OmegaDecal"]; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); tx = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
sp = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(tx.outputs["Color"], sp.inputs[0])
d = nt.nodes.new("ShaderNodeMath"); d.operation = "SUBTRACT"; nt.links.new(sp.outputs[0], d.inputs[0]); nt.links.new(sp.outputs[1], d.inputs[1])
k = nt.nodes.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = 1.7; k.use_clamp = False; k.name = "CrestGain"; nt.links.new(d.outputs[0], k.inputs[0]); nt.links.new(k.outputs[0], b.inputs["Emission Strength"])
for l in list(b.inputs["Emission Color"].links): nt.links.remove(l)
b.inputs["Emission Color"].default_value = (1, .035, .008, 1); b.inputs["Roughness"].default_value = .3

bpy.ops.outliner.orphans_purge(do_recursive=True)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=argv[0], compress=True)
if len(argv) > 1:
    bpy.ops.export_scene.gltf(filepath=argv[1], export_format="GLB", export_image_format="JPEG", export_apply=False)
print("REFINED_OK polys", sum(len(o.data.polygons) for o in col.objects if o.type == "MESH"), "bones", [b.name for b in arm.data.bones][:40])
