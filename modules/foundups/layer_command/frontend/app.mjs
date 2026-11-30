import {reset,step,observe,contains,countryInfo} from '../src/map_demo.mjs';
const $=id=>document.getElementById(id),NS='http://www.w3.org/2000/svg';
let state,geography,timer=null,selected=null,view={x:0,y:0,width:1000,height:500},drag=null,dragged=false;
const project=(lon,lat)=>({x:(lon+180)/360*1000,y:(90-lat)/180*500});
const node=(tag,attrs={})=>{const el=document.createElementNS(NS,tag);for(const [k,v]of Object.entries(attrs))el.setAttribute(k,v);return el;};
function stop(){clearInterval(timer);timer=null;$('play').textContent='Play';}
function boundsRect(b){const a=project(b.west,b.north),z=project(b.east,b.south);return {x:a.x,y:a.y,width:z.x-a.x,height:z.y-a.y};}
function regionPoint(p){const b=state.region.bounds;return project(b.west+p.x*(b.east-b.west),b.north-p.y*(b.north-b.south));}
function updateView(){ $('map').setAttribute('viewBox',`${view.x} ${view.y} ${view.width} ${view.height}`);if(state)render(); }
function fit(){if(!state)return;const r=boundsRect(state.region.bounds),pad=Math.max(r.width,r.height)*0.08;view={x:r.x-pad,y:r.y-pad,width:r.width+2*pad,height:r.height+2*pad};updateView();}
function zoom(factor){const w=Math.max(2,Math.min(1200,view.width*factor)),ratio=w/view.width;view={x:view.x+(view.width-w)/2,y:view.y+(view.height-view.height*ratio)/2,width:w,height:view.height*ratio};updateView();}
function selectCountry(feature,point){const info=countryInfo(feature);if(!info)return;selected={...info,point:point||project((info.bounds.west+info.bounds.east)/2,(info.bounds.north+info.bounds.south)/2)};render();}
function buildCountries(){
  const fragment=document.createDocumentFragment();
  for(const feature of geography.features){const info=countryInfo(feature);if(!info)continue;const polygons=feature.geometry.type==='Polygon'?[feature.geometry.coordinates]:feature.geometry.coordinates;
    const d=polygons.flatMap(polygon=>polygon.map(ring=>ring.map((p,i)=>{const q=project(p[0],p[1]);return `${i?'L':'M'}${q.x.toFixed(4)},${q.y.toFixed(4)}`;}).join(' ')+' Z')).join(' ');
    const path=node('path',{d,class:'country',tabindex:0,role:'button','aria-label':`Inspect ${info.name}`,'fill-rule':'evenodd','data-country':info.id});
    const title=node('title');title.textContent=info.name;path.append(title);
    path.addEventListener('click',event=>{if(dragged){dragged=false;return;}const p=new DOMPoint(event.clientX,event.clientY).matrixTransform($('map').getScreenCTM().inverse());selectCountry(feature,p);});
    path.addEventListener('keydown',event=>{if(['Enter',' '].includes(event.key)){event.preventDefault();selectCountry(feature);}});fragment.append(path);
  }$('countries').replaceChildren(fragment);
}
function drawFootprint(f,age=0,current=false){const r=boundsRect(state.region.bounds),p=regionPoint(f);const attrs={class:'footprint',fill:current?'#77d9c8':'#d6ad64','fill-opacity':current?0.12:Math.max(0.025,0.18-age*0.012),stroke:current?'#8df1d8':'#d6ad64','stroke-opacity':current?0.85:0.3};
  return f.shape==='circle'?node('ellipse',{...attrs,cx:p.x,cy:p.y,rx:f.r*r.width,ry:f.r*r.height}):node('rect',{...attrs,x:p.x,y:p.y,width:f.width*r.width,height:f.height*r.height});
}
function render(){
  if(!state)return;const o=observe(state,$('team').value),overlay=$('overlay').value;
  $('turn').textContent=`${o.turn} / ${o.limit}`;$('link').textContent=o.own_scout.active?'Connected':o.reserves?'Replacing…':'Exhausted';$('reserve').textContent=`${o.reserves} / 2 remaining`;$('coverage').textContent=`${o.coverage.length} local footprints`;
  $('region-title').textContent=o.region.name+' / surrounding region';$('status').textContent=o.ended?'60-turn observation run complete':`Faction ${o.team} · private view`;$('step').disabled=o.ended;$('play').disabled=o.ended;
  const r=boundsRect(o.region.bounds);for(const id of ['clip-rect','extent'])for(const [k,v]of Object.entries(r))$(id).setAttribute(k,v);
  for(const path of $('countries').children){path.classList.toggle('anchor',path.dataset.country===o.region.id);path.classList.toggle('selected',path.dataset.country===selected?.id);path.setAttribute('aria-pressed',String(path.dataset.country===selected?.id));}
  const activity=document.createDocumentFragment();
  if(overlay==='age')for(const e of [...o.evidence].sort((a,b)=>a.observed_at-b.observed_at||(a.source==='local'?1:0)-(b.source==='local'?1:0)))for(const f of e.footprints)activity.append(drawFootprint(f,o.turn-e.observed_at));
  if(overlay!=='geography')for(const f of o.coverage)activity.append(drawFootprint(f,0,true));
  const tokens=[...o.own_ground.map(p=>({...p,kind:'ground',own:true})),...(o.own_scout.active?[{...o.own_scout,kind:'scout',own:true}]:[]),...o.contacts],radius=view.width*0.008;
  for(const token of tokens){const p=regionPoint(token),className=token.own?`token-shape own-${o.team.toLowerCase()}`:`contact ${token.age>0?'stale':''}`;
    const mark=token.kind==='scout'?node('circle',{cx:p.x,cy:p.y,r:radius,class:className}):node('rect',{x:p.x-radius,y:p.y-radius,width:radius*2,height:radius*2,class:className});
    const title=node('title');title.textContent=`${token.own?'Own':'Reported'} ${token.kind}${token.own?'':` · observed ${token.observed_at}, age ${token.age}`}`;mark.append(title);activity.append(mark);
  }$('activity').replaceChildren(activity);
  if(selected){const b=o.region.bounds,lon=selected.point.x/1000*360-180,lat=90-selected.point.y/500*180,p={x:(lon-b.west)/(b.east-b.west),y:(b.north-lat)/(b.north-b.south)};
    const evidence=p.x>=0&&p.x<=1&&p.y>=0&&p.y<=1?o.evidence.filter(e=>e.footprints.some(f=>contains(f,p))).sort((a,b)=>b.observed_at-a.observed_at||(b.source==='local'?1:0)-(a.source==='local'?1:0))[0]:null;
    $('country-title').textContent=selected.name;$('country-detail').textContent=`Static country outline. At the inspection point: ${evidence?`observed turn ${evidence.observed_at}, delivered ${evidence.delivered_at}, age ${o.turn-evidence.observed_at}, source ${evidence.source}.`:'no delivered observation.'} This does not describe the entire nation.`;
  }
  $('reports').replaceChildren(...(o.reports.length?o.reports.map(r=>entry(`${r.region} · ${r.contacts} contact(s) at snapshot time`,`Observed ${r.observed_at} → delivered ${r.delivered_at} · age ${o.turn-r.observed_at}`)):[empty('First toy snapshot at turn 6; delivery at turn 8.')]));
  $('events').replaceChildren(...(o.events.length?o.events.map(e=>entry(e.text,`Turn ${e.turn}`)):[empty('Free-position patrol active. Two replacements in reserve.')]));if(o.ended)stop();
}
function entry(title,detail){const el=document.createElement('div');el.className='entry';el.textContent=title;const small=document.createElement('small');small.textContent=detail;el.append(small);return el;}
function empty(text){const p=document.createElement('p');p.className='empty';p.textContent=text;return p;}
const advance=()=>{if(state){state=step(state);render();}};
$('step').addEventListener('click',advance);$('play').addEventListener('click',()=>{if(timer)stop();else if(state){timer=setInterval(advance,650);$('play').textContent='Pause';}});
$('reset').addEventListener('click',()=>{if(!geography)return;stop();state=reset($('seed').value,geography);selected=null;$('country-title').textContent='Select a nation';$('country-detail').textContent='Select a geographic point; report age applies to that point, not the whole country.';fit();});
for(const id of ['team','overlay'])$(id).addEventListener('change',render);
$('fit').addEventListener('click',fit);$('world').addEventListener('click',()=>{view={x:0,y:0,width:1000,height:500};updateView();});$('zoom-in').addEventListener('click',()=>zoom(0.7));$('zoom-out').addEventListener('click',()=>zoom(1/0.7));
$('map').addEventListener('keydown',event=>{const direction={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[event.key];if(direction){event.preventDefault();view.x+=direction[0]*view.width*0.1;view.y+=direction[1]*view.height*0.1;updateView();}});
$('map').addEventListener('pointerdown',event=>{drag={x:event.clientX,y:event.clientY,view:{...view}};dragged=false;});
$('map').addEventListener('pointermove',event=>{if(!drag)return;const dx=event.clientX-drag.x,dy=event.clientY-drag.y;if(Math.hypot(dx,dy)>4){dragged=true;view.x=drag.view.x-dx*drag.view.width/$('map').clientWidth;view.y=drag.view.y-dy*drag.view.height/$('map').clientHeight;updateView();}});
window.addEventListener('pointerup',()=>{drag=null;});
try{const response=await fetch('./data/world-countries.geojson');if(!response.ok)throw new Error(`Geographic asset returned ${response.status}`);geography=await response.json();geography.version='Natural Earth 110m admin0 / ca96624a56bd078437bca8184e78163e5039ad19';state=reset($('seed').value,geography);buildCountries();fit();}
catch(error){geography=null;$('reset').disabled=true;$('load-error').hidden=false;$('load-error').textContent=`Geographic map unavailable. ${error.message}. Serve the module from localhost with its pinned data asset.`;$('region-title').textContent='Map source unavailable';$('turn').textContent='Unavailable';}
if('serviceWorker'in navigator&&location.protocol!=='file:')navigator.serviceWorker.register('./sw.js',{scope:'./'}).then(()=>navigator.serviceWorker.ready).then(()=>{$('offline').textContent='Offline geographic shell ready';}).catch(()=>{$('offline').textContent='Offline shell unavailable; live map may still work.';});
else $('offline').textContent='Use localhost for offline installation.';
