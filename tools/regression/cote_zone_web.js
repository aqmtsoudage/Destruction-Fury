// Pacific Fury, jeu web : zone militaire (zmStep, CT.ZM de tools/cote_plan.py), contrôles sans image.
// Pas de physique appelé à la main (1/60 s), rendu coupé, Math.random à graine : mêmes cas que cote_zone.gd (Godot).
// Usage : THREE_JS=/chemin/three.min.js [DOCS=/autre/docs] [GRAINE=1] node tools/regression/cote_zone_web.js <regles|retour|pied|parties> [parties ou lot] [classic|fury|nawak]
//   regles  : sortie à 5,9 s, impact à 6,0 s, deux véhicules, IA, véhicule distant, bouclier, épave, agresseur, barrières
//   retour  : 64 IA poussées dans la zone en ressortent à temps ; pied : 105 IA au pied du ravin en repartent (lots 0 à 2)
//   parties : parties d'IA seules : entrées dans la zone sans choc récent, blocages, sorties de carte
const { chromium } = require('playwright');
const fs = require('fs'), http = require('http'), path = require('path');
const [what, nG, mode] = [process.argv[2] || 'regles', +(process.argv[3] || 0), process.argv[4] || 'classic'];
const root = process.env.DOCS || path.join(__dirname, '..', '..', 'docs');
const srv = http.createServer((rq, rs) => {
  const f = path.join(root, decodeURIComponent(rq.url.split('?')[0]).replace(/^\/$/, '/index.html'));
  if (!f.startsWith(root) || !fs.existsSync(f)) { rs.writeHead(404); return rs.end(); }
  rs.writeHead(200, { 'Content-Type': { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json' }[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(rs);
});
(async () => {
  await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const ctx = await b.newContext({ viewport: { width: 320, height: 180 } });
  await ctx.addInitScript(([mode, seed]) => {
    const set = (k, v) => localStorage.setItem('bf_' + k, JSON.stringify(v));
    set('qset', { mat: 0, res: 60, sh: 1, rf: 0, gr: 0, cr: 40, dc: 40, pt: 50, li: 0, tx: 0, lod: 3 }); set('arena', 10); set('mode', mode); set('night', false); set('cam', 0); set('opp', 7); set('type', 'ji');
    let s = seed; Math.random = () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
    window.__stop = false; const r0 = window.requestAnimationFrame.bind(window); window.requestAnimationFrame = cb => r0(t => { if (!window.__stop) cb(t); });
  }, [mode, 4242 + +(process.env.GRAINE || 0) * 977]);
  const p = await ctx.newPage(), errs = [];
  p.on('pageerror', e => errs.push(e.message));
  p.on('console', m => { if (m.type() === 'error' && !/fonts|ERR_FAILED/.test(m.text())) errs.push(m.text().slice(0, 300)); });
  await p.route('**/*', r => {
    const u = r.request().url();
    if (u.includes('three.min.js')) return r.fulfill({ body: fs.readFileSync(process.env.THREE_JS || '/tmp/furycheck/three.min.js'), contentType: 'application/javascript' });
    if (!u.startsWith('http://127.0.0.1')) return r.abort(); r.continue();
  });
  await p.goto(`http://127.0.0.1:${srv.address().port}/index.html?mob=1`);
  await p.waitForFunction("document.getElementById('ld').hidden && !document.getElementById('go').disabled", null, { timeout: 300000, polling: 200 });
  await p.evaluate(() => { const R = window.__derby.renderer; R.render = () => {}; window.__derby.startGame(); });
  await p.waitForFunction("window.__derby.state==='count'||window.__derby.state==='play'", null, { timeout: 300000, polling: 50 });
  const r = await p.evaluate(async ([what, nG]) => {
    window.__stop = true; await new Promise(r => setTimeout(r, 100));
    const D = window.__derby; 
    const H = 1 / 60, out = [], ok = (n, v, d) => out.push(`${v ? 'ok   ' : 'ECHEC'} ${n}${d === undefined ? '' : ' : ' + d}`);
    const put = (c, x, z, h, v = 0) => { c.x = x; c.z = z; c.h = h; c.y = -9; for (const a of [-2.8, 0, 2.8]) for (const b of [-1, 1]) c.y = Math.max(c.y, D.hgt(x + Math.sin(h) * a + Math.cos(h) * b, z + Math.cos(h) * a - Math.sin(h) * b)); c.gP = c.y;   /* posé au-dessus de la pente */ c.vx = Math.sin(h) * v; c.vz = Math.cos(h) * v; c.vy = c.w = c.pq = c.rw = c.pit = c.rl = 0; c.flip = 0; };
    const begin = at => { D.newMatch(at); D.state = 'play'; for (const c of D.cars) c.hold = false; };
      const park = () => { begin(false); D.cars.forEach((c, i) => { put(c, -60 + 8 * i, -6, 0); c.hold = true; }); };
      // avance n pas : les véhicules posés (S) restent où ils sont, sans dégât de contact
      const run = (n, S = []) => { for (let i = 0; i < n; i++) { for (const [c, x, z] of S) if (c.alive) { if (Math.hypot(c.x - x, c.z - z) > 1) put(c, x, z, 0); c.x = x; c.z = z; c.vx = c.vz = 0; } for (const c of D.cars) c.lastHitT = Math.max(c.lastHitT, D.simT - 20); D.phys(H); } };
    if (what === 'regles') {
      const P = () => D.player, zm = () => document.getElementById('zm');
      park(); let a = P(); put(a, 170, 20, 0); a.hold = true; run(61, [[a, 170, 20]]);
      ok('message affiché', !zm().hidden && /ZONE MILITAIRE/.test(zm().textContent), zm().textContent); ok('décompte après 1 s', zm().lastChild.textContent === '5', zm().lastChild.textContent);
      run(207, [[a, 170, 20]]); ok('aucun missile à 4,47 s', D.ZN.ms.length === 0, a.mzt.toFixed(2)); run(4, [[a, 170, 20]]); ok('missile parti à 4,5 s', D.ZN.ms.length === 1, a.mzt.toFixed(2));
      run(82, [[a, 170, 20]]); ok('en vie à 5,9 s', a.alive, a.mzt.toFixed(2)); put(a, 140, 20, 0); run(1, [[a, 140, 20]]); ok('sortie à 5,9 s : compte à zéro', !a.mzt && zm().hidden);
      const hp = a.hp, m = D.ZN.ms[0]; run(60, [[a, 140, 20]]); ok('sortie à 5,9 s : en vie', a.alive && a.hp === hp, `pv ${hp} -> ${a.hp}`); ok('le missile tombe derrière la ligne', D.ZN.ms.length === 0 && m.x > 155, m.x.toFixed(1));
      put(a, 170, 20, 0); run(359, [[a, 170, 20]]); ok('retour : compte repris de zéro, en vie à 5,98 s', a.alive, a.mzt.toFixed(3)); run(1, [[a, 170, 20]]); ok('éliminé à 6,0 s', !a.alive && a.hp === 0);
      park(); const [, i1, i2, i3, i4] = D.cars; run(60, [[i1, 165, -10]]); run(299, [[i1, 165, -10], [i2, 185, 40]]); ok('deux véhicules : aucun avant son heure', i1.alive && i2.alive); run(1, [[i1, 165, -10], [i2, 185, 40]]); ok('deux véhicules : le premier seul', !i1.alive && i2.alive);
      run(60, [[i2, 185, 40]]); ok('deux véhicules : puis le second (IA)', !i2.alive);
      i3.shT = 99; i4.hp = 100; run(359, [[i3, 170, 0], [i4, 172.6, 0]]); ok('bouclier : en vie avant', i3.alive); D.cars[5].hold = true; i4.mzt = 0; run(1, [[i3, 170, 0], [i4, 172.6, 0]]); ok('bouclier : éliminé quand même', !i3.alive); ok('le voisin prend une explosion normale', i4.alive ? i4.hp < 100 : true, `pv ${i4.hp.toFixed(0)}`);
      park(); const w = D.cars[1]; put(w, 170, 0, 0); w.hp = 0; w.die(); const n0 = D.ZN.ms.length; run(420); ok('une épave ne déclenche rien', D.ZN.ms.length === n0 && !w.mzt);
      const d = D.cars[2]; d.remote = true; run(380, [[d, 170, 30]]); ok('en ligne : un véhicule distant n\'est pas jugé ici', d.alive && D.ZN.ms.length === 1); d.alive = true; d.die(); run(2); ok('en ligne : éliminé par sa machine, le missile frappe', !d.alive && d.mzk === 1 && D.ZN.ms.length === 0);
      park(); const v = D.cars[3]; v.lastBy = P(); v.lastByT = D.simT; const k0 = P().kills; run(360, [[v, 170, 30]]); ok('poussé dedans : compte pour l\'agresseur', P().kills === k0 + 1, `${k0} -> ${P().kills}`);
      // barrières
      park(); a = P(); a.hold = false; put(a, 140, 16.25, Math.PI / 2, 12); const h0 = a.hp; run(70); const br = D.ZN.b.filter(q => q[0]).length; ok('choc net : tronçon arraché', br >= 1 && br <= 3, `${br} tronçons, x ${a.x.toFixed(1)}, dégâts ${(h0 - a.hp).toFixed(1)}`);
      park(); a = P(); put(a, 146, -31.25, Math.PI / 2); for (let i = 0; i < 240; i++) { a.vx = 1.2; a.vz = 0; D.phys(H); } const q = D.ZN.b[Math.round((-31.25 + 68.75) / 2.5)]; ok('poussée lente : plié, pas arraché', !D.ZN.b.some(q => q[0]) && Math.abs(q[1]) > .6, `${(q[1] * 57.3).toFixed(0)} degrés, x ${a.x.toFixed(1)}`);
    } else if (what === 'retour') {
      // l'IA poussée dedans ressort
      const T = [], K = []; for (const z of [-45, -20, 10, 45]) for (const x of [153, 158, 166, 176]) for (const h of [-1.57, 0, 1.57, 3.1]) { park(); const c = D.cars[2]; put(c, x, z, h, 3); c.hold = false; let t = 0; const L = [];
        while (t < 360 && c.alive && c.x > 150) { run(1); if (++t % 60 === 0) L.push(c.x.toFixed(0) + '/' + Math.hypot(c.vx, c.vz).toFixed(0) + '/' + c.h.toFixed(1)); } T.push(t / 60); if (!c.alive || c.x > 150) K.push(`(${x} ; ${z}) cap ${h} : ${L.join(' ')}`); }
      ok(`IA poussée dedans : ressort (${T.length} cas)`, K.length === 0, `au plus ${Math.max(...T).toFixed(1)} s, moyenne ${(T.reduce((a, v) => a + v, 0) / T.length).toFixed(1)} s ${K.join(' | ')}`);
    } else if (what === 'pied') {
      // au pied du ravin de l'hôtel, entre enrochement et pente : aucune IA n'y reste prise (lot nG sur 3)
      // départ tombé dans une roche : point libre le plus proche, à la même hauteur de la pente (aucun cas retiré)
      const libre = (x, z) => { for (let k = 0; k < 60; k++) for (const e of [1, -1]) { const X = x + e * k * .5; if (D.sdf(X, z) < -2 && D.PILLARS.every(q => Math.hypot(q[0] - X, q[1] - z) > (q[3] || .7) + 2.8)) return X; } return x; };
      const T = [], K = []; for (const x0 of [[-196, -188.4], [-180, -160], [-140, -120, -105]][nG]) for (const z of [-14, -11.5, -9]) for (const h of [.3, 2.88, 6.02, 1.57, -1.57]) { park(); const c = D.cars[2], x = libre(x0, z); put(c, x, z, h); c.hold = false; let t = 0;
        while (t < 1200 && Math.hypot(c.x - x, c.z - z) < 9) { run(1); t++; } T.push(t / 60); if (t >= 1200) K.push(`(${x} ; ${z}) cap ${h} -> (${c.x.toFixed(1)} ; ${c.z.toFixed(1)})`); }
      ok(`IA au pied du ravin : s'en va (${T.length} cas)`, K.length === 0, `au plus ${Math.max(...T).toFixed(1)} s, moyenne ${(T.reduce((a, v) => a + v, 0) / T.length).toFixed(1)} s ${K.join(' | ')}`);
    } else {
      for (let g = 0; g < (nG || 2); g++) {
        begin(true); D.state = 'spect'; const cs = D.cars, prev = cs.map(() => 0), last = cs.map(c => [c.x, c.z, 0]); let inn = 0, free = 0, zk = 0, map = 0, stuck = 0, f = 0, near = 0, eau = 0, lon = 0, bain = []; const at = [];
        for (; f < 60 * 90 && cs.filter(c => c.alive).length > 1; f++) { D.phys(H); cs.forEach((c, i) => { if (!c.alive) { if (c.mzk === 1) { zk++; c.mzk = 2; } return; } const z = c.x > 150; if (z && !prev[i]) { inn++; if (!c.air && D.simT - c.lastHitT > 2.5) { free++; at.push(`entre ${c.type || c.T && c.T.id || i} z ${c.z.toFixed(0)}, choc il y a ${(D.simT - c.lastHitT).toFixed(1)} s, vx ${c.vx.toFixed(1)} vz ${c.vz.toFixed(1)} cap ${c.h.toFixed(1)}, se dégage ${(c.ai && c.ai.unT || 0)}`); }   /* en l'air : lancé par un bonus de Nawak */
             } prev[i] = z; if (c.x > 140) near++; if (c.wat > .1) { eau++; bain[i] = (bain[i] || 0) + 1; if (bain[i] > lon) lon = bain[i]; } else bain[i] = 0; if (D.sdf(c.x, c.z) > .5) map++;
          if (f % 60 === 59) { if (Math.hypot(c.x - last[i][0], c.z - last[i][1]) < .6)
            last[i][2]++; else last[i][2] = 0; if (last[i][2] === 6) { stuck++; at.push(`${c.x.toFixed(0)};${c.z.toFixed(0)} ${c.flip ? 'retourné' : 'debout'}, roues perdues ${c.lost.filter(Boolean).length}`); } last[i][0] = c.x; last[i][1] = c.z; } }); if (f % 300 === 299) await new Promise(r => setTimeout(r)); }
        ok(`partie ${g + 1} (${(f / 60).toFixed(0)} s, ${cs.filter(c => c.alive).length} en vie)`, !free && !map && !stuck, `entrées ${inn} dont sans choc ${free}, abattus ${zk}, près de la ligne ${(near / 60).toFixed(0)} s, dans l'eau ${(eau / 60).toFixed(0)} s (${(lon / 60).toFixed(0)} s de suite au plus), blocages ${stuck} ${at.join(' | ')}, sorties de carte ${map}`);
      }
    }
    return out;
  }, [what, nG]);
  for (const l of r) console.log(l);
  console.log('ERREURS', errs.length); for (const e of errs.slice(0, 5)) console.log('  ', e);
  await b.close(); srv.close(); process.exit(r.some(l => l.startsWith('ECHEC')) || errs.length ? 1 : 0);
})();
