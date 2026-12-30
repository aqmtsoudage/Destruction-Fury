# Panthère · cy

SUV coupé sportif de 2021 (Porsche Cayenne Turbo GT Coupé) : V8 4,0 l biturbo longitudinal à l'avant, boîte automatique à huit rapports, transmission intégrale, volant à gauche. Catégorie SUV.

Faux logo à la panthère ; aucun logo sur le volant, les instruments ni le moteur.

## État

Jouable sur Web et Godot de Low à PC. Capot, hayon, portes, ailes et pare-chocs s'arrachent. Habitacle fermé, moteur et intérieur modelés le 30 décembre 2026, sur la méthode de [La Gouaille](g1.md).

| Qualité | Triangles (avant) | Objets | Matières | DFV gzip (octets) | GLB (octets) | WHEELCLASH |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 46 061 (40 152) | 54 (64) | 24 (26) | 437 610 (345 591) | 2 155 360 (1 693 360) | 0 |
| xHigh | 108 329 (84 424) | 55 (64) | 24 (26) | 921 613 (658 908) | 4 209 720 (3 182 308) | 0 |

Standard et xHigh sans tolérance ni réserve au-delà de 150 000.

Vue cockpit : `hab_cy.glb`, 13 006 triangles, 288 Ko sur le Web ; chargée seulement pour le véhicule du joueur.

## Références

- **Cotes et carrosserie** : voir les entrées `cy` de [log.md](../log.md).
- **Moteur** : V8 à 90° de la famille EA825, 3 996 cm³, 86 × 86 mm, deux turbos dans le V, injection directe, refroidisseurs d'air de suralimentation air-eau, 640 ch et 850 Nm ([communiqué Porsche Turbo GT](https://newsroom.porsche.com/en/2021/products/porsche-cayenne-turbo-gt-24947.html), [Wikipedia](https://en.wikipedia.org/wiki/Porsche_Cayenne), [ngmapp EA825](https://ngmapp.com/pages/tuning-guides/ea-825), [turbochargersdirect](https://turbochargersdirect.com/turbo-blog/every-porsche-turbocharger-in-one-place/)).
- **Intérieur** : photos presse du même communiqué (hors dépôt).
- **Estimés** : place des radiateurs, boîtes à air, vase d'expansion, batterie 12 V, dessous de la planche, coffre.
- **Données de jeu** : `cyl` 8, `drive` intégrale, 640 ch, 850 Nm, huit rapports ; aucune contradiction, rien n'est changé.

## Modèle

`tools/blender/blend_cars.py`, bloc `CY` :

- `CyPeau`, `cy_coque`, `cy_cadres`, `cy_trous`, `cy_arche`, `cy_baie`, `cy_capot`, `cy_volet`, constantes `CY_*` : coque étanche, ouvrants découpés sur leurs joints. Clés `tient`, `capot`, `hcr`, `hcb`, `gate`, `lat`, `tab`, `fixe`.
- `cy_ceinture` : bandeau vitré latéral percé sous les glaces et doublé.
- `cy_moteur` : bloc, culasses, turbos et tuyaux, admission, refroidisseurs, courroies et accessoires, boîte, radiateurs et ventilateur, batterie de secours, bocaux, durites, faisceaux, cache.
- `cy_habitacle` : ciel, planche à combiné cinq cadrans et écran, volant sport, console et sélecteur à bascule, sièges baquets et banquette deux places, garnitures de porte, pédales, rétroviseur, tapis, pilote.
- Vue cockpit : fiche `cy` de `tools/blender/habitacle_ck.py`, clé `hab` dans les deux jeux.

## Attendus par domaine

| Domaine | Tenu | Preuve |
|---|---|---|
| Étanchéité | en cours | [section](#étanchéité) |
| Moteur | oui | bloc à 100 % après tous les chocs (`enfoncement_web.js`, `enfoncement.tscn`), rien au-dessus du capot fermé |
| Intérieur | oui | `pilote`, `mains`, `miroirs`, `cockpit_fit`, `cockpit_match` réussis dans les deux jeux |
| Dégâts | oui | `VIDE` 0 morceau |

## Étanchéité

Trois tirages en cours sur cette version ; tableau à remplir.

## Coût

Pas encore mesuré.

## Limites

- `enfoncement_web.js` en xHigh : la cible du flanc (8 cm au choc moyen) est dépassée ; la version de départ donne les mêmes valeurs (4 / 8 / 10 / 19 cm).
- Surfaces de matières différentes à moins de 0,4 mm : 1 129 cm² en Standard (975 au départ), 1 599 cm² en xHigh (1 438) ; surtout sous le bouclier avant (préexistant) et au croisement du becquet de toit avec le pavillon.
- Non vérifié : puce graphique, Mac et téléphone réels ; export Web de Godot.
