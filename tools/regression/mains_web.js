// Mains, bras et volant de la vue cockpit, jeu web : banc reproductible (pendant Godot : mains.gd, mêmes scénarios, mêmes mesures).
// node tools/regression/mains_web.js [ids=ht,x4,tr,g1,a6] [q=1] [nuit=1] [size=1280x720] [out=/dossier hors dépôt] [json=/fichier]
//   [scenes=repos,creneau,tenu,avant,lateral,vitesses] [film=1] [pas=2] [arene=1] [docs=/autre/docs] [three=/chemin/three.min.js] [mob=1]
// La voiture est immobile, le braquage suit la loi du jeu (yr × 1,17 par seconde) et les secousses passent par Car.hurt : seule la vue
// intérieure est calculée, à pas fixe (fps=30, 60 ou 120). Fonctionne aussi sur l'ancien habitacle (gants soudés au volant) pour l'état « avant ».
// partie=20 : en plus, vraie partie de 20 s en vue cockpit (gaz, gauche-droite, chocs réels et chocs forcés avant et de côté) : mêmes critères à chaque image.
// Mesures : longueur du bras et de l'avant-bras, angle du poignet, jeu et pénétration de la main serrée sur la jante, contacts interdits
// (branches, planche, combiné, portière), réponse du volant, saut maximal d'une main, main serrée présente, vue dégagée, mains à l'image.
// Passage des vitesses (vitesses, vitvirage) : montée des rapports, rétrogradages, marche arrière, en ligne droite puis en sinuant. Le pommeau
// affiché reste dans la paume (2 mm), le levier ne bouge que tenu, chaque rapport est montré, la main serrée n'entre pas dans le pommeau (3 mm).
// Geste humain, à chaque image : torsion de l'avant-bras 90 degrés au plus, coude plié de 20 à 155 degrés, poignet 3,4 m/s et 240 m/s² au plus
// (90 m/s² pour la main du levier en ligne droite). Contacts mesurés aussi à l'aller, au pommeau et au retour (captures id_vitesses_*.jpg).
// Manche : mesurée avec ses correctifs (mc : dose de chacun, tools/blender/manches.py), comme la carte graphique l'affiche.
// Fichier json : mêmes instants que mains.gd, qui compare (2 degrés, 5 mm et 0,05 de dose au plus). Finit par « MAINS OK » ou « MAINS ECHEC n ».
const fs = require('fs'), path = require('path'), http = require('http');
const { chromium } = require('playwright');
const A = Object.fromEntries(process.argv.slice(2).map(a => { const i = a.indexOf('='); return [a.slice(0, i), a.slice(i + 1)]; }));
const [W, H] = (A.size || '1280x720').split('x').map(Number), Q = +(A.q || 1), FPS = +(A.fps || 60), IDS = (A.ids || 'ht,x4,tr,g1,a6').split(',');
const DOCS = A.docs || path.join(__dirname, '..', '..', 'docs'), SC = A.scenes ? A.scenes.split(',') : null;
const MIME = { html: 'text/html', json: 'application/json', jpg: 'image/jpeg', png: 'image/png', webp: 'image/webp', glb: 'model/gltf-binary', js: 'text/javascript' };
if (A.out) fs.mkdirSync(A.out, { recursive: true });
const srv = http.createServer((q, r) => fs.readFile(path.join(DOCS, decodeURIComponent(q.url.split('?')[0]).replace(/^\/$/, '/index.html')), (e, b) => {
  if (e) { r.writeHead(404); r.end(); return }
  if (/^\/($|index|\?)/.test(q.url)) b = Buffer.from(b.toString().replace('newMatch(true);requestAnimationFrame(loop);', 'newMatch(true);requestAnimationFrame(loop);window.__ev=s=>eval(s);'));
  r.writeHead(200, { 'Content-Type': q.url === '/' || q.url[1] === '?' ? 'text/html' : MIME[q.url.split('?')[0].split('.').pop()] || 'application/octet-stream' }); r.end(b);
}));

// ---- fonctions jouées dans la page (accès aux variables du jeu par eval)
/* prépare la voiture : partie figée, cockpit monté, aucune secousse en cours */
function pageSetup() {
  state = 'pause'; prevState = 'play'; const c = player; c.hold = true; c.vx = c.vz = c.w = 0; c.axL = c.ayX = 0; Object.assign(c.vs, { p: 0, pv: 0, r: 0, rv: 0, y: 0, yv: 0 }); c.steer = 0; c.vf = c.mud = c.slipR = 0; c.gear = 1; c.in.thr = 0; cam.mode = 3; cam.shake = 0;
  const ck = cockpit(c); if (!ck) return null; if (!ck.on) ck.show(true); simT = Math.max(simT, 20);
  /* mêmes horloges à chaque scénario et dans les deux jeux */ if (ck.lev) { const S = ck.hd.S; CK.br.reset(S, 0, 1); Object.assign(S, { t: 0, s: 0, br: 0, rk: 0, nr: 0, rand: .4, ng: 0 }) }
  const T = c.T; return { n: T.gears.length, yr: T.yr, lock: ck.lock, neuf: !!ck.hd, truck: T.cat === 'truck' };
}
/* état des bras dans le repère de la voiture : épaule, coude, poignet, axe de la main, appui sur la jante */
function pageProbe() {
  const c = player, ck = c.ck, r = a => a.map(v => +v.toFixed(5)), o = { w: ck.spin.rotation.z, st: c.steer, h: [] };
  /* longueurs à l'échelle du kit : un habitacle modelé (clé hab) agrandit volant et bras ensemble */
  if (ck.hd) { const H = ck.hd, z = H.mesh.scale.x; o.t = H.S.t; const r = a => a.map(v => +(v / z).toFixed(5)); for (let s = 0; s < 2; s++) { const h = H.h[s]; o.h.push({ sh: r(H.pt(s, 'sh')), el: r(H.pt(s, 'el')), wr: r(H.pt(s, 'wr')), ax: H.pt(s, 'ax').map(v => +v.toFixed(5)), gp: r(H.pt(s, 'gp')), a: +h.wa.toFixed(5), g: +h.g.toFixed(4), m: h.m, psi: +h.psi.toFixed(5), sl: +h.sl.toFixed(5), ta: +(h.ta || 0).toFixed(4), mc: h.mc && [...h.mc].map(v => +v.toFixed(4)), u: +(h.u || 0).toFixed(4), gl: +(h.gl || 0).toFixed(4) }) }
    if (ck.lev) { const l = ck.lev, S = H.S, i = S.L.i, B = H.bones, w = (i * 20 + 4) * 16, c = CK.br.D.levier.c, x = c[0] * (i ? -1 : 1), m = H.mesh.position, k = new THREE.Vector3(l.k.x, l.k.y, l.k.z).applyMatrix4(l.m.matrix); o.gs = S.gs; o.gk = [...S.gk]; o.li = i; o.pom = k.toArray().map(v => +(v / z).toFixed(5)); o.pau = [0, 1, 2].map(r => +((B[w + r] * x + B[w + 4 + r] * c[1] + B[w + 8 + r] * c[2] + B[w + 12 + r]) + [m.x, m.y, m.z][r] / z).toFixed(5)) }
    return o }
  ck.piv.updateMatrix(); ck.spin.updateMatrix(); const M = new THREE.Matrix4().multiplyMatrices(ck.piv.matrix, ck.spin.matrix), col = (m, k) => [m.elements[k * 4], m.elements[k * 4 + 1], m.elements[k * 4 + 2]], R = ck.lock > 2 ? .235 : .18;
  for (let s = 0; s < 2; s++) { const U = ck.arms[s * 2].matrix, F = ck.arms[s * 2 + 1].matrix, sh = col(U, 3), el = col(F, 3), d = col(F, 2), wr = el.map((v, i) => v + d[i]), th = s ? Math.PI - Math.PI / 30 : Math.PI / 30,
    ax = new THREE.Vector3(-Math.cos(th) * .012, -Math.sin(th) * .012, .045).transformDirection(M), n = Math.hypot(...d), gp = new THREE.Vector3(Math.cos(th) * R, Math.sin(th) * R, 0).applyMatrix4(M);
    o.h.push({ sh: r(sh), el: r(el), wr: r(wr), ax: r(ax.toArray()), gp: r(gp.toArray()), a: +Math.acos(Math.min(1, (d[0] * ax.x + d[1] * ax.y + d[2] * ax.z) / n)).toFixed(5), g: 1, m: 0, psi: th, sl: 0 }) }
  return o;
}
/* une suite d'images : cmd(t) = braquage demandé ; ev = { image: choc } */
function pageRun([n, dt, cmd, ev, gf]) {
  const c = player, ck = c.ck, q = c.T.yr * 1.17 * dt, f = eval(cmd), gg = gf && eval(gf), out = [];
  for (let i = 0; i < n; i++) {
    if (ev && ev[i]) { const [px, pz, nx, nz, dv] = ev[i], h = c.h, s = Math.sin(h), k = Math.cos(h), W = (x, z) => [x * k + z * s, -x * s + z * k], p = W(px * c.W / 2, pz * c.T.L / 2), N = W(nx, nz), al = c.alive, hp = c.hp, J = dv * c.m;
      const rnd0 = Math.random; Math.random = () => .99; try { c.hurt(c.x + p[0], c.z + p[1], N[0], N[1], .5 * J * dv, null, true, J) } finally { Math.random = rnd0 } c.hp = hp }
    if (gg) { /* [rapport, régime rapporté au seuil de montée] : la vitesse qui va avec */ let [g, u] = gg(i * dt); const T = c.T; g = Math.min(g, T.gears.length); c.gear = g; c.in.thr = g > 0 ? 1 : 0; c.vf = g > 0 ? u * .92 * T.red * T.wr / (T.gears[g - 1] * T.fin * 9.549) : -3 }
    c.steer += Math.max(-q, Math.min(q, f(i * dt) - c.steer)); c.vis(dt); ck.upd(dt); out.push(window.__probe()) }
  return out;
}
/* sommets affichés des bras, repère de la voiture : { P, I, k } ; k = 0 gant, 1 manche (par triangle), h = main (0, 1) par sommet */
function pageSkin() {
  const ck = player.ck, P = [], I = [], K = [], S = []; const put = (geo, m, skin) => { const p = geo.attributes.position, v0 = P.length / 3, v = new THREE.Vector3();
    for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); if (skin) skin(v, i, geo); if (m) v.applyMatrix4(m); P.push(v.x, v.y, v.z); S.push(skin ? geo.userData.sd[i] : m.sd || 0) }
    const ix = geo.index.array; for (const g of geo.groups) for (let i = g.start; i < g.start + g.count; i += 3) { I.push(ix[i] + v0, ix[i + 1] + v0, ix[i + 2] + v0); K.push(geo.userData.mats[g.materialIndex] === 'ck_glove' ? 0 : 1) } };
  if (ck.hd) { const H = ck.hd, m = new THREE.Matrix4().copy(H.mesh.matrix), B = H.bones, a = new THREE.Vector3(), b = new THREE.Vector3(), M = new THREE.Matrix4();
    put(H.mesh.geometry, m, (v, i, g) => { const J = g.attributes.skinIndex.array, Q = g.attributes.skinWeight, q = [Q.getX(i), Q.getY(i), Q.getZ(i), Q.getW(i)].map(x => Q.normalized ? x / 255 : x); /* correctifs de la manche, comme la carte graphique */ if (g.userData.cor) { const c = H.h[g.userData.sd[i]].mc; for (let k = 0; k < 4; k++) if (c[k] > 0) { const e = g.attributes['ckP' + k].array; for (let r = 0; r < 3; r++) v.setComponent(r, v.getComponent(r) + e[i * 4 + r] / 32767 * c[k]) } } a.set(0, 0, 0); for (let k = 0; k < 4; k++) if (q[k] > 0) { M.fromArray(B, J[i * 4 + k] * 16); a.addScaledVector(b.copy(v).applyMatrix4(M), q[k]) } v.copy(a) }) }
  else { ck.piv.updateMatrix(); ck.spin.updateMatrix(); const M = new THREE.Matrix4().multiplyMatrices(ck.piv.matrix, ck.spin.matrix); for (let s = 0; s < 2; s++) { M.sd = s; put(CK.kit['glove_' + (ck.lock > 2 ? 'truck' : 'car') + (s ? '_R' : '_L')], M); for (let j = 0; j < 2; j++) { const q = ck.arms[s * 2 + j].matrix; q.sd = s; put(ck.arms[0].geometry, q) } } }
  return { P: new Float32Array(P), I, K, S };
}
/* mesures lourdes à un instant : vue dégagée, mains à l'image, contact avec la jante, contacts interdits */
function pageMeas() {
  const c = player, ck = c.ck, f = ckFit(c.T.id), E = f.eye, G = window.__skin(), out = {}, truck = ck.lock > 2 && (!c.T.hab || ckHab(c.T.id).volant.userData.nd.extras.bras === 'truck') /* camion à habitacle modelé et bras de voiture : jante du kit */, V = (x, y, z) => new THREE.Vector3(x, y, z);
  // vue : œil au repos, regard du jeu (0,3 m plus bas à 12 m), 68 degrés en paysage, 88 en portrait
  const view = (asp, fov) => { const h = 240, w = Math.round(h * asp), buf = new Uint8Array(w * h), zb = new Float32Array(w * h).fill(1e9), t = Math.tan(fov * Math.PI / 360), pi = Math.atan(.3 / 12), cp = Math.cos(pi), sp = Math.sin(pi);
    const pr = (x, y, z) => { x -= E.x; y -= E.y; z -= E.z; const Z = z * cp - y * sp, Y = y * cp + z * sp; return [(-x / (Z * t * asp) * .5 + .5) * w, (.5 - Y / (Z * t) * .5) * h, Z] };
    const tri = (a, b, d, k) => { if (a[2] < .07 || b[2] < .07 || d[2] < .07) return; const x0 = Math.max(0, Math.floor(Math.min(a[0], b[0], d[0]))), x1 = Math.min(w - 1, Math.ceil(Math.max(a[0], b[0], d[0]))), y0 = Math.max(0, Math.floor(Math.min(a[1], b[1], d[1]))), y1 = Math.min(h - 1, Math.ceil(Math.max(a[1], b[1], d[1]))), ar = (b[0] - a[0]) * (d[1] - a[1]) - (b[1] - a[1]) * (d[0] - a[0]); if (Math.abs(ar) < 1e-9) return;
      for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) { const X = x + .5, Y = y + .5, u = ((b[0] - X) * (d[1] - Y) - (b[1] - Y) * (d[0] - X)) / ar, v = ((d[0] - X) * (a[1] - Y) - (d[1] - Y) * (a[0] - X)) / ar, q = 1 - u - v; if (u < 0 || v < 0 || q < 0) continue; const z = u * a[2] + v * b[2] + q * d[2], i = y * w + x; if (z < zb[i]) { zb[i] = z; buf[i] = k } } };
    const poly = (L, fn) => { const p = L.map(q => pr(...q)); let n = 0, m = 0; for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { let s = 0, o = 1; for (let i = 0; i < 4; i++) { const a = p[i], b = p[(i + 1) % 4], z = (b[0] - a[0]) * (y + .5 - a[1]) - (b[1] - a[1]) * (x + .5 - a[0]); if (i && z * s < 0) { o = 0; break } if (z) s = z } if (o) { n++; if (!buf[y * w + x]) m++ } } return n ? +(m / n * 100).toFixed(2) : 100 };
    const N = [0, 0], T = [0, 0], pv = i => pr(G.P[i * 3], G.P[i * 3 + 1], G.P[i * 3 + 2]); for (let t3 = 0; t3 < G.K.length; t3++) { const a = G.I[t3 * 3], b = G.I[t3 * 3 + 1], d = G.I[t3 * 3 + 2]; tri(pv(a), pv(b), pv(d), 1 + G.K[t3] + 2 * G.S[a]) }
    // part de chaque gant dans le cadre (points du gant)
    const seen = new Set(); for (let t3 = 0; t3 < G.K.length; t3++) if (!G.K[t3]) for (let k = 0; k < 3; k++) { const i = G.I[t3 * 3 + k]; if (seen.has(i)) continue; seen.add(i); const q = pv(i); T[G.S[i]]++; if (q[2] > .07 && q[0] >= 0 && q[0] < w && q[1] >= 0 && q[1] < h) N[G.S[i]]++ }
    const px = [0, 0, 0, 0, 0]; for (const v of buf) px[v]++;
    const xa = Math.min(f.pb.x !== undefined ? f.pb.x : f.pb[0], .95), x0 = Math.max(-xa, E.x - .5), x1 = Math.min(xa, E.x + .5), k = truck ? [-.36, .8] : [ck.piv.position.y - E.y > -.325 ? -.3 : -.31, .78];
    return { pb: poly([[x0, f.y0, f.zb], [x1, f.y0, f.zb], [x1, f.y1, f.zt], [x0, f.y1, f.zt]]), ci: (!ck.dials || !ck.dials.length) && ck.chf ? (() => { const b = new THREE.Box3(); for (const q of ck.chf) { q.m.geometry.computeBoundingBox(); b.union(q.m.geometry.boundingBox) } const n = b.min, m = b.max; return poly([[n.x, n.y, m.z], [m.x, n.y, m.z], [m.x, m.y, n.z], [n.x, m.y, n.z]]) })() /* vitesse seulement chiffrée : la zone des chiffres */ : ck.dials && ck.dials.length ? (() => { const a = ck.dials.map(d => d.m.parent.matrix.elements).slice(0, 2), X = a.map(e => e[12]), y = a[0][13], z = a[0][14], d = .05; return poly([[Math.min(...X) - d, y - d, z], [Math.max(...X) + d, y - d, z], [Math.max(...X) + d, y + d, z], [Math.min(...X) - d, y + d, z]]) })() : poly([[E.x - .2, E.y + k[0] - .075, E.z + k[1]], [E.x + .2, E.y + k[0] - .075, E.z + k[1]], [E.x + .2, E.y + k[0] + .075, E.z + k[1]], [E.x - .2, E.y + k[0] + .075, E.z + k[1]]]), cadre: N.map((n, i) => +(n / T[i] * 100).toFixed(1)), gant: [px[1], px[3]].map(v => +(v / (w * h) * 100).toFixed(2)), manche: [px[2], px[4]].map(v => +(v / (w * h) * 100).toFixed(2)) } };
  out.vue = view(16 / 9, 68); out.portrait = view(9 / 19.5, 88);
  // contact : distance signée de chaque point du gant à la jante (section elliptique), en mm
  const Mi = new THREE.Matrix4().multiplyMatrices(ck.piv.matrix, ck.spin.matrix).invert(), R = truck ? .235 : .18, r = truck ? .0135 : .0155, rz = truck ? .015 : .019, v = V(0, 0, 0);
  /* volant à méplat (habitacle_ck.py, tore) : distance au contour, comptée du côté de sa normale */
  const MP = c.T.hab && ckHab(c.T.id).volant.userData.nd.extras.meplat, CT = MP && Array.from({ length: 721 }, (_, i) => { const a = i * Math.PI / 360, X = R * Math.cos(a), Y = R * Math.sin(a), y0 = MP[1] - MP[0]; return [X, Y < y0 ? y0 - MP[1] * Math.tanh((y0 - Y) / MP[1]) : Y] });
  const ray = (x, y) => { if (!MP || y > MP[1] - MP[0] + .03) return Math.hypot(x, y) - R; let b = 1e9, s = 1; for (let i = 360; i < 720; i++) { const [p, q] = CT[i], u = CT[i + 1][0] - p, v = CT[i + 1][1] - q, t = Math.max(0, Math.min(1, ((x - p) * u + (y - q) * v) / (u * u + v * v))), e = x - p - t * u, f = y - q - t * v, l = Math.hypot(e, f); if (l < b) { b = l; s = e * v - f * u < 0 ? -1 : 1 } } return b * s };
  const sd = (x, y, z) => { const d = ray(x, y); let k = Math.atan2(z / rz, d / r); for (let i = 0; i < 4; i++) { const cx = r * Math.cos(k), cz = rz * Math.sin(k), ex = d - cx, ez = z - cz, tx = -r * Math.sin(k), tz = rz * Math.cos(k), g = -(ex * tx + ez * tz), hh = tx * tx + tz * tz + ex * cx + ez * cz; k -= g / Math.max(hh, 1e-7) } const cx = r * Math.cos(k), cz = rz * Math.sin(k), l = Math.hypot(d - cx, z - cz); return (d / r) ** 2 + (z / rz) ** 2 < 1 ? -l : l };
  const zn = ck.hd && ck.hd.mesh.geometry.userData.zn, gl = new Set(); for (let t3 = 0; t3 < G.K.length; t3++) if (!G.K[t3]) for (let k = 0; k < 3; k++) gl.add(G.I[t3 * 3 + k]);
  // chaque facette est mesurée à ses sommets, au milieu de ses côtés et en son centre : en Low, une facette touche la jante sans que ses sommets la touchent
  { const L = [0, 1].map(() => ({ pen: 1e9, z: {} })), pt = (s, q, l) => { let x = 0, y = 0, w = 0; for (const i of l) { x += G.P[i * 3]; y += G.P[i * 3 + 1]; w += G.P[i * 3 + 2] } v.set(x, y, w).multiplyScalar(1 / l.length).applyMatrix4(Mi); if (Math.abs(v.z) > .06) return; const d = sd(v.x, v.y, v.z) * 1000, o = L[s]; o.pen = Math.min(o.pen, d); if (!(o.z[q] <= d)) o.z[q] = d };
    for (let t3 = 0; t3 < G.K.length; t3++) if (!G.K[t3]) { const a = G.I[t3 * 3], b = G.I[t3 * 3 + 1], c = G.I[t3 * 3 + 2], s = G.S[a], q = zn ? zn[a] : 0; for (const l of [[a], [b], [c], [a, b], [b, c], [c, a], [a, b, c]]) pt(s, zn && l.length < 2 ? zn[l[0]] : q, l) }
    out.main = L.map(o => ({ pen: +Math.max(0, -o.pen).toFixed(2), jeu: Object.fromEntries(Object.entries(o.z).map(([k, d]) => [k, +d.toFixed(2)])) })) }
  // contacts interdits : arêtes des gants et des manches qui traversent une branche, la planche, le combiné, la colonne ; portière
  const bad = {}, RC2 = new THREE.Raycaster(), hit = (name, geo, inv, keep, test) => { const me = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ side: THREE.DoubleSide })), a = V(0, 0, 0), b = V(0, 0, 0), d = V(0, 0, 0); if (!geo.boundingBox) geo.computeBoundingBox(); const bx = geo.boundingBox.clone().expandByScalar(.004); me.material = geo.groups.map(() => me.material); let n = 0, w = '';
    for (let t3 = 0; t3 < G.K.length; t3++) { if (!test(t3)) continue; for (let k = 0; k < 3; k++) { const i = G.I[t3 * 3 + k], j = G.I[t3 * 3 + (k + 1) % 3]; if (i > j) continue; a.set(G.P[i * 3], G.P[i * 3 + 1], G.P[i * 3 + 2]).applyMatrix4(inv); b.set(G.P[j * 3], G.P[j * 3 + 1], G.P[j * 3 + 2]).applyMatrix4(inv); if (!bx.containsPoint(a) && !bx.containsPoint(b)) continue; const l = d.subVectors(b, a).length(); if (l < 1e-6) continue; RC2.set(a, d.divideScalar(l)); RC2.near = 0; RC2.far = l; const L = []; me.raycast(RC2, L); if (L.some(q => keep(geo.userData.mats[q.face.materialIndex], q.point))) n++ } } if (n) bad[name] = n };
  const wheel = CK.kit[truck ? 'wheel_truck' : 'wheel_car'], F = CK.fam[ckFam(c.T.id)], inv = n => { const o = ck.g.getObjectByName(n); /* matrice posée à la main : ne pas la recalculer */ return new THREE.Matrix4().copy(n === 'column' ? ck.piv.matrix : o.matrix).invert() };
  /* habitacle modelé : son volant, et toutes ses pièces fixes en avant de l'œil (planche, combiné, colonne, console, montants) */
  const HB = c.T.hab && ckHab(c.T.id);
  if (HB) { hit('branche', HB.volant, Mi, (m, p) => Math.hypot(p.x, p.y) < R - r - .004, t3 => !G.K[t3]); 
    // 22 000 triangles : rangés en cases de 4 cm, chaque arête ne voit que ceux de ses cases
    const g = HB.fixe, p = g.attributes.position.array, ix = g.index.array, K = new Map(), c4 = v => Math.floor(v / .04), cells = (lo, hi, f) => { for (let x = c4(lo[0]); x <= c4(hi[0]); x++) for (let y = c4(lo[1]); y <= c4(hi[1]); y++) for (let z = c4(lo[2]); z <= c4(hi[2]); z++) f((x + 500) * 1e6 + (y + 500) * 1e3 + z + 500) };
    const at = (A, i) => [A[i * 3], A[i * 3 + 1], A[i * 3 + 2]], box = L => [0, 1].map(q => [0, 1, 2].map(k => Math[q ? 'max' : 'min'](...L.map(v => v[k]))));
    for (let i = 0; i < ix.length; i += 3) { const L = [at(p, ix[i]), at(p, ix[i + 1]), at(p, ix[i + 2])], [lo, hi] = box(L); if (hi[2] < E.z + .25) continue; const t = L.map(q => V(...q)); cells(lo, hi, k => K.has(k) ? K.get(k).push(t) : K.set(k, [t])) }
    const ray = new THREE.Ray(), h = V(0, 0, 0); let n = 0;
    for (let t3 = 0; t3 < G.K.length; t3++) for (let k = 0; k < 3; k++) { const i = G.I[t3 * 3 + k], j = G.I[t3 * 3 + (k + 1) % 3]; if (i > j) continue; const a = at(G.P, i), b = at(G.P, j), [lo, hi] = box([a, b]); if (hi[2] < E.z + .25) continue;
      ray.origin.set(...a); ray.direction.set(...b).sub(ray.origin); const l = ray.direction.length(); if (l < 1e-6) continue; ray.direction.divideScalar(l); let ok = 0; cells(lo, hi, q => { if (!ok) for (const t of K.get(q) || []) if (ray.intersectTriangle(t[0], t[1], t[2], false, h) && h.distanceTo(ray.origin) <= l && h.z > E.z + .25) { ok = 1; break } }); n += ok }
    if (n) bad.habitacle = n }
  else { hit('branche', wheel, Mi, (m, p) => Math.hypot(p.x, p.y) < R - r - .004, t3 => !G.K[t3]); hit('planche', F.dash, inv('dash'), () => true, () => true); hit('combine', CK.kit.binnacle, inv('binnacle'), () => true, () => true); hit('colonne', CK.kit.column, inv('column'), () => true, () => true) }
  let door = 0; for (let i = 0; i < G.P.length; i += 3) if (Math.abs(G.P[i]) > f.body_in - .02) door++; if (door) bad.portiere = door; out.interdit = bad;
  /* levier : aucune main ni manche ne le traverse, sauf la main qui le tient ; elle, son enfoncement dans le pommeau (mm, ellipsoïde) et le jeu de chaque zone */
  if (ck.lev) { const l = ck.lev, S = ck.hd.S, q = S.h[S.L.i], held = q.m === 3 && q.gl > .95, near = q.m === 3 && q.u > .6, P = CK.br.D.lois.levier.pommeau, z = ck.hd.mesh.scale.x;
    if (!near) hit('levier', l.m.geometry, new THREE.Matrix4().copy(l.m.matrix).invert(), () => true, () => true);
    else hit('levier', l.m.geometry, new THREE.Matrix4().copy(l.m.matrix).invert(), () => true, t3 => G.S[G.I[t3 * 3]] !== S.L.i);
    if (held) { const k = l.k.clone().applyMatrix4(l.m.matrix), j = {}; let pen = 0; for (let t3 = 0; t3 < G.K.length; t3++) if (!G.K[t3] && G.S[G.I[t3 * 3]] === S.L.i) for (let e = 0; e < 3; e++) { const i = G.I[t3 * 3 + e], X = (G.P[i * 3] - k.x) / z, Y = (G.P[i * 3 + 1] - k.y) / z, Z = (G.P[i * 3 + 2] - k.z) / z, n = Math.hypot(X / P.r, Y / P.h, Z / P.r), d = (1 - 1 / Math.max(n, 1e-6)) * Math.hypot(X, Y, Z) * 1000, w = zn ? zn[i] : 0; pen = Math.max(pen, -d); if (!(j[w] <= d)) j[w] = +d.toFixed(2) } out.pommeau = { pen: +pen.toFixed(2), jeu: j } } }
  return out;
}

const SCEN = {
  repos: [-1, -.5, 0, .5, 1].map(v => ['fixe' + v, 90, `t=>${v}`]),
  creneau: [['creneau', 150, 't=>t<.1?0:t<.6?-1:t<1.1?1:t<1.35?-1:t<1.6?1:0']],
  tenu: [['tenu', 210, 't=>t<.1?0:t<2?1:0']],
  avant: [['avant', 75, 't=>0', { 6: [0, 1, 0, -1, 7] }]],
  lateral: [['lateral', 75, 't=>0', { 6: [1, 0, -1, 0, 6] }]],
  vitesses: [['vitesses', 384, 't=>0'], ['vitvirage', 384, 't=>.4*Math.sin(t*2.6)']],
};
/* 1, 2, 3 en accélérant, 2, 1 en ralentissant, puis marche arrière */
const VIT = 't=>t<.9?[1,.55+.45*t/.9]:t<2.1?[2,.55+.45*(t-.9)/1.2]:t<3.3?[3,.62-.1635*(t-2.1)/1.2]:t<4.3?[2,.75-.2935*(t-3.3)]:t<5?[1,.6-.4*(t-4.3)/.7]:[-1,0]';
(async () => {
  await new Promise(r => srv.listen(0, r));
  const br = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const all = {}; let bad = 0; const fail = (w, v) => { bad++; console.log('MAINS ECHEC', w, v) };
  const one = async id => {
    const cx = await br.newContext({ viewport: { width: W, height: H } }), pg = await cx.newPage();
    await pg.route(/^(?!http:\/\/127).*/, r => /three\.min\.js/.test(r.request().url()) && A.three ? r.fulfill({ path: A.three, contentType: 'text/javascript' }) : r.abort());
    pg.on('pageerror', e => fail(id, 'pageerror ' + e.message)); pg.on('console', m => { if (m.type() === 'error' && !/ERR_FAILED|fonts|favicon/.test(m.text())) fail(id, 'console ' + m.text().slice(0, 400)) });
    await pg.addInitScript(([q, night, id, AR]) => { const P = [{ mat: 0, res: 60, sh: 1, rf: 0, gr: 0, cr: 40, dc: 40, pt: 50, li: 0, tx: 0, lod: 3, fi: 0 }, { mat: 1, res: 100, sh: 3, rf: 0, gr: 0, cr: 80, dc: 70, pt: 75, li: 0, tx: 1, lod: 2, fi: 0 }, { mat: 2, res: 100, sh: 5, rf: 1, gr: 70, cr: 100, dc: 100, pt: 100, li: 2, tx: 2, lod: 2, fi: 0 }, { mat: 3, res: 100, sh: 5, rf: 2, gr: 100, cr: 100, dc: 100, pt: 100, li: 2, tx: 3, lod: 1, fi: 0 }][q];
      const set = (k, v) => localStorage.setItem('bf_' + k, JSON.stringify(v)); set('qset', Object.assign(P, { ar: 0 })); set('arena', AR); set('night', night); set('wx', 'clear'); set('type', id); set('mode', 'classic'); set('opp', 1);
      let s = 4242; Math.random = () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296 } }, [Q, A.nuit === '1', id, +(A.arene || 1)]);
    const ev = (fn, arg) => pg.evaluate(([f, a]) => window.__ev('(' + f + ')')(a), [fn.toString(), arg]);
    await pg.goto('http://127.0.0.1:' + srv.address().port + '/' + (A.mob === '1' ? '?mob=1' : ''), { timeout: 120000 });
    await pg.waitForFunction(() => window.__ev && window.__ev('cars.length>0&&state!=="load"'), null, { timeout: 120000 });
    await ev(() => { const r = renderer.render.bind(renderer); renderer.render = (s, c) => { if (window.__draw) r(s, c) }; return Promise.all([VEHP, CKP]).then(() => 0) });
    await ev(id => { pType = id; startGame(); return 0 }, id);
    await pg.waitForFunction(() => window.__ev('state==="count"||state==="play"'), null, { timeout: 60000 });
    const I = await ev(pageSetup); if (!I) return fail(id, 'pas de cockpit');
    await pg.evaluate(([a, b]) => { window.__probe = window.__ev('(' + a + ')'); window.__skin = window.__ev('(' + b + ')') }, [pageProbe.toString(), pageSkin.toString()]);
    const shot = async n => { if (!A.out) return; await ev(() => { cam.shake = 0; focusCar = player; updCam(1e-6); if (NIGHT) headUpd(); camera.updateMatrixWorld(); window.__draw = true; renderer.render(scene, camera); window.__draw = false; window.__png = renderer.domElement.toDataURL('image/jpeg', .92); return 0 }); fs.writeFileSync(path.join(A.out, n), Buffer.from((await pg.evaluate(() => window.__png)).split(',')[1], 'base64')) };
    const R = { info: I, serie: {}, mes: {} }, dt = 1 / FPS, fx = n => Math.round(n * FPS / 60), lg = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]), D = 180 / Math.PI;
    const st = { bras: [9, 0], avb: [9, 0], tenue: 0, reprise: 0, saut: 0, seul: 0, torsion: 0, coude: [180, 0], vit: 0, acc: 0, levier: 0, paume: 0, libre: 0, gestes: 0, manque: 0 };
    const eat = (n, S) => { R.serie[n] = S; S.forEach((o, i) => { let hold = 0; o.h.forEach((h, k) => { const u = lg(h.sh, h.el), f = lg(h.el, h.wr); st.bras = [Math.min(st.bras[0], u), Math.max(st.bras[1], u)]; st.avb = [Math.min(st.avb[0], f), Math.max(st.avb[1], f)]; if (h.m === 0) st.tenue = Math.max(st.tenue, h.a * D); else st.reprise = Math.max(st.reprise, h.a * D); if (h.m === 0 && h.g >= .9) hold = 1; if (i) { const p = S[i - 1].h[k], q = h.m === 3 || p.m === 3 ? 'wr' : 'gp'; /* main au levier : son poignet */ st.saut = Math.max(st.saut, lg(h[q], p[q]) * 100 * FPS / 60) } }); if (!hold) st.seul++ });
      if (I.neuf) S.forEach((o, i) => { o.h.forEach((h, k) => { const a = [0, 1, 2].map(c => h.sh[c] - h.el[c]), b = [0, 1, 2].map(c => h.wr[c] - h.el[c]), f = 180 - Math.acos((a[0] * b[0] + a[1] * b[1] + a[2] * b[2]) / Math.hypot(...a) / Math.hypot(...b)) * D; st.coude = [Math.min(st.coude[0], f), Math.max(st.coude[1], f)]; st.torsion = Math.max(st.torsion, Math.abs(h.ta) * D);
          if (i > 1) { const p = S[i - 1].h[k], q = S[i - 2].h[k]; st.vit = Math.max(st.vit, lg(h.wr, p.wr) * FPS); const ac = Math.hypot(...h.wr.map((v, c) => v - 2 * p.wr[c] + q.wr[c])) * FPS * FPS; if (!/avant|lateral/.test(n)) st.acc = Math.max(st.acc, ac); if (n === 'vitesses') st.levier = Math.max(st.levier, ac) } });
        if (o.pom) { const h = o.h[o.li], p = i ? S[i - 1] : o; if (h.gl > .95) st.paume = Math.max(st.paume, lg(o.pom, o.pau) * 1000); if (Math.hypot(o.gk[0] - p.gk[0], o.gk[1] - p.gk[1]) > 1e-6 && (h.gl < .75 || h.u < .98)) st.libre++; if (i && h.m === 3 && p.h[o.li].m !== 3) st.gestes++ } });
      if (n === 'vitesses') { const F = eval(VIT), vu = new Set(S.map(o => o.gs)); for (const g of [2, 3, -1]) if (!vu.has(Math.min(g, I.n))) st.manque++; if (S.at(-1).gs !== -1) st.manque++ } };
    for (const [grp, L] of Object.entries(SCEN)) { if (SC && !SC.includes(grp)) continue;
      for (const [n, k, cmd, evs] of L) {
        await ev(pageSetup); await ev(pageRun, [fx(60), dt, 't=>0']);
        if (grp === 'repos') { eat(n, await ev(pageRun, [fx(k), dt, cmd])); R.mes[n] = await ev(pageMeas); await shot(`${id}_${n}.jpg`) }
        else if (grp === 'avant' || grp === 'lateral') { const e = Object.fromEntries(Object.entries(evs).map(([i, v]) => [fx(+i), v])); const S = await ev(pageRun, [fx(11), dt, cmd, e]); await shot(`${id}_${n}.jpg`); eat(n, S.concat(await ev(pageRun, [fx(k - 11), dt, cmd]))) }
        else if (A.film === '1' && A.out) { let S = []; const p = +(A.pas || 2); for (let i = 0; i < k; i += p) { S = S.concat(await ev(pageRun, [p, dt, `t=>(${cmd})(t+${i / 60})`, null, grp === 'vitesses' && `t=>(${VIT})(t+${i / 60})`])); await shot(`${id}_${n}_${String(i / p).padStart(3, '0')}.jpg`) } eat(n, S) }
        else eat(n, await ev(pageRun, [fx(k), dt, cmd, null, grp === 'vitesses' && VIT])) } }
    // passage de vitesse : contacts et captures à l'aller, au pommeau, pendant le mouvement et au retour (mêmes images rejouées)
    if (I.neuf && R.serie.vitesses) { const S = R.serie.vitesses, L = S[0].li, u = S.map(o => o.h[L]), a = u.findIndex(h => h.u > .05), T = [['aller', u.findIndex(h => h.u > .3)], ['pose', u.findIndex(h => h.u > .75)], ['tenu', u.findIndex(h => h.gl > .97)], ['passe', S.findIndex((o, i) => i && u[i].gl > .95 && o.gs !== S[i - 1].gs)], ['retour', u.findIndex((h, i) => i > a && h.m === 3 && h.u < .5 && u[i - 1].u > h.u)]]; let i0 = 0; await ev(pageSetup); await ev(pageRun, [fx(60), dt, 't=>0']);
      for (const [w, i] of T.filter(q => q[1] >= 0).sort((a, b) => a[1] - b[1])) { if (i >= i0) await ev(pageRun, [i + 1 - i0, dt, 't=>0', null, `t=>(${VIT})(t+${i0 / FPS})`]); i0 = Math.max(i0, i + 1); R.mes['vitesses_' + w] = await ev(pageMeas); await shot(`${id}_vitesses_${w}.jpg`) } }
    if (A.partie && I.neuf) { // vraie partie : la voiture roule au clavier, chaque image de la vue intérieure est relevée
      const P = await ev(async sec => { const c = player, H = c.ck.hd, up = c.ck.upd, hit = H.hit, L = []; let n = 0, last = 0, k = 0; for (const o of cars) o.hold = false; H.hit = (x, z, v) => { n++; hit(x, z, v) }; c.ck.upd = d => { up(d); L.push([d, c.steer, window.__probe()]) };
        prevState = state; state = 'play'; cam.mode = 3; const t0 = simT; let t1 = 0; const T0 = performance.now();
        while (simT - t0 < sec && c.alive && performance.now() - T0 < sec * 4000) { await new Promise(r => setTimeout(r, 30)); const t = simT - t0; keys.ArrowUp = t % 6 < 4.5; keys.ArrowDown = !keys.ArrowUp; const s = Math.floor(t / .7) % 4; keys.ArrowLeft = s === 1; keys.ArrowRight = s === 3; c.hp = Math.max(c.hp, 60);
          if (t - last > 3) { last = t; const f = k++ % 2, h = c.h, a = f ? [Math.sin(h), Math.cos(h)] : [Math.cos(h), -Math.sin(h)], w = f ? c.T.L / 2 : c.W / 2; c.hurt(c.x + a[0] * w, c.z + a[1] * w, -a[0], -a[1], 12.5 * c.m, null, true, 5 * c.m) } }
        for (const q of ['Up', 'Down', 'Left', 'Right']) keys['Arrow' + q] = false; c.ck.upd = up; H.hit = hit; return { n, L, t: simT - t0, alive: c.alive } }, +A.partie);
      const g = { images: P.L.length, secondes: +P.t.toFixed(1), chocs: P.n, vivant: P.alive, longueur: 0, poignet: 0, reprise: 0, vitesse_main: 0, sans_main: 0, ecart_volant: 0, passages: 0, vit_levier: 0, torsion: 0 };
      P.L.forEach(([d, s, o], i) => { let hold = 0; o.h.forEach((h, k) => { g.longueur = Math.max(g.longueur, Math.abs(lg(h.sh, h.el) - .31), Math.abs(lg(h.el, h.wr) - .28)); g[h.m ? 'reprise' : 'poignet'] = Math.max(g[h.m ? 'reprise' : 'poignet'], h.a * D); g.torsion = Math.max(g.torsion, Math.abs(h.ta) * D); if (h.m === 0 && h.g >= .9) hold = 1; /* temps vraiment avancé par la loi (pas fixes de 1/240 s) : une image en compte parfois un de plus que sa durée */ const T = o.t !== undefined && i ? o.t - P.L[i - 1][2].t : d; if (i && T > .004) { const p = P.L[i - 1][2].h[k], q = h.m === 3 || p.m === 3; if (q) g.vit_levier = Math.max(g.vit_levier, lg(h.wr, p.wr) / T); else g.vitesse_main = Math.max(g.vitesse_main, lg(h.gp, p.gp) / T / 60 * 100); if (h.m === 3 && p.m !== 3) g.passages++ } }); if (!hold) g.sans_main++; g.ecart_volant = Math.max(g.ecart_volant, Math.abs(o.w - s * I.lock)) });
      for (const k in g) if (typeof g[k] === 'number') g[k] = +g[k].toFixed(3); R.partie = g; console.log('  ', id, 'partie', JSON.stringify(g), '(vitesse_main en cm par image à 60 images/s)');
      if (g.longueur > .003 || g.poignet > 45 || g.reprise > 60 || g.sans_main || g.vitesse_main > 5 || g.vit_levier > 3.6 || g.torsion > 105 || !g.chocs || g.images < 100) fail(id + ' partie', JSON.stringify(g)) }
    // réponse du volant : retard sur car.steer à 90 % de la butée, dépassement, première image
    const c0 = R.serie.tenu; if (c0) { const L = I.lock, a = c0.findIndex(o => o.st >= .9), b = c0.findIndex(o => o.w / L >= .9), i0 = c0.findIndex(o => o.st > 1e-6), hi = Math.max(...c0.map(o => o.w / L)); R.volant = { retard_ms: +((b - a) * 1000 / FPS).toFixed(1), depasse: +((hi - 1) * 100).toFixed(2), depart: c0.findIndex(o => o.w > 1e-6) - i0 } }
    R.bilan = { bras_mm: st.bras.map(v => +(v * 1000).toFixed(1)), avant_bras_mm: st.avb.map(v => +(v * 1000).toFixed(1)), poignet_tenue: +st.tenue.toFixed(1), poignet_reprise: +st.reprise.toFixed(1), saut_cm: +st.saut.toFixed(2), images_sans_main_serree: st.seul, volant: R.volant, torsion: +st.torsion.toFixed(0), coude: st.coude.map(v => +v.toFixed(0)), vit_poignet: +st.vit.toFixed(2), acc_poignet: +st.acc.toFixed(0), levier: { acc: +st.levier.toFixed(0), paume_mm: +st.paume.toFixed(2), bouge_seul: st.libre, gestes: st.gestes, manque: st.manque } };
    all[id] = R; console.log('MAINS', id, 'q' + Q, JSON.stringify(R.bilan));
    for (const [n, m] of Object.entries(R.mes)) console.log('  ', id, n, 'poignets', (R.serie[n] ? R.serie[n].at(-1).h : []).map(h => Math.round(h.a * D)).join('/'), 'pare-brise', m.vue.pb, 'combiné', m.vue.ci, 'cadre', m.vue.cadre.join('/'), 'portrait', m.portrait.cadre.join('/'), 'gant', m.vue.gant.join('/'), 'manche', m.vue.manche.join('/'), 'pén', m.main.map(x => x.pen).join('/'), 'jeu', JSON.stringify(m.main.map(x => x.jeu)), JSON.stringify(m.interdit), m.pommeau ? 'pommeau ' + JSON.stringify(m.pommeau) : '');
    if (I.neuf) { const T = (w, ok, v) => { if (!ok) fail(id + ' ' + w, v) }, e = L => (L[1] - L[0]) / L[0] * 100, B = R.bilan; T('longueur', e(st.bras) <= 1 && e(st.avb) <= 1, [e(st.bras), e(st.avb)]); T('poignet', B.poignet_tenue <= 45 && B.poignet_reprise <= 60, [B.poignet_tenue, B.poignet_reprise]); T('saut', B.saut_cm <= 5, B.saut_cm); T('main serrée', !st.seul, st.seul);
      T('articulations', st.torsion <= 90 && st.coude[0] >= 20 && st.coude[1] <= 155, [st.torsion, st.coude]); T('mouvement', st.vit <= 3.4 && st.acc <= 240 && st.levier <= 90, [st.vit, st.acc, st.levier]); T('levier', st.paume <= 2 && !st.libre && !st.manque && (!R.serie.vitesses || st.gestes), [st.paume, st.libre, st.gestes, st.manque]);
      if (R.volant) T('volant', R.volant.retard_ms <= (I.truck ? 120 : 80) && R.volant.depasse <= 5 && R.volant.depart === 0, JSON.stringify(R.volant));
      for (const [n, m] of Object.entries(R.mes)) { T(n + ' contacts', !Object.keys(m.interdit).length, JSON.stringify(m.interdit)); if (m.pommeau) T(n + ' pommeau', m.pommeau.pen <= 3, JSON.stringify(m.pommeau)); if (R.serie[n]) m.main.forEach((x, k) => { const h = R.serie[n].at(-1).h[k]; if (h.m === 0 && h.g >= .9) T(n + ' jante', x.pen <= 3 && Object.values(x.jeu).every(j => j <= 2), JSON.stringify(x)) }) } if (R.mes.fixe0) T('mains à l\'image', R.mes.fixe0.vue.cadre.every(v => v >= 60), R.mes.fixe0.vue.cadre) }
    await cx.close();
  };
  for (const id of IDS) await one(id);
  if (A.json) fs.writeFileSync(A.json, JSON.stringify({ q: Q, fps: FPS, ids: all }));
  console.log(bad ? 'MAINS ECHEC ' + bad : 'MAINS OK'); await br.close(); srv.close(); process.exit(bad ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1) });
