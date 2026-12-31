#!/usr/bin/env node
// Depuis la racine : node tools/regression/alaska_paddock.js
// Un seul bloc de carrosserie, dont chaque préfixe doit être un maillage complet.
const fs = require('node:fs'), assert = require('node:assert/strict');
const { gunzipSync } = require('node:zlib');
const read = f => fs.readFileSync(f, 'utf8');
const web = read('docs/index.html');
const gd = read('shaders/alaska_fleet.gdshader');
const surface = gd.slice(gd.indexOf('vec3 fleet_surface'), gd.indexOf('void fragment')).trim();
assert(surface.length > 0 && web.includes('const AK_FLEET=`' + surface + '`;'), 'Écart de matière');
const raw = fs.readFileSync('docs/maps/alaska_decor.bin');
const b64 = read('assets/arenas/alaska_decor_data.gd').match(/const B64 := "([^"]+)"/)[1];
assert(raw.equals(gunzipSync(Buffer.from(b64, 'base64'))), 'Décors Web et Godot différents');
assert.equal(raw.toString('ascii', 0, 4), 'AKD1');
const counts = [0, 0, 0, 0], sites = [[-113.5,27],[-110,-3],[-112,-15.5],[-116.5,3.5],[-106.2,4],[-106.6,19.5]];
let o = 8, blocks = 0;
for (let i = 0; i < raw.readUInt32LE(4); i++) {
  const offset = o, nv = raw.readUInt32LE(o+4), ni = raw.readUInt32LE(o+8), pos = o+16;
  const tag = pos + 13*nv + (nv&1), idx = tag + nv + (nv&1);
  o = idx + 2*ni;
  if (raw[offset] !== 1 || raw[offset+3] !== 2) continue;
  blocks++;
  assert.equal(raw[offset+1], 0);
  assert.equal(raw[offset+2], 8);
  assert.equal(ni % 3, 0);
  const hits = sites.map(() => 0), layers = raw.subarray(tag, tag+nv);
  const point = j => [0,2,4].map(axis => raw.readInt16LE(pos+6*j+axis));
  for (let j = 0; j < nv; j++) {
    const x = raw.readInt16LE(pos+6*j)/256, z = raw.readInt16LE(pos+6*j+4)/256;
    assert(x < -102 && x > -123 && z > -21 && z < 34, 'Hors du paddock');
    assert((layers[j]&7) <= 4 && layers[j] < 32);
    if (layers[j] < 8) sites.forEach(([a,b], k) => { if (Math.hypot(x-a,z-b) < 2) hits[k]++; });
  }
  assert(hits.every(x => x > 80), 'Un engin manque en Low');
  let previous = -1, max = -1;
  for (let j = 0; j < ni; j += 3) {
    const ids = [0,1,2].map(k => raw.readUInt16LE(idx + 2*(j+k)));
    assert(ids.every(v => v < nv && layers[v] === layers[ids[0]]));
    // Aucun triangle aplati par la quantification à 1/256 m.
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
}
assert.equal(o, raw.length);
assert.equal(blocks, 1);
assert(counts.every((n,q) => n > (counts[q-1] || 0) && n <= [4700,8600,11000,12500][q]));
console.log('PADDOCK OK, six emplacements, une surface, triangles par qualité', counts);
