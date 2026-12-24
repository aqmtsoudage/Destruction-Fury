// Feu et fumée d'une épave (web) : l'image avance-t-elle à chaque pas, compteur d'images par seconde caché puis affiché ?
// node tools/regression/fx_flow_web.js [q=0..3] [n=60] [docs=/chemin/docs] [index=/chemin/index.html] [three=/chemin/three.min.js] [browser=/chemin/chrome]
// Une épave brûle depuis 8 s, la boucle du jeu avance à pas fixe (1/60 s), seules les flammes et la fumée sont dessinées.
// Échec (code 1) : une image identique à la précédente, un saut de plus de trois fois l'écart médian, un compteur faux ou une erreur de page.
// index : autre index.html servi avec les mêmes fichiers, pour comparer une ancienne version (git show <révision>:docs/index.html).
const fs = require('fs'), path = require('path'), http = require('http');
const { chromium } = require('playwright');
const A = Object.fromEntries(process.argv.slice(2).map(a => a.split('='))), Q = +(A.q || 1), N = +(A.n || 60), DOCS = A.docs || path.join(__dirname, '..', '..', 'docs');
const MIME = { html: 'text/html', json: 'application/json', jpg: 'image/jpeg', png: 'image/png', webp: 'image/webp', js: 'text/javascript' };
// Le rendu logiciel est lent : rien n'est dessiné pendant le chargement, puis la boucle est appelée à la main.
const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]).replace(/^\/$/, '/index.html'); fs.readFile(u === '/index.html' && A.index || path.join(DOCS, u), (e, b) => {
  if (e) { r.writeHead(404); r.end(); return }
  if (u === '/index.html') b = Buffer.from(b.toString().replace('newMatch(true);requestAnimationFrame(loop);', 'window.__draw=renderer.render;renderer.render=()=>{};renderer.compile=()=>{};window.__ev=s=>eval(s);newMatch(true);requestAnimationFrame(loop);')
    .replace('function loop(now){requestAnimationFrame(loop);', 'function loop(now){if(!window.__man)requestAnimationFrame(loop);'));
  r.writeHead(200, { 'Content-Type': MIME[u.split('.').pop()] || 'application/octet-stream' }); r.end(b) }) });

// Exécuté dans la page, avec accès aux variables du jeu.
async function essai(n) {
  window.__man = true; await new Promise(r => setTimeout(r, 60));
  const W = 320, H = 160, F = 45, sc = H / (2 * Math.tan(F * Math.PI / 360)), rt = new THREE.WebGLRenderTarget(W, H), px = new Uint8Array(W * H * 4), cm = new THREE.PerspectiveCamera(F, W / H, .1, 200), P = [PSY.fire, PSY.smoke];
  const w = cars.find(c => !c.isP); let t = performance.now() + 50, on = false, img = []; state = 'play'; renderer.shadowMap.autoUpdate = false; scene.background = null; cm.layers.set(5); for (const p of P) p.o.layers.set(5);
  for (const c of cars) { c.hold = true; if (c !== w) c.emit = () => { } }
  renderer.render = s => { if (!on) return; const v = PVP.value.clone(), k = P.map(p => p.mat.uniforms.scale.value); PVP.value.set(W, H); for (const p of P) p.mat.uniforms.scale.value = sc;
    cm.position.set(w.x + 9, w.y + 3.4, w.z + 2); cm.lookAt(w.x, w.y + 2.6, w.z); cm.updateMatrixWorld(); renderer.setRenderTarget(rt); renderer.setClearColor(0x808080, 1); renderer.clear(); window.__draw.call(renderer, s, cm);
    renderer.readRenderTargetPixels(rt, 0, 0, W, H, px); renderer.setRenderTarget(null); PVP.value.copy(v); P.forEach((p, i) => p.mat.uniforms.scale.value = k[i]); img.push(px.slice()) };
  w.die(); for (let i = 0; i < 480; i++) loop(t += 1000 / 60);
  const out = []; for (const fps of [false, true]) {
    fpsSet(fps); img = []; on = true; for (let i = 0; i <= n; i++) loop(t += 1000 / 60); on = false;
    const d = img.slice(1).map((a, i) => { let s = 0; const b = img[i]; for (let k = 0; k < a.length; k++) s += Math.abs(a[k] - b[k]); return s / (W * H * 3) }), o = [...d].sort((a, b) => a - b);
    out.push({ fps, fige: d.filter(x => x < 1e-6).length, med: o[o.length >> 1], max: o[o.length - 1], txt: $('fpsB').textContent }) }
  fpsSet(false); return out }

(async () => {
  await new Promise(r => srv.listen(0, r));
  const br = await chromium.launch({ ...(A.browser ? { executablePath: A.browser } : {}), args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const pg = await (await br.newContext({ viewport: { width: 640, height: 300 }, hasTouch: true, isMobile: true })).newPage(); let bad = 0;
  await pg.route(/^(?!http:\/\/127).*/, r => r.abort()); if (A.three) await pg.route('**/three.min.js', r => r.fulfill({ path: A.three, contentType: 'text/javascript' }));
  pg.on('pageerror', e => { bad++; console.log('FEU erreur de page', e.message) });
  await pg.addInitScript(q => { localStorage.setItem('bf_qset', JSON.stringify({ mat: q, sh: 0, rf: 0, gr: 0, cr: 0, dc: 0, li: 0, tx: 0 })); localStorage.setItem('bf_arena', '0'); localStorage.setItem('bf_night', 'false') }, Q);
  await pg.goto('http://127.0.0.1:' + srv.address().port + '/?mob=1', { timeout: 90000 });
  const ev = (fn, arg) => pg.evaluate(([f, a]) => window.__ev('(' + f + ')')(a), [fn.toString(), arg]);
  await pg.waitForFunction(() => window.__ev && window.__ev('cars.length>0&&state!=="load"'), null, { timeout: 90000 });
  await ev(() => { pType = 'ht'; startGame(); return 0 }); await pg.waitForFunction(() => window.__ev('state==="count"||state==="play"'), null, { timeout: 90000 });
  for (const r of await ev(essai, N)) { const ko = r.fige > 0 || !(r.max < r.med * 3) || (r.fps && !/· 2 dessins ·/.test(r.txt)); if (ko) bad++;
    console.log(`FEU q${Q} compteur ${r.fps ? 'affiché' : 'caché  '} : ${r.fige} image(s) figée(s) sur ${N}, écart médian ${r.med.toFixed(3)}, maximal ${r.max.toFixed(3)}${r.fps ? ', « ' + r.txt + ' »' : ''} ${ko ? 'ÉCHEC' : 'OK'}`) }
  console.log(bad ? `FEU ${bad} échec(s)` : 'FEU OK'); await br.close(); srv.close(); process.exit(bad ? 1 : 0);
})().catch(e => { console.log(String(e.stack).slice(0, 900)); process.exit(1) });
