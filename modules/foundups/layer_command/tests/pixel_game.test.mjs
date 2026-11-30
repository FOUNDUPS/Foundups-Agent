import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,existsSync} from 'node:fs';
import vm from 'node:vm';
import {spectator,world,positions,alive,FIELD,TEAM,skipEmptyTail} from '../frontend/game/pixel.mjs';
const player=JSON.parse(readFileSync(new URL('../frontend/replay/sample.json',import.meta.url),'utf8'));
test('pixel spectator refuses limited team view and accepts explicit full view',()=>{
  assert.throws(()=>spectator({view:player}));
  const full=structuredClone(player);full.perspective='referee';full.provenance.input_sha256='a'.repeat(64);
  for(const f of full.frames)f.material={A:6,B:6};
  assert.equal(spectator({view:full}).perspective,'referee');
  full.seed='private';assert.throws(()=>spectator({view:full}));
});
test('both-team movement is interpolated without altering source or snapping world coordinates',()=>{
  const a={units:[{id:'A0',team:'A',x:.1,y:.2,hp:4},{id:'B0',team:'B',x:.9,y:.8,hp:0}]};
  const b={units:[{...a.units[0],x:.3,y:.4},a.units[1]]};
  assert.equal(alive(a,'A'),1);assert.equal(alive(a,'B'),0);
  const mid=positions(a,b,.5);assert.ok(Math.abs(mid[0].x-.2)<1e-10);assert.equal(a.units[0].x,.1);
  assert.equal(positions(a,b,2)[0].x,.3);assert.equal(positions(a,b,-1)[0].x,.1);
  assert.deepEqual(world(0,0),[FIELD.x,FIELD.y]);assert.notEqual(world(.12345,.5)[0]%1,0);assert.notEqual(TEAM.A,TEAM.B);
});
test('pixel offline shell assets exist and API calls remain network-owned',async()=>{
  const handlers={};let shell=[],pending,responded=0;
  const self={location:{href:'http://127.0.0.1:8768/frontend/game/sw.js'},addEventListener:(n,f)=>{handlers[n]=f;},skipWaiting:async()=>{},clients:{claim:async()=>{}}};
  const caches={open:async()=>({addAll:async s=>{shell=s;},match:async()=>null}),keys:async()=>[],delete:async()=>{}};
  vm.runInNewContext(readFileSync(new URL('../frontend/game/sw.js',import.meta.url),'utf8'),{self,caches,URL,fetch:async()=>({})});
  handlers.install({waitUntil:p=>{pending=p;}});await pending;
  for(const url of shell)assert.ok(existsSync(new URL('../'+new URL(url).pathname.slice(1),import.meta.url)));
  for(const path of ['/api/status','/api/spectator','/api/spectator/next'])handlers.fetch({request:{method:'GET',url:'http://127.0.0.1:8768'+path},respondWith:()=>{responded++;}});
  assert.equal(responded,0);
});
test('empty static tails fast-forward only when no later game information changes',()=>{
  const f={units:[{id:'A0',hp:0,x:.2,y:.4}],scores:{A:0,B:0},material:{A:0,B:0},events:[]};
  const v={frames:[structuredClone(f),structuredClone(f),{...structuredClone(f),ended:true,winner:'draw'}]};
  assert.equal(skipEmptyTail(v,0),2);
  v.frames[1].units[0].hp=1;assert.equal(skipEmptyTail(v,0),0);v.frames[1].units[0].hp=0;
  v.frames[1].scores.A=1;assert.equal(skipEmptyTail(v,0),0);v.frames[1].scores.A=0;
  v.frames[1].events=['A0 ENGAGE: damage 1'];assert.equal(skipEmptyTail(v,0),0);
});
