// Banque de bâtiments dans le vrai jeu web (guides/batiments.md). Les modèles seuls : batiments_web.js.
// Usage : THREE_JS=/chemin/three.min.js node batiments_jeu_web.js <épreuve> <arène> <qualité 0-3> [image.jpg]
//   arene : AVANT=/chemin/index.html (version de référence) ; compte les dessins et les triangles du décor, avant et après : ils doivent être égaux
//   rue   : pose douze bâtiments ; compte les dessins, relève les erreurs ; TEMPS=n : n images avec et sans, en alternance (médianes) ; image si donnée
//   usine : comme rue, avec des objets d'usine ; POSES='[["halle",x,z,cap en degrés,{réglages}],…]', ou POSES=cour, centrale, commerces : les objets de <nom>_industrie.json
//           les objets de la banque de camp (guides/camp.md) se posent par la même épreuve ; VOITURE='[x,z,cap en degrés]' : la voiture du joueur, à côté, pour comparer
// MOB=1 : profil téléphone. QX='{"tx":0}' : réglages forcés (textures « Simples »). NUIT=1. LARGEUR. VUE='[x,haut,z,X,haut,Z]'.
// Rendu logiciel (SwiftShader) : temps valables en relatif seulement, jamais un essai d'iPhone ou de Mac.
const E = process.env, { chromium } = require('playwright'), fs = require('fs'), http = require('http'), path = require('path');
const [mode, A, Q, sortie] = [process.argv[2], +process.argv[3], +process.argv[4], process.argv[5]], W = +(E.LARGEUR || 480), H = Math.round(W * 9 / 16), root = path.join(__dirname, '../../docs');
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.svg': 'image/svg+xml' };
const srv = http.createServer((rq, rs) => {
  const u = decodeURIComponent(rq.url.split('?')[0]), f = u === '/avant.html' ? E.AVANT : path.join(root, u);
  if (!fs.existsSync(f)) { rs.writeHead(404); return rs.end(); }
  rs.writeHead(200, { 'Content-Type': MIME[path.extname(f)] || 'application/octet-stream' });
  if (!f.endsWith('.html')) return fs.createReadStream(f).pipe(rs);
  rs.end(fs.readFileSync(f, 'utf8').replace('newMatch(true);requestAnimationFrame(loop);', '{const r=renderer.render.bind(renderer);renderer.render=(s,c)=>{if(window.__draw||' + (mode !== 'arene') + '&&renderer.getRenderTarget())r(s,c)};renderer.compile=()=>{}}window.__ev=s=>eval(s);newMatch(true);requestAnimationFrame(loop);'));
});
// exécutés dans la page, avec les variables du jeu
// véhicules (joueurs, garés, du menu) et morceaux tombés laissés de côté : ils dépendent du moment
const compte = () => { let d = 0, t = 0, v = 0; const vu = o => { if (o.parent === scene && o.type === 'Group') { let v = cars.some(c => c.root === o); o.traverse(m => { v = v || m.isMesh && m.material && m.material.isMeshPhysicalMaterial }); if (v) return } if (o.isMesh || o.isPoints || o.isLine || o.isSprite) { const g = o.geometry, n = g.index ? g.index.count : g.attributes.position ? g.attributes.position.count : 0; d++; if (o.visible) v++; t += Math.round(n / 3) * (o.isInstancedMesh ? o.count : 1) } o.children.forEach(vu) }; vu(scene); return [d, t] };
const noms = () => { const L = {}; const vu = o => { if (o.parent === scene && o.type === 'Group') { let v = cars.some(c => c.root === o); o.traverse(m => { v = v || m.isMesh && m.material && m.material.isMeshPhysicalMaterial }); if (v) return } if (o.isMesh || o.isPoints || o.isSprite || o.isLine) { const g = o.geometry, k = [o.type, o.parent && o.parent.type, g.index ? g.index.count : g.attributes.position ? g.attributes.position.count : 0, o.count || '', o.material && o.material.type].join('/'); L[k] = (L[k] || 0) + 1 } o.children.forEach(vu) }; vu(scene); return L };
const usine = async L => { const P = {}, g = new THREE.Group(); const C = typeof camp === 'undefined' ? {} : (await batJson('camp')).camp; let d = 0, t = 0; for (const [id, x, z, c, r] of L) (P[id] = P[id] || []).push([x, hgt(x, z), z, (c || 0) * Math.PI / 180, 1, r || {}]);
  for (const o of await Promise.all(Object.keys(P).map(id => (C[id] ? camp : /^(maison|ville|front|cabane|trappeur|hangar_bois|grange|silo_ferme)/.test(id) ? batiments : industrie)(id, P[id])))) g.add(o); scene.add(g); window.__rue = g; g.traverse(o => { if (o.isMesh) { d++; t += o.geometry.index.count / 3 * (o.isInstancedMesh ? o.count : 1) } }); return [L.length, d, Math.round(t)] };
const rue = async ([q, nuit]) => {
  const R = [['maison1', -33, 0, { mur: [.8, .74, .6], usure: .3 }], ['ville3', -15, 0], ['maison2', 3, 0], ['maison1', 20, 0, { mur: [.75, .5, .35], volets: [.1, .22, .3], usure: .9 }], ['maison5', 35, 0], ['ville2', -33, 1], ['ville2', -17, 1, { mur: [.8, .62, .42], usure: .8 }], ['maison3', -2, 1], ['ville3', 14, 1, { mur: [.55, .4, .34] }], ['maison1', 31, 1], ['grange', 52, 0], ['silo_ferme', 50, 1]], P = {};
  const g = new THREE.Group(); for (const [id, x, c, r] of R) (P[id] = P[id] || []).push([x, hgt(x, c ? 11 : -11), c ? 11 : -11, c ? Math.PI : 0, 1, r || {}]);
  for (const o of await Promise.all(Object.keys(P).map(id => batiments(id, P[id])))) g.add(o); scene.add(g); window.__rue = g; let d = 0, t = 0; g.traverse(o => { if (o.isMesh) { d++; t += o.geometry.index.count / 3 * (o.isInstancedMesh ? o.count : 1) } }); return [R.length, d, Math.round(t)] };
(async () => {
  await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }); let ko = 0;
  const ouvre = async page => {
    const ctx = await b.newContext({ viewport: { width: W, height: H }, ...(E.MOB === '1' ? { hasTouch: true, isMobile: true } : {}) });
    await ctx.addInitScript(([q, arn, qx, nuit, lent]) => {
      const set = (k, v) => localStorage.setItem('bf_' + k, JSON.stringify(v));
      const P = [{ mat: 0, res: 60, sh: 1, rf: 0, gr: 0, cr: 40, dc: 40, pt: 50, li: 0, tx: 0, lod: 3, al: 1, af: 2, fm: 50, dl: 1 }, { mat: 1, res: 100, sh: 3, rf: 0, gr: 0, cr: 80, dc: 70, pt: 75, li: 0, tx: 1, lod: 2, al: 2, af: 2, fm: 75, dl: 2 },
        { mat: 2, res: 100, sh: 5, rf: 1, gr: 70, cr: 100, dc: 100, pt: 100, li: 2, tx: 2, lod: 2, al: 2, af: 2, fm: 100, dl: 3 }, { mat: 3, res: 100, sh: 5, rf: 2, gr: 100, cr: 100, dc: 100, pt: 100, li: 2, tx: 3, lod: 1, al: 2, af: 3, fm: 100, dl: 4 }];
      set('qset', Object.assign({}, P[q], { ar: 0 }, qx)); set('arena', arn); set('mode', 'classic'); set('night', nuit); set('wx', 'clear'); set('cam', 0); set('opp', 1); set('type', arn === 10 || arn === 9 ? 'x4' : 'g1');
      let s = 4242; window.__seed = v => { s = v }; Math.random = () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296 };
      let vt = 0; window.requestAnimationFrame = cb => setTimeout(() => { vt += 1000 / 60; cb(vt) }, lent);
    }, [Q, A, JSON.parse(E.QX || '{}'), E.NUIT === '1', mode === 'arene' ? 60 : 0]);
    const p = await ctx.newPage(); p.errs = []; p.setDefaultTimeout(100000);
    p.on('pageerror', e => p.errs.push('PAGE ' + e.message)); p.on('console', m => { if (['error', 'warning'].includes(m.type()) && !/fonts|ERR_FAILED|GPU stall|willReadFrequently|AudioContext|favicon/.test(m.text())) p.errs.push(m.text().slice(0, 300)) });
    await p.route('**/*', r => { const u = r.request().url(); u.includes('three.min.js') ? r.fulfill({ body: fs.readFileSync(E.THREE_JS), contentType: 'application/javascript' }) : u.startsWith('http://127.0.0.1') ? r.continue() : r.abort() });
    p.att = 0; p.on('request', () => { p.att++; p.der = Date.now() }); for (const e of ['requestfinished', 'requestfailed']) p.on(e, () => { p.att--; p.der = Date.now() });
    p.ev = (f, a) => p.evaluate(([f, a]) => window.__ev('(' + f + ')')(a), [f.toString(), a]);
    await p.goto(`http://127.0.0.1:${srv.address().port}/${page}${E.MOB === '1' ? '?mob=1' : ''}`, { waitUntil: 'commit' });
    await p.waitForFunction("window.__ev&&document.getElementById('ld').hidden&&!document.getElementById('go').disabled", null, { polling: 50 });
    await p.ev(() => { state = 'pause'; return 0 });
    // chargements finis : plus aucune requête depuis deux secondes, et le compte du décor ne bouge plus
    let a = '', n = 0; for (let k = 0; k < 150 && n < 4; k++) { await p.waitForTimeout(500); const c = String(await p.ev(compte)); n = c === a && p.att < 1 && Date.now() - p.der > 2000 ? n + 1 : 0; a = c } if (n < 4) p.errs.push('chargement jamais fini : ' + p.att);
    p.n = a; return p };
  if (mode === 'arene') {
    const [x, y] = await Promise.all([ouvre('avant.html'), ouvre('index.html')]), bat = await y.ev(() => BAT.L.length), bon = x.n === y.n && !y.errs.some(e => !/^chargement/.test(e) && !x.errs.includes(e))/* une alerte déjà là avant ne compte pas */ && !bat; if (!bon) { ko++; const [a, c] = [await x.ev(noms), await y.ev(noms)]; console.log([...new Set([...Object.keys(a), ...Object.keys(c)])].filter(k => a[k] !== c[k]).slice(0, 12).map(k => k + ' : ' + (a[k] || 0) + ' → ' + (c[k] || 0)).join('\n')) }
    console.log(`${bon ? 'OK   ' : 'ECART'} arène ${A} q${Q} : dessins,triangles avant ${x.n} après ${y.n} ; bâtiments chargés ${bat}`, [...new Set(y.errs)].join(' | '));
  } else {
    const p = await ouvre('index.html'), r = await (mode === 'usine' ? p.ev(usine, JSON.parse(/^\w+$/.test(E.POSES || '') ? fs.readFileSync(path.join(__dirname, E.POSES + '_industrie.json')) : E.POSES || '[["halle",0,-20],["pylone",24,-8]]')) : p.ev(rue, [Q]));
    const V = JSON.parse(E.VUE || '[-44,1.7,1.5,-5,4,-3]'), VO = JSON.parse(E.VOITURE || 'null'), img = (avec, n) => p.ev(([V, avec, n, VO]) => { __rue.visible = avec; for (const c of cars) c.root.visible = false; if (VO) { const r = cars[0].root; r.visible = true; r.position.set(VO[0], hgt(VO[0], VO[1]), VO[1]); r.rotation.set(0, VO[2] * Math.PI / 180, 0) } camera.position.set(V[0], hgt(V[0], V[2]) + V[1], V[2]); camera.lookAt(V[3], hgt(V[3], V[5]) + V[4], V[5]); camera.updateMatrixWorld(); const g = renderer.getContext(), px = new Uint8Array(4), T = []; window.__draw = true;
      for (let i = 0; i < n; i++) { renderer.shadowMap.needsUpdate = true; const t = performance.now(); renderer.render(scene, camera); g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, px); T.push(performance.now() - t) } window.__draw = false; return [T, renderer.info.render.calls, renderer.info.render.triangles, g.getError()] }, [V, avec, n, VO]);
    await img(true, 2); await img(false, 1);
    const [, c1, t1, e1] = await img(true, 1), [, c0, t0] = await img(false, 1), S = [], M = []; for (let k = 0; k < +(E.TEMPS || 0); k++) { S.push(...(await img(false, 1))[0]); M.push(...(await img(true, 1))[0]) }
    const med = L => L.sort((a, b) => a - b)[L.length >> 1]; if (p.errs.length || e1) ko++;
    console.log(`${p.errs.length || e1 ? 'ECHEC' : 'OK   '} rue de ${r[0]} arène ${A} q${Q}${E.MOB ? ' téléphone' : ''} ${E.QX || ''} : image sans ${c0} dessins / ${t0} tri, avec ${c1} / ${t1}` + (S.length ? ` ; temps médian sans ${med(S).toFixed(0)} ms, avec ${med(M).toFixed(0)} ms (${((med(M) / med(S) - 1) * 100).toFixed(1)} %)` : ''), [...new Set(p.errs)].join(' | '));
    if (sortie) { await img(true, 1); await p.ev(V => { __rue.visible = true; camera.position.set(V[0], hgt(V[0], V[2]) + V[1], V[2]); camera.lookAt(V[3], hgt(V[3], V[5]) + V[4], V[5]); camera.updateMatrixWorld(); window.__draw = true; renderer.render(scene, camera); window.__im = renderer.domElement.toDataURL('image/jpeg', .9); window.__draw = false; return 0 }, V); fs.writeFileSync(sortie, Buffer.from((await p.evaluate('window.__im')).split(',')[1], 'base64')) }
  }
  await b.close(); srv.close(); process.exit(ko ? 1 : 0);
})().catch(e => { console.log('ECHEC', String(e.stack).slice(0, 700)); process.exit(1) });
