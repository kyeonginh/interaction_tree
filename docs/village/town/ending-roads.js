// The seaside plan supplies junction-to-junction segments. The original plan
// describes the same topology with adjacent paved cells.
function gridSegments(roads) {
  const paved = roads.filter(({cell:[x,y]})=>!(x>=-3 && x<=-1 && y>=-1 && y<=0));
  const cells = new Map(paved.map(r => [String(r.cell), r.p]));
  const segments = [];
  for (const {cell:[x,y], p} of paved) {
    for (const neighbor of [[x+1,y],[x,y+1]]) {
      const q = cells.get(String(neighbor));
      if (q) segments.push([p,q]);
    }
  }
  return segments;
}

export function endingRoads(town) {
  const nodes = new Map(), edges = [];
  function node(p) {
    const key = String(p);
    if (!nodes.has(key)) nodes.set(key, {p, links:[]});
    return nodes.get(key);
  }
  function connect(a,b) {
    const length = Math.hypot(b.p[0]-a.p[0], b.p[1]-a.p[1]);
    if (!length) return;
    edges.push({a,b,length});
    a.links.push([b,length]); b.links.push([a,length]);
  }
  const roads=town.endingRoads??gridSegments(town.roads), root=node(town.tree);
  // Split the road at the foot of the tree so the last light follows the paving.
  let nearestEdge,nearestDistance=Infinity;
  for(const edge of roads){
    const [a,b]=edge,dx=b[0]-a[0],dy=b[1]-a[1];
    const along=(root.p[0]-a[0])*dx+(root.p[1]-a[1])*dy;
    const t=Math.max(0,Math.min(1,along/(dx*dx+dy*dy)));
    const d=Math.hypot(root.p[0]-a[0]-t*dx,root.p[1]-a[1]-t*dy);
    if(d<nearestDistance){nearestDistance=d;nearestEdge=edge;}
  }
  for(const edge of roads){
    const [a,b]=edge;
    if(edge===nearestEdge){connect(node(a),root);connect(root,node(b));}
    else connect(node(a),node(b));
  }
  // Walk the exterior face of the planar street graph. Interior intersections
  // are never ignition sources, even on blocks with several outward branches.
  for(const n of nodes.values()){
    const angle=([v])=>Math.atan2(v.p[1]-n.p[1],v.p[0]-n.p[0]);
    n.links.sort((a,b)=>angle(a)-angle(b));
  }
  const left=[...nodes.values()].reduce((a,b)=>a.p[0]<b.p[0]?a:b);
  let current=left, next=left.links[0][0];
  const first=next, rim=new Set();
  do{
    rim.add(current);
    const back=next.links.findIndex(([v])=>v===current);
    const onward=next.links[(back+1)%next.links.length][0];
    current=next;next=onward;
  }while(current!==left || next!==first);

  function distances(sources){
    const pending=new Set(nodes.values());
    const result=new Map([...pending].map(n=>[n,sources.has(n)?0:Infinity]));
    while(pending.size){
      let closest;
      for(const n of pending)if(!closest || result.get(n)<result.get(closest))closest=n;
      pending.delete(closest);
      for(const [neighbor,length] of closest.links){
        result.set(neighbor,Math.min(result.get(neighbor),result.get(closest)+length));
      }
    }
    return result;
  }
  const fromRim=distances(rim),toTree=distances(new Set([root])),branches=[];
  for(const {a,b,length} of edges){
    // A front can enter from either junction. Split where the shortest path
    // changes ends so no disconnected speck appears halfway along an inner road.
    const split=metric=>Math.min(length,Math.max(0,(length+metric.get(b)-metric.get(a))/2));
    const stops=[...new Set([0,split(fromRim),split(toTree),length])].sort((x,y)=>x-y);
    const points=stops.map(d=>{
      const distance=metric=>Math.min(metric.get(a)+d,metric.get(b)+length-d);
      const outside=distance(fromRim);
      return {p:a.p.map((v,i)=>v+(b.p[i]-v)*d/length),when:outside/(outside+distance(toTree))};
    });
    for(let i=1;i<points.length;i++){
      const [start,end]=points.slice(i-1,i+1).sort((a,b)=>a.when-b.when);
      branches.push({start:start.p,end:end.p,begin:start.when,finish:end.when});
    }
  }
  function spans(shot,visit){
    if(!shot.lines || shot.flight>=.3)return;
    const tail=.065;
    for(const branch of branches){
      if(shot.routes<=branch.begin)continue;
      const duration=Math.max(.00001,branch.finish-branch.begin);
      const head=Math.min(1,(shot.routes-branch.begin)/duration);
      visit(branch,0,head,false);
      const back=Math.max(0,(shot.routes-tail-branch.begin)/duration);
      if(back<head)visit(branch,back,head,true);
    }
  }
  function draw(ctx,shot){
    if(!shot.lines || shot.flight>=.3)return;
    const lit=new Path2D(),streak=new Path2D();
    spans(shot,({start,end},a,b,bright)=>{
      const path=bright?streak:lit, dx=end[0]-start[0],dy=end[1]-start[1];
      path.moveTo(start[0]+a*dx,start[1]+a*dy);path.lineTo(start[0]+b*dx,start[1]+b*dy);
    });
    ctx.save();ctx.globalAlpha=shot.lines*(1-.72*shot.climb)*Math.max(0,1-shot.flight/.3);ctx.lineCap='round';
    ctx.strokeStyle='#eec37b99';ctx.lineWidth=1.35;ctx.stroke(lit);
    ctx.strokeStyle='#ffac5599';ctx.lineWidth=4.5;ctx.stroke(streak);
    ctx.strokeStyle='#fff1c4';ctx.lineWidth=1.8;ctx.stroke(streak);
    ctx.restore();
  }
  return {branches,spans,draw};
}
