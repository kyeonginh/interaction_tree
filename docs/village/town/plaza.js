// Street furniture stays outside the four light approaches.
export function plazaPieces(town){
  const pieces=[];
  function box(x,z,y,w,d,h,color,snow=false,bulb=false,sprig=false){
    pieces.push({x,z,y,w,d,h,color,snow,bulb,sprig});
  }
  for(const [cx,cz] of town.plazaPlanters){
    const side=Math.sign(cz),x=cx+1.21*side,z=cz*.89;
    const back=z+side*.23;
    // Open space under the seat, iron legs, and a slatted timber back.
    for(const end of [-.56,.56]){
      box(x+end,z,0,.09,.44,.31,'#484038');
      box(x+end,back,.26,.07,.07,.51,'#484038');
    }
    for(const off of [-.15,0,.15])box(x,z+off,.30,1.53,.125,.07,'#9b6748',true);
    for(const y of [.49,.68])box(x,back,y,1.51,.075,.12,'#945c41',true);
    for(const end of [-.70,.70])box(x+end,z,.47,.055,.43,.045,'#66523a');
    const lx=x-.98*side;
    box(lx,z,0,.34,.34,.10,'#766552',true);
    box(lx,z,.1,.12,.12,.48,'#564737');
    box(lx,z,.58,.30,.30,.05,'#70583f');
    box(lx,z,.63,.225,.225,.31,'#ae8961');
    box(lx,z,.645,.234,.234,.275,'#ffdc99',false,true);
    for(const dx of [-.126,.126])for(const dz of [-.126,.126])
      box(lx+dx,z+dz,.62,.025,.025,.35,'#594836');
    box(lx,z,.96,.38,.38,.18,'#54473d',true,false,true);
    box(lx,z,1.14,.045,.045,.055,'#c9a36c');
  }
  return pieces;
}
// Flush fan-shaped stones around the tree leave the plaza open on every side.
export function plazaPaving(center){
  const stones=[];
  for(const [inner,outer,count] of [[1.72,1.82,32],[1.84,2.05,36]]){
    for(let i=0;i<count;i++){
      const a=(i+.03)*2*Math.PI/count,b=(i+.97)*2*Math.PI/count;
      const points=[[inner,a],[outer,a],[outer,b],[inner,b]].map(([r,t])=>
        [center[0]+r*Math.cos(t),center[1]+r*Math.sin(t)]);
      stones.push({points,color:['#887663','#796c5e','#837260'][i%3]});
    }
  }
  return stones;
}
export function drawPaving(ctx,stones,route){
  for(const {points,color} of stones){
    ctx.beginPath();ctx.moveTo(...route.map(points[0]));
    for(let i=1;i<4;i++)ctx.lineTo(...route.map(points[i]));
    ctx.closePath();ctx.fillStyle=color;ctx.fill();
  }
}
export function drawPlaza(ctx,pieces,route,snow,lit){
  const up=30;
  function face(points,color){
    ctx.fillStyle=color;ctx.beginPath();ctx.moveTo(...points[0]);
    for(const p of points.slice(1))ctx.lineTo(...p);
    ctx.closePath();ctx.fill();
  }
  for(const p of pieces){
    if(p.bulb && !lit)continue;
    const corners=[[-1,-1],[1,-1],[1,1],[-1,1]].map(([a,b])=>{
      const [x,y]=route.map([p.x+a*p.w/2,p.z+b*p.d/2]);
      return [x,y-p.y*up];
    });
    if(p.sprig){
      const [x,y]=route.map([p.x,p.z]),tip=[x,y-(p.y+p.h)*up];
      for(const [i,j] of [[0,1],[1,2],[2,3],[3,0]])face([corners[i],corners[j],tip],p.color);
      if(snow){
        const cap=corners.map(q=>[tip[0]+(q[0]-tip[0])*.58,tip[1]+(q[1]-tip[1])*.58]);
        ctx.save();ctx.globalAlpha=.82*snow;face([cap[0],cap[1],tip],'#c6c3ae');face([cap[1],cap[2],tip],'#d5cebb');ctx.restore();
      }
      continue;
    }
    const top=corners.map(([x,y])=>[x,y-p.h*up]);
    for(const [i,j] of [[0,1],[1,2]])face([corners[i],corners[j],top[j],top[i]],p.color);
    face(top,p.color);
    if(p.snow && snow){ctx.save();ctx.globalAlpha=.80*snow;face(top,'#c7bfae');ctx.restore();}
    if(p.bulb){ctx.save();ctx.shadowColor='#ffbc59';ctx.shadowBlur=3;face(top,'#fff1ca');ctx.restore();}
  }
}
