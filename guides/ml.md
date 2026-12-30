# Classe Gros 36 · ml

Tout-terrain de luxe 5 portes de 2018 à 2024 (Mercedes-AMG G 63, W463A) : V8 essence de 3 982 cm³ biturbo (M177), longitudinal à l'avant, boîte automatique 9 rapports, quatre roues motrices permanentes, volant à gauche. Catégorie 4x4.

Aucun logo ni nom de marque sur la carrosserie, le volant, les instruments ni le moteur.

## État

Jouable sur Web et Godot de Low à PC. Capot, portes, ailes, pare-chocs, marchepieds, sorties d'échappement, rétroviseurs, calandre et porte arrière s'arrachent. Habitacle fermé, moteur, intérieur et vue cockpit modelés le 30 décembre 2026, sur la méthode de [La Gouaille](g1.md).

| Qualité | Triangles (avant) | Objets | Matières | DFV gzip (octets) | GLB (octets) | WHEELCLASH |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 49 913 (48 611) | 55 (54) | 22 (20) | 484 205 (426 434) | 2 375 948 (2 091 252) | 0 |
| xHigh | 185 670 (137 930) | 55 (55) | 22 (20) | 1 579 839 (1 127 771) | 7 080 724 (4 846 356) | 0 |

xHigh, 35 670 triangles au-delà des 150 000 visés : moteur 17 908, coque et ouvrants 30 806, intérieur et pilote 23 638 (9 812 avant).

Vue cockpit : `hab_ml.glb`, 356 Ko sur le Web ; chargée seulement pour le véhicule du joueur.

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
| Neuve | 0,01 / 0 / 0 | 0,01 / 0 / 0 | 0,05 / 0,05 / 0 |
| Capot parti | 0,01 / 0,01 / 0 | 0,03 / 0,01 / 0 | 0,05 / 0,05 / 0 |
| Hayon parti | 0,01 / 0,01 / 0 | 0,01 / 0,01 / 0 | 0,05 / 0,05 / 0 |
| Portes parties | 0,03 / 0 / 0 | 0 / 0 / 0 | 0,05 / 0,05 / 0 |
| Ailes parties | 0,01 / 0 / 0 | 0 / 0,04 / 0 | 0,05 / 0,05 / 0 |
| Tout retiré | 0,01 / 0 / 0 | 0,01 / 0 / 0 | 0,05 / 0,05 / 0 |
| Choc avant | 0 / 0,01 / 0 | 0,01 / 0,04 / 0 | 0,2 / 0,1 / 0,1 |
| Choc arrière | 0,01 / 0,01 / 0 | 0,03 / 0,03 / 0 | 0,2 / 0,1 / 0,1 |
| Choc latéral | 0,01 / 0,04 / 0 | 0,01 / 0,01 / 0 | 0,5 / 3 / 3 |
| Choc en coin | 0,01 / 0,05 / 0 | 0 / 0,01 / 0 | 0,3 / 0,1 / 0,1 |
| Tonneau | 0,03 / 0,03 / 0 | 0,04 / 0 / 0 | 0,2 / 0,2 / 0,5 |
| Gros choc | 0,01 / 0 / 0 | 0 / 0,01 / 0 | 0,2 / 0,1 / 0,1 |
| Épave | 0,07 / 0,05 / 0 | 0,05 / 0 / 0 | 1,5 / 3 / 3,5 |

## Coût

Non mesuré à ce jour.

## Limites

- Faces vues de dos, hors vitres : depuis dehors 31 rayons sur 197 000 (432 avant), depuis l'œil 73 sur 224 000, dont 10 francs.
- 31 triangles confondus en Standard et 38 en xHigh (327 et 1 121 avant), isolés : joints de porte, sorties d'échappement, marchepieds, rétroviseurs.
- Non vérifié : puce graphique, Mac et téléphone réels.
