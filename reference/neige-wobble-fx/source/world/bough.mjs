import * as T from 'three';
import {seeded} from '../random.mjs';
import {strips} from '../sight.mjs';

// One spruce bough, a metre long, pointing along x: the snow it carries and its needles.
// Whole trees are made of copies of a few of these.

// The larger of two numbers, rounded off where they meet. This is Inigo Quilez's smooth
// minimum, turned around.
const smoothMax = (a, b, k) => { const h = Math.max(0, k - Math.abs(a - b)) / k; return Math.max(a, b) + h * h * k * .25; };

export function genBough(random, across) {
  // A bough has one long axis and side twigs that all lean forward, each to its own degree.
  const twigs = [{x0: .02, z0: 0, x1: .98, z1: .05 * (random() - .5), load: 1}], pairs = 6 + Math.floor(random() * 3);
  for (let i = 0; i < pairs; i++) for (const side of [-1, 1]) {
    const x = .08 + .80 * (i + .6 * random() + (side > 0 ? .35 : 0)) / pairs, long = (.50 * (1 - x) ** .75 + .09) * (.55 + .75 * random()), angle = .50 + .75 * random();
    twigs.push({x0: x, z0: .04 * (random() - .5), x1: x + Math.cos(angle) * long, z1: side * Math.sin(angle) * long, load: random() < .22 ? 0 : .55 + .7 * random()});
  }
  // The whole bough droops, and its twigs hang down on both sides.
  const sag = (x, z) => .13 * x - .44 * x * x - .85 * z * z - .12 * Math.abs(z);
  // Snow follows the twigs. Each carries a row of small clumps that grow together into a finger,
  // thinner toward the tip, and here and there one has dropped out and the needles show.
  const clumps = [], lay = seeded(Math.round(twigs[1].x1 * 1e6));
  for (const {x0, z0, x1, z1, load} of twigs) {
    if (!load) continue;
    const main = clumps.length === 0, long = Math.hypot(x1 - x0, z1 - z0), count = Math.max(2, Math.round(long / (main ? .060 : .042)));
    for (let i = 0; i < count; i++) {
      if (lay() < .10) continue;
      const t = (main ? .04 : .12) + (main ? .96 : .92) * (i + .6 * lay()) / count, wide = (main ? .072 : .054 * Math.min(1.15, load)) * (1 - .45 * t) * (.70 + .62 * lay());
      clumps.push({x: x0 + (x1 - x0) * t + .016 * (lay() - .5), z: z0 + (z1 - z0) * t + .022 * (lay() - .5), c: (x1 - x0) / long, s: (z1 - z0) / long, wide, long: wide * (1. + .5 * lay())});
    }
  }
  const ragged = Array.from({length: 190}, () => [random() * 1.15 - .03, random() * 1.3 - .65, .010 + .032 * random(), (random() - .62) * .10]);
  const thickness = (x, z) => {
    let top = -1;
    for (const {x: cx, z: cz, c, s, wide, long} of clumps) {
      const dx = x - cx, dz = z - cz, along = (dx * c + dz * s) / long, aside = (dz * c - dx * s) / wide;
      top = smoothMax(top, wide * (1 - along * along - aside * aside), .030);
    }
    for (const [rx, rz, r, h] of ragged) { const d = ((x - rx) ** 2 + (z - rz) ** 2) / (r * r); if (d < 6) top += h * Math.exp(-d); }
    return top;
  };
  const bumps = Array.from({length: 60}, () => [random() * 1.05, random() * 1.1 - .55, .022 + .06 * random(), 1.5 * random() - .6]);
  const swell = (x, z) => Math.max(.6, bumps.reduce((sum, [kx, kz, r, h]) => sum + .42 * h * Math.exp(-((x - kx) ** 2 + (z - kz) ** 2) / (r * r)), 1));
  // A rounded sheet over the clumps and a flatter one just under them.
  const wide = .68, rows = Math.round(across * 1.25), columns = across, line = columns + 1, cells = [];
  for (let i = 0; i <= rows; i++) for (let j = 0; j <= columns; j++) {
    const x = -.06 + 1.24 * i / rows, z = wide * (2 * j / columns - 1), raw = thickness(x, z);
    cells.push({x, z, raw, thick: raw > 0 ? Math.sqrt(raw * .16) * swell(x, z) : 0});
  }
  // Pull the corners just outside the snow onto its edge, so the outline runs smoothly.
  const moved = cells.map(cell => ({...cell}));
  cells.forEach((cell, k) => {
    if (cell.raw > 0) return;
    const i = Math.floor(k / line), j = k % line, near = [];
    for (let di = -1; di <= 1; di++) for (let dj = -1; dj <= 1; dj++) if (cells[(i + di) * line + j + dj]?.raw > 0 && j + dj >= 0 && j + dj <= columns) near.push(cells[(i + di) * line + j + dj]);
    if (!near.length) return;
    const sum = near.reduce((to, inside) => { const t = cell.raw / (cell.raw - inside.raw); return {x: to.x + cell.x + (inside.x - cell.x) * t, z: to.z + cell.z + (inside.z - cell.z) * t}; }, {x: 0, z: 0});
    Object.assign(moved[k], {x: sum.x / near.length, z: sum.z / near.length});
  });
  const snow = {position: [], bare: [], thick: [], index: []};
  const add = (cell, top) => {
    const y = sag(cell.x, cell.z);
    snow.position.push(cell.x, y + (top ? cell.thick : -.25 * cell.thick), cell.z);
    snow.bare.push(y);
    snow.thick.push(top ? cell.thick : -cell.thick);
    return snow.position.length / 3 - 1;
  };
  const tops = moved.map(cell => add(cell, true)), undersides = moved.map(cell => add(cell, false));
  // Triangles between every corner, or between every second one for trees further away.
  const weave = skip => {
    const index = [], quad = ([p, q, r, s], flip) => flip ? index.push(p, r, q, q, r, s) : index.push(p, q, r, q, s, r);
    strips(Math.ceil(columns / skip), Math.ceil(rows / skip), (j, i) => {
      const [top, bottom] = [i, i + 1].map(at => Math.min(rows, at * skip) * line), [left, right] = [j, j + 1].map(at => Math.min(columns, at * skip)), corners = [top + left, top + right, bottom + left, bottom + right];
      if (corners.every(c => moved[c].thick === 0)) return;
      quad(corners.map(c => tops[c]), false);
      quad(corners.map(c => undersides[c]), true);
    });
    return index;
  };
  snow.index = weave(1);
  const made = mesh(snow), facing = made.attributes.normal;
  // The coarse triangles reach some corners that the fine ones don't, and those face no way yet.
  for (const [corners, up] of [[tops, 1], [undersides, -1]]) for (const c of corners) if (!facing.getX(c) && !facing.getY(c) && !facing.getZ(c)) facing.setY(c, up);
  const coarse = new T.BufferGeometry(), needles = mesh(genNeedles(random, twigs, sag));
  Object.assign(coarse, {attributes: made.attributes}).setIndex(weave(2));
  // How far any of it reaches from a spot in its middle, and up or down.
  let reach = 0, tall = 0;
  for (const {attributes: {position: p}} of [made, needles]) for (let i = 0; i < p.count; i++) { reach = Math.max(reach, Math.hypot(p.getX(i) - .6, p.getY(i), p.getZ(i))); tall = Math.max(tall, Math.abs(p.getY(i))); }
  return {snow: made, coarse, needles, reach, tall};
}

// Each twig is a row of short sprays to both sides, with more hanging below it.
function genNeedles(random, twigs, sag) {
  const needles = {position: [], uv: [], index: [], shade: []};
  const spray = (from, to, wide, tip, dark) => {
    const way = to.clone().sub(from), aside = new T.Vector3(-way.z, 0, way.x).normalize().multiplyScalar(wide).applyAxisAngle(way.clone().normalize(), tip), first = needles.position.length / 3;
    for (const t of [0, 1]) for (const side of [-1, 1]) {
      const p = from.clone().addScaledVector(way, t).addScaledVector(aside, side);
      p.y -= .16 * way.length() * t * t;
      needles.position.push(p.x, p.y, p.z);
      needles.uv.push(t, side * .5 + .5);
      needles.shade.push(dark * (.5 + .5 * t));
    }
    needles.index.push(first, first + 1, first + 2, first + 1, first + 3, first + 2);
  };
  const on = (x, z, down = .03) => new T.Vector3(x, sag(x, z) - down, z);
  for (const {x0, z0, x1, z1} of twigs) {
    const reach = 1.10 + .16 * random(), from = on(x0, z0), to = on(x0 + (x1 - x0) * reach, z0 + (z1 - z0) * reach), long = from.distanceTo(to);
    const angle = Math.atan2(z1 - z0, x1 - x0), rows = Math.max(2, Math.round(long / .062));
    for (let k = 0; k < rows; k++) for (const side of k === rows - 1 ? [0] : [-1, 1]) {
      const t = (k + .3 + .5 * random()) / rows, root = from.clone().lerp(to, t), way = angle + side * (.65 + .4 * random()), size = (.105 + .07 * random()) * (1.15 - .45 * t);
      spray(root, root.clone().add(new T.Vector3(Math.cos(way) * size, -.45 * size * random(), Math.sin(way) * size)), size * .30, (random() - .5) * 1.6, .7 + .3 * t);
    }
    for (let k = 0, hanging = Math.round(4 + long * 13); k < hanging; k++) {
      const t = .10 + .90 * (k + random()) / hanging, size = .06 + .10 * random(), root = from.clone().lerp(to, t), turn = random() * 6.283;
      spray(root, root.clone().add(new T.Vector3(Math.cos(turn) * .45 + .25, -1, Math.sin(turn) * .45).multiplyScalar(size)), size * .32, random() * 3, .62);
    }
    // A few tips stick out through the top of the snow.
    for (let k = 0; k < 2; k++) {
      const t = .25 + .75 * random(), root = from.clone().lerp(to, t), way = angle + (random() - .5) * 2.4, size = .08 + .05 * random();
      spray(root, root.clone().add(new T.Vector3(Math.cos(way) * size, size * .75, Math.sin(way) * size)), size * .28, random() * 3, 1.05);
    }
  }
  return needles;
}

function mesh({position, index, ...rest}) {
  const geometry = new T.BufferGeometry();
  geometry.setAttribute('position', new T.Float32BufferAttribute(position, 3));
  geometry.setIndex(index);
  for (const [name, list] of Object.entries(rest)) geometry.setAttribute(name, new T.Float32BufferAttribute(list, name === 'uv' ? 2 : 1));
  geometry.computeVertexNormals();
  return geometry;
}

// One spray of needles, drawn once: a stem with side shoots, each a brush of short needles
// with a gap to the next one, so the sky shows through.
export function needleTexture(random) {
  const canvas = document.createElement('canvas');
  canvas.width = 512; canvas.height = 256;
  const g = canvas.getContext('2d');
  g.lineCap = 'round';
  const line = (x0, y0, x1, y1, wide, color) => { g.strokeStyle = color; g.lineWidth = wide; g.beginPath(); g.moveTo(x0, y0); g.lineTo(x1, y1); g.stroke(); };
  const twig = (x0, y0, angle, long, bare = .04) => {
    const c = Math.cos(angle), s = Math.sin(angle), count = Math.round(long * 1.35);
    line(x0, y0, x0 + c * long, y0 + s * long, 3, '#40342a');
    for (let i = 0; i < count; i++) {
      // Needles grow all around a twig, so many are seen end on and look short.
      const t = bare + (1 - bare) * i / count, side = i % 2 ? 1 : -1, lean = angle + side * (.35 + .75 * random()), needle = (7 + 15 * random()) * (1 - .35 * t);
      const light = 50 + 62 * random(), frost = random() < .25 ? 52 : 0;
      line(x0 + c * long * t, y0 + s * long * t, x0 + c * long * t + Math.cos(lean) * needle, y0 + s * long * t + Math.sin(lean) * needle, 1.5 + random(),
        `rgb(${light * .64 + frost},${light + frost},${light * .72 + frost * 1.15})`);
    }
  };
  for (let i = 0; i < 13; i++) {
    const t = i / 13, side = i % 2 ? 1 : -1;
    twig(10 + 440 * (t + .05 * random()), 128, side * (.55 + .45 * random()), (150 * (1 - t) ** .7 + 16) * (.45 + .7 * random()));
  }
  twig(0, 128, 0, 492, 0);
  const texture = new T.CanvasTexture(canvas);
  texture.anisotropy = 4;
  texture.colorSpace = T.SRGBColorSpace;
  return texture;
}
