"""roulette_thumbs.py - card art rendered from FETCHED 3D models (transparent PNG), one light rig for all.
blender -b --python scripts/roulette_thumbs.py -- NAME MODEL OUT.png [rx ry rz fill]      |      blender -b hero_char.blend --python ... -- HERO - OUT.png"""
import bpy, sys, math, os
from mathutils import Vector as V, Euler
A = sys.argv[sys.argv.index("--") + 1:]; name, path, out = A[0], os.path.abspath(A[1]), os.path.abspath(A[2]); rx, ry, rz, fill = [float(x) for x in A[3:7]] if len(A) > 6 else (0, 0, 0, .86); hero = name == "HERO"
if not hero: bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=path)
sc = bpy.context.scene
for o in list(bpy.data.objects):
    if o.type in ("LIGHT", "CAMERA"): bpy.data.objects.remove(o)
if hero:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import rig_and_anim as rg; arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); rg.apply(arm, rg.solve(arm, "stance", "stance", yaw=-6, pitch=4)); c = V((0, 0, 1.76)); R = .50
    try: sc.compositing_node_group = None
    except Exception: pass
else:
    M = [o for o in sc.objects if o.type == "MESH"]; piv = bpy.data.objects.new("P", None); sc.collection.objects.link(piv); bpy.context.view_layer.update()
    for o in sc.objects:
        if o.parent is None and o is not piv: o.parent = piv
    piv.rotation_euler = Euler([math.radians(x) for x in (rx, ry, rz)]); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); P = [o.matrix_world @ v.co for o in M for v in o.data.vertices]; lo, hi = V([min(p[i] for p in P) for i in range(3)]), V([max(p[i] for p in P) for i in range(3)]); c = (lo + hi) / 2; R = max(hi.x - lo.x, hi.z - lo.z) / 2 / fill
w = bpy.data.worlds.new("w"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.05, .06, .09, 1); sc.world = w
def light(d, e, col, ang=8): l = bpy.data.lights.new("s", "SUN"); l.energy = e; l.color = col; l.angle = math.radians(ang); o = bpy.data.objects.new("s", l); o.rotation_euler = (-V(d)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o)
light((-1, -1.1, .9), 4.2, (1, .93, .82)); light((1.2, .5, .5), 2.6, (.45, .62, 1)); light((.6, -1, -.3), .35, (1, .8, .7))
if name == "SUN":
    for m in bpy.data.materials:
        b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m.use_nodes else None
        if b and b.inputs["Base Color"].links: m.node_tree.links.new(b.inputs["Base Color"].links[0].from_socket, b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1.6
sc.render.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "CUDA"; p.get_devices(); [setattr(d, "use", True) for d in p.devices]; sc.cycles.device = "GPU"; sc.cycles.samples = 64; sc.cycles.use_denoising = True
cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam
if hero: cd.lens = 98; q = V((0, -2.75, .06)); sc.render.resolution_x, sc.render.resolution_y = 594, 700
else: cd.type = "ORTHO"; cd.ortho_scale = 2 * R; q = V((0, -R * 6, R * .0)); sc.render.resolution_x = sc.render.resolution_y = 700; cd.clip_end = R * 40; cd.clip_start = R * .01
cam.location = c + q; cam.rotation_euler = (-q).to_track_quat("-Z", "Y").to_euler(); sc.render.resolution_percentage = 100; sc.render.film_transparent = True; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Punchy"; sc.view_settings.exposure = .3; sc.render.filepath = out; bpy.ops.render.render(write_still=True); print("THUMB_OK", name)
