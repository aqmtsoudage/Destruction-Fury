# Banque d'usine, de base militaire, de centrales et de commerces

Trente et un modèles réutilisables dans toutes les arènes, identiques sur le web et dans Godot. C'est la suite de la [banque de bâtiments](batiments.md) : même code de pose, mêmes niveaux, même lumière, même usure. Rien n'est chargé tant qu'une arène n'en demande pas. Aucune arène ne les utilise encore. Poids dans `docs/industrie/` : 31,2 Mo, 35 au plus (limite du propriétaire).

| Identifiant | Vignette | Nom | Largeur × hauteur × profondeur (m) | Collision de 0 à 2,5 m (m) | Triangles Low / Standard / High / xHigh | Arènes qui lui vont | Matières |
|---|---|---|---|---|---|---|---|
| `halle` | ![](../docs/industrie/vignettes/halle.webp) | Halle à sheds | 33,7 × 14,9 × 37,2 | 32,82 × 36,46 | 160 / 898 / 3500 / 7844 ; loin 38 | Parking, Casse auto, Skatepark | bardage peint, béton coffré, tôle ondulée, acier peint |
| `pylone` | ![](../docs/industrie/vignettes/pylone.webp) | Pylône | 7,3 × 34,6 × 8,5 | ses quatre pieds : on passe dessous | 198 / 588 / 3000 / 6156 ; loin 60 | Champ de maïs, Clairière, Parking, Le Réveil du Volcan | acier galvanisé, béton coffré, acier peint |
| `halle_haute` | ![](../docs/industrie/vignettes/halle_haute.webp) | Halle haute | 23,5 × 20,2 × 20,9 | 22,70 × 20,38 | 110 / 692 / 2788 / 4808 ; loin 28 | Parking, Casse auto, Skatepark | bardage peint, béton coffré, tôle ondulée, acier peint |
| `entrepot` | ![](../docs/industrie/vignettes/entrepot.webp) | Entrepôt à quais | 33,6 × 11,7 × 43,5 | 31,38 × 42,80, quais pleins compris | 142 / 880 / 2600 / 5308 ; loin 52 | Parking, Casse auto, Pacific Fury | bardage peint, béton coffré, gravier de toit plat, acier peint |
| `bureaux` | ![](../docs/industrie/vignettes/bureaux.webp) | Bureaux | 11,4 × 8,8 × 26,9 | 10,16 × 26,34 | 164 / 488 / 1712 / 2732 ; loin 34 | Parking, Casse auto, City | brique, béton coffré, gravier de toit plat, acier peint |
| `voute` | ![](../docs/industrie/vignettes/voute.webp) | Halle voûtée | 29,5 × 13,7 × 24,9 | 28,70 × 24,32 | 120 / 704 / 2218 / 4082 ; loin 38 | Parking, Casse auto, Champ de maïs | bardage peint, béton coffré, tôle ondulée, acier peint |
| `cheminee` | ![](../docs/industrie/vignettes/cheminee.webp) | Cheminée, 44 m | 5,1 × 43,8 × 5,0 | cercle, rayon 2,16 | 194 / 734 / 2950 / 6848 ; loin 58 | Parking, Casse auto, Skatepark (arrière-plan) | brique, béton coffré, acier galvanisé, acier peint |
| `cheminee_tole` | ![](../docs/industrie/vignettes/cheminee_tole.webp) | Cheminée de tôle | 9,1 × 22,6 × 13,1 | cercle, rayon 1,63 | 154 / 550 / 1642 / 4586 ; loin 42 | Parking, Casse auto | tôle soudée, béton coffré, acier galvanisé, acier peint |
| `silo` | ![](../docs/industrie/vignettes/silo.webp) | Silo | 6,4 × 23,1 × 6,4 | cercle, rayon 3,25 | 171 / 484 / 2056 / 4326 ; loin 58 | Parking, Casse auto, Champ de maïs | tôle soudée, béton coffré, acier galvanisé, acier peint |
| `cuve` | ![](../docs/industrie/vignettes/cuve.webp) | Cuve | 9,4 × 9,4 × 9,6 | cercle, rayon 4,60 | 128 / 422 / 1862 / 5236 ; loin 40 | Parking, Casse auto, Pacific Fury, Alaska | tôle soudée, béton coffré, acier galvanisé, acier peint |
| `sphere` | ![](../docs/industrie/vignettes/sphere.webp) | Sphère de gaz | 12,7 × 14,6 × 13,8 | cercle, rayon 6,30 | 158 / 610 / 2570 / 6506 ; loin 58 | Parking, Casse auto, Pacific Fury | tôle soudée, béton coffré, acier galvanisé, acier peint |
| `refroidissement` | ![](../docs/industrie/vignettes/refroidissement.webp) | Tour de refroidissement | 27,9 × 34,8 × 27,9 | cercle, rayon 13,95 | 199 / 790 / 2734 / 6222 ; loin 56 | toutes, en arrière-plan | béton coffré, acier galvanisé, acier peint |
| `chateau_eau` | ![](../docs/industrie/vignettes/chateau_eau.webp) | Château d'eau | 16,0 × 36,5 × 16,0 | cercle, rayon 3,20 | 152 / 662 / 2210 / 5145 ; loin 56 | Champ de maïs, Parking, Clairière | béton coffré, acier galvanisé, acier peint |
| `gazometre` | ![](../docs/industrie/vignettes/gazometre.webp) | Gazomètre | 32,0 × 24,1 × 32,0 | cercle, rayon 16,20 | 136 / 774 / 2954 / 6948 ; loin 60 | Parking, Casse auto, Skatepark (arrière-plan) | tôle soudée, béton coffré, acier galvanisé, acier peint |
| `portique` | ![](../docs/industrie/vignettes/portique.webp) | Portique | 23,2 × 12,4 × 24,0 | ses quatre pieds : on passe entre eux | 200 / 630 / 1750 / 5266 ; loin 50 | Casse auto, Parking, Pacific Fury | acier peint, béton coffré, acier galvanisé |
| `conteneur` | ![](../docs/industrie/vignettes/conteneur.webp) | Conteneur | 6,1 × 2,6 × 2,5 | 6,08 × 2,44 | 12 / 132 / 788 / 1794 ; loin 12 | Casse auto, Parking, Pacific Fury, Alaska, Skatepark | acier peint, bardage peint, planches |
| `remorque` | ![](../docs/industrie/vignettes/remorque.webp) | Semi-remorque | 13,3 × 4,0 × 2,6 | 13,14 × 2,56 | 136 / 460 / 1578 / 3700 ; loin 32 | Casse auto, Parking, Pacific Fury | acier peint, béton coffré, acier galvanisé |
| `hangar` | ![](../docs/industrie/vignettes/hangar.webp) | Hangar cintré | 38,3 × 7,0 × 18,0 | 29,70 × 17,86 | 82 / 370 / 1500 / 2594 ; loin 46 | Pacific Fury, Alaska, Clairière | bardage peint, béton coffré, acier galvanisé, acier peint |
| `mirador_mil` | ![](../docs/industrie/vignettes/mirador_mil.webp) | Mirador militaire | 4,4 × 11,1 × 4,2 | ses quatre pieds | 188 / 400 / 1282 / 2002 ; loin 52 | Pacific Fury, Alaska, Une promenade dans les bois | acier peint, béton coffré, tôle ondulée |
| `camion_mil` | ![](../docs/industrie/vignettes/camion_mil.webp) | Camion bâché | 2,5 × 3,1 × 7,9 | 2,42 × 7,62 | 148 / 584 / 2403 / 4970 ; loin 58 | Pacific Fury, Alaska, Une promenade dans les bois | acier peint, toile de bâche, planches |
| `reacteur` | ![](../docs/industrie/vignettes/reacteur.webp) | Réacteur nucléaire | 28,5 × 31,6 × 29,0 | 24,10 × 10,70 + 8,70 × 15,50 + 20,40 × 14,40 + 14,40 × 20,40 | 167 / 854 / 3219 / 6400 ; loin 60 | toutes, en arrière-plan | béton coffré, gravier de toit plat, acier peint |
| `machines` | ![](../docs/industrie/vignettes/machines.webp) | Salle des machines | 33,5 × 17,7 × 21,9 | 31,10 × 17,10 + 24,20 × 4,30 + 1,60 × 3,00 | 146 / 868 / 3390 / 7214 ; loin 34 | Parking, Casse auto | bardage peint, béton coffré, acier galvanisé, acier peint |
| `chaufferie` | ![](../docs/industrie/vignettes/chaufferie.webp) | Centrale à charbon | 28,9 × 39,1 × 20,9 | 17,10 × 18,10 + 8,10 × 10,90 + 9,70 × 7,10 | 158 / 742 / 3420 / 5366 ; loin 52 | Parking, Casse auto, Skatepark (arrière-plan) | bardage peint, béton coffré, acier galvanisé, acier peint |
| `cheminee_beton` | ![](../docs/industrie/vignettes/cheminee_beton.webp) | Cheminée de béton, 60 m | 6,9 × 59,8 × 7,2 | cercle, rayon 3,15 | 186 / 670 / 2965 / 6536 ; loin 48 | toutes, en arrière-plan | béton coffré, acier galvanisé, acier peint |
| `convoyeur` | ![](../docs/industrie/vignettes/convoyeur.webp) | Parc à charbon | 30,8 × 19,4 × 20,1 | 16,80 × 10,80 + 5,10 × 5,50 + 3,00 × 3,40 + 1,00 × 4,00 + 1,00 × 5,20 | 155 / 300 / 1472 / 3144 ; loin 42 | Parking, Casse auto, Champ de maïs | bardage peint, gravier de toit plat, béton coffré, acier peint |
| `station` | ![](../docs/industrie/vignettes/station.webp) | Station essence | 18,4 × 6,9 × 21,1 | boutique, deux îlots et totem : on passe sous l'auvent | 166 / 634 / 1722 / 2646 ; loin 60 | City, Parking, Clairière, Champ de maïs | acier peint, béton coffré, gravier de toit plat |
| `restaurant` | ![](../docs/industrie/vignettes/restaurant.webp) | Restaurant rapide | 14,8 × 9,5 × 16,9 | 12,10 × 16,10 + 0,70 × 2,30 | 138 / 712 / 1666 / 3154 ; loin 52 | City, Parking, Skatepark | brique, béton coffré, gravier de toit plat, acier peint |
| `magasin` | ![](../docs/industrie/vignettes/magasin.webp) | Magasin | 10,8 × 6,0 × 12,8 | 10,30 × 11,10 | 72 / 352 / 992 / 1510 ; loin 18 | City, Parking | brique, béton coffré, gravier de toit plat, acier peint |
| `hypermarche` | ![](../docs/industrie/vignettes/hypermarche.webp) | Grande surface | 33,2 × 9,8 × 33,3 | 32,10 × 27,10 + 11,30 × 3,50 | 160 / 856 / 2388 / 4286 ; loin 28 | Parking, City | bardage peint, béton coffré, gravier de toit plat, acier peint |
| `galerie` | ![](../docs/industrie/vignettes/galerie.webp) | Galerie marchande | 31,2 × 5,8 × 11,7 | 31,10 × 9,10 + les six poteaux de l'arcade | 156 / 748 / 1688 / 2464 ; loin 54 | City, Parking, Skatepark | brique, béton coffré, gravier de toit plat, acier peint |
| `totem` | ![](../docs/industrie/vignettes/totem.webp) | Totem d'enseignes | 6,5 × 12,9 × 1,6 | 4,80 × 1,60 | 100 / 110 / 190 / 398 ; loin 48 | City, Parking | acier peint, béton coffré, acier galvanisé |

Les objets d'Alaska du même onglet de l'éditeur (`exp_baraque`, `exp_hangar`, `exp_antenne`, `exp_cuves`, `exp_meteo`, `exp_traineau`) restent à part, dans `docs/editeur/banque/industrie_alaska`.

## Sources

Le modelage est fait par script, à partir des proportions des anciens objets. Aucune photo, aucun modèle repris, aucune marque, aucun armateur, aucun insigne réel : numéros et pictogrammes sont inventés. Les scans sont en CC0 ([Poly Haven](https://polyhaven.com/license), [ambientCG](https://docs.ambientcg.com/license/)) ; aucun scan brut n'est dans le dépôt.

| Matière | Côté de l'image | Métal nu | Scan |
|---|---|---|---|
| `bardage` : bardage nervuré peint | 2,00 m, nervures de 20 cm | non | [box_profile_metal_sheet](https://polyhaven.com/a/box_profile_metal_sheet) |
| `acier` : acier peint écaillé | 1,00 m | non | [green_metal_rust](https://polyhaven.com/a/green_metal_rust) |
| `tole_soudee` : tôles soudées | 3,00 m, tôles de 1,5 m | non | [green_metal_rust](https://polyhaven.com/a/green_metal_rust), soudures dessinées |
| `galva` : acier galvanisé | 1,50 m | oui | [blue_metal_plate](https://polyhaven.com/a/blue_metal_plate), fleurage dessiné |
| `beton_brut` : béton coffré | 2,10 m | non | [concrete_slab_wall_02](https://polyhaven.com/a/concrete_slab_wall_02) |
| `toile` : toile de bâche | 1,50 m | non | [rough_linen](https://polyhaven.com/a/rough_linen) |
| `rouille` : vraie rouille, sous la peinture et le zinc | 2,20 m | non | [rust_coarse_01](https://polyhaven.com/a/rust_coarse_01) |
| caoutchouc (sas, butoirs, pneus) | dans l'atlas | non | [Rubber004](https://ambientcg.com/view?id=Rubber004) |
| brique, tôle ondulée, gravier | voir [Bâtiments](batiments.md) | tôle : en partie | lues dans `batiments/`, jamais recopiées |

Portes, vitrages, échelles, feux et roues : dessinés par `industrie_modeles.py`. Enseignes (FURY OIL, BOULON BURGER, HYPER CASSE, ÉPICERIE DU CHOC, PNEUS GÉGÉ, LAVERIE, PIZZA FURY, RADIO CRASH, COIFFURE), pompes, menus et vitrines : inventés, dessinés par `industrie_commerce.py` avec la police du jeu (Anton, licence OFL). Usure : recettes de Patina réécrites, voir `docs/licences/patina.txt`.

## Poser un objet

Web (`docs/index.html`), places `[x, y, z, cap, échelle, {réglages}]` :

```js
industrie('conteneur', [[12, hgt(12, -8), -8, .6, 1], [12, hgt(12, -8) + 2.59, -8, .62, 1, { mur: [.05, .12, .21], usure: .8 }]]).then(g => scene.add(g));
```

Godot (`scripts/arena/batiments.gd`) :

```gdscript
add_child(Batiments.industrie("conteneur", [Transform3D(Basis(Vector3.UP, 0.6), Vector3(12, h, -8)), [Transform3D(Basis(Vector3.UP, 0.62), Vector3(12, h + 2.59, -8)), {"mur": Vector3(0.05, 0.12, 0.21), "usure": 0.8}]]))
```

- Pivot au centre, au niveau du sol. Le pied descend de 50 cm, sauf `conteneur`, `remorque` et `camion_mil`, posés sur le sol. Un conteneur s'empile tous les 2,59 m.
- Même orientation que les anciens objets. Grandes portes et quais vers −x ; cabine du camion vers +z ; portes arrière de la remorque vers +x, du côté des essieux (l'ancien modèle les avait du côté des béquilles).
- **Collision.** La pose ne fait que dessiner ; la mission qui place un objet applique les formes de `industrie.json`. `collision` : rectangles `[x, z, demi-largeur, demi-profondeur, cap]`, ou cercle `[x, z, rayon]`, à multiplier par l'échelle.
- **Nuit.** Une vitre sur quatre s'allume, les lampes de quai et de porte aussi ; enseignes, vitrines, prix et plafond de la station aussi ; feux rouges en haut de `cheminee`, `cheminee_tole`, `cheminee_beton`, `reacteur`, `chaufferie`, `refroidissement`, `chateau_eau` et `pylone`. Aucune lumière dynamique.
- **Treillis** (`treillis: true` : `pylone`, `portique`, `gazometre`, `mirador_mil`, et `cheminee_tole` pour ses haubans). Vraies cornières de près. De loin, des panneaux dont l'opacité est la part couverte par les barres : le ciel passe autant à travers, rien ne clignote. `dist` : distance du passage par niveau.
- **Centrale à composer.** Nucléaire : `reacteur`, `machines`, une ou deux `refroidissement`. Charbon : `chaufferie` (carneau vers −z), `cheminee_beton` (carneau vers +z) derrière elle, `convoyeur`. Exemples : `centrale_industrie.json` et `commerces_industrie.json` dans `tools/regression/`.

## Fumée

Un seul dessin par appel, quel que soit le nombre de copies ; 10 à 42 bouffées par copie selon le niveau, 9 ou 13 sur téléphone. Éclairée par les lumières de l'arène, de jour comme de nuit.

| Modèle | Panache | Sans rien demander |
|---|---|---|
| `refroidissement` | vapeur blanche, large | allumé |
| `cheminee_beton` | fumée de charbon, grise | allumé |
| `cheminee` | fumée grise | éteint |
| `cheminee_tole` | vapeur claire | éteint |

- `fumee` : `true` ou `false`, pour toutes les copies ou pour une seule. Pour toutes seulement : `fumee: {c, a, h, r, derive, duree}` (couleur, opacité, montée, rayons en bas et en haut, dérive en part de la montée, durée en secondes).
- `vent` : direction, `[x, z]` sur le web, `Vector2` dans Godot ; `[.94, -.34]` par défaut, comme au Réveil du Volcan.
- Réglages d'origine : `FUMEES` dans `industrie_commerce.py`, recopiés dans `industrie.json` (clé `fumee`). Shaders : `batFum` dans `docs/index.html`, `shaders/batiment_panache.gdshader` ; mêmes formules, à changer ensemble. Image des bouffées : `volcan_puff.webp`, déjà dans le jeu.

## Varier les copies

Mêmes clés que pour les bâtiments. `mur` est la teinte principale, `volets` la secondaire (bandeau, portes, garde-corps, charpente).

| Ambiance | `mur` | `volets` | `usure` | Dépôt |
|---|---|---|---|---|
| Usine en service | par défaut | par défaut | .2 à .45 | aucun |
| Friche rouillée | par défaut | par défaut | .8 à 1, `allume` 0 | `depot [.3, .22, .13]`, `dq .2`, `pied .5` (terre) |
| Port | conteneurs `[.30, .07, .035]`, `[.05, .12, .21]`, `[.34, .20, .04]`, `[.06, .15, .09]`, `[.42, .42, .40]` | un peu plus sombre que `mur` | .3 à .8, différente pour chacun | `depot [.55, .45, .3]`, `pied .3` (sable) |
| Base militaire | `[.16, .17, .09]` (vert), `[.40, .34, .22]` (sable) | même famille, plus sombre | .4 à .7 | poussière : `depot [.5, .36, .2]`, `dq .15`, `pied .6` |
| Alaska | par défaut | par défaut | .3 à .5 | `depot [.6, .66, .76]`, `dq .9`, `pied .8` |

Deux conteneurs voisins : changer `mur`, `usure` et le cap de un ou deux degrés.

## Refaire ou ajouter un modèle

1. Scans du tableau dans un dossier hors du dépôt (noms : voir [Bâtiments](batiments.md)) ; `Rubber004_2K-PNG_Color.png` pour le caoutchouc.
2. `DF_OUT=<dossier> python tools/blender/industrie_modeles.py blend <identifiants>` (Python avec bpy 5.3).
3. `SCANS=<dossier> DF_OUT=<dossier> python tools/blender/industrie_modeles.py post [<matière>…] [menu] <identifiants>`. Nouvelle image d'atlas : l'ajouter à `NOUVELLES` (`industrie_commerce.py`), rangée sous les anciennes, puis refaire `menu` et les modèles de ce fichier. Toucher à `CASES` oblige à refaire tous les modèles : leurs adresses changent. L'atlas est plein à 24 pixels près : réduire une case avant d'en ajouter une.
4. Vignette : `VIGNETTES=docs/industrie/vignettes LARG=900 node tools/regression/batiments_web.js 2 /dev/null <identifiant>:vignette`.
5. Contrôles, puis une ligne dans le tableau du haut. L'éditeur lit `industrie.json` : rien à y changer.

Usine et base militaire : `industrie_modeles.py`, lignes `OBJETS` (groupe, collision, treillis) et `REGLAGES` (quatre matières, teintes, usure). Centrales et commerces : `industrie_commerce.py`, ligne `NEUFS` (les deux à la fois) ; `DECALE` recentre le pivot. `num=SEC` donne la teinte secondaire à une pièce du gros œuvre ; `num=PRI` la teinte principale à une menuiserie. Un tour de plus de 60 m se coupe en deux (`revol` le fait) : l'adresse de la matière tient dans 32 m.

## Contrôler

Mêmes outils que les bâtiments (`tools/regression/`), avec le mot `industrie` ou un identifiant :

| Commande | Ce qu'elle vérifie |
|---|---|
| `batiments_controle.py industrie` | budgets, 600 Ko par modèle, dimensions à 5 %, pivot, pied, collision, trous, faces retournées ou confondues, échelle des matières, silhouette de loin, 8 Mo pour six objets sur téléphone, 35 Mo pour la banque, fichiers web et Godot identiques |
| `batiments_web.js`, `batiments.gd` | planches ; `cour`, `centrale`, `commerces` : les objets de `<nom>_industrie.json` ; `table` : mêmes places, teintes et tirages dans les deux jeux |
| `POSES=cour batiments_jeu_web.js usine` (ou `centrale`, `commerces`) | la scène dans une vraie arène : erreurs, dessins, temps avec et sans |
| `batiments_jeu_web.js arene` | les arènes n'ont ni un dessin ni un triangle de plus |
| `editeur_web.js` | éditeur, dont un ancien plan contenant les trente et un objets et les six d'Alaska |
