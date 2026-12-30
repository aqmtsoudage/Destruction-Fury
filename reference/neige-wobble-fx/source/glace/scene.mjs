import * as T from 'three';
import {shore,stylize} from './shore.mjs';
import {createSky} from './sky.mjs';
import {genUniforms,setUniform,groups,settings,defaults} from './settings.mjs';
import {pond} from './pond.mjs';
import {ballRadius,randomFrom,sunAt} from './shared.mjs';

const skySettings=groups.find(group=>group.name==='Sky').settings.map(([key])=>key);

// The ball, light, sky, shore and water, and the settings that shape them.
export async function createScene(renderer,solver){
  renderer.toneMapping=T.ACESFilmicToneMapping;renderer.toneMappingExposure=1.03;
  renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFShadowMap;
  renderer.shadowMap.autoUpdate=false;
  const scene=new T.Scene(),tune=genUniforms(),sky=createSky(tune);
  const ball=ballMesh(tune);
  ball.position.set(.385*Math.sin(.37),.68645,0);ball.rotation.set(.16,.43,-.28,'ZXY');
  const sunlight=new T.DirectionalLight(0xffeac7,6.26),hemisphere=new T.HemisphereLight();
  sunlight.position.set(...sunAt).multiplyScalar(2);sunlight.castShadow=true;
  const cam=sunlight.shadow.camera;Object.assign(cam,{left:-7,right:7,top:7,bottom:-7,near:.1,far:38});cam.updateProjectionMatrix();
  const {shadow}=sunlight;shadow.mapSize.set(3072,3072);shadow.bias=-.00012;shadow.normalBias=.006;shadow.radius=3.67;
  scene.add(ball,sky.dome,sunlight,hemisphere);scene.fog=new T.FogExp2(0,.03);
  const water=pond(scene,ball,sky.panorama,renderer,solver,tune);
  const land=await shore(scene,tune);
  scene.environment=sky.panorama;

  // Settings reach the shaders directly. A few also move something in the scene.
  function apply(values,keys){
    const changed=(...names)=>names.some(name=>keys.includes(name));
    for(const key of keys)setUniform(tune[key],values[key]);
    if(changed('reeds'))land.reeds.group.visible=values.reeds>0;
    if(changed(...skySettings)){
      sky.update(renderer);
      scene.fog.color.copy(tune.skyHorizon.value);
      sunlight.color.copy(tune.sunTint.value);sunlight.intensity=6.26*values.sunStrength;
      hemisphere.color.copy(tune.skyTop.value).lerp(tune.skyHorizon.value,.5);
      hemisphere.groundColor.copy(tune.skyHorizon.value).multiplyScalar(.45);
    }
    if(changed('ambient')){
      hemisphere.intensity=.81*values.ambient;
      scene.environmentIntensity=.6*values.ambient;
    }
    if(changed('stones')){
      land.stones.position.y=1.9*(values.stones-1);
      renderer.shadowMap.needsUpdate=true;
    }
    if(changed('rippleStrength','swellHeight'))water.setWaves();
  }
  function step(x,z,dt){
    water.step(x,z,dt);
    land.reeds.step(dt);
  }
  const everything=settings.map(([key])=>key);
  // Draw once with the optional parts on, so a look never waits for its shaders.
  apply({...defaults,reeds:1,motes:1,halo:1},everything);
  renderer.shadowMap.needsUpdate=true;
  const view=new T.PerspectiveCamera(60,1,.045,80);view.position.set(0,1.2,3);view.lookAt(0,0,0);
  water.resize(8,8);water.render(renderer,view);
  apply(defaults,everything);
  return {ball,pond:water,apply,step};
}

function ballMesh(tune){
  const geo=new T.SphereGeometry(ballRadius,112,80);
  const paint=new T.MeshPhysicalMaterial({color:0xffffff,roughness:.267,clearcoat:1,clearcoatRoughness:.108,metalness:0,envMapIntensity:1.25});
  const canvas=document.createElement('canvas');canvas.width=2048;canvas.height=1024;
  const g=canvas.getContext('2d');
  g.fillStyle='#f34b10';g.fillRect(0,0,2048,1024);
  for(let i=0;i<8;i++){
    g.fillStyle='rgba(87,24,4,.41)';g.fillRect(256*i,0,2,1024);
    g.fillStyle='rgba(255,233,169,.3)';g.fillRect(256*i+2,0,2,1024);
  }
  g.fillStyle='#fff1d0';g.fillRect(0,389,2048,145);
  g.fillStyle='#12434a';for(const y of [400,518])g.fillRect(0,y,2048,5);
  g.fillStyle='#edc273';g.fillRect(0,0,2048,19);g.fillStyle='#302c23';g.fillRect(0,0,2048,8);
  const color=new T.CanvasTexture(canvas);color.colorSpace=T.SRGBColorSpace;color.anisotropy=8;
  paint.map=color;
  const n=document.createElement('canvas');n.width=2048;n.height=1024;
  const b=n.getContext('2d');b.fillStyle='#666';b.fillRect(0,0,2048,1024);
  for(let i=0;i<8;i++){
    b.fillStyle='#454545';b.fillRect(256*i,0,3,389);b.fillRect(256*i,535,3,489);
  }
  const rand=randomFrom(96);
  for(let i=0;i<900;i++){
    const x=rand()*n.width,y=rand()*709,r=1+6*rand()**3;
    const v=b.createRadialGradient(x,y,0,x,y,r);v.addColorStop(0,'#fff');v.addColorStop(.57,'#ddd');v.addColorStop(1,'#656565');
    b.fillStyle=v;b.beginPath();b.ellipse(x,y,r,r*1.16,0,0,6.29);b.fill();
  }
  paint.bumpMap=new T.CanvasTexture(n);paint.bumpScale=.038;
  stylize(paint,tune);
  const mesh=new T.Mesh(geo,paint);mesh.receiveShadow=true;mesh.name='Wet vinyl float';return mesh;
}
