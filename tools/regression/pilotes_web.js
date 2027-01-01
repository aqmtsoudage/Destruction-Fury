// Banque de pilotes (docs/pilotes, guides/pilotes.md), version web. Mêmes contrôles que pilotes.gd.
// node tools/regression/pilotes_web.js [ids=p01,p06] [veh=g1,pk,tr,o2] [three=/chemin/three.min.js] [browser=/chemin/chrome]
//   image=sortie.png [vue=pied|visage] [L=1920] [H=1080] : une planche des pilotes, trois tenues si tenues=1
//   image=sortie.png vue=volant [veh=g1,pk,tr,o2] : un pilote différent par véhicule, à travers le pare-brise
//   perf=1 [tel=1] [n=40] : 8 voitures, pilotes de la banque contre pilote actuel, images mesurées en alternance (High ; tel=1 : xHigh, profil téléphone)
// Contrôles : budgets et poids des fichiers, normales, poids des os, enveloppe de pilote.glb (casque et épaules à 2 cm près),
// chaque niveau chargé et affiché, trois tenues sans nouvelle texture, rien de chargé avant la demande ; dans chaque véhicule,
// casque sous le toit, gants à la place des anciens, pieds pas plus bas que les anciens. Code de sortie 1 au premier écart.
const fs = require('fs'), path = require('path'), http = require('http');
const { chromium, devices } = require('playwright');
const A = Object.fromEntries(process.argv.slice(2).map(a => a.split('='))), DOCS = path.join(__dirname, '..', '..', 'docs');
const IDS = (A.ids || 'p01,p02,p03,p04,p05,p06').split(','), VEH_ = (A.veh || 'g1,pk,tr,o2').split(','), L = +(A.L || 1920), H = +(A.H || 1080), TEL = !!A.tel;
const MIME = { html: 'text/html', json: 'application/json', jpg: 'image/jpeg', png: 'image/png', webp: 'image/webp', js: 'text/javascript' };
const vus = [], ko = [];
const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]).replace(/^\/$/, '/index.html'); if (/pilotes\//.test(u)) vus.push(u); fs.readFile(path.join(DOCS, u), (e, b) => {
  if (e) { if (!/favicon/.test(u)) ko.push('fichier absent : ' + u); r.writeHead(404); r.end(); return }
  if (u === '/index.html') b = Buffer.from(b.toString().replace('newMatch(true);requestAnimationFrame(loop);', 'window.__rr=renderer.render.bind(renderer);renderer.render=()=>{};newMatch(true);window.__ev=s=>eval(s);'));
  r.writeHead(200, { 'Content-Type': MIME[u.split('.').pop()] || 'application/octet-stream' }); r.end(b) }) });

// ---------------------------------------------------------------- fichiers, sans navigateur
function lit(f) { const b = fs.readFileSync(f), n = b.readUInt32LE(12), J = JSON.parse(b.slice(20, 20 + n)), M = [];
  const acc = i => { const a = J.accessors[i], v = J.bufferViews[a.bufferView], c = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 }[a.type], K = { 5126: Float32Array, 5125: Uint32Array, 5123: Uint16Array, 5121: Uint8Array }[a.componentType], o = 28 + n + (v.byteOffset || 0) + (a.byteOffset || 0); return new K(b.buffer.slice(b.byteOffset + o, b.byteOffset + o + a.count * c * K.BYTES_PER_ELEMENT)) };
  for (const d of J.nodes) if (d.mesh !== undefined) for (const p of J.meshes[d.mesh].primitives) M.push({ n: d.name, P: acc(p.attributes.POSITION), N: acc(p.attributes.NORMAL), W: p.attributes.WEIGHTS_0 === undefined ? null : acc(p.attributes.WEIGHTS_0), I: acc(p.indices) });
  return { J, M, o: b.length } }
// écart d'un point à l'enveloppe des anciens points, par directions de support (le plus grand dépassement sur 600 directions)
const DIR = [...Array(600)].map((_, i) => { const y = 1 - 2 * (i + .5) / 600, r = Math.sqrt(1 - y * y), a = i * 2.399963; return [r * Math.cos(a), y, r * Math.sin(a)] });
const sup = L => DIR.map(d => { let m = -9; for (const P of L) for (let i = 0; i < P.length; i += 3) m = Math.max(m, P[i] * d[0] + P[i + 1] * d[1] + P[i + 2] * d[2]); return m });
const sort = (S, L, ok) => { let w = -9; DIR.forEach((d, k) => { for (const P of L) for (let i = 0; i < P.length; i += 3) if (!ok || ok(P[i], P[i + 1], P[i + 2])) w = Math.max(w, P[i] * d[0] + P[i + 1] * d[1] + P[i + 2] * d[2] - S[k]) }); return w * 1000 };
function fichiers() {
  const old = lit(path.join(DOCS, 'veh', 'pilote.glb')), g = (F, ...n) => F.M.filter(m => n.includes(m.n)).map(m => m.P), sT = sup(g(old, 'tete')), sE = sup(g(old, 'buste', 'bras')), LIM = { assis: [15000, 5000, 1500], pied: [40000], pied_tel: [15000], assis_tel: [0, 0, 1500] };
  for (const id of IDS) { const R = [];
    for (const v in LIM) { const f = path.join(DOCS, 'pilotes', `${id}_${v}.glb`); if (!fs.existsSync(f)) { ko.push('absent : ' + f); continue } const F = lit(f), T = (s) => F.M.filter(m => v.startsWith('pied') || (s ? m.n.endsWith(s) : !m.n.includes('_'))).reduce((a, m) => a + m.I.length / 3, 0);
      if (F.o > 3e6) ko.push(`${id}_${v} : ${F.o} octets`); if (F.J.materials.length > 2) ko.push(`${id}_${v} : ${F.J.materials.length} matières`);
      const t = LIM[v].map((_, i) => T(['', '_1', '_2'][i])); t.forEach((n, i) => { if (n > LIM[v][i] || (LIM[v][i] && n < LIM[v][i] * .8)) ko.push(`${id}_${v} niveau ${i} : ${n} triangles pour ${LIM[v][i]}`) });
      for (const m of F.M) { for (let i = 0; i < m.N.length; i += 3) { const l = Math.hypot(m.N[i], m.N[i + 1], m.N[i + 2]); if (!(l > .98 && l < 1.02)) { ko.push(`${id}_${v} ${m.n} : normale ${l}`); break } } for (const x of m.P) if (!isFinite(x)) { ko.push(`${id}_${v} ${m.n} : sommet invalide`); break }
        if (m.W && v.startsWith('pied')) for (let i = 0; i < m.W.length; i += 4) { const s = m.W[i] + m.W[i + 1] + m.W[i + 2] + m.W[i + 3]; if (Math.abs(s - 255) > 2) { ko.push(`${id}_${v} : poids ${s}`); break } } }
      if (v === 'assis') { const c = [], e = []; for (const s of ['', '_1', '_2']) { c.push(sort(sT, g(F, 'tete' + s))); e.push(sort(sE, g(F, 'buste' + s, 'bras' + s), (x, y, z) => y > -.33 && y < -.17 && z < .12)) } if (Math.max(...c) > 20) ko.push(`${id} : casque +${Math.max(...c).toFixed(1)} mm`); if (Math.max(...e) > 20) ko.push(`${id} : épaules +${Math.max(...e).toFixed(1)} mm`); R.push(`casque +${Math.max(...c).toFixed(1)} mm`, `épaules +${Math.max(...e).toFixed(1)} mm`) }
      R.push(`${v} ${t.filter(Boolean).join('/')} tri ${(F.o / 1e6).toFixed(2)} Mo`) }
    console.log(id, R.join(' · ')) } }

// ---------------------------------------------------------------- dans la page
async function planche([ids, vue, L, H, tenues, tel]) {
  const R = renderer; R.setPixelRatio(1); R.setSize(L, H, false); R.setRenderTarget(null); R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = 1; R.shadowMap.enabled = true; R.shadowMap.needsUpdate = true;
  const sc = new THREE.Scene(), b = (c, i, x, y, z, w, h) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(i), side: 2 })); m.position.set(x, y, z); m.lookAt(0, 0, 0); sc.add(m) }; sc.background = new THREE.Color(.07, .073, .08); b(0xfff1e0, 8, -4, 3.5, 4, 2.6, 2.6); b(0xcfe0ff, 2.4, 5, 1.5, 2.5, 1.6, 4); b(0xffffff, 1.3, 0, 6, 0, 5, 5); b(0x6b5b4c, .45, 0, -5, 0, 9, 9); b(0xe8f0ff, 5, 3, 2.5, -5, 1.5, 3); b(0xffe8d0, 3, -4.5, 1.5, -4, 1.2, 3);
  const PP = await Promise.all(ids.map(i => DFPilotes.charge(i, 'pied', tel)));   /* tout se dessine d'un trait : l'image est vidée entre deux tours */
  const pm = new THREE.PMREMGenerator(R), rr = R.render; R.render = __rr; const E = pm.fromScene(sc, .02).texture; R.render = rr;
  const LK = tenues ? [null, { h: HELM[3], m: 3, s: HELM[6], a: HELM[1] }, { h: HELM[5], m: 5, s: HELM[2], a: HELM[4] }] : [null], rows = LK.length > 1 ? LK.length : vue === 'visage' && ids.length > 3 ? 2 : 1, cols = LK.length > 1 ? ids.length : Math.ceil(ids.length / rows), w = Math.floor(L / cols), h = Math.floor(H / rows);
  R.autoClear = false; R.setScissorTest(true); R.setClearColor(0x1a1b1d, 1); R.setScissor(0, 0, L, H); R.setViewport(0, 0, L, H); R.clear();
  for (let r = 0; r < LK.length; r++) for (let i = 0; i < ids.length; i++) { const P = PP[i], p = DFPilotes.pied(P, LK[r] || P.inf.tenue, { aa: 1, ei: .62 }); for (let k = 0; k < 36; k++) p.maj(k / 30);
    const s = new THREE.Scene(); s.background = new THREE.Color(.10, .105, .115); s.environment = E; s.add(p.groupe); p.groupe.traverse(o => { if (o.isMesh) o.castShadow = o.receiveShadow = true });
    const q = P.inf.os.find(o => o[0] === 'tete'), T = vue === 'visage' ? new THREE.Vector3(q[2], q[3] + .035, .05) : new THREE.Vector3(0, .96, 0), C = vue === 'visage' ? new THREE.Vector3(.34, .03, 1.25) : new THREE.Vector3(.75, .3, 6);
    const k = new THREE.DirectionalLight(0xfff0dd, 1.35); k.position.copy(T).add(new THREE.Vector3(-1.3, 1.1, 1.7)); k.target.position.copy(T); s.add(k.target); k.castShadow = true; k.shadow.mapSize.set(2048, 2048); const e = vue === 'visage' ? .5 : 1.2; Object.assign(k.shadow.camera, { left: -e, right: e, top: e, bottom: -e, near: .1, far: 6 }); k.shadow.bias = -.0005; k.shadow.normalBias = .0021 * e; k.shadow.radius = 3; s.add(k); const rim = new THREE.DirectionalLight(0xbfd4ff, .75); rim.position.set(1.4, 1.2, -1.5); s.add(rim);
    const f = new THREE.Mesh(new THREE.PlaneGeometry(12, 12), new THREE.MeshStandardMaterial({ color: 0x2a2b2e, roughness: .9 })); f.rotation.x = -Math.PI / 2; f.receiveShadow = true; s.add(f);
    const a = new THREE.PerspectiveCamera(vue === 'visage' ? 19 : 2 * Math.atan(Math.max(1.02 / 6, (w < 400 ? .56 : .62) * h / w / 6)) * 57.3, w / h, .05, 30); a.position.copy(T).add(C); a.lookAt(T);
    const ci = LK.length > 1 ? i : i % cols, ri = LK.length > 1 ? r : Math.floor(i / cols), y = H - (ri + 1) * h; R.setViewport(ci * w, y, w, h); R.setScissor(ci * w, y, w, h); R.clear(); R.shadowMap.needsUpdate = true; a.updateMatrixWorld(); s.updateMatrixWorld(); [k, rim].forEach((l, j) => { const d = l.position.clone().sub(l.target.position).transformDirection(a.matrixWorldInverse); LT.A.set([d.x, d.y, d.z, l.color.r * l.intensity, l.color.g * l.intensity, l.color.b * l.intensity], j * 6) });   /* lampes du jeu : envoi unique (uLt) */
    __rr(s, a); p.libere() }
  return R.domElement.toDataURL('image/png') }
function pose(id, pil) { for (const c of cars.splice(0)) carDrop(c); const c = new Car(id, { name: 'x', pil, liv: mkLiv(false, 0xc03020), fury: false, num: 7, cargo: 0xd2cab6 }); cars.push(c); c.x = c.z = 0; c.y = c.gP = hgt(0, 0); c.hold = true; focusCar = c; simT += 1 / 60; c.vis(1 / 60); return c }
async function voiture([v, ids, tel]) {
  const ko = [], R = []; await vehNeed([v]); await CKP; const pil = { h: HELM[0], m: 1, s: HELM[3], a: HELM[6] }, c = pose(v, pil), V = VEH[v], k = V.sc || 1, F = pilFit(V), old = [], caisse = []; c.tilt.traverse(o => { if (o.isMesh && o.visible) (o.userData.pil ? old : caisse).push(o) });
  if (old.length !== 2) return [[v + ' : pilote actuel introuvable'], R]; scene.updateMatrixWorld(true); const par = old[0].parent, ray = new THREE.Raycaster(), H0 = new THREE.Vector3(...F.H).multiplyScalar(k), M = par.matrixWorld, up = new THREE.Vector3(0, 1, 0).transformDirection(M);
  const pts = (o, f) => { const a = o.geometry.attributes.position, L = []; for (let i = 0; i < a.count; i++) { const p = new THREE.Vector3().fromBufferAttribute(a, i); if (f(p.clone().sub(H0).divideScalar(k))) L.push(p) } return L };
  /* jeu sous le toit : d'un point du casque, vers le haut ; négatif : le casque traverse */
  const toit = L => { let m = 9; for (const p of L) { const q = p.clone(); q.y = H0.y; const h = p.y - q.y; ray.set(q.applyMatrix4(M), up); const x = ray.intersectObjects(caisse, false)[0]; if (x) m = Math.min(m, x.distance - h) } return m * 1000 / k };
  const tri = (L, n) => L.sort((a, b) => b.y - a.y).filter((_, i) => i % Math.max(1, Math.floor(L.length / n)) === 0).slice(0, n), haut = o => tri(pts(o, p => p.y > .07 && p.length() < .25), 40), moy = L => L.reduce((a, p) => a.add(p), new THREE.Vector3()).divideScalar(L.length || 1), bas = o => Math.min(...pts(o, p => p.y < -.5).map(p => p.y)) * 1000 / k;
  // gants : sommets choisis en position neutre, comparés au gant de pilote.glb posé au même volant
  const gants = (o, neutre) => { const p = o.geometry.attributes.position, q = neutre.geometry.attributes.position, L = []; for (let i = 0; i < q.count; i++) { const x = Math.abs(q.getX(i) / k), y = q.getY(i) / k, z = q.getZ(i) / k; if (z > .33 && y > -.46 && y < -.18 && x > .05 && x < .24) L.push(new THREE.Vector3().fromBufferAttribute(p, i).divideScalar(k).sub(new THREE.Vector3(...F.H))) } return moy(L) };
  const t0 = toit(haut(old[1])), g0 = new THREE.Vector3(0, -.328, .396).add(new THREE.Vector3(...F.hand)), b0 = bas(old[0]);
  for (const id of ids) for (const n of tel ? [2] : [0, 1, 2]) { const P = await DFPilotes.charge(id, 'assis', tel), ms = DFPilotes.assis(P, P.inf.tenue, n, F, k, { env: CENV }), t = toit(haut(ms[1])), g = gants(ms[0], DFPilotes.assis(P, P.inf.tenue, n, null, k, { env: CENV })[0]).sub(g0).length() * 1000 / k, b = bas(ms[0]);
    if (t < 0 && t < t0) ko.push(`${v} ${id} niveau ${n} : casque dans le toit (${t.toFixed(0)} mm)`); if (!(g < 35)) ko.push(`${v} ${id} niveau ${n} : gants à ${g.toFixed(0)} mm des anciens`); if (b < b0 - 20) ko.push(`${v} ${id} niveau ${n} : pieds ${(b0 - b).toFixed(0)} mm plus bas`);
    if (!n || tel) R.push(`${id} toit ${t.toFixed(0)}, gants ${g.toFixed(0)}, pieds ${(b - b0).toFixed(0)}`);
    const a = P.X, avant = renderer.info.memory.textures; ms.forEach(m => par.add(m)); for (const l of [P.inf.tenue, { h: HELM[3], m: 3, s: HELM[6], a: HELM[1] }, { h: HELM[5], m: 5, s: HELM[2], a: HELM[4] }]) { ms.forEach(m => DFPilotes.habille(m.material, l)); const u = ms[0].material.userData.u; if (u.dfM.value !== a.m || ms[0].material.map !== a.c) ko.push(id + ' : la tenue change une texture'); if (!u.dfS.value.equals(new THREE.Color(l.s).convertSRGBToLinear())) ko.push(id + ' : tenue non appliquée') } ms.forEach(m => { par.remove(m); m.geometry.dispose() }) }
  return [ko, [`${v} (ancien : toit ${t0.toFixed(0)}) `, ...R]] }
async function volant([v, id, w, h]) { await vehNeed([v]); await CKP; const P = await DFPilotes.charge(id, 'assis', false), c = pose(v, P.inf.tenue), V = VEH[v], k = V.sc || 1, F = pilFit(V), o = []; c.tilt.traverse(m => { if (m.isMesh && m.userData.pil) o.push(m) }); o.forEach(m => m.visible = false); for (const m of DFPilotes.assis(P, P.inf.tenue, 0, F, k, { env: CENV })) { m.receiveShadow = true; o[0].parent.add(m) }
  scene.updateMatrixWorld(true); const M = c.tilt.matrixWorld, T = new THREE.Vector3(...F.H).multiplyScalar(k).add(new THREE.Vector3(0, -.2, .1)), p = T.clone().add(new THREE.Vector3(.5, .22, 2.35)), a = new THREE.PerspectiveCamera(30, w / h, .05, 900); T.applyMatrix4(M); a.position.copy(p.applyMatrix4(M)); a.lookAt(T); renderer.setPixelRatio(1); renderer.setSize(w, h, false); renderer.setRenderTarget(null); a.updateMatrixWorld(); ltFill(a); __rr(scene, a); return renderer.domElement.toDataURL('image/png') }
async function perf([ids, V8, niv, tel, n]) { await vehNeed(V8); await CKP; for (const c of cars.splice(0)) carDrop(c); const A = [], B = [], G = renderer.getContext(), px = new Uint8Array(4);
  for (let i = 0; i < 8; i++) { const id = V8[i % V8.length], P = await DFPilotes.charge(ids[i % ids.length], 'assis', tel), c = new Car(id, { name: 'x' + i, pil: P.inf.tenue, liv: mkLiv(false, 0xc03020), fury: false, num: i, cargo: 0xd2cab6 }); cars.push(c); c.x = (i % 4 - 1.5) * 3.4; c.z = -(i >> 2) * 6.5; c.y = c.gP = hgt(c.x, c.z); c.hold = true; focusCar = c; c.vis(1 / 60); const o = []; c.tilt.traverse(m => { if (m.isMesh && m.userData.pil) o.push(m) }); if (!o.length) continue; A.push(...o); const k = VEH[id].sc || 1; for (const m of DFPilotes.assis(P, P.inf.tenue, niv, pilFit(VEH[id]), k, { env: CENV })) { o[0].parent.add(m); B.push(m) } }
  const a = new THREE.PerspectiveCamera(50, innerWidth / innerHeight, .1, 900); a.position.set(1.5, 3.4 + hgt(0, 0), 10); a.lookAt(0, .8 + hgt(0, 0), -2); a.updateMatrixWorld(); renderer.setRenderTarget(null); const f = b => { A.forEach(m => m.visible = !b); B.forEach(m => m.visible = b); const t = performance.now(); ltFill(a); __rr(scene, a); G.readPixels(0, 0, 1, 1, G.RGBA, G.UNSIGNED_BYTE, px); return performance.now() - t };
  for (let i = 0; i < 4; i++) f(i & 1); const R = [[], []]; for (let i = 0; i < n * 2; i++) { const b = (i + (i >> 1)) & 1; R[b].push(f(!!b)) } const med = L => L.sort((x, y) => x - y)[L.length >> 1]; f(false); const t0 = renderer.info.render; const x0 = [t0.calls, t0.triangles]; f(true); return [med(R[0]), med(R[1]), x0, [renderer.info.render.calls, renderer.info.render.triangles], B.length / 2] }

(async () => {
  if (!A.image && !A.perf) fichiers();
  await new Promise(r => srv.listen(0, r));
  const br = await chromium.launch({ ...(A.browser ? { executablePath: A.browser } : {}), args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const pg = await (await br.newContext(TEL ? { ...devices['iPhone 15'], deviceScaleFactor: 1, defaultBrowserType: undefined } : { viewport: A.perf ? { width: 960, height: 540 } : { width: 640, height: 360 } })).newPage();
  pg.on('pageerror', e => ko.push('erreur de page : ' + e.message)); pg.on('console', m => { if (/pilotes :|THREE\.WebGLProgram|shader/i.test(m.text()) && m.type() !== 'info') ko.push('console : ' + m.text().slice(0, 300)) });
  await pg.route(/^(?!http:\/\/127|blob:|data:).*/, r => r.abort());
  if (A.three) await pg.route('**/three.min.js', r => r.fulfill({ path: A.three, contentType: 'text/javascript' }));
  await pg.addInitScript(q => { localStorage.setItem('bf_qset', JSON.stringify({ mat: q, res: 100, sh: 2, rf: 0, gr: 0, cr: 0, dc: 0, pt: 50, li: 0, tx: 0, lod: 2 })); localStorage.setItem('bf_arena', '0') }, A.perf && !TEL ? 2 : 3);
  await pg.goto('http://127.0.0.1:' + srv.address().port + '/', { timeout: 90000 });
  const ev = (fn, a) => pg.evaluate(([p, f, a]) => window.__ev(p + ';(' + f + ')')(a), [pose.toString(), fn.toString(), a]);
  await pg.waitForFunction(() => window.__ev && window.__ev('cars.length>0&&state!=="load"'), null, { timeout: 90000 }); await ev(() => VEHP.then(() => 0));
  if (vus.length) ko.push('chargé sans demande : ' + vus[0]); await pg.addScriptTag({ url: '/pilotes/pilotes.js' }); await new Promise(r => setTimeout(r, 200)); if (vus.length !== 1) ko.push('un pilote est chargé sans demande');
  const ecrit = (f, u) => fs.writeFileSync(f, Buffer.from(u.split(',')[1], 'base64'));
  if (A.perf) { const n = +(A.n || 40), V8 = (A.veh || 'g1,u7,ht,pk,tr,o2,rc,e3').split(','), [a, b, x, y, m] = await ev(perf, [IDS, V8, TEL ? 2 : 1, TEL, n]), d = (b / a - 1) * 100; console.log(`PERF ${TEL ? 'xHigh, profil téléphone' : 'High, ordinateur'}, rendu logiciel, ${m} pilotes : actuel ${a.toFixed(1)} ms (${x}), banque ${b.toFixed(1)} ms (${y}), ${d >= 0 ? '+' : ''}${d.toFixed(1)} %`); if (d > 3) ko.push('temps d’image : plus de 3 %') }
  else if (A.image && A.vue === 'volant') { const w = Math.floor(L / 2), h = Math.floor(H / Math.ceil(VEH_.length / 2)); for (let i = 0; i < VEH_.length; i++) ecrit(A.image.replace('.png', i + '.png'), await ev(volant, [VEH_[i], IDS[i % IDS.length], w, h])) }
  else if (A.image) ecrit(A.image, await ev(planche, [IDS, A.vue || 'pied', L, H, !!A.tenues, TEL]));
  else for (const v of VEH_) { const [l, r] = await ev(voiture, [v, IDS, TEL]); ko.push(...l); console.log(r.join(' · ')) }
  for (const l of [...new Set(ko)]) console.log('ECART', l);
  console.log(`PILOTES WEB ${ko.length ? 'ECHEC' : 'OK'} : ${IDS.length} pilotes, ${ko.length} écart(s)`);
  await br.close(); srv.close(); process.exit(ko.length ? 1 : 0);
})().catch(e => { console.log('ECHEC', e.message.slice(0, 800)); process.exit(1) });
