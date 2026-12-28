// Scène de test des dégâts (web) : mêmes chocs aux mêmes endroits que damage_test.gd.
// node tools/damage_test/web_test.js [docs=/chemin/docs] out=/chemin q=0 ids=ht,cy,jp [shocks=avant,gros] [three=/chemin/three.min.js] [fps=1] [browser=/chemin/chrome-headless-shell] [oneframe=1]
// oneframe=1 : isole le banc du préchauffage menu et masque les dessins intermédiaires, capture le canevas réel à sa résolution ; incompatible avec fps.
// Écrit <out>/web_<id>_q<q>_<n>_<choc>.png (960×600, ou taille native du canevas en oneframe). three : copie locale de three r128 (le jeu la charge depuis un CDN).
const fs = require('fs'), path = require('path'), http = require('http');
const { chromium } = require('playwright');
const A = Object.fromEntries(process.argv.slice(2).map(a => a.split('=')));
const OUT = A.out || '/tmp/damage_web', Q = +(A.q || 0), IDS = (A.ids || 'ht,cy,jp').split(','), THREE = A.three;
const SHOCKS = ['avant', 'arriere', 'cote', 'coin', 'tonneau', 'gros', 'phare', 'pc', 'retro', 'roue', 'arrach', 'vide', 'petit'], SH = (A.shocks || SHOCKS.slice(0, 6).join(',')).split(',');
const DOCS = A.docs || path.join(__dirname, '..', '..', 'docs');
const ONEFRAME=A.oneframe==='1';
if(ONEFRAME && A.fps)throw new Error('oneframe incompatible avec fps');
if(!Number.isInteger(Q)||Q<0||Q>3)throw new Error('Qualité hors de 0..3');
const MIME = { html: 'text/html', json: 'application/json', jpg: 'image/jpeg', png: 'image/png', glb: 'model/gltf-binary', js: 'text/javascript', mp3: 'audio/mpeg', ogg: 'audio/ogg', wav: 'audio/wav' };
fs.mkdirSync(OUT, { recursive: true });
const srv = http.createServer((q, r) => {
  const f = path.join(DOCS, decodeURIComponent(q.url.split('?')[0]).replace(/^\/$/, '/index.html'));
  // le jeu tient dans un bloc : __ev évalue dans sa portée
  fs.readFile(f, (e, b) => { if (e) { r.writeHead(404); r.end(); return } if (f.endsWith('index.html')) {let s=b.toString().replace('newMatch(true);requestAnimationFrame(loop);', 'newMatch(true);requestAnimationFrame(loop);window.__ev=s=>eval(s);');if(ONEFRAME){const draw='for(const c of cars)wheelLod(c,camera);renderer.render(scene,camera);',warm="preload().catch(e=>{console.error(e);go.disabled=false;go.textContent=\"Entrer dans l\'arène\"}).then(ldDone);";if(!s.includes(draw)||!s.includes(warm))throw new Error('Banc oneframe : ancrage absent');s=s.replace(draw,'for(const c of cars)wheelLod(c,camera);if(window.__drawDamage){renderer.render(scene,camera);window.__damagePng=renderer.domElement.toDataURL(\"image/png\");window.__drawDamage=false;}').replace(warm,'Promise.all([VEHP,CKP]).then(()=>{if(state==="attract")newMatch(true);window.__damageReady=true;});/* sans préchauffage, la partie de fond se lance ici : les modèles arrivent à la demande */');}b=Buffer.from(s);}  r.writeHead(200, { 'Content-Type': MIME[f.split('.').pop()] || 'application/octet-stream' }); r.end(b) });
});
/* Morceaux (sommets soudés au mm) qui ne touchent rien de fixe (caisse hors ouvertures, vitres, benne, moteur, structure cachée),
   directement ou par d'autres morceaux qui la touchent ; mêmes règles que _vide_scan de damage_test.gd. Évalué dans la page. */
function VIDE_SCAN(c) {
  const H = .05, G = new Set(), kf = (x, y, z) => Math.floor(x / H) + 2000 + (Math.floor(y / H) + 2000) * 4096 + (Math.floor(z / H) + 2000) * 16777216;
  const near = (P, i) => { const k = kf(P[i], P[i + 1], P[i + 2]); for (const a of [-16777216, 0, 16777216]) for (const b of [-4096, 0, 4096]) for (const d of [-1, 0, 1]) if (G.has(k + a + b + d)) return true; return false };
  const tri = (P, a, b, d) => { const e = [0, 1, 2], u = e.map(k => P[b + k] - P[a + k]), v = e.map(k => P[d + k] - P[a + k]), n = Math.min(60, Math.max(1, Math.ceil(Math.max(Math.hypot(...u), Math.hypot(...v), Math.hypot(...e.map(k => v[k] - u[k]))) / H)));
    for (let i = 0; i <= n; i++) for (let j = 0; j <= n - i; j++) G.add(kf(...e.map(k => P[a + k] + u[k] * i / n + v[k] * j / n))) };
  c.tilt.updateMatrixWorld(true); const inv = c.tilt.matrixWorld.clone().invert(), hole = new Set(), fix = new Set([...c.def.filter(m => m.material !== MAT.vtrim && m.material !== MAT.vtrim2), c.eng, ...c.parts.map(p => p.rev)].filter(Boolean)), left = [];
  for (const p of c.parts) if (p.done && p.pt) for (const l of [p.pt, p.zt || []]) for (const t of l) hole.add(t);
  c.tilt.traverseVisible(m => {
    if (!m.isMesh || m.isInstancedMesh || m.userData.lot || !m.geometry.attributes.position) return;
    const M = m.matrixWorld.clone().premultiply(inv).elements, q = m.geometry.attributes.position, P = new Float32Array(q.count * 3), I = m.geometry.index ? m.geometry.index.array : Array.from({ length: q.count }, (_, i) => i);
    for (let i = 0; i < q.count; i++) { const x = q.array[i * 3], y = q.array[i * 3 + 1], z = q.array[i * 3 + 2]; for (let k = 0; k < 3; k++) P[i * 3 + k] = M[k] * x + M[k + 4] * y + M[k + 8] * z + M[k + 12] }
    let f = false; for (let o = m; o && o !== c.tilt; o = o.parent) f = f || fix.has(o);
    if (f) { for (let t = 0; t < I.length / 3; t++) if (m !== c.def[0] || !hole.has(t)) tri(P, I[t * 3] * 3, I[t * 3 + 1] * 3, I[t * 3 + 2] * 3); return }
    const pr = new Int32Array(q.count), pk = new Map(), top = a => { while (pr[a] !== a) a = pr[a]; return a }; for (let i = 0; i < pr.length; i++) { const k = [0, 1, 2].map(e => Math.round(P[i * 3 + e] * 1000)).join(); pr[i] = pk.has(k) ? pk.get(k) : i; if (pr[i] === i) pk.set(k, i) }
    for (let t = 0; t < I.length; t += 3) for (const e of [1, 2]) { const a = top(I[t]), b = top(I[t + e]); if (a !== b) pr[b] = a }
    const C = new Map(); for (let t = 0; t < I.length / 3; t++) { const r = top(I[t * 3]); let o = C.get(r); if (!o) C.set(r, o = { k: (m.userData.gi != null ? m.userData.gi : m.id) + '#' + t, t: [], P, I }); o.t.push(t) } left.push(...C.values());
  });
  for (let L = left, ch = true; ch;) { ch = false; const nx = []; for (const o of L) { if (o.t.some(t => [0, 1, 2].some(e => near(o.P, o.I[t * 3 + e] * 3)))) { ch = true; for (const t of o.t) tri(o.P, o.I[t * 3] * 3, o.I[t * 3 + 1] * 3, o.I[t * 3 + 2] * 3) } else nx.push(o) } L = nx; if (!ch) return L.map(o => o.k) }
  return [];
}
(async () => {
  await new Promise(r => srv.listen(0, r));
  const url = 'http://127.0.0.1:' + srv.address().port + '/';
  const br = await chromium.launch({ ...(A.browser?{executablePath:A.browser}:{}), args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const pg = await (await br.newContext({ viewport: { width: 960, height: 600 } })).newPage();
  await pg.route(/^(?!http:\/\/127).*/, r => r.abort());
  if (THREE) await pg.route('**/three.min.js', r => r.fulfill({ path: THREE, contentType: 'text/javascript' }));
  pg.on('console', m => { if (m.text().startsWith('CONTROLE')) console.log(m.text()) });
  const errors=[];pg.on('pageerror', e => {errors.push(e.message);console.log('pageerror', e.message)});
  await pg.addInitScript(q => { localStorage.setItem('bf_qset', JSON.stringify({ mat: q, res: 60, sh: 1, rf: 0, gr: 0, cr: 40, dc: 40, pt: 50, li: 0, tx: 0, lod: 3 })); localStorage.setItem('bf_arena', '0'); }, Q);
  await pg.goto(url);
  const ev = (fn, arg) => pg.evaluate(([f, a]) => window.__ev('(' + f + ')')(a), [fn.toString(), arg]);
  await pg.waitForFunction(() => window.__ev && window.__ev('cars.length>0&&state!=="load"'), null, { timeout: 180000 });
  const actual=await ev(()=>Promise.all([VEHP,CKP]).then(()=>({q:QL,xq:XQ,models:Object.keys(VEH||{}).length})));
  console.log('QUALITE DEMANDEE',Q,'ACTUELLE',actual);
  if(actual.q!==Q||actual.xq!==(Q===3))throw new Error('Qualité non conforme');
  // Le jeu charge les modèles à la demande : ceux du test sont réclamés ici, chacun doit arriver.
  for(const id of IDS)if(!await ev(i=>vehNeed([i]).then(()=>vehOk(i)),id))throw new Error('Modèle absent : '+id);
  await ev(() => { document.querySelectorAll('body > *:not(canvas)').forEach(e => { if (e.id !== 'gl') e.style.display = 'none' }); document.getElementById('gl').style.display = 'block'; updCam = () => {}; });
  const fpsRun = !!A.fps;
  for (const id of IDS) for (const sh of SH) {
    if (fpsRun) break;
    const n = SHOCKS.indexOf(sh);
    await ev(([id, sh]) => {
      clearMatch(); let s = 4242; Math.random = () => (s = (s * 16807) % 2147483647) / 2147483647;
      const c = new Car(id, { name: '', isP: false, liv: { base: 0x2f6fa8, t: 0, c2: 0, c3: 0 }, num: 7, cargo: 0xd2cab6 });
      c.x = 0; c.z = 0; c.y = c.gP = hgt(0, 0); c.h = 0; c.hold = true; cars.push(c); state = 'garage'; window.__c = c;
    }, [id, sh]);
    await pg.waitForTimeout(600);
    if (sh === 'vide') await pg.evaluate(f => { window.__ev('window.VIDE=' + f) }, VIDE_SCAN.toString());
    await ev(([id, sh]) => {
      const c = window.__c, T = c.T, L = T.L, W = T.W, ry = T.ride, hh = T.H;
      const hit = (lx, lz, nx, nz, d, fy = .55) => { const l = Math.hypot(nx, nz); c.hurt(lx, c.cz ? c.cz(lz) : lz, nx / l, nz / l, d * (T.armor * Math.pow(c.m, .32) * 205 * RES), null, false, c.m * Math.max(4, d * .35)); c.hp = 100 };
      if (sh === 'avant') for (let i = 0; i < 3; i++) hit(0, L / 2, 0, -1, 20);
      if (sh === 'arriere') for (let i = 0; i < 3; i++) hit(0, -L / 2, 0, 1, 20);
      if (sh === 'cote') for (let i = 0; i < 3; i++) hit(W / 2, .1, -1, 0, 20);
      if (sh === 'petit') hit(W / 2, .1, -1, 0, 5);   // petit choc de flanc : une seule section marquée
      if (sh === 'coin') for (let i = 0; i < 3; i++) hit(W * .42, L * .46, -.6, -.8, 22);
      if (sh === 'tonneau') for (let i = 0; i < 2; i++) { c.bhT = -9; c.bodyHit(8, [0, ry + hh + T.cabH + .05 - c.hc, 0]); c.hp = 100 }
      if (sh === 'gros') { hit(0, L / 2, 0, -1, 60); hit(.2, L / 2, 0, -1, 35) }
      if (sh === 'phare') {   // gros plan : on ne fait encaisser que les blocs optiques (pas de capot qui s'ouvre au hasard)
        let b = null; for (const l of c.lights) { l.m.geometry.computeBoundingBox(); const bb = l.m.geometry.boundingBox; if (l.front && bb.max.x < .4 && Math.abs(l.m.position.x) > .15 && (!b || l.m.position.x > b.m.position.x)) b = l }
        const p = b.m.position.clone(); window.__aim = [p.x, p.y, p.z];
        if (c.hurtLights) c.hurtLights(p.x, p.z, 27); else hit(p.x, p.z, 0, -1, 27);
        for (let i = 0; i < 30; i++) { simT += .016; c.vis(.016) }
      }
      if (sh === 'pc') hit(W * .3, L / 2, 0, -1, 15.5, .2);
      if (sh === 'retro') { hit(W * .5, L * .12, -1, 0, 6.5, .95); hit(-W * .5, L * .12, 1, 0, 14, .95) }
      if (sh === 'arrach') {   // pare-chocs avant, capot et porte (+x) arrachés : phares et rétroviseur du côté doivent partir avec
        c.zd[0] = c.zd[2] = 100; hit(0, L / 2, 0, -1, 1); c.zd[0] = c.zd[2] = 100; hit(0, L / 2, 0, -1, 1);
        for (const l of c.lights) if (!l.bar) console.log('CONTROLE phare front=' + l.front + ' x=' + l.p0.x.toFixed(2) + ' fixe=' + (l.m.parent === c.tilt) + ' st=' + l.st);
        for (const p of c.parts) if (p.key && /mir/i.test(p.key)) console.log('CONTROLE retro x=' + p.m.position.x.toFixed(2) + ' fixe=' + !p.done);
      }
      if (sh === 'vide') {   // tous les ouvrants arrachés : rien ne doit rester sur la voiture sans rien toucher (VIDE = 0 morceau)
        const av = new Set(VIDE(c)); for (const p of c.parts.slice()) if (p.me && !p.done) c.dropPanel(p, [0, 4, 0]);
        for (let i = 0; i < 5; i++) { simT += .016; c.vis(.016) }   // ce que porte un panneau part à l'image suivante
        const re = VIDE(c).filter(k => !av.has(k)); console.log('CONTROLE VIDE ' + id + ' q' + QL + ' : ' + re.length + ' morceau(x) ' + re.join(' '));
      }
      if (sh === 'roue') { c.tire(2, 2); c.loseWheel(0, -1, -.3, .5) }
      const V = { avant: [2.2, 1.5, L * .5 + 2.6], arriere: [-2.2, 1.5, -L * .5 - 2.6], cote: [3.9, 1.4, .4], petit: [5.2, 1.5, .4], coin: [2.9, 1.4, L * .5 + 1.9], tonneau: [2.7, 3, 2.7], gros: [1.6, 1.2, L * .5 + 2.6], phare: [1.9, .9, L * .5 + 1.5], pc: [2.1, .8, L * .5 + 2.1], retro: [0, 1.9, L * .5 + 2.2], roue: [2.9, .8, L * .25 + 2.3], arrach: [3.2, 1.5, L * .5 + 2.2], vide: [3.6, 1.4, 2.4] }[sh];
      if (sh === 'phare') { const a = window.__aim; camera.position.set(a[0] + .9, c.y + a[1] - .05, a[2] + 1); camera.lookAt(a[0], c.y + a[1], a[2]) } else { camera.position.set(V[0], c.y + V[1], V[2]); camera.lookAt(0, c.y + ry + hh * .5, 0) } camera.updateMatrixWorld();
    }, [id, sh]);
    await pg.waitForTimeout(1500);
    const dest=`${OUT}/web_${id}_q${Q}_${n}_${sh}.png`;
    if(ONEFRAME){await ev(()=>{window.__drawDamage=true});await pg.waitForFunction(()=>window.__ev && !window.__ev('window.__drawDamage'),null,{timeout:120000});const png=await ev(()=>window.__damagePng);if(!png?.startsWith('data:image/png;base64,'))throw new Error('Capture du canevas absente');fs.writeFileSync(dest,Buffer.from(png.split(',')[1],'base64'));}
    else await pg.screenshot({ path:dest,timeout:120000 });
    const stats=await ev(()=>({draws:renderer.info.render.calls,triangles:renderer.info.render.triangles}));
    console.log('ok', id, Q, sh, stats);
  }
  if (fpsRun) {
    const ids = IDS;
    await ev(ids => {
      clearMatch(); let s = 99; Math.random = () => (s = (s * 16807) % 2147483647) / 2147483647;
      for (let i = 0; i < 8; i++) { const c = new Car(ids[i % ids.length], { name: '', isP: false, liv: { base: 0x2f6fa8, t: 0, c2: 0, c3: 0 }, num: i, cargo: 0xd2cab6 }); c.x = (i % 4 - 1.5) * 5; c.z = (i >> 2) * 7 - 3; c.y = c.gP = hgt(c.x, c.z); c.hold = true; cars.push(c); const T = c.T;
        for (let k = 0; k < 14; k++) { const a = k * 1.9, lx = Math.cos(a) * T.W * .5, lz = Math.sin(a) * T.L * .5; c.hurt(c.x + lx, c.z + lz, -Math.cos(a), -Math.sin(a), 24 * (T.armor * Math.pow(c.m, .32) * 205 * RES), null, false, c.m * 8); c.hp = 100 } }
      state = 'garage'; camera.position.set(0, 14, 16); camera.lookAt(0, 0, 0);
    }, ids);
    await pg.waitForTimeout(1500);
    const f = await ev(() => new Promise(r => { let n = 0, t0 = performance.now(); const f = () => { if (++n >= 120) return r(1000 * n / (performance.now() - t0)); requestAnimationFrame(f) }; requestAnimationFrame(f) }));
    console.log('FPS web (8 voitures très abîmées, rendu logiciel) :', f.toFixed(2));
  }
  await br.close(); srv.close();
  if(errors.length)throw new Error('Erreurs JavaScript : '+errors.join('; '));
})();
