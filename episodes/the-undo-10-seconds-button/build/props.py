import sys; sys.path.insert(0,'/root/local/build')
from lib import *
only=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
def go(n): return not only or n in only
rnd=random.Random(7)
if go('button'):
    reset(); body=M('Body','#e9e4d8','plastic',.38); dark=M('Dark','#2c2e36','plastic',.5); red=M('Red','#d3221b','paint',.22); br=M('Brass',None,'brass'); tx=M('Engrave','#fff3d2','plastic',.45); led=M('Led','#ffd9a0','plastic',.25)
    rec=box('rec',(0,.056,.112),(.262,.082,.012),None,bw=0)
    base=box('b0',(0,.055,0),(.30,.11,.22),body,bw=.014,cut=[rec]); panel=box('panel',(0,.056,.1060),(.268,.088,.004),dark,bw=0)
    t1=text('t1','3 USES.',(0,.076,.1092),.040,.005,tx); t2=text('t2','FOR LIFE.',(0,.037,.1092),.040,.005,tx)
    top=box('top',(0,.112,0),(.262,.010,.182),dark,bw=.004); col=lathe('col',(0,.114,-.018),[(0,0),(.094,0),(.098,.006),(.094,.018),(.082,.020),(.082,.008),(0,.008)],br)
    feet=[cyl(f'f{i}',(sx*.115,.0,sz*.08),.014,.012,dark,n=20,bw=.002) for i,(sx,sz) in enumerate(((1,1),(-1,1),(1,-1),(-1,-1)))]
    b=join('button_base',[base,panel,t1,t2,top,col]+feet)
    cap=lathe('button_cap',(0,.121,-.018),[(0,-.0088),(.077,-.0088),(.079,.012),(.076,.030),(.064,.045),(.042,.054),(.018,.0575),(0,.058)],red,ang=80); cap=join('button_cap',[cap],(0,.121,-.018))
    L=[join(f'button_light{i+1}',[lathe(f'l{i}',(x,.110,.080),[(0,0),(.019,0),(.019,.007),(.0145,.017),(.007,.0215),(0,.0225)],led,n=28,ang=80)],(x,.114,.080)) for i,x in enumerate((-.092,0,.092))]
    bake(b,2048); bake(cap,512); [bake(l,256) for l in L]; ship('button',[b,cap]+L)
if go('mug'):
    reset(); w=M('Mug','#e8893a','ceramic',.18); wi=M('MugIn','#f7efe0','ceramic',.2); cf=M('Coffee','#3a1d0e','plastic',.12)
    m=lathe('m',(0,0,0),[(0,.002),(.050,0),(.057,.006),(.060,.03),(.062,.15),(.0605,.154),(.057,.152),(.055,.03),(.050,.014),(0,.012)],w)
    h=tube('h',[(.058,.118,0),(.098,.122,0),(.108,.080,0),(.092,.040,0),(.057,.036,0)],.0095,w); band=lathe('bd',(0,.112,0),[(.0605,0),(.0632,.002),(.0632,.016),(.0605,.018)],wi)
    md=band.modifiers.new('s','SOLIDIFY'); md.thickness=.002; act(band); bpy.ops.object.modifier_apply(modifier='s')
    a=join('mug',[m,h,band]); l=join('mug_liquid',[cyl('q',(0,.128,0),.0575,.006,cf,bw=.001)],(0,.128,0)); bake(a,1024); bake(l,256); ship('mug',[a,l])
if go('sandwich'):
    reset(); br=M('Bread','#d59a55','fabric',.9); cr=M('Crumb','#f3dcae','fabric',.95); le=M('Lettuce','#79b03a','plastic',.5); ch=M('Cheese','#f6b92c','plastic',.45); hm=M('Ham','#e58a82','plastic',.5)
    def layers(tag): return [box(tag+'1',(0,.016,0),(.25,.032,.19),br,bw=.011),sheet(tag+'2',lambda u,v:((u-.5)*.275,.040+.006*math.sin(u*31)*math.cos(v*23),(v-.5)*.215),34,26,le,.010),box(tag+'3',(0,.050,0),(.248,.012,.20),ch,bw=.003),box(tag+'4',(0,.061,0),(.242,.014,.188),hm,bw=.004),box(tag+'5',(0,.082,0),(.25,.034,.19),br,bw=.012)]
    K=[0]
    def boo(ob,op):
        i=K[0]%5; K[0]+=1; r=.060+.0035*((i*2)%5)-(.0022 if op=='INTERSECT' else 0); c=sph('cut',(.115,.05,.02),(r,.12,r),None,seg=48); md=ob.modifiers.new('b','BOOLEAN'); md.object=c; md.operation=op; md.solver='EXACT'; act(ob); bpy.ops.object.modifier_apply(modifier='b'); bpy.data.objects.remove(c); return ob
    A=[boo(o,'DIFFERENCE') for o in layers('a')]; B=[o for o in (boo(o,'INTERSECT') for o in layers('b')) if len(o.data.polygons)]
    a=join('sandwich',A); b=join('sandwich_bite',B); bake(a); bake(b,512); ship('sandwich',[a,b])
if go('plate'):
    reset(); p=join('plate',[lathe('p',(0,0,0),[(0,.004),(.09,0),(.10,.004),(.165,.020),(.168,.024),(.163,.026),(.10,.012),(0,.011)],M('Plate','#dfe9ee','ceramic',.2),n=64)]); bake(p,512); ship('plate',[p])
if go('helmet'):
    reset(); bl=M('Shell','#2f7fd0','paint',.25); wh=M('Stripe','#f4f2ea','paint',.3); dk=M('Pad','#22242b','rubber',.8)
    n=56; prof=lambda R,H:[(R*math.cos(a),H*math.sin(a)) for a in [i*math.pi/2/14 for i in range(14)]]+[(0,H)]
    s=lathe('s',(0,.10,0),[(.262,.004)]+prof(.300,.215)+[],bl,n=n,ang=80); md=s.modifiers.new('x','SOLIDIFY'); md.thickness=.016; md.offset=-1; act(s); bpy.ops.object.modifier_apply(modifier='x')
    cuts=[box(f'c{i}',(x,.27,.0),(.030,.12,.20),None,bw=0) for i,x in enumerate((-.16,-.08,.08,.16))]; apply_stack.run(objects=[s.name],preset='midpoly',width=.004,segments=2,cutters=[c.name for c in cuts],apply=True); [bpy.data.objects.remove(c) for c in cuts]
    inn=lathe('i',(0,.10,0),prof(.284,.198),dk,n=n,ang=80); rim=tube('r',[(.292*math.cos(a),.104,.292*math.sin(a)) for a in [k*math.pi/8 for k in range(16)]],.013,dk,cyclic=True)
    st=sheet('t',lambda u,v:((v-.5)*.052,.10+.219*math.sin(math.pi*(.04+.92*u)),.304*math.cos(math.pi*(.04+.92*u))),40,3,wh,.006)
    sp=[tube(f'p{q}',[(q*.285,.108,.02),(q*.268,-.05,.055),(q*.17,-.215,.06),(0,-.262,.055)],.0075,dk) for q in (-1,1)]
    h=join('helmet',[s,inn,rim,st]+sp); bake(h); ship('helmet',[h])
if go('bubblewrap'):
    reset(); w=M('Wrap','#cfe6f2','plastic',.12); bm=lathe('w',(0,0,0),[(.185,-.02),(.212,.06),(.222,.18),(.212,.30),(.186,.385)],w,n=72,ang=80); md=bm.modifiers.new('x','SOLIDIFY'); md.thickness=.012; act(bm); bpy.ops.object.modifier_apply(modifier='x'); O=[bm]
    for j in range(9):
        y=.0+j*.044; R=.186+.036*math.sin(math.pi*min(1,max(0,(y+.02)/.405)))
        for k in range(28): a=2*math.pi*(k+.5*(j%2))/28; O.append(sph(f'b{j}_{k}',(R*math.cos(a),y,R*math.sin(a)),(.017,.017,.017),w,seg=10))
    b=join('bubblewrap',O); bake(b); ship('bubblewrap',[b])
if go('dog'):
    reset(); f=M('Fur','#c98a45','fabric',.9); c=M('Cream','#f3e3c4','fabric',.9); d=M('EarFur','#7d4d25','fabric',.9); k=M('Nose','#241a18','plastic',.25); rd=M('Collar','#c9302c','fabric',.7); wt=M('EyeW','#ffffff','plastic',.2)
    body=blob('body',[((0,.17,-.05),(.115,.15,.135)),((0,.28,.03),(.092,.15,.092)),((0,.41,.07),(.105,.100,.105)),((0,.385,.155),(.055,.045,.07)),((-.095,.09,.00),(.05,.085,.10)),((.095,.09,.00),(.05,.085,.10)),((-.052,.12,.10),(.031,.13,.033)),((.052,.12,.10),(.031,.13,.033)),((-.052,.022,.125),(.036,.024,.05)),((.052,.022,.125),(.036,.024,.05)),((-.10,.022,.08),(.035,.024,.06)),((.10,.022,.08),(.035,.024,.06))],f)
    ch=blob('chest',[((0,.25,.092),(.052,.095,.040)),((0,.368,.185),(.046,.030,.046))],c,.009)
    ears=[blob(f'ear{q}',[((q*.098,.425,.06),(.026,.075,.042)),((q*.108,.375,.066),(.023,.05,.036))],d,.008) for q in (-1,1)]
    ey=[sph(f'e{q}',(q*.042,.432,.166),(.016,.020,.011),k,seg=20) for q in (-1,1)]+[sph(f'g{q}',(q*.042-.005,.439,.1755),(.0052,.0060,.0035),wt,seg=12) for q in (-1,1)]
    no=sph('n',(0,.395,.226),(.022,.016,.014),k,seg=20); co=tube('co',[(.090*math.cos(a),.318+.012*math.sin(a),.045+.090*math.sin(a)) for a in [i*math.pi/6 for i in range(12)]],.012,rd,cyclic=True); tag=cyl('tg',(0,.314,.137),.018,.008,M('Tag',None,'brass'),axis='z',n=24,bw=.002)
    b=join('dog',[body,ch,*ears,*ey,no,co,tag]); t=join('dog_tail',[tube('ta',[(0,.09,-.16),(0,.12,-.23),(0,.20,-.27),(0,.27,-.25)],.024,f)],(0,.09,-.16)); bake(b); bake(t,256); ship('dog',[b,t])
if go('pigeon'):
    reset(); g=M('Grey','#8e97a6','fabric',.8); dk=M('DGrey','#5b6473','fabric',.8); o=M('Beak','#e8a04a','plastic',.4); k=M('Eye','#1c1a1e','plastic',.2); nk=M('Neck','#4f8a78','plastic',.3)
    b=blob('b',[((0,0,0),(.055,.055,.115)),((0,.045,.095),(.036,.05,.036)),((0,.085,.115),(.034,.032,.036)),((0,-.005,-.13),(.035,.012,.06))],g,.006); n=blob('n',[((0,.045,.098),(.0385,.026,.0385))],nk,.006)
    be=cyl('be',(0,.083,.158),.010,.030,o,axis='z',n=16,r2=.001); ey=[sph(f'e{q}',(q*.030,.092,.128),(.007,.008,.007),k,seg=12) for q in (-1,1)]
    P=join('pigeon',[b,n,be,*ey]); W=[]
    for q in (-1,1): W.append(join('pigeon_wingR' if q>0 else 'pigeon_wingL',[blob(f'w{q}',[((q*.10,.02,.01),(.075,.010,.055)),((q*.19,.02,-.015),(.075,.007,.040))],dk,.005)],(q*.035,.02,.01)))
    bake(P,512); [bake(w,256) for w in W]; ship('pigeon',[P]+W)
if go('clock'):
    reset(); r=M('Rim','#2f3340','plastic',.35); fc=M('Face','#f8f4e8','plastic',.6); k=M('Hand','#23232a','plastic',.5); rd=M('Sec','#cf3527','plastic',.4)
    O=[cyl('b',(0,0,.015),.17,.03,r,axis='z',n=64,bw=.005),cyl('f',(0,0,.0285),.152,.010,fc,axis='z',n=64,bw=.001)]
    for i in range(12): a=i*math.pi/6; O.append(box(f't{i}',(.128*math.sin(a),.128*math.cos(a),.0345),(.010,.034 if i%3==0 else .018,.006),k,bw=0,rz=0,ry=0)); O[-1].rotation_euler=(0,a,0); act(O[-1]); bpy.ops.object.transform_apply(location=False,rotation=True,scale=False)
    c=join('clock',O); h=join('clock_hour',[box('h',(0,.032,.0375),(.014,.082,.010),k,bw=.002)],(0,0,.0375)); m=join('clock_min',[box('m',(0,.048,.0435),(.009,.118,.006),k,bw=.002),cyl('hub',(0,0,.0430),.013,.014,rd,axis='z',n=24,bw=.002)],(0,0,.0435))
    bake(c,1024); bake(h,256); bake(m,256); ship('clock',[c,h,m])
if go('paperball'):
    reset(); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=.045); p=bpy.context.object
    for v in p.data.vertices: v.co*=1+rnd.uniform(-.16,.10)
    _=join('paperball',[__import__('lib')._fin(p,'p',M('Paper','#f4f1e8','fabric',.9))]); bake(_,256); ship('paperball',[_])
if go('bin'):
    reset(); b=lathe('b',(0,0,0),[(0,0),(.095,0),(.125,.28),(.132,.285),(.130,.292),(.119,.288),(.089,.010),(0,.010)],M('Bin','#54707a','plastic',.5)); b=join('bin',[b]); bake(b,512); ship('bin',[b])
if go('calendar'):
    reset(); c=imgbox('cal',(0,0,.012),(.62,.72,.022),TMP+'/img/calendar_basecolor.png'); n=cyl('n',(0,.355,.026),.012,.02,M('Pin','#c9302c','plastic',.3),axis='z',n=20,bw=.002); n.data.name='n'; j=join('calendar',[c,n]); bake(j,1024); ship('calendar',[j])
if go('creditbook'):
    reset(); b=join('creditbook',[imgbox('cb',(0,.12,0),(.055,.24,.17),TMP+'/img/creditbook_basecolor.png',back='#4d5f52')]); bake(b,512); ship('creditbook',[b],'hidden credit "Drayn" on spine')
if go('shelf'):
    reset(); wd=M('Wood',tex='wood_table_001'); ir=M('Iron','#33343a','plastic',.45); O=[box('p',(0,-.022,0),(1.7,.044,.30),wd,bw=.006)]
    for x in (-.6,.6): O.append(box(f'k{x}',(x,-.10,-.13),(.03,.14,.02),ir,bw=.003)); O.append(tube(f'kk{x}',[(x,-.155,-.125),(x,-.08,-.03),(x,-.035,.09)],.009,ir))
    x=-.80; cols=['#b8402f','#2f5f7a','#d9a441','#5a7a4a','#7a4a6a']
    for i in range(5): w=rnd.uniform(.035,.055); h=rnd.uniform(.20,.27); O.append(box(f'bk{i}',(x+w/2,h/2-.002,-.02),(w,h,.18),M(f'Bk{i}',cols[i],'fabric',.8),bw=.004)); x+=w-.0015+.002
    O.append(lathe('vase',(.66,-.002,-.03),[(0,0),(.045,0),(.065,.05),(.055,.12),(.030,.16),(.036,.18),(.030,.178),(.024,.16),(.045,.11),(0,.02)],M('Vase','#3f8a86','ceramic',.25)))
    s=join('shelf',O); bake(s,1024); ship('shelf',[s])
done()
