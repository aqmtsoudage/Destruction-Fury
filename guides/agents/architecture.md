# 3. Carte du dépôt

Lire pour comprendre l'organisation du dépôt, des versions et des données.

## 3. Carte du dépôt

```
project.godot, export_presets.cfg   projet Godot et préréglages d'export (macOS, Windows, Web)
scenes/main.tscn                     scène principale
scripts/main.gd                      boucle de match, apparition des véhicules
scripts/core/                        Controls, Sound, Net (autoloads), Quality, SaveGame, warmup, render_adapt, diag, reflections
scripts/vehicle/                     car.gd (physique), car_damage.gd (dégâts), car_lot.gd et car_lod.gd (pièces réunies, version de loin), car_wreck.gd (épave légère sur téléphone), body_mesh.gd, wheel_mesh.gd, car_cockpit.gd, car_arms.gd (volant, mains et bras de la vue cockpit), car_mirrors.gd (miroirs vivants des rétroviseurs), car_pilot.gd (pilote commun et sa tenue), livery*.gd, kits
scripts/vehicle/pilot_bank.gd         banque de pilotes à visage humain, pas encore utilisée en jeu ; modèles dans assets/pilotes/ et docs/pilotes/ (guides/pilotes.md)
scripts/arena/                       arènes : terrain, décor, objets renversables, fond de paysage, météo, herbe, maïs, grange, lointain du Champ de maïs, plan et décor de l'Alaska (alaska_data.gd, alaska_decor.gd), décor et océan de Pacific Fury (cote_decor.gd, cote_eau.gd), plan et décor des bois (bois_data.gd, bois_decor.gd ; shaders/bois_*.gdshader), plan et décor du Réveil du Volcan (volcan_data.gd, volcan_decor.gd), ses effondrements (volcan_pits.gd) et ses bombes de lave (volcan_bombs.gd)
scripts/ai/ai_driver.gd              IA des adversaires
scripts/modes/nawak.gd               mode Nawak (objets bonus)
scripts/ui/                          menus, HUD, thème (ui_theme.gd), silhouettes des cartes, dessin du pilote (pilot_art.gd)
scripts/data/vehicle_types.gd        données des véhicules (REAL, NAMES, TYPES), DRV, DIFFS
shaders/                             car_paint, car_glass, car_metal, car_part, car_dent.gdshaderinc (déformation), car_env, sky…
assets/vehicles/                     modèles .glb des véhicules (+ xq/ pour xHigh) et vehicles_meta.gd : GÉNÉRÉS (section 6)
assets/arenas/                       terrains .tres et peinture du sol : GÉNÉRÉS par tools/gen_arenas.py et gen_ground.py
assets/textures, sounds, fonts, ui   textures (dont damage/), sons, polices, aperçus des arènes
assets/roches/, docs/roches/         banque de roches commune aux arènes, fichiers identiques : GÉNÉRÉS par tools/blender/post_roches.py
assets/batiments/, docs/batiments/   banque de bâtiments, fichiers identiques (vignettes sur le web seulement) : GÉNÉRÉS par tools/blender/post_batiments.py
assets/industrie/, docs/industrie/   banque d'usine, de base militaire, de centrales et de commerces, fichiers identiques (vignettes sur le web seulement) : GÉNÉRÉS par tools/blender/industrie_modeles.py et industrie_commerce.py
assets/herbes/, docs/herbes/         banque d'herbes et semis des arènes, fichiers identiques : GÉNÉRÉS par tools/blender/post_herbes.py et tools/herbes_plan.py
assets/boisement/, docs/boisement/   banque d'arbres et d'arbustes, fichiers identiques (.bin dans Godot, .glb sur le web) : GÉNÉRÉE par tools/blender/blend_boisement.py puis post_boisement.py
docs/index.html                      jeu web complet
docs/veh/std/, docs/veh/xq/         paquets DFV1 individuels par véhicule, source des .glb Godot
tools/                               générateurs Python, tests, conversion des véhicules (dfv_to_glb.py, peau de caisse veh_mur.py), préparation de l'export Web
tools/blender/                       scripts Blender (textures, ciels, véhicules, cockpit) et PROMPTS.md (modules de travail, dont prompts/vehicule-de-reference.md : niveau et attendus d'un véhicule)
```

## Ressources indépendantes

- Modèles : un fichier par identifiant et niveau de détail (`docs/veh/std/<id>.dfv.gz`, `docs/veh/xq/<id>.dfv.gz`, `assets/vehicles/<id>.glb` et `assets/vehicles/xq/<id>.glb`). Les index JSON ne contiennent que les identifiants ; ne reconstruire que les paquets modifiés. Les formats existants de géométrie, pivots, groupes, matériaux et dégâts doivent être conservés.
- Arènes : terrains `assets/arenas/<nom>.tres`, textures de sol `assets/arenas/ground/<nom>_*` et aperçus par arène, déjà indépendants ; le web construit ses arènes procéduralement à partir des fonctions du jeu. Ne pas agréger les données lourdes entre arènes.
- Roches : un fichier par modèle et un atlas par famille, lus à la demande ; [catalogue et pose](../roches.md).
- Bâtiments : un fichier par modèle, matières et menuiseries communes à toute la banque, lus à la demande ; [catalogue et pose](../batiments.md).
- Usine, base militaire, centrales et commerces : même mécanique, matières partagées avec les bâtiments lues sur place ; [catalogue et pose](../industrie.md).
- Arbres et arbustes : un fichier par modèle, un atlas d'arbres et un d'arbustes, lus à la demande ; [catalogue et pose](../boisement.md).
- Herbes : un fichier par plante, un atlas commun, un semis par arène ; rien n'est lu dans une arène sans zone ; [catalogue et semoir](../herbes.md).
- Éditeur de plan : `docs/editeur/`, page publique autonome que le jeu ne charge jamais ; `plans/` (une arène par fichier, `tools/gen_plan_editeur.py`), `banque/` (objets des décors, `tools/gen_banque_editeur.py`), `catalogue.json` (familles). Données à régénérer quand une arène change, banque à inscrire quand elle arrive ; [mode d'emploi et format](../editeur.md).
- Autres ressources : séparer par objet, famille ou niveau de qualité lorsque les usages sont indépendants. Conserver les atlas réellement partagés si leur découpage augmente les appels de dessin, les coutures ou le coût mémoire. Éviter les archives globales générées et viser des fichiers inférieurs à 10 Mio lorsque possible sans perte de qualité ; examiner toute ressource dépassant 50 Mio avant commit.
- Vérifier le diff : une retouche d'un véhicule ou d'une arène ne doit pas produire de changements binaires ailleurs sans raison documentée. Ne réécris pas l'historique pour cette optimisation.
