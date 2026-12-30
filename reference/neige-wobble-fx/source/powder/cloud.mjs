import * as T from 'three';
import {Pass, genTarget} from '../pass.mjs';
import {depthReads} from '../lens.mjs';
import {dither} from '../noise.mjs';
import {look} from '../world/look.mjs';
import {genBillows} from './billows.mjs';
import {Flow} from './flow.mjs';
import {Grid, gridReads, gridWrites} from './grid.mjs';

// The cloud of fine dust that hangs in the air after something hits the snow. `flow.mjs` moves
// it. This works out how the sun gets through it and draws it: for every pixel it walks along
// the line of sight and adds up the snow it meets.
export class Cloud {
  constructor(renderer, world, {cell, size, rounds, most, steps, share}) {
    Object.assign(this, {renderer, share});
    this.grid = new Grid(new T.Vector3(...size), cell);
    this.flow = new Flow(renderer, this.grid, world, {rounds, most});
    this.lit = this.grid.sheet();
    this.half = genTarget(4, 4, {count: 2});
    this.billows = genBillows(renderer);
    const uniforms = {...world.uniforms, ...this.grid.uniforms, billows: {value: this.billows.texture}, dust: {value: null}, lit: {value: this.lit.texture}, stretchA: {value: null}, stretchB: {value: null}, turns: {value: new T.Vector2()},
      worldFromClip: {value: new T.Matrix4()}, eye: {value: new T.Vector3()}, steps: {value: steps}};
    this.uniforms = uniforms;
    this.lighting = new Pass(renderer, lightShader, uniforms);
    this.marching = new Pass(renderer, marchShader, uniforms);
    this.laying = new Pass(renderer, layShader, {...world.uniforms, cloud: {value: this.half.textures[0]}, surface: {value: this.half.textures[1]}}, {
      blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.SrcAlphaFactor, blendSrcAlpha: T.ZeroFactor, blendDstAlpha: T.OneFactor,
    });
    // The snow below asks how much sun gets past the cloud.
    Object.assign(world.uniforms, this.grid.uniforms, {cloudLit: {value: this.lit.texture}, cloudThere: {value: 0}});
    this.world = world;
  }
  build() { this.billows.build(); }
  push(...what) { this.flow.push(...what); }
  clear() { this.flow.clear(); }
  resize(width, height) { this.half.setSize(Math.max(4, Math.round(width * this.share)), Math.max(4, Math.round(height * this.share))); }

  step(dt, ball) {
    const {flow} = this, {x, z} = ball.at;
    flow.center(x, ball.heights(x, z), z);
    flow.step(dt, ball);
    this.moved = true;
  }
  // Work out the light in the cloud. A picture needs it once, however many steps came before it.
  light() {
    const {flow, uniforms} = this;
    this.world.uniforms.cloudThere.value = flow.busy ? 1 : 0;
    if (!flow.busy || !this.moved) return;
    this.moved = false;
    uniforms.dust.value = flow.dust.now.texture;
    this.lighting.draw(this.lit);
  }
  // Lay the cloud over a finished picture of the ground.
  draw(camera, target) {
    const {flow, uniforms, renderer} = this;
    if (!flow.busy) return;
    uniforms.stretchA.value = flow.stretch[0].now.texture;
    uniforms.stretchB.value = flow.stretch[1].now.texture;
    uniforms.turns.value.fromArray(flow.turns);
    uniforms.worldFromClip.value.multiplyMatrices(camera.matrixWorld, camera.projectionMatrixInverse);
    uniforms.eye.value.setFromMatrixPosition(camera.matrixWorld);
    this.marching.draw(this.half);
    renderer.autoClear = false;
    this.laying.draw(target);
    renderer.autoClear = true;
  }
}

// How much sun gets past the cloud to a point. The ground, and whatever stands on it, use this.
export const pastCloud = `
uniform sampler2D cloudLit; uniform float cloudThere;
${gridReads}
float pastCloud(vec3 p) {
  if (cloudThere < .5) return 1.;
  vec3 cell = toCells(p), room = min(cell, cells - cell);
  float edge = clamp(min(room.x, room.z) * .12, 0., 1.) * step(0., room.y);
  return edge > 0. ? mix(1., blendAt(cloudLit, cell + vec3(0., .8, 0.)).g, edge * on(powderLayer, p.xz)) : 1.;
}`;

const THICK = '9.'; // how much light a metre of dense dust stops

// Once per cell: the dust, then how much sun and sky gets through the cloud, then how much sun
// gets past the trees and the drifts. Doing this once per cell is far cheaper than once per
// step of every line of sight.
const lightShader = `
${look}
${gridReads}
${gridWrites}
uniform sampler2D dust;
float dustAlong(vec3 p, vec3 way, float far) {
  float sum = 0., stride = cellSize * 1.1, t = stride * .7;
  for (int i = 0; i < 22 && t < far; i++) {
    vec3 c = toCells(p + way * t);
    if (!inGrid(c)) break;
    sum += blendAt(dust, c).r * stride;
    t += stride; stride *= 1.11;
  }
  return sum;
}
void main() {
  vec3 cell = thisCell(), p = toWorld(cell);
  float here = cellAt(dust, cell).r, near = here, past = 1., open = 1.;
  // Where there is no dust, only its shade on the snow matters.
  for (int i = 0; i < 3; i++) { vec3 step = vec3(equal(ivec3(i), ivec3(0, 1, 2))); near += cellAt(dust, cell + step).r + cellAt(dust, cell - step).r; }
  // Storing the light that gets through, not the dust in the way, blends smoothly between cells.
  if (near > 0.) { past = pastSnow(p) * pastTrees(p, .002); open = exp(-dustAlong(p, vec3(0., 1., 0.), 2.) * ${THICK} * .16); }
  result = vec4(here, exp(-dustAlong(p, sun, 4.) * ${THICK} * 1.05), open, past);
}`;

const marchShader = `
in vec2 at;
layout(location = 0) out vec4 cloud;   // light toward the eye, then how clear the view stays
layout(location = 1) out vec4 surface; // how far away the solid things behind it are
uniform mat4 worldFromClip; uniform vec3 eye; uniform vec2 turns; uniform int steps;
uniform sampler2D lit, stretchA, stretchB; uniform highp sampler3D billows;
${look}
${depthReads}
${gridReads}
float bumps(vec3 p) { return texture(billows, p * .85).r * .42 + texture(billows, p * 2.1).g * .33 + texture(billows, p * 5.9).g * .25; }
// Henyey-Greenstein: how much light goes on at each angle. 1 means equally much everywhere.
float scatters(float c, float g) { return (1. - g * g) / pow(1. + g * g - 2. * g * c, 1.5); }
void main() {
  vec4 far = worldFromClip * vec4(at * 2. - 1., texture(sceneDepth, at).r * 2. - 1., 1.);
  vec3 ray = far.xyz / far.w - eye; float reach = length(ray); ray /= reach;
  cloud = vec4(0., 0., 0., 1.); surface = vec4(farAt(at));
  // Walk only the part of the line inside the box, and stop at solid things.
  vec3 one = (gridCorner - eye) / ray, other = (gridCorner + gridSize - eye) / ray, near = min(one, other), past = max(one, other);
  float t = max(.02, max(near.x, max(near.y, near.z))), end = min(reach, min(past.x, min(past.y, past.z)));
  if (t >= end) return;
  float full = max(cellSize * .7, (end - t) / float(steps)), c = dot(ray, sun), offset = dither(gl_FragCoord.xy);
  // Light also bounces from grain to grain. Each bounce is dimmer, but gets deeper and
  // spreads wider. The shortcut is from "Oz: The Great and Volumetric" by Magnus Wrenninge,
  // Chris Kulla and Viktor Lundqvist (2013).
  vec4 bounces = vec4(1., .42, .1764, .074088), toEye;
  for (int k = 0; k < 4; k++) toEye[k] = .25 * pow(.62, float(k)) * min(5.5, mix(scatters(c, .74 * bounces[k]), scatters(c, -.2 * bounces[k]), .24));
  // Two copies of the noise ride the wind. Each fades out before it starts over.
  vec2 part = 1. - abs(turns * 2. - 1.);
  // Light that has bounced around in snow comes out whiter than it went in.
  vec3 light = vec3(0.), sky = skylightOn(vec3(0., .8, 0.)), sunshine = mix(sunColor, vec3(dot(sunColor, vec3(.33))), .30); float clear = 1.;
  t += full * offset;
  for (int i = 0; i < 200 && t < end && clear > .015; i++) {
    vec3 p = eye + ray * t, q = toCells(p);
    vec4 cell = blendAt(lit, q);
    // Nothing ends in a straight line where the box ends.
    vec3 inside = min(q, cells - q) * cellSize;
    cell.r *= on(powderLayer, p.xz) * smoothstep(0., .55, min(inside.x, inside.z));
    float stride = cell.r > .004 ? full : full * 2.;
    if (cell.r > .004) {
      vec3 a = p + .43 + blendAt(stretchA, q).xyz, b = p + blendAt(stretchB, q).xyz;
      float shape = .40 + (dot(part, vec2(bumps(a), bumps(b))) - .40) / length(part);
      // Carve the smooth cloud with noise. The middle survives, and the thin edges tear, the way
      // Andrew Schneider carves the clouds in Horizon Zero Dawn.
      float left = clamp(.5 + (shape - .40) * 3.3, .04, 1.), dense = clamp((cell.r - (1. - left) * .80) / left, 0., 4.) * smoothstep(.0, .10, cell.r);
      if (dense > .002) {
        // Folds right beside this point are too small for the cells. One quick look toward the
        // sun finds them.
        vec3 ahead = sun * .07;
        float folds = max(0., bumps((part.x > part.y ? a : b) + ahead) - .30) * min(1., cell.r) * 2.4;
        float here = dot(toEye, exp(bounces * (log(max(1e-4, cell.g)) - folds * ${THICK} * .22)));
        float kept = exp(-dense * ${THICK} * stride);
        light += clear * (1. - kept) * (sunshine * here * cell.a + sky * mix(1.10, 1.75, cell.b));
        clear *= kept;
      }
    }
    t += stride;
  }
  cloud = vec4(light, clear);
}`;

// The cloud may be drawn at half the size, and every pixel starts its walk a little further
// along than the next. Averaging sixteen spots hides both. Spots count for less the more
// their background differs in distance, so the cloud stays sharp around whatever is in it.
const layShader = `
in vec2 at; out vec4 result;
uniform sampler2D cloud, surface;
${depthReads}
void main() {
  vec2 size = vec2(textureSize(cloud, 0));
  float far = farAt(at);
  vec2 q = at * size - .5, f = fract(q); ivec2 cell = ivec2(floor(q));
  vec4 sum = vec4(0.); float all = 0.;
  for (int i = 0; i < 16; i++) {
    ivec2 step = ivec2(i & 3, i >> 2) - 1, c = clamp(cell + step, ivec2(0), ivec2(size) - 1);
    vec2 w = max(vec2(0.), 1. - abs(vec2(step) - f) * .5);
    float share = w.x * w.y / (.02 + abs(log(texelFetch(surface, c, 0).r / far))) + 1e-5;
    sum += texelFetch(cloud, c, 0) * share; all += share;
  }
  result = sum / all;
}`;
