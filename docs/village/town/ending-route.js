// Ground units are the same coordinates used by the frontage and road fixtures.
const mix=(a,b,t)=>a.map((v,i)=>v+(b[i]-v)*t);
const length=(a,b)=>Math.hypot(b[0]-a[0],b[1]-a[1]);
export function endingRoute(town){
  const basis=new Map(town.roads.map(r=>[String(r.cell),r.p]));
  const o=basis.get('0,0'), u=basis.get('1,0').map((v,i)=>v-o[i]), v=basis.get('0,1').map((n,i)=>n-o[i]);
  const det=u[0]*v[1]-u[1]*v[0];
  const world=([x,y])=>[((x-o[0])*v[1]-(y-o[1])*v[0])/det,(u[0]*(y-o[1])-u[1]*(x-o[0]))/det];
  const map=([x,z])=>[o[0]+x*u[0]+z*v[0],o[1]+x*u[1]+z*v[1]];
  const nodes=new Map();
  function node(p){
    const key=String(p);
    if(!nodes.has(key))nodes.set(key,{p:world(p),neighbors:[]});
    return nodes.get(key);
  }
  for(const [a,b] of town.endingRoads){
    const left=node(a),right=node(b);
    left.neighbors.push(right);right.neighbors.push(left);
  }
  function nearest(p){
    return [...nodes.values()].reduce((a,b)=>length(a.p,p)<length(b.p,p)?a:b);
  }
  // Start at the outer end of the street feeding the southwest plaza junction.
  // Walk linked edges, then cross the paved square to the actual tree anchor.
  const corner=nearest([-2.92,2.91]), entrance=nearest([-2.92,0]);
  let outer=corner;
  for(;;){
    const west=outer.neighbors.find(n=>Math.abs(n.p[1]-outer.p[1])<.02 && n.p[0]<outer.p[0]-.02);
    if(!west)break;
    outer=west;
  }
  const tree=world(town.tree);
  // Each turn is an existing intersection. The last leg runs straight to the trunk.
  const waypoints=[outer.p,...[[-14.12,2.91],[-14.12,5.82],[-9.80,5.82],
    [-9.80,2.91]].map(q=>nearest(q).p),corner.p,entrance.p,tree];
  // Fillet the right-angle junctions inside the width of the paving.
  const points=[waypoints[0]];
  for(let i=1;i<waypoints.length-1;i++){
    const [a,b,c]=waypoints.slice(i-1,i+2);
    const r=Math.min(.36,length(a,b)/3,length(b,c)/3);
    const before=mix(b,a,r/length(a,b)),after=mix(b,c,r/length(b,c));
    for(let j=0;j<=12;j++){
      const t=j/12;points.push(mix(mix(before,b,t),mix(b,after,t),t));
    }
  }
  points.push(tree);
  const distances=[0];
  for(let i=1;i<points.length;i++)distances.push(distances[i-1]+length(points[i-1],points[i]));
  const total=distances.at(-1);
  function at(d){
    if(d<=0)return points[0];
    const i=distances.findIndex(v=>v>=d);
    return i<0?tree:mix(points[i-1],points[i],(d-distances[i-1])/(distances[i]-distances[i-1]));
  }
  return {at,total,map,world};
}
