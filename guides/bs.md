# Icarus 113 · bs

Autocar hongrois de 1971 (Ikarus 311.24, génération 1963–1972) : deux essieux, diesel avant, propulsion, roues arrière jumelées. Catégorie Camions. Rouge, pavillon crème, sellerie brune. Refonte complète du modèle existant : identifiant, nom affiché, catégorie, prix et personnalisations conservés. Ni logo, ni lettrage de marque : girouette vide, plaques sans texte.

## État

Jouable sur Web et Godot en Low, Standard et xHigh, modes Classique, Fury et Nawak.

| Qualité | Triangles hors roues | Maillages | Matières | DFV gzip (octets) | GLB (octets) | WHEELCLASH |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 51 148 | 55 | 25 | 474 422 | 2 364 808 | 0 |
| xHigh | 164 966 | 55 | 25 | 1 413 020 | 6 601 852 | 0 |

Avant la coque, le moteur et l'habitacle : 49 344 et 135 530 triangles. Standard utilise 1 148 des 2 000 triangles tolérés : les réduire cassait les contours des baies (jours autour des glaces) ou les sièges vus par les vitres. xHigh dépasse les 150 000 visés de 14 966 : moteur (8 400) et habitacle (17 000 pour la salle, 7 900 pour le poste), seuls ajouts. Échelle × 1,38 appliquée une seule fois, à l'export.

![Planche](vehicules/bs.jpg)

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
- `bs_cellule`, `bs_salon`, `bs_capot`, `bs_moteur`, `bs_poste` (assemblés par `bs_habitacle`) : voir ci-dessous.
- `rim_bs` : enjoliveur ajouré. `tools/blender/jante.py` en tire `rim_bs.jpg` pour les deux jeux.

## Habitacle, coque et moteur

- **Coque étanche** : garniture continue sous la tôle (`bs_paroi`, déroulée en `u`, z, percée aux baies), tableaux de baie, plafond en berceau à nervures rouges, plancher, caissons de roue, marchepieds, joues et parois du compartiment moteur (`bs_cellule`, peinture de structure). Elle plie avec la caisse.
- **Moteur** (`bs_moteur`) : Csepel D-414, quatre cylindres en ligne diesel de 5 517 cm³ (112 × 140), à chambre de précombustion, atmosphérique, longitudinal à l'avant, boîte cinq rapports accolée, propulsion. Modelés : bloc, culasses, admission et filtre à air, échappement, pompe d'injection et ses tuyaux, filtres, poulies, courroie, dynamo, ventilateur, radiateur et durites, cloche, boîte, amorce de transmission, démarreur, deux batteries. Estimés : disposition des accessoires, côté de l'échappement, ventilateur, place des batteries, cotes du moteur.
- Le car n'a pas de pièce `hood` : le code commun n'affiche alors jamais l'objet `moteur` (`docs/index.html`, appel à `engBay` et saut de la clé `moteur`). Le moteur est donc en géométrie fixe (`cellule`), sous le capot intérieur rouge, visible par la calandre percée et par le dessous ouvert. Le bloc rigide des chocs est la boîte par défaut autour de `eng`, déplacée au centre du vrai moteur.
- **Salle** (`bs_salon`) : treize banquettes à deux places, siège du convoyeur, banquette du fond, mains courantes, trappes, aérateurs, garniture de porte.
- **Poste** (`bs_poste`) : planche argentée d'un montant à l'autre, compteur 0–120, combiné ovale de cinq cadrans, voyants, platine à quatre tirettes, radio, volant noir à deux branches, levier long, frein à main, pédales, pare-soleil, rétroviseur, siège sur socle.
- **Vue cockpit** : fiche `bs` de `habitacle_ck.py`, `hab_bs.glb` (6 392 triangles), clé `hab` dans les deux jeux. Volant et lois de bras des camions (clé `roue='truck'`).

Sources : [origo.hu, essai d'un 311 de 1969](https://www.origo.hu/auto/2012/07/retro-mobil-ikarus-311-1969-veteran-teszt), [musée des transports](https://www.kozlekedesimuzeum.hu/en/news/a-new-piece-of-the-collection-an-ikarus-311), [oldikarus.hu](https://oldikarus.hu/fooldal/31-311/), Wikipédia en hongrois (Ikarus 31).

### Étanchéité

`etancheite_web.js`, en millièmes, pire des trois tirages (4242, 1111, 7777) et des deux qualités, treize états.

| | Depuis l'habitacle | Depuis dehors | Percé | États en écart |
|---|---:|---:|---:|---:|
| Avant | 2,7 à 3,2 | jusqu'à 0,28 | 0 | 13 sur 13 |
| Après | 0,05 à 0,10 | jusqu'à 0,03 | 0 | 0 |

### Coût

Huit `bs` en xHigh, `realisme_web.js` (arène 0, vue de poursuite, 30 images, 1280 × 720), SwiftShader, quatre cœurs, sans puce graphique, deux passages alternés : temps d'image moyen 5 086 → 5 527 ms (+8,7 %), médian 5 400 → 5 708 ms (+5,7 %). Chargement de la partie 41,4 → 42,1 s (un passage). Dessins inchangés (167).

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
- Dégâts : `bs` ajouté à `FLUSH` (détails affleurants) et à `LONGF` / `LONG_FRAME` (pièces longues coupées en tronçons de 90 cm, qui plient avec la caisse).

### Écart de motorisation, non corrigé

| | Véhicule réel | Jeu |
|---|---|---|
| Moteur | Csepel D-414, quatre cylindres diesel | six cylindres diesel (`cyl`) |
| Puissance | 95 ch (70 kW) | 145 ch |
| Couple | environ 335 N·m, non recoupé | 490 N·m à 1 300 tr/min |

La correction rendrait le car plus lent et changerait son bruit. Elle touche l'équilibre du jeu : à traiter à part, sur décision du propriétaire.

## Limites

- Essais en rendu logiciel seulement : ni iPhone, ni Mac, ni carte graphique réelle, ni multijoueur.
- Vue cockpit : le plafond garde des arêtes au raccord avec la paroi avant gauche ; l'ombre du soleil dessine des carrés sur la garniture sous la baie de droite (carte d'ombres du code commun, non touché) ; rétroviseur intérieur non visible sur les photos, placé au-dessus de la baie pour la vue cockpit.
- Aucun coffre ni porte ne s'ouvre ou ne s'arrache : comme avant, seuls les pare-chocs et les accessoires partent.
