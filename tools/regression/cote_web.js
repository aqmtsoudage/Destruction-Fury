// Pacific Fury (la côte sauvage), jeu web : mêmes poses, mêmes essais et mêmes mesures que cote.gd (pendant Godot).
// Huit 4x4, Classique, Math.random à graine 4242, pas fixe de 1/60 s (horloge virtuelle). Pacific Fury n'a qu'une heure et
// qu'un temps (éclaircie de tempête) : NUIT=1 et TEMPS=<temps> ne servent qu'avec ARENE=<n> (autre arène, même banc) ;
// Low en profil téléphone (?mob=1). Temps d'image : SwiftShader, valable en relatif seulement.
// Usage (racine du projet ; Chromium et Playwright installés, three r128 local) :
//   THREE_JS=/chemin/three.min.js [DOCS=/autre/docs] [NUIT=1] [TEMPS=rain] [FIGE=1] [BRUME=0] node tools/regression/cote_web.js <qualité 0-3> <préfixe> <vues> [images_mesurées] [véhicule] [largeur]
// « terrasse » : la terrasse de l'hôtel se renverse, la façade arrête.
// « parcours », « saut » et « partie » abîment le véhicule : à lancer à part des poses. « partie » : le véhicule du joueur
// reste au départ (personne ne le conduit) et ses points de vie sont remis à 100 à chaque image, pour que les 40 s
// se jouent en entier (immobile, il est détruit en quelques secondes) ; les arrêts et les points perdus ne comptent que les IA.
// FIGE=1 : temps d'image avec les véhicules à l'arrêt (scène identique avant et après un changement).
// TRACES=1 : avec le temps d'image, seize traces de 6 cm creusées devant la caméra (de 6 m derrière le véhicule à 70 m devant)
//   et la carte de profondeur renvoyée à la carte graphique comme pendant une mêlée (cas le plus lourd).
// SOL=rivage, sec ou dune : l'épreuve « traces » sur ce seul sol.
// ABIME=1 : l'épreuve « sable » avec un véhicule abîmé (30 points de vie, quatre roues à 60 % de dégâts) : il doit
//   encore partir de l'arrêt dans le sable le plus meuble.
// « tsunami » : la vague de l'arène (tsuStep, CT.TS), à lancer seule ; mêmes véhicules posés, mêmes contrôles et mêmes
//   captures <préfixe>_tsu_<moment>.png que cote.gd ; images_mesurées > 0 : temps d'image mer calme, puis vague sur le sable.
// Vues : poses et caméras de cote.gd, « accrochage », « parcours », « saut », « sable », « traces », « partie », « tsunami ».
const { chromium } = require('playwright');
const fs = require('fs'), http = require('http'), path = require('path');
const [q, prefix, views, nTime, carId, width] = [+process.argv[2], process.argv[3], process.argv[4].split(',').filter(Boolean), +(process.argv[5] || 0), process.argv[6] || 'ji', +(process.argv[7] || 960)];
const QP = [{mat:0,res:60,sh:1,rf:0,gr:0,cr:40,dc:40,pt:50,li:0,tx:0,lod:3},{mat:1,res:100,sh:3,rf:0,gr:0,cr:80,dc:70,pt:75,li:0,tx:1,lod:2},
  {mat:2,res:100,sh:5,rf:1,gr:70,cr:100,dc:100,pt:100,li:2,tx:2,lod:2},{mat:3,res:100,sh:5,rf:2,gr:100,cr:100,dc:100,pt:100,li:2,tx:3,lod:1}];
const PI = Math.PI;
const POSES = {depart:[-20,15,PI,0],plage:[10,-2,-1.75,14],rivage:[-52,-53,PI/2,18],rivage_o:[30,-53.5,-PI/2,18],eau:[-10,-63,-1.4,12],elan:[75.5,40.3,-1.7453,17],crete:[45.9,35,-1.7453,15],
  reception:[19.3,30.4,-1.7453,14],arche:[-48,18.5,-1.7453,14],dunes:[-30,38,-0.9,12],saignee:[-47,38,0,10],rochers:[92,10,-2.6,11],goulet:[70,-23,-PI/2,11],talus:[-30,-24,3.14159,10]};
const CAMS = {ensemble:[96,50,-126,-8,8,6],baie:[118,40,70,-40,8,-30],dessus:[0,190,-0.1,0,0,0],sommet:[49.5,18.6,36.4,-72.8,12,14],mer:[-24,1.3,-50,-60,0.2,-66],ecume:[6,2.2,-54,2,0,-62],grain:[-42,13.5,34,-50,12.4,42],roche:[72,13,-4,82,11.4,1],
  camp:[-10,15,30,-30,14,92],falaise:[40,13,-20,130,26,-10],coin:[70,5,-80,60,0,-62],bord:[6,1.2,-57,3,0,-61.5],oyats:[-40,14.5,38,-47,12.8,47],recif:[96,20,-96,88,0,-70],apercu:[104,28,-96,-70,10,-10],village:[-60,14,30,-130,13,20],
  haute:[-236,92,-60,20,-10,20],verte:[84,21,18,118,19,44],pelouse:[112,21.6,36,124,20.4,42],ravin:[-96,7,-27,-130,7,-4],cretes:[22,16.5,20,50,14,44],panneau:[143,21,20,152,20,26],zone:[122,26,22,190,14,34]};
const RIVALS = [[-28,-8,2.6],[-46,2,1.2],[-6,-14,-2.2],[-62,-18,1.8],[4,8,-1.2],[-36,-48,3],[-74,0,-1.6]];
const PARCOURS = [[-20,12],[-22,-48],[-60,-52],[-90,-36],[-88,-6],[-94,6],[-98,48],[-150,47],[-190,42],[-150,54],[-102,54],[-90,24],[-72.8,14.1],[-56,22],[-47,34],[-46.5,50],[-46,62],[-8,58],[26,66],[64,64],[100,60],[128,43],[96,42],[64,38.2],[40,34],[-7,25.7],[8,0],[38,-54],[62,-56],[84,-57],[91,-47],[90,-31],[83,-23],[73,-23],[50,-23],[20,-10]];
const BIG = [40, 34, -.9848, -.1736], SAUT_V = [14, 18, 22, 26, 30];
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
  }, [QP[q], carId, process.env.NUIT === '1', process.env.TEMPS || 'clear', +(process.env.ARENE || 10)]);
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
  // BRUME=0 : sans brume, pour mesurer son poids dans l'image (le jeu réécrit ses bornes à chaque image : on les fige).
  if (process.env.BRUME === '0') await p.evaluate(() => { const f = window.__derby.scene.fog; for (const [k, v] of [['near', 1e7], ['far', 1e8]]) Object.defineProperty(f, k, { get: () => v, set() {} }); });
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
    window.__put = (c, x, z, h, v) => { c.x = x; c.z = z; c.y = c.gP = D.hgt(x, z); c.h = h; c.vx = Math.sin(h) * v; c.vz = Math.cos(h) * v; c.vy = 0; c.w = c.pq = c.rw = 0; c.pit = c.rol = c.rl = 0; c.flip = 0; };
    // Roue k dans le monde, et creux moyen sous les quatre roues (mm) : ce que lit la physique à cet instant.
    window.__wheel = (c, k) => { const w = c.wl[k], s = Math.sin(c.h), q = Math.cos(c.h); return [c.x + w.x * q + w.z * s, c.z - w.x * s + w.z * q]; };
    window.__under = c => [0, 1, 2, 3].reduce((a, k) => a + D.rutAt(...window.__wheel(c, k)), 0) * 250;
    window.__riv = () => { let k = 0; for (const c of D.cars) if (c !== D.player) { window.__put(c, ...RIV[k++], 0); c.hold = true; } };
    // Pose : la voiture est menée à vitesse constante pendant 80 images (la caméra se cale derrière elle).
    window.__pose = (x, z, h, v) => { let n = 0; const sx = Math.sin(h) * v / 60, sz = Math.cos(h) * v / 60, x0 = x + sx * 30, z0 = z + sz * 30; return new Promise(r => { window.__hook = () => { n++; const k = Math.min(0, n - 80); window.__put(D.player, x0 + sx * k, z0 + sz * k, h, v); if (n >= 80) { window.__hook = null; r(); } }; }); };
  }, [RIVALS]);
  if (views.includes('partie')) {
    const r = await p.evaluate(async BG => {
      const D = window.__derby, cs = D.cars, rows = [], last = cs.map(c => [c.x, c.z]), z = { plage: 0, rivage: 0, eau: 0, dunes: 0, grande_dune: 0, roche: 0 }; let st = 0, out = 0, hm = 0, f = 0, flips = 0, am = 0; const hp0 = cs.reduce((a, c) => a + (c === D.player ? 0 : c.hp), 0);
      const src = cs.find(c => c.ai); D.player.ai = Object.assign({}, src.ai); const P = D.player, stuck = cs.map(() => 0), air = cs.map(() => 0);
      const zone = c => { const t = c.z - D.CT.sh(c.x); if (D.CT.tar(c.x, c.z) > .4) return 'roche'; if (t < 0) return 'eau'; if (t < 13) return 'rivage'; const u = (c.x - BG[0]) * BG[2] + (c.z - BG[1]) * BG[3], v = (c.x - BG[0]) * BG[3] - (c.z - BG[1]) * BG[2];
        return Math.abs(u) < 42 && Math.abs(v) < 34 ? 'grande_dune' : D.CT.mud(c.x, c.z) > .48 ? 'dunes' : 'plage'; };
      await new Promise(r => { window.__hook = () => { P.hp = 100; cs.forEach((c, i) => { if (!c.alive) return; const h = c.y - D.hgt(c.x, c.z); hm = Math.max(hm, h); if (D.sdf(c.x, c.z) > .5) out++; air[i] = c.air ? air[i] + 1 : 0; am = Math.max(am, air[i]);
          if (f % 12 === 0) { rows.push([(f / 60).toFixed(2), i, i === 0 ? 'joueur' : 'ia', c.x.toFixed(2), c.z.toFixed(2), Math.hypot(c.vx, c.vz).toFixed(1), h.toFixed(2)].join(',')); z[zone(c)]++; if (Math.abs(c.rol) > 1.2 || Math.abs(c.pit) > 1.2) flips++; }
          if (f % 60 === 59 && c !== P) { if (Math.hypot(c.x - last[i][0], c.z - last[i][1]) < .6) { if (++stuck[i] === 4) st++; } else stuck[i] = 0; last[i] = [c.x, c.z]; } });
        if (++f >= 2400 || D.state !== 'play') { window.__hook = null; r(); } }; });
      P.ai = null; return { rows, st, out, hm, z, flips, am, t: f / 60, types: cs.map(c => Object.keys(D.TYPES).find(k => D.TYPES[k] === c.T) || '?').join(' '), alive: cs.filter(c => c.alive).length, n: cs.length, dh: hp0 - cs.reduce((a, c) => a + (c === P ? 0 : Math.max(0, c.hp)), 0) };
    }, BIG);
    fs.writeFileSync(`${prefix}_partie.csv`, 't,vehicule,type,x,z,v,hauteur\n' + r.rows.join('\n') + '\n');
    console.log(`PARTIE duree=${r.t.toFixed(0)} s vehicules=${r.n} (${r.types}) vivants=${r.alive} arrets_4s=${r.st} sorties=${r.out} hauteur_max=${r.hm.toFixed(2)} plus_long_vol=${(r.am / 60).toFixed(2)} s retournes_x0.2s=${r.flips} pv_perdus=${r.dh.toFixed(0)} presence=${JSON.stringify(r.z)}`);
  }
  if (!views.includes('tsunami') && !views.includes('partie')) await p.evaluate(() => { const t = window.__derby.TSU; if (t) t.t = -1e6; });   // pas de vague pendant les autres épreuves : elle noierait le véhicule après 45 s
  if (views.includes('tsunami')) {
    // [x, distance au rivage vers la plage (m ; z absolu si abs), cap, noyé attendu, nom] : le joueur, puis les sept autres.
    const SET = [[-20, 5, PI / 2, 1, 'sable à 5 m'], [-30, 30, PI / 2, 1, 'plateau, entre les buttes', 1], [-172, 40, 0, 0, 'plateau de l\'hôtel, derrière les maisons', 1], [-45, 65, PI / 2, 1, 'fond du plateau', 1], [40, 40, .17, 1, 'crête de la Grande Dune', 1],
      [-172, 60, 0, 0, 'plateau de l\'hôtel, au fond', 1], [22, 3, PI, 0, "IA au bord de l'eau"], [-104, 50, PI, 0, 'IA au coin nord-ouest', 1]];
    // lecture des deux cartes : [x, z, inondé attendu], mêmes points que cote.gd
    const PTS = [[-30,-20,1],[40,-34,1],[40,-8,1],[40,34,1],[40,50,1],[-28,17,1],[-22,54,1],[-107,0,1],[-68,50,1],[-90,20,1],[-120,50,0],[-45,66,1],[-4,70,1],[128,43,0],[108,43,0],[-172,61,0],[-150,-9,1],[60,60,1],[78,-56,1],[92,-44,1],[92,-10,1]];
    const VUES = {plage:[-46,4.2,-46,-8,0.4,-57],large:[-22,24,-6,-12,2,-64],roche:[70,17,4,80,6,-44],creux:[-2,16,24,-34,10,0],ouest:[-96,18,20,-150,12,16],fond:[-8,18,50,-52,10,69]};
    let fails = 0; const bad = m => { fails++; console.log('TSUNAMI ECHEC : ' + m); };
    const lu = await p.evaluate(P => { const D = window.__derby; return P.map(([x, z]) => [x, z, D.tsuE(x, z), D.tsuA(x, z), D.tsuFl(x, z)]); }, PTS);
    console.log('TSUNAMI cartes (x;z bord chemin) : ' + lu.map(l => `${l[0]};${l[1]} ${l[2].toFixed(2)} ${l[3].toFixed(1)}`).join(' | '));
    lu.forEach((l, i) => { if (l[4] !== !!PTS[i][2]) bad(`carte de l'inondation en (${l[0]} ; ${l[1]})`); });
    const T = await p.evaluate(SET => { const D = window.__derby, cs = [D.player, ...D.cars.filter(c => c !== D.player)], T = D.CT.TS, t1 = T[0] + T[1]; window.__ts = { cs, caught: cs.map(() => null) };
      cs.forEach((c, i) => { const q = SET[i]; window.__put(c, q[0], q[5] ? q[1] : D.CT.sh(q[0]) + q[1], q[2], 0); c.hold = true; });
      // pas de disqualification pendant l'essai ; les IA lâchées chargent les véhicules posés, qui ne doivent périr que noyés
      window.__hook = () => cs.forEach((c, i) => { c.lastHitT = D.simT; if (c.alive && c.hold) c.hp = 100; if (c.wv && window.__ts.caught[i] === null) window.__ts.caught[i] = D.TSU.t - t1; });
      return T; }, SET);
    const t1 = T[0] + T[1];
    const until = t => p.evaluate(t => new Promise(r => { const w = () => window.__derby.TSU.t >= t ? r() : setTimeout(w, 2); w(); }), t);
    const snap = async (v, tag) => { await p.evaluate(c => { window.__derby.DBG.cam = c; }, VUES[v]); await shot(`tsu_${tag}_${v}`); await p.evaluate(() => { window.__derby.DBG.cam = null; }); };
    const ftime = async n => { await p.evaluate(c => { window.__derby.DBG.cam = c; window.__draw = true; }, VUES.plage); await frames(6); const f0 = await p.evaluate(() => window.__ft.length); await frames(n);
      const d = (await p.evaluate(([a, n]) => window.__ft.slice(a, a + n), [f0, n])); await p.evaluate(() => { window.__derby.DBG.cam = null; window.__draw = false; }); return d.reduce((a, v) => a + v, 0) / d.length; };   // moyenne : le rendu logiciel livre plusieurs images d'un coup
    const calm = nTime ? await ftime(nTime) : 0;
    await frames(30);
    const st0 = await p.evaluate(() => { const D = window.__derby; return [D.TSU.ph, D.tsuHud(D.player)[0]]; });
    if (st0[0] !== 0 || st0[1] !== '') bad(`alerte avant l'heure (phase ${st0[0]})`);
    await snap('plage', '0_calme');
    // ---- alerte
    await p.evaluate(t => { window.__derby.TSU.t = t; }, T[0] - .4);
    await p.evaluate(() => new Promise(r => { const w = () => window.__derby.TSU.ph === 1 ? r() : setTimeout(w, 2); w(); }));
    const al = await p.evaluate(() => { const D = window.__derby; return { ph: D.TSU.ph, t: D.TSU.t, l: D.tsuHud(D.player), s: D.tsuHud(window.__ts.cs[5]) }; });
    console.log(`TSUNAMI alerte : phase ${al.ph}, t ${al.t.toFixed(2)} s, HUD « ${al.l[0]} » (joueur en danger : ${!!al.l[1]})`);
    if (al.ph !== 1 || !al.l[1] || !al.l[0].includes('PRENDS DE LA HAUTEUR')) bad('alerte ou ligne du HUD');
    if (al.s[1] || !al.s[0].includes('abri')) bad(`la dune est annoncée en danger (« ${al.s[0]} »)`);
    for (const [tag, t] of [['eau', T[0] + .3], ['alerte', T[0] + 1.4]]) { await until(t); await p.evaluate(() => { window.__draw = true; }); await frames(2);
      await p.screenshot({ path: `${prefix}_tsu_1_${tag}.png`, timeout: 180000 }); const big = await p.evaluate(() => (document.getElementById('big') || {}).textContent || ''); await p.evaluate(() => { window.__draw = false; }); console.log(`CAPTURE tsu_1_${tag} (« ${big} »)`); }
    await p.evaluate(() => { window.__ts.cs[6].hold = false; window.__ts.cs[7].hold = false; });
    // ---- la mer se retire, la vague approche
    await until(T[0] + 10); await snap('large', '2_retrait'); await snap('plage', '2_retrait');
    // le véhicule de la dune devient une épave éteinte et endormie, laissée à 10 m du rivage
    await until(t1 - 3.5); Object.assign(SET[5], [-60, 10, .4, 1, 'épave endormie à 10 m', 0]);
    await p.evaluate(() => { const D = window.__derby, c = window.__ts.cs[5]; c.hold = false; window.__put(c, -60, D.CT.sh(-60) + 10, .4, 0); c.hp = 0; c.die(); c.cool(); });
    await until(t1 - 2);   // une IA qui fuit a pu pousser un véhicule posé : remis à sa place avant la vague
    await p.evaluate(SET => { const D = window.__derby; window.__ts.cs.forEach((c, i) => { const q = SET[i]; if (c.hold) window.__put(c, q[0], q[5] ? q[1] : D.CT.sh(q[0]) + q[1], q[2], 0); }); }, SET);
    await p.evaluate(() => { const c = window.__ts.cs[5]; c.vx = c.vy = c.vz = c.w = c.rw = c.pq = 0; c.sp = [c.x, c.y, c.z, c.h, c.rl, c.pit]; c.slp = c.fin = 1; });   // sommeil forcé : sans dessin, ses lots de pièces ne finissent pas (doze)
    await until(t1 - 1.5); await snap('large', '3_approche'); await snap('plage', '3_approche');
    const wall = nTime ? await ftime(Math.min(nTime, 40)) : 0;   // la grande vague occupe le haut de l'image
    await until(t1 - .4); await snap('plage', '4_deferle');
    console.log(`TSUNAMI épave endormie avant la vague : ${!!(await p.evaluate(() => window.__ts.cs[5].slp))}`);
    await snap('roche', '4_deferle');
    // ---- la vague court sur le sable
    await until(t1 + .6); await snap('plage', '5_front');
    if (!(await p.evaluate(() => { const D = window.__derby; return D.TSUN.vg.visible && D.tsuState(D.TSU.t)[9] > .99; }))) bad('la grande vague n\'est pas dessinée');
    await until(t1 + 1.9); await snap('plage', '6_inonde'); await snap('large', '6_inonde'); await snap('roche', '6_inonde');
    if (nTime) console.log(`TSUNAMI TEMPS_IMAGE_MS mer calme ${calm.toFixed(1)}, grande vague ${wall.toFixed(1)}, plage inondée ${(await ftime(nTime)).toFixed(1)} (moyenne de ${nTime} images, vue « plage », ${width} px)`);
    await until(t1 + 2.9); await snap('creux', '6_inonde');
    await until(t1 + 5); await snap('ouest', '6_inonde');
    // le front n'est pas encore aux buttes : les IA doivent avoir gagné une butte
    await until(t1 + 6.8);
    const ia = await p.evaluate(() => { const D = window.__derby; return [6, 7].map(k => { const c = window.__ts.cs[k]; c.hold = true; return [c.x, c.z, -D.tsuE(c.x, c.z), D.tsuFl(c.x, c.z)]; }); });   // la suite se joue véhicules à l'arrêt
    ia.forEach((r, k) => { console.log(`TSUNAMI IA ${k + 5} en (${r[0].toFixed(0)} ; ${r[1].toFixed(0)}) à l'arrivée de la vague, à ${r[2].toFixed(1)} m du bord de l'eau (sol inondable : ${r[3]})`); if (r[3]) bad('une IA est restée dans la bande inondable'); });
    await until(t1 + 11); await snap('fond', '6_inonde');
    await until(t1 + T[5] + 6); await snap('creux', '7_reflux'); await snap('plage', '7_reflux');
    await p.waitForFunction('window.__derby.TSU.ph===4&&!window.__derby.TSU.sw.length', null, { timeout: 300000, polling: 50 }); await frames(150); await snap('plage', '8_apres'); await snap('large', '8_apres');
    // ---- bilan
    const end = await p.evaluate(SET => { const D = window.__derby, u = D.TSUN.uTs.value;
      return { cars: window.__ts.cs.map((c, i) => ({ wv: !!c.wv, slp: !!c.slp, alive: !!c.alive, vis: c.root.visible, hp: c.hp, g: D.hgt(SET[i][0], SET[i][5] ? SET[i][1] : D.CT.sh(SET[i][0]) + SET[i][1]), x: c.x, y: c.y, z: c.z, k: window.__ts.caught[i] })),
        ph: D.TSU.ph, u: [u.x, u.y, u.z, u.w], f: D.TSUN.uTf.value, alive: D.cars.filter(c => c.alive).length, state: D.state, sw: D.TSU.sw.length, vg: D.TSUN.vg.visible }; }, SET);
    end.cars.forEach((c, i) => { const q = SET[i], off = c.slp && !c.vis, ok = q[3] ? c.wv && off && !c.alive : !c.wv && c.alive && c.vis; if (!ok) fails++;
      console.log(`TSUNAMI ${q[4]} : ${c.wv ? `noyé ${c.k.toFixed(2)} s après le rivage, caché et éteint : ${off}` : 'épargné'}, pv ${c.hp.toFixed(0)}, sol ${c.g.toFixed(2)} m, position (${c.x.toFixed(1)} ; ${c.y.toFixed(1)} ; ${c.z.toFixed(1)})${ok ? '' : '   <-- ECHEC'}`); });
    console.log(`TSUNAMI fin : phase ${end.ph}, mer (${end.u.map(v => v.toFixed(2)).join(' ; ')}), écume ${end.f.toFixed(2)}, ${end.alive} véhicules en course, état du match ${end.state}, emportés encore animés ${end.sw}`);
    if (end.ph !== 4 || end.u[2] < 9000 || Math.abs(end.u[0]) + Math.abs(end.u[1]) + Math.abs(end.u[3]) + end.f > 0 || end.alive !== 3 || end.sw || end.vg) bad('fin de vague');
    console.log(fails ? `TSUNAMI ECHECS ${fails}` : 'TSUNAMI conforme');
    await p.evaluate(() => { window.__hook = null; });
    console.log('ERREURS', errs.length); for (const e of errs.slice(0, 6)) console.log('  ', e);
    await b.close(); srv.close(); return;
  }
  const park = () => p.evaluate(() => { const D = window.__derby; let q = 0; D.cars.forEach(o => { if (o !== D.player) { window.__put(o, -84 + 3.5 * q++, -2, 0, 0); o.hold = true; } }); });
  if (views.includes('sable')) {
    await park();
    for (const [nom, x, z] of [['rivage compact', 52, -53], ['plateau', 40, 4], ['sable sec', 12, 46]]) {
      await p.evaluate(([x, z, ab]) => { const D = window.__derby, c = D.player; c.hold = false; window.__put(c, x, z, -Math.PI / 2, 0); c.lastHitT = D.simT; if (ab) { c.hp = 30; c.wd = [60, 60, 60, 60]; } }, [x, z, process.env.ABIME === '1']);
      await frames(20); await p.keyboard.down('ArrowUp');
      // mid : une roue arrière à mi-course (la trace qu'elle laisse) ; body : hauteur de la caisse sur le relief, dernière seconde
      const r = await p.evaluate(() => new Promise(r => { const D = window.__derby, c = D.player, v = []; let n = 0, m = 0, mid = null, body = 0; window.__hook = () => { m += D.CT.mud(c.x, c.z); if (++n % 100 === 0) v.push(Math.hypot(c.vx, c.vz)); if (n === 151) mid = window.__wheel(c, 2); if (n > 240) body += c.y - D.hgt(c.x, c.z);
        if (n >= 300) { window.__hook = null; r({ v, m: m / 300, x: c.x, tr: D.rutAt(...mid) * 1000, un: window.__under(c), body: body / 60 }); } }; }));
      await p.keyboard.up('ArrowUp');
      console.log(`SABLE vehicule=${carId} sol=${nom} sable_meuble=${r.m.toFixed(2)} v1,7s=${r.v[0].toFixed(1)} v3,3s=${r.v[1].toFixed(1)} v5s=${r.v[2].toFixed(1)} m/s distance=${Math.abs(r.x - x).toFixed(0)} m trace=${r.tr.toFixed(0)} mm sous_les_roues=${r.un.toFixed(0)} mm caisse=${r.body.toFixed(3)} m`);
    }
  }
  // Traces et enfoncement : le véhicule roule 2,5 s vers l'ouest (vers le soleil) puis freine jusqu'à l'arrêt, sur le sable ferme
  // du rivage, dans le sable sec et dans la dune ; capture de l'arrière, capture d'une roue arrière, profondeurs lues par la physique.
  if (views.includes('traces')) {
    await park();
    for (const [nom, x, z] of [['rivage', 40, -53], ['sec', -14, 42], ['dune', -26, 52]]) {
      if (process.env.SOL && process.env.SOL !== nom) continue;
      await p.evaluate(([x, z]) => { const D = window.__derby, c = D.player; c.hold = false; c.lastHitT = D.simT; window.__put(c, x, z, -Math.PI / 2, 0); }, [x, z]);
      await frames(20); await p.keyboard.down('ArrowUp');
      const mid = await p.evaluate(() => new Promise(r => { const c = window.__derby.player; let n = 0, mid = null; window.__hook = () => { if (++n === 76) mid = window.__wheel(c, 2); if (n >= 150) { window.__hook = null; r(mid); } }; }));
      await p.keyboard.up('ArrowUp');
      const rolling = await p.evaluate(() => window.__under(window.__derby.player));
      await p.keyboard.down('ArrowDown');
      await p.evaluate(() => new Promise(r => { const c = window.__derby.player; let n = 0; window.__hook = () => { if (++n >= 240 || Math.hypot(c.vx, c.vz) < .4) { window.__hook = null; r(); } }; }));
      await p.keyboard.up('ArrowDown');
      await p.evaluate(() => { window.__derby.player.hold = true; }); await frames(150);   // le voile de sable levé par les roues est retombé
      // caméras du côté du soleil (hors de l'ombre du véhicule), mêmes cotes que cote.gd
      const r = await p.evaluate(mid => { const D = window.__derby, c = D.player, s = Math.sin(c.h), k = Math.cos(c.h), sg = Math.sign(k * -.906 - s * -.423) || 1, wk = Math.sign(c.wl[2].x) === sg ? 2 : 3, w = window.__wheel(c, wk), gy = D.hgt(c.x, c.z), wy = D.hgt(w[0], w[1]);
        return { m: D.CT.mud(c.x, c.z), tr: D.rutAt(mid[0], mid[1]) * 1000, un: window.__under(c), body: c.y - gy,
          cams: { traces: [c.x - s * 9 + k * sg * 2.5, gy + 2, c.z - k * 9 - s * sg * 2.5, c.x - s * 2.5, gy, c.z - k * 2.5], roue: [w[0] + k * sg * 2.1 - s * 1.1, wy + .75, w[1] - s * sg * 2.1 - k * 1.1, w[0] - s * .5, wy + .15, w[1] - k * .5] } }; }, mid);
      console.log(`TRACES vehicule=${carId} sol=${nom} sable_meuble=${r.m.toFixed(2)} trace=${r.tr.toFixed(0)} mm sous_les_roues=${r.un.toFixed(0)} mm (en roulant ${rolling.toFixed(0)} mm) caisse=${r.body.toFixed(3)} m`);
      for (const k of ['traces', 'roue']) { await p.evaluate(c => { window.__derby.DBG.cam = c; }, r.cams[k]); await shot(`${k}_${nom}`); }
      await p.evaluate(() => { const D = window.__derby; D.DBG.cam = null; D.player.hold = false; });
    }
  }
  if (views.includes('saut')) {
    await park();
    for (const dir of [1, -1]) for (const v0 of SAUT_V) {
      const hp0 = await p.evaluate(([B, dir, v0]) => { const D = window.__derby, c = D.player; c.hold = false; c.lastHitT = D.simT; /* épreuve en solitaire : la règle du contact obligatoire (60 s) n'est pas en cause */ window.__put(c, B[0] - 34 * dir * B[2], B[1] - 34 * dir * B[3], Math.atan2(B[2] * dir, B[3] * dir), v0); return c.hp; }, [BIG, dir, v0]);
      await p.keyboard.down('ArrowUp');
      const r = await p.evaluate(([B, dir]) => new Promise(r => { const D = window.__derby, c = D.player; let n = 0, air = 0, am = 0, hm = 0, vt = 0, land = 0, pm = 0, pit = 0, was = false;
        window.__hook = () => { const u = ((c.x - B[0]) * B[2] + (c.z - B[1]) * B[3]) * dir, h = c.y - D.hgt(c.x, c.z); if (Math.abs(u) < 2) vt = Math.max(vt, Math.hypot(c.vx, c.vz));
          if (c.air && u > -6) { air++; hm = Math.max(hm, h); pm = Math.max(pm, Math.abs(c.pit) * 57.3); was = true; } else { if (was && air > am) { am = air; land = u; pit = pm; } air = 0; was = false; }
          if (++n >= 420 || u > 56) { window.__hook = null; r({ am, hm, vt, land, pit, up: Math.abs(c.rol) < 1 && Math.abs(c.pit) < 1, hp: c.hp }); } }; }), [BIG, dir]);
      await p.keyboard.up('ArrowUp');
      console.log(`SAUT vehicule=${carId} sens=${dir > 0 ? 'est-ouest' : 'ouest-est'} entree=${v0} m/s crete=${r.vt.toFixed(1)} m/s vol=${(r.am / 60).toFixed(2)} s hauteur=${r.hm.toFixed(2)} m reception=${r.land.toFixed(0)} m apres la crete cabrage_max=${r.pit.toFixed(0)} deg debout=${r.up ? 'oui' : 'NON'} pv ${hp0.toFixed(0)} -> ${r.hp.toFixed(0)}`);
      await p.evaluate(() => { const c = window.__derby.player; c.vx = c.vz = c.vy = 0; c.pit = c.rol = 0; }); await frames(30);
    }
  }
  if (views.includes('terrasse')) {
    // Terrasse de l'hôtel : traversée dans sa longueur (pergola puis tables), puis choc de face contre la rotonde.
    await park();
    // Ravin : de la plage contre la pente, puis du haut dans le vide. Jamais plus haut que le bord (+3 m), et la voiture finit sur ses roues.
    for (const [nom, x, z, h, v] of [['ravin par le bas', -140, -34, 0, 20], ['ravin par le bas, en biais', -185, -30, .7, 24], ['ravin par le haut', -99, 5, -PI / 2 - .9, 16]]) {
      const r = await p.evaluate(([x, z, h, v]) => new Promise(r => { const D = window.__derby, c = D.player; let n = 0, hm = 0, ym = 0, fl = 0; c.hold = false; c.lastHitT = D.simT; window.__put(c, x, z, h, v); const hp = c.hp;
        window.__hook = () => { hm = Math.max(hm, c.y - D.hgt(c.x, c.z)); ym = Math.max(ym, c.y); if (Math.abs(c.rol) > 1.2) fl++; if (++n >= 240) { window.__hook = null; r({ hm, ym, fl, x: c.x, z: c.z, hp: hp - c.hp, nan: !Number.isFinite(c.x + c.y + c.z) }); } }; }), [x, z, h, v]);
      console.log(`RAVIN ${nom} : hauteur max ${r.hm.toFixed(2)} m au-dessus du sol, altitude max ${r.ym.toFixed(1)} m, arrivée (${r.x.toFixed(0)} ; ${r.z.toFixed(0)}), pv perdus ${r.hp.toFixed(1)}, sur le toit ${r.fl} images${r.ym > 20 || r.nan ? ' ÉCHEC' : ''}`);
    }
    for (const [nom, x, z, h, v] of [['traversée', -96, 7.1, -PI / 2, 17], ['façade', -90, 32, -PI / 2, 15]]) {
      const r = await p.evaluate(([x, z, h, v]) => new Promise(r => { const D = window.__derby, c = D.player, P0 = D.PROPS.map(q => [q.p.x, q.p.z, q.alive]); let n = 0, vm = 0, mn = 99; c.hold = false; c.lastHitT = D.simT; window.__put(c, x, z, h, v); const hp = c.hp;
        window.__hook = () => { vm = Math.max(vm, c.y - D.hgt(c.x, c.z)); mn = Math.min(mn, -D.sdf(c.x, c.z)); if (n < 90) { c.vx = Math.sin(h) * Math.max(Math.hypot(c.vx, c.vz), n < 60 && mn > 3 ? 12 : 0); } if (++n >= 260) { window.__hook = null; let mv = 0, br = 0, hn = 0; D.PROPS.forEach((q, i) => { if (q.k.startsWith('ho')) hn++; if (P0[i][2] && !q.alive) br++; else if (Math.hypot(q.p.x - P0[i][0], q.p.z - P0[i][1]) > .4) mv++; }); r({ mv, br, hn, vm, mn, x: c.x, z: c.z, hp: hp - c.hp, n: D.PROPS.length }); } }; }), [x, z, h, v]);
      console.log(`TERRASSE ${nom} : ${r.hn} accessoires de l'hôtel sur ${r.n}, ${r.mv} bousculés, ${r.br} éclatés, arrivée (${r.x.toFixed(0)} ; ${r.z.toFixed(0)}), marge au mur ${r.mn.toFixed(2)} m, pv perdus ${r.hp.toFixed(1)}, hauteur max ${r.vm.toFixed(2)} m`);
    }
  }
  if (views.includes('parcours')) {
    const r = await p.evaluate(async P => {
      const D = window.__derby, c = D.player; let q = 0; D.cars.forEach(o => { if (o !== c) { window.__put(o, -84 + 3.5 * q++, -2, 0, 0); o.hold = true; } });   // rivaux immobiles, hors du parcours
      const K = (k, d) => window.dispatchEvent(new KeyboardEvent(d ? 'keydown' : 'keyup', { key: k, code: k, bubbles: true }));
      window.__put(c, ...P[0], 0, 6); let k = 1, n = 0, air = 0, run = 0, am = 0, hm = 0, vm = 0, st = 0, w = '', tilt = 0, bk = 0, still = 0, nb = 0, hs = c.hp; const down = {}, hits = []; const set = (key, on) => { if (!!down[key] !== on) { down[key] = on; K(key, on); } };
      await new Promise(r => { window.__hook = () => { for (const o of D.cars) o.lastHitT = D.simT; while (k < P.length && Math.hypot(P[k][0] - c.x, P[k][1] - c.z) < 7) k++; if (k >= P.length || n > 9000) { ['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].forEach(a => set(a, false)); window.__hook = null; return r(); }
        let e = Math.atan2(P[k][0] - c.x, P[k][1] - c.z) - c.h; e -= Math.round(e / 6.283185) * 6.283185; const sp = Math.hypot(c.vx, c.vz), d1 = [P[k][0] - c.x, P[k][1] - c.z], d2 = k + 1 < P.length ? [P[k + 1][0] - P[k][0], P[k + 1][1] - P[k][1]] : d1;
        const th = Math.abs(Math.atan2(d1[0] * d2[1] - d1[1] * d2[0], d1[0] * d2[0] + d1[1] * d2[1])), vc = k + 1 < P.length ? Math.max(9, 26 - 17 * Math.min(1, th / 1.5)) : 26, back = bk > 0;
        if (back) bk--; still = sp < .8 && !back ? still + 1 : 0; if (still > 60) { still = 0; bk = 75; nb++; hits.push(`PARCOURS_ARRET en (${c.x.toFixed(0)} ; ${c.z.toFixed(0)}) vers le point ${k}`); }
        const br = back || sp > Math.sqrt(vc * vc + 12 * Math.max(0, Math.hypot(...d1) - 7)) || Math.abs(e) > .7 && sp > 11; set('ArrowDown', br); set('ArrowUp', !br); set('ArrowLeft', back ? e < 0 : e > .1); set('ArrowRight', back ? e > 0 : e < -.1); n++;
        const h = c.y - D.hgt(c.x, c.z); if (c.air) { air++; if (++run > am) { am = run; w = `(${c.x.toFixed(0)} ; ${c.z.toFixed(0)})`; } } else run = 0; hm = Math.max(hm, h); vm = Math.max(vm, sp); if (sp < .8 && n > 60) st++; if (c.hp < hs - 2) { hits.push(`PARCOURS_CHOC en (${c.x.toFixed(0)} ; ${c.z.toFixed(0)}) vers le point ${k} : pv ${hs.toFixed(0)} -> ${c.hp.toFixed(0)}, vitesse ${sp.toFixed(0)} m/s`); hs = c.hp; } }; });
      return { k, n, air, am, hm, vm, st, nb, w, hp: c.hp, hits };
    }, PARCOURS);
    for (const h of r.hits) console.log(h);
    console.log(`PARCOURS voiture=${carId} points=${r.k}/${PARCOURS.length} duree=${(r.n / 60).toFixed(1)} s vmax=${r.vm.toFixed(1)} m/s en_l_air=${(r.air / 60).toFixed(2)} s plus_long=${(r.am / 60).toFixed(2)} s en ${r.w} hauteur_max=${r.hm.toFixed(2)} arret=${r.st} marches_arriere=${r.nb} pv=${r.hp.toFixed(0)}`);
  }
  for (const v0 of views) {
    const [v, ph] = v0.split('@');
    if (['partie', 'parcours', 'saut', 'sable', 'traces', 'terrasse'].includes(v)) continue;
    await p.evaluate(() => window.__riv());
    if (v === 'accrochage') {
      const hp0 = await p.evaluate(() => { const D = window.__derby, o = D.cars.find(c => c !== D.player); window.__acc = o; return D.player.hp; });
      await p.evaluate(() => window.__pose(-20, 2, 0, 12));
      await p.evaluate(() => { window.__put(window.__acc, -19.4, 34, Math.PI, 11); });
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
  if (nTime) for (const ph of ['rivage', 'crete']) {
    await p.evaluate(() => window.__riv());
    await p.evaluate(a => window.__pose(...a), POSES[ph]);
    await p.evaluate(h => { for (const c of window.__derby.cars) c.hold = h; window.__draw = true; }, !!process.env.FIGE);
    if (process.env.TRACES) await p.evaluate(() => { const D = window.__derby, c = D.player, x = c.x, z = c.z, s = Math.sin(c.h), k = Math.cos(c.h);
      for (let i = 0; i < 16; i++) { const o = (i - 7.5) * 1.2, ox = x + k * o, oz = z - s * o; D.dig(ox - s * 6, oz - k * 6, ox + s * 70, oz + k * 70, 60, .13, .5); }
      window.__hook = () => D.dig(x, z, x, z, 60, .13, .5); });   // carte à renvoyer
    await frames(6);
    const f0 = await p.evaluate(() => window.__ft.length); await frames(nTime);
    const d = (await p.evaluate(([a, n]) => window.__ft.slice(a, a + n), [f0, nTime])).sort((a, b) => a - b), info = await p.evaluate(() => { const i = window.__derby.renderer.info.render; return [i.calls, i.triangles]; });
    await p.evaluate(() => { window.__draw = false; window.__hook = null; });
    console.log(`TEMPS_IMAGE_MS q=${q} vue=${ph} moyenne ${(d.reduce((a, v) => a + v, 0) / d.length).toFixed(1)} mediane ${d[d.length >> 1].toFixed(1)} p95 ${d[Math.floor(d.length * .95)].toFixed(1)} max ${d[d.length - 1].toFixed(1)} (${nTime} images, ${width} px) appels ${info[0]} triangles ${info[1]}`);
  }
  console.log('ERREURS', errs.length); for (const e of errs.slice(0, 6)) console.log('  ', e);
  await b.close(); srv.close();
})();
