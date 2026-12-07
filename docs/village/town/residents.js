// Routes and poses live in the same ground coordinates as the ending camera.
const distance=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
const key=p=>p.map(v=>Math.round(v*1000)).join('/');
const coats=['#9b404b','#d5a34f','#bdb298','#395e54','#915864','#725444','#a65a40'];
export const residentCoat=id=>coats[id%coats.length];
const count=sales=>sales<50?0:Math.min(27,2+Math.floor((sales-50)/10));

function closest(a,b,p){
  const dx=b[0]-a[0],dz=b[1]-a[1];
  const f=Math.max(0,Math.min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dz)/(dx*dx+dz*dz)));
  return [a[0]+f*dx,a[1]+f*dz];
}

function litRoads(town,route,plan){
  const lights=plan.segments.map(s=>({p:route.world([s.x,s.y]),step:s.start}));
  const tree=route.world(town.tree);
  const roads=[];
  for(const ends of town.endingRoads){
    const [a,b]=ends.map(route.world),length=distance(a,b);
    if(length<.02 || distance(closest(a,b,tree),tree)<2.1)continue;
    const parts=Math.ceil(length/.16),span=length/parts;
    let previous;
    for(let i=0;i<parts;i++){
      const f=(i+.5)/parts,p=[a[0]+f*(b[0]-a[0]),a[1]+f*(b[1]-a[1])];
      const distances=lights.map(light=>distance(p,light.p));
      const nearest=Math.min(...distances);
      let step=0;
      // Any light that can be nearest anywhere in this interval is at most
      // one interval length farther away at its midpoint (triangle inequality).
      for(let k=0;k<lights.length;k++)
        if(distances[k]<=nearest+span+.001)step=Math.max(step,lights[k].step);
      const threshold=Math.max(50,Math.ceil(step/10)*10);
      const end=i===parts-1?b:[a[0]+(b[0]-a[0])*(i+1)/parts,a[1]+(b[1]-a[1])*(i+1)/parts];
      if(previous?.step===threshold){
        previous.b=end;
      }else{
        previous={a:previous?.b??a,b:end,step:threshold};
        roads.push(previous);
      }
    }
  }
  return roads;
}

function itinerary(roads,id){
  const limit=id<2?50:50+(id-1)*10;
  const available=roads.filter(r=>r.step<=limit);
  const seeds=[[-4.294,3.33],[-5.9,0],[-7.8,0],[-8.43,2.91],[-4.294,5.25],[-3.45,5.82],[-2.922,2.52]];
  const target=seeds[id]??[-13+(id*3.73)%24,-9+(id*4.71)%21];
  const nearest=available.reduce((best,r)=>distance(closest(r.a,r.b,target),target)<
    distance(closest(best.a,best.b,target),target)?r:best);
  let last=nearest,current=id%2?last.a:last.b;
  const nodes=[closest(last.a,last.b,target),current];
  for(let j=0;j<6;j++){
    const junction=key(current);
    const choices=available.filter(r=>r!==last && (key(r.a)===junction || key(r.b)===junction));
    last=choices[(id+j)%choices.length]??last;
    current=key(last.a)===junction?last.b:last.a;
    nodes.push(current);
  }
  const legs=[];
  let length=0;
  for(let i=1;i<nodes.length;i++){
    const a=nodes[i-1],b=nodes[i],len=distance(a,b);
    if(len<.001)continue;
    legs.push({a,dx:(b[0]-a[0])/len,dz:(b[1]-a[1])/len,start:length,end:length+len});
    length+=len;
  }
  return {legs,length};
}

export function residentWalks(town,route,plan){
  let roads;
  const routes=[],born=[];
  function setSales(sales,time){
    const n=count(sales);
    if(n<=born.length)return;
    roads??=litRoads(town,route,plan);
    for(let id=born.length;id<n;id++){
      born.push(time);
      routes[id]??=itinerary(roads,id);
    }
  }
  function poses(sales,time,reduced){
    const n=Math.min(born.length,count(sales));
    return Array.from({length:n},(_,id)=>{
      const {legs,length}=routes[id];
      const age=reduced?0:Math.max(0,(time-born[id])/1000-(id===1?1.5:id%4*.22));
      const travel=age*(.32+(id%5)*.021)%(2*length);
      const direction=travel<length?1:-1;
      const d=direction===1?travel:2*length-travel;
      const leg=legs.find(l=>l.end>=d)??legs.at(-1);
      const x=leg.a[0]+leg.dx*(d-leg.start),z=leg.a[1]+leg.dz*(d-leg.start);
      const dx=leg.dx*direction,dz=leg.dz*direction;
      const swing=Math.sin(age*(6.9+id%3*.3));
      return {id,x,z,dx,dz,swing,scale:.32+(id%3)*.013,p:route.map([x,z])};
    });
  }
  return {setSales,poses,reset(){born.length=0;}};
}

export function drawResident(ctx,sheet,r){
  const dir=Math.abs(r.dx)>.5?(r.dx>0?1:3):(r.dz>0?0:2);
  const pose=r.swing<-.35?0:r.swing>.35?2:1;
  const size=36*r.scale/.32,[x,y]=r.p;
  ctx.fillStyle='#2b201d66';ctx.beginPath();ctx.ellipse(x,y,3.4,1.4,0,0,Math.PI*2);ctx.fill();
  ctx.drawImage(sheet,(dir*3+pose)*64,(r.id%14)*64,64,64,x-size/2,y-size*.78-.3*Math.abs(r.swing),size,size);
}
