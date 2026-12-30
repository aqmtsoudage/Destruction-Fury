import * as T from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {breakdown} from './breakdown.mjs';
import {genLab} from './lab.mjs';
import {qualities} from './quality.mjs';
import {aim, blend, focusOn, run, shotAt, views, widen} from './views.mjs';
import {ballRadius, ballReach} from './world/ball.mjs';
import {between, daylight, lights} from './world/lights.mjs';

const canvas = document.querySelector('canvas'), params = new URLSearchParams(location.search);
const touch = matchMedia('(pointer: coarse)').matches, reduced = matchMedia('(prefers-reduced-motion: reduce)');
const quality = params.get('quality') in qualities ? params.get('quality') : touch ? 'phone' : 'full', lab = genLab(canvas, qualities[quality]);
const {ball, switches, world} = lab, camera = new T.PerspectiveCamera(42, 1, .02, 20000);

// ── The camera ── It glides through a view until someone takes hold of it.
const orbit = new OrbitControls(camera, canvas);
Object.assign(orbit, {enablePan: false, enableDamping: true, dampingFactor: .09, minDistance: .26, maxDistance: 7.5, minPolarAngle: .12, maxPolarAngle: 1.9, rotateSpeed: .45, zoomSpeed: .6});
// The left button and one finger belong to the snow, so looking around takes the right
// button, Shift, or two fingers.
orbit.mouseButtons = {LEFT: null, MIDDLE: T.MOUSE.DOLLY, RIGHT: T.MOUSE.ROTATE};
orbit.touches = {ONE: null, TWO: T.TOUCH.DOLLY_ROTATE};
let shot = views.Clearing, guided = true, since = 0, field = 0, from = null, tour = null;
const buttons = Object.keys(views).map(name => {
  const button = Object.assign(document.createElement('button'), {type: 'button', textContent: name});
  button.onclick = () => look(views[name]);
  document.querySelector('nav').append(button);
  return button;
});
function look(next) {
  from = reduced.matches ? null : {eye: camera.position.clone(), aim: orbit.target.clone()};
  shot = next;
  since = 0;
  guided = true;
  Object.keys(views).forEach((name, i) => buttons[i].setAttribute('aria-pressed', String(views[name] === shot)));
}
function letGo() {
  if (!guided) return;
  guided = false;
  buttons.forEach(button => button.setAttribute('aria-pressed', 'false'));
}
orbit.addEventListener('start', letGo);
const free = () => 1 - 2 * room.x / innerWidth;
function moveCamera(seconds, progress) {
  since += seconds;
  if (guided) {
    let place = shot(reduced.matches ? 0 : tour ? progress : since);
    const settle = T.MathUtils.smootherstep(since, 0, 1.2);
    // `from` already has the wider view of a tall screen, so blend only the place.
    if (from && settle < 1) place = {...blend(from, place, settle), field: place.field};
    field = place.field;
    aim(camera, place, free());
    orbit.target.copy(place.aim);
  } else orbit.update();
  // Never dip below the snow.
  camera.position.y = Math.max(camera.position.y, lab.heights(camera.position.x, camera.position.z) + .08);
  const wanted = focusOn(camera, orbit.target, ball.at, lab.heights), soon = since < .1 ? 1 : .1;
  for (const key in wanted) lab.lens[key] += (wanted[key] - lab.lens[key]) * soon;
}

// ── The light and the weather ──
const sliders = Object.fromEntries(['sun', 'wind', 'snowfall'].map(id => [id, document.getElementById(id)]));
const fill = slider => slider.style.setProperty('--fill', `${(slider.value - slider.min) / (slider.max - slider.min) * 100}%`);
let light = lights['Golden hour'], fade = null, moved = false; // the sun waits for the next frame, however often a finger moves
const lamps = Object.entries(lights).map(([name, value]) => {
  const button = Object.assign(document.createElement('button'), {type: 'button', textContent: name, id: name.toLowerCase().replace(' ', '-')});
  button.onclick = () => shine(value);
  document.querySelector('#lights').append(button);
  return {button, value};
});
const showLamp = () => lamps.forEach(({button, value}) => button.setAttribute('aria-pressed', String((fade?.to ?? light) === value)));
// Fade over to another light, with the weather that goes with it.
function shine(next) {
  fade = {from: light, to: next, done: reduced.matches ? 1 : 0};
  lab.gust = next.wind;
  world.snowfall.value = next.snowfall;
  setWeather();
}
function fadeLight(seconds) {
  if (fade) {
    fade.done = Math.min(1, fade.done + seconds / .8);
    light = fade.done === 1 ? fade.to : between(fade.from, fade.to, T.MathUtils.smoothstep(fade.done, 0, 1));
    if (fade.done === 1) fade = null;
  } else if (!moved) return;
  moved = false;
  lab.setLight(light);
}
// Move the sun. At night, or under cloud, the light keeps its kind.
function moveSun(turn, lift) {
  const kind = fade?.to ?? light;
  fade = null;
  light = kind.night || kind.gray ? {...kind, turn, lift} : daylight(turn, lift);
  moved = true;
  setWeather();
}
sliders.sun.oninput = () => moveSun(light.turn, +sliders.sun.value);
sliders.wind.oninput = () => { lab.gust = +sliders.wind.value; fill(sliders.wind); };
sliders.snowfall.oninput = () => { world.snowfall.value = +sliders.snowfall.value; fill(sliders.snowfall); };
function setWeather() {
  sliders.sun.value = (fade?.to ?? light).lift; sliders.wind.value = lab.gust; sliders.snowfall.value = world.snowfall.value;
  Object.values(sliders).forEach(fill);
  showLamp();
}
document.querySelector('#fresh').onclick = () => lab.freshen();

// ── The tour ── Each step gets its own camera, and some need the snow to do something.
// Someone runs through, the ball ploughs across, and the wind buries it all again.
const {steps, heading} = run, walk = (before, now) => { for (let i = Math.floor(before * steps.length); i < Math.floor(now * steps.length); i++) lab.footprint(steps[i], heading); };
const throwBall = (from, speed) => { ball.put(...from); ball.speed.set(...speed); };
let acts = [];
function onStep(key) {
  tour = key;
  look(key ? t => shotAt(key, t) : views.Clearing);
  acts = [];
  const plan = (wait, length, act) => acts.push({wait, length, spent: 0, act});
  const golden = lights['Golden hour'];
  if ((fade?.to ?? light) !== golden) shine(golden);
  world.snowfall.value = golden.snowfall;
  lab.gust = key === 'stream' ? 7 : golden.wind;
  lab.hurry = 1;
  if (key === 'flat' || key === null) lab.reset();
  if (key === 'flat') ball.put(0, 0);
  if (key === 'tracks') {
    ball.put(2.75, -2.75, .75);
    plan(.4, 1.5, walk);
    plan(2.0, 0, () => throwBall([2.75, -2.75, .75], [-4.2, -2.4, 4.6]));
  }
  if (key === 'powder') plan(.6, 0, () => throwBall([3.4, -1.4, .7], [-6.4, -1.2, 1.7]));
  if (key === 'refill') plan(.7, 0, () => { lab.hurry = 95; lab.gust = 3; });
  if (key === null) arrive();
  setWeather();
}
// Run whatever a step has planned. `act` gets how far along it was and is, from 0 to 1.
function runActs(seconds) {
  for (const plan of acts) {
    if ((plan.wait -= seconds) > 0) continue;
    const before = plan.spent;
    plan.spent = plan.length ? Math.min(1, before + seconds / plan.length) : 1;
    if (plan.spent > before) plan.act(before, plan.spent);
  }
  acts = acts.filter(plan => plan.spent < 1);
}
// How the demo greets you: a line of footprints, and the ball drops in.
function arrive() {
  walk(0, 1);
  ball.put(-.15, -.35, 3.4);
}
const advance = breakdown(changes => switches.set(changes, reduced.matches ? null : ball.at), onStep);

// ── The pointer ── It draws in the snow, throws the ball and drags the sun.
const ray = new T.Raycaster();
let press = null;
function point(event) {
  const box = canvas.getBoundingClientRect();
  ray.setFromCamera(new T.Vector2((event.clientX - box.left) / box.width * 2 - 1, 1 - (event.clientY - box.top) / box.height * 2), camera);
}
// Walk along the line of sight until it goes under the snow, then narrow it down.
function snowUnder() {
  const {origin, direction} = ray.ray, p = new T.Vector3();
  const under = t => { p.copy(origin).addScaledVector(direction, t); return p.y < lab.heights(p.x, p.z); };
  for (let t = .1; t < 14; t += .06 + t * .02) {
    if (!under(t)) continue;
    let near = t - .06 - t * .02, far = t;
    for (let i = 0; i < 9; i++) { const middle = (near + far) / 2; if (under(middle)) far = middle; else near = middle; }
    under(far);
    return Math.max(Math.abs(p.x), Math.abs(p.z)) < 6.6 ? p.clone() : null;
  }
  return null;
}
const overBall = () => ray.ray.distanceToPoint(ball.at) < ballRadius * 1.12;
const facing = through => ray.ray.intersectPlane(new T.Plane().setFromNormalAndCoplanarPoint(camera.getWorldDirection(new T.Vector3()).setY(0).normalize(), through), new T.Vector3());
function dragSun() {
  const {direction} = ray.ray, turned = Math.atan2(direction.x, -direction.z) * 180 / Math.PI - press.turn - light.turn;
  // Due south the angle jumps from one side to the other. Take the short way around.
  moveSun(T.MathUtils.clamp(light.turn + T.MathUtils.euclideanModulo(turned + 180, 360) - 180, -78, 60), T.MathUtils.clamp(Math.asin(direction.y) * 180 / Math.PI - press.lift, 1.5, 38));
}
// Draw from the last spot to this one in short steps. The line is as wide on the screen
// from any distance, and presses deeper when it's wider.
function draw(event, seconds) {
  const to = snowUnder();
  if (!to || !press.last) { press.last = to; return; }
  const wide = T.MathUtils.clamp(camera.position.distanceTo(to) * .0165, .012, .085), far = to.distanceTo(press.last);
  // Hold back until it's clearly a stroke, because a tap is a footprint.
  if (!press.moved && far < wide * .9) return;
  press.moved = true;
  if (far < wide * .12) return;
  if (far < 1.6) lab.stroke(press.last, to, wide, seconds);
  press.last = to;
}
canvas.addEventListener('pointerdown', event => {
  if (event.shiftKey) { orbit.mouseButtons.LEFT = T.MOUSE.PAN; return; } // with Shift held, OrbitControls turns panning into looking around
  orbit.mouseButtons.LEFT = null;
  if (event.button || !event.isPrimary) { letFall(); return; } // a second finger takes over
  point(event);
  const spot = snowUnder();
  press = {id: event.pointerId, seen: event.timeStamp, last: spot, first: spot};
  canvas.setPointerCapture(event.pointerId);
  if (overBall()) {
    press.kind = 'ball';
    letGo();
    ball.held = ball.at.clone();
    press.offset = ball.at.clone().sub(facing(ball.at) ?? ball.at);
  } else if (spot) { press.kind = 'draw'; letGo(); }
  else {
    press.kind = 'sun';
    const {direction} = ray.ray;
    press.turn = Math.atan2(direction.x, -direction.z) * 180 / Math.PI - light.turn;
    press.lift = Math.asin(direction.y) * 180 / Math.PI - light.lift;
  }
}, true);
canvas.addEventListener('pointermove', event => {
  if (!press || press.id !== event.pointerId) {
    if (event.pointerType === 'mouse' && !event.buttons) { point(event); canvas.style.cursor = overBall() ? 'grab' : snowUnder() ? 'crosshair' : 'grab'; }
    return;
  }
  if (press.kind === 'draw') {
    // A quick finger moves several times between frames. Follow every one of them.
    const steps = event.getCoalescedEvents?.() ?? [event];
    for (const step of steps.length ? steps : [event]) { point(step); draw(step, Math.max(.004, (step.timeStamp - press.seen) / 1000)); press.seen = step.timeStamp; }
    return;
  }
  point(event);
  canvas.style.cursor = 'grabbing';
  if (press.kind === 'sun') dragSun();
  else {
    const at = facing(ball.at);
    if (at) { ball.held = at.add(press.offset); ball.held.y = Math.max(ball.held.y, lab.heights(ball.held.x, ball.held.z) + .08); ball.held.x = T.MathUtils.clamp(ball.held.x, -ballReach, ballReach); ball.held.z = T.MathUtils.clamp(ball.held.z, -ballReach, ballReach); }
  }
});
// A tap leaves a footprint. Tap ahead of the last one and it points that way. Closer than half a
// boot, it's the same spot again and says nothing about the way.
let walked = null;
function stepAt(spot, when) {
  const far = walked && when - walked.when < 2500 ? spot.distanceTo(walked.spot) : 0;
  const heading = spot.clone().sub(far > .15 && far < 2 ? walked.spot : camera.position).setY(0).normalize();
  lab.footprint(spot, heading);
  walked = {spot, when};
}
function release(event) {
  if (!press || press.id !== event.pointerId) return;
  if (press.kind === 'draw' && !press.moved && event.type === 'pointerup') stepAt(press.first, event.timeStamp);
  letFall();
}
// Let go of whatever the pointer holds.
function letFall() {
  if (press?.kind === 'ball') { ball.held = null; ball.speed.clampLength(0, 7.5); }
  press = null;
  canvas.style.cursor = '';
}
for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) canvas.addEventListener(type, release, true);
canvas.addEventListener('contextmenu', event => event.preventDefault());
canvas.addEventListener('keydown', event => {
  if (event.code === 'Space') {
    event.preventDefault();
    ball.put(ball.at.x * .5, ball.at.z * .5, 1.5);
  } else if (event.key.startsWith('Arrow')) {
    event.preventDefault();
    letGo();
    const place = new T.Spherical().setFromVector3(camera.position.clone().sub(orbit.target));
    place.theta += event.key === 'ArrowLeft' ? -.14 : event.key === 'ArrowRight' ? .14 : 0;
    place.phi += event.key === 'ArrowUp' ? -.1 : event.key === 'ArrowDown' ? .1 : 0;
    place.makeSafe();
    camera.position.setFromSpherical(place).add(orbit.target);
    orbit.update();
  }
});

// ── The clock ── The snow moves 60 times a second, however fast the screen is.
let sharp = 1, stale = false;
const panel = document.querySelector('aside'), list = document.querySelector('#layers'), drawer = matchMedia('(max-width: 665px) and (min-height: 481px)');
// Slide the picture aside, or up on a phone, so an open panel never covers the ball. On a low
// screen the buttons at the bottom would.
const room = new T.Vector2(), goal = new T.Vector2();
function makeRoom(seconds) {
  const low = innerHeight < 560 ? innerHeight * .17 : 0;
  if (!panel.classList.contains('open')) goal.set(0, low);
  else if (drawer.matches) goal.set(0, list.offsetHeight / 2);
  else goal.set(Math.min(159, innerWidth * .125), low);
  if (room.equals(goal)) return;
  if (reduced.matches || room.distanceTo(goal) < .5) room.copy(goal); else room.lerp(goal, 1 - Math.exp(-seconds * 9));
  if (room.lengthSq()) camera.setViewOffset(innerWidth, innerHeight, room.x, room.y, innerWidth, innerHeight); else camera.clearViewOffset();
}
function resize() {
  stale = false;
  const ratio = Math.min(devicePixelRatio, Math.sqrt(qualities[quality].pixels / (innerWidth * innerHeight))) * Math.sqrt(sharp);
  camera.aspect = innerWidth / innerHeight;
  room.set(-1, -1);
  makeRoom(1);
  if (!guided) widen(camera, field, free());
  camera.updateProjectionMatrix();
  lab.resize(Math.round(innerWidth * ratio), Math.round(innerHeight * ratio));
}
addEventListener('resize', () => { stale = true; });
const tick = 1 / 60;
// When frames come late and the graphics chip is still busy with the last one, draw fewer pixels.
// When it's done early, something else sets the pace, such as a battery saver, and fewer pixels
// wouldn't help. A cut that brings frames no sooner is taken back, and is the last one.
const pace = {gap: tick, busy: 0, wait: 1.5, fixed: params.has('quality'), before: null};
function keepPace(gap) {
  if (pace.fixed || gap > 1) return;
  const share = 1 - Math.exp(-gap * 5);
  pace.gap += (gap - pace.gap) * share;
  pace.busy += (lab.busy - pace.busy) * share;
  if ((pace.wait -= gap) > 0 || pace.gap < tick * 1.3 || pace.busy < .5) return;
  const helped = !pace.before || pace.gap < pace.before.gap * .92;
  if (!helped) sharp = pace.before.sharp;
  pace.fixed = !helped || sharp <= .2;
  if (helped && !pace.fixed) {
    pace.before = {gap: pace.gap, sharp};
    // The later they come, the more has to go. Never much at once, because pixels aren't all the work.
    sharp = Math.max(.2, sharp * T.MathUtils.clamp(tick / pace.gap * 1.1, .5, .85));
  }
  stale = true;
  pace.wait = 1;
}
let last = 0, owed = 0;
function frame(now) {
  requestAnimationFrame(frame);
  const gap = (now - last) / 1000, seconds = Math.min(.05, gap);
  if (!stale && owed + seconds < .7 * tick) return;
  last = now;
  keepPace(gap);
  // Changing the size of a canvas empties it, so do that right before the next picture.
  if (stale) resize();
  const progress = advance(seconds);
  runActs(seconds);
  fadeLight(seconds);
  for (owed += seconds; owed > .7 * tick; owed -= tick) lab.step(tick, reduced.matches ? 100 : 1, owed <= 1.7 * tick);
  makeRoom(seconds);
  moveCamera(seconds, progress);
  lab.draw(camera, orbit.target);
}

resize();
// The closest view shows everything there is.
look(views['Close-up']);
moveCamera(0, null);
lab.rehearse(camera, orbit.target);
arrive();
look(views.Clearing);
from = null;
setWeather();
moveCamera(0, null);
lab.draw(camera, orbit.target);
document.querySelector('main').classList.add('ready');
document.querySelector('#status').hidden = true;
requestAnimationFrame(frame);
