// Skatepark (« Urban Fury Festival »), jeu web : mêmes poses, mêmes essais et mêmes mesures que skatepark.gd (pendant Godot).
// Huit voitures, Classique, jour, temps dégagé, Math.random à graine 4242, pas fixe de 1/60 s (horloge virtuelle) ;
// Low en profil téléphone (?mob=1). Temps d'image : SwiftShader, valable en relatif seulement.
// Usage (racine du projet ; Chromium et Playwright installés, three r128 local) :
//   THREE_JS=/chemin/three.min.js [DOCS=/autre/docs] [NUIT=1] [TEMPS=rain] [FIGE=1] [DUREE=45] [ESSAIS=avant] node tools/regression/skatepark_web.js <qualité 0-3, 4 : PC> <préfixe> <vues> [images_mesurées] [voiture] [largeur]
// SEUL=1 : rivaux hors du champ (comparaison au point près). MOB=1 : profil téléphone à tout niveau ; TX=0 : textures « Simples ».
// NUIT et TEMPS n'agissent qu'avec ARENE=0, 1 ou 6 (lumière unique ailleurs).
// Vues : poses et caméras de skatepark.gd, « parcours », « essais », « saut », « partie » (ces quatre-là abîment la voiture :
// à lancer à part des poses). FIGE=1 : temps d'image avec les voitures à l'arrêt.
const { chromium } = require('playwright');
const fs = require('fs'), http = require('http'), path = require('path');
const [q, prefix, views, nTime, carId, width] = [+process.argv[2], process.argv[3], process.argv[4].split(',').filter(Boolean), +(process.argv[5] || 0), process.argv[6] || 'jp', +(process.argv[7] || 960)];
const QP = [{mat:0,res:60,sh:1,rf:0,gr:0,cr:40,dc:40,pt:50,li:0,tx:0,lod:3},{mat:1,res:100,sh:3,rf:0,gr:0,cr:80,dc:70,pt:75,li:0,tx:1,lod:2},
  {mat:2,res:100,sh:5,rf:1,gr:70,cr:100,dc:100,pt:100,li:2,tx:2,lod:2},{mat:3,res:100,sh:5,rf:2,gr:100,cr:100,dc:100,pt:100,li:2,tx:3,lod:1},
  {mat:3,res:100,sh:5,rf:2,gr:100,cr:100,dc:100,pt:100,li:2,tx:4,lod:1}];
const PI = Math.PI;
const POSES = {depart:[0,24,PI,0],esplanade:[-34,14,PI/2,14],boucle:[-34,45,PI/2,18],virage:[66,40,2.2,14],canal:[44,-45,-PI/2,16],arche:[-30,10,-PI/2,14],fresque:[14,-8,PI,10],facade:[36,8,PI/2,14],rampe:[20,-59,-PI/2,12]};
const CAMS = {reprise:[54,3,-39,42,0,-48],sol:[-47,1,51,-33,0,33],ensemble:[80,46,104,-4,0,-6],dessus:[0,150,-.1,0,0,0],village:[4,5,30,30,4,76],porte:[-52,6,4,-104,9,0],matiere:[12,2.4,-30,-2,1.4,-52],haut:[10,6,-59,-70,4,-24],hall:[46,5,14,110,9,-4],tribune:[6,6.5,52,34,5,80],regie:[60,9,40,96,6,72],secours:[-70,5,12,-112,2.5,-8],nord:[-10,5,-30,-40,8,-76]};
const RIVALS = [[7,10,2.6],[-13,16,1.2],[21,20,-2.2],[-30,4,1.8],[34,0,-1.2],[-6,28,3],[48,12,-1.6]];
const RELEVE = [[0,61],[30,61],[54,61],[70.5,56.6],[82.6,44.5],[87,28],[87,0],[87,-28],[82.6,-44.5],[70.5,-56.6],[52,-58],[38,-47],[0,-45],[-38,-47],[-54,-61],[-70.5,-56.6],[-82.6,-44.5],[-87,-28],[-87,0],[-87,28],[-82.6,44.5],[-70.5,56.6],[-54,61],[0,61]];
const PARCOURS = [[0,45],[40,45],[66,40],[76,20],[76,-20],[66,-40],[40,-45],[0,-45],[-40,-45],[-66,-40],[-76,-20],[-76,20],[-66,40],[-40,45],[0,45],[0,30],[-40,12],[-60,-25],[-40,0],[0,12],[44,2],[60,-25],[50,22],[0,26]];
const ESSAIS = process.env.ESSAIS === 'avant' ? [['talus nord de face',0,-30,PI,16,4],['talus nord de biais',-30,-40,2.5,20,4],['talus nord rasant',-44,-50,1.75,22,4],['talus est de face',60,0,PI/2,18,4],['virage nord-est',44,-52,PI/2,24,5],
  ['pont central par la rampe',-66,0,PI/2,20,5],['pile du pont central',-13,-24,0,18,4],['sous le pont de biais',-24,-20,.75,18,4],['cuvette ouest',-62,-30,PI/2,20,4],['cuvette est de biais',22,14,.85,18,4],['spine nord',0,-8,PI,18,4],['funbox',-62,30,PI/2,20,4],['culée du pont est',76,-30,0,18,4]]
  : [['quarter est de face',60,0,PI/2,18,4],['quarter est de biais',62,-22,.9,20,4],['quarter est rasant',87,-26,0,22,2],['quarter sud de face',0,36,0,18,4],['quarter sud de biais',-30,40,.9,20,4],['quarter sud rasant',-50,61,PI/2,22,3.6],
  ['virage nord-est tout droit',44,-47,PI/2,24,3],['virage sud-ouest tout droit',-44,59,-PI/2,24,3],['virage de face',60,34,.9,22,4],['barrière ouest de face',-50,0,-PI/2,22,4],['relevé ouest rasant',-87,26,PI,22,2],
  ['funbox de face',-40,-25,PI/2,22,4],['funbox de biais',-22,-48,.75,20,4],['funbox par le côté',0,2,PI,20,4],['garde-corps de face',10,-24,PI,20,3],['garde-corps longé côté piste',48,-50.2,-PI/2,22,5],['bout du garde-corps de face',50,-52,-PI/2,20,3],
  ['grande rampe de biais par le pied',50,-40,-2.16,20,4],['grande rampe à contresens',-50,-59,PI/2,22,5],['plateau vers le garde-corps',2,-61,0,8,3],['boucle nord',60,-45,-PI/2,24,5]];
const SAUT = [52, -59, -PI / 2];
// Nez du tremplin et garde-corps, lus dans les données générées (absentes de l'ancien dépôt).
const GD = (() => { try { return fs.readFileSync(path.join(__dirname, '../../scripts/arena/skate_data.gd'), 'utf8'); } catch (e) { return ''; } })();
const gdArr = k => { const m = GD.match(new RegExp('const ' + k + ' := \\[([^\\]]*)\\]')); return m ? m[1].split(',').map(Number) : null; };
const LIP = (gdArr('BIG') || [0, 4])[1], RAIL = gdArr('RAIL');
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
    window.requestAnimationFrame = cb => setTimeout(() => { const n = performance.now(); window.__ft.push(n - last); last = n; window.__frames++; vt += 1000 / 60; if (window.__park) window.__park(); if (window.__hook) window.__hook(); cb(vt); }, 0);
  }, [Object.assign({}, QP[q], process.env.TX ? { tx: +process.env.TX } : {}), carId, process.env.NUIT === '1', process.env.TEMPS || 'clear', +(process.env.ARENE || 2)]);   // ARENE=<n> : une autre arène, pour vérifier le code partagé
  const p = await ctx.newPage(), errs = [];
  p.on('pageerror', e => errs.push('PAGEERROR ' + e.message));
  p.on('console', m => { if ((m.type() === 'error' || /^grain/.test(m.text())) && !/fonts|ERR_FAILED/.test(m.text())) errs.push(m.text().slice(0, 300)); });   // « grain » : un remplacement du shader du sol n'a pas trouvé son motif
  await p.route('**/*', r => {
    const u = r.request().url();
    if (u.includes('three.min.js')) return r.fulfill({ body: fs.readFileSync(process.env.THREE_JS || '/tmp/furycheck/three.min.js'), contentType: 'application/javascript' });
    if (!u.startsWith('http://127.0.0.1')) return r.abort();
    r.continue();
  });
  const t0 = Date.now();
  await p.goto(`http://127.0.0.1:${srv.address().port}/index.html${q === 0 && process.env.MOB !== '0' || process.env.MOB === '1' ? '?mob=1' : ''}`);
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
    window.__put = (c, x, z, h, v) => { c.x = x; c.z = z; c.y = c.gP = D.hgt(x, z); c.h = h; c.vx = Math.sin(h) * v; c.vz = Math.cos(h) * v; c.vy = 0; c.w = 0; c.pit = c.rl = 0; c.rw = c.pq = 0; };
    // Rivaux reposés hors de l'aire et à 60 m de haut à chaque image (le jeu ramène à la barrière toute voiture sortie ; à cette hauteur, plus de contact) ; règle des 60 s sans contact suspendue.
    window.__seul = () => { window.__park = () => { let k = 0; for (const c of D.cars) { c.lastHitT = 1e12; if (c !== D.player) { window.__put(c, -300 - 8 * k++, 0, 0, 0); c.y = 60; c.hold = true; } } }; window.__park(); };
    window.__riv = () => { window.__park = null; let k = 0; for (const c of D.cars) if (c !== D.player) { window.__put(c, ...RIV[k++], 0); c.hold = true; } };
    // Pose : la voiture est menée à vitesse constante pendant 80 images (la caméra se cale derrière elle).
    window.__pose = (x, z, h, v) => { let n = 0; const sx = Math.sin(h) * v / 60, sz = Math.cos(h) * v / 60, x0 = x + sx * 30, z0 = z + sz * 30; return new Promise(r => { window.__hook = () => { n++; const k = Math.min(0, n - 80); window.__put(D.player, x0 + sx * k, z0 + sz * k, h, v); if (n >= 80) { window.__hook = null; r(); } }; }); };
  }, [RIVALS]);
  if (views.includes('partie')) {
    const r = await p.evaluate(async NF => {
      const D = window.__derby, cs = D.cars, rows = [], last = cs.map(c => [c.x, c.z]), z = { esplanade: 0, module: 0, boucle: 0 }; let st = 0, out = 0, hm = 0, f = 0, fl = 0; const hp0 = cs.reduce((a, c) => a + c.hp, 0);
      // Le joueur est confié à l'IA le temps de la partie : phys() ne fait réfléchir que les voitures qui ne sont pas isP.
      const src = cs.find(c => c.ai); D.player.ai = Object.assign({}, src.ai); const P = D.player; P.isP = false;
      const sd = D.sdf || ((x, z) => { const qx = Math.abs(x) - 66, qz = Math.abs(z) - 35; return Math.hypot(Math.max(qx, 0), Math.max(qz, 0)) + Math.min(Math.max(qx, qz), 0) - 26; });   // ancien dépôt : 184 x 122 m, coins de 26 m
      await new Promise(r => { window.__hook = () => { cs.forEach((c, i) => { if (!c.alive) return; const h = c.y - D.hgt(c.x, c.z); hm = Math.max(hm, h); if (c.flip) fl++; if (sd(c.x, c.z) > .5) out++; if (f % 12 === 0) { rows.push([(f / 60).toFixed(2), i, c.type || '', c.x.toFixed(2), c.z.toFixed(2), Math.hypot(c.vx, c.vz).toFixed(1), h.toFixed(2)].join(',')); z[Math.abs(D.hgt(c.x, c.z)) > .25 ? 'module' : sd(c.x, c.z) > -14 ? 'boucle' : 'esplanade']++; } if (f % 240 === 239) { if (Math.hypot(c.x - last[i][0], c.z - last[i][1]) < 1) st++; last[i] = [c.x, c.z]; } }); if (++f >= NF) { window.__hook = null; r(); } }; });
      P.ai = null; P.isP = true; return { rows, st, out, hm, z, fl, alive: cs.filter(c => c.alive).length, n: cs.length, dh: hp0 - cs.reduce((a, c) => a + Math.max(0, c.hp), 0) };
    }, +(process.env.DUREE || 20) * 60);
    fs.writeFileSync(`${prefix}_partie.csv`, 't,voiture,type,x,z,v,hauteur\n' + r.rows.join('\n') + '\n');
    console.log(`PARTIE voitures=${r.n} vivantes=${r.alive} arrets_4s=${r.st} retournees_s=${(r.fl / 60).toFixed(1)} sorties=${r.out} hauteur_max=${r.hm.toFixed(2)} pv_perdus=${r.dh.toFixed(0)} presence=${JSON.stringify(r.z)}`);
  }
  for (const [vw, PTS, LB] of [['parcours', PARCOURS, 'PARCOURS'], ['releve', RELEVE, 'RELEVE']]) if (views.includes(vw)) {
    const r = await p.evaluate(async P => {
      const D = window.__derby, c = D.player; let q = 0; window.__seul();
      const K = (k, d) => window.dispatchEvent(new KeyboardEvent(d ? 'keydown' : 'keyup', { key: k, code: k, bubbles: true }));
      window.__put(c, ...P[0], Math.PI / 2, 6); let k = 1, n = 0, air = 0, run = 0, am = 0, hm = 0, vm = 0, st = 0, w = '', tilt = 0, bk = 0, still = 0, nb = 0; const down = {}; const set = (key, on) => { if (!!down[key] !== on) { down[key] = on; K(key, on); } };
      await new Promise(r => { window.__hook = () => { while (k < P.length && Math.hypot(P[k][0] - c.x, P[k][1] - c.z) < 7) k++; if (k >= P.length || n > 6000) { ['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].forEach(a => set(a, false)); window.__hook = null; return r(); }
        let e = Math.atan2(P[k][0] - c.x, P[k][1] - c.z) - c.h; e -= Math.round(e / 6.283185) * 6.283185; const sp = Math.hypot(c.vx, c.vz), d1 = [P[k][0] - c.x, P[k][1] - c.z], d2 = k + 1 < P.length ? [P[k + 1][0] - P[k][0], P[k + 1][1] - P[k][1]] : d1;
        const th = Math.abs(Math.atan2(d1[0] * d2[1] - d1[1] * d2[0], d1[0] * d2[0] + d1[1] * d2[1])), vc = k + 1 < P.length ? Math.max(9, 26 - 17 * Math.min(1, th / 1.5)) : 26, back = bk > 0;
        if (back) bk--; still = sp < .8 && !back ? still + 1 : 0; if (still > 60) { still = 0; bk = 75; nb++; }
        const br = back || sp > Math.sqrt(vc * vc + 12 * Math.max(0, Math.hypot(...d1) - 7)) || Math.abs(e) > .7 && sp > 11; set('ArrowDown', br); set('ArrowUp', !br); set('ArrowLeft', back ? e < 0 : e > .1); set('ArrowRight', back ? e > 0 : e < -.1); n++;
        const h = c.y - D.hgt(c.x, c.z); if (h > .45) { air++; if (++run > am) { am = run; w = `(${c.x.toFixed(0)} ; ${c.z.toFixed(0)})`; } } else run = 0; hm = Math.max(hm, h); vm = Math.max(vm, sp); if (sp < .8 && n > 60) st++; }; });
      return { k, n, air, am, hm, vm, st, nb, w, hp: c.hp };
    }, PTS);
    console.log(`${LB} voiture=${carId} points=${r.k}/${PTS.length} duree=${(r.n / 60).toFixed(1)} s vmax=${r.vm.toFixed(1)} m/s en_l_air=${(r.air / 60).toFixed(2)} s plus_long=${(r.am / 60).toFixed(2)} s en ${r.w} hauteur_max=${r.hm.toFixed(2)} arret=${r.st} marches_arriere=${r.nb} pv=${r.hp.toFixed(0)}`);
  }
  if (views.includes('essais')) {
    const R = await p.evaluate(async ([E, TR, RL]) => {
      const D = window.__derby, c = D.player, out = []; window.__seul(); window.__trace = [];
      const K = (k, d) => window.dispatchEvent(new KeyboardEvent(d ? 'keydown' : 'keyup', { key: k, code: k, bubbles: true }));
      for (const e of E) {
        if (TR && !e[0].includes(TR)) continue;
        window.__put(c, e[1], e[2], e[3], e[4]); c.shT = 1e9; let n = 0, tilt = 0, flip = 0, still = 0, air = 0, hm = 0, gone = false, z0 = c.z; K('ArrowUp', true);
        await new Promise(r => { window.__hook = () => { n++; const up = Math.cos(c.pit || 0) * Math.cos(c.rl || 0); tilt = Math.max(tilt, Math.acos(Math.max(-1, Math.min(1, up))) * 57.3); if (c.flip) flip++;
          if (Math.hypot(c.vx, c.vz) < .8 && n > 30 && (D.psdf ? D.psdf(c.x, c.z, c) : -99) < -(2.5 + .5 * c.T.L)) still++; const h = c.y - D.hgt(c.x, c.z); if (h > .45) air++; hm = Math.max(hm, h); if (D.sdf && D.sdf(c.x, c.z) > 1) gone = true; if (RL) { const ins = c.x > RL[0] + 1 && c.x < RL[1] - 1; if (ins && (z0 - RL[2]) * (c.z - RL[2]) < 0) gone = true; if (!ins) z0 = c.z; } if (TR && n % 6 === 0) window.__trace.push(`TRACE t=${(n / 60).toFixed(1)} x=${c.x.toFixed(1)} z=${c.z.toFixed(1)} y=${c.y.toFixed(2)} sol=${h.toFixed(2)} v=${Math.hypot(c.vx, c.vz).toFixed(1)} pv=${c.hp.toFixed(0)} en_vie=${c.alive} psdf=${D.psdf(c.x, c.z, c).toFixed(1)}`); if (n >= e[5] * 60) { window.__hook = null; r(); } }; });
        K('ArrowUp', false); out.push([e[0], tilt, flip / 60, still / 60, air / 60, hm, c.x, c.z, Math.hypot(c.vx, c.vz), gone]);
      }
      c.shT = 0; return out;
    }, [ESSAIS, process.env.TRACE || '', RAIL]);
    if (process.env.TRACE) console.log((await p.evaluate(() => window.__trace)).join('\n'));
    let bad = 0;
    for (const e of R) { const ko = e[2] > .34 || e[3] > 1 || e[9]; if (ko) bad++; console.log(`ESSAI ${ko ? 'ECHEC' : 'ok'} voiture=${carId} ${e[0]} : assiette_max=${e[1].toFixed(0)} deg retournee=${e[2].toFixed(1)} s arret_hors_barriere=${e[3].toFixed(1)} s traverse=${e[9] ? 'oui' : 'non'} en_l_air=${e[4].toFixed(1)} s hauteur_max=${e[5].toFixed(1)} fin (${e[6].toFixed(0)} ; ${e[7].toFixed(0)}) v=${e[8].toFixed(1)}`); }
    console.log(`ESSAIS voiture=${carId} ${R.length - bad}/${R.length} sans tonneau, arrêt ni traversée`);
  }
  if (views.includes('saut')) {
    for (const v0 of [16, 20, 24, 40]) {
      const done = p.evaluate(async ([S, v0, LIP]) => {
        const D = window.__derby, c = D.player; window.__seul();
        const K = (k, d) => window.dispatchEvent(new KeyboardEvent(d ? 'keydown' : 'keyup', { key: k, code: k, bubbles: true })), down = {}, set = (k, on) => { if (!!down[k] !== on) { down[k] = on; K(k, on); } };
        c.hp = 100; if (c.zd) c.zd.fill(0); window.__put(c, S[0], S[1], S[2], Math.min(v0, 26)); const hp0 = c.hp; let n = 0, air = 0, hm = 0, ym = 0, tilt = 0, vlip = 0, vland = 0, xland = 0, was = false, vy = 0, flip = 0, landed = 0; window.__apex = false;
        await new Promise(r => { window.__hook = () => { n++; const sp = Math.hypot(c.vx, c.vz); set('ArrowUp', sp < v0 || c.x < LIP + 4); let e = S[2] - c.h; e -= Math.round(e / 6.283185) * 6.283185;
          const h = c.y - D.hgt(c.x, c.z), fly = h > .45; set('ArrowLeft', !fly && e > .02); set('ArrowRight', !fly && e < -.02);
          const up = Math.cos(c.pit || 0) * Math.cos(c.rl || 0); tilt = Math.max(tilt, Math.acos(Math.max(-1, Math.min(1, up))) * 57.3); if (c.flip) flip++;
          if (fly && !was && c.x < 12 && c.x > -8 && !vlip) vlip = sp;
          if (fly) { air++; hm = Math.max(hm, h); ym = Math.max(ym, c.y); if (vy > 0 && c.vy <= 0 && c.x < 6 && v0 === 20) window.__apex = true; } else if (was && !vland && vlip) { vland = -vy; xland = c.x; }
          was = fly; vy = c.vy; landed = vland > 0 && !fly ? landed + 1 : 0; if (c.x < -48 || landed > 60 || n >= 600) { ['ArrowUp', 'ArrowLeft', 'ArrowRight'].forEach(k => set(k, false)); window.__hook = null; r(); } }; });
        return [vlip, air / 60, hm, ym, xland, vland, tilt, flip / 60, hp0, c.hp];
      }, [SAUT, v0, LIP]);
      const r = await done;
      console.log(`SAUT voiture=${carId} consigne=${v0} m/s envol=${r[0].toFixed(1)} m/s en_l_air=${r[1].toFixed(2)} s hauteur_sol_max=${r[2].toFixed(1)} altitude_max=${r[3].toFixed(1)} reception x=${r[4].toFixed(0)} vitesse_verticale=${r[5].toFixed(1)} m/s assiette_max=${r[6].toFixed(0)} deg retournee=${r[7].toFixed(1)} s pv ${r[8].toFixed(0)} -> ${r[9].toFixed(0)}`);
    }
  }
  for (const v0 of views) {
    const v = v0;
    if (['partie', 'parcours', 'releve', 'essais', 'saut'].includes(v)) continue;
    if (v === 'allumage') {   // moment signature : quatre images du décompte, caméra fixe (comme skatepark.gd)
      await p.evaluate(() => { window.__derby.DBG.cam = [34, 5.5, -4, -70, 8, 34]; });
      for (let k = 0; k < 4; k++) { await p.evaluate(c => { const D = window.__derby; for (const x of D.cars) x.hold = true; D.state = 'count'; D.count = c; }, [3.3, 2.5, 1.7, .6][k]); await frames(2); await shot('allumage_' + k); }
      await p.evaluate(() => { window.__derby.state = 'play'; window.__derby.DBG.cam = null; }); continue;
    }
    await p.evaluate(s => s ? window.__seul() : window.__riv(), !!process.env.SEUL);
    if (POSES[v]) await p.evaluate(a => window.__pose(...a), POSES[v]);
    else await p.evaluate(c => { window.__derby.DBG.cam = c; }, CAMS[v]);
    await shot(v0);
    await p.evaluate(() => { window.__derby.DBG.cam = null; });
  }
  if (nTime) {
    await p.evaluate(() => window.__riv());
    await p.evaluate(a => window.__pose(...a), POSES.esplanade);
    await p.evaluate(h => { for (const c of window.__derby.cars) c.hold = h; window.__draw = true; }, !!process.env.FIGE);
    await frames(6);
    const f0 = await p.evaluate(() => window.__ft.length); await frames(nTime);
    const d = (await p.evaluate(([a, n]) => window.__ft.slice(a, a + n), [f0, nTime])).sort((a, b) => a - b), info = await p.evaluate(() => { const i = window.__derby.renderer.info.render; return [i.calls, i.triangles]; });
    await p.evaluate(() => { window.__draw = false; });
    console.log(`TEMPS_IMAGE_MS q=${q} moyenne ${(d.reduce((a, v) => a + v, 0) / d.length).toFixed(1)} mediane ${d[d.length >> 1].toFixed(1)} p95 ${d[Math.floor(d.length * .95)].toFixed(1)} max ${d[d.length - 1].toFixed(1)} (${nTime} images, ${width} px) appels ${info[0]} triangles ${info[1]}`);
  }
  console.log('ERREURS', errs.length); for (const e of errs.slice(0, 6)) console.log('  ', e);
  await b.close(); srv.close();
})();
