// Positions are fractions of tree height. Both cameras use the same ornaments.
export const tiers=Array.from({length:5},(_,i)=>({
  middle:.34+.132*i,height:.40-.018*i,radius:.29-.043*i
}));
export function branchRadius(y){
  return Math.max(0,...tiers.map(t=>{
    const level=(y-t.middle)/t.height+.5;
    return level>=0 && level<=1?t.radius*(1-level):0;
  }));
}
export const ornaments=[];
// A continuous string sags between branch tips. The lower, wider turns
// carry more bulbs, so the spacing along the wire stays roughly even.
export const bulbs=[];
for(let turn=0;turn<9;turn++){
  const count=35-3*turn;
  for(let i=0;i<count;i++){
    const lap=turn+i/count;
    const angle=lap*Math.PI*2-.70+.043*Math.sin(i*2.4+turn);
    const y=.161+.085*lap+.012*Math.sin(angle*3.1)+.003*Math.sin(i*4.1);
    const r=branchRadius(y)+.013+.006*Math.cos(i*1.7);
    bulbs.push({x:r*Math.cos(angle),y,z:r*Math.sin(angle)});
  }
}

// These are the same installed lamps in the map, street and plaza views.
export function donationBulbs(gifts){
  return gifts<=0?0:Math.round(4+(bulbs.length-4)*Math.min(1,(gifts-1)/149));
}
export function bulbBoost(index,count,strand){
  if(index>=count || !count)return 0;
  const t=Math.min(1,Math.max(0,(strand*(count+4)-index)/5));
  return t*t*(3-2*t);
}

// A velvet bow anchors some sprigs. Nearby baubles sit at different depths
// and hang at unequal heights, with open needles between clusters.
const clusters=[
  [.18,-.36,1.16,true],[.21,1.47,.98,false],[.25,3.32,1.24,true],[.30,4.66,.87,false],
  [.37,.54,1.08,false],[.40,2.76,.96,true],[.45,4.97,1.05,true],
  [.51,-.61,.91,false],[.56,1.66,1.04,true],[.60,3.84,.91,false],
  [.66,.21,.89,true],[.71,2.65,.78,false],[.75,4.81,.82,true],[.84,1.25,.69,false]
];
const colors=['#ba3c40','#d3a355','#e0c8a1','#90333f'];
function ornament(y,angle,scale,bow,color,tilt,depth){
  const r=branchRadius(y)+depth;
  ornaments.push({x:r*Math.cos(angle),y,z:r*Math.sin(angle),angle,scale,bow,color,tilt});
}
clusters.forEach(([y,a,size,bow],i)=>{
  ornament(y,a,size,bow,bow?'#b73540':colors[i%4],Math.sin(i*2.1)*.36,.012);
  ornament(y-.032,a+.23,size*(i%2?.63:.76),false,colors[(i+1)%4],0,.006);
  if(i%3===0)ornament(y+.015,a-.31,size*.53,false,colors[(i+2)%4],0,.003);
});
