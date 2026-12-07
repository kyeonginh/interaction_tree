const byId = id => document.getElementById(id);
const stage = byId('stage');
const canvas = byId('town'), ctx = canvas.getContext('2d');
const weather = byId('weather').getContext('2d');
const W = canvas.width, H = canvas.height;
const motion = matchMedia('(prefers-reduced-motion: reduce)');
const controls = ['guests', 'sales', 'gifts', 'ending'].map(byId);
const state = {guests: 0, sales: 0, gifts: 0, ending: 0};
const units = {guests: '명', sales: '건', gifts: '회', ending: '%'};
const clamp = x => Math.max(0, Math.min(1, x));
const ease = x => 1 - (1 - clamp(x)) ** 3;
const version = new URL(import.meta.url).search;
let town, images, sorted, selected = -1, arrivals = [], routes = [], frame = 0;
let lightFrom = 0, lightStart = -Infinity, burstStart = -Infinity;
let lastWeather = false, dirty = true;
let visibleStreet;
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
    lamp.level = r?.level ?? 100;
    while (r?.parent && !branches.has(r)) {
      branches.add(r); r = r.parent;
    }
  }
  const max = Math.max(...Array.from(branches, r => r.level));
  routes = Array.from(branches, r => ({from:r.p, to:r.parent.p, start:(max-r.level)/(max+1), span:1/(max+1)}));
  routes.push({from:root.p,to:town.tree,start:max/(max+1),span:1/(max+1)});
  town.lamps.sort((a,b) => a.level-b.level || a.base[0]-b.base[0]);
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
function change(key, value) {
  const now = performance.now(), old = state[key];
  if (key === 'sales') {
    lightFrom = salesAt(now);
    lightStart = motion.matches ? -Infinity : now;
  }
  if (key === 'ending') {
    endingFrom = endingAt(now);
    endingStart = value > endingFrom && !motion.matches ? now : -Infinity;
    endingDuration = Math.max(65, (value-endingFrom)*18);
  }
  if (key === 'guests') {
    arrivals.length = value;
    for (let i=old; i<value; i++) arrivals[i] = now + Math.min(260,(i-old)*18);
  }
  if (key === 'gifts') burstStart = value>old ? now : -Infinity;
  state[key] = value;
  refreshControls();
  dirty = true;
  schedule();
}
function refreshControls() {
  for (const input of controls) {
    if (input.id === "sales" || input.id === "gifts") {
      input.max = Math.max(Number(input.max), state[input.id]);
    }
    input.value = state[input.id];
    const label = state[input.id] + units[input.id];
    byId(input.id+'-value').textContent = label;
    input.setAttribute('aria-valuetext', label);
  }
  byId('totals').textContent = '입장 '+state.guests+'명　·　구매 '+state.sales+'건　·　기부 '+state.gifts+'회';
}
function showCredits(ending) {
  byId('credits').hidden = ending <= 88;
  const f = clamp((ending-88)/12);
  byId('credits').style.opacity = f;
  byId('credits').style.translate = '0 ' + ((1-f)*14) + 'px';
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
function drawLanes(sales, finale) {
  const lamps=town.lamps;
  for (let i=0; i<lamps.length; i++) {
    const amount = Math.max(clamp(sales/120*lamps.length-i), clamp(finale*1.65-i/lamps.length*.65));
    if (!amount) continue;
    const {base:[x,y],bulb} = lamps[i];
    ctx.globalAlpha = amount;
    radial(x,y,45,21,[[0,'#ffcf8c59'],[.44,'#f6bc7238'],[1,'#ffbc6400']]);
    radial(x,y,26,12,[[0,'#ffce74ba'],[.37,'#f8ae657a'],[1,'#ff933300']]);
    radial(...bulb,7,7,[[0,'#ffedb4'],[.23,'#ffc574c9'],[1,'#ffac4800']]);
    dot(...bulb,1.65,'#fff2bb');
  }
  ctx.globalAlpha = 1;
  if (!finale) return;
  const wave=clamp(finale/.77);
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
function drawTree(finale) {
  const power=ease((finale-.77)/.12);
  if (!power) return;
  const [x,y]=town.tree, [sx,sy]=town.star;
  ctx.globalAlpha=power;
  radial(x,y-(y-sy)*.45,(y-sy)*.33,(y-sy)*.58,[[0,'#ffdf853e'],[.55,'#ffba4e26'],[1,'#ffbb4400']]);
  for(const [px,py] of town.ornaments) {
    radial(px,py,4.9,4.9,[[0,'#fff2c9'],[.28,'#ffd674c9'],[1,'#ffbd4900']]);
    dot(px,py,1.35,'#fff4c5');
  }
  radial(sx,sy,13,13,[[0,'#ffffd1'],[.2,'#ffd888bd'],[1,'#ffc15700']]);
  ctx.fillStyle='#fff1ba'; ctx.beginPath();
  for(let i=0;i<10;i++){
    const a=i*Math.PI/5-Math.PI/2,r=i%2?2.6:6.4;
    const px=sx+Math.cos(a)*r, py=sy+Math.sin(a)*r;
    if(i===0)ctx.moveTo(px,py);else ctx.lineTo(px,py);
  }
  ctx.closePath();ctx.fill();
  if(finale>.72 && finale<.99){
    const f=clamp((finale-.72)/.27);
    ctx.strokeStyle='rgba(255,230,166,'+(1-f)*.85+')';ctx.lineWidth=2;
    ctx.beginPath();ctx.ellipse(x,y,5+f*170,3+f*78,0,0,Math.PI*2);ctx.stroke();
  }
  ctx.globalAlpha=1;
}
function paint(t) {
  const snow = state.gifts ? .14+.78*Math.sqrt(clamp(state.gifts/30)) : 0;
  ctx.drawImage(images.ground,0,0);
  if(snow){ctx.globalAlpha=snow;ctx.drawImage(images['ground-snow'],0,0);ctx.globalAlpha=1;}
  const finale=endingAt(t)/100;
  showCredits(100*finale);
  ctx.save();
  ctx.clip(visibleStreet, "evenodd");
  drawLanes(salesAt(t),finale);
  ctx.restore();
  const tile=town.tile;
  for(const b of sorted) {
    if(b.index>=state.guests) continue;
    const progress = motion.matches || arrivals[b.index]===undefined ? 1 : clamp((t-arrivals[b.index])/500);
    if(!progress)continue;
    const [x,y]=b.p;
    const drop=town.drop*(1-ease(progress));
    ctx.fillStyle='rgba(3,10,22,'+(.10+.21*progress)+')';
    ctx.beginPath();ctx.ellipse(x-1.5,y+1.3,15,6,0,0,Math.PI*2);ctx.fill();
    const params=[(b.index%town.columns)*tile,Math.floor(b.index/town.columns)*tile,tile,tile,x-tile/2,y-67-drop,tile,tile];
    ctx.drawImage(images.buildings,...params);
    if(snow){ctx.globalAlpha=snow;ctx.drawImage(images['buildings-snow'],...params);ctx.globalAlpha=1;}
    if(b.index===selected){
      ctx.strokeStyle='#f3d48a';ctx.lineWidth=2;ctx.beginPath();ctx.ellipse(x,y-9,26,20,0,0,Math.PI*2);ctx.stroke();
    }
  }
  drawTree(finale);
}
// All flakes follow deterministic paths, so scrubbing has no emitter backlog.
function snowfall(t) {
  const age=(t-burstStart)/1000;
  const active=state.gifts>0 && age<4.5 && !motion.matches;
  if(active || lastWeather) weather.clearRect(0,0,W,H);
  if(active){
    const fade=Math.min(1,age*4+.08,(4.5-age)*1.4);
    weather.fillStyle='#e3edf7';
    for(let i=0;i<154;i++){
      const x=((i*.618033989%1)*W+age*(5+i%5)+4*Math.sin(i+age))%W;
      const y=((i*.754877666%1)*H+age*(17+i%21))%H;
      weather.globalAlpha=fade*(.34+.09*(i%6));
      weather.beginPath();weather.arc(x,y,.8+(i%4)*.42,0,Math.PI*2);weather.fill();
    }
    weather.globalAlpha=1;
  }
  lastWeather=active;
  return active;
}
function schedule(){if(town && !frame)frame=requestAnimationFrame(tick);}
function tick(t){
  frame=0;
  const moving=!motion.matches && ((state.guests && t<(arrivals[state.guests-1]??-Infinity)+530) || t<lightStart+880 || t<endingStart+endingDuration+30);
  if(dirty || moving){paint(t);dirty=false;}
  const snowing=snowfall(t);
  if(moving || snowing){dirty=moving;schedule();}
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
  byId("sales").max = 120; byId("gifts").max = 30;
  Object.assign(state,{guests:0,sales:0,gifts:0,ending:0});
  endingFrom=lightFrom=0;endingStart=lightStart=burstStart=-Infinity;arrivals=[];dirty=true;refreshControls();schedule();
};
for(const input of controls) input.oninput=()=>change(input.id,input.valueAsNumber);
for(const button of document.querySelectorAll('[data-increment]')) {
  const key = button.dataset.increment;
  button.onclick = () => change(key, state[key]+1);
}
async function start(){
  const [data, entries]=await Promise.all([
    fetch('layers/scene.json'+version).then(r=>{if(!r.ok)throw Error();return r.json();}),
    Promise.all(['ground','ground-snow','buildings','buildings-snow'].map(async name=>{
      const img=new Image();img.src='layers/'+name+'.webp'+version;await img.decode();return [name,img];
    }))
  ]);
  images=Object.fromEntries(entries);town=data;
  sorted=town.buildings.map((b,index)=>({...b,index})).sort((a,b)=>b.depth-a.depth);
  const params=new URLSearchParams(location.search);
  selected=town.buildings.findIndex(b=>b.venue===params.get('venue') && b.colorway===params.get('colorway'));
  if(selected>=0)state.guests=Math.max(state.guests,selected+1);
  visibleStreet=streetMask(); roadNetwork(); refreshControls(); byId('loading').hidden=true; schedule();
}
start().catch(()=>{byId('loading').textContent='마을을 열 수 없어요. 새로고침해 주세요.';});
