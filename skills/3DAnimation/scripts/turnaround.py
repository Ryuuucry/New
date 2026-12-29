"""turnaround.py - 360 character check: Front | 3/4 | Side | Back + Face closeup under neutral light that follows the camera.
blender -b assets/characters/hero_char.blend --python scripts/turnaround.py -- OUT_DIR [views e.g. front,face]"""
import bpy, sys, math, os
from mathutils import Vector as V, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import rig_and_anim as rg, scene_helpers as sh
A = sys.argv[sys.argv.index("--") + 1:]; out = os.path.abspath(A[0]); os.makedirs(out, exist_ok=True); want = A[1].split(",") if len(A) > 1 else None
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); sc = bpy.context.scene
sh.configure_cycles_gpu(sc) if "scene" in sh.configure_cycles_gpu.__code__.co_varnames[:1] else sh.configure_cycles_gpu()
rg.apply(arm, rg.solve(arm, "relaxed", "relaxed", yaw=0, legs="wide") if "relaxed" in getattr(rg, "ARMS", {}) else rg.solve(arm, "stance", "stance", yaw=0, legs="wide"))
sc.cycles.samples = 48; sc.render.resolution_percentage = 100; w = bpy.data.worlds.new("st"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.16, .17, .20, 1); sc.world = w
try: sh.apply_ref_look(sc)
except Exception as e: print("look", e)
for o in list(bpy.data.objects):
    if o.type in ("LIGHT", "CAMERA"): bpy.data.objects.remove(o)
rigL = bpy.data.objects.new("LightRig", None); sc.collection.objects.link(rigL)
def area(p, e, s, c=(1, 1, 1)):
    l = bpy.data.lights.new("k", "AREA"); l.energy = e; l.size = s; l.color = c; o = bpy.data.objects.new("k", l); o.location = p; o.rotation_euler = (V((0, 0, 1.3)) - V(p)).to_track_quat("-Z", "Y").to_euler(); o.parent = rigL; sc.collection.objects.link(o)
area((-2.4, -3.4, 3.4), 300, 1.6, (1, .95, .88)); area((2.8, -2.8, 1.4), 110, 2.4, (.75, .84, 1)); area((2.2, 2.2, 2.8), 260, 1.2, (.45, .62, 1)); area((-2.2, 2.2, 2.6), 220, 1.2, (1, .62, .42))
cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam
for n, az, t, d, lens, res in (("front", 0, V((0, 0, .98)), 7.2, 100, (560, 900)), ("q34", -38, V((0, 0, .98)), 7.2, 100, (560, 900)), ("side", -90, V((0, 0, .98)), 7.2, 100, (560, 900)), ("back", 180, V((0, 0, .98)), 7.2, 100, (560, 900)), ("face", 0, V((0, -.03, 1.835)), 2.0, 135, (900, 900)), ("face34", -38, V((0, -.03, 1.835)), 2.0, 135, (900, 900))):
    if want and n not in want: continue
    a = math.radians(az); rigL.rotation_euler = (0, 0, a); q = V((math.sin(a) * d, -math.cos(a) * d, .02 * d)); cam.location = t + q; cam.rotation_euler = (-q).to_track_quat("-Z", "Y").to_euler(); cd.lens = lens
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.filepath = f"{out}/{n}.png"; bpy.ops.render.render(write_still=True)
