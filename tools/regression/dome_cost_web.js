// Coût de rendu du Dôme dans le jeu web, scène figée (pendant statique de dome_shots_web.js).
// La partie est mise en pause dès le départ et les voitures sont retirées de la scène (le tirage des adversaires
// change d'un chargement à l'autre) : mêmes objets et mêmes caméras à chaque lancement, ce que le banc en mouvement
// ne garantit pas. Pour chaque vue, temps réel par image (médiane de 16 images, rendu terminé par un readPixels)
// avec la scène, puis sans le sol, puis sans les gradins ni le public ; la différence donne la part de chacun.
// Rendu logiciel : seuls les écarts entre deux versions comptent.
// Usage (racine du projet ; Chromium et Playwright installés, three r128 local) :
//   THREE_JS=/chemin/three.min.js node tools/regression/dome_cost_web.js <qualité 0-3> <étiquette> [arène] [dossier de captures]
// Sortie : une ligne « COUT web … » par vue, et une capture par vue si un dossier est donné.
const { chromium } = require('playwright');
const fs = require('fs');
const http = require('http');
const path = require('path');
const [q, tag] = [+process.argv[2], process.argv[3]];
const arn = +(process.argv[4] || 3), out = process.argv[5] || '';
const QP = [{mat:0,res:60,sh:1,rf:0,gr:0,cr:40,dc:40,pt:50,li:0,tx:0,lod:3},{mat:1,res:100,sh:3,rf:0,gr:0,cr:80,dc:70,pt:75,li:0,tx:1,lod:2},
  {mat:2,res:100,sh:5,rf:1,gr:70,cr:100,dc:100,pt:100,li:2,tx:2,lod:2},{mat:3,res:100,sh:5,rf:2,gr:100,cr:100,dc:100,pt:100,li:2,tx:3,lod:1}];
const root = path.join(__dirname, '..', '..', 'docs');
const TYPES = {'.html':'text/html','.js':'text/javascript','.json':'application/json','.jpg':'image/jpeg','.png':'image/png','.webp':'image/webp','.gz':'application/octet-stream','.mp3':'audio/mpeg','.ogg':'audio/ogg','.svg':'image/svg+xml'};
const srv = http.createServer((rq, rs) => {
  const f = path.join(root, decodeURIComponent(rq.url.split('?')[0]).replace(/^\/$/, '/index.html'));
  if (!f.startsWith(root) || !fs.existsSync(f)) { rs.writeHead(404); return rs.end(); }
  rs.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(rs);
});
// Vues : poursuite du départ (caméra du jeu), piste (à hauteur d'homme, le long des lignes creusées), rasante
// (0,5 m du sol, en travers d'une ligne), mobilier (bottes et plots), tribune (vers les gradins).
const VIEWS = { poursuite: null, piste: [0, 1.7, -34, 0, 0, 0], rasante: [33, .5, 3, 34.6, 0, 0], mobilier: [-37, 2.2, 15, -29, .3, 8.4], tribune: [0, 3, 0, 60, 9, 30] };
(async () => {
  await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const ctx = await b.newContext({ viewport: { width: 1280, height: 720 } });
  await ctx.addInitScript(([qs, arn]) => {
    const set = (k, v) => localStorage.setItem('bf_' + k, JSON.stringify(v));
    set('qset', qs); set('arena', arn); set('mode', 'classic'); set('night', false); set('wx', 'clear'); set('cam', 0); set('opp', 7); set('type', 'x4');
    let s = 4242; Math.random = () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
    let vt = 0; window.__frames = 0; window.__ft = [];
    const px = new Uint8Array(4);
    window.requestAnimationFrame = cb => setTimeout(() => { const t0 = performance.now(); vt += 1000 / 60; cb(vt);
      if (window.__sync) { const g = window.__derby.renderer.getContext(); g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, px); }
      window.__ft.push(performance.now() - t0); window.__frames++; }, 0);
  }, [QP[q], arn]);
  const p = await ctx.newPage();
  const errs = [];
  p.on('pageerror', e => errs.push('PAGEERROR ' + e.message));
  p.on('console', m => { if (m.type() === 'error' && !/fonts|ERR_FAILED/.test(m.text())) errs.push(m.text().slice(0, 200)); });
  await p.route('**/*', r => {
    const u = r.request().url();
    if (u.includes('three.min.js')) return r.fulfill({ body: fs.readFileSync(process.env.THREE_JS), contentType: 'application/javascript' });
    if (!u.startsWith('http://127.0.0.1')) return r.abort();
    r.continue();
  });
  await p.goto(`http://127.0.0.1:${srv.address().port}/index.html${q === 0 ? '?mob=1' : ''}`);
  await p.waitForFunction("document.getElementById('ld').hidden && !document.getElementById('go').disabled", null, { timeout: 1800000, polling: 500 });
  await p.evaluate(() => window.__derby.startGame());
  await p.waitForFunction("window.__derby.state==='play'", null, { timeout: 1800000, polling: 200 });
  const frames = n => p.evaluate(n => new Promise(r => { const f0 = window.__frames, w = () => window.__frames >= f0 + n ? r() : setTimeout(w, 20); w(); }), n);
  await frames(20);                                        // la résolution adaptative se pose
  // Pause : la boucle continue de dessiner, la physique et les particules s'arrêtent.
  const info = await p.evaluate(() => { const D = window.__derby; D.state = 'pause'; window.__sync = true; for (const c of D.cars) if (c.root && c.root.parent) c.root.parent.remove(c.root);
    const sc = D.sky.parent, G = { sol: [], gradins: [] }, bb = new THREE.Box3();
    sc.traverse(o => { if (!o.isMesh || !o.visible) return; if (o.geometry && o.geometry.attributes && o.geometry.attributes.aTar) { G.sol.push(o); return; }
      bb.setFromObject(o); if (o.isInstancedMesh && o.count) { const m = new THREE.Matrix4(); o.getMatrixAt(0, m); bb.applyMatrix4(m); }
      const c = bb.getCenter(new THREE.Vector3()); if (bb.min.y > 2.5 && bb.max.y < 60 && Math.max(Math.abs(c.x), Math.abs(c.z)) < 200) G.gradins.push(o); });
    window.__G = G; const r = D.renderer; return [r.getPixelRatio(), r.domElement.width, r.domElement.height, G.sol.length, G.gradins.length, r.info.render.calls, r.info.render.triangles]; });
  console.log(`COUT web ${tag} q${q} arène ${arn} · tampon ${info[1]} x ${info[2]} (rapport ${info[0]}) · sol ${info[3]} maillage(s) · au-dessus de 2,5 m ${info[4]} maillages · ${info[5]} commandes de dessin · ${info[6]} triangles`);
  const med = async n => { await frames(4); const f0 = await p.evaluate(() => window.__ft.length); await frames(n);
    const a = (await p.evaluate(f0 => window.__ft.slice(f0), f0)).sort((x, y) => x - y); return a[a.length >> 1]; };
  const vis = (g, on) => p.evaluate(([g, on]) => { for (const o of window.__G[g]) o.visible = on; }, [g, on]);
  for (const v in VIEWS) {
    await p.evaluate(c => { window.__derby.DBG.cam = c; }, VIEWS[v]);
    const all = await med(16);
    if (out) { await p.evaluate(() => { const c = document.querySelector('canvas'); window.__hid = []; for (const e of document.querySelectorAll('body *')) if (e !== c && !e.contains(c) && getComputedStyle(e).visibility !== 'hidden') { window.__hid.push(e); e.style.visibility = 'hidden'; } });
      await p.screenshot({ path: `${out}/cout_${tag}_q${q}_${v}.png` }); await p.evaluate(() => { for (const e of window.__hid) e.style.visibility = ''; }); }
    await vis('sol', false); const ns = await med(16); await vis('sol', true);
    await vis('gradins', false); const ng = await med(16); await vis('gradins', true);
    console.log(`COUT web ${tag} q${q} ${v} : image ${all.toFixed(1)} ms · sol ${(all - ns).toFixed(1)} ms · au-dessus de 2,5 m ${(all - ng).toFixed(1)} ms · reste ${(ns + ng - all).toFixed(1)} ms`);
  }
  console.log(`COUT web ${tag} q${q} erreurs ${errs.length}`);
  for (const e of errs.slice(0, 5)) console.log('  ', e);
  await b.close(); srv.close();
})();
