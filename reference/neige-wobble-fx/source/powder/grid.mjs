import * as T from 'three';
import {genTarget} from '../pass.mjs';

// A box of air cut into small cubes, or cells. Each cell holds up to four numbers, such as a
// velocity or an amount of powder.
//
// WebGL 2 can't write to a whole 3D texture in one draw, so every horizontal slice of the box
// gets its own tile on a flat sheet. One draw fills the sheet.
export class Grid {
  constructor(size, cell) {
    const cells = size.clone().divideScalar(cell).round(), across = Math.ceil(Math.sqrt(cells.y * cells.z / cells.x)), tiles = new T.Vector2(across, Math.ceil(cells.y / across));
    this.size = cells.clone().multiplyScalar(cell);
    // Every shader that reads the grid shares these.
    this.uniforms = {
      gridCorner: {value: new T.Vector3()}, gridSize: {value: this.size}, cellSize: {value: cell},
      cells: {value: cells}, tiles: {value: tiles}, sheetSize: {value: new T.Vector2(cells.x * tiles.x, cells.z * tiles.y)},
    };
  }
  sheet(format = T.RGBAFormat) {
    const {x, y} = this.uniforms.sheetSize.value;
    return genTarget(x, y, {format});
  }
}

// Positions inside the grid are measured in cells, with the first cell's middle at 0.5. Reads
// outside the box return its nearest cell.
export const gridReads = `
uniform vec3 gridCorner, gridSize, cells;
uniform vec2 tiles, sheetSize;
uniform float cellSize;
vec3 toCells(vec3 p) { return (p - gridCorner) / cellSize; }
vec3 toWorld(vec3 cell) { return gridCorner + cell * cellSize; }
vec2 tileOf(float slice) { return vec2(mod(slice, tiles.x), floor(slice / tiles.x)); }
bool inGrid(vec3 cell) { return all(greaterThan(cell, vec3(0.))) && all(lessThan(cell, cells)); }
// One cell, unblended.
vec4 cellAt(sampler2D sheet, vec3 p) {
  p = clamp(floor(p), vec3(0.), cells - 1.);
  return texelFetch(sheet, ivec2(tileOf(p.y) * cells.xz + p.xz), 0);
}
// A blend of the eight cells around a point. The texture unit blends four of them on each of
// the two nearest slices.
vec4 blendAt(sampler2D sheet, vec3 p) {
  vec2 across = clamp(p.xz, vec2(.5), cells.xz - .5);
  float height = clamp(p.y - .5, 0., cells.y - 1.), slice = min(floor(height), cells.y - 2.);
  vec4 below = textureLod(sheet, (tileOf(slice) * cells.xz + across) / sheetSize, 0.), above = textureLod(sheet, (tileOf(slice + 1.) * cells.xz + across) / sheetSize, 0.);
  return mix(below, above, height - slice);
}`;

// Shaders that fill a sheet start with the cell each pixel stands for.
export const gridWrites = `
out vec4 result;
vec3 thisCell() {
  vec2 tile = floor(gl_FragCoord.xy / cells.xz);
  return vec3(gl_FragCoord.x - tile.x * cells.x, tile.x + tile.y * tiles.x + .5, gl_FragCoord.y - tile.y * cells.z);
}`;
