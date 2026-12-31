// Enfoncement de la carrosserie et moteur rigide (web) : mêmes chocs que enfoncement.gd, relevés sur les points tels que la carte graphique les pose.
// node tools/regression/enfoncement_web.js [ids=g1,rv|tous] [part=0/3] [q=0] [out=/chemin/res.json] [boites=/chemin/boites.json] [docs=/chemin/docs] [three=/chemin/three.min.js] [detail=1] [browser=/chemin/chrome]
//   part=i/n : une partie sur n du parc, pour lancer n contrôles à la fois ; boites : coins du bloc moteur à mesurer, relevés sur une version qui les connaît (pour mesurer une version plus ancienne).
// Par choc, en mètres du jeu : av, ar = recul maximal de la tôle (av_p, ar_p : en % de la distance entre le bout et la charnière du capot ou du coffre) ; fl = enfoncement du flanc ;
//   blx, bly, blz = largeur, hauteur, longueur du bloc après le choc, en % ; rec = son recul ; ecart = distance entre la tôle et le bloc devant lui (négative : traversé) ; net = recul sans hasard, à comparer à Godot.
//   av, ar et fl sont relevés avec les plis de référence (fréquence 4, un niveau), les mêmes à toutes les qualités et dans enfoncement.gd : les cibles portent sur l'enfoncement,
//   pas sur le relief des plis fins de xHigh (1 à 3 cm de plus, affiché en fin de ligne : av_b, ar_b, fl_b). L'écart au bloc se mesure avec les plis affichés.
// Contrôles (code de sortie 1) : cibles d'enfoncement, bloc à 95 % au moins, recul de 10 cm au plus, tôle jamais au travers, processeur et carte graphique à moins de 5 mm hors plis.
const fs = require('fs'), path = require('path'), http = require('http');
const { chromium } = require('playwright');
const A = Object.fromEntries(process.argv.slice(2).map(a => { const i = a.indexOf('='); return [a.slice(0, i), a.slice(i + 1)] }));
const DOCS = A.docs || path.join(__dirname, '..', '..', 'docs');
const MIME = { html: 'text/html', json: 'application/json', jpg: 'image/jpeg', png: 'image/png', webp: 'image/webp', js: 'text/javascript' };
const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]).replace(/^\/$/, '/index.html'); fs.readFile(path.join(DOCS, u), (e, b) => {
  if (e) { r.writeHead(404); r.end(); return }
  if (u === '/index.html') b = Buffer.from(b.toString().replace('newMatch(true);requestAnimationFrame(loop);', 'newMatch(true);window.__ev=s=>eval(s);'));
  r.writeHead(200, { 'Content-Type': MIME[u.split('.').pop()] || 'application/octet-stream' }); r.end(b) }) });

// Exécuté dans la page, avec accès aux variables du jeu.
async function mesure([id, boite]) {
  await vehNeed([id]); clearMatch();
  const c = new Car(id, { name: '', isP: false, liv: { base: 1, t: 0, c2: 0, c3: 0 }, num: 7, cargo: 0 }), T = c.T, V = c.pV, hl = T.L / 2, hw = T.W / 2;
  // --- positions posées par la carte graphique (texture flottante, un point par sommet) ; mo : règle du tablier des coques modelées ; pli = 0 : sans plis, 2 : plis de référence
  const gpu = (P, mo, pli) => { const n = P.length / 3, W = 1024, H = Math.ceil(n / W), rt = new THREE.WebGLRenderTarget(W, H, { type: THREE.FloatType, format: THREE.RGBAFormat, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: false, stencilBuffer: false });
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); const U = { ...c.chU }; if (pli !== true) U.uDW = { value: new THREE.Vector4(4, pli === 2 ? 1 : 0, 0, 0) };
    const m = new THREE.ShaderMaterial({ uniforms: U, vertexShader: 'varying vec3 vD;uniform float uFz;\n' + CH_GLSL + `void main(){vec3 opos=position,transformed=position+chDisp(position);${mo ? CH_FW : ''}vD=transformed;gl_Position=vec4((float(gl_VertexID%1024)+.5)/512.-1.,(float(gl_VertexID/1024)+.5)/${(H / 2).toFixed(1)}-1.,0.,1.);gl_PointSize=1.;}`, fragmentShader: 'varying vec3 vD;void main(){gl_FragColor=vec4(vD,1.);}', blending: THREE.NoBlending, depthTest: false, depthWrite: false });
    const p = new THREE.Points(g, m), sc = new THREE.Scene(); p.frustumCulled = false; sc.add(p); const tm = renderer.toneMapping, sh = renderer.shadowMap.enabled; renderer.toneMapping = THREE.NoToneMapping; renderer.shadowMap.enabled = false; renderer.setRenderTarget(rt); renderer.render(sc, camera);
    const B = new Float32Array(W * H * 4); renderer.readRenderTargetPixels(rt, 0, 0, W, H, B); renderer.setRenderTarget(null); renderer.toneMapping = tm; renderer.shadowMap.enabled = sh; const o = new Float32Array(P.length); for (let i = 0; i < n; i++)for (let e = 0; e < 3; e++)o[i * 3 + e] = B[i * 4 + e]; rt.dispose(); g.dispose(); m.dispose(); return o };
  // --- tôle (caisse et ouvrants) et moteur affiché
  const L = [], tole = []; for (const m of c.def) if (m.geometry.attributes.opos) L.push(m); for (const p of c.parts) if (p.me && p.me.geometry && p.me.geometry.attributes.opos) L.push(p.me);
  let P = [], F = []; for (const m of [...new Set(L)]) { const mt = Array.isArray(m.material) ? m.material[0] : m.material; if (mt.transparent || c.eng && c.eng.children.includes(m) || c.parts.some(p => p.rev && p.rev.children.includes(m) || p.din && p.din.children.includes(m))) continue; const o = m.geometry.attributes.opos.array, I = m.geometry.index ? m.geometry.index.array : null, b = P.length / 3, n = o.length / 3; for (let i = 0; i < o.length; i++) P.push(o[i]); for (let i = 0, k = I ? I.length : n; i < k; i++) F.push(b + (I ? I[i] : i)) }
  P = new Float32Array(P);
  const ar = c.parts.find(p => p.lo && p.lo.k === (c.engPos[2] < 0 ? 'trunk' : 'hood') && p.rev), gm = V.groups.some(g => g.key === 'malle') && !c.eng && ar ? ar.rev : c.eng && !(c.engPos[2] < 0) ? c.eng : null;
  let M = []; if (gm) for (const m of gm.children) { const o = (m.geometry.attributes.opos || m.geometry.attributes.position).array; for (let i = 0; i < o.length; i++) M.push(o[i]) }
  const bx = boite || (c.b1 && c.b1[3] ? [c.b0[0], c.b0[1], c.b0[2], c.b1[0], c.b1[1], c.b1[2], c.b0[3]] : null), dans = []; if (bx) for (let i = 0; i < M.length; i += 3) if ([0, 1, 2].every(e => M[i + e] > bx[e] - .002 && M[i + e] < bx[e + 3] + .002)) dans.push(M[i], M[i + 1], M[i + 2]);
  const Q = new Float32Array(dans), eo = V.tient && gm === c.eng, av = bx && bx[2] + bx[5] > 0, zf = V.hz ? hl - V.hz[0] : 1, zr = V.tz ? hl + V.tz[0] : 1, LF = Math.max(zf, V.cabover ? .6 : .9), LR = Math.max(zr, .9);
  const bb = X => { const b = [9, 9, 9, -9, -9, -9]; for (let i = 0; i < X.length; i++) { const e = i % 3; if (X[i] < b[e]) b[e] = X[i]; if (X[i] > b[e + 3]) b[e + 3] = X[i] } return b };
  // --- chocs
  const G0 = Math.random; let s = 1; const rnd_ = () => (s = (s * 16807) % 2147483647) / 2147483647;
  const neuf = () => { c.dentInit(); if (c.coreInit) c.coreInit(); c.ch.b = [0, 0, 0, 0]; c.ch.tw = 0; c.zd = [0, 0, 0, 0]; c.zv = [0, 0, 0, 0]; c.hf = c.hr = c.L / 2; if (c.chU.uB0) for (const [k, v] of [['uB0', 'b0'], ['uB1', 'b1'], ['uGn', 'gn'], ['uZk', 'zk'], ['uPo', 'po']]) c.chU[k].value.fromArray(c[v]) };
  const coup = (lx, lz, nx, nz, d, g) => { const z = Math.abs(lz / hl) > Math.abs(lx / hw) * .85 ? (lz > 0 ? 0 : 1) : lx > 0 ? 2 : 3; s = 4242 + g * 97; c.zd[z] = Math.min(100, c.zd[z] + d * 1.5); c.zv[z] = Math.min(100, c.zv[z] + d * (1 + 1.6 * Math.exp(-d / 8)) * 1.5); const l = Math.hypot(nx, nz); c.dentHit(lx, lz, nx / l, nz / l, d, T.ride + .5); c.crushStep(lx) };
  const PT = 2.2, MO = 10.4, GR = 28.6, CH = [['av_leger', 0, hl, 0, -1, PT], ['av_moyen', 0, hl, 0, -1, MO], ['av_gros', 0, hl, 0, -1, GR], ['ar_leger', 0, -hl, 0, 1, PT], ['ar_moyen', 0, -hl, 0, 1, MO], ['ar_gros', 0, -hl, 0, 1, GR],
    ['coin_moyen', hw * .84, hl * .92, -.6, -.8, MO], ['coin_gros', hw * .84, hl * .92, -.6, -.8, GR], ['coinar_gros', -hw * .84, -hl * .92, .6, .8, GR], ['cote_leger', hw, .1, -1, 0, PT], ['cote_moyen', hw, .1, -1, 0, MO], ['cote_gros', hw, .1, -1, 0, GR], ['av_cumul', 0, hl, 0, -1, GR, 5], ['ar_cumul', 0, -hl, 0, 1, GR, 5], ['cote_cumul', hw, .1, -1, 0, GR, 5]];
  const R = {}; Math.random = rnd_; const B0 = Q.length ? bb(Q) : null, Y1 = V.belt ? Math.max(...V.belt) : T.ride + T.H;
  for (const [nom, lx, lz, nx, nz, d, n] of CH) { neuf(); for (let k = 0; k < (n || 1); k++)coup(lx, lz, nx, nz, d, k); c.chPut(c.chU);
    const X = gpu(P, false, true), r = {}, prof = X => { let a = 0, b = 0, f = 0; for (let i = 0; i < P.length; i += 3) { const dz = X[i + 2] - P[i + 2]; if (P[i + 2] > hl - LF) a = Math.max(a, -dz); if (P[i + 2] < -hl + LR) b = Math.max(b, dz); if (Math.abs(P[i]) > .6 * hw && P[i + 1] < Y1) f = Math.max(f, -Math.sign(P[i]) * (X[i] - P[i])) } return [a, b, f] };
    const [a, b, f] = prof(gpu(P, false, 2)); [r.av_b, r.ar_b, r.fl_b] = prof(X);
    r.av = a; r.ar = b; r.av_p = a / LF * 100; r.ar_p = b / LR * 100; r.fl = f;
    if (B0) { const E = gpu(Q, eo, true), b1 = bb(E); ['blx', 'bly', 'blz'].forEach((k, e) => r[k] = (b1[e + 3] - b1[e]) / (B0[e + 3] - B0[e]) * 100); let m = 0, mx = 0; for (let i = 2; i < E.length; i += 3) { m += E[i] - Q[i]; mx = Math.max(mx, Math.abs(E[i] - Q[i])) } r.rec = mx;
      // tôle devant le bloc : triangles posés, découpés tous les 4 cm ; distance au bloc posé
      let gap = 9, tr = 0; for (let t = 0; t < F.length; t += 3) { const v = [F[t] * 3, F[t + 1] * 3, F[t + 2] * 3]; if (!v.some(i => av ? P[i + 2] > bx[5] - .02 : P[i + 2] < bx[2] + .02)) continue; const lo = [0, 1].map(e => Math.min(X[v[0] + e], X[v[1] + e], X[v[2] + e])), hi = [0, 1].map(e => Math.max(X[v[0] + e], X[v[1] + e], X[v[2] + e])); if (lo[0] > b1[3] || hi[0] < b1[0] || lo[1] > b1[4] || hi[1] < b1[1]) continue;
        let l = 0; for (let j = 0; j < 3; j++) { const p = v[j], q = v[(j + 1) % 3]; l = Math.max(l, Math.hypot(X[p] - X[q], X[p + 1] - X[q + 1], X[p + 2] - X[q + 2])) } const k = Math.min(40, Math.max(1, Math.ceil(l / .04)));
        for (let i = 0; i <= k; i++)for (let j = 0; j <= k - i; j++) { const u = i / k, w = j / k, x = [0, 1, 2].map(e => X[v[0] + e] * (1 - u - w) + X[v[1] + e] * u + X[v[2] + e] * w); if (x[0] < b1[0] + .01 || x[0] > b1[3] - .01 || x[1] < b1[1] + .01 || x[1] > b1[4] - .01) continue; const o = [0, 1, 2].map(e => P[v[0] + e] * (1 - u - w) + P[v[1] + e] * u + P[v[2] + e] * w); if (av ? o[2] < bx[5] : o[2] > bx[2]) continue; const y = c.er ? c.er[0] + c.er[1] * (x[0] - (bx[0] + bx[3]) / 2) : 0; if (av ? o[2] < bx[5] + .04 : o[2] > bx[2] - .04) continue; const e = c.er ? av ? x[2] - bx[5] + y : bx[2] + y - x[2] : av ? x[2] - b1[5] : b1[2] - x[2]; if (e < gap) { gap = e; r.pt = [o, x, ...v.map(i => [P[i], P[i + 1], P[i + 2]])].map(q => q.map(w => +w.toFixed(2)).join(' ')).join(' | ') } } }
      r.ecart = gap }
    // sans hasard : graines fixes, petites bosses ôtées
    for (let i = 0; i < 24; i++) { if (c.dC[i * 4 + 3] < .18) c.dC[i * 4 + 3] = 0; c.dV[i * 4 + 3] = 7.3 } let q = 0; const cote = /^cote/.test(nom), ds = /ar/.test(nom) ? -1 : 1; for (let i = -4; i <= 4; i++)for (const y of [.3, .5, .7]) { const p = cote ? [hw, T.ride + T.H * y, .1 + i * .2] : [i * .2 * hw, T.ride + T.H * y, ds * hl], e = c.dispAt(...p); q = Math.max(q, cote ? -e[0] : -ds * e[2]) } r.net = q;
    // processeur et carte graphique, hors plis, sur des points au hasard
    c.ch.tw = .02; c.ch.b = [-.02, .03, .04, .01]; c.cru[2] = .1; c.chPut(c.chU); const N = 400, K = new Float32Array(N * 3); for (let i = 0; i < N; i++) { K[i * 3] = (rnd_() * 2 - 1) * hw; K[i * 3 + 1] = T.ride + rnd_() * (T.H + T.cabH); K[i * 3 + 2] = (rnd_() * 2 - 1) * hl } const Z = gpu(K, false, false); let em = 0; for (let i = 0; i < N; i++) { const e = c.dispAt(K[i * 3], K[i * 3 + 1], K[i * 3 + 2]); q = Math.hypot(...[0, 1, 2].map(j => K[i * 3 + j] + e[j] - Z[i * 3 + j])); if (q > em) { em = q; r.pg = [K[i * 3], K[i * 3 + 1], K[i * 3 + 2], ...e, ...[0, 1, 2].map(j => Z[i * 3 + j] - K[i * 3 + j])].map(w => +w.toFixed(4)).join(' ') } } r.cg = em * 1000;
    if (c.nose) r.contact = c.L / 2 - (/ar/.test(nom) ? c.hr : c.hf);
    for (const k in r) if (k[0] !== 'p') r[k] = +r[k].toFixed(3); R[nom] = r }
  Math.random = G0; return { id, LF: +LF.toFixed(2), LR: +LR.toFixed(2), av, mode: !gm ? 'aucun' : gm === c.eng ? (V.pal ? 'modelé' : 'commun') : 'modelé', boite: bx && bx.map(v => +v.toFixed(3)), nb: Q.length / 3, R };
}
(async () => {
  await new Promise(r => srv.listen(0, r));
  const br = await chromium.launch({ ...(A.browser ? { executablePath: A.browser } : {}), args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), pg = await br.newPage();
  await pg.route(/^(?!http:\/\/127).*/, r => r.abort()); if (A.three) await pg.route('**/three.min.js', r => r.fulfill({ path: A.three, contentType: 'text/javascript' }));
  pg.on('pageerror', e => console.log('pageerror', e.message));
  await pg.addInitScript(q => { localStorage.setItem('bf_qset', JSON.stringify({ mat: q, res: 40, sh: 0, rf: 0, gr: 0, cr: 0, dc: 0, pt: 0, li: 0, tx: 0, lod: 0 })); localStorage.setItem('bf_arena', '0') }, +(A.q || 0));
  await pg.goto('http://127.0.0.1:' + srv.address().port + '/', { timeout: 120000 }); await pg.waitForFunction(() => window.__ev, null, { timeout: 180000 });
  const ev = (f, a) => pg.evaluate(([s, x]) => window.__ev('(' + s + ')')(x), [f.toString(), a]);
  let ids = A.ids && A.ids !== 'tous' ? A.ids.split(',') : await ev(() => VEHP.then(() => Object.keys(TYPES))); if (A.part) { const [i, n] = A.part.split('/').map(Number); ids = ids.filter((_, k) => k % n === i) }
  const BT = A.boites && fs.existsSync(A.boites) ? JSON.parse(fs.readFileSync(A.boites, 'utf8')) : {}, out = []; let ko = 0;
  for (const id of ids) { let o; try { o = await ev(mesure, [id, BT[id] || null]) } catch (e) { console.log(id, 'ERREUR', e.message.slice(0, 300)); ko++; continue } out.push(o); const R = o.R, F = [];
    const mx = k => Math.max(...Object.values(R).map(r => r[k] ?? -9)), mn = k => Math.min(...Object.values(R).map(r => r[k] ?? 999));
    if (R.av_cumul.av_p > (o.av ? 43 : 53)) F.push('avant'); if (R.ar_cumul.ar_p > (o.av ? 53 : 43)) F.push('arrière'); if (R.cote_moyen.fl > .08 || R.cote_cumul.fl > .2) F.push('flanc');
    for (const [k, lim] of [['leger', 10], ['moyen', 20], ['gros', 30]]) if (R['av_' + k].av_p > lim || R['ar_' + k].ar_p > lim) F.push('choc ' + k + ' trop profond');
    const N = []; /* à signaler, sans échec */ for (const [k, lim] of [['leger', 5], ['moyen', 12], ['gros', 22]]) for (const e of ['av', 'ar']) { const v = R[e + '_' + k]; if (v[e + '_p'] < lim * .5 && v.net > .03) N.push(v[e] < .01 ? e + '_' + k + ' : tôle non mesurée' : e + '_' + k + ' sous la moitié de la cible') } if (o.nb && mn('ecart') > 8) N.push('aucune tôle en face du bloc');
    if (o.nb) { if (Math.min(mn('blx'), mn('bly'), mn('blz')) < 95) F.push('bloc écrasé'); if (mx('rec') > .101) F.push('recul du bloc'); if (mn('ecart') < .005) F.push('tôle sur le bloc') } if (mx('cg') > 5) F.push('processeur ≠ carte graphique');
    ko += F.length > 0; const p = k => R[k]; console.log(id.padEnd(3), 'av%', ['av_leger', 'av_moyen', 'av_gros', 'av_cumul'].map(k => p(k).av_p.toFixed(0)).join('/'), 'ar%', ['ar_leger', 'ar_moyen', 'ar_gros', 'ar_cumul'].map(k => p(k).ar_p.toFixed(0)).join('/'), 'flanc cm', ['cote_leger', 'cote_moyen', 'cote_gros', 'cote_cumul'].map(k => (p(k).fl * 100).toFixed(0)).join('/'),
      o.nb ? `bloc% ${mn('blx').toFixed(0)}/${mn('bly').toFixed(0)}/${mn('blz').toFixed(0)} recul ${(mx('rec') * 100).toFixed(0)} cm écart ${(mn('ecart') * 100).toFixed(0)} cm` : 'moteur non affiché', 'cpu/gpu ' + mx('cg').toFixed(1) + ' mm', `avec plis affichés : flanc ${(p('cote_cumul').fl_b * 100).toFixed(0)} cm`, F.length ? '✗ ' + F.join(', ') : 'ok', N.length ? '(' + N.join(', ') + ')' : '') }
  if (A.detail) for (const o of out) for (const k in o.R) { const r = o.R[k]; if (r.ecart < .02) console.log(o.id, k, 'écart', r.ecart, 'neuf | posé | triangle :', r.pt); if (r.cg > 1) console.log(o.id, k, 'processeur', r.cg, 'point, recul :', r.pg) }
  if (A.out) fs.writeFileSync(A.out, JSON.stringify(out)); console.log(ko ? 'ECHEC ' + ko : 'OK', out.length, 'véhicules'); await br.close(); srv.close(); process.exit(ko ? 1 : 0);
})().catch(e => { console.error(e); process.exit(2) });
