# 7. Textures, ciels, sons et arènes

Lire pour l'intégration des arènes, des textures, des ciels, des sons et des générateurs. Pour le travail Blender, consulter [l'index des prompts](../../tools/blender/PROMPTS.md).

## 7. Textures, ciels, sons et arènes

| Quoi | Outil | Sortie |
|---|---|---|
| Terrain des arènes | `python3 tools/gen_arenas.py` | `assets/arenas/<nom>.tres` |
| Peinture du sol | `python3 tools/gen_ground.py [arènes]` | `assets/arenas/ground/` |
| Ciels (HDR Poly Haven CC0) | `python3 tools/gen_sky.py [ciels]` | ciels du jeu ; reporter les couleurs d'horizon dans `SKIES` de `backdrop.gd` |
| Textures à texte du décor | `python3 tools/gen_decor_textures.py` | pancartes, publicités |
| Façades de City | `python3 tools/gen_city_facade.py` | `assets/textures/` et `docs/tex/` |
| Plan et décor de City | `python3 tools/gen_city.py` (plan unique : `tools/city_plan.py`), puis `gen_arenas.py` et `gen_ground.py 7` | `assets/arenas/city_data.gd`, `docs/maps/city.json`, bloc `CITY` de `docs/index.html`, `docs/maps/city_sol_*.webp` |
| Bancs de City | `tools/regression/city.gd` (Godot) et `tools/regression/city_web.py` (Web) | captures, temps de chargement et d'image, trace des voitures |
| Plan et décor du Champ de maïs | `python3 tools/mais_plan.py` (plan unique), puis `gen_arenas.py 8`, `gen_ground.py 8` et `gen_mais_loin.py` ; ciels du front : `gen_front_sky.py` | `scripts/arena/mais_data.gd`, bloc `MAIS` de `docs/index.html`, `assets/arenas/mais_loin_data.gd`, `docs/maps/mais_*`, `assets/textures/sky/front_*`, `docs/tex/sky_front_*` |
| Bancs du Champ de maïs | `tools/regression/mais.gd` (Godot) et `tools/regression/mais_web.js` (Web) | captures en caméra de jeu, parcours, accrochage, partie d'IA, temps d'image, phase du front figée |
| Plan et décor de l'Alaska | `python3 tools/alaska_plan.py` (plan unique : contour, gouffre, crête, lac, repères), puis `gen_arenas.py 9`, `gen_ground.py 9` et `gen_alaska.py` (décor AKD1, avec `alaska_build.py`) ; ciels polaires : `gen_alaska_sky.py` | `scripts/arena/alaska_data.gd`, bloc `ALASKA` de `docs/index.html`, `assets/arenas/alaska.tres`, `assets/arenas/alaska_decor_data.gd`, `docs/maps/alaska_decor.bin`, `docs/maps/alaska_atlas.webp`, `docs/maps/alaska_sol_*.webp`, `assets/textures/sky/polar*`, `docs/tex/sky_polar*.jpg` |
| Bancs de l'Alaska | `tools/regression/alaska.gd` (Godot) et `tools/regression/alaska_web.js` (Web) | captures (mêmes points de vue), règle « transmission intégrale », conduite neige et glace, crête, gouffre, traces creusées, partie d'IA, temps d'image, non-régression des autres arènes |
| Plan et décor du Skatepark | `python3 tools/skate_plan.py` (plan unique), puis `gen_arenas.py 2`, `gen_ground.py 2`, `gen_skate.py` (quartier et festival) ; atlas : `gen_skate_atlas.py` ; ciels de l'heure bleue : `gen_blue_sky.py` | `scripts/arena/skate_data.gd`, bloc `SKATE` de `docs/index.html`, `assets/arenas/skate_scene.gd`, `docs/maps/skatepark.json`, `docs/maps/skatepark_sol_*.webp`, `assets/textures/skate_fac_*`, `assets/textures/sky/blue*`, `docs/tex/skate_fac_*`, `docs/tex/sky_blue.jpg` |
| Bancs du Skatepark | `tools/regression/skatepark.gd` (Godot) et `tools/regression/skatepark_web.js` (Web) | captures (caméras fixes et poses en caméra de jeu, `allumage` : quatre images du décompte), épreuves de conduite par module (`essais`), sauts de la grande rampe, parcours au sol, partie d'IA, temps d'image et appels de dessin ; `ARENE=<n>` charge une autre arène |
| Bancs du Dôme | `tools/regression/dome_shots.gd` (Godot), `tools/regression/dome_shots_web.js` (Web) et `tools/regression/dome_lines.py` | captures (départ, poursuite, cockpit, virage, rasante, mobilier, aérienne), chargement, temps d'image, à-coups, mobilier et corps physiques, coupe `rut_at`, carte de profondeur des lignes pré-creusées comparée entre Python, Godot et Web |
| Contrôles du Dôme | `tools/regression/dome_ruts.gd` (sans affichage, un véhicule par lancement), `tools/regression/dome_mud_overlay.py`, `tools/regression/dome_values.py` | sortie d'ornière à l'arrêt et franchissement par véhicule ; carte de boue superposée à la vue aérienne ; test de valeurs en niveaux de gris sur la vue mobilier |
| Coût du Dôme (Web) | `tools/regression/dome_cost_web.js` | scène figée au départ, voitures retirées, cinq vues fixes : temps par image, part du sol, part des maillages au-dessus de 2,5 m, reste ; captures comparables d'un lancement à l'autre (les voitures tirées au sort faussent une comparaison en mouvement) |
| Sable du Dôme | `tools/blender/blend_tex.py -- sand_dome` puis `tools/blender/post_tex_dome.py` | `assets/textures/ground_dome_{a,n}{1k,2k,4k}.jpg`, `docs/tex/ground_dome_{a,n}{1k,2k}.jpg` (copie de l'atlas commun, quart sable refait), valeur PM3 à reporter dans les shaders |
| Textures Blender (sol, béton, ciel, feu, pneus, jantes, phares, toits, façades, public) | `tools/blender/blend_*.py` puis `post_*.py` | voir `tools/blender/README.md` |
| Aperçus des arènes | `godot --rendering-driver opengl3 --path . -s tools/gen_map_previews.gd` | `assets/ui/maps/*.webp` (copier aussi dans `docs/maps/`) |
| Sons et musique | `node tools/sounds/render_sounds.js` | `assets/sounds/` |

Travail Blender sur les décors : bloc commun de `tools/blender/PROMPTS.md`, puis le module de l'arène ou du thème (Stade, Clairière, Casse auto, City, Mobilier, Campagne, Fonds de paysage, Animations, Ciel).
Textures tuilables avec passes albédo et normale, en 1K et 2K ; pas de 4K dans le web ni dans l'export Web de Godot.
Nouvelle arène : module « Charte graphique des nouvelles maps ». Ajoute-la partout où la liste des arènes existe (`gen_arenas.py`, `arena_decor.gd`, `arena_props.gd`, `backdrop.gd`, `weather.gd`, menus, `docs/index.html` : `ARNAMES`, `FURN`, `PLACE`…) ; pour tout trouver, cherche « parking » dans le dépôt.

**Lumière et couleurs (Godot) :** régler l'éclairage d'une arène sur le rendu Mobile (celui du PC ; ici `--rendering-method mobile` avec lavapipe), en partant des valeurs de `setTod` dans `docs/index.html`, puis contrôler la Compatibilité (OpenGL, navigateur). Ne pas monter une lumière pour rattraper un rendu Compatibilité trop sombre. Dans un shader dont les couleurs sont linéaires, inclure `shaders/inc/rendu.gdshaderinc` et écrire `ALBEDO` et `EMISSION` avec `df_out()`, lire les `source_color` avec `df_in()`. Les couleurs de sommets et d'instances des `StandardMaterial3D` s'écrivent en linéaire ; `Quality.srgb_colors` les convertit en Compatibilité.

**Alaska (arène 9) :** accès par la transmission réelle (`Arena.allows` et `arOK` : `drive == "awd"`, jamais la catégorie) ; une seule météo, grosses chutes de neige après 60 s (`Weather.snow`, `AKW.s` : adhérence −10 %, couche de neige fraîche). Glace : adhérence et amortissement de glisse réduits pour cette seule arène. Gouffre du plateau : chute = élimination (`AlaskaData.fell`, `akFell`). Traces : carte de profondeur du Dôme à 8 px/m (`GroundMarks.DQ_SNOW`, `DQ` du jeu web), la roue s'enfonce de 12 à 30 mm au premier passage, 60 mm de plus dans la neige fraîche, 150 mm au plus, rien sur la glace ; mêmes nombres dans `ground_marks.gd` et `stamp()`. Toute retouche du plan se fait dans `tools/alaska_plan.py`, puis les quatre générateurs.

**Paquets :** conserver les terrains, peintures et aperçus propres à chaque arène dans des fichiers distincts. Les ressources partagées entre arènes restent mutualisées lorsqu’elles évitent des duplications et des appels de dessin. Ne pas regrouper les arènes en une archive lourde.
