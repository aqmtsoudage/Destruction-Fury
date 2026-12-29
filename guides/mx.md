# Renaud Touille · mx

Toupie à béton de chantier : Renault Trucks C 380 6x4, cabine courte (2013-2024), malaxeur de 7 m³. Trois essieux, deux ponts arrière moteurs, roues arrière jumelées, volant à gauche. Catégorie Camions, rouge `0xb5161f`, cuve teintée par le jeu. Aucun logo ni lettrage de marque : barrette neutre dans la calandre, plaques vierges.

![Planche](vehicules/mx.jpg)

Avant et après la cabine fermée, le moteur et l'habitacle (vues du jeu web, xHigh) :

![Avant / après](vehicules/mx-avant-apres.jpg)

## État

Refonte complète de la géométrie, dans les deux jeux. Identifiant, nom, catégorie, couleur, personnalisations, masse, moteur et transmission inchangés.

| Qualité | Triangles | Objets | Matières | DFV gzip (octets) | GLB (octets) | WHEELCLASH |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 49 191 | 55 | 25 | 494 032 | 2 654 832 | 0 (566 objets testés) |
| xHigh | 162 585 | 55 | 25 | 1 458 714 | 6 867 524 | 0 (749 objets testés) |
| Avant la cabine fermée (PR 252), Standard | 49 486 | 54 | 25 | 486 019 | 2 491 836 | 0 |
| Avant la cabine fermée (PR 252), xHigh | 145 197 | 54 | 25 | 1 286 499 | 5 930 824 | 0 |
| Ancien, Standard | | 57 | 27 | 175 739 | 1 309 516 | |
| Ancien, xHigh | | 57 | 28 | 545 464 | 3 059 652 | |

Le Low charge le paquet Standard. Échelle × 1,38 appliquée une seule fois : au chargement sur le web, dans `dfv_to_glb.py` pour Godot.

## Références (hors dépôt)

- **Véhicule réel, source principale** : [C 380.26K 6x4 de 2017, malaxeur Stetter 7 m³](https://ritchiebros.com/gb/pdp/2017-renault-c380-26k6x4camionmalaxeurmixertruck-mixertrucks/16228794), 53 photos. Plaque de tare : poids à vide 12 497 kg, PTAC 26 000 kg, 7,46 × 2,5 m.
- **Plans constructeur de la cabine** : [brochure Renault Trucks C, page 23](https://www.europe-camions.com/dbvi/ressource/11026/1/brochure_renault_c_series_francais.pdf), [catalogue C, pages 20 à 23](https://www.renault-trucks.cl/sites/default/files/2022-03/Catalogar-C.pdf), [gamme C, pages 34 et 35](https://www.renault-trucks.si/sites/default/files/2022-02/GREAT%20BRITAIN-Pages.pdf). Tracés vectoriels de profil et de face.
- **Malaxeur** : [Stetter Basic Line, AM 7 C](https://www.schwing.cz/wp-content/uploads/2019/09/Truck-mixer_Basic_Line_10312270_EN.pdf) pour les cotes. Le dessin coté est celui de l'AM 9 C : la partie cylindrique est raccourcie de 1,392 à 0,65 m pour retrouver le volume de la 7 m³.
- **Recoupement des pièces communes, C 8x4** : annonces [ts-vi11662210](https://www.europe-camions.com/camion-renault-beton-stetter/toupie-malaxeur/c-series-380/euro-6-val-de-marne/ts-vi11662210/occasion.html), ts-vi11665431 et ts-vi11696931. Aucune cote n'en vient.
- **Base du dépôt** : [PR 65](https://github.com/aqmtsoudage/Destruction-Fury/pull/65), commit 488b291. L'annonce [C 69833](https://www.used-renault-trucks.com/rigid-renault-trucks-c-69833) n'est plus en ligne.

Documents et photos sous droits réservés, licences non relevées : ils ont servi à mesurer. **Ni plan ni photo dans le dépôt.**

| Cote | Modèle | Origine |
|---|---:|---|
| Longueur | 8,180 m | repère de jeu, **non certifiée** |
| Largeur hors tout | 2,550 m | repère de jeu |
| Largeur de cabine | 2,423 m | plan de face |
| Empattement avant, premier pont | 3,400 m | repère de jeu |
| Entraxe du tandem (`tsp`) | 1,350 m | repère de jeu |
| Empattement au milieu du tandem | 4,075 m | repère de jeu |
| Pneus, jantes | 13R22.5, acier, 10 goujons | repère de jeu, photos |
| Cuve : diamètre, inclinaison | 2,300 m, 12,45° | Stetter |
| Cuve : volume géométrique | 12 710 l | Stetter |
| Trémie, garde au sol sous goulotte | 2,425 m, 2,499 m | Stetter |

**Longueur.** Le camion photographié a un empattement d'environ 3,7 m (3,6 à 3,9, mesuré sur photos), pas 3,4. Avec l'empattement de 3,4 m et les 6,005 m d'un AM 7 C, le calcul donne environ 8,18 m : la valeur du jeu est plausible, aucune source ne la confirme.

**Cabine.** C'est la cabine C de 2,5 m, pas celle de 2,3 m de l'ancienne version.

## Modèle (`tools/blender/blend_cars.py`, bloc `MX-BLOCK`)

- `MxSkin`, `MxBump` : cabine et bouclier en surfaces continues, plis de porte et arête du panneau avant compris. `MX_C`, `hullfix_mx` : vitrages, calandre, optiques et passages de roue creusés dans la tôle.
- `mx_face`, `mx_flancs` : calandre à lames, optiques sous grille de protection, prises d'air, marches, rétroviseurs et antéviseur, poignées, pare-soleil, rampe de projecteurs et deux gyrophares.
- `mx_chassis` : longerons, traverses, deux ponts, ressorts, arbres de transmission, réservoirs de gazole et d'air, batteries, ligne d'échappement verticale sous tôle ajourée, ailes, bavettes, protections latérales.
- `mx_malaxeur` : cône avant, cylindre, cône arrière et goulot, spires et soudures, chemin de roulement, galets et berceaux, réducteur, réservoir d'eau, pupitre.
- `mx_arriere` : montants, trémie, déversoir, goulotte repliée, rallonges, échelle, plateforme, garde-corps, feux, panneau rouge et jaune, barre anti-encastrement.
- `mx_habitacle`, `mx_details` : planche, combiné (trois petites jauges, écran, compte-tours), écran de caméra, console, sélecteur, volant, sièges, ceintures rouges, plafonniers, tapis ; pilote commun.
- `mx_coque` : feuillures, marche et seuil couleur caisse ; montants, joues, dos, rails de pavillon ; doublure, accoudoir, haut-parleur et poignée de chaque porte. `mx_mur` : peau de la cabine en cases.
- `mx_moteur` : six cylindres en ligne avec ses accessoires (voir Moteur).
- `mx_endroit` : retourne les morceaux du bouclier avant, qui sortait entièrement à l'envers (invisible dans les deux jeux).
- `rim_mx` et `rim_mx.jpg` : jante acier à dix perçages et dix goujons.

Pièces arrachables : bouclier, pare-soleil, calandre, rétroviseurs, marches, échappement, bavettes, gyrophares, optiques, rallonges de goulotte, équipement du malaxeur. La cuve se déforme (`cargo`).

## Cabine fermée

Clés `tient` (`coque`, `nerv`, `porte`, `portg`, `hnd`), `lat=mx_lat()` (portière découpée sur son joint), `mur=mx_mur(...)`, `fixe=('int','static')`. Les vitres sont bordées d'une bande côté cabine.

## Moteur

Renault Trucks DTI 11 Euro VI : 6 cylindres en ligne, 10,8 l, diesel à rampe commune, turbo, en long sous la cabine basculante, radiateur et échangeur devant. Modelé : bloc, culasse, cache-culbuteurs, admission à gauche, collecteur et turbo à droite, filtre à air et sa prise, filtres, démarreur, compresseur, poulies, courroie, alternateur, ventilateur, radiateur, échangeur, durites, faisceaux, supports, écran thermique.

- Sources : [fiche Volvo D11K380](https://stpi.it.volvo.com/STPIFiles/Volvo/FactSheet/D11K380,%20EU6SCR_Eng_01_310348085.pdf) (10,8 l, 123 × 152 mm, distribution arrière), [brochure Renault Trucks C et K](https://www.renault-trucks.co.uk/sites/default/files/2022-02/Renault%20Trucks%20C%20and%20K%20leaflet.pdf) (moteur en long sous la cabine), [essai L'argus](https://www.largus.fr/actualite-automobile/le-renault-t-11-litres-a-lessai-4299379.html) (DTI 11 de 10,8 l).
- **Estimé** : parenté DTI 11 = D11K, cotes extérieures et implantation des accessoires, côtés du turbo et de l'admission.
- L'objet `moteur` n'a pas de `tab` : sans capot, les deux jeux le masqueraient. Le bloc rigide vient de `engar=(0, 1.0, 2.74)`. Aucun moteur commun n'est ajouté à un camion sans capot.

## Habitacle et vue cockpit

`hab: true`, `hab_mx.glb` (`habitacle_ck.py`, fiche `mx`) : combiné d'après photo : compte-tours 5 à 25 (×100) à droite et température, aiguilles vivantes ; carburant et pression d'air fixes ; écran central à bandeau et lignes, sans chiffres ; mains sur la jante, rétroviseurs gauche et droit, écran de caméra en troisième miroir (clé `glace`). Disposition d'après les photos d'un C de série ; la place du sélecteur est **estimée**. Le fond du combiné reste vertical : incliné, il passait devant la moitié haute des cadrans, ce qu'aucun banc ne voit (contrôler par un lancer de rayon de l'œil vers le haut de chaque cadran). **Non fait** : vitesse chiffrée animée (demande le code commun `car_cockpit.gd` et `docs/index.html`), zone verte du compte-tours (26e matière).

Les faces noires du tour de vitre partent avec la porte (`mx_tour_de_porte`, matière « nom.portg »).

## Skin « Toupie béton »

La cuve rayée remplace le malaxeur du modèle et tourne autour de son axe incliné, à 1,5 rad/s. Trois défauts corrigés, pour `mx` seul (clé `mixcab`) sauf le premier :

- Web : une rallonge de goulotte détachée du groupe principal restait visible sous le skin. Le numéro de groupe est maintenant lu même pour un morceau séparé.
- La cuve partait de la dernière vitre et entrait dans la cabine : elle part maintenant derrière celle-ci.
- Le plateau du skin mordait dans les ailes arrière : il passe entre elles, et le web garde ces ailes comme Godot.

La cuve du skin se détache avec les dégâts arrière, comme avant ; elle ne se cabosse pas.

## Contrôle mesuré

Coque xHigh contre les plans constructeur, 800 px/m :

| Zone | Recouvrement | Médiane (mm) | Moyenne (mm) | Sous 10 mm |
|---|---:|---:|---:|---:|
| Cabine, profil | 99,65 % | 2,5 | 2,3 | 99 % |
| Vitre de porte, profil | 95,8 % | 2,5 | 4,8 | 82 % |
| Cabine, face | 98,5 % | 5,0 | 7,0 | 73 % |
| Pare-brise, face | 97,1 % | 5,0 | 8,4 | 69 % |
| Angles du bouclier, face | 97,1 % | 5,0 | 3,8 | 97 % |

- **Objectif de recouvrement, 98,5 %** : atteint pour la silhouette de cabine de profil et de face. **Non atteint** pour les vitres et le bouclier.
- **Objectif de courbes** (médiane 2 mm, moyenne 3 mm, 90 % sous 10 mm) : la cabine de profil tient la moyenne et les 90 %, avec 2,5 mm de médiane. **Non atteint** ailleurs. Les plans de profil et de face diffèrent entre eux d'environ 1,2 % en hauteur.
- **Arrière et dessus : non certifiés**, faute de plan. Malaxeur, châssis et arrière sont placés d'après les cotes Stetter et les photos.
- Zébrures continues sur le panneau avant, le toit et les portes, interrompues seulement par les plis de porte.

## Données de jeu

Clés ajoutées : `rim`, `mixcab`, puis `tient`, `lat`, `mur`, `fixe`, `engar` et `hab`. Masse 4 600 kg, 6x4, diesel, couple, adhérence, blindage et centre de gravité inchangés.

| Banc, avant puis après | Résultat |
|---|---|
| Conduite web : 0-30, 0-50, boue, recul, arrêt, cap, dérive | identiques (écarts sous 0,003) |
| Points de vie perdus sur les six chocs, web | identiques (49,2 / 25,2 / 37,2 / 54,12 / 14 / 77,9) |
| Contact de face et contre un mur, Godot | mêmes distances à 3 cm près |

## Coût d'affichage

Web, rendu logiciel, huit camions très abîmés dans le champ, valable en relatif seulement :

| | Ancien | Nouveau |
|---|---:|---:|
| Low, temps par image | 1 344 ms | 1 472 ms |
| Low, dessins | 387 | 307 |
| Standard, temps par image | 2 609 ms | 3 035 ms |
| Standard, dessins | 319 | 319 |

Cabine fermée contre PR 252, huit camions abîmés en xHigh, rendu logiciel (4 cœurs, SwiftShader), moyenne de trois paires : 4 705 → 5 124 ms par image (+8,9 %), 339 → 329 dessins ; lecture du paquet xHigh 35 → 33 ms (médiane, écart dans le bruit). Pour rester sous +10 %, le moteur est maillé sans chanfreins et à sections courtes. Au-delà de 150 000 triangles en xHigh : moteur, habitacle, coque et tours de vitre. Parts générées en Standard → xHigh : moteur 3 000 → 10 600, habitacle 6 200 → 21 300, coque 2 000 → 4 100.

Aucune mesure sur appareil réel.

## Limites

- Longueur réelle non confirmée ; arrière et dessus sans plan.
- Godot, après un choc arrière : 12 à 22 points de l'image (480 × 300) changent de nuance sur le bord intérieur du déversoir selon que les pièces sont réunies ou non. Invisible à l'œil, mais au-dessus du seuil de `lots.tscn`.
- Skin « Toupie béton » : les barreaux d'échelle communs à tous les camions flottent derrière la cuve, comme avant.
- Skin Rallye : seule la couleur de base se voit, les dessins tombent hors de la cabine. Le damier s'interrompt entre la cabine et l'échelle. Règles de pose communes, non modifiées.
- Vue cockpit : montant avant gauche en plusieurs pièces mal raccordées ; la console est sous le cadrage en regardant droit devant.
- Après un gros choc, la portière s'entrouvre sur son joint et laisse voir l'habitacle fini.
- Aucun essai sur iPhone, PC ou carte graphique réels, ni en multijoueur.
