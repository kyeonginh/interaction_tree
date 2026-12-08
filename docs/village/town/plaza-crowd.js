// Plan once from the live positions. Residents follow their road to a plaza
// entrance, then turn around the planter to an unoccupied standing place.
export function gatherTown(town,route,people){
  const center=route.world(town.tree);
  const distance=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
  const bearing=p=>Math.atan2(p[1]-center[1],p[0]-center[0]);
  const onRing=(r,a)=>[center[0]+r*Math.cos(a),center[1]+r*Math.sin(a)];
  const nodes=new Map();
  function node(pixel){
    const key=String(pixel);
    if(!nodes.has(key))nodes.set(key,{p:route.world(pixel),links:[],cost:Infinity});
    return nodes.get(key);
  }
  const roads=town.endingRoads.map(([p,q])=>{
    const a=node(p),b=node(q);a.links.push(b);b.links.push(a);return [a,b];
  });
  const open=new Set(nodes.values());
  for(const n of open)if(distance(n.p,center)<4.5)n.cost=distance(n.p,center);
  while(open.size){
    let best;
    for(const n of open)if(!best || n.cost<best.cost)best=n;
    if(!Number.isFinite(best.cost))break;
    open.delete(best);
    for(const n of best.links){
      const cost=best.cost+distance(best.p,n.p);
      if(cost<n.cost){n.cost=cost;n.next=best;}
    }
  }
  const slots=[];
  for(let row=0;row<4;row++){
    const radius=2.20+.28*row,count=43+4*row;
    for(let i=0;i<count;i++){
      const angle=2*Math.PI*(i+.46*row+.19*Math.sin(i*9+row*17))/count;
      const p=onRing(radius+.076*Math.sin(i*8+row),angle);
      if(town.plazaPlanters.some(([x,z])=>Math.abs(p[0]-(x+1.21*Math.sign(z)))<1.05 && Math.abs(p[1]-z*.89)<.44))continue;
      slots.push({p,row});
    }
  }
  const paths=new Map();
  for(const r of people.slice().sort((a,b)=>distance([a.x,a.z],center)-distance([b.x,b.z],center))){
    if(!slots.length)break;
    const start=[r.x,r.z],points=[start];
    let bestGap=Infinity,entry;
    for(const [a,b] of roads){
      const gap=distance(start,a.p)+distance(start,b.p)-distance(a.p,b.p);
      if(gap>=bestGap)continue;
      bestGap=gap;entry=a.cost+distance(start,a.p)<b.cost+distance(start,b.p)?a:b;
    }
    if(!entry || !Number.isFinite(entry.cost))continue;
    let n=entry;
    if(distance(start,center)>4.4){
      while(n){points.push(n.p);n=n.next;}
    }
    const from=points.at(-1),a=bearing(from);
    const score=slot=>distance(slot.p,from)+slot.row*.64;
    const chosen=slots.reduce((best,slot)=>score(slot)<score(best)?slot:best);
    slots.splice(slots.indexOf(chosen),1);
    const target=chosen.p;
    const rad=distance(target,center), turn=Math.atan2(Math.sin(bearing(target)-a),Math.cos(bearing(target)-a));
    const steps=Math.ceil(Math.abs(turn)*5);
    points.push(onRing(rad,a));
    for(let i=1;i<=steps;i++)points.push(onRing(rad,a+turn*i/steps));
    let total=0;
    const legs=[];
    for(let i=1;i<points.length;i++){
      const p=points[i-1],q=points[i],length=distance(p,q);
      if(length<.001)continue;
      legs.push({p,q,length,start:total});total+=length;
    }
    paths.set(r.id,{r,legs,total,target});
  }
  return (ms,reduced)=>Array.from(paths.values(),({r,legs,total,target})=>{
    const progress=Math.min(1,Math.max(0,ms/(11200+(r.id%11)*230)));
    const d=total*(1-(1-progress)**1.4),leg=legs.find(l=>l.start+l.length>d);
    let [x,z]=target,dx=center[0]-x,dz=center[1]-z;
    if(leg){
      const f=(d-leg.start)/leg.length;
      dx=leg.q[0]-leg.p[0];dz=leg.q[1]-leg.p[1];x=leg.p[0]+f*dx;z=leg.p[1]+f*dz;
    }
    const norm=Math.hypot(dx,dz)||1;
    return {...r,x,z,dx:dx/norm,dz:dz/norm,p:route.map([x,z]),swing:leg&&!reduced?Math.sin(ms*.007+r.id):0};
  });
}
