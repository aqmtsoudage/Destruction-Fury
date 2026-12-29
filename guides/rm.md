# Le Balèze · rm

Pick-up plein format de 2019 à 2024 (Ram 1500 Crew Cab, cinquième génération, benne de 6 pieds 4 pouces) : quatre portes, V8 essence de 5,7 l longitudinal à l'avant, transmission intégrale, volant à gauche. Catégorie 4x4.

Lettrage de calandre imité, à la demande du propriétaire ; aucun logo sur le volant, les instruments ni le moteur.

## État

Jouable sur Web et Godot de Low à PC, modes Classique, Fury et Nawak. Habitacle fermé, moteur et intérieur modelés les 28 et 29 décembre 2026, sur la méthode de [La Gouaille](g1.md).

| Qualité | Triangles (avant) | Groupes | Matières | DFV gzip (octets) | GLB (octets) | WHEELCLASH |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 49 753 (49 821) | 55 (51) | 25 (24) | 516 480 (471 263) | 2 435 724 (2 300 160) | 0 |
| xHigh | 172 837 (147 279) | 55 (51) | 25 (24) | 1 625 229 (1 277 912) | 6 877 236 (5 285 720) | 0 |

Vue cockpit : `hab_rm.glb`, 16 608 triangles, 402 Ko sur le Web ; chargée seulement pour le véhicule du joueur.

Triangles xHigh au-delà des 150 000 visés : 22 837. Le moteur en prend 15 899, l'intérieur 26 875 (7 795 avant), la coque 4 506 ; les facettes cachées retirées du reste en rendent environ 14 000.

## Références

- **Cotes et moteur** : V8 à 90°, soupapes en tête, 5 654 cm³, 99,5 × 90,9 mm, compression 10,5, 395 ch, 556 Nm, longitudinal avant ([auto-data](https://www.auto-data.net)) ; communiqué du constructeur de la Ram 1500 2019 ; vues capot ouvert d'une 2019 5.7 (CarCareKiosk, Wikimedia Commons).
- **Intérieur** : Laramie Crew Cab 2019, cuir noir, volant à gauche, écran de 8,4 pouces (rightfootdown.com, 5thgenrams.com, carpro.com, brochure 2019).
- Photos hors dépôt. **Estimés** : bocal d'expansion, hauteurs exactes du moteur, nombre de pales du ventilateur.

## Modèle

`tools/blender/blend_cars.py`, bloc `RM` :

- `rm_coque`, `rm_demibloc`, `rm_anneau`, `rm_capot`, `rm_hcr`, `rm_lat` : coque étanche. La cloison de cabine et le fond de benne sont des tôles fermées, sous la benne comme derrière les sièges.
- `rm_mat`, `rm_moteur` : bloc, culasses, admission, boîtier papillon, boîte à air, alternateur, courroie, collecteurs, cloche de boîte, batterie, calculateurs, servofrein, durites et faisceaux. Radiateur et ventilateur dans l'objet `coque`.
- `rm_interieur` : planche, combiné, écran, volant, console, commande de boîte ronde, sièges, banquette 60/40, ceintures, garnitures, ciel, pilote.
- `rm_embrasure`, `rm_cach`, `rm_enfouies` : jours autour des vitres, facettes jamais vues.
- `rm_allege` : pièces intérieures et moteur de moins de 80 cm à 66 % de leurs triangles, Standard seul.

## Attendus par domaine

| Domaine | Tenu | Preuve |
|---|---|---|
| Extérieur | inchangé | seize vues, matière et profondeur de 437 000 points comparées à `main` : écart d'environ 0,1 %, sur des arêtes et des joints, hors passages de roue (fermés volontairement) |
| Étanchéité | oui | [tableau](#étanchéité) |
| Moteur | oui | bloc à 100 % de sa forme après tous les chocs, 3 cm d'écart avec la tôle (`enfoncement_web.js`, `enfoncement.tscn`) |
| Intérieur | oui | `pilote`, `mains`, `miroirs`, `cockpit_fit`, `cockpit_match` réussis dans les deux jeux |
| Garnitures de porte | oui | chacune part avec sa porte, mêmes nombres sur Web et Godot |
| Moteur caché capot fermé | oui | 0 point visible sur dix vues, Standard et xHigh ; témoin capot retiré : 24 221 points de dessus |
| Scintillement | pas d'ajout net | dix vues rendues avec deux plans proches : 5 264 points instables contre 5 148 avant, en xHigh |
| Dégâts | oui | `VIDE` 0 morceau |

## Étanchéité

`etancheite_web.js`, en millièmes : depuis l'habitacle / depuis dehors / meuble devant la tôle. Le plus mauvais de trois tirages (`graine=4242`, `1111`, `7777`). Avant : 13 états sur 13 hors limite.

| État | Standard | xHigh | Maximum admis |
|---|---:|---:|---:|
| Neuve | 0,01 / 0,01 / 0 | 0,01 / 0 / 0 | 0,05 / 0,05 / 0 |
| Capot parti | 0,03 / 0 / 0 | 0,01 / 0,01 / 0 | 0,05 / 0,05 / 0 |
| Hayon parti | 0 / 0,01 / 0 | 0 / 0 / 0 | 0,05 / 0,05 / 0 |
| Portes parties | 0 / 0 / 0 | 0 / 0 / 0 | 0,05 / 0,05 / 0 |
| Ailes parties | 0 / 0,01 / 0 | 0,03 / 0,03 / 0 | 0,05 / 0,05 / 0 |
| Tout retiré | 0 / 0,04 / 0 | 0,01 / 0,01 / 0 | 0,05 / 0,05 / 0 |
| Choc avant | 0,01 / 0,05 / 0 | 0,03 / 0,03 / 0 | 0,2 / 0,1 / 0,1 |
| Très gros choc avant | 0,04 / 0,04 / 0 | 0,03 / 0,04 / 0 | 0,2 / 0,1 / 0,1 |
| Choc de coin | 0,05 / 0,05 / 0 | 0,03 / 0,03 / 0 | 0,3 / 0,1 / 0,1 |
| Tonneau | 0,03 / 0,01 / 0 | 0,05 / 0 / 0 | 0,2 / 0,2 / 0,5 |
| Choc arrière | 0,01 / 0,01 / 0 | 0 / 0,01 / 0 | 0,2 / 0,1 / 0,1 |
| Choc de côté | 0,07 / 0,03 / 0 | 0,07 / 0 / 0 | 0,5 / 3 / 3 |
| Épave, quatorze chocs | 0,2 / 0,01 / 0 | 0,1 / 0,03 / 0 | 1,5 / 3 / 3,5 |

## Coût

Huit véhicules dans le champ (sept Balèze et La Gouaille), arène 6, web, 960 × 540, rendu logiciel SwiftShader, Xeon quatre cœurs à 2,30 GHz, avant et après en alternance.

| Mesure | Avant | Après | Écart |
|---|---:|---:|---:|
| Image xHigh, médiane (cinq séries) | 2 847 ms | 3 006 ms | +5,6 % |
| Image Standard, médiane (deux séries) | 1 005 ms | 1 071 ms | +6,5 % |
| Chargement jusqu'à la partie, xHigh (cinq séries) | 33,6 s | 34,4 s | +2,5 % |
| Chargement jusqu'à la partie, Standard (deux séries) | 6,5 s | 6,5 s | 0 |
| Triangles dessinés, xHigh | 1 486 868 | 1 815 609 | +22 % |

Le paquet xHigh passe de 1,28 à 1,63 Mo ; la vue cockpit ajoute 0,40 Mo pour le joueur seulement.

## Données de jeu

Inchangées, et conformes au vrai véhicule : huit cylindres, 395 ch, intégrale.

## Limites

- `enfoncement_web.js` en xHigh signale le flanc (23 cm) : comme avant la mission et comme `g1` ; la qualité par défaut du contrôle est réussie.
- Découpe de la porte avant au montant milieu : jusqu'à 1 cm du vrai joint.
- Portes arrachées et soleil rasant : plancher et banquette très clairs ; l'éclairage traverse la cabine, le modèle n'est pas en cause (ils redeviennent sombres soleil éteint).
- Simplifiés : pictogrammes des commandes au volant, graphisme de l'écran, socles de siège en caissons, durite supérieure un peu fine, manchon isolant de batterie.
- Bande bleue de quelques centimètres visible à l'angle du tablier et de l'aile, côté passager, capot retiré.
- Images par seconde non mesurées sur une puce graphique, un Mac ou un téléphone réels.
