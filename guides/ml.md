# Classe Gros 36 · ml

Tout-terrain de luxe 5 portes de 2018 à 2024 (Mercedes-AMG G 63, W463A) : V8 essence de 3 982 cm³ biturbo (M177), longitudinal à l'avant, boîte automatique 9 rapports, quatre roues motrices permanentes, volant à gauche. Catégorie 4x4.

Emblème `ml_star` sur la calandre et la roue de secours, demandé par le propriétaire (exception à la règle « aucun logo », voir [u5.md](u5.md)) ; aucun logo sur le volant, les instruments ni le moteur, aucun nom de marque.

## État

Jouable sur Web et Godot de Low à PC. Capot, portes, ailes, pare-chocs, marchepieds, sorties d'échappement, rétroviseurs, calandre, porte arrière et roue de secours s'arrachent ; la roue suit la porte arrière et tombe aussi seule. Habitacle fermé, moteur, intérieur et vue cockpit modelés le 30 décembre 2026, sur la méthode de [La Gouaille](g1.md).

| Qualité | Triangles (avant) | Objets | Matières | DFV gzip (octets) | GLB (octets) | WHEELCLASH |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 51 916 (48 611) | 55 (54) | 21 (20) | 498 557 (426 434) | 2 459 900 (2 091 252) | 0 |
| xHigh | 186 344 (137 930) | 55 (55) | 21 (20) | 1 584 437 (1 127 771) | 7 105 936 (4 846 356) | 0 |

Standard : 1 916 triangles pris sur la tolérance de 2 000, pour garder entiers les rétroviseurs, le tour de calandre, les feux arrière et les marchepieds.

xHigh, 36 344 triangles au-delà des 150 000 visés : moteur 18 136, coque et ouvrants 31 390, intérieur et pilote 23 500 (9 812 avant).

Vue cockpit : `hab_ml.glb`, 353 Ko sur le Web ; chargée seulement pour le véhicule du joueur.

## Références

- **Cotes et carrosserie** : voir les entrées `ml` de [log.md](../log.md).
- **Moteur M177** : communiqué MBUSA PR-2019 (4,0 l, turbos dans le V, échangeurs air-eau, boîte 9 rapports) ; [Wikipedia, Mercedes-Benz M176/M177/M178](https://en.wikipedia.org/wiki/Mercedes-Benz_M176/M177/M178_engine) ; photos Commons d'un M177 (Alexander Migl CC BY-SA 4.0, Thilo Parg CC BY-SA 3.0).
- **Intérieur** : photos de presse Auto Express d'un G 63 noir et rouge.
- Photos hors dépôt. **Estimés** : place des organes annexes et des échangeurs, banquette arrière et coffre (pas de photo).
- **Données de jeu** : 585 ch, 850 Nm, V8, 4 roues motrices, 9 rapports ; aucune contradiction d'architecture, rien n'est changé.

## Modèle

`tools/blender/blend_cars.py`, bloc `ML` :

- `ml_coque`, `ml_volets`, `ml_capot` : coque étanche (double tablier, plancher et tunnel, seuils, passages de roue, coffre, façade, feuillures), doublures des ouvrants percées de leurs vitres, joint sous la tôle autour des vitres. Clés `tient`, `capot`, `hcb`, `gate`, `gaten`, `lat`, `tab`.
- `ml_moteur` : V8 en long, turbos dans le V, échangeurs, filtres, courroie, boîte, descentes, batterie, servofrein, bocaux, durites et faisceaux.
- `ml_planche`, `ml_console`, `ml_volant`, `ml_sieges`, `ml_sangle`, `ml_porte_garniture`, `ml_garnitures`, `ml_pilote` : double écran à deux cadrans (aiguilles vivantes), aérateurs ronds, volant à méplat, sélecteur au volant, sièges cuir, ceintures, garnitures de porte, ciel, coffre.
- `ml_allege`, `ML_TOL` : allègement du Standard (`o['fin']` exclut une pièce plus mince que la tolérance).
- `ml_jour` : noir des passages de roue devant le retour peint des boucliers.
- Vue cockpit : fiche `ml` de `tools/blender/habitacle_ck.py`, clé `hab` dans les deux jeux.

## Attendus par domaine

| Domaine | Tenu | Preuve |
|---|---|---|
| Étanchéité | oui | [tableau](#étanchéité) |
| Moteur | oui | bloc à 100 % après tous les chocs, recul 0 cm, 9 à 13 cm d'écart avec la tôle (`enfoncement_web.js`, `enfoncement.tscn`), 8,4 cm sous le capot fermé |
| Intérieur | oui | `pilote`, `mains`, `miroirs`, `cockpit_fit`, `cockpit_match` réussis dans les deux jeux |
| Dégâts | oui | `VIDE` 0 morceau |

## Étanchéité

`etancheite_web.js`, en millièmes : depuis l'habitacle / depuis dehors / meuble devant la tôle. Le plus mauvais de trois tirages (`graine=4242`, `1111`, `7777`). 0 écart sur les six lancements ; avant, sans coque, 13 états sur 13 en écart.

| État | Standard | xHigh | Maximum admis |
|---|---:|---:|---:|
| Neuve | 0,01 / 0,03 / 0 | 0,01 / 0,01 / 0 | 0,05 / 0,05 / 0 |
| Capot parti | 0,01 / 0,01 / 0 | 0,03 / 0,01 / 0 | 0,05 / 0,05 / 0 |
| Hayon parti | 0,01 / 0,01 / 0 | 0,01 / 0,01 / 0 | 0,05 / 0,05 / 0 |
| Portes parties | 0,01 / 0 / 0 | 0 / 0 / 0 | 0,05 / 0,05 / 0 |
| Ailes parties | 0,01 / 0 / 0 | 0 / 0,04 / 0 | 0,05 / 0,05 / 0 |
| Tout retiré | 0,01 / 0 / 0 | 0 / 0 / 0 | 0,05 / 0,05 / 0 |
| Choc avant | 0 / 0,01 / 0 | 0,01 / 0,04 / 0 | 0,2 / 0,1 / 0,1 |
| Choc arrière | 0,01 / 0,01 / 0 | 0,03 / 0,03 / 0 | 0,2 / 0,1 / 0,1 |
| Choc latéral | 0,01 / 0,04 / 0 | 0,01 / 0,01 / 0 | 0,5 / 3 / 3 |
| Choc en coin | 0,01 / 0,09 / 0 | 0 / 0,01 / 0 | 0,3 / 0,1 / 0,1 |
| Tonneau | 0,03 / 0,03 / 0 | 0,04 / 0 / 0 | 0,2 / 0,2 / 0,5 |
| Gros choc | 0,01 / 0 / 0 | 0 / 0,01 / 0 | 0,2 / 0,1 / 0,1 |
| Épave | 0,07 / 0,05 / 0 | 0,05 / 0 / 0 | 1,5 / 3 / 3,5 |

## Coût

Huit `ml` dans le champ, arène 6, web, 960 × 540, rendu logiciel SwiftShader, Intel Xeon quatre cœurs à 2,10 GHz, avant (`0fca0d9e`) et après en alternance (`realisme_web.js`, `HUIT=ml`). xHigh : médiane de trois séries de 12 images ; Standard : médiane de cinq séries de 40 images.

| Mesure | Avant | Après | Écart |
|---|---:|---:|---:|
| Image xHigh, médiane | 3 295 ms | 3 345 ms | +1,5 % |
| Image Standard, médiane | 1 063 ms | 1 220 ms | **+14,7 %** |
| Chargement jusqu'à la partie, xHigh | 39,7 s | 40,7 s | +3 % |
| Chargement jusqu'à la partie, Standard | 6,9 s | 7,0 s | +1 % |
| Triangles dessinés, xHigh | 1 433 324 | 1 718 236 | +20 % |
| Triangles dessinés, Standard | 577 683 | 645 839 | +12 % |

**Standard au-delà des 10 % admis.** Alléger les faces cachées ne suffit pas : sans toute la coque (5 700 triangles), l'image ne gagne que 1,6 % ; sans `intv`, 1,3 %. La cause est le code commun (`docs/index.html`, `Car` : `if(TR||V.tient)this.paint.side=THREE.DoubleSide`) : dès qu'un véhicule a une coque, toute la carrosserie est dessinée en double face ; sans cela, 1 067 ms. Correction proposée, non faite : un matériau double face pour les seuls nœuds de la coque.

## Limites

- Faces vues de dos, hors vitres, sur 250 000 rayons (Standard / xHigh) : depuis dehors 31 / 33 (432 avant), depuis l'œil 71 / 72.
- Triangles confondus : 30 / 38 (327 et 1 121 avant), isolés : boucliers, sorties d'échappement, joints de porte, marchepieds, rétroviseurs.
- Silhouette de la voiture fermée identique à `0fca0d9e` à 8 mm près. En Standard, les autres pièces rapportées (poignées, joncs, échappements, écussons) sont allégées.
- Roue de secours : pièce détachable `spare`, que le jeu rattache au hayon par contact. Le bord arrière gauche de son pneu est reculé de 3 cm (profil inchangé) : à 5 cm de la tôle fixe, le rattachement échouait. Toute retouche de la roue, du hayon ou de la porte arrière se vérifie (la roue suit le hayon ouvert et arraché, et tombe seule sous les chocs arrière). Pour rester à 55 objets, son pneu et sa jante noire partagent une matière, et les écrans vus de l'extérieur celle des sièges (la vue cockpit a son propre fichier).
- En Low, une porte arrachée n'a pas de garniture (habitacle de genre `int`, comme `g1`).
- Non vérifié : étanchéité en Low ; puce graphique, Mac et téléphone réels.
