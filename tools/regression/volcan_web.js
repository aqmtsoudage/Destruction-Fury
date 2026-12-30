// Le réveil du volcan, jeu web : mêmes poses, mêmes caméras, mêmes épreuves et mêmes mesures que volcan.gd (pendant Godot).
// Huit véhicules, Math.random à graine 4242, pas fixe de 1/60 s (horloge virtuelle) ; Low en profil téléphone (?mob=1).
// Temps d'image : SwiftShader, valable en relatif seulement.
// Usage (racine du projet ; Chromium et Playwright installés, three r128 local) :
//   THREE_JS=/chemin/three.min.js [DOCS=/autre/docs] [MODE=classic|fury|nawak] [ARENE=<n>] [FIGE=1] [TRACE=1] [DEBUT=48] [JS="réglage à essayer"] node tools/regression/volcan_web.js <qualité 0-3> <préfixe> <vues> [images_mesurées] [véhicules] [largeur]
// Vues, séparées par des virgules : clé de POSES (suffixe « #a » : vue aérienne, « #k » : cockpit) ou de CAMS, suivie au besoin
// de « @s » : instant du réveil figé (10 sommeil, 26 premiers signes, 45 réveil, 110 grand spectacle) ; « tour », « tour_inverse »,
// « !x;y;z;tx;ty;tz » : caméra libre ; « saut », « gabarit », « trou », « bombes », « partie » : voir volcan.gd. [véhicules] : identifiants séparés par des virgules pour les épreuves de
// conduite ; le premier sert aux poses et aux mesures. ARENE=<n> : temps d'image d'une autre arène, même banc (pose « depart ») ; INSTANT=<s> : un autre instant du réveil que 160.
const { chromium } = require('playwright');
const fs = require('fs'), http = require('http'), path = require('path');
const [q, prefix, views, nTime, ids, width] = [+process.argv[2], process.argv[3], process.argv[4].split(',').filter(Boolean), +(process.argv[5] || 0), (process.argv[6] || 'g1').split(','), +(process.argv[7] || 960)];
const QP = [{mat:0,res:60,sh:1,rf:0,gr:0,cr:40,dc:40,pt:50,li:0,tx:0,lod:3},{mat:1,res:100,sh:3,rf:0,gr:0,cr:80,dc:70,pt:75,li:0,tx:1,lod:2},
  {mat:2,res:100,sh:5,rf:1,gr:70,cr:100,dc:100,pt:100,li:2,tx:2,lod:2},{mat:3,res:100,sh:5,rf:2,gr:100,cr:100,dc:100,pt:100,li:2,tx:3,lod:1}];
// Poses, caméras, rivaux et tour : lus dans volcan.gd, une seule liste pour les deux versions.
const gd = fs.readFileSync(path.join(__dirname, 'volcan.gd'), 'utf8'), blk = n => gd.match(new RegExp('^const ' + n + ' := ([\\[{][\\s\\S]*?[\\]}])\\n(?=const|##|\\n)', 'm'))[1];
const js = s => Function('return ' + s.replace(/Vector3\(([^)]*)\)/g, '[$1]'))();
const POSES = js(blk('POSES')), CAMS = js(blk('CAMS')), RIVALS = js(blk('RIVALS')), TOUR = js(blk('TOUR')), SAUT_V = js(blk('SAUT_V')), TROU = js(blk('TROU')), BOMBES = js(blk('BOMBES'));
const root = process.env.DOCS || path.join(__dirname, '..', '..', 'docs'), ARENE = +(process.env.ARENE || 12), EPR = ['partie', 'tour', 'tour_inverse', 'saut', 'gabarit', 'trou', 'bombes'];
const TYPES = {'.html':'text/html','.js':'text/javascript','.json':'application/json','.jpg':'image/jpeg','.png':'image/png','.webp':'image/webp','.gz':'application/octet-stream','.svg':'image/svg+xml'};
const srv = http.createServer((rq, rs) => {
  const f = path.join(root, decodeURIComponent(rq.url.split('?')[0]).replace(/^\/$/, '/index.html'));
  if (!f.startsWith(root) || !fs.existsSync(f)) { rs.writeHead(404); return rs.end(); }
  rs.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(rs);
});
async function session(b, carId, first) {
  const ctx = await b.newContext({ viewport: { width, height: Math.round(width * 9 / 16) } });
  await ctx.addInitScript(([qs, car, mode, arn]) => {
    const set = (k, v) => localStorage.setItem('bf_' + k, JSON.stringify(v));
    set('qset', qs); set('arena', arn); set('mode', mode); set('night', false); set('wx', 'clear'); set('cam', 0); set('opp', 7); set('type', car);
    let s = 4242; Math.random = () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
    let vt = 0, last = performance.now(); window.__frames = 0; window.__ft = [];
    window.requestAnimationFrame = cb => setTimeout(() => { const n = performance.now(); window.__ft.push(n - last); last = n; window.__frames++; vt += 1000 / 60; if (window.__pin) window.__pin(); if (window.__hook) window.__hook(); cb(vt); }, 0);
  }, [QP[q], carId, process.env.MODE || 'classic', ARENE]);
  const p = await ctx.newPage(), errs = [];
  p.on('pageerror', e => errs.push('PAGEERROR ' + e.message + ' ' + (e.stack || '').split('\n')[1]));
  p.on('console', m => { if ((m.type() === 'error' || m.type() === 'warning') && !/fonts|ERR_FAILED|GPU stall|swiftshader/i.test(m.text())) errs.push(m.text().replace(/^[\s\S]*?(ERROR: )/, '$1').slice(0, 500)); });
  await p.route('**/*', r => {
    const u = r.request().url();
    if (u.includes('three.min.js')) return r.fulfill({ body: fs.readFileSync(process.env.THREE_JS || '/tmp/furycheck/three.min.js'), contentType: 'application/javascript' });
    if (!u.startsWith('http://127.0.0.1')) return r.abort();
    r.continue();
  });
  const t0 = Date.now();
  await p.goto(`http://127.0.0.1:${srv.address().port}/index.html${q === 0 ? '?mob=1' : ''}`);
  await p.waitForFunction("document.getElementById('ld').hidden && !document.getElementById('go').disabled", null, { timeout: 300000, polling: 300 }).catch(e => { errs.push('CHARGEMENT ' + e.message); });
  // Rendu coupé hors des captures et des mesures : la simulation tourne bien plus vite.
  await p.evaluate(() => { const R = window.__derby.renderer, r0 = R.render; window.__draw = false; R.render = function (...a) { if (window.__draw) return r0.apply(R, a); }; window.__derby.startGame(); });
  await p.waitForFunction("window.__derby.state==='play'", null, { timeout: 120000, polling: 100 });
  console.log(`CHARGEMENT_S ${((Date.now() - t0) / 1000).toFixed(1)} q=${q} voiture=${carId} mode=${process.env.MODE || 'classic'}`);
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
    window.__put = (c, x, z, h, v) => { c.x = x; c.z = z; c.y = c.gP = D.hgt(x, z); c.h = h; c.vx = Math.sin(h) * v; c.vz = Math.cos(h) * v; c.vy = 0; c.w = 0; c.pit = c.rl = c.rw = c.pq = 0; c.flip = 0; };
    window.__riv = () => { let k = 0; for (const c of D.cars) if (c !== D.player && RIV[k]) { window.__put(c, ...RIV[k++], 0); } };
    /* seul en piste : les rivaux sont remis sous le sol à chaque image (deux voitures écartées de plus de 1,1 m en hauteur ne se touchent pas) et dispensés de la règle « sans choc = éliminé », qui finirait la partie */
    window.__alone = on => { window.__pin = on ? () => { let k = 0; for (const c of D.cars) if (c !== D.player) { window.__put(c, -30 + 8 * k++, 0, 0, 0); c.y = -60; c.lastHitT = 1e9; } } : null; if (on) window.__pin(); else { for (const c of D.cars) if (c !== D.player) c.lastHitT = D.simT; window.__riv(); } };
    window.__pose = (x, z, h, v, m) => { D.camMode = m; let n = 0; const sx = Math.sin(h) * v / 60, sz = Math.cos(h) * v / 60, x0 = x + sx * 30, z0 = z + sz * 30; return new Promise(r => { window.__hook = () => { n++; const k = Math.min(0, n - 80); window.__put(D.player, x0 + sx * k, z0 + sz * k, h, v); if (n >= 80) { window.__hook = null; r(); } }; }); };
    window.__key = {}; window.__set = (key, on) => { if (!!window.__key[key] !== on) { window.__key[key] = on; window.dispatchEvent(new KeyboardEvent(on ? 'keydown' : 'keyup', { key, code: key, bubbles: true })); } };
    window.__off = () => ['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].forEach(a => window.__set(a, false));
  }, [RIVALS]);
  if (first && views.includes('trou')) for (const l of await p.evaluate(async ([T, L]) => {
    const D = window.__derby, q = D.VO.PT[0], cs = D.cars.filter(c => c !== D.player).slice(0, T.length), dead = {}, gone = {}, pos = {}, tr = {}; for (const c of D.cars) { const k = cs.indexOf(c); c.hold = k < 0 || k === 4; /* la dernière reste frein serré au bord ; les autres rivaux ne gênent pas */ if (k >= 0) { c.think = () => {}; Object.assign(c.in, { thr: 0, brk: 0, st: 0, hb: false }); } } window.__riv(); window.__put(D.player, 70, 20, 0, 0);
    /* deux débris au milieu du trou, l'un qui tombe, l'autre déjà posé (fondu dans une page commune, donc sans objet) : ils doivent brûler */
    const deb = [0, 1].map(k => { const o = new THREE.Mesh(D.DB.geo, D.DB.mat); o.position.set(q[0] + k, D.hgt(q[0] + k, q[1]) + .05, q[1]); D.scene.add(o); D.DB.add(o, .04, 0, 0, 0); const d = D.DB.debris[D.DB.debris.length - 1]; if (k) { d.rest = true; D.DB.rest(d); } return d; });
    const w = D.cars[D.cars.length - 1], q1 = D.VO.PT[1]; let slept = false; window.__put(w, q1[0], q1[1], 0, 0); /* une épave endormie là où s'ouvre le deuxième trou */
    let f = 0; await new Promise(r => { window.__hook = () => { const t = D.VOW.force = 31 + f / 60; if (f === 60) { w.die(); w.cool(); } else if (f === 270) { w.vx = w.vy = w.vz = w.w = w.rw = w.pq = 0; w.sp = [w.x, w.y, w.z, w.h, w.rl, w.pit]; w.slp = w.fin = 1; } else if (f === 290) slept = !!w.slp && !w.sk; D.player.lastHitT = D.simT;
      cs.forEach((c, k) => { const a = .6 + k * 6.2832 / T.length; if (t >= T[k][2] && !pos[k]) { pos[k] = 1; window.__put(c, q[0] + Math.sin(a) * T[k][0], q[1] + Math.cos(a) * T[k][0], a + Math.PI + T[k][3], T[k][1]); } if (!c.alive && !dead[k]) dead[k] = t.toFixed(2); if (!c.root.visible && !gone[k]) gone[k] = t.toFixed(2); if (L && f % 30 === 0) (tr[k] = tr[k] || []).push([+t.toFixed(1), +c.x.toFixed(1), +c.z.toFixed(1), +Math.hypot(c.vx, c.vz).toFixed(1)]); });
      if (++f > 780) { window.__hook = null; r(); } }; });
    D.VOW.force = 10; for (const c of D.cars) { c.hold = false; delete c.think; } return [`debris restants=${deb.filter(d => D.DB.debris.includes(d)).length} (pose fondu : ${deb[1].o ? 'non' : 'oui'})`, `epave endormie=${slept} : ${w.sk && !w.root.visible ? 'engloutie, disparue' : 'RESTEE'}`].concat(cs.map((c, k) => `depart=${T[k][0]} m a ${T[k][1]} m/s mise_en_place=${T[k][2]} s : ${c.alive ? 'en vie' : c.fell ? 'englouti' : 'hors service'}, eliminee a ${dead[k] || '-'}, disparue a ${gone[k] || '-'}, y=${c.y.toFixed(1)}` + (L ? ' ' + JSON.stringify(tr[k]) : ''))); }, [TROU, !!process.env.TRACE])) console.log('TROU ' + l);
  if (first && views.includes('bombes')) {
    const o = await p.evaluate(async L => {
      const D = window.__derby, B = D.VOB, cs = D.cars.filter(c => c !== D.player).slice(0, L.length), seen = new Map(), hits = [], hp0 = []; for (const c of D.cars) c.hold = true; window.__riv(); window.__put(D.player, 0, -66, 0, 0);
      const op = (x, z) => D.clr(x, z) >= 2.5 && D.voRf(x, z) >= 100 && !D.VO.PT.some(q => Math.hypot(x - q[0], z - q[1]) < q[2] * 1.2);
      D.VOW.force = 40; const run = n => new Promise(r => { let f = 0; window.__hook = () => { if (f >= n) { window.__hook = null; return r(); } const t = D.VOW.force = window.__t0 + ++f / 60; for (const c of D.cars) c.lastHitT = D.simT; for (const b of B.L) seen.set(b.t, b);
        if (!hits.length && t > 53.7) cs.forEach((c, k) => { const b = B.L[k], dx = L[k] ? L[k] + c.T.W / 2 : 0; hits.push(b); window.__put(c, b.x + (op(b.x + dx, b.z) ? dx : -dx), b.z, 0, 0); hp0.push(c.hp); }); }; });
      window.__run = async (t0, n) => { window.__t0 = t0; await run(n); }; window.__bo = () => ({ hits: hits.map((b, k) => [Object.keys(D.TYPES).find(i => D.TYPES[i] === cs[k].T), L[k], b.r, b.t, hp0[k], cs[k].hp, cs[k].alive]), all: [...seen.values()].map(b => [b.t, b.x, b.z, b.y, op(b.x, b.z)]) });
      B.t = 1e9; await window.__run(52, 1); B.sd = 4242; await window.__run(52.02, 150); return [hits[1].x, hits[1].y, hits[1].z, hits[1].t];
    }, BOMBES), t1 = o[3]; let t = 52.02 + 150 / 60;
    await p.evaluate(c => { window.__derby.DBG.cam = c; }, [o[0] + 7, o[1] + 3.4, o[2] - 13, o[0], o[1] + 2.6, o[2]]);
    for (const [q, n] of [[-.45, 'lueur'], [-.12, 'chute'], [.2, 'impact'], [.9, 'apres']]) { const k = Math.round((t1 + q - t) * 60); await p.evaluate(a => window.__run(...a), [t, k]); t += k / 60; if (prefix !== '-') await shot('bombe_' + n); }
    await p.evaluate(a => window.__run(...a), [t, Math.round((97 - t) * 60)]);
    const r = await p.evaluate(() => { const D = window.__derby, r = window.__bo(); D.DBG.cam = null; D.VOW.force = 10; for (const c of D.cars) c.hold = false; return r; });
    for (const h of r.hits) console.log(`BOMBE voiture=${h[0]} distance=${h[1].toFixed(1)} m souffle=${h[2].toFixed(1)} m impact=${h[3].toFixed(1)} s pv ${h[4].toFixed(0)} -> ${h[5].toFixed(0)} vivante=${h[6]}`);
    console.log(`BOMBES n=${r.all.length} de 52 a 97 s, hors de l'aire=${r.all.filter(a => !a[4]).length}, caldeira=${r.all.filter(a => a[3] < 1.2).length} : ` + r.all.slice(0, 26).map(a => `${a[0].toFixed(1)}(${a[1].toFixed(0)};${a[2].toFixed(0)})`).join(' '));
  }
  if (first && views.includes('partie')) {
    const r = await p.evaluate(async T0 => {
      const D = window.__derby, cs = D.cars, rows = [], last = cs.map(c => [c.x, c.z]), z = { caldeira: 0, corniche: 0, tunnel: 0, tremplin: 0 }, tun = new Set(); let lava = '', st = 0, wh = '', out = 0, hm = 0, f = 0, flips = 0; const hp0 = cs.reduce((a, c) => a + (c === D.player ? 0 : c.hp), 0);
      if (D.VOW) D.VOW.force = -1; if (T0) { D.simT = T0; for (const c of cs) c.lastHitT = T0; } const P = D.player; P.ai = Object.assign({}, cs.find(c => c.ai).ai);
      const zone = c => c.x < -78 && c.z > -34 && c.z < 26 ? 'tunnel' : Math.hypot(c.x - 58, c.z + 25) < 16 ? 'tremplin' : c.y > 1.6 ? 'corniche' : 'caldeira';
      await new Promise(r => { window.__hook = () => { if (P.alive) P.hp = 100; cs.forEach((c, i) => { if (c.sk && !c.vu) { c.vu = 1; lava += `${Object.keys(D.TYPES).find(k => D.TYPES[k] === c.T)}@${D.simT.toFixed(0)}(${c.sk.i}) `; } if (!c.alive) return; const h = c.y - D.hgt(c.x, c.z); hm = Math.max(hm, h); if (D.sdf(c.x, c.z) > .5) out++;
          if (f % 12 === 0) { rows.push([(f / 60).toFixed(2), i, c.x.toFixed(2), c.z.toFixed(2), Math.hypot(c.vx, c.vz).toFixed(1), h.toFixed(2)].join(',')); const k = zone(c); z[k]++; if (k === 'tunnel') tun.add(i); if (Math.abs(c.rl) > 1.2 || Math.abs(c.pit) > 1.2) flips++; }
          if (f % 240 === 239 && c !== P) { if (Math.hypot(c.x - last[i][0], c.z - last[i][1]) < 1) { st++; wh += `(${c.x.toFixed(0)};${c.z.toFixed(0)}) `; } last[i] = [c.x, c.z]; } });
        if (++f >= 4500 || cs.filter(c => c.alive).length < 2) { window.__hook = null; r(); } }; });
      P.ai = null; if (D.VOW) D.VOW.force = 10; return { lava, rows, st, wh, out, hm, z, flips, tun: tun.size, t: f / 60, types: cs.map(c => Object.keys(D.TYPES).find(k => D.TYPES[k] === c.T) || '?').join(' '), alive: cs.filter(c => c.alive).length, n: cs.length, dh: hp0 - cs.reduce((a, c) => a + (c === P ? 0 : Math.max(0, c.hp)), 0) };
    }, +(process.env.DEBUT || 0));
    fs.writeFileSync(`${prefix}_partie.csv`, 't,vehicule,x,z,v,hauteur\n' + r.rows.join('\n') + '\n');
    console.log(`PARTIE mode=${process.env.MODE || 'classic'} duree=${r.t.toFixed(0)} s vehicules=${r.n} (${r.types}) vivants=${r.alive} arrets_4s=${r.st} ${r.wh} sorties=${r.out} hauteur_max=${r.hm.toFixed(2)} retournes_x0.2s=${r.flips} pv_perdus=${r.dh.toFixed(0)} presence=${JSON.stringify(r.z)} vehicules_passes_au_tunnel=${r.tun} engloutis=${r.lava || 'aucun'}`);
  }
  await p.evaluate(() => { const V = window.__derby.VOW; if (V) V.force = 10; });
  for (const [name, P] of [['tour', TOUR], ['tour_inverse', TOUR.slice().reverse()]]) if (views.includes(name)) {
    const r = await p.evaluate(async P => {
      const D = window.__derby, c = D.player; window.__alone(true); window.__put(c, ...P[0], Math.atan2(P[1][0] - P[0][0], P[1][1] - P[0][1]), 8);
      let k = 1, n = 0, run = 0, am = 0, vm = 0, tilt = 0, bk = 0, still = 0, nb = 0, hs = c.hp, dist = 0, ci = 0; const hits = [], trace = [], hp0 = c.hp, set = window.__set;
      await new Promise(r => { window.__hook = () => { c.lastHitT = D.simT; while (k < P.length && Math.hypot(P[k][0] - c.x, P[k][1] - c.z) < 7) k++; if (k >= P.length || n > 9000 || !c.alive) { window.__off(); window.__hook = null; return r(); }
        const d1 = [P[k][0] - c.x, P[k][1] - c.z], L = Math.hypot(...d1), sp = Math.hypot(c.vx, c.vz); let e = Math.atan2(...d1) - c.h; e -= Math.round(e / 6.283185) * 6.283185;
        const d2 = k + 1 < P.length ? [P[k + 1][0] - P[k][0], P[k + 1][1] - P[k][1]] : d1, th = Math.abs(Math.atan2(d1[0] * d2[1] - d1[1] * d2[0], d1[0] * d2[0] + d1[1] * d2[1])), vc = Math.max(9, 26 - 17 * Math.min(1, th / 1.3)), back = bk > 0;
        if (back) bk--; still = sp < .8 && !back ? still + 1 : 0; if (still > 60) { still = 0; bk = 75; nb++; hits.push(`  ARRET en (${c.x.toFixed(0)} ; ${c.z.toFixed(0)}) vers le point ${k}`); }
        const br = back || sp > Math.sqrt(vc * vc + 11 * Math.max(0, L - 7)) || Math.abs(e) > .7 && sp > 11; set('ArrowDown', br); set('ArrowUp', !br); set('ArrowLeft', back ? e < 0 : e > .08); set('ArrowRight', back ? e > 0 : e < -.08); n++; dist += sp / 60; if (n % 30 === 1) trace.push([k, +c.x.toFixed(0), +c.z.toFixed(0)]);
        run = c.air ? run + 1 : 0; am = Math.max(am, run); vm = Math.max(vm, sp); tilt = Math.max(tilt, Math.abs(c.rl), Math.abs(c.pit)); const q = D.camera.position; if (n > 40 && (D.psdf(q.x, q.z, c) > 2.6 || q.y > D.hgt(q.x, q.z) + D.voRf(q.x, q.z) - .2)) ci++;
        if (c.hp < hs - 2) { hits.push(`  CHOC en (${c.x.toFixed(0)} ; ${c.z.toFixed(0)}) vers le point ${k} : pv ${hs.toFixed(0)} -> ${c.hp.toFixed(0)}, ${sp.toFixed(0)} m/s`); hs = c.hp; } }; });
      const o = { k, n, am, vm, nb, dist, ci, tilt: tilt * 57.3, hp0, hp: c.hp, hits, trace }; c.hp = 100; window.__alone(false); return o;
    }, P);
    for (const h of r.hits) console.log(h);
    if (process.env.TRACE) console.log(JSON.stringify(r.trace));
    console.log(`${name.toUpperCase()} voiture=${carId} points=${r.k}/${P.length} duree=${(r.n / 60).toFixed(1)} s distance=${r.dist.toFixed(0)} m vmoy=${(r.dist / r.n * 60).toFixed(1)} vmax=${r.vm.toFixed(1)} m/s plus_long_vol=${(r.am / 60).toFixed(2)} s assiette_max=${r.tilt.toFixed(0)} deg arrets=${r.nb} camera_dans_roche=${r.ci} pv ${r.hp0.toFixed(0)} -> ${r.hp.toFixed(0)}`);
  }
  if (views.includes('gabarit')) for (const l of await p.evaluate(async L => {
    const D = window.__derby, c = D.player, T = D.VO.TU, tx = z => { const q = (z - T[2]) / T[3]; return T[0] + T[1] * q * q; }, out = []; window.__alone(true);
    for (const dir of [1, -1]) for (const side of [0, -1, 1]) { const tr = [], off = side * (T[6] - c.T.W / 2 - .8), z0 = -4 - 30 * dir, hp0 = c.hp = 100; let n = 0; window.__put(c, tx(z0) + off, z0, Math.atan2(tx(z0 + dir) - tx(z0), dir), 9);
      await new Promise(r => { window.__hook = () => { c.lastHitT = D.simT; if (n % 30 === 0) tr.push([+c.x.toFixed(1), +c.z.toFixed(1), Math.round(c.h * 57.3), +Math.hypot(c.vx, c.vz).toFixed(1)]); if ((dir > 0 ? c.z > 26 : c.z < -32) || ++n > 900) { window.__off(); window.__hook = null; return r(); } const tz = c.z + dir * 9; let e = Math.atan2(tx(tz) + off - c.x, tz - c.z) - c.h; e -= Math.round(e / 6.283185) * 6.283185;
        window.__set('ArrowLeft', e > .03); window.__set('ArrowRight', e < -.03); window.__set('ArrowUp', Math.hypot(c.vx, c.vz) < 14); }; });
      out.push(`sens=${dir > 0 ? 'nord' : 'sud'} ecart=${off.toFixed(1)} m duree=${(n / 60).toFixed(1)} s pv ${hp0.toFixed(0)} -> ${c.hp.toFixed(0)} ${n > 900 ? 'BLOQUE, roues perdues ' + c.lostN + ', dégâts ' + c.dmgTot.toFixed(1) : 'ok'}` + (L || n > 900 ? ' ' + JSON.stringify(tr) : '')); }
    window.__alone(false); return out; }, !!process.env.TRACE)) console.log(`GABARIT voiture=${carId} ${l}`);
  if (views.includes('saut')) for (const l of await p.evaluate(async ([V, T]) => {
    const D = window.__derby, c = D.player, B = D.VO.KK, out = []; window.__alone(true);
    for (const gaz of [1, 0]) for (const v0 of V) { const tr = [], hp0 = c.hp = 100; c.lastHitT = D.simT; window.__put(c, B[0] - 27 * B[2], B[1] - 27 * B[3], Math.atan2(B[2], B[3]), v0); let n = 0, air = 0, am = 0, hm = 0, vt = 0, land = 0, tm = 0;
      await new Promise(r => { window.__hook = () => { window.__set('ArrowUp', !!gaz || !c.air); const u = (c.x - B[0]) * B[2] + (c.z - B[1]) * B[3]; if (n % 5 === 0 && u > -6) tr.push([+u.toFixed(0), +(c.y - D.hgt(c.x, c.z)).toFixed(1), Math.round(c.pit * 57.3), Math.round(c.rl * 57.3)]); if (Math.abs(u) < 2) vt = Math.max(vt, Math.hypot(c.vx, c.vz));
        if (c.air && u > -4) { air++; hm = Math.max(hm, c.y - D.hgt(c.x, c.z)); tm = Math.max(tm, Math.abs(c.pit), Math.abs(c.rl)); } else { if (air > am) { am = air; land = u; } air = 0; } if (++n >= 300 || u > 62) { window.__off(); window.__hook = null; r(); } }; });
      out.push(`gaz_en_l_air=${gaz ? 'oui' : 'non'} entree=${v0} sommet=${vt.toFixed(1)} m/s vol=${(am / 60).toFixed(2)} s hauteur=${hm.toFixed(2)} m reception=${land.toFixed(0)} m assiette=${(tm * 57.3).toFixed(0)} deg debout=${Math.abs(c.rl) < 1 && Math.abs(c.pit) < 1 ? 'oui' : 'NON'} pv ${hp0.toFixed(0)} -> ${c.hp.toFixed(0)}` + (T ? ' ' + JSON.stringify(tr) : '')); }
    window.__alone(false); return out; }, [SAUT_V, !!process.env.TRACE])) console.log(`SAUT voiture=${carId} ${l}`);
  if (first) for (const v0 of views) {
    if (EPR.includes(v0)) continue;
    const [v1, ph] = v0.split('@'), [v, m] = v1.split('#');
    await p.evaluate(t => { const D = window.__derby; if (D.VOW) { D.VOW.force = t; D.VOW.t = 118; } window.__riv(); }, ph === undefined ? 10 : +ph);
    if (POSES[v]) await p.evaluate(a => window.__pose(...a), [...POSES[v], m === 'a' ? 2 : m === 'k' ? 3 : 0]);
    else await p.evaluate(c => { window.__derby.DBG.cam = c; }, v[0] === '!' ? v.slice(1).split(';').map(Number) : CAMS[v].flat());
    if (process.env.JS) await p.evaluate(process.env.JS);
    await shot(v0.replace(/[@#;!]/g, '_'));
    await p.evaluate(() => { window.__derby.DBG.cam = null; });
  }
  if (first && nTime) for (const ph of ARENE === 12 ? ['depart', 'corniche_e', 'tunnel'] : ['depart']) {
    await p.evaluate(s => { const D = window.__derby; if (D.VOW) D.VOW.force = s; window.__riv(); }, +(process.env.INSTANT || 160));
    await p.evaluate(a => window.__pose(...a), [...POSES[ph], 0]);
    await p.evaluate(h => { window.__pin = h ? window.__riv : null; window.__draw = true; }, !!process.env.FIGE);
    await frames(6);
    const f0 = await p.evaluate(() => window.__ft.length); await frames(nTime);
    const d = (await p.evaluate(([a, n]) => window.__ft.slice(a, a + n), [f0, nTime])).sort((a, b) => a - b), info = await p.evaluate(() => { const i = window.__derby.renderer.info; return [i.render.calls, i.render.triangles, i.memory.textures, i.memory.geometries]; });
    await p.evaluate(() => { window.__draw = false; });
    console.log(`TEMPS_IMAGE_MS q=${q} vue=${ph} moyenne ${(d.reduce((a, v) => a + v, 0) / d.length).toFixed(1)} mediane ${d[d.length >> 1].toFixed(1)} p95 ${d[Math.floor(d.length * .95)].toFixed(1)} (${nTime} images, ${width} px) appels ${info[0]} triangles ${info[1]} textures ${info[2]} geometries ${info[3]}`);
  }
  console.log('ERREURS', errs.length); for (const e of errs.slice(0, 6)) console.log('  ', e);
  await ctx.close();
}
(async () => {
  await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  for (const [i, id] of ids.entries()) await session(b, id, i === 0);
  await b.close(); srv.close();
})();
