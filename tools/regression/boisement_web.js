// Banque d'arbres et d'arbustes (guides/boisement.md), jeu web : des modèles posés dans une vraie arène, dans sa lumière.
// Usage : THREE_JS=/chemin/three.min.js node tools/regression/boisement_web.js vues|passe <arène> <qualité 0-3> [préfixe]
//   POSES='[[n,[[x,z,cap,échelle,variante,teinte],…],{depot,dq,pied,mousse,teinte}],…]' : modèles posés sur le relief
//   vues  : VUES='{"nom":[x,haut,z,X,haut,Z]}' (hauteurs au-dessus du sol) ; <préfixe>_<nom>.png, dessins et triangles
//           « …_contre » et « …_dos » : [x,z,recul,haut,haut visé], caméra face au soleil ou dos à lui, autour de (x, z)
//           une vue nommée « …_pres » force le maillage proche, « …_loin » la carte de loin
//   CARTES='[[x,z,échelle,case],…]' : arbres actuels du jeu (treeSet) posés à côté, pour comparer
//   temps : temps d'image de chaque lot de POSES, un seul visible à la fois, en alternance (TOURS) ; écarts donnés par rapport au premier lot
//           {lot:k} réunit plusieurs modèles dans le lot k (1, 2…) ; avec CARTES, les arbres actuels du jeu sont le lot 1, et POSES commence au lot 2
//   passe : une voiture traverse le premier arbuste posé ; il plie, se redresse à moitié, revient entier au match suivant
//   choc  : voiture lancée à 12 m/s sur chaque plante de POSES : un tronc l'arrête au bord de l'écorce, un arbuste la laisse passer et plie
//   cotes <fichier> : taille et triangles de chaque nœud, à comparer avec Godot (boisement.gd controle)
//   banc  : sans arène, en quelques secondes (code repris de docs/index.html) ; l'arène est ignorée, SOL=herbe|sable|neige, SOLEIL='x,y,z'
// NUIT=1, TEMPS=clear|rain|…, MOB=1 (profil téléphone), QX='{"tx":0}', LARGEUR, CHAMP (degrés), DOCS. Graine 4242. Rendu logiciel.
const E = process.env, { chromium } = require('playwright'), fs = require('fs'), http = require('http'), path = require('path');
const [mode, A, Q, pre = '/tmp/boisement'] = [process.argv[2], +process.argv[3], +process.argv[4], process.argv[5]];
const lit = s => JSON.parse(s.replace(/(^|[^\d])\.(\d)/g, '$10.$2')); // « .8 » accepté
const W = +(E.LARGEUR || 854), H = Math.round(W * 9 / 16), root = path.resolve(E.DOCS || path.join(__dirname, '../../docs')), POSES = lit(E.POSES || '[]');
let ko = 0; const ok = (n, v) => { if (!v) ko++; console.log(v ? 'OK   ' : 'ECHEC', n); };
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.svg': 'image/svg+xml' };
const srv = http.createServer((rq, rs) => {
  const f = path.join(root, decodeURIComponent(rq.url.split('?')[0]).replace(/^\/$/, '/index.html'));
  if (!fs.existsSync(f)) { rs.writeHead(404); return rs.end(); }
  rs.writeHead(200, { 'Content-Type': MIME[path.extname(f)] || 'application/octet-stream' });
  if (!f.endsWith('index.html')) return fs.createReadStream(f).pipe(rs);
  rs.end(fs.readFileSync(f, 'utf8').replace('window.__derby={', 'window.__treeSet=treeSet;window.__PILLARS=PILLARS;window.__derby={').replace('if(QS.fi)PFX();if(FXA)FXA();', 'window.__inf=Object.assign({},renderer.info.render);if(QS.fi)PFX();if(FXA)FXA();')
    .replace('renderer.shadowMap.enabled=true;', m => '{const r0=renderer.render,c0=renderer.compile;renderer.render=function(...a){if(window.__draw||this.getRenderTarget())return r0.apply(this,a)};renderer.compile=function(...a){if(window.__draw)return c0.apply(this,a)}}' + m));
});
const SOLS = { herbe: [.30, .36, .17], sable: [.74, .62, .46], neige: [.86, .89, .94] };
const banc = () => { const s = fs.readFileSync(path.join(root, 'index.html'), 'utf8'), part = (a, b) => { const i = s.indexOf(a), j = s.indexOf(b, i); if (i < 0 || j < 0) throw Error('code introuvable : ' + a); return s.slice(i, j); };
  return `<!DOCTYPE html><body style="margin:0"><script src="/three.min.js"></script><script>
const QL=${Q},HQ=QL>=2,LQ=!QL,MOB=${E.MOB === '1'},QR={al:2},CROWDU={uT:{value:2},uWd:{value:${E.VENT || .3}}},renderer=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true}),A2C=()=>true;
THREE.ShaderChunk.lights_pars_begin+='\\n#define ltD(i) directionalLights[i]\\n';
${part('function a2c(m){', '/* Arbres des lisières')}
${part('const BSYL=(', '/* habitacle modelé du véhicule')}
window.pret=(async()=>{const R=renderer;R.setSize(innerWidth,innerHeight);R.outputEncoding=THREE.sRGBEncoding;R.toneMapping=THREE.ACESFilmicToneMapping;R.toneMappingExposure=.8;R.shadowMap.enabled=true;R.shadowMap.type=THREE.PCFSoftShadowMap;document.body.appendChild(R.domElement);
const s=new THREE.Scene(),so=[${E.SOLEIL || '-30,34,24'}];s.background=new THREE.Color(.62,.74,.88).convertSRGBToLinear();s.fog=new THREE.Fog(s.background.getHex(),90,400);s.add(new THREE.HemisphereLight(0xbcd2ee,0x8a7a66,.8));
const l=new THREE.DirectionalLight(0xfff0d8,2.1);l.position.set(...so);l.castShadow=true;l.shadow.mapSize.set(2048,2048);Object.assign(l.shadow.camera,{left:-30,right:30,top:30,bottom:-30,near:1,far:140});l.shadow.bias=-.0006;l.shadow.normalBias=.03;s.add(l);
const g=new THREE.Mesh(new THREE.PlaneGeometry(800,800),new THREE.MeshStandardMaterial({color:new THREE.Color(${SOLS[E.SOL || 'herbe']}).convertSRGBToLinear(),roughness:.95}));g.rotation.x=-Math.PI/2;g.receiveShadow=true;s.add(g);
for(const[n,P,o]of ${JSON.stringify(POSES)})s.add(await boisement(n,P.map(q=>[q[0],0,q[1],q[2]||0,q[3]||1,q[4]||0,q[5]||1]),o||{}));
const cam=new THREE.PerspectiveCamera(${E.CHAMP || 50},innerWidth/innerHeight,.1,700),D0=BSYL.L.map(l=>l.D.clone());
window.vue=(a,f)=>{BSYL.L.forEach((l,i)=>f?l.D.set(...f):l.D.copy(D0[i]));cam.position.set(a[0],a[1],a[2]);cam.lookAt(a[3],a[4],a[5]);BSYL.ord(cam.position);R.render(s,cam);return[R.info.render.calls,R.info.render.triangles]}})();
</script>`; };
if (mode === 'cotes') { // boîtes et triangles de chaque nœud, lus comme le fait BSYL, pour boisement.gd controle ; argument : fichier de sortie
  const R = {};
  for (let n = 1; n <= 10; n++) {
    const b = fs.readFileSync(path.join(root, `boisement/bois_${String(n).padStart(2, '0')}.glb`)), jl = b.readUInt32LE(12), J = JSON.parse(b.toString('utf8', 20, 20 + jl)), o = 28 + jl, k = 1 / J.scenes[0].extras.pas; R[n] = {};
    for (const d of J.nodes) { const p = J.meshes[d.mesh].primitives[0], i = J.accessors[p.indices], a = J.bufferViews[J.accessors[p.attributes.POSITION].bufferView].byteOffset, m = [1e9, 1e9, 1e9], M = [-1e9, -1e9, -1e9]; for (let q = 0; q < i.count; q++) { const s = b.readUInt16LE(o + J.bufferViews[i.bufferView].byteOffset + q * 2); for (let c = 0; c < 3; c++) { const v = b.readInt16LE(o + a + s * 8 + c * 2) * k; m[c] = Math.min(m[c], v); M[c] = Math.max(M[c], v); } } R[n][d.name] = [...m, ...M, i.count / 3]; }
  }
  fs.writeFileSync(process.argv[3], JSON.stringify(R)); process.exit(0);
}
(async () => {
  await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const ctx = await b.newContext({ viewport: { width: W, height: H } });
  if (mode === 'banc') {
    const p = await ctx.newPage(), V = lit(E.VUES), e = [];
    p.on('pageerror', x => e.push(x.message)); p.on('console', m => { if (m.type() === 'error' || /THREE|shader/i.test(m.text())) e.push(m.text().slice(0, 1500)); });
    await p.route('**/*', r => { const u = new URL(r.request().url()).pathname; u === '/' ? r.fulfill({ body: banc(), contentType: 'text/html; charset=utf-8' }) : u === '/three.min.js' ? r.fulfill({ body: fs.readFileSync(E.THREE_JS), contentType: 'application/javascript' }) : r.continue(); });
    await p.goto(`http://127.0.0.1:${srv.address().port}/`); await p.evaluate(() => window.pret).catch(x => e.push(x.message));
    if (e.length) { console.log(e.join('\n')); process.exit(1); }
    for (const n in V) { const r = await p.evaluate(([a, f]) => window.vue(a, f), [V[n], /_pres$/.test(n) ? [900, 999] : /_loin$/.test(n) ? [.01, .02] : 0]); await p.screenshot({ path: `${pre}_${n}.png` }); console.log(n, 'dessins et triangles', JSON.stringify(r)); }
    for (const x of new Set(e)) console.log(x); ok('aucune erreur', !e.length); await b.close(); srv.close(); process.exit(ko ? 1 : 0);
  }
  await ctx.addInitScript(([q, arn, qx, nuit, tps]) => {
    const set = (k, v) => localStorage.setItem('bf_' + k, JSON.stringify(v));
    const P = [{ mat: 0, res: 60, sh: 1, rf: 0, gr: 0, cr: 40, dc: 40, pt: 50, li: 0, tx: 0, lod: 3, al: 1, af: 2, fm: 50, dl: 1 }, { mat: 1, res: 100, sh: 3, rf: 0, gr: 0, cr: 80, dc: 70, pt: 75, li: 0, tx: 1, lod: 2, al: 2, af: 2, fm: 75, dl: 2 },
      { mat: 2, res: 100, sh: 5, rf: 1, gr: 70, cr: 100, dc: 100, pt: 100, li: 2, tx: 2, lod: 2, al: 2, af: 2, fm: 100, dl: 3 }, { mat: 3, res: 100, sh: 5, rf: 2, gr: 100, cr: 100, dc: 100, pt: 100, li: 2, tx: 3, lod: 1, al: 2, af: 3, fm: 100, dl: 4 }];
    set('qset', Object.assign({}, P[q], { ar: 0 }, qx)); set('arena', arn); set('mode', 'classic'); set('night', nuit); set('wx', tps); set('cam', 0); set('opp', 7); set('type', arn === 10 || arn === 9 ? 'x4' : 'g1');
    let s = 4242; window.__seed = v => { s = v; }; Math.random = () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
    let vt = 0; window.__frames = 0; window.__draw = false;
    window.requestAnimationFrame = cb => setTimeout(() => { window.__frames++; vt += 1000 / 60; if (window.__hook) window.__hook(); cb(vt); }, 0);
  }, [Q, A, JSON.parse(E.QX || '{}'), E.NUIT === '1', E.TEMPS || 'clear']);
  const p = await ctx.newPage(), errs = []; p.setDefaultTimeout(900000);
  p.on('pageerror', e => { errs.push('PAGEERROR ' + e.message); if (!p.__pret) { console.log(errs.join('\n')); process.exit(1); } });
  p.on('console', m => { if (['error', 'warning'].includes(m.type()) && !/fonts|ERR_FAILED|GPU stall|willReadFrequently|AudioContext|favicon/.test(m.text())) errs.push(m.text().slice(0, 900)); });
  await p.route('**/*', r => { const u = r.request().url(); u.includes('three.min.js') ? r.fulfill({ body: fs.readFileSync(E.THREE_JS), contentType: 'application/javascript' }) : u.startsWith('http://127.0.0.1') ? r.continue() : r.abort(); });
  await p.goto(`http://127.0.0.1:${srv.address().port}/index.html${E.MOB === '1' ? '?mob=1' : ''}`);
  await p.waitForFunction("document.getElementById('ld').hidden && !document.getElementById('go').disabled", null, { polling: 300 });
  const match = async () => { await p.evaluate(() => { window.__old = window.__derby.player; window.__seed(4242); window.__derby.startGame(); }); await p.waitForFunction("window.__derby.player!==window.__old&&window.__derby.state==='play'", null, { polling: 100 }); };
  const frames = n => p.evaluate(n => new Promise(r => { const f0 = window.__frames, w = () => window.__frames >= f0 + n ? r() : setTimeout(w, 2); w(); }), n);
  await match(); p.__pret = true;
  await p.evaluate(async ([POSES, champ, cartes]) => {
    const D = window.__derby;
    window.__put = (c, x, z, h, v) => { c.x = x; c.z = z; c.y = c.gP = D.hgt(x, z); c.h = h; c.vx = Math.sin(h) * v; c.vz = Math.cos(h) * v; c.vy = c.w = c.pit = c.rol = c.flip = 0; };
    window.__fige = () => { let k = 0; for (const c of D.cars) { window.__put(c, -60 + 17 * k++, -36, 0, 0); c.hold = true; } };
    window.__vue = (c, s) => { let l; D.scene.traverse(o => { if (o.isDirectionalLight && (!l || o.intensity > l.intensity)) l = o; }); const a = l.position.x - l.target.position.x, b = l.position.z - l.target.position.z, r = s * c[2] / Math.hypot(a, b); return [c[0] + a * r, c[3], c[1] + b * r, c[0], c[4], c[1]]; };
    window.__cam = c => { window.__hook = window.__fige; if (champ) { D.camera.fov = champ; D.camera.updateProjectionMatrix(); } D.DBG.cam = [c[0], D.hgt(c[0], c[2]) + c[1], c[2], c[3], D.hgt(c[3], c[5]) + c[4], c[5]]; };
    window.__lots = [];
    for (const [n, P, o] of POSES) { const g = await D.boisement(n, P.map(q => [q[0], D.hgt(q[0], q[1]), q[1], q[2] || 0, q[3] || 1, q[4] || 0, q[5] || 1]), o || {}); D.scene.add(g); g.__lot = o && o.lot || window.__lots.length + 1; window.__lots.push(g); }
    if (cartes.length) { const a = new Set(D.scene.children); window.__treeSet(cartes.map(c => [c[0], D.hgt(c[0], c[1]), c[1], c[2], c[3], .4])); for (const g of D.scene.children) if (!a.has(g)) { g.__lot = 1; window.__lots.push(g); } }
    window.__D0 = D.BSYL ? D.BSYL.L.map(l => l.D.clone()) : []; // absent de la version d'avant la banque (DOCS)
  }, [POSES, +(E.CHAMP || 0), lit(E.CARTES || '[]')]);
  if (mode === 'vues') {
    const V = lit(E.VUES);
    for (const n in V) {
      await p.evaluate(([c, f, s]) => { window.__cam(s ? window.__vue(c, s) : c); (window.__derby.BSYL || { L: [] }).L.forEach((l, i) => f ? l.D.set(...f) : l.D.copy(window.__D0[i])); }, [V[n], /_pres$/.test(n) ? [900, 999] : /_loin$/.test(n) ? [.01, .02] : 0, /_contre$/.test(n) ? -1 : /_dos$/.test(n) ? 1 : 0]); await frames(8);
      await p.evaluate(() => { const c = document.getElementById('gl'); for (const e of document.querySelectorAll('body *')) if (e !== c && !e.contains(c)) e.style.visibility = 'hidden'; window.__draw = true; }); await frames(3);
      await p.screenshot({ path: `${pre}_${n}.png` });
      console.log(n, 'dessins et triangles', JSON.stringify(await p.evaluate(() => [window.__inf.calls, window.__inf.triangles]))); await p.evaluate(() => { window.__draw = false; });
    }
  }
  if (mode === 'temps') {
    const V = lit(E.VUES), N = await p.evaluate(() => Math.max(...window.__lots.map(g => g.__lot))), med = l => l.slice().sort((x, y) => x - y)[l.length >> 1];
    for (const n in V) {
      const T = [...Array(N + 1)].map(() => []);
      await p.evaluate(c => { window.__cam(c); window.__draw = true; }, V[n]); await frames(4);
      for (let k = 0; k < +(E.TOURS || 9); k++) for (let j = 0; j <= N; j++) {
        const i = k % 2 ? N - j : j;
        T[i].push(await p.evaluate(async i => {
          const D = window.__derby, g = document.getElementById('gl'), c = g.getContext('webgl2') || g.getContext('webgl'), fin = () => c.readPixels(0, 0, 1, 1, c.RGBA, c.UNSIGNED_BYTE, new Uint8Array(4)), att = n => new Promise(r => { const f = window.__frames, w = () => window.__frames >= f + n ? r() : setTimeout(w, 0); w(); });
          window.__lots.forEach(g => { g.visible = g.__lot === i; }); await att(2); fin(); const t = performance.now(); await att(3); fin(); return (performance.now() - t) / 3;
        }, i));
      }
      const bas = T.map(l => Math.min(...l)); console.log(n, 'minimum par lot (le moins bruité)', bas.map(x => x.toFixed(1)).join(' '), '|', bas.slice(1).map(x => ((x / bas[1] - 1) * 100).toFixed(1) + ' %').join(' '));
      const m = T.map(med); console.log(n, 'ms par image, sans arbre', m[0].toFixed(1), '| lots', m.slice(1).map(x => `${x.toFixed(1)} (${((x / m[1] - 1) * 100).toFixed(1)} %)`).join(' '));
      await p.evaluate(() => { window.__draw = false; });
    }
  }
  if (mode === 'choc') {
    const R = await p.evaluate(async POSES => {
      const D = window.__derby, c = D.player, R = [];
      for (const [n, P] of POSES) {
        const L = P.map(q => [q[0], D.hgt(q[0], q[1]), q[1], q[2] || 0, q[3] || 1, q[4] || 0]), T = await D.BSYL.troncs(n, L); window.__PILLARS.push(...T);
        for (const [i, q] of L.entries()) {
          const r = T[i] ? T[i][3] : 0, b = D.BSYL.B.find(b => b.x === q[0] && b.z === q[2]); let d = 99, fin = 0, pli = 0, k = 0;
          await new Promise(ok => { window.__hook = () => { let j = 0; for (const o of D.cars) if (o !== c) { window.__put(o, -60 + 17 * j++, -36, 0, 0); o.hold = true; } if (!k) { window.__put(c, q[0] - 9, q[2], Math.PI / 2, 12); c.hold = false; } D.BSYL.ord({ x: q[0], y: q[1] + 3, z: q[2] + 9 }); d = Math.min(d, Math.hypot(q[0] - c.x, q[2] - c.z)); fin = c.x - q[0]; if (b) pli = Math.max(pli, b.a); if (++k > 110) { window.__hook = null; ok(); } }; });
          R.push({ n, v: q[5], r, d: +(d - c.hf).toFixed(2), fin: +fin.toFixed(1), pli: +pli.toFixed(2) });
        }
      }
      return R;
    }, POSES);
    for (const q of R) ok(`modèle ${q.n} forme ${q.v} : ` + (q.r ? `avant de la voiture à ${q.d} m de l'axe, écorce à ${q.r} m` : `traversé, arrivée ${q.fin} m plus loin, pli ${q.pli}`), q.r ? q.fin < 0 && Math.abs(q.d - q.r) < .45 : q.fin > 2 && q.pli > 1);
  }
  if (mode === 'passe') {
    const etat = () => p.evaluate(() => window.__derby.BSYL.B.map(q => +q.a.toFixed(3)));
    const a = await etat(), m = await p.evaluate(() => new Promise(r => { const D = window.__derby, P = D.player, b = D.BSYL.B[0]; let d = -7, mx = 0; P.hold = false; window.__hook = () => { let k = 0; for (const c of D.cars) if (c !== P) { window.__put(c, -60 + 17 * k++, -36, 0, 0); c.hold = true; } if (d < 7) window.__put(P, b.x + d, b.z, Math.PI / 2, 8); else window.__put(P, b.x + 7, b.z, Math.PI / 2, 0); D.BSYL.ord({ x: b.x, y: b.y + 3, z: b.z + 9 });/* le pli avance à chaque image dessinée : appelé ici sans dessiner */ d += 8 / 60; mx = Math.max(mx, b.a); if (d > 30) { window.__hook = null; r(+mx.toFixed(3)); } }; }));
    const c = await etat(); await match(); const d = await etat();
    console.log('pli', a[0], 'au passage', m, 'après', c[0], 'match suivant', d[0]);
    ok('droit au départ', a[0] === 0); ok('plié au passage', m > 1); ok('redressé à moitié', c[0] > .45 && c[0] < .75); ok('entier au match suivant', d[0] === 0);
  }
  for (const e of [...new Set(errs)]) console.log(e); ok('aucune erreur', !errs.length);
  await b.close(); srv.close(); process.exit(ko ? 1 : 0);
})();
