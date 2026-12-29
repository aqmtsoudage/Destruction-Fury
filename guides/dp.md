# Fusée Fighteur · dp

Camion-benne de chantier 6x4 : Mitsubishi Fuso Fighter FN2428K Euro 6, cabine courte avancée, deux ponts arrière moteurs, roues arrière jumelées, conduite à droite. Catégorie Camions, bleu `0x24609a`. Aucun logo ni lettrage de marque : insigne hexagonal inventé, plaques vierges.

![Planche](vehicules/dp.jpg)

## État

Refonte complète de la géométrie, dans les deux jeux. Identifiant, nom, catégorie, couleur, masse et moteur inchangés.

| Qualité | Triangles | Objets | Matières | DFV gzip (octets) | GLB (octets) | WHEELCLASH |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 48 818 | 53 | 25 | 475 162 | 2 393 992 | 0 (242 objets testés) |
| xHigh | 147 160 | 53 | 25 | 1 285 743 | 5 838 584 | 0 (378 objets testés) |
| Ancien, Standard | 25 301 | 52 | 28 | 232 819 | 1 613 396 | |
| Ancien, xHigh | 81 926 | 52 | 28 | 601 920 | 3 310 752 | |

Le Low charge le paquet Standard. Échelle × 1,38 appliquée une seule fois : au chargement sur le web, dans `dfv_to_glb.py` pour Godot.

## Références (hors dépôt)

- **Cotes et plan** : [page constructeur FN2428K](https://www.fuso.co.nz/node/341), [fiche FN2428 MWB Euro 6, version 7.0](https://www.datocms-assets.com/150984/1778551014-fuso21_fn2428_mwb_euro6_spec_sheet_7-0-lr.pdf). Le plan coté au 1:50 est vectoriel : tracés extraits, sans flou de pixel. Une seule vue exploitable, le **profil du châssis-cabine**.
- **Face** : [photo constructeur du Fighter 1627](https://www.fuso.com.au/trucks/fighter), 4 510 × 2 537 px. C'est un 4x2 à la **même cabine** ; appareil retrouvé à 6,4 m, soit 1,3 mm par pixel sur la calandre. Contrôle croisé : [fiche Fighter 2427 Euro 6](https://www.fuso.com.au/siteassets/media/documents/spec-sheets/fighter/fighter-2427-6-speed-auto-e6.pdf).
- **Benne, arrière, habitacle** : annonces de camions-bennes Fighter FN, [25213856](https://www.turners.co.nz/Trucks-Machinery/Used-Trucks-and-Machinery-for-Sale/fuso/fighter-fn2428/25213856), [26877429](https://www.turners.co.nz/Trucks-Machinery/Used-Trucks-and-Machinery-for-Sale/fuso/fighter/26877429), [25391786](https://www.turners.co.nz/Trucks-Machinery/Used-Trucks-and-Machinery-for-Sale/mitsubishi-fuso/fighter/25391786), et photos d'annonces Trade Me 6263022016, 5373109673 et 4330168218.
- **Base du dépôt** : [PR 58](https://github.com/aqmtsoudage/Destruction-Fury/pull/58), commit a79786fe.

Documents et photos sous droits réservés, licences non relevées : ils ont servi à mesurer. **Ni plan ni photo dans le dépôt.**

| Cote | Valeur | Origine |
|---|---:|---|
| Longueur du châssis-cabine | 7,515 m | constructeur |
| Largeur | 2,470 m | constructeur |
| Hauteur de cabine | 2,675 m | constructeur |
| Empattement au centre du tandem | 4,300 m | constructeur |
| Entraxe du tandem | 1,320 m | constructeur |
| Voies avant et arrière | 1,925 et 1,850 m | constructeur |
| Pneus, jantes | 11R22.5, acier 22,5 × 8,25, 10 goujons | constructeur |
| Benne : longueur, largeur, hauteur des ridelles | 4,99 × 2,47 × 0,90 m | **photos, ± 2 à 3 cm** |

Les cotes constructeur sont celles du châssis-cabine. La benne est l'œuvre d'un carrossier et change d'un camion à l'autre : celle-ci réunit des formes relevées sur plusieurs photos, ce n'est pas un modèle de catalogue.

## Modèle (`tools/blender/blend_cars.py`, bloc `DP-BLOCK`)

- `DpSkin`, `DpBump` : cabine et pare-chocs en surfaces continues. `DP_C` : contours de vitres et de portes ajustés sur le plan. `hullfix_dp` : vitrages, calandre, optiques et passages de roue creusés dans la tôle.
- `dp_face`, `dp_flancs`, `dp_x` : calandre alvéolée en retrait, optiques à cavité et stries, antibrouillards, clignotants, feux de gabarit, essuie-glaces, pare-soleil, rétroviseurs principaux et grand-angle sur bras, poignées, marchepieds.
- `dp_chassis` : longerons en U, traverses, ressorts à lames, deux ponts, arbres de transmission, réservoir, batteries, réservoirs d'air, échappement Euro 6, garde-boue, bavettes, protections latérales et barre anti-encastrement.
- `dp_benne`, `dp_usure` : ridelles pliées à deux rails et goussets, auvent, faux-châssis, traverses, vérin télescopique frontal, porte à trois panneaux, charnières et verrous. Parois de 28 mm, benne vide. Rayures, arêtes polies et oxyde en géométrie : les matières du jeu sont unies.
- `dp_habitacle` : planche, instruments, volant à quatre branches, sélecteur, pédales, deux sièges et assise centrale rabattue ; pilote commun.
- `rim_dp` : jante acier à dix perçages et dix goujons, texture `rim_dp.jpg` propre à chaque jeu.
- La benne reste en position de transport : aucun basculement.

Pièces arrachables : pare-chocs, pare-soleil, calandre, rétroviseurs, marchepieds, échappement, bavettes, antenne, optiques, benne.

## Tandem à 1,32 m

L'ancienne refonte tenait à 1,40 m parce que l'entraxe était fixé dans le code. Ce n'est plus le cas : la clé `tsp` le règle par véhicule (1,40 par défaut). `dp` prend **1,32**, sa cote réelle, dans les deux jeux et dans l'export. Aucun compromis restant. La physique garde une seule paire de points d'appui, au centre du tandem.

Les roues suivent les voies réelles (`voies=1`, exporté en `wxa`). Le jeu web l'ignorait pour les roues jumelées ; corrigé pour les tandems seulement, donc pour `dp` seul.

## Contrôle mesuré

Profil contre le plan constructeur, 800 px/m :

| Zone | Recouvrement | Objectif 98,5 % |
|---|---:|---|
| Cabine | 99,2 % | oui |
| Cabine et pare-chocs | 99,1 % | oui |
| Avant complet, roue comprise | 97,9 % | **non** : pneu à rayon libre dans le jeu, écrasé sur le plan |

| Courbe, profil | Médiane (mm) | Moyenne (mm) |
|---|---:|---:|
| Cabine (92 % sous 10 mm) | 2,5 | 3,8 |
| Vitre de porte | 2,5 | 5,0 |
| Pare-chocs | 3,8 | 12,4 |
| Rétroviseur | 2,5 | 4,4 |
| Marchepied | 3,8 | 4,0 |
| Jupe | 2,5 | 3,0 |
| Garde-boue | 3,5 | 4,5 |
| Clignotant | 1,2 | 1,4 |
| Jante | 2,5 | 4,7 |

**Médiane de 2 mm et moyenne de 3 mm : atteintes sur le clignotant seulement**, approchées ailleurs. Le pare-chocs garde la moyenne la plus forte.

Face contre la photo recalée : pare-brise, calandre, phares, antibrouillards, prise d'air, médianes de 1,3 à 2,6 mm et moyennes de 2,4 à 3,8 mm. Silhouette 98,2 %, **sous l'objectif** : le détourage hésite entre montants blancs et ciel, et le pare-soleil est environ 15 mm plus haut que sur la photo, mais conforme au plan.

**Arrière et dessus : non certifiés**, faute de plan. Formes et cotes d'après photos.

Zébrures continues sur la face et les flancs. Braquage de ± 41° et débattement de + 50 mm : aucun contact entre roues, caisse, benne et châssis. En butée, à + 100 mm, le pneu touche le garde-boue avant et, à l'arrière, les traverses de benne.

## Données de jeu

Seules `tsp:1.32` et `rhd:1` s'ajoutent, et `rim` dans Godot (déjà présent sur le web). Masse 4 000 kg, propulsion, boîte, couple, adhérence, blindage et maniabilité inchangés. `rhd` place la caméra, le volant et les mains à droite, comme le modèle.

| Banc web, avant puis après | Résultat |
|---|---|
| 0-30, 0-50, 0-50 dans la boue, recul, arrêt | identiques |
| Points de vie perdus sur les six chocs | identiques (49,2 / 25,2 / 37,2 / 54,12 / 0 / 77,9) |

## Coût d'affichage

Banc web, rendu logiciel, huit camions très abîmés dans le champ, en images par seconde (valable en relatif seulement) :

| | Ancien `dp` | Nouveau `dp` | Bus `bs` (avant sa refonte) | Toupie `mx` | Fourgon `u5` |
|---|---:|---:|---:|---:|---:|
| Low | 1,9 | 1,2 | 1,2 | 1,5 | 0,9 |
| Standard | 1,3 | 0,8 | | | |

Le camion est plus lourd qu'avant, dans la fourchette des autres véhicules. Aucune mesure sur appareil réel.

## Limites

- En choc frontal très violent, la planche de bord apparaît à travers la face écrasée : une cabine avancée n'a que 40 cm devant elle, et l'habitacle ne se déforme pas.
- La vue cockpit garde le tableau de bord commun du jeu.
- Aucun essai sur iPhone, PC ou carte graphique réels, ni en multijoueur.
