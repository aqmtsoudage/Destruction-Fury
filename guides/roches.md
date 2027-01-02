# Banque de roches

Douze modèles réutilisables dans toutes les arènes, identiques sur le web et dans Godot. Rien n'est chargé tant qu'une arène n'en demande pas. Arène utilisatrice : Pacific Fury (88 roches, `tools/poses/cote.json`).

| N° | Vignette | Nom | Famille | Largeur × hauteur × profondeur (m) | Collision : rayon / hauteur (m) | Triangles Low / Standard / High / xHigh | Source et licence |
|---|---|---|---|---|---|---|---|
| 1 | ![](roches/01.webp) | Bloc en bancs inclinés | Grès | 6,00 × 4,23 × 5,54 | 3,16 / 4,34 | 300 / 900 / 2500 / 6000 | Sculpture ; relief et couleur : [Cliff Side](https://polyhaven.com/a/cliff_side), [Marble Cliff 03](https://polyhaven.com/a/marble_cliff_03), CC0 |
| 2 | ![](roches/02.webp) | Dalle en gradins | Grès | 7,65 × 1,45 × 5,77 | 3,16 / 1,46 | 300 / 899 / 2500 / 6000 | Sculpture ; relief et couleur : [Cliff Side](https://polyhaven.com/a/cliff_side), [Marble Cliff 03](https://polyhaven.com/a/marble_cliff_03), CC0 |
| 3 | ![](roches/03.webp) | Pilier érodé | Grès | 2,96 × 3,94 × 2,29 | 1,16 / 3,95 | 300 / 900 / 2499 / 6000 | Sculpture ; relief et couleur : [Cliff Side](https://polyhaven.com/a/cliff_side), [Marble Cliff 03](https://polyhaven.com/a/marble_cliff_03), CC0 |
| 4 | ![](roches/04.webp) | Bloc à alvéoles | Grès | 3,91 × 3,33 × 3,13 | 1,92 / 3,34 | 300 / 900 / 2499 / 6000 | Sculpture ; relief et couleur : [Cliff Side](https://polyhaven.com/a/cliff_side), [Marble Cliff 03](https://polyhaven.com/a/marble_cliff_03), CC0 |
| 5 | ![](roches/05.webp) | Bloc éclaté | Roche claire | 4,61 × 2,56 × 4,82 | 2,48 / 2,56 | 300 / 900 / 2499 / 6000 | Scan [Namaqualand Boulder 03](https://polyhaven.com/a/namaqualand_boulder_03), recoupé et réduit ; cassures : [Marble Cliff 05](https://polyhaven.com/a/marble_cliff_05), CC0 |
| 6 | ![](roches/06.webp) | Bloc erratique poli | Roche claire | 4,54 × 2,19 × 3,32 | 2,26 / 2,20 | 300 / 900 / 2500 / 5999 | Sculpture ; relief et couleur : [Marble Cliff 05](https://polyhaven.com/a/marble_cliff_05), CC0 |
| 7 | ![](roches/07.webp) | Lame en feuillets | Roche claire | 2,82 × 4,47 × 3,10 | 1,30 / 4,47 | 300 / 900 / 2499 / 6000 | Sculpture ; relief et couleur : [Marble Cliff 05](https://polyhaven.com/a/marble_cliff_05), CC0 |
| 8 | ![](roches/08.webp) | Amas de trois blocs | Roche claire | 7,33 × 3,11 × 7,34 | 2,62 / 3,12 | 300 / 900 / 2500 / 6000 | Sculpture ; relief et couleur : [Marble Cliff 05](https://polyhaven.com/a/marble_cliff_05), CC0 |
| 9 | ![](roches/09.webp) | Tas d'éboulis | Commune | 7,54 × 1,67 × 7,31 | 2,98 / 1,68 | 300 / 899 / 2500 / 5999 | Sculpture ; relief et couleur : [Rock Boulder Dry](https://polyhaven.com/a/rock_boulder_dry), [Marble Cliff 03](https://polyhaven.com/a/marble_cliff_03), CC0 |
| 10 | ![](roches/10.webp) | Affleurement bas | Commune | 7,73 × 1,09 × 6,31 | 3,78 / 1,12 | 300 / 899 / 2499 / 5999 | Sculpture ; relief et couleur : [Rock Boulder Dry](https://polyhaven.com/a/rock_boulder_dry), [Marble Cliff 03](https://polyhaven.com/a/marble_cliff_03), CC0 |
| 11 | ![](roches/11.webp) | Lot de 5 pierres | Commune | 2,95 × 0,81 × 2,28 | 1,50 / 0,83 | 149 / 450 / 1250 / 2999 | Sculpture ; relief et couleur : [Rock Boulder Dry](https://polyhaven.com/a/rock_boulder_dry), [Marble Cliff 03](https://polyhaven.com/a/marble_cliff_03), CC0 |
| 12 | ![](roches/12.webp) | Lot de 8 galets | Commune | 1,61 × 0,21 × 1,14 | 0,79 / 0,22 | 149 / 449 / 1250 / 2999 | Sculpture ; relief et couleur : [Rock Boulder Dry](https://polyhaven.com/a/rock_boulder_dry), [Marble Cliff 03](https://polyhaven.com/a/marble_cliff_03), CC0 |

Toutes les sources viennent de [Poly Haven](https://polyhaven.com/license), en CC0. Toutes les familles partagent le grain de près, tiré de [Rock Boulder Dry](https://polyhaven.com/a/rock_boulder_dry). Aucun scan brut n'est dans le dépôt.

Le pivot est au centre, au niveau du sol ; la base descend d'un tiers de la hauteur sous le sol. Rayon et hauteur suivent la convention `ROCKS` des plans d'arène ; multiplie-les par l'échelle de pose. Les mêmes valeurs sont dans `roches.json`. Pour les lots 11 et 12, le rayon entoure tout le lot. Le chapeau du pilier (3) déborde de son rayon de collision, au-dessus de 2 m.

## Poser un modèle

Un appel dessine toutes les copies d'un modèle en une fois. Téléphone : maillage Standard au plus.

Web (`docs/index.html`), places `[x, y, z, cap, échelle]` :

```js
roches(5, [[12, hgt(12, -8), -8, .6, 1], [-4, hgt(-4, 9), 9, 2.7, .8]], { depot: [.245, .29, .4], dq: .6, pied: .9 }).then(m => scene.add(m));
```

Godot (`scripts/arena/roches.gd`) :

```gdscript
add_child(Roches.poser(5, [Transform3D(Basis(Vector3.UP, 0.6), Vector3(12, h, -8))], {"depot": Vector3(0.245, 0.29, 0.4), "dq": 0.6, "pied": 0.9}))
```

Cap et échelle (0,7 à 1,3) varient d'une copie à l'autre : tourné de 120 ou de 240 degrés, un modèle paraît être un autre rocher.

## Accorder la roche à la carte

Tout se règle à la pose, sans image de plus. Les couleurs sont linéaires.

| Réglage | Effet |
|---|---|
| `teinte` | multiplie la couleur de la roche (`[1, 1, 1]` : couleur d'origine) |
| `depot` | couleur de ce qui s'est posé dessus : sable, neige ou mousse ; reprends celle du sol de l'arène |
| `dq` | quantité de dépôt sur les replats, de 0 à 1 |
| `pied` | même dépôt au ras du sol, de 0 à 1 : c'est lui qui enfonce le rocher dans le sol |
| `hum` | pied mouillé, plus sombre, de 0 à 1 |

Points de départ, à ajuster à l'œil dans l'arène :

| Ambiance | `teinte` | `depot` | `dq` | `pied` | `hum` |
|---|---|---|---|---|---|
| Plage, grès doré | `[.80, .69, .56]` | `[.40, .30, .18]` | .45 | .75 | .25 |
| Plage, grès gris-beige | `[.62, .84, 1.12]` | `[.40, .30, .18]` | .45 | .75 | .25 |
| Pacific Fury, à contre-jour : Grès `[.84, 1, 1.12]`, Claire `[1.3, 1.1, .8]`, Commune `[1.36, 1.14, .84]` | selon la famille | `[.40, .30, .18]` | .45 | .75 | .25 |
| Neige au crépuscule (Alaska) | `[.70, .68, .72]` | `[.245, .29, .40]` | .62 | .90 | 0 |
| Sous-bois moussu | `[.62, .64, .56]` | `[.07, .10, .022]` | .45 | .70 | .60 |
| Basalte (volcan), familles Claire et Commune | `[.20, .19, .19]` | `[.05, .045, .042]` | .35 | .70 | 0 |

## Refaire ou ajouter un modèle

1. `SCANS=<dossier> DF_OUT=<dossier hors dépôt> python3 tools/blender/blend_roches.py -- <numéros>` : forme, maillages, dépliage, cuisson.
2. `SCANS=… DF_OUT=… python3 tools/blender/post_roches.py <numéros>` : matière, atlas, fichiers des deux jeux. L'atlas réunit toute une famille : garde dans `DF_OUT` les fichiers `matiere_*.npz` des autres modèles, ou refais-les.
3. `python3 -B tools/regression/roches_check.py` : budgets, collision, maillage fermé, normales, coutures, silhouettes, poids.
4. `node tools/regression/roches_web.js 0,1,2,3 <préfixe>` et `tools/regression/roches.gd` : les modèles sur sable, neige et herbe.

La couleur du sommet contient des données, pas une teinte : rouge, occlusion ; vert, dépôt sur les replats ; bleu, humidité et terre au pied. Les normales sont dans le repère du modèle, donc l'éclairage est le même aux quatre niveaux.
