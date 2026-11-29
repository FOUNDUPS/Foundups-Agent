import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {reset,step,observe,scoutPolicy,contains,VERSION,LIMIT,SPEED} from '../src/map_demo.mjs';
const geo=JSON.parse(readFileSync(new URL('../frontend/data/world-countries.geojson',import.meta.url),'utf8'));geo.version='test-pinned-natural-earth';
const start=seed=>reset(seed,geo),run=(seed,n)=>{let s=start(seed);for(let i=0;i<n;i++)s=step(s);return s;};
const packet=(footprints,contacts=[],observed_at=1,delivered_at=8)=>({team:'A',source:'orbital',footprints,contacts,observed_at,delivered_at});
const circle=(p,r=0.09)=>({shape:'circle',x:p.x,y:p.y,r});
test('pinned geography and seed reproduce a regional continuous run',()=>{
  assert.deepEqual(run('same',60),run('same',60));const regions=new Set(Array.from({length:25},(_,i)=>start(`seed-${i}`).region.id));assert.ok(regions.size>8);
  const s=start('bounds'),b=s.region.bounds;assert.ok(b.east>b.west&&b.north>b.south);assert.equal(s.region.geography_version,'test-pinned-natural-earth');assert.equal(s.version,VERSION);
  assert.equal('terrain'in s,false);assert.equal('cells'in observe(s,'A'),false);
});
test('missing geography and legacy grid states are rejected explicitly',()=>{
  assert.throws(()=>reset('no-source'),/dataset unavailable/);assert.throws(()=>reset('empty',{type:'FeatureCollection',features:[]}),/no eligible/);
  assert.throws(()=>step({version:'map-demo-1'}),/Unsupported/);assert.throws(()=>observe({version:'map-demo-1'},'A'),/Unsupported/);
});
test('degenerate and dateline-spanning bounds are excluded from anchor selection',()=>{
  const feature=(name,coords)=>({type:'Feature',properties:{ADMIN:name},geometry:{type:'Polygon',coordinates:[coords]}});
  const g={type:'FeatureCollection',features:[feature('bad',[[-179,0],[179,0],[179,4],[-179,0]]),feature('flat',[[1,1],[1,1],[1,1]]),feature('valid',[[10,10],[14,10],[14,14],[10,14],[10,10]])]};
  assert.equal(reset('selection',g).region.name,'valid');
});
test('step and observations never mutate or alias authoritative input',()=>{
  const s=start('purity'),snapshot=structuredClone(s);step(s);assert.deepEqual(s,snapshot);const o=observe(s,'A');o.own_scout.x=99;o.region.bounds.west=99;assert.deepEqual(s,snapshot);
});
test('own projection excludes hidden locations, seed, schedules, tombstones and pending reports',()=>{
  const s=run('privacy',6),old=observe(s,'A'),changed=structuredClone(s);changed.seed='hidden';changed.teams.B.scout.x=0.999;changed.teams.B.loss_turns=[1];changed.pending.push({secret:true});
  assert.deepEqual(observe(changed,'A'),old);for(const key of ['seed','pending','teams','identities','memory'])assert.equal(key in old,false);assert.throws(()=>observe(s,'Z'));
});
test('orbital payload is frozen at6, pending privately until8, and retains its observation time',()=>{
  let s=run('delay',6);const captured=structuredClone(s.pending.find(p=>p.team==='A').contacts);assert.equal(observe(s,'A').reports.length,0);s=step(s);assert.equal(observe(s,'A').reports.length,0);s=step(s);
  const r=observe(s,'A').reports[0];assert.equal(r.observed_at,6);assert.equal(r.delivered_at,8);assert.equal(r.contacts,captured.length);assert.equal(s.turn-r.observed_at,2);
});
test('local coverage is a bounded circle, not a whole nation',()=>{
  const s=start('footprint'),o=observe(s,'A');assert.ok(o.coverage.every(f=>f.shape==='circle'));assert.equal(o.coverage.some(f=>contains(f,{x:1,y:1})),false);
  assert.equal(contains({shape:'circle',x:0.5,y:0.5,r:0.1},{x:0.59,y:0.59}),false);
});
test('newer negative footprint blocks an old contact inside it, without covering the entire region',()=>{
  let s=run('negative',7);const p=s.ground[0];s.pending.push(packet([{shape:'rect',x:0,y:0,width:1,height:1}],[{id:'ghost',kind:'scout',x:p.x,y:p.y}],7));s=step(s);
  assert.equal(observe(s,'A').contacts.some(c=>c.id==='ghost'),false);
});
test('local negative footprint does not clear a delayed point outside its area',()=>{
  let s=run('outside',7);s.pending.push(packet([circle({x:0.99,y:0.99},0.005)],[{id:'outside',kind:'scout',x:0.99,y:0.99}],7));s=step(s);
  assert.equal(observe(s,'A').contacts.some(c=>c.id==='outside'),true);
});
test('first exact-time/source empty footprint blocks a later tied sighting',()=>{
  let s=run('exact-tie',7);const footprint=circle({x:0.99,y:0.99},0.005);s.pending.push(packet([footprint],[],7),packet([footprint],[{id:'ghost',kind:'scout',x:0.99,y:0.99}],7));s=step(s);
  assert.equal(observe(s,'A').contacts.some(c=>c.id==='ghost'),false);
});
test('sampled local footprints and pending payloads do not alias moving units',()=>{
  let s=start('frozen');const before=structuredClone(s.memory.A.evidence);s.teams.A.scout.x=0.99;assert.deepEqual(s.memory.A.evidence,before);
  s=run('frozen',6);const pending=structuredClone(s.pending);s.teams.B.scout.x=0.99;s.ground[1].y=0.99;assert.deepEqual(s.pending,pending);
});
test('newer cleared identity prevents old resurrection at another unobserved position',()=>{
  let s=run('identity',7);const p=s.ground[0];s.memory.A.contacts['B-ground']={id:'B-ground',kind:'ground',x:p.x,y:p.y,observed_at:7,delivered_at:7,source:'local'};
  s.pending.push(packet([circle({x:0.99,y:0.99})],[{id:'B-ground',kind:'ground',x:0.99,y:0.99}]));s=step(s);assert.equal(observe(s,'A').contacts.some(c=>c.id==='B-ground'),false);
});
test('equal-turn local evidence beats an orbital ghost at the same point',()=>{
  let s=run('priority',7);const p=s.ground[0];s.pending.push(packet([circle(p)],[{id:'ghost',kind:'scout',x:p.x,y:p.y}],8,8));s=step(s);assert.equal(observe(s,'A').contacts.some(c=>c.id==='ghost'),false);
});
test('older empty footprint cannot delete a newer contact',()=>{
  let s=run('old-empty',7);s.memory.A.contacts.latest={id:'latest',kind:'scout',x:0.99,y:0.99,observed_at:7,delivered_at:7,source:'local'};
  s.pending.push(packet([circle({x:0.99,y:0.99})]));s=step(s);assert.equal(observe(s,'A').contacts.some(c=>c.id==='latest'),true);
});
test('finite reserve ledger conserves three scouts and still advances after exhaustion',()=>{
  let s=start('ledger');for(let i=0;i<=60;i++){for(const team of ['A','B']){const o=observe(s,team);assert.equal(Number(o.own_scout.active)+o.reserves+o.losses,3);}s=step(s);}
  for(const team of ['A','B']){const o=observe(s,team);assert.equal(o.reserves,0);assert.equal(o.replacements,2);assert.equal(o.losses,3);assert.equal(o.own_scout.active,false);}assert.equal(s.turn,60);
});
test('policies take only own projection and move continuously within Euclidean budget',()=>{
  let s=start('motion');let diagonal=false;for(let i=0;i<60;i++){for(const team of ['A','B']){const o=observe(s,team),p=scoutPolicy(o);assert.deepEqual(p,scoutPolicy(structuredClone(o)));assert.ok(Math.hypot(p.dx,p.dy)<=SPEED+1e-12);if(p.dx&&p.dy)diagonal=true;}s=step(s);for(const team of ['A','B']){const p=s.teams[team].scout;assert.ok(p.x>=0&&p.x<=1&&p.y>=0&&p.y<=1);}}assert.equal(diagonal,true);
});
test('state is terminal at60 and further steps remain identical',()=>{const s=run('end',70);assert.equal(s.turn,LIMIT);assert.equal(observe(s,'A').ended,true);assert.deepEqual(step(s),s);});
