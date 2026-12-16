# Prompts Blender pour les décors et les véhicules

Prompts à donner à Claude (ou Codex) pour améliorer les décors et les véhicules du jeu avec les scripts de ce dossier.
Coller le **bloc commun**, puis le ou les modules voulus.

Structure tirée des patterns de Prompting Master Brain (rôle et objectif, pourquoi, étapes, aller au-delà du minimum, vérification).
Réglages Cycles tirés du manuel officiel de Blender, section Cycles : https://docs.blender.org/manual/en/latest/render/cycles/index.html (consulté le 14/12/2026).

Arènes du jeu (tools/gen_arenas.py) : Stade, Clairière, Skatepark, Dôme, Casse auto, Parking, City.

## Bloc commun (toujours en premier)

```
# Rôle et objectif
Tu es artiste technique Blender et Godot sur le dépôt Destruction-Fury (destruction derby arcade, Godot 4.7, rendu Mobile).
Objectif : améliorer le réalisme des décors et des véhicules avec les scripts Python de tools/blender/ (Blender 5.3, bpy, Cycles CPU).

# Pourquoi
Les décors sont générés au lancement par scripts/arena/arena_decor.gd et backdrop.gd. Blender ne fabrique que les images qu'ils utilisent (assets/textures/). Le joueur voit ces décors de loin, à pleine vitesse, avec une caméra de poursuite ou aérienne. Il faut donc des formes et des valeurs lisibles, pas des micro-détails.
Les véhicules sont modélisés par tools/blender/blend_cars.py, puis exportés vers le jeu (Godot et web).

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

## Module Rendu des véhicules

```
Cible : rendu des 18 véhicules : rendus d'essai de blend_cars.py (vues VIEWS=q,s,rq), textures de blend_car.py, blend_rim.py, blend_lamps.py (pneus, jantes, phares, usure), silhouettes des cartes, et cohérence avec les shaders du jeu (shaders/car_paint, car_glass, car_metal, car_part).
Pourquoi : la voiture est au premier plan pendant toute la partie ; peinture, vitres et chromes doivent paraître réels sous le ciel du jeu.
Attendu : peinture avec couche de vernis (Principled BSDF, Coat) et légère peau d'orange, vitres teintées avec joints noirs, chromes et jantes qui reflètent le ciel, pneus au flanc mat et à la bande de roulement plus sombre, phares avec réflecteur et cannelures visibles, occlusion ambiante cuite par sommet propre (pas de taches dans les creux).
Cycles : éclairage par le ciel du jeu (tools/gen_sky.py) en Background avec Multiple Importance Sampling, Filter Glossy contre les points blancs sur les chromes, vitres avec l'astuce Glass/Transparent, débruitage OpenImageDenoise avec Albedo + Normal.
Vérification : rendus q, s, rq avant/après, puis capture dans le jeu en Low et en xHigh (modèles XQ).
```

## Module Modélisation d'un véhicule (copie d'un modèle réel)

Utilisation : coller le bloc commun, puis ce module en remplaçant `<MODÈLE>` par le véhicule voulu (marque, modèle, génération, carrosserie, version), par exemple « Volkswagen Golf IV R32 3 portes (2002-2004) », et `<ID>` par l'identifiant du véhicule dans le jeu.
Exemples de référence :
- Golf IV R32 (commit 34c4683 : SPEC0 `ht`, fonction ht_x de blend_cars.py), refaite d'après photos. Planche de contrôle de son scan : photo de profil en haut, rendu Blender avec la caméra reconstituée au milieu, contours du rendu en vert superposés à la photo en bas. Outils du scan, dans blend_cars.py : vues `cam*` de render() avec les variables CAM_*, side_glass, rpoly, seam_side, seam_top, seam_face, sections supplémentaires `stx`, `noglass`, jantes par type `rim`.
- Volvo 240 break (commit 53c60ae : SPEC0 `wg`, fonctions wg_x et hood_vv de blend_cars.py), bien réalisée : caisse carrée, long capot plat à plateau, calandre droite, gros pare-chocs noirs, hayon presque vertical.
- Toyota Land Cruiser 76 break 5 portes (commit 00c6ac4 : SPEC0 `x4`, fonction x4_x de blend_cars.py), refait d'après photos : référence pour les 4x4 carrés en tôle.
- Jeep Wrangler Rubicon 2 portes JL (commit a79516b : SPEC0 `jp`, fonction jp_x de blend_cars.py), refait d'après photos : référence pour les tout-terrain à ailes détachées, charnières apparentes et roue sur le hayon.
- Lamborghini Urus (commits 622861e et f6041a6 : SPEC0 `rv`, fonction rv_x de blend_cars.py), référence pour l'application des scans, zone par zone. Ce qui a été fait, à reproduire :
  - trois caméras reconstituées : profil (cam1, focale tirée des données EXIF de la photo), face (cam2) et arrière (cam3) au téléobjectif, toutes calées sur les roues à 1 à 3 pixels près ;
  - formes relevées par rétroprojection des photos sur la caisse, puis contrôlées sur des planches photo / rendu / contours verts, avec gros plans de la face avant et de la face arrière ;
  - largeur contrôlée sur les vues de face et d'arrière, pas seulement sur le profil : sur l'Urus, la vue arrière a révélé une caisse trop large de 8 à 14 cm par côté aux épaules et au pavillon (corrigé avec roofw, shl, shp, dsill, hedge) ;
  - chaque zone relevée sur la photo : profil et ligne de ceinture, bas de vitre, montants, custode, lignes d'ouvrants, bas de caisse et jupes, ouïes et fentes, trappe à carburant, poignées (position, longueur, creux), rétroviseurs (largeur extérieure recalée sur les vues face et arrière), pare-chocs avant et arrière en volume (ouvertures, lames, grilles, diffuseur, sorties d'échappement), phares et feux (contour, position, signature lumineuse, clignotant), jantes au dessin du modèle ;
  - outils pour la face arrière et les pièces de bouclier : cframe et cstrip avec fwd, ypatch ;
  - CHECKW=1 : WHEELCLASH doit rester à 0 (aucune pièce dans les roues) ;
  - écarts restants listés honnêtement à la fin (ce qui ne colle pas encore et pourquoi).
- BMW X5 M (F95) (commits fd86c35, 6daec55 et d3f4269 : SPEC0 `x3`, fonction x3_x de blend_cars.py), référence pour le recalage sur un plan coté de dimensions.com, pièce par pièce (point 7) : intersection sur union de 0,990 à 0,992 sur les quatre vues, tracé du plan retrouvé à 5 mm près sur la calandre, les phares et le pare-brise de face (100 %), la jupe latérale (99 %), les feux arrière et le diffuseur (100 %) ; écarts restants listés dans le message de commit.

```
Cible : refaire le véhicule <ID> de tools/blender/blend_cars.py pour qu'il reproduise fidèlement <MODÈLE> : formes, proportions et accessoires.
Pourquoi : les joueurs reconnaissent une voiture à sa silhouette et à ses proportions avant ses détails ; une erreur d'empattement ou de hauteur de vitrage se voit tout de suite.

1. Photos de référence (recherche sur le web autorisée en permanence)
- Cherche sur tout le web, pas seulement sur Wikimedia Commons : photos de presse et site du constructeur, essais de la presse automobile, annonces de véhicules, sites spécialisés, Wikimedia Commons. Recherche web et téléchargement des photos sont autorisés sans me demander.
- Cherche des photos du modèle exact (bonne génération, bonne carrosserie, bonne phase) : profil strict, face, arrière, trois-quarts avant et arrière, gros plans (optiques, feux, calandre, pare-chocs, jupes, jantes).
- Préfère les photos nettes, en grande taille, prises de loin, bien de face ou bien de profil (moins de déformation de perspective) ; garde les données EXIF (focale) quand elles existent.
- Note pour chaque photo l'URL et le site source, et l'auteur et la licence quand ils sont connus. Les photos servent uniquement de référence : ne les commite pas dans le dépôt.

2. Plans cotés (voitures, 4x4 et SUV ; pas les camions), en complément des photos
- Cherche le plan coté du modèle exact (bonne génération, bonne carrosserie, bonne phase), du type de ceux de dimensions.com : un dessin au trait avec cotes, présenté en vignettes sur la page du modèle (vues avant, arrière, profil, dessus). Ouvre chaque vignette et récupère le dessin en pleine taille, en SVG de préférence (toutes les vues sur une même planche, à la même échelle). Si dimensions.com n'a pas le modèle, cherche un plan coté équivalent ailleurs sur le web. Recherche et téléchargement sont autorisés sans me demander.
- Priorité aux plans 2D de dimensions.com (face, arrière, profil, dessus) : ils font foi pour toute la géométrie (silhouettes, proportions, position et contour de chaque pièce). En cas d'écart entre un plan et une photo, le plan l'emporte, sauf erreur manifeste (autre génération, autre phase). Les photos du point 1 ne donnent que ce que le plan ne montre pas (calandre, optiques, jantes, reliefs, teintes) et servent à le recouper. Le plan s'ajoute aux photos, il ne les remplace pas.
- Mets le dessin à l'échelle avant de mesurer : px/m tiré de la longueur hors tout, de l'empattement et du diamètre des roues, puis contrôle que la largeur et la hauteur retombent sur les cotes officielles. Prends le milieu du trait de contour, pas son bord extérieur, et nettoie le dessin (traits de sol, cotations, antenne) avant de mesurer.
- Relève sur le plan le profil (bas de caisse, capot, pied et haut du pare-brise, pavillon, lunette, croupe, passages de roue, vitrages), la face et l'arrière (largeur, épaules, pavillon, rétroviseurs, optiques, pare-chocs) et le dessus (largeur le long de la voiture, capot, ailes, habitacle, rétroviseurs), puis reporte-les dans le SPEC comme au point 4.
- Si le plan n'est pas de la bonne version (autre motorisation, avant ou après restylage), dis-le : les détails propres à la version viennent des photos, et l'écart est signalé dans le compte rendu et le message de commit.
- Note l'URL de la page et celle du dessin. Le plan sert uniquement de référence : ne le commite pas dans le dépôt. Si les photos en grande taille sont inaccessibles (limite de débit, blocage), construis sur le plan et dis-le honnêtement (pas de caméras calibrées sur photos) dans le compte rendu et le message de commit.

3. Cotes réelles
- Relève les cotes officielles : longueur, largeur (sans rétroviseurs), hauteur, empattement, voies avant et arrière, porte-à-faux, garde au sol, dimension des pneus et des jantes.
- Donne la source de chaque cote. En cas de doute entre deux sources, dis-le.

4. Scan des photos (relevé des formes)
- Avec un plan coté (point 2), pars de ses silhouettes pour le profil, la largeur et le dessus, puis recoupe-les et complète-les avec les photos. Recale ensuite chaque pièce sur ses tracés intérieurs (point 7).
- Reconstitue la caméra de la photo de profil plutôt que de supposer une vue orthographique : position, point visé, focale et résolution de la photo, à partir de l'empattement en pixels (distance entre les centres des roues), de la ligne de sol sous les pneus et de la forme des roues (ellipses). Rends avec cette caméra : VIEWS=cam1 et CAM_cam1="cx,cy,cz,tx,ty,tz,focale,largeur,hauteur" (mètres et millimètres, repère de blend_cars.py).
- Ajuste la caméra jusqu'à ce que les deux roues et la ligne de sol tombent exactement sur la photo (1 à 3 pixels) avant de toucher à la carrosserie. Utilise la focale des données EXIF quand elle est connue.
- Reconstitue de la même façon une caméra de face (cam2) et une caméra d'arrière (cam3), de préférence sur des photos au téléobjectif : elles servent à relever et contrôler la largeur, les épaules, le pavillon, les optiques, les feux et les pare-chocs.
- Relève le contour en points (distance depuis le nez, hauteur) : bas de caisse, bouclier, capot, pied et haut du pare-brise, pavillon, lunette, hayon ou malle, ligne de ceinture, montants, passages de roue, lignes de caractère.
- Sur la face et l'arrière : largeur aux épaules, rétrécissement du pavillon, bombé des flancs, position et forme des optiques, de la calandre, des entrées d'air et des feux.
- Relève aussi le contour exact des vitrages (pare-brise, vitres de portes, custodes, lunette) et l'épaisseur des montants, et les lignes d'ouvrants (capot, portes, boucliers, hayon).
- Applique le scan zone par zone, comme sur l'Urus : profil et flancs, jupes latérales et bas de caisse, pare-chocs avant et arrière, phares et feux, coffre ou hayon, vitrages et montants, ouïes, poignées, rétroviseurs, jantes. Face avant et face arrière méritent exactement la même attention.
- Reporte ces points dans le SPEC du véhicule (SPEC0 : V2, DS, DR, DX, stx pour les sections supplémentaires aux extrémités, profils du capot hood_*, extras <ID>_x) : profil (topx, beltx, botx), plan (widx), vitrages au contour exact (noglass + side_glass, cpatch avec xtop pour pare-brise et lunette), lignes d'ouvrants (seam_side, seam_top, seam_face), pare-chocs en volume, jantes du modèle (style rim et texture dédiée). Pour la face arrière et les pièces de bouclier, utilise cframe et cstrip (avec fwd) et ypatch. Garde le style du code existant.

5. Accessoires (liste à vérifier un par un sur les photos)
Optiques (boîtier, projecteurs, feux de jour), clignotants avant et latéraux, calandre et ses lames, entrées d'air et grilles, antibrouillards, boucliers, lèvre et diffuseur, jupes et élargisseurs, plaques, rétroviseurs, poignées, trappe à carburant, essuie-glaces, antenne, becquet, barres de toit, feux arrière et réflecteurs, sorties d'échappement (nombre, forme, position), marchepieds, roue de secours, jantes (diamètre, nombre et forme des branches), disques et étriers, profil des pneus, joints et montants noirs, vitres teintées.
Aucun logo, aucun nom de marque ni monogramme sur le modèle : le jeu garde ses surnoms.

6. Données du jeu
Mets à jour les cotes du véhicule partout où elles servent : dictionnaire GAME de blend_cars.py (wb, cgF, wr, ww), RK, EXH, docs/veh/cars.json et cars_xq.json (web), données Godot dans scripts/data/vehicle_types.gd (L, W, empattement, garde au sol, H, cabH, roues, jante, centre de gravité), docs/index.html (cotes, jante, description, silhouette) et scripts/ui/silhouettes.gd ; masse, moteur et transmission inchangés, sauf demande. Mets aussi à jour la description et la silhouette de la carte. Ne touche pas au facteur d'agrandissement global des véhicules. Ne modifie que les valeurs que les cotes relevées changent (par exemple rayon et largeur de roue, voies) et dis lesquelles dans le message de commit.

7. Recalage sur le plan coté, pièce par pièce (voitures, 4x4 et SUV ; référence : le X5 M)
La silhouette ne suffit pas : phares, calandre, jupes, pare-chocs, sorties d'échappement, vitrages, pare-brise et becquet doivent aussi tomber sur les tracés intérieurs du plan.
- Même grille pour le plan et le rendu : extrais les tracés du SVG (contour et détails) en numérotant chacun, rastérise-les à 400 px/m dans quatre fenêtres fixes (profil, face, arrière, dessus) et rends la scène avec des caméras orthographiques (CAM_cam* à focale négative) sur ces mêmes fenêtres : un pixel du rendu vaut un pixel du plan, soit 2,5 mm.
- Rendu d'identifiants : un second rendu colore chaque classe d'objets (phare, calandre, jupe, joint, vitrage...) d'une couleur unique, avec une légende ; il donne le contour de chaque pièce, à tracer en vert sur le plan (joints et plis fins remplis pour rester visibles).
- Deux critères, dans cet ordre : d'abord la silhouette (intersection sur union d'au moins 0,985 à 0,990 sur chacune des quatre vues), ensuite le recouvrement intérieur pièce par pièce : part du tracé du plan retrouvée à 5 mm près sur le contour de la pièce, et écart signé en mm le long d'un tracé donné. Un faible pourcentage n'est un défaut qu'après vérification (par exemple des traits d'arche qui continuent sous le bas de caisse) : explique chaque écart.
- Reporte les tracés sur la caisse par lancer de rayons : polygones du plan déprojetés sur la surface (fitc) pour les phares, la calandre, les vitrages, les joints et les ouvertures de jantes, pièces posées dessus. Les joints sont des rubans conformes (cseam, cseam_side, cseam_top : largeur constante dans le plan tangent, décalés le long de la normale lissée, coupés aux tirs ratés) ; une projection rasante les déchire.
- Quand deux vues du plan se contredisent, cherche la déformation 3D qui satisfait les deux (crochet hullfix du SPEC : retouche locale de la caisse avant la subdivision). X5 M : pied de pare-brise plat en face mais cintré de 24 cm en dessus, coque creusée aux angles du cowl (cowl_x3).
- Les outils de mesure (rendu d'identifiants, planches, pourcentages par pièce) ne sont pas dans le dépôt : écris-les avec numpy, Pillow ou OpenCV dans ton répertoire de travail.
- Boucle : mesure, corrige, rends de nouveau, refais la planche. Montre les planches à chaque itération et liste les écarts restants.

Va au-delà du minimum : modélise les détails qui font reconnaître le modèle (forme exacte des optiques, galbe des ailes, ligne des vitres, signature des feux), pas seulement le volume général.

Vérification
- Planche de contrôle, comme pour la Golf IV R32 et l'Urus : photo en haut, rendu avec la caméra reconstituée au milieu, contours du rendu (détection des contours avec numpy ou Pillow) tracés en vert sur la photo en bas. Une planche pour le profil, une pour la face, une pour l'arrière, avec gros plans de la face avant et de la face arrière. Montre les planches et liste les écarts zone par zone en pixels (pavillon, montants, vitrages, capot, boucliers, passages de roue, bas de caisse, jupes, optiques, feux, accessoires).
- Pour les voitures, 4x4 et SUV, ajoute les planches sur le plan coté (en plus de celles des photos quand il y en a) : une par vue (profil, face, arrière, dessus), dessin en haut, rendu orthographique à la même échelle au milieu, contours du rendu en vert sur le dessin en bas. Écarts par zone en pixels (avec l'échelle, par exemple 1 px = 2,5 mm à 400 px/m) et recouvrement des silhouettes (intersection sur union) pour chaque vue. Les plans de dimensions.com sont la référence prioritaire pour ces quatre vues. Ajoute le recouvrement intérieur pièce par pièce (point 7) : contours verts de chaque pièce sur le dessin et tableau des pourcentages en pied de planche.
- Recommence relevé, rendu et planche jusqu'à ce que les contours verts suivent la photo partout ; donne l'écart sur la longueur, la hauteur et l'empattement (objectif : moins de 2 %).
- Rendus q, s, rq comparés côte à côte avec les photos de face, de profil et de trois-quarts.
- CHECKW=1 pour contrôler les roues : WHEELCLASH doit être à 0.
- Chaîne complète : EXPORT=1 (puis XQ=1) blender -b -P blend_cars.py -- <ID>, pack_veh.py, tools/dfv_to_glb.py, puis capture dans le jeu.
- Après l'export, compare les groupes du jeu (feux, pièces détachables, statique) avec ceux de la version précédente du véhicule : un objet renommé part dans `static`, ses feux ne s'allument plus et sa grille ou son diffuseur restent en place quand le pare-chocs s'arrache. export() reconnaît lamp, hl, tl et rlamp pour les feux, et la liste PARTS pour les pièces détachables ; pour un nouvel objet, ajoute lampx ou partmap dans le SPEC du véhicule. Relève aussi le nombre de triangles en std et en XQ, avant et après.
- Liste les sources (photos, plans cotés et cotes) dans le message de commit, ainsi que les écarts restants.
```

## Module Dégâts réalistes des véhicules

```
Cible : réalisme des dégâts de tous les véhicules : enfoncement de la carrosserie, pièces qui s'arrachent (phares avant et arrière, pare-chocs, portières, roues, capot, ailes, coffre, rétroviseurs), châssis qui se plie sur les gros chocs.
Où c'est fait : le système existe déjà, il faut l'améliorer, pas le refaire.
- Godot : scripts/vehicle/car_damage.gd (chocs, bosses, panneaux découpés, pièces, phares, châssis), shaders/car_dent.gdshaderinc (déformation de la tôle dans la carte graphique), scripts/vehicle/body_mesh.gd (finesse de la caisse selon la qualité), scripts/vehicle/wheel_mesh.gd (roues, pneus), shaders/car_paint, car_socket (logement de phare vide), car_glass.gdshaderinc (vitres), scripts/vehicle/engine_bay.gd (moteur sous le capot).
- Textures : assets/textures/damage/ (tools/gen_car_damage.py : rayures, écaillage, rouille, salissures ; tools/gen_car_crumple.py : tôle froissée).
- Blender : tools/blender/blend_cars.py (pièces exportées séparément avec leurs pivots, logements, intérieurs de portes et de coffre).
- Web : docs/index.html (version web du jeu). Garde Godot et web cohérents, ou dis-moi ce qui ne s'applique qu'à l'un des deux.
Pourquoi : dans un destruction derby, les dégâts sont la récompense de chaque choc ; ils doivent ressembler à de vraies voitures accidentées, pas à de la pâte à modeler, et rester lisibles à pleine vitesse.

Références : cherche sur Wikimedia Commons des photos de vraies voitures accidentées et de démolition derby (catégories « Demolition derby », « Car crashes », « Wrecked cars »). Note l'URL, l'auteur et la licence de chaque photo, sans les commiter. Décris ce qu'elles montrent avant de coder : comment la tôle plie, ce qui part en premier, ce qui reste attaché.

Attendu, élément par élément :
- Carrosserie : bosses à bord net et fond froissé, plis en V qui suivent la direction du choc, tôle qui se tend autour de la zone enfoncée ; avant et arrière qui se tassent en accordéon (le capot se plie en toit, les ailes gonflent) ; toit qui s'écrase en tonneau ; montants et cadres de vitres qui se déforment avec la caisse.
- Peinture : rayures dans le sens du frottement, vernis puis apprêt puis métal nu sur les arêtes des plis, rouille légère, boue et suie.
- Phares et feux arrière : verre fêlé, puis bloc qui pend par ses fils et clignote, puis arraché avec éclats de verre au sol, logement vide sombre (réflecteur cassé visible).
- Pare-chocs : se décroche d'un côté d'abord, pend et racle le sol avec des étincelles, puis tombe ; mousse et renfort visibles derrière.
- Portières : jeu qui s'ouvre, porte qui baille puis bat sur ses charnières, puis tombe ; intérieur de porte (tôle et garniture) visible.
- Capot et coffre : se soulèvent, se plient en deux ou s'ouvrent en grand puis partent ; moteur ou coffre vide visibles dessous.
- Ailes : se déforment avec la tôle, se décollent au bord puis s'arrachent en laissant la structure (passage de roue, renfort) visible.
- Rétroviseurs : se rabattent sur un choc léger, s'arrachent sur un choc moyen (ils cassent avant les ailes), coque et miroir séparés au sol.
- Roues : pneu qui éclate puis se déchire en lambeaux, jante qui frotte le sol (étincelles), roue arrachée sur un très gros choc avec le moyeu visible.
- Châssis : sur un gros choc, la caisse se plie et se tient de travers, les roues prennent du carrossage et du pincement, l'empattement change d'un côté ; la conduite s'en ressent (tire d'un côté).

Contraintes :
- Pas de nouveau recalcul de sommets par le processeur : la tôle reste déformée dans la carte graphique (car_dent.gdshaderinc).
- Garde les performances en Low (Android abandonné, mais puces graphiques intégrées) : chaque amélioration doit pouvoir être réduite ou coupée selon la qualité (Low à xHigh).
- Les pièces arrachées restent peu nombreuses à l'écran (durée de vie, limite par voiture) ; physique simple pour les débris.
- Ne change pas les points de vie, les seuils d'élimination ni l'équilibre du jeu sans me le demander : on travaille l'aspect, pas les règles.
- Blender : si une pièce doit être séparée, avoir un pivot (charnière) ou un intérieur visible, ajoute-la dans blend_cars.py pour les 18 véhicules, puis refais la chaîne d'export (EXPORT=1 puis XQ=1, pack_veh.py, dfv_to_glb.py).

Va au-delà du minimum : variété d'un choc à l'autre (pas deux bosses identiques), ordre crédible de ce qui part en premier, sons et étincelles synchronisés avec l'arrachement.

Vérification :
- Scène de test scriptée et reproductible : mêmes chocs aux mêmes endroits (avant, arrière, côté, coin avant, tonneau, très gros choc frontal) sur au moins une voiture, un SUV et un 4x4.
- Captures avant/après pour chaque choc, en Low et en xHigh, mises côte à côte avec les photos de référence.
- Mesure de l'image par seconde avec 8 voitures très abîmées, avant et après le changement.
```
