export const filmDuration = 42000;
const part = (p, a, b) => Math.max(0, Math.min(1, (p-a)/(b-a)));
function smooth(p) { return p*p*(3-2*p); }
const mix = (a,b,t)=>a+(b-a)*t;

export function endingShot(ms, town, reduced) {
  const laneFade=smooth(part(ms,3000,6300))*(1-smooth(part(ms,16100,19200)));
  const laneTravel=smooth(part(ms,5600,17800));
  const thread=smooth(part(ms,6800,18400));
  const routes=smooth(part(ms,14700,20800));
  const lines=smooth(part(ms,14600,16800));
  const climb=part(ms,20700,23900);
  const burst=part(ms,23900,25300);
  const bloom=smooth(part(ms,23900,26400));
  const flight=part(ms,26600,31000);
  const credits=part(ms,31100,41700);
  const [sx,top]=town.star;
  const rise=flight*flight*(2-flight);
  const starX=sx+185*rise;
  const starY=top-(top+740)*rise;
  const center=[town.width/2,town.height/2];
  const track=smooth(part(ms,2300,8900))*(1-smooth(part(ms,16600,21700)));
  const ascent=smooth(part(ms,25900,29000));
  const follow=1-(1-rise)**1.35;
  const zoom=reduced?1.22:1.22+.52*track+.35*ascent-.15*flight;
  const focusX=reduced?center[0]:mix(mix(center[0],town.tree[0]-130,track),starX,ascent);
  const focusY=reduced?center[1]:mix(mix(center[1],town.tree[1]-15,track),top-(top+490)*follow,ascent);
  return {laneFade,laneTravel,thread,lines,routes,climb,burst,bloom,flight,credits,zoom,reduced,focusX,focusY,starX,starY};
}

export function frameCamera(ctx,shot,w,h) {
  const {zoom,focusX,focusY}=shot;
  const dx=Math.max(w*(1-zoom),Math.min(0,w/2-focusX*zoom));
  const dy=Math.max(h*(1-zoom),h/2-focusY*zoom);
  ctx.setTransform(zoom,0,0,zoom,dx,shot.flight?dy:Math.min(0,dy));
}

let sky;
function makeSky(w) {
  const sheet = document.createElement('canvas');
  sheet.width=w; sheet.height=1190;
  const brush=sheet.getContext('2d');
  const dusk=brush.createLinearGradient(0,0,0,sheet.height);
  dusk.addColorStop(0,'#121117'); dusk.addColorStop(.55,'#1c191e');
  dusk.addColorStop(.84,'#342b2c'); dusk.addColorStop(1,'#453a36');
  brush.fillStyle=dusk; brush.fillRect(0,0,w,sheet.height);
  let seed=1973;
  const random=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
  for(let i=0;i<380;i++) {
    const x=random()*w,y=random()*1020,r=.28+random()*.65;
    brush.fillStyle='rgba(255,228,190,'+(.18+random()*.48)+')';
    brush.beginPath(); brush.arc(x,y,r,0,2*Math.PI); brush.fill();
  }
  // Feather the horizon over the baked forest, keeping the join fully opaque.
  const edge=brush.createLinearGradient(0,1024,0,sheet.height);
  edge.addColorStop(0,'#000'); edge.addColorStop(1,'transparent');
  brush.globalCompositeOperation='destination-in';
  brush.fillStyle=edge; brush.fillRect(0,0,w,sheet.height);
  return sheet;
}
export function drawSky(ctx, shot, w, h) {
  if (!shot.flight) return;
  sky ??= makeSky(w);
  ctx.save();
  if (shot.reduced) {
    ctx.globalAlpha=smooth(part(shot.flight,.45,1));
    ctx.drawImage(sky,0,160,w,780,0,0,w,h);
  } else {
    // Let the roofs and lamps recede into the horizon. The rising star is
    // drawn afterwards and retains its full contrast against the dusk.
    ctx.globalAlpha=.78*smooth(part(shot.flight,.025,.62));
    ctx.fillStyle='#2a2429'; ctx.fillRect(0,0,w,h);
    ctx.globalAlpha=smooth(part(shot.flight,0,.2));
    ctx.drawImage(sky,0,-1024);
  }
  ctx.restore();
}

// A continuous, tapered exposure or a stepped sprite on a fixed pixel grid.
export function drawRisingStar(ctx, shot, style) {
  const {burst,flight,starX,starY}=shot;
  if (!burst || flight>=1) return;
  const gain=smooth(part(burst,0,.48))*(1-smooth(part(flight,.82,1)));
  ctx.save();
  ctx.translate(starX,starY);
  ctx.globalAlpha=gain;
  if(style==='pixel'){
    const cell=3, rows=[1,1,3,5,9,5,3,1,1];
    const tail=Math.round(9*smooth(part(flight,0,.42)));
    for(let i=tail;i>0;i--){
      ctx.fillStyle=i%3===0?'#b67341':'#ebb868';
      ctx.fillRect(-Math.ceil(i/3)*cell,(3+i*1.65|0)*cell,cell,i%3===1?cell*2:cell);
    }
    for(let y=0;y<rows.length;y++){
      const w=rows[y];
      ctx.fillStyle=y===4?'#fff4c5':'#efbb72';
      ctx.fillRect(-(w-1)*cell/2,(y-4)*cell,w*cell,cell);
    }
    ctx.fillStyle='#fffae4';ctx.fillRect(-cell,-cell,cell*3,cell*3);
  }else{
    const length=10+115*smooth(part(flight,0,.55));
    ctx.rotate(.18);
    const trail=ctx.createLinearGradient(0,0,0,length);
    trail.addColorStop(0,'#fff4d7');trail.addColorStop(.24,'#f8d292bb');
    trail.addColorStop(.65,'#de956844');trail.addColorStop(1,'#c98b6200');
    ctx.fillStyle=trail;
    ctx.beginPath();ctx.moveTo(-2.5,0);ctx.quadraticCurveTo(-1.25,length*.47,0,length);
    ctx.quadraticCurveTo(.9,length*.48,2.5,0);ctx.fill();
    const radius=19+8*Math.sin(burst*Math.PI);
    const halo=ctx.createRadialGradient(0,0,0,0,0,radius);
    for(const [p,c] of [[0,'#fff9e4'],[.1,'#fff5d9'],[.24,'#f9d29ca8'],[.55,'#ffbf742c'],[1,'#ffd48d00']]) halo.addColorStop(p,c);
    ctx.fillStyle=halo;ctx.fillRect(-radius,-radius,radius*2,radius*2);
  }
  ctx.restore();
}

export function drawClimb(ctx, shot, town) {
  if (!shot.climb || shot.burst>=1) return;
  const [x,base]=town.tree, [sx,top]=town.star, h=base-top;
  const radius=Math.max(...town.ornaments.map(p=>Math.abs(p[0]-x)));
  ctx.save(); ctx.lineCap='round';ctx.globalAlpha=1-shot.burst;
  for (let strand=0; strand<3; strand++) {
    ctx.beginPath();
    const count=Math.ceil(shot.climb*48);
    for(let i=0;i<=count;i++){
      const t=Math.min(shot.climb,i/48), angle=t*4.5+strand*2*Math.PI/3;
      const px=x+(sx-x)*t+radius*(1-t)*.84*Math.sin(angle);
      const py=base-h*t+5*(1-t)*Math.cos(angle);
      if (i===0) ctx.moveTo(px,py); else ctx.lineTo(px,py);
    }
    ctx.lineWidth=5; ctx.strokeStyle='#ffb76477';ctx.stroke();
    ctx.lineWidth=1.8; ctx.strokeStyle='#fff2bf';ctx.stroke();
  }
  ctx.restore();
}

export function drawVillageGlow(ctx,shot,town) {
  if (!shot.bloom || shot.flight>=.65) return;
  const [x,y]=town.star;
  const reach=Math.hypot(town.width,town.height)*.70;
  const radius=80+reach*shot.bloom;
  const light=ctx.createRadialGradient(x,y,0,x,y,radius);
  light.addColorStop(0,'#ffe0a2');light.addColorStop(.7,'#f6be7e');light.addColorStop(1,'#e8a46600');
  ctx.save();
  ctx.globalCompositeOperation='screen';
  const gain=shot.bloom*(1-smooth(part(shot.flight,0,.65)));
  // Screen the rendered frame in device coordinates: lit windows lift strongly,
  // while shadows in the woods and sea retain their depth.
  ctx.save();
  ctx.resetTransform();
  ctx.globalAlpha=.47*gain;
  ctx.drawImage(ctx.canvas,0,0);
  ctx.restore();
  ctx.globalAlpha=(.075+.055*Math.sin(Math.PI*shot.bloom))*Math.min(1,shot.bloom*8)*(1-smooth(part(shot.flight,0,.65)));
  ctx.fillStyle=light;ctx.fillRect(0,0,town.width,town.height);
  ctx.restore();
}

function starShape(ctx,size) {
  ctx.beginPath();
  for (let i=0;i<10;i++) {
    const angle=i*Math.PI/5-Math.PI/2, r=i%2 ? size*.36 : size;
    const px=Math.cos(angle)*r, py=Math.sin(angle)*r;
    if (i===0) ctx.moveTo(px,py); else ctx.lineTo(px,py);
  }
  ctx.closePath();
  ctx.fillStyle='#fff0c4'; ctx.fill();
}

export function drawGiftStar(ctx,town,phase) {
  if (phase<0 || phase>=1) return;
  const strength=Math.sin(Math.PI*phase)**2;
  ctx.save();
  ctx.translate(...town.star);
  ctx.globalAlpha=.91*strength;
  ctx.shadowColor='#ffdc99';ctx.shadowBlur=8;
  starShape(ctx,10+3*strength);
  ctx.restore();
}
