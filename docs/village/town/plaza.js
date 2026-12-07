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
    for(const off of [-.15,0,.15])box(x,z+off,.30,1.53,.125,.07,'#574437',true);
    for(const y of [.49,.68])box(x,back,y,1.51,.075,.12,'#533f33',true);
    for(const end of [-.70,.70])box(x+end,z,.47,.055,.43,.045,'#66523a');
    const lx=x-.98*side;
    box(lx,z,0,.34,.34,.10,'#4c433a',true);
    box(lx,z,.1,.12,.12,.48,'#564737');
    box(lx,z,.58,.30,.30,.05,'#70583f');
    box(lx,z,.63,.225,.225,.31,'#51483b');
    box(lx,z,.645,.234,.234,.275,'#cfa976',false,true);
    for(const dx of [-.126,.126])for(const dz of [-.126,.126])
      box(lx+dx,z+dz,.62,.025,.025,.35,'#594836');
    box(lx,z,.96,.38,.38,.18,'#54473d',true,false,true);
    box(lx,z,1.14,.045,.045,.055,'#685844');
  }
  return pieces;
}
// Coordinates and face materials are shared by the overhead and street cameras.
export function treeBed([cx,cz]){
  const floor=[], stones=[];
  const point=(radius,angle,height)=>[cx+radius*Math.cos(angle),height,cz+radius*Math.sin(angle)];
  const face=(points,color,snow=0)=>({points,color,snow});
  const count=30,step=2*Math.PI/count,inner=1.79,outer=2.05;
  const soilEdge=Array.from({length:count},(_,i)=>point(inner+.035,i*step,.10));
  floor.push(face(soilEdge,'#342a24',.55));
  const palette=['#52483e','#49423a','#574c41','#4c453b'];
  for(let i=0;i<count;i++){
    const a=i*step,b=a+step;
    const h=.24+.025*Math.sin(i*2.4);
    const rim=[[inner,a+.004],[outer,a+.004],[outer,b-.004],[inner,b-.004]];
    const top=rim.map(([r,t])=>point(r,t,h));
    const bottom=rim.map(([r,t])=>point(r,t,.004));
    const faces=[];
    for(let j=0;j<4;j++){
      const k=(j+1)%4;
      faces.push(face([bottom[j],bottom[k],top[k],top[j]],j===1?'#352f2b':'#403932'));
    }
    faces.push(face(top,palette[i%4],.38));
    const [x,,z]=point((inner+outer)/2,a+step/2,h);
    stones.push({x,z,faces});
  }
  // Low-contrast patches of earth and fallen needles stay fixed as the snow settles.
  for(let i=0;i<115;i++){
    const angle=i*2.39996, radius=1.72*Math.sqrt((i+.5)/115);
    const [x,y,z]=point(radius,angle,.105);
    const size=.025+.045*(.5+.5*Math.sin(i*13.1));
    floor.push(face([[x-size,y,z],[x,y,z-size*.5],[x+size,y,z+.014]],
      i%3?'#46372a':'#29231e',.55));
  }
  return {floor,stones};
}
export function drawBedFaces(ctx,faces,route,snow){
  for(const {points,color,snow:coverage} of faces){
    ctx.beginPath();
    points.forEach(([x,height,z],i)=>{
      const [px,py]=route.map([x,z]);
      if(i===0)ctx.moveTo(px,py-height*30);else ctx.lineTo(px,py-height*30);
    });
    ctx.closePath();ctx.fillStyle=color;ctx.fill();
    if(snow && coverage){
      ctx.fillStyle='rgba(173,165,151,'+snow*coverage+')';ctx.fill();
    }
  }
}
export function drawPlazaPiece(ctx,p,route,snow,lit){
  const up=30;
  function face(points,color){
    ctx.fillStyle=color;ctx.beginPath();ctx.moveTo(...points[0]);
    for(const p of points.slice(1))ctx.lineTo(...p);
    ctx.closePath();ctx.fill();
  }
  if(p.bulb && !lit)return;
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
    return;
  }
  const top=corners.map(([x,y])=>[x,y-p.h*up]);
  for(const [i,j] of [[0,1],[1,2]])face([corners[i],corners[j],top[j],top[i]],p.color);
  face(top,p.color);
  if(p.snow && snow){ctx.save();ctx.globalAlpha=.55*snow;face(top,'#aca698');ctx.restore();}
  if(p.bulb){ctx.save();ctx.shadowColor='#ffbc59';ctx.shadowBlur=3;face(top,'#fff1ca');ctx.restore();}
}
