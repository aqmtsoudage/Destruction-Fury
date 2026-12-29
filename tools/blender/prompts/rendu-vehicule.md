# Rendu des véhicules

Lire [le bloc commun](commun.md) si la tâche utilise Blender. Choisir uniquement les modules correspondant à la mission. Les règles et les références d'origine sont conservées.

## Module Rendu des véhicules

```
Cible : rendu des véhicules (30 actuellement ; vérifier la liste courante) : rendus d'essai de blend_cars.py (vues VIEWS=q,s,rq), textures de blend_car.py, blend_rim.py, blend_lamps.py (pneus, jantes, phares, usure), silhouettes des cartes, et cohérence avec les shaders du jeu (shaders/car_paint, car_glass, car_metal, car_part).
Pourquoi : la voiture est au premier plan pendant toute la partie ; peinture, vitres et chromes doivent paraître réels sous le ciel du jeu.
Attendu : peinture avec couche de vernis (Principled BSDF, Coat) et légère peau d'orange, vitres teintées avec joints noirs, chromes et jantes qui reflètent le ciel, pneus au flanc mat et à la bande de roulement plus sombre, phares avec réflecteur et cannelures visibles, occlusion ambiante cuite par sommet propre (pas de taches dans les creux).
Cycles : éclairage par le ciel du jeu (tools/gen_sky.py) en Background avec Multiple Importance Sampling, Filter Glossy contre les points blancs sur les chromes, vitres avec l'astuce Glass/Transparent, débruitage OpenImageDenoise avec Albedo + Normal.
Vérification : rendus q, s, rq avant/après, puis capture dans le jeu en Low et en xHigh (modèles XQ).
En jeu : ce rendu se juge aussi en partie, à la distance du joueur, avec tools/regression/realisme_web.js et realisme.gd. Un écart avec Blender se corrige d'abord dans les matériaux et la lumière du jeu (guides/agents/vehicules.md, « Réalisme en partie »), pas en refaisant le modèle.
Finitions de peinture (Vernie, Métallisée, Nacrée, Candy, Satinée, Mate, Caméléon : Shop.FINISHES de Godot, FIN du web) : rendus de référence par tools/regression/paint_finishes_blender.py, parité Blender / Godot / web et pose sur toutes les carrosseries par tools/regression/paint_check.py (paint_check.gd, paint_check_web.js) ; changer une finition des deux côtés et relancer ces contrôles.
```

## Exemple actuel : matières de La Gouaille (`g1`)

Référence de modélisation du jeu ([consigne](vehicule-de-reference.md)) : 24 matières en Standard, 25 en xHigh, une par aspect et non par pièce. Valeurs en linéaire, à reprendre comme point de départ.

| Aspect | Matière | Couleur | Métal | Rugosité |
|---|---|---|---:|---:|
| Plastique grainé (pare-chocs, rétroviseurs, calandre) | `g1_plast` | .028 .029 .031 | 0 | .62 |
| Plastique satiné (planche, boutons) | `g1_noir` | .016 .016 .017 | 0 | .42 |
| Vinyle (garnitures, coque côté habitacle) | `g1_vinyle` | .016 .016 .017 | 0 | .86 |
| Simili des sièges | `g1_simili` | .020 .020 .021 | 0 | .92 |
| Tissu, un fil par matière | `g1_tissu`, `g1_creme` | .300 .012 .010 | 0 | .90 |
| Joint de tôle et caoutchouc | `g1_joint` | .006 .006 .006 | 0 | 1 |
| Acier peint ou terni | `acier` | .32 .315 .30 | .75 | .46 |
| Chrome | `chrome`, commun à tous | | | |
| Cabochons | `g1_rouge`, `g1_orange`, `feu_blanc` | une teinte par fonction | 0 à .1 | .12 à .14 |
| Glace de phare | `g1_optique`, déclarée dans `verres` | .80 .84 .86, opacité .20 | 0 | .05 |
| Moteur | `mo_metal`, `mo_mat` | palette `pal` | .75 / 0 | .42 / .52 |

- **Peinture.** Couleur d'origine `col` et finition `colf`, mêmes valeurs dans `TYPES` et `REAL`. Choisir la teinte en jeu, sous la lumière du Stade : une teinte juste au nuancier paraît terne après la désaturation des livrées.
- **Phare.** Cuvette cannelée opaque derrière une glace transparente ; émission de la glace à `.22`, sinon le phare est blanc sur la fiche du menu.
- **Verre.** Normales d'une seule courbure (`g1_glace`) : une glace qui suit la tôle vers la ceinture reflète en marches noires et blanches.
- **Occlusion.** `aok` 96 rayons, `aolis` `.10` contre les étoiles sombres, `aofix` pour les joints, `aopart` `.45` pour ne pas laisser de bande noire sous une pièce arrachée.
- **Jante.** Profil en relief (`rimp`) et texture cuite de face, pas un disque plat.
