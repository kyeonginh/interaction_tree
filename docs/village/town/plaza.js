// Low evergreen troughs flanking the plaza. Both views draw the same set of pieces.
export function plazaPieces(town){
  const pieces=[];
  function box(x,z,y,w,d,h,color,snow=false,bulb=false,sprig=false){
    pieces.push({x,z,y,w,d,h,color,snow,bulb,sprig});
  }
  for(const [x,z] of town.plazaPlanters){
    box(x,z,0,1.05,.36,.16,'#66493c');
    box(x,z,.16,1.08,.39,.045,'#9d7f62',true);
    for(let j=-2;j<=2;j++){
      const height=.12+.09*(1-Math.abs(j)/2);
      box(x+j*.173,z,.202,.22,.28,height+.065,j%2?'#43634e':'#324f41',true,false,true);
      box(x+j*.173,z-.147,.225,.028,.028,.030,'#ffe0a2',false,true);
      box(x+j*.173,z+.147,.225,.028,.028,.030,'#ffe0a2',false,true);
    }
    // Cranberry ribbon and a single parcel at each end of the approach.
    box(x,z,.34,.075,.30,.075,'#9d3743');
    box(x+.68,z,0,.23,.23,.20,'#98434b',true);
    box(x+.68,z,.198,.046,.236,.012,'#cfaa74');
  }
  return pieces;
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
