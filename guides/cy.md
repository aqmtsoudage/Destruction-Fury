# Panthère · cy

SUV coupé sportif de 2021 (Porsche Cayenne Turbo GT Coupé) : V8 4,0 l biturbo longitudinal à l'avant, boîte automatique à huit rapports, transmission intégrale, volant à gauche. Catégorie SUV.

Faux logo à la panthère ; aucun logo sur le volant, les instruments ni le moteur.

## État

Jouable sur Web et Godot de Low à PC. Capot, hayon, portes, ailes et pare-chocs s'arrachent. Habitacle fermé, moteur et intérieur modelés le 30 décembre 2026, sur la méthode de [La Gouaille](g1.md).

| Qualité | Triangles (avant) | Objets | Matières | DFV gzip (octets) | GLB (octets) | WHEELCLASH |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 45 962 (40 152) | 54 (64) | 24 (26) | 435 031 (345 591) | 2 152 484 (1 693 360) | 0 |
| xHigh | 108 031 (84 424) | 55 (64) | 24 (26) | 930 802 (658 908) | 4 329 820 (3 182 308) | 0 |

Standard et xHigh sans tolérance ni réserve au-delà de 150 000.

Vue cockpit : `hab_cy.glb`, 15 328 triangles, 347 Ko sur le Web ; chargée seulement pour le véhicule du joueur.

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
- `CY_AR_COUPE`, `CY_AV_COUPE`, `cy_off` : contours de découpe des portes ; `cy_decoller` : surfaces confondues écartées à l'export.
- `cy_moteur` : bloc, culasses, turbos et tuyaux, admission, refroidisseurs, courroies et accessoires, boîte, boîtiers de filtre à air, borne de secours, bocaux, durites, faisceaux, cache marqué « V8 BITURBO ».
- `cy_habitacle` : ciel, planche à combiné cinq cadrans et écran, volant sport, console et sélecteur à bascule, sièges baquets et banquette deux places, garnitures de porte (objet `porte` de `tient` : elles partent avec leur porte), pédales, rétroviseur, tapis, pilote.
- `cy_essuie` : balais couchés au pied du pare-brise et leurs bras (les essuie-glaces communs flottaient à 10 cm du bas de la vitre).
- Vue cockpit : fiche `cy` de `tools/blender/habitacle_ck.py`, clé `hab` dans les deux jeux.

## Attendus par domaine

| Domaine | Tenu | Preuve |
|---|---|---|
| Étanchéité | oui | [tableau](#étanchéité) |
| Moteur | oui | bloc à 100 % après tous les chocs (`enfoncement_web.js`, `enfoncement.tscn`), rien au-dessus du capot fermé |
| Intérieur | oui | `pilote`, `mains`, `miroirs`, `cockpit_fit`, `cockpit_match` réussis dans les deux jeux |
| Dégâts | oui | `VIDE` 0 morceau |

## Étanchéité

`etancheite_web.js`, en millièmes : depuis l'habitacle / depuis dehors / meuble devant la tôle. Le plus mauvais de trois tirages (`graine=4242`, `1111`, `7777`). 0 écart sur les six lancements ; avant, sans coque, 13 états sur 13 en écart.

| État | Standard | xHigh | Maximum admis |
|---|---:|---:|---:|
| Neuve | 0,05 / 0 / 0 | 0,05 / 0 / 0 | 0,05 / 0,05 / 0 |
| Capot parti | 0,03 / 0 / 0 | 0 / 0 / 0 | 0,05 / 0,05 / 0 |
| Hayon parti | 0,03 / 0 / 0 | 0,04 / 0 / 0 | 0,05 / 0,05 / 0 |
| Portes parties | 0,01 / 0 / 0 | 0 / 0 / 0 | 0,05 / 0,05 / 0 |
| Ailes parties | 0,03 / 0 / 0 | 0,03 / 0,01 / 0 | 0,05 / 0,05 / 0 |
| Tout retiré | 0,01 / 0,01 / 0 | 0,04 / 0 / 0 | 0,05 / 0,05 / 0 |
| Choc avant | 0,03 / 0,01 / 0 | 0,01 / 0 / 0 | 0,2 / 0,1 / 0,1 |
| Très gros choc avant | 0,01 / 0,01 / 0 | 0,01 / 0,03 / 0 | 0,2 / 0,1 / 0,1 |
| Choc de coin | 0,01 / 0,03 / 0 | 0,03 / 0,05 / 0 | 0,3 / 0,1 / 0,1 |
| Tonneau | 0,09 / 0 / 0 | 0,01 / 0 / 0 | 0,2 / 0,2 / 0,5 |
| Choc arrière | 0,01 / 0,01 / 0 | 0,04 / 0,03 / 0 | 0,2 / 0,1 / 0,1 |
| Choc de côté | 0,03 / 0 / 0 | 0 / 0 / 0 | 0,5 / 3 / 3 |
| Épave, quatorze chocs | 0,3 / 0,03 / 0 | 0,04 / 0,03 / 0 | 1,5 / 3 / 3,5 |

## Coût

Huit `cy` dans le champ, arène 6, web, 960 × 540, rendu logiciel SwiftShader, Xeon quatre cœurs à 2,10 GHz, avant et après en alternance (`realisme_web.js`, `HUIT=cy`), médiane de trois séries (12 images en xHigh, 40 en Standard).

| Mesure | Avant | Après | Écart |
|---|---:|---:|---:|
| Image xHigh, médiane | 3 139 ms | 3 357 ms | +7 % |
| Image xHigh, moyenne | 3 454 ms | 3 182 ms | −8 % |
| Image Standard, médiane | 1 092 ms | 1 235 ms | +13 % |
| Chargement jusqu'à la partie, xHigh | 45,8 s | 50,6 s | +10 % |
| Chargement jusqu'à la partie, Standard | 7,5 s | 7,8 s | +4 % |
| Triangles dessinés, xHigh | 953 788 | 1 221 868 | +28 % |

- Rendu seul de la scène (`frame.js`, hors dépôt), sans le reste de l'image de jeu : xHigh 1 168 → 1 340 ms (+15 %, cinq paires alternées), Standard 559 → 682 ms (+22 %, trois).
- Habitacle visible par les vitres en Standard (`intv`) : 668 → 682 ms en rendu seul (un seul tirage sans `intv`), 8 dessins et 46 000 triangles de plus pour huit voitures.
- Le seuil de 10 % porte sur l'image xHigh en jeu (+7 %). Le rendu seul xHigh et l'image Standard le dépassent (habitacle visible, coque et moteur) ; aucune face n'a été allégée pour eux.

## Limites

- `enfoncement_web.js` en xHigh : la cible du flanc (8 cm au choc moyen) est dépassée de 2 mm, sur deux sommets de la peinture du flanc gauche à 0,73 m de haut (`g1` : 7,3 cm). La version de départ donne les mêmes valeurs arrondies (4 / 8 / 10 / 19 cm) ; la carrosserie n'a pas été modifiée pour le corriger.
- Surfaces de matières différentes à moins de 0,4 mm, clé `decoller` comprise : 551 cm² en Standard (975 au départ), 340 cm² en xHigh (1 438), tous des croisements rasants ; aucune surface parallèle à moins de 1° (0 cm², contre 28 et 237 au départ).
- Découpe des portes : les contours `lat` sont convexes, le joint peint ne l'est pas ; la tôle s'ouvre à 7 cm au plus du joint peint, à la ceinture, et s'arrête à 0,40 m, au-dessus du seuil.
- La glace latérale arrière est en deux morceaux (porte et custode), séparés sur le montant peint déjà présent.
- Échappement : quatre sorties aux angles, comme à la version validée, alors que le Turbo GT réel en a deux au centre.
- Vue cockpit : des lamelles en escalier se voient sur le montant gauche ; la géométrie y est lisse, l'ombre portée du jeu est la cause probable, non confirmée.
- Non vérifié : puce graphique, Mac et téléphone réels ; export Web de Godot ; tête tournée en vue cockpit ; dessous de caisse ; scintillement en mouvement.
