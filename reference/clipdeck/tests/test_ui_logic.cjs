/* Release test for the actual /app.js against a real loopback server and FFmpeg.
   Minimal fake browser objects, not a Chromium, playback, accessibility or layout test.
   Called by python tests/test_e2e.py --ui-logic; requires Node.js 18+. */
'use strict';
const fs = require('node:fs/promises'), vm = require('node:vm'), assert = require('node:assert/strict');
const [base, main, lower, dest] = process.argv.slice(2);
if (!base || new URL(base).hostname !== '127.0.0.1') throw Error('Expected private loopback test server');
const fetchLocal = (path,options) => {
  const u=new URL(path,base);
  if(u.origin!==new URL(base).origin) throw Error('External requests are not allowed in this test');
  return fetch(u,options);
};
const waitFor=async(f,what)=>{for(let i=0;i<1000;i++){if(await f())return;await new Promise(r=>setTimeout(r,75));}throw Error(what);};
class Elem {
  constructor(tag='div',val='') { this.tag=tag;this.value=val;this.children=[];this.handlers={};this.paused=true;this.readyState=0;this.style={setProperty(){}};this.classList={toggle(){},add(){},remove(){}}; }
  addEventListener(type,fn){this.handlers[type]=fn;}
  setAttribute(n,v){this[n]=v;} removeAttribute(n){delete this[n];}
  append(...els){this.children.push(...els);} prepend(...els){this.children.unshift(...els);}
  replaceChildren(...els){this.children=els;}
  get firstElementChild(){return this.children[0];} get valueAsNumber(){return this.value===''?NaN:Number(this.value);}
  load(){} play(){this.paused=false;return Promise.resolve();} pause(){this.paused=true;}
}
(async()=>{
  const html=await (await fetchLocal('/')).text(), js=await (await fetchLocal('/app.js')).text();
  const ids=new Map();
  for(const [_,tag,o,id,t] of html.matchAll(/<([a-z0-9]+)\b([^>]*?)\bid="([^"]+)"([^>]*)>/gi)){
    const attrs=o+' '+t;const el=new Elem(tag,attrs.match(/\bvalue="([^"]+)"/)?.[1]||'');
    el.hidden=/\bhidden\b/.test(attrs);el.disabled=/\bdisabled\b/.test(attrs);ids.set(id,el);
  }
  const get=id=>{assert.ok(ids.has(id),'HTML missing id: '+id);return ids.get(id);};
  get('loopSketch').append(new Elem('span'));get('framing').value='cover';
  const radios=['neon','orbit','tiles'].map(s=>new Elem('input',s));
  const doc={getElementById:get,querySelectorAll:()=>radios,addEventListener(){},createElement:t=>new Elem(t)};
  const contexts=[], storage=new Map();
  class Xhr{
    constructor(){this.upload={};}
    open(method,path){this.method=method;this.path=path;}
    async send(file){try {const r=await fetchLocal(this.path,{method:this.method,body:file.data});this.status=r.status;this.responseText=await r.text();this.onload();}
      catch(e){contexts.push(String(e));this.onerror();}}
  }
  vm.runInNewContext(js, {document:doc,fetch:fetchLocal,localStorage:{getItem:k=>storage.get(k),setItem:(k,v)=>storage.set(k,v)},
    location:{href:base},window:{confirm:()=>false,location:{href:base}},URL,XMLHttpRequest:Xhr,setTimeout,encodeURIComponent},{filename:'app.js'});
  await waitFor(()=>get('health').textContent?.includes('готов'),'health');
  // Simulate ready media/HTML events only after verifying the real range endpoint.
  await radios[1].onchange();
  const preview=get('lowerVideo');
  assert.equal(preview.src,'/api/loops/orbit');
  const range=await fetchLocal(preview.src,{headers:{Range:'bytes=0-63'}});
  assert.equal(range.status,206);assert.match(Buffer.from(await range.arrayBuffer()).toString('ascii'),/ftyp/);
  preview.duration=4;preview.readyState=2;preview.currentSrc=new URL(preview.src,base).href;preview.onloadeddata();
  assert.ok(!get('audition').disabled); await get('audition').onclick();assert.equal(preview.paused,false);
  await get('audition').onclick();assert.equal(preview.paused,true);
  async function importFile(id,path) {
    const data=await fs.readFile(path),name=id+'-ui-fixture.mp4';
    get(id+'File').handlers.change({target:{files:[{data,size:data.length,name}]}});
    await waitFor(()=>get(id+'Message').textContent?.startsWith('Готово'),id+' import');
  }
  await importFile('main',main);await importFile('lower',lower);
  assert.match(preview.src,/^\/api\/media\//);
  get('clipLength').value=2;get('clipCount').value=2;await get('suggest').onclick();
  const items=get('candidates').children;
  assert.equal(items.length,2);
  const c=items[0].children[0];c.checked=false;c.onchange();assert.match(get('exportAll').textContent,/\(1\)/);
  c.checked=true;c.onchange();items[1].children[2].onclick();assert.ok(Number(get('end').value)>Number(get('start').value));
  await get('exportAll').onclick();
  assert.match(get('jobMessage').textContent,/2 из 2/);assert.equal(get('jobs').children.length,2);
  let i=0;
  for(const card of get('jobs').children){
    const link=card.children.find(e=>e.tag==='a');assert.ok(link,card.children.map(e=>e.textContent).join(' '));
    const dl=await fetchLocal(link.href);assert.equal(dl.status,200);const data=Buffer.from(await dl.arrayBuffer());
    await fs.writeFile(dest+'/batch-'+(++i)+'.mp4',data);
  }
  assert.deepEqual(contexts,[]);
  console.log('UI logic: true app.js, two real uploads, range preview, simulated play/pause, selection and two completed batch downloads');
})().catch(err=>{console.error(err);process.exitCode=1;});
