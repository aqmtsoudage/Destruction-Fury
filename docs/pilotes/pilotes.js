/* Banque de pilotes (guides/pilotes.md). Chargé à la demande : rien n'est lu tant que le jeu n'appelle pas DFPilotes.
   DFPilotes.charge(id, version, tel) : lit pilotes/<id>_<version>[_tel].glb (version : 'assis' ou 'pied').
   DFPilotes.assis(P, tenue, niveau, fit, k) : deux objets [tissu, casque] posés sur la place relevée par pilFit ; niveau 0 (xHigh PC), 1 (High), 2 (Standard, téléphone).
   DFPilotes.pied(P, tenue) : groupe debout, squelette et pose d'attente ; .maj(t) à chaque image, .tenue(t), .libere().
   Tenue : {h, m, s, a}, comme pilMe() : casque, motif, combinaison, détails. Couleurs par masque : plis, usure et taches restent.
   Atlas de 2048 : couleur, normales, (occlusion, rugosité, peau ou couverture des mèches ou métal), masque (combinaison, détails, casque). */
window.DFPilotes=(()=>{
const T=THREE,C={},NOMS=['peau','casque'];
const lire=async(u,tel)=>{const r=await fetch(u);if(!r.ok)throw Error(u+' : '+r.status);const ab=await r.arrayBuffer(),dv=new DataView(ab),jl=dv.getUint32(12,true),J=JSON.parse(new TextDecoder().decode(new Uint8Array(ab,20,jl))),o=28+jl;
 const acc=i=>{const a=J.accessors[i],v=J.bufferViews[a.bufferView],K={5126:Float32Array,5125:Uint32Array,5121:Uint8Array,5123:Uint16Array}[a.componentType];return new K(ab.slice(o+v.byteOffset,o+v.byteOffset+v.byteLength))},M={};
 for(const n of J.nodes)for(const p of J.meshes[n.mesh].primitives)(M[n.name]=M[n.name]||{})[J.materials[p.material].name]={P:acc(p.attributes.POSITION),N:acc(p.attributes.NORMAL),U:acc(p.attributes.TEXCOORD_0),C:acc(p.attributes.COLOR_0),J:acc(p.attributes.JOINTS_0),W:acc(p.attributes.WEIGHTS_0),I:acc(p.indices)};
 const X={};await Promise.all(J.images.map(async i=>{const v=J.bufferViews[i.bufferView],b=new Blob([new Uint8Array(ab,o+v.byteOffset,v.byteLength)],{type:i.mimeType}),im=await new Promise((ok,no)=>{const e=new Image();e.onload=()=>{URL.revokeObjectURL(e.src);ok(e)};e.onerror=no;e.src=URL.createObjectURL(b)}),t=new T.Texture(im);
  t.flipY=false;t.encoding=i.name==='c'?T.sRGBEncoding:T.LinearEncoding;t.format=T.RGBFormat;t.anisotropy=tel?2:8;t.needsUpdate=true;X[i.name]=t}));
 return{M,X,tel,inf:J.asset.extras}};
const charge=(id,version='assis',tel=false)=>{const k=id+'_'+version+(tel?'_tel':'');return C[k]||(C[k]=lire((DFPilotes.base||'pilotes/')+k+'.glb',tel).catch(e=>{delete C[k];throw e}))};
const oublie=(id,version,tel)=>{const k=id+'_'+version+(tel?'_tel':''),p=C[k];delete C[k];if(p)p.then(P=>{for(const n in P.X)P.X[n].dispose()})};
const coul=h=>new T.Color(h).convertSRGBToLinear();
/* fenêtres de l'atlas (blend_pilotes.py) : coque, verre, oeil, mèches */
const TETE=`
uniform sampler2D dfM;uniform vec3 dfS,dfA,dfH;uniform float dfMo,dfF;vec3 dfN;float dfP=0.;vec4 dfO;
bool dfIn(vec4 r){return vUv.x>r.x&&vUv.y>r.y&&vUv.x<r.z&&vUv.y<r.w;}
float dfMotif(){if(!dfIn(vec4(.5410,0.,1.,.2930)))return 0.;float x=sin((.5-(vUv.y*2048.-6.)/588.)*3.14159),t=-98.+360.*(vUv.x*2048.-1114.)/928.,e=max(fwidth(x),.002),g=max(fwidth(t),.2),a=abs(x);
 #define B(v,l,w) smoothstep(l-w,l+w,v)
 if(dfMo<.5)return 0.;if(dfMo<1.5)return 1.-B(a,.39,e);if(dfMo<2.5)return B(a,.15,e)*(1.-B(a,.39,e));
 if(dfMo<3.5)return a>.64?0.:step(.5,fract((floor(x/.256+.5)+floor(t/14.))*.5));if(dfMo<4.5)return 1.-B(t,-17.,g)*(1.-B(t,173.,g));return step(.5,fract(floor((t-20.)/25.6)*.5));}
vec3 dfTeinte(vec3 c){vec3 m=texture2D(dfM,vUv).rgb;return c*(1.-min(1.,m.r+m.g+m.b)+m.r*dfS+m.g*dfA+m.b*mix(dfH,dfA,dfMotif()));}`;
function matiere(n,P,t,o={}){/* leger (téléphone, Standard, assis) : ni relief fin ni lumière sous la peau, invisibles à cette distance */
 const ca=n==='casque',X=P.X,le=!!o.leger,m=new T.MeshStandardMaterial({map:X.c,...(le?{}:{normalMap:X.n}),roughnessMap:X.o,metalness:1,skinning:!!o.os,side:T.FrontSide,transparent:ca,premultipliedAlpha:ca,alphaToCoverage:!ca&&!!o.aa});m.normalScale.set(1,-1);if(o.env!==undefined)m.envMap=o.env;m.envMapIntensity=o.ei||1;
 const U=m.userData.u={dfM:{value:X.m},dfS:{value:new T.Color()},dfA:{value:new T.Color()},dfH:{value:new T.Color()},dfMo:{value:0},dfF:{value:P.inf.fume||.42}};habille(m,t);if(!ca)m.side=T.DoubleSide;
 m.onBeforeCompile=s=>{Object.assign(s.uniforms,U);let f=s.fragmentShader;const R=(a,b)=>{if(!f.includes(a))console.warn('pilotes : '+a);f=f.replace(a,b)};
  R('#include <common>','#include <common>\nvarying vec2 vUv;\n'+TETE);R('#include <uv_pars_fragment>','');
  R('#include <map_fragment>',`dfO=texture2D(roughnessMap,vUv);diffuseColor.rgb=dfTeinte(mapTexelToLinear(texture2D(map,vUv)).rgb);`+(ca?`float dfV=1.;if(dfIn(vec4(.7131,.2969,.7695,.4375)))dfV=dfF;else if(dfIn(vec4(.5410,.4414,.6191,.5195)))dfV=0.;`:
   `if(dfIn(vec4(.6230,.4414,.8106,.5323))){float a=clamp((dfO.b-.38)/max(fwidth(dfO.b),.0001)+.5,0.,1.);if(a<${o.aa?'.02':'.5'})discard;diffuseColor.a=a;}else dfP=dfO.b;`));
  R('#include <metalnessmap_fragment>',ca?'float metalnessFactor=dfV<.9?0.:dfO.b;':'float metalnessFactor=0.;');if(ca)R('#include <roughnessmap_fragment>','float roughnessFactor=dfV<.9?.045:dfO.g;');
  if(!le)R('#include <normal_fragment_maps>',ca?'if(dfV>.9){\n#include <normal_fragment_maps>\n}':'dfN=normal;\nif(!dfIn(vec4(.6230,.4414,.8106,.5323))){\n#include <normal_fragment_maps>\n}\ndfN=normalize(mix(normal,dfN,.55));');
  /* peau : la lumière déborde dans l'ombre, surtout le rouge ; relief adouci pour la part diffuse */
  if(!ca&&!le){const c=T.ShaderChunk,g='o.directDiffuse+=i*m.diffuseColor;',w=(n,l,k,d)=>`{vec3 w=vec3(.34,.13,.07)*dfP,z=mix(vec3(dot(${n}.normal,${l}.direction)),vec3(dot(dfN,${l}.direction)),vec3(.85,.5,.3)*dfP);${d}.directDiffuse+=clamp((z+w)/((1.+w)*(1.+w)),0.,1.)*${l}.color*${k};}`;let q=c.lights_physical_pars_fragment;
   /* le jeu remplace le calcul de three (RE_Direct_Physical, ltVu) ; three seul garde le sien */
   if(q.includes(g)){q=q.replace(g,w('g','d','m.diffuseColor','o'));R('#include <lights_pars_begin>',c.lights_pars_begin.replace('return n>0.;','return n>-.34*dfP;'))}
   else q=q.replace(/reflectedLight\.directDiffuse \+= irradiance \* BRDF_Diffuse_Lambert\( material\.diffuseColor \);/,w('geometry','directLight','PI*BRDF_Diffuse_Lambert(material.diffuseColor)','reflectedLight'));
   R('#include <lights_physical_pars_fragment>',q)}
  R('#include <lights_physical_fragment>','#include <lights_physical_fragment>\nmaterial.specularColor*=1.-.28*dfP;'+(ca?'if(dfV<.9)material.diffuseColor*=dfV;':''));
  R('#include <aomap_fragment>',`{float ao=dfO.r;reflectedLight.indirectDiffuse*=mix(vec3(ao),pow(vec3(ao),vec3(.55,.8,.9)),dfP);reflectedLight.indirectSpecular*=ao*ao;}`);
  if(ca){R('#include <premultiplied_alpha_fragment>','');R('vec3 outgoingLight','if(dfV<.01){reflectedLight.indirectSpecular*=.45;}\nvec3 outgoingLight');R('gl_FragColor = vec4( outgoingLight, diffuseColor.a );','gl_FragColor=vec4(outgoingLight,dfV);')}
  s.fragmentShader=f};
 m.customProgramCacheKey=()=>'dfpil'+n+(o.os?1:0)+(o.aa?1:0)+(le?1:0);return m}
function habille(m,t){const u=m.userData.u;u.dfS.value.copy(coul(t.s));u.dfA.value.copy(coul(t.a));u.dfH.value.copy(coul(t.h));u.dfMo.value=t.m}
const geo=(L,os)=>{const g=new T.BufferGeometry(),B=(a,n,z)=>new T.BufferAttribute(a,n,z);g.setAttribute('position',B(L.P,3));g.setAttribute('normal',B(L.N,3));g.setAttribute('uv',B(L.U,2));if(os){g.setAttribute('skinIndex',B(L.J,4));g.setAttribute('skinWeight',B(L.W,4,true))}g.setIndex(B(L.I,1));return g};
/* le casque (visière transparente) passe avant les vitres du véhicule, qui écrivent la profondeur */
/* assis : mêmes morceaux et mêmes parts que pilote.glb ; fit (pilFit) : place du casque, recul du buste, mains et pieds du véhicule */
function assis(P,t,niv=0,fit=null,k=1,o={}){const f=fit||{H:[0,0,0],tz:0,hand:[0,0,0],foot:[0,0]},Z={tete:[[0,0,0],[0,0,0]],buste:[[0,0,0],[0,0,f.tz]],bras:[[0,0,f.tz],f.hand],jambes:[[0,0,f.tz],[0,...f.foot]]},suf=niv?'_'+niv:'';
 return NOMS.map(n=>{let nv=0,ni=0;const L=[];for(const q in Z){const a=(P.M[q+suf]||{})[n];if(a){L.push([a,Z[q]]);nv+=a.P.length/3;ni+=a.I.length}}const R={P:new Float32Array(nv*3),N:new Float32Array(nv*3),U:new Float32Array(nv*2),I:new(nv>65535?Uint32Array:Uint16Array)(ni)};let v=0,i=0;
  for(const[a,[d0,d1]]of L){const c=a.P.length/3;for(let j=0;j<c;j++){const w=a.C[j*4+1]/255;for(let e=0;e<3;e++)R.P[(v+j)*3+e]=(f.H[e]+a.P[j*3+e]+d0[e]+(d1[e]-d0[e])*w)*k}R.N.set(a.N,v*3);R.U.set(a.U,v*2);for(let j=0;j<a.I.length;j++)R.I[i+j]=a.I[j]+v;v+=c;i+=a.I.length}
  const m=new T.Mesh(geo(R),matiere(n,P,t,{leger:P.tel,...o}));m.name='pilote_'+n;if(n==='casque')m.renderOrder=-1;return m})}
/* debout : squelette simple ; respiration, balancement, regard et clignement */
function pied(P,t,o={}){const G=new T.Group(),inf=P.inf,B=inf.os.map(([n])=>{const b=new T.Bone();b.name=n;return b}),K={};inf.os.forEach(([n,p,x,y,z],i)=>{const q=p<0?[0,0,0]:inf.os[p].slice(2);B[i].position.set(x-q[0],y-q[1],z-q[2]);B[i].userData.p=B[i].position.clone();K[n]=B[i];(p<0?G:B[p]).add(B[i])});
 G.updateMatrixWorld(true);const S=new T.Skeleton(B),ms=NOMS.filter(n=>P.M.corps[n]).map(n=>{const m=new T.SkinnedMesh(geo(P.M.corps[n],1),matiere(n,P,t,{...o,os:1}));m.name='pilote_'+n;m.frustumCulled=false;G.add(m);m.bind(S,new T.Matrix4());return m});
 const gr=inf.id.charCodeAt(2)*7.3,bruit=(x,s)=>Math.sin(x*1.0+s)*.5+Math.sin(x*.43+s*2.1)*.35+Math.sin(x*1.71+s*3.7)*.15;let vu=[0,0],but=[0,0],prochain=0,cli=2;
 const maj=s=>{const r=Math.sin(s*1.45+gr),q=bruit(s*.31,gr);K.poitrine.rotation.x=-.010*r;K.poitrine.position.y=K.poitrine.userData.p.y+.0016*r;K.ventre.rotation.set(.004*r,.012*q,.008*bruit(s*.27,gr+4));K.cou.rotation.x=.006*r;
  K.tete.rotation.set(.018*bruit(s*.37,gr+1)+vu[1]*.35,.045*bruit(s*.23,gr+2)+vu[0]*.45,.010*bruit(s*.19,gr+3));for(const c of['G','D']){const d=c==='G'?1:-1;K['bras_'+c].rotation.z=d*(.004+.006*r);K['avant_'+c].rotation.x=-.010*bruit(s*.33,gr+d)}
  if(s>prochain){const a=Math.abs(Math.sin(s*12.9898+gr)*43758.5453)%1,b=Math.abs(Math.sin(s*78.233+gr)*12543.123)%1;but=a<.55?[0,0]:[(a-.77)*.9,(b-.5)*.14];prochain=s+1.2+b*3.2}
  for(let i=0;i<2;i++)vu[i]+=(but[i]-vu[i])*.22;for(const c of['G','D'])K['oeil_'+c].rotation.set(vu[1],vu[0],0);
  if(s>cli+.24)cli=s+2.1+(Math.abs(Math.sin(s*3.7+gr)*971.3)%1)*3.4;const e=s-cli,f=e>0&&e<.24?Math.sin(Math.PI*Math.min(1,e/.24))**.7:0;for(const c of['G','D'])K['paup_'+c].rotation.x=.59*f+vu[1]*.6};
 return{groupe:G,os:K,objets:ms,maj,tenue:t=>ms.forEach(m=>habille(m.material,t)),libere(){ms.forEach(m=>{m.geometry.dispose();m.material.dispose()});S.dispose()}}}
return{charge,oublie,assis,pied,matiere,habille,base:'pilotes/'}})();
