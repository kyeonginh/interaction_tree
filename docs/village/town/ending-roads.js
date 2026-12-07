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
  for (const [a,b] of town.endingRoads ?? gridSegments(town.roads)) connect(node(a),node(b));
  const root = node(town.tree);
  if (!root.links.length) {
    let closest, best = Infinity;
    for (const n of nodes.values()) {
      const d = Math.hypot(n.p[0]-root.p[0],n.p[1]-root.p[1]);
      if (n !== root && d < best) { best=d; closest=n; }
    }
    if (closest) connect(root,closest);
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
  const outline = new Path2D(), branches = [];
  let farthest = 0;
  for (const {a,b,length} of edges) {
    outline.moveTo(...a.p); outline.lineTo(...b.p);
    if (!Number.isFinite(a.distance)) continue;
    const split = Math.max(0,Math.min(length,(length+b.distance-a.distance)/2));
    const peak = a.distance+split;
    const start = a.p.map((v,i)=>v+(b.p[i]-v)*split/length);
    for (const end of [a,b]) {
      if (peak-end.distance>.01) branches.push({start,end:end.p,hi:peak,lo:end.distance});
    }
    farthest=Math.max(farthest,peak);
  }
  const outer=[...nodes.values()].filter(n=>Number.isFinite(n.distance))
    .reduce((best,n)=>n.distance>best.distance?n:best,root);
  const path=[];
  for(let n=outer;n;n=n.towardTree) path.push(n);
  function follow(routes) {
    const remaining=Math.min(outer.distance,Math.max(0,farthest*(1-routes)-90*routes));
    const i=path.findIndex(n=>n.distance<=remaining);
    if(i<=0) return outer.p;
    const a=path[i-1], b=path[i], t=(a.distance-remaining)/(a.distance-b.distance);
    return a.p.map((value,j)=>value+(b.p[j]-value)*t);
  }
  function draw(ctx,shot) {
    if (!shot.lines || shot.flight >= .3) return;
    ctx.save();
    ctx.globalAlpha=shot.lines*(1-.72*shot.climb)*Math.max(0,1-shot.flight/.3);
    ctx.lineCap='round';
    ctx.strokeStyle='#e9a95680';ctx.lineWidth=3.4;ctx.stroke(outline);
    ctx.strokeStyle='#ffdc96cf';ctx.lineWidth=1.15;ctx.stroke(outline);
    // A narrow travelling band brightens successive segments and hands light
    // to the next street at exactly the same junction.
    const tail=90, head=farthest*(1-shot.routes)-tail*shot.routes;
    const streak=new Path2D();
    for (const {start,end,hi,lo} of branches) {
      const far=Math.min(hi,head+tail), near=Math.max(lo,head);
      if (far<=near) continue;
      const t=(hi-far)/(hi-lo), u=(hi-near)/(hi-lo);
      streak.moveTo(start[0]+(end[0]-start[0])*t,start[1]+(end[1]-start[1])*t);
      streak.lineTo(start[0]+(end[0]-start[0])*u,start[1]+(end[1]-start[1])*u);
    }
    ctx.strokeStyle='#ffac55aa';ctx.lineWidth=6;ctx.stroke(streak);
    ctx.strokeStyle='#fff4cb';ctx.lineWidth=2.6;ctx.stroke(streak);
    ctx.restore();
  };
  return {follow,draw};
}
