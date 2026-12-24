// Canvas art for screens, window views and glows. Seeded, so every render matches.
import * as THREE from 'three';
export const rng=s=>()=>{s=(s*1664525+1013904223)>>>0;return s/4294967296;};
export function canvasTexture(w,h,draw){
  const c=document.createElement('canvas');c.width=w;c.height=h;draw(c.getContext('2d'),w,h);
  const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8;return t;
}
export function drawStars(g,w,h){
  const r=rng(11);g.fillStyle='#05070f';g.fillRect(0,0,w,h);
  for(let i=0;i<170;i++){g.globalAlpha=.35+.65*r();g.fillStyle=r()<.2?'#ffe9c8':'#e8f0ff';g.beginPath();g.arc(r()*w,r()*h,.8+2.2*r()*r(),0,7);g.fill();}
  g.globalAlpha=1;
}
export function drawGlow(g,w,h){
  const k=g.createRadialGradient(w/2,h/2,0,w/2,h/2,w/2);
  k.addColorStop(0,'#fff');k.addColorStop(.10,'rgba(255,255,255,.85)');k.addColorStop(.28,'rgba(255,255,255,.34)');k.addColorStop(.6,'rgba(255,255,255,.08)');k.addColorStop(1,'rgba(255,255,255,0)');
  g.fillStyle='#000';g.fillRect(0,0,w,h);g.fillStyle=k;g.fillRect(0,0,w,h);
}
const LAND=[
  [[-165,65],[-140,70],[-95,72],[-65,62],[-55,50],[-70,43],[-81,31],[-81,25],[-97,26],[-97,18],[-83,9],[-105,20],[-117,32],[-124,42],[-130,55],[-155,58]],
  [[-80,9],[-60,10],[-35,-6],[-40,-22],[-58,-38],[-68,-54],[-75,-48],[-71,-20],[-81,-5]],
  [[-17,15],[-10,34],[10,37],[32,31],[43,12],[51,11],[40,-14],[33,-28],[19,-35],[12,-15],[8,4],[-8,5]],
  [[-9,37],[-9,43],[2,50],[8,57],[6,62],[25,71],[60,69],[100,76],[140,73],[178,67],[160,60],[142,54],[135,43],[122,38],[121,28],[108,20],[105,10],[98,16],[90,22],[80,8],[72,20],[58,25],[44,14],[35,30],[28,37],[12,45]],
  [[114,-22],[130,-12],[142,-11],[153,-27],[148,-38],[132,-32],[116,-34]],[[-50,60],[-22,70],[-30,82],[-60,80],[-55,68]],
];
export function drawMap(g,w,h){
  const X=l=>(l+180)/360*w,Y=l=>(84-l)/150*h;
  g.fillStyle='#06211f';g.fillRect(0,0,w,h);
  g.strokeStyle='rgba(88,190,150,.25)';g.lineWidth=1.5;
  for(let l=-180;l<=180;l+=30){g.beginPath();g.moveTo(X(l),0);g.lineTo(X(l),h);g.stroke();}
  for(let l=-60;l<=80;l+=20){g.beginPath();g.moveTo(0,Y(l));g.lineTo(w,Y(l));g.stroke();}
  g.fillStyle='rgba(74,190,140,.42)';g.strokeStyle='#7ff0bd';g.lineWidth=3.5;g.lineJoin='round';
  for(const p of LAND){g.beginPath();p.forEach(([a,b],i)=>i?g.lineTo(X(a),Y(b)):g.moveTo(X(a),Y(b)));g.closePath();g.fill();g.stroke();}
  for(const [o,c] of [[0,'#ffd36a'],[24,'rgba(255,211,106,.55)'],[48,'rgba(255,211,106,.3)']]){
    g.strokeStyle=c;g.lineWidth=5;g.beginPath();for(let l=-180;l<=180;l+=4){const y=28.9*Math.sin((l+o+50)*Math.PI/180);l>-180?g.lineTo(X(l),Y(y)):g.moveTo(X(l),Y(y));}g.stroke();
  }
}
export function starField(T,n){
  const r=rng(6),p=new Float32Array(n*3);
  for(let i=0;i<n;i++){const a=r()*Math.PI*2,u=r()*1.6-.6,s=Math.sqrt(Math.max(0,1-u*u));p.set([Math.cos(a)*s*120,u*120,-Math.abs(Math.sin(a)*s)*120-20],i*3);}
  const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(p,3));
  return new T.Points(g,new T.PointsMaterial({color:'#dfe9ff',size:2.1,sizeAttenuation:false,transparent:true,depthWrite:false}));
}
