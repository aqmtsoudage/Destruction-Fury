// Miroirs de la vue cockpit, jeu web (pendant Godot : miroirs.gd, mêmes mesures).
// node tools/regression/miroirs_web.js [ids=ht,x4,tr,g1,a6 | ids=tous] [q=1] [nuit=1] [ar=1] [size=1280x720] [out=/dossier hors dépôt] [json=/fichier] [mob=1]
//   [three=/chemin/three.min.js] [docs=/autre/docs]
// Par véhicule : un miroir intérieur et un par rétroviseur extérieur du modèle ; chaque image est vivante (ni vide ni unie), regarde vers l'arrière, change quand
// une voiture passe derrière ; aucun programme de rendu ajouté en partie ; un rétroviseur plié suit, un rétroviseur arraché n'a plus de miroir.
// json : place, angle et taille de chaque miroir, comparés par miroirs.gd. Finit par « MIROIRS OK » ou « MIROIRS ECHEC n ».
const fs = require('fs'), path = require('path'), http = require('http');
const { chromium } = require('playwright');
const A = Object.fromEntries(process.argv.slice(2).map(a => { const i = a.indexOf('='); return [a.slice(0, i), a.slice(i + 1)]; }));
const [W, H] = (A.size || '1280x720').split('x').map(Number), Q = +(A.q || 1), DOCS = A.docs || path.join(__dirname, '..', '..', 'docs');
const MIME = { html: 'text/html', json: 'application/json', jpg: 'image/jpeg', png: 'image/png', webp: 'image/webp', glb: 'model/gltf-binary', js: 'text/javascript' };
if (A.out) fs.mkdirSync(A.out, { recursive: true });
const srv = http.createServer((q, r) => fs.readFile(path.join(DOCS, decodeURIComponent(q.url.split('?')[0]).replace(/^\/$/, '/index.html')), (e, b) => {
  if (e) { r.writeHead(404); r.end(); return }
  const page = /^\/($|index|\?)/.test(q.url); if (page) b = Buffer.from(b.toString().replace('newMatch(true);requestAnimationFrame(loop);', 'newMatch(true);requestAnimationFrame(loop);window.__ev=s=>eval(s);'));
  r.writeHead(200, { 'Content-Type': page ? 'text/html' : MIME[q.url.split('?')[0].split('.').pop()] || 'application/octet-stream' }); r.end(b);
}));

// ---- fonctions jouées dans la page
/* moyenne et écart-type d'une image de miroir, et l'image elle-même */
function pageLib() {
  window.__rd = u => { const { width: w, height: h } = u.rt, b = new Uint8Array(w * h * 4); renderer.readRenderTargetPixels(u.rt, 0, 0, w, h, b); let s = 0, q = 0; for (let i = 0; i < b.length; i += 4) { const l = (b[i] + b[i + 1] + b[i + 2]) / 3; s += l; q += l * l } s /= w * h; return { b, m: s, e: Math.sqrt(Math.max(0, q / (w * h) - s * s)) } };
  /* n images de jeu, la dernière seule dessinée */
  window.__pas = n => { for (let i = 0; i < n; i++) { __draw = i === n - 1; __step(1e3 / 60) } __draw = true }; return 0;
}
function pageTest(out) {
  const c = player, R = [], r = v => +v.toFixed(4); let k = c.ck || cockpit(c); if (!k) return { err: ['cockpit absent'] };
  c.hold = true; cam.mode = 3; state = 'play'; for (const o of cars) o.hold = true; __pas(8);
  const E = [], want = 1 + c.parts.filter(p => /^mir[lr]$/i.test(p.key || '')).length; if (k.mir.length !== want) E.push('miroirs ' + k.mir.length + ' au lieu de ' + want);
  const back = new THREE.Vector3(0, 0, -1).transformDirection(c.tilt.matrixWorld);
  /* une voiture derrière, ou au large */
  const o = cars.find(q => q !== c && q.alive), put = d => { o.x = c.x + back.x * d; o.z = c.z + back.z * d; o.y = c.y; o.h = c.h; o.vx = o.vz = o.w = 0; o.qx = undefined; o.root.position.set(o.x, o.y, o.z); o.root.updateMatrixWorld(true) };
  put(300); __pas(2); ckMirUpd(c, k, true); const I0 = k.mir.map(__rd); put(9); __pas(2);
  /* mêmes directions en vue directe d'abord : les programmes comptés ensuite ne viennent que des miroirs, pas d'un véhicule ou d'un décor vu pour la première fois */
  for (const u of k.mir) { const q = camera.clone(); q.position.copy(u.ca.position); q.quaternion.copy(u.ca.quaternion); q.near = u.ca.near; q.fov = 100; q.updateProjectionMatrix(); q.updateMatrixWorld(); renderer.render(scene, q) } const np = renderer.info.programs.length;
  ckMirUpd(c, k, true); const I1 = k.mir.map(__rd);
  k.mir.forEach((u, i) => { const d = new THREE.Vector3(0, 0, -1).applyQuaternion(u.ca.quaternion), a = d.dot(back), n = I0[i].b; let ch = 0; for (let j = 0; j < n.length; j += 4) if (Math.abs(n[j] - I1[i].b[j]) + Math.abs(n[j + 1] - I1[i].b[j + 1]) + Math.abs(n[j + 2] - I1[i].b[j + 2]) > 24) ch++; ch /= n.length / 4;
    R.push({ s: u.s, w: u.rt.width, h: u.rt.height, C: u.C.toArray().map(r), n: u.n0.toArray().map(r), R: u.U.uR.value.toArray().slice(0, 2).map(v => r(1 / v)), fov: r(u.ca.fov), asp: r(u.ca.aspect), near: r(u.ca.near), m: +I1[i].m.toFixed(1), e: +I1[i].e.toFixed(1), ch: +(ch * 100).toFixed(1) });
    if (I1[i].e < 4) E.push('image unie ' + u.s); if (a < .9) E.push('ne regarde pas derrière ' + u.s); if (!u.s && ch < .02) E.push('voiture derrière invisible') });
  /* coût : dessins et triangles de la vue directe, puis de chaque miroir */
  const I = renderer.info.render, cost = [], tm = () => [I.calls, I.triangles / 1e3 | 0]; renderer.shadowMap.autoUpdate = false; renderer.render(scene, camera); renderer.shadowMap.autoUpdate = true; cost.push(tm()); for (const u of k.mir) { ckMirGo(c, k, u); cost.push(tm()) }
  if (renderer.info.programs.length > np) E.push('programmes ajoutés ' + (renderer.info.programs.length - np));
  /* les images des miroirs, à l'endroit, une sous l'autre */
  let png = null; if (out) { const cv = document.createElement('canvas'), x = cv.getContext('2d'); cv.width = 520; cv.height = k.mir.reduce((s, u) => s + u.rt.height + 4, 0); let y = 0; k.mir.forEach((u, i) => { const w = u.rt.width, h = u.rt.height, D = x.createImageData(w, h), b = I1[i].b; for (let v = 0; v < h; v++) for (let j = 0; j < w * 4; j++) D.data[v * w * 4 + j] = (j & 3) === 3 ? 255 : b[(h - 1 - v) * w * 4 + (w - 1 - (j >> 2)) * 4 + (j & 3)]; x.putImageData(D, 0, y); y += h + 4 }); png = cv.toDataURL('image/png').split(',')[1] }
  __pas(6); return { R, err: E, png, cost };
}
function pageDeg() { const c = player, k = c.ck, E = [], u = k.mir.find(q => q.s); if (!u) return E; const p = c.parts.find(q => q.m === u.par), q0 = u.ca.quaternion.clone(); c.bendMirror(p); __pas(2); ckMirUpd(c, k, true); if (u.ca.quaternion.angleTo(q0) < .1) E.push('le miroir ne plie pas');
  c.shed(p); p.done = true; __pas(3); if (u.me.visible) E.push('miroir encore là après la chute'); return E }

(async () => {
  await new Promise(r => srv.listen(0, r)); const br = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const pg = await br.newPage({ viewport: { width: W, height: H } }), err = []; await pg.route(/^(?!http:\/\/127).*/, r => /three\.min\.js/.test(r.request().url()) && A.three ? r.fulfill({ path: A.three, contentType: 'text/javascript' }) : r.abort());
  pg.on('pageerror', e => err.push('page : ' + e.message)); pg.on('console', m => { if (/^(cockpit|THREE)|WebGL.*(INVALID|feedback)/i.test(m.text())) err.push('console : ' + m.text().slice(0, 300)) });
  await pg.addInitScript(([q, n, ar]) => { const set = (k, v) => localStorage.setItem('bf_' + k, JSON.stringify(v)); set('qset', { mat: q, res: 100, sh: q ? 3 : 1, rf: 1, gr: 40, cr: 60, dc: 100, pt: 100, li: 1, tx: Math.min(q, 1), lod: 1, fi: 0, ar: 0, fp: 2 }); set('arena', ar); set('night', n); set('wx', 'clear'); set('mode', 'classic'); set('opp', 5);
    const raf = window.requestAnimationFrame.bind(window), pn = performance.now.bind(performance); window.__q = []; window.__man = false; window.__now = 0; window.requestAnimationFrame = f => window.__man ? (window.__q.push(f), 0) : raf(f); performance.now = () => window.__man ? window.__now : pn();
    window.__step = ms => { window.__now += ms; const L = window.__q; window.__q = []; for (const f of L) f(window.__now) } }, [Q, A.nuit === '1', +(A.ar || 1)]);
  const ev = (f, a) => pg.evaluate(([f, a]) => window.__ev('(' + f + ')')(a), [f.toString(), a]);
  await pg.goto('http://127.0.0.1:' + srv.address().port + '/' + (A.mob ? '?mob=1' : ''), { timeout: 120000 }); await pg.waitForFunction(() => window.__ev && window.__ev('cars.length>0&&state!=="load"'), null, { timeout: 45000 });
  /* pas de dessin pendant les chargements : rendu logiciel lent */
  await ev(() => { const r = renderer.render.bind(renderer); window.__draw = false; renderer.render = (s, c) => { if (window.__draw) r(s, c) }; return Promise.all([VEHP, CKP]).then(() => 0) }); await ev(pageLib);
  const ids = !A.ids ? ['ht', 'x4', 'tr', 'g1', 'a6'] : A.ids === 'tous' ? await ev(() => Object.keys(TYPES)) : A.ids.split(','), J = {}; let bad = 0;
  for (const id of ids) {
    const n0 = err.length; await ev(id => { window.__draw = false; window.__man = false; const L = window.__q; window.__q = []; for (const f of L) requestAnimationFrame(f); pType = id; state = 'attract'; startGame(); return 0 }, id);
    await pg.waitForFunction(id => window.__ev('(state==="count"||state==="play")&&player&&player.T.id==="' + id + '"&&!!player.ck'), id, { timeout: 45000 }); await ev(() => { window.__man = true; window.__draw = true; window.__now = performance.now() + 1e6; last = window.__now; return 0 }); await pg.waitForTimeout(150);
    const o = await ev(pageTest, !!A.out); J[id] = o.R; if (A.out) fs.writeFileSync(path.join(A.out, id + '_m.png'), Buffer.from(o.png, 'base64')); if (A.out) await pg.screenshot({ path: path.join(A.out, id + '.jpg'), type: 'jpeg', quality: 93, timeout: 120000 }); const E = o.err.concat(await ev(pageDeg), err.slice(n0));
    console.log(id, E.length ? 'ECHEC ' + E.join(' ; ') : 'ok', (o.R || []).map(u => `[${u.s} ${u.w}x${u.h} fov ${u.fov.toFixed(1)}x${(Math.atan(Math.tan(u.fov * Math.PI / 360) * u.asp) * 360 / Math.PI).toFixed(1)} R ${u.R.map(v => v.toFixed(1))} m ${u.m} e ${u.e} ch ${u.ch}]`).join(' '), 'dessins/k triangles', o.cost ? o.cost.map(q => q.join('/')).join(' ') : ''); if (E.length) bad++;
  }
  if (A.json) fs.writeFileSync(A.json, JSON.stringify(J)); console.log(bad ? 'MIROIRS ECHEC ' + bad : 'MIROIRS OK'); await br.close(); srv.close(); process.exit(bad ? 1 : 0);
})().catch(e => { console.log('MIROIRS ECHEC', e.message.slice(0, 400)); process.exit(1) });
