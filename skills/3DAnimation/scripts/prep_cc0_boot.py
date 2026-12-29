"""prep_cc0_boot.py - turn the CC0 Smithsonian ski-boot scan into one clean boot mesh.
blender -b --python scripts/prep_cc0_boot.py -- SKI_BOOT.glb assets/models/cc0/boot_smithsonian_ski.blend"""
import sys, os; SRC, DST = (os.path.abspath(p) for p in sys.argv[sys.argv.index("--") + 1:][:2])
import bpy,bmesh,numpy as np,math
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
ms=[o for o in bpy.data.objects if o.type=="MESH"]; print("Q parts",[(o.name,len(o.data.vertices)) for o in ms])
bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in ms]; bpy.context.view_layer.objects.active=ms[0]
if len(ms)>1: bpy.ops.object.join()
o=ms[0]; bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM"); bpy.ops.object.transform_apply(location=True,rotation=True,scale=True); me=o.data
n=len(me.vertices); P=np.empty(n*3); me.vertices.foreach_get("co",P); P=P.reshape(-1,3); img=me.materials[0].node_tree.nodes; im=next(x.image for x in img if x.type=="TEX_IMAGE" and x.outputs[0].links and "Base" in x.outputs[0].links[0].to_socket.name)
w,h=im.size; px=np.empty(w*h*4,np.float32); im.pixels.foreach_get(px); px=px.reshape(h,w,4); nl=len(me.loops); uv=np.empty(nl*2); me.uv_layers[0].data.foreach_get("uv",uv); uv=uv.reshape(-1,2)%1; vi=np.empty(nl,int); me.loops.foreach_get("vertex_index",vi)
c=px[(uv[:,1]*(h-1)).astype(int),(uv[:,0]*(w-1)).astype(int),:3]; C=np.zeros((n,3)); C[vi]=c; yel=np.clip((C[:,0]-C[:,2])*3,0,1)
at=me.attributes.new("plate","FLOAT","POINT"); at.data.foreach_set("value",yel)
bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=2e-5); bm.verts.ensure_lookup_table(); seen=[-1]*len(bm.verts); parts=[]
for v in bm.verts:
    if seen[v.index]>=0: continue
    st=[v]; seen[v.index]=len(parts); L=[]
    while st:
        q=st.pop(); L.append(q.index)
        for e in q.link_edges:
            r=e.other_vert(q)
            if seen[r.index]<0: seen[r.index]=len(parts); st.append(r)
    parts.append(L)
parts.sort(key=len,reverse=True); X=np.array([v.co for v in bm.verts]); print("Q loose",[(len(p),X[p].mean(0).round(3)) for p in parts[:6]])
for k,p in enumerate(parts[:2]):
    Q=X[p]; so=Q[Q[:,2]<Q[:,2].min()+.03]; u,s,v=np.linalg.svd((so-so.mean(0))[:,:2],full_matrices=False); d=v[0]; top=Q[Q[:,2]>Q[:,2].max()-.04].mean(0); d=d*np.sign(((so.mean(0)-top)[:2]*d).sum()); a=Q[:,:2]@d; b=Q[:,:2]@np.array([-d[1],d[0]]); print("Q boot",k,len(p),"dir",d.round(2),"len",round(np.ptp(a),3),"wid",round(np.ptp(b),3),"h",round(np.ptp(Q[:,2]),3))
p=set(parts[0]); bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.index not in p],context="VERTS"); Q=X[parts[0]]; so=Q[Q[:,2]<Q[:,2].min()+.03]; u,s,v=np.linalg.svd((so-so.mean(0))[:,:2],full_matrices=False); d=v[0]; top=Q[Q[:,2]>Q[:,2].max()-.04].mean(0); d=d*np.sign(((so.mean(0)-top)[:2]*d).sum())
a=math.atan2(-1,0)-math.atan2(d[1],d[0]); R=np.array([[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]])
for v in bm.verts: x,y=R@np.array(v.co[:2]); v.co=(x,y,v.co.z)
X=np.array([v.co for v in bm.verts]); lo,hi=X.min(0),X.max(0); 
for v in bm.verts: v.co=((v.co.x-(lo[0]+hi[0])/2)/(hi[1]-lo[1]),(v.co.y-lo[1])/(hi[1]-lo[1]),(v.co.z-lo[2])/(hi[1]-lo[1]))      # unit length, toe at y=0, sole z=0
L_=bm.verts.layers.float["plate"]; KP=[(v.co.copy(),v[L_]) for v in bm.verts]; bm.to_mesh(me); bm.free(); me.materials.clear(); m=o.modifiers.new("d","DECIMATE"); m.ratio=min(1,45000/len(me.polygons)); bpy.ops.object.modifier_apply(modifier="d"); 
from mathutils.kdtree import KDTree
kd=KDTree(len(KP)); [kd.insert(c,i) for i,(c,_) in enumerate(KP)]; kd.balance(); me=o.data
if me.attributes.get("plate"): me.attributes.remove(me.attributes["plate"])
at=me.attributes.new("plate","FLOAT","POINT"); vals=[sum(KP[i][1] for _,i,_ in kd.find_n(v.co,5))/5 for v in me.vertices]; at.data.foreach_set("value",vals); print("Q plate mean",sum(vals)/len(vals)); o.name="CC0_Boot"; o.data.name="CC0_Boot"
X=np.array([v.co for v in o.data.vertices]); print("Q final",len(X),len(o.data.polygons),X.min(0).round(3),X.max(0).round(3)); 
for z in np.linspace(0,X[:,2].max(),12): S=X[abs(X[:,2]-z)<.03]; print("Q z",round(z,2),S[:,0].min().round(3),S[:,0].max().round(3),S[:,1].min().round(3),S[:,1].max().round(3))
os.makedirs(os.path.dirname(DST),exist_ok=True)
for q in list(bpy.data.objects):
    if q!=o: bpy.data.objects.remove(q)
bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=DST,compress=True)
