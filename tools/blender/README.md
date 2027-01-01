# Destruction Fury ! — scripts Blender

Scripts Python pour Blender 5.3 (module `bpy`, rendu Cycles CPU). Les scripts `post_*.py` et `pack_veh.py` traitent les rendus (numpy / Pillow) pour produire les fichiers du jeu.

Lancement : `python3 script.py -- arguments` (bpy installé en module) ou `blender -b -P script.py -- arguments`. Les chemins `/home/claude/...` sont à adapter. Blender 5.3 existe pour PC (Windows) et Mac (macOS, Intel et Apple Silicon).

## Consignes techniques

Lire [PROMPTS.md](PROMPTS.md) : index des modules spécialisés, avec le bloc commun obligatoire pour Blender. Les méthodes, seuils et références ne sont pas supprimés ; ils sont organisés selon la tâche.

## Sommaire

1. `blend_tex.py` — Textures du sol (herbe, enrobé, terre, sable), modélisées en volume et rendues de dessus : passes albédo, normale et données (rugosité, hauteur, occlusion), raccordables. Variables : RES (2016 pour la version finale), SPP, OUT.
2. `post_tex.py` — Assemblage de l'atlas du sol 2×2 (`ground_a`, hauteur dans l'alpha ; `ground_n`, rugosité dans le bleu ; 1K, 2K, 4K) et du sable répétable (`sable` 512, 1K, 2K : pentes et hauteur). Imprime les couleurs moyennes et les épaisseurs à reporter dans les shaders. Variable : RAW.
3. `blend_more.py` — Béton et ondes de pluie (s'appuie sur blend_tex.py).
4. `post_more.py` — Finalisation concrete.jpg / concrete2k.jpg et atlas ripples.png.
5. `blend_sky.py` — Ciels jour / nuit (sky_day.jpg, sky_night.jpg).
6. `blend_fx.py` — Atlas feu et fumée (fx.png).
7. `blend_car.py` — Pneu (bande de roulement + flancs marqués, 2K ou 4K via TRX) et usure de carrosserie (rayures, rouille, crasse).
8. `post_car.py` — Finalisation tire_a/tire_n (SUF=4k) et carwear.png.
9. `blend_blob.py` — Ombre de contact sous les véhicules (blob.png).
10. `blend_lamps.py` — Textures des phares et feux arrière (lamp_head.jpg, lamp_tail.jpg).
11. `blend_rim.py` — Jantes (rim_a, rimf_a, rim_n).
12. `post_rim.py` — Finalisation des textures de jantes. `jante.py -- <id>` : texture `rim_<id>.jpg` tirée de la jante modelée du véhicule, pour le Web et Godot. Avec la clé `rimp` de la fiche, le jeu projette cette texture sur un profil en relief.
13. `blend_decor.py` — Tuiles de toit et bottes de paille (roof_a/n, bale_a/n).
14. `post_decor.py` — Finalisation toits et bottes.
15. `blend_facade.py` — Façades de maisons et d'immeubles (fac_house, fac_block).
16. `blend_crowd.py` — Atlas du public (crowd.png).
17. `blend_cars.py` — Les véhicules (générateur par sections : profil de côté à congés, plan superelliptique, passages de roue intégrés, rainures de portes, vitres en retrait, détails modélisés, intérieurs) : rendus d'essai ou export vers le jeu (EXPORT=1, XQ=1 pour le jeu haute définition du xHigh : caisse subdivisée XQS fois (2 par défaut conseillé, plis sur les arêtes vives), pièces rondes et chanfreins deux fois plus fins ; `docs/veh/xq/<id>.dfv.gz` pour le web, `assets/vehicles/xq/*.glb` pour Godot) avec occlusion ambiante cuite par sommet. Variables : DF_OUT, DF_TEX (textures : `assets/textures`), DF_VEXP, SPP, RX, VIEWS, CHECKW=1 (contrôle des roues) ; mesures : CAM_cam1 à CAM_cam9 (caméras libres), ORTHO=1 et PPM (vues du plan), IDMAP=1 et IDHIDE (une couleur par pièce), ONLY=body et ZEBRA=1 (reflets de la caisse seule), DBGPY=<script> (inspection de la scène construite), AOK (rayons d'occlusion). Bloc `G1-BLOCK` : le véhicule de référence et ses fonctions réutilisables, [consigne](prompts/vehicule-de-reference.md). Chaîne complète : `EXPORT=1 blender -b -P blend_cars.py -- <id>` pour chaque véhicule, puis `pack_veh.py`, puis `tools/dfv_to_glb.py` (les .glb vont dans `assets/vehicles/`).
18. `pack_veh.py` — Empaquetage individuel DFV1 gzip : `<id>.dfv.gz`, séparés par qualité dans `docs/veh/std/` et `docs/veh/xq/`. Variables : DF_VEXP, DF_VEH, IDS. `IDS=rc` ne réécrit que rc ; ne pas créer d’agrégat. Ouvre au passage la tôle collée derrière les vitres (`tools/open_windows.py`, utilisable seul sur des paquets existants).
19. `add_hid.py` — Ajoute à un paquet existant (`docs/veh/std/<id>.dfv.gz` ou `docs/veh/xq/<id>.dfv.gz`) les groupes cachés « hid » d'un export (intérieurs de portes, coffre vide, passages de roue, montrés par les dégâts), sans toucher aux autres groupes : `python3 add_hid.py <répertoire de qualité ou paquet .dfv.gz> <DF_VEXP>`, puis `tools/dfv_to_glb.py`.
20. `blend_pilote.py` — Le pilote commun aux deux jeux (casque, col, combinaison, harnais, gants, jambes ; rôles, motifs et occlusion par sommet) : écrit `assets/vehicles/cockpit/pilote.glb` et `docs/veh/pilote.glb`, identiques. Variables : OUT, SPP, PREVIEW.
21. `blend_arbres.py`, puis `post_arbres.py` — Huit arbres des lisières (Clairière), modélisés branche par branche : couleur, découpe et lumière reçue de quatre côtés, assemblées en deux atlas (`arbres_a`, `arbres_l`) ; `post_arbres.py` imprime les contours à recopier dans `TRH` (docs/index.html) et `HULL` (scripts/arena/arbres.gd). Variables : OUT, ARBRES, RX, SPP.
22. `blend_tribune.py`, puis `post_tribune.py` — Quatre rangs de 32 places (120 spectateurs différents, deux sièges vides par rang) pour les tribunes du Stade et de la Clairière (`tribune`). Variables : OUT, RX, SPP, GRAINE.
23. `manches.py` puis `mains.py` — Bras de la vue cockpit. `manches.py` : manche de combinaison simulée en tissu sur un bras anatomique, forme habituelle et quatre correctifs, dans `manches.npz` (numpy seul, moins d'une minute). `mains.py` : mains gantées, manches et leurs 20 os par bras ; main modelée en champ de distance, quatre niveaux de détail, un fichier `bras_<niveau>.glb` chacun, prise calculée sur la section exacte des deux jantes, un gant par famille. `mains.py bras=1` refait les seuls fichiers de bras. À lancer après `blend_cockpit.py` et `post_cockpit.py` : retire les anciens bras de `cockpit.glb` (les autres pièces ne changent pas), écrit `bras.json` (os, poses et lois du mouvement de `mains_lois.json`, lus par les deux jeux), `ck_gl_*.jpg` et `ck_gn_*.jpg`, dans `assets/` et `docs/`. Bancs : `tools/regression/mains_web.js` et `mains.gd`.
24. `blend_roches.py`, puis `post_roches.py` — Banque de roches commune aux arènes : formes denses, quatre niveaux, cuisson, puis matières, atlas et fichiers des deux jeux ; [catalogue et réglages](../../guides/roches.md). Variables : SCANS, DF_OUT, GROS, NIVEAUX.

Chaque script est dans ce dossier (fichiers .py), tel qu'il était dans le document d'origine.
