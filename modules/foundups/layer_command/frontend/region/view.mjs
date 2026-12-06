import {world,FIELD,TEAM,terrain,positions,unit} from '../game/pixel.mjs';
export const VERSION='layer-command-region-2';
const kinds=['squad','drone_team','scout','screen','armor','battery','protected_scout'],air=['scout','screen','protected_scout'];
const exact=(v,keys)=>v&&typeof v==='object'&&Object.keys(v).sort().join('|')===[...keys].sort().join('|');
export function parse(packet){
  const view=packet?.view;
  if(!exact(view,['version','perspective','frames','catalog','policy_source'])||view.version!==VERSION||!['A','B','regional_spectator'].includes(view.perspective)||!Array.isArray(view.frames)||view.frames.length!==73||!['LOCAL_QWEN_CANDIDATES','SCRIPTED_REFERENCE','HUMAN_COACHED_PLAN'].includes(view.policy_source))throw new Error('Unsupported regional recording.');
  const teams=view.perspective==='regional_spectator'?['A','B']:[view.perspective];
  if(!exact(view.catalog,kinds)||Object.values(view.catalog).some(s=>!['vision','air_vision'].every(k=>Number.isFinite(s[k])&&s[k]>=0&&s[k]<=1)))throw new Error('Invalid sensor catalogue.');
  for(const [i,f]of view.frames.entries()){
    if(!exact(f,['version','tick','horizon','ended','winner','units','scores','sectors','factories','economy','capabilities','events'])||f.version!==VERSION||f.tick!==i||f.horizon!==72||f.ended!==(i===72)||!Array.isArray(f.units)||f.units.length>96||f.sectors?.length!==11||!exact(f.economy,teams)||!exact(f.factories,teams)||!exact(f.capabilities,teams))throw new Error('Invalid regional frame.');
    for(const t of teams){const e=f.economy?.[t],factory=f.factories?.[t];if(!e||!factory||!Number.isInteger(f.scores?.[t])||f.scores[t]<0||!Number.isInteger(factory.level)||factory.level<1||factory.level>3||!Array.isArray(factory.queue)||factory.queue.length>factory.level)throw new Error('Invalid economy.');
      if(['initial','earned','available','reserved','spent'].some(k=>!Number.isSafeInteger(e[k])||e[k]<0)||e.initial+e.earned!==e.available+e.reserved+e.spent||e.reserved!==factory.queue.reduce((n,j)=>n+j.cost,0))throw new Error('Invalid credit conservation.');
      for(const job of factory.queue)if(typeof job.id!=='string'||!['upgrade',...kinds].includes(job.kind)||!Number.isSafeInteger(job.started)||!Number.isSafeInteger(job.ready_at)||job.started>i||job.ready_at<=i)throw new Error('Invalid production job.');
      const c=f.capabilities[t];if(!exact(c,['crews','control_slots','active','standby'])||!exact(c.active,air)||[c.crews,c.control_slots,c.standby,...Object.values(c.active)].some(n=>!Number.isInteger(n)||n<0||n>36)||c.control_slots!==2*c.crews)throw new Error('Invalid capabilities.');}
    const ids=new Set();for(const u of f.units){const own=teams.includes(u.team),keys=['id','team','kind','x','y','hp','max_hp',...(own?['mission','operator_id']:[])];if(!exact(u,keys)||typeof u.id!=='string'||!u.id.startsWith(u.team)||ids.has(u.id)||!['A','B'].includes(u.team)||!kinds.includes(u.kind)||![u.x,u.y].every(n=>Number.isFinite(n)&&n>=0&&n<=1)||!Number.isInteger(u.hp)||!Number.isInteger(u.max_hp)||u.hp<0||u.hp>u.max_hp)throw new Error('Invalid regional unit.');ids.add(u.id);}
    for(const s of f.sectors)if(typeof s.id!=='string'||typeof s.name!=='string'||s.name.length>64||!Array.isArray(s.center)||s.center.length!==2||s.center.some(n=>!Number.isFinite(n)||n<0||n>1)||!Array.isArray(s.polygon)||s.polygon.length<3||s.polygon.length>12||s.polygon.some(p=>!Array.isArray(p)||p.length!==2||p.some(n=>!Number.isFinite(n)||n<0||n>1))||![null,'A','B'].includes(s.owner)||![null,'A','B'].includes(s.home)||![null,'A','B'].includes(s.claim)||!Number.isInteger(s.progress)||s.progress<0||s.progress>2||typeof s.contested!=='boolean'||!exact(s.coverage,teams)||teams.some(t=>!Number.isInteger(s.coverage[t])||s.coverage[t]<0||s.coverage[t]>2))throw new Error('Invalid district.');
    if(!Array.isArray(f.events)||f.events.length>100||f.events.some(e=>typeof e!=='string'||e.length>200))throw new Error('Invalid regional events.');
  }
  return structuredClone(view);
}
export function contactHistory(view,index,ttl){
  // Display-only query over parse(packet) output. A stale marker grants no sensing or orders.
  if(view?.version!==VERSION||!['A','B'].includes(view.perspective)||!Array.isArray(view.frames)||
      !Number.isSafeInteger(index)||index<0||index>72||index>=view.frames.length||
      !Number.isSafeInteger(ttl)||ttl<1||ttl>12)throw new Error('Invalid own-view contact query.');
  const seen=new Map(),team=view.perspective;
  for(let tick=0;tick<=index;tick++){
    const f=view.frames[tick];
    if(f?.version!==VERSION||f.tick!==tick||!Array.isArray(f.units)||f.units.length>96)throw new Error('Invalid contact clock.');
    const ids=new Set();
    for(const u of f.units){
      if(u.team===team)continue;
      if(!exact(u,['id','team','kind','x','y','hp','max_hp'])||!['A','B'].includes(u.team)||typeof u.id!=='string'||
          !new RegExp('^'+u.team+'[0-9]{1,2}$').test(u.id)||ids.has(u.id)||!kinds.includes(u.kind)||
          ![u.x,u.y].every(n=>Number.isFinite(n)&&n>=0&&n<=1)||!Number.isInteger(u.hp)||
          !Number.isInteger(u.max_hp)||u.hp<=0||u.hp>u.max_hp)throw new Error('Invalid detected contact.');
      ids.add(u.id);seen.set(u.id,{id:u.id,team:u.team,kind:u.kind,x:u.x,y:u.y,hp:u.hp,max_hp:u.max_hp,observed_at:tick,delivered_at:tick});
    }
  }
  return {version:'layer-command-contact-history-1',team,tick:index,ttl,contacts:[...seen.values()]
    .filter(c=>index-c.observed_at<ttl).sort((a,b)=>a.id<b.id?-1:a.id>b.id?1:0)
    .map(c=>({...c,age:index-c.observed_at,expires_at:c.observed_at+ttl,status:c.observed_at===index?'CURRENT_CONTACT':'LAST_SEEN_MARKER'}))};
}
export function createTerrain(){const bg=document.createElement('canvas');bg.width=512;bg.height=384;terrain(bg.getContext('2d'),{flags:false});return bg;}
export function historyLabelLayout(view,index,ttl){
  const stale=contactHistory(view,index,ttl).contacts.filter(c=>c.status==='LAST_SEEN_MARKER'),f=view.frames[index];
  const overlap=(a,b)=>a.x<b.x+b.w+1&&a.x+a.w+1>b.x&&a.y<b.y+b.h+1&&a.y+a.h+1>b.y;
  const obstacles=f.sectors.map(s=>{const [x,y]=world(...s.center),w=Math.max(80,s.name.length*4.5);return {x:x-w/2,y:y-26,w,h:23};});
  for(const u of f.units.filter(u=>u.hp>0)){const [x,y]=world(u.x,u.y),speed=view.catalog[u.kind].speed;
    const motion=u.team===view.perspective&&Number.isFinite(speed)?Math.max(0,Math.min(1,speed))*FIELD.size:0;
    obstacles.push({x:x-13-motion,y:y-15-motion,w:26+2*motion,h:28+2*motion});}
  const markers=stale.map(c=>{const [x,y]=world(c.x,c.y);return {x:x-8,y:y-8,w:16,h:16};});
  const placed=[],inside=b=>b.x>=FIELD.x+2&&b.y>=FIELD.y+2&&b.x+b.w<=FIELD.x+FIELD.size-2&&b.y+b.h<=FIELD.y+FIELD.size-2;
  return stale.map((c,i)=>{
    const [x,y]=world(c.x,c.y),lines=[`LAST SEEN ${c.age}p`,`EXPIRES P${c.expires_at}`],w=Math.max(...lines.map(s=>s.length))*3.8+4,h=16;
    const blocked=b=>[...obstacles,...markers,...placed].some(o=>overlap(b,o));let box=null,compact=false,crowded=false;
    for(const gap of [13,29,45]){
      const candidates=[{x:x-w/2,y:y-gap-h},{x:x+gap,y:y-h/2},{x:x-w/2,y:y+gap},{x:x-gap-w,y:y-h/2},
        {x:x+gap,y:y-gap-h},{x:x-gap-w,y:y+gap},{x:x-gap-w,y:y-gap-h},{x:x+gap,y:y+gap}];
      box=candidates.map(p=>({...p,w,h})).find(b=>inside(b)&&!blocked(b));if(box)break;
    }
    if(!box){compact=true;const width=(`LAST ${c.age}p P${c.expires_at}`).length*3.2+4;
      const slots=[4,FIELD.x+FIELD.size+14].flatMap(left=>Array.from({length:54},(_,row)=>({x:left,y:3+row*7,w:width,h:6})));
      box=slots.find(b=>!blocked(b));
      if(!box){box=slots.find(b=>!placed.some(o=>overlap(b,o)));crowded=true;}
      if(!box)throw new Error('Contact label capacity exceeded.');
    }
    placed.push(box);return {contact:c,anchor:{x,y},box,lines,compact,crowded};
  });
}
export function renderContactHistory(ctx,view,index,ttl){
  const labels=historyLabelLayout(view,index,ttl);
  ctx.save();ctx.strokeStyle='#dcc88e';ctx.fillStyle='#dcc88e';ctx.lineWidth=1;ctx.setLineDash([2,2]);
  for(const item of labels){const {contact:c,anchor:{x,y},box:b}=item;ctx.strokeRect(x-7,y-7,14,14);
    ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(Math.max(b.x,Math.min(x,b.x+b.w)),Math.max(b.y,Math.min(y,b.y+b.h)));ctx.stroke();
    ctx.font=item.compact?'5px monospace':'6px monospace';ctx.textAlign='left';
    if(item.compact)ctx.fillText(`LAST ${c.age}p P${c.expires_at}`,b.x+2,b.y+5);
    else{ctx.fillText(item.lines[0],b.x+2,b.y+6);ctx.fillText(item.lines[1],b.x+2,b.y+13);}}
  ctx.restore();return labels.length;
}
export function render(ctx,bg,view,index,part,time,{lastSeenTtl=null}={}){
  const f=view.frames[index],next=view.frames[Math.min(index+1,72)];ctx.imageSmoothingEnabled=false;ctx.drawImage(bg,0,0);
  for(const s of f.sectors){ctx.beginPath();for(const [i,p]of s.polygon.entries()){const [x,y]=world(...p);i?ctx.lineTo(x,y):ctx.moveTo(x,y);}ctx.closePath();ctx.fillStyle=s.owner?(s.owner==='A'?'#69bcda25':'#e5a56c25'):'#a3b1730b';ctx.fill();ctx.strokeStyle=s.contested?'#cbbd82':'#657853';ctx.lineWidth=s.contested?2:1;ctx.stroke();
    const [x,y]=world(...s.center);ctx.font='7px monospace';ctx.textAlign='center';ctx.fillStyle='#c0caa8';ctx.fillText(s.name.toUpperCase(),x,y-18);
    if(s.home===null){ctx.font='6px monospace';ctx.fillStyle=s.owner?TEAM[s.owner]:'#c0caa8';ctx.fillText(s.contested?'CONTESTED':s.claim?`${s.claim==='A'?'BLUE':'ORANGE'} ${s.progress}/3`:s.owner?`${s.owner==='A'?'BLUE':'ORANGE'} CONTROL`:'UNCLAIMED',x,y-9);}
  }
  // Decorative settlements and paths carry no physics or targeting meaning.
  ctx.strokeStyle='#66704a';ctx.setLineDash([2,3]);for(const y of [.15,.48,.85]){ctx.beginPath();ctx.moveTo(...world(.1,y));ctx.lineTo(...world(.9,y));ctx.stroke();}ctx.setLineDash([]);
  for(const [x,y]of [[.36,.12],[.65,.20],[.38,.52],[.63,.43],[.37,.82],[.66,.9]]){const [px,py]=world(x,y);ctx.fillStyle='#6e7453';ctx.fillRect(px,py,8,6);ctx.fillStyle='#a08e64';ctx.fillRect(px-1,py-2,10,3);}
  for(const team of ['A','B']){const [x,y]=world(team==='A'?.08:.92,.48);ctx.fillStyle='#152d21';ctx.fillRect(x-14,y-9,28,23);ctx.fillStyle=TEAM[team];ctx.fillRect(x-12,y-7,24,17);ctx.fillStyle='#344c35';ctx.fillRect(x-5,y-2,10,12);ctx.fillStyle='#c9c7a1';if(f.factories[team]){for(let n=0;n<f.factories[team].level;n++)ctx.fillRect(x-11+n*8,y-14,4,9);}else ctx.fillText('?',x,y-12);}
  const old=view.frames[Math.max(0,index-1)],own=view.perspective==='regional_spectator'?['A','B']:[view.perspective];
  for(const sensor of f.units.filter(u=>own.includes(u.team)&&u.hp>0&&air.includes(u.kind)&&u.operator_id!==null)){
    const [x,y]=world(sensor.x,sensor.y);ctx.beginPath();ctx.arc(x,y,view.catalog[sensor.kind].air_vision*FIELD.size,0,Math.PI*2);ctx.fillStyle=sensor.team==='A'?'#78c9ef0c':'#f5aa670c';ctx.fill();ctx.strokeStyle=TEAM[sensor.team]+'65';ctx.lineWidth=.5;ctx.stroke();}
  // Contacts remain at the last admitted current frame: never interpolate hidden future positions.
  const visible=positions(f,next,part).map(u=>own.includes(u.team)?u:f.units.find(p=>p.id===u.id));
  for(const u of visible.sort((a,b)=>a.y-b.y)){const prior=old.units.find(p=>p.id===u.id);unit(ctx,u,time,false,part<.4&&prior&&prior.hp>u.hp);}
  const markers=lastSeenTtl===null?0:renderContactHistory(ctx,view,index,lastSeenTtl);
  ctx.strokeStyle='#8b9870';ctx.strokeRect(FIELD.x,FIELD.y,FIELD.size,FIELD.size);
  return markers;
}
