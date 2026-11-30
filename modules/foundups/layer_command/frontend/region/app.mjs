import {parse,createTerrain,render} from './view.mjs';
const HISTORY_LAB=new URLSearchParams(location.search).get('contacts')==='last-seen';
const $=id=>document.getElementById(id),canvas=$('map'),ctx=canvas.getContext('2d'),bg=createTerrain(),KEY='layer-command.region.v2'+(HISTORY_LAB?'.contact-lab':'');
let view,index=0,part=0,paused=false,online=false,busy=false,ready=false,raf=null,last=0,finish=0;
let recordingRound,coachAvailable=false;
const text=(id,value)=>{$(id).textContent=String(value);};
function controls(){
  $('play').disabled=!ready;$('speed').disabled=!ready;$('perspective').disabled=!ready||busy;$('next').disabled=!ready||!online||busy;
  $('map-zoom').disabled=!ready;
  $('coach-controls').hidden=!coachAvailable;
  $('coach-settings').disabled=!coachAvailable||!ready||!online||busy;
  $('history-phase').disabled=!ready;$('history-go').disabled=!ready;
  $('last-seen').disabled=!ready||view?.perspective==='regional_spectator';
  if(view?.perspective==='regional_spectator')$('last-seen').checked=false;
}
function paint(time=0){if(!view)return;const f=view.frames[index],showHistory=HISTORY_LAB&&view.perspective!=='regional_spectator'&&$('last-seen').checked;
  const markers=render(ctx,bg,view,index,part,time,showHistory?{lastSeenTtl:3}:{});text('phase',`Phase ${f.tick} / 72`);
  if(document.activeElement!==$('history-phase'))$('history-phase').value=String(index);
  if(HISTORY_LAB)text('history-summary',view.perspective==='regional_spectator'?'Last seen requires a team view':showHistory?`${markers} last-seen markers · expire after 3 phases`:'Current contacts only');
  for(const t of ['A','B']){const id=t.toLowerCase(),e=f.economy[t],factory=f.factories[t],held=f.sectors.filter(s=>s.home===null&&s.owner===t&&!s.contested).length,count=f.units.filter(u=>u.team===t&&u.hp>0).length;
    text(`${id}-score`,f.scores[t]);text(`${id}-control`,`${held} / 9 districts`);
    if(!e){text(`${id}-credits`,'?');text(`${id}-level`,'Hidden');text(`${id}-income`,'');text(`${id}-units`,`${count} detected contacts`);text(`${id}-capability`,'Enemy capability unknown');$(id+'-jobs').textContent='Enemy production hidden';continue;}
    text(`${id}-credits`,e.available);text(`${id}-level`,`L${factory.level}`);text(`${id}-income`,`+${2+held} / phase`);text(`${id}-units`,`${count} / 18 living · ${e.reserved} reserved`);
    const c=f.capabilities[t];text(`${id}-capability`,`${c.crews} crews · ${Object.values(c.active).reduce((a,b)=>a+b,0)} active drones · ${c.standby} standby`);
    const slots=document.createElement('p');
    slots.className='production-slots';
    slots.textContent=`Production · ${factory.queue.length} / ${factory.level} slots`;
    const jobs=factory.queue.map(job=>{
      const row=document.createElement('div');
      row.className='job';
      const title=document.createElement('b');
      title.textContent=job.kind.replaceAll('_',' ');
      const remaining=document.createElement('span');
      const phasesLeft=job.ready_at-f.tick;
      remaining.textContent=`${phasesLeft} ${phasesLeft===1?'phase':'phases'} left`;
      const bar=document.createElement('progress');
      bar.max=job.ready_at-job.started;
      bar.value=f.tick-job.started;
      bar.setAttribute('aria-label',`${t==='A'?'Blue':'Orange'} ${title.textContent} production`);
      bar.setAttribute('aria-valuetext',`${bar.value} of ${bar.max} phases complete`);
      row.append(title,remaining,bar);
      return row;
    });
    $(id+'-jobs').replaceChildren(slots,...jobs);
  }
  text('event',f.events.slice(-2).join(' · '));$('result').hidden=!f.ended;text('result',f.winner==='draw'?'REGION CONTESTED':`${f.winner==='A'?'BLUE':'ORANGE'} LEADS THE REGION`);canvas.setAttribute('aria-label',`Regional battlefield. Phase ${f.tick}. Blue influence ${f.scores.A}, orange ${f.scores.B}. Nine districts. ${view.perspective==='regional_spectator'?'Referee sees both teams':'Enemy units visible only when detected'}.`);
}
function run(){if(ready&&!paused&&!document.hidden&&raf===null){last=performance.now();raf=requestAnimationFrame(tick);}}
function pause(value){paused=value;text('play',value?'Play':'Pause');$('play').setAttribute('aria-pressed',String(!value));if(value){if(raf!==null)cancelAnimationFrame(raf);raf=null;paint();}else run();}
function tick(now){raf=null;if(paused||document.hidden||!ready)return;const dt=Math.min(now-last,100);last=now;if(index<72){part+=dt*Number($('speed').value)/850;if(part>=1){index++;part=0;}}else{finish+=dt;if(finish>=2400){finish=0;if(view.policy_source==='HUMAN_COACHED_PLAN'){pause(true);return;}if(online&&!busy){next();return;}if(!busy){index=0;part=0;}}}paint(now);raf=requestAnimationFrame(tick);}
async function request(path,post=false,body={}){const abort=new AbortController(),timer=setTimeout(()=>abort.abort(),20000);try{const r=await fetch(path,{cache:'no-store',signal:abort.signal,...(post?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{})});if(Number(r.headers.get('Content-Length'))>4194304)throw new Error('Recording too large.');const raw=await r.text();if(new TextEncoder().encode(raw).length>4194304)throw new Error('Recording too large.');const p=JSON.parse(raw);if(!r.ok)throw new Error(p.error||'Local service unavailable');return p;}finally{clearTimeout(timer);}}
function paintCatalogue(catalogue){
  const roles={
    scout:'Scout',
    screen:'Screen',
    protected_scout:'Protected-link scout',
    drone_team:'Operator crew',
  };
  const rows=Object.entries(roles).map(([kind,label])=>{
    const row=document.createElement('tr');
    const name=document.createElement('th');
    name.scope='row';
    name.textContent=label;
    row.append(name);
    for(const key of ['cost','phases','tier']){
      const cell=document.createElement('td');
      const value=catalogue[kind][key];
      cell.textContent=Number.isSafeInteger(value)&&value>0?String(value):'—';
      row.append(cell);
    }
    return row;
  });
  $('catalogue-rows').replaceChildren(...rows);
}
function install(packet,{offline=false,retainPhase=false}={}){
  const sameRecording=retainPhase&&Number.isSafeInteger(recordingRound)&&packet.round===recordingRound;
  view=parse(packet);
  recordingRound=packet.round;
  $('perspective').value=view.perspective;
  if(!sameRecording)index=0;
  part=0;
  finish=0;
  if(HISTORY_LAB){$('last-seen').disabled=view.perspective==='regional_spectator';if($('last-seen').disabled)$('last-seen').checked=false;}
  text('match',offline?'Saved region':`Region ${packet.round}`);
  text('notice',offline?'Offline saved perspective':view.perspective==='regional_spectator'?'REFEREE · both teams visible':'Fog of war · current detected contacts only');
  const provenance={
    HUMAN_COACHED_PLAN:['HUMAN COACHED PLAN','012 chose a starting plan. Scripted controllers played from their own team views.'],
    LOCAL_QWEN_CANDIDATES:['LOCAL QWEN PLANS','Local Qwen supplied data-only plans for the scripted controllers.'],
    SCRIPTED_REFERENCE:['SCRIPTED REFERENCE PLANS','Both teams played using scripted reference plans.'],
  };
  text('provenance',provenance[view.policy_source][0]);
  text('agents',provenance[view.policy_source][1]);
  paintCatalogue(view.catalog);
  try{localStorage.setItem(KEY,JSON.stringify(packet));}catch{}
  paint();
  ready=true;
  controls();
  run();
}
async function status(){
  if(document.hidden)return;
  try{
    const s=await request('/api/status');
    online=true;
    coachAvailable=s.regional_coach===true;
    text('research',coachAvailable?'Local coach preview.':`Earlier arena benchmark: ${s.games} games in its latest epoch. That benchmark does not evaluate this regional ruleset.`);
  }catch{
    online=false;
    text('notice','Offline regional replay');
  }
  controls();
}
async function next(coach){
  if(busy||document.hidden)return;
  busy=true;
  controls();
  if(coach)pause(true);
  text('notice',coach?'Preparing coached match…':'Preparing regional match…');
  try{
    const perspective=coach?.team??$('perspective').value;
    const packet=await request('/api/region/next',true,coach);
    const selected=perspective==='A'?packet:await request('/api/region/'+perspective);
    if(selected.round!==packet.round||selected.view?.perspective!==perspective)
      throw new Error('The recording changed. Choose a view to load the current match.');
    install(selected);
  }catch(error){
    text('notice',error.message);
    pause(true);
  }finally{
    busy=false;
    controls();
    await status();
  }
}
$('perspective').addEventListener('change',async()=>{
  if(busy||!ready){$('perspective').value=view?.perspective||'A';return;}
  const selected=$('perspective').value,old=view.perspective;
  busy=true;
  controls();
  try{
    const packet=await request('/api/region/'+selected);
    if(packet?.view?.perspective!==selected)throw new Error('Unexpected recording perspective');
    install(packet,{retainPhase:true});
  }catch{
    $('perspective').value=old;
    text('notice','Perspective unavailable. Saved view preserved.');
  }finally{
    busy=false;
    controls();
    await status();
  }
});
$('play').addEventListener('click',()=>{if(ready)pause(!paused);});$('next').addEventListener('click',()=>{if(ready)next();});document.addEventListener('visibilitychange',()=>{if(document.hidden)pause(true);else status();});
$('history-stage').hidden=!HISTORY_LAB;
if(HISTORY_LAB)$('last-seen').addEventListener('change',()=>{if(ready)paint();});
function seekPhase(){
  if(!ready)return;
  const input=$('history-phase');
  const phase=Number(input.value);
  if(!/^\d{1,2}$/.test(input.value)||phase>=view.frames.length){
    input.value=String(index);
    return;
  }
  index=phase;
  part=0;
  finish=0;
  pause(true);
}
$('history-phase').addEventListener('change',seekPhase);
$('history-go').addEventListener('click',seekPhase);
$('map-zoom').addEventListener('change',()=>{
  const zoom=$('map-zoom').value;
  if(!ready||!['1','2','3'].includes(zoom))return;
  const viewport=$('map-viewport');
  const centerX=(viewport.scrollLeft+viewport.clientWidth/2)/viewport.scrollWidth;
  const centerY=(viewport.scrollTop+viewport.clientHeight/2)/viewport.scrollHeight;
  viewport.dataset.zoom=zoom;
  viewport.scrollLeft=centerX*viewport.scrollWidth-viewport.clientWidth/2;
  viewport.scrollTop=centerY*viewport.scrollHeight-viewport.clientHeight/2;
});
const coachLabels={
  production:['Units first','Balanced','Capacity first'],
  aggression:['Crew first','Mixed roster','Squads first'],
  risk:['Keep 24 credits','Keep 14 credits','Keep 4 credits'],
};
for(const [setting,labels] of Object.entries(coachLabels)){
  const input=$('coach-'+setting);
  input.addEventListener('input',()=>{
    const label=labels[Number(input.value)];
    text('coach-'+setting+'-label',label);
    input.setAttribute('aria-valuetext',label);
  });
}
$('coach-form').addEventListener('submit',event=>{
  event.preventDefault();
  if(!coachAvailable||!ready||!online||busy)return;
  const settings={team:$('coach-team').value};
  for(const setting of Object.keys(coachLabels))settings[setting]=Number($('coach-'+setting).value);
  $('coach-controls').open=false;
  next(settings);
});
controls();await status();try{install(await request('/api/region'));}catch{try{const saved=localStorage.getItem(KEY);if(!saved)throw new Error();install(JSON.parse(saved),{offline:true});}catch{if(online)await next();else{text('notice','Start the local app to load a regional match.');pause(true);}}}
if('serviceWorker'in navigator)navigator.serviceWorker.register('./sw.js',{scope:'./'}).catch(()=>{});setInterval(status,5000);
