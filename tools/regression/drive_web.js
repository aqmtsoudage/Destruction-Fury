#!/usr/bin/env node
// Conduite des véhicules du jeu web : données réelles complètes, puis banc sur sol plat (pendant de drive.gd).
// node tools/regression/drive_web.js [ids=ht,mv|all] [out=/tmp/drive_web.json] [html=docs/index.html]
//   out : mesures à donner à drive.gd (web=…) pour comparer les deux versions.
// La vraie physique du jeu (Car.step et Car.vert, la loi de conduite et TYPES) est lue dans docs/index.html et jouée sans navigateur.
// Mesures : 0-30, 0-50 et 0-50 dans la boue (s), 0-25 en marche arrière (s), arrêt depuis 50 km/h (m),
// cap pris (°) et dérive maximale (°) sur terre, lancé à 40 km/h, volant à 0,7 et plein gaz pendant 1,5 s.
// Code de sortie 1 si une donnée manque ou si une transmission perd son caractère.
'use strict';
const fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, '..', '..');
const A = Object.fromEntries(process.argv.slice(2).map(a => { const i = a.indexOf('='); return [a.slice(0, i), a.slice(i + 1)]; }));
const src = fs.readFileSync(A.html || path.join(ROOT, 'docs', 'index.html'), 'utf8');

const at = a => { const i = src.indexOf(a); if (i < 0) throw Error('introuvable dans docs/index.html : ' + a); return i; };
const line = a => { const i = at(a); return src.slice(i, src.indexOf('\n', i)); };
const upTo = (a, b) => { const i = at(a); return src.slice(i, src.indexOf(b, i) + b.length); };
/* corps d'une méthode : jusqu'à son accolade fermante, chaînes et commentaires sautés */
function method(a) {
  let i = at(a), k = src.indexOf('{', i), d = 0, q = '';
  for (; k < src.length; k++) {
    const c = src[k], n = src[k + 1];
    if (q) { if (q === '/*') { if (c === '*' && n === '/') { q = ''; k++; } } else if (q === '//') { if (c === '\n') q = ''; } else if (c === '\\') k++; else if (c === q) q = ''; continue; }
    if (c === '/' && (n === '*' || n === '/')) { q = c + n; k++; continue; }
    if (c === "'" || c === '"' || c === '`') { q = c; continue; }
    if (c === '{') d++; else if (c === '}' && !--d) return src.slice(i, k + 1);
  }
}
/* demi-voies des modèles (VD.wx du jeu) */
const META = (() => { const m = fs.readFileSync(path.join(ROOT, 'assets', 'vehicles', 'vehicles_meta.gd'), 'utf8'); return JSON.parse(m.slice(m.indexOf('{'), m.lastIndexOf('}') + 1)); })();
const P = new Function('META', `
 ${line('const clamp=(v,a,b)=>')}
 const G=9.81,H=1/120,HQ=1,state='play',TRIPK=.3,NW={pud:[]},WX={wet:0},S={mud:0,tar:1},A11=false;let simT=0;
 ${line('const smooth=')}
 ${line('const wrapA=')}
 ${upTo('const ICEK=', ';')}
 const mudAt=()=>S.mud,tarAt=()=>S.tar,iceAt=()=>0/* sol plat sans glace (Alaska : alaska_web.js) */,gWh=()=>0,shiftSnd=()=>{},popSnd=()=>{},splash=()=>{},sparks=()=>{};
 ${upTo('const TYPES={', '\n};')}const RAW=JSON.parse(JSON.stringify(TYPES));
 ${line('const VSC=')}
 ${upTo('const PWK=', '\n/* part du couple')} */
 ${line('const engT=')}
 ${line('const DRV={')}
 ${line('const TFK=[')}
 for(const k in TYPES)TYPES[k].id=k;
 class Car{constructor(id){const T=this.T=TYPES[id];
 ${line('  this.L=T.L;this.W=T.W;this.m=T.mass;')}
 this.in={st:0,thr:0,brk:0,hb:false};this.pw=1;this.ai={};this.turbo=this.wet=this.jmT=this.burnT=0;
 ${line('  Object.assign(this,{x:0,z:0,h:0,')}
 this.rl=this.rw=this.flip=this.flipT=0;this.tf=[0,0,0,0];this.bp=[];this.ch=null;
 const wx=META[id].wx;this.wl=[{x:wx,z:this.a},{x:-wx,z:this.a},{x:wx,z:-this.b},{x:-wx,z:-this.b}];
 const ht=T.ride*.5+T.H+T.cabH;this.Ir=this.m*(T.W*T.W+ht*ht)/12*1.25;this.Ip=this.m*(T.L*T.L+ht*ht)/12*1.1}
 bentPull(){return 0} land(){} bodyHit(){}
 ${method(' step(dt){if(this.alive&&simT<')}
 ${method(' vert(dt,ftx,ftz')}}
 return{Car,TYPES,RAW,DRV,S,tick:()=>{simT+=H}};`)(META);

const H = 1 / 120, KMH = 3.6, SURF = { goudron: [0, 1], terre: [0, 0], boue: [.8, 0] };
const mk = (id, s) => { [P.S.mud, P.S.tar] = SURF[s]; return new P.Car(id); };
const step = (c, o) => { Object.assign(c.in, { st: 0, thr: 0, brk: 0, hb: false }, o); c.step(H); P.tick(); };
const kmh = c => Math.hypot(c.vx, c.vz) * KMH;
const drift = c => { const s = Math.sin(c.h), k = Math.cos(c.h); return Math.abs(Math.atan2(-c.vx * k + c.vz * s, Math.max(1, Math.abs(c.vx * s + c.vz * k)))) * 57.296; };
function reach(id, s, v, o, gear) { const c = mk(id, s); if (gear) c.gear = gear; for (let i = 1; i <= 1200; i++) { step(c, o); if (kmh(c) >= v) return i * H; } return 99; }
function launch(id, s, v) { const c = mk(id, s); c.vz = v / KMH; for (let i = 0; i < 60; i++) step(c, { thr: Math.min(1, Math.max(0, (v - kmh(c)) / KMH * 2 + .2)) }); return c; }
function stop(id) { const c = launch(id, 'goudron', 50), z = c.z; for (let i = 0; i < 1200 && kmh(c) > 1; i++) step(c, { brk: 1 }); return c.z - z; }
function turn(id) { const c = launch(id, 'terre', 40), h = c.h; let b = 0; for (let i = 0; i < 180; i++) { step(c, { st: .7, thr: 1 }); b = Math.max(b, drift(c)); } return [Math.abs(c.h - h) * 57.296, b]; }

const bad = [], fail = m => bad.push(m), all = Object.keys(P.TYPES), ids = !A.ids || A.ids === 'all' ? all : A.ids.split(',');
/* 1. données : chaque véhicule porte les chiffres réels de son modèle, plus aucun réglage à la main */
for (const id of all) {
  const r = P.RAW[id], t = P.TYPES[id];
  for (const k of ['ch', 'nm', 'vm', 'wf', 'red', 'idle', 'mass', 'armor']) if (!(r[k] > 0)) fail(`${id} : ${k} manque`);
  if (!r.ev) for (const k of ['rp', 'rt']) if (!(r[k] > 0)) fail(`${id} : ${k} manque`);
  if (!P.DRV[t.dk]) fail(`${id} : transmission ${r.drive} inconnue`);
  if (r.drive === 'awd' && !(r.tf > 0 && r.tf < 1)) fail(`${id} : répartition tf manque`);
  for (const k of ['tq', 'stats', 'drvn']) if (r[k] !== undefined) fail(`${id} : ${k} est calculé, à retirer de TYPES`);
  if (!r.ev && r.nm * r.rt / 7024 > r.ch * 1.08) fail(`${id} : ${r.nm} N·m à ${r.rt} tr/min dépassent ${r.ch} ch`);
  if (!r.ev && !(r.idle < r.rt && r.rt < r.rp && r.rp <= r.red)) fail(`${id} : régimes dans le désordre`);
  for (const [k, v] of Object.entries(t.stats)) if (!(v >= .05 && v <= 1)) fail(`${id} : note ${k} ${v}`);
}
/* 2. banc */
const out = {}, f = (v, d = 2, w = 6) => v.toFixed(d).padStart(w), g = v => v === 99 ? '     -' : f(v);
console.log('id transm.     kg    ch   N·m   tq jeu |  0-30  0-50   boue   recul | arrêt |  cap dérive');
for (const id of ids) {
  const t = P.TYPES[id], [cap, der] = turn(id), o = out[id] = { dk: t.dk, t30: reach(id, 'goudron', 30, { thr: 1 }), t50: reach(id, 'goudron', 50, { thr: 1 }), b50: reach(id, 'boue', 50, { thr: 1 }), r25: reach(id, 'goudron', 25, { brk: 1 }, -1), f50: stop(id), cap, der, tq: t.tq, stats: t.stats };
  for (const k in o) if (typeof o[k] === 'number' && !Number.isFinite(o[k])) fail(`${id} : ${k} n'est pas un nombre`);
  console.log(id, P.DRV[t.dk].n.padEnd(10), f(t.mass, 0, 4), f(t.ch, 0, 5), f(t.nm, 0, 5), f(t.tq, 0, 7), ' |', g(o.t30), g(o.t50), g(o.b50), g(o.r25), ' |', f(o.f50, 1, 5), '|', f(cap, 0, 4), f(der, 0, 5));
}
/* 3. caractère : médianes par transmission, sur le catalogue entier */
if (ids.length === all.length) {
  for (const id of ids) out[id].perte = out[id].b50 / out[id].t50;
  const med = (dk, k) => { const l = ids.filter(id => dk.includes(out[id].dk) && P.TYPES[id].cat !== 'truck').map(id => out[id][k]).sort((a, b) => a - b); return l[l.length >> 1]; };
  const G4 = ['awd', 'x4'], ord = (n, k, ...g) => { const v = g.map(x => med(x, k)); console.log(n.padEnd(55), v.map(x => x.toFixed(2)).join(' < ')); for (let i = 1; i < v.length; i++) if (!(v[i - 1] < v[i])) fail(n); };
  ord('boue 0-50 : 4 roues, propulsion, traction', 'b50', G4, ['rwd'], ['fwd']);
  ord('recul 0-25 : 4 roues, traction, propulsion', 'r25', G4, ['fwd'], ['rwd']);
  ord('dérive plein gaz : traction, 4 roues, propulsion', 'der', ['fwd'], G4, ['rwd']);
  ord('temps perdu dans la boue : 4x4, intégrale, propulsion', 'perte', ['x4'], ['awd'], ['rwd']);
}
if (A.out) fs.writeFileSync(A.out, JSON.stringify(out));
bad.forEach(m => console.log('ECART', m));
console.log('DRIVE WEB', bad.length ? `${bad.length} ECART(S)` : 'OK', `(${ids.length} véhicules)`);
process.exit(bad.length ? 1 : 0);
