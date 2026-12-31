// Alaska « Sous les aurores », jeu web : parité du plan, conduite sur neige et glace, partie d'IA, règle d'accès
// (transmission intégrale seulement) et non-régression des autres arènes. Pendant de mais_web.js.
// Classique, jour, temps dégagé, Math.random à graine, pas fixe de 1/60 s (horloge virtuelle) ; Low en profil téléphone (?mob=1).
// Usage (racine du projet ; Chromium et Playwright installés, three r128 local, python3 + numpy pour « grille ») :
//   THREE_JS=/chemin/three.min.js [DOCS=/autre/docs] [REF=/docs/de/référence] node tools/regression/alaska_web.js <qualité 0-3> <préfixe> <essais> [voitures]
// Essais (liste à virgules) :
//   grille    hauteur, neige meuble et glace de la page contre tools/alaska_plan.py aux mêmes points (écart < 1e-3)
//   conduite  par voiture (ji,mk,d1,rm par défaut) : accélération, freinage et virage sur neige puis sur glace, montée de la
//             trouée centrale, traversée et sortie du ravin, pont, garde-corps ; ni NaN, ni toit, ni sortie d'enceinte
//   gouffre   par voiture : au bord en roulant (vivante), rival poussé dans le vide (éliminé, crédité), chute (éliminée)
//   fragile   par voiture : glace fragile derrière la rubalise (même essai que « fragile » du banc Godot) : retour à temps
//             (vivante), rival laissé 5 m derrière (sous la glace, crédité), traversée à fond (sous la glace, avant le bord
//             physique), remise en état ; captures <préfixe>_fragile_<n>.png de la traversée à la noyade (SANS_VUES=1 : aucune)
//   partie    90 s simulées à 12 voitures (onze menées par l'IA, celle du joueur sans commande) : aucune voiture d'IA
//             bloquée plus de 10 s tant qu'il en reste deux en vie, dégâts qui progressent
//   acces     200 grilles tirées, menus et salon multijoueur simulé : g1 (traction) et e3 (propulsion) refusés, d1 admise
//   traces    par voiture : creux sous les roues et garde de la caisse sur neige tassée, sur glace (aucun creux) et dans
//             la neige fraîche des chutes de neige (plus profond, 150 mm au plus), vitesse et points de vie conservés ;
//             capture <préfixe>_traces_<voiture>.png des roues dans leur trace
//   toits     par voiture : neige sur la carrosserie (couche qui monte pendant les chutes, choc de face qui vide l'avant, retour
//             en une vingtaine de secondes ; captures <préfixe>_<voiture>_{debut,milieu,plein,choc,sol,apres,retour}.png, CAPTURES=0 : sans)
//   neige     la météo unique suit son cours (adversaires retenus, 75 s) : rien avant 30 s de jeu, la moitié à 50 s,
//             pleines chutes à 70 s, WX.wet suit, une annonce
//   temps     arènes 9, 0 et 8 (ARENES=) : temps d'image, appels et triangles, voitures à l'arrêt (joueur seul, puis les
//             douze groupées devant la caméra) ; rendu logiciel sur un poste sans carte graphique
//   autres    arènes 0, 2, 3 et 8 (ARENES=a,b pour n'en faire que certaines) : chargement sans erreur, même fin de
//             trajectoire qu'avec REF (git show origin/main:docs/index.html dans un dossier dont les autres entrées
//             pointent vers docs/), à 0,5 m et 3 images près : la même page lancée deux fois s'écarte déjà de quelques
//             millimètres par image au Stade et au Dôme ; sans REF, les sommes sont seulement affichées
//   vues      captures <préfixe>_<vue>.png (mêmes points de vue que le banc Godot ; VUES=a,b pour n'en faire que certaines,
//             NUIT=1 nuit polaire, NEIGE=0 à 1 chutes de neige avancées)
// Sorties : une ligne par mesure (GRILLE, CONDUITE, FRAGILE, PARTIE, NEIGE, ACCES, AUTRES, CAPTURE), ECHECS n puis le détail ; code de sortie 1 s'il y en a.
const { chromium } = require('playwright');
const fs = require('fs'), http = require('http'), path = require('path'), cp = require('child_process');
const [q, prefix, essais, cars] = [+process.argv[2], process.argv[3], (process.argv[4] || '').split(',').filter(Boolean), (process.argv[5] || 'ji,mk,d1,rm').split(',')];
const QP = [{mat:0,res:60,sh:1,rf:0,gr:0,cr:40,dc:40,pt:50,li:0,tx:0,lod:3},{mat:1,res:100,sh:3,rf:0,gr:0,cr:80,dc:70,pt:75,li:0,tx:1,lod:2},
  {mat:2,res:100,sh:5,rf:1,gr:70,cr:100,dc:100,pt:100,li:2,tx:2,lod:2},{mat:3,res:100,sh:5,rf:2,gr:100,cr:100,dc:100,pt:100,li:2,tx:3,lod:1}];
const PI = Math.PI, AX = 100, AZ = 78, AR = 34;
// Mêmes points de vue que CAMS de tools/regression/alaska.gd (position, puis point visé).
const CAMS = {ensemble:[-78,46,-104,10,0,22],dessus:[0,190,-.1,0,0,0],panorama:[0,9.5,-72,4,16,200],glacier:[-24,3.2,22,6,26,300],chalet:[-98.5,3.4,-24,-128,4.5,-4],paddock:[-92,5,26,-116,2,4],
  gouffre_vue:[58,15,-36,90,-3,-50],balcon:[66,9,-66,92,2,-30],talus:[-66,3.2,26,-99,2,2],paroi:[10,9,-50,-20,8,-78],base:[88,3,56,122,3,84],arche:[-78,2.4,4,-101,4.5,12],station:[-60,4,10,-236,44,262],
  foret:[30,8,-40,60,9,-62],glace_detail:[-12,1.3,50,2,0,62],neige_detail:[-33,4.6,-33,-33,4.7,-41],pont_vue:[80,3,-8,92,.6,7],rubalise:[-26,1.9,60.5,-8,.3,76],panneau:[-30.5,1.1,64.2,-32.6,.9,71],au_large:[20,2.2,92,-6,0,60]};
const repo = path.join(__dirname, '..', '..'), root = process.env.DOCS || path.join(repo, 'docs');
const MIME = {'.html':'text/html','.js':'text/javascript','.json':'application/json','.jpg':'image/jpeg','.png':'image/png','.webp':'image/webp','.gz':'application/octet-stream','.svg':'image/svg+xml'};
const serve = dir => new Promise(r => { const s = http.createServer((rq, rs) => {
  const f = path.join(dir, decodeURIComponent(rq.url.split('?')[0]).replace(/^\/$/, '/index.html'));
  if (!f.startsWith(dir) || !fs.existsSync(f)) { rs.writeHead(404); return rs.end(); }
  rs.writeHead(200, { 'Content-Type': MIME[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(rs);
}); s.listen(0, '127.0.0.1', () => r(s)); });
const fails = [], fail = m => { fails.push(m); console.log('  ECHEC', m); }, f2 = v => v.toFixed(2), f1 = v => v.toFixed(1);
(async () => {
  const srv = await serve(root), ref = process.env.REF ? await serve(process.env.REF) : null;
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  // Ouvre le jeu : arène, voiture enregistrée, adversaires ; room : salon multijoueur simulé (window.claude.use('room')).
  const open = async ({ arn = 9, car = 'ji', opp = 3, s = srv, room = false, width = 960, height = 540 } = {}) => {
    const ctx = await b.newContext({ viewport: { width, height } });
    await ctx.addInitScript(([qs, car, arn, opp, room, night]) => {
      const set = (k, v) => localStorage.setItem('bf_' + k, JSON.stringify(v));
      set('qset', qs); set('arena', arn); set('mode', 'classic'); set('night', night); set('wx', 'clear'); set('cam', 0); set('opp', opp); set('type', car);
      let sd = 4242; window.__seed = v => { sd = v; };
      Math.random = () => { sd |= 0; sd = sd + 0x6D2B79F5 | 0; let t = Math.imul(sd ^ sd >>> 15, 1 | sd); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
      let vt = 0; window.__frames = 0;
      window.requestAnimationFrame = cb => setTimeout(() => { window.__frames++; vt += 1000 / 60; if (window.__hook) window.__hook(); cb(vt); }, 0);
      if (room) { window.__room = { pres: {}, onPeers(cb) { window.__peers = cb; }, presence(o) { Object.assign(this.pres, o); return Promise.resolve(); } }; window.claude = { use: async k => k === 'room' ? window.__room : null }; }
    }, [QP[q], car, arn, opp, room, process.env.NUIT === '1']);
    const p = await ctx.newPage(); p.errs = [];
    p.on('pageerror', e => p.errs.push('PAGEERROR ' + e.message));
    p.on('console', m => { if ((m.type() === 'error' || m.type() === 'warning' && /neige|grain/.test(m.text())) && !/fonts|ERR_FAILED|404/.test(m.text())) p.errs.push(m.text().slice(0, 300)); });
    await p.route('**/*', r => {
      const u = r.request().url();
      if (u.includes('three.min.js')) return r.fulfill({ body: fs.readFileSync(process.env.THREE_JS || '/tmp/furycheck/three.min.js'), contentType: 'application/javascript' });
      if (!u.startsWith('http://127.0.0.1')) return r.abort();
      r.continue();
    });
    await p.goto(`http://127.0.0.1:${s.address().port}/index.html${q === 0 ? '?mob=1' : ''}`);
    await p.waitForFunction("document.getElementById('ld').hidden && !document.getElementById('go').disabled", null, { timeout: 600000, polling: 300 });
    // Rendu coupé hors des captures : la simulation tourne bien plus vite.
    await p.evaluate(() => { const R = window.__derby.renderer, r0 = R.render; window.__draw = false; R.render = function (...a) { if (window.__draw) return r0.apply(R, a); };
      const D = window.__derby; window.__put = (c, x, z, h, v) => { c.x = x; c.z = z; c.y = c.gP = D.hgt(x, z); c.h = h; c.vx = Math.sin(h) * v; c.vz = Math.cos(h) * v; c.vy = 0; c.w = 0; c.pit = c.rl = 0; c.pq = c.rw = 0; c.flip = 0; c.steer = 0; };
      window.__key = (k, d) => window.dispatchEvent(new KeyboardEvent(d ? 'keydown' : 'keyup', { key: k, code: k, bubbles: true })); });
    p.frames = n => p.evaluate(n => new Promise(r => { const f0 = window.__frames, w = () => window.__frames >= f0 + n ? r() : setTimeout(w, 4); w(); }), n);
    p.start = async () => { await p.evaluate(() => window.__derby.startGame()); await p.waitForFunction("window.__derby.state==='play'", null, { timeout: 600000, polling: 100 }); };
    p.done = async name => { for (const e of p.errs) fail(`${name} : erreur JS : ${e}`); await ctx.close(); };
    return p;
  };

  // ---------- grille : la page contre tools/alaska_plan.py ----------
  if (essais.includes('grille')) {
    const p = await open();
    const g = await p.evaluate(([AX, AZ]) => { const D = window.__derby; D.newMatch(true);   // traces et neige retournée remises à zéro
      const hx = [], hz = [], hv = [], cx = [], cz = [], mv = [], iv = [];
      for (let z = -AZ - 2; z <= AZ + 2; z += 1.5) for (let x = -AX - 2; x <= AX + 2; x += 1.5) { hx.push(x); hz.push(z); hv.push(D.hgt(x, z)); }      // nœuds de la grille de relief (0,5 m)
      for (let z = -AZ - 1.5; z < AZ + 2; z += 2) for (let x = -AX - 1.5; x < AX + 2; x += 2) { cx.push(x); cz.push(z); mv.push(D.mudAt(x, z)); iv.push(D.iceAt(x, z)); }   // centres des cases
      return { hx, hz, hv, cx, cz, mv, iv, obst: D.OBST.length, pil: D.PILLARS.length, far: D.renderer ? 1 : 0 }; }, [AX, AZ]);
    const py = cp.execFileSync('python3', ['-B', '-c', `
import sys, json
sys.path.insert(0, ${JSON.stringify(path.join(repo, 'tools'))})
import numpy as np, alaska_plan as A
d = json.load(sys.stdin)
a = lambda k: np.array(d[k], dtype=float)
print(json.dumps(dict(h=A.height(a('hx'), a('hz')).tolist(), m=A.mud(a('cx'), a('cz')).tolist(), i=A.ice(a('cx'), a('cz')).tolist(), ob=len(A.obstacles()), rails=len(A.RAILS))))`],
      { input: JSON.stringify({ hx: g.hx, hz: g.hz, cx: g.cx, cz: g.cz }), maxBuffer: 1 << 28 });
    const r = JSON.parse(py), mx = (a, b) => a.reduce((m, v, k) => Math.max(m, Math.abs(v - b[k])), 0), dh = mx(g.hv, r.h), dm = mx(g.mv, r.m), di = mx(g.iv, r.i);
    console.log(`GRILLE points relief=${g.hv.length} cases=${g.mv.length} ecart_max hauteur=${dh.toExponential(2)} m neige_meuble=${dm.toExponential(2)} glace=${di.toExponential(2)} | relief ${f2(Math.min(...g.hv))} a ${f2(Math.max(...g.hv))} m | obstacles IA page=${g.obst} plan=${r.ob}+${r.rails * 5} | colonnes page=${g.pil} plan=${r.ob}+${r.rails * 2}`);
    if (!(dh < 1e-3)) fail(`grille : hauteur, écart ${dh}`); if (!(dm < 1e-3)) fail(`grille : neige meuble, écart ${dm}`); if (!(di < 1e-3)) fail(`grille : glace, écart ${di}`);
    if (g.obst !== r.ob + r.rails * 5) fail(`grille : ${g.obst} obstacles pour l'IA, ${r.ob + r.rails * 5} attendus`); if (g.pil !== r.ob + r.rails * 2) fail(`grille : ${g.pil} colonnes, ${r.ob + r.rails * 2} attendues`);
    await p.done('grille');
  }

  // ---------- conduite : une voiture seule, rivaux immobiles à l'écart ----------
  if (essais.includes('conduite')) for (const car of cars) {
    const p = await open({ car }); await p.start();
    const r = await p.evaluate(async ([AX, AZ, AR]) => {
      const D = window.__derby, c = D.player, K = window.__key, out = {}, bad = [], down = {}, PI = Math.PI;
      const set = (k, on) => { if (!!down[k] !== on) { down[k] = on; K(k, on); } }, keys = (u, d, l, r) => { set('ArrowUp', !!u); set('ArrowDown', !!d); set('ArrowLeft', !!l); set('ArrowRight', !!r); };
      const sdf = D.sdf;      // contour irrégulier de l'aire (AK.OL)
      { let k = 0; const away = [[-70, 40], [-60, 40], [-50, 40], [-40, 40], [-30, 40], [-20, 40]]; for (const o of D.cars) if (o !== c) { window.__put(o, ...away[k++], 0, 0); o.hold = true; } }
      let roof = 0, what = '';
      // Suit n images : fn(i) pilote et mesure ; contrôles communs : NaN, toit durable (3 s), sortie d'enceinte.
      const run = (n, fn) => new Promise(res => { let i = 0; window.__hook = () => { const stop = fn(i) === true;
        if (![c.x, c.y, c.z, c.h, c.vx, c.vz, c.vy, c.w].every(Number.isFinite)) { bad.push(`${what} : NaN à l'image ${i}`); i = n; }
        roof = Math.cos(c.rl) * Math.cos(c.pit) < .35 ? roof + 1 : 0; if (roof === 180) bad.push(`${what} : sur le toit ou le flanc 3 s en (${c.x.toFixed(0)} ; ${c.z.toFixed(0)})`);
        if (sdf(c.x, c.z) > .5 && !bad.some(b => b.startsWith(what + ' : hors'))) bad.push(`${what} : hors de l'enceinte en (${c.x.toFixed(1)} ; ${c.z.toFixed(1)})`);
        if (++i >= n || stop) { window.__hook = null; keys(0, 0, 0, 0); res(); } }; });
      const rest = async () => { c.hp = 100; keys(0, 0, 0, 0); await run(20, () => {}); }, sp = () => Math.hypot(c.vx, c.vz), surf = () => [D.mudAt(c.x, c.z), D.iceAt(c.x, c.z)];
      const mean = a => a.reduce((s, v) => s + v, 0) / Math.max(1, a.length);
      // Deux pistes plates et droites, vers l'est : neige tassée de la plaine, glace vive du lac.
      const LANE = { neige: [-44, -3], glace: [-34, 64] };
      for (const s of ['neige', 'glace']) { const [x0, z0] = LANE[s];
        // accélération : départ arrêté, pleins gaz 4 s
        what = 'accélération ' + s; window.__put(c, x0, z0, Math.PI / 2, 0); await rest(); const ic = [], md = []; let d2 = 0;
        await run(240, i => { keys(1, 0, 0, 0); ic.push(surf()[1]); md.push(surf()[0]); if (i === 119) d2 = c.x - x0; });
        out['acc_' + s] = { d2, d4: c.x - x0, v4: sp(), ice: mean(ic), mud: mean(md) };
        // freinage : lancé à 20 m/s, frein à fond jusqu'à l'arrêt
        what = 'freinage ' + s; window.__put(c, x0, z0, PI2(), 20); c.gear = 2; const xb = c.x, ib = []; let nb = 0;
        await run(900, i => { keys(0, 1, 0, 0); ib.push(surf()[1]); nb = i; return sp() < .3 || c.vx < 0; });
        out['frein_' + s] = { d: c.x - xb, t: nb / 60, ice: mean(ib), dz: c.z - z0 };
        // virage : 12 m/s tenus, braquage à fond à gauche 6 s ; rayon moyen de la trajectoire des 3 dernières secondes, dérive la plus forte
        what = 'virage ' + s; window.__put(c, x0 + 24, z0, PI2(), 12); c.gear = 2; const iv = [], vv = []; let turn = 0, way = 0, a0 = null, drift = 0;
        await run(360, i => { keys(sp() < 12, 0, 1, 0); const a = Math.atan2(c.vx, c.vz); if (i >= 30) { let q = a - c.h; q -= Math.round(q / (2 * PI)) * 2 * PI; drift = Math.max(drift, Math.abs(q) * 57.3); }
          if (i >= 180) { if (a0 !== null) { let q = a - a0; q -= Math.round(q / (2 * PI)) * 2 * PI; turn += q; way += sp() / 60; } a0 = a; iv.push(surf()[1]); vv.push(sp()); } });
        out['virage_' + s] = { r: way / Math.max(1e-3, Math.abs(turn)), v: mean(vv), ice: mean(iv), drift };
      }
      // montée de la trouée centrale : de la plaine (0 ; -6) à la crête (0 ; -58), plein nord, départ arrêté
      what = 'montée'; window.__put(c, 0, -6, PI, 0); await rest(); { let vmin = 1e9, t = 0, top = false, zmin = c.z;
        await run(1500, i => { let e = PI - c.h; e -= Math.round(e / (2 * PI)) * 2 * PI; keys(1, 0, e > .05 || c.x > .6, e < -.05 || c.x < -.6); if (c.z < -20) vmin = Math.min(vmin, sp()); zmin = Math.min(zmin, c.z); t = i; return top = c.z < -57; });
        out.montee = { ok: top, t: t / 60, vmin: vmin > 1e8 ? 0 : vmin, zmin, h: D.hgt(0, -58) - D.hgt(0, -6), v: sp() }; }
      // ravin : traversée perpendiculaire au ruisseau gelé, lancé à 10 m/s, puis sortie depuis le fond à l'arrêt
      { const a = [84, 8], b2 = [64, 20], m = [74, 14], L = Math.hypot(b2[0] - a[0], b2[1] - a[1]), n = [-(b2[1] - a[1]) / L, (b2[0] - a[0]) / L], hd = Math.atan2(-n[0], -n[1]);
        what = 'ravin lancé'; window.__put(c, m[0] + n[0] * 16, m[1] + n[1] * 16, hd, 10); c.gear = 1; let air = 0, vmin = 1e9, t = 0, ok = false, low = 1e9;
        await run(900, i => { const s = -((c.x - m[0]) * n[0] + (c.z - m[1]) * n[1]); let e = hd - c.h; e -= Math.round(e / (2 * PI)) * 2 * PI; keys(1, 0, e > .05, e < -.05); if (c.y - D.hgt(c.x, c.z) > .3) air++; vmin = Math.min(vmin, sp()); low = Math.min(low, c.y); t = i; return ok = s > 16; });
        out.ravin = { ok, t: t / 60, vmin, air: air / 60, depth: D.hgt(m[0] + n[0] * 16, m[1] + n[1] * 16) - D.hgt(m[0], m[1]) };
        what = 'ravin arrêté'; window.__put(c, m[0], m[1], hd, 0); await rest(); t = 0; ok = false;
        await run(900, i => { const s = -((c.x - m[0]) * n[0] + (c.z - m[1]) * n[1]); let e = hd - c.h; e -= Math.round(e / (2 * PI)) * 2 * PI; keys(1, 0, e > .05, e < -.05); t = i; return ok = s > 14; });
        out.ravin0 = { ok, t: t / 60, ice: D.iceAt(m[0], m[1]) }; }
      // pont : du sud au nord à 15 m/s tenus, dans l'axe (AK.BR[0])
      const BX = D.AK.BR[0];
      what = 'pont'; window.__put(c, BX, -9, 0, 15); c.gear = 2; { let dev = 0, t = 0, ok = false, hp0 = c.hp, air = 0;
        await run(900, i => { let e = Math.atan2(BX - c.x, 30 - c.z) - c.h; e -= Math.round(e / (2 * PI)) * 2 * PI; keys(sp() < 15, 0, e > .03, e < -.03); if (c.z > -3 && c.z < 15) dev = Math.max(dev, Math.abs(c.x - BX)); if (c.y - D.hgt(c.x, c.z) > .3) air++; t = i; return ok = c.z > 20; });
        out.pont = { ok, t: t / 60, dev, dhp: hp0 - c.hp, air: air / 60 }; }
      // garde-corps : choc de flanc depuis l'ouest à 30 m/s, puis de face sur le bout sud à 20 m/s ; la voiture ne doit jamais se trouver à cheval sur une lisse
      const astride = () => D.AK.RL.some(([x, z0, z1]) => Math.abs(c.x - x) < .45 && c.z > z0 + 1 && c.z < z1 - 1);
      what = 'garde-corps flanc'; window.__put(c, 74, 6, PI2(), 30); c.gear = 3; { let thr = false, xm = -1e9; await run(240, () => { keys(1, 0, 0, 0); thr = thr || astride(); if (c.z > -2.5 && c.z < 14.5) xm = Math.max(xm, c.x); }); out.rail_flanc = { thr, xm, x: c.x, z: c.z }; if (thr || xm > 87.55) bad.push(`${what} : lisse ouest traversée (x max ${xm.toFixed(2)})`); }
      await rest(); what = 'garde-corps bout'; window.__put(c, 87.55, -11, 0, 20); c.gear = 2; { let thr = false; await run(240, () => { keys(1, 0, 0, 0); thr = thr || astride(); }); out.rail_bout = { thr, x: c.x, z: c.z }; if (thr) bad.push(`${what} : voiture à cheval sur la lisse en (${c.x.toFixed(1)} ; ${c.z.toFixed(1)})`); }
      out.bad = bad; out.ice0 = D.iceAt(0, 0); return out;
      function PI2() { return Math.PI / 2; }
    }, [AX, AZ, AR]).catch(e => ({ bad: ['exception : ' + e.message.slice(0, 300)] }));
    if (r.acc_neige) {
      const N = 'neige', G = 'glace';
      console.log(`CONDUITE ${car} acceleration 4 s : neige ${f1(r.acc_neige.d4)} m (2 s ${f1(r.acc_neige.d2)} m) ${f1(r.acc_neige.v4)} m/s [glace ${f2(r.acc_neige.ice)} meuble ${f2(r.acc_neige.mud)}] | glace ${f1(r.acc_glace.d4)} m (2 s ${f1(r.acc_glace.d2)} m) ${f1(r.acc_glace.v4)} m/s [glace ${f2(r.acc_glace.ice)}]`);
      console.log(`CONDUITE ${car} freinage de 20 m/s : neige ${f1(r.frein_neige.d)} m en ${f2(r.frein_neige.t)} s | glace ${f1(r.frein_glace.d)} m en ${f2(r.frein_glace.t)} s [glace ${f2(r.frein_glace.ice)}] rapport ${f2(r.frein_glace.d / r.frein_neige.d)}`);
      console.log(`CONDUITE ${car} virage a fond : neige rayon ${f1(r.virage_neige.r)} m a ${f1(r.virage_neige.v)} m/s | glace rayon ${f1(r.virage_glace.r)} m a ${f1(r.virage_glace.v)} m/s [glace ${f2(r.virage_glace.ice)}] tenue laterale (v2/r) ${f1(r.virage_neige.v ** 2 / r.virage_neige.r)} contre ${f1(r.virage_glace.v ** 2 / r.virage_glace.r)} m/s2 | derive max neige ${r.virage_neige.drift.toFixed(0)} deg, glace ${r.virage_glace.drift.toFixed(0)} deg`);
      console.log(`CONDUITE ${car} montee de la trouee centrale (${f2(r.montee.h)} m) : ${r.montee.ok ? 'crete atteinte' : 'ECHEC, z min ' + f1(r.montee.zmin)} en ${f1(r.montee.t)} s, vitesse mini ${f1(r.montee.vmin)} m/s, arrivee ${f1(r.montee.v)} m/s`);
      console.log(`CONDUITE ${car} ravin (${f2(r.ravin.depth)} m) : lance a 10 m/s ${r.ravin.ok ? 'traverse' : 'ECHEC'} en ${f1(r.ravin.t)} s, mini ${f1(r.ravin.vmin)} m/s, en l'air ${f2(r.ravin.air)} s | depuis le fond a l'arret [glace ${f2(r.ravin0.ice)}] ${r.ravin0.ok ? 'sorti' : 'ECHEC'} en ${f1(r.ravin0.t)} s`);
      console.log(`CONDUITE ${car} pont : ${r.pont.ok ? 'passe' : 'ECHEC'} en ${f1(r.pont.t)} s, ecart a l'axe ${f2(r.pont.dev)} m, pv perdus ${f1(r.pont.dhp)}, en l'air ${f2(r.pont.air)} s | garde-corps : flanc a 30 m/s x max ${f2(r.rail_flanc.xm)} (lisse 87.33), bout a 20 m/s arret en (${f1(r.rail_bout.x)} ; ${f1(r.rail_bout.z)})`);
      if (!(r.acc_neige.ice < .05)) fail(`${car} : la piste « neige » porte de la glace (${r.acc_neige.ice})`); if (!(r.frein_glace.ice > .6)) fail(`${car} : la piste « glace » n'en porte pas assez (${r.frein_glace.ice})`);
      if (!(r.acc_neige.d4 > 15)) fail(`${car} : accélération sur neige, ${r.acc_neige.d4} m en 4 s`); if (!(r.acc_glace.d4 < r.acc_neige.d4)) fail(`${car} : pas moins de motricité sur glace`);
      if (!(r.virage_glace.drift > r.virage_neige.drift + 12)) fail(`${car} : la voiture ne part pas en glissade sur la glace (${r.virage_glace.drift} deg contre ${r.virage_neige.drift})`);
      if (!(r.frein_glace.d > r.frein_neige.d * 2)) fail(`${car} : freinage sur glace pas plus long (${r.frein_glace.d} contre ${r.frein_neige.d})`);
      if (!(r.virage_glace.v ** 2 / r.virage_glace.r < .7 * r.virage_neige.v ** 2 / r.virage_neige.r)) fail(`${car} : la glace tient autant en virage (rayon ${r.virage_glace.r} à ${r.virage_glace.v} m/s contre ${r.virage_neige.r} à ${r.virage_neige.v})`);
      if (!r.montee.ok) fail(`${car} : trouée centrale non gravie (z min ${r.montee.zmin})`); if (!r.ravin.ok) fail(`${car} : ravin non traversé lancé`); if (!r.ravin0.ok) fail(`${car} : ravin, pas de sortie depuis le fond`);
      if (!r.pont.ok) fail(`${car} : pont non passé`); if (!(r.pont.dev < 2)) fail(`${car} : pont, écart à l'axe ${r.pont.dev} m`); if (r.ice0 !== 0 && !(r.ice0 >= 0)) fail(`${car} : glace au centre ${r.ice0}`);
    }
    for (const m of r.bad) fail(`${car} : ${m}`);
    await p.done('conduite ' + car);
  }

  // ---------- traces : les roues creusent la neige et s'y enfoncent, davantage dans la neige fraîche ----------
  if (essais.includes('traces')) for (const car of cars) {
    const p = await open({ car }); await p.start();
    const r = await p.evaluate(async () => {
      const D = window.__derby, c = D.player, K = window.__key, PI = Math.PI, out = {};
      { let k = 0; const away = [[-70, 40], [-60, 40], [-50, 40], [-40, 40], [-30, 40], [-20, 40]]; for (const o of D.cars) if (o !== c) { window.__put(o, ...away[k++], 0, 0); o.hold = true; } }
      const run = (n, fn) => new Promise(res => { let i = 0; window.__hook = () => { fn(i); if (++i >= n) { window.__hook = null; res(); } }; });
      const wheels = () => { const sh = Math.sin(c.h), ch = Math.cos(c.h); return c.wl.map(w => [c.x + w.x * ch + w.z * sh, c.z - w.x * sh + w.z * ch]); };
      // Un passage vers l'est à 8 m/s tenus pendant 3 s : creux sous les roues, creux laissé derrière, garde de la caisse.
      const pass = async (x, z) => { window.__put(c, x, z, PI / 2, 8); c.gear = 2; c.hp = 100; const dw = [], dm = [], hy = []; let x1 = x, vm = 99;
        await run(180, i => { const v = Math.hypot(c.vx, c.vz); if (v < 8) K('ArrowUp', true); else K('ArrowUp', false);
          if (i >= 90) { dw.push(Math.max(...wheels().map(w => D.rutAt(w[0], w[1])))); dm.push(Math.min(...wheels().map(w => D.rutAt(w[0], w[1])))); hy.push(c.y - D.hgt(c.x, c.z)); vm = Math.min(vm, v); } x1 = c.x; });
        K('ArrowUp', false); const mean = a => a.reduce((s, v) => s + v, 0) / a.length, wy = c.wl[2] ? Math.abs(c.wl[2].x) : .8;
        let tr = 0; for (let q = x + 4; q < x1 - 3; q += .25) tr = Math.max(tr, D.rutAt(q, z + wy), D.rutAt(q, z - wy));
        let mid = 0; for (let q = x + 4; q < x1 - 3; q += .25) mid = Math.max(mid, D.rutAt(q, z));
        return { roue: mean(dw) * 1000, roueMin: Math.min(...dm) * 1000, trace: tr * 1000, milieu: mid * 1000, caisse: mean(hy), vmin: vm, pv: c.hp, mud: D.mudAt(x + 8, z), ice: D.iceAt(x + 8, z) }; };
      D.AKW.t = 0; D.AKW.said = 1;
      window.__put(c, -20, -18, 0, 0); c.hold = true; await run(120, () => {});
      out.arret = wheels().map(w => D.rutAt(w[0], w[1]) * 1000); c.hold = false;
      out.tassee = await pass(-44, -3); out.tassee2 = await pass(-44, -3);
      out.glace = await pass(-34, 64);
      D.AKW.t = 73.6; await run(3, () => {}); out.neige = D.AKW.s;
      out.fraiche = await pass(-44, -9); out.fraiche2 = await pass(-44, -9); for (let k = 0; k < 6; k++) out.fraicheN = await pass(-44, -9);
      return out; });
    const f = o => `roue ${f1(o.roue)} mm, trace ${f1(o.trace)} mm, entre les roues ${f1(o.milieu)} mm, caisse ${(o.caisse * 1000).toFixed(0)} mm, vitesse mini ${f1(o.vmin)} m/s, pv ${o.pv.toFixed(0)}`;
    console.log(`TRACES ${car} : neige tassée (mud ${f2(r.tassee.mud)}) ${f(r.tassee)} ; 2e passage ${f(r.tassee2)}`);
    console.log(`  glace ${f(r.glace)} ; chutes de neige ${f2(r.neige)} : ${f(r.fraiche)} ; 2e passage ${f(r.fraiche2)} ; 8e ${f(r.fraicheN)}`);
    console.log(`  arrêt roues ${r.arret.map(f1).join('/')} mm`);
    if (Math.min(...r.arret) < 99.999) fail(`traces ${car} : à l'arrêt une roue s'enfonce de moins de 10 cm (${r.arret.map(f1).join('/')} mm)`);
    if (r.tassee.roueMin < 99.999) fail(`traces ${car} : une roue s'enfonce de moins de 10 cm (${f1(r.tassee.roueMin)} mm)`);
    if (r.tassee.trace < 100) fail(`traces ${car} : creux de moins de 10 cm sur la neige tassée (${f1(r.tassee.trace)} mm)`);
    if (r.tassee2.trace < r.tassee.trace) fail(`traces ${car} : le 2e passage ne creuse pas`);
    if (r.glace.trace > 0) fail(`traces ${car} : creux sur la glace (${f1(r.glace.trace)} mm)`);
    if (r.fraiche.trace < r.tassee.trace + 40) fail(`traces ${car} : la neige fraîche ne s'enfonce pas plus (${f1(r.fraiche.trace)} contre ${f1(r.tassee.trace)} mm)`);
    if (r.fraicheN.trace > 150.5) fail(`traces ${car} : creux au-delà de 150 mm (${f1(r.fraicheN.trace)})`);
    if (r.tassee.caisse - r.fraiche.caisse < .03) fail(`traces ${car} : la voiture ne s'enfonce pas dans la neige fraîche (caisse ${f2(r.tassee.caisse)} puis ${f2(r.fraiche.caisse)} m)`);
    for (const k of ['tassee', 'tassee2', 'fraiche', 'fraiche2', 'fraicheN']) { if (r[k].vmin < 6.5) fail(`traces ${car} : ralentie dans la neige (${k} : ${f1(r[k].vmin)} m/s pour 8 tenus)`); if (r[k].pv < 99.5) fail(`traces ${car} : abîmée par la neige (${k} : pv ${f1(r[k].pv)})`); }
    if (r.fraiche.milieu > 5) fail(`traces ${car} : creux entre les roues (${f1(r.fraiche.milieu)} mm)`);
    // Vue rapprochée des roues dans leur trace, en fin de 8e passage (même cadrage que le banc Godot).
    await p.evaluate(() => { const D = window.__derby, c = D.player; c.hold = true; c.vx = c.vz = 0; D.DBG.cam = [c.x - 5.2, c.y + 1.15, c.z - 2.9, c.x - .6, c.y + .25, c.z - .4]; window.__draw = true;
      const cv = document.getElementById('gl'); for (const e of document.querySelectorAll('body *')) if (e !== cv && !e.contains(cv)) e.style.visibility = 'hidden'; });
    await p.frames(20); await p.screenshot({ path: `${prefix}_traces_${car}.png`, timeout: 180000 });
    await p.done('traces ' + car);
  }

  // ---------- gouffre : au bord en roulant, chute, rival poussé ----------
  if (essais.includes('gouffre')) for (const car of cars) {
    const p = await open({ car, opp: 3 }); await p.start();
    const r = await p.evaluate(async () => {
      const D = window.__derby, c = D.player, K = window.__key, down = {}, out = {}, PI = Math.PI;
      const set = (k, on) => { if (!!down[k] !== on) { down[k] = on; K(k, on); } }, keys = (u, d, l, r) => { set('ArrowUp', !!u); set('ArrowDown', !!d); set('ArrowLeft', !!l); set('ArrowRight', !!r); };
      const riv = D.cars.filter(o => o !== c); riv.forEach((o, k) => { window.__put(o, -60 + 10 * k, 40, 0, 0); o.hold = true; });
      out.ymax = -99; const run = (n, fn) => new Promise(res => { let i = 0; window.__hook = () => { for (const o of D.cars) { o.lastHitT = D.simT; if (D.akG(o.x, o.z) < 8) out.ymax = Math.max(out.ymax, o.y); } const stop = fn(i) === true; if (++i >= n || stop) { window.__hook = null; keys(0, 0, 0, 0); res(); } }; });
      // bord : 3 s le long du vide, à 3 m environ, 12 m/s tenus plein sud
      window.__put(c, 81.1, -30, PI, 12); c.gear = 2; let gmin = 1e9;
      await run(100, () => { keys(Math.hypot(c.vx, c.vz) < 12, 0, 0, 0); gmin = Math.min(gmin, D.akG(c.x, c.z)); });
      out.bord = { alive: c.alive, gmin, hp: c.hp };
      // poussée : le rival à l'arrêt à 2 m du vide, le joueur le pousse à 16 m/s plein est puis freine à 4 m du vide
      const o = riv[0]; window.__put(o, 83.2, -40, PI / 2, 0); o.hold = true; window.__put(c, 62, -40, PI / 2, 16); c.gear = 2; const k0 = c.kills; let hit = false, t = 0;
      const tr = []; await run(420, i => { hit = hit || D.akG(c.x, c.z) < 4; keys(!hit, hit, 0, 0); t = i; if (i % 6 === 0) tr.push([i, c.x, c.y, c.z, c.hp, o.x, o.y, o.z, o.hp].map(v => +v.toFixed(1)).join(' ')); return !o.alive; }); out.tr = tr.join(' | ') + ' rival=' + o.type;
      out.pousse = { dead: !o.alive, fell: !!o.fell, t: t / 60, kills: c.kills - k0, me: c.alive, hp: c.hp, y: o.y, x: o.x, z: o.z, g: D.akG(o.x, o.z), s: D.sdf(o.x, o.z) };
      // chute : le joueur lancé à 15 m/s dans le vide
      c.hp = 100; if (!c.alive) { out.chute = { skip: true }; return out; }
      window.__put(c, 68, -40, PI / 2, 15); c.gear = 2; t = 0;
      await run(420, i => { keys(1, 0, 0, 0); t = i; return !c.alive; });
      out.chute = { dead: !c.alive, fell: !!c.fell, t: t / 60, y: c.y };
      // l'épave : quatre secondes de plus, elle doit finir au fond, dans le contour, sans être renvoyée en l'air
      await run(240, () => { keys(0, 0, 0, 0); }); Object.assign(out.chute, { x: c.x, z: c.z, y1: c.y, ins: D.sdf(c.x, c.z), g: D.akG(c.x, c.z), gy: D.hgt(c.x, c.z), o: [o.x, o.y, o.z, D.akG(o.x, o.z), D.hgt(o.x, o.z)] }); return out;
    }).catch(e => ({ err: e.message.slice(0, 300) }));
    if (r.err) fail(`gouffre ${car} : exception ${r.err}`); else {
      console.log(`GOUFFRE ${car} bord : vivant=${r.bord.alive} au plus pres ${f2(r.bord.gmin)} m du vide, pv ${f1(r.bord.hp)} | poussee : rival detruit=${r.pousse.dead} tombe=${r.pousse.fell} en ${f2(r.pousse.t)} s en (${f1(r.pousse.x)} ; ${f1(r.pousse.y)} ; ${f1(r.pousse.z)}) gouffre ${f2(r.pousse.g)} m bord ${f2(r.pousse.s)} m, eliminations +${r.pousse.kills}, joueur vivant=${r.pousse.me} | chute : ${r.chute.skip ? 'non faite (joueur tombe avec le rival)' : `detruit=${r.chute.dead} tombe=${r.chute.fell} en ${f2(r.chute.t)} s a y=${f1(r.chute.y)}, epave dans le contour=${r.chute.ins < 0} a y=${f1(r.chute.y1)} (sol ${f1(r.chute.gy)}, gouffre ${f1(r.chute.g)} m), epave rivale y=${f1(r.chute.o[1])} (sol ${f1(r.chute.o[4])}, gouffre ${f1(r.chute.o[3])} m)`} | hauteur max pres du gouffre ${f1(r.ymax)} m`);
      if (r.ymax > 9) fail(`gouffre ${car} : véhicule renvoyé en l'air (${f1(r.ymax)} m)`);
      if (!r.chute.skip && (r.chute.y1 < r.chute.gy - 1.2 || r.chute.o[1] < r.chute.o[4] - 1.2)) fail(`gouffre ${car} : épave sous le sol`);
      if (process.env.TRACE) console.log('  trace (image, joueur x y z pv, rival x y z pv) : ' + r.tr);
      if (!r.bord.alive) fail(`gouffre ${car} : détruit en longeant le bord`); if (!(r.pousse.dead && r.pousse.fell)) fail(`gouffre ${car} : rival poussé non éliminé`); if (r.pousse.dead && r.pousse.kills !== 1) fail(`gouffre ${car} : élimination non créditée (${r.pousse.kills})`);
      if (!r.chute.skip && !(r.chute.dead && r.chute.fell)) fail(`gouffre ${car} : chute sans élimination`);
    }
    await p.done('gouffre ' + car);
  }

  // ---------- fragile : la glace derrière la rubalise ----------
  if (essais.includes('fragile')) for (const car of cars) {
    const p = await open({ car }); await p.start(); const shots = !process.env.SANS_VUES;
    if (shots) await p.exposeFunction('__shoot', async n => { await p.screenshot({ path: `${prefix}_fragile_${n}.png`, timeout: 180000 }); });
    const r = await p.evaluate(async shots => {
      const D = window.__derby, c = D.player, K = window.__key, PI = Math.PI, out = {}, Z = D.AK.TZ, th = () => D.akTh(c.x, c.z), cuts = () => D.AKT.cut.filter(v => v >= 0).length, others = D.cars.filter(o => o !== c);
      const run = (n, fn) => new Promise(res => { let i = 0; window.__hook = () => { for (const o of D.cars) o.lastHitT = D.simT; const stop = fn(i) === true; if (++i >= n || stop) { window.__hook = null; res(); } }; });
      const shoot = async n => { if (!shots) return; window.__draw = true; document.getElementById('bPause').click(); document.getElementById('pause').hidden = true; await new Promise(res => { let i = 0; window.__hook = () => { if (++i > 3) { window.__hook = null; res(); } }; }); await window.__shoot(n); window.__draw = false; document.getElementById('bPause').click(); };
      others.forEach((o, i) => { window.__put(o, -60 + 8 * i, 20, 0, 0); o.hold = true; });
      // 1. retour à temps
      window.__put(c, 8, Z[24] + 6, PI, 7); c.gear = 1; K('ArrowUp', true); let top = 0; await run(420, () => { top = Math.max(top, c.wear || 0); return c.z < 20; }); K('ArrowUp', false);
      out.retour = { alive: c.alive, top, fin: c.wear || 0, cuts: cuts() };
      // 2. rival laissé 5 m derrière la rubalise, dernier choc du joueur
      const o = others[0]; o.ai = null; o.think = () => {}; o.hold = false; o.in.thr = o.in.brk = o.in.st = 0; window.__put(o, 34, Z[30] + 5, 0, 0); window.__put(c, 0, 0, 0, 0); o.lastBy = c; o.lastByT = D.simT; const k0 = c.kills; let td = -1;
      await run(720, i => { if (!o.alive && td < 0) td = i / 60; return td >= 0 && i / 60 > td + 4; });
      out.rival = { sunk: !!o.sunk, td, y: o.y, kills: c.kills - k0 };
      // 2 bis. épave éteinte, endormie 5 m derrière la rubalise : elle se réveille et coule. Rien n'est dessiné ici : ses lots ne finiraient jamais, ils sont donnés pour finis
      const e = others[1]; e.ai = null; e.think = () => {}; e.hold = false; e.hp = 0; e.die(); e.cool(); window.__put(e, 20, Z[27] + 5, 0, 0); e.wear = 0; const lot = e.lot; e.lot = null; let slp = false, te = -1, yb = 0;
      await run(720, i => { if (e.slp && !e.sunk && !slp) { slp = true; e.still(); } if (e.sunk && te < 0) te = i / 60; yb = e.y; return te >= 0 && i / 60 > te + 4; });
      out.epave = { slp, sunk: !!e.sunk, te, y: yb, reveil: !e.slp && !e.kid }; e.lot = lot;
      // 3. traversée à fond
      window.__put(c, -14, 52, 0, 13); c.gear = 2; K('ArrowUp', true); let t0 = -1, t = 0, at = null, s0 = 0, s1 = 0, f = 0; td = -1; const next = [.12, .5, 1.1, 2, 3];
      while (f < 900 && !(td >= 0 && t - td > 5)) { await run(1, () => {}); f++; t = f / 60; const d = th();
        if (t0 < 0 && d > 0) t0 = t; if (!s0 && d > .6) { s0 = 1; await shoot(0); } if (!s1 && c.wear > .6 && c.alive) { s1 = 1; out.hud = !document.getElementById('thn').hidden; await shoot(1); }
        if (!c.alive && td < 0) { td = t; at = [c.x, c.z, Math.hypot(c.vx, c.vz), d, D.sdf(c.x, c.z)]; K('ArrowUp', false); }
        if (td >= 0 && next.length && t - td > next[0]) { next.shift(); await shoot(6 - next.length); } }
      out.fond = { sunk: !!c.sunk, dt: td - t0, at, y: c.y, erre: at ? Math.hypot(c.x - at[0], c.z - at[1]) : 0, cuts: cuts(), marks: D.AKT.marks, msg: [...document.querySelectorAll('#feed div')].map(e => e.textContent) };
      D.newMatch(false); out.remise = { cuts: cuts(), marks: D.AKT.marks }; return out; }, shots).catch(e => ({ err: e.message.slice(0, 300) }));
    if (process.env.BRUT) console.log(JSON.stringify(r)); if (r.err) fail(`fragile ${car} : exception ${r.err}`); else {
      console.log(`FRAGILE ${car} retour : vivante=${r.retour.alive} usure max ${f2(r.retour.top)} fin ${f2(r.retour.fin)}, brins rompus ${r.retour.cuts} | rival : sous la glace=${r.rival.sunk} en ${f2(r.rival.td)} s, y 4 s apres ${f1(r.rival.y)}, eliminations +${r.rival.kills} | traversee : sous la glace=${r.fond.sunk} ${f2(r.fond.dt)} s apres la rubalise, a ${f1(r.fond.at[3])} m d'elle et ${f1(-r.fond.at[4])} m du bord physique, ${f1(r.fond.at[2])} m/s ; 5 s apres y=${f1(r.fond.y)}, erre ${f1(r.fond.erre)} m, marques ${r.fond.marks}, alerte affichee=${r.hud}, « ${r.fond.msg[0]} » | remise : brins ${r.remise.cuts}, marques ${r.remise.marks}`);
      if (!r.retour.alive || r.retour.fin > .01) fail(`fragile ${car} : revenue à temps, mais détruite ou usure restante (${r.retour.fin})`); if (!(r.retour.top > .02)) fail(`fragile ${car} : la glace ne s'use pas`);
      if (!r.rival.sunk || Math.abs(r.rival.td - 5) > .3) fail(`fragile ${car} : rival sous la glace en ${r.rival.td} s (5 attendues)`); if (r.rival.kills !== 1) fail(`fragile ${car} : élimination non créditée`);
      console.log(`FRAGILE ${car} epave : endormie=${r.epave.slp} sous la glace=${r.epave.sunk} en ${f2(r.epave.te)} s, y 4 s apres ${f1(r.epave.y)}`);
      if (!r.epave.slp || !r.epave.sunk || r.epave.y > -3 || !r.epave.reveil) fail(`fragile ${car} : épave endormie qui ne coule pas (${JSON.stringify(r.epave)})`);
      if (!r.fond.sunk || !(r.fond.at[4] < -2)) fail(`fragile ${car} : la glace ne cède pas avant le bord physique`); if (r.fond.y > -3) fail(`fragile ${car} : la voiture ne coule pas (y ${r.fond.y})`); if (!r.hud) fail(`fragile ${car} : alerte non affichée`);
      if (r.remise.cuts || r.remise.marks) fail(`fragile ${car} : rubalise ou glace non remise en état`); }
    await p.done('fragile ' + car);
  }

  // ---------- partie : 12 voitures, 90 s ; onze menées par l'IA, celle du joueur reste sans commande (cible immobile) ----------
  if (essais.includes('partie')) {
    const p = await open({ car: cars[0], opp: 11 }); await p.start();
    const r = await p.evaluate(async ([AX, AZ, AR]) => {
      const D = window.__derby, cs = D.cars, P = D.player, src = cs.find(c => c.ai); P.ai = Object.assign({}, src.ai, { tgt: null, t: 0 });   // sans la cible de la voiture copiée : ce peut être le joueur lui-même
      const sdf = D.sdf;      // contour irrégulier de l'aire (AK.OL)
      const anc = cs.map(c => [c.x, c.z, 0]), stuck = [], bad = [], roof = cs.map(() => 0), hp0 = cs.reduce((a, c) => a + c.hp, 0), steps = [], zone = { lac: 0, plaine: 0, foret: 0, boucle: 0 }; let f = 0, hm = 0, vm = 0;
      const tid = c => c.T && c.T.id || '?';
      await new Promise(res => { window.__hook = () => { const seule = cs.filter(c => c.alive).length < 2; cs.forEach((c, i) => {
        if (![c.x, c.y, c.z, c.h, c.vx, c.vz].every(Number.isFinite)) { if (!bad.some(b => b.startsWith('NaN ' + i))) bad.push(`NaN ${i} (${tid(c)}) à ${(f / 60).toFixed(1)} s`); return; }
        if (!c.alive) return; const h = c.y - D.hgt(c.x, c.z), v = Math.hypot(c.vx, c.vz); hm = Math.max(hm, h); vm = Math.max(vm, v);
        if (sdf(c.x, c.z) > .5 && !bad.some(b => b.startsWith('hors ' + i))) bad.push(`hors ${i} (${tid(c)}) en (${c.x.toFixed(1)} ; ${c.z.toFixed(1)}) à ${(f / 60).toFixed(1)} s`);
        roof[i] = Math.cos(c.rl) * Math.cos(c.pit) < .35 ? roof[i] + 1 : 0; if (roof[i] === 300) bad.push(`toit ${i} (${tid(c)}) 5 s en (${c.x.toFixed(0)} ; ${c.z.toFixed(0)})`);
        // bloquée : vivante, et restée plus de 10 s à moins de 1,5 m du même point (ni la voiture du joueur, sans commande, ni la dernière en vie, qui s'arrête)
        if (c === P || seule || Math.hypot(c.x - anc[i][0], c.z - anc[i][1]) > 1.5) anc[i] = [c.x, c.z, f]; else if (f - anc[i][2] === 600) stuck.push(`${tid(c)} en (${c.x.toFixed(1)} ; ${c.z.toFixed(1)}) de ${(anc[i][2] / 60).toFixed(0)} à ${(f / 60).toFixed(0)} s, glace ${D.iceAt(c.x, c.z).toFixed(2)}, pv ${c.hp.toFixed(0)}`);
        if (f % 30 === 0) zone[D.iceAt(c.x, c.z) > .5 ? 'lac' : c.z < -14 ? 'foret' : sdf(c.x, c.z) > -15 ? 'boucle' : 'plaine']++; });
        if (++f % 1800 === 0) steps.push([cs.filter(c => c.alive).length, hp0 - cs.reduce((a, c) => a + Math.max(0, c.hp), 0)]);
        if (f >= 5400) { window.__hook = null; res(); } }; });
      P.ai = null; return { n: cs.length, types: cs.map(tid), drives: cs.map(c => c.T.drive), stuck, bad, steps, hm, vm, zone, fell: cs.filter(c => c.fell).map(tid), sunk: cs.filter(c => c.sunk).map(tid), wet: D.WX.wet, snow: D.AKW.s };
    }, [AX, AZ, AR]);
    console.log(`PARTIE gouffre : tombees=${r.fell.length} (${r.fell.join(' ')}) sous_la_glace=${r.sunk.length} (${r.sunk.join(' ')}) | neige a 90 s=${f2(r.snow)} adherence WX.wet=${f2(r.wet)}`);
    console.log(`PARTIE voitures=${r.n} (${r.types.join(' ')}) vivantes a 30/60/90 s=${r.steps.map(s => s[0]).join('/')} pv_perdus=${r.steps.map(s => s[1].toFixed(0)).join('/')} bloquees_10s=${r.stuck.length} hauteur_max=${f2(r.hm)} vmax=${f1(r.vm)} m/s presence=${JSON.stringify(r.zone)}`);
    for (const s of r.stuck) fail(`partie : bloquée ${s}`); for (const m of r.bad) fail(`partie : ${m}`);
    if (r.n !== 12) fail(`partie : ${r.n} voitures au lieu de 12`); if (r.drives.some(d => d !== 'awd')) fail(`partie : grille avec ${r.drives.join(',')}`);
    // une partie finie (une seule voiture en vie au relevé d'avant) ne fait plus de dégâts
    if (!(r.steps[0][1] > 0) || [1, 2].some(i => r.steps[i - 1][0] > 1 && r.steps[i][1] <= r.steps[i - 1][1])) fail(`partie : les dégâts ne progressent pas (${r.steps.map(s => s[1].toFixed(0))})`);
    await p.done('partie');
  }

  // ---------- accès : tirages, menus, salon ----------
  // ---------- toits : la neige s'amasse sur le toit et le capot, tombe aux chocs, puis revient ----------
  if (essais.includes('toits')) for (const car of cars) {
    const p = await open({ car, opp: 1 }); await p.start();
    const shot = async (n, w) => { await p.evaluate(w => { const D = window.__derby, c = D.player, s = Math.sin(c.h), k = Math.cos(c.h), P = (x, y, z) => [c.x + x * k + z * s, c.y + y, c.z - x * s + z * k];
        D.DBG.cam = [...P(...(w || [3.1, 3.3, 4.6])), ...P(0, .9, .2)]; const cv = document.getElementById('gl'); window.__hid = []; for (const e of document.querySelectorAll('body *')) if (e !== cv && !e.contains(cv) && getComputedStyle(e).visibility !== 'hidden') { window.__hid.push(e); e.style.visibility = 'hidden'; } window.__draw = true; }, w);
      await p.frames(3); await p.screenshot({ path: `${prefix}_${car}_${n}.png`, timeout: 180000 });
      await p.evaluate(() => { window.__draw = false; window.__derby.DBG.cam = null; for (const e of window.__hid) e.style.visibility = ''; }); console.log('CAPTURE', car, n); };
    // reste(t) : neige des quatre coins (avant +x, avant -x, arrière +x, arrière -x), de 0 à 1
    const reste = () => p.evaluate(() => { const D = window.__derby, o = D.player.chU.uSnO.value; return ['x', 'y', 'z', 'w'].map(k => Math.max(0, Math.min(1, D.SNU.value - o[k]))); });
    const pose = () => p.evaluate(() => { const D = window.__derby, c = D.player, o = D.cars.find(o => o !== c); c.hp = 100; window.__put(c, -44, -3, Math.PI / 2, 0); o.hold = true; window.__put(o, 0, 40, 0, 0); });
    const a = t => p.evaluate(t => { window.__derby.AKW.t = t; }, t); const R = {};
    await pose(); await p.frames(30); R.avant = await reste();
    for (const [n, t] of [['debut', 55], ['milieu', 63], ['plein', 74]]) { await a(t); await p.frames(6); R[n] = await reste(); if (process.env.CAPTURES !== '0') await shot(n); }
    // Choc de face à 9 m/s contre une voiture à l'arrêt (modèle tiré au hasard : la secousse varie). Points de vie en réserve : détruite, elle fondrait.
    await p.evaluate(() => { const D = window.__derby, c = D.player, o = D.cars.find(o => o !== c); c.hp = 1e4; window.__put(c, -44, -3, Math.PI / 2, 9); window.__put(o, -36, -3, -Math.PI / 2, 0); });
    await p.evaluate(() => new Promise(r => { const D = window.__derby, c = D.player, T0 = D.simT; window.__hook = () => { if (c.vx < 7 || D.simT - T0 > 3) { window.__hook = null; r(); } }; })); await p.frames(7); R.choc = await reste();
    if (process.env.CAPTURES !== '0') await shot('choc', [4.6, 1.7, 3.4]);
    await p.evaluate(() => { const D = window.__derby, o = D.cars.find(o => o !== D.player); window.__put(o, 0, 40, 0, 0); o.step = () => { }; D.player.hold = true; });   // rival figé : il viendrait percuter await p.frames(20); if (process.env.CAPTURES !== '0') await shot('sol', [4.6, 1.7, 3.4]);
    await p.frames(220); if (process.env.CAPTURES !== '0') await shot('apres'); const n0 = await reste();
    await p.frames(1200); R.retour = await reste(); if (process.env.CAPTURES !== '0') await shot('retour');
    // Moteur en feu après le choc : la neige fond dix secondes de plus sur ce bout.
    const feu = await p.evaluate(() => window.__derby.player.efT > 0);
    // Épave : la neige fond pendant l'incendie, puis revient sur la carcasse froide.
    await p.evaluate(() => window.__derby.player.die()); await p.frames(4); R.feu = await reste(); await p.evaluate(() => { window.__derby.AKW.t += 28; }); await p.frames(4); R.feu2 = await reste(); await p.evaluate(() => { window.__derby.AKW.t += 28; }); await p.frames(4); R.epave = await reste();
    const f = v => v.map(x => x.toFixed(2)).join(' ');
    console.log(`TOITS ${car} : avant les chutes ${f(R.avant)} | debut ${f(R.debut)} | milieu ${f(R.milieu)} | plein ${f(R.plein)} | choc de face ${f(R.choc)} | 4 s apres ${f(n0)} | 24 s apres ${f(R.retour)}${feu ? ' (moteur en feu)' : ''} | detruite ${f(R.feu)}, 28 s apres ${f(R.feu2)}, 56 s apres ${f(R.epave)}`);
    if (Math.max(...R.avant) > 0) fail(`toits ${car} : de la neige avant les chutes`); if (!(R.debut[0] > .1 && R.debut[0] < R.milieu[0] && R.milieu[0] < R.plein[0] && R.plein[0] > .97)) fail(`toits ${car} : la couche ne monte pas peu à peu`);
    if (!(Math.max(R.choc[0], R.choc[1]) < .6)) fail(`toits ${car} : le choc de face ne vide pas l'avant (${f(R.choc)})`); if (!(Math.min(R.choc[2], R.choc[3]) > Math.max(R.choc[0], R.choc[1]) + .15)) fail(`toits ${car} : l'arrière perd autant que l'avant (${f(R.choc)})`);
    if (!(Math.min(...R.retour) > (feu ? .5 : .95))) fail(`toits ${car} : la neige ne revient pas (${f(R.retour)})`);
    if (Math.max(...R.feu, ...R.feu2) > 0 || Math.min(...R.epave) < .95) fail(`toits ${car} : neige sur une épave en feu, ou absente de l'épave froide`);
    await p.done('toits ' + car);
  }

  // ---------- neige : la météo unique suit son cours (adversaires retenus, voiture du joueur à l'arrêt) ----------
  if (essais.includes('neige')) {
    const p = await open({ car: cars[0], opp: 3 }); await p.start();
    const r = await p.evaluate(() => new Promise(res => { const D = window.__derby, W = D.AKW, pts = []; let f = 0, said = -1;
      for (const o of D.cars) if (o !== D.player) o.hold = true;
      window.__hook = () => { for (const o of D.cars) o.lastHitT = D.simT; if (said < 0 && W.said) said = f / 60;
        if (++f % 600 === 0) pts.push([f / 60, W.s, D.WX.wet, D.state]); if (f >= 4500) { window.__hook = null; res({ pts, said, wi: document.getElementById('wxi').textContent }); } }; }));
    const at = t => r.pts.find(a => a[0] === t);
    console.log(`NEIGE ${r.pts.map(a => `${a[0]} s : ${f2(a[1])}`).join(', ')} | annonce a ${f1(r.said)} s de jeu | sol glissant WX.wet=${f2(at(70)[2])} | affichage « ${r.wi} »`);
    if (r.pts.some(a => a[3] !== 'play')) fail(`neige : la partie s'est arrêtée (${r.pts.map(a => a[3]).join(' ')})`);
    if (at(20)[1] !== 0 || at(30)[1] > .01) fail(`neige : elle tombe avant 30 s de jeu (${f2(at(20)[1])} à 20 s, ${f2(at(30)[1])} à 30 s)`);
    if (!(at(50)[1] > .45 && at(50)[1] < .6)) fail(`neige : ${f2(at(50)[1])} à 50 s (0,5 attendu)`);
    if (!(at(70)[1] > .99)) fail(`neige : ${f2(at(70)[1])} à 70 s (1 attendu)`);
    if (r.pts.some(a => Math.abs(a[1] - a[2]) > 1e-6)) fail('neige : WX.wet ne suit pas les chutes');
    if (!(Math.abs(r.said - 30) < 1.5)) fail(`neige : annonce à ${f1(r.said)} s de jeu (30 attendu)`);
    await p.done('neige');
  }

  if (essais.includes('acces')) {
    const p = await open({ car: 'd1', room: true });
    const r = await p.evaluate(() => { const D = window.__derby, T = D.TYPES, all = Object.keys(T), bad = new Set(); let n = 0;
      for (let k = 0; k < 200; k++) for (const id of D.gridIds(12)) { n++; if (T[id].drive !== 'awd') bad.add(id); }
      const demo = []; for (let k = 0; k < 4; k++) { D.newMatch(true); for (const c of D.cars) demo.push(c.T.id); }
      return { n, bad: [...bad], demo, ok: D.arIds(), awd: all.filter(id => T[id].drive === 'awd'), g1: D.arOK('g1'), e3: D.arOK('e3'), d1: D.arOK('d1'), other: all.every(id => D.arOK(id, 0) && D.arOK(id, 8)), all: all.length }; });
    console.log(`ACCES tirages=200 modeles=${r.n} refuses_tires=${r.bad.length} | demos=${r.demo.length} voitures, hors regle=${r.demo.filter(id => !r.awd.includes(id)).length} | admis=${r.ok.length}/${r.all} (${r.ok.join(' ')}) | g1=${r.g1} e3=${r.e3} d1=${r.d1} | autres arenes sans restriction=${r.other}`);
    if (r.bad.length) fail(`accès : modèles refusés tirés : ${r.bad}`); if (r.demo.some(id => !r.awd.includes(id))) fail('accès : démo avec un modèle refusé');
    if (r.g1 || r.e3 || !r.d1 || !r.other || r.ok.join() !== r.awd.join()) fail(`accès : règle (g1 ${r.g1}, e3 ${r.e3}, d1 ${r.d1}, autres ${r.other})`);
    // menus : d1 admise, puis choix enregistré refusé (g1, e3)
    const menu = () => p.evaluate(() => { const D = window.__derby, $ = id => document.getElementById(id); D.goSc('veh'); const veh = { rule: $('vRule').hidden ? '' : $('vRule').textContent, bad: $('vRule').classList.contains('bad'), next: $('vNext').textContent, dis: $('vNext').disabled, off: [...document.querySelectorAll('#cards .vc.off')].map(b => b.dataset.t + ':' + b.querySelector('.dt').textContent) };
      D.goSc('ready'); const sc = D.screen; D.goSc('pick'); const pick = { rule: !$('vRule').hidden, off: document.querySelectorAll('#cards .vc.off').length }; D.goSc('veh'); return { veh, sc, pick, type: D.pType, opp: $('opN').textContent }; });
    let m = await menu();
    console.log(`ACCES menu d1 : « ${m.veh.rule} » suivant=« ${m.veh.next} »${m.veh.dis ? ' bloque' : ''} ecran_depart=${m.sc} grises_onglet=${m.veh.off.join(' ')} garage_sans_regle=${!m.pick.rule && !m.pick.off}`);
    if (m.veh.rule !== `Alaska : transmission intégrale obligatoire · ${r.awd.length} véhicules admis` || m.veh.bad || m.veh.dis || m.sc !== 'ready' || m.pick.rule || m.pick.off) fail(`accès : menu avec d1 : ${JSON.stringify(m)}`);
    // une carte grisée ne se choisit pas ; un onglet sans véhicule admis garde le véhicule choisi
    const clic = await p.evaluate(() => { const D = window.__derby, q = s => document.querySelector(s); q('#tabs [data-c="classic"]').click(); const g = q('#cards [data-t="g1"]'); const off = g.classList.contains('off'); g.click(); const a = D.pType; q('#tabs [data-c="util"]').click(); const b = D.pType, n = document.querySelectorAll('#cards .vc.off').length, nu = document.querySelectorAll('#cards .vc').length; q('#tabs [data-c="x4"]').click(); const c = D.pType; q('#tabs [data-c="classic"]').click(); q('#cards [data-t="d1"]').click(); return { off, a, b, n, nu, c, d: D.pType }; });
    console.log(`ACCES cartes : g1 grisee=${clic.off}, clic sans effet=${clic.a === 'd1'}, onglet Utilitaires (${clic.n} grisees) garde ${clic.b}, onglet 4x4 choisit ${clic.c}, retour ${clic.d}`);
    if (!clic.off || clic.a !== 'd1' || clic.b !== 'd1' || !clic.n || clic.n !== clic.nu || clic.c === 'd1' || clic.d !== 'd1') fail(`accès : cartes ${JSON.stringify(clic)}`);
    // salon simulé : un joueur en traction bloque le lancement ; une fois en 4x4, la partie part avec des bots admis
    const peers = ty => p.evaluate(ty => { const D = window.__derby, $ = id => document.getElementById(id); D.goSc('mp');
      window.__peers({ peers: [{ peer: 'A', sameTab: true, kind: 'viewer', presence: { mp: 1, n: 'Moi', ty: D.pType, ar: 9 } }, { peer: 'B', kind: 'viewer', presence: { mp: 1, n: 'Bob', ty, ar: 9, rd: 1 } }], left: [] });
      return { st: $('mpSt').textContent, go: $('mpGo').disabled, rows: [...document.querySelectorAll('#mpList .mpr')].map(r => r.textContent) }; }, ty);
    let lob = await peers('g1'); console.log(`ACCES salon g1 : « ${lob.st} » lancer_bloque=${lob.go} | ${lob.rows.join(' | ')}`);
    if (!lob.go || !/Bob : véhicule non admis en Alaska \(transmission intégrale obligatoire\)\./.test(lob.st) || !lob.rows.some(t => /non admis en Alaska/.test(t))) fail(`accès : salon avec g1 : ${JSON.stringify(lob)}`);
    await p.evaluate(() => document.getElementById('mpGo').click()); await p.frames(20);
    if (await p.evaluate(() => !!window.__derby.NET.game)) fail('accès : partie lancée malgré un véhicule refusé');
    lob = await peers('jp'); if (lob.go || /non admis/.test(lob.st)) fail(`accès : salon avec jp : ${JSON.stringify(lob)}`);
    await p.evaluate(() => document.getElementById('mpGo').click()); await p.waitForFunction("window.__derby.state==='count'||window.__derby.state==='play'", null, { timeout: 600000, polling: 100 });
    const ng = await p.evaluate(() => { const D = window.__derby; return { n: D.cars.length, t: D.cars.map(c => c.T.id), bots: D.NET.game.bt.map(b => b.t), bad: D.cars.filter(c => c.T.drive !== 'awd').length }; });
    console.log(`ACCES salon jp : lancer_bloque=${lob.go}, partie a ${ng.n} voitures (${ng.t.join(' ')}), bots ${ng.bots.join(' ')}, hors regle=${ng.bad}`);
    if (ng.bad || ng.n !== 2 + ng.bots.length) fail(`accès : grille du salon ${JSON.stringify(ng)}`);
    await p.done('acces d1');
    for (const [car, drv] of [['g1', 'Traction'], ['e3', 'Propulsion']]) {
      const p2 = await open({ car }); const nm = await p2.evaluate(c => window.__derby.TYPES[c].name, car);
      const m2 = await p2.evaluate(async () => { const D = window.__derby, $ = id => document.getElementById(id); D.goSc('ready'); const sc = D.screen, rule = $('vRule').textContent, bad = $('vRule').classList.contains('bad'), next = $('vNext').textContent, dis = $('vNext').disabled;
        window.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', bubbles: true })); const sc2 = D.screen; await D.startGame(); const st = D.state, sc3 = D.screen, hid = $('menu').hidden;
        document.querySelector('#tabs [data-c="x4"]').click(); const ty = D.pType; D.goSc('ready'); return { sc, rule, bad, next, dis, sc2, st, sc3, hid, ty, sc4: D.screen, on: document.querySelectorAll('#cards .vc.on').length }; });
      console.log(`ACCES ${car} enregistre : ecran=${m2.sc} « ${m2.rule} » suivant=« ${m2.next} »${m2.dis ? ' bloque' : ''} | Entree -> ${m2.sc2} | lancement refuse : etat=${m2.st} ecran=${m2.sc3} | onglet 4x4 -> ${m2.ty}, depart=${m2.sc4}`);
      if (m2.sc !== 'veh' || m2.rule !== `${nm} (${drv}) n'est pas admis en Alaska : choisis un véhicule à transmission intégrale.` || !m2.bad || m2.next !== 'Choisis un 4x4' || !m2.dis || m2.sc2 !== 'veh' || !['garage', 'attract'].includes(m2.st) || m2.sc3 !== 'veh' || m2.hid || m2.ty === car || m2.sc4 !== 'ready') fail(`accès : ${car} : ${JSON.stringify(m2)}`);
      await p2.done('acces ' + car);
    }
  }

  // ---------- autres arènes : chargement, même trajectoire qu'avant ----------
  if (essais.includes('autres')) for (const arn of (process.env.ARENES || '0,2,3,8').split(',').map(Number)) {   // 3 : le Dôme partage la carte de profondeur des traces
    const sums = [];
    for (const [nm, s] of [['page', srv], ['reference', ref]]) { if (!s) continue;
      const p = await open({ arn, car: 'jp', s });
      const iv = process.env.DIAG ? setInterval(async () => { try { console.log('  diag', nm, await p.evaluate(() => [window.__derby.state, window.__frames, window.__derby.count, window.__derby.cars.length])); } catch (e) {} }, 10000) : null;
      // Voiture seule, commandes écrites d'avance, 12 s : somme des positions, caps et vitesses de chaque image. Le départ est
      // lancé ici et suivi image par image (graine remise à chaque image) : la même page donne toujours les mêmes sommes.
      sums.push(await p.evaluate(async () => { const D = window.__derby, K = window.__key; window.__seed(99); D.startGame();
        const S = [0, 0, 0, 0, 0, 0, 0], TR = [], dn = {}, set = (key, on) => { if (!!dn[key] !== on) { dn[key] = on; K(key, on); } }; let c = null, i = 0, w = 0, dead = -1, settle = 0;
        await new Promise(res => { window.__hook = () => { window.__seed(7000 + w++); if (D.state !== 'play') { if (c && i > 0) { dead = i; window.__hook = null; res(); } return; } if (!c) { c = D.player; for (const o of D.cars) if (o !== c) o.hold = true;
            // Le décompte ne dure pas le même nombre d'images d'un lancement à l'autre : la voiture est reposée à un point fixe, à l'arrêt.
            window.__put(c, Math.round(c.x), Math.round(c.z), Math.round(c.h * 8) / 8, 0); c.rpm = 0; c.gear = 1; c.spin = 0; c.slipR = 0; settle = 90; }
          if (settle > 0) { settle--; window.__seed(99); return; } window.__seed(7000 + i);
          set('ArrowUp', i < 420 || i > 520); set('ArrowDown', i >= 440 && i < 500); set('ArrowLeft', i % 240 > 150); set('ArrowRight', i % 240 > 60 && i % 240 < 110); set('Space', i > 600 && i < 630);
          [c.x, c.y, c.z, c.h, c.vx, c.vz, c.hp].forEach((v, j) => { S[j] += v; }); if (i % 30 === 0) TR.push([c.x, c.y, c.z, c.hp].map(v => +v.toFixed(3)).join(' ')); if (dead < 0 && !(c.hp > 0)) dead = i; if (++i >= 720) { window.__hook = null; ['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Space'].forEach(a => set(a, false)); res(); } }; });
        return { S, TR, end: [c.x, c.y, c.z, c.h, c.vx, c.vz, c.hp], n: D.cars.length, ice: D.iceAt ? D.iceAt(c.x, c.z) : 0, dead, w, st: D.state, hp0: S[6] }; }));
      if (iv) clearInterval(iv);
      await p.done(`arène ${arn} (${nm})`);
    }
    const a = sums[0], bq = sums[1], d = bq ? Math.max(...a.S.map((v, j) => Math.abs(v - bq.S[j])), ...a.end.map((v, j) => Math.abs(v - bq.end[j]))) : NaN;
    console.log(`AUTRES arene=${arn} voitures=${a.n} fin=(${f2(a.end[0])} ; ${f2(a.end[2])}) cap=${f2(a.end[3])} pv=${f1(a.end[6])} (fin a l'image ${a.dead}) glace=${a.ice} sommes=${a.S.map(v => v.toFixed(6)).join(' ')}${bq ? ` | reference fin=(${f2(bq.end[0])} ; ${f2(bq.end[2])}) pv=${f1(bq.end[6])} image ${bq.dead} | ecart_max_avec_reference=${d.toExponential(2)}` : ' | pas de REF'}`);
    if (bq && !(d === 0) && process.env.DIAG) { const k = a.TR.findIndex((v, j) => v !== bq.TR[j]); console.log(`  premier écart vers l'image ${k * 30} : page ${a.TR[k]} | référence ${bq.TR[k]} ; avant : ${a.TR[k - 1]}`); }
    if (a.ice !== 0) fail(`arène ${arn} : glace ${a.ice} hors Alaska`); // Même page lancée deux fois : le Stade et le Dôme s'écartent déjà de quelques millimètres par image (état de départ non
    // rejouable au bit près). Le contrôle porte donc sur la fin : même image de fin à 3 près, même position à 0,5 m près.
    if (bq) { const de = Math.hypot(a.end[0] - bq.end[0], a.end[2] - bq.end[2]); if (de > .5 || Math.abs(a.dead - bq.dead) > 3 || Math.abs(a.end[6] - bq.end[6]) > 1) fail(`arène ${arn} : trajectoire différente de la référence (fin à ${f2(de)} m, image ${a.dead} contre ${bq.dead}, pv ${f1(a.end[6])} contre ${f1(bq.end[6])})`); }
  }

  // ---------- vues ----------
  // ---------- temps : coût d'image de l'Alaska contre deux arènes existantes, scène figée (rendu logiciel ici) ----------
  if (essais.includes('temps')) for (const arn of (process.env.ARENES || '9,0,8').split(',').map(Number)) {
    const p = await open({ arn, car: 'jp', opp: 11 }); await p.start(); await p.frames(30);
    const r = await p.evaluate(async () => { const D = window.__derby, c = D.player, out = {};
      const time = n => new Promise(res => { let i = -3, t0 = 0; const dts = []; window.__draw = true; window.__hook = () => { const t = performance.now(); if (i > 0) dts.push(t - t0); t0 = t; if (++i > n) { window.__hook = null; window.__draw = false; dts.sort((a, b) => a - b); const I = D.renderer.info.render; res({ med: dts[dts.length >> 1], max: dts[dts.length - 1], calls: I.calls, tris: I.triangles }); } }; });
      for (const o of D.cars) o.hold = true;
      // mêlée : les douze voitures groupées devant la caméra de poursuite ; conduite : le joueur seul sur la plaine
      let k = 0; window.__put(c, 0, -14, 0, 0); for (const o of D.cars) if (o !== c) { window.__put(o, -9 + 6 * (k % 4), -2 + 7 * (k / 4 | 0), Math.PI + .3 * (k % 3 - 1), 0); k++; }
      await new Promise(res => { let i = 0; window.__hook = () => { if (++i > 40) { window.__hook = null; res(); } }; }); out.melee = await time(24);
      // Alaska : coût de la neige sur les carrosseries, même mêlée figée, sans, à mi-couche, puis pleine (alternées).
      if (D.AK) { let v = 0; Object.defineProperty(D.SNU, 'value', { configurable: true, get: () => v, set() { } }); const A = { sans: [], mi: [], plein: [] };
        for (let i = 0; i < 3; i++) for (const [n, x] of [['sans', 0], ['mi', .5], ['plein', 1.1]]) { v = x; A[n].push((await time(8)).med); }
        out.neige = A; Object.defineProperty(D.SNU, 'value', { configurable: true, writable: true, value: 0 }); }
      k = 0; for (const o of D.cars) if (o !== c) { window.__put(o, -60 + 8 * k, 60, 0, 0); k++; }
      await new Promise(res => { let i = 0; window.__hook = () => { if (++i > 40) { window.__hook = null; res(); } }; }); out.conduite = await time(24);
      return out; });
    for (const ph of ['conduite', 'melee']) console.log(`TEMPS_IMAGE_MS web q=${q} arene=${arn} ${ph} mediane ${f1(r[ph].med)} max ${f1(r[ph].max)} (24 images, 960 x 540) appels ${r[ph].calls} triangles ${r[ph].tris}`);
    if (r.neige) console.log(`NEIGE_VOITURES_MS web q=${q} melee : ${Object.entries(r.neige).map(([n, a]) => `${n} ${a.map(f1).join('/')}`).join(' | ')}`);
    await p.done('temps arène ' + arn);
  }

  if (essais.includes('vues')) {
    const p = await open({ car: cars[0], opp: 11 }); await p.start(); await p.frames(240);
    if (process.env.NEIGE) await p.evaluate(v => { const W = window.__derby.AKW; W.t = 33.6 + 40 * v; W.said = 1; }, +process.env.NEIGE);
    if (process.env.APRES) await p.frames(+process.env.APRES);   // la partie continue : traces creusées dans la neige fraîche
    for (const v in CAMS) { if (process.env.VUES && !process.env.VUES.split(',').includes(v)) continue;
      await p.evaluate(c => { const D = window.__derby; D.DBG.cam = c; window.__draw = true; const cv = document.getElementById('gl'); window.__hid = []; for (const e of document.querySelectorAll('body *')) if (e !== cv && !e.contains(cv) && getComputedStyle(e).visibility !== 'hidden') { window.__hid.push(e); e.style.visibility = 'hidden'; } }, CAMS[v]);
      await p.frames(3); await p.screenshot({ path: `${prefix}_${v}.png`, timeout: 180000 });
      await p.evaluate(() => { window.__draw = false; window.__derby.DBG.cam = null; for (const e of window.__hid) e.style.visibility = ''; }); console.log('CAPTURE', v);
    }
    await p.evaluate(() => { window.__draw = true; }); await p.frames(3); await p.screenshot({ path: `${prefix}_jeu.png`, timeout: 180000 }); console.log('CAPTURE jeu');
    await p.done('vues');
  }
  console.log('ECHECS', fails.length); for (const e of fails) console.log('  ', e);
  await b.close(); srv.close(); if (ref) ref.close(); process.exit(fails.length ? 1 : 0);
})();
