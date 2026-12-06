const canvas=document.querySelector('canvas'),c=canvas.getContext('2d');
const W=1200,H=660;
const houses=[],people=[],storms=[];
let ended=null, snow=0;
const colors=['#aa3f44','#34665c','#334349'], walls=['#f5ddae','#e7c7a4','#c6d3bc'];
const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x));
function noise(n){const x=Math.sin(127.1*n+57)*43758.5453;return x-Math.floor(x)}
function poly(pts,col){c.fillStyle=col;c.beginPath();pts.forEach(([x,y],i)=>i?c.lineTo(x,y):c.moveTo(x,y));c.closePath();c.fill()}
function box(x,y,w,h,col){c.fillStyle=col;c.fillRect(x,y,w,h)}
function circle(x,y,r,col){c.fillStyle=col;c.beginPath();c.arc(x,y,r,0,2*Math.PI);c.fill()}
function lane(x){return 460+43*Math.sin((x-330)/224)+.018*(x-600)}
// Town grows outward along terraced lanes. The lower promenade stays open for residents.
const sites=[];
for(let row=0;row<21;row++)for(let col=-14;col<=14;col++){
 const x=col*66+(row%2)*31+(noise(row*78+col)*14-7);
 const y=lane(x+600)-row*42-14;
 sites.push({x:x+600,y,rank:Math.hypot(x/67,row*1.35)+noise(col+row*67)*.35});
}
sites.sort((a,b)=>a.rank-b.rank);
function entry(t,color=0){if(ended===null && houses.length<400)houses.push({t,color,site:sites[houses.length],id:houses.length})}
function donate(t){if(ended===null)people.push({t,id:people.length})}
function buy(t){if(ended===null){storms.push(t);snow++}}
function finish(t){if(ended===null)ended=t}
function house(h,t){
 const {x,y}=h.site;
 const born=clamp((t-h.t)/.8);
 const height=27+noise(h.id+6)*15,w=32+noise(h.id+3)*9,roof=colors[h.color];
 c.save();c.translate(x,y);c.scale(1,1-Math.pow(1-born,3));
 box(-w*.55,-height,w, height,walls[h.id%3]);
 poly([[w*.45,-height],[w*.75,-height-5],[w*.75,-5],[w*.45,0]],'#acaa98');
 const ridge=-height-19-noise(h.id+8)*8;
 poly([[-w*.62,-height],[0,ridge],[w*.50,-height]],roof);
 poly([[0,ridge],[w*.27,ridge-5],[w*.83,-height-5],[w*.50,-height]],roof);
 box(w*.30,ridge-2,4,11,'#744f48');box(w*.29,ridge-3,6,2,'#dbccb1');
 if(snow){const a=Math.min(.82,.14+snow*.06);
 poly([[0,ridge],[w*.27,ridge-5],[w*(.27+.56*a),ridge-5+(-height-ridge)*a],[w*.50*a,ridge+(-height-ridge)*a]],'#f8efdc')}
 box(-w*.38,-height+7,7,9,'#765e4e');box(-w*.36,-height+8,5,7,'#ffcf79');
 box(w*.17,-height+7,6,8,'#f8c677');box(-3,-15,7,15,'#67544a');
 if(h.id%3===0){poly([[-w*.49,-19],[w*.39,-19],[w*.48,-14],[-w*.56,-14]],roof);box(-w*.42,-3,w*.8,2,'#98745d')}
 c.restore();
}
function pine(x,y,s){
 c.save();c.translate(x,y);c.scale(s,s);box(-1,-8,3,10,'#514c40');
 for(let k=0;k<3;k++)poly([[-13+k*2,-k*10],[0,-27-k*8],[13-k*2,-k*10]],k%2?'#31594c':'#214c43');c.restore()
}
function resident(p,t){
 const age=t-p.t;const start=600+(noise(p.id+3)-.5)*420;
 const x=start+Math.sin(age*.22+p.id*.8)*42;
 const y=lane(x)+12+noise(p.id+52)*13-Math.abs(Math.sin(age*5))*.8;
 c.save();c.translate(x,y);const a=clamp(age/.55);c.scale(a,a);
 const stride=Math.sin(age*5)*1.4;
 box(-2.8-stride,-4,2,4,'#2d3833');box(1+stride,-4,2,4,'#2d3833');
 poly([[-2.8,-12],[2.6,-12],[4.4,-3],[-4,-3]],['#9a3f46','#596e60','#565766'][p.id%3]);circle(0,-14,3,'#e9bf97');box(-3,-17,6,2,'#383c38');box(-3,-12,6,2,'#e0ae60');c.restore();
}
function draw(t){
 const grad=c.createLinearGradient(0,0,0,H);grad.addColorStop(0,'#142f37');grad.addColorStop(.55,'#839d93');grad.addColorStop(1,'#d5cbb1');c.fillStyle=grad;c.fillRect(0,0,W,H);
 circle(890,85,30,'#ebd7aa');
 for(let k=0;k<3;k++){const pts=[[-10,H]];for(let x=-10;x<=W+15;x+=10)pts.push([x,230+k*44+30*Math.sin(x/220+k*2)+18*Math.cos(x/85+k)]);pts.push([W+15,H]);poly(pts,['#73938b','#62857b','#446e62'][k])}
 // Camera gently pulls back as the occupied hillside grows.
 const ext=houses.reduce((v,h)=>Math.max(v,(1-Math.exp(-clamp(t-h.t,0,50)*1.8))*Math.max(Math.abs(h.site.x-600)/490,(460-h.site.y)/325)),0);
 const zoom=1.65/Math.max(1,ext*1.65);
 c.save();c.translate(600,478);c.scale(zoom,zoom);c.translate(-600,-469);
 if(houses.length>1){
   const ridge=[];
   for(let x=-1800;x<=3000;x+=35){
     let surface=lane(x)-26;
     for(const h of houses){
       const rise=clamp((t-h.t)/.9);
       surface=Math.min(surface,lane(x)-26+rise*(h.site.y-12+Math.abs(h.site.x-x)*.68-(lane(x)-26)));
     }
     ridge.push([x,surface]);
   }
   poly([...ridge,[3000,1700],[-1800,1700]],'#69867a');
 }
 const bank=[];for(let x=-1800;x<=3000;x+=14)bank.push([x,lane(x)-26]);
 poly([...bank,[3000,1700],[-1800,1700]],'#c2d2bd');
 poly([...bank.map(([x,y])=>[x,y+26]),...bank.slice().reverse().map(([x,y])=>[x,y+57])],'#a6967c');
 for(let i=0;i<52;i++){const x=-850+i*57;pine(x,lane(x)-42-noise(i)*30,.55+noise(i+71)*.66)}
 for(const h of houses.slice().sort((a,b)=>a.site.y-b.site.y))house(h,t);
 people.forEach(p=>resident(p,t));
 for(let i=0;i<18;i++){const x=60+i*78,y=lane(x)+46+noise(i+49)*38;
 if(i%3===0){box(x,y-31,2,31,'#40564e');box(x-2,y-35,6,6,'#ffdc92')}else if(i%3===1)pine(x,y,.78)}
 c.restore();
 for(const b of storms){const age=t-b;if(age<0 || age>5)continue;
 for(let i=0;i<130;i++){const p=age/3.4-noise(i)*.45;if(p<0||p>1)continue;
 circle(noise(i+28)*W+Math.sin(p*4+i)*12,p*H,1+noise(i+79)*2,'#fff5dd')}}
 if(ended!==null){c.save();c.globalAlpha=clamp(t-ended);c.translate(600,145);
 poly(Array.from({length:10},(_,i)=>[Math.sin(i*Math.PI/5)*(i%2?5:13),-Math.cos(i*Math.PI/5)*(i%2?5:13)]),'#ffe3a1');c.restore()}
}
const now=()=>performance.now()/1000;
document.querySelector('#entry').onclick=()=>entry(now(),Number(document.querySelector('#roof').value));
document.querySelector('#donate').onclick=()=>donate(now());
document.querySelector('#buy').onclick=()=>buy(now());
document.querySelector('#finish').onclick=()=>finish(now());
document.querySelector('#many').onclick=()=>{if(ended!==null)return;while(houses.length<400)entry(now(),Math.floor(noise(houses.length)*3))};
document.querySelector('#reset').onclick=()=>location.reload();
document.querySelector('#full').onclick=()=>document.documentElement.requestFullscreen?.();
function animate(){draw(now());requestAnimationFrame(animate)}animate();
