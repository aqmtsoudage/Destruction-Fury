#!/usr/bin/env node
// Depuis la racine : node tools/regression/alaska_sapins.js
const fs = require('node:fs'), assert = require('node:assert/strict');
const read = f => fs.readFileSync(f, 'utf8');
const web = read('docs/index.html'), gd = read('shaders/alaska_fir.gdshader');
for (const [fn, entry] of [['vec3 fir_wind', 'void vertex'], ['vec3 fir_surface', 'void fragment']]) {
  const block = (src, end) => {
    const start = src.indexOf(fn), stop = src.indexOf(end, start);
    assert(start >= 0 && stop > start, fn);
    return src.slice(start, stop).trim().replaceAll('texture2D(', 'texture(');
  };
  assert.equal(block(web, '`'), block(gd, entry));
}
for (const map of ['diff', 'nor_gl', 'twigs']) {
  const name = 'alaska_fir_' + map + '.webp', file = fs.readFileSync('docs/maps/' + name);
  assert(file.equals(fs.readFileSync('assets/arenas/' + name)), name);
  assert.equal(file.toString('ascii', 8, 12), 'WEBP');
  if (map === 'twigs') assert(file.includes(Buffer.from('ALPH')), 'Atlas sans découpe');
}
const data = fs.readFileSync('docs/maps/alaska_decor.bin');
const b64 = read('assets/arenas/alaska_decor_data.gd').match(/const B64 := "([^"]+)"/)[1];
assert(data.equals(require('node:zlib').gunzipSync(Buffer.from(b64, 'base64'))));
assert.equal(data.toString('ascii', 0, 4), 'AKD1');
let offset = 8;
const trees = new Map(), counts = [0, 0, 0, 0];
for (let i = 0; i < data.readUInt32LE(4); i++) {
  const kind = data[offset], lod = data[offset + 1], variant = data[offset + 3];
  const nv = data.readUInt32LE(offset + 4), ni = data.readUInt32LE(offset + 8);
  const normals = offset + 16 + 6 * nv, colors = normals + 3 * nv + (nv & 1);
  const layer = colors + nv * 4, indices = layer + nv + (nv & 1);
  if (kind === 5) {
    for (let j = 0; j < nv; j++) {
      if (data[colors + j * 4 + 2] === 0) counts[data[normals + 3 * j] & 3]++;
    }
  }
  if (kind === 3) {
    assert(!trees.has(variant), 'Maillage dupliqué');
    trees.set(variant, ni / 3);
    if (variant >= 8) {
      assert.equal(lod, 2);
      assert(ni > 0 && ni % 3 === 0);
      // Un triangle ne doit jamais interpoler entre deux matières.
      const layers = new Set();
      for (let j = 0; j < ni; j += 3) {
        const ids = [0, 1, 2].map(k => {
          const index = data.readUInt16LE(indices + 2 * (j + k));
          assert(index < nv);
          const val = data[layer + index];
          return val === 0 ? 'écorce' : val < 128 ? 'neige' : 'aiguilles';
        });
        assert(ids.every(v => v === ids[0]));
        layers.add(ids[0]);
      }
      assert.equal(layers.size, 3);
    }
  }
  offset = indices + ni * 2;
}
assert.equal(offset, data.length);
assert.deepEqual([...trees.keys()].sort((a,b) => a-b), Array.from({length: 12}, (_, i) => i));
assert.equal(counts.reduce((n, c) => n + c), 17);
assert(counts.every(c => c > 0));
const total = counts.reduce((n, c, k) => n + c * trees.get(k + 8), 0);
console.log('SAPINS OK', counts, 'instances par modèle,', total, 'triangles, atlas, shaders et décor concordants');
