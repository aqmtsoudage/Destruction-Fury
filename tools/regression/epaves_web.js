// Épaves éteintes et pièces au sol (web) : une épave qui a fini de brûler ne coûte presque plus rien, reste visible et solide ; les pièces arrachées disparaissent au bout du temps réglé.
// node tools/regression/epaves_web.js [q=0..3] [arena=0] [mode=classic] [docs=/chemin/docs] [three=/chemin/three.min.js] [browser=/chemin/chrome] [out=/dossier] [gouffre=1] [glace=1]
// Sept voitures abîmées puis détruites, le feu va à son terme. Contrôles : plus aucune bouffée ni flamme, toutes endormies, même image endormie et réveillée,
// arbre de l'épave rendu entier au réveil, sommeil définitif (une voiture lancée s'y arrête et s'abîme, l'épave ne bouge ni ne s'abîme ni ne se réveille), 5 000 triangles au plus par épave,
// pièces retirées après le temps réglé et gardées avec « Toujours ».
// Affiche aussi le coût par image (ms, dessins) avec et sans les épaves. Code de sortie 1 au premier écart. out : images endormie et réveillée.
// gouffre=1 : Alaska seulement, voitures jetées dans le gouffre (la caméra sur l'une d'elles, une déjà détruite) : endormies en 5 à 7 s, sans fumée ensuite.
// glace=1 : Alaska seulement, voitures posées derrière la rubalise (celle du joueur, une épave endormie) : 5 s après la rupture, ni dessin, ni calcul, ni lots.
const fs = require('fs'), path = require('path'), http = require('http');
const { chromium } = require('playwright');
const A = Object.fromEntries(process.argv.slice(2).map(a => a.split('='))), DOCS = A.docs || path.join(__dirname, '..', '..', 'docs');
const MIME = { html: 'text/html', json: 'application/json', jpg: 'image/jpeg', png: 'image/png', webp: 'image/webp', js: 'text/javascript' };
// Le rendu logiciel est lent : rien n'est dessiné hors mesures, et la boucle du jeu est appelée à la main.
const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]).replace(/^\/$/, '/index.html'); fs.readFile(path.join(DOCS, u), (e, b) => {
  if (e) { r.writeHead(404); r.end(); return }
  if (u === '/index.html') b = Buffer.from(b.toString().replace('newMatch(true);requestAnimationFrame(loop);', 'window.__draw=renderer.render;renderer.render=()=>{};renderer.compile=()=>{};window.__ev=s=>eval(s);newMatch(true);requestAnimationFrame(loop);')
    .replace('function loop(now){requestAnimationFrame(loop);', 'function loop(now){if(!window.__man)requestAnimationFrame(loop);'));
  r.writeHead(200, { 'Content-Type': MIME[u.split('.').pop()] || 'application/octet-stream' }); r.end(b) }) });

// Exécuté dans la page, avec accès aux variables du jeu.
async function essai() {
  window.__man = true; await new Promise(r => setTimeout(r, 60)); state = 'play'; rules = () => { }; readPlayer = () => { };
  const E = [], out = { E }, P = cars.find(c => c.isP), W = cars.filter(c => c !== P), non = (ok, t) => { if (!ok) E.push(t) }; for (const c of cars) { c.think = () => { }; c.hold = false }
  if (typeof TSU !== 'undefined') TSU.ph = 4;   /* Pacific Fury : pas de vague, elle emporterait les épaves du rivage */
  let t = performance.now() + 50; const F = n => { for (let i = 0; i < n; i++) loop(t += 1000 / 60) }, vie = typeof DLIFE === 'undefined' ? 0 : DLIFE[QS.dl]; F(120);
  { const p = typeof starts === 'function' ? starts(W.length + 1) : []; p.slice(1).forEach(([x, z, h], i) => { const c = W[i]; c.x = x; c.z = z; c.h = h; c.y = hgt(x, z); c.vx = c.vz = c.vy = 0 }) }   /* places dégagées, à l'écart les unes des autres */
  for (const c of W) for (let k = 0; k < 6; k++) { const a = Math.random() * 6.283, [x, , z] = c.w2(Math.sin(a) * c.W / 2, 0, Math.cos(a) * c.L / 2), l = Math.hypot(c.x - x, c.z - z); c.hurt(x, z, (c.x - x) / l, (c.z - z) / l, 120000, null, false, c.m * 5) }
  for (const c of W) if (c.alive) { c.hp = 0; c.die() }
  F(60 * 6); out.n = W.length; out.nb = W.map(c => { let n = 0; c.root.traverse(o => { if (!o.userData.lot) n++ }); return n }); out.au_sol = debris.length; F(60 * (BURN[QS.du] + 8));
  /* coût, dessin des triangles à part */
  const rb = renderer.renderBufferDirect; let D = 0, part = 0; const poly = {}; for (const k of ['smoke', 'fire']) { const f = PSY[k].emit; PSY[k].emit = function (...a) { if (W.some(c => Math.hypot(a[0] - c.x, a[2] - c.z) < 5)) part++; return f.apply(this, a) } }
  const plein = () => { renderer.renderBufferDirect = () => { D++ }; renderer.render = (s, c) => window.__draw.call(renderer, s, c) }, vide = () => { renderer.renderBufferDirect = rb; renderer.render = () => { } };
  const cout = () => { F(120); D = 0; const a = performance.now(); F(400); return { ms: (performance.now() - a) / 400, dessins: D / 400 } }; plein();
  let plus = 0; for (; plus < 25 && W.some(c => !c.slp); plus++) F(60);   /* sept épaves d'un coup : leurs versions légères se calculent au dessin, l'une après l'autre, et chacune attend la sienne pour dormir */
  F(200); part = 0; const c1 = cout(); out.bouffees = part; non(!part, `${part} bouffées en 8 s, feux éteints`);
  out.dort = W.filter(c => c.slp).length; non(out.dort === W.length, `${out.dort} épaves endormies sur ${W.length}` + W.filter(c => !c.slp).map(c => `, ${c.T.id} éteinte ${c.cold} vitesse ${[c.vx, c.vz, c.vy, c.w, c.wr, c.wp].map(v => (+v || 0).toFixed(3))} à ${c.x.toFixed(1)} ${c.z.toFixed(1)}`)); vide();
  /* version définitive : triangles réellement dessinés, vitres et pneus compris */
  const tri = c => { let t = 0; c.root.traverseVisible(m => { if (!m.isMesh || !(m.layers.mask & 1)) return; const g = m.geometry, d = g.drawRange, n = (g.index || g.attributes.position).count; t += Math.max(0, Math.min(n - d.start, d.count)) / 3 * (m.isInstancedMesh ? m.count : 1) }); return Math.round(t) };
  if (LOTK.on) { out.tri = W.map(c => { camera.position.set(c.x + 5, c.y + 2, c.z + 5); camera.updateMatrixWorld(); c.lot.upd(camera); return c.T.id + ' ' + tri(c) }); W.forEach((c, i) => non(c.lot.ep && +out.tri[i].split(' ')[1] <= 5000, `${out.tri[i]} triangles, version d'épave ${!!c.lot.ep}`)) }
  LOTK.cuq = 1e9; // rien n'est dessiné entre les chocs : bosses en attente calculées d'un bloc, pas par tranches pendant la première image
  /* même image, endormie et réveillée */
  const rt = new THREE.WebGLRenderTarget(480, 270), img = c => { const px = new Uint8Array(480 * 270 * 4), k = [camera.position.clone(), camera.quaternion.clone()], h = scene.children.filter(o => o.visible && !o.isLight && o !== c.root), lt = cam.mode; for (const o of h) o.visible = false;
    camera.position.set(c.x + 5.5, c.y + 2.6, c.z + 4.5); camera.lookAt(c.x, c.y + .7, c.z); camera.updateMatrixWorld(); const a0 = camera.aspect; camera.aspect = 480 / 270; camera.updateProjectionMatrix(); if (c.lot) c.lot.upd(camera);
    renderer.setRenderTarget(rt); renderer.setClearColor(0x8090a0, 1); renderer.clear(); window.__draw.call(renderer, scene, camera); renderer.readRenderTargetPixels(rt, 0, 0, 480, 270, px); renderer.setRenderTarget(null); for (const o of h) o.visible = true; camera.aspect = a0; camera.updateProjectionMatrix(); camera.position.copy(k[0]); camera.quaternion.copy(k[1]); return px };
  const png = q => { const c = document.createElement('canvas'); c.width = 480; c.height = 270; const x = c.getContext('2d'), d = x.createImageData(480, 270); for (let y = 0; y < 270; y++) d.data.set(q.subarray((269 - y) * 1920, (270 - y) * 1920), y * 1920); for (let i = 3; i < d.data.length; i += 4) d.data[i] = 255; x.putImageData(d, 0, 0); return c.toDataURL().split(',')[1] };
  out.im = []; out.dif = []; img(W[0]); /* toute première image du banc : 4 à 28 points changent ensuite, quelle que soit la voiture */ if (W[0].wake) for (const c of W.slice(0, 3)) { const a = img(c); c.wake(); const b = img(c); let n = 0, v = 0; for (let i = 0; i < a.length; i += 4) { if (Math.abs(a[i] - b[i]) + Math.abs(a[i + 1] - b[i + 1]) + Math.abs(a[i + 2] - b[i + 2]) > 24) n++; if (Math.abs(a[i] - a[0]) > 12) v++ } out.dif.push(n + '/' + v); out.im.push([c.T.id, png(a), png(b)]); non(n < 4 && v > 2000, `${c.T.id} : ${n} points changés au réveil, ${v} dessinés`) }
  W.forEach((c, i) => { if (c.wake) c.wake(); let n = 0; c.root.traverse(o => { if (!o.userData.lot) n++ }); non(n >= out.nb[i] * .5 && c.tilt.parent === c.root && c.root.children.includes(c.tilt), `${c.T.id} : arbre incomplet au réveil (${n} sur ${out.nb[i]})`) });
  /* choc : l'épave est définitive, la voiture s'y arrête */
  F(240); const c = W[0]; non(c.slp && c.fin, 'épave non rendormie');
  const p = [c.x, c.y, c.z, c.h, c.dmgTot], q = c.h, dP = P.dmgTot; P.x = c.x - Math.sin(q) * (c.L / 2 + P.L / 2 + 1.2); P.z = c.z - Math.cos(q) * (c.L / 2 + P.L / 2 + 1.2); P.h = q; P.y = hgt(P.x, P.z); P.vx = Math.sin(q) * 13; P.vz = Math.cos(q) * 13; P.w = 0; let rev = 0; for (let k = 0; k < 40; k++) { F(1); if (!c.slp) rev++ }
  out.recul = Math.hypot(c.x - p[0], c.z - p[2]); out.choc = P.dmgTot - dP; const av = P.vx * Math.sin(q) + P.vz * Math.cos(q), ds = (c.x - P.x) * Math.sin(q) + (c.z - P.z) * Math.cos(q);
  non(!rev && c.x === p[0] && c.y === p[1] && c.z === p[2] && c.h === p[3] && c.dmgTot === p[4], `épave réveillée, déplacée ou abîmée par un choc (${rev} images, ${out.recul.toFixed(2)} m)`); non(out.choc > .5 && av < 4 && ds > c.L * .4, `la voiture ne s'arrête pas contre l'épave (dégâts ${out.choc.toFixed(1)}, vitesse ${av.toFixed(1)}, écart ${ds.toFixed(1)} m)`);
  /* pièces au sol */
  if (typeof DLIFE !== 'undefined') { const jeter = () => { for (let i = 0; i < 12; i++) { const m = new THREE.Mesh(chunkGeo, i % 2 ? MAT.vtrim : W[0].paint); m.position.set(i - 6, hgt(i - 6, 0) + 1, 0); scene.add(m); addDebris(m, .1, 0, 0, 0) } };
    F(60 * (vie + 3)); non(!vie || !debris.length, `${debris.length} pièces encore au sol après ${vie} s`); non(!vie || DBP.every(P => !P.n && !P.me.visible), 'page de débris non vidée'); const k = QS.dl;
    QS.dl = 0; jeter(); F(60 * 6); out.posees = debris.filter(d => d.rest).length; non(out.posees === 12, `${out.posees} pièces posées sur 12`); F(60 * 9); non(!debris.length, `${debris.length} pièces après 10 s`); QS.dl = 5; jeter(); F(60 * 40); non(debris.length === 12, `« Toujours » : ${debris.length} pièces sur 12`); QS.dl = k }
  else non(false, 'pas de durée de vie des pièces au sol');
  /* le reste de la scène, sans les épaves, à débris égaux */
  plein(); const c2 = cout(); for (const o of W) { if (o.wake) o.wake(); scene.remove(o.root); if (o.lot) LOTS.delete(o.lot); cars.splice(cars.indexOf(o), 1) } const c3 = cout(); vide(); out.cout = { ms: (c2.ms - c3.ms) / W.length, dessins: (c2.dessins - c3.dessins) / W.length, scene: c3.ms }; return out }

// Alaska : chute dans le gouffre, puis une voiture qui retombe sur une épave endormie.
async function gouffre() {
  window.__man = true; await new Promise(r => setTimeout(r, 60)); state = 'play'; readPlayer = () => { }; renderer.renderBufferDirect = () => { }; renderer.render = window.__draw;
  const E = [], non = (ok, t) => { if (!ok) E.push(t) }, W = [player, ...cars.filter(c => !c.isP)].slice(0, 6), G = [[91.6, -40], [88.6, -54.5], [80.5, -65.5], [66, -76.5], [90.5, -47]]; for (const c of cars) { c.think = () => { }; c.hold = false }
  let t = performance.now() + 50; const F = n => { for (let i = 0; i < n; i++) loop(t += 1000 / 60) }; const X = W.slice(0, 5), reste = W[5]; reste.hp = 0; reste.die(); X[4].hp = 0; X[4].die(); F(60);
  X.forEach((c, i) => { c.x = G[i][0]; c.z = G[i][1]; c.y = 9; c.vx = 3; c.vy = c.vz = 0 }); const T = X.map(() => 0), out = { E };
  for (let k = 0; k < 60 * 12; k++) { F(1); if (k === 240) for (const c of X) non(!c.slp, `${c.T.id} endormie trop tôt`); X.forEach((c, i) => { if (c.slp && !T[i]) T[i] = simT - c.fellT }) }
  out.t = X.map((c, i) => c.T.id + ' ' + T[i].toFixed(1)); X.forEach((c, i) => { non(!c.alive && c.fellT > 0, `${c.T.id} encore en jeu`); non(c.slp && T[i] >= 5 && T[i] < 7.5, `${c.T.id} : endormie ${c.slp} à ${T[i].toFixed(1)} s, vitesse ${[c.vx, c.vz, c.vy, c.w, c.rw, c.pq].map(v => (+v || 0).toFixed(2))}, lot ${c.lot && [c.lot.cs, c.lot.dirt, c.lot.on]}`); non(!(c.burnG > 0) && c.paint.emissiveIntensity < .01, `${c.T.id} luit encore`) });
  non(!reste.slp && !reste.cold && !reste.fellT, 'une épave hors du gouffre ne doit pas être écourtée');
  let part = 0; for (const k of ['smoke', 'fire']) { const f = PSY[k].emit; PSY[k].emit = function (...a) { if (X.some(c => Math.hypot(a[0] - c.x, a[2] - c.z) < 4)) part++; return f.apply(this, a) } } F(120); non(!part, part + ' bouffées sur les épaves endormies'); non(X.every(c => c.root.visible), 'épave invisible');
  const a = X[1], b = X[2]; if (b.wake) b.wake(); b.x = a.x; b.z = a.z; b.y = a.y + 3; b.h = a.h; b.vy = -8; F(60 * 8); non(a.slp && b.slp, 'pas rendormies après une nouvelle chute'); return out }

// Alaska : la glace cède sous cinq voitures.
async function glace() {
  window.__man = true; await new Promise(r => setTimeout(r, 60)); state = 'play'; readPlayer = () => { }; renderer.renderBufferDirect = () => { }; renderer.render = window.__draw;
  const E = [], non = (ok, t) => { if (!ok) E.push(t) }, W = [player, ...cars.filter(c => !c.isP)].slice(0, 6), X = W.slice(0, 5), out = { E }; for (const c of cars) { c.think = () => { }; c.hold = false; c.lastHitT = 1e9 }
  let t = performance.now() + 50; const F = n => { for (let i = 0; i < n; i++) loop(t += 1000 / 60) }, pose = (c, i) => { const k = 14 + i * 4, q = AK.TX + AK.TD * k; c.x = q; c.z = AK.TZ[k] + 5; c.y = hgt(c.x, c.z); c.h = 0; c.vx = c.vz = c.vy = c.w = 0; if (c.fin) c.sp = [c.x, c.y, c.z, c.h, c.rl, c.pit] /* épave définitive : elle ne quitte sa place que si on la lui change */ };
  const e = X[4]; e.x = 0; e.z = 0; e.y = hgt(0, 0); e.vx = e.vz = 0; e.hp = 0; e.die(); e.cool(); F(400); non(e.slp, 'épave non endormie avant la rupture'); X.forEach(pose); const T = X.map(() => 0); let coule = 0;
  for (let k = 0; k < 60 * 20; k++) { F(1); X.forEach((c, i) => { if (c.sunk && c.slp && !T[i]) T[i] = simT - c.sunkT }) }
  out.t = X.map((c, i) => c.T.id + ' ' + T[i].toFixed(1)); for (const c of X) { const f = c.sink; c.sink = function (d) { coule++; return f.call(this, d) } }
  const y = X.map(c => c.y); let part = 0; for (const k of ['smoke', 'fire']) { const f = PSY[k].emit; PSY[k].emit = function (...a) { if (X.some(c => Math.hypot(a[0] - c.x, a[2] - c.z) < 4)) part++; return f.apply(this, a) } } F(180);
  X.forEach((c, i) => { non(!c.alive && c.sunk, `${c.T.id} encore en jeu`); non(c.slp && T[i] >= 5 && T[i] < 5.3, `${c.T.id} : endormie ${c.slp} à ${T[i].toFixed(1)} s`); non(!c.root.visible && !LOTS.has(c.lot) && c.y === y[i] && c.y < -6, `${c.T.id} : visible ${c.root.visible}, lots suivis ${LOTS.has(c.lot)}, y ${c.y.toFixed(1)}`) });
  non(!coule && !part, `${coule} calculs et ${part} bouffées après le sommeil`); non(W[5].root.visible && !W[5].slp, 'une voiture restée sur la plaine ne doit rien perdre');
  applyQS(); F(30); non(X.every(c => c.slp && !c.root.visible), 'réveillées par un changement de réglages'); newMatch(false); non(cars.every(c => c.root.visible && !c.sunk) && LOTS.size >= cars.filter(c => c.lot).length, 'nouvelle partie incomplète'); return out }

(async () => {
  await new Promise(r => srv.listen(0, r));
  const br = await chromium.launch({ ...(A.browser ? { executablePath: A.browser } : {}), args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const pg = await (await br.newContext({ viewport: { width: 640, height: 300 }, hasTouch: true, isMobile: true })).newPage(); let bad = 0;
  await pg.route(/^(?!http:\/\/127).*/, r => r.abort()); if (A.three) await pg.route('**/three.min.js', r => r.fulfill({ path: A.three, contentType: 'text/javascript' }));
  pg.on('pageerror', e => { bad++; console.log('EPAVES erreur de page', e.message) });
  await pg.addInitScript(([q, a, m]) => { localStorage.setItem('bf_qset', JSON.stringify({ mat: q, sh: 2, rf: 0, gr: 0, cr: 10, dc: 0, tx: 0, du: 0 })); localStorage.setItem('bf_arena', a); localStorage.setItem('bf_mode', JSON.stringify(m)); localStorage.setItem('bf_night', 'false') }, [+(A.q || 1), A.gouffre || A.glace ? '9' : A.arena || '0', A.mode || 'classic']);
  await pg.goto('http://127.0.0.1:' + srv.address().port + '/?mob=1', { timeout: 90000 }); const ev = fn => pg.evaluate(f => window.__ev('(' + f + ')')(), fn.toString());
  await pg.waitForFunction(() => window.__ev && window.__ev('cars.length>0&&state!=="load"'), null, { timeout: 90000 });
  await ev(() => { pType = 'x4'; startGame(); return 0 }); await pg.waitForFunction(() => window.__ev('state==="count"||state==="play"'), null, { timeout: 90000 });
  if (A.gouffre || A.glace) { const g = await ev(A.glace ? glace : gouffre); bad += g.E.length; for (const e of g.E) console.log('ECART', e); console.log(`${A.glace ? 'GLACE' : 'GOUFFRE'} q${A.q || 1} : endormies après (s) ${g.t.join(', ')} ; ${bad ? bad + ' écart(s)' : 'OK'}`); await br.close(); srv.close(); process.exit(bad ? 1 : 0) }
  const r = await ev(essai); if (A.out) { fs.mkdirSync(A.out, { recursive: true }); for (const [id, a, b] of r.im) { fs.writeFileSync(path.join(A.out, id + '_dort.png'), Buffer.from(a, 'base64')); fs.writeFileSync(path.join(A.out, id + '_eveil.png'), Buffer.from(b, 'base64')) } }
  bad += r.E.length; for (const e of r.E) console.log('ECART', e);
  console.log(`EPAVES q${A.q || 1} arène ${A.arena || 0} : ${r.dort}/${r.n} endormies, ${r.bouffees} bouffée(s), images changées ${r.dif.join(' ')}, épave déplacée de ${r.recul.toFixed(2)} m par un choc qui coûte ${r.choc.toFixed(1)} à la voiture, triangles ${(r.tri || []).join(", ")}, coût par épave ${(r.cout.ms * 1000).toFixed(0)} µs et ${r.cout.dessins.toFixed(1)} dessins par image (scène seule ${r.cout.scene.toFixed(2)} ms)`);
  console.log(bad ? `EPAVES ${bad} écart(s)` : 'EPAVES OK'); await br.close(); srv.close(); process.exit(bad ? 1 : 0);
})().catch(e => { console.log(String(e.stack).slice(0, 900)); process.exit(1) });
