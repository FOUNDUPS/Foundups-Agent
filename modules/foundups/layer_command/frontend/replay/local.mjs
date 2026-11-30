import {parseReplay, MAX_BYTES} from '../../src/replay_view.mjs';
const $=id=>document.getElementById(id), KEY='layer-command.local-match.v1';

export async function connect(owner){
  document.body.classList.add('local-game');
  let continuous=false,busy=false,token=0,latest=null;
  const say=(id,value)=>{$(id).textContent=String(value);};
  const mode=()=>{say('continuous',continuous?'Stop continuous play':'Start continuous play');$('continuous').setAttribute('aria-pressed',String(continuous));};
  const stop=()=>{continuous=false;token++;owner.stop();mode();};
  $('local-session').hidden=false;$('sample-controls').hidden=true;
  document.title='Layer Command · Local game';say('room-tag','LOCAL GAME / AI STRATEGY');
  say('room-eyebrow','YOUR LOCAL GAME LAB');say('room-title','Let the strategies play.');
  say('room-description','Continuous matches with the latest retained AI strategy. Watch, pause and inspect each decision.');
  say('room-footer','Showcase matches use the retained strategy against reference opponents. Local Qwen tests improvements in the separate research loop. All pieces and values are fictional.');
  const connected=value=>{for(const id of ['continuous','local-next'])$(id).disabled=!value;};
  async function request(path,options={}){
    const controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),15000);
    try{
      const response=await fetch(path,{cache:'no-store',signal:controller.signal,...options});
      const raw=await response.text();if(new TextEncoder().encode(raw).length>MAX_BYTES)throw new Error('Local response exceeds the replay limit.');
      const packet=JSON.parse(raw);if(!response.ok)throw new Error(packet.error||'Local worker unavailable.');return packet;
    }finally{clearTimeout(timeout);}
  }
  function install(packet,offline=false){
    const view=parseReplay(JSON.stringify(packet.view));if(view.perspective!=='A')throw new Error('Local games require a Faction A projection.');
    latest=view;owner.install(view);$('save-match').disabled=false;
    say('local-round',offline?'Saved match':`Match ${packet.round} of ${packet.limit}`);
    say('local-opponent',offline?'Offline playback':`Reference opponent · ${packet.opponent}`);
    say('export-status',offline?'Saved local match · offline playback':'Local showcase · Python-verified projection');
    say('message',offline?'Local worker disconnected. Play the saved match offline.':'Latest retained AI strategy · Faction A · continuous fictional arena');
    try{localStorage.setItem(KEY,JSON.stringify(view));}catch{say('message','Match ready. Browser storage is unavailable, so offline retention is disabled.');}
  }
  async function refresh(){
    if(document.hidden)return;
    try{const s=await request('/api/status');connected(true);say('research-status',s.status);say('research-progress',`${s.batches} candidate${s.batches===1?'':'s'} · ${s.games} evaluated games`);say('local-model',s.model);say('local-cost',`$${s.provider_cost_usd} provider cost`);}
    catch{connected(false);say('research-status','Local worker disconnected');say('research-progress','Saved playback remains available');say('local-model','Offline');say('local-cost','No new AI work');}
  }
  async function next(autoplay){
    if(busy)return;busy=true;const current=++token;owner.stop();$('local-next').disabled=true;say('message','Preparing a match with the retained strategy…');
    try{const packet=await request('/api/next',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});if(current!==token)return;install(packet);if(autoplay)owner.play();}
    catch(error){if(current===token){continuous=false;mode();say('message',error.message);}}
    finally{busy=false;await refresh();}
  }
  $('continuous').addEventListener('click',()=>{if(continuous){stop();return;}continuous=true;mode();if(latest)owner.play();else next(true);});
  $('local-next').addEventListener('click',()=>{stop();next(true);});
  for(const id of ['first','previous','next','last','turn-slider'])$(id).addEventListener(id==='turn-slider'?'input':'click',stop);
  $('play').addEventListener('click',()=>{if($('play').getAttribute('aria-pressed')==='false'){continuous=false;mode();}});
  window.addEventListener('layer-command:replay-ended',()=>{if(continuous&&!document.hidden)next(true);});
  document.addEventListener('visibilitychange',()=>{if(document.hidden)stop();else refresh();});
  $('save-match').addEventListener('click',()=>{if(!latest)return;const url=URL.createObjectURL(new Blob([JSON.stringify(latest)],{type:'application/json'})),a=document.createElement('a');a.href=url;a.download='layer-command-match.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
  let installPrompt=null;
  window.addEventListener('beforeinstallprompt',event=>{event.preventDefault();installPrompt=event;$('install-app').hidden=false;});
  $('install-app').addEventListener('click',async()=>{if(!installPrompt)return;await installPrompt.prompt();installPrompt=null;$('install-app').hidden=true;});
  await refresh();
  try{install(await request('/api/showcase'));}
  catch{try{const saved=localStorage.getItem(KEY);if(saved)install({view:parseReplay(saved)},true);else say('message','Start the local app service to prepare the first match.');}catch{say('message','No saved match is available. Start the local app service.');}}
  setInterval(refresh,5000);
}
