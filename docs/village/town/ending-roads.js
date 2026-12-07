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
    if (!nodes.has(key)) nodes.set(key, {p, links:[], distance:Infinity});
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
  // Shortest street distance governs arrival at each junction, including loops.
  const pending = new Set(nodes.values());
  root.distance = 0;
  while (pending.size) {
    let first;
    for (const n of pending) if (!first || n.distance < first.distance) first=n;
    if (!Number.isFinite(first.distance)) break;
    pending.delete(first);
    for (const [next,length] of first.links) {
      if (first.distance+length < next.distance) {
        next.distance=first.distance+length;
        next.towardTree=first;
      }
    }
  }
  const branches = [];
  for (const {a,b,length} of edges) {
    if (!Number.isFinite(a.distance)) continue;
    const split = Math.max(0,Math.min(length,(length+b.distance-a.distance)/2));
    const peak = a.distance+split;
    const start = a.p.map((v,i)=>v+(b.p[i]-v)*split/length);
    for (const end of [a,b]) {
      if (peak-end.distance>.01) branches.push({start,end:end.p,hi:peak,lo:end.distance});
    }
  }
  // Both cameras receive precisely the same lit spans, including cross streets.
  function spans(shot,visit){
    if(!shot.lines || shot.flight>=.3)return;
    const phase=shot.seconds*120, spacing=120, width=28;
    for(const branch of branches){
      const {hi,lo}=branch, length=hi-lo;
      visit(branch,0,shot.routes,false);
      if(shot.routes<1){
        visit(branch,Math.max(0,shot.routes-width/length),shot.routes,true);
        continue;
      }
      for(let i=Math.floor((lo+phase-width)/spacing);i<=Math.floor((hi+phase)/spacing);i++){
        const from=Math.max(lo,i*spacing-phase),to=Math.min(hi,i*spacing-phase+width);
        if(to>from)visit(branch,(hi-to)/length,(hi-from)/length,true);
      }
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
