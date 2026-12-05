const canvas = document.querySelector('canvas');
const ctx = canvas.getContext('2d');
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const names = ['민지', '하늘', '지우', '봄', '서윤', '바다'];
const sequence = ['join', 'purchase', 'donation', 'join', 'donation', 'purchase'];
const counts = {join: 0, purchase: 0, donation: 0};
const branches = [], tips = [], additions = [];
let seed = 818, step = 0, timer, paused = false;
function random() {
  seed = (seed * 16807) % 2147483647;
  return seed / 2147483647;
}
function branch(x, y, length, angle, width, depth) {
  const endX = x + Math.cos(angle) * length;
  const endY = y + Math.sin(angle) * length;
  branches.push({x, y, endX, endY, width});
  if (!depth) {
    tips.push({x:endX, y:endY, angle, shade:Math.floor(random()*4)});
    return;
  }
  for (const side of [-1, 1]) {
    const nextAngle = angle + side * (.35 + random()*.4);
    branch(endX, endY, length*(.65 + random()*.13), nextAngle, width*.65, depth-1);
  }
}
branch(480, 537, 140, -Math.PI/2, 22, 7);
const colors = ['#34674d','#52865a','#819a56','#a6b471'];
function leaf(x, y, size, angle, color) {
  ctx.save();
  ctx.translate(x,y); ctx.rotate(angle); ctx.scale(size,size);
  ctx.beginPath(); ctx.moveTo(0,0);
  ctx.quadraticCurveTo(8,-10,23,0); ctx.quadraticCurveTo(10,10,0,0);
  ctx.fillStyle = color; ctx.fill(); ctx.restore();
}
function disk(x,y,r,color) {
  ctx.beginPath(); ctx.arc(x,y,r,0,2*Math.PI); ctx.fillStyle=color; ctx.fill();
}
function paint(time) {
  ctx.clearRect(0,0,960,580);
  ctx.fillStyle='#d7ddbb'; ctx.beginPath(); ctx.ellipse(480,546,132,7,0,0,2*Math.PI); ctx.fill();
  ctx.lineCap='round';
  for (const b of branches) {
    ctx.beginPath(); ctx.moveTo(b.x,b.y);
    ctx.quadraticCurveTo(b.x*.55+b.endX*.45,b.y*.42+b.endY*.58,b.endX,b.endY);
    ctx.strokeStyle='#57533a'; ctx.lineWidth=b.width; ctx.stroke();
  }
  tips.forEach((p,i) => {
    const sway = reduced.matches || paused ? 0 : .12*Math.sin(time/1500 + i*.2);
    leaf(p.x,p.y,1.1,p.angle-.6+sway,colors[p.shade]);
    leaf(p.x,p.y,.9,p.angle+.7+sway,colors[(p.shade+1)%4]);
  });
  for (const {p,kind,born} of additions) {
    const scale = reduced.matches ? 1 : Math.min(1, Math.max(.05,(time-born)/550));
    ctx.save(); ctx.translate(p.x,p.y); ctx.scale(scale,scale);
    if (kind === 'join') leaf(0,0,1.75,p.angle,'#bedc61');
    if (kind === 'purchase') { disk(0,9,12,'#d76836'); disk(-4,5,2.8,'#ffd99c'); }
    if (kind === 'donation') {
      for (let i=0;i<5;i++) disk(9*Math.cos(i*2*Math.PI/5),9*Math.sin(i*2*Math.PI/5),7,'#e59fa9');
      disk(0,0,5,'#f7d66e');
    }
    ctx.restore();
  }
}
function animate(time) { paint(time); requestAnimationFrame(animate); }
function add(kind) {
  const p = tips[((counts.join+counts.purchase+counts.donation)*47+21)%tips.length];
  if (additions.length >= tips.length) additions.shift();
  additions.push({p,kind,born:performance.now()});
  counts[kind]++;
  document.getElementById(kind).textContent = counts[kind];
  const messages = {join:names[(counts.join-1)%names.length]+'님, 반가워요!',purchase:'구매 열매가 맺혔어요',donation:'기부 꽃이 피었어요'};
  document.querySelector('#message').textContent = messages[kind];
}
function next() {
  if (step === sequence.length*2) {
    step = 0; additions.length = 0;
    for (const kind of Object.keys(counts)) {
      counts[kind] = 0; document.getElementById(kind).textContent = '0';
    }
  }
  add(sequence[step++ % sequence.length]);
}
const toggle = document.querySelector('#toggle');
toggle.onclick = () => {
  paused = !paused; clearInterval(timer);
  toggle.textContent = paused ? '▶ 자동 재생' : 'Ⅱ 일시정지';
  if (!paused) timer = setInterval(next,4000);
};
document.querySelectorAll('[data-event]').forEach(button => {
  button.onclick = () => add(button.dataset.event);
});
next(); timer = setInterval(next,4000);
requestAnimationFrame(animate);
