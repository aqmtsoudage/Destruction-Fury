# Banque d'arbres et d'arbustes

Dix modèles et une forêt de pins pour les lointains, posables dans toutes les arènes, identiques sur le web et dans Godot. Rien n'est chargé tant qu'une arène n'en demande pas ; aucune ne s'en sert encore.

| N° | Vignette (formes 0, 1, 2…) | Nom | Hauteur de chaque forme (m) | Largeur (m) | Rayon du tronc à 1 m (m) | Triangles Low / Standard / High / xHigh | Arènes conseillées | Source de l'écorce |
|---|---|---|---|---|---|---|---|---|
| 1 | ![](boisement/01.webp) | Pin maritime des Landes | 16,0 / 15,1 / 14,6 / 11,4 | 13,4 | 0,25 / 0,24 / 0,27 / 0,35 | 60 / 300 / 2498 / 5588 | Pacific Fury, dunes et landes | [Pine Bark](https://polyhaven.com/a/pine_bark), CC0 |
| 2 | ![](boisement/02.webp) | Sapin | 5,0 / 14,6 / 15,0 | 6,4 | 0,21 / 0,20 / 0,26 | 60 / 300 / 1496 / 4742 | Alaska, Clairière, bois | [Chinese Hackberry Bark](https://polyhaven.com/a/chinese_hackberry_bark), CC0 |
| 3 | ![](boisement/03.webp) | Chêne | 12,0 / 11,2 / 11,7 | 12,1 | 0,45 / 0,45 / 0,28 | 60 / 300 / 1498 / 5000 | Clairière, bois, Champ de maïs | [Jolcham Oak Bark 01](https://polyhaven.com/a/jolcham_oak_bark_01), CC0 |
| 4 | ![](boisement/04.webp) | Séquoia | 45,0 / 39,6 / 34,9 | 14,4 | 1,93 / 2,24 / 1,26 | 100 / 500 / 2492 / 6000 | Une promenade dans les bois | [Japanese Cedar Bark](https://polyhaven.com/a/japanese_cedar_bark), CC0 |
| 5 | ![](boisement/05.webp) | Tilleul | 11,8 / 12,0 / 11,2 | 10,2 | 0,24 / 0,32 / 0,15 | 60 / 300 / 1498 / 4940 | City, Parking, parcs | [Tree Bark 03](https://polyhaven.com/a/tree_bark_03), CC0 |
| 6 | ![](boisement/06.webp) | Bouleau | 11,0 / 10,2 / 9,4 | 7,3 | 0,14 / 0,13 / 0,08 | 60 / 300 / 1500 / 3356 | Clairière, bois, Alaska | calculée |
| 7 | ![](boisement/07.webp) | Charme | 9,9 / 9,6 / 10,0 | 7,7 | 0,21 / 0,23 / 0,12 | 60 / 300 / 1500 / 4656 | Clairière, bois, Parking | [Sakura Bark](https://polyhaven.com/a/sakura_bark), CC0 |
| 8 | ![](boisement/08.webp) | Ajonc | 1,1 / 1,1 / 1,4 | 2,3 | aucune collision | 30 / 150 / 596 / 1830 | Pacific Fury, dunes et landes | [Bark Brown 02](https://polyhaven.com/a/bark_brown_02), CC0 |
| 9 | ![](boisement/09.webp) | Noisetier | 2,8 / 3,0 / 2,2 | 3,3 | aucune collision | 30 / 150 / 598 / 3042 | Clairière, bois, Champ de maïs | [Sakura Bark](https://polyhaven.com/a/sakura_bark), CC0 |
| 10 | ![](boisement/10.webp) | Laurier | 1,8 / 1,8 / 1,8 | 2,5 | aucune collision | 30 / 150 / 594 / 3500 | Parking, City | [Sakura Bark](https://polyhaven.com/a/sakura_bark), CC0 |
| 11 | ![](boisement/11.webp) | Forêt de pins (lointain) | 17,8 | 60 × 26, 60 × 26 en courbe, 34 × 26 | aucune collision | 336 / 336 / 336 / 336 | Pacific Fury, derrière la ville | celle du pin |

Le bois, les rameaux et les feuilles sont calculés. Les écorces viennent de [Poly Haven](https://polyhaven.com/license), en CC0, sauf celle du bouleau, calculée. Aucun scan brut n'est dans le dépôt.

- **Formes** : trois par modèle, quatre pour le pin (0 droit, 1 tordu, 2 penché, 3 très penché ; il penche vers +x au cap 0). La forme 2 du laurier est un tronçon de haie de 2 m, le long de x : pose-les tous les 2 m.
- **Hauteur libre** : au moins 3 m sous la couronne, sauf le sapin. Le tilleul a des rejets contre son pied.
- **Téléphone** : maillage Standard au plus, images fines dès High.
- **Au loin** : une carte de quatre triangles tirée du même modèle, à une distance propre à chaque arbre ; les deux se fondent par points.
- **Coût** (rendu logiciel, 60 arbres de la banque contre 60 arbres actuels) : aux places de la lisière de la Clairière, de 55 à 75 m, +2,2 % en High et +1,4 % au téléphone en xHigh. En bosquet serré devant la voiture, de 14 à 110 m, +19 % et +9 % : garde les grands groupes au-delà de 50 m.
- **Ombre** : maillage léger de près, carte de loin à une couche au-delà du passage.
- Les mesures sont dans `boisement.json` : `rv` rayons, `hv` hauteurs, `rc` rayon de la couronne. Multiplie-les par l'échelle de pose.

## Poser un modèle

Une place : `[x, y, z, cap, échelle, forme, teinte]`, la même dans les deux jeux. Échelle de 0,7 à 1,3 ; teinte autour de 1. Varie cap, échelle et forme : dans un bosquet de vingt, aucune copie ne se remarque.

Web (`docs/index.html`) :

```js
const P = [[12, hgt(12, -8), -8, .6, 1, 2, 1], [-4, hgt(-4, 9), 9, 2.7, .85, 0, .95]];
boisement(1, P, { depot: [.40, .30, .18], pied: .8 }).then(g => scene.add(g));
BSYL.troncs(1, P).then(T => PILLARS.push(...T)); // collision des troncs
```

Godot (`scripts/arena/boisement.gd`) :

```gdscript
var p := [[12.0, h, -8.0, 0.6, 1.0, 2, 1.0]]
add_child(Boisement.poser(1, p, {"depot": Vector3(0.40, 0.30, 0.18), "pied": 0.8}))
add_child(Boisement.collision(1, p))
```

- **Arbre** : seul le tronc arrête une voiture. Ajoute aussi les troncs aux obstacles évités par les IA (`OBST` sur le web, `obstacles` dans `Arena`), comme les roches.
- **Arbuste** : aucune collision. Il plie au passage, se redresse à moitié et revient entier au match suivant. Sur le web, c'est automatique ; dans Godot, le passage des voitures l'est aussi, mais l'arène doit appeler `match_neuf()` à chaque match, comme pour `herbes` dans `scripts/main.gd`.

## Forêt de pins des lointains (modèle 11)

Une place pose un semis entier, avec la même écriture : `[x, y, z, cap, échelle, forme, teinte]`. Forme 0 : lisière droite de 60 m (84 pins), le long de x ; 1 : lisière en courbe, 60 degrés ; 2 : bosquet de 40 pins. Un pin sur cinq est jeune et bas.

- **Décor seulement** : ni ombre ni collision, quatre triangles par pin. Garde-la à plus de 100 m des voitures ; plus près, pose le pin 1.
- **Relief** : `sol` donne la hauteur sous chaque pin, `{ sol: hgt }` sur le web, `{"sol": hauteur}` (Callable) dans Godot.
- **Entourer une ville** : deux rangs décalés, un semis tous les 52 m, tournés selon la lisière, formes 0 et 1 mêlées. Un seul rang laisse voir le jour entre les troncs. Pour Pacific Fury, `front_z` de `tools/cote_ville.py` donne la lisière ; `teinte` `[1, .98, .92]`.
- **Coût** : une seule carte à la fois par pin ; semis triés du plus proche au plus lointain. Posée à Pacific Fury (126 semis), +10 % de temps d'image quand elle barre l'horizon (rendu logiciel).
- Elle reprend les cartes du pin : `post_boisement.py` la refait avec lui.

## Accorder à la carte

| Réglage | Effet |
|---|---|
| `teinte` | multiplie la couleur (`[1, 1, 1]` : couleur d'origine) |
| `depot` | couleur linéaire de la neige ou du sable ; reprends celle du sol |
| `dq` | dépôt sur le dessus des rameaux, étage par étage, de 0 à 1 |
| `pied` | même dépôt au ras du sol, de 0 à 1 |
| `mousse` | mousse sur l'écorce, plus forte en bas, de 0 à 1 |

Points de départ, à ajuster à l'œil dans l'arène :

| Ambiance | `teinte` | `depot` | `dq` | `pied` | `mousse` |
|---|---|---|---|---|---|
| Clairière, parcs, City | `[1, 1, 1]` | | 0 | 0 | .2 |
| Dunes (Pacific Fury) | `[1, .98, .92]` | `[.40, .30, .18]` | 0 | .8 | 0 |
| Neige au crépuscule (Alaska) | `[.85, .88, .95]` | `[.245, .29, .40]` | .6 | .9 | 0 |
| Sous-bois humide | `[.85, .9, .85]` | `[.07, .10, .022]` | 0 | .5 | .7 |

## Refaire ou ajouter un modèle

1. `SCANS=<dossier> DF_OUT=<dossier hors dépôt> python3 tools/blender/blend_boisement.py <numéro>` : croissance, rameaux, maillages, vues de loin. Les noms des scans et chaque réglage sont dans `MODELES`.
2. `DF_OUT=… python3 tools/blender/post_boisement.py` : atlas, fichiers des deux jeux, et arrêt si un budget est dépassé (800 Ko par fichier, 1 Mo pour le pin, accord du propriétaire). L'atlas réunit tous les modèles d'une famille : garde leurs sorties dans `DF_OUT`.
3. L'atlas des arbres est plein : un arbre de plus oblige à réduire des cases (`px`, `ecp`, `LOIN`).
4. `loin` règle la clarté de la carte de loin : compare les vues `…_pres` et `…_loin` du banc, soleil dans le dos puis en face.

Dans `assets/boisement/`, les `.glb` s'appellent `.bin` : Godot les lit sans les importer. L'import en ferait une copie par niveau et des versions réduites qui trouent les feuillages.

## Contrôle

    THREE_JS=… node tools/regression/boisement_web.js banc|vues|choc|passe|temps …
    node tools/regression/boisement_web.js cotes /tmp/cotes.json
    godot --headless --path . --script tools/regression/boisement.gd -- controle /tmp/cotes.json

`choc` lance une voiture sur chaque plante, `temps` mesure plusieurs lots en alternance, `controle` compare les deux jeux. Le mode d'emploi complet est en tête des deux fichiers.
