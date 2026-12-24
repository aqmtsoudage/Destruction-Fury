// Fabrique les sons du jeu (assets/sounds/sfx/*.wav et assets/sounds/music.ogg) à partir
// du code audio du jeu web, rejoué dans Chromium (voir synth.js).
// Usage : node tools/sounds/render_sounds.js   (Playwright et ffmpeg nécessaires)
//         node tools/sounds/render_sounds.js ice_crack ice_break   (ces bruitages seulement, les autres fichiers restent)
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');

const ROOT = path.resolve(__dirname, '../..');
const OUT = path.join(ROOT, 'assets/sounds/sfx');

function wav(file, r) {
  const n = r.ch[0].length, nc = r.ch.length, data = Buffer.alloc(n * nc * 2);
  for (let i = 0; i < n; i++) for (let c = 0; c < nc; c++) {
    const v = Math.max(-1, Math.min(1, r.ch[c][i]));
    data.writeInt16LE(Math.round(v * 32767), (i * nc + c) * 2);
  }
  const h = Buffer.alloc(44);
  h.write('RIFF', 0); h.writeUInt32LE(36 + data.length, 4); h.write('WAVE', 8); h.write('fmt ', 12);
  h.writeUInt32LE(16, 16); h.writeUInt16LE(1, 20); h.writeUInt16LE(nc, 22); h.writeUInt32LE(r.sr, 24);
  h.writeUInt32LE(r.sr * nc * 2, 28); h.writeUInt16LE(nc * 2, 32); h.writeUInt16LE(16, 34); h.write('data', 36); h.writeUInt32LE(data.length, 40);
  fs.writeFileSync(file, Buffer.concat([h, data]));
}

// Coupe le silence de fin (sons ponctuels).
function trim(r) {
  let e = r.ch[0].length;
  while (e > 1 && r.ch.every(c => Math.abs(c[e - 1]) < 2e-4)) e--;
  e = Math.min(r.ch[0].length, e + 64);
  return { sr: r.sr, ch: r.ch.map(c => c.slice(0, e)) };
}

function peak(r) { let p = 0; for (const c of r.ch) for (const v of c) p = Math.max(p, Math.abs(v)); return p; }

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.setContent('<html><body></body></html>');
  await page.addScriptTag({ path: path.join(__dirname, 'synth.js') });
  const only = process.argv.slice(2);
  const gains = only.length ? JSON.parse(fs.readFileSync(path.join(OUT, 'gains.json'), 'utf8')) : {};
  const one = async (name, fn, ...args) => {
    let r = await page.evaluate(([f, a]) => window[f](...a), [fn, args]);
    if (fn === 'renderSfx') r = trim(r);
    // Crête au-delà de 0,95 : le fichier est baissé et le jeu remonte le volume d'autant (gains.json).
    const p = peak(r);
    if (p > 0.95) { const k = 0.95 / p; r.ch = r.ch.map(c => c.map(v => v * k)); gains[name] = +(20 * Math.log10(1 / k)).toFixed(2); }
    wav(path.join(OUT, name + '.wav'), r);
    console.log(name, (r.ch[0].length / r.sr).toFixed(2) + ' s', 'crête ' + p.toFixed(2));
  };
  if (only.length) {
    for (const n of only) { delete gains[n]; await one(n, 'renderSfx', n); }
    fs.writeFileSync(path.join(OUT, 'gains.json'), JSON.stringify(gains, null, 1) + '\n');
    await browser.close();
    return;
  }
  // Chocs : 3 forces (I = 3, 7, 13 dans crash() du jeu web), léger ou lourd.
  for (const [k, I] of [[1, 3], [2, 7], [3, 13]]) {
    await one('crash_' + k, 'renderSfx', 'crash', I, false);
    await one('crash_heavy_' + k, 'renderSfx', 'crash', I, true);
  }
  for (const n of ['glass', 'pop', 'shift', 'horn', 'thunder', 'boom', 'flame', 'toss', 'launch', 'splash', 'ice_crack', 'ice_break', 'siren', 'wave']) await one(n, 'renderSfx', n);
  for (const f of [440, 660, 880, 1320, 1500]) await one('beep_' + f, 'renderSfx', 'beep', f);
  for (const n of ['skid', 'squeal', 'roll', 'scrape', 'wind', 'crowd', 'crowd2', 'rain']) await one('loop_' + n, 'renderLoop', n);
  fs.writeFileSync(path.join(OUT, 'gains.json'), JSON.stringify(gains, null, 1) + '\n');
  const m = await page.evaluate(() => window.renderMusic());
  const tmp = path.join(OUT, 'music_tmp.wav');
  wav(tmp, m);
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', tmp, '-c:a', 'libvorbis', '-q:a', '4', path.join(ROOT, 'assets/sounds/music.ogg')]);
  fs.unlinkSync(tmp);
  console.log('musique', (m.ch[0].length / m.sr).toFixed(1) + ' s, boucle à ' + m.loop.toFixed(4) + ' s, crête ' + peak(m).toFixed(2));
  await browser.close();
})();
