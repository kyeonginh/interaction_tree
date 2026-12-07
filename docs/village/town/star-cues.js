// Optional treetop studies. All motion is seekable and shares the finale clock.
const unit=v=>Math.min(1,Math.max(0,v));
const ease=v=>1-(1-unit(v))**3;

function glint(ctx,x,y,width,height){
  ctx.beginPath();ctx.moveTo(x,y-height);
  ctx.quadraticCurveTo(x+width*.09,y-height*.09,x+width,y);
  ctx.quadraticCurveTo(x+width*.09,y+height*.09,x,y+height*.7);
  ctx.quadraticCurveTo(x-width*.09,y+height*.09,x-width,y);
  ctx.quadraticCurveTo(x-width*.09,y-height*.09,x,y-height);
  ctx.fillStyle='#fff3cf';ctx.fill();
}

function glow(ctx,x,y,rx,ry,strength){
  ctx.save();ctx.translate(x,y);ctx.scale(rx,ry);
  const g=ctx.createRadialGradient(0,0,0,0,0,1);
  g.addColorStop(0,'#ffe5a9');g.addColorStop(.24,'#ffc266aa');g.addColorStop(1,'#ffc88400');
  ctx.globalAlpha*=strength;ctx.fillStyle=g;ctx.fillRect(-1,-1,2,2);ctx.restore();
}

function beacon(ctx,t){
  // A soft shaft reaches up first; the sharp diffraction glint follows it.
  const rise=ease(t/.72),peak=Math.sin(Math.PI*unit(t/1.7));
  const h=8+rise*78;
  glow(ctx,0,-h*.38,11+9*peak,h*.74,.74);
  const shaft=ctx.createLinearGradient(0,0,0,-h);
  shaft.addColorStop(0,'#ffedba');shaft.addColorStop(.38,'#ffe0a18f');shaft.addColorStop(1,'#ffe7b400');
  ctx.fillStyle=shaft;ctx.beginPath();ctx.moveTo(-3,1);ctx.lineTo(-1,-h);
  ctx.lineTo(1,-h);ctx.lineTo(3,1);ctx.closePath();ctx.fill();
  glint(ctx,0,0,7+peak*21,10+rise*47);
  const pin=unit((t-.26)/.83);
  glint(ctx,0,-h*.9*pin,1+3*Math.sin(pin*Math.PI),2+5*Math.sin(pin*Math.PI));
}

function aureole(ctx,t){
  // Two unequal arcs open upwards from the base, leaving space around the star.
  const spread=ease(t/.96),sweep=ease(t/1.18);
  const rx=8+32*spread,ry=8+43*spread,cy=-7-21*spread;
  glow(ctx,0,cy,rx*1.35,ry*1.18,.40);
  for(const side of [-1,1]){
    ctx.beginPath();
    for(let i=0;i<=40;i++){
      const angle=sweep*Math.PI*(side<0?.98:.93)*i/40;
      const x=side*rx*Math.sin(angle),y=cy+ry*Math.cos(angle)*.84;
      if(i===0)ctx.moveTo(x,y);else ctx.lineTo(x,y);
    }
    ctx.strokeStyle='#ffc77a77';ctx.lineWidth=4.5;ctx.stroke();
    ctx.strokeStyle='#ffe6ad';ctx.lineWidth=1.25;ctx.stroke();
    const a=sweep*Math.PI*(side<0?.98:.93);
    glint(ctx,side*rx*Math.sin(a),cy+ry*.84*Math.cos(a),2.4,4.5);
  }
  glint(ctx,0,0,13,23);
}

function votives(ctx,t){
  // Candle-coloured points lift at different instants and gather above the crown.
  for(let i=0;i<22;i++){
    const age=(t-(i%7)*.075)/(1.02+(i%4)*.11);
    if(age<=0 || age>=1)continue;
    const a=i*2.39996,spread=12+22*((i*7%19)/19);
    const x=(Math.cos(a)*spread+6*Math.sin(age*Math.PI*1.4+a))*(1-age);
    const y=(6+12*Math.sin(a))*(1-age)-37*age;
    const gain=Math.sin(Math.PI*age)**.65;
    ctx.save();ctx.globalAlpha*=gain;glow(ctx,x,y,4.5,7,.72);
    glint(ctx,x,y,1+(i%3)*.38,2.2+(i%4)*.56);ctx.restore();
  }
  const lift=ease(t/1.65);
  glow(ctx,0,-lift*37,9,16,.62*lift);
  // A single long glint where the votives meet, ahead of the village-wide bloom.
  const peak=ease((t-.78)/.15)*(1-ease((t-1.06)/.46));
  glow(ctx,0,-lift*37,36,33,.72*peak);
  glint(ctx,0,-lift*37,1+9*lift+20*peak,3+14*lift+25*peak);
}

const cues=new Map([['beacon',beacon],['aureole',aureole],['votives',votives]]);
export function studyCue(name){return cues.get(name);}
export function studyStar(shot,paint){
  if(paint!==votives || shot.reduced || !shot.burst)return shot;
  const lift=37*ease((shot.seconds-15.7)/1.65)*(1-shot.flight)**2;
  return {...shot,starY:shot.starY-lift};
}
export function drawStudyCue(ctx,shot,paint){
  const t=shot.seconds-15.7;
  if(t<=0 || t>=1.80 || shot.reduced)return;
  ctx.save();ctx.translate(shot.starX,shot.starY);
  ctx.globalAlpha=ease(t/.16)*(1-ease((t-1.42)/.38));
  ctx.globalCompositeOperation='screen';
  paint(ctx,t);
  ctx.restore();
}
