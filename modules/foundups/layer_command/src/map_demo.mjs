// Geographic backdrop, synthetic free-position observations; no combat or real assets.
export const VERSION = 'geographic-map-demo-2', LIMIT = 60, SPEED = 0.045;
const TEAMS = ['A','B'], copy = value => structuredClone(value);
const distance = (a,b) => Math.hypot(a.x-b.x,a.y-b.y);
const rank = source => source === 'local' ? 2 : 1;
const newer = (a,b) => !b || a.observed_at>b.observed_at || (a.observed_at===b.observed_at && rank(a.source)>rank(b.source));
const stamp = report => ({observed_at:report.observed_at,delivered_at:report.delivered_at,source:report.source});
const home = team => team==='A' ? {x:0.18,y:0.5} : {x:0.82,y:0.5};
const route = team => [{x:0.42,y:0.32},{x:0.64,y:0.35},{x:0.62,y:0.73},{x:0.38,y:0.74}].map(p=>team==='A'?p:{x:1-p.x,y:1-p.y});
function assertVersion(state) { if(state?.version!==VERSION) throw new Error('Unsupported map state version; reset using geographic data.'); }
function random(seed) {
  let n=2166136261;for(const c of String(seed))n=Math.imul(n^c.charCodeAt(0),16777619);
  return ()=>{n+=0x6D2B79F5;let t=n;t=Math.imul(t^t>>>15,t|1);t^=t+Math.imul(t^t>>>7,t|61);return ((t^t>>>14)>>>0)/4294967296;};
}
export function countryInfo(feature) {
  if(!['Polygon','MultiPolygon'].includes(feature?.geometry?.type))return null;
  const coordinates=feature.geometry.coordinates.flat(feature.geometry.type==='Polygon'?1:2);
  if(!coordinates.length || coordinates.some(p=>!Number.isFinite(p[0])||!Number.isFinite(p[1])||Math.abs(p[0])>180||Math.abs(p[1])>90))return null;
  const p=feature.properties||{},name=p.ADMIN||p.NAME||p.name||feature.id;
  if(!name)return null;
  const bounds={west:Math.min(...coordinates.map(p=>p[0])),east:Math.max(...coordinates.map(p=>p[0])),south:Math.min(...coordinates.map(p=>p[1])),north:Math.max(...coordinates.map(p=>p[1]))};
  const code=p.ADM0_A3||p.ISO_A3||feature.id;
  return {id:code&&code!=='-99'?String(code):String(name),name:String(name),bounds};
}
function selectRegion(geography,rng) {
  if(geography?.type!=='FeatureCollection'||!Array.isArray(geography.features))throw new Error('Geographic dataset unavailable: expected a GeoJSON FeatureCollection.');
  const candidates=geography.features.map(countryInfo).filter(p=>p&&p.bounds.east-p.bounds.west>0.2&&p.bounds.east-p.bounds.west<160&&p.bounds.north-p.bounds.south>0.2&&p.bounds.north-p.bounds.south<100&&p.bounds.south>-80).sort((a,b)=>a.id.localeCompare(b.id,'en'));
  if(!candidates.length)throw new Error('Geographic dataset has no eligible regional bounds.');
  const selected=copy(candidates[Math.floor(rng()*candidates.length)]),b=selected.bounds,cx=(b.east+b.west)/2,cy=(b.north+b.south)/2;
  const width=Math.max(8,(b.east-b.west)*1.35),height=Math.max(6,(b.north-b.south)*1.35);
  selected.bounds={west:Math.max(-180,cx-width/2),east:Math.min(180,cx+width/2),south:Math.max(-85,cy-height/2),north:Math.min(85,cy+height/2)};
  selected.geography_version=String(geography.version||'provided-geojson');return selected;
}
export function contains(footprint,point) {
  return footprint.shape==='circle' ? distance(footprint,point)<=footprint.r : footprint.shape==='rect'&&point.x>=footprint.x&&point.x<=footprint.x+footprint.width&&point.y>=footprint.y&&point.y<=footprint.y+footprint.height;
}
const inReport = (report,point) => report.footprints.some(f=>contains(f,point));
function coverage(state,team) {
  const scout=state.teams[team].scout;
  return [...state.ground.filter(p=>p.team===team).map(p=>({shape:'circle',x:p.x,y:p.y,r:0.09})),...(scout.active?[{shape:'circle',x:scout.x,y:scout.y,r:0.17}]:[])];
}
function enemies(state,team) {
  const other=team==='A'?'B':'A',scout=state.teams[other].scout;
  return [...state.ground.filter(p=>p.team===other).map(p=>({id:p.id,kind:'ground',x:p.x,y:p.y})),...(scout.active?[{id:`${other}-scout`,kind:'scout',x:scout.x,y:scout.y}]:[])];
}
function ingest(state,team,report) {
  const memory=state.memory[team];
  for(const [id,old] of Object.entries(memory.contacts)) {
    if(newer(report,old)&&inReport(report,old)&&!report.contacts.some(c=>c.id===id)) {delete memory.contacts[id];memory.identities[id]=stamp(report);}
  }
  for(const contact of report.contacts) {
    const identity=memory.identities[contact.id];
    if((identity&&!newer(report,identity))||memory.evidence.some(e=>!newer(report,e)&&inReport(e,contact)))continue;
    if(newer(report,memory.contacts[contact.id])) {memory.contacts[contact.id]={...contact,...stamp(report)};memory.identities[contact.id]=stamp(report);}
  }
  memory.evidence.push({footprints:copy(report.footprints),...stamp(report)});
}
function localReports(state) {
  for(const team of TEAMS) {
    const footprints=coverage(state,team),report={footprints,observed_at:state.turn,delivered_at:state.turn,source:'local'};
    ingest(state,team,{...report,contacts:enemies(state,team).filter(p=>inReport(report,p))});
  }
}
export function reset(seed,geography) {
  seed=String(seed??'layer-command-012').slice(0,80);const rng=random(seed);
  const state={version:VERSION,seed,turn:0,limit:LIMIT,region:selectRegion(geography,rng),teams:{},ground:[],memory:{},pending:[]};
  for(const team of TEAMS) {
    state.teams[team]={scout:{...home(team),active:true,waypoint:0},reserves:2,replacements:0,losses:0,ready_at:null,loss_turns:[12,28,44].map(t=>t+Math.floor(rng()*3)),events:[]};
    state.ground.push({id:`${team}-ground`,team,...(team==='A'?{x:0.28,y:0.56}:{x:0.72,y:0.44})});
    state.memory[team]={contacts:{},identities:{},evidence:[],reports:[]};
  }
  localReports(state);return state;
}
export function observe(state,team) {
  assertVersion(state);if(!TEAMS.includes(team))throw new Error('Unknown team');const own=state.teams[team],memory=state.memory[team];
  return copy({version:VERSION,team,turn:state.turn,limit:LIMIT,ended:state.turn>=LIMIT,region:state.region,own_scout:own.scout,reserves:own.reserves,replacements:own.replacements,losses:own.losses,ready_at:own.ready_at,
    own_ground:state.ground.filter(p=>p.team===team),coverage:coverage(state,team),evidence:memory.evidence,
    contacts:Object.values(memory.contacts).map(p=>({...p,age:state.turn-p.observed_at})),reports:memory.reports,events:own.events});
}
export function scoutPolicy(observation) {
  const own=observation.own_scout;
  if(!own.active||observation.ended)return {dx:0,dy:0,waypoint:own.waypoint};
  let waypoint=own.waypoint,goal=route(observation.team)[waypoint];
  if(distance(own,goal)<1e-10){waypoint=(waypoint+1)%4;goal=route(observation.team)[waypoint];}
  const d=distance(own,goal),ratio=Math.min(1,SPEED/d);return {dx:(goal.x-own.x)*ratio,dy:(goal.y-own.y)*ratio,waypoint};
}
export function step(previous) {
  assertVersion(previous);if(previous.turn>=LIMIT)return copy(previous);const state=copy(previous);state.turn++;
  for(const team of TEAMS) {
    const own=state.teams[team];
    if(own.scout.active&&own.loss_turns.includes(state.turn)){own.scout.active=false;own.losses++;own.ready_at=state.turn+3;own.events.unshift({turn:state.turn,text:'Scripted synthetic link loss; scout coverage stops.'});}
    if(!own.scout.active&&own.reserves>0&&state.turn>=own.ready_at){own.reserves--;own.replacements++;own.scout={...home(team),active:true,waypoint:0};own.ready_at=null;own.events.unshift({turn:state.turn,text:'Finite reserve replacement activated.'});}
    const order=scoutPolicy(observe(state,team));own.scout.x=Math.min(1,Math.max(0,own.scout.x+order.dx));own.scout.y=Math.min(1,Math.max(0,own.scout.y+order.dy));own.scout.waypoint=order.waypoint;own.events=own.events.slice(0,6);
  }
  localReports(state);
  const due=state.pending.filter(p=>p.delivered_at<=state.turn);state.pending=state.pending.filter(p=>p.delivered_at>state.turn);
  for(const report of due){ingest(state,report.team,report);state.memory[report.team].reports.unshift({...stamp(report),region:state.region.name,contacts:report.contacts.length});state.memory[report.team].reports=state.memory[report.team].reports.slice(0,5);}
  if(state.turn%6===0)for(const team of TEAMS)state.pending.push({team,source:'orbital',footprints:[{shape:'rect',x:0,y:0,width:1,height:1}],contacts:enemies(state,team),observed_at:state.turn,delivered_at:state.turn+2});
  return state;
}
