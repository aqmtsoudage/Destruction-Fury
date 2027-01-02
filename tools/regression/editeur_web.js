// Contrôle de l'éditeur de plan (docs/editeur/) : lectures, cap, fichier, alertes, tracés, banques, volume, souris et toucher simulé.
// Usage (racine du projet) : THREE_JS=/chemin/three.min.js node tools/regression/editeur_web.js [dossier de captures hors dépôt]
// SERIE=1 : lancer les groupes à tour de rôle sur un poste à peu de cœurs, sans changer les seuils.
// Une ligne par contrôle ; code de sortie 1 au premier écart. Environ une minute. Le toucher est simulé par Chromium : ce n'est pas un essai sur iPhone.
const { chromium, devices } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const RAC = path.join(__dirname, '..', '..'), DOCS = path.join(RAC, 'docs'), THREE_JS = process.env.THREE_JS || '/tmp/furycheck/three.min.js', CAP = process.argv[2];
const MIME = { '.html': 'text/html', '.json': 'application/json', '.webp': 'image/webp', '.glb': 'model/gltf-binary' };
const arr4 = v => Math.round(Math.atan2(Math.sin(v), Math.cos(v)) * 1e4) / 1e4; let ecarts = 0; const ok = (n, v) => { if (!v) ecarts++; console.log(v ? 'ok   ' : 'ECART', n); };
(async () => {
  const srv = http.createServer((q, r) => { let u = decodeURIComponent(q.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const f = path.join(DOCS, u); if (!f.startsWith(DOCS) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'Content-Type': MIME[path.extname(f)] || 'application/octet-stream' }); r.end(fs.readFileSync(f)); });
  await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const U = `http://127.0.0.1:${srv.address().port}/editeur/`, b = await chromium.launch({ args: ['--disable-accelerated-2d-canvas', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), err = [], externe = new Set();
  const ouvre = async (o, q = '') => {
    const c = await b.newContext(o), p = await c.newPage(); p.on('pageerror', e => err.push(e.message)); p.on('console', m => { if (m.type() === 'error' && !/ERR_FAILED/.test(m.text())) err.push(m.text()); });
    await p.route(/^(?!http:\/\/127|blob:|data:)/, r => { const u = r.request().url(); externe.add(new URL(u).hostname); return u.includes('three.min.js') ? r.fulfill({ path: THREE_JS, contentType: 'text/javascript' }) : r.abort(); });
    p.setDefaultTimeout(15000); await p.goto(U + q); await p.waitForFunction('window.__pret', null, { timeout: 40000 }); return p;
  };
  const PC = { viewport: { width: 1440, height: 900 } };

  async function lectures() {
    const p = await ouvre(PC, '?arene=cote');
    const L = JSON.parse(execFileSync('python3', ['-B', '-c', `
import sys,json;sys.path.insert(0,'tools')
import numpy as np, cote_plan as C, gen_plan_editeur as G, gen_arenas
r=np.random.default_rng(5);x=r.uniform(-195,195,900);z=r.uniform(-68,68,900);k=C.sdf(x,z)<-.5;x,z=np.round(x[k][:200]*2-.5)/2+.25,np.round(z[k][:200]*2-.5)/2+.25
print(json.dumps([x.tolist(),z.tolist(),np.asarray(C.height(x,z)).tolist(),G.sol(10,gen_arenas.ArenaDef(10),x,z).tolist()]))`], { cwd: RAC }).toString());
    const R = await p.evaluate(([x, z, h, s]) => { let m = 0, n = 0; x.forEach((a, i) => { m = Math.max(m, Math.abs(hauteur(a, z[i]) - h[i])); n += solNo(a, z[i]) === s[i]; }); return [m, n, x.length]; }, L);
    ok(`${R[2]} points contre cote_plan.py : hauteur à ${R[0].toFixed(3)} m près, sol ${R[1]}/${R[2]}`, R[2] === 200 && R[0] < .03 && R[1] >= 198);
    await p.addScriptTag({ path: THREE_JS });
    const c = await p.evaluate(() => { const o = new THREE.Object3D(); o.rotation.y = 30 * DEG; o.updateMatrix(); let m = 0; const q = { type: 'batiment', modele: 'maison1', x: 0, z: 0, cap: 30 * DEG, echelle: 1 }, [hx, hz] = boite(q); [[1, 1], [1, -1], [-1, -1], [-1, 1]].forEach(([i, j], k) => { const v = new THREE.Vector3(i * hx, 0, j * hz).applyMatrix4(o.matrix), e = coins(q)[k]; m = Math.max(m, Math.hypot(v.x - e[0], v.z - e[1]), Math.abs(dObj(q, v.x, v.z))); }); return m; });
    ok('cap de 30° : même orientation que rotation.y du jeu', c < 1e-9);
  }

  async function fichier() {
    const p = await ouvre({ ...PC, acceptDownloads: true }, '?arene=cote'), box = await p.locator('#cv').boundingBox(), at = async (x, z) => { const e = await p.evaluate(([x, z]) => ecran(x, z), [x, z]); return [box.x + e[0], box.y + e[1]]; };
    const L = [[1, -60, -20], [3, -20, -10], [8, 20, 5], [5, 60, -30], [9, -85, 20], [10, 100, -20], [2, -10, 45], [4, 30, 60], [11, -40, 10], [12, 5, 20]], T0 = Date.now();
    for (const [n, x, z] of L) { await p.click(`.carte[data-k=roche${n}]`); await p.mouse.click(...await at(x, z)); }
    ok(`dix roches posées à la souris (${Date.now() - T0} ms)`, await p.evaluate(() => P.length === 10));
    let q = await at(20, 5); await p.mouse.move(...q); await p.mouse.down(); await p.mouse.move(q[0] + 30, q[1] - 30, { steps: 4 }); await p.mouse.up(); ok('glisser', await p.evaluate(() => P[2].x > 25 && P[2].z > 10));
    await p.keyboard.press('r'); await p.keyboard.press('Control+z'); ok('tourner puis annuler', await p.evaluate(() => P[2].cap === 0));
    await p.click('.fams >> text=Bâtiments'); await p.click('.carte[data-k=batimentfront2]'); await p.mouse.click(...await at(-60, -40)); await p.click('.fams >> text=Mobilier'); await p.click('.carte[data-k=mobiliercone]'); await p.mouse.click(...await at(-30, -40)); await p.click('.fams >> text=Repère'); await p.click('.carte[data-k=reperevoiture]'); await p.mouse.click(...await at(-45, -5));
    ok('immeuble, plot et voiture repère posés', await p.evaluate(() => P.length === 13 && P[10].obstacle && !P[11].obstacle && P[12].type === 'repere'));
    const v1 = await p.evaluate(() => texte()); ok('sans tracé : version 1, sans la voiture repère', /^\{"version":1,/.test(v1) && !v1.includes('repere') && !v1.includes('traces') && JSON.parse(v1).objets.length === 12);
    // tracés
    await p.click('.bascule >> text=Tracés'); await p.click('text=Modifier le contour'); const n0 = await p.evaluate(() => { const c = leContour(), q = courbe(c); let m = 0; for (const l of A.bordL) for (let i = 0; i < l.length; i += 8) m = Math.max(m, Math.abs(dPoly(q, l[i], l[i + 1]))); return [c.points.length, m]; });
    ok(`contour repris : ${n0[0]} points, à ${n0[1].toFixed(2)} m du bord du jeu`, n0[1] < 1.5);
    const pt = await p.evaluate(() => { const c = leContour(), i = c.points.reduce((b, q, i) => q[0] > c.points[b][0] && Math.abs(q[1]) < 30 ? i : b, 0); return c.points[i]; }); q = await at(...pt); await p.mouse.move(...q); await p.mouse.down(); await p.mouse.move(q[0], q[1] + 60, { steps: 4 }); await p.mouse.up();
    ok('un point du contour tiré à la souris', await p.evaluate(([x, z]) => leContour().points.every(q => Math.hypot(q[0] - x, q[1] - z) > 5) && bordD(x - 1, z) > 0, pt)); await p.keyboard.press('Control+z'); ok('annulé', await p.evaluate(([x, z]) => bordD(x - 2, z) < 0, pt));
    await p.evaluate(() => { window.__c = JSON.stringify(leContour().points); }); await p.click('text="Déformer"'); ok('contour déformé au hasard, sans se croiser', await p.evaluate(() => JSON.stringify(leContour().points) !== window.__c && !croise(courbe(leContour())))); await p.click('text=Terminé');
    await p.click('.sols >> text=Herbe'); q = await at(-20, 30); await p.mouse.move(q[0] + 50, q[1]); await p.mouse.down(); for (let i = 1; i <= 24; i++) await p.mouse.move(q[0] + 50 * Math.cos(i * .26), q[1] + 40 * Math.sin(i * .26)); await p.mouse.up();
    ok('herbe dessinée à main levée', await p.evaluate(() => solNo(-20, 30) === 4 && trace1().points.length > 4)); await p.click('text=Terminé');
    await p.click('text=Modifier une zone existante'); await p.mouse.click(...await at(128, 55)); const z = await p.evaluate(() => { const t = trace1(); return [t && t.sol, t && !!t.graine, t && t.points.length]; }); ok('dune verte reprise en zone modifiable', z[0] === 4 && z[1]);
    ok('réduite, elle rend le sol du dessous', await p.evaluate(() => { const t = trace1(); t.points = t.points.map(([x, z]) => [arr(128 + (x - 128) * .3, 2), arr(55 + (z - 55) * .3, 2)]); majTrace(); return solNo(128, 55) === 4 && t.fond !== 4; }));
    // relief
    await p.click('text=Terminé'); await p.click('text=Monter le sol'); q = await at(-30, -5); const h0 = await p.evaluate(() => [hauteur(-30, -5), hauteur(-30, 45)]); await p.mouse.move(q[0] + 40, q[1]); await p.mouse.down(); for (let i = 1; i <= 24; i++) await p.mouse.move(q[0] + 40 * Math.cos(i * .26), q[1] + 40 * Math.sin(i * .26)); await p.mouse.up();
    ok('sol monté de 2 m là où c\'est entouré, intact ailleurs, filtre allumé', await p.evaluate(h => Math.abs(hauteur(-30, -5) - h[0] - 2) < .01 && hauteur(-30, 45) === h[1] && ON.haut, h0));
    await p.fill('#traces input[aria-label="Hauteur en mètres"][type=number]', '-3'); await p.keyboard.press('Enter'); await p.waitForTimeout(150); ok('puis baissé de 3 m, sans marche au bord', await p.evaluate(h => { const t = trace1(), q = courbe(t); return Math.abs(hauteur(-30, -5) - h[0] + 3) < .01 && q.every(a => Math.abs(hauteur(...a) - lit({ ...A.grilles.hauteur, V: A.grilles.hauteur.V0 }, ...a)) < .1); }, h0));
    { const r = p.locator('#traces input[aria-label="Hauteur en mètres"][type=range]'), d = await p.evaluate(async () => { const t = trace1(), s = performance.now(); for (let i = 0; i < 5; i++) { t.dh = -3 + i; relief(false); trace(); } const d = (performance.now() - s) / 5; t.dh = -3; majTrace(); if (Math.abs(t.dh + 3) > 0 || Math.abs(hauteur(-30, -5) - lit({ ...A.grilles.hauteur, V: A.grilles.hauteur.V0 }, -30, -5) + 3) > .01) throw Error('hauteur non rendue après réglage'); return d; }); ok(`réglage de la hauteur : ${d.toFixed(0)} ms par pas`, d < 250 && await r.count() === 1); }
    const t = await p.evaluate(() => texte()); ok('avec tracés : version 2', JSON.parse(t).version === 2 && JSON.parse(t).traces.length === 4);
    await p.click('#importer'); await p.fill('#txt', '{"x":1'); await p.click('text=Importer le texte'); ok('fichier abîmé refusé, plan gardé', await p.evaluate(t => texte() === t, t)); await p.fill('#txt', t); await p.click('text=Importer le texte'); ok('exporter puis importer : identique', await p.evaluate(t => texte() === t, t));
    await p.click('#importer'); await p.fill('#txt', v1); await p.click('text=Importer le texte'); ok('fichier de version 1 relu', await p.evaluate(t => texte() === t, v1)); await p.keyboard.press('Control+z'); ok('import annulé', await p.evaluate(t => texte() === t, t));
    await p.reload(); await p.waitForFunction('window.__pret'); ok('plan gardé après rechargement', await p.evaluate(t => texte() === t, t));
    await p.click('#exporter'); const [d] = await Promise.all([p.waitForEvent('download'), p.click('text=Télécharger')]); ok('téléchargé : ' + d.suggestedFilename(), fs.readFileSync(await d.path(), 'utf8') === t);
  }

  async function signale() {
    const p = await ouvre(PC, '?arene=cote');
    const R = await p.evaluate(async () => {
      await Promise.all([1, 3, 5, 12].map(n => forme('roche', n).p)); const S = {}, mets = (...L) => { P = L.map((q, i) => ({ id: i + 1, type: 'roche', modele: 5, cap: 0, echelle: 1, obstacle: true, ...q })); }, al = (...L) => { mets(...L); return alertes(); }, a = (n, L, re) => { S[n] = al(...L).some(a => re.test(a.t)); };
      const G = A.grilles.hauteur, tous = []; for (let x = -190; x < 190; x += 3) for (let z = -66; z < 66; z += 3) if (bordD(x, z) < -4) tous.push([x, z]); const ou = f => { const q = tous.find(q => f(...q)); return q && { x: q[0], z: q[1] }; };
      P = []; S['plan vide : aucune alerte'] = alertes().length === 0; const calme = tous.map(([x, z]) => ({ x, z })).find(q => hauteur(q.x, q.z) > 0 && !al(q).length); S['une roche bien placée : aucune alerte'] = !!calme;
      a('hors de l\'arène', [{ x: 0, z: 120 }], /^hors de l'arène/); a('eau profonde', [{ x: -174, z: -70.5 }], /eau profonde/); a('dans un bâtiment', [{ x: -119.5, z: 27 }], /dans un bâtiment/);
      a('sur un objet du jeu', [{ x: A.objets[0][1], z: A.objets[0][2] }], /sur un autre objet/); a('sur une autre roche', [calme, { x: calme.x + 1, z: calme.z }], /sur un autre objet : /);
      const c = A.circuits[0], m = c[10]; a('sur un trajet des IA', [{ x: m[0], z: m[1] }], /sur un trajet des IA/); const n = c[11], l = Math.hypot(n[0] - m[0], n[1] - m[1]), ux = -(n[1] - m[1]) / l, uz = (n[0] - m[0]) / l; a('passage de moins de 5 m', [-1, 1].map(s => ({ x: m[0] + ux * s * 4.4, z: m[1] + uz * s * 4.4 })), /passage réduit/);
      a('zone de départ, avec le reste en %', [ou((x, z) => proche(A.grilles.depart, x, z) === 1)], /il en reste \d+ %/); const mi = k => { const q = A.zones.find(z => z[0] === k)[2]; return { x: q.reduce((a, b) => a + b[0], 0) / q.length, z: q.reduce((a, b) => a + b[1], 0) / q.length }; };
      a('élan de la Grande Dune', [mi('elan')], /l'élan/); a('réception de la Grande Dune', [mi('reception')], /la réception/);
      let raide = [0]; for (const [x, z] of tous) { const d = Math.hypot(hauteur(x + 1, z) - hauteur(x - 1, z), hauteur(x, z + 1) - hauteur(x, z - 1)); if (d > raide[0]) raide = [d, x, z]; } a('pente trop forte', [{ x: raide[1], z: raide[2], type: 'batiment', modele: 'maison1' }], /pente trop forte/);
      a('décor haut là où l\'on roule', [{ ...calme, obstacle: false }], /les voitures passent au travers/); S['un immeuble hors de l\'arène ne déclenche rien'] = !al({ type: 'batiment', modele: 'front1', x: 30, z: 160 }).some(a => /hors/.test(a.t));
      P = []; TR = [{ id: 9, type: 'contour', courbe: false, points: [[-60, -40], [60, 40], [60, -40], [-60, 40]] }]; applique(); S['tracé croisé, trajets hors du contour'] = [/se croise/, /trajets des IA/].every(r => alertes().some(a => r.test(a.t))); TR = [{ id: 8, type: 'relief', dh: 8, fondu: 3, courbe: true, points: [[-12, -12], [12, -12], [12, 12], [-12, 12]].map(([x, z]) => [x + c[5][0], z + c[5][1]]) }]; applique(); S['relief : pente forte sur un trajet des IA'] = alertes().some(a => /pente de \d+ %/.test(a.t)); TR[0] = { ...TR[0], dh: -14, points: TR[0].points.map(([x, z]) => [x + calme.x - c[5][0], z + calme.z - c[5][1]]) }; applique(); S['relief : sous le niveau de la mer'] = alertes().some(a => /niveau de la mer/.test(a.t)); TR = []; applique(); S['relief d\'origine rendu'] = A.grilles.hauteur.V === A.grilles.hauteur.V0;
      // ligne de la liste : la vue y va
      P = [{ id: 1, type: 'roche', modele: 5, x: -119.5, z: 27, cap: 0, echelle: 1, obstacle: true }]; AL = alertes(); listeAl(); V.x = 100; document.querySelector('.al').click(); S['toucher une ligne y amène la vue'] = Math.abs(V.x + 119.5) < .1 && sel === 1;
      // 200 roches
      let s = 7; const h = () => (s = s * 16807 % 2147483647) / 2147483647; P = Array.from({ length: 200 }, (_, i) => { const q = tous[h() * tous.length | 0]; return { id: i + 1, type: 'roche', modele: 1 + (h() * 12 | 0), x: q[0], z: q[1], cap: h() * 6, echelle: 1, obstacle: h() > .3 }; }); await Promise.all([...new Set(P.map(p => p.modele))].map(n => forme('roche', n).p));
      let t = performance.now(); alertes(); const tA = performance.now() - t; trace(); t = performance.now(); for (let i = 0; i < 10; i++) { V.x = i * 3; trace(); } return { S, tA, tP: (performance.now() - t) / 10 };
    });
    for (const k in R.S) ok('alerte : ' + k, R.S[k]); ok(`200 roches : alertes en ${R.tA.toFixed(0)} ms, plan en ${R.tP.toFixed(1)} ms par image`, R.tA < 1500 && R.tP < 60);
    ok('three.js non demandé tant que le volume est fermé', await p.evaluate(() => typeof THREE === 'undefined')); await p.evaluate(() => { note = cle(); toute(); }); await p.click('#bIso'); await p.waitForFunction('isoOn && I && I.obj.children.length>=200', null, { timeout: 30000 });
    const i = await p.evaluate(() => { isoTrace(); const g = I.r.getContext(), t = performance.now(), q = new Uint8Array(4); for (let k = 0; k < 5; k++) { I.a += .1; isoTrace(); g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, q); } const d = (performance.now() - t) / 5; I.a = 2.7; choisir(null); I.x = P[3].x; I.zz = P[3].z; I.z = 12; isoTrace(); const o = P[3], v = new THREE.Vector3(o.x, hauteur(o.x, o.z) + haut(o) / 2, o.z).project(I.c), r = iso.getBoundingClientRect(); const e = v.clone().set(o.x, hauteur(o.x, o.z), o.z + 5).project(I.c); return { d, x: r.left + (v.x + 1) / 2 * r.width, y: r.top + (1 - v.y) / 2 * r.height, droite: e.x > v.x, n: I.r.info.render.triangles }; });
    ok(`volume : 200 roches, ${i.d.toFixed(0)} ms par image (rendu logiciel)`, i.d < 2500); ok('volume : z à droite, comme le plan', i.droite); await p.mouse.click(i.x, i.y); ok('volume : roche choisie en la touchant', await p.evaluate(() => sel !== null)); await p.locator('#fiche input[type=range]').first().fill('40'); ok('volume : cap réglé depuis la fiche', await p.evaluate(() => Math.abs(choisi().cap - 40 * DEG) < 1e-3));
  }

  async function banques() {
    const p = await ouvre(PC, '?arene=cote'), R = await p.evaluate(async () => { const R = []; for (const f of CATA) for (const n in f.objets) { const m = f.objets[n]; try { const q = await forme(f.type, n).p; if (!q.lignes.length || !(m.r > 0) || Math.abs(Math.max(m.dim[0], m.dim[2]) / 2 - q.m) > Math.max(1.2, q.m * .55)) R.push(f.type + ' ' + n); } catch (e) { R.push(f.type + ' ' + n + ' ' + e.message); } } return [R, CATA.map(f => f.titre + ' ' + Object.keys(f.objets).length).join(', ')]; });
    ok('banques : ' + R[1] + (R[0].length ? ' ; à revoir : ' + R[0].join(', ') : ''), !R[0].length);
    // plan enregistré avant la banque de modèles : les 19 bâtiments d'alors, un par un, au même endroit
    const V = 'maison1 maison2 maison3 maison4 maison5 maison6 cabane trappeur front1 front2 front3 front4 ville1 ville2 ville3 ville4 hangar_bois grange silo_ferme'.split(' '), vp = JSON.stringify({ version: 1, arene: 'cote', plan: 'ancien', objets: V.map((n, i) => ({ type: 'batiment', modele: n, x: -150 + 16.25 * i, z: i % 2 ? 30.5 : -22.75, cap: arr4(i * .3307), echelle: +(1 + i * .02).toFixed(2), obstacle: i % 3 > 0 })) });
    await p.click('#importer'); await p.fill('#txt', vp); await p.click('text=Importer le texte');
    const q = await p.evaluate(async v => { const a = JSON.parse(v).objets, b = JSON.parse(texte()).objets; await Promise.all(P.map(p => forme(p.type, p.modele).p)); trace(); alertes(); const h = P.find(p => p.modele === 'hangar_bois'), s = P.find(p => p.modele === 'silo_ferme'), m = P.find(p => p.modele === 'maison1'), c = Math.cos(h.cap), n = Math.sin(h.cap), e = h.echelle, at = (x, z) => dObj(h, h.x + (x * c + z * n) * e, h.z + (-x * n + z * c) * e); return [a.length === b.length && a.every((o, i) => JSON.stringify(o) === JSON.stringify(b[i])), coins(h).length / 4, at(0, 0), at(-10.58, -4.63), at(2.6, -4.63), boite(s) === null && rayon(s) / s.echelle, boite(m)[1] * 2 < modele(m).dim[2] - .5]; }, vp);
    ok('ancien plan, 19 bâtiments : rien perdu, rien déplacé', q[0]); ok(`hangar : ${q[1]} volumes, ouvert (${q[2].toFixed(1)} m libres au centre), poteaux pleins`, q[1] === 8 && q[2] > 3 && q[3] < 0 && q[4] > 2); ok('silo rond, emprise du toit plus large que la collision', q[5] > 4.5 && q[6]);
    if (CAP) { await p.evaluate(() => { toute(); }); await p.click('.fams >> text=Bâtiments'); await p.waitForTimeout(800); await p.screenshot({ path: path.join(CAP, 'batiments_plan.png') }); }
    // de même pour les trente et un objets de la banque d'usine, et les six d'Alaska restés à part
    const U = 'halle halle_haute entrepot bureaux voute cheminee cheminee_tole silo cuve sphere refroidissement chateau_eau gazometre pylone portique conteneur remorque hangar mirador_mil camion_mil reacteur machines chaufferie cheminee_beton convoyeur station restaurant magasin hypermarche galerie totem exp_baraque exp_hangar exp_antenne exp_cuves exp_meteo exp_traineau'.split(' '), up = JSON.stringify({ version: 1, arene: 'cote', plan: 'usine', objets: U.map((n, i) => ({ type: 'industrie', modele: n, x: -150 + 8.25 * i, z: i % 2 ? 30.5 : -22.75, cap: arr4(i * .17), echelle: +(1 + i * .0135).toFixed(2), obstacle: i % 3 > 0 })) });
    await p.click('#importer'); await p.fill('#txt', up); await p.click('text=Importer le texte');
    const u = await p.evaluate(async v => { const a = JSON.parse(v).objets, b = JSON.parse(texte()).objets; await Promise.all(P.map(p => forme(p.type, p.modele).p)); trace(); alertes(); const de = n => P.find(p => p.modele === n), at = (n, x, z) => { const h = de(n), c = Math.cos(h.cap), s = Math.sin(h.cap), e = h.echelle; return dObj(h, h.x + (x * c + z * s) * e, h.z + (-x * s + z * c) * e) };
      return [a.length === b.length && a.every((o, i) => JSON.stringify(o) === JSON.stringify(b[i])), Math.min(at('portique', 0, 0), at('portique', 0, 8)), at('portique', 10, 2.45), at('pylone', 0, 0), at('pylone', 3.3, 3.3), at('mirador_mil', 0, 0), at('chateau_eau', 5, 0), ['cheminee', 'cheminee_tole', 'silo', 'cuve', 'sphere', 'refroidissement', 'chateau_eau', 'gazometre'].every(n => boite(de(n)) === null), P.filter(p => modele(p).tri).length] }, up);
    ok('plan de 31 objets d\'usine et 6 d\'Alaska : rien perdu, rien déplacé', u[0] && u[8] === 31); ok(`portique : ${u[1].toFixed(1)} m libres dessous, pieds pleins ; pylône et mirador : seuls leurs pieds`, u[1] > 3 && u[2] < 0 && u[3] > 2 && u[4] < 0 && u[5] > .8); ok('château d\'eau : son fût seul ; huit cercles', u[6] > .5 && u[7]);
    if (CAP) { await p.evaluate(() => { toute(); }); await p.click('.fams >> text=Industrie'); await p.waitForTimeout(800); await p.screenshot({ path: path.join(CAP, 'industrie_plan.png') }); }
    for (const a of await p.evaluate(() => LISTE.map(a => a.nom))) { const r = await p.evaluate(async n => { await va(n); P = [{ id: 1, type: 'roche', modele: 5, x: 0, z: 0, cap: 0, echelle: 1, obstacle: true }]; prendContour(); const q = leContour(), h = hauteur(0, 0); TR.push({ id: 99, type: 'relief', dh: 2, fondu: 2, courbe: true, points: [[-9, -9], [9, -9], [9, 9], [-9, 9]] }); applique(); alertes(); if (Math.abs(hauteur(0, 0) - h - 2) > .01) throw Error(n + ' : relief inchangé'); return [A.titre, q.points.length, hauteur(0, 0) !== null && solNo(0, 0) !== null, aireP(courbe(q))]; }, a); ok(`arène ${r[0]} : sol, hauteur, relief modifiable, contour (${r[1]} points, ${Math.abs(r[3]).toFixed(0)} m²)`, r[2] && r[1] > 7 && Math.abs(r[3]) > 2000); }
  }

  async function alaska() {
    const p = await ouvre(PC, '?arene=alaska');
    await p.click('.fams >> text=Bâtiments');
    await p.waitForFunction(() => {
      const v = [...document.querySelectorAll('img[src*="/vignettes/station_"], img[src^="vignettes/station_"]')];
      return v.length === 13 && v.every(i => i.complete && i.naturalWidth > 200);
    });
    ok('Alaska : treize vignettes rendues avec profondeur dans Bâtiments', true);
    const polar = await p.evaluate(() => {
      const anciens = ['trappeur', 'deneigeuse', 'dameuse', 'motoneige'];
      for (const f of CATA) for (const [n, m] of Object.entries(f.objets)) {
        if (!f.groupes[m.famille]?.startsWith('Alaska') && n !== 'trappeur') continue;   // trappeur : modelé depuis, rangé dans Maisons
        const i = P.length, o = pose(f.type, n, (i % 10 - 5) * 15, (Math.floor(i / 10) - 3) * 12);
        if (o.obstacle !== (n === 'trappeur')) throw Error(n + ' : mauvais choix de départ, décor ou obstacle');
        o.cap = .42; o.echelle = 1.1;
        if (anciens.includes(n)) o.obstacle = true;
      }
      const q = analyse(texte()).P;
      return [q.length, q.length === P.length && q.every((o, i) => o.type === P[i].type && o.modele === P[i].modele && o.cap === .42 && o.echelle === 1.1 && o.obstacle === P[i].obstacle),
        anciens.every(n => q.some(o => o.modele === n && o.obstacle)) && ['refuge_aurores', 'exp_baraque', 'arche_alaska', 'cascade_gelee'].every(n => q.some(o => o.modele === n))];
    });
    ok('Alaska : ' + polar[0] + ' décors, cap, échelle et anciens obstacles relus', polar[1] && polar[2]);
    await p.click('#bIso'); await p.waitForFunction('isoOn && I && P.every(p => isoGeo(p))', null, { timeout: 30000 });
    ok('Alaska : modèles entiers en volume', await p.evaluate(() => P.every(p => modele(p).n ? isoGeo(p).attributes.position.count === 3 * modele(p).n : isoGeo(p).attributes.position.count > 300)));
    await p.click('#bIso');
    // Format historique du plan Alaska, avant la reprise de la station.
    const ancienVillage = await p.evaluate(() => JSON.stringify({
      version: 1, arene: 'alaska', plan: A.empreinte,
      objets: ['hotel_alpin', ...Array.from({ length: 11 }, (_, i) =>
        'chalet_' + String(i + 1).padStart(2, '0')), 'chapelle']
        .map((modele, i) => ({ type: 'batiment', modele, x: -75 + i * 12,
          z: -16, cap: .42, echelle: 1.1, obstacle: i % 2 === 0 }))
    }));
    await p.click('#importer');
    await p.fill('#txt', ancienVillage);
    await p.click('text=Importer le texte');
    await p.reload();
    await p.waitForFunction('window.__pret && P.length === 13');
    const exportVillage = await p.evaluate(() => JSON.parse(texte()).objets);
    ok('Alaska : ancien plan du village importé, sauvegardé, rechargé puis exporté',
      JSON.stringify(exportVillage) === JSON.stringify(JSON.parse(ancienVillage).objets));
    await p.context().close();
  }

  async function boisement() {
    const p = await ouvre(PC, '?arene=cote'), cv = await p.locator('#cv').boundingBox(), at = async (x, z) => { const e = await p.evaluate(([x, z]) => ecran(x, z), [x, z]); return [cv.x + e[0], cv.y + e[1]]; };
    ok('palette : dix modèles et la forêt, anciens arbres absents', await p.evaluate(() => { famOuverte = 'boisement'; palette(); return document.querySelectorAll('.carte[data-k^=boisement]').length === 11 && ![...document.querySelectorAll('.fams button')].some(b => /anciens/.test(b.textContent)) && Object.keys(FAM.arbre.objets).length > 10; }));
    await p.click('.carte[data-k=boisement1]'); await p.mouse.click(...await at(-60, -40)); await p.click('#fiche >> text="Très penché"'); await p.click('.fams >> text=Arbres et arbustes'); await p.click('.carte[data-k=boisement8]'); await p.mouse.click(...await at(-30, 20));
    const r = await p.evaluate(() => [P.map(p => [p.modele, p.obstacle, p.variante || 0, rayon(p), haut(p)]), alertes().filter(a => a.id === P[1].id).map(a => a.t), $('fiche').textContent, FAM.boisement.objets[1]]);
    ok('pin : obstacle, rayon du tronc et hauteur de la forme choisie', r[0][0][1] && r[0][0][2] === 3 && r[0][0][3] === r[3].rv[3] && r[0][0][4] === r[3].hv[3]); ok('ajonc : décor qui plie, sans alerte de traversée', !r[0][1][1] && /Plie au passage/.test(r[2]) && !r[1].some(t => /passent au travers/.test(t)));
    if (CAP) { await p.evaluate(() => { famOuverte = 'boisement'; palette(); P[0].variante = 0; for (const [i, n] of [2, 3, 4, 5, 6, 7, 9, 10].entries()) P.push({ id: 100 + i, type: 'boisement', modele: n, x: -75 + i * 12, z: -10, cap: 0, echelle: 1, obstacle: n < 8 }); V.x = -35; V.z = -12; V.s = 11; dessine(); }); await p.waitForTimeout(3500); await p.screenshot({ path: path.join(CAP, 'editeur_boisement.png') }); await p.evaluate(() => { P = P.slice(0, 2); P[0].variante = 3; }); }
    const t = await p.evaluate(() => texte()); await p.click('#importer'); await p.fill('#txt', t); await p.click('text=Importer le texte'); ok('forme exportée puis relue', /"variante":3/.test(t) && await p.evaluate(t => texte() === t, t));
    // plan d'avant la banque : tous les arbres provisoires
    const v = await p.evaluate(() => JSON.stringify({ version: 1, arene: 'cote', plan: A.empreinte, objets: Object.keys(FAM.arbre.objets).map((n, i) => ({ type: 'arbre', modele: n, x: -80 + i * 6, z: -20, cap: .5, echelle: 1.6, obstacle: i % 2 === 0 })) }));
    await p.click('#importer'); await p.fill('#txt', v); await p.click('text=Importer le texte'); const a = await p.evaluate(async () => { await Promise.all(P.map(p => forme(p.type, p.modele).p)); trace(); return texte(); });
    ok(`ancien plan : ${JSON.parse(v).objets.length} arbres provisoires relus et dessinés sans rien perdre`, JSON.stringify(JSON.parse(a).objets) === JSON.stringify(JSON.parse(v).objets));
    const mv = await p.evaluate(x => { try { analyse(x); return ''; } catch (e) { return e.message; } }, t.replace('"variante":3', '"variante":9')); ok('forme inconnue refusée', /forme 9 inconnue/.test(mv));
  }

  async function tel() {
    const m = await ouvre({ ...devices['iPhone 14 Pro'], defaultBrowserType: undefined }, '?arene=cote'), c = await m.context().newCDPSession(m), tp = (type, ...a) => c.send('Input.dispatchTouchEvent', { type, touchPoints: a.map(([x, y], id) => ({ x, y, id })) });
    const at = async (x, z) => { const e = await m.evaluate(([x, z]) => ecran(x, z), [x, z]), b = await m.locator('#cv').boundingBox(); return [b.x + e[0], b.y + e[1]]; };
    for (const [n, x, z] of [[1, -60, -20], [5, 60, -30], [10, 100, -20]]) { await m.evaluate(() => panneau('objets')); await m.tap(`.carte[data-k=roche${n}]`); await m.waitForTimeout(80); await m.touchscreen.tap(...await at(x, z)); } ok('toucher simulé : trois roches posées', await m.evaluate(() => P.length === 3));
    await m.waitForTimeout(80); let a = await at(100, -20); await tp('touchStart', a); for (let i = 1; i < 6; i++) await tp('touchMove', [a[0] + 4 * i, a[1] + 8 * i]); const dy = await m.evaluate(() => D && D.dy); await tp('touchEnd'); ok('roche déplacée, tenue ' + -dy + ' px au-dessus du doigt', await m.evaluate(() => P[2].x !== 100) && dy <= -70);
    const z0 = await m.evaluate(() => V.s); await tp('touchStart', [150, 250], [220, 330]); for (let i = 1; i < 6; i++) await tp('touchMove', [150 - 8 * i, 250 - 8 * i], [220 + 8 * i, 330 + 8 * i]); await tp('touchEnd'); ok('pincer', await m.evaluate(z => V.s > z * 1.3, z0));
    await m.evaluate(() => toute()); await m.tap('#onglets [data-v=traces]'); await m.tap('.sols >> text=Mer'); await m.waitForTimeout(80); a = await at(-20, 20); await tp('touchStart', [a[0] + 40, a[1]]); for (let i = 1; i < 16; i++) await tp('touchMove', [a[0] + 40 * Math.cos(i * .41), a[1] + 40 * Math.sin(i * .41)]); await tp('touchEnd'); ok('eau dessinée au doigt', await m.evaluate(() => solNo(-20, 20) === 0 && TR.length === 1));
    await m.evaluate(() => { panneau('traces'); }); await m.waitForTimeout(500); a = await at(...await m.evaluate(() => trace1().points[0])); const q0 = await m.evaluate(() => JSON.stringify(TR[0].points)); await tp('touchStart', a); for (let i = 1; i < 6; i++) await tp('touchMove', [a[0] + 6 * i, a[1] + 6 * i]); await tp('touchEnd'); ok('point du tracé tiré au doigt', await m.evaluate(q => JSON.stringify(TR[0].points) !== q, q0));
    const pe = []; for (const v of ['objets', 'traces', 'fiche', 'alertes', 'couches']) { await m.evaluate(v => panneau(v), v); pe.push(...await m.evaluate(v => [...document.querySelectorAll('button,select,.ligne')].filter(e => { const r = e.getBoundingClientRect(); return r.width && (r.width < 44 || r.height < 44); }).map(e => v + ':' + (e.id || e.className || e.textContent)), v)); } ok('cibles d\'au moins 44 px' + (pe.length ? ' : ' + pe.join(' | ') : ''), !pe.length);
    ok('aucun débord ni défilement de la page', await m.evaluate(() => document.documentElement.scrollWidth <= innerWidth && !scrollY));
    if (CAP) { await m.evaluate(() => panneau('traces')); await m.waitForTimeout(300); await m.screenshot({ path: path.join(CAP, 'editeur_tel.png') }); }
  }
  const groupes = Object.entries({ lectures, fichier, signale, banques, boisement, tel, alaska });
  const controle = ([n, f]) => f().catch(e => ok(n + ' interrompu : ' + e.message.split('\n')[0], false));
  if (process.env.SERIE === '1') { for (const g of groupes) await controle(g); }
  else await Promise.all(groupes.map(controle));
  const jeu = fs.readFileSync(path.join(DOCS, 'index.html'), 'utf8'); ok('le jeu ne charge rien de l\'éditeur', !/["'`(]editeur\//.test(jeu)); ok('hôtes demandés : ' + [...externe].join(', '), [...externe].every(h => ['fonts.googleapis.com', 'fonts.gstatic.com', 'cdnjs.cloudflare.com'].includes(h)));
  ok('aucune erreur de page' + (err.length ? ' : ' + [...new Set(err)].join(' | ') : ''), !err.length); await b.close(); srv.close(); console.log(ecarts ? ecarts + ' écart(s)' : 'TOUT EST BON'); process.exit(ecarts ? 1 : 0);
})().catch(e => { console.error('ECHEC', e.message); process.exit(1); });
