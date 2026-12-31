import {seeded} from '../random.mjs';

// Mountains grown the way real ones are: the ground rises slowly while rivers cut into it.
// Water runs from every spot to its lowest neighbour, and the more water passes, the deeper
// it cuts. A few dozen rounds leave sharp ridges with valleys that branch like trees.
//
// This solves the rivers' cutting from the sea upward, which stays stable at any step size.
// The method is from Jean Braun and Sean Willett, "A very efficient O(n), implicit and
// parallel method to solve the stream power equation" (2013).
export function erode({across, cell, rises, rounds = 80, cuts = .0085, seed = 3}) {
  const count = across * across, random = seeded(seed), heights = new Float32Array(count), lift = new Float32Array(count);
  const next = new Int32Array(count), order = new Int32Array(count), water = new Float32Array(count), gap = new Float32Array(count);
  const first = new Int32Array(count + 1), givers = new Int32Array(count), filled = new Int32Array(count);
  const steps = [1, -1, across, -across, across + 1, across - 1, -across + 1, -across - 1], long = steps.map((_, i) => cell * (i < 4 ? 1 : Math.SQRT2));
  for (let j = 0; j < across; j++) for (let i = 0; i < across; i++) {
    const k = j * across + i, edge = Math.min(i, j, across - 1 - i, across - 1 - j);
    lift[k] = edge < 1 ? 0 : rises((i / (across - 1) - .5) * across * cell, (j / (across - 1) - .5) * across * cell);
    heights[k] = edge < 1 ? 0 : random() * 20;
  }
  for (let round = 0; round < rounds; round++) {
    // Where does the water go from here?
    for (let k = 0; k < count; k++) {
      const i = k % across, j = (k / across) | 0;
      next[k] = k;
      if (i < 1 || j < 1 || i > across - 2 || j > across - 2) continue;
      let steepest = 0;
      for (let s = 0; s < 8; s++) {
        const slope = (heights[k] - heights[k + steps[s]]) / long[s];
        if (slope > steepest) { steepest = slope; next[k] = k + steps[s]; gap[k] = long[s]; }
      }
    }
    // List every spot after the one it drains into.
    first.fill(0);
    for (let k = 0; k < count; k++) if (next[k] !== k) first[next[k] + 1]++;
    for (let k = 0; k < count; k++) first[k + 1] += first[k];
    filled.set(first.subarray(0, count));
    for (let k = 0; k < count; k++) if (next[k] !== k) givers[filled[next[k]]++] = k;
    let end = 0;
    for (let k = 0; k < count; k++) if (next[k] === k) order[end++] = k;
    for (let at = 0; at < end; at++) for (let g = first[order[at]]; g < first[order[at] + 1]; g++) order[end++] = givers[g];
    // Rain adds up on the way down, and the rivers cut on the way back up.
    water.fill(cell * cell);
    for (let at = end - 1; at >= 0; at--) { const k = order[at]; if (next[k] !== k) water[next[k]] += water[k]; }
    for (let at = 0; at < end; at++) {
      const k = order[at], to = next[k];
      heights[k] += lift[k];
      if (to === k) continue;
      const cut = cuts * Math.sqrt(water[k]) / gap[k] * 10;
      heights[k] = (heights[k] + cut * heights[to]) / (1 + cut);
      // Rock steeper than this falls.
      heights[k] = Math.min(heights[k], heights[to] + gap[k] * 1.15);
    }
  }
  return heights;
}
