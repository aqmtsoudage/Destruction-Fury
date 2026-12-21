# 3. Carte du dépôt

Lire pour comprendre l'organisation du dépôt, des versions et des données.

## 3. Carte du dépôt

```
project.godot, export_presets.cfg   projet Godot et préréglages d'export (macOS, Windows, Web)
scenes/main.tscn                     scène principale
scripts/main.gd                      boucle de match, apparition des véhicules
scripts/core/                        Controls, Sound, Net (autoloads), Quality, SaveGame, warmup, render_adapt, diag, reflections
scripts/vehicle/                     car.gd (physique), car_damage.gd (dégâts), body_mesh.gd, wheel_mesh.gd, car_cockpit.gd, livery*.gd, kits
scripts/arena/                       arènes : terrain, décor, objets renversables, fond de paysage, météo, herbe, maïs, grange
scripts/ai/ai_driver.gd              IA des adversaires
scripts/modes/nawak.gd               mode Nawak (objets bonus)
scripts/ui/                          menus, HUD, thème (ui_theme.gd), silhouettes des cartes
scripts/data/vehicle_types.gd        données des véhicules (REAL, NAMES, TYPES), DRV, DIFFS
shaders/                             car_paint, car_glass, car_metal, car_part, car_dent.gdshaderinc (déformation), car_env, sky…
assets/vehicles/                     modèles .glb des véhicules (+ xq/ pour xHigh) et vehicles_meta.gd : GÉNÉRÉS (section 6)
assets/arenas/                       terrains .tres et peinture du sol : GÉNÉRÉS par tools/gen_arenas.py et gen_ground.py
assets/textures, sounds, fonts, ui   textures (dont damage/), sons, polices, aperçus des arènes
docs/index.html                      jeu web complet
docs/veh/cars.json, cars_xq.json     véhicules du jeu web (format DFV1), source des .glb Godot
tools/                               générateurs Python, tests, conversion des véhicules, préparation de l'export Web
tools/blender/                       scripts Blender (textures, ciels, véhicules, cockpit) et PROMPTS.md (modules de travail)
```
