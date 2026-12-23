// Pacific Fury, jeu web : l'arène est réservée aux catégories 4x4 et Buggy du catalogue et se joue à heure et météo
// fixes (pendant Godot : cote_regles.gd).
// Parcours réel du menu, en Low : un pilote en Voiture choisit Pacific Fury depuis le Stade (rechargement de la page),
// l'étape Véhicule explique le refus et propose un 4x4, rien n'est remplacé d'office, le menu n'est jamais bloqué ;
// puis démonstration, adversaires, lancement, et salon multijoueur (salle simulée : pas de serveur ici).
// Usage (racine du projet ; Chromium et Playwright installés, three r128 local) :
//   THREE_JS=/chemin/three.min.js node tools/regression/cote_regles_web.js [capture_du_refus.png]
// Sortie : une ligne OK ou ECHEC par vérification, puis REGLES réussies/total ; code de retour 1 au moindre échec.
const { chromium } = require('playwright');
const fs = require('fs'), http = require('http'), path = require('path');
const root = process.env.DOCS || path.join(__dirname, '..', '..', 'docs'), shotPath = process.argv[2] || '';
const TYPES = {'.html':'text/html','.js':'text/javascript','.json':'application/json','.jpg':'image/jpeg','.png':'image/png','.webp':'image/webp','.gz':'application/octet-stream','.svg':'image/svg+xml'};
const srv = http.createServer((rq, rs) => {
  const f = path.join(root, decodeURIComponent(rq.url.split('?')[0]).replace(/^\/$/, '/index.html'));
  if (!f.startsWith(root) || !fs.existsSync(f)) { rs.writeHead(404); return rs.end(); }
  rs.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(rs);
});
let ok = 0, n = 0;
const check = (name, cond, detail = '') => { n++; if (cond) ok++; console.log(`${cond ? 'OK   ' : 'ECHEC'} ${name}${detail ? ' : ' + detail : ''}`); };
(async () => {
  await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const ctx = await b.newContext({ viewport: { width: 1280, height: 720 } });
  // Réglages posés une seule fois : le rechargement de la page (changement d'arène) doit garder ce que le menu a écrit.
  await ctx.addInitScript(() => {
    if (localStorage.getItem('bf_essai')) return;
    const set = (k, v) => localStorage.setItem('bf_' + k, JSON.stringify(v));
    set('essai', 1); set('qset', {mat:0,res:60,sh:1,rf:0,gr:0,cr:40,dc:40,pt:50,li:0,tx:0,lod:3}); set('arena', 0); set('mode', 'classic'); set('night', true); set('wx', 'rain'); set('opp', 7);
    set('type', 'ht'); set('prof', { name: 'Essai', col: 0xff6a13, pts: 0, owned: [] });
  });
  const p = await ctx.newPage(), errs = [];
  p.on('pageerror', e => errs.push('PAGEERROR ' + e.message));
  // Erreurs de console comprises (shader qui ne compile pas) ; les polices et les requêtes extérieures coupées n'en sont pas
  p.on('console', m => { if (m.type() === 'error' && !/fonts|ERR_FAILED/.test(m.text())) errs.push(m.text().slice(0, 300)); });
  await p.route('**/*', r => {
    const u = r.request().url();
    if (u.includes('three.min.js')) return r.fulfill({ body: fs.readFileSync(process.env.THREE_JS || '/tmp/furycheck/three.min.js'), contentType: 'application/javascript' });
    if (!u.startsWith('http://127.0.0.1')) return r.abort();
    r.continue();
  });
  const ready = () => p.waitForFunction("window.__derby && document.getElementById('ld').hidden && !document.getElementById('go').disabled", null, { timeout: 600000, polling: 300 });
  const vis = id => p.evaluate(id => !document.getElementById(id).hidden, id);
  const type = () => p.evaluate(() => JSON.parse(localStorage.getItem('bf_type')));
  const wait = ms => new Promise(r => setTimeout(r, ms));
  await p.goto(`http://127.0.0.1:${srv.address().port}/index.html?mob=1`);
  await ready();

  // 1. Depuis une autre arène : la carte annonce la restriction, le choix recharge la page sur Pacific Fury.
  await p.click('#scHome [data-go="play"]');
  check('carte de l\'arène : mention des catégories', await p.evaluate(() => (document.querySelector('.map[data-a="9"] .rs') || {}).textContent === '4x4 et buggys seulement'));
  check('aucune mention sur les autres arènes', await p.evaluate(() => document.querySelectorAll('.map .rs').length === 1));
  await p.click('.map[data-a="9"]');
  check('panneau de l\'arène : « Réservée aux 4x4 et buggys. »', await p.evaluate(() => (document.querySelector('#mFacts .rs') || {}).textContent === 'Réservée aux 4x4 et buggys.'));
  await Promise.all([p.waitForNavigation({ timeout: 600000 }), p.click('#bNext1')]);
  await ready();
  check('arène chargée : Pacific Fury', await p.evaluate(() => JSON.parse(localStorage.getItem('bf_arena')) === 9));

  // 2. Étape Véhicule avec une Voiture : refus expliqué, proposition, rien de remplacé.
  check('retour sur l\'étape Véhicule', await vis('scVeh'));
  check('véhicule du joueur inchangé (ht)', await type() === 'ht');
  const msg = await p.evaluate(() => { const r = document.querySelector('#cards .rsv'), D = window.__derby; return r ? { t: r.textContent, pick: r.querySelector('[data-pick]').dataset.pick, lab: r.querySelector('[data-pick]').textContent, name: D.TYPES.ht.name, ids: D.arenaIds(9), names: D.arenaIds(9).map(k => D.TYPES[k].name) } : null; });
  check('message de refus affiché', !!msg && msg.t.includes('Pacific Fury : 4x4 et buggys seulement') && msg.t.includes(msg.name + ' n\'y est pas admis'), msg ? msg.t.slice(0, 160) : 'absent');
  check('proposition d\'un véhicule admis', !!msg && msg.ids.includes(msg.pick) && msg.lab === 'Prendre ' + msg.names[msg.ids.indexOf(msg.pick)], msg ? msg.lab : '');
  check('« Suivant » inactif tant que le véhicule est refusé', await p.evaluate(() => document.getElementById('bNext2').disabled));
  // toutes les catégories du catalogue, sauf les 4x4 (et les buggys à venir)
  check('onglets fermés : toutes les catégories sauf 4x4', await p.evaluate(() => { const o = [...document.querySelectorAll('#tabs .tab.off')].map(t => t.dataset.c), a = [...document.querySelectorAll('#tabs .tab')].map(t => t.dataset.c); return o.join() === a.filter(c => c !== 'x4').join() && o.includes('util') && a.includes('x4'); }));
  if (shotPath) await p.screenshot({ path: shotPath });
  // Garage (page « pick ») : même liste, mais la réserve de l'arène n'y vaut pas
  await p.click('#vBack');
  await p.click('#scPlay [data-back]');
  await p.click('#scHome [data-go="pick"]');
  check('garage : aucun onglet fermé, aucun message de réserve', await vis('scVeh') && await p.evaluate(() => !document.querySelector('#tabs .tab.off') && !document.querySelector('#cards .rsv') && document.querySelectorAll('#cards .vc').length > 0));
  await p.click('#vBack');
  await p.click('#scHome [data-go="play"]');
  await p.click('#bNext1');
  check('retour à l\'étape Véhicule : la réserve s\'applique de nouveau', await p.evaluate(() => !!document.querySelector('#cards .rsv') && document.getElementById('bNext2').disabled));
  await p.keyboard.press('Enter');
  check('Entrée : reste sur l\'étape Véhicule', await vis('scVeh') && !(await vis('scReady')));
  const st0 = await p.evaluate(() => window.__derby.state);
  await p.evaluate(() => { window.__derby.startGame(); });
  await wait(600);
  check('lancement direct refusé : pas de match, menu ouvert', await p.evaluate(s => window.__derby.state === s && !document.getElementById('menu').hidden, st0) && await vis('scVeh') && await type() === 'ht');
  await p.click('#tabs .tab[data-c="suv"]');
  check('onglet fermé : explication, aucun SUV choisi', await p.evaluate(() => !!document.querySelector('#cards .rsv')) && await type() === 'ht');

  // 3. Le joueur prend le véhicule proposé : la suite du parcours s'ouvre.
  await p.click('#cards [data-pick]');
  check('véhicule proposé pris à la demande', await type() === msg.pick && await p.evaluate(k => (document.querySelector('#cards .vc.on') || { dataset: {} }).dataset.t === k, msg.pick));
  check('« Suivant » actif', await p.evaluate(() => !document.getElementById('bNext2').disabled));
  await p.click('#bNext2');
  check('étape Départ ouverte', await vis('scReady'));
  // Heure et météo fixes : le joueur a réglé « Nuit » et « Pluie », l'arène reste en fin d'après-midi, au soleil
  check('heure et météo fixes : ni nuit ni pluie malgré les réglages', await p.evaluate(() => { const D = window.__derby; return D.NIGHT === false && D.WX.kind === 'clear' && D.WX.r === 0; }));
  check('étape Départ : mention fixe, pas de choix Jour / Nuit ni Météo', await p.evaluate(() => { const r = document.getElementById('scReady'), f = r.querySelector('[data-fxs]'); return !f.hidden && f.textContent.includes('Fin d\'après-midi, grand soleil') && r.querySelector('[data-todr]').hidden && r.querySelector('[data-wxr]').hidden; }));
  check('paramètres, onglet Jeu : même mention, aucun réglage d\'heure ni de météo', await p.evaluate(() => { const r = document.querySelector('#scSet [data-sp="game"]'), f = r.querySelector('[data-fxs]'); return !f.hidden && f.textContent.includes('Pacific Fury : fin d\'après-midi, grand soleil') && r.querySelector('[data-todr]').hidden && r.querySelector('[data-wxr]').hidden && r.querySelector('[data-wxn]').hidden; }));
  check('réglages du joueur gardés pour les autres arènes', await p.evaluate(() => JSON.parse(localStorage.getItem('bf_night')) === true && JSON.parse(localStorage.getItem('bf_wx')) === 'rain'));
  await p.click('#scReady [data-back]');
  await p.click('#tabs .tab[data-c="car"]');
  check('onglet fermé avec un 4x4 : véhicule gardé, retour proposé', await type() === msg.pick && await p.evaluate(() => (document.querySelector('#cards .rsv [data-pick]') || {}).textContent.startsWith('Revenir à')));
  await p.click('#cards .rsv [data-go="play"]');
  check('« Changer d\'arène » ramène au choix de l\'arène', await vis('scPlay'));
  // Hors des écrans du véhicule, le fond du menu est un match d'IA : lui aussi ne prend que des véhicules admis.
  await p.waitForFunction("window.__derby.cars.length>1", null, { timeout: 120000, polling: 200 }).catch(() => {});
  check('démonstration : seulement des véhicules admis', await p.evaluate(() => { const D = window.__derby, ids = D.arenaIds(9); return D.cars.length > 1 && D.cars.every(c => ids.some(k => D.TYPES[k] === c.T)); }));
  check('autres arènes : tout le catalogue admis', await p.evaluate(() => { const D = window.__derby; return D.arenaOk(0, 'ht') && D.arenaIds(0).length === Object.keys(D.TYPES).length && !D.arenaOk(9, 'dt') && !D.arenaOk(9, 'tw') && !D.arenaOk(9, 'g1') && D.arenaOk(9, 'rm'); }));

  // 4. Salon multijoueur (salle simulée) : un invité en Voiture bloque le départ, sans être remplacé.
  await p.evaluate(() => { const N = window.__derby.NET; N.room = { presence: () => Promise.resolve() }; N.me = 'moi'; N.on = true; N.bots = 5;
    N.peers = [{ kind: 'viewer', peer: 'moi', sameTab: true, presence: { mp: 1, n: 'Essai', ty: 'ji', ar: 9 } }, { kind: 'viewer', peer: 'inv', sameTab: false, presence: { mp: 1, n: 'Invité', ty: 'ht', ar: 9, rd: 1 } }]; window.__derby.mpRender(); });
  check('salon : invité en Voiture signalé', await p.evaluate(() => !document.getElementById('mpRs').hidden && document.getElementById('mpRs').textContent.includes('Invité') && [...document.querySelectorAll('#mpList .mpr em')].some(e => e.textContent === 'Véhicule non admis')));
  check('salon : départ bloqué', await p.evaluate(() => document.getElementById('mpGo').disabled));
  await p.evaluate(() => { const D = window.__derby; D.NET.peers[1].presence.ty = 'rm'; D.mpRender(); });
  check('salon : départ rouvert quand tout le monde est en 4x4', await p.evaluate(() => document.getElementById('mpRs').hidden && !document.getElementById('mpGo').disabled));
  await p.evaluate(() => document.getElementById('mpGo').click());
  await p.waitForFunction("window.__derby.state==='count'||window.__derby.state==='play'", null, { timeout: 600000, polling: 200 });
  const g = await p.evaluate(() => { const D = window.__derby, ids = D.arenaIds(9); return { bots: D.NET.game.bt.length, botsOk: D.NET.game.bt.every(b => ids.includes(b.t)), carsOk: D.cars.every(c => ids.some(k => D.TYPES[k] === c.T)), n: D.cars.length, me: Object.keys(D.TYPES).find(k => D.TYPES[k] === D.player.T) }; });
  check('partie en ligne : bots et joueurs tous admis', g.botsOk && g.carsOk && g.bots === 5 && g.n === 7, JSON.stringify(g));
  check('aucune erreur de page ni de console', errs.length === 0, errs.join(' | ').slice(0, 300));
  console.log(`REGLES ${ok}/${n}`);
  await b.close(); srv.close(); process.exit(ok === n ? 0 : 1);
})().catch(e => { console.log('ECHEC script : ' + e.message); process.exit(1); });
