export const filmDuration = 48000;
const part = (p, a, b) => Math.max(0, Math.min(1, (p-a)/(b-a)));
function smooth(p) { return p*p*(3-2*p); }
const mix = (a,b,t)=>a+(b-a)*t;

export function endingShot(ms, town, reduced, route) {
  const yaw=reduced?0:.34*smooth(part(ms,11600,29500));
  const laneFade=ms<11600?smooth(part(ms,1500,2600)):0;
  const thread=route.progress(ms);
  const lines=smooth(part(ms,155,340));
  const strand=part(ms,13650,23750);
  const burst=smooth(part(ms,24100,reduced?25100:24700));
  const shade=(reduced?.14:.24)*smooth(part(ms,11500,15500))*(1-smooth(part(ms,24700,26900)));
  const bloom=smooth(part(ms,24600,26500));
  const flight=part(ms,28200,34200);
  const credits=part(ms,34200,47800);
  const [sx,top]=town.star;
  const rise=flight*flight*(2-flight);
  const starX=sx+185*rise;
  const starY=top-(top+740)*rise;
  const center=[town.width/2,town.height/2];
  const track=smooth(part(ms,800,3300))*(1-smooth(part(ms,9700,11600)));
  const plaza=smooth(part(ms,9700,11600))*(1-smooth(part(ms,28700,31800)));
  const plazaY=(town.tree[1]+top)/2;
  const ascent=smooth(part(ms,27900,30300));
  const follow=1-(1-rise)**1.35;
  const heldPlaza=ms>=11600 && ms<28200;
  const zoom=reduced?(heldPlaza?3.07:1.22):1.22+.52*track+1.85*plaza+.35*ascent-.15*flight;
  const [headX,headY]=route.map(route.at(route.total*thread));
  const focusX=reduced?(heldPlaza?town.tree[0]:center[0]):mix(mix(mix(center[0],town.tree[0],plaza),headX,track),starX,ascent);
  const focusY=reduced?(heldPlaza?plazaY:center[1]):mix(mix(mix(center[1],plazaY,plaza),headY,track),top-(top+490)*follow+115*Math.sin(flight*Math.PI),ascent);
  return {yaw,laneFade,strand,seconds:ms/1000,thread,lines,burst,shade,bloom,flight,credits,zoom,reduced,focusX,focusY,starX,starY};
}

export function frameCamera(ctx,shot,w,h) {
  const {zoom,focusX,focusY}=shot;
  const dx=Math.max(w*(1-zoom),Math.min(0,w/2-focusX*zoom));
  const dy=Math.max(h*(1-zoom),h/2-focusY*zoom);
  ctx.setTransform(zoom,0,0,zoom,dx,shot.flight?dy:Math.min(0,dy));
}

// A seeded sky stays still while the camera follows the meteor.
function paintWinterStars(ctx,w){
  let seed=1125;
  function random(){
    seed=(Math.imul(seed,1664525)+1013904223)>>>0;
    return seed/4294967296;
  }
  function speck(x,y,r,alpha){
    ctx.globalAlpha=alpha;
    ctx.fillStyle='#f7dfbd';
    ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fill();
  }
  function bandX(y){
    return w*.62+(y-285)*.49+53*Math.sin((y-285)/200);
  }
  ctx.save();
  // Broken clouds of warm stardust spread away from the final meteor track.
  for(let i=0;i<150;i++){
    const y=random()*1024, x=bandX(y)+(random()+random()-1)*76;
    const r=14+random()*48;
    const dust=ctx.createRadialGradient(x,y,0,x,y,r);
    dust.addColorStop(0,'rgba(197,158,121,.046)');dust.addColorStop(1,'rgba(197,158,121,0)');
    ctx.fillStyle=dust;ctx.fillRect(x-r,y-r,r*2,r*2);
  }
  for(let i=0;i<2600;i++){
    const y=random()*1090;
    const x=i%4 ? bandX(y)+(random()+random()+random()-1.5)*(38+76*random()) : random()*w;
    speck(x,y,.25+random()**3*1.1,.14+random()*.49);
  }
  ctx.restore();
}
function paintReindeer(ctx,w){
  const reindeer=[
    [-77,11],[-55,15],[-24,9],[4,13],[22,-13],[37,-24],[54,-19],
    [30,-40],[15,-45],[7,-59],[24,-54],[40,-44],[48,-57],
    [3,37],[24,51],[41,45],[-39,35],[-63,43],[-78,65],[-53,68],
    [-19,49],[-12,62]
  ];
  constellation(ctx,w*.695,348,reindeer,[[0,1,2,3,4,5,6],[5,7,8,9],[8,10],[7,11,12],
    [3,13,14,15],[1,16,17,18],[16,19],[13,20,21]],[1,3,5,9,14,18]);
}
function constellation(ctx,x,y,stars,chains,bright){
  ctx.save();ctx.translate(x,y);
  ctx.strokeStyle='#cfad7d75';ctx.lineWidth=.8;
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
    ctx.scale(1,h/780);ctx.translate(0,-160);
    ctx.drawImage(sky,0,0);
  } else {
    // Let the roofs and lamps recede into the horizon. The rising star is
    // drawn afterwards and retains its full contrast against the dusk.
    ctx.globalAlpha=.55*smooth(part(shot.flight,.025,.62));
    ctx.fillStyle='#2a2429'; ctx.fillRect(0,0,w,h);
    ctx.globalAlpha=smooth(part(shot.flight,0,.2));
    ctx.translate(0,-1024);ctx.drawImage(sky,0,0);
  }
  // The figure appears a beat after the meteor fades, then dissolves before the roll.
  const reveal=smooth(part(shot.seconds,34.1,35.3))*(1-smooth(part(shot.seconds,36.1,37.6)));
  if(reveal>0){
    ctx.globalAlpha=reveal;
    paintReindeer(ctx,w);
  }
  ctx.restore();
}

export function drawRisingStar(ctx, shot, rays=true) {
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
  if(rays && !shot.reduced && burst<1){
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
  // Folded brass facets around the warm inset lamp.
  const size=10*(1-.45*flight),rim=Array.from({length:10},(_,i)=>{
    const angle=i*Math.PI/5-Math.PI/2,r=size*(i%2?.44:1);
    return [r*Math.cos(angle),r*Math.sin(angle)];
  });
  for(let i=0;i<10;i++){
    const tip=rim[i],edge=rim[(i+1)%10];
    const facet=ctx.createLinearGradient(0,0,...tip);
    facet.addColorStop(0,'#fffae0');facet.addColorStop(1,i%2?'#d59a55':'#ffe3a0');
    ctx.fillStyle=facet;ctx.beginPath();ctx.moveTo(0,0);ctx.lineTo(...tip);ctx.lineTo(...edge);ctx.fill();
  }
  ctx.restore();
}

export function drawVillageGlow(ctx,shot,town) {
  if(shot.shade>0){
    ctx.save();
    ctx.resetTransform();
    ctx.globalAlpha=shot.shade;
    ctx.fillStyle='#0e0c10';
    ctx.fillRect(0,0,ctx.canvas.width,ctx.canvas.height);
    ctx.restore();
  }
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
  ctx.globalAlpha=.23*gain;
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
