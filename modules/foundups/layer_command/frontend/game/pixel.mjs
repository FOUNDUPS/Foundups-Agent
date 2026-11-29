import {parseReplay} from '../../src/replay_view.mjs';
export const FIELD=Object.freeze({x:84,y:20,size:344});
export const TEAM=Object.freeze({A:'#78c9ef',B:'#f5aa67'});
export function spectator(packet){const view=parseReplay(JSON.stringify(packet.view));if(view.perspective!=='referee')throw new Error('Both-team spectator data required.');return view;}
export function world(x,y){return [FIELD.x+x*FIELD.size,FIELD.y+y*FIELD.size];}
export function alive(frame,team){return frame.units.filter(u=>u.team===team&&u.hp>0).length;}
export function skipEmptyTail(view,index){
  const frame=view.frames[index];if(frame.events.length||frame.units.some(u=>u.hp>0))return index;
  const signature=f=>JSON.stringify([f.scores,f.units,f.material]),same=signature(frame);
  return view.frames.slice(index+1).every(f=>!f.events.length&&signature(f)===same)?view.frames.length-1:index;
}
export function positions(frame,next,part){const f=Math.max(0,Math.min(1,part));return frame.units.map(u=>{const v=next?.units.find(x=>x.id===u.id)||u;return {...u,x:u.x+(v.x-u.x)*f,y:u.y+(v.y-u.y)*f};});}
export function unit(ctx,u,t,firing,damaged){
  const [x,y]=world(u.x,u.y);ctx.save();ctx.translate(Math.round(x),Math.round(y));
  const rect=(color,x,y,w,h)=>{ctx.fillStyle=color;ctx.fillRect(x,y,w,h);};
  if(u.hp<=0){rect('#26332b',-7,-3,14,7);rect('#556051',-5,-1,5,2);rect('#17261e',2,-5,3,8);ctx.restore();return;}
  rect('#13221c99',-9,7,19,4);const color=damaged?'#fff3ba':TEAM[u.team],light=u.team==='A'?'#bce8fa':'#f8d3a1',dir=u.team==='A'?1:-1;
  if(u.kind==='armor'){
    rect('#17251e',-9,-7,18,4);rect('#17251e',-9,4,18,4);
    for(let i=-8;i<8;i+=4){rect('#68735d',i,-6,2,2);rect('#68735d',i,5,2,2);}
    rect(color,-7,-4,14,9);rect(light,-6,-3,11,2);rect('#416454',-3,-2,7,5);rect(color,-2,-3,6,5);rect(light,dir>0?3:-12,-1,10,2);
  }else if(u.kind==='rover'){
    rect('#17251e',-7,-7,4,4);rect('#17251e',4,-7,4,4);rect('#17251e',-7,4,4,4);rect('#17251e',4,4,4,4);
    rect(color,-7,-4,15,9);rect(light,-5,-4,10,2);rect('#243f3b',-1,-2,5,5);rect(light,-5,-1,3,4);
  }else if(u.kind==='squad'){
    for(const [px,py]of [[-6,-5],[2,-5],[-6,3],[2,3]]){rect(light,px,py,3,3);rect(color,px-1,py+3,5,3);rect('#152c20',px,py+6,1,2);rect('#152c20',px+2,py+6,1,2);}
  }else if(u.kind==='drone_team'){
    rect(color,-7,-1,14,7);rect(light,-6,-7,4,4);rect(light,3,-7,4,4);rect('#203d32',-4,-2,8,4);rect('#d0dba5',-3,-1,6,2);rect(light,8,-8,1,12);
  }else if(['scout','screen','protected_scout'].includes(u.kind)){
    const spin=Math.floor(t/100)%2;rect('#b7c1a1',-10,spin?-6:-5,20,1);rect('#b7c1a1',-10,spin?5:6,20,1);rect('#324e3a',-7,-6,2,12);rect('#324e3a',6,-6,2,12);rect(color,-4,-4,9,9);rect(light,-2,-3,5,2);rect('#1c3632',-1,0,3,3);
    if(u.kind==='protected_scout'){rect('#e6d77f',-2,-6,5,2);rect('#e6d77f',-2,5,5,2);}
    if(u.kind==='screen'){rect(light,0,-9,1,18);rect(light,-2,-9,5,1);}
    if('operator_id'in u&&u.operator_id===null){rect('#e0be73',-5,-2,10,2);}
  }else if(u.kind==='battery'){
    rect('#15271b',-8,3,16,4);rect(color,-7,-3,13,7);rect(light,-4,-7,3,9);rect(light,-2,-8,11,2);rect('#384c35',-6,-2,3,3);
  }else{
    rect('#17251e',-8,-7,4,4);rect('#17251e',4,-7,4,4);rect('#17251e',-8,4,4,4);rect('#17251e',4,4,4,4);rect(color,-8,-4,16,9);rect(light,-7,-4,10,2);rect('#26483d',4,-2,3,5);rect('#f3efd0',-4,-2,2,5);rect('#f3efd0',-6,0,6,1);
  }
  if(firing){rect('#f5d77b',dir>0?13:-18,-3,5,6);rect('#fff1b0',dir>0?17:-21,-1,3,2);}
  rect('#12251a',-9,-13,18,3);rect('#c3d587',-8,-12,Math.max(0,Math.round(16*u.hp/u.max_hp)),1);
  ctx.restore();
}
export function terrain(ctx,{flags=true}={}){
  ctx.fillStyle='#273f2b';ctx.fillRect(0,0,512,384);let seed=12012;
  for(let i=0;i<1700;i++){seed=(Math.imul(seed,1664525)+1013904223)>>>0;const x=seed%512;seed=(Math.imul(seed,1664525)+1013904223)>>>0;const y=seed%384;ctx.fillStyle=i%3?'#2b442e':'#304a31';ctx.fillRect(x,y,i%4+1,1);}
  ctx.strokeStyle='#71805a';ctx.lineWidth=1;ctx.strokeRect(FIELD.x-.5,FIELD.y-.5,FIELD.size+1,FIELD.size+1);
  if(flags)for(const [x,color]of [[54,TEAM.A],[458,TEAM.B]]){ctx.fillStyle='#a4ad86';ctx.fillRect(x,181,2,22);ctx.fillStyle=color;ctx.fillRect(x+2,181,12,8);ctx.fillStyle='#1b3122';ctx.fillRect(x-3,203,9,2);}
}
export function draw(ctx,background,view,index,part,time){
  ctx.imageSmoothingEnabled=false;ctx.drawImage(background,0,0);const frame=view.frames[index],next=view.frames[Math.min(index+1,view.frames.length-1)];
  const [cx,cy]=world(view.objective.x,view.objective.y),r=view.objective.radius*FIELD.size;
  ctx.fillStyle='#a5b76a22';ctx.fillRect(Math.round(cx-r),Math.round(cy-r),Math.round(r*2),Math.round(r*2));
  ctx.fillStyle='#98a66d';for(let a=0;a<48;a++){const angle=a*Math.PI/24;ctx.fillRect(Math.round(cx+Math.cos(angle)*r),Math.round(cy+Math.sin(angle)*r),2,2);}
  ctx.fillStyle='#d7d29c';ctx.fillRect(Math.round(cx)-1,Math.round(cy)-12,2,23);ctx.fillStyle='#d4bd72';ctx.fillRect(Math.round(cx)+1,Math.round(cy)-12,13,8);
  const previous=view.frames[Math.max(0,index-1)];
  const firing=new Set(frame.events.filter(x=>/ ENGAGE: damage /.test(x)).map(x=>x.split(' ')[0]));
  const units=positions(frame,next,part).sort((a,b)=>a.y-b.y);
  for(const u of units){const old=previous.units.find(x=>x.id===u.id);unit(ctx,u,time,part<.4&&firing.has(u.id),part<.4&&old&&old.hp>u.hp);}
}
