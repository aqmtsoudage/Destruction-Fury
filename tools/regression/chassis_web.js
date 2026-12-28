// Châssis commun (underbody) et plancher de l'habitacle (web) : rien du châssis ne doit passer au-dessus du plancher.
// node tools/regression/chassis_web.js [ids=ht,mv|tous] [q=1|3] [docs=/chemin/docs] [three=/chemin/three.min.js] [out=/chemin/points.jsonl]
// Colonnes verticales tous les 3 cm sur la longueur des portières : première face touchée en descendant depuis mi-hauteur de portière.
// « châssis » : part des colonnes où c'est le châssis commun ; « dépasse » : hauteur au-dessus de la surface du dessous, médiane et maximum.
// out : hauteurs du plancher et du châssis, pour régler UBMAX (docs/index.html) et UB_MAX (car_extras.gd).
// Écart au-delà de 1 % des colonnes et 1 cm. mx et ct : benne et citerne posées sur le châssis, pas un habitacle. Code de sortie 1 si écart.
const fs = require('fs'), path = require('path'), http = require('http');
const { chromium } = require('playwright');
const A = Object.fromEntries(process.argv.slice(2).map(a => a.split('=')));
const DOCS = A.docs || path.join(__dirname, '..', '..', 'docs'), Q = +(A.q || 1);
const MIME = { html: 'text/html', json: 'application/json', jpg: 'image/jpeg', png: 'image/png', webp: 'image/webp', js: 'text/javascript' };
const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]).replace(/^\/$/, '/index.html'); fs.readFile(path.join(DOCS, u), (e, b) => {
  if (e) { r.writeHead(404); r.end(); return }
  if (u === '/index.html') b = Buffer.from(b.toString().replace('newMatch(true);requestAnimationFrame(loop);', '{const r=renderer.render.bind(renderer);renderer.render=(s,c)=>{if(window.__draw)r(s,c)};renderer.compile=()=>{}}newMatch(true);requestAnimationFrame(loop);window.__ev=s=>eval(s);'));
  r.writeHead(200, { 'Content-Type': MIME[u.split('.').pop()] || 'application/octet-stream' }); r.end(b) }) });

// Exécuté dans la page, avec accès aux variables du jeu.
function scan([id]) {
  Math.random = (s => () => (s = (s * 16807) % 2147483647) / 2147483647)(4242); const K = 1 / VSC;
  const c = new Car(id, { name: 'x', liv: { base: TYPES[id].col, t: 0, c2: 0, c3: 0 }, num: 7, cargo: 0xd2cab6 }); cars.push(c); c.x = c.z = 0; c.h = 0; c.y = c.gP = hgt(0, 0); c.hold = true; focusCar = c; for (let i = 0; i < 2; i++) { simT += .016; c.vis(.016) }
  const V = c.pV, inv = new THREE.Matrix4(), G = new Map(), S = []; c.root.updateMatrixWorld(true); inv.copy(c.tilt.matrixWorld).invert(); V.groups.forEach((g, i) => { const J = vGeoJ(V, i); let r; do r = J.next(); while (!r.done); G.set(r.value, i) });
  c.root.traverse(q => { if (!q.isMesh || q.userData.lot || q.userData.corn || q.isInstancedMesh || q === c.blob) return; for (let o = q; o; o = o.parent) { if (!o.visible) return; if (o === c.root) break }
    const g = q.geometry, P = g.attributes.position, mt = Array.isArray(q.material) ? q.material[0] : q.material, M = new THREE.Matrix4().multiplyMatrices(inv, q.matrixWorld), e = new THREE.Vector3(), X = new Float32Array(P.count * 3); for (let i = 0; i < P.count; i++) { e.fromBufferAttribute(P, i).applyMatrix4(M); X.set([e.x, e.y, e.z], i * 3) }
    let gi = q.userData.gi; if (gi === undefined) gi = G.get(g); const gr = V.groups[gi], pc = c.parts.find(p => p.me === q || p.m === q), wh = c.wheels.some(w => { let o = q; while (o) { if (o === w.piv) return true; o = o.parent } }); if (wh) return;
    const n = q.geometry === UBG[id] ? 'ub' : gr ? gr.k + ':' + gr.key + '/' + gr.mat : gi !== undefined ? String(gi) : c.def.includes(q) ? 'def' : pc ? 'part:' + pc.key : '?'; if (mt.transparent || gr && gr.mat === 'glass') return; S.push({ n, X, I: g.index ? g.index.array : null, lo: pc && pc.lo ? pc.lo.k : pc ? pc.key : '' }) });
  // zone : longueur des portières (sinon milieu de caisse)
  let z0 = 9, z1 = -9, y1 = -9, yb = 9; for (const s of S) if (/door|slide/i.test(s.lo)) for (let i = 0; i < s.X.length; i += 3) { z0 = Math.min(z0, s.X[i + 2]); z1 = Math.max(z1, s.X[i + 2]); y1 = Math.max(y1, s.X[i + 1]); yb = Math.min(yb, s.X[i + 1]) }
  const T = c.T; if (z0 > z1) { z0 = -T.L * .15; z1 = T.L * .15; yb = T.ride; y1 = T.ride + T.H + T.cabH } z0 += .08; z1 -= .08; const x1 = T.W / 2 - .2, yS = yb + (y1 - yb) * .5, D = .03, nx = Math.floor(2 * x1 / D), nz = Math.floor((z1 - z0) / D), col = Array.from({ length: nx * nz }, () => []);
  S.forEach((s, si) => { const n = s.I ? s.I.length : s.X.length / 3, f = i => (s.I ? s.I[i] : i) * 3; for (let i = 0; i < n; i += 3) { const a = f(i), b = f(i + 1), d = f(i + 2), X = s.X, x = [X[a], X[b], X[d]], z = [X[a + 2], X[b + 2], X[d + 2]], y = [X[a + 1], X[b + 1], X[d + 1]], den = (z[1] - z[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (z[0] - z[2]); if (Math.abs(den) < 1e-9) continue;
    const i0 = Math.max(0, Math.ceil((Math.min(...x) + x1) / D - .5)), i1 = Math.min(nx - 1, Math.floor((Math.max(...x) + x1) / D - .5)), k0 = Math.max(0, Math.ceil((Math.min(...z) - z0) / D - .5)), k1 = Math.min(nz - 1, Math.floor((Math.max(...z) - z0) / D - .5));
    for (let u = i0; u <= i1; u++) for (let k = k0; k <= k1; k++) { const px = -x1 + (u + .5) * D, pz = z0 + (k + .5) * D, l = ((z[1] - z[2]) * (px - x[2]) + (x[2] - x[1]) * (pz - z[2])) / den, m = ((z[2] - z[0]) * (px - x[2]) + (x[0] - x[2]) * (pz - z[2])) / den; if (l < 0 || m < 0 || l + m > 1) continue; const h = l * y[0] + m * y[1] + (1 - l - m) * y[2]; if (h <= yS) col[k * nx + u].push([h, si]) } } });
  const pts = []; let tot = 0, ub = 0, vide = 0, sous = {}, dep = [], ztop = []; col.forEach((L, i) => L.i = i); for (const L of col) { tot++; L.sort((a, b) => b[0] - a[0]); if (!L.length) { vide++; continue } if (S[L[0][1]].n !== 'ub') continue; ub++; const r = L.find(q => S[q[1]].n !== 'ub'); const n = r ? S[r[1]].n : 'rien'; sous[n] = (sous[n] || 0) + 1; if (r) dep.push((L[0][0] - r[0]) * 100); ztop.push(L[0][0]); if (r) { const i = L.i; pts.push([z0 + ((i / nx | 0) + .5) * D, -x1 + (i % nx + .5) * D, r[0], L[0][0]]) } }
  dep.sort((a, b) => a - b); carDrop(c); cars.splice(cars.indexOf(c), 1); const int = S.some(s => /^int/.test(s.n));
  return { pts, z0, z1, nub: S.filter(s => s.n === 'ub').length, id, tot, ub: ub / tot * 100, vide: vide / tot * 100, med: dep[dep.length >> 1] || 0, max: dep[dep.length - 1] || 0, int, own: V.groups.some(g => g.key === 'cell') ? 'cell' : V.tient ? 'tient' : '', sous: Object.entries(sous).sort((a, b) => b[1] - a[1]).slice(0, 3).map(([k, v]) => k + ' ' + Math.round(v / tot * 100)).join(', ') } }
(async () => {
  await new Promise(r => srv.listen(0, r)); const br = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }); const pg = await (await br.newContext({ viewport: { width: 320, height: 200 } })).newPage();
  await pg.route(/^(?!http:\/\/127).*/, r => r.abort()); if (A.three) await pg.route('**/three.min.js', r => r.fulfill({ path: A.three, contentType: 'text/javascript' })); pg.on('pageerror', e => console.log('ERREUR page', e.message));
  await pg.addInitScript(q => { localStorage.setItem('bf_qset', JSON.stringify({ mat: q, res: 60, sh: 1, rf: 0, gr: 0, cr: 40, dc: 40, pt: 50, li: 0, tx: 1, lod: 3 })); localStorage.setItem('bf_arena', '0'); localStorage.setItem('bf_night', 'false'); localStorage.setItem('bf_wx', '"clear"') }, Q);
  await pg.goto('http://127.0.0.1:' + srv.address().port + '/', { timeout: 120000 }); const ev = (fn, arg) => pg.evaluate(([f, a]) => window.__ev('(' + f + ')')(a), [fn.toString(), arg]);
  await pg.waitForFunction(() => window.__ev && window.__ev('cars.length>0&&state!=="load"'), null, { timeout: 120000 }); await ev(() => Promise.all([VEHP, CKP]).then(() => { clearMatch(); state = 'pause'; return 0 }));
  const ids = A.ids && A.ids !== 'tous' ? A.ids.split(',') : await ev(() => Object.keys(TYPES)); let n = 0;
  for (const id of ids) { try { await ev(id => vehNeed([id]).then(() => 0), id); const r = await ev(scan, [id]); const ko = r.ub > 1 && r.med > 1 && !/^(mx|ct)$/.test(id); if (ko) n++; if (A.out) fs.appendFileSync(A.out, JSON.stringify({ id, q: Q, ub: r.ub, z: [r.z0, r.z1], pts: r.pts }) + '\n'); console.log(id, 'q' + Q, 'châssis', r.ub.toFixed(1) + '%', 'vide', r.vide.toFixed(0) + '%', 'dépasse cm', r.med.toFixed(1), r.max.toFixed(1), r.int ? 'int' : '-', r.own || '-', '|', r.sous, ko ? 'ÉCART' : 'ok') } catch (e) { n++; console.log(id, 'ERREUR', String(e).slice(0, 200)) } }
  console.log('FIN', ids.length, 'véhicules,', n, 'écart(s)'); await br.close(); srv.close(); process.exit(n ? 1 : 0) })().catch(e => { console.log(String(e.stack).slice(0, 900)); process.exit(1) });
