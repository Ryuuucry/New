"""npc_proof.py - cheap proof sheet: every NPC beside the hero, plus the acting strip idle -> startled -> look up. Called by npc_factory.py proof."""
import bpy, sys, os, math
from mathutils import Vector as V
import npc_factory as nf, rig_and_anim as rg, scene_helpers as sh
def area(p, t, e, s, c, tag):
    l = bpy.data.lights.new(tag, "AREA"); l.energy = e; l.size = s; l.color = c; o = bpy.data.objects.new(tag, l); o.location = p; o.rotation_euler = (V(t) - V(p)).to_track_quat("-Z", "Y").to_euler(); bpy.context.scene.collection.objects.link(o)
def shoot(path, loc, tgt, lens, res, samples=64):
    sc = bpy.context.scene; c = bpy.data.objects.get("ProofCam") or bpy.data.objects.new("ProofCam", bpy.data.cameras.new("ProofCam"))
    if c.name not in sc.collection.objects: sc.collection.objects.link(c)
    sc.camera = c; c.location = loc; c.rotation_euler = (V(tgt) - V(loc)).to_track_quat("-Z", "Y").to_euler(); c.data.lens = lens; c.data.dof.use_dof = False; sc.cycles.samples = samples; sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100; sc.render.film_transparent = False
    sc.render.image_settings.file_format = "PNG"; sc.render.filepath = path; bpy.ops.render.render(write_still=True)
def run(out, only="all"):
    out = os.path.abspath(out); os.makedirs(out, exist_ok=True); sc = bpy.context.scene; hero = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    sh.configure_cycles_gpu(sc) if "scene" in sh.configure_cycles_gpu.__code__.co_varnames[:1] else sh.configure_cycles_gpu()
    for o in list(bpy.data.objects):
        if o.type in ("LIGHT", "CAMERA"): bpy.data.objects.remove(o)
    try: sh.apply_ref_look(sc)
    except Exception as e: print("look", e)
    w = bpy.data.worlds.new("proof"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.20, .22, .27, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .8; sc.world = w; nt = w.node_tree; bg = nt.nodes["Background"]; b2 = nt.nodes.new("ShaderNodeBackground"); b2.inputs[0].default_value = (.055, .065, .090, 1); lp = nt.nodes.new("ShaderNodeLightPath"); mx = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); nt.links.new(bg.outputs[0], mx.inputs[1]); nt.links.new(b2.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], next(n for n in nt.nodes if n.type == "OUTPUT_WORLD").inputs[0])
    bpy.ops.mesh.primitive_plane_add(size=60); g = bpy.context.object; me = g.data; m = bpy.data.materials.new("ProofFloor"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.17, .19, .24, 1); b.inputs["Roughness"].default_value = .7; me.materials.append(m)
    rg.apply(hero, rg.solve(hero, "stance", "stance", yaw=0, legs="wide")); N = nf.load_pack()
    area((-3.6, -5.6, 4.8), (0, 0, 1), 780, 3.0, (1, .95, .88), "key"); area((4.6, -4.2, 2.4), (0, 0, 1), 240, 3.2, (.78, .86, 1), "fill"); area((2.8, 3.4, 4.0), (0, 0, 1.2), 420, 2.0, (.55, .70, 1), "rimR"); area((-3.0, 3.2, 3.6), (0, 0, 1.2), 340, 2.0, (1, .70, .48), "rimL")
    for n, x, y, r in (("NPC_Grandpa", -2.02, -.10, 12), ("NPC_Mom", -1.16, -.25, 8), ("NPC_Kid", 1.02, -.40, -8), ("NPC_Scarf", 1.86, -.10, -12)): a = N[n]; a.location = (x, y, 0); a.rotation_euler.z = math.radians(r); nf.pose(a, "idle_look")
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    for a in [hero, *N.values()]:
        P = [o.evaluated_get(dg).matrix_world @ V(c) for o in a.children_recursive if o.type == "MESH" and "Balloon" not in o.name for c in o.evaluated_get(dg).bound_box]; print("SIZE", a.name, "h", round(max(p.z for p in P), 2), "floor", round(min(p.z for p in P), 3))
    if only in ("all", "lineup"): shoot(f"{out}/lineup.png", (0, -9.6, 1.45), (0, 0, 1.06), 68, (1920, 1000))
    if only in ("all", "close"):
        for n, a in N.items(): p = a.location; h = a["height_m"]; shoot(f"{out}/{n}.png", (p.x * .75, p.y - 3.4, h * .72), (p.x, p.y, h * .60), 62, (460, 640), 40)
    if only in ("all", "strip"):
        for o in hero.children_recursive: o.hide_render = True
        for n in ("NPC_Grandpa", "NPC_Scarf"):
            for o in N[n].children_recursive: o.hide_render = True
        mom, kid = N["NPC_Mom"], N["NPC_Kid"]; mom.location = (-.36, 0, 0); kid.location = (.40, -.12, 0); mom.rotation_euler.z = math.radians(6); kid.rotation_euler.z = math.radians(-6); sky = (.9, -4.0, 5.2)
        # beat-first: idle 1-30, startled lands on 40, look-up lands on 78; same frames as a voice-timed plan would give
        for a, d in ((mom, 0), (kid, 3)):
            nf.play(a, "idle_look", 1, end=25); b = nf.REST; hit = nf.PRESETS["startled_recoil"]
            for f, u in rg.reaction(40 + d, 66 + d): nf.pose(a, nf.blend(b, hit, u), f)
            up = nf.look(a, nf.PRESETS["point_up_awe"], sky)
            for f, u in rg.reaction(80 + d, 110, antic=3): nf.pose(a, nf.blend(nf.blend(b, hit, .7), up, u), f) if u >= 0 and f > 69 + d else None
        for f in (12, 47, 92): sc.frame_set(f); shoot(f"{out}/act_{f:03d}.png", (0, -5.4, 1.25), (0.04, 0, .80), 84, (640, 800), 48)
    print("PROOF_FRAMES", out)
