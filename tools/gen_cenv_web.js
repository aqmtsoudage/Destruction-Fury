// Reflets des voitures, jeu web : photographie chaque arène, voitures cachées, dans un cube vu du sol et l'écrit en bande de six faces
// (cenvShot et cenvSet de docs/index.html). Pendant Godot : gen_cenv.gd. À relancer si le décor, le ciel ou la lumière d'une arène change nettement.
// Usage (racine du projet ; Chromium et Playwright installés, three r128 local) :
//   THREE_JS=/chemin/three.min.js node tools/gen_cenv_web.js [arène[:moment] …]      sans argument : tout
// Moments : 0 jour (ou lumière unique), 1 nuit. Le soir des bois se déduit du jour en partie (cenvK).
// Sorties : docs/tex/cenv_<arène>_<moment>.jpg, 6 × 256 px, faces +X -X +Y -Y +Z -Z dans le sens d'un cube rendu par three (sans miroir),
//   valeurs = racine carrée de la lumière / 4 (avant la courbe ACES), et non des couleurs d'écran.
const { chromium } = require('playwright');
const fs = require('fs'), http = require('http'), path = require('path');
const root = path.join(__dirname, '..', 'docs'), Z = 256, SS = 2, Q = .86;
const ALL = ['0:0', '0:1', '1:0', '1:1', '2:0', '3:0', '5:0', '6:0', '6:1', '7:0', '8:0', '9:0', '9:1', '10:0', '11:0', '11:1', '12:0'];
// point de vue [x, z, hauteur au-dessus du sol] : dégagé, représentatif de la zone de jeu
const EYE = { 0: [26, 0, 2.2], 1: [26, 0, 2.2], 7: [-22, 0, 2.2] };
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.svg': 'image/svg+xml' };
const srv = http.createServer((rq, rs) => {
  const f = path.join(root, decodeURIComponent(rq.url.split('?')[0]).replace(/^\/$/, '/index.html'));
  if (!f.startsWith(root) || !fs.existsSync(f)) { rs.writeHead(404); return rs.end(); }
  rs.writeHead(200, { 'Content-Type': MIME[path.extname(f)] || 'application/octet-stream' });
  if (f.endsWith('index.html')) return rs.end(fs.readFileSync(f, 'utf8').replace('window.__derby={', 'window.__CE=(Z,x,z,h)=>cenvShot(Z,new THREE.Vector3(x,hgt(x,z)+h,z));window.__derby={')
    .replace('renderer.shadowMap.enabled=true;', m => '{const r0=renderer.render;renderer.render=function(...a){if(window.__draw)return r0.apply(this,a)};renderer.compile=()=>{}}' + m));
  fs.createReadStream(f).pipe(rs);
});
(async () => {
  await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  for (const it of process.argv.length > 2 ? process.argv.slice(2) : ALL) {
    const [a, m] = it.split(':').map(Number), ctx = await b.newContext({ viewport: { width: 320, height: 180 } });
    await ctx.addInitScript(([a, m]) => {
      const set = (k, v) => localStorage.setItem('bf_' + k, JSON.stringify(v));
      set('qset', { mat: 1, res: 100, sh: 3, rf: 0, gr: 0, cr: 80, dc: 70, pt: 75, li: 0, tx: 1, lod: 2, aa: 1, af: 2, fm: 75, dl: 2, ar: 0 }); set('arena', a); set('night', m === 1); set('type', 'g1'); set('opp', 1);
      let s = 4242; Math.random = () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
      window.requestAnimationFrame = cb => setTimeout(() => cb(performance.now()), 0);
    }, [a, m || 0]);
    const p = await ctx.newPage(); p.on('pageerror', e => console.log('ERREUR', it, e.message));
    await p.route('**/*', r => { const u = r.request().url(); if (u.includes('three.min.js')) return r.fulfill({ body: fs.readFileSync(process.env.THREE_JS || '/tmp/furycheck/three.min.js'), contentType: 'application/javascript' }); if (!u.startsWith('http://127.0.0.1')) return r.abort(); r.continue(); });
    await p.goto(`http://127.0.0.1:${srv.address().port}/index.html`);
    await p.waitForFunction("document.getElementById('ld').hidden && !document.getElementById('go').disabled", null, { timeout: 600000, polling: 200 });
    if (a === 11) await p.evaluate(j => { window.__derby.DBG.jour = j; }, .12);
    await p.waitForTimeout(700);
    const [url, g] = await p.evaluate(([Z, SS, Q, e]) => {
      window.__draw = true; const R = window.__derby.renderer; R.render(window.__derby.scene, window.__derby.camera);
      const n = Z * SS, F = window.__CE(n, e[0], e[1], e[2]); window.__draw = false;
      const c = document.createElement('canvas'), x = c.getContext('2d'); c.width = Z * 6; c.height = Z;
      F.forEach((f, i) => { const im = x.createImageData(Z, Z), d = im.data; for (let y = 0; y < Z; y++) for (let u = 0; u < Z; u++) for (let k = 0; k < 4; k++) { let s = 0; for (let j = 0; j < SS; j++) for (let l = 0; l < SS; l++) s += f[((y * SS + j) * n + u * SS + l) * 4 + k]; d[(y * Z + u) * 4 + k] = s / SS / SS; } x.putImageData(im, i * Z, 0); });
      return [c.toDataURL('image/jpeg', Q), F.g.map(v => +v.toFixed(3))];
    }, [Z, SS, Q, EYE[a] || [0, 0, 2.2]]);
    const f = path.join(root, 'tex', `cenv_${a}_${m || 0}.jpg`), buf = Buffer.from(url.split(',')[1], 'base64'); fs.writeFileSync(f, buf); console.log(path.basename(f), Math.round(buf.length / 1024) + ' Ko, ciel : gain et lumière moyenne', g.join(' '));
    await ctx.close();
  }
  await b.close(); srv.close();
})();
