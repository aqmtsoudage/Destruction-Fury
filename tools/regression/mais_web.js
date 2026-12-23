// Champ de maïs, jeu web : mêmes poses, mêmes essais et mêmes mesures que mais.gd (pendant Godot).
// Huit voitures, Classique, jour, temps dégagé, Math.random à graine 4242, pas fixe de 1/60 s (horloge virtuelle) ;
// Low en profil téléphone (?mob=1). Temps d'image : SwiftShader, valable en relatif seulement.
// Usage (racine du projet ; Chromium et Playwright installés, three r128 local) :
//   THREE_JS=/chemin/three.min.js [DOCS=/autre/docs] [NUIT=1] [TEMPS=rain] [FIGE=1] node tools/regression/mais_web.js <qualité 0-3> <préfixe> <vues> [images_mesurées] [voiture] [largeur]
// NUIT et TEMPS n'agissent qu'avec ARENE=0, 1 ou 6 (lumière unique ailleurs).
// « parcours » et « partie » abîment la voiture : à lancer à part des poses.
// FIGE=1 : temps d'image avec les voitures à l'arrêt (scène identique avant et après un changement).
// Vues : poses et caméras de mais.gd, « accrochage », « parcours », « partie » ; « @0.35 » fige la phase du front.
const { chromium } = require('playwright');
const fs = require('fs'), http = require('http'), path = require('path');
const [q, prefix, views, nTime, carId, width] = [+process.argv[2], process.argv[3], process.argv[4].split(',').filter(Boolean), +(process.argv[5] || 0), process.argv[6] || 'jp', +(process.argv[7] || 960)];
const QP = [{mat:0,res:60,sh:1,rf:0,gr:0,cr:40,dc:40,pt:50,li:0,tx:0,lod:3},{mat:1,res:100,sh:3,rf:0,gr:0,cr:80,dc:70,pt:75,li:0,tx:1,lod:2},
  {mat:2,res:100,sh:5,rf:1,gr:70,cr:100,dc:100,pt:100,li:2,tx:2,lod:2},{mat:3,res:100,sh:5,rf:2,gr:100,cr:100,dc:100,pt:100,li:2,tx:3,lod:1}];
const PI = Math.PI;
const POSES = {depart:[0,-44,0,0],rangs:[0,-53,0,14],debouche:[0,-42,0,14],cuvette:[0,-20,0,14],boucle:[-34,-56,PI/2,18],virage:[74,46,2.35,14],raccourci:[64,-45,0,14],ouest:[-22,0,-PI/2,14]};
const CAMS = {ensemble:[-34,34,-92,6,0,8],dessus:[0,150,-.1,0,0,0],mare:[-49,2.6,-17,-63,0,-23],grange:[-52,3,6,-73,2.6,-7],silo:[-20,3,20,24,9,96]};
const RIVALS = [[7,2,2.6],[-13,9,1.2],[21,12,-2.2],[-30,-4,1.8],[34,-8,-1.2],[-6,24,3],[48,4,-1.6]];
const PARCOURS = [[0,-42],[0,-10],[0,30],[0,48],[18,56],[52,53],[64,40],[64,0],[64,-40],[52,-53],[18,-56],[-28,-56],[-66,-50],[-86,-20],[-86,20],[-60,6],[-30,0],[10,6],[44,0],[84,0],[80,40],[54,38],[24,14],[-24,-14],[-50,-36],[-28,-56]];
const root = process.env.DOCS || path.join(__dirname, '..', '..', 'docs');
const TYPES = {'.html':'text/html','.js':'text/javascript','.json':'application/json','.jpg':'image/jpeg','.png':'image/png','.webp':'image/webp','.gz':'application/octet-stream','.svg':'image/svg+xml'};
const srv = http.createServer((rq, rs) => {
  const f = path.join(root, decodeURIComponent(rq.url.split('?')[0]).replace(/^\/$/, '/index.html'));
  if (!f.startsWith(root) || !fs.existsSync(f)) { rs.writeHead(404); return rs.end(); }
  rs.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(rs);
});
(async () => {
  await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const ctx = await b.newContext({ viewport: { width, height: Math.round(width * 9 / 16) } });
  await ctx.addInitScript(([qs, car, night, wx, arn]) => {
    const set = (k, v) => localStorage.setItem('bf_' + k, JSON.stringify(v));
    set('qset', qs); set('arena', arn); set('mode', 'classic'); set('night', night); set('wx', wx); set('cam', 0); set('opp', 7); set('type', car);
    let s = 4242; Math.random = () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
    let vt = 0, last = performance.now(); window.__frames = 0; window.__ft = [];
    window.requestAnimationFrame = cb => setTimeout(() => { const n = performance.now(); window.__ft.push(n - last); last = n; window.__frames++; vt += 1000 / 60; if (window.__hook) window.__hook(); cb(vt); }, 0);
  }, [QP[q], carId, process.env.NUIT === '1', process.env.TEMPS || 'clear', +(process.env.ARENE || 8)]);
  const p = await ctx.newPage(), errs = [];
  p.on('pageerror', e => errs.push('PAGEERROR ' + e.message));
  p.on('console', m => { if (m.type() === 'error' && !/fonts|ERR_FAILED/.test(m.text())) errs.push(m.text().slice(0, 300)); });
  await p.route('**/*', r => {
    const u = r.request().url();
    if (u.includes('three.min.js')) return r.fulfill({ body: fs.readFileSync(process.env.THREE_JS || '/tmp/furycheck/three.min.js'), contentType: 'application/javascript' });
    if (!u.startsWith('http://127.0.0.1')) return r.abort();
    r.continue();
  });
  const t0 = Date.now();
  await p.goto(`http://127.0.0.1:${srv.address().port}/index.html${q === 0 ? '?mob=1' : ''}`);
  await p.waitForFunction("document.getElementById('ld').hidden && !document.getElementById('go').disabled", null, { timeout: 600000, polling: 300 });
  // Rendu coupé hors des captures et des mesures : la simulation tourne bien plus vite.
  await p.evaluate(() => { const R = window.__derby.renderer, r0 = R.render; window.__draw = false; R.render = function (...a) { if (window.__draw) return r0.apply(R, a); }; window.__derby.startGame(); });
  await p.waitForFunction("window.__derby.state==='play'", null, { timeout: 600000, polling: 100 });
  console.log(`CHARGEMENT_S ${((Date.now() - t0) / 1000).toFixed(1)} q=${q}`);
  const frames = n => p.evaluate(n => new Promise(r => { const f0 = window.__frames, w = () => window.__frames >= f0 + n ? r() : setTimeout(w, 4); w(); }), n);
  const shot = async name => {
    await p.evaluate(() => { window.__draw = true; const c = document.getElementById('gl'); window.__hid = []; for (const e of document.querySelectorAll('body *')) if (e !== c && !e.contains(c) && getComputedStyle(e).visibility !== 'hidden') { window.__hid.push(e); e.style.visibility = 'hidden'; } });
    await frames(2);
    await p.screenshot({ path: `${prefix}_${name}.png`, timeout: 180000 });
    await p.evaluate(() => { window.__draw = false; for (const e of window.__hid) e.style.visibility = ''; });
    console.log('CAPTURE', name);
  };
  await p.evaluate(([RIV]) => {
    const D = window.__derby;
    window.__put = (c, x, z, h, v) => { c.x = x; c.z = z; c.y = c.gP = D.hgt(x, z); c.h = h; c.vx = Math.sin(h) * v; c.vz = Math.cos(h) * v; c.vy = 0; c.w = 0; c.vy = 0; c.pit = c.rol = 0; c.flip = 0; };
    window.__riv = () => { let k = 0; for (const c of D.cars) if (c !== D.player) { window.__put(c, ...RIV[k++], 0); c.hold = true; } };
    // Pose : la voiture est menée à vitesse constante pendant 80 images (la caméra se cale derrière elle).
    window.__pose = (x, z, h, v) => { let n = 0; const sx = Math.sin(h) * v / 60, sz = Math.cos(h) * v / 60, x0 = x + sx * 30, z0 = z + sz * 30; return new Promise(r => { window.__hook = () => { n++; const k = Math.min(0, n - 80); window.__put(D.player, x0 + sx * k, z0 + sz * k, h, v); if (n >= 80) { window.__hook = null; r(); } }; }); };
  }, [RIVALS]);
  if (views.includes('partie')) {
    const r = await p.evaluate(async () => {
      const D = window.__derby, cs = D.cars, rows = [], last = cs.map(c => [c.x, c.z]), z = { cuvette: 0, mais: 0, boucle: 0 }; let st = 0, out = 0, hm = 0, f = 0; const hp0 = cs.reduce((a, c) => a + c.hp, 0);
      const src = cs.find(c => c.ai); D.player.ai = Object.assign({}, src.ai); const P = D.player;
      const sd = (x, zz) => { const qx = Math.abs(x) - 68, qz = Math.abs(zz) - 36.5; return Math.hypot(Math.max(qx, 0), Math.max(qz, 0)) + Math.min(Math.max(qx, qz), 0) - 26.5; };
      await new Promise(r => { window.__hook = () => { cs.forEach((c, i) => { if (!c.alive) return; const h = c.y - D.hgt(c.x, c.z); hm = Math.max(hm, h); if (sd(c.x, c.z) > .5) out++; if (f % 12 === 0) { rows.push([(f / 60).toFixed(2), i, c.type || '', c.x.toFixed(2), c.z.toFixed(2), Math.hypot(c.vx, c.vz).toFixed(1), h.toFixed(2)].join(',')); z[Math.hypot(c.x / 50, c.z / 33) < 1 ? 'cuvette' : sd(c.x, c.z) > -14 ? 'boucle' : 'mais']++; } if (f % 240 === 239) { if (Math.hypot(c.x - last[i][0], c.z - last[i][1]) < 1) st++; last[i] = [c.x, c.z]; } }); if (++f >= 1200) { window.__hook = null; r(); } }; });
      P.ai = null; return { rows, st, out, hm, z, alive: cs.filter(c => c.alive).length, n: cs.length, dh: hp0 - cs.reduce((a, c) => a + Math.max(0, c.hp), 0) };
    });
    fs.writeFileSync(`${prefix}_partie.csv`, 't,voiture,type,x,z,v,hauteur\n' + r.rows.join('\n') + '\n');
    console.log(`PARTIE voitures=${r.n} vivantes=${r.alive} arrets_4s=${r.st} sorties=${r.out} hauteur_max=${r.hm.toFixed(2)} pv_perdus=${r.dh.toFixed(0)} presence=${JSON.stringify(r.z)}`);
  }
  if (views.includes('parcours')) {
    const r = await p.evaluate(async P => {
      const D = window.__derby, c = D.player; let q = 0; const away = [[30, -36], [52, -24], [50, 22], [-50, 38], [-14, 44], [14, -44], [82, -36]]; D.cars.forEach(o => { if (o !== c) { window.__put(o, ...away[q++], 0, 0); o.hold = true; } });   // rivaux immobiles, hors du parcours
      const K = (k, d) => window.dispatchEvent(new KeyboardEvent(d ? 'keydown' : 'keyup', { key: k, code: k, bubbles: true }));
      window.__put(c, ...P[0], 0, 6); let k = 1, n = 0, air = 0, run = 0, am = 0, hm = 0, vm = 0, st = 0, w = '', tilt = 0, bk = 0, still = 0, nb = 0; const down = {}; const set = (key, on) => { if (!!down[key] !== on) { down[key] = on; K(key, on); } };
      await new Promise(r => { window.__hook = () => { while (k < P.length && Math.hypot(P[k][0] - c.x, P[k][1] - c.z) < 7) k++; if (k >= P.length || n > 6000) { ['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].forEach(a => set(a, false)); window.__hook = null; return r(); }
        let e = Math.atan2(P[k][0] - c.x, P[k][1] - c.z) - c.h; e -= Math.round(e / 6.283185) * 6.283185; const sp = Math.hypot(c.vx, c.vz), d1 = [P[k][0] - c.x, P[k][1] - c.z], d2 = k + 1 < P.length ? [P[k + 1][0] - P[k][0], P[k + 1][1] - P[k][1]] : d1;
        const th = Math.abs(Math.atan2(d1[0] * d2[1] - d1[1] * d2[0], d1[0] * d2[0] + d1[1] * d2[1])), vc = k + 1 < P.length ? Math.max(9, 26 - 17 * Math.min(1, th / 1.5)) : 26, back = bk > 0;
        if (back) bk--; still = sp < .8 && !back ? still + 1 : 0; if (still > 60) { still = 0; bk = 75; nb++; }
        const br = back || sp > Math.sqrt(vc * vc + 12 * Math.max(0, Math.hypot(...d1) - 7)) || Math.abs(e) > .7 && sp > 11; set('ArrowDown', br); set('ArrowUp', !br); set('ArrowLeft', back ? e < 0 : e > .1); set('ArrowRight', back ? e > 0 : e < -.1); n++;
        const h = c.y - D.hgt(c.x, c.z); if (h > .45) { air++; if (++run > am) { am = run; w = `(${c.x.toFixed(0)} ; ${c.z.toFixed(0)})`; } } else run = 0; hm = Math.max(hm, h); vm = Math.max(vm, sp); if (sp < .8 && n > 60) st++; }; });
      return { k, n, air, am, hm, vm, st, nb, w, hp: c.hp };
    }, PARCOURS);
    console.log(`PARCOURS voiture=${carId} points=${r.k}/${PARCOURS.length} duree=${(r.n / 60).toFixed(1)} s vmax=${r.vm.toFixed(1)} m/s en_l_air=${(r.air / 60).toFixed(2)} s plus_long=${(r.am / 60).toFixed(2)} s en ${r.w} hauteur_max=${r.hm.toFixed(2)} arret=${r.st} marches_arriere=${r.nb} pv=${r.hp.toFixed(0)}`);
  }
  for (const v0 of views) {
    const [v, ph] = v0.split('@');
    if (v === 'partie' || v === 'parcours') continue;
    if (ph) await p.evaluate(x => { window.__derby.DBG.front = x; }, +ph);
    await p.evaluate(() => window.__riv());
    if (v === 'accrochage') {
      const hp0 = await p.evaluate(() => { const D = window.__derby, o = D.cars.find(c => c !== D.player); window.__acc = o; return D.player.hp; });
      await p.evaluate(() => window.__pose(0, -24, 0, 12));
      await p.evaluate(() => { window.__put(window.__acc, .6, 9, Math.PI, 11); });
      await p.keyboard.down('ArrowUp');
      const hit = await p.evaluate(() => new Promise(r => { const c = window.__derby.player; let n = 0, v = [c.vx, c.vz]; window.__hook = () => { n++; const d = Math.hypot(c.vx - v[0], c.vz - v[1]); v = [c.vx, c.vz]; if (d > 2 || n > 120) { window.__hook = null; r(n); } }; }));
      await frames(4); await shot('choc'); await p.keyboard.up('ArrowUp');
      await p.keyboard.down('ArrowDown'); await frames(80); await p.keyboard.up('ArrowDown');
      await p.keyboard.down('ArrowUp'); await p.keyboard.down('ArrowLeft'); await frames(45); await p.keyboard.up('ArrowLeft'); await frames(130); await p.keyboard.up('ArrowUp');
      await shot('reprise');
      const r = await p.evaluate(() => { const c = window.__derby.player; return [c.hp, Math.hypot(c.vx, c.vz), c.x, c.z]; });
      console.log(`ACCROCHAGE choc_image=${hit} pv ${hp0.toFixed(0)} -> ${r[0].toFixed(0)} vitesse_reprise ${r[1].toFixed(1)} m/s position (${r[2].toFixed(0)} ; ${r[3].toFixed(0)})`);
      continue;
    }
    if (POSES[v]) await p.evaluate(a => window.__pose(...a), POSES[v]);
    else await p.evaluate(c => { window.__derby.DBG.cam = c; }, CAMS[v]);
    await shot(v0.replace('@', '_f').replace('.', ''));
    await p.evaluate(() => { window.__derby.DBG.cam = null; });
  }
  if (nTime) for (const ph of [0, .36]) {
    await p.evaluate(x => { window.__derby.DBG.front = x; window.__riv(); }, ph);
    await p.evaluate(a => window.__pose(...a), POSES.debouche);
    await p.evaluate(h => { for (const c of window.__derby.cars) c.hold = h; window.__draw = true; }, !!process.env.FIGE);
    await frames(6);
    const f0 = await p.evaluate(() => window.__ft.length); await frames(nTime);
    const d = (await p.evaluate(([a, n]) => window.__ft.slice(a, a + n), [f0, nTime])).sort((a, b) => a - b), info = await p.evaluate(() => { const i = window.__derby.renderer.info.render; return [i.calls, i.triangles]; });
    await p.evaluate(() => { window.__draw = false; });
    console.log(`TEMPS_IMAGE_MS q=${q} phase=${ph} moyenne ${(d.reduce((a, v) => a + v, 0) / d.length).toFixed(1)} mediane ${d[d.length >> 1].toFixed(1)} p95 ${d[Math.floor(d.length * .95)].toFixed(1)} max ${d[d.length - 1].toFixed(1)} (${nTime} images, ${width} px) appels ${info[0]} triangles ${info[1]}`);
  }
  console.log('ERREURS', errs.length); for (const e of errs.slice(0, 6)) console.log('  ', e);
  await b.close(); srv.close();
})();
