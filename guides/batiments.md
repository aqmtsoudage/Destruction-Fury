# Banque de bâtiments

Trente modèles réutilisables dans toutes les arènes, identiques sur le web et dans Godot : vingt-sept dans l'éditeur de plan et trois tours d'arrière-plan. Rien n'est chargé tant qu'une arène n'en demande pas. Première arène posée : Pacific Fury, 372 bâtiments de dix-neuf modèles (`tools/poses/cote.json`, voir [Arènes](agents/arenes.md)).

| Identifiant | Vignette | Nom | Largeur × hauteur × profondeur (m) | Collision de 0 à 2,5 m (m) | Triangles Low / Standard / High / xHigh | Arènes qui lui vont | Matières |
|---|---|---|---|---|---|---|---|
| `maison1` | ![](../docs/batiments/vignettes/maison1.webp) | Maison basse | 13,1 × 5,1 × 9,9 | 12,00 × 8,50 | 134 / 494 / 2329 / 5412 ; loin 30 | Pacific Fury, Champ de maïs, Une promenade dans les bois | enduit, moellon, tuile canal |
| `maison2` | ![](../docs/batiments/vignettes/maison2.webp) | Maison en L | 13,6 × 5,2 × 12,5 | 12,50 × 11,36 | 137 / 551 / 2257 / 5378 ; loin 45 | Pacific Fury, Champ de maïs, Une promenade dans les bois | enduit, moellon, tuile canal |
| `maison3` | ![](../docs/batiments/vignettes/maison3.webp) | Maison à étage | 11,1 × 8,1 × 9,6 | 10,06 × 7,90 (centre z −0,30) | 134 / 570 / 2058 / 4420 ; loin 28 | Pacific Fury | enduit, moellon, tuile canal |
| `maison4` | ![](../docs/batiments/vignettes/maison4.webp) | Maison et garage | 16,1 × 8,0 × 9,4 | 15,10 × 8,10 | 133 / 591 / 2460 / 5325 ; loin 45 | Pacific Fury | enduit, moellon, tuile canal |
| `maison5` | ![](../docs/batiments/vignettes/maison5.webp) | Maison à pignon | 10,3 × 5,6 × 12,3 | 9,10 × 11,06 | 130 / 574 / 2344 / 5076 ; loin 26 | Pacific Fury, Champ de maïs, Une promenade dans les bois | enduit, moellon, tuile canal |
| `cabane` | ![](../docs/batiments/vignettes/cabane.webp) | Cabane de plage | 3,6 × 5,1 × 6,2 | 3,50 × 5,94 (centre z 0,12) | 110 / 380 / 758 / 1058 ; loin 42 | Pacific Fury | planches |
| `trappeur` | ![](../docs/batiments/vignettes/trappeur.webp) | Cabane enneigée | 7,1 × 5,3 × 7,4 | 7,08 × 7,40 (centre z 0,18) | 114 / 442 / 1526 / 2928 ; loin 34 | Alaska | rondins, moellon, neige |
| `maison6` | ![](../docs/batiments/vignettes/maison6.webp) | Petit immeuble | 18,1 × 10,8 × 12,2 | 17,06 × 10,10 (centre z −0,50) | 160 / 696 / 3420 / 7472 ; loin 30 | Pacific Fury | enduit, moellon, tuile canal |
| `maison7` | ![](../docs/batiments/vignettes/maison7.webp) | Maison à toits plats | 12,8 × 6,1 × 10,7 | 12,60 × 8,60 (centre x 0,10, z −0,80) | 88 / 448 / 676 / 1142 ; loin 20 | Pacific Fury | enduit, moellon, gravier de toit plat |
| `maison8` | ![](../docs/batiments/vignettes/maison8.webp) | Maison à galerie | 13,2 × 6,2 × 10,8 | 12,08 × 10,08 (centre z 0,15) | 140 / 474 / 1804 / 4149 ; loin 38 | Pacific Fury | enduit, brique, tuile canal |
| `villa1` | ![](../docs/batiments/vignettes/villa1.webp) | Maison blanche, plain-pied | 12,3 × 5,6 × 10,5 | 11,00 × 8,00 (centre z −0,65) | 80 / 344 / 1373 / 3300 ; loin 22 | Pacific Fury | enduit, tuile canal |
| `villa2` | ![](../docs/batiments/vignettes/villa2.webp) | Maison blanche à comble | 13,8 × 7,2 × 9,8 | 12,50 × 8,20 | 110 / 528 / 1827 / 4413 ; loin 22 | Pacific Fury | enduit, tuile canal |
| `villa3` | ![](../docs/batiments/vignettes/villa3.webp) | Maison blanche à étage | 17,4 × 8,5 × 10,9 | 16,00 × 9,00 | 124 / 518 / 2466 / 5944 ; loin 24 | Pacific Fury | enduit, tuile canal |
| `villa4` | ![](../docs/batiments/vignettes/villa4.webp) | Longue maison blanche | 35,4 × 10,4 × 12,6 | 34,00 × 11,00 | 196 / 878 / 3200 / 6701 ; loin 22 | Pacific Fury | enduit, tuile canal |
| `residence1` | ![](../docs/batiments/vignettes/residence1.webp) | Résidence, 3 niveaux | 32,2 × 12,8 × 16,3 | 30,08 × 16,26 | 240 / 1096 / 3590 / 6530 ; loin 54 | Pacific Fury | enduit, brique, tuile canal |
| `residence2` | ![](../docs/batiments/vignettes/residence2.webp) | Résidence, 2 niveaux | 28,2 × 9,7 × 15,3 | 26,08 × 15,26 | 192 / 796 / 2667 / 5017 ; loin 46 | Pacific Fury | enduit, brique, tuile canal |
| `front1` | ![](../docs/batiments/vignettes/front1.webp) | Front de mer, 3 étages | 22,2 × 14,8 × 14,6 | 22,00 × 12,06 (centre z 0,55) | 208 / 904 / 2320 / 3724 ; loin 26 | Pacific Fury | béton peint, gravier de toit plat |
| `front2` | ![](../docs/batiments/vignettes/front2.webp) | Front de mer, 4 étages | 30,2 × 17,6 × 15,8 | 30,00 × 14,58 (centre z −0,21) | 250 / 1134 / 2962 / 4086 ; loin 28 | Pacific Fury | béton peint, gravier de toit plat |
| `front3` | ![](../docs/batiments/vignettes/front3.webp) | Front de mer, 3 étages, tuiles | 27,9 × 15,2 × 14,6 | 26,80 × 12,00 (centre z 0,55) | 234 / 1020 / 3773 / 6876 ; loin 32 | Pacific Fury | enduit, moellon, tuile canal |
| `front4` | ![](../docs/batiments/vignettes/front4.webp) | Front de mer, 6 étages | 20,2 × 23,4 × 16,6 | 20,00 × 14,06 (centre z 0,60) | 246 / 1026 / 2890 / 4434 ; loin 32 | Pacific Fury | béton peint, gravier de toit plat |
| `ville1` | ![](../docs/batiments/vignettes/ville1.webp) | Immeuble de pierre | 16,0 × 25,9 × 14,8 | 16,02 × 13,02 | 250 / 1174 / 4044 / 6918 ; loin 30 | City | pierre de taille, zinc |
| `ville2` | ![](../docs/batiments/vignettes/ville2.webp) | Immeuble de ville | 13,2 × 18,4 × 14,5 | 13,22 × 13,02 | 174 / 936 / 2830 / 6030 ; loin 30 | City | enduit, pierre de taille, zinc |
| `ville3` | ![](../docs/batiments/vignettes/ville3.webp) | Immeuble de brique | 16,1 × 17,4 × 13,0 | 15,74 × 12,00 | 242 / 1002 / 4075 / 7994 ; loin 58 | Skatepark | brique, pierre de taille, gravier de toit plat |
| `ville4` | ![](../docs/batiments/vignettes/ville4.webp) | Atelier de brique | 16,3 × 11,8 × 13,2 | 16,20 × 12,20 (centre z −0,25) | 146 / 632 / 2460 / 4220 ; loin 30 | Skatepark, Parking, Casse auto | brique, pierre de taille, gravier de toit plat |
| `tour1` | ![](../docs/batiments/vignettes/tour1.webp) | Tour de pierre, 1930 | 27,0 × 91,3 × 20,4 | 26,40 × 19,80 | 138 / 466 / 926 / 970 ; loin 40 | Skatepark (arrière-plan) | pierre de taille, gravier de toit plat |
| `tour2` | ![](../docs/batiments/vignettes/tour2.webp) | Tour de brique à réservoirs | 24,2 × 64,0 × 20,9 | 23,10 × 19,80 | 160 / 458 / 1746 / 2602 ; loin 40 | Skatepark (arrière-plan) | brique, pierre de taille, gravier de toit plat |
| `tour3` | ![](../docs/batiments/vignettes/tour3.webp) | Tour de bureaux | 20,5 × 107,5 × 20,5 | 19,80 × 19,80 | 120 / 548 / 854 / 1096 ; loin 30 | Skatepark (arrière-plan) | pierre de taille, gravier de toit plat |
| `hangar_bois` | ![](../docs/batiments/vignettes/hangar_bois.webp) | Hangar | 22,0 × 5,9 × 10,5 | cinq poteaux et trois parois : on y entre | 136 / 300 / 828 / 1186 ; loin 22 | Champ de maïs, Clairière | planches, béton peint, tôle ondulée |
| `grange` | ![](../docs/batiments/vignettes/grange.webp) | Grange | 18,9 × 9,1 × 13,5 | 18,30 × 12,50 | 78 / 594 / 1462 / 1826 ; loin 14 | Champ de maïs, Clairière | planches, moellon, tôle ondulée |
| `silo_ferme` | ![](../docs/batiments/vignettes/silo_ferme.webp) | Silo | 10,5 × 24,1 × 10,2 | cercle, rayon 5,12 | 124 / 634 / 2806 / 5000 ; loin 60 | Champ de maïs | tôle ondulée, béton peint |

Style par carte, choisi par le propriétaire : landais et bassin d'Arcachon pour Pacific Fury, haussmannien (Paris, Bordeaux) pour City, vieux New York pour le Skatepark. Les tours se posent loin : leurs fenêtres sont dans l'image, pas en volume.

## Sources

Le modelage est fait par script, sans photo ni modèle repris. Chaque matière part d'un vrai scan [Poly Haven](https://polyhaven.com/license), en CC0. Aucun scan brut n'est dans le dépôt.

| Matière | Côté de l'image | Échelle | Scan |
|---|---|---|---|
| Enduit | 1,80 m |  | [white_stucco_02](https://polyhaven.com/a/white_stucco_02), CC0 |
| Brique | 1,40 m | brique de 22 cm, 23,3 avec le joint ; assise de 7 cm | [red_brick](https://polyhaven.com/a/red_brick), CC0 |
| Moellon (soubassements) | 2,00 m |  | [rustic_stone_wall](https://polyhaven.com/a/rustic_stone_wall), CC0 |
| Pierre de taille | 3,00 m |  | [sandstone_blocks_08](https://polyhaven.com/a/sandstone_blocks_08), CC0 |
| Tuile canal | 5,00 m | 36 cm visibles par tuile, recouvrement compris dans les 40 | [clay_roof_tiles_02](https://polyhaven.com/a/clay_roof_tiles_02), CC0 |
| Gravier de toit plat | 2,00 m |  | [gravel_floor_02](https://polyhaven.com/a/gravel_floor_02), CC0 |
| Béton peint | 2,71 m |  | [concrete_wall_008](https://polyhaven.com/a/concrete_wall_008), CC0 |
| Planches | 2,00 m | planche de 22 cm | [weathered_planks](https://polyhaven.com/a/weathered_planks), CC0 |
| Rondins | 2,86 m | rondin de 26 cm | [wood_plank_wall](https://polyhaven.com/a/wood_plank_wall), CC0 |
| Tôle ondulée | 2,80 m |  | [corrugated_iron_02](https://polyhaven.com/a/corrugated_iron_02), CC0 |
| Zinc | 2,50 m |  | [blue_metal_plate](https://polyhaven.com/a/blue_metal_plate), CC0 |
| Neige | 2,00 m |  | [snow_02](https://polyhaven.com/a/snow_02), CC0 |

Menuiseries, garde-corps, stores et intérieurs : dessinés par `post_batiments.py`. Usure (coulures sous les appuis, peinture écaillée, rouille, béton taché, suie) : recettes de Patina réécrites, voir `docs/licences/patina.txt`.

## Poser un bâtiment

Un appel pose toutes les copies d'un modèle : trois dessins au plus, quel que soit leur nombre. Téléphone : maillage Standard au plus.

Web (`docs/index.html`), places `[x, y, z, cap, échelle, {réglages}]` :

```js
batiments('maison1', [[12, hgt(12, -8), -8, .6, 1], [30, hgt(30, -8), -8, 0, 1, { mur: [.75, .5, .35], volets: [.1, .22, .3], usure: .9 }]], { depot: [.6, .66, .76], dq: .8 }).then(g => scene.add(g));
```

Godot (`scripts/arena/batiments.gd`) :

```gdscript
add_child(Batiments.poser("maison1", [Transform3D(Basis(Vector3.UP, 0.6), Vector3(12, h, -8)), [Transform3D(Basis(), Vector3(30, h2, -8)), {"mur": Vector3(0.75, 0.5, 0.35), "volets": Vector3(0.1, 0.22, 0.3), "usure": 0.9}]], {"depot": Vector3(0.6, 0.66, 0.76), "dq": 0.8}))
```

- Le pivot est au centre, au niveau du sol. Le pied descend de 50 cm : poser au point le plus bas du terrain sous l'emprise, moins de 50 cm sous le plus haut.
- Façade principale vers +z, sauf `front1` à `front4` et l'ouverture de `hangar_bois`, vers −z, comme dans l'ancienne banque.
- **Collision.** La pose ne fait que dessiner : la mission qui place un bâtiment applique les formes de `batiments.json`. `collision` : rectangles `[x, z, demi-largeur, demi-profondeur, cap]`, à multiplier par l'échelle. `boite: false` (silo) : cercle de rayon `r`.
- **Nuit.** Une fenêtre sur quatre s'allume ; la graine vient de la place, la même dans les deux jeux. Dans Godot, l'arène donne `Batiments.nuit` ; le web suit `NIGHT`.
- **Niveaux.** Low à xHigh changent le maillage et la taille des images (512, 1K, 2K, 2K). Au loin, une boîte texturée à la même silhouette, mêmes fenêtres et mêmes teintes ; passage tramé sur quelques mètres.

- **Ville entière.** `loin: true` : la version de loin seule, pour les copies que la caméra n'approche jamais ; un dessin par modèle, aucune texture de près. `ombre: false` : pas de dessin d'ombre, quand l'ombre est peinte au sol ou hors de portée. `sobre: true` : images 1K au plus en High et xHigh, pour un bâtiment qu'on n'approche pas à moins de 20 m (Pacific Fury : 21 Mo de moins à télécharger sur ordinateur). Mêmes options dans les deux jeux. Un appel avec et un appel sans `loin` par modèle : `_batiments` de `cote_decor.gd`, bloc `CT.BA` du jeu web. Le fichier `.glb` est téléchargé entier même pour `loin`.
- **Terrain en pente.** Plus de 50 cm de dénivelé sous l'emprise : poser en haut, sur un soubassement du décor (`tools/cote_village.py`), jamais enterrer.

## Varier les copies

Tout se règle à la pose, sans image de plus, pour une copie ou pour toutes. Couleurs linéaires.

| Clé | Effet | Valeurs |
|---|---|---|
| `mur` | teinte du mur, multipliée par la matière | couleur claire ; au-delà de 1 pour éclaircir la pierre |
| `volets` | volets, portes et bois peints | couleur |
| `usure` | coulures, écailles, pied sali, mousse | 0 (neuf) à 1 (abandonné) |
| `dq`, `pied` | dépôt sur le toit et les appuis, au pied des murs | 0 à 1 |
| `depot` | couleur du dépôt, commune à toutes les copies | couleur |
| `allume` | part des fenêtres éclairées la nuit | 0 à 1 ; 0,25 par défaut |
| `graine` | tirage de la copie | 0 à 1 ; sinon tirée de sa place |

| Ambiance | `mur` | `volets` | `usure` | Dépôt |
|---|---|---|---|---|
| Station balnéaire soignée | `[.72, .68, .6]` | `[.1, .22, .3]` ou `[.3, .05, .04]` | .25 à .45 | `depot [.55, .45, .3]`, `pied .35` (sable) |
| Cabanes battues par le sel | par défaut | bleu, vert ou ocre passé | .6 à .9 | `depot [.55, .45, .3]`, `dq .1`, `pied .6` |
| Rue haussmannienne | par défaut, à ±5 % | `[.03, .05, .05]` | .3 à .6 | aucun |
| Vieux New York | `[.72, .62, .58]`, `[.55, .4, .34]` | `[.1, .14, .13]` | .5 à .9 | aucun |
| Ferme | par défaut | par défaut | .4 à .8 | `depot [.3, .22, .13]`, `pied .4` (terre) |
| Alaska | par défaut | par défaut | .3 à .5 | `depot [.6, .66, .76]`, `dq .9`, `pied .8` |

Éviter deux copies voisines de même teinte et de même cap. Cinq réglages suffisent à faire passer cinq `maison1` pour cinq maisons (`batiments_web.js`, cadrage `cinq`).

## Refaire ou ajouter un modèle

1. Télécharger les scans du tableau dans un dossier hors du dépôt : `<scan>_d` couleur, `_h` relief, `_n` normales, `_r` rugosité, `_a` ombre des creux.
2. `DF_OUT=<dossier> python tools/blender/blend_batiments.py <identifiants>` (Python avec bpy 5.3) : maillages, ombre des creux. Un modèle est une fonction de `batiments_modeles.py` ; les dimensions attendues sont dans la fiche du modèle.
3. `SCANS=<dossier> DF_OUT=<dossier> python tools/blender/post_batiments.py [matieres] [menu] <identifiants>` : images, `.glb`, `batiments.json`, dans `docs/batiments/` et `assets/batiments/`. Même tirage, même résultat.
4. Vignette : `VIGNETTES=docs/batiments/vignettes LARG=900 node tools/regression/batiments_web.js 2 /dev/null <identifiant>:vignette`.
5. Contrôles ci-dessous, puis une ligne dans le tableau du haut. L'éditeur de plan lit `batiments.json` : rien à y changer.

Briques communes de `batiments_modeles.py` à reprendre : `toit_quatre_pans` (croupes et arêtiers), `toit_plat(clos=True)` (acrotère sans faces confondues), `garde_bois` (balcon), `residence` (immeuble à balcons), `Corps(app=)` (matière des appuis). Au-delà de 20 m de toit, les bouts de tuiles s'allègent d'eux-mêmes.

## Contrôler

| Commande (`tools/regression/`) | Ce qu'elle vérifie |
|---|---|
| `batiments_controle.py [identifiants]` | triangles, poids, dimensions à 5 %, pivot, pied, collision, trous et faces retournées, faces confondues, taille d'une brique, silhouette de loin, 8 Mo pour six bâtiments sur téléphone, fichiers web et Godot identiques |
| `batiments_web.js`, `batiments.gd` | planches : face, trois quarts, à 3 m, dos, toit, loin, rue de douze, cinq réglages, nuit, neige ; `table` : mêmes réglages et mêmes graines dans les deux jeux |
| `batiments_jeu_web.js rue` | rue de douze dans une vraie arène : erreurs, dessins, temps avec et sans |
| `batiments_jeu_web.js arene` | les arènes n'ont ni un dessin ni un triangle de plus qu'avant |
| `editeur_web.js` | éditeur, dont un ancien plan contenant les vingt-sept |

**Piège.** Le jeu web regroupe ses lumières (`uLt`) : un shader lit `ltD(i)` et `ltH(i)`, jamais `hemisphereLights[i]`. Le banc isolé ne le voit pas ; `batiments_jeu_web.js` oui.
