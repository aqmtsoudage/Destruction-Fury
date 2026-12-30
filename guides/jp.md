# Rocheuse · jp

Tout-terrain 2 portes, Jeep Wrangler Rubicon de la génération JL (2018-2023) : quatre cylindres turbo essence de 1 995 cm³ en long à l'avant, boîte automatique à 8 rapports, transmission intégrale, conduite à gauche. 4,24 m de long.

Faux emblèmes ; aucun logo ni nom de marque.

## État

Jouable sur Web et Godot de Low à PC. Capot, portes, ailes, pare-chocs, marchepieds et hayon bas (avec la roue de secours) s'arrachent ; la lunette reste sur le toit. Habitacle fermé, moteur, intérieur et vue cockpit propres depuis le 29 décembre 2026, sur la méthode de [La Gouaille `g1`](../tools/blender/prompts/vehicule-de-reference.md).

| Qualité | Triangles (avant) | Objets (avant) | Matières | DFV gzip, octets (avant) | GLB, octets (avant) | WHEELCLASH |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 49 479 (35 565) | 55 (67) | 22 | 477 066 (321 903) | 2 679 172 (1 862 344) | 0 |
| xHigh | 136 863 (78 571) | 55 (67) | 22 | 1 105 659 (617 137) | 5 419 008 (3 183 152) | 0 |

xHigh reste sous les 150 000 visés : la réserve des 200 000 n'est pas entamée. Vue cockpit : `hab_jp.glb`, chargée seulement pour le véhicule du joueur.

## Références

- **Carrosserie et cotes** : voir les entrées `jp` de [log.md](../log.md) (cotes FCA, photos libres hors dépôt).
- **Moteur** : [Wikipedia, FCA Global Medium Engine](https://en.wikipedia.org/wiki/FCA_Global_Medium_Engine) (quatre en ligne, 84 × 90 mm, bloc et culasse en aluminium, turbo à double entrée, injection directe) ; [liste du compartiment 2.0 du manuel](https://www.jewrangler.com/jeep_wrangler_2_0l_gasoline_engine-612.html) (batterie, fusibles, jauge, remplissage, vases, liquide de frein, lave-glace, filtre à air).
- **Estimés, faute de source** : implantation en long (déduite de la boîte de transfert), côtés de l'échappement, du turbo, de l'admission, de la batterie et du filtre, radiateur, ventilateur, courroie et toutes les cotes des accessoires.
- **Intérieur** : descriptions de presse (combiné à écran de 7 pouces, aérateurs ronds, écran central, commandes au centre de la planche, leviers, poignées de montant). Aucune photo de l'habitacle ni du compartiment moteur n'a pu être obtenue : formes et cotes intérieures estimées.
- **Données de jeu** : aucune contradiction d'architecture (4 cylindres, transmission intégrale) ; rien n'est changé.

## Modèle

`tools/blender/blend_cars.py`, bloc `jp` :

- `jp_coque`, `jp_peau` : doublure retournée de toutes les faces noires de la caisse (plancher, passages de roue, toit rigide), tablier, tunnel, plancher de coffre, cadres de porte et de hayon, joues et façade du compartiment. Clés `tient`, `tab`, `aonu`, `hidao`.
- `jp_ouvrants` : contre-porte, contre-hayon, dessous de capot et son isolant. Clés `capot`, `gate`, `gaten`, `lat`, `hcb`, `hcr`.
- `jp_moteur` : bloc, culasse, cache, cloche de boîte, courroie et poulies, alternateur, compresseur, turbo, collecteurs, admission, filtre, refroidisseur d'air, radiateur, ventilateur, batterie, boîtes à fusibles, faisceaux, durites et vases.
- `jp_interieur` : planche, combiné à aiguilles et chiffres (xHigh), écran central schématique, commandes, volant à trois branches, sélecteur, levier de transfert, frein à main, pédales, baquets, banquette, ceintures, arceau sonore, pare-soleil, rétroviseur, coffre.
- Vue cockpit : fiche `jp` de `tools/blender/habitacle_ck.py`, clé `hab` dans les deux jeux.

## Attendus par domaine

| Domaine | Tenu | Preuve |
|---|---|---|
| Étanchéité | oui | `etancheite_web.js`, 13 états, Standard et xHigh, tirages 4242, 1111 et 7777 ; main : 616 à 627 ‰ depuis l'habitacle, voiture neuve |
| Moteur | oui | bloc à 100 % après tous les chocs (`enfoncement_web.js`, `enfoncement.tscn`), aucun sommet hors de la tôle fermée ; déformation avant 4/9/17/20 % (main : 4/9/19/22 %) |
| Intérieur | oui | `pilote`, `mains`, `miroirs` (Web et Godot), `cockpit_fit`, `cockpit_match` réussis |
| Dégâts | oui, avec les limites ci-dessous | six chocs rendus en Low et xHigh dans les deux jeux (`web_test.js`, `damage_test.tscn`) ; tous ouvrants arrachés : VIDE 0 morceau |

## Coût

Huit `jp` dans le champ, arène 0, web, 1280 × 720, rendu logiciel SwiftShader, quatre cœurs, avant et après enchaînés (`realisme_web.js`, `HUIT=jp`, 60 images). Aucune puce graphique réelle. Mesuré avant les dernières retouches (+410 triangles en xHigh).

| Mesure | Avant | Après | Écart |
|---|---:|---:|---:|
| Image xHigh, médiane | 5 311 ms | 5 385 ms | +1,4 % |
| Image xHigh, moyenne | 5 388 ms | 5 508 ms | +2,2 % |
| Image Standard, médiane | 1 779 ms | 1 878 ms | +5,6 % |
| Image Standard, moyenne | 1 878 ms | 1 908 ms | +1,6 % |
| Chargement jusqu'à la partie, xHigh | 48,7 s | 48,5 s | 0 % |
| Chargement jusqu'à la partie, Standard | 7,6 s | 8,3 s | +9 % |
| Triangles dessinés, xHigh | 1 076 800 | 1 389 291 | +29 % |

## Limites

- Aucune photo de l'habitacle ni du compartiment moteur : formes intérieures et implantation du moteur estimées (voir Références). L'écran central est schématique.
- Carrosserie fermée : silhouette comparée à main au pas de 1 cm (maillages extérieurs) : 100 % en plan et de face, 99,76 % de profil (liseré de 1 cm sous la caisse, petite zone de 4 × 16 cm à l'avant) ; recouvrement avec les plans non remesuré. Des matières ont été fusionnées pour tenir sous 55 objets (marchepieds et pare-chocs en `flarem`, feux arrière `red` au lieu de `redd`, lentilles blanches arrière en `ltx`) : l'insert des marchepieds est plus terne.
- Godot en Low, portière arrachée : liseré en dents de scie le long du montant arrière.
- Code commun, Low : une portière arrachée reste peinte à sa place (web) ; derrière une vitre cassée, ni habitacle ni pilote.
- `miroirs_web.js` en xHigh : le délai de 45 s du banc est trop court pour SwiftShader ; réussi avec 240 s.
- Faces vues de dos, voiture neuve, xHigh : 22 rayons sur 150 000 depuis dehors (main : 22), aucune par-dessous, 470 sur 100 000 depuis l'œil du pilote (main : 34 685).
- Surfaces de matières différentes à moins de 0,4 mm : 19 couples de triangles (main : 6), surtout à l'intérieur du moteur.
- Non vérifié : puce graphique, Mac, Windows et téléphone réels ; export Web de Godot ; référence d'étanchéité xHigh sur main (le banc s'est figé) ; scintillement en mouvement.
