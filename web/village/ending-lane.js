// Ground-level view of the same road geometry and event snapshot as the map.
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
export async function createLane(town,route,streets,planters,maskAtDepth) {
  const {world}=route;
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
  const [tx,tz]=world(town.tree);
  const treeLights=fir(tx,tz,3.9,true);
  for(let i=0;i<45;i++) fir(11+(i%4)*1.5, -19+i*.89,1.4+(i*7%13)*.11);
  const snowMap=texture(128,()=>{});
  snowMap.wrapS=snowMap.wrapT=T.RepeatWrapping;
  const tint=new T.Color(0xc7c0b3);
  function snowSurface(material,amount){
    material.onBeforeCompile=shader=>{
      shader.uniforms.snowMap={value:snowMap};
      shader.uniforms.snowTint={value:tint};
      shader.vertexShader='varying vec2 vSnowGround;\n'+shader.vertexShader.replace('#include <worldpos_vertex>',
        '#include <worldpos_vertex>\nvSnowGround=(modelMatrix*vec4(transformed,1.)).xz*.72;');
      shader.fragmentShader='varying vec2 vSnowGround; uniform sampler2D snowMap; uniform vec3 snowTint;\n'+
        shader.fragmentShader.replace('#include <color_fragment>',
          '#include <color_fragment>\ndiffuseColor.rgb=mix(diffuseColor.rgb,snowTint,texture2D(snowMap,vSnowGround).a*'+amount.toFixed(2)+');');
    };
    material.customProgramCacheKey=()=>String(amount);
  }
  const plazaBulbs=[],sprig=new T.ConeGeometry(.66,1,5);
  for(const piece of planters){
    const material=piece.bulb?glow(piece.color):mat(piece.color);
    if(piece.snow)snowSurface(material,.72);
    const item=mesh(scene,piece.sprig?sprig:cube,material,piece.x,piece.y+piece.h/2,piece.z);
    item.scale.set(piece.w,piece.h,piece.d);
    if(piece.bulb)plazaBulbs.push(item);
  }
  const yard=mat(0x766458);
  snowSurface(yard,.83);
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
    const [x,z]=world(a),[ex,ez]=world(b);
    if(Math.min(x,ex)>12 || Math.max(x,ex)<route.at(0)[0]-2 || Math.min(Math.abs(z),Math.abs(ez))>9) continue;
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
    const [x,z]=world(l.base);
    if(x<route.at(0)[0]-2||x>9||Math.abs(z)>7)continue;
    const pole=mesh(scene,cube,lampMetal,x,.29,z);pole.scale.set(.021,.58,.021);
    const glass=mesh(scene,new T.CylinderGeometry(.037,.027,.073,6),mat(0xe2b27a),x,.61,z);
    mesh(scene,new T.ConeGeometry(.058,.047,6),lampMetal,x,.667,z);
    const aura=new T.Sprite(glowSprite);aura.position.set(x,.61,z);aura.scale.setScalar(.36);scene.add(aura);
    const pool=mesh(scene,new T.PlaneGeometry(1.15,1.15),poolMat,x,.008,z);
    pool.rotation.x=-Math.PI/2;lamps.push({aura,pool,glass,step:l.step??1});
  }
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
  const buildings=[];
  const jobs=[];
  for(const [index,b] of town.buildings.entries()){
    const [x,z,dx,dz]=b.frontage??[...world(b.p),0,1];
    if(x<route.at(0)[0]-2 || x>7 || Math.abs(z)>9) continue;
    jobs.push(model('../assets/venues/models/'+b.venue+'.glb').then(original=>{
      const obj=original.clone(true), finishes=[], [roof,wall]=colorways[b.colorway]??colorways.coral;
      obj.traverse(child=>{
        if(!child.isMesh)return;
        const m=child.material=child.material.clone();
        if(m.name==='roof')m.color.setHex(roof);
        if(m.name==='wall')m.color.setHex(wall);
        if(m.name==='ground'||m.name==='roof')snowSurface(m,m.name==='roof'?.78:.6);
        if(['glass','petals','goldglass','berryglass','ivoryglass'].includes(m.name))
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
  // Sample the shared centreline once. A moving head leaves a softer trail behind.
  const steps=Math.ceil(route.total/.055), ribbon=[], faces=[];
  for(let i=0;i<=steps;i++){
    const d=route.total*i/steps, [x,z]=route.at(d);
    const a=route.at(d-.03), b=route.at(d+.03), norm=Math.hypot(b[0]-a[0],b[1]-a[1]);
    const dx=(b[1]-a[1])*.008/norm, dz=(a[0]-b[0])*.008/norm;
    ribbon.push(x-dx,.014,z-dz,x+dx,.014,z+dz);
    if(i)faces.push(2*i-2,2*i-1,2*i,2*i,2*i-1,2*i+1);
  }
  const geometry=new T.BufferGeometry();
  geometry.setAttribute('position',new T.Float32BufferAttribute(ribbon,3));geometry.setIndex(faces);
  const trail=glow(0xe0a86d);trail.side=T.DoubleSide;
  mesh(scene,geometry,trail,0,0,0);
  const tip=new T.Sprite(glowSprite);tip.scale.setScalar(.20);scene.add(tip);
  const pool=groundPatch(scene,0,0,.52,.52,poolMat);

  // Cache ground coordinates; the projection and the ground camera share the network clock.
  const local=new Map(streets.branches.map(b=>[b,[world(b.start),world(b.end)]]));
  function luminousLines(color){
    const geometry=new T.BufferGeometry();
    const budget=streets.branches.reduce((n,b)=>n+2+Math.ceil((b.hi-b.lo)/120),0);
    const positions=new T.Float32BufferAttribute(budget*6,3).setUsage(T.DynamicDrawUsage);
    geometry.setAttribute('position',positions);
    const obj=new T.LineSegments(geometry,new T.LineBasicMaterial({color,transparent:true}));
    obj.frustumCulled=false;scene.add(obj);
    return {positions,obj,used:0};
  }
  const litRoads=luminousLines(0xf2bc7e),brightRoads=luminousLines(0xffedb6);
  function updateRoads(shot){
    litRoads.used=brightRoads.used=0;
    streets.spans(shot,(branch,a,b,bright)=>{
      const [[x,z],[ex,ez]]=local.get(branch), layer=bright?brightRoads:litRoads;
      layer.positions.setXYZ(layer.used++,mix(x,ex,a),.018,mix(z,ez,a));
      layer.positions.setXYZ(layer.used++,mix(x,ex,b),.018,mix(z,ez,b));
    });
    for(const l of [litRoads,brightRoads]){
      l.obj.geometry.setDrawRange(0,l.used);l.obj.material.opacity=(l===litRoads?.58:1)*shot.lines;
      l.positions.needsUpdate=true;
    }
  }
  // Each flake has a fixed world-space seed; pausing or seeking re-creates the same snowfall.
  const seeds=Array.from({length:1100},(_,i)=>{
    const frac=x=>x-Math.floor(x);
    return [mix(route.at(0)[0]-2,4,frac(i*.61803399)),frac(i*.75487766)*2.7,
            mix(-3,6,frac(i*.41421356)),.18+.21*frac(i*.32471796)];
  });
  const snowGeo=new T.BufferGeometry(), positions=new T.Float32BufferAttribute(seeds.length*3,3);
  snowGeo.setAttribute('position',positions);
  const flakeMap=texture(32,(c,n)=>{
    const gradient=c.createRadialGradient(n/2,n/2,0,n/2,n/2,n/2);
    gradient.addColorStop(0,'#fffaf0');gradient.addColorStop(.5,'#fffaf0dc');gradient.addColorStop(1,'#fffaf000');
    c.fillStyle=gradient;c.fillRect(0,0,n,n);
  });
  const snow=new T.Points(snowGeo,new T.PointsMaterial({size:.021,map:flakeMap,opacity:.86,transparent:true,depthWrite:false}));
  snow.frustumCulled=false;scene.add(snow);
  let lastDepth=-1;
  let signature='';
  function draw(shot,state){
    const key=[state.guests,state.sales,state.gifts].join('/');
    if(signature!==key){
      signature=key;
      const snow=Math.min(1,state.gifts/150);
      if(snow!==lastDepth){
        const c=snowMap.image.getContext('2d');c.clearRect(0,0,128,128);
        c.fillStyle=maskAtDepth(snow);c.fillRect(0,0,128,128);snowMap.needsUpdate=true;lastDepth=snow;
      }
      for(const {obj,lights,index,step,finishes} of buildings){
        obj.visible=index<state.guests;
        const lit=state.sales>=step;lights.visible=lit && obj.visible;
        for(const {m,name,base} of finishes){
          m.color.copy(base);m.emissive.setHex(0);
          if(lit)m.emissive.setHex(name==='glass'?0xffda9c:0xc28a56);
        }
      }
      for(const l of lamps){
        l.aura.visible=l.pool.visible=state.sales>=l.step;
        l.glass.material.emissive.setHex(l.aura.visible?0xffd494:0);
      }
      treeLights.children.forEach((b,i)=>b.visible=i<95*snow);

    }
    for(const bulb of plazaBulbs)bulb.visible=state.sales>0 || shot.lines>0;
    updateRoads(shot);
    const d=route.total*shot.thread;
    geometry.setDrawRange(0,Math.floor(steps*shot.thread)*6);
    const [x,z]=route.at(d);
    tip.visible=pool.visible=shot.thread>.001;
    tip.position.set(x,.028,z);pool.position.set(x,.012,z);

    // Eye and target both move by arc length along the pavement. Looking a little
    // ahead steers into each junction without orbiting buildings or cutting a corner.
    const eyeDistance=shot.reduced?route.total*.50:d-1.55;
    const eye=route.at(eyeDistance), target=route.at(shot.reduced?eyeDistance+2:d+.55);
    camera.position.set(eye[0],.52,eye[1]);
    camera.lookAt(target[0],.20,target[1]);
    const flakes=shot.reduced?0:Math.round(seeds.length*(.30+.70*Math.min(1,state.gifts/150)));
    snowGeo.setDrawRange(0,flakes);
    for(let i=0;i<flakes;i++){
      const [sx,sy,sz,velocity]=seeds[i],t=shot.seconds;
      const drop=sy-velocity*t;
      positions.setXYZ(i,sx+.095*Math.sin(t*.68+i),drop-2.7*Math.floor(drop/2.7),sz+.065*Math.sin(t*.41+i));
    }
    positions.needsUpdate=true;
    renderer.render(scene,camera);

  }
  await Promise.all(jobs);
  return {draw,canvas:renderer.domElement};
}
