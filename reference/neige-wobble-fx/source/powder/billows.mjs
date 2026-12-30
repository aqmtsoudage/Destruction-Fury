import * as T from 'three';
import {Pass} from '../pass.mjs';

// Noise that fills space, drawn once into a small texture that tiles: a pile of soft balls in
// red, and a finer pile in green.
export function genBillows(renderer, size = 96) {
  const target = new T.WebGL3DRenderTarget(size, size, size, {format: T.RGBAFormat, type: T.UnsignedByteType, depthBuffer: false, minFilter: T.LinearFilter, magFilter: T.LinearFilter});
  target.texture.wrapS = target.texture.wrapT = target.texture.wrapR = T.RepeatWrapping;
  const slice = {value: 0}, pass = new Pass(renderer, shader, {slice});
  return {
    texture: target.texture,
    build() { for (let i = 0; i < size; i++) { slice.value = (i + .5) / size; pass.draw(target, i); } },
  };
}

const shader = `
in vec2 at; out vec4 result;
uniform float slice;
// Whole numbers in, three random ones out. Based on PCG3D by Mark Jarzynski and Marc Olano.
vec3 random(vec3 cell, float period) {
  uvec3 v = uvec3(ivec3(mod(cell, period))) + uvec3(uint(period) * 131u, 17u, 59u);
  v = v * 1664525u + 1013904223u;
  v += v.yzx * v.zxy;
  v ^= v >> 16u;
  v += v.yzx * v.zxy;
  return vec3(v >> 8u) / 16777216.;
}
// How near the closest of many scattered points is. Turned upside down it looks like a pile
// of soft balls. This is Steven Worley's noise.
float balls(vec3 p, float period) {
  p *= period;
  vec3 cell = floor(p), inside = p - cell;
  float nearest = 9.;
  for (int x = -1; x <= 1; x++) for (int y = -1; y <= 1; y++) for (int z = -1; z <= 1; z++) {
    vec3 step = vec3(x, y, z), d = step + random(cell + step, period) - inside;
    nearest = min(nearest, dot(d, d));
  }
  return 1. - min(1., sqrt(nearest));
}
void main() {
  vec3 p = vec3(at, slice);
  result = vec4(balls(p, 4.) * .55 + balls(p, 8.) * .28 + balls(p, 16.) * .17, balls(p, 8.) * .5 + balls(p, 16.) * .3 + balls(p, 32.) * .2, 0., 1.);
}`;
