import * as T from 'three';
import {early} from '../lens.mjs';
import {genTarget} from '../pass.mjs';
import {airborne} from '../snow/airborne.mjs';
import {reading} from '../snow/reading.mjs';
import {look} from '../world/look.mjs';
import {shown} from '../world/sky.mjs';
import {seeded} from '../random.mjs';

const still = new T.Camera();

// Snow thrown into the air: bright grains and heavy clumps. Each piece remembers only where,
// when and how fast it started. Its path follows from that. The finest dust goes to the cloud.
export class Powder {
  constructor(renderer, world, cloud, heights, {grains, clumps}) {
    Object.assign(this, {renderer, world, cloud, heights});
    // One big splash throws 47,000 grains. A shorter list throws a share of them, or the last ones
    // would push out the first.
    this.share = Math.min(1, grains / 47000);
    this.group = new T.Group();   // drawn over the finished picture
    this.solid = new T.Group();   // clumps are real things in the scene
    this.random = seeded(3);
    this.lumps = [];
    const shared = {...world.uniforms, fallen: world.fallen};
    const quad = new T.BufferGeometry();
    quad.setAttribute('position', new T.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, -1, 1, 0, 1, 1, 0], 3));
    quad.setIndex([0, 1, 2, 2, 1, 3]);
    // Where each clump comes to rest takes a search. This does it once for a clump, not for every
    // corner it has, and keeps the answer in a small picture with one pixel per clump.
    const wide = 128, tall = Math.ceil(clumps / wide);
    this.rests = genTarget(wide, tall, {type: T.FloatType, format: T.RGFormat, minFilter: T.NearestFilter, magFilter: T.NearestFilter});
    const flat = {glslVersion: T.GLSL3, transparent: true, depthTest: false, depthWrite: false, premultipliedAlpha: true, uniforms: shared};
    this.kinds = {
      grain: this.kind(quad, grains, 4.6, new T.ShaderMaterial({...flat, vertexShader: grainVertex, fragmentShader: grainFragment}), this.group),
      clump: this.kind(lump(this.random), clumps, 240, new T.ShaderMaterial({glslVersion: T.GLSL3, uniforms: {...shared, rests: {value: this.rests.texture}}, defines: {WIDE: wide}, vertexShader: clumpVertex, fragmentShader: clumpFragment}), this.solid),
    };
    const {mesh, start, push} = this.kinds.clump, one = new T.InstancedBufferGeometry();
    mesh.renderOrder = 2.5; // over the ground they lie on
    one.setAttribute('position', new T.Float32BufferAttribute([0, 0, 0], 3));
    one.setAttribute('start', start);
    one.setAttribute('push', push);
    this.landing = new T.Points(one, new T.ShaderMaterial({glslVersion: T.GLSL3, uniforms: shared, defines: {WIDE: wide, TALL: tall}, depthTest: false, depthWrite: false, blending: T.NoBlending, vertexShader: landingVertex, fragmentShader: landingFragment}));
    this.landing.frustumCulled = false;
  }

  // `lasts` is how many seconds a piece can be seen.
  kind(shape, most, lasts, material, group) {
    const geometry = new T.InstancedBufferGeometry().copy(shape);
    const start = new T.InstancedBufferAttribute(new Float32Array(most * 4), 4), push = new T.InstancedBufferAttribute(new Float32Array(most * 4), 4);
    start.setUsage(T.DynamicDrawUsage); push.setUsage(T.DynamicDrawUsage);
    geometry.setAttribute('start', start); // place and time
    geometry.setAttribute('push', push);   // speed and luck
    const mesh = new T.Mesh(geometry, material);
    mesh.frustumCulled = false;
    group.add(mesh);
    return {mesh, start, push, most, lasts, next: 0, fresh: 0, used: 0, last: 0}; // `used` is how much of the list has been written, and `last` when
  }

  // Throw one piece. When the list is full, the oldest one makes room. A clump keeps how much
  // snow had fallen by then, so later snow can bury it.
  throw(name, x, y, z, vx, vy, vz) {
    const kind = this.kinds[name], {start: {array: start}, push: {array: push}} = kind, i = kind.next * 4, keeps = name === 'clump' ? Math.floor(this.world.fallen.value * 1000) : 0;
    start[i] = x; start[i + 1] = y; start[i + 2] = z; start[i + 3] = this.world.clock.value;
    push[i] = vx; push[i + 1] = vy; push[i + 2] = vz; push[i + 3] = keeps + .999 * this.random();
    kind.used = Math.max(kind.used, kind.next + 1);
    kind.last = this.world.clock.value;
    kind.next = (kind.next + 1) % kind.most;
    kind.fresh++;
  }

  // Something lands in the snow. It leaves as a crown: a thin sheet that opens outward and
  // up, torn into tongues, with clumps riding on it and a little dust below.
  splash(at, radius, power, amount = 1) {
    const {random} = this, phase = random() * 6.283;
    const tongue = angle => Math.max(.12, .60 + .26 * Math.sin(angle * 5 + phase) + .20 * Math.sin(angle * 9 + phase * 3.1) + .15 * Math.sin(angle * 17 + phase * 1.7) + .10 * Math.sin(angle * 31 + phase * 5.3));
    const {x: sunX, z: sunZ} = this.world.sun.value, toSun = Math.atan2(sunZ, sunX);
    const ring = (count, name, {speed, gather, rise, spread, room = .12, apart = 0}) => {
      for (let i = 0; i < count; i++) {
        const angle = random() * 6.283;
        // Snow on the shaded side would only hide the bright crown behind it.
        if (random() < apart * (.5 - .5 * Math.cos(angle - toSun))) continue;
        const fast = speed * power * tongue(angle) * random() ** gather, up = rise + spread * (random() + random() - 1);
        const c = Math.cos(angle), s = Math.sin(angle), from = radius * (.82 + room * (random() + random() - 1));
        this.throw(name, at.x + c * from, at.y + .03 * random(), at.z + s * from, c * fast * Math.cos(up), fast * Math.sin(up), s * fast * Math.cos(up));
      }
    };
    ring(Math.round(46000 * amount * this.share), 'grain', {speed: 6.4, gather: .42, rise: 1.17, spread: .16, apart: .55});
    ring(Math.round(22000 * amount * this.share), 'grain', {speed: 3.6, gather: .8, rise: .95, spread: .5, room: .3, apart: .75});
    ring(Math.round(640 * amount), 'clump', {speed: 4.4, gather: .55, rise: 1.12, spread: .3, room: .2});
    // A little dust low down, and lumps that carry more of it up and out. None fly out on the
    // shaded side, where they would hide whatever fell, and none so fast to the side that their dust
    // ends up alone, metres away.
    this.cloud.push(new T.Vector3(at.x, at.y + .02, at.z), radius * 1.4, new T.Vector3(0, 1.2 * power, 0), 3.4 * power, .15 * amount);
    for (let i = 0, count = Math.round(20 + 76 * amount); i < count; i++) {
      const angle = phase + (i + .8 * random()) / count * 6.283, c = Math.cos(angle), s = Math.sin(angle), up = .62 + .62 * random(), fast = Math.min(power * (1.8 + 2.9 * random() ** 1.3), 2.7 / Math.cos(up));
      if (Math.cos(angle - toSun) < -.35 - .5 * random()) continue;
      this.lump(new T.Vector3(at.x + c * radius, at.y + .04, at.z + s * radius), new T.Vector3(c * Math.cos(up) * fast, Math.sin(up) * fast, s * Math.cos(up) * fast), radius * (.12 + .20 * random() ** 1.6));
    }
  }

  // Something ploughs through: snow leaves from its front and sides.
  plough(at, speed, radius, deep, seconds) {
    // A finger moves far less snow than the ball does.
    const {random} = this, fast = Math.hypot(speed.x, speed.z), small = Math.min(1, (radius / .30) ** 2 * 3);
    if (fast < .15 || deep <= .004) return;
    const nx = speed.x / fast, nz = speed.z / fast, much = Math.min(1.6, deep / radius * 1.8) * seconds;
    const spray = (rate, name, lift, side) => {
      let count = rate * much * small * Math.min(2.4, fast);
      count = Math.floor(count) + (random() < count % 1 ? 1 : 0);
      for (let i = 0; i < count; i++) {
        const angle = (random() - .5) * 2.7, c = Math.cos(angle), s = Math.sin(angle), ox = nx * c - nz * s, oz = nz * c + nx * s;
        const out = fast * (.25 + side * random() ** 1.6), up = fast * lift * random() * (.6 + .8 * random()), width = radius * (.72 + .3 * random());
        this.throw(name, at.x + ox * width, at.y + .03 * random(), at.z + oz * width, speed.x * .42 + ox * out, .25 * small + up, speed.z * .42 + oz * out);
      }
    };
    spray(15000 * this.share, 'grain', .72, .62);
    spray(radius > .15 ? 260 : 700, 'clump', .55, .62);
    // Lumps peel off both shoulders and leave a low wall of dust behind.
    if (radius > .15) for (let chance = fast * much * 56; chance > 0; chance--) {
      if (random() > chance) continue;
      const side = random() < .5 ? -1 : 1, angle = side * (.55 + .75 * random()), c = Math.cos(angle), s = Math.sin(angle), ox = nx * c - nz * s, oz = nz * c + nx * s, out = fast * (.18 + .42 * random());
      this.lump(new T.Vector3(at.x + ox * radius, at.y + .03, at.z + oz * radius), new T.Vector3(speed.x * .4 + ox * out, fast * (.14 + .66 * random() ** 1.6), speed.z * .4 + oz * out), radius * (.18 + .24 * random()));
    }
  }

  // Snow slides off a bough.
  fall(tree, one, random) {
    const c = Math.cos(one.turn), s = Math.sin(one.turn), size = one.long * one.load;
    const scatter = (count, name, puff) => {
      for (let i = 0; i < count; i++) {
        const along = one.long * (.25 + .75 * random()), aside = one.long * .7 * (random() - .5) * (1 - along / one.long * .5);
        const x = tree.x + c * along - s * aside, z = tree.z - s * along - c * aside, y = tree.y + one.y - along * Math.sin(one.dip) * .9 + .05;
        this.throw(name, x, y, z, c * (.3 + .7 * random()) + (random() - .5) * puff, -.6 - 1.6 * random(), -s * (.3 + .7 * random()) + (random() - .5) * puff);
      }
    };
    scatter(Math.round(560 * size * this.share), 'grain', 1.1);
    scatter(Math.round(34 * size), 'clump', .5);
    const middle = one.long * .6;
    this.cloud.push(new T.Vector3(tree.x + c * middle, tree.y + one.y - middle * Math.sin(one.dip) * .9, tree.z - s * middle), .16 + one.long * .20, new T.Vector3(c * .5, -1.5, -s * .5), .4, Math.min(1.6, size * 1.1));
  }

  // A boot comes down and scuffs a little snow forward.
  kick(at, heading) {
    const {random} = this;
    for (let i = 0; i < 420; i++) {
      const name = i % 7 ? 'grain' : 'clump', angle = random() * 6.283, out = .10 + .05 * random(), fast = .25 + .75 * random() ** 2;
      const x = Math.cos(angle), z = Math.sin(angle) * 1.6;
      this.throw(name, at.x + x * out, at.y + .01, at.z + z * out, x * fast + heading.x * .35, .35 + 1.0 * random(), z * fast + heading.z * .35);
    }
  }

  // Lumps of snow fly out on their own arcs and fall apart on the way, so each one drags a
  // tail of dust through the air. The tails are what gives thrown powder its shape.
  lump(at, way, size) { if (this.lumps.length < 140) this.lumps.push({at, way, size, left: 1}); }
  drag(dt, air) {
    for (const lump of this.lumps) {
      const {at, way, size} = lump, fast = way.length();
      way.multiplyScalar(Math.exp(-dt * (.5 + .12 * fast)));
      way.y -= 8.6 * dt;
      at.addScaledVector(way, dt);
      lump.left -= dt * (1.0 + 1.2 * this.random());
      if (at.y < this.heights(at.x, at.z) - .02) lump.left = 0;
      if (lump.left > 0 && air) this.cloud.push(at, size * (1.7 - .8 * lump.left), way.clone().multiplyScalar(.62), .35, air * 21 * lump.left ** 1.4 * Math.min(1, .2 + fast * .22));
    }
    this.lumps = this.lumps.filter(({left}) => left > 0);
  }

  // Tell the graphics chip about the new pieces only. Three.js empties this list itself
  // once they are sent, so steps that are never drawn don't get lost.
  step(dt, air) {
    this.drag(dt, air);
    for (const kind of Object.values(this.kinds)) {
      // Once nothing of it is left to see, start over at the front of the list.
      if (this.world.clock.value - kind.last > kind.lasts) kind.used = kind.next = 0;
      if (!kind.fresh) continue;
      for (const list of [kind.start, kind.push]) {
        const count = Math.min(kind.fresh, kind.most), first = (kind.next - count + kind.most) % kind.most;
        list.addUpdateRange(first * 4, Math.min(count, kind.most - first) * 4);
        if (first + count > kind.most) list.addUpdateRange(0, (first + count - kind.most) * 4);
        list.needsUpdate = true;
      }
      kind.fresh = 0;
    }
  }
  // Draw only as much of each list as holds something.
  look() {
    const {renderer, landing, rests, kinds: {clump}} = this;
    for (const {mesh, used} of Object.values(this.kinds)) { mesh.visible = used > 0; mesh.geometry.instanceCount = used; }
    if (!clump.used) return;
    landing.geometry.instanceCount = clump.used;
    renderer.setRenderTarget(rests);
    renderer.render(landing, still);
  }
  clear() {
    for (const kind of Object.values(this.kinds)) kind.used = kind.next = kind.fresh = 0;
    this.lumps = [];
    this.random = seeded(3);
  }
}

// A rough little block of snow.
function lump(random) {
  const shape = new T.IcosahedronGeometry(1, 1), at = shape.attributes.position, bumps = Array.from({length: 13}, () => [new T.Vector3(), 0]);
  bumps.forEach(bump => { const u = random() * 2 - 1, a = random() * 6.283; bump[0].set(Math.sqrt(1 - u * u) * Math.cos(a), u, Math.sqrt(1 - u * u) * Math.sin(a)); bump[1] = .62 + .34 * random(); });
  const p = new T.Vector3();
  for (let i = 0; i < at.count; i++) {
    p.fromBufferAttribute(at, i).normalize();
    // Cut flat faces off a ball, so it looks broken rather than round.
    let reach = 1;
    for (const [way, deep] of bumps) { const d = p.dot(way); if (d > .1) reach = Math.min(reach, deep / d); }
    p.multiplyScalar(reach);
    at.setXYZ(i, p.x, p.y, p.z);
  }
  shape.computeVertexNormals();
  return shape;
}

const flight = `
in vec4 start, push;
uniform float shutter, fallen;
float powder;
// Air slows light snow almost at once. After that it sinks and goes with the wind.
vec3 flown(float age, float heavy, float fall, float sail) {
  float slowed = heavy * (1. - exp(-age / heavy));
  vec3 p = start.xyz + push.xyz * slowed;
  p.y -= fall * (age - slowed);
  p += windWay * gust * sail * (age - slowed);
  return p;
}`;

const grainVertex = `
${airborne}
${flight}
${early}
out vec4 color; out vec2 at;
void main() {
  gl_Position = vec4(2., 2., 2., 1.);
  powder = on(powderLayer, start.xz);
  float age = clock - start.w, luck = fract(push.w), life = 1.1 + 3.4 * luck * luck;
  if (age <= 0. || age > life || powder <= 0.) return;
  float heavy = .20 + .42 * pow(fract(luck * 7.31), 2.), fall = .30 + 1.7 * heavy, sail = .95 - 1.1 * heavy;
  if (outside(flown(age, heavy, fall, sail), .5)) return;
  float loose = smoothstep(.05, 1.4, age);
  vec3 stray = swirl(start.xyz * 1.3 + push.xyz * .35 + luck * 2., age) * .24 * loose + swirl(start.xyz * 5. + push.xyz * 1.6 + luck * 9., age * 2.) * .05 * loose;
  vec3 now = flown(age, heavy, fall, sail) + stray, before = flown(max(0., age - shutter), heavy, fall, sail) + stray;
  float above = now.y - snowHeight(now.xz, .03);
  if (above < 0.) return;
  float far = distance(cameraPosition, now), size = (.0009 + .0022 * pow(fract(luck * 91.7), 5.));
  vec4 a = projectionMatrix * viewMatrix * vec4(before, 1.), b = projectionMatrix * viewMatrix * vec4(now, 1.);
  if (hidden(b, .03)) return;
  float real = size * pixels / far, disc = max(real, 1.15 * screen.y / 1350.) + discOf(far), streak;
  vec4 seen = smear(a, b, position.xy, disc * .6, streak);
  float cover = min(1., real * real / (disc * disc)) * disc / (disc + streak);
  at = position.xy;
  // One in a few catches the sun on a flat face and flashes.
  float flash = pow(abs(sin(clock * (4. + 9. * luck) + luck * 60.)), 24.) * step(.72, fract(luck * 13.7)) * 9.;
  // The side of the cloud that faces the sun shades the rest of it, until it thins out.
  float behind = dot(normalize(push.xz + 1e-4), normalize(sun.xz)), thin = smoothstep(.1, 1.1, age);
  vec3 light = lightInAir(now, .66, .38);
  light = mix(skylightOn(vec3(0., .6, 0.)) * 1.15, light, mix(mix(.34, 1., smoothstep(-.7, .6, behind)), 1., thin)) * (1. + flash);
  float fade = smoothstep(life, life * .55, age) * smoothstep(0., .02, above) * powder;
  // A grain adds light more than it hides what is behind it, or it would show as a dark speck.
  color = vec4(light * vec3(.95, .97, 1.), .35) * min(1., cover * 2.6) * fade;
  // Many are faint and a few are bright, so they add up to a mist.
  color *= .16 + 1.9 * pow(fract(luck * 57.31), 4.);
  color.rgb *= 1.15;
  gl_Position = seen;
}`;
const grainFragment = `
in vec4 color; in vec2 at; out vec4 result;
void main() { float d = dot(at, at); result = color * smoothstep(1., .35, d); }`;

// When a clump lands, in seconds after the throw, and how high the snow is there. Below zero, it never does.
const landingVertex = `
in vec4 start, push;
uniform float clock;
flat out vec2 rest;
${reading}
void main() {
  gl_PointSize = 1.;
  gl_Position = vec4((vec2(gl_InstanceID % WIDE, gl_InstanceID / WIDE) + .5) / vec2(WIDE, TALL) * 2. - 1., 0., 1.);
  rest = vec2(-1., 0.);
  if (clock - start.w > 240.) return;
  const vec3 pull = vec3(0., -8.6, 0.);
  float t = 0.;
  for (int i = 1; i <= 18; i++) {
    float next = float(i) * .085;
    vec3 p = start.xyz + push.xyz * next * .94 + pull * .5 * next * next;
    if (p.y < snowHeight(p.xz, .01) && (push.y + pull.y * next < 0.)) {
      float low = t, high = next;
      for (int j = 0; j < 5; j++) { float mid = (low + high) * .5; vec3 m = start.xyz + push.xyz * mid * .94 + pull * .5 * mid * mid; if (m.y < snowHeight(m.xz, .01)) high = mid; else low = mid; }
      rest = vec2(high, snowHeight(start.xz + push.xz * high * .94, .01));
      return;
    }
    t = next;
  }
}`;
const landingFragment = 'flat in vec2 rest; out vec4 result; void main() { result = vec4(rest, 0., 1.); }';

const clumpVertex = `
${airborne}
${flight}
uniform sampler2D rests;
out vec3 place, facing; flat out float luck1, wide, flying;
void main() {
  gl_Position = vec4(2., 2., 2., 1.);
  powder = on(powderLayer, start.xz);
  float age = clock - start.w, luck = fract(push.w), buried = fallen - floor(push.w) / 1000.;
  if (age <= 0. || age > 240. || powder <= 0.) return;
  const vec3 pull = vec3(0., -8.6, 0.);
  // Once it has come down, leave it lying there.
  vec2 rest = texelFetch(rests, ivec2(gl_InstanceID % WIDE, gl_InstanceID / WIDE), 0).xy;
  float landed = rest.x;
  float fly = landed > 0. ? min(age, landed) : age;
  if (landed < 0. && age > 1.5) return;
  // What drops off a tree comes down in larger lumps than what the ball throws up.
  float size = (.0018 + .020 * pow(fract(luck * 17.3), 6.)) * (push.y < 0. ? 1.9 : 1.);
  vec3 middle = start.xyz + push.xyz * fly * .94 + pull * .5 * fly * fly;
  // Right in front of the lens a clump would only be a big blob.
  size *= smoothstep(.2, 2., distance(cameraPosition, middle));
  if (landed > 0. && age >= landed) middle.y = rest.y - size * .15 - buried;
  if (buried > size * 2.) return;
  float spin = fly * (6. + 16. * fract(luck * 3.1)) + luck * 40.;
  vec3 axis = normalize(vec3(fract(luck * 5.3), fract(luck * 9.7), fract(luck * 2.9)) - .5 + .01);
  float c = cos(spin), s = sin(spin);
  mat3 turn = mat3(c + axis.x * axis.x * (1. - c), axis.x * axis.y * (1. - c) + axis.z * s, axis.x * axis.z * (1. - c) - axis.y * s,
    axis.x * axis.y * (1. - c) - axis.z * s, c + axis.y * axis.y * (1. - c), axis.y * axis.z * (1. - c) + axis.x * s,
    axis.x * axis.z * (1. - c) + axis.y * s, axis.y * axis.z * (1. - c) - axis.x * s, c + axis.z * axis.z * (1. - c));
  facing = turn * normal;
  place = middle + turn * (position * vec3(1., .8, .9)) * size * powder;
  luck1 = luck; wide = size; flying = landed > 0. ? smoothstep(landed + .1, landed, age) : 1.;
  gl_Position = projectionMatrix * viewMatrix * vec4(place, 1.);
}`;
const clumpFragment = `
${look}
${shown}
in vec3 place, facing; flat in float luck1, wide, flying; out vec4 result;
void main() {
  layersAt(place.xz);
  vec3 up = normalize(facing), view = normalize(cameraPosition - place);
  // Rough all over, like the snow it broke from.
  vec4 a = texture(crystals, (place.xz + place.y) * 3.1 + luck1), b = texture(crystals, (place.zy - place.x) * 2.3 + luck1);
  up = normalize(up + vec3(a.x + b.x, b.y, a.y) * .55 * grain);
  float sunny = pastSnow(place + vec3(0., .008, 0.)) * pastTrees(place, .0009);
  // The sun soaks through something this small, and in the air bright powder lights it from all sides.
  vec3 color = snowOnThings(up, view, .003 + wide * .9, mix(clamp(.5 + .42 * up.y, .25, 1.), 1., flying), sunny, mix(.55, mix(a.z, b.z, .5), grain));
  // Lying down, it gets nearly as much from the bright snow around it, or it would look like dirt.
  color = color * 1.3 + sunColor * mix(.17 * sunny, .05 + .13 * sunny, flying) + skylightOn(vec3(0., 1., 0.)) * .55 * flying;
  result = vec4(shown(color, place), 1.);
}`;

