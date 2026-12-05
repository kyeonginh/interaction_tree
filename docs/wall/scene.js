// Fixed side view for the venue wall. Demo operator cues: 1 entry, 2/3 snow, 4 finale.
const canvas=document.querySelector('canvas'), c=canvas.getContext('2d');
const ink='#192923', paper='#f5e7c7', pine='#244438', red='#b9373e';
const visitors=[], showers=[];
let end=null;
function rect(x,y,w,h,col){c.fillStyle=col;c.fillRect(x,y,w,h)}
function line(x,y,u,v,width,col){c.strokeStyle=col;c.lineWidth=width;c.beginPath();c.moveTo(x,y);c.lineTo(u,v);c.stroke()}
function poly(points,col){c.fillStyle=col;c.beginPath();points.forEach(([x,y],i)=>i?c.lineTo(x,y):c.moveTo(x,y));c.closePath();c.fill()}
function dot(x,y,r,col){c.fillStyle=col;c.beginPath();c.arc(x,y,r,0,Math.PI*2);c.fill()}
function hash(n){const v=Math.sin(n*79.31+2)*43271;return v-Math.floor(v)}
function pathY(x){return 241+Math.floor(Math.min(1,Math.max(0,(x-291)/338))*13)*12}
function person(x,y,size,coat,scarf,phase,walk){
 c.save();c.translate(x,y);c.scale(size,size);
 const stride=walk?Math.sin(phase)*5:0;
 line(-4,-23,-5+stride,0,5,ink);line(4,-23,5-stride,0,5,ink);
 line(-7+stride,-1,-1+stride,-1,3,ink);line(3-stride,-1,9-stride,-1,3,ink);
 poly([[-6,-48],[3,-49],[10,-40],[13,-17],[-9,-17],[-10,-35]],coat);
 dot(1,-53,6,paper);poly([[-6,-54],[-6,-58],[0,-62],[6,-59],[7,-55]],ink);
 poly([[6,-54],[9,-51],[5,-51]],paper);
 poly([[-6,-49],[6,-49],[5,-45],[-3,-46],[-10,-39],[-13,-41]],scarf);
 line(1,-42,6+stride*.5,-31,3,coat);c.restore();
}
function entry(t){if(end===null)visitors.push(t)}
function snow(t){if(end===null)showers.push(t)}
function finish(t){if(end===null)end=t}
const start=performance.now();
document.addEventListener('keydown',e=>{
 if(e.repeat)return;
 const t=(performance.now()-start)/1000;
 if(e.key==='1')entry(t);if(e.key==='2'||e.key==='3')snow(t);if(e.key==='4')finish(t);
});
function draw(t){
 rect(0,0,960,540,'#78938a');
 // Back street facades and lit upper windows, clipped by the frame edges.
 for(let i=0;i<16;i++){
   const x=i*69-35,y=18+hash(i)*65;
   rect(x,y,64,186-y,i%3===0?'#496b60':'#58796a');
   rect(x-2,y,68,4,'#b6bda4');
   for(let j=0;j<4;j++){rect(x+9+(j%2)*28,y+12+Math.floor(j/2)*25,13,16,hash(i*9+j)>.7?'#d9bb8b':'#3d5d50')}
 }
 rect(0,156,960,384,pine);
 rect(0,175,960,6,'#455e49');
 for(let i=0;i<9;i++)rect(i*125+30,182,2,250,'#314e3e');
 // A red awning and cropped ticket counter at street level.
 rect(0,137,167,98,'#352a24');rect(0,158,145,59,'#dbad78');
 rect(0,210,169,30,'#97433e');
 for(let i=0;i<8;i++)poly([[i*24-10,122],[i*24+14,122],[i*24+6,151],[i*24-18,151]],i%2?'#b73f43':'#e1baa0');
 for(let i=0;i<5;i++){rect(6+i*13,203,6,7,'#fff0d2')}
 // Back row and the stage door.
 rect(733,208,177,193,'#152820');rect(742,218,155,176,'#592b2a');
 const opening=Math.max(0,...visitors.map(b=>Math.max(0,1-Math.abs(t-b-6.7)/1.45)));
 rect(782,235,80,163,'#281e20');rect(783,236,4+73*opening,161,'#e05b48');
 rect(777,225,90,5,red);rect(817,216,12,3,'#ffad79');
 person(883,397,1.1,'#6d8072','#bf8f67',0,false);
 // Continuous street and staircase.
 rect(0,240,294,300,ink);
 for(let i=0;i<13;i++)rect(291+i*26,241+i*12,27,305-i*12,ink);
 rect(629,397,331,143,ink);
 for(let x=0;x<960;x+=2)rect(x,pathY(x),2,4,'#dbcca9');
 for(let i=0;i<3;i++)person(181+i*45,240,.85+i*.05,['#a28e73','#405d50','#8e4644'][i],paper,0,false);
 for(const [i,b] of visitors.entries()){
   const age=t-b;if(age<0 || age>7.35)continue;
   const x=138+age*96;
   person(x,pathY(x)-Math.abs(Math.sin(age*9))*1.6,1,'#e0ceb2',[red,'#339580','#e4a852'][i%3],age*9,true);
 }
 // Cut steel railing follows the diagonal and leaves the gate entrance open.
 for(let i=0;i<15;i++){const x=274+i*25;line(x,pathY(x)-33,x,pathY(x),2,'#9e463b')}
 line(271,207,291,207,4,'#bc5143');line(291,207,630,363,4,'#bc5143');
 line(630,363,671,363,4,'#bc5143');
 // Downstairs audience: individual heads, coats and a raised hand.
 for(let i=0;i<22;i++){
   const x=14+i*46,y=553+hash(i+96)*12;
   person(x,y,1.05+hash(i+60)*.24,i%4===0?'#743e38':'#31453a','#58604a',0,false);
 }
 let settled=0;
 for(let j=0;j<showers.length;j++){
   const age=t-showers[j];if(age<0)continue;
   settled+=Math.min(age/4,1);
   for(let i=0;i<100;i++){
     const p=age*.27-hash(i+33)*.65;if(p<0||p>1)continue;
     const x=hash(i+240*j)*960+Math.sin(p*4+i)*13,y=p*(pathY(x)+20)-20;
     dot(x,y,1+hash(i+31)*1.6,paper);
   }
 }
 for(let i=0;i<Math.min(380,settled*125);i++){
   const x=hash(i+49)*960;rect(x,pathY(x)-1-hash(i+90)*2,2+hash(i)*5,2,paper);
 }
 if(end!==null && t>=end){
   const a=Math.min(1,(t-end)/1.3);c.save();c.globalAlpha=a;c.translate(823,194-8*(1-a));
   poly(Array.from({length:10},(_,i)=>[Math.sin(i*Math.PI/5)*(i%2?4:10),-Math.cos(i*Math.PI/5)*(i%2?4:10)]),'#f3d089');c.restore();
 }
}
function loop(now){draw((now-start)/1000);requestAnimationFrame(loop)}
requestAnimationFrame(loop);
