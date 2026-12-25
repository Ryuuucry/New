// Episode helpers: keyframes, deterministic arm IK on the Styx cards, prop placement and camera framing.
import * as THREE from 'three';
import {applyStyxHands,styxExpression} from '/styx/styx-motion.mjs';

export const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x));
export const lerp=(a,b,t)=>a+(b-a)*t;
export const smooth=t=>{t=clamp(t);return t*t*(3-2*t);};
// ease with weight: slow start, a few percent past the target, then settle
const weight=t=>t<=0?0:t>=1?1:smooth(t)+.07*Math.sin(Math.PI*t)*t;
const mix=(a,b,t)=>Array.isArray(a)?a.map((v,i)=>lerp(v,b[i],t)):lerp(a,b,t);

/** path(first,[f0,f1,value],...): holds, then travels to each value between f0 and f1 */
export const path=(first,...moves)=>f=>{
  let v=first;
  for(const [a,b,to] of moves){ if(f<a)break; v=mix(v,typeof to==='function'?to(f):to,weight((f-a)/(b-a))); }
  return v;
};
/** steady linear drift for free props: no easing and no bob */
export const drift=(a,va,f0)=>f=>a.map((x,i)=>x+va[i]*(f-f0)/30);
export const step=rows=>f=>{let v=rows[0][1];for(const [a,x] of rows)if(f>=a)v=x;return v;};

// Moods go through styxExpression(); its key for the surprised preset is 'shocked'.
export function mood(name){
  const out=styxExpression(name==='surprised'?'shocked':name);
  if(out!==name)throw new Error(`Mood ${name} resolved to ${out}`);
  return out;
}

/** Camera from subject framing: h = visible height in metres at the target distance */
export function placeCamera(camera,k){
  const {x,y,z,h,yaw=0,pitch=0,fov=30,roll=0}=k;
  const d=h/2/Math.tan(fov*Math.PI/360),a=yaw*Math.PI/180,p=pitch*Math.PI/180;
  camera.fov=fov;
  camera.position.set(x+d*Math.sin(a)*Math.cos(p),y+d*Math.sin(p),z+d*Math.cos(a)*Math.cos(p));
  camera.up.set(0,1,0);camera.lookAt(x,y,z);if(roll)camera.rotateZ(roll*Math.PI/180);
  camera.updateProjectionMatrix();camera.updateMatrixWorld(true);
}
/** Hermite through camera keys; keeps moving across keys, rests only at keys marked rest */
export function cameraAt(keys,f){
  const fields=['x','y','z','h','yaw','pitch'];
  if(keys.length===1||f<=keys[0].f)return keys[0];
  if(f>=keys.at(-1).f)return keys.at(-1);
  let i=0;while(f>=keys[i+1].f)i++;
  const a=keys[i],b=keys[i+1],T=b.f-a.f,t=(f-a.f)/T,out={};
  for(const n of fields){
    const v=k=>k[n]??0,slope=j=>{
      const k=keys[j];if(k.rest)return 0;
      const p=keys[j-1],q=keys[j+1];
      const s0=p?(v(k)-v(p))/(k.f-p.f):null,s1=q?(v(q)-v(k))/(q.f-k.f):null;
      if(s0===null)return s1;if(s1===null)return s0;
      return s0*s1<=0?0:2*s0*s1/(s0+s1);
    };
    const m0=slope(i)*T,m1=slope(i+1)*T,t2=t*t,t3=t2*t;
    out[n]=(2*t3-3*t2+1)*v(a)+(t3-2*t2+t)*m0+(-2*t3+3*t2)*v(b)+(t3-t2)*m1;
  }
  return out;
}

const UA=.215,FA=.235;   // upper arm; forearm plus half the hand
const tmp=new THREE.Vector3(),cam=new THREE.Vector3();
function solveArm(torso,hand,target,camera,{bend,behind,front,wrist}){
  const fore=hand.parent,upper=fore.parent,side=upper.position.x<0?-1:1;
  // depth offsets start from the kit's own z every time, so frames render the same in any order
  const own=upper.userData;if(upper.position.z!==own.zSet)own.z0=upper.position.z;
  own.zSet=upper.position.z=behind?-.02:own.z0+(front||0);   // front: hand passes before the face card or wall
  // move the target along the camera ray onto the card plane, so hand and prop meet on screen
  const plane=upper.position.z;
  tmp.fromArray(target);torso.worldToLocal(tmp);
  cam.setFromMatrixPosition(camera.matrixWorld);torso.worldToLocal(cam);
  const k=Math.abs(tmp.z-cam.z)<1e-5?1:(plane-cam.z)/(tmp.z-cam.z);
  const x=cam.x+(tmp.x-cam.x)*k-upper.position.x,y=cam.y+(tmp.y-cam.y)*k-upper.position.y;
  const far=Math.hypot(x,y),st=clamp(far/(UA+FA)*1.01,1,1.16),A1=UA*st,A2=FA*st;
  const d=clamp(far,Math.abs(A1-A2)+.02,A1+A2-1e-3);
  const base=Math.atan2(x,-y),b=bend??side;
  const A=Math.acos(clamp((A1*A1+d*d-A2*A2)/(2*A1*d),-1,1)),B=Math.acos(clamp((A1*A1+A2*A2-d*d)/(2*A1*A2),-1,1));
  upper.rotation.z=base+b*A;fore.rotation.z=-b*(Math.PI-B);
  hand.rotation.z=wrist===undefined?0:wrist-(upper.rotation.z+fore.rotation.z);
  for(const [g,L] of [[upper,.215],[fore,.2]])for(const c of g.children)if(c!==fore&&c!==hand&&!c.userData.styxProp)c.scale.y=(c.userData.sy??=c.scale.y)*st;
  fore.position.y=-.215*st;hand.position.y=-.2*st;
}

/** Applied once per frame, after Styx builds its cards and before the first pass draws them. */
export function solveActor(entry,camera){
  const {actor,now}=entry,slot=actor.object;
  if(!slot.visible||!now)return;
  const head=slot.getObjectByName('head'),L=slot.getObjectByName('leftHand'),R=slot.getObjectByName('rightHand');
  if(!head||!L||!R)return;
  const neck=head.parent,torso=neck.parent,hip=torso.parent;
  for(const c of hip.children)if(c!==torso)c.visible=!now.hideLegs;
  if(now.perf){
    torso.rotation.z+=now.perf.lean*.10*(now.dirSign||1);
    hip.position.y+=now.perf.lift*.045;
    neck.rotation.z+=now.perf.gaze*.05*(now.dirSign||1);
  }
  if(now.leanTo)torso.rotation.z+=now.leanTo;
  const features=head.children.find(c=>!c.userData.styxProp&&c.children.length>=3);
  if(features&&now.lookY)features.position.y+=now.lookY*.03;
  if(now.nod)neck.rotation.z+=now.nod;
  slot.updateMatrixWorld(true);
  if(now.L)solveArm(torso,L,now.L,camera,{bend:now.bendL,behind:now.behindL,front:now.frontL,wrist:now.wristL});
  if(now.R)solveArm(torso,R,now.R,camera,{bend:now.bendR,behind:now.behindR,front:now.frontR,wrist:now.wristR});
  for(const h of entry.held){
    if(h.side==='head'){h.prop.position.fromArray(h.at??[0,0,.012]);h.prop.rotation.set(0,(now.turnDeg??0)*Math.PI/180*(h.follow??.45),0);h.prop.scale.setScalar(h.scale??1);continue;}
    const g=h.side==='L'?L:R,up=g.parent.parent;
    const total=torso.rotation.z+up.rotation.z+g.parent.rotation.z+g.rotation.z;
    const rel=(h.rot??0)-total,[ox,oy,oz=.03]=h.at??[0,0,.03];
    h.prop.position.set(ox*Math.cos(rel)-oy*Math.sin(rel),-.033+ox*Math.sin(rel)+oy*Math.cos(rel),oz);
    h.prop.rotation.set(h.tilt??0,h.spin??0,rel,'ZYX');h.prop.scale.setScalar(h.scale??1);
  }
  slot.updateMatrixWorld(true);
}
export {applyStyxHands};
