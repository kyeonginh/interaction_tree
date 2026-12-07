import {residentCoat} from '../../docs/village/town/residents.js';

export function residentModel(original,id){
  const obj=original.clone(true),limbs=[];
  obj.traverse(mesh=>{
    if(!mesh.isMesh)return;
    const name=mesh.material.name;
    if(name===(id%2?'Resident / gold':'Resident / red')){
      mesh.material=mesh.material.clone();
      mesh.material.color.set(residentCoat(id));
    }
    if(/Resident \/ (blue|boot|sole)$/.test(name)){
      mesh.geometry=mesh.geometry.clone();
      const positions=mesh.geometry.attributes.position;
      limbs.push({positions,rest:positions.array.slice()});
    }
  });
  function stride(swing){
    obj.rotation.z=.03*swing;
    for(const {positions,rest} of limbs){
      for(let i=0;i<rest.length;i+=3){
        const weight=Math.max(0,.34-rest[i+1])*Math.sign(rest[i]);
        positions.array[i+2]=rest[i+2]+weight*.46*swing;
      }
      positions.needsUpdate=true;
    }
  }
  return {obj,stride};
}
