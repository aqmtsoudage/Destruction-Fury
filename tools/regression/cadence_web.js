// Cadence de la version web (adapt et ph60, docs/index.html) : le vrai code du jeu, extrait du fichier, face à un téléphone simulé. Sans navigateur, une seconde.
// node tools/regression/cadence_web.js [html=/chemin/index.html] [v=1]
// Le téléphone simulé met tant de ms par image (voitures, points), n'affiche que sur les battements de son écran (60 par seconde, 30 en économie d'énergie) et ralentit sous un effort soutenu.
// Contrôles, téléphone en xHigh, « Images par s » sur Auto : 60 tenus quand la puce suit ; sinon 30 stables, résolution rendue ; économie d'énergie : 30 sans rien alléger ; peu d'allers-retours.
// Les choix 30, 60 et l'ordinateur gardent leur ancienne règle. Ces durées sont inventées : elles jugent la règle, pas un vrai téléphone. v=1 : détail par tranche de 5 s. Code de sortie 1 au premier écart.
const fs = require('fs'), path = require('path'), vm = require('vm');
const A = Object.fromEntries(process.argv.slice(2).map(a => a.split('='))), H = fs.readFileSync(A.html || path.join(__dirname, '..', '..', 'docs', 'index.html'), 'utf8');
const prend = (a, b) => { const i = H.indexOf(a), j = H.indexOf(b, i); if (i < 0 || j < 0) throw Error('introuvable : ' + a); return H.slice(i, j) };
const CODE = prend('fpA=()=>', ';let phK=0').replace(/^/, 'var ') + ';\n' + prend('let phG=0', '\n').replace(/^let /, 'var ') + '\n' + prend('function ph60New(', '\nfunction setTod(');
let bad = 0;
/* cout(t, x) : ms par image à l'instant t ; x : { phK, dpr } ; chauffe : au-delà de 80 % d'effort pendant 12 s, tout prend 1,8 fois plus de temps, jusqu'à 15 s de repos */
function essai(nom, o, verif) {
  const X = vm.createContext({ Math, QS: { ar: o.ar ?? 1, fp: o.fp ?? 2 }, PHX: o.tel ?? true, MOB: o.tel ?? true, DPRMAX: 2, dpr: 2, dprCeil: 2, phK: 0, phF: 0, setPR() { }, qCounts() { }, fpsTick() { }, state: 'play', $: () => ({}) });
  vm.runInContext(CODE, X); vm.runInContext('ph60New(false)', X);
  const ecran = o.eco ? 1 / 30 : 1 / 60, R = []; let t = 0, der = 0, pret = 0, chaud = 0, lent = 0, sauts = 0, f0 = vm.runInContext('fpL()', X), n = 0, tr = 0, d5 = [];
  while (t < (o.duree || 90)) {
    let c = o.cout(t, X) / 1000 * (lent ? 1.8 : 1); t += ecran;
    const f = vm.runInContext('fpL()', X); if (f !== f0) { sauts++; f0 = f } if (f < 2 && t - der < (f ? .0167 : .0333) - .004) { chaud = Math.max(0, chaud - ecran * .8); if (lent && !chaud) lent = 0; continue }
    if (pret > t + ecran + 1e-9) continue;   // plus d'une image de retard : ce battement est sauté (25 ms par image donnent 40 images/s, comme les 33 à 55 relevées sur l'iPhone 16)
    pret = Math.max(pret, t) + c; const dt = t - der; der = t; if (o.chauffe) { chaud = Math.min(15, Math.max(0, chaud + (c / dt > .8 ? dt : -dt))); if (chaud > 12) lent = 1; if (!chaud) lent = 0 }
    vm.runInContext(`adapt(${dt})`, X); n++; tr += dt; if (tr >= 5) { R.push(Math.round(n / tr)); d5.push([f ? 60 : 30, X.dpr, X.phK].join('/')); n = tr = 0 }
  }
  const E = verif({ R, sauts, X, fin: R.slice(-6), f: vm.runInContext('fpL()', X) }).filter(Boolean); if (E.length) bad++;
  console.log(`${E.length ? 'ECART' : 'OK   '} ${nom} : ${R.join(' ')} · ${sauts} changement(s) · résolution ${X.dpr}, allégé ${X.phK}${E.length ? ' <- ' + E.join(', ') : ''}`); if (A.v) console.log('      ' + d5.join(' '));
}
const c = (v, p) => (t, x) => v * (x.phK ? .8 : 1) + p * (x.dpr / 2) ** 2, non = (ok, m) => ok ? '' : m, tous = (L, a, b) => L.every(v => v >= a && v <= b);
essai('puce à l\'aise', { cout: c(9, 3) }, r => [non(tous(r.R, 58, 60), '60 non tenus'), non(r.X.dpr === 2 && !r.X.phK, 'allégé pour rien')]);
essai('juste après allègement', { cout: c(15, 6) }, r => [non(tous(r.fin, 50, 60), 'sous 50'), non(r.X.dpr >= 1.5, 'résolution trop basse')]);
essai('mêlée trop lourde', { cout: c(24, 6) }, r => [non(tous(r.fin, 28, 60), 'sous 28'), non(!r.f || r.sauts > 1, 'jamais revenu à 30'), non(r.X.dpr === 2, 'résolution non rendue'), non(r.sauts <= 8, 'trop d\'allers-retours')]);
essai('mêlée lourde, puce qui chauffe', { cout: c(16, 5), chauffe: 1, duree: 180 }, r => [non(Math.min(...r.R) >= 24, 'creux sous 24'), non(r.sauts <= 10, 'trop d\'allers-retours')]);
essai('économie d\'énergie', { cout: c(14, 4), eco: 1 }, r => [non(tous(r.R, 29, 30), '30 non tenus'), non(r.X.dpr === 2 && !r.X.phK, 'allégé pour rien')]);
essai('calme, mêlée de 20 à 60 s, calme', { cout: (t, x) => t > 20 && t < 60 ? c(26, 5)(t, x) : c(9, 3)(t, x), duree: 150 }, r => [non(tous(r.R.slice(0, 3), 57, 60), 'départ sous 57'), non(tous(r.fin, 57, 60), '60 non repris')]);
essai('résolution auto coupée, trop lourd', { cout: c(26, 5), ar: 0 }, r => [non(tous(r.fin, 28, 60), 'sous 28'), non(r.X.dpr === 2, 'résolution changée')]);
essai('réglage 30', { cout: c(9, 3), fp: 0 }, r => [non(tous(r.R, 29, 30), 'pas 30'), non(!r.sauts, 'limite changée')]);
essai('réglage 60', { cout: c(9, 3), fp: 1 }, r => [non(tous(r.R, 58, 60), 'pas 60'), non(!r.sauts, 'limite changée')]);
essai('ordinateur, Max', { cout: c(9, 3), tel: false }, r => [non(tous(r.R, 58, 60), 'pas 60'), non(!r.sauts && !r.X.phK, 'règle du téléphone appliquée')]);
console.log(bad ? `CADENCE WEB : ${bad} écart(s)` : 'CADENCE WEB OK'); process.exit(bad ? 1 : 0);
