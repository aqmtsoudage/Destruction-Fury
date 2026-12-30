import * as T from 'three';
import {Pass, genTarget} from '../pass.mjs';
import {noise} from '../noise.mjs';
import {look} from './look.mjs';
import {shown} from './sky.mjs';

// A striped ball. It sinks into the snow, ploughs through it and
// comes out dusted.
export const ballRadius = .30;
const SINKS = .165;   // how deep it lies in fresh powder, in metres
export const ballReach = 6.4; // how far it may roll each way. The sharp map of the snow ends soon after

export class Ball {
  constructor(renderer, world, {heights, tracks, powder}) {
    Object.assign(this, {renderer, world, heights, tracks, powder});
    this.coat = genTarget(512, 256, {wrapS: T.RepeatWrapping});
    this.nextCoat = genTarget(512, 256, {wrapS: T.RepeatWrapping});
    this.coatUniform = {value: this.coat.texture};
    this.mesh = new T.Mesh(new T.SphereGeometry(ballRadius, 160, 112), new T.ShaderMaterial({
      uniforms: {...world.uniforms, paint: {value: paint()}, coat: this.coatUniform}, vertexShader, fragmentShader,
    }));
    this.coating = new Pass(renderer, `
      in vec2 at; out vec4 result;
      uniform sampler2D coat; uniform mat3 turn;
      uniform float touching, falling, shed, smack;
      ${noise}
      void main() {
        float a = at.x * 6.2831853, b = (1. - at.y) * 3.1415927;
        vec3 skin = vec3(-cos(a) * sin(b), cos(b), sin(a) * sin(b)), way = turn * skin;
        float here = texture(coat, at).r;
        // Powder clings in patches wherever the ball is in the snow.
        float patchy = .5 + .45 * (wave(skin.xz * 5. + skin.y * 3.) + wave(skin.yx * 4. + 9.)) + .3 * wave(skin.zy * 14. + skin.x * 9.);
        float inside = smoothstep(-.42, -.72, way.y);
        here += touching * inside * max(0., patchy - .25) * max(0., .42 - here) * .5;
        here += falling * smoothstep(.25, 1., way.y) * (.75 + .5 * patchy);
        // A hard landing throws snow all over it.
        here += smack * max(0., patchy + .5 * wave(skin.xy * 11. + 3.) - .35) * smoothstep(.95, -.4, way.y);
        here -= shed * (.3 + patchy);
        result = vec4(clamp(here, 0., 2.6));
      }`, {coat: this.coatUniform, turn: {value: new T.Matrix3()}, touching: {value: 0}, falling: {value: 0}, shed: {value: 0}, smack: {value: 0}});
    // A coarse memory of how deep it is already pressed, so a second pass rides lower.
    this.cells = 200;
    this.pressed = new Float32Array(this.cells ** 2);
    this.at = this.mesh.position;
    this.speed = new T.Vector3();
    this.held = null;
    this.hits = null; // called when it runs into a tree
    this.put(0, 0, .5);
  }

  // Set it down in untouched snow, or hold it in the air above.
  put(x, z, above = -SINKS * this.world.switches.is('tracks')) {
    this.at.set(x, this.heights(x, z) + ballRadius + above, z);
    this.speed.set(0, 0, 0);
    this.mesh.rotation.set(.16, .43, -.28, 'ZXY');
    this.wasIn = above < -.05;
    this.last = this.at.clone();
    if (this.wasIn) this.press(this.at, this.at);
  }
  clear() {
    this.pressed.fill(0);
    this.last?.copy(this.at);
    for (const copy of [this.coat, this.nextCoat]) { this.renderer.setRenderTarget(copy); this.renderer.setClearColor(0, 0); this.renderer.clear(); }
    this.renderer.setRenderTarget(null);
  }

  // Fresh snow has filled what it pressed, by this many metres.
  bury(deep) { for (let i = 0; i < this.pressed.length; i++) this.pressed[i] = Math.max(0, this.pressed[i] - deep); }

  cell(x, z) {
    const i = Math.round((x / 14 + .5) * this.cells), j = Math.round((z / 14 + .5) * this.cells);
    return i < 0 || j < 0 || i >= this.cells || j >= this.cells ? -1 : j * this.cells + i;
  }
  press(from, to) {
    this.tracks.press(from, to, ballRadius);
    const deep = this.heights(to.x, to.z) - (to.y - ballRadius), k = this.cell(to.x, to.z);
    if (k >= 0) for (const n of [0, 1, -1, this.cells, -this.cells]) if (k + n >= 0 && k + n < this.pressed.length) this.pressed[k + n] = Math.max(this.pressed[k + n], deep - .01);
  }

  step(dt) {
    const {at, speed, heights} = this, before = at.clone();
    if (this.held) {
      speed.copy(this.held).sub(at).multiplyScalar(11).clampLength(0, 8);
    } else {
      speed.y -= 9.8 * dt;
      const snow = heights(at.x, at.z), deep = snow - (at.y - ballRadius), k = this.cell(at.x, at.z);
      if (deep > 0) {
        // The deeper it is, the harder the snow pushes back. It never bounces.
        const give = this.world.switches.is('tracks'), rest = Math.max(.012, Math.max(SINKS, k < 0 ? 0 : this.pressed[k]) * give);
        speed.y += Math.min(60, 9.8 * (deep / rest) ** 2) * dt;
        speed.y *= Math.exp(-dt * 16 * Math.min(1, deep / rest));
        const flat = Math.hypot(speed.x, speed.z), fresh = k < 0 ? 1 : 1 - .6 * Math.min(1, this.pressed[k] / SINKS);
        const slow = Math.min(flat, (flat * (.28 + 1.5 * deep / ballRadius * fresh) + .30) * dt);
        if (flat > 1e-5) { speed.x -= speed.x / flat * slow; speed.z -= speed.z / flat * slow; }
        // Steep enough, it rolls downhill.
        const gap = .12, tipX = (heights(at.x + gap, at.z) - heights(at.x - gap, at.z)) / (2 * gap), tipZ = (heights(at.x, at.z + gap) - heights(at.x, at.z - gap)) / (2 * gap), tip = Math.hypot(tipX, tipZ);
        if (tip > .16) { speed.x -= 9.8 * tipX * .55 * (1 - .16 / tip) * dt; speed.z -= 9.8 * tipZ * .55 * (1 - .16 / tip) * dt; }
      }
    }
    at.addScaledVector(speed, dt);
    const low = heights(at.x, at.z) + ballRadius - .012 - .25 * this.world.switches.is('tracks');
    if (at.y < low) { at.y = low; speed.y = Math.max(0, speed.y); }
    for (const way of ['x', 'z']) if (Math.abs(at[way]) > ballReach) { at[way] = Math.sign(at[way]) * ballReach; speed[way] *= -.2; }
    if (this.held) speed.copy(at).sub(before).divideScalar(dt);
    this.hits?.(this);

    const deep = heights(at.x, at.z) - (at.y - ballRadius), isIn = deep > .015;
    if (isIn) {
      if (!this.wasIn) this.landed = Math.min(1, Math.max(0, -speed.y - 1) * .05) * this.world.switches.is('tracks');
      if (!this.wasIn && speed.y < -1.2) this.powder.splash(new T.Vector3(at.x, heights(at.x, at.z), at.z), ballRadius * .95, Math.min(1.1, .34 + -speed.y * .13), Math.min(1, .2 + -speed.y * .15));
      if (at.distanceTo(this.last) > .004) { this.press(this.wasIn ? this.last : at, at); this.powder.plough(new T.Vector3(at.x, heights(at.x, at.z), at.z), speed, ballRadius, deep, dt); this.last.copy(at); }
    } else this.last.copy(at);
    this.wasIn = isIn;

    // Turn as far as it rolled.
    const axis = new T.Vector3(at.z - before.z, 0, before.x - at.x), far = axis.length();
    if (far > 1e-6) this.mesh.quaternion.premultiply(new T.Quaternion().setFromAxisAngle(axis.divideScalar(far), far / ballRadius * (this.held ? .4 : 1)));
    this.dust(dt, isIn ? Math.min(1, deep / SINKS) * Math.min(1, .15 + speed.length()) : 0, speed.length());
  }

  dust(dt, touching, fast) {
    const {uniforms} = this.coating, {switches, snowfall} = this.world;
    this.mesh.updateMatrixWorld();
    uniforms.turn.value.setFromMatrix4(this.mesh.matrixWorld);
    uniforms.touching.value = touching * dt * 60 * .12 * switches.is('tracks');
    uniforms.falling.value = (fast < .3 ? dt * .020 : 0) * snowfall.value * switches.is('flakes') * switches.is('cover') * this.world.hurry.value;
    uniforms.smack.value = this.landed ?? 0;
    this.landed = 0;
    uniforms.shed.value = dt * (.012 + Math.max(0, fast - 1.5) * .12);
    this.coating.draw(this.nextCoat);
    [this.coat, this.nextCoat] = [this.nextCoat, this.coat];
    this.coatUniform.value = this.coat.texture;
  }
}

const vertexShader = `
varying vec3 place, facing; varying vec2 strip;
uniform sampler2D coat;
void main() {
  float snow = texture2D(coat, uv).r;
  vec4 p = modelMatrix * vec4(position + normal * .020 * snow, 1.);
  place = p.xyz; facing = mat3(modelMatrix) * normal; strip = uv;
  gl_Position = projectionMatrix * viewMatrix * p;
}`;
const fragmentShader = `
varying vec3 place, facing; varying vec2 strip;
uniform sampler2D paint, coat;
${look}
${shown}
// How bright the snow is at one spot, with the ball's own shade on it.
vec3 snowAt(vec2 p, float soft) {
  vec4 glow = blendMaps(nearGlow, farGlow, p);
  return (glow.rgb * sunColor * pastBall(vec3(p.x, snowHeight(p, .05), p.y), soft) + skylightOn(vec3(0., 1., 0.)) * glow.a) * SNOW;
}
// What the ball mirrors when it looks down at the snow.
vec3 snowAround(vec3 from, vec3 way) {
  return snowAt(from.xz + way.xz * min(2.5, (from.y - snowHeight(from.xz, .03) + .02) / max(.06, -way.y)), 0.);
}
// The light that comes up off the snow. Six spots stand in for everything nearby.
vec3 snowBelow(vec3 from, vec3 up) {
  vec3 sum = vec3(0.);
  for (int i = 0; i < 6; i++) { float a = float(i) * 1.0472; sum += snowAt(from.xz + up.xz * .34 + .24 * vec2(cos(a), sin(a)), .22); }
  return sum / 6.;
}
void main() {
  layersAt(place.xz);
  vec3 up = normalize(facing), view = normalize(cameraPosition - place), back = reflect(-view, up);
  float sunny = pastSnow(place) * pastTrees(place + up * .02, .0009);
  float above = place.y - snowHeight(place.xz, .02), open = clamp(.16 + above / .20, .12, 1.);
  vec3 color = texture2D(paint, strip).rgb;
  vec3 below = snowBelow(place, up);
  color *= sunColor * max(0., dot(up, sun)) * sunny + mix(below * .62, skylightOn(up) * .66 + below * .08, smoothstep(-.6, .5, up.y)) * open;
  // Schlick's approximation: glossy paint mirrors more at a slant.
  float edge = .04 + .96 * pow(max(0., 1. - dot(up, view)), 5.);
  vec3 mirrored = back.y > 0. ? skyAt(back) : snowAround(place, back);
  mirrored = mix(snowAround(place, vec3(back.x, -.12, back.z)), mirrored, smoothstep(.0, .06, abs(back.y)));
  color = mix(color, mirrored, min(1., edge * 1.15) * open);
  float shine = max(0., dot(back, sun));
  color += sunColor * sunny * (pow(shine, 900.) * 9. + pow(shine, 90.) * .22) * (edge + .25);

  // Snow that clings to it. Thin dust lets the paint show through.
  vec2 cell = 1. / vec2(512., 256.);
  vec4 crust = crustOn(place * .6, up);
  float snow = texture2D(coat, strip).r, fluff = crust.w * .75 + .12;
  float covered = smoothstep(.10, .34, snow + (fluff - .45) * .34);
  if (covered > 0.) {
    vec2 slope = vec2(texture2D(coat, strip + vec2(cell.x, 0.)).r - texture2D(coat, strip - vec2(cell.x, 0.)).r, texture2D(coat, strip + vec2(0., cell.y)).r - texture2D(coat, strip - vec2(0., cell.y)).r);
    vec3 round1 = normalize(cross(vec3(0., 1., 0.), up) + 1e-4), over = cross(up, round1);
    vec3 fine = normalize(up - (round1 * slope.x + over * slope.y) * .55 - crust.xyz);
    color = mix(color, snowOnThings(fine, view, .014 + snow * .03, open, sunny, crust.w), covered);
  }
  gl_FragColor = vec4(shown(color, place), 1.);
}`;

function paint() {
  const canvas = document.createElement('canvas');
  canvas.width = 2048; canvas.height = 1024;
  const g = canvas.getContext('2d');
  g.fillStyle = '#f34b10'; g.fillRect(0, 0, 2048, 1024);
  for (let i = 0; i < 8; i++) {
    g.fillStyle = 'rgba(87,24,4,.41)'; g.fillRect(256 * i, 0, 2, 1024);
    g.fillStyle = 'rgba(255,233,169,.3)'; g.fillRect(256 * i + 2, 0, 2, 1024);
  }
  g.fillStyle = '#fff1d0'; g.fillRect(0, 389, 2048, 145);
  g.fillStyle = '#12434a'; for (const y of [400, 518]) g.fillRect(0, y, 2048, 5);
  g.fillStyle = '#edc273'; g.fillRect(0, 0, 2048, 19);
  g.fillStyle = '#302c23'; g.fillRect(0, 0, 2048, 8);
  const map = new T.CanvasTexture(canvas);
  map.colorSpace = T.SRGBColorSpace;
  map.anisotropy = 8;
  return map;
}
