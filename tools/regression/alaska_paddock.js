#!/usr/bin/env node
// Depuis la racine : node tools/regression/alaska_paddock.js
// Un bloc opaque pour les six engins, un pour le refuge. Chaque préfixe doit être un maillage complet.
const fs = require('node:fs'), assert = require('node:assert/strict');
const { gunzipSync } = require('node:zlib');
const read = f => fs.readFileSync(f, 'utf8');
const web = read('docs/index.html');
for (const name of ['fleet', 'lodge']) {
  const gd = read('shaders/alaska_' + name + '.gdshader');
  const surface = gd.slice(gd.indexOf('vec3 ' + name + '_surface'), gd.indexOf('void fragment')).trim();
  assert(surface.length > 0 && web.includes('const AK_' + name.toUpperCase() + '=`' + surface + '`;'), 'Écart de matière ' + name);
}
const raw = fs.readFileSync('docs/maps/alaska_decor.bin');
const b64 = read('assets/arenas/alaska_decor_data.gd').match(/const B64 := "([^"]+)"/)[1];
assert(raw.equals(gunzipSync(Buffer.from(b64, 'base64'))), 'Décors Web et Godot différents');
assert.equal(raw.toString('ascii', 0, 4), 'AKD1');
const sites = [[-113.5,27],[-110,-3],[-112,-15.5],[-116.5,3.5],[-106.2,4],[-106.6,19.5]];
const budgets = {2: [4700,8600,11000,12500], 3: [4400,10400,14500,16500]};
const found = new Set();
let o = 8;
for (let i = 0; i < raw.readUInt32LE(4); i++) {
  const offset = o, nv = raw.readUInt32LE(o+4), ni = raw.readUInt32LE(o+8), pos = o+16;
  const tag = pos + 13*nv + (nv&1), idx = tag + nv + (nv&1);
  o = idx + 2*ni;
  if (raw[offset] === 6) {
    const smoke = [...raw.subarray(tag,tag+nv)].filter(k => k >= 3);
    assert.deepEqual(smoke, [3,4,5,6], 'Phases du panache');
    continue;
  }
  const variant = raw[offset+3];
  if (raw[offset] !== 1 || !budgets[variant]) continue;
  assert(!found.has(variant), 'Plusieurs dessins opaques');
  found.add(variant);
  const lodge = variant === 3, scale = lodge ? 128 : 256;
  const counts = [0, 0, 0, 0];
  assert.equal(raw[offset+1], 0);
  assert.equal(1 << raw[offset+2], scale);
  assert.equal(ni % 3, 0);
  const hits = sites.map(() => 0), layers = raw.subarray(tag, tag+nv);
  const point = j => [0,2,4].map(axis => raw.readInt16LE(pos+6*j+axis));
  for (let j = 0; j < nv; j++) {
    const [x,y,z] = point(j).map(t => t/scale);
    if (lodge) {
      assert(x > -137 && x < -116 && z > -19 && z < 7 && y > 0 && y < 15, 'Hors du refuge');
      assert((layers[j]&7) <= 5 && layers[j] < 32);
      continue;
    }
    assert(x < -102 && x > -123 && z > -21 && z < 34, 'Hors du paddock');
    assert((layers[j]&7) <= 4 && layers[j] < 32);
    if (layers[j] < 8) sites.forEach(([a,b], k) => { if (Math.hypot(x-a,z-b) < 2) hits[k]++; });
  }
  if (!lodge) assert(hits.every(x => x > 80), 'Un engin manque en Low');
  let previous = -1, max = -1;
  for (let j = 0; j < ni; j += 3) {
    const ids = [0,1,2].map(k => raw.readUInt16LE(idx + 2*(j+k)));
    assert(ids.every(v => v < nv && layers[v] === layers[ids[0]]));
    // Aucun triangle aplati par la quantification des positions.
    const [a,b,c] = ids.map(point);
    const u = b.map((x,k) => x-a[k]), v = c.map((x,k) => x-a[k]);
    assert(u.some((x,k) => x*v[(k+1)%3] !== v[k]*u[(k+1)%3]), 'Triangle dégénéré');
    const lod = layers[ids[0]] >> 3;
    assert(lod >= previous);
    if (lod !== previous) assert.equal(ids[0], max+1, 'Découpe des sommets incorrecte');
    max = Math.max(max, ...ids);
    previous = lod;
    for (let q = lod; q < 4; q++) counts[q]++;
  }
  assert.equal(max+1, nv);
  assert(counts.every((n,q) => n > (counts[q-1] || 0) && n <= budgets[variant][q]));
  console.log(lodge ? 'REFUGE OK' : 'PADDOCK OK', 'une surface, triangles par qualité', counts);
}
assert.equal(o, raw.length);
assert.equal(found.size, 2);
