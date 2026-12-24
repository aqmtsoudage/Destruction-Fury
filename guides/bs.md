# Icarus 113 · bs

Autocar hongrois de 1971 (Ikarus 311.24, génération 1963–1972) : deux essieux, diesel avant, propulsion, roues arrière jumelées. Catégorie Camions. Rouge, pavillon crème, sellerie brune. Refonte complète du modèle existant : identifiant, nom affiché, catégorie, prix et personnalisations conservés. Ni logo, ni lettrage de marque : girouette vide, plaques sans texte.

## État

Jouable sur Web et Godot en Low, Standard et xHigh, modes Classique, Fury et Nawak.

| Qualité | Triangles hors roues | Maillages | Matières | DFV gzip (octets) | GLB (octets) | WHEELCLASH |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 49 344 | 46 | 24 | 457 278 | 2 244 208 | 0 |
| xHigh | 135 530 | 46 | 24 | 1 154 440 | 5 202 212 | 0 |

L'ancien modèle comptait environ 212 000 triangles en xHigh. Échelle × 1,38 appliquée une seule fois, à l'export.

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
- `bs_cabine` : treize banquettes à deux places, un siège près de la porte, banquette du fond, mains courantes, plancher, garniture, poste de conduite.
- `rim_bs` : enjoliveur ajouré. `tools/blender/jante.py` en tire `rim_bs.jpg` pour les deux jeux.

Garniture, plancher, banquettes et capot moteur intérieur se déforment avec la caisse. Le poste de conduite reste rigide, comme le pilote. La garniture n'a qu'une face, tournée vers l'intérieur : de l'extérieur, elle ne perce jamais une tôle enfoncée.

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
| Moteur | Csepel D-414, quatre cylindres diesel | six cylindres diesel |
| Puissance | 95 ch (70 kW) | 145 ch |
| Couple | non recoupé | 490 N·m à 1 300 tr/min |

La correction rendrait le car plus lent et changerait son bruit. Elle touche l'équilibre du jeu : à traiter à part, sur décision du propriétaire.

## Limites

- Essais en rendu logiciel seulement : ni iPhone, ni Mac, ni carte graphique réelle, ni multijoueur.
- `tools/test_web_vehicle_packages.js` échoue, à l'identique sur `main` : il attend tous les modèles chargés d'avance.
