"""candidate_review.py - import a downloaded mesh AS-IS, print what is inside it, render Front | 3/4 | Side | Back.
blender -b --python scripts/candidate_review.py -- MODEL.(glb|gltf|fbx|obj|stl|blend) OUT_DIR [yaw_degrees_to_face_camera] [yup]"""
import bpy, sys, os, math, json
from mathutils import Vector as V
a = sys.argv[sys.argv.index("--") + 1:]; SRC, OUT = os.path.abspath(a[0]), os.path.abspath(a[1]); YAW = float(a[2]) if len(a) > 2 else 0; os.makedirs(OUT, exist_ok=True); X = SRC.rsplit(".", 1)[1].lower()
if X == "blend": bpy.ops.wm.open_mainfile(filepath=SRC)
else: bpy.ops.wm.read_factory_settings(use_empty=True); {"glb": bpy.ops.import_scene.gltf, "gltf": bpy.ops.import_scene.gltf, "fbx": bpy.ops.import_scene.fbx, "obj": bpy.ops.wm.obj_import, "stl": bpy.ops.wm.stl_import}[X](filepath=SRC)
S = bpy.context.scene; D = bpy.data; [D.objects.remove(o) for o in list(D.objects) if o.type in ("LIGHT", "CAMERA")]
shapes = {b.custom_shape for o in D.objects if o.type == "ARMATURE" for b in o.pose.bones if b.custom_shape}; M = [o for o in D.objects if o.type == "MESH" and o not in shapes]; [setattr(o, "hide_render", True) for o in shapes]; A = [o for o in D.objects if o.type == "ARMATURE"]
if "yup" in a:      # print files are often Y-up: orientation only, the mesh is not edited
    from mathutils import Matrix
    for o in M:
        if not o.parent: o.matrix_world = Matrix.Rotation(math.pi / 2, 4, "X") @ o.matrix_world
    bpy.context.view_layer.update()
S.frame_set(S.frame_start); dg = bpy.context.evaluated_depsgraph_get(); P = [e.matrix_world @ v.co for o in M for e in [o.evaluated_get(dg)] for v in list(e.data.vertices)[::max(1, len(e.data.vertices) // 60000)]]
lo, hi = (V([f(p[i] for p in P) for i in range(3)]) for f in (min, max)); c = (lo + hi) / 2; h = max(hi.z - lo.z, 1e-6); img = [i for i in D.images if i.size[0] > 0 and i.type != "RENDER_RESULT"]
print("CAND", json.dumps(dict(file=os.path.basename(SRC), mb=round(os.path.getsize(SRC) / 1e6, 1), meshes=len(M), verts=sum(len(o.data.vertices) for o in M), faces=sum(len(o.data.polygons) for o in M), size=[round(x, 3) for x in hi - lo], armatures=len(A), bones=sum(len(o.data.bones) for o in A), skinned=sum(any(m.type == "ARMATURE" for m in o.modifiers) for o in M), actions=len(D.actions), materials=len([m for m in D.materials if m.users]), images=[(i.name, *i.size) for i in img], uv=any(o.data.uv_layers for o in M))))
if not any(o.data.materials for o in M):      # raw print file: neutral clay so the shape can be judged
    m = D.materials.new("ReviewClay"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.42, .42, .44, 1); b.inputs["Roughness"].default_value = .6; [o.data.materials.append(m) for o in M]
w = S.world = D.worlds.new("W"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.12, .13, .15, 1); piv = D.objects.new("Piv", None); piv.location = c; S.collection.objects.link(piv)
def lamp(p, e, sz): l = D.lights.new("L", "AREA"); l.energy = e * h * h; l.size = sz * h; o = D.objects.new("L", l); S.collection.objects.link(o); o.parent = piv; o.location = V(p) * h; o.rotation_euler = (-V(p)).to_track_quat("-Z", "Y").to_euler()
lamp((-1.1, -1.6, 1.1), 60, .8); lamp((1.5, -1.2, .3), 22, 1); lamp((.9, 1.6, 1.2), 60, .7)
cd = D.cameras.new("C"); cam = D.objects.new("C", cd); S.collection.objects.link(cam); cam.parent = piv; S.camera = cam; cd.type = "ORTHO"; W_, H_ = 640, 900; r = max(math.hypot(p.x - c.x, p.y - c.y) for p in P); cd.ortho_scale = max(h * 1.08, 2 * r * 1.04 * H_ / W_); cam.location = (0, -6 * h, 0); cam.rotation_euler = (math.pi / 2, 0, 0); cd.clip_end = 100 * h; cd.clip_start = h * .01
R = S.render; R.engine = "CYCLES"; S.cycles.samples = 32; S.cycles.use_denoising = True; R.resolution_x, R.resolution_y, R.resolution_percentage = W_, H_, 100; R.image_settings.file_format = "PNG"; S.view_settings.view_transform = "Standard"
p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "CUDA"; p.get_devices(); [setattr(d, "use", d.type == "CUDA") for d in p.devices]; S.cycles.device = "GPU"; S.cycles.denoiser = "OPENIMAGEDENOISE"; S.cycles.denoising_use_gpu = True; S.cycles.denoising_quality = "FAST"; S.cycles.denoising_prefilter = "NONE"; R.use_persistent_data = True
for n, y in (("front", 0), ("q34", 40), ("side", 90), ("back", 180)): piv.rotation_euler.z = math.radians(YAW + y); R.filepath = f"{OUT}/{n}.png"; bpy.ops.render.render(write_still=True)
print("REVIEW_OK")
