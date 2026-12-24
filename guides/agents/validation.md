# 10. Vérifier avant de rendre

Lire avant de choisir les validations d'une mission puis vérifier les exigences de son domaine. Les tests à exécuter dépendent des fichiers modifiés et du périmètre demandé.

## 10. Vérifier avant de rendre

- Godot : `godot --headless --path . --import` puis lancer la scène ou le test concerné ; aucune ligne `SCRIPT ERROR` dans la sortie.
- Web : servir `docs/` (`python3 -m http.server -d docs 8765`) et ouvrir la page ; aucune erreur dans la console. Pour un contrôle automatique, Playwright avec Chromium et rendu logiciel (`--use-angle=swiftshader`). La page charge three r128 depuis un CDN et les polices depuis Google Fonts.
- Véhicule : rendus Blender q, s, rq avant / après, planches de contrôle sur photos et plan coté, `WHEELCLASH 0`, capture en jeu.
- Données ou loi de conduite : `node tools/regression/drive_web.js out=<json>`, puis `godot --headless --path . --fixed-fps 60 res://tools/regression/drive.tscn -- web=<json>` (1 min 30 ; `ids=` pour découper). Les deux doivent finir par OK. Pour l'équilibre, comparer aussi des matchs entre IA avant et après.
- Places de départ, contour, relief, obstacle ou objet d'arène : `node tools/regression/departs_web.js`, puis `godot --headless --path . --fixed-fps 10 --script tools/regression/departs.gd` (`arene=0,5` pour découper ; empreintes égales avec `q=0` et `q=3`). Trente secondes et trois minutes ; les deux doivent finir par OK.
- IA, contour d'arène ou obstacle fixe : `node tools/regression/ia_web.js out=<json>` (une minute et demie), puis `godot --headless --path . --fixed-fps 10 --script tools/regression/ia.gd -- web=<json>` (`arene=0,5` pour découper). Les deux doivent finir par OK. Avant et après un réglage, comparer sur les mêmes `graine=` et au moins 40 matchs par arène : la durée d'un match varie d'un tiers d'un tirage à l'autre. Ajouter `joueur=1` au test web pour voir la place et les chocs du joueur : des matchs entre IA ne montrent pas si le jeu devient plus dur.
- Effets de la voiture ou équipements Fury : `node tools/regression/echappement_web.js`, puis `godot --headless --path . --script tools/regression/echappement.gd`. Rien ne doit sortir des pots d'échappement, ni fumée ni flamme (demande du propriétaire).
- Feu, fumée ou compteur d'images (web) : `node tools/regression/fx_flow_web.js q=<0 à 3>` (une minute). Les flammes et la fumée doivent changer à chaque image, compteur caché puis affiché.
- Épaves, pièces au sol, chocs ou nœud de voiture qui calcule : `node tools/regression/epaves_web.js q=<0 à 3> arena=<n>`, puis `godot --headless --path . --fixed-fps 60 --script tools/regression/epaves.gd -- <arène> <mode> <0 à 3>` (une minute chacun). Une épave éteinte dort, ne coûte presque rien, encaisse un choc comme avant ; les pièces disparaissent au temps réglé. Gouffre d'Alaska : mêmes commandes avec `gouffre=1` (web) et `-- 9 classic 1 gouffre` (Godot) ; une voiture tombée dort en 5 à 7 s. Glace fragile : `glace=1` et `-- 9 classic 1 glace`, 5 s, ni dessin ni calcul ensuite.
- Pilote, habitacle, vitre ou nouveau véhicule : `node tools/regression/pilote_web.js q=<0 à 3>`, puis `godot --headless --path . --script tools/regression/pilote.gd -- q=<0 à 3>` (`ids=` ou `part=1/2` pour découper). Les deux doivent finir par OK, 0 écart.
- Interface Godot (menus, HUD, panneaux, commandes tactiles) ou export iOS : `godot --headless --path . --script tools/regression/iphone.gd` (iPhone 16 simulé, 45 s), puis `-- tout - 1334 750 2 0 0 0 0` (iPhone SE) et `-- tout - 2360 1640 2 0 24 0 20` (iPad). Rien de touchable ne sort de la zone sûre ; avec `xvfb-run`, `--rendering-driver opengl3` et un dossier à la place du premier « - », captures de chaque écran.
- Dégâts : scène de test des deux versions, Low et xHigh.
- Décor : captures aérienne et de poursuite, Low et xHigh, jour et nuit.
- Montre des captures avant / après quand le changement se voit. Dis ce qui n'a pas été vérifié et pourquoi.
