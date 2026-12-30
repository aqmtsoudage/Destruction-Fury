// Lots de dessin des voitures (web) : à chaque stade de dégâts, la même image avec et sans lots, comparée point par point.
// node tools/regression/lots_web.js [ids=ht,ra|all] [q=0..3] [arena=0..7] [fury=1] [vues=2] [mob=0] [seuil=24] [max=3] [size=320x200]
//   [neige=0 à 1 : neige sur la carrosserie, avec arena=9] [out=/dossier] [docs=/chemin/docs] [three=/chemin/three.min.js] [browser=/chemin/chrome]
// Une ligne par véhicule et par état : dessins de la voiture (sans les débris au sol) sans→avec lots, puis par vue « points au-dessus du seuil/écart maximal ».
// La version de loin, l'ombre allégée du téléphone et la version d'épave sont coupées ici (elles changent l'image) : seul le regroupement est comparé.
// Un état compte comme écart au-delà de « max » points ; ses deux images sont écrites si out est donné. Code de sortie 1 si écart.
const fs = require('fs'), path = require('path'), http = require('http');
const { chromium } = require('playwright');
const A = Object.fromEntries(process.argv.slice(2).map(a => a.split('=')));
const [W, H] = (A.size || '320x200').split('x').map(Number), DOCS = A.docs || path.join(__dirname, '..', '..', 'docs'), MAXP = +(A.max || 3);
const MIME = { html: 'text/html', json: 'application/json', jpg: 'image/jpeg', png: 'image/png', webp: 'image/webp', js: 'text/javascript' };
const QP = [{ mat: 0, res: 60, sh: 1, rf: 0, gr: 0, cr: 40, dc: 40, pt: 50, li: 0, tx: 0, lod: 3 }, { mat: 1, res: 100, sh: 3, rf: 0, gr: 0, cr: 80, dc: 70, pt: 75, li: 0, tx: 1, lod: 2 },
  { mat: 2, res: 100, sh: 5, rf: 1, gr: 70, cr: 100, dc: 100, pt: 100, li: 2, tx: 2, lod: 2 }, { mat: 3, res: 100, sh: 5, rf: 2, gr: 100, cr: 100, dc: 100, pt: 100, li: 2, tx: 3, lod: 1 }];
if (A.out) fs.mkdirSync(A.out, { recursive: true });
// Le rendu logiciel est lent : la boucle du jeu tourne, l'image n'est dessinée que pour les mesures.
const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]).replace(/^\/$/, '/index.html'); fs.readFile(path.join(DOCS, u), (e, b) => {
  if (e) { r.writeHead(404); r.end(); return }
  if (u === '/index.html') b = Buffer.from(b.toString().replace('newMatch(true);requestAnimationFrame(loop);', '{const r=renderer.render.bind(renderer);renderer.render=(s,c)=>{if(window.__draw)r(s,c)};renderer.compile=()=>{}}newMatch(true);requestAnimationFrame(loop);window.__ev=s=>eval(s);'));
  r.writeHead(200, { 'Content-Type': MIME[u.split('.').pop()] || 'application/octet-stream' }); r.end(b) }) });

// Exécuté dans la page, avec accès aux variables du jeu.
function essai([id, fury, vues, seuil, maxp, neige]) {
  LOTK.cuq = 1e9; // bosses recalculées d'un bloc : en jeu elles le sont par tranches, quelques images après le choc
  LOTK.omb = LOTK.ep = false; if (neige) SNU.value = neige;
  let sd = 1234; const rn = Math.random; Math.random = () => { sd = (sd * 16807) % 2147483647; return sd / 2147483647 };
  const out = [], g = renderer.getContext();
  const lots = v => { LOTK.on = v; for (const l of LOTS) if (l.c.root.parent) l.show(v && !(l.c.ck && l.c.ck.on)) };
  const img = () => { const o0 = renderer.renderBufferDirect; let n = 0;
    renderer.renderBufferDirect = function (ca, sc, ge, m, o, gr) { if (ca === camera && window.__c) { let r = o; while (r && r !== window.__c.root) r = r.parent; if (r) n++ } return o0.call(this, ca, sc, ge, m, o, gr) };
    window.__draw = true; renderer.render(scene, camera); window.__draw = false; renderer.renderBufferDirect = o0;
    const w = g.drawingBufferWidth, h = g.drawingBufferHeight, px = new Uint8Array(w * h * 4); g.readPixels(0, 0, w, h, g.RGBA, g.UNSIGNED_BYTE, px); return { n, w, h, px, err: g.getError() } };
  const png = q => { const c = document.createElement('canvas'); c.width = q.w; c.height = q.h; const x = c.getContext('2d'), d = x.createImageData(q.w, q.h);
    for (let y = 0; y < q.h; y++) d.data.set(q.px.subarray((q.h - 1 - y) * q.w * 4, (q.h - y) * q.w * 4), y * q.w * 4); for (let i = 3; i < d.data.length; i += 4) d.data[i] = 255; x.putImageData(d, 0, 0); return c.toDataURL('image/png').split(',')[1] };
  try {
    for (const o of scene.children) if (!o.isLight && !cars.some(c => c.root === o)) o.visible = false; for (const c of cars) c.root.visible = false;
    if (window.__c) { carDrop(window.__c); cars.splice(cars.indexOf(window.__c), 1) }
    const c = window.__c = new Car(id, { name: 'x', liv: mkLiv(!!fury, 0xc03020), fury: !!fury, num: 7, cargo: 0xd2cab6, kit: fury ? ITEMS.fury.map(i => i.id) : null }); cars.push(c);
    c.lot.lod = function () { const f = this.far; this.far = false; Lot.prototype.lod.call(this, null); this.far = f };
    c.x = 0; c.z = 0; c.h = .6; c.y = c.gP = hgt(0, 0); c.hold = true; focusCar = c;
    const tick = (n, dt) => { for (let i = 0; i < n; i++) { simT += dt; c.vis(dt) } };
    const cmp = tag => { const e = { tag, sans: 0, avec: 0, v: [], bad: 0, im: null };
      for (let v = 0; v < vues; v++) { const a = [.7, 2.6, 4.2, 5.6][v], d = c.L * .75 + 1.6; camera.position.set(Math.sin(a) * d, c.y + 1.9, Math.cos(a) * d); camera.lookAt(0, c.y + .8, 0); camera.updateMatrixWorld(); wheelLod(c, camera);
        lots(true); const p = img(); lots(false); const q = img(); lots(true); let n = 0, mx = 0;
        for (let i = 0; i < p.px.length; i += 4) { const k = Math.max(Math.abs(p.px[i] - q.px[i]), Math.abs(p.px[i + 1] - q.px[i + 1]), Math.abs(p.px[i + 2] - q.px[i + 2])); if (k > seuil) n++; if (k > mx) mx = k }
        e.sans = q.n; e.avec = p.n; e.v.push(n + '/' + mx + (p.err || q.err ? ' GL ' + p.err + ',' + q.err : '')); if (n > maxp && n > e.bad) { e.bad = n; e.im = [png(p), png(q)] } } out.push(e) };
    const refait = () => { for (let r = 0; r < 14 && (r < 1 || c.lot.dirt || !c.lot.far); r++) { simT += 2; let k = 0; do { lotUpd() } while (LOTK.job && k++ < 5000) } };
    const choc = (n, E) => { for (let i = 0; i < n; i++) { const a = Math.random() * 6.283, [x, , z] = c.w2(Math.sin(a) * c.W / 2, 0, Math.cos(a) * c.L / 2), nx = c.x - x, nz = c.z - z, l = Math.hypot(nx, nz); c.hurt(x, z, nx / l, nz / l, E, null, false, c.m * 6); tick(4, 1 / 60) } };
    tick(3, 1 / 60); img(); cmp('neuve'); choc(3, 60000); cmp('léger'); refait(); cmp('léger refait'); choc(3, 180000); cmp('moyen'); c.vx = 9; tick(20, 1 / 60); cmp('moyen roule'); refait(); cmp('moyen refait');
    choc(4, 400000); cmp('fort'); for (const k of [0, 3]) if (!c.lost[k]) c.tire(k, 2); if (!c.lost[1]) c.loseWheel(1, 1, 0, 6); tick(5, 1 / 60); cmp('roues'); if (c.alive) { c.hp = 0; c.die() } tick(60, 1 / 6); refait(); cmp('épave refaite');
  } finally { Math.random = rn } return out
}

(async () => {
  await new Promise(r => srv.listen(0, r));
  const br = await chromium.launch({ ...(A.browser ? { executablePath: A.browser } : {}), args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const pg = await (await br.newContext({ viewport: { width: W, height: H }, hasTouch: true, isMobile: true })).newPage(); let err = 0, bad = 0, tot = 0;
  await pg.route(/^(?!http:\/\/127).*/, r => r.abort()); if (A.three) await pg.route('**/three.min.js', r => r.fulfill({ path: A.three, contentType: 'text/javascript' }));
  pg.on('pageerror', e => { err++; console.log('LOTS erreur de page', e.message) });
  await pg.addInitScript(([s, k]) => { localStorage.setItem('bf_qset', JSON.stringify(s)); localStorage.setItem('bf_arena', k); localStorage.setItem('bf_night', 'false'); localStorage.setItem('bf_wx', '"clear"') }, [QP[+(A.q || 1)], A.arena || '0']);
  await pg.goto('http://127.0.0.1:' + srv.address().port + (A.mob === '0' ? '/' : '/?mob=1'), { timeout: 120000 });
  const ev = (fn, arg) => pg.evaluate(([f, a]) => window.__ev('(' + f + ')')(a), [fn.toString(), arg]);
  await pg.waitForFunction(() => window.__ev && window.__ev('cars.length>0&&state!=="load"'), null, { timeout: 120000 });
  await ev(() => Promise.all([VEHP, CKP]).then(() => { pType = 'ht'; startGame(); return 0 }));
  await pg.waitForFunction(() => window.__ev('state==="count"||state==="play"'), null, { timeout: 60000 }); await ev(() => { state = 'pause'; return 0 });
  const ids = !A.ids || A.ids === 'all' ? await ev(() => Object.keys(TYPES)) : A.ids.split(',');
  for (const id of ids) {
    await ev(id => vehNeed([id]).then(() => 0), id);     // modèles chargés à la demande
    const r = await ev(essai, [id, A.fury ? 1 : 0, +(A.vues || 2), +(A.seuil || 24), MAXP, +(A.neige || 0)]);
    console.log('LOTS ' + id + ' | ' + r.map(e => `${e.tag} ${e.sans}→${e.avec} ${e.v.join(' ')}`).join(' | '));
    for (const e of r) { tot++; if (e.bad) { bad++; if (A.out) e.im.forEach((d, k) => fs.writeFileSync(path.join(A.out, `${id}_${e.tag.replace(/\W+/g, '')}_${k ? 'sans' : 'avec'}.png`), Buffer.from(d, 'base64'))) } }
  }
  console.log(`LOTS FIN véhicules=${ids.length} etats=${tot} ecarts=${bad} erreurs=${err}`);
  await br.close(); srv.close(); process.exit(bad || err ? 1 : 0);
})().catch(e => { console.log(String(e.stack).slice(0, 900)); process.exit(1) });
