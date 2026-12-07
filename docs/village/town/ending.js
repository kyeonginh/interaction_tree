export const filmDuration = 30000;
const part = (p, a, b) => Math.max(0, Math.min(1, (p-a)/(b-a)));
function smooth(p) { return p*p*(3-2*p); }
const mix = (a,b,t)=>a+(b-a)*t;

export function endingShot(ms, town, reduced, streets) {
  const lines=smooth(part(ms,250,1650));
  const routes=smooth(part(ms,3100,9700));
  const climb=part(ms,9700,11900);
  const burst=part(ms,11900,12700);
  const bloom=smooth(part(ms,11900,13900));
  const flight=part(ms,14800,19400);
  const credits=part(ms,19400,29700);
  const [sx,top]=town.star;
  const rise=flight*flight*(2-flight);
  const starX=sx+9*Math.sin(flight*Math.PI)**2;
  const starY=top-(top+740)*rise;
  const center=[town.width/2,town.height/2];
  const [x,y]=streets.follow(routes);
  const track=smooth(part(ms,1150,3100))*(1-smooth(part(ms,11100,13500)));
  const ascent=smooth(part(ms,14200,16800));
  const follow=1-(1-rise)**1.35;
  const zoom=reduced?1.22:1.22+.88*track+.63*ascent-.25*flight;
  const focusX=reduced?center[0]:mix(mix(center[0],x,track),starX,ascent);
  const focusY=reduced?center[1]:mix(mix(center[1],mix(y,top,smooth(climb)),track),top-(top+490)*follow,ascent);
  return {lines,routes,climb,burst,bloom,flight,credits,zoom,reduced,focusX,focusY,starX,starY};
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

export function drawRisingStar(ctx, shot) {
  const light = smooth(part(shot.burst,0,.16));
  if (!light || shot.flight >= 1) return;
  const {starX:x, starY:y, flight} = shot;
  const pop = shot.reduced ? 0 : Math.sin(Math.PI*shot.burst)*(1-shot.burst);
  const size = 27 + 23*pop - 8*smooth(flight);
  ctx.save();
  ctx.translate(x,y);
  ctx.globalAlpha = light;

  const radius = size*2.1;
  const halo = ctx.createRadialGradient(0,0,0,0,0,radius);
  halo.addColorStop(0,'#ffcf844a');
  halo.addColorStop(.50,'#ffbd691e');
  halo.addColorStop(1,'#ffbd6900');
  ctx.fillStyle=halo; ctx.fillRect(-radius,-radius,radius*2,radius*2);

  if (pop>0) {
    ctx.strokeStyle='rgba(255,217,143,'+pop+')';ctx.lineWidth=2;
    ctx.beginPath();
    for(let i=0;i<10;i++){
      const a=i*Math.PI/5, inner=size+5, outer=inner+22*pop;
      ctx.moveTo(inner*Math.cos(a),inner*Math.sin(a));ctx.lineTo(outer*Math.cos(a),outer*Math.sin(a));
    }
    ctx.stroke();
  }
  ctx.rotate(.09*Math.sin(flight*Math.PI));
  starShape(ctx,size);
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
