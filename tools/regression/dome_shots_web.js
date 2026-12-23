// Captures et mesures du Dôme dans le jeu web (pendant de dome_shots.gd).
// Scénario fixe : huit voitures (x4 joueur), Classique, jour, temps dégagé, Math.random à graine 4242,
// images à pas fixe de 1/60 s (horloge virtuelle), 1280 x 720 ; Low en profil téléphone (?mob=1).
// Vues sans HUD : départ, poursuite après 3 s d'accélération, cockpit, virage à gauche pied au plancher pendant 4 s,
// rasante (caméra à 0,5 m du sol, en travers de l'ornière de la roue arrière droite du joueur au départ), mobilier
// (bottes et plots, Dôme seulement), aérienne ;
// puis, si <sim_s> > 0, match d'IA (joueur confié à l'IA) et de nouveau aérienne et rasante (suffixe _fin).
// Mesure le chargement, le temps réel par image (90 images en ligne droite, 240 en virage), les à-coups, la coupe
// rutAt en travers de l'ornière de départ et, pendant le match d'IA, les demi-secondes passées à l'arrêt.
// Usage (racine du projet ; Chromium et Playwright installés, three r128 local) :
//   THREE_JS=/chemin/three.min.js node tools/regression/dome_shots_web.js <qualité 0-3> <dossier> <étiquette> [sim_s] [nuit 0|1] [arène]
// [nuit] n'agit qu'au Stade, à la Clairière et au Parking (lumière unique ailleurs).
const { chromium } = require('playwright');
const fs = require('fs');
const http = require('http');
const path = require('path');
const [q, out, tag] = [+process.argv[2], process.argv[3], process.argv[4]];
const simS = +(process.argv[5] || 0), night = process.argv[6] === '1', arn = +(process.argv[7] || 3);
const QP = [{mat:0,res:60,sh:1,rf:0,gr:0,cr:40,dc:40,pt:50,li:0,tx:0,lod:3},{mat:1,res:100,sh:3,rf:0,gr:0,cr:80,dc:70,pt:75,li:0,tx:1,lod:2},
  {mat:2,res:100,sh:5,rf:1,gr:70,cr:100,dc:100,pt:100,li:2,tx:2,lod:2},{mat:3,res:100,sh:5,rf:2,gr:100,cr:100,dc:100,pt:100,li:2,tx:3,lod:1}];
const root = path.join(__dirname, '..', '..', 'docs');
const TYPES = {'.html':'text/html','.js':'text/javascript','.json':'application/json','.jpg':'image/jpeg','.png':'image/png','.webp':'image/webp','.gz':'application/octet-stream','.mp3':'audio/mpeg','.ogg':'audio/ogg','.svg':'image/svg+xml'};
const srv = http.createServer((rq, rs) => {
  const f = path.join(root, decodeURIComponent(rq.url.split('?')[0]).replace(/^\/$/, '/index.html'));
  if (!f.startsWith(root) || !fs.existsSync(f)) { rs.writeHead(404); return rs.end(); }
  rs.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(rs);
});
(async () => {
  await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const ctx = await b.newContext({ viewport: { width: 1280, height: 720 } });
  await ctx.addInitScript(([qs, night, arn]) => {
    const set = (k, v) => localStorage.setItem('bf_' + k, JSON.stringify(v));
    set('qset', qs); set('arena', arn); set('mode', 'classic'); set('night', night); set('wx', 'clear'); set('cam', 0); set('opp', 7); set('type', 'x4');
    let s = 4242; Math.random = () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
    let vt = 0; window.__frames = 0; window.__ft = [];
    let last = performance.now();
    window.requestAnimationFrame = cb => setTimeout(() => { const n = performance.now(); window.__ft.push(n - last); last = n; window.__frames++; vt += 1000 / 60; cb(vt); }, 0);
  }, [QP[q], night, arn]);
  const p = await ctx.newPage();
  const errs = [];
  p.on('pageerror', e => errs.push('PAGEERROR ' + e.message + ' ' + String(e.stack || '').split('\n').slice(1, 4).join(' | ')));
  p.on('console', m => { if (m.type() === 'error' && !/fonts|ERR_FAILED/.test(m.text())) errs.push(m.text().slice(0, 200)); });
  await p.route('**/*', r => {
    const u = r.request().url();
    if (u.includes('three.min.js')) return r.fulfill({ body: fs.readFileSync(process.env.THREE_JS), contentType: 'application/javascript' });
    if (!u.startsWith('http://127.0.0.1')) return r.abort();
    r.continue();
  });
  const t0 = Date.now();
  await p.goto(`http://127.0.0.1:${srv.address().port}/index.html${q === 0 ? '?mob=1' : ''}`);
  await p.waitForFunction("document.getElementById('ld').hidden && !document.getElementById('go').disabled", null, { timeout: 1800000, polling: 500 });
  await p.evaluate(() => window.__derby.startGame());
  await p.waitForFunction("window.__derby.state==='play'", null, { timeout: 1800000, polling: 200 });
  const load = (Date.now() - t0) / 1000;
  const frames = n => p.evaluate(n => new Promise(r => { const f0 = window.__frames, w = () => window.__frames >= f0 + n ? r() : setTimeout(w, 20); w(); }), n);
  const shot = async name => {
    await frames(2);
    await p.evaluate(() => { const c = document.querySelector('canvas'); window.__hid = []; for (const e of document.querySelectorAll('body *')) if (e !== c && !e.contains(c) && getComputedStyle(e).visibility !== 'hidden') { window.__hid.push(e); e.style.visibility = 'hidden'; } });
    await p.screenshot({ path: `${out}/web_${tag}_q${q}_${name}.png` });
    await p.evaluate(() => { for (const e of window.__hid) e.style.visibility = ''; });
    console.log('capture', name);
  };
  await shot('depart');
  // Dôme : carte de profondeur des ornières au départ relue par rutAt au centre de chaque pixel (12 px/m), pour la
  // comparer à celle de Godot et de Python (tools/regression/dome_lines.py).
  if (arn === 3) { const png = await p.evaluate(() => { const D = window.__derby, W = 136 * 12, H = 92 * 12, c = document.createElement('canvas'); c.width = W; c.height = H; const x = c.getContext('2d'), im = x.createImageData(W, H);
    for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) { const v = Math.round(D.rutAt((i + .5) / 12 - 68, (j + .5) / 12 - 46) * 1000), k = (j * W + i) * 4; im.data[k] = im.data[k + 1] = im.data[k + 2] = v; im.data[k + 3] = 255; } x.putImageData(im, 0, 0); return c.toDataURL('image/png'); });
    fs.writeFileSync(`${out}/web_${tag}_q${q}_profondeur.png`, Buffer.from(png.split(',')[1], 'base64')); }
  const pr = await p.evaluate(() => { const P = window.__derby.PROPS; return [P.length, P.filter(o => o.bale).length, P.reduce((a, o) => a + Math.abs(o.p.x), 0), P.reduce((a, o) => a + Math.abs(o.p.z), 0)]; });
  console.log(`DOME web ${tag} q${q} mobilier ${pr[0]} (dont ${pr[1]} qui éclatent) · somme |x| ${pr[2].toFixed(1)} · somme |z| ${pr[3].toFixed(1)}`);
  const s0 = await p.evaluate(() => { const c = window.__derby.player; return [c.x, c.z, c.wl[3].x]; });
  await p.keyboard.down('ArrowUp');
  await frames(90);
  const f0 = await p.evaluate(() => window.__ft.length);
  await frames(90);
  await p.keyboard.up('ArrowUp');
  const s1 = await p.evaluate(() => { const c = window.__derby.player; return [c.x, c.z]; });
  const ft = (await p.evaluate(f0 => window.__ft.slice(f0, f0 + 90), f0)).sort((a, b) => a - b);
  await shot('poursuite');
  for (let i = 0; i < 3; i++) await p.keyboard.press('c');
  await frames(30);
  await shot('cockpit');
  await p.keyboard.press('c');
  await frames(10);
  await p.keyboard.down('ArrowUp');
  await p.keyboard.down('ArrowLeft');
  const f1 = await p.evaluate(() => window.__ft.length);
  await frames(240);
  await p.keyboard.up('ArrowLeft');
  await p.keyboard.up('ArrowUp');
  const tt = (await p.evaluate(f1 => window.__ft.slice(f1, f1 + 240), f1)).sort((a, b) => a - b);
  await shot('virage');
  // Vues libres : rasante en travers de la trace de départ, puis aérienne.
  let fx = s1[0] - s0[0], fz = s1[1] - s0[1]; const fl = Math.hypot(fx, fz) || 1; fx /= fl; fz /= fl;
  const rx = -fz, rz = fx, tw = Math.abs(s0[2]);          // droite = avant x haut (comme dome_shots.gd)
  const rp = [s0[0] + fx * 7 + rx * tw, s0[1] + fz * 7 + rz * tw];
  const gy = (x, z) => p.evaluate(([x, z]) => window.__derby.hgt(x, z), [x, z]);
  const cp = [rp[0] + rx * 2.2 - fx * 1.2, rp[1] + rz * 2.2 - fz * 1.2], ct = [rp[0] + fx * .6, rp[1] + fz * .6];
  const views = { rasante: [cp[0], await gy(cp[0], cp[1]) + .5, cp[1], ct[0], await gy(ct[0], ct[1]), ct[1]], aerien: [0, 86, 58, 0, 0, 4], mobilier: [-37, 2.2, 15, -29, .3, 8.4] };
  // Vue aérienne : le toit du Dôme (tout ce qui commence à plus de 13 m) est masqué le temps de la capture.
  const roof = on => p.evaluate(on => { const sc = window.__derby.sky.parent, bb = new THREE.Box3(); if (on) { for (const o of window.__roof || []) o.visible = true; return; }
    window.__roof = []; sc.traverse(o => { if ((o.isMesh || o.isSprite || o.isPoints) && o.visible && o !== window.__derby.sky) { bb.setFromObject(o); if (o.isInstancedMesh && o.count) { const m4 = new THREE.Matrix4(); o.getMatrixAt(0, m4); bb.applyMatrix4(m4); } if (bb.min.y > 13) { o.visible = false; window.__roof.push(o); } } }); }, on);
  const free = async (v, suf) => { if (v === 'aerien') await roof(false); await p.evaluate(c => { window.__derby.DBG.cam = c; }, views[v]); await frames(3); await shot(v + suf); await p.evaluate(() => { window.__derby.DBG.cam = null; }); if (v === 'aerien') await roof(true); };
  await free('rasante', ''); if (arn === 3) await free('mobilier', ''); await free('aerien', '');
  const cut = await p.evaluate(([rp, rx, rz]) => { const o = []; for (let i = 0; i < 25; i++) o.push(window.__derby.rutAt(rp[0] + rx * (i - 12) * .05, rp[1] + rz * (i - 12) * .05).toFixed(3)); return o.join(' '); }, [rp, rx, rz]);
  console.log(`DOME web ${tag} q${q} coupe rutAt (m, -0,6 à +0,6 m) : ${cut}`);
  if (simS > 0) {
    await p.evaluate(() => { window.__derby.player.isP = false; });
    let still = 0;
    for (let k = 0; k < simS * 2; k++) { await frames(30); still += await p.evaluate(() => window.__derby.cars.filter(c => c.alive && Math.hypot(c.vx, c.vz) < .6).length); }
    const al = await p.evaluate(() => [window.__derby.cars.filter(c => c.alive).length, window.__derby.cars.length]);
    console.log(`DOME web ${tag} q${q} match d'IA ${simS} s : arrêts ${still} demi-secondes · vivantes ${al[0]}/${al[1]}`);
    await free('aerien', '_fin'); await free('rasante', '_fin');
  }
  const mean = ft.reduce((a, v) => a + v, 0) / ft.length;
  console.log(`DOME web ${tag} q${q} chargement ${load.toFixed(1)} s · image moyenne ${mean.toFixed(1)} ms · p95 ${ft[Math.floor(ft.length * .95)].toFixed(1)} ms · max ${ft[ft.length - 1].toFixed(1)} ms · erreurs ${errs.length}`);
  const med = tt[tt.length >> 1], tm = tt.reduce((a, v) => a + v, 0) / tt.length;
  console.log(`DOME web ${tag} q${q} virage : image moyenne ${tm.toFixed(1)} ms · médiane ${med.toFixed(1)} ms · p95 ${tt[Math.floor(tt.length * .95)].toFixed(1)} ms · max ${tt[tt.length - 1].toFixed(1)} ms · à-coups ${tt.filter(v => v > 2 * med).length}/${tt.length}`);
  for (const e of errs.slice(0, 5)) console.log('  ', e);
  await b.close(); srv.close();
})();
