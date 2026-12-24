// Picture (background already cut) -> 3D model, with the free page Upsampler/trellis-2 on Hugging Face. No account.
// Run: node scripts/29_make_model_from_picture.mjs PICTURE_cut.png downloads/FOLDER/NAME.glb [SEED] [FACES] [TEXTURE]
// About 40 s. The free limit is small: one run, then wait if the page answers "error".
import fs from 'fs';
import path from 'path';
const [picture, target, seed = 1, faces = 150000, texture = 2048] = process.argv.slice(2);
const host = 'https://upsampler-trellis-2.hf.space';
if (fs.existsSync(target)) throw new Error('already there: ' + target);
fs.mkdirSync(path.dirname(target), { recursive: true });
const t0=Date.now(), log=(...a)=>console.log(((Date.now()-t0)/1000).toFixed(0)+'s',...a);
const cfg=await (await fetch(host+'/config')).json(); const p=cfg.api_prefix||'';
log('gradio',cfg.version,'prefix',p,'apis',cfg.dependencies.map(d=>d.api_name).join(','));
const f=new FormData(); f.append('files',new Blob([fs.readFileSync(picture)],{type:'image/png'}),'pose.png');
const up=await fetch(host+p+'/upload',{method:'POST',body:f}); const paths=await up.json(); log('upload',up.status);
// The queue says why something fails, /call only says "error"
const session=Math.random().toString(36).slice(2), fn=cfg.dependencies.findIndex(d=>d.api_name==='image_to_glb');
const r=await fetch(host+p+'/queue/join',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({data:[{path:paths[0],meta:{_type:'gradio.FileData'}},Number(seed),'1024',Number(faces),Number(texture)],fn_index:cfg.dependencies[fn].id??fn,session_hash:session})});
log('queued',r.status,(await r.text()).slice(0,200));
const s=await fetch(host+p+'/queue/data?session_hash='+session); let buf='', done; const dec=new TextDecoder();
for await(const c of s.body){
  buf+=dec.decode(c,{stream:true}); const parts=buf.split('\n\n'); buf=parts.pop();
  for(const x of parts){const e=JSON.parse(x.replace(/^data: /,'')); if(e.msg!=='heartbeat') log(e.msg,e.msg==='process_completed'?JSON.stringify(e.output).slice(0,500):[e.rank,e.queue_size,e.eta,e.log].filter(v=>v!=null).join(' ')); if(e.msg==='process_completed') done=e;}
  if(done) break;
}
if(!done?.success) process.exit(2);
const file=done.output.data[0]; const g=await fetch(file.url||host+p+'/file='+file.path); const b=Buffer.from(await g.arrayBuffer());
if(b.toString('latin1',0,4)!=='glTF') throw new Error('not a GLB: '+b.toString('latin1',0,200));
fs.writeFileSync(target,b); log('saved',target,b.length);
