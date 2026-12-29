# Effe-560 · tw

Dépanneuse intégrée sur Ford F-650 Super Duty 2017-2021, cabine simple, empattement 158 pouces : V8 diesel 6,7 L, 4x2, roues arrière jumelées, volant à gauche. Catégorie Camions, jaune `0xf0a80c`. Aucun logo ni nom de constructeur ou de carrossier sur le modèle.

![Planche](vehicules/tw.jpg)

## État

Refonte complète de la géométrie, dans les deux jeux. Identifiant, nom, catégorie et personnalisations inchangés.

| Qualité | Triangles | Objets | Matières | DFV gzip (octets) | GLB (octets) | WHEELCLASH |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 50 118 | 55 | 24 | 473 352 | 2 594 108 | 0 (525 objets testés) |
| xHigh | 173 145 | 55 | 24 | 1 488 814 | 7 875 652 | 0 (1 024 objets testés) |
| Avant coque, moteur et intérieur, Standard | 44 040 | 55 | 23 | 388 634 | 2 248 384 | 0 |
| Avant coque, moteur et intérieur, xHigh | 122 928 | 55 | 23 | 996 312 | 5 530 248 | 0 |

Habitacle de la vue cockpit : `hab_tw.glb`, 16 900 triangles environ, 373 321 octets compressés, chargé seulement pour cette vue. En xHigh, les 23 000 triangles au-delà de 150 000 vont au moteur (32 500 en tout) ; l'habitacle en prend 23 000 environ et les garnitures de porte 5 000. Standard dépasse sa limite de 118 triangles, dans la tolérance.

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
- `tw_interieur` : habitacle, coque, moteur et pilote ; détail plus bas.
- Grue et lève-roues sont fixes et repliés : aucun jeu de remorquage.

Pièces arrachables : calandre, pare-chocs, rétroviseurs, marchepieds, échappement, coins arrière, arceau, gyrophares, grue, lève-roues et béquilles, bavettes. L'arceau est une pièce distincte de la grue ; les gyrophares tombent avec lui.

## Coque étanche

La cabine est fermée de toutes parts, sur les bases de `g1` : tablier et auvent, plancher à tunnel de boîte, cadres de porte, doublure du pare-brise, dos de cabine, demi-blocs avant avec joues de passage de roue, façade de radiateur (`tw_etanche`). Elle plie avec la tôle et reste présente quand rien n'est ouvert. Le capot a son dessous (`tw_capotd`), chaque porte sa garniture. Les garnitures d'arche avant communes ont été retirées : elles dépassaient au-dessus du capot. Le camion n'a pas de coffre : les caissons de la carrosserie restent fermés.

## Moteur

V8 diesel de 6,7 litres à 90°, 99 × 108 mm, avant longitudinal, soupapes en tête, bloc en fonte à graphite compact et culasses en aluminium. L'admission passe par l'extérieur des couvre-culasses ; l'échappement et le turbo unique à géométrie variable sont dans le V. Refroidisseur d'air à eau, deux circuits d'eau, injection à rampe commune, boîte automatique à six rapports.

- **Sources** : manuel du conducteur F-650/F-750 2018 (vue du compartiment, combiné), document technique du 6,7 litres (vues du moteur, cotes, architecture), brochures F-650/F-750 2019 et 2021. Hors dépôt, tous droits réservés.
- **Modelé** (`tw_moteur`) : bloc, carters, culasses, couvre-culasses, poulies, deux courroies, ventilateur, alternateur, compresseurs, pompe à eau, turbo et ses coudes, refroidisseur de gaz recyclés, collecteur, injecteurs et rampes, filtres à huile, à gazole et à air, vases, lave-glace, maître-cylindre, réservoir de direction, fusibles, durites, faisceaux, cloche et boîte.
- **Batteries** : dans le coffre du marchepied droit, comme sur le vrai camion, pas sous le capot.
- **Estimé** : épaisseurs, section des durites, position au centimètre du bloc le long du châssis, face arrière du moteur.
- **Données de jeu, signalées et non changées** : `ch` 274 correspond à la version de 270 ch ; cylindres, gazole et propulsion justes. `eng` place la fumée au-dessus de l'avant du moteur, à l'aplomb du collecteur.

## Intérieur

Cabine simple à volant à gauche, finition de travail : planche haute en vinyle noir, combiné à deux grands cadrans et quatre petits, écran central, façade argent satiné, radio, climatisation, interrupteurs auxiliaires, boutons de frein de parc jaune et d'air de remorque rouge, manomètre d'air, boîte à gants double, volant à quatre branches, levier de boîte au volant, deux pédales (boîte automatique), banquette 40/20/40 à centre tissu, ceintures, garnitures de porte, ciel, pare-soleil, rétroviseur, tapis en caoutchouc.

- **Sources** : manuel 2018 (planche, combiné diesel), brochure 2019, photos d'une annonce de dépanneuse F-750 de même cabine.
- **Vue cockpit** : `hab_tw.glb`, clé `hab`. Compte-tours, vitesse et température vivants, volant et levier tenus par le pilote, rétroviseurs vivants.
- **Estimé** : graduations des petits cadrans, touches de la radio, dessin des coutures. Aucun logo sur le volant ni sur les instruments.

## Étanchéité, moteur et intérieur : avant et après

![Avant et après](vehicules/tw-etancheite.jpg)

| Mesure | Avant (`7ca8e0e0`) | Après |
|---|---|---|
| Étanchéité, 13 états, Standard et xHigh, trois tirages | échec partout ; épave 0,70 ‰ dedans, 15 ‰ dehors | 78 sur 78 à OK ; pire cas 0,03 ‰ dedans, 0,06 ‰ dehors, percé 0 |
| Enfoncement web, bloc moteur | non mesuré | 100 % de sa longueur, recul 0, dans les trois qualités |
| Enfoncement web, avant / flanc | non mesuré | 18 à 19 % / 18 cm |
| Morceaux flottants, tout arraché (VIDE) | 1 en Standard | 0 en Low, Standard et xHigh, Web et Godot |
| Silhouette avant, arrière, dessus, profil | | 100 / 100 / 99,99 / 98,1 % de recouvrement avec l'avant ; médiane 0 mm |
| Huit exemplaires, xHigh web, moyenne par image | 5,60 s | 5,76 s (+ 3 %) |
| Huit exemplaires, Standard web, moyenne par image | 1,88 s | 2,10 s (+ 12 %) |
| Partie prête, xHigh / Standard web |  41,6 s / 8,6 s | 44,8 s / 8,2 s |

Temps : rendu logiciel SwiftShader, quatre cœurs Xeon 2,1 GHz, 1 280 × 720, sans carte graphique ; quatre séries de douze images par version, dispersion de 10 % environ. Ils ne disent rien des images par seconde sur un appareil réel. Deux des quatre séries « après » précèdent les dernières retouches (167 325 triangles).

L'écart de profil vient du seul passage de roue avant : les garnitures communes dépassaient, la joue de `tw` suit la tôle.

**Reste visible** : en Low, porte arrachée, l'habitacle est masqué par une plaque pleine (règle commune aux véhicules) ; deux petits coins de tôle sous l'auvent, capot parti ; quadrillage d'ombre en Standard (rendu commun).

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

