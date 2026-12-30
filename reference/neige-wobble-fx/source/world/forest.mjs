import * as T from 'three';
import {genTarget} from '../pass.mjs';
import {noise} from '../noise.mjs';
import {seeded} from '../random.mjs';
import {farLand} from './mountains.mjs';
import {open} from './land.mjs';
import {look} from './look.mjs';

// Thousands of spruces far away. Each is a flat card that turns toward the lens and shows a
// photograph of one of the trees close by. The photograph keeps which way every bit of the
// tree faces and what it is made of, so the sun still lights each card like a real tree.
const SHOTS = 8;

export class Forest {
  constructor(renderer, world, spruces, {count, tall}) {
    this.photos = genTarget(tall / 2 * SHOTS, tall * 2, {
      count: 2, type: T.UnsignedByteType, depthBuffer: true, generateMipmaps: true, minFilter: T.LinearMipmapLinearFilter, anisotropy: 4,
    });
    // Each photograph is taken from another side.
    const sides = Array.from({length: SHOTS}, (_, i) => new T.Vector2(Math.sin(i * 1.9), Math.cos(i * 1.9)));
    const card = new T.InstancedBufferGeometry();
    card.setAttribute('position', new T.Float32BufferAttribute([-.5, 0, 0, .5, 0, 0, -.5, 1, 0, .5, 1, 0], 3));
    card.setIndex([0, 1, 2, 2, 1, 3]);
    const places = plant(count);
    card.setAttribute('home', new T.InstancedBufferAttribute(new Float32Array(places.flatMap(({x, z, height, luck}) => [x, z, height, luck])), 4));
    card.instanceCount = places.length;
    const uniforms = {...world.uniforms, photoFacing: {value: this.photos.textures[0]}, photoStuff: {value: this.photos.textures[1]}, takenFrom: {value: sides}};
    const material = (use, options) => new T.ShaderMaterial({glslVersion: T.GLSL3, defines: {[use]: 1}, uniforms, side: T.DoubleSide, vertexShader: vertexShader(world.land), fragmentShader, ...options});
    this.group = new T.Group();
    this.mesh = new T.Mesh(card, material('COLOR', {alphaToCoverage: true}));
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 3;
    this.group.add(this.mesh);
    this.casters = [[this.mesh, material('SHADOW')]];
    this.build = () => this.photograph(renderer, world, spruces, tall, sides);
  }

  // One row without snow and one with it.
  photograph(renderer, world, spruces, tall, sides) {
    const {photos} = this, camera = new T.OrthographicCamera(-1, 1, 1, 0, .1, 60), {value: snowy} = world.uniforms.coverLayer, was = snowy.clone();
    const before = renderer.getClearColor(new T.Color()), alpha = renderer.getClearAlpha();
    renderer.setClearColor(0, 0);
    renderer.setRenderTarget(photos);
    renderer.clear();
    renderer.autoClear = false;
    photos.scissorTest = true;
    for (const row of [0, 1]) for (let i = 0; i < SHOTS; i++) {
      const tree = spruces.trees[i % spruces.trees.length], half = tree.height * .25;
      snowy.set(row, row);
      Object.assign(camera, {left: -half, right: half, top: tree.height * 1.02, bottom: -tree.height * .02});
      camera.updateProjectionMatrix();
      camera.position.set(tree.x + sides[i].x * 25, tree.y + tree.height * .05, tree.z + sides[i].y * 25);
      camera.lookAt(tree.x, tree.y + tree.height * .05, tree.z);
      camera.updateMatrixWorld();
      photos.viewport.set(i * tall / 2, row * tall, tall / 2, tall);
      photos.scissor.copy(photos.viewport);
      spruces.photograph(renderer, i % spruces.trees.length, camera, photos);
    }
    snowy.copy(was);
    photos.scissorTest = false;
    photos.viewport.set(0, 0, photos.width, photos.height);
    renderer.autoClear = true;
    renderer.setClearColor(before, alpha);
    renderer.setRenderTarget(null);
  }
}

// Where they stand: thick on both sides of the clearing and down the slopes, with gaps where
// the sun comes in and where the peak shows.
function plant(count) {
  const random = seeded(5), list = [];
  for (let tries = 0; tries < count * 30 && list.length < count; tries++) {
    const angle = random() * 6.283, far = 14 + 900 * random() ** 1.9, x = Math.sin(angle) * far, z = -Math.cos(angle) * far;
    const patchy = Math.sin(x * .021 + 1.3) * Math.sin(z * .017 + .4) + .6 * Math.sin(x * .05 + z * .043) * Math.sin(z * .061 - x * .02);
    if (patchy + .55 * random() < (far < 70 ? .02 : .06)) continue;
    // How far to the side a tree's evening shadow passes the ball, for trees between it and the sun.
    const toSun = x * open[0] + z * open[1], aside = z * open[0] - x * open[1];
    if (toSun > 0 && toSun < 60 && aside > -4.6 && aside < 3.4) continue;
    if (toSun > 0 && far < 34 && random() < .55) continue;
    // Straight ahead and a bit to the right there's a wide gap.
    const ahead = Math.atan2(x, 4.6 - z);
    if (far < 110 && ahead > -.13 && ahead < .42 - far * .0012) continue;
    if (z > -3 && Math.abs(x) < 13 && far < 22) continue;
    if (list.length < 400 && list.some(tree => Math.hypot(tree.x - x, tree.z - z) < 1.9)) continue;
    list.push({x, z, height: random() < .3 ? 1.6 + 2.6 * random() : 4.2 + 8 * random() ** 1.3, luck: random()});
  }
  // Near ones first, because they hide the ones behind them.
  return list.sort((a, b) => Math.hypot(a.x, a.z) - Math.hypot(b.x, b.z));
}

const vertexShader = land => `
in vec4 home; // place on the ground, height, luck
out vec2 at; out vec3 place; flat out vec2 across, taken; flat out float shot, luck1;
uniform vec3 sun; uniform vec2 takenFrom[${SHOTS}];
${noise}
${land}
${farLand}
void main() {
  float steep = 0.;
  vec3 foot = vec3(home.x, farHeight(home.xy), home.y);
  if (beyond(home.xy) > .2) { vec4 shape = textureLod(mountainShape, mountainPlace(home.xy), 1.); steep = length(shape.yz); }
  #ifdef SHADOW
    vec2 to = normalize(sun.xz);
  #else
    vec2 to = normalize(cameraPosition.xz - foot.xz);
  #endif
  across = vec2(to.y, -to.x);
  shot = floor(home.w * 15.999);
  luck1 = fract(home.w * 15.999);
  taken = takenFrom[int(shot) % ${SHOTS}];
  float side = shot >= ${SHOTS}. ? -1. : 1.;
  at = vec2(position.x * side + .5, position.y);
  // Leave out trees on cliffs.
  float size = steep > .85 ? 0. : home.z, broad = .42 + .17 * fract(luck1 * 7.3);
  // No two lean the same way.
  vec2 lean = (vec2(fract(luck1 * 31.7), fract(luck1 * 17.3)) - .5) * position.y * position.y * size * .13;
  place = foot + vec3(across.x * position.x * size * broad + lean.x, position.y * size * 1.04 - size * .05, across.y * position.x * size * broad + lean.y);
  shot = mod(shot, ${SHOTS}.) * side - (side < 0. ? 1. : 0.);
  gl_Position = projectionMatrix * viewMatrix * vec4(place, 1.);
}`;

const fragmentShader = `
in vec2 at; in vec3 place; flat in vec2 across, taken; flat in float shot, luck1;
out vec4 result;
uniform sampler2D photoFacing, photoStuff, wideSunDepth; uniform mat4 wideSunView;
${look}
// How much sun gets past the other trees. A tree's own card stands just behind this point.
float pastForest(vec3 p) {
  vec3 q = (wideSunView * vec4(p + sun * 1.6, 1.)).xyz * .5 + .5;
  if (any(greaterThan(abs(q - .5), vec3(.5)))) return 1.;
  float open = 0.;
  for (int i = 0; i < 8; i++) {
    float a = float(i) * 2.39996, r = sqrt((float(i) + .5) / 8.) * .0035;
    open += step(q.z, textureLod(wideSunDepth, q.xy + vec2(cos(a), sin(a) * 2.3) * r, 0.).r);
  }
  return open / 8.;
}
void main() {
  layersAt(place.xz);
  float turned = shot < 0. ? -1. : 1., which = shot < 0. ? -shot - 1. : shot;
  vec2 spot = vec2((which + clamp(at.x, .004, .996)) / ${SHOTS}., clamp(at.y, .002, .998) * .5);
  vec4 bare = texture(photoFacing, spot), white = texture(photoFacing, spot + vec2(0., .5)), facing = mix(bare, white, cover);
  if (facing.a < .1) discard;
  #ifdef SHADOW
    if (facing.a < .4) discard;
    result = vec4(1.);
  #else
    vec4 stuff = mix(texture(photoStuff, spot), texture(photoStuff, spot + vec2(0., .5)), cover) / facing.a;
    vec3 seen = facing.rgb / facing.a * 2. - 1.;
    // Turn what the camera saw then into how the card stands now.
    vec2 right = vec2(taken.y, -taken.x);
    float aside = dot(seen.xz, right) * turned, toward = dot(seen.xz, taken);
    vec3 up = normalize(vec3(across.x * aside - across.y * toward, seen.y, across.y * aside + across.x * toward));
    // The side away from the sun lies in the tree's own shade.
    vec3 round1 = normalize(vec3(across.x * (at.x - .5) * 4. * turned - across.y * .6, .3, across.y * (at.x - .5) * 4. * turned + across.x * .6));
    float sunny = smoothstep(-.35, .55, dot(round1, sun)) * smoothstep(.10, .60, stuff.a) * pastForest(place), onward = pow(max(0., dot(normalize(place - cameraPosition), sun)), 4.);
    // The sun shines through thin sprays of needles, and hardly at all through a load of snow.
    float through = .05 * onward * smoothstep(.5, .1, stuff.a) * (1. - .85 * smoothstep(.25, .6, stuff.g));
    vec3 color = stuff.rgb * (sunColor * (max(0., dot(up, sun)) * sunny + through) + (skylightOn(up) + bounceOn(up)) * (.12 + .66 * stuff.a));
    result = vec4(throughAir(color * (.85 + .3 * luck1), cameraPosition, place), min(1., facing.a * 1.3));
  #endif
}`;
