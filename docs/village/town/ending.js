// All shots use the same film clock, including manual scrubbing.
export const filmDuration = 32000;
export const replayEnd = .46;
const part = (p, a, b) => Math.max(0, Math.min(1, (p-a)/(b-a)));
function smooth(p) { return p*p*(3-2*p); }

export function endingShot(progress, town, reduced) {
  const routes = part(progress, replayEnd, .60);
  const climb = part(progress,.60,.69);
  const flight = part(progress,.716,.865);
  const credits = part(progress,.866,.99);
  const [x, base] = town.tree, [sx, top] = town.star;
  const rise = flight*flight*(2-flight);
  const starX = sx+9*Math.sin(flight*Math.PI)**2;
  const starY = top-(top+80)*rise;
  const gather = smooth(part(progress,.47,.60));
  const widen = 1-smooth(part(progress,.86,.985));
  const zoom = reduced ? 1 : 1+widen*(1.25*gather+.48*smooth(climb));
  // Follow the lift at first, then let the star overtake the camera.
  const focusY = base-20+(top-base+20)*smooth(climb)-(top-starY)*.66;
  return {routes, climb, flight, credits, zoom, focusX:x+(starX-x)*climb, focusY, starX, starY};
}

export function frameCamera(ctx, shot, w, h) {
  const {zoom, focusX, focusY} = shot;
  // Clamp the crop inside the actual artwork even near the top of the forest.
  const shift = (focus, size) => Math.max(size*(1-zoom), Math.min(0, size/2-focus*zoom));
  ctx.setTransform(zoom,0,0,zoom,shift(focusX,w),shift(focusY,h));
}

export function drawRisingStar(ctx, shot) {
  const light = smooth(part(shot.climb,.87,1));
  if (!light || shot.flight >= 1) return;
  const {starX:x, starY:y, flight} = shot;
  const size = 6.4 + 3.4*smooth(part(flight,0,.4));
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
  const radius = size*3.6;
  const glow = ctx.createRadialGradient(0,0,0,0,0,radius);
  glow.addColorStop(0,'#fff5b8'); glow.addColorStop(.25,'#ffd279b8'); glow.addColorStop(1,'#ffad4600');
  ctx.fillStyle=glow; ctx.fillRect(-radius,-radius,radius*2,radius*2);
  ctx.rotate(.13*Math.sin(flight*Math.PI));
  ctx.beginPath();
  for (let i=0;i<10;i++) {
    const angle=i*Math.PI/5-Math.PI/2, r=i%2 ? size*.42 : size;
    const px=Math.cos(angle)*r, py=Math.sin(angle)*r;
    if (i===0) ctx.moveTo(px,py); else ctx.lineTo(px,py);
  }
  ctx.closePath(); ctx.fillStyle='#fff3c0'; ctx.fill();
  ctx.restore();
}
