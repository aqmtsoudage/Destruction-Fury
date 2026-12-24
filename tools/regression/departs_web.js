// Places de départ au hasard (web) : tirages dans la vraie page, sans dessin. Mêmes contrôles que departs.gd.
// node tools/regression/departs_web.js [arene=0,5] [n=200 : tirages par arène et par mode] [out=/tmp/departs.json : points tirés]
//   [docs=/chemin/docs] [three=/chemin/three.min.js] [browser=/chemin/chrome]
// Chaque tirage : à 4 m au moins de tout mur ou obstacle, voitures à 9 m au moins, place reliée au circuit de l'IA, jamais la grille de secours.
// Ensemble : le joueur part de partout (quatre quarts de l'arène, 15 à 40 % chacun ; dans les bois, que la rivière coupe en deux, 10 à 42 %). Match réel : pendant le décompte, personne ne bouge ni ne prend de dégât.
// En ligne : tous prennent les places de l'hôte ; reçues abîmées ou absentes, la grille prévue. Trente secondes. Code de sortie 1 au premier écart.
const fs = require('fs'), path = require('path'), http = require('http');
const { chromium } = require('playwright');
const A = Object.fromEntries(process.argv.slice(2).map(a => { const i = a.indexOf('='); return [a.slice(0, i), a.slice(i + 1)]; }));
const DOCS = A.docs || path.join(__dirname, '..', '..', 'docs'), LIST = (A.arene || '0,1,2,3,5,6,7,8,9,10,11,12').split(',').map(Number);
const MIME = { html: 'text/html', json: 'application/json', jpg: 'image/jpeg', png: 'image/png', webp: 'image/webp', js: 'text/javascript' };
const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]).replace(/^\/$/, '/index.html'); fs.readFile(path.join(DOCS, u), (e, b) => {
  if (e) { r.writeHead(404); r.end(); return }
  if (u === '/index.html') b = Buffer.from(b.toString().replace('newMatch(true);requestAnimationFrame(loop);', 'renderer.render=()=>{};renderer.compile=()=>{};window.__ev=s=>eval(s);'));
  r.writeHead(200, { 'Content-Type': MIME[u.split('.').pop()] || 'application/octet-stream' }); r.end(b) }) });

// Exécuté dans la page, avec accès aux variables du jeu.
async function essai(N) {
  const ko = [], pts = [], W = CLX * 2 + 1, seen = new Uint8Array(CLG.length), key = (x, z) => (Math.round(z) + CLZ) * W + Math.round(x) + CLX, todo = [key(RNG[0][0][0], RNG[0][0][1])];
  seen[todo[0]] = 1; while (todo.length) { const k = todo.pop(); for (const q of [k - 1, k + 1, k - W, k + W]) if (q >= 0 && q < seen.length && !seen[q] && CLG[q] > 1.8) { seen[q] = 1; todo.push(q) } }
  const grid = gridSp; let ms = 0, worst = 1e9, near = 1e9; const quart = [0, 0, 0, 0];
  for (const m of ['classic', 'nawak']) { mode = m; for (const n of [2, 8, MAXC]) for (let t = 0; t < N / 2; t++) {
    const t0 = performance.now(), P = starts(n); ms = Math.max(ms, performance.now() - t0);
    if (P.length !== n || JSON.stringify(P[0]) === JSON.stringify(grid(0, n))) { ko.push(`grille de secours pour ${n} voitures`); continue }
    P.forEach((p, i) => { const d = Math.min(-adf(p[0], p[1]), ...OBST.map(o => Math.hypot(o[0] - p[0], o[1] - p[1]) - o[2])); worst = Math.min(worst, d);
      if (!seen[key(p[0], p[1])]) ko.push(`place coupée du reste : ${p}`); for (const q of P.slice(0, i)) near = Math.min(near, Math.hypot(p[0] - q[0], p[1] - q[1])) });
    quart[(P[0][0] > 0 ? 1 : 0) + (P[0][1] > 0 ? 2 : 0)]++; pts.push(P[0]) } }
  if (worst < 4) ko.push(`place à ${worst.toFixed(1)} m d'un mur ou d'un obstacle`); if (near < 9) ko.push(`deux voitures à ${near.toFixed(1)} m`);
  const q = quart.map(v => Math.round(v / pts.length * 100)); if (pts.length >= 200 && (Math.min(...q) < (ARN === 11 ? 10 : 15) || Math.max(...q) > (ARN === 11 ? 42 : 40))) ko.push(`joueur mal réparti : ${q}`);
  mode = 'classic'; await vehNeed(Object.keys(TYPES)); let mv = 0; if (typeof Lot !== 'undefined') { Lot.prototype.now = function () { return this }; Lot.prototype.make = function* () {} } Car.prototype.supBuild = () => {};
  for (let g = 0; g < 4; g++) { state = 'menu'; newMatch(false); const o = cars.map(c => [c.x, c.z]); for (let i = 0; i < 360; i++) phys(H); cars.forEach((c, i) => { mv = Math.max(mv, Math.hypot(c.x - o[i][0], c.z - o[i][1])); if (c.hp < 100) ko.push(`${c.T.id} abîmé avant le départ`) }) }
  if (mv > .5) ko.push(`une voiture a bougé de ${mv.toFixed(2)} m pendant le décompte`);
  const ids = admIds(), sp = starts(4), g = { pl: ['moi'], bt: [0, 1, 2].map(() => ({ t: ids[0], n: 'b', c: 1 })) }, at = s => { NET.me = 'moi'; pType = ids[0]; netMatch({ ...g, sp: s }); return cars.map(c => [c.x, c.z, c.h]) }, same = (a, b) => a.every((p, i) => p.every((v, k) => Math.abs(v - b[i][k]) < .01)), G = [0, 1, 2, 3].map(i => grid(i, 4));
  if (!same(at(sp), sp)) ko.push('en ligne : places de l\'hôte non suivies'); for (const bad of [undefined, sp.slice(1), [[1e6, 0, 0], ...sp.slice(1)], 'x', [null, null, null, null]]) if (!same(at(bad), G)) ko.push('en ligne : places invalides acceptées');
  return { ko, pts, txt: `mur ${worst.toFixed(1)} m, écart ${near.toFixed(1)} m, quarts ${q.join('/')} %, tirage ${ms.toFixed(1)} ms au plus, mouvement ${mv.toFixed(2)} m` };
}

(async () => {
  await new Promise(r => srv.listen(0, r)); let bad = 0; const out = {}, L = LIST.slice();
  const br = await chromium.launch({ executablePath: A.browser || undefined, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  await Promise.all([0, 1, 2, 3].map(async () => { while (L.length) {
    const a = L.shift(), cx = await br.newContext({ viewport: { width: 320, height: 200 } }), pg = await cx.newPage(), err = [];
    pg.on('pageerror', e => err.push('erreur de page : ' + e.message)); await pg.route(/^(?!http:\/\/127).*/, r => r.abort());
    if (A.three) await pg.route('**/three.min.js', r => r.fulfill({ path: A.three, contentType: 'text/javascript' }));
    await pg.addInitScript(a => { const L = (k, v) => localStorage.setItem('bf_' + k, JSON.stringify(v)); L('qset', { mat: 0, res: 40, sh: 0, rf: 0, gr: 0, cr: 0, dc: 0, pt: 20, li: 0, tx: 0, lod: 3 }); L('arena', a); L('wx', 'clear'); L('mode', 'classic') }, a);
    await pg.goto('http://127.0.0.1:' + srv.address().port + '/?mob=1', { timeout: 90000 }); await pg.waitForFunction(() => window.__ev, null, { timeout: 90000 });
    const r = await pg.evaluate(([f, n]) => window.__ev('(' + f + ')')(n), [essai.toString(), +(A.n || 200)]); const ko = err.concat(r.ko); out[a] = r.pts; bad += ko.length;
    console.log(`arène ${String(a).padStart(2)} : ${r.txt}`); for (const l of [...new Set(ko)].slice(0, 6)) console.log('ECART arène', a, ':', l); await cx.close();
  } }));
  if (A.out) fs.writeFileSync(A.out, JSON.stringify(out));
  console.log(`DEPARTS WEB ${bad ? 'ECHEC' : 'OK'} : ${LIST.length} arènes, ${bad} écart(s)`); await br.close(); srv.close(); process.exit(bad ? 1 : 0);
})().catch(e => { console.log('ECHEC', e.message); process.exit(1) });
