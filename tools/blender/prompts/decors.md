# Décors : six modules thématiques

Lire [le bloc commun](commun.md) si la tâche utilise Blender. Choisir uniquement les modules correspondant à la mission. Les règles et les références d'origine sont conservées.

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

## Module Casse auto

```
Cible : arène Casse auto (terre battue, talus, buttes ; les piles d'épaves sont posées par le jeu) : épaves écrasées, conteneurs, grillage, grue, sol huileux.
Pourquoi : l'ambiance doit rester cohérente avec les véhicules du jeu et leurs dégâts (assets/textures/damage/, tools/gen_car_damage.py).
Attendu : atlas d'épaves compressées (peintures variées, rouille, verre brisé), tôle ondulée, flaques d'huile irisées, grillage avec transparence (alpha), sans aucune marque visible.
Cycles : pour le verre brisé, utilise Glass BSDF vu directement et Transparent BSDF pour les ombres. Pour les épaves, cuis en Selected to Active (modèle détaillé vers modèle simple) avec cage et marge.
```

## Module City

```
Cible : arène City (place de centre-ville, pavés, chaussée) et alentours en ville du Skatepark et du Dôme : façades d'immeubles et de maisons, fenêtres, toits (blend_facade.py, tools/gen_city_facade.py → fac_block_*, fac_house_*, roof_*), pavés et asphalte.
Pourquoi : les immeubles occupent tout l'horizon ; leur répétition se remarque tout de suite.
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
