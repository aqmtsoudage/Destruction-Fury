import * as T from 'three';
import {look} from './look.mjs';
import {layerReads} from '../switches.mjs';
import {genBough, needleTexture} from './bough.mjs';
import {seeded} from '../random.mjs';

// The spruces close by. Each is a trunk with a few hundred copies of six boughs. Every bough
// carries its own load of snow, which can slide off and let the bough spring up.

// Where boughs grow: in rings around the trunk, long ones low down and short ones near the
// top, each a bit off. Loaded boughs hang steeply.
function placeBoughs(random, {height, reach}, full) {
  const list = [], lean = random() * 6.283, thin = random() * 6.283, droop = random() * .16;
  for (let y = .02 * height; y < height;) {
    const t = y / height, gap = (.44 - .27 * t) / full * (.6 + .8 * random()), around = Math.max(3, Math.round((7.4 - 3.6 * t) * full + 1.6 * (random() - .5))), start = random() * 6.283;
    for (let k = 0; k < around; k++) {
      if (random() < .12) continue; // a gap where a bough broke off
      const turn = start + (k + .8 * (random() - .5)) / around * 6.283;
      // Old trees are lopsided: fuller on one side, with gaps that wind around the trunk.
      const fuller = 1 + .20 * Math.cos(turn - lean) - .38 * Math.max(0, Math.cos(turn - thin + t * 9)) ** 4;
      const long = (reach * (1 - t) ** .86 + .03 + .13 * Math.min(1, (1 - t) * 9)) * (.45 + .80 * random()) * fuller;
      const dip = .24 + droop + .42 * (1 - t) - .9 * Math.max(0, t * 10 - 9) + (random() - .5) * .34;
      const from = y + (random() - .5) * gap * .7, load = random() < .20 ? .10 + .25 * random() : .55 + .75 * random();
      // A bough that hangs down into the snow on the ground holds none of its own.
      const buried = y - (Math.sin(dip) + .3) * long < .05 * height - .25;
      list.push({y: from, turn, long, dip, load: buried ? .001 : load});
    }
    y += gap;
  }
  return list;
}

const motion = `
in uint bough; // its row in the table of all boughs
uniform sampler2D boughs;
uniform float clock, gust;
vec4 grow; // height on the trunk, turn, length, how far it dips
vec4 base; // foot of the tree, size of the load
float dropped; // when its snow slid off, in seconds. Below zero, when it began to pile up again
void pick() {
  grow = texelFetch(boughs, ivec2(0, bough), 0); base = texelFetch(boughs, ivec2(1, bough), 0); dropped = texelFetch(boughs, ivec2(2, bough), 0).r;
}
${layerReads}
out vec3 place, facing;
out float heavy, piled;
// Once the ring has reached a tree, its snow piles up over about half a second, from the top down.
float pileUp() {
  if (coverLayer.x == coverLayer.y) return coverLayer.y;
  float late = fract(grow.y * 7.3) + 1.2 * (1. - min(1., grow.x / 10.));
  return mix(coverLayer.x, coverLayer.y, smoothstep(late, late + 2.2, log(sweep.z / max(.3, distance(base.xz, sweep.xy)))));
}
// Without its load the bough swings up and bounces.
vec3 bend(vec3 p, out float loaded) {
  float cover = piled = pileUp();
  float since = clock - dropped, gone = dropped > 0. ? clamp(since * 5., 0., 1.) : 0.;
  if (dropped < 0.) gone = 1. - smoothstep(0., 5., clock + dropped);
  loaded = cover * (1. - gone * .93);
  float lift = dropped > 0. && since > 0. ? 1. - exp(-since * 2.6) * cos(since * 10.) : 0.;
  float dip = grow.w - (1. - cover) * .24 - lift * .30 * smoothstep(0., .4, since * 3.);
  // Boughs rock in the wind, the bare ones most.
  dip += .007 * sin(clock * 1.7 + grow.y * 3. + base.x) * (1. + min(gust, 4.)) * (1.4 - loaded);
  float c = cos(dip), s = sin(dip);
  return vec3(p.x * c + p.y * s, p.y * c - p.x * s, p.z);
}
vec3 stand(vec3 p) {
  float c = cos(grow.y), s = sin(grow.y);
  return vec3(p.x * c + p.z * s, p.y, p.z * c - p.x * s);
}`;

// A picture of a tree keeps what it is made of and which way it faces, so the forest far
// away can be lit like the trees close by.
const pictured = `
layout(location = 0) out vec4 result;
#ifdef PICTURE
layout(location = 1) out vec4 surface;
#endif`;

const KINDS = 6; // how many different boughs there are
const COARSE = 15; // from this many metres away, the snow on a tree needs only a quarter of its triangles

export class Spruces {
  // `fine` is how many cells wide the snow on a bough is, `full` how many boughs there are,
  // where 1 is plenty.
  constructor(world, trees, ground, {fine, full}) {
    const random = seeded(11);
    Object.assign(this, {trees, group: new T.Group(), casters: [], falling: [], random: seeded(21)});
    this.uniforms = {...world.uniforms, needles: {value: needleTexture(random)}, boughs: {value: null}};
    const kinds = Array.from({length: KINDS}, () => genBough(random, fine)), all = [];
    this.looks = [[this.snowMaterial(), this.snowMaterial('SHADOW'), this.snowMaterial('PICTURE')], [this.needleMaterial(), this.needleMaterial('SHADOW'), this.needleMaterial('PICTURE')]];
    trees.forEach((tree, index) => {
      // Snow has buried the lowest boughs.
      tree.y = ground(tree.x, tree.z) - tree.height * .05;
      tree.boughs = placeBoughs(random, tree, full);
      // A young tree is as thick as an old one, with less room for it.
      if (tree.height < 5) tree.boughs.push(...placeBoughs(seeded(5), tree, full));
      for (const one of tree.boughs) {
        const {y, turn, long, dip} = one, along = .6 * long * Math.cos(dip);
        one.kind = Math.floor(random() * KINDS);
        one.row = all.push(one) - 1;
        // A ball around all of it, with room to swing.
        const {reach, tall} = kinds[one.kind];
        one.room = new T.Sphere(new T.Vector3(tree.x + Math.cos(turn) * along, tree.y + y - .6 * long * Math.sin(dip), tree.z - Math.sin(turn) * along), (reach + .35) * long + .45 * tall + .1);
      }
      // The ones on the clearing's side come first, because they hide the ones behind the trunk.
      tree.inOrder = [...tree.boughs].sort((a, b) => a.room.center.length() - b.room.center.length());
      const trunk = new T.Mesh(new T.CylinderGeometry(.04, 1, 1, 9, 6).translate(0, .5, 0), this.barkMaterial());
      trunk.position.set(tree.x, tree.y - .3, tree.z);
      trunk.scale.set(tree.height * .010 + .02, tree.height * .97 + .3, tree.height * .010 + .02);
      trunk.userData = {tree: index, part: 2};
      tree.trunk = trunk;
      this.group.add(trunk);
      this.casters.push([trunk, new T.ShaderMaterial({vertexShader: 'void main() { gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'void main() { gl_FragColor = vec4(1.); }'})]);
    });
    // Everything about every bough, one row each. The shaders look it up, so drawing some of the
    // boughs takes only a list of their rows.
    this.table = new T.DataTexture(new Float32Array(all.length * 12), 3, all.length, T.RGBAFormat, T.FloatType);
    for (const tree of trees) for (const {row, y, turn, long, dip, load} of tree.boughs) this.table.image.data.set([y, turn, long, dip, tree.x, tree.y, tree.z, load], row * 12);
    this.table.needsUpdate = true;
    this.uniforms.boughs.value = this.table;
    // For each kind of bough: its snow, the same with fewer triangles, and its needles.
    this.kinds = kinds.map(({snow, coarse, needles}, kind) => [[snow, 0, 1], [coarse, 0, 1.1], [needles, 1, 1.2]].map(([shape, part, order]) => {
      const geometry = new T.InstancedBufferGeometry(), most = all.filter(one => one.kind === kind).length;
      geometry.index = shape.index;
      for (const [name, attribute] of Object.entries(shape.attributes)) geometry.setAttribute(name, attribute);
      geometry.setAttribute('bough', new T.InstancedBufferAttribute(new Uint32Array(most), 1).setUsage(T.DynamicDrawUsage));
      const mesh = new T.Mesh(geometry, this.looks[part][0]);
      mesh.frustumCulled = false;
      mesh.renderOrder = order; // snow before needles, so whatever it hides costs nothing
      mesh.userData = {part};
      this.group.add(mesh);
      this.casters.push([mesh, this.looks[part][1]]);
      return mesh;
    }));
    this.barkPicture = this.barkMaterial('PICTURE');
    this.showAll();
  }

  // List the boughs to draw. Trees close to `eye` come first, because they hide the ones behind them.
  list(shows, eye = null) {
    const away = eye ? new Map(this.trees.map(tree => [tree, Math.hypot(tree.x - eye.x, tree.z - eye.z)])) : null, trees = eye ? [...this.trees].sort((a, b) => away.get(a) - away.get(b)) : this.trees;
    for (const mesh of this.kinds.flat()) mesh.geometry.instanceCount = 0;
    for (const tree of trees) for (const one of tree.inOrder) {
      if (!shows(tree, one)) continue;
      const [snow, coarse, needles] = this.kinds[one.kind];
      for (const {geometry} of [eye && away.get(tree) > COARSE ? coarse : snow, needles]) geometry.attributes.bough.array[geometry.instanceCount++] = one.row;
    }
    for (const mesh of this.kinds.flat()) { mesh.visible = mesh.geometry.instanceCount > 0; mesh.geometry.attributes.bough.needsUpdate = true; }
  }
  // Only what the camera may see.
  look(view, eye) {
    this.list((tree, one) => view.intersectsSphere(one.room), eye);
    for (const {trunk} of this.trees) trunk.visible = view.intersectsObject(trunk);
  }
  showAll() {
    this.list(() => true);
    for (const {trunk} of this.trees) trunk.visible = true;
  }

  // Do something with the trees while they show what they're made of.
  inPicture(act) {
    const real = this.group.children.map(child => child.material);
    for (const child of this.group.children) child.material = child.userData.part === 2 ? this.barkPicture : this.looks[child.userData.part][2];
    act(this.group);
    this.group.children.forEach((child, i) => { child.material = real[i]; });
  }
  // Draw one tree from the side into a picture of what it's made of.
  photograph(renderer, index, camera, target) {
    this.list(tree => tree === this.trees[index]);
    this.trees.forEach(({trunk}, i) => { trunk.visible = i === index; });
    renderer.setRenderTarget(target);
    this.inPicture(group => renderer.render(group, camera));
    this.showAll();
  }

  // A knock shakes the snow off in a handful of falls. The top lets go first, and what
  // comes down takes the next boughs along.
  unload(tree) {
    if (tree.unloaded) return;
    const {random} = this;
    tree.unloaded = true;
    const now = this.uniforms.clock.value;
    const falls = Array.from({length: 8}, (_, i) => ({turn: random() * 6.283, up: 1 - (i + random()) / 8, when: .04 + i * .20 + .14 * random()}));
    for (const one of tree.boughs) {
      // Boughs that grow close together let go together.
      const apart = falls.map(({turn, up}) => Math.abs(one.y / tree.height - up) * 2.4 + Math.acos(Math.cos(one.turn - turn)) * .32), first = apart.indexOf(Math.min(...apart));
      this.falling.push({tree, one, when: now + falls[first].when + apart[first] * .22 + .05 * random()});
    }
    this.falling.sort((a, b) => a.when - b.when);
  }
  // Every tree with all its snow, ready to fall the same way again.
  clear() {
    this.random = seeded(21);
    for (const tree of this.trees) this.load(tree);
  }
  // Give a tree its snow back, at once or as if it were falling again.
  load(tree, slowly = false) {
    tree.unloaded = false;
    this.falling = this.falling.filter(drop => drop.tree !== tree);
    for (const one of tree.boughs) this.drop(one, slowly ? -this.uniforms.clock.value : 0);
  }
  // Write down when a bough lost its snow.
  drop({row}, when) { this.table.image.data[row * 12 + 8] = when; this.table.needsUpdate = true; }
  // Pile snow back on whichever trees lost it. Returns whether any did.
  reload() {
    const bare = this.trees.filter(tree => tree.unloaded);
    for (const tree of bare) this.load(tree, true);
    return bare.length > 0;
  }
  // Let go of every bough whose time has come. `fall` gets where its snow comes loose, which
  // way the bough points and how much there is.
  step(fall) {
    const now = this.uniforms.clock.value;
    while (this.falling.length && this.falling[0].when <= now) {
      const {tree, one} = this.falling.shift();
      this.drop(one, now);
      fall(tree, one, this.random);
    }
  }
  get busy() { return this.falling.length > 0; }

  snowMaterial(use = 'COLOR') {
    return new T.ShaderMaterial({
      glslVersion: T.GLSL3, defines: {[use]: 1}, uniforms: this.uniforms, side: T.DoubleSide,
      vertexShader: `in float bare, thick;
        out float depth, along;
        ${motion}
        void main() {
          pick();
          float loaded, unused; vec3 p = position, n = normal;
          // Measure the swing first, because it decides how much snow is left.
          bend(vec3(0.), loaded);
          float swell = loaded * base.w;
          p.y = bare + (position.y - bare) * swell;
          n = normalize(vec3(n.x, n.y / max(.25, swell), n.z));
          p = stand(bend(p * vec3(grow.z, grow.z * .45 + .45, grow.z), unused));
          facing = stand(bend(n, unused));
          depth = abs(thick) * swell * grow.z; heavy = thick; along = position.x;
          place = p + base.xyz + vec3(0., grow.x, 0.);
          gl_Position = projectionMatrix * viewMatrix * vec4(place, 1.);
          if (swell < .02) gl_Position = vec4(2., 2., 2., 1.);
        }`,
      fragmentShader: `in float depth, along, heavy, piled; in vec3 place, facing;
        ${pictured}
        ${look}
        void main() {
        #ifdef SHADOW
          result = vec4(1.);
        #else
          layersAt(place.xz);
          vec3 up = normalize(facing), view = normalize(cameraPosition - place);
          // Where the rim has crumbled away you look into the hollow shape. Show the snow that fills it.
          bool under = heavy < 0. && gl_FrontFacing;
          if (!gl_FrontFacing) up = normalize(view + vec3(0., .7, 0.));
          if (under) up.y = min(up.y, -.1);
          vec4 crust = crustOn(place, up);
          // The rim crumbles away instead of ending in a clean line.
          float crumbs = clodsOn(place * 1.9, up);
          if (depth < .040 * crumbs * grain) discard;
          up = normalize(up - crust.xyz * .5 - (lumpsOn(place, up) * .28 + lumpsOn(place * 3.1, up) * .18) * grain);
          // Boughs above and needles all around hide the sky, most of it near the trunk and along the rim.
          float open = clamp(.45 + .50 * up.y, .20, .95) * mix(.45, 1., smoothstep(-.05, .75, along)) * mix(.60, 1., smoothstep(.0, .05, depth)) * (under ? .5 : 1.);
        #ifdef PICTURE
          result = vec4(up * .5 + .5, 1.);
          surface = vec4(mix(vec3(.86, .90, .95), vec3(.03, .04, .035), under ? smoothstep(.02, .06, depth) : 0.), open);
        #else
          // On the side that faces away, ask if the sun reaches the other side. Then thin snow glows.
          float sunny = gl_FrontFacing ? pastTrees(place + (dot(up, sun) > 0. ? up * .03 : sun * (.05 + depth * 1.3)), .0009) : 0.;
          vec3 color = snowOnThings(up, view, max(.014, depth * 1.3), open, sunny, crust.w, .9);
          // From below you see the needles it rests on.
          if (under) color = mix(color, vec3(.020, .026, .022) * (.6 + crumbs), smoothstep(.02, .06, depth));
          result = vec4(throughAir(color, cameraPosition, place), 1.);
        #endif
        #endif
        }`,
    });
  }

  needleMaterial(use = 'COLOR') {
    return new T.ShaderMaterial({
      // Far away, a pixel holds some needles and some sky. Cover only that share of it.
      glslVersion: T.GLSL3, defines: {[use]: 1}, uniforms: this.uniforms, side: T.DoubleSide, alphaToCoverage: use === 'COLOR',
      vertexShader: `in float shade;
        out vec2 strip; out float lit; flat out float own;
        ${motion}
        void main() {
          pick();
          float loaded;
          vec3 p = stand(bend(position * vec3(grow.z, grow.z * .45 + .45, grow.z), loaded));
          facing = stand(bend(normal, loaded));
          own = fract(grow.y * 7.3) * 64.;
          strip = uv; lit = shade * mix(.35, 1.9, smoothstep(.1, 1., position.x)); heavy = loaded;
          place = p + base.xyz + vec3(0., grow.x, 0.);
          gl_Position = projectionMatrix * viewMatrix * vec4(place, 1.);
        }`,
      fragmentShader: `in vec2 strip; in float lit, heavy, piled; flat in float own; in vec3 place, facing;
        ${pictured}
        uniform sampler2D needles;
        ${look}
        void main() {
          layersAt(place.xz);
          cover = piled;
          vec4 needle = texture(needles, strip);
        #ifdef SHADOW
          if (needle.a < .5) discard;
          result = vec4(1.);
        #else
          if (needle.a < .04) discard;
          needle.rgb /= needle.a;
          vec3 up = normalize(facing), view = normalize(cameraPosition - place);
          if (dot(up, view) < 0.) up = -up;
          // Loose snow dusts the needles wherever it can hold on.
          float dust = cover * (.25 + .75 * heavy) * smoothstep(.20, .72, clodsOn(place * 1.3, up) + .25 * up.y) * .62;
          vec3 stuff = mix(mix(needle.rgb, vec3(dot(needle.rgb, vec3(.33))), .30) * .44, vec3(.78, .82, .88), dust);
        #ifdef PICTURE
          if (needle.a < .4) discard;
          result = vec4(up * .5 + .5, 1.);
          surface = vec4(stuff, lit);
        #else
          // A thin spray lets the sun through, so the rim of a tree lights up against it.
          float sunny = pastTrees(place + sun * .10, .0014), around = abs(dot(up, sun)) * .45 + .75 * pow(max(0., dot(-view, sun)), 3.);
          vec3 color = stuff * (sunColor * sunny * around + (skylightOn(up) + bounceOn(up)) * 1.7 * lit);
          // Every bough covers other parts of a pixel, or the same holes would line up through all of them.
          float solid = 1. - pow(1. - needle.a, 3.);
          result = vec4(throughAir(color, cameraPosition, place), solid + (dither(gl_FragCoord.xy + own) - .5) * .5 * solid * (1. - solid) * 4.);
        #endif
        #endif
        }`,
    });
  }

  barkMaterial(use = 'COLOR') {
    return new T.ShaderMaterial({
      glslVersion: T.GLSL3, defines: {[use]: 1}, uniforms: this.uniforms,
      vertexShader: `out vec3 place, facing;
        void main() { vec4 p = modelMatrix * vec4(position, 1.); place = p.xyz; facing = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * p; }`,
      fragmentShader: `in vec3 place, facing;
        ${pictured}
        ${look}
        void main() {
          layersAt(place.xz);
          vec3 up = normalize(facing);
          vec4 rough = texture(clods, vec2(atan(up.z, up.x) * .5, place.y * .35));
          vec3 bark = mix(vec3(.030, .021, .016), vec3(.10, .078, .062), rough.r);
        #ifdef PICTURE
          result = vec4(up * .5 + .5, 1.);
          surface = vec4(bark, .4);
        #else
          vec3 color = bark * (sunColor * max(0., dot(up, sun)) * pastTrees(place + up * .05, .001) + skylightOn(up) * .6 + bounceOn(up));
          result = vec4(throughAir(color, cameraPosition, place), 1.);
        #endif
        }`,
    });
  }
}
