# Dragon · gt

Coupé 2+2 à transmission intégrale (Nissan GT-R R35, restylage 2017+) : V6 3,8 l biturbo à 60°, longitudinal en position centrale avant, boîte-pont arrière à double embrayage et six rapports, volant à gauche. Catégorie Voitures.

Aucun logo, badge ni lettrage (carrosserie, volant, instruments, moteur).

## État

Jouable sur Web et Godot de Low à PC. Capot, portes, ailes, pare-chocs, aileron et couvercle de coffre s'arrachent. Habitacle fermé, moteur et intérieur modelés le 30 décembre 2026, sur la méthode de [La Gouaille](g1.md). Carrosserie extérieure inchangée.

| Qualité | Triangles (avant) | Objets | Matières | DFV gzip (octets) | GLB (octets) | WHEELCLASH |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 51 872 (57 283) | 55 (47) | 24 (30) | 511 869 (479 706) | 2 448 836 (2 263 656) | 0 |
| xHigh | 154 436 (162 587) | 55 (47) | 24 (30) | 1 348 544 (1 201 614) | 5 761 672 (5 455 356) | 0 |

Standard : 1 918 triangles pris sur la tolérance de 2 000, pour ne pas alléger la coque et le moteur, visibles capot et portes arrachés, ni recouper moins finement les garnitures ramenées sous la tôle.

xHigh, 4 357 triangles au-delà des 150 000 visés : moteur 20 792, intérieur 19 427, portes 5 172, coque 4 715.

Vue cockpit : `hab_gt.glb`, 12 821 triangles, 249 Ko sur le Web ; chargée seulement pour le véhicule du joueur.

## Références

- **Cotes** : 4 710 × 1 895 × 1 370 mm, empattement 2 780 (dossier de presse constructeur 2017) ; voir les entrées `gt` de [log.md](../log.md).
- **Moteur VR38DETT** : 3 799 cm³, V6 à 60°, 24 soupapes, deux turbos IHI intégrés aux collecteurs, longitudinal derrière l'essieu avant, boîte-pont arrière, 276 kg ([Wikipedia, GT-R](https://en.wikipedia.org/wiki/Nissan_GT-R) ; [Wikipedia, moteurs VR](https://en.wikipedia.org/wiki/Nissan_VR_engine) ; [fiche constructeur Nouvelle-Zélande](https://www.nissan.co.nz/vehicles/new/gt-r_r35_my17_mc/performance.html)).
- **Batterie** : sous la grille d'auvent ([gtrtech](https://gtrtech.blogspot.com/2014/02/diy-how-to-change-battery-in-gt-r.html)).
- **Photos** (Wikimedia Commons, hors dépôt) : planche, combiné, console et compartiment moteur de la Premium Edition 2017 du siège du constructeur ; habitacles Premium et T-Spec (4BA-R35) et MIAS 2024 ; écorché ; moteur nu VR38DETT.
- **Estimés** : côté de la batterie, place des deux échangeurs à l'avant, cotes des pièces du moteur et de l'intérieur (lues sur photos), coffre.
- **Données de jeu** : `cyl` 6, `drive` awd, 570 ch, 637 Nm, six rapports : aucune contradiction avec le vrai véhicule, rien n'est changé.

## Modèle

`tools/blender/blend_cars.py`, bloc `GT-H-BEGIN` / `GT-H-END` :

- `GtPeau`, `gt_percer`, `gt_cadre`, `gt_envers`, `gt_mur` : tôle interrogée par rayons, baies, entourages à deux faces, peau en cases pour l'habitacle.
- `gt_caisse`, `gt_demibloc`, `gt_feuillures`, `gt_coffre`, `gt_doublures` : coque étanche (tablier, auvent, plancher, gros tunnel, bas de caisse, quatre passages de roue, joues et tourelles, façade, cloison arrière, plage, coffre, doublures du capot et du couvercle).
- `gt_face_radiateur` : condenseur à ailettes, traverse de choc et faces des deux échangeurs derrière la calandre (statique, hors de la boîte rigide du moteur).
- `gt_moteur` : carter, bloc, deux culasses et couvre-culasses, bobines, distribution, collecteurs à turbine intégrée et descentes, filtres à air et conduits, échangeurs et tubes, papillons, plénum, rampes d'injection, courroie et accessoires, cloche d'embrayage et arbres, radiateur et deux ventilateurs, batterie, fusibles, calculateur, servofrein, bocaux, tuyaux de frein, jauge, faisceaux.
- `gt_habitacle` : planche, combiné à trois cadrans (compteur 0-340, compte-tours 0-8, jauges), écran central, quatre aérateurs, climatisation, volant à trois branches et palettes, console, sélecteur, frein à main, pédales, deux baquets et deux petites places, ceintures, portes, ciel, pare-soleil, rétroviseur, pilote.
- Les ressorts dessinés par le jeu rentrent jusqu'à |y| 0,523 : tourelles avant élargies (x 1,23 à 1,46) et paroi arrière du coffre ramenée à 0,51, sinon on les voit capot ou coffre parti.
- L'aileron suit le couvercle grâce à quatre platines boulonnées sous la peau (`gt_doublures`) : sans elles, la règle d'accroche du jeu le laisse en l'air.
- Clé `FLUSH` (deux jeux) : sans elle les ouvrants découpés sont posés 12 mm au-dessus de la caisse et recouvrent la poignée de porte.
- Clé `fichefix=gt_rentrer` (lue par `tools/blender/fiches.py`) : l'étape qui rentre l'habitacle sous la tôle n'agit qu'à l'export ; sans elle les fiches du menu montrent des pointes noires aux feux et aux montants. `EXPORT=1` ne convient pas (les roues disparaissent).
- La boîte rigide du moteur est calculée par aire : garder le dessus du cache sous 0,75 m, sinon la tôle avant la touche (`enfoncement.tscn`).
- `gt_rentrer`, `gt_alleger` : rien ne dépasse de la tôle ; allègement de l'extérieur à moins de 2 mm.
- Fiche : `interieur`, `hidfix`, `intv`, `glassx`, `lid`, `lat`, `capot`, `hcr`, `hcb`, `tab`, `fixe`, `tient`, `aonu`, `hidao`, `aopart`, `aok`, `aolis`, `checkw_extra`, `fusmat`.
- Vue cockpit : fiche `gt` de `tools/blender/habitacle_ck.py`, clé `hab` dans les deux jeux.

Règles des clés de fiche : [Dégâts](agents/degats.md#coque-étanche-modelée).

## Attendus par domaine

| Domaine | Tenu | Preuve |
|---|---|---|
| Étanchéité | oui | [tableau](#étanchéité) |
| Moteur | oui | bloc à 100 % après tous les chocs, 8 cm d'écart avec la tôle (`enfoncement_web.js`, `enfoncement.tscn`), rien au-dessus du capot fermé |
| Intérieur | oui | `pilote`, `mains`, `miroirs`, `cockpit_fit`, `cockpit_match` réussis dans les deux jeux |
| Dégâts | oui | `VIDE` 0 morceau, `crush_box` OK |

## Étanchéité

`etancheite_web.js`, en millièmes : depuis l'habitacle / depuis dehors / meuble devant la tôle. Le plus mauvais de trois tirages (`graine=4242`, `1111`, `7777`). 0 écart sur les six lancements ; avant la mission, sans coque, 13 états sur 13 en échec en xHigh, et le banc refusait la Standard.

| État | Standard | xHigh | Maximum admis |
|---|---:|---:|---:|
| Neuve | 0 / 0 / 0 | 0 / 0 / 0 | 0,05 / 0,05 / 0 |
| Capot parti | 0 / 0,01 / 0 | 0 / 0,01 / 0 | 0,05 / 0,05 / 0 |
| Coffre parti | 0 / 0 / 0 | 0 / 0 / 0 | 0,05 / 0,05 / 0 |
| Portes parties | 0,03 / 0,01 / 0 | 0 / 0,03 / 0 | 0,05 / 0,05 / 0 |
| Ailes parties | 0 / 0 / 0 | 0 / 0 / 0 | 0,05 / 0,05 / 0 |
| Tout retiré | 0,03 / 0,04 / 0 | 0 / 0,03 / 0 | 0,05 / 0,05 / 0 |
| Choc avant | 0,01 / 0 / 0 | 0 / 0,01 / 0 | 0,2 / 0,1 / 0,1 |
| Très gros choc avant | 0 / 0,01 / 0 | 0,01 / 0,01 / 0 | 0,2 / 0,1 / 0,1 |
| Choc de coin | 0,01 / 0,03 / 0 | 0 / 0,01 / 0 | 0,3 / 0,1 / 0,1 |
| Tonneau | 0 / 0,01 / 0 | 0,01 / 0 / 0 | 0,2 / 0,2 / 0,5 |
| Choc arrière | 0 / 0,01 / 0 | 0 / 0,01 / 0 | 0,2 / 0,1 / 0,1 |
| Choc de côté | 0 / 0 / 0 | 0 / 0 / 0 | 0,5 / 3 / 3 |
| Épave, quatorze chocs | 0,04 / 0,03 / 0 | 0,04 / 0,01 / 0,04 | 1,5 / 3 / 3,5 |

## Coût

Huit `gt` dans le champ, stade, web, 960 × 540, rendu logiciel SwiftShader, Xeon quatre cœurs à 2,10 GHz, sans carte graphique, avant et après en alternance (`realisme_web.js`, `HUIT=gt`). Moyenne de 20 images, médiane de trois séries en xHigh et de six en Standard.

| Mesure | Avant | Après | Écart |
|---|---:|---:|---:|
| Image xHigh | 4 017 ms | 3 925 ms | −2 % |
| Image Standard | 1 217 ms | 1 402 ms | +15 % |
| Chargement jusqu'à la partie, xHigh | 46,4 s | 47,1 s | +2 % |
| Chargement jusqu'à la partie, Standard | 8,0 s | 8,1 s | +1 % |
| Dessins, xHigh / Standard | 166 / 150 | 174 / 166 | +8 / +16 |

Standard, coût d'`intv=1` (habitacle vu par les vitres) isolé sur trois autres séries : sans lui 1 294 ms (avant 1 204, après 1 395), soit environ la moitié de l'écart. Il ajoute un dessin de vitre par voiture ; l'autre dessin vient de la peinture des pièces fixes (compartiment, doublures), que le code commun regroupe à part parce qu'elle reçoit l'ombre (`Lot.key` dans `docs/index.html`).

Le fichier xHigh n'est chargé que sur ordinateur aux réglages xHigh et PC (`vehTry`, `XQ=QL>=3`).
