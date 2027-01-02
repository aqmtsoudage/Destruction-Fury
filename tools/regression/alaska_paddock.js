#!/usr/bin/env node
// Depuis la racine : node tools/regression/alaska_paddock.js
// Un bloc opaque pour les six engins, un pour le refuge, un pour le pont et les rives. Chaque préfixe doit être un maillage complet.
const fs = require('node:fs'), assert = require('node:assert/strict');
const { gunzipSync } = require('node:zlib');
const read = f => fs.readFileSync(f, 'utf8');
const web = read('docs/index.html');
for (const name of ['fleet', 'lodge', 'bridge']) {
  const gd = read('shaders/alaska_' + name + '.gdshader');
  const surface = gd.slice(gd.indexOf('vec3 ' + name + '_surface'), gd.indexOf('void fragment')).trim();
  assert(surface.length > 0 && web.includes('const AK_' + name.toUpperCase() + '=`' + surface + '`;'), 'Écart de matière ' + name);
}
const portal = read('shaders/alaska_ouvrage.gdshader');
const timber = portal.slice(portal.indexOf('vec3 alaska_timber'), portal.indexOf('void fragment')).trim();
assert(timber.length && web.includes('const AK_TIMBER=`' + timber.replaceAll('texture(', 'texture2D(') + '`;'), 'Écart de matière du portique');
const ground = read('shaders/ground_snow.gdshader');
const deck = ground.slice(ground.indexOf('float deck_surface'), ground.indexOf('void fragment')).trim();
assert(deck.length && web.includes('const AK_DECK=`' + deck.replaceAll('texture(', 'texture2D(') + '`;'), 'Écart du platelage');
const raw = fs.readFileSync('docs/maps/alaska_decor.bin');
const b64 = read('assets/arenas/alaska_decor_data.gd').match(/const B64 := "([^"]+)"/)[1];
assert(raw.equals(gunzipSync(Buffer.from(b64, 'base64'))), 'Décors Web et Godot différents');
assert.equal(raw.toString('ascii', 0, 4), 'AKD1');
assert(fs.readFileSync('docs/maps/alaska_atlas.webp').equals(fs.readFileSync('assets/arenas/alaska_atlas.webp')), 'Atlas Alaska différents');
const huts = [[-95,-62],[38,128],[-66,152]];
const lamps = [[-108,9],[-113,14.5],[-119,12]];
const masts = [[-107,-24],[-107,27],[107,-8],[107,26]];
const lights = new Map();
const sites = [[-113.5,27],[-110,-3],[-112,-15.5],[-116.5,3.5],[-106.2,4],[-106.6,19.5]];
const budgets = {2: [4700,8600,11000,12500], 3: [4400,10400,14500,16500], 4: [3000,5400,11200,13000]};
const found = new Set();
let o = 8, portalDetail = 0, atlasSurface = 0;
for (let i = 0; i < raw.readUInt32LE(4); i++) {
  const offset = o, nv = raw.readUInt32LE(o+4), ni = raw.readUInt32LE(o+8), pos = o+16;
  const tag = pos + 13*nv + (nv&1), idx = tag + nv + (nv&1);
  o = idx + 2*ni;
  // Contrôler les points de lumière après quantification, dans les lots communs à toutes les qualités.
  const kind = raw[offset];
  if ([2,5,6,7].includes(kind)) {
    assert.equal(raw[offset+1], 0);
    const scale = 1 << raw[offset+2];
    const vertices = Array.from({length:nv}, (_, j) =>
      [0,2,4].map(axis => raw.readInt16LE(pos+6*j+axis)/scale));
    if (kind === 5) {
      const [x,z] = huts[0];
      assert(vertices.every(([u,,v]) => Math.hypot(u-x,v-z)>5), 'Arbre dans le toit ou le perron du trappeur');
    } else {
      assert(!lights.has(kind), 'Lot de lumière ou d’atlas dédoublé');
      lights.set(kind, vertices);
    }
  }
  if (raw[offset] === 6) {
    const smoke = [...raw.subarray(tag,tag+nv)].filter(k => k >= 3);
    assert.deepEqual(smoke, [3,4,5,6], 'Phases du panache');
    continue;
  }
  const variant = raw[offset+3];
  if (raw[offset] === 7) atlasSurface++;
  if (raw[offset] === 1 && variant === 0 && raw[offset+1] === 1) {
    // Le mobilier Standard précède la quincaillerie du portique et des toiles.
    portalDetail++;
    let finest = false, first = 0, used = -1;
    for (let j = 0; j < ni; j += 3) {
      const corners = [0,1,2].map(k => raw.readUInt16LE(idx + 2*(j+k)));
      const e = raw[tag+corners[0]];
      assert(corners.every(v => v < nv && raw[tag+v] === e));
      assert(e === 8 || (!finest && e === 0));
      if (!finest && e === 8) {
        first = used+1;
        assert.equal(corners[0], first);
        finest = true;
      }
      if (finest) assert(corners.every(v => v >= first));
      used = Math.max(used, ...corners);
    }
    assert(finest);
  }
  if (raw[offset] !== 1 || !budgets[variant]) continue;
  assert(!found.has(variant), 'Plusieurs dessins opaques');
  found.add(variant);
  const bridge = variant === 4, lodge = variant === 3, scale = lodge ? 128 : 256;
  const counts = [0, 0, 0, 0];
  assert.equal(raw[offset+1], 0);
  assert.equal(1 << raw[offset+2], scale);
  assert.equal(ni % 3, 0);
  const hits = sites.map(() => 0), layers = raw.subarray(tag, tag+nv);
  const point = j => [0,2,4].map(axis => raw.readInt16LE(pos+6*j+axis));
  for (let j = 0; j < nv; j++) {
    const [x,y,z] = point(j).map(t => t/scale);
    if (bridge) {
      // La superstructure doit rester dans la lisse après quantification. Les corniches
      // se trouvent sous la limite de chute, sans empiéter sur le bord praticable.
      assert(layers[j] < 32);
      if (z >= -2.5) {
        assert(x >= 87.33 && x <= 87.77 && z <= 14.5 && y <= 3, 'Hors du garde-corps');
      } else {
        const t = Math.pow(Math.min(1, Math.max(0, (z+58)/44)), 1.4);
        assert(z < -20 && y <= 5.5*(1-t*t*(3-2*t))-6, 'Corniche au-dessus du seuil de chute');
      }
      continue;
    }
    if (lodge) {
      assert(x > -137 && x < -116 && z > -19 && z < 7 && y > 0 && y < 15, 'Hors du refuge');
      assert((layers[j]&7) <= 5 && layers[j] < 32);
      continue;
    }
    assert(x < -102 && x > -123 && z > -21 && z < 34, 'Hors du paddock');
    assert((layers[j]&7) <= 4 && layers[j] < 32);
    if (layers[j] < 8) sites.forEach(([a,b], k) => { if (Math.hypot(x-a,z-b) < 2) hits[k]++; });
  }
  if (!bridge && !lodge) assert(hits.every(x => x > 80), 'Un engin manque en Low');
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
  console.log(bridge ? 'PONT OK' : lodge ? 'REFUGE OK' : 'PADDOCK OK', 'une surface, triangles par qualité', counts);
}
assert.equal(o, raw.length);
assert.equal(found.size, 3);
assert.equal(portalDetail, 1, 'Un seul lot Standard avec une fin High');
assert.equal(atlasSurface, 1, 'Un seul lot pour les toiles et enseignes');
console.log('ARCHE OK', 'préfixe Standard, détails High, atlas partagé');

const nearby = (kind,[x,z],radius) => lights.get(kind).filter(([u,,v]) => Math.hypot(u-x,v-z) < radius);
for (const site of [...huts,...lamps,...masts]) assert.equal(nearby(6,site,huts.includes(site) ? 4 : 1).length, 1, 'Halo absent ou en double à '+site);
for (const site of huts) {
  assert(nearby(7,site,5).length >= 16, 'Bardage incomplet à '+site);
  assert(nearby(2,site,4).length >= 8, 'Vitrage absent à '+site);
}
for (const site of lamps) assert(nearby(2,site,1).length >= 8, 'Lanterne absente à '+site);
for (const site of masts) {
  const glass = nearby(2,site,3).filter(([,y]) => y>18);
  assert.equal(glass.length, 32, 'Huit glaces de projecteurs attendues à '+site);
  // L’arête supérieure doit avancer vers le centre de la piste pour éclairer vers le bas.
  for (let j=0; j<glass.length; j+=4) {
    const [x,y,z] = glass[j], [u,h,v] = glass[j+3];
    assert(h>y && (u-x)*site[0]+(v-z)*site[1]<0, 'Projecteur mal orienté à '+site);
  }
}
console.log('CABANES OK, trois bardages, dix halos, trois lanternes et quatre herses orientées');
