// Rien ne sort des pots d'échappement (web) : chaque véhicule à l'arrêt, plein gaz, 10 s d'effets, Classique et Fury : aucune fumée ni flamme.
// node tools/regression/echappement_web.js [docs=/chemin/docs] [three=/chemin/three.min.js] [browser=/chemin/chrome]
// Témoin : la même voiture à 5 % de santé doit fumer et brûler. Trente secondes. Code de sortie 1 au premier écart.
const fs = require('fs'), path = require('path'), http = require('http');
const { chromium } = require('playwright');
const A = Object.fromEntries(process.argv.slice(2).map(a => { const i = a.indexOf('='); return [a.slice(0, i), a.slice(i + 1)]; }));
const DOCS = A.docs || path.join(__dirname, '..', '..', 'docs');
const MIME = { html: 'text/html', json: 'application/json', jpg: 'image/jpeg', png: 'image/png', webp: 'image/webp', js: 'text/javascript' };
const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]).replace(/^\/$/, '/index.html'); fs.readFile(path.join(DOCS, u), (e, b) => {
  if (e) { r.writeHead(404); r.end(); return }
  if (u === '/index.html') b = Buffer.from(b.toString().replace('newMatch(true);requestAnimationFrame(loop);', 'renderer.render=()=>{};renderer.compile=()=>{};window.__ev=s=>eval(s);'));
  r.writeHead(200, { 'Content-Type': MIME[u.split('.').pop()] || 'application/octet-stream' }); r.end(b) }) });

// Exécuté dans la page, avec accès aux variables du jeu.
async function essai() {
  const ko = [], ids = Object.keys(TYPES); let n = 0, tem = 0; await vehNeed(ids);
  Lot.prototype.now = function () { return this }; Lot.prototype.make = function* () {}; Car.prototype.supBuild = () => {};
  for (const k of ['smoke', 'fire']) { const f = PSY[k].emit; PSY[k].emit = function () { n++; return f.apply(this, arguments) } }
  for (const m of ['classic', 'fury']) { mode = m; for (const id of ids) {
    const c = new Car(id, { name: 't', liv: mkLiv(m === 'fury', 0x884422), fury: m === 'fury', num: 1, kit: m === 'fury' ? ['blueflame'] : ['pipes'] }); c.x = c.z = 0; c.y = hgt(0, 0);
    const run = () => { n = 0; for (let i = 0; i < 600; i++) { c.load = 1; c.shiftT = i % 60 < 8 ? .1 : 0; c.emit(1 / 60) } return n };
    if (run()) ko.push(`${id} ${m} : ${n} bouffées à l'échappement`); c.hp = 5; tem += run() > 0; scene.remove(c.root) } }
  if (tem !== ids.length * 2) ko.push(`témoin : ${tem} voitures abîmées fument sur ${ids.length * 2}`); return { ko, nb: ids.length };
}

(async () => {
  await new Promise(r => srv.listen(0, r)); const br = await chromium.launch({ executablePath: A.browser || undefined, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const pg = await br.newPage({ viewport: { width: 320, height: 200 } }), err = []; pg.on('pageerror', e => err.push('erreur de page : ' + e.message)); await pg.route(/^(?!http:\/\/127).*/, r => r.abort());
  if (A.three) await pg.route('**/three.min.js', r => r.fulfill({ path: A.three, contentType: 'text/javascript' }));
  await pg.addInitScript(() => { const L = (k, v) => localStorage.setItem('bf_' + k, JSON.stringify(v)); L('qset', { mat: 0, res: 40, sh: 0, rf: 0, gr: 0, cr: 0, dc: 0, pt: 100, fm: 100, li: 0, tx: 0, lod: 3 }); L('arena', 0); L('wx', 'clear') });
  await pg.goto('http://127.0.0.1:' + srv.address().port + '/?mob=1', { timeout: 90000 }); await pg.waitForFunction(() => window.__ev, null, { timeout: 90000 });
  const r = await pg.evaluate(f => window.__ev('(' + f + ')')(), essai.toString()), ko = err.concat(r.ko); for (const l of ko.slice(0, 8)) console.log('ECART', l);
  console.log(`ECHAPPEMENT WEB ${ko.length ? 'ECHEC' : 'OK'} : ${r.nb} véhicules, ${ko.length} écart(s)`); await br.close(); srv.close(); process.exit(ko.length ? 1 : 0);
})().catch(e => { console.log('ECHEC', e.message); process.exit(1) });
