// The breakdown, in order. The switches and the tour both read this list. Icons are drawn in a
// 24 x 24 box: first the plain strokes, then the highlighted ones.
export const flat = {
  key: 'flat', name: 'White floor', says: 'A flat plane and gray shade',
  icon: ['M2 16l10-5 10 5-10 5z', 'M7 7h10M9 4h6'],
};

export const layers = [
  {key: 'skylight', group: 'Shade and shape', name: 'Skylight', says: 'Light the shadows with the blue sky',
    icon: ['M2 20h20M5 20a7 7 0 0 1 14 0', 'M12 3v6M5 6l3 4.5M19 6l-3 4.5']},
  {key: 'drifts', group: 'Shade and shape', name: 'Snowdrifts', says: 'Shape the flat ground into soft mounds',
    icon: ['M2 19q5-8 9-8 2 0 4 4t7 4', 'M2 7h9a2 2 0 1 0-2-2M14 9h7']},
  {key: 'cover', group: 'Shade and shape', name: 'Accumulation', says: 'Add snow to anything that faces up',
    icon: ['M6 14l-2 6h16l-3-6', 'M4 14a3 3 0 0 1 2-5 6.5 6.5 0 0 1 11.5 0A3 3 0 0 1 20 14z']},
  {key: 'tracks', group: 'Shade and shape', name: 'Deformation', says: 'Press footprints and trails into the snow',
    icon: ['M2 11h3c1-2 2-2 2.5-1 .5 5 2 8 4.5 8s4-3 4.5-8c.5-1 1.5-1 2.5 1h3', 'M12 2v9M9 8l3 3 3-3']},
  {key: 'scatter', group: 'Surface', name: 'Subsurface scattering', says: 'Let light shine through the snow so it glows',
    icon: ['M2 10h4M10.5 10h4M19 10h3', 'M4 2l4 8 1.5 5 3 2.5 3-3.5 1.5-4 3-8']},
  {key: 'grain', group: 'Surface', name: 'Crystal grains', says: 'Cover the surface in tiny ice crystals',
    icon: ['M2 21h20M8 20l-3-2v-3l3-2 3 2v3z', 'M16 3v9M12 5.3l8 4.4M20 5.3l-8 4.4']},
  {key: 'sparkle', group: 'Surface', name: 'Glints', says: 'Make crystals sparkle in the sun',
    icon: ['M3 20l5-6 8 1 5 5z', 'M14 2q0 5-5 5 5 0 5 5 0-5 5-5-5 0-5-5z']},
  {key: 'powder', group: 'Air', name: 'Powder', says: 'Kick up a cloud of snow dust',
    icon: ['M2 20h20M8 20a4 4 0 0 1 8 0', 'M6 15Q5 10 2 8M18 15q1-5 4-7M9.5 12L8 5M14.5 12L16 5M12 10V3']},
  {key: 'flakes', group: 'Air', name: 'Snowfall', says: 'Drop flakes in different sizes and speeds',
    icon: ['M9 2v12M4 5l10 6M14 5L4 11', 'M19 7v6M16.5 8.5l5 3M21.5 8.5l-5 3M14 16v6M11.5 17.5l5 3M16.5 17.5l-5 3']},
  {key: 'stream', group: 'Air', name: 'Spindrift', says: 'Blow loose snow along the ground',
    icon: ['M2 20q7-6 12-6t8 6', 'M2 13q6-5 11-5h9M5 8q5-4 9-4h4M17 12h5']},
  {key: 'refill', group: 'Air', name: 'Refill', says: 'Fill the tracks with fresh snow',
    icon: ['M2 10h4q1 9 6 9t6-9h4', 'M12 2v3M7 5v2M17 5v2M8 13h8M9.5 16h5']},
  {key: 'halo', group: 'Air', name: 'Ice halo', says: 'Draw a ring around the sun',
    icon: ['M12 10a2 2 0 1 0 0 4 2 2 0 0 0 0-4z', 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18M1 12h3M20 12h3']},
];

// What a layer needs before it can show anything.
export const needs = {refill: 'tracks'};
