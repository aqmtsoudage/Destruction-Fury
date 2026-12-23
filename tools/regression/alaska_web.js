// Alaska « Sous les aurores », jeu web : parité du plan, conduite sur neige et glace, partie d'IA, règle d'accès
// (transmission intégrale seulement) et non-régression des autres arènes. Pendant de mais_web.js.
// Classique, jour, temps dégagé, Math.random à graine, pas fixe de 1/60 s (horloge virtuelle) ; Low en profil téléphone (?mob=1).
// Usage (racine du projet ; Chromium et Playwright installés, three r128 local, python3 + numpy pour « grille ») :
//   THREE_JS=/chemin/three.min.js [DOCS=/autre/docs] [REF=/docs/de/référence] node tools/regression/alaska_web.js <qualité 0-3> <préfixe> <essais> [voitures]
// Essais (liste à virgules) :
//   grille    hauteur, neige meuble et glace de la page contre tools/alaska_plan.py aux mêmes points (écart < 1e-3)
//   conduite  par voiture (ji,mk,d1,dp par défaut) : accélération, freinage et virage sur neige puis sur glace, montée de la
//             trouée centrale, traversée et sortie du ravin, pont, garde-corps ; ni NaN, ni toit, ni sortie d'enceinte
//   partie    90 s simulées à 12 voitures menées par l'IA : aucune bloquée plus de 10 s, dégâts qui progressent
//   acces     200 grilles tirées, menus et salon multijoueur simulé : g1 (traction) et e3 (propulsion) refusés, d1 admise
//   autres    arènes 0, 2 et 8 : chargement sans erreur, même trajectoire qu'avec REF (git show HEAD:docs/index.html dans un
//             dossier dont les autres entrées pointent vers docs/) ; sans REF, les sommes sont seulement affichées
//   vues      captures <préfixe>_<vue>.png (ensemble, dessus, lac, pont, crete, depart)
// Sorties : une ligne par mesure (GRILLE, CONDUITE, PARTIE, ACCES, AUTRES, CAPTURE), ECHECS n puis le détail ; code de sortie 1 s'il y en a.
const { chromium } = require('playwright');
const fs = require('fs'), http = require('http'), path = require('path'), cp = require('child_process');
const [q, prefix, essais, cars] = [+process.argv[2], process.argv[3], (process.argv[4] || '').split(',').filter(Boolean), (process.argv[5] || 'ji,mk,d1,dp').split(',')];
const QP = [{mat:0,res:60,sh:1,rf:0,gr:0,cr:40,dc:40,pt:50,li:0,tx:0,lod:3},{mat:1,res:100,sh:3,rf:0,gr:0,cr:80,dc:70,pt:75,li:0,tx:1,lod:2},
  {mat:2,res:100,sh:5,rf:1,gr:70,cr:100,dc:100,pt:100,li:2,tx:2,lod:2},{mat:3,res:100,sh:5,rf:2,gr:100,cr:100,dc:100,pt:100,li:2,tx:3,lod:1}];
const PI = Math.PI, AX = 100, AZ = 78, AR = 34;
const CAMS = {ensemble:[0,70,112,0,0,-6],dessus:[0,190,.1,0,0,0],lac:[-30,5,26,-10,0,60],pont:[78,6,-22,91,1,6],crete:[0,11,-70,0,0,10],depart:[0,9,-34,0,0,8]};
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
    await ctx.addInitScript(([qs, car, arn, opp, room]) => {
      const set = (k, v) => localStorage.setItem('bf_' + k, JSON.stringify(v));
      set('qset', qs); set('arena', arn); set('mode', 'classic'); set('night', false); set('wx', 'clear'); set('cam', 0); set('opp', opp); set('type', car);
      let sd = 4242; window.__seed = v => { sd = v; };
      Math.random = () => { sd |= 0; sd = sd + 0x6D2B79F5 | 0; let t = Math.imul(sd ^ sd >>> 15, 1 | sd); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
      let vt = 0; window.__frames = 0;
      window.requestAnimationFrame = cb => setTimeout(() => { window.__frames++; vt += 1000 / 60; if (window.__hook) window.__hook(); cb(vt); }, 0);
      if (room) { window.__room = { pres: {}, onPeers(cb) { window.__peers = cb; }, presence(o) { Object.assign(this.pres, o); return Promise.resolve(); } }; window.claude = { use: async k => k === 'room' ? window.__room : null }; }
    }, [QP[q], car, arn, opp, room]);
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
      const sdf = (x, z) => { const qx = Math.abs(x) - (AX - AR), qz = Math.abs(z) - (AZ - AR); return Math.hypot(Math.max(qx, 0), Math.max(qz, 0)) + Math.min(Math.max(qx, qz), 0) - AR; };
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
        // virage : 12 m/s tenus, braquage à fond à gauche 6 s ; rayon moyen des 3 dernières secondes (vitesse / lacet)
        what = 'virage ' + s; window.__put(c, x0 + 24, z0, PI2(), 12); c.gear = 2; const rr = [], iv = [], vv = [];
        await run(360, i => { keys(sp() < 12, 0, 1, 0); if (i >= 180) { rr.push(sp() / Math.max(1e-3, Math.abs(c.w))); iv.push(surf()[1]); vv.push(sp()); } });
        out['virage_' + s] = { r: mean(rr), v: mean(vv), ice: mean(iv) };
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
      // pont : du sud au nord à 15 m/s tenus, dans l'axe
      what = 'pont'; window.__put(c, 91, -16, 0, 15); c.gear = 2; { let dev = 0, t = 0, ok = false, hp0 = c.hp, air = 0;
        await run(900, i => { let e = Math.atan2(91 - c.x, 30 - c.z) - c.h; e -= Math.round(e / (2 * PI)) * 2 * PI; keys(sp() < 15, 0, e > .03, e < -.03); if (c.z > -3 && c.z < 15) dev = Math.max(dev, Math.abs(c.x - 91)); if (c.y - D.hgt(c.x, c.z) > .3) air++; t = i; return ok = c.z > 26; });
        out.pont = { ok, t: t / 60, dev, dhp: hp0 - c.hp, air: air / 60 }; }
      // garde-corps : choc de flanc depuis l'ouest à 30 m/s, puis de face sur le bout sud à 20 m/s ; la voiture ne doit jamais se trouver à cheval sur une lisse
      const astride = () => [87.55, 94.45].some(x => Math.abs(c.x - x) < .45 && c.z > -1.5 && c.z < 13.5);
      what = 'garde-corps flanc'; window.__put(c, 74, 6, PI2(), 30); c.gear = 3; { let thr = false, xm = -1e9; await run(240, () => { keys(1, 0, 0, 0); thr = thr || astride(); if (c.z > -2.5 && c.z < 14.5) xm = Math.max(xm, c.x); }); out.rail_flanc = { thr, xm, x: c.x, z: c.z }; if (thr || xm > 87.55) bad.push(`${what} : lisse ouest traversée (x max ${xm.toFixed(2)})`); }
      await rest(); what = 'garde-corps bout'; window.__put(c, 87.55, -22, 0, 20); c.gear = 2; { let thr = false; await run(240, () => { keys(1, 0, 0, 0); thr = thr || astride(); }); out.rail_bout = { thr, x: c.x, z: c.z }; if (thr) bad.push(`${what} : voiture à cheval sur la lisse en (${c.x.toFixed(1)} ; ${c.z.toFixed(1)})`); }
      out.bad = bad; out.ice0 = D.iceAt(0, 0); return out;
      function PI2() { return Math.PI / 2; }
    }, [AX, AZ, AR]).catch(e => ({ bad: ['exception : ' + e.message.slice(0, 300)] }));
    if (r.acc_neige) {
      const N = 'neige', G = 'glace';
      console.log(`CONDUITE ${car} acceleration 4 s : neige ${f1(r.acc_neige.d4)} m (2 s ${f1(r.acc_neige.d2)} m) ${f1(r.acc_neige.v4)} m/s [glace ${f2(r.acc_neige.ice)} meuble ${f2(r.acc_neige.mud)}] | glace ${f1(r.acc_glace.d4)} m (2 s ${f1(r.acc_glace.d2)} m) ${f1(r.acc_glace.v4)} m/s [glace ${f2(r.acc_glace.ice)}]`);
      console.log(`CONDUITE ${car} freinage de 20 m/s : neige ${f1(r.frein_neige.d)} m en ${f2(r.frein_neige.t)} s | glace ${f1(r.frein_glace.d)} m en ${f2(r.frein_glace.t)} s [glace ${f2(r.frein_glace.ice)}] rapport ${f2(r.frein_glace.d / r.frein_neige.d)}`);
      console.log(`CONDUITE ${car} virage a fond : neige rayon ${f1(r.virage_neige.r)} m a ${f1(r.virage_neige.v)} m/s | glace rayon ${f1(r.virage_glace.r)} m a ${f1(r.virage_glace.v)} m/s [glace ${f2(r.virage_glace.ice)}] rapport ${f2(r.virage_glace.r / r.virage_neige.r)}`);
      console.log(`CONDUITE ${car} montee de la trouee centrale (${f2(r.montee.h)} m) : ${r.montee.ok ? 'crete atteinte' : 'ECHEC, z min ' + f1(r.montee.zmin)} en ${f1(r.montee.t)} s, vitesse mini ${f1(r.montee.vmin)} m/s, arrivee ${f1(r.montee.v)} m/s`);
      console.log(`CONDUITE ${car} ravin (${f2(r.ravin.depth)} m) : lance a 10 m/s ${r.ravin.ok ? 'traverse' : 'ECHEC'} en ${f1(r.ravin.t)} s, mini ${f1(r.ravin.vmin)} m/s, en l'air ${f2(r.ravin.air)} s | depuis le fond a l'arret [glace ${f2(r.ravin0.ice)}] ${r.ravin0.ok ? 'sorti' : 'ECHEC'} en ${f1(r.ravin0.t)} s`);
      console.log(`CONDUITE ${car} pont : ${r.pont.ok ? 'passe' : 'ECHEC'} en ${f1(r.pont.t)} s, ecart a l'axe ${f2(r.pont.dev)} m, pv perdus ${f1(r.pont.dhp)}, en l'air ${f2(r.pont.air)} s | garde-corps : flanc a 30 m/s x max ${f2(r.rail_flanc.xm)} (lisse 87.33), bout a 20 m/s arret en (${f1(r.rail_bout.x)} ; ${f1(r.rail_bout.z)})`);
      if (!(r.acc_neige.ice < .05)) fail(`${car} : la piste « neige » porte de la glace (${r.acc_neige.ice})`); if (!(r.frein_glace.ice > .6)) fail(`${car} : la piste « glace » n'en porte pas assez (${r.frein_glace.ice})`);
      if (!(r.acc_neige.d4 > 15)) fail(`${car} : accélération sur neige, ${r.acc_neige.d4} m en 4 s`); if (!(r.acc_glace.d4 < r.acc_neige.d4)) fail(`${car} : pas moins de motricité sur glace`);
      if (!(r.frein_glace.d > r.frein_neige.d * 1.15)) fail(`${car} : freinage sur glace pas plus long (${r.frein_glace.d} contre ${r.frein_neige.d})`);
      if (!(r.virage_glace.r > r.virage_neige.r * 1.1)) fail(`${car} : virage sur glace pas plus large (${r.virage_glace.r} contre ${r.virage_neige.r})`);
      if (!r.montee.ok) fail(`${car} : trouée centrale non gravie (z min ${r.montee.zmin})`); if (!r.ravin.ok) fail(`${car} : ravin non traversé lancé`); if (!r.ravin0.ok) fail(`${car} : ravin, pas de sortie depuis le fond`);
      if (!r.pont.ok) fail(`${car} : pont non passé`); if (!(r.pont.dev < 2)) fail(`${car} : pont, écart à l'axe ${r.pont.dev} m`); if (r.ice0 !== 0 && !(r.ice0 >= 0)) fail(`${car} : glace au centre ${r.ice0}`);
    }
    for (const m of r.bad) fail(`${car} : ${m}`);
    await p.done('conduite ' + car);
  }

  // ---------- partie : 12 voitures, toutes menées par l'IA, 90 s ----------
  if (essais.includes('partie')) {
    const p = await open({ car: cars[0], opp: 11 }); await p.start();
    const r = await p.evaluate(async ([AX, AZ, AR]) => {
      const D = window.__derby, cs = D.cars, P = D.player, src = cs.find(c => c.ai); P.ai = Object.assign({}, src.ai);
      const sdf = (x, z) => { const qx = Math.abs(x) - (AX - AR), qz = Math.abs(z) - (AZ - AR); return Math.hypot(Math.max(qx, 0), Math.max(qz, 0)) + Math.min(Math.max(qx, qz), 0) - AR; };
      const anc = cs.map(c => [c.x, c.z, 0]), stuck = [], bad = [], roof = cs.map(() => 0), hp0 = cs.reduce((a, c) => a + c.hp, 0), steps = [], zone = { lac: 0, plaine: 0, foret: 0, boucle: 0 }; let f = 0, hm = 0, vm = 0;
      const tid = c => c.T && c.T.id || '?';
      await new Promise(res => { window.__hook = () => { cs.forEach((c, i) => {
        if (![c.x, c.y, c.z, c.h, c.vx, c.vz].every(Number.isFinite)) { if (!bad.some(b => b.startsWith('NaN ' + i))) bad.push(`NaN ${i} (${tid(c)}) à ${(f / 60).toFixed(1)} s`); return; }
        if (!c.alive) return; const h = c.y - D.hgt(c.x, c.z), v = Math.hypot(c.vx, c.vz); hm = Math.max(hm, h); vm = Math.max(vm, v);
        if (sdf(c.x, c.z) > .5 && !bad.some(b => b.startsWith('hors ' + i))) bad.push(`hors ${i} (${tid(c)}) en (${c.x.toFixed(1)} ; ${c.z.toFixed(1)}) à ${(f / 60).toFixed(1)} s`);
        roof[i] = Math.cos(c.rl) * Math.cos(c.pit) < .35 ? roof[i] + 1 : 0; if (roof[i] === 300) bad.push(`toit ${i} (${tid(c)}) 5 s en (${c.x.toFixed(0)} ; ${c.z.toFixed(0)})`);
        // bloquée : vivante, et restée plus de 10 s à moins de 1,5 m du même point
        if (Math.hypot(c.x - anc[i][0], c.z - anc[i][1]) > 1.5) anc[i] = [c.x, c.z, f]; else if (f - anc[i][2] === 600) stuck.push(`${tid(c)} en (${c.x.toFixed(1)} ; ${c.z.toFixed(1)}) de ${(anc[i][2] / 60).toFixed(0)} à ${(f / 60).toFixed(0)} s, glace ${D.iceAt(c.x, c.z).toFixed(2)}, pv ${c.hp.toFixed(0)}`);
        if (f % 30 === 0) zone[D.iceAt(c.x, c.z) > .5 ? 'lac' : c.z < -14 ? 'foret' : sdf(c.x, c.z) > -15 ? 'boucle' : 'plaine']++; });
        if (++f % 1800 === 0) steps.push([cs.filter(c => c.alive).length, hp0 - cs.reduce((a, c) => a + Math.max(0, c.hp), 0)]);
        if (f >= 5400) { window.__hook = null; res(); } }; });
      P.ai = null; return { n: cs.length, types: cs.map(tid), drives: cs.map(c => c.T.drive), stuck, bad, steps, hm, vm, zone };
    }, [AX, AZ, AR]);
    console.log(`PARTIE voitures=${r.n} (${r.types.join(' ')}) vivantes a 30/60/90 s=${r.steps.map(s => s[0]).join('/')} pv_perdus=${r.steps.map(s => s[1].toFixed(0)).join('/')} bloquees_10s=${r.stuck.length} hauteur_max=${f2(r.hm)} vmax=${f1(r.vm)} m/s presence=${JSON.stringify(r.zone)}`);
    for (const s of r.stuck) fail(`partie : bloquée ${s}`); for (const m of r.bad) fail(`partie : ${m}`);
    if (r.n !== 12) fail(`partie : ${r.n} voitures au lieu de 12`); if (r.drives.some(d => d !== 'awd')) fail(`partie : grille avec ${r.drives.join(',')}`);
    if (!(r.steps[0][1] > 0 && r.steps[1][1] > r.steps[0][1] && r.steps[2][1] > r.steps[1][1])) fail(`partie : les dégâts ne progressent pas (${r.steps.map(s => s[1].toFixed(0))})`);
    await p.done('partie');
  }

  // ---------- accès : tirages, menus, salon ----------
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
    const clic = await p.evaluate(() => { const D = window.__derby, q = s => document.querySelector(s); q('#tabs [data-c="classic"]').click(); const g = q('#cards [data-t="g1"]'); const off = g.classList.contains('off'); g.click(); const a = D.pType; q('#tabs [data-c="util"]').click(); const b = D.pType, n = document.querySelectorAll('#cards .vc.off').length; q('#tabs [data-c="x4"]').click(); const c = D.pType; q('#tabs [data-c="classic"]').click(); q('#cards [data-t="d1"]').click(); return { off, a, b, n, c, d: D.pType }; });
    console.log(`ACCES cartes : g1 grisee=${clic.off}, clic sans effet=${clic.a === 'd1'}, onglet Utilitaires (${clic.n} grisees) garde ${clic.b}, onglet 4x4 choisit ${clic.c}, retour ${clic.d}`);
    if (!clic.off || clic.a !== 'd1' || clic.b !== 'd1' || clic.n !== 3 || clic.c === 'd1' || clic.d !== 'd1') fail(`accès : cartes ${JSON.stringify(clic)}`);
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
  if (essais.includes('autres')) for (const arn of [0, 2, 8]) {
    const sums = [];
    for (const [nm, s] of [['page', srv], ['reference', ref]]) { if (!s) continue;
      const p = await open({ arn, car: 'jp', s });
      // Voiture seule, commandes écrites d'avance, 12 s : somme des positions, caps et vitesses de chaque image. Le départ est
      // lancé ici et suivi image par image (graine remise à chaque image) : la même page donne toujours les mêmes sommes.
      sums.push(await p.evaluate(async () => { const D = window.__derby, K = window.__key; window.__seed(99); D.startGame();
        const S = [0, 0, 0, 0, 0, 0, 0], dn = {}, set = (key, on) => { if (!!dn[key] !== on) { dn[key] = on; K(key, on); } }; let c = null, i = 0, w = 0, dead = -1;
        await new Promise(res => { window.__hook = () => { window.__seed(7000 + w++); if (D.state !== 'play') return; if (!c) { c = D.player; for (const o of D.cars) if (o !== c) o.hold = true; }
          set('ArrowUp', i < 420 || i > 520); set('ArrowDown', i >= 440 && i < 500); set('ArrowLeft', i % 240 > 150); set('ArrowRight', i % 240 > 60 && i % 240 < 110); set('Space', i > 600 && i < 630);
          [c.x, c.y, c.z, c.h, c.vx, c.vz, c.hp].forEach((v, j) => { S[j] += v; }); if (dead < 0 && !(c.hp > 0)) dead = i; if (++i >= 720) { window.__hook = null; ['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Space'].forEach(a => set(a, false)); res(); } }; });
        return { S, end: [c.x, c.y, c.z, c.h, c.vx, c.vz, c.hp], n: D.cars.length, ice: D.iceAt ? D.iceAt(c.x, c.z) : 0, dead, w, st: D.state, hp0: S[6] }; }));
      await p.done(`arène ${arn} (${nm})`);
    }
    const a = sums[0], bq = sums[1], d = bq ? Math.max(...a.S.map((v, j) => Math.abs(v - bq.S[j])), ...a.end.map((v, j) => Math.abs(v - bq.end[j]))) : NaN;
    console.log(`AUTRES arene=${arn} voitures=${a.n} fin=(${f2(a.end[0])} ; ${f2(a.end[2])}) cap=${f2(a.end[3])} pv=${f1(a.end[6])} (a zero a l'image ${a.dead}, depart ${a.w - 720} images) glace=${a.ice} sommes=${a.S.map(v => v.toFixed(6)).join(' ')}${bq ? ` | reference fin=(${f2(bq.end[0])} ; ${f2(bq.end[2])}) pv=${f1(bq.end[6])} | ecart_max_avec_reference=${d.toExponential(2)}` : ' | pas de REF'}`);
    if (a.ice !== 0) fail(`arène ${arn} : glace ${a.ice} hors Alaska`); if (bq && !(d === 0)) fail(`arène ${arn} : trajectoire différente de la référence (écart ${d})`);
  }

  // ---------- vues ----------
  if (essais.includes('vues')) {
    const p = await open({ car: cars[0], opp: 11 }); await p.start(); await p.frames(240);
    for (const v in CAMS) {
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
