export const filmDuration = 38000;
const part = (p, a, b) => Math.max(0, Math.min(1, (p-a)/(b-a)));
function smooth(p) { return p*p*(3-2*p); }
const mix = (a,b,t)=>a+(b-a)*t;

export function endingShot(ms, town, reduced, route) {
  const laneFade=smooth(part(ms,1500,2600))*(1-smooth(part(ms,11900,13100)));
  // Let the moving front and the street camera share one exterior-to-plaza clock.
  const thread=route.progress(ms);
  const lines=smooth(part(ms,155,340));
  const climb=part(ms,15700,17200);
  const burst=part(ms,17200,17950);
  const bloom=smooth(part(ms,17200,19700));
  const flight=part(ms,19700,24000);
  const credits=part(ms,24000,37800);
  const [sx,top]=town.star;
  const rise=flight*flight*(2-flight);
  const starX=sx+185*rise;
  const starY=top-(top+740)*rise;
  const center=[town.width/2,town.height/2];
  const track=smooth(part(ms,800,3300))*(1-smooth(part(ms,11600,13100)));
  const plaza=smooth(part(ms,11600,13100))*(1-smooth(part(ms,18000,19400)));
  const plazaY=(town.tree[1]+top)/2;
  const ascent=smooth(part(ms,19100,21700));
  const follow=1-(1-rise)**1.35;
  const zoom=reduced?1.22:1.22+.52*track+.58*plaza+.35*ascent-.15*flight;
  const [headX,headY]=route.map(route.at(route.total*thread));
  const focusX=reduced?center[0]:mix(mix(mix(center[0],town.tree[0],plaza),headX,track),starX,ascent);
  const focusY=reduced?center[1]:mix(mix(mix(center[1],plazaY,plaza),headY,track),top-(top+490)*follow,ascent);
  return {laneFade,seconds:ms/1000,thread,lines,climb,burst,bloom,flight,credits,zoom,reduced,focusX,focusY,starX,starY};
}

export function frameCamera(ctx,shot,w,h) {
  const {zoom,focusX,focusY}=shot;
  const dx=Math.max(w*(1-zoom),Math.min(0,w/2-focusX*zoom));
  const dy=Math.max(h*(1-zoom),h/2-focusY*zoom);
  ctx.setTransform(zoom,0,0,zoom,dx,shot.flight?dy:Math.min(0,dy));
}

// Fixed winter constellations frame the meteor and leave the credit column clear.
function paintWinterStars(ctx,w){
  ctx.save();
  for(let i=1;i<=100;i++){
    const x=w*((i*.61803399+.11)%1);
    const y=80+780*((i*.41421356+.09*Math.sin(i*2.7)+1)%1);
    ctx.fillStyle=i%5?'#cfbfab66':'#eddfc4a8';
    ctx.beginPath();ctx.arc(x,y,i%5?.7:1.05,0,Math.PI*2);ctx.fill();
  }
  const reindeer=[
    [-77,11],[-55,15],[-24,9],[4,13],[22,-13],[37,-24],[54,-19],
    [30,-40],[15,-45],[7,-59],[24,-54],[40,-44],[48,-57],
    [3,37],[24,51],[41,45],[-39,35],[-63,43],[-78,65],[-53,68],
    [-19,49],[-12,62]
  ];
  constellation(ctx,w*.765,428,reindeer,[[0,1,2,3,4,5,6],[5,7,8,9],[8,10],[7,11,12],
    [3,13,14,15],[1,16,17,18],[16,19],[13,20,21]],[1,3,5,9,14,18]);
  // Upturned runners and a high seat give the sleigh a readable silhouette.
  constellation(ctx,w*.42,430,
    [[-64,-27],[-49,-24],[-40,-3],[-10,0],[19,-6],[34,-20],[42,-15],
     [30,3],[12,12],[-38,15],[-51,5],[-32,27],[16,23],[38,17],[49,5],[4,11],[9,24]],
    [[0,1,2,3,4,5,6,7,8,9,10,0],[9,11],[15,16], [11,12,13,14]], [0,3,5,11,14]);
  constellation(ctx,w*.835,670,
    [[-9,-28],[-1,-38],[8,-28],[19,-16],[23,8],[34,23],[8,20],[-21,23],
     [-36,29],[-25,10],[-22,-10],[0,30],[-6,20]],
    [[0,1,2,0,10,9,8,7,6,5,4,3,2],[12,11,6]], [1,4,8,11]);
  ctx.restore();
}
function constellation(ctx,x,y,stars,chains,bright){
  ctx.save();ctx.translate(x,y);
  ctx.strokeStyle='#c9aa807f';ctx.lineWidth=.95;
  for(const chain of chains){
    ctx.beginPath();ctx.moveTo(...stars[chain[0]]);
    for(const id of chain.slice(1))ctx.lineTo(...stars[id]);
    ctx.stroke();
  }
  for(const [i,[x,y]] of stars.entries()){
    const main=bright.includes(i),r=main?2.1:1.35;
    if(main){
      const halo=ctx.createRadialGradient(x,y,0,x,y,6);
      halo.addColorStop(0,'#ffdb9f91');halo.addColorStop(1,'#ffdb9f00');
      ctx.fillStyle=halo;ctx.fillRect(x-6,y-6,12,12);
    }
    ctx.fillStyle=main?'#ffebbf':'#d6c5ab';ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fill();
  }
  ctx.restore();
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
  paintWinterStars(brush,w);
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
  const {burst,flight,starX,starY}=shot;
  if (!burst || flight>=1) return;
  const gain=smooth(part(burst,0,.48))*(1-smooth(part(flight,.82,1)));
  ctx.save();
  ctx.translate(starX,starY);
  ctx.globalAlpha=gain;
  const length=10+115*smooth(part(flight,0,.55));
  ctx.rotate(.18);
  const trail=ctx.createLinearGradient(0,0,0,length);
  trail.addColorStop(0,'#fff4d7');trail.addColorStop(.24,'#f8d292bb');
  trail.addColorStop(.65,'#de956844');trail.addColorStop(1,'#c98b6200');
  ctx.fillStyle=trail;
  ctx.beginPath();ctx.moveTo(-2.5,0);ctx.quadraticCurveTo(-1.25,length*.47,0,length);
  ctx.quadraticCurveTo(.9,length*.48,2.5,0);ctx.fill();
  if(!shot.reduced && burst<1){
    ctx.strokeStyle='#fff2c8';ctx.lineWidth=1.4;
    for(let i=0;i<8;i++){
      const a=i*Math.PI/4, inner=3+15*burst, outer=inner+(i%2?9:19)*Math.sin(Math.PI*burst);
      ctx.beginPath();ctx.moveTo(inner*Math.cos(a),inner*Math.sin(a));ctx.lineTo(outer*Math.cos(a),outer*Math.sin(a));ctx.stroke();
    }
  }
  const radius=19+14*Math.sin(burst*Math.PI);
  const halo=ctx.createRadialGradient(0,0,0,0,0,radius);
  for(const [p,c] of [[0,'#fff9e4'],[.1,'#fff5d9'],[.24,'#f9d29ca8'],[.55,'#ffbf742c'],[1,'#ffd48d00']]) halo.addColorStop(p,c);
  ctx.fillStyle=halo;ctx.fillRect(-radius,-radius,radius*2,radius*2);
  ctx.restore();
}

export function drawClimb(ctx, shot, town) {
  if (!shot.climb || shot.burst>=1) return;
  const [x,base]=town.tree, [sx,top]=town.star, h=base-top;
  const radius=Math.max(...town.ornaments.map(p=>Math.abs(p[0]-x)));
  ctx.save();ctx.lineCap='round';ctx.globalAlpha=1-shot.burst;
  const heads=shot.reduced?2:4;
  for(let strand=0;strand<heads;strand++){
    const head=shot.climb**(1+.09*strand);
    const start=Math.max(0,head-.30);
    const phase=strand*2*Math.PI/heads;
    const position=t=>{
      const angle=t*8+phase;
      return [mix(x,sx,t)+radius*(1-t)*.91*Math.sin(angle),
        base-h*t+6*(1-t)*Math.cos(angle)];
    };
    ctx.beginPath();
    // Intersect the trail with each camera-facing half turn. Including the
    // exact silhouette crossings keeps the line continuous up to either edge.
    for(let turn=0;turn<=2;turn++){
      const middle=turn*2*Math.PI;
      const from=Math.max(start,(middle-Math.PI/2-phase)/8);
      const to=Math.min(head,(middle+Math.PI/2-phase)/8);
      if(from>=to)continue;
      ctx.moveTo(...position(from));
      const steps=Math.ceil((to-from)*80);
      for(let i=1;i<=steps;i++)ctx.lineTo(...position(mix(from,to,i/steps)));
    }
    ctx.strokeStyle='#ffc77766';ctx.lineWidth=7;ctx.stroke();
    ctx.strokeStyle=strand%2?'#ffda96':'#fff2ce';ctx.lineWidth=2.2;ctx.stroke();
    const front=Math.cos(head*8+phase);
    if(front<=0)continue;
    const [px,py]=position(head);
    ctx.save();ctx.globalAlpha*=Math.min(1,front/.2);
    const glow=ctx.createRadialGradient(px,py,0,px,py,10);
    glow.addColorStop(0,'#fff5d7');glow.addColorStop(.25,'#ffe2a3');
    glow.addColorStop(1,'#ffc57600');ctx.fillStyle=glow;ctx.fillRect(px-10,py-10,20,20);ctx.restore();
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
