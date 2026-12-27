// Pilote (web) : mêmes contrôles que pilote.gd, sur tous les véhicules.
// node tools/regression/pilote_web.js [q=1] [hands=1] [ids=ht,u7] [part=1/3 : un tiers des véhicules] [docs=/chemin/docs] [three=/chemin/three.min.js] [browser=/chemin/chrome]
// Tenues tirées du nom (mêmes valeurs que Godot), tenue reçue invalide corrigée, ancien pilote retiré partout, casque posé sur le
// col et dans la cabine, une pièce de tissu et une de casque, cachées en vue cockpit ; vitre opaque : couleurs envoyées au shader.
// Écran « Pilote » : chaque onglet change la tenue, « Enregistrer » la garde. Code de sortie 1 au premier écart.
const fs = require('fs'), path = require('path'), http = require('http');
const { chromium } = require('playwright');
const A = Object.fromEntries(process.argv.slice(2).map(a => a.split('=')));
const Q = +(A.q || 1), DOCS = A.docs || path.join(__dirname, '..', '..', 'docs');
const MIME = { html: 'text/html', json: 'application/json', jpg: 'image/jpeg', png: 'image/png', webp: 'image/webp', js: 'text/javascript' };
// Nom -> rang du casque, motif, rang de la combinaison, rang des détails (HELM).
const LOOKS = { '': [3, 0, 0, 1], 'Toi': [5, 4, 2, 1], 'Pilote': [0, 5, 1, 7], 'Gégé la Tôle': [7, 0, 1, 4], 'BIG JOE': [4, 1, 6, 1], 'Zoé 27': [7, 1, 4, 5], 'ÀÉÎÕÜ ŒÆ': [0, 2, 6, 5], 'Rémi 🦊': [4, 1, 3, 6] };
// Rien n'est dessiné : seuls les objets du jeu sont contrôlés.
const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]).replace(/^\/$/, '/index.html'); fs.readFile(path.join(DOCS, u), (e, b) => {
  if (e) { r.writeHead(404); r.end(); return }
  if (u === '/index.html') b = Buffer.from(b.toString().replace('newMatch(true);requestAnimationFrame(loop);', 'renderer.render=()=>{};renderer.compile=()=>{};newMatch(true);window.__ev=s=>eval(s);'));
  r.writeHead(200, { 'Content-Type': MIME[u.split('.').pop()] || 'application/octet-stream' }); r.end(b) }) });

// Exécutés dans la page, avec accès aux variables du jeu.
function tenues(LOOKS) {
  const ko = [];
  for (const n in LOOKS) { const l = pilFor(n), g = [HELM.indexOf(l.h), l.m, HELM.indexOf(l.s), HELM.indexOf(l.a)]; if (String(g) !== String(LOOKS[n])) ko.push(`tenue de « ${n} » : ${g} au lieu de ${LOOKS[n]}`) }
  for (const x of [null, 7, 'x', [], { h: -1, m: 99, s: 'rouge', a: null }, { h: 0x123456, m: 2.5, s: HELM[2], a: {} }]) { const l = pilSan(x, 'Toi');
    if (![l.h, l.s, l.a].every(c => HELM.includes(c)) || !Number.isInteger(l.m) || l.m < 0 || l.m >= PILM.length) ko.push('tenue reçue acceptée : ' + JSON.stringify([x, l])) }
  return ko;
}
function ecran() {
  const ko = [], old = pilMe(); goSc('pilot'); $('pIn').value = 'Zoé 27'; const want = { h: HELM[4], m: 3, s: HELM[6], a: HELM[1] };
  for (const k of 'hmsa') { $('pTabs').querySelector(`[data-pt="${k}"]`).click(); const b = $('pOpt').querySelector(`[data-pv="${want[k]}"]`); if (!b) { ko.push('écran Pilote : choix absent, onglet ' + k); continue } b.click();
    if (!$('pOpt').querySelector(`[data-pv="${want[k]}"].on`)) ko.push('écran Pilote : choix non marqué, onglet ' + k) }
  if ($('pIn').value !== 'Zoé 27') ko.push('écran Pilote : pseudo effacé par un choix'); $('pSave').click();
  const kept = JSON.stringify(pilMe()); if (kept !== JSON.stringify(want)) ko.push('écran Pilote : enregistré ' + kept);
  if (JSON.stringify(old) !== JSON.stringify({ h: 0xff6a13, m: 1, s: 0x2f6fa8, a: 0xece6d8 })) ko.push('tenue de départ : ' + JSON.stringify(old));
  return ko;
}
// Option hands=1. Exerce le vrai kit, les points de prise et les matrices des manches, sans rendu.
async function mains(id) {
  const c = window.__c, ko = [];
  await ckPre(id);
  const ck = cockpit(c);
  ck.show(true);
  // Vérifier aussi la peau du gant contre la section elliptique réelle du tore.
  const truck = c.T.cat === 'truck', rx = truck ? .0135 : .0155, rz = truck ? .015 : .019;
  const vertex = new THREE.Vector3();
  function gap(mesh, flex) {
    const g = mesh.geometry, P = g.attributes.position.array, D = g.morphAttributes.position[0].array;
    if (!g.morphTargetsRelative || D.length !== P.length) return NaN;
    let min = Infinity;
    for (let j = 0; j < P.length; j += 3) {
      vertex.set(P[j] + D[j] * flex, P[j+1] + D[j+1] * flex, P[j+2] + D[j+2] * flex).applyMatrix4(mesh.matrix);
      const dr = Math.hypot(vertex.x, vertex.y) - ck.radius;
      min = Math.min(min, (Math.hypot(dr/rx, vertex.z/rz) - 1) * rx);
    }
    return min;
  }
  for (const hz of [15, 30, 60, 120]) {
    const dt = 1 / hz, last = ck.wr.map(w => w.clone()), opened = [false, false];
    for (let i = 0; i < hz * 6; i++) {
      const t = i * dt;
      c.steer = t < 1 ? 1 : t < 2 ? -1 : t < 3.5 ? Math.sign(Math.sin(t * 19)) : 0;
      c.vf = t < 2 ? 18 : 0; c.axL = t < 1 ? 7 : -8; c.ayX = 12 * c.steer; c.slipR = 4 * c.steer;
      ck.upd(dt);
      let contacts = 0;
      for (let s = 0; s < 2; s++) {
        const h = ck.hands[s], m = h.mesh, p = m.position, open = m.morphTargetInfluences[0];
        if (!open && Math.abs(Math.hypot(p.x, p.y) - ck.radius) < 1e-5 && Math.abs(p.z) < 1e-5) contacts++;
        if (open > .9 && m.geometry.morphAttributes.position[0].count > 0) opened[s] = true;
        const upper = ck.arms[s * 2].matrix, fore = ck.arms[s * 2 + 1].matrix;
        const a = new THREE.Vector3().setFromMatrixColumn(upper, 2), b = new THREE.Vector3().setFromMatrixColumn(fore, 2);
        const elbow = new THREE.Vector3().setFromMatrixPosition(fore);
        const at = id + ' ' + hz + ' Hz, image ' + i + ', main ' + s;
        if (hz === 120) {
          const d = gap(m, open);
          if (!(d >= -.0025) || (!open && d > .001) || (h.lift > .98 && d < .025)) return [at + ' : écart gant/jante ' + d];
        }
        if (!(Math.abs(a.length() - .32) < 1e-5 && Math.abs(b.length() - .29) < 1e-5 && a.angleTo(b) < 2.45
          && new THREE.Vector3().setFromMatrixPosition(upper).add(a).distanceTo(elbow) < 1e-5
          && elbow.add(b).distanceTo(ck.wr[s]) < 1e-5)) return [at + ' : anatomie'];
        if (!(last[s].distanceTo(ck.wr[s]) <= 2.3 * dt)) return [at + ' : discontinuité'];
        last[s].copy(ck.wr[s]);
      }
      if (!contacts) return [id + ' : deux mains libres'];
    }
    if (!opened.every(Boolean) || ck.hands.some(h => Math.abs(h.a - .105) > .045 || h.open)) ko.push(id + ' : reprise ou recentrage à ' + hz + ' Hz');
  }
  ck.show(false);
  return ko;
}
async function voiture([id, k]) {
  const ko = []; await vehNeed([id]); await CKP; if (window.__c) { carDrop(window.__c); cars.length = 0 } else for (const c of cars.splice(0)) carDrop(c);
  const pil = { h: HELM[k % 8], m: k % 6, s: HELM[(k + 3) % 8], a: HELM[(k + 5) % 8] }, c = window.__c = new Car(id, { name: 'x', pil, liv: mkLiv(false, 0xc03020), fury: false, num: 7, cargo: 0xd2cab6 });
  cars.push(c); c.x = c.z = 0; c.y = c.gP = hgt(0, 0); c.hold = true; focusCar = c; simT += 1 / 60; c.vis(1 / 60);
  const V = VEH[id], see = c.seeIn || !!CLAIR[id] && QS.mat > 0, P = [], T = c.T; c.tilt.traverse(o => { if (o.isMesh && o.userData.pil) P.push(o) });
  if (!pilFit(V) || !V.groups.some(g => g.k === 'int' && g.mat === 'helmet')) ko.push(id + ' : pilote du modèle introuvable');
  V.groups.forEach((g, i) => { if (g.k === 'int' && g.mat === 'helmet' && (!V.pil.cut.get(i) || V.pil.cut.get(i).length)) ko.push(id + ' : ancien casque encore là') });
  if (!see) {
    if (P.length) ko.push(id + ' : pilote modélisé derrière des vitres opaques');
    const w = pilU(pil, [0, 1, 2].map(() => new THREE.Vector4())); if (!c.pU.uPl.value.every((v, i) => v.equals(w[i]))) ko.push(id + ' : couleurs du pilote non envoyées à la vitre');
  } else if (P.length !== 2) ko.push(`${id} : ${P.length} pièces de pilote au lieu de 2`);
  else {
    const [suit, hel] = P.map(o => new THREE.Box3().setFromBufferAttribute(o.geometry.attributes.position)), n = P.reduce((s, o) => s + o.geometry.index.count / 3, 0), m = hel.getCenter(new THREE.Vector3());
    if (n !== 878) ko.push(`${id} : ${n} triangles au lieu de 878`);
    if (!P.every(o => o.material.vertexColors && !o.material.map && !o.material.transparent)) ko.push(id + ' : matière du pilote inattendue');
    if (suit.max.y < hel.min.y + .03) ko.push(`${id} : casque détaché du corps (${suit.max.y.toFixed(3)} sous ${hel.min.y.toFixed(3)})`);   // le col entre de 3,9 cm dans le casque
    if (Math.abs(m.x) > T.W / 2 || Math.abs(m.z) > T.L / 2 || suit.min.y < 0) ko.push(id + ' : pilote hors du véhicule');
    if (!P.every(o => o.userData.ckInt)) ko.push(id + ' : pilote visible en vue cockpit');
  }
  return [ko, see];
}
(async () => {
  await new Promise(r => srv.listen(0, r));
  const br = await chromium.launch({ ...(A.browser ? { executablePath: A.browser } : {}), args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const pg = await (await br.newContext({ viewport: { width: 393, height: 852 } })).newPage(), ko = [];
  pg.on('pageerror', e => ko.push('erreur de page : ' + e.message));
  await pg.route(/^(?!http:\/\/127).*/, r => r.abort());
  if (A.three) await pg.route('**/three.min.js', r => r.fulfill({ path: A.three, contentType: 'text/javascript' }));
  await pg.addInitScript(q => { localStorage.setItem('bf_qset', JSON.stringify({ mat: q, res: 100, sh: 0, rf: 0, gr: 0, cr: 0, dc: 0, pt: 50, li: 0, tx: 0, lod: 2 })); localStorage.setItem('bf_arena', '0') }, Q);
  await pg.goto('http://127.0.0.1:' + srv.address().port + '/', { timeout: 90000 });
  const ev = (fn, arg) => pg.evaluate(([f, a]) => window.__ev('(' + f + ')')(a), [fn.toString(), arg]);
  await pg.waitForFunction(() => window.__ev && window.__ev('cars.length>0&&state!=="load"'), null, { timeout: 90000 });
  await ev(() => VEHP.then(() => 0));
  ko.push(...await ev(tenues, LOOKS));
  let ids = A.ids ? A.ids.split(',') : await ev(() => Object.keys(TYPES)), see = 0;
  if (A.part) { const [i, n] = A.part.split('/').map(Number); ids = ids.filter((_, k) => k % n === i - 1) }
  for (let k = 0; k < ids.length; k++) { const [l, s] = await ev(voiture, [ids[k], k]); ko.push(...l); if (A.hands) ko.push(...await ev(mains, ids[k])); see += s ? 1 : 0 }
  ko.push(...await ev(ecran));
  for (const l of ko) console.log('ECART', l);
  console.log(`PILOTE WEB ${ko.length ? 'ECHEC' : 'OK'} q=${Q} : ${ids.length} véhicules, ${see} habitacles modélisés, ${ko.length} écart(s)`);
  await br.close(); srv.close(); process.exit(ko.length ? 1 : 0);
})().catch(e => { console.log('ECHEC', e.message); process.exit(1) });
