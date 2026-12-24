// Une promenade dans les bois, jeu web : mêmes poses, mêmes essais et mêmes mesures que bois.gd (pendant Godot).
// Huit véhicules de toutes les catégories, Classique, Math.random à graine 4242, pas fixe de 1/60 s (horloge virtuelle).
// Low en profil téléphone (?mob=1). Temps d'image : SwiftShader, valable en relatif seulement.
// Usage (racine du projet ; Chromium et Playwright installés, three r128 local) :
//   THREE_JS=/chemin/three.min.js [DOCS=/autre/docs] [NUIT=1] [TEMPS=rain] [JOUR=0..1] [FIGE=1] [ITI=n,n] node tools/regression/bois_web.js <qualité 0-3> <préfixe> <vues> [images_mesurées] [véhicule] [largeur]
// Vues : poses et caméras de bois.gd ; « itineraires » (pilote automatique : la boucle et chaque sentier, dans les deux sens, dont le
//   pont, le dessous du tronc couché et le gué ; ITI=n,n : seulement ceux-là, 0 = la boucle) ; « saut » (cinq vitesses, dans l'axe puis
//   à contresens) ; « partie » (40 s de jeu des IA ; points de vie du joueur remis à 100 à chaque image) ; « evenements » (une capture
//   de la nuée, de la vague dorée, de la rafale, des cervidés, de la cascade voilée puis dévoilée).
// JOUR : heure figée (0,12 par défaut : après-midi ; 1 : soir). FIGE=1 : temps d'image avec les véhicules à l'arrêt.
const { chromium } = require('playwright');
const fs = require('fs'), http = require('http'), path = require('path');
const [q, prefix, views, nTime, carId, width] = [+process.argv[2], process.argv[3], process.argv[4].split(',').filter(Boolean), +(process.argv[5] || 0), process.argv[6] || 'x4', +(process.argv[7] || 960)];
const QP = [{mat:0,res:60,sh:1,rf:0,gr:0,cr:40,dc:40,pt:50,li:0,tx:0,lod:3},{mat:1,res:100,sh:3,rf:0,gr:0,cr:80,dc:70,pt:75,li:0,tx:1,lod:2},
  {mat:2,res:100,sh:5,rf:1,gr:70,cr:100,dc:100,pt:100,li:2,tx:2,lod:2},{mat:3,res:100,sh:5,rf:2,gr:100,cr:100,dc:100,pt:100,li:2,tx:3,lod:1}];
const PI = Math.PI;
const POSES = {depart:[-46,-20,1.1,0],clairiere:[-50,-14,1.35,12],boucle_o:[-93.4,-4,0,15],tronc_o:[-92.4,8,.1,15],boucle_n:[-70,54.4,1,14],panorama:[28,69.4,1.5,15],pont_o:[55,60.8,2.35,12],
  elan:[-12,.5,1.64,20],envol:[6,-.7,1.64,24],gue_o:[60,-52,-1.6,11],refuge_o:[91.2,12,3.1,13]};
const CAMS = {pano:[-70,34,-60,70,4,70],cascade:[70,9,40,142,34,118],cascade2:[96,5,66,142,30,118],clair:[-60,7,-30,20,3,20],clair2:[20,3,-30,-40,6,10],boucle:[-93,3.2,-4,-90,3,50],tronc:[-100,4,2,-80,4,34],
  pont:[48,8,30,70,4,50],gue:[30,4,-58,60,1,-44],refuge:[107,7.4,9,125,7,-6],tremplin:[-10,4,-12,30,3,0],porte:[-34,4,-42,-34,5,-70],dessus:[0,190,-.1,0,0,0],sol:[-72,4.2,-47,-66,2.2,-38],apercu:[-22,9.5,-16,66,13,52]};
const RIVALS = [[-24,-16,2.6],[-32,2,1.2],[-8,-20,-2.2],[-40,-4,1.8],[2,-14,-1.2],[-14,8,3],[-28,14,-1.6]];
const SAUT_V = [9, 13, 17, 21, 25], NAMES = ['boucle', 'raccourci_ouest', 'clairiere_nord', 'portique', 'sentier_sud_ouest', 'sentier_nord', 'reception_est', 'rive_est_nord', 'rive_est_sud'];
const root = process.env.DOCS || path.join(__dirname, '..', '..', 'docs');
const TYPES = {'.html':'text/html','.js':'text/javascript','.json':'application/json','.jpg':'image/jpeg','.png':'image/png','.webp':'image/webp','.gz':'application/octet-stream','.bin':'application/octet-stream','.svg':'image/svg+xml'};
const srv = http.createServer((rq, rs) => {
  const f = path.join(root, decodeURIComponent(rq.url.split('?')[0]).replace(/^\/$/, '/index.html'));
  if (!f.startsWith(root) || !fs.existsSync(f)) { console.log('ABSENT', rq.url); rs.writeHead(404); return rs.end(); }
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
  }, [QP[q], carId, process.env.NUIT === '1', process.env.TEMPS || 'clear', 11]);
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
  await p.evaluate(j => { window.__derby.DBG.jour = j; }, +(process.env.JOUR || .12));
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
      const D = window.__derby, B = D.BO, cs = D.cars, rows = [], last = cs.map(c => [c.x, c.z]), z = { clairiere: 0, boucle: 0, sentiers: 0, pont: 0, eau: 0, foret: 0 }, stops = []; let out = 0, hm = 0, f = 0, flips = 0, am = 0; const hp0 = cs.reduce((a, c) => a + (c === D.player ? 0 : c.hp), 0);
      const src = cs.find(c => c.ai); D.player.ai = Object.assign({}, src.ai); const P = D.player, stuck = cs.map(() => 0), air = cs.map(() => 0);
      const zone = c => { const [u, v] = B.br(c.x, c.z); if (Math.abs(u) < 21 && Math.abs(v) < 4.7) return 'pont'; if (B.wa(c.x, c.z) > .05) return 'eau'; if (Math.hypot((c.x + 22) / 47, (c.z + 8) / 34) < 1.05) return 'clairiere'; return B.lo(c.x, c.z) < 6 ? 'boucle' : B.tk(c.x, c.z) > .3 ? 'sentiers' : 'foret'; };
      await new Promise(r => { window.__hook = () => { P.hp = 100; cs.forEach((c, i) => { if (!c.alive) return; const h = c.y - D.hgt(c.x, c.z); hm = Math.max(hm, h); if (D.sdf(c.x, c.z) > .5) out++; air[i] = c.air ? air[i] + 1 : 0; am = Math.max(am, air[i]);
          if (f % 12 === 0) { rows.push([(f / 60).toFixed(2), i, i === 0 ? 'joueur' : 'ia', c.x.toFixed(2), c.z.toFixed(2), Math.hypot(c.vx, c.vz).toFixed(1), h.toFixed(2)].join(',')); z[zone(c)]++; if (Math.abs(c.rol) > 1.2 || Math.abs(c.pit) > 1.2) flips++; }
          if (f % 240 === 239) { if (Math.hypot(c.x - last[i][0], c.z - last[i][1]) < 1) stops.push(`${i === 0 ? 'joueur' : 'ia'} (${c.x.toFixed(0)} ; ${c.z.toFixed(0)}) t=${(f / 60).toFixed(0)} s`); last[i] = [c.x, c.z]; } });
        if (++f >= 2400 || D.state !== 'play') { window.__hook = null; r(); } }; });
      P.ai = null; return { rows, stops, out, hm, z, flips, am, t: f / 60, types: cs.map(c => Object.keys(D.TYPES).find(k => D.TYPES[k] === c.T) || '?').join(' '), alive: cs.filter(c => c.alive).length, n: cs.length, dh: hp0 - cs.reduce((a, c) => a + (c === P ? 0 : Math.max(0, c.hp)), 0) };
    });
    fs.writeFileSync(`${prefix}_partie.csv`, 't,vehicule,type,x,z,v,hauteur\n' + r.rows.join('\n') + '\n');
    for (const s of r.stops) console.log('ARRET_4S', s);
    console.log(`PARTIE duree=${r.t.toFixed(0)} s vehicules=${r.n} (${r.types}) vivants=${r.alive} arrets_4s=${r.stops.length} sorties=${r.out} hauteur_max=${r.hm.toFixed(2)} plus_long_vol=${(r.am / 60).toFixed(2)} s retournes_x0.2s=${r.flips} pv_perdus=${r.dh.toFixed(0)} presence=${JSON.stringify(r.z)}`);
  }
  // Épreuves en solitaire : les rivaux attendent, immobiles, dans un coin de la forêt hors de tous les tracés.
  const park = () => p.evaluate(() => { const D = window.__derby; let q = 0; D.cars.forEach(o => { if (o !== D.player) { window.__put(o, 90 + 4 * (q % 3), 48 + 5 * Math.floor(q++ / 3), 0, 0); o.hold = true; } }); D.player.hold = false; });
  if (views.includes('saut')) {
    await park();
    for (const dir of [1, -1]) for (const v0 of SAUT_V) {
      await p.evaluate(([dir, v0]) => { const D = window.__derby, c = D.player, J = D.BO.BO.JP, s = dir > 0 ? -36 : 44; c.hp = 100; c.lastHitT = D.simT; window.__put(c, J[0] + s * J[2], J[1] + s * J[3], Math.atan2(J[2] * dir, J[3] * dir), v0); }, [dir, v0]);
      await p.keyboard.down('ArrowUp');
      const r = await p.evaluate(dir => new Promise(r => { const D = window.__derby, c = D.player, J = D.BO.BO.JP; let n = 0, air = 0, am = 0, hm = 0, lip = 0, land = 0, u0 = 0, tm = 0;
        window.__hook = () => { const u = (c.x - J[0]) * J[2] + (c.z - J[1]) * J[3]; if (Math.abs(u) < 1.5) lip = Math.max(lip, Math.hypot(c.vx, c.vz)); tm = Math.max(tm, Math.abs(c.pit), Math.abs(c.rol));
          if (c.air) { if (!air) u0 = u; air++; hm = Math.max(hm, c.y - D.hgt(c.x, c.z)); } else { if (air > am) { am = air; land = Math.abs(u - u0); } air = 0; }
          if (++n >= 420 || u * dir > 62 || D.sdf(c.x, c.z) > -4) { window.__hook = null; r({ am, hm, lip, land, tm, up: Math.abs(c.rol) < 1 && Math.abs(c.pit) < 1, hp: c.hp }); } }; }), dir);
      await p.keyboard.up('ArrowUp');
      console.log(`SAUT vehicule=${carId} sens=${dir > 0 ? 'aller' : 'retour'} depart=${v0} m/s levre=${r.lip.toFixed(1)} m/s vol=${(r.am / 60).toFixed(2)} s longueur=${r.land.toFixed(0)} m hauteur=${r.hm.toFixed(2)} m assiette_max=${(r.tm * 57.3).toFixed(0)} deg debout=${r.up ? 'oui' : 'NON'} pv=${r.hp.toFixed(0)}`);
      await p.evaluate(() => { const c = window.__derby.player; c.vx = c.vz = c.vy = 0; c.pit = c.rol = 0; }); await frames(20);
    }
  }
  if (views.includes('itineraires')) {
    await park();
    const only = (process.env.ITI || '').split(',').filter(Boolean).map(Number), n = await p.evaluate(() => window.__derby.BO.BO.TL.length + 1);
    for (let i = 0; i < n; i++) if (!only.length || only.includes(i)) for (const rev of [false, true]) {
      const r = await p.evaluate(async ([i, rev]) => {
        const D = window.__derby, c = D.player, O = D.BO.BO; let P = i ? O.TL[i - 1][0].slice() : [...O.LO, O.LO[0]]; if (rev) P.reverse();
        const K = (k, d) => window.dispatchEvent(new KeyboardEvent(d ? 'keydown' : 'keyup', { key: k, code: k, bubbles: true })), down = {}, set = (k, on) => { if (!!down[k] !== on) { down[k] = on; K(k, on); } };
        c.hp = 100; window.__put(c, ...P[0], Math.atan2(P[1][0] - P[0][0], P[1][1] - P[0][1]), 6); let k = 1, n = 0, run = 0, am = 0, vm = 0, st = 0, bk = 0, still = 0, nb = 0, tm = 0, off = -99, s0 = 0; const ou = []; const lim = 60 * (20 + P.length * 2);
        const an = q => { const a = [P[q][0] - P[q - 1][0], P[q][1] - P[q - 1][1]], b = [P[q + 1][0] - P[q][0], P[q + 1][1] - P[q][1]]; return Math.abs(Math.atan2(a[0] * b[1] - a[1] * b[0], a[0] * b[0] + a[1] * b[1])); };
        await new Promise(r => { window.__hook = () => { D.cars.forEach(o => o.lastHitT = D.simT); while (k < P.length) { const X = P[k][0] - c.x, Z = P[k][1] - c.z, l = Math.hypot(X, Z); if (l < 5 || l < 14 && X * (P[k][0] - P[k - 1][0]) + Z * (P[k][1] - P[k - 1][1]) < 0) k++; else break; }
          if (k >= P.length || n > lim) { ['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].forEach(a => set(a, false)); window.__hook = null; return r(); }
          let e = Math.atan2(P[k][0] - c.x, P[k][1] - c.z) - c.h; e -= Math.round(e / 6.283185) * 6.283185; const sp = Math.hypot(c.vx, c.vz); let bend = 0; for (let q = k; q < Math.min(k + 4, P.length - 1); q++) bend += an(q);
          const vc = Math.max(8, 24 - 15 * bend), back = bk > 0; if (back) bk--; still = sp < .8 && !back ? still + 1 : 0; if (still > 60) { still = 0; bk = 75; nb++; ou.push('BLOQUE ' + c.x.toFixed(1) + '/' + c.z.toFixed(1)); }
          const fs = c.vx * Math.sin(c.h) + c.vz * Math.cos(c.h), br = back || fs > vc || Math.abs(e) > .7 && fs > 9; set('ArrowDown', br); set('ArrowUp', !br); set('ArrowLeft', back ? e < 0 : e > .08); set('ArrowRight', back ? e > 0 : e < -.08); n++;
          if (c.air) { if (++run > am) am = run; } else run = 0; vm = Math.max(vm, sp); if (s0 - sp > 2.5 && n > 20) { const pr = (A, nm) => { let b = 1e9, w = null; for (const o of A) if (o !== c) { const d = Math.hypot(o.x - c.x, o.z - c.z); if (d < b) { b = d; w = o; } } return nm + ' ' + (w ? w.t || w.k || w.type || '' : '') + ' à ' + b.toFixed(1) + ' m'; }; ou.push('CHOC ' + s0.toFixed(0) + '>' + sp.toFixed(0) + ' m/s ' + c.x.toFixed(1) + '/' + c.z.toFixed(1) + ' (' + pr(D.OBST, 'obstacle') + ', ' + pr(D.PROPS, 'objet') + ', ' + pr(D.cars, 'voiture') + ')'); } s0 = sp; if (sp < .8 && n > 60) st++; tm = Math.max(tm, Math.abs(c.pit), Math.abs(c.rol)); off = Math.max(off, D.sdf(c.x, c.z)); }; });
        return { k, N: P.length, n, am, vm, st, nb, tm, off, ou, hp: c.hp };
      }, [i, rev]);
      console.log(`ITINERAIRE ${carId} ${i} ${NAMES[i]} ${rev ? 'retour' : 'aller'} ${r.k >= r.N ? 'OK' : 'NON FINI'} points=${r.k}/${r.N} duree=${(r.n / 60).toFixed(1)} s vmax=${r.vm.toFixed(1)} m/s plus_long_vol=${(r.am / 60).toFixed(2)} s assiette=${(r.tm * 57.3).toFixed(0)} deg arrets=${(r.st / 60).toFixed(1)} s marches_arriere=${r.nb} sortie=${r.off.toFixed(1)} m pv 100 -> ${r.hp.toFixed(0)}${r.ou.length ? ' | ' + r.ou.join(' ; ') : ''}`);
    }
  }
  if (views.includes('evenements')) {
    await p.evaluate(() => window.__riv());
    // [nom, caméra, réglages de l'événement, secondes à dérouler]
    for (const [nom, cam, set, sec] of [['envol', [-62, 5, -26, 0, 11, 8], { wake: 0 }, 3.2], ['doree', [-62, 5, -26, 0, 11, 8], {}, 3.7], ['rafale', [-62, 5, -26, 0, 11, 8], { gust: 0 }, 10.5],
      ['cervides', [-50, 5.6, -63, -108, 4.5, -66], { deer: 0 }, 14], ['cascade_voilee', [36, 8, 69, 142, 34, 118], { casT: 99 }, 4], ['cascade_devoilee', [36, 8, 69, 142, 34, 118], { casT: 0 }, 2.6]]) {
      const s = await p.evaluate(async ([cam, set, sec, deer]) => { const D = window.__derby, S = D.BOD.s; D.DBG.cam = cam; if (deer) D.BOD.gl = [D.BOD.gl[0]]; await new Promise(r => { let n = 0; window.__hook = () => { if (++n > 3) { window.__hook = null; r(); } }; });
        Object.assign(S, set); for (let i = 0; i < sec * 30; i++) D.BOD.tick(1 / 30); return [S.bird, S.gold, S.gx, S.ga, S.dT, D.BOD.U.uFv.value].map(v => +v.toFixed(2)); }, [cam, set, sec, nom === 'cervides']);
      console.log(`EVENEMENT ${nom} oiseaux=${s[0]} doree=${s[1]} rafale=${s[2]}/${s[3]} cervides=${s[4]} cascade=${s[5]}`); await shot(nom);
    }
    await p.evaluate(() => { window.__derby.DBG.cam = null; });
  }
  for (const v of views) {
    if (['partie', 'itineraires', 'saut', 'evenements'].includes(v)) continue;
    await p.evaluate(() => window.__riv());
    if (POSES[v]) await p.evaluate(a => window.__pose(...a), POSES[v]);
    else await p.evaluate(c => { window.__derby.DBG.cam = c; }, CAMS[v]);
    await shot(v);
    await p.evaluate(() => { window.__derby.DBG.cam = null; });
  }
  if (nTime) for (const ph of ['clairiere', 'panorama', 'boucle_n']) {
    await p.evaluate(() => window.__riv());
    await p.evaluate(a => window.__pose(...a), POSES[ph]);
    await p.evaluate(h => { for (const c of window.__derby.cars) c.hold = h; window.__draw = true; }, !!process.env.FIGE);
    await frames(6);
    const f0 = await p.evaluate(() => window.__ft.length); await frames(nTime);
    const d = (await p.evaluate(([a, n]) => window.__ft.slice(a, a + n), [f0, nTime])).sort((a, b) => a - b), info = await p.evaluate(() => { const i = window.__derby.renderer.info.render; return [i.calls, i.triangles]; });
    await p.evaluate(() => { window.__draw = false; window.__hook = null; });
    console.log(`TEMPS_IMAGE_MS q=${q} vue=${ph} moyenne ${(d.reduce((a, v) => a + v, 0) / d.length).toFixed(1)} mediane ${d[d.length >> 1].toFixed(1)} p95 ${d[Math.floor(d.length * .95)].toFixed(1)} max ${d[d.length - 1].toFixed(1)} (${nTime} images, ${width} px) appels ${info[0]} triangles ${info[1]}`);
  }
  console.log('ERREURS', errs.length); for (const e of errs.slice(0, 6)) console.log('  ', e);
  await b.close(); srv.close();
})();
