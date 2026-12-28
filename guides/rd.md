# Baroudeur · rd

4x4 d'expédition (Land Rover Defender 110, L663, 2020 à 2024) : cinq portes, transmission intégrale, six cylindres en ligne diesel 3,0 l de 300 ch, boîte automatique, volant à gauche. Emblème (deux sommets dans un hexagone) et lettrage inventés ; aucun logo sur le volant ni sur les instruments.

## État

Jouable sur Web et Godot de Low à xHigh. Extérieur fermé : [journal](../log.md), entrées `rd` des 21, 22 et 23 décembre 2026, inchangé depuis. Coque étanche, moteur, habitacle et vue cockpit : 28 décembre 2026, méthode de la [consigne](../tools/blender/prompts/vehicule-de-reference.md), géométrie propre.

| Qualité | Triangles | Objets | Matières | DFV gzip (octets) | GLB (octets) | WHEELCLASH |
|---|---:|---:|---:|---:|---:|---:|
| Standard, avant | 41 290 | 52 | 24 | 345 030 | 1 902 908 | 0 |
| Standard | 49 997 | 54 | 25 | 444 533 | 2 410 964 | 0 |
| xHigh, avant | 146 990 | 53 | 24 | 1 025 272 | 5 017 332 | 0 |
| xHigh | 182 046 | 54 | 25 | 1 363 620 | 6 739 576 | 0 |

Répartition des triangles (avant → après) :

| Partie | Standard | xHigh |
|---|---:|---:|
| Extérieur | 40 886 → 37 742 | 138 369 → 132 607 |
| Moteur | 0 → 3 236 | 0 → 19 448 |
| Coque étanche et doublures | 0 → 5 386 | 0 → 10 848 |
| Habitacle | 404 → 2 401 | 8 621 → 14 881 |
| Garnitures de porte | 0 → 1 232 | 0 → 4 262 |

En xHigh, les 32 046 triangles au-delà de 150 000 vont au moteur, à la coque, à l'habitacle et aux garnitures ; l'extérieur en compte moins qu'avant.

## Moteur

Six cylindres en ligne diesel de 2 996 cm³, longitudinal, à l'avant ; deux turbos en série à droite, admission à gauche, rampe commune, alterno-démarreur 48 V, boîte automatique à huit rapports, transmission intégrale. Sources : [D300, Expedition Parts](https://www.expedition-parts.de/en/new-defender-dieselmotor-d300-mhev/), [fiche D300, auto-data](https://www.auto-data.net/en/land-rover-defender-110-l663-3.0-d300-299hp-mild-hybrid-awd-automatic-41217), [turbos, Engine Solutions](https://www.enginesolutionsltd.co.uk/blog/range-rover-3-0-engine-turbocharging-system-explained/), [poulie de courroie, l663.guide](https://l663.guide/issues/uk-diesel-idler-pulley-recall).

- Données de jeu inchangées et cohérentes avec ce moteur (`cyl` 6, diesel, 300 ch, 650 Nm, `awd`).
- **Estimé** : longueur du cache moteur et place exacte des accessoires, les photos de baie trouvées montrant le quatre cylindres D240. Batterie non visible sur ces photos : seules les bornes de secours sont modelées.
- Tablier à 1,100 m de l'origine (`tab`) ; fumée et feu partent du milieu de la baie, à 1,66 m.

## Modèle

`tools/blender/blend_cars.py`, bloc `RD-BLOCK` / `RD-BLOCK-END` :

- `rd_coque`, `rd_demibloc`, `rd_doublures`, `rd_volet`, `rd_tole` : coque étanche, doublures du capot et de la porte arrière, cadres noirs des vitres tenus par leurs ouvrants.
- `rd_mur` : peau de la caisse déclarée par le modèle, le toit noir échappant à la mesure automatique.
- `rd_moteur` : moteur, compartiment, refroidissement.
- `rd_portes`, `rd_sieges`, `rd_planche`, `rd_console`, `rd_volant`, `rd_plafond`, `rd_pilote` : habitacle, réunis par `rd_habitacle`.

Vue cockpit : fiche `rd` de `habitacle_ck.py`, `hab_rd.glb`, clé `hab` dans les deux jeux. Vitesse, régime et température vivants ; glaces de rétroviseur en matière `mirg`. Photos de l'habitacle et de la baie (hors dépôt) : essais [Carbuyer](https://www.carbuyer.co.uk) et [km77](https://www.km77.com).

## Contrôle mesuré

### Étanchéité

`etancheite_web.js`, 160 000 rayons par état, tirages 4242, 1111 et 7777, le plus mauvais des trois. En millièmes : depuis l'habitacle / depuis dehors / meuble ou pilote devant la tôle.

| État | Standard | xHigh |
|---|---:|---:|
| neuf | 0,00 / 0,00 / 0,00 | 0,00 / 0,00 / 0,00 |
| capot | 0,03 / 0,00 / 0,00 | 0,01 / 0,00 / 0,00 |
| hayon | 0,01 / 0,00 / 0,00 | 0,03 / 0,00 / 0,00 |
| portes | 0,01 / 0,00 / 0,00 | 0,00 / 0,00 / 0,00 |
| ailes | 0,05 / 0,01 / 0,00 | 0,01 / 0,01 / 0,00 |
| nu | 0,00 / 0,00 / 0,00 | 0,00 / 0,00 / 0,00 |
| avant | 0,04 / 0,01 / 0,00 | 0,01 / 0,01 / 0,00 |
| gros | 0,01 / 0,01 / 0,00 | 0,07 / 0,01 / 0,00 |
| coin | 0,04 / 0,04 / 0,00 | 0,05 / 0,06 / 0,00 |
| tonneau | 0,01 / 0,01 / 0,00 | 0,01 / 0,01 / 0,00 |
| arriere | 0,01 / 0,00 / 0,00 | 0,01 / 0,00 / 0,00 |
| cote | 0,00 / 0,00 / 0,00 | 0,00 / 0,01 / 0,00 |
| epave | 0,05 / 0,01 / 0,00 | 0,01 / 0,03 / 0,00 |

13 états sur 13 dans les limites, dans les deux qualités et sur les trois tirages. Mesure faite avant le rattachement de la plaque d'aile et la fusion du châssis commun (PR 277) ; contrôle rejoué après, tirage 4242, 60 000 rayons : 26 sur 26, au plus 0,10 ‰ (choc de coin, xHigh).

Avant : 763 à 850 ‰ depuis l'habitacle en Standard, qui n'avait pas d'intérieur ; en xHigh, 0,20 à 2,35 ‰, 13 états sur 13 hors limite en Standard.

### Autres bancs

- Web, OK : `mains_web` (Low à xHigh), `miroirs_web`, `pilote_web`, `enfoncement_web` (bloc à 100 %, recul 5 cm), `echappement_web` (58 véhicules), `lots_web`, `chassis_web`, `web_test` six chocs de Low à xHigh, VIDE à 0 morceau en Standard et xHigh.
- Godot, OK : `mains`, `miroirs`, `pilote`, `cockpit_fit`, `cockpit_match` (Nawak Standard, Classique xHigh), `enfoncement` (écart au web 0,1 cm), `crush_box`, `roof_crush`, `echappement`, `lots`, `damage_test` de Low à xHigh, VIDE à 0 morceau.
- `lots_web`, version finale en Standard : 1 passe sur 2 relève 4 points d'écart sur une image pour 3 admis (« léger refait », dégâts tirés au hasard) ; xHigh et Godot sans écart.
- Paquets : `test_dfv_packages.py` et `test_web_vehicle_packages.js` OK ; seul `rd` diffère.

### Coût

Web, rendu logiciel SwiftShader sur quatre cœurs, sans carte graphique (valeur relative), City, huit exemplaires, 960 × 540, 24 images, deux passes alternées.

| | Avant | Après | Écart |
|---|---:|---:|---:|
| Image, Standard | 1 043 ms | 1 080 ms | +3,6 % |
| Image, xHigh | 3 227 ms | 3 265 ms | +1,2 % |

L'écart est plus petit que la dispersion entre deux passes (jusqu'à 17 %). Habitacle visible en Standard (`intv`), seul : 1 168 ms sans, 1 226 ms avec, soit +5 % et 7 dessins de plus pour huit voitures. Chargement : aucune différence mesurable, 46 à 48 s avant l'arrivée en partie en xHigh pour les deux versions, préparation du jeu comprise.

## Limites

- Temps d'image sur carte graphique et téléphone réels : non mesuré.
- Moyeu nu quand une roue part : pièce commune aux 58 véhicules, sans disque ni étrier.
- La porte arrière du vrai véhicule s'ouvre sur le côté ; le jeu fait pivoter tous les hayons en haut. Code commun, inchangé.
- `murOf` (`docs/index.html`) et `tools/veh_mur.py` ne mesurent pas `btrim` : contourné ici par `rd_mur`, correction commune proposée dans la PR.
