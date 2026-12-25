import * as THREE from 'three';
export const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)), lerp=(a,b,k)=>a+(b-a)*k;
export const ease=k=>{k=clamp(k);return k*k*(3-2*k);}, out=k=>1-Math.pow(1-clamp(k),3), inn=k=>Math.pow(clamp(k),2);
export const back=k=>{k=clamp(k);const c=1.7;return 1+(c+1)*Math.pow(k-1,3)+c*Math.pow(k-1,2);};
export const span=(t,a,b)=>clamp((t-a)/(b-a)), mix=(a,b,k)=>a.map((v,i)=>lerp(v,b[i],k));
export const hash=n=>{const x=Math.sin(n*127.1+311.7)*43758.5453;return x-Math.floor(x);};
const SK={T:.18,S:.18,FH:.035,SX:.135,SY:.375,UA:.215,FA:.2};
function ik(tx,ty,sx,sy,L1,L2,bend){const dx=tx-sx,dy=ty-sy,d=clamp(Math.hypot(dx,dy),Math.abs(L1-L2)+1e-3,L1+L2-1e-3),b=Math.atan2(dx,-dy);
  return [b+bend*Math.acos(clamp((L1*L1+d*d-L2*L2)/(2*L1*d),-1,1)),-bend*(Math.PI-Math.acos(clamp((L1*L1+L2*L2-d*d)/(2*L1*L2),-1,1)))];}
/** Arm targets are world points slid along the camera ray onto the card plane, so hand and prop meet on screen. */
export function poseHook(spec){
  return (p,{view,dir=1},c,cam)=>{
    p.blink=!!spec.blink&&p.blink;Object.assign(p,spec.pose||{});
    if(spec.legs){if(spec.legs.left)p.lL=spec.legs.left;if(spec.legs.right)p.lR=spec.legs.right;}
    if(view==='back')return;
    const S=spec.scale??1,sq=p.sq,drop=l=>SK.T*(1-l[3])*Math.cos(l[0])+SK.S*Math.cos(l[0]+l[1])+SK.FH,hipY=Math.max(drop(p.lL),drop(p.lR))+p.y,tr=-p.lean+p.tilt;
    const yaw=Math.atan2(cam.x-c.p[0],cam.z-c.p[2]),nx=Math.sin(yaw),nz=Math.cos(yaw);
    const local=w=>{const den=(w[0]-cam.x)*nx+(w[2]-cam.z)*nz,k=clamp(((c.p[0]-cam.x)*nx+(c.p[2]-cam.z)*nz)/den,.3,3);
      const wx=cam.x+(w[0]-cam.x)*k-c.p[0],wy=cam.y+(w[1]-cam.y)*k-c.p[1],wz=cam.z+(w[2]-cam.z)*k-c.p[2];
      const x=dir*(wx*nz-wz*nx)*Math.sqrt(sq)/S-p.x,y=wy/(S*sq)-hipY;return [x*Math.cos(-tr)-y*Math.sin(-tr),x*Math.sin(-tr)+y*Math.cos(-tr)];};
    const side=view==='side';
    for(const [key,f,st,s0] of [['left','aL','stL',-1],['right','aR','stR',1]]){
      const a=spec.arms?.[key];if(!a)continue;const s=side?1:s0,k=a.k??1,sh=SK.SY*p.tsy+p.sh,q=local(a.to),sx=side?0:SK.SX;let r,stv;
      if(a.elbow){const dx=s*q[0]-sx,dy=q[1]-sh,d=Math.hypot(dx,dy);stv=clamp(d/SK.UA,.75,1.45);const u=Math.atan2(dx,-dy);r=[u,(a.fore??2.4)-u,0];}
      else{const d=Math.hypot(s*q[0]-sx,q[1]-sh);stv=clamp(d/.425,1,a.max??1.35);r=[...ik(s*q[0],q[1],sx,sh,SK.UA*stv,SK.FA*stv+.03,a.bend??1),a.wrist??0];}
      p[f]=p[f].map((v,i)=>lerp(v,r[i],k));p[st]=lerp(p[st],stv,k);
    }
  };
}
/** Smooth swept fluid body: rings along a path with per-ring radius. */
export function makeStream(scene,material,rings=26,seg=14){
  const g=new THREE.BufferGeometry(),pos=new Float32Array((rings+1)*seg*3),idx=[];
  for(let i=0;i<rings;i++)for(let j=0;j<seg;j++){const a=i*seg+j,b=i*seg+(j+1)%seg;idx.push(a,b,a+seg,b,b+seg,a+seg);}
  g.setAttribute('position',new THREE.BufferAttribute(pos,3));g.setIndex(idx);const m=new THREE.Mesh(g,material);m.castShadow=true;m.frustumCulled=false;m.visible=false;scene.add(m);
  return {mesh:m,set(path,rad){m.visible=true;const P=new THREE.Vector3(),N=new THREE.Vector3(),T=new THREE.Vector3(),U=new THREE.Vector3(0,0,1),V=new THREE.Vector3();
    for(let i=0;i<=rings;i++){const u=i/rings;P.fromArray(path(u));T.fromArray(path(Math.min(1,u+.01))).sub(V.fromArray(path(Math.max(0,u-.01)))).normalize();N.crossVectors(T,U).normalize();const B=new THREE.Vector3().crossVectors(T,N),r=rad(u);
      for(let j=0;j<seg;j++){const a=j/seg*Math.PI*2,k=(i*seg+j)*3;for(let q=0;q<3;q++)pos[k+q]=P.getComponent(q)+r*(Math.cos(a)*N.getComponent(q)+Math.sin(a)*B.getComponent(q));}}
    g.attributes.position.needsUpdate=true;g.computeVertexNormals();}};
}
export function makeDrops(scene,material,n){
  const m=new THREE.InstancedMesh(new THREE.SphereGeometry(1,14,10),material,n),M=new THREE.Matrix4(),Q=new THREE.Quaternion(),S=new THREE.Vector3(),P=new THREE.Vector3();m.frustumCulled=false;m.castShadow=true;m.visible=false;scene.add(m);
  return {mesh:m,set(fn){m.visible=true;for(let i=0;i<n;i++){const d=fn(i);if(!d||d.s<=1e-4){M.makeScale(0,0,0);}else{P.fromArray(d.p);S.set(d.s,d.s*(d.stretch??1),d.s);M.compose(P,Q,S);}m.setMatrixAt(i,M);}m.instanceMatrix.needsUpdate=true;}};
}
export function canvasTex(w,h,draw){const c=document.createElement('canvas');c.width=w;c.height=h;draw(c.getContext('2d'),w,h);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8;return t;}
/** Coffee stain painted into a body-card texture (source-atop keeps the silhouette). */
export function stain(tex,seed,amount,list){
  const c=tex.image,g=c.getContext('2d'),W=c.width,H=c.height;g.save();g.setTransform(1,0,0,1,0,0);g.globalCompositeOperation='source-atop';
  for(const [x,y,r] of list){for(const [al,k] of [[.50,1],[.45,.86]]){g.beginPath();for(let i=0;i<=40;i++){const a=i/40*Math.PI*2,q=r*k*(1+.16*Math.sin(a*3+seed)+.09*Math.sin(a*7+seed*2));g.lineTo((x+q*Math.cos(a))*W,(y+q*1.0*Math.sin(a)*W/H)*H);}g.closePath();g.fillStyle=`rgba(104,58,24,${al*amount})`;g.fill();}
    for(let i=0;i<3;i++){const dx=x+(hash(seed+i*3+x)-.5)*r*1.4,l=r*(1.1+hash(seed+i)*1.3)*W/H;g.beginPath();g.ellipse(dx*W,(y+l)*H,r*.13*W,l*.55*H,0,0,7);g.fillStyle=`rgba(104,58,24,${.6*amount})`;g.fill();}}
  g.restore();tex.needsUpdate=true;
}
/** Wall shadow: hunched guard morphs to a dragon coiled round one coin. */
export function dragonTex(){return canvasTex(1024,1024,(g,W)=>{g.fillStyle='#000';const pts=[];
  for(let i=0;i<=220;i++){const u=i/220,a=lerp(2.2,2.2+Math.PI*2.55,u),r=lerp(250,330,Math.sin(u*3.1))*(1-.30*u);let x=500+r*Math.cos(a),y=600+r*.80*Math.sin(a),w=lerp(6,74,Math.sin(Math.min(1,u*1.25)*Math.PI/2));if(u>.80){const k=ease((u-.80)/.20);x=lerp(x,640,k*.7);y=lerp(y,250,k);w=lerp(w,50,k);}pts.push([x,y,w,a]);}
  for(const [x,y,w] of pts){g.beginPath();g.arc(x,y,w,0,7);g.fill();}
  for(let i=12;i<212;i+=13){const [x,y,w]=pts[i],[x2,y2]=pts[i+3],tx=x2-x,ty=y2-y,l=Math.hypot(tx,ty)||1,nx=ty/l,ny=-tx/l,s=((x-500)*nx+(y-600)*ny)>0?1:-1;g.beginPath();g.moveTo(x-tx/l*20+nx*s*w*.8,y-ty/l*20+ny*s*w*.8);g.lineTo(x+nx*s*(w+44)+tx/l*22,y+ny*s*(w+44)+ty/l*22);g.lineTo(x+tx/l*24+nx*s*w*.8,y+ty/l*24+ny*s*w*.8);g.fill();}
  const [hx,hy]=pts[220];g.beginPath();g.ellipse(hx,hy-4,82,60,-.1,0,7);g.fill();g.beginPath();g.moveTo(hx-40,hy-50);g.quadraticCurveTo(hx-150,hy-52,hx-196,hy-6);g.quadraticCurveTo(hx-190,hy+12,hx-150,hy+10);g.lineTo(hx-70,hy+16);g.lineTo(hx-160,hy+36);g.quadraticCurveTo(hx-120,hy+62,hx-20,hy+50);g.fill();
  for(const q of [0,46]){g.beginPath();g.moveTo(hx+8+q,hy-50);g.quadraticCurveTo(hx+58+q,hy-110,hx+128+q,hy-128);g.quadraticCurveTo(hx+92+q,hy-70,hx+58+q,hy-26);g.fill();}
  g.beginPath();g.moveTo(760,470);g.lineTo(905,70);g.quadraticCurveTo(905,190,1000,205);g.quadraticCurveTo(930,290,1012,360);g.quadraticCurveTo(915,390,960,500);g.quadraticCurveTo(870,470,800,600);g.fill();
  g.globalCompositeOperation='destination-out';g.beginPath();g.ellipse(hx-34,hy-20,17,9,.3,0,7);g.fill();g.beginPath();g.arc(500,600,104,0,7);g.fill();});}
export function guardTex(){return canvasTex(1024,1024,(g)=>{g.fillStyle='#000';g.beginPath();g.arc(500,380,190,0,7);g.fill();g.beginPath();g.moveTo(330,520);g.quadraticCurveTo(500,440,670,520);g.quadraticCurveTo(840,700,820,1000);g.lineTo(180,1000);g.quadraticCurveTo(160,700,330,520);g.fill();});}
export function coinTex(){return canvasTex(256,256,(g)=>{const r=g.createRadialGradient(95,85,8,128,128,128);r.addColorStop(0,'#fff2b0');r.addColorStop(.45,'#f3bd38');r.addColorStop(1,'#b97a12');g.fillStyle=r;g.beginPath();g.arc(128,128,122,0,7);g.fill();g.lineWidth=9;g.strokeStyle='#a06a10';g.beginPath();g.arc(128,128,98,0,7);g.stroke();g.fillStyle='#a06a10';g.beginPath();for(let i=0;i<10;i++){const a=i*Math.PI/5-Math.PI/2,q=i%2?26:60;g.lineTo(128+q*Math.cos(a),128+q*Math.sin(a));}g.fill();});}
export function skyTex(kind){return canvasTex(512,512,(g,W,H)=>{const C={day:['#8fc7ea','#dff0f7','#8fb483','#6d9a68'],night:['#0d1838','#24396b','#16233f','#101a30'],grey:['#aeb9c2','#dfe4e6','#9aa5a4','#87928f'],dusk:['#5b5f97','#f0a26a','#4a4666','#38344f'],snow:['#b9c8d6','#eef3f7','#dce6ee','#c9d6e0']}[kind];
  const s=g.createLinearGradient(0,0,0,H);s.addColorStop(0,C[0]);s.addColorStop(.7,C[1]);g.fillStyle=s;g.fillRect(0,0,W,H);
  if(kind==='night'){g.fillStyle='#eef3ff';for(let i=0;i<60;i++){g.globalAlpha=.3+.6*hash(i);g.fillRect(hash(i+9)*W,hash(i+40)*H*.6,2,2);}g.globalAlpha=1;g.beginPath();g.arc(330,120,44,0,7);g.fill();}
  else if(kind!=='dusk'){g.fillStyle='rgba(255,255,255,.75)';for(const [x,y,r] of [[110,120,34],[150,110,44],[195,125,32],[360,190,30],[395,180,38],[430,195,28]]){g.beginPath();g.arc(x,y,r,0,7);g.fill();}}
  for(const [c,y,a,f] of [[C[2],330,26,.013],[C[3],385,20,.021]]){g.fillStyle=c;g.beginPath();g.moveTo(0,H);for(let x=0;x<=W;x+=4)g.lineTo(x,y+a*Math.sin(x*f+y)+8*Math.sin(x*.07));g.lineTo(W,H);g.fill();}});}

export function haloTex(){return canvasTex(256,256,(g)=>{const r=g.createRadialGradient(128,128,10,128,128,127);r.addColorStop(0,'rgba(255,190,110,1)');r.addColorStop(.55,'rgba(226,140,66,.72)');r.addColorStop(1,'rgba(120,60,24,0)');g.fillStyle=r;g.fillRect(0,0,256,256);});}
let puff;export function puffTex(){return puff??=canvasTex(128,128,(g)=>{const r=g.createRadialGradient(64,64,2,64,64,63);r.addColorStop(0,'rgba(255,255,255,.8)');r.addColorStop(.5,'rgba(255,255,255,.3)');r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.fillRect(0,0,128,128);});}
