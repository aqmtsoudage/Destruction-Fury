// Sons du jeu web (reference/web/index.html : crash, glassSnd, popSnd, horn, beep, musique...)
// rejoués hors ligne (OfflineAudioContext) pour en faire des fichiers WAV / OGG pour Godot.
// Chargé dans Chromium par render_sounds.js ; ne fait pas partie du jeu.
/* global OfflineAudioContext */
const rnd = (a, b) => a + Math.random() * (b - a);
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const mtof = n => 440 * Math.pow(2, (n - 69) / 12);
const chain = (...n) => { for (let i = 0; i < n.length - 1; i++) n[i].connect(n[i + 1]); return n[n.length - 1]; };
function distCurve(k) { const n = 2048, c = new Float32Array(n); for (let i = 0; i < n; i++) { const x = i * 2 / n - 1; c[i] = (1 + k) * x / (1 + k * Math.abs(x)); } return c; }

// Contexte hors ligne avec le bruit blanc et la réverbération du jeu web.
function ctx(dur, ch = 1, sr = 22050) {
  const C = new OfflineAudioContext(ch, Math.ceil(dur * sr), sr);
  const buf = C.createBuffer(1, C.sampleRate * 2, C.sampleRate), nd = buf.getChannelData(0);
  for (let i = 0; i < nd.length; i++) nd[i] = Math.random() * 2 - 1;
  const len = Math.floor(C.sampleRate * 1.8), ir = C.createBuffer(2, len, C.sampleRate);
  for (let c = 0; c < 2; c++) { const d = ir.getChannelData(c); for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / len, 3) * Math.min(1, i / (C.sampleRate * .012)); }
  const rev = C.createConvolver(); rev.buffer = ir; const rg = C.createGain(); rg.gain.value = .3; chain(rev, rg, C.destination);
  return { C, noise: buf, rev, out: C.destination };
}
function nb(A, t, d, type, f, Q, v, dest) {
  const C = A.C, s = C.createBufferSource(); s.buffer = A.noise; const fl = C.createBiquadFilter(); fl.type = type; fl.frequency.value = f; fl.Q.value = Q;
  const g = C.createGain(); g.gain.setValueAtTime(Math.max(v, .0001), t); g.gain.exponentialRampToValueAtTime(.0001, t + d); chain(s, fl, g, dest); s.start(t, Math.random() * 1.5); s.stop(t + d + .03);
}
// sfxOut sans position : volume v, envoi vers la réverbération rev.
function sfxOut(A, v, rev) { const C = A.C, o = C.createGain(); o.gain.value = v; o.connect(A.out); if (rev) { const r = C.createGain(); r.gain.value = rev; o.connect(r); r.connect(A.rev); } return o; }

const SFX = {
  crash(A, I0, heavy) {
    const C = A.C, t = .01, I = clamp(I0 / 13, 0, 1.15), out = sfxOut(A, .18 + .82 * Math.min(I, 1), .5 + I * .5);
    const o = C.createOscillator(); o.frequency.setValueAtTime(heavy ? 75 : 115, t); o.frequency.exponentialRampToValueAtTime(32, t + .28); const og = C.createGain(); og.gain.setValueAtTime(.0001, t); og.gain.exponentialRampToValueAtTime(1.2, t + .005); og.gain.exponentialRampToValueAtTime(.0001, t + .32 + I * .25); chain(o, og, out); o.start(t); o.stop(t + .7);
    nb(A, t, .16 + I * .35, 'lowpass', 1300, .7, .85, out);
    const n = 2 + Math.floor(I * 6); for (let i = 0; i < n; i++) nb(A, t + Math.pow(Math.random(), 1.7) * (.04 + I * .38), rnd(.02, .08), 'bandpass', rnd(500, 4200), rnd(.8, 3.5), rnd(.25, .8), out);
    const f0 = heavy ? rnd(95, 170) : rnd(170, 340);
    [1, 2.76, 5.4, 8.93].forEach((r, i) => { const ro = C.createOscillator(); ro.frequency.value = f0 * r * rnd(.98, 1.02); const rg = C.createGain(), a = Math.max(.0002, .16 * I / (i + 1)), d = .35 + I * .7 - i * .06; rg.gain.setValueAtTime(.0001, t); rg.gain.exponentialRampToValueAtTime(a, t + .004); rg.gain.exponentialRampToValueAtTime(.0001, t + d); chain(ro, rg, out); ro.start(t); ro.stop(t + d + .05); });
  },
  glass(A) {
    const C = A.C, t = .01, out = sfxOut(A, .7, .6);
    for (let i = 0; i < 16; i++) { const st = t + Math.random() * .4; nb(A, st, rnd(.03, .09), 'bandpass', rnd(3500, 9000), 6, rnd(.3, .8), out); if (i % 3 === 0) { const o = C.createOscillator(); o.frequency.value = rnd(2500, 6500); const g = C.createGain(); g.gain.setValueAtTime(.08, st); g.gain.exponentialRampToValueAtTime(.0001, st + rnd(.1, .3)); chain(o, g, out); o.start(st); o.stop(st + .35); } }
  },
  pop(A) {
    const C = A.C, t = .01, out = sfxOut(A, .55, .4), k = 2 + Math.floor(Math.random() * 3);
    for (let i = 0; i < k; i++) { const st = t + i * rnd(.06, .13); nb(A, st, .05, 'lowpass', rnd(500, 900), 1, 1, out); const o = C.createOscillator(); o.frequency.setValueAtTime(70, st); o.frequency.exponentialRampToValueAtTime(35, st + .06); const g = C.createGain(); g.gain.setValueAtTime(.6, st); g.gain.exponentialRampToValueAtTime(.0001, st + .08); chain(o, g, out); o.start(st); o.stop(st + .1); }
  },
  shift(A) { nb(A, .01, .05, 'lowpass', 300, 1, .35, A.out); },
  beep(A, fr) { const C = A.C, t = .01, o = C.createOscillator(), g = C.createGain(); o.type = 'square'; o.frequency.value = fr; g.gain.setValueAtTime(.12, t); g.gain.exponentialRampToValueAtTime(.0001, t + .18); chain(o, g, A.out); o.start(t); o.stop(t + .2); },
  horn(A) {
    const C = A.C, t = .01, g = C.createGain(); g.gain.setValueAtTime(.0001, t); g.gain.exponentialRampToValueAtTime(.3, t + .03); g.gain.setValueAtTime(.3, t + .8); g.gain.exponentialRampToValueAtTime(.0001, t + 1.15);
    const f = C.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 2300; g.connect(f); f.connect(A.out); f.connect(A.rev);
    [233, 294, 349].forEach(fr => { const o = C.createOscillator(); o.type = 'sawtooth'; o.frequency.value = fr; o.connect(g); o.start(t); o.stop(t + 1.2); });
  },
  thunder(A) { nb(A, .01, 2.4, 'lowpass', 85, .7, .9, A.out); nb(A, .01, .5, 'lowpass', 420, .7, .5, A.out); },
  boom(A) { const out = sfxOut(A, 1, .8); nb(A, .01, 1.3, 'lowpass', 140, .7, 1, out); nb(A, .01, .4, 'lowpass', 900, .7, .6, out); },
  flame(A) { nb(A, .01, 3.4, 'bandpass', 700, .5, .35, sfxOut(A, 1, .3)); },
  toss(A) { nb(A, .01, .25, 'bandpass', 1800, 1, .25, sfxOut(A, .8, .2)); },
  launch(A) { const out = sfxOut(A, 1, .35); nb(A, .01, 1.2, 'bandpass', 520, .7, .55, out); nb(A, .01, .35, 'highpass', 2400, .6, .3, out); nb(A, .01, .18, 'lowpass', 260, .8, .6, out); },
  splash(A) { nb(A, .01, .35, 'highpass', 2200, .7, .3, sfxOut(A, .8, .3)); },
  // glace du lac (Alaska) : claquement sec, puis l'onde qui file dans la glace en descendant (iceCrk du jeu web)
  ice_crack(A) {
    const C = A.C, out = sfxOut(A, .9, .9); nb(A, .01, .03, 'highpass', 3000, .7, .9, out); nb(A, .012, .09, 'bandpass', 1300, 1.2, .8, out);
    [[.015, 2600, 210, .22, .3], [.06, 1900, 160, .3, .2], [.13, 3200, 260, .16, .12]].forEach(([t, f0, f1, d, v]) => { const o = C.createOscillator(), g = C.createGain(); o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(f1, t + d); g.gain.setValueAtTime(v, t); g.gain.exponentialRampToValueAtTime(.0001, t + d); chain(o, g, out); o.start(t); o.stop(t + d + .02); });
  },
  // la glace cède : coup sourd, plaques qui se brisent, gerbe d'eau (iceBrk du jeu web)
  ice_break(A) {
    const C = A.C, out = sfxOut(A, 1, .7), o = C.createOscillator(), g = C.createGain(); o.frequency.setValueAtTime(105, .01); o.frequency.exponentialRampToValueAtTime(34, .5); g.gain.setValueAtTime(.9, .01); g.gain.exponentialRampToValueAtTime(.0001, .6); chain(o, g, out); o.start(.01); o.stop(.62);
    for (let i = 0; i < 14; i++) nb(A, .01 + Math.pow(i / 14, 1.5) * .7, rnd(.03, .09), 'bandpass', rnd(700, 4200), rnd(1.5, 5), rnd(.35, .9), out);
    nb(A, .1, 1.5, 'lowpass', 900, .5, .55, out); nb(A, .14, 1.1, 'highpass', 1700, .6, .4, out);
  },
  // Pacific Fury : sirène d'alerte au tsunami (tsuSiren du jeu web), deux montées de 3,6 s.
  siren(A) {
    const C = A.C, t = .01, g = C.createGain(), f = C.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 1700;
    g.gain.setValueAtTime(.0001, t); g.gain.exponentialRampToValueAtTime(.17, t + .4); g.gain.setValueAtTime(.17, t + 6.4); g.gain.exponentialRampToValueAtTime(.0001, t + 7.2);
    g.connect(f); f.connect(A.out); f.connect(A.rev);
    [1, 1.5].forEach((m, i) => { const o = C.createOscillator(); o.type = i ? 'triangle' : 'sawtooth'; o.frequency.setValueAtTime(330 * m, t); for (let k = 0; k < 2; k++) { o.frequency.exponentialRampToValueAtTime(620 * m, t + k * 3.6 + 1.5); o.frequency.exponentialRampToValueAtTime(330 * m, t + k * 3.6 + 3.6); } o.connect(g); o.start(t); o.stop(t + 7.3); });
  },
  // Pacific Fury : la vague déferle (tsuRoar du jeu web) : grondement, eau qui roule, écume.
  wave(A) {
    const C = A.C, t = .01;
    [['lowpass', 150, 1, 4.6], ['bandpass', 620, .45, 3.2], ['highpass', 2300, .2, 2.4]].forEach(([ty, f, v, d]) => { const s = C.createBufferSource(), fl = C.createBiquadFilter(), g = C.createGain(); s.buffer = A.noise; s.loop = true; fl.type = ty; fl.frequency.value = f; fl.Q.value = .7; g.gain.setValueAtTime(.0001, t); g.gain.exponentialRampToValueAtTime(v, t + .25); g.gain.exponentialRampToValueAtTime(.0001, t + d); chain(s, fl, g, A.out); s.start(t, Math.random()); s.stop(t + d + .05); });
  },
};

// Bruits en boucle (dérapage, roulement, frottement, vent, public, pluie), à gain 1.
const LOOPS = {
  skid: ['bandpass', 1250, 2.4], squeal: ['bandpass', 380, 1.5], roll: ['lowpass', 240, .8], scrape: ['bandpass', 2700, 4],
  wind: ['lowpass', 520, .6], crowd: ['bandpass', 760, .5], crowd2: ['lowpass', 330, .7], rain: ['highpass', 1100, .7],
};

async function render(A) { const b = await A.C.startRendering(); const out = []; for (let c = 0; c < b.numberOfChannels; c++) out.push(Array.from(b.getChannelData(c))); return { sr: b.sampleRate, ch: out }; }

window.renderSfx = async (name, ...args) => { const A = ctx(name === 'siren' ? 7.6 : name === 'wave' ? 5 : name === 'flame' ? 4 : name === 'thunder' ? 2.8 : 2.4); SFX[name](A, ...args); return render(A); };

window.renderLoop = async (name) => {
  const L = 3, X = .5, A = ctx(L + X), [type, f, Q] = LOOPS[name], C = A.C;
  const s = C.createBufferSource(); s.buffer = A.noise; s.loop = true; const fl = C.createBiquadFilter(); fl.type = type; fl.frequency.value = f; fl.Q.value = Q;
  chain(s, fl, A.out); s.start(0);
  const r = await render(A), x = r.ch[0], n = Math.round(L * r.sr), nx = Math.round(X * r.sr), y = x.slice(0, n);
  for (let i = 0; i < nx; i++) { const k = i / nx; y[i] = x[i] * Math.sqrt(k) + x[i + n] * Math.sqrt(1 - k); }
  return { sr: r.sr, ch: [y] };
};

// ---------------------------------------------------------------- musique (rock du jeu web)
window.renderMusic = async () => {
  const BPM = 104, SP = 60 / BPM / 4, MUSV = .34;
  const steps = 576 + 512, dur = steps * SP + 3, sr = 44100;
  const C = new OfflineAudioContext(2, Math.ceil(dur * sr), sr), A = ctx(0.01, 1, sr);
  A.C = C; { const buf = C.createBuffer(1, sr * 2, sr), nd = buf.getChannelData(0); for (let i = 0; i < nd.length; i++) nd[i] = Math.random() * 2 - 1; A.noise = buf; }
  const g = v => { const x = C.createGain(); x.gain.value = v; return x; };
  const lim = C.createDynamicsCompressor(); lim.threshold.value = -3; lim.knee.value = 2; lim.ratio.value = 16; lim.attack.value = .002; lim.release.value = .12; lim.connect(C.destination);
  const AU = { mus: g(MUSV) }; AU.mus.connect(lim);
  AU.drum = g(.8); AU.drum.connect(AU.mus);
  AU.bassIn = g(1); { const bd = C.createWaveShaper(); bd.curve = distCurve(2.5); const bl = C.createBiquadFilter(); bl.type = 'lowpass'; bl.frequency.value = 1100; chain(AU.bassIn, bd, bl, g(.42), AU.mus); }
  AU.gtrIn = g(2.6); { const hp = C.createBiquadFilter(); hp.type = 'highpass'; hp.frequency.value = 100; const d = C.createWaveShaper(); d.curve = distCurve(90); d.oversample = '4x'; const cab = C.createBiquadFilter(); cab.type = 'lowpass'; cab.frequency.value = 3300; cab.Q.value = .9; const mid = C.createBiquadFilter(); mid.type = 'peaking'; mid.frequency.value = 600; mid.Q.value = .9; mid.gain.value = -5; const pr = C.createBiquadFilter(); pr.type = 'peaking'; pr.frequency.value = 2100; pr.gain.value = 4; const go = g(.1); chain(AU.gtrIn, hp, d, cab, mid, pr, go);
    const pl = C.createStereoPanner(); pl.pan.value = -.6; const pR = C.createStereoPanner(); pR.pan.value = .6; const dl = C.createDelay(.1); dl.delayTime.value = .017; chain(go, pl, AU.mus); chain(go, dl, pR, AU.mus); }
  AU.leadIn = g(1); { const d = C.createWaveShaper(); d.curve = distCurve(18); const l = C.createBiquadFilter(); l.type = 'lowpass'; l.frequency.value = 2800; const o = g(.07); const dl = C.createDelay(1); dl.delayTime.value = .43; const fb = g(.3); chain(AU.leadIn, d, l, o, AU.mus); o.connect(dl); chain(dl, fb, dl); fb.connect(AU.mus); }
  AU.arpIn = g(1); { const l = C.createBiquadFilter(); l.type = 'lowpass'; l.frequency.value = 2400; const o = g(.12); const dl = C.createDelay(1); dl.delayTime.value = 60 / BPM * .75; const fb = g(.38); chain(AU.arpIn, l, o, AU.mus); o.connect(dl); chain(dl, fb, dl); fb.connect(AU.mus); }

  const SONG = ['I', 'V', 'V', 'C', 'C', 'B', 'V', 'C', 'C'];
  const DR = { I: { k: [0, 8, 11], s: [4, 12], h: [0, 2, 4, 6, 8, 10, 12, 14] }, V: { k: [0, 3, 8, 10, 11], s: [4, 12], g: [7, 15], h: [0, 2, 4, 6, 8, 10, 12, 14], o: [14] }, C: { k: [0, 2, 8, 10], s: [4, 12], h: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15], o: [6, 14] }, B: { k: [0, 11], s: [8], h: [0, 4, 8, 12] } };
  const RIFF = [[0, 28, 3], [3, 40, 1], [4, 28, 2], [6, 38, 1], [7, 40, 1], [8, 31, 2], [10, 33, 2], [12, 28, 2], [14, 35, 1], [15, 38, 1], [16, 28, 3], [19, 40, 1], [20, 28, 2], [22, 31, 2], [24, 33, 3], [27, 35, 1], [28, 38, 2], [30, 36, 1], [31, 35, 1]];
  const CROOT = [28, 36, 31, 38], CRHY = [[0, 3], [3, 3], [6, 4], [10, 2], [12, 2], [14, 2]];
  const LEAD = [[[0, 71, 6], [6, 69, 2], [8, 67, 4], [12, 66, 4]], [[0, 67, 6], [6, 64, 2], [8, 67, 8]], [[0, 74, 6], [6, 71, 2], [8, 74, 4], [12, 76, 4]], [[0, 78, 8], [8, 76, 4], [12, 74, 4]]];
  const ARP = [[52, 55, 59, 64, 59, 55, 59, 55], [48, 52, 55, 60, 55, 52, 55, 52]];
  function kick(t, v) { const o = C.createOscillator(); o.frequency.setValueAtTime(160, t); o.frequency.exponentialRampToValueAtTime(46, t + .11); const gg = C.createGain(); gg.gain.setValueAtTime(v, t); gg.gain.exponentialRampToValueAtTime(.0001, t + .38); chain(o, gg, AU.drum); o.start(t); o.stop(t + .4); nb(A, t, .012, 'highpass', 2500, 1, v * .35, AU.drum); }
  function snare(t, v) { nb(A, t, .2, 'bandpass', 1900, .7, v * .9, AU.drum); nb(A, t, .12, 'highpass', 5000, .5, v * .3, AU.drum); const o = C.createOscillator(); o.type = 'triangle'; o.frequency.setValueAtTime(195, t); o.frequency.exponentialRampToValueAtTime(160, t + .08); const gg = C.createGain(); gg.gain.setValueAtTime(v * .5, t); gg.gain.exponentialRampToValueAtTime(.0001, t + .11); chain(o, gg, AU.drum); o.start(t); o.stop(t + .13); }
  function hat(t, v, open) { nb(A, t, open ? .28 : .045, 'highpass', 7500, .7, v * .5, AU.drum); }
  function cym(t) { nb(A, t, 1.8, 'highpass', 5200, .5, .45, AU.drum); nb(A, t, 1.2, 'bandpass', 8000, 1, .25, AU.drum); }
  function bass(t, n, d) { const f = mtof(n), o = C.createOscillator(); o.type = 'sawtooth'; o.frequency.value = f; const s = C.createOscillator(); s.frequency.value = f; const lp = C.createBiquadFilter(); lp.type = 'lowpass'; lp.Q.value = 2; lp.frequency.setValueAtTime(1500, t); lp.frequency.exponentialRampToValueAtTime(380, t + Math.min(d, .25)); const gg = C.createGain(); gg.gain.setValueAtTime(.0001, t); gg.gain.linearRampToValueAtTime(.9, t + .008); gg.gain.linearRampToValueAtTime(.7, t + d * .9); gg.gain.exponentialRampToValueAtTime(.0001, t + d + .05); o.connect(lp); lp.connect(gg); s.connect(gg); gg.connect(AU.bassIn); o.start(t); s.start(t); o.stop(t + d + .1); s.stop(t + d + .1); }
  function gtr(t, root, d, mute, v) { const gg = C.createGain(); gg.gain.setValueAtTime(.0001, t); gg.gain.linearRampToValueAtTime(v, t + .005); if (mute) gg.gain.exponentialRampToValueAtTime(.0001, t + Math.min(d, .15)); else { gg.gain.linearRampToValueAtTime(v * .85, t + d * .85); gg.gain.exponentialRampToValueAtTime(.0001, t + d + .08); }
    if (mute) { const f = C.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 650; gg.connect(f); f.connect(AU.gtrIn); } else gg.connect(AU.gtrIn);
    for (const iv of [0, 7, 12]) for (const dt of [-7, 7]) { const o = C.createOscillator(); o.type = 'sawtooth'; o.frequency.value = mtof(root + iv); o.detune.value = dt + rnd(-3, 3); o.connect(gg); o.start(t); o.stop(t + d + .15); } }
  function lead(t, n, d) { const f = mtof(n), o = C.createOscillator(), o2 = C.createOscillator(); o.type = 'sawtooth'; o2.type = 'square'; o.frequency.value = f; o2.frequency.value = f * 1.003; const lfo = C.createOscillator(); lfo.frequency.value = 5.6; const lg = C.createGain(); lg.gain.setValueAtTime(0, t); lg.gain.linearRampToValueAtTime(f * .012, t + Math.min(.4, d * .6)); lfo.connect(lg); lg.connect(o.frequency); lg.connect(o2.frequency);
    const gg = C.createGain(); gg.gain.setValueAtTime(.0001, t); gg.gain.linearRampToValueAtTime(.5, t + .02); gg.gain.linearRampToValueAtTime(.42, t + d * .9); gg.gain.exponentialRampToValueAtTime(.0001, t + d + .12); o.connect(gg); o2.connect(gg); gg.connect(AU.leadIn); [o, o2, lfo].forEach(x => { x.start(t); x.stop(t + d + .2); }); }
  function arp(t, n, d) { const o = C.createOscillator(), o2 = C.createOscillator(); o.type = 'triangle'; o2.type = 'sine'; o.frequency.value = mtof(n); o2.frequency.value = mtof(n + 12); const gg = C.createGain(); gg.gain.setValueAtTime(.0001, t); gg.gain.exponentialRampToValueAtTime(.6, t + .004); gg.gain.exponentialRampToValueAtTime(.0001, t + d * 1.6); o.connect(gg); o2.connect(gg); gg.connect(AU.arpIn); o.start(t); o2.start(t); o.stop(t + d * 1.7); o2.stop(t + d * 1.7); }
  function musStep(s, t) { const bar = Math.floor(s / 16), st = s % 16, si = Math.floor(bar / 4), sec = SONG[si < SONG.length ? si : 1 + (si - 1) % (SONG.length - 1)], bs = bar % 4, D = DR[sec], fill = bs === 3 && st >= 12 && sec !== 'B';
    if (D.k.includes(st)) kick(t, st === 0 ? 1 : .85);
    if (fill) snare(t, .45 + (st - 12) * .16); else { if (D.s.includes(st)) snare(t, 1); if (D.g && D.g.includes(st)) snare(t, .22); }
    if (D.h.includes(st)) hat(t, st % 4 === 0 ? .5 : .3, D.o && D.o.includes(st));
    if (bs === 0 && st === 0 && sec !== 'B' && si > 0) cym(t);
    if (sec === 'V' || sec === 'I') { const rs = (bar % 2) * 16 + st; for (const [p, n, l] of RIFF) if (p === rs) { if (sec === 'V') bass(t, n, l * SP); gtr(t, n + 12, l * SP, l < 2, sec === 'I' ? .5 : .6); } }
    else if (sec === 'C') { const root = CROOT[bs]; for (const [p, l] of CRHY) if (p === st) gtr(t, root + 12, l * SP, false, .7); if (st % 2 === 0) bass(t, root + (st === 6 || st === 14 ? 12 : 0), SP * 1.8); for (const [p, n, l] of LEAD[bs]) if (p === st) lead(t, n, l * SP); }
    else { if (st === 0 && bs % 2 === 0) bass(t, bs < 2 ? 28 : 36, SP * 31); if (st % 2 === 0) arp(t, ARP[bs < 2 ? 0 : 1][(st / 2) % 8], SP * 2); } }
  for (let s = 0; s < steps; s++) musStep(s, s * SP + .05);
  const b = await C.startRendering();
  // Intro (4 mesures) puis le corps du morceau pris au 2e passage : la boucle se raccorde sans coupure.
  const i0 = Math.round((64 * SP + .05) * sr), b0 = Math.round((576 * SP + .05) * sr), bl = Math.round(512 * SP * sr), out = [];
  for (let c = 0; c < 2; c++) { const d = b.getChannelData(c), y = new Float32Array(i0 + bl); y.set(d.subarray(0, i0), 0); y.set(d.subarray(b0, b0 + bl), i0); out.push(Array.from(y)); }
  return { sr, ch: out, loop: i0 / sr };
};
