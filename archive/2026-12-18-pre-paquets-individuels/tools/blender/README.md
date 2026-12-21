# Destruction Fury ! — scripts Blender

Scripts Python pour Blender 5.3 (module `bpy`, rendu Cycles CPU). Les scripts `post_*.py` et `pack_veh.py` traitent les rendus (numpy / Pillow) pour produire les fichiers du jeu.

Lancement : `python3 script.py -- arguments` (bpy installé en module) ou `blender -b -P script.py -- arguments`. Les chemins `/home/claude/...` sont à adapter. Blender 5.3 existe pour PC (Windows) et Mac (macOS, Intel et Apple Silicon).

## Consignes techniques

Lire [PROMPTS.md](PROMPTS.md) : index des modules spécialisés, avec le bloc commun obligatoire pour Blender. Les méthodes, seuils et références ne sont pas supprimés ; ils sont organisés selon la tâche.

## Sommaire

1. `blend_tex.py` — Textures du sol (herbe, goudron, boue, sable) — rendu des passes albédo / normale / données, tuilables. Variables : RES, SPP, OUT.
2. `post_tex.py` — Assemblage de l'atlas du sol 2×2 (ground_a/n 1K, 2K ; BIG=1 → 4K).
3. `blend_more.py` — Béton et ondes de pluie (s'appuie sur blend_tex.py).
4. `post_more.py` — Finalisation concrete.jpg / concrete2k.jpg et atlas ripples.png.
5. `blend_sky.py` — Ciels jour / nuit (sky_day.jpg, sky_night.jpg).
6. `blend_fx.py` — Atlas feu et fumée (fx.png).
7. `blend_car.py` — Pneu (bande de roulement + flancs marqués, 2K ou 4K via TRX) et usure de carrosserie (rayures, rouille, crasse).
8. `post_car.py` — Finalisation tire_a/tire_n (SUF=4k) et carwear.png.
9. `blend_blob.py` — Ombre de contact sous les véhicules (blob.png).
10. `blend_lamps.py` — Textures des phares et feux arrière (lamp_head.jpg, lamp_tail.jpg).
11. `blend_rim.py` — Jantes (rim_a, rimf_a, rim_n).
12. `post_rim.py` — Finalisation des textures de jantes.
13. `blend_decor.py` — Tuiles de toit et bottes de paille (roof_a/n, bale_a/n).
14. `post_decor.py` — Finalisation toits et bottes.
15. `blend_facade.py` — Façades de maisons et d'immeubles (fac_house, fac_block).
16. `blend_crowd.py` — Atlas du public (crowd.png).
17. `blend_cars.py` — Les 30 véhicules (générateur par sections : profil de côté à congés, plan superelliptique, passages de roue intégrés, rainures de portes, vitres en retrait, détails modélisés, intérieurs) : rendus d'essai ou export vers le jeu (EXPORT=1, XQ=1 pour le jeu haute définition du xHigh : caisse subdivisée XQS fois (2 par défaut conseillé, plis sur les arêtes vives), pièces rondes et chanfreins deux fois plus fins ; `docs/veh/cars_xq.json` pour le web, `assets/vehicles/xq/*.glb` pour Godot) avec occlusion ambiante cuite par sommet. Variables : DF_OUT, DF_TEX (textures : `assets/textures`), DF_VEXP, SPP, RX, VIEWS, CHECKW=1 (contrôle des roues). Chaîne complète : `EXPORT=1 blender -b -P blend_cars.py -- <id>` pour chaque véhicule, puis `pack_veh.py`, puis `tools/dfv_to_glb.py` (les .glb vont dans `assets/vehicles/`).
18. `pack_veh.py` — Empaquetage des véhicules exportés en un seul fichier compressé (cars.dat → cars.json). Variables : DF_VEXP, DF_VEH, IDS.
19. `add_hid.py` — Ajoute à un paquet existant (`docs/veh/cars.json` ou `cars_xq.json`) les groupes cachés « hid » d'un export (intérieurs de portes, coffre vide, passages de roue, montrés par les dégâts), sans toucher aux autres groupes : `python3 add_hid.py <paquet.json> <DF_VEXP>`, puis `tools/dfv_to_glb.py`.

Chaque script est dans ce dossier (fichiers .py), tel qu'il était dans le document d'origine.
