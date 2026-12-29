# Hilouxe · pk

Pick-up compact simple cabine à benne, de 1988 à 1991 (Toyota Hilux LN106 4x4) : moteur diesel 3L de 2 779 cm³, 4 cylindres en ligne longitudinal à l'avant, transmission intégrale enclenchable, essieux rigides, volant à gauche. Catégorie 4x4.

Faux logos « BOUSEUX » ; aucun logo sur le volant, les instruments ni le moteur.

## État

Jouable sur Web et Godot de Low à PC. Capot, portes, ailes, pare-chocs, bavettes et hayon s'arrachent. Habitacle fermé, moteur et intérieur modelés le 29 décembre 2026, sur la méthode de [La Gouaille](g1.md).

| Qualité | Triangles (avant) | Objets | Matières | DFV gzip (octets) | GLB (octets) | WHEELCLASH |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 51 055 (49 356) | 53 (48) | 25 (25) | 489 962 (448 718) | 2 472 484 (2 246 072) | 0 |
| xHigh | 176 920 (136 401) | 53 (48) | 25 (25) | 1 506 445 (1 141 223) | 6 506 628 (4 915 472) | 0 |

Standard : 1 055 triangles sur la tolérance de 2 000, pour ne pas alléger la coque et le moteur, visibles capot et portes arrachés.

xHigh, 26 920 triangles au-delà des 150 000 visés : moteur 20 032, coque 11 550, intérieur 21 469 (8 092 avant).

Vue cockpit : `hab_pk.glb`, 14 949 triangles, 329 Ko sur le Web ; chargée seulement pour le véhicule du joueur. Il reprend le ciel et les montants avant de la coque : la vue cockpit masque la doublure fixe.

## Références

- **Cotes et carrosserie** : voir les entrées `pk` de [log.md](../log.md) (plan getoutlines.com, tc-v.com, carsensor.net, global.toyota).
- **Moteur 3L** : 2 779 cm³, 96 × 96 mm, compression 22,2, atmosphérique, un arbre à cames en tête, deux soupapes par cylindre, injection indirecte, pompe rotative ([Wikipedia, Toyota L engine](https://en.wikipedia.org/wiki/Toyota_L_engine) ; [fiche Schaeffler LN106](https://shop.rolling.hu/catalog/SCHAEFFLER/toyota-hilux-platformchassis-ln-n1-28-d-4wd-ln106-ln111)). Plaque « LN106 … 3L 2779 CC » et vues du compartiment d'un Hilux 1990 ([ottoex.com](https://www.ottoex.com/inventory/1990-toyota-hilux-double-cab/)).
- **Intérieur** : Hilux SR 1990 (ottoex.com, volant à droite, inversé pour la conduite à gauche).
- Photos hors dépôt. **Estimés** : place du servofrein, de l'émetteur d'embrayage et du filtre à gazole (photos en conduite à droite seulement), hauteurs exactes des accessoires.
- **Données de jeu** : 82 ch et 183 Nm pour 91 ch et 188 Nm (JIS) au catalogue ; aucune contradiction d'architecture, rien n'est changé.

## Modèle

`tools/blender/blend_cars.py`, bloc `PK` :

- `pk_coque`, `PkDbl`, `pk_baie`, `pk_cadres`, `pk_lat` : coque étanche (tablier, auvent, plancher, tunnel, joues, quatre passages de roue, cloison de cabine, fond et flancs de benne). Clés `tient`, `capot`, `hcr`, `gate`, `lat`, `tab`, `fixe`.
- `pk_moteur` : bloc, culasse, couvre-culasse, distribution, courroies, alternateur, démarreur, admission et filtre à air, pompe rotative et tuyaux, échappement, cloche de boîte, ventilateur, radiateur, batterie, fusibles, bocaux, servofrein, filtre à gazole, durites et faisceaux.
- `pk_habitacle` : planche, combiné à aiguilles, radio et commandes, volant à gros coussin (branches à 3 h, 9 h et 6 h), colonne, levier au plancher, frein à main, pédales, banquette vinyle et tissu à chevrons, ceintures, garnitures de porte, ciel, pare-soleil, rétroviseur, tapis, pilote.
- Vue cockpit : fiche `pk` de `tools/blender/habitacle_ck.py`, clé `hab` dans les deux jeux.

## Attendus par domaine

| Domaine | Tenu | Preuve |
|---|---|---|
| Étanchéité | oui | [tableau](#étanchéité) |
| Moteur | oui | bloc à 100 % après tous les chocs, 4 cm d'écart avec la tôle (`enfoncement_web.js`, `enfoncement.tscn`), 8,8 cm sous le capot fermé |
| Intérieur | oui | `pilote`, `mains`, `miroirs`, `cockpit_fit`, `cockpit_match` réussis dans les deux jeux |
| Dégâts | oui | `VIDE` 0 morceau |

## Étanchéité

`etancheite_web.js`, en millièmes : depuis l'habitacle / depuis dehors / meuble devant la tôle. Le plus mauvais de trois tirages (`graine=4242`, `1111`, `7777`). 0 écart sur les six lancements ; avant, sans coque, tous les états en écart.

| État | Standard | xHigh | Maximum admis |
|---|---:|---:|---:|
| Neuve | 0,05 / 0,03 / 0 | 0 / 0,01 / 0 | 0,05 / 0,05 / 0 |
| Capot parti | 0 / 0,01 / 0 | 0 / 0,01 / 0 | 0,05 / 0,05 / 0 |
| Hayon parti | 0 / 0 / 0 | 0,01 / 0 / 0 | 0,05 / 0,05 / 0 |
| Portes parties | 0,01 / 0 / 0 | 0 / 0,01 / 0 | 0,05 / 0,05 / 0 |
| Ailes parties | 0,01 / 0,03 / 0 | 0 / 0,03 / 0 | 0,05 / 0,05 / 0 |
| Tout retiré | 0,01 / 0 / 0 | 0 / 0,01 / 0 | 0,05 / 0,05 / 0 |
| Choc avant | 0,01 / 0,05 / 0 | 0,01 / 0,03 / 0 | 0,2 / 0,1 / 0,1 |
| Très gros choc avant | 0,01 / 0,04 / 0 | 0 / 0,04 / 0 | 0,2 / 0,1 / 0,1 |
| Choc de coin | 0,04 / 0,01 / 0 | 0,01 / 0,05 / 0 | 0,3 / 0,1 / 0,1 |
| Tonneau | 0,07 / 0,01 / 0 | 0,05 / 0,04 / 0 | 0,2 / 0,2 / 0,5 |
| Choc arrière | 0,01 / 0,01 / 0 | 0 / 0 / 0 | 0,2 / 0,1 / 0,1 |
| Choc de côté | 0,01 / 0 / 0 | 0 / 0 / 0 | 0,5 / 3 / 3 |
| Épave, quatorze chocs | 0,03 / 0,01 / 0 | 0,06 / 0 / 0,33 | 1,5 / 3 / 3,5 |

## Coût

Huit `pk` dans le champ, arène 6, web, 960 × 540, rendu logiciel SwiftShader, Xeon quatre cœurs à 2,60 GHz, avant et après en alternance (`realisme_web.js`, `HUIT=pk`). xHigh : médiane de trois séries de 12 images ; Standard : médiane de cinq séries de 40 images.

| Mesure | Avant | Après | Écart |
|---|---:|---:|---:|
| Image xHigh, médiane | 4 037 ms | 4 152 ms | +2,8 % |
| Image xHigh, moyenne | 4 042 ms | 4 444 ms | +9,9 % |
| Image Standard, médiane | 1 389 ms | 1 493 ms | +7,5 % |
| Chargement jusqu'à la partie, xHigh | 56,1 s | 62,9 s | +12 % |
| Chargement jusqu'à la partie, Standard | 8,8 s | 9,5 s | +8 % |
| Triangles dessinés, xHigh | 1 462 156 | 1 719 777 | +18 % |

## Limites

- Faces vues de dos, voiture neuve, hors vitres : 110 rayons sur 375 000 (`g1` : 58), sur des tranches de tôle du passage de roue avant et sous la face avant, doublées par la tôle juste derrière.
- `lots_web.js` : en xHigh, 15 points d'écart (51 au plus sur 255) sur la ligne d'anticrénelage du bord avant du capot ; 0 en Standard ; `lots.tscn` : 0 écart.
- Au pied du pare-brise, vus du cockpit, les deux coins montrent le pied de montant peint.
- Non vérifié : puce graphique, Mac et téléphone réels.
