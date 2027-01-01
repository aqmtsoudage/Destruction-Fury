// Banque de roches (guides/roches.md), jeu web : les modèles livrés, sur sable, neige et herbe, aux quatre niveaux.
// La page d'essai reprend le code du jeu (glbRead et le bloc « banque de roches » de docs/index.html), sans arène : chargement en
// quelques secondes. Pendant Godot : roches.gd (mêmes places, mêmes caméras, même soleil).
// Usage (racine du projet ; Playwright et Chromium installés, three r128 local) :
//   THREE_JS=/chemin/three.min.js node tools/regression/roches_web.js <qualités, ex. 0,1,2,3> <préfixe> [vues]
//   vues (liste à virgules) : « banque » (défaut, tous les modèles), « pres<n> » (modèle n de près), « loin<n> » (à 15 m),
//   « tour<n> » (modèle n à 0, 120 et 240 degrés)
//   SOLS=sable,neige,herbe : sols à montrer (tous par défaut) ; MOB=1 : profil téléphone ; LARG=960 : largeur des images ;
//   TEINTE=0.7,1.15,1.9 : essai d'une teinte d'arène (linéaire, multiplie la couleur de la roche).
// Sorties : <préfixe>_<sol>_q<q>_<vue>.png, une ligne par image (dessins, triangles), puis ERREURS n ; code 1 s'il y en a.
const { chromium } = require('playwright');
const fs = require('fs'), http = require('http'), path = require('path');
const docs = path.join(__dirname, '..', '..', 'docs'), qs = (process.argv[2] || '2').split(',').map(Number), pre = process.argv[3] || '/tmp/roches';
const vues = (process.argv[4] || 'banque').split(','), sols = (process.env.SOLS || 'sable,neige,herbe').split(','), L = +(process.env.LARG || 960), H = Math.round(L * 9 / 16);
const src = fs.readFileSync(path.join(docs, 'index.html'), 'utf8'), part = (a, b) => { const i = src.indexOf(a), j = src.indexOf(b, i); if (i < 0 || j < 0) throw Error('code introuvable : ' + a); return src.slice(i, j); };
const code = part('function glbRead(ab){', '\nconst CKP=') + '\n' + part('const ROC={', '/* habitacle modelé du véhicule');
const cat = JSON.parse(fs.readFileSync(path.join(docs, 'roches', 'roches.json'))), PL = { 1: [-14.5, -4], 7: [-9, -4], 3: [-5, -4], 6: [0, -4.5], 4: [5.2, -4], 8: [10.3, -4], 5: [15.8, -4], 2: [-10.5, 4], 9: [-2.5, 4], 10: [6, 4], 11: [9.2, 8], 12: [2, 9.5] }, nums = Object.keys(PL).map(Number); // places : les hauts derrière, les bas devant
// Sols : couleur sRGB, dépôt linéaire, quantité, pied ; soleil et ciel communs aux deux bancs.
const SOLS = { sable: { c: [0.74, 0.62, 0.46], depot: [0.5, 0.34, 0.18], dq: .4, pied: .9, hum: .3 }, neige: { c: [0.86, 0.89, 0.94], depot: [0.7, 0.76, 0.86], dq: .6, pied: .9, hum: 0 }, herbe: { c: [0.30, 0.36, 0.17], depot: [0.07, 0.1, 0.022], dq: .3, pied: .7, hum: .6 } };
// Vue de près : recul selon la taille du modèle.
const pres = (m, x, z) => { const d = 1.5 + 1.75 * Math.max(m.r, .8 * m.h); return [x - .52 * d, .35 + .5 * m.h, z + .855 * d, x, .42 * m.h, z]; };
if (process.env.TEINTE) for (const k in SOLS) SOLS[k].teinte = process.env.TEINTE.split(',').map(Number);
const page = `<!DOCTYPE html><body style="margin:0"><script src="/three.min.js"></script><script>
const QL=window.__q,HQ=QL>=2,MOB=window.__mob;
${code}
window.pret=(async()=>{const S=window.__sol,R=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});R.setSize(innerWidth,innerHeight);R.outputEncoding=THREE.sRGBEncoding;R.toneMapping=THREE.ACESFilmicToneMapping;R.toneMappingExposure=.72;R.shadowMap.enabled=true;R.shadowMap.type=THREE.PCFSoftShadowMap;document.body.appendChild(R.domElement);
const s=new THREE.Scene();s.background=new THREE.Color(.70,.80,.90).convertSRGBToLinear();s.fog=new THREE.Fog(s.background.getHex(),60,220);
s.add(new THREE.HemisphereLight(0xbcd2ee,0x8a7a66,.75));const l=new THREE.DirectionalLight(0xfff0d8,2.1);l.position.set(-34,34,26);l.castShadow=true;l.shadow.mapSize.set(2048,2048);Object.assign(l.shadow.camera,{left:-26,right:26,top:26,bottom:-26,near:1,far:120});l.shadow.bias=-.0006;l.shadow.normalBias=.03;s.add(l);
const g=new THREE.Mesh(new THREE.PlaneGeometry(400,400),new THREE.MeshStandardMaterial({color:new THREE.Color(...S.c).convertSRGBToLinear(),roughness:.95}));g.rotation.x=-Math.PI/2;g.receiveShadow=true;s.add(g);
const N=window.__n,pos={},cam=new THREE.PerspectiveCamera(42,innerWidth/innerHeight,.1,400);window.pos=pos;
for(const n of N){const[x,z]=window.__pl[n];pos[n]=[x,z];s.add(await roches(n,[[x,0,z,.4,1]],S))}
for(const n of window.__tour){for(let k=0;k<3;k++)s.add(await roches(n,[[(k-1)*8.5,0,60,k*2.0943951,1]],S))}
window.vue=(a)=>{cam.position.set(a[0],a[1],a[2]);cam.lookAt(a[3],a[4],a[5]);R.render(s,cam);return[R.info.render.calls,R.info.render.triangles]}})();
</script>`;
(async () => {
  const mime = { '.webp': 'image/webp', '.js': 'text/javascript', '.json': 'application/json' };
  const srv = http.createServer((rq, rs) => {
    const u = rq.url.split('?')[0]; if (u === '/') { rs.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' }); return rs.end(page); }
    const f = u === '/three.min.js' ? process.env.THREE_JS || '/tmp/furycheck/three.min.js' : path.join(docs, u);
    if (!fs.existsSync(f) || !path.resolve(f).startsWith(u === '/three.min.js' ? '/' : docs)) { rs.writeHead(404); return rs.end(); }
    rs.writeHead(200, { 'Content-Type': mime[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(rs);
  }); await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  let errs = 0;
  for (const q of qs) for (const sol of sols) {
    const p = await b.newPage({ viewport: { width: L, height: H } }), e = [];
    p.on('pageerror', x => e.push(x.message)); p.on('console', m => { if (m.type() === 'error' || /THREE|shader/i.test(m.text())) e.push(m.text().slice(0, 900)); });
    await p.addInitScript(o => Object.assign(window, o), { __q: q, __mob: process.env.MOB === '1', __sol: SOLS[sol], __n: nums, __pl: PL, __tour: vues.filter(v => v.startsWith('tour')).map(v => +v.slice(4)) });
    await p.goto(`http://127.0.0.1:${srv.address().port}/`); await p.evaluate(() => window.pret);
    for (const v of vues) {
      const n = +v.replace(/\D/g, ''), c = await p.evaluate(n => window.pos[n] || [0, 0], n), [x, z] = c;
      const a = v === 'banque' ? [0, 6.5, 24, 0, .3, 1.5] : v.startsWith('pres') ? pres(cat[n], x, z) : v.startsWith('loin') ? [x - 6, 2.2, z + 13.7, x, 1.6, z] : [0, 3, 78, 0, 1.6, 60];
      const r = await p.evaluate(a => window.vue(a), a); await p.screenshot({ path: `${pre}_${sol}_q${q}_${v}.png` });
      console.log(`IMAGE ${sol} q=${q} vue=${v} dessins=${r[0]} triangles=${r[1]}`);
    }
    for (const x of e) console.log('  ', x); errs += e.length; await p.close();
  }
  console.log('ERREURS', errs); await b.close(); srv.close(); process.exit(errs ? 1 : 0);
})();
