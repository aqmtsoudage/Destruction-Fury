# Banque de pilotes

Six pilotes à visage humain, pour le web et Godot. Aucun n'est encore utilisé en jeu : le pilote de 878 triangles (`pilote.glb`) reste en place, aucun menu n'est ajouté.

| N° | Pilote | Vignette | Casque | Assis : xHigh PC / High / Standard et téléphone | En pied : PC / téléphone | Poids, Mo : assis, assis 1K, en pied, en pied 1K |
|---|---|---|---|---|---|---|
| p01 | Le vétéran, 60 ans, barbe grise | ![p01](pilotes/p01.jpg) | jet, lunettes sur le front | 14 922 / 4 958 / 1 473 | 39 829 / 14 922 | 2,44 · 0,63 · 2,89 · 1,16 |
| p02 | La championne, 30 ans | ![p02](pilotes/p02.jpg) | intégral, visière relevée, cagoule baissée | 14 909 / 4 950 / 1 478 | 39 798 / 14 906 | 2,13 · 0,57 · 2,58 · 1,05 |
| p03 | Le ferrailleur, 45 ans, nez cassé | ![p03](pilotes/p03.jpg) | jet usé, combinaison rapiécée | 14 909 / 4 950 / 1 478 | 39 805 / 14 916 | 2,44 · 0,65 · 2,74 · 1,09 |
| p04 | Le routier, 52 ans, moustache | ![p04](pilotes/p04.jpg) | jet à visière courte | 14 915 / 4 957 / 1 475 | 39 815 / 14 914 | 2,29 · 0,60 · 2,67 · 1,08 |
| p05 | L'anonyme, silhouette athlétique | ![p05](pilotes/p05.jpg) | intégral, visière fumée | 14 910 / 4 949 / 1 478 | 39 796 / 14 909 | 2,03 · 0,53 · 2,39 · 0,98 |
| p06 | Le patron, barbe brune | ![p06](pilotes/p06.jpg) | jet, lunettes sur le front | 14 932 / 4 951 / 1 489 | 38 271 / 14 997 | 2,33 · 0,58 · 2,97 · 1,37 |

Low garde l'ancien pilote. Un seul pilote en pied affiché à la fois.

## Sources et licences (les mêmes pour les six)

| Élément | Source | Licence |
|---|---|---|
| Corps, morphologie, squelette | [MakeHuman](https://github.com/makehumancommunity/makehuman), dossier `makehuman/data` | [CC0 1.0](https://github.com/makehumancommunity/makehuman/blob/master/LICENSE.ASSETS.md) |
| Tracé des lèvres | [MPFB2](https://github.com/makehumancommunity/mpfb2), dossier `src/mpfb/data` | données en CC0 1.0 |
| Visage repris, peau, yeux, cheveux, barbe, combinaison, gants, casque | `tools/blender/blend_pilotes.py` et `post_pilotes.py` | calculés, propres au projet |

Aucune photo dans les textures ni dans le dépôt. Aucun logo, sponsor, drapeau ni marque. p01 à p05 sont fictifs. Le visage de p06 est réglé sur un relevé de points (`RELEVE6`), à la demande du propriétaire.

## Charger un pilote et changer sa tenue

La tenue est celle du joueur : casque `h`, motif `m` (0 à 5), combinaison `s`, détails `a`. Elle passe par un masque : plis, usure et taches restent, aucune texture n'est ajoutée.

Web, avec `docs/pilotes/pilotes.js` (à charger après three.js) :

```js
const P = await DFPilotes.charge('p01', 'assis', telephoneOuStandard);
const [tissu, casque] = DFPilotes.assis(P, pilMe(), niveau, pilFit(V), V.sc || 1, { env: CENV });
[tissu, casque].forEach(m => DFPilotes.habille(m.material, tenue));      // autre tenue

const D = DFPilotes.pied(await DFPilotes.charge('p01', 'pied', telephone), pilMe());
scene.add(D.groupe);            // D.maj(secondes) à chaque image, D.tenue(t), D.libere()
DFPilotes.oublie('p01', 'pied', telephone);                              // rend les textures
```

Godot, avec `scripts/vehicle/pilot_bank.gd` :

```gdscript
var b := PilotBank.charge("p01", "assis", phone_or_standard)
for mi in PilotBank.assis(b, look, level, fit):    # fit : place relevée par CarPilot
	parent.add_child(mi)                            # PilotBank.dress(mi.material_override, look) : autre tenue

var d := PilotBank.Standing.new(PilotBank.charge("p01", "pied", phone), look)
add_child(d)                                       # respiration, regard et clignement automatiques
```

`niveau` : 0 xHigh sur PC, 1 High, 2 Standard et téléphone. Le fichier `_tel` ne contient que le niveau 2. Rien n'est lu avant l'appel de `charge`.

## Format

- `docs/pilotes/` et `assets/pilotes/` : mêmes `.glb`, un par pilote et par version. Assis : nœuds `tete`, `buste`, `bras`, `jambes` (suffixes `_1`, `_2` par niveau), origine au centre du casque, `COLOR_0.G` = part du déplacement, comme `pilote.glb`. En pied : nœud `corps`, 21 os.
- Deux matières : `peau` (peau, tissu, mèches) et `casque` (coque et visière). Quatre images : couleur, normales, occlusion / rugosité / peau ou couverture, masque des couleurs.
- Téléphone et Standard, assis : ni relief fin ni lumière sous la peau dans le shader web (`leger`), pour tenir le temps d'image.
- Lumière sous la peau sur le web : `docs/index.html` remplace le calcul de three.js (`RE_Direct_Physical`, `ltVu`) ; `pilotes.js` s'y branche, à revoir si ce calcul change. Une scène à part, comme un futur écran Pilote, doit remplir `LT.A` (directions et couleurs des lampes), sinon ses lampes n'éclairent rien : voir `planche` dans `pilotes_web.js`.
- L'export Web de Godot exclut `assets/pilotes/*` : 40 Mo que rien n'utilise encore. À retirer de `export_presets.cfg` le jour où le jeu s'en sert.

## Refaire un pilote

`MH=… MPFB=… python tools/blender/post_pilotes.py 1 assis`, puis `1 pied` (une à deux minutes chacun), et copier les `.glb` dans `assets/pilotes/`. Fiches : `FICHES` et `POSES` dans `blend_pilotes.py`. Vider `CACHE` si la morphologie ou la pose change.

Visage d'après photos (p06), même principe que le recouvrement des véhicules : appareil reconstitué, repères relevés par le même détecteur sur la photo et sur le modèle vu par cet appareil, contours des deux profils, puis déformation du maillage jusqu'à recouvrement (`releve`). Le détecteur se trompe sous une moustache : relever la bouche à la main. Tracer ensuite sourcils, lèvres et barbe sur la photo et les reporter en position neutre. Résultat : 0,44 mm d'écart moyen de face, 0,5 mm en profondeur sur les profils ; menton jugé à travers la barbe, à 2 mm près au mieux. Ces écarts datent de la première taille ; p06 mesure depuis 1,69 m, sans les semelles, et le relevé est réduit d'autant.

Juger la ressemblance avec l'appareil de la photo, pas avec une vue de catalogue : un autoportrait pris à 28 cm élargit le nez et cache les oreilles, et une vue à 50 cm fait croire à un visage trop large ou à une bouche trop grande. Trois retouches faites sur cette fausse piste ont été annulées. Le détecteur ne rend pas l'ouverture des yeux : la mesurer sur la photo en diamètres d'iris (0,75 ici). Clés de peau ajoutées : `mat` (peau moins brillante), `levre_relief`.

Cheveux longs (`type='epis'`, `meches_libres`) : des groupes de cartes suivent un guide calculé pas à pas (sens de pousse, ondulation, pesanteur, appui sur la peau et les oreilles) et se rejoignent à la pointe. Réglages : `groupes`, `cartes`, `folles`. Des mèches posées une à une, toutes parallèles, font un rideau et une brosse.

Tête nue : mettre `gorge=1` dans la fiche, sinon le cou manque entre la barbe et le col (MakeHuman le range avec le torse). Sous le casque, `fabrique` l'ôte : il sortirait de l'enveloppe.

## Bancs

- `tools/regression/pilotes_web.js` et `pilotes.gd` : budgets, poids (web), normales et enveloppe (web), chargement de chaque niveau, trois tenues, puis chaque pilote dans `g1`, `pk` (4x4), `tr` (camion) et `o2` (toit le plus bas) : casque, gants et pieds.
- Images : `image=… vue=pied|visage|volant`. Temps d'image : `perf=1`, et `tel=1` pour le profil téléphone.
