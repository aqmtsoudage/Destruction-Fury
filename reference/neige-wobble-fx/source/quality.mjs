// Where each setting spends its time. `phone` uses a quarter of the cells and far fewer
// particles, trees and corners.
//
//   pixels        the most the picture has
//   cells, wide   the map of the clearing and the map of everything around it, in cells across
//   light         the light on the clearing's map
//   shade         the depth picture taken from the sun
//   across        the grid that draws the ground
//   sparkle       squares across each set of glints
//   stars         how many crystals near the lens, and the metres from one to the next
//   grains, clumps, flakes, blown, veils   thrown snow, falling snow and drifting snow
//   bough, boughs   corners across the snow on a bough, and how many boughs, where 1 is plenty
//   samples, taps   smoothing of edges, and spots looked at to blur what's out of focus
//   mountains     cells of the height map and its shade, then corners across the near part, and
//                 around and outward in the far part
//   forest        trees far away, and the height of their photographs in pixels
//   cloud         the box of air: size of a cell and of the box in metres, rounds that settle the
//                 pressure, most pushes at once, steps along a line of sight, and the share of the
//                 picture's size it's drawn at
export const qualities = {
  full: {
    pixels: 2.3e6, cells: 2048, light: 1024, wide: 1024, shade: 4096, across: 400, sparkle: 320, stars: {count: 150000, room: .0023}, grains: 140000, clumps: 6000, flakes: 60000, blown: 200000, veils: 800, bough: 40, boughs: 1, samples: 4, taps: 40,
    mountains: {cells: 2048, shade: 640, across: 420, around: 1400, out: 260}, forest: {count: 9000, tall: 768}, cloud: {cell: .055, size: [6.6, 2.8, 6.6], rounds: 12, most: 64, steps: 44, share: .5},
  },
  phone: {
    pixels: 7.5e5, cells: 1024, light: 512, wide: 512, shade: 2048, across: 192, sparkle: 130, stars: {count: 7000, room: .0050}, grains: 26000, clumps: 1500, flakes: 9000, blown: 22000, veils: 260, bough: 24, boughs: .8, samples: 2, taps: 32,
    mountains: {cells: 1024, shade: 320, across: 256, around: 700, out: 140}, forest: {count: 1600, tall: 512}, cloud: {cell: .10, size: [6.4, 2.6, 6.4], rounds: 6, most: 28, steps: 26, share: .34},
  },
};
