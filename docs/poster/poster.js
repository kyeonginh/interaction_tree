function snowfall() {
  const snow = document.querySelector('.snow');
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  for (let i=0; i<16 && snow.childElementCount<96; i++) {
    const flake = document.createElement('i');
    flake.className = 'flake';
    flake.style.left = Math.random()*100+'%';
    flake.style.width = flake.style.height = 2+Math.random()*4+'px';
    flake.style.animationDelay = Math.random()*.8+'s';
    snow.append(flake);
    setTimeout(()=>flake.remove(),4000);
  }
}
for (const button of document.querySelectorAll('[data-kind]')) {
  button.onclick = () => {
    const count = document.getElementById(button.dataset.kind);
    count.textContent = String(Number(count.textContent) + 1).padStart(2, '0');
    snowfall();
  };
}
const canvas = document.querySelector('canvas');
const ctx = canvas.getContext('2d');
const palette = ['#a00e32','#095540','#201d22'];
const slots = [];
// Each tier wraps all four faces. 4 × (19 + 17 + ... + 1) = 400.
for (let length = 19; length >= 1; length -= 2) {
  for (let face = 0; face < 4; face++) {
    for (let column = 0; column < length; column++) {
      slots.push({length,face,column,tier:(19-length)/2});
    }
  }
}
const people = [];
const peak = document.querySelector('.peak');
const status = document.querySelector('#result');
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
let angle = -.44, selected = '', frame = 0, filling = false;
function invalidate() {
  if (!frame) frame = requestAnimationFrame(draw);
}
function draw(now) {
  frame = 0;
  const w = canvas.clientWidth, h = canvas.clientHeight;
  const dpr = devicePixelRatio;
  if(canvas.width !== Math.round(w*dpr) || canvas.height !== Math.round(h*dpr)){
    canvas.width = Math.round(w*dpr); canvas.height = Math.round(h*dpr);
  }
  ctx.setTransform(dpr,0,0,dpr,0,0); ctx.clearRect(0,0,w,h);
  const unit = Math.min(w/29,h/16);
  const base = h*.87;
  let moving = false;
  people.forEach(({name,color,born}, index) => {
    const {length,face,column,tier} = slots[index];
    const a = angle + face*Math.PI/2;
    if (Math.cos(a)<.015) return;
    const age = reduced.matches ? 1 : Math.min(1,(now-born)/650);
    const lift = (1-age*age)*3.2;
    if (age<1) moving = true;
    const offset = column - length/2;
    // Project a single flat name rectangle from its position on the pyramid.
    const x = w/2 + unit*(offset*Math.cos(a)+length/2*Math.sin(a));
    const z = -offset*Math.sin(a)+length/2*Math.cos(a);
    const y = base-unit*(tier*1.16+lift)+z*unit*.15;
    ctx.save();ctx.transform(unit*Math.cos(a),-unit*Math.sin(a)*.15,0,unit,x,y);
    ctx.fillStyle = palette[color];ctx.fillRect(0,-1.13,.98,1.13);
    ctx.fillStyle='#fff6e9';ctx.textAlign='center';ctx.textBaseline='middle';
    ctx.font='bold .38px sans-serif';ctx.fillText(name,.49,-.57,.89);
    if(selected && name===selected){ctx.strokeStyle='white';ctx.lineWidth=.08;ctx.strokeRect(.04,-1.09,.90,1.05)}
    ctx.restore();
  });
  const top = slots[Math.max(0,people.length-1)].tier + 1;
  peak.style.top = (base-unit*top*1.16)+'px';
  if(moving) invalidate();
}
function add(name,color,born=performance.now()){
  if(people.length===400 || !peak.hidden) return;
  people.push({name,color,born});
  document.querySelector('#total').textContent=people.length;
  invalidate();
}
const examples=['하늘','서윤','민지','지우','단비','봄','하린','시우','윤슬','다온','지민','수아'];
function sample(){
  const i=people.length;
  add(examples[i%examples.length],(i+Math.floor(i/7))%3);
}
for(let i=0;i<19;i++) sample();
const join=document.querySelector('#join');
join.onsubmit=e=>{
  e.preventDefault();
  const name=join.elements.name.value.trim().normalize();
  if(!name) return;
  if(people.length===400 || !peak.hidden){status.textContent='입장이 마감됐어요.';return}
  const slot=slots[people.length];
  angle=-slot.face*Math.PI/2-.15;
  add(name,Number(join.elements.color.value));join.reset();status.textContent=name+' 입장';
};
document.querySelector('#find').onsubmit=e=>{
  e.preventDefault(); selected=e.target.elements.query.value.trim().normalize();
  const i=people.findIndex(p=>p.name===selected);
  if(i>=0) angle=-slots[i].face*Math.PI/2;
  status.textContent=i>=0?selected+' · 흰 테두리로 표시했어요.':'등록된 이름을 확인해 주세요.';
  invalidate();
};
const fill=document.querySelector('#fill');
fill.onclick=()=>{
  if(filling || !peak.hidden) return;
  filling=true;fill.disabled=true;
  const batch=setInterval(()=>{
    for(let j=0;j<4 && people.length<400;j++) sample();
    if(people.length===400){clearInterval(batch);filling=false}
  },45);
};
document.querySelector('#finish').onclick=e=>{
  if(filling){status.textContent='블록이 모두 쌓이면 별을 올릴 수 있어요.';return}
  peak.hidden=false;e.target.disabled=true;fill.disabled=true;status.textContent='피날레';invalidate();
};
let drag=null;
canvas.onpointerdown=e=>{drag=e.clientX;canvas.setPointerCapture(e.pointerId)};
canvas.onpointermove=e=>{if(drag!==null){angle+=(e.clientX-drag)*.009;drag=e.clientX;invalidate()}};
canvas.onlostpointercapture=()=>{drag=null};
canvas.onkeydown=e=>{
  if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();angle+=e.key==='ArrowLeft'?-.15:.15;invalidate()}
};
new ResizeObserver(invalidate).observe(canvas);
