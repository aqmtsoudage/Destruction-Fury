// Banques de bâtiments, d'usine et de camp (guides/batiments.md, guides/industrie.md, guides/camp.md), jeu web : les modèles livrés, sur une planche.
// La page d'essai reprend le bloc « banque de bâtiments » de docs/index.html, sans arène : chargement en quelques secondes.
// Usage (racine du projet ; Playwright et Chromium installés, three r128 local) :
//   THREE_JS=/chemin/three.min.js node tools/regression/batiments_web.js <niveau 0 à 3> <planche.jpg> <vue> [vue …]
//   vue : <id>:<cadrage>[:<option>…], une case de la planche par vue, de gauche à droite puis de haut en bas
//     cadrages : face, quart (trois quarts à hauteur de voiture), pres (à 3 m du mur), dos, gauche, droite (pignons, au soleil), haut, loin<m>, rue (douze bâtiments ; l'id ne compte pas), cour (douze objets d'usine de cour_industrie.json ; idem), centrale et commerces (idem, leur fichier), centrale et commerces (idem, leur fichier), cinq (cinq copies, cinq réglages)
//       trois (camp : à 3 m du coin avant, à hauteur d'yeux), dessous (sous une toile), cam=<x>@<y>@<z>@<x visé>@<y>@<z> (libre, en mètres)
//     options  : nuit, contre (soleil bas derrière l'objet), neige, sable, q<0 à 3>, vieux (ancienne banque de l'éditeur, dont VIEUX donne le dossier : batiment, industrie ou campement, .json et .bin.gz), x<m> (décalage de visée), usure<0 à 1>, g<graine>, cap<degrés>, avec=<id>@<x>@<cap>@<z> (un second modèle à côté)
//   « table » à la place des vues : réglages reçus par les douze copies de la rue et les douze de la cour, à comparer à ceux de batiments.gd … table
//   VIGNETTES=docs/batiments/vignettes : une image .webp par vue, au nom du bâtiment, à la place de la planche (éditeur et guide) ; LARG=900, réduite à 300, vue « <id>:vignette »
//   ENV=0 : sans image d'environnement, comme dans le jeu (toujours le cas des vues d'un objet d'usine)
//   COL=5 : cases par ligne ; LARG=854 : largeur d'une case ; MOB=1 : profil téléphone.
// Rendu logiciel : juge l'image et les comptes (dessins, triangles), pas la vitesse d'un appareil.
// Sorties : la planche, une ligne par vue, puis ERREURS n ; code 1 s'il y en a.
const { chromium } = require('playwright');
const fs = require('fs'), http = require('http'), path = require('path'), zlib = require('zlib');
const docs = path.join(__dirname, '..', '..', 'docs'), q = +(process.argv[2] || 3), out = process.argv[3] || '/tmp/batiments.jpg', vues = process.argv.slice(4);
const L = +(process.env.LARG || 854), H = Math.round(L * 9 / 16), COL = +(process.env.COL || 4);
const src = fs.readFileSync(process.env.INDEX || path.join(docs, 'index.html'), 'utf8'), part = (a, b) => { const i = src.indexOf(a), j = src.indexOf(b, i); if (i < 0 || j < 0) throw Error('code introuvable : ' + a); return src.slice(i, j); };
const code = part('const BAT={', '/* Pacific Fury : roches et pins posés');
const vj = ['batiment.json', 'industrie.json', 'campement.json'].map(f => path.join(process.env.VIEUX || '/inexistant', f)).find(f => fs.existsSync(f)), vieux = vj ? { j: JSON.parse(fs.readFileSync(vj)), b: zlib.gunzipSync(fs.readFileSync(vj.replace('.json', '.bin.gz'))).toString('base64') } : null;
const page = `<!DOCTYPE html><body style="margin:0;background:#222"><script src="/three.min.js"></script><script>
const ENV=${process.env.ENV !== '0'},QL=${q},HQ=QL>=2,MOB=${process.env.MOB === '1'},L=${L},H=${H},VX=${JSON.stringify(vieux)};
const scene=new THREE.Scene(),R=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});R.setSize(L,H);R.outputEncoding=THREE.sRGBEncoding;R.toneMapping=THREE.ACESFilmicToneMapping;R.shadowMap.enabled=true;R.shadowMap.type=THREE.PCFSoftShadowMap;document.body.appendChild(R.domElement);
${code}
window.pret=(async()=>{
 const tl=new THREE.TextureLoader(),T=f=>new Promise((a,b)=>tl.load(f,a,undefined,()=>b(Error(f))));
 // ciels du jeu : fond et reflets ; lumières de setTod() (jour et nuit), soleil côté façade
 const pm=new THREE.PMREMGenerator(R),ciel=async f=>{const t=await T('tex/sky_'+f+'.jpg');t.encoding=THREE.sRGBEncoding;const n=256,c=document.createElement('canvas');c.width=n*2;c.height=n;const g=c.getContext('2d'),im=t.image,r=im.width/im.height;g.fillStyle=f==='night'?'#14130f':'#6f6455';g.fillRect(0,0,n*2,n);g.drawImage(im,0,0,im.width,im.height,0,0,n*2,r>2.5?n/2:n);if(r<=2.5){g.fillRect(0,n/2+4,n*2,n)}const e=new THREE.CanvasTexture(c);e.encoding=THREE.sRGBEncoding;e.mapping=THREE.EquirectangularReflectionMapping;return e};
 const jour=await ciel('cumulus'),nuit=await ciel('night'),Ej=pm.fromEquirectangular(jour).texture,En=pm.fromEquirectangular(nuit).texture;
 const hemi=new THREE.HemisphereLight(),sun=new THREE.DirectionalLight(),fill=new THREE.DirectionalLight();sun.castShadow=true;sun.shadow.mapSize.set(4096,4096);Object.assign(sun.shadow.camera,{left:-34,right:34,top:34,bottom:-34,near:5,far:260});sun.shadow.bias=-.0004;sun.shadow.normalBias=.03;scene.add(hemi,sun,sun.target,fill);
 const sol=await T('batiments/gravier_c1k.webp');sol.wrapS=sol.wrapT=THREE.RepeatWrapping;sol.repeat.set(160,160);sol.encoding=THREE.sRGBEncoding;sol.anisotropy=8;const gm=new THREE.MeshStandardMaterial({map:sol,roughness:1}),g=new THREE.Mesh(new THREE.PlaneGeometry(400,400),gm);g.rotation.x=-Math.PI/2;g.receiveShadow=true;scene.add(g);
 BAT.fige=1;BAT.temps.value=100;/* panaches : instant figé */
 const J=await batJson(),JI=(await batJson('industrie')).industrie||{},JC=typeof camp==='undefined'?{}:(await batJson('camp')).camp,fiche=id=>J.batiments[id]||JI[id]||JC[id],pose=(id,P,o)=>J.batiments[id]?batiments(id,P,o):JC[id]?camp(id,P,o):industrie(id,P,o),cam=new THREE.PerspectiveCamera(50,L/H,.1,500),C=document.createElement('canvas'),VI=[];window.J=J;
 const ancien=id=>{const m=VX.j[id],u=Uint8Array.from(atob(VX.b),c=>c.charCodeAt(0)),t=Object.values(VX.j).reduce((a,o)=>a+o.n,0),p=Float32Array.from(new Int16Array(u.buffer,m.o*18,m.n*9),v=>v/100),c=new Float32Array(m.n*9);for(let i=0;i<m.n;i++){const k=new THREE.Color().fromArray([0,1,2].map(j=>u[t*18+(m.o+i)*3+j]/255)).convertSRGBToLinear();for(let j=0;j<3;j++)k.toArray(c,i*9+j*3)}
  const e=new THREE.BufferGeometry();e.setAttribute('position',new THREE.BufferAttribute(p,3));e.setAttribute('color',new THREE.BufferAttribute(c,3));e.computeVertexNormals();const x=new THREE.Mesh(e,new THREE.MeshStandardMaterial({vertexColors:true,roughness:.9,side:2}));x.castShadow=x.receiveShadow=true;return x};
 /* la rue de douze bâtiments et les réglages de démonstration : les mêmes que dans batiments.gd */
 const RUE=['maison1','maison4','maison2','maison1','maison5','maison3','maison1','maison6','maison3','maison1','maison2','maison5'],variete=i=>[{},{mur:[.70,.50,.33],volets:[.05,.16,.20],usure:.8},{mur:[.74,.73,.70],volets:[.17,.035,.025],usure:.2},{mur:[.62,.60,.47],volets:[.07,.12,.06],usure:.6},{mur:[.72,.58,.50],volets:[.34,.33,.30],usure:.4}][i%5];
 const rue=()=>{const r={},x=[0,0];RUE.forEach((id,i)=>{const k=i%2,[w,,d]=J.batiments[id].dim;(r[id]=r[id]||[]).push([k?7.5+d/2:-(7.5+d/2),0,-(x[k]+w/2),k?-Math.PI/2:Math.PI/2,1,id==='maison1'?variete(i):{}]);x[k]+=w+3});return r};
 const SC={${['cour', 'centrale', 'commerces'].map(k => k + ':' + fs.readFileSync(path.join(__dirname, k + '_industrie.json'), 'utf8')).join()}},VUES={cour:[-6,1.7,27,3,6.5,-20],centrale:[2,2.2,62,-1,21,-20],commerces:[2,2.2,36,3,5.5,-10]},cour=(s='cour')=>{const r={};SC[s].forEach(([id,x,z,c,o])=>(r[id]=r[id]||[]).push([x,0,z,c*Math.PI/180,1,o]));return r};
 window.table=async()=>{const l=[],r=[rue(),cour(),cour('centrale'),cour('commerces')].flatMap(s=>Object.entries(s));for(const[id,L]of r){const G=await pose(id,L,{q:QL});G.userData.R.forEach((c,i)=>l.push([id,...[L[i][0],L[i][2],L[i][3],...c.d.slice(0,11)].map(v=>(v+0).toFixed(3))].join(' ')))}return l.sort()};
 window.vue=async(v,i,n)=>{const[id,cad,...op]=v.split(':'),N=op.includes('nuit'),d=op.includes('vieux')?VX.j[id]:fiche(id),num=(k,z)=>{const o=op.find(o=>o.startsWith(k)&&!isNaN(o.slice(k.length)));return o?+o.slice(k.length):z},nq=num('q',QL),x0=num('x',0);
  scene.background=N?nuit:jour;scene.environment=ENV&&!JI[id]&&!JC[id]?N?En:Ej:null;hemi.color.setHex(N?0x5d6c98:0x9fb2e0);hemi.groundColor.setHex(N?0x17130f:0x3b2a1a);hemi.intensity=N?.2:.75;sun.color.setHex(N?0xdfe8ff:0xffcf9a);sun.intensity=N?1.15:2.3;sun.position.set(-46,58,62);if(op.includes('contre'))sun.position.set(30,34,-70);fill.color.setHex(N?0xffcf98:0x8fb0ff);fill.intensity=N?.3:.55;fill.position.set(40,30,45);R.toneMappingExposure=N?1.1:1.08;BAT.nuit.value=N?1:0;
  const neige=op.includes('neige'),sable=op.includes('sable'),o={q:nq};if(neige)Object.assign(o,{depot:[.72,.77,.85],dq:.8,pied:.8});if(sable)Object.assign(o,{depot:[.5,.36,.2],dq:.15,pied:.8});const us=num('usure',null);if(us!==null)o.usure=us;const gn=num('g',null);if(gn!==null)o.graine=gn;gm.color.setRGB(...(neige?[1.1,1.15,1.25]:sable?[.75,.56,.34]:[.20,.195,.185]));
  const[w,h,z]=(d||J.batiments.maison1).dim,X=new THREE.Group();let a;sun.target.position.set(0,0,0);
  if(SC[cad]){scene.environment=null;const r=cour(cad);for(const k in r)X.add(await pose(k,r[k],o));sun.target.position.set(0,0,-20);sun.position.z-=20}else if(cad==='rue'){const r=rue();for(const k in r)X.add(await batiments(k,r[k],o));sun.target.position.set(0,0,-38);sun.position.z-=38}else if(cad==='cinq')X.add(await pose(id,[0,1,2,3,4].map(k=>[(k-2)*(w+3),0,0,0,1,variete(k)]),o));
  else X.add(op.includes('vieux')?(g=>(g.rotation.y=num('cap',0)*Math.PI/180,g))(ancien(id)):await pose(id,[[0,0,0,num('cap',0)*Math.PI/180,1]],o));for(const k of op.filter(k=>k.startsWith('avec='))){const[i2,x2,c2,z2]=k.slice(5).split('@'),g2=await pose(i2,[[+x2,0,+z2||0,(+c2||0)*Math.PI/180,1]],o);X.add(g2)}scene.add(X);
  if(SC[cad])a=VUES[cad];else if(cad==='rue')a=[1.5,1.7,9,-1.5,2.6,-30];else if(cad==='cinq')a=[-w*1.9,3.2,z/2+w*2.1,0,h*.35,0];else if(cad==='face')a=[x0,h*.45,z/2+Math.max(w*.72,h*1.25),x0,h*.46,0];else if(cad==='dos')a=[x0-w*.55,h*.5,-z/2-Math.max(w*.7,h*1.1),x0,h*.44,0];
  else if(cad==='quart'){const r=Math.max(w*.62,h*.95);a=[-w*.42-r*.35,1.45,z/2+r,w*.02,h*.47,0]}else if(cad==='gauche'||cad==='droite'){const k=cad==='gauche'?-1:1,r=w/2+Math.max(z*.8,h*1.05);a=[k*r,h*.42,z*.25,0,h*.45,0];sun.position.x=Math.abs(sun.position.x)*k}else if(cad==='pres')a=[x0-1.0,1.6,z/2+3-.45,x0,1.55,0];
  else if(cad==='vignette'){const r=Math.hypot(w,h,z)*1.02*(JI[id]&&h>Math.max(w,z)?1.25+.3*Math.min(1,h/Math.max(w,z)-1):1),k=/^front|^hangar/.test(id)?-1:1;/* façade vers -z */sun.position.z*=k;a=[-r*.62*k,h*.45+r*.34,r*.72*k,0,h*.47,0]}else if(cad==='haut')a=[-w*.7,h*1.7,z/2+w*.75,0,h*.4,0];else if(cad==='trois')a=[-w/2-1.8,1.5,z/2+2.4,-w*.08,Math.min(h*.5,1.7),z*.2];else if(cad==='dessous')a=[w*.28,1.55,z*.36,-w*.25,2.75,-z*.3];else if(cad.startsWith('cam='))a=cad.slice(4).split('@').map(Number);else{const m=+cad.slice(4);/* loin */a=[-m*.35,1.5,m*.94,0,h*.45,0]}
  cam.position.set(a[0],a[1],a[2]);cam.lookAt(a[3],a[4],a[5]);cam.updateMatrixWorld();R.render(scene,cam);R.render(scene,cam);
  if(cad==='vignette'){const c=document.createElement('canvas');c.width=300;c.height=169;const g=c.getContext('2d');g.imageSmoothingQuality='high';g.drawImage(R.domElement,0,0,300,169);VI.push(c.toDataURL('image/webp',.82))};const c=C.getContext('2d');if(!i){C.width=L*Math.min(n,${COL});C.height=H*Math.ceil(n/${COL})}c.drawImage(R.domElement,i%${COL}*L,Math.floor(i/${COL})*H,L,H);c.font='15px sans-serif';c.fillStyle='#fff';c.strokeStyle='#000';c.lineWidth=3;c.strokeText(v,i%${COL}*L+8,Math.floor(i/${COL})*H+H-10);c.fillText(v,i%${COL}*L+8,Math.floor(i/${COL})*H+H-10);
  const r=[R.info.render.calls-1,R.info.render.triangles-2,R.info.programs.length];scene.remove(X);return r};
 window.vignettes=()=>VI;window.planche=()=>C.toDataURL('image/jpeg',.9)})();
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
    if (vues[0] === 'table') for (const l of await p.evaluate(() => window.table())) console.log('TABLE', l);
    else for (const [i, v] of vues.entries()) { const r = await p.evaluate(a => window.vue(...a), [v, i, vues.length]); console.log(`VUE ${v} dessins=${r[0]} triangles=${r[1]} programmes=${r[2]}`); }
    if (vues[0] !== 'table' && process.env.VIGNETTES) { const V = await p.evaluate(() => window.vignettes()); V.forEach((u, i) => fs.writeFileSync(path.join(process.env.VIGNETTES, vues[i].split(':')[0] + '.webp'), Buffer.from(u.split(',')[1], 'base64'))); }
    else if (vues[0] !== 'table') fs.writeFileSync(out, Buffer.from((await p.evaluate(() => window.planche())).split(',')[1], 'base64'));
  } catch (x) { e.push(String(x)); }
  for (const x of e) console.log('  ', x);
  console.log('ERREURS', e.length); await b.close(); srv.close(); process.exit(e.length ? 1 : 0);
})();
