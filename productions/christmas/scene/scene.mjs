// Christmas Short, stage 2 scene. Every value is a pure function of the frame number.
import * as THREE from 'three';
import {createStyxActor,defineStyxCharacter} from '/styx/characters.mjs';
import {makeEpisodePost} from '/post.js';
import {addStyxLighting,applyHdriEnvironment,configureShadowLight,setStyxFaceKey} from '/styx/lighting.mjs';
import {loadStyxProp,loadStyxSet} from '/styx/set-model.mjs';
import {seatStyxActor} from '/styx/styx-motion.mjs';
import {reactionBeats,samplePerformance} from '/production/acting.mjs';
import {cameraAt,clamp,drift,lerp,mood,path,placeCamera,smooth,solveActor,step} from './rig.mjs';
import {canvasTexture,drawGlow,drawMap,drawStars,starField} from './paint.mjs';

const query=new URLSearchParams(location.search);
const width=Number(query.get('w'))||540,height=Number(query.get('h'))||960;
const renderer=new THREE.WebGLRenderer({preserveDrawingBuffer:true,antialias:true,powerPreference:'high-performance'});
renderer.setSize(width,height);
renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFShadowMap;
document.body.appendChild(renderer.domElement);
const scene=new THREE.Scene();
const camera=new THREE.PerspectiveCamera(30,width/height,.05,220);
const json=async u=>{const r=await fetch(u);if(!r.ok)throw new Error(u+' could not be loaded');return r.json();};
const [plan,castFile]=await Promise.all([json(window.PLAN??'./plan.json'),json('./cast.json')]);
const url=p=>new URL(p,import.meta.url);

// ---------------------------------------------------------------- light
const {sun,sky,ambient,rim}=addStyxLighting(scene,'day',{shadows:true});
configureShadowLight(sun,{mapSize:2048,extent:12});
setStyxFaceKey(scene,sun);
const glow=new THREE.PointLight('#ff3a22',0,7,1.6),warm=new THREE.PointLight('#ffc27a',0,7,1.7),cool=new THREE.PointLight('#7fd8c0',0,9,1.5);
scene.add(glow,warm,cool);
const hdri=Object.fromEntries(plan.assets.environments.map(e=>[e.id,e.hdri]));
const envNight=await applyHdriEnvironment(renderer,scene,url(hdri['capsule']));
const envRoom=await applyHdriEnvironment(renderer,scene,url(hdri['mission-control']));

// ---------------------------------------------------------------- sets
const worlds={};
for(const id of ['capsule','mission-control','crew-quarters','orbit']){
  const g=worlds[id]=new THREE.Group();g.name=id;scene.add(g);
  await loadStyxSet(g,url(plan.assets.environments.find(e=>e.id===id).path));
}
const FX=3;   // Styx no-ink layer: glows and screens carry no outline
const fx=(geo,mat,parent)=>{const m=new THREE.Mesh(geo,mat);m.layers.set(FX);m.castShadow=m.receiveShadow=false;parent.add(m);return m;};
const add=o=>new THREE.MeshBasicMaterial({transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,...o});
const starsTex=canvasTexture(512,512,drawStars),glowTex=canvasTexture(256,256,drawGlow);

const windows=[-1,1].map(s=>{
  const back=fx(new THREE.PlaneGeometry(1.1,1.1),new THREE.MeshBasicMaterial({map:starsTex}),worlds.capsule);
  back.position.set(s*1.24,1.55,-1.62);
  const red=fx(new THREE.PlaneGeometry(1.5,1.5),add({map:glowTex,color:'#ff4a2a'}),worlds.capsule);
  red.position.set(s*1.24-.02,1.56,-1.50);
  const blue=fx(new THREE.PlaneGeometry(1.6,1.0),add({map:glowTex,color:'#4aa2ff'}),worlds.capsule);
  blue.position.set(s*1.24,1.20,-1.56);
  return {red,blue};
});
const mapMat=new THREE.MeshBasicMaterial({map:canvasTexture(1024,512,drawMap)});
fx(new THREE.PlaneGeometry(3.24,1.58),mapMat,worlds['mission-control']).position.set(0,2.06,-3.56);
const blip=fx(new THREE.PlaneGeometry(.34,.34),add({map:glowTex,color:'#ff5a3a'}),worlds['mission-control']);
blip.position.set(-.35,2.22,-3.48);
const daylight=fx(new THREE.PlaneGeometry(1.6,1.6),new THREE.MeshBasicMaterial({color:'#e9f4ff'}),worlds['crew-quarters']);
daylight.position.set(-1.42,1.62,-2.35);

// CC0 Poly Haven furniture
const cc0=async(id,world,p,ry=0,s=1)=>{
  const {root}=await loadStyxSet(worlds[world],url(plan.assets.props.find(a=>a.id===id).path));
  root.position.fromArray(p);root.rotation.y=ry;Array.isArray(s)?root.scale.fromArray(s):root.scale.setScalar(s);return root;
};
for(const s of [-1,1])await cc0('mdl-monitor','mission-control',[s*1.60,.663,.42],Math.PI-s*.35,.92);
for(const x of [-1.15,0,1.15])await cc0('mdl-chair','mission-control',[x,0,-.26],0);
await cc0('mdl-lamp','mission-control',[-.60,.735,.50],1.9,.80);
await cc0('mdl-clipboard','mission-control',[.30,.668,.55],.3,1.1);
await cc0('mdl-desk','mission-control',[-2.3,0,-2.6],.0,.9);
await cc0('mdl-table','crew-quarters',[-.02,0,.32],0,[.74,1.05,.86]);
await cc0('mdl-chair','crew-quarters',[.58,0,-.62],0);
await cc0('mdl-toolbox','crew-quarters',[-.02,.585,.24],0,.82);

const orbit=worlds.orbit,earth=orbit.getObjectByName('orb-earth'),cloud0=orbit.getObjectByName('orb-cloud');
earth.position.set(0,-4,-24);earth.castShadow=false;
const stars=starField(THREE,900);stars.layers.set(FX);orbit.add(stars);
const air=fx(new THREE.SphereGeometry(30.9,96,64),new THREE.ShaderMaterial({transparent:true,depthWrite:false,side:THREE.BackSide,blending:THREE.AdditiveBlending,
  vertexShader:'varying vec3 n,v;void main(){vec4 p=modelViewMatrix*vec4(position,1.);n=normalize(normalMatrix*normal);v=normalize(p.xyz);gl_Position=projectionMatrix*p;}',
  fragmentShader:'varying vec3 n,v;void main(){float d=clamp(dot(normalize(n),normalize(v)),0.,1.);gl_FragColor=vec4(vec3(.22,.55,1.)*pow(d*3.1,2.6)*.55,1.);}'}),orbit);
air.position.set(0,-34,-24);
const light=fx(new THREE.PlaneGeometry(1,1),add({map:glowTex,color:'#ff3a24'}),orbit),core=fx(new THREE.PlaneGeometry(1,1),add({map:glowTex,color:'#ffd9c8'}),orbit);
const story=new THREE.Group();orbit.add(story);
const clouds=[];cloud0.removeFromParent();
for(let i=0;i<13;i++){
  const c=cloud0.clone();c.scale.setScalar(1.3+(i*7%5)*.28);
  c.position.set(-3+i*2.35,-3.6-(i%3)*.55,-1.5-(i*5%4)*2.4);c.rotation.y=i*1.3;story.add(c);clouds.push(c);
}
const tex=async(p,srgb)=>{const t=await new THREE.TextureLoader().loadAsync(url(p));if(srgb)t.colorSpace=THREE.SRGBColorSpace;return t;};
const moonPath=plan.assets.props.find(a=>a.id==='tex-moon').path;
const moon=new THREE.Mesh(new THREE.SphereGeometry(3.1,64,48),new THREE.MeshStandardMaterial({map:await tex(moonPath,true),normalMap:await tex(moonPath.replace('Diffuse','nor_gl')),roughness:.95,emissive:'#fff1cf',emissiveIntensity:.42}));
moon.material.emissiveMap=moon.material.map;story.add(moon);
const halo=fx(new THREE.PlaneGeometry(16,16),add({map:glowTex,color:'#ffe2a8',opacity:.5}),story);

// ---------------------------------------------------------------- props
const props={};
const load=async id=>(await loadStyxProp(scene,url(plan.assets.props.find(a=>a.id===id).path))).root;
for(const id of ['mic','bells','harmonica','floss','checklist','mug','sketch','capsule-ext','sleigh','santahat','beard'])props[id]=await load('prop-'+id);
const copy=(root,n)=>Array.from({length:n},()=>{const c=root.clone(true);c.userData={...root.userData,styxProp:true};scene.add(c);return c;});
const headsets=copy(await load('prop-headset'),6),pods=copy(await load('prop-pods'),8);
const ring=await load('prop-neckring'),ringBlue=await load('prop-neckring-blue');
const deskMics=copy(props.mic,1),floss=[1,2,3,4].map(i=>props.floss.getObjectByName('floss_'+i));
const nose=fx(new THREE.PlaneGeometry(.55,.55),add({map:glowTex,color:'#ff3a24'}),story);

// ---------------------------------------------------------------- cast
const cast={};
for(const c of castFile.cast){
  const actor=createStyxActor(scene,{who:defineStyxCharacter(c.id,c),p:[0,0,0],expr:'neutral',act:'idle',seed:c.seed});
  cast[c.id]={id:c.id,actor,held:[],worn:[],now:null};
}
const wear=(id,...rows)=>{for(const [prop,opt] of rows){cast[id].actor.attachProp('head',prop);cast[id].worn.push({prop,side:'head',...opt});prop.visible=true;}};
wear('pilot',[headsets[0],{at:[0,0,.05],follow:0}],[ring,{at:[0,-.262,0],follow:0}]);
wear('cmdr',[headsets[1],{at:[0,0,.05],follow:0}],[ringBlue,{at:[0,-.262,0],follow:0}]);
['capcom','fc1','fc2','fc3'].forEach((id,i)=>wear(id,[headsets[2+i],{at:[0,0,.05],follow:0}]));
wear('santa',[props.santahat,{follow:.2,at:[0,.012,.012]}],[props.beard,{follow:.5,at:[0,0,.012]}]);
const bound=new Map();
function hold(prop,id,side,opt={}){
  const key=id+side;
  if(bound.get(prop)?.key!==key){bound.get(prop)?.detach();bound.set(prop,{key,detach:cast[id].actor.attachProp(side==='L'?'leftHand':'rightHand',prop)});}
  prop.visible=true;cast[id].held.push({prop,side,...opt});
}
function free(prop,p,r=[0,0,0],s=1){
  if(bound.has(prop)){bound.get(prop).detach();bound.delete(prop);}
  if(prop.parent!==scene)scene.add(prop);
  prop.visible=true;prop.position.fromArray(p);prop.rotation.set(...r);prop.scale.setScalar(s);
}

// ---------------------------------------------------------------- staging constants
const seat=x=>seatStyxActor({x,z:.06,seatY:.47},{clearance:.24,facingYaw:0});
const PX=-.57,CX=.57,P0=seat(PX),C0=seat(CX);
const WIN=[-1.24,1.55,-1.0],FACE={pilot:[PX,1.16,.3],cmdr:[CX,1.16,.3]},WALL=[-.03,.82,.23];
const mc=x=>seatStyxActor({x,z:-.24,seatY:.47},{clearance:.24});
const SCREEN=[-2.6,2.2,1.2],ROOM_OBS=[{minX:-1.75,maxX:1.75,minZ:.11,maxZ:.86}];
const W=plan.narration.words.filter(w=>w.speaker==='capcom');
const talking=f=>W.some(w=>f>=w.start&&f<w.end);
const lap=(x,s)=>[x+s*.17,.60,.36];
const TAP=8.7;                       // frames between tune beats
const ringing=(f,f0)=>{const u=(f-f0)/TAP;if(u<0)return 0;const k=u%1;return Math.exp(-4.2*k)*Math.sin(k*Math.PI*2);};

// ---------------------------------------------------------------- shots
// yaw: apparent head yaw in degrees, + = toward screen right. gaze: world point the pupils follow.
const S={};
S.S01={env:'capsule',exp:0.55,red:1,cam:[{f:0,x:-.75,y:.90,z:.3,h:1.74,yaw:3,pitch:-5},{f:56,x:-.70,y:.95,z:.3,h:1.54,yaw:3,pitch:-4},{f:82,x:-.41,y:.96,z:.3,h:1.52,yaw:0,pitch:-1},{f:92,x:-.33,y:.93,z:.3,h:1.66,yaw:-1,pitch:-1},{f:118,x:0,y:.50,z:.3,h:3.02,yaw:3,pitch:-1}],
  cast:{
    pilot:{p:P0,sit:1,expr:[[0,'surprised'],[71,'smirk']],yaw:[-35,[66,76,40]],gaze:[WIN,[66,74,FACE.cmdr]],
      L:path([-1.02,1.12,.32],[60,84,[-.86,.62,.36]]),R:path([-.46,.95,.36],[61,67,[-.42,.89,.36]],[66,88,WALL]),hL:[[0,'point'],[72,'relaxed']],hR:[[0,'grip'],[84,'fist']],react:[[71,'realization',.7]]},
    cmdr:{p:C0,sit:1,expr:[[0,'neutral'],[80,'smug']],yaw:[-10,[74,84,-38]],gaze:[[.1,1.5,-1],[74,82,FACE.pilot]],L:lap(CX,-1),R:lap(CX,1)}},
  props:f=>{f<67?hold(props.mic,'pilot','R',{rot:.50,at:[-.005,.0],scale:1.05}):free(props.mic,drift([-.42,.93,.42],[.12,-.46,.02],67)(f),[0,0,.50+(f-67)*.006],1.05);}};

S.S02={env:'orbit',exp:0.42,bg:'#03050c',ship:f=>[(f-118)*.0036,(f-118)*.0004,0],
  cam:[{f:118,x:.25,y:-.75,z:.8,h:3.4,yaw:7,pitch:-4},{f:160,x:.28,y:-.9,z:.8,h:3.9,yaw:5,pitch:-3},{f:190,x:.20,y:-1.1,z:.6,h:4.6,yaw:3,pitch:-.5},{f:222,x:-.20,y:-1.55,z:0,h:5.8,yaw:-1,pitch:2.5},{f:238,x:-.32,y:-1.62,z:0,h:5.8,yaw:-2,pitch:2.8}],
  cast:{pilot:{inShip:1,expr:[[118,'surprised'],[182,'worried']],yaw:[30,[178,188,34]],gaze:[[3,2.6,4],[180,205,[2.4,-3,4]]],react:[[182,'fear',.6]]}}};

S.S03={env:'capsule',exp:0.63,red:.8,cam:[{f:238,x:0,y:0.35,z:.3,h:3.5,yaw:-7,pitch:-2},{f:335,x:0,y:0.39,z:.3,h:3.37,yaw:7,pitch:2}],
  cast:{
    pilot:{p:P0,sit:1,expr:[[238,'worried'],[308,'surprised'],[325,'smirk']],yaw:[30,[303,311,-34],[320,328,32]],gaze:[[.12,1.05,.4],[303,310,WIN],[320,326,FACE.cmdr]],L:lap(PX,-1),R:path([-.42,.62,.36],[318,330,[-.36,.68,.36]]),react:[[308,'shock',.7]]},
    cmdr:{p:C0,sit:1,expr:[[238,'neutral'],[280,'worried'],[315,'smirk']],yaw:[-30],gaze:[[.12,1.05,.4],[274,282,FACE.pilot]],
      L:path([.40,.66,.36],[238,256,[.19,.80,.40]]),R:path([.80,.62,.36],[266,280,[.24,1.02,.42]],[284,288,[.27,1.00,.42]],[288,292,[.24,1.02,.42]],[304,318,[.80,.62,.36]]),
      hL:[[238,'grip']],hR:[[238,'relaxed'],[268,'point'],[306,'relaxed']],bendR:1,react:[[280,'look',.6]]}},
  props:()=>hold(props.checklist,'cmdr','L',{rot:.06,at:[-.02,.02,.034],scale:1.28})};

S.S04={env:'mission-control',exp:0.62,dim:1,cam:[{f:335,x:.60,y:.46,z:0,h:3.12,yaw:5,pitch:4},{f:372,x:.05,y:.45,z:0,h:3.18,yaw:0,pitch:4},{f:397,x:-.52,y:.46,z:0,h:3.12,yaw:-3,pitch:3},{f:425,x:-.40,y:.55,z:0,h:2.78,yaw:-4,pitch:2}],
  cast:{
    capcom:{p:mc(0),sit:1,expr:[[335,'neutral'],[370,'worried'],[397,'surprised'],[415,'worried']],yaw:[14,[366,374,-34],[394,401,-40]],gaze:[[.2,.8,.5],[366,372,SCREEN]],L:path([-.20,.73,.30],[372,384,[-.30,1.12,.2]]),R:[.22,.72,.30],hR:[[335,'open']],hL:[[335,'relaxed'],[380,'grip']],react:[[397,'shock',.6]]},
    fc1:{p:mc(-1.15),sit:1,expr:[[335,'tired'],[397,'surprised']],yaw:[14,[393,400,-25]],gaze:[[-1.1,.8,.4],[393,399,SCREEN]],L:[-1.35,.72,.3],R:[-.95,.72,.3],react:[[397,'shock',.6]]},
    fc2:{p:mc(1.15),sit:1,expr:[[335,'neutral'],[385,'worried']],yaw:[-14,[381,390,-35]],gaze:[[1.2,.8,.4],[381,388,[0,1.2,0]]],L:path([.95,.72,.3],[340,356,[1.0,.72,.3]]),R:[1.35,.72,.3],react:[[385,'look',.5]]},
    fc3:{p:[.58,0,-1.20],stand:1,expr:[[335,'happy'],[397,'surprised']],yaw:[8,[393,400,-22]],gaze:[[.83,1.0,-1.0],[393,399,SCREEN]],L:[.38,.62,-1.18],R:path([.84,.68,-1.13],[374,396,[.80,.82,-1.13]]),react:[[397,'shock',.7]]}},
  props:()=>hold(props.mug,'fc3','R',{at:[.0,-.045,.03],scale:1.15})};

S.S05={env:'mission-control',exp:0.48,dim:.55,cam:[{f:425,x:.03,y:.94,z:0,h:1.52,yaw:-3,pitch:2},{f:462,x:0,y:1.03,z:0,h:1.22,yaw:2,pitch:0},{f:483,x:0,y:1.05,z:0,h:1.16,yaw:3,pitch:-1}],
  cast:{capcom:{p:mc(0),sit:1,expr:[[425,'worried'],[440,'surprised'],[460,'worried']],yaw:[-28,[456,465,-16]],gaze:[SCREEN,[456,464,[-.6,3.4,.6]]],L:path([-.31,1.13,.2],[425,434,[-.29,1.15,.2]]),R:[.24,.73,.32],hL:[[425,'grip']],hR:[[425,'open']],leanTo:path(0,[425,440,.03],[455,468,-.02]),react:[[440,'shock',.7]]},
    fc2:{p:mc(1.15),sit:1,expr:[[425,'worried']],yaw:[-30],gaze:[[0,1.2,0]],L:[.97,.72,.3],R:[1.35,.72,.3]},fc3:{p:[.58,0,-1.20],stand:1,expr:[[425,'surprised']],yaw:[-22],gaze:[SCREEN],L:[.38,.62,-1.18],R:[.80,.82,-1.13]}},
  props:()=>hold(props.mug,'fc3','R',{at:[0,-.045,.03],scale:1.15})};

S.S06={env:'capsule',exp:0.4,red:.55,dim:.7,cam:[{f:483,x:-.54,y:.94,z:.3,h:1.62,yaw:4,pitch:-2},{f:525,x:-.40,y:.97,z:.3,h:1.50,yaw:-4,pitch:-1},{f:549,x:-.36,y:.98,z:.3,h:1.45,yaw:-7,pitch:-1}],
  cast:{pilot:{p:P0,sit:1,expr:[[483,'neutral'],[491,'smug'],[525,'smirk']],yaw:[-14,[487,497,30],[522,531,40]],gaze:[[-.8,1.0,.5],[487,495,[-.05,.8,.3]],[522,528,FACE.cmdr]],
      L:[-.80,.62,.36],R:path([-.40,.64,.36],[486,491,[-.42,.60,.36]],[491,511,WALL],[513,518,[-.07,.835,.25]],[518,525,WALL]),hR:[[483,'open'],[511,'fist']],leanTo:path(0,[487,511,-.05]),react:[[491,'reach',.5]]}}};

S.S07={env:'capsule',exp:0.8,red:.15,cam:[{f:549,x:-.07,y:.87,z:.26,h:.78,yaw:-7,pitch:-2},{f:612,x:-.05,y:.85,z:.26,h:.62,yaw:-12,pitch:-2},{f:638,x:-.10,y:.88,z:.28,h:.74,yaw:-9,pitch:-1},{f:666,x:-.42,y:.95,z:.3,h:1.56,yaw:-3,pitch:-1},{f:694,x:0,y:.50,z:.3,h:3.0,yaw:0,pitch:-1},{f:718,x:.52,y:.96,z:.3,h:1.60,yaw:3,pitch:-1},{f:774,x:.57,y:.99,z:.3,h:1.34,yaw:6,pitch:0}],
  cast:{
    pilot:{p:P0,sit:1,expr:[[549,'smug'],[605,'proud'],[657,'happy']],yaw:[35,[696,704,40]],gaze:[[-.03,.82,.3],[648,660,[-.22,1.0,.3]],[697,704,FACE.cmdr]],
      L:[-.80,.62,.36],R:path(WALL,[598,602,[-.03,.805,.23]],[604,618,[-.165,.90,.27]],[632,642,[-.13,.86,.27]],[644,668,[-.27,.98,.36]],[700,720,[-.30,.90,.36]]),
      hR:[[549,'fist'],[605,'open'],[640,'grip']],frontR:f=>.17*(1-smooth((f-640)/16)),react:[[605,'excitement',.5]]},
    cmdr:{p:C0,sit:1,expr:[[549,'neutral'],[685,'smirk'],[712,'proud'],[751,'smug']],yaw:[24,[680,690,22],[709,717,-24],[748,757,-34]],gaze:[[1.2,1.5,-1],[680,688,[.80,.55,.4]],[709,716,[.43,.80,.4]],[748,755,FACE.pilot]],
      R:path([.82,.62,.36],[680,690,[.84,.55,.36]],[728,750,[.70,.79,.42]]),L:path([.42,.62,.36],[684,696,[.70,.60,.38]],[698,714,[.43,.80,.42]]),hL:[[549,'relaxed'],[694,'grip']],hR:[[549,'relaxed'],[740,'thumb']],wristR:f=>f>=736?Math.PI:undefined,react:[[712,'excitement',.5]]}},
  props:f=>{
    const s=.16+.44*smooth((f-603)/14);
    // hidden inside the closed fist until it opens on "bells"
    if(f<642){free(props.bells,[lerp(-.09,-.03,smooth((f-603)/12)),.845,.262],[0,0,.10*smooth((f-603)/14)],s);props.bells.visible=f>=604;}
    else hold(props.bells,'pilot','R',{at:[.10,-.01,.03],rot:-.22+.18*Math.exp(-(f-642)/14)*Math.cos((f-642)*.5),scale:.62});
    free(props.floss,[-.0,.81,.217]);
    floss.forEach((n,i)=>{const a=623+i*10,u=Math.max(0,f-a),d=i%2?1:-1;n.position.set(d*u*.0042,u*.0030-(i%2)*u*.0018,u*.0030);n.rotation.set(u*.012,0,d*u*.026);n.visible=u<75;});
    if(f>=694)hold(props.harmonica,'cmdr','L',{at:[0,.035,.036],rot:.10,tilt:.25,scale:1.0});
  }};

S.S08={env:'capsule',exp:0.62,red:1,cam:[{f:774,x:0,y:0.33,z:.3,h:3.55,yaw:9,pitch:-7},{f:851,x:-.02,y:0.4,z:.3,h:3.34,yaw:-4,pitch:-4}],
  cast:{
    pilot:{p:P0,sit:1,expr:[[774,'smirk'],[788,'worried'],[822,'surprised'],[843,'smirk']],yaw:[30,[784,791,-26],[839,846,30]],gaze:[FACE.cmdr,[784,790,WIN],[839,845,FACE.cmdr]],
      L:path([-.86,.70,.36],[774,790,[-.80,.96,.38]]),R:path([-.36,.64,.36],[822,834,[-.38,.60,.36]]),hL:[[774,'grip']],hR:[[774,'fist']],react:[[788,'fear',.6],[822,'shock',.7]]},
    cmdr:{p:C0,sit:1,expr:[[774,'smug'],[822,'happy']],yaw:[-35],gaze:[FACE.pilot],L:path([.42,.62,.36],[800,818,[.455,1.03,.40]]),R:lap(CX,1),bendL:-1,frontL:[806,851],nodAt:822,react:[[822,'excitement',.5]]}},
  props:()=>{hold(props.mic,'pilot','L',{rot:-.55,scale:1.08});}};

const V9=.021,form=f=>14+(f-893)*V9,sleighAt=f=>[form(f)-6.9,-.35,0];
const T9=(f,dx,y,z=0)=>({x:form(f)+dx,y,z});
S.S09={env:'orbit',exp:0.68,bg:'#1b2f63',story:1,ship:()=>[0,0,0],
  cam:[{f:851,x:-.12,y:-.18,z:1,h:1.50,yaw:4,pitch:0},{f:878,x:-.08,y:-.14,z:1,h:1.38,yaw:9,pitch:0},{f:893,...T9(893,-1.45,.10),h:6.6,yaw:50,pitch:16},{f:910,...T9(910,-1.75,.0),h:7.7,yaw:56,pitch:17},{f:928,...T9(928,-2.2,.0),h:7.4,yaw:54,pitch:16},{f:950,...T9(950,-6.7,.55),h:3.3,yaw:42,pitch:9},{f:972,...T9(972,-7.05,.72),h:2.30,yaw:34,pitch:6},{f:1001,...T9(1001,-7.1,.80),h:1.94,yaw:29,pitch:5}],
  cast:{cmdr:{inShip:1,until:893,expr:[[851,'smug'],[880,'proud']],yaw:[-14,[876,884,25]],gaze:[[-.5,-.4,3],[876,882,[4,.8,3]]]},
    santa:{inSleigh:1,expr:[[851,'neutral'],[970,'happy'],[989,'wink']],yaw:[34,[962,972,10]],gaze:f=>[form(f)+3,1.2,0],camGaze:966,L:f=>{const s=sleighAt(f);return path([s[0]-.12,s[1]+.80,s[2]+.16],[968,980,[s[0]-.16,s[1]+.78,s[2]+.16]])(f);},
      R:f=>{const s=sleighAt(f);return path([s[0]+.06,s[1]+.80,s[2]-.02],[964,980,[s[0]+.07,s[1]+1.05,s[2]-.10]])(f);},hL:[[851,'grip']],hR:[[851,'grip'],[972,'thumb']],wristR:f=>f>=970?Math.PI:undefined,react:[[970,'excitement',.6]]}}};

const FCX=f=>-.80+(f-1142)*1.6/41;
S.S10={env:'crew-quarters',exp:0.62,cam:[{f:1001,x:0,y:.56,z:-.35,h:3.62,yaw:2,pitch:9},{f:1040,x:0,y:0.31,z:-.35,h:3.55,yaw:1.5,pitch:12},{f:1091,x:0,y:0.36,z:-.35,h:3.44,yaw:-2,pitch:12},{f:1142,x:0,y:0.33,z:-.35,h:3.56,yaw:-1,pitch:13},{f:1168,x:0,y:0.34,z:-.35,h:3.46,yaw:1,pitch:13},{f:1210,x:0,y:0.38,z:-.35,h:3.39,yaw:2,pitch:11}],
  cast:{
    cmdr:{p:[-.58,0,-.35],stand:1,expr:[[1001,'smug'],[1022,'proud'],[1091,'happy'],[1142,'surprised'],[1183,'smirk']],yaw:[26,[1018,1026,30],[1086,1094,34],[1138,1145,24],[1179,1187,32]],
      gaze:[[-.1,.9,.2],[1018,1025,[.62,1.1,-.35]],[1087,1093,[.4,.95,-.2]],[1138,1143,[0,1.1,-2.9]],[1179,1185,[.62,1.1,-.35]]],
      R:f=>{const s=sketchAt(f).p;const a=[s[0]-.20,s[1]+.16,s[2]];return f<1046?a:path([-.18,.76,.4],[1046,1058,[-.42,.60,-.3]],[1080,1092,[-.40,.935,-.24]],[1134,1141,[-.33,.66,-.30]],[1141,1148,[-.58,.56,-.36]],[1184,1198,[-.44,.62,-.3]])(f);},
      L:path([-.84,.58,-.33],[1141,1148,[-.70,.56,-.36]],[1184,1198,[-.84,.58,-.33]]),hR:[[1001,'grip'],[1046,'relaxed'],[1082,'grip']],behind:[1141,1188],frontR:[1086,1136],leanTo:path(0,[1142,1147,.025],[1183,1196,-.02]),react:[[1022,'excitement',.4],[1142,'shock',.8]]},
    pilot:{p:seatStyxActor({x:.58,z:-.59,seatY:.47},{clearance:.24}),sit:1,expr:[[1001,'neutral'],[1040,'happy'],[1142,'worried'],[1183,'happy']],yaw:[-25,[1138,1145,-22],[1179,1187,-30]],
      gaze:[[0,.8,.3],[1037,1043,[-.64,1.16,-.35]],[1138,1143,[0,1.1,-2.9]],[1179,1185,[-.64,1.16,-.35]]],
      L:f=>{const b=path([.42,.66,-.28],[1078,1092,[.36,.95,-.2]],[1134,1141,[.33,.66,-.30]],[1141,1148,[.57,.60,-.36]],[1186,1200,[.40,.72,-.25]])(f);return f>1091&&f<1134?[b[0],b[1]+.055*ringing(f,1091),b[2]]:b;},
      R:path([.82,.66,-.28],[1141,1148,[.68,.60,-.36]],[1186,1200,[.82,.66,-.28]]),hL:[[1001,'relaxed'],[1080,'grip']],behind:[1141,1188],leanTo:path(0,[1142,1147,-.025],[1183,1196,.02]),react:[[1040,'excitement',.5],[1142,'fear',.8]]},
    fc1:{walk:1,from:1128,until:1192,expr:[[1001,'neutral']]}},
  props:f=>{
    const s=sketchAt(f);free(props.sketch,s.p,s.r,1.08);
    if(f>=1082&&!(f>=1146&&f<1188))hold(props.harmonica,'cmdr','R',{at:[.0,.035,.036],rot:.05,scale:1.15});
    if(f>=1080&&!(f>=1146&&f<1188))hold(props.bells,'pilot','L',{at:[-.06,-.03,.03],rot:.12+.22*ringing(f,1091),scale:.95});
  }};
function sketchAt(f){
  const p=path([-.12,.655,.36],[1022,1042,[.0,.586,.43]])(f),up=path(-.10,[1022,1042,-.30],[1126,1140,-1.50])(f);
  return {p,r:[up,path(.12,[1022,1042,0])(f),0]};
}

S.S11={env:'capsule',exp:1.0,red:.2,blue:1,cam:[{f:1210,x:0,y:0.31,z:.3,h:3.59,yaw:-6,pitch:-3},{f:1250,x:0,y:0.4,z:.3,h:3.34,yaw:-1,pitch:-2},{f:1316,x:0,y:0.4,z:.3,h:3.34,yaw:9,pitch:0}],
  cast:{
    pilot:{p:P0,sit:1,expr:[[1210,'smirk'],[1244,'happy'],[1290,'proud']],yaw:[30,[1240,1247,-18],[1286,1294,-28]],gaze:[FACE.cmdr,[1240,1246,[-.76,.80,.4]],[1286,1292,WIN]],
      L:f=>{const b=path([-.78,.68,.38],[1222,1242,[-.76,.79,.40]])(f);return f>=1244?[b[0],b[1]+.06*ringing(f,1244),b[2]]:b;},R:path([-.40,.64,.36],[1214,1236,[-.20,.98,.40]]),hL:[[1210,'grip']],hR:[[1210,'grip']],react:[[1244,'excitement',.6]]},
    cmdr:{p:C0,sit:1,expr:[[1210,'smug'],[1244,'closed'],[1300,'happy']],yaw:[-25],gaze:[[-.15,1.05,.4],[1296,1302,FACE.pilot]],
      L:path([.42,.66,.36],[1222,1242,[.395,1.045,.40]],[1296,1308,[.38,.86,.40]]),R:path([.82,.62,.36],[1226,1242,[.76,.99,.40]],[1296,1308,[.84,.72,.38]]),hL:[[1210,'grip']],hR:[[1210,'relaxed'],[1240,'grip']],frontL:[1232,1300],
      leanTo:f=>f>1244&&f<1300?.02*ringing(f,1244):0,react:[[1300,'excitement',.5]]}},
  props:f=>{hold(props.bells,'pilot','L',{at:[.05,-.03,.05],rot:.10+.24*ringing(f,1244),scale:.85});hold(props.mic,'pilot','R',{rot:-.75,scale:1.05});
    hold(props.harmonica,'cmdr','L',{at:[.075,.03,.036],rot:.03,scale:1.25});
    free(props.checklist,drift([-.36,1.62,.10],[.16,.022,.02],1210)(f),[.15,.25,(f-1210)*.0045],.85);}};

S.S12={env:'mission-control',exp:0.95,dim:-1,cam:[{f:1316,x:0,y:.90,z:0,h:1.62,yaw:3,pitch:1},{f:1340,x:.10,y:.84,z:0,h:1.80,yaw:4,pitch:2},{f:1379,x:.50,y:.48,z:0,h:3.05,yaw:6,pitch:3}],
  cast:{
    capcom:{p:mc(0),sit:1,talk:1,expr:[[1316,'surprised'],[1322,'happy'],[1345,'smirk']],yaw:[-24,[1319,1326,18],[1342,1350,-28]],gaze:[SCREEN,[1319,1325,[.30,.9,.5]],[1342,1349,[.58,1.1,-1.2]]],L:path([-.29,1.15,.2],[1340,1356,[-.22,.73,.3]]),R:path([.24,.73,.32],[1318,1328,[.36,.98,.30]],[1338,1350,[.24,.73,.32]]),hL:[[1316,'grip'],[1346,'open']],hR:[[1316,'open']],leanTo:path(.02,[1318,1334,-.05]),react:[[1322,'excitement',.6]]},
    fc1:{p:mc(-1.15),sit:1,expr:[[1316,'surprised'],[1335,'happy']],yaw:[-25,[1330,1338,26]],gaze:[SCREEN,[1331,1337,[0,1.15,0]]],L:[-1.35,.72,.3],R:path([-.95,.72,.3],[1335,1350,[-.97,.70,.3]]),leanTo:path(0,[1335,1350,.04])},
    fc2:{p:mc(1.15),sit:1,expr:[[1316,'worried'],[1340,'happy']],yaw:[-28],gaze:[SCREEN],L:[.95,.72,.3],R:[1.35,.72,.3],leanTo:path(0,[1340,1354,-.04])},
    fc3:{p:[.58,0,-1.20],stand:1,expr:[[1316,'tired'],[1350,'happy']],yaw:[12,[1346,1354,-26]],gaze:[[.83,1.0,-1.0],[1346,1352,[0,1.15,0]]],L:[.38,.62,-1.18],R:path([.80,.82,-1.13],[1322,1334,[.68,.95,-1.10]],[1344,1356,[.83,.76,-1.13]])}},
  props:()=>hold(props.mug,'fc3','R',{at:[0,-.045,.03],scale:1.15})};

S.S13={env:'capsule',exp:0.55,red:f=>smooth((f-1466)/14),cam:[{f:1379,x:.36,y:.88,z:.32,h:1.86,yaw:9,pitch:-2},{f:1428,x:-.26,y:.93,z:.3,h:1.72,yaw:4,pitch:-3},{f:1474,x:-.68,y:.93,z:.3,h:1.66,yaw:3,pitch:-5},{f:1492,x:-.75,y:.90,z:.3,h:1.742,yaw:3,pitch:-5},{f:1506,x:-.75,y:.90,z:.3,h:1.74,yaw:3,pitch:-5,rest:1}],
  cast:{
    pilot:{p:P0,sit:1,expr:[[1379,'proud'],[1438,'smirk'],[1475,'surprised']],yaw:[30,[1434,1441,40],[1470,1479,-35]],gaze:[[-.1,1.05,.4],[1434,1440,FACE.cmdr],[1470,1477,WIN]],
      L:path([-.84,.62,.36],[1470,1476,[-.84,.58,.36]],[1476,1498,[-1.02,1.12,.32]]),R:path([-.36,.74,.38],[1412,1432,f=>bells13(1432).map((v,i)=>i===1?v+.0:v)],[1438,1456,WALL],[1462,1470,[-.34,.66,.36]],[1472,1496,[-.46,.95,.36]]),
      hR:[[1379,'open'],[1430,'grip'],[1452,'fist'],[1468,'grip']],hL:[[1379,'relaxed'],[1478,'point']],react:[[1475,'shock',.7]]},
    cmdr:{p:C0,sit:1,expr:[[1379,'happy'],[1475,'smug']],yaw:[-26],gaze:[[.2,1.2,.4],[1470,1478,FACE.pilot]],L:lap(CX,-1),R:lap(CX,1)}},
  props:f=>{
    if(f<1432)free(props.bells,bells13(f),[0,0,.25-(f-1379)*.006],.95);
    else if(f<1452)hold(props.bells,'pilot','R',{at:[.05,-.02,.03],rot:-.07,scale:lerp(.95,.16,smooth((f-1438)/14))});
    free(props.harmonica,drift([.20,1.30,.42],[.10,.055,.0],1379)(f),[.35,(f-1379)*.006,.30+(f-1379)*.008],1.5);
    if(f>=1468)hold(props.mic,'pilot','R',{rot:.50,at:[-.005,0],scale:1.05});
  }};
function bells13(f){return drift([.02,1.02,.40],[-.115,-.035,0],1379)(f);}

const RANGES=plan.shots.map(s=>({...s,def:S[s.id]}));
for(const s of RANGES)if(!s.def)throw new Error('Shot '+s.id+' is not staged');

// ---------------------------------------------------------------- per-world light rigs (sun = face key)
const RIG={
  capsule:{env:envNight,envI:.55,sunPos:[-1.6,3.0,5.2],sunC:'#ffe9cc',sun:2.2,sky:.55,amb:.42,rim:.55,skyC:'#b9c9dd',gr:'#4a3a34',bg:'#07090d'},
  'mission-control':{env:envRoom,envI:.35,sunPos:[-2.2,3.4,5.0],sunC:'#ffe6c4',sun:1.7,sky:.45,amb:.35,rim:.5,skyC:'#b8d6d0',gr:'#39423f',bg:'#0a1110'},
  'crew-quarters':{env:envRoom,envI:.7,sunPos:[-2.6,4.2,4.4],sunC:'#fff0d4',sun:3.0,sky:.95,amb:.55,rim:.8,skyC:'#e4efff',gr:'#a58a66',bg:'#dfe9f2'},
  orbit:{env:envNight,envI:.6,sunPos:[4.5,4.0,7.0],sunC:'#fff4e4',sun:2.6,sky:.30,amb:.22,rim:1.0,skyC:'#8fb4ff',gr:'#1c2c55',bg:'#03050c'},
};
const post=makeEpisodePost(renderer,scene,camera,{vignette:false,litCharacters:true,bloom:0.05});
let pending=false;
scene.onBeforeRender=()=>{
  if(!pending)return;pending=false;
  for(const e of Object.values(cast))solveActor(e,camera);
  scene.updateMatrixWorld(true);
};

const keyed=(spec,f)=>typeof spec==='function'?spec(f):path(...spec)(f);
function poseActor(id,d,f,shot,def){
  const e=cast[id],st=e.actor.state,now=e.now={};
  if(d.until&&f>=d.until||d.from&&f<d.from){e.actor.object.visible=false;e.now=null;return;}
  e.actor.object.visible=true;
  st.expr=mood(step(d.expr)(f));
  st.talk=Boolean(d.talk&&talking(f));
  st.sit=Boolean(d.sit||d.inShip||d.inSleigh);st.act='idle';st.view='front';st.dir=1;st.pace=1.45;delete st.staging;st.hands={left:'relaxed',right:'relaxed'};
  if(d.walk){
    // distance-matched walk: 0.613 m of ground per cycle at the side-view stride
    const v=1.6/41*30;st.act='walk';st.view='side';st.pace=v/.613;st.p=[FCX(f),0,-2.9];st.turn=undefined;st.look=0;st.gaze=undefined;
    st.staging={floorY:0,radius:.2,obstacles:[]};now.turnDeg=0;return;
  }
  if(d.inShip){const s=def.ship(f);st.p=[s[0]-.12,s[1]+.02-1.18,s[2]+.90];now.hideLegs=true;}
  else if(d.inSleigh){const s=sleighAt(f);st.p=[s[0]-.34,s[1]+.06,s[2]];}
  else st.p=d.p;
  if(d.stand)st.staging={floorY:0,radius:.15,obstacles:def.env==='mission-control'?ROOM_OBS:[{minX:-.69,maxX:.65,minZ:.03,maxZ:.61}]};
  const yaw=keyed(d.yaw,f);
  st.turn=clamp(Math.sin(yaw*Math.PI/180)*1.2,-.8,.8);now.turnDeg=yaw;
  let g=keyed(d.gaze,f);if(d.camGaze&&f>=d.camGaze)g=null;
  const dx=camera.position.x-st.p[0],dz=camera.position.z-st.p[2],a=Math.atan2(dx,dz);
  if(g){const gx=(g[0]-st.p[0])*Math.cos(a)-(g[2]-st.p[2])*Math.sin(a);st.look=clamp(gx/.6,-1,1)*.95;st.gaze=g;now.lookY=clamp((g[1]-(st.p[1]+1.16))/.9,-1,.8);}
  else{st.look=0;st.gaze='cam';}
  const hx=st.p[0],hy=st.p[1],hz=st.p[2];
  now.L=d.L?(typeof d.L==='function'?d.L(f):d.L):[hx-.15,hy+.62,hz+.02];
  now.R=d.R?(typeof d.R==='function'?d.R(f):d.R):[hx+.15,hy+.62,hz+.02];
  st.hands={left:d.hL?step(d.hL)(f):'relaxed',right:d.hR?step(d.hR)(f):'relaxed'};
  if(d.behind&&f>=d.behind[0]&&f<d.behind[1])now.behindL=now.behindR=true;
  const front=v=>!v?0:typeof v==='function'?v(f):f>=v[0]&&f<v[1]?.09:0;now.frontL=front(d.frontL);now.frontR=front(d.frontR);
  now.bendL=d.bendL;now.bendR=d.bendR;now.wristL=d.wristL?.(f);now.wristR=d.wristR?.(f);
  now.leanTo=d.leanTo?d.leanTo(f):0;now.dirSign=yaw<0?1:-1;
  for(const [at,preset,intensity] of d.react??[]){
    const total=1506,[,,,r]=reactionBeats({start:at-5,at:at-1,end:Math.min(at+26,total),reaction:preset},total);
    const perf=samplePerformance({preset,start:at-5,contact:r.contact,end:r.end,intensity},f);
    if(perf)now.perf=perf;
  }
}

window.DUR=plan.duration;
window.frame=seconds=>{
  const f=Math.min(Math.round(seconds*plan.fps),Math.round(plan.duration*plan.fps)-1);
  const shot=RANGES.find(s=>f>=s.start&&f<s.end),def=shot.def,rig=RIG[def.env];
  const val=(v,d=0)=>v===undefined?d:typeof v==='function'?v(f):v;
  for(const [id,g] of Object.entries(worlds))g.visible=id===def.env;
  for(const e of Object.values(cast)){e.actor.object.visible=false;e.now=null;e.held=[...e.worn];}
  for(const p of [...['mic','bells','harmonica','floss','checklist','mug','sketch','capsule-ext','sleigh'].map(k=>props[k]),...pods,...deskMics])p.visible=false;
  placeCamera(camera,cameraAt(def.cam,f));

  const red=val(def.red),dim=val(def.dim),wm=val(def.warm,1);
  scene.environment=rig.env;scene.environmentIntensity=rig.envI*(dim>0?1-.6*dim:1);
  scene.background=new THREE.Color(def.bg??rig.bg);
  const aim=cameraAt(def.cam,f);
  sun.color.set(rig.sunC);sun.intensity=rig.sun*(dim>0?1-.55*dim:dim<0?1.35:1);
  sun.target.position.set(aim.x,.9,aim.z);sun.position.set(aim.x+rig.sunPos[0],rig.sunPos[1],aim.z+rig.sunPos[2]);
  sky.color.set(rig.skyC);sky.groundColor.set(rig.gr);sky.intensity=rig.sky*(dim>0?1-.6*dim:dim<0?1.9:1);
  ambient.intensity=rig.amb*(dim>0?1-.5*dim:dim<0?1.6:1);rim.intensity=rig.rim;
  glow.intensity=warm.intensity=cool.intensity=0;
  if(def.env==='capsule'){
    glow.color.set('#ff3a22');glow.position.set(-1.15,1.6,.15);glow.intensity=5.2*red;
    warm.color.set('#ffbf78');warm.position.set(.05,2.1,1.1);warm.intensity=(1.6+3.0*(1-red))*wm;
    cool.color.set('#6fb2ff');cool.position.set(1.0,1.7,-.4);cool.intensity=1.5+2.5*val(def.blue);
    for(const w of windows){w.red.material.opacity=red;w.blue.material.opacity=.35+.65*val(def.blue);}
    const pulse=1+.06*Math.sin(f*.09);windows.forEach(w=>w.red.scale.setScalar(pulse));
  }else if(def.env==='mission-control'){
    cool.color.set('#6fe0b4');cool.position.set(-1.6,1.9,2.0);cool.intensity=dim>0?5.5:2.5;
    warm.color.set('#ffb765');warm.position.set(-.62,1.45,.75);warm.intensity=dim>0?2.2:2.8;
    mapMat.color.setScalar(dim>0?.95:1.1);const k=.8+.25*Math.sin(f*.21);blip.scale.setScalar(k);
    deskMics[0].visible=true;deskMics[0].position.set(-.16,.755,.62);deskMics[0].rotation.set(-.25,0,-.12);deskMics[0].scale.setScalar(1.15);
  }else if(def.env==='crew-quarters'){
    warm.color.set('#fff0cc');warm.position.set(-1.2,1.9,-1.0);warm.intensity=4.5;
    cool.color.set('#ffe6bf');cool.position.set(.2,2.4,-2.9);cool.intensity=4;
  }else{
    const s=def.ship(f),st=Boolean(def.story);
    story.visible=st;stars.material.opacity=st?.55:1;earth.visible=air.visible=true;
    props['capsule-ext'].visible=!st||f<893;props['capsule-ext'].position.fromArray(s);props['capsule-ext'].rotation.set(0,0,0);
    warm.color.set('#ffe0b8');warm.position.set(s[0]+.25,s[1]+.35,s[2]+2.2);warm.intensity=1.6;
    light.visible=core.visible=!st;
    if(!st){
      glow.color.set('#ff3a22');glow.position.set(s[0]+1.1,s[1]+.8,s[2]+2.4);glow.intensity=3;
      const [nx,ny]=path([.70,-.26],[118,182,[.60,-.16]],[182,210,[.46,-.24]],[210,238,[.40,-.26]])(f);
      const p=new THREE.Vector3(nx,ny,.5).unproject(camera).sub(camera.position).normalize().multiplyScalar(22).add(camera.position).toArray();
      const fl=f<207?1:1+2.4*Math.exp(-(f-209)*(f-209)/18)+.9*smooth((f-207)/5);
      for(const [m,k] of [[light,2.6],[core,.75]]){m.position.fromArray(p);m.quaternion.copy(camera.quaternion);m.scale.setScalar(k*fl);}
      sun.intensity=1.9;
    }else{
      moon.position.set(form(f)+-13,8.2,-26);moon.rotation.y=.6;halo.position.set(form(f)-13,8.2,-27);halo.quaternion.copy(camera.quaternion);
      const drv=form(f);clouds.forEach((c,i)=>c.position.x=-3+i*2.35+(f-851)*.004);
      pods.forEach((p,i)=>{const r=Math.floor(i/2),z=(i%2?-1:1)*.62;p.visible=f>=880;p.position.set(drv-r*1.42,.42-r*.10,z);p.rotation.set(0,0,.07);p.scale.setScalar(1.12);});
      nose.visible=f>=880;nose.position.set(drv+.66,.46,.62);nose.quaternion.copy(camera.quaternion);
      const q=sleighAt(f);props.sleigh.visible=f>=880;props.sleigh.position.fromArray(q);
      warm.position.set(q[0]+1.3,q[1]+1.6,q[2]+1.6);warm.intensity=f>=893?5:1.6;
      sun.intensity=2.9;sky.intensity=1.0;ambient.intensity=.55;
    }
  }
  if(def.env!=='orbit')story.visible=false;
  for(const [id,d] of Object.entries(def.cast))poseActor(id,d,f,shot,def);
  def.props?.(f);
  renderer.toneMappingExposure=val(def.exp,1);
  pending=true;
  post.render(seconds);
  return renderer.domElement.toDataURL('image/jpeg',.94);
};

// ---------------------------------------------------------------- framing audit (used by audit.cjs, never while rendering)
window.audit=f=>{
  window.frame(f/plan.fps);
  const shot=RANGES.find(s=>f>=s.start&&f<s.end),ray=new THREE.Raycaster();ray.layers.enableAll();
  const solids=[];worlds[shot.def.env].traverseVisible(o=>{if(o.isMesh&&o.visible&&o.layers.mask===1)solids.push(o);});
  for(const p of [props['capsule-ext'],props.sleigh,props.checklist,props.sketch,...pods])if(p.visible)p.traverse(o=>o.isMesh&&solids.push(o));
  const out=[];
  for(const [id,e] of Object.entries(cast)){
    if(!e.actor.object.visible||!e.now)continue;
    const row={f,shot:shot.id,char:id,expr:e.actor.state.expr,talk:Boolean(e.actor.state.talk),facing:Math.round(e.now.turnDeg??0),head:e.actor.getAnchor('head').toArray(),cam:camera.matrixWorld.toArray(),fov:camera.fov,points:{}};
    const head=e.actor.getAnchor('head'),chest=head.clone().add(new THREE.Vector3(0,-.38,0)),feet=e.actor.getAnchor('leftFoot');
    for(const [n,p] of [['head',head],['chest',chest],['feet',feet]]){
      const q=p.clone().project(camera),dir=p.clone().sub(camera.position),len=dir.length();
      ray.set(camera.position,dir.normalize());ray.far=len-.03;ray.near=.05;
      const hit=ray.intersectObjects(solids,false)[0];
      let named=hit?.object;while(named&&!named.name)named=named.parent;
      row.points[n]={x:+((q.x+1)/2).toFixed(3),y:+((1-q.y)/2).toFixed(3),hit:hit?named?.name||'mesh':null};
    }
    const top=head.clone().add(new THREE.Vector3(0,.258,0)).project(camera);row.headroom=+((1-top.y)/2).toFixed(3);
    for(const [n,s] of [['L','leftHand'],['R','rightHand']]){const q=e.actor.getAnchor(s).project(camera);row.points[n]={x:+((q.x+1)/2).toFixed(3),y:+((1-q.y)/2).toFixed(3)};}
    out.push(row);
  }
  return out;
};
window.ready=true;
