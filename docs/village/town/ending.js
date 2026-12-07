// All shots use the same film clock, including manual scrubbing.
export const filmDuration = 32000;
export const replayEnd = .46;
const part = (p, a, b) => Math.max(0, Math.min(1, (p-a)/(b-a)));
function smooth(p) { return p*p*(3-2*p); }

export function endingShot(progress, town, reduced) {
  const routes = part(progress, replayEnd, .60);
  const climb = part(progress,.60,.69);
  const flight = part(progress,.69,.86);
  const credits = part(progress,.83,.99);
  const [x, base] = town.tree, top = town.star[1];
  const lanternX = x+25+Math.sin(flight*Math.PI*1.4)*16;
  const lanternY = base-16-(base-top+120)*smooth(flight);
  // Follow the star up, then open the frame back towards the plaza for lift-off.
  const gather = smooth(part(progress,.47,.60));
  const reframe = smooth(part(progress,.674,.72));
  const widen = 1-smooth(part(progress,.83,.98));
  const zoom = reduced ? 1 : 1+widen*(1.25*gather+.48*smooth(climb));
  const focusY = (base-20+(top-base+20)*smooth(climb))*(1-reframe)+lanternY*reframe;
  return {routes, climb, flight, credits, zoom,
    focusX: x+(lanternX-x)*reframe, focusY,
    lanternX, lanternY, lanternOpacity:smooth(part(progress,.677,.71))*(1-smooth(part(progress,.84,.90)))};
}

export function frameCamera(ctx, shot, w, h) {
  const {zoom, focusX, focusY} = shot;
  // Clamp the crop inside the actual artwork even near the top of the forest.
  const shift = (focus, size) => Math.max(size*(1-zoom), Math.min(0, size/2-focus*zoom));
  ctx.setTransform(zoom,0,0,zoom,shift(focusX,w),shift(focusY,h));
}

export function drawLantern(ctx, shot) {
  if (!shot.lanternOpacity) return;
  ctx.save();
  ctx.translate(shot.lanternX, shot.lanternY);
  const size = 1+.42*smooth(part(shot.flight,0,.55));
  ctx.scale(size,size);
  ctx.rotate(.035*Math.sin(shot.flight*Math.PI*2));
  ctx.globalAlpha = shot.lanternOpacity;
  const glow = ctx.createRadialGradient(0,0,2,0,0,37);
  glow.addColorStop(0,'#ffcb6a9e'); glow.addColorStop(.42,'#ffac4e3b'); glow.addColorStop(1,'#ff984400');
  ctx.fillStyle=glow; ctx.fillRect(-37,-37,74,74);
  const paper=ctx.createLinearGradient(-9,-12,8,10);
  paper.addColorStop(0,'#f39958'); paper.addColorStop(.45,'#ffe8a5'); paper.addColorStop(1,'#ffa34f');
  ctx.fillStyle=paper;
  ctx.beginPath(); ctx.moveTo(-8,-11); ctx.quadraticCurveTo(0,-15,8,-11);
  ctx.quadraticCurveTo(11,-4,6,9); ctx.quadraticCurveTo(0,12,-6,9);
  ctx.quadraticCurveTo(-11,-4,-8,-11); ctx.fill();
  ctx.lineWidth=.7; ctx.strokeStyle='#a05b3980'; ctx.beginPath();
  ctx.moveTo(-4,-12);ctx.quadraticCurveTo(-6,-2,-3,9);
  ctx.moveTo(4,-12);ctx.quadraticCurveTo(6,-2,3,9);ctx.stroke();
  ctx.fillStyle='#a55b36';ctx.beginPath();ctx.ellipse(0,9,5.8,1.7,0,0,Math.PI*2);ctx.fill();
  ctx.fillStyle='#fff3b9';ctx.beginPath();ctx.ellipse(0,8,1.6,2.5,0,0,Math.PI*2);ctx.fill();
  ctx.restore();
}
