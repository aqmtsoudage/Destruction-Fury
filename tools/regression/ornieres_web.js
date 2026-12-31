#!/usr/bin/env node
// Ornières du jeu web : la vraie physique (Car.step, Car.vert) roule dans les vraies traces (stamp, dig, rutAt), lues dans
// docs/index.html et jouées sans navigateur, sur un sol plat de boue uniforme. Pendant Godot : ornieres.gd.
// node tools/regression/ornieres_web.js [ids=ht,mv|all|awd] [boue=.8] [arene=5 (boue), 9 (Alaska), 10 ou 3 (sable de Pacific Fury, du Dôme)] [html=docs/index.html]
// Par véhicule :
//  - arrêt : profondeur sous les roues (mm) une demi-seconde après la pose, sans rouler, et descente de la caisse (mm) une seconde plus tard ;
//  - creux : profondeur sous les roues (mm) après un passage à 40 km/h, puis après cinq dans la même trace ;
//  - départ : distance en 4 s, arrêt puis plein gaz, sur sol plat (témoin) puis en creusant ses ornières ;
//  - sortie : à l'arrêt, roues dans deux ornières au plafond (boue 110 mm, sable 160 mm, neige 180 mm), plein gaz et volant à fond : secondes pour s'en écarter d'un mètre ;
//  - travers : deux tranchées au plafond abordées à 8 puis 18 m/s : plus forte vitesse verticale (m/s), plus forte inclinaison (°).
// Code de sortie 1 : véhicule bloqué (moins de 60 % du témoin, ou pas sorti en 4 s), sur le toit, ou creux nul ; dans le sable : moins de 138 mm (10 cm à l'échelle 1,38) sous une roue,
// à l'arrêt ou en roulant, ou dessous de caisse posé sur le sable.
'use strict';
const fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, '..', '..');
const A = Object.fromEntries(process.argv.slice(2).map(a => { const i = a.indexOf('='); return [a.slice(0, i), a.slice(i + 1)]; }));
const src = fs.readFileSync(A.html || path.join(ROOT, 'docs', 'index.html'), 'utf8');
const refill = src.includes('function refillSnow(');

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
const jeu = arn => new Function('META', 'ARN', `
 ${line('const clamp=(v,a,b)=>')}
 const G=9.81,H=1/120,HQ=1,state='play',TRIPK=.3,NW={pud:[]},WX={wet:0},ICE=ARN===9?new Float32Array(64*128):null;let simT=0;
 ${line('const smooth=')}
 ${line('const wrapA=')}
 ${upTo('const ICEK=', ';')}
 const iceAt=()=>0,gWh=(x,z)=>-rutAt(x,z),shiftSnd=()=>{},popSnd=()=>{},splash=()=>{},sparks=()=>{};
 ${upTo('const TYPES={', '\n};')}const RAW=JSON.parse(JSON.stringify(TYPES));
 ${line('const VSC=')}
 ${upTo('const PWK=', '\n/* part du couple')} */
 ${line('const engT=')}
 ${line('const DRV={')}
 ${line('const TFK=[')}
 /* terrain : le sol plat d'une arène à boue (Casse auto), 64 x 128 m, partout la même boue ; stamp, dig et rutAt sont ceux du jeu */
 const A2=false,A3=false,A4=ARN===3,A5=ARN===5,A6=false,A7=false,A8=false,A9=ARN===9,A10=ARN===10,A11=false,A12=false,SAT=0,DIRT=A4||A5;
 const OX=32,OZ=64,CW=64,CH=128,MUD=new Float32Array(CW*CH),CHURN=new Float32Array(CW*CH),TAR=new Float32Array(CW*CH),AKW={s:0};
 ${line('const cell=(x,z)=>')}
 ${line('const RUTK=')}
 ${line('function rutAt(')}
 ${upTo('function rutLine(', 'RUT[k]+d*w*.5)}}}')}
 ${src.includes('const MR=') ? line('const MR=') : line('const DQ=')}
 ${refill ? upTo('const SNOW_TILE=', 'snowRuts.cursor=snowRuts.elapsed=snowRuts.fraction=0}') : ''}
 ${method('function dig(')}
 ${line('const mudAt=')}
 ${line('const tarAt=')}
 const GS=12,gx={},bx={},seg=()=>{},segB=()=>{},scorch=()=>{},dirtyT=new Set(),cars=[];let gDirty=false;
 ${src.includes('const SND=') ? line('const SND=') + '\n' + line('function sndSit(') : ''}
 ${method('function stamp(')}
 for(const k in TYPES)TYPES[k].id=k;
 class Car{constructor(id){const T=this.T=TYPES[id];
 ${line('  this.L=T.L;this.W=T.W;this.m=T.mass;')}
 this.in={st:0,thr:0,brk:0,hb:false};this.pw=1;this.ai={};this.turbo=this.wet=this.jmT=this.burnT=0;
 ${line('  Object.assign(this,{x:0,z:0,h:0,')}
 this.rl=this.rw=this.flip=this.flipT=0;this.tf=[0,0,0,0];this.bp=[];this.ch=null;
 const wx=META[id].wx;this.wl=[{x:wx,z:this.a},{x:-wx,z:this.a},{x:wx,z:-this.b},{x:-wx,z:-this.b}];
 const ht=T.ride*.5+T.H+T.cabH;this.Ir=this.m*(T.W*T.W+ht*ht)/12*1.25;this.Ip=this.m*(T.L*T.L+ht*ht)/12*1.1}
 bentPull(){return 0} land(){} bodyHit(){} w2(){return[0,0,0]}
 ${method(' step(dt){if(this.fin')}
 ${method(' vert(dt,ftx,ftz')}}
 return{Car,TYPES,DRV,MUD,CHURN,RUT,ICE,DEP:typeof DEP==='undefined'?null:DEP,cars,stamp,dig,rutAt,rutLine,mudAt,tick:()=>{simT+=H}
 ${refill ? ',DLO,refillSnow,resetSnowRuts,AKW' : ''}};`)(META, arn);

const H = 1 / 120, P = jeu(+(A.arene || 5)), BOUE = +(A.boue || .8), SABLE = +A.arene === 10 || +A.arene === 3, NEIGE = +A.arene === 9, PLAFOND = NEIGE ? 180 : SABLE ? 160 : 110, bad = [];
let traces = true;
/* sol vierge ; véhicule posé sur ses roues, avec les points bas de sa caisse (mkBP sans le toit) */
function pose(id, x, z, h, v) {
  P.MUD.fill(BOUE); P.CHURN.fill(0); P.RUT.fill(0); if (P.DEP) P.DEP.fill(0);
  if (refill && +A.arene === 9) { P.DLO.fill(0); P.resetSnowRuts(); P.AKW.s=0; }
  return remet(new P.Car(id), x, z, h, v);
}
function remet(c, x, z, h, v) {
  const T = c.T, W = T.W / 2, L = T.L / 2, yb = T.ride - c.hc + .06, yt = T.ride + T.H - c.hc, yn = T.ride + T.H * .45 - c.hc; c.bp = [];
  for (const sx of [1, -1]) for (const sz of [1, -1]) c.bp.push([sx * W * .92, yb, sz * L * .9], [sx * W, yt, sz * L * .84], [sx * W * .45, yn, sz * L]);
  Object.assign(c, { x, z, h, y: 0, vx: Math.sin(h) * v, vz: Math.cos(h) * v, vy: 0, w: 0, pit: 0, rl: 0, rw: 0, pq: 0, alive: true, hp: 100, prevW: [], slp: false, hy: 0 });
  P.cars.length = 0; P.cars.push(c); return c;
}
let k = 0;
function pas(c, o) { Object.assign(c.in, { st: 0, thr: 0, brk: 0, hb: false }, o); c.step(H); P.tick(); if (++k % 4 === 0 && traces) P.stamp(); }
const roues = c => c.wl.map(w => [c.x + w.x * Math.cos(c.h) + w.z * Math.sin(c.h), c.z - w.x * Math.sin(c.h) + w.z * Math.cos(c.h)]);
const sous = c => roues(c).reduce((a, p) => a + P.rutAt(...p), 0) * 250;
/* tranchée au plafond, posée par le code du jeu (carte de profondeur, ou ancienne grille de 4 cases par mètre) */
const creuse = (x0, z0, x1, z1, hw) => { if (P.DEP) P.dig(x0, z0, x1, z1, PLAFOND, hw, NEIGE ? 1 : .45, false); else for (let i = 0; i < 9; i++) P.rutLine(x0, z0, x1, z1, .2, PLAFOND / 1000); };
/* véhicule posé, freiné : creux sous la roue la moins enfoncée, puis hauteur de la caisse (0 : posée sur le sable) et point le plus bas */
function arret(id) {
  const c = pose(id, 0, -20, 0, 0), min = () => Math.min(...roues(c).map(p => P.rutAt(...p))) * 1000;
  for (let i = 0; i < 60; i++) pas(c, { brk: 1, hb: true }); const m = min(); for (let i = 0; i < 120; i++) pas(c, { brk: 1, hb: true });
  return [m, -c.y * 1000, (c.y + c.T.ride + .06) * 1000];
}
function passages(id) {
  const c = pose(id, 0, -40, 0, 11); let un = 0, roueMin = Infinity;
  for (let n = 0; n < 5; n++) { if (n) remet(c, 0, -40, 0, 11); let s = 0, m = 0; for (let i = 0; i < 360; i++) { c.vz = 11; c.vx = 0; c.h = 0; c.x = 0; pas(c, {}); if (i > 180) { s += sous(c); m++; if (!n) roueMin = Math.min(roueMin, ...roues(c).map(p => P.rutAt(...p) * 1000)); } } if (!n) un = s / m; else if (n === 4) return [un, s / m, roueMin]; }
}
function depart(id, t) {
  traces = t; const c = pose(id, 0, -40, 0, 0); for (let i = 0; i < 60; i++) pas(c, { brk: 1, hb: true });
  const z = c.z; for (let i = 0; i < 480; i++) pas(c, { thr: 1 }); traces = true; return c.z - z;
}
function sortie(id) {
  const c = pose(id, 0, -20, 0, 0), t = c.wl[0].x; for (const s of [-1, 1]) creuse(s * t, -40, s * t, 0, NEIGE ? c.T.ww * .5 + .035 : c.T.ww * .42);
  for (let i = 0; i < 90; i++) pas(c, { brk: 1, hb: true });
  for (let i = 1; i <= 480; i++) { pas(c, { thr: 1, st: 1 }); if (Math.abs(c.x) > 1) return i * H; } return 99;
}
function travers(id) {
  let vy = 0, inc = 0, toit = false;
  for (const v of [8, 18]) { traces = false; const c = pose(id, 0, -20, 0, v); for (const z of [-8, -6.44]) creuse(-6, z, 6, z, NEIGE ? c.T.ww * .5 + .035 : c.T.ww * .42);
    for (let i = 0; i < 300; i++) { pas(c, { thr: .5 }); vy = Math.max(vy, Math.abs(c.vy)); inc = Math.max(inc, Math.abs(c.pit), Math.abs(c.rl)); } toit = toit || Math.cos(c.rl) * Math.cos(c.pit) < .5; traces = true; }
  return [vy, inc * 57.296, toit];
}
const minimaArret = [], minimaRoulement = [];
const ids = !A.ids || A.ids === 'all' ? Object.keys(P.TYPES) : A.ids === 'awd' ? Object.keys(P.TYPES).filter(id => P.TYPES[id].drive === 'awd') : A.ids.split(','), f = (v, d, w) => v.toFixed(d).padStart(w), T = [];
console.log(`boue ${BOUE}, plafond ${PLAFOND} mm\nid     kg | arrêt  caisse  garde | creux 1  creux 5 | témoin départ   % | sortie | travers  vy  incl.`);
for (const id of ids) {
  let immobilise = 0;
  if (+A.arene === 9) { const c = pose(id, 0, -40, 0, 0); for (let i = 0; i < 240; i++) pas(c, { brk: 1, hb: true }); immobilise = Math.min(...roues(c).map(p => P.rutAt(...p))) * 1000; minimaArret.push(immobilise); if (immobilise < 137.999) bad.push(`${id} : roue à l'arrêt ${immobilise.toFixed(1)} mm`);
    P.ICE.fill(1); const glace = pose(id, 0, -40, 0, 0); for (let i = 0; i < 240; i++) pas(glace, { brk: 1, hb: true }); if (P.DEP.some(v => v !== 0)) bad.push(`${id} : trace à l'arrêt sur glace`); P.ICE.fill(0); }
  const [ar, de, ga] = arret(id), [a, b, roueMin] = passages(id), t0 = depart(id, false), t1 = depart(id, true), so = sortie(id), [vy, inc, toit] = travers(id), r = t1 / t0 * 100; T.push([a, b, r, so, vy, inc]);
  if (+A.arene === 9) { minimaRoulement.push(roueMin); if (roueMin < 137.999) bad.push(`${id} : roue au premier passage ${roueMin.toFixed(1)} mm`); }
  console.log(id, f(P.TYPES[id].mass, 0, 6), '|', f(ar, 0, 5), f(de, 0, 7), f(ga, 0, 6), '|', f(a, 0, 7), f(b, 0, 8), '|', f(t0, 1, 6), f(t1, 1, 6), f(r, 0, 3), '|', so === 99 ? '     -' : f(so, 2, 6), '|', f(vy, 2, 11), f(inc, 1, 6));
  if (SABLE && (ar < 137.5 || a < 137)) bad.push(`${id} : pneus enfoncés de ${Math.min(ar, a).toFixed(0)} mm seulement`); if (SABLE && ga < 20) bad.push(`${id} : dessous à ${ga.toFixed(0)} mm du sable`);
  if (!(a > 5)) bad.push(`${id} : pas de creux`); if (r < 60) bad.push(`${id} : ${r.toFixed(0)} % du témoin au départ`); if (so === 99) bad.push(`${id} : reste dans l'ornière`); if (toit) bad.push(`${id} : finit sur le toit`);
}
const med = i => T.map(t => t[i]).sort((x, y) => x - y)[T.length >> 1];
console.log(`MEDIANES creux ${med(0).toFixed(0)} puis ${med(1).toFixed(0)} mm, départ ${med(2).toFixed(0)} % du témoin, sortie ${med(3).toFixed(2)} s, travers ${med(4).toFixed(2)} m/s et ${med(5).toFixed(1)}°`);
if (+A.arene === 9) {
  console.log(`MINIMA pneus : arrêt ${Math.min(...minimaArret).toFixed(2)} mm, roulement ${Math.min(...minimaRoulement).toFixed(2)} mm ; glace à l'arrêt 0 mm`);
  if (A.ids === 'awd') {
    // Même sol et même trajectoire de roue pour isoler l'effet de la largeur du pneu.
    const parLargeur = [...ids].sort((a, b) => P.TYPES[a].ww - P.TYPES[b].ww);
    const temoin = new P.Car(parLargeur[0]);
    const profil = id => {
      const c = pose(id, 0, -40, 0, 6);
      c.m = temoin.m;
      c.wl = temoin.wl;
      c.x = -c.wl[0].x;
      for (let i = 0; i < 40; i++) { P.stamp(); c.z += .2; }
      let largeur = 0;
      // Largeur du creux à 6 cm de profondeur, mesurée tous les 5 mm.
      for (let i = -100; i <= 100; i++) if (P.rutAt(i * .005, -36) >= .06) largeur += .005;
      return largeur;
    };
    const fin = parLargeur[0], large = parLargeur.at(-1), a = profil(fin), b = profil(large);
    console.log(`LARGEUR pneus ${(P.TYPES[fin].ww * 100).toFixed(1)} et ${(P.TYPES[large].ww * 100).toFixed(1)} cm, ornières ${(a * 100).toFixed(1)} et ${(b * 100).toFixed(1)} cm à 6 cm de profondeur`);
    if (!(a > 0 && b > a)) bad.push('Alaska : le pneu large doit creuser une ornière plus large');
  }
  if (refill) {
    const c = pose(ids[0], 0, -40, 0, 0);
    const rain = (seconds, strength, park = false) => {
      P.AKW.s = strength;
      for (let i=0;i<120*seconds;i++) {
        if (park && i%4===0) P.stamp();
        P.refillSnow(H, strength);
      }
    };
    c.air = false;
    P.stamp();
    P.dig(-4,-45,-4,-35,120,.2,1,false);
    const old = () => Math.round(P.rutAt(-4,-40)*1000);
    rain(10,0); const dry=old();
    rain(3,1,true); const recent=old();
    rain(15,1,true); const half=old();
    const parked=Math.min(...roues(c).map(p=>P.rutAt(...p)))*1000;
    P.dig(-2,-45,-2,-35,120,.2,1,false);
    rain(2,1,true); const fresh=Math.round(P.rutAt(-2,-40)*1000);
    P.cars.length=0;
    rain(40,1);
    console.log(`COMBLEMENT WEB sec ${dry}, 3 s ${recent}, 18 s ${half}, repassage ${fresh}, pneus arrêtés ${parked.toFixed(1)} mm`);
    if (dry!==120 || recent!==120 || half!==60 || parked<137.999 || fresh!==120 ||
        P.DEP.some(v=>v!==0) || P.DLO.some(v=>v!==0)) bad.push('Alaska : comblement, protection ou masque de profondeur');
  }
}
bad.forEach(m => console.log('ECART', m));
console.log('ORNIERES WEB', bad.length ? `${bad.length} ECART(S)` : 'OK', `(${ids.length} véhicules)`);
process.exit(bad.length ? 1 : 0);
