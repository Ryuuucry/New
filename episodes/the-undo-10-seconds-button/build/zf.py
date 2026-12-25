import bpy,sys,collections
from mathutils import Vector
for f in sys.argv[sys.argv.index('--')+1:]:
    bpy.ops.wm.open_mainfile(filepath=f'/tmp/undo_blend/{f}.blend'); B=collections.defaultdict(list)
    for ob in bpy.context.scene.objects:
        if ob.type!='MESH': continue
        me=ob.data; par=list(range(len(me.vertices)))
        def fd(a):
            while par[a]!=a: par[a]=par[par[a]]; a=par[a]
            return a
        for e in me.edges: par[fd(e.vertices[0])]=fd(e.vertices[1])
        for p in me.polygons:
            if p.area<1e-5: continue
            n=ob.matrix_world.to_3x3()@p.normal; s=1 if (n.x+n.y*1.01+n.z*1.02)>0 else -1; n=n*s; vs=[ob.matrix_world@me.vertices[i].co for i in p.vertices]; d=n.dot(vs[0])
            lo=[min(v[i] for v in vs) for i in range(3)]; hi=[max(v[i] for v in vs) for i in range(3)]
            for k in (0,1): B[(round(n.x,2),round(n.y,2),round(n.z,2),int(d/.002+.5*k),k)].append((ob.name,fd(p.vertices[0]),d,lo,hi))
    seen=set()
    for k,L in B.items():
        if len(L)>400: continue
        for i,a in enumerate(L):
            for b in L[i+1:]:
                if (a[0],a[1])==(b[0],b[1]) or abs(a[2]-b[2])>.00101: continue
                ov=[min(a[4][q],b[4][q])-max(a[3][q],b[3][q]) for q in range(3)]
                ax=max(range(3),key=lambda q:abs(k[q])); o=[ov[q] for q in range(3) if q!=ax]
                if min(o)>1e-4:
                    key=(a[0],a[1],b[0],b[1])
                    if key in seen: continue
                    seen.add(key); c=lambda t:[round((t[3][q]+t[4][q])/2,3) for q in range(3)]; w=lambda t:[round(t[4][q]-t[3][q],3) for q in range(3)]
                    print('ZF',f,a[0],b[0],'n',k[:3],'A',c(a),w(a),'B',c(b),w(b))
