import {plazaPieces,drawPlaza} from './plaza.js';
import {snowCoverMask} from './snow-cover.js';
import {endingRoute} from './ending-route.js?v=2';
import {streetPlan, scatterAdmissions} from './town-plan.js?v=2';
import {streetLights, buildingLights} from './festival.js?v=3';
import {frontageReflections} from './reflections.js?v=4';
import {pathLanterns} from './path-lanterns.js?v=3';
import {villageHistory} from './history.js?v=3';
import {endingRoads} from './ending-roads.js?v=4';
import {drawGiftStar, drawClimb, drawVillageGlow, endingShot, frameCamera, drawSky, drawRisingStar, filmDuration} from './ending.js?v=13';
const byId = id => document.getElementById(id);
const stage = byId('stage');
const canvas = byId('town'), ctx = canvas.getContext('2d');
const weather = byId('weather').getContext('2d');
const W = canvas.width, H = canvas.height;
const motion = matchMedia('(prefers-reduced-motion: reduce)');
const controls = ['guests', 'sales', 'gifts'].map(byId);
const history = villageHistory();
const state = {...history.latest};
const units = {guests: '명', sales: '건', gifts: '회'};
const clamp = x => Math.max(0, Math.min(1, x));
const ease = x => 1 - (1 - clamp(x)) ** 3;
const version = new URL(import.meta.url).search;
let town, images, sorted, selected = -1, arrivals = [], streets, frame = 0;
let lightFrom = 0, lightStart = -Infinity, burstStart = -Infinity;
let giftFrom = 0;
let lastWeather = false, dirty = true;
let visibleStreet, drawStreetLights, drawReflections, pathLights;
const purchaseButton = document.querySelector('[data-increment="sales"]');
const purchaseLimit = Number(byId('sales').max);
let playing=false, film=false, elapsed=0, started=0;
const seek=byId('ending-seek');
let route,planters;
let lane, lanePending=false, scrubbing=false, resumeAfterScrub=false;
function prepareLane(){
  if(lanePending || !town) return;
  lanePending=true;
  import('./lane/street.js?v=3').then(m=>m.createLane(town,route,streets,planters,maskAtDepth??=snowCoverMask())).then(view=>{
    lane=view;stage.insertBefore(view.canvas,byId('weather'));dirty=true;schedule();
  }).catch(()=>{/* Keep the same street and light cue in the overhead view on Canvas-only devices. */});
}
function filmTime(t) {
  return Math.min(filmDuration,elapsed+(playing?Math.max(0,t-started):0));
}
function playerControls(ms) {
  byId('play-ending').disabled=playing;
  byId('pause-ending').disabled=!playing;
  byId('stop-ending').disabled=!film;
  const label='0:'+String(Math.floor(ms/1000)).padStart(2,'0');
  if(!scrubbing) seek.value=String(ms/1000);
  seek.disabled=!town;
  const spoken=Math.floor(ms/1000)+'초 / '+filmDuration/1000+'초';
  if(seek.getAttribute('aria-valuetext')!==spoken) seek.setAttribute('aria-valuetext',spoken);
  if(byId('ending-time').textContent!==label) byId('ending-time').textContent=label;
}
function stopEnding() {
  playing=false;film=false;elapsed=0;scrubbing=false;resumeAfterScrub=false;
  playerControls(0);dirty=true;schedule();
}

function streetMask() {
  // The tree is baked into the backdrop. Keep street lighting behind its canopy.
  const path = new Path2D();
  path.rect(0, 0, W, H);
  const [x, base] = town.tree;
  const top = town.star[1], height = base-top;
  const radius = Math.max(...town.ornaments.map(p => Math.abs(p[0]-x))) * 1.16;
  const profile = [[0,0],[.11,.20],[.105,.28],[.26,.39],[.23,.42],
                   [.44,.56],[.39,.57],[.65,.72],[.58,.74],[.85,.88],
                   [.76,.89],[1,.97],[.69,1.025],[0,1.04]];
  path.moveTo(x,top);
  for(const [w,h] of profile) path.lineTo(x+w*radius,top+h*height);
  for(const [w,h] of [...profile].reverse()) path.lineTo(x-w*radius,top+h*height);
  path.closePath();
  return path;
}
function salesAt(t) {
  if (motion.matches) return state.sales;
  return lightFrom + (state.sales-lightFrom)*ease((t-lightStart)/850);
}
function change(key, value, play = false) {
  const now = performance.now(), old = state[key];
  if(film) stopEnding();
  history.record(key,value);
  if (key === 'sales') {
    lightFrom = salesAt(now);
    lightStart = motion.matches ? -Infinity : now;
  }
  if (key === 'guests') {
    arrivals.length = value;
    for (let i=old; i<value; i++) arrivals[i] = now + Math.min(260,(i-old)*18);
  }
  if (key === 'gifts') {
    giftFrom = giftLightAt(now);
    stormFrom = stormAt(now);
    burstStart = play && value>old ? now : -Infinity;
  }
  state[key] = value;
  refreshControls();
  dirty = true;
  schedule();
}
function refreshControls() {
  for (const input of controls) {
    if (input.id === "gifts") {
      input.max = Math.max(Number(input.max), state[input.id]);
    }
    input.value = state[input.id];
    const label = state[input.id] + units[input.id];
    byId(input.id+'-value').textContent = label;
    input.setAttribute('aria-valuetext', label);
  }
  purchaseButton.disabled = state.sales >= purchaseLimit;

  for (const key of ['guests','sales','gifts']) {
    byId('total-'+key).textContent = state[key]+units[key];
  }
}
function showCredits(progress) {
  const credits = byId('credits');
  credits.hidden = progress <= 0;
  if (credits.hidden) return;
  const roll = motion.matches ? .5 : progress;
  credits.style.setProperty('--roll-top',(100*(1-roll))+'%');
  credits.style.setProperty('--roll-offset',(-100*roll)+'%');
}
function radial(x,y,rx,ry,color) {
  ctx.save(); ctx.translate(x,y); ctx.scale(rx,ry);
  const g=ctx.createRadialGradient(0,0,0,0,0,1);
  for (const [at, shade] of color) g.addColorStop(at,shade);
  ctx.fillStyle=g; ctx.fillRect(-1,-1,2,2); ctx.restore();
}
function dot(x,y,r,color) {
  ctx.beginPath(); ctx.arc(x,y,r,0,Math.PI*2); ctx.fillStyle=color; ctx.fill();
}
function giftLightAt(t) {
  const age = t-burstStart;
  if (!state.gifts || age >= 5500) return 0;
  if (motion.matches) return .76;
  const rise = giftFrom + (.86-giftFrom)*ease(age/480);
  return rise*(1-clamp((age-3100)/2400));
}
// The exported ornament list follows the garlands from the lowest branch upward.
function litOrnaments(gifts) {
  if (gifts <= 0) return 0;
  const progress = clamp((gifts-1)/149);
  return 3 + Math.floor((town.ornaments.length-3)*progress);
}
let litTreePatch, previousLitCount;
function treeUplight(count) {
  if (count === previousLitCount) return litTreePatch;
  const base = images['tree-glow'];
  litTreePatch ??= document.createElement('canvas');
  litTreePatch.width = base.width;
  litTreePatch.height = base.height;
  const brush = litTreePatch.getContext('2d');
  brush.drawImage(base,0,0);
  // Feather the top edge just above the highest bulb that has been switched on.
  const highest = Math.min(...town.ornaments.slice(0,count).map(p => p[1]));
  const top = highest-town.treeGlowOrigin[1];
  const mask = brush.createLinearGradient(0,top-10,0,top+3);
  mask.addColorStop(0,'transparent'); mask.addColorStop(1,'white');
  brush.globalCompositeOperation='destination-in';
  brush.fillStyle=mask;brush.fillRect(0,0,base.width,base.height);
  brush.globalCompositeOperation='source-over';
  previousLitCount=count;
  return litTreePatch;
}
function drawTree(t,count,power,film) {
  if (!count) return;
  ctx.globalAlpha=power;
  const shimmer = !motion.matches && !film && t-burstStart<5500;
  for(let index=0; index<count; index++) {
    const [px,py] = town.ornaments[index];
    const wave=shimmer ? Math.max(0,Math.sin((t-burstStart)*.004+index*2.4))**5 : 0;
    const r=5.4+wave*4;
    radial(px,py,r,r,[[0,'#fff9d9'],[.30,'#ffd674d9'],[1,'#ffbd4900']]);
    dot(px,py,1.5+.7*wave,'#fff7d6');
    if(wave>.65 && index%3===0){
      ctx.strokeStyle='#fff5d3';ctx.lineWidth=1.1;ctx.beginPath();
      ctx.moveTo(px-3.8*wave,py);ctx.lineTo(px+3.8*wave,py);
      ctx.moveTo(px,py-5*wave);ctx.lineTo(px,py+5*wave);ctx.stroke();
    }
  }
  ctx.globalAlpha=1;
}
// Composite the fixed-camera snow once per depth. Flurries, lighting and
// falling buildings can then reuse the same backdrop and sprite atlas.
const winterFrames={}, fullSnow={};
let maskAtDepth,previousDepth=-1;
function snowCanvas(base){
  const c=document.createElement('canvas');c.width=base.width;c.height=base.height;
  return c;
}
function finalSnow(name){
  const c=snowCanvas(images[name]),brush=c.getContext('2d');
  brush.drawImage(images[name],0,0);
  brush.drawImage(images[name+'-dusting'],0,0);
  brush.drawImage(images[name+'-deep'],0,0);
  brush.globalCompositeOperation='source-atop';
  brush.fillStyle=name==='ground'?'rgba(4,4,3,.5823)':'rgba(4,4,3,.6551)';
  brush.fillRect(0,0,c.width,c.height);
  brush.globalCompositeOperation='source-over';
  if(name==='buildings')brush.drawImage(images['shop-details'],0,0);
  return c;
}
function settledFrames(depth){
  if(!depth)return images;
  if(depth===previousDepth)return winterFrames;
  maskAtDepth??=snowCoverMask();
  const mask=maskAtDepth(depth);
  for(const name of ['ground','buildings','shop-light']){
    const c=winterFrames[name]??=snowCanvas(images[name]),brush=c.getContext('2d');
    brush.clearRect(0,0,c.width,c.height);
    if(name==='shop-light'){
      brush.drawImage(images[name],0,0);
      brush.save();brush.globalCompositeOperation='lighter';brush.globalAlpha=.82*depth;
      brush.drawImage(images['snow-window-glow'],0,0);brush.restore();
    }else{
      fullSnow[name]??=finalSnow(name);
      brush.drawImage(fullSnow[name],0,0);
      if(depth<1){
        brush.save();brush.globalCompositeOperation='destination-in';brush.fillStyle=mask;
        brush.fillRect(0,0,c.width,c.height);
        brush.globalCompositeOperation='destination-over';brush.drawImage(images[name],0,0);
        brush.restore();
      }
    }
  }
  const tree=winterFrames['tree-occlusion']??=snowCanvas(images['tree-occlusion']);
  const brush=tree.getContext('2d');
  brush.clearRect(0,0,tree.width,tree.height);brush.drawImage(images['tree-occlusion'],0,0);
  brush.save();brush.globalCompositeOperation='source-in';brush.drawImage(winterFrames.ground,0,0);brush.restore();
  previousDepth=depth;
  return winterFrames;
}
let filmSnow=0;
function paint(t) {
  const ms=filmTime(t);
  if (playing && ms>=filmDuration) {playing=false;elapsed=filmDuration;}
  playerControls(ms);
  stage.classList.toggle('in-ending',film);
  const shot=endingShot(ms,town,motion.matches,route);
  const depth=clamp(state.gifts/150);
  filmSnow=Math.max(depth,.30*shot.laneFade)*(1-clamp(shot.flight/.25))*(lane?1-shot.laneFade:1);
  if(lane){
    lane.canvas.hidden=shot.laneFade===0;
    if(shot.laneFade>0){
      lane.canvas.style.opacity=shot.laneFade;
      lane.draw(shot,state);
      if(shot.laneFade===1){showCredits(0);return;}
    }
  }
  const settledScene = settledFrames(depth);
  ctx.save();
  frameCamera(ctx,shot,W,H);
  ctx.drawImage(settledScene.ground,0,0);
  const sales = film ? state.sales : salesAt(t);
  const guestCount = state.guests;
  let settled = guestCount;
  while (!film && !motion.matches && settled && arrivals[settled-1] !== undefined && t < arrivals[settled-1]+500) settled--;
  pathLights.ground(ctx, sales);
  drawReflections(ctx, sales, settled, depth);
  const count = Math.max(litOrnaments(state.gifts), Math.floor(shot.climb*town.ornaments.length));
  const treePower = Math.max(.62, film ? 0 : giftLightAt(t));
  if(count){
    ctx.save();
    ctx.globalAlpha=treePower;
    ctx.globalCompositeOperation='lighter';
    ctx.drawImage(treeUplight(count),...town.treeGlowOrigin);
    ctx.restore();
  }
  showCredits(shot.credits);
  ctx.save();
  ctx.clip(visibleStreet, "evenodd");
  pathLights.lanterns(ctx, sales);
  ctx.strokeStyle='#29241f';ctx.lineWidth=1.4;
  ctx.beginPath();
  for(const lamp of town.lamps){ctx.moveTo(...lamp.base);ctx.lineTo(...lamp.bulb);}
  ctx.stroke();
  drawStreetLights(ctx, sales);
  if(shot.thread && shot.climb<1){
    const distance=route.total*shot.thread;
    ctx.beginPath();ctx.moveTo(...route.map(route.at(0)));
    for(let d=.18;d<distance;d+=.18)ctx.lineTo(...route.map(route.at(d)));
    ctx.lineTo(...route.map(route.at(distance)));
    ctx.strokeStyle='#f5d194';ctx.lineWidth=1.3;ctx.stroke();
  }
  streets.draw(ctx,shot);
  ctx.restore();
  drawPlaza(ctx,planters,route,depth,sales>0 || shot.lines>0);
  const tile=town.tile;
  let treePlaced=false;
  for(const b of sorted) {
    if(b.index>=guestCount) continue;
    let progress = 1;
    if (!motion.matches && !film && arrivals[b.index]!==undefined) progress = clamp((t-arrivals[b.index])/500);
    if(!progress)continue;
    const [x,y]=b.p;
    if (!treePlaced && y>town.tree[1]) {
      ctx.drawImage(settledScene['tree-occlusion'],0,0);
      treePlaced=true;
    }
    const drop=town.drop*(1-ease(progress));
    ctx.fillStyle='rgba(3,10,22,'+(.10+.21*progress)+')';
    ctx.beginPath();ctx.ellipse(x-1.5,y+1.3,15*b.scale,6*b.scale,0,0,Math.PI*2);ctx.fill();
    const scale=b.scale??1;
    const params=[(b.src%town.columns)*tile,Math.floor(b.src/town.columns)*tile,tile,tile,x-tile*scale/2,y-67*scale-drop,tile*scale,tile*scale];
    ctx.drawImage(settledScene.buildings,...params);
    buildingLights(ctx,settledScene['shop-light'],b,params,sales,drop);
    if(b.index===selected){
      ctx.strokeStyle='#f3d48a';ctx.lineWidth=2;ctx.beginPath();ctx.ellipse(x,y-9,26,20,0,0,Math.PI*2);ctx.stroke();
    }
  }
  drawTree(t,count,treePower,film);
  if (!film && state.gifts && burstStart!==-Infinity) {
    drawGiftStar(ctx,town,(t-burstStart)/1250);
  }
  drawClimb(ctx,shot,town);
  drawVillageGlow(ctx,shot,town);
  drawSky(ctx,shot,W,H);
  drawRisingStar(ctx,shot);
  ctx.restore();

}
// Repeat seamless snow sheets at three distances. A burst changes their opacity;
// positions keep advancing even when another donation arrives mid-shower.
function snowSheet(size,count,minRadius,maxRadius,seed){
  const sheet=document.createElement('canvas');
  sheet.width=sheet.height=size;
  const brush=sheet.getContext('2d');
  function random(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;}
  for(let i=0;i<count;i++){
    const x=random()*size,y=random()*size,r=minRadius+random()*(maxRadius-minRadius);
    const opacity=.55+.4*random();
    // Wrap the edges of large, soft foreground flakes across the pattern seam.
    for(const dx of [0,x<r?size:-size])for(const dy of [0,y<r?size:-size]){
      const px=x+dx,py=y+dy;
      if(px+r<0 || px-r>size || py+r<0 || py-r>size)continue;
      const g=brush.createRadialGradient(px,py,0,px,py,r);
      g.addColorStop(0,'rgba(252,253,255,'+opacity+')');
      g.addColorStop(.43,'rgba(244,249,255,'+opacity*.85+')');
      g.addColorStop(1,'rgba(225,236,251,0)');
      brush.fillStyle=g;brush.fillRect(px-r,py-r,2*r,2*r);
    }
  }
  return weather.createPattern(sheet,'repeat');
}
let snowSheets;
let stormFrom=0;
function stormAt(t){
  const age=(t-burstStart)/1000;
  if(!state.gifts || age>=5.8 || motion.matches)return 0;
  return (stormFrom+(1-stormFrom)*ease(age/.68))*(1-ease((age-3.1)/2.7));
}
// A separate sparse layer has no haze, camera blur or foreground storm flakes.
const driftingFlakes = Array.from({length:96}, (_,i) => {
  const fraction = n => n - Math.floor(n);
  return {x:W*fraction(i*.61803399+.23), y:H*fraction(i*.75487767+.41),
          speed:14+18*fraction(i*.41421356), radius:.9+1.4*fraction(i*.32471796)};
});
function drawDrift(t, amount) {
  const count = Math.ceil(8 + 88*amount);
  const seconds = t/1000;
  weather.fillStyle = 'rgba(255,246,229,.62)';
  weather.beginPath();
  for (let i=0; i<count; i++) {
    const flake = driftingFlakes[i];
    const x = (flake.x + seconds*5 + 8*Math.sin(seconds*.29+i) + W) % W;
    const y = (flake.y + seconds*flake.speed) % H;
    weather.moveTo(x+flake.radius,y);
    weather.arc(x,y,flake.radius,0,Math.PI*2);
  }
  weather.fill();
}
let lastDriftFrame = -Infinity;
function snowfall(t) {
  const storm=film ? 0 : stormAt(t);
  const drift = motion.matches ? 0 : film ? filmSnow : clamp(state.gifts/150);
  if(drift && !storm && !canvas.style.filter && t-lastDriftFrame<40) return true;
  if(storm || drift || lastWeather) weather.clearRect(0,0,W,H);
  if(drift) {
    drawDrift(film ? filmTime(t) : t,drift);
    lastDriftFrame=t;
  }
  if(storm){
    snowSheets ??= [snowSheet(568,240,.85,2.6,74),snowSheet(668,160,2.3,5.6,310),snowSheet(825,77,5.4,11.5,940)];
    const seconds=t/1000;
    weather.fillStyle='rgba(29,28,26,'+.09*storm+')';
    weather.fillRect(0,0,W,H);
    for(let i=0;i<snowSheets.length;i++){
      weather.save();
      const dx=(seconds*[10,23,46][i]+Math.sin(seconds*.66+i)*[4,8,17][i])%[568,668,825][i];
      const dy=(seconds*[37,84,163][i])%[568,668,825][i];
      weather.translate(dx,dy);
      weather.globalAlpha=storm*[.86,.96,.89][i];weather.fillStyle=snowSheets[i];
      weather.fillRect(-dx,-dy,W,H);
      weather.restore();
    }
    canvas.style.filter='blur('+(storm*.82).toFixed(2)+'px)';
  }else if(lastWeather){
    canvas.style.filter='';
  }
  lastWeather=Boolean(storm || drift);
  return lastWeather;
}
function schedule(){if(town && !frame)frame=requestAnimationFrame(tick);}
function tick(t){
  frame=0;
  const moving=playing || !film && !motion.matches && ((state.guests && t<(arrivals[state.guests-1]??-Infinity)+530) || t<lightStart+880);
  const lighting=!film && t<burstStart+5510;
  if(dirty || moving || lighting){paint(t);dirty=false;}
  const snowing=snowfall(t);
  if(moving || lighting || (snowing && !film)){dirty=moving || lighting;schedule();}
}
function expanded(on){
  const player=document.querySelector('.ending-player');
  if(on) stage.append(player);
  else document.querySelector('main').insertBefore(player,document.querySelector('footer'));
  stage.classList.toggle('expanded',on);
  stage.classList.remove('show-player');
  document.body.style.overflow=on?'hidden':'';
  (on?byId('collapse'):byId('expand')).focus();
}
let hidePlayer;
function showPlayer() {
  if(!stage.classList.contains('expanded')) return;
  stage.classList.add('show-player');clearTimeout(hidePlayer);
  hidePlayer=setTimeout(()=>{stage.classList.remove('show-player');},2500);
}
stage.addEventListener('pointermove',showPlayer);stage.addEventListener('pointerdown',showPlayer);
stage.addEventListener('keydown',showPlayer);
byId('expand').onclick=()=>{expanded(true);showPlayer();};
byId('collapse').onclick=()=>expanded(false);
document.addEventListener('keydown',e=>{if(e.key==='Escape' && stage.classList.contains('expanded'))expanded(false);});
motion.addEventListener('change',()=>{dirty=true;schedule();});
byId('reset').onclick=()=>{
  byId("gifts").max = 150;
  history.clear();
  stopEnding();
  Object.assign(state,{guests:0,sales:0,gifts:0});
  lightFrom=0;lightStart=burstStart=-Infinity;arrivals=[];dirty=true;refreshControls();schedule();
};
byId('play-ending').onclick=()=>{
  if(playing || !town) return;
  if(elapsed>=filmDuration) elapsed=0;
  prepareLane();film=true;playing=true;started=performance.now();
  playerControls(elapsed);dirty=true;schedule();
};
byId('pause-ending').onclick=()=>{
  elapsed=filmTime(performance.now());playing=false;
  playerControls(elapsed);dirty=true;schedule();
};
byId('stop-ending').onclick=stopEnding;
function seekTo(seconds) {
  prepareLane();
  elapsed=Math.max(0,Math.min(filmDuration,seconds*1000));
  started=performance.now();film=true;
  if(elapsed>=filmDuration) playing=false;
  playerControls(elapsed);dirty=true;schedule();
}
seek.onpointerdown=e=>{
  if(!e.isPrimary || e.button!==0) return;
  resumeAfterScrub=playing;scrubbing=true;
  elapsed=filmTime(performance.now());playing=false;
  seek.setPointerCapture(e.pointerId);
};
function finishScrub(){
  if(!scrubbing) return;
  scrubbing=false;
  playing=resumeAfterScrub && elapsed<filmDuration;
  resumeAfterScrub=false;started=performance.now();
  playerControls(elapsed);dirty=true;schedule();
}
seek.onpointerup=seek.onlostpointercapture=seek.onpointercancel=finishScrub;
seek.oninput=()=>seekTo(seek.valueAsNumber);
seek.onkeydown=e=>{
  const delta={ArrowRight:1,ArrowUp:1,ArrowLeft:-1,ArrowDown:-1,PageUp:5,PageDown:-5};
  let target;
  if(e.key==='Home') target=0;
  else if(e.key==='End') target=filmDuration/1000;
  else if(Object.hasOwn(delta,e.key))target=seek.valueAsNumber+delta[e.key];
  else return;
  e.preventDefault();seekTo(target);
};
for(const input of controls) input.oninput=()=>change(input.id,input.valueAsNumber);
for(const button of document.querySelectorAll('[data-increment]')) {
  const key = button.dataset.increment;
  button.onclick = () => change(key, state[key]+1, true);
}
async function start(){
  const loadJSON = name => fetch('layers/'+name+'.json'+version).then(response => {
    if (!response.ok) throw Error(name);
    return response.json();
  });
  const [data, festival, entries]=await Promise.all([
    loadJSON('scene'), loadJSON('festival'),
    Promise.all(['ground','ground-dusting','ground-deep','buildings','buildings-dusting','buildings-deep','shop-light','snow-window-glow','tree-glow','shop-details','pavement','tree-occlusion'].map(async name=>{
      const img=new Image();img.src='layers/'+name+(name==='pavement'?'.png':'.webp')+version;await img.decode();return [name,img];
    }))
  ]);
  images=Object.fromEntries(entries);town=data;
  const signedBuildings = document.createElement('canvas');
  signedBuildings.width = images.buildings.width;
  signedBuildings.height = images.buildings.height;
  const brush = signedBuildings.getContext('2d');
  brush.drawImage(images.buildings, 0, 0);
  brush.drawImage(images['shop-details'], 0, 0);
  images.buildings = signedBuildings;
  const plan=streetPlan(town);
  scatterAdmissions(town,festival);
  const basis=new Map(town.roads.map(r=>[String(r.cell),r.p]));
  const [ox,oy]=basis.get('0,0'), [xx,xy]=basis.get('1,0'), [yx,yy]=basis.get('0,1');
  town.buildings.forEach((b,i)=>{
    const frontage=b.frontage;
    const [x,y,dx,dy]=frontage??[0,0,0,0];
    const scale=b.scale??1;
    const ax=x+dx*.82*scale, ay=y+dy*.82*scale;
    const step=frontage ? plan.stepAt(ox+ax*(xx-ox)+ay*(yx-ox),oy+ax*(xy-oy)+ay*(yy-oy)) : plan.stepAt(...b.p);
    b.lightStep=festival.buildings[i].step=step;
    if(festival.buildings[i].eave) festival.buildings[i].eave.step=step;
  });
  festival.lampSteps=town.lamps.map(l=>l.step=plan.stepAt(...l.base));
  for (const group of festival.decorations) {
    const pts=group.pts??group.wire;
    if(pts?.length){const mid=pts[Math.floor(pts.length/2)];group.step=plan.stepAt(mid[0],mid[1]+12);}
  }
  sorted=town.buildings.map((b,index)=>({...b,...festival.buildings[index],index})).sort((a,b)=>b.depth-a.depth);
  const params=new URLSearchParams(location.search);
  selected=town.buildings.findIndex(b=>b.venue===params.get('venue') && b.colorway===params.get('colorway'));
  if(selected>=0 && state.guests<selected+1) {
    state.guests=selected+1;
    history.record('guests',state.guests);
  }
  route=endingRoute(town);
  planters=plazaPieces(town).sort((a,b)=>route.map([a.x,a.z])[1]-route.map([b.x,b.z])[1]);
  drawStreetLights=streetLights(town,festival);
  drawReflections=frontageReflections(town,festival,images.pavement);
  visibleStreet=streetMask(); streets=endingRoads(town);
  pathLights=pathLanterns(town,images.pavement,plan);
  refreshControls(); byId('loading').hidden=true; schedule();
  if(window.requestIdleCallback && !navigator.connection?.saveData) requestIdleCallback(prepareLane);
  byId('play-ending').addEventListener('pointerenter',prepareLane,{once:true});
  byId('play-ending').addEventListener('focus',prepareLane,{once:true});
}
start().catch(()=>{byId('loading').textContent='마을을 열 수 없어요. 새로고침해 주세요.';});
