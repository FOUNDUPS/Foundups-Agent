import test from 'node:test';
import assert from 'node:assert/strict';
import {parseReplay,validateReplay,frameIndex,MAX_BYTES,VERSION} from '../src/replay_view.mjs';

function fixture(perspective='A'){
  const frame=(turn,ended)=>({turn,ended,winner:ended?'draw':null,scores:{A:0,B:0},units:[{id:'A0',team:'A',kind:'rover',x:.2,y:.5,hp:8,max_hp:8}],material:perspective==='referee'?{A:6,B:6}:6,events:[]});
  return {version:VERSION,perspective,ruleset:'layer-command-arena-1',horizon:2,objective:{x:.5,y:.5,radius:.1},frames:[frame(0,false),frame(1,true)],provenance:{input_sha256:perspective==='referee'?'a'.repeat(64):null,arena_sha256:'b'.repeat(64),exporter_sha256:'c'.repeat(64),verification:'OWNER_REPLAY_VERIFIED'}};
}

test('valid projection is detached and immutable; player fingerprint withheld',()=>{
  const source=fixture(),result=parseReplay(JSON.stringify(source));
  source.frames[0].units[0].hp=1;
  assert.equal(result.frames[0].units[0].hp,8);
  assert.ok(Object.isFrozen(result.frames[0].units[0]));
  assert.equal(result.provenance.input_sha256,null);
});
test('explicit referee view accepts all material and destroyed units',()=>{
  const source=fixture('referee');source.frames[0].units[0].hp=0;
  assert.equal(validateReplay(source).perspective,'referee');
});
test('extra hidden fields and player full-source fingerprint reject',()=>{
  const mutations=[x=>{x.seed=1;},x=>{x.frames[0].orders=[];},x=>{x.frames[0].units[0].audit={};},x=>{x.frames[0].material={A:6,B:7};},x=>{x.provenance.input_sha256='a'.repeat(64);}];
  for(const mutate of mutations){const value=fixture();mutate(value);assert.throws(()=>validateReplay(value));}
});
test('nonfinite/outside geometry, invalid health and changing identity reject',()=>{
  const mutations=[x=>{x.objective.radius=Infinity;},x=>{x.frames[0].units[0].x=-.1;},x=>{x.frames[0].units[0].y=NaN;},x=>{x.frames[0].units[0].hp=9;},x=>{x.frames[1].units[0].kind='armor';},x=>{x.frames[0].units.push({...x.frames[0].units[0]});}];
  for(const mutate of mutations){const value=fixture();mutate(value);assert.throws(()=>validateReplay(value));}
});
test('frame, version, terminal and event bounds reject malformed files',()=>{
  const mutations=[x=>{x.version='future';},x=>{x.frames[1].turn=3;},x=>{x.frames[1].winner=null;},x=>{x.frames[0].winner='A';},x=>{x.frames[0].events=[{}];},x=>{x.frames[0].events=['x'.repeat(301)];},x=>{x.frames=Array(62).fill(x.frames[0]);}];
  for(const mutate of mutations){const value=fixture();mutate(value);assert.throws(()=>validateReplay(value));}
});
test('untrusted event strings remain data; structural provenance is not authentication',()=>{
  const value=fixture();value.frames[0].events=['<img src=x onerror=alert(1)>'];
  assert.equal(validateReplay(value).frames[0].events[0],'<img src=x onerror=alert(1)>');
});
test('bounded JSON and playback endpoints',()=>{
  assert.throws(()=>parseReplay(' ' .repeat(MAX_BYTES+1)));
  assert.throws(()=>parseReplay('{bad json'));
  assert.equal(frameIndex(0,-1,2),0);assert.equal(frameIndex(1,1,2),1);assert.equal(frameIndex(1,-1,2),0);
  assert.throws(()=>frameIndex(0,Infinity,2));
});
test('terminal winner agrees with the public score',()=>{
  const value=fixture();value.frames[1].scores={A:8,B:0};value.frames[1].winner='B';
  assert.throws(()=>validateReplay(value));value.frames[1].winner='draw';
  assert.throws(()=>validateReplay(value));value.frames[1].winner='A';
  assert.equal(validateReplay(value).frames[1].winner,'A');
});
