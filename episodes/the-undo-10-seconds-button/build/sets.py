import sys; sys.path.insert(0,'/root/local/build')
from lib import *
only=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
def go(n): return not only or n in only
rnd=random.Random(11)
def window(tag,x,y,z,w,h,mat,nx=2,ny=2):
    """frame sits in a wall opening; z = wall front face"""
    t=.055; O=[box(tag+'a',(x,y+h/2,z-.04),(w+.12,t,.13),mat),box(tag+'b',(x,y-h/2,z-.04),(w+.12,t,.13),mat),box(tag+'c',(x-w/2,y,z-.041),(t,h-.004,.126),mat),box(tag+'d',(x+w/2,y,z-.041),(t,h-.004,.126),mat),box(tag+'s',(x,y-h/2-.04,z+.045),(w+.26,.04,.20),mat)]
    for i in range(1,nx): O.append(box(f'{tag}v{i}',(x-w/2+w*i/nx,y,z-.045),(.032,h+.01,.05),mat,bw=.004))
    for i in range(1,ny): O.append(box(f'{tag}h{i}',(x,y-h/2+h*i/ny,z-.047),(w+.01,.030,.040),mat,bw=.004))
    return O
def curtain(name,x,y0,y1,z,w,mat,folds=5,ph=0):
    return sheet(name,lambda u,v:(x+(u-.5)*w*(1+.10*(1-v)),y0+(y1-y0)*v,z+.030*math.sin(u*math.pi*2*folds+ph)*(1.1-.4*v)),folds*10,8,mat,.010)
def books(tag,x0,x1,y,z,d,hm):
    cols=['#a8402f','#2f5f7a','#d1a045','#5a7a4a','#734a68','#c9bda2','#37424f','#c46a3a']; O=[]; x=x0; i=0
    while x<x1-.06:
        w=rnd.uniform(.032,.058); h=rnd.uniform(.72,.97)*hm; O.append(box(f'{tag}{i}',(x+w/2,y+h/2-.002,z),(w,h,d),M(f'BK{rnd.randrange(8)}'if False else f'BK{i%8}',cols[i%8],'fabric',.8),bw=.004)); x+=w+.0015 if False else w-.0012; i+=1
    return O
def shell(name,w,d,h,floor,wall,trim,zb,win=None,side=True,ftile=.5,wtile=.4,fl=None):
    F=[box(name+'_f',(0,-.05,zb+d/2),(w,.1,d),M('Floor',tex=floor,tile=ftile,tint=fl),bw=0)]
    W=M('Wall',tex=wall[0],tile=wtile,tint=wall[1]); cut=[box('cw',(win[0],win[1],zb-.05),(win[2],win[3],.4),None,bw=0)] if win else None
    B=[box(name+'_b',(0,h/2-.01,zb-.05),(w,h,.1),W,bw=0,cut=cut)]
    if side: B+=[box(name+'_l',(-w/2-.049,h/2-.012,zb+d/2),(.1,h,d+.18),W,bw=0),box(name+'_r',(w/2+.049,h/2-.012,zb+d/2),(.1,h,d+.18),W,bw=0)]
    B.append(box(name+'_t',(0,.055,zb+.008),(w-.01,.12,.026),trim))
    return F,B
if go('office'):
    reset(); wh=M('Trim','#efe9dc','plastic',.5); wd=M('DeskW',tex='wood_table_001',tile=.8); wd2=M('ShelfW','#8a5a38','fabric',.6); st=M('Steel','#3a3f49','plastic',.4)
    F,B=shell('off',5.2,4.4,2.7,'wood_floor',('beige_wall_001','#cfdcd2'),wh,-1.7,win=(-1.0,1.42,1.1,1.25))
    fl=join('office_floor',F); wl=join('office_walls',B); W=window('w',-1.0,1.42,-1.7,1.1,1.25,wh)
    cu=M('Curtain','#d98a4e','fabric',.95); W+=[curtain('cl',-1.70,.45,2.16,-1.60,.34,cu),curtain('cr',-.30,.45,2.16,-1.60,.30,cu,ph=1),cyl('rod',(-1.0,2.17,-1.60),.014,1.85,st,axis='x',n=20),box('rb1',(-1.86,2.17,-1.655),(.03,.05,.12),st,bw=.003),box('rb2',(-.14,2.17,-1.655),(.03,.05,.12),st,bw=.003)]
    # pinboard
    ck=M('Cork','#c39a68','fabric',.95); W+=[box('pb',(.42,1.42,-1.685),(.86,.62,.04),ck,bw=.003)]+[box(f'pf{i}',c,s,wd2,bw=.004) for i,(c,s) in enumerate([((.42,1.735,-1.675),(.94,.045,.06)),((.42,1.105,-1.675),(.94,.045,.06)),((-.03,1.42,-1.676),(.045,.66,.058)),((.87,1.42,-1.676),(.045,.66,.058))])]
    for i,(x,y,w,h,c) in enumerate([(.13,1.56,.15,.18,'#f6ead0'),(.36,1.50,.18,.13,'#f2c84b'),(.62,1.58,.13,.13,'#8cc3d8'),(.24,1.28,.14,.14,'#e98f7a'),(.52,1.27,.20,.15,'#f6ead0'),(.74,1.36,.11,.17,'#a8cf8e')]):
        W.append(box(f'n{i}',(x,y,-1.6635),(w,h,.006),M(f'Note{i}',c,'fabric',.9),bw=0,rz=rnd.uniform(-.12,.12))); W.append(sph(f'np{i}',(x,y+h*.36,-1.657),(.011,.011,.010),M('Pin','#c9302c','plastic',.3),seg=12))
    det=join('office_decor',W)
    # bookcase
    K=[box('bcb',(1.52,1.0,-1.655),(1.18,2.0,.05),wd2)]+[box(f'bcs{q}',(1.52+q*.575,1.0,-1.50),(.045,2.0,.32),wd2) for q in (-1,1)]+[box(f'bch{i}',(1.52,y,-1.501),(1.12,.035,.31),wd2,bw=.004) for i,y in enumerate((.10,.50,.90,1.30,1.70,1.985))]
    K+=books('ba',.975,2.02,.517,-1.51,.21,.34)+books('bb',.975,1.60,.917,-1.51,.21,.34)+books('bc0',1.45,2.05,1.317,-1.51,.21,.34)+books('bd',.975,1.35,1.717,-1.51,.21,.24)
    K+=[box('bx',(1.36,.24,-1.49),(.52,.25,.22),M('Box','#cfa877','fabric',.9),bw=.01),lathe('pot',(1.85,.916,-1.48),[(0,0),(.05,0),(.072,.11),(.078,.115),(.070,.118),(0,.105)],M('Pot','#d8694a','ceramic',.4)),lathe('glb',(1.72,1.716,-1.48),[(0,0),(.05,0),(.05,.012),(.012,.02),(.012,.05),(0,.05)],M('Br',None,'brass')),sph('gl',(1.72,1.835,-1.48),(.078,.078,.078),M('Globe','#3f86b0','plastic',.4))]
    for i in range(9): a=i*2.4; K.append(sph(f'lf{i}',(1.85+.055*math.cos(a),1.085+.022*(i%4),-1.48+.05*math.sin(a)),(.022,.075,.012),M('Leaf','#4f8a45','plastic',.6),rz=.5*math.cos(a),rx=.5*math.sin(a),seg=14))
    bc=join('office_bookcase',K)
    D=[box('dt',(0,.60,.05),(1.70,.045,.72),wd,bw=.010)]+[box(f'dl{i}',(x,.29,z),(.055,.585,.055),st,bw=.005) for i,(x,z) in enumerate(((-.78,-.24),(-.78,.34),(.78,-.24),(.78,.34)))]+[box('dm',(0,.50,-.24),(1.54,.16,.022),wd,bw=.004),box('dbar',(0,.05,.34),(1.54,.035,.035),st,bw=.004)]
    dk=join('office_desk',D)
    rg=join('office_rug',[cyl('rg',(0,.011,.05),1.35,.018,M('Rug','#8fb3b0','fabric',.95),n=72,bw=.006),cyl('rg2',(0,.0225,.05),1.12,.009,M('Rug2','#e6dcc4','fabric',.95),n=72,bw=.002)])
    bake(fl); bake(wl); bake(det); bake(bc); bake(dk,2048); bake(rg,512); ship('set_office',[fl,wl,det,bc,dk,rg])
if go('chair'):
    reset(); g=M('Seat','#4a7f8c','fabric',.9); k=M('Dark','#2b2d34','plastic',.45)
    O=[box('se',(0,.445,0),(.48,.085,.44),g,bw=.030),box('bk',(0,.77,-.215),(.44,.48,.075),g,bw=.030,rx=-.06),box('sp',(0,.52,-.235),(.07,.22,.03),k),cyl('po',(0,.24,0),.028,.34,k,n=24),cyl('hb',(0,.085,0),.05,.06,k,n=24)]
    for i in range(5): a=i*2*math.pi/5+.3; O+=[tube(f'lg{i}',[(0,.09,0),(.13*math.cos(a),.085,.13*math.sin(a)),(.25*math.cos(a),.058,.25*math.sin(a))],.016,k),sph(f'wh{i}',(.25*math.cos(a),.030,.25*math.sin(a)),(.026,.030,.026),k,seg=16)]
    c=join('chair',O); bake(c); ship('chair',[c])
if go('lamp'):
    reset(); r=M('LampR','#d8a12c','paint',.3); O=[cyl('b',(0,.012,0),.085,.024,r,n=40,bw=.006),tube('a',[(0,.02,0),(.05,.20,0),(-.02,.36,0),(-.10,.43,.02)],.009,r),lathe('s',(-.13,.345,.03),[(.090,0),(.092,.004),(.048,.085),(.020,.105),(0,.108)],r,ang=60)]
    md=O[2].modifiers.new('s','SOLIDIFY'); md.thickness=.004; act(O[2]); bpy.ops.object.modifier_apply(modifier='s')
    a=join('lamp',O); b=join('lamp_bulb',[sph('bl',(-.13,.405,.03),(.030,.050,.030),M('Bulb','#fff2cf','plastic',.3),seg=20)],(-.13,.395,.03)); bake(a,512); bake(b,256); ship('lamp',[a,b])
if go('bedroom'):
    reset(); wh=M('Trim','#e4e0d6','plastic',.5); wd=M('W','#6e4a34','fabric',.55); bl=M('Blanket','#3f6fa8','fabric',.95); sh=M('Sheet','#e9edf2','fabric',.95); pl=M('Pillow','#f1ede2','fabric',.95)
    F,B=shell('bed',4.4,3.8,2.6,'wood_floor',('beige_wall_001','#8fa3bd'),wh,-1.3,win=(-1.15,1.5,.9,1.15)); fl=join('bedroom_floor',F); wl=join('bedroom_walls',B)
    W=window('w',-1.15,1.5,-1.3,.9,1.15,wh)+[curtain('c1',-1.72,.4,2.16,-1.20,.26,M('Cu','#5a6f94','fabric',.95)),curtain('c2',-.60,.4,2.16,-1.20,.24,M('Cu','#5a6f94'),ph=1),cyl('rod',(-1.15,2.17,-1.20),.013,1.6,wd,axis='x',n=16),box('r1',(-1.9,2.17,-1.255),(.03,.05,.12),wd,bw=.003),box('r2',(-.4,2.17,-1.255),(.03,.05,.12),wd,bw=.003)]
    W+=[box('wr',(1.62,1.02,-1.02),(.82,2.0,.52),wd,bw=.012),box('wd1',(1.42,1.05,-.755),(.385,1.80,.03),M('Wd2','#7f573c','fabric',.5)),box('wd2',(1.82,1.05,-.755),(.385,1.80,.03),M('Wd2','#7f573c'))]+[sph(f'kn{q}',(1.62+q*.05,1.05,-.73),(.014,.014,.018),M('Br',None,'brass'),seg=14) for q in (-1,1)]+[box('wt',(1.62,.03,-1.02),(.78,.07,.48),wd)]
    det=join('bedroom_decor',W)
    O=[box('hb',(0,.62,-1.20),(1.34,1.10,.09),wd,bw=.03),box('hbp',(0,.72,-1.150),(1.16,.66,.03),M('Pad','#a9b8c9','fabric',.9),bw=.012),box('fr',(0,.20,-.26),(1.26,.16,1.86),wd,bw=.012),box('mt',(0,.36,-.26),(1.22,.22,1.80),sh,bw=.05),box('fb',(0,.32,.69),(1.34,.56,.07),wd,bw=.025)]
    O+=[box(f'ft{i}',(x,.065,z),(.07,.14,.07),wd) for i,(x,z) in enumerate(((-.57,-1.1),(.57,-1.1),(-.57,.60),(.57,.60)))]
    for i,(x,y,z,rx,ry) in enumerate(((-.27,.62,-1.00,-.45,.05),(.28,.62,-1.00,-.45,-.06),(0,.70,-.93,-.42,.0))):
        O.append(sph(f'pl{i}',(x,y,z),(.32,.21,.095),pl,rx=rx,ry=ry,seg=36))
    O.append(sheet('blk',lambda u,v:((u-.5)*1.40,.512+.10*math.exp(-((u-.5)/.20)**2)*(1-.65*v)+.012*math.sin(u*19+v*7)+.010*math.sin(v*17)-.32*max(0,abs(u-.5)-.44)/.06*.6,-.62+v*1.26),44,40,bl,.028)); O.append(sheet('fold',lambda u,v:((u-.5)*1.385,.550+.105*math.exp(-((u-.5)/.20)**2)+.010*math.sin(u*19)-.30*max(0,abs(u-.5)-.44)/.06*.6,-.64+v*.18),44,8,sh,.024))
    O+=[box('nt',(-.98,.24,-1.0),(.46,.46,.42),wd,bw=.012),box('ntd',(-.98,.30,-.785),(.38,.16,.02),M('Wd2','#7f573c')),sph('ntk',(-.98,.30,-.768),(.014,.014,.014),M('Br',None,'brass'),seg=14)]
    bd=join('bedroom_bed',O); bake(fl); bake(wl); bake(det); bake(bd); ship('set_bedroom',[fl,wl,det,bd])
if go('lobby'):
    reset(); wh=M('Trim','#ded6c4','plastic',.5); br=M('Brass',None,'brass'); wd=M('W','#7a4b30','fabric',.5); stn=M('Stone',tex='white_plaster_02',tile=.6,tint='#c9c2b4'); rn=M('Runner','#a33b33','fabric',.95)
    F,B=shell('lob',5.2,3.8,3.2,'white_plaster_02',('beige_wall_001','#c2b9a2'),wd,-1.3,win=(-1.45,1.12,1.0,2.15),fl='#8f9a9a'); 
    B.append(box('wains',(.62,.52,-1.293),(3.1,.90,.03),M('Wains','#5f7a72','fabric',.7),bw=.004)); B.append(box('wtr',(.62,.985,-1.28),(3.12,.045,.06),wd,bw=.006))
    fl=join('lobby_floor',F); wl=join('lobby_walls',B); S=[]
    for i in range(9): S.append(box(f's{i}',(.42+(i*.27+(2.6-i*.27)*.5)-.13,.0+.0825*(i+1)-.004*i*0,-.72),(2.6-i*.27,.165*(i+1),1.02),stn,bw=.006) if False else box(f's{i}',(.28+i*.27+.145,(i+1)*.075,-.72),(.292,(i+1)*.15,1.0-.004*i),stn,bw=.006)); S.append(box(f'r{i}',(.28+i*.27+.135,(i+1)*.15+.0045,-.72),(.285,.013,.62),rn,bw=.003))
    stp=join('lobby_stairs',S)
    R=[cyl('np',(.36,.46,-.20),.036,.94,wd,n=28,bw=.004),sph('nb',(.36,.965,-.20),(.058,.058,.058),br,seg=24),tube('rl',[(.36,.86,-.20),(1.4,.86+1.04*.5556,-.20),(2.68,.86+2.32*.5556,-.20)],.028,wd)]
    for i in range(1,9): x=.28+i*.27+.145; R.append(cyl(f'ba{i}',(x,((i+1)*.15-.01+.86+(x-.36)*.5556)/2,-.20),.011,.86+(x-.36)*.5556-(i+1)*.15+.02,br,n=14,bw=.001))
    ral=join('lobby_rail',R)
    D=[box('df1',(-1.99,1.12,-1.29),(.09,2.26,.16),wd),box('df2',(-.91,1.12,-1.29),(.09,2.26,.16),wd),box('df3',(-1.45,2.22,-1.291),(1.15,.09,.156),wd),box('dm',(-1.45,1.10,-1.30),(.05,2.18,.06),wd,bw=.006),box('dk',(-1.45,.138,-1.302),(1.02,.22,.05),br,bw=.004),tube('dh',[(-1.53,.95,-1.28),(-1.55,1.0,-1.215),(-1.55,1.22,-1.215),(-1.53,1.27,-1.28)],.012,br)]
    pl=M('Plate','#23414a','plastic',.4); cr=M('Cream','#f6ecd2','plastic',.5)
    D+=[box('sp',(-.26,1.80,-1.272),(.62,.34,.03),pl,bw=.008),text('st','STAIRS',(-.26,1.72,-1.255),.135,.010,cr),box('ar1',(-.26,1.855,-1.256),(.026,.085,.010),cr,bw=0),lathe('arh',(-.30,1.505,-1.256),[(0,0),(.055,0),(0,.055)],cr,n=4) if False else box('arh',(-.26,1.892,-1.2565),(.055,.055,.0085),cr,bw=0,rz=math.pi/4)]
    D+=[cyl('scb',(.62,1.95,-1.27),.05,.05,br,axis='z',n=24),tube('sca',[(.62,1.95,-1.26),(.62,1.90,-1.17),(.62,1.96,-1.13)],.010,br),lathe('scs',(.62,1.95,-1.13),[(0,0),(.04,.0),(.085,.13),(.083,.133),(.036,.006),(0,.006)],M('Shade','#ffe2ab','ceramic',.4))]
    D+=[lathe('pt',(-.72,-.002,-1.02),[(0,0),(.11,0),(.15,.25),(.16,.255),(.145,.26),(0,.235)],M('Pot','#4b7f86','ceramic',.3))]+[sph('core',(-.72,.34,-1.02),(.085,.20,.085),M('Leaf','#3f7a45','plastic',.6),seg=20)]+[sph(f'lf{i}',(-.72+.10*math.cos(i*2.4),.42+.05*(i%4),-1.02+.09*math.sin(i*2.4)),(.035,.20,.014),M('Leaf','#3f7a45','plastic',.6),rz=.45*math.cos(i*2.4),rx=.45*math.sin(i*2.4),seg=14) for i in range(11)]
    det=join('lobby_decor',D); bake(fl); bake(wl); bake(stp); bake(ral,512); bake(det); ship('set_lobby',[fl,wl,stp,ral,det])
if go('snow'):
    reset(); sn=M('Snow','#eef4fa','fabric',.95); wh=M('Trim','#efe9dc','plastic',.5); gl=M('Glass','#5c7f92','plastic',.12); wd=M('Fence','#7b5a44','fabric',.8)
    gr=join('snow_ground',[sheet('g',lambda u,v:((u-.5)*9,.018*math.sin(u*23)*math.cos(v*17)*(1 if v<.40 or v>.62 else .25)+.075*max(0,(v-.74)/.26)-.02,-2.2+v*5.2),70,40,sn,.05)]); B=[]
    for k,(x,w,c,a) in enumerate(((-2.35,2.2,'#b0604a','#d9a441'),(0,2.5,'#5f8596','#c9463a'),(2.45,2.4,'#c9a368','#4f7f63'))):
        wm=M(f'Wl{k}',c,'fabric',.85); B+=[box(f'b{k}',(x,1.41,-2.45),(w-.004,3.06,.60),wm,bw=.01),box(f'sw{k}',(x-.32,.98,-2.140),(w*.52,1.05,.05),gl,bw=.004),box(f'dr{k}',(x+w*.33,.82,-2.140),(.52,1.60,.05),M(f'Dr{k}',a,'plastic',.4),bw=.006),box(f'dg{k}',(x+w*.33,1.12,-2.118),(.34,.72,.03),gl,bw=.004)]
        B+=[box(f'wf{k}{i}',(x-.32+dx,.98+dy,-2.115),(sx,sy,.04),wh,bw=.004) for i,(dx,dy,sx,sy) in enumerate(((0,.52,w*.52+.06,.05),(0,-.52,w*.52+.06,.07),(-w*.26,0,.05,1.06),(w*.26,0,.05,1.06),(0,0,.03,1.03)))]
        B.append(box(f'fs{k}',(x,1.86,-2.125),(w*.96,.28,.08),M(f'Fs{k}',a,'plastic',.45),bw=.008)); B.append(sheet(f'aw{k}',lambda u,v,x=x,w=w:(x+(u-.5)*w*.94,1.72-.24*v-.012*(1 if int(u*14.01)%2 else 0),-2.12+.50*v),28,6,M(f'Aw{k}',a,'fabric',.9),.02)); B.append(sheet(f'as{k}',lambda u,v,x=x,w=w:(x+(u-.5)*w*.95,1.752-.235*v+.012*math.sin(u*21+k),-2.12+.51*v),28,6,sn,.05)); B.append(sheet(f'rf{k}',lambda u,v,x=x,w=w:(x+(u-.5)*(w+.05),2.955+.03*math.sin(u*17+k)*math.sin(v*3.1),-2.78+v*.72),24,6,sn,.11))
    bd=join('snow_shops',B); P=[]
    for i in range(22): x=-3.3+i*.315; P+=[box(f'p{i}',(x,.26,1.02),(.085,.56,.030),wd,bw=.006),sph(f'ps{i}',(x,.555,1.02),(.062,.034,.036),sn,seg=14)]
    P+=[box(f'pr{i}',(0,y,.995),(7.0,.05,.032),wd,bw=.005) for i,y in enumerate((.16,.42))]+[sheet('psn',lambda u,v:((u-.5)*7.0,.452+.007*math.sin(u*60),.972+v*.040),80,3,sn,.022)]
    fe=join('snow_fence',P); T=[]
    for q,(x,z) in enumerate(((-1.35,-1.45),(2.0,-1.5))): T+=[tube(f'tr{q}',[(x,-.05,z),(x+.03,.7,z),(x-.03,1.5,z)],.065,wd)]+[tube(f'br{q}{i}',[(x+.0,.95+.14*i,z),(x+.24*math.cos(i*2.3),1.35+.17*i,z+.2*math.sin(i*2.3)),(x+.42*math.cos(i*2.3),1.75+.18*i,z+.30*math.sin(i*2.3))],.022,wd) for i in range(5)]+[sph(f'sn{q}{i}',(x+.40*math.cos(i*2.3),1.75+.18*i,z+.29*math.sin(i*2.3)),(.16,.07,.12),sn,seg=18) for i in range(5)]
    tr=join('snow_trees',T); bake(gr); bake(bd); bake(fe,512); bake(tr,512); ship('set_snow',[gr,bd,fe,tr])
if go('living'):
    reset(); wh=M('Trim','#e8e4da','plastic',.5); wd=M('W',tex='wood_table_001',tile=.8); co=M('Couch','#6f7f8e','fabric',.95); cu=M('Cushion','#7d8d9c','fabric',.95); yl=M('Pil','#cf9a45','fabric',.95)
    F,B=shell('liv',5.0,4.2,2.7,'wood_floor',('white_plaster_02','#cfd0c8'),wh,-1.4,win=(-1.42,1.45,.95,1.25),fl='#b9aa98'); fl=join('living_floor',F); wl=join('living_walls',B)
    W=window('w',-1.42,1.45,-1.4,.95,1.25,wh)+[cyl('rod',(-1.42,2.19,-1.29),.013,1.7,wd,axis='x',n=16),box('r1',(-2.2,2.19,-1.35),(.03,.05,.14),wd,bw=.003),box('r2',(-.64,2.19,-1.35),(.03,.05,.14),wd,bw=.003)]
    W+=[lathe('pt',(1.75,-.002,-1.0),[(0,0),(.12,0),(.16,.27),(.17,.275),(.155,.28),(0,.255)],M('Pot','#b06a4c','ceramic',.4))]+[sph(f'lf{i}',(1.75+.13*math.cos(i*2.4),.55+.07*(i%5),-1.0+.12*math.sin(i*2.4)),(.05+.0013*i,.27+.007*i,.013+.0009*i),M('Leaf','#54804e','plastic',.6),rz=(.42+.017*i)*math.cos(i*2.4),rx=(.42+.017*i)*math.sin(i*2.4),seg=16) for i in range(13)]
    det=join('living_decor',W)
    O=[box('cb',(0,.20,-.62),(1.90,.24,.80),co,bw=.05),box('bk',(0,.62,-.96),(1.80,.62,.22),co,bw=.08,rx=-.05)]+[box(f'ar{q}',(q*.93,.39,-.60),(.22,.46,.82),co,bw=.085) for q in (-1,1)]+[box(f'cs{q}',(q*.415,.385,-.555),(.822,.17,.68),cu,bw=.055) for q in (-1,1)]+[box(f'cb{q}',(q*.415,.69,-.83),(.80,.44,.15),cu,bw=.07,rx=-.10) for q in (-1,1)]
    O+=[cyl(f'lg{i}',(x,.045,z),.028,.10,wd,n=18) for i,(x,z) in enumerate(((-.82,-.92),(.82,-.92),(-.82,-.30),(.82,-.30)))]+[sph(f'pi{q}',(q*.66,.60,-.62),(.185,.17,.075),yl,rx=-.35,ry=-q*.35,seg=28) for q in (-1,1)]
    cc=join('living_couch',O); T=[box('tt',(0,.335,.62),(1.05,.045,.50),wd,bw=.012)]+[box(f'tl{i}',(x,.16,z),(.05,.33,.05),wd) for i,(x,z) in enumerate(((-.46,.42),(.46,.42),(-.46,.82),(.46,.82)))]+[box('mag',(-.27,.3655,.60),(.22,.018,.29),M('Mag','#b8c6cc','fabric',.8),ry=.2,bw=.003)]
    tb=join('living_table',T); rg=join('living_rug',[box('rg',(0,.008,.25),(2.5,.022,1.55),M('Rug','#a7a08f','fabric',.95),bw=.006),box('rg2',(0,.021,.25),(2.2,.010,1.28),M('Rug2','#c4bba5','fabric',.95),bw=.003)])
    cr=join('living_curtain',[curtain('c1',-2.02,.35,2.18,-1.29,.36,M('Cu','#aeb6b4','fabric',.95)),curtain('c2',-.84,.35,2.18,-1.29,.34,M('Cu','#aeb6b4'),ph=1)],(-1.42,2.18,-1.29))
    bake(fl); bake(wl); bake(det); bake(cc); bake(tb,512); bake(rg,512); bake(cr,512); ship('set_living',[fl,wl,det,cc,tb,rg,cr])
if go('cafe'):
    reset(); pv=M('Pave',tex='pavement_02',tile=.5); wd=M('Teal','#2f6b66','plastic',.45); br=M('Brick','#c98f68','fabric',.9); cr=M('Cream','#f4e6c6','plastic',.5); gl=M('Glass','#3f5a60','plastic',.10); dk=M('Dark','#2b3036','plastic',.4); rs=M('RedS','#c7452f','fabric',.9)
    gr=join('cafe_ground',[box('g',(0,-.05,.2),(9.4,.1,5.6),pv,bw=0)])
    B=[box('fc',(.1,1.75,-1.82),(5.4,3.6,.5),br,bw=0,cut=[box('do',(.78,.98,-1.6),(.80,1.98,.9),None,bw=0)]),box('pn',(-.98,.32,-1.555),(2.3,.62,.07),wd,bw=.01),box('wn',(-.98,1.20,-1.57),(2.2,1.20,.05),gl,bw=.004),box('wn2',(2.05,1.20,-1.57),(1.25,1.20,.05),gl,bw=.004),box('pn2',(2.05,.32,-1.555),(1.35,.62,.07),wd,bw=.01)]
    B+=[box(f'wf{i}',c,s,wd,bw=.006) for i,(c,s) in enumerate((((-.98,1.80,-1.545),(2.36,.07,.09)),((-.98,.625,-1.535),(2.40,.06,.12)),((-2.12,1.20,-1.546),(.08,1.2,.086)),((.16,1.20,-1.546),(.08,1.2,.086)),((-.98,1.20,-1.547),(.05,1.18,.07)),((2.05,1.80,-1.545),(1.4,.07,.09)),((2.05,.625,-1.535),(1.42,.06,.12)),((1.42,1.2,-1.546),(.08,1.2,.086)),((2.68,1.2,-1.546),(.08,1.2,.086)),((.37,1.0,-1.60),(.07,2.02,.16)),((1.19,1.0,-1.60),(.07,2.02,.16)),((.78,1.985,-1.60),(.88,.07,.158))))]
    B+=[box('fa',(.1,2.32,-1.53),(5.2,.42,.10),wd,bw=.012),text('sg','CORNER CUP',(-.45,2.32,-1.474),.30,.035,cr),box('fa2',(.1,2.56,-1.51),(5.3,.06,.16),cr,bw=.01),box('inb',(.78,1.0,-2.035),(.80,2.02,.05),M('In','#e8b468','fabric',.9),bw=0)]
    fc=join('cafe_front',B)
    def stripe(o):
        o.data.materials.append(rs)
        for p in o.data.polygons: p.material_index=int((p.center.x+o.location.x+2.42)/.42)%2
        return o
    aw=[stripe(sheet('aw',lambda u,v:(-2.42+5.04*u,2.10-.34*v+.018*math.sin(math.pi*v),-1.50+.80*v),48,10,cr,.018)),stripe(sheet('av',lambda u,v:(-2.42+5.04*u,1.772-.13*v*(abs(math.sin(math.pi*u*12))*.45+.55),-.704+.004*v),96,3,cr,.016))]
    an=join('cafe_awning',aw)
    dr=join('cafe_door',[box('d1',(.38,1.0,0),(.76,1.92,.045),wd,bw=.006,cut=[box('dc',(.38,1.18,0),(.50,1.16,.3),None,bw=0)]),box('dg',(.38,1.18,0),(.53,1.19,.014),M('Pane','#a9c4c4','plastic',.1),bw=0),tube('dh',[(.68,.92,.018),(.68,.94,.06),(.68,1.10,.06),(.68,1.12,.018)],.010,M('Br',None,'brass'))],(0,0,0))
    def tset(x,z,tag):
        O=[cyl(tag+'t',(x,.60,z),.30,.028,cr,n=48,bw=.006),cyl(tag+'p',(x,.31,z),.022,.58,dk,n=20),lathe(tag+'b',(x,0,z),[(0,0),(.17,0),(.17,.012),(.05,.03),(0,.035)],dk)]
        for q in (-1,1):
            cx=x+q*.50; O+=[cyl(f'{tag}s{q}',(cx,.415,z),.18,.030,rs,n=36,bw=.008),tube(f'{tag}k{q}',[(cx+q*.155,.41,z-.12),(cx+q*.19,.72,z-.13),(cx+q*.20,.83,z),(cx+q*.19,.72,z+.13),(cx+q*.155,.41,z+.12)],.012,dk)]+[tube(f'{tag}l{q}{j}',[(cx+.12*a,.41,z+.12*b),(cx+.145*a,.2,z+.145*b),(cx+.16*a,.0,z+.16*b)],.011,dk) for j,(a,b) in enumerate(((1,1),(1,-1),(-1,1),(-1,-1)))]
        return O
    tb=join('cafe_tables',tset(-1.55,-.55,'a')+tset(2.05,-.45,'b')); G=[]
    for q,(x,z,h) in enumerate(((-3.0,-1.1,1.0),(3.35,-1.2,1.1),(-3.9,-2.2,1.3))):
        G+=[tube(f'tr{q}',[(x,-.05,z),(x+.04,.7,z),(x,1.55*h,z)],.07,M('Bark','#7a5a42','fabric',.9)),blob(f'cn{q}',[((x,1.75*h,z),(.52,.46,.48)),((x-.35,1.6*h,z+.1),(.34,.32,.34)),((x+.36,1.66*h,z),(.36,.34,.36)),((x+.05,2.1*h,z),(.38,.34,.36))],M('Leaf','#7fa348','fabric',.95),.05,6)]
    for q,x in enumerate((-.02,1.62)): G+=[box(f'pb{q}',(x,.17,-1.26),(.34,.36,.30),wd,bw=.012)]+[sph(f'pl{q}{i}',(x+.10*math.cos(i*2.4),.40+.035*(i%3),-1.26+.08*math.sin(i*2.4)),(.085,.10,.085),M('Leaf','#7fa348'),seg=14) for i in range(7)]
    gn=join('cafe_green',G); bake(gr); bake(fc); bake(an,512); bake(dr,512); bake(tb,512); bake(gn); ship('set_cafe',[gr,fc,an,dr,tb,gn])
done()
