/* Runs the prototype's own script and event handlers in a small model of the DOM.
   Does NOT implement browser layout, defaults, keyboard dispatch, or accessibility. */
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const html=fs.readFileSync(path.join(__dirname,'index.html'),'utf8'), body=html.split('<script>')[0], script=html.split('<script>')[1].split('</script>')[0];
let focus,checks=0; const ok=(name,expr)=>{assert.ok(expr,name);console.log('PASS '+name);checks++};
class E{constructor(tag,attrs){this.tag=tag;this.attrs=attrs;this.dataset={};for(const k in attrs)if(k.startsWith('data-'))this.dataset[k.slice(5)]=attrs[k];this.value=attrs.value||'';this.style={};this.hidden='hidden' in attrs;this.children=[];this.events={};this.textContent=''}setAttribute(k,v){this.attrs[k]=v}replaceChildren(){this.children=[]}append(el){this.children.push(el)}addEventListener(k,f){this.events[k]=f}focus(){focus=this}}
const es=[];for(const m of body.matchAll(/<([a-zA-Z][\w-]*)([^<>]*?)>/g)){const ats={};for(const a of m[2].matchAll(/([\w:-]+)(?:="([^"]*)"|='([^']*)'|=([^\s]+))?/g))ats[a[1]]=a[2]??a[3]??a[4]??'';es.push(new E(m[1],ats))}
function find(s){return es.filter(e=>s.startsWith('#')?e.attrs.id===s.slice(1):s.startsWith('.')?(e.attrs.class||'').split(' ').includes(s.slice(1)):s.startsWith('[')?(()=>{const [k,v]=s.slice(1,-1).split('=');return k in e.attrs&&(v===undefined||v===e.attrs[k])})():e.tag===s)}
const doc={querySelector:s=>find(s)[0]||null,querySelectorAll:find,createElementNS:(_,tag)=>new E(tag,{}),documentElement:find('html')[0]};let ctx=vm.createContext({document:doc});vm.runInContext(script,ctx,{timeout:1000});
const $=s=>find(s)[0],inp=(s,v)=>{$(s).value=String(v);$(s).events.input()},click=s=>$(s).onclick(),dots=s=>JSON.stringify($(s).children.map(x=>x.attrs)),word=()=>Object.fromEntries(find('[data-t]').map(e=>[e.dataset.t,e.textContent]));
ok('actual-script-initialized', $('#title').textContent==='Видеостудия' && $('#status').textContent.endsWith('r0'));
ok('all-visible-copy-has-RU-key',Object.values(word()).every(Boolean));
ok('ids-unique',new Set(es.filter(x=>x.attrs.id).map(x=>x.attrs.id)).size===es.filter(x=>x.attrs.id).length);
ok('labels-resolve',es.filter(x=>x.tag==='label').every(x=>find('#'+x.attrs.for).length===1));
ok('no-offline-resource-dependencies',!es.some(e=>['script','link','img','iframe','video','audio','source'].includes(e.tag)&&(e.attrs.src||e.attrs.href)));
inp('#split',66);ok('same-split-in-diagram-and-inspector',$('.source').style.height==='66%'&&$('.lower').style.height==='34%'&&$('#splitText').textContent==='66 / 34');
ok('unsaved-status',!$('#commit').disabled&&$('#status').textContent.includes('Есть правки'));
click('#commit');ok('revision-advances-on-commit',$('#status').textContent.endsWith('r1')&&$('#commit').disabled);
inp('#seed',0);ok('bad-seed-blocked',$('#commit').disabled&&$('#seed').attrs['aria-invalid']==='true');click('#undo');ok('revert-last-snapshot',+$('#seed').value===37&&+$('#split').value===66);
click('[data-mode=motion]');ok('motion-interaction-visible',!$('#motionView').hidden&&$('#videoView').hidden);
const a=dots('#motionBalls');inp('#time',61);const b=dots('#motionBalls');inp('#time',60);ok('geometry-seek-deterministic',a!==b&&a===dots('#motionBalls'));
inp('#seed',453);ok('seed-changes-geometry',a!==dots('#motionBalls'));
click('#lang');ok('language-preserves-draft',doc.documentElement.lang==='en'&&$('#title').textContent==='Motion Studio'&&+$('#seed').value===453);
ok('all-EN-keys',Object.values(word()).every(Boolean));click('[data-mode=queue]');ok('queue-explicit-empty',!$('#queueView').hidden&&word().emptyTitle==='No real jobs');
click('#back');ok('focus-restored',focus===$('[data-mode=video]'));
const lum=h=>{const s=h.match(/../g).map(x=>parseInt(x,16)/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4);return s[0]*.2126+s[1]*.7152+s[2]*.0722};
for(const [n,a,b,lim] of [['body','f1f4ee','181e23',4.5],['muted','acb8b8','252d33',4.5],['action','101418','c3f574',4.5],['control','798989','252d33',3],['focus','91d5ec','252d33',3],['notice','ffd28b','181e23',4.5]]){const [lo,hi]=[lum(a),lum(b)].sort((x,y)=>x-y),r=(hi+.05)/(lo+.05);ok('contrast-'+n+' '+r.toFixed(2)+':1',r>=lim)}
console.log('PASS '+checks+' assertions in DOM model; not a browser/layout test.');
