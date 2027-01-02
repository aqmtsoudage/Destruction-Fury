// Banque d'herbes et semoir, jeu web (guides/herbes.md). Pendant Godot : herbes.gd.
// Usage : THREE_JS=/chemin/three.min.js node herbes_web.js <épreuve> <arène> <qualité 0-3> [préfixe]
//   places : table CONTROLE (un cercle par arène) ; écrit <préfixe>_web_<arène>.json (plants gardés, refus) et vérifie
//            qu'aucun pied gardé n'est sur une zone interdite ; comparer ensuite avec herbes.gd (herbes_compare.py)
//   vues   : table BANC ; captures VUES='{"nom":[x,haut,z,X,haut,Z]}' (hauteurs au-dessus du sol), <préfixe>_<nom>.png
//   passe  : table BANC ; une voiture traverse les nappes, puis match suivant : plants couchés, puis relevés
//   temps  : table BANC ; image avec les plants de la banque, puis avec autant de touffes du jeu de même taille, en alternance
//   vide   : tables du dépôt ; aucun semis chargé ; dessins et triangles d'une image, à quelques voitures près d'un lancement à l'autre
// MOB=1 : profil téléphone. QX='{"tx":0}' : réglages forcés. DOCS : autre dossier docs. LARGEUR. Graine 4242.
// Rendu logiciel (SwiftShader) : temps valables en relatif seulement.
const E = process.env, { chromium } = require('playwright'), fs = require('fs'), http = require('http'), path = require('path'), os = require('os');
const { execFileSync } = require('child_process');
const [mode, A, Q, pre = '/tmp/herbes'] = [process.argv[2], +process.argv[3], +process.argv[4], process.argv[5]];
const W = +(E.LARGEUR || 640), H = Math.round(W * 9 / 16), root = path.resolve(E.DOCS || path.join(__dirname, '../../docs'));
let plans = null, ko = 0;
const ok = (n, v) => { if (!v) ko++; console.log(v ? 'OK   ' : 'ECHEC', n); };
if (mode !== 'vide') {
  plans = fs.mkdtempSync(path.join(os.tmpdir(), 'herbes_'));
  execFileSync('python3', [path.join(__dirname, '../herbes_plan.py'), '--banc', plans].concat(mode === 'places' ? ['--controle'] : []), { env: { ...E, PYTHONDONTWRITEBYTECODE: '1' } });
}
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.svg': 'image/svg+xml' };
const srv = http.createServer((rq, rs) => {
  const u = decodeURIComponent(rq.url.split('?')[0]).replace(/^\/$/, '/index.html'), f = plans && /plan_\d+\.bin$/.test(u) ? path.join(plans, path.basename(u)) : path.join(root, u);
  if (!fs.existsSync(f)) { rs.writeHead(404); return rs.end(); }
  rs.writeHead(200, { 'Content-Type': MIME[path.extname(f)] || 'application/octet-stream' });
  if (!f.endsWith('index.html')) return fs.createReadStream(f).pipe(rs);
  let s = fs.readFileSync(f, 'utf8');
  if (plans) s = s.replace(/const HB_PLAN=\{[^}]*\}/, `const HB_PLAN={${A}:'herbes/plan_${A}.bin'}`);
  rs.end(s.replace('window.__derby={', 'window.__R={get H(){return typeof HERBES==="undefined"?null:HERBES},get NFX(){return NFX},get scene(){return scene},THREE,tarFn,adf,hgt};window.__derby={')
    .replace('if(QS.fi)PFX();if(FXA)FXA();', 'window.__inf=Object.assign({},renderer.info.render);if(QS.fi)PFX();if(FXA)FXA();')
    .replace('renderer.shadowMap.enabled=true;', m => '{const r0=renderer.render,c0=renderer.compile;renderer.render=function(...a){if(window.__draw||this.getRenderTarget())return r0.apply(this,a)};renderer.compile=function(...a){if(window.__draw)return c0.apply(this,a)}}' + m));
});
(async () => {
  await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const ctx = await b.newContext({ viewport: { width: W, height: H } });
  await ctx.addInitScript(([q, arn, qx]) => {
    const set = (k, v) => localStorage.setItem('bf_' + k, JSON.stringify(v));
    const P = [{ mat: 0, res: 60, sh: 1, rf: 0, gr: 0, cr: 40, dc: 40, pt: 50, li: 0, tx: 0, lod: 3, al: 1, af: 2, fm: 50, dl: 1 }, { mat: 1, res: 100, sh: 3, rf: 0, gr: 0, cr: 80, dc: 70, pt: 75, li: 0, tx: 1, lod: 2, al: 2, af: 2, fm: 75, dl: 2 },
      { mat: 2, res: 100, sh: 5, rf: 1, gr: 70, cr: 100, dc: 100, pt: 100, li: 2, tx: 2, lod: 2, al: 2, af: 2, fm: 100, dl: 3 }, { mat: 3, res: 100, sh: 5, rf: 2, gr: 100, cr: 100, dc: 100, pt: 100, li: 2, tx: 3, lod: 1, al: 2, af: 3, fm: 100, dl: 4 }];
    set('qset', Object.assign({}, P[q], { ar: 0 }, qx)); set('arena', arn); set('mode', 'classic'); set('night', false); set('wx', 'clear'); set('cam', 0); set('opp', 7); set('type', arn === 10 || arn === 9 ? 'x4' : 'g1');
    let s = 4242; window.__seed = v => { s = v; }; Math.random = () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
    let vt = 0; window.__frames = 0; window.__draw = false;
    window.requestAnimationFrame = cb => setTimeout(() => { window.__frames++; vt += 1000 / 60; if (window.__hook) window.__hook(); cb(vt); }, 0);
  }, [Q, A, JSON.parse(E.QX || '{}')]);
  const p = await ctx.newPage(), errs = [];
  p.setDefaultTimeout(900000);
  p.on('pageerror', e => errs.push('PAGEERROR ' + e.message));
  p.on('console', m => { if (['error', 'warning'].includes(m.type()) && !/fonts|ERR_FAILED|GPU stall|willReadFrequently|AudioContext|favicon/.test(m.text())) errs.push(m.text().slice(0, 300)); });
  await p.route('**/*', r => { const u = r.request().url(); u.includes('three.min.js') ? r.fulfill({ body: fs.readFileSync(E.THREE_JS), contentType: 'application/javascript' }) : u.startsWith('http://127.0.0.1') ? r.continue() : r.abort(); });
  await p.goto(`http://127.0.0.1:${srv.address().port}/index.html${E.MOB === '1' ? '?mob=1' : ''}`);
  await p.waitForFunction("document.getElementById('ld').hidden && !document.getElementById('go').disabled", null, { polling: 300 });
  const match = async () => { await p.evaluate(() => { window.__old = window.__derby.player; window.__seed(4242); window.__derby.startGame(); }); await p.waitForFunction("window.__derby.player!==window.__old&&window.__derby.state==='play'", null, { polling: 100 }); };
  const frames = n => p.evaluate(n => new Promise(r => { const f0 = window.__frames, w = () => window.__frames >= f0 + n ? r() : setTimeout(w, 2); w(); }), n);
  await match();
  await p.evaluate(() => {
    const D = window.__derby;
    window.__put = (c, x, z, h, v) => { c.x = x; c.z = z; c.y = c.gP = D.hgt(x, z); c.h = h; c.vx = Math.sin(h) * v; c.vz = Math.cos(h) * v; c.vy = c.w = c.pit = c.rol = c.flip = 0; };
    window.__fige = () => { let k = 0; for (const c of D.cars) { window.__put(c, -60 + 17 * k++, -36, 0, 0); c.hold = true; } };
    window.__cam = c => { window.__hook = window.__fige; D.DBG.cam = [c[0], D.hgt(c[0], c[2]) + c[1], c[2], c[3], D.hgt(c[3], c[5]) + c[4], c[5]]; };
  });
  const semis = () => p.evaluate(() => { const h = window.__R.H; return h && { pret: h.pret, plants: h.P.length, refus: h.refus, caches: h.P.filter(q => q.cache).length, couches: h.P.filter(q => q.couche).length }; });
  if (mode === 'places') {
    const r = await p.evaluate(() => { const { H: h, tarFn, hgt, adf } = window.__R; return { refus: h.refus, mauvais: h.P.filter(q => h.interdit(q.x, q.z, q.rs * q.s * .5)).length, sol: h.P.filter(q => Math.abs(q.y + .03 - hgt(q.x, q.z)) > .01).length, P: h.P.map(q => [Math.round(q.x * 100), Math.round(q.z * 100), q.t, q.v, +q.s.toFixed(3), +q.y.toFixed(2)]) }; });
    fs.writeFileSync(`${pre}_web_${A}.json`, JSON.stringify(r));
    console.log(`arène ${A} : ${r.P.length} plants gardés, refus`, JSON.stringify(r.refus)); ok('tous posés sur le relief', !r.sol); if (A !== 6 && A !== 7) ok('aucun pied gardé en zone interdite', !r.mauvais);
  }
  if (mode === 'vues' || mode === 'vide') {
    const V = mode === 'vide' ? { fixe: [-20, 8, 30, 10, 0, -5] } : JSON.parse(E.VUES);
    for (const n in V) {
      await p.evaluate(c => window.__cam(c), V[n]); await frames(8);
      await p.evaluate(() => { const c = document.getElementById('gl'); for (const e of document.querySelectorAll('body *')) if (e !== c && !e.contains(c)) e.style.visibility = 'hidden'; window.__draw = true; }); await frames(3);
      if (mode === 'vues') await p.screenshot({ path: `${pre}_${n}.png` });
      console.log(n, 'dessins et triangles', JSON.stringify(await p.evaluate(() => [window.__inf.calls, window.__inf.triangles]))); await p.evaluate(() => { window.__draw = false; });
    }
    console.log('semis', JSON.stringify(await semis())); if (mode === 'vide') ok('aucun semis chargé', await semis() === null);
  }
  if (mode === 'passe') {
    const a = await semis();
    await p.evaluate(() => new Promise(r => { const P = window.__derby.player; let d = 0; P.hold = false; window.__hook = () => { let k = 0; for (const c of window.__derby.cars) if (c !== P) { window.__put(c, -60 + 17 * k++, -36, 0, 0); c.hold = true; } window.__put(P, -24 + d, 22, Math.PI / 2, 8); d += 8 / 60; if (d > 48) { window.__hook = null; r(); } }; }));
    const c = await semis(); // compté à la première image du nouveau match : ensuite les voitures des IA recouchent des plants
    await p.evaluate(() => { const old = window.__derby.player; window.__d0 = null; window.__hook = () => { if (window.__derby.player !== old) { window.__d0 = window.__R.H.P.filter(q => q.couche).length; window.__hook = null; } }; });
    await match(); const d = { couches: await p.evaluate(() => window.__d0) };
    console.log(JSON.stringify([a, c, d])); ok('plants couchés au passage', !a.couches && c.couches > 10); ok('relevés au match suivant', d.couches === 0);
  }
  if (mode === 'temps') {
    const r = await p.evaluate(async () => {
      const { H: h, NFX, scene, THREE } = window.__R, T = NFX.tufts.S[0], src = (T.m && T.m.isInstancedMesh ? T.m : Object.values(T).find(v => v && v.isInstancedMesh)) || null;
      if (!src) return { erreur: Object.keys(T).join() };
      const bb = new THREE.Box3().setFromBufferAttribute(src.geometry.attributes.position), t = new THREE.InstancedMesh(src.geometry, src.material, h.P.length), o = new THREE.Object3D();
      h.P.forEach((q, i) => { o.position.set(q.x, q.y, q.z); o.rotation.y = q.cap; o.scale.set(q.H * .8 / (bb.max.x - bb.min.x), q.H / bb.max.y, q.H * .8 / (bb.max.x - bb.min.x)); o.updateMatrix(); t.setMatrixAt(i, o.matrix); t.setColorAt(i, new THREE.Color(1, 1, 1)); }); t.frustumCulled = false; scene.add(t);
      window.__cam([0, 2.2, 40, 0, .3, 22]); const gl = document.getElementById('gl').getContext('webgl2'), px = new Uint8Array(4), wait = n => new Promise(r => { const f0 = window.__frames, w = () => window.__frames >= f0 + n ? r() : setTimeout(w, 1); w(); });
      const S = { banque: [], touffes: [], rien: [] }; window.__draw = true;
      const O = ['banque', 'touffes', 'rien'];
      for (let k = -1; k < 12; k++) for (let j = 0; j < 3; j++) { const n = O[(k + 1 + (k % 2 ? j : 2 - j)) % 3]; // ordre tournant
        t.visible = n === 'touffes'; for (const z of h.Z) z.a.scale.x = 1, z.a.material.visible = n === 'banque'; await wait(2); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
        const t0 = performance.now(); await wait(2); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); if (k >= 0) S[n].push((performance.now() - t0) / 2); }
      const med = a => [...a].sort((x, y) => x - y)[a.length >> 1]; return { ecart: med(S.banque.map((v, i) => v / S.touffes[i] - 1)), plants: h.P.length, banque: med(S.banque), touffes: med(S.touffes), rien: med(S.rien) };
    });
    console.log(JSON.stringify(r)); if (r.banque) ok(`banque contre touffes : ${(r.ecart * 100).toFixed(1)} % d'image (médiane des écarts par tour)`, r.ecart <= .03);
  }
  ok('aucune erreur', !errs.length); for (const e of new Set(errs)) console.log('  ', e);
  await b.close(); srv.close(); if (plans) fs.rmSync(plans, { recursive: true }); process.exit(ko ? 1 : 0);
})();
