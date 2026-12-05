// Objects share an isometric ground plane; sprites are painted from back to front.
const $ = selector => document.querySelector(selector);
const canvas = $('canvas'), ctx = canvas.getContext('2d');
const project = (x,y) => [(x-y)*30,(x+y)*14];
const mix = (a,b,t) => a+(b-a)*t;
const clamp = (v,min,max) => Math.max(min,Math.min(max,v));
function polygon(points,fill) {
  ctx.fillStyle=fill; ctx.beginPath();
  points.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));
  ctx.closePath(); ctx.fill();
}
function rect(x,y,w,h,c){ctx.fillStyle=c;ctx.fillRect(x,y,w,h)}
function disc(x,y,r,c){ctx.fillStyle=c;ctx.beginPath();ctx.arc(x,y,r,0,2*Math.PI);ctx.fill()}
function floor(x,y,w,h,c){polygon([[x,y],[x+w,y],[x+w,y+h],[x,y+h]].map(p=>project(...p)),c)}
const scenery=[];
function place(x,y,paint){scenery.push({x,y,paint,depth:x+y})}
let participation=0, snowUntil=0, finalTime=null;
function house(x,y,w,d,h,color,roof,label=''){
  place(x,y,()=>{
    function point(a,b,z){const [u,v]=project(a,b);return [u,v-z]}
    function face(vertices,c){polygon(vertices.map(p=>point(...p)),c)}
    const A=-w/2,B=w/2,C=-d/2,D=d/2;
    face([[A,D,0],[B,D,0],[B,D,h],[A,D,h]],color);
    face([[B,C,0],[B,D,0],[B,D,h],[B,C,h]],'#a1a498');
    face([[A-.12,D+.12,h],[B+.12,D+.12,h],[0,D+.12,h+29]],roof);
    face([[0,C-.12,h+29],[0,D+.12,h+29],[B+.12,D+.12,h],[B+.12,C-.12,h]],roof);
    face([[A-.12,C-.12,h],[A-.12,D+.12,h],[0,D+.12,h+29],[0,C-.12,h+29]],'#eff2dd');
    const snowWidth=Math.min(.93,.1+participation*.023);
    face([[0,C-.12,h+30],[0,D+.12,h+30],[B*snowWidth,D+.12,h+30-29*snowWidth],[B*snowWidth,C-.12,h+30-29*snowWidth]],'#f1f2df');
    for(let i=0;i<3;i++){
      const left=A+w*(.08+i*.31), right=left+w*.19;
      const lit=(Math.abs(Math.round(x*7+y*3))+i)%8<2+participation;
      face([[left,D,10],[right,D,10],[right,D,h-8],[left,D,h-8]],lit?'#ffcf77':'#53686a');
      face([[left,D,18],[right,D,18],[right,D,20],[left,D,20]],'#574f47');
    }
    const chimney=point(-w*.15,-d*.26,h+21);
    rect(chimney[0],chimney[1]-14,6,15,'#754e48');
    rect(chimney[0]-1,chimney[1]-15,8,3,'#ebe7d4');
    if(label){const [u,v]=point(0,D,h+2);ctx.save();ctx.translate(u,v);ctx.transform(1,.466,0,1,0,0);rect(-42,-10,84,14,'#b32b3c');ctx.fillStyle='#fff1d2';ctx.textAlign='center';ctx.font='bold 10px monospace';ctx.fillText(label,0,0);ctx.restore()}
  });
}
house(-4.6,-4.7,3.6,2.8,60,'#b34847','#842d3d','GIVE & GROOVE');
house(-6,-.8,1.9,1.8,35,'#c2b79c','#204d4c');
house(-6,2.6,1.7,1.9,30,'#cf6452','#732f39');
house(-1,-6,2,2.4,40,'#cfaa83','#1f5150');
house(2.4,-6.2,1.9,1.7,29,'#e3b88f','#9e4444');
house(5.8,-4.7,2,2.2,38,'#65908a','#294848');
house(6.2,-.8,1.7,1.6,27,'#ce7562','#764348');
function pine(x,y,size){
  place(x,y,()=>{
    ctx.scale(size,size);rect(-2,-12,4,12,'#695443');
    for(let k=0;k<3;k++){
      const top=-43-k*9,bottom=-8-k*12,r=16-k*3;
      polygon([[-r,bottom],[0,top],[r,bottom],[0,bottom+4]],'#21594e');
      polygon([[0,top],[r,bottom],[0,bottom+4]],'#17483e');
      polygon([[-r*.62,mix(top,bottom,.62)],[0,top],[r*.62,mix(top,bottom,.62)],[2,top+15],[-3,top+19]],'#dce6d5');
    }
  });
}
for(const [x,y,s] of [[-7,-6,1],[-7,-4,.8],[-7,5,1.1],[-5,6,.8],[-4,7,.6],[5,-7,1],[7,-6,.8],[7,3,1],[6,5,.85],[5,7,.6],[-3,-7,1.1]]) pine(x,y,s);
for(const [x,y] of [[-3,4],[3,4],[-3,-2],[3,-2],[-1,7],[1,7]]){
  place(x,y,()=>{rect(-1,-26,2,25,'#41524c');rect(-4,-31,8,7,'#ffdb87');polygon([[-5,-31],[0,-36],[5,-31]],'#3d4d49')});
}
place(0,7,()=>{ctx.save();ctx.transform(1,.467,0,1,0,0);rect(-26,-37,2,37,'#345b52');rect(25,-37,2,37,'#345b52');rect(-29,-41,58,12,'#225448');ctx.fillStyle='ivory';ctx.font='8px monospace';ctx.textAlign='center';ctx.fillText('KISS & RIDE',0,-32);ctx.restore()});
// Festoon lamps and market stalls frame the square without blocking the entrance.
function festoon(x,y,span){
  place(x,y,()=>{
    for(const dx of [-span,span])rect(dx,-40,2,40,'#4c554e');
    ctx.strokeStyle='#5d6558';ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(-span,-39);
    ctx.quadraticCurveTo(0,-22,span,-39);ctx.stroke();
    for(let i=1;i<12;i++){
      const t=i/12;disc(mix(-span,span,t),-39+34*t*(1-t)+2,2.2,i%2?'#fce7b2':'#dab476');
    }
  });
}
festoon(-2.8,-2.9,43);festoon(2.1,-3.8,38);
function stall(x,y,green){
  place(x,y,()=>{
    rect(-17,-24,2,24,'#73544a');rect(15,-24,2,24,'#73544a');
    rect(-18,-9,36,10,green?'#447b6d':'#ad5750');
    for(let i=0;i<6;i++)polygon([[-22+i*7,-21],[-18+i*7,-29],[-11+i*7,-29],[-15+i*7,-21]],i%2?'#f4dfbc':green?'#39695c':'#bd5249');
    for(let i=0;i<4;i++)rect(-12+i*6,-13,3,4,'#dba357');
  });
}
stall(4,2.4,false);stall(-4,2,true);
const people=[], flakes=[];
let my=null, selected=null, zoom=1, targetZoom=1, cam=[0,0], aim=[0,0], follow=false;
let scale=1, ox=0, oy=0, clock=0;
const colors=['#dc4144','#188578','#edb53d','#a96792'];
const names=['지우','하늘','재이','은솔','단비','루','유진','시온'];
function random(i){const n=Math.sin(i*12.9898+65.3)*43758.5453;return n-Math.floor(n)}
function add(name,scarf,enter){
  if(people.length>=400 || finalTime!==null)return null;
  const id=people.length, x=random(id*7)*8-4,y=random(id*7+1)*7-3;
  const p={id,name,scarf,x,y,homeX:x,homeY:y,born:enter?performance.now():-10000};
  people.push(p);$('#count').textContent=people.length;return p;
}
function position(p,t){
  const age=clamp((t-p.born)/4400,0,1);
  const stroll=p.id%4===0;
  let x=p.homeX+(stroll?.56*Math.sin(t/3000+p.id):0),y=p.homeY+(stroll?.46*Math.cos(t/3400+p.id):0);
  x=mix(0,x,age);y=mix(7.7,y,age);
  if(finalTime!==null){
    const gather=clamp((t-finalTime)/3000,0,1),a=p.id*2.4,r=Math.sqrt((p.id+.5)/people.length)*3;
    x=mix(x,Math.cos(a)*r-1,gather);y=mix(y,Math.sin(a)*r-1,gather);
  }
  p.x=x;p.y=y;
}
function person(p){
  const foot=(p.id%4===0 || clock-p.born<4400) && finalTime===null?Math.sin(clock/155+p.id)*.9:0;
  rect(-2, -3,1.7,3+foot,'#343947');rect(.6,-3,1.7,3-foot,'#343947');
  rect(-2.8,-7,5.6,5,['#343f4a','#91555a','#778f82','#ae8b65'][p.id%4]);
  rect(-2,-10,4,3.3,['#edc6a5','#c69570','#b48369'][p.id%3]);
  rect(-2.4,-11,4.6,2.2,'#483b39');rect(-3,-7.6,6,1.6,p.scarf);rect(1,-7,1.5,3,p.scarf);
}
function view(p){const [x,y]=project(p.x,p.y);return [ox+x*scale,oy+y*scale]}
function focus(p){if(!p)return;selected=p;follow=true;targetZoom=3;$('#overview').disabled=false}
function overview(){follow=false;selected=null;targetZoom=1;aim=[0,0]}
function frame(t){
  requestAnimationFrame(frame);
  if(t-clock<32)return;
  clock=t;const w=canvas.clientWidth,h=canvas.clientHeight,dpr=Math.min(devicePixelRatio,2);
  if(canvas.width!==Math.round(w*dpr)||canvas.height!==Math.round(h*dpr)){canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr)}
  ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,w,h);
  people.forEach(p=>position(p,t));
  if(follow && selected)aim=project(selected.x,selected.y);
  zoom=mix(zoom,targetZoom,.13);cam=cam.map((v,i)=>mix(v,aim[i],.16));
  scale=Math.min(w/1030,h/580)*zoom;ox=w*.5-cam[0]*scale;oy=h*.55-cam[1]*scale;
  ctx.save();ctx.translate(ox,oy);ctx.scale(scale,scale);
  polygon([[-480,0],[0,224],[480,0],[480,10],[0,238],[-480,10]],'#718e88');
  floor(-8,-8,16,16,'#e0e9d9');floor(-4.5,-3.6,9,8.2,'#ced2c2');floor(-.8,4.6,1.6,3.4,'#c5c9bd');
  for(let i=0;i<90;i++){const [x,y]=project(random(i+702)*8-4,random(i+251)*7-3);rect(x,y,4,1,'#babfb1')}
  const items=scenery.concat(people.map(p=>({x:p.x,y:p.y,depth:p.x+p.y,p}))).sort((a,b)=>a.depth-b.depth);
  for(const item of items){const [x,y]=project(item.x,item.y);ctx.save();ctx.translate(x,y);if(item.p)person(item.p);else item.paint();ctx.restore()}
  if(finalTime!==null && t-finalTime>2300){const [x,y]=project(-4.6,-4.7);ctx.fillStyle='#ffdd78';ctx.textAlign='center';ctx.font='32px serif';ctx.fillText('★',x,y-100)}
  ctx.restore();
  if(selected){const [x,y]=view(selected);ctx.font='bold 14px sans-serif';const tw=ctx.measureText(selected.name).width+18;
    rect(x-tw/2,y-12*scale-23,tw,22,'#183c40');ctx.textAlign='center';ctx.fillStyle='#fff2d5';ctx.fillText(selected.name,x,y-12*scale-7)}
  if(t<snowUntil && flakes.length<110)flakes.push({x:Math.random(),start:t});
  for(let i=flakes.length-1;i>=0;i--){const f=flakes[i],v=(t-f.start)/3300;if(v>1)flakes.splice(i,1);else disc(f.x*w+Math.sin(v*7+i)*8,v*h,2,'#ffffef')}
}
requestAnimationFrame(frame);
function controls(){ $('#mine').disabled=!my; $('#fill').disabled=people.length>=400 || finalTime!==null }
const form=$('form');
form.onsubmit=e=>{
  e.preventDefault();const name=form.elements.name.value.trim();if(!name)return;
  const p=add(name,form.elements.scarf.value,true);if(!p){$('output').value='입장이 마감됐어요.';return}
  my=p;focus(p);$('output').value=name+'님이 마을에 들어왔어요.';controls();
};
$('#fill').onclick=()=>{while(people.length<400)add(names[people.length%8],colors[people.length%4],false);overview();controls();$('output').value='주민 400명이 모인 공연 마을이에요.'};
$('#mine').onclick=()=>focus(my);$('#overview').onclick=overview;
$('#more').onclick=()=>{targetZoom=clamp(targetZoom*1.5,1,4)};
$('#less').onclick=()=>{targetZoom=clamp(targetZoom/1.5,1,4);if(targetZoom===1)overview()};
for(const b of document.querySelectorAll('[data-event]')) b.onclick=()=>{
  const count=$('#'+b.dataset.event);count.textContent=Number(count.textContent)+1;
  participation++;snowUntil=performance.now()+3400;$('output').value='마을에 눈이 내리고 창가에 불이 켜져요.';
};
$('#finish').onclick=()=>{
  finalTime=performance.now();overview();$('output').value='공연이 끝났어요. 주민들이 광장에 모여요.';
  document.querySelectorAll('form button,[data-event],#finish').forEach(b=>b.disabled=true);$('#reset').hidden=false;controls();
};
$('#reset').onclick=()=>location.reload();
let drag=null;
canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);drag={x:e.clientX,y:e.clientY,start:e.clientX,startY:e.clientY,moved:false}};
canvas.onpointermove=e=>{if(!drag)return;if(Math.hypot(e.clientX-drag.start,e.clientY-drag.startY)>4)drag.moved=true;
 if(drag.moved){follow=false;aim=[clamp(aim[0]-(e.clientX-drag.x)/scale,-440,440),clamp(aim[1]-(e.clientY-drag.y)/scale,-230,230)]}
 drag.x=e.clientX;drag.y=e.clientY};
canvas.onpointerup=e=>{if(drag && !drag.moved){
 const r=canvas.getBoundingClientRect();let best=null,min=24;
 for(const p of people){const [x,y]=view(p),dist=Math.hypot(e.clientX-r.left-x,e.clientY-r.top-y+5*scale);if(dist<min){best=p;min=dist}}
 focus(best)}drag=null};
canvas.onpointercancel=()=>{drag=null};controls();
