import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from './vendor/meshopt_decoder.mjs';
import {declarations} from './settings.mjs';
import {randomFrom} from './shared.mjs';

const pi=Math.PI,turn=2*pi,s=Math.sin,c=Math.cos;
const shoreRadius=a=>3.58+.21*s(3*a+1.3)+.29*s(4*a)+.105*c(7*a)+.09*s(11*a);

// The same pool as in the realistic-water lab. The wave simulation reads its depth from here.
export function ground(x,z){
  const r=Math.hypot(x,z),a=Math.atan2(x,-z),d=r-shoreRadius(a);
  const noise=.041*c(x*1.76+z*4.27)+.021*s(x*5.7-z*3.8)+.017*s(x*17.55+z*6.1)*c(x*7.65-z*11.3);
  const shelf=.115*Math.sin(x*1.57+.5)*Math.cos(z*1.86)+.05*s(x*1.26-z*2.9);
  if(d<0)return -.035+Math.tanh(d*.51)*.64+noise+shelf*Math.min(1,-d);
  return -.035+d*.158+.45*Math.tanh(d)+noise+Math.min(1,d*.57)*(.27*s(x*.82-z*.61)+.153*s(z*1.2+x*.38)+.5*s(a*3.3+2.)*s(a*3.3+2.));
}
// The realistic-water lab hides the rising bank behind trees. Level it into low dunes here.
function dunes(x,z){
  const height=ground(x,z),beyond=Math.hypot(x,z)-shoreRadius(Math.atan2(x,-z));
  const far=.15+.05*s(x*.42+z*.17)+.04*c(z*.36-x*.11);
  return T.MathUtils.lerp(height,far,T.MathUtils.smoothstep(beyond,.05,1.3));
}

const loader=new T.TextureLoader();
// The scans are packed with meshoptimizer, so reading them takes its decoder.
const models=new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
async function map(name,color=false){
  const t=await loader.loadAsync('assets/'+name);
  if(color)t.colorSpace=T.SRGBColorSpace;
  t.anisotropy=4;t.wrapS=t.wrapT=T.RepeatWrapping;
  return t;
}

// Let a lit material fade to flat color with a hard shadow, and take light from
// the water. `color` runs once diffuseColor holds the texture and any tint,
// `normal` once the normal map is applied and `light` on the finished color. `declare`
// goes on top of both shaders. `attributes` and `vertex`, which sets `transformed`,
// are for the vertex shader.
export function stylize(material,tune,{declare='',attributes='',vertex='#include <begin_vertex>',color='',normal='',light=''}={}){
  // Three.js reuses a compiled shader when this key matches, so it has to name every part.
  const key=[declare,attributes,vertex,color,normal,light].join('\n');
  material.customProgramCacheKey=()=>key;
  material.onBeforeCompile=shader=>{
    Object.assign(shader.uniforms,tune);
    shader.vertexShader=attributes+declare+'varying vec3 place;\n'+declarations+shader.vertexShader.replace('#include <begin_vertex>',vertex).replace('#include <project_vertex>',`#include <project_vertex>
      vec4 placed=vec4(transformed,1.);
      #ifdef USE_INSTANCING
      placed=instanceMatrix*placed;
      #endif
      place=(modelMatrix*placed).xyz;`);
    shader.fragmentShader=declare+'varying vec3 place;\n'+declarations+shader.fragmentShader
      .replace('#include <map_fragment>','#include <map_fragment>\nvec3 plain=diffuseColor.rgb;')
      .replace('#include <color_fragment>','#include <color_fragment>\n'+color)
      .replace('#include <normal_fragment_maps>','#include <normal_fragment_maps>\nvec3 facing=inverseTransformDirection(normal,viewMatrix);\n'+normal)
      .replace('#include <opaque_fragment>',`
        float lit=smoothstep(.10,.16,reflectedLight.directDiffuse.g/(.001+diffuseColor.g*max(.05,sunStrength)));
        vec3 drawn=diffuseColor.rgb*mix(.58,1.,lit)+.4*smoothstep(.5,.6,reflectedLight.directSpecular.g);
        outgoingLight=mix(outgoingLight,drawn,flatLight);
        float reach=exp(-2.1*max(0.,place.y)-.9*max(0.,length(place.xz)-3.5));
        outgoingLight+=(.75*diffuseColor.rgb+.05)*waterGlowTint*waterGlow*reach*max(0.,.62-.52*facing.y);
        ${light}
        #include <opaque_fragment>`);
  };
  return material;
}
// Grass, moss or snow settles on whatever faces up. It thins out near the water.
const dusting=`
  float dusted=coat*smoothstep(.56,.62+.12*(1.-flatLight),facing.y+.09*sin(place.x*5.+3.*sin(place.z*3.))*sin(place.z*6.));`;

async function bed(scene,tune){
  const [color,normal,ao]=await Promise.all(['color','normal','ao'].map((name,i)=>map(`river_small_rocks/${name}.webp`,i===0)));
  const material=new T.MeshStandardMaterial({map:color,normalMap:normal,normalScale:new T.Vector2(.66,.66),roughness:.87});
  stylize(material,{...tune,crevices:{value:ao}},{declare:'uniform sampler2D crevices;\n',color:`
    float dry=smoothstep(-.05,.12,place.y);
    vec3 gravel=mix(vec3(1.22,1.3,1.32),vec3(1.95,1.62,1.2),dry)*pow(texture2D(crevices,vMapUv).r,1.6);
    diffuseColor.rgb=mix(mix(bedTint,bankTint,smoothstep(-.02,.0,place.y)),diffuseColor.rgb*gravel,bedTexture);`,
    normal:`normal=normalize(mix(nonPerturbedNormal,normal,bedTexture));${dusting}
    dusted=coat*smoothstep(.2,.3,facing.y)*smoothstep(.10,.13,place.y+.03*sin(place.x*3.1)*sin(place.z*2.7)+.012*sin(place.x*17.)*sin(place.z*13.));
    diffuseColor.rgb=mix(diffuseColor.rgb,coatTint,dusted);`,
    light:`
    float a=radians(causticTurn);
    vec2 squares=vec2(cos(a)*place.x-sin(a)*place.z,sin(a)*place.x+cos(a)*place.z)/.42,edge=abs(fract(squares)-.5),wide=fwidth(squares);
    vec2 wires=smoothstep(.5-1.4*wide-.012,vec2(.5),edge);
    float wire=max(wires.x,wires.y)*exp(-.10*length(place.xz))*smoothstep(1.2,.3,max(wide.x,wide.y))*step(0.,place.y+.02);
    outgoingLight+=causticTint*landGrid*wire*2.2;`});
  const g=new T.PlaneGeometry(2,2,230,230);g.rotateX(-pi/2);const pos=g.attributes.position;
  const expand=t=>5.8*t+44*t**9;
  for(let i=0;i<pos.count;i++){
    const x=expand(pos.getX(i)),z=expand(pos.getZ(i));
    pos.setXYZ(i,x,dunes(x,z),z);g.attributes.uv.setXY(i,x*.4,z*.4);
  }
  g.computeVertexNormals();
  const mesh=new T.Mesh(g,material);mesh.name='Sand';mesh.receiveShadow=true;scene.add(mesh);
}

// `dull` makes a scan matte and gray-brown where it stands out of the water. Left
// shiny, a dark stone mixes with the reflected sky and looks purple.
async function scan(name,tune,dull=0){
  const model=await models.loadAsync(`assets/${name}/${name}.gltf`);
  const parts=[];
  model.scene.traverse(obj=>{
    if(!obj.isMesh)return;
    const g=obj.geometry.clone(),mat=obj.material;
    g.applyQuaternion(obj.quaternion);g.scale(obj.scale.x,obj.scale.y,obj.scale.z);
    g.computeBoundingBox();const box=g.boundingBox,mid=box.getCenter(new T.Vector3()),dim=box.getSize(new T.Vector3());
    g.translate(-mid.x,-box.min.y,-mid.z);
    mat.map.anisotropy=4;mat.roughness=.95;mat.normalScale?.set(.87,.87);
    stylize(mat,{...tune,dull:{value:dull}},{declare:'uniform float dull;\n',color:`
      float wet=1.-smoothstep(.0,.07,place.y);
      // Each copy carries its own tint. Flat stones keep only a hint of it.
      diffuseColor.rgb=mix(diffuseColor.rgb,dot(diffuseColor.rgb,vec3(.3,.55,.15))*vec3(1.12,1.,.86),dull*(1.-wet));
      vec3 copyTint=diffuseColor.rgb/max(vec3(.001),plain);
      diffuseColor.rgb=mix(stoneTint*mix(vec3(1.),copyTint,.35),diffuseColor.rgb*mix(vec3(1.25,1.2,1.1),vec3(.62,.7,.72),wet),stoneTexture);`,
      normal:`normal=normalize(mix(nonPerturbedNormal,normal,stoneTexture));
      roughnessFactor=mix(roughnessFactor,max(roughnessFactor,.82),dull*smoothstep(.0,.05,place.y));${dusting}
      diffuseColor.rgb=mix(diffuseColor.rgb,coatTint,dusted*smoothstep(.05,.10,place.y));`});
    parts.push({g,mat,dim,copies:[]});
  });
  return parts;
}

export async function shore(scene,tune){
  const [a,b,round,slate]=await Promise.all([
    ...['rock_moss_set_01','rock_moss_set_02','rock_07','rock_09'].map(name=>scan(name,tune,name==='rock_07'?.9:0)),bed(scene,tune)]);
  const rand=randomFrom(7509941),range=(lo,hi)=>lo+rand()*(hi-lo),one=v=>v[Math.floor(rand()*v.length)];
  const tmp=new T.Object3D(),stones=new T.Group();
  function place(q,x,z,w,yaw,burial,sy,lean,tone){
    const norm=w/Math.max(q.dim.z,q.dim.x,.58*q.dim.y);
    tmp.scale.set(norm,norm*sy,norm*range(.86,1.17));
    tmp.position.set(x,dunes(x,z)-norm*sy*q.dim.y*burial,z);
    tmp.rotation.set(lean,yaw,lean*.41,'YXZ');tmp.updateMatrix();
    q.copies.push({matrix:tmp.matrix.clone(),tint:new T.Color(tone*range(.88,1.09),tone*range(.91,1.04),tone*range(.86,1.02))});
  }
  const boulder=(x,z,w,sy=1,depth=.40)=>place(one([...a,...b]),x,z,w,turn*rand(),depth,sy,range(-.2,.2),range(.8,1.2));
  for(const v of [[-3.11,-2.26,1.5,1.0],[-2.1,-3.34,1.0,.81],[1.74,-3.53,1.2,.8],[2.94,-2.62,1.1,.68],
    [-3.66,.42,1.3,.95],[3.87,.95,1.5,.7],[2.71,2.4,1.1,.8],[-2.42,3.26,1.0,.8],
    [-2.41,-1.4,.68,.92],[2.02,-2.07,.8,.78],[2.69,.04,.66,1.0],[-2.01,1.95,.6,.91],[1.64,2.51,.7,.91]])boulder(...v);
  for(let i=0;i<26;i++){
    const angle=turn*rand(),r=shoreRadius(angle)+range(-.3,.8);
    boulder(s(angle)*r,-c(angle)*r,range(.24,.74),range(.54,1.1),range(.2,.5));
  }
  // Varied stone sizes collect in bars in the shallows, leaving cuts between them.
  for(let i=0;i<33;i++){
    const angle=turn*rand(),r=shoreRadius(angle)-range(.08,.79);
    for(let j=0;j<14;j++){
      const d=r+range(-.22,.25),theta=angle+range(-.17,.17);
      place(rand()<.38?slate[0]:round[0],s(theta)*d,-c(theta)*d,.056+rand()**2*range(.24,.68),
        angle+range(-1.5,1.5),range(.16,.48),range(.76,1.46),range(-.38,.38),range(.34,1.03));
    }
  }
  for(let i=0;i<389;i++){
    const angle=turn*rand(),r=3.75*Math.sqrt(rand());
    place(i%2?slate[0]:round[0],r*s(angle),r*c(angle),.042+rand()**3*(.165+.108*r/3.75),
      rand()*turn,.26,range(.85,1.52),range(-.28,.28),range(.52,1.36));
  }
  for(const part of [...a,...b,...round,...slate]){
    if(!part.copies.length)continue;
    const batch=new T.InstancedMesh(part.g,part.mat,part.copies.length);
    part.copies.forEach(({matrix,tint},i)=>{batch.setMatrixAt(i,matrix);batch.setColorAt(i,tint)});
    batch.castShadow=batch.receiveShadow=true;batch.computeBoundingSphere();stones.add(batch);
  }
  stones.name='Stones';scene.add(stones);
  return {stones,reeds:growReeds(scene,tune,range)};
}

// Blades and cattails in clumps along the waterline. Their height is a setting,
// so they grow and sink as a look slides in.
function growReeds(scene,tune,range){
  const wind={value:0},rows=6;
  function blade(width,bend,head){
    const position=[],bulb=[],index=[];
    const strip=(from,to,wide,brown,turned)=>{
      const base=position.length/3;
      for(let i=0;i<=rows;i++){
        const t=i/rows,y=from+(to-from)*t,w=wide*(brown?Math.sqrt(Math.max(.05,1-(2*t-1)**6)):1-.93*t*t);
        for(const side of [-1,1]){
          position.push(turned?bend*y*y:side*w+bend*y*y,y,turned?side*w:0);bulb.push(brown);
        }
        if(i<rows)index.push(base+2*i,base+2*i+1,base+2*i+2,base+2*i+2,base+2*i+1,base+2*i+3);
      }
    };
    strip(0,1,width,0,false);
    if(head){
      const cattail=new T.CapsuleGeometry(.019,.16,3,8).translate(0,.835,0),base=position.length/3,at=cattail.attributes.position;
      for(let i=0;i<at.count;i++){const y=at.getY(i);position.push(at.getX(i)+bend*y*y,y,at.getZ(i));bulb.push(1)}
      for(const i of cattail.index.array)index.push(base+i);
    }
    const g=new T.BufferGeometry();
    g.setAttribute('position',new T.Float32BufferAttribute(position,3));
    g.setAttribute('bulb',new T.Float32BufferAttribute(bulb,1));
    g.setIndex(index);g.computeVertexNormals();
    return g;
  }
  const material=new T.MeshStandardMaterial({roughness:.8,side:T.DoubleSide});
  stylize(material,{...tune,wind},{
    declare:'varying float brown,tall;\n',attributes:'attribute float bulb;uniform float wind;\n',vertex:`
      vec3 transformed=position;
      vec2 root=instanceMatrix[3].xz;
      transformed.x+=position.y*position.y*(.05*sin(1.3*wind+root.x*2.+root.y)+.02*sin(3.1*wind+root.y*7.));
      transformed.y*=reeds;
      brown=bulb;tall=position.y;`,color:`
    diffuseColor.rgb=mix(reedTint*diffuseColor.rgb*mix(.35,1.15,smoothstep(0.,.8,tall)),vec3(.13,.055,.02),brown);`});
  const group=new T.Group(),spot=new T.Object3D(),tint=new T.Color();
  const clumps=Array.from({length:34},()=>{const a=turn*range(0,1);return {a,r:shoreRadius(a)+range(-.16,.34)}});
  for(const [geometry,count] of [[blade(.011,.22),620],[blade(.014,.36),620],[blade(.008,.05,true),130]]){
    const batch=new T.InstancedMesh(geometry,material,count);
    for(let i=0;i<count;i++){
      const {a,r}=clumps[i%clumps.length],away=.30*range(0,1)**.6,around=turn*range(0,1);
      const x=s(a)*r+away*Math.cos(around),z=-c(a)*r+away*Math.sin(around),tall=range(.34,.78)*(1-.8*away);
      spot.position.set(x,dunes(x,z)-.02,z);
      spot.rotation.set(range(-.16,.16),turn*range(0,1),range(-.2,.2));
      spot.scale.set(1,tall,1);spot.updateMatrix();
      batch.setMatrixAt(i,spot.matrix);
      batch.setColorAt(i,tint.setScalar(range(.7,1.2)));
    }
    batch.receiveShadow=true;batch.computeBoundingSphere();group.add(batch);
  }
  group.name='Reeds';group.visible=false;scene.add(group);
  return {group,step(dt){wind.value+=dt}};
}
