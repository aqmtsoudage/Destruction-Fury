import * as T from 'three';
import {Picture} from './picture.mjs';
import {sightOf} from './sight.mjs';
import {Switches} from './switches.mjs';
import {genClods, genCrystals} from './snow/crystals.mjs';
import {Field, join} from './snow/field.mjs';
import {Flakes} from './snow/flakes.mjs';
import {Ground} from './snow/ground.mjs';
import {Cloud} from './powder/cloud.mjs';
import {Powder} from './powder/grains.mjs';
import {Sparkle} from './snow/sparkle.mjs';
import {Stars} from './snow/stars.mjs';
import {Stream} from './snow/stream.mjs';
import {Tracks} from './snow/tracks.mjs';
import {wind} from './snow/drifts.mjs';
import {Ball, ballRadius} from './world/ball.mjs';
import {Forest} from './world/forest.mjs';
import {land} from './world/land.mjs';
import {lights} from './world/lights.mjs';
import {Mountains} from './world/mountains.mjs';
import {Shade} from './world/shade.mjs';
import {Sky, genSky} from './world/sky.mjs';
import {Spruces} from './world/spruce.mjs';

// Where the trees close by stand: two groups whose shade falls behind the ball and in front
// of it, and one big tree in the sun.
const trees = [
  {x: -8.4, z: -9.2, height: 9.6, reach: 2.1}, {x: -10.8, z: -11.6, height: 7.2, reach: 1.7}, {x: -8.8, z: -2.6, height: 10.2, reach: 2.2}, {x: -12.6, z: -6.0, height: 8.4, reach: 1.9},
  {x: 6.6, z: -6.2, height: 10.4, reach: 2.4}, {x: 9.4, z: -3.8, height: 6.4, reach: 1.6}, {x: 9.6, z: -10.4, height: 8.6, reach: 1.9}, {x: 5.0, z: -11.8, height: 3.6, reach: 1.1},
  {x: -5.4, z: 8.4, height: 9, reach: 2.2}, {x: 6.6, z: 8.6, height: 8, reach: 2},
];

// The clearing, the snow and the ball, ready to step and draw. `q` is one of the `qualities`.
export function genLab(screen, q) {
  const golden = lights['Golden hour'];
  const renderer = new T.WebGLRenderer({canvas: screen, antialias: false, powerPreference: 'high-performance'});
  // `picture.mjs` turns light into screen colors by itself. With this, a shader is the same
  // whether it draws to the screen or not, so it never has to be built twice.
  renderer.outputColorSpace = T.LinearSRGBColorSpace;
  const gl = renderer.getContext(), scene = new T.Scene(), switches = new Switches();

  // Everything that's drawn only once waits for `build`, so that all the shaders are being
  // built side by side by then.
  const clods = genClods(renderer), crystals = genCrystals(renderer);
  // What every part shares. `trunks` are the trees close by, so the drifts can bend around them.
  const world = {
    switches, land, clock: {value: 0}, gust: {value: golden.wind}, carried: {value: new T.Vector3()}, snowfall: {value: golden.snowfall}, hurry: {value: 1}, fallen: {value: 0},
    sun: {value: new T.Vector3()}, sunColor: {value: new T.Color()},
    trunks: {trunks: {value: trees.map(({x, z, height}) => new T.Vector3(x, z, .30 + height * .055))}},
    clods: {value: clods.heights}, uniforms: {},
  };
  Object.assign(world.uniforms, switches.uniforms, {
    clods: world.clods, clodSlopes: {value: clods.slopes}, crystals: {value: crystals.texture}, sun: world.sun, sunWay: world.sun, sunColor: world.sunColor, ballAt: {value: new T.Vector4(0, -9, 0, ballRadius)},
    haze: {value: .004}, clock: world.clock, gust: world.gust, carried: world.carried, pixels: {value: 1000}, focus: {value: 4}, blur: {value: 0}, shutter: {value: 0}, edge: {value: 7},
  });
  const picture = new Picture(renderer, world.sunColor, q), sky = new Sky(renderer, world), mountains = new Mountains(renderer, world, q.mountains);
  Object.assign(world.uniforms, picture.seen);

  const near = new Field(renderer, world, {size: 14, cells: q.cells, lightCells: q.light, fine: 1});
  const far = new Field(renderer, world, {size: 110, cells: q.wide, lightCells: q.wide, fine: 0});
  Object.assign(world.uniforms, near.uniforms('near'), far.uniforms('far'));
  const tracks = new Tracks(renderer, near, world), shade = new Shade(renderer, world, q.shade, [near, far]);
  const cloud = new Cloud(renderer, world, q.cloud);
  // The mountains come first: their rivers need no shader yet, so they fill the wait.
  for (const part of [mountains, clods, crystals, cloud]) part.build();
  const heights = readHeights(near, far, switches);
  const spruces = new Spruces(world, trees, heights, {fine: q.bough, full: q.boughs}), forest = new Forest(renderer, world, spruces, q.forest);
  for (const part of [spruces, forest]) shade.add(part);
  const ground = new Ground(world, {across: q.across, cell: 3.07 / q.across, levels: 8});
  const sparkle = new Sparkle(world, heights, {across: q.sparkle, levels: 8});
  const powder = new Powder(renderer, world, cloud, heights, {grains: q.grains, clumps: q.clumps});
  const stars = new Stars(world, heights, q.stars), flakes = new Flakes(world, q.flakes), stream = new Stream(world, {grains: q.blown, veils: q.veils});
  const ball = new Ball(renderer, world, {heights, tracks, powder});
  ball.clear();
  // The trunks stop the ball, and a hard knock brings a tree's snow down.
  ball.hits = ({at, speed}) => {
    for (const tree of trees) {
      const dx = at.x - tree.x, dz = at.z - tree.z, far = Math.hypot(dx, dz), room = ballRadius + .19;
      if (far > room) continue;
      const into = -(speed.x * dx + speed.z * dz) / far;
      at.x = tree.x + dx / far * room; at.z = tree.z + dz / far * room;
      if (into > .8) spruces.unload(tree);
      if (into > 0) { speed.x += dx / far * into * 1.35; speed.z += dz / far * into * 1.35; }
    }
  };
  scene.add(genSky(world.uniforms), mountains.group, ground.group, spruces.group, forest.group, powder.solid, ball.mesh, stars.group);
  // Glints, flakes and powder are drawn last, straight onto the finished picture of the ground.
  const air = new T.Scene();
  air.add(stream.group, sparkle.points, powder.group, flakes.mesh);
  // Start building the shaders of all of these too.
  const start = things => renderer.compile(things, new T.Camera());
  start(scene); start(air); start(powder.landing); shade.inPlain(start); spruces.inPicture(start);
  forest.build();
  let size = [4, 4], shaking = 0, frames = 0, flurry = 0, steps = 0, shaken = false, unlit = null, late = 0, drawn = null;

  // Tell the shaders where the ball is. The powder flows around it, and it shades the snow.
  const placeBall = () => { const {x, y, z} = ball.at; world.uniforms.ballAt.value.set(x, y, z, ballRadius); };

  // Work out the shape of the snow again, or the light on it.
  const shapeSnow = () => { near.reshape(tracks.now.texture); far.reshape(); };
  const lightSnow = () => { shade.lay(); near.relight(); far.relight(); };
  // Light the part of the snow that has moved since the last picture. A slow screen takes several
  // steps between two pictures, and only the last one shows.
  const catchUp = () => {
    // A tree lets more sun through the less snow it holds.
    if (shaken) { shade.take(1); shade.lay(1); near.relight(); }
    else if (unlit) near.relight(unlit);
    shaken = false; unlit = null;
  };

  const lab = {
    world, switches, heights, ball,
    // How far the lens is focused, how much it blurs, and how much light and time it takes in.
    lens: {focus: 4, blur: .012, exposure: .74, shutter: 1 / 90},
    gust: golden.wind, // wind speed the air is heading for, in metres per second
    hurry: 1, // how much faster than life the snow buries things

    // Change the light: one of the `lights`, or the same with the sun somewhere else.
    setLight(light) {
      const {turn, lift, exposure, haze} = light, a = turn * Math.PI / 180, b = lift * Math.PI / 180;
      world.sun.value.set(Math.sin(a) * Math.cos(b), Math.sin(b), -Math.cos(a) * Math.cos(b));
      world.uniforms.haze.value = haze;
      lab.lens.exposure = exposure;
      sky.update(light);
      mountains.update();
      shade.take();
      lightSnow();
    },
    // Work out everything about the snow again.
    refresh() {
      shapeSnow();
      shade.take();
      lightSnow();
    },
    // Untouched snow, still air and a clean ball. Nothing from before may show later, or the same
    // moment would look different the second time.
    reset() {
      shaking = frames = flurry = steps = late = 0; shaken = false; unlit = null;
      tracks.clear(); powder.clear(); cloud.clear(); ball.clear();
      world.fallen.value = 0;
      spruces.clear();
      lab.refresh();
    },
    // The first time a shader draws, the graphics chip stops for a moment to get it ready. Let
    // everything happen once while the page still loads, so that nothing stutters later.
    rehearse(camera, target) {
      powder.splash(target, ballRadius, 1);
      tracks.press(target, target, ballRadius);
      tracks.bury(1);
      lab.step();
      lab.draw(camera, target);
      lab.reset();
    },
    // A finger drawn through the snow.
    stroke(from, to, wide, seconds) {
      const deep = wide * 1.25, down = p => new T.Vector3(p.x, heights(p.x, p.z) - deep + wide, p.z), steps = Math.ceil(from.distanceTo(to) / (wide * .7));
      let last = down(from);
      for (let i = 1; i <= steps; i++) { const next = down(from.clone().lerp(to, i / steps)); tracks.press(last, next, wide); last = next; }
      const speed = to.clone().sub(from).divideScalar(seconds).clampLength(0, 2.2);
      powder.plough(new T.Vector3(to.x, heights(to.x, to.z), to.z), speed, wide, deep, Math.min(.05, seconds));
    },
    // Set a boot down, the other foot each time. It points where the walker is heading.
    footprint(spot, heading) {
      // Feet turn out a little.
      const left = steps++ % 2 === 1, turn = Math.atan2(heading.x, heading.z) + (left ? .12 : -.12), floor = heights(spot.x, spot.z);
      tracks.stepOn(spot, floor - .125, turn, left);
      powder.kick(new T.Vector3(spot.x, floor, spot.z), heading);
    },
    // A flurry that covers everything up again.
    freshen() { flurry = 3.6; },

    // `hasty` is how much faster than the snow a layer spreads. A slow screen takes several steps
    // for each picture. The hardest work then waits for the `last` one, and makes up for the others.
    step(dt = 1 / 60, hasty = 1, last = true) {
      world.clock.value += dt;
      switches.step(dt * hasty);
      // Only a few layers change the snow itself. The others change how it's drawn.
      const changed = switches.takeChanged(), any = (...keys) => keys.some(key => changed.includes(key));
      if (any('drifts', 'tracks', 'grain')) shapeSnow();
      if (any('cover')) shade.take();
      if (any('drifts', 'tracks', 'grain', 'cover', 'scatter')) lightSnow();
      flurry = Math.max(0, flurry - dt);
      const rush = flurry > 0 ? T.MathUtils.smoothstep(flurry, 0, .8) : 0, goal = Math.max(lab.gust, rush * 4.2);
      world.gust.value += (goal - world.gust.value) * (1 - Math.exp(-dt * 2.2));
      world.carried.value.x += wind[0] * world.gust.value * dt;
      world.carried.value.z += wind[1] * world.gust.value * dt;
      ball.step(dt);
      placeBall();
      if (spruces.busy) { spruces.step((tree, one, random) => powder.fall(tree, one, random)); shaking = 1.6; }
      // Fresh snow covers the tracks even when nothing refills them by itself.
      const hurry = switches.is('refill') * lab.hurry + rush * 95;
      if (hurry > 0) {
        const amount = dt * hurry * .004 * (.35 + world.snowfall.value + .12 * world.gust.value);
        tracks.bury(amount, hurry > 8);
        world.fallen.value += amount * .055; // in metres
        ball.bury(amount * .17);
      }
      world.hurry.value = Math.min(12, Math.max(1, hurry));
      if (flurry > 1.8 && flurry - dt <= 1.8 && spruces.reload()) shaking = 5.2;
      tracks.step(dt);
      late += dt;
      powder.step(dt, last && late);
      if (shaking > 0 && (shaking -= dt, ++frames % 3 === 0)) shaken = true;
      if (!last) return;
      cloud.step(late, ball);
      late = 0;
      const part = tracks.takeChanged();
      if (part) { near.reshape(tracks.now.texture, part); unlit = join(unlit, part); }
    },
    // Whether the graphics chip is still working on the last picture.
    get busy() { return !!drawn && gl.clientWaitSync(drawn, 0, 0) === gl.TIMEOUT_EXPIRED; },
    resize(width, height) { size = [width, height]; renderer.setSize(width, height, false); picture.resize(width, height); cloud.resize(width, height); },
    draw(camera, target) {
      // Only a camera right above the snow needs to see things right in front of it. Anywhere else, a
      // later start leaves enough steps of depth to tell the mountains apart, or their ridges flicker.
      const {x, y, z} = camera.position;
      camera.near = T.MathUtils.clamp((y - heights(x, z)) * .2, .02, .3);
      camera.updateProjectionMatrix();
      ground.follow(camera, target);
      camera.updateMatrixWorld();
      placeBall();
      catchUp();
      cloud.light();
      const {uniforms} = world, view = sightOf(camera);
      for (const part of [ground, mountains, spruces]) part.look(view, camera.position);
      sparkle.look(camera);
      stream.look(camera, target);
      stars.look(camera, target, view);
      flakes.look();
      powder.look();
      // How many pixels one metre covers from one metre away.
      uniforms.pixels.value = size[1] / 2 / Math.tan(camera.fov * Math.PI / 360);
      uniforms.focus.value = lab.lens.focus;
      uniforms.blur.value = lab.lens.blur;
      uniforms.shutter.value = lab.lens.shutter;
      uniforms.edge.value = size[1] * .0042;
      picture.draw(scene, cloud, air, camera, world.sun.value, lab.lens);
      gl.deleteSync(drawn);
      drawn = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
    },
  };
  shapeSnow();
  lab.setLight(golden);
  return lab;
}

// Work out both maps of the untouched snow. Returns how high it is anywhere.
function readHeights(near, far, switches) {
  const read = field => {
    const values = field.build(), cells = Math.sqrt(values.length / 4), {x, y, z: size} = field.area.value;
    return (px, pz) => {
      const u = Math.max(0, Math.min(cells - 1.001, ((px - x) / size + .5) * cells - .5)), v = Math.max(0, Math.min(cells - 1.001, ((pz - y) / size + .5) * cells - .5));
      const i = Math.floor(u), j = Math.floor(v), a = u - i, b = v - j, drifts = switches.drifts(px, pz), at = (c, r) => { const k = (r * cells + c) * 4; return values[k + 3] + (values[k] - values[k + 3]) * drifts; };
      return (at(i, j) * (1 - a) + at(i + 1, j) * a) * (1 - b) + (at(i, j + 1) * (1 - a) + at(i + 1, j + 1) * a) * b;
    };
  };
  const sharp = read(near), wide = read(far), half = near.size / 2 - .1;
  return (x, z) => Math.max(Math.abs(x), Math.abs(z)) < half ? sharp(x, z) : wide(x, z);
}
