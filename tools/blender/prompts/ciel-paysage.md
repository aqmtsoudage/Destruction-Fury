# Ciel et fonds de paysage

Lire [le bloc commun](commun.md) si la tâche utilise Blender. Choisir uniquement les modules correspondant à la mission. Les règles et les références d'origine sont conservées.

## Module Fonds de paysage

```
Cible : collines en toile de fond (backdrop.gd, réglages High et xHigh) et horizon.
Pourquoi : le fond doit se fondre dans le ciel grâce à la perspective atmosphérique (la couleur d'horizon de chaque ciel, SKIES dans backdrop.gd).
Attendu : plans successifs de plus en plus clairs et bleutés avec la distance, silhouettes de crêtes naturelles, aucune démarcation visible entre collines et ciel, quelle que soit la météo (clear, cloudy, rain, fog, night).
Cycles : brume en volume (Principled Volume) avec un pas d'échantillonnage (Volume Step) adapté à l'échelle de la scène ; rendu avec Film > Transparent pour garder l'alpha.
```

## Module Ciel

```
Cible : blend_sky.py et tools/gen_sky.py (panoramas équirectangulaires, 4096×768 en 2K et plus, 2048×384 sinon).
Pourquoi : le ciel éclaire tout le décor et ses reflets (cubes de reflets tirés des photos). Une erreur se voit donc partout, jusque sur la peinture des voitures.
Attendu : nuages en couches réalistes pour chaque météo, soleil placé exactement dans la direction SUNOFF du jeu, ciel de nuit avec étoiles et léger halo de pollution lumineuse côté ville. Respecte la projection documentée en tête de blend_sky.py.
Cycles : nuages en volume avec un Volume Step fin, path guiding activé pour les volumes, Multiple Importance Sampling sur le monde (World) si le soleil forme un point très lumineux.
Après le rendu, mets à jour les couleurs d'horizon dans SKIES (backdrop.gd) avec celles imprimées par gen_sky.py.
```
