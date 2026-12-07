// A single ground-level take along the actual west approach to the plaza.
import * as T from 'three';
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';

const mat = color => new T.MeshStandardMaterial({color,roughness:1,flatShading:true});
const glow = color => new T.MeshBasicMaterial({color});
const mix = (a,b,t) => a+(b-a)*t;
const colorways = {fir:[0x215649,0xb5c8ad],peach:[0xcf8f72,0xb67968],coral:[0xa13243,0xe1baa3]};

function mesh(group, geometry, material, x,y,z) {
  const obj=new T.Mesh(geometry,material);
  obj.position.set(x,y,z);group.add(obj);
  return obj;
}
function texture(size,paint) {
  const sheet=document.createElement('canvas');sheet.width=sheet.height=size;
  paint(sheet.getContext('2d'),size);
  const map=new T.CanvasTexture(sheet);map.colorSpace=T.SRGBColorSpace;return map;
}
function worldPoint(p,town) {
  const [o,ex]=town.roads.map(r=>r.p);
  const x=(p[0]-o[0])/(ex[0]-o[0]), z=(p[1]-o[1])/(ex[1]-o[1]);
  return [(x+z)/2,(x-z)/2];
}
export async function createLane(town) {
  const renderer=new T.WebGLRenderer({alpha:false,antialias:true,powerPreference:'low-power'});
  renderer.setSize(1024,576,false);
  renderer.domElement.id='street-camera';renderer.domElement.setAttribute('aria-hidden','true');
  renderer.domElement.style.removeProperty('display');renderer.domElement.hidden=true;
  const scene=new T.Scene(), camera=new T.PerspectiveCamera(51,16/9,.035,42);
  scene.background=new T.Color(0x322b30); scene.fog=new T.FogExp2(0x322b30,.069);
  scene.add(new T.HemisphereLight(0xffe6c9,0x665350,.80));
  const moon=new T.DirectionalLight(0xffdbb4,1.20);moon.position.set(-4,8,-4);scene.add(moon);
  const pine=mat(0x254238), pineTip=mat(0x395347),wood=mat(0x463630);
  const cone=new T.ConeGeometry(1,1,11),cube=new T.BoxGeometry(1,1,1);
  function fir(x,z,h,decorated=false){
    const trunk=mesh(scene,cube,wood,x,h*.12,z);trunk.scale.set(h*.054,h*.24,h*.054);
    for(let i=0;i<5;i++){
      const crown=mesh(scene,cone,i%2?pineTip:pine,x,h*(.35+.135*i),z);
      crown.scale.set(h*(.28-.045*i),h*(.50-.039*i),h*(.28-.045*i));
      crown.rotation.y=i*.57;
    }
    if(decorated) {
      const lights=new T.Group();scene.add(lights);
      const bulb=new T.IcosahedronGeometry(.023,1),gold=glow(0xffce80);
      for(let i=0;i<95;i++){
        const t=i/95,a=28*t,r=h*(.25*(1-t)+.015);
        mesh(lights,bulb,gold,x+r*Math.cos(a),h*(.21+t*.73),z+r*Math.sin(a));
      }
      return lights;
    }
  }
  const [tx,tz]=worldPoint(town.tree,town);
  const treeLights=fir(tx,tz,3.9,true);
  for(let i=0;i<45;i++) fir(11+(i%4)*1.5, -19+i*.89,1.4+(i*7%13)*.11);
  const yard=mat(0x766458);
  const base=mesh(scene,new T.PlaneGeometry(85,85),yard,0,-.013,0);base.rotation.x=-Math.PI/2;
  const paving=texture(256,(c,n)=>{
    c.fillStyle='#564943';c.fillRect(0,0,n,n);
    const colors=['#77685b','#7b6c60','#827266','#71665d','#817166'];
    for(let row=0;row<16;row++)for(let i=-1;i<8;i++){
      c.fillStyle=colors[Math.abs((i*17+row*13+i*row)%5)];
      c.fillRect(i*32+(row%2)*16, row*16+1,31,15);
    }
  });
  paving.wrapS=paving.wrapT=T.RepeatWrapping;paving.repeat.set(1.4,1.4);paving.anisotropy=4;
  const paver=new T.MeshStandardMaterial({map:paving,roughness:1});
  for(const [a,b] of town.endingRoads){
    const [x,z]=worldPoint(a,town),[ex,ez]=worldPoint(b,town);
    if(Math.min(x,ex)>12 || Math.max(x,ex)<-12 || Math.min(Math.abs(z),Math.abs(ez))>9) continue;
    const length=Math.hypot(ex-x,ez-z);
    const polygon=new T.PlaneGeometry(length+.02,.76);
    const uv=polygon.attributes.uv;
    for(let i=0;i<uv.count;i++)uv.setX(i,uv.getX(i)*length/.76);
    const street=mesh(scene,polygon,paver,(x+ex)/2,.001,(z+ez)/2);
    street.rotation.order='YXZ';street.rotation.x=-Math.PI/2;street.rotation.y=-Math.atan2(ez-z,ex-x);
  }
  const halo=texture(64,(c,n)=>{
    const g=c.createRadialGradient(n/2,n/2,0,n/2,n/2,n/2);
    g.addColorStop(0,'#ffefc9');g.addColorStop(.12,'#ffce82ad');g.addColorStop(.45,'#ffae492b');g.addColorStop(1,'#ffad4200');
    c.fillStyle=g;c.fillRect(0,0,n,n);
  });
  const glowSprite=new T.SpriteMaterial({map:halo,transparent:true,depthWrite:false,blending:T.AdditiveBlending});
  const poolMat=new T.MeshBasicMaterial({map:halo,transparent:true,opacity:.50,depthWrite:false,blending:T.AdditiveBlending});
  const lampMetal=mat(0x3b3730), lamps=[];
  for(const l of town.lamps){
    const [x,z]=worldPoint(l.base,town);
    if(x<-10||x>9||Math.abs(z)>7)continue;
    const pole=mesh(scene,cube,lampMetal,x,.29,z);pole.scale.set(.021,.58,.021);
    const glass=mesh(scene,new T.CylinderGeometry(.037,.027,.073,6),mat(0xe2b27a),x,.61,z);
    mesh(scene,new T.ConeGeometry(.058,.047,6),lampMetal,x,.667,z);
    const aura=new T.Sprite(glowSprite);aura.position.set(x,.61,z);aura.scale.setScalar(.36);scene.add(aura);
    const pool=mesh(scene,new T.PlaneGeometry(1.15,1.15),poolMat,x,.008,z);
    pool.rotation.x=-Math.PI/2;lamps.push({aura,pool,glass,step:l.step??1});
  }
  // Small pools of window light and contact shadows keep figures on the paving.
  const shadeMap=texture(64,(c,n)=>{
    const g=c.createRadialGradient(n/2,n/2,0,n/2,n/2,n/2);
    g.addColorStop(0,'#181015de');g.addColorStop(.45,'#21151aac');g.addColorStop(1,'#21151a00');
    c.fillStyle=g;c.fillRect(0,0,n,n);
  });
  const shadow=new T.MeshBasicMaterial({map:shadeMap,transparent:true,depthWrite:false});
  const patch=new T.PlaneGeometry(1,1);
  function groundPatch(parent,x,z,w,d,material){
    const tile=mesh(parent,patch,material,x,.014,z);
    tile.rotation.x=-Math.PI/2;tile.scale.set(w,d,1);return tile;
  }
  const loader=new GLTFLoader(), cache=new Map();
  function model(url){
    if(!cache.has(url))cache.set(url,loader.loadAsync(url).then(g=>g.scene));
    return cache.get(url);
  }
  const buildings=[], people=[];
  const jobs=[];
  for(const [index,b] of town.buildings.entries()){
    const [x,z,dx,dz]=b.frontage??[...worldPoint(b.p,town),0,1];
    if(x<-10 || x>7 || Math.abs(z)>5) continue;
    jobs.push(model('../assets/venues/models/'+b.venue+'.glb').then(original=>{
      const obj=original.clone(true), finishes=[], [roof,wall]=colorways[b.colorway]??colorways.coral;
      obj.traverse(child=>{
        if(!child.isMesh)return;
        const m=child.material=child.material.clone();
        if(m.name==='roof')m.color.setHex(roof);
        if(m.name==='wall')m.color.setHex(wall);
        if(['roof','ground','glass','petals','goldglass','berryglass','ivoryglass'].includes(m.name))
          finishes.push({m,name:m.name,base:m.color.clone()});
      });
      obj.rotation.y=Math.atan2(dx,dz);obj.scale.setScalar(b.scale??1);
      obj.position.set(x,.012,z);scene.add(obj);
      const lights=new T.Group();scene.add(lights);
      groundPatch(lights,x+dx*.54,z+dz*.54,dx?1.05:.85,dz?1.05:.85,poolMat);
      if(!b.venue.includes('garden')) {
        const eaves=new T.Box3().setFromObject(obj), h=Math.min(.62,(eaves.max.y-.015)*.76);
        for(let i=0;i<7;i++){
          const offset=(i-3)*.071, bulb=new T.Sprite(glowSprite);
          bulb.position.set(x+dx*.42+dz*offset,h,z+dz*.42-dx*offset);
          bulb.scale.setScalar(.049);lights.add(bulb);
        }
      }
      buildings.push({obj,lights,index,step:b.lightStep??1,finishes});
    }));
  }
  for(const [file,x,z,yaw] of [['duffle',-6.45,-.32,-1.2],['longpuffer',-5.15,.32,2.2]]){
    jobs.push(model('lane/'+file+'.glb').then(original=>{
      const obj=original.clone(true);obj.scale.setScalar(.33);obj.rotation.y=yaw;
      obj.position.set(x,.015,z);scene.add(obj);
      const contact=groundPatch(scene,x,z,.23,.17,shadow);
      people.push({obj,contact});
    }));
  }
  const line=mesh(scene,cube,glow(0xf8cc85),0,.012,0);
  const tip=new T.Sprite(glowSprite);tip.scale.setScalar(.16);scene.add(tip);
  const snowColor=new T.Color(0xc7c0b3);
  let signature='';
  function draw(shot,state){
    const key=[state.guests,state.sales,state.gifts].join('/');
    if(signature!==key){
      signature=key;
      const snow=Math.min(1,state.gifts/150);
      yard.color.setHex(0x766458).lerp(snowColor,snow*.83);
      for(const {obj,lights,index,step,finishes} of buildings){
        obj.visible=index<state.guests;
        const lit=state.sales>=step;lights.visible=lit && obj.visible;
        for(const {m,name,base} of finishes){
          m.color.copy(base);m.emissive.setHex(0);
          if(name==='roof'||name==='ground')m.color.lerp(snowColor,snow*(name==='roof'?.78:.6));
          else if(lit)m.emissive.setHex(name==='glass'?0xffda9c:0xc28a56);
        }
      }
      for(const l of lamps){
        l.aura.visible=l.pool.visible=state.sales>=l.step;
        l.glass.material.emissive.setHex(l.aura.visible?0xffd494:0);
      }
      treeLights.children.forEach((b,i)=>b.visible=i<95*snow);
      for(const {obj,contact} of people) obj.visible=contact.visible=state.sales>=50;
    }
    const progress=shot.reduced?.48:shot.laneTravel;
    const eye=mix(-8.35,-7.04,progress);
    camera.position.set(eye,.43,.09);camera.lookAt(eye+4.6,.76,-.10);
    const start=-7.45,end=mix(start,.2,shot.thread);
    line.visible=tip.visible=shot.thread>.0001;
    line.position.x=(start+end)/2;line.scale.set(Math.max(.001,end-start),.004,.012);
    tip.position.set(end,.025,0);
    renderer.render(scene,camera);

  }
  await Promise.all(jobs);
  return {draw,canvas:renderer.domElement};
}
