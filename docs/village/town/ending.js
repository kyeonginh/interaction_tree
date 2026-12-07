// All shots use the same film clock, including manual scrubbing.
export const filmDuration = 42000;
export const replayEnd = 14720/filmDuration;
const part = (p, a, b) => Math.max(0, Math.min(1, (p-a)/(b-a)));
function smooth(p) { return p*p*(3-2*p); }

export function endingShot(progress, town, reduced) {
  const ms = progress*filmDuration;
  const routes = part(ms,14720,19200);
  const climb = part(ms,19200,22080);
  const flight = part(ms,22900,29600);
  const credits = part(ms,29600,41600);
  const [x, base] = town.tree, [sx, top] = town.star;
  const rise = flight*flight*(2-flight);
  const starX = sx+9*Math.sin(flight*Math.PI)**2;
  const starY = top-(top+740)*rise;
  const gather = smooth(part(ms,15000,19200));
  const pullback = .62*smooth(part(flight,0,.82));
  const zoom = reduced ? 1 : 1+1.25*gather+.48*smooth(climb)-pullback;
  // Track the star through the treeline. Ease the camera to rest in the sky
  // as the star continues beyond the top of the projection.
  const follow = 1-(1-rise)**1.35;
  const focusY = base-20+(top-base+20)*smooth(climb) - (top+430)*follow;
  return {routes, climb, flight, credits, zoom, reduced,
    focusX:x+(starX-x)*climb, focusY, starX, starY};
}

export function frameCamera(ctx, shot, w, h) {
  if (shot.reduced) return;
  const {zoom, focusX, focusY} = shot;
  const dx = Math.max(w*(1-zoom),Math.min(0,w/2-focusX*zoom));
  const dy = Math.max(h*(1-zoom),h/2-focusY*zoom);
  ctx.setTransform(zoom,0,0,zoom,dx,shot.flight ? dy : Math.min(0,dy));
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
  const light = smooth(part(shot.climb,.87,1));
  if (!light || shot.flight >= 1) return;
  const {starX:x, starY:y, flight} = shot;
  const size = 9.5 + 7*smooth(part(flight,0,.38));
  ctx.save();
  ctx.translate(x,y);
  ctx.globalAlpha = light;

  // A handful of ember-sized lights peel off behind the moving star.
  const tail = smooth(part(flight,0,.35));
  for (let i=0; i<7 && tail>0; i++) {
    const lag = (i+1)/7;
    const dx = Math.sin(i*2.4+flight*6)*lag*9*tail;
    const dy = (4+lag*32)*tail;
    ctx.fillStyle = 'rgba(255,203,120,'+(.76-.5*lag)*tail+')';
    ctx.beginPath(); ctx.arc(dx,dy,1.35-lag*.65,0,Math.PI*2); ctx.fill();
  }
  const radius = size*2.1;
  const halo = ctx.createRadialGradient(0,0,0,0,0,radius);
  halo.addColorStop(0,'#ffcf844a');
  halo.addColorStop(.50,'#ffbd691e');
  halo.addColorStop(1,'#ffbd6900');
  ctx.fillStyle=halo; ctx.fillRect(-radius,-radius,radius*2,radius*2);

  ctx.rotate(.09*Math.sin(flight*Math.PI));
  ctx.beginPath();
  for (let i=0;i<10;i++) {
    const angle=i*Math.PI/5-Math.PI/2, r=i%2 ? size*.36 : size;
    const px=Math.cos(angle)*r, py=Math.sin(angle)*r;
    if (i===0) ctx.moveTo(px,py); else ctx.lineTo(px,py);
  }
  ctx.closePath();
  ctx.fillStyle='#fff0c4'; ctx.fill();
  ctx.restore();
}
