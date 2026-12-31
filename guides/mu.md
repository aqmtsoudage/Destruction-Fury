# Murmure · mu

Berline électrique à hayon, Tesla Model S de la génération restylée de 2021, version Plaid : trois moteurs (un à l'avant, deux à l'arrière), transmission intégrale, batterie sous le plancher, coffre avant, conduite à gauche, volant en manche (« yoke »), sélecteur sur la console. 4,98 m de long.

Faux emblèmes ; aucun logo ni nom de marque.

## État

Jouable sur Web et Godot de Low à PC. Coque étanche, motorisation, intérieur et vue cockpit propres depuis le 30 décembre 2026.

| Qualité | Triangles (avant) | Objets (avant) | Matières (avant) | DFV gzip, octets (avant) | GLB, octets (avant) | WHEELCLASH |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 51 533 (42 078) | 55 (40) | 25 (20) | 492 572 (411 217) | 2 133 396 (1 637 668) | 0 |
| xHigh | 120 317 (93 768) | 55 (40) | 25 (20) | 1 098 087 (859 955) | 4 315 896 (3 156 412) | 0 |

Standard dépasse 50 000 de 1 533 triangles (tolérance 2 000) : passages de roue, planche et moteur visibles. xHigh reste sous les 150 000 visés. Matières et objets sont à la limite : rien ne s'ajoute sans regrouper. Vue cockpit : `hab_mu.glb`, chargée seulement pour le véhicule du joueur.

## Références

- **Carrosserie** : plans cotés et photos des entrées `mu` de [log.md](../log.md).
- **Motorisation** : [InsideEVs, groupe arrière Plaid](https://insideevs.com/news/540692/tesla-plaid-drive-rear-unit/), [groupe avant](https://insideevs.com/news/543145/tesla-plaid-front-drive-unit/), [The Drive, démontage du Model S Plaid](https://www.thedrive.com/tech/42119/tearing-down-the-tesla-model-s-plaid), manuel du propriétaire (batterie 12 V).
- **Intérieur** : [Electrek, intérieur du Model S 2021](https://electrek.co/2021/01/27/tesla-unveils-new-model-s-x-interior-crazy-steering-wheel/), photo hors dépôt.
- **Estimés, faute de source** : places de la batterie 12 V, de la pompe à chaleur et du vase, cheminement des durites et des câbles, toutes les cotes des organes et des habillages.
- **Donnée de jeu contradictoire, non modifiée** : `cyl: 4` pour une voiture électrique.

## Modèle

`tools/blender/blend_cars.py`, bloc `TS` (commun au Model Y, cotes par véhicule dans le dictionnaire `TS`) :

- `ts_coque`, `ts_demibloc` : tablier, auvent, plancher plat, bas de caisse, quatre passages de roue, montants, cadre et flancs de coffre, compartiment avant et coffre avant. Peinture jusqu'à la ceinture de caisse seulement, garniture au-dessus.
- `lat`, `ts_coque` (bas de la bordure de vitre), `ts_joints` : la porte arrachée emporte sa vitre, le joint de ceinture et le cache du montant milieu.
- `ts_capot_d`, `ts_volet`, `ts_portes` : doublures du capot, du hayon et des portes.
- `ts_moteur` (`moteur`) : groupe avant, onduleur, demi-arbres, berceau, câbles orange, batterie 12 V, servofrein, vase, vannes, durites ; `ts_arriere` (`trunkin`) : deux moteurs arrière ; batterie haute tension dans la coque.
- `ts_sieges`, `ts_planche`, `ts_volant`, `ts_console`, `ts_divers` : sièges, banquette, ceintures, planche à décor de bois, écrans, volant en manche, touches P R N D, chargeurs, rétroviseur, pare-soleil, tapis, coffre.
- `ts_rentrer` (à l'export et pour la fiche du menu) : sommets de la coque et des doublures ramenés sous la peau.
- Clés par `ts_fiche` : `tient`, `tab`, `lat`, `gate`, `gaten`, `capot`, `hcr`, `hcb`, `engar`, `intv`.
- Vue cockpit : fiche `mu` de `tools/blender/habitacle_ck.py`, clé `hab` dans les deux jeux. L'œil se déduit du volant modelé (1,19 m) : volant 6 cm et console 4 cm plus bas que dans le premier jet, sinon le pare-brise se réduit à une fente.

## Attendus par domaine

| Domaine | Tenu | Preuve |
|---|---|---|
| Étanchéité | oui | `etancheite_web.js`, 13 états, Standard et xHigh, tirages 4242, 1111 et 7777 ; départ : environ 980 ‰ depuis l'habitacle |
| Moteur | oui | bloc à 100 % après tous les chocs, recul 1 cm, tôle à 39 cm au moins (web) et 42 cm (Godot) |
| Intérieur | oui | `pilote`, `mains`, `miroirs` (Web et Godot), `cockpit_fit`, `cockpit_match` réussis |
| Carrosserie fermée | oui, à quelques points près | peinture, verre et garnitures noires à 1 mm de la version de départ ; lancer de rayons du dehors, toutes pièces comprises : il reste quelques dizaines de rayons sur environ 500 000 où la coque affleure de 1 à 3 cm (voir Limites) |

## Limites

- Coque qui affleure encore de 1 à 3 cm en quelques points vus de biais : pied de montant avant, haut de l'arche arrière, près du phare et du feu (une quarantaine de rayons sur environ 500 000).
- Tiré du code commun, non modifié : les cuisses du pilote commun entrent de 9 à 11 cm dans l'assise (8 à 12 cm sur `g1` et `sp`).
- Coffre ouvert : les pointes intérieures des feux arrière, fixés à la caisse, dépassent sur l'ouverture.
- `crush_box.gd`, point de départ par défaut (9 m du mur) : après le premier choc, le nez, tassé de 9 cm de plus qu'au départ (bloc moteur modelé), bute de face sur la rampe du stade et la voiture ne repart pas dans le banc. À 8, 10 et 12 m : réussi.
- Pied de rétroviseur raccourci du côté de l'habitacle : de dehors, la garniture noire se voit 1 à 2 cm derrière à la place, silhouette inchangée.
- Aucune photo du compartiment avant nu ni des groupes de traction n'a servi de mesure.
