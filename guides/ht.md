# Puce (« Golfe R33 » en jeu) · ht

Compacte sportive de 2002 à 2004 (Volkswagen Golf IV R32) : trois portes, volant à gauche, V6 3,2 l transversal, boîte six rapports, transmission intégrale. Catégorie Voitures. Aucun logo ni nom de marque sur le moteur, le volant, les instruments ou les sièges.

![Avant et après](vehicules/ht.jpg)

## État

Jouable sur Web et Godot, de Low à PC. Caisse de décembre 2026 conservée ; coque étanche, moteur, habitacle, dessous et vue cockpit ajoutés le 28 décembre 2026.

| | Avant | Après | Plafond |
|---|---:|---:|---:|
| Triangles, Standard | 38 354 | 49 992 | 50 000 |
| Triangles, xHigh | 96 758 | 135 597 | 200 000 (150 000 visés) |
| Objets / matières | 51 / 20 | 55 / 24 | 55 / 25 |
| Habitacle, Standard / xHigh | 1 052 / 1 980 | 7 100 / 15 400 | |
| Moteur, Standard / xHigh | 0 / 0 | 2 700 / 18 000 | |
| Vue cockpit | poste commun | 12 462, propre au modèle | |

Au-delà de Standard, les triangles vont à la tôle (58 000), à l'habitacle (15 000), au moteur (18 000), au dessous et aux feux (11 000), à la coque (8 000). La réserve au-dessus de 150 000 n'est pas entamée.

## Références

- **Moteur** : V6 à 15°, une seule culasse, 24 soupapes, 3 189 cm³ (84 × 95,9 mm), atmosphérique, chaîne, 177 kW et 320 Nm, transversal : [evo](https://www.evo.co.uk/volkswagen/golf-r32/19442/volkswagen-golf-mk4-r32-history-prices-and-specs), [MotorReviewer](https://www.motorreviewer.com/engine.php?engine_id=120), [Wikipédia, VR6](https://en.wikipedia.org/wiki/VR6_engine).
- **Photos** (hors dépôt) : trois R32 de 2004 en version américaine, volant à gauche ([212](https://bringatrailer.com/listing/2004-volkswagen-r32-212/), [220](https://bringatrailer.com/listing/2004-volkswagen-r32-220/), [235](https://bringatrailer.com/listing/2004-volkswagen-r32-235/)) : baie moteur, dessous, planche, combiné, console, sièges, portes, coffre.
- **Cotes** : 4 176 mm de long, 2 517 d'empattement.

**Estimé, faute de photo :** radiateur et ventilateurs, face arrière du moteur, côté de la chaîne, bloc ABS, profondeurs de l'habitacle. **Non vérifié :** sellerie et combiné des voitures européennes. Le compteur en km/h vient d'un cadran vendu en boutique, dont l'origine n'est pas prouvée.

## Modèle

`tools/blender/blend_cars.py`, bloc `HTI-BLOCK-BEGIN` / `HTI-BLOCK-END` :

- `hti_coque`, `hti_demibloc`, `hti_doublure`, `hti_cadres`, `hti_volet`, `hti_malle`, `hti_bas` : coque étanche, cadres et doublures d'ouvrants. `hti_joints` : dos des joints de vitre.
- `hti_capot`, `hti_moteur` : isolant et doublure de capot ; bloc, plénum à six conduits au-dessus de la culasse, six capuchons rouges, cache en U, papillon, boîte à air, courroie d'accessoires à droite, boîte à gauche, radiateur, deux ventilateurs, batterie, servofrein, vase d'expansion, durites, faisceaux.
- `hti_dessous` : carter, boîte, berceaux, catalyseur, arbre, différentiel arrière et coupleur, ligne et silencieux transversal, logés dans un creux du dessous. Il remplace le châssis commun (`UBOWN` web, `OWN_UNDER` Godot), qui traversait le plancher.
- `hti_habitacle` : `hti_sieges` (baquets à appuie-tête intégré), `hti_planche`, `hti_cadran`, `hti_volant`, `hti_console`, `hti_garnitures`, `hti_divers`, `hti_pilote`.
- `hullfix_ht` (fin) : les garnitures d'aile, de bas de vitre et de lunette partent avec leur ouvrant.

Vue cockpit : fiche `ht` de `tools/blender/habitacle_ck.py`, `hab_ht.glb`. Compte-tours, compteur et température vivants.

## Contrôles

Version finale, 28 décembre 2026 :

- Étanchéité (`etancheite_web.js`, 160 000 rayons, tirages 4242, 1111 et 7777) : 13 états, du neuf à l'épave, 78 mesures sur 78 à OK en Standard et xHigh. Pire cas 0,28 ‰, sur l'épave en Standard. Avant : 77 à 86 ‰ sur la voiture neuve.
- Silhouettes avant et après : identiques de face et d'arrière, 99,97 % de profil (silencieux relevé), 99,99 % de dessus.
- Bancs web et Godot : détail dans `log.md`, entrée du 28 décembre 2026.

## Limites

- Compteur : les chiffres d'origine (0 à 100 par 20, puis 140 à 300 par 40) sont répartis régulièrement. Sur la vraie voiture, l'écart se resserre après 100 km/h, mais le jeu tourne l'aiguille linéairement (`car_cockpit.gd`, `_dials` ; `docs/index.html`, `ck.dials`). Pour le vrai dessin, il faudrait accepter plus de deux angles dans `a`.
- L'emblème rond de calandre et de hayon, antérieur à ce chantier, rappelle celui du constructeur. Laissé tel quel : l'extérieur était hors périmètre.
- Choc moyen arrière en xHigh : 21 % pour 20 admis (`enfoncement_web.js q=3`). Même valeur avant ce chantier, et même dépassement sur `g1` : loi commune de déformation.
- `lots_web.js q=3` : jusqu'à 4 points d'image isolés pour 3 admis, sur une arête. Déjà 4 avant ce chantier, sur la voiture neuve.
- Vitres latérales plus claires après un gros choc : même rendu que `g1`, code commun des vitres.
- Un croissant de tôle bleue reste visible au fond du passage de roue avant : tôle non habillée, pas un jour.
- Heure, autoradio et kilométrage fixes. Pas d'essai sur téléphone, Mac ou carte graphique réels.
