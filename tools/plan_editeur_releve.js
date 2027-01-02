// Relevé d'une arène dans le jeu web, pour l'éditeur de plan (docs/editeur/) : ce que seul le jeu sait calculer.
// Lancé par tools/gen_plan_editeur.py ; seul, pour un contrôle :
//   THREE_JS=/chemin/three.min.js node tools/plan_editeur_releve.js <arène> <dossier de sortie hors dépôt> [x0,x1,z0,z1]
// La page du jeu est chargée telle quelle, sans match. Sorties dans le dossier :
//   releve.json : limites, circuits des IA (RNG), liaisons (ND, LK), bâtiments, obstacles fixes, objets renversables, et trois
//                 grilles d'un mètre en base64 (int16 petit-boutiste) : bord (cm, enceinte), libre (cm, clr), depart (0 ou 1, startOk et startDir)
//   mobilier.json (« mobilier » à la place du numéro d'arène, pour tools/gen_banque_editeur.py) : triangles et couleurs de chaque objet renversable
//   dessus.png  : le décor vu de dessus par une caméra orthographique, x vers le haut, z vers la droite, 3 pixels par mètre
const { chromium } = require('playwright');
const fs = require('fs'), http = require('http'), path = require('path');
const arn = +process.argv[2] || 0, mob = process.argv[2] === 'mobilier', out = process.argv[3], cadre = process.argv[4] && process.argv[4].split(',').map(Number);
const DOCS = path.join(__dirname, '..', 'docs'), THREE_JS = process.env.THREE_JS || '/tmp/furycheck/three.min.js', PPM = 3;
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.svg': 'image/svg+xml' };
const LANCE = 'newMatch(true);requestAnimationFrame(loop);';

// Exécuté dans la page, avec accès aux variables du jeu.
function releve() {
  const b64 = a => { const u = new Uint8Array(a.buffer); let s = ''; for (let i = 0; i < u.length; i += 8192) s += String.fromCharCode(...u.subarray(i, i + 8192)); return btoa(s); };
  const nx = CLX * 2 + 1, nz = CLZ * 2 + 1, bord = new Int16Array(nx * nz), libre = new Int16Array(nx * nz), depart = new Int16Array(nx * nz), cm = v => Math.max(-32000, Math.min(32000, Math.round(v * 100)));
  mode = 'classic';
  for (let j = 0, k = 0; j < nz; j++) for (let i = 0; i < nx; i++, k++) { const x = i - CLX, z = j - CLZ; bord[k] = cm(sdfO(x, z)); libre[k] = cm(CLG[k]); depart[k] = Math.abs(x) <= AX && Math.abs(z) <= AZ && startOk(x, z) && startDir(x, z) !== null ? 1 : 0; }
  const R = A7 ? [CITY.ND, CITY.LK] : A10 ? [CT.ND, CT.LK] : A12 ? [VO.ND, VO.LK] : [[], []];
  const ray = k => FURN[k] ? FURN[k].r : k === 'cone' ? .25 : k === 'bale' ? .6 : .5;
  return { ax: AX, az: AZ, clx: CLX, clz: CLZ, circuits: RNG.map(r => r.map(p => p.map(v => +v.toFixed(2)))), noeuds: R[0], liaisons: R[1], batiments: cityB.map(b => b.p), obstacles: OBST.map(o => o.slice(0, 3)),
    objets: PLACE.map(p => [p[0], p[1], p[2], p[3] || 0, ray(p[0])]), bord: b64(bord), libre: b64(libre), depart: b64(depart) };
}
function mobilier() {
  const R = {}, met = (k, g, r, c) => { g = g.index ? g.toNonIndexed() : g; const p = g.attributes.position.array, q = g.attributes.color && g.attributes.color.array, P = [], C = []; for (let i = 0; i < p.length; i += 9) { for (let j = 0; j < 9; j++) P.push(+p[i + j].toFixed(3)); for (let j = 0; j < 3; j++) C.push(q ? +((q[i + j] + q[i + 3 + j] + q[i + 6 + j]) / 3).toFixed(3) : c[j]); } R[k] = { p: P, c: C, r }; };
  met('cone', propMeshes.cone.geometry, .25, [.72, .16, .03]); met('bale', propMeshes.bale.geometry, .6, [.5, .36, .12]);
  for (const k in FURN) if (FURN[k].parts) met(k, partsGeo(FURN[k].parts, FURN[k].h[1]), FURN[k].r);
  return R;
}
function dessus([x0, x1, z0, z1, ppm]) {
  const W = Math.round((z1 - z0) * ppm), H = Math.round((x1 - x0) * ppm), c = new THREE.OrthographicCamera((z0 - z1) / 2, (z1 - z0) / 2, (x1 - x0) / 2, (x0 - x1) / 2, 1, 1200);
  c.position.set((x0 + x1) / 2, 600, (z0 + z1) / 2); c.up.set(1, 0, 0); c.lookAt((x0 + x1) / 2, 0, (z0 + z1) / 2); c.updateMatrixWorld();
  if (typeof roofSet === 'function') roofSet(0);
  const f = scene.fog; Object.defineProperty(f, 'near', { get: () => 1e7, set() {} }); Object.defineProperty(f, 'far', { get: () => 1e8, set() {} }); if (sky) sky.visible = false;
  renderer.setPixelRatio(1); renderer.setSize(W, H, false); renderer.render(scene, c); renderer.render(scene, c); return renderer.domElement.toDataURL('image/png');
}
(async () => {
  const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]).replace(/^\/$/, '/index.html'), f = path.join(DOCS, u); if (!f.startsWith(DOCS) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
    let b = fs.readFileSync(f); if (u === '/index.html') { const s = b.toString(); if (!s.includes(LANCE)) throw Error('lancement du jeu introuvable dans docs/index.html'); b = s.replace(LANCE, 'window.__ev=s=>eval(s);'); }
    r.writeHead(200, { 'Content-Type': MIME[path.extname(f)] || 'application/octet-stream' }); r.end(b); });
  await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await (await b.newContext({ viewport: { width: 640, height: 360 } })).newPage(), err = [];
  p.on('pageerror', e => err.push(e.message));
  await p.route(/^(?!http:\/\/127).*/, r => r.request().url().includes('three.min.js') ? r.fulfill({ path: THREE_JS, contentType: 'text/javascript' }) : r.abort());
  await p.addInitScript(a => { let s = 4242; Math.random = () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
    const L = (k, v) => localStorage.setItem('bf_' + k, JSON.stringify(v)); L('qset', { mat: 3, res: 100, sh: 0, rf: 0, gr: 0, cr: 0, dc: 100, pt: 20, li: 0, tx: 1, lod: 1 }); L('arena', a); L('wx', 'clear'); L('night', false); L('mode', 'classic'); }, arn);
  await p.goto(`http://127.0.0.1:${srv.address().port}/`, { timeout: 120000 }); await p.waitForFunction(() => window.__ev, null, { timeout: 240000 });
  if (mob) { fs.writeFileSync(path.join(out, 'mobilier.json'), JSON.stringify(await p.evaluate(f => window.__ev('(' + f + ')')(), mobilier.toString()))); await b.close(); srv.close(); return; }
  const r = await p.evaluate(f => window.__ev('(' + f + ')')(), releve.toString());
  fs.writeFileSync(path.join(out, 'releve.json'), JSON.stringify(r));
  await p.waitForFunction("document.getElementById('ld').hidden && !document.getElementById('go').disabled", null, { timeout: 600000, polling: 300 });
  const q = cadre || [-r.ax - 40, r.ax + 40, -r.az - 40, r.az + 40], img = await p.evaluate(([f, q]) => window.__ev('(' + f + ')')(q), [dessus.toString(), [...q, PPM]]);
  fs.writeFileSync(path.join(out, 'dessus.png'), Buffer.from(img.split(',')[1], 'base64'));
  await b.close(); srv.close(); if (err.length) { console.error(err.join('\n')); process.exit(1); }
})().catch(e => { console.error('ECHEC', e.message); process.exit(1); });
