// Doigt caméra (web) : vrais événements tactiles, plusieurs doigts à la fois ; mêmes contrôles que tools/regression/look_touch.gd.
// node tools/regression/look_touch_web.js [size=844x390] [q=0] [id=ht] [arena=0] [out=/dossier] [three=/chemin/three.min.js] [browser=/chemin/chrome]
// Tour à 360° en poursuite, braquage et gaz tenus pendant le tour, retour derrière la voiture qui roule, tête tournée à gauche
// et à droite dans le cockpit (80° au plus). Captures si out est donné.
const fs = require('fs'), path = require('path'), http = require('http');
const { chromium } = require('playwright');
const A = Object.fromEntries(process.argv.slice(2).map(a => a.split('=')));
const [W, H] = (A.size || '844x390').split('x').map(Number), Q = +(A.q || 0), DOCS = path.join(__dirname, '..', '..', 'docs');
const MIME = { html: 'text/html', json: 'application/json', jpg: 'image/jpeg', png: 'image/png', webp: 'image/webp', glb: 'model/gltf-binary', js: 'text/javascript' };
if (A.out) fs.mkdirSync(A.out, { recursive: true });
const srv = http.createServer((q, r) => fs.readFile(path.join(DOCS, decodeURIComponent(q.url.split('?')[0]).replace(/^\/$/, '/index.html')), (e, b) => {
  if (e) { r.writeHead(404); r.end(); return }
  if (/^\/($|index)/.test(q.url)) b = Buffer.from(b.toString().replace('newMatch(true);requestAnimationFrame(loop);', 'newMatch(true);requestAnimationFrame(loop);window.__ev=s=>eval(s);'));
  r.writeHead(200, { 'Content-Type': q.url === '/' ? 'text/html' : MIME[q.url.split('?')[0].split('.').pop()] || 'application/octet-stream' }); r.end(b);
}));
(async () => {
  await new Promise(r => srv.listen(0, r));
  const br = await chromium.launch({ ...(A.browser ? { executablePath: A.browser } : {}), args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const cx = await br.newContext({ viewport: { width: W, height: H }, hasTouch: true, isMobile: true }), pg = await cx.newPage(), cdp = await cx.newCDPSession(pg);
  await pg.route(/^(?!http:\/\/127).*/, r => r.abort());
  if (A.three) await pg.route('**/three.min.js', r => r.fulfill({ path: A.three, contentType: 'text/javascript' }));
  let bad = 0; pg.on('pageerror', e => { bad++; console.log('pageerror', e.message) });
  await pg.addInitScript(([q, k]) => {
    const s = [{ mat: 0, res: 60, sh: 1, rf: 0, gr: 0, cr: 40, dc: 40, pt: 50, li: 0, tx: 0, lod: 3 }, { mat: 1, res: 100, sh: 3, rf: 0, gr: 0, cr: 80, dc: 70, pt: 75, li: 0, tx: 1, lod: 2 },
      { mat: 2, res: 100, sh: 5, rf: 1, gr: 70, cr: 100, dc: 100, pt: 100, li: 2, tx: 2, lod: 2 }, { mat: 3, res: 100, sh: 5, rf: 2, gr: 100, cr: 100, dc: 100, pt: 100, li: 2, tx: 3, lod: 1 }][q];
    localStorage.setItem('bf_qset', JSON.stringify(s)); localStorage.setItem('bf_arena', k); localStorage.setItem('bf_night', 'false'); localStorage.setItem('bf_wx', '"clear"');
  }, [Q, A.arena || '0']);
  await pg.goto('http://127.0.0.1:' + srv.address().port + '/', { timeout: 120000 });
  const ev = (fn, arg) => pg.evaluate(([f, a]) => window.__ev('(' + f + ')')(a), [fn.toString(), arg]);
  await pg.waitForFunction(() => window.__ev && window.__ev('cars.length>0&&state!=="load"'), null, { timeout: 120000 });
  await ev(() => Promise.all([VEHP, CKP]).then(() => 0));
  // Le rendu logiciel prend une seconde par image : la boucle du jeu tourne entière, l'image n'est dessinée que pour les captures.
  await ev(() => { const r = renderer.render.bind(renderer); renderer.render = (s, c) => { if (window.__draw) r(s, c) }; return 0 });
  await ev(id => { pType = id; startGame(); return 0 }, A.id || 'ht');
  await pg.waitForFunction(() => window.__ev('state==="count"||state==="play"'), null, { timeout: 60000 });
  const stop = () => ev(() => { state = 'play'; cam.mode = 0; for (const c of cars) { c.hold = true; c.vx = c.vz = c.w = 0 } return 0 });
  await stop();
  const pts = new Map(), P = (l = pts) => [...l].map(([id, [x, y]]) => ({ id, x: x * W, y: y * H }));
  const send = (type, l) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: P(l) });
  const down = (i, x, y) => { pts.set(i, [x, y]); return send('touchStart') }, up = i => { const l = [[i, pts.get(i)]]; pts.delete(i); return send('touchEnd', l) };     // CDP : touchEnd liste les doigts levés
  const drag = async (i, x, y, n = 8) => { const [a, b] = pts.get(i); for (let k = 1; k <= n; k++) { pts.set(i, [a + (x - a) * k / n, b + (y - b) * k / n]); await send('touchMove') } };
  const D = 180 / Math.PI, wrap = a => a - Math.round(a / 360) * 360;
  // Images calculées par la page : le rendu logiciel est lent, on attend n images et non une durée.
  const frames = n => pg.evaluate(n => new Promise(r => { const f = () => n-- > 0 ? requestAnimationFrame(f) : r(); f() }), n);
  const settle = n => ev(n => { for (let i = 0; i < n; i++) updCam(1 / 60); return 0 }, n);
  const st = () => ev(() => { const f = player; return { a: Math.atan2(camera.position.x - f.x, camera.position.z - f.z) - f.h - Math.PI, g: (() => { const v = camera.getWorldDirection(new THREE.Vector3()); return Math.atan2(v.x, v.z) - f.h })(), x: CO.x, y: CO.y, id: CO.id, st: tch.st, thr: tch.thr, on: ckIn(focusCar), m: cam.mode } });
  const check = (w, ok, v = '') => { console.log('LOOK', ok ? 'OK' : 'ECHEC', w, typeof v === 'string' ? v : JSON.stringify(v)); if (!ok) bad++ };
  const shot = async n => { if (A.out) { await pg.evaluate(() => { window.__draw = true }); await frames(2); await pg.screenshot({ path: path.join(A.out, `lookw_${W}_${n}.png`), timeout: 60000 }); await pg.evaluate(() => { window.__draw = false }) } };
  await frames(3); await settle(90);
  const Y = .4, box = await pg.evaluate(() => ['bGas', 'lkz', 'lkhint', 'sthint', 'bBrk', 'bHb', 'spd'].map(i => { const r = document.getElementById(i).getBoundingClientRect(); return [i, r.left, r.top, r.right, r.bottom] }));
  const R = Object.fromEntries(box.map(([i, ...r]) => [i, r])), hit = (a, b) => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3];
  check('indice : dans l\'écran, hors des pédales, du compteur et de l\'autre indice', R.lkhint[0] >= 0 && R.lkhint[2] <= W && ['bGas', 'bBrk', 'bHb', 'spd', 'sthint'].every(k => !hit(R.lkhint, R[k])), R.lkhint.map(Math.round));
  await shot('depart');
  const seen = [];
  for (let k = 0; k < 4; k++) { await down(1, .6, Y); await drag(1, .85, Y); await up(1); await frames(1); await settle(60); seen.push(+wrap((await st()).a * D).toFixed(1)); await shot('tour' + k) }
  check('tour à 360°, 90° par quart d\'écran', Math.abs(seen[0] + 90) < 4 && Math.abs(Math.abs(seen[1]) - 180) < 4 && Math.abs(seen[2] - 90) < 4 && Math.abs(seen[3]) < 4, seen);
  // Le tour reste dans l'arène et au-dessus du sol : aux 8 places de départ et au plus près des bords, 24 angles, trois élévations, trois vues.
  const w = await ev(() => { const o = { n: 0, s: -1e9, y: 1e9, d: 1e9 }, p = player, x0 = p.x, z0 = p.z, L = [];
    for (const c of cars) { L.push([c.x, c.z]); let x = c.x, z = c.z; for (let i = 0; i < 400 && sdf(x, z) < -2.5; i++) { const [nx, nz] = sdfN(x, z); x += nx * .5; z += nz * .5 } L.push([x, z]) }
    CO.id = -9; for (const [x, z] of L) for (const m of [0, 1, 2]) for (const e of [-.1, .2, 1.2]) { p.x = x; p.z = z; p.y = p.gP = hgt(x, z); cam.mode = m; CO.x = CO.y = 0; for (let i = 0; i < 90; i++) updCam(1 / 60);
      for (let k = 0; k < 24; k++) { CO.x += Math.PI / 12; CO.x -= Math.round(CO.x / 6.283185) * 6.283185; CO.y = clamp(e, -.1 - CO.el0, 1.45 - CO.el0); for (let i = 0; i < 6; i++) updCam(1 / 60);
        const q = camera.position; o.n++; o.s = Math.max(o.s, sdf(q.x, q.z)); o.y = Math.min(o.y, q.y - hgt(q.x, q.z)); o.d = Math.min(o.d, Math.hypot(q.x - x, q.y - p.y, q.z - z) - p.T.L / 2) } }
    p.x = x0; p.z = z0; p.y = p.gP = hgt(x0, z0); cam.mode = 0; CO.id = null; CO.x = CO.y = 0; for (let i = 0; i < 120; i++) updCam(1 / 60); return o });
  check('tour dans l\'arène, au-dessus du sol, hors de la voiture', w.s < ((A.arena === '7') ? -1.4 : 4.1) && w.y > .45 && w.d > 1, w);
  const g = [(R.bGas[0] + R.bGas[2]) / 2 / W, (R.bGas[1] + R.bGas[3]) / 2 / H];
  await down(5, .2, .7); await drag(5, .2 - 40 / W, .7, 4); await down(6, ...g); await down(1, .55, Y); await drag(1, .7, Y);
  let s = await st(); check('braquage et gaz tenus pendant le tour', s.st < -.6 && s.thr === 1 && Math.abs(s.x * D + 54) < 3, s);
  await up(1); const x0 = (await st()).x; await down(7, .3, Y); await drag(7, .2, Y);
  s = await st(); check('second doigt à gauche : tourne aussi', s.x > x0 + .3 && s.st < -.6, s.x - x0);
  await up(7); await up(5); s = await st(); check('doigts levés', s.id === null && s.st === 0 && s.thr === 1, s);
  await ev(() => { player.hold = false; return 0 }); { const ok = await pg.waitForFunction(() => window.__ev('CO.x===0&&CO.y===0'), null, { timeout: 25000 }).then(() => true, () => false);
    check('retour derrière la voiture qui roule', ok, await ev(() => ({ x: CO.x, y: CO.y, id: CO.id, thr: player.in.thr, v: Math.hypot(player.vx, player.vz), state, alive: player.alive }))) }
  await up(6); await stop(); // Le cockpit se charge en plusieurs images, vue extérieure en attendant : un demi-tour fait là ne doit pas suivre dans l'habitacle.
  // Il est souvent déjà prêt ici : on le met de côté le temps de deux images pour jouer ce cas.
  const late = await ev(() => { cam.mode = 2; const c = player.ck; let v = null; Object.defineProperty(player, 'ck', { configurable: true, get: () => v, set: n => { v = n } });
    window.__ck = () => { delete player.ck; player.ck = v || c }; cycleCam(); CO.id = -9; CO.x = 2.5; updCam(1 / 60); return !ckIn(player) && CO.x === 2.5 });
  check('cockpit en chargement : tour extérieur permis', late); await ev(() => { __ck(); updCam(1 / 60); CO.id = null; return 0 });
  await pg.waitForFunction(() => window.__ev('ckIn(player)'), null, { timeout: 25000 }); await frames(3);
  { const c = await st(); check('entrée dans le cockpit : regard devant', c.on && c.x === 0, c.x) }
  await shot('cockpit_avant'); const g0 = (await st()).g;
  for (const sd of [1, -1]) {
    const x = .75 - .1 * sd; await down(1, x, Y); await drag(1, x + .1 * sd, Y + .2); await frames(2); s = await st(); let d = wrap((s.g - g0) * D);
    check(`cockpit, glisser à ${sd > 0 ? 'droite' : 'gauche'} : 36° du même côté`, Math.abs(d + 36 * sd) < 4 && s.on && s.y === 0, d);
    await drag(1, x + .1 * sd, Y); await drag(1, sd > 0 ? .99 : .4, Y); await drag(1, sd > 0 ? .99 : .3, Y); await frames(2); s = await st(); d = wrap((s.g - g0) * D);
    check('cockpit, butée à 80°', s.on && Math.abs(d + 80.2 * sd) < 4, d); await shot('cockpit_' + (sd > 0 ? 'droite' : 'gauche'));
    await up(1); await frames(2); check('cockpit, à l\'arrêt le regard reste', Math.abs(wrap(((await st()).g - g0) * D) - d) < 2); await ev(() => { CO.x = 0; return 0 });
  }
  await down(1, .6, Y); await drag(1, .7, Y); await up(1); await down(6, ...g); await ev(() => { player.hold = false; return 0 });
  await pg.waitForFunction(() => window.__ev('CO.x===0'), null, { timeout: 25000 }).then(async () => check('cockpit, le regard revient devant en roulant', (await st()).on), () => check('cockpit, le regard revient devant en roulant', false));
  await up(6); await ev(() => { CO.x = 1; cycleCam(); return 0 }); await frames(2); s = await st(); check('changement de vue : regard remis à zéro', s.m === 0 && s.x === 0);
  console.log('LOOK FIN echecs=' + bad); await br.close(); srv.close(); process.exit(bad ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1) });
