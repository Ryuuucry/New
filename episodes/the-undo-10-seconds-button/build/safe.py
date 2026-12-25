"""camera_frame.py safe check on the cameras in /tmp/au/audit.json (from AUDIT=1 shoot.cjs). Run in Blender: -P safe.py"""
import bpy,json,sys,math
from mathutils import Quaternion,Matrix
sys.path.insert(0,'/root/local/blender-skills/skills/blender-camera-framing/scripts'); import camera_frame
sc=bpy.context.scene; sc.render.resolution_x=1080; sc.render.resolution_y=1920
C=Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1))); bad=0
for n,f in enumerate(json.load(open('/tmp/au/audit.json'))):
    cd=bpy.data.cameras.new(f'c{n}'); cd.sensor_fit='VERTICAL'; cd.angle=math.radians(f['cam']['fov']); c=bpy.data.objects.new(f'c{n}',cd); sc.collection.objects.link(c)
    q=f['cam']['q']; c.matrix_world=C@(Matrix.Translation(f['cam']['p'])@Quaternion((q[3],q[0],q[1],q[2])).to_matrix().to_4x4()); obs=[]
    for a in f['actors']:
        x,y,z=a['head']['p']; bpy.ops.mesh.primitive_uv_sphere_add(radius=.225,location=(x,-z,y)); o=bpy.context.object; o.name=f"{f['shot']}_{n}_{a['who']}"; obs.append(o.name)
    bpy.context.view_layer.update(); r=camera_frame.run(objects=obs,camera=c.name,safe=(.05,.30,.95,.95))
    if not r['pass']: bad+=1; print('SAFE',f['shot'],round(f['t'],2),[round(float(v),3) for v in r['bounds']])
print('SAFE total',n+1,'fail',bad)
