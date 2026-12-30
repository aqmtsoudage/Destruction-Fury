import * as T from 'three';
import {Pass, genTarget} from '../pass.mjs';
import {noise} from '../noise.mjs';
import {erode} from './erosion.mjs';
import {shown, sky} from './sky.mjs';
import {genPiece, mayShow, strips} from '../sight.mjs';

const WIDE = 15000; // metres from one side of the map to the other
const NEAR = 48, GROWS = 5; // the rings of the mesh start this many metres out, and grow by this power of e
const SLICES = 20; // the mesh is cut like a cake. `around` has to be a multiple of this

// Where the ground rises, in metres per round: x to the right, z toward the lens.
const peaks = [
  [1650, -4300, 1000, 46], [3500, -4900, 1300, 30], [500, -6000, 1700, 22],        // the big one, right of the way ahead
  [-3000, -5600, 1900, 12], [-5200, -3000, 1500, 11], [-6200, 400, 1700, 20],      // low under the sun, higher to the left
  [5600, -1500, 1500, 26], [5200, 2400, 1700, 22], [2600, 5200, 1800, 20], [-2400, 5200, 1900, 24],
];
const rises = (x, z) => {
  const home = Math.hypot(x, z - 260);
  let sum = 2.2 + 16 * Math.exp(-home * home / 520 ** 2); // the shoulder with the clearing on it
  for (const [px, pz, wide, tall] of peaks) sum += tall * Math.exp(-((x - px) ** 2 + (z - pz) ** 2) / wide ** 2);
  return sum * (.72 + .28 * Math.sin(x * .0021 + Math.sin(z * .0013) * 2) * Math.sin(z * .0024 + 1));
};

export class Mountains {
  constructor(renderer, world, {cells, shade, across, around, out}) {
    Object.assign(this, {world, across});
    const mips = {generateMipmaps: true, minFilter: T.LinearMipmapLinearFilter, anisotropy: 8};
    this.shape = genTarget(cells, cells, mips);
    this.light = genTarget(shade, shade, mips);
    // Rivers leave the big shapes. This adds what frost and falling rock do to them.
    this.shaping = new Pass(renderer, `
      in vec2 at; out vec4 result;
      uniform highp sampler2D rough; uniform float home;
      ${noise}
      // A smooth read between coarse cells, so no edges show.
      float smoothAt(vec2 uv) {
        vec2 size = vec2(textureSize(rough, 0)), q = uv * size - .5, f = fract(q), sum = vec2(0.);
        ivec2 cell = ivec2(floor(q));
        for (int y = -1; y <= 2; y++) for (int x = -1; x <= 2; x++) {
          vec2 d = abs(vec2(x, y) - f);
          vec2 w = mix(pow(max(vec2(0.), 2. - d), vec2(3.)) / 6., 2. / 3. - d * d * (1. - d * .5), lessThan(d, vec2(1.)));
          sum += w.x * w.y * vec2(texelFetch(rough, clamp(cell + ivec2(x, y), ivec2(0), ivec2(size) - 1), 0).r, 1.);
        }
        return sum.x / sum.y;
      }
      float tall(vec2 uv) {
        float base = smoothAt(uv), gap = 60. / ${WIDE}.;
        float steep = length(vec2(smoothAt(uv + vec2(gap, 0.)) - base, smoothAt(uv + vec2(0., gap)) - base)) / 60.;
        // Ribs and gullies on the steep faces, almost nothing on the gentle ones. Each finer
        // set stands on the crests of the one before it and leaves the hollows smooth, as in
        // Ken Musgrave's ridged multifractals.
        vec2 p = (uv - .5) * ${WIDE}., q = p / 420. + layered(p / 900., 2) * .7;
        float ribs = 0., share = 1., crest = 1.;
        for (int i = 0; i < 6; i++) { float n = 1. - abs(wave(q)) * 1.7; n *= n; ribs += share * n * crest; crest = clamp(n * 1.4, 0., 1.); q = mat2(1.62, 1.18, -1.18, 1.62) * q + 7.7; share *= .47; }
        return base + ribs * 62. * smoothstep(.15, .9, steep) + layered(p / 160., 3) * 6.;
      }
      void main() {
        float gap = 1. / float(textureSize(rough, 0).x) * .25, metres = gap * ${WIDE}.;
        float here = tall(at), right = tall(at + vec2(gap, 0.)), up = tall(at + vec2(0., gap));
        result = vec4(here - home, (right - here) / metres, (up - here) / metres, 1.);
      }`, {rough: {value: null}, home: {value: 0}});
    // The sun walks over the map and leaves a shadow behind everything in its way.
    this.shading = new Pass(renderer, `
      in vec2 at; out vec4 result;
      uniform sampler2D shape; uniform vec3 sun;
      void main() {
        float here = textureLod(shape, at, 0.).r + 3., open = 1., far = 14.;
        vec2 way = normalize(sun.xz); float climb = sun.y / length(sun.xz);
        for (int i = 0; i < 90; i++) {
          vec2 p = at + way * far / ${WIDE}.;
          if (any(greaterThan(abs(p - .5), vec2(.5)))) break;
          float over = textureLod(shape, p, log2(max(1., far * .012))).r - here - far * climb;
          open = min(open, smoothstep(far * .009 + 4., -far * .009 - 4., over));
          far *= 1.075;
        }
        // Hollows see less of the sky.
        float wide = textureLod(shape, at, 5.).r, hollow = clamp((wide - here) / 260., -.5, .5);
        result = vec4(open, 1. - .7 * smoothstep(-.1, .5, hollow), 0., 1.);
      }`, {shape: {value: this.shape.texture}, sun: world.uniforms.sun});
    Object.assign(world.uniforms, {mountainShape: {value: this.shape.texture}, mountainLight: {value: this.light.texture}});
    this.group = this.genRings(around, out);
  }
  build() {
    const {across} = this, {rough, home} = this.shaping.uniforms, heights = erode({across, cell: WIDE / across, rises});
    rough.value = Object.assign(new T.DataTexture(heights, across, across, T.RedFormat, T.FloatType), {needsUpdate: true});
    home.value = heights[(across / 2 | 0) * across + (across / 2 | 0)];
    this.shaping.draw(this.shape);
  }
  update() { this.shading.draw(this.light); }

  // Rings around the clearing that grow with distance.
  genRings(around, out) {
    const positions = [], index = [], wide = around / SLICES, group = new T.Group();
    for (let i = 0; i <= out; i++) for (let j = 0; j <= around; j++) positions.push(j / around, i / out, 0);
    for (let slice = 0; slice < SLICES; slice++) strips(wide, out, (j, i) => { const a = i * (around + 1) + slice * wide + j, b = a + around + 1; index.push(a, b, a + 1, a + 1, b, b + 1); });
    const geometry = new T.BufferGeometry();
    geometry.setAttribute('position', new T.Float32BufferAttribute(positions, 3));
    geometry.setIndex(index);
    const material = new T.ShaderMaterial({glslVersion: T.GLSL3, uniforms: this.world.uniforms, side: T.DoubleSide, vertexShader: vertexShader(this.world.land), fragmentShader});
    this.slices = Array.from({length: SLICES}, (_, slice) => {
      const mesh = genPiece(geometry, material, slice * wide * out * 6, wide * out * 6), corners = [];
      mesh.renderOrder = 9; // after all that hides them
      group.add(mesh);
      // The outer side bulges past the line between its corners, so they stand further out. No
      // ground rises or falls more steeply than this, seen from the clearing.
      for (const turn of [slice, slice + 1]) for (const far of [NEAR, NEAR * Math.exp(GROWS) * 1.02]) for (const steep of [-.8, .8]) corners.push(new T.Vector3(Math.cos(turn / SLICES * 2 * Math.PI) * far, steep * far, Math.sin(turn / SLICES * 2 * Math.PI) * far));
      return {mesh, corners};
    });
    return group;
  }
  look(view) { for (const {mesh, corners} of this.slices) mesh.visible = mayShow(view, corners); }
}

// How any shader finds the height of the land far from the clearing.
export const farLand = `
uniform sampler2D mountainShape;
vec2 mountainPlace(vec2 p) { return p / ${WIDE}. + .5; }
float beyond(vec2 p) { return smoothstep(70., 620., length(p)); }
float farHeight(vec2 p) { return mix(land(p), textureLod(mountainShape, mountainPlace(p), 0.).r, beyond(p)); }`;

const vertexShader = land => `${noise}
${land}
${farLand}
out vec3 place;
void main() {
  float angle = position.x * 6.2831853, far = ${NEAR}. * exp(position.y * ${GROWS}.);
  vec2 p = vec2(cos(angle), sin(angle)) * far;
  place = vec3(p.x, farHeight(p), p.y);
  gl_Position = projectionMatrix * viewMatrix * vec4(place, 1.);
}`;

const fragmentShader = `${noise}
${sky}
${shown}
in vec3 place; out vec4 result;
uniform sampler2D mountainShape, mountainLight;
void main() {
  layersAt(place.xz);
  float far = distance(cameraPosition, place), mapped = smoothstep(150., 620., length(place.xz));
  vec3 flat1 = normalize(cross(dFdx(place), dFdy(place)));
  if (flat1.y < 0.) flat1 = -flat1;
  vec2 uv = place.xz / ${WIDE}. + .5;
  vec4 shape = texture(mountainShape, uv), light = texture(mountainLight, uv);
  vec3 up = normalize(mix(flat1, normalize(vec3(-shape.y, 1., -shape.z)), mapped));
  // Snow stays where it isn't too steep. Bare rock is dark and stands in broken bands.
  float torn = layered(vec2(place.x + place.z * .6, place.y * 1.7) / 60., 4), snow = smoothstep(.44, .60, up.y + .26 * torn);
  vec3 ground = mix(mix(vec3(.060, .058, .062), vec3(.155, .140, .130), smoothstep(-.3, .4, torn)), vec3(.86, .89, .93), snow);
  // Forest covers the lower, gentler slopes.
  float forest = smoothstep(150., -120., place.y + 130. * layered(place.xz / 380., 3)) * smoothstep(.55, .80, up.y) * smoothstep(-.25, .15, layered(place.xz / 190. + 9., 3)) * mapped;
  float crowns = .5 + .5 * wave(place.xz / 7.) * smoothstep(5000., 1200., far);
  ground = mix(ground, mix(vec3(.030, .042, .045), vec3(.42, .46, .52), .20 + .35 * crowns), forest * .92);
  vec3 color = ground * (sunColor * max(0., dot(up, sun)) * mix(1., light.r, mapped) + skylightOn(up) * mix(1., light.g, mapped));
  // Mist lies in the valley. Each range is paler than the one before it.
  vec3 way = (place - cameraPosition) / far;
  float depth = exp(-max(0., place.y + 240.) * .0085), toward = max(0., dot(way, sun));
  vec3 mist = skyAt(normalize(vec3(way.x, .035 + max(0., way.y) * .5, way.z)));
  vec3 misty = mix(color, mist, 1. - exp(-far * (haze * haze * 1.2 + .000075 + .00008 * toward * toward + .00022 * depth)));
  // Close by, the ground fades like the trees that stand on it.
  color = mix(misty, throughAir(color, cameraPosition, place), smoothstep(700., 150., far));
  result = vec4(ringOn(color, place), 1.);
}`;
