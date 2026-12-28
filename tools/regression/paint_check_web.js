// Contrôle des peintures (web, three.js r128) : même scénario que tools/regression/paint_check.gd, analysé par paint_check.py.
// node tools/regression/paint_check_web.js mode=wit|arene|fit|roof|garage out=/chemin q=0 [rf=0..2] [night=1] [ids=ht,x3,tr|all] [size=720x405]
//   [fins=0,...,6|avant] [views=q,s,rq,gp] [tag=] [part=all|pose|deco|num] [docs=/chemin/docs] [three=/chemin/three.min.js] [browser=/chemin/chrome]
// wit : témoin neutre (ciel clear_env en fond et en reflets, hémisphère moyen du même ciel en ambiance, soleil du jour
//       d'intensité 1,6, sans tonemap) ; arene : Stade (le vrai jeu), les 7 finitions côte à côte ; fit : pose sur toutes les
//       carrosseries ; roof : toit sans numéro. Écrit <out>/web_<mode>_... .png et .json (passes d'identifiants : *_id.png).
const fs = require('fs'), path = require('path'), http = require('http');
const { chromium } = require('playwright');
const A = Object.fromEntries(process.argv.slice(2).map(a => a.split('=')));
const MODE = A.mode || 'wit', OUT = A.out || '/tmp/paint_web', Q = +(A.q || 0), RF = A.rf != null ? +A.rf : null, NIGHT = A.night === '1';
const DOCS = A.docs || path.join(__dirname, '..', '..', 'docs'), [SW, SH] = (A.size || '640x360').split('x').map(Number);
const MIME = { html: 'text/html', json: 'application/json', jpg: 'image/jpeg', png: 'image/png', glb: 'model/gltf-binary', js: 'text/javascript', gz: 'application/octet-stream', mp3: 'audio/mpeg', ogg: 'audio/ogg', wav: 'audio/wav' };
fs.mkdirSync(OUT, { recursive: true });
const ENVJPG = path.join(__dirname, '..', '..', 'assets', 'textures', 'sky', (NIGHT ? 'night' : 'clear') + '_env.jpg');
const srv = http.createServer((q, r) => {
  const u = decodeURIComponent(q.url.split('?')[0]);
  if (u === '/__env.jpg') { r.writeHead(200, { 'Content-Type': 'image/jpeg' }); r.end(fs.readFileSync(ENVJPG)); return }
  const f = path.join(DOCS, u.replace(/^\/$/, '/index.html'));
  fs.readFile(f, (e, b) => {
    if (e) { r.writeHead(404); r.end(); return }
    if (f.endsWith('index.html')) b = Buffer.from(b.toString().replace('newMatch(true);requestAnimationFrame(loop);', 'newMatch(true);requestAnimationFrame(loop);window.__ev=s=>eval(s);'));
    r.writeHead(200, { 'Content-Type': MIME[f.split('.').pop()] || 'application/octet-stream' }); r.end(b);
  });
});
const VIEWS = { q: [35, 18, 1.9], s: [90, 5, 1.7], rq: [145, 18, 1.9] };
const FIT_VIEWS = { pg: [-90, 4, 1.7], pd: [90, 4, 1.7], av: [0, 6, 1.9], ar: [180, 6, 1.9], de: [0, 86, 1.7], q: [35, 18, 1.9] };
const FINS = [[0xc2412d, 0], [0xd4a017, 0], [0x5b2a86, 0x2a6ab0], [0xa8001c, 0x3a0010], [0x8a4a2a, 0], [0x3a4a22, 0], [0xd2551e, 0x6a1a8c]];
const DECOS = [['d1', 1, 0], ['d2', 2, 0], ['d3', 3, 0], ['d4', 4, 0], ['d5', 5, 0], ['w1', 9, 1], ['w2', 9, 2]];
const WIT_A = 0xd8261c, WIT_B = 0x1c4fd8;
(async () => {
  await new Promise(r => srv.listen(0, r));
  const url = 'http://127.0.0.1:' + srv.address().port + '/';
  const br = await chromium.launch({ ...(A.browser ? { executablePath: A.browser } : {}), args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const pg = await (await br.newContext({ viewport: { width: SW, height: SH } })).newPage();
  await pg.route(/^(?!http:\/\/127).*/, r => r.abort());
  if (A.three) await pg.route('**/three.min.js', r => r.fulfill({ path: A.three, contentType: 'text/javascript' }));
  const errors = []; pg.on('pageerror', e => { errors.push(e.message); console.log('pageerror', e.message) });
  pg.on('console', m => { if (/webglcontextlost/.test(m.text())) { console.log('CONTEXTE WEBGL PERDU'); process.exit(2) } if (m.type() === 'error' && !/ERR_|Failed to load resource/.test(m.text())) { errors.push(m.text()); console.log('console', m.text().slice(0, 300)) } });
  await pg.addInitScript(([q, rf, night]) => {
    const qs = [{ mat: 0, res: 60, sh: 1, rf: 0, gr: 0, cr: 40, dc: 40, pt: 50, li: 0, tx: 0, lod: 3 }, { mat: 1, res: 100, sh: 3, rf: 0, gr: 0, cr: 80, dc: 70, pt: 75, li: 0, tx: 1, lod: 2 },
      { mat: 2, res: 100, sh: 5, rf: 1, gr: 70, cr: 100, dc: 100, pt: 100, li: 2, tx: 2, lod: 2 }, { mat: 3, res: 100, sh: 5, rf: 2, gr: 100, cr: 100, dc: 100, pt: 100, li: 2, tx: 3, lod: 1 }][q];
    if (rf != null) qs.rf = rf; qs.res = 100;
    localStorage.setItem('bf_qset', JSON.stringify(qs)); localStorage.setItem('bf_arena', '0'); localStorage.setItem('bf_night', JSON.stringify(night)); localStorage.setItem('bf_wx', JSON.stringify('clear'));
  }, [Q, RF, NIGHT]);
  await pg.goto(url);
  // Contexte WebGL perdu (mémoire) : les images suivantes seraient noires, on arrête.
  await pg.evaluate(() => document.addEventListener('webglcontextlost', () => console.error('webglcontextlost'), true));
  const ev = (fn, arg) => pg.evaluate(([f, a]) => window.__ev('(' + f + ')')(a), [fn.toString(), arg]);
  await pg.waitForFunction(() => window.__ev && window.__ev('cars.length>0&&state!=="load"'), null, { timeout: 240000 });
  const actual = await ev(() => Promise.all([VEHP, CKP]).then(() => ({ q: QL, xq: XQ, models: Object.keys(VEH || {}).length, night: NIGHT, L: TYPES.ht.L })));
  console.log('PAINT CHECK WEB mode=' + MODE, 'QUALITE DEMANDEE', Q, 'ACTUELLE', JSON.stringify(actual));
  if (actual.q !== Q) throw new Error('Qualité non conforme');
  if (MODE === 'garage') {
    // Onglet Peinture du garage, par mode, à la taille de la fenêtre (size=720x405, 390x844) : haut, puis cadre défilé en bas.
    // Rapport : pastilles, débordement horizontal de la page, pastilles hors écran sans cadre défilant.
    const rep = {};
    for (const md of (A.modes || 'classic,fury,nawak').split(',')) {
      await ev(([md]) => { setMode(md); goSc('garage'); gTab = 'paint'; renderCust() }, [md]);
      await pg.waitForFunction(() => document.getElementById('ld').hidden, null, { timeout: 120000 });
      await pg.waitForTimeout(800);
      await pg.screenshot({ path: path.join(OUT, `web_garage_${md}_${SW}x${SH}.png`) });
      rep[md] = await ev(() => { const W = innerWidth, H = innerHeight, cu = document.getElementById('cust'), sw = [...cu.querySelectorAll('[data-k="base"]')];
        const scr = e => { for (let p = e.parentElement; p; p = p.parentElement) { const s = getComputedStyle(p); if (/(auto|scroll)/.test(s.overflowY + s.overflowX) && p.scrollHeight > p.clientHeight + 1) return true } return false };
        const out = sw.filter(b => { const r = b.getBoundingClientRect(); return r.width > 0 && (r.left < -1 || r.right > W + 1 || (r.bottom > H + 1 && !scr(b))) }).length;
        return { pastilles: sw.length, finitions: sw.filter(b => /gradient/.test((b.querySelector('.d') || b).style.background)).length, page_large: document.documentElement.scrollWidth > W + 1, hors_ecran: out, defile: cu.scrollHeight > cu.clientHeight } });
      await ev(() => { const cu = document.getElementById('cust'); cu.scrollTop = cu.scrollHeight });
      await pg.waitForTimeout(500);
      await pg.screenshot({ path: path.join(OUT, `web_garage_${md}_${SW}x${SH}_bas.png`) });
      console.log('GARAGE', md, JSON.stringify(rep[md]));
    }
    fs.writeFileSync(path.join(OUT, `web_garage_${SW}x${SH}.json`), JSON.stringify(rep, null, 1));
    await br.close(); srv.close(); if (errors.length) process.exit(1); console.log('PAINT CHECK WEB OK'); return;
  }
  await ev(() => { document.querySelectorAll('body > *:not(canvas)').forEach(e => { if (e.id !== 'gl') e.style.display = 'none' }); document.getElementById('gl').style.display = 'block'; updCam = () => {} });
  // Outils communs, dans la portée du jeu.
  await ev(([SW, SH]) => {
    window.__seed = () => { let s = 4242; Math.random = () => (s = (s * 16807) % 2147483647) / 2147483647 };
    // num 0 : sans numéro de portière ni autocollants XQ (le jeu donne toujours un numéro de 1 à 99).
    window.__mk = (id, liv, fury, num) => { window.__seed(); const c = new Car(id, { name: '', isP: false, liv, kit: [], fury: !!fury, num: num || 0, cargo: 0xd2cab6 });
      if (!num) { const u = c.paint.userData.u; u.uDr.value.z = 0; u.uSp.value.x = 0 } return c };
    window.__ground = c => { c.root.updateMatrixWorld(true); const b = new THREE.Box3().setFromObject(c.root); return b.min.y };
    // Cadrage commun (paint_check.gd, paint_finishes_blender.py).
    window.__view = (c, cam, v, tab) => {
      const T = c.T, L = T.L, W = T.W, top = T.ride + T.H + T.cabH, o = c.root.position, g = window.__g0 != null ? window.__g0 : window.__ground(c);
      let tgt = new THREE.Vector3(o.x, g + top * .48, o.z), a, e, d; cam.fov = 32;
      if (v === 'gp') { tgt = new THREE.Vector3(o.x - W * .47, g + top * .42, o.z + L * .3); a = 28 * Math.PI / 180; e = 3 * Math.PI / 180; d = L * .95; cam.fov = 28 }
      else { a = tab[v][0] * Math.PI / 180; e = tab[v][1] * Math.PI / 180; d = L * tab[v][2] }
      cam.position.set(-Math.sin(a) * Math.cos(e), Math.sin(e), Math.cos(a) * Math.cos(e)).multiplyScalar(d).add(tgt);
      cam.up.set(0, 1, 0); if (e > 80 * Math.PI / 180) cam.up.set(0, 0, -1);
      cam.aspect = SW / SH; cam.updateProjectionMatrix(); cam.lookAt(tgt); cam.updateMatrixWorld();
    };
    // Classes de la passe d'identifiants : peinture, caisson, vitres, roues, optiques, reste.
    window.__cls = c => { const wh = new Set(), li = new Set(), out = new Map(), cc = new THREE.Color(0xd2cab6).convertSRGBToLinear();
      for (const w of c.wheels) w.piv.traverse(o => { if (o.isMesh) wh.add(o) });
      for (const l of c.lights || []) if (l.m) l.m.traverse(o => { if (o.isMesh) li.add(o) });
      c.root.traverse(o => { if (!o.isMesh) return; let k = 'other';
        if (wh.has(o)) k = 'wheel'; else if (li.has(o)) k = 'light'; else if (o.material === c.glassMat || o.material === MAT.vglass || (o.material.color && o.material.color.equals(MAT.vglass.color) && o.material.roughness === MAT.vglass.roughness) || (o.material.userData && o.material.userData.u && o.material.userData.u.uW3 && o.material.userData.u.uW3.value.z > .5)) k = 'glass';
        else if (o.material === c.paint || o.material === c.pMat) { const col = o.geometry.attributes.color; k = col && Math.abs(col.array[0] - cc.r) < .002 && Math.abs(col.array[1] - cc.g) < .002 ? 'cargo' : 'paint' }
        out.set(o, k) }); return out };
    // interior : face arrière de la tôle peinte (le jeu la peint en intérieur sombre) : passe d'identifiants en cyan.
    window.__ID = { paint: 0xff0000, cargo: 0xff00ff, glass: 0x00ff00, wheel: 0x0000ff, light: 0xffff00, other: 0x808080, interior: 0x00ffff };
    window.__idPass = (c, sc, cam) => { const cls = window.__cls(c), keep = new Map(), mats = {};
      for (const k in window.__ID) mats[k] = new THREE.MeshBasicMaterial({ color: window.__ID[k], side: THREE.DoubleSide, toneMapped: false });
      // Tôle cachée tant qu'elle n'est pas abîmée (aD > 1,5 : intérieurs de portes, passages de roue) : le jeu la jette, la passe aussi.
      // Faces arrière : culées comme dans le jeu si le matériau d'origine est simple face (c.paint), cyan sinon (c.pMat, intérieur).
      for (const k of ['paint', 'cargo']) { mats[k + 'F'] = new THREE.MeshBasicMaterial({ color: window.__ID[k], side: THREE.FrontSide, toneMapped: false }); mats[k].onBeforeCompile = mats[k + 'F'].onBeforeCompile = s => { s.vertexShader = 'attribute float aD;\nvarying float vDi;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvDi = aD;');
        s.fragmentShader = 'varying float vDi;\n' + s.fragmentShader.replace('void main() {', 'void main() {\nif (vDi > 1.5) discard;').replace('#include <color_fragment>', '#include <color_fragment>\nif (!gl_FrontFacing) diffuseColor.rgb = vec3(0.0, 1.0, 1.0);') } }
      // Autres classes : mêmes faces que le matériau d'origine (un ciel de toit simple face ne se voit pas du dessus ; en double
      // face, il recouvrait le toit peint de cy).
      const sideMat = (k, sd) => mats[k + 's' + sd] || (mats[k + 's' + sd] = new THREE.MeshBasicMaterial({ color: window.__ID[k], side: sd, toneMapped: false }));
      for (const [o, k] of cls) { keep.set(o, o.material); o.material = k === 'paint' || k === 'cargo' ? mats[o.material.side === THREE.FrontSide ? k + 'F' : k] : sideMat(k, o.material.side) }
      const bg = sc.background; sc.background = new THREE.Color(0); const hid = [];
      for (const ch of sc.children) if (ch !== c.root && ch.visible && !ch.isLight) { hid.push(ch); ch.visible = false }
      renderer.render(sc, cam); const png = renderer.domElement.toDataURL('image/png');
      for (const ch of hid) ch.visible = true; sc.background = bg; for (const [o, m] of keep) o.material = m; return png };
    window.__shot = (sc, cam) => { renderer.render(sc, cam); return renderer.domElement.toDataURL('image/png') };
    // Monde du témoin neutre : cube clear_env (miroir en x : three.js retourne x pour les CubeTexture), hémisphère moyen.
    window.__neutral = () => new Promise(res => { const im = new Image(); im.onload = () => {
      const n = im.height, fc = [], lin = v => { v /= 255; return v <= .04045 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4) };
      const raw = []; for (let k = 0; k < 6; k++) { const c = document.createElement('canvas'); c.width = c.height = n; const x = c.getContext('2d'); x.drawImage(im, k * n, 0, n, n, 0, 0, n, n); raw.push(c) }
      const flip = c => { const d = document.createElement('canvas'); d.width = d.height = n; const x = d.getContext('2d'); x.translate(n, 0); x.scale(-1, 1); x.drawImage(c, 0, 0); return d };
      const faces = [flip(raw[1]), flip(raw[0]), flip(raw[2]), flip(raw[3]), flip(raw[4]), flip(raw[5])];
      const cube = new THREE.CubeTexture(faces); cube.encoding = THREE.sRGBEncoding; cube.needsUpdate = true;
      // Ambiance : moyenne pondérée par le cosinus du ciel (haut) et du sol (bas), en linéaire.
      const acc = { up: [0, 0, 0, 0], dn: [0, 0, 0, 0] };
      const dirs = [(s, t) => [1, -t, -s], (s, t) => [-1, -t, s], (s, t) => [s, 1, t], (s, t) => [s, -1, -t], (s, t) => [s, -t, 1], (s, t) => [-s, -t, -1]];
      for (let k = 0; k < 6; k++) { const d = raw[k].getContext('2d').getImageData(0, 0, n, n).data;
        for (let j = 0; j < n; j += 2) for (let i = 0; i < n; i += 2) { const s = (i + .5) / n * 2 - 1, t = (j + .5) / n * 2 - 1, v = dirs[k](s, t), l = Math.hypot(v[0], v[1], v[2]), y = v[1] / l, w = Math.abs(y) / (l * l * l), o = (j * n + i) * 4, A = y > 0 ? acc.up : acc.dn;
          A[0] += lin(d[o]) * w; A[1] += lin(d[o + 1]) * w; A[2] += lin(d[o + 2]) * w; A[3] += w } }
      const col = a => new THREE.Color(a[0] / a[3], a[1] / a[3], a[2] / a[3]);
      const sc = new THREE.Scene(); sc.background = cube;
      sc.add(new THREE.HemisphereLight(col(acc.up), col(acc.dn), 1));
      const sun = new THREE.DirectionalLight(0xffffff, 1.6); sun.position.set(-53, 73, -36).normalize().multiplyScalar(30); sun.castShadow = true;
      sun.shadow.mapSize.set(2048, 2048); const sca = sun.shadow.camera; sca.left = sca.bottom = -9; sca.right = sca.top = 9; sca.near = 1; sca.far = 80; sc.add(sun, sun.target);
      const cam = new THREE.PerspectiveCamera(32, SW / SH, .1, 600);
      renderer.setPixelRatio(1); renderer.setSize(SW, SH, false); renderer.toneMapping = THREE.NoToneMapping; renderer.toneMappingExposure = 1;
      window.__W = { sc, cam, cube, up: col(acc.up), dn: col(acc.dn) }; res({ up: col(acc.up).toArray(), dn: col(acc.dn).toArray() }) }; im.src = '/__env.jpg' });
    window.__env = (c, cube) => c.root.traverse(o => { if (o.isMesh) for (const m of [].concat(o.material)) if (m && m.envMap) { m.envMap = cube; m.needsUpdate = true } });
    window.__liv = f => f === 'avant' ? { base: 0xc2412d, t: 0, c2: 0, c3: 0 } : { base: [0xc2412d, 0xd4a017, 0x5b2a86, 0xa8001c, 0x8a4a2a, 0x3a4a22, 0xd2551e][+f], t: 0, c2: 0, c3: 0, f: +f, t2: [0, 0, 0x2a6ab0, 0x3a0010, 0, 0, 0x6a1a8c][+f] };
  }, [SW, SH]);
  const save = (name, png) => fs.writeFileSync(path.join(OUT, name), Buffer.from(png.split(',')[1], 'base64'));
  const ids = d => (A.ids || d) === 'all' ? null : (A.ids || d).split(',');
  if (MODE === 'wit' || MODE === 'fit') {
    await ev(() => { clearMatch(); state = 'garage' });
    console.log('AMBIANCE', JSON.stringify(await ev(() => window.__neutral())));
  }
  if (MODE === 'wit') {
    const fins = (A.fins || '0,1,2,3,4,5,6').split(','), views = (A.views || 'q,s,rq,gp').split(','), tag = A.tag || '';
    for (const id of ids('ht,x3,tr')) { let masked = false;
      for (const f of fins) {
        const shots = await ev(([id, f, views, masked, V]) => { const { sc, cam, cube } = window.__W, c = window.__mk(id, window.__liv(f), false, 0); window.__env(c, cube); sc.add(c.root); c.root.updateMatrixWorld(true);
          if (typeof wheelLod === 'function') wheelLod(c, cam); const out = {};
          for (const v of views) { window.__view(c, cam, v, V); out[v] = window.__shot(sc, cam); if (!masked) out[v + '_id'] = window.__idPass(c, sc, cam) }
          sc.remove(c.root); disp(c.root); return out }, [id, f, views, masked, VIEWS]);
        for (const k in shots) save(k.endsWith('_id') ? `web_wit${tag}_q${Q}_${id}_${k.slice(0, -3)}_id.png` : `web_wit${tag}_q${Q}_${id}_${f}_${k}.png`, shots[k]);
        masked = true; console.log('wit', id, f);
      }
    }
  }
  if (MODE === 'arene' || MODE === 'roof') {
    await pg.waitForTimeout(1500);
    await ev(() => { clearMatch(); state = 'garage' });
  }
  if (MODE === 'arene') {
    const tag = A.tag || '', rf = await ev(() => QS.rf);
    for (const id of ids('ht,x3,tr')) {
      await ev(id => vehNeed([id]).then(() => 0), id);     // modèles chargés à la demande
      await ev(([id]) => { clearMatch(); window.__seed(); const T = TYPES[id];
        for (let k = 0; k < 7; k++) { const liv = window.__liv(String(k)), c = new Car(id, { name: '', isP: false, liv, kit: [], fury: false, num: 0, cargo: 0xd2cab6 });
          c.x = (k - 3) * (T.W + 1.6); c.z = 0; c.y = c.gP = hgt(c.x, 0); c.h = 0; c.hold = true; cars.push(c) } state = 'garage' }, [id]);
      await pg.waitForTimeout(1200);
      for (const v of ['pours', 'aer', 'av']) {
        await ev(([id, v]) => { const T = TYPES[id], L = T.L, span = 7 * (T.W + 1.6), g = hgt(0, 0);
          const S = { pours: [[0, g + 3.2 + L * .15, -L * .5 - span * .55], [0, g + 1, L * .2]], aer: [[0, g + span * .9, -span * .25], [0, g, 0]], av: [[span * .18, g + 2.2, L * .5 + span * .5], [0, g + 1, 0]] }[v];
          camera.fov = 50; camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); camera.up.set(0, 1, 0); camera.position.set(...S[0]); camera.lookAt(...S[1]); camera.updateMatrixWorld() }, [id, v]);
        await pg.waitForTimeout(900);
        await pg.screenshot({ path: path.join(OUT, `web_arene${tag}_q${Q}_rf${rf}_${NIGHT ? 'nuit' : 'jour'}_${id}_${v}.png`), timeout: 120000 });
      }
      console.log('arene', id);
    }
  }
  if (MODE === 'roof') {
    const rep = {};
    for (const id of ids('ht,x3,tr,jp')) {
      rep[id] = await ev(([id]) => { clearMatch(); window.__seed(); const c = new Car(id, { name: '', isP: false, liv: { base: 0x2f6fa8, t: 1, c2: 0xf3ead8, c3: 0xb3261e }, kit: [], fury: false, num: 27, cargo: 0xd2cab6 });
        c.x = 0; c.z = 0; c.y = c.gP = hgt(0, 0); c.h = 0; c.hold = true; cars.push(c); state = 'garage'; window.__c = c;
        const names = []; c.root.traverse(o => { if (o.isMesh && o.material && o.material.map && o.material.map.image && o.material.map.image.width === 128 && o.geometry.type === 'PlaneGeometry') names.push('plan texturé ' + o.material.map.image.width) }); return names }, [id]);
      await pg.waitForTimeout(900);
      const views = { aerien: ([T, top]) => [[.01, top + T.L * 1.4, 0], [0, top * .5, 0], [0, 0, -1], 50], cockpit: ([T, top]) => [[-T.W * .18, T.ride + T.H + T.cabH * .45, -T.L * .02], [-T.W * .18, top * 1.02, T.L * .2], [0, 1, 0], 75] };
      for (const v of ['aerien', 'cockpit', 'tonneau']) {
        await ev(([id, v]) => { const c = window.__c, T = TYPES[id], top = T.ride + T.H + T.cabH, g = hgt(0, 0);
          if (v === 'tonneau') { c.bhT = -9; c.bodyHit(8, [0, T.ride + T.H + T.cabH + .05 - c.hc, 0]); c.hp = 100; c.root.rotation.z = Math.PI; c.y = c.gP = g + top + .1; camera.fov = 50; camera.up.set(0, 1, 0); camera.position.set(T.W * 1.8, g + 1.2, T.L * .9); camera.lookAt(0, g + top * .5, 0) }
          else { const S = v === 'aerien' ? [[.01, g + top + T.L * 1.4, 0], [0, g + top * .5, 0], [0, 0, 1], 50] : [[-T.W * .18, g + T.ride + T.H + T.cabH * .45, -T.L * .02], [-T.W * .18, g + top * 1.02, T.L * .2], [0, 1, 0], 75];
            camera.fov = S[3]; camera.up.set(...S[2]); camera.position.set(...S[0]); camera.lookAt(...S[1]) }
          camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); camera.updateMatrixWorld() }, [id, v]);
        await pg.waitForTimeout(900);
        await pg.screenshot({ path: path.join(OUT, `web_roof_q${Q}_${id}_${v}.png`), timeout: 120000 });
      }
    }
    fs.writeFileSync(path.join(OUT, `web_roof_q${Q}.json`), JSON.stringify(rep, null, 1));
    console.log('ROOF', JSON.stringify(rep));
  }
  if (MODE === 'fit') {
    const part = A.part || 'all';
    // Surfaces « paint » et « cargo » passées par vMat (non peintes) : seules les structures cachées (hid) y ont droit.
    await ev(() => { window.__vm = []; const f = vMat; vMat = function (k, car, V) { if (k === 'paint' || k === 'cargo') window.__vm.push(k); return f.apply(this, arguments) } });
    const all = ids('all') || await ev(() => Object.keys(TYPES));
    for (const id of all) {
      await ev(id => vehNeed([id]).then(() => 0), id);     // modèles chargés à la demande
      const cat = await ev(([id]) => TYPES[id].cat, [id]);
      const rep = { id, q: Q };
      rep.mat = await ev(([id, A_]) => { const { sc, cube } = window.__W; window.__vm = []; const c = window.__mk(id, { base: A_, t: 0, c2: 0, c3: 0 }, false, 0); window.__env(c, cube);
        const V = VEH[id], gs = V.groups.filter(g => (g.mat === 'paint' || g.mat === 'cargo') && (g.k !== 'int' || XQ)), hid = gs.filter(g => g.k === 'hid').length;
        let paint = 0, cargo = 0; const wrong = [], cls = window.__cls(c); for (const [o, k] of cls) { if (o.material === c.paint || o.material === c.pMat) { if (k === 'cargo') cargo++; else paint++ } }
        const cl = window.__cls(c); for (const [o, k] of cl) if ((o.material === c.paint || o.material === c.pMat) && (k === 'glass' || k === 'wheel' || k === 'light')) wrong.push(k);
        window.__fc = c; sc.add(c.root); c.root.updateMatrixWorld(true); window.__g0 = window.__ground(c);   // même cadrage pour tous les rendus du véhicule (un skin peut ajouter des pièces plus basses)
        return { groups: gs.length, hid_paint: hid, vmat_paint: window.__vm.length, orphan: window.__vm.length - hid, paint, cargo, wrong } }, [id, WIT_A]);
      const shots = {};
      // skOff : image du skin coupée sur la voiture courante (accessoires du skin gardés) ; seule l'image diffère du rendu sk.
      const shoot = async (name, views, liv, fury, num, skOff) => Object.assign(shots, await ev(([name, views, liv, fury, num, V, skOff]) => { const { sc, cam, cube } = window.__W;
        let c = window.__fc; if (liv) { sc.remove(c.root); disp(c.root); c = window.__fc = window.__mk(window.__fid, liv, fury, num); window.__env(c, cube); sc.add(c.root); c.root.updateMatrixWorld(true) }
        if (skOff) c.root.traverse(o => { const u = o.material && o.material.userData && o.material.userData.u; if (u && u.uSk2) u.uSk2.value.x = 0 });
        sc.background = new THREE.Color(.5, .5, .5).convertSRGBToLinear(); if (typeof wheelLod === 'function') wheelLod(c, cam); const out = {};
        for (const v of views) { window.__view(c, cam, v, V); out[name.replace('%v', v)] = window.__shot(sc, cam); if (name.includes('_A_')) out[name.replace('%v', v).replace('_A_', '_id_')] = window.__idPass(c, sc, cam) }
        return out }, [name, views, liv, fury, num, FIT_VIEWS, skOff]));
      await ev(([id]) => { window.__fid = id }, [id]);
      if (part !== 'deco' && part !== 'num') {
        await shoot(`web_fit_q${Q}_${id}_A_%v.png`, Object.keys(FIT_VIEWS), null);
        await shoot(`web_fit_q${Q}_${id}_B_%v.png`, Object.keys(FIT_VIEWS), { base: WIT_B, t: 0, c2: 0, c3: 0 });
      }
      if (part === 'num') {   // numéro de portière seul, et sa référence unie à part (nplain : un autre passage ne rend pas
        // les mêmes pixels au bruit près, la référence des décorations garde la sienne)
        await shoot(`web_fit_q${Q}_${id}_nplain_%v.png`, ['pg', 'pd'], { base: WIT_A, t: 0, c2: 0, c3: 0 });
        await shoot(`web_fit_q${Q}_${id}_num_%v.png`, ['pg', 'pd'], { base: WIT_A, t: 0, c2: 0, c3: 0 }, false, 8);
      } else if (part !== 'pose') {
        const dv = ['pg', 'pd', 'de', 'q'];
        await shoot(`web_fit_q${Q}_${id}_plain_%v.png`, dv, { base: WIT_A, t: 0, c2: 0, c3: 0 });
        for (const d of DECOS) if (d[1] !== 9) await shoot(`web_fit_q${Q}_${id}_${d[0]}_%v.png`, dv, { base: WIT_A, t: d[1], c2: 0xf2e600, c3: 0x10e0e0 });
        await shoot(`web_fit_q${Q}_${id}_num_%v.png`, ['pg', 'pd'], { base: WIT_A, t: 0, c2: 0, c3: 0 }, false, 8);
        const skins = await ev(() => SKINS.map(s => [s.id, s.base, s.cat || '']));
        for (const [sk, base, scat] of skins) { if (scat && scat !== cat) continue;
          await shoot(`web_fit_q${Q}_${id}_skb_${sk}_%v.png`, ['pg', 'pd'], { base, t: 0, c2: 0, c3: 0 });
          await shoot(`web_fit_q${Q}_${id}_sk_${sk}_%v.png`, ['pg', 'pd'], { base, t: 0, c2: 0, c3: 0, sk });
          await shoot(`web_fit_q${Q}_${id}_skn_${sk}_%v.png`, ['pg', 'pd'], null, false, 0, true) }
        await shoot(`web_fit_q${Q}_${id}_wplain_%v.png`, dv, { base: WIT_A, t: 9, w: 0, c2: 0xf2e600, c3: 0 }, true);
        for (const d of DECOS) if (d[1] === 9) await shoot(`web_fit_q${Q}_${id}_${d[0]}_%v.png`, dv, { base: WIT_A, t: 9, w: d[2], c2: 0xf2e600, c3: 0 }, true);
      }
      for (const k in shots) save(k, shots[k]);
      // Textures de skins en cache (SKT) libérées à chaque véhicule : 15 skins x 30 carrosseries saturaient la mémoire.
      await ev(() => { const { sc } = window.__W; sc.remove(window.__fc.root); disp(window.__fc.root); for (const k in SKT) { SKT[k].dispose(); delete SKT[k] } window.__g0 = null });
      fs.writeFileSync(path.join(OUT, `web_fit_q${Q}_${id}.json`), JSON.stringify(rep, null, 1));
      console.log('FIT', id, JSON.stringify(rep.mat));
    }
  }
  await br.close(); srv.close();
  console.log(errors.length ? 'ERREURS ' + JSON.stringify(errors) : 'PAINT CHECK WEB OK');
  if (errors.length) process.exit(1);
})().catch(e => { console.error(e); process.exit(1) });
