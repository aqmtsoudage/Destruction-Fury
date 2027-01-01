# Sillage · my

SUV électrique compact à hayon, Tesla Model Y de 2020 à 2024, grande autonomie à deux moteurs : un à l'avant, un à l'arrière, transmission intégrale, batterie sous le plancher, coffre avant, conduite à gauche, volant rond à commodos, écran central seul. 4,75 m de long.

Faux emblèmes ; aucun logo ni nom de marque.

## État

Jouable sur Web et Godot de Low à PC. Coque étanche, motorisation, intérieur et vue cockpit propres depuis le 30 décembre 2026.

| Qualité | Triangles (avant) | Objets (avant) | Matières (avant) | DFV gzip, octets (avant) | GLB, octets (avant) | WHEELCLASH |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 49 606 (40 429) | 51 (36) | 25 (21) | 475 662 (387 191) | 2 035 648 (1 532 868) | 0 |
| xHigh | 118 735 (92 445) | 51 (36) | 25 (21) | 1 087 632 (848 874) | 4 199 156 (3 048 436) | 0 |

xHigh reste sous les 150 000 visés. Matières à la limite. Vue cockpit : `hab_my.glb`, chargée seulement pour le véhicule du joueur.

## Références

- **Carrosserie** : plans cotés et photos des entrées `my` de [log.md](../log.md).
- **Motorisation** : [MarkLines, démontage Munro](https://www.marklines.com/en/report/Munro007_202105), [InsideEVs, groupe arrière](https://insideevs.com/news/659851/tesla-model-y-rear-drive-unit-teardown-video/), [manuel du propriétaire](https://www.tesla.com/ownersmanual/2020_2024_modely/en_us/GUID-AE762FFF-8268-4BDF-9246-A2BB8D17B0B4.html).
- **Intérieur** : [Electrek, intérieur du Model Y 2021](https://electrek.co/2021/01/01/tesla-updates-interior-design-model-y-electric-suv/), photo hors dépôt.
- **Estimés, faute de source** : places du « superbottle », de la batterie 12 V et de la pompe à chaleur, cheminement des durites et des câbles, toutes les cotes des organes et des habillages.
- **Donnée de jeu contradictoire, non modifiée** : `cyl: 4` pour une voiture électrique.

## Modèle

Mêmes fonctions que la [Murmure](mu.md) (`tools/blender/blend_cars.py`, bloc `TS`), avec ses cotes : banquette et coffre plus hauts, planche à décor de noyer, écran central clair, volant à trois branches avec deux commodos, console jusqu'au plancher, un seul moteur arrière. Vue cockpit : fiche `my` de `tools/blender/habitacle_ck.py`, clé `hab` dans les deux jeux.

Comme sur la Murmure, `lat`, `ts_coque` (bas de la bordure de vitre) et `ts_joints` font partir la vitre, le joint de ceinture et le cache du montant milieu avec la porte arrachée.

## Attendus par domaine

| Domaine | Tenu | Preuve |
|---|---|---|
| Étanchéité | oui | `etancheite_web.js`, 13 états, Standard et xHigh, tirages 4242, 1111 et 7777 ; départ : environ 980 ‰ depuis l'habitacle |
| Moteur | oui | bloc à 100 % après tous les chocs, recul 1 cm (web) et 0 (Godot), tôle à 31 cm au moins |
| Intérieur | oui | `pilote`, `mains`, `miroirs` (Web et Godot), `cockpit_fit`, `cockpit_match` réussis |
| Carrosserie fermée | oui, à quelques points près | peinture, verre et garnitures noires à 1 mm de la version de départ ; lancer de rayons du dehors, toutes pièces comprises : il reste quelques dizaines de rayons sur environ 500 000 où la coque affleure de 1 à 3 cm (voir Limites) |

## Limites

- Coque qui affleure encore de 1 à 3 cm en quelques points vus de très bas : bord du plancher sous le seuil des portes (une trentaine de rayons sur environ 500 000).
- Tiré du code commun, non modifié : les cuisses du pilote commun entrent de 9 à 11 cm dans l'assise (8 à 12 cm sur `g1` et `sp`).
- Coffre ouvert : les pointes intérieures des feux arrière, fixés à la caisse, dépassent sur l'ouverture.
- Pied de rétroviseur raccourci du côté de l'habitacle : de dehors, la garniture noire se voit 1 à 2 cm derrière à la place, silhouette inchangée.
- Deux petites facettes de la coque se recouvrent derrière les roues arrière (12 cm², même matière, même sens).
- Aucune photo du compartiment avant nu ni des groupes de traction n'a servi de mesure.
