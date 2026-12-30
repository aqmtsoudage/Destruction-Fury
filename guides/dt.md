# Pionnier · dt

SUV compact d'après le Dacia Duster de 3e génération (2024), version TCe 130 4x4 à hybridation légère 48 V, finition Journey, boîte manuelle six rapports, volant à gauche. Aucun logo ni nom de marque réel ; faux logos et lettrages inventés (datcha, « DATCHA » au hayon, « DUSTEUR » sur les ailes et la planche) à la demande du propriétaire.

## État

Jouable sur Web et Godot de Low à xHigh, modes Classique, Fury et Nawak. Coque étanche, moteur et habitacle propres au véhicule, vue cockpit modelée.

| Qualité | Triangles | Objets | Matières | DFV gzip (octets) | GLB (octets) | WHEELCLASH |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 51 988 | 54 | 23 | 541 743 | 2 440 572 | 0 |
| xHigh | 159 272 | 55 | 23 | 1 497 340 | 5 923 956 | 0 |

## Références

- **Carrosserie** : plan coté du constructeur, cotes et photos calées (entrées précédentes de `log.md`).
- **Habitacle** : catalogues officiels [français](https://cdn.group.renault.com/dac/fr/brochures/duster/brochure-duster.pdf.asset.pdf/34c785e803.pdf) et [espagnol](https://cdn.group.renault.com/dac/es/modelos/nuevo-duster/catalogo/catalogo-duster.pdf.asset.pdf/53a8f63338.pdf) : planche, combiné 7 pouces, écran 10 pouces, volant à méplat, console, levier, molette 4x4, sièges, banquette, coffre. Les photos restent hors dépôt.
- **Moteur** : 1,2 l trois cylindres turbo à injection directe (HR12DDV), 1 199 cm³, alterno-démarreur 48 V, boîte manuelle six rapports, transmission intégrale ([L'argus](https://www.largus.fr/actualite-automobile/renault-austral-100-inedit-aussi-sous-le-capot-11045391.html), [Planète Renault](https://www.planeterenault.com/1-gamme/45-moteurs/11989-liste-fiches-techniques-et-codes-moteurs-renault-chez-horse/), [Dacia, hybridation légère](https://www.dacia.co.uk/faqs/powertrains/mild-hybrid-powertrain.html), écorché du catalogue). **Estimés** : cotes des organes, côté du turbo et de l'échappement, type et place de l'échangeur, cheminement des durites et des faisceaux, entraînement de la distribution.
- Les données de jeu (`cyl 3`, `tv`, `drive 'awd'`, six rapports) concordent avec le véhicule réel.

## Modèle

`tools/blender/blend_cars.py`, bloc `DTI-BLOCK-BEGIN` / `DTI-BLOCK-END` (la carrosserie extérieure reste dans `dt_x`) :

- `dt_coque` : tablier, auvent, plancher, tunnel, bas de caisse, joues des quatre passages de roue, montants, cadre de hayon, seuil et fond de coffre. Les joues arrière passent devant le ressort de suspension commun (il monte 3 cm au-dessus de la première surface trouvée : `archTop`, `docs/index.html`). La paroi intérieure des passages de roue de la caisse est reculée à |y| 0,564, sur 35 cm autour de l'axe et au-dessus de 26 cm, pour laisser voir la suspension : le recul du jeu (`archIn`) ne s'applique pas aux coques modelées.
- `dt_demibloc` : goulottes, doublures d'aile, tours d'amortisseur, façade et poutre. `dt_capot_d` : doublure du capot.
- `dt_moteur` : moteur en travers, boîte, renvoi 4x4, transmissions, turbo, échangeur, radiateur et ventilateur, batterie 12 V, freinage, bocaux, durites et faisceaux.
- `dt_habitacle` : `dt_doublure` (habillage et ciel), `dt_volet`, `dt_portes` (sans dos plat derrière la garniture : la tôle enfoncée le traversait), `dt_sieges`, `dt_planche`, `dt_volant`, `dt_console`, `dt_divers`, `dt_malle`, `dt_pilote`.
- `dt_feux`, `dt_caches`, `dt_battants` (noirs de la caisse compris dans un ouvrant : ils partent avec lui, coupés sur le joint par `dt_couper`), `DtSkin.fin` (allègement de la caisse Standard).
- Les contours d'ouvrant (`DT_LAT`, `DT_GATE`) doivent rester convexes : le jeu découpe par demi-plans.
- Vue cockpit : fiche `dt` de `tools/blender/habitacle_ck.py` → `hab_dt.glb` ; clé `hab` dans les deux jeux. Vitesse chiffrée vivante, repères sur les arcs de vitesse et de régime.

Clés de fiche et règles de dégâts : [Dégâts](agents/degats.md#coque-étanche-modelée).

## Budget

Au départ : 49 344 (Standard) et 108 816 (xHigh) triangles, 53 objets, 22 matières.

| Poste | Standard | xHigh |
|---|---:|---:|
| Carrosserie, avec les noirs passés aux ouvrants et leurs dos | 37 115 | 110 116 |
| Habitacle et pilote | 8 159 | 19 928 |
| Coque et doublure de capot | 3 548 | 4 532 |
| Moteur et compartiment | 3 166 | 24 696 |

- **Standard** : 1 988 triangles de la tolérance de 2 000 sont pris. La caisse était déjà à la limite ; la coque, l'habitacle vu par les vitres et le moteur s'y ajoutent, les dos des noirs d'ouvrant ferment les trous vus de l'intérieur autour des vitres, et la tôle gardée sous les noirs du bas de porte évite un jour en Low.
- **xHigh** : 9 272 triangles au-delà des 150 000 visés, pris par le moteur, l'habitacle, la coque et les noirs d'ouvrant avec leurs dos.
- Poste de conduite (`hab_dt.glb.gz`) : 264 564 octets en plus.

## Limites

- En Low, l'habitacle ne se voit ni par les vitres ni par une porte arrachée (code commun : `seeIn` de `docs/index.html`, `sees_in` de `car_damage.gd`).
- Les élargisseurs d'aile avant restent sur la caisse quand l'aile est arrachée (un objet de plus serait nécessaire : limite de 55 atteinte).
- Une vitre du côté opposé, vue de l'intérieur, n'est pas dessinée (code commun).
- Non vérifié : iPhone, carte graphique de PC ou de Mac, images par seconde sur matériel réel, multijoueur.
