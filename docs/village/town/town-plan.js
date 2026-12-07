// One activation rank governs each short stretch of pavement and its fixtures.
export function streetPlan(town) {
  const cells = new Map(town.roads.map(r => [String(r.cell), r.p]));
  const origin=cells.get('0,0'), x1=cells.get('1,0'), y1=cells.get('0,1');
  const tx=x1[0]-origin[0], ty=x1[1]-origin[1], nx=y1[0]-origin[0], ny=y1[1]-origin[1];
  const edges=town.edges ?? [];
  if (!town.edges) {
    for (const {cell:[x,y],p} of town.roads) {
      if (Math.max(Math.abs(x),Math.abs(y))<3) continue;
      for (const [dx,dy,ax,ay,bx,by] of [[1,0,tx,ty,nx,ny],[0,1,nx,ny,tx,ty]]) {
        if (!cells.has(String([x+dx,y+dy])) || Math.max(Math.abs(x+dx),Math.abs(y+dy))<3) continue;
        const lane=dx ? y : x, along=dx ? x : y;
        const side=(lane+Math.floor(along/6))%2 ? 1 : -1;
        edges.push([p[0]+.5*ax,p[1]+.5*ay,ax,ay,bx*side,by*side,(along+lane)%3===0]);
      }
    }
  }
  // Measure on the ground plane so equal-depth streets light together in an isometric view.
  const aspect=Math.abs(tx/ty);
  const metric=(x,y)=>x*x+y*y*aspect*aspect;
  const segments=edges.map(([x,y,ax,ay,bx,by,fixture])=>({
    x,y,transform:[ax,ay,bx,by,x,y],fixture,
    radius:metric(x-town.tree[0],y-town.tree[1])
  })).sort((a,b)=>a.radius-b.radius || a.x-b.x || a.y-b.y);
  segments.forEach((s,i)=>{s.start=1+Math.round(299*i/Math.max(1,segments.length-1));});
  function stepAt(x,y) {
    let best=Infinity, step=1;
    for (const s of segments) {
      const d=metric(x-s.x,y-s.y);
      if(d<best){best=d; step=s.start;}
    }
    return step;
  }
  return {segments,stepAt};
}

export function lightLevel(sales,start) {
  const active=Math.max(0,Math.min(1,sales-start+1));
  const finish=Math.max(0,Math.min(1,(sales-300)/100));
  return active*(.62+.38*finish);
}

// Interleave districts from the first arrival. Each slot keeps its atlas and lighting data.
export function scatterAdmissions(town,festival) {
  let seed=1061;
  const random=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
  const bins=new Map(), cx=town.width/2, cy=town.height/2;
  town.buildings.forEach((b,i)=>{
    const key=[Math.floor((b.p[0]-cx)/170),Math.floor((b.p[1]-cy)/103)].join(',');
    if(!bins.has(key)) bins.set(key,[]);
    bins.get(key).push(i);
  });
  function shuffle(list){
    for(let i=list.length-1;i>0;i--){
      const j=Math.floor(random()*(i+1));
      [list[i],list[j]]=[list[j],list[i]];
    }
    return list;
  }
  const districts=[...bins.values()].map(shuffle), indices=[];
  while(indices.length<town.buildings.length){
    for(const district of shuffle(districts)) if(district.length) indices.push(district.pop());
  }
  town.buildings=indices.map(i=>({...town.buildings[i],src:town.buildings[i].src??i}));
  festival.buildings=indices.map(i=>festival.buildings[i]);
}
