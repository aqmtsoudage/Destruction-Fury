# Zouzouki Jimmi · ji

Petit tout-terrain japonais à deux portes et à châssis séparé, modèle réel Suzuki Jimny JB64 (kei, depuis 2018, vendu au Japon seulement), finition XC. **Volant à gauche dans le jeu**, choix du propriétaire ; le modèle réel n'existe qu'à droite : trois cylindres turbo, boîte manuelle à cinq rapports, transmission intégrale enclenchable. Catégorie 4x4. Aucun nom de marque ni emblème réel : calandre, volant et roue de secours portent un signe inventé.

## État

| Qualité | Triangles hors roues | Objets | Matières | DFV gzip (octets) | GLB (octets) | WHEELCLASH |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 49 987 | 55 | 25 | 529 895 | 2 595 180 | 0 |
| xHigh | 172 132 | 55 | 25 | 1 565 290 | 6 786 132 | 0 |

Avant la coque, le moteur et l'habitacle (28 décembre 2026) : 49 805 et 138 642 triangles, 54 et 55 objets, 24 et 25 matières.

En xHigh, 22 100 triangles au-delà des 150 000 visés. Ils viennent du moteur (15 600), de l'habitacle, du pilote et des garnitures de porte (22 500, contre 9 100 avant) et de la coque avec ses doublures (8 000).

## Références

Photos et vidéos de presse mesurées puis gardées hors dépôt.

- **Moteur** : R06A turbo, 658 cm³, trois cylindres en ligne, douze soupapes, double arbre, échangeur air-air, posé en long à l'avant ; 47 kW (64 ch) à 6 000 tr/min, 96 N·m à 3 500 tr/min. [Car Watch, présentation](https://car.watch.impress.co.jp/docs/news/1130456.html), [Car Watch, détails techniques](https://car.watch.impress.co.jp/docs/news/1131616.html), [Motor Fan](https://motor-fan.jp/article/1263739/), [famille de moteurs R](https://en.wikipedia.org/wiki/Suzuki_R_engine).
- **Habitacle** : [page officielle](https://www.suzuki.co.jp/car/jimny/interior/).
- **Données de jeu** : `cyl`, `ch`, `rp`, `nm`, `rt`, `gears`, `drive` correspondent à ce modèle ; rien n'a été changé.

## Modèle (`tools/blender/blend_cars.py`, avant `# FIN-JI`)

- `ji_fl`, `ji_to`, `ji_fa` : flanc, dessus et bouts de la peau en un point. Tout ce qui touche la tôle s'y accroche, moins une épaisseur.
- `ji_coque` (`static/coque`) : tablier double en `JI_TAB`, auvent, pieds avant, plancher, tunnel, bas de caisse, marche sous la banquette, plancher de coffre, arches arrière, cadres de portes et de hayon.
- `ji_demibloc` : compartiment moteur couleur caisse, arches avant, joues d'aile, traverse et façade.
- `ji_volets` : tôles intérieures des portes, des panneaux de custode et du hayon, percées de leur vitre, plus **l'envers des joints de vitre**. `ji_capot` : doublure du capot.
- `ji_moteur` (objet `moteur`, clé `tab`) : bloc, culasse, couvre-culasse, boîte à air, répartiteur, turbo et catalyseur, échangeur à l'avant droit avec ses conduits, courroie et poulies, alternateur, compresseur de climatisation, radiateur et ventilateur, batterie, boîtier de fusibles, servofrein, bloc ABS, bocaux, durites et faisceaux.
- `ji_interieur` : `ji_garnitures`, `ji_sieges`, `ji_planche`, `ji_volant`, `ji_console`, `ji_divers`, `ji_pilote`. Volant en `JI_VOL`, levier en `JI_LEV`, axe du conducteur `JI_YD` (négatif : à droite).
- `ji_allege` : allègement du Standard, décrit ci-dessous.

## Pièges

- **Joints de vitre.** Un joint à une seule face est un trou vu de l'habitacle : 8 à 13 rayons sur mille passaient là, sur une voiture dont la coque était déjà étanche. L'envers posé à 5 mm sous la peau ferme la bande. À 3,3 mm il tombe dans l'arrondi du perçage et laisse passer le jour ; son bord doit recouvrir la vitre de 17 mm.
- **Pied du rétroviseur.** Enfoncé de plus de 3 mm dans la porte, il se voit de l'intérieur, et le banc le compte comme une fuite. Ses points sont arrêtés dans l'épaisseur de la porte.
- **Aile partie.** Le plancher et le pied de montant ont une seconde face, vers l'extérieur : à une seule, l'habitacle se voyait par le passage de roue.
- **Branches du volant.** Demi-largeur de 20 mm au plus à l'approche de la jante, sinon les doigts les traversent (`mains_web.js`, « branche »).
- **Standard.** Coque, moteur et habitacle ajoutaient 14 000 triangles à un modèle déjà plein. `ji_allege` retire des pièces rapportées les triangles qui ne changent pas leur forme : écart de surface mesuré dans les deux sens et borné par `JI_TOL` (0,7 à 3,4 mm selon la pièce, le moteur au plus haut). La caisse, le verre, la coque et les doublures de portes et de hayon n'y passent pas : elles doivent plier ensemble. La doublure du capot y passe, à 1,5 mm. Le xHigh n'est pas allégé.
- **Roue de secours.** Portée par le hayon : objets `spare` et `sparec` déclarés dans `tient` (groupe `static/roue`, ouvrant `trunk`). En pièce libre, elle restait suspendue dans le vide une fois le hayon arraché.
- **Bord avant du capot.** `hcb` doit tomber sur le joint dessiné (1,0512). À 1,045, la découpe mordait de 5 mm sur la lèvre fixe et laissait des dents noires, capot parti.
- **Garniture du montant et bord du ciel.** Ils recouvrent le cadre de porte (49 mm sous la peau pour 44) ; plus courts, le cadre noir dépassait en vue cockpit.
- **Compte d'objets et de matières** à la limite dans les deux qualités : toute matière nouvelle passe par `fusmat`.

## Vue cockpit

Fiche `ji` de `tools/blender/habitacle_ck.py`, sortie `hab_ji.glb`, clé `hab`. `JI_YD` et `JI_KP` placent le conducteur et le passager : volant et combiné, tablette, boîte à gants, poignées, lève-vitres et rétroviseur en dépendent. Pédales, frein à main, servofrein et bloc hydraulique ont été déplacés à la main. À refaire après toute retouche de la planche, du volant ou des doublures :

```
XQ=1 DF_TEX=docs/tex python3 tools/blender/habitacle_ck.py -- ji
```

## Contrôles du 28 décembre 2026

Voir le journal, entrée du 28 décembre 2026.

## Écarts et limites

- Conduite à gauche : servofrein à gauche et bloc hydraulique à droite, place supposée, faute de modèle réel à gauche. Pas de repose-pied, le passage de roue prend la place. Essuie-glaces inchangés.
- Estimés, faute de cote publiée : distance du bloc à la calandre, hauteur de l'échangeur, tracé des durites, profondeur du coffre. Relevés sur photos.
- Dessous du moteur : boîte de vitesses et boîte de transfert en volumes simples, invisibles en jeu normal.
