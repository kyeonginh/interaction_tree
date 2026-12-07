// Reveal the final snow exposure in stable patches. Ranks make equal donation
// intervals cover comparable areas, even where the final image has deep shade.
export function snowCoverMask(){
  const size=128, values=[];
  let seed=341;
  const layers=[4,8,16,32].map(n=>({n,noise:Array.from({length:n*n},()=>{
    seed=(Math.imul(1664525,seed)+1013904223)>>>0;
    return seed/4294967296;
  })}));
  function field(x,y,{n,noise}){
    const u=x*n/size,v=y*n/size,i=Math.floor(u),j=Math.floor(v),fx=u-i,fy=v-j;
    const sample=(dx,dy)=>noise[((j+dy)%n)*n+(i+dx)%n];
    return (sample(0,0)*(1-fx)+sample(1,0)*fx)*(1-fy)+(sample(0,1)*(1-fx)+sample(1,1)*fx)*fy;
  }
  for(let y=0;y<size;y++)for(let x=0;x<size;x++){
    values.push(layers.reduce((v,l,i)=>v+field(x,y,l)*[.43,.30,.21,.06][i],0));
  }
  const rank=new Float32Array(values.length);
  values.map((_,i)=>i).sort((a,b)=>values[a]-values[b]).forEach((i,r)=>rank[i]=(r+.5)/rank.length);
  const canvas=document.createElement('canvas');canvas.width=canvas.height=size;
  const ctx=canvas.getContext('2d'),stamp=ctx.createImageData(size,size);
  return depth=>{
    for(let i=0;i<rank.length;i++){
      const patch=Math.min(1,Math.max(0,(depth-rank[i])*4+depth));
      stamp.data[i*4+3]=Math.round(255*(.18*depth+.82*patch));
    }
    ctx.putImageData(stamp,0,0);
    return ctx.createPattern(canvas,'repeat');
  };
}
