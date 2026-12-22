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
| Textures Blender (sol, béton, ciel, feu, pneus, jantes, phares, toits, façades, public) | `tools/blender/blend_*.py` puis `post_*.py` | voir `tools/blender/README.md` |
| Aperçus des arènes | `godot --rendering-driver opengl3 --path . -s tools/gen_map_previews.gd` | `assets/ui/maps/*.webp` (copier aussi dans `docs/maps/`) |
| Sons et musique | `node tools/sounds/render_sounds.js` | `assets/sounds/` |

Travail Blender sur les décors : bloc commun de `tools/blender/PROMPTS.md`, puis le module de l'arène ou du thème (Stade, Clairière, Casse auto, City, Mobilier, Campagne, Fonds de paysage, Animations, Ciel).
Textures tuilables avec passes albédo et normale, en 1K et 2K ; pas de 4K dans le web ni dans l'export Web de Godot.
Nouvelle arène : module « Charte graphique des nouvelles maps ». Ajoute-la partout où la liste des arènes existe (`gen_arenas.py`, `arena_decor.gd`, `arena_props.gd`, `backdrop.gd`, `weather.gd`, menus, `docs/index.html` : `ARNAMES`, `FURN`, `PLACE`…) ; pour tout trouver, cherche « parking » dans le dépôt.

**Paquets :** conserver les terrains, peintures et aperçus propres à chaque arène dans des fichiers distincts. Les ressources partagées entre arènes restent mutualisées lorsqu’elles évitent des duplications et des appels de dessin. Ne pas regrouper les arènes en une archive lourde.
