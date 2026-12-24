// Still frames plus framing/occlusion audit. node audit.cjs <engine> <outdir> <w> <h> [--stills f,f] [--audit f,f|all]
const http=require('http'),fs=require('fs'),path=require('path');
const [,,engine,out,w,h,...rest]=process.argv,opt=n=>{const i=rest.indexOf(n);return i<0?null:rest[i+1];};
const puppeteer=require(path.join(engine,'node_modules/puppeteer-core'));
const {resolveRenderRequest,mount}=require(path.join(engine,'production/workspace.cjs'));
const types={'.html':'text/html','.js':'text/javascript','.mjs':'text/javascript','.json':'application/json','.png':'image/png','.jpg':'image/jpeg','.glb':'model/gltf-binary','.gltf':'model/gltf+json'};
(async()=>{
  fs.mkdirSync(out,{recursive:true});
  const srv=http.createServer((q,r)=>{const f=resolveRenderRequest(q.url,__dirname);if(!f){r.writeHead(404);return r.end();}r.writeHead(200,{'Content-Type':types[path.extname(f)]||'application/octet-stream'});fs.createReadStream(f).pipe(r);}).listen(0,'127.0.0.1');
  await new Promise(r=>srv.once('listening',r));
  const b=await puppeteer.launch({executablePath:process.env.CHROME,headless:true,args:[]});
  try{
    const p=await b.newPage();p.on('pageerror',e=>console.log('PAGEERROR',e.stack||e.message));p.on('console',m=>{if(m.type()==='error'||m.type()==='warning')console.log(m.type(),m.text().slice(0,400));});
    p.on('response',r=>{if(r.status()>=400)console.log('HTTP',r.status(),r.url());});
    await p.goto(`http://127.0.0.1:${srv.address().port}/${mount}/index.html?w=${w}&h=${h}`);
    await p.waitForFunction('window.ready',{timeout:50000});
    const plan=JSON.parse(fs.readFileSync(path.join(__dirname,'plan.json')));
    if(opt('--stills'))for(const f of opt('--stills').split(',').map(Number)){
      const d=await p.evaluate(t=>window.frame(t),f/plan.fps);fs.writeFileSync(path.join(out,`f${String(f).padStart(4,'0')}.jpg`),Buffer.from(d.split(',')[1],'base64'));}
    if(opt('--audit')){
      const n=Math.round(plan.duration*plan.fps),fr=opt('--audit')==='all'?Array.from({length:Math.ceil(n/6)},(_,i)=>i*6):opt('--audit').split(',').map(Number),rows=[];
      for(const f of fr)rows.push(...await p.evaluate(x=>window.audit(x),f));
      fs.writeFileSync(path.join(out,'audit.json'),JSON.stringify(rows));console.log('audit rows',rows.length);}
  }finally{await b.close();srv.close();}
})().catch(e=>{console.error(e);process.exit(1);});
