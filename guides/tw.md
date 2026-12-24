# Effe-560 · tw

Dépanneuse intégrée sur Ford F-650 Super Duty 2017-2021, cabine simple, empattement 158 pouces : V8 diesel 6,7 L, 4x2, roues arrière jumelées, volant à gauche. Catégorie Camions, jaune `0xf0a80c`. Aucun logo ni nom de constructeur ou de carrossier sur le modèle.

![Planche](vehicules/tw.jpg)

## État

Refonte complète de la géométrie, dans les deux jeux. Identifiant, nom, catégorie et personnalisations inchangés.

| Qualité | Triangles | Objets | Matières | DFV gzip (octets) | GLB (octets) | WHEELCLASH |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 44 040 | 55 | 23 | 388 634 | 2 248 384 | 0 (258 objets testés) |
| xHigh | 122 928 | 55 | 23 | 996 312 | 5 530 248 | 0 (332 objets testés) |
| Ancien, Standard | 29 044 | 75 | 33 | 239 091 | 1 765 704 | |
| Ancien, xHigh | 85 236 | 75 | 33 | 587 338 | 3 194 552 | |

Le Low charge le paquet Standard. Échelle ×1,38 appliquée une seule fois : au chargement sur le web, dans `dfv_to_glb.py` pour Godot.

## Ce qui vient du constructeur, ce qui vient du carrossier

| Partie | Source |
|---|---|
| Châssis nu, cabine, capot, calandre, phares, pare-chocs, marchepied | documents Ford F-650/F-750, millésimes 2018 à 2021 |
| Caissons, plateau, grue, lève-roues, béquilles, arceau, pupitres | photos d'une dépanneuse intégrée de 12 tonnes américaines, sur la même face avant |

Le camion photographié est un F-750 à cabine allongée, empattement 203 pouces. Sa face avant et sa cabine jusqu'aux portes sont communes au F-650 ; la carrosserie est raccourcie de 1,106 m devant l'essieu arrière pour l'empattement de 158 pouces. Ce raccourcissement est une adaptation, pas un modèle de catalogue relevé. Rien ne vient du F-550, dont la cabine et l'avant diffèrent.

## Références (hors dépôt)

- **Cotes Ford** : [F-650/F-750 2019](https://xr793.com/wp-content/uploads/2018/12/2019-Ford-F-650-750.pdf), [F-650/F-750 2021](https://xr793.com/wp-content/uploads/2020/03/2021-Ford-F650-F750.pdf), [guide des carrosseries 2018](https://pictures.dealer.com/kellehermotorfordfd/4aadb6ca0a0e09a772ab9b79f87d3f5b.pdf). Documents Ford, tous droits réservés.
- **Photos de la carrosserie et de la face avant** : [annonce Zip's, dépanneuse de 12 tonnes sur F-750](https://zips.com/major-equipment-detail/2024-chevron-512-12-ton-wrecker-ford-f7-uv23074). Tous droits réservés, licence non relevée : elles ont servi à mesurer.
- **Écartés** : [aperçu getoutlines 28822](https://getoutlines.com/vector-drawings/28822/2016-2026-ford-f-650-drawings) (cabine allongée, environ 5 % d'écart avec les cotes) ; [the-blueprints 24267](https://the-blueprints.com/vectordrawings/show/24267/ford_f-650_super_duty) (ancienne face avant).
- Aucun plan, aucune photo dans le dépôt.

| Cote | Valeur |
|---|---:|
| Empattement | 4,013 m |
| Porte-à-faux avant | 1,026 m |
| Châssis nu | 6,284 m |
| Pare-chocs à l'arrière de cabine | 2,906 m |
| Largeur aux ailes avant | 2,426 m |
| Largeur du cadre | 34 pouces |
| Hauteur, feux de toit compris | 2,398 m |
| Pavillon, tôle | 2,39 m environ (2,27 m sur l'ancien modèle) |

## Modèle (`tools/blender/blend_cars.py`, bloc `TW-BLOCK`)

- `TwNap`, `TwKit`, `TwCab` : surfaces paramétrées et assemblage. `tw_coque`, `tw_flanc`, `hullfix_tw` : cabine, capot, ailes et caissons, ouvertures comprises.
- `tw_avant` : calandre, nid d'abeille, feux de travail, optiques, vitrages, pare-chocs percé, plaque vierge. `tw_retros` : rétroviseurs sur bras.
- `tw_chassis` : longerons, essieux, transmission, ponts, réservoirs, marchepieds, échappement.
- `tw_arriere` : plateau, pupitres à leviers, grue à flèche, treuils, câbles, vérins, lève-roues replié, béquilles, manilles, arceau et rampe de gyrophares.
- `rim_tw` : jantes aluminium 22,5 pouces à dix trous, bombées à l'avant, creuses à l'arrière pour les roues jumelées (`docs/tex/rim_tw.jpg`).
- `tw_habitacle` : planche haute, volant, banquette 40/20/40 et garnitures ; vitrages et pilote communs du jeu.
- Grue et lève-roues sont fixes et repliés : aucun jeu de remorquage.

Pièces arrachables : calandre, pare-chocs, rétroviseurs, marchepieds, échappement, coins arrière, arceau, gyrophares, grue, lève-roues et béquilles, bavettes. L'arceau est une pièce distincte de la grue ; les gyrophares tombent avec lui.

## Contrôle mesuré

**Recouvrement de 98,5 % et médiane de 2 mm : non certifiés.** Aucun plan coté du véhicule complet n'a été trouvé. Le modèle est calé sur des photos, à 5 à 7,5 mm par pixel : la source est plus grossière que la tolérance demandée.

Contours projetés sur les photos, distance au bord d'image le plus proche, en millimètres. Cette méthode sous-estime l'écart réel, puisqu'elle retient toujours le bord le plus proche.

| Contour | Médiane | Moyenne | 90 % sous |
|---|---:|---:|---:|
| Pare-brise | 11 à 12 | 12 à 14 | 28 à 31 |
| Vitre de porte, vue de trois quarts et de côté | 6 à 8 | 11 à 24 | 23 à 48 |
| Vitre de porte, vue de face | 21 | | |
| Phare | 5 | 4 à 5 | 9 à 10 |
| Tour de calandre | 9 à 10 | 15 à 18 | 35 à 37 |
| Ouverture centrale de calandre | 4 à 10 | 13 à 15 | 46 à 47 |
| Ouvertures latérales de calandre | 4 à 6 | 5 à 7 | 9 à 18 |
| Ouvertures du pare-chocs | 4 à 5 | 5 à 6 | 9 à 16 |
| Arche avant | 7 à 10 | 9 à 11 | 20 à 22 |

Positions d'appareil retrouvées à 1,0 à 2,1 pixels près. Zébrures continues sur le capot, les ailes et les portes.

## Données de jeu

Masse 3 500 kg, V8 diesel, propulsion, couple, boîte, adhérence et points de vie inchangés.

| Donnée | Avant | Après | Raison |
|---|---:|---:|---|
| `cgF` | 0,397 | 0,472 | place l'essieu avant à son porte-à-faux réel, 1,026 m |
| `cabH` | 0,58 | 0,70 | pavillon à sa hauteur réelle |
| `rim` | commune | `tw` | jante propre |

Effet mesuré au banc de conduite web :

| Essai | Avant | Après |
|---|---:|---:|
| 0-30 km/h | 0,99 s | 0,99 s |
| 0-50 km/h | 2,07 s | 2,07 s |
| Boue | 3,17 s | 3,17 s |
| Marche arrière | 1,23 s | 1,23 s |
| Arrêt | 6,51 m | 6,51 m |
| Cap pris en virage | 75° | 77° |
| Dérive | 6° | 7° |

