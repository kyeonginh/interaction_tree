// Four moving points own their trails. Unvisited roads receive no finale overlay.
export function drawEndingPaths(ctx,route,shot){
  if(!shot.lines || shot.flight>=.3)return;
  ctx.save();ctx.lineCap='round';ctx.lineJoin='round';
  ctx.globalAlpha=shot.lines*(1-.72*shot.burst)*Math.max(0,1-shot.flight/.3);
  for(const path of route.paths){
    const progress=path.progress(shot.seconds*1000);
    if(!progress)continue;
    const distance=path.total*progress;
    ctx.beginPath();ctx.moveTo(...route.map(path.at(0)));
    for(const leg of path.legs){
      ctx.lineTo(...route.map(distance>=leg.end?leg.b:path.at(distance)));
      if(distance<=leg.end)break;
    }
    ctx.lineWidth=1.8;ctx.strokeStyle='#edba78';ctx.stroke();
    const [x,y]=route.map(path.at(distance));
    const halo=ctx.createRadialGradient(x,y,0,x,y,13);
    halo.addColorStop(0,'#fff6d7');halo.addColorStop(.18,'#fff0c6');halo.addColorStop(.40,'#ffcb7899');
    halo.addColorStop(1,'#ffb25b00');ctx.fillStyle=halo;ctx.fillRect(x-13,y-13,26,26);
  }
  ctx.restore();
}
