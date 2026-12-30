// IA (web) : la place que prennent les adversaires, dans la vraie page et sans dessin. Mêmes contrôles que ia.gd.
// node tools/regression/ia_web.js [arene=0,5] [lim=14 : secondes de matchs par arène] [mode=classic] [diff=medium] [n=8 : voitures] [graine=1] [feu=34 : secondes que brûle une épave, avant de se figer]
//   [joueur=1] [out=/tmp/ia_web.json] [docs=/chemin/docs] [three=/chemin/three.min.js] [browser=/chemin/chrome]
// Carte et circuits : la carte donne la vraie distance au mur, à l'îlot, au gouffre ou à l'obstacle ; chaque circuit est fermé, ses points sont
// réguliers et passent à 2,5 m au moins de tout.
// Matchs entre IA : chocs au centre / au milieu / à l'extérieur (trois zones de même surface), durée, vitesse, dégâts pris contre les murs, voitures
// éliminées pour 60 s sans choc. Les combats ne doivent plus se tenir au centre : en moyenne sur les arènes jouées, part des chocs au centre moins part à
// l'extérieur sous 20 points (55 à City et au Champ de maïs, dont la place et la cuvette sont au milieu). Ancienne IA : + 48 ; actuelle : - 6.
// joueur=1 : la voiture 0 est celle du joueur, conduite comme les autres un match sur deux, laissée à l'arrêt l'autre fois ; sa place moyenne et ses chocs
// par minute, à comparer avant et après un réglage : un banc entre IA ne voit pas si le jeu devient plus dur (8 voitures : 4,5 sans favoritisme).
// out : circuits de chaque arène, à donner à ia.gd (web=…). Quatre arènes à la fois, une minute et demie pour les dix. Code de sortie 1 au premier écart.
const fs = require('fs'), path = require('path'), http = require('http');
const { chromium } = require('playwright');
const A = Object.fromEntries(process.argv.slice(2).map(a => { const i = a.indexOf('='); return [a.slice(0, i), a.slice(i + 1)]; }));
const DOCS = A.docs || path.join(__dirname, '..', '..', 'docs'), LIST = (A.arene || '0,1,2,3,5,6,7,8,9,10,11,12').split(',').map(Number);
const MIME = { html: 'text/html', json: 'application/json', jpg: 'image/jpeg', png: 'image/png', webp: 'image/webp', js: 'text/javascript' };
const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]).replace(/^\/$/, '/index.html'); fs.readFile(path.join(DOCS, u), (e, b) => {
  if (e) { r.writeHead(404); r.end(); return }
  if (u === '/index.html') b = Buffer.from(b.toString().replace('newMatch(true);requestAnimationFrame(loop);', 'renderer.render=()=>{};renderer.compile=()=>{};window.__ev=s=>eval(s);').replace("if(c.isP){if(state==='play'", "if(c.isP&&!c.auto){if(state==='play'"));
  r.writeHead(200, { 'Content-Type': MIME[u.split('.').pop()] || 'application/octet-stream' }); r.end(b) }) });

// Exécutés dans la page, avec accès aux variables du jeu.
function carte() {
  const ko = [], real = (x, z) => { let d = -(A11 ? Math.max(sdf(x, z), -boRs(x, z)) : adf(x, z)); for (const [a, b, r] of OBST) d = Math.min(d, Math.hypot(x - a, z - b) - r); return d };
  let worst = 0; for (let i = 0; i < 4000; i++) { const x = (i * .6180339887 % 1 * 2 - 1) * AX, z = (i * .7548776662 % 1 * 2 - 1) * AZ, d = real(x, z); if (d > .3 && d < 6) worst = Math.max(worst, Math.abs(clr(x, z) - d)) }
  if (worst > .6) ko.push(`carte : ${worst.toFixed(2)} m d'écart avec la vraie distance`);
  RNG.forEach((R, k) => R.forEach((p, i) => { const q = R[(i + 1) % R.length], l = Math.hypot(q[0] - p[0], q[1] - p[1]), d = real(p[0], p[1]);
    if (d < 2.5) ko.push(`circuit ${k} : point ${i} à ${d.toFixed(1)} m d'un mur ou d'un obstacle`);
    if (l < RDS * .7 || l > RDS * 1.2 || !(p[2] > 5)) ko.push(`circuit ${k} : point ${i}, pas de ${l.toFixed(1)} m, vitesse ${p[2]}`) }));
  return [ko, RNG];
}
async function matchs([lim, NC, diff, graine, joueur, feu]) {
  await vehNeed(Object.keys(TYPES)); if (DIFFS[diff]) DIFF = diff; nOpp = NC - 1; stamp = () => {}; render = () => {};
  /* rien à dessiner : ni lots de pièces, ni textures */
  if (typeof Lot !== 'undefined') { Lot.prototype.now = function () { return this }; Lot.prototype.make = function* () {} } Car.prototype.supBuild = function () {};
  const M = { m: 0, dur: 0, n: 0, v: 0, stop: 0, pos: [0, 0, 0], hit: [0, 0, 0], wall: 0, car: 0, dq: 0, fin: 0, fell: 0, sunk: 0, pou: 0, us: 0, calls: 0, nan: 0, j: [0, 1].map(() => ({ m: 0, rank: 0, hits: 0, life: 0 })), o: { hits: 0, life: 0 } };
  /* trois zones de même surface autour du centre */
  const rr = []; for (let x = -AX; x < AX; x += 2) for (let z = -AZ; z < AZ; z += 2) if (adf(x + 1, z + 1) < -1.5) rr.push(((x + 1) / AX) ** 2 + ((z + 1) / AZ) ** 2);
  rr.sort((a, b) => a - b); const r1 = rr[Math.floor(rr.length / 3)], r2 = rr[Math.floor(rr.length * 2 / 3)], zone = c => { const r = (c.x / AX) ** 2 + (c.z / AZ) ** 2; return r < r1 ? 0 : r < r2 ? 1 : 2 };
  const hurt = Car.prototype.hurt, think = Car.prototype.think;
  Car.prototype.hurt = function (...a) { const h = this.hp; hurt.apply(this, a); M[a[6] ? 'wall' : 'car'] += h - this.hp };
  Car.prototype.think = function (dt) { const t = performance.now(); think.call(this, dt); M.us += (performance.now() - t) * 1000; M.calls++ };
  let s = 0; Math.random = () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296 };
  const t0 = performance.now(); LOTK.on = false; // sans dessin, la version légère d'une épave ne se calcule pas et son sommeil l'attendrait
  for (; performance.now() - t0 < lim * 1000; M.m++) {
    s = graine * 7919 + M.m * 104729; const ids = shuffle(admIds().filter(vehOk)); nextPool = Array.from({ length: NC }, (_, i) => ids[i % ids.length]);
    if (joueur) pType = nextPool[0];
    state = 'menu'; newMatch(false); const p = joueur ? cars[0] : null, J = M.j[M.m % 2]; for (const c of cars) { c.isP = c === p; c.auto = M.m % 2 === 0; c.hold = false } state = 'attract';
    const last = new Map(cars.map(c => [c, [simT, simT]])); let left = cars.length, rank = 1;
    for (let i = 0; i < 120 * 240 && left > 1; i++) {
      if (A9 && i % 12 === 0) akWx(i ? H * 12 : 3.6); // Alaska : la neige qui tombe fait perdre de l'adhérence (3,6 s de compte à rebours)
      phys(H); state = 'attract'; left = 0;
      for (const c of cars) {
        const l = last.get(c); if (!c.alive) { // épave : feu puis sommeil, comme en jeu (emit et doze, que l'image appelle) ; elle devient alors un obstacle fixe
          if (i % 12 === 0 && !c.sunk && !c.sk) { if (!c.cold && simT - c.deadT > Math.max(9, feu + 3)) c.cool(); if (c.cold) { const f = c.fin; c.chDirty = false; if (c.nq) c.nq.clear(); if (c.flk) c.flk.length = 0; /* travail de l'image, qui n'a pas lieu ici */ c.doze(H * 12); if (c.fin && !f) M.fin++ } }
          if (l) { M.fell += c.fell ? 1 : 0; M.sunk += c.sunk ? 1 : 0; if (c.fell || c.sunk) M.pou += c.lastBy && c.lastBy !== c && simT - c.lastByT < (c.sunk ? 9 : 5) ? 1 : 0; last.delete(c) } continue }
        if (simT - c.lastHitT > 60) { c.die(true); M.dq++; continue } left++;
        if (c.lastHitT !== l[0]) { if (c.lastHitT - l[1] > .5) { M.hit[zone(c)]++; (c === p ? J : M.o).hits++ } l[0] = l[1] = c.lastHitT }
        (c === p ? J : M.o).life += H;
        if (i % 12) continue; const v = Math.hypot(c.vx, c.vz); if (!Number.isFinite(c.x + c.z + v)) M.nan++;
        M.n++; M.v += v; M.stop += v < 2 ? 1 : 0; M.pos[zone(c)]++;
      }
      if (p && p.alive) rank = left;
    }
    if (p) { J.m++; J.rank += p.alive ? 1 : rank }
    M.dur += simT;
  }
  return M;
}

(async () => {
  await new Promise(r => srv.listen(0, r)); let bad = 0, gap = 0; const out = {}, L = LIST.slice();
  const br = await chromium.launch({ executablePath: A.browser || undefined, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  await Promise.all([0, 1, 2, 3].map(async () => { while (L.length) {
    const a = L.shift(), cx = await br.newContext({ viewport: { width: 320, height: 200 } }), pg = await cx.newPage(), ko = [];
    pg.on('pageerror', e => ko.length < 5 && ko.push('erreur de page : ' + e.message));
    await pg.route(/^(?!http:\/\/127).*/, r => r.abort());
    if (A.three) await pg.route('**/three.min.js', r => r.fulfill({ path: A.three, contentType: 'text/javascript' }));
    await pg.addInitScript(([a, m]) => { const L = (k, v) => localStorage.setItem('bf_' + k, JSON.stringify(v)); L('qset', { mat: 0, res: 40, sh: 0, rf: 0, gr: 0, cr: 0, dc: 0, pt: 20, li: 0, tx: 0, lod: 3 }); L('arena', a); L('wx', 'clear'); L('mode', m) }, [a, A.mode || 'classic']);
    await pg.goto('http://127.0.0.1:' + srv.address().port + '/?mob=1', { timeout: 90000 });
    await pg.waitForFunction(() => window.__ev, null, { timeout: 90000 });
    const ev = (fn, arg) => pg.evaluate(([f, a]) => window.__ev('(' + f + ')')(a), [fn.toString(), arg]);
    const [k, rings] = await ev(carte); ko.push(...k); out[a] = rings;
    const M = await ev(matchs, [+(A.lim || 14), +(A.n || 8), A.diff || 'medium', +(A.graine || 1), +(A.joueur || 0), +(A.feu || 34)]), pc = v => { const t = v[0] + v[1] + v[2] || 1; return v.map(x => Math.round(x / t * 100)) }, h = pc(M.hit);
    if (M.nan) ko.push(`${M.nan} positions impossibles`);
    if (!M.m) ko.push('aucun match joué'); gap += (h[0] - h[2]) / LIST.length;
    console.log(`arène ${String(a).padStart(2)} : ${M.m} matchs de ${(M.dur / M.m).toFixed(0)} s · présence ${pc(M.pos).join('/')} · chocs ${h.join('/')} · ${(M.v / M.n * 3.6).toFixed(0)} km/h, arrêt ${Math.round(M.stop / M.n * 100)} % · murs ${Math.round(M.wall / (M.wall + M.car) * 100)} % des dégâts · ${(M.fin / M.m).toFixed(1)} épave(s) figée(s), 60 s sans choc ${(M.dq / M.m).toFixed(2)} et chutes ${(M.fell / M.m).toFixed(2)}${M.sunk ? `, sous la glace ${(M.sunk / M.m).toFixed(2)} (${(M.pou / M.m).toFixed(2)} des deux, poussées par un autre)` : ''} par match · ${(M.us / M.calls).toFixed(1)} µs par calcul`);
    if (A.joueur) { const mn = q => (q.hits / q.life * 60).toFixed(1); console.log(`           joueur : ${['conduit', 'à l\'arrêt'].map((n, i) => { const q = M.j[i]; return `${n}, place ${(q.rank / q.m).toFixed(1)} sur ${q.m} matchs, ${mn(q)} chocs par minute` }).join(' ; ')} ; les autres ${mn(M.o)}`) }
    for (const l of ko.slice(0, 6)) console.log('ECART arène', a, ':', l); bad += ko.length; await cx.close();
  } }));
  if (A.out) fs.writeFileSync(A.out, JSON.stringify(out));
  const most = LIST.reduce((s, a) => s + (a === 7 || a === 8 ? 55 : 20), 0) / LIST.length; if (!(gap < most)) { bad++; console.log('ECART : trop de chocs au centre') }
  console.log(`IA WEB ${bad ? 'ECHEC' : 'OK'} ${A.mode || 'classic'} ${A.diff || 'medium'} : ${LIST.length} arènes, chocs au centre moins à l'extérieur ${gap.toFixed(0)} points (moins de ${most.toFixed(0)} attendus), ${bad} écart(s)`);
  await br.close(); srv.close(); process.exit(bad ? 1 : 0);
})().catch(e => { console.log('ECHEC', e.message); process.exit(1) });
