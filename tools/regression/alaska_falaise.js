#!/usr/bin/env node
// Depuis la racine : node tools/regression/alaska_falaise.js
// Contrôle le décor AKD1 partagé et les cartes du matériau sans lancer le jeu.
const fs = require('node:fs'), assert = require('node:assert/strict');
const { gunzipSync } = require('node:zlib');
const read = f => fs.readFileSync(f, 'utf8');
const web = read('docs/index.html');
const gd = read('shaders/alaska_cliff.gdshader');
for (const [fn, entry] of [['vec3 cliff_uv', 'void vertex'], ['vec4 cliff_surface', 'void fragment']]) {
  const block = (src, end) => {
    const start = src.indexOf(fn), stop = src.indexOf(end, start);
    assert(start >= 0 && stop > start, fn);
    return src.slice(start, stop).trim().replaceAll('texture2D(', 'texture(');
  };
  assert.equal(block(web, '`;'), block(gd, entry));
}
for (const map of ['color', 'normal', 'ao']) {
  const name = 'alaska_cliff_' + map + '.webp';
  const file = fs.readFileSync('docs/maps/' + name);
  assert(file.equals(fs.readFileSync('assets/arenas/' + name)), name);
  assert.equal(file.toString('ascii', 8, 12), 'WEBP');
}
const data = fs.readFileSync('docs/maps/alaska_decor.bin');
const b64 = read('assets/arenas/alaska_decor_data.gd').match(/const B64 := "([^"]+)"/)[1];
assert(data.equals(gunzipSync(Buffer.from(b64, 'base64'))), 'Décors Web et Godot différents');
assert.equal(data.toString('ascii', 0, 4), 'AKD1');
let offset = 8, triangles = 0;
for (let i = 0; i < data.readUInt32LE(4); i++) {
  const kind = data[offset], variant = data[offset + 3];
  const nv = data.readUInt32LE(offset + 4), ni = data.readUInt32LE(offset + 8);
  const indices = offset + 16 + 14 * nv + 2 * (nv & 1);
  if (kind === 1 && variant === 1) {
    assert.equal(data[offset + 1], 0, 'Paroi absente en Low');
    assert.equal(ni % 3, 0);
    for (let j = 0; j < ni; j++) assert(data.readUInt16LE(indices + 2 * j) < nv);
    triangles += ni / 3;
  }
  offset = indices + ni * 2;
}
assert.equal(offset, data.length);
assert(triangles > 0);
console.log('FALAISE OK', triangles, 'triangles, 3 cartes, shaders et décor concordants');
