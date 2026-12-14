# Prompts Blender pour les décors

Prompts à donner à Claude (ou Codex) pour améliorer les décors du jeu avec les scripts de ce dossier.
Coller le **bloc commun**, puis le ou les modules voulus.

Structure tirée des patterns de Prompting Master Brain (rôle et objectif, pourquoi, étapes, aller au-delà du minimum, vérification).
Réglages Cycles tirés du manuel officiel de Blender, section Cycles : https://docs.blender.org/manual/en/latest/render/cycles/index.html (consulté le 14/12/2026).

Le jeu n'a pas d'arène « Casse » : le module Casse décrit un nouveau décor. « City » correspond aux alentours en ville du Skatepark et du Dôme.

## Bloc commun (toujours en premier)

```
# Rôle et objectif
Tu es artiste technique Blender et Godot sur le dépôt Destruction-Fury (destruction derby arcade, Godot 4.7, rendu Mobile).
Objectif : améliorer le réalisme des décors en produisant de meilleures textures et de meilleurs atlas avec les scripts Python de tools/blender/ (Blender 5.3, bpy, Cycles CPU).

# Pourquoi
Les décors sont générés au lancement par scripts/arena/arena_decor.gd et backdrop.gd. Blender ne fabrique que les images qu'ils utilisent (assets/textures/). Le joueur voit ces décors de loin, à pleine vitesse, avec une caméra de poursuite ou aérienne. Il faut donc des formes et des valeurs lisibles, pas des micro-détails.

# Réglages Cycles (manuel Blender officiel, render/cycles)
- Échantillonnage adaptatif : active Noise Threshold pour arrêter le calcul plus tôt dans les zones déjà propres.
- Débruitage : OpenImageDenoise, avec les passes Albedo + Normal en entrée et la qualité High pour les rendus finaux.
- Contre les points blancs (fireflies) : limite les rebonds, garde les couleurs des matériaux à 0,8 maximum, utilise Filter Glossy, et applique Clamp uniquement à la lumière indirecte.
- Path guiding (CPU seulement) quand la lumière est difficile à atteindre.
- Cuisson (baking) : prévois une marge autour des îlots UV pour éviter les coutures au filtrage et au mip-mapping.
- Alpha : active Film > Transparent (et Transparent Glass s'il y a du verre).

# Contraintes
- Lis d'abord tools/blender/README.md et le script concerné, et garde ses variables (RES, SPP, RX, OUT).
- Textures tuilables, avec passes albédo et normale, et sans éclairage cuit dans l'albédo.
- Garde les noms et les formats de fichiers attendus par le jeu, y compris les versions 1K et 2K pour Low/Standard et le Web (pas de 4K dans l'export Web).
- Ne modifie pas la géométrie générée en GDScript, sauf si je le demande.
- Aucun logo ni aucune marque réelle.

# Étapes
1. Décris le rendu actuel et ses défauts, à partir d'un rendu headless (blender -b -P ...).
2. Propose tes changements avant de modifier le code.
3. Modifie le script, lance le rendu, puis le post_*.py correspondant.
4. Regarde les PNG obtenus et corrige jusqu'à ce qu'ils soient bons.
5. Vérifie dans le jeu (capture Godot) aux réglages Low et xHigh.

# Va au-delà du minimum
Ajoute de la variation (salissures, usure, coulures, teintes qui changent d'un élément à l'autre), soigne la cohérence des couleurs entre décors et garde une lecture nette des volumes.

# Vérification
Pour chaque image : avant/après côte à côte, temps de rendu, taille du fichier, et preuve que les bords se raccordent quand on la répète (tuile 2×2).
```

## Module Stade / Stade XL

```
Cible : gradins en béton, sièges, garde-corps, bandeaux publicitaires, poteaux, toit, pneus empilés (blend_decor.py, blend_crowd.py, textures ads/signs/bigsign/jumbo).
Pourquoi : on doit sentir un vrai stade de banlieue usé, pas un décor neuf.
Attendu : béton taché d'eau et de rouille sous les garde-corps, sièges plastique décolorés par le soleil avec quelques couleurs dépareillées, bâches publicitaires légèrement froissées, traces de pneus et de boue au pied des murs.
Cycles : sur les panneaux lumineux (matériaux émissifs), active Multiple Importance Sampling pour réduire le bruit qu'ils produisent.
```

## Module Clairière

```
Cible : forêt au nord, tribune côté sud, sol herbe et terre, bottes de paille (blend_tex.py, blend_decor.py).
Pourquoi : c'est une fête de village en pleine nature, avec de la lumière douce entre les arbres.
Attendu : lisière de forêt aux silhouettes variées (feuillus et sapins), herbe piétinée et terre retournée près de la piste, paille humide plus sombre en bas des bottes, barrières en bois.
Cycles : pour l'herbe et la paille, utilise les réglages Curves (cheveux et poils) pour les brins, et cuis le résultat en albédo et normale.
```

## Module Casse (nouveau décor)

```
Cible : nouvelles textures pour une ambiance de casse auto : piles d'épaves écrasées, conteneurs, grillage, grue, sol huileux.
Pourquoi : l'ambiance doit rester cohérente avec les véhicules du jeu et leurs dégâts (assets/textures/damage/, tools/gen_car_damage.py).
Attendu : atlas d'épaves compressées (peintures variées, rouille, verre brisé), tôle ondulée, flaques d'huile irisées, grillage avec transparence (alpha), sans aucune marque visible.
Cycles : pour le verre brisé, utilise Glass BSDF vu directement et Transparent BSDF pour les ombres. Pour les épaves, cuis en Selected to Active (modèle détaillé vers modèle simple) avec cage et marge.
Avant d'écrire du code GDScript, propose-moi où brancher ce décor dans arena_decor.gd.
```

## Module City (alentours du Skatepark et du Dôme)

```
Cible : façades d'immeubles et de maisons, fenêtres, toits (blend_facade.py → fac_block_*, fac_house_*, roof_*).
Pourquoi : les immeubles occupent tout l'horizon autour de ces arènes ; leur répétition se remarque tout de suite.
Attendu : plusieurs variantes de façades dans l'atlas (balcons, stores, climatiseurs, coulures sous les fenêtres), carte des fenêtres allumées pour la nuit (_e) avec des intensités et des teintes variées (chaudes et froides), toits avec cheminées et antennes.
Cycles : vitres avec l'astuce Glass/Transparent ; pour un intérieur éclairé par une fenêtre, ajoute un portail lumineux (Portal) à la taille de l'ouverture.
```

## Module Mobilier

```
Cible : petits objets de décor : bancs, poubelles, barrières, plots, panneaux, lampadaires, projecteurs.
Pourquoi : à côté de la piste, ce sont eux qui donnent l'échelle.
Attendu : un atlas commun bien rangé, des proportions réelles (en mètres), de l'usure sur les arêtes (peinture écaillée, métal nu), une ombre de contact cohérente avec blob.png.
Cycles : cuis l'occlusion ambiante (AO) et les normales avec une marge suffisante pour que les îlots ne débordent pas les uns sur les autres dans l'atlas.
```

## Module Campagne

```
Cible : village et banlieue, champs, haies, routes de campagne, parkings (textures du sol, façades des maisons, bale_*).
Pourquoi : la campagne fait la transition entre l'arène et le fond de paysage.
Attendu : champs labourés et prairies tuilables avec des tons de saison cohérents, bas-côtés en herbe haute, routes avec rapiéçages et marquages effacés, haies en volume plutôt que plates.
Cycles : garde les couleurs des matériaux à 0,8 maximum pour éviter les albédos brûlés.
```

## Module Fonds de paysage

```
Cible : collines en toile de fond (backdrop.gd, réglages High et xHigh) et horizon.
Pourquoi : le fond doit se fondre dans le ciel grâce à la perspective atmosphérique (la couleur d'horizon de chaque ciel, SKIES dans backdrop.gd).
Attendu : plans successifs de plus en plus clairs et bleutés avec la distance, silhouettes de crêtes naturelles, aucune démarcation visible entre collines et ciel, quelle que soit la météo (clear, cloudy, rain, fog, night).
Cycles : brume en volume (Principled Volume) avec un pas d'échantillonnage (Volume Step) adapté à l'échelle de la scène ; rendu avec Film > Transparent pour garder l'alpha.
```

## Module Animations

```
Cible : animations du décor : public (crowd.png, MultiMesh), drapeaux, sapins qui se balancent, feu et fumée (fx.png), confettis.
Pourquoi : dans le jeu, ces animations sont faites par des shaders et des atlas en planches d'images (flipbook), pas par des armatures. Blender doit donc précalculer des planches d'images qui bouclent.
Attendu : boucles sans saut visible (même première et dernière image), mouvements décalés d'un spectateur ou d'un drapeau à l'autre, fumée et feu avec un vrai volume (rendu volumétrique Cycles) mais un alpha propre.
Cycles : Animated Seed (le bruit change d'une image à l'autre, donc il se voit moins), Persistent Data (rendu des images suivantes plus rapide), Motion Blur seulement si le shader du jeu n'en ajoute pas déjà.
Vérification : montre-moi une boucle complète en GIF.
```

## Module Ciel

```
Cible : blend_sky.py et tools/gen_sky.py (panoramas équirectangulaires, 4096×768 en 2K et plus, 2048×384 sinon).
Pourquoi : le ciel éclaire tout le décor et ses reflets (cubes de reflets tirés des photos). Une erreur se voit donc partout, jusque sur la peinture des voitures.
Attendu : nuages en couches réalistes pour chaque météo, soleil placé exactement dans la direction SUNOFF du jeu, ciel de nuit avec étoiles et léger halo de pollution lumineuse côté ville. Respecte la projection documentée en tête de blend_sky.py.
Cycles : nuages en volume avec un Volume Step fin, path guiding activé pour les volumes, Multiple Importance Sampling sur le monde (World) si le soleil forme un point très lumineux.
Après le rendu, mets à jour les couleurs d'horizon dans SKIES (backdrop.gd) avec celles imprimées par gen_sky.py.
```
