import * as T from 'three';

// Where the camera stands at each moment. Every view returns the eye, the point it looks at,
// and how wide it sees, in degrees from top to bottom.
const pose = (eye, aim, field) => ({eye: new T.Vector3(...eye), aim: new T.Vector3(...aim), field});
const sway = (time, speed, size, start = 0) => size * Math.sin(time * speed + start);

export const views = {
  Clearing: t => pose([.42 + sway(t, .17, .32), 1.34 + sway(t, .23, .08), 4.5 + sway(t, .19, .16, 1)], [.50 + sway(t, .17, -.08), 1.08, 0], 46),
  'Low sun': t => pose([1.55 + sway(t, .15, .30), .60 + sway(t, .21, .04), 2.75], [-.42, .84, -.35], 50),
  Overhead: t => pose([.1 + sway(t, .13, .25), 3.2 + sway(t, .17, .1), 3.2], [0, 0, .45], 44),
  // At the edge of a sunlit footprint, where every crystal shows.
  'Close-up': t => pose([-.16 + sway(t, .11, .015), .155 + sway(t, .17, .006), 1.08], [-.41, .01, .77], 22),
};

// Where someone runs through the clearing during the tour: the way they head, and each step,
// left and right in turn.
const heading = new T.Vector3(.896, 0, .444);
export const run = {heading, steps: Array.from({length: 7}, (_, i) => new T.Vector3(.894, 0, 1.58).addScaledVector(heading, (i - 6) * .6).add(new T.Vector3(.444, 0, -.896).multiplyScalar(i % 2 * .17)))};

// Where the camera stands and looks at the start and end of each step of the tour.
const shots = {
  flat: [[[.55, 1.42, 4.9], [.55, 1.18, 0], 46], [[.52, 1.40, 4.8], [.54, 1.16, 0], 46]],
  skylight: [[[.52, 1.40, 4.8], [.54, 1.16, 0], 46], [[.42, 1.36, 4.6], [.52, 1.14, 0], 46]],
  drifts: [[[.42, 1.36, 4.6], [.52, 1.14, 0], 46], [[.28, 1.28, 4.3], [.48, 1.10, 0], 46]],
  cover: [[[.28, 1.28, 4.3], [.48, 1.10, 0], 46], [[.12, 1.20, 4.0], [.44, 1.10, 0], 46]],
  tracks: [[[1.62, 1.02, 3.35], [-.08, .28, .3], 46], [[1.45, .84, 3.15], [-.12, .30, .3], 46]],
  scatter: [[[.80, .40, 1.46], [.10, .03, .88], 33], [[.70, .35, 1.38], [.09, .03, .87], 31]],
  grain: [[[.30, .172, 1.06], [.062, .016, .857], 22], [[.27, .157, 1.04], [.045, .018, .857], 21]],
  sparkle: [[[1.26, .34, 2.04], [.66, .14, 1.44], 32], [[1.72, .46, 2.36], [.50, .20, 1.2], 38]],
  powder: [[[1.75, .72, 3.0], [-.25, .72, -.2], 48], [[1.55, .72, 2.9], [-.30, .74, -.2], 48]],
  flakes: [[[1.5, .95, 3.7], [-.5, 1.02, -.4], 48], [[1.35, .93, 3.6], [-.5, 1.04, -.4], 48]],
  stream: [[[1.9, .46, 3.0], [-.6, .46, -.2], 46], [[1.75, .44, 2.9], [-.6, .46, -.2], 46]],
  refill: [[[1.6, 1.25, 3.3], [.1, .20, .5], 46], [[1.5, 1.35, 3.2], [.1, .24, .5], 46]],
  halo: [[[1.6, .8, 3.0], [-1.6, 1.75, -1.4], 62], [[1.6, .8, 3.0], [-1.6, 2.25, -1.4], 64]],
};
const mix = (a, b, t) => a + (b - a) * t;
export function shotAt(key, t) {
  const [a, b] = shots[key], between = i => a[i].map((value, k) => mix(value, b[i][k], t));
  return pose(between(0), between(1), mix(a[2], b[2], t));
}

// How far the lens is focused and how much it blurs. Up close it sees only a thin layer sharp.
export function focusOn(camera, target, ball, heights) {
  const near = camera.position.distanceTo(target), close = T.MathUtils.smoothstep(1.4 - near, 0, .9);
  // Follow the line of sight until it meets the snow.
  const way = camera.getWorldDirection(new T.Vector3()), {x, y, z} = camera.position;
  let far = .05;
  while (far < 2.5 && y + way.y * far > heights(x + way.x * far, z + way.z * far) + .01) far += .01;
  return {focus: mix(Math.min(5, camera.position.distanceTo(ball)), far, close), blur: mix(.008, near < .5 ? .0095 : .018, close)};
}

// How wide a camera sees. Tall screens see wider so the clearing still fits. `free` is the share
// of the screen's width that no panel covers.
export function widen(camera, field, free) {
  const wider = Math.min(1.75, 1 / Math.min(1, camera.aspect * free / 1.2));
  camera.fov = 2 * Math.atan(Math.tan(field * Math.PI / 360) * wider) * 180 / Math.PI;
}
// Point a camera.
export function aim(camera, {eye, aim, field}, free) {
  camera.position.copy(eye);
  widen(camera, field, free);
  camera.updateProjectionMatrix();
  camera.lookAt(aim);
}

export function blend(from, to, amount) {
  return {eye: from.eye.clone().lerp(to.eye, amount), aim: from.aim.clone().lerp(to.aim, amount)};
}
