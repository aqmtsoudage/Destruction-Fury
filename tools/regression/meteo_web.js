// Météo et ciel de chaque arène, jeu web : état obtenu selon les réglages du joueur, captures en caméra de jeu, temps d'image.
// Pendant de meteo.gd (mêmes vues, mêmes voitures). Math.random à graine 4242, pas fixe de 1/60 s ; Low en profil téléphone (?mob=1).
// Usage (racine du projet ; Chromium et Playwright installés, three r128 local) :
//   THREE_JS=/chemin/three.min.js [DOCS=/autre/docs] [NUIT=1] [TEMPS=auto|clear|rain|storm|fog] [FIGE=1] [ADV=n] node tools/regression/meteo_web.js <qualité 0-3> <préfixe> <arène> <vues> [images_mesurées] [largeur]
// Vues : celles de meteo.gd ; « - » : l'état seul, sans image (qualité allégée, seuls les matériaux comptent). Temps d'image : SwiftShader, valable en relatif seulement.
const { chromium } = require('playwright');
const fs = require('fs'), http = require('http'), path = require('path');
const [q, prefix, kind, views, nTime, width] = [+process.argv[2], process.argv[3], +process.argv[4], process.argv[5].split(',').filter(v => v && v !== '-'), +(process.argv[6] || 0), +(process.argv[7] || 960)];
const QP = [{mat:0,res:60,sh:1,rf:0,gr:0,cr:40,dc:40,pt:50,li:0,tx:0,lod:3},{mat:1,res:100,sh:3,rf:0,gr:0,cr:80,dc:70,pt:75,li:0,tx:1,lod:2},
  {mat:2,res:100,sh:5,rf:1,gr:70,cr:100,dc:100,pt:100,li:2,tx:2,lod:2},{mat:3,res:100,sh:5,rf:2,gr:100,cr:100,dc:100,pt:100,li:2,tx:3,lod:1}];
const QS = views.length || nTime ? QP[q] : { ...QP[0], mat: QP[q].mat, cr: 0, dc: 0, pt: 0, res: 40 };
// Poses et caméras lues dans meteo.gd : une seule liste pour les deux versions.
const GD = fs.readFileSync(path.join(__dirname, 'meteo.gd'), 'utf8'), PI = Math.PI;
const block = n => { const a = GD.indexOf(`const ${n} := {`); return GD.slice(GD.indexOf('{', a), GD.indexOf('\n}\n', a) + 2); };
const read = n => new Function('PI', 'V', 'return ' + block(n).replace(/Vector3\(/g, 'V('))(PI, (...a) => a);
const POSES = read('POSES')[kind] || {}, CAMS = read('CAMS')[kind] || {};
const root = process.env.DOCS || path.join(__dirname, '..', '..', 'docs');
const TYPES = {'.html':'text/html','.js':'text/javascript','.json':'application/json','.jpg':'image/jpeg','.png':'image/png','.webp':'image/webp','.gz':'application/octet-stream','.svg':'image/svg+xml'};
const srv = http.createServer((rq, rs) => {
  const f = path.join(root, decodeURIComponent(rq.url.split('?')[0]).replace(/^\/$/, '/index.html'));
  if (!f.startsWith(root) || !fs.existsSync(f)) { rs.writeHead(404); return rs.end(); }
  rs.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(rs);
});
(async () => {
  await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const ctx = await b.newContext({ viewport: { width, height: Math.round(width * 9 / 16) } });
  await ctx.addInitScript(([qs, night, wx, arn, opp]) => {
    const set = (k, v) => localStorage.setItem('bf_' + k, JSON.stringify(v));
    set('qset', qs); set('arena', arn); set('mode', 'classic'); set('night', night); set('wx', wx); set('cam', 0); set('opp', opp); set('type', 'jp');
    let s = 4242; Math.random = () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
    let vt = 0, last = performance.now(); window.__frames = 0; window.__ft = [];
    window.requestAnimationFrame = cb => setTimeout(() => { const n = performance.now(); window.__ft.push(n - last); last = n; window.__frames++; vt += 1000 / 60; if (window.__park) window.__park(); if (window.__hook) window.__hook(); cb(vt); }, 0);
  }, [QS, process.env.NUIT === '1', process.env.TEMPS || 'auto', kind, +(process.env.ADV || 7)]);
  const p = await ctx.newPage(), errs = [];
  p.on('pageerror', e => errs.push('PAGEERROR ' + e.message));
  p.on('console', m => { if ((m.type() === 'error' || /^grain/.test(m.text())) && !/fonts|ERR_FAILED/.test(m.text())) errs.push(m.text().slice(0, 300)); });
  await p.route('**/*', r => {
    const u = r.request().url();
    if (u.includes('three.min.js')) return r.fulfill({ body: fs.readFileSync(process.env.THREE_JS || '/tmp/furycheck/three.min.js'), contentType: 'application/javascript' });
    if (!u.startsWith('http://127.0.0.1')) return r.abort();
    r.continue();
  });
  const t0 = Date.now();
  await p.goto(`http://127.0.0.1:${srv.address().port}/index.html${q === 0 ? '?mob=1' : ''}`, { waitUntil: 'commit', timeout: 120000 });
  await p.waitForFunction("document.getElementById('ld').hidden && !document.getElementById('go').disabled", null, { timeout: 600000, polling: 300 });
  await p.evaluate(() => { const R = window.__derby.renderer, r0 = R.render; window.__draw = false; R.render = function (...a) { if (window.__draw) return r0.apply(R, a); }; window.__derby.startGame(); });
  await p.waitForFunction("window.__derby.state==='play'", null, { timeout: 600000, polling: 100 });
  console.log(`CHARGEMENT_S ${((Date.now() - t0) / 1000).toFixed(1)} q=${q}`);
  const s = await p.evaluate(() => { const D = window.__derby, W = D.WX, U = D.sky.material.uniforms, w = document.getElementById('wxi'); const src = k => { const t = U[k] && U[k].value; return t && t.image ? (t.image.src || '').split('/').pop() : '-'; };
    return { nuit: !!D.night, kind: W.kind, c: W.c, r: W.r, f: W.f, wet: W.wet, fixe: W.next > 1e8, ciel: U.uN.value > .5 ? src('tSN') : src('tSD'), texte: w && !w.hidden ? w.textContent : '' }; });
  console.log(`ETAT arene=${kind} nuit=${s.nuit} temps=${s.kind} nuages=${s.c.toFixed(2)} pluie=${s.r.toFixed(2)} brouillard=${s.f.toFixed(2)} mouille=${s.wet.toFixed(2)} fixe=${s.fixe} ciel=${s.ciel} texte=${s.texte}`);
  const frames = n => p.evaluate(n => new Promise(r => { const f0 = window.__frames, w = () => window.__frames >= f0 + n ? r() : setTimeout(w, 4); w(); }), n);
  const shot = async name => {
    await p.evaluate(() => { window.__draw = true; const c = document.getElementById('gl'); window.__hid = []; for (const e of document.querySelectorAll('body *')) if (e !== c && !e.contains(c) && getComputedStyle(e).visibility !== 'hidden') { window.__hid.push(e); e.style.visibility = 'hidden'; } });
    await frames(2);
    await p.screenshot({ path: `${prefix}_${name}.png`, timeout: 180000 });
    await p.evaluate(() => { window.__draw = false; for (const e of window.__hid) e.style.visibility = ''; });
    console.log('CAPTURE', name);
  };
  await p.evaluate(() => {
    const D = window.__derby; for (const c of D.cars) if (c !== D.player) c.hold = true;
    window.__put = (c, x, z, h, v) => { c.x = x; c.z = z; c.y = c.gP = D.hgt(x, z); c.h = h; c.vx = Math.sin(h) * v; c.vz = Math.cos(h) * v; c.vy = 0; c.w = 0; c.pit = c.rl = 0; c.rw = c.pq = 0; };
    window.__pose = (x, z, h, v) => { let n = 0; const sx = Math.sin(h) * v / 60, sz = Math.cos(h) * v / 60; return new Promise(r => { window.__hook = () => { n++; const k = Math.min(0, n - 90); window.__put(D.player, x + sx * k, z + sz * k, h, v); if (n >= 90) { window.__hook = null; r(); } }; }); };
  });
  for (const v of views) {
    if (CAMS[v]) {
      // Caméra libre : le rendu est détourné vers une caméra propre au banc.
      await p.evaluate(([a, c]) => { const D = window.__derby, R = D.renderer, T = window.THREE, cam = new T.PerspectiveCamera(62, innerWidth / innerHeight, .1, 900); cam.position.set(...a); cam.lookAt(...c); cam.updateMatrixWorld(); window.__r1 = R.render; const f = R.render; R.render = function (sc, cm, ...x) { return f.call(R, sc, cm.isPerspectiveCamera && cm.fov > 40 ? cam : cm, ...x); }; }, CAMS[v]);
      await shot(v);
      await p.evaluate(() => { window.__derby.renderer.render = window.__r1; });
      continue;
    }
    if (v !== 'depart') { if (!POSES[v]) { console.log('VUE INCONNUE', v); continue; } await p.evaluate(a => window.__pose(...a), POSES[v]); }
    await shot(v);
  }
  if (nTime) {
    const r = await p.evaluate(async ([n, fige]) => { const D = window.__derby, w = k => new Promise(r => { const f0 = window.__frames, g = () => window.__frames >= f0 + k ? r() : setTimeout(g, 4); g(); }); if (fige) for (const c of D.cars) c.hold = true; window.__draw = true; await w(6); window.__ft.length = 0; await w(n); const a = window.__ft.slice().sort((x, y) => x - y), I = D.renderer.info.render; window.__draw = false; return { moy: a.reduce((x, y) => x + y, 0) / a.length, med: a[a.length >> 1], max: a[a.length - 1], calls: I.calls, tris: I.triangles }; }, [nTime, process.env.FIGE === '1']);
    console.log(`TEMPS_IMAGE_MS q=${q} moyenne ${r.moy.toFixed(0)} mediane ${r.med.toFixed(0)} pire ${r.max.toFixed(0)} appels ${r.calls} triangles ${r.tris}`);
  }
  console.log('ERREURS', errs.length, [...new Set(errs)].slice(0, 5).join(' | '));
  await b.close(); srv.close();
})().catch(e => { console.error('ECHEC', e.message); process.exit(1); });
