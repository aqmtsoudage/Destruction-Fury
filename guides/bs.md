# Icarus 113 · bs

Autocar hongrois de 1971 (Ikarus 311.24, génération 1963–1972) : deux essieux, diesel avant, propulsion, roues arrière jumelées. Catégorie Camions. Rouge, pavillon crème, sellerie brune. Refonte complète du modèle existant : identifiant, nom affiché, catégorie, prix et personnalisations conservés. Ni logo, ni lettrage de marque : girouette vide, plaques sans texte.

## État

Jouable sur Web et Godot en Low, Standard et xHigh, modes Classique, Fury et Nawak.

| Qualité | Triangles hors roues | Maillages | Matières | DFV gzip (octets) | GLB (octets) | WHEELCLASH |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 51 760 | 53 | 23 | 487 266 | 2 507 508 | 0 |
| xHigh | 167 180 | 53 | 23 | 1 429 610 | 6 703 800 | 0 |

Échelle × 1,38 appliquée une seule fois, à l'export. Limites : 50 000 (tolérance 2 000) en Standard, 200 000 (150 000 visés) en xHigh. La tolérance Standard (+1 760) paie surtout le moteur (1 732 triangles, jamais dessiné en jeu ; sans lui, 50 028), puis la coque et le poste. Au-delà de 150 000 en xHigh (+17 180) : moteur 12 496, coque 6 550, poste 10 818, salle 10 470, contre 126 846 pour la carrosserie.

![Planche](vehicules/bs.jpg)

## Coût (29 décembre 2026)

`realisme_web.js` à huit (`g1` et sept `bs`), arène 6, xHigh, 960 × 540, Chromium sans GPU (rendu logiciel, 4 cœurs), trois paires avant/après en alternance ; seule la comparaison a un sens.

| | Avant | Après |
|---|---:|---:|
| Temps d'image médian (médiane des trois passes) | 3 612 ms | 3 726 ms (+3 %) |
| Triangles de la scène | 1 438 250 | 1 558 230 |
| Chargement de la partie (trois passes) | 41,3 à 46,5 s | 44,2 à 47,7 s |
| Mémoire JavaScript | 217 à 244 Mo | 233 à 235 Mo |
| Paquet Standard / xHigh | 457 278 / 1 154 440 o | 487 266 / 1 429 610 o |

Temps d'image, chargement et mémoire mesurés avant les corrections de relecture (+1 356 triangles depuis). `hab_bs.glb.gz` (137 Ko) s'ajoute en vue cockpit. Le paquet xHigh n'est chargé que sur ordinateur (`vehTry`).

## Cotes

| Cote | Source | Modèle |
|---|---:|---:|
| Longueur aux butoirs | 8 540 mm | 8 535 mm |
| Largeur de caisse | 2 420 mm | 2 426 mm |
| Empattement | 4 600 mm | 4 600 mm |
| Porte-à-faux avant / arrière | 1 120 / 2 820 mm | 1 114 / 2 821 mm |
| Hauteur du pavillon | 2 870 mm | 2 867 mm |
| Hauteur sur trappes / sur galerie | 2 940 mm / sans cote | 2 911 / 3 063 mm |
| Pneus | 8.25-20 | rayon 453 mm, largeur 210 mm |

Hauteur : 2 870 mm est le pavillon nu ; 2 940 mm correspond, selon toute vraisemblance, à un car équipé en toiture. Les photos calées confirment le pavillon à 2 870 mm.

## Références (hors dépôt)

Consultées pour mesurer, jamais versées dans le dépôt. Toutes sont protégées par le droit d'auteur, sans licence libre trouvée.

- Photos : fotobus.msk.ru, vues 3738171, 3690274, 3690264, 3063698, 2635107, 2948438, 3539887, 3552210, 3739026 et 3808368.
- [Musée hongrois des transports](https://www.kozlekedesimuzeum.hu/en/news/a-new-piece-of-the-collection-an-ikarus-311) : article sur l'Ikarus 311 et galerie d'images, habitacle compris.
- [oldikarus.hu](https://oldikarus.hu/fooldal/31-311/) : histoire et données du 31 et du 311.
- Dessin de l'Ikarus 30 (old-ikarus.hu) et page Ikarus 31 de Wikipédia en hongrois : cotes seulement, autre génération.
- Essai de presse origo.hu : moteur Csepel D 414, 70 kW, pneus 8.25-20.

Aucun plan coté ni vue de dessus du 311 n'a été trouvé.

## Modèle (`tools/blender/blend_cars.py`, bloc `BS-BEGIN` … `BS-END`)

- `BsSkin` : caisse en une surface continue (faces, flancs, pavillon bombé), dont les découpes suivent la tôle.
- `bs_geo`, `hullfix_bs` : baies, portes, trappes, calandre et passages de roue percés dans cette surface.
- `bs_x` : baguettes et gouttières balayées sur la tôle, calandre, nacelles de phares, pare-chocs, porte à quatre vantaux, galerie, trappes de toit, échelle.
- `bs_cabine` : `bs_coque` (coque étanche), `bs_amenagement` (salle), `bs_poste` (poste de conduite), `bs_moteur` (moteur), et la clé `mur` (`bs_mur`).
- `rim_bs` : enjoliveur ajouré. `tools/blender/jante.py` en tire `rim_bs.jpg` pour les deux jeux.

Coque, salle et capot moteur intérieur se déforment avec la caisse. Le poste de conduite reste rigide, comme le pilote. La garniture n'a qu'une face, tournée vers l'intérieur : de l'extérieur, elle ne perce jamais une tôle enfoncée.

## Coque étanche (clés `tient`, `mur`)

Autocar à fond continu, sans capot ni coffre ouvrant : parois doublées, découpées aux baies exactes avec feuillures et lèvres derrière les vitres, pavillon, plancher, quatre coffres de roue à deux faces, marchepied, encadrement et doublure de la porte, coffre arrière, puits et capot moteur, cloison avant pleine largeur derrière le radiateur.

| `etancheite_web.js`, pire des 13 états et de 3 tirages (‰ dedans / dehors) | Avant | Après |
|---|---:|---:|
| Standard | 3,13 / 0,20 | 0,05 / 0,03 |
| xHigh | 2,75 / 0,17 | 0,06 / 0,01 |
| Salle entière, `salle=6.0`, un tirage (après) | — | 0,03 / 0,00 (q1), 0,05 / 0,00 (q3) |

Aucun rayon « percé ». Le banc ne sondait que le poste : l'argument `salle=6.0` allonge départs et cibles jusqu'au fond du car.

## Moteur

Csepel D-414 : quatre cylindres en ligne diesel à préchambre, atmosphérique, refroidi par eau, 5 517 cm³, 95 ch à 2 300 tr/min, monté en long à l'avant entre le conducteur et le convoyeur, sous un capot matelassé. Pompe d'injection et tuyaux côté convoyeur, filtre à air côté conducteur, d'après photo. Boîte à cinq rapports au milieu du car, reliée par un arbre. Sources : [essai origo.hu](https://origo.hu/auto/20120704-retro-mobil-ikarus-311-1969-veteran-teszt.html), [rollingtons.hu](https://rollingtons.hu/2020/10/09/allolampas-trambusz/). Estimé : alésage et course, tracé des collecteurs, radiateur, filtre à air, batteries et toutes les cotes des organes.

Rangé dans le groupe `malle` (moteur avant sans capot) : les deux jeux en tirent le bloc rigide, et fumée et feu partent de sa place. Aucun ne le dessine (`coreOf`, `_setup_hid`) : sur cet autocar, sans capot, il ne se voit pas en jeu. Radiateur, cloison avant et boîte à vitesses sont des pièces ordinaires ; la boîte, l'arbre et les batteries, entre le fond et le plancher, ne sont visibles de nulle part.

## Habitacle et vue cockpit

- Salle : banquettes brunes à deux places et banquette du fond, mains courantes, filets à bagages, rideaux, tapis rayé, plafond nervuré et lampes.
- Poste : planche en tôle grise (`ck_panel` en vue cockpit), face des instruments inclinée de 43° vers le conducteur, compteur 0 à 100 (échelle estimée, graduations sans chiffres) et cinq cadrans, platine à tirettes, grille des vitesses, radio, tuyaux de chauffage, pare-soleil replié, capot moteur à poignées.
- `hab_bs.glb` (clé `hab`, fiche dans `habitacle_ck.py`) : lois de bras `truck`, jante du kit de rayon 0,235 (50 cm réels), aiguilles vivantes du compteur et de la température.
- Écarts assumés pour les mains : branches du volant tournées (deux presque horizontales, une en bas) et plongeantes ; levier décalé de 8 cm vers la droite du conducteur.

## Recouvrement

| Contrôle | Résultat |
|---|---|
| 110 points triangulés sur cinq photos, distance à la surface du modèle | médiane 7,3 mm, moyenne 17,8 mm, 90 % sous 30,2 mm, pire 305 mm |
| Superposition sur quatre photos calées | contours de caisse, baies, baguettes, roues et optiques à quelques pixels, contrôle visuel |
| Zébrures | continues sur les faces, les flancs et le pavillon |

**IoU de 98,5 % et courbes à 800 px/m : non certifiés.** Ces seuils demandent un plan orthographique, introuvable pour le 311. Les trois points à plus de 10 cm sont mal placés par la triangulation, donc non retenus pour corriger le modèle. Le dessus et la disposition exacte de la galerie sont estimés d'après des vues obliques.

## Données de jeu

- Inchangés : masse 3 800 kg, moteur, boîte, adhérence, points de vie, gabarit de choc.
- Aspect : `rk` 0,56 → 0,655 (diamètre visible de la jante) et `rim:'bs'`.
- Fumée, feu et suie : `eng` déplacé sur le moteur réel, `[-0,07 ; 1,08 ; 3,48]`.
- Dégâts : `bs` ajouté à `FLUSH` (détails affleurants) et à `LONGF` / `LONG_FRAME` (pièces longues coupées en tronçons de 90 cm, qui plient avec la caisse).

### Écart de motorisation, non corrigé

| | Véhicule réel | Jeu |
|---|---|---|
| Moteur | Csepel D-414, quatre cylindres diesel | six cylindres diesel (`cyl`) |
| Puissance | 95 ch (70 kW) | 145 ch |
| Couple | non recoupé | 490 N·m à 1 300 tr/min |

La correction rendrait le car plus lent et changerait son bruit. Elle touche l'équilibre du jeu : à traiter à part, sur décision du propriétaire.

## Limites

- Essais en rendu logiciel seulement : ni iPhone, ni Mac, ni carte graphique réelle, ni multijoueur.
- `tools/test_web_vehicle_packages.js` échoue, à l'identique sur `main` : il attend tous les modèles chargés d'avance.
