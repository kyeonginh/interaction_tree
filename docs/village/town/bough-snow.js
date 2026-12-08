// Little banks follow the slope of individual spruce boughs in both cameras.
// Coordinates are in tree heights; each bank leaves green tips and gaps beside it.
import {tiers} from './tree-trimmings.js';

export const snowBanks=[];
for(const [level,{middle,height,radius}] of tiers.entries()){
  const sectors=13-level;
  for(let i=0;i<sectors;i++){
    const seed=(i*17+level*23)%37;
    if(seed%7===0)continue;
    const angle=2*Math.PI*(i+.48)/sectors-level*.57;
    const along=.76+.035*Math.sin(seed*1.7);
    const spread=.19+.055*Math.cos(seed*.8);
    const width=(.19+.085*Math.sin(seed*2.1)**2)*13/sectors;
    const point=(r,t,lift)=>[
      radius*(r*Math.cos(angle)-t*Math.sin(angle)),
      middle+height*(-.26-.43*(r-.53)+lift),
      radius*(r*Math.sin(angle)+t*Math.cos(angle))
    ];
    const center=point(along,0,.076), vertices=[], shades=[];
    const rim=[], shoulder=[];
    for(let k=0;k<10;k++){
      const a=k*Math.PI/5,lip=.88+.12*Math.sin(3*a+seed);
      const dt=width*Math.sin(a)*lip, dr=spread*Math.cos(a)*lip-.08*(dt/width)**2;
      rim.push(point(along+dr,dt,.021));
      shoulder.push(point(along+dr*.76,dt*.79,.069+.011*Math.cos(a)));
    }
    function face(a,b,c,tone){vertices.push(a,b,c);shades.push(tone);}
    for(let k=0;k<10;k++){
      const j=(k+1)%10,light=(1+Math.cos(k*Math.PI/5+angle))*.5;
      face(center,shoulder[k],shoulder[j],.80+.17*light);
      face(shoulder[k],rim[k],rim[j],.43+.22*light);
      face(shoulder[k],rim[j],shoulder[j],.57+.19*light);
    }
    snowBanks.push({center,vertices,shades,delay:seed/37*.55});
  }
}
export function bankSize(depth,delay){
  return Math.sqrt(Math.max(0,Math.min(1,(depth-delay)/(1-delay))));
}
