import test from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import {readFileSync,existsSync} from 'node:fs';
const source=readFileSync(new URL('../frontend/replay/sw.js',import.meta.url),'utf8');
function worker(){
  const handlers={},requests=[],deleted=[];let shell=[];
  const caches={open:async()=>({addAll:async urls=>{shell=urls;},match:async url=>({cached:url})}),keys:async()=>['layer-command-local-game-old','layer-command-local-game-v2','layer-command-signal-atlas-geographic-v4'],delete:async key=>{deleted.push(key);}};
  const self={location:{href:'http://127.0.0.1:8768/frontend/replay/sw.js'},addEventListener:(name,fn)=>{handlers[name]=fn;},skipWaiting:async()=>{},clients:{claim:async()=>{}}};
  vm.runInNewContext(source,{self,caches,URL,fetch:async req=>{requests.push(req);return {};}});
  return {handlers,requests,deleted,get shell(){return shell;}};
}
test('offline worker never intercepts APIs, POSTs or unlisted files',async()=>{
  const w=worker();let handled=0,result;
  const invoke=(url,method='GET')=>w.handlers.fetch({request:{method,url},respondWith:p=>{handled++;result=p;}});
  invoke('http://127.0.0.1:8768/api/status');invoke('http://127.0.0.1:8768/api/showcase');invoke('http://127.0.0.1:8768/api/next','POST');invoke('http://127.0.0.1:8768/.env');assert.equal(handled,0);
  invoke('http://127.0.0.1:8768/frontend/replay/?live=1');assert.equal(handled,1);
  assert.equal((await result).cached,'http://127.0.0.1:8768/frontend/replay/');
});
test('offline assets exist and activation preserves the separate atlas cache',async()=>{
  const w=worker();let pending;
  w.handlers.install({waitUntil:p=>{pending=p;}});await pending;
  for(const url of w.shell){const path=new URL(url).pathname.replace(/^\//,'');assert.ok(existsSync(new URL('../'+path,import.meta.url)),path);}
  w.handlers.activate({waitUntil:p=>{pending=p;}});await pending;
  assert.deepEqual(w.deleted,['layer-command-local-game-old']);
});
