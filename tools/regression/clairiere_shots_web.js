// Captures de comparaison de la Clairière dans le jeu web (pendant de clairiere_shots.gd).
// Scénario fixe : huit voitures (x4 joueur), Classique, jour, temps dégagé, Math.random à graine 4242,
// images à pas fixe de 1/60 s (horloge virtuelle), 1280 x 720 ; Low en profil téléphone (?mob=1).
// Quatre vues sans HUD : départ, poursuite après 3 s d'accélération, cockpit une demi-seconde plus tard (caméra posée),
// puis virage à gauche pied au plancher pendant 4 s (poursuite). Mesure le chargement (page → partie), le temps réel
// par image (90 images en ligne droite, 240 en virage) et les à-coups (images de plus de deux fois la médiane).
// Usage (racine du projet ; Chromium et Playwright installés, three r128 local) :
//   THREE_JS=/chemin/three.min.js node tools/regression/clairiere_shots_web.js <qualité 0-3> <dossier> <étiquette>
const { chromium } = require('playwright');
const fs = require('fs');
const http = require('http');
const path = require('path');
const [q, out, tag] = [+process.argv[2], process.argv[3], process.argv[4]];
const QP = [{mat:0,res:60,sh:1,rf:0,gr:0,cr:40,dc:40,pt:50,li:0,tx:0,lod:3},{mat:1,res:100,sh:3,rf:0,gr:0,cr:80,dc:70,pt:75,li:0,tx:1,lod:2},
  {mat:2,res:100,sh:5,rf:1,gr:70,cr:100,dc:100,pt:100,li:2,tx:2,lod:2},{mat:3,res:100,sh:5,rf:2,gr:100,cr:100,dc:100,pt:100,li:2,tx:3,lod:1}];
const root = path.join(__dirname, '..', '..', 'docs');
const TYPES = {'.html':'text/html','.js':'text/javascript','.json':'application/json','.jpg':'image/jpeg','.png':'image/png','.webp':'image/webp','.gz':'application/octet-stream','.mp3':'audio/mpeg','.ogg':'audio/ogg','.svg':'image/svg+xml'};
const srv = http.createServer((rq, rs) => {
  const f = path.join(root, decodeURIComponent(rq.url.split('?')[0]).replace(/^\/$/, '/index.html'));
  if (!f.startsWith(root) || !fs.existsSync(f)) { rs.writeHead(404); return rs.end(); }
  rs.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(rs);
});
(async () => {
  await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const ctx = await b.newContext({ viewport: { width: 1280, height: 720 } });
  await ctx.addInitScript(([qs]) => {
    const set = (k, v) => localStorage.setItem('bf_' + k, JSON.stringify(v));
    set('qset', qs); set('arena', 1); set('mode', 'classic'); set('night', false); set('wx', 'clear'); set('cam', 0); set('opp', 7); set('type', 'x4');
    let s = 4242; Math.random = () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
    let vt = 0; window.__frames = 0; window.__ft = [];
    let last = performance.now();
    window.requestAnimationFrame = cb => setTimeout(() => { const n = performance.now(); window.__ft.push(n - last); last = n; window.__frames++; vt += 1000 / 60; cb(vt); }, 0);
  }, [QP[q]]);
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
  const t0 = Date.now();
  await p.goto(`http://127.0.0.1:${srv.address().port}/index.html${q === 0 ? '?mob=1' : ''}`);
  await p.waitForFunction("document.getElementById('ld').hidden && !document.getElementById('go').disabled", null, { timeout: 1800000, polling: 500 });
  await p.evaluate(() => window.__derby.startGame());
  await p.waitForFunction("window.__derby.state==='play'", null, { timeout: 1800000, polling: 200 });
  const load = (Date.now() - t0) / 1000;
  const frames = n => p.evaluate(n => new Promise(r => { const f0 = window.__frames, w = () => window.__frames >= f0 + n ? r() : setTimeout(w, 20); w(); }), n);
  const shot = async name => {
    await frames(2);
    await p.evaluate(() => { const c = document.querySelector('canvas'); window.__hid = []; for (const e of document.querySelectorAll('body *')) if (e !== c && !e.contains(c) && getComputedStyle(e).visibility !== 'hidden') { window.__hid.push(e); e.style.visibility = 'hidden'; } });
    await p.screenshot({ path: `${out}/web_${tag}_q${q}_${name}.png` });
    await p.evaluate(() => { for (const e of window.__hid) e.style.visibility = ''; });
    console.log('capture', name);
  };
  await shot('depart');
  await p.keyboard.down('ArrowUp');
  await frames(90);
  const f0 = await p.evaluate(() => window.__ft.length);
  await frames(90);
  await p.keyboard.up('ArrowUp');
  const ft = (await p.evaluate(f0 => window.__ft.slice(f0, f0 + 90), f0)).sort((a, b) => a - b);
  await shot('poursuite');
  for (let i = 0; i < 3; i++) await p.keyboard.press('c');
  await frames(30);
  await shot('cockpit');
  await p.keyboard.press('c');
  await frames(10);
  await p.keyboard.down('ArrowUp');
  await p.keyboard.down('ArrowLeft');
  const f1 = await p.evaluate(() => window.__ft.length);
  await frames(240);
  await p.keyboard.up('ArrowLeft');
  await p.keyboard.up('ArrowUp');
  const tt = (await p.evaluate(f1 => window.__ft.slice(f1, f1 + 240), f1)).sort((a, b) => a - b);
  await shot('virage');
  const mean = ft.reduce((a, v) => a + v, 0) / ft.length;
  console.log(`CLAIRIERE web ${tag} q${q} chargement ${load.toFixed(1)} s · image moyenne ${mean.toFixed(1)} ms · p95 ${ft[Math.floor(ft.length * .95)].toFixed(1)} ms · max ${ft[ft.length - 1].toFixed(1)} ms · erreurs ${errs.length}`);
  const med = tt[tt.length >> 1], tm = tt.reduce((a, v) => a + v, 0) / tt.length;
  console.log(`CLAIRIERE web ${tag} q${q} virage : image moyenne ${tm.toFixed(1)} ms · médiane ${med.toFixed(1)} ms · p95 ${tt[Math.floor(tt.length * .95)].toFixed(1)} ms · max ${tt[tt.length - 1].toFixed(1)} ms · à-coups ${tt.filter(v => v > 2 * med).length}/${tt.length}`);
  for (const e of errs.slice(0, 5)) console.log('  ', e);
  await b.close(); srv.close();
})();
