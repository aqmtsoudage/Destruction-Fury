# Marmotte · ra

SUV compact (Toyota RAV4 XA50, 2019-2021 avant retouche) : cinq portes, hybride AWD-i (quatre cylindres 2,5 l A25A-FXS transversal avec boîte-pont électrique, moteur électrique arrière, batterie haute tension sous la banquette), volant à gauche. Catégorie SUV. Emblèmes, plaques et monogrammes inventés.

## État

Jouable sur Web et Godot de Low à xHigh. Extérieur livré par la PR 197 ; coque étanche, chaîne hybride, habitacle et vue cockpit ajoutés ensuite. La carrosserie fermée n'a pas changé.

| Qualité | Triangles | Groupes | Matières | DFV gzip (octets) | GLB (octets) | WHEELCLASH |
|---|---:|---:|---:|---:|---:|---:|
| Standard, avant | 49 838 | 54 | 25 | 474 600 | 2 132 124 | 0 |
| Standard | 51 969 | 55 | 24 | 539 651 | 2 441 488 | 0 |
| xHigh, avant | 125 821 | 54 | 25 | 1 111 226 | 4 388 876 | 0 |
| xHigh | 173 282 | 55 | 24 | 1 604 291 | 6 569 948 | 0 |

Standard au-delà de 50 000 (tolérance de 2 000, utilisée en entier) : la caisse comptait déjà 49 838 triangles ; habitacle, moteur, coque et face intérieure des joints de porte ajoutés sont visibles, les pièces cachées sont allégées.

xHigh au-delà de 150 000 (23 282) : habitacle (27 007), moteur et parties hybrides (17 758), coque et doublures (18 340).

Vue cockpit : `hab_ra.glb`, 19 463 triangles, 407 307 octets gzip, chargé seulement pour le véhicule conduit.

## Références (hors dépôt)

- **Moteur** : [Toyota Dynamic Force](https://en.wikipedia.org/wiki/Toyota_Dynamic_Force_engine) (A25A-FXS, 2 487 cm³, 87,5 × 103,4 mm, 14:1, injection D-4S, cycle Atkinson) ; [fiche technique Toyota UK du RAV4 hybride rechargeable](https://media.toyota.co.uk/wp-content/uploads/sites/5/pdf/241127-RAV4-PHEV-Tech-Specs.pdf) ; photo de presse du compartiment et schéma d'énergie ([Toyota pressroom](https://pressroom.toyota.com/)).
- **Pompe à eau électrique** (moteur sans courroie) : catalogues de pièces (Toyota 161A0-39025) ; fiabilité faible, sans affectation au modèle.
- **Planche, sièges, console, garnitures** : photos de presse d'un RAV4 Limited Hybrid 2019 américain. Elles servent à mesurer et ne sont pas dans le dépôt.
- **Estimé** : cotes du bloc sous son cache, organes arrière (moteur, batteries), dessous du capot, coffre et détails du plancher.

Données de jeu conformes au vrai véhicule : `drive` intégrale, `cyl` 4, moteur avant.

## Modèle

`tools/blender/blend_cars.py`, blocs `RA-SKIN` (caisse) et `RA-HAB-BEGIN` / `RA-HAB-END` :

- `rh_coque`, `rh_demibloc`, `rh_doublure`, `rh_volet` : tablier, auvent, plancher, joues, quatre passages de roue, bas de caisse, dos et coffre. `rh_demil` et `rh_dessus` mesurent la tôle pour que la coque la touche.
- `rh_capot_d` : doublure du capot. `rh_moteur` : quatre cylindres, boîte-pont, onduleur et câble orange, radiateur, ventilateur, vases, boîtiers, filtre à air. Bloc rigide devant le tablier (`tab`) ; radiateur, façade, boîtiers et conduit d'air sont en objets `coque` et se plient avec la tôle.
- `RaSkin.fin` : les joints noirs des vitres de porte et le cache du montant milieu suivent leur porte (`vitav`, `vitar`), avec leur face intérieure. Le caisson des garnitures de porte aussi (`rh_caches`). La découpe de la porte avant passe derrière le montant de pare-brise, qui reste. Les joints de porte partent avec elle, et les feux arrière sont coupés au joint du hayon. Le pourtour de la lunette suit le hayon (`volet`) ; le becquet reste sur la caisse, contrairement au vrai véhicule : seul dessiné de dehors, il laissait un jour (0,2 ‰).
- `rh_arriere` (groupe `trunkin`) : moteur électrique arrière, batterie haute tension, batterie 12 V, gaine.
- `rh_planche`, `rh_volant`, `rh_console`, `rh_sieges`, `rh_garnitures`, `rh_malle`, `rh_divers`, `rh_pilote` : habitacle.
- `rh_caches` (`hidfix`) : allège moteur et intérieur (petites pièces cachées retirées, sommets soudés puis décimation), après l'occlusion.
- Standard : faces avant seules pour les nervures (`ra_nid`), joints au pas de 4 cm (`ra_sm`).

Vue cockpit : fiche `ra` de `habitacle_ck.py`.

## Contrôle mesuré

Banc logiciel (SwiftShader, llvmpipe), Xeon quatre cœurs 2,60 GHz. Aucun matériel réel.

Résultats ci-dessous relevés avant les dernières retouches (découpe de porte, angle d'auvent, assises, joints et feux au hayon) ; relance en cours.

- `etancheite_web.js`, 13 états, Standard et xHigh, tirages 4242, 1111 et 7777 : 0 écart sur les six lancements. Avant : 13 états sur 13 en échec (77 à 80 ‰ de fuite vers l'intérieur, voiture neuve en Standard).
- `enfoncement_web.js`, `enfoncement.tscn` : bloc à 100 %, tôle jamais au travers.
- `pilote`, `mains`, `miroirs`, `vitres_portes` (Web et Godot), `cockpit_fit`, `cockpit_match`, `crush_box`, `roof_crush`, `echappement`, `lots.tscn`, `veh_mur.py --check`, tests des paquets : OK.
- `vide` 0 morceau, WHEELCLASH 0.
- `lots_web.js` : 1 écart en Standard et en xHigh, voiture neuve, 7 points sur le bord avant du capot (avant : 0).
- Huit `ra`, arène 6, 960 × 540, avant et après en alternance, trois tours de 12 images, moyenne : xHigh 3 882 → 4 100 ms (+5,6 %), Standard +7,3 % ; chargement inchangé. Mesuré avant les dernières retouches (environ 800 triangles de plus en xHigh).

## Non vérifié

- Puce graphique, Mac, téléphone et export Web de Godot réels.
- Rendu `mobile` de Godot (pas de Vulkan sur le banc).
