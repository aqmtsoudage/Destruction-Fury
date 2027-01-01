// Banque de bâtiments (guides/batiments.md), jeu web : les modèles livrés, sur une planche.
// La page d'essai reprend le bloc « banque de bâtiments » de docs/index.html, sans arène : chargement en quelques secondes.
// Usage (racine du projet ; Playwright et Chromium installés, three r128 local) :
//   THREE_JS=/chemin/three.min.js node tools/regression/batiments_web.js <niveau 0 à 3> <planche.jpg> <vue> [vue …]
//   vue : <id>:<cadrage>[:<option>…], une case de la planche par vue, de gauche à droite puis de haut en bas
//     cadrages : face, quart (trois quarts à hauteur de voiture), pres (à 3 m du mur), dos, haut, loin<m>, rue
//     options  : nuit, neige, sable, q<0 à 3>, vieux (version de l'ancienne banque de l'éditeur, si elle existe encore), x<m> (décalage de visée), usure<0 à 1>, g<graine>
//   COL=5 : cases par ligne ; LARG=854 : largeur d'une case ; MOB=1 : profil téléphone.
// Rendu logiciel : juge l'image et les comptes (dessins, triangles), pas la vitesse d'un appareil.
// Sorties : la planche, une ligne par vue, puis ERREURS n ; code 1 s'il y en a.
const { chromium } = require('playwright');
const fs = require('fs'), http = require('http'), path = require('path'), zlib = require('zlib');
const docs = path.join(__dirname, '..', '..', 'docs'), q = +(process.argv[2] || 3), out = process.argv[3] || '/tmp/batiments.jpg', vues = process.argv.slice(4);
const L = +(process.env.LARG || 854), H = Math.round(L * 9 / 16), COL = +(process.env.COL || 4);
const src = fs.readFileSync(path.join(docs, 'index.html'), 'utf8'), part = (a, b) => { const i = src.indexOf(a), j = src.indexOf(b, i); if (i < 0 || j < 0) throw Error('code introuvable : ' + a); return src.slice(i, j); };
const code = part('const BAT={', '/* habitacle modelé du véhicule');
const vj = path.join(docs, 'editeur', 'banque', 'batiment.json'), vieux = fs.existsSync(vj) ? { j: JSON.parse(fs.readFileSync(vj)), b: zlib.gunzipSync(fs.readFileSync(vj.replace('.json', '.bin.gz'))).toString('base64') } : null;
const page = `<!DOCTYPE html><body style="margin:0;background:#222"><script src="/three.min.js"></script><script>
const QL=${q},HQ=QL>=2,MOB=${process.env.MOB === '1'},L=${L},H=${H},VX=${JSON.stringify(vieux)};
const scene=new THREE.Scene(),R=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});R.setSize(L,H);R.outputEncoding=THREE.sRGBEncoding;R.toneMapping=THREE.ACESFilmicToneMapping;R.shadowMap.enabled=true;R.shadowMap.type=THREE.PCFSoftShadowMap;document.body.appendChild(R.domElement);
${code}
window.pret=(async()=>{
 const tl=new THREE.TextureLoader(),T=f=>new Promise((a,b)=>tl.load(f,a,undefined,()=>b(Error(f))));
 // ciels du jeu : fond et reflets ; lumières de setTod() (jour et nuit), soleil côté façade
 const pm=new THREE.PMREMGenerator(R),ciel=async f=>{const t=await T('tex/sky_'+f+'.jpg');t.encoding=THREE.sRGBEncoding;const n=256,c=document.createElement('canvas');c.width=n*2;c.height=n;const g=c.getContext('2d'),im=t.image,r=im.width/im.height;g.fillStyle=f==='night'?'#14130f':'#6f6455';g.fillRect(0,0,n*2,n);g.drawImage(im,0,0,im.width,im.height,0,0,n*2,r>2.5?n/2:n);if(r<=2.5){g.fillRect(0,n/2+4,n*2,n)}const e=new THREE.CanvasTexture(c);e.encoding=THREE.sRGBEncoding;e.mapping=THREE.EquirectangularReflectionMapping;return e};
 const jour=await ciel('cumulus'),nuit=await ciel('night'),Ej=pm.fromEquirectangular(jour).texture,En=pm.fromEquirectangular(nuit).texture;
 const hemi=new THREE.HemisphereLight(),sun=new THREE.DirectionalLight(),fill=new THREE.DirectionalLight();sun.castShadow=true;sun.shadow.mapSize.set(4096,4096);Object.assign(sun.shadow.camera,{left:-34,right:34,top:34,bottom:-34,near:5,far:260});sun.shadow.bias=-.0004;sun.shadow.normalBias=.03;scene.add(hemi,sun,sun.target,fill);
 const sol=await T('batiments/gravier_c1k.webp');sol.wrapS=sol.wrapT=THREE.RepeatWrapping;sol.repeat.set(160,160);sol.encoding=THREE.sRGBEncoding;sol.anisotropy=8;const gm=new THREE.MeshStandardMaterial({map:sol,roughness:1}),g=new THREE.Mesh(new THREE.PlaneGeometry(400,400),gm);g.rotation.x=-Math.PI/2;g.receiveShadow=true;scene.add(g);
 const J=await batJson(),cam=new THREE.PerspectiveCamera(50,L/H,.1,500),C=document.createElement('canvas');window.J=J;
 const ancien=id=>{const m=VX.j[id],u=Uint8Array.from(atob(VX.b),c=>c.charCodeAt(0)),t=Object.values(VX.j).reduce((a,o)=>a+o.n,0),p=Float32Array.from(new Int16Array(u.buffer,m.o*18,m.n*9),v=>v/100),c=new Float32Array(m.n*9);for(let i=0;i<m.n;i++){const k=new THREE.Color().fromArray([0,1,2].map(j=>u[t*18+(m.o+i)*3+j]/255)).convertSRGBToLinear();for(let j=0;j<3;j++)k.toArray(c,i*9+j*3)}
  const e=new THREE.BufferGeometry();e.setAttribute('position',new THREE.BufferAttribute(p,3));e.setAttribute('color',new THREE.BufferAttribute(c,3));e.computeVertexNormals();const x=new THREE.Mesh(e,new THREE.MeshStandardMaterial({vertexColors:true,roughness:.9,side:2}));x.castShadow=x.receiveShadow=true;return x};
 window.vue=async(v,i,n)=>{const[id,cad,...op]=v.split(':'),N=op.includes('nuit'),d=J.batiments[id],num=(k,z)=>{const o=op.find(o=>o.startsWith(k)&&!isNaN(o.slice(k.length)));return o?+o.slice(k.length):z},nq=num('q',QL),x0=num('x',0);
  scene.background=N?nuit:jour;scene.environment=N?En:Ej;hemi.color.setHex(N?0x5d6c98:0x9fb2e0);hemi.groundColor.setHex(N?0x17130f:0x3b2a1a);hemi.intensity=N?.2:.75;sun.color.setHex(N?0xdfe8ff:0xffcf9a);sun.intensity=N?1.15:2.3;sun.position.set(-46,58,62);fill.color.setHex(N?0xffcf98:0x8fb0ff);fill.intensity=N?.3:.55;fill.position.set(40,30,45);R.toneMappingExposure=N?1.1:1.08;BAT.nuit.value=N?1:0;
  const neige=op.includes('neige'),sable=op.includes('sable'),o={q:nq};if(neige)Object.assign(o,{depot:[.72,.77,.85],dq:.8,pied:.8});if(sable)Object.assign(o,{depot:[.5,.36,.2],dq:.15,pied:.8});const us=num('usure',null);if(us!==null)o.usure=us;const gn=num('g',null);if(gn!==null)o.graine=gn;gm.color.setRGB(...(neige?[1.1,1.15,1.25]:sable?[.75,.56,.34]:[.20,.195,.185]));
  const X=op.includes('vieux')?ancien(id):await batiments(id,[[0,0,0,0,1]],o);scene.add(X);const[w,h,z]=d.dim;let a;
  if(cad==='face')a=[x0,h*.45,z/2+Math.max(w*.72,h*1.25),x0,h*.46,0];else if(cad==='dos')a=[x0-w*.55,h*.5,-z/2-Math.max(w*.7,h*1.1),x0,h*.44,0];
  else if(cad==='quart'){const r=Math.max(w*.62,h*.95);a=[-w*.42-r*.35,1.45,z/2+r,w*.02,h*.47,0]}else if(cad==='pres')a=[x0-1.0,1.6,z/2+3-.45,x0,1.55,0];
  else if(cad==='haut')a=[-w*.7,h*1.7,z/2+w*.75,0,h*.4,0];else{const m=+cad.slice(4);a=[-m*.35,1.5,m*.94,0,h*.45,0]}
  cam.position.set(a[0],a[1],a[2]);cam.lookAt(a[3],a[4],a[5]);cam.updateMatrixWorld();R.render(scene,cam);R.render(scene,cam);
  const c=C.getContext('2d');if(!i){C.width=L*Math.min(n,${COL});C.height=H*Math.ceil(n/${COL})}c.drawImage(R.domElement,i%${COL}*L,Math.floor(i/${COL})*H,L,H);c.font='15px sans-serif';c.fillStyle='#fff';c.strokeStyle='#000';c.lineWidth=3;c.strokeText(v,i%${COL}*L+8,Math.floor(i/${COL})*H+H-10);c.fillText(v,i%${COL}*L+8,Math.floor(i/${COL})*H+H-10);
  const r=[R.info.render.calls-1,R.info.render.triangles-2,R.info.programs.length];scene.remove(X);return r};
 window.planche=()=>C.toDataURL('image/jpeg',.9)})();
</script>`;
(async () => {
  const mime = { '.webp': 'image/webp', '.js': 'text/javascript', '.json': 'application/json', '.jpg': 'image/jpeg' };
  const srv = http.createServer((rq, rs) => {
    const u = rq.url.split('?')[0]; if (u === '/') { rs.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' }); return rs.end(page); }
    const f = u === '/three.min.js' ? process.env.THREE_JS || '/tmp/furycheck/three.min.js' : path.join(docs, u);
    if (!fs.existsSync(f) || !path.resolve(f).startsWith(u === '/three.min.js' ? '/' : docs)) { rs.writeHead(404); return rs.end(); }
    rs.writeHead(200, { 'Content-Type': mime[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(rs);
  }); await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: L, height: H } }), e = [];
  p.on('pageerror', x => e.push(x.message)); p.on('console', m => { if (m.type() === 'error' || /THREE|shader/i.test(m.text())) e.push(m.text().slice(0, 1500)); });
  await p.goto(`http://127.0.0.1:${srv.address().port}/`);
  try {
    await p.evaluate(() => window.pret);
    for (const [i, v] of vues.entries()) { const r = await p.evaluate(a => window.vue(...a), [v, i, vues.length]); console.log(`VUE ${v} dessins=${r[0]} triangles=${r[1]} programmes=${r[2]}`); }
    fs.writeFileSync(out, Buffer.from((await p.evaluate(() => window.planche())).split(',')[1], 'base64'));
  } catch (x) { e.push(String(x)); }
  for (const x of e) console.log('  ', x);
  console.log('ERREURS', e.length); await b.close(); srv.close(); process.exit(e.length ? 1 : 0);
})();
