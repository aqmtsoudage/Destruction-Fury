# Neige : données gardées pour plus tard

Demande du propriétaire, 29 décembre 2026 : tout garder pour refaire la neige plus tard. **Rien de ce dossier n'est dans le jeu.** Hors des exports Godot (`.gdignore`, `reference/*`) et de la page publiée (`docs/` seul).

Source : [wobble-fx](https://github.com/dxu/wobble-fx), labos « Snow », « Powder snow » et surface « Ice » de « Stylized water », révision `a4334b9d8ab994237249780e1902175a06a40037`, licence MIT (dxu, 2026). Deux emprunts de ce dépôt ont leur propre notice, MIT aussi : `PCG3D-LICENSE.txt` et `HASH-LICENSE.txt`. Code repris dans le jeu : joindre ces notices (modèle : `docs/licences/wobble-fx.txt`).

## Contenu

| Fichier | Ce qu'il contient |
|---|---|
| `source/snow/light.mjs` | lumière dans la neige : ombre bleue, lumière traversante, rebonds colorés des creux |
| `source/snow/{field,ground,drifts}.mjs` | surface : grain, congères, corniches taillées par le vent |
| `source/snow/{crystals,sparkle,stars,chances}.mjs` | cristaux (plaquettes, étoiles, aiguilles, grains) et éclats |
| `source/snow/tracks.mjs` | traces : creux, bourrelet, lueur au fond |
| `source/snow/{airborne,stream,flakes,reading}.mjs` | neige soufflée au ras du sol, flocons ; `reading` : lecture des cartes de hauteur et de lumière |
| `source/powder/*.mjs` | poudreuse projetée : nuage, volutes, grains |
| `source/glace/*.mjs` | glace du lac : plaques, fissures, bulles en profondeur, et les modules dont le labo « Stylized water » a besoin |
| `source/world/*.mjs` | ciel, lumières, montagnes, sapins sous la neige |
| `source/{main,lab,picture,quality,noise,random,lens,sight,switches,pass…}.mjs`, `index.html.txt` | assemblage du labo, bruits, passes et réglages. Il manque seulement three.js et la feuille de style |
| `cristaux.jpg`, `gen_neige.py` | notre image de cristaux (512, calculée) et son générateur |
| `alaska-web.patch` | notre essai complet sur l'Alaska, jeu web |

## Formules utiles

- Lumière filtrée par la neige : teinte `(.60, .78, 1.38)` à l'ombre, plus forte face au soleil : `× (.90 + 1.25·max(0, −vue·soleil)⁴)`.
- Rebonds : la neige garde `k = (.68, .80, .91)` ; creux d'ouverture `a` : `a / (1 − k·(1 − a))`. Couleur propre `(.91, .94, .97)`.
- Épaisseur mince `e` (m) : `.0056 / (e + .0028) · exp(−e·(9, 4, 0)) · smoothstep(0, .010, e)`, rouge éteint en premier.
- Voile rasant : `min(1, .11 / (max(0, vue.y) + .06)) · .36`.
- Éclats : cinq facettes par cristal, la meilleure est gardée, seuil `smoothstep(.990, 1)`, facteur de distance `clamp(3.2/d, .25, 1)` ; chance `c` : `.030 + .10c + .9c⁶ + 5c¹⁸` ; 28 % en prisme.
- Le grain grandit avec la distance, sans dépasser 2,6 fois : `clamp(√réduction, 1, 2.6)`.
- Corniche : descente lente `smoothstep(0, .68, f)`, remontée courte `smoothstep(.62, 1, f)`, hauteur = remontée − descente. Bourrelet de trace, à `d` du bord : `d·exp(1 − d)`.
- Cristaux du labo (nombre, taille en fraction d'un carreau de 0,30 m, soit 1,1 mm pour .0036) : plaquettes 2600 de .0036 à .0100 ; étoiles 1900 de .0055 à .0130 ; aiguilles 2400 de .0040 à .0100 ; grains 5200 de .0016 à .0042.

## Reprendre l'essai

`git apply reference/neige-wobble-fx/alaska-web.patch`, puis copier `cristaux.jpg` dans `docs/tex/`. Le correctif s'applique sur la version du jeu livrée avec l'eau réaliste ; si `docs/index.html` a changé depuis : `git apply --3way`.

- **Acquis (captures web xHigh, sans erreur) :** ombre bleue sous les voitures, éclats à plusieurs échelles, corniches, neige soufflée en rubans, bord neige et glace émietté, lac avec plaques, fissures et bulles en profondeur, glacier lointain sans moiré.
- **Reste à faire :** relief de la neige encore plat, traces trop discrètes, version Godot, temps d'image, contrôle Standard et High. Low et téléphones exclus de l'essai.
- La photo de glace (`docs/maps/alaska_glace.webp`) est déjà dans le jeu.
