import * as THREE from 'three';
import {createStyxActor,defineStyxCharacter,updateStyxCharacters} from '/styx/characters.mjs';
import {makeEpisodePost} from '/post.js';
import {addStyxLighting,applyHdriEnvironment,configureShadowLight} from '/styx/lighting.mjs';
import {loadStyxSet,loadStyxProp} from '/styx/set-model.mjs';
import {seatStyxActor,styxExpression} from '/styx/styx-motion.mjs';
import {samplePerformance,reactionBeats} from '/production/acting.mjs';
import {clamp,lerp,ease,out,inn,back,span,mix,hash,poseHook,makeStream,makeDrops,stain,dragonTex,guardTex,coinTex,skyTex,haloTex,puffTex} from './lib.mjs';

const q=new URLSearchParams(location.search),width=Number(q.get('w'))||540,height=Number(q.get('h'))||960,V3=THREE.Vector3,FPS=30;
const renderer=new THREE.WebGLRenderer({preserveDrawingBuffer:true,antialias:true,powerPreference:'high-performance'});
renderer.setSize(width,height);renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFShadowMap;document.body.appendChild(renderer.domElement);
const scene=new THREE.Scene(),camera=new THREE.PerspectiveCamera(30,width/height,.04,60);
const lights=addStyxLighting(scene,'day',{shadows:true});configureShadowLight(lights.sun,{mapSize:2048,extent:12});
const lamp=new THREE.SpotLight('#ffcf8a',0,5,.95,.75,1.4);configureShadowLight(lamp,{mapSize:1024,near:.05,far:6,bias:-.002});scene.add(lamp,lamp.target);
const glow=new THREE.PointLight('#ff9a3c',0,1.6,1.8);scene.add(glow);
const json=u=>fetch(u).then(r=>{if(!r.ok)throw new Error('Missing '+u);return r.json();});
const [plan,castDef,words]=await Promise.all([json('./plan.json'),json('./cast.json'),json('./vo_words.json')]);
const at=u=>new URL(u,import.meta.url);

/* ---------- assets ---------- */
const HDR={};for(const [k,f] of Object.entries({day:'kiara_interior',night:'dikhololo_night',lobby:'cayley_interior',snow:'snowy_park_01',street:'urban_street_01'}))HDR[k]=await applyHdriEnvironment(renderer,scene,at(`./hdr/${f}_1k.hdr`));
const P={},SETS={};
const add=async(file,set)=>{const {root}=await(set?loadStyxSet(scene,at(`./assets/${file}.glb`)):loadStyxProp(scene,at(`./assets/${file}.glb`)));root.visible=false;root.traverse(o=>{if(o.isMesh){if(/walls|floor|ground/.test(o.name))o.castShadow=false;o.material.envMapIntensity=.7;}});return root;};
await Promise.all([...['office','bedroom','lobby','snow','living','cafe'].map(async n=>{SETS[n]=await add('set_'+n,true);}),
  ...['button','mug','sandwich','plate','helmet','bubblewrap','dog','pigeon','clock','paperball','bin','calendar','creditbook','shelf','chair','lamp'].map(async n=>{P[n]=await add(n);}),
  loadStyxProp(scene,at('./assets/street_lamp/street_lamp_01_1k.gltf')).then(r=>{P.streetlamp=r.root;})]);
const copy=(from,name)=>{const c=P[from].clone(true);c.userData.styxProp=true;c.visible=false;scene.add(c);P[name]=c;return c;};
copy('mug','mug2');P.mug2.traverse(o=>{if(o.isMesh&&o.name==='mug'){o.material=o.material.clone();o.material.color.set('#7fc4d8');}});
copy('creditbook','book');const part=(p,n)=>P[p].getObjectByName(n);
const cap=part('button','button_cap'),capY=cap.position.y,rims=[1,2,3].map(i=>{const m=part('button','button_light'+i);m.material=m.material.clone();return m.material;});
const btnMats=[part('button','button_base'),cap].map(m=>(m.material=m.material.clone(),m.material));
const basic=(geo,mat,name)=>{const m=new THREE.Mesh(geo,mat);m.name=name||'';m.visible=false;m.userData.styxProp=true;scene.add(m);return m;};
const SKY={};for(const k of ['day','night','grey','dusk','snow'])SKY[k]=new THREE.MeshBasicMaterial({map:skyTex(k),fog:false});
P.sky=basic(new THREE.PlaneGeometry(1,1),SKY.day,'sky');
const coffeeM=new THREE.MeshStandardMaterial({color:'#4a230d',roughness:.16,metalness:0,envMapIntensity:1.3});
const puddle=basic(new THREE.CylinderGeometry(1,1.03,.010,72,1),coffeeM,'puddle');{const a=puddle.geometry.attributes.position;for(let i=0;i<a.count;i++){const x=a.getX(i),z=a.getZ(i),r=Math.hypot(x,z);if(r>.5){const th=Math.atan2(z,x),k=1+.13*Math.sin(th*3+.6)+.07*Math.sin(th*5+2);a.setX(i,x*k);a.setZ(i,z*k);}}puddle.geometry.computeVertexNormals();}
const stream=makeStream(scene,coffeeM),drops=makeDrops(scene,coffeeM,70),crumbs=makeDrops(scene,new THREE.MeshStandardMaterial({color:'#d9a45c',roughness:.9}),26);
const flakes=makeDrops(scene,new THREE.MeshBasicMaterial({color:'#ffffff'}),260);flakes.mesh.castShadow=false;
const motes=makeDrops(scene,new THREE.MeshBasicMaterial({color:'#ffd9a0',transparent:true,opacity:.75}),60);motes.mesh.castShadow=false;
const steam=(()=>{const g=new THREE.Group(),L=[];g.visible=false;scene.add(g);for(let i=0;i<22;i++){const m=new THREE.Sprite(new THREE.SpriteMaterial({map:puffTex(),transparent:true,depthWrite:false,fog:false}));g.add(m);L.push(m);}return {mesh:g,set(fn){g.visible=true;L.forEach((m,i)=>{const d=fn(i);m.position.set(...d.p);m.scale.set(d.s,d.s*d.stretch,1);m.material.opacity=d.o;});}};})();
const scarf=basic(new THREE.TorusGeometry(.155,.050,20,48),new THREE.MeshStandardMaterial({color:'#b8402f',roughness:.95}),'scarf');scarf.geometry.rotateX(Math.PI/2);
const tail2=new THREE.Mesh(new THREE.CapsuleGeometry(.042,.17,8,20),scarf.material);tail2.position.set(.10,-.12,.12);scarf.add(tail2);
const shadowM=t=>new THREE.MeshBasicMaterial({map:t,color:'#05060c',transparent:true,opacity:0,depthWrite:false,fog:false});
const guard=basic(new THREE.PlaneGeometry(1,1),shadowM(guardTex()),'guardShadow'),dragon=basic(new THREE.PlaneGeometry(1,1),shadowM(dragonTex()),'dragonShadow'),coin=basic(new THREE.CircleGeometry(.5,56),new THREE.MeshBasicMaterial({map:coinTex(),transparent:true,opacity:0,depthWrite:false}),'coin');const halo=basic(new THREE.PlaneGeometry(1,1),new THREE.MeshBasicMaterial({map:haloTex(),transparent:true,depthWrite:false,fog:false}),'halo');halo.renderOrder=0;guard.renderOrder=1;dragon.renderOrder=2;coin.renderOrder=3;
const popRing=basic(new THREE.TorusGeometry(1,.10,10,40),new THREE.MeshBasicMaterial({color:'#ffffff',transparent:true}),'pop');
const steamLight=null;

/* ---------- cast ---------- */
const mk=(def,suffix='')=>{const who=defineStyxCharacter(def.id+suffix,def);const a=createStyxActor(scene,{who,p:[0,0,0],act:'idle',expr:'neutral',view:'front',dir:1,talk:false,seed:3});a.scale=def.look.scale??1;a.object.visible=false;a.key=who;return a;};
const HERO=mk(castDef.lead),HEROS=mk(castDef.lead,'-stained'),STR=mk(castDef.support),STRS=mk(castDef.support,'-soaked'),NEI=mk(castDef.neighbor);
const ACTORS={HERO,HEROS,STR,STRS,NEI},VALID=new Set(['neutral','happy','sad','angry','surprised','worried','smirk','smug','tired','proud','closed','wink']);
/** Strict binding: refuses any mood that styxExpression would silently turn into neutral. */
const ALIAS={surprised:'shocked'}; // the engine map has no 'surprised' key and would return neutral
const face=m=>{const e=styxExpression(ALIAS[m]??m);if(!VALID.has(m)||e!==m)throw new Error('Expression not bound: '+m);return e;};
const post=makeEpisodePost(renderer,scene,camera,{vignette:false,litCharacters:true,bloom:.05});
{ // paint coffee into the stained shirts once, before the first frame
  camera.position.set(0,1,4);camera.lookAt(0,.8,0);camera.updateMatrixWorld();
  for(const [a,list,seed] of [[HEROS,[[.60,.36,.125],[.46,.52,.075]],1],[STRS,[[.44,.27,.15],[.60,.46,.14],[.36,.62,.10],[.66,.72,.07]],4]])for(const view of ['front','side','back']){
    a.state.view=view;a.object.visible=true;updateStyxCharacters(scene,camera,0,'day',0,{litCharacters:true});let best;
    a.object.traverse(o=>{if(o.isMesh&&o.material.map&&Math.abs(o.scale.y-.735)<.05&&Math.abs(o.position.z-.012)<.002)best=o;});if(!best)throw new Error('Body card not found '+a.key);
    if(view!=='back')stain(best.material.map,seed,1,list);a.object.visible=false;}
}

/* ---------- helpers ---------- */
const clean=s=>s.toLowerCase().replace(/[^a-z']/g,'');
const T=(w,after)=>{const x=words.find(x=>clean(x.w)===w&&x.s>=after-.01);if(!x)throw new Error('VO word missing '+w);return x.s;};
let hold=9; // seconds of clearance around expression changes; blinks only happen inside long holds
const seqE=(t,list)=>{let e=list[0][1];list.forEach(([s,m],i)=>{if(t>=s)e=m;hold=Math.min(hold,t>=s?t-s:s-t);});return face(e);};
let report=[],attached=new Map();
const put=(n,p,{r=[0,0,0],s=1}={})=>{const o=typeof n==='string'?P[n]:n;if(o.parent!==scene)scene.add(o);o.visible=true;o.position.set(...p);o.rotation.set(...r);if(Array.isArray(s))o.scale.set(...s);else o.scale.setScalar(s);return o;};
const act=(a,o)=>{const s=a.state;a.object.visible=true;a.used=true;Object.assign(s,{p:o.p,act:o.act??'idle',lf:Math.max(0,Math.round(o.lf??99)),expr:o.expr,view:o.view??'front',dir:o.dir??1,sit:!!o.sit,gaze:o.gaze,look:o.look,hands:o.hands,pace:o.pace??1.45,seed:o.seed??3,talk:false,from:undefined,k:undefined});
  s.turn=(o.yaw??0)/90*1.15;s.staging={floorY:o.p[1],radius:.15,obstacles:o.obstacles??[]};s.pose=poseHook({arms:o.arms,pose:o.pose,legs:o.legs,scale:a.scale,blink:hold>.75});
  report.push({who:a===HERO||a===HEROS?'HERO':a===NEI?'NEIGHBOR':'STRANGER',expr:o.expr,yaw:o.yaw??0,act:s.act,gaze:o.gaze,talk:false,actor:a});};
const wear=(a,anchor,prop,p,s=1,r=[0,0,0])=>{prop.visible=true;prop.position.set(...p);prop.rotation.set(...r);prop.scale.setScalar(s);const cur=attached.get(prop);if(!cur||cur.a!==a||cur.anchor!==anchor){cur?.detach();attached.set(prop,{a,anchor,detach:a.attachProp(anchor,prop)});}attached.get(prop).live=true;};
const SEAT=seatStyxActor({x:0,z:-.52,seatY:.5},{scale:1,clearance:.12,facingYaw:0}),DESK=.6225;
const btn=(p,{r=[0,0,0],s=.85,press=0,lit=[1,1,0],flick=1,dust=0}={})=>{put('button',p,{r,s});cap.position.y=capY-.020*press;rims.forEach((m,i)=>{const k=lit[i];m.color.set(k>0?'#ffcf7a':'#4b4642');m.emissive.set('#ff9a2e');m.emissiveIntensity=2.6*k*flick;});btnMats[0].color.set('#ffffff').lerp(new THREE.Color('#8d8577'),dust*.75);btnMats[1].color.set('#ffffff').lerp(new THREE.Color('#a08a7a'),dust*.6);btnMats.forEach(m=>{m.envMapIntensity=.7*(1-.8*dust);});};
const capTop=(p,{s=.85,press=0}={})=>[p[0],p[1]+(.121+.058-.020*press)*s,p[2]-.018*s];
const cam=({az=0,el=8,d=2.6,at:a=[0,.9,-.2],fov=30,roll=0})=>{const A=az*Math.PI/180,E=el*Math.PI/180;camera.fov=fov;camera.position.set(a[0]+d*Math.sin(A)*Math.cos(E),a[1]+d*Math.sin(E),a[2]+d*Math.cos(A)*Math.cos(E));camera.up.set(Math.sin(roll),Math.cos(roll),0);camera.lookAt(...a);camera.updateProjectionMatrix();camera.updateMatrixWorld(true);};
const camMix=(a,b,k)=>{const o={};for(const n of ['az','el','d','fov'])o[n]=lerp(a[n]??({az:0,el:8,d:2.6,fov:30})[n],b[n]??a[n]??({az:0,el:8,d:2.6,fov:30})[n],k);o.at=mix(a.at,b.at??a.at,k);cam(o);};
const focus=(p,ap)=>{if(!p){post.bokeh.enabled=false;return;}post.bokeh.enabled=true;post.bokeh.uniforms.focus.value=camera.position.distanceTo(new V3(...p));post.bokeh.uniforms.aperture.value=ap;};
const LIGHT={day:{hdr:'day',env:.55,sun:[-2.6,4.2,4.6],sunI:2.5,sunC:'#ffe9c8',sky:.55,skyC:'#dceaff',gnd:'#a98d6c',amb:.30,rim:.5,exp:.92,bg:'#cfe3ee'}};
Object.assign(LIGHT,{macro:{...LIGHT.day,sun:[-3.6,2.2,2.2],sunI:1.9,env:.30,sky:.22,amb:.12,exp:.80},
  night:{hdr:'night',env:.10,sun:[-3,4,2.5],sunI:.30,sunC:'#7f9be0',sky:.10,skyC:'#6f86c9',gnd:'#1b1d2c',amb:.05,rim:.25,exp:.95,bg:'#101a30',teal:.18},
  bed:{hdr:'night',env:.14,sun:[-3.2,4,3.2],sunI:.75,sunC:'#8fb0f2',sky:.14,skyC:'#7d97d8',gnd:'#1b1d2c',amb:.06,rim:.3,exp:.95,bg:'#101a30',teal:.22},
  lobby:{hdr:'lobby',env:.42,sun:[-4,4,4],sunI:1.35,sunC:'#d5e4f7',sky:.40,skyC:'#d3e0ef',gnd:'#7d6a52',amb:.20,rim:.5,exp:.86,bg:'#c9d6e0'},
  snow:{hdr:'snow',env:.70,sun:[-3,7,5],sunI:1.8,sunC:'#fff8ee',sky:1.0,skyC:'#e8f1ff',gnd:'#d9e2ec',amb:.42,rim:.6,exp:.98,bg:'#dfe8f0'},
  living:{hdr:'lobby',env:.38,sun:[-4,4,4],sunI:.95,sunC:'#e6ecf0',sky:.55,skyC:'#dfe6ea',gnd:'#8c8780',amb:.26,rim:.3,exp:.86,bg:'#c6ccd0',sat:.72},
  street:{hdr:'street',env:.55,sun:[-5,4.4,5.2],sunI:3.0,sunC:'#ffd9a0',sky:.62,skyC:'#d9e8ff',gnd:'#a58c6b',amb:.30,rim:.7,exp:.90,bg:'#bfe0f0',warm:.08},
  dusk:{hdr:'night',env:.22,sun:[3.4,2.4,-3.2],sunI:1.2,sunC:'#ff9a5a',sky:.40,skyC:'#8b86c4',gnd:'#3a2a22',amb:.22,rim:.5,exp:1.12,bg:'#4a3f5e'}});
LIGHT.shade={...LIGHT.street,sunI:1.05,env:.42,sky:.45,amb:.22,exp:.80};LIGHT.imagined={...LIGHT.street,sunC:'#a9c0e0',sunI:1.25,env:.35,sky:.42,amb:.20,exp:.70,sat:.22,teal:.35,warm:0,bg:'#8fa3b5'};LIGHT.rehook={...LIGHT.day,exp:.80};
const light=(L,over={})=>{L={...L,...over};scene.environment=HDR[L.hdr];scene.environmentIntensity=L.env;scene.background=(scene.background?.isColor?scene.background:new THREE.Color()).set(L.bg);lights.sun.position.set(...L.sun);lights.sun.target.position.set(0,.5,0);lights.sun.intensity=L.sunI;lights.sun.color.set(L.sunC);lights.sky.intensity=L.sky;lights.sky.color.set(L.skyC);lights.sky.groundColor.set(L.gnd);lights.ambient.intensity=L.amb;lights.rim.intensity=L.rim;renderer.toneMappingExposure=L.exp;const U=post.grade.uniforms;U.uSat.value=L.sat??1.04;U.uTeal.value=L.teal??0;U.uWarm.value=L.warm??0;};
const armMats=new Set();
/** Arms belong in front of the desk the actor sits behind: bias only the arm/hand cards in depth. */
let bias=0;const setBias=u=>{bias=u;};
const armBias=units=>{for(const a of Object.values(ACTORS)){if(!a.object.visible)continue;a.object.traverse(o=>{if(!o.isMesh||!o.material.map)return;let n=o.parent,arm=false;while(n&&n!==a.object){if(n.children.some(c=>c.name==='leftHand'||c.name==='rightHand')||n.name==='leftHand'||n.name==='rightHand')arm=true;n=n.parent;}
  if(arm&&o.scale.x<.32)armMats.add(o.material);});}for(const m of armMats){m.polygonOffset=units!==0;m.polygonOffsetFactor=0;m.polygonOffsetUnits=-units;}};
const office=(t,{sky='day',clock=10.2,chair=[0,0,-.52],chairR=0,lampOn=0,pigeon}={})=>{SETS.office.visible=true;put('sky',[-1.0,1.45,-3.2],{s:[3.4,3.4,1]});P.sky.material=SKY[sky];put('chair',chair,{r:[chairR,0,0]});put('creditbook',[1.10,1.3155,-1.505]);
  put('clock',[.42,2.08,-1.698],{s:1.0});part('clock','clock_min').rotation.z=-clock*Math.PI*2;part('clock','clock_hour').rotation.z=-clock/12*Math.PI*2;put('bin',[-1.12,0,-.25]);put('lamp',[.70,DESK,-.10],{r:[0,-.35,0]});part('lamp','lamp_bulb').material.emissive.set('#ffcf86');part('lamp','lamp_bulb').material.emissiveIntensity=lampOn*4;
  if(pigeon){put('pigeon',pigeon.p,{r:[0,pigeon.yaw,0],s:1.15});const f=Math.sin(t*26)*.75;part('pigeon','pigeon_wingL').rotation.z=-f;part('pigeon','pigeon_wingR').rotation.z=f;}};
const mug=(n,p,tilt=0,fill=1,yaw=0)=>{const m=put(n,p,{r:[0,yaw,tilt],s:1.0});const l=m.getObjectByName('mug_liquid');l.visible=fill>.02;l.position.y=.128-.10*(1-fill);return m;};
const BTN=[.06,DESK+.005,.10],mouth=(p,tilt)=>[p[0]-Math.sin(tilt)*.152,p[1]+Math.cos(tilt)*.152,p[2]];
const vapour=(p,t)=>steam.set(i=>{const u=(t*.42+i/22)%1;return {p:[p[0]+.030*Math.sin(u*5+i),p[1]+.02+u*.26,p[2]],s:.05+.10*u,stretch:1.5,o:.15*Math.sin(Math.PI*Math.min(1,u*1.02))};});
const TV=t=>t; // VO seconds == film seconds

/* ---------- shots ---------- */
const S=plan.shots.map(s=>({id:s.id,a:s.start/FPS,b:s.end/FPS})),SH={};
// S01 and S19 share this framing so the last frame loops into the first
const DESKCAM={az:3,el:11,d:3.7,at:[.02,.86,-.25]};
SH.S01=t=>{const only=T('only',1),twice=T('twice',2),that=T('that',1.5);office(t,{clock:10.2-.05*t});light(LIGHT.day);
  const k=ease(span(t,-.35,1.12)),tilt=lerp(-1.62,-.10,ease(span(t,.55,1.55))),mp=mix([-.40,.93,.02],[-.34,.80,.06],ease(span(t,.95,1.9))),press=t<.10?1:1-out(span(t,.10,.35));
  mug('mug',mp,tilt,ease(span(t,.25,1.15)));const pd=[-.27,DESK+.006,.20],ps=.205*Math.pow(1-ease(span(t,-.12,.95)),.6);if(ps>.012)put(puddle,pd,{s:[ps*1.12,1,ps*.78]});
  const m=mouth(mp,tilt),tail=ease(span(t,.42,1.18));if(tail<.985){const path=u=>{const v=lerp(tail,1,u),x=lerp(pd[0]+.05,m[0],ease(v)),y=lerp(pd[1],m[1],v)+.17*Math.sin(Math.PI*v)*(1-.25*v),z=lerp(pd[2],m[2],v);return [x+.012*Math.sin(v*9-t*7),y,z];};stream.set(path,u=>(.017+.018*Math.pow(1-lerp(tail,1,u),1.5)+.007*Math.sin(u*15+t*11))*Math.min(1,u*8+.25)*(1-.35*u));}
  drops.set(i=>{const st=.10+.75*hash(i),u=span(t,st-.40,st+.22);if(i>25||u<=0||u>=1)return null;const x0=pd[0]+(hash(i+7)-.5)*.42,z0=pd[2]+(hash(i+3)-.5)*.18;return {p:[lerp(x0,m[0],ease(u)),lerp(pd[1],m[1],u)+(.10+.22*hash(i+5))*Math.sin(Math.PI*u),lerp(z0,m[2],u)],s:.007+.011*hash(i+2),stretch:1.35};});
  btn(BTN,{press,lit:[1,1,t<only?1:0]});const tip=capTop(BTN,{press});const lift=ease(span(t,1.3,1.9));
  act(HERO,{p:SEAT,sit:true,yaw:lerp(-35,-25,ease(span(t,.6,2))),expr:seqE(t,[[0,'surprised'],[twice,'worried']]),gaze:t<only?mix([-.32,.85,.1],pd,1-ease(span(t,0,1.1))):[.10,.70,.2],hands:{left:'grip',right:'point'},pose:{lean:0,brow:t<.9?.012:0},
    arms:{left:{to:[mp[0]+.062,mp[1]+.062,mp[2]+.02]},right:{to:[tip[0]+.02,tip[1]+.085+.06*lift,tip[2]],wrist:1.35}}});
  const push=ease(span(t,-.6,1.7)),dr=ease(span(t,that-.05,3.6));camMix({...DESKCAM},{az:2,el:11,d:3.35,at:[-.04,.87,-.24]},push);if(dr>0)camMix({az:2,el:11,d:3.35,at:[-.04,.87,-.24]},{az:0,el:12,d:3.0,at:[.02,.88,-.20]},dr);focus([0,.9,-.35],.004);setBias(400000);};
SH.S02=t=>{const rw=T('rewinds',4),ten=T('ten',5),sec=T('seconds',5.3),R=ease(span(t,rw-.12,5.95));const u=span(t,rw-.10,rw+.62);
  office(t,{clock:10.2-3.1*R,chair:[.62,0,-.62],pigeon:{p:[lerp(-.62,-1.55,span(t,3.6,6.1)),1.62+.05*Math.sin(t*9),-2.1],yaw:Math.PI/2}});light(LIGHT.day,{env:.50,sunI:2.2,exp:.88});
  const hand=[-.34,1.02,-.25],ball=u<=0?[-1.12,.20,-.25]:[lerp(-1.12,hand[0],u),lerp(.20,hand[1],u)+.62*Math.sin(Math.PI*u)*(1-.35*u),lerp(-.25,hand[2],u)];put('paperball',ball,{r:[-t*7*(u<1?1:0),t*5*(u<1?1:0),0],s:1.25});
  const press=t<rw?ease(span(t,3.75,4.0)):1-out(span(t,rw+.1,rw+.5));btn(BTN,{press,lit:[1,1,0]});const tip=capTop(BTN,{press});
  act(HERO,{p:[-.02,0,-.52],yaw:lerp(40,-30,ease(span(t,rw-.05,rw+.35))),expr:seqE(t,[[3.6,'neutral'],[rw,'surprised'],[ten,'happy'],[sec+.1,'smirk']]),gaze:t<rw-.1?BTN:t<ten?ball:[.42,2.0,-1.6],hands:{left:'open',right:'point'},arms:{left:{to:mix([-.34,.70,-.30],[hand[0],hand[1]-.045,hand[2]],ease(span(t,rw-.05,rw+.4))),bend:-1},right:{to:[tip[0]+.02,tip[1]+.085,tip[2]],max:1.6,wrist:1.0}},pose:{lean:.02}});
  const e=ease(span(t,3.45,6.1));camMix({az:16,el:9,d:4.35,at:[-.14,1.02,-.5]},{az:4,el:9,d:3.75,at:[.02,1.00,-.5]},e);focus(null);setBias(150000);};
SH.S03=t=>{const three=T('three',6),life=T('life',7.4),k=span(t,6.1,8.333),tip=ease(span(t,6.1,6.62));office(t);light(LIGHT.macro);const p=[.04,DESK+.012+.075*tip,.10],r=-.62*tip;btn(p,{r:[r,0,0],s:.95,lit:[1,1,0]});
  const tr=ease(span(t,6.55,7.75)),f=[lerp(-.10,.13,tr)+p[0],p[1]+.052+.115*Math.sin(-r)*.6,p[2]+.13];
  act(HERO,{p:SEAT,sit:true,yaw:20,expr:seqE(t,[[6.1,'neutral'],[three,'surprised'],[life,'worried']]),gaze:[.10,.70,.2],hands:{left:'grip',right:'point'},pose:{lean:0,hd:.05},arms:{left:{to:[p[0]-.155,p[1]+.045,p[2]+.05],max:1.5},right:{to:[f[0]+.075,f[1]-.035,f[2]],max:1.7,wrist:.5}}});
  camMix({az:-13,el:13,d:2.55,at:[.03,.95,.0]},{az:-1,el:13,d:2.25,at:[.045,.975,.0]},ease(k)*.8+k*.2);focus([p[0],p[1]+.05,p[2]+.1],.012);setBias(1400000);};
SH.S04=t=>{const burn=T('burned',8.4),clean_=T('clean',10),desk=T('desk',10);office(t,{clock:7.1});light(LIGHT.day,{exp:.95});btn(BTN,{lit:[1,1,0]});mug('mug',[-.52,DESK+.003,-.08],0,1,2.6);
  const sw=ease(span(t,burn,9.75)),chk=ease(span(t,clean_-.05,desk+.05)),from=[.36,DESK+.045,.22],to=[.50,DESK+.045,.10],s=mix(from,to,Math.sin(sw*Math.PI*1.5)*.5+.5),fin=mix(s,[.43,.90,.05],chk);
  act(HERO,{p:SEAT,sit:true,yaw:lerp(30,35,sw),expr:seqE(t,[[8.33,'proud'],[burn,'worried'],[desk,'sad']]),gaze:t<clean_?[.45,.62,.2]:t<desk+.2?[.43,.92,.1]:[.12,.72,.18],hands:{left:'relaxed',right:'point'},arms:{left:{to:[-.27,DESK+.05,.06]},right:{to:fin,max:1.5}},pose:{lean:0}});
  camMix({az:4,el:11,d:3.05,at:[.05,.91,-.22]},{az:8,el:12,d:3.4,at:[.03,.89,-.2]},ease(span(t,8.33,10.9)));focus([0,.9,-.35],.004);setBias(400000);};
const bite=(on,k=0)=>{const b=part('sandwich','sandwich_bite');b.visible=on;b.position.set(.55*k,.32*k,.25*k);b.rotation.z=-k*2.2;};
SH.S05=t=>{const lean=T('leans',13),sand=T('sandwich',13.8),think=T('think',14.5),over=T('over',14.9);const L=ease(span(t,lean,lean+.75)),tip=.17*L;office(t,{clock:7.2,chairR:-tip*.9,chair:[0,.012*L,-.52-.03*L]});light(LIGHT.day,{sunC:'#ffdfb0',exp:.90});btn(BTN,{lit:[1,1,0]});put('plate',[.40,DESK+.002,.16],{s:.95});
  const pick=ease(span(t,sand-.42,sand-.05)),up=ease(span(t,think-.28,think)),dn=ease(span(t,think+.22,think+.62));const rest=[.40,DESK+.017,.16],hold=[.33,.85,.04],mth=[.17,.965,.03];let p=mix(rest,hold,pick);p=mix(p,mth,up*(1-dn));put('sandwich',p,{r:[.35*pick,.5+.6*pick,.05*pick],s:.92});bite(t<think+.12);
  const el=ease(span(t,over-.25,15.6));act(HERO,{p:[SEAT[0],SEAT[1]+.01*L,SEAT[2]-.05*L],sit:true,yaw:lerp(-35,t<sand-.4?-35:20,ease(span(t,sand-.5,sand))),expr:seqE(t,[[11.26,'neutral'],[lean,'smug'],[think,'happy'],[over,'smug']]),gaze:t<lean?[-.02,.72,.18]:t<sand-.1?[-.5,2.2,.2]:t<think+.3?p:[-.4,2.2,.2],hands:{left:'relaxed',right:'grip'},pose:{lean:0,tilt:.05*L,hy:.004},
    arms:{left:el>0?{to:mix([-.30,DESK+.05,.04],[-.20,DESK+.03,.05],el),elbow:el>.5,fore:2.55}:{to:[-.30,DESK+.05,.04]},right:{to:mix([.29,DESK+.05,.02],[p[0]+.07,p[1]+.045,p[2]+.05],ease(span(t,sand-.75,sand-.40))),max:1.4}}});
  camMix({az:-10,el:11,d:3.5,at:[.09,.89,-.25]},{az:-4,el:11,d:3.15,at:[.09,.90,-.2]},ease(span(t,11.1,15.63)));focus([0,.9,-.35],.004);setBias(400000);};
SH.S06=t=>{const elb=T('elbow',16),hit=T('button',16.7),die=hit+.16;const slip=inn(span(t,elb,hit)),im=samplePerformance({preset:'impact',start:Math.round(elb*30),contact:Math.round(hit*30),end:Math.round(hit*30)+18},Math.round(t*30)),press=t<hit?0:1-.35*out(span(t,hit+.1,hit+.4));
  office(t,{clock:7.3,chairR:-.16+.16*slip,chair:[-.02*slip,.012*(1-slip),-.55+.03*slip]});light(LIGHT.rehook);btn(BTN,{press,lit:[1,t<die?1:0,0]});put('plate',[.40,DESK+.002,.16],{s:.95});const top=capTop(BTN,{press});
  const E0=[-.22,DESK+.05,.02],E1=[top[0]-.012,top[1]+.012,top[2]];const wob=.10*Math.sin(slip*9)*(1-slip)*(t>elb?1:0),e=t<elb?E0:t<hit?[lerp(E0[0],E1[0],slip),lerp(E0[1],E1[1],slip)+.13*Math.sin(Math.PI*slip),lerp(E0[2],E1[2],slip)]:E1;const sp=[.36+wob*.4,.90+.05*slip,.02];put('sandwich',sp,{r:[.35,1.1,.05+wob],s:.92});bite(false);
  act(HERO,{p:[SEAT[0]-.02*slip,SEAT[1],SEAT[2]-.05*(1-slip)],sit:true,yaw:lerp(-45,-30,span(t,15.63,hit)),expr:seqE(t,[[15.63,'worried'],[hit,'surprised']]),gaze:t<die?e:[.06,.70,.2],hands:{left:'relaxed',right:'grip'},pose:{lean:.02,tilt:-.10*slip+(im?.05*im.followThrough:0),brow:t>hit?.015:0,sh:t>hit?.018*(1-span(t,hit,hit+.5)):0},arms:{left:{to:e,elbow:true,fore:2.5},right:{to:[sp[0]+.07,sp[1]+.045,sp[2]+.05],max:1.4}}});
  glow.intensity=t>hit&&t<die+.1?1.2:.25;glow.position.set(BTN[0]-.05,BTN[1]+.2,BTN[2]+.16);
  camMix({az:-5,el:11,d:3.25,at:[.08,.90,-.2]},{az:-2,el:11,d:2.75,at:[.07,.92,-.15]},t<elb?.12*span(t,15.63,elb):lerp(.12,1,out(span(t,elb,hit+.1))));focus([0,.85,-.2],.004);setBias(400000);};
SH.S07=t=>{const bw=T('backward',18),bt=T('bite',20),sw=T('sandwich',20.5),R=ease(span(t,17.5,18.95));office(t,{clock:7.3-2.2*R,chairR:-.12*Math.sin(Math.PI*R),chair:[0,0,-.52]});light(LIGHT.day,{sun:mix([-.6,4.2,4.8],[-2.6,4.2,4.6],R)});btn(BTN,{lit:[1,0,0],press:.65*(1-out(span(t,17.47,17.8)))});put('plate',[.40,DESK+.002,.16],{s:.95});
  const up=ease(span(t,18.9,19.6)),p=mix([.36,.90,.02],[.20,.865,.06],up),pop=out(span(t,bt-.16,bt+.05)),turn=ease(span(t,sw-.05,sw+.6)),sq=1+.12*Math.sin(Math.PI*span(t,bt+.05,bt+.28));put('sandwich',p,{r:[lerp(.35,.75,up),lerp(1.1,-.25,up)+turn*1.1,.05],s:.92*lerp(1,1.18,up)*sq});bite(t>bt-.16,1-pop);part('sandwich','sandwich_bite').scale.setScalar(1.035);
  crumbs.set(i=>{const s=17.5+.9*hash(i),u=span(t,s,s+.5+.25*hash(i+4));if(u<=0||u>=1)return null;return {p:[lerp(.30+.35*(hash(i+1)-.5),p[0],ease(u)),lerp(DESK+.01,p[1]+.05,u)+.10*Math.sin(Math.PI*u),lerp(.12+.2*(hash(i+2)-.5),p[2],u)],s:.007+.008*hash(i+3)};});
  act(HERO,{p:SEAT,sit:true,yaw:lerp(30,35,up),expr:seqE(t,[[17.46,'surprised'],[bw,'closed'],[bt,'neutral'],[sw,'sad']]),gaze:t<bw?[.35,.80,.1]:t<21.2?p:[.0,.72,.18],hands:{left:up>.3?'grip':'relaxed',right:'grip'},pose:{lean:0,tilt:.05*Math.sin(Math.PI*R),sh:.02*(t>bw&&t<19?1:0)},arms:{left:{to:mix([-.10,.80,.0],[p[0]-.155,p[1]+.045,p[2]+.08],up),max:1.6},right:{to:mix([p[0]+.07,p[1]+.045,p[2]+.05],[p[0]+.15,p[1]+.045,p[2]+.08],up),max:1.5}}});
  const z=ease(span(t,17.46,18.9));camMix({az:4,el:11,d:2.95,at:[.08,.91,-.2]},{az:6,el:11,d:3.4,at:[.07,.89,-.22]},z);const zi=ease(span(t,19.2,21.5));if(zi>0)camMix({az:6,el:11,d:3.4,at:[.07,.89,-.22]},{az:4,el:11,d:2.85,at:[.08,.91,-.12]},zi);focus([.05,.9,-.25],.004);setBias(400000);};
SH.S08=t=>{const g=T('guards',23),d=T('dragon',23.9),c=T('coin',24.9);office(t,{sky:'night',clock:11.6,lampOn:1});light(LIGHT.night);lamp.visible=true;lamp.intensity=7.5;lamp.position.set(.60,1.06,.10);lamp.target.position.set(-.05,.70,-.18);btn(BTN,{lit:[1,0,0]});glow.intensity=.55;glow.position.set(BTN[0]-.06,BTN[1]+.17,BTN[2]+.16);
  const h=ease(span(t,22.3,g+.15)),sn=ease(span(t,d-.05,d+.65));
  act(HERO,{p:[SEAT[0],SEAT[1]-.03*h,SEAT[2]+.02],sit:true,yaw:t<g?25:t<c-.2?lerp(25,-40,ease(span(t,g+.1,g+.5))):lerp(-40,25,ease(span(t,c-.2,c+.15))),expr:seqE(t,[[21.5,'worried'],[g,'angry'],[d,'smug'],[c,'angry']]),gaze:t<g?[.02,.70,.2]:t<c-.1?[-1.8,1.0,.6]:[.4,.72,.6],hands:{left:'fist',right:'fist'},pose:{lean:0,sh:.03*h,hy:-.045*h},arms:{left:{to:mix([-.24,DESK+.06,.02],[-.125,DESK+.07,.16],h),max:1.5},right:{to:mix([.30,DESK+.06,.02],[.245,DESK+.07,.16],h),max:1.5}}});
  put(halo,[-.02,1.62,-1.668],{s:[2.5,2.3,1]});halo.material.opacity=.36;put(guard,[-.10,1.52,-1.66],{s:[1.05,1.05,1]});guard.material.opacity=.62*(1-sn);const ds=lerp(.9,1.42,back(span(t,d-.05,d+.75)));put(dragon,[-.02,1.70,-1.655],{s:[ds,ds,1]});dragon.material.opacity=.74*sn;const ck=back(span(t,c-.05,c+.25));put(coin,[-.02-.012*ds,1.70-.086*ds,-1.65],{s:.19*ds*Math.max(.001,ck)});coin.material.opacity=clamp(span(t,c-.05,c+.1));coin.material.color.setScalar(1+.7*Math.sin(Math.PI*span(t,c+.05,c+.45)));SETS.office.traverse(o=>{if(o.name==='office_decor')o.visible=false;});P.clock.visible=false;P.sky.visible=false;
  camMix({az:-5,el:4,d:3.25,at:[.02,.98,-.2]},{az:-3,el:1,d:3.75,at:[.02,1.12,-.25]},ease(span(t,23.4,24.7)));focus(null);setBias(400000);};
SH.S09=t=>{const sl=T('sleeps',26.3),he=T('helmet',27),bk=he+.10;SETS.bedroom.visible=true;put('sky',[-1.15,1.5,-2.6],{s:[2.8,2.8,1]});P.sky.material=SKY.night;light(LIGHT.bed);lamp.visible=true;lamp.intensity=5;lamp.color.set('#9dbbff');lamp.position.set(-1.5,2.3,1.4);lamp.target.position.set(0,.9,-.8);
  const hit=ease(span(t,he-.12,bk)),reb=Math.sin(Math.PI*span(t,bk,bk+.35)),p=[0,.17,-.80],b=[-.02,.745,-.42];btn(b,{r:[.55,0,0],s:.62,lit:[1,0,0]});glow.intensity=.16;glow.position.set(-.02,.92,-.20);
  act(HERO,{p,sit:true,yaw:lerp(20,30,hit),expr:seqE(t,[[25.76,'worried'],[sl,'tired'],[he,'surprised'],[he+.42,'closed']]),gaze:[.3,2.3,.4],hands:{left:'grip',right:'relaxed'},pose:{lean:0,tilt:-.03,hd:.16*hit-.07*reb,hy:.012*reb,x:0},arms:{left:{to:[b[0]-.10,b[1]+.04,b[2]+.06],max:1.4},right:{to:[.29,.665,-.42],max:1.5}}});
  wear(HERO,'head',P.helmet,[0,.045,-.05],.96,[-.16,0,0]);camMix({az:10,el:21,d:3.3,at:[0,.93,-.60]},{az:6,el:14,d:3.0,at:[0,1.01,-.62]},ease(span(t,25.6,28)));focus(null);setBias(250000);};
SH.S10=t=>{const wo=T("won't",28.7),st=T('stairs',29.3);SETS.lobby.visible=true;put('sky',[-1.45,1.5,-2.6],{s:[3,3,1]});P.sky.material=SKY.snow;light(LIGHT.lobby);const k=ease(span(t,28.35,28.95))*(1-ease(span(t,st-.05,st+.30))),letgo=ease(span(t,st,st+.4)),b=[-.20,.575,.02];btn(b,{r:[.35,0,0],s:.62,lit:[1,0,0]});
  const nw=[.36,.955,-.20],hp=mix([nw[0]-.02,nw[1]+.03,nw[2]],[.24,.99,-.05],letgo);
  act(HERO,{p:[-.02,0,-.25],yaw:lerp(40,20,letgo),expr:seqE(t,[[28,'neutral'],[wo,'worried']]),gaze:t<st-.1?[1.6,1.7,-.7]:[.25,.1,.1],hands:{left:'grip',right:'open'},pose:{lean:-.0,tilt:.04*letgo},legs:{right:[.035+.95*k,-.25*k,0,.30*k]},arms:{left:{to:[b[0]-.07,b[1]+.05,b[2]+.05]},right:{to:hp,max:1.5,bend:-1}}});
  wear(HERO,'head',P.helmet,[0,0,0],.96);wear(HERO,'head',scarf,[0,-.235,.02],1);flakes.set(i=>{const y=2.4-((t*.55+hash(i)*2.6)%2.6);return i>90?null:{p:[-2.0+1.1*hash(i+5)+.05*Math.sin(t+i),y,-1.6-.6*hash(i+9)],s:.012+.010*hash(i+2)};});
  camMix({az:-6,el:3,d:4.3,at:[-.02,1.10,-.45]},{az:-3,el:6,d:4.0,at:[.0,.96,-.35]},ease(span(t,28.7,29.95)));focus(null);setBias(60000);};
SH.S11=t=>{const dog=T('dog',30.1),hel=T('hello',31);SETS.snow.visible=true;put('sky',[0,3,-6],{s:[18,9,1]});P.sky.material=SKY.snow;light(LIGHT.snow);put('streetlamp',[1.05,-.02,-1.55],{s:.62});
  const dist=.16*(t-30)+.05,x=.60-dist;const b=[x,.60,.30];btn(b,{r:[.35,0,0],s:.62,lit:[1,0,0]});
  act(HERO,{p:[x,0,.08],yaw:t<hel-.05?-50:-35,expr:seqE(t,[[30,'worried'],[dog,'surprised'],[hel,'worried']]),act:'walk',pace:dist/.20/2/t,gaze:t<hel?[-.34,.45,.4]:t<hel+.35?[-.35,1.1,-.8]:[.1,0,.6],hands:{left:'grip',right:'grip'},arms:{left:{to:[b[0]-.10,b[1]+.05,b[2]+.04]},right:{to:[b[0]+.10,b[1]+.05,b[2]+.04]}}});wear(HERO,'head',P.helmet,[0,0,0],.96);wear(HERO,'head',scarf,[0,-.235,.02],1);
  const wag=ease(span(t,dog,dog+.15));put('dog',[-.34,.0,.42],{r:[0,.55,0],s:lerp(1.12,1.2,back(span(t,dog,dog+.25)))});part('dog','dog_tail').rotation.set(0,.55*Math.sin((t-dog)*21)*wag,0);
  act(NEI,{p:[-.52,0,-1.0],yaw:35,expr:seqE(t,[[30,'happy'],[hel+.34,'sad']]),gaze:[x,1.0,.1],hands:{left:'open'},seed:5,pose:{lean:0},arms:{left:{to:[-.95+.05*Math.sin((t-30.72)*13),.93,-.95],bend:-1,k:ease(span(t,30.62,30.95)),max:1.3}}});
  flakes.set(i=>{const y=3.0-((t*(.55+.3*hash(i+1))+hash(i)*3.1)%3.1);return {p:[-2.2+4.4*hash(i+5)+.08*Math.sin(t*1.3+i),y,-1.9+3.2*hash(i+9)],s:.008+.010*hash(i+2)};});
  camMix({az:3,el:12,d:5.4,at:[.10,.64,-.1]},{az:-2,el:12,d:5.0,at:[-.06,.66,-.1]},span(t,30,31.967));focus(null);setBias(60000);};
SH.S12=t=>{const n1=T('nothing',31.9),bc=T('because',33.2),ha=T('happens',33.7),al=T('all',34.3);SETS.living.visible=true;put('sky',[-1.42,1.45,-2.8],{s:[3,3,1]});P.sky.material=SKY.grey;light(LIGHT.living);put('calendar',[.34,1.88,-1.398],{s:.92});put('clock',[-.40,1.96,-1.398],{s:.95});part('clock','clock_min').rotation.z=-Math.floor(t)*Math.PI/30;part('clock','clock_hour').rotation.z=-1.9;const cu=SETS.living.getObjectByName('living_curtain');cu.rotation.z=.012*Math.sin(t*1.1);cu.rotation.x=.018*Math.sin(t*.9);
  const seat=[0,-.02,-.30];put('bubblewrap',[0,.47,-.30],{s:[1.02,.98,.86]});const b=[0,.545,.09];btn(b,{r:[.38,0,0],s:.62,lit:[1,0,0]});mug('mug',[.26,.3575,.62],0,1,-.5);const pop=span(t,T('nothing',33.4),T('nothing',33.4)+.22);if(pop>0&&pop<1){put(popRing,[.17,.74,-.075],{s:.018+.055*out(pop)});popRing.material.opacity=1-pop;}
  act(HERO,{p:seat,sit:true,yaw:lerp(0,-10,ease(span(t,31.97,34.9))),expr:seqE(t,[[31.96,'proud'],[bc,'neutral'],[ha,'tired'],[al,'sad']]),gaze:t<bc?[-1.2,1.3,-.6]:t<al?[0,.5,.4]:[.15,.9,3],hands:{left:'relaxed',right:'relaxed'},pose:{lean:0,x:0,tilt:0,hd:t>al?.06*ease(span(t,al,al+.3)):0},arms:{left:{to:[-.17,.60,.10],max:1.4},right:{to:[.17,.60,.10],max:1.4}}});wear(HERO,'head',P.helmet,[0,0,0],.96);
  camMix({az:0,el:6,d:4.05,at:[0,1.02,-.4]},{az:0,el:6,d:3.8,at:[0,1.05,-.4]},span(t,31.967,34.9));focus(null);setBias(250000);};
const street=(L,over)=>{SETS.cafe.visible=true;put('sky',[0,3,-6.5],{s:[20,11,1]});P.sky.material=SKY.day;light(L,over);const d=SETS.cafe.getObjectByName('cafe_door');d.position.set(.40,0,-1.52);d.rotation.y=0;put('streetlamp',[-2.75,0,-.35],{s:.66});return d;};
const HP=[-.31,0,.10],SP=[.33,0,-.02];
SH.S13=t=>{const str=T('straight',36.6),into=T('into',37),cof=T('coffee',37.6),ev=T('everywhere',38.2);const d=street(LIGHT.street);const open=ease(span(t,35.0,35.5));d.rotation.y=-1.75*open*(1-ease(span(t,36.7,37.6)));
  const wk=ease(span(t,34.6,into)),hx=lerp(-.55,HP[0],wk),hz=lerp(-.25,HP[2],wk),dist=Math.hypot(hx+.55,hz+.25),rec=out(span(t,into,into+.4))*.05;
  const bk=ease(span(t,35.45,into)),sx=lerp(.72,.15,bk)+(SP[0]-.15)*out(span(t,into+.02,into+.75)),sz=lerp(-1.02,.02,bk)+(SP[2]-.02)*out(span(t,into+.02,into+.75)),sd=Math.hypot(sx-.72,sz+1.02);const hp=[hx-rec,0,hz],hit=t>=cof-.06,H=hit&&t>cof+.24?HEROS:HERO,A=hit&&t>cof+.20?STRS:STR;
  const b=[hp[0]-.12,.60,hp[2]+.18];btn(b,{r:[.35,0,0],s:.62,lit:[1,0,0]});
  act(H,{p:hp,yaw:lerp(45,30,ease(span(t,str,into))),act:t<into?'walk':'idle',pace:dist/.40/2/t,expr:seqE(t,[[34.9,'tired'],[str,'worried'],[cof,'surprised'],[ev,'sad']]),gaze:t<str?[hp[0]+.5,0,.9]:t<ev?[sx,.95,sz]:[hp[0]+.06,.55,.3],hands:{left:'grip',right:'open'},pose:{lean:0,tilt:t>into?.10*Math.exp(-(t-into)*3.2)*Math.cos((t-into)*6):.0,...(t>ev?{hd:.10*ease(span(t,ev,ev+.3))}:{})},arms:{left:{to:[b[0]-.08,b[1]+.05,b[2]+.04],max:1.4},...(t>into-.05?{right:{to:[hp[0]+.27,.74,.25],bend:-1,k:ease(span(t,into-.05,into+.18))*(1-.6*ease(span(t,ev,ev+.5)))}}:{})}});
  const fly=out(span(t,into,into+.30)),mp=mix([sx-.30,.66,sz+.10],[sx-.36,.80,sz+.10],fly*(1-.75*ease(span(t,ev,ev+.7)))),tilt=lerp(0,1.15,fly)*(1-ease(span(t,ev,ev+.6)));mug('mug2',mp,tilt,1-span(t,cof-.1,cof+.35),2.9);
  act(A,{p:[sx,0,sz],yaw:t<into?55:lerp(55,-40,ease(span(t,into+.02,into+.30))),act:t<into?'walk':'idle',pace:sd/.40/2/t,expr:seqE(t,[[34.9,'happy'],[into,'surprised']]),gaze:t<into?[1.6,1.2,-1.4]:[hp[0],1,hp[2]],seed:6,hands:{left:'grip',right:'open'},pose:{lean:0,tilt:t>into?-.09*Math.exp(-(t-into)*3)*Math.cos((t-into)*6):0},arms:{left:{to:[mp[0]+.066,mp[1]+.07,mp[2]+.03],max:1.4,bend:-1},right:{to:t<into?[sx+.44+.05*Math.sin(t*13),.98,sz+.05]:[sx+.36,.74,sz+.1],k:t<into?ease(span(t,35.0,35.3)):1,bend:-1}}});
  drops.set(i=>{const st=cof-.10+.22*hash(i),dt=t-st;if(dt<=0)return null;const L=i%2,x0=mp[0],y0=1.05,vx=(L?-1.0:1.15)*(.35+.75*hash(i+1)),vy=1.9+1.5*hash(i+2),vz=.55*(hash(i+3)-.25),y=y0+vy*dt-4.4*dt*dt;if(y<.012)return null;return {p:[x0+vx*dt,y,sz+.16+vz*dt],s:.011+.017*hash(i+4),stretch:1.2};});
  const sk=span(t,cof-.08,cof+.34);if(sk>0&&sk<1)stream.set(u=>{const v=lerp(inn(sk)*.8,Math.min(1,sk*1.9),u);return [mp[0]+lerp(.62,-.50,v)*Math.min(1,sk*2.2),1.02+.62*Math.sin(Math.PI*v)*Math.min(1,sk*2)-.5*sk*sk,sz+.18];},u=>.030*Math.sin(Math.PI*clamp(u,.04,.96))*(1+.35*Math.sin(u*16+t*20))*(1-sk*.5));
  const wh=Math.exp(-Math.max(0,t-into)*7)*(t>into?1:0);const kz=ease(span(t,35.2,into+.12));camMix({az:-3,el:6,d:4.7,at:[.03,.88,-.35]},{az:2,el:6,d:4.6,at:[-.03,.78,-.0]},kz);camera.position.x+=.03*wh*Math.sin((t-into)*55);camera.updateMatrixWorld(true);focus(null);setBias(60000);};
SH.S14=t=>{const al=T('already',39.6),bt=T('button',40.2);street(LIGHT.shade);const b=[HP[0]+.06,.665,HP[2]+.30],k=ease(span(t,39.1,39.45)),fl=t>bt-.05?(Math.sin((t-bt)*46)>.2&&t<bt+.42?.25:1):1;btn(b,{r:[.42,0,0],s:.72,lit:[1,0,0],flick:fl});glow.intensity=.35*fl;glow.position.set(b[0]-.05,b[1]+.15,b[2]+.16);
  act(HEROS,{p:HP,yaw:lerp(25,20,k),expr:seqE(t,[[39.16,'angry'],[al,'worried']]),gaze:[b[0]+.10,.68,b[2]+.2],hands:{left:'grip',right:'point'},pose:{lean:0,hd:.05,sh:.012},arms:{left:{to:[b[0]-.11,b[1]+.03,b[2]+.06],max:1.4},right:{to:mix([b[0]+.20,b[1]+.24,b[2]],[b[0]+.055,b[1]+.185,b[2]+.06],k),max:1.4,wrist:-.25,bend:-1}}});
  camMix({az:-9,el:8,d:2.85,at:[HP[0]+.03,.88,.18]},{az:-5,el:9,d:2.5,at:[HP[0]+.04,.88,.2]},ease(span(t,39.1,40.9)));focus([HP[0],.95,HP[2]+.12],.006);setBias(250000);};
const laugh=(t,s)=>t>s?.020*Math.abs(Math.sin((t-s)*Math.PI*3.4)):0;
const pair=(t,{he,hy,hg,hands='point',hArm,sArm,sy,se,sg,sAct={},hAct={},stainOn=true,b})=>{btn(b,{r:[.38,0,0],s:.66,lit:[1,0,0]});
  act(stainOn?HEROS:HERO,{p:HP,yaw:hy,expr:he,gaze:hg,hands:{left:'grip',right:hands},pose:{lean:0},arms:{left:{to:[b[0]-.10,b[1]+.03,b[2]+.05],max:1.4},right:{to:hArm,max:1.5,wrist:.6}},...hAct});
  act(stainOn?STRS:STR,{p:SP,yaw:sy,expr:se,gaze:sg,seed:6,hands:{left:'grip',right:'open'},...sAct});};
const HB=[HP[0]+.02,.630,HP[2]+.26],onCap=[HB[0]+.055,HB[1]+.172,HB[2]+.05],SM=[SP[0]-.27,.66,SP[2]+.14];
SH.S15=t=>{const la=T('laughing',41.4),him=T('him',43.4),wring=ease(span(t,41.0,41.3))*(1-ease(span(t,42.4,42.8))),pt=ease(span(t,42.5,42.85))*(1-ease(span(t,43.75,44.1)));street(LIGHT.street);mug('mug2',SM,.25,0,2.9);
  const y=laugh(t,la);pair(t,{b:HB,he:seqE(t,[[40.9,'worried'],[la,'surprised'],[him,'neutral']]),hy:lerp(30,40,ease(span(t,41.1,41.6))),hg:t<la+.8?[SP[0],1,0]:t<him?[SP[0],.6,.1]:[HP[0]+.05,.55,.35],hArm:onCap,se:seqE(t,[[40.9,'surprised'],[la,'happy']]),sy:lerp(-35,-25,ease(span(t,41.5,42.3))),sg:t<la?[SP[0]-.05,.5,.3]:[HP[0],1,HP[2]],
    sAct:{hands:{left:'grip',right:pt>.4?'point':'open'},pose:{lean:0,sh:y*1.3,hy:y*.5,tilt:-.03+.03*Math.sin((t-la)*5)*(t>la?1:0)},arms:{left:{to:[SM[0]+.066,SM[1]+.06,SM[2]+.03]},right:{to:pt>0?mix([SP[0]+.24,.72,.2],[HP[0]+.36,.86,.26],pt):mix([SP[0]+.20,.55,.1],[SP[0]-.02,.66,.22],wring),max:1.9}}}});
  drops.set(i=>{if(i>14)return null;const u=((t-40.9)*.8+hash(i))%1;return {p:[i%3?SP[0]-.15+.3*hash(i+2):SM[0]-.05,.62-.62*u*u-.02*i%.1,SP[2]+.12],s:.008*(1-.3*u),stretch:1.6};});
  const r=ease(span(t,41.05,41.55)),e=ease(span(t,42.0,43.2));camMix({az:-3,el:7,d:2.9,at:[HB[0]+.04,.88,.1]},{az:4,el:6,d:4.35,at:[-.01,.79,0]},r);if(e>0)camMix({az:4,el:6,d:4.35,at:[-.01,.79,0]},{az:1,el:6,d:4.55,at:[.0,.78,0]},e);focus(null);setBias(60000);};
SH.S16=t=>{const er=T('erase',45),tk=T('takes',46.3),lg=T('laugh',46.7),R=ease(span(t,44.95,46.25)),gone=ease(span(t,tk,lg+.25));street(LIGHT.imagined);mug('mug2',SM,lerp(.25,0,R),R,2.9);const y=laugh(t,44.0)*(1-gone);
  pair(t,{b:HB,stainOn:R<.55,he:seqE(t,[[44.16,'neutral'],[er,'smirk'],[lg,'sad']]),hy:lerp(35,30,R),hg:t<tk?[SM[0],.8,.2]:[SP[0],1.1,0],hArm:onCap,se:seqE(t,[[44.16,'happy'],[tk,'neutral']]),sy:t<tk?-25:lerp(-25,55,gone),sg:t<tk?[HP[0],1,HP[2]]:[2.4,1.1,.4],
    sAct:{pose:{lean:0,sh:y,hy:y*.5,tilt:.02*gone},arms:{left:{to:[SM[0]+.066,SM[1]+.06,SM[2]+.03]},right:{to:[SP[0]+.24,.52,.1]}}}});
  const m=mouth(SM,.1);drops.set(i=>{const st=44.75+.95*hash(i),u=span(t,st,st+.62);if(u<=0||u>=1)return null;const h=i%3===0,x0=(h?HP[0]:SP[0])+(hash(i+1)-.5)*.30,y0=.42+.38*hash(i+2);return {p:[lerp(x0,m[0],ease(u)),lerp(y0,m[1]+.02,u)+.10*Math.sin(Math.PI*u),lerp(.18,m[2],u)],s:.009+.014*hash(i+4),stretch:1.25};});
  camMix({az:2,el:6,d:4.7,at:[.01,.78,0]},{az:0,el:6,d:4.45,at:[.02,.79,0]},ease(span(t,44.0,47.8)));focus(null);setBias(60000);};
SH.S17=t=>{const le=T('lets',48.2),go=T('go',48.4),o=ease(span(t,go-.06,go+.28));street(LIGHT.street);mug('mug2',[SP[0]+.10,.62,-1.02],.1,0,.3);btn(HB,{r:[.38,0,0],s:.72,lit:[1,0,0]});
  act(HEROS,{p:HP,yaw:lerp(30,25,o),expr:seqE(t,[[47.8,'worried'],[le,'closed'],[go,'happy']]),gaze:t<go?[HB[0],.65,.4]:[SP[0],1,-.4],hands:{left:'grip',right:t<go?'point':'open'},pose:{lean:0,tilt:.02*o},arms:{left:{to:[HB[0]-.11,HB[1]+.03,HB[2]+.05],max:1.4},right:{to:mix([HB[0]+.055,HB[1]+.185,HB[2]+.05],[HB[0]+.36,HB[1]-.02,HB[2]],o),max:1.5,wrist:.6*(1-o)}}});
  const y=laugh(t,47);act(STRS,{p:[SP[0]+.02,0,-1.15],yaw:-25,expr:face('happy'),gaze:[HP[0],1,HP[2]],seed:6,hands:{left:'grip',right:'open'},pose:{lean:0,sh:y,hy:y*.5},arms:{left:{to:[SP[0]+.02,.66,-1.0]}}});
  camMix({az:-8,el:8,d:2.75,at:[HP[0]+.14,.88,.12]},{az:-7,el:8,d:3.3,at:[HP[0]+.20,.86,.1]},out(span(t,47.8,48.95)));focus([HP[0],.9,HP[2]+.1],.006);setBias(60000);};
SH.S18=t=>{const two=T('two',52.6);office(t,{sky:'dusk',clock:6.1});P.chair.visible=P.lamp.visible=P.bin.visible=false;light(LIGHT.dusk);const y=1.02,z=.55;put('shelf',[0,y,z]);btn([-.24,y+.006,z+.01],{s:.85,lit:[1,0,0],dust:1});glow.intensity=.75;glow.position.set(-.30,y+.20,z+.22);lamp.visible=true;lamp.color.set('#ffb27a');lamp.intensity=3.4;lamp.position.set(1.3,y+1.0,z+1.4);lamp.target.position.set(.1,y,z);
  mug('mug',[.17,y+.002,z+.02],0,1,-.5);mug('mug2',[.345,y+.002,z+.0],0,1,.5);vapour([.17,y+.15,z+.02],t);
  const v=.155,d=v*(t-49.1),x=-.98+d,pc=v/.40/2*(t-49.1)/t;for(const [a,dx,yw,sd] of [[HEROS,0,50,3],[STRS,.62,-50,6]])act(a,{p:[x+dx,0,-1.05],yaw:yw,act:'walk',pace:pc,expr:face('happy'),gaze:dx?[x,1,-1.05]:[x+.62,1,-1.05],seed:sd});
  motes.set(i=>({p:[-.7+1.5*hash(i)+.05*Math.sin(t*.5+i),y+.02+((hash(i+3)*.6-t*.018*(1+hash(i+1)))%.6+.6)%.6,z-.1+.5*hash(i+6)],s:.0018+.0026*hash(i+2)}));
  camMix({az:-14,el:9,d:1.75,at:[-.26,y+.17,z]},{az:8,el:8,d:1.62,at:[.22,y+.14,z]},ease(span(t,49.4,two+.45)));focus([lerp(-.24,.24,ease(span(t,49.4,two+.45))),y+.08,z+.08],.013);setBias(0);};
SH.S19=t=>{const st=T('still',55.4),fe=T('fell',56.3),settle=1614/30+ (90/30);office(t,{clock:10.2});light(LIGHT.day);const mp=[-.36,.80,.06];mug('mug',mp,0,1);vapour([mp[0],mp[1]+.16,mp[2]],t);
  const tap=samplePerformance({preset:'point',start:Math.round(fe*30)-9,contact:Math.round(fe*30),end:Math.round(fe*30)+14},Math.round(t*30)),tk=ease(span(t,fe-.42,fe))*(1-.55*ease(span(t,fe+.18,fe+.5)));
  act(HEROS,{p:SEAT,sit:true,yaw:lerp(25,35,ease(span(t,54.2,55.4))),expr:seqE(t,[[53.8,'proud'],[st,'happy'],[fe,'smirk']]),gaze:t<54.9?[.10,.60,.1]:t<fe+.1?[.6,1.05,-.6]:[-.36,.8,.1],hands:{left:'grip',right:'relaxed'},pose:{lean:0},arms:{left:{to:[mp[0]+.066,mp[1]+.07,mp[2]+.03]},right:{to:[.27,DESK+.05,.06]}}});
  act(STRS.clean??STR,{p:[.40+.07*ease(span(t,55.5,56.2)),0,-.88],yaw:lerp(-28,38,ease(span(t,55.6,56.2))),expr:seqE(t,[[53.8,'happy'],[fe,'wink'],[fe+.42,'happy']]),gaze:t<fe+.2?[.08,.65,-.3]:[0,1.1,-.4],seed:6,hands:{left:'point',right:'relaxed'},pose:{lean:0,tilt:.10+.02*(tap?.followThrough??0)},arms:{left:{to:mix([.30,.62,-.8],[.115,.755,-.36],tk),k:Math.max(.25,tk),max:1.9}}});
  const z=ease(span(t,54.3,56.75));camMix({az:4,el:10,d:2.35,at:[.08,.95,-.35]},DESKCAM,z);focus([0,.9,-.35],.004);setBias(400000);};

/* ---------- frame ---------- */
window.DUR=plan.duration;window.SHOTS=S;
const shotAt=s=>S.find(x=>s<x.b-1e-6)??S[S.length-1];
function pose(seconds){
  for(const o of Object.values(SETS))o.visible=false;for(const o of Object.values(P))o.visible=false;SETS.office.traverse(o=>{if(o.name==='office_decor')o.visible=true;});
  for(const o of [puddle,scarf,halo,guard,dragon,coin,popRing,stream.mesh,drops.mesh,crumbs.mesh,flakes.mesh,motes.mesh,steam.mesh])o.visible=false;
  for(const a of Object.values(ACTORS)){a.object.visible=false;a.state.pose=undefined;}for(const v of attached.values())v.live=false;
  lamp.visible=false;lamp.intensity=0;lamp.color.set('#ffcf8a');glow.intensity=0;bite(true);report=[];hold=9;bias=0;
  const s=shotAt(seconds);SH[s.id](seconds);
  for(const [prop,v] of [...attached])if(!v.live){v.detach();attached.delete(prop);}
  // hidden actors must not pay for or pollute the cast update
  for(const a of Object.values(ACTORS))if(!a.object.visible)a.state.p=[0,-50,0];
  updateStyxCharacters(scene,camera,seconds,'day',0,{litCharacters:true});armBias(bias);return s; // after the update, so new arm cards are biased on their first frame
}
window.frame=seconds=>{const s=pose(seconds);post.render(seconds);window.LAST=s.id;return renderer.domElement.toDataURL('image/jpeg',.94);};
/** Raycast + framing audit used by QA (not part of rendering). */
window.audit=seconds=>{window.frame(seconds);scene.updateMatrixWorld(true);const s=shotAt(seconds),rc=new THREE.Raycaster();rc.layers.enableAll();const meshes=[];
  for(const o of [...Object.values(SETS),...Object.values(P)])if(o.visible&&o.name!=='sky')o.traverse(m=>{if(m.isMesh&&m.visible)meshes.push(m);});
  return {shot:s.id,t:seconds,cam:{p:camera.position.toArray(),q:camera.quaternion.toArray(),fov:camera.fov},actors:report.map(r=>{const a=r.actor,g=n=>a.getAnchor(n),head=g('head'),lf=g('leftFoot'),rf=g('rightFoot'),base=new V3(...a.state.p),chest=new V3(head.x,(head.y*.62+(r.seat?0:0)+base.y*.0)+.0,head.z),pts={head,chest:new V3(base.x,head.y-.36*a.scale,base.z),feet:lf.clone().lerp(rf,.5)};
    const out={};for(const [k,p] of Object.entries(pts)){const n=p.clone().project(camera),dir=p.clone().sub(camera.position),d=dir.length();rc.set(camera.position,dir.normalize());rc.near=.05;rc.far=d-.06;const h=rc.intersectObjects(meshes,false)[0];out[k]={p:p.toArray().map(v=>+v.toFixed(3)),ndc:[+(n.x*.5+.5).toFixed(3),+(n.y*.5+.5).toFixed(3)],hit:h?(h.object.name||h.object.parent?.name||'mesh'):null};}
    const top=new V3(head.x,head.y+.262*a.scale,head.z).project(camera);return {who:r.who,expr:r.expr,act:r.act,yaw:+r.yaw.toFixed(0),talk:false,gaze:r.gaze,top:+(top.y*.5+.5).toFixed(3),anchorsY:[+lf.y.toFixed(3),+rf.y.toFixed(3)],...out};})};};
window.ready=true;
