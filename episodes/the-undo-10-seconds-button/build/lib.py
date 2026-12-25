"""Asset helpers. Everything is authored in three.js axes (x right, y up, z toward camera) and converted to Blender."""
import bpy, bmesh, math, os, sys, json, random
from mathutils import Vector, Matrix
SK='/root/local/blender-skills/skills'
for d in ('blender-hardsurface-modeling','blender-pbr-materials','blender-texture-baking','blender-asset-qa','blender-export-pipelines'):
    sys.path.insert(0,f'{SK}/{d}/scripts')
import apply_stack, build_pbr_material as bpm, bake_maps, qa_check, export_asset
PHC='/tmp/polyhaven_cache'; OUT=os.environ['PROD']+'/scene/assets'; TMP=os.environ['BTMP']
os.makedirs(OUT,exist_ok=True)
T=lambda x,y,z:Vector((x,-z,y))
_m={}
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); _m.clear(); PLACED.clear()
def hexc(h): h=h.lstrip('#'); return tuple(int(h[i:i+2],16)/255 for i in (0,2,4))
def M(name,color=None,preset='plastic',rough=None,tex=None,tile=1.0,tint=None):
    if name in _m: return bpy.data.materials[_m[name]]
    if tex:
        fs=[f'{PHC}/{tex}/textures/{tex}_{k}_1k.jpg' for k in ('Diffuse','nor_gl','arm')] if '/' not in tex else [tex]
        r=bpm.run(name=name,textures=fs,tile=tile)
    else: r=bpm.run(name=name,preset=preset,color=hexc(color) if color else None)
    mat=[m for m in bpy.data.materials if m.name.startswith(name)][-1]; _m[name]=mat.name
    b=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    if rough is not None and not b.inputs['Roughness'].is_linked: b.inputs['Roughness'].default_value=rough
    if tint and tex:
        nt=mat.node_tree; l=b.inputs['Base Color'].links[0]; src=l.from_socket
        mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1
        nt.links.new(src,mx.inputs[6]); mx.inputs[7].default_value=(*[c**2.2 for c in hexc(tint)],1); nt.links.new(mx.outputs[2],b.inputs['Base Color'])
    return mat
def _fin(ob,name,mat):
    ob.name=name; ob.data.name=name
    if mat: ob.data.materials.clear(); ob.data.materials.append(mat)
    act(ob); bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
    return ob
def act(*obs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active=obs[0]
def bevel(ob,w,seg=2):
    apply_stack.run(objects=[ob.name],preset='midpoly',width=w,segments=seg,apply=True); return ob
def box(name,c,s,mat,bw=.006,ry=0,rx=0,rz=0,cut=None):
    bpy.ops.mesh.primitive_cube_add(size=1,location=T(*c)); ob=bpy.context.object; ob.scale=(s[0],s[2],s[1]); ob.rotation_euler=(rx,-rz if False else rz,ry)
    _fin(ob,name,mat)
    if cut: apply_stack.run(objects=[name],preset='midpoly',width=bw or .003,segments=1,cutters=[k.name for k in cut],apply=True); [bpy.data.objects.remove(k) for k in cut]
    elif bw: bevel(ob,min(bw,min(s)*.32))
    return ob
def smooth(ob,ang=40):
    act(ob); bpy.ops.object.shade_smooth_by_angle(angle=math.radians(ang)); return ob
def cyl(name,c,r,h,mat,axis='y',n=40,r2=None,bw=.004):
    rot={'y':(0,0,0),'x':(0,math.pi/2,0),'z':(math.pi/2,0,0)}[axis]
    if r2 is None: bpy.ops.mesh.primitive_cylinder_add(vertices=n,radius=r,depth=h,location=T(*c),rotation=rot)
    else: bpy.ops.mesh.primitive_cone_add(vertices=n,radius1=r,radius2=r2,depth=h,location=T(*c),rotation=rot)
    ob=_fin(bpy.context.object,name,mat)
    if bw: bevel(ob,min(bw,h*.3,r*.3))
    else: smooth(ob)
    return ob
def sph(name,c,s,mat,ry=0,rx=0,rz=0,seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg,ring_count=seg//2,radius=1,location=T(*c)); ob=bpy.context.object
    ob.scale=(s[0],s[2],s[1]); ob.rotation_euler=(rx,rz,ry); _fin(ob,name,mat); return smooth(ob,80)
def lathe(name,c,prof,mat,n=48,ang=50):
    """prof: [(radius, y)] from bottom to top; radius 0 closes the pole."""
    bm=bmesh.new(); rings=[]
    for r,y in prof:
        if r<1e-5: rings.append([bm.verts.new((0,0,y))])
        else: rings.append([bm.verts.new((r*math.cos(2*math.pi*k/n),r*math.sin(2*math.pi*k/n),y)) for k in range(n)])
    for a,b in zip(rings,rings[1:]):
        for k in range(n):
            q=[a[k%len(a)],a[(k+1)%len(a)],b[(k+1)%len(b)],b[k%len(b)]]; q=list(dict.fromkeys(q))
            if len(q)>2: bm.faces.new(q)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces); me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(ob); ob.location=T(*c); _fin(ob,name,mat); return smooth(ob,ang)
def tube(name,pts,r,mat,res=4,cyclic=False):
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=r; cu.bevel_resolution=res; cu.use_fill_caps=True; cu.resolution_u=8
    sp=cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts)-1); sp.use_cyclic_u=cyclic
    for bp,p in zip(sp.bezier_points,pts): bp.co=T(*p); bp.handle_left_type=bp.handle_right_type='AUTO'
    ob=bpy.data.objects.new(name,cu); bpy.context.collection.objects.link(ob); act(ob); bpy.ops.object.convert(target='MESH')
    ob=bpy.context.object; act(ob); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
    return smooth(_fin(ob,name,mat),60)
def text(name,s,c,size,depth,mat,ry=0,rx=0,space=1.05):
    cu=bpy.data.curves.new(name,'FONT'); cu.body=s; cu.size=size; cu.extrude=depth/2; cu.align_x='CENTER'; cu.align_y='CENTER'; cu.space_character=space; cu.resolution_u=3
    ob=bpy.data.objects.new(name,cu); bpy.context.collection.objects.link(ob); ob.location=T(*c); ob.rotation_euler=(math.pi/2+rx,0,ry); act(ob); bpy.ops.object.convert(target='MESH'); ob=bpy.context.object
    act(ob); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=1e-5); bpy.ops.object.mode_set(mode='OBJECT')
    return _fin(ob,name,mat)
def sheet(name,fn,nu,nv,mat,thick=.012):
    """fn(u,v)->(x,y,z) in three axes; solidified smooth cloth."""
    bm=bmesh.new(); g=[[bm.verts.new(T(*fn(i/nu,j/nv))) for j in range(nv+1)] for i in range(nu+1)]
    for i in range(nu):
        for j in range(nv): bm.faces.new((g[i][j],g[i+1][j],g[i+1][j+1],g[i][j+1]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces); me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(ob); md=ob.modifiers.new('s','SOLIDIFY'); md.thickness=thick; md.offset=0
    act(ob); bpy.ops.object.modifier_apply(modifier='s'); return smooth(_fin(ob,name,mat),70)
def blob(name,parts,mat,voxel=.012,it=8):
    """Fuse overlapping ellipsoids into one organic smooth surface."""
    obs=[sph(f'{name}_{i}',c,s,None,**(k[0] if k else {})) for i,(c,s,*k) in enumerate(parts)]
    act(*obs); bpy.ops.object.join(); ob=bpy.context.object
    r=ob.modifiers.new('r','REMESH'); r.mode='VOXEL'; r.voxel_size=voxel; r.use_smooth_shade=True
    s=ob.modifiers.new('s','SMOOTH'); s.iterations=it; s.factor=.5
    for m in ('r','s'): bpy.ops.object.modifier_apply(modifier=m)
    if len(ob.data.polygons)>9000:
        d=ob.modifiers.new('d','DECIMATE'); d.ratio=9000/len(ob.data.polygons); bpy.ops.object.modifier_apply(modifier='d')
    ob.location=ob.location; act(ob); bpy.ops.object.transform_apply(location=True,rotation=True,scale=True); return smooth(_fin(ob,name,mat),80)
KN='/root/local/stickman-engine/.claude/skills/claude-3d-animated-shorts/engine/assets/props/kenney/'
def kenney(file,name,c,ry,h,recolor=None):
    old=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=KN+file+'.glb'); new=[o for o in bpy.data.objects if o not in old]
    ms=[o for o in new if o.type=='MESH']
    for o in ms:
        w=o.matrix_world.copy(); o.parent=None; o.matrix_world=w
    act(*ms); 
    if len(ms)>1: bpy.ops.object.join()
    ob=bpy.context.object
    for o in new:
        try:
            if o!=ob and o.name in bpy.data.objects: bpy.data.objects.remove(o)
        except ReferenceError: pass
    act(ob); bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    bb=[Vector(v) for v in ob.bound_box]; lo=Vector([min(v[i] for v in bb) for i in range(3)]); hi=Vector([max(v[i] for v in bb) for i in range(3)])
    k=h/(hi.z-lo.z); mid=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z))
    ob.data.transform(Matrix.Translation(T(*c))@Matrix.Rotation(ry,4,'Z')@Matrix.Scale(k,4)@Matrix.Translation(-mid)); ob.matrix_world=Matrix()
    ob.name=name; ob.data.name=name
    if recolor:
        for s in ob.material_slots:
            for key,mat in recolor.items():
                if key in s.material.name.lower(): s.material=mat
    return ob
PLACED=[]
def planes(o,g=0.0):
    me=o.data; mw=o.matrix_world; pts=[mw@v.co for v in me.vertices]; c=sum(pts,Vector())/len(pts); lo=[min(p[q] for p in pts) for q in range(3)]; hi=[max(p[q] for p in pts) for q in range(3)]
    k=[1+2*g/max(hi[q]-lo[q],1e-4) for q in range(3)]; P=[Vector([c[q]+(p[q]-c[q])*k[q] for q in range(3)]) for p in pts]; out=[]; r=mw.to_3x3()
    for f in me.polygons:
        if f.area<2e-6: continue
        n=r@f.normal
        for ax in range(3):
            if abs(n[ax])>.9995:
                v=[P[i] for i in f.vertices]; out.append((ax,sum(p[ax] for p in v)/len(v),[min(p[q] for p in v) for q in range(3)],[max(p[q] for p in v) for q in range(3)]))
    return out,k,c
def clash(pl):
    for ax,d,lo,hi in pl:
        o=[q for q in range(3) if q!=ax]
        for ax2,d2,lo2,hi2 in PLACED:
            if ax2==ax and abs(d-d2)<.00125 and all(min(hi[q],hi2[q])-max(lo[q],lo2[q])>5e-5 for q in o): return True
    return False
def nudge(obs):
    """Grow a part by the smallest sub-7 mm step that keeps its flush faces off every plane already placed."""
    bpy.context.view_layer.update()
    for o in obs:
        if len(o.data.polygons)>3000 or not o.data.polygons: continue
        for g in (0,.0014,.0028,.0042,.0056,-.0014,.0070):
            pl,k,c=planes(o,g)
            if not clash(pl) or o.get('keepuv'): break
        if g and not o.get('keepuv'):
            inv=o.matrix_world.inverted()
            for v in o.data.vertices: p=o.matrix_world@v.co; v.co=inv@Vector([c[q]+(p[q]-c[q])*k[q] for q in range(3)])
        PLACED.extend(pl)
def join(name,obs,origin=(0,0,0)):
    nudge(obs)
    for o in obs: srcuv(o)
    act(*obs)
    if len(obs)>1: bpy.ops.object.join()
    ob=bpy.context.object; ob.name=name; ob.data.name=name
    bpy.context.scene.cursor.location=T(*origin); act(ob); bpy.ops.object.origin_set(type='ORIGIN_CURSOR'); bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
    return ob
def srcuv(ob):
    if 'src' in ob.data.uv_layers: return
    keep=bool(ob.data.uv_layers) and ob.get('keepuv')
    if keep: ob.data.uv_layers[0].name='src'; return
    while ob.data.uv_layers: ob.data.uv_layers.remove(ob.data.uv_layers[0])
    uv=ob.data.uv_layers.new(name='src'); mw=ob.matrix_world; 
    for p in ob.data.polygons:
        n=p.normal; ax=max(range(3),key=lambda i:abs(n[i]))
        for li in p.loop_indices:
            v=mw@ob.data.vertices[ob.data.loops[li].vertex_index].co
            uv.data[li].uv=((v.y,v.z),(v.x,v.z),(v.x,v.y))[ax]
def bake(ob,res=1024,samples=24):
    srcuv(ob); ob.data.uv_layers['src'].active_render=True; b=ob.data.uv_layers.new(name='bake'); ob.data.uv_layers.active=b
    act(ob); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(66),island_margin=8/res/2,area_weight=.2); bpy.ops.object.mode_set(mode='OBJECT')
    r=bake_maps.run(low=ob.name,maps=['basecolor','normal','ao','roughness','metallic'],res=res,samples=samples,margin_px=8,pack_orm=True,out=f'{TMP}/bake',uv_layer='bake')
    f={k:(p if os.path.isabs(p) else bpy.path.abspath(p)) for k,p in r['maps'].items()}
    import numpy as np
    for k in ('basecolor','orm','normal'):
        im=bpy.data.images.load(f[k],check_existing=False); a=np.empty(im.size[0]*im.size[1]*4,dtype=np.float32); im.pixels.foreach_get(a); a=a.reshape(-1,4)[:,:3]
        assert a.max()>.02 and (k=='normal' or a.std()>1e-4),f'blank {k} map on {ob.name}'
        bpy.data.images.remove(im)
    ob.data.materials.clear(); n='M_'+ob.name
    bpm.run(name=n,textures=[f['basecolor'],f['normal'],f['orm']],objects=[ob.name])
    ob.data.uv_layers.remove(ob.data.uv_layers['src']); ob.data.uv_layers['bake'].active_render=True
    for p in ob.data.polygons: p.material_index=0
    return ob
REPORT=[]
def ship(asset,obs,note=''):
    names=[o.name for o in obs]; q=qa_check.run(objects=names,profile='render')
    r={'asset':asset,'pass':q['pass'],'errors':q['errors'][:6],'warnings':len(q['warnings']),'tris':sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in obs),'note':note}
    if q['pass']:
        e=export_asset.run(preset='gltf',objects=names,out=f'{OUT}/{asset}.glb',no_anim=True); r['mb']=round(os.path.getsize(f'{OUT}/{asset}.glb')/1e6,2)
    bpy.ops.wm.save_as_mainfile(filepath=f'{TMP}/{asset}.blend',compress=True)
    REPORT.append(r); print('SHIP',json.dumps(r),flush=True); return r
def done():
    print('@@JSON@@'+json.dumps({'ok':True,'pass':all(r['pass'] for r in REPORT),'assets':REPORT}),flush=True)

def imgbox(name,c,s,img,back='#e9e2d0',rx=0):
    """Box whose +z face carries an image (texture baked into the prop, not an overlay)."""
    ob=box(name,c,s,M('M_'+name+'_img',tex=img),bw=0,rx=rx); ob.data.materials.append(M('M_'+name+'_back',back,'fabric'))
    while ob.data.uv_layers: ob.data.uv_layers.remove(ob.data.uv_layers[0])
    uv=ob.data.uv_layers.new(name='UV'); fr=min(ob.data.polygons,key=lambda p:p.normal.y)
    for p in ob.data.polygons:
        p.material_index=0 if p==fr else 1
        vs=[ob.data.vertices[ob.data.loops[l].vertex_index].co for l in p.loop_indices]; w=max(v.x for v in vs)-min(v.x for v in vs) or 1; h=max(v.z for v in vs)-min(v.z for v in vs) or 1
        for l,v in zip(p.loop_indices,vs): uv.data[l].uv=((v.x-min(q.x for q in vs))/w,(v.z-min(q.z for q in vs))/h)
    ob['keepuv']=1; return ob
