"""look.py - quick close-ups of the hero in any library pose, joined into one sheet. GPU if there is one, else CPU.
blender -b assets/characters/hero_char.blend --python scripts/look.py -- OUT_DIR POSE SIZE "name:tx,ty,tz:dx,dy,dz:width" ...
  t = point looked at (metres), d = direction from it to the camera, width = visible width (metres). POSE = a key of rig_and_anim.ARM, or rest.
  e.g. ... -- /tmp/look raise 420 "front:0,0,1.75:-.3,-1,0:1.1" "shoulder:.3,0,1.75:.5,-.6,.8:.8"        then: python3 scripts/look.py OUT_DIR"""
import sys, os, json
if "--" not in sys.argv:      # sheet mode, plain python
    from PIL import Image, ImageDraw
    d = sys.argv[1]; N, Z = json.load(open(f"{d}/views.json")); C = min(4, len(N)); S = Image.new("RGB", (C * Z, -(-len(N) // C) * Z))
    for k, n in enumerate(N): i = Image.open(f"{d}/{n}.png").convert("RGB"); ImageDraw.Draw(i).text((4, 4), n, fill="red"); S.paste(i, (k % C * Z, k // C * Z))
    S.save(f"{d}/sheet.jpg", quality=92); print(f"{d}/sheet.jpg"); sys.exit()
import bpy
from mathutils import Vector as V
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import rig_and_anim as rg
a = sys.argv[sys.argv.index("--") + 1:]; out = os.path.abspath(a[0]); pose, Z = a[1], int(a[2]); os.makedirs(out, exist_ok=True); S = bpy.context.scene; R = S.render
w = bpy.data.worlds.new("look"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.10, .11, .13, 1); S.world = w
for o in list(bpy.data.objects):
    if o.type in ("LIGHT", "CAMERA"): bpy.data.objects.remove(o)
cd = bpy.data.cameras.new("C"); cam = bpy.data.objects.new("C", cd); S.collection.objects.link(cam); S.camera = cam; cd.type = "ORTHO"; cd.clip_end = 50
for p, e in (((-3, 2, 5), 420), ((3.5, 1, 5), 112), ((0, 4, -4), 70)):      # lights ride on the camera
    l = bpy.data.lights.new("L", "AREA"); l.energy = e; l.size = 1.5; o = bpy.data.objects.new("L", l); o.parent = cam; o.location = V(p) + V((0, 0, -5)); o.rotation_euler = V(p).to_track_quat("Z", "Y").to_euler(); S.collection.objects.link(o)
R.engine = "CYCLES"; S.cycles.samples = 10; S.cycles.max_bounces = 3; S.cycles.use_denoising = True; S.cycles.denoiser = "OPENIMAGEDENOISE"; R.use_persistent_data = True; S.view_settings.view_transform = "AgX"; R.resolution_x = R.resolution_y = Z; R.resolution_percentage = 100; R.image_settings.file_format = "PNG"
S.cycles.device = "CPU"
try:
    p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "CUDA"; p.refresh_devices(); g = [d for d in p.devices if d.type == "CUDA"]
    for d in p.devices: d.use = d.type == "CUDA"
    if g: S.cycles.device = "GPU"
except Exception as e: print("CPU", e)
if pose != "rest": arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); rg.apply(arm, rg.solve(arm, pose, pose, legs="wide"))
N = []
for q in a[3:]:
    n, t, d, s = q.split(":"); t = V(map(float, t.split(","))); d = V(map(float, d.split(","))).normalized(); cam.location = t + d * 5; cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); cd.ortho_scale = float(s); R.filepath = f"{out}/{n}.png"; bpy.ops.render.render(write_still=True); N.append(n)
json.dump([N, Z], open(f"{out}/views.json", "w")); print("LOOK_OK", N)
