#!/usr/bin/env node
// Depuis la racine : node tools/regression/neige_volume.js three=/chemin/three-r128.min.js
// Exerce les émissions du jeu, puis compare les deux shaders sur les mêmes trajectoires.
// Temps de dessin et de lecture isolés, sans l'arène. Ce ne sont pas des temps de partie.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const { chromium } = require('playwright');
const web = fs.readFileSync('docs/index.html', 'utf8');
const gd = fs.readFileSync('shaders/alaska_powder.gdshader', 'utf8');
function section(src, from, to) {
  const a = src.indexOf(from), b = src.indexOf(to, a);
  assert(a >= 0 && b > a, from);
  return src.slice(a, b);
}
for (const [fn, entry] of [['vec3 powder_offset', 'void vertex'], ['vec2 powder_column', 'void fragment']]) {
  const block = (src, end) => section(src, fn, end).replace(/\s/g, '');
  assert.equal(block(web, 'void main'), block(gd, entry));
}
const source = section(web, 'const PHF=', 'const FXU=') + section(web, 'const AKPV=', 'const PSY=') +
  section(web, 'if(A9&&HQ&&!MOB)PSY.powder', '/* ---------- materials');
const three = process.argv.find(s => s.startsWith('three='))?.slice(6);
const atlas = 'data:image/png;base64,' + fs.readFileSync('docs/tex/fx.png').toString('base64');

async function run(args) {
  'use strict';
  const { source, atlas } = args;
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(54, 16 / 9, .05, 110);
  camera.position.set(0, 3, -8);
  camera.lookAt(0, 1, 1);
  const FXT = await new THREE.TextureLoader().loadAsync(atlas), FXU = { value: 1 };
  const PSY = {}, QS = { pt: 100, fm: 100 }, AKW = { s: .6 };
  let ice = 0, seed = 42;
  Math.random = () => (seed = Math.imul(seed, 1664525) + 1013904223 >>> 0) / 4294967296;
  const hgt = () => 0, iceAt = () => ice, mudAt = () => .44, clamp = THREE.MathUtils.clamp;
  const NIGHT = false, A9 = true, HQ = true, MOB = false;
  const { PS, PVP, akPowder } = eval(source + '\n({PS,PVP,akPowder})');
  const pool = PSY.powder;
  const c = { x: 0, y: 0, z: 0, vx: 0, vz: 15, spin: 0, slipR: 0, tar: 0, T: { ww: .3 },
    wc: [.1, .1, .1, .1], lost: [false, false, false, false],
    wl: [-1, 1, -1, 1].map((side, i) => ({ x: side * .78, z: i < 2 ? 1.2 : -1.2 })) };
  const step = () => akPowder(c, .05, Math.abs(c.vz), 0, 1);
  const check = (v, label) => { if (!v) throw Error(label); };
  for (const [k, value] of [['air', true], ['vz', 0], ['tar', 1], ['x', 34]]) {
    const prev = c[k]; c[k] = value; step(); c[k] = prev;
    check(!pool.live, k);
  }
  ice = 1; step(); ice = 0;
  check(!pool.live, 'glace');
  c.lost[2] = true; c.wc[3] = 0; step();
  check(!pool.live, 'roues hors contact');
  c.lost[2] = false; c.wc[3] = .1; step();
  check(pool.i === 2 && pool.p[2] < 0 && pool.v[0] < 0 && pool.v[3] > 0, 'marche avant');
  c.vz = -15; c.T.ww = .4; step();
  check(pool.i === 4 && pool.p[8] > 0 && pool.s0[2] > pool.s0[0], 'recul et pneus larges');
  pool.clear();
  check(!pool.live && !pool.o.visible && !pool.g.instanceCount, 'remise à zéro');
  const smoke = new PS(256, FXT, false, 2.5, 2);
  const emit = pool.emit.bind(pool);
  pool.emit = (...args) => { emit(...args); smoke.emit(...args); };
  c.vz = 15; c.T.ww = .3; c.powderAcc = 0;
  for (let i = 0; i < 48; i++) {
    c.z = (i - 47) / 4;
    akPowder(c, 1 / 60, 15, 0, 1);
    pool.update(1 / 60); smoke.update(1 / 60);
  }
  const n = pool.g.instanceCount;
  check(n === 32 && n === smoke.g.instanceCount, 'débit');
  const renderer = new THREE.WebGLRenderer({ alpha: true });
  const w = 640, h = 360, gl = renderer.getContext();
  renderer.setSize(w, h);
  PVP.value.set(w, h);
  smoke.mat.uniforms.scale.value = h * camera.projectionMatrix.elements[5] / 2;
  const pixel = new Uint8Array(4), pixels = new Uint8Array(4 * w * h);
  function frame(volume) {
    pool.o.visible = volume; smoke.o.visible = !volume;
    const start = performance.now();
    renderer.render(scene, camera);
    gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
    const elapsed = performance.now() - start;
    check(renderer.info.render.calls === 1 && gl.getError() === gl.NO_ERROR, 'dessin WebGL');
    return elapsed;
  }
  const times = [[], []];
  for (let i = 0; i < 20; i++) {
    for (const k of [i % 2, 1 - i % 2]) {
      const ms = frame(!!k);
      if (i >= 4) times[k].push(ms);
    }
  }
  function coverage(volume) {
    frame(volume);
    gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
    let count = 0;
    for (let i = 3; i < pixels.length; i += 4) count += pixels[i] > 10;
    return count;
  }
  const before = coverage(false), after = coverage(true);
  check(before > 500 && after > 500, 'effet absent');
  camera.position.z = -60;
  check(coverage(true) === 0, 'volume lointain');
  pool.update(2); pool.update(.1);
  check(!pool.g.instanceCount, 'expiration');
  // Près du bord droit, un support trop petit découpe un bord droit dans le nuage.
  // Agrandir uniquement le support ne doit révéler aucun nouveau pan de poudre.
  camera.position.set(0, 0, 0);
  camera.lookAt(0, 0, -1);
  pool.clear();
  emit(4.5, 0, -6.5, 0, 0, 0, 1, 2, 0, 1, 1, 1, 1, 0);
  pool.update(.2);
  const edge = coverage(true);
  pool.g.scale(1.6, 1.6, 1);
  const enlarged = coverage(true);
  check(edge > 500 && Math.abs(enlarged - edge) <= 3, 'poudre tronquée en bord d’image');
  const medianes_ms = times.map(t => {
    t.sort((a, b) => a - b);
    const i = t.length / 2;
    return Number(((t[i - 1] + t[i]) / 2).toFixed(2));
  });
  return { n, pixels: [before, after], medianes_ms };
}

(async () => {
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  try {
    const p = await b.newPage();
    p.on('console', msg => { if (msg.type() === 'error') console.error(msg.text()); });
    await p.addScriptTag(three ? { path: three } : { url: 'https://cdn.jsdelivr.net/npm/three@0.128.0/build/three.min.js' });
    console.log('VOLUME OK (atlas, volume)', await p.evaluate(run, { source, atlas }));
  } finally { await b.close(); }
})().catch(err => { console.error(err); process.exitCode = 1; });
