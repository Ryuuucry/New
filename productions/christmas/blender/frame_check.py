"""camera_frame.py on the real shot cameras and hero heads. blender -b --factory-startup -P frame_check.py -- <skill scripts dir> <audit.json>"""
import json, math, sys
import bpy
from mathutils import Matrix, Vector
scripts, audit = sys.argv[sys.argv.index("--") + 1:]
sys.path.insert(0, scripts)
import camera_frame
HERO = {0: "pilot", 15: "pilot", 80: "pilot", 200: "pilot", 240: "pilot cmdr", 280: "pilot cmdr", 330: "pilot cmdr", 372: "capcom", 445: "capcom", 525: "pilot", 751: "cmdr", 780: "pilot cmdr", 822: "pilot cmdr", 848: "pilot cmdr",
        860: "cmdr", 985: "santa", 1006: "pilot cmdr", 1060: "pilot cmdr", 1110: "pilot cmdr", 1160: "pilot cmdr", 1205: "pilot cmdr", 1214: "pilot cmdr", 1260: "pilot cmdr", 1312: "pilot cmdr", 1326: "capcom", 1440: "pilot", 1505: "pilot"}
rows = {(r["f"], r["char"]): r for r in json.load(open(audit))}
Y2Z = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
cam = bpy.data.objects.new("Shot", bpy.data.cameras.new("Shot")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "VERTICAL"
heads = {}
for c in ("pilot", "cmdr", "capcom", "santa"):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.258); heads[c] = bpy.context.object; heads[c].name = "head_" + c
bad = 0
for f, who in HERO.items():
    who = who.split(); m = rows[f, who[0]]["cam"]
    cam.matrix_world = Y2Z @ Matrix([m[i::4] for i in range(4)]); cam.data.angle = math.radians(rows[f, who[0]]["fov"])
    for c in who:
        heads[c].location = Y2Z.to_3x3() @ Vector(rows[f, c]["head"])
    bpy.context.view_layer.update()
    try:
        out = camera_frame.run(objects=["head_" + c for c in who], camera="Shot", frames=str(f), safe=(.05, .30, .95, .95), vertices=True)
        ok = out["pass"]
        print("FRAME", f, who, "PASS" if ok else "FAIL", [round(x, 3) for x in out["bounds"]])
    except Exception as e:
        ok = False; print("FRAME", f, who, "FAIL", str(e)[:260])
    bad += not ok
print("FRAME total", len(HERO), "failed", bad)
