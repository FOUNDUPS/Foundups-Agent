import {TEAM,unit,FIELD,world} from '../game/pixel.mjs';
export const VERSION='layer-command-production-view-1',MAX_BYTES=2097152;
const check=(ok)=>{if(!ok)throw new Error('Invalid public production recording.');};
const keys=(v,k)=>v!==null&&typeof v==='object'&&!Array.isArray(v)&&[Object.prototype,null].includes(Object.getPrototypeOf(v))&&Object.keys(v).sort().join('|')===[...k].sort().join('|');
const integer=(v,min=0,max=100000)=>Number.isSafeInteger(v)&&v>=min&&v<=max;
const names=['arena.py','region.py','construction.py','shared_economy.py','experiment.py','replay_export.py','campaign.py','production_export.py'];
const specs={squad:[10,4],drone_team:[10,4],scout:[6,3],screen:[8,4],armor:[24,9],battery:[18,7],protected_scout:[22,8]};
export function parseProduction(input){
  const text=typeof input==='string'?input:JSON.stringify(input);check(new TextEncoder().encode(text).length<=MAX_BYTES);
  const v=JSON.parse(text);check(keys(v,['version','source_format','scope','perspective','horizon','completed_phases','terminal','auxiliary_capacity','frames','provenance']));
  check(v.version===VERSION&&v.source_format==='layer-command-shared-production-1'&&v.scope==='PUBLIC_PRODUCTION_TRACE'&&['A','B','spectator'].includes(v.perspective)&&v.horizon===72&&integer(v.completed_phases,0,72)&&v.terminal===(v.completed_phases===72)&&v.auxiliary_capacity==='HANDOFF_ONLY');
  check(keys(v.provenance,['verification','source_hashes','input_sha256'])&&v.provenance.verification==='OWNER_REPLAY_VERIFIED'&&v.provenance.input_sha256===null&&keys(v.provenance.source_hashes,names)&&Object.values(v.provenance.source_hashes).every(h=>typeof h==='string'&&/^[a-f0-9]{64}$/.test(h)));
  check(Array.isArray(v.frames)&&v.frames.length===v.completed_phases+1);const teams=v.perspective==='spectator'?['A','B']:[v.perspective];const seen=new Map();
  for(const [i,f]of v.frames.entries()){
    check(keys(f,['tick','teams'])&&f.tick===i&&keys(f.teams,teams));
    for(const t of teams){const p=f.teams[t],prefix=t+'-';
      check(keys(p,['economy','base_level','unit_queue','sites','placements','ready_slots','ready_events']));
      const e=p.economy;check(keys(e,['initial','earned','available','reserved','spent'])&&Object.values(e).every(n=>integer(n))&&e.initial===60&&e.earned===2*i&&e.initial+e.earned===e.available+e.reserved+e.spent);
      check(integer(p.base_level,1,3)&&Array.isArray(p.unit_queue)&&p.unit_queue.length<=p.base_level&&Array.isArray(p.sites)&&p.sites.length<=2&&Array.isArray(p.ready_events));
      const ids=new Set(),placements=new Set();let reserved=0;
      for(const j of p.unit_queue){check(keys(j,['id','kind','cost','started','ready_at'])&&typeof j.id==='string'&&new RegExp('^'+t+'-job-[0-9]{1,2}$').test(j.id)&&!ids.has(j.id));
        const spec=j.kind==='upgrade'?[24*p.base_level,6*p.base_level]:specs[j.kind];check(spec&&j.cost===spec[0]&&integer(j.started,0,i-1)&&j.ready_at===j.started+spec[1]&&j.ready_at>i);ids.add(j.id);reserved+=j.cost;}
      for(const j of p.sites){check(keys(j,['id','team','socket','cost','started','ready_at','status'])&&j.team===t&&typeof j.id==='string'&&new RegExp('^'+t+'-site-[0-9]{1,2}$').test(j.id)&&!ids.has(j.id)&&[prefix+'annex-1',prefix+'annex-2'].includes(j.socket)&&!placements.has(j.socket)&&j.cost===24&&integer(j.started,0,i-1)&&j.ready_at===j.started+6&&j.status===(i>=j.ready_at?'ready':'building'));ids.add(j.id);placements.add(j.socket);if(j.status==='building')reserved+=24;}
      check(e.reserved===reserved&&e.spent>=24*p.sites.filter(j=>j.status==='ready').length&&p.ready_slots===p.sites.filter(j=>j.status==='ready').length);
      check(keys(p.placements,[prefix+'annex-1',prefix+'annex-2']));for(const n of [1,2]){const q=p.placements[prefix+'annex-'+n];check(keys(q,['team','region','x','y'])&&q.team===t&&q.region===(t==='A'?'west':'east')&&q.x===(t==='A'?.1:.9)&&q.y===(n===1?.35:.65));}
      const expected=p.sites.filter(j=>j.status==='ready'&&j.ready_at===i);check(p.ready_events.length===expected.length);
      for(const event of p.ready_events)check(keys(event,['team','site_id','slots','available_from'])&&event.team===t&&event.slots===1&&event.available_from===i+1&&expected.some(j=>j.id===event.site_id));
      if(i===0)check(p.base_level===1&&p.unit_queue.length===0&&p.sites.length===0&&e.available===60&&e.reserved===0&&e.spent===0);
      else{const prior=v.frames[i-1].teams[t];check(p.base_level>=prior.base_level&&p.base_level<=prior.base_level+Number(prior.unit_queue.some(j=>j.kind==='upgrade'&&j.ready_at===i))&&e.spent>=prior.economy.spent);for(const j of prior.sites.filter(j=>j.status==='ready'))check(p.sites.some(now=>JSON.stringify(now)===JSON.stringify(j)));}
      for(const j of [...p.unit_queue,...p.sites]){const signature=JSON.stringify({...j,status:undefined}),old=seen.get(j.id);if(old){check(old.signature===signature&&old.last===i-1);}seen.set(j.id,{signature,last:i});}
    }
  }
  return v;
}
export async function readProductionFile(file){check(file&&integer(file.size,0,MAX_BYTES)&&typeof file.text==='function');return parseProduction(await file.text());}
export function renderProduction(ctx,view,index){
  const f=view.frames[Math.max(0,Math.min(view.completed_phases,Math.trunc(index)))];ctx.imageSmoothingEnabled=false;ctx.fillStyle='#14271e';ctx.fillRect(0,0,512,384);
  for(let y=24;y<360;y+=16)for(let x=12;x<500;x+=16){ctx.fillStyle=(x+y)%48?'#1b3023':'#203829';ctx.fillRect(x,y,14,14);}
  ctx.font='bold 10px monospace';ctx.textAlign='center';ctx.fillStyle='#b6c7a3';ctx.fillText('PRODUCTION LAB · SAVED PUBLIC REPLAY',256,18);
  for(const [t,p]of Object.entries(f.teams)){
    const x=t==='A'?130:382,color=TEAM[t];ctx.fillStyle=color;ctx.fillText(t==='A'?'BLUE WORKS':'ORANGE WORKS',x,48);
    const building=(cx,cy,ready,progress)=>{ctx.fillStyle='#0c1d17';ctx.fillRect(cx-29,cy-21,58,43);ctx.fillStyle=ready?color:'#5d7258';ctx.fillRect(cx-25,cy-15,50,32);ctx.fillStyle=ready?'#e0d5aa':'#7d8e6a';ctx.fillRect(cx-27,cy-20,54,7);ctx.fillStyle='#182d23';for(let n=0;n<3;n++)ctx.fillRect(cx-19+n*16,cy-8,8,10);ctx.fillRect(cx-5,cy+4,10,13);if(!ready){ctx.fillStyle='#324733';ctx.fillRect(cx-25,cy+25,50,5);ctx.fillStyle=color;ctx.fillRect(cx-25,cy+25,50*progress,5);}};
    building(x,100,true,1);ctx.fillStyle='#dbe3c7';ctx.fillText('BASE L'+p.base_level,x,140);ctx.fillStyle=color;ctx.fillText(p.economy.available+' CREDITS',x,160);
    for(const n of [1,2]){const sx=x+(n===1?-42:42),job=p.sites.find(j=>j.socket===t+'-annex-'+n);if(job){building(sx,235,job.status==='ready',(f.tick-job.started)/6);ctx.fillStyle=color;ctx.fillText(job.status==='ready'?'READY':'BUILD '+(job.ready_at-f.tick),sx,275);}else{ctx.strokeStyle='#547055';ctx.strokeRect(sx-24,215,48,36);ctx.fillStyle='#789075';ctx.fillText('SITE '+n,sx,275);}}
    p.unit_queue.forEach((j,n)=>{const [wx,wy]=[(x-30+n*30-FIELD.x)/FIELD.size,(190-FIELD.y)/FIELD.size];unit(ctx,{x:wx,y:wy,kind:j.kind==='upgrade'?'rover':j.kind,team:t,hp:1,max_hp:1},0,false,false);});
    ctx.fillStyle='#a8b99b';ctx.font='9px monospace';ctx.fillText(p.ready_slots+' COMPLETED SITE SLOTS',x,315);ctx.fillText('HANDOFF ONLY · BASE QUEUE '+p.unit_queue.length+'/'+p.base_level,x,333);ctx.font='bold 10px monospace';
  }
  ctx.fillStyle='#dce5c8';ctx.fillText('PHASE '+f.tick+' / '+view.completed_phases,256,367);
}
