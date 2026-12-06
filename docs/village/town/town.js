'use strict';
const $ = id => document.getElementById(id);
const countPicker = document.querySelector('fieldset[data-key="count"]');
let audience = 400;
const dusk = [0, 20, 60, 100];
const levels = [0, 8, 40, 120];
const maximum = levels.at(-1);
const storeKey = 'winter-village.snow-review.purchase-count.v1';
const motion = matchMedia('(prefers-reduced-motion: reduce)');
const assets = name => window.townImages?.[name] ?? name;
let purchases = 0;
try {
  const saved = Number(localStorage.getItem(storeKey));
  if (Number.isSafeInteger(saved) && saved >= 0) purchases = saved;
} catch { /* The file preview also works without persistent storage. */ }
let frames = [], generation = 0, accumulationFrame = 0;
let visible = Math.min(maximum,purchases);
let settled = {lower:null,upper:null,fraction:0};

function displayLevel(amount) {
  if (!frames.length) return;
  const i = levels.findIndex((level,index) => index === levels.length-1 || amount < levels[index+1]);
  const next = Math.min(i+1,levels.length-1);
  const fraction = next===i ? 0 : (amount-levels[i])/(levels[next]-levels[i]);
  if (settled.lower !== frames[i]) $('view').src = frames[i].src;
  if (settled.upper !== frames[next]) $('snowLayer').src = frames[next].src;
  $('snowLayer').style.opacity = fraction;
  document.documentElement.style.setProperty('--dusk', (dusk[i] + (dusk[next]-dusk[i])*fraction)+'%');
  settled = {lower:frames[i],upper:frames[next],fraction};
}

const choice = new URLSearchParams(location.search);
const selectedKey = choice.get('venue') + '/' + choice.get('colorway');
let anchor = null;
async function updateAnchor(count,ticket) {
  if (!choice.has('venue') || !choice.has('colorway')) return;
  const response = await fetch('anchors-'+count+'.json');
  if (!response.ok) return;
  const points = await response.json();
  if (ticket !== generation) return;
  anchor = points[selectedKey];
  if (anchor) {
    $('chosen').style.left = anchor[0]*100+'%';
    $('chosen').style.top = anchor[1]*100+'%';
    $('chosen').hidden = false;
    $('choose').href = '../models/?' + new URLSearchParams({venue:choice.get('venue'),colorway:choice.get('colorway')});
  }
}

async function selectTown() {
  const ticket = ++generation;
  const n = audience;
  anchor = null;
  $('chosen').hidden = true;
  const name = 'mixed-'+n;
  for (const button of countPicker.querySelectorAll('button'))
    button.setAttribute('aria-pressed',Number(button.value)===n);
  try {
    const decoded = await Promise.all(levels.map(async level => {
      const img = new Image();
      img.src = assets(name+(level ? '-snow'+level : '')+'.webp');
      await img.decode();
      return img;
    }));
    if (ticket!==generation) return;
    frames = decoded;
    $('error').hidden = true;
    $('view').alt = n+'명이 만든 마을 전경';
    $('summary').textContent = ['노점','상점','집','정원'].map(v=>v+' '+n/4).join(' · ');
    displayLevel(visible);
    await updateAnchor(n,ticket);
  } catch {
    if (ticket!==generation) return;
    $('error').textContent = '전경 이미지를 불러오지 못했어요. 화면을 새로고침해 주세요.';
    $('error').hidden = false;
  }
}

const canvas = $('flakes'), ctx = canvas.getContext('2d');
let flakes = [], spawnUntil = 0, snowFrame = 0, previousTime = 0;
function resizeSnow() {
  const dpr = Math.min(devicePixelRatio,2);
  canvas.width = Math.round(canvas.clientWidth*dpr);
  canvas.height = Math.round(canvas.clientHeight*dpr);
  ctx.setTransform(dpr,0,0,dpr,0,0);
}
new ResizeObserver(resizeSnow).observe(canvas);
function stopFlakes() {
  cancelAnimationFrame(snowFrame);
  snowFrame = 0; flakes = []; spawnUntil = 0;
  ctx.clearRect(0,0,canvas.clientWidth,canvas.clientHeight);
}
function snowfall(time) {
  const dt = Math.min(.06,(time-previousTime)/1000);
  previousTime = time;
  const w = canvas.clientWidth, h = canvas.clientHeight;
  if (time<spawnUntil && flakes.length<160) {
    const rate = Math.min(100,w*.075);
    const arrivals = rate*dt;
    const spawn = Math.floor(arrivals)+(Math.random()<arrivals%1 ? 1 : 0);
    for (let i=0;i<spawn;i++) {
      const r = .7+Math.random()*1.6;
      flakes.push({x:Math.random()*w,y:Math.random()*h*.84,r,age:0,life:1.2+Math.random()*2.6,phase:Math.random()*6.28});
    }
  }
  ctx.clearRect(0,0,w,h);
  ctx.fillStyle = getComputedStyle(canvas).getPropertyValue('--snow');
  for (const f of flakes) {
    f.age+=dt; f.y+=dt*(22+f.r*22); f.x+=dt*(6+7*Math.sin(f.phase+f.age));
    ctx.globalAlpha = Math.max(0,Math.min(1,f.age*3,(f.life-f.age)*2))*.9;
    ctx.beginPath(); ctx.arc(f.x,f.y,f.r,0,Math.PI*2); ctx.fill();
  }
  ctx.globalAlpha = 1;
  flakes = flakes.filter(f=>f.age<f.life && f.y<h+3);
  if (time<spawnUntil || flakes.length) snowFrame=requestAnimationFrame(snowfall);
  else stopFlakes();
}
function burst() {
  if (motion.matches || document.hidden) return;
  previousTime=performance.now(); spawnUntil=previousTime+2000;
  if (!snowFrame) snowFrame=requestAnimationFrame(snowfall);
}
function updateControls() {
  $('amount').value=Math.min(purchases,maximum);
  $('purchases').textContent=purchases+'건';
}
function setPurchases(value, animate) {
  const grew=value>purchases;
  purchases=value;
  try {localStorage.setItem(storeKey,String(value));} catch { /* Session-only preview. */ }
  updateControls();
  cancelAnimationFrame(accumulationFrame);
  const goal=Math.min(maximum,value);
  if (animate && grew) burst();
  if (!animate || motion.matches || goal===visible) {
    visible=goal; displayLevel(visible);
    if (!animate) stopFlakes();
    return;
  }
  const start=performance.now(), from=visible;
  function settle(now) {
    const t=Math.min(1,(now-start)/1650);
    visible=from+(goal-from)*t;
    displayLevel(visible);
    if (t<1) accumulationFrame=requestAnimationFrame(settle);
  }
  accumulationFrame=requestAnimationFrame(settle);
}

countPicker.addEventListener('click',e=>{
  if (e.target.tagName==='BUTTON') {
    audience=Number(e.target.value);
    selectTown();
  }
});
$('purchase').onclick=()=>setPurchases(purchases+1,true);
$('amount').oninput=e=>setPurchases(Number(e.target.value),false);
$('reset').onclick=()=>setPurchases(0,false);
motion.addEventListener('change',()=>{if(motion.matches)stopFlakes();});
document.addEventListener('visibilitychange',()=>{if(document.hidden)stopFlakes();});

function zoom(event) {
  event.preventDefault();
  if (!settled.lower) return;
  const image=document.createElement('canvas');
  image.width=settled.lower.naturalWidth;image.height=settled.lower.naturalHeight;
  const c=image.getContext('2d');
  c.drawImage(settled.lower,0,0);c.globalAlpha=settled.fraction;c.drawImage(settled.upper,0,0);
  if (anchor) {
    c.globalAlpha=1; c.strokeStyle='#fff4ab'; c.lineWidth=3;
    c.beginPath(); c.ellipse(anchor[0]*image.width,anchor[1]*image.height,image.width*.015,image.width*.01275,0,0,2*Math.PI); c.stroke();
  }
  $('detail').src=image.toDataURL('image/jpeg',.95);
  $('zoom').showModal();
  const scroller=$('detail').parentElement;
  scroller.scrollLeft=scroller.scrollWidth*(anchor?.[0] ?? .5)-scroller.clientWidth/2;
  scroller.scrollTop=scroller.scrollHeight*(anchor?.[1] ?? .5)-scroller.clientHeight/2;
}
$('original').onclick=zoom;$('scene').onclick=zoom;
$('closeZoom').onclick=()=>$('zoom').close();
updateControls();
selectTown();
