import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,existsSync} from 'node:fs';
import vm from 'node:vm';
import {parse,VERSION,render,contactHistory,renderContactHistory,historyLabelLayout} from '../frontend/region/view.mjs';
import {world} from '../frontend/game/pixel.mjs';
function packet(){const economy=()=>({initial:60,earned:0,available:60,reserved:0,spent:0}),factory=()=>({level:1,queue:[]});return {view:{version:VERSION,perspective:'regional_spectator',policy_source:'SCRIPTED_REFERENCE',catalog:Object.fromEntries(['squad','drone_team','scout','screen','armor','battery','protected_scout'].map(k=>[k,{vision:.1,air_vision:.1}])),frames:Array.from({length:73},(_,i)=>({version:VERSION,tick:i,horizon:72,ended:i===72,winner:i===72?'draw':null,units:[{id:'A0',team:'A',kind:'squad',x:.1,y:.2,hp:8,max_hp:8,mission:'north',operator_id:null}],scores:{A:0,B:0},economy:{A:economy(),B:economy()},factories:{A:factory(),B:factory()},capabilities:Object.fromEntries(['A','B'].map(t=>[t,{crews:0,control_slots:0,standby:0,active:{scout:0,screen:0,protected_scout:0}}])),sectors:Array.from({length:11},(_,n)=>({id:String(n),name:'District',polygon:[[0,0],[1,0],[1,1]],center:[.5,.5],home:null,owner:null,claim:null,progress:0,contested:false,coverage:{A:0,B:0}})),events:[]}))}};}
test('regional playback requires its own version, full phases and explicit spectator',()=>{const p=packet();assert.equal(parse(p).frames.length,73);for(const change of [v=>v.version='legacy',v=>v.perspective='unknown',v=>v.frames.pop(),v=>v.frames[0].seed='private']){const q=packet();change(q.view);assert.throws(()=>parse(q));}});
test('regional parser refuses invalid ledger, production deadlines, units and district geometry',()=>{for(const change of [f=>f.economy.A.available++,f=>f.factories.A.queue.push({id:'job',kind:'squad',cost:0,started:0,ready_at:0}),f=>f.units[0].x=NaN,f=>f.units[0].kind='unknown',f=>f.sectors[0].center=[Infinity,0],f=>f.sectors[0].coverage.A=-1]){const p=packet();change(p.view.frames[0]);assert.throws(()=>parse(p));}const p=packet(),v=parse(p);v.frames[0].units[0].hp=0;assert.equal(p.view.frames[0].units[0].hp,8);});
test('regional offline assets exist and no API or mutation is cached',async()=>{const handlers={};let shell,pending,count=0;const self={location:{href:'http://127.0.0.1:8768/frontend/region/sw.js'},addEventListener:(k,f)=>{handlers[k]=f;},skipWaiting:async()=>{},clients:{claim:async()=>{}}};const caches={open:async()=>({addAll:async s=>{shell=s;},match:async()=>null}),keys:async()=>[],delete:async()=>{}};vm.runInNewContext(readFileSync(new URL('../frontend/region/sw.js',import.meta.url),'utf8'),{self,caches,URL,fetch:async()=>({})});handlers.install({waitUntil:p=>{pending=p;}});await pending;for(const u of shell)assert.ok(existsSync(new URL('../'+new URL(u).pathname.slice(1),import.meta.url)));for(const [method,path]of [['GET','/api/region'],['GET','/api/status'],['POST','/api/region/next']])handlers.fetch({request:{method,url:'http://127.0.0.1:8768'+path},respondWith:()=>{count++;}});assert.equal(count,0);});

test('team renderer handles hidden factory and never interpolates enemy future position',()=>{
  const p=packet();p.view.perspective='A';
  for(const f of p.view.frames){delete f.economy.B;delete f.factories.B;delete f.capabilities.B;for(const s of f.sectors)delete s.coverage.B;
    f.units.push({id:'B0',team:'B',kind:'scout',x:f.tick===0?.9:.2,y:.2,hp:3,max_hp:3});}
  const v=parse(p),before=JSON.stringify(v),moves=[],text=[];
  const ctx=new Proxy({}, {get:(_,k)=>k==='translate'?((...a)=>moves.push(a)):k==='fillText'?((s)=>text.push(s)):(()=>{}),set:()=>true});
  render(ctx,{},v,0,.5,0);assert.ok(text.includes('?'));assert.deepEqual(moves.at(-1),world(.9,.2).map(Math.round));assert.equal(JSON.stringify(v),before);
  for(const change of [f=>f.economy.B={},f=>f.sectors[0].coverage.B=0,f=>f.units.at(-1).operator_id='hidden',f=>f.events.push({private:true})]){
    const q=structuredClone(p);change(q.view.frames[0]);assert.throws(()=>parse(q));}
});

function ownView(sightings={},team='A'){
  const p=packet();p.view.perspective=team;const other=team==='A'?'B':'A';
  for(const f of p.view.frames){delete f.economy[other];delete f.factories[other];delete f.capabilities[other];for(const s of f.sectors)delete s.coverage[other];
    f.units=[{id:team+'0',team,kind:'squad',x:.1,y:.2,hp:8,max_hp:8,mission:'north',operator_id:null},...(sightings[f.tick]||[])];}
  return parse(p);
}
const contact=(x=.7,team='B')=>({id:team+'3',team,kind:'scout',x,y:.2,hp:3,max_hp:3});
test('contact history marks absence as last-seen, preserves its position and expires on the exact age boundary',()=>{
  const v=ownView({0:[contact()]});assert.equal(contactHistory(v,0,3).contacts[0].status,'CURRENT_CONTACT');
  const c=contactHistory(v,2,3).contacts[0];assert.deepEqual([c.x,c.observed_at,c.delivered_at,c.age,c.expires_at,c.status],[.7,0,0,2,3,'LAST_SEEN_MARKER']);
  assert.deepEqual(contactHistory(v,3,3).contacts,[]);assert.deepEqual(contactHistory(v,1,1).contacts,[]);
  assert.equal('orders'in c,false);assert.equal('operator_id'in c,false);
});
test('re-detection refreshes an expired identity only when visible in that frame',()=>{
  const v=ownView({0:[contact()],4:[contact(.4)]});assert.deepEqual(contactHistory(v,3,3).contacts,[]);
  const c=contactHistory(v,4,3).contacts[0];assert.equal(c.x,.4);assert.equal(c.observed_at,4);assert.equal(c.status,'CURRENT_CONTACT');
  assert.equal(contactHistory(v,5,3).contacts[0].status,'LAST_SEEN_MARKER');assert.deepEqual(contactHistory(v,7,3).contacts,[]);
});
test('contact query never reads future frames and returns detached deterministic data',()=>{
  const v=ownView({0:[contact()]});const before=JSON.stringify(v),first=contactHistory(v,1,3);
  assert.equal(JSON.stringify(v),before);first.contacts[0].x=99;assert.equal(contactHistory(v,1,3).contacts[0].x,.7);
  Object.defineProperty(v.frames,2,{get(){throw new Error('future-frame access');}});
  assert.equal(contactHistory(v,1,3).contacts[0].x,.7);
});
test('history stays in the selected own view and refuses referee scope',()=>{
  const a=ownView({0:[contact()]}),b=ownView({0:[contact(.2,'A')]},'B');
  assert.equal(contactHistory(a,0,3).contacts[0].team,'B');assert.equal(contactHistory(b,0,3).contacts[0].team,'A');
  assert.throws(()=>contactHistory(parse(packet()),0,3));assert.equal(contactHistory(ownView(),0,3).contacts.length,0);
});
test('contact history rejects invalid clocks, lifetimes and private contact metadata',()=>{
  const v=ownView({0:[contact()]});
  for(const index of [true,-1,.5,73,Infinity])assert.throws(()=>contactHistory(v,index,3));
  for(const ttl of [undefined,true,0,1.5,13,NaN])assert.throws(()=>contactHistory(v,0,ttl));
  for(const mutate of [q=>q.frames[0].units.at(-1).operator_id='hidden',q=>q.frames[0].units.at(-1).id='__proto__',
    q=>q.frames[0].units.at(-1).x=NaN,q=>q.frames[0].units.push({...contact()}),q=>q.frames[0].tick=1]){
    const q=structuredClone(v);mutate(q);assert.throws(()=>contactHistory(q,0,3));}
});

test('last-seen display draws hollow dated markers only while stale and never creates a unit or sensor',()=>{
  const v=ownView({1:[contact()]}),before=JSON.stringify(v),calls=[];
  const ctx=new Proxy({}, {get:(_,k)=>(...a)=>calls.push([k,...a]),set:()=>true});
  assert.equal(renderContactHistory(ctx,v,1,3),0);calls.length=0;
  assert.equal(renderContactHistory(ctx,v,2,3),1);
  assert.ok(calls.some(([k,s])=>k==='fillText'&&s==='LAST SEEN 1p'));
  assert.ok(calls.some(([k,s])=>k==='fillText'&&s==='EXPIRES P4'));
  assert.ok(calls.some(([k])=>k==='strokeRect'));assert.ok(!calls.some(([k])=>k==='translate'||k==='arc'||k==='fillRect'));
  calls.length=0;assert.equal(renderContactHistory(ctx,v,4,3),0);assert.ok(!calls.some(([k])=>k==='fillText'));
  assert.equal(JSON.stringify(v),before);assert.throws(()=>renderContactHistory(ctx,parse(packet()),2,3));
});

async function historyApp(search,{offline=false,deferBoot=false,fetchRoute=null,cache=undefined}={}){
  const elements=new Map(),writes=[],calls=[],saved={view:ownView({1:[contact()]}),round:1};
  function element(){
    let content='';
    return {value:'',checked:false,hidden:false,disabled:false,listeners:{},attributes:{},dataset:{},children:[],
      get textContent(){return content;},set textContent(value){content=value;this.children=[];},
      addEventListener(k,fn){this.listeners[k]=fn;},setAttribute(k,v){this.attributes[k]=v;},
      replaceChildren(...children){this.textContent='';this.children=children;},
      append(...children){this.children.push(...children);},getContext(){return {};}};
  }
  const el=id=>{if(!elements.has(id))elements.set(id,element());return elements.get(id);};
  el('speed').value='1';el('perspective').value='A';let scheduled=0,poll;
  const context={document:{hidden:false,getElementById:el,createElement:element,addEventListener(){}},
    location:{search},URLSearchParams,AbortController,TextEncoder,parse,createTerrain:()=>({}),
    render:(_c,_b,v,i,_p,_t,o)=>o.lastSeenTtl?contactHistory(v,i,o.lastSeenTtl).contacts.filter(c=>c.status==='LAST_SEEN_MARKER').length:0,
    localStorage:{getItem:k=>cache===null?null:cache!==undefined?JSON.stringify(cache):k.endsWith('.contact-lab')?JSON.stringify(saved):null,setItem:(...v)=>writes.push(v)},
    fetch:async path=>{calls.push(path);if(fetchRoute)return fetchRoute(path);if(offline)throw new Error('offline');return {ok:true,headers:{get:()=>null},text:async()=>JSON.stringify(path==='/api/status'?{games:1}:path==='/api/region/regional_spectator'?packet():saved)};},
    requestAnimationFrame:()=>++scheduled,cancelAnimationFrame(){},performance:{now:()=>0},setTimeout:()=>1,clearTimeout(){},setInterval:fn=>{poll=fn;},navigator:{},console};
  const source=readFileSync(new URL('../frontend/region/app.mjs',import.meta.url),'utf8').replace(/^import[^\n]*\n/,'');
  const boot=vm.runInNewContext(`(async()=>{${source}})()`,context);if(!deferBoot)await boot;
  return {el,writes,calls,document:context.document,boot,get scheduled(){return scheduled;},poll:()=>poll()};
}
test('last-seen display lab isolates saved own view, preserves offline playback and validates phase seek',async()=>{
  const app=await historyApp('?contacts=last-seen',{offline:true}),e=app.el;
  assert.equal(e('history-stage').hidden,false);assert.ok(app.writes.every(([k])=>k.endsWith('.contact-lab')));
  e('last-seen').checked=true;e('last-seen').listeners.change();e('history-phase').value='2';app.document.activeElement=e('history-phase');
  e('last-seen').listeners.change();assert.equal(e('history-phase').value,'2');e('history-go').listeners.click();app.document.activeElement=null;
  assert.match(e('history-summary').textContent,/1 last-seen markers/);assert.match(e('phase').textContent,/Phase 2/);
  e('history-phase').value='99';e('history-phase').listeners.change();assert.equal(e('history-phase').value,'2');
  e('history-phase').value='4';e('history-go').listeners.click();assert.match(e('history-summary').textContent,/0 last-seen markers/);
});
test('last-seen display is absent from normal flow and refuses referee history on perspective change',async()=>{
  const normal=await historyApp('');assert.equal(normal.el('history-stage').hidden,true);
  assert.ok(normal.writes.every(([k])=>k==='layer-command.region.v2'));assert.equal(normal.el('last-seen').listeners.change,undefined);
  const app=await historyApp('?contacts=last-seen');app.el('last-seen').checked=true;
  app.el('perspective').value='regional_spectator';await app.el('perspective').listeners.change();
  assert.equal(app.el('last-seen').disabled,true);assert.equal(app.el('last-seen').checked,false);
  assert.equal(app.el('history-summary').textContent,'Last seen requires a team view');
});

test('history label layout clears district captions and keeps saved marker coordinates',()=>{
  const c={...contact(.5),y:.5},v=ownView({0:[c]}),before=JSON.stringify(v),items=historyLabelLayout(v,1,3);
  assert.equal(items.length,1);assert.deepEqual(items[0].anchor,{x:256,y:192});
  const b=items[0].box,caption={x:216,y:166,w:80,h:23};
  assert.ok(b.x+b.w<=caption.x||b.x>=caption.x+caption.w||b.y+b.h<=caption.y||b.y>=caption.y+caption.h);
  assert.equal(items[0].contact.observed_at,0);assert.equal(items[0].contact.expires_at,3);assert.equal(items[0].crowded,false);
  assert.deepEqual(historyLabelLayout(v,1,3),items);assert.equal(JSON.stringify(v),before);
});
test('history label layout uses bounded margins for a dense 48-contact fixture without overlapping labels',()=>{
  const contacts=Array.from({length:48},(_,n)=>({...contact(.5),id:'B'+n,y:.5})),v=ownView({0:contacts}),labels=historyLabelLayout(v,1,3);
  assert.equal(labels.length,48);assert.ok(labels.some(l=>l.compact));assert.ok(labels.every(l=>!l.crowded));
  for(let i=0;i<labels.length;i++){const b=labels[i].box;assert.ok(b.x>=0&&b.y>=0&&b.x+b.w<=512&&b.y+b.h<=384);
    for(let j=0;j<i;j++){const a=labels[j].box;assert.ok(b.x+b.w<a.x||b.x>a.x+a.w||b.y+b.h<a.y||b.y>a.y+a.h);}}
});
test('history label layout stays in the current own-view prefix and preserves expiry/referee refusal',()=>{
  const v=ownView({0:[contact()]});Object.defineProperty(v.frames,2,{get(){throw new Error('future frame');}});
  assert.equal(historyLabelLayout(v,1,3).length,1);assert.throws(()=>historyLabelLayout(parse(packet()),1,3));
  assert.equal(historyLabelLayout(ownView({0:[contact()]}),3,3).length,0);
});

const pending=()=>{let resolve;const promise=new Promise(r=>{resolve=r;});return {promise,resolve};};
const response=data=>({ok:true,headers:{get:()=>null},text:async()=>JSON.stringify(data)});
const startupControls=['play','next','perspective','speed','last-seen','history-phase','history-go','map-zoom'];
test('startup guard keeps initial controls unavailable while status is delayed',async()=>{
  const gate=pending(),saved={view:ownView(),round:1};
  const app=await historyApp('',{deferBoot:true,fetchRoute:async path=>{if(path==='/api/status'){await gate.promise;return response({games:1});}return response(saved);}});
  for(const id of startupControls)assert.equal(app.el(id).disabled,true,id);assert.equal(app.scheduled,0);
  app.el('play').listeners.click();app.el('next').listeners.click();assert.deepEqual(app.calls,['/api/status']);
  gate.resolve();await app.boot;assert.equal(app.el('play').disabled,false);assert.equal(app.el('perspective').disabled,false);
});
for(const search of ['', '?contacts=last-seen'])test(`startup guard waits for the recording despite online status (${search||'default'})`,async()=>{
  const gate=pending(),reached=pending(),saved={view:ownView(),round:1};
  const app=await historyApp(search,{deferBoot:true,fetchRoute:async path=>{
    if(path==='/api/status')return response({games:1});if(path==='/api/region'){reached.resolve();await gate.promise;return response(saved);}
    if(path==='/api/region/regional_spectator')return response(packet());throw new Error('unexpected route');
  }});await reached.promise;
  for(const id of startupControls)assert.equal(app.el(id).disabled,true,id);
  app.el('perspective').value='regional_spectator';await app.el('perspective').listeners.change();app.el('next').listeners.click();app.el('play').listeners.click();
  assert.equal(app.el('perspective').value,'A');assert.deepEqual(app.calls,['/api/status','/api/region']);assert.equal(app.scheduled,0);
  gate.resolve();await app.boot;assert.equal(app.el('next').disabled,false);
  app.el('perspective').value='regional_spectator';await app.el('perspective').listeners.change();
  assert.equal(app.el('perspective').value,'regional_spectator');assert.equal(app.el('perspective').disabled,false);
  assert.equal(app.el('last-seen').disabled,true);assert.equal(app.el('last-seen').checked,false);
});
test('startup guard does not unlock after a failed load merely because status recovers',async()=>{
  let recovered=false;const app=await historyApp('',{cache:null,fetchRoute:async path=>{
    if(path==='/api/status'&&recovered)return response({games:1});throw new Error('offline');
  }});for(const id of startupControls)assert.equal(app.el(id).disabled,true,id);
  assert.equal(app.writes.length,0);assert.equal(app.scheduled,0);recovered=true;await app.poll();
  for(const id of startupControls)assert.equal(app.el(id).disabled,true,id);
  assert.ok(!app.calls.some(path=>path.endsWith('/next')));
});
test('startup guard refuses invalid recordings and preserves disabled/error state',async()=>{
  const app=await historyApp('?contacts=last-seen',{cache:null,fetchRoute:async path=>{
    if(path==='/api/status')return response({games:1});if(path==='/api/region')return response({view:{version:'invalid'}});
    throw new Error('preparation unavailable');
  }});for(const id of startupControls)assert.equal(app.el(id).disabled,true,id);
  assert.equal(app.writes.length,0);assert.equal(app.scheduled,0);assert.match(app.el('notice').textContent,/preparation unavailable/);
  assert.equal(app.calls.filter(p=>p.endsWith('/next')).length,1);
});
for(const search of ['', '?contacts=last-seen'])test(`startup guard admits saved Orange playback without online new-match permission (${search||'default'})`,async()=>{
  const app=await historyApp(search,{offline:true,cache:{view:ownView({},'B'),round:1}});
  assert.equal(app.el('perspective').value,'B');assert.equal(app.el('play').disabled,false);assert.equal(app.el('perspective').disabled,false);
  assert.equal(app.el('next').disabled,true);assert.ok(app.writes.every(([k])=>k.endsWith('.contact-lab')===Boolean(search)));
  assert.equal(app.calls.filter(p=>p.endsWith('/next')).length,0);
});

test('replay phase survives a same-round view switch and resets for a new round',async()=>{
  const blue={view:ownView(),round:4};
  const orange={view:ownView({},'B'),round:4};
  const referee={...packet(),round:5};
  const app=await historyApp('',{fetchRoute:async path=>response({
    '/api/status':{games:1},'/api/region':blue,'/api/region/B':orange,
    '/api/region/regional_spectator':referee,
  }[path])});
  const e=app.el;
  e('history-phase').value='24';e('history-go').listeners.click();
  assert.equal(e('phase').textContent,'Phase 24 / 72');
  assert.equal(e('play').textContent,'Play');
  e('perspective').value='B';await e('perspective').listeners.change();
  assert.equal(e('perspective').value,'B');
  assert.equal(e('phase').textContent,'Phase 24 / 72');
  e('perspective').value='regional_spectator';await e('perspective').listeners.change();
  assert.equal(e('phase').textContent,'Phase 0 / 72');
  assert.ok(app.calls.every(path=>!path.endsWith('/next')));
});

test('production bars show admitted progress and disappear when the queue becomes hidden',async()=>{
  const referee={...packet(),round:1};
  const frame=referee.view.frames[2];
  frame.factories.B.queue=[{id:'B-job-0',kind:'scout',cost:6,started:1,ready_at:4}];
  frame.economy.B.available-=6;frame.economy.B.reserved+=6;
  const app=await historyApp('',{fetchRoute:async path=>response({
    '/api/status':{games:1},'/api/region':referee,'/api/region/A':{view:ownView(),round:1},
  }[path])});
  const e=app.el;
  e('history-phase').value='2';e('history-go').listeners.click();
  const [slots,job]=e('b-jobs').children;
  const [title,remaining,bar]=job.children;
  assert.equal(slots.textContent,'Production · 1 / 1 slots');
  assert.equal(title.textContent,'scout');
  assert.equal(remaining.textContent,'2 phases left');
  assert.equal(bar.max,3);assert.equal(bar.value,1);
  assert.equal(bar.attributes['aria-label'],'Orange scout production');
  e('perspective').value='A';await e('perspective').listeners.change();
  assert.equal(e('phase').textContent,'Phase 2 / 72');
  assert.equal(e('b-jobs').textContent,'Enemy production hidden');
  assert.equal(e('b-jobs').children.length,0);
});
