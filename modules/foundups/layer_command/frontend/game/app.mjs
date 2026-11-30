import {spectator,alive,terrain,draw,skipEmptyTail} from './pixel.mjs';
const $=id=>document.getElementById(id),KEY='layer-command.pixel-spectator.v1',canvas=$('game'),ctx=canvas.getContext('2d');
const bg=document.createElement('canvas');bg.width=512;bg.height=384;terrain(bg.getContext('2d'));
let view=null,index=0,part=0,paused=false,busy=false,online=false,round=0,raf=null,stamp=0,finish=0,requestId=0;
const say=(id,text)=>{$(id).textContent=String(text);};
function paint(time=0){if(!view)return;const f=view.frames[index];draw(ctx,bg,view,index,part,time);say('score-a',f.scores.A);say('score-b',f.scores.B);say('alive-a',`${alive(f,'A')} units`);say('alive-b',`${alive(f,'B')} units`);say('turn',`Turn ${f.turn}`);$('game').setAttribute('aria-label',`Pixel battlefield: blue ${alive(f,'A')} units, orange ${alive(f,'B')} units. Score ${f.scores.A} to ${f.scores.B}.`);$('result').hidden=!f.ended;say('result',f.winner==='draw'?'DRAW':f.winner==='A'?'BLUE WINS':'ORANGE WINS');$('roster').replaceChildren(...f.units.map(u=>{const li=document.createElement('li');li.textContent=`${u.team==='A'?'Blue':'Orange'} ${u.kind}: ${u.hp}/${u.max_hp}`;return li;}));}
function run(){if(raf===null&&!paused&&!document.hidden){stamp=performance.now();raf=requestAnimationFrame(tick);}}
function pause(value){paused=value;say('play',paused?'Play':'Pause');$('play').setAttribute('aria-pressed',String(!paused));if(paused){if(raf!==null)cancelAnimationFrame(raf);raf=null;paint();}else run();}
function tick(time){raf=null;if(paused||document.hidden||!view)return;const delta=Math.min(100,time-stamp);stamp=time;
  if(index<view.frames.length-1){part+=delta*Number($('speed').value)/600;if(part>=1){index++;index=skipEmptyTail(view,index);part=0;}}
  else{finish+=delta;if(finish>1800){finish=0;if(online){next();return;}index=0;part=0;}}
  paint(time);raf=requestAnimationFrame(tick);
}
async function request(path,post=false){const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),15000);try{const r=await fetch(path,{cache:'no-store',signal:controller.signal,...(post?{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'}:{})});if(Number(r.headers.get('Content-Length'))>2097152)throw new Error('Match is too large.');const raw=await r.text();if(new TextEncoder().encode(raw).length>2097152)throw new Error('Match is too large.');const p=JSON.parse(raw);if(!r.ok)throw new Error(p.error||'Local service unavailable.');return p;}finally{clearTimeout(timer);}}
function install(packet,offline=false){view=spectator(packet);index=0;part=0;finish=0;round=packet.round||round;say('match',offline?'Saved match':`Match ${round}`);say('notice',offline?'Offline replay':'Blue AI strategy vs orange reference bot');paint();try{localStorage.setItem(KEY,JSON.stringify(packet));}catch{}run();}
async function status(){if(document.hidden)return;try{const s=await request('/api/status');online=true;say('research',`${s.status} · ${s.games} games in the latest research run · ${s.model}`);$('next').disabled=busy;}catch{online=false;say('research','Local service disconnected. Saved matches can still play offline.');$('next').disabled=true;say('notice','Offline replay');}}
async function next(){if(busy||document.hidden)return;busy=true;const token=++requestId;$('next').disabled=true;say('notice','Preparing the next match…');try{const p=await request('/api/spectator/next',true);if(token===requestId)install(p);}catch(error){say('notice',error.message);pause(true);}finally{busy=false;await status();}}
$('play').addEventListener('click',()=>pause(!paused));$('next').addEventListener('click',next);
document.addEventListener('visibilitychange',()=>{if(document.hidden)pause(true);else status();});
await status();try{install(await request('/api/spectator'));}catch{try{const saved=localStorage.getItem(KEY);if(!saved)throw new Error();install(JSON.parse(saved),true);}catch{say('notice','Start the local service to watch a match.');pause(true);}}
if('serviceWorker'in navigator)navigator.serviceWorker.register('./sw.js',{scope:'./'}).catch(()=>{});
setInterval(status,5000);
