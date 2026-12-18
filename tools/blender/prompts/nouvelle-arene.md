# Charte graphique et création d'une arène

Lire [le bloc commun](commun.md) si la tâche utilise Blender. Choisir uniquement les modules correspondant à la mission. Les règles et les références d'origine sont conservées.

## Module Charte graphique des nouvelles maps

Utilisation : coller le bloc commun, puis ce module, puis au besoin les modules de décor concernés (Mobilier, Ciel, Fonds de paysage, Animations).

```
# Rôle et objectif
Tu crées une nouvelle arène pour Destruction-Fury. Elle doit former un ensemble cohérent : arène, mobilier urbain, décors renversables, alentours, fond de paysage et ciel. Elle doit s'accorder avec les arènes existantes (Stade, Clairière, Skatepark, Dôme, Stade XL, Casse auto, Parking, City).
Exception au bloc commun : pour une nouvelle map, tu as le droit de créer de la géométrie en GDScript.

# Pourquoi
Le joueur voit la map à pleine vitesse, en caméra de poursuite ou aérienne. Il doit comprendre sans réfléchir trois choses : où il peut rouler, ce qui casse, et où il se trouve dans l'arène. Si une map est belle mais illisible, ou si un décor a l'air solide alors qu'il se renverse, le joueur se sent trompé.

# 1. Identité de la map
- Un thème en une phrase, par exemple « zone portuaire à l'aube ».
- Une couleur dominante et une couleur d'accent, différentes de celles des maps existantes.
- Un repère visible de partout, avec une silhouette unique (grue, château d'eau, écran géant…) : il permet de s'orienter.
- Une météo et une heure par défaut, choisies parmi les ciels existants : clear, cloudy, rain, storm, fog, et night.

# 2. Palette et valeurs
- Albédo à 0,8 maximum, sans éclairage cuit. Matières usées (matériau grime) : béton taché, peinture écaillée, rouille, boue.
- Les couleurs vives de sécurité (orange, jaune, rouge et blanc) sont réservées à ce qui se renverse ou se casse. Le décor fixe reste dans des tons neutres et sourds.
- Test en niveaux de gris sur une capture aérienne : la piste, les murs, les objets renversables et le décor fixe doivent se distinguer par leur seule valeur.
- Aucun logo ni aucune marque réelle. Les publicités et enseignes sont inventées.

# 3. Composition, en couronnes
1. Aire de jeu : sol, relief (tools/gen_arenas.py) et murs. On n'y met que des objets renversables, jamais d'obstacle fixe invisible ou piégeux.
2. Bord de piste : mobilier et objets renversables le long des murs et dans les recoins. Tribunes et structures fixes derrière.
3. Alentours : parkings, bâtiments, végétation. La densité baisse avec la distance.
4. Fond de paysage et ciel : collines (backdrop.gd) fondues dans la couleur d'horizon du ciel (SKIES), sans démarcation.

# 4. Mobilier urbain et décors renversables
Trois niveaux, que l'apparence de l'objet doit annoncer :
- Renversable : petit RigidBody3D sur la couche des accessoires (LAYER_PROPS de arena_props.gd). Il ne gêne ni les rayons de suspension ni les dégâts des voitures, et se redresse une fois presque arrêté. Exemples : plots, poubelles, chaises, tables, panneaux, barrières légères.
- Éclatable : se brise au-delà d'une vitesse de choc, comme la botte de paille (BURST_SPEED = 9 m/s), en débris ou particules (fx.png). Exemples : cagettes, cartons, palettes, vitrines légères.
- Fixe : collision statique, et un aspect massif qui le montre (béton, acier épais, ancrage visible). Exemples : piliers de tribune, murs, gros lampadaires.
Règles de construction :
- Tout objet plus petit qu'une voiture et non ancré à une structure est renversable.
- Forme décrite comme dans FURN : pièces en boîtes et en cylindres, demi-dimensions h, masse réelle m en kg, rayon au sol r et collision simple (boîte ou cylindre).
- Centre de masse bas et masses réalistes : une chaise pèse 4 kg, un banc 35 kg.
- Échelle réelle en mètres, puis contrôle à côté des voitures du jeu (agrandies × 1,38) et du mobilier existant. Garde la même échelle d'une map à l'autre.
- Usure sur les arêtes et ombre de contact cohérente avec blob.png. Textures dans un atlas commun : ne crée pas une texture par objet.
- Placements dans la table de la map, avec les mêmes positions dans Godot et sur le web (PLACE dans docs/index.html).
- Avant de peupler la map, mesure au réglage Low le coût du nombre de corps physiques et de commandes de dessin, puis fixe un plafond.

# 5. Ciel et lumière
- Ciel de blend_sky.py et gen_sky.py (projection documentée en tête de blend_sky.py). Soleil exactement dans la direction SUNOFF.
- Les ombres et les reflets des voitures (cubes tirés des photos du ciel) doivent correspondre au ciel. Après le rendu, mets à jour la couleur d'horizon dans SKIES.
- La map doit rester lisible avec chaque météo et la nuit : projecteurs, fenêtres et enseignes allumés, halos.

# 6. Intégration dans le jeu
Ajoute l'arène partout où la liste des arènes existe : NAMES et TITLES de tools/gen_arenas.py, arena_decor.gd, arena_props.gd, backdrop.gd, weather.gd, docs/index.html et les menus. Pour tout trouver, cherche « casse » et « parking » dans le dépôt. Les textures sont tuilables, en 1K et 2K, sans 4K pour le web.

# Étapes
1. Présente-moi le thème, la palette (pastilles de couleur), le repère et un plan des couronnes vu de dessus, avant de coder.
2. Fais le relief et l'aire de jeu, puis les structures fixes, le mobilier et les décors renversables, les alentours, et enfin le ciel et le fond.
3. Rends et contrôle chaque étape avant de passer à la suivante.

# Va au-delà du minimum
Raconte une histoire dans le décor : traces de pneus, objets déjà cabossés, flaques, papiers qui volent. Varie les teintes d'un même objet. Ajoute des petites animations (drapeaux, enseignes qui clignotent) avec les planches d'images du module Animations.

# Vérification
- Captures aériennes et en poursuite, en Low et en xHigh, de jour et de nuit, avec chaque météo.
- Test en niveaux de gris : les quatre familles (piste, murs, renversables, décor fixe) se distinguent.
- Test de chocs : chaque objet renversable tombe, glisse et se redresse ; chaque objet éclatable éclate au-dessus de son seuil ; aucun objet ne gêne les suspensions.
- Mesures en Low : images par seconde, nombre de corps physiques et de commandes de dessin, comparés à une arène existante.
- Comparaison Godot et web côte à côte.
```
