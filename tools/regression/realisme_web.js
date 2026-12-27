// Réalisme en partie, jeu web : captures identiques avant/après des trois véhicules pilotes (g1, o1, e3), gros plans, temps d'image,
// mémoire et vidéo. Toutes les arènes, tous les préréglages. Grille de huit véhicules fixe, graine 4242, pas fixe de 1/60 s.
// Pendant Godot : realisme.gd (mêmes poses, mêmes cadrages). Low et Standard en profil téléphone (?mob=1) avec MOB=1.
// Usage (racine du projet ; Chromium et Playwright installés, three r128 local) :
//   THREE_JS=/chemin/three.min.js [DOCS=/autre/docs] [NUIT=1] [TEMPS=rain] [MOB=1] [MODE=classic] [LARGEUR=1280] [QX='{"rf":0}'] \
//     node tools/regression/realisme_web.js <arène> <qualité 0-3> <préfixe> <vues> [images_mesurées]
// Vues : « g1 », « o1 », « e3 » (caméra de poursuite du jeu derrière ce véhicule, les deux autres devant) ; <id>_34, _peinture, _verre,
//   _phares, _pneu, _profil, _arriere (gros plans dans l'arène) ; « cote » (g1 entre deux voitures à 3 m, flanc vu de près) ; « virage », « choc » (après trois chocs) ; « recul » (marche arrière au clavier : ligne RECUL, [image, vitesse avant, angle de la caméra autour de la voiture], et quatre captures) ; « partie » (match des IA :
//   survivants, erreurs, mémoire) ; « film » (FILM_S secondes de partie d'une traite, 30 images par
//   seconde, dans <préfixe>_film/ : la voiture du joueur est conduite au clavier, puis « Regarder la fin » si elle est éliminée ; compter 1,5 s par image).
// Rendu et compilation coupés hors des captures (chargement six fois plus court) ; CHARGE=1 : chargement réel, à mesurer à part.
// TEMPS : météo, dessinée à partir de High seulement. Temps d'image : SwiftShader, valable en relatif seulement (même machine, même scène, mesures alternées).
const { chromium } = require('playwright');
const fs = require('fs'), http = require('http'), path = require('path');
const [arena, q, prefix, views, nTime] = [+process.argv[2], +process.argv[3], process.argv[4], (process.argv[5] || '').split(',').filter(Boolean), +(process.argv[6] || 0)];
const E = process.env, W = +(E.LARGEUR || 1280), root = E.DOCS || path.join(__dirname, '..', '..', 'docs');
// MOB=1 THREE_JS=... [BROWSER=... ANGLE_GL=1] node tools/regression/realisme_web.js 0 0 /tmp/bras mains 72
const hands = views.length === 1 && views[0] === 'mains';
const GRID = hands ? ['g1', 'o1', 'e3', 'jp', 'u2', 'dp', 'x3', 'ht'] : ['g1', 'o1', 'e3', 'x3', 'rd', 'd1', 'cp', 'ht'];
// place de la scène dans l'arène : [x, z, cap] ; choisie dégagée, soleil de côté
const SPOTS = { 0: [0, 0, 1.2], 1: [0, 0, 1.2], 5: [-3, 3, 1.2], 6: [-34, 0, 1.45], 7: [-50, 0, 1.57], 8: [0, 0, 1.2], 9: [-46, -34, 1.2], 10: [0, 0, 1.4], 11: [-46, -16, 1.2], 12: [-20, 0, 1.2], 2: [0, 0, 1.2], 3: [0, 0, 1.2] };
// gros plans, repère de la voiture : [x, y, z caméra ; x, y, z visé], en fraction de la demi-largeur, de la hauteur et de la demi-longueur
const CLOSE = { '34': [2.9, 1.25, 1.75, 0, .5, .12], peinture: [1.75, 1.15, .95, .35, .62, .3], verre: [1.9, 1.35, .75, 0, .8, 0], phares: [1.1, .62, 1.75, .55, .42, .95], pneu: [2.05, .34, .98, .9, .24, .6], profil: [4.6, .75, 0, 0, .48, 0], arriere: [-2.6, 1.2, -1.85, 0, .5, -.2], cote: [2.15, .62, 1.7, .55, .5, 0] };
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.gz': 'application/octet-stream', '.bin': 'application/octet-stream', '.svg': 'image/svg+xml' };
const srv = http.createServer((rq, rs) => {
  const f = path.join(root, decodeURIComponent(rq.url.split('?')[0]).replace(/^\/$/, '/index.html'));
  if (!f.startsWith(root) || !fs.existsSync(f)) { if (!/favicon/.test(rq.url)) console.log('ABSENT', rq.url); rs.writeHead(404); return rs.end(); }
  rs.writeHead(200, { 'Content-Type': MIME[path.extname(f)] || 'application/octet-stream' });
  // accès aux variables internes, sans rien changer au jeu
  if (f.endsWith('index.html')) return rs.end(fs.readFileSync(f, 'utf8').replace('window.__derby={', 'window.__R={vehNeed,set pool(v){nextPool=v},get ENV(){return ENV},get HEMI(){return HEMI},get sun(){return sun},get fill(){return fill},get QS(){return QS},QP,get cam(){return cam},get MAT(){return MAT},get MOB(){return MOB}};window.__derby={')
    .replace('mkLiv(fury,cols[i%cols.length]);', '(window.__seed(4242+i*7),mkLiv(fury,CLS[i%CLS.length]));window.__seed(977+i);')
    .replace('if(QS.fi)PFX();if(FXA)FXA();', 'window.__inf=Object.assign({},renderer.info.render);if(QS.fi)PFX();if(FXA)FXA();')
    .replace('function newMatch(attract){clearMatch();', m => hands ? m + 'if(!attract)window.__seed(4242);' : m)
    .replace('focusCar=getFocus();', 'focusCar=window.__focus||getFocus();')
    .replace('renderer.shadowMap.enabled=true;', m => E.CHARGE === '1' ? m : '{const r0=renderer.render,c0=renderer.compile;renderer.render=function(...a){if(window.__draw||this.getRenderTarget())return r0.apply(this,a)};renderer.compile=function(...a){if(window.__draw)return c0.apply(this,a)}}' + m));
  fs.createReadStream(f).pipe(rs);
});
(async () => {
  await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const b = await chromium.launch({ executablePath: E.BROWSER || undefined, headless: !E.ANGLE_GL, handleSIGTERM: true, args: ['--use-gl=angle', E.ANGLE_GL ? '--use-angle=gl' : '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-precise-memory-info', '--js-flags=--expose-gc'] });
  const ctx = await b.newContext({ viewport: { width: W, height: Math.round(W * 9 / 16) } });
  await ctx.addInitScript(([q, night, wx, arn, mode, qx, hands]) => {
    const set = (k, v) => localStorage.setItem('bf_' + k, JSON.stringify(v));
    const P = [{ mat: 0, res: 60, sh: 1, rf: 0, gr: 0, cr: 40, dc: 40, pt: 50, li: 0, tx: 0, lod: 3, al: 1, af: 2, fm: 50, dl: 1 }, { mat: 1, res: 100, sh: 3, rf: 0, gr: 0, cr: 80, dc: 70, pt: 75, li: 0, tx: 1, lod: 2, al: 2, af: 2, fm: 75, dl: 2 },
      { mat: 2, res: 100, sh: 5, rf: 1, gr: 70, cr: 100, dc: 100, pt: 100, li: 2, tx: 2, lod: 2, al: 2, af: 2, fm: 100, dl: 3 }, { mat: 3, res: 100, sh: 5, rf: 2, gr: 100, cr: 100, dc: 100, pt: 100, li: 2, tx: 3, lod: 1, al: 2, af: 3, fm: 100, dl: 4 }];
    // résolution automatique coupée et pas de suréchantillonnage (xHigh : al 2 et non 3) : la même résolution interne dans chaque mesure
    set('qset', Object.assign({}, P[q], { ar: 0 }, qx)); set('arena', arn); set('mode', mode); set('night', night); set('wx', wx); set('cam', hands ? 3 : 0); set('opp', 7); set('type', 'g1');
    let s = 4242; Math.random = () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
    window.__seed = v => { s = v; };
    let vt = 0, last = performance.now(); window.__frames = 0; window.__ft = []; window.__draw = false;
    window.__gate = 1e9; window.requestAnimationFrame = cb => setTimeout(function g() { if (window.__gate <= 0) return void setTimeout(g, 1); window.__gate--; const n = performance.now(); window.__ft.push(n - last); last = n; window.__frames++; vt += 1000 / 60; if (window.__hook) window.__hook(); if (window.__conduit) window.__conduit(); cb(vt);
      if (window.__time) window.__time();
      if (hands && window.__derby?.state === 'play' && !window.__started) { window.__started = true; window.__gate = 0; }
    }, 0);
  }, [q, E.NUIT === '1', E.TEMPS || 'clear', arena, E.MODE || 'classic', JSON.parse(E.QX || '{}'), hands]);
  const p = await ctx.newPage(), errs = [];
  p.on('pageerror', e => errs.push('PAGEERROR ' + e.message));
  p.on('console', m => { if (['error', 'warning'].includes(m.type()) && !/fonts|ERR_FAILED|GPU stall|willReadFrequently|AudioContext|favicon/.test(m.text())) errs.push(m.text().slice(0, 1500)); });
  await p.route('**/*', r => {
    const u = r.request().url();
    if (u.includes('three.min.js')) return r.fulfill({ body: fs.readFileSync(E.THREE_JS || '/tmp/furycheck/three.min.js'), contentType: 'application/javascript' });
    if (!u.startsWith('http://127.0.0.1')) return r.abort();
    r.continue();
  });
  const t0 = Date.now();
  await p.goto(`http://127.0.0.1:${srv.address().port}/index.html${E.MOB === '1' ? '?mob=1' : ''}`, { timeout: 180000 });
  await p.waitForFunction("document.getElementById('ld').hidden && !document.getElementById('go').disabled", null, { timeout: 900000, polling: 300 });
  const tMenu = (Date.now() - t0) / 1000;
  if (hands) await p.evaluate(async ids => { await window.__R.vehNeed(ids); window.__seed(4242); }, GRID);
  await p.evaluate(ids => { window.__R.pool = ids.slice(); window.__derby.startGame(); }, GRID);
  await p.waitForFunction("window.__derby.state==='play'", null, { timeout: 900000, polling: 100 });
  const mem = () => p.evaluate(() => { if (window.gc) gc(); const i = window.__derby.renderer.info; return { mo: Math.round(performance.memory.usedJSHeapSize / 1048576), geo: i.memory.geometries, tex: i.memory.textures, prog: i.programs.length }; });
  const ids = await p.evaluate(() => window.__derby.cars.map(c => c.T.id)); console.log(`CHARGEMENT_S menu ${tMenu.toFixed(1)} partie ${((Date.now() - t0) / 1000).toFixed(1)} arene=${arena} q=${q} grille=${ids.join(',')} memoire=${JSON.stringify(await mem())}`);
  if (hands) {
    // Mesure en vraie partie. Attendre la fin du dessin évite de mesurer seulement l'envoi au GPU.
    if (String(ids) !== String(GRID)) throw Error('Grille de contrôle incomplète');
    const pas = n => p.evaluate(n => new Promise(resolve => {
      window.__draw = true; window.__gate = n;
      const wait = () => window.__gate ? setTimeout(wait, 2) : resolve();
      wait();
    }), n);
    await p.evaluate(() => {
      let i = 0;
      window.__conduit = () => {
        for (const [k, on] of [['Up', true], ['Right', i >= 20 && i < 77 || i > 156], ['Left', i >= 77 && i < 142]]) {
          const code = 'Arrow' + k;
          window.dispatchEvent(new KeyboardEvent(on ? 'keydown' : 'keyup', { code, key: code }));
        }
        i++;
      };
    });
    await pas(14); await mem(); await pas(4);
    const result = await p.evaluate(n => new Promise(resolve => {
      const D = window.__derby, gl = D.renderer.getContext(), pix = new Uint8Array(4), ms = [], calls = [];
      let last = performance.now();
      window.__time = () => {
        gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pix);
        const t = performance.now();
        ms.push(t - last); last = t; calls.push(window.__inf.calls);
        if (ms.length === n) {
          window.__time = null;
          resolve({ cockpit: D.player.ck?.on, width: gl.drawingBufferWidth, height: gl.drawingBufferHeight, ms, calls });
        }
      };
      window.__gate = n;
    }), nTime || 72);
    if (!result.cockpit) throw Error('Cockpit inactif');
    result.memory = await mem();
    fs.writeFileSync(prefix + '_mains.json', JSON.stringify(result));
    const quantile = (a, q) => {
      const sorted = a.slice().sort((x, y) => x - y), i = Math.ceil(a.length * q) - 1;
      return q === .5 && a.length % 2 === 0 ? (sorted[i] + sorted[i + 1]) / 2 : sorted[i];
    };
    console.log('MAINS', result.width, result.height, 'ms médiane', quantile(result.ms, .5), 'p95', quantile(result.ms, .95), 'dessins', quantile(result.calls, .5), result.memory);
    console.log('ERREURS', errs.length, errs.slice(0, 3));
    await b.close(); srv.close(); process.exitCode = errs.length ? 1 : 0;
    return;
  }
  if (E.JOUR) await p.evaluate(j => { window.__derby.DBG.jour = j; }, +E.JOUR);
  const frames = n => p.evaluate(n => new Promise(r => { const f0 = window.__frames, w = () => window.__frames >= f0 + n ? r() : setTimeout(w, 2); w(); }), n);
  const ui = on => p.evaluate(on => { if (!on) { const c = document.getElementById('gl'); window.__hid = []; for (const e of document.querySelectorAll('body *')) if (e !== c && !e.contains(c) && getComputedStyle(e).visibility !== 'hidden') { window.__hid.push(e); e.style.visibility = 'hidden'; } } else for (const e of window.__hid || []) e.style.visibility = ''; }, on);
  const shot = async name => {
    await ui(false); await p.evaluate(() => { window.__draw = true; });
    await frames(3); await p.screenshot({ path: `${prefix}_${name}.png`, timeout: 300000 });
    await p.evaluate(() => { window.__draw = false; }); await ui(true); console.log('CAPTURE', name);
  };
  await p.evaluate(([S, B]) => {
    const D = window.__derby;
    window.__put = (c, x, z, h, v) => { c.x = x; c.z = z; c.y = c.gP = D.hgt(x, z); c.h = h; c.vx = Math.sin(h) * v; c.vz = Math.cos(h) * v; c.vy = 0; c.w = 0; c.pit = c.rol = 0; c.flip = 0; };
    // fx le long du cap, sd vers la droite de la caméra
    window.__loc = (fx, sd) => [S[0] + Math.sin(S[2]) * fx - Math.cos(S[2]) * sd, S[1] + Math.cos(S[2]) * fx + Math.sin(S[2]) * sd];
    // le véhicule suivi roule à 12 m/s jusqu'à la marque ; les deux autres pilotes devant lui, trois quarts face et trois quarts dos ; le reste au loin
    window.__scene = (id, v, bend) => new Promise(r => {
      const C = Object.fromEntries(D.cars.map(c => [c.T.id, c])), F = C[id], oth = ['g1', 'o1', 'e3'].filter(k => k !== id).map(k => C[k]), rest = D.cars.filter(c => !['g1', 'o1', 'e3'].includes(c.T.id));
      const set = () => { [[9.5, -4.6, S[2] + 2.55], [11, 4.4, S[2] + .55]].forEach(([a, s, h], i) => { if (oth[i]) window.__put(oth[i], ...window.__loc(a, s), h, 0); }); rest.forEach((c, i) => window.__put(c, ...window.__loc(24 + 7 * (i % 2), -14 + 7 * i), S[2] + 2 + i, 0)); for (const c of D.cars) if (c !== F) c.hold = true; };
      window.__focus = F; let n = 0;
      window.__hook = () => { n++; const k = Math.min(0, n - 90) * v / 60; if (n < 4) set(); const h = S[2] + (bend || 0) * Math.min(1, n / 90) * .5; window.__put(F, ...window.__loc(k, 0), h, v); if (bend) { F.in.st = bend; } if (n >= 90) { window.__hook = null; F.vx = F.vz = 0; F.hold = true; r(); } };
    });
    window.__close = (id, c, a) => { const f = D.cars.find(k => k.T.id === id), T = f.T, hw = T.W / 2, hh = T.ride + T.H + T.cabH, hl = T.L / 2, w = (x, y, z) => [f.x + Math.cos(f.h) * x * hw + Math.sin(f.h) * z * hl, f.y + y * hh, f.z - Math.sin(f.h) * x * hw + Math.cos(f.h) * z * hl]; const p = w(c[0], c[1], c[2]); p[1] = Math.max(p[1], D.hgt(p[0], p[2]) + .25); D.DBG.cam = p.concat(w(c[3], c[4], c[5])); };
  }, [SPOTS[arena] || [0, 0, 1.2], 0]);
  const time = async (name, n) => {
    await p.evaluate(() => { for (const c of window.__derby.cars) c.hold = true; window.__draw = true; }); await frames(6);
    const f0 = await p.evaluate(() => window.__ft.length); await frames(n);
    const d = (await p.evaluate(([a, n]) => window.__ft.slice(a, a + n), [f0, n])).sort((a, b) => a - b), info = await p.evaluate(() => { const D = window.__derby, i = window.__inf || D.renderer.info.render, c = D.renderer.domElement; return [i.calls, i.triangles, c.width + 'x' + c.height]; });
    await p.evaluate(() => { window.__draw = false; });
    console.log(`TEMPS_IMAGE_MS arene=${arena} q=${q} vue=${name} mediane ${d[d.length >> 1].toFixed(1)} p95 ${d[Math.floor(d.length * .95)].toFixed(1)} moyenne ${(d.reduce((a, v) => a + v, 0) / n).toFixed(1)} (${n} images, ${info[2]}) dessins ${info[0]} triangles ${info[1]}`);
  };
  let cur = null;
  for (const v of views) {
    const [id, kind] = v.split('_');
    if (['g1', 'o1', 'e3'].includes(id)) {
      if (cur !== id) { await p.evaluate(id => window.__scene(id, 12, 0), id); cur = id; }
      if (kind) await p.evaluate(([id, c]) => window.__close(id, c), [id, CLOSE[kind]]);
      await shot(v); if (nTime && !kind) await time(v, nTime);
      await p.evaluate(() => { window.__derby.DBG.cam = null; });
    } else if (v === 'cote') {
      await p.evaluate(() => window.__scene('g1', 12, 0));
      await p.evaluate(() => { const D = window.__derby, f = D.cars.find(c => c.T.id === 'g1'), n = Math.cos(f.h), s = Math.sin(f.h); for (const [id, x, z] of [['o1', -3, .4], ['e3', 3.1, -.6]]) { const c = D.cars.find(k => k.T.id === id); window.__put(c, f.x + n * x + s * z, f.z - s * x + n * z, f.h, 0); } });
      await p.evaluate(c => window.__close('g1', c), CLOSE.cote); await frames(20); await shot('cote'); if (nTime) await time(v, nTime); await p.evaluate(() => { window.__derby.DBG.cam = null; }); cur = null;
    } else if (v === 'recul') {   // marche arrière au clavier : angle de la caméra autour de la voiture (0 : derrière, 180 : demi-tour fait)
      await p.evaluate(() => { const D = window.__derby; window.__hook = null; window.__focus = null; D.DBG.cam = null; for (const c of D.cars) c.hold = c !== D.player;
        const K = {}, key = (c, on) => { if (!!K[c] === on) return; K[c] = on; window.dispatchEvent(new KeyboardEvent(on ? 'keydown' : 'keyup', { code: c, key: c })); };
        let n = 0; window.__rev = []; window.__conduit = () => { n++; const P = D.player; key('ArrowUp', n < 40 || n > 330); key('ArrowDown', n >= 40 && n <= 330); key('ArrowLeft', n > 150 && n < 260);
          if (n % 15 === 0) { const c = D.camera.position, a = Math.atan2(c.x - P.x, c.z - P.z) - (P.h + Math.PI), v = P.vx * Math.sin(P.h) + P.vz * Math.cos(P.h); window.__rev.push([n, +v.toFixed(1), Math.round(Math.atan2(Math.sin(a), Math.cos(a)) * 57.3)]); } }; });
      await frames(130); await shot('recul_a'); await frames(60); await shot('recul_b'); await frames(110); await shot('recul_c'); await frames(120); await shot('recul_d');
      console.log('RECUL', JSON.stringify(await p.evaluate(() => window.__rev))); await p.evaluate(() => { window.__conduit = null; });
    } else if (v === 'virage') { await p.evaluate(() => window.__scene('g1', 14, 1)); await shot(v); cur = null; }
    else if (v === 'choc') {
      await p.evaluate(() => window.__scene('g1', 12, 0));
      await p.evaluate(() => { const D = window.__derby; for (const id of ['g1', 'o1', 'e3']) { const c = D.cars.find(k => k.T.id === id), T = c.T; c.hold = false; for (const [x, z, nx, nz] of [[.3, .95, 0, -1], [.95, .1, -1, 0], [-.4, -.95, 0, 1]]) { const X = x * T.W / 2, Z = z * T.L / 2, s = Math.sin(c.h), k = Math.cos(c.h); c.hurt(c.x + k * X + s * Z, c.z - s * X + k * Z, k * nx + s * nz, -s * nx + k * nz, 70000, null, false, c.m * 6); } c.hold = true; } }).catch(e => console.log('CHOC', e.message.slice(0, 200)));
      await frames(50); await shot('choc'); await p.evaluate(c => window.__close('g1', c), CLOSE['34']); await shot('choc_g1'); await p.evaluate(() => { window.__derby.DBG.cam = null; }); cur = null;
    } else if (v === 'partie' || v === 'film') {
      const sec = +(E.FILM_S || 40), dir = `${prefix}_film`; if (v === 'film') fs.mkdirSync(dir, { recursive: true });
      await p.evaluate(() => { const D = window.__derby; window.__hook = null; window.__focus = null; D.DBG.cam = null; const src = D.cars.find(c => c.ai); D.player.ai = Object.assign({}, src.ai); for (const c of D.cars) { c.hold = false; c.lastHitT = D.simT; } });
      const m0 = await mem(), n = sec * 60; let alive = 0;
      if (v === 'film') {
        await p.evaluate(() => {   // conducteur : mêmes touches qu'un joueur
          const K = {}, key = (c, on) => { if (!!K[c] === on) return; K[c] = on; window.dispatchEvent(new KeyboardEvent(on ? 'keydown' : 'keyup', { code: c, key: c })); };
          let calme = 0, rec = 0, but = null, tb = 0;
          window.__conduit = () => { const D = window.__derby, P = D.player; if (!P || !P.alive || D.state !== 'play') { for (const c in K) key(c, false); return; }
            const v = Math.hypot(P.vx, P.vz); tb--;
            if (!but || !but.alive || tb < 0) { const o = D.cars.filter(c => c !== P && c.alive).map(c => [Math.hypot(c.x - P.x, c.z - P.z) + (c === but ? 25 : 0), c]).sort((a, b) => a[0] - b[0]); but = (o.find(q => q[0] > 9) || o[0] || [0, null])[1]; tb = 260; }
            if (!but) return; const w = a => Math.atan2(Math.sin(a), Math.cos(a)), d = -w(Math.atan2(but.x + but.vx * .4 - P.x, but.z + but.vz * .4 - P.z) - P.h);
            calme = v < 1.2 && !rec ? calme + 1 : 0; if (calme > 45) { rec = 80; calme = 0; tb = 0; } if (rec > 0) rec--;
            key('ArrowUp', !rec); key('ArrowDown', rec > 0); const g = rec ? -d : d; key('ArrowRight', g > .07); key('ArrowLeft', g < -.07); }; });
        const pas = (n, d) => p.evaluate(([n, d]) => new Promise(r => { window.__draw = d; window.__gate = n; const w = () => window.__gate <= 0 ? setTimeout(r, 0) : setTimeout(w, 1); w(); }), [n, d]);
        for (let i = 0; i < n / 2; i++) {
          await p.evaluate(() => { if (window.__derby.state === 'dead') document.getElementById('bWatch').click(); });
          await pas(1, false); await pas(1, true); await p.screenshot({ path: `${dir}/${String(i).padStart(5, '0')}.jpg`, type: 'jpeg', quality: 90, timeout: 300000 });
        }
        await p.evaluate(() => { window.__draw = false; window.__conduit = null; window.__gate = 1e9; });
      } else await frames(n);
      alive = await p.evaluate(() => window.__derby.cars.filter(c => c.alive).length); console.log(`PARTIE ${sec} s vivants=${alive}/8 memoire ${JSON.stringify(m0)} -> ${JSON.stringify(await mem())}`);
    }
  }
  console.log('MEMOIRE', JSON.stringify(await mem())); console.log('ERREURS', errs.length); for (const e of errs.slice(0, 6)) console.log('  ', e);
  await b.close(); srv.close();
})();
