// Ground units are the same coordinates used by the frontage and road fixtures.
export function endingRoute(town){
  const basis=new Map(town.roads.map(r=>[String(r.cell),r.p]));
  const o=basis.get('0,0'), u=basis.get('1,0').map((v,i)=>v-o[i]), v=basis.get('0,1').map((n,i)=>n-o[i]);
  const det=u[0]*v[1]-u[1]*v[0];
  const world=([x,y])=>[((x-o[0])*v[1]-(y-o[1])*v[0])/det,(u[0]*(y-o[1])-u[1]*(x-o[0]))/det];
  const map=([x,z])=>[o[0]+x*u[0]+z*v[0],o[1]+x*u[1]+z*v[1]];
  // The uninterrupted west approach is collinear with the trunk in ground space.
  const tree=world(town.tree);
  const street=town.endingRoads.map(edge=>edge.map(world))
    .filter(edge=>edge.every(point=>Math.abs(point[1]-tree[1])<.02));
  const west=Math.min(...street.flat().map(point=>point[0]));
  const total=tree[0]-west;
  const at=d=>[west+Math.max(0,Math.min(total,d)),tree[1]];
  return {at,total,map,world};
}
