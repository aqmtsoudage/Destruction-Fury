import * as T from 'three';
import {Pass} from '../pass.mjs';
import {noise} from '../noise.mjs';
import {wind} from '../snow/drifts.mjs';
import {reading} from '../snow/reading.mjs';
import {ribbons} from '../snow/stream.mjs';
import {layerReads} from '../switches.mjs';
import {gridReads, gridWrites} from './grid.mjs';

// Moves the finest powder. Every cell of a box of air has a wind speed and an amount of snow
// dust. Each step the wind carries both along, picks up new pushes, and then settles so that
// air never piles up in one place. The dust is heavy, so a thick cloud of it sinks, rolls
// over the ground and billows, the way a small avalanche does.
//
// The steps are Jos Stam's "Stable Fluids" (1999), with two well-known repairs for the swirls
// and edges a coarse grid blurs away: vorticity confinement from "Visual Simulation of Smoke"
// by Ronald Fedkiw, Stam and Henrik Wann Jensen (2001), and the MacCormack step from "An
// Unconditionally Stable MacCormack Method" by Andrew Selle and others (2008).
const turnSeconds = .75;
const tuning = {
  weight: .9,   // how hard a thick cloud pulls the air down
  fall: .16,    // how fast the dust itself sinks through the air, in metres per second
  curl: 16,     // how much swirl to put back
  drag: .35,    // how quickly the air slows down
  thin: .38,    // how quickly the dust thins out
};

export class Flow {
  constructor(renderer, grid, world, {rounds, most}) {
    // `most` is how many pushes there can be at once.
    Object.assign(this, {renderer, grid, world, rounds, most, pushes: []});
    const pair = format => ({now: grid.sheet(format), next: grid.sheet(format)});
    this.wind = pair();
    this.pressure = pair(T.RedFormat);
    this.dust = {...pair(T.RedFormat), back: grid.sheet(T.RedFormat), fixed: grid.sheet(T.RedFormat)};
    this.stretch = [pair(), pair()];
    this.solids = grid.sheet();
    this.swirl = grid.sheet();
    this.pile = grid.sheet(T.RGFormat);
    this.uniforms = {
      ...world.uniforms, ...grid.uniforms, dt: {value: 0}, way: {value: 1}, keep: {value: 1}, sinks: {value: 0}, shift: {value: new T.Vector3()},
      ...Object.fromEntries(['field', 'forward', 'back', 'wind', 'dust', 'solids', 'swirl', 'pile', 'pressure'].map(key => [key, {value: null}])),
      ballSpeed: {value: new T.Vector3()}, count: {value: 0},
      pushAt: {value: Array.from({length: most}, () => new T.Vector4())}, pushWay: {value: Array.from({length: most}, () => new T.Vector4())}, outs: {value: new Float32Array(most)},
      ...Object.fromEntries(Object.entries(tuning).map(([key, value]) => [key, {value}])),
    };
    this.passes = Object.fromEntries(Object.entries(kernels).map(([name, kernel]) => [name, new Pass(renderer, shared + kernel, this.uniforms, {defines: {MOST: most}})]));
    this.clear();
  }

  clear() {
    this.pushes.length = this.age = 0;
    this.quiet = 1e3;
    this.renderer.setClearColor(0, 0);
    for (const sheet of [this.pressure.now, this.wind.now, this.dust.now, ...this.stretch.map(s => s.now)]) { this.renderer.setRenderTarget(sheet); this.renderer.clear(); }
    this.renderer.setRenderTarget(null);
  }
  // Is there anything in the air?
  get busy() { return this.quiet < 9 || this.windy; }
  // In a strong wind loose snow lifts off the ground all the time.
  get windy() { return this.world.switches.is('stream') && this.world.gust.value > 2; }

  // Throw dust into the air around a spot, and push the air there. `out` is how fast it leaves
  // from the middle, `way` the speed all of it shares, `amount` how thick it gets in the middle.
  push(at, radius, way, out, amount) { this.pushes.push({at: at.clone(), radius, way: way.clone(), out, amount}); }

  run(name, target, inputs = {}) {
    for (const key in inputs) this.uniforms[key].value = inputs[key].texture;
    this.passes[name].draw(target);
  }
  // Draw the new values, then make them the current ones.
  renew(name, pair, inputs) {
    this.run(name, pair.next, inputs);
    [pair.now, pair.next] = [pair.next, pair.now];
  }

  // Keep the ball and the snow below it inside the box. While something hangs in the air the box
  // moves only as far as it must, so the trail stays inside too, and by whole cells, so nothing
  // blurs. `y` is the height of the snow.
  center(x, y, z) {
    const {gridCorner, cellSize, shift} = this.uniforms, corner = gridCorner.value, cell = cellSize.value, {size} = this.grid;
    shift.value.set(0, 0, 0);
    if (!this.busy) { corner.set(x * .4 - size.x / 2, y - .6, z * .4 - size.z / 2).divideScalar(cell).round().multiplyScalar(cell); return; }
    const move = (axis, from, most) => { if (Math.abs(from) > most) shift.value[axis] = Math.round((from - Math.sign(from) * most) / cell); };
    move('x', x - corner.x - size.x / 2, size.x / 2 - 1.1);
    move('y', y - corner.y - .6, .4);
    move('z', z - corner.z - size.z / 2, size.z / 2 - 1.1);
    corner.addScaledVector(shift.value, cell);
  }

  step(dt, ball) {
    const {uniforms: u, wind, dust, pressure, solids, swirl, pile, pushes} = this;
    if (pushes.length || this.windy) this.quiet = 0;
    if (!this.busy) return;
    this.quiet += dt;
    if (!this.busy) { this.clear(); return; }
    this.age += dt;
    u.dt.value = dt;
    u.ballSpeed.value.copy(ball.speed);
    // With too many at once, the thinnest are left out.
    const now = pushes.sort((a, b) => b.amount - a.amount).slice(0, this.most);
    pushes.length = 0;
    now.forEach(({at, radius, way, out, amount}, i) => { u.pushAt.value[i].set(at.x, at.y, at.z, radius); u.pushWay.value[i].set(way.x, way.y, way.z, amount); u.outs.value[i] = out; });
    u.count.value = now.length;

    this.run('solids', solids);
    // The wind carries itself, then gets pushed.
    u.way.value = 1; u.sinks.value = 0;
    this.renew('carry', wind, {field: wind.now, wind: wind.now});
    const shifted = u.shift.value.clone();
    u.shift.value.set(0, 0, 0);
    this.run('swirl', swirl, {wind: wind.now});
    u.shift.value.copy(shifted);
    this.renew('press', wind, {wind: wind.now, dust: dust.now, swirl, solids});
    u.shift.value.set(0, 0, 0);
    // Air that piles up raises the pressure. The pressure pushes it apart again.
    this.run('pile', pile, {wind: wind.now, solids});
    for (let i = 0; i < this.rounds; i++) this.renew('relax', pressure, {pressure: pressure.now, pile, solids});
    this.renew('settle', wind, {wind: wind.now, pressure: pressure.now, pile, solids});
    // The wind carries the dust. One trip blurs it, so go there, come back, and take off half
    // of what the round trip got wrong.
    u.shift.value.copy(shifted); u.sinks.value = tuning.fall;
    this.run('carry', dust.next, {field: dust.now, wind: wind.now});
    u.way.value = -1;
    this.run('carry', dust.back, {field: dust.next, wind: wind.now});
    this.run('correct', dust.fixed, {field: dust.now, forward: dust.next, back: dust.back});
    this.run('feed', dust.now, {field: dust.fixed, solids});
    // The noise rides along too, or it would slide over the cloud like a projected picture.
    // Two copies take turns starting over before they smear. Alex Vlachos moves the water in
    // Portal 2 this way.
    u.way.value = 1;
    this.stretch.forEach((pair, i) => {
      u.keep.value = this.turns[i] < dt / turnSeconds ? 0 : 1;
      this.renew('stretch', pair, {field: pair.now, wind: wind.now});
    });
  }
  // How far each copy of the noise is through its turn, from 0 to 1.
  get turns() { return [0, .5].map(offset => (this.age / turnSeconds + offset) % 1); }
}

const shared = `
in vec2 at;
uniform float dt, way, keep, sinks;
uniform vec3 shift; // how many cells the box has just moved
uniform sampler2D field, forward, back, wind, dust, solids, swirl, pile, pressure;
uniform vec3 ballSpeed;
uniform int count; uniform vec4 pushAt[MOST], pushWay[MOST]; uniform float outs[MOST];
uniform float ${Object.keys(tuning).join(', ')};
uniform float gust; uniform vec3 carried;
const vec3 windWay = vec3(${wind[0]}, 0., ${wind[1]});
${noise}
${reading}
${layerReads}
${ribbons}
${gridReads}
${gridWrites}
const vec3 X = vec3(1., 0., 0.), Y = vec3(0., 1., 0.), Z = vec3(0., 0., 1.);
// 0 at the open sides of the box, 1 a little way in.
float inward(vec3 cell) { vec3 d = min(cell, cells - cell) * cellSize; return smoothstep(0., .4, min(d.x, d.z)) * smoothstep(0., .4, (cells.y - cell.y) * cellSize); }
`;

// Air can't flow into the ground or the ball, so those return the pressure on this side. Past
// the open sides of the box the pressure is zero. Finding the pressure takes many rounds, so
// `pile` works out once which of a cell's six neighbours are solid and keeps it as a number.
const pressureReads = `
float here; int walls;
float pressureAt(int side, vec3 c) {
  if ((walls >> side & 1) == 1) return here;
  return any(lessThan(c, vec3(0.))) || any(greaterThan(c, cells)) ? 0. : texelFetch(pressure, ivec2(tileOf(floor(c.y)) * cells.xz + c.xz), 0).r;
}
void meet(vec3 c, out vec3 after, out vec3 before) {
  walls = int(texelFetch(pile, ivec2(gl_FragCoord.xy), 0).g); here = texelFetch(pressure, ivec2(gl_FragCoord.xy), 0).r;
  after = vec3(pressureAt(0, c + X), pressureAt(1, c + Y), pressureAt(2, c + Z)); before = vec3(pressureAt(3, c - X), pressureAt(4, c - Y), pressureAt(5, c - Z));
}`;

const kernels = {
  // Everything air can't enter. rgb is how fast it moves, alpha is 1 inside.
  solids: `
void main() {
  vec3 p = toWorld(thisCell());
  if (distance(p, ballAt.xyz) < ballAt.w * .94) result = vec4(ballSpeed, 1.);
  else result = vec4(vec3(0.), step(p.y, snowHeight(p.xz, .06)));
}`,
  // Look upwind to find what arrives here. Dust also sinks.
  carry: `
void main() {
  vec3 cell = thisCell() + (way > 0. ? shift : vec3(0.)), from = cell - way * dt * (cellAt(wind, sinks > 0. ? cell - (way > 0. ? shift : vec3(0.)) : cell).xyz - vec3(0., sinks, 0.)) / cellSize;
  result = blendAt(field, from);
}`,
  correct: `
void main() {
  vec3 cell = thisCell(), from = cell + shift - dt * (cellAt(wind, cell).xyz - vec3(0., sinks, 0.)) / cellSize;
  float moved = cellAt(forward, cell).r + .5 * (cellAt(field, cell + shift).r - cellAt(back, cell).r), low = 1e3, high = -1e3;
  // Stay between the values the dust came from, or the correction overshoots.
  vec3 corner = floor(from - .5) + .5;
  for (int i = 0; i < 8; i++) { float v = cellAt(field, corner + vec3(i & 1, i >> 1 & 1, i >> 2 & 1)).r; low = min(low, v); high = max(high, v); }
  result = vec4(clamp(moved, low, high));
}`,
  // The axis and speed of the spin in each cell.
  swirl: `
void main() {
  vec3 c = thisCell();
  vec3 dx = cellAt(wind, c + X).xyz - cellAt(wind, c - X).xyz, dy = cellAt(wind, c + Y).xyz - cellAt(wind, c - Y).xyz, dz = cellAt(wind, c + Z).xyz - cellAt(wind, c - Z).xyz;
  vec3 spin = vec3(dy.z - dz.y, dz.x - dx.z, dx.y - dy.x) * .5 / cellSize;
  result = vec4(spin, length(spin));
}`,
  press: `
void main() {
  vec3 c = thisCell(), p = toWorld(c), v = cellAt(wind, c).xyz;
  v.y -= dt * weight * min(2., cellAt(dust, c + shift).r);
  // The grid blurs small swirls away. Vorticity confinement spins them up again.
  vec3 toward = vec3(cellAt(swirl, c + X).a - cellAt(swirl, c - X).a, cellAt(swirl, c + Y).a - cellAt(swirl, c - Y).a, cellAt(swirl, c + Z).a - cellAt(swirl, c - Z).a);
  v += dt * curl * cellSize * cross(toward / (length(toward) + 1e-3), cellAt(swirl, c).xyz);
  // The breeze over the clearing.
  v.xz += (windWay.xz * gust * .8 - v.xz) * (1. - exp(-dt * (.4 + .25 * gust)));
  for (int i = 0; i < count; i++) {
    vec3 away = p - pushAt[i].xyz; float r = length(away) / pushAt[i].w;
    if (r < 1.6) v = mix(v, pushWay[i].xyz + away / (length(away) + .01) * outs[i], exp(-r * r * 2.2) * .92);
  }
  v *= exp(-dt * drag) * mix(.9, 1., inward(c));
  vec4 solid = cellAt(solids, c);
  result = vec4(mix(v, solid.xyz, solid.a), 0.);
}`,
  // How much more air flows into each cell than out of it, and which neighbours are solid.
  pile: `
int walls = 0;
vec3 speedAt(int side, vec3 c) {
  if (c.y < 0.) { walls |= 1 << side; return vec3(0.); }
  vec4 solid = cellAt(solids, c);
  if (solid.a > .5) walls |= 1 << side;
  return mix(cellAt(wind, c).xyz, solid.xyz, solid.a);
}
void main() {
  vec3 c = thisCell();
  float sum = speedAt(0, c + X).x - speedAt(3, c - X).x + speedAt(1, c + Y).y - speedAt(4, c - Y).y + speedAt(2, c + Z).z - speedAt(5, c - Z).z;
  result = vec4(.5 * sum, float(walls), 0., 1.);
}`,
  // One round of averaging with the neighbours. Many rounds find the pressure.
  relax: `${pressureReads}
void main() {
  vec3 after, before; meet(thisCell(), after, before);
  result = vec4((after.x + before.x + after.y + before.y + after.z + before.z - texelFetch(pile, ivec2(gl_FragCoord.xy), 0).r) / 6.);
}`,
  settle: `${pressureReads}
void main() {
  vec3 c = thisCell(), after, before; meet(c, after, before);
  vec4 solid = cellAt(solids, c);
  result = vec4(mix(cellAt(wind, c).xyz - .5 * (after - before), solid.xyz, solid.a), 0.);
}`,
  // Add new dust and thin out the old.
  feed: `
void main() {
  vec3 c = thisCell(), p = toWorld(c);
  float here = cellAt(field, c).r;
  for (int i = 0; i < count; i++) { float r = distance(p, pushAt[i].xyz) / pushAt[i].w; here += pushWay[i].w * exp(-r * r * 2.6); }
  // The wind picks loose snow up in ribbons and keeps it close to the ground.
  if (gust > 1.) {
    float above = p.y - snowHeight(p.xz, .06), low = 1. - smoothstep(.0, .05 + .012 * gust, above);
    if (low > 0.) { float ribbons = ribbon(p.xz, carried); here += dt * low * ribbons * ribbons * smoothstep(1.5, 7., gust) * on(streamLayer, p.xz) * 3.2 * max(0., 1. - here); }
  }
  here = max(0., here * exp(-dt * thin * (1. + .35 * gust)) - dt * .012);
  result = vec4(min(4., here) * (1. - cellAt(solids, c).a) * mix(.92, 1., inward(c)));
}`,
  // How far each cell's noise has travelled since its turn began.
  stretch: `
void main() {
  vec3 cell = thisCell(), move = dt * cellAt(wind, cell).xyz;
  result = vec4((blendAt(field, cell + shift - move / cellSize).xyz - move) * keep, 1.);
}`,
};
