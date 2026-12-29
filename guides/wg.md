# Volvic 242 · wg

Break familial de 1989-1990 (Volvo 240 GL break, code 245) : cinq portes, propulsion, quatre cylindres 2,3 l de 116 ch (B230F, version B230FD), boîte manuelle cinq rapports, volant à gauche. Catégorie Classics. Emblème, volant et instruments sans marque.

Méthode : [véhicule de référence](../tools/blender/prompts/vehicule-de-reference.md) (`g1`). La carrosserie fermée est celle d'avant ; coque étanche, moteur, habitacle et vue cockpit sont propres à ce véhicule.

## État

Jouable sur Web et Godot, de Low à xHigh.

| Qualité | Triangles, avant → après | Groupes | Matières | DFV gzip (octets) | GLB (octets) | WHEELCLASH |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 22 344 → 35 806 | 49 → 52 | 16 → 20 | 175 927 → 310 037 | 958 784 → 1 700 292 | 0 |
| xHigh | 115 282 → 142 094 | 52 → 52 | 17 → 20 | 746 648 → 1 025 833 | 3 681 500 → 5 020 700 | 0 |

Vue cockpit, à part : `hab_wg.glb`, 11 909 triangles, 241 599 octets compressés.

xHigh reste sous les 150 000 triangles visés, la réserve de 50 000 n'est pas entamée. Répartition xHigh / Standard : habitacle 19 884 / 10 146 (pilote compris), moteur 16 500 / 4 452, coque étanche 4 148 / 3 080, dessous du capot 2 244 / 576, habillage du hayon 204, plus l'encadrement de lunette 2 568 / 176, dont une moitié reprise de la caisse.

## Références

- **Moteur** : [famille « red block »](https://en.wikipedia.org/wiki/Volvo_B21_engine) et manuels du constructeur, [1987](https://www.manualslib.com/manual/187855/Volvo-240.html?page=110) et [1990](https://www.manualslib.com/manual/462032/Volvo-240.html?page=132) : quatre cylindres en ligne, longitudinal, à l'avant, 96 × 80 mm, 2,32 l, bloc en fonte, culasse en aluminium, un arbre à cames en tête, injection, sans turbo, 9,8:1. Les 116 ch et 185 Nm de la fiche du jeu sont ceux du [B230FD](https://www.scribd.com/doc/73615813/Engine-Classification).
- **Habitacle et baie** (photos hors dépôt) : [245 GL](https://bilwebauctions.se/en/juniauktion-2-2025/volvo-245-gl-54002), [240 GL de 1990](https://www.classic-trader.com/uk/cars/listing/volvo/240/240-gl/1990/453989), [planche de bord](https://commons.wikimedia.org/wiki/File:Volvo_240_innen.JPG).
- **Estimé sur photos** : inclinaison du bloc (12° modelés), cotes de l'habitacle et des accessoires du moteur.

## Modèle

`tools/blender/blend_cars.py`, bloc `WG-BLOCK-BEGIN` / `WG-BLOCK-END` :

- `wg_coque`, `wg_cadres`, `wg_demibloc`, `wg_volets`, `wg_ciel` : coque étanche, cadres des quatre portes et du hayon, dessous du capot, ciel.
- `wg_moteur` : bloc, culasse, admission à gauche, échappement à droite, allumage, courroie, boîte, radiateur, ventilateur, batterie, servofrein, bocaux, durites, faisceaux.
- `wg_interieur` : `wg_planche`, `wg_console`, `wg_volant`, `wg_sieges`, `wg_portes`, `wg_divers`, `wg_pilote`.
- Matières propres : `wg_vinyle` (planche, garnitures), `wg_noir` (plastique noir), `wg_sol` (moquette et tapis), `tissuwg` (sièges), `wg_ciel`, `wg_ecran` (montre). Pas de nom commun (`seatm`, `dashm`, `ciel`) : le Web garde la première teinte chargée pour chaque nom, et le plancher sortait presque blanc au soleil.

Vue cockpit : fiche `wg` de `tools/blender/habitacle_ck.py`, clé `hab` dans les deux jeux.

**Quatre portes.** Le jeu ne rattache une garniture nommée qu'à une seule porte par côté. Ici `porte=('int','porte',None)` laisse le jeu la rattacher par contact : la base de chaque accessoire (accoudoir, manivelle, haut-parleur, jonc) est posée à 4,5 mm de la tôle de sa porte. Plus loin, il reste en l'air quand la porte part.

## Étanchéité

`etancheite_web.js`, 160 000 rayons par état, 13 états, deux qualités, trois tirages (4242, 1111, 7777). En millièmes, depuis l'habitacle / depuis dehors / percé, le plus mauvais des trois :

78 essais, aucun hors limite.

| État | Standard | xHigh | Maximum admis |
|---|---:|---:|---:|
| Neuve | 0,01 / 0 / 0 | 0,03 / 0 / 0 | 0,05 / 0,05 / 0 |
| Capot parti | 0,04 / 0 / 0 | 0,03 / 0 / 0 | 0,05 / 0,05 / 0 |
| Hayon parti | 0 / 0 / 0 | 0 / 0,01 / 0 | 0,05 / 0,05 / 0 |
| Quatre portes parties | 0,03 / 0 / 0 | 0,05 / 0 / 0 | 0,05 / 0,05 / 0 |
| Ailes parties | 0,01 / 0 / 0 | 0,03 / 0,01 / 0 | 0,05 / 0,05 / 0 |
| Tout retiré | 0,01 / 0 / 0 | 0,01 / 0,01 / 0 | 0,05 / 0,05 / 0 |
| Choc avant | 0,04 / 0,01 / 0 | 0,06 / 0,05 / 0 | 0,2 / 0,1 / 0,1 |
| Très gros choc avant | 0,01 / 0,01 / 0 | 0,03 / 0,05 / 0 | 0,2 / 0,1 / 0,1 |
| Choc de coin | 0,07 / 0,04 / 0 | 0,04 / 0,04 / 0 | 0,3 / 0,1 / 0,1 |
| Tonneau | 0,01 / 0 / 0 | 0 / 0,01 / 0 | 0,2 / 0,2 / 0,5 |
| Choc arrière | 0 / 0 / 0 | 0 / 0 / 0 | 0,2 / 0,1 / 0,1 |
| Choc de côté | 0,07 / 0,01 / 0 | 0,01 / 0 / 0 | 0,5 / 3 / 3 |
| Épave, quatorze chocs | 0,23 / 0,04 / 0 | 0,29 / 0 / 0 | 1,5 / 3 / 3,5 |

## Contrôles

Sur la version livrée, après fusion de `main` (PR 276 à 284) :

- Vue cockpit et pilote : `mains`, `miroirs`, `pilote`, Web et Godot, Standard et xHigh, OK ; `cockpit_fit`, `cockpit_match` OK. `miroirs_web.js` en xHigh demande un délai de chargement allongé sous rendu logiciel.
- Dégâts : `web_test.js` et `damage_test.tscn`, Low à xHigh, six chocs, 0 erreur, `VIDE` 0 morceau ; `crush_box`, `roof_crush`, `lots`, `echappement`, `vitres_portes`, `chassis_web` OK.
- Enfoncement : Godot OK en Standard et xHigh ; Web OK en Standard, en échec en xHigh sur le seul flanc, voir Limites. Bloc moteur jamais écrasé, tôle jamais au travers.
- Silhouette de la voiture fermée, quatre vues : 0 point d'écart avec la version précédente, dans les deux qualités.
- Moteur : pas dessiné capot fermé, dessiné dès que le capot part.
- Surfaces confondues (matières différentes à moins de 0,6 mm, même orientation) : 5 cm² en Standard, 26 cm² en xHigh, tournées vers le sol ou cachées dans le moteur.
- Paquets, `veh_mur.py --check`, `WHEELCLASH` : OK.

## Coût

Huit `wg` dans le champ, joueur compris, Parking, Web, Chromium en rendu logiciel, quatre cœurs, sans carte graphique ; trois passages alternés avant et après, moyenne des moyennes. Les écarts comptent, pas les valeurs.

| Qualité | Avant (ms) | Après (ms) | Écart |
|---|---:|---:|---:|
| Low | 264 | 292 | +11 % |
| Standard | 933 | 1 095 | +17 % |
| xHigh | 2 534 | 2 630 | +4 % |

Le seuil de 10 % de la mission porte sur le xHigh : tenu. En Standard, l'essentiel du surcoût vient de l'habitacle visible par les vitres (`intv`) : 1 105 → 1 249 ms à lui seul (+13 %, série antérieure). Alléger les faces cachées ne le reprendrait pas ; retirer `intv` rendrait les vitres opaques. En Low, la dispersion entre passages (jusqu'à 26 ms) approche l'écart.

Chargement jusqu'à la partie en xHigh, trois passages : 41,4 → 42,4 s en moyenne, dans la dispersion.

`HUIT=wg` de `realisme_web.js` laisse une `g1` au joueur (`set('type', 'g1')`) : sept `wg` seulement. Mesure faite sur une copie où le joueur a aussi une `wg` ; une première série à sept donnait +7 à +12 % en Standard et +3 % en xHigh.

## Données de jeu

Inchangées : masse, couple, boîte, adhérence, blindage. `cyl`, `drive`, puissance et couple concordent avec le vrai véhicule.

## Limites

- Web xHigh, chocs de côté répétés : le flanc s'enfonce de 23 cm pour 20 visés (`enfoncement_web.js q=3`). Même chiffre avant ce travail, et `g1`, `ht`, `x3`, `cz` dépassent aussi (22 à 23 cm) : code commun.
- Vue cockpit : l'habitacle ne se déforme pas avec les chocs, seules les portes suivent leur pli ; heure et autoradio fixes.
- Images par seconde non mesurées sur une carte graphique, un téléphone ou un Mac réels.
- Très gros chocs arrière cumulés : le cadre mince du hayon s'étire en ruban de tôle.
- Vue cockpit vers l'arrière : épaules du corps commun visibles entre dossier et appuie-tête.
