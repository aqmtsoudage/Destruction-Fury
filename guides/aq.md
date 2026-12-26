# La Catapulte · aq · Audi Sport quattro (B2), version route de 1984

## État

Jouable sur Web et Godot en Low, Standard, High et xHigh, modes Classique, Fury et Nawak. Catégorie Classics, famille physique `car`, transmission intégrale.

| Qualité | Triangles hors roues | Maillages | Matières | DFV gzip (octets) | GLB (octets) | WHEELCLASH |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 49 206 | 45 | 25 | 483 325 | 2 408 048 | 0 (420 objets) |
| xHigh | 144 538 | 45 | 25 | 1 309 293 | 5 561 812 | 0 (450 objets) |

![Planche](vehicules/aq.jpg)

## Références

- **Homologation** : [fiche FIA B-264](https://historicdb.fia.com/sites/default/files/car_attachment/1601077801/homologation_form_number_264_group_b.pdf), valable au 1er mai 1984, pages de base avec photos de la voiture de route. Longueur 4 160 mm, largeur 1 790 et 1 780 aux axes, empattement 2 204, porte-à-faux 974 et 982 ; cinq cylindres 2 134 cm³ (79,3 × 86,4), quatre soupapes par cylindre, turbo ; rapports 3,500 / 2,083 / 1,368 / 0,962 / 0,821, pont 3,875 ; jantes de 15 pouces. Extensions de compétition ignorées.
- **Voies, masse, pneus** : [audiquattrofan.de](http://www.audiquattrofan.de/audiquattrofan/deutsch/aqsport84-85.html), voies 1 516 et 1 492 mm, 750 kg avant et 550 arrière, jantes 9J × 15 ; [ultimatespecs.com](https://www.ultimatespecs.com/car-specs/Audi/222/Audi-Quattro-Sport.html), 1 298 kg, 306 ch, 350 N·m à 3 700 tr/min, 248 km/h ; [auto-data.net](https://www.auto-data.net/en/audi-quattro-typ-85-sport-2.1-20v-turbo-306hp-4901), 1 273 kg.
- **Photos** (RM Sotheby's, voitures de route) : [Monterey 2025](https://rmsothebys.com/auctions/mo25/lots/r0016-1984-audi-sport-quattro/), rouge, série principale de mesure ; [Arizona 2025](https://rmsothebys.com/auctions/az25/lots/r0077-1984-audi-sport-quattro/), [Arizona 2024](https://rmsothebys.com/auctions/az24/lots/r0024-1984-audi-sport-quattro/), [Monaco 2022](https://rmsothebys.com/auctions/mc22/lots/r0039-1984-audi-sport-quattro/), [Villa Erba 2017](https://rmsothebys.com/auctions/ve17/lots/r162-1985-audi-sport-quattro/) en complément.

Photos sous droits réservés : mesures seulement, **ni plan ni photo dans le dépôt**.

### Points vérifiés

- **« Raccourcie de 240 mm » est inexact pour l'empattement** : la fiche FIA donne 2 204 mm, contre 2 524 pour l'Ur-quattro, soit **320 mm** de moins. 240 mm correspond à l'écart de longueur totale (4 404 → 4 160).
- **Hauteur** : 1 344 à 1 345 mm publiés ; la voiture photographiée mesure environ 1 320 mm au pavillon une fois les appareils calés. Le modèle suit les photos.
- **Rouge** : teinte mesurée sur les photos en prenant une portière blanche du même décor pour repère, puis adoucie. **Estimation**, le code d'origine de la voiture n'est pas confirmé.
- **Aucun plan quatre vues de la version route n'a été trouvé** ; les dessins disponibles montrent l'Ur-quattro ou la S1.

## Modèle (`tools/blender/blend_cars.py`, bloc `AQ-BLOCK`)

- `AQSkin` : caisse d'une seule surface continue définie par une fonction (capot plongeant, ailes élargies, pavillon, montants). `AQBump` : boucliers avant et arrière, même méthode. `hullfix_aq` pose les ouvertures et les joints aux contours relevés sur les photos.
- `aq_x` : calandre à lamelles, optiques rectangulaires, ouïes et persiennes de capot, écopes, feux fumés, bandeau nervuré, aileron, double sortie d'échappement, rétroviseurs, essuie-glaces, antenne.
- `aq_habitacle` : planche à casquette, instruments, volant, console, sièges à dossier haut, garnitures, banquette étroite et plage arrière.
- `rim_aq` : jante modelée puis cuite par `jante.py` dans `rim_aq.jpg`.
- Emblème fictif (disque et flèche de catapulte) ; plaques vides ; aucun nom ni anneau.

## Contrôle mesuré

Méthode : appareils des photos calés sur des repères du modèle (résidu 1,9 à 3,0 px), puis rendu du modèle par le même appareil.

| Vue | IoU, contour relevé à la main | Part du contour relevée | IoU, détourage automatique | Courbes : médiane | moyenne | sous 10 mm |
|---|---:|---:|---:|---:|---:|---:|
| Profil droit | 99,03 % | 59 % | 97,73 % | 2,3 mm | 4,8 mm | 86 % |
| Profil gauche | 99,27 % | 59 % | 97,49 % | 3,3 | 5,0 | 88 % |
| Face | 98,53 % | 25 % | 97,94 % | 2,3 | 2,4 | 100 % |
| Dos | 98,72 % | 42 % | 98,40 % | 3,4 | 3,2 | 98 % |
| 3/4 avant | | | 98,30 % | 1,9 | 4,3 | 89 % |
| 3/4 arrière | | | 98,52 % | 3,0 | 3,4 | 96 % |

- **IoU de 98,5 %** : atteint sur les quatre vues avec le contour relevé à la main, dont une partie seulement est lisible (ombres, pneus et sol noirs). Le détourage automatique, plus bruité, reste entre 97,5 et 98,5 % et ne l'atteint pas partout.
- **Courbes** (objectifs : médiane 2 mm, moyenne 3 mm, 90 % sous 10 mm) : médiane atteinte sur une vue, moyenne sur une vue, 90 % sur trois vues. **Objectifs non atteints dans l'ensemble.** Un pixel vaut 1,1 à 2,3 mm.
- Pièces les moins justes : boucliers vus de profil (médiane 5,2 à 7,3 mm). Vus de face et de dos, ils sont à 3,2 et 2,4 mm.

Zébrures relues sur la géométrie xHigh finale : bandes continues sur capot, pavillon, portes et malle. Restent de légères ondulations sur l'épaule de l'aile arrière.

## Données de jeu

- 1 298 kg, 306 ch à 6 700 tr/min, 350 N·m à 3 700, pointe 248 km/h, poids sur l'avant 57,7 %, répartition du couple 50/50. Rangée entre `ec` (1 275 kg) et `d1` (1 300 kg).
- Régime maximal 7 300 tr/min, temps de réponse du turbo 0,65 s (le plus long de la catégorie avec les mêmes règles), Cx 0,43, hauteur du centre de gravité 0,64 m : **estimés**.
- Couple en jeu et notes calculés par la loi commune ; aucune règle ni autre véhicule modifiés.

| Banc de conduite | 0-30 | 0-50 | 0-50 boue | Arrêt depuis 50 | Cap | Dérive |
|---|---:|---:|---:|---:|---:|---:|
| `aq` | 0,89 s | 1,34 s | 1,69 s | 4,9 m | 76° | 4° |
| `ec` | 0,90 s | 1,38 s | 1,73 s | 4,8 m | 93° | 8° |
| `d1` | 1,01 s | 1,55 s | 1,78 s | 4,9 m | 80° | 5° |

- **Son** : le jeu n'avait pas de cinq cylindres. [gen_i5.py](../tools/sounds/gen_i5.py) fabrique `eng_i5.wav` à partir de l'enregistrement du six cylindres (cinq allumages gardés sur six à chaque cycle, écarts entre cylindres, sifflement de turbine en charge). Famille `i5` propre aux moteurs `cyl: 5`, donc `aq` seule. Approximation, sans prise de son réelle ; non jugée à l'oreille.
- **Arènes** : admise dans les douze, Alaska et Pacific Fury comprises (transmission intégrale), sans changement de règle.
- L'aileron de la boutique remplace celui du modèle (`KITSP` web, `OWN_WING` Godot).

## Limites

- Objectifs de courbes non atteints dans l'ensemble ; dessus non mesuré, faute de photo zénithale.
- Aucun essai sur iPhone, Mac Intel, PC ou carte graphique réels, ni en multijoueur.
