import {streetLights, buildingLights} from './festival.js?v=1';
import {frontageReflections} from './reflections.js?v=2';
import {pathLanterns} from './path-lanterns.js?v=1';
import {villageHistory} from './history.js?v=1';
import {endingShot, frameCamera, drawSky, drawRisingStar, filmDuration, replayEnd} from './ending.js?v=7';
const byId = id => document.getElementById(id);
const stage = byId('stage');
const canvas = byId('town'), ctx = canvas.getContext('2d');
const weather = byId('weather').getContext('2d');
const W = canvas.width, H = canvas.height;
const motion = matchMedia('(prefers-reduced-motion: reduce)');
const controls = ['guests', 'sales', 'gifts', 'ending'].map(byId);
const history = villageHistory();
const state = {...history.latest, ending: 0};
const units = {guests: '명', sales: '건', gifts: '회', ending: '%'};
const clamp = x => Math.max(0, Math.min(1, x));
const ease = x => 1 - (1 - clamp(x)) ** 3;
const version = new URL(import.meta.url).search;
let town, images, sorted, selected = -1, arrivals = [], routes = [], frame = 0;
let lightFrom = 0, lightStart = -Infinity, burstStart = -Infinity;
let giftFrom = 0;
let lastWeather = false, dirty = true;
let visibleStreet, drawStreetLights, drawReflections, pathLights;
const purchaseButton = document.querySelector('[data-increment="sales"]');
const purchaseLimit = Number(byId('sales').max);
let endingFrom = 0, endingStart = -Infinity, endingDuration = 1;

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
function roadNetwork() {
  // The paved plaza includes the stage footprint. Route light around its canopy.
  const walkable = town.roads.filter(({cell:[x,y]}) => !(x >= -3 && x <= -1 && y >= -1 && y <= 0));
  const nodes = new Map(walkable.map(r => [String(r.cell), r]));
  const root = walkable.reduce((best, r) => distance(r.p, town.tree) < distance(best.p, town.tree) ? r : best);
  const queue = [root];
  root.level = 0;
  for (let i = 0; i < queue.length; i++) {
    const r = queue[i], [x,y] = r.cell;
    for (const key of [[x+1,y],[x-1,y],[x,y+1],[x,y-1]]) {
      const next = nodes.get(String(key));
      if (next && next.level === undefined) {
        next.parent = r; next.level = r.level + 1; queue.push(next);
      }
    }
  }
  const branches = new Set();
  for (const lamp of town.lamps) {
    let r = nodes.get(String(lamp.road));
    while (r?.parent && !branches.has(r)) {
      branches.add(r); r = r.parent;
    }
  }
  const max = Math.max(...Array.from(branches, r => r.level));
  routes = Array.from(branches, r => ({from:r.p, to:r.parent.p, start:(max-r.level)/(max+1), span:1/(max+1)}));
  routes.push({from:root.p,to:town.tree,start:max/(max+1),span:1/(max+1)});
}
function distance(a,b) { return Math.hypot(a[0]-b[0], a[1]-b[1]); }

function salesAt(t) {
  if (motion.matches) return state.sales;
  return lightFrom + (state.sales-lightFrom)*ease((t-lightStart)/850);
}
function endingAt(t) {
  if (motion.matches) return state.ending;
  return endingFrom + (state.ending-endingFrom)*clamp((t-endingStart)/endingDuration);
}
function change(key, value, play = false) {
  const now = performance.now(), old = state[key];
  if (key !== 'ending') {
    history.record(key,value);
    state.ending = 0;
    endingStart = -Infinity;
  }
  if (key === 'sales') {
    lightFrom = salesAt(now);
    lightStart = motion.matches ? -Infinity : now;
  }
  if (key === 'ending') {
    endingFrom = endingAt(now);
    if (play && value === 100 && !history.hasEvents) endingFrom = Math.max(endingFrom,replayEnd*100);
    endingStart = play && !motion.matches ? now : -Infinity;
    endingDuration = Math.max(1,(value-endingFrom)*filmDuration/100);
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
  byId('play-ending').textContent = state.ending === 100 ? '구매 장면으로' : '트리 엔딩 보기';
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
function drawEndingRoutes(finale) {
  if (!finale) return;
  const wave=finale;
  ctx.lineCap='round';
  for (const edge of routes) {
    const t=clamp((wave-edge.start)/edge.span);
    if (!t) continue;
    const [x,y]=edge.from, ex=x+(edge.to[0]-x)*t, ey=y+(edge.to[1]-y)*t;
    ctx.beginPath(); ctx.moveTo(x,y); ctx.lineTo(ex,ey);
    ctx.lineWidth=3.8; ctx.strokeStyle='#ffc5733b'; ctx.stroke();
    ctx.lineWidth=1; ctx.strokeStyle='#ffe5a4bd'; ctx.stroke();
    if(t<1) dot(ex,ey,2.2,'#fff0b0');
  }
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
const winterFrames = {};
let previousDepth = -1;
function settledFrames(depth) {
  if (!depth) return images;
  if (depth !== previousDepth) {
    for (const name of ['ground','buildings','shop-light']) {
      const base = images[name];
      let sheet = winterFrames[name];
      if (!sheet) {
        sheet = document.createElement('canvas');
        sheet.width = base.width;
        sheet.height = base.height;
        winterFrames[name] = sheet;
      }
      const brush = sheet.getContext('2d');
      brush.clearRect(0, 0, sheet.width, sheet.height);
      brush.drawImage(base, 0, 0);
      if (name === 'shop-light') {
        brush.save();
        brush.globalCompositeOperation = 'lighter';
        brush.globalAlpha = .82*depth;
        brush.drawImage(images['snow-window-glow'], 0, 0);
        brush.restore();
        continue;
      }
      const dusting = clamp(depth/.72);
      const deep = clamp((depth-.40)/.60);
      brush.globalAlpha = dusting;
      brush.drawImage(images[name+'-dusting'], 0, 0);
      brush.globalAlpha = deep;
      brush.drawImage(images[name+'-deep'], 0, 0);
      // Expose the unlit scenery for the snow cover. Window glow, lamps and
      // their reflections are drawn afterwards at their own light levels.
      brush.globalCompositeOperation = 'source-atop';
      const shade = name === 'ground' ? .53 : .61;
      brush.globalAlpha = shade*dusting*(1-.09*deep) + .10*deep;
      brush.fillStyle = '#040403';
      brush.fillRect(0, 0, sheet.width, sheet.height);
      brush.globalCompositeOperation = 'source-over';
      brush.globalAlpha = 1;
      if (name === 'buildings') {
        brush.globalAlpha = dusting;
        brush.drawImage(images['shop-details'], 0, 0);
        brush.globalAlpha = 1;
      }
    }
    previousDepth = depth;
  }
  return winterFrames;
}
let filmStorm = 0, filmSnow = 0;
function paint(t) {
  const film = state.ending > 0;
  stage.classList.toggle('in-ending',film);
  const progress = endingAt(t)/100;
  const shot = endingShot(progress,town,motion.matches);
  const scene = film ? history.sample(progress/replayEnd) : state;
  const pulse = scene.growing === 'gifts' ? Math.sin(Math.PI*scene.phase) : 0;
  filmStorm = motion.matches ? 0 : pulse*.8;
  const depth = clamp(Math.round(scene.gifts)/150);
  filmSnow = depth * (1 - clamp(shot.flight/.25));
  const settledScene = settledFrames(depth);
  ctx.save();
  frameCamera(ctx,shot,W,H);
  ctx.drawImage(settledScene.ground,0,0);
  const sales = Math.max(film ? scene.sales : salesAt(t), purchaseLimit*ease(shot.routes));
  const guestCount = Math.ceil(scene.guests);
  let settled = film ? Math.floor(scene.guests) : guestCount;
  while (!film && !motion.matches && settled && arrivals[settled-1] !== undefined && t < arrivals[settled-1]+500) settled--;
  pathLights.ground(ctx, sales);
  drawReflections(ctx, sales, settled, depth);
  const count = litOrnaments(scene.gifts);
  const treePower = Math.max(.62, film ? pulse*.9 : giftLightAt(t));
  if(count){
    ctx.save();
    ctx.globalAlpha=treePower;
    ctx.globalCompositeOperation='lighter';
    ctx.drawImage(treeUplight(count),...town.treeGlowOrigin);
    ctx.restore();
  }
  showCredits(shot.credits);
  if (film) {
    const value = Math.round(progress*100);
    byId('ending').value = value;
    byId('ending-value').textContent = value+'%';
    byId('ending').setAttribute('aria-valuetext',value+'%');
  }
  ctx.save();
  ctx.clip(visibleStreet, "evenodd");
  pathLights.lanterns(ctx, sales);
  drawStreetLights(ctx, sales);
  drawEndingRoutes(shot.routes);
  ctx.restore();
  const tile=town.tile;
  for(const b of sorted) {
    if(b.index>=guestCount) continue;
    let progress = 1;
    if (!motion.matches && film && scene.growing === 'guests') progress = clamp(scene.guests-b.index);
    if (!motion.matches && !film && arrivals[b.index]!==undefined) progress = clamp((t-arrivals[b.index])/500);
    if(!progress)continue;
    const [x,y]=b.p;
    const drop=town.drop*(1-ease(progress));
    ctx.fillStyle='rgba(3,10,22,'+(.10+.21*progress)+')';
    ctx.beginPath();ctx.ellipse(x-1.5,y+1.3,15,6,0,0,Math.PI*2);ctx.fill();
    const params=[(b.index%town.columns)*tile,Math.floor(b.index/town.columns)*tile,tile,tile,x-tile/2,y-67-drop,tile,tile];
    ctx.drawImage(settledScene.buildings,...params);
    buildingLights(ctx,settledScene['shop-light'],b,params,sales,drop);
    if(b.index===selected){
      ctx.strokeStyle='#f3d48a';ctx.lineWidth=2;ctx.beginPath();ctx.ellipse(x,y-9,26,20,0,0,Math.PI*2);ctx.stroke();
    }
  }
  drawTree(t,count,treePower,film);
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
  const storm=state.ending ? filmStorm : stormAt(t);
  const drift = motion.matches ? 0 : state.ending ? filmSnow : clamp(state.gifts/150);
  if(drift && !storm && !canvas.style.filter && t-lastDriftFrame<40) return true;
  if(storm || drift || lastWeather) weather.clearRect(0,0,W,H);
  if(drift) {
    drawDrift(t,drift);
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
  const moving=!motion.matches && ((state.guests && t<(arrivals[state.guests-1]??-Infinity)+530) || t<lightStart+880 || t<endingStart+endingDuration+30);
  const lighting=t<burstStart+5510;
  if(dirty || moving || lighting){paint(t);dirty=false;}
  const snowing=snowfall(t);
  if(moving || lighting || (snowing && !state.ending)){dirty=moving || lighting;schedule();}
}
function expanded(on){
  stage.classList.toggle('expanded',on);
  document.body.style.overflow=on?'hidden':'';
  (on?byId('collapse'):byId('expand')).focus();
}
byId('expand').onclick=()=>expanded(true);
byId('collapse').onclick=()=>expanded(false);
document.addEventListener('keydown',e=>{if(e.key==='Escape' && stage.classList.contains('expanded'))expanded(false);});
motion.addEventListener('change',()=>{dirty=true;schedule();});
byId('reset').onclick=()=>{
  byId("gifts").max = 150;
  history.clear();
  Object.assign(state,{guests:0,sales:0,gifts:0,ending:0});
  endingFrom=lightFrom=0;endingStart=lightStart=burstStart=-Infinity;arrivals=[];dirty=true;refreshControls();schedule();
};
byId('play-ending').onclick = () => change('ending', state.ending === 100 ? 0 : 100, true);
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
    Promise.all(['ground','ground-dusting','ground-deep','buildings','buildings-dusting','buildings-deep','shop-light','snow-window-glow','tree-glow','shop-details','pavement'].map(async name=>{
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
  sorted=town.buildings.map((b,index)=>({...b,...festival.buildings[index],index})).sort((a,b)=>b.depth-a.depth);
  const params=new URLSearchParams(location.search);
  selected=town.buildings.findIndex(b=>b.venue===params.get('venue') && b.colorway===params.get('colorway'));
  if(selected>=0 && state.guests<selected+1) {
    state.guests=selected+1;
    history.record('guests',state.guests);
  }
  drawStreetLights=streetLights(town,festival);
  drawReflections=frontageReflections(town,festival,images.pavement);
  visibleStreet=streetMask(); roadNetwork();
  pathLights=pathLanterns(town,images.pavement);
  refreshControls(); byId('loading').hidden=true; schedule();
}
start().catch(()=>{byId('loading').textContent='마을을 열 수 없어요. 새로고침해 주세요.';});
