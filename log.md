# Destruction Fury ! — Journal des modifications

Lire ce journal et [AGENTS.md](AGENTS.md) avant de toucher au code. Ajouter une entrée dans chaque commit de code, sans effacer les précédentes. Pour retrouver les lignes exactes, consulter [l’historique de log.md](https://github.com/aqmtsoudage/Destruction-Fury/commits/main/log.md) sur la branche intégrée ou le diff de la branche en cours.

## 18 décembre 2026 — Point de départ vérifié

La révision [d77bac1](https://github.com/aqmtsoudage/Destruction-Fury/commit/d77bac1cbed722946f8b71e70be6fa319f72332e) contient déjà les versions Three.js et Godot, 30 véhicules, huit arènes, les générateurs Blender et les dégâts par panneaux. [Audit initial, PR 95](https://github.com/aqmtsoudage/Destruction-Fury/pull/95). Sur le Stade, huit voitures, Godot 4.7 OpenGL logiciel, le parcours complet signalait 192 dépassements en Low et 231 en Standard. Le menu web Low simulé apparaissait vers 100 s. Des marques noires traversaient le sol en Standard. Les performances sur appareils réels restent à mesurer.

## 18 décembre 2026 — 01 · Garnitures et paramètres de shaders

Codex · `fix/01-garnitures-shaders` · base `d77bac1` · Godot uniquement

- **Avant.** Chaque maillage utilisant le shader des garnitures réservait des paramètres par instance, y compris les éléments fixes. OpenGL saturait sa réserve de 4 096 emplacements lors de la préparation des voitures.
- **[shaders/car_part.gdshader](shaders/car_part.gdshader)** — Passage de `lpos_off`, `pfold` et `dent_k` aux paramètres du matériau. Les garnitures fixes partagent leurs valeurs par voiture et matériau source.
- **[scripts/vehicle/car_damage.gd](scripts/vehicle/car_damage.gd)** — `_sup_apply` isole le matériau de chaque garniture mobile pour garder son pivot et son coefficient de déformation. `_fold_kids` propage le pli au bon matériau. Les copies suivent les bosses via `_mats` et les brûlures via `_moving_trim` dans `_emit`. Les panneaux peints gardent leurs paramètres par instance. Contrepartie à surveiller, les copies de matériaux consomment de la mémoire.
- **[AGENTS.md](AGENTS.md), section 13** — Lecture préalable et mise à jour de ce journal dans chaque commit de code pour tous les agents. Claude Code importe déjà ces consignes.
- **Contrôle.** Scène ciblée sous Godot 4.7 Compatibility, Mesa llvmpipe, 960 × 540, Standard, Stade, huit voitures, graine 4242 avant la génération des adversaires. Départ direct sans balayage de préchauffage dans le banc de test. 117 erreurs de capacité avant, zéro après. Ce périmètre diffère du parcours complet de l’audit. Restent à valider les 30 véhicules, l’arrachement des ouvrants, le multijoueur et les pilotes matériels.

## 18 décembre 2026 — 02 · Lancement et passage en course

Codex · `perf/02-prechauffage` · base [2fcd66c](https://github.com/aqmtsoudage/Destruction-Fury/commit/2fcd66c631177a7ea5a8499a10f11d311cd78f47) · suite de 01 · Web et Godot

- **[docs/index.html](docs/index.html), preload** — Au lieu de 30 modèles × 2 modes, préparer le véhicule choisi, une compacte et un camion, sans doublons, dans les deux modes. Conserver le passage Nawak, les effets et le cockpit du véhicule choisi. Le paquet de 30 véhicules reste chargé. Le premier affichage d’un modèle non préparé peut coûter davantage. Aucun changement de sélection des adversaires.
- **[scripts/core/warmup.gd](scripts/core/warmup.gd), Warmup.run** — L’ancien balayage repassait deux images sur chacune des 17 vues. Le premier passage couvre neuf vues (dix attentes). Après un préchauffage terminé, trois vues (quatre attentes) suffisent pour le parcours court si arène, mode, nuit et réglages sont identiques. Les échantillons de matériaux, particules, lumières et la passe cockpit sont conservés. Une autre configuration reprend le parcours long.
- **[scripts/ui/loading_screen.gd](scripts/ui/loading_screen.gd) et docs/index.html** — Le texte de progression indique la préparation de la scène, qui comprend aussi les véhicules et shaders.
- **[scripts/ui/main_menu.gd](scripts/ui/main_menu.gd), _pilot** — Au premier lancement le champ pouvait quitter l’arbre dès la reconstruction de l’écran. Vérifier son identité et sa visibilité avant le focus différé.
- **Tests du préchauffage après 01**, avant le dernier ajustement de libellé et du focus. Même banc logiciel que l’audit. En Web Low simulé, menu à 42,3 s contre 99,6 s et huit voitures en piste. En Godot Low, préchauffage du menu à 75,2 s contre 121,7 s, partie prête à 101,1 s cumulées contre 176,8 s. Départ, choc et élimination observés, zéro dépassement du tampon des shaders. Syntaxe JS contrôlée après changement du libellé.
- **Limites.** Mesures ponctuelles avec des caches et charges système différents. Pas de gain de FPS établi (Web 2,83 contre 3,30, Godot 6,82 contre 6,42). Contrôler les premières collisions, les changements de qualité, la revanche, Fury et Nawak sur les appareils cibles. Aucun changement des pas de physique.

## 18 décembre 2026 — 03 · Taches noires sur le terrain

Codex · `fix/03-sol-stade` · base [35ddc5c](https://github.com/aqmtsoudage/Destruction-Fury/commit/35ddc5c05561a99f3a7c1c2f8e8716c554cad934) · suite de 02 · Godot Compatibility

- **Avant.** En Standard, des bandes de pixels noirs traversaient la piste du Stade. Désactiver les ombres ou changer leur biais n’a pas supprimé ces bandes. Le test isolant le filtrage des deux atlas a supprimé le défaut.
- **[shaders/ground.gdshader](shaders/ground.gdshader)** — Sur Compatibility uniquement, les échantillonneurs `atlas_albedo` et `atlas_normal` utilisent le filtrage linéaire avec mipmaps sans anisotropie. Le relief, les ombres, les traces et les textures sources restent en place. Le rendu Mobile, Forward+ et le web Three.js gardent leur filtrage antérieur. Compromis possible sur la netteté à angle rasant.
- **Contrôle visuel.** Stade, Standard, huit voitures, même protocole ciblé que 01. Capture 960 × 540, région x de 110 à 409 et y de 218 à 251, comptage des pixels dont chaque canal RVB est inférieur à 25. Après 01 avant filtrage, 884 pixels. Après 03, zéro. Ombres toujours visibles. Aucune erreur de saturation sur cette scène. Il reste à vérifier les autres arènes, les pilotes matériels, la pluie, la nuit et xHigh.
- **Suivi de 02.** Relance du profil sans affichage après la protection du focus, aucune erreur de focus ni de script. L’avertissement de quatre objets encore actifs à la fermeture forcée du test reste à analyser.

## 18 décembre 2026 — Documentation · Protocole de passation inter-agents

Dot (ChatGPT) · `docs/passation-agents-20261218` · base [020dae1](https://github.com/aqmtsoudage/Destruction-Fury/commit/020dae1581df8c8c0d054303b92a496ed8af28be) · documentation uniquement

- **[AGENTS.md](AGENTS.md), section 14** — Ajout du protocole obligatoire avant, pendant et après chaque intervention : révision de référence, contrôle des branches et PR, conservation des décisions, validation reproductible, état des travaux et prochaine action. Procédure pour importer de la connaissance utile issue d'une conversation sans exposer de données privées.
- **[README.md](README.md)** — Point d'entrée vers les règles communes et le journal ; Claude Code continue à importer `AGENTS.md` via `CLAUDE.md`.
- **[log.md](log.md)** — Cette entrée documente la modification des règles. Aucun code, asset, réglage ou comportement du jeu n'est modifié ; aucun test du jeu n'est nécessaire pour cette intervention documentaire.
- **Reprise.** Pour la prochaine mission, vérifier les dernières entrées du journal et les audits existants. La synthèse d'éventuelles conversations Claude anciennes reste à effectuer à partir de leur contenu réel ; aucune mémoire de conversation n'a été importée ni présentée comme vérifiée ici.

## 18 décembre 2026 — Documentation · Guides techniques modulaires (brouillon)

Dot (ChatGPT) · `docs/guides-techniques-modulaires-20261218` · base [1e026a8](https://github.com/aqmtsoudage/Destruction-Fury/commit/1e026a89db317816aa4a9292a953cff4c17b30cf) · documentation uniquement

- **Avant :** AGENTS.md (22410 caractères) et tools/blender/PROMPTS.md (47334 caractères) regroupaient les règles communes et tous les domaines techniques. Les agents pouvaient charger des consignes étrangères à leur mission.
- **Après :** AGENTS.md (8510 caractères) conserve les règles absolues et de journalisation, avec un parcours obligatoire de passation/validation et un index de lecture ciblée. Les sections techniques d'origine sont déplacées dans `guides/agents/`. PROMPTS.md devient un index vers `tools/blender/prompts/` et le guide des dégâts in-game. Les titres historiques restent repérables ; README.md, CLAUDE.md et le README Blender pointent vers ces règles communes.
- **Conservation :** les 14 sections numérotées d'AGENTS.md et le bloc commun et les 14 modules spécialisés de PROMPTS.md sont tous couverts, avec le module de modélisation réparti en introduction, exemples et protocole. Comparaison exacte des blocs transférés, hors trois anciennes mentions numériques corrigées : 18 véhicules (rendu / dégâts) et 24 véhicules (empaquetage). 30 identifiants concordent dans les données Godot, Web et la configuration par défaut de pack_veh.py. Aucun changement de seuil, commande, réglage, exemple, méthode ou exigence de test. L'ancien contenu reste dans le commit de départ.
- **Vérification :** contrôle documentaire des blocs et des liens avant publication ; aucune modification du code, des assets, du gameplay, des catégories, des proportions ou des réglages. Aucun test de rendu ou de performance du jeu exécuté pour cette migration documentaire. La qualité réelle du jeu reste à tester sur les appareils cibles.
- **Reprise :** PR brouillon, pas de fusion sans validation du propriétaire. La prochaine mission devra appliquer les guides concernés et vérifier les résultats visuels et techniques (pas de régression de qualité ou de performances). Refonte des catégories et équilibrage : chantier indépendant, non réalisé.

## 18 décembre 2026 — Documentation · Sauvegarde des originaux avant modularisation

Dot (ChatGPT) · PR #100 (brouillon) · base originale [1e026a8](https://github.com/aqmtsoudage/Destruction-Fury/commit/1e026a89db317816aa4a9292a953cff4c17b30cf)

- À la demande du propriétaire, conservation intégrale des six fichiers Markdown préexistants dans [archive/2026-12-18-pre-modularisation/](archive/2026-12-18-pre-modularisation/) : AGENTS.md, README.md, log.md, CLAUDE.md, tools/blender/PROMPTS.md et tools/blender/README.md. Les copies reprennent les blobs Git d'origine sans réécriture, y compris les anciennes indications devenues obsolètes.
- [archive/README.md](archive/README.md) indique la provenance et les empreintes des fichiers. Les copies sont historiques et ne remplacent pas les consignes actives ; aucun changement de code ni de ressources du jeu. La PR demeure en brouillon.

## 18 décembre 2026 — Ressources · Paquets individuels des véhicules

Dot (ChatGPT) · `perf/paquets-ressources-individuels` · base [08b9784](https://github.com/aqmtsoudage/Destruction-Fury/commit/08b978417d4f45a410a33f5584930bff23499d19) · Web et chaîne de production Godot

- **Avant.** Deux agrégats JSON/base64 (`docs/veh/cars.json` : 14 228 750 octets, `cars_xq.json` : 54 374 694 octets). Une seule retouche réécrivait un paquet regroupant les 30 véhicules. Les terrains Godot `.tres`, textures de sol et aperçus sont déjà par arène ; les arènes Web sont générées procéduralement, les atlas communs restent mutualisés pour ne pas dégrader le rendu.
- **`tools/dfv_package.py` / `pack_veh.py`** — Encodage et migration DFV1 gzip par identifiant et qualité, sans modifier la géométrie ni les données hors décalage d'en-tête absolu. `IDS=<id>` et `DF_VEH=docs/veh/std` ou `docs/veh/xq` ne régénèrent que le véhicule concerné. Les index JSON contiennent uniquement la liste d'identifiants. Suppression des deux anciens agrégats de l'arbre courant, sans supprimer leur historique. Les 60 nouveaux paquets (Standard et xHigh) totalisent 51 523 013 octets contre 68 603 444 (−24,9 % hors deux petits index) ; maximum 2 364 880 octets (2,26 Mio), contre 51,86 Mio pour l'ancien agrégat xHigh.
- **`docs/index.html`, `loadVehicle` / `VEHP`** — Chargement asynchrone des paquets binaires avec six requêtes concurrentes maximum, décompression gzip puis modèle DFV1 identique ; pas de base64. Les 30 modèles du niveau adapté restent prêts avant le préchauffage, construction des voitures synchrone conservée ; xHigh absent repli Standard pour l'ID concerné, sur mobile uniquement Standard. Aucun changement de shader, de modèle, d'échelle, d'arène, de gameplay ou de réglage. Le chargement à la demande par match est un chantier distinct ; ne pas revendiquer des gains de FPS ou de temps réel de chargement non mesurés.
- **`tools/dfv_to_glb.py`, `load_dfv`, `iter_dfv`, `main`** — Lecture d'un répertoire de qualité ou d'un fichier individuel ; anciennes archives JSON encore lisibles pour migration. `IDS` conserve les 29 autres fiches de métadonnées existantes ; les fichiers .glb actuels ne sont pas modifiés. **`tools/blender/add_hid.py`** — remplacement des seuls groupes hid d'un paquet individuel, géométrie non-hid identique et pas d'accumulation des anciens blocs inutilisés ; sans export de l'ID, ne change rien.
- **Consignes** — AGENTS.md et guides architecture, véhicules, performances, arènes ; modules modélisation, recouvrement et README Blender : indépendant par modèle, qualité et arène, sans sacrifier les atlas partagés importants pour les appels de dessin. Une correction de modèle ne doit pas régénérer les autres. Archives historiques inchangées.
- **Tests exécutés** — `python3 tools/test_dfv_packages.py <ancien std> <ancien xq>` : les 60 en-têtes (hors décalage absolu b) et 60 blocs binaires hérités sont strictement identiques, alignements vérifiés ; réexport ciblé et remplacement hid idempotents, géométrie non-hid et autre paquet intacts. Conversions comparées ancien/nouveau : rc, jp et tr en Standard et xHigh, six GLB et métadonnées identiques octet pour octet ; conversion rc ciblée conserve les 29 autres fiches. `node tools/test_web_vehicle_packages.js` : chargeur réel isolé, 30 IDs dans chaque configuration Standard / xHigh bureau / mobile, repli Standard d'un xHigh absent vérifié et limite six requêtes. `node --check` sur les scripts HTML : OK ; Python compilé.
- **Limites / reprise** — Essai du jeu complet Chromium bloqué : binaire navigateur absent, installation Playwright rejetée HTTP 403 et navigateur cloud non connecté au serveur de test local. Aucun rendu ni mesure FPS/temps de menu sur navigateur réel ou Safari iOS n'est déclaré validé. Vérifier la PR en environnement navigateur, même scène et qualité à froid/chaud, puis première course, changement de modèle, revanche et xHigh, avant fusion. Les autres ressources volumineuses doivent suivre le principe sans fractionner arbitrairement les ressources réellement communes. Pas de réécriture de l'historique Git.

## 18 décembre 2026 — Documentation · Sauvegarde avant la PR #101

Dot (ChatGPT) · `perf/paquets-ressources-individuels` · référence originale [08b9784](https://github.com/aqmtsoudage/Destruction-Fury/commit/08b978417d4f45a410a33f5584930bff23499d19)

- À la demande du propriétaire, les neuf fichiers Markdown modifiés par la PR sont sauvegardés dans [archive/2026-12-18-pre-paquets-individuels/](archive/2026-12-18-pre-paquets-individuels/), dans leur arborescence d'origine, par réutilisation des blobs Git originaux sans réécriture. La liste et les empreintes sont dans [archive/README.md](archive/README.md).
- Ces copies sont historiques et ne doivent jamais être appliquées comme instructions courantes. Les anciens scripts et paquets lourds restent disponibles dans l'historique Git ; ils ne sont pas dupliqués. Aucun changement de code ni de ressources dans ce commit documentaire. La PR reste en brouillon, test du jeu complet toujours à effectuer.

## 18 décembre 2026 — Ressources · Contrôle navigateur avant fusion PR #101

Dot (ChatGPT) · suite de `perf/paquets-ressources-individuels` · PR #101, révision contrôlée avant ajustement `717bd62`.

- **Correction ciblée `docs/index.html` / `VEHP`** : démarrer les six requêtes dès que `TYPES`/`VSC` sont définis, sans attendre la fin de l'initialisation synchrone. Ne change ni les paquets ni les règles de sélection. `tools/test_web_vehicle_packages.js` extrait désormais le chargeur à ce nouvel emplacement ; les quatre scénarios et la syntaxe JS sont repassés avec succès.
- **Vrai navigateur** : Chrome for Testing headless 151.0.7922.34, SwiftShader logiciel (pas de GPU matériel), fenêtre 720 × 405, serveur HTTP local. Trois.js r128 local, polices distantes volontairement bloquées. Parcours UI : Jouer → Stade → véhicules/Voitures → Comette 611 → Suivant → Entrer dans l'arène. Huit véhicules au décompte puis état `play`, joueur rc, sans erreur JavaScript ni requête de modèle en échec. Validé avant et après l'ajustement, ainsi que sur la référence ancienne. Chargement xHigh bureau (mat=3, autres réglages réduits) : 30 modèles, 31 réponses HTTP 200 incluant le cockpit, aucun repli Standard, aucune erreur JavaScript ; vérifié avant et après l'ajustement. Low mobile simulé : 30 paquets Standard ; neuf archives toujours identiques.
- **Temps du jeu complet** (un passage à froid par version, rendu logiciel, non comparable à un iPhone réel) : ancienne référence, paquets prêts 18,67 s, menu 52,82 s ; première version modulaire 24,85 s / 62,34 s ; après départ anticipé 23,08 s / 65,65 s. Démarrage complet plus long dans ces passages ; on ne déclare pas de gain global ni de gain de FPS. Les charges de rendu et de compilation des shaders varient et ne sont pas isolées dans ces chiffres.
- **Mesure isolée du chargeur réel dans Chromium** (sans rendu ni préchauffage, cache désactivé, même serveur et modèles) : trois passages locaux alternés, médianes 410 ms ancien contre 244 ms nouveau (−40,5 %). Deux passages alternés avec réseau simulé 10 Mbit/s et 40 ms de latence : 12,003 s ancien contre 8,646 s nouveau (−28 %). Résultats distincts des temps du jeu complet ; ceci valide l'optimisation du transfert/décodage avec les mêmes 30 modèles.
- **Reproduction** : `python3 tools/test_web_browser.py new 0 full`, `python3 tools/test_web_browser.py new 3`, `python3 tools/test_web_browser.py old 0 full`, `python3 tools/test_web_package_speed.py` ; voir les en-têtes pour préparer Chromium, Three.js et les fichiers de la référence `08b9784`. La batterie Node/Python du commit précédent reste disponible. Les paquets et anciens fichiers archivés n'ont pas changé.
- **Limites / reprise** : Safari iOS sur appareil réel, xHigh en course complète, autres arènes et modes, et mesures GPU/FPS non validés ici. La décompression gzip requiert `DecompressionStream` comme auparavant (anciens agrégats gzippés) ; ne pas assimiler la simulation mobile Chromium à Safari. Le gain de poids/transfert est établi et le parcours de jeu contrôlé ; mesurer le menu sur appareils cibles, puis étudier si nécessaire le chargement à la demande en fonction du match. Aucun changement de modèle, d'équilibrage ou de rendu.

## 18 décembre 2026 — Audit High et xHigh après la PR 101

Codex · `docs/audit-high-xhigh-apres-101` · base `a19dd1e` · documentation seule, aucun changement de code ni de ressources du jeu. L’état d’intégration de la PR est consultable dans [GitHub](https://github.com/aqmtsoudage/Destruction-Fury/pulls?q=is%3Apr+head%3Adocs/audit-high-xhigh-apres-101).

- **Reprise.** [Audit illustré](audit.md) et trois planches dans `guides/audit-101/`. Conserver les 24 départs Godot de `020dae1` et les interventions 01 à 03. Les scripts, scènes, shaders et modèles Godot n’ont pas changé. Les anciennes captures temporaires ne sont plus disponibles. Ne pas réutiliser les anciens chronos web pour le chargeur DFV individuel.
- **Contrôles nouveaux.** Godot 4.7 après import, Compatibility 960 × 540, huit véhicules, City Fury High et xHigh sous la pluie de nuit, choc coin sur x4 et diagnostic cockpit sur rc au Stade. Aucune erreur de script dans ces exécutions après import. Web Chromium 131 SwiftShader 720 × 405, serveur HTTP local de docs, préréglages complets 2 et 3, Stade et rc. Les quatre départs Fury/Nawak et les deux relances Nawak atteignent le jeu actif. 31 réponses HTTP réussies par qualité. Protocole, mesures et limites dans l’audit. Carrosserie web Fury générée par code, comportement antérieur à la PR 101.
- **Prochaine action proposée.** En vue 3 sur rc, isoler les maillages qui coupent la ligne de vue entre l’œil et le pare-brise. Masquer les seules doublures n’a pas suffi. Relance audio et palette des sièges à traiter séparément. Points 4 à 6 non engagés. Aucune validation de FPS sur GPU physique ni sur Safari iOS.

## 19 décembre 2026 — Audit, priorité 2 · Audio des revanches

Codex · `fix/godot-audio-revanche` · base `0d59c03` · Godot uniquement.

- **Avant.** L'autoload Sound survit au rechargement de Main ; ses lecteurs pouvaient conserver une référence à un véhicule libéré, notamment après le lance-flammes Nawak, puis échouer sur la conversion typée en Node3D/Car.
- **`scripts/core/sound.gd`** — `match_end(stop_music)` arrête les sons ponctuels 2D et 3D, vide les suivis, libère les voix moteur et réinitialise les compteurs transitoires. La musique peut continuer pendant la revanche ; retour au menu inchangé. `_process`, `_update_loops` et `_update_engines` vérifient la validité et la présence dans l'arbre avant conversion ou accès aux références ; les lecteurs orphelins sont arrêtés.
- **`scripts/main.gd`** — `_exit_tree` déclenche le nettoyage audio à chaque sortie de scène sans couper systématiquement la musique.
- **`tools/regression/replay_audio.gd`** — test reproductible après import : `godot --headless --path . --fixed-fps 60 --script tools/regression/replay_audio.gd -- 2` et `-- 3`. Stade, Nawak, 8 véhicules, 3 manches dont 2 revanches, lance-flammes actif pendant 60 pas à chaque manche. En Godot 4.7 Linux headless : 3 activations de suivi et 2 vidages vérifiés dans chaque qualité ; REPLAY AUDIO OK, aucune SCRIPT ERROR. En High un avertissement de fuite ObjectDB et une erreur de ressources encore utilisées à l'arrêt du processus subsistent ; pas de diagnostic attribuant ces messages à l'audio. En xHigh pas de message de ce type sur ce passage. Les tests ont été exécutés dans une copie de travail contenant aussi les corrections cockpit et sièges en cours.
- **Limites.** Pas de casque/écoute réelle, pas de test multijoueur ni GPU physique. Aucun changement de sons sources, de règles, de véhicules ou de version web.

## 19 décembre 2026 — Audit, priorité 3 · Palette des sièges

Codex · `fix/godot-tribunes-casse-parking` · base `f24919e` (PR 103) · Godot uniquement.

- **Avant.** `_build_seats` indexait un tableau de cinq palettes avec le numéro d'arène ; Casse auto (5) et Parking (6) provoquaient une erreur d'index et interrompaient la construction des sièges.
- **`scripts/arena/arena_decor.gd`** — `_build_seats` choisit une palette par identifiant Arena plutôt que par position. Les cinq palettes existantes restent identiques. Casse reçoit deux tons de gris-brun terne ; Parking deux tons de bleu-gris. Repli sûr sur Stade. Le nœud MultiMesh des sièges est nommé `Sieges` pour permettre le contrôle automatique. Aucune modification du nombre d'instances, du maillage de siège, des règles de placement ni des paramètres graphiques.
- **`tools/regression/arena_seats.gd`** — `godot --headless --path . --script tools/regression/arena_seats.gd`. Godot 4.7 Linux : 16 vérifications (8 arènes × Low/xHigh), Casse 10 016 sièges et Parking 10 609 dans chaque qualité ; City et Champ de maïs restent sans sièges ; palettes des autres arènes conservées, aucune SCRIPT ERROR. Un avertissement ObjectDB à la fermeture. En High et xHigh, lors de trois manches Nawak à Casse : 10 016 sièges, avec le test de revanche en développement.
- **Rendu réel** : [captures de poursuite](guides/audit-corrections/tribunes.jpg), Casse Low / jour / Nawak et Parking xHigh / nuit / Fury, Godot 4.7 Compatibility 960 × 540, 8 véhicules, Mesa llvmpipe. Les vues aériennes de départ ont également été tentées : la caméra croise le toit à cette position, masquant une partie de la piste ; elles ne valident pas visuellement les sièges et ne sont pas incluses. La palette n'est pas une modification web.
- **Limites / coût.** Le dessin des sièges manquants ajoute la charge de leur MultiMesh prévue par le jeu, selon la qualité. Aucun gain FPS revendiqué ; mesures GPU physique et vérification de toutes les positions en vue aérienne à faire. Aucun changement de gameplay. Tests sur la copie de travail contenant aussi la correction cockpit en cours.

## 19 décembre 2026 — Audit, priorité 1 · Visibilité du cockpit

Codex · `fix/godot-cockpit-pare-brise` · base `aca6b4a` (PR 104) · Godot uniquement.

- **Cause vérifiée.** Sur 29 des 30 modèles, le vitrage avant est un décor opaque posé sur la coque (groupe `static__static__glass`), elle-même pleine. Sur rc, un rayon depuis l'œil traversait successivement la peinture, le décor sombre et le verre. Masquer uniquement le kit cockpit ou la vitre intérieure ne rendait donc pas la piste visible. Le modèle wg a déjà un groupe de vitrage séparé déformable. Les trois barres sur la vue Fury proviennent bien de la grille de protection générée dans `mode_kit.gd` ; elle reste en place.
- **`scripts/vehicle/car_cockpit.gd`** — `_window` extrait les faces de vitrage avant du GLB de la qualité chargée, projette leur profondeur dans une image RF 256 × 256 et garde la composante connexe traversée par le regard. Le filtre de profondeur limite la découpe à la proximité du verre (10 cm). Masques, mesures, arceaux et ciel de toit mis en cache selon le modèle/la qualité. `_fit` mesure la partie continue du pare-brise devant le conducteur et adapte l'œil, les repères du tableau de bord et des montants ; `eye` propose aussi les mesures historiques pour les dégâts. `_ready` ajuste le rétroviseur à l'ouverture, `_cage` relève légèrement son attache avant, `_headliner` conserve un ciel non découpé. `_line_body` et `_set_window` associent le masque aux matériaux propres au véhicule et à la doublure du vitrage fixe. `set_shown` n'active la découpe qu'en vue 3 sur la voiture suivie et la désactive en repassant en poursuite. Les autres voitures conservent leur aspect extérieur. Aucun GLB, aucune texture source modifiés.
- **`scripts/vehicle/car_damage.gd`** — `setup` identifie les matériaux du vitrage fixe via une métadonnée ; `_setup_crush` utilise explicitement l'œil historique pour conserver à l'identique la limite de déformation du toit indépendamment du nouveau cadrage.
- **`shaders/cockpit_window.gdshaderinc`** — nouveau masque profondeur, rectangle et paramètre désactivé par défaut. **`car_paint.gdshader`, `car_part.gdshader`** : écartent les fragments de tôle et de garniture dans l'ouverture en vue 3, à partir de leur position d'origine. **`cockpit_liner.gdshader`**, **`cockpit_glass.gdshaderinc`** : ouverture correspondante dans la doublure, rendu du verre intérieur uniquement sur le pare-brise fixe sélectionné. Les shaders de déformation existants restent en place, pas de paramètres d'instance ajoutés.
- **Tests.** Import final Godot 4.7 Linux, aucune erreur de script. `godot --headless --path . --script tools/regression/cockpit_fit.gd` : 60 contrôles High/xHigh, 58 ouvertures et 2 cas wg natifs, COCKPIT FIT OK. `godot --headless --path . --fixed-fps 60 --script tools/regression/cockpit_match.gd -- 2 rc 5 nawak`, puis `-- 3 x4 7 fury` et `-- 0 wg 0 nawak` (8 voitures, graine après changement de scène 4242, conduite 45 pas et retour en poursuite 45 pas) : COCKPIT MATCH OK dans chaque cas ; vérification que les matériaux des adversaires ne sont jamais découpés et que la découpe est désactivée en poursuite. Des avertissements ObjectDB/ressources encore utilisées existent à la sortie High/Low. Un essai Fury non ensemencé a rencontré le défaut séparé ci-dessous.
- **Contrôle réel en jeu** : [avant/après City](guides/audit-corrections/cockpit-avant-apres.jpg) et [autres véhicules](guides/audit-corrections/cockpit-modeles.jpg), Godot 4.7 Compatibility Mesa llvmpipe 960 × 540. Comette rc High Stade Classique (90 pas), rc et cy High Casse Nawak, x4 xHigh City Fury pluie/nuit, tr xHigh Champ de maïs Fury jour, wg Low Stade Nawak. La piste est visible dans les vues corrigées ; le retour en poursuite rétablit la coque. Le vitrage wg natif conserve le comportement antérieur. Les captures sont de vrais rendus du jeu, pas des illustrations générées. La comparaison City utilise les deux corrections son/sièges des deux côtés et les seuls scripts/shaders cockpit de la base avant/après, même graine de départ (4242 après scene_changed), 8 voitures, 45 pas en accélération, interface masquée.
- **Charge de rendu City xHigh** (une image par vue, OpenGL logiciel, compteurs Godot incluant les passes) : cockpit avant 551 appels / 3 696 994 primitives, après 545 / 3 746 110 ; poursuite avant 543 / 4 792 600, après 543 / 4 792 612. Les différences de visibilité de la scène en cockpit empêchent d'attribuer le delta de primitives au shader seul. Poursuite pratiquement identique sur ce passage. Le masque RF représente 256 Kio par modèle/qualité préparés ; le test de 60 mesures plus les repères a pris en moyenne ~125 ms par cas (maximum 246 ms, environnement headless avec traitements concurrents), ce n'est pas un temps de frame. Aucun gain FPS ni mesure de coût GPU réel revendiqués.
- **Limites / reprise.** La découpe traite le pare-brise avant, pas la transparence des vitres latérales ni arrière. Montants, toit, grille Fury et certains équipements réduisent encore naturellement le champ ; des contours irréguliers restent selon le modèle. Vérification visuelle de 5 modèles, contrôle géométrique des 30, pas de validation exhaustive de conduite ni de collisions en cockpit, pas de validation GPU physique / renderer Mobile / Safari iOS / multijoueur. La vue aérienne au départ des arènes à toit a aussi montré une obstruction par le toit dans les positions essayées.
- **Nouveau défaut Fury, hors des trois actions demandées.** Une manche avec tirage non contrôlé des adversaires a signalé `Invalid call. Nonexistent 'float' constructor` dans `mode_kit.gd:249`, puis `ram` absent dans `build_fury`. Le modèle tw (dépanneuse Effe-560) contient `"hood": [null, 3.4499999999999997]` dans `assets/vehicles/vehicles_meta.gd` ; la condition `m.get("hood") != null` ne vérifie pas les deux composantes avant leur conversion. À traiter dans une PR séparée avec test des 30 kits Fury ; aucun changement de ce générateur ou des métadonnées dans la présente PR. Interventions initiales 4 à 6 non engagées.

## 19 décembre 2026 — Fury · Ancrage incomplet du capot Effe-560

Codex · `fix/godot-fury-capot-incomplet` · base `9258ebeed` (PR 103, 104 et 105 fusionnées) · Godot uniquement.

- **Cause reproduite.** `tw` a un ancrage `hood: [null, 3.45]` : le rayon de mesure de l'export Blender peut ne pas rencontrer la carrosserie. Le test ciblé sur la base reproduit 4 SCRIPT ERROR (conversion de null dans ModeKit, dictionnaire sans ram, crâne et prise d'air du garage). Le bélier, les blindages et les sorties d'échappement ne sont pas montés. Les métadonnées et GLB générés ne sont pas modifiés.
- **`scripts/data/vehicle_types.gd` — `hood_anchor`** : accepte exactement deux nombres finis ; sinon tableau vide. **`scripts/vehicle/mode_kit.gd` — `_meshes`** : saute uniquement le compresseur sans ancrage mesuré, met le kit complet restant en cache. Pas de hauteur inventée. **`scripts/vehicle/shop_kit.gd` — `build`** : même contrôle pour la prise d'air et le crâne (repli existant sur le toit). Les seuils de pièces, collision et paramètres de gameplay restent intacts ; aucun changement web (Fury web procédural).
- **Tests après import réel** : Godot 4.8 stable Linux headless, import incrémental sans SCRIPT ERROR (premier import : erreurs transitoires sur deux textures non encore importées, comme dans l'audit). `godot --headless --path . --script tools/regression/fury_kits.gd -- 2` et `-- 3` : 30/30 à chaque qualité, 24 compresseurs valides à chaque qualité, bélier avec collision, deux blindages, deux échappements, réutilisation cache, crâne/prise d'air, yeux Nawak, masse et PV initiaux ; 12 cas d'ancrages valides/invalides testés par passage. FURY KITS OK, zéro SCRIPT ERROR. Avant correction : ciblage `-- 2 tw` reproduit le défaut, FURY KITS FAIL (5 contrôles).
- **Départs** : `godot --headless --path . --fixed-fps 60 --script tools/regression/fury_match.gd -- 2 fury` puis `3 fury`, `2 nawak`, `3 nawak`, `2 classic`. 5/5 jeu actif avec huit véhicules, départ de tw, 120 pas d'accélération : Fury 14,13 m aux deux qualités ; Nawak 15,28 m aux deux ; Classique High 14,13 m. Lance-flammes activé en Nawak. Aucun SCRIPT ERROR. Les tests existants `arena_seats.gd` (16 cas), `cockpit_fit.gd` (60 cas), `replay_audio.gd -- 2` et `-- 3` (3 manches chacune), `cockpit_match.gd -- 3 x4 7 fury` et `-- 2 rc 5 nawak` passent également. Des avertissements ObjectDB et ressources encore utilisées à la fermeture subsistent sur certaines exécutions, comme antérieurement.
- **Capture réelle** : [Effe-560 Fury en High au Stade](guides/audit-corrections/fury-effe-560.jpg), Godot 4.8 Compatibility Mesa llvmpipe 960 × 540, huit véhicules, pluie, caméra de contrôle avant après 120 pas. Commande de départ ci-dessus avec affichage, `--rendering-method gl_compatibility --audio-driver Dummy --fixed-fps 60 --resolution 960x540` et troisième argument PNG ; les dessins intermédiaires sont désactivés dans cette option du banc. Le bélier et le blindage réapparaissent. Ce n'est pas une mesure de FPS, ni un rendu avant/après identique.
- **Limites / reprise** : pas de GPU physique, de validation Godot Mobile, de manche entière, ni de multijoueur ; la prise d'air/compresseur restent volontairement absents sur tw tant que l'ancrage exporté n'est pas mesuré. Les résultats des PR 103 à 105 sont conservés. Une fois cette PR intégrée, reprendre le point 4 de l'audit, en mesurant séparément les maillages éloignés avant toute généralisation aux véhicules, puis matériaux et dégâts.

## 19 décembre 2026 — Audit, intervention 4 · LOD des pneus

Codex · `perf/vehicules-lod-audit` · base `5a1e9cd` (PR 106) · Godot et web.

- **Avant.** Pneus à profil détaillé de 32 secteurs Godot et web standard, 64 web xHigh, rendus à toute distance. Sur les modèles témoins, la silhouette lointaine occupe peu de pixels. Première optimisation ciblée sans décimer les carrosseries ni changer les dimensions, collisions, adhérence ou dégâts.
- **`scripts/vehicle/wheel_mesh.gd` — `parts`** : ajoute au maillage ArrayMesh un LOD natif Godot reprenant les mêmes sommets, normales, UV, tangentes avec 16 secteurs ; 832 → 416 triangles/pneu. Pas de nouvel objet de rendu ou de boucle GDScript par image. Seuil conservateur adapté au rayon du pneu. **`docs/index.html` — `Car`, `wheelLod`, `loop`, `tire`, `loseWheel`** : géométrie distante partagée par type, même attributs et deux indexations, 416 triangles au lieu de 832/1664 ; sélection par erreur de silhouette projetée (entrée < 0,20 pixel, sortie ≥ 0,30 pixel), retour au détail proche, pneus/roues arrachés rendus avec l'indexation complète. Physique inchangée. Un petit tampon d'indices supplémentaire par type ; pas de nouvelles textures.
- **Référence mesurée.** `tools/regression/vehicle_lod.gd` (Godot 4.8 Compatibility Mesa llvmpipe 960×540) et `tools/regression/vehicle_lod_web.py` (Chromium 131 SwiftShader / Three.js r128, 960×540, texture chargée, jeu servi localement). Banc réduit, véhicules réels ht, x4, tw, xHigh, caméra à 9 → 28 → 65 → 28 → 9 m, mêmes scènes, graine et éclairage avant/après pour chaque moteur. Godot, primitives/appels visibles à 65 m : ht 323294→321630 / 52→52 ; x4 412442→410778 / 57→57 ; tw 202972→200476 / 102→102. À 9 m, identiques (329220/68, 421210/85, 216356/120), retour à 9 m identique. À 28 m, diminution de 1664, 1664 et 2496 primitives. Web, triangles/appels à 65 m : ht 243792→238800 / 56→56 ; x4 255190→250198 / 65→65 ; tw 102670→95182 / 101→101. À 9 m, mêmes compteurs avant/après et au retour ; hystérésis observée sur tw au retour à 28 m. Les compteurs ne mesurent pas la cadence, ni la VRAM réelle. Les captures Godot à 9 m sont pixel-identiques et à 65 m diffèrent sur 24, 66 et 88 pixels/518400 ; les rendus web sont visuellement équivalents, avec de faibles écarts de rasterisation/chargement. [Comparaison Godot](guides/audit-corrections/lod-pneus-godot.jpg) et [web](guides/audit-corrections/lod-pneus-web.jpg) : vrais rendus des modèles du jeu, pas des captures de course complète.
- **Régressions.** Import final Godot sans SCRIPT ERROR. `godot --headless --path . --fixed-fps 60 --script tools/regression/wheel_damage.gd -- 0` puis `-- 3` : WHEEL DAMAGE OK deux fois, départ au Stade Fury, huit véhicules, contrôle de la crevaison, de l'arrachement de pneu et de roue, du maillage maintenu et des états de dégâts. Avertissements de ressources/ObjectDB à l'arrêt xHigh. Banc web xHigh et Low : 15 vues par qualité, retour du niveau proche et restitution de l'indexation complète en cas d'arrachement sur les trois voitures, ERRORS [] ; en Low 832→416 triangles/pneu, 3 véhicules également. `node tools/test_web_vehicle_packages.js` : 4 scénarios OK (Standard, xHigh bureau, mobile et repli Standard).
- **Lancement web xHigh supplémentaire** : `python3 tools/test_web_browser.py new 3 full` réel, 30 modèles chargés (31 requêtes HTTP), menu atteint à 92,69 s, départ Classique rc à huit voitures au décompte à 160,27 s, aucune erreur JavaScript au chargement ; jeu actif non confirmé pendant ce passage au rendu logiciel. Le contrôle ciblé des transitions et des dégâts des pneus reste positif dans les deux qualités. Le chronomètre n'est pas une comparaison FPS avant/après, les polices externes étaient volontairement bloquées.
- **Limites / reprise** : intervention partielle sur les index des pneus seulement, pas les carrosseries, jantes ni nouveaux niveaux de détail des GLB. Pas de mesure de cadence sur GPU réel, de mémoire GPU, de Safari iOS ni de Godot Mobile. La comparaison des matériaux du point 5 devra conserver un témoin avant/après sous éclairage harmonisé dans les trois moteurs avant d'étendre un changement à tous les modèles ; les dégâts du point 6 restent distincts.

## 19 décembre 2026 — Audit, intervention 4 · Validation du lancement web

Codex · `perf/vehicules-lod-audit` · après le commit LOD de la PR 107.

- **`tools/test_web_browser.py`** : option de banc `FURY_LOOP_ONE_FRAME=1`, conserve la page réelle, le chargement, le préchauffage, le décompte, la physique et les appels `wheelLod` de la boucle, ne supprime que les rendus intermédiaires de cette boucle ; dessine la première image du jeu actif. N'affecte pas la page publiée. Le passage continu initial a expiré après 180 s supplémentaires au décompte. Au lieu de prendre ce délai pour un défaut de jeu ou une mesure comparative, isolation du rendu continu, contrôle fonctionnel.
- **Résultats** : Chromium 131 SwiftShader xHigh, Stade Classique, rc, huit véhicules. Copie instrumentée initiale : 30 modèles, menu 39,44 s, course 42,00 s puis jeu actif (simT 4,0083 s) ; seconde exécution de `FURY_LOOP_ONE_FRAME=1 python3 tools/test_web_browser.py new 3 full` : 30 modèles/31 requêtes HTTP OK, menu 83,83 s, course 87,64 s, état play, simT 4,0583 s, ERRORS [] sur les deux passages. Appui sur flèche haut et vraie capture de la première image active ; la voiture est à 3 km/h sur la première capture. Polices externes bloquées volontairement ; les écarts de temps entre passages reflètent notamment les traitements concurrents et ne sont pas des gains de performances attribués au LOD. Le test continu à cadence matérielle reste à faire. Les contrôles ciblés LOD/dégâts et le lancement fonctionnel sont validés.

## 19 décembre 2026 — Audit, intervention 5 · Peinture Blender, véhicule témoin ht

Codex · `lookdev/blender-peinture-temoin` · base `d155e1b` (PR 107) · rendu d'essai Blender uniquement, pas de changement dans les deux jeux.

- **Avant.** `paint_mat` définit le relief de peinture par Noise Scale 900 en coordonnées générées et force 0,04, sans fixer Distance du Bump (1 m par défaut de Blender). Les reflets du vernis sont lisses tandis que le relief est appliqué au BSDF de base ; la taille du relief n'est pas exprimée en mètres. Les captures studio de ht montrent une granulation autour des reflets, à distinguer du bruit d'échantillonnage Cycles.
- **`tools/blender/blend_cars.py` — `paint_mat`, `build`** : variante pilote pour ht, rendus d'essai seulement (`not EXPORT`), texture procédurale en coordonnées objet, fréquence 650/m (ordre de grandeur 1,54 mm), distance 0,15 mm, force 0,18, normale également reliée à Coat Normal. La teinte, le métal, la rugosité, le vernis, le verre et les pneus restent inchangés ; aucun export ni matériau des 29 autres véhicules modifié. Pas de nouvelle texture. Ce n'est pas une amélioration annoncée du rendu en partie : les shaders et fichiers publiés sont rigoureusement hors du diff.
- **Rendus avant/après studio** : Blender 4.3.2 Linux Cycles CPU 4 threads, `DF_OUT=/tmp/… DF_TEX=$PWD/assets/textures SPP=40 RX=900 VIEWS=q,s,rq blender -b -t 4 -P tools/blender/blend_cars.py -- ht`, mêmes caméra/éclairage/échantillons. [Planches réelles](guides/audit-corrections/materiau-ht-blender.jpg). Les trois vues sont conservées et les reflets restent continus ; effet subtil. Indicateur image (pixels bleus ayant les quatre voisins, masque érodé de 2 px ; moyenne de l'écart absolu entre luminance moyenne RGB et moyenne des quatre voisins) q 2,742→2,634, s 2,718→2,645, rq 2,557→2,514 niveaux sur 255. Cela comprend le bruit de rendu et n'est pas une mesure physique de rugosité. Pic mémoire rapporté par Cycles 384,31→384,33 M ; temps de trois vues ~10,36/8,67/9,97 s → 11,37/10,14/10,49 s, traitements concurrents, pas de gain de durée revendiqué.
- **Comparaison témoin moteurs** : `tools/regression/material_witness_blender.py`, `material_witness.gd`, `material_witness_web.py` (bancs exécutés sous leurs noms de travail avant ajout, mêmes instructions de rendu ; scripts Python compilés). 3 vues q/s/rq dans Blender avant/après, Godot 4.8 Compatibility Mesa llvmpipe Low/xHigh et web Chromium 131 SwiftShader Low/xHigh, 960×540, Golfe R33 ht, lumière directionnelle de même orientation nominale, énergie 1,5, ambiance blanche 0,8 et base linéaire (0,02, 0,07, 0,34). [Planche témoin](guides/audit-corrections/materiau-ht-temoin-moteurs.jpg). Le sol, la photométrie, le cadrage apparent, les livrées web et les modèles d'illumination/reflets sont différents : ce n'est pas une calibration colorimétrique inter-moteurs. Godot MATERIAL WITNESS OK aux deux qualités ; web ERRORS [] aux deux qualités. Les vitres et pneus sont conservés à l'identique dans la source ; comparaison réelle visuelle, pas de modification de shaders runtime ni mesure VRAM. Pas d'extension de la variante aux autres voitures.
- **Export témoin isolé** : `EXPORT=1 XQ=0/1 AOK=4 DF_VEXP=/tmp/… DF_TEX=$PWD/assets/textures blender -b -t 4 -P tools/blender/blend_cars.py -- ht` (AO test réduit, pas d'assets de production). Standard `.json` et `.bin` identiques (43 groupes, 19 392 sommets, 25 470 triangles, 335 784 octets). xHigh quatre exports de comparaison, JSON identiques ; 43 groupes, 114 368 sommets, 208 294 triangles, 2 990 408 octets. L'ordre des indices et des sommets change seulement dans le groupe intérieur `helmet` (1137 puis 1082 octets selon essai) ; comparaison canonique de multiensembles des sommets position/normale/AO et des triangles orientés (permutation cyclique) : identiques dans les quatre exports, aucune différence géométrique ou de matériau. Aucun GLB, DFV, texture, métadonnée ou fichier runtime commité.
- **Limites / reprise** : amélioration expérimentale de l'aperçu Blender sur le seul témoin ; pas de généralisation, de correction du rendu des vitres ou pneus, de comparaison à ciel du jeu photométriquement identique, de test sur Blender 5.3, de gain FPS ou de mesure GPU physique. Le reste de l'intervention 5 nécessite une calibration lumière/ciel et des essais en jeu avant modification des matériaux runtime. L'intervention 6 reste à traiter indépendamment, sans toucher aux seuils d'équilibrage.

## 19 décembre 2026 — Audit, intervention 6 · Fiabilisation des bancs de dégâts

Codex · `test/degats-qualite-web` · base `e090fdb` (PR 108) · tests Godot et web uniquement.

- **Cause reproduite** : `tools/damage_test/web_test.js` stockait systématiquement `mat: 0`, même avec `q=3`. Le test de contrôle instrumenté sur la base confirme « demandé 3, actuel 0, xq false » puis échec volontaire ; les anciennes planches web étiquetées xHigh ne prouvent donc pas l'utilisation des matériaux xHigh. Le test débutait aussi sans s'assurer que les 30 paquets étaient chargés.
- **`tools/damage_test/web_test.js`** : `mat:q`, contrôle réel `QL`, `XQ` et 30 modèles après `VEHP` et `CKP`, échec si qualité, modèles ou erreurs JS non conformes ; option `browser=` pour utiliser Chromium réellement installé. `oneframe=1` isole le banc du préchauffage menu, garde la simulation et les appels de LOD et dessine effectivement chaque pose après le choc, capture directement le canevas PNG à sa taille native (576×360 pour `res:60`, au lieu d'une capture de page redimensionnée 960×600). Les deux modes conservent les mêmes chocs et réglages de simulation. Une première tentative xHigh avec screenshot Playwright avait expiré après le dessin ; le canevas direct et la suppression du préchauffage concurrent ont permis les passages complets. Compteurs de dessin et triangles ajoutés après la capture. L'option `oneframe=1` est incompatible avec `fps=1` (test négatif : sortie 1).
- **`tools/damage_test/damage_test.gd`** : vérifie la qualité du moteur ; mode `oneframe=1` garde les pas du test, désactive les dessins intermédiaires, réactive trois images de rendu avant chaque capture, vérifie l'écriture du PNG et relève les compteurs d'appels et primitives visibles. Refuse `fps=1` en même temps (test négatif réel : sortie 1, avertissement ObjectDB à l'arrêt). Aucune modification du scénario de choc, des masses/PV/seuils/Dent, du jeu publié ni de ses shaders.
- **Contrôle réel Godot 4.8 Compatibility Mesa llvmpipe 960×600**, `--fixed-fps 60 --rendering-method gl_compatibility --audio-driver Dummy res://tools/damage_test/damage_test.tscn -- out=/tmp/… q=0/3 ids=ht,cy,jp shocks=avant,gros,roue oneframe=1` puis `shocks=arriere,cote,coin,tonneau` : 21/21 captures valides par qualité, 42 images au total, sorties 0, zéro SCRIPT ERROR. Nouveau passage `shocks=gros` sur les trois voitures dans les deux qualités avec compteurs et contrôle PNG final : 6/6, sorties 0. Import Godot final sortie 0 sans SCRIPT ERROR. Avertissement VSync du pilote de rendu logiciel.
- **Contrôle réel web**, Chromium 131 SwiftShader / Three.js r128, `node tools/damage_test/web_test.js out=/tmp/… q=0/3 ids=ht,cy,jp shocks=avant,arriere,cote,coin,tonneau,gros,roue three=/tmp/furycheck/three.min.js browser=/tmp/furycheck/chrome-headless-shell-linux64/chrome-headless-shell oneframe=1` : QL=0/XQ=false et QL=3/XQ=true, 30 modèles aux deux qualités ; 21/21 captures PNG valides à chaque qualité, sorties 0, aucune pageerror. Un premier passage Low de 9 captures et le passage supplémentaire xHigh des 12 autres chocs ont également réussi ; premier passage xHigh interrompu par timeout de screenshot, consigné ci-dessus. Les polices externes sont bloquées et les autres options (res 60, sh 1, etc.) restent fixées comme avant : comparaison de qualité des matériaux/maillages, pas un comparatif exhaustif des préréglages.
- **Références réelles** : [tonneau](guides/audit-corrections/degats-reference-tonneau.jpg) et [frontal lourd](guides/audit-corrections/degats-reference-frontal.jpg), trois voitures × deux qualités × deux moteurs. Compteurs, scène du Stade avec un véhicule après le choc frontal lourd, appels/primitives visibles Godot : ht 159/437030 Low et 189/1017012 xHigh ; cy 177/462012 et 209/1138657 ; jp 172/424320 et 209/913237. Appels/triangles web : ht 110/266690 et 137/489928 ; cy 110/275675 et 136/443782 ; jp 105/260082 et 128/379174. Comptages de la scène entière, pas des FPS ou une comparaison directe des moteurs (résolutions, passes, météo et état des débris différents). Ces captures ne représentent pas un avant/après de la logique des dégâts : elles établissent une vraie référence de travail.
- **Constat et limites** : après tonneau, on observe des plages bleues/claires irrégulières dans le contour des pare-brises déjà enfoncés sur les témoins, dans les deux moteurs, en Low comme en xHigh. La transition sur les vitres fixes et la relation maillage peinture/vitrage méritent une investigation séparée ; ce test ne suffit pas à attribuer formellement la cause. Les chocs sont injectés selon le banc existant (PV remis à 100 pour isoler l'aspect), pas une manche entière. Pas de changement de gameplay, pas de mesure FPS à huit véhicules abîmés avant/après (aucune optimisation runtime dans cette PR), ni de test GPU physique, Godot Mobile ou iOS. Le point 6 est engagé par la correction et la validation de la référence, l'affinement runtime doit encore être validé séparément.

## 19 décembre 2026 — Dégâts Godot · Fils des blocs optiques

Codex · `fix/fils-phares` · base `446688e` (PR 109) · défaut découvert pendant les mesures de tonneau du point 6.

- Sur la base, 33 erreurs « Trying to assign invalid previously freed instance » dans `CarDamage._wires_upd` pendant un essai à huit voitures très abîmées. Après disparition du support, l’affectation de la référence à une variable typée échouait avant le contrôle de validité.
- `scripts/vehicle/car_damage.gd`, `_wires_upd` vérifie le logement, le bloc et les brins avant affectation. Un bloc absent laisse les fils pendre. Un logement disparu entraîne la suppression des brins restants et de la liste à animer. Aucun changement de seuil, de physique ou de matériau. Le problème de références Godot libérées ne concerne pas Three.js.
- `godot --headless --script tools/regression/light_wires.gd` (nouveau test, fonction `run`) retire successivement la lentille, un fil et le support, puis rappelle la mise à jour. Échec sur la base, succès après correction sans erreur de script. L’essai initial dans la seconde copie sans métadonnées d’import a été écarté et repris avec les ressources importées.
- Godot 4.8 Compatibility Mesa llvmpipe, `res://tools/damage_test/damage_test.tscn -- ids=ht,cy,jp shocks=phare oneframe=1` avec `q=0` puis `q=3`, six captures réussies sans erreur de script. Banc temporaire dérivé de `_fps_run`, huit voitures, 14 impacts puis tonneau chacune, Low 480×300, cinq images de chauffe et vingt chronométrées, 0,98 i/s après correction sans erreur de script. Les essais avant avec erreurs sont impropres à une comparaison de vitesse. Rendu logiciel sous charge, aucune mesure matérielle. Reprise avec le contrôle des vitrages sur ce correctif.

## 19 décembre 2026 — Audit 6 · Pare-brises en tonneau, Godot et web

Codex · `fix/vitrages-tonneau` · diagnostic sur `446688e` (PR 109), intégration après la correction indépendante des fils de phares.

- La [référence de la PR 109](guides/audit-corrections/degats-reference-tonneau.jpg) montrait de la coque en travers des vitrages. Deux mouvements se cumulaient avec l’affaissement général. La poussée latérale changeait brutalement de signe au centre et des bosses locales du toit descendaient sur la baie, où les surfaces superposées ne partagent pas la même triangulation. La photo [CR-V-Accident, Ryanandlenny, CC BY 3.0](https://commons.wikimedia.org/wiki/File:CR-V-Accident.jpg) sert de repère pour distinguer panneau froissé et encadrement du vitrage, sans calibration de la déformation en tonneau. Aucune photo externe incluse.
- `shaders/car_dent.gdshaderinc` (`dent_disp`) et `docs/index.html` (`CH_GLSL/chDisp`) réutilisent le profil transversal du pavillon pour annuler progressivement l’écartement au centre. En cas d’écrasement du toit, les bosses quasi verticales vers le bas et les plis du toit apparaissent progressivement dans les 24 % supérieurs de la hauteur au-dessus de la ceinture. Ce réglage visuel conserve l’enfoncement général du cadre, la poussée sur les montants, les plis au sommet et la modulation de qualité existante. Aucune découpe, texture, passe ni géométrie ajoutée. Pas de modification des PV, masses, seuils ou forces.
- `scripts/vehicle/car_damage.gd` (`disp_at`) et `docs/index.html` (`Car.dispAt`) suivent le même profil pour les points d’attache. `godot --headless --script tools/regression/roof_crush.gd` (nouveau test, `run`) et contrôle Node isolé de la méthode web sur le même cas synthétique, échec avant puis succès après. Pour un toit écrasé de 200 mm, deux points à ±1 mm de l’axe à mi-hauteur ont un écart de déplacement transversal de 120 mm avant et 0,00055 mm après. La bosse locale de 80 mm reste entière au sommet et passe de 80 à 0 mm sur le témoin de vitrage. La poussée latérale reste active. Contrôle Godot `tools/regression/cockpit_fit.gd` réussi sur les 30 modèles en High et xHigh.
- [Captures réelles avant/après](guides/audit-corrections/pare-brises-tonneau.jpg) sur ht, cy et jp. Godot 4.8 Compatibility Mesa llvmpipe 960×600, `godot --fixed-fps 60 --rendering-method gl_compatibility --audio-driver Dummy res://tools/damage_test/damage_test.tscn -- out=… q=0 ids=ht,cy,jp shocks=tonneau oneframe=1`, puis q=3. Web Chromium 131 SwiftShader, `node tools/damage_test/web_test.js out=… q=0 ids=ht,cy,jp shocks=tonneau three=… browser=… oneframe=1`, puis q=3. Canevas 576×360, résolution 60 %, QL et XQ vérifiés avec les 30 paquets. Les pas de simulation restent actifs et seuls les dessins intermédiaires sont omis. Les deux moteurs n’appliquent pas exactement les mêmes impacts. Éclairage et décor variables. Les premiers contrôles Godot lancés pendant l’import ont été exclus, nouvel import sans erreur de script.
- Mesure distincte sur la correction des phares seule puis avec le nouveau profil. Copie temporaire de `tools/damage_test/damage_test.gd`, `_fps_run` en Low Godot 480×300, huit voitures, 14 impacts puis `_shock(car, "tonneau")` par véhicule, rendu désactivé pendant la mise en place, cinq images de chauffe et vingt chronométrées. 1,78 puis 2,43 i/s sans erreur de script. Un passage logiciel par version avec des tâches concurrentes, aucune conclusion de gain de cadence. Premier essai de référence avant redémarrage à 0,98 i/s. Les essais présentant des erreurs de fils de phares sont écartés. Pas de mesure FPS web, GPU physique, Godot Mobile ou Safari iOS.
- Résultats visuels. Le centre de la baie est plus homogène et le toit reste froissé. Pour un indicateur simple, réduction BOX à 360×225 et part de pixels dont un canal RVB dépasse 100 dans un quadrilatère fixe par modèle. Sur ht (127,89 / 143,78 / 184,96 / 169,116), Godot Low et xHigh passent de 22,0 % et 40,7 % à 0 %, web de 30,6 % et 17,7 % à 0 %. Sur cy (116,82 / 137,71 / 179,93 / 162,113), Godot 74,4→21,2 % et 55,4→5,8 %, web 38,4→12,4 % et 13,0→1,3 %. Sur jp (137,78 / 143,65 / 200,82 / 195,96), Godot 61,6→0 % et 26,1→0 %, web 18,5→22,6 % et 20,9→10,0 %. L’indicateur inclut reflets et bord du toit déplacé. Il ne prouve pas une absence d’intersection. Des plages restent surtout en haut sur jp web Low et sur le côté de cy. Examiner ensuite le raccord géométrique de ces deux modèles avant de généraliser une éventuelle retouche des maillages. Aucun GLB ou DFV modifié.
- Régressions sur les mêmes bancs, `shocks=avant,arriere,cote,coin,tonneau,gros`, en lots. Les six scénarios ont été exercés sur les trois témoins dans les deux qualités et les deux moteurs, en conservant les résultats acquis avant interruption. Un onglet Chromium Low a planté pendant le lot et le lancement xHigh suivant a échoué. Reprise des cas manquants par lots, dont cy gros et jp en Low, puis les 15 cas hors tonneau xHigh par version web. Après redémarrage, les fichiers temporaires hors espace de travail avaient disparu. Les 24 vues de tonneau ont été régénérées pour comparaison et les cas interrompus terminés sans erreur de script ni pageerror. Les captures des autres chocs ne constituent pas une seconde planche exhaustive. Essais de banc avec PV rétablis, pas des manches complètes. Base finale `20e7734` (PR 110), les fils corrigés sont inclus dans la version finale Godot.

## 20 décembre 2026 — Documentation · Recherche par millésimes voisins

Dot · `docs/modelisation-millesimes-voisins` · base `6aceb2e` · Documentation seulement.

- Le millésime demandé fixe le modèle, pas les limites de recherche. Élargir les références et vérifier chaque pièce avant transposition. Les seuils de contrôle et le format des planches restent inchangés. Aucun changement de code ni test du jeu.

## 20 décembre 2026 — Documentation · Photographies axiales et planches véhicules

Dot · `docs/references-rendu-classics` · base `a73fcf6` · Documentation seulement.

- [Modélisation véhicule](tools/blender/prompts/modelisation-vehicule.md) : utiliser les photos de face et de dos pour contrôler les raccords, puis livrer les rendus studio axiaux et la planche gris/matières. Les photos sources restent hors dépôt et les contrôles métriques sont inchangés.
- [Références](tools/blender/prompts/references-vehicules.md) : ajoute les cas BMW M3 E30, Supercinq et Golf I GTI avec révisions vérifiées. Ni catalogue, ni paquets, ni branches de véhicules modifiés. Contrôle documentaire uniquement.

## 19 décembre 2026 — Préparation de la catégorie Classics

Codex · `docs/classics-pilote` · base `9c65317` · documentation seule. Après l’étape 6, Quentin souhaite une catégorie distincte avec une Golf I GTI de 1979 comme premier véhicule. [Fiche de travail](guides/classics.md) avec les six références, deux options, le passage Golf → 205 → Escort et les critères de validation du pilote. Vérification du nom de ht dans vehicle_types.gd, consultation de la fiche FIA 5731 et de la chronologie Volkswagen, contrôle des quatre liens internes du guide. Le plan coté et les photos de la phase exacte restent à sélectionner. Aucun modèle, réglage, menu ou test de jeu dans ce lot.

## 19 décembre 2026 — Documentation · Golf I GTI comme référence de modélisation

Dot · `docs/reference-golf-g1` · base `dacc5d2` · documentation seule.

- Ajoute la Golf I GTI 1979 (`g1`, [PR 117](https://github.com/aqmtsoudage/Destruction-Fury/pull/117), état `db05199`) aux exemples du [module de références](tools/blender/prompts/references-vehicules.md). Méthode transférable : cotes sourcées, coque neutre, correction des raccords à caméra constante, matières ensuite. Les mesures de fidélité et l'intégration restent distinctes de la validation visuelle ; l'exception d'insignes ne se généralise pas.
- Contrôle documentaire des résultats consignés dans la branche Golf ; aucun code, modèle ou paquet modifié, aucun nouveau test Blender ni jeu exécuté.

## 19 décembre 2026 — Identité visuelle · Plaque de course

Dot · `design/plaque-course` · base `20e7734` · Web et Godot.

- **Source approuvée :** visuel « 2 – Plaque de course », avec la voiture orange nº 17. Le carré sert aux icônes et au partage ; le menu et le chargement reprennent uniquement la plaque ivoire et noire. Aucun changement de nom d’application, d’identifiant macOS, de sauvegarde, de véhicule ou de gameplay.
- **Web · `docs/index.html`, `docs/manifest.webmanifest`, `docs/icons/`** : favicon 32/192, raccourci iOS 180 et installation Web 192/512 ; jaquette WebP pour le partage. L’accueil et le chargement affichent la plaque WebP (18,9 ko). `paintBrand` réemploie le visuel sur les marquages et panneaux existants et sur le dirigeable, en mettant à jour les textures existantes une fois l’image décodée, sans bloquer le démarrage.
- **Godot · `project.godot`, `export_presets.cfg`, `assets/branding/`** : icône générique PNG, icône Finder/Dock ICNS, icône exécutable/barre des tâches ICO à six tailles et écran de démarrage PNG. `UiTheme.brand_plate`, `MainMenu._home` et `LoadingScreen._init` appliquent le logo redimensionné aux deux écrans. Les textures `ads.png`, `bigsign.png` et `blimp.png` conservent leurs dimensions et supports.
- **Vérifications :** syntaxe JavaScript ; Chromium 151 / SwiftShader, jeu servi localement, accueil affiché sans erreur JavaScript en 390×844, 720×405 et 1280×720, bouton Jouer et écran suivant contrôlés en paysage ; inspection de la capture. Essais sur la base de travail 446688e ; le seul changement de code repris depuis main concerne car_damage.gd, hors périmètre. PNG, manifeste et tailles ICO/ICNS vérifiés par décodage. Godot 4.8 headless : projet UI de contrôle, textures d’accueil et chargement et chemins d’icônes vérifiés. Démarrage du projet complet en headless sans SCRIPT ERROR (sortie 0, avertissement ObjectDB en fin de processus).
- **Limites :** aucune installation sur un iPhone physique ni nouveau paquet Mac ou Windows vérifié. Un ancien raccourci iOS peut garder l’icône en cache ; le recréer après publication si nécessaire.
- **Synchronisation PR #111 :** `main` (`306d63e`, correction des pare-brises au tonneau) et la branche logo ajoutaient chacun une entrée en fin de journal. Les deux sont conservées. Le HTML fusionné conserve les modifications de dégâts de `main` et celles de l’interface et de la signalétique de la PR ; syntaxe JavaScript vérifiée.

## 19 décembre 2026 — Audit 6 · Raccord du pavillon au pare-brise

Codex · `fix/raccords-baies` · base `9c65317` après les PR 112 et 111. Portée Godot et web, uniquement cy et jp. Aucun changement de modèle, d’équilibrage ou de règle d’arrachement.

- Sur les maillages à vitrage superposé, la correction 112 laissait traverser la coque près des bords. Contrôle de `CarCockpit._window` sur les GLB High/xHigh, cote longitudinale du haut visible de la baie cy 0,528/0,530 m et jp 0,259/0,259 m en jeu. Les cotes `zWF` existantes (0,408 et 0,226 m) sont juste derrière. Essai A, arrêt progressif des seules bosses et des plis à cette cote, amélioration web Low sur jp (22,6→1,1 %), cy inchangé. Essai B, déplacement vertical linéaire et suppression de l’écartement local sur la baie, mais le mouvement pouvait dépasser l’habitacle. Version retenue avec limite longitudinale d’origine conservée.
- `scripts/vehicle/car_damage.gd` (`_setup_crush`, `_push`, `disp_at`), `shaders/car_dent.gdshaderinc` (`dent_disp`), `docs/index.html` (`dentInit`, `chInit`, `dispAt`, `CH_GLSL/chDisp`). Transition sur 0,32 m en unités du jeu avant la traverse. Le cadre et le vitrage suivent une compression commune, le pavillon reste froissé. Cote hors caisse par défaut, composante web uTw.w disponible réutilisée. Aucun recalcul de maillage en CPU.
- `godot --headless --import` a signalé un préchargement prématuré de plate.webp, deuxième import sans erreur de script. `godot --headless --script tools/regression/roof_crush.gd`, extension de `run` validée, traverse et bord −200 mm, milieu −100 mm, nez 0. Avertissement de quatre instances ObjectDB à la fermeture du test isolé. Contrôle Node temporaire de la méthode réelle `dispAt`, mêmes quatre valeurs, identité exacte avec la base sur 9 471 positions pour le profil non ciblé et 4 × 9 471 positions sans toit écrasé (avant, arrière, combiné, neutre).
- [Comparatif des 24 vues](guides/audit-corrections/raccords-baies.jpg). Réemploi des témoins PR 112, nouvelles captures sur le même banc `ids=ht,cy,jp shocks=tonneau q=0` puis `q=3 oneframe=1` dans les deux qualités, Godot 4.8 Compatibility llvmpipe 960×600 et Chromium 131 SwiftShader 576×360 Three.js r128, 30 modèles chargés. Douze nouvelles poses réussies sans erreur de script. Graphismes de stade modifiés par la PR 111, météo variable. Même indicateur RVB et zones fixes que la PR 112. Sur cy, Godot Low 21,2→18,8 %, xHigh 5,8→2,4 %, web Low 12,4→5,5 %, xHigh 1,3→0,6 %. Sur jp, web 22,6→0 % et 10→0 %, Godot reste à 0 %. Témoin ht stable à 0 %. Le seuil inclut les reflets. Une zone claire subsiste à droite sur cy, surtout en Low. Isoler la coque et les garnitures par matériau avant toute reprise du maillage.
- Banc temporaire huit véhicules du point 6 (PR 112), 14 impacts puis tonneau par voiture, Low Godot 480×300, cinq images de chauffe puis vingt chronométrées. Avant/après 2,51/2,43 i/s sous charge puis 2,60/2,64 i/s en séquence. Variations de sens opposé, aucune conclusion de gain. Ni mesure GPU physique ni Safari ou Godot Mobile. Contrôles ciblés du tonneau, pas de nouvelle campagne des autres chocs déjà validés.

## 19 décembre 2026 — Classics · Golf I GTI, calage provisoire

Codex sur `feat/classics-golf-1979`, départ `050f853`, après la préparation documentaire `2527d05` (PR 114). Brouillon, log.md seul. Aucun changement de comportement Web ou Godot. Cible européenne Type 17 trois portes, conduite à gauche, rouge Mars, petits feux, début 1979. Aucune géométrie reprise.

Sources consultées le 19 décembre. [FIA 5731](https://historicdb.fia.com/car/volkswagen-golf-gti-typ-17-0), [PDF](https://historicdb.fia.com/sites/default/files/car_attachment/1601039101/homologation_form_number_5731_group_1.pdf), [fiche Volkswagen](https://www.volkswagen-newsroom.com/en/vehicle-data-golf-1-gti-profile-19499) et [chronologie Volkswagen](https://www.volkswagen-newsroom.com/en/golf-1-gti-19761983-19498). Les deux photos retenues sont les trois-quarts avant et arrière de la même voiture WOB-V 378, p. 31, évolution de série 05/01 E applicable au 1er janvier 1979. Dossier Volkswagen AG publié par la FIA, photographe non indiqué, aucune licence libre identifiée. Consultation uniquement pour les volumes et raccords. Pas de mesure métrique sur photo. Les options de compétition sont exclues.

| Repère | Valeur retenue | Justification et limites |
|---|---|---|
| Longueur, empattement, porte-à-faux AV / AR | 3 815, 2 400, 760 / 655 mm | VW dès 1978 et FIA p. 1 et 31. Somme exacte. La p. 31 donne 3 635 sans pare-chocs, acier et PVC de 6 et 6,5 kg. Écarter les anciennes longueurs de 3 710 (p. 1) et 3 725 (VW). |
| Largeur et hauteur | 1 630 × 1 395 mm | VW, largeur FIA p. 1 et hauteur compatible avec 1 390 ± 15 p. 8 |
| Voies AV / AR et garde au sol | 1 404 / 1 372 et 105 ± 15 mm | FIA p. 8 art. 110–112, garde de contrôle des voies. Valeur routière en charge non confirmée. |
| Roues | acier 5½ × 13 pouces, 175/70 HR 13 | FIA p. 8 art. 124–127 et VW. Diamètre théorique 575,2 mm, rayon chargé non confirmé. |
| Masse | 810 kg | FIA p. 8 art. 116, masse exacte après évolution non confirmée |
| Mécanique | quatre cylindres 1 588 cm³, 81 kW, injection, moteur avant transversal, traction, boîte manuelle 4 | FIA p. 1, 2, 5 art. 93 et VW. La chronologie place la boîte 5 de série en 1980, les grands feux en 1981 et la série spéciale à quatre phares en 1983. |

[Dimensions](https://www.dimensions.com/sitemap.xml) ne liste que les Golf VIII. Les aperçus commerciaux Vector Templates au 1/25 restent hors Git, sans achat ni accès au SVG. Aucun relevé du filigrane. [17647](https://www.vector-templates.com/templates/show/volkswagen_golf_i_gti/17647/) porte la mention GTi 1979 mais montre deux profils, face et arrière, 3 705 × 1 610 × 1 395 mm. [21950](https://www.vector-templates.com/templates/show/volkswagen_golf_mk_1/21950/) montre une Mk1 générique de 3 705 mm avec dessus. [20433](https://www.vector-templates.com/templates/show/volkswagen_golf_gti_mark_1_typ_17/20433/) est datée 1975 sur le dessin. Aucun quatre-vues homogène confirmé pour la phase.

Calage manuel provisoire sur aperçus 1 010 × 714, coordonnées en pixels depuis le coin supérieur gauche. Origine du modèle au milieu de la longueur, nez +x, gauche +y, sol z = 0. À 400 px/m, cadres 2 400 × 1 000 pour 1 et 4, 1 040 × 720 pour 2 et 3. Conserver les sources et les deux calages indépendamment de la coque.

| Vue | Repères et transformation | Mesures à effectuer |
|---|---|---|
| 1 profil droit 17647 | Abscisses 98, 178, 512, 607 vers −1 907,5, −1 252,5, +1 147,5, +1 907,5 mm par segments. Sol 261, toit 74. | Ceinture, montant C, arches et baies. À l’échelle des axes, longueur lue 3 657,5 mm, soit 47,5 de moins que la légende. Contrôler les extrémités sur une meilleure source. |
| 2 face 17647 | Centre 833, largeur estimée 227 px, sol 261 et toit 74 | Ailes, calandre, logements, spoiler et voie. Vérifier les pare-chocs sur la p. 31. |
| 3 arrière 17647 | Même largeur provisoire, sol 590 et toit 403 | Lunette, hayon, petits feux, voie arrière et raccord du pare-chocs. |
| 4 dessus 21950 | Rotation 180°, abscisses 632, 551, 223, 128 vers les mêmes x que le profil, axe transversal ligne 496, largeur estimée 221 px | Orientation des baies et du pavillon seulement. Contours GTI, rétros et extrémités non confirmés. |

À l’échelle de l’empattement seul, les porte-à-faux AV / AR sont trop courts d’environ 77 / 80 mm au profil et 65 / 62 mm au-dessus. Après mise à largeur, les pneus sont espacés de 194 px de centre à centre sur les deux vues frontales, soit environ 1 393 mm (−11 à l’avant, +21 à l’arrière). Conserver les voies FIA et isoler les pneus du contrôle de largeur de caisse. Ces écarts concernent les dessins avant modélisation.

La résolution native vaut 7,19 mm/px au profil et 7,32 au-dessus. Un demi-pixel représente déjà plus de 3,5 mm. Les aperçus filigranés servent au calage uniquement. Impossible d’en déduire une référence indépendante fiable pour les courbes à 2 mm. Pas de masque validé, de PLC, d’IoU, de CHECKW, d’export ou de test en jeu. Prochaine action commune aux deux moteurs, obtenir une planche GTI trois portes à petits feux avec dessus et pare-chocs 3 815 mm, exploitable sous licence, idéalement vectorielle.

Test Linux Cloud sur le témoin `rv` avec `tools/blender/blend_cars.py`, RX=256 SPP=1 VIEWS=q. Après erreur de texture absente dans tools/blender/tex, DF_TEX dirigé vers docs/tex. PNG 256 × 144 de 117 435 octets sous Blender 4.3.2 puis 117 504 sous 4.5.18 LTS (4b433dc91dcc, archive Linux vérifiée par SHA-256). Avec cette dernière version, ORTHO=1 PPM=400 SPP=1 et CAM_cam1 à CAM_cam4 du guide de recouvrement, quatre PNG du témoin aux tailles prévues, respectivement 1 784 495, 726 284, 717 532 et 2 204 466 octets. Aucun essai Mac.

## 19 décembre 2026 — Classics · La Gouaille (g1), coque grise

Codex, `feat/classics-golf-1979`, départ `13ad910`, [PR 117](https://github.com/aqmtsoudage/Destruction-Fury/pull/117) en brouillon. Suite au calage ci-dessus, le propriétaire autorise une construction provisoire sans quatre-vues exact. La Golf I GTI Type 17 européenne trois portes de janvier 1979 existe désormais dans le générateur seulement. Aucun changement Godot ou Web, de catégorie ou de mode de jeu.

Dans `tools/blender/blend_cars.py`, ajout des entrées g1 de GAME (essieux et pneus), RK (rapport visuel provisoire), EXH (sortie simple), SPEC0 (sections inédites, proportions et arches) et de g1_x (vitrages et joints projetés, capot et hayon délimités, bandeaux, rétros, calandre à deux phares, petits feux, pare-chocs et lèvre). Le premier profil montrait un spoiler et un échappement sans raccord visible. Ajout du raccord au silencieux et d’une lèvre relevée aux extrémités. Correction des moulures qui plongeaient dans les passages de roue, du joint arrière asymétrique et des clignotants coplanaires.

| Cote VW ou FIA en mm | Cible | Maillage Blender évalué | Écart |
|---|---:|---:|---:|
| Longueur, clignotants de pare-chocs compris | 3 815 | 3 815 | 0 |
| Coque hors pare-chocs | 3 635 | 3 635 | 0 |
| Largeur avec élargisseurs hors rétros | 1 630 | 1 630,07 | +0,07 |
| Hauteur au sol | 1 395 | 1 394,85 | −0,15 |
| Empattement | 2 400 | 2 400 | 0 |
| Porte-à-faux AV / AR | 760 / 655 | 760 / 655 | 0 / 0 |
| Voies AV / AR | 1 404 / 1 372 | 1 404 / 1 372 | 0 / 0 |

Mesures des sommets et centres des enveloppes des pneus, sans facteur de jeu. Contrôle du paramétrage uniquement. Sur cam1 à 400 px/m, l’enveloppe alpha mesure 1 526 × 558 px, soit 3 815 × 1 395 mm à la résolution de l’image.

**Estimations** d’après le dessin provisoire et les photos FIA p. 31 du jalon précédent. Profil du pavillon, inclinaison des baies, montant C, galbes, arcs et détails. Les phares de diamètre 174 mm à z = 666 mm et les blocs arrière de 319 × 157 mm sont des choix de construction. Jantes génériques, dessous incomplet, garde au sol de contrôle non validée. Les ouvrants restent des contours sur coque, sans validation des détachements.

**Contrôles Linux Cloud Blender 4.5.18** sur g1 seul avec DF_TEX dirigé vers docs/tex et sorties hors Git. ORTHO=1 PPM=400 SPP=1 VIEWS=cam1,cam2,cam3,cam4, caméras du guide, quatre PNG vérifiés. VIEWS=q,rq RX=1200 SPP=6, deux PNG 1 200 × 675 débruités, gris mat appliqué dans le lanceur local. ZEBRA=1 ONLY=body en face et trois-quarts à 512 px, contrôle préliminaire peu lisible aux raccords de baies. EXPORT=1 CHECKW=1 donne WHEELCLASH g1 0 sur la coque et les quatre moulures. Le pas intérieur des deux baies en Standard passe de 22 à 40 mm pour réduire le coût, de 29 817 à 22 743 triangles, 317 352 octets pour le binaire brut final. Aucun paquet installé. AST Python identique à main 050f853 après retrait des seuls ajouts g1. Diff limité au générateur et au journal.

**Non validés** sur chacune des quatre vues, IoU cible 98,5 % et médiane des courbes cible 2 mm. Zéro courbe de référence mesurée, aucune statistique déduite des seules cotes. La résolution et la phase des dessins ne permettent pas cette conclusion. Ni peinture finale ni essais en jeu. Prochain geste proposé lors de la reprise, affiner le raccord des baies au montant C sur une référence de phase plus précise.

## 19 décembre 2026 — g1 · affleurement de la lunette et logements des phares

Codex, PR 117 en brouillon, `feat/classics-golf-1979`, départ `9b51d12`. Dans `tools/blender/blend_cars.py`, g1_x plaquait deux grilles indépendantes au-dessus de la tôle. Le verre dépassait verticalement de 12 mm et le fond de joint de 7 mm. La fonction locale au modèle g1_rear_glass découpe désormais une copie des triangles du hayon suivant les mêmes contours. Les décalages verticaux de 1,6 et 0,8 mm évitent les faces confondues. Écarts contrôlés par rayons verticaux aux sommets, dispersion inférieure à 0,002 mm. Empreintes des coordonnées inchangées pour body, quarter et quarter.001. Le galbe transversal de la tôle laisse une portion du verre visible de profil.

Photo avant FIA 5731 p. 31, deux optiques au sein de la grille. La perspective ne fixe pas leur profondeur. Les lentilles restent à x = 1 858 mm, 17 mm devant les barrettes. Le dos des bagues passait entre les barrettes à 2,3 mm du fond. Dans g1_x, prolongement vers l’intérieur de x = 1 832,8 à 1 823,2 mm, soit 7,3 mm de recouvrement nominal avec le fond. Diamètre et profondeur de série non validés.

Blender Linux 4.5.18, avant/après gris à cadrage constant, profil cam1 à 400 px/m et rq à 1 200 × 675, 6 échantillons. EXPORT=1 CHECKW=1 sur g1 seul, WHEELCLASH 0 sur 5 objets, 21 621 triangles Standard et 305 056 octets bruts. Pas de modification des jeux, de paquet, de validation XQ ou de mesure de fidélité supplémentaire. Les quatre IoU et toutes les statistiques de courbes restent non validés.

## 19 décembre 2026 — g1 · étude rouge Mars séparée

Codex sur `feat/classics-golf-1979`, départ `745e1b4`, PR 117 en brouillon. Dans `tools/blender/blend_cars.py`, g1_mars et g1_x activent uniquement en rendu Blender avec `G1_MARS=1` un rouge uni estimé (RVB linéaire 0,36 / 0,011 / 0,003, métal 0, vernis 0,44), grain du plastique, vitrages teintés réfléchissants et textures existantes des optiques. Gris conservé par défaut. Aucune écriture dans les jeux.

Cycles CPU 4.5.18, gris et rouge, même lumière et mêmes caméras. Sept PNG par version, q/s/rq à 1 200 × 675, SPP=6, et cam1–4 à 400 px/m, SPP=1. Les quatre canaux alpha comparés entre variantes sont identiques. Les planches de lunette, de face et de finitions, les orthos et les originaux sont hors Git. Les statistiques par rapport au plan restent non validées. La teinte n’est pas calibrée sur échantillon, le reflet du studio masque une partie de la lunette de dos, les vitrages ne montrent pas encore l’habitacle et les roues restent provisoires.

Contrôle Standard local, avec puis sans G1_MARS, 21 621 triangles et WHEELCLASH 0. Métadonnées identiques. Les binaires bruts diffèrent uniquement dans le groupe casque du conducteur. Après tri, mêmes positions, normales, occlusion et triangles. Aucun paquet livré, aucun test Web, Godot, XQ ni Mac. Prochain geste proposé, contrôler la transparence à la jonction des vitres et de la tôle avant de travailler l’intérieur.

## 19 décembre 2026 — g1 · suppression des deux bosses de tôle en bas de lunette

Codex, PR 117, départ `ba7b9e1` sur `feat/classics-golf-1979`. Les deux annotations du propriétaire précisent le défaut restant après la première correction du vitrage. Au pied de chaque montant C, la transition entre les sections de toit et d’extrémité de caisse créait une remontée locale. Dans `tools/blender/blend_cars.py`, SPEC0 branche g1_hayon sur hullfix pour g1 seul. Cinq rangées par côté au-dessus de la ceinture sont recalées entre x = −1 766 et −1 346 mm, par symétrie, en conservant la ligne médiane du hayon. Le contour de lunette se reprojette sur cette tôle. Aucune modification du générateur commun ni des matériaux.

**Diagnostic de forme** par interpolation de sections du maillage Standard arrondies au millimètre, à 690 mm de l’axe. De l’avant vers l’arrière, pour x ≈ −1 432, −1 497, −1 547, −1 576, −1 604 et −1 668 mm, z valait environ 981, 959, 979, 983, 975 et 932 mm. Il descend désormais de 987 à 974, 965, 959, 951 puis 925 mm. La remontée locale d’environ 24 mm a disparu. Ces chiffres décrivent le modèle, sans valeur de mesure de la voiture réelle. Coordonnées des deux custodes vérifiées identiques par empreintes. Cotes hors tout conservées.

**Blender 4.5.18 Linux**, profil cam1 et trois-quarts arrière rq gris avant/après, même caméra et lumière. EXPORT=1 CHECKW=1 sur g1, puis XQ=1 dans un dossier séparé. WHEELCLASH 0 dans les deux cas, cinq objets contrôlés. Standard 21 551 triangles et 303 996 octets bruts, XQ 117 689 triangles et 1 275 944 octets bruts. Aucun changement dans les jeux. Fidélité métrique au plan et performances en jeu non validées.

## 19 décembre 2026 — g1 · médaillons et inscriptions GTI

Codex sur `feat/classics-golf-1979`, départ `189d59c`, PR 117 en brouillon. À la demande du propriétaire, exception au choix initial sans texte pour cette Golf. Dans `tools/blender/blend_cars.py`, g1_badges et g1_x ajoutent un losange au-dessus de deux ailes dans un cercle argenté, avec les lettres GTI en relief tracées à la main. Aucun fichier de police, logo importé ou texture ajoutée. Les centres, hauteurs et diamètres sont des choix visuels, sans validation métrique sur photo. Gauche et droite du tableau sont celles de l’observateur. Repère du script en mm.

| Élément | Centre y / z | Dimensions |
|---|---:|---:|
| Médaillon avant | 0 / 666 | Ø 144 mm |
| GTI avant à droite | +326 / 666 | lettres 114,8 × 52 mm |
| Médaillon arrière à gauche | +494 / 837 | Ø 68 mm en projection |
| GTI arrière à droite | −494 / 837 | lettres 86,1 × 39 mm |

À l’arrière, le premier essai voyait disparaître une partie du support sous la tôle. Le relief est désormais posé sur un plan tangent sous le pli du hayon. Huit objets par face vérifiés avec parent grille devant et body derrière dans Blender. Les groupes d’export sont grille à l’avant et static à l’arrière. La sélection du support par contact dans les deux moteurs et le détachement du hayon restent à tester après intégration.

Blender 4.5.18 Linux, EXPORT=1 CHECKW=1 sur g1, puis XQ=1 séparé. WHEELCLASH 0 pour les deux, 5 objets contrôlés. Standard 23 015 triangles et 329 100 octets bruts, XQ 120 017 triangles et 1 314 152 octets bruts, 36 groupes chacun. Surcoût des insignes de 1 464 et 2 328 triangles respectivement. AST du générateur identique à main dacc5d2 après exclusion des seules entrées et fonctions g1. Diff de branche limité au journal et au générateur. Aucune intégration ni fusion.

Sept vues de contrôle produites en gris et en rouge, cam1–4 et q/s/rq. Gros plans avant/arrière vérifiés, inscriptions lisibles. Les quatre IoU et statistiques des courbes restent non validés. Reprise proposée, contrôler en jeu le rattachement des insignes lors de l’ouverture et du détachement, une fois le modèle intégré.

## 19 décembre 2026 — g1 · reprise des faces de la GTI sur photos dans l’axe

Codex sur `feat/classics-golf-1979`, départ `db05199`, [PR 117](https://github.com/aqmtsoudage/Destruction-Fury/pull/117). Le propriétaire a demandé de reprendre les deux faces et de présenter une planche dans la composition de La Frondeuse.

[Galerie Benzin](https://benzin.fr/en/auctions/show/golf-gti-1600-46k-kms-1979-645e173bd115c), [photo 4 de face](https://benzin.fra1.digitaloceanspaces.com/lead/original/img_645e0ce5f415b.jpg), [photo 11 de dos](https://benzin.fra1.digitaloceanspaces.com/lead/original/img_645e0cf80f426.jpg). Deux photos de la même GTI 1600 de 1979 selon l'annonce, première immatriculation en janvier 1980. Photos publiées par Benzin, auteur individuel et licence libre non indiqués. Images entières conservées hors dépôt avec le crédit visible. Le véhicule photographié a des trains roulants modifiés et des répétiteurs d’aile supprimés. Les photos montrent un léger roulis et de la perspective. La disposition des deux projecteurs ronds, de la calandre, des petits feux et des pare-chocs concorde avec la [p. 31 FIA](https://historicdb.fia.com/sites/default/files/car_attachment/1601039101/homologation_form_number_5731_group_1.pdf) utilisée pour la phase. Les cotes du premier jalon restent la référence dimensionnelle.

| Repère, rapport à la largeur du pare-chocs de la même vue | Relevé photo approximatif | Modèle précédent | Modèle repris |
|---|---:|---:|---:|
| Face, entraxe des projecteurs | 753 / 983 px, 0,766 | 0,699 | 0,761 |
| Face, diamètre visible d'un projecteur | 121 / 983 px, 0,123 | 0,108 | 0,119 |
| Dos, distance entre bords extérieurs des deux blocs | 882 / 944 px, 0,934 | 0,882 | 0,955 |

Les rapports sont des indices de composition, sensibles à la perspective et à la définition du bord. Les valeurs du modèle sont nominales, arrondies. Les quatre IoU et toutes les mesures de courbes restent non validés. Aucune valeur millimétrique n’est déduite des photos.

Dans `tools/blender/blend_cars.py`, g1_faces, g1_bumper et g1_tail_lens relèvent les faces sur ces observations. Calandre élargie, projecteurs de 192 mm écartés à ±613 mm et filet continu à coins arrondis. Bandeaux noirs sur pare-chocs enveloppants à moulures, lèvre basse, clignotants, plaque avant, petits feux arrière déportés vers les ailes, serrure, joint de panneau arrière et plaque arrière. g1_hayon remet en peinture les faces centrales qui donnaient une tache sombre au-dessus du pare-chocs. g1_badges recentre le GTI avant et remonte les deux insignes arrière. rim_g1 ajoute les jantes acier à dix ajours, 13 pouces, via la branche de sélection dédiée dans wheel. g1_studio_glass et g1_wiper ouvrent les deux baies pour le studio de rendu. Verre teinté sur la tôle corrigée, joints en anneau, deux essuie-glaces à l’avant, un à l’arrière, dégivrage, appuie-têtes et rétroviseur intérieur. Les vitrages de studio et leurs découpes restent hors du chemin d’export. La scène de studio retire le pilote du cadre. La fidélité de la teinte rouge et les détails de l’habitacle restent estimés.

Planches et images sources hors Git. Les quatre caméras orthographiques habituelles cadrent les contrôles du modèle. La planche utilise deux caméras axiales à 720 px/m et les trois-quarts q/rq sous le même éclairage en gris et rouge. Aucun changement de catalogue ni de mode de jeu. Aucun test de jeu.

Contrôles `EXPORT=1 CHECKW=1` et `EXPORT=1 XQ=1 CHECKW=1` sous Blender 4.5.18, dossiers séparés. Standard 23 427 triangles, 350 800 octets bruts. XQ 116 645 triangles, 1 307 768 octets bruts. 38 groupes dans les deux cas, WHEELCLASH 0 pour chacun sur coque et quatre moulures. Aucun paquet installé. Vérification du générateur par AST après retrait des fonctions et entrées propres à g1, incluant la branche de sélection de sa jante.

Les enveloppes alpha avant/après des vues cam2 et cam3 occupent les mêmes boîtes de cadrage 722 × 558 px à 400 px/m. Échantillon de contrôle de l'encombrement uniquement, sans score d’intersection. L'assemblage conserve les 3 815 mm, la largeur hors rétroviseurs de 1 630,07 mm et la hauteur de 1 394,85 mm du jalon coque.

## 20 décembre 2026 — g1 · comparaison sur les deux profils et les deux faces

Départ `60a5aed` sur `feat/classics-golf-1979`. Relevé manuel sur la planche noir et blanc « Volkswagen Golf I GTi 1979 » fournie par le propriétaire dans la conversation (1 127 × 1 280 affichés, auteur et conditions non précisés). Aucun fichier SVG source disponible. Les deux photos Benzin du jalon précédent servent au contrôle visuel des feux, de la calandre et des vitrages. Aucun millimètre déduit de leur perspective. Dessus absent de la pièce jointe, contrôle secondaire sur l'aperçu Mk1 standard 21950 déjà référencé.

Le dessin noir et blanc donne une longueur de 1 006 px pour 661 à 662 px d’empattement, soit environ 3 650 mm portés à l'échelle de 2 400 mm. Les pare-chocs affleurent la coque sur ce dessin. Conservation des 3 815 mm et des pare-chocs enveloppants de l’évolution FIA 5731. Pavillon resserré, pare-brise redressé, raccord du hayon, baies et rétroviseurs repris. Pose des insignes arrière sur la surface, feux abaissés de 36 mm, clignotants arrière moins larges, joncs de calandre et bandes de flanc ajustés. Ces choix de forme restent des estimations.

Blender 4.5.18 Linux, `ORTHO=1 PPM=400 SPP=1`, alpha > 127, intersection divisée par union, contours pleins sans antenne, rétros et échappement inclus. Caméras du guide avec profil gauche en miroir de caméra (y = 300) et dessus strictement vertical (0, 0, 10) pour éliminer le décalage d’environ 20 px observé en visée quasi verticale. Mêmes masques pour toutes les passes. Brut à échelle uniforme par empattement ou largeur nominale du dessin (1 610 mm retenus par analogie avec 17647). Recalé par essieux et porte-à-faux 655 / 760 mm en longueur, 1 630 mm en largeur et 1 395 mm en hauteur. Faces centrées sur l’axe, alignées au sol. Les voies de série du modèle restent inchangées.


| Vue | Brut 60a5aed | Brut actuel | Recalé 60a5aed | Recalé actuel |
|---|---:|---:|---:|---:|
| Droit | 94,74 % | 94,48 % | 93,66 % | 95,08 % |
| Gauche | 94,39 % | 93,98 % | 93,76 % | 95,02 % |
| Face | 89,21 % | 90,40 % | 93,82 % | 96,59 % |
| Arrière | 87,64 % | 88,58 % | 91,38 % | 94,04 % |
| Dessus générique | 91,62 % | 91,65 % | 95,53 % | 95,48 % |

Les deux profils bruts et le dessus recalé reculent légèrement. Le dessus utilise une autre version et les coins de pare-chocs et les rétros divergent. La pente du hayon, le bas des jupes et l’échappement restent les principaux écarts sur le dessin fourni. La vue arrière orthographique inclut également le spoiler avant visible sous le plancher. Impossible de valider 98,5 % par vue ou une médiane à 2 mm sur ce relevé manuel (environ 3,6 mm par pixel sur les profils avant recalage, plus de 7 mm sur le dessus). Aucune courbe intérieure certifiée.

Contrôles du générateur sur g1 uniquement. Standard 23 431 triangles et 351 068 octets, xHigh 117 281 triangles et 1 313 380 octets, bruts. 38 groupes et WHEELCLASH 0 sur cinq objets pour chaque qualité. Pas de paquet, de modification des autres modèles ou d’essai en jeu. Rendus et masques hors Git.

## 20 décembre 2026 — g1 · baies, montants et élargisseurs

Départ `fdc49c0`. Sur la base du dessin noir et blanc fourni et des vues Benzin déjà documentées, reprise des sections de tôle du montant A, de la traverse et du pied de pare-brise. Le verre suit les triangles de la baie sur les deux exports. Reprise des angles de la lunette, du montant de déflecteur, des essuie-glaces, du galbe du capot et du haut du hayon. Ajustement des rétroviseurs et de la lèvre avant. Quatre élargisseurs en plastique noir de section radiale estimée à 67 mm au lieu de 47 mm, avec chanfrein et retour progressif. Les ailes sont rentrées pour conserver la largeur nominale. En Standard, largeur hors rétros mesurée aux arches de 1 629,09 mm. En xHigh, correction du pied pour éviter que le moulage suive le repli intérieur de l’aile subdivisée.

Même protocole à 400 px/m et mêmes contours manuels que le jalon précédent. Mesures de silhouette indicatives, sans certification de la phase. Les quatre vues GTI viennent de la pièce jointe. Dessus provisoire sur Mk1 standard 21950.

| Vue | Brut fdc49c0 | Brut actuel | Recalé fdc49c0 | Recalé actuel |
|---|---:|---:|---:|---:|
| Droit | 94,48 % | 93,15 % | 95,08 % | 96,02 % |
| Gauche | 93,98 % | 92,68 % | 95,02 % | 95,82 % |
| Face | 90,40 % | 91,44 % | 96,59 % | 97,59 % |
| Arrière | 88,58 % | 89,75 % | 94,04 % | 95,24 % |
| Dessus générique | 91,65 % | 92,07 % | 95,48 % | 95,97 % |

Les cinq vues recalées progressent. Les deux profils bruts reculent de 1,33 et 1,31 point. Le dessin donne environ 3 650 mm par empattement contre 3 815 mm pare-chocs inclus pour la phase FIA. Le dessus utilise une autre version et les coins de pare-chocs et les rétros divergent. La pente du hayon, le bas des jupes et l’échappement restent les principaux écarts sur le dessin fourni. La vue arrière orthographique inclut également le spoiler avant visible sous le plancher. Impossible de valider 98,5 % par vue ou une médiane à 2 mm sur ce relevé manuel (environ 3,6 mm par pixel sur les profils avant recalage, plus de 7 mm sur le dessus). Aucune courbe intérieure certifiée.

Contrôles du générateur sur g1 uniquement. Standard 22 390 triangles et 341 116 octets, xHigh 115 454 triangles et 1 298 624 octets, bruts. 38 groupes et WHEELCLASH 0 sur cinq objets pour chaque qualité. Pas de paquet, de modification des autres modèles ou d’essai en jeu. Rendus et masques hors Git.

## 21 décembre 2026 — Classics · intégration de La Gouaille (g1)

Codex sur `feat/classics-golf-1979`, PR #117, départ 849322c. Main vérifié à f044bd3. Le bloc Golf est placé avant la dernière entrée de 050f853 pour laisser intact le point d’ajout du journal de main. Aucune fusion ni reprise des autres Classics.

- `blend_cars.py` conserve les formes. Nouveau classement à l’export du pare-brise, de la lunette et des vitrages latéraux en verre déformable, deux feux arrière et deux phares, bras de rétros sur leurs pivots, plaque avant, clignotants et lame sur le pare-chocs avant. Médaillon et lettres avant dans le groupe grille. Le hayon fait partie de la coque (tz nul) et ne possède pas de pivot d’arrachement autonome.
- Blender 4.5.18 Linux, EXPORT=1 CHECKW=1, XQ=0 puis 1. IDS=g1 pour les deux empaquetages et conversions, métadonnées Standard uniquement. WHEELCLASH 0 sur cinq objets et 39 groupes par qualité. Standard 22 390 triangles, DFV 175 898 octets, GLB 1 064 484 octets. xHigh 115 454 triangles, DFV 751 567 octets, GLB 3 637 056 octets. Fidélité non certifiée, voir relevés du 20 décembre.
- `VehicleTypes` et TYPES, catalogues des menus et de la boutique, silhouettes et son. Classics est l’onglet classic. La famille car conserve le comportement de compacte pour les kits, le cockpit et les dégâts. Aucun changement de mode, de prix ou de réglage existant. Masse 810 kg (FIA 5731), quatre cylindres 1,6 l traction. Choix de jeu estimés pour cette compacte légère, couple arcade 295, cinq rapports, pont 3,94, grip 1,04 et boue 0,90. Le joueur conserve ses choix de peinture.
- Le test de paquets Python valide 31 modèles par qualité. Le test Node vérifie 31 demandes en Standard, xHigh et mobile, puis le repli intentionnel de rc. Le contrôle Chromium à froid en Low a sélectionné la seule carte Classics, chargé g1 Standard en HTTP 200 par buildV et mesuré 5,2647 m pour 3,815 × 1,38. Déplacement 1,69 m sous accélération, quatre roues, cockpit 3. Après trois impacts frontaux de référence, pare-chocs, grille avec ses quatre sous-groupes, capot et ailes détachés. Rendu logiciel limité à une image active, Three r128 local et polices distantes bloquées. Aucun résultat de performance ni test Mac Intel.

## 21 décembre 2026 — Classics · conduite et cockpit de g1

Codex, PR #117 en brouillon sur `feat/classics-golf-1979`, suite de 650e94b. La vérification en partie a révélé deux problèmes que le contrôle des paquets ne détectait pas.

- Godot trouvait zéro matériau de découpe car le pare-brise de g1 est déformable. `car_cockpit.gd` reconnaît désormais son groupe `def__glass__glass` pour rasteriser la baie. Sur Web, `ckGolfWindow` ouvre la tôle et la doublure entre les traverses en vue 3, avec marge aux montants. Le verre intérieur conserve ses fissures. Trois programmes WebGL liés avec l’uniforme de découpe actif et bascule hors cockpit puis retour vérifiée.
- Web court-circuitait `buildV` en Fury. Pour g1 uniquement, conservation du DFV et utilisation des tuyaux de bas de caisse du système Fury. Le mode, les prix et les variantes des autres modèles restent inchangés.
- Essais automatisés Linux en partie depuis le menu, accélération réelle et chocs injectés selon le guide. Godot 4.7.2 sans affichage, Chromium et Three r128 local. Rendu Web limité pour les tests fonctionnels, une image en Low à froid et une en cockpit Standard. Ni captures, ni mesure de fluidité. Les premiers contrôles Godot ont utilisé une copie avec compression des textures simplifiée, mêmes scripts et GLB. Second import dans le projet original sans erreur.
- Témoin ht en Low, GLB ht en Nawak sur Godot (6,42 m), buildV ht en Classique sur Web (1,23 m). Les durées de conduite diffèrent entre moteurs. Comparaison Git avec main f044bd3, 120 fichiers des autres véhicules et leurs 30 fiches de métadonnées identiques.
- Web, entrée Classics seule, garage, identifiant sauvegardé, HTTP 200 et identité de l’objet modèle passé à buildV. Après correction, Low Classique 1,21 m, Standard Nawak 1,01 m, xHigh Fury 1,29 m. Quatre roues avec rotation, caméra 3, 39 groupes, longueur 5,2647 m dans chaque cas. Le premier essai Fury sans DFV et l’essai intermédiaire sans tuyaux sont remplacés par celui avec DFV et accessoires.
- Sur chaque moteur et en Low puis xHigh, six chocs sur voitures neuves et perte d’une roue. Dégâts avant, arrière et côté à 90 sur leur axe, coin à 99, gros à 100. Tonneau, quatre canaux de verre affectés, 0,28 Godot et 0,56 Web après la séquence du banc respectif. Les bancs ne donnent pas la même intensité. La grille arrachée garde quatre enfants, dont son décor. En choc de coin le pare-chocs avant part aussi. À l’arrière l’échappement se détache, ainsi que le pare-chocs sur le banc Web. Aucun détachement indépendant du hayon ni de son insigne.
- Godot, sélection de l’unique carte Classics, garage et démarrage Classique. Chargement direct de `res://assets/vehicles/g1.glb` en Low et Standard et de `res://assets/vehicles/xq/g1.glb` en xHigh. Masse 810 kg, traction, quatre roues et contact, longueurs du modèle et du véhicule à 5,2647 m. Après correction dans le projet original, 74 pas en accélération à 60 Hz, Low 5,22 m avec 21 matériaux découpés, xHigh 5,01 m avec 22. En Standard, `tools/regression/cockpit_match.gd -- 1 g1 0 nawak` vérifie 21 matériaux, la désactivation hors cockpit et les adversaires. Premier parcours Fury xHigh 5,01 m avec les accessoires avant la correction cockpit.
- Checklist dans `guides/agents/vehicules.md`. Restent à contrôler visuellement les bords de baie en mouvement et à écouter le son sur matériel cible. Aucun achat ni rechargement complet de profil contrôlé, aucun essai Mac Intel. IoU et lignes intérieures non certifiés. PR laissée à Quentin sans fusion.

## 19 décembre 2026 — Audit 6 · Pare-brise de cy

Codex · `fix/baie-cy` · base `1817b1e` après #113. Godot et Web, uniquement cy. Équilibrage et calcul des dégâts inchangés.

- La tache latérale après tonneau persistait même sans choc sur le Web et disparaissait en masquant la peinture. Essai local de déplacement de la déformation annulé. Le scénario Web « vide » inexistant a été remplacé pour le diagnostic par un essai sans appel au choc. Aucun de ces essais ne modifie le jeu livré.
- Dans `tools/blender/blend_cars.py`, `cy_x` suit la boucle front40 simplifiée à 0,002 avec `cfillg` pour projeter les triangles intérieurs sur la caisse. Le joint reste séparé avec `cpatch`. Les anneaux franchissaient la courbure. [Blender avant en haut et après en bas](guides/audit-corrections/cy-blender.jpg), Cycles CPU 4.3.2, 12 échantillons, vues q/s/rq. Export Standard et XQ avec CHECKW, zéro conflit roue sur cinq objets dans chaque qualité. Avertissement de division NumPy préexistant ligne 6490.
- Dans `docs/veh/{std,xq}/cy.dfv.gz`, seul le groupe verre statique issu des exports est repris avec recalage des offsets via dfv_package pour éviter les écarts de régénération des autres pièces. Les 53 et 51 autres groupes sont identiques en données binaires et attributs hors offsets. Surcoût de 843 et 1 087 triangles, 9 374 et 9 839 octets compressés. Conversion par dfv_to_glb vers `assets/vehicles/cy.glb` et `assets/vehicles/xq/cy.glb` après reproduction exacte des anciens GLB. Dans `assets/vehicles/vehicles_meta.gd`, seule la borne Z haute de boxes.static de cy évolue selon la sortie Standard.
- Nouveau `python tools/regression/cy_glass.py`, fonctions depths et check. Sur 27 rayons par qualité, minimum vitre moins peinture en Z, en mm de jeu. Anciens paquets −20,53 et −9,28 (échec attendu), nouveaux +13,98 et +15,61. Contrôle ponctuel hors encoche du plan. Import Godot headless, scripts de régression cockpit_fit (60 cas High/xHigh, OK) et roof_crush (bosse vitre nulle, sommet −80 mm) réussis.
- [Captures du jeu avant et après](guides/audit-corrections/cy-vitrage.jpg), témoins #113 repris. Bancs tools/damage_test, ids=cy, q=0 puis 3, oneframe=1, tonneau, avant, arriere, cote, coin, gros. 24 sorties sur 24, Godot 4.8 Compatibility llvmpipe et Chromium SwiftShader. Même masque et seuil que #113 après tonneau, pixels clairs Godot Low 18,8 → 0 %, xHigh 2,4 → 0 %, Web Low 5,5 → 0,5 %, xHigh 0,6 → 0,5 %. Indicateur sensible aux reflets. Les pièces éjectées et les livrées varient. Godot signale parfois quatre instances ObjectDB à la fermeture et la V-Sync indisponible.
- Banc temporaire identique à #113, huit voitures ht/cy/jp très abîmées, Godot Low 480×300, cinq images de chauffe et vingt chronométrées. Témoins 2,43 et 2,64 i/s, ici 2,54 et 2,53 i/s. Résultats dans la dispersion observée, sans conclusion sur GPU physique, Mobile ou appareil réel.

## ec · Références de La Tornade

Fiche Ford dans FIA 5466, choix de cotes et limites dans REPRISE.md. Base sans catégorie Classics.

## ec · Coque grise et aileron

Contrôle des volumes et reprise des faces avec les pages 32 et 34. Standard gris 18 426 triangles, WHEELCLASH 0. Mesures du plan indisponibles.

## ec · Bleu métallisé et paquets isolés

Blender 4.3.2, 18 570 / 122 570 triangles, WHEELCLASH 0 y compris contrôle élargi. Chargement isolé Godot et Chromium réussi, détails et poids dans REPRISE.md. Pas de modification des catalogues.

## ec · Optiques corrigées et planche finale

Recentrage des antibrouillards, recadrage des optiques et reprise des baguettes. Standard 18 578 et xHigh 122 578 triangles. WHEELCLASH 0 sur 1 puis 28 objets par qualité. GLB et DFV revérifiés dans Godot et Chromium. Planches sous guides/vehicules. Pas de certification IoU ou courbes sans plan.

## ec · Calandres, hayon, emblèmes fictifs et courbure de traverse

Lecture des deux photos de la fiche de base. À caméra fixe, IoU photo arrière 0,8793 → 0,8950. Les IoU orthographiques restent sans référence. Paquets et planches à actualiser au jalon suivant.

## ec · Paquets et planches après reprise des deux faces

Rendus Blender et gros plans des emblèmes. Contrôles roue à zéro sur 58 objets dans chaque qualité. Godot et Chromium en isolation, 22 100 et 128 904 triangles. Gain IoU photo positif pour 81 décalages de ±4 px, aucune certification sur plan.

## ec · Profil et relief des deux calandres

Lamelles en L, épaules, baies, ailes, seuils et aileron repris. Sur le même masque manuel FIA, 91,17 → 95,09 % à caméra recalée, 89,50 → 90,77 % avec la caméra initiale. Voir REPRISE.md pour la sensibilité et les limites. Régénération des paquets et planches en cours.

## ec · Correction du bouclier, contrôles élargis et planches finales

Station basse ajoutée à 235 mm du nez, CHECKW étendu pour ec, 70 objets et zéro conflit dans les deux qualités. Godot et Chromium en isolation, 24 076 et 129 028 triangles. Comparatif de profil et de calandre dans guides/vehicules/ec-profil.jpg. IoU sur la photo recalée 95,09 %, sur la projection initiale 90,75 %.

## 19 décembre 2026 — Classics · première coque neutre p9

Codex, feat/classics-205-gti-19 depuis a73fcf6. Suite au pilote décrit dans guides/classics.md, catégorie jouable absente de main (#117 ouverte). Aucun changement Web ou Godot. Dans tools/blender/blend_cars.py, nouvelle fiche SPEC0, GAME, RK et EXH pour Échappée belle. wheel appelle rim_p9 pour les huit ajours. p9_x habille la coque indépendante sans inscriptions. Les boîtiers projetés corrigent les phares occultés. Le bandeau arrière reste sur la coque pour séparer son pivot de la calandre (axe longitudinal de celle-ci passé de 0,023 à 1,779 m).

- [FIA A 5325](https://historicdb.fia.com/car/peugeot-205-gti-1900) p. 2, art. 202–209, mm ±1 % hors tout 3705, largeur aux axes 1589/1576, empattement 2422, porte-à-faux 680/603. [N 5325](https://historicdb.fia.com/car/peugeot-205-gti-1900-0) p. 2 art. 207–208, voies maximales 1384/1344 provisoires, garde minimale sous échappement distincte de la série.
- [Nicolas Liszewski, L’Automobile Sportive](https://www.automobile-sportive.com/guide/peugeot/205gti1l9.php), historique et fiche technique, AM89 après changement de planche de bord et avant clignotants blancs et feux fumés de 1990. 6×15 ET19, 185/55 VR15, 915 kg annoncés. Pas de reproduction des photos.
- Cloud bpy 4.5.18 LTS, DF_TEX=assets/textures, témoin ht puis p9. EXPORT=1 CHECKW=1 XQ=0 puis 1, WHEELCLASH 0 chacun, 38 groupes, 17908/114588 triangles. IDS=p9 pack_veh et dfv_to_glb hors dépôt, DFV 143042/753677 octets.
- Étude provisoire. Hauteur 1355 mm estimée. Plan indépendant, IoU, courbes, documentation Peugeot France, teinte, baies, habitacle, finition, roues en jeu et essais de dégâts restent à vérifier.

## 19 décembre 2026 — Classics · lunette et groupes optiques p9

Codex, feat/classics-205-gti-19 depuis fd7d339. Dans tools/blender/blend_cars.py, SPEC0(p9) élargit la base de lunette auparavant pincée en avançant la transition de section du pavillon, rapproche les sièges du tableau de bord et ajuste le bord des baies. p9_x remplace le vitrage opaque du rendu par un verre mince et affecte à l’export les matériaux de clignotants et de feux nécessaires à la classification des groupes. Aucun changement de moteur.

Cloud bpy 4.5.18 LTS, quatre orthos ORTHO=1 PPM=300, deux trois-quarts et deux détails, ZEBRA=1 ONLY=body qh,rq,t. Les bandes se déforment près des angles du capot et des baies. Reflets et habitacle à reprendre. EXPORT=1 CHECKW=1 XQ=0 puis 1, WHEELCLASH 0 chacun sur cinq objets, 41 groupes dont six groupes lumineux. Standard 17 996 triangles, DFV 145 328 octets, GLB 848 216. xHigh 114 292 triangles, DFV 749 329 octets, GLB 3 536 896. Vérification des en-têtes et index IDS=p9 hors dépôt. Arbre syntaxique Python identique à a73fcf6 après retrait des seuls ajouts p9. Les limites documentaires et moteur du premier lot demeurent.

## 19 décembre 2026 — Classics · raccords de p9

Codex sur feat/classics-205-gti-19 depuis fcaa17c. Dans tools/blender/blend_cars.py, SPEC0(p9) reprend nez, pavillon, longueur des custodes et hauteur des arches. p9_x corrige les élargisseurs interrompus en sondant la peau 18 mm plus loin puis en ramenant le profil à la lèvre. Les joints suivent la frontière des vitrages. Ajout des découpes de capot et hayon, balais, deux inserts aveugles et logements vierges suivant les photos A/B de la [fiche 5325 A p. 1](https://historicdb.fia.com/car/peugeot-205-gti-1900). Aucun logo ni texte.

[Auto titre](https://www.autotitre.com/fiche-technique/Peugeot/205/GTI_1.9/1987-1993) indique 371 × 157 × 135 cm et 880 kg, contre 915 kg chez Liszewski. Conserver les axes FIA et viser 1,35 m de haut sans trancher la définition de masse. [CarJager, exemplaire français de 1989 restauré](https://www.carjager.com/acheter/voiture-collection/peugeot-205-gti-CJVYT0210230951GYM.html) recoupe le 1.9, les 130 ch et le volant à gauche. Pas de licence ouverte identifiée. Cloud bpy 4.5.18 LTS, RX=540 SPP=3 VIEWS=q,s,rq, inspection avant/après des arches. Formes estimées sans validation métrique indépendante. Aucune intégration Web ou Godot.

## 19 décembre 2026 — Classics · graphite et exports isolés p9

Codex sur feat/classics-205-gti-19 depuis 71d7de9. Dans tools/blender/blend_cars.py, SPEC0(p9) et p9_x passent du gris neutre au graphite métallisé, avec plastiques, joncs, velours, instruments, vitrage mince en studio, clignotants orange et feux segmentés. [CarJager, 1.9 de 1987](https://www.carjager.com/acheter/voiture-collection/peugeot-205-gti-1-9-CJVCL0303260834JNG.html) rapporte la teinte graphite d’origine MOTW sur un exemplaire repeint. Approximation visuelle sans nuancier France AM89. Les textures d’éclairage en jeu restent celles du pipeline. Les stries en studio et les jantes de 15 pouces ne sont pas incluses comme géométrie des paquets de caisse.

La première passe habillée mesurait 3748,6 mm en Standard. Les extrémités de la coque sont rentrées sous les boucliers et les joncs suivent leur contour. Empattement inchangé à 2422 mm. Sommets DFV visibles hors rétroviseurs et échappement, longueur × largeur × hauteur au sol en mm, Standard 3704,8 × 1588,4 × 1349,6 et xHigh 3704,2 × 1586,9 × 1347,7. Le modèle a été mesuré indépendamment de ses métadonnées. Aucune mesure IoU ou d’écart de courbes sans plan indépendant précis.

Cloud bpy 4.5.18 LTS, EXPORT=1 CHECKW=1 XQ=0 puis 1, WHEELCLASH 0 chacun (coque et quatre extensions), 46 groupes contre 41. IDS=p9 pack_veh.py et dfv_to_glb.py vers dossiers isolés. Comparaison à fcaa17c après réduction de la résolution des panneaux optiques de 48 à 36 échantillons demandés. Standard 19 556 triangles (+8,67 %), 158 251 octets DFV (+8,89 %), 940 680 GLB (+10,90 %). xHigh 115 924 triangles (+1,43 %), 774 892 octets DFV (+3,41 %), 3 682 980 GLB (+4,13 %). Vérification des indices, en-têtes, index et métadonnées p9, facteur Godot 1,38 conservé. Arbre syntaxique hors p9 inchangé. Pas de mesure FPS, de chocs ni de parcours de jeu, catégorie Classics absente de main a73fcf6.

## 19 décembre 2026 — Classics · profil et phase de p9

Codex, feat/classics-205-gti-19 depuis 1ce2ea5, graphite sauvegardé hors dépôt. [Brochures Peugeot](https://www.site.205gticlubdefrance.fr/brochures) 1987 à 1990, notamment 89 p. 2, 3 et 5 (édition belge), 88 p. 7–9 et 90 p. 7–8. Leurs colonnes 130 donnent 2420 mm entre axes, voies 1383/1344, 880 kg en ordre de marche. [FIA 5325 A](https://historicdb.fia.com/node/63429) p. 1–2 indique 2422 mm et 1589 mm de largeur. Largeur maximale conservée selon FIA et Peugeot 90, contre 1572 en 88/89. Le [dessin 1991](https://getoutlines.com/blueprints/17673/1991-peugeot-205-gti-1.9-hatchback-blueprints) 500 × 300 sert au profil commun uniquement. Sans validation IoU ou courbes.

Dans tools/blender/blend_cars.py, GAME et SPEC0(p9) adoptent les axes série et raccourcissent le pavillon trop long. p9_custode entraîne le joint avec le verre, p9_x recale les inserts, le becquet et le hayon auparavant trop droit. Les H1 jaunes et les clignotants arrière verticaux remplacent les projecteurs blancs de studio et la découpe horizontale erronée. Aucun insigne. Cloud bpy 4.5.18, avant/après en gris sous lumière rasante, profil, face, dos, trois-quarts. Deuxième passe sur le coin bas de custode. EXPORT=1 CHECKW=1 XQ=0 puis 1, WHEELCLASH 0 pour les deux, 19664 et 119648 triangles. Paquets et GLB IDS=p9 isolés. Pas de modification Web ou Godot.

## 19 décembre 2026 — Classics · habitacle et contrôle final de p9

Codex, feat/classics-205-gti-19 depuis b694b05. Dans tools/blender/blend_cars.py, p9_x ajoute les deux appuis-tête de la 130 (brochure Peugeot 89 p. 3) et comble le vide visible sous le casque en profil. Comparaisons avec 1ce2ea5 hors Git, cinq cadrages identiques en gris sous lumière rasante et en graphite studio, zébrures ONLY=body. Les angles de custode et la profondeur des optiques restent estimés.

Cloud bpy 4.5.18 LTS, EXPORT=1 CHECKW=1 XQ=0 puis 1, WHEELCLASH 0 chacun. IDS=p9 pack_veh.py et dfv_to_glb.py dans deux dossiers isolés. 47 groupes. Standard 20 012 triangles (+2,33 % depuis 1ce2ea5), DFV 163 520 octets, GLB 963 216. xHigh 120 556 (+4,00 %), DFV 812 537, GLB 3 807 164. Index, contenu, alignements et facteur 1,38 vérifiés. Arbre syntaxique hors p9 inchangé. Pas de modification ou d’essai en jeu Web/Godot.

## 19 décembre 2026 — Classics · insignes de p9

Codex, feat/classics-205-gti-19 depuis b491877. Dans tools/blender/blend_cars.py, p9_x ajoute le lettrage GTI rouge sur les deux inserts bas de custode et le lettrage argenté sur la plaque de présentation avant, en référence à la brochure 1989 p. 2–3. Une tête de félin originale est fixée sur la calandre. Aucun nom de marque. L'ajout suit les supports et le lettrage avant et l'emblème sont rattachés aux groupes du bouclier et de la calandre.

Cloud bpy 4.5.18, gros plans avant et custode. Exports isolés IDS=p9, Standard 20 191 triangles et xHigh 120 939, WHEELCLASH 0 dans les deux qualités. Contenu, alignements et facteur Godot contrôlés. Arbre syntaxique hors p9 inchangé. Pas de test en jeu.

## 19 décembre 2026 — Classics · faces avant et arrière de p9

Codex, feat/classics-205-gti-19 depuis le commit local 37f2c93. Dans tools/blender/blend_cars.py, p9_hull reprend le masque avant, la profondeur des jupes et les coins de la lunette. SPEC0(p9) réserve une largeur de pavillon progressive aux deux extrémités. p9_x redessine calandre, projecteurs, prises d’air, boucliers, logements de feux et bandeau arrière. Graphite, GTI et emblème fictif conservés. Comparaison aux [brochures 1988, 1989 et 1990](https://www.site.205gticlubdefrance.fr/brochures) et aux photos A/B de la [fiche FIA 5325](https://historicdb.fia.com/node/63429). La géométrie des détails est estimée et le quatre-vues 1991 reste un repère de forme.

Cloud bpy 4.5.18 LTS, comparaisons face, dos et trois-quarts à caméras et éclairage fixes. Les réflecteurs derrière le verre et le dégivrage sont rendus sous Blender. Les paquets gardent les matériaux lumineux existants. EXPORT=1 CHECKW=1 XQ=0 puis 1, WHEELCLASH 0 pour les deux. Standard 20 421 triangles contre 20 191 au départ, DFV 169 612 octets. xHigh 120 187 contre 120 939, DFV 824 172 octets. Les deux paquets isolés et leurs GLB ont été vérifiés. Longueur DFV hors rétroviseurs et échappement, 3707,6 mm et 3707,0 mm. Arbre syntaxique hors p9 inchangé. Pas de score IoU ni de test en jeu.

## 21 décembre 2026 — Classics · intégration de p9

Codex, branche empilée sur affffa9, base provisoire PR 117. Les quatre paquets proviennent de 778a174 et sont identiques aux exports déjà contrôlés. Ajout p9 aux catalogues Web et Godot, données traction, silhouette, son, boutique et index. En Fury Web, p9 utilise son DFV. Aucun autre véhicule modifié.

Tests sur Linux. test_dfv_packages.py et test_web_vehicle_packages.js réussis pour 32 véhicules et les deux qualités. Godot 4.7.2 import headless, test Standard en sauvegarde isolée. Sélection g1 et p9, showroom GLB respectifs, garage p9, 4,93 m parcourus, cockpit activé et choc 100 → 85,74. Le test a explicitement rafraîchi le showroom après sélection. Chromium Standard, sélection g1 et p9, garage et DFV p9 vérifiés, conduite, cockpit et choc 100 → 83,6. Constructeur Fury Web vérifié avec DFV p9. Pas de test mobile ou de campagne de chocs.

## 19 décembre 2026 — Interface · Fonds de chargement

Dot · `ui/fonds-chargement` · base `050f853` · Web et Godot.

- **Avant :** la petite plaque était affichée sur fond brun au démarrage et lors des rechargements ; le Web n’affichait pas d’écran lors de la construction d’une partie.
- **Web · `docs/index.html` :** `ldShow` affiche le visuel intégral existant (`icons/cover.webp`, opacité 38 %) à l’ouverture ; `reloadTo` et `startGame` emploient l’aperçu de l’arène choisie (42 %). Le choix survit au rechargement de page, le fondu d’un écran précédent ne peut pas masquer le suivant (`ldFade`, `ldDone`). Deux images de navigateur laissent apparaître l’écran avant la construction du match ; pas de délai artificiel ni d’envoi d’état réseau avant que la partie soit construite (`loop`).
- **Godot · `LoadingScreen._init/_add_art`, `Main._show_menu/_start_match` et `MainMenu.reload_with` :** même distinction démarrage/arène, textures existantes réutilisées. Le premier écran du moteur (`assets/branding/splash.png`) reprend aussi l’illustration de l’icône à 38 %. La qualité graphique conserve l’écran neutre. Aucun changement de modèle, d’arène, de physique ou de préréglage.
- **Contrôles :** `node --check` sur les scripts Web, `git diff --check`. Chromium 131 SwiftShader en Low : ouverture, choix du Parking, entrée en partie jusqu’au compte à rebours, aucune erreur JavaScript. Captures Chromium 960×540 et 390×844, visuels de démarrage, Parking et City décodés et lisibles. Godot 4.8 headless : test ciblé du logo, des huit aperçus, du fond neutre et de la fin du fondu, réussi sans erreur de script.
- **Reprise :** PR dédiée, sans fusion. Safari/iPhone physique, multijoueur et rendu sur les binaires Mac/Windows non testés ; la modification native apparaîtra dans le prochain export.
## Classics a6 · Références
Cotes Toyota, masse et trains à confirmer. Voir guides/a6.md.
## Classics a6 · Coque grise
Profil et trois-quarts rendus. Volant et pilote à droite. Voir guides/a6.md.
## Classics a6 · Phares et premier contrôle
Deux poses Blender et groupes popupL/R, premier WHEELCLASH nul dans les deux qualités. Catalogue FCMVF retrouvé. Voir guides/a6.md.
## Classics a6 · Recalage Toyota et exports individuels
IoU profil 0,9170 → 0,9558, face 0,9103 → 0,9375, arrière 0,9127 → 0,9400, dessus 0,9714 → 0,9727. Courbes millimétriques non certifiables. WHEELCLASH 0/0, Godot et chargeur Web isolés validés. Voir guides/a6.md.
## Classics a6 · Planche mobile et relevés des courbes
Planche 1400 × 4220 relue à 390 px, phares sans intersection aux deux poses. Médiane indicative 9,25 mm sur huit contours, 1/2/5 sous 2/4/10 mm. Paquets isolés et commandes dans guides/a6.md. Voir guides/a6.md.

### 2026-12-19 · Codex · feat/classics-supercinq-gt-turbo · a73fcf6
guides/s5.md introduit la fiche absente et sépare données constructeur, homologation et estimations. Lecture des branches et références, aucun changement runtime.

### 2026-12-19 · Codex · feat/classics-supercinq-gt-turbo · 94a5131
tools/blender/blend_cars.py ajoute GAME, RK, EXH, SPEC0 et s5_x pour la coque indépendante. guides/s5.md précise la monte et les corrections. Blender 4.3.2, vues grises q/rq et quatre orthos, zébrures, débruitage désactivé sur copie temporaire (OIDN absent). Recouvrement ouvert, aucune inscription Web/Godot.

### 2026-12-19 · Codex · feat/classics-supercinq-gt-turbo · a056fed
Suite coque. tools/blender/blend_cars.py, s5_x, rim_s5, wheel et SPEC0 ajoutent la peinture, les optiques, les groupes déformables et la jante atelier. Supports rattachés aux rétroviseurs. guides/s5.md décrit la conversion. Exports isolés Web/Godot, WHEELCLASH 0 deux fois, 12 pivots et indices contrôlés, 17 792 / 103 576 triangles. Essais de chocs en cours hors dépôt, Classics absent.

### 2026-12-19 · Codex · feat/classics-supercinq-gt-turbo · 66ea55d
Révision des faces demandée après le premier rendu. tools/blender/blend_cars.py, s5_bumper et s5_faces remplacent les blocs par des sections balayées et des optiques inclinées. SPEC0 et s5_x ajustent calandre, capot, moulures et lunette. Contrôle Blender gris des six vues, comparaison aux twinner 001 et 003, pas encore réexporté. Web initial expiré à 30 s, Godot en import.

### 2026-12-19 · Codex · feat/classics-supercinq-gt-turbo · 15f8133
Après 15f8133, demande de logos et portraits texturés. tools/blender/blend_cars.py, s5_badges, s5_faces, s5_materials, s5_studio_glass, s5_x, SPEC0 et EXH. Ajout des inscriptions, vernis, réflecteurs et mode studio, alignement des feux et sortie. guides/s5.md consigne les écarts. Validation DFV/GLB s5 à AO 28, 12 pivots, indices, WHEELCLASH nul sur 23 objets par qualité. Bancs hors dépôt en cours avec fiche provisoire.

### 2026-12-19 · Codex · feat/classics-supercinq-gt-turbo · b7c29d7
Suite b7c29d7. Le quatre-vues 19583 suggère un porte-à-faux avant de 618 mm. tools/blender/blend_cars.py GAME, s5_bumper, s5_x, SPEC0 avancent les deux essieux de 84 mm, raccordent les jupes et déplacent le montant B. guides/s5.md consigne relevés et limites. Nouveaux contrôles indépendants s5 Web/Godot, WHEELCLASH 0 et 12 pivots, 20 784 et 109 880 triangles, IoU ouverte. Essais sur version antérieure à renouveler.

### 2026-12-19 · Codex · feat/classics-supercinq-gt-turbo · b6f213e

- Reprise des validations de `s5` sans changement de la géométrie ni des paquets. Portrait avant HD conservé et portrait arrière HD terminé. Planche gris/blanc à cadrage identique, planche des quatre orthos et zébrures, puis ZIP des quatre paquets et des preuves assemblés hors dépôt. `guides/s5.md` consigne les 36 captures à 480 × 300 sur copie temporaire, neuf dans chaque combinaison Web/Godot Low/xHigh. Les six chocs Godot xHigh manquants ont été repris séparément. La catégorie, le raccordement des roues en jeu et le réglage dynamique restent à intégrer quand Classics sera disponible.

### 2026-12-19 · Codex · feat/classics-supercinq-gt-turbo · ded1ced

- Fin des mesures Godot et Web sur logiciel, témoin `ht` et véhicule `s5`. Huit voitures endommagées en Low, une en xHigh après interruption des premiers essais xHigh trop lents. Les quatre séries de comparaison terminent avec le code zéro. Protocole, cadences et limites consignés dans `guides/s5.md`. Planche et ZIP finalisés hors dépôt. Aucun changement de code ni de paquet à ce jalon. PR brouillon, aucun raccordement à la catégorie sur main.

## 19 décembre 2026 · La Bavaroise e3 · Codex
Branche feat/classics-bmw-m3-e30, départ a73fcf6. Véhicule absent. guides/e3.md et REPRISE.md consignent les sources et la mesure du profil. Identifiant vérifié sur les branches distantes. Aucun changement Web ou Godot.

## 19 décembre 2026 · La Bavaroise e3 · Codex
Branche feat/classics-bmw-m3-e30, départ 4c729f4. Suite au calage. tools/blender/blend_cars.py ajoute GAME/RK/EXH, SPEC0 et e3_x au générateur Web/Godot, sans inscription au catalogue. Preuves et réserves dans REPRISE.md. Dénoyautage OpenImageDenoise indisponible, contrôles Cycles sans débruitage.

## 19 décembre 2026 · La Bavaroise e3 · Codex
Branche feat/classics-bmw-m3-e30, départ 5dc2766. Suite à la coque grise, tools/blender/blend_cars.py affine e3_x et SPEC0, ajoute rim_e3 via wheel pour les roues studio et rattache les pieds aux rétros. Paquets Web/Godot indépendants produits en répertoire temporaire, sans modification des index partagés. Voir guides/e3.md et REPRISE.md pour les mesures. Le premier essai GLTFDocument direct en _init a planté (signal 11). Import éditeur isolé puis instanciation PackedScene réussis pour les deux GLB. Pas de test en jeu.

## 19 décembre 2026 · La Bavaroise e3 · Codex
Branche feat/classics-bmw-m3-e30, départ 744de82. Suite à 744de82. REPRISE.md consigne les SHA, contrôles et limites de livraison. Quatre orthos à 800 px/m, comparaison à deux photos BMW M, courbes partielles non certifiées. Chargement isolé Web Chromium 156 et Godot 4.7.2 différé réussi pour les deux qualités. JPG relu et unzip -tq réussi, iPhone physique non testé. Aucun autre modèle ni catalogue modifié.

## 20 décembre 2026 · La Bavaroise e3 · Reprise des faces

Branche feat/classics-bmw-m3-e30 depuis 13aa36d, PR brouillon #122. Les deux photos de série dans l’axe fournies par le propriétaire ont servi à revoir le nez, les retours des boucliers, la lecture de la calandre et des quatre phares, les optiques arrière et la traverse du coffre. tools/blender/blend_cars.py remplace les anciennes formes assemblées de e3 par des sections cintrées et une lame profilée. Cotes principales et matériel roulant repris du jalon précédent. guides/e3.md recense les volumes et la distinction studio/export.

Exports isolés Standard 28 052 triangles, xHigh 136 240. WHEELCLASH e3 0 pour les deux, y compris au contrôle complémentaire des 159 objets. Les deux DFV gzip passent le chargeur Chromium 156 (50 groupes et ×1,38 une seule fois). Indices, pivots, quatre feux par face et sept ensembles détachables vérifiés par comparaison DFV/GLB. Le raccordement au catalogue et les tests en jeu restent en attente du socle Classics.

## 20 décembre 2026 · La Bavaroise e3 · Joncs de pare-chocs

Depuis 0cb9e46 sur feat/classics-bmw-m3-e30. e3_bumper utilise le même retour pour la peinture et le jonc noir. La bande est décalée de quelques millimètres pour éviter qu’elle affleure sous la peau peinte en vue axiale. Exports std/xq régénérés, 28 052 et 136 240 triangles, WHEELCLASH 0 et contrôle étendu à 159 objets réussi. Les pivots et la conversion ×1,38 passent le contrôle, Chromium charge les 50 groupes et Godot 4.7.2 instancie les 50 maillages de chaque qualité en isolation. Pas de test en jeu.

## 20 décembre 2026 · La Bavaroise e3 · Finition de la calandre

Depuis e0ce0e8 sur feat/classics-bmw-m3-e30. e3_faces raccourcit les ailettes de la calandre pour les garder sous le cadre lorsque ses bords se resserrent. Standard 27 932 triangles, xHigh 136 000. WHEELCLASH 0 sur la coque et les 159 pièces visibles dans les deux qualités. Indices et pivots vérifiés, DFV chargé sous Chromium 156 et GLB sous Godot 4.7.2 pour les deux qualités. Exports isolés hors catalogue.

## 20 décembre 2026 · La Bavaroise e3 · Portraits avant et arrière

Source 3708af9. Planche v2 JPG et deux portraits, géométries avant/après à cadrage constant, paires gris/matières et ZIP des contrôles remis dans le chat. Cycles CPU, 36 échantillons face et 44 dos, ciel Poly Haven CC0. Planche relue à 390 px, ZIP contrôlé par unzip -tq. Les preuves et poids des paquets isolés sont dans REPRISE.md et guides/e3.md. Matériaux de studio réservés aux portraits. Aucune mesure millimétrique ni essai en jeu réalisé à ce jalon.

## 20 décembre 2026 · La Bavaroise e3 · Recouvrement et placement des baies

Depuis 54d44ce, PR brouillon #122. Les quatre masques GetOutlines 6773 ont été relevés et verrouillés avant correction. tools/blender/blend_cars.py recale les profils du capot et du pavillon, les baies, les montants, les optiques, la calandre, les boucliers et la traverse. Le profil de section s’élargit vers le pied des deux baies avec une fonction propre à e3. La peau du nez est dégagée sous les pièces rapportées et les ouvertures de pare-chocs suivent la surface. Les valeurs par défaut de Hull sont conservées.

IoU face 90,42 → 92,75 %, dos 91,92 → 93,72 %, profil 93,88 → 97,30 %, dessus 97,15 → 98,13 %. Mesures à 800 px/m. Médiane des écarts moyens par courbe 26,9 → 16,8 mm sur douze relevés indicatifs. Le plan est trop peu défini pour certifier les millimètres et les deux masques axiaux ne permettent pas d’atteindre simultanément 97 %. Standard 27 920 triangles, xHigh 141 480, WHEELCLASH 0 et contrôle étendu à 159 objets. Les deux DFV et GLB passent les vérifications d’indices et de pivots à l’échelle ×1,38 ainsi que les chargements isolés Chromium 156 et Godot 4.7.2. Aucun test de conduite, de chocs ni de FPS à ce jalon.

## 20 décembre 2026 · La Bavaroise e3 · Preuves du recouvrement

Depuis 73a2235. REPRISE.md consigne le SHA source et les empreintes des trois fichiers remis. Planche relue à 390 px, deux portraits vérifiés, archive contrôlée avec unzip -tq. Les rapports contiennent les douze courbes, les quatre centres d’optique, les masques avant/après et les paquets indépendants.

## 20 décembre 2026 · La Bavaroise e3 · Quatre montants de pare-brise et de lunette

Depuis 081dc17, PR #122. Les bords des deux baies présentaient des pincements dans les raccords de montant. Dans tools/blender/blend_cars.py, Hull.half utilise désormais pour e3 les demi-largeurs définies par e3_bay_edge pour placer le bord du verre et le cadre sur la même section. e3_bay_seals remplace les bandes transversales par un joint conforme sur chaque baie. Les deux côtés descendent du même profil. Les joints de porte et de custode sont conservés.

IoU face 92,75 %, dos 93,72 %, profil 97,31 %, dessus 98,13 % sur les mêmes masques. Absence d’inversion vérifiée sur 301 sections par baie et par qualité. Comparaison numérique des 27 groupes d’optiques et de pièces détachables avec le jalon précédent, triangles et pivots identiques. Standard 28 148 triangles et xHigh 142 332, WHEELCLASH 0 à chaque qualité, contrôle complémentaire de 155 objets. Exports isolés et chargement vérifié sous Chromium 156 et Godot 4.7.2. Les essais en jeu attendent le socle Classics.

## 20 décembre 2026 · La Bavaroise e3 · Gros plans des montants

Source 396dfee. Planche JPEG de 1 440 × 1 610 relue et ZIP contrôlé avec unzip -tq. Les gros plans comparent la géométrie à caméra et lumière constantes. Le pare-brise de face passe de 8,9 à 6,6 mm d’écart moyen indicatif au tracé. Le bord du verre du montant C en profil reste à environ 21 mm selon ce plan peu défini. Les fichiers, les SHA et les limites sont consignés dans REPRISE.md.
## 20/12/2026 · Codex · feat/classics-lancia-delta-evo1 · depuis 9e0a387
- tools/blender/blend_cars.py, nouvelle fiche d1_spec appelée par SPEC0, entrées GAME/RK/EXH, hood_d1 et d1_x. Ajout isolé de la coque cinq portes, du relief de capot, des faces et du becquet pour les futurs paquets Web et Godot. Aucune inscription au catalogue.
- Blender 4.3.2, contrôle gris des quatre orthos, deux perspectives axiales, q/rq et lumière rasante. Après révision des prises d’air, vitrages, boucliers et pieds du becquet, CHECKW à zéro en Standard/xHigh. BVH hors dépôt, chaque pied intersecte hayon et lame (12/8 et 36/12 paires de triangles). Pas de contact des pneus avec boucliers et bas de caisse. Ni IoU ni essai en jeu.

## 20/12/2026 · Codex · feat/classics-lancia-delta-evo1 · depuis b21dc2f
- tools/blender/blend_cars.py, wheel et rim_d1 pour la roue de studio, d1_spec et d1_x pour le vernis uni, les optiques, le vitrage, la calandre, les montants et le bandeau arrière. Première génération de docs/veh/std/d1.dfv.gz, docs/veh/xq/d1.dfv.gz, assets/vehicles/d1.glb et assets/vehicles/xq/d1.glb uniquement. guides/d1.md décrit la procédure et le raccordement AWD en attente.
- Blender 4.3.2 CHECKW 0/0, 29 172 et 238 648 triangles. Chargeur Web loadVehicle sous Node et import GLTFDocument Godot 4.7.2 isolés, 58 groupes par qualité. Comparaison de tous les sommets et pivots DFV/GLB à ×1,38, écart maximal inférieur à 0,000001 m. Dix groupes lumineux symétriques, UV présents. Contacts des supports reconfirmés. Aucun changement de catalogue ni test en course faute de Classics sur main.

## 20/12/2026 · Codex · feat/classics-lancia-delta-evo1 · depuis 9d8040d
- La vue de dos laissait apparaître un triangle sombre du fond de caisse au centre du bouclier. tools/blender/blend_cars.py, d1_inner_ends branché par d1_spec rentre les extrémités sous les boucliers. Régénération exclusive des quatre paquets d1 de l’entrée précédente, mêmes chemins. guides/d1.md consigne les écarts aux photos.
- Nouvelle vue Blender de dos sans traversée. WHEELCLASH 0/0, contacts des deux supports maintenus, mêmes triangles et groupes. Relecture Node avec le chargeur Web, Godot headless et comparaison des coordonnées et pivots répétées avec succès. Pas de certification IoU ni de validation dynamique.

## 20/12/2026 · Codex · feat/classics-lancia-delta-evo1 · depuis 518a45b
- tools/blender/blend_cars.py, nouvelle géométrie isolée d1 via d1_panel, d1_aperture, d1_front, d1_rear, d1_profile et d1_vents. d1_x conserve les matières et orchestre les pièces. d1_inner_ends dégage les ouvertures et d1_spec reprend la ceinture, la section des ailes, la fenêtre et le montant arrière. Remplace les inserts rectangulaires et les bandeaux rapportés après comparaison à la série Benzin d’une Evo I 16V française de 1992. Conserve les cotes de jeu et le rouge uni.
- Régénère les seuls quatre paquets d1 Web et Godot. Blender 4.3.2 donne 29 606 / 228 238 triangles et WHEELCLASH 0 / 0. Contrôle BVH des pneus contre les deux boucliers et les bas de caisse à zéro. Contacts becquet/hayon et becquet/lame vérifiés pour les deux pieds. Chargeur Web sous Node et import isolé Godot 4.7.2 réussis avec 58 groupes chacun. Positions et pivots GLB comparés avec le DFV à ×1,38, écart maximal inférieur à 0,000001 m. Dix groupes lumineux symétriques avec UV.
- guides/d1.md décrit les corrections, les estimations de forme et la source. main reste f044bd3 sans Classics. Sélection, dégâts et performances en course toujours en attente du raccordement.

## 20/12/2026 · Codex · feat/classics-lancia-delta-evo1 · depuis dd858e6
- tools/blender/blend_cars.py, d1_front réunit le cadre chromé de la calandre et ajoute un filet rouge de matière propre et un maillage à deux directions. d1_rear reprend le décrochement du bouclier, le crochet, la niche, les éclaireurs, la serrure et le trajet de l’essuie-glace, et d1_spec prolonge le vitrage arrière. Les comparaisons Benzin font apparaître les écarts résiduels aux angles des boucliers et de la baie arrière.
- Régénération des quatre paquets d1. Blender 4.3.2 donne 30 260 / 229 508 triangles et WHEELCLASH 0 / 0. Les deux appuis du becquet recoupent la coque puis la lame à 18/12 en Standard, 46/18 en xHigh. Dix rayons axiaux atteignent les dix lentilles au centre avant toute autre surface dans chaque qualité. Chargeur Web sous Node et import isolé Godot réussis, 58 groupes. Coordonnées et pivots correspondent au facteur 1,38 à moins d’un micromètre.
- guides/d1.md actualise les résultats et les limites. Planche JPG relue à 390 px, cinq superpositions Benzin en perspective, quatre orthos et lumière rasante. IoU non certifié. La base Classics n’a pas changé.

## 20/12/2026 · Codex · feat/classics-lancia-delta-evo1 · depuis af11da5
- tools/blender/blend_cars.py, Hull.build utilise un rappel de forme optionnel réservé à d1. d1_pillars et d1_spec corrigent le fruit des montants, le cadre de toit et la découpe oblique de custode. d1_profile recale montants, joints et poignées. d1_front reprend le trapèze et les courbes des deux grilles. d1_rear remonte les éléments de façade après contrôle des lignes internes sur les photos Benzin. guides/d1.md consigne méthode et limites.
- Régénération des seuls docs/veh/{std,xq}/d1.dfv.gz et assets/vehicles/{,xq/}d1.glb. Blender 4.3.2 donne 31 890 / 252 522 triangles et WHEELCLASH 0 / 0. Visibilité axiale des dix optiques dans chaque qualité. Appuis sur hayon et lame contrôlés par intersections BVH. Chargeur Node du Web et import Godot 4.7.2 réussis, 58 groupes. Pivots et positions GLB à ×1,38, écart maximal inférieur à un micromètre. Contrôle photo sur cinq perspectives avec contour extérieur et limites intérieures des matériaux. Sans certification IoU ni validation dynamique en course.

## 20/12/2026 · Codex · feat/classics-lancia-delta-evo1 · depuis 4720ac6
- tools/blender/blend_cars.py, d1_profile, d1_pillars et d1_spec reprennent les quatre portières, le pli médian, l’épaule, les poignées, les montants et rétroviseurs. Suppression des rainures verticales en double et raccord du joint arrière au passage de roue. d1_front et d1_rear ajustent les coins du bouclier et le becquet. guides/d1.md consigne le recalage sur Benzin et ses limites.
- Seuls docs/veh/{std,xq}/d1.dfv.gz et assets/vehicles/{,xq/}d1.glb sont réexportés. Blender 4.3.2 donne 33 540 / 251 450 triangles, WHEELCLASH 0 / 0. Joints et pneus sans intersection BVH, deux appuis du becquet au contact de la caisse et de la lame. Dix optiques visibles par qualité. Chargeur Web sous Node et import Godot 4.7.2 réussis, 60 groupes, pivots et positions vérifiés à ×1,38. Cinq recouvrements visuels, IoU non certifié. Aucun essai dynamique, Classics absent de main f044bd3.
- Passation depuis 7031a41. REPRISE.md indique le SHA du modèle vérifié et la suite du raccordement. Planche studio relue à 390 px, comparatif des portes, cinq projections et deux archives contrôlées hors dépôt.

## 2026-12-20 · Codex · feat/classics-mercedes-190e-evo2 · 6aceb2e

guides/w2.md ouvre le dossier absent de main. Fiche 5505 Mercedes contrôlée contre 5515 et galerie Supercar Nostalgia. Aucun export ni essai moteur à ce stade.

## 2026-12-20 · Codex · feat/classics-mercedes-190e-evo2 · 21e4849

tools/blender/blend_cars.py ajoute GAME, RK, EXH, SPEC0, rim_w2, wheel et w2_x. hid_parts et export ouvrent la malle de cette berline. Première passe Blender 4.3.2 de profil et en perspective sur les cotes 5505. guides/w2.md complète les sources. Coque visible dans les boucliers et clignotants occultés à reprendre. Web et Godot non exportés.

## 2026-12-20 · Codex · feat/classics-mercedes-190e-evo2 · 9f6e0c4

tools/blender/blend_cars.py, w2_x, w2_flare et SPEC0. Les vues de Lohne 002/005 ont révélé les débordements de coque. Loft raccourci, joues, semelles et optiques reprises, partmap vers spoiler. Exports temporaires, WHEELCLASH nul sur 5 objets dans les deux qualités. Web r128 carryOff et Godot 4.7.2 _carry_off isolés positifs. Premier IoU manuel sur le dessin utilisateur, profil 0,906, face 0,914, dos 0,891, dessus 0,966. Certification ouverte.

## 2026-12-20 · Codex · feat/classics-mercedes-190e-evo2 · ca411b5

tools/blender/blend_cars.py (SPEC0, w2_x, EXH) reprend le pavillon, les raccords du capot, les joues et les feux. guides/w2.md consigne le tracé manuel du plan fourni et les caméras de Lohne et Genève. Quatre orthos et malle sans aileron vérifiées. IoU 0,912 à 0,968, certification ouverte. Refaire les exports Web et Godot après peinture.

## 2026-12-20 · Codex · feat/classics-mercedes-190e-evo2 · 7a9365e

tools/blender/blend_cars.py, SPEC0 et w2_x, après 0c26400. DB 199 interprété, supports de rétroviseurs, optiques et éclairage studio. guides/w2.md documente le raccordement. Exports isolés DFV et GLB Standard/xHigh à 22 004 et 132 540 triangles. WHEELCLASH 0 et aileron solidaire du coffre sur les deux bancs. Échelle ×1,38 vérifiée. Aucune catégorie ni performance en partie validée.

## 2026-12-20 · Codex · feat/classics-mercedes-190e-evo2 · 251eddd

guides/w2.md complète 964071e avec les empreintes des fichiers livrés hors Git. JPG vérifié à 390 px, ZIP relu, quatre paquets, essais Web Low et xHigh isolés positifs. Pas de chronométrage en partie, ni certification du plan.

## 2026-12-20 · Codex · feat/classics-mercedes-190e-evo2 · 1df4dd0

tools/blender/blend_cars.py, Hull.half/build, interior, w2_hood, w2_flare, rim_w2, w2_grille, w2_fascia, w2_x, SPEC0 et wheel_clash. Reprise des volumes et des appuis sur les photos 41445838. guides/w2.md détaille les références, les écarts et les essais. DFV et GLB vérifiés, WHEELCLASH nul sur 18 objets. Malle solidaire sur les deux bancs Low et xHigh. Certification ouverte.

## 2026-12-20 · Codex · feat/classics-mercedes-190e-evo2 · c3f30dc

Planche Cycles et ZIP de contrôles vérifiés pour 5f08536. Empreintes dans guides/w2.md. Certification ouverte, essais en partie en attente de Classics.

## 21 décembre 2026 — Audit 4 · Ombres des véhicules (Web)

Claude · `claude/beautiful-darwin-3kydvx` · base `f044bd3` · Web uniquement (Godot a déjà la même règle dans `car.gd _trim_shadows`). Travail en cours, non fusionné.

- **Avant :** dans `docs/index.html`, `thin()` laissait projeter une ombre à toute pièce de rayon ≥ 0,32 ; une voiture au garage envoyait 35 objets à la passe d'ombre.
- **`docs/index.html` · `buildV`** : `this.shB` retient la caisse (`D.paint`) et la benne (`D.cargo`). **`thin()`** : seuls `shB` et les pneus (`MAT.tire`) projettent ; sans modèle chargé, l'ancienne règle reste. **`supGo`** (enveloppe de `supGo0`) : une pièce qui s'ouvre ou pend reprend son ombre ; `detach()` le faisait déjà pour les débris. Le LOD des pneus (`wheelLod`, PR 107) ne change que la géométrie et garde l'ombre.
- **Mesure :** Chromium SwiftShader, garage, même voiture, comptage des appels `renderBufferDirect` sur 60 images : passe d'ombre 48 → 18 par image, passe couleur 105 → 105, aucune erreur JavaScript. Mesure faite sur la base `d77bac1`, le correctif s'applique sans changement sur `f044bd3`.
- **Épaves (2ᵉ commit) :** au banc, les voitures très abîmées perdaient de l'ombre (châssis et moteur découverts ne projetaient plus). `thin()` garde l'ancienne règle en `userData.csW` ; **`shW()`**, appelée par **`dropPanel`**, la rétablit dès qu'un ouvrant tombe. Ombres des épaves comparables à `main` à l'œil.
- **Banc huit voitures** (ht, cy, jp, tr ; Chromium SwiftShader, Low, caméra fixe, graine fixe, script hors dépôt d'après le mode `fps` de `tools/damage_test/web_test.js`) : intactes, passe d'ombre 279 → 70 dessins par image, passe couleur 546 → 546, ombres identiques à l'œil ; très abîmées (14 chocs chacune), 478 → 458. Dans ce cas, ~335 dessins d'ombre par image viennent des débris (390 objets), non traités ici.
- **Test de dégâts web** (`ids=ht,cy,jp`, q=0 et q=3) : 18 captures sur 18 par qualité. Il échoue sur `Cannot read properties of undefined (reading '0')` dans `hurtPanels` pendant la démo du chargement : panneaux de la carrosserie de secours (sans modèle) sans `box`. Erreur aléatoire, reproduite aussi sur `main` au banc, non corrigée ici.
- **Non vérifié :** vraie partie en cours, Safari/iPhone, GPU physique (les i/s du rendu logiciel ne sont pas représentatifs).

## 21 décembre 2026 — Dégâts · Ouvrants de la carrosserie de secours (Web)

Claude · `claude/beautiful-darwin-3kydvx` · base `0760f87` (PR 129) · Web uniquement : Godot charge toujours un .glb et n'a pas de carrosserie de secours.

- **Avant :** sans modèle chargé (démo pendant le chargement, modèle indisponible), `buildV` fabrique une carrosserie de secours dont les ouvrants (capot, coffre, ailes, portes) n'avaient ni `box`, ni `hg`, ni `g`, ni `len`, ni `hole`. Au premier choc, `hurtPanels` levait `Cannot read properties of undefined (reading '0')` ; signalé dans l'entrée « Audit 4 · Ombres des véhicules » ci-dessus, cause de l'échec aléatoire de `tools/damage_test/web_test.js`.
- **`docs/index.html` · `buildV`**, fin du bloc de la carrosserie de secours : pour chaque ouvrant sans `box`, calcul de la boîte (géométrie + charnière `userData.off`), de `hg`, du gain `g` (même table que les ouvrants du modèle), de `len`, et `hole` sans effet (le trou est déjà marqué par `off`, il n'y a pas de compartiment moteur sur cette carrosserie). Ouvrants des modèles inchangés.
- **Contrôles :** banc temporaire (hors dépôt), 30 véhicules en carrosserie de secours, 24 chocs croissants chacun, Chromium SwiftShader. `main` : 29 véhicules sur 30 plantent, en Low comme en xHigh. Branche : 0 erreur, 139 ouvrants sur 139 tombent, en Low et en xHigh (chemin `hole` des portes en xHigh compris). `tools/damage_test/web_test.js ids=ht,cy,jp` q=0 et q=3 : 18 captures sur 18 chacun, sortie sans erreur.
- **Aspect :** captures web de ht, jp, cy et tr en carrosserie de secours après 0, 5, 12 et 24 chocs : ouvrants qui pendent puis tombent, aucune pièce mal placée.
- **Godot (code inchangé) :** pas de carrosserie de secours (`car.gd _build_model` charge toujours le .glb ; les 30 véhicules ont leur .glb standard et xq) et `car_damage.gd _fit_part` donne une boîte à chaque pièce, avec repli. Godot 4.7.2 : `--headless --import` sans `SCRIPT ERROR` au second passage ; `tools/damage_test/damage_test.tscn ids=ht,cy,jp` sous xvfb, OpenGL3 logiciel, q=0 et q=3 : 18 captures sur 18 chacun, 0 `SCRIPT ERROR` (seul message : pas de carte son dans le conteneur).
- **Non vérifié :** Safari/iPhone.

## 21 décembre 2026 — Fury · Équipement sur les vrais modèles (Web)

Claude · `claude/beautiful-darwin-3kydvx` · base `edb34f2` (PR 130) · Web uniquement : Godot pose déjà le kit Fury sur les vrais modèles (`scripts/vehicle/mode_kit.gd`), code Godot inchangé.

- **Avant :** dans `Car.build`, `const VD=!F&&VEH&&…` écartait le modèle en mode Fury : le garage, la démo du menu et les matchs Fury montraient l'ancienne carrosserie procédurale (la carrosserie de secours), puis le vrai modèle au retour en Classique. Les données de cette carrosserie ne sont pas stockées : c'est du code (moins de 13 Ko compressés), toujours nécessaire pendant le chargement des modèles.
- **`docs/index.html` · `build`** : `VD` ne dépend plus du mode (l'exclusion de la toupie béton pour caisse, benne et dépanneuse est gardée).
- **`docs/index.html` · `vBoxes` (nouvelle)** : boîtes englobantes par clé des groupes déformables et du vitrage fixe, mises en cache sur le modèle, comme `boxes` de `tools/dfv_to_glb.py`.
- **`docs/index.html` · bloc Fury de `build`** : sur un vrai modèle, portage de `ModeKit._meshes` : `K.fz`, `K.cab`, `K.hood` validé, `K.side` (plaques latérales par silhouette, table `SIDE`), `K.pipes` (bus, camions, autres), puis les accessoires par silhouette (bidons, phare et pointes du SUV, arceaux et bidons du jeep, réservoir rouillé du pickup, galeries des voitures, rails de la caisse, plaques et pointes du bus) placés d'après la cabine, le toit (`roof[0]`) et les boîtes du modèle. Le bloc Fury commun (bélier, soufflante, pots, grille, pointes de roues) est inchangé et sert les deux chemins. Kits Classique et Nawak, peaux et carrosserie de secours inchangés.
- **Contrôles :** Chromium SwiftShader. Captures côte à côte web / Godot 4.7.2 (xvfb, OpenGL3 logiciel), q=0, vues coin et arrière, rc, sd, ht, wg, x4, jp, rd, pk, tr, dp, tw, bs : 24 captures sur 24 de chaque côté, sortie sans erreur, accessoires aux mêmes places ; seuls écarts : teintes de matériaux déjà différentes avant (rouille plus brune sur le web). Banc temporaire (hors dépôt), 30 véhicules en Fury sur leur vrai modèle, 24 chocs chacun, en Low et en xHigh : 30 modèles, 30 béliers, 30 paires de pots, 129 ouvrants sur 129 tombent, 30 béliers tombent, 0 erreur de page. Parcours de l'interface : garage Classique → Fury → Classique → Nawak → Classique, démo du menu en Fury, lancement d'un match Fury (ht) et 15 s de conduite : vrais modèles partout, 8 voitures sur 8 avec leurs flammes, 0 erreur de page. Godot (référence, inchangé) : `tools/regression/fury_kits.gd` q=2 et q=3 : 30 modèles, 0 échec.
- **Non vérifié :** Safari/iPhone ; rendu xHigh comparé à l'œil avec Godot.

## 21 décembre 2026 — Casse auto · Variante « après la pluie » (jalon 1 : lumière)

Claude Code · `feat/casse-nuit-apres-pluie` · base `f044bd3` · Godot uniquement à ce jalon (le Web reste à faire) · pas de fusion

- **Avant.** La Casse auto de nuit était le stade de jour assombri : projecteurs et halos du stade, public, banderoles et dirigeable, un bandeau de ciel noir, aucune différence de matière entre tôle, rouille, béton et sol.
- **Activation.** `Arena.after_rain = (kind == CASSE and Weather.wants_night())` ; la variante n'existe que pour la Casse auto avec le réglage Nuit. Plan, adhérence, dégâts, sons et physique ne sont pas touchés ; `Weather.wet` (adhérence) reste à 0 : l'humidité est uniquement visuelle (paramètres de shader).
- **[scripts/arena/weather.gd](scripts/arena/weather.gd)** — `wants_night()` isole la lecture du réglage ; dans la variante : ciel couvert, brume 38–240, lune froide plus haute (`sd` (−50, 60, −34), énergie 2,3), hémisphère froide 0,7, projecteurs et faisceaux du stade éteints. `_apply_time_of_day` et `start` branchent ces valeurs sur `_cn`.
- **[scripts/arena/arena.gd](scripts/arena/arena.gd)** — `after_rain`, paramètres `after_rain`/`spill` du sol, barrière délavée mais lisible, piles d'épaves désaturées avec le matériau `CasseNight.stack_mat()`.
- **[scripts/arena/arena_decor.gd](scripts/arena/arena_decor.gd)** — `ring()` insère les points z = ±13 ; `_hcut()` ouvre 26 m de tribune est (`sweep`, `_box`) en gardant le toit ; `_build_terraces()` remplace le public par des terrasses de ferraille (MultiMesh, palette sourde, plus sombres vers le haut) ; sièges, drapeaux et dirigeable supprimés ; `set_night` allège lampes, enseigne et halos pour la variante.
- **[scripts/arena/casse_night.gd](scripts/arena/casse_night.gd)** (nouveau) — hangar : dalle, murs, toit en pente, façade, rideau, auvent à gouttière, atelier (servante ouverte, carrosserie à demi démontée sur chandelles, bloc moteur, établi, fûts, pneus, rayonnages, bureau à fenêtre éclairée, baladeuse qui oscille, tubes dont un hoquette toutes les 6 à 14 s, 2 gouttes d'auvent désynchronisées, 4 en xHigh) ; projecteur ambré sur potence (cône net, ombres dès High) ; reflet chaud au sol. En Low : une seule source d'atelier, pas d'omni de baladeuse ni de reflet dynamique (le reflet vient du shader du sol).
- **[shaders/casse_wet.gdshader](shaders/casse_wet.gdshader)** (nouveau) — trois matières : tôle mouillée (brillante, éclaboussures au pied), rouille mate, béton taché (taches seulement sur les faces horizontales). Bruit procédural en coordonnées monde, aucune texture ajoutée.
- **[shaders/ground.gdshader](shaders/ground.gdshader)** — uniformes `after_rain`, `spill`, `pd_sky` : terre détrempée refroidie et désaturée, croûte plus sèche, flaques peu profondes (reflet de ciel faux, plus fort en rasant), reflet chaud devant le hangar. Sans effet hors variante.
- **[tools/regression/casse_nuit.gd](tools/regression/casse_nuit.gd)** (nouveau) — banc de capture : huit voitures, graine 4242, 960 × 540, vues `poursuite`, `entree`, `atelier`, `large`, `combat` (+ vue libre), `seq`, temps par image optionnel.
- **Tests réellement faits.** Godot 4.7 stable Linux, rendu logiciel Mesa llvmpipe (OpenGL), sans GPU. Import du projet sans erreur de script ; rendus Low (préréglage 0) des vues poursuite, entrée, atelier, large et combat sans ligne `SCRIPT ERROR`. Temps par image sur 30 images, vue de poursuite, Low : jour 321 ms, nuit 399 ms avant allègement des lumières, 386 ms après (+20 % sur le logiciel, valeurs relatives seulement, pas des FPS).
- **Limites.** Pas de test Standard, High, xHigh ni sur GPU réel ni sur Mac Intel ; pas de comparaison Web/Godot (le Web n'a pas encore la variante) ; combat observé sur une image, pas encore en séquence ; matières et détails de fin de poste à affiner au jalon 2, profondeur et mouvements au jalon 3.

## 21 décembre 2026 — Casse auto · Variante « après la pluie » (jalon 2 : version Web)

Claude Code · `feat/casse-nuit-apres-pluie` · suite du jalon 1 (`6cf8606`) · Web · pas de fusion

- **Avant.** Seule la version Godot avait la variante ; le Web gardait la Casse auto de nuit habituelle (tribunes pleines, projecteurs du stade, ciel étoilé uniforme).
- **[docs/index.html](docs/index.html), `CN`** — `const CN=A5&&store.get('night',false)` : la variante n'existe que pour la Casse auto avec Nuit, comme côté Godot. Le plan, l'adhérence (`WX.wet` reste à 0), les dégâts et les sons ne sont pas touchés.
- **Tribunes** — `ring` insère les points z = ±13 sur la ligne droite est ; `sweep` saute les facettes de cette baie (`HCUT`, coupé avant le toit : le toit reste) ; colonnes de la baie masquées ; public, signes, drapeaux et dirigeable masqués ou sautés (`CROWDP` vidé : plus de flashs).
- **Bloc `if(CN)`** — hangar (dalle, murs et toit de tôle ondulée, façade à linteau et piliers, rideau remonté, auvent à gouttière), atelier (servante ouverte, carrosserie à demi démontée, capot et portes appuyés, bloc moteur sur palette, rayonnages, établi, fûts, pneus, bureau avec lampe allumée derrière la vitre), baladeuse qui se balance, six tubes dont un hoquette, potence et projecteur ambré ; terrasses de ferraille (InstancedMesh) à la place du public. Textures de canevas générées (béton taché, rouille, rugosité de tôle mouillée) : aucune ressource externe.
- **Sol** — nouveaux uniformes `uAR` et `uSp` dans le shader existant : terre détrempée refroidie et désaturée, plaques humides, flaques qui prennent la rugosité du sol mouillé et un reflet de ciel faible, reflet chaud devant le hangar. Sans effet hors variante.
- **Lumière** — `setTod` : lune froide (0xa9bdf2, 0,42), hémisphère 0,34, brume 38–240, projecteurs, faisceaux et halos du stade éteints, lampes du stade à 0,25. `qLights` : Low = projecteur ambré sans ombre et une source d'atelier ; dès Standard, seconde source, baladeuse et rebond chaud ; ombre du projecteur et 4 gouttes en High / xHigh. `wxStart` : ciel couvert sans pluie sauf choix explicite de météo. `cnTick` : baladeuse, tube, gouttes (2 en Low), désynchronisés.
- **Bascule jour/nuit** — Sur la Casse auto, le bouton Jour/Nuit recharge la page (la variante change la géométrie des tribunes).
- **[tools/regression/casse_nuit_web.py](tools/regression/casse_nuit_web.py)** (nouveau) — banc jumeau du banc Godot : huit voitures, graine fixe, 960 × 540, vues poursuite, entrée, atelier, large, séquence, temps par image.
- **Tests réellement faits.** `node --check` sur le script principal ; Chromium headless (Playwright), SwiftShader, 960 × 540, Casse auto, huit voitures, graine fixe : Low jour et nuit, vues poursuite, entrée, atelier et large ; High nuit, vues poursuite, entrée et large. Temps par image sur 20 images en poursuite, Low : jour 324 ms, nuit 341 ms (+5 %, logiciel, valeurs relatives).
- **Limites.** Chaque rendu produit une erreur `Cannot read properties of undefined (reading '0')` dans `Car.hurtPanels` au premier choc ; elle apparaît aussi sur la Casse auto de jour sans la variante, donc elle ne vient pas de ce travail (à examiner séparément). Pas testé : Standard et xHigh, Safari/iPhone, la bascule Jour/Nuit par le menu, le multijoueur, un GPU réel. Le ciel de nuit reste étoilé en Low (la météo n'existe qu'à partir de Standard).

## 21 décembre 2026 — Casse auto · Variante « après la pluie » (jalon 3 : atmosphère, mesures, finitions)

Claude Code · `feat/casse-nuit-apres-pluie` · suite du jalon 2 (`af44918`) · Godot et Web · pas de fusion

- **Avant.** Les jalons 1 et 2 donnaient la lumière, les matières et le hangar des deux côtés. Restaient : le hasard de la variante puisait dans le tirage du jeu (les voitures et leurs livrées changeaient entre « avant » et « après »), les tribunes lointaines et leurs contremarches restaient aussi claires que la piste sous la lune.
- **[scripts/arena/casse_night.gd](scripts/arena/casse_night.gd)** — `_rng` (graine 20261221) pour la phase des gouttes et le délai du tube qui bégaie : le flux aléatoire du jeu n'est plus consommé, donc voitures et livrées sont identiques avec ou sans la variante.
- **[docs/index.html](docs/index.html), bloc `if(CN)` et `cnTick`** — même isolation : LCG local au bloc (`R`, `rr`, `pk`), `cnTick` utilise `cn.rr`. Terrasses de ferraille lointaines × 0,7 (`base=C3(pk(pal)).multiplyScalar((1-.6*dn)*.7)`).
- **[scripts/arena/arena_decor.gd](scripts/arena/arena_decor.gd), `_build_terraces` et gradins** — terrasses lointaines × 0,5 (`col`), contremarches `sm(0x3c3935 …)` quand `cn` : l'arrière-plan se fond dans la brume, la piste reste la zone la plus contrastée. Réglage propre à Godot (la lune y est à 2,3 contre 0,42 côté Web).
- **[tools/regression/casse_nuit_web.py](tools/regression/casse_nuit_web.py)** — `FURY_DOCS` (dossier servi, pour comparer avec la révision de départ) et `FURY_EVAL` (JS exécuté avant les captures) ; affichage de la pile d'erreurs de page.
- **Tests réellement faits.** `node --check` sur le script principal. Godot 4.7, rendu OpenGL logiciel (llvmpipe), 960 × 540, Casse auto, Low, nuit, huit voitures, graine fixe : vues poursuite, entrée du hangar, atelier, large, combat et séquence de 24 images, avant (`f044bd3`) et après. Chromium headless (SwiftShader), mêmes réglages : vues poursuite, entrée, atelier, large, séquence. Voitures identiques avant/après sur les deux bancs. Temps d'image médian en Low, poursuite, mesuré seul sur la machine : Godot 281,1 ms avant, 290,1 ms après (≈ +3 %) ; Web 248,3 ms avant, 252,8 ms après (≈ +2 %). Valeurs relatives (rendu logiciel, 2 cœurs).
- **Limites.** Rien mesuré sur GPU réel ni sur Mac Intel ; Standard et xHigh non rendus (High rendu côté Web seulement) ; la bascule Jour/Nuit du menu (rechargement) n'est pas testée ; aucun effet dédié pour « le reflet qui bouge au passage des phares » (seul le spéculaire naturel des flaques joue). Erreurs déjà présentes, hors périmètre : `Cannot read properties of undefined (reading '0')` dans `Car.hurtPanels` au premier choc (Web, aussi sur la Casse auto de jour et sur `main`) ; `Trying to cast a freed object` dans `CarDamage._push` (Godot, rare sur la séquence, 0 sur le dernier rendu « après »).

## 21 décembre 2026 — Casse auto · Variante « après la pluie » (jalon 4 : projecteurs partiels, piles tirées des voitures du jeu, tas de pneus, reflet des phares)

Claude Code · `feat/casse-nuit-apres-pluie` · suite du jalon 3 (`826e783`) · Godot et Web · pas de fusion

- **Avant.** Les quatre projecteurs du stade étaient éteints dans la variante de nuit. Les douze piles du centre de la Casse auto (jour comme nuit) étaient des blocs de tôle en boîtes empilées, sans rapport avec les voitures du jeu, et il n'y avait aucun élément de casse en dehors des piles. Le reflet des phares dans les flaques se limitait au spéculaire naturel.
- **Projecteurs du stade, nuit seulement.** Deux tours sur quatre restent allumées (côté ouest, face au hangar) : lampes à 1,8, énergie des projecteurs × 0,28, petit halo ; les tours est reçoivent un matériau de lampe éteinte (0,25). [scripts/arena/arena_decor.gd](scripts/arena/arena_decor.gd) (`_build_lights`, `set_night`, `_flood_mat`), [scripts/arena/weather.gd](scripts/arena/weather.gd) (visibilité et énergie des projecteurs quand `_cn`), [docs/index.html](docs/index.html) (`lampOff`, `setTod`, `qLights`). Les projecteurs n'existent qu'à partir de High côté Godot ; en Low, seules les têtes de lampe et le halo sont visibles.
- **Piles tirées des voitures du jeu (tous les jeux de la Casse auto, jour et nuit).**
  - [tools/gen_casse_epaves.py](tools/gen_casse_epaves.py) (nouveau) : lit cinq paquets `docs/veh/std/{ht,wg,sd,jp,x4}.dfv.gz`, garde carrosserie, vitres et garnitures (ni roues ni habitacle), décime par regroupement de sommets (≈ 900 triangles), écrase à 0,80 m (un niveau de pile) et écrit `docs/maps/casse_epaves.bin` (EPV1, 42 669 octets) et [assets/arenas/casse_epaves_data.gd](assets/arenas/casse_epaves_data.gd) (même donnée en base64, car les exports Godot n'embarquent pas `docs/`).
  - [scripts/arena/casse_epaves.gd](scripts/arena/casse_epaves.gd) (nouveau) : décode en `ArrayMesh` (ombrage à plat, couleurs de sommet peinture / garniture / vitre).
  - [scripts/arena/arena.gd](scripts/arena/arena.gd), `_build_stacks` : un MultiMesh par modèle, lacet tiré avec petit roulis, couleurs de la palette existante (sombre et désaturée en nuit). Même liste `STACKS`, mêmes boîtes de collision et mêmes obstacles : l'emprise des piles ne change pas. Épaves à l'échelle réelle (plus petites que les voitures du jeu, qui sont à × 1,38).
  - [docs/index.html](docs/index.html), bloc Casse auto : mêmes placements (LCG local, graine 4242), `fetch('maps/casse_epaves.bin')`, un InstancedMesh par modèle.
- **Tas de pneus.** `_build_heaps` (Godot) et `HEAPS` + InstancedMesh (Web) : huit tas de sept pneus (3, 2, 2), à un bout de huit piles sur douze, graine 20261222 isolée. **Changement de jeu à signaler** : chaque tas a un collisionneur (cylindre de rayon 1,35, hauteur 1,15) et un obstacle (`Arena.obstacles`, `PILLARS` côté Web, donc pris en compte par l'IA et par les collisions). Pas de changement de points de vie, de masse ou d'adhérence.
- **Reflet des phares dans les flaques, nuit seulement.** [shaders/ground.gdshader](shaders/ground.gdshader) : uniformes `hl_n`, `hl_pos[6]`, `hl_dir[6]`, lobe spéculaire du phare dans la normale perturbée des flaques et du sol humide, cône du phare et atténuation. [scripts/arena/weather.gd](scripts/arena/weather.gd) `_ground_sheen()` alimente les uniformes avec les voitures aux phares en état les plus proches de la caméra (6 en High, 4 dès Standard, 2 en Low). Web : `uHn`, `uHL`, `uHD` dans la chaîne `onBeforeCompile`, remplis par `cnTick` (même plafond). Émission du reflet de ciel des flaques réduite côté Web (`.3+fr*1.5`, avant `.35+fr*2.4`) : les flaques faisaient plaques de neige.
- **Bancs.** [tools/regression/casse_nuit.gd](tools/regression/casse_nuit.gd) : vues `bord` et `bord2`. [tools/regression/casse_nuit_bascule.py](tools/regression/casse_nuit_bascule.py) (nouveau) : bouton Jour/Nuit du menu Réglages (Playwright).
- **Tests réellement faits.** `node --check` sur le script principal (SYNTAX_OK). Godot 4.7, OpenGL logiciel (llvmpipe), 960 × 540, Casse auto, Low, huit voitures, graine fixe : vues poursuite, entrée du hangar, atelier, large, combat et séquence de 24 images (nuit) ; piles et tas lisibles de jour et de nuit, deux tours allumées. Chromium headless (SwiftShader) : mêmes vues en Low, jour et nuit. Bascule Jour/Nuit du menu : Jour → Nuit recharge la page, `bf_night` est conservé, l'écran Réglages revient, le bouton Nuit est actif ; Nuit → Jour idem. Temps d'image en Low, poursuite, rendu logiciel, valeurs relatives (bruit de ± 25 ms sur 2 cœurs) : Godot nuit 281 ms avant, 319–337 ms après ; Godot jour 302–322 ms avant, 299–351 ms après ; Web nuit 248–278 ms avant, 298–342 ms après ; Web jour 237–277 ms avant, 272–298 ms après. Soit de l'ordre de + 5 à + 20 % en logiciel (≈ 23 000 triangles de plus, ombres comprises, pour les épaves et les pneus) ; rien mesuré sur GPU.
- **Limites.** Rien mesuré sur Mac Intel ni sur GPU réel. High non rendu côté Godot (llvmpipe trop lent : plus de 13 minutes sans image, processus arrêté), Standard et xHigh non rendus. Le reflet des phares n'a été vu qu'en Low (2 sources) : en `combat_libre` il donne des éclats blancs à liseré un peu secs. Au rechargement de la bascule, Réglages rouvre sur l'onglet Graphismes et non Jeu (`back` ne conserve pas l'onglet, non corrigé). Accessoires derrière la barrière : essayés puis retirés, car cachés par la barrière et le mur de pubs depuis la caméra basse. Erreurs déjà présentes, hors périmètre : `Cannot read properties of undefined (reading '0')` dans `Car.hurtPanels` (Web, au premier choc, aussi sur `main` ; en cours de vérification par le propriétaire) ; `Trying to cast a freed object` dans `CarDamage._push` (`scripts/vehicle/car_damage.gd:1012`, Godot) : le nœud `l["mi"]` d'une entrée de `_lights` est libéré alors que l'entrée reste, `lens` est protégé par `is_instance_valid` mais pas `mi`.
- **Fusion de `main` (`61262c8`) dans la branche.** Seul `log.md` était en conflit (entrées des deux côtés conservées) ; `docs/index.html` s'est fusionné sans conflit. Vérifié après fusion : `node --check` sur le script principal, Chromium headless, Casse auto, Low, huit voitures, vues poursuite et large de jour et de nuit : rendu conforme, plus d'erreur `Car.hurtPanels` (corrigée par `main`), seule reste une ressource externe non chargée (`net::ERR_FAILED`) déjà présente. Godot non relancé après la fusion : `main` n'a touché aucun fichier Godot (seulement `docs/index.html` et `log.md`).

## 21 décembre 2026 — Documentation · Module Peintures des carrosseries

Claude Code · `claude/quirky-faraday-lk43y0` · base `0504114` · documentation uniquement

- **Avant.** Aucun module ne décrivait le travail sur la peinture des carrosseries : [Rendu des véhicules](tools/blender/prompts/rendu-vehicule.md) ne donne que la cible Blender (vernis, peau d'orange), et la peinture avait été traitée au cas par cas (entrée « Audit, intervention 5 · Peinture Blender, véhicule témoin ht »).
- **[tools/blender/prompts/peintures-vehicule.md](tools/blender/prompts/peintures-vehicule.md)** (nouveau) et **[tools/blender/PROMPTS.md](tools/blender/PROMPTS.md)** (entrée d'index « Module Peintures des carrosseries ») : prompt en quatre volets. Textures et reflets (finitions de référence Blender, puis port Godot et web, parité des trois moteurs, qualités Low à xHigh). Suppression du chiffre du toit (les numéros de portière restent). Test reproductible de la pose des peintures et des décorations sur chaque carrosserie. Nouvelles couleurs gratuites et premium (clé d'achat « col:<couleur> » et prix inchangés).
- **Décisions consignées.** Le chiffre du toit doit disparaître dans les deux versions : [CarExtras.roof_number](scripts/vehicle/car_extras.gd), son appel dans [Livery.apply](scripts/vehicle/livery.gd), [shaders/car_num.gdshader](shaders/car_num.gdshader) et, côté web, `numTex` et le décalque posé sur le toit dans `Car.build`. À faire dans la mission décrite par le module, pas dans ce commit ; la ligne « numéros sur le toit » de [guides/agents/interface.md](guides/agents/interface.md) devra suivre.
- **Vérification.** Contrôle documentaire : fichiers, fonctions et constantes cités relus dans le dépôt (30 véhicules, 13 couleurs gratuites et 5 premium en Classique, 15 skins, `liveryMat`, `LIV_GLSL`, `ENV`, `PREM`, `CUST_COL`, bancs `tools/regression/material_witness_*` et `tools/damage_test`), liens relatifs et blocs de code contrôlés. Aucun code, asset, shader ni réglage du jeu modifié ; aucun test de jeu exécuté.
- **Reprise.** Lancer le module dans une nouvelle session, sur une branche dédiée. Les seuils chiffrés du module (teinte ±10°, luminance ±15 %, moins de 0,5 % de pixels non peints) sont des objectifs proposés, pas des mesures déjà faites.

## 21 décembre 2026 — Performances · Supports des véhicules préparés pendant le menu (Web)

Claude · `claude/charming-rubin-53hq4w` · base `edb34f2` (PR 130) · Web uniquement. Godot n'a pas d'équivalent : il calcule les attaches à la construction de chaque voiture (`car_damage.gd`, `_sup_apply`), sans cache par modèle ni démo qui se relance ; code Godot inchangé.

- **Avant.** Depuis la PR #97 (entrée « 02 · Lancement et passage en course »), `preload` ne prépare plus que trois modèles. Le calcul des attaches (`supBuild`, mémorisé par modèle dans `V.sup`) tombe donc à la première apparition d'un modèle, dans `newMatch` : au lancement d'une partie, sous l'écran de chargement, et à chaque relance de la démo du menu, qui n'en a pas. Mesures (Chromium SwiftShader, CPU du conteneur, même démo rejouée deux fois sans recharger la page) : en xHigh, 2 172 ms au 1er passage dont 1 068 ms de calcul pour 4 modèles neufs, puis 679 ms au 2e dont 17 ms d'application des attaches. Par modèle : 1re construction 183 à 422 ms dont 88 à 215 ms de calcul, 2e construction 17 à 128 ms avec une application d'au plus 4 ms. En Low, 55 à 135 ms dont 38 à 117 ms de calcul. Seul le premier passage bloque. D'où ces choix : pas de cache persistant, pas de retour au préchauffage des 30 modèles, pas de modification du montage, déjà rapide.
- **`docs/index.html`.**
  - `Car.supBuild` : le calcul lourd passe dans le générateur `Car.supCalc`, à l'identique, avec des pauses (`yield`). `supBuild` le déroule d'un bloc et obtient le même résultat. Avec l'option `supA` du constructeur (`this.supA`), il garde le générateur en `this.supJ` sans monter les attaches.
  - `supDil`, `supGeo`, `supMesh`, `supIsle`, `supFloat` deviennent des générateurs, avec des pauses régulières dans les boucles longues. Ils ne servent qu'à `supCalc`.
  - Nouveaux `warmSup`, `nextPool`, `warmJ`, `WTRY`. Le tirage des voitures de la prochaine partie est fait d'avance avec le même `shuffle` d'une liste complète d'identifiants, puis repris par `newMatch` : la loi de tirage ne change pas. Pendant la démo du menu (`loop`, état `attract`), hors chargement et dans tous les modes, `warmSup` traite les modèles sans `V.sup` parmi les `max(7 ou 12, nOpp+1)` premiers du tirage. Pour chacun, il construit une voiture hors scène, puis déroule le calcul par tranches de 4 ms, une tranche par image. Seule `V.sup` est conservée et la voiture est libérée : rien de plus que ce que la partie suivante aurait calculé d'un bloc.
  - Nouveau `carDrop` : la libération d'une voiture est extraite de `clearMatch` et réutilisée par `warmSup`.
- **Contrôles exécutés** (Chromium SwiftShader, scripts temporaires hors dépôt, serveur local de `docs/` et copie de `main` pour la référence) :
  - **Résultat identique à `main`** : empreinte de `V.sup` (attaches, feux, pièces, grille) des 30 modèles, en xHigh et en Low. Calcul d'un bloc et calcul par tranches donnent tous deux le même résultat que `main` : 0 écart sur 30 dans chaque cas.
  - **Tranches** : 58 782 pas en xHigh, le plus long 8,2 ms (dp) ; 27 502 pas en Low, le plus long 12,6 ms (dp).
  - **Démo du menu, xHigh** : `warmSup` appelé comme à chaque image jusqu'à ce que 7 modèles neufs soient prêts. 353 appels pour 2 204 ms de travail. Huit appels dépassent 16 ms : ce sont les constructions de la voiture hors scène, de 33 à 205 ms. Les autres appels restent sous 12 ms.
  - **Construction des 7 mêmes modèles neufs** : xHigh 405 ms après préparation, contre 1 717 et 1 836 ms à froid (branche et `main`) ; High 163 ms contre 590 ms ; Low 132 ms contre 618 et 624 ms. Avant préparation, la branche (1 717 ms) n'est pas plus lente que `main` (1 836 ms).
  - **Rien dans le vide** : tous les ouvrants arrachés, 0 pièce dans le vide sur les 21 modèles à ouvrants, en Low comme en xHigh.
  - **Test de dégâts** : `node tools/damage_test/web_test.js ids=ht,cy,jp` en q=0 et q=3, 18 captures sur 18 chacun, sans erreur JavaScript.
  - **Partie réelle** : démo du menu en Low avec `warmSup`, puis `startGame`. Huit voitures au décompte : le joueur (x4) et les 7 adversaires du tirage préparé (mx, mv, cy, cp, rd, tw, mu), sans erreur. Une démo de 60 s en xHigh avec relance ne lève aucune erreur non plus.
- **Fusion de `main` (PR #131 à #134).** Depuis la PR #131, Fury utilise aussi les vrais modèles. `buildV` ne dépend pas du mode avant `supBuild`, donc `V.sup` est la même : `warmSup` tourne dans tous les modes. Contrôles après fusion : en Fury Low, après la démo, les 8 modèles du tirage préparé sont prêts, puis `startGame` lance 8 voitures Fury avec leurs supports, sans erreur. Empreintes Low : 0 écart sur 30 entre calcul d'un bloc et calcul par tranches, comme sur `main`, plus longue tranche 14,8 ms (tr). `web_test.js` q=0 : 18 captures sur 18. Seul conflit, `log.md` : entrées des deux branches gardées.
- **Limites.** La construction de la voiture hors scène n'est pas découpée : un à-coup court par modèle neuf pendant la démo (jusqu'à environ 200 ms en xHigh et environ 60 ms en High sur ce PC), au lieu de l'arrêt cumulé à la relance. Le montage d'une voiture déjà préparée, environ 80 à 100 ms en xHigh (`panel`, normales), n'est pas traité. Si l'on part en partie avant la fin de la préparation, le reste est calculé d'un bloc, comme avant. Non vérifié : Safari/iPhone, GPU physique, cadence réelle de la démo (le rendu logiciel tourne à environ une image par seconde).
- **Reprise.** Si l'à-coup de construction gêne sur iPhone, découper `Car.build` ou réutiliser l'extraction des panneaux par modèle. Mesurer d'abord sur l'appareil, au même scénario : démo du menu, relance, puis départ.

## 21 décembre 2026 — Dégâts · Feu parti avec sa pièce : plus d'erreur « freed object » dans `_push` (Godot)

Claude Code · `claude/charming-rubin-53hq4w-feux` · base `fa0d441` · Godot uniquement · pas de fusion

- **Avant.** `CarDamage._push` écrivait la position de `l["mi"]` pour chaque feu non `bar` ; seul `lens` était protégé par `is_instance_valid`. Un feu porté par une pièce (`_carry` : `mi` déplacé dans le nœud de la pièce, `l["host"]`) part avec elle quand elle s'arrache (`_carry_off` → `_light_carry` : `st = 3`, `mi` caché, `host` conservé). La pièce devient un débris ; au-delà du plafond, `Fx.throw` libère le plus ancien (`scripts/fx/fx.gd:129`), donc aussi `mi`. Au `_push` suivant : `SCRIPT ERROR: Trying to cast a freed object` à `car_damage.gd:1012` (signalé dans les entrées « Casse auto » jalons 3 et 4). `_split_lamp` et `_hid` ne sont pas en cause (ils libèrent au montage des maillages hors de `_lights`) ; `_light_torn` ne jette que l'optique, `mi` reste sur la caisse.
- **[scripts/vehicle/car_damage.gd](scripts/vehicle/car_damage.gd), `_push`** — `ok := is_instance_valid(l["mi"])` ; les deux écritures de position de `mi` (branche `host` et branche normale) ne se font que si `ok`. `_wires_upd` reste appelé (il gère déjà un `mi` libéré). Pas d'arrêt sur `st >= 3` : un feu arraché garde son logement vide, qui doit suivre la tôle ; pas d'effacement de `host` : la branche normale déplacerait `mi` dans la pièce en vol.
- **Web non concerné** : un objet three.js retiré de la scène reste un objet JS valide, écrire sa position ne lève pas d'erreur ; rien modifié côté `docs/index.html`.
- **Tests réellement faits** (Godot 4.7, `--headless` sauf captures).
  - Reproduction par un script temporaire non commité (`tools/regression/zz_light_freed.gd`) : partie Classique, pour chaque feu porté par une pièce, `_drop_part` de la pièce, retrait de la pièce de `Fx._debris` et `queue_free` (comme le plafond), puis `_push` sur les 8 voitures. Avant : ht Low, 6 feux, 8 `Trying to cast a freed object` à `car_damage.gd:1012`. Après : ht et jp, Low et xHigh, 4 à 9 feux, 0 erreur.
  - `--import` : 0 `SCRIPT ERROR`. `tools/regression/light_wires.gd` : `Fils de phare : true`.
  - `tools/damage_test/damage_test.tscn`, ids ht, cy, jp (Vulkan lavapipe, xvfb) : Low 18 captures sur 18, 0 `SCRIPT ERROR` ; xHigh arrêté au bout de 25 min (rendu logiciel trop lent) après 9 captures sur 18 (ht complet, cy en partie), 0 `SCRIPT ERROR`.
- **Limites.** La séquence de combat réelle (où l'erreur était rare) n'a pas été rejouée ; pas de mesure de performance (une vérification de validité par feu et par `_push`, négligeable). Les entrées de `_lights` dont `mi` est libéré restent dans la liste jusqu'à la fin de la manche.
- **Reprise.** Rien d'autre à faire sur ce point.

## 21 décembre 2026 — Clairière · La première lumière

Claude Code · `claude/laughing-bardeen-0cl6ry` · base [f044bd3](https://github.com/aqmtsoudage/Destruction-Fury/commit/f044bd3) · Web et Godot · Clairière de jour uniquement (la nuit et les autres arènes ne changent pas).

- **Avant.** Clairière en plein jour : ciel « clear » commun, soleil haut (−53, 73, −36), hémisphère neutre. Forêt de 640 arbres répartis uniformément sur un anneau (tirage différent à chaque chargement sur le web, graine fixe dans Godot, éclaircie au hasard par Décors) : un mur continu, sans trouée. Piste en goudron sombre uniforme (gris 56), sans ornières ni poussière. Pas de trace humaine en dehors de la tour. Low gardait 256 arbres sur le web et environ 371 dans Godot.
- **Lumière, Godot.** Dans [scripts/arena/weather.gd](scripts/arena/weather.gd) :
  - `DAWN_SUN` (63,4 ; 18,8 ; 29,6) place le soleil à l'est-nord-est, à 15° au-dessus de la forêt.
  - `dawn()` vaut vrai dans la Clairière de jour.
  - `_sky_names` prend le ciel « dawn ».
  - `_apply_time_of_day` règle la lumière de l'aube :
    - soleil 0xffb46e, intensité 3,5 ;
    - hémisphère 0x8fb0d8 / 0x3a3a2a, intensité 1,6 ;
    - appoint froid 0x87a8e0 (0,7) venant du sud-ouest ;
    - brouillard de 95 à 380 m ; exposition 1,6.
  - `shade_k` active l'ombre lointaine du sol et suit les nuages dans `_process`.
  - [scripts/arena/backdrop.gd](scripts/arena/backdrop.gd) : horizon « dawn » dans `SKIES`.
- **Lumière, web.** Dans [docs/index.html](docs/index.html), `setTod` reprend les mêmes valeurs quand `DW` est vrai :
  - hémisphère 0x7f9ec4 / 0x2a2a1c (0,9) ;
  - soleil 3,5 et caméra d'ombre reculée (`SUNOFF`) ;
  - brouillard 0x9eaec0 ; exposition 1,1.
  - Le shader du ciel reçoit `uRot` et `uLift` : la photo `sky_day.jpg`, déjà dans le dépôt, est tournée pour que son soleil se pose sur la lumière.
  - Les halos des projecteurs sont masqués à l'aube et leurs lampes réduites à 0,3.
  - La météo pilote `GU.uShK`.
- **Ciel Godot.** Dans [tools/gen_sky.py](tools/gen_sky.py), les fonctions `ldr_pano`, `dawn_haze` et `grade_ldr` et l'entrée « dawn » produisent `assets/textures/sky/dawn_{4k,2k,env}.jpg` (108, 38 et 17 Ko). Source : la même photo du dépôt, relevée de 7°, avec voile bleuté bas et teinte d'aube. Aucun HDRI téléchargé.
- **Forêt en profondeur.** Le tirage de référence est `forest_layout` dans [tools/gen_arenas.py](tools/gen_arenas.py) ; il est repris par `ArenaDecor.forest_layout` et `_build_forest` dans [scripts/arena/arena_decor.gd](scripts/arena/arena_decor.gd), et par `forestLayout` sur le web. Tirages déterministes `fh`/`fn2`, identiques dans les trois langages.
  - Bosquets et clairières sont dessinés par un bruit : 581 arbres possibles.
  - Une trouée crédible est ouverte sur la ligne du soleil.
  - Les arbres de lisière sont plus grands, avec collet de racines et disque de mousse.
  - Rotations et proportions des feuillus sont variées.
  - Le lointain tire vers 0x56687a, jusqu'à 42 % à AR+72 m.
  - Le réglage Décors garde d'abord la lisière, puis un tirage stable : Low 337, Standard 459, High 581 arbres.
- **Matières du sol.** Dans [tools/gen_ground.py](tools/gen_ground.py), `base` (A2) et la peinture du sol web sont identiques :
  - goudron plus clair et poussiéreux par plaques ;
  - ornières de terre tassée sur trois lignes de course (rayons 21, 47 et 60 × PS, `ruts`), avec bourrelets de poussière ;
  - poussière sèche sur le haut des bosses ;
  - herbe couchée sur 3 à 7 m le long du mur ;
  - sol plus lisse et humide de rosée hors piste.
  - `forest_shade` précalcule l'ombre des couronnes projetée le long du soleil (canal B de `clairiere_rt.webp`).
  - [shaders/ground.gdshader](shaders/ground.gdshader) (`shade_k`, `shade_tint`) l'applique à partir de 52-66 m, au-delà des vraies ombres ; sur le web (`SHT`, `GSHD`), à 44-56 m.
  - Les ornières ne sont que couleur, relief et rugosité : la surface physique et l'adhérence sont inchangées.
- **Histoire et mouvement.** `ArenaDecor._build_dawn` et le bloc web équivalent ne placent rien dans la zone de conduite : tout est derrière la barrière (AR+1,3 m et au-delà) ou sur la tour, sans collision.
  - Les additions :
    - hautes herbes de lisière (`grass_tuft`, `ArenaGrass._tuft_mesh` devenue statique) ;
    - cinq pneus debout et deux couchés, mangés par l'herbe ;
    - un fanion délavé au sommet de la tour (`flag.gdshader`, onde déphasée) ;
    - des rayons seulement dans la trouée, en 4 ou 5 billboards additifs ([shaders/dawn_ray.gdshader](shaders/dawn_ray.gdshader)) ;
    - une brume basse entre les troncs, 5, 9 ou 14 nappes à phases propres ([shaders/dawn_mist.gdshader](shaders/dawn_mist.gdshader)).
  - Dans [scripts/arena/arena.gd](scripts/arena/arena.gd), `_build_wall` et `_repaired` posent trois planches neuves (0xb08a5e) sur la barrière ; même règle sur le web.
  - Poussière : `CarFx._dawn` ([scripts/vehicle/car_fx.gd](scripts/vehicle/car_fx.gd)) et l'émetteur web lèvent une poussière sèche, brève et légère au-dessus de 9 m/s.
  - Pas d'audio.
- **Bancs ajoutés.**
  - [tools/regression/clairiere_shots.gd](tools/regression/clairiere_shots.gd) et [tools/regression/clairiere_shots_web.js](tools/regression/clairiere_shots_web.js).
  - Scénario fixe : Clairière, huit voitures (x4), Classique, jour, temps clair, graine 4242, 1280 × 720.
  - Quatre vues : départ, poursuite après 3 s, cockpit, virage pied au plancher pendant 4 s.
  - Mesures : chargement, temps par image et à-coups (images de plus de deux fois la médiane).
- **Passes de correction** après les premières captures :
  - sol à contre-jour trop sombre : soleil déplacé vers l'est-nord-est, exposition relevée ;
  - ombres bouchées : hémisphère Godot 1,6 et appoint 0,7 ;
  - web délavé : exposition 1,5 → 1,1 ;
  - brume trop blanche : teintes assombries, opacité 0,4 à 0,6 ;
  - rosée et poussière des bosses trop fortes : valeurs réduites ;
  - ornières peu lisibles : élargies ;
  - mousse décalée de son arbre dans Godot : transformation corrigée.
- **Tests exécutés.** Rendu logiciel uniquement : Godot 4.7.2 `--rendering-driver opengl3` (Compatibility, llvmpipe, Xvfb, `--fixed-fps 60`) et Chromium SwiftShader avec three.js r128. Avant (`f044bd3`) puis après, en séquence, dans le même scénario. Aucune erreur JavaScript ; aucune nouvelle erreur de script Godot.
  - Low (q0), avant → après :
    - Godot : chargement 127,4 → 113,0 s ; ligne droite, image moyenne 298,4 → 295,6 ms (p95 354,5 → 367,7) ; virage, moyenne 253,9 → 226,1 ms, à-coups 3 → 0 sur 240.
    - Web : chargement 121,9 → 118,6 s ; ligne droite, moyenne 362,0 → 398,5 ms (p95 744,2 → 921,2) ; virage, moyenne 328,3 → 341,4 ms, à-coups 51 → 53 sur 240.
  - Standard (q1), avant → après (la passe après a été relancée seule : la première avait atteint la limite de deux heures du lot) :
    - Godot : chargement 1021,7 → 1006,8 s ; ligne droite, moyenne 3701,1 → 4018,3 ms (p95 4115,4 → 4604,1) ; virage 3234,5 → 3232,4 ms, à-coups 0 → 0 sur 240.
    - Web : chargement 487,9 → 517,7 s ; ligne droite, moyenne 2068,0 → 2074,2 ms (p95 4114,8 → 4544,0) ; virage 2232,0 → 2441,2 ms, à-coups 45 → 16 sur 240.
    - Les positions des voitures en virage diffèrent d'une passe à l'autre (IA et physique au pas variable), ce qui rend les écarts de virage approximatifs.
  - Le coût visible en rendu logiciel est d'environ +10 % par image sur le web Low en ligne droite (+4 % en virage) et de +9 % sur Godot Standard en ligne droite. Il n'y a pas de hausse sur Godot Low, ni en virage sur Godot Standard.
  - Écart non lié : `SCRIPT ERROR: Trying to cast a freed object` dans `CarDamage._push` (car_damage.gd:1012), avant comme après.
  - `git diff --check` propre.
- **Coût.**
  - Godot : +8 appels de dessin (racines, mousse, herbes, pneus, mât, fanion, rayons, brume). Web : +8, plus une lecture de texture dans le shader du sol.
  - Sol : +256 Ko au total (+244 Ko pour la couleur).
  - Ciel Godot : +163 Ko, importé avec les réglages par défaut de Godot (non compressé en mémoire vidéo), alors que les ciels « clear » et « cloudy » ont des `.import` versionnés en compression VRAM. Règle AGENTS « pas de .import » respectée : à arbitrer.
  - Web : masque d'ombre calculé au chargement (canvas 4 px/m, trois flous).
- **Abandonné.**
  - Capture High : délai dépassé en rendu logiciel. Standard sert de qualité haute.
  - Branche animée isolée : seuls les conifères existants ondulent en High.
  - Vue cockpit web : le banc montre la paroi orange de l'habitacle avant comme après ; défaut du banc non corrigé.
- **Limites.**
  - Mac Intel, Apple Silicon, iPhone/Safari, GPU réels, rendu Mobile (Vulkan/Metal), xHigh et multijoueur non testés.
  - En Compatibility logiciel, les ombres portées sur le sol restent presque noires dans Godot, avant comme après ; elles couvrent plus de surface à l'aube. Le diagnostic `zz` ponctuel, Low, soleil coupé, fait tomber tout le sol autour de 10/255. Dans ce rendu, l'ambiance et l'hémisphère n'éclairent presque pas le sol : ambiance ×3 donne +10, hémisphère ×3 donne +5, appoint ×4 donne +18. Défaut antérieur non corrigé, car le rendu Mobile (Vulkan) n'est pas disponible ici pour vérifier qu'un appoint plus fort ne l'éclaircirait pas trop. L'export Web de Godot utilise ce rendu Compatibility.
  - Le masque d'ombre lointaine suit la forêt complète, même quand Décors retire des arbres.
  - Les temps logiciels ne prédisent pas les fréquences d'images sur appareil.
- **Reprise.**
  - État Git : [PR 133](https://github.com/aqmtsoudage/Destruction-Fury/pull/133) depuis `claude/laughing-bardeen-0cl6ry`, fusionnée à la demande du propriétaire après fusion de `main` (`fa0d441`, PR 130 à 134, puis `c44f10e`, PR 135 et 137, sans conflit de code). Conflits résolus en gardant les deux côtés : uniformes du sol web (`GU`, `tShd` avec `uAR`/`uSp`/`uHL`), couleurs de la barrière (planches neuves et `CN`), `setTod` (aube et Casse de nuit), `ArenaDecor.set_night`, `ground.gdshader` (ombre lointaine puis `after_rain`). Commentaire de `DAWN_SUN` corrigé (15°, est-nord-est). Contrôle après fusion : réimport Godot (nouvelles classes `CasseNight` et `CasseEpaves`), puis partie Low Clairière avec le banc ci-dessus. Godot : chargement 137,2 s, virage 0 à-coup sur 240, seule l'erreur `CarDamage._push` antérieure (corrigée depuis par la PR 135). Web : 112,5 s, aucune erreur. Captures identiques à l'avant-fusion ; temps non comparables, car les deux clients tournaient en même temps. Après la seconde fusion (PR 135 et 137, préchargement web et `car_damage.gd`, sans recouvrement avec la Clairière), seule la syntaxe JS a été recontrôlée (`node --check`) ; la partie n'a pas été rejouée. La planche avant/après est jointe dans la conversation, non versionnée.
  - Prochaine action :
    - vérifier sur GPU réel (PC Mobile, iPhone Safari) la lisibilité de la piste à l'ombre, la trouée et la brume ;
    - comprendre l'ambiance quasi nulle sur le sol en Compatibility ;
    - mesurer la mémoire vidéo du ciel « dawn » ;
    - décider de l'import compressé ;
    - capturer en High sur matériel réel.

## 21 décembre 2026 — Parking · Refonte « Fermeture de zone » (jalon 1 : plan au sol, zone d'activités, lumière)

Claude Code · `feat/parking-fermeture-de-zone` · départ `0504114` (`main`) · Godot et Web · pas de fusion

- **Avant.** Le Parking était un stade : tribunes, toit, public assis, tours de projecteurs de 32 m, dalle de béton clair quadrillée, deux niveaux surélevés sur piliers avec leurs rampes (`PARK_BRIDGES` / `BRIDGES` A6) et deux tremplins (`RAMPS`), places peintes le long des murs. Partie d'essai (banc ci-dessous, Low, jour) : hauteur maximale d'une voiture au-dessus du sol 3,49 m (Godot), voitures sur les tabliers.
- **Terrain plat.** [tools/gen_arenas.py](tools/gen_arenas.py) : plus de rampes ni de niveaux pour l'arène 6 (`RAMPS` et `BRIDGES` vides) ; [assets/arenas/parking.tres](assets/arenas/parking.tres) régénéré, hauteur 0,00 partout. [scripts/arena/arena.gd](scripts/arena/arena.gd) : `PARK_BRIDGES` supprimé avec ses piliers et leurs obstacles ; [docs/index.html](docs/index.html) : `RAMPS` et `BRIDGES` vides pour A6 (plus de tablier, plus de `deckAt`/`psdf` de pont). [scripts/arena/arena_props.gd](scripts/arena/arena_props.gd) et le `PLACE` web : plus de bottes au pied des tremplins.
- **Plan de l'enceinte.** Huit îlots plantés en bout des doubles rangées (`ParkingZone.ISL` en Godot, `PKG.isl` en web : centres ±15,3 et ±51,7 × ±18,5, 2,6 × 11,2 m) : bordure haute de 0,22 m, haie taillée, un arbre, lampadaire sur les quatre îlots intérieurs. Collision : une boîte de 1,05 m par îlot (`Arena._build_islands`) ; web : `islSdf` dans `psdf` (poussée comme le mur). Obstacles de l'IA : quatre cercles de 1,6 m par îlot (`obstacles`, `OBST`). Les départs en cercle ne touchent aucun îlot de 2 à 12 voitures (vérifié par le calcul des positions), ils sont inchangés. Peinture du sol ([tools/gen_ground.py](tools/gen_ground.py) `Ground.parking`, bloc `if(A6)` du sol web, mêmes données `PKG`) : enrobé sombre plus lisse dans les allées, rustines, poussière au pied des îlots, taches d'huile, traces de manœuvre, places des doubles rangées, axe en pointillés, flèches, passages piétons entre les îlots, aire de livraison hachurée au bout est.
- **Zone d'activités** ([scripts/arena/parking_zone.gd](scripts/arena/parking_zone.gd), nouveau, et bloc `if(A6)` des alentours web). Plus de tribunes, de toit, de drapeaux, de panneaux, de pneus empilés ni de dirigeable : trottoir de béton derrière la barrière (public debout, comme au Champ de maïs), rangées du personnel (nord, sud, ouest) avec leurs voitures garées, allée de service, bandes plantées, clôture rigide, portail coulissant fermé sous un portique à enseigne (repère), poste de garde à fenêtre chaude, voiture de police devant le poste, ambulance devant l'accès dégagé de l'ouest, neuf hangars et une cheminée de 44 m à feu rouge lent derrière la clôture. Rien n'est atteignable hors de l'enceinte : aucune collision n'y est ajoutée.
- **Voitures garées** ([tools/gen_parking_cars.py](tools/gen_parking_cars.py), nouveau) : carrosseries du jeu (compacte `ht`, mini `ji`, break `wg`, berline `mu`, SUV `dt` et `ra`, pick-up `pk`, fourgon `tr` pour l'ambulance) simplifiées à environ 1 200 triangles, quatre roues simples, et les 94 places (modèle, couleur, priorité, position) : `docs/maps/parking_cars.bin` et [assets/arenas/parking_cars_data.gd](assets/arenas/parking_cars_data.gd). Même tirage dans les deux versions ; le jeu garde les places sous 255 × (0,48 + 0,2 × Décors), 47 en Low. Échelle × 1,38 comme les voitures du jeu, ambulance × 1,13. Pas de physique, pas d'IA, pas d'ajout au catalogue. Police : blanc, bas de caisse bleu nuit, filet bleu, rampe de toit ; ambulance : blanc, bande en damier jaune et vert ; gyrophares lents (respiration de 2,4 s, pas de stroboscope).
- **Textures** ([tools/gen_decor_textures.py](tools/gen_decor_textures.py) `zone()`, copiées dans `docs/tex/`) : `zone_sign.png` (enseignes inventées : « Zone d'activités du Pré-Long », poste de garde, quai B), `zone_fence.png` (panneau rigide, transparence), `zone_clad.png` (bardage nervuré des hangars).
- **Lumière.** Les quatre tours deviennent des mâts de parking de 18 m à tête plus petite, sodium ambré (`ArenaDecor._build_lights`, tours web) ; éteints le jour, sans halo. Nuit « heure bleue » (`Weather._pz`, `setTod` A6) : ciel encore bleu (hémisphère 0x6a82c0 à 0,62), brume bleu marine de 90 à 380 m, rebond chaud ; bande dégradée bleu profond autour de l'horizon derrière les hangars ([shaders/sky_band.gdshader](shaders/sky_band.gdshader)) ; hangars en silhouette ; 22 lampadaires de deux teintes, une lampe d'îlot qui grésille, flaques de lumière additives au sol dès Low ([shaders/light_pool.gdshader](shaders/light_pool.gdshader)) ; vraies lumières (six, sans ombre) seulement en High et xHigh ; projecteurs des mâts à 0,3 (Godot) / 0,45 (web), sans faisceau.
- **Aperçu.** `assets/ui/maps/parking.webp` et `docs/maps/parking.webp` régénérés par `tools/gen_map_previews.gd -- parking` (menu et écran de chargement, les deux versions) ; les autres aperçus ne changent pas.
- **Bancs** (nouveaux) : [tools/regression/parking.gd](tools/regression/parking.gd) et [tools/regression/parking_web.py](tools/regression/parking_web.py), vues poursuite, cockpit, ensemble, portail, ilot, rangee, choc (joueur lancé à 12 m/s contre un îlot), partie (20 s de jeu : voitures bloquées, sorties, hauteur maximale), temps par image.
- **Corrections apportées après les premiers rendus.** Halos des mâts visibles en plein jour (taches blanches près de la caméra) : cachés le jour. Bras des lampadaires d'îlot tournés vers l'îlot au lieu de l'allée : retournés. Haies presque noires (Godot) et vert acide (web) : teintes rapprochées. Projecteurs des mâts trop blancs la nuit en High (tache au centre du terrain, web) : ambrés et baissés.
- **Tests réellement faits** (Godot 4.7 llvmpipe et Chromium SwiftShader, 960 × 540, huit voitures, graine fixe). `node --check` : SYNTAX_OK. Import Godot sans erreur de script. Partie d'essai Low jour : Godot hauteur maximale 0,07 m (3,49 avant), aucune sortie, aucune voiture bloquée 4 s ; web hauteur maximale 0, une voiture bloquée une fois 4 s. Choc contre l'îlot : arrêt à x 11,2 (Godot) et 10,9 (web) pour un bord d'îlot à 14,0 et une demi-longueur de 2,9 m ; pas de traversée. Captures Low jour et nuit (Godot, web), High jour et nuit (web). Temps par image Low jour, poursuite : Godot 296 ms avant, 176 ms après ; web 218 ms avant, 196 ms après (rendu logiciel, valeurs relatives ; le stade et son public assis ne sont plus dessinés). Web High : 1 112 ms jour, 1 362 ms nuit (pas de mesure « avant » au même réglage).
- **Limites.** Erreur déjà présente, hors périmètre : `Trying to cast a freed object` dans `CarDamage._push` (`car_damage.gd:1012`, Godot) pendant la partie d'essai. Rien mesuré sur GPU, iPhone ni Mac Intel. Godot High en cours de rendu au moment de ce jalon ; Standard et xHigh non rendus.

## 21 décembre 2026 — Parking · Refonte « Fermeture de zone » (jalon 2 : coût mesuré, comparaison avant / après, point de reprise)

Claude Code · `feat/parking-fermeture-de-zone` · suite du jalon 1 (`c0796e8`) · Godot et Web · PR brouillon, pas de fusion

- **Avant.** Au jalon 1, les mesures n'étaient pas faites dans le même scénario que la version de départ, et une première série « même cadrage » (après une vue de combat) donnait Godot Low plus lent après qu'avant (jour 303 contre 241 ms, nuit 212 contre 176 ms).
- **[scripts/arena/parking_zone.gd](scripts/arena/parking_zone.gd) et bloc A6 web.** Enrobé de la zone et gravier en anneaux (`_ring`) autour du sol de l'arène au lieu de deux grands plans dessinés dessous : plus de pixels du terrain dessinés deux ou trois fois. Flaques de lumière ramenées à 6–6,5 m de rayon, bande de l'heure bleue ramenée à 90 m de haut ([shaders/sky_band.gdshader](shaders/sky_band.gdshader), même réglage web). [tools/gen_parking_cars.py](tools/gen_parking_cars.py) : 700 triangles par voiture (1 000 pour l'ambulance) au lieu de 1 100 ; `docs/maps/parking_cars.bin` (68 Ko) et `assets/arenas/parking_cars_data.gd` régénérés, mêmes places.
- **[scripts/arena/weather.gd](scripts/arena/weather.gd), `setTod` web.** Projecteurs des mâts de nuit plus ambrés (0xffa860) et plus bas (Godot × 0,22, web 0,35) : le rendu High de nuit montrait un sol orangé uniforme qui écrasait le bleu de l'heure bleue.
- **Bancs.** `tools/regression/parking.gd` et `parking_web.py` : temps de chargement (`CHARGEMENT_S`), image la plus longue et 90e centile (`max`, `p90`) en plus du temps moyen.
- **Tests réellement faits.** Captures « avant » au même cadrage depuis une copie de `main` (`0504114`, bancs du Parking copiés dedans, non commités là) et depuis une copie de `docs/` de départ ; huit voitures, graine fixe, 960 × 540, Low. Temps par image en poursuite au départ, deux séries alternées avant / après, rendu logiciel seul sur la machine (2 cœurs, bruit d'environ ± 20 %) :
  - Godot jour : 187,6 et 167,2 ms avant, 203,6 et 180,1 ms après (≈ + 8 %) ; nuit : 173,5 et 200,4 ms avant, 203,2 et 257,3 ms après (≈ + 23 % ; une troisième mesure après : 213 ms). Essais sans la bande d'horizon (235 ms) et sans les flaques (213 ms) : aucune des deux n'explique seule l'écart, qui reste dans le bruit de mesure de ce poste.
  - Web jour : 204,4 et 177,2 ms avant, 203,9 et 184,4 ms après (≈ + 2 %) ; nuit : 223,3 et 240,5 ms avant, 186,7 et 205,5 ms après (≈ − 15 %).
  - Chargement jusqu'au compte à rebours (Godot) : 49,4 et 55,3 s avant, 47,9 et 51,8 s après ; jusqu'au menu prêt (web) : 19,9 à 24,1 s avant, 19,4 à 22,6 s après.
  - Godot High de nuit rendu (poursuite, îlot) sans erreur ; Web High jour et nuit rendu.
  - Dernier rendu de contrôle (Godot jour : poursuite, cockpit, ensemble, portail, îlot, combat ; nuit : poursuite, ensemble, portail, îlot ; web : mêmes vues et séquence de course, cockpit) : aucune `SCRIPT ERROR`, aucune erreur de page en dehors de `net::ERR_FAILED` (ressource externe bloquée par le banc, déjà présente avant).
- **Limites.** Ces temps viennent d'un rendu logiciel : ils ne disent rien d'un GPU, d'un iPhone ni d'un Mac Intel, qui n'ont pas été testés. Godot Standard et xHigh, web Standard et xHigh non rendus. Pas de test multijoueur ni de toutes les météos. L'erreur `Trying to cast a freed object` (`CarDamage._push`, `car_damage.gd:1012`) apparaît encore pendant certaines parties d'essai ; elle existe sur `main`.

### Point de reprise

- **Mission / agent / date.** Refonte complète du Parking (« Fermeture de zone »), Godot et Web, demandée le 21 décembre 2026 ; Claude Code.
- **État Git.** Branche `feat/parking-fermeture-de-zone`, départ `0504114`, jalons `c0796e8` et le commit de cette entrée ; PR brouillon vers `main`, non fusionnée.
- **Décisions durables.** Terrain du Parking entièrement plat (plus aucune rampe ni bosse ni niveau) ; îlots de l'enceinte = obstacles pleins (collision et IA), tout ce qui est derrière la barrière est hors d'atteinte et sans collision ; voitures garées = carrosseries du jeu cuites sans physique (`tools/gen_parking_cars.py`, places communes aux deux versions) ; pas de tribune ni de toit au Parking ; nuit = heure bleue propre au Parking (`Weather._pz`, `setTod` A6) ; vraies lumières des lampadaires seulement à partir de High, flaques additives dès Low. Écarté : rendre les voitures garées percutables (pas de nouveau système de dégâts), garer des voitures dans l'enceinte.
- **Points ouverts.** Mesures sur matériel réel (Low sur puce intégrée, iPhone Safari) ; rendu Standard et xHigh ; l'écart de temps Godot de nuit (+ 8 à + 23 % en logiciel) à confirmer sur GPU ; les couleurs de végétation diffèrent un peu entre Godot (plus sombre) et Web.
- **Prochaine action.** Ouvrir le Parking sur un GPU réel en Low et High, jour et nuit, avec `tools/regression/parking.gd` (Godot) et `parking_web.py` (Web, Chromium avec GPU), et comparer les temps à ceux de `main` dans les mêmes vues.

## 21 décembre 2026 — Parking · Voitures garées destructibles, abris de chariots et chariots (jalon 3)

Claude Code · `feat/parking-fermeture-de-zone` · suite du jalon 2 (`42d9575`) · Godot et Web · PR brouillon #136, pas de fusion

- **Avant.** L'enceinte du Parking ne contenait que les îlots et des plots ; toutes les voitures garées étaient hors d'atteinte, derrière la barrière, sans physique. Demande du propriétaire : quelques voitures garées dans le parcours qui se détruisent comme les voitures du jeu, des abris de chariots et des chariots, destructibles.
- **Voitures garées dans l'enceinte** (`ParkingZone.PARKED`, `PKG.parked`) : six vraies voitures du jeu (break `wg`, compacte `ht`, SUV `ra` et `dt`, berline `mu`, pick-up `pk`), peinture unie, sans numéro, sur des places des doubles rangées, à plus de 6 m de tous les départs de 2 à 12 voitures. Sans pilote ni IA, frein à main serré (le frein seul passe en marche arrière à l'arrêt : premier essai, voitures parties à reculer jusqu'au mur, corrigé). Elles se déforment, perdent leurs pièces, prennent des dégâts et brûlent comme les autres, mais ne sont pas des concurrentes : hors du compte des voitures en course, du vainqueur, de la disqualification sans contact, des cibles de l'IA et des missiles, du spectateur, des résultats, des annonces et des destructions comptées. Pas en multijoueur.
  - Godot : [scripts/vehicle/car.gd](scripts/vehicle/car.gd) `parked` (pas de destruction comptée dans `die`) ; [scripts/main.gd](scripts/main.gd) `parked`, `_spawn_parked` (en fin de `_spawn_cars`, menu compris), contacts (`_process_contacts` sur `cars + parked`), épave quand les PV tombent à 0 (`_rules`), nettoyage (`_clear_cars`).
  - Web : voitures ajoutées à `cars` avec `c.parked` dans `newMatch` ; exclues dans `rules`, `aliveN`, `think` (cible), `msTarget`, le spectateur, `showRes` et `die` ; `think` les laisse au frein à main ; pas de numéro quand `num` vaut 0 (`uDr.z`).
- **Abris de chariots** (`ParkingZone.SHELTERS`, `PKG.shel` : quatre, dans les places voisines des îlots intérieurs) : [scripts/arena/cart_shelter.gd](scripts/arena/cart_shelter.gd) (nouveau, `CartShelters`) et `SHELT`/`shelPieces` (web), sur le principe de la grange du Champ de maïs : six poteaux, huit lisses et deux toits translucides par abri ; intacts, ils arrêtent une voiture lente ; au-delà de 3 m/s, les morceaux autour du choc se détachent et roulent, une lisse ou un toit qui ne porte plus sur rien tombe à son tour.
- **Chariots** (`cart` dans `FURN`, Godot et Web) : grille d'acier, poignée rouge, roulettes, 16 kg ; renversés et poussés au contact, ils éclatent en éclats de métal au-delà de 7 m/s (seuil `bv` par type, 9 m/s par défaut comme avant pour les bottes, cagettes et citrouilles). Trois rangés sous chaque abri, six laissés sur les allées. Web : les plots du Parking reprennent enfin les positions de Godot (ils étaient restés à l'ancien plan au jalon 1).
- **Bordure des îlots** : anneau continu qui suit l'arrondi (Godot `_kerb_tris`, web même construction) ; avant, les boîtes des arrondis se voyaient comme des blocs épars au bout des îlots.
- **Bancs** : vues `abri`, `choc_abri` (joueur lancé à 14 m/s contre un abri) et `choc_garee` (contre la voiture garée de (28,55 ; 15,7)).
- **Aperçu** du Parking régénéré (menu et chargement, Godot et Web).
- **Tests réellement faits** (llvmpipe et SwiftShader, 960 × 540, Low, jour, huit concurrents, graine fixe). `node --check` : SYNTAX_OK ; import Godot sans erreur de script. Choc contre un abri : Godot, morceaux détachés et joueur arrêté dans l'abri ; web, 12 morceaux détachés. Choc contre la voiture garée : Godot 100 → 92,5 PV, poussée de 7,2 m ; web 100 → 93,6 PV, poussée de 2,8 m ; elle reste en place sinon. Partie d'essai : Godot, aucune voiture bloquée ni sortie, hauteur maximale 0,44 m ; web, concurrents non bloqués (les six voitures garées restent à l'arrêt, comme attendu). Temps par image en poursuite au départ, deux mesures : Godot 166,6 et 158,3 ms (jalon 2 : 203,6 et 180,1) ; web 233,9 et 242,2 ms (jalon 2 : 203,9 et 184,4), soit environ + 20 % côté web pour six voitures complètes de plus.
- **Limites.** Rien mesuré sur GPU, iPhone ni Mac Intel. Nuit, High, Standard et xHigh non rendus pour ce jalon. Godot : les explosions du mode Nawak ne touchent pas les voitures garées (web : si). L'erreur déjà présente `Trying to cast a freed object` (`CarDamage._push`) revient plus souvent pendant la partie d'essai (12 fois), puisqu'il y a plus de chocs. Les abris ne cassent que sous les concurrents (pas sous une voiture garée poussée).
- **Prochaine action.** Mesurer le Parking sur GPU réel (Low et High, jour et nuit) avec les bancs du Parking ; décider si le coût web des six voitures garées est acceptable sur iPhone, sinon en garder quatre.

## 21 décembre 2026 — Parking · Carcasses brûlées à la place des voitures garées destructibles (jalon 4)

Claude Code · `feat/parking-fermeture-de-zone` · suite du jalon 3 (`1f161bf`) · Godot et Web · PR brouillon #136, pas de fusion

- **Avant.** Le jalon 3 avait posé six vraies voitures du jeu, destructibles, dans l'enceinte ; côté web, elles coûtaient environ + 20 % par image en Low (logiciel). Demande du propriétaire : six carcasses de voitures brûlées à la place, pour limiter le surcoût.
- **Retiré.** Tout le système des voitures garées destructibles : `parked` de [scripts/vehicle/car.gd](scripts/vehicle/car.gd) et [scripts/main.gd](scripts/main.gd) (fichiers revenus à leur état du jalon 2), et côté web la création dans `newMatch` et les exclusions (`rules`, `aliveN`, `think`, `msTarget`, spectateur, `showRes`, `die`, numéro masqué).
- **Carcasses brûlées** (`ParkingZone.WRECKS`, `PKG.wreck`, mêmes six places) : [scripts/arena/parking_zone.gd](scripts/arena/parking_zone.gd) `_build_wrecks` et bloc « burnt-out wrecks » du web. Mêmes carrosseries cuites que les rangées du personnel (`docs/maps/parking_cars.bin`), sans pneus (on ne garde que les jantes, sur lesquelles la carcasse repose), sans vitres, feux ni plaque ; peinture carbonisée, cendre sur le dessus, rouille par endroits ; un peu de roulis et de tangage. Une seule surface par carcasse, aucune physique de voiture. Obstacles fixes : boîte de 1,4 m (Godot, `Arena._build_islands`), boîte arrondie dans `islSdf` (web), trois obstacles de l'IA chacune. Brûlure au sol sous chacune ([tools/gen_ground.py](tools/gen_ground.py) et bloc `if(A6)` du sol web, peinture du Parking régénérée).
- **Bancs** : `choc_garee` devient `choc_epave` (joueur lancé à 14 m/s contre la carcasse de (28,55 ; 15,7)), vue `epave`.
- **Aperçu** du Parking régénéré.
- **Tests réellement faits** (llvmpipe et SwiftShader, 960 × 540, Low, jour, huit concurrents, graine fixe). `node --check` : SYNTAX_OK ; import Godot sans erreur. Choc contre la carcasse : le joueur s'arrête à z 9,9 (Godot) et 9,4 (web), soit son avant contre l'arrière de la carcasse (z 12,5) ; il prend des dégâts comme contre un mur. Partie d'essai : aucune sortie ; Godot hauteur maximale 0,07 m. Temps par image en poursuite au départ, deux mesures : Godot 144,6 et 135,8 ms (jalon 3 : 166,6 et 158,3) ; web 231,7 et 206,7 ms (jalon 3 : 233,9 et 242,2 ; jalon 2 : 203,9 et 184,4). Captures de la carcasse de jour (Godot, web) et de nuit (Godot).
- **Limites.** Mesures en rendu logiciel, très bruitées (± 20 %) : pas de conclusion pour un GPU, l'iPhone ou le Mac Intel, non testés. Les carcasses ne bougent pas et ne se cassent pas (choix : obstacles fixes). High, Standard et xHigh non rendus pour ce jalon. L'erreur déjà présente `Trying to cast a freed object` (`CarDamage._push`) apparaît toujours pendant les parties d'essai.
- **Prochaine action.** Mesurer le Parking sur GPU réel (Low et High, jour et nuit) avec `tools/regression/parking.gd` et `parking_web.py`.
- **Fusion de `main` (`dab8f9f`, PR #133, #135, #137) dans la branche.** Conflits résolus en gardant les deux côtés : `scripts/arena/arena.gd` (barrière réparée de la Clairière + commentaire des ponts), `scripts/arena/arena_decor.gd` (`set_night` : mâts du Parking puis aube de la Clairière), `docs/index.html` (base du sol : enrobé du Parking dans la nouvelle structure de la Clairière ; `setTod` : version de `main` avec l'heure bleue, les mâts et `pkSet` du Parking, faisceaux cachés au Parking), `log.md` (entrées des deux côtés). `parking.tres` et la peinture du sol du Parking régénérés avec les générateurs fusionnés : identiques. Vérifié après fusion : `node --check` (SYNTAX_OK), import Godot sans erreur, Godot Low jour (poursuite, abri, partie d'essai : aucune voiture bloquée, aucune sortie, hauteur maximale 0,09 m, plus aucune `SCRIPT ERROR` grâce à la correction de `CarDamage._push` venue de `main`) et nuit (poursuite), web Low jour (poursuite, abri, partie) et nuit (poursuite), sans erreur de page hors `net::ERR_FAILED`.

## 21 décembre 2026 — Performances · Voiture de préparation construite par tranches, montage plus rapide (Web)

Claude Code · `claude/charming-rubin-53hq4w` · base `c44f10e` (PR #137) · Web uniquement · suite de l'entrée « Supports des véhicules préparés pendant le menu »

- **Avant.** `warmSup` (PR #135) découpait le calcul des supports, mais construisait d'un coup la voiture hors scène de chaque modèle neuf : à-coups dans le menu (jusqu'à 235 ms par appel en xHigh sur ce PC, 36 ms en Standard, 23 ms en Low). Le montage d'une voiture, préparée ou non, passait surtout dans `panel` (tous les triangles de la caisse testés pour chaque ouvrant), `computeVertexNormals` de three et la boucle de `mkBP`.
- **[docs/index.html](docs/index.html)**
  - `Car` : `build` devient `buildJ` (générateur) ; `build()` le vide d'un coup, comme avant. Une voiture `supA` garde `this.bJ` sans rien construire dans le constructeur, n'est pas ajoutée à la scène et saute `supLate`, `thin`, `mkBP`, `chInit` (inutiles au calcul des supports, qui s'en passait déjà en partie normale).
  - `buildV` : générateur ; la boucle des groupes passe de `forEach` à `for` (`return` → `continue`) avec une tranche par groupe ; tranches aussi après `hidAttach` et `engBay`, et dans `buildJ` après `buildV`.
  - `vGeoJ` (nouveau) : `vGeo` par tranches (décodage, normales, sphère) ; `vGeo` le vide d'un coup. Si une autre voiture a rempli `V.gc[gi]` entre deux tranches, c'est sa géométrie qui est gardée.
  - `vNorm` (nouveau) : normales calculées sur les tableaux, mêmes opérations et même ordre que `computeVertexNormals`/`normalizeNormals` de three r128 ; utilisé dans `vGeoJ`, pour les géométries déformables et pour les ouvrants.
  - `panel` : générateur (tranche toutes les 10 000 faces) ; nouveaux arguments `zl`, `zh` : une face dont le centre n'est pas dans l'intervalle de longueur du test est écartée avant le test complet (même expression que l'argument `z` du test, donc même sélection).
  - `mkBP` : `fromBufferAttribute` + `applyMatrix4` écrits en ligne sur le tableau (mêmes opérations ; repli sur l'ancien chemin pour un attribut entrelacé).
  - `warmGo` (nouveau) et `warmSup` : construction (`bJ`) puis calcul (`supJ`) dans le même générateur, par tranches de 4 ms ; arrêt du calcul si `V.sup` arrive d'ailleurs.
- **Contrôles** (Chromium headless, SwiftShader, sur demande du propriétaire en Low et Standard ; xHigh seulement pour les premières mesures).
  - Résultat identique à `main` (copie de `c44f10e` servie à côté), 30 modèles, Low et Standard (et xHigh avant l'ajout de `mkBP`) : empreinte de `V.sup` (calcul d'un bloc et par tranches), positions, normales, index et couleurs des géométries déformables et des ouvrants, faces et boîtes des pièces, points de collision `bp`, `top`, inerties `Ir`/`Ip`. `vNorm` comparé directement à `computeVertexNormals` sur toutes les géométries indexées de x4, jp, ht, cy (xHigh) : 0 écart.
  - Menu réel (`warmSup` à chaque image, 7 modèles neufs), appel le plus long, `main` → branche : Standard 36,4 → 17,0 ms (appels > 16 ms : 6 → 2) ; Low 23,1 → 13,8 ms (2 → 0). xHigh, avant l'ajout des dernières tranches : 235 → 57 ms.
  - Montage des 30 modèles aux supports prêts (somme des minima sur 3 essais), `main` → branche : Standard 211 → 150 ms, Low 208 → 146 ms.
  - Tous les ouvrants arrachés (probe7b), Low et Standard : 0 pièce dans le vide. `web_test.js` q=0 et q=1 : 18 captures sur 18, rc=0. Démo puis `startGame` : Classique Low et Fury Standard, 8 voitures du tirage préparé, 0 erreur.
- **Limites.** Restent des pas de 10 à 20 ms : les normales d'une caisse entière (`vNorm` d'un bloc) et, par moments, le ramasse-miettes du navigateur. xHigh n'a pas été remesuré après les dernières tranches et `mkBP`. Non vérifié : Safari/iPhone, GPU physique, cadence réelle de la démo.
- **Fusion de `main` (PR #133 et #136).** Seul `log.md` en conflit (entrées des deux côtés gardées) ; `docs/index.html` fusionné sans conflit, aucune fonction touchée ici n'y change. Après fusion, Low : empreintes identiques à `main` sur 30 modèles, démo puis `startGame` Classique, 8 voitures du tirage préparé, 0 erreur.
- **Reprise.** Si un à-coup reste sensible sur iPhone, mesurer d'abord sur l'appareil (démo, relance, départ) ; piste suivante : découper `vNorm` des grosses caisses.

## 21 décembre 2026 — City · Refonte « Le dernier rayon » (Godot et Web)

Claude Code · `claude/awesome-edison-dm638o` · base `0504114` · Godot et Web · PR brouillon, pas de fusion

- **Avant.** City était une grande place rectangulaire ouverte (140 × 92 m), bordée de quatre barres d'immeubles identiques, avec tremplins, public derrière la barrière, voitures de police à gyrophare et ciel de plein jour : la même lecture que Parking, sans rues.
- **Parti pris.** Quartier fatigué en fin d'après-midi : soleil chaud à 26° au-dessus de l'ouest, rues à l'ombre, lumière qui débouche sur la place. Repère unique : un cinéma de quartier (marquise et enseigne verticale « RAYON ») au fond de la place, dans l'axe du boulevard. Aucune marque réelle, aucun pack externe.
- **Plan unique : [tools/city_plan.py](tools/city_plan.py)** (nouveau) — enceinte 140 × 92 m, trois îlots bâtis à pans coupés, place 48 × 36 m, boulevard ouest de 18 m (entrée rapide), deux rues courtes de 12 m au nord et au sud (freiner, relancer), rues de ceinture ; aucune impasse ; trottoirs de 2,5 m franchissables (bordure de 14 cm en rampe) ; plus aucun tremplin ni bosse (collisions comprises). Départs, caisses Nawak (12, comme avant), carrefours et liens de l'IA, arbres, plaques d'égout, rues de fond fermées (blocs de béton, grille ; police et ambulance fictives derrière le périmètre ouest, sans gyrophare).
- **[tools/gen_city.py](tools/gen_city.py)** (nouveau) — écrit d'après le plan `assets/arenas/city_data.gd` (`CityData` : `BLOCKS`, `NAV`, `SPAWNS`, `NODES`, `LINKS`, `ITEMS`, `FIXED`, `PROPS`, `DECOR`), `docs/maps/city.json` et le bloc `/*CITY<*/…/*>CITY*/` de `docs/index.html`. Façades par travées sur un atlas, commerces (stores, enseignes, une vitrine allumée sur cinq), balcons, toits, immeubles de l'enceinte, rues de fond, lointain simplifié, vie de rue (livraison devant un commerce, terrasse aux chaises empilées, affiches déchirées, voitures garées dans des retraits). Les obstacles fixes (arbres, véhicules garés) sont des cercles de collision ; le mobilier renversable reprend les modèles existants.
- **[tools/gen_city_facade.py](tools/gen_city_facade.py)** — réécrit : atlas 8 × 8 (enduit, brique, pierre, rez-de-chaussée, cinéma, marquise, enseigne, toits, enseignes de commerces fictives, affiches) ; sorties `city_fac_a.jpg` (2K), `city_fac_a1k.jpg` (Web mobile), `city_fac_e.jpg` (émissif). Leurs `.import` sont versionnés avec les mipmaps, comme ceux de `fac_block_*`. `fac_stone_*` et `shaders/gyro.gdshader`, que seule l'ancienne City utilisait, sont supprimés.
- **[tools/gen_arenas.py](tools/gen_arenas.py), [tools/gen_ground.py](tools/gen_ground.py) (`paint_city`), [tools/gen_sky.py](tools/gen_sky.py) (ciel `evening`)** — terrain sans tremplin, peinture du sol tirée du plan (bitume rapiécé, dalles de la place, bordures de pierre, fil d'eau, passages piétons, traces), ciel de fin d'après-midi (Poly Haven CC0 `kloppenheim_06_puresky`). Les trois `evening_*.jpg.import` sont versionnés avec les réglages des autres ciels (compression VRAM), comme eux. Le Web charge la peinture telle quelle (`docs/maps/city_sol_{c,b,r}.webp`) ; l'image de Godot est éclaircie (gamma 0,62) : mesuré soleil éteint, la même image y donnait un sol environ quatre fois plus sombre que sur le Web (rues à l'ombre noires), alors que l'image du Parking, plus claire, y est éclairée normalement.
- **Godot.** [scripts/arena/arena.gd](scripts/arena/arena.gd) : `blocks`, `psdf`/`psdf_normal` (zone roulable : enceinte et îlots ; `sdf` reste l'enceinte), `sight`, `route` (plus court chemin par les carrefours), `spawn_at`, `_build_blocks` (collisions des îlots et des obstacles fixes), mur d'enceinte masqué. [scripts/arena/city_decor.gd](scripts/arena/city_decor.gd) (nouveau) : décor en MultiMesh par famille, un maillage et un matériau pour toutes les façades, stores ([shaders/city_awning.gdshader](shaders/city_awning.gdshader), un sur sept bouge un peu), lanternes à partir de High ; le mur porteur est dessiné après les façades (`render_priority`), ce qui évite de l'ombrer derrière elles. [scripts/arena/arena_decor.gd](scripts/arena/arena_decor.gd) : City sans gradins ni public, ancien `_build_city` retiré, alentours repoussés à 75 m. [scripts/arena/arena_props.gd](scripts/arena/arena_props.gd) : mobilier lu dans `CityData.PROPS`. [scripts/arena/weather.gd](scripts/arena/weather.gd) et [backdrop.gd](scripts/arena/backdrop.gd) : lumière de fin d'après-midi de City (jour seulement), ciel `evening`. [scripts/ai/ai_driver.gd](scripts/ai/ai_driver.gd) : à City, l'IA vise par `route` et s'écarte des façades par `psdf`. [scripts/camera/car_camera.gd](scripts/camera/car_camera.gd) : caméra tenue à 1,8 m des façades (hors des stores). [scripts/main.gd](scripts/main.gd) : départs par `spawn_at`. [scripts/modes/nawak.gd](scripts/modes/nawak.gd) : caisses aux places de `CityData.ITEMS`, projectiles arrêtés par les îlots. Les autres arènes gardent leur comportement (`blocks` vide : `psdf` = `sdf`).
- **Web ([docs/index.html](docs/index.html)).** `CITY`, `sdfO` (enceinte seule), `sdf` avec îlots pour City, `cityD`/`cityH`/`cityIn`/`cityRoute`, `cityDecor`/`cityBuild` (InstancedMesh ; Lambert en Low ; façades dessinées en premier), ancien habillage de City retiré, sol extérieur en bitume, `setTod` (mêmes valeurs de lumière que Godot : hémisphère 0x7f93c6 / 0x5a4836 × 0,55, soleil 0xffb47c × 3, direction (−88, 44, 19)), IA par carrefours, départs, caisses Nawak et mobilier lus dans `CITY`, caméra de poursuite à 1,8 m des façades.
- **Aperçu et guide.** [tools/gen_map_previews.gd](tools/gen_map_previews.gd) : cadrage propre à City (depuis le boulevard vers la place ; l'orbite ne montrait que des toits) ; seuls `assets/ui/maps/city.webp` et `docs/maps/city.webp` sont régénérés. [guides/agents/arenes.md](guides/agents/arenes.md) : outils de City ajoutés au tableau.
- **Bancs.** [tools/regression/city.gd](tools/regression/city.gd) et [tools/regression/city_web.py](tools/regression/city_web.py) (nouveaux) : mêmes vues, 960 × 540, huit voitures, graine fixe ; temps de chargement et d'image ; trace des voitures confiées à l'IA.
- **Tests réellement faits.** Godot 4.7, rendu Compatibilité logiciel (Mesa llvmpipe), et Chromium headless (SwiftShader), sans GPU ; valeurs relatives seulement. `node --check` du script principal : OK. Import Godot sans erreur de script. Low et High rendus sur les deux clients, jour ; Low de nuit sur les deux. Vues : place, boulevard, rues courtes, rue du nord, rue de l'est, cinéma, poursuite, habitacle, aérienne. Temps d'image Low, vue de poursuite, huit voitures : Web 183–188 ms (avant, même protocole : 213–224 ms) ; Godot 240–274 ms (avant : 254 ms). Chargement Low : Web 47–57 s (avant 49–60 s), Godot 62–67 s. High : Web 2,4 s par image (avant 2,0 s), Godot 3,2 s (avant non mesuré) ; ces deux mesures High datent d'avant le changement d'ordre de dessin et n'ont pas été refaites. IA : Godot, 12 voitures dont un bus, 80 et 90 s, toutes les voitures circulent par le boulevard, les rues courtes et la ceinture, aucune bloquée dans un bâtiment ; Web, 12 voitures, 90 s en temps réel (rendu coupé), même constat. Nawak Godot 40 s : pas d'erreur propre à City. [Planche avant/après](guides/audit-corrections/city-dernier-rayon.jpg).
- **Défauts trouvés et corrigés en jouant.** Deux départs face à face dans la même rue (choc frontal à 2,5 s) : réorientés. Sol vert dans les rues fermées côté Web. Dessous des arbres noirs côté Godot (hémisphère négatif d'un essai, retiré). Caméra de poursuite dans les stores. Coût du mur caché derrière les façades.
- **Limites.** Rien vérifié sur iPhone, Mac Intel ni GPU réel ; le moteur de rendu Mobile de Godot (Vulkan) n'a pas pu être lancé ici : la lumière de City n'y est pas vérifiée. Standard et xHigh non rendus. Multijoueur non testé. Sous Godot High, la place est plus dorée et plus contrastée que sur le Web. L'erreur de script `Trying to cast a freed object` (`car_damage.gd:1012`, `_push`) apparaît en combat ; elle vient du système de dégâts, non modifié ici. Le circuit de l'est sert peu à l'IA.
- **Reprise.** Travail sur `claude/awesome-edison-dm638o`, PR brouillon. Prochaine action : jouer City sur un GPU réel (Mobile) et sur iPhone, puis ajuster si besoin les trois valeurs de lumière de City dans `weather.gd` (`_ev`) et `setTod` (bloc A7), à garder identiques des deux côtés. Pour modifier le plan : `tools/city_plan.py`, puis `gen_city.py`, `gen_arenas.py`, `gen_ground.py 7`.
- **Fusion de `main` (`28b30a5`) dans la branche.** Conflits dans `docs/index.html`, `log.md`, `arena.gd`, `arena_decor.gd`, `weather.gd`, `gen_arenas.py`, `gen_ground.py`, `gen_sky.py` : les deux côtés sont gardés (Parking « Fermeture de zone », aube de la Clairière, City). Vérifié après fusion : `node --check` OK, import Godot sans erreur de script, City Low rendue sur Godot (268 ms par image en médiane) et sur le Web (217 ms en médiane, simulation de 45 s sans erreur), Parking chargé sur Godot et sur le Web sans erreur nouvelle.
- **Fusion de `main` (`4345874`) dans la branche.** Seul `log.md` était en conflit (entrées des deux côtés gardées). Vérifié après fusion : `node --check` OK, import Godot sans erreur de script, City Low chargée sur Godot et sur le Web.
## 21 décembre 2026 — Parking · Îlots franchissables : herbe et haies écrasables, arbres qui plient

Claude Code · `feat/parking-ilots-franchissables` · départ `28b30a5` (`main`) · Godot et Web

- **Avant.** Les huit îlots plantés étaient des obstacles pleins (boîte de 1,05 m en Godot, `islSdf` en web, quatre obstacles de l'IA chacun) ; haie et arbre ne réagissaient pas. Demande du propriétaire, Parking seulement : herbe écrasable, arbres qui se tordent quand on fonce dessus, îlots franchissables.
- **Terrain** ([tools/gen_arenas.py](tools/gen_arenas.py) `isl_h`, `islH` du web) : chaque îlot est relevé de 0,18 m, la bordure se franchit sur 0,3 m ; `assets/arenas/parking.tres` régénéré (hauteur 0 à 0,18). Le reste du parking reste plat.
- **Collisions.** Godot ([scripts/arena/arena.gd](scripts/arena/arena.gd) `_build_islands`) : plus de boîte par îlot ; seuls les poteaux des quatre lampadaires d'îlot (`ParkingZone.island_lamps`) sont des cylindres solides et des obstacles de l'IA ; les carcasses brûlées ne changent pas. Web : `islSdf` ne garde que les carcasses, poteaux ajoutés à `PILLARS` (`PKG.lamps`), `OBST` = poteaux et carcasses.
- **Îlots** ([scripts/arena/parking_zone.gd](scripts/arena/parking_zone.gd) `_build_islands`, `_island_hit`, `_physics_process` ; web bloc « planted islands », `pkIsl`, `pkIslStep`) : pelouse, deux blocs de haie taillée (MultiMesh) et environ 70 touffes d'herbe par îlot (trois brins croisés, MultiMesh). Une voiture sur l'îlot couche les touffes sous elle et écrase les blocs de haie (feuilles qui volent, vitesse × 0,88) pour le reste du match. Foncer dans l'arbre de l'îlot (plus de 1,5 m/s) le fait plier dans le sens du choc (ressort amorti, pli maximal 1,1 rad), il revient en oscillant mais garde un pli (jusqu'à 0,45 rad) ; la voiture garde 80 % de sa vitesse. Le web expose `__derby.PZ` pour les bancs.
- **Bancs** : vues `traverse` (coupe l'îlot de (15,3 ; 18,5) en largeur à 14 m/s) et `arbre` (fonce sur son arbre). Le web compte désormais ces essais en temps de simulation (le rendu logiciel n'avance pas en temps réel).
- **Aperçu** du Parking régénéré.
- **Tests réellement faits** (llvmpipe et SwiftShader, 960 × 540, Low, huit voitures, graine fixe). `node --check` : SYNTAX_OK ; import Godot sans erreur. Traversée : Godot x 5 → 24,7 sans perte de PV sur l'îlot (la perte suivante vient de la carcasse de (28,55 ; 15,7) heurtée après), 13 touffes couchées, haie écrasée ; web x 5 → 22,7, PV inchangés. Arbre : Godot pli gardé 0,09 rad ; web pli 0,39 rad dont 0,26 gardé, 57 touffes couchées, 6 blocs de haie écrasés (concurrents compris). Partie d'essai : Godot aucune voiture bloquée, aucune sortie, hauteur maximale 0,15 m ; web hauteur maximale 0,1 m. Nuit (îlot) rendue dans les deux versions. Temps par image en poursuite au départ, deux mesures : Godot 151,8 et 157,7 ms (avant : 144,6 et 135,8) ; web 231,1 et 243,9 ms (avant : 231,7 et 206,7), dans le bruit de mesure du poste.
- **Limites.** Rien mesuré sur GPU, iPhone ni Mac Intel ; High, Standard et xHigh non rendus. Les touffes et haies écrasées ne repoussent pas avant le match suivant (Godot : îlots remis à neuf seulement au rechargement de l'arène). L'arbre plié ne gêne pas la voiture (pas de collision du tronc).
- **Fusion de `main` (`d221086`, City « Le dernier rayon »)** avant fusion de la PR #141 : conflits dans `tools/gen_arenas.py` (docstring : îlots relevés du Parking + nouvelle description de City), `docs/index.html` (`OBST` : `A5||A7` de main gardé, Parking = poteaux et carcasses) et ce journal (entrées des deux branches gardées). `parking.tres` régénéré à l'identique ; `node --check` SYNTAX_OK ; import Godot sans erreur ; bancs Parking rejoués (traversée Godot x 24,7 et web x 21,6 sans perte de PV sur l'îlot, arbre web pli 0,39 rad, parties sans voiture bloquée ni sortie) ; City Godot vue poursuite rendue sans erreur de script.

## 21 décembre 2026 — Dragon (gt) · 31ᵉ véhicule, coupé 2+2 4x4 biturbo (restylage 2017+)

Claude Code · `claude/dragon-gt-1797854774` · base [fa0d441](https://github.com/aqmtsoudage/Destruction-Fury/commit/fa0d441) · Web et Godot · pas de fusion sans accord

- **Avant.** 30 véhicules ; `gt` absent de `main`. Un premier jet existait hors `main` (branche `claude/festive-pasteur-bybu04`, commits `2a069b4` et `6cc3903`, sans PR) : repris comme brouillon, ni fusionné ni rebasé. Fiche de jeu reprise telle quelle (Dragon, « Nissane Godziller », 1 750 kg, 700 N·m, awd, grip 1,14, blindage 1,12, boutique, ENGP, jante `rim_gt.jpg`) ; facteur × 1,38 et équilibre inchangés.
- **Sources (hors dépôt).** Plan coté dimensions.com (quatre vues SVG, 325 traits : profil 133, face 57, arrière 71, dessus 64). Version dessinée : carrosserie de série (bouclier standard, aileron couleur caisse sur deux jambes, pas d'ailes élargies ni d'aileron carbone) : type Premium, conservée partout. Cotes officielles (dossier de presse constructeur USA 2017 et fiche Japon) : 4 710 × 1 895 × 1 370, empattement 2 780. Le plan donnait 4 714,6 × 1 899 × 1 376,9 : recalé sur les cotes officielles. Voies gardées du plan (1,569 / 1,528, officiel 1,590-1,600) : les pneus dessinés fixent le contour de face et d'arrière. Photos Wikimedia Commons CC BY-SA 4.0 : Premium 2018 trois-quarts avant droit et arrière droit (Elise240SX : calandre en V, optiques, évents, hanches, feux ronds, sorties), Track Edition de face (Tokumeigakarinoaoshima : symétrie de la face, bouche, lèvre). Commons n'a pas répondu à cette session : aucune photo de dos bien axée obtenue, non contourné.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)** — fiche `gt` (SPEC, `GAME`, `RK` 0,774 relevé sur le plan, `EXH`), `PLCC['gt']` (68 traits du plan), `gt_x` (pièces), jante `rim` à dix branches fourchues. Coque : ligne de faîte du capot calée sur le profil (`topx`), bombé du capot `hcam` (ailes qui retombent, relevé sur le bord haut des optiques face / dessus), ceinture `beltx`, largeur du nez `widx` sur le contour de dessus, `tuck` 0. `rsub` du 2ᵉ commit du brouillon **non repris** : gain mesuré +0,002 (dessus) et +0,0006 (arrière) d'IoU pour +165 000 triangles xHigh. `ystrip` transmet ses options à `ypatch` (sans effet sur les autres véhicules) ; `gt_slab` accepte un dessus variable. Aucun logo, badge ni lettrage ; le cercle d'emblème arrière du plan (rear62) n'est pas modélisé.
- **Données.** `gt` ajouté à `CATS`, `VNAME`, `SIL`, `ENGP`, `TYPES` ([docs/index.html](docs/index.html)), `REAL` ([scripts/data/vehicle_types.gd](scripts/data/vehicle_types.gd)), [scripts/data/shop.gd](scripts/data/shop.gd), [scripts/ui/main_menu.gd](scripts/ui/main_menu.gd), [scripts/ui/silhouettes.gd](scripts/ui/silhouettes.gd), [scripts/core/sound.gd](scripts/core/sound.gd), `docs/tex/rim_gt.jpg`, `DEFAULT_IDS` ([tools/dfv_package.py](tools/dfv_package.py)) ; compte 31 dans AGENTS.md, README.md, tools/blender/README.md, pack_veh.py et les tests web (`test_web_vehicle_packages.js`, `test_web_browser.py`, `test_web_package_speed.py`). Paquets `docs/veh/{std,xq}/gt.dfv.gz`, index, `assets/vehicles/gt.glb`, `assets/vehicles/xq/gt.glb`, `vehicles_meta.gd` (+450 lignes, bloc gt seul) : tous générés (`EXPORT=1 CHECKW=1`, `pack_veh.py`, `dfv_to_glb.py`), aucun retouché à la main.
- **Mesures (plan recalé, ORTHO 400 px/m).** IoU Standard : profil 0,9871 · face 0,9856 · arrière **0,9840** · dessus 0,9897 (premier jet 0,9854 / 0,9829 / 0,9815 / 0,9915). xHigh : 0,9857 · **0,9847** · **0,9829** · 0,9892. Plan brut non recalé : Standard 0,9843 / 0,9803 / 0,9790 / 0,9876, xHigh 0,9814 / 0,9786 / 0,9770 / 0,9870. Face avec pneus arrière ajoutés au plan (oubliés par le dessin), donnée à part : 0,9904 (xHigh 0,9895).
- **Seuils manqués (objectif 0,985), non masqués.** Arrière 0,9840 / 0,9829 : le plan place le bas de caisse à z 0,161 de face et 0,171 d'arrière ; le soubassement avant reste visible de dos (≈ 145 cm², ≈ 0,0067 d'IoU) ; IoU du plan de face contre le plan d'arrière : 0,9849, plafond conjoint. Face xHigh 0,9847 : même contradiction, plus la subdivision qui rentre les angles. Dessus 0,9897, sous le premier jet (0,9915) : `rsub` abandonné et plan de dessus plus large aux hanches (0,9487) que les plans de face et d'arrière (0,9475).
- **Courbes intérieures (800 px/m).** 65 courbes reprises mesurées (premier jet 45) : médiane des médianes 0,00 mm, 61 sous 2 mm, 65 sur 65 sous 4 mm, Standard et xHigh. Par pièce (médiane / moyenne / part sous 10 mm), Standard : vitrage 1,25 / 1,72 / 99,2 % ; joints 0,00 / 2,15 / 95,1 % ; poignée 1,25 / 0,98 / 100 % ; calandre et optiques 0,00 / 0,61 / 100 % ; arrière 1,25 / 0,87 / 100 % ; rétroviseurs 1,25 / 2,74 / 91,3 % ; aileron 0,00 / 1,46 / 95,4 % ; évent de capot 1,25 / 0,89 / 100 % ; aile avant 0,00 / 0,65 / 100 %. xHigh identique sauf **joints 0,00 / 3,45 / 92,6 % (moyenne > 3 mm)** : auvent en partie caché sous le cadre du pare-brise, joint de porte et joint de malle déplacés par la subdivision.
- **Contrôles croisés** (19 pièces mesurées dans une vue qui n'a pas servi à les poser) : médiane des médianes 6,4 mm (xHigh 6,8), 12 sur 19 sous 10 mm. Écarts gardés : rétroviseur de profil 16 mm, lunette vue de dos 13 à 19 mm, joint capot / aile de profil 9 mm (moyenne 18), clignotant et entrée d'air d'aile de profil 10 à 14 mm, lèvre de face 11 mm ; le plan décale la vue de dessus de 15 à 31 mm vers l'avant par rapport au profil (rétroviseur +15, joint de porte +17, feux +23 à +31, aileron +31) : la vue de dessus fait foi pour les pièces posées de dessus, le profil pour les autres.
- **Traits du plan non repris : 257 sur 325** (profil 115, face 40, arrière 51, dessus 51). Rayons de jantes du profil (66 traits : la jante vient de la texture `rim_gt.jpg` et de son relief), contours extérieurs et pneus (portés par la coque et les roues, comptés dans l'IoU), doublons gauche / droite, plis de tôle des flancs, du capot et de la malle (le générateur n'a pas d'arête vive de flanc ; des cordons posés ont été essayés puis retirés : ils se lisaient comme des rayures), lignes de toit et de montants, traits noirs sur fond noir du diffuseur, cercle d'emblème. Étriers : absents du plan, non modélisés.
- **Autres contrôles.** `WHEELCLASH gt 0` en Standard et xHigh. Triangles : Standard 45 463 (31 618 sommets, 35 groupes), xHigh 155 021 ; premier jet 73 428 / 168 024 ; Galet 39 685 / 134 323. Empreintes avant / après de `docs/veh` et `assets/vehicles` : seuls les fichiers gt, les deux `index.json` et `vehicles_meta.gd` changent. Groupes : 2 feux avant, 4 feux arrière, pièces bumpF, bumpR, exh, grille, mirL, mirR, spoiler. `python3 tools/test_dfv_packages.py` : 31 modèles validés en std et xq. `node tools/test_web_vehicle_packages.js` : 4 scénarios OK. Chromium headless sur `docs/` : 31 paquets, `new Car('gt')` construit 52 maillages, aucune erreur de page ni requête en échec. Zébrures (`ONLY=body ZEBRA=1`) : bandes continues en profil et de dessus sur capot, toit et malle ; cassures aux lèvres d'arches, au pied du montant A et au coin du bouclier avant.
- **Corrigé en cours de route.** Deux virgules manquantes dans `TYPES` et `SIL` du brouillon (erreur de syntaxe du script web) ; encoche haute du pare-brise qui laissait voir la peinture (bandeau noir ajouté) ; vitres posées relevées de 2 mm pour ne plus être percées par la caisse en Standard.
- **Limites.** Godot non lancé (pas de binaire dans cette session) : chargement Godot non vérifié, pas de capture en jeu. Rendus studio Blender seulement. Petit éclat au coin du feu arrière extérieur et reflet pâle dans l'optique avant ; joints de capot épais vus de près. Silhouette `SIL` reprise du premier jet. Aucun appareil réel testé.
- **Fusion de `main` (`4344c28` : Classics g1 et p9, Parking « Fermeture de zone », City « Le dernier rayon »).** Conflits gardés des deux côtés : `RK`, `ENGP` (web et Godot), `TYPES`, `VNAME`, `CATS` (web, `shop.gd`, `main_menu.gd`), `DEFAULT_IDS`, `index.json` Standard et xHigh (liste de `main` puis `gt`), versions génériques de `main` pour `pack_veh.py`, `tools/blender/README.md` et les tests (comptes tirés de la liste des identifiants). `vehicles_meta.gd` repris de `main`, puis entrée `gt` régénérée par `IDS=gt python3 tools/dfv_to_glb.py docs/veh/std assets/vehicles docs/tex` (`gt.glb` identique à l'octet, entrée `gt` identique à la précédente, 32 autres entrées identiques à `main`). Nombre de véhicules porté à 33 dans `AGENTS.md` et `README.md` (30 + g1 + p9 + gt ; `main` affichait 31 pour 32 identifiants). Tests après fusion : `node --check` du script web : OK ; `python3 tools/test_dfv_packages.py` : 33 paquets Standard et 33 xHigh validés ; `node tools/test_web_vehicle_packages.js` : 4 cas OK (33 requêtes, 34 avec repli Standard).

## 21 décembre 2026 — Dragon (gt) · Arêtes vives de caisse, défauts visibles, photo de dos, silhouette

Claude Code · `claude/dragon-gt-1797854774` · base [4b64e7c](https://github.com/aqmtsoudage/Destruction-Fury/commit/4b64e7c) · Web et Godot · suite de l'entrée « Dragon (gt) · 31ᵉ véhicule » ci-dessus · PR #138, pas de fusion sans accord

- **Avant.** Caisse sans arête vive : plis de tôle du plan non repris (cordons essayés puis retirés, ils se lisaient comme des rayures). Éclat au coin du feu arrière extérieur (remplissage en grille `cfillg` qui enjambait l'angle de la caisse), reflet pâle dans l'optique (le verre reprenait les facettes de la caisse), joints de 4,2 mm épais vus de près. Aucune photo de dos axée (Commons sans réponse). `SIL.gt` reprise du premier jet. Diffuseur statique : il restait en place quand le bouclier arrière part.
- **Sources ajoutées (hors dépôt).** Dossier de presse du constructeur (États-Unis, 2017) : une photo de face et une de dos dans l'axe (928 × 619 ; la haute définition est réservée aux journalistes inscrits, non contourné), caméras reconstituées sur le modèle (planches photo / rendu / contours). Repris des photos : feu à diodes blanc dans l'entrée d'air avant, cadre en U noir du diffuseur avec filet argent en haut, cuvette de plaque couleur caisse, aucun joint le long du haut de la face arrière. Écarts photo gardés, le plan faisant foi pour les cotes : voie arrière ≈ 1,60 sur la photo (plan 1,528, pneus dessinés) ; feux intérieurs ≈ 0,156-0,162 (plan 0,146) ; sorties d'échappement Ø ≈ 0,121, y 0,558 / 0,689, z ≈ 0,35 (plan Ø 0,144, y 0,565 / 0,720, z 0,328 / 0,349) ; centres de feux en disques blancs (photo : anneau clair, cœur rouge).
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)** :
  - `body_creases(S, o, CR)` (nouvelle, générique, clé `creases` de la fiche) : découpe la caisse le long d'un trait du plan projeté dans sa vue (lancers de rayons), marque ses arêtes vives (normales séparées à l'export, pli `crease_edge` 1 pour la subdivision xHigh), lignes d'appui parallèles facultatives (`sup`), puis déplacement dans l'axe de la vue (`d`, `D`, `kp`). Une arête peut être coupée plusieurs fois (deux branches d'un V) ; un bout de trait dans une face la fend (`face_split`) ; une corde vive qui s'écarte du trait de plus de 1 mm est redécoupée tous les centimètres, sommets ramenés sur la caisse ; sommets déjà posés sur une ligne vive protégés des lignes d'appui. Sans clé `creases` : aucun effet (autres véhicules inchangés à l'octet).
  - `build` : appel de `body_creases` avant la subdivision. `odata(…, sharp=False)` et `export` : la caisse d'un véhicule à plis sépare aussi ses normales sur les arêtes marquées vives.
  - Fiche `gt` : `creases=gt_creases` ; `partmap` rattache cadre en U, lames, filet et diffuseur au bouclier arrière (`bumpR`) : ils partent avec lui.
  - `gt_creases` (nouvelle) : dix plis relevés sur le plan : ligne d'épaule (#8 de profil), arête de hanche (#13 du dessus), haut de hanche (#1), bas de porte saillant (#7) et creux (#55), arête d'aile (#55), arête du capot (#9 du dessus), bossages en V (#8 du dessus), pli du bouclier arrière (#3 de dos), cuvette de plaque (#18 de dos, bord rentré de 1 cm). Lignes d'appui gardées sur l'épaule, le bas de porte, le pli du bouclier et la cuvette (plis plus nets aux zébrures) ; retirées sur les cinq autres : aucun écart visible aux zébrures xHigh, IoU identique à 0,0001 près, 14 800 triangles xHigh de moins.
  - `gt_relax` (nouvelle) : lissage de Taubin du verre d'optique (reflet propre). `gt_dmo` (nouvelle) : hauteur du verre lissé, sur laquelle sont posés le feu de jour et les séparations internes. `gt_cfillb` (nouvelle) : glaces de feux arrière plaquées sur les faces de la caisse, le feu extérieur suit l'angle sans éclat.
  - `gt_x` : joints de 3 mm de large posés à 3 mm de la tôle (à 2 mm, cachés aux incidences rasantes), joint aile / bouclier à 4 mm (à fleur de l'entrée d'air d'aile), bord avant du capot à 2,5 mm, pas de 1,2 cm en xHigh (3 cm en Standard), matière presque noire ; joint du haut de la face arrière (`rear6`) retiré ; feu à diodes blanc dans l'entrée d'air ; cadre en U (`dfill`, maille 2 cm), lames (`dlam`, maille 2 cm), filet argent (`dbar`) ; cuvette de plaque `plateb` remplacée par le pli #18.
  - `PLCC['gt']` : 76 traits repris (68 avant) : + side1, side7, side8, side55, top8, top9, top13, rear3, rear16 ; − rear6.
- **[docs/index.html](docs/index.html) et [scripts/ui/silhouettes.gd](scripts/ui/silhouettes.gd)** : `SIL.gt` régénérée sur le modèle final (contour de caisse de 96 points et vitrage), même tracé web et Godot.
- **Paquets.** `docs/veh/{std,xq}/gt.dfv.gz`, `assets/vehicles/gt.glb`, `assets/vehicles/xq/gt.glb` et entrée `gt` de `vehicles_meta.gd` (matières) : générés (`EXPORT=1 CHECKW=1` puis `XQ=1`, `pack_veh.py`, `dfv_to_glb.py`, xHigh via un dossier temporaire puis copie du seul `gt.glb`), aucun retouché à la main ; `index.json` inchangés.
- **Mesures (plan recalé, ORTHO 400 px/m).** IoU Standard : profil 0,9875 · face 0,9856 · arrière **0,9839** · dessus 0,9905 (avant 0,9871 / 0,9856 / 0,9840 / 0,9897). xHigh : 0,9861 · **0,9847** · **0,9829** · 0,9900 (avant 0,9857 / 0,9847 / 0,9829 / 0,9892). Plan brut non recalé : Standard 0,9846 / 0,9804 / 0,9791 / 0,9890, xHigh 0,9816 / 0,9787 / 0,9771 / 0,9884. Face avec pneus arrière ajoutés au plan : 0,9904 (xHigh 0,9895).
- **Seuils manqués, non masqués.** IoU arrière 0,9839 / 0,9829 et face xHigh 0,9847 : causes inchangées (bas de caisse à z 0,161 de face et 0,171 d'arrière sur le plan, plafond conjoint 0,9849 ; subdivision qui rentre les angles). Plan brut sous 0,985 partout sauf le dessus (0,9890 Standard, 0,9884 xHigh) : le modèle suit les cotes officielles, pas les cotes du plan (4 714,6 × 1 899 × 1 376,9). Joints xHigh : moyenne **3,11 mm** (> 3 mm) : auvent (#23 du dessus) 10,53 mm de moyenne sur 543 points, ses bouts passent sous le cadre du pare-brise et se confondent avec la planche vue à travers le vitrage (1,70 mm de la moyenne du groupe) ; joint avant de porte (#46) 7,04 mm, son haut est caché sous le cadre de vitre en xHigh (0,30 mm en Standard ; 0,72 mm de la moyenne). Sans ces deux traits, 0,93 mm. Triangles xHigh au-dessus du premier jet (voir plus bas).
- **Courbes intérieures (800 px/m).** 76 traits repris : 64 mesurés en courbes, 9 par les plis, 3 de construction. Courbes : médiane des médianes 0,00 mm, 61 sous 2 mm, 64 sur 64 sous 4 mm, Standard et xHigh. Par pièce (médiane / moyenne / part sous 10 mm), Standard : vitrage 1,25 / 1,72 / 99,2 % ; joints 0,00 / 1,98 / 95,8 % ; poignée 1,25 / 1,05 / 100 % ; calandre et optiques 0,00 / 0,60 / 100 % ; arrière 1,25 / 0,98 / 100 % ; rétroviseurs 1,25 / 2,74 / 91,3 % ; aileron 0,00 / 1,46 / 95,4 % ; évent de capot 1,25 / 0,89 / 100 % ; aile avant 0,00 / 0,62 / 100 %. xHigh : vitrage 1,25 / 1,53 / 99,2 % ; **joints 0,00 / 3,11 / 93,9 %** ; poignée 1,25 / 0,95 / 100 % ; arrière 1,25 / 0,95 / 100 % ; aile avant 0,00 / 0,49 / 100 % ; le reste identique. Contrôles croisés (19) : médiane 6,25 mm, 13 sur 19 sous 10 mm (xHigh 5,75, 12 sur 19).
- **Plis (distance du trait du plan à l'arête vive la plus proche, dans sa vue).** Standard : médiane 0,00, moyenne 0,11 mm, 100 % sous 10 mm (5 379 points, 10 plis ; maximum ≤ 1,7 mm par pli, sauf l'arête d'aile : un point à 14,9 mm au raccord avec l'ouïe, x 0,957). xHigh : médiane 0,01, moyenne 0,23 mm, 99,9 % sous 10 mm (moyennes par pli 0,10 à 0,44 mm).
- **Traits du plan non repris : 249 sur 325** (profil 111, face 40, arrière 50, dessus 48) : rayons de jantes du profil (66 traits, jante en texture `rim_gt.jpg`), contours extérieurs et pneus (portés par la coque et les roues, comptés dans l'IoU), doublons gauche / droite, autres lignes de tôle, de toit et de montants, traits noirs sur fond noir du diffuseur, cercle d'emblème.
- **Zébrures (`ONLY=body ZEBRA=1`, xHigh, quatre vues).** Bandes continues sur capot, toit, ailes et malle ; plis nets à l'épaule, au bas de porte, à la hanche, au bouclier arrière et autour de la cuvette. Restent : turbulence au pied du montant C (antérieure, réduite par le retrait des lignes d'appui), coude du pli de bas de porte vers l'avant (raccord #7 / #55).
- **Triangles.** Standard 49 931 (35 664 sommets, 37 groupes), xHigh 196 391 (avant 45 463 / 155 021 ; premier jet 73 428 / 168 024 ; Galet 39 685 / 134 323). **xHigh dépasse le premier jet de 28 367 (+16,9 %)** : caisse +39 312 triangles xHigh, dus aux plis (découpes et lignes d'appui subdivisées deux fois) ; gain visible : arêtes vives sur les rendus et les zébrures. Lignes d'appui sans gain visible retirées (−14 800) ; cadre en U et lames en maille de 2 cm (6 168 → 2 326 triangles, Standard et xHigh).
- **Autres contrôles.** `WHEELCLASH gt 0` en Standard et xHigh. Empreintes avant / après de `docs/veh` et `assets/vehicles` : seuls les deux `gt.dfv.gz`, les deux `gt.glb` et `vehicles_meta.gd` changent ; dans `vehicles_meta.gd`, seule l'entrée `gt` change (matières), les 32 autres sont identiques. Groupes : 2 feux avant, 4 feux arrière ; pièces bumpF, bumpR, exh, grille, mirL, mirR, spoiler ; plus aucun groupe caché. `python3 tools/test_dfv_packages.py` : 33 paquets Standard et 33 xHigh validés. `node tools/test_web_vehicle_packages.js` : 4 cas OK. `node --check` des deux scripts de `docs/index.html` : OK. Chromium headless sur `docs/` : 33 véhicules, `new Car('gt')` construit 53 maillages (54 630 triangles), aucune erreur de page, de console ni requête en échec. `gt.glb` Standard et xHigh : en-tête glTF 2 valide, 37 maillages, 49 931 / 196 391 triangles.
- **Corrigé en cours de route.** Lames du diffuseur d'abord nommées `dinn` : le préfixe `din` les classait en intérieur caché (groupe `hid`, montré seulement quand un ouvrant bouge) ; renommées `dlam`, rattachées au bouclier arrière.
- **Limites.** Godot non lancé (pas de binaire dans cette session) : chargement Godot non vérifié, `.glb` contrôlés en structure seulement. Rendus studio Blender, pas de capture en jeu. Photos de presse en basse définition. Étriers non modélisés (hors demande). Aucun appareil réel testé.

## 21 décembre 2026 — Zone de contact qui suit la tôle enfoncée

Claude Code · `claude/charming-rubin-53hq4w` · base [eeacba6](https://github.com/aqmtsoudage/Destruction-Fury/commit/eeacba6) · Web et Godot · pas de PR ni de fusion sans accord

- **Avant.** Signalé par le propriétaire : une voiture au nez enfoncé touchait « dans le vide ». Seul le dessin de la tôle reculait ; la boîte de contact gardait la longueur de la voiture neuve. Mesure web Low, 33 véhicules, 5 séries de chocs chacun : vide médian de 0,62 m devant la partie encore en avant (tôle ou roues), 0,92 m au plus. Entre deux voitures écrasées face à face : jusqu'à 1,40 m (web) et 1,33 m (Godot).
- **Règle.** Demi-longueurs de contact avant et arrière (`hf`, `hr`) = longueur neuve moins le tassement déjà calculé (`cru` / `_crush`), sans passer en deçà des roues. **Par paliers de 15 cm** (demande du propriétaire, pour ne pas coûter) : boîte refaite seulement au passage d'un palier, au plus 5 fois par extrémité et par match. Les bosses et la largeur ne sont pas suivies.
- **Équilibre inchangé.** Un point touché sur la voiture abîmée est ramené à sa place sur la voiture neuve (`uz` / `z_new`) avant le calcul de la zone, des roues, des bosses, des pièces et des phares. Masse, inertie, centre de gravité, `rad` et seuils non touchés.
- **[docs/index.html](docs/index.html)** : `fit`, `uz`, `cz` (nouvelles), appel depuis `crushStep` ; `zoneAt`, `hurt`, `bodyHit` ; `proj`, `corners`, `collide`, `walls`, `pillars`, `propHit` ; points de coque `bp` ; tir à la mitrailleuse et missiles (Nawak) ; maïs, grange, abris de chariots, îlots du parking ; `netTick` (point de choc des voitures distantes).
- **[scripts/vehicle/car.gd](scripts/vehicle/car.gd)** : `CRUSH_STEP`, `fit_crush`, `z_new`, `z_now`, `to_new` (nouvelles) ; `_add_box` garde les boîtes et leurs cotes ; `zone_at`, `hurt`, `body_hit`. **[car_damage.gd](scripts/vehicle/car_damage.gd)** `_crush_step` appelle `fit_crush`. **[mode_kit.gd](scripts/vehicle/mode_kit.gd)** `build_fury` : la boîte du bélier recule avec le nez. Mêmes corrections dans `barn.gd`, `cart_shelter.gd`, `corn.gd`, `parking_zone.gd`, `nawak.gd`.
- **Tests.** Nouveau [tools/regression/crush_box.gd](tools/regression/crush_box.gd) (chocs répétés contre une voiture et contre le mur). `damage_test.gd` et `web_test.js` frappent la même tôle à chaque choc, nez déjà enfoncé compris.
  - Web Low, 33 véhicules : écart entre la boîte et la partie la plus avancée, médiane 0,62 → 0,02 m, maximum 0,92 → 0,26 m. Quatre véhicules (`ht`, `cy`, `jp`, `mx`) contre une voiture puis contre le mur : contact entre −0,11 et +0,06 m à partir du quatrième choc ; dégâts par choc identiques de face, au plus 2 points d'écart contre le mur et de flanc.
  - Web, 110 matchs IA simulés de 60 s par version, Classique, Stade, Low : dégâts par voiture 133,1 ± 1,2 → 135,0 ± 1,4 ; voitures en vie 1,63 ± 0,10 → 1,38 ± 0,09 ; première élimination 14,3 → 13,8 s ; roues perdues 0,49 → 0,52 ; aucune position anormale.
  - Godot sans affichage, Low, `crush_box.gd` sur `ht` et `cy` : ÉCHEC avant (vide jusqu'à 1,33 m), OK après (−0,34 à +0,06 m) ; dégâts par choc égaux ou un peu plus faibles (au plus −4,6 sur 17,7 contre le mur).
  - Godot, 12 s de match au Champ de maïs (Classique) et au Parking (Nawak) : 6 voitures sur 8 raccourcies dans chacun, 0 `SCRIPT ERROR`, aucune position anormale. `--import` : 0 `SCRIPT ERROR`.
  - Bancs de dégâts : web `ht`, `jp`, Low 12/12 et Standard 12/12 ; Godot `ht` Low 6/6.
- **Limites.** Écart restant : la toupie (`mx`) dépasse sa boîte de 0,43 m à l'arrière (goulotte non tassée). Creux locaux et flancs enfoncés non suivis. Non vérifiés : xHigh, Fury en match dans Godot, multijoueur, iPhone et cartes graphiques réelles.
- **Prochaine action.** Essai du propriétaire, puis PR vers `main` s'il le demande.

## 21 décembre 2026 — Petits chocs de flanc : marque limitée à une section sur quatre

Claude Code · `claude/charming-rubin-53hq4w` · base `0fe070c` (suite de « Zone de contact qui suit la tôle enfoncée ») · web et Godot

- **Avant.** Signalé par le propriétaire : un petit choc rayait presque tout le flanc. Le rayon des bosses de flanc montait trop vite avec la force du choc, chaque choc voisin l'agrandissait encore, et le dessin de l'apprêt du jeu web couvrait la zone de taches rondes, comme un camouflage.
- **Règle.** Flanc découpé en 4 sections. Selon la force d'affichage du choc : 1 section jusqu'à 8, 2 jusqu'à 16, 3 jusqu'à 26, puis tout le flanc. Une seule bosse par section : les chocs suivants la creusent, et elle s'étend à 2 sections si elle dépasse 50 cm.
- **[docs/index.html](docs/index.html)** : `fN`, `fR` (nouvelles) ; `dent` fusionne par section et renvoie vrai si une bosse est ajoutée ; `dentHit` borne le rayon et n'ajoute de petites marques que pour une bosse nouvelle ou un choc plus fort. `CH_GLSL` : peinture moins usée sur les petites bosses de flanc. `LIV_GLSL` : apprêt en écailles étirées en long, dont la surface suit les dégâts (toute la carrosserie).
- **[scripts/vehicle/car_damage.gd](scripts/vehicle/car_damage.gd)** : `_flank_n`, `_flank_r`, `_flank_sec` (nouvelles), `dent`, `_dent_hit`, mêmes règles. **[shaders/car_dent.gdshaderinc](shaders/car_dent.gdshaderinc)** `dent_disp` : même réduction d'usure. Le motif de rayures de Godot, déjà progressif, n'est pas modifié.
- **Équilibre inchangé.** Points de dégâts identiques à chaque choc mesuré ; seul l'aspect change.
- **Tests.** Nouveau choc `petit` dans `web_test.js` et `damage_test.gd`.
  - Web Low, chocs réels sur `ht`, `cy`, `dp`, surface du flanc marquée : à 22 km/h 25 → 13 %, 15 → 10 %, 4 → 3 % ; à 40 km/h 70 → 28 %, 52 → 21 %, 15 → 11 %. Aucune erreur de page.
  - 14 petits chocs le long du flanc : 20 à 24 bosses → 7 ; plus forts : 20 à 24 → 13 à 15.
  - Captures avant/après : web `ht` et `jp` Standard (`petit`, `cote`), web `ht` Low (6 chocs habituels), Godot `ht` Low (`petit`, `cote`). Avant, arrière et toit gardent leurs déformations.
  - Godot : `--import` 0 `SCRIPT ERROR` ; `crush_box.gd` (`ht`, `cy`) OK ; `roof_crush.gd` sans erreur.
- **Limites.** 8 chocs au même endroit marquent un peu plus long qu'avant (`cy` 32 → 42 % de la longueur, `dp` 15 → 35 %) et 14 chocs étalés creusent davantage (`ht` 0,21 → 0,44 m), car les bosses s'additionnent au lieu de se multiplier. FPS non mesurés. Non vérifiés : xHigh, multijoueur, iPhone et cartes graphiques réelles.
- **Prochaine action.** Essai du propriétaire, puis PR vers `main` s'il le demande.

## 21 décembre 2026 — Savane (rv) · Faces avant et arrière, profils : recalage sur plan coté et photos

Claude Code · `claude/loving-meitner-9hygpv` · base `bf1c67d` · web et Godot (données du véhicule), générateur Blender

- **Avant.** Signalé par le propriétaire : sorties d'échappement et feux arrière difformes, face avant et profils à recaler. La caisse par sections (`Hull`) s'écartait du plan : IoU des silhouettes 0,923 (profil), 0,927 (face), 0,897 (arrière), 0,939 (dessus).
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**
  - Bloc `RV-BEGIN` / `RV-END` : remplace l'ancien `rv_x`. `PLCC['rv']` (24 courbes du plan), `rv_body` (caisse nappée sur le plan), `rv_creases` (plis de tôle), `RvKit` (pièces posées et découpes selon l'axe de la vue), pièces avant, flancs et arrière.
  - `build` : clé `bodyf` (caisse propre à un véhicule) et `wva` (voie et largeur de pneu des rendus). `body_creases` : vue `front` ajoutée. `Hull` : `tailz` retiré, avec `rv_tailz` et `hood_rv` (seul `rv` s'en servait).
  - `SPEC('rv')` : profils `topx`, `beltx`, `botx`, `widx` relus sur la nouvelle caisse. `EXH['rv']` : fumée ramenée aux sorties (−2,46 ; 0,757 ; 0,403).
- **Repris.** Arrière : quatre sorties cylindriques dans leur logement, feux effilés avec barre et retour en Y, bouclier, diffuseur, nid d'abeille, ouïes, creux de plaque, lunette. Avant : optiques, feux de jour, clignotants, entrées d'air à trois lames, cadre en Y, calandre, montants, lame. Flancs : arches, plis, vitrages, cadre de custode, joints de portes jusqu'au bas de caisse, poignées, ouïes d'aile.
- **Données.** `docs/veh/{std,xq}/rv.dfv.gz`, `assets/vehicles/rv.glb`, `assets/vehicles/xq/rv.glb`, entrée `rv` de `vehicles_meta.gd`, silhouette de carte régénérée sur le modèle ([docs/index.html](docs/index.html) `SIL.rv` et [scripts/ui/silhouettes.gd](scripts/ui/silhouettes.gd)). Masse, moteur, transmission, points de vie et cotes de jeu inchangés.
- **Mesures.**
  - IoU : profil 0,987, face 0,986, dessus 0,994, arrière 0,955. L'arrière atteint 0,988 sans la bande sous la caisse, où la lame avant, plus basse, dépasse dans la projection ; le dessin arrière du plan ne la montre pas.
  - Profil, 42 traits principaux (36 m) : 2,2 mm en moyenne, 96 % sous 10 mm. Plis de tôle : 0,8 mm en moyenne, 2 mm au plus. Exclus : dessin des jantes, plis (mesurés à part), rétroviseurs, traits de boucliers et de bas de caisse calés sur les photos. Tous traits confondus, profil : médiane 4,5 mm, 66 % sous 10 mm.
  - Contours sur photo (1 pixel = 2,5 à 2,7 mm) : arrière 4,8 mm de médiane, 85 % sous 10 mm (échappements 3,3, feux 3,1) ; avant 5,6 mm, 72 % sous 10 mm.
- **Triangles.** Standard 46 545 → 53 611 (+15 %, sommets 37 167 → 52 463), xHigh 295 930 → 213 628 (−28 %). 60 maillages. La hausse Standard vient des cavités réelles, des échappements et des lames.
- **Tests.** `WHEELCLASH rv 0` en Standard et xHigh. `test_dfv_packages.py` : 33 + 33 paquets validés. `test_web_vehicle_packages.js` : 4 cas OK. Chromium headless Standard : 33 modèles chargés, `new Car('rv')` construit et trois chocs appliqués, aucune erreur de page. Export de `gt`, `cy` et `tg` avant et après : identique, sauf le casque du pilote, déjà variable d'un export à l'autre. Aucune capture en jeu, à la demande du propriétaire.
- **Écarts restants.** Dessin arrière du plan 3 cm trop bas par rapport à son propre profil et aux photos : hauteurs prises sur ces deux sources. Rétroviseurs à 2 cm près entre profil et face du plan. Montants décalés de 25 mm entre profil et dessus du plan : profil retenu. Reflets un peu hachés sous les phares avant en Standard. Jantes au dessin du jeu.
- **Limites.** Godot non lancé : `.glb` contrôlés en structure seulement. FPS non mesurés. `rv` n'a pas de groupe `light` (feux ni cassables ni animés), comme avant et comme `mv`, `rc`, `rr` et `sp`.

## 21 décembre 2026 — Consignes de modélisation : cas Lamborghini Urus « Savane »

Claude Code · `claude/loving-meitner-9hygpv` · base `14d5711` (suite de « Savane (rv) · Faces avant et arrière, profils ») · documentation uniquement

- **Avant.** Le cas Urus des références décrivait la première version (622861e, f6041a6), dont une partie des réglages n'existe plus.
- **[references-vehicules.md](tools/blender/prompts/references-vehicules.md)** : cas remplacé par une section détaillée (ordre des étapes, pièges rencontrés avec cause et correction, mesures avant/après, points non validés).
- **[modelisation-vehicule.md](tools/blender/prompts/modelisation-vehicule.md)** : renvoi vers ce cas ; trois rappels ajoutés au module : échelle de chaque photo vérifiée sur une cote officielle, caisse refaite avant les pièces, gros plans contrôlés en Standard et en xHigh.
- **Tests.** Aucun code ni asset modifié par cette entrée. Noms de fonctions cités vérifiés dans `blend_cars.py`.
- **État Git.** Demande du propriétaire : PR vers `main` et fusion, avec la reprise de la Savane.

## 21 décembre 2026 — Duchesse (rr) · Caisse refaite en surface lisse, deux faces et profils recalés, emblèmes parodiques

Claude Code · `claude/nice-goldberg-55kdao` · base `0a13b35` (suite de la reprise de l'avant et du profil, PR #51) · web et Godot (données du véhicule), générateur Blender

- **Avant.** Signalé par le propriétaire : bas de caisse arrière et feux difformes, bosses sur la face avant, profils à contrôler. La caisse par sections (`Hull`) facettait les coins, et les pièces de `rr_x` repeignaient des faces de caisse mal alignées.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**
  - Bloc `RR-GEO-BEGIN` / `RR-BLOCK` : caisse calculée (`rrA` coque, `rrG` serre, `rr_hood`, `rr_roof`), contours `RR_FT` relevés sur les photos, maillage `rr_body` avec vraies poches pour les phares, la calandre et la prise d'air. Branché par la clé `bodyf` déjà créée pour `rv`.
  - `rr_x` réécrit, avec `rr_pat`, `rr_lin`, `rr_cover` (pièces posées au contour exact), `rr_bump` (bouclier arrière en volume) et `rr_logos`.
  - `build` : clé `nosubdiv` (caisse déjà affinée à la construction, `subdiv_body` sautée en xHigh).
  - `rim_rr` : jante 23 pouces, cinq paires de larges branches et cinq fines. `RK['rr']` 0,69 → 0,775. Anciennes courbes `rr_*` de `PLC` retirées (seul l'ancien `rr_x` s'en servait).
- **Repris.** Arrière : feux verticaux, bandeau, jonc, plaque, pli du hayon, seuil laqué, catadioptres, lame, becquet et joues. Sorties d'échappement cachées, comme sur le modèle réel. Avant : optiques et feux de jour, calandre à cinq rangées, cadre, prise d'air à deux barres, lame, plis de capot. Flancs : vitrages, joints, poignées, trappe, ouïe, arches, bas de caisse. Toit vitré, antennes, essuie-glaces, rétroviseurs.
- **Emblèmes (demande du propriétaire).** Lettrage « RANCE ROVER » (nom parodique déjà affiché en jeu) dessiné à la main, sans police, sur le capot et le bandeau ; écusson ovale vert à couronne, dessin original, sur la calandre et le hayon. Aucune marque réelle.
- **Données.** `docs/veh/{std,xq}/rr.dfv.gz`, `assets/vehicles/rr.glb`, `assets/vehicles/xq/rr.glb`, entrée `rr` de `vehicles_meta.gd`, silhouette de carte ([docs/index.html](docs/index.html) `SIL.rr`, [scripts/ui/silhouettes.gd](scripts/ui/silhouettes.gd)), diamètre visuel de jante `rk` 0,68 → 0,765 (`docs/index.html` `TYPES`, [scripts/data/vehicle_types.gd](scripts/data/vehicle_types.gd)). Phares et feux exportés dans huit groupes `light` ; la version précédente n'en avait aucun. Masse, moteur, transmission, points de vie et cotes de jeu inchangés.
- **Mesures.** Silhouette au-dessus des roues sur les trois vues officielles (1 pixel ≈ 5,7 mm, bords de photo flous compris) : profil IoU 0,984, écart moyen 12 mm ; face 0,977, 10 mm ; arrière 0,965, 18 mm. Bas de caisse et roues exclus (ombre portée).
- **Triangles.** Standard 37 474 → 39 004 (+4 %), xHigh 237 954 → 83 806 (−65 %). 69 groupes.
- **Tests.** `WHEELCLASH rr 0` en Standard et xHigh. `test_dfv_packages.py` : 33 + 33 paquets validés. `test_web_vehicle_packages.js` : 4 cas OK. Deux exports successifs comparés : seul le casque du pilote varie, comme déjà noté. Entrées des autres véhicules de `vehicles_meta.gd` identiques. Aucune capture en jeu, à la demande du propriétaire.
- **Écarts restants.** Rétroviseurs 1 à 2 cm trop larges de face et trop étroits de dos. Flancs 1 à 2 cm plus étroits que la photo arrière. Coins du bouclier arrière un peu anguleux. Montants et bandeau noirs plus clairs que sur la photo (ciel blanc du studio). Pli du hayon plus discret. Pneus au dessin du jeu.
- **Limites.** Godot non lancé. Comportement en jeu des nouveaux groupes `light` (casse, allumage) et des dégâts sur la nouvelle caisse non vérifié. FPS non mesurés.

## 21 décembre 2026 — Baroudeur (rd) · Faces avant et arrière refaites, caisse lissée, profil recalé, faux logos

Claude Code · `claude/cool-thompson-lqhhqv` · base `ca73f7e`, fusion de `main` (`0a13b35`) · web et Godot (données du véhicule), générateur Blender

- **Avant.** Signalé par le propriétaire : échappement et feux arrière difformes, face avant à reprendre, bosses sur la caisse, profils à contrôler. Cause des bosses : la coque générique `Hull` n'a que quatre niveaux de flanc et un toit trop large pour ce véhicule.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**
  - `HullRD` : caisse propre à `rd`, par sections relevées sur photos, choisie dans `build` pour ce seul identifiant ; `dfront` et `drear` donnent les surfaces exactes des deux faces.
  - `fpanel`, `yprism`, `fake_badge`, `fake_text` : panneaux, pièces en volume, emblème et lettrage. `rd_x` réécrit.
  - `SPEC0('rd')` : profils refaits, `seamsm` pour garder les portes du jeu sans rainure en double. `EXH['rd']` ramené aux sorties. `RDB` et `hood_rd` retirés (seul `rd` s'en servait).
- **Repris.** Avant : module central, calandre à barre, fente, grille à mailles, phares ronds coupés en haut, carrés de jour, bouclier alu, platines perforées, antibrouillards. Arrière : feux carrés, porte et lunette arrondies, pare-chocs galbé, silencieux transversal à double sortie, roue de secours.
- **Faux logos (demande du propriétaire).** Emblème inventé, deux sommets dans un hexagone : calandre, custodes, roue de secours. Lettrage BAROUDEUR : capot et porte arrière. Aucune marque réelle.
- **Données.** `docs/veh/{std,xq}/rd.dfv.gz`, `assets/vehicles/rd.glb`, `assets/vehicles/xq/rd.glb`, entrée `rd` de `vehicles_meta.gd`. `H` 1,067 → 0,989 et `ride` 0,26 → 0,339 dans `REAL` et `TYPES` (somme inchangée, bas de caisse relevé sur photo). Masse, moteur, transmission et points de vie inchangés.
- **Mesures.** Cotes à moins de 1 % des cotes constructeur. Triangles : Standard 32 076 → 47 675 (+49 %), xHigh 228 324 → 252 613 (+11 %).
- **Tests.** `WHEELCLASH rd 0` en Standard et xHigh. `test_dfv_packages.py` : 33 + 33 paquets validés. `test_web_vehicle_packages.js` : 4 cas OK. Chromium headless, Standard Classique et xHigh Fury : 33 modèles chargés, `new Car('rd')` construit, trois chocs appliqués, aucune erreur de page.
- **Fusion.** Conflits limités à `rd` ; `cars.json` et `cars_xq.json` abandonnés au profit des paquets individuels. Aucun autre véhicule modifié.
- **Écarts restants.** Rétroviseurs un peu larges et hauts de face, nez environ 1 cm en retrait, joint de porte arrière anguleux, lames au lieu d'une grille perforée sous la plaque, pas d'emblème au centre des quatre roues. Le jeu affiche « Défendeur 011 » (`VNAME` / `NAMES`) alors que le lettrage porte le surnom Baroudeur. Silhouette de carte non régénérée.
- **Limites.** Godot non lancé : `.glb` contrôlés par rendu Blender et en structure. Aucune capture en jeu, à la demande du propriétaire. FPS non mesurés malgré la hausse des triangles Standard.
- **Constaté hors périmètre.** `cockpit_fit.gd` complet s'arrête sur `p9` (aucun pare-brise trouvé), dont les fichiers sont identiques à ceux de `main` : non corrigé.
- **Prochaine action.** Contrôle en jeu par le propriétaire.

## 21 décembre 2026 — Champ de maïs · L'œil du champ

Claude Code · `claude/laughing-bardeen-0cl6ry` · travail commencé sur [eeacba6](https://github.com/aqmtsoudage/Destruction-Fury/commit/eeacba6), livré sur `main` [0bbaa9b](https://github.com/aqmtsoudage/Destruction-Fury/commit/0bbaa9b) · Web et Godot · Champ de maïs uniquement (de nuit : même tracé, éclairage de nuit inchangé).

- **Avant.** Huit carrés de maïs autour d'une grange au centre, terrain presque plat, barrière pleine, gradins et ferme derrière, ciel commun « clear », soleil haut. Aucun repère lointain ; les IA se battaient dans le maïs (492 présences sur 800, 308 au centre, 0 sur la boucle). Mêmes données écrites à la main dans trois fichiers (`arena.gd`, `gen_arenas.py`, `index.html`).
- **Tracé, source unique.** [tools/mais_plan.py](tools/mais_plan.py) (nouveau) contient tout le plan et réécrit [scripts/arena/mais_data.gd](scripts/arena/mais_data.gd) et le bloc `/*MAIS<*/` de [docs/index.html](docs/index.html) ; `tools/gen_arenas.py` (`mais`, anciennes fonctions `corn_*` retirées) et `tools/gen_ground.py` l'importent.
  - Cuvette de terre rouge de 100 × 66 m, creusée de 2 m, sans obstacle ; silo dans l'axe du départ.
  - Boucle extérieure de 13 m le long d'une clôture basse, deux tremplins qu'on peut éviter.
  - Raccourci droit de 7 m à l'est entre deux bandes de maïs, sortie visible dès l'entrée ; sept autres percées vers le centre.
  - À l'ouest, chaume moissonné ouvert, avec la grange qui casse et la mare (toutes deux conservées à la demande du propriétaire, la mare agrandie à 10 m, 30 cm de creux, roseaux).
  - Relief −1,96 à 1,00 m, pente maximale 17 % ; petites bosses retirées. Physique globale, adhérence, dégâts, dimensions de l'enceinte : inchangés.
  - Départs : joueur dans les rangs, sept rivaux au bord de la cuvette, 28 m d'écart au moins.
- **Godot.**
  - [scripts/arena/arena.gd](scripts/arena/arena.gd) : `CORN`, `POND`, `SHOW_MAIS`, `corn_edge`, `corn_row`, `pond_edge`, `_build_pond` retirés (données dans `MaisData`, mare dans `MaisDecor`) ; `spawn_at`, `show_pos` ; `_build_wall` et `_fence` (clôture basse de planches, même mur de collision).
  - [scripts/arena/corn.gd](scripts/arena/corn.gd) : plants en rangs, découpés par carrés de 20 m avec silhouette simple au loin ; couché au passage d'une voiture ; roseaux, chaume et tiges cassées ; ombre portée par un volume caché, pas par tige. `_crush` reprend la boîte de contact `hf` / `hr` arrivée de `main`.
  - [scripts/arena/mais_decor.gd](scripts/arena/mais_decor.gd) (nouveau) : lointain en un seul maillage (parcelles en pente, arbres, silo, hangar, bâche), mare, feuilles poussées par la rafale autour de la caméra.
  - [scripts/arena/weather.gd](scripts/arena/weather.gd) : `_fr`, `_front`, `FRONT_T`, `STRIKES`, `front_force` (phase figée pour les essais) ; lumière rasante du soir.
  - [scripts/arena/arena_decor.gd](scripts/arena/arena_decor.gd) : ferme, éolienne et gradins retirés de cette arène, mâts de 18 m, public limité à deux côtés. [arena_props.gd](scripts/arena/arena_props.gd) : `mais_extras` remplacé par les listes de `MaisData`. [barn.gd](scripts/arena/barn.gd) : planches grises, tôle, déplacée dans le chaume. [car_fx.gd](scripts/vehicle/car_fx.gd) : terre rouge projetée. `grass.gd`, `ground_marks.gd` : plus de pelouse ici. `main_menu.gd` : texte de la carte.
  - [scripts/ai/ai_driver.gd](scripts/ai/ai_driver.gd) `think` : dans cette arène seulement, une cible située de l'autre côté du maïs est rejointe par la cuvette (`MaisData.via_bowl`).
  - Shaders : [inc/front.gdshaderinc](shaders/inc/front.gdshaderinc) (ombre du nuage et vagues de vent), `corn`, `leaf`, `mais_loin`, `pond`, éclair dans `inc/sky_pano.gdshaderinc`, relief et ombre dans `ground`. Globaux `df_front` et `df_front2` dans `project.godot` : à 0 dans les autres arènes.
- **Web.** Mêmes données et mêmes réglages dans [docs/index.html](docs/index.html) : blocs `MZ`, `CORNF`, `MAISD`, `FENCE`, `FRT`, `FRONTG`, grange, `mzVia` dans `think`.
- **Passage du front.** Boucle de 150 s depuis le départ, sans caméra imposée : calme (0 à 34 s), rafale (38 à 50 s), ombre du nuage qui traverse la cuvette (34 à 78 s), éclairs lointains derrière le silo (78, 83,5, 91 et 99 s), retour du soleil par le nord (94 à 138 s). Actif avec les temps « Auto » et « Soleil » ; un autre temps choisi par le joueur le remplace. Ni pluie, ni flash plein écran, ni son ajouté.
- **Ressources.** [tools/gen_front_sky.py](tools/gen_front_sky.py) (deux ciels, à partir des photos déjà dans le dépôt), [tools/gen_mais_loin.py](tools/gen_mais_loin.py) (lointain : 16 195 sommets), `gen_ground.py 8`. Aucun pack externe. Web : +2,0 Mo de fichiers propres à l'arène, chargés seulement pour elle. Godot : +3,0 Mo environ (sol compris).
- **Aperçu.** `assets/ui/maps/mais.webp` et `docs/maps/mais.webp` (même fichier), caméra ajoutée dans [tools/gen_map_previews.gd](tools/gen_map_previews.gd). Les autres aperçus ne changent pas. Il a révélé un écart de teinte : maïs lointain 2,7 fois plus clair que les vrais plants. Corrigé dans les deux versions (`_far_mesh`, `far` : 55 % en linéaire).
- **Bancs ajoutés.** [tools/regression/mais.gd](tools/regression/mais.gd) et [tools/regression/mais_web.js](tools/regression/mais_web.js) : poses en caméra de jeu, parcours au pilote automatique, accrochage, partie d'IA, temps d'image, phase du front figée (`@0.42`).
- **Tests exécutés** (rendu logiciel, graine 4242, huit voitures, Low sauf mention).
  - Parcours complet (cuvette, boucle, raccourci, percées, tremplins), refait après la fusion de `main` (`bf1c67d`, contact raccourci `hf` / `hr`) : 26 points sur 26 à chaque fois, aucun arrêt ni marche arrière. Godot petite voiture (`ji`) 51,0 s, 1,13 m et 20° au plus, 9,4 g au plus, 98 points de vie à l'arrivée ; Godot camion large (`mx`) 56,8 s, 0,24 m, 2,8 g, 100 points ; web 4x4 (`jp`) 50,3 s, 0,42 s en l'air (0,65 s avant), 93 points.
  - Accrochage dans la cuvette puis reprise, après fusion : Godot 100 → 93 points de vie, repart à 16,8 m/s ; web 100 → 39, repart à 3,6 m/s. Même essai sur l'ancienne carte web : 100 → 82, choc à un autre endroit et sous un autre angle, donc non comparable.
  - Parties d'IA de 20 s, sur le code final (`main` `0bbaa9b`) : aucune sortie ; Godot 5 voitures sur 8 en vie, aucun arrêt de 4 s ; web 7 sur 8, seule la voiture du joueur, laissée sans pilote, s'arrête. Un passage précédent donnait 8 sur 8 dans les deux versions : le résultat varie d'une partie à l'autre. Présence dans la zone centrale (100 × 66 m) : ancienne carte 308 relevés sur 800 (Godot) et 166 sur 748 (web), nouvelle 646 sur 800 et 496 sur 775.
  - Parcours web refait sur le code final : 26 sur 26 en 49,9 s, 0,33 s en l'air, 100 points de vie, 0 erreur.
  - Nuit et pluie (Low, débouché et cuvette, deux versions, Godot en rendu Mobile) : 0 erreur.
  - Autres arènes (code partagé : `arena.gd`, `arena_decor.gd`, `weather.gd`, `ground.gdshader`, `car_fx.gd`, `index.html`) : Stade, Clairière, Skatepark, Dôme, Casse auto, Parking et City, avant et après, départ et vue d'ensemble, deux versions : 0 erreur, images identiques hors voitures tirées au hasard. Deux captures web du Stade ont montré une bande sombre au loin, jamais revue en quatre essais de plus de chaque côté : non expliquée.
  - Hauteur et bord du maïs : écart de 0,00000 m entre Python et JavaScript.
  - Temps d'image, machine seule, avant → après, au débouché.
    - Godot Low, scène figée (`FIGE=1`) : 310 → 281 ms au calme, 285 → 267 ms pendant la rafale ; appels de dessin 763 → 639.
    - Web Low, rendu synchrone d'une même image (moyenne de deux passes) : débouché 308 → 291 ms, cuvette 256 → 281, raccourci 288 → 258, boucle 213 → 218. Écarts dans le bruit de mesure (10 % environ).
    - Standard, IA en mouvement : Godot 3548 → 2925 ms au calme, 3596 → 2702 pendant la rafale ; web 1679 → 1598 au calme, 1532 → 1625 pendant la rafale.
    - Première version du sol web : jusqu'à +50 % dans la boucle. Corrigé : l'ombre du front est calculée au sommet (`vFl`, `v_front` dans Godot) et le goudron, absent ici, n'est plus calculé.
- **Rendu Mobile capturé.** `mesa-vulkan-drivers` (lavapipe) permet de lancer ici le vrai rendu Mobile de Godot : `VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json`, `--rendering-driver vulkan --rendering-method mobile`. Ses images sont proches du web. Le rendu Compatibility (`opengl3`) est plus sombre et plus saturé, ici comme avant.
- **Limites.** iPhone, Mac Intel, Apple Silicon, cartes graphiques réelles, xHigh et multijoueur non testés. Les temps logiciels ne valent qu'en comparaison. Les traces de pneus et le sol de l'export Web de Godot n'ont pas été regardés.
- **Reprise.**
  - Mission : refonte du Champ de maïs, terminée côté code.
  - État Git : [PR 150](https://github.com/aqmtsoudage/Destruction-Fury/pull/150) depuis `claude/laughing-bardeen-0cl6ry`, fusionnée à la demande du propriétaire. La [PR 144](https://github.com/aqmtsoudage/Destruction-Fury/pull/144) (Stade) touche aussi `arena.gd`, `arena_decor.gd`, `weather.gd` et `index.html` : conflits probables quand elle sera reprise.
  - Prochaine action : essai du propriétaire sur PC et iPhone, fluidité pendant la rafale (38 à 50 s) et lisibilité des percées.

## 21 décembre 2026 — Puce (ht) · Caisse en surface continue d'après le plan coté de la Golf IV R32

Claude Code · `claude/amazing-galileo-30lqro` · base `0a13b35` · Web et Godot · aspect seulement

- **Avant.** Caisse faite de sections raccordées à la main : bosses sur les ailes et le bouclier, feux arrière et sorties d'échappement déformés, pare-chocs arrière trop carré, montants de lunette irréguliers.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py), `HtSkin`, `ht_net`, `ht_solid`, `ht_body`, `hullfix_ht`** — La caisse est le niveau zéro d'un champ défini par les courbes relevées sur le plan coté, maillé puis recalé sur la surface ; passages de roue, phares, prises d'air, plaque et sorties sont de vraies découpes. `HtKit` et `ht_x` posent vitrages, optiques, joints, grilles et plaques sur cette surface, aux coordonnées du plan (`HT_C`).
- **`build`, `odata`, `custom_normals`** — Pour un véhicule `skinned=True` (ht seul) : normales de la surface théorique gardées dans l'attribut `cn` et exportées, caisse non découpée conservée le temps de poser les détails. Les autres véhicules suivent le chemin précédent.
- **Feux arrière** — La bande rouge basse de chaque feu et le troisième feu stop sont des objets `tl` avec le matériau de feu : ils s'allument, se cassent et se détachent comme avant (`light L4` à `L6`). Ils étaient devenus fixes pendant la reprise.
- **Données** — `cgF` .5301 → .5199 dans [docs/index.html](docs/index.html) et [scripts/data/vehicle_types.gd](scripts/data/vehicle_types.gd) (essieux avancés de 27 mm, selon le plan) ; masse, moteur, transmission et points de vie inchangés. Paquets, .glb, `vehicles_meta.gd` et silhouette de ht régénérés.
- **Recouvrement sur le plan** (400 px/m, antenne exclue) : profil .9870, face .9862, arrière .9851, dessus .9853 ; écarts moyens de contour 5,9 / 4,8 / 5,2 / 9,1 mm. Lignes intérieures : médiane 3,5 à 5 mm (vitrages, prises d'air, sorties), 5 à 10 mm (optiques).
- **Tests.** Export 37 920 triangles std (25 470 avant), 96 138 xHigh, `WHEELCLASH 0` dans les deux. `test_dfv_packages.py` : 33 modèles validés par qualité. `test_web_vehicle_packages.js` : quatre profils OK. `web_test.js` (Chromium, rendu logiciel) : chocs avant, arrière et côté en Low et xHigh, sans erreur. Godot 4.7, Compatibility, rendu logiciel, Low : import sans erreur, voiture neuve et choc avant sans erreur de script.
- **Limites.** Objectif de 3 mm sur les lignes intérieures non atteint. Pneus plus étroits d'environ 2,5 cm que sur le plan. Le bouclier avant peint fait partie de la caisse : seules les grilles se détachent. FPS non mesurés, pas d'essai sur appareil réel ni en rendu Mobile de Godot.

## 22 décembre 2026 — Baroudeur (rd) · Défauts de tôle visibles en jeu

Claude Code · `claude/cool-thompson-lqhhqv` · base `d9a938f` · web et Godot, `rd` seulement · suite de « Baroudeur (rd) · Faces avant et arrière refaites »

- **Avant.** Contrôle demandé par le propriétaire à partir de défauts vus sur le Cayenne (bas de vitres en dents de scie, phares mangés par la tôle). Les vitres du Baroudeur étaient propres, mais en jeu le lettrage et les joints du capot, les prises de capot, les feux de jour, l'ouïe d'aile et le creux de poignée avant étaient recouverts ou hachés. Un tube et deux poutres dépassaient sous le pare-chocs arrière. Rien de cela n'apparaît dans les rendus Blender.
- **Cause 1.** Capot, portes et ailes sont redécoupés dans la caisse par le jeu et posés 12 mm au-dessus : tout détail moins saillant passe dessous, et le bord du panneau suit les triangles.
- **Cause 2.** Le dessous de caisse générique est calé sur la longueur totale, roue de secours comprise.
- **[docs/index.html](docs/index.html)** : `FLUSH`, dans `buildV` (`panel`) : panneau au ras de la tôle, normales de la caisse reprises, pas de décalage de profondeur. `OWNTAIL`, dans `underbody` : ni silencieux ni tube générique, longerons arrêtés à l'essieu. `NOSPF` et `LIV_GLSL` : pas d'autocollant entre roue avant et porte, il tombait sous l'ouïe (xHigh).
- **[scripts/vehicle/car_damage.gd](scripts/vehicle/car_damage.gd)** : `FLUSH`, dans `_panel` et `_add_panel`. Panneau au ras de la tôle et tôle cachée reculée de 12 mm par `pnl`, sinon la tôle sombre du dessous se mélange au panneau (essai à écart nul seul : taches noires, abandonné).
- **[scripts/vehicle/car_extras.gd](scripts/vehicle/car_extras.gd)** : `OWN_TAIL`, dans `_build_underbody`, même effet que `OWNTAIL`.
- **Inchangé.** Modèle, paquets, équilibre du jeu et tous les autres véhicules (listes limitées à `rd`).
- **Tests web** (Chromium, rendu logiciel). Low : quatre vues neuves, chocs avant et côté. Standard et xHigh : tour complet et gros plans, chocs avant, arrière, côté, coin, tonneau, gros, phare, pare-chocs, rétroviseur, arrachage. Aucune erreur de page, aucun défaut de vitre. `test_dfv_packages.py` : 33 + 33 paquets validés. `test_web_vehicle_packages.js` : 4 cas OK.
- **Tests Godot 4.7** (Compatibility, llvmpipe, copie temporaire du projet avec vues ajoutées au banc). Import et exécution sans erreur de script. Standard : six vues neuves et huit chocs ; xHigh : trois vues neuves et quatre chocs. `VIDE rd` : 0 morceau flottant dans les deux qualités. Choc latéral comparé avec et sans `FLUSH` : même rendu, les plaques sombres du froissement existaient déjà.
- **Limites.** Rendu logiciel seulement (SwiftShader, llvmpipe) : ni appareil réel, ni rendu Mobile de Godot, ni FPS. Low non rendu dans Godot.
- **Autres véhicules.** Même mécanisme sur `cy` : avec `FLUSH`, les optiques avant ne sont plus coupées dans le web (essai hors dépôt, non livré).
- **Prochaine action.** Au choix du propriétaire : étendre `FLUSH` aux autres véhicules.

## 22 décembre 2026 — Duchesse (rr) · Contrôle en jeu de la carrosserie et des vitres, pièces invisibles corrigées

Claude Code · `claude/nice-goldberg-55kdao` · base `e5d7570` · web et Godot, générateur Blender

- **Demande.** Vérifier en jeu que la Duchesse n'a pas le défaut vu sur le Cayenne (`cy`) : tôle en dents de scie sur les vitres et les phares. Suite de l'entrée « Caisse refaite en surface lisse », livrée sans contrôle en jeu.
- **Constat.** Défaut reproduit sur `cy` dans les deux versions, absent de `rr`. Autres défauts trouvés sur `rr` :
  - faces tournées vers l'intérieur, invisibles en jeu (une seule face affichée) mais pas sous Blender : cadres de calandre, ouïes, lettrage, filets, parois de passages de roue ;
  - lettres du capot, poignées et lave-phares recouverts : le jeu double le capot, les ailes et les portes d'une peau gonflée de 12 mm ;
  - tube d'échappement générique du dessous de caisse qui dépassait sous le bouclier arrière ;
  - reflet en dents de scie sur l'épaule en Standard, petite tache noire dans un feu arrière en xHigh.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**
  - `rr_pat`, `rr_lin` : sens des faces corrigé. `rr_body` : paroi des passages de roue et points bas de l'arche corrigés, trois rangs de points parallèles à la ligne de ceinture.
  - `RR_PO` (9,8 mm) : saillie des pièces posées sur le capot, les ailes et les portes (`rr_logos`, `rr_x`). Feux arrière 3,2 → 5,5 mm. Trappe 0,4 → 1,4 mm.
  - Copies en double de `rr_pat`, `rr_lin`, `rr_cover`, `rr_bump`, `rr_logos` et `RR_*` retirées (787 lignes, laissées par un script de travail dès `be30e68`). Définitions finales identiques, export identique hors casque du pilote.
- **Dessous de caisse.** Nouvelle clé facultative `pot` : retrait de la sortie du tube depuis l'arrière, 0,04 m par défaut (autres véhicules inchangés), 0,95 m pour `rr`. `underbody` et `TYPES` dans [docs/index.html](docs/index.html), `_build_underbody` dans [scripts/vehicle/car_extras.gd](scripts/vehicle/car_extras.gd), [scripts/data/vehicle_types.gd](scripts/data/vehicle_types.gd). Aspect seulement.
- **Données.** `docs/veh/{std,xq}/rr.dfv.gz`, `assets/vehicles/rr.glb`, `assets/vehicles/xq/rr.glb`. `vehicles_meta.gd` inchangé.
- **Triangles.** Standard 39 004 → 39 636, xHigh 83 806 → 84 354. 69 groupes.
- **Tests.** Web, Chromium headless : garage du Stade en Standard, banc isolé en xHigh, aucune erreur de page. Godot 4.7.1, rendu Mobile logiciel (llvmpipe) : Standard et xHigh, 0 `SCRIPT ERROR`. Surface visible tournée vers l'intérieur : 1,6 % au plus par groupe (plancher). `WHEELCLASH rr 0` en Standard et xHigh. `test_dfv_packages.py` : 33 + 33 paquets validés. `test_web_vehicle_packages.js` : 4 cas OK.
- **Dégâts.** Trois chocs simulés en Web Standard : lettrage, feux et vitres restent en place. Deux lames noires apparaissent de part et d'autre de la face avant, à l'identique sur `rd` : comportement commun, cause non cherchée. Sous Godot, chocs exagérés hors partie, avec 9 `SCRIPT ERROR` (`Fx.inst` absent du banc) : non concluant.
- **Correction de l'entrée précédente.** La jante 23 pouces de `rim_rr` ne sert qu'aux rendus Blender ; le jeu affiche ses propres jantes.
- **Limites.** Aucune partie jouée, aucun appareil réel, FPS non mesurés. IoU des silhouettes non remesuré (silhouette non modifiée). `cy` non corrigé, hors demande.
- **Fusion.** `main` (`fb97ccb`, Puce et Baroudeur) intégrée. Conflits résolus en gardant les deux côtés : `underbody` (`pot` pour `rr`, `OWNTAIL` pour `rd`), `build` (`nosubdiv` pour `rr`, `skinned` pour `ht`), journal.

## 21 décembre 2026 — Brute (x4) · Avant, arrière et pavillon refaits d'après six photos

Claude Code · `claude/focused-ramanujan-0gaug6` · base `0a13b35` (suite de `00c6ac4`, première version du Land Cruiser 76) · web et Godot (données du véhicule), générateur Blender

- **Avant.** Signalé par le propriétaire : échappement et feux arrière difformes, bosses sur la face avant, profils à contrôler. Caisse trop large aux portes (1,79 m), optiques à 11 cm de leur place, snorkel et prise d'air de capot inventés.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**
  - `x4_x` réécrite : panneau avant, optiques à feux de jour, calandre en losanges, clignotants d'angle, pare-chocs à marche ; élargisseurs, vitrages au contour, pare-brise tendu sur son plan, gouttière, rétroviseurs, marchepieds ; portes arrière asymétriques, feux encastrés, roue de secours, échappement unique mat à gauche. Badges « BRUTE » et emblème inventés.
  - Outils ajoutés avant `x4_x` : `crisp`, `bevd`, `prism`, `band`, `skin`, `lettering`, `cut_body`. `rim_ax` : six fourches en U à face usinée. `hood_x4`, `_x4e`, `hoodu_x4` : creux central entre deux plateaux.
  - `Hull` : clés facultatives `crownp` (galbe du pavillon, 2 par défaut) et `rearpane` (hayon incliné) ; `hoodu` accepte une fonction. `finish` : clé `exown` (échappement modélisé dans les équipements). `SPEC('x4')` et `EXH['x4']` relus.
- **Données.** `docs/veh/{std,xq}/x4.dfv.gz`, `assets/vehicles/x4.glb`, `assets/vehicles/xq/x4.glb`, entrée `x4` de `vehicles_meta.gd`, `docs/tex/rim_ax.jpg`, silhouette de carte ([docs/index.html](docs/index.html) `SIL.x4`, [scripts/ui/silhouettes.gd](scripts/ui/silhouettes.gd)). Masse, moteur, transmission, points de vie et cotes de jeu inchangés.
- **Méthode.** Caméras de six photos ajustées ensemble (points communs, symétrie, empattement 2,73 m) : erreur moyenne de 1,4 à 6,5 pixels selon la photo. Gouttière triangulée sur cinq photos : ±0,65 m, de 1,76 m à 1,85 m de haut.
- **Cotes du modèle.** L 4,89 m hors plaque, l 1,870 m, H 1,920 m, empattement 2,73 m : égales aux cotes Toyota.
- **Triangles.** Standard 29 188 → 33 378 (+14 %), xHigh 208 008 → 219 522 (+6 %). Groupes 55 → 68 : l'ancien paquet datait d'avant les intérieurs de portes et passages de roue ; `snorkR` et `scoop` disparaissent.
- **Tests.** `WHEELCLASH x4 0` en Standard et xHigh. `test_dfv_packages.py` : 33 + 33 paquets validés. `test_web_vehicle_packages.js` OK. Chromium headless : 33 modèles chargés, `new Car('x4')` construit (93 maillages), aucune erreur de page. Export Standard des 32 autres véhicules avant et après : métadonnées et tailles identiques ; seuls quelques octets varient (casque du pilote, et quelques pièces de `tw`, `mx`, `pk`, `tr`), aux mêmes endroits que `main` exporté deux fois. Aucune capture en jeu, à la demande du propriétaire.
- **Écarts restants.** Pavillon 1 à 2 cm trop bas vu de profil, juste sur les autres photos. Coins du pare-chocs avant plus vifs que sur la voiture. Rétroviseur sur tige de l'aile gauche non modélisé. Jonc de porte peu marqué.
- **Limites.** Pas de recouvrement sur plan coté : relevé fait sur photos. Godot non lancé : `.glb` et `vehicles_meta.gd` contrôlés en structure seulement. Chocs et FPS non testés.
- **État Git.** Poussé sur la branche, pas de PR.

## 22 décembre 2026 — Brute (x4) · Défauts de carrosserie et de vitre dans le moteur du jeu

Claude Code · `claude/focused-ramanujan-0gaug6` · base `6da26f2` (suite de « Brute (x4) · Avant, arrière et pavillon refaits d'après six photos ») · web, Godot et générateur Blender

- **Avant.** Le propriétaire a signalé sur le Cayenne des dents de scie de tôle, des phares rognés et un échappement en trop, et demandé de vérifier le Brute. Mêmes causes trouvées sur `x4` : le jeu découpe capot, portes et ailes dans la caisse, triangle par triangle, et les avance de 12 mm. Une limite de découpe qui traverse les facettes fait des dents ; un détail en relief plus faible que ces 12 mm disparaît.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**
  - `SPEC('x4')` : `hoodhw` (demi-largeur du capot découpé, suivant son arête), `z5x` (rangée de facettes à hauteur fixe : bas de porte net une fois ouverte), `benchk` (banquette plus étroite, visible dans le passage de roue en xHigh), fin de `topx` corrigée (toit sous le plancher : tôle repliée aux coins arrière en xHigh).
  - `x4_x` : vitre de custode reculée de 2,7 cm (la tôle du montant la perçait) ; joint de capot, poignées et badges d'aile au-dessus des 12 mm ; roue de secours et cerclages de réflecteurs refermés (faces à l'envers, invisibles en jeu) ; retour de pare-chocs arrière et gouttière lissés.
  - `lettering` : quadrilatères à l'envers retournés (jambe du « R » absente en jeu).
  - `Hull` (`z5x`), `interior` (`benchk`), export (`hy`) : clés facultatives, sans effet sur les autres véhicules.
- **Jeu.** Demi-largeur de capot `hy` lue dans les données du modèle, `W × 0,39` par défaut comme avant : `vScale` et découpe du capot dans [docs/index.html](docs/index.html), `_cut_panels` dans [car_damage.gd](scripts/vehicle/car_damage.gd), `METRIC` de [dfv_to_glb.py](tools/dfv_to_glb.py). Clé `xo` de `x4` (`TYPES`, [vehicle_types.gd](scripts/data/vehicle_types.gd)) : le tube d'échappement générique n'est plus ajouté à celui du modèle (`underbody`, [car_extras.gd](scripts/vehicle/car_extras.gd)).
- **Données.** `docs/veh/{std,xq}/x4.dfv.gz`, `assets/vehicles/x4.glb`, `assets/vehicles/xq/x4.glb`, entrée `x4` de `vehicles_meta.gd`. Masse, moteur, transmission et points de vie inchangés.
- **Triangles.** Standard 33 378 → 34 114, xHigh 219 522 → 216 940. 68 groupes.
- **Essai annulé.** Chanfrein d'arche `ch` porté à 20 mm : sans effet sur l'arche, dents en bas de porte en xHigh.
- **Tests.** Rendus sur fond neutre avec le code de rendu du jeu web, en Standard et xHigh : véhicule intact, capot et portes ouverts, capot et ailes retirés. `WHEELCLASH x4 0` en Standard et xHigh. `test_dfv_packages.py` : 33 + 33 paquets validés. `test_web_vehicle_packages.js` OK. `node --check` OK. Chromium headless : 33 modèles chargés, `new Car('x4')` construit, aucune erreur de page. Export Standard de `jp`, `cy` et `bs` avant et après : métadonnées et tailles identiques, environ 1 000 octets variables, du même ordre que d'un export à l'autre.
- **Écarts restants.** Porte arrière ouverte : petits éclats d'élargisseur au-dessus de l'arche (règle commune de `supCalc`, qui rattache les garnitures à l'ouvrant) et, en xHigh, bord haut finement dentelé. xHigh : points noirs en vue rasante, présents aussi sur `jp`.
- **Limites.** Godot non lancé. Chocs et FPS non testés. Le Cayenne n'est pas corrigé.
- **État Git.** Poussé sur la branche, pas de PR.

## 22 décembre 2026 — Brute (x4) · Fusion de main avant PR

Claude Code · `claude/focused-ramanujan-0gaug6` · base `be2d184` + `main` `fb97ccb` · web, Godot et générateur Blender

- **Conflits.** `Hull` et `EXH` de [blend_cars.py](tools/blender/blend_cars.py) : clés de `x4` (`hoodu` appelable, `crownp`) et de `ht` (`ugr`) gardées ensemble. `underbody` de [docs/index.html](docs/index.html) et de [car_extras.gd](scripts/vehicle/car_extras.gd) : `OWNTAIL` / `OWN_TAIL` (rd) et `xo` (x4) cumulés ; `xo` retire seulement le tube, pas le silencieux. Journal : entrées des deux branches gardées.
- **Tests sur la version fusionnée.** Export de `x4` : Standard identique à l'octet au paquet livré, xHigh identique hors variation habituelle. Export Standard de `rd`, `ht`, `jp`, `cy`, `tw`, `rv` comparé à `main` : métadonnées et tailles identiques ; `ht` varie de 65 000 octets, autant qu'entre deux exports de `main`. `WHEELCLASH 0` partout. `test_dfv_packages.py` : 33 + 33 validés. `test_web_vehicle_packages.js` : 4 cas OK. `node --check` OK. Chromium headless : 33 modèles chargés, `new Car('x4')` construit, aucune erreur ; rendus de contrôle de `x4` (Standard, xHigh), `rd` et `ht` (Standard).
- **Limites.** Godot non lancé. Chocs et FPS non testés.
- **État Git.** Demande du propriétaire : PR vers `main` et fusion.

Deuxième fusion avant PR : `main` `ff26f8e` (Duchesse, Champ de maïs). Conflits : `underbody` web (`pot` de `rr` et `xo` de `x4` cumulés) et journal. Mêmes contrôles refaits : paquets, page web, export de `x4`, `rr`, `ht`, `rd`.

## 22 décembre 2026 — Panthère (cy) · Avant, arrière et profils refaits d'après photos, faux logos

Claude Code · `claude/youthful-thompson-u0s9e9` · base `5da70d5`, fusion de `main` (`d9a938f`, `ff26f8e`, puis `8ee649b`) · web et Godot (données du véhicule), générateur Blender

- **Avant.** Signalé par le propriétaire : échappement et feux arrière difformes, face avant à reprendre, bosses un peu partout, profils à contrôler, faux logo demandé. La `cy` de `main` (Cayenne Coupé 2024, `ed7d057`, `3634b51`, `beb20de`, `5be64e7`) avait ces défauts : elle est remplacée. L'ancienne version reste dans l'historique de `main`.
- **Décision.** Modèle copié : Cayenne Turbo GT Coupé (2021-2023), arrière d'après les photos du modèle restylé fournies par le propriétaire. Relevé par caméras reconstituées sur photos, et non sur le plan coté.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**
  - `Skin`, `skin_body` : caisse en peau continue passant par les points relevés en 3D ; `S['body']` est une caisse maîtresse très fine où sont posés les détails, `S['bodyx']` la caisse exportée. Choisie dans `build` par la clé `skin` de la fiche (`cy` seul).
  - `skpanel`, `skcut`, `skgroove`, `skline`, `skframe`, `wpanel`, `flare_band`, `emblem`, `letters` : panneaux, découpes, joints, encadrements, feux et emblèmes posés sur cette peau. `odata` exporte leurs normales (attribut `skn`).
  - `cy_x`, `SPEC0('cy')` réécrits ; `rim_tgt` remplace `rim_cay` ; `EXH`, `GAME`, `RK` de `cy` recalés. Retirés car propres à l'ancienne `cy` : `rim_cay`, bloc `PLCC['cy']`, entrée de `SHARP`.
- **Panneaux détachables.** Le jeu décale la tôle de 12 mm : elle est découpée sous les phares, les vitres et les élargisseurs, les joints sont de vraies rainures, poignées et emblème sont relevés. `partmap` rattache la lame avant et le diffuseur aux pare-chocs.
- **Faux logos (demande du propriétaire).** Tête de panthère dans un hexagone sur le capot, mot PANTHÈRE à l'arrière. Aucune marque réelle. Sur les moyeux, l'emblème n'existe que dans les rendus Blender.
- **Données.** Paquets `docs/veh/{std,xq}/cy.dfv.gz`, les deux `.glb`, entrée `cy` de `vehicles_meta.gd`, silhouettes, `docs/tex/rim_tgt.jpg` (à la place de `rim_cay.jpg`). `TYPES` et `REAL` : L 4,931 → 4,942, W 1,983 → 1,995, H 0,99 → 0,94, cabH 0,486 → 0,466, ride 0,20 → 0,23, ww 0,33 → 0,30, rk 0,70 → 0,74. Masse, moteur, transmission, adhérence et blindage inchangés.
- **Mesures.** Triangles : Standard 40 637 → 40 152, xHigh 175 709 → 87 387. Contours superposés à sept photos avant et de trois quarts et aux photos arrière : quelques centimètres d'écart. Pas d'IoU sur le plan coté.
- **Tests.** `WHEELCLASH cy 0` en Standard et xHigh. `test_dfv_packages.py` : 33 + 33 paquets validés. `test_web_vehicle_packages.js` : 4 cas OK. `cy_glass.py` : 15,1 mm (Standard) et 14,9 mm (xHigh). `web_test.js` (Chromium, rendu logiciel) : six chocs en Low et xHigh sans erreur de page, plus pare-chocs et arrachement en Low. Garage web en Standard : aucune erreur. Godot 4.7 Linux (rendu Compatibility logiciel) : second `--import` sans erreur de script ; `damage_test` six chocs en Low et trois en xHigh, sans erreur de script ; `cockpit_match.gd`, `roof_crush.gd` et `crush_box.gd` OK ; `cockpit_fit.gd` limité à `cy` OK en High et xHigh.
- **Après la fusion de `ff26f8e`.** Conflits de `blend_cars.py` (`RK`, deux lignes de `build`) : les deux côtés gardés, `nosubdiv` de `rr` et `skin` de `cy` cohabitent. Refaits sur cette base : tests de paquets, chargement web, `cy_glass.py`, trois chocs web en Low, import Godot et six chocs Godot en Low, sans erreur. `ht` et `rr` réexportés : mêmes tailles, écarts d'octets du même ordre qu'entre deux exports de `main` seul.
- **Après la fusion de `8ee649b` (Brute).** Seul le journal était en conflit. Option `xo` de la Brute activée pour `cy` dans `TYPES` et `REAL` : le tube générique qui dépassait sous l'échappement disparaît, web et Godot. Refaits : export (mêmes tailles, `WHEELCLASH cy 0`), tests de paquets, chargement web, `cy_glass.py`, deux chocs web en Low, garage web en Standard, import Godot et trois chocs Godot en Low pour `cy` et `x4`, sans erreur. Garage web en xHigh non revu sur cette base (chargement trop long en rendu logiciel).
- **Limites.** Le bouclier peint fait partie de la caisse : seuls la lame, les grilles et le diffuseur se détachent. Bas des prises d'air avant un peu beige en jeu. FPS non mesurés, aucun essai sur appareil réel ni en rendu Mobile de Godot.
- **Constaté hors périmètre.** `cockpit_fit.gd` complet s'arrête sur `p9` (aucun pare-brise trouvé), dont les fichiers sont identiques à ceux de `main` : non corrigé.
- **Prochaine action.** Contrôle en jeu par le propriétaire.

## 21 décembre 2026 — Dragon (gt) · Face arrière refaite : feux ronds, sorties d'échappement, coin arrière

Claude Code · `claude/dragon-gt-1797854774` · base [eeacba6](https://github.com/aqmtsoudage/Destruction-Fury/commit/eeacba6) · Web et Godot · suite de l'entrée « Dragon (gt) · Arêtes vives de caisse… » ci-dessus · pas de fusion sans accord

- **Avant.** Feux arrière plaqués sur la caisse (`gt_cfillb`) : le feu extérieur suivait l'angle et s'étirait vers l'aile ; sorties d'échappement ovalisées et trop basses ; coin arrière trop rond (|y| ≈ 0,74) ; cuvette de plaque marquée par un simple pli ; sommets du diffuseur projetés à travers la voiture jusqu'au bouclier avant. Demande du propriétaire : reprendre la face arrière, échappements et feux.
- **Source.** Photo de presse de dos (hors dépôt), caméra reconstituée. **La photo l'emporte ici sur le plan pour les sorties d'échappement** ; les feux restent aux centres et diamètres du plan.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)** (parties propres à `gt`, aucun autre véhicule modifié) :
  - Coque : `gt_angle` (nouvelle, clé `hullfix`) déplace le coin arrière à |y| ≈ 0,83 par sections et passe le bas du coin en noir sous le joint du plan ; `gt_poupe` (nouvelle) retire les éclats repliés, régularise la maille arrière en Standard et lisse la surface (8 mm au plus).
  - `gt_trou`, `gt_cuvette` (nouvelles) : ouvertures à parois réelles ; la cuvette de plaque est un creux de 4 cm en haut. Le pli #18 correspondant quitte `gt_creases` ; le crochet du pli #3 est raccourci.
  - `gt_tour`, `gt_feux` (nouvelles) : quatre feux en disques plans inclinés dans des puits ronds couleur caisse, anneau et cœur séparés (matières `tail`, `tlring`, `tlref`), à la place des glaces plaquées.
  - `gt_echap` (nouvelle) : quatre sorties rondes Ø 121 mm (|y| 0,558 / 0,689 ; z 0,345 / 0,352) dans deux niches oblongues, panneau en retrait et filet ; `EXH` de `gt` recalé.
  - Diffuseur (`GTBAS`, `YP(zdm)`) : plus aucun sommet projeté à l'avant ; filet argent de 2,3 cm au centre et 1 cm sur les montants ; quatre lames sombres. Réflecteurs rouges latéraux (`rfl`) à la place de la fausse trappe ; trappe à carburant ronde sur le flanc droit (position estimée sur photo) ; aileron sur un seul support central et troisième feu stop de 39 cm (`stopgt`). `partmap` : niches et panneau suivent `bumpR`, troisième feu suit `spoiler`.
- **Corrigé en cours de route.** Feux et une partie des tubes invisibles dans le jeu (faces à l'envers, que Blender affiche et que le jeu masque) : sens des faces corrigé, contrôlé pièce par pièce puis dans le moteur du jeu.
- **Paquets.** Les deux `gt.dfv.gz`, les deux `gt.glb` et l'entrée `gt` de `vehicles_meta.gd` régénérés, aucun retouché à la main ; `index.json` inchangés.
- **IoU (plan recalé).** Standard : profil 0,9882 · face 0,9856 · arrière **0,9839** · dessus 0,9907 (avant 0,9875 / 0,9856 / 0,9839 / 0,9905). xHigh : 0,9870 · **0,9847** · **0,9829** · 0,9903 (avant 0,9861 / 0,9847 / 0,9829 / 0,9900). Plan brut : Standard 0,9854 / 0,9804 / 0,9791 / 0,9892, xHigh 0,9824 / 0,9787 / 0,9771 / 0,9887.
- **Courbes (médiane / moyenne / part sous 10 mm).** Standard : vitrage 1,25 / 1,72 / 99,2 % ; joints 0,00 / 2,03 / 95,7 % ; poignée 1,25 / 1,04 / 100 % ; calandre et optiques 0,00 / 0,60 / 100 % ; arrière 1,25 / 2,73 / 92,8 % ; rétroviseurs 1,25 / 2,74 / 91,3 % ; aileron 0,00 / 1,48 / 95,3 % ; évent de capot 1,25 / 0,89 / 100 % ; aile avant 0,00 / 0,61 / 100 %. xHigh : vitrage 1,25 / 1,53 / 99,2 % ; **joints 0,00 / 3,20 / 93,6 %** ; arrière 1,25 / 2,86 / 92,3 % ; aile avant 0,00 / 0,49 / 100 %. Plis : moyenne 0,11 mm (100 % sous 10 mm) en Standard, 0,19 mm (99,9 %) en xHigh.
- **Seuils manqués, non masqués.** IoU arrière 0,9839 / 0,9829 et face xHigh 0,9847 : causes inchangées (plan contradictoire sur le bas de caisse, plafond conjoint 0,9849). Joints xHigh 3,20 mm de moyenne : joint avant de porte (#46) 6,92 mm, caché sous le cadre de vitre, et joint capot / aile (#52). Arrière : moyenne passée de 0,98 à 2,73 mm, écart voulu, les sorties suivent la photo (moyennes 11,8 à 21,3 mm contre le plan).
- **Triangles.** Standard 61 908 (avant 49 931 ; premier jet 73 428), **xHigh 207 197** (avant 196 391 ; premier jet 168 024, dépassé de 23,3 %) : maille arrière régulière, puits de feux et tubes ronds. 41 groupes (avant 37).
- **Tests.** `WHEELCLASH gt 0` en Standard et xHigh. `python3 tools/test_dfv_packages.py` : 33 paquets Standard et 33 xHigh validés. `node tools/test_web_vehicle_packages.js` : 4 cas OK. Chromium sur `docs/` : `gt` chargé et dessiné avec le moteur et les matières du jeu (vues de dos et trois-quarts), feux et sorties visibles, aucune erreur de page ni requête en échec. Empreintes : seuls les fichiers `gt` et l'entrée `gt` de `vehicles_meta.gd` changent.
- **Limites.** Godot non lancé (pas de binaire). Effet des triangles ajoutés sur la fluidité non mesuré. Position de la trappe à carburant estimée sur photo. Étriers non modélisés (hors demande).

## 21 décembre 2026 — Dragon (gt) · Face avant, haut de caisse et profil refaits

Claude Code · `claude/dragon-gt-1797854774` · base [a4620be](https://github.com/aqmtsoudage/Destruction-Fury/commit/a4620be) · Web et Godot · suite de l'entrée « Dragon (gt) · Face arrière refaite… » ci-dessus · pas de fusion sans accord

- **Avant.** Face avant plaquée sur la coque lofée : optiques étirées par-dessus le capot, calandre sans profondeur, épaules rentrées de 5 à 6 cm sous la ceinture, capot levé de 4 cm près des ailes, passages de roue trop larges (R modèle au-dessus du trait #16). Demande du propriétaire : même travail que l'arrière sur la face avant, et contrôle du profil.
- **Source.** Plan coté, plus deux photos de presse (face et profil, hors dépôt) avec caméras reconstituées. L'intérieur des optiques suit la photo ; leur contour, le plan.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)** (parties propres à `gt`, aucun autre véhicule modifié) :
  - `gt_nezd`, `gt_face` (nouvelles) : tôle neuve du nez posée sur les traits du plan, ouvertures réelles pour la bouche, les entrées d'air et les optiques ; parois de passage de roue conservées.
  - `gt_bouche`, `gt_entrees`, `gt_optiques`, `gt_levre` (nouvelles) : barre en V argent, traverse, grilles en nid d'abeilles (`netgt`), quatre LED par entrée d'air, trois projecteurs, feu de jour et clignotant dans l'optique creusée, lèvre de bouclier.
  - `gt_hautd`, `gt_haut` (nouvelles) : pavillon, montants, épaules, ailes et capot remplacés par une tôle régulière calée sur les traits de profil et de dessus ; tour de vitrage noir ; ouïes de capot (#46) découpées dans la tôle ; raccord lissé avec la coque.
  - `gt_ailes` (nouvelle) : plis d'élargissement d'aile #11, #12 et #13. `gt_vitre`, `gt_jupe` (nouvelles) : glaces latérales sur nappe lisse, bas de caisse au trait #132. `gt_creases` : lignes désormais portées par les tôles neuves retirées.
  - `gt_coque`, `gt_nez` (nouvelles, clé `hullfix`) : nez de la coque lofée préparé avant la pose de la tôle neuve.
  - `body_creases` (fonction commune) : vue `face` ajoutée, employée par `gt` seulement ; les vues existantes sont inchangées.
  - Fiche `gt` : `archx`, `archp` recalés sur #16 (rayons 0,427 et 0,424 m), largeur de portes, planche de bord et `partmap` de la barre en V (`grille`).
- **Corrigé en cours de route.** (1) Barre en V et traverse invisibles dans le jeu : faces à l'envers, que Blender affiche et que le jeu masque. (2) Joints de capot et ouïes cachés dans le jeu par le panneau de capot détachable, copie de la peinture 12 mm plus haut : joints relevés à 10,5 mm, ouïes découpées. (3) Trou visible devant la roue avant. (4) Triangles couchés de l'ancienne coque restés dans le capot en Standard : creux de 7 à 14 mm supprimés.
- **Paquets.** Les deux `gt.dfv.gz`, les deux `gt.glb` et l'entrée `gt` de `vehicles_meta.gd` régénérés, aucun retouché à la main ; `index.json` inchangés.
- **IoU (plan recalé).** Standard : profil 0,9909 · face 0,9853 · arrière **0,9837** · dessus 0,9943 (avant 0,9882 / 0,9856 / 0,9839 / 0,9907). xHigh : 0,9912 · 0,9854 · **0,9839** · 0,9943 (avant 0,9870 / 0,9847 / 0,9829 / 0,9903). Plan brut : Standard 0,9887 / 0,9817 / 0,9802 / 0,9931, xHigh 0,9890 / 0,9817 / 0,9801 / 0,9929.
- **Courbes (médiane / moyenne / part sous 10 mm).** Standard : vitrage 1,25 / 1,33 / 99,6 % ; joints 0,00 / 0,95 / 99,1 % ; poignée 1,25 / 0,94 / 100 % ; **calandre, optiques et pare-chocs avant 1,25 / 3,96 / 84,0 %** ; arrière 1,25 / 2,73 / 92,8 % ; rétroviseurs 1,25 / 2,74 / 91,3 % ; aileron 0,00 / 1,48 / 95,3 % ; évent de capot 1,25 / 0,89 / 100 % ; aile avant 0,00 / 0,71 / 100 %. xHigh : vitrage 1,25 / 1,22 / 99,4 % ; joints 0,00 / 0,96 / 99,0 % ; poignée 1,25 / 0,85 / 100 % ; **calandre 1,25 / 3,89 / 84,0 %** ; arrière 1,25 / 2,86 / 92,3 % ; rétroviseurs, aileron et évent identiques ; aile avant 0,00 / 0,65 / 100 %. 59 courbes sur 65 (91 %) sous 10 mm. Plis : moyenne 0,21 mm en Standard, 0,20 mm en xHigh, 100 % sous 10 mm (7 plis, 3 035 points).
- **Seuils manqués, non masqués.** IoU arrière 0,9837 / 0,9839 : le plan se contredit sur le bas de caisse, plafond conjoint 0,9849. Moyenne de la calandre 3,96 / 3,89 mm (seuil 3 mm) : lignes intérieures de l'optique #1 à #4 placées d'après la photo (4,5 à 13,3 mm), LED en retrait de 9,3 mm dans leur cadre #35, barre saillante #18 du dessus 14,5 mm (2,335 m en vue de dessus contre 2,320 m de profil sur le même plan).
- **Triangles.** Standard 58 419 (avant 61 908 ; premier jet 73 428), xHigh 170 326 (avant 207 197 ; premier jet 168 024, dépassé de 1,4 %). 48 groupes (avant 41) : matières séparées de la calandre et des optiques.
- **Tests.** `WHEELCLASH gt 0` en Standard et xHigh. `python3 tools/test_dfv_packages.py` : 33 paquets Standard et 33 xHigh validés. `node tools/test_web_vehicle_packages.js` : 4 cas OK. Chromium sur `docs/` : `gt` chargé et dessiné avec le moteur et les matières du jeu, paquets Standard et xHigh (face, trois-quarts avant et arrière, capot, profil), aucune erreur de page ni requête en échec. Zébrures : bandes continues sur capot, toit, ailes et malle. Empreintes : seuls les fichiers `gt` et l'entrée `gt` de `vehicles_meta.gd` changent. Groupes : 2 feux avant, 4 arrière, pièces détachables `bumpF`, `bumpR`, `exh`, `grille`, `mirL`, `mirR`, `spoiler`.
- **Limites.** Godot non lancé (pas de binaire). Paquet xHigh dessiné avec les réglages Standard du navigateur. Fluidité non mesurée. Capot arraché en jeu non testé : les joints relevés restent sur la caisse. Étriers non modélisés (hors demande).

## 21 décembre 2026 — Dragon (gt) · Fusion de main (0bbaa9b) dans la branche

Claude Code · `claude/dragon-gt-1797854774` · base [196b863](https://github.com/aqmtsoudage/Destruction-Fury/commit/196b863), fusion de `main` [0bbaa9b](https://github.com/aqmtsoudage/Destruction-Fury/commit/0bbaa9b) · générateur Blender et paquets `gt`

- **Conflits.** [tools/blender/blend_cars.py](tools/blender/blend_cars.py), deux côtés gardés : vues `front` (Savane) et `face` (Dragon) de `body_creases` ; table des échappements, `rv` de `main` et `gt` de la branche. `log.md` : entrées des deux côtés conservées.
- **Paquets.** Seul `gt` réexporté : Standard 58 413 triangles (58 419 avant fusion), xHigh 170 326. Tous les autres véhicules identiques à `main` (`git diff origin/main`), seule l'entrée `gt` de `vehicles_meta.gd` diffère.
- **Tests après fusion.** `WHEELCLASH gt 0` en Standard et xHigh ; IoU identiques à l'entrée ci-dessus ; `test_dfv_packages.py` 33 + 33 validés ; `test_web_vehicle_packages.js` 4 cas OK ; rendu Chromium Standard sans erreur. Courbes et plis non remesurés après la fusion.
- **Limites.** Godot non lancé (pas de binaire).

## 22 décembre 2026 — Dragon (gt) · Contrôle en jeu de la carrosserie et des vitres

Claude Code · `claude/dragon-gt-1797854774` · base [5670953](https://github.com/aqmtsoudage/Destruction-Fury/commit/5670953) · Web et Godot · suite de l'entrée « Dragon (gt) · Face avant, haut de caisse et profil refaits » ci-dessus · fusion demandée par le propriétaire si le contrôle est bon

- **Demande.** Vérifier que le Dragon n'a pas les défauts vus sur la Panthère (cy) : tôle devant les phares, éclats de peinture autour des vitres. Le Dragon n'a que le panneau de capot détachable (`seams` et `side` vides) : ni panneau de porte ni panneau d'aile, donc pas le mécanisme de la Panthère.
- **Méthode.** Vrai jeu (`docs/index.html`, arène Stade, Chromium, livrée orange à bandes), caméra libre, 8 vues d'ensemble et 12 vues rapprochées, états neuf et abîmés. Le banc reproduit les défauts de la Panthère en Standard ; il est donc probant.
- **Trouvé et corrigé** dans [tools/blender/blend_cars.py](tools/blender/blend_cars.py) (parties propres à `gt`) :
  - `gt_hautd` : gorge de 16 à 24 mm en travers du toit devant la lunette (x −0,92 à −0,97), xHigh seulement. Le trait #31 du plan replie son bout sous le bord du toit et ces points entraient dans le profil d'axe ; seul le dessus est gardé.
  - `gt_x`, pied de rétroviseur : nommé `arm`, l'export le rangeait avec le bras du pilote, donc absent en Low, Standard et High, et coupé net sous la coque en xHigh. Il est nommé `mir`, évasé vers la porte et monté dans la coque (photo trois-quarts) ; il part avec le rétroviseur.
  - `gt_x`, coque de rétroviseur : bout plat de 8 × 4 cm à arête cassée (vue de dos 0,995 m, vue de dessus 1,012 m). Sections resserrées aux bouts et contour de dessus ramené sur l'écartement de la vue de dos.
  - `gt_haut`, montant de pare-brise : reflet en dents de scie le long de l'arête entre toit et montant (18°) ; une rangée de triangles à 1 cm de chaque côté.
  - `gt_face`, xHigh : une rangée de triangles à z 0,7063, bas du panneau de capot du jeu (`belt[1]` − 0,12) ; les bandes ne sont plus dentelées au bord avant du capot.
- **États abîmés** (Standard ; côté aussi en xHigh) : choc léger, avant, côté, arrière : vitres et optiques normales, aucune erreur de page.
- **Vu, non corrigé, commun à toutes les voitures essayées** (Dragon avant refonte, `cp`, `rv`) : panneau de capot retiré seul, sans caisse froissée, les joues du compartiment moteur (`engBayGeo`) et le radiateur dépassent du bouclier avant. État forcé par le banc (`dropPanel` direct) ; code du jeu, hors périmètre.
- **Paquets.** Les deux `gt.dfv.gz` et les deux `gt.glb` régénérés, aucun retouché à la main. Standard 58 897 triangles (avant 58 413), xHigh 170 784 (avant 170 326) ; 47 groupes (avant 48, le pied n'est plus une pièce d'habitacle).
- **IoU (plan recalé).** Standard : profil 0,9909 · face 0,9856 · arrière **0,9839** · dessus 0,9942 (avant 0,9909 / 0,9853 / 0,9837 / 0,9943). xHigh : 0,9912 · 0,9857 · **0,9841** · 0,9942 (avant 0,9912 / 0,9854 / 0,9839 / 0,9943). Arrière sous le seuil pour la même cause (plan contradictoire, plafond 0,9849).
- **Courbes.** Rétroviseurs 2,98 mm de moyenne en Standard et 2,98 mm en xHigh, coque seule (avant 2,74 ; seuil 3 mm) : 4,14 mm sur la vue de dessus, à cause des 17 mm d'écart entre les deux vues. Calandre inchangée, au-dessus du seuil : 3,96 / 3,89 mm (causes dans l'entrée précédente). Autres familles à 0,01 mm près. Plis : moyenne 0,21 / 0,20 mm, 100 % sous 10 mm.
- **Tests.** `WHEELCLASH gt 0` en Standard et xHigh. `python3 tools/test_dfv_packages.py` : 33 + 33 validés. `node tools/test_web_vehicle_packages.js` : 4 cas OK.
- **Limites.** Godot non lancé (pas de binaire). Fluidité non mesurée.

## 22 décembre 2026 — Dragon (gt) · Fusion de main (df75f5a) dans la branche

Claude Code · `claude/dragon-gt-1797854774` · base [28ed6b6](https://github.com/aqmtsoudage/Destruction-Fury/commit/28ed6b6), fusion de `main` [df75f5a](https://github.com/aqmtsoudage/Destruction-Fury/commit/df75f5a) (Puce, Baroudeur, Duchesse, Brute, Panthère, Champ de maïs) · générateur Blender et paquets `gt`

- **Conflit.** [tools/blender/blend_cars.py](tools/blender/blend_cars.py), table des échappements : ligne de `main` (nouvelle sortie de `cy`) avec l'entrée `gt` de la branche. `log.md` : entrées des deux côtés conservées. Toutes les autres lignes ajoutées de part et d'autre sont présentes.
- **Paquets.** Seul `gt` réexporté : Standard 58 897 triangles, xHigh 170 784. Tous les autres véhicules, `docs/index.html`, `scripts/` et `shaders/` identiques à `main` ; seule l'entrée `gt` de `vehicles_meta.gd` diffère.
- **Tests après fusion.** `WHEELCLASH gt 0` en Standard et xHigh ; `test_dfv_packages.py` 33 + 33 validés ; `test_web_vehicle_packages.js` 4 cas OK. Contrôle dans le jeu (Chromium, Stade) : neuf en Low, Standard, High et xHigh, abîmé en Standard (léger, avant, côté, arrière) : optiques, vitres et carrosserie propres, aucune erreur de page. IoU et courbes non remesurées après la fusion.
- **Limites.** Godot non lancé (pas de binaire). Fluidité non mesurée.

## 22 décembre 2026 — Savane (rv) · Peinture qui traversait les vitres et les pièces noires

Claude Code · `claude/loving-meitner-9hygpv` · base `d9a938f` · Web et Godot · suite de l'entrée du 21 décembre « Savane (rv) · Faces avant et arrière, profils » et du contrôle en jeu du Baroudeur (`rd`)

- **Avant.** Vitrages, élargisseurs et bas de caisse étaient posés 2 à 5 mm au-dessus d'une caisse peinte pleine. En Standard surtout, la peinture passait devant : bas de caisse (63 cm² sur cinq taches), bordure de pare-brise, coin de lunette, raccord élargisseur/bouclier arrière dentelé. Aussi : trou orange au bas de l'élargisseur avant en xHigh, reflets brisés sur la porte arrière, lambeau de caisse flottant sous le diffuseur et pointe noire sous l'échappement en Standard, double plafond confondu dans le creux de plaque.
- **Même défaut que le Cayenne, en jeu seulement.** Le jeu redécoupe capot, portes et ailes dans la caisse et les pose 12 mm au-dessus (cause décrite dans les entrées du Baroudeur, `rd`). Reproduit sur la Savane avec la géométrie construite par le jeu web : bas de vitres et capot en dents de scie, haut du phare mangé, ouïe d'aile recouverte, tube d'échappement générique sous le bouclier.
- **[docs/index.html](docs/index.html), `FLUSH`, `NOSPF`, `TYPES.rv.xo`** — Panneaux au ras de la tôle, pas d'autocollant sur l'ouïe d'aile (xHigh), pas de tube générique : les quatre sorties sont dans le modèle.
- **[scripts/vehicle/car_damage.gd](scripts/vehicle/car_damage.gd), `FLUSH`** et **[scripts/data/vehicle_types.gd](scripts/data/vehicle_types.gd), `xo`** — Même réglage dans Godot.
- **`RvKit.vote`, `RvKit.band`** — Le jeu n'affiche qu'une face : le cadre de l'ouïe d'aile et la baguette de la grille arrière étaient à l'envers, donc invisibles, avec un liseré orange à la place. Le sens est maintenant jugé sur toutes les faces du ruban.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py), `RvKit.cutter`, `RvKit.carve`** — Découpe en trois passes ; fond du creux dans l'axe de la vue, pour que le trou reste sous son contour sur une tôle inclinée ; lambeaux détachés de moins de 0,05 m² retirés.
- **`RvKit.dense`, `RvKit.normals`, `SPEC` (`skinned=True`)** — Normales d'une peau de référence prise avant découpe, sans lissage à travers les plis, écrites dans `cn` et exportées : les reflets ne dépendent plus du découpage.
- **`RvKit.hit`** — Appui des pièces au bord des passages de roue corrigé.
- **`rv_x`, `rv_sides`, `rv_rear`, `rv_front`** — Tôle creusée sous le cadre des vitres, la bordure de pare-brise, la lunette, les élargisseurs et le bas de caisse, à 1,5 mm du contour ; bas de caisse et retours prolongés jusqu'aux arches ; élargisseur arrière au-dessus du bouclier ; bandeau noir prolongé sous les feux arrière et jusqu'à la grille ; retour du cadre des échappements remonté sur la tôle ; creux de plaque peint, un seul plafond.
- **Données.** Paquets std et xHigh, deux .glb et entrée rv de `vehicles_meta.gd` régénérés. Masse, moteur, transmission, points de vie, cotes et silhouette de carte inchangés. Aucun décor ajouté : la voiture reste brute.
- **Tests.** Export 55 882 triangles std, 208 509 xHigh, `WHEELCLASH 0` dans les deux. Lancer de rayons sous huit angles : plus de peinture devant une pièce noire ou une vitre en Standard ; 3 cm² signalés en xHigh au bord du bouclier arrière, sans défaut visible en gros plan. Recouvrement inchangé : profil .987, face .987, dessus .994, arrière .957. `test_dfv_packages.py` : 33 modèles validés par qualité. `test_web_vehicle_packages.js` : quatre profils OK. Chargement web en Chromium sans affichage : 0 erreur. Gros plans Blender des .glb livrés, Standard et xHigh, une seule face affichée comme en jeu.
- **Géométrie du jeu, sans capture.** Web, Standard et xHigh : voiture construite par `buildV`, extraite puis examinée dans Blender ; contours de vitres, phares et ouïe intacts, aucune face à l'envers qui découvre la peinture. Godot 4.7 sans affichage (copie temporaire, seul `rv` copié) : les sept panneaux ont exactement les positions et normales de la caisse en Standard et xHigh ; quinze chocs sans erreur de script liée à `rv`.
- **Limites.** Rendu à l'écran non vu en jeu, ni web ni Godot : aucune capture (demande du propriétaire). FPS non mesurés. Petits éclats de peinture de moins de 1,5 cm² sur les retours de l'entourage de calandre, vus de profil : ce sont des pièces peintes en partie masquées. Paquet Standard : 489 → 542 ko (normales exportées).

## 22 décembre 2026 — Comète (sp) : caisse, face avant et face arrière refaites sur le plan coté

Claude Code · `claude/bold-maxwell-7af4yn` · base `d9a938f` · web et Godot

- **Avant.** Signalé par le propriétaire : échappement et feux arrière difformes, bosses sur la face avant, profils à contrôler. La caisse par sections (`Hull`) s'écartait du plan : IoU des silhouettes 0,945 (profil), 0,954 (face), 0,939 (dos), 0,962 (dessus). Les feux étaient devenus fixes depuis `80015b6` : ils ne s'allumaient plus et ne se cassaient plus en jeu.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)** :
  - `build` : clé `shell` (caisse propre à un véhicule, déjà fine en xHigh, sans subdivision). Seul `sp` s'en sert ; les autres véhicules suivent le chemin précédent.
  - `sp_tab`, `sp_f0l`, `sp_f0g`, `sp_warp`, `sp_mesh`, `sp_grave`, `sp_shell` et leurs aides (nouvelles) : peau calculée à partir des courbes du plan et des points relevés sur les photos, plis de ceinture à l'intersection exacte des deux nappes, découpes de vitrages et d'ouvertures gravées dans la caisse.
  - `sp_x` réécrite : phares et feux auxiliaires, bouche, prises d'air, lame, feux arrière à deux bandes ondulées, creux de plaque, diffuseur, sortie d'échappement centrale, ouïes, joints d'ouvrants. `feu` (interne) réunit chaque bloc lumineux en un objet `hl` ou `tl` : groupes `light` L0 à L3 à l'avant, L4 et L5 à l'arrière.
  - `hood_sp` retirée (inutilisée).
- **Paquets `sp`** (`docs/veh/{std,xq}/sp.dfv.gz`, `assets/vehicles/{,xq/}sp.glb`, `vehicles_meta.gd`) réexportés. Standard 32 455 → 44 499 triangles, xHigh 205 651 → 86 882 ; groupes 38 → 46.
- **[docs/index.html](docs/index.html)** (`SIL.sp`) et **[scripts/ui/silhouettes.gd](scripts/ui/silhouettes.gd)** : silhouette des cartes retracée sur le nouveau modèle, même tracé dans les deux versions.
- **Équilibre inchangé.** Masse, moteur, transmission, voies, roues et échelle non touchés.
- **Tests.**
  - IoU contre le plan : profil 0,990, face 0,984 (0,992 sans les rétroviseurs), dos 0,985 (0,9845), dessus 0,991.
  - `EXPORT=1 CHECKW=1`, Standard et xHigh : code 0, `WHEELCLASH sp 0`.
  - `tools/test_dfv_packages.py` : 33 modèles validés par qualité. `tools/test_web_vehicle_packages.js` : 4 scénarios OK.
  - `vehicles_meta.gd` : seule l'entrée `sp` change sur 33.
  - Planches Blender sur photos (profil, face, dos, gros plans) et sur le plan (4 vues).
- **Limites.** Seuil de 0,985 non atteint de face (0,9836) et de dos (0,9845) : les vues de face et de dos du plan ne placent pas les rétroviseurs au même endroit, et les pneus gardent les cotes du jeu. De face, le trait de cote collé au pneu a été écarté en bornant le contour par celui de dos. Plaque avant environ 14 mm trop en avant, bout de lame 14 mm trop en arrière. Creux de poignée absent, ailettes du diffuseur simplifiées, reflet irrégulier au départ de la lame avant, jantes différentes de la photo. Aucune capture en jeu (demande du propriétaire) : allumage, casse et décrochage des feux non vérifiés en web ni en Godot ; Godot non lancé ; FPS non mesurés.
- **Prochaine action.** Essai du propriétaire, puis PR vers `main` s'il le demande.

## 22 décembre 2026 — Comète (sp) · Contrôle en jeu de la carrosserie et des vitres

Claude Code · `claude/bold-maxwell-7af4yn` · base `9b2c129` (main fusionné) · web et Godot, `sp` seulement · suite de « Comète (sp) : caisse, face avant et face arrière refaites sur le plan coté »

- **Avant.** Demande du propriétaire : vérifier que la Comète n'a pas en jeu les défauts de tôle et de vitre du Cayenne. Relevés sur captures web : dents de peinture en bas de vitre derrière le rétroviseur, filet orange entre les deux vitres, joints d'ouvrants en pointillés et répétiteur à demi enterré (panneaux posés 12 mm au-dessus), tube d'échappement générique sous le diffuseur et mécanique visible sous la lame, reflets cassés sur le bouclier et sous la plaque arrière, plancher de bouche et lames du diffuseur trop clairs, bout de rétroviseur plat.
- **[docs/index.html](docs/index.html)** :
  - `FLUSH.sp` et `TYPES.sp.xo` : mécanisme commun déjà utilisé par `rd` et `rv` (panneaux au ras de la tôle, pas de tube générique).
  - `TYPES.sp.ub` (.2 m) lu par `underbody` : mécanique générique remontée dans la caisse, trop basse pour elle.
  - `buildV` : clé `nm` du paquet, normales de caisse du modèle gardées au lieu d'être recalculées par `vNorm`.
- **Godot** : `FLUSH` ([car_damage.gd](scripts/vehicle/car_damage.gd)), `ub` dans `_build_underbody` ([car_extras.gd](scripts/vehicle/car_extras.gd)), `ub` et `xo` de `sp` ([vehicle_types.gd](scripts/data/vehicle_types.gd)). Les normales du .glb étaient déjà utilisées.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)** :
  - `sp_nlis` (nouvelle, clé `nlis`) : normales lues sur un maillage dense de la surface, `sp_mesh(fin=1)`, et exportées avec la clé `nm`. `sp_plq` (nouvelle) : creux de plaque partagé entre la caisse et ce maillage.
  - `sp_shell` : vitres triées 2,5 mm en retrait du contour. La pose sur l'épaule remontait la gravure de 4 mm et une facette sur deux passait en noir. Montant entre les deux vitres noirci.
  - `sp_x` : `bumpsp`, `difeds` et `diffsp` mats et plus sombres, bout de rétroviseur arrondi.
- **Paquets `sp`** std et xHigh, deux .glb et entrée `sp` de `vehicles_meta.gd` régénérés. Masse, moteur, transmission, roues et échelle inchangés.
- **Tests.**
  - `EXPORT=1 CHECKW=1`, Standard et xHigh : code 0, `WHEELCLASH sp 0`. 44 603 et 86 990 triangles.
  - Silhouettes contre le plan inchangées : profil .990, face .984, dos .984, dessus .991.
  - Facettes à cheval sur le contour de vitre mesurées sur les paquets : plus d'alternance peinture/noir sur l'épaule, une seule ligne.
  - Captures web Chromium (three.js r128, 1100 × 700) : Low 12 vues, xHigh 4 vues, Standard après chocs 3 vues, 0 erreur de page. Vitres, joints, phares, feux et échappement nets ; capot, porte, feux et roue se déforment et se détachent.
  - Godot 4.7 Compatibility, Mesa llvmpipe, 960 × 600, copie temporaire du projet : Low 6 vues, xHigh 4 vues, Low après chocs 2 vues, 0 erreur de script.
  - `tools/test_dfv_packages.py` : 33 modèles validés par qualité. `tools/test_web_vehicle_packages.js` : 4 scénarios OK. `vehicles_meta.gd` : seule l'entrée `sp` change sur 33.
  - Fusion de `build` : export Standard de `cy` identique à celui du script de `main`, `rr` identique à deux exports sur trois du script de `main` (il varie de lui-même d'une exécution à l'autre), `rv` : code 0.
- **Limites.** Captures Godot en rendu Compatibility logiciel : le rendu Mobile n'a pas abouti dans ce conteneur. FPS non mesurés, partie complète non jouée. Paquet Standard 382 → 423 ko (normales exportées). En Low, les joints fins restent en pointillés de loin, faute d'anticrénelage, comme sur les autres voitures. Un autocollant tiré au sort en xHigh peut passer sous le répétiteur d'aile.
- **Prochaine action.** Aucune sur `sp`.

## 21 décembre 2026 — Dôme · Refonte « Pleins feux » : vrai sable, creux d'ornière, lumière de rampe (Godot et Web)

Claude Code · `feat/dome-sable` · base [eeacba6](https://github.com/aqmtsoudage/Destruction-Fury/commit/eeacba6) · Web et Godot · modèles : Clairière (PR 133), City (PR 140)

- **Avant.** Le sol du Dôme était une terre brune à taches sombres (quart « sable » de l'atlas commun, partagé avec la Casse auto dans Godot). Les ornières étaient des traits de relief et de couleur sans profil : coupe `rut_at` en V de 2,6 cm sur 1 m après un passage du x4. Lumière zénithale, ombres de charpente sur la piste.
- **[tools/blender/blend_tex.py](tools/blender/blend_tex.py), `make_sand_dome`** et **[tools/blender/post_tex_dome.py](tools/blender/post_tex_dome.py)** (nouveau) — Sable blond rendu sous Blender 5.3, pavé de 3 m, raccordable (preuve 2 × 2 produite par l'outil). L'atlas du Dôme est une copie de l'atlas commun dont seul le quart bas-droit est refait : variations de luminance de plus de 60 cm aplaties à 25 %, albédo plafonné à 0,8 (maximum mesuré 0,800). Sorties `assets/textures/ground_dome_{a,n}{1k,2k,4k}.jpg` et `docs/tex/ground_dome_{a,n}{1k,2k}.jpg` (pas de 4K sur le web). Moyenne du quart (PM3) recalculée : 0,5990 / 0,5193 / 0,3726.
- **[tools/gen_arenas.py](tools/gen_arenas.py)** — `DOME_LINES`, `DOME_DQ`, `DOME_TRACK`, `dome_stamp`, `dome_lines` : lignes de course pré-creusées (deux ellipses et deux ronds, deux voies à ± 0,78 m, profondeur ondulée, 60 mm au plus). **[tools/gen_ground.py](tools/gen_ground.py)**, `paint_dome` : couleur du sable tassé (sombre, lisse) au sable meuble (clair) d'après la carte de boue inchangée, vieilles traces tirées de la profondeur floutée, relief d'ondulations ; le canal bleu de `dome_rt.webp` / `dome_sol_r.webp` porte le caractère meuble.
- **[scripts/arena/ground_marks.gd](scripts/arena/ground_marks.gd)** — Pour le Dôme, une carte de profondeur `dep` (1 octet = 1 mm, 12 px/m, 1632 × 1104) sert à la fois à la physique (`rut_at`, bilinéaire) et au rendu (texture R8 renvoyée au plus toutes les 0,2 s). `_dig` creuse un U à fond plat et talus linéaire (pente ≤ 0,65) ; `_stamp_car` creuse plus profond et plus raide en sable meuble, sous une voiture lourde ou une roue qui patine ; `_dome_lines` reproduit la formule Python ; `clear()` restaure la carte de départ. **Plafond inchangé** : (0,03 + 0,075 × boue) × 1,5, soit 45 à 157 mm comme avant ; la vitesse de creusement est réglée pour un passage de x4 de l'ordre de 1,5 à 5 cm selon le sable. Adhérence (`churn`) non touchée.
- **[shaders/ground_dome.gdshader](shaders/ground_dome.gdshader)** (nouveau) — Sol propre au Dôme : parallaxe courte dans la carte de profondeur (estompée de 18 à 26 m), profil lu par quatre prises (fond tassé plus sombre, bourrelet clair), ombre propre de l'ornière vers la rampe de projecteurs, sable de l'atlas ou grain procédural sans atlas (Textures « Simples »), rides de vent d'une seule direction (période 14 cm) effacées dans les traces, paillettes en qualité haute. Réglages par qualité dans **[scripts/arena/arena.gd](scripts/arena/arena.gd)** : pas de parallaxe 0 / 8 / 12 / 20, pas d'ombre 0 / 4 / 6 / 8, gain des normales 1,8 en Low et 1,4 ailleurs ; `Arena.DOME_KEY` (rampe à 40°).
- **[scripts/arena/weather.gd](scripts/arena/weather.gd)** — Lumière clé du Dôme alignée sur `DOME_KEY`, intensité 2,6 (2,0 de nuit). **[scripts/arena/arena_decor.gd](scripts/arena/arena_decor.gd)** — ce qui commence au-dessus de 8 m (charpente, écran, lampes) ne projette plus d'ombre sur le sable ; couronne turquoise émissive sous l'écran géant. **[scripts/arena/grass.gd](scripts/arena/grass.gd)** — plus de cailloux dans le Dôme. **[scripts/vehicle/car_fx.gd](scripts/vehicle/car_fx.gd)** — jets de sable (grains balistiques et nuage pâle qui retombe ; une chance sur trois, une sur huit en Low) et voile de poussière réduit en Low ; la Casse auto garde l'ancien code.
- **[docs/index.html](docs/index.html)** — Même carte `DEP`, mêmes `dig`, `domeLines`, `rutAt`, `stamp`, `clearMatch` ; `domeGround(sh)` porte le shader (parallaxe et ombre propre en WebGL 2 seulement, normales et couleur sinon) ; atlas `ground_dome_*` ; lumière, coupe des ombres hautes, jets de sable, couronne turquoise identiques ; teinte du sable multipliée par (0,9 ; 0,8 ; 0,64) pour retrouver le blond de Godot sous les lumières de three.js. **Défaut antérieur corrigé** : `roofFade` et la boucle `transparent` lisaient `m.material.op` sur un tableau de matériaux (boîte de l'écran du Dôme), ce qui levait une erreur à chaque image en vue de spectateur (21 erreurs relevées sur `main` avec le banc).
- **Bancs** — [tools/regression/dome_shots.gd](tools/regression/dome_shots.gd), [tools/regression/dome_shots_web.js](tools/regression/dome_shots_web.js), [tools/regression/dome_lines.py](tools/regression/dome_lines.py) ; [guides/agents/arenes.md](guides/agents/arenes.md) complété.
- **Techniques comparées.** Normales et couleur seules (Low) contre parallaxe 8 pas + ombre 4 pas, forcées sur le préréglage Low de Godot dans la même session : 194,8 ms contre 200,4 ms par image en ligne droite, 195,0 contre 180,3 ms en virage (écart dans le bruit). La parallaxe donne une lèvre proche qui masque le fond, les normales seules un creux ombré. Déplacement de maillage (anneau subdivisé autour des voitures) abandonné : il double la géométrie du sol et impose de resynchroniser la collision.
- **Mesures** (rendu logiciel llvmpipe / SwiftShader, 4 cœurs, 1280 × 720, huit voitures, x4 joueur, graine 4242, un seul banc à la fois). Godot Low, avant → après : chargement 74,6 → 64,6 s ; image moyenne 251,7 → 200,9 ms ; virage 197,3 → 184,3 ms ; à-coups 0 → 0 ; commandes de dessin 608 → 622, primitives 797 944 → 754 110 ; match d'IA de 60 s : 237 → 219 demi-secondes à l'arrêt, 1 → 4 voitures vivantes. Web Low (deux passes après) : chargement 92,9 → 106,9 puis 91,0 s ; image moyenne 290,7 → 320,5 puis 335,0 ms (+10 à +15 %) ; virage 253,5 → 270,7 puis 240,6 ms (+7 à −5 %) ; erreurs de console 21 → 0. Le temps web est bimodal (médiane 10 ms, 95ᵉ centile proche de 1 s), la moyenne sur 90 images varie de ± 10 % d'une passe à l'autre : surcoût Low en ligne droite non corrigé, dû aux quatre prises de profil et au grain procédural ; le même shader est plus rapide qu'avant dans Godot Low. Web Standard : chargement 412 → 530 s ; image moyenne 1 541 → 1 805 ms (+17 %) ; virage 1 047 → 1 786 ms (+70 %), 0 erreur. Casse auto, Low, avant / après : Godot de jour identique au pixel sur les six vues, de nuit 0 à 1,2 % de pixels différents (effets aléatoires d'après-pluie) ; web : même sol et même décor à l'œil, comparaison au pixel impossible (adversaires tirés différemment d'une passe à l'autre). `--import` sans SCRIPT ERROR, `node --check` OK, aperçu `dome.webp` régénéré. Carte des lignes pré-creusées : Godot identique à Python au pixel (49 138 pixels, 0 écart), profondeur maximale 60 mm, pente maximale 25°, départ le plus proche à 6,1 m d'une ligne.
- **Limites.** Godot Standard non mesurable ici (aucune image après 7 à 13 min en rendu logiciel, sur `main` aussi) ; xHigh non rendu, à la demande du propriétaire. Le surcoût web Standard n'est pas attribué (parallaxe, ombre propre ou nuages de sable) et doit être mesuré sur un vrai GPU. Carte web comparée après le départ (premières traces comprises), pas à l'instant zéro. Non faits : recalage du cube de reflets, audit du mobilier et plafonds de corps, test en niveaux de gris, superposition carte de boue / vue aérienne, essais par catégorie de véhicule (sortie d'ornière à l'arrêt, franchissement). Écart conservé : Godot applique `sand` à la Casse auto, le web au Dôme seul ; la Casse auto n'est pas touchée. Aucun appareil réel testé.
- **Reprise.** Mesurer Standard et xHigh sur GPU ; si le virage web reste coûteux, baisser `uRS` / `uSS` ou la cadence des nuages de sable dans `docs/index.html` ; terminer les points de charte listés ci-dessus.

## 22 décembre 2026 — Dôme · Points de charte restants, contrôles par véhicule, gradins + 1 rangée (Godot et Web)

Claude Code · `feat/dome-sable` · base [454f65b](https://github.com/aqmtsoudage/Destruction-Fury/commit/454f65b) · suite de l'entrée « Dôme · Refonte « Pleins feux » » du 21 décembre · Web et Godot

- **Avant.** Restaient à faire : cube de reflets, audit du mobilier, test en niveaux de gris, superposition de la carte de boue, essais par catégorie de véhicule. Gradins du Dôme à 13 rangées.
- **Gradins.** [scripts/arena/arena_decor.gd](scripts/arena/arena_decor.gd) (`NT`) et [docs/index.html](docs/index.html) (`NT`) : 14 rangées au Dôme au lieu de 13 (+ 1,4 m de profondeur, + 0,95 m de haut ; mur du fond, poteaux, toit, sièges et public suivent). Les autres arènes gardent 13 (21 au Stade XL).
- **Cube de reflets peint.** [scripts/arena/backdrop.gd](scripts/arena/backdrop.gd) (`env_cube(night, size, dome)`, `_env_face`), [scripts/arena/weather.gd](scripts/arena/weather.gd), `drawEnv(2)` dans docs/index.html : variante du Dôme, sable éclairé en bas des faces latérales (`8f7650` → `6a573b`) et sur la face du dessous à la place du sol presque noir, couronne turquoise de l'écran sur la face du dessus. Le cube de nuit des autres arènes du jeu web (`drawEnv(1)`) est inchangé.
- **Bottes.** Le test en gris a montré des bottes de paille de même valeur que le sable (écart moyen 22, minimal 5 sur 255). [scripts/arena/arena_props.gd](scripts/arena/arena_props.gd) (`_ready`) et `baleM` dans docs/index.html : au Dôme seulement, bottes sous bâche turquoise (`22c7c0` multiplié à la texture). Après : écart moyen 65, minimal 22 ; plots 55. Collisions, masses et placements inchangés.
- **Rides de vent.** Écart trouvé entre les deux versions (rides visibles sur le web, absentes dans Godot Low) : le masque par plaques venait d'un bruit calculé différemment selon le moteur, et le fondu coupait les rides dès 4 m à résolution réduite. [shaders/ground_dome.gdshader](shaders/ground_dome.gdshader) et `domeGround` : le masque ne dépend plus que du sable meuble (carte de boue), et l'empreinte du pixel est mesurée en travers des crêtes (le long du vent) au lieu de la plus grande des deux. Même rendu des rides au même endroit dans les deux versions (vue mobilier).
- **Teinte web.** `domeGround` : multiplicateur du sable ramené de (0,9 ; 0,8 ; 0,64) à (0,74 ; 0,65 ; 0,5) : gris moyen du sable 202 / 255 dans les deux versions sur la vue mobilier (211 côté web avant la retouche).
- **Outils.** [tools/regression/dome_ruts.gd](tools/regression/dome_ruts.gd) (nouveau, sans affichage), [tools/regression/dome_mud_overlay.py](tools/regression/dome_mud_overlay.py) et [tools/regression/dome_values.py](tools/regression/dome_values.py) (nouveaux) ; `dome_shots.gd` et `dome_shots_web.js` : vue « mobilier », relevé du mobilier et des corps physiques ; [guides/agents/arenes.md](guides/agents/arenes.md) complété.
- **Essais par véhicule** (`dome_ruts.gd`, Godot sans affichage, x4, ht, rc, cy, mx, g1 : 4x4, voitures, SUV, camion, Classic ; sol lisse, ornières de 60 mm et de 150 mm ; même essai sur `main` avec l'ancienne grille). Sortie d'ornière à l'arrêt : 0,67 à 1,22 s selon le véhicule, identique au sol lisse et à `main` (à 0,02 s près). Départ arrêté dans l'axe : 25,4 à 35,9 m en 3 s, au plus 0,4 m de moins que sur sol lisse. Franchissement de deux tranchées à 8 et 18 m/s : vitesse 4 m plus loin à 0,2 m/s du témoin, inclinaison 2° au plus, aucun saut, aucune voiture bloquée ni retournée. Seul écart avec `main` : la vitesse verticale au passage d'une tranchée de 150 mm monte à 0,42 – 0,62 m/s (0,17 – 0,41 avant), le profil en U étant plus raide que l'ancienne grille à 25 cm.
- **Mobilier et corps** (Low). Aire de jeu : 28 plots et 30 bottes, tous renversables, plus les deux tremplins du terrain. Godot : 58 objets, 66 corps rigides (58 + 8 voitures), 2 statiques ; web : 58 objets, 30 bottes. Sommes des |x| et |z| : 1 834,7 / 797,2 (Godot) contre 1 836,8 / 801,0 (web), soit 0,1 à 0,5 % d'écart (objets ramenés contre le mur et tassement). Commandes de dessin en vue aérienne : 608 avant, 618 à 633 après.
- **Carte de boue.** `dome_mud_overlay.py` sur la vue aérienne de départ : corrélation luminance / boue + 0,90 dans Godot (gris 160 pour la boue < 0,2, 170, 200, puis 210 pour la boue > 0,62) et + 0,61 sur le web (184, 187, 201, 205 ; champ de la caméra web approché à 60°).
- **Valeurs.** `dome_values.py` sur la vue mobilier Godot : sable 202 / 255 (5e centile 169, 95e 215, maximum 229) ; pixels vifs sur le sable de l'aire de jeu 0,66 %, dont 89 % autour des objets renversables repérés (le reste : voitures). Sur le web le sable est à 202 aussi ; les objets y étaient déjà déplacés par les voitures à l'instant de la capture, la mesure objet par objet n'y est pas exploitable.
- **Bancs Low après ces retouches** (un seul à la fois, rendu logiciel). Godot : chargement 55 à 61 s, image moyenne 175 à 198 ms, virage 156 à 166 ms, 0 à-coup, sur trois passes (avant : 74,6 s, 251,7 ms, 197,3 ms). Web : cinq passes après à 306 – 379 ms en ligne droite (moyenne 333) et 240 – 307 ms en virage (moyenne 264), deux passes avant à 291 et 300 ms puis 254 et 289 ms : + 13 % en ligne droite, − 2 % en virage, 0 erreur de console. `--import` sans SCRIPT ERROR, `node --check` OK, aperçu `dome.webp` régénéré.
- **Limites.** Surcoût web Low en ligne droite non corrigé : il vient du calcul par pixel (cinq lectures de profondeur, grain procédural) que le rendu logiciel amplifie ; le même shader est plus rapide qu'avant dans Godot Low. À mesurer sur un vrai téléphone. Godot Standard et xHigh toujours non mesurés, Standard web non remesuré après ces retouches (Low seulement, à la demande du propriétaire). Essais par véhicule faits dans Godot seulement (le web lit la même carte par la même formule). Aucun appareil réel testé. Écart `sand` de la Casse auto entre Godot et web conservé.
- **Reprise.** Mesures sur GPU réel (Low sur téléphone, Standard, xHigh) ; si la secousse au franchissement gêne en jeu, adoucir la pente maximale de `_dig` / `dig` (0,65) plutôt que la profondeur.
- **Fusion de `main` (9b2c129, Champ de maïs « L'œil du champ », Savane, Dragon) dans la branche.** Conflits résolus en gardant les deux côtés : [docs/index.html](docs/index.html) (sol : branchement `domeGround` du Dôme + éclairage du front du maïs ; `NT` : 14 rangées au Dôme, ligne d'herbe du maïs retirée comme sur `main` ; projections : teintes sable du Dôme et terre du maïs ; boucle : `CORNF.lod()` + carte de profondeur), [scripts/vehicle/car_fx.gd](scripts/vehicle/car_fx.gd) (mêmes teintes), [tools/gen_arenas.py](tools/gen_arenas.py) (fonctions du maïs parties dans `mais_plan.py` comme sur `main`, lignes du Dôme gardées), [tools/gen_ground.py](tools/gen_ground.py) (`paint_dome` et `paint_mais`), [guides/agents/arenes.md](guides/agents/arenes.md), log.md. Après fusion : `node --check` OK ; `gen_ground` et `gen_arenas` s'importent, `dome_lines.py` inchangé (49 138 pixels, 60 mm, départ à 6,1 m) ; `--import` : 9 erreurs au premier passage (la nouvelle image `mais_loin.webp` de `main` préchargée avant son import), 0 au second ; banc Godot Low du Dôme : chargement 61,9 s, image moyenne 193,7 ms, virage 187,8 ms, 0 à-coup, 647 commandes de dessin ; banc web Low du Dôme : 0 erreur de console, 342 et 417 ms en ligne droite, 396 et 468 ms en virage, contre 329 et 274 ms sur `main` actuel (une passe). Les passes web ne sont pas comparables entre elles en virage : la scène change d'un lancement à l'autre (caméra derrière le muret dans les passes rapides, carambolage avec la bétonnière en plein champ dans les passes lentes) ; l'écart n'est donc pas attribué. Le Champ de maïs et les véhicules venus de `main` n'ont pas été retestés ici.
- **Seconde fusion de `main` (8f7cb88, Comète).** Seul log.md était en conflit, les deux côtés gardés ; `docs/index.html` fusionné sans conflit. `node --check` OK, `--import` sans SCRIPT ERROR ; le Dôme n'a pas été repassé au banc après cette seconde fusion, la Comète non retestée ici.

## 22 décembre 2026 — Dégâts : rien dans le vide après un choc, vitres qui éclatent, transmission visible aux roues

Claude Code · `claude/charming-rubin-53hq4w` · base `d9a938f` (travail commencé sur `bf1c67d`), puis fusions de `main` (`9b2c129`, `a37f979`) · web et Godot · aspect seulement · suite de « rien dans le vide » (P4), « Avant enfoncé » et « Petits chocs »

- **Demande.** Aucun élément dans le vide après un choc ; voir les vitres exploser ; voir la transmission au niveau des roues (« draft » compris comme arbres de transmission).
- **Avant.** Un contrôle par mesure (33 véhicules, 8 chocs) trouvait encore des pièces détachées de tout support : 73 cas au web ; dans Godot 15 cas sur 48 (6 véhicules). Les vitres se fissuraient par zone (avant, arrière, côtés), sans éclater vitre par vitre. Rien ne reliait les roues à la caisse.
- **Rien dans le vide** ([docs/index.html](docs/index.html) : `supCalc`, `supBuild`, `supGo`, `supAnc`, `supTight`, `supNear`, `supWeld`, `supFloat`, `supSmall`, `supDrop`, `partSplit`, `anAt`, `anRip`, `chApply`, `lightLoose`, `mkSocket`, `bumperCore`, `loseWheel` ; [car_damage.gd](scripts/vehicle/car_damage.gd) : `_sup_*`, `_part_split`, `_split_calc`, `_an_at`, `_an_rip`, `_push`, `_light_loose`, `_bumper_core`, `on_lose_wheel`)
  - Contact mesuré à ±2 cm : chaque morceau est rattaché à ce qu'il touche vraiment, de proche en proche ; une pièce dont les attaches s'écartent de plus de 10 cm tombe.
  - Pare-chocs, calandres et rétroviseurs faits de morceaux séparés sont découpés ; les petites pièces de bout disparaissent quand la zone est écrasée.
  - Les pièces et feux portés par un ouvrant suivent ses bosses suivantes. Un bandeau de feux de toute la largeur pend presque droit. Le numéro de toit suit le toit.
  - [car_extras.gd](scripts/vehicle/car_extras.gd) `BRACES` et `underbody` (web) : supports ajoutés sous `tw`, `ct`, `bs`. [engine_bay.gd](scripts/vehicle/engine_bay.gd) et `engBayGeo` : bac de batterie et boîte de vitesses contre leur support.
  - [car_part.gdshader](shaders/car_part.gdshader) : matériaux texturés acceptés, petites pièces de bout effacées (UV2.x).
- **Vitres** ([car_glass.gd](scripts/vehicle/car_glass.gd), [car_glass.gdshaderinc](shaders/car_glass.gdshaderinc), [car_fold.gdshaderinc](shaders/car_fold.gdshaderinc) ; web : `gPanes`, `GLS_V/M/F`, `glsPatch`, `glassHit`, `glassOut`, `glassDrop`) : un état par vitre. Pare-brise feuilleté en toile d'araignée, qui se troue aux gros chocs ; vitres trempées qui éclatent avec projection de verre et laissent un liseré ; habitacle simplifié visible par le trou. Un ouvrant arraché emporte ses vitres trempées.
- **Vue cockpit.** Godot : verre intérieur relié à l'état de chaque vitre ([car_cockpit.gd](scripts/vehicle/car_cockpit.gd), [cockpit_glass.gdshaderinc](shaders/cockpit_glass.gdshaderinc)). Web : seuls `g1`, `p9` et `wg` avaient un verre vu de dedans ; `cls` le pose aussi sur les vitres fixes des 30 autres, et `ckPatchW` reprend les fissures, les trous et la déformation de l'extérieur. `ckVor` retiré (plus utilisé).
- **Transmission** ([car_corners.gd](scripts/vehicle/car_corners.gd), [car_corners.gdshader](shaders/car_corners.gdshader) ; web : `cornAx`, `cornGeo`, `corners`, `cornUp`) : arbres, soufflets, moyeux à goujons, bras et porte-moyeux, un seul maillage par voiture ; ils suivent la roue et restent en place quand elle est arrachée. [car.gd](scripts/vehicle/car.gd) : appels.
- **Fusion de `main` (`9b2c129`).** Conflits dans `docs/index.html` (`underbody`, constantes `FLUSH`, `OWNTAIL`, `NOSPF`) et `log.md` : deux côtés gardés, échappement modelé et longerons raccourcis repris. Les modèles refaits (`cy`, `gt`, `rr`) apportaient 7 cas de vide sur 48 dans Godot et 3 au web, corrigés par des règles générales :
  - un morceau noir du milieu de la voiture (sortie d'air de `gt`) peut suivre le capot ; l'interdiction ne vise plus que les passages de roue (`_sup_mid`, `hw`) ;
  - un morceau plus proche d'un ouvrant qu'il ne le touche regarde d'abord ses voisins ; l'ouvrant n'est qu'un repli (`_sup_next`, 4e valeur de `fl` ; web : `nx`, `pf`) ;
  - un petit morceau laissé à la caisse sans vraiment la toucher (points chromés de phare de `x4`) suit ce qui le touche, comme ses voisins ;
  - une pièce rigide ne porte plus un morceau plus grand qu'elle, sauf s'il ne tient qu'à elle (panneau d'un mètre de `ct` rattaché à une bavette ; `_sup_big`, `supBig`) ;
  - un feu tenu par son boîtier suit le boîtier, pas l'ouvrant voisin ;
  - un feu fait de plus de deux barrettes a une accroche par barrette ; il casse au-delà de 5 cm d'écart, sans pendre au bout de fils (`_light_rip`, `multi` ; web : `lightRip`, `mlt`) ;
  - web seulement : une pièce rigide décalée de plus de 3 cm d'une de ses accroches emmène aussitôt ce qui y est posé (`anOff`, catadioptre de pare-chocs de `x4`) ; Godot le faisait déjà.
- **Corrections après la fusion de `a37f979`.** Le contrôle refait avec d'autres tirages du hasard a montré des cas que le premier passage ne voyait pas :
  - web : la tôle des modèles à grands triangles (camions, `ml`) est affinée au chargement comme dans Godot (`tess` : arêtes de 35 cm au plus ; tôles fixes comprises, comme la cabine de `tw` ; caisses de camion 50 cm aux bouts, 1 m ailleurs) ; elle se creuse comme ce qui est posé dessus. Godot : caisses de camion à 60 cm, tôles fixes à 35 cm (`_fine`) ;
  - échappement double : une pièce par côté (`partSplit`, `_split_calc`) ;
  - roues jumelées : un moyeu les relie, même pneu arraché (`cornGeo`, `car_corners.gd`) ;
  - rétroviseur : il casse si ses attaches s'écartent de 6 cm (10 cm pour les autres pièces) ; plié, il s'appuie contre la porte (`anRip`, `bendMirror` ; `_an_rip`, `_bend_part`) ;
  - marchepieds : patte entre les deux marches de `ct`, séparées dans le modèle (`_step_link` ; web : `buildV`) ; torsion réduite dans Godot ;
  - un rétroviseur tombe en entier (un morceau de celui de `cy` restait sur la porte) ; l'antenne posée près d'une aile (`jp`) part avec elle ;
  - habillage de porte affiné à 20 cm ; web : longues pièces du compartiment moteur affinées à 35 cm (`engBayGeo`) ;
  - `rr` : haut-parleur des portes arrière, à 9 cm de la garniture dans le modèle même neuf, retiré au chargement (`_merge_hid`, `vGeoJ`).
- **Vitesse de montage.** `_sup_chain` et `supCalc` ne revoient que les morceaux voisins de ceux posés à la passe précédente : résultat identique (empreintes comparées : 6 modèles dans Godot, 8 au web).
- **Équilibrage.** Points de vie, seuils, masses, couples et adhérence non modifiés. `crush_box.gd` : mêmes points de dégâts qu'avant au bruit près (ht 33,0 et 11,0 ; cy 39,8 et 18,1).
- **Tests.**
  - Contrôle du vide en Low sur l'état fusionné : 33 véhicules × 8 chocs × 2 tirages du hasard (528 cas) par version. Godot 0 cas ; web 1 cas (clignotant de 4 cm sur la cabine de `tw`), corrigé par l'affinage des tôles fixes. Les 7 modèles que cet affinage change (`dt`, `ml`, `mv`, `pk`, `rm`, `tw`, `x4`) ont été refaits, 112 cas par version : 0 dans les deux.
  - État final, en plus des essais ci-dessous (faits avant la fusion) : import sans `SCRIPT ERROR` ; `crush_box.gd` OK (ht 33,0 et 11,0 ; cy 39,8 et 18,2) ; deux parties sans affichage de 20 s (Classique au Stade en Low, Nawak en arène 6 en High), 14 et 9 vitres éclatées, sans erreur de script ; captures coin et côté : web `tw`, `tr`, `x4` en Low et `ht`, `cy` en Standard, Godot `tw`, `tr`, `x4` en Low.
  - Godot 4.7 : `--import` sans `SCRIPT ERROR` ; `crush_box.gd` et `wheel_damage.gd` OK, `roof_crush.gd` sans erreur ; trois parties sans affichage (Classique au Stade, Fury et Nawak, 20 à 25 s) sans erreur de script, 12 à 23 vitres éclatées par partie. Captures `damage_test` : `cy` et `jp` en Low, `ht` et `cy` en Standard. Vue cockpit : `ht` et `cy` en Low.
  - Web, Chromium en rendu logiciel, sans erreur de page : `web_test.js` sur `ht`, `jp` en Low et `ht`, `cy` en Standard ; vue cockpit sur `ht`, `g1`, `jp` en Low et `ht`, `wg` en Standard. Appels de dessin en Standard : 102 à 145, contre 96 à 142 sur `main`.
  - Premier montage d'un modèle en Low, mêmes machines : Godot `ct` 25,6 s → 5,4 s, `tw` 8,3 → 4,1 s, `ht` 0,54 → 0,86 s, `jp` 0,63 → 1,07 s. Web `ct` 161 → 585 ms, `dp` 154 → 855 ms, `ht` 57 → 136 ms, découpé en tranches dans le menu. Voitures suivantes du même modèle : inchangées. Après affinage de la tôle, web : `ct` 725 ms, `tw` 528, `tr` 536, `ht` 102.
- **Limites.** FPS non mesurés ; High, xHigh et appareils réels non essayés. Le contrôle du vide porte sur 8 chocs types, pas sur toutes les combinaisons possibles.
- **Constaté, non traité (déjà sur `main`).** Web, vue cockpit : la tôle bouche le pare-brise de `jp`, même voiture neuve (vu aussi sur l'ancien `cy`, non revu depuis sa refonte) ; la doublure intérieure de tôle ne suit pas les bosses.
- **Prochaine action.** Essai du propriétaire, en particulier sur iPhone.

## 22 décembre 2026 — Fusée (rc) · Cinquième passe sur le plan coté : caisse par cage, optiques, vitrages, roues, rendu en jeu

Claude Code · `claude/fusee-911-passe5-1797885974` · départ demandé [eeacba6](https://github.com/aqmtsoudage/Destruction-Fury/commit/eeacba6), branche avancée sur `main` [a37f979](https://github.com/aqmtsoudage/Destruction-Fury/commit/a37f979) avant le premier commit · Web et Godot · PR brouillon, pas de fusion sans accord du propriétaire

- **Mission.** Refaire `rc` (« Fusée », affiché « Comette 611 ») d'après la 911 Carrera coupé 992.1 (2019-2023), sans écart évitable, chaque écart restant expliqué par une mesure. Un seul véhicule. PR ouvertes le 22/12 : #120, #121, #122, #125 à #128, #144 ; aucune ne touche `rc`. PR de cette mission : [#157](https://github.com/aqmtsoudage/Destruction-Fury/pull/157), brouillon ; premier commit e5e2505, le lissage des reflets et les pneus sans texte viennent dans le commit suivant. Ce journal commence le 18/12 : il ne contient pas les entrées « Fusée » des 15 et 16/12 ; l'historique a été relu dans les commits 161130d, cf128e5, 7519cde, f77b3ee, cc61168, 1ba1a35 et a19dd1e.
- **Avant (eeacba6).** Caisse en sections lofées : capot trop bas de 8 cm au centre (plan de profil : z 0,884 à x 1,0 ; 0,842 à x 1,3), épaules trop hautes de 2 à 8 cm, plis d'aile absents, reflets froissés au-dessus des feux, phares à 39 mm du trait de profil, optique simplifiée, rétroviseurs et montants à 7-14 mm, jantes à branches en Y, étriers en boîtes rouges.

### Sources
- **Plan coté** (priorité) : dimensions.com, « Porsche 911 Carrera (992) », SVG retéléchargé et recalé sur 4,519 × 1,852 × 1,298 m et l'empattement de 2,450 m. 300 traits recensés (profil 156, face 41, arrière 48, dessus 55), Douglas-Peucker 0,4 mm.
- **Cotes** : [ultimatespecs](https://www.ultimatespecs.com/car-specs/Porsche/117710/Porsche-911-Coupe-(9921-Series)-Carrera.html) et [Wikipedia](https://en.wikipedia.org/wiki/Porsche_992) concordent avec les cotes demandées. carfolio (403), salle de presse Porsche (404) et auto-data (fiche d'une autre version) n'ont pas pu servir. Largeur avec rétroviseurs non retrouvée sur ces pages ; 2,024 m vient de la demande, le modèle fait 2,010 m comme la vue de face du plan (2,023 m sur la vue de dessus).
- **Photos** (Wikimedia Commons, licences relues sur la page du fichier, jamais commitées) : [Bretwa, 21/11/2025](https://commons.wikimedia.org/wiki/File:Porsche_911_Carrera_S_(992)_-_2025-11-21.jpg), CC0 1.0 ; [M 93, face](https://commons.wikimedia.org/wiki/File:Porsche_911_(992)_–_f_19042021.jpg) et [arrière](https://commons.wikimedia.org/wiki/File:Porsche_911_(992)_–_h_19042021.jpg), 19/04/2021, CC BY-SA 3.0 de ; [KarleHorn, phare, 16/03/2019](https://commons.wikimedia.org/wiki/File:P992_LED_Scheinwerfer.JPG), CC BY 3.0 ; [Alexandre Prevot, 08/08/2025](https://commons.wikimedia.org/wiki/File:Porsche_992_Carrera_(2).jpg), CC BY-SA 4.0. Cette dernière est une 992.2 et celle de Bretwa une Carrera S : utilisées pour la caisse et les vitrages seulement. Référence des jantes à dix branches, des étriers noirs et du bouclier : la Carrera de base de M 93.

### Changements
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**
  - `cc_topo`, `cc_subdiv`, `cc_limit`, `cage_quads`, `cage_body` (nouvelles) et table `CAGE` : la caisse est une surface de subdivision ajustée sur les traits du plan (1 niveau en Standard, 2 en xHigh, sommets sur la surface limite). Plis du plan en arêtes vives : hanche #41/#49, épaule #153, joints d'aile #39/#47 et #155, nervures de capot #46/#54. Active pour `rc` seulement.
  - `vplaque`, `Ovale`, `nappe`, `ouvre`, `panneau`, `parois`, `barre`, `ruban`, `retro`, `joint3`, `perce_phare`, `peau_garde`, `peau_n`, `peau_rendu` et leurs aides (nouvelles) : pièces au contour exact du plan, vraies ouvertures (phares, calandre, sorties d'échappement), reflets lus sur la tôle entière avant découpe.
  - `rc_x` réécrite : phares ouverts avec verre bombé, projecteur décentré et feu de jour ; calandre à trois ouvertures ; vitrages, lunette, grille à lamelles et feu stop à deux barres ; feux arrière d'un seul bandeau ; pare-chocs arrière, évents, deux sorties ovales ; clignotants d'aile fumés ; rétroviseurs relevés sur les trois vues, pied rattaché au rétroviseur (`mirp`).
  - `rim_rc` : dix branches doubles alignées sur le plan, disque percé, étrier noir à deux pièces sans lettrage. `lamp3d` : la branche haute du trait de profil #26 est la crête du verre bombé, pas le bord du phare (27 mm d'écart, confirmé par la photo M 93).
  - `vide_sous`, `panneaux_jeu`, `releve_jeu`, `plaque_verre` (nouvelles, `rc` seulement) : le jeu recoupe capot, portes et ailes 12 mm au-dessus de la caisse et rend le verre fixe opaque. Sans correction : phares noirs, peinture à travers la vitre latérale, joints, poignée et clignotants cachés. La tôle est coupée au contour des pièces noires, les pièces posées sont relevées de 9,9 mm et l'optique est placée sur le verre. `FLUSH` n'a pas été étendu à `rc` : ses fichiers sont hors du périmètre demandé. `JEU=1` montre ces adaptations dans Blender ; les mesures sur le plan sont faites sans elles.
  - `pneu_sans_texte` (nouvelle, appelée par `rc_x` hors export) : efface en mémoire la bande de lettrage de la texture commune de pneu dans les rendus Blender ; `docs/tex/tire_*.jpg` inchangés.
  - `export` : `pivots` fige les pivots des pièces détachables aux valeurs d'avant. `_ytri` : options `plus`, `vif`, `trous`, inactives par défaut.
- **Paquets** `docs/veh/{std,xq}/rc.dfv.gz`, [rc.glb](assets/vehicles/rc.glb), [xq/rc.glb](assets/vehicles/xq/rc.glb), lignes `rc` de [vehicles_meta.gd](assets/vehicles/vehicles_meta.gd) : régénérés, aucun retouché à la main. Silhouette de carte dans [docs/index.html](docs/index.html) et [silhouettes.gd](scripts/ui/silhouettes.gd). Référence chiffrée « Fusée » du module Recouvrement mise à jour. `index.json` inchangés.
- **Équilibre inchangé** : points de vie, masse, couples, adhérence, `GAME`, `RK`, `EXH`, `REAL`, `TYPES`, facteur 1,38. Aucune cote de jeu à modifier.

### Mesures
- **IoU des silhouettes** (profil / face / arrière / dessus) :

| | Avant | Après |
|---|---|---|
| Standard, plan recalé | 0,9859 / 0,9814 / 0,9814 / 0,9909 | **0,9917 / 0,9914 / 0,9913 / 0,9952** |
| xHigh, plan recalé | 0,9855 / 0,9817 / 0,9817 / 0,9928 | **0,9919 / 0,9915 / 0,9915 / 0,9956** |
| Standard, plan brut | 0,9775 / 0,9815 / 0,9815 / 0,9746 | 0,9772 / 0,9887 / 0,9887 / 0,9754 |
| xHigh, plan brut | 0,9768 / 0,9815 / 0,9815 / 0,9767 | 0,9775 / 0,9892 / 0,9892 / 0,9756 |

  Recalage : largeur 1,852 m (la passe 4 utilisait 1,869 m ; sur cet ancien recalage : avant 0,9859 / 0,9880 / 0,9881 / 0,9940, après 0,9917 / 0,9910 / 0,9910 / 0,9865). Plan brut : 4,554 m de long et 1,304 m de haut, contre 4,519 et 1,298 officiels ; porte-à-faux officiel conservé. Face et arrière du plan ont la même silhouette (IoU 0,9997) : pas de plafond conjoint.
- **Traits intérieurs** (800 px/m) : sur les 109 traits de la passe 4 (108 repris), moyenne 7,1 → **2,8 mm**, médiane **1,93 mm** en Standard et 1,94 en xHigh, **107 sous 10 mm (99,1 %)**, 55 sous 2 mm. Inventaire élargi à 286 traits, roues recalées sur la roue du jeu : médiane 2,61 mm en Standard et 2,64 en xHigh (**au-dessus de l'objectif de 2 mm**), 95,5 % sous 10 mm ; par points de mesure, médiane 1,25 mm, moyenne 3,34 mm, 95 % sous 10 mm.
- **Par pièce** (moyenne par points, mm, Standard / xHigh) : phares 1,86 / 1,91 ; calandre et entrées d'air 2,87 / 2,86 ; pare-chocs avant 3,00 / 2,98 ; pare-chocs arrière 1,86 / 1,85 ; échappements 1,91 / 1,91 ; jupes 0,97 / 0,96 ; feux arrière 2,82 / 2,84 ; clignotants 2,39 / 2,21 ; poignées 2,28 ; joints 2,76 / 2,74. **Au-dessus de 3 mm** : pare-brise 3,49 / 3,70 ; vitres latérales 3,42 / 3,52 ; lunette, grille moteur et feu stop 4,09 / 3,96 ; rétroviseurs 3,07 / 3,01 ; roues 3,52 / 3,47 ; plis 4,17 / 4,13 ; pneus vus de face 5,91.
- **Causes mesurées de ces dépassements** (plan contradictoire entre vues, partagé en deux) :
  - pare-brise : verre à z 0,895 en face contre 0,881 au profil au même point (14 mm), haut 6 mm, bordure noire 7 mm, baie 6 mm (#0, #1, face #0) ;
  - lunette : bas à z 1,026 vu de dos contre 1,036 au profil (10 mm), haut 6 mm, contour noir 12 mm, couvercle moteur 8 mm (#7, dessus #4) ; barres du feu stop à ±54 mm de dos et ±46 mm de dessus ; petits arcs de profil #39 à #42 : 8 à 13 mm. Ces pièces passent de 3,1 à 4,2 mm sur les traits déjà suivis en passe 4, car le profil est maintenant respecté ;
  - vitre latérale : pointe avant à y 0,742 et x 0,555-0,589 de dessus, y 0,803 en face, x 0,493-0,540 au profil (#3) ; retenue à x 0,546. Traits face #12/#23 à 17 mm, dessus #15/#27 à 8-10 mm ;
  - rétroviseurs : bout à 1,002 m en face et 1,009 m de dessus ; miroir #23/#37 à 6,7 mm ;
  - roues : rayon 0,355 m et jante à 78 % imposés par le jeu, jante avant 7,6 % plus grande que le plan, centre 15,6 mm plus haut ; bruts 4,20 mm de médiane, 84 % sous 10 mm. Haut d'arche avant 11 mm au-dessus du plan pour la même raison ;
  - pneus de face : voies officielles et pneus visuels gardés, bord 7,5 mm en dehors du plan recalé en largeur.
- **Autres traits au-dessus de 4 mm** : #153 à 24,7 mm (sous 3 mm de x −1,90 à −1,21 ; vu de dessus le pli s'arrête à x −1,11, de profil il continue jusqu'à −0,91) ; arrière #2 à 22,2 (dessous plat, hors de vue) ; dessus #0/#6 à 19 (bout du joint de porte caché sous la vitre, contredit par le profil #13) ; #21 à 10,2 (25 mm d'écart avec la face #19) ; nervures de face #35/#38 à 8,3 (y 0,258-0,316 contre 0,252-0,331 de dessus) ; #33, #32, #36, #35 à 9,5 / 5,5 / 6,2 / 5,0 (14 mm entre profil et dos) ; #152 6,5 ; #154 5,6 ; dessus #40/#48 6,0 ; #2 5,5 (18 mm avec l'arrière #5) ; #43/#51 7,5 / 6,7 ; #33 4,9 ; #41/#49/#42/#50 4,7 ; #47 5,4 ; #39 5,1 (joints tracés depuis le profil et le dos, relus de dessus : 1 à 1,6 mm de plus qu'avant le lissage de l'aile) ; #9 4,2 ; #4 4,3 ; arrière #3 5,4 ; profil #4 5,5 ; #144 4,5 ; face #19/#30 4,4 / 4,2 et #15/#26 4,2 / 4,3. Joint aile / bouclier #16 : 11,6 → 3,9 mm, dessus #51 : 6,7 mm, compromis sans déformer la caisse.
- **Traits écartés (14)** : écusson de marque (face #34, dessus #38) ; dessous plat (arrière #1, profil #28 à #31) ; fond d'échappement vu par la tranche (profil #34) ; traits de reflet sans arête sur les photos (arrière #41, dessus #44/#52, profil #145) ; trait intérieur de phare contredit par la face et le profil jusqu'à 55 mm (dessus #45/#53).
- **Contrôle croisé sur photo** (M 93, caméra reconstituée, 1 px ≈ 2,3 mm, médianes) : phare proche 1,6 px, phare opposé 2,8, joint de capot 4,6 et bord avant 0,7, pare-brise 1,5, vitre latérale 3,3, joints de porte 0,9 et 3,4. Capteurs de stationnement et trappe à carburant : vus sur photo, absents du plan, modélisés. Le tracé de la trappe débordait sur le capot : il suit maintenant l'aile.
- **Zébrures** : la planche montrait encore des bandes ondulées au-dessus des deux arches. Cage lissée hors ligne à variation de courbure minimale (ondes de moins de 24 cm, flancs, ailes et poupe, plis vifs tenus) : peau déplacée de 0,59 mm en moyenne, 3,9 mm au plus, 1,8 mm au plus sur les silhouettes ; IoU inchangés à 0,0001 près. Bandes maintenant régulières sur ailes, épaules, capot et toit. Ruptures restantes : les nervures de capot du plan et un nœud d'environ 6 cm au pied du montant A (x 0,60-0,66, y 0,66-0,75), où finit le pli de base du pare-brise ; un lissage local de 8 mm ne l'efface pas et écarterait le montant du plan.
- **Triangles** : Standard 97 741 → **39 036**, xHigh 322 213 → **87 447** ; 55 → 54 groupes. Poids : rc.glb 3,06 → 1,51 Mo, xq/rc.glb 10,18 → 2,84 Mo, std 688 → 319 Ko, xq 2 069 → 649 Ko.

### Vérifications
- `CHECKW=1` : `WHEELCLASH rc 0` en Standard et en xHigh. Pièces détachables `bumpF`, `bumpR`, `exh`, `grille`, `mirL`, `mirR` présentes, mêmes noms et mêmes pivots. Groupes disparus : `int paint`, `bumpR bumpblk`, `creaserc`, `drlring`, `lampfl`, `lampref`, `projrc` (remplacés par `pianob`, `drl`, `tlclear`). `static__static__glass` conservé.
- **Autres véhicules** : 32 véhicules reconstruits avec le script de `main` et celui de la branche, Standard et xHigh, géométrie identique pour chaque pièce ; `sha256` identiques pour tous les paquets et .glb hors `rc` ; seul le bloc `rc` de `vehicles_meta.gd` change. Conflits de fusion dans `build` et `export` résolus en gardant les deux côtés (`shell` et `nlis` de `sp`, cage et `pivots` de `rc`) ; géométrie de `rc` identique avant et après.
- `python3 tools/test_dfv_packages.py` : 33 + 33 validés. `node tools/test_web_vehicle_packages.js` : 4 cas OK.
- **Jeu web** (Chromium, rendu logiciel, Stade) : `rc` neuf en Standard et xHigh, aucune erreur de page ; optiques, vitres, joints et poignée visibles, aucune peinture devant une vitre (138 000 rayons par qualité). `tools/damage_test/web_test.js` : `avant`, `arriere`, `cote`, `coin`, `pc`, `arrach` OK en Standard et en xHigh. `phare` s'arrête sur `reading 'm'` : le banc cherche un phare détachable et `rc` n'a pas de groupe `light`, ni avant ni après ce travail.
- **Cockpit** : réplique Python des quatre contrôles `rc` de `cockpit_fit.gd` : OK dans les deux qualités (ouverture 223 rangées, aucun fragment hors baie, contre 1 118 px avant). **`cockpit_fit.gd` et `cockpit_match.gd` non lancés : Godot absent, non vérifié.**

### Limites et reprise
- Non vérifié : rendu Godot, fluidité et mémoire sur appareil réel.
- `docs/tex/rim_rc.jpg` (jantes du jeu) et `docs/tex/tire_a.jpg` (pneu commun, lettrage fictif sans marque) sont hors du périmètre de fichiers : inchangés. En jeu, les jantes gardent donc l'ancien dessin ; le lettrage des pneus ne se lit pas sur les vues contrôlées.
- Petite encoche sombre de 2 à 3 cm au bord droit de la baie d'essuie-glace en jeu, visible en gros plan.
- Essais à ne pas répéter : lissage direct des nœuds de cage à peau verticale (182 replis) ; relèvement sommet par sommet des clignotants (contour déchiré).
- **Prochaine action** : contrôle en jeu par le propriétaire, puis décision de fusion ; lancer les deux scripts de cockpit sur une machine avec Godot.

## 22 décembre 2026 — Fusée (rc) · Contrôle en jeu après la cinquième passe : panneaux au ras, jours fermés, échappement générique retiré

Claude Code · `claude/fusee-911-passe5-1797885974` · base `7fd82fb` (main `a37f979`) · web et Godot, `rc` seulement · suite de « Fusée (rc) · Cinquième passe », complète « Même défaut que le Cayenne » (`rd`, `rv`, `sp`)

- **Demande du propriétaire.** Vérifier que `rc` n'a pas en jeu les défauts de tôle et de vitre du Cayenne, puis PR et fusion si tout est bon.
- **Avant (`7fd82fb`), vu dans le moteur web.** Vitres et phares propres, mais :
  - tube d'échappement générique sous l'arrière, mécanique générique visible sous les bas de caisse ;
  - capot, portes et ailes posés 12 mm au-dessus : reflets en escalier sur l'aile et le bouclier, bandes de livrée décalées au bord du capot et du coffre, joints interrompus sur l'aile ;
  - feu latéral plié dans le passage de roue ; rond du numéro percé par le toit ; coques de rétroviseur froissées en Standard, pointe noire au bout ; facettes au pied du montant en Standard ;
  - fentes sous les pièces plaquées (baie d'essuie-glace, triangle de vitre, phares, lunette) par lesquelles on voyait à travers la voiture : 797 rayons sur 674 601 en Standard, 707 en xHigh.
- **[docs/index.html](docs/index.html)**, **[car_damage.gd](scripts/vehicle/car_damage.gd)** (`FLUSH`), **[vehicle_types.gd](scripts/data/vehicle_types.gd)** : `rc` ajouté à `FLUSH`, `xo` et `ub` .2 dans sa fiche. Mécanismes communs déjà utilisés par `rd`, `rv` et `sp`. Ces fichiers étaient hors du périmètre de la cinquième passe : l'échappement générique et le décalage des panneaux viennent du jeu, pas du modèle. Équilibre inchangé.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)** :
  - `panneaux_jeu` et `releve_jeu` retirées : elles compensaient les 12 mm, inutiles avec `FLUSH`.
  - `rebord` (nouvelle) : les cadres de vitre, la baie d'essuie-glace et le verre de phare reçoivent un bord de 9 à 12 mm vers l'intérieur. Verres exclus : leur bord ajoutait des fragments à la baie calculée par la vue cockpit.
  - `retro` : sections du pied à abscisse curviligne, même finesse en Standard et xHigh, bout de coque en couleur caisse, normales lissées (couche `cn`), forme relevée inchangée. Essai à ne pas répéter : lisser la géométrie de la coque la déforme jusqu'à 51 mm.
  - `rc_x` : feu latéral arrêté au bord du passage de roue, pointe du triangle raccourcie. `export` : normales de la tôle entière exportées (clé `nm`, comme `sp`) quand `peau` existe, `roofu` de `rc` au sommet du pavillon.
- **Paquets `rc`** std et xHigh, deux .glb et bloc `rc` de `vehicles_meta.gd` régénérés. Triangles 39 036 → 42 756 en Standard, 87 447 → 91 067 en xHigh. Poids : rc.glb 1,66 Mo, xq/rc.glb 3,00 Mo, std 375 Ko, xq 748 Ko.
- **Tests.**
  - Moteur web (Chromium, rendu logiciel, Stade, livrée à bandes) : Low, Standard, High et xHigh, 12 vues finales par qualité, des deux côtés, 0 erreur de page. Vitres, phares, joints, bandes, feux et échappement nets.
  - Rayons traversants : 797 → 52 en Standard, 707 → 39 en xHigh (128 pour `sp`), épars, surtout au-dessus du bandeau de feux. Peinture devant une vitre ou la plaque : 0 rayon.
  - Chocs `avant`, `arriere`, `cote`, `coin`, `pc`, `arrach` : OK en Standard et xHigh. Après un choc latéral fort, petits jours entre le verre et son cadre, déjà présents avant.
  - `CHECKW=1` : `WHEELCLASH rc 0` dans les deux qualités. `test_dfv_packages.py` : 33 + 33. `test_web_vehicle_packages.js` : 4 cas OK. Mêmes groupes et mêmes pivots.
  - Recouvrement conservé : IoU recalé .9917 / .9914 / .9914 / .9952 en Standard, .9919 / .9915 / .9915 / .9956 en xHigh ; traits de la passe 4 : médiane 1,93 mm, 107 sur 108 sous 10 mm.
  - Réplique Python de `cockpit_fit.gd` : OK dans les deux qualités, aucun fragment hors baie.
  - Autres véhicules : `sha256` identiques pour tous les paquets et .glb hors `rc`, seul le bloc `rc` de `vehicles_meta.gd` change. 32 véhicules reconstruits avec le script de `main` et celui de la branche : 0 pièce différente en xHigh, aucune différence due à la branche en Standard (la caisse de `gt` y varie d'elle-même entre deux exécutions du script de `main`).
- **Limites.** Godot absent : `FLUSH`, `xo`, `ub`, normales et cockpit **non vérifiés** dans Godot. FPS et mémoire sur appareil réel non mesurés. Le Cayenne n'est pas concerné par cette entrée.
- **Fusion.** Autorisée par le propriétaire le 22 décembre 2026, une fois ce contrôle bon.
- **Prochaine action.** Lancer `cockpit_fit.gd` et `cockpit_match.gd` et regarder `rc` sur une machine avec Godot.

## 22 décembre 2026 — Bunker (`ml`) : caisse du G 63 en surface continue

Claude Code · `claude/amazing-galileo-30lqro` · base `d9a938f` · modèle 3D web et Godot, même paquet ; suite de l'entrée Puce (`ht`), même méthode

- **Avant.** Caisse issue d'un loft adouci, arêtes molles, lignes du plan posées en rubans (23 560 triangles `dark` en Standard), boucliers presque vides, jante à dents irrégulières.
- **`tools/blender/blend_cars.py`, `MlPol`, `MlBase`, `MlSkin`, `MlBump`** — Caisse et deux boucliers définis par les contours relevés sur le plan coté (Getoutlines, AMG G 63 2018) : capot à plateau, blocs de phare en biais, élargisseurs, toit, arrière en deux plans.
- **`hullfix_ml`, `ml_shell`, `ml_band`, `ml_star`, `ml_x`, `ML_C`** — Vraies découpes (vitrages, calandre, phares, feux, prises d'air, poignée arrière) et pièces posées aux coordonnées du plan. Boucliers détachables avec leurs grilles, montants satinés, plaque et catadioptres. Emblèmes : dessin maison, demandé par le propriétaire. Formes des rétroviseurs conservées. Ancien `ml_x` et courbes `PLCC['ml']` retirés.
- **`rim_ml_win`, `rim_ml`** — Dix branches droites, moyeu à cinq vis et cache à étoile, d'après le plan.
- **Outils communs, `ht_net`, `HtKit`, `ht_body`** — Limites, portées, passages de roue et budget de triangles lus sur la surface. Nouveaux `ht_ridge`, `ht_flip`, `ht_axis`, `ht_corner`, actifs si `sharp`/`corner` : sommets calés sur les arêtes, diagonales alignées, pli continu au plan de symétrie, normales nettes. Ondulation d'un millimètre pendant la simplification pour obtenir des triangles réguliers. `HtKit.patch` : bord rabattu sur le vrai contour du maillage.
- **Paquets et `.glb` `ml`, `vehicles_meta.gd`** — Régénérés pour `ml` seul. Masse, moteur, roues, voies et équilibrage inchangés.
- **Mesures.** Triangles : 46 008 → 52 006 en Standard, 173 756 → 146 664 en xHigh. WHEELCLASH 0/0. Paquet web : 394 → 455 Ko en Standard, 1 202 → 1 186 Ko en xHigh. Recouvrement avec le plan : profil 0,9851, dessus 0,9946, face 0,9833, dos 0,9821 ; caisse seule au-dessus de z 0,45 : profil 0,992, face 0,989, dos 0,988. Plan recalé de 2,5 mm au plus ; creux non fermés des pneus comblés sur ses vues de face et de dos.
- **Tests.** `test_dfv_packages.py` : 33 + 33 validés. `test_web_vehicle_packages.js` : quatre profils corrects. Web Low et xHigh, Godot 4.7 Compatibility Low : voiture neuve, chocs avant, arrière et latéral sans erreur de script. Export de `ht` avec l'ancien et le nouveau script : même taille et mêmes métadonnées ; les octets varient aussi entre deux passes de l'ancien script. Paquet `ht` non régénéré.
- **Limites.** Face et dos restent sous 0,985 avec les pneus : rayon et largeur du jeu gardés, pneus écrasés au sol et tracé légèrement asymétrique sur le plan. Pendant la mise au point, un choc latéral web Low a montré des débris en longues lanières, non revus ensuite. Ni FPS, ni appareil réel, ni rendu Godot Mobile mesurés.

## 22 décembre 2026 — Puce (`ht`) et Bunker (`ml`) · Contrôle en jeu : tôles, vitres et trous

Claude Code · `claude/amazing-galileo-30lqro` · base `13ee917` + main `6c368c5` · web et Godot · suite de « Bunker (`ml`) : caisse du G 63 en surface continue » et de l'entrée Puce (`ht`), même contrôle que « Fusée (rc) · Contrôle en jeu »

- **Demande du propriétaire.** Vérifier que la Golf et le G 63 n'ont pas en jeu les défauts de tôle et de vitre du Cayenne, puis PR et fusion si tout est bon.
- **Avant, vu dans le moteur web.**
  - `ht` : haut des phares mangé, joints de capot et de porte en pointillé, baguette à moitié noyée, tube d'échappement générique, mécanique générique sous les bas de caisse, jours au-dessus des phares, des feux et des sorties.
  - `ml` : bord arrière du capot en dents, joints, charnières et insigne de capot cachés, même tube générique, jours aux vitres de custode et aux feux.
  - Les deux : glace de rétroviseur plate qui perçait la coque, pied de rétroviseur absent en Standard.
  - Choc latéral : dents au bas des vitres. La vitre était coupée triangle par triangle et les triangles posés sur la porte partaient avec elle. Défaut commun, vu aussi sur `cy` et `rc`.
- **`docs/index.html`** — `FLUSH` : `ht`, `ml`. `TYPES` : `xo` pour les deux, `ub` .15 pour `ht`. `supCalc` : une vitre fixe (`static`, matériau `glass`) reste entière ; elle ne suit un ouvrant que si au moins la moitié de ses sommets y tiennent. **Vaut pour tous les véhicules.**
- **`scripts/vehicle/car_damage.gd`** — `FLUSH` et `_sup_build` : mêmes changements. **`scripts/data/vehicle_types.gd`** — `xo`, `ub` comme sur le web.
- **`tools/blender/blend_cars.py`**
  - `mirror_glace` (nouvelle) : glace qui suit l'arrière de la coque ; pied exporté dans le groupe du rétroviseur (`mir`).
  - `ht_x` : fonds noirs derrière phares, feux et sorties ; joint latéral du bouclier arrière posé sur le pli. `HtSkin.__call__` : raccord du bouclier arrière adouci.
  - `ml_x` : fonds noirs derrière custodes et feux.
- **Paquets, `.glb` et blocs `ht`, `ml` de `vehicles_meta.gd`** régénérés. Triangles : `ht` 37 920 → 38 354 en Standard, 96 138 → 96 758 en xHigh ; `ml` 52 006 → 52 570 et 146 664 → 147 836. Masse, moteur, roues et équilibrage inchangés.
- **Tests.**
  - Moteur web (Chromium, rendu logiciel, Stade), version finale : voiture neuve, 12 vues en Standard et xHigh, 0 erreur ; vitres, phares, joints, feux, rétroviseurs et échappements nets. Low et High vus avant les dernières retouches de rétroviseur et de bouclier.
  - Chocs web avec les vitres entières : `cote` en Low, Standard et xHigh ; `avant`, `arriere`, `coin`, `pc`, `arrach` en Standard. Plus de dents. Les mêmes chocs, sans `pc` et avec `retro`, étaient passés sans erreur en Low, Standard et xHigh juste avant ce dernier changement.
  - Autres véhicules, choc `cote` web : 31 sans erreur ; `cy` et `rc` n'ont plus de dents.
  - Godot 4.7, Compatibility, rendu logiciel : `ht` et `ml` neufs, `avant`, `arriere`, `cote` en Standard, `cote` en xHigh, `ht` `cote` en Low ; `cy`, `rc`, `bs` `cote` en Standard. Aucune erreur de script pendant ces essais.
  - Rayons traversants (Standard/xHigh) : `ht` 928/887 → 114/98, `ml` 550/516 → 74/60, restes épars en bord de silhouette, sous l'échappement et par les passages de roue.
  - Recouvrement avec le plan : `ht` profil .9872, face .9861, dos .9850, dessus .9853 ; `ml` dos .9820, dessus .9946, face caisse seule .9894.
  - `WHEELCLASH` 0 partout. `test_dfv_packages.py` : 33 + 33. `test_web_vehicle_packages.js` : 4 cas OK. Paquets et `.glb` des autres véhicules identiques à `main`.
- **Limites.** FPS, mémoire, appareil réel et rendu Godot Mobile non mesurés. Vu sans y toucher : sur `dt`, `ji`, `ra`, `tg`, `x3`, `mu` et `sd`, la tôle froissée passe devant les vitres après un fort choc latéral, à l'identique sur `main`.
- **Fusion.** Autorisée par le propriétaire le 22 décembre 2026, une fois ce contrôle bon.

## 22 décembre 2026 — Capot · Le compartiment moteur reste dans la carrosserie, ouverture complète quand le capot part (web et Godot)

Claude Code · `claude/capot-moteur-1797924320` · base `6c368c5` (main) · web et Godot, code commun à tous les véhicules à moteur sous capot · suite de « Dragon (gt) · contrôle en jeu » (défaut signalé, non traité)

- **Demande du propriétaire.** Traiter le capot : quand il part seul, des plaques du compartiment moteur dépassent du bouclier avant.
- **Avant (`6c368c5`).**
  - Le compartiment (`engBayGeo` du web, `EngineBay.build` de Godot) était une boîte à parois droites, aussi large que l'arrière du capot, jusqu'au bord avant. Rien ne le limitait à la caisse : il sortait du nez là où elle se resserre, et le radiateur passait devant la calandre (`gt`, `sd`). 26 véhicules ont un moteur sous capot ; 24 montraient le moteur de face, 25 de trois quarts.
  - Web seulement : dans `dropPanel`, la tôle sous le capot était abaissée de 20 cm avant d'être percée, or la zone à percer se teste sur sa hauteur. Capot arraché sans s'être ouvert avant : trou partiel, bord dentelé, radiateur au travers de la tôle.
- **[docs/index.html](docs/index.html)** :
  - `bayShell` (nouvelle) : relève une fois par modèle l'enveloppe de l'avant sur les surfaces fixes (tôles, garnitures, verres, feux, pièces rigides ; ni ouvrants, ni habitacle) en cases de 3 cm : demi-largeur à (y, z) et avancée de la façade à (x, y). Marge de 3 cm.
  - `engBayGeo` : parois et plancher en anneaux tous les 15 cm à la largeur de la caisse, arrêtés où le nez se referme ; plancher relevé si le bas du bouclier le découvre ; radiateur derrière la façade, relevé ou rétréci au besoin ; batterie, tourelles et cloison ramenées à l'intérieur. Formes du moteur inchangées.
  - `engBay` : devient un générateur (`yield*` dans `buildV`), pour rester découpé en tranches pendant le chargement.
  - `dropPanel` : capot, tôle percée avant d'être abaissée.
- **[scripts/vehicle/engine_bay.gd](scripts/vehicle/engine_bay.gd)** : classe `Shell` (même relevé), `_walls`, `_qd`, `floor_y` ; `build` reçoit l'enveloppe. Moteur arrière (autocar) : sans enveloppe, maillage identique avant et après (mêmes sommets, comparés par surface).
- **[scripts/vehicle/car_damage.gd](scripts/vehicle/car_damage.gd)** : `_engine_shell` (nouvelle), `_setup_engine` reçoit les tôles et les pièces fixes. Le trou du capot y était déjà complet.
- Aucun modèle, paquet ni réglage d'équilibre modifié.
- **Mesure.** Moteur affiché en magenta, capot fermé, 640 × 400, pixels visibles. Total des 26 véhicules, web, Standard :

  | Vue | Avant | Après | Véhicules touchés après |
  |---|---|---|---|
  | face | 48 581 | 688 | `x4` (640), `ht` (48) |
  | trois quarts gauche | 87 916 | 425 | `x4`, `ht`, `jp` |
  | dessus | 14 490 | 0 | aucun |
  | au ras du sol | 85 653 | 1 442 | dessous du plancher (`cp`, `sp`, `mu`, `pk`, `jp`, `ht`) |
  | profil | 173 560 | 3 887 | par les passages de roue |

  Dragon : 6 923 → 0 de face, 8 590 → 0 de trois quarts. Restes : radiateur derrière l'entrée d'air ouverte du `x4`, fond sombre dans le jour autour des phares du `ht`, paroi vue au-dessus du pare-chocs du `jp`.
- **Tests.**
  - Web, Chromium, rendu logiciel : même mesure sur les 26 véhicules en Low, Standard, High et xHigh, 0 erreur de page. Dragon en Low : 26 et 56 pixels, au fond des prises d'air. Vrai jeu, capot arraché puis choc avant : `gt`, `cp`, `cy` en Standard, `gt`, `rv` en xHigh. `web_test.js` (`avant`, `coin`, `gros`, `arrach`) : `gt`, `cy`, `jp` en Low et xHigh, comparé à `main` en Low.
  - Godot 4.7, OpenGL logiciel (llvmpipe), copie temporaire du projet : même mesure, 26 véhicules en Standard, 0 `SCRIPT ERROR`. Dragon : 6 948 → 0 de face, 8 557 → 0 de trois quarts. `gt`, `cy`, `jp` en Low et `gt`, `rv`, `jp` en xHigh : mêmes valeurs que le web à quelques pixels près. `damage_test.tscn` (`avant`, `coin`, `gros`, `arrach`, `vide`) : `gt`, `cy`, `jp` en Low et xHigh, `VIDE` 0 morceau partout, 0 erreur de script.
  - `node --check` : OK. `test_dfv_packages.py` : 33 + 33. `test_web_vehicle_packages.js` : 4 cas OK.
  - Après fusion de `main` (`d3f8c07`, `ht` et `ml` refaits) : `ht`, `ml`, `gt` remesurés sur le web en Low, Standard et xHigh, 0 pixel de face pour `ht` et `ml` ; le jour autour des phares du `ht` a disparu avec son nouveau modèle.
- **Coût.** Une fois par modèle, au chargement. Web : 3 à 17 ms en Standard, 10 à 47 ms en xHigh, découpés en tranches. Godot : 68 à 213 ms en Standard sur cette machine sans carte graphique, contre 505 à 1 334 ms pour le calcul des supports (`_sup_build`) fait au même moment. Appels de dessin inchangés (un par matériau).
- **Limites.** Fluidité non mesurée sur une vraie carte graphique. Le cas `vide` de `web_test.js` plante, à l'identique sur `main` (pas de vue définie pour ce choc). En Low, Standard et High, les pneus traversent encore les parois du compartiment sur les modèles sans passage de roue intérieur, comme avant.
- **Prochaine action.** Aucune.

## 22 décembre 2026 — Dégâts : roue arrachée avec son disque, moyeu qui racle, châssis qui plie au gros choc de côté

Claude Code · `claude/charming-rubin-53hq4w` · base `b6bbe46` (fusion de `main` `6c368c5`) · web et Godot · aspect seulement · suite de « rien dans le vide… transmission visible aux roues »

- **Demande.** Roue arrachée : le disque part avec elle, l'arbre et le moyeu frottent par terre. Gros choc latéral : le châssis ne reste pas parfaitement droit avec la carrosserie enfoncée dedans, il plie aussi, moins que la tôle.
- **Avant.** Le disque restait sur la voiture ; le moyeu nu pendait à hauteur fixe, sans toucher le sol. Sous un choc de côté, le bas de caisse traversait les longerons, qui se décalaient d'un bloc ou restaient droits faute de sommets au milieu.
- **Roue arrachée** ([docs/index.html](docs/index.html) : `wheelDisc`, `loseWheel`, `cornGeo`, `cornUp`, `rimSparks` ; [car_corners.gd](scripts/vehicle/car_corners.gd) : `wheel_disc`, `update`, `_ground`, `scraping` ; [car_damage.gd](scripts/vehicle/car_damage.gd) : `on_lose_wheel`, `_rim_sparks`)
  - Disque sur les suspensions indépendantes, tambour sur les essieux rigides, fixé à la roue qui s'envole. Roues jumelées : les deux partent ensemble ; essieux en tandem : une roue par essieu. Godot, qualités hautes : la roue a déjà son disque, rien n'est ajouté.
  - Le bras descend jusqu'à ce que le moyeu porte par terre (85 % du rayon de roue au plus), avec étincelles et bruit de raclage en roulant. La physique n'est pas touchée : elle s'appuyait déjà sur un moyeu nu.
- **Châssis** ([car_dent.gdshaderinc](shaders/car_dent.gdshaderinc) `dent_disp`, `frame_y` ; `disp_at`, `_push` ; web : `CH_GLSL`, `dispAt`, `chApply`, `yF`)
  - Sous le plancher, l'enfoncement de côté est réduit : nul aux petits chocs, au moins 45 % au-delà de 10 cm, et assez pour que la tôle ne traverse pas le longeron. Il diminue vers les essieux : le châssis plie au point d'impact. Même formule pour le bas de caisse, le châssis et la mécanique, sans programme de shader en plus.
  - Longs profilés découpés en long pour pouvoir plier : dessous générique à 60 cm (`_build_underbody`, `underbody`), châssis et ridelles de `ct`, `dp`, `mx`, `tr`, `tw`, `pk`, `rm`, `rd` à 90 cm (`LONG_FRAME`, `LONGF`, `_fine`, `tess`, [body_mesh.gd](scripts/vehicle/body_mesh.gd) `refine`).
  - `disp_at` et `dispAt` tiennent compte de la tôle qui bombe autour d'un creux, comme le shader : les rétroviseurs du côté opposé ne flottent plus.
- **Rien dans le vide sous ce nouveau choc.** Trois chocs latéraux très forts (`latf`) ajoutés au contrôle :
  - une pièce rigide, pare-chocs compris, tombe quand une de ses attaches part de plus de 8 cm en travers des autres, 3 cm pour une calandre large (`anRip`, `_an_rip`) ;
  - ce qui tient à une pièce qui tombe part avec elle, de proche en proche (`carryOff`, `_carry_off`) : feu de la roue de secours de `jp`, gyrophares et phares de l'arceau de `tw` ; un feu déjà arraché y laisse son logement et ses fils (`carry`, `_carry`) ;
  - `ji` : bout de joint de 3 cm enfermé dans le pare-chocs arrière, retiré au chargement.
- **Équilibrage.** Points de vie, seuils, masses, couples et adhérence non modifiés. `crush_box.gd` : ht 33,0 et 11,0 ; cy 39,8 et 18,2, comme avant.
- **Mesure (web, Low, 10 véhicules, chocs latéraux).** Flèche du longeron 5 à 20 cm pour 25 à 73 cm de tôle enfoncée.
- **Tests (avant la fusion de `main` `1c313e8`).**
  - Contrôle du vide en Low, 33 véhicules × 9 chocs (297 cas) par version : Godot 0 cas ; web 1 cas, la calandre de `sp` sous `latf`, d'où la limite de 3 cm.
  - Godot 4.7 : `--import` sans `SCRIPT ERROR` ; `crush_box.gd` OK ; deux parties sans affichage (Classique au Stade en Low, 60 s ; Nawak dans la City en Standard, 50 s) sans erreur.
  - Web, Chromium en rendu logiciel : captures de côté et de dessous après `latf`, `cy`, `ht`, `tr` en Low et `ht`, `tr`, `sp` en Standard ; roue avant et arrière arrachée, `cy` et `tr` en Low. Sans erreur de page.
- **Fusion de `main` (`1c313e8`)** : `ht` et `ml` refaits, compartiment moteur dans la carrosserie. Conflits dans [docs/index.html](docs/index.html) (`engBayGeo`, `dropPanel`, `supBuild`), [car_damage.gd](scripts/vehicle/car_damage.gd) (`_sup_build`), [engine_bay.gd](scripts/vehicle/engine_bay.gd) (`build`) et ce journal. Deux côtés gardés :
  - parois et plancher à la largeur de la caisse (`main`) ; support de batterie prolongé jusqu'à la nouvelle paroi, boîte transversale contre le moteur ;
  - sous le capot, tôle percée avant d'être abaissée (`main`), et vitres trempées de l'ouvrant qui éclatent ;
  - une vitre fixe reste entière (`main`), avec nos règles d'appui.
- **Tests sur l'état fusionné.**
  - Contrôle du vide en Low, 33 véhicules × 9 chocs (297 cas) par version : 0 cas dans Godot, 0 au web, 0 erreur de page.
  - Godot 4.7 : `--import` sans `SCRIPT ERROR` ; `crush_box.gd` OK (ht 33,0 et 11,0 ; cy 39,8 et 18,2) ; `wheel_damage.gd` OK en Low ; une partie sans affichage (Classique au Stade en Low, 45 s) sans erreur. Roues arrachées sur `tr` et `cy` : chaque moyeu nu touche le sol, 5,6 ms au plus par image. Captures `cy` en Low (choc latéral, roue avant arrachée) ; avant la fusion, `ht` et `tr`.
  - Web : capot arraché puis choc avant, `ht`, `ml`, `gt` en Low. `test_dfv_packages.py` : 33 + 33. `test_web_vehicle_packages.js` : quatre profils corrects.
  - Premier montage web en Low, découpé en tranches dans le menu : `ct` 0,47 → 0,67 s, plus longue tranche 39 → 57 ms (mesures bruitées) ; `tw`, `tr`, `ht` au même niveau. Découpage à 1,5 m essayé sur `ct` : aucun gain, non gardé.
- **Limites.** FPS non mesurés ; High, xHigh et appareils réels non essayés. Le contrôle du vide porte sur 9 chocs types.
- **Prochaine action.** Essai du propriétaire, puis décision de pull request.

## 22 décembre 2026 — Titan (mk) · Faces avant et arrière reprises sur plan coté, faux logos, contrôle en jeu (panneaux au ras, échappement générique retiré)

Claude Code · `claude/jolly-pasteur-pb8ms0` · base [6c368c5](https://github.com/aqmtsoudage/Destruction-Fury/commit/6c368c5) · suite de la PR 47 · Web et Godot

- **Demande du propriétaire.** Reprendre l'arrière (feux et échappement difformes) et l'avant (formes, emplacements, bosses), contrôler les profils par IoU, ajouter de faux logos, puis vérifier en jeu que tôle et vitres n'ont pas le défaut du Cayenne.
- **Avant (`6c368c5`).** Profil, face et arrière à IoU recalé .890 / .890 / .892 sur le plan coté. Feux arrière déformés, pare-chocs arrière mince, échappement posé dans le vide, voies de capot et pieds de galerie décalés, rétroviseurs trop en avant, aucun lettrage. En jeu web : capot, portes et ailes redécoupés 12 mm au-dessus de la caisse, qui masquaient les ouïes d'aile et l'écusson d'aile ; tube d'échappement générique en plus de la sortie modelée.
- **Source de forme.** Plan coté getoutlines « 2021-2026 Ford Bronco drawings », 4 portes Base 2021, aperçu 1185 px (profil, face, arrière ; pas de vue de dessus), environ 7,5 mm/px, échelle prise sur l'empattement 2,949 m. Le plan n'est pas commité.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)** :
  - `SPEC0` `mk` : `topx`, `beltx`, `botx`, `widx`, `roofw`, `dsill`, `rwid`, `seamsx`, `sidex`, `screenx` refaits sur le plan (capot plus plat, pare-brise 1,42 → 1,875 m du nez, ressaut du hardtop à 4,40 m, caisse à 4,525 m).
  - `flare_jl` : paramètre facultatif `rise` (0 par défaut, autres véhicules inchangés) pour relever le haut de l'élargisseur avant.
  - `mk_x`, avant : pare-chocs modulaire en retrait de 18 mm au centre (les platines ne dépassent plus la longueur), sabot, crochets, plaque ; ailettes du capot en profil bas à la place des lames verticales ; ouïes relevées ; pare-brise, essuie-glaces, vitres avant, pieds de galerie et rétroviseurs replacés (rétro à 1,63 m du nez comme sur le plan).
  - `mk_x`, arrière réécrit : feux verticaux en boîtier noir (barre LED en J, recul, rappel latéral), pare-chocs arrière en trois prismes (profondeur et bord du plan), attelage, plaque à gauche, troisième feu sur potence, sortie d'échappement unique à droite sous le pare-chocs ; lunette sans cadre parasite.
  - `mk_x`, dessous : longerons, traverses, sabots, ponts, différentiels, bras, amortisseurs (pièces sombres), pour ne plus voir le vide sous la caisse.
  - Faux logos sans marque : lettrage « TITAN » en relief (glyphes `I`, `N`, `A` ajoutés à `GLYPH`, réutilisés par `lettering`) sur la barre centrale de calandre ; écusson inventé (bouclier chromé, T cimier) sur chaque aile avant et en haut à gauche de la caisse arrière.
- **[docs/index.html](docs/index.html)** et **[car_damage.gd](scripts/vehicle/car_damage.gd)** : `mk` ajouté à `FLUSH` (panneaux découpés au ras, tôle cachée reculée), même mécanisme que `rd`, `rv`, `sp`, `rc`. **`TYPES.mk`** et **[vehicle_types.gd](scripts/data/vehicle_types.gd)** : `xo` (sortie modelée, tube générique retiré ; silencieux générique gardé). Masse, moteur, transmission, adhérence et `cgF` inchangés.
- **Paquets `mk`** std et xHigh, deux .glb et bloc `mk` de `vehicles_meta.gd` régénérés. Triangles 26 370 → 29 383 en Standard, 129 858 → 139 559 en xHigh ; 61 → 67 groupes. Poids : std 220 → 223 Ko, xq 866 → 883 Ko, mk.glb 1,18 → 1,37 Mo, xq/mk.glb 4,01 → 4,35 Mo.
- **Tests.**
  - IoU sur le plan (rendus orthographiques 400 px/m), brut / recalé : profil .9485 / .9632, face .9420 / .9532, arrière .9437 / .9547 (avant : .886 / .890, .870 / .890, .872 / .892). Seuil .985 non atteint, voir limites.
  - Rendus zébrés Blender du capot, des ailes et du nez : bandes continues, pas de bosse isolée.
  - Moteur web (Chromium, rendu logiciel, `new Car('mk')`) en Low, Standard et xHigh, vues trois-quarts, profils, face, arrière, dessus et gros plans vitres, montants, capot, ailes, feux et dessous : 0 erreur de page ; pas de dents de scie au bas des vitres ; avant `FLUSH`, écusson et ouïes d'aile invisibles, visibles après ; avant `xo`, deux échappements, un seul après.
  - `CHECKW=1` : `WHEELCLASH mk 0` dans les deux qualités. `test_dfv_packages.py` : 33 + 33 validés. `test_web_vehicle_packages.js` : 4 cas OK.
- **Limites.** IoU recalé plafonné vers .95–.96 : résolution de l'aperçu (un pixel de bord vaut déjà .985 / .978 d'IoU sur ces masques), plan en finition Base (pneus plus petits, pare-chocs plastique, sans galerie) alors que le Titan garde pneus, pare-chocs modulaire et galerie ; porte-à-faux gardés (.856 / 1,005 m contre .788 / 1,05 m au plan) pour ne pas toucher `cgF`. Pas de vue de dessus. Godot absent du conteneur : `FLUSH`, `xo` et les .glb **non vérifiés** dans Godot. Chocs du guide dégâts non rejoués. FPS et mémoire non mesurés.
- **Prochaine action.** Regarder `mk` dans Godot (Low, Standard, xHigh) et rejouer les six chocs du guide dégâts, vitres comprises.

## 22 décembre 2026 — Tribu (mv) · Troisième passe : caisse en surface continue, faces avant et arrière refaites, affichage en jeu (Godot et Web)

Claude Code · `claude/optimistic-newton-yzyqfl` · base `6c368c5`

- **Demande.** Reprendre la face arrière (sorties d'échappement et feux difformes) et la face avant (formes, emplacements, bosses), contrôler les profils et le recouvrement, puis l'affichage de la carrosserie et des vitres en jeu.
- **Avant.** Caisse en anneaux déformée localement pour chaque pièce : bosses sur le bouclier, le capot et autour des optiques, feux et sorties posés sur une tôle ondulée. En jeu, `mv` n'était pas dans `FLUSH` et gardait le tube d'échappement et la mécanique génériques sous la caisse.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**, bloc `MV-BEGIN` / `MV-END` :
  - `MV_C`, `MV_S`, `MV_T`, `MV_ZC`, `MV_Y0`… : contour en plan, sections, capot, pavillon et vitrage relevés sur le plan coté. `mv_tab`, `mv_rel`, `mv_f` : une seule surface implicite pour toute la caisse, arêtes vives aux plis (lèvre de coffre, nez de capot).
  - `mv_mesh`, `mv_close`, `mv_body` : maillage dont les sommets se placent sur les arêtes, allégé, fermé, symétrique. `mv_cn`, `mv_nlis` : normales exactes de la surface, gardées par le jeu (clé `nm`).
  - `MvKit` (dérivée de `RvKit`), `mv_rear`, `mv_front`, `mv_sides`, nouvelle `mv_x` : optiques, calandre, prises d'air, creux de plaque, jupe, alcôves et passages de roue creusés dans la tôle, pièces posées dans leur logement. Feux à trois barres coudées dans un fond noir, quatre sorties rondes affleurant la jupe, phares à trois cellules, montants de calandre en crosse, prises d'angle en équerre. Ancienne `mv_x` retirée.
  - `RvKit.carve` : seuil des lambeaux retirés réglable par `lam` ; valeur par défaut inchangée, seul `mv` la modifie.
- **[docs/index.html](docs/index.html)**, **[car_damage.gd](scripts/vehicle/car_damage.gd)** (`FLUSH`), **[vehicle_types.gd](scripts/data/vehicle_types.gd)** : `mv` ajouté à `FLUSH`, `xo` et `ub` .24 dans sa fiche. Équilibre inchangé (vie, masse, couple, adhérence).
- **Paquets `mv`** std et xHigh, deux .glb et bloc `mv` de `vehicles_meta.gd` régénérés. Triangles 57 035 → 49 477 en Standard, 273 623 → 123 326 en xHigh. Poids xHigh web 1,85 → 1,17 Mo, .glb 9,6 → 4,9 Mo.
- **Tests.**
  - Recouvrement avec le plan (400 px/m), avant → après : profil .9875 → .9889, dessus .9878 → .9921, face .9657 → .9798, arrière .9658 → .9798. Longueur 4,812 m pour 4,811.
  - `CHECKW=1` : `WHEELCLASH mv 0` en Standard et xHigh. `test_dfv_packages.py` : 33 + 33. `test_web_vehicle_packages.js` : 4 cas OK. Seul le bloc `mv` de `vehicles_meta.gd` change.
  - Jeu web (Chromium, rendu logiciel, Stade, livrée à bandes) : 8 vues en Standard, 4 en xHigh. Vitres, optiques, joints, bandes et numéro entiers, aucun tube générique. Défauts trouvés et corrigés pendant ce contrôle : peinture devant les feux, lambeaux peints sous la jupe, éclat dans une sortie.
  - Après fusion de `main` (`1c313e8`) : paquets régénérés, mêmes triangles, tests de paquets OK, 4 vues en Standard revues.
- **Limites.** Godot absent : `FLUSH`, `xo`, `ub`, normales et cockpit **non vérifiés** dans Godot. Dégâts après choc non testés. Bas de caisse 2 cm sous le trait du plan de face, dont la garde au sol contredit celle du profil, suivi ici. Sorties d'échappement placées d'après la photo de la GT, le plan les dessine plus rapprochées. Silhouettes des cartes non régénérées.
- **Prochaine action.** Regarder `mv` sur une machine avec Godot, dégâts compris.

## 22 décembre 2026 — Tribu (mv) · Faux logos : bison sur la calandre, TRIBU sur le hayon (Godot et Web)

Claude Code · `claude/optimistic-newton-yzyqfl` · base `139d16f`

- **Demande du propriétaire.** Ajouter le faux logo. Avant : aucun emblème sur `mv`.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)** : nouvelle `mv_logos`, appelée à la fin de `mv_x`. Bison en charge, 23 cm de large, au centre de la calandre ; surnom TRIBU en lettres de 4 cm en relief entre les feux. Dessins originaux, aucune marque réelle. Argent satiné (`logomv`) : le chrome reflétait le sol et rendait le bison brun en jeu.
- **Paquets `mv`** std et xHigh, deux .glb et bloc `mv` de `vehicles_meta.gd` régénérés. Triangles : 50 213 en Standard, 124 366 en xHigh.
- **Tests.** `WHEELCLASH mv 0` en Standard et xHigh. `test_dfv_packages.py` : 33 + 33. `test_web_vehicle_packages.js` : 4 cas OK. Seul le bloc `mv` de `vehicles_meta.gd` change. Jeu web (Chromium, rendu logiciel) : 4 vues en Standard, 2 en xHigh, logos entiers et lisibles.
- **Après fusion de `main` (`ddf6aa1`, `mk` refait et nouveaux dégâts).** `mv` réexporté, mêmes triangles, tests de paquets OK, 4 vues en Standard revues. `web_test.js` sur `mv` en Low, 8 chocs (avant, arrière, côté, coin, tonneau, gros, pièces arrachées, roue) : pièces qui se détachent normalement, aucune erreur de page.
- **Limites.** **Non vérifié** dans Godot (absent). Chocs vus en Low web seulement.
- **Prochaine action.** Regarder `mv` sur une machine avec Godot, dégâts compris.

## 22 décembre 2026 — Bouseux (pk) · Caisse en surface continue, faces avant et arrière refaites, faux logos, affichage en jeu (Godot et Web)

Claude Code · `claude/sharp-shannon-1f2uzd` · base `7e5eeb3`

- **Demande du propriétaire.** Reprendre la face arrière (échappement, deux feux difformes) et la face avant (formes, emplacements, bosses), contrôler les profils et le recouvrement, ajouter les faux logos, puis vérifier en jeu que carrosserie et vitres ne présentent pas le défaut vu sur la Cayenne.
- **Avant.** Caisse en anneaux déformée localement pour chaque pièce : tôle ondulée autour des optiques et des feux, lignes du plan tracées en rubans posés sur la tôle. En jeu, `pk` n'était pas dans `FLUSH` et gardait la ligne d'échappement générique en plus de la sienne.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)** :
  - Bloc `Hilux LN106 (pk)` : quatre surfaces implicites, `PkCab` (cabine, capot, ailes avant), `PkBed` (benne, hayon embouti, caissons de roue), `PkBar` (pare-chocs en deux pièces) et `PkSur` (entourage de calandre). `hullfix_pk` déclare les ouvertures, `pk_shell` les perce, `pk_dark` noircit dessous, passages de roue et cloison derrière le pare-chocs. `pk_view`, `pk_wrap`, `pk_ring`, `pk_lens`, `pk_tube` : contours pris sur plusieurs vues, pièces qui épousent un angle, optiques, tube coudé.
  - `pk_x` réécrite : phares rectangulaires dans leur logement, veilleuses d'angle, calandre à lames et deux montants, clignotants dans le pare-chocs ; feux arrière d'angle à trois zones (orange, blanc, rouge) en boîtier noir ; échappement unique à gauche, silencieux, passage au-dessus du pont, sortie derrière la roue.
  - Faux logos : BOUSEUX sur la calandre et le hayon, « 4x4 » sur les flancs de benne et les bavettes. Aucune marque réelle.
  - `pk_chassis` réécrite (longerons relevés au-dessus du pont, traverses, boîte de transfert, réservoir, ponts, lames, amortisseurs, arbres) ; utilisée par `pk` seul. `pk_clip` et `pk_tf`, devenues sans usage, retirées.
  - `fake_text` : paramètre `res` facultatif, valeur par défaut inchangée. Export : clé facultative `roofnx` (place du numéro de toit), les autres fiches gardent le calcul d'origine.
- **[docs/index.html](docs/index.html)**, **[car_damage.gd](scripts/vehicle/car_damage.gd)**, **[car_extras.gd](scripts/vehicle/car_extras.gd)** : `pk` ajouté à `FLUSH` et à `OWNTAIL` / `OWN_TAIL`.
- **[docs/index.html](docs/index.html)**, `NOSPF` et `LIV_GLSL` (web, xHigh) : nouvelle valeur 2, pas d'autocollant entre porte et roue arrière. Sur `pk`, l'autocollant tombait sur la jonction cabine/benne et ressortait à l'envers dans la benne. Les valeurs 0 et 1 gardent leur effet.
- **Équilibre** inchangé (vie, masse, couple, adhérence, facteur 1,38).
- **Paquets `pk`** std et xHigh, deux .glb et bloc `pk` de `vehicles_meta.gd` régénérés. Triangles 75 502 → 77 709 en Standard, 336 522 → 217 570 en xHigh ; 37 → 51 groupes (matériaux et pièces détachables en plus). Poids : std 580 → 689 Ko, xq 2,18 → 1,75 Mo, pk.glb 3,07 → 3,15 Mo, xq/pk.glb 11,4 → 7,2 Mo.
- **Tests.**
  - Recouvrement avec le plan (400 px/m), avant → après : profil .9874 → .9872, face .9872 → .9874, dos .9868 → .9864, dessus .9889 → .9860. Seuil .985 tenu sur les quatre vues.
  - Lignes intérieures, 39 courbes : médiane 9,6 mm, 21 sous 10 mm. Les objectifs (médiane 2 mm, 90 % sous 10 mm) **ne sont pas atteints** : l'ancien modèle traçait les lignes du plan, celui-ci place de vraies pièces d'après les photos.
  - Zébrures Blender (caisse seule) : bandes régulières sur capot, flancs et hayon.
  - `CHECKW=1` : `WHEELCLASH pk 0` dans les deux qualités. `test_dfv_packages.py` : 33 + 33. `test_web_vehicle_packages.js` : 4 cas OK. `node --check` du script de la page : OK.
  - Jeu web (Chromium, rendu logiciel, Stade) en Low, Standard, High et xHigh : carrosserie, vitres, optiques et feux entiers, un seul échappement. Corrigés pendant ce contrôle : bas de caisse peint visible sous le pare-chocs, autocollant xHigh.
  - `tools/damage_test/web_test.js` en Standard : avant, arrière et côté sur la version finale ; coin et pièces arrachées, comme les captures High et xHigh, juste avant le dernier noircissement de la cloison (couleur seule). Pièces détachées et vitres brisées normalement, aucune erreur.
  - `rm` et `ht` exportés avant et après : mêmes groupes, sommets et triangles. L'export n'est pas reproductible octet pour octet, même avec le script d'origine lancé deux fois ; aucun autre paquet n'est modifié.
- **Écarts restants.** Pare-brise vu de dessus 47 à 50 mm (profil et dessus du plan se contredisent, profil, face et photos suivis) ; rétroviseurs 38 mm de profil ; séparations des feux arrière 20 à 25 mm ; bord latéral du capot 21 mm ; clignotants avant 18 mm ; pare-chocs 10 à 14 mm ; bas de hayon 12 mm.
- **Limites.** Godot absent du conteneur : `FLUSH`, `OWN_TAIL`, les .glb et les dégâts **non vérifiés** dans Godot. Tonneau et roue arrachée non rejoués. FPS et mémoire non mesurés.
- **Sources.** Plan getoutlines.com (1992 Hilux V 4WD, benne courte, allongé de 0,235 m) ; cotes tc-v.com, carsensor.net, global.toyota ; photos Wikimedia Commons (Vauxford et MSC1963, CC BY-SA 4.0 ; Wilshire, CC BY-SA 3.0) et annonces japaneseclassics.com, classiccars.com, pour mesure seulement, non versées au dépôt.
- **Prochaine action.** Regarder `pk` sur une machine avec Godot, dégâts compris.

## 22 décembre 2026 — Rocheuse (jp) · Faces avant et arrière refaites sur photos, vitres et tôles contrôlées en jeu

Claude Code · `claude/determined-knuth-sstbhf` · base `1c313e8` (main) · web et Godot, `jp` seul · suite de la PR #40 (première version JL) et de « Fusée (rc) · Contrôle en jeu » (réglage `FLUSH`)

- **Demande du propriétaire.** Reprendre l'arrière (échappement, deux feux difformes) et l'avant (formes, emplacements, bosses), contrôler les profils et le recouvrement, mettre les faux logos, puis vérifier que carrosserie et vitres n'ont pas les défauts d'affichage du Cayenne.
- **Avant.** Caisse issue du tube commun lissé : nez bombé, fentes déchirées en bas, feux et pare-chocs en boîtes, échappement mal placé. Panneaux du jeu posés 12 mm au-dessus de la caisse. Après un choc arrière, tôle au travers de la lunette et arceau intérieur éjecté à travers la caisse.
- **`tools/blender/blend_cars.py`**
  - `JpSkin`, `jp_body`, `jp_nlis` (nouveaux) : caisse en sections, grandes faces planes, arêtes franches, normales exportées pondérées par la surface.
  - `jp_x` réécrit, avec `jp_flare`, `jp_bar`, `jp_tube`, `jp_emblem` : sept fentes, phares ronds, élargisseurs avec feux de jour, pare-chocs, feux à cadre pincé et feu de recul, silencieux transversal et sortie oblique à droite, charnières, poignées, marchepieds, housse de roue de secours.
  - `jp_creux` (nouvelle, à l'export) : tôle ouverte sous les vitres latérales et la lunette, reculée de 3 cm derrière le pare-brise ; `jp_nlis` calcule les normales sur les positions d'origine. Essai écarté : reculer la tôle de 3 puis 6 cm partout ; après un fort choc latéral en Low et High, la vitre s'enfonçait plus que la tôle, qui la perçait encore.
  - Arceau renommé `arceau` : solidaire de la caisse au lieu de pièce arrachable.
  - `side_glass(keepv)`, `fake_text(off)` : options nouvelles, valeurs par défaut identiques à avant.
  - Fiche `jp` : voie 1,598 m (cote FCA, 1,636 avant), pare-brise, joints, vitres et sortie d'échappement aux cotes relevées.
- **`docs/index.html`** — `jp` ajouté à `FLUSH`, `OWNTAIL` (pas d'échappement générique) et `NOSPF` (pas d'autocollant sur l'ouïe d'aile). **`scripts/vehicle/car_damage.gd`** (`FLUSH`) et **`scripts/vehicle/car_extras.gd`** (`OWN_TAIL`) : mêmes réglages.
- **Paquets, `.glb` et bloc `jp` de `vehicles_meta.gd`** régénérés, les 32 autres véhicules identiques à `main`. Triangles : 21 468 → 35 565 en Standard, 113 660 → 80 497 en xHigh. Groupes 51 → 67.
- **Emblème inventé** (trois aiguilles de roche dans une bague) et lettrage ROCHEUSE : housse, capot, flancs. Aucune marque réelle.
- **Méthode.** Trois caméras reconstituées (profil, face, dos), cotes lues dessus. La photo de face est un 4 portes de la même phase. Aucun plan coté du JL trouvé : pas de recouvrement sur plan. Silhouette comparée à la photo détourée automatiquement (GrabCut) : profil .964, dos .954, bruit de détourage compris ; pas de chiffre de face.
- **Tests.**
  - Web, Chromium, rendu logiciel, Stade, version finale : neuf et chocs `arriere`, `cote`, `avant` en Standard ; neuf, `arriere`, `cote` en xHigh ; neuf et `cote` en Low et High. 0 erreur de page, plus de tôle dans les vitres.
  - Godot 4.7.1, Compatibility, rendu logiciel, version finale : neuf, `arriere`, `cote`, `avant` en Standard et xHigh. 0 erreur de script.
  - `cockpit_fit.gd` limité à `jp` : OK en High et xHigh. Le script complet s'arrête sur un autre véhicule, après `ct` (assertion ligne 24), cause non cherchée.
  - `WHEELCLASH` 0. `test_dfv_packages.py` 33 + 33. `test_web_vehicle_packages.js` 4 cas OK.
- **Fluidité.** `web_test.js fps=1` ramené à 40 images, Standard, 8 Rocheuses très abîmées, rendu logiciel : 1,19 et 1,10 image/s avant, 0,94 et 1,00 après (mesuré juste avant l'ouverture sous les vitres) ; 0,87 pour `x4` sur le même banc. Baisse d'environ 15 %, due au passage de 21 000 à 35 000 triangles, dans la fourchette des autres 4x4 (`x4` 34 114, `rd` 47 675, `ml` 52 570).
- **Écarts restants.** Pare-chocs arrière, feux et élargisseurs environ 1 cm trop larges selon la caméra de dos ; jantes de 2018-2023, les photos montrent celles de 2024. Hauteur 1,862 m pour 1,868 m officiels.
- **Limites.** Appareil réel et Godot Mobile non testés, Godot Low et High non vus. La voie réduite de 3,8 cm déplace aussi les roues dans la physique.
- **Fusion de `main` (`7e5eeb3`, `mk` et `mv` refaits, vitres qui éclatent, châssis qui plie).** Conflits dans `docs/index.html` et `car_damage.gd` (`FLUSH` : `mk`, `mv` et `jp` gardés) et ce journal. `jp` réexporté avec le script fusionné, mêmes triangles, seul `jp` diffère de `main`. Tests refaits sur l'état fusionné, rendu logiciel :
  - web : neuf, `arriere`, `cote` en Low, Standard et xHigh, `avant` en Standard ; vitres éclatées et liserés propres, 0 erreur de page ;
  - Godot : import sans erreur ; neuf, `arriere`, `cote`, `avant` en Standard et xHigh, 0 erreur de script ; `vide` en Standard : 0 morceau ; `cockpit_fit.gd` limité à `jp` OK ;
  - `test_dfv_packages.py` 33 + 33, `test_web_vehicle_packages.js` 4 cas OK. Fluidité non remesurée après la fusion.
- **Prochaine action.** Fusion dans `main` demandée par le propriétaire.

## 22 décembre 2026 — Menu · Lecture, plaque et logo, catégories, fiches des 33 véhicules, écran de chargement (web et Godot)

Claude Code · `claude/nice-ritchie-vu9hdf` · base `1c313e8` (main) · web et Godot, mêmes écrans des deux côtés · suite de la refonte du menu ([PR 85](https://github.com/aqmtsoudage/Destruction-Fury/pull/85))

- **Demande du propriétaire.** Menu plus lisible en portrait et en paysage, véhicules mieux classés, aucune étiquette ni texte qui déborde, fiches comme celles des Classics pour tous les véhicules, liste qui ne remonte pas à chaque choix, écran de chargement et menu retravaillés avec la plaque et son logo.
- **Avant (`1c313e8`).** Textes de 12 à 14 px sur fond translucide ; onglets « Voitures », « Camions », « Classics » et noms de véhicules coupés par « … » sur téléphone ; chaque choix reconstruisait la liste, qui repartait en haut ; cartes en silhouettes ; onglets du garage réglés sur la famille physique (`cat`), donc un Classic s'affichait dans Voitures ; chargement avec un petit logo et une barre fine.
- **Catégories.** Même liste dans les deux versions, du plus léger au plus lourd (`mass`) : Voitures `ht rc cp sp gt mv sd mu`, Classics `g1 p9 wg`, SUV `dt ra tg rv x3 my rr cy`, 4x4 `ji jp rd x4 pk ml rm mk`, Camions `tw tr bs dp ct mx`. Seul changement de catégorie : le break `wg` passe de Voitures à Classics. `cat` et l'équilibre ne changent pas.
- **[tools/blender/fiches.py](tools/blender/fiches.py)** (nouveau) : construit chaque véhicule avec `blend_cars.py` (xHigh, modèle inchangé) et rend six vues de studio (avant, arrière, trois quarts avant et arrière, en gris puis en orange) sur fond transparent. `-- pack` en fait `docs/fiches/<id>.webp` (1280 × 1280) et `<id>_v.webp` (320 × 200). L'antenne fouet de plus de 40 cm est masquée pour le cadrage.
- **[tools/gen_fiches.gd](tools/gen_fiches.gd)** (nouveau) : convertit ces images en `assets/ui/fiches/*.res` (`PortableCompressedTexture2D`, avec perte), l'import standard sans perte étant bien plus lourd.
- **[docs/index.html](docs/index.html)** : styles du menu et du chargement ; `CATS`, `vth` (vignette, silhouette de secours `sil`), `playSide`, `showOn`, `pickVeh` (change la carte choisie sans reconstruire `#cards`), `vehInfo`, `openFiche` et `#fiche`, `catalogOf` pour les onglets du garage, `menuBack` ferme d'abord la fiche ; `#ld` : visuel de la voiture n° 17 ou arène choisie, plaque, nom, sol et taille, barre en tirets orange, conseil `LDC`.
- **[scripts/ui/main_menu.gd](scripts/ui/main_menu.gd)** : `render` garde la position des cadres (`_scroll_back`) tant que l'écran et la liste sont les mêmes, `_scroll_show` amène la carte choisie à l'ouverture ; `_fill` et `_fit_fs` remplacent la coupe par « … » ; `_vignette`, `_stats`, `_open_sheet`, `_view` ; `_home`, `_header`, `_steps`, `_veh`, `_veh_card`, `_veh_info`, `_garage`, `_picker` revus. `CATS` vient de [scripts/data/shop.gd](scripts/data/shop.gd).
- **[scripts/ui/plaque.gd](scripts/ui/plaque.gd)**, **[scripts/ui/key_art.gd](scripts/ui/key_art.gd)** (nouveaux) : titres et barre sur plaque, visuel n° 17 (`assets/branding/cover.webp`, copie de `docs/icons/cover.webp`). **[scripts/ui/loading_screen.gd](scripts/ui/loading_screen.gd)** réécrit, mêmes appels. **[scripts/ui/ui_theme.gd](scripts/ui/ui_theme.gd)** : textes secondaires plus clairs, fonds plus sombres.
- **Guides.** `vehicules.md` (fiche à refaire avec le véhicule, liste unique) et `interface.md` (couleurs, plaque, règles de lisibilité).
- **Tests.**
  - Web, Chromium, rendu logiciel, Low : accueil, arènes (trois modes), liste, fiche et garage des 33 véhicules en 320 × 568, 360 × 640, 390 × 844, 768 × 1024, 667 × 375, 844 × 390, 1280 × 720 et 1920 × 1080. Contrôle automatique : aucun élément hors de l'écran, aucun texte hors de son étiquette, défilement identique après chaque choix. Les défauts trouvés en 320 × 568 (onglets du garage, fiche) et sur l'accueil en 667 × 375 sont corrigés, écrans concernés recontrôlés. Partie lancée jusqu'au jeu, 0 erreur de page. Écran de chargement contrôlé sur cinq tailles. `node --check` : OK.
  - Godot 4.7.2, OpenGL logiciel, copie temporaire du projet : même contrôle, 33 véhicules, sur dix tailles de 320 × 568 à 1920 × 1080, menu seul ; vrai menu avec arène et véhicule 3D en 1280 × 720 ; partie lancée depuis le menu, 0 `SCRIPT ERROR`.
  - `test_dfv_packages.py` : 33 + 33. `test_web_vehicle_packages.js` : 3 cas affichés, tous OK.
- **Poids.** `docs/fiches` : 5,1 Mo, chargés image par image (une vignette d'environ 13 ko par carte visible, une planche d'environ 130 ko à l'ouverture d'une fiche). Godot : environ 9,5 Mo de plus dans le jeu exporté ; une planche n'est en mémoire que pendant l'affichage de sa fiche.
- **Limites.** En 320 × 568 sous Godot, la liste remonte d'une ligne de texte quand une description passe de trois à deux lignes. Non vérifiés : iPhone et Android réels, export Godot, fluidité.
- **Fusion de `main` (`7e5eeb3`, puis `a378ac4`).** `mk`, `mv` et `jp` refaits entre-temps : leurs fiches sont rendues à nouveau sur les modèles fusionnés.
- **Prochaine action.** Refaire la fiche d'un véhicule quand son modèle change (`guides/agents/vehicules.md`).

## 22 décembre 2026 — Tribu (mv) · Vérification dans Godot

Claude Code · `claude/optimistic-newton-yzyqfl` · base `d1a1e19` · aucun code modifié

- **Demande du propriétaire.** Vérifier la Tribu dans Godot, au moins en Low : point resté ouvert à la [PR 163](https://github.com/aqmtsoudage/Destruction-Fury/pull/163).
- **Conditions.** Godot 4.7, rendu Mobile (Vulkan logiciel lavapipe), copie temporaire de `28537fe` avec huit vues de voiture intacte ajoutées à `damage_test.gd`. Depuis, `main` n'a changé ni les fichiers de `mv`, ni ses réglages.
- **Tests.**
  - `--import` : 0 `SCRIPT ERROR` au second passage. Le premier en affiche 19, les images préchargées n'étant pas encore importées.
  - Low, livrée à bandes : 8 vues. Standard : 4 vues. Tôle, vitres, optiques, joints, bandes, numéro et faux logos entiers ; aucun tube générique.
  - Low, chocs `avant`, `arriere`, `cote`, `coin`, `tonneau`, `gros`, `arrach`, `roue`, `vide` : 0 erreur de script ; `VIDE mv` : 0 morceau.
  - Habitacle : ouverture du pare-brise de `mv` trouvée en High et xHigh.
- **Constaté hors périmètre.** `cockpit_fit.gd` complet s'arrête sur `sp`. `sp`, `rr` et `p9` n'ont pas de pare-brise trouvé : non corrigé.
- **Limites.** Ni xHigh, ni appareil réel, ni fluidité. Le banc ne se fermait pas toujours seul après la dernière capture : processus arrêté à la main.
- **Prochaine action.** Aucune pour `mv`.

## 22 décembre 2026 — Titan (mk) · Contrôle des chocs : phares détachables, élargisseurs en deux segments, « TITAN » sur la calandre

Claude Code · `claude/jolly-pasteur-pb8ms0` · base [ddf6aa1](https://github.com/aqmtsoudage/Destruction-Fury/commit/ddf6aa1) · suite de la PR 161 · Web et Godot (modèle seul, aucun code de jeu modifié)

- **Demande du propriétaire.** Contrôler les chocs et au moins Godot en Low, puis PR et fusion si tout est bon.
- **Avant (`ddf6aa1`), vu dans le moteur web.**
  - Phares avant exportés en pièce fixe (matière `lampmk`) : jamais fêlés, décrochés ni arrachés, jamais allumés ; le choc `phare` du banc s'arrêtait en erreur, faute d'optique avant.
  - Lettrage « TITAN » resté en l'air quand la calandre partait.
  - Choc latéral : élargisseurs découpés en dents de scie, une moitié sur l'aile arrachée, l'autre sur la caisse. Le jeu garde entière une garniture qui tient dans la boîte de sa tôle (+ 15 cm) ou fait moins de 1,30 m ; l'élargisseur fait 1,57 m en jeu et dépasse de l'aile.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)** :
  - `mk_x` : optique `lamp` en matière `m['LH']` posée dans la cuvette ronde (groupe `light`) ; cuvette et cerclage restent sur la caisse. Lettrage nommé `bar`, donc rattaché à la pièce `grille`.
  - `flare_jl` : paramètre facultatif `seg` (1 par défaut, autres véhicules inchangés), segments séparés par un joint de 3 mm ; `seg=2` pour les élargisseurs avant et arrière de `mk`.
- **Paquets `mk`** std et xHigh et deux .glb régénérés. Triangles 29 383 → 29 847 en Standard, 139 559 → 140 839 en xHigh ; 67 → 69 groupes.
- **Tests.**
  - `tools/damage_test/web_test.js`, `mk`, Low et xHigh : `avant`, `arriere`, `cote`, `coin`, `tonneau`, `gros`, `phare`, `pc`, `retro`, `roue`, `arrach`, `petit` ; 24 images, 0 erreur de page. Phare qui pend à ses fils, « TITAN » parti avec la calandre, élargisseurs entiers, vitres brisées sans tôle qui les traverse. Comparaison du choc latéral avec `x4`.
  - `CHECKW=1` : `WHEELCLASH mk 0` dans les deux qualités. `test_dfv_packages.py` : 33 + 33. `test_web_vehicle_packages.js` : 4 cas OK.
  - Godot 4.7 stable officiel (somme SHA-512 vérifiée), copie du projet hors dépôt, rendu Mobile, Vulkan logiciel (llvmpipe), Low : `damage_test.tscn`, `ids=mk oneframe=1`, mêmes 12 chocs, 12 images, 0 erreur dans la sortie. `FLUSH` (écusson et ouïes d'aile visibles), phare qui pend, « TITAN » parti avec la calandre, élargisseurs entiers et vitres contrôlés à l'image. Second `--import` : 0 erreur (le premier, à froid, signale des images pas encore importées).
- **Fusion de `main`** (Tribu, PR 163) : `mk` réexporté avec le script fusionné, mêmes triangles ; tests web de chocs faits avant cette fusion, tests de paquets et Godot après.
- **Seconde fusion de `main`** (Rocheuse, menu et fiches) : `mk` réexporté, fiche refaite (`docs/fiches/mk*.webp`, `assets/ui/fiches/mk*.res`). Recontrôle `cote`, `phare`, `pc` en Low, web et Godot : 0 erreur ; paquets 33 + 33, 4 cas web OK.
- **Limites.** Godot contrôlé en Low seulement, pas en Standard ni xHigh. Avec `oneframe=1`, la scène de test écrit toutes ses images mais ne s'est pas fermée seule (arrêtée par délai) : cause non cherchée. Jante commune à tous les véhicules dans Godot (`wheel_mesh.gd`), étoile du Titan sur le web seulement. Diodes des feux arrière fixes : elles restent sur le boîtier quand le feu est arraché. FPS et mémoire non mesurés.
- **Fusion.** Demandée par le propriétaire si le contrôle est bon.
- **Prochaine action.** Regarder `mk` dans Godot en Standard et xHigh.

## 22 décembre 2026 — Dôme · Coût du sable réduit, ombres de charpente retirées du sable (web), gradins à 15 rangées dont la moitié haute plus raide (Godot et Web)

Claude Code · `feat/dome-sable` (repartie de `main` après la fusion de la PR #149) · base [6c368c5](https://github.com/aqmtsoudage/Destruction-Fury/commit/6c368c5) · suite de l'entrée « Dôme · Points de charte restants, contrôles par véhicule, gradins + 1 rangée » du 22 décembre · Web et Godot

- **Avant.** L'entrée précédente laissait un « surcoût web Low en ligne droite non corrigé » (+ 13 %), mesuré en mouvement. Gradins du Dôme à 14 rangées de pente constante. Sur le web, les poutres instanciées du toit projetaient de larges bandes sombres sur le sable, absentes dans Godot.
- **Mesure.** [tools/regression/dome_cost_web.js](tools/regression/dome_cost_web.js) (nouveau) : scène figée au départ, voitures retirées, cinq vues fixes, médiane de 16 images, part du sol, des maillages au-dessus de 2,5 m et du reste. Le banc en mouvement ne permet pas de comparer deux versions : les adversaires sont tirés au sort à un instant qui dépend du chargement, la scène change d'un lancement à l'autre. Le « + 13 % » était de cet ordre ; à scène égale, l'ancien `main` (eeacba6, avant la refonte) et `main` sont au même niveau (567 et 543 ms en moyenne). [guides/agents/arenes.md](guides/agents/arenes.md) complété.
- **Constat (web Low, rendu logiciel).** Le sol pèse 55 à 60 % de l'image. Par bloc du shader, vues piste / rasante, base 737 / 612 ms : filtrage anisotrope des trois cartes − 260 / − 163 ms, relief (trois lectures) − 95 / − 131, ombres (17 lectures) − 82 / − 88, reflet d'environnement − 50 / − 101, lectures de profondeur − 45 / 0, grain − 31, rides − 28.
- **Web, [docs/index.html](docs/index.html).**
  - Textures du sol : au Dôme, cartes de relief et de rugosité sans filtrage anisotrope (écart d'image 2 / 255 au plus), carte de couleur à 2 en Low (6 à 7 au plus) ; à 1 la couleur s'écartait de 9 à 13, essai abandonné.
  - Matériau du sol : pas de reflet d'environnement au Dôme sous High (`envMap`), sable mat, écart 2 / 255 au plus.
  - `DPCF` (nouveau) et `domeGround` : ombre du sable en deux temps, 9 lectures (centre et couronne extérieure) puis les 8 autres seulement si les 9 premières ne sont pas d'accord ; même résultat que les 17 lectures de three r128 hors cas où une ombre plus fine que le noyau passerait entre les points. Un premier essai à 5 lectures changeait les bords d'ombre (jusqu'à 47 / 255 sur 0,25 % des pixels), abandonné.
  - Carte grossière `DLO` (cases de 16 pixels de `DEP`, case et voisines mises à 255 par `dig`, copie `DLO0` rétablie par `clearMatch`, texture `dLo` envoyée avec `dTex`) : `domeGround` la lit d'abord et saute les cinq lectures de profondeur, la parallaxe et l'ombre propre sur le sable intact.
  - `domeGround` : octaves fines du grain et rides de vent calculées seulement là où leur fondu n'est pas nul (image identique).
  - `setTod` (Dôme) : la règle « rien de ce qui commence à plus de 8 m ne projette d'ombre » ignorait les maillages instanciés ; elle prend maintenant l'instance la plus basse. Les poutres du toit ne projettent plus de bandes sombres sur le sable, comme dans Godot.
  - Gradins : `NT` 15 au Dôme, `KS`, `TR2`, `rowH(t)` (nouveaux) ; rangées, contremarches, public et toit suivent `rowH`.
- **Godot.**
  - [shaders/ground_dome.gdshader](shaders/ground_dome.gdshader) : `ground_bump` sans filtrage anisotrope, uniforme `rut_lo` (carte grossière) lue avant les lectures de profondeur, la parallaxe et l'ombre propre ; grain fin et rides sous condition de fondu.
  - [scripts/arena/ground_marks.gd](scripts/arena/ground_marks.gd) : `LQ`, `lw`, `lh`, `dlo`, `dlo_tex`, `_dlo0`, `_dlo_img` ; `setup` crée la carte, `_dig` marque les cases du tampon et leurs voisines, `clear` la rétablit, `_process` l'envoie avec `dep_tex`. [scripts/arena/arena.gd](scripts/arena/arena.gd) (`_build_ground`) : paramètre `rut_lo`.
  - [scripts/arena/arena_decor.gd](scripts/arena/arena_decor.gd) : `NT` 15 au Dôme, `KS`, `TR2`, `row_h(t)` (nouveaux) ; gradins, contremarches, escaliers, vomitoires, sièges et public suivent `row_h`.
- **Gradins.** Dôme seulement : 15 rangées au lieu de 14 (+ 1,4 m de profondeur). Les 8 premières contremarches gardent 0,95 m ; à partir de la rangée 8 (au-dessus des vomitoires) elles passent à 1,235 m (× 1,3). Haut des gradins + 2,66 m ; mur du fond, poteaux, toit et rampe de projecteurs suivent. Collisions, limites de l'aire de jeu, départs et IA inchangés. Aperçus `assets/ui/maps/dome.webp` et `docs/maps/dome.webp` régénérés. Les autres arènes gardent leurs gradins.
- **Tests web Low** (`dome_cost_web.js`, un seul banc à la fois, ms par image, ancien `main` / `main` / après) : poursuite 635 / 647 / 378, piste 591 / 479 / 338, rasante 475 / 444 / 332, mobilier 657 / 574 / 411, tribune 478 / 573 / 383 ; moyenne 567 / 543 / 368, soit − 32 % par rapport à `main`. Part du sol 108 à 182 ms (220 à 383 sur `main`). 0 erreur de console. Bruit de mesure de l'ordre de ± 20 à 40 ms.
- **Image.** Optimisation seule contre `main`, même géométrie (copie de travail avec les gradins et les ombres de `main`), quatre vues fixes : écart moyen 0,16 à 0,58 / 255, 99e centile 1 à 4, 0,17 à 0,72 % de pixels à plus de 6 ; sur la vue rasante, regardée de près, ce sont des bottes déplacées d'un lancement à l'autre. La vue poursuite (caméra du jeu, placée différemment à chaque lancement) n'est pas comparable.
- **Tests Godot Low** (`dome_shots.gd`, même jour, même machine, `main` puis après) : image moyenne 469,0 → 455,2 ms, virage 421,5 → 396,0 ms (médiane 422,8 → 397,0), 0 à-coup, 650 → 656 commandes de dessin, 764 093 → 774 421 primitives ; pas de surcoût malgré la rangée en plus, gain dans le bruit. Ce jour-là la machine rend Godot environ 2,4 fois plus lentement que la veille (193,7 ms) : seules les mesures du même jour se comparent. Ornières creusées en jeu visibles (vue rasante), mobilier 58 dont 30 bottes. `--import` sans SCRIPT ERROR ni SHADER ERROR.
- **Autres contrôles.** Banc web en mouvement (`dome_shots_web.js`, Low) : 0 erreur, ornières creusées en jeu visibles, mobilier 58 dont 30 bottes ; 640,6 ms en ligne droite et 822,6 en virage contre 786,4 et 665,0 sur `main` le même jour, scènes différentes (épave en feu dans le champ du virage après), non comparables. `dome_lines.py` : carte Godot identique à Python (49 138 pixels, 0 différent) ; carte web 3 503 pixels différents, les empreintes de roues déjà creusées à l'instant de la capture (3 124 sur `main`). `node --check` OK.
- **Limites.** Standard, High et xHigh non mesurés (web et Godot) : Low seulement, à la demande du propriétaire. Aucun appareil réel testé, le rendu logiciel amplifie le calcul par pixel. Le gain Godot Low n'est pas démontré au-delà du bruit. L'ombre en deux temps peut manquer une ombre plus fine que le noyau de filtrage. Le toit plus haut n'a pas été regardé depuis chaque caméra de jeu (départ, rasante, tribune, aérienne vus).
- **Reprise.** Sur le web, les maillages au-dessus de 2,5 m (gradins, public, toit) coûtent maintenant autant que le sable (75 à 145 ms) : prochain levier. Les mêmes réglages (filtrage des cartes de relief et de rugosité, ombre en deux temps, pas de reflet sur un sol mat) sont à mesurer arène par arène avant de les étendre.

## 22 décembre 2026 — Dôme · Écrans géants de tribune et panneaux publicitaires en haut des gradins (Godot et Web)

Claude Code · `feat/dome-sable` · base [b80ffe4](https://github.com/aqmtsoudage/Destruction-Fury/commit/b80ffe4) · suite de l'entrée « Dôme · Coût du sable réduit… gradins à 15 rangées » du 22 décembre · Web et Godot

- **Avant.** Au Dôme, seul écran : le cube suspendu au centre. Le mur du fond, entre le haut des gradins et le toit, était nu (les grands panneaux « DESTRUCTION FURY ! » des autres arènes n'y sont pas posés).
- **Demande du propriétaire.** « N'oublie pas écran géant panneau publicitaire dans le stade », précisé ensuite : ajouter au Dôme un écran géant et des panneaux publicitaires en haut des gradins, en plus de l'écran suspendu.
- **Godot, [scripts/arena/arena_decor.gd](scripts/arena/arena_decor.gd).** `_build_dome_boards` (nouveau, appelé par `_build_dome`) et `_board` (nouveau). Les travées droites sont les milieux de deux poteaux de toit voisins de même normale (même anneau `ring(DB + 0.25)` et même pas que les poteaux). Sur chaque grand côté, la travée la plus proche du milieu reçoit un écran de 13,4 x 6,7 m (texture `jumbo.png` et matériau du cube central) dans un caisson sombre de 13,7 m qui prend les quatre rangées du haut, de `row_h(NT - 4)` à 0,3 m sous le toit, avec un liseré turquoise sous l'écran. Les autres travées droites reçoivent un panneau éclairé de 10 x 2,5 m à 8 cm devant le mur du fond : un seul maillage, une case de `ads.png` par panneau (enseignes fictives déjà utilisées sur le bandeau), matériau propre qui ne défile pas, émission 0,25. Ni ombre portée ni collision.
- **Web, [docs/index.html](docs/index.html).** Même construction dans le bloc du Dôme (mêmes travées, mêmes cotes) : écran sur un clone du matériau du cube central (le clone ne suit pas le fondu du toit), caisson, liseré, panneaux en une seule géométrie sur une seconde texture du même canevas (`NFX.adsP`, redessinée avec le bandeau dans `drawTx` et après le chargement du logo), émission 0,35.
- **Résultat.** 2 écrans de tribune (nord et sud) et 12 panneaux (4 par grand côté, 2 par petit côté), aux mêmes places dans les deux versions. Aperçus `assets/ui/maps/dome.webp` et `docs/maps/dome.webp` régénérés.
- **Tests.** Captures Low regardées de près dans les deux versions (vue de départ) : écran et panneaux lisibles, à l'endroit, aucun poteau ni poutre au travers. Web Low (`dome_cost_web.js`) : 259 à 313 ms par image sur les cinq vues (332 à 411 avant l'ajout, écart dans le bruit de la machine), 0 erreur de console, `node --check` OK. Godot Low (`dome_shots.gd`) : image moyenne 383,1 ms, virage 321,5 ms, 0 à-coup, 639 commandes de dessin en vue aérienne (455,2 ms, 396,0 ms et 656 à la passe précédente du même jour) ; `--import` sans SCRIPT ERROR ni SHADER ERROR.
- **Limites.** La capture Godot regardée a été prise avec une émission des panneaux de 0,45 (orange délavé), ramenée ensuite à 0,25 : la valeur finale n'a été vue que sur l'aperçu de carte. Standard, High, xHigh et la variante de nuit non regardés. Le public et les sièges des quatre rangées du haut restent construits à l'intérieur des caissons (cachés, non retirés). Aucun appareil réel testé.
- **Reprise.** Si l'écran paraît petit depuis la piste, il ne peut s'élargir qu'en prenant deux travées (un poteau et ses poutres à déplacer).
- **Fusion de `main` (900b598 : Rocheuse, menu et fiches, Tribu, Titan) dans la branche.** Seul log.md était en conflit, les deux côtés gardés ; `docs/index.html` fusionné sans conflit, aucun fichier d'arène touché par `main`. `node --check` OK, `--import` relancé ; le Dôme n'a pas été repassé au banc après cette fusion.

## 22 décembre 2026 — Cockpit web · Vue dégagée sur les 33 véhicules

Claude Code · `claude/vibrant-carson-9gq03c` · base `6c368c5` (main) · **web seulement**, Godot inchangé · suite de l'intégration de la vue intérieure dans la version web ; corrige la « paroi orange de l'habitacle » notée comme défaut du banc (« Vue cockpit web » plus haut) : le défaut était dans le jeu

- **Demande du propriétaire.** La vue cockpit web est bouchée par la carrosserie ; la régler pour que jouabilité et visibilité soient correctes sur tous les véhicules.
- **Avant (`6c368c5`).**
  - Sur presque tous les modèles, les vitres sont un verre opaque posé sur une coque pleine. Vus du siège, la peinture et sa doublure bouchaient pare-brise et vitres latérales. Seul `g1` avait une découpe, écrite à la main ; `wg`, `sp`, `rr`, `p9` et `gt` sont ouverts d'origine.
  - Même vitre ouverte, le ciel de toit, la traverse d'arceau et les pare-soleil descendaient dans le champ de vision, et l'œil était mal placé selon le modèle.
  - En Fury, les trois barres de protection du pare-brise passaient à hauteur d'horizon.
  - Le plancher du kit était invisible du siège (faces tournées vers le bas) : pneus, moteur et vide visibles sous la planche de bord.
- **[docs/index.html](docs/index.html)** :
  - `ckWin` (nouvelle) : trie les vitres du modèle par morceau de maillage, mesure le pare-brise devant le conducteur et dessine un masque de 256 × 256 (pare-brise et côtés), une fois par modèle. Aides : `ckRas`, `ckPack`, `ckNotch` (comble l'échancrure du verre à l'embase du rétroviseur).
  - `ckCut` et `CKCUT` (nouvelles) : retirent au dessin la tôle, la doublure et les garnitures devant les vitres, en vue cockpit seulement et sur les matériaux de la seule voiture suivie. Le verre intérieur transparent, avec ses fissures, prend leur place. Remplacent `ckGolfWindow`, retirée.
  - `ckFit` : œil placé d'après le pare-brise mesuré ; `up`, pente du regard vers le haut du pare-brise.
  - `ckHead`, `ckCage`, pare-soleil et rétroviseur : tenus au-dessus de cette pente. Pas de doublure sur les rétroviseurs extérieurs.
  - `ckShared` : plancher visible du siège. `cockpit` : tablier ajouté entre le plancher et la planche de bord.
  - Barres de pare-brise Fury (constructeur de `Car`) : marquées `ckBar`, cachées en vue cockpit, visibles de l'extérieur.
  - `CKPANE.dt` : le modèle de `dt` n'a pas de vitre dans la portière avant (tôle pleine, visible aussi de l'extérieur). Ouverture vue du siège seulement ; modèle inchangé.
- Modèles, équilibre et vue extérieure inchangés.
- **Tests** (Chromium, rendu logiciel).
  - Cockpit seul, tous les kits montés, part dégagée devant le pilote : 33 véhicules sans erreur de console. Standard Classique 640 × 360 : 97 % en moyenne, 82 % au minimum (`sd`, capot et prise d'air). xHigh Fury : 90 % en moyenne, 76 % au minimum (`sd`, moteur sur le capot). Vue libre jusqu'à 11,7° au moins au-dessus de l'horizon. Low Fury et portrait 360 × 640 : 33 sur 33 dégagés, mesurés juste avant `ckNotch`, non relancés depuis.
  - Parties réelles au Stade : `rc`, `sp`, `tg`, `ra` (Standard), `mk`, `bs` (xHigh), `ht`, `dt` (Standard, Fury). Vue neuve, chocs avant et latéral avec capot et portières arrachés, passage en vue extérieure puis retour : aucune erreur, découpe coupée hors cockpit, aucun matériau partagé avec les adversaires.
  - Vue extérieure de `rc`, `g1`, `mk`, `bs`, `dt`, `x4` (Standard, Fury) : 0 pixel différent avec `6c368c5`.
  - `web_test.js` `avant`, `cote`, `arrach` : OK pour `rc` et `ht` en Standard. `test_web_vehicle_packages.js` et `test_dfv_packages.py` : OK.
  - Coût d'une image du cockpit seul, 960 × 540, Standard : `rc` 183 → 209 ms, `x4` 175 → 229 ms, `bs` 64 → 106 ms. Il vient surtout du verre transparent et du capot redevenu visible, le reste de la découpe. Vue extérieure : 34 → 35, 28 → 28 et 78 → 81 ms. Appels de dessin : 110 → 100, 111 → 107, 69 → 69. Masque : 35 à 76 ms, une fois par modèle.
- **Limites.**
  - iPhone, Safari et GPU réels non testés ; fluidité réelle en vue cockpit non mesurée.
  - Bords du montant avant un peu dentelés sur `tg` et `cy`.
  - La vue latérale gauche reste étroite sur `cp`, `sp` et `g1` avec le kit Fury (pots d'échappement, plaques et arceau).
  - Vue cockpit de Godot non contrôlée dans cette mission.
- **Prochaine action.** Contrôle par le propriétaire sur iPhone et PC, puis décision de PR.

## 22 décembre 2026 — Cockpit · Quatre ambiances d'intérieur, une par famille

Claude Code · `claude/vibrant-carson-9gq03c` · base `67d128b` (branche, avec `main` fusionné) · **web et Godot** · suite de « Cockpit web · Vue dégagée sur les 33 véhicules »

- **Demande du propriétaire.** Améliorer les intérieurs (plastiques des tableaux de bord, tissus), avec 3 ou 4 intérieurs par catégorie et non par modèle, sans demander trop de ressources.
- **Avant (`67d128b`).** Une seule planche de bord pour les 33 véhicules, grain trop fin pour se voir, façades et plafond presque noirs, portières en tôle nue. Sur le web, la doublure de tôle perdait ses détails : `clone()` de three.js r128 remet `defines` à zéro.
- **Familles.** Voitures : sport, gaine cousue de rouge, carbone, maille technique. 4x4 et SUV : façade sable, toile kaki, gants fauves. Camions et car : gris bleu, moquette à motifs, combinaison orange. Classics : gaine brune, noyer, tôle à la couleur de la caisse, écossais.
- **[tools/blender/blend_cockpit.py](tools/blender/blend_cockpit.py)** — Quatre planches (`build_dash_car`, `_x4`, `_truck`, `_classic`), chacune cuite seule et exportée dans son fichier `dash_<famille>.glb` ; manches plissées avec bande (`build_sleeve`). La planche commune quitte `cockpit.glb`.
- **[tools/blender/post_cockpit.py](tools/blender/post_cockpit.py)** — `trims` : quatre tissus et deux placages de 512 px raccordables, dessinés par calcul, sans image source ni marque.
- **[docs/index.html](docs/index.html)** — `CKF`, `ckFam`, `ckLoad` (une ambiance chargée à la fois, nouvel essai si le téléchargement échoue), `ckGlb` et `ckTex` (sortis de `CKP`), `ckShared` par famille, `ckStd` et `ckPatchK` (tuile de couleur, couture `CKSEW`, reflet du tissu, poussière en High et plus), `ckPatchL` (ciel de toit en tissu, panneau de portière cousu ; apprêt et rouille calculés en High et plus), `ckAO` (lumière du ciel renvoyée par l'habitacle), `cockpit` (copie de la doublure corrigée, pièces dessinées avant la doublure), `preload` et `startGame` (attente de l'ambiance).
- **[scripts/vehicle/car_cockpit.gd](scripts/vehicle/car_cockpit.gd)** — `FAMILIES`, `family`, `_load_kit` par fichier, `_family_mats`, `_bounce_upd` (suit météo et nuit), garnitures dans `_line_body`, `_texture` (mipmaps ajoutés aux tuiles importées sans). **[shaders/cockpit.gdshader](shaders/cockpit.gdshader)** et **[shaders/cockpit_liner.gdshader](shaders/cockpit_liner.gdshader)** : mêmes effets que sur le web.
- Low : planche et couleurs de la famille, sans texture. Modèles des véhicules, équilibre et vue extérieure inchangés.
- **Poids par véhicule.** Un kit et une planche : 0,99 à 1,05 Mo, contre 1,08 Mo. Tissu et placage : 66 à 126 Ko de plus, absents en Low.
- **Tests web** (Chromium, rendu logiciel).
  - Part dégagée devant le pilote, 33 véhicules, avant → après : Standard Classique 96,7 → 96,7 % (minimum 82 %) ; xHigh Fury 90,3 → 90,3 % (minimum 76 %) ; Low Fury 89,9 → 90,1 % ; portrait 96,4 → 96,6 %. Standard relancé sur le code final ; les trois autres mesurés avant l'ordre de dessin et la poussière réservée à High, sans effet sur la découpe. Aucune erreur de console.
  - Coût d'une image du cockpit, 960 × 540, Standard, anciennes et nouvelles pages chronométrées à tour de rôle : `rc` 217 → 173 ms, `x4` 216 → 216, `bs` 121 → 119, `g1` 145 → 157.
  - Parties réelles au Stade avec dégâts puis retour en cockpit : `rc`, `g1` (Standard), `tr` (Standard, Fury), sans erreur. Vue extérieure en Fury de `rc`, `x4`, `bs`, `g1` : 0 pixel différent.
  - `web_test.js` `avant`, `cote`, `arrach` (`rc`, `x4`), `test_web_vehicle_packages.js`, `test_dfv_packages.py` : OK.
- **Tests Godot 4.7** — `cockpit_match.gd` OK : `rc` (High), `tr` (High), `x4` (xHigh, Fury), `wg` (Low, Nawak). Images en rendu Mobile, Vulkan logiciel, Standard, sans erreur de shader : `g1` et `x4` avec les réglages finaux, `rc` et `tr` juste avant le dernier réglage de lumière et de trame.
- **Limites.**
  - iPhone, Safari et GPU réels non testés ; fluidité réelle non mesurée ; coût d'une image non mesuré sous Godot.
  - `cockpit_fit.gd` échoue à la ligne 24, au même endroit avant et après cette modification : le test n'admet que `wg` sans découpe de pare-brise.
  - Dans Godot, la vitre latérale du conducteur reste opaque sur `x4` et `g1`, comme avant : la découpe des vitres latérales n'existe que sur le web.
- **Prochaine action.** Contrôle par le propriétaire sur iPhone et PC, puis décision de PR.

## 22 décembre 2026 — Cockpit · Montants garnis, arceau noir, vitres latérales ouvertes dans Godot

Claude Code · `claude/vibrant-carson-9gq03c` · base `b2a0bd0` (branche, avec `main` fusionné) · **web et Godot** · suite de « Cockpit · Quatre ambiances d'intérieur », dont les deux limites Godot sont levées

- **Demande du propriétaire.** Corriger les deux défauts Godot signalés, garder les tableaux de bord, refaire les montants et les renforts peints, jugés laids, puis PR et fusion.
- **Avant (`b2a0bd0`).** Arceau-cage et montants à la couleur de la caisse, tubes en travers de la vue. Dans Godot, vitre latérale du conducteur bouchée par la tôle sur `x4` et `g1`, et `cockpit_fit.gd` en échec à la ligne 24.
- **[docs/index.html](docs/index.html)**
  - `ckTrim` (nouvelle) : garniture moulée balayée le long du bord mesuré du pare-brise, montants et haut, dans la matière de la famille (`ck_pillar`), cousue pour les voitures et les Classics. Une géométrie par modèle.
  - `ckCage` : demi-arceau noir satiné, derrière le pilote seulement. Plus aucun tube devant les yeux.
  - `ckPatchL` : doublure garnie, sans peinture ni rouille ; ne déborde plus sur le capot. `ckCut` : tôle peinte des montants et cadres de porte vue du siège à la teinte de la garniture. `ckStd`, `ckPatchK` : option `near`. `ckWin` : bord mesuré (`rim`).
  - `cockpit` : rétroviseur posé devant le bandeau, sur la ligne haute du pare-brise.
- **[scripts/vehicle/car_cockpit.gd](scripts/vehicle/car_cockpit.gd)**
  - `_window`, `_panes`, `_pane`, `_raster`, `_notch`, `_pack`, `_set_window` : découpe du pare-brise et des vitres latérales d'après le verre du modèle, comme sur le web.
  - `_fit`, `_behind`, `_side_at` : œil placé selon les règles du web. `_trim`, `_smooth`, `_cage`, `_line_body` : mêmes garnitures, arceau et teintes que le web.
- **Shaders Godot.** `cockpit_window.gdshaderinc` (texture des vitres, rectangles avant et côtés), `car_paint.gdshader` (teinte des montants), `cockpit_liner.gdshader` (montants, limite avant), `cockpit.gdshader` (`near_k` ; éclats de peinture de l'ancien arceau retirés).
- **[tools/regression/cockpit_fit.gd](tools/regression/cockpit_fit.gd)** réécrit : 33 véhicules en High et xHigh, part de tôle restant devant le pare-brise et les vitres latérales (moins de 3 %), garniture présente ; code de sortie non nul en cas d'échec. L'ancien test n'admettait que `wg` sans découpe. **`cockpit_match.gd`** adapté à la nouvelle texture.
- Tableaux de bord, modèles des véhicules, équilibre et vue extérieure inchangés.
- **Tests Godot 4.7.**
  - `cockpit_fit.gd` : OK, 33 véhicules, High et xHigh, 0 % de tôle devant les vitres. Contre-épreuve sans la découpe latérale : le test signale bien `x4` et `g1`.
  - `cockpit_match.gd` : OK pour `rc` (High), `tr` (High), `x4` (xHigh, Fury), `wg` (Low, Nawak).
  - Images en rendu Mobile, Vulkan logiciel, Standard : `rc`, `rr`, `mx` au réglage final ; `x4`, `sp`, `g1`, `tr`, `p9`, `wg`, `mk` avant la retouche du bandeau et du rétroviseur.
- **Tests web** (Chromium, rendu logiciel).
  - Part dégagée devant le pilote, 33 véhicules, avant → après : Standard Classique 96,7 → 96,5 % (minimum 82 → 78 %, `sd`) ; xHigh Fury 90,3 → 90,1 % (minimum 76 → 73 %, `sd`) ; Low Fury 90,1 → 89,9 % ; portrait 96,6 → 96,5 %. Low et portrait mesurés avant la retouche du bandeau. À gauche : 61 → 56 % en Standard, 51 → 52 % en xHigh Fury.
  - Coût d'une image du cockpit, 960 × 540, Standard, anciennes et nouvelles pages chronométrées à tour de rôle : `rc` 174 → 180 ms, `x4` 202 → 213, `g1` 132 → 142, `bs` 113 → 130.
  - Parties réelles au Stade avec dégâts puis retour en cockpit : `rc` (Standard), `x4` (High), `bs` (Standard, Nawak), sans erreur. Vue extérieure en Fury de `rc`, `x4`, `bs`, `g1`, `p9`, `mk` : 0 pixel différent.
  - `web_test.js` `avant`, `cote`, `arrach` (`rc`, `x4`), `test_web_vehicle_packages.js`, `test_dfv_packages.py` : OK.
- **Après fusion de `main` `53a25c8`** (`jp`, `mk` et `mv` refaits, menu, Dôme), seul `log.md` en conflit, entrées des deux branches gardées.
  - Godot : `cockpit_fit.gd` OK, 33 véhicules, High et xHigh ; `cockpit_match.gd` OK pour `jp` (High), `mv` (xHigh, Fury), `mk` (Low, Nawak) ; images `jp` et `mv` en rendu Mobile.
  - Web : 33 véhicules, Standard Classique 96,5 % (minimum 78 %), Low Fury 89,9 % (minimum 72 %, `sd`) ; parties réelles avec dégâts `jp` (Standard) et `mv` (High, Fury) sans erreur ; `test_web_vehicle_packages.js` et `test_dfv_packages.py` OK. xHigh Fury et portrait non relancés après la fusion.
- **Limites.**
  - iPhone, Safari et GPU réels non testés ; fluidité réelle non mesurée ; coût d'une image non mesuré sous Godot.
  - Godot : la découpe des vitres prend 64 à 278 ms, une fois par modèle, à la première vue cockpit (48 à 83 ms avant).
  - `cy` : bord du toit un peu dentelé au-dessus de la vitre du conducteur, déjà présent.

## 22 décembre 2026 — Bouseux (pk) · Courbes du plan reprises, panneaux arrachés à bords francs, dégâts vérifiés dans Godot en Low

Claude Code · `claude/sharp-shannon-1f2uzd` · base `bd91496` (fusion de main `cf32d9b`) · web et Godot, `pk` seul · suite de « Bouseux (pk) · Caisse en surface continue… » (écarts restants et « Regarder `pk` sur une machine avec Godot »)

- **Demande du propriétaire.** Reprendre ce qui n'était pas atteint, contrôler au moins les dégâts en Low dans Godot, puis PR et fusion.
- **Avant.** Sur 80 courbes du plan (39 mesurées à la passe précédente) : médiane 7,6 mm, moyenne 13,1 mm, 48 sous 10 mm (60 %). Dans Godot en Low, capot, portes et ailes arrachés avaient un bord en dents de scie, et la porte découpée s'arrêtait 10 cm avant son joint arrière.
- **`tools/blender/blend_cars.py`.**
  - `PkCab`, `PkBed`, `PkBar`, `PK_C` : galbe du pare-brise, pavillon, contours des vitres, élargisseurs, flancs rentrés vers le hayon, fente et bas du pare-chocs, nervures et caissons du plancher de benne.
  - `hullfix_pk`, `pk_x` : optiques avant et arrière, clignotants, plaques, baguettes, poignées, joints de capot, de portes et de hayon posés sur le plan ; rétroviseurs reculés de 52 mm et élargis (vues de côté et de face) ; fond noir de cabine/benne jusqu'aux flancs.
  - `pk_cut` (nouvelle fonction) : arêtes tracées dans la tôle là où le jeu découpe capot, portes et ailes (`_cut_panels` et son équivalent web) ; la pièce arrachée a un bord droit au lieu d'un triangle sur deux.
  - Fiche `pk` : `seamsm` reçoit le joint arrière de porte, `hoodhw` suit le joint du capot. Aucun équilibrage touché.
- **Paquets et fiche.** `docs/veh/{std,xq}/pk.dfv.gz` (718 104 et 1 785 507 octets), `assets/vehicles/pk.glb`, `assets/vehicles/xq/pk.glb`, entrée `pk` seule de `vehicles_meta.gd`. Triangles : 77 709 → 81 316 en Standard, 217 570 → 221 854 en xHigh, 51 groupes. Fiche du menu refaite (`docs/fiches/pk*.webp`, `assets/ui/fiches/pk*.res`).
- **Mesures (800 px/m).** Silhouettes : profil 0,9853, face 0,9896, dos 0,9862, dessus 0,9858 (avant : 0,9872, 0,9894, 0,9864, 0,9877 ; les rétroviseurs reculés coûtent sur le dessus). Courbes : médiane 2,5 mm, moyenne 5,6 mm, 35 sous 2 mm, 49 sous 4, 71 sous 10 (89 %). L'axe du plan, de travers de face (8 mm au plus) et de dessus (16 mm au nez), est redressé d'après ses propres lignes symétriques, avant comme après.
- **Tests réellement effectués.**
  - Godot 4.7 stable officiel, Linux, rendu Compatibility logiciel (llvmpipe), Low, `damage_test` sur `pk` : avant, arriere, cote, coin, tonneau, gros, arrach, vide. Captures regardées, aucun `SCRIPT ERROR` ; second import complet sans `SCRIPT ERROR`. `rm` et `ht` passés sur `arrach` pour comparaison (même bord crénelé, non touché).
  - Web : captures `pk` en Low, Standard, High et xHigh, carrosserie et vitres nettes ; `web_test.js` en Standard : avant, arriere, cote, arrach, sans erreur de page.
  - `test_dfv_packages.py` et `test_web_vehicle_packages.js` : 33 modèles valides dans les deux qualités. `CHECKW` : WHEELCLASH 0 en std et xq. `node --check` du script de `docs/index.html` après la fusion.
- **Écarts restants (plus de 10 mm), vues du plan contradictoires entre elles.**
  - Dessus : pare-brise 43 et 34 mm, rétroviseurs 29 et 22 mm, lignes de toit 23 et 18 mm. Cette vue place l'habitacle 40 à 48 mm plus en avant que le profil ; profil, face et dos sont gardés.
  - Profil : pli bas du pare-chocs 21 mm et contour 12 mm (la face le place plus haut). Dos : rétroviseur 15 mm (26 mm plus bas que de face).
  - Exclues : calandre et retrait du pare-chocs du plan (version 1992), plis de tôle sans bord, crochets.
- **Limites.** GPU réel, rendu Mobile de Godot, qualités Standard à xHigh de Godot, iPhone et Safari non testés ; fluidité non mesurée.
- **Prochaine action.** Aucune en attente sur `pk`.

## 22 décembre 2026 — Titan (mk) · Feux arrière arrachés d'un bloc et jante en étoile dans Godot

Claude Code · `claude/jolly-pasteur-pb8ms0` · base [900b598](https://github.com/aqmtsoudage/Destruction-Fury/commit/900b598) · suite de « Titan (mk) · Contrôle des chocs » (deux limites notées dans cette entrée) · Web et Godot

- **Demande du propriétaire.** Corriger les diodes arrière qui restent sur le boîtier et la jante du Titan absente de Godot, puis PR et fusion si tout est bon.
- **Avant (`900b598`).** Diodes en J, rappel latéral et recul exportés en pièces fixes (`static`, matières `tlmk` et `revmk`) : ils restaient sur le boîtier, feu parti. Dans Godot, `WheelMesh.parts` montait la jante commune `rim_a` sur tous les véhicules ; la clé `rim` n'existait que sur le web.
- **Feux.**
  - **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)** : `unite` (nouvelle) réunit plusieurs objets en une surface. Dans `mk_x`, les diodes sont soudées au verre et prises dans un point rouge vif de `lamp_tail.jpg`. D'un seul tenant, car un feu de plus de deux morceaux est traité comme des barrettes séparées et ne pend plus à ses fils. Dans `export`, un objet `tlsub` donne un groupe `lsub`, qui porte la clé et le pivot du feu le plus proche : c'est le recul, dont le blanc ne peut pas venir de la matière rouge du feu.
  - **[docs/index.html](docs/index.html)** (`buildV`), **[scripts/vehicle/car_damage.gd](scripts/vehicle/car_damage.gd)** (lecture du modèle, `_lens_copy`) : un groupe `lsub` devient enfant du bloc optique ; il pend, tombe et part avec lui. **[tools/dfv_to_glb.py](tools/dfv_to_glb.py)** (`convert`) : pivot des `lsub`.
- **Jante (Godot).**
  - **[scripts/data/vehicle_types.gd](scripts/data/vehicle_types.gd)** : `"rim": "mk"` pour `mk` seul. `assets/textures/rim_mk.jpg` : copie de `docs/tex/rim_mk.jpg`.
  - **[car_mats.gd](scripts/vehicle/car_mats.gd)** (`rim_own`, nouvelle), **[wheel_mesh.gd](scripts/vehicle/wheel_mesh.gd)** (`parts`, paramètre facultatif `own`), **[car.gd](scripts/vehicle/car.gd)** (`rim_own`, `_build_wheels`), **[car_corners.gd](scripts/vehicle/car_corners.gd)** (`wheel_disc` et bras de roue) : mêmes réglages que `rimMat` du web, sans relief. En rendu Compatibilité, les creux restent peints : leur teinte est trop proche de celle des branches pour les percer sans trouer la jante ; ni disque ni étrier derrière. Mode Fury et autres véhicules : jante commune, inchangée.
- **Paquets `mk`** std et xHigh, deux .glb, `vehicles_meta.gd` et fiche du menu régénérés. Triangles 29 847 → 29 859 en Standard, 140 839 → 140 667 en xHigh ; 69 groupes. Masse, moteur, boîte et adhérence inchangés.
- **Tests, avant fusion de `main`.**
  - Web, `mk`, Low et xHigh : `avant`, `arriere`, `cote`, `coin`, `tonneau`, `gros`, `phare`, `pc`, `retro`, `roue`, `arrach`, `petit`, 0 erreur de page. Gros plans du feu arrière intact, pendant et arraché dans les deux qualités (banc temporaire, hors dépôt) : diodes et recul suivent le bloc, boîtier nu.
  - Godot 4.7, copie hors dépôt, rendu Mobile (Vulkan logiciel), Low : les mêmes chocs plus `vide` (`VIDE mk` : 0 morceau), 13 images, 0 erreur ; mêmes gros plans du feu ; roue avant et profil. Compatibilité (OpenGL logiciel), Low : roue de `mk` et de `x4` (jante commune, percée), roue arrachée, `mk` en mode Fury.
  - `CHECKW=1` : `WHEELCLASH mk 0` dans les deux qualités. `test_dfv_packages.py` : 33 + 33. `test_web_vehicle_packages.js` : OK.
- **Fusion de `main`** (Dôme, cockpit ; `cf32d9b`) : seul `log.md` en conflit, `blend_cars.py` inchangé côté `main`, donc pas de réexport. Recontrôle : web Low et xHigh `feu`, `cote`, `arriere`, `arrach` ; Godot Low `feu`, roue, `arriere`, `cote`, `vide` : 0 erreur ; paquets 33 + 33, 4 cas web OK.
- **Constaté hors périmètre.** `web_test.js` s'arrête en erreur sur `vide`, sur `main` aussi : aucune caméra n'y est prévue pour ce choc.
- **Limites.** Godot non contrôlé en Standard ni xHigh. FPS et mémoire non mesurés. La jante des autres véhicules reste commune dans Godot.
- **Fusion.** Demandée par le propriétaire si le contrôle est bon.
- **Prochaine action.** Regarder `mk` dans Godot en Standard et xHigh.

## 22 décembre 2026 — Titan (mk) · Roue de secours transparente

Claude Code · `claude/jolly-pasteur-pb8ms0` · base [77aabaa](https://github.com/aqmtsoudage/Destruction-Fury/commit/77aabaa) · suite de la PR 171 · Web et Godot (modèle seul)

- **Demande du propriétaire.** Roue de secours à moitié transparente en jeu : corriger et fusionner.
- **Avant (`77aabaa`).** Faces du pneu de secours tournées vers l'intérieur et pneu ouvert côté jante. Le jeu ne dessine qu'un côté des faces : on voyait la carrosserie à travers. Blender dessine les deux côtés, le défaut n'y apparaît pas ; il se voyait sur les captures de jeu des contrôles précédents et n'avait pas été relevé.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)** (`spare_mk`, `mk` seul) : couture du pneu soudée, bande de fermeture côté jante, faces orientées vers l'extérieur.
- **Paquets `mk`** std et xHigh, deux .glb et fiche du menu régénérés. Triangles 29 859 → 29 955 en Standard, 140 667 → 140 763 en xHigh ; 69 groupes.
- **Tests.**
  - Orientation des pièces des deux paquets : le pneu de secours était la seule pièce pleine retournée ; il est fermé et bien orienté. Restent signalées des coques minces ouvertes (vitres de custode et leur cadre), sans défaut visible sur les captures.
  - Web, Low et xHigh : vue arrière intacte et choc `arriere`, 0 erreur. Godot 4.7, Low, rendu Mobile : roue de secours vue des deux côtés, `arriere`, `vide` (`VIDE mk` : 0 morceau), 0 erreur.
  - `WHEELCLASH mk 0`. Paquets 33 + 33, 4 cas web OK.
- **Limites.** Godot non contrôlé en Standard ni xHigh. Autres véhicules non passés à ce contrôle d'orientation.
- **Fusion.** Demandée par le propriétaire.

## 21 décembre 2026 — Peinture · Finitions, numéro du toit retiré, pose sur toutes les carrosseries, nouvelles peintures

Claude Code · `claude/beautiful-darwin-3kydvx` · base `0504114` · Web et Godot · une PR, pas de fusion

- **Avant.** Une seule finition de carrosserie (vernis 0,85, métal 0,35, rugosité 0,38 ; Fury : 0,3 / 0,7 sans vernis), un numéro de course peint sur le toit en plus des portières, 13 couleurs gratuites en Classique (12 Fury, 10 Nawak) et 5 peintures premium (4 en Fury). Le corps de mv (et en grande partie de rm) était rendu noir dans les deux versions (faces retournées vers l'intérieur, que les shaders peignent en intérieur sombre) ; même défaut sur la housse de roue de secours de ml.
- **Finitions (cosmétique : masses, couples, adhérence, points de vie et prix inchangés, `PREMIUM_PRICE` reste 150).**
  - [scripts/data/shop.gd](scripts/data/shop.gd), `FINISHES` (`FIN` du web) — Vernie (réglages d'avant), Métallisée, Nacrée, Candy, Satinée, Mate, Caméléon, et Patinée (celle du mode Fury) : métal, rugosité, vernis et sa rugosité, paillettes, second ton (quantité et exposant de l'angle rasant), force et flou des faux reflets du rendu Compatibilité (`es`, `eb`). `free_finish`, `finish(mode, couleur)` et `premium(mode)` (Nawak reprend les premium de Classique, comme le web).
  - [scripts/vehicle/livery.gd](scripts/vehicle/livery.gd), `player` et nouvelle `finish` — la livrée porte `f` et `t2` ; `apply` pose la finition après les réglages Fury. Low : ni vernis, ni paillettes, ni second ton ; Standard : vernis ; High et plus : paillettes et second ton. Le caisson (`cargo`) garde la Vernie (Patinée en Fury), sans dépasser le vernis de la finition.
  - [shaders/car_paint.gdshader](shaders/car_paint.gdshader) — uniformes `env_fin`, `fin_shift`, `tone2`, `cargo_fin` ; second ton à l'angle rasant (High et plus, hors caisson) ; faux reflet du vernis calculé sur la normale lisse du vernis (pas celle des paillettes), multiplié par `env_fin` et plafonné à 1 à l'angle rasant (un vernis ne renvoie pas plus que le ciel) ; rouille mate ; brûlure : rugosité vers 0,9, métal, vernis, paillettes et reflet ramenés à 0 (aucun reflet sur la tôle brûlée, rouillée, sale ou rayée ; boue, suie et dégâts restent au-dessus).
  - [shaders/car_env.gdshaderinc](shaders/car_env.gdshaderinc), `car_env` — `textureLod` au lieu de `texture(…, bias)` : à l'angle rasant le GPU choisissait des niveaux de mipmap trop fins (semis de points clairs). **Touche aussi** les faux reflets de `car_glass`, `car_metal` et `car_part` (rendu Compatibilité seulement).
  - [docs/index.html](docs/index.html), `FIN`, `finOf`, `liveryMat(…, lv)` et `LIV_GLSL` — mêmes valeurs ; LQ garde `MeshStandardMaterial` sans vernis (Mate et Patinée aussi) ; uniformes `uFn`, `uT2`, `uPc` (devenu `uPb` à la fusion de `7e5eeb3`), `uCf` (`uCf` et non `uCg`, déjà pris par la déformation du châssis, `chUni`) ; la mise à jour par image partait de la rugosité Fury/Classique codée en dur : elle part maintenant de celle de la finition (`userData.r0`, `m0`, `c0`), avec le même passage à la brûlure.
  - [tools/regression/paint_finishes_blender.py](tools/regression/paint_finishes_blender.py) (nouveau) — rendus Blender de référence des sept finitions (Principled complet, bloc commun : Noise Threshold, OIDN Albedo+Normal, Filter Glossy, albédo ≤ 0,8, ciel `gen_sky` en Background avec MIS) sur ht, x3 et tr, vues q, s, rq et gros plan du reflet d'horizon.
  - [tools/blender/prompts/rendu-vehicule.md](tools/blender/prompts/rendu-vehicule.md) — renvoi aux finitions et au banc de parité.
- **Numéro du toit retiré (les deux versions).** [scripts/vehicle/car_extras.gd](scripts/vehicle/car_extras.gd) : `roof_number` et `_num_shader` supprimés ; `shaders/car_num.gdshader` supprimé ; appel retiré de `Livery.apply`. Web : `numTex` devient `portNum` (portières seulement), maillage `dec` du toit supprimé. Les numéros des portières et le sélecteur « Numéro » restent. [guides/agents/interface.md](guides/agents/interface.md) : « numéros sur les portières ».
- **Nouvelles peintures.** `BODY` / `CUST_COL` : +10 couleurs gratuites en Classique et en Nawak, +6 en Fury (ΔE00 ≥ 12 avec toutes les couleurs du mode). `PREMIUM` / `PREM` : +11 en Classique (et donc en Nawak), +6 en Fury, réparties sur les finitions, noms français sans marque ; les cinq anciennes Classique et quatre anciennes Fury gardent leur couleur (clé d'achat `col:<couleur>` inchangée, sauvegardes identiques) et reçoivent une finition (Or et Acier brut métallisés, Violet nacré nacré, Kaki militaire mat, Sang séché satiné). Garage : [scripts/ui/ui_theme.gd](scripts/ui/ui_theme.gd) `finish_dot` (et `swatch(…, fin, t2)`), [scripts/ui/main_menu.gd](scripts/ui/main_menu.gd) `_dot` ; web `finBg` : chaque pastille montre sa finition. `Livery.random` et l'équilibrage ne changent pas.
- **Pose sur toutes les carrosseries (correction à la source).** [tools/blender/blend_cars.py](tools/blender/blend_cars.py) : constructeur de coque, après `recalc_face_normals`, orientation imposée vers l'extérieur (flux sortant positif ; sur une caisse ouverte `recalc_face_normals` pouvait tout retourner, cas de mv et rm) ; housse de roue de secours de ml (`lathe('sparec', …, closed=True)`). Réexport de mv, rm et ml seuls, Standard et xHigh (`EXPORT=1`, `XQ=1`, `pack_veh.py`, `dfv_to_glb.py`) : `docs/veh/{std,xq}/{mv,rm,ml}.dfv.gz`, `assets/vehicles/{,xq/}{mv,rm,ml}.glb`, `assets/vehicles/vehicles_meta.gd` (seul l'ordre des clés de matériaux bare/dcard/carpet change, contenu identique). Contrôlé : mêmes sommets à 1 mm près que les fichiers d'avant (grille de mv : ≈ 1 mm), en-têtes identiques, seuls l'ordre des faces, les normales et l'occlusion précalculée changent ; `WHEELCLASH 0` sur les trois ; part des faces de peinture tournées vers l'extérieur : mv 0,01 → 0,99, rm 0,20 → 0,76, housse de ml 0 → 1.
  - [scripts/vehicle/livery.gd](scripts/vehicle/livery.gd), nouvelle `door_fit` (appelée par `apply`) ; web : même calcul dans `Car` après `supBuild` (uniforme `uDoor`) — le rond du numéro de portière (cote du modèle : milieu du flanc, 84 % de sa hauteur, rayon 0,42 × hauteur de caisse) débordait de 2 à 12 cm sur le bas de caisse ou l'aile de ht, jp, mk, mv, pk, rc, sp, wg et x4 : il est ramené dans la découpe de la portière (panneau `door` des dégâts) qui le porte, à 3 cm des bords, rayon réduit si besoin ; sans portière découpée sous le rond (ou trop petite, rayon < 15 cm), la cote du modèle reste. Réglage de livrée, aucun réexport.
  - [shaders/car_paint.gdshader](shaders/car_paint.gdshader) `livery` et web `LIV_GLSL` — les bandes définies par la hauteur (bande latérale d3, liseré du deux tons d4, damier d5) s'effacent sur les faces presque horizontales (`1 − smoothstep(0,9 ; 0,97 ; |n.y|)` en normale du modèle) : la projection les étirait sur tout le dessus d'un caisson ou d'un pare-chocs (sd deux tons 48 % de surface étirée, tw bande 34 %, pk damier 13 %, ml 11 %). Le fond du deux tons reste ; le liseré XQ suit le même effacement.
  - [shaders/car_paint.gdshader](shaders/car_paint.gdshader) `livery` et web `LIV_GLSL` (numéro de portière) — le rond n'était peint que sur la tôle à plus de 84 % de la demi-largeur de caisse : la dépanneuse tw, dont la cabine est plus étroite que le plateau arrière, n'avait aucun numéro de portière (seulement celui du toit, retiré par cette refonte). Le rond se pose aussi sur une face tournée vers son côté (|n.x| > 0,7, au-delà de la moitié de la demi-largeur), sur les deux versions.
- **Bancs ([tools/regression/](tools/regression/)).** `paint_check.gd` / `.tscn` (Godot) et `paint_check_web.js` (web, Chromium sans fenêtre) : témoins de finitions, pose (deux couleurs témoins, six vues, passe d'identifiants de matériaux, d1–d5, peintures de guerre 1 et 2, skins de bétonnière), garage, toit, arène (ciel et météo, jour et nuit, trois niveaux de reflets). `paint_check.py` : `parite`, `pose`, `palette`, `arene`. Méthode de `pose` : pixel peint si l'écart entre les deux couleurs témoins dépasse 0,08 ou 30 % de la plus claire, masque érodé de 2 px ; pixels saturés ou noirs dans les deux rendus comptés à part (« indéterminés ») ; symétrie par F-mesure tolérante à 2 px (≥ 0,7) ; skins : changement sur les vitres, roues et optiques érodées, symétrie par profil continu (corrélation ≥ 0,7). Le banc web libère les textures de skins après chaque véhicule (fuite de ≈ 5 Go et perte du contexte WebGL sinon), écarte les panneaux masqués (`aD > 1.5`) dans la passe d'identifiants comme le jeu et cadre chaque véhicule sur le sol de sa carrosserie nue (la cuve de bétonnière décalait le cadrage).
  - Passe d'identifiants : la face arrière de la peinture est une classe à part (« intérieur », cyan) ; une vue où elle dépasse 15 % de la peinture visible signale une tôle retournée (c'est ce qui a trouvé mv, rm et ml). Les pièces qui suivent un ouvrant (`subs` des dégâts, poignées de portière aux noms générés) ne sont plus comptées comme peinture sur une surface interdite. Les traits de 1–2 px aux joints entre panneaux sont retirés par une ouverture 3×3 avant le comptage (valeur brute gardée dans le rapport). Les skins sont aussi rendus sans accessoires (gyrophare, cuve) pour juger la pose. Symétrie gauche/droite pour les décorations latérales seulement (d3, d4, d5, guerre 2) ; d1, d2 et guerre 1 sont jugées vue de dessus. Contrôle d'arrachement de panneaux : effets remplacés par un bouchon quand l'arène est absente. Le rond du numéro est jugé contre la découpe de la portière ; sans portière découpée, il est signalé « non vérifié par la géométrie ».
  - Passe d'identifiants : les classes autres que la peinture gardent les faces cachées de leur matériau d'origine (en double face, le ciel de toit de cy, tourné vers le bas, recouvrait le toit peint vu de dessus) ; les panneaux de carrosserie aux noms générés comptent comme peinture (Godot). Bande latérale : un trou ne compte que si la caisse couvre toute l'épaisseur de la bande ; vue de dessus, seules les décorations du dessus sont jugées en symétrie. Skins : un skin dont le dessin ne change aucun pixel est signalé « hors de la tôle peinte ». Écart accepté listé à part (`GAP_OK`) : bande latérale de mx absente de la toupie, plus étroite que la cabine (règle commune). Option `part=num` (numéro seul) dans les deux bancs.
- **Tests réellement faits (arbre avant la fusion de `main`, 30 véhicules).** Godot 4.7.2 (`paint_check.tscn`, rendu Compatibilité, llvmpipe) et Chromium sans fenêtre (SwiftShader), 4 cœurs, sans GPU.
  - Pose (`paint_check.py pose`, 120 jeux de mesures, Low et xHigh, deux moteurs) : 0 surface orpheline, 0 peinture sur une surface interdite, 0 panneau arraché mal peint ; pixels de carrosserie non peints 0,000 % au plus par vue après l'ouverture 3×3 (brut ≤ 2,38 %, traits d'un pixel aux joints, vérifiés à l'œil). 11 échecs, tous antérieurs à la refonte : dp numéro gauche coupé par la vitre basse de la portière (Godot et web) ; skins tow et vigil invisibles sur dp (benne en acier nu, pas en peinture ; Godot et web) ; skin mixer du web sur dp, mx et tw (le web remplace le modèle par l'ancienne caisse procédurale avec ce skin) ; vigil sombre sur sombre à la limite du seuil de symétrie (rd Godot 0,67, mx web 0,63). Écart accepté : bande latérale d3 de mx (toupie plus étroite que la cabine). Planche des numéros de portière (30 véhicules, Godot) : bs droite sur la porte vitrée pliante, bas du rond de rd caché par le bas de caisse.
  - Parité des finitions (`paint_check.py parite`, ht, x3, tr, sept finitions, 84 mesures par moteur) : Godot Compatibilité xHigh teinte 3,6° en moyenne (1 hors cible), luminance +3,0 % (−42 % à +30,6 %, 24 hors ±15 %), ordre de brillance Spearman 0,71 ; web xHigh teinte 1,4° (0 hors cible), luminance −14,3 % (−39,6 % à +17,9 %, 46 hors cible), Spearman 0,75. En Low (sans vernis ni second ton, voulu) : caméléon et nacrée hors teinte (jusqu'à 50°).
  - Toit : nœuds du numéro absents en Godot (Compatibilité q0) et dans le web (q0, q3). Garage Godot 720 × 405 et 390 × 844, web aux deux tailles : pastilles lisibles, pas de débordement.
- **Limites.** Pas une calibration colorimétrique entre moteurs : Blender (Cycles, ciel `gen_sky`), Godot et three.js n'ont ni le même ciel, ni la même exposition, ni le même tonemapping ; les écarts sont mesurés, pas annulés. Rendus logiciels seulement (Godot llvmpipe en Compatibilité et lavapipe en Mobile, Chromium SwiftShader) : rien sur GPU réel, ni Safari iOS, ni Mac. Le flou des reflets dépend des mipmaps du ciel de chaque plateforme.
- **Fusion de `main` (`eeacba6`) dans la branche.** Conflits dans `docs/index.html` (`catalogOf` de `main` gardé avec `CUST_COL` et `finBg` de la refonte) et `log.md` (entrées des deux côtés conservées). `main` ajoute gt, g1 et p9 (33 véhicules) et le module [Peintures des carrosseries](tools/blender/prompts/peintures-vehicule.md) ; mv, rm et ml n'y changent pas. Vérifié : `node --check` sur le script principal.
- **Envers de la tôle sans livrée (Godot).** [shaders/car_paint.gdshader](shaders/car_paint.gdshader), `fragment` : `livery()` n'est plus appliquée sur les faces arrière (`FRONT_FACING`), qui gardent la couleur de base assombrie. Avant, 20 % de la livrée (bandes, deux tons, numéro, skin) restaient sur l'envers de la tôle : le banc de pose l'a trouvé sur p9 vu de dessus (double bande 2,4 %, bande centrale 2,7 %, deux tons 97 % des pixels changés hors carrosserie, à travers la lunette). Le web peignait déjà l'envers d'un gris constant : les deux versions concordent. Banc : docstring de `body_mask` ([tools/regression/paint_check.py](tools/regression/paint_check.py)) mise à jour. Contrôle en cours (pose q3 et q0 des 33 véhicules, deux moteurs).
- **Planches du banc.** [tools/regression/paint_check.py](tools/regression/paint_check.py), `_font` : étiquettes en Barlow Condensed du jeu (`assets/fonts`) ; la police par défaut de Pillow n'a pas « é » (« Métallisée », « Nacrée » illisibles). Aucun effet sur les mesures.
- **Bancs d'arène : temps clair et heure réellement imposés.** [tools/regression/paint_check.gd](tools/regression/paint_check.gd) `_load_arena` : `Main._ready` remet `Weather.force` à zéro, donc le temps et l'heure venaient des réglages (pluie tirée au hasard en High et xHigh, « nuit » rendue de jour en Mobile) ; le banc pose aussi `night` et `weather` dans les réglages en mémoire (`Main.no_save`). [tools/regression/paint_check_web.js](tools/regression/paint_check_web.js) : `bf_wx` = `clear` (la pluie apparaissait aussi côté web). Rendus d'arène relancés.
- **Paillettes du web atténuées sous le pixel (comme Godot).** [docs/index.html](docs/index.html), `livCompile` (paillettes de normale `LIVHQ`, 240 cellules par mètre, et éclats du spéculaire `LIVXQ`, 380 par mètre) : facteur `clamp(1.6 − |fwidth|, 0, 1)` de `car_paint.gdshader` ; `liveryMat` active les dérivées dès High (`HQ`, avant `XQ` seulement). Avant, à la distance de la caméra de poursuite, les cellules passaient sous le pixel et la caisse se couvrait d'un semis de points blancs en xHigh, plus fort avec les finitions à paillettes (Métallisée, Candy, Nacrée : facteur jusqu'à 2 sur les éclats) ; il existait déjà avant la refonte sur toutes les couleurs. Godot l'atténuait déjà. Rendus web témoins et d'arène relancés ; la pose web (passe d'identifiants en couleurs plates) a été mesurée avant ce changement, qui ne touche que les paillettes.
- **Reprise intermédiaire (faite depuis : voir plus bas).** Branche `claude/beautiful-darwin-3kydvx`, travail non fusionné. Prochaine étape : fusionner `main` (nouveaux véhicules g1 et p9), relancer `paint_check` (pose q0 et q3) sur les 32 véhicules, puis les mesures restantes (FPS avant/après, arène, toit en Mobile) et compléter ce journal.
- **Tests sur l'arbre fusionné (`eeacba6` + branche, 33 véhicules).** Intel Xeon 2,3 GHz, 4 cœurs, 15 Go, sans GPU ; Godot 4.7.2 en Compatibilité (OpenGL logiciel llvmpipe) et en Mobile (Vulkan logiciel lavapipe) ; Chromium sans fenêtre (SwiftShader). Arbre « avant » : `eeacba6` dans un arbre de travail à part, avec les mêmes bancs.
  - Pose (`paint_check.py pose`, 132 jeux de mesures : 33 véhicules, Low et xHigh, deux moteurs) : 0 surface orpheline, 0 peinture sur une surface interdite, 0 panneau arraché mal peint, pixels de carrosserie non peints 0,000 % au plus par vue ; intérieur visible au plus 7,24 % (jp, vue avant, Godot Low). 11 échecs, les mêmes qu'avant la fusion, tous antérieurs à la refonte : Godot xHigh 4 (dp numéro gauche 627 / 1197 px ; skins tow 0 / 0 et vigil 1 / 1 sur dp ; vigil de rd, profils 0,67), web xHigh 7 (dp numéro 616 / 1146 px ; mixer de dp 2,3 % hors tôle ; tow et vigil de dp 0 / 0 ; mixer de mx 0,53, vigil de mx 0,63, mixer de tw 0,60). Écart accepté : d3 de mx. gt, g1 et p9 passent ; gt n'a pas de portière découpée : son numéro est « non vérifié par la géométrie ». Planches : [pose](guides/audit-corrections/peinture-pose.jpg), [décorations](guides/audit-corrections/peinture-decorations.jpg).
  - Parité des finitions (`paint_check.py parite`, ht, x3, tr, sept finitions, quatre vues, 84 mesures par moteur, Blender Cycles en référence ; web mesuré après l'atténuation des paillettes) — teinte moyenne / max (hors ±10°), luminance / Blender moyenne (min ; max ; hors ±15 %), ordre de brillance (Spearman moyen) : Godot Compatibilité Low 8,7° / 50,3° (17), +8,6 % (−30,7 ; +88,2 ; 26), 0,53 ; Compatibilité xHigh 3,6° / 11,3° (1), +3,0 % (−42,0 ; +30,6 ; 24), 0,71 ; Mobile Low 6,7° / 46,9° (13), −2,0 % (−32,4 ; +55,1 ; 27), 0,69 ; Mobile xHigh 3,5° / 11,4° (5), −22,7 % (−57,5 ; +3,7 ; 52), 0,59 ; web Low 7,9° / 47,9° (16), −7,7 % (−38,4 ; +54,2 ; 28), 0,73 ; web xHigh 1,3° / 6,2° (0), −13,8 % (−40,2 ; +16,7 ; 41), 0,69. Cibles du module tenues pour la teinte en xHigh seulement ; luminance hors cible sur 24 à 52 mesures sur 84 ; ordre de brillance différent de Blender (la Mate reste la plus mate et la Candy ou la Nacrée en tête ; Vernie, Satinée, Métallisée et Caméléon s'intervertissent). En Low (ni vernis ni second ton, voulu), Caméléon et Nacrée sortent de la teinte. Planche : [finitions](guides/audit-corrections/peinture-finitions.jpg).
  - Toit : aucun nœud du numéro en Godot Compatibilité et Mobile (Low et xHigh) ni dans le web (Low et xHigh) ; numéros de portière présents ; vérifié à l'œil sur [la planche du toit](guides/audit-corrections/peinture-toit.jpg) et les vues aériennes des arènes (le web d'avant porte le rond sur le toit, plus après).
  - Garage (prix premium 150 ★ inchangé) : Godot 720 × 405 et 390 × 844 — Classique 23 gratuites et 16 premium, Fury 18 et 10, Nawak 20 et 16, 0 débordement, cadre défilant ; web aux deux tailles — 39, 28 et 36 pastilles, chacune avec sa finition, 0 hors écran, défilement correct. Planches : [paysage](guides/audit-corrections/peinture-garage-paysage.jpg), [portrait](guides/audit-corrections/peinture-garage-portrait.jpg).
  - Arènes (Stade, temps clair imposé, ht, x3 et tr aux sept finitions côte à côte, caméra de poursuite, avant 3/4 et aérienne) : Godot Compatibilité Low et xHigh rf2, jour et nuit ; Godot Mobile Low jour et nuit, xHigh rf0, rf1 et rf2 de jour, rf2 de nuit ; web Low jour et nuit, xHigh rf0, rf1 et rf2 de jour, rf2 de nuit ; « avant » sur l'arbre `eeacba6`. Contrôle visuel, sans mesure : reflets du ciel actif de jour comme de nuit, plus nets de rf0 à rf2, finitions distinctes en poursuite et en aérienne, plus de semis de paillettes dans le web. Images fixes : la lisibilité à pleine vitesse n'est pas vérifiée. Constat hors périmètre : la nuit en xHigh, l'éclairage du stade éclaire tout le sol dans Godot Compatibilité (identique sur l'arbre d'avant, vérifié sur ht). Planches : [ht en poursuite](guides/audit-corrections/peinture-arene-ht-pours.jpg), [x3 de l'avant](guides/audit-corrections/peinture-arene-x3-av.jpg), [tr en aérienne](guides/audit-corrections/peinture-arene-tr-aer.jpg).
  - FPS (`tools/damage_test/damage_test.tscn fps=1` et `web_test.js fps=1` : huit voitures très abîmées ht, cy, jp et tr dans le Stade, 120 images après 40 de mise en route ; mesures alternées avant, après, avant, après ; Godot Compatibilité en 640 × 400, web en 960 × 600) : Godot Low 1,97 et 1,91 → 1,91 et 1,95 i/s, xHigh 0,12 et 0,11 → 0,11 et 0,12 ; web Low 1,62 et 1,61 → 1,75 et 1,82, xHigh 0,27 et 0,28 → 0,27 et 0,31. Rendu logiciel : seul le sens de l'écart a un sens ; aucune baisse mesurée. En 1280 × 800, une mesure Godot xHigh dépassait 25 min (abandonnée).
  - Mémoire du web mobile : non mesurée sur téléphone. La refonte n'ajoute aucune texture (paillettes et second ton calculés dans le shader, finitions en uniformes, pastilles du garage en dégradés CSS) ; le maillage du numéro de toit est retiré, la texture du numéro (128 × 128) reste pour les portières.
  - Validation : `godot --headless --import` deux fois, code 0, aucune ligne ERROR ni SCRIPT ERROR ; `node --check` sur le script principal de `docs/index.html` ; bancs Godot « PAINT CHECK OK » sans SCRIPT ERROR, bancs web « PAINT CHECK WEB OK » (le banc échoue sur toute `pageerror` ou erreur de console). Godot Mobile, toit en Low : « 1 resources still in use at exit » à la fermeture (avertissement de sortie, pas une erreur de script).
- **Non vérifié.** GPU réels, Safari iOS et iPhone, Mac ; mémoire sur téléphone ; calibration des couleurs entre moteurs (les écarts sont mesurés, pas corrigés) ; lisibilité en mouvement.
- **Défauts ouverts (antérieurs, proposition en une ligne).**
  - dp : numéro gauche coupé par la vitre basse de la portière — déplacer le rond sous la vitre dans `Livery.door_fit` (et `uDoor` du web) quand la découpe contient une vitre.
  - dp : skins tow et vigil invisibles (benne en acier nu) — peindre le haut de la benne en carrosserie dans `blend_cars.py`, ou projeter ces skins sur la cabine seule.
  - Web : skin mixer sur dp, mx, tw et tr remplacé par l'ancienne caisse procédurale — poser la cuve sur le modèle importé, comme Godot.
  - Godot : cuve de bétonnière posée au-dessus de la benne de dp — l'aligner sur le plateau de chaque camion.
  - bs : numéro droit sur la porte vitrée pliante — rond sur le panneau plein voisin.
  - rd : bas du rond caché par le bas de caisse (constat sur la caisse d'avant `a37f979`, à revoir sur la nouvelle) — remonter le rond dans la découpe de la portière.
  - vigil sombre sur sombre à la limite du seuil de symétrie (rd, mx) — contour clair du motif.
- **Fusion de `main` (`a37f979`) dans la branche.** 61 commits : Dôme en sable, Champ de maïs, carrosseries refaites de cy, gt, ht, rd, rr, rv, sp et x4 (`docs/veh`, `assets/vehicles`, `vehicles_meta.gd`), panneaux au ras (`FLUSH` : rd, rv, sp), pas d'autocollant entre roue avant et porte (`NOSPF` : rd, rv). Conflits : `docs/index.html` — `Car` : `uNum` garde `portNum` de la refonte avec `NOSPF[T.id]` de `main` dans `uSp` ; rond du numéro ramené dans la portière (refonte) suivi du `polygonOffset=!FLUSH[T.id]` de `main` ; `playerLiv` de la refonte (finition) avec `showGarage` de `main` (garage du Champ de maïs, `MZ.SH`) ; `log.md` : entrées des deux côtés gardées. mv, rm et ml ne changent pas dans `main`. Vérifié : `node --check` du script principal ; `godot --headless --import` : le premier passage signale `mais_loin.webp` sans chargeur (fichier de `main` pas encore importé), les deux suivants code 0 sans aucune ligne ERROR. La pose est relancée sur les huit carrosseries refaites (ci-dessous) ; la parité des finitions reste mesurée sur ht d'avant sa refonte (rendus Blender de référence faits sur cette caisse).
- **Pose après la fusion de `a37f979`.** `paint_check` (Godot Compatibilité et web, Low et xHigh) relancé sur les huit carrosseries refaites par `main` (cy, gt, ht, rd, rr, rv, sp, x4), les 25 autres gardant leurs rendus ; `paint_check.py pose` sur les 33 : 132 jeux de mesures, 0 surface orpheline, 0 peinture sur une surface interdite, 0 panneau arraché mal peint, non peints 0,000 % au plus par vue, intérieur visible au plus 7,24 % (jp, vue avant, Godot Low). 10 échecs, tous antérieurs et hors des huit carrosseries refaites : Godot xHigh 3 (dp numéro gauche 627 / 1197 px ; skins tow 0 / 0 et vigil 1 / 1 sur dp), web xHigh 7 (inchangés). Le vigil de rd (Godot, profils 0,67) passe sur la nouvelle caisse. Écart accepté inchangé (d3 de mx) ; gt toujours « non vérifié par la géométrie ». Planches [pose](guides/audit-corrections/peinture-pose.jpg) et [décorations](guides/audit-corrections/peinture-decorations.jpg) refaites sur ce rendu.
- **Fusion de `main` (`6c368c5`) dans la branche.** Fusée (rc) refaite (`docs/veh`, `assets/vehicles`, `vehicles_meta.gd`, `FLUSH`, `xo`, `ub`). Seul `log.md` était en conflit : entrées des deux côtés gardées.
- **Reprise.** Mission : refonte cosmétique des peintures (finitions, numéro du toit retiré, pose sur toutes les carrosseries, nouvelles peintures), Godot et web. Branche `claude/beautiful-darwin-3kydvx` (départ `0504114`, `main` fusionnée en `eeacba6` puis `a37f979`), une PR vers `main`, non fusionnée. Prochaine action : relire la PR et les planches ; si elle est acceptée, la fusionner sur demande du propriétaire, puis vérifier GitHub Pages et l'export Godot sur un vrai GPU (finitions, nuit, paillettes à distance).

## 22 décembre 2026 — Échappement commun retiré (Web et Godot) · Éclairage Godot recalé sur le web

Claude Code · `claude/beautiful-darwin-3kydvx` · départ `6d65103` (PR 158, `main` fusionnée en `6c368c5`) · demande du propriétaire : retirer le pot d'échappement ajouté par défaut à tous les véhicules, régler l'éclairage Godot

- **Échappement (Web et Godot).** Avant : le dessous de caisse ajoutait à chaque véhicule un tube, un silencieux et une sortie, en plus de l'échappement modélisé. [scripts/vehicle/car_extras.gd](scripts/vehicle/car_extras.gd) `_build_underbody` et `underbody` de [docs/index.html](docs/index.html) : ces trois pièces sont retirées ; longerons, boîte, arbre, essieux, amortisseurs et réservoir restent. Clés devenues inutiles retirées : `xo` (rc, x4, sp, cy, rv) et `pot` (rr) dans [scripts/data/vehicle_types.gd](scripts/data/vehicle_types.gd) et `TYPES` ; `OWN_TAIL` / `OWNTAIL` (rd) n'arrête plus que les longerons. Fumée d'échappement inchangée. Modèles sans pièce `exh` dans leur .glb : dt, ji, rr, et les électriques mu et my.
- **Éclairage, constat (Godot).** Suite du point laissé ouvert à l'entrée Clairière (« comprendre l'ambiance quasi nulle sur le sol en Compatibility »).
  - En Compatibilité, `ALBEDO`, `EMISSION` et les couleurs de sommets et d'instances sont attendus en sRGB et les `source_color` arrivent non convertis ; les shaders du sol, du décor et des effets calculent en linéaire (vérifié sur des aplats, Godot 4.7.1 et 4.7.2, OpenGL et WebGL 2). Sol et décor sortaient trop sombres et trop saturés.
  - Une lumière directionnelle avec ombre y est ajoutée à l'image déjà convertie en sRGB : gris 0,42 affiché 167 au lieu de 138.
  - Casse auto de nuit, Clairière à l'aube et Champ de maïs avaient été réglés dans ce rendu, plus fort que le web : sur PC (rendu Mobile) ils étaient surexposés. Même cause pour le sable du Dôme, presque blanc.
  - La nuit, en High et xHigh, les projecteurs du stade éclairaient le sol autant que le jour.
- **Éclairage, changements (Godot seulement).**
  - [shaders/inc/rendu.gdshaderinc](shaders/inc/rendu.gdshaderinc) (nouveau) : `df_in` et `df_out`, sans effet hors Compatibilité ; appliqués aux 33 shaders du sol, du décor, des effets et du mode Nawak. Shaders des véhicules et du cockpit laissés tels quels (leurs couleurs sont déjà en `source_color`, leurs faux reflets réglés dans ce rendu).
  - [scripts/core/quality.gd](scripts/core/quality.gd) : `compat`, `srgb_colors` (appelée en fin de `Arena._ready`), `srgb_mesh` (aussi pour le dessous de caisse) : couleurs de sommets et d'instances des `StandardMaterial3D` converties une fois ; 3 à 7 ms par arène.
  - [scripts/arena/weather.gd](scripts/arena/weather.gd) : `NIGHT_FLOOD` 0,25 (Stade, Clairière, Skatepark, Champ de maïs ; Dôme, Parking et Casse gardent leur réglage). Valeurs du web (`setTod`) reprises : Casse de nuit, lune 2,3 → 0,42, ambiance 0,7 → 0,34, exposition 1,12 → 1 ; Clairière à l'aube, ambiance 1,6 → 0,9 et ses teintes, appoint 0,7 → 0,5, exposition 1,6 → 1,1 ; Champ de maïs, ambiance 1,5 → 1,05, exposition 1,4 → 1,1. En Compatibilité, soleil avec ombre à 0,6 de son énergie (`COMPAT_SHADOW_SUN`, 0,2 pour City de jour) ; au Dôme, sans ombre portée du soleil (l'ombre de contact reste).
  - [scripts/arena/casse_night.gd](scripts/arena/casse_night.gd) : même facteur pour le projecteur ambré avec ombre en Compatibilité.
  - [shaders/ground_dome.gdshader](shaders/ground_dome.gdshader) : teinte du sable (0,74 ; 0,65 ; 0,5), celle de `domeGround` du web.
  - Règle ajoutée dans [guides/agents/arenes.md](guides/agents/arenes.md) : régler la lumière en Mobile, contrôler ensuite la Compatibilité.
- **Mesures.** Luminance linéaire moyenne du bas de l'image (40 %), une ht au centre, temps dégagé, 480 × 270, xHigh sauf indication ; vues poursuite / bord de piste. Rendu logiciel (lavapipe, llvmpipe, SwiftShader). « — » : non mesuré avec ce banc.

  | Arène | Mobile avant | Mobile après | Compatibilité après | Web |
  |---|---|---|---|---|
  | Stade, jour | 0,187 / 0,188 | inchangé | 0,177 / 0,179 | — |
  | Stade, nuit | 0,272 / 0,268 | 0,137 / 0,131 | 0,146 / 0,133 | — |
  | Stade Low, jour | — | 0,234 / 0,219 | 0,236 / 0,228 | — |
  | Stade Low, nuit | — | 0,119 / 0,106 | 0,102 / 0,078 | — |
  | Casse auto, nuit | 0,162 / 0,082 | 0,038 / 0,032 | 0,033 / 0,052 | 0,022 / 0,017 |
  | Clairière, aube | 0,410 / 0,400 | 0,210 / 0,256 | 0,235 / 0,247 | 0,192 / 0,271 |
  | Dôme, nuit | 0,809 / 0,572 | 0,748 / 0,451 | 0,768 / 0,448 | 0,743 / 0,414 |
  | Champ de maïs, jour | — | 0,159 / 0,187 | 0,179 / 0,155 | 0,185 / 0,160 |
  | City, jour (poursuite) | 0,510 | 0,508 | 0,485 | 0,358 |
  | Parking, nuit | 0,068 / 0,105 | inchangé | 0,062 / 0,101 | — |

  [Avant, après et web](guides/audit-corrections/eclairage-godot.jpg) (Mobile). Skatepark, Clairière et Champ de maïs de nuit en Mobile xHigh, Casse auto de jour : contrôlés à l'œil ou par la mesure, piste lisible, pas de zone brûlée au sol.
- **Validation.** `--import` : code 0, 0 erreur. Les 52 shaders de surface compilés et affichés en Compatibilité et en Mobile : 0 erreur. `node --check` du script principal de `docs/index.html` : OK. Dessous de caisse des 33 véhicules rendu en Low dans Godot (Compatibilité) et sur le web : plus de ligne commune, 0 erreur.
- **Limites.** GPU réels, export Web de Godot sur téléphone et FPS non mesurés (deux conversions par pixel en plus en Compatibilité, rien en Mobile). Les mesures de parité des peintures de l'entrée précédente viennent d'un témoin neutre, sans `Weather` : elles ne tiennent pas compte du nouveau soleil en Compatibilité. City reste plus claire que le web à lumières égales (Low : 0,639 contre 0,458) : teinte du sol, non corrigée. En Compatibilité, le toit des tribunes ne porte pas d'ombre sur le bord de piste, contrairement à Mobile (constaté, non étudié). Pluie, orage et mode Nawak non rendus en partie. Aperçus des arènes non régénérés. Projecteurs du web inchangés : la nuit du Stade en High et xHigh y reste aussi claire que le jour.
- **Fusion de `main` (`7e5eeb3` : dégâts de châssis, capot moteur, `ht`, `ml`, `mv` et `mk` refaits).** Conflits et choix :
  - Modèles, paquets et fiches `ml` et `mv` : version de `main` (caisses refaites) ; dans [blend_cars.py](tools/blender/blend_cars.py) seul reste mon contrôle d'orientation des faces (`Hull`). `rm` garde son réexport.
  - Dessous de caisse : trains roulants et différentiels de `main` gardés, échappement commun retiré du nouveau code ; clés `xo` remises par `main` (`ht`, `ml`, `mv`, `mk`, `sp`) retirées, ces modèles ont tous leur pièce `exh`.
  - Numéro du toit : le suivi de la tôle ajouté par `main` ([car_damage.gd](scripts/vehicle/car_damage.gd), `T0` et `dec` dans [docs/index.html](docs/index.html)) est retiré, le numéro n'existe plus.
  - Web : l'uniforme `uPc` existait des deux côtés (vitres de `main`, finitions de peinture) et empêchait le shader de compiler ; celui de la peinture s'appelle `uPb`.
  - [shaders/car_corners.gdshader](shaders/car_corners.gdshader) : `df_out` ajouté, comme les autres couleurs calculées en linéaire.
  - Contrôles après fusion : `--import` 0 erreur ; `node --check` OK ; pose des peintures sur `ht`, `ml`, `mv`, `mk`, `sp`, Low et xHigh, Godot (Compatibilité) et web : 20 jeux, 0 échec ; chocs avant, côté et train ou roue sur `sp` et `mk` en Low (Compatibilité et web), avant et train sur `sp` et `mv` en Standard (Mobile) : 0 erreur ; `test_dfv_packages.py` 33 + 33, `test_web_vehicle_packages.js` 4 cas OK.
- **Reprise.** Branche `claude/beautiful-darwin-3kydvx`, PR 158 vers `main`, non fusionnée. Prochaine action : sur demande du propriétaire, fusionner, puis regarder la Casse, le Dôme et le Stade de nuit sur un PC avec GPU.

## 22 décembre 2026 — City : sol à la teinte du web (Godot) · Stade de nuit : projecteurs du web réduits

Claude Code · `claude/beautiful-darwin-3kydvx` · départ `cb97809` (PR 158) · demande du propriétaire : régler City et le Stade de nuit, les deux écarts laissés ouverts à l'entrée précédente

- **City (Godot), cause.** `paint_city` de [tools/gen_ground.py](tools/gen_ground.py) éclaircissait l'image du sol de Godot (puissance 0,62) parce que « la même image que le Web y donne un sol quatre fois plus sombre ». C'était le défaut de couleur du rendu Compatibilité, corrigé à l'entrée précédente : l'éclaircissement s'ajoutait donc, en Mobile comme en Compatibilité.
- **City, changement.** Une seule peinture pour les deux versions : éclaircissement et copie `city_web` retirés, `assets/arenas/ground/city_c.webp` régénérée (`gen_ground.py 7`). Relief, rugosité et fichiers `docs/maps/city_sol_*` identiques à l'octet ou au pixel près ; rien ne change sur le web. [scripts/arena/weather.gd](scripts/arena/weather.gd), `COMPAT_SHADOW_CITY` : 0,2 en Low, 0,3 au-dessus.
- **Stade de nuit (web), changement.** `setTod` de [docs/index.html](docs/index.html) : projecteurs de 1,5 à 0,375 en High et xHigh, comme `NIGHT_FLOOD` (0,25) dans Godot ; mêmes arènes que lui (Stade, Clairière, Skatepark, Champ de maïs). Dôme, Parking et Casse auto gardent leur réglage. Low et Standard n'ont pas ces projecteurs.
- **Mesures** (même banc que l'entrée précédente, vue poursuite ; Stade : poursuite / bord de piste).

  | Scène | Godot Mobile avant | Godot Mobile après | Compatibilité après | Web |
  |---|---|---|---|---|
  | City, jour, xHigh | 0,508 | 0,381 | 0,348 | 0,358 |
  | City, jour, Standard | — | 0,421 | 0,414 | 0,398 |
  | City, jour, Low | 0,639 | 0,510 | 0,442 | 0,457 |
  | City, nuit, xHigh | — | 0,328 | 0,353 | 0,314 |
  | City, rue à l'ombre, jour, xHigh | — | 0,086 | 0,076 | 0,069 |

  Stade, web xHigh : jour 0,151 / 0,182 ; nuit 0,206 / 0,238 avant, 0,110 / 0,127 après (High 0,112 / 0,130 ; Godot Mobile 0,137 / 0,131). [Planche](guides/audit-corrections/eclairage-godot.jpg), deux dernières lignes.
- **Dôme en Compatibilité, Low et Standard (défaut de l'entrée précédente, trouvé pendant ce contrôle).** L'ombre du soleil y était coupée à la construction de la météo, puis rallumée aussitôt par `Quality.apply_viewport` ; en High et xHigh `_process` la recoupait, pas en dessous : sable presque blanc. `Weather.apply_quality` réapplique maintenant `_apply_weather`. Mesures Low, poursuite / bord : 0,796 / 0,753 avant, 0,438 / 0,411 après (web 0,433 / 0,411 ; Mobile 0,432 / 0,411) ; Standard 0,785 / 0,751 avant, 0,437 / 0,412 après (web 0,431 / 0,410).
- **Fusion de `main` (`53a25c8` : Dôme, Rocheuse `jp`, menu et fiches, Tribu, Titan) dans la branche.** Conflits : `OWNTAIL` et `NOSPF` du web, `OWN_TAIL` de `car_extras.gd` (`jp` de `main` ajouté, échappement commun toujours retiré), guide interface (couleurs de `main`, numéros sur les portières), journal (les deux côtés gardés).
- **Contrôles après cette fusion.** `--import` 0 erreur ; `node --check` OK ; `test_dfv_packages.py` 33 + 33 modèles ; `test_web_vehicle_packages.js` 4 cas OK ; garage des trois modes en 844 × 390, Godot (Compatibilité) et web, 0 débordement ; pose des peintures sur `jp` et `mk`, Low, deux moteurs : 4 jeux, 0 échec ; six chocs (avant, arrière, côté, coin, tonneau, gros) sur `jp` et `mk`, Low, deux moteurs : 0 erreur ; Dôme xHigh : Mobile 0,753 / 0,444, Compatibilité 0,764 / 0,442, web 0,746 / 0,427.
- **Fusions suivantes de `main` (`77aabaa` : cockpit, Titan ; `705df9f` : Titan, Bouseux `pk`).** Conflits : fiche `mk` (jante propre de `main`, sans la clé `xo` retirée), `OWNTAIL`, `NOSPF` et `OWN_TAIL` (`pk` de `main` ajouté), journal. Contrôles : `--import` 0 erreur ; `node --check` OK ; `test_dfv_packages.py` 33 + 33 ; `test_web_vehicle_packages.js` 4 cas OK ; `cockpit_match.gd` (`mk`, Dôme, Fury) et `cockpit_fit.gd` (`mk`, `jp`, `ht`, `sp`) OK ; vue cockpit rendue sur `mk` en Low (Compatibilité et web) et `ht` en Standard (Mobile), 0 erreur ; pose des peintures sur `pk` et `mk` en Low, `mk` en xHigh, deux moteurs, 0 échec ; six chocs sur `pk` et `mk`, Low, deux moteurs, 0 erreur.
- **Limites.** Rendu logiciel seulement ; GPU réel, téléphone et FPS non mesurés (aucun calcul ajouté). Pluie et orage non rendus.
- **Reprise.** Branche `claude/beautiful-darwin-3kydvx`, PR 158 : fusion dans `main` demandée par le propriétaire.

## 22 décembre 2026 — Murmure (mu) et Sillage (my) · Caisses, faces avant et arrière refaites sur plan coté, faux logos, contrôle en jeu des tôles et vitres

Claude Code · `claude/gifted-carson-vzze24` · base [53a25c8](https://github.com/aqmtsoudage/Destruction-Fury/commit/53a25c8) · suite des commits `5f8aa91`, `2fd7e9f` (`mu`) et `4ace5b0` (`my`), même mécanisme que l'entrée « Titan (mk) » · Web et Godot

- **Demande du propriétaire.** Reprendre la face arrière (feux difformes) et la face avant (formes, emplacements, bosses) des deux voitures, contrôler les profils par IoU, ajouter de faux logos, puis vérifier en jeu que tôles et vitres n'ont pas le défaut du Cayenne.
- **Avant.** Caisse en bandes posées pièce par pièce : bosses au capot, aux ailes et aux boucliers, feux arrière plissés, optiques sans détail interne, aucun emblème. En jeu, panneaux redécoupés 12 mm au-dessus de la caisse et tube d'échappement générique sur deux voitures électriques.
- **Sources.** Plans cotés https://www.dimensions.com/element/tesla-model-s et https://www.dimensions.com/element/tesla-model-y ; photos Wikimedia Commons (`mu` : « 21 Tesla Model S Plaid », « Tesla Model S Plaid Autofrühling Ulm IMG 9278 » et « 9321 », « Tesla Model S (2023) Motorworld Munich 1X7A0025 » ; `my` : les cinq vues citées dans `4ace5b0`). Ni plan ni photo dans le dépôt.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)** :
  - `EvTab`, `EvSkin` (nouveaux) : la caisse est une seule surface lisse tirée de courbes réglées sur le plan (`EV_MU`, `EV_MY`), avec congés, galbe d'aile (`aile`) et arête de coffre limitée au milieu (`lisse`) ; `hit` avance à pas courts puis par dichotomie.
  - `ev_zones` et `HtKit.zone` (nouveaux) : feux, phares, vitres et bandeaux découpés dans la tôle le long de leur contour, au lieu de pièces posées dessus. `ht_body` appelle `ev_zones`, `ht_fr` accepte une direction verticale ; `flip` seulement si le véhicule le demande.
  - `mu_x`, `my_x`, `hullfix_mu`, `hullfix_my` réécrits, contours `MU_C`, `MY_C`, `MU_AR`, `MY_AR` : optiques avant et feux arrière avec guides de lumière, calandre basse, entrées latérales, becquet, diffuseur, joints, poignées, rétroviseurs, plaques.
  - `ev_badge` : faux logo inventé, une ampoule stylisée, sur le nez des deux voitures et sur le hayon de `my` ; lettrage « EDISON » à l'arrière. Aucune marque réelle.
  - Fiches `mu` et `my` : `skinned`, `hullfix`, et `wva` / `tcr` (voie, largeur et arrondi des pneus) pour les rendus de mesure seulement ; le jeu garde ses roues.
- **[docs/index.html](docs/index.html)**, **[car_damage.gd](scripts/vehicle/car_damage.gd)**, **[vehicle_types.gd](scripts/data/vehicle_types.gd)** : `mu` et `my` ajoutés à `FLUSH` (panneaux au ras de la caisse) et `xo` (tube d'échappement générique retiré). Masse, moteur, adhérence, points de vie et facteur 1,38 inchangés.
- **Paquets `mu` et `my`** std et xHigh, quatre .glb et blocs `mu` / `my` de `vehicles_meta.gd` régénérés. Triangles Standard 64 143 → 42 078 (`mu`) et 64 567 → 40 429 (`my`), xHigh 159 948 → 93 768 et 159 112 → 92 445 ; groupes 24 → 40 et 23 → 36. Poids std 416 → 402 Ko et 422 → 378 Ko, xq 1 010 → 840 Ko et 1 009 → 829 Ko.
- **IoU des silhouettes**, avant → après, même outil. « Recalé » : plan remis à la largeur officielle.

  | | profil | face | arrière | dessus |
  |---|---|---|---|---|
  | `mu` brut | .9905 → .9923 | .9859 → .9779 | .9834 → .9836 | .9928 → .9927 |
  | `mu` recalé | .9905 → .9923 | .9799 → .9811 | .9778 → .9852 | .9921 → .9951 |
  | `my` brut | .9908 → .9927 | .9734 → .9600 | .9703 → .9654 | .9921 → .9830 |
  | `my` recalé | .9908 → .9927 | .9550 → .9795 | .9662 → .9703 | .9821 → .9948 |

- **Tests.**
  - Moteur web (Chromium, rendu logiciel), paquets définitifs, Standard et xHigh : face, arrière, trois-quarts, gros plans phares, feux et vitres des deux côtés, 0 erreur de page ; ni pointe de tôle au bas des vitres, ni tôle devant le verre. Low : 0 erreur, images non regardées.
  - Godot 4.7 stable officiel (SHA-512 vérifiée), copie du projet hors dépôt avec textures de décor réduites et quatre vues ajoutées à `damage_test.gd`, Compatibility, OpenGL logiciel, paquets définitifs : `--import` et captures sans `SCRIPT ERROR`. Vues avant, arrière et vitres en Standard, vitres des deux côtés en xHigh : propres.
  - Choc latéral (`cote`, Godot Standard, paquets définitifs) : vitres brisées normalement, aucune tôle devant le verre, plis de même aspect que `ht` et `mk`. Chocs latéral et avant sur le web en Standard et xHigh, avant la dernière retouche des flancs (3,5 mm au plus) : même constat.
  - Défaut trouvé pendant ce contrôle et corrigé : trait sombre irrégulier 5 cm sous les vitres. L'habitacle s'arrêtait net sous la ceinture ; il rentre maintenant peu à peu dans la caisse (`EvSkin.__call__`) et la pente du flanc est croissante (table `pm`).
  - `CHECKW=1` : `WHEELCLASH` 0 pour `mu` et `my` en std et xHigh. `test_dfv_packages.py` : 33 + 33 validés. `test_web_vehicle_packages.js` : 4 cas OK.
  - Autres véhicules : paquets non touchés. Export de `cp` identique avec l'ancien et le nouveau code ; `ht` et `ml` : mêmes métadonnées, octets variables, comme entre deux passes de l'ancien code.
- **Limites.**
  - Seuil .985 non atteint : face de `mu` (.9811), face et arrière de `my` (.9795 / .9703). Les silhouettes de face et d'arrière du plan ne se recouvrent entre elles qu'à .979 (`mu`) et .9646 (`my`), une caisse unique ne peut pas suivre les deux.
  - Sur le plan non recalé, la face de `mu` et la face, l'arrière et le dessus de `my` baissent : la caisse suit la largeur officielle, pas celle du dessin.
  - Phares, feux, pare-brise et lunette : .60 à .88 dans les vues de face et d'arrière, que le plan place à plusieurs centimètres du profil et du dessus ; profil et photos ont servi d'arbitre. Vitres latérales de profil : `mu` .907 / .979 / .931, `my` .933 / .989 / .915.
  - FPS, mémoire et appareil réel non mesurés ; rendu Godot Mobile et Low, et chocs autres que `cote` dans Godot, non vérifiés.
- **Fusion de `main` (e0b31e2 : cockpit, Titan, Bouseux, peintures et éclairage) dans la branche.** Conflits dans `log.md` (entrées des deux côtés gardées) et sur la ligne `FLUSH` de `docs/index.html` et `car_damage.gd` (union : `pk`, `mu`, `my`). Export Standard de `mu` et `my` refait avec le code fusionné : mêmes métadonnées, `WHEELCLASH` 0 ; .glb Standard identiques à l'octet après reconversion. Paquets 33 + 33 validés, 4 cas de chargement web OK, captures web Standard et xHigh des deux voitures sans défaut ni erreur, `--import` Godot sans erreur.
- **Fiches du menu de `mu` et `my` refaites** (elles montraient les anciens modèles) : `docs/fiches/{mu,my}{,_v}.webp` par `tools/blender/fiches.py`, `assets/ui/fiches/{mu,my}{,_v}.res` par `tools/gen_fiches.gd` ; planches regardées, menu non ouvert.
- **Godot sur le code fusionné** (4.7, Compatibility, OpenGL logiciel, Standard) : avant, arrière, vitres et choc latéral des deux voitures, sans défaut ni `SCRIPT ERROR`.

## 22 décembre 2026 — Fluidité Web : flammes et fumée, lampes éteintes, cailloux, herbe, ombre du soleil, fuite mémoire

Claude Code · `perf/web-fluidite` · base [7e5eeb3](https://github.com/aqmtsoudage/Destruction-Fury/commit/7e5eeb3) (développé sur `6c368c5`, contrôlé de nouveau après avance rapide) · Web uniquement

- **Demande du propriétaire.** Ralentissements en xHigh sur iPhone 16 quand beaucoup de véhicules sont à l'écran et quand les épaves brûlent : corriger les pistes 2 à 6 et le bug trouvé, à qualité d'image égale. La fusion des pièces simples des voitures (piste 1) n'est pas faite.
- **Avant.** Chaque flamme et bouffée de fumée remplissait un carré dont 40 à 70 % était vide. Quatre lampes ponctuelles éteintes étaient calculées à chaque pixel. 2 600 cailloux de 80 faces et 30 000 touffes, jamais écartés hors champ. Une carte d'ombre de 4096 × 4096. `fireLights` défini deux fois : la seconde fonction masquait la première, les éclairs d'explosion n'éclairaient rien et `FIRES` gardait en mémoire toutes les voitures brûlées.
- **[docs/index.html](docs/index.html)** :
  - **Bug.** La seconde `fireLights` devient `burnLights` (épaves). `fireLights(d)` éclaire de nouveau explosions, éclairs, jets et voitures en feu pas encore détruites, vide `FIRES` et se fige en pause. `clearMatch` vide `FIRES`, `FLS` et éteint `FPL`. **Changement visible voulu** : ces lueurs réapparaissent.
  - **Lampes.** Bloc `lights_fragment_begin` de three r128 : reflet calculé seulement si `directLight.visible` (lampes ponctuelles et projecteurs). Résultat mathématiquement identique.
  - **Flammes et fumée** (`PS`, `PVSA`, `PFSA`, `pHull`, `PHF`, `PHS`, `PVP`). Un octogone par particule, ajusté à chaque dessin de `fx.png` au seuil où le pixel est abandonné ; rotation de la fumée calculée par sommet. `pack` n'envoie et ne dessine que les particules en vie. Un système sans particule n'est plus dessiné.
  - **Cailloux.** 20 faces lissées à sommets partagés partout ; les 80 faces d'origine restent posées sur ceux à moins de 9 m de la caméra (jusqu'à 18 m sur grand écran), `pebUpd`.
  - **Herbe.** Sommets partagés, zones d'environ 60 m écartées hors champ ; `tuftUpd` revoit une zone à la fois au lieu de tout d'un coup.
  - **Ombre du soleil** (`SHF`, `sun.shadow.set2`, `updateMatrices`, `sunShadow`, `applyQS`). Deux cadres de même centre, 14 m devant la voiture dans l'axe de la caméra, dans une carte de 4096 × 2048 en xHigh : proche (±28 m, même finesse qu'avant) et large (±56 m, deux fois moins fin). Un objet n'est dessiné que dans les cadres où son ombre peut se voir. Bord du cadre large fondu, cadre calé sur la grille de la carte. Cartes de 1024 et 512 : un seul cadre, comme avant. three r128 n'écarte jamais les `InstancedMesh` : `castShadow` y est un accesseur qui fait ce tri pendant la passe du soleil.
- **Essai écarté.** Un seul cadre de ±28 m (carte quatre fois plus petite, piste annoncée au départ) : les ombres au-delà de 30 m auraient disparu.
- **Mesures.** Chromium sans carte graphique (SwiftShader), `?mob=1`, 852 × 393, xHigh, huit voitures identiques avant et après.
  - Surface repeinte par flammes et fumée, comptée fragment par fragment, huit épaves en feu : 7,0 → 4,9 écrans à 13 m, 11,6 → 7,9 à 10 m, 16,8 → 10,3 à 5 m (−30 à −39 %).
  - Image des particules seules, mêmes données : écart moyen 0,03 sur 255 ; 0,3 à 0,5 % des pixels diffèrent de plus de 4.
  - Triangles de l'image principale, Stade : 995 000 → 845 000 ; Clairière : 1 023 000 → 795 000 ; Maïs : 1 028 000 → 874 000. Dôme, Skatepark, Parking, City : inchangés.
  - Appels de dessin : égaux à une dizaine près (680 → 685 au Stade). Passe d'ombre : jusqu'à 50 000 triangles en plus pour les objets à cheval sur les deux cadres.
  - Carte d'ombre : 16,8 → 8,4 millions de pixels, environ 96 → 48 Mo (calculé).
  - Mémoire après quatre parties : 24 + 90 → 33 + 116 Mo avant, 25 + 87 → 26 + 87 Mo après ; `FIRES` 32 → 0.
  - Temps d'une image près des épaves : −10 à −20 % (deux vues, mesures alternées, bruit de l'ordre de ±10 %). Indicatif seulement.
- **Contrôles.** Images avant/après de jour dans les huit arènes, de nuit au Stade : équivalentes. Tri des ombres activé puis coupé dans la même page, quatre vues : aucun pixel différent au Stade, à la Clairière, au Dôme, au Parking et en City. Parties jouées avec chocs, morts et partie suivante : Stade, Dôme de nuit, Casse de nuit, Casse en Fury et en Nawak, Maïs (High) en mobile, City en PC xHigh, Parking en Standard, Clairière de nuit en Low ; vues de dessus, cockpit et poursuite ; aucune erreur de page. Réglage des ombres passé de 5 à 0 puis remis à 5 en cours de partie : même image. `node --check` OK.
- **Limites.** iPhone et carte graphique réelle **non essayés** : aucun gain de FPS chiffré. Au-delà de 28 m du centre du cadre, l'ombre est deux fois moins fine (écart non visible en 1704 × 786). Multijoueur non rejoué. Godot inchangé.
- **Prochaine action.** Essai du propriétaire sur iPhone 16 en xHigh, puis décision de fusion ; ensuite, au choix, piste 1 (fusion des pièces simples, gain estimé −35 % de commandes graphiques).
- **Après fusion de `main` (`ddec43a`).** Conflits résolus dans `clearMatch` et `loop` en gardant les deux côtés (`DLO`, `dLo` du Dôme et vidage de `FIRES`, `burnLights`). Le filtre d'ombre du sable (`DPCF`) reste compatible avec `sunShadow`. Rejoué : Stade et Dôme de nuit en xHigh mobile, vues comparées au Stade en xHigh et au Dôme en Standard, tri des ombres sans pixel d'écart au Dôme, mémoire stable après quatre parties (28 + 97 Mo), aucune erreur de page. Stade : 1 003 000 → 856 000 triangles. Fusion dans `main` demandée par le propriétaire le 22 décembre.

## 22 décembre 2026 — Menu · Nouveau logo en tôle froissée à la place de la plaque (web et Godot)

- **Agent** : Claude Code. **Branche** : `claude/nice-ritchie-vu9hdf`. **Départ** : `ddec43a` (`main`).
- **Avant** : le logo était la plaque de course (`plate.webp`), aussi peinte dans le visuel de la voiture nº 17 (`cover.webp`). Suite de l'entrée « Menu · Lecture, plaque et logo ». Le propriétaire a demandé un autre logo et choisi la piste A parmi trois.
- **[tools/blender/logo.py](tools/blender/logo.py)** (nouveau) : `rendu` modélise et rend le logo (FURY dessiné pour le jeu, DESTRUCTION en Anton, tôle peinte, choc dans le R) ; `image` ajoute le liseré noir et l'ombre, retire la plaque du visuel de la voiture et écrit toutes les images.
- **Images** : `docs/icons/{logo,art17}.webp`, `assets/branding/{logo,art17}.webp` (93 et 153 Ko) et `assets/branding/splash.png` (démarrage Godot). `assets/branding/{plate,cover}.webp` supprimés.
- **[docs/index.html](docs/index.html)** : logo à l'accueil (`.brand`), au chargement (`.ldk`) et dans les fiches (`.fpl`) ; en portrait, il est posé sur le visuel (`.art17`, `#ld::before`). Téléphone couché : pilote et accroche à droite du logo. `brandImage` charge `plate.webp` à part : le marquage des arènes ne change pas. Accueil sous 380 px de large : marges des tuiles réduites, « Multijoueur » et « Paramètres » débordaient de quelques pixels.
- **[ui_theme.gd](scripts/ui/ui_theme.gd)** : `brand_plate` remplacé par `logo_texture` (mipmaps), `logo_height`, `brand_logo`. **[key_art.gd](scripts/ui/key_art.gd)** : `_draw` pose le logo en portrait, `shows_plate` devient `shows_logo`. **[loading_screen.gd](scripts/ui/loading_screen.gd)** `_layout`, **[main_menu.gd](scripts/ui/main_menu.gd)** `_home` et `_open_sheet` : même mise en page que le web.
- **Tests.**
  - Web, Chromium, rendu logiciel, Low : accueil en 320 × 568, 360 × 640, 375 × 667, 390 × 844, 768 × 1024, 568 × 320, 667 × 375, 844 × 390, 1024 × 768, 1280 × 720 et 1920 × 1080, chargement en cinq tailles : aucun débordement. Partie lancée, 0 erreur de page. `node --check` : OK.
  - Godot 4.7.2, OpenGL logiciel, copie du projet : accueil, fiche et chargement en sept tailles de 360 × 640 à 1280 × 720, aucun débordement ; partie lancée depuis le menu, 0 `SCRIPT ERROR`. Au tout premier import d'une copie neuve, Godot signale les deux images pas encore converties ; aucun message à l'import suivant.
- **Limites.** Icône de l'application et image de partage (`docs/icons/cover.webp`) : ancienne plaque, non demandées. Web en 568 × 320 : les écrans véhicule, départ et garage débordent, défaut déjà présent avant. Non vérifiés : iPhone et Android réels, export Godot, fluidité.
- **Prochaine action.** Aucune.

## 22 décembre 2026 — Cockpit web · Freeze au premier passage en vue intérieure (iPhone, xHigh)

Claude Code · `claude/vibrant-carson-9gq03c` · base `ddec43a` (`main`) · **web uniquement** · suite de « Cockpit · Montants garnis, arceau noir »

- **Signalement du propriétaire.** Gros freeze sur iPhone en xHigh en passant en vue intérieure.
- **Cause.** Le préchauffage de la page ne prépare que le véhicule mémorisé à l'ouverture. Pour tout autre véhicule, le premier passage faisait d'un bloc, en pleine partie : mesure des vitres (`ckWin`), garnitures, montage de l'habitacle, jusqu'à 2 shaders propres à la famille d'intérieur (dont `ck_pillar`, ajouté par l'entrée précédente), 1 à 2 Mo de textures décodées.
- **La vue affichée n'est pas en cause.** Image complète au Stade, xHigh, 852 × 393, rendu logiciel, dehors → dedans : `rc` 2 094 → 1 638 ms, `x4` 2 342 → 1 778 ms. L'habitacle seul y pèse peu : l'arène fait environ 85 % du coût.
- **[docs/index.html](docs/index.html)**
  - `ckPre`, `ckWarm` (nouvelles), appelées par `startGame` : ambiance, vitres et garnitures calculées une étape à la fois, puis habitacle dessiné une fois, sous l'écran de chargement. Attente du réseau limitée à 5 s.
  - `ckStep`, `ckAsk` (nouvelles), `ckIn`, `loop`, `updCam` : voiture suivie en spectateur préparée sur 3 à 4 images, en vue de poursuite en attendant. Si l'intérieur ne se télécharge pas, la partie reste en vue de poursuite et bascule quand il arrive.
  - `ckRas` : remplissage par lignes. Grilles fines libérées après usage : 1 Mo par vitrage, soit environ 2 Mo par modèle vu.
  - `ck_paint.jpg` n'est plus chargée (seuls le plancher et l'arceau y faisaient référence) : 190 Ko de téléchargement et environ 5 Mo de mémoire graphique. Code des éclats de peinture (`uChips`) retiré de `ckPatchK`.
- **Mesures** (Chromium, profil iPhone, xHigh, page complète, rendu logiciel). Premières images après le passage en vue, avant → après :
  - calcul : `x4` 157 → 10 ms, `tr` 158 → 9, `sd` 218 → 8, `g1` 124 → 8, `bs` 103 → 8, `mk` 94 → 10 ;
  - shaders compilés : 1 (`x4`, `tr`, `g1`), 2 (`sd`), 0 (`bs`, `mk`, lancés après) → 0 partout ; textures et géométrie envoyées : 0,3 à 2,3 Mo → 0.
  - `ckWin` : 64 → 38 ms en moyenne. Masques, garnitures et position de l'œil identiques sur les 33 véhicules.
- **Tests.**
  - Spectateur en vue intérieure, trois voitures de suite : 60 ms de calcul au plus par image avant fusion, 110 ms après (famille d'intérieur jamais vue, 2 shaders compilés).
  - Planches de bord injoignables puis de retour : partie jouable, intérieur affiché ensuite.
  - Parties réelles avec dégâts et changements de vue : `rc` (Standard), `tr` (High, Fury), sans erreur. Intérieurs de `rc`, `x4`, `tr`, `g1` : mêmes images, plancher à peine changé.
  - `test_web_vehicle_packages.js` : OK.
- **Limites.**
  - iPhone réel non testé : durée du freeze avant et après non mesurée sur l'appareil. Multijoueur non testé.
  - Spectateur : une famille d'intérieur jamais vue compile encore un shader en jeu.
  - Godot : même calcul à la première vue cockpit, non modifié.
- **Fusion de `main` (`44e3ece` : fluidité web, nouveau logo).** Conflit sur une ligne de `loop` dans `docs/index.html` : appel de `ckStep` gardé, `fireLights()` devenu `burnLights()` comme dans la PR 164. Entrées des deux branches gardées dans ce journal.
  - Refait sur la version fusionnée, xHigh, profil iPhone : `x4`, `tr`, `sd`, `g1`, 7 à 13 ms de calcul au passage en vue, 0 shader, 0 texture.
  - Partie Fury avec dégâts et changements de vue (`x4`, xHigh), spectateur, lancement direct en vue intérieure (`tr`, `sd`, `g1`), intérieurs de `rc`, `x4`, `tr`, `g1` : sans erreur. `test_web_vehicle_packages.js` et `test_dfv_packages.py` : OK.
- **Prochaine action.** Essai sur iPhone par le propriétaire.

## 22 décembre 2026 — Éclaireur (tg) · Caisse, faces avant et arrière refaites sur plan coté, faux logos, contrôle en jeu des tôles et vitres

Claude Code · `claude/adoring-ritchie-y28sp4` · base [ddec43a](https://github.com/aqmtsoudage/Destruction-Fury/commit/ddec43a) · suite du commit `0115471` (`tg`), même mécanisme que les entrées « Titan (mk) » et « Murmure (mu) et Sillage (my) » · Web et Godot

- **Demande du propriétaire.** Reprendre la face arrière (les deux feux difformes) et la face avant (formes, emplacements, bosses), contrôler les profils et l'IoU, ajouter de faux logos, puis vérifier en jeu que tôles et vitres n'ont pas le défaut du Cayenne.
- **Avant.** Caisse en bandes et pièces posées dessus : bosses au capot, aux ailes et au bouclier, feux arrière plissés au coin, aucun emblème. En jeu, capot, portes et ailes redécoupés 12 mm au-dessus de la caisse : dents au bas des vitres, haut des phares mangé, joints en pointillé.
- **Sources.** Plan https://www.the-blueprints.com/vectordrawings/show/28177/skoda_kodiaq/ ; cotes de la fiche technique citée dans `0115471` ; photos Wikimedia Commons : « Škoda Kodiaq II IMG 8996 », « 9428 », « 9433 », « 9825 », « Škoda Kodiaq II Sindelfingen 2024 IMG 9188 », « Skoda Kodiaq 1.5 TSI iV Selection (II) – f 01032025 » et « h 01032025 », « Moscow, Škoda Kodiaq II, Aug 2025 01 ». Ni plan ni photo dans le dépôt.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**, blocs de `tg` seulement :
  - `EV_TG`, `TgSkin` (dérivée d'`EvSkin`), `TgRel`, `tg_face`, `tg_dos`, `tg_flanc`, `tg_capot`, `tg_toit` : la caisse est une seule surface lisse tirée de courbes réglées sur le plan ; nervures du capot, plis de flanc, galbe d'aile et creux du hayon sont du relief continu.
  - `TG_C`, `TG_ARC`, `TG_AR`, `TG_BEC`, `tg_pts`, `hullfix_tg` : phares, antibrouillards, calandre, grille basse, ouïes, feux arrière, vitres et bas noirs découpés dans la tôle le long de leur contour. Ils remplacent `PLCC['tg']`, `cowl_tg` et l'ancien `tg_x`.
  - `tg_x`, `tg_lames`, `tg_nid`, `tg_becquet` réécrits : optiques avant à quatre modules et guide de lumière, calandre à lames doubles, nid d'abeille, feux arrière en deux parties (hayon et aile) avec guides, bandeau, becquet et 3e stop, custode argentée, trappe à carburant, poignées, rétroviseurs, essuie-glaces, plaques, échappement caché sous le bouclier.
  - `tg_embleme` : faux logo inventé (une montagne dans un cercle) sur le nez ; lettrages « ÉCLAIREUR » et « 4x4 » sur le hayon. Aucune marque réelle.
- **[docs/index.html](docs/index.html)** et **[car_damage.gd](scripts/vehicle/car_damage.gd)** : `tg` ajouté à `FLUSH` (panneaux au ras de la caisse). Cotes, masse, moteur, transmission, points de vie et facteur 1,38 inchangés.
- **Paquets `tg`** std et xHigh, deux .glb et bloc `tg` de `vehicles_meta.gd` régénérés. Triangles Standard 66 206 → 51 710, xHigh 346 499 → 113 072 ; groupes 53 → 55 (matériau du lettrage, détail d'optique). Paquet std 637 → 504 Ko, xq 2 365 → 1 052 Ko ; .glb std 3,2 → 2,1 Mo, xq 11,9 → 4,0 Mo. `WHEELCLASH` 0 dans les deux qualités.
- **IoU des silhouettes** (ORTHO 400 px/m, même masque avant et après) :

  | | profil | face | arrière | dessus |
  |---|---|---|---|---|
  | avant | .9840 | .9890 | .9827 | .9943 |
  | après | .9867 | .9866 | .9807 | .9927 |

- **Courbes intérieures** (IDMAP 800 px/m, Standard) : 34 courbes sur 34 à moins de 10 mm du plan en moyenne (32 sur 35 avant), médiane 1,7 mm (1,8 avant), 18 sous 2 mm, 26 sous 4 mm. Au-dessus de 4 mm : bas du pare-brise de face 8,2, bas noir arrière 5,5, contour des vitres 5,3, calandre 5,3, grille basse 5,1, barres de toit 4,8, antibrouillard 4,2, feu arrière vu de dos 4,2.
- **Contrôle en jeu, web** (Chromium, OpenGL logiciel, Stade, Standard et xHigh) : avant, arrière, deux flancs, vitres, phare, feu, face, dos, dessus : bas des vitres nets, phares entiers, joints continus, pas de tube d'échappement, 0 erreur de page. Chocs avant, latéral et arrière : panneaux pliés et détachés, vitres brisées sans défaut d'affichage. Chocs et flancs vus avant l'éclaircissement du lettrage, seule retouche faite ensuite.
- **Contrôle en jeu, Godot** (4.7, Compatibility, OpenGL logiciel, copie de travail aux textures réduites à 1 024 px) : avant, arrière, deux flancs, phare et feu en Standard et xHigh, sans défaut ni `SCRIPT ERROR` ; chocs avant et arrière sans défaut dans les deux qualités, choc latéral sans défaut en Standard.
- **Autres tests.** `tools/test_dfv_packages.py` 33 + 33 validés, `tools/test_web_vehicle_packages.js` 4 cas OK. Aucun autre véhicule modifié (seuls les fichiers `tg` changent).
- **Fiches du menu** refaites : `docs/fiches/tg{,_v}.webp` par `tools/blender/fiches.py`, `assets/ui/fiches/tg{,_v}.res` par `tools/gen_fiches.gd` ; planche regardée, menu non ouvert.
- **Limites.**
  - Arrière à .9807, sous le seuil .985 : la vue arrière du plan est à une autre échelle que la face (1 681 mm de haut contre 1 659, bas de bouclier 12 mm plus haut, rétroviseurs plus hauts). La caisse suit la cote officielle.
  - Face, arrière et dessus perdent environ .002 par rapport à l'ancien modèle.
  - Bas du pare-brise : la face et le dessus du plan ne le placent pas au même endroit ; le dessus est suivi (1,0 mm d'écart, contre 8,2 de face).
  - Godot xHigh, trois gros chocs latéraux au même endroit : la portière enfoncée passe derrière les sièges, qui restent visibles au travers. Même résultat sur `mu`, `my`, `mk` et `ht` avec le même banc : défaut général des dégâts, antérieur, non corrigé ici.
  - Dans Godot, `tg` garde la jante commune (seul `mk` a la sienne) : déjà le cas avant.
  - FPS, mémoire, appareil réel, rendu Godot Mobile et qualité Low non vérifiés.
- **Fusion de `main` (08b910e : fluidité web, nouveau logo, cockpit web) dans la branche.** Conflit dans `log.md` seulement (entrées des deux côtés gardées). Paquets 33 + 33 validés, 4 cas de chargement web OK, `tg` revu en jeu web en Standard et xHigh sans défaut ni erreur de page. Godot non relancé : `main` n'y change que le menu et le chargement.
- **Prochaine action.** Aucune prévue.

## 22 décembre 2026 — Doigt caméra : tour à 360° autour de la voiture et tête tournée dans le cockpit (Web et Godot)

Claude Code · `claude/beautiful-darwin-3kydvx` · départ `e0b31e2` (main) · demande du propriétaire : un doigt pour tourner à 360° autour de la voiture, ou regarder à gauche et à droite en vue cockpit

- **Avant.** Web : aucun réglage de la caméra au doigt. Godot : le tour existait, mais en vue cockpit il faisait sortir de l'habitacle, et rien ne l'annonçait à l'écran.
- **Geste, identique dans les deux versions.** Doigt posé dans la moitié droite hors des pédales, ou second doigt à gauche ; braquage et gaz restent tenus. Largeur de l'écran = un tour, hauteur = 2 rad. La vue reste où on la laisse à l'arrêt et revient derrière la voiture (devant, dans le cockpit) dès que la voiture roule ou accélère, doigt levé.
- **Cockpit.** Le doigt tourne la tête à gauche ou à droite, 80° au plus de chaque côté. À 90° et au-delà, la roue arrière et le dossier du siège entrent dans l'image (rendus `ht`, `mk`, `tr`, `rd`). Pas de mouvement vertical. Entrer dans le cockpit ou en sortir remet le regard à zéro.
- **Web, [docs/index.html](docs/index.html).** État `CO` et `LOOK`, zone `#lkz`, `lookOn` / `lookMv` / `lookEnd`, bras `camArm` et `camArmIn` (portage de `_arm` et `_arm_in`), `updCam`, `ckCam`. Au repos, la caméra est la même qu'avant.
- **Godot, [scripts/camera/car_camera.gd](scripts/camera/car_camera.gd).** `LOOK_MAX`, `orbit_drag`, `next_mode`, `_process` (le cockpit n'est plus quitté), `_cockpit`.
- **Murs (deux versions).** Pendant un tour, voiture contre une façade de City, la caméra pouvait entrer dans la voiture : elle passe au-dessus. Coins de rue : repoussée deux fois, 1,5 m des façades partout (1,08 m avant avec `tr`).
- **Indice « Glisse pour regarder ».** Même principe que « Glisse pour braquer », effacé au premier toucher : `#lkhint` et `LookHint` de [scripts/ui/touch_controls.gd](scripts/ui/touch_controls.gd). Conseil du menu complété ([scripts/ui/main_menu.gd](scripts/ui/main_menu.gd), page web).
- **Tests.** [tools/regression/look_touch.gd](tools/regression/look_touch.gd) et [tools/regression/look_touch_web.js](tools/regression/look_touch_web.js), vrais événements tactiles à plusieurs doigts : tour complet, braquage et gaz tenus, second doigt à gauche, retour, butées du cockpit, changement de vue ; balayage de 3 456 positions (places de départ et bords, trois vues) : caméra dans l'arène, au-dessus du sol, hors de la voiture.
  - Web, Low : `ht` en 844 × 390, 390 × 844 et 667 × 375 ; arènes 0, 3, 5, 6, 7, 8 (`ht`), 5 (`mk`), 7 (`tr`) : 0 échec.
  - Godot, Low : arènes 0, 3, 5, 6, 7 (`ht`), 7 (`tr`), 8 (`mk`) sans affichage ; captures en Compatibilité 844 × 390 et 390 × 844 : 0 échec. `cockpit_match.gd` OK ; `--import` 0 erreur ; `node --check` OK.
- **Fusion de `main` (`27443c6` : fluidité Web, Murmure et Sillage).** Conflit sur ce journal seulement, les deux côtés gardés. Tests repassés sur le résultat : Web arène 0 `ht` (Low en 844 × 390 et 390 × 844, xHigh en 844 × 390) et arène 7 `tr` ; Godot arène 0 `ht` : 0 échec. Import : 16 lignes d'erreur au premier passage (images locales de `mu` et `my` remplacées), 0 au second.
- **Seconde fusion de `main` (`fa50c27` : logo, vue intérieure sans freeze, Éclaireur).** Conflits : `updCam` (même repli extérieur écrit des deux côtés, un seul gardé) et ce journal. Le cockpit web se charge maintenant en plusieurs images, vue extérieure en attendant : un tour fait à ce moment aurait suivi dans l'habitacle, au-delà de 80°. `updCam` remet donc le regard à zéro quand le cockpit s'affiche ou se quitte (`CO.in`), à la place de `cycleCam`. Cas ajouté au test web.
  - Repassés sur ce résultat : Web `ht` Low 844 × 390, `mk` Standard 390 × 844, `tr` xHigh à City ; Godot `ht` arène 0 : 0 échec. Import : 0 erreur au second passage.
- **Limites.** Tactile simulé dans Chromium et Godot ; vrai téléphone non essayé (Safari iPhone en particulier). FPS non mesurés (aucun objet ni dessin ajouté en jeu). Doigt seulement : souris et manette inchangées. Mode spectateur : commandes tactiles cachées, comme avant.
- **Reprise.** PR 178, fusion demandée par le propriétaire. Prochaine action : essai sur iPhone.

## 22 décembre 2026 — Skatepark « Urban Fury Festival » · Jalon 1 : tracé reconstruit pour des voitures (web et Godot)

- **Agent, branche, départ.** Claude Code, `claude/skatepark-urban-fury`, depuis `1c313e8`. Portée : web et Godot. Ce jalon ne traite que la jouabilité ; l'enceinte de stade, le sol peint et l'éclairage de l'ancienne carte sont encore affichés et partent au jalon suivant.
- **Avant (`1c313e8`), mesuré.** Aire de 184 × 122 m, coins de 26 m, relevé de 4,6 m, deux ponts sur piliers, cuvettes, spines, funbox raides.
  - Godot, 4x4 (`jp`), 13 essais plein gaz sur les modules : 4 sans tonneau ni arrêt. Partie d'IA de 45 s : 23 blocages de 4 s, 6,1 s de voiture retournée, une voiture à 13,6 m de haut.
  - Web, partie d'IA de 30 s : 8 blocages de 4 s, 10,4 s de voiture retournée, une voiture à 24,3 m de haut.
- **Constat qui a dicté le dessin.** Dans Godot, une voiture qui garde les gaz en l'air cabre (1,4 rad/s², `car.gd`) : au-delà d'environ 1,2 s de vol elle retombe sur le toit. L'IA ne lâche jamais les gaz et ne connaît pas le relief. Tout module abordable de n'importe où doit donc rester bas et à grand rayon ; le seul module haut est fermé sur son flanc. Trois dessins essayés avant celui-ci, écartés par les essais : rampe libre de 3 m au milieu de l'aire (tonneau par les flancs, jusqu'à 14 m de haut), funbox de 1,2 m à rampes de 6 m (rayon de 5 m, voiture catapultée à 9 m), relevé de 1,2 à 1,8 m interrompu devant l'arche (le 4x4 verse en frottant la barrière).
- **[tools/skate_plan.py](tools/skate_plan.py)** (nouveau) : source unique du tracé. Aire de 184 × 132 m, coins de 38 m. `edge` : relevé continu de 0,8 m sur 12 m au pied de la barrière, qui s'élargit en quarter de 2,6 m sur 16 m à l'est et au sud. `big`, `big_profile` : grande rampe adossée à la barrière nord, saut vers l'ouest (entrée de 6 m, pente de 10 %, nez arrondi, plateau à 2,7 m, réception de 32 m à 10 %). `rail`, `rail_sd` : garde-corps plein côté piste. `funbox` : un plateau de 0,8 m à rampes de 11 m. `props` : 29 accessoires. `spawns` : ellipse sur l'esplanade. `check` : pente hors relevé sous 7,5°, 12 m de sol plat sur les quatre côtés de la boucle, départs et accessoires à plat. Écrit `scripts/arena/skate_data.gd` et le bloc `/*SKATE<*/` de `docs/index.html`.
- **[tools/gen_arenas.py](tools/gen_arenas.py)** : dimensions, `BANK` et relief du Skatepark pris dans `skate_plan` ; `skate_fn`, `BRIDGES`, `BOWLS`, `BOXES`, `SPINES` retirés. `assets/arenas/skatepark.tres` régénéré (377 × 273, 0 à 2,70 m). Les sept autres `.tres` sont inchangés après régénération.
- **[scripts/arena/arena.gd](scripts/arena/arena.gd)** : ponts retirés (`BRIDGES`, `bridges`, `_build_bridges`, `_box`), `ground_y` rend `height_at` ; `spawn_at` et `show_pos` lisent `SkateData` ; `_build_rail` (nouvelle) : 18 boîtes de collision le long du garde-corps, 4 m au-dessus de la rampe ; `psdf` et `psdf_normal` comptent le garde-corps au Skatepark.
- **[scripts/arena/arena_props.gd](scripts/arena/arena_props.gd)** : `_placements` pose `SkateData.PROPS`, anciens accessoires retirés.
- **[scripts/ai/ai_driver.gd](scripts/ai/ai_driver.gd)** : `_near_rail` (nouvelle) ; à moins de 6 m du garde-corps, l'IA s'écarte selon sa normale au lieu de viser le centre de l'aire. Sans effet hors du Skatepark.
- **[docs/index.html](docs/index.html)** : tables `AZ`, `AR` ; bloc `/*SKATE<*/` (`SKP`, `skBig`, `skH`, `skRl`, `skSp`) ; `bumpFn`, `BANK`, départs, `PLACE`, `showGarage` ; `psdf` compte le garde-corps ; `wsdf`, `wsdfN`, `skIn` (nouvelles) pour l'IA (`think`), les tirs Nawak, les accessoires (`propStep`) et la caméra de fin ; `WPTS` : quatre points de contact de plus sur les flancs au Skatepark ; meshes d'accessoires créés pour `SKP.PR`. Retirés : `BRIDGES`, `BOWLS`, `BOXES`, `SPINES`, `brAB`, `skateFn`, `deckAt`, rendu des ponts ; `gAt` rend `hgt`.
- **[tools/regression/skatepark.gd](tools/regression/skatepark.gd)**, **[tools/regression/skatepark_web.js](tools/regression/skatepark_web.js)** (nouveaux) : mêmes poses, caméras et épreuves des deux côtés. `essais` (21 abords plein gaz, bouclier levé ; échec sur tonneau, arrêt loin d'une barrière, sortie de l'aire ou garde-corps traversé), `saut` (16, 20, 24 m/s et à fond, gaz maintenus en l'air), `parcours` (tour au sol), `releve` (tour à 5 m de la barrière), `partie` (IA seule).
- **Tests, Low, rendu logiciel.**

  | Épreuve | Godot | Web |
  |---|---|---|
  | `essais`, 21 abords | 21/21 pour `g1`, `jp`, `mx`, `bs` | 21/21 pour `jp`, `mx` (`g1` : 21/21 avant le durcissement du critère) |
  | `saut` à fond | `jp` 31 m/s : 0,9 s en l'air, assiette 14° ; `g1` 31 m/s : 27° ; `mx` 28 m/s : 16° ; aucun dégât | `jp` 31 m/s : 0,9 s, 35°, 100 → 97 PV ; `mx` 28 m/s : 10° |
  | `parcours` et `releve` | 24/24 points, aucun arrêt ni marche arrière, 99 à 100 PV (`g1`, `mx` ; `jp` : `releve`) | idem (`jp`, `mx` : `releve` ; les trois : `parcours`) |
  | `partie` d'IA | 45 s : 2 blocages de 4 s, 0 s retournée, 0,36 m de haut au plus | 30 s : 0 blocage, 0 s retournée, 0,11 m, 0 erreur de page |

- **Contrôle indépendant** (sous-agent, lecture de code et calcul) : relief Python contre `skH` sur une grille de 1 m et 5 000 points, écart de 1e-15 m ; garde-corps 3e-14 m ; départs identiques ; accessoires identiques ; `HGT` web contre `.tres` 5e-4 m ; aucune différence de relief, de boue, de `psdf` ni de `gAt` sur les sept autres arènes entre `origin/main` et cette branche. Ses remarques ont été corrigées dans ce commit : IA, tirs et accessoires web qui ignoraient le garde-corps, cinq défauts de mesure des bancs. Le critère durci a ensuite montré qu'un camion franchissait une collision de 1,1 m : portée à 4 m.
- **Limites.** Sur le web, sous 28 m/s la voiture ne décolle pas du nez de la rampe (physique propre au web), elle suit la réception. L'IA ne monte presque jamais sur les modules (2 % du temps). Dans `psdf` le garde-corps est de hauteur infinie, dans Godot la boîte fait 4 m. Les épreuves de l'ancien tracé (`ESSAIS=avant`) ont été mesurées avec une version antérieure du banc, sans le critère de traversée. Aucun essai sur iPhone, Mac ni carte graphique réelle. Les autres arènes n'ont pas été relancées en jeu à ce jalon.
- **Prochaine action.** Jalon 2 : retirer l'enceinte de stade du Skatepark, construire le quartier, le festival, le sol peint et l'heure bleue.

## 22 décembre 2026 — Skatepark « Urban Fury Festival » · Jalon 2 : le quartier, le festival et l'heure bleue (web et Godot)

Claude Code · `claude/skatepark-urban-fury` · base `911a944` (jalon 1) · web et Godot · suite de l'entrée « Jalon 1 »

- **Avant (`911a944`).** Le tracé du jalon 1 roulait encore dans l'ancien décor : enceinte de stade (tribunes, toit translucide, 12 500 spectateurs), mur rouge et blanc, sol d'enrobé avec quadrillage et tags peints (canvas côté web, image de `gen_ground.py` côté Godot), ciel de jour commun, pluie limitée à la piste centrale à cause du toit.
- **Parti pris.** Un festival de sports mécaniques sur une ancienne place industrielle fermée à la circulation, à l'heure bleue. L'aire est en contrebas : la rue est au niveau du haut du relevé (0,8 m), les plateformes derrière les quarters à 2,6 m. Nord : entrepôt de brique dont le pignon porte la fresque (60 × 15 m), derrière la grande rampe. Est : halle aux verrières éclairées, quai. Sud : village sur une terrasse (tentes, régie, deux tribunes démontables, panneaux de partenaires inventés, cafés). Ouest : arche de treillis « DESTRUCTION FURY ! » sur une avenue fermée, dans l'axe de la dernière lueur ; police, ambulance et véhicule de sécurité derrière les barrières. Angles : blocs en biais, trois écrans géants, quatre mâts de projecteurs, deux remorques de retransmission, une grue caméra. Au loin, 83 tours. Aucune marque réelle.
- **[tools/gen_skate.py](tools/gen_skate.py)** (nouveau) : écrit [assets/arenas/skate_scene.gd](assets/arenas/skate_scene.gd) (`SkateScene.DECOR`) et [docs/maps/skatepark.json](docs/maps/skatepark.json), les mêmes nombres pour les deux clients. Familles de City (`body`, `bm`, `bs`, `bg`, `quad`, `roof`, `cyl`, `tree`, `leaf`, `car`) et familles nouvelles : `bw` (faces de projecteurs), `scr` (écrans), `flag`, `crowd` (1 138 spectateurs sur plateformes, balcons et tribunes), `crane`, `halo`, `light`, `flash`.
- **[tools/gen_skate_atlas.py](tools/gen_skate_atlas.py)** (nouveau) : atlas 8 × 8 du quartier ([assets/textures/skate_fac_a.jpg](assets/textures/skate_fac_a.jpg), `skate_fac_e.jpg` pour la lumière, copies `docs/tex/skate_fac_{a,a1k,e}.jpg`) : brique, façades contemporaines, verrières de halle, tours du lointain, toile, tôle, fresque originale, enseigne de l'arche, quatre panneaux de partenaires inventés, bâches de barrière, deux visuels d'écran. Réutilise les fonctions de `gen_city_facade.py`.
- **[tools/gen_blue_sky.py](tools/gen_blue_sky.py)** (nouveau) : ciels `blue` (dégagé, lueur à l'ouest selon `skate_plan.GLOW`) et `blue_b` (couvert) en `assets/textures/sky/`, et `docs/tex/sky_blue.jpg` en équirectangulaire complet (2048 × 1024, comme `sky_city.jpg`). Première version en demi-hauteur : le shader du ciel web n'en montrait que le haut, sans la lueur ; corrigé avant ce commit.
- **[tools/skate_plan.py](tools/skate_plan.py)** : `SUN` (lumière des mâts, haute, du sud-est) et `GLOW` (direction de la lueur) ; `skate_data.gd` et le bloc `/*SKATE<*/` de `docs/index.html` régénérés.
- **[tools/gen_ground.py](tools/gen_ground.py)**, `paint_skate()` : béton coulé en dalles de 6 m sciées, reprises, esplanade quartzée cernée d'une ligne usée, couloirs lustrés, gomme dans les virages, relevé à joints parallèles avec arête d'acier en tête des quarters, rampe en résine sombre fléchée, cercle de l'événement, pavés hors de la barrière. Écrit aussi `docs/maps/skatepark_sol_{c,b,r}.webp`. L'image web est assombrie (gamma 1,35, puis × 0,68 à l'entrée suivante) et celle de Godot à peine éclaircie (0,94) : à peinture égale, mesuré sur captures, le sol web sortait presque blanc sous les projecteurs.
- **[scripts/arena/skate_decor.gd](scripts/arena/skate_decor.gd)** (nouveau, `SkateDecor extends CityDecor`) : boîtes, travées, toits, fûts, arbres et véhicules par les méthodes de `CityDecor` ; écrans ([shaders/skate_screen.gdshader](shaders/skate_screen.gdshader)), drapeaux (`flag.gdshader` existant), public (`crowd.gdshader` existant), halos ([shaders/skate_halo.gdshader](shaders/skate_halo.gdshader)), grue dont la flèche balaie la terrasse, vraies lumières sans ombre à partir de High (8 en High, 16 en xHigh). `_process` : allumage avant le départ d'après `Main.count` (écrans, puis panneaux et lignes, puis projecteurs).
- **[scripts/arena/city_decor.gd](scripts/arena/city_decor.gd)**, `_facades(a, tex_a, tex_e)` : l'atlas devient un paramètre, celui de City par défaut (City inchangée).
- **[scripts/arena/arena_decor.gd](scripts/arena/arena_decor.gd)** : le Skatepark ne construit plus tribunes, toit ni abords ; `_ready` crée `SkateDecor` et la pyrotechnie ; `set_night` relaie. `RD` et `OY` n'ont plus de cas Skatepark.
- **[scripts/arena/arena.gd](scripts/arena/arena.gd)** : mur rouge et blanc caché au Skatepark (la collision reste) ; paramètre `grain` du sol à 0,35.
- **[shaders/ground.gdshader](shaders/ground.gdshader)** : `uniform float grain = 1.0` pondère le détail d'enrobé (albedo et normale) là où `v_tar` vaut 1 ; à 1, le calcul est le même qu'avant pour les autres arènes.
- **[shaders/crowd.gdshader](shaders/crowd.gdshader)** : `uniform float lift = 0.0` (part de lumière propre). Le public du festival, à contre-jour des projecteurs, sortait noir ; `SkateDecor` le règle à 0,38. Sans effet ailleurs (0 par défaut).
- **[scripts/arena/weather.gd](scripts/arena/weather.gd)** : `_bh` (heure bleue) ; au Skatepark la lumière directionnelle est celle des mâts, de jour comme de nuit ; brume, hémisphère, appoint ambre venant de l'ouest ; ciels `blue`, `blue_b` ; plus de collines ; la pluie tombe partout (plus de toit). **[scripts/arena/backdrop.gd](scripts/arena/backdrop.gd)** : couleurs d'horizon `blue` et `blue_b`. **[shaders/rain.gdshader](shaders/rain.gdshader)** et **[scripts/fx/pyro.gd](scripts/fx/pyro.gd)** : cas Skatepark supprimés.
- **[docs/index.html](docs/index.html)** : `cityBuild(d, pre, ext)` (préfixe d'atlas et suite propre à l'arène ; City appelle comme avant) ; `skateDecor()` et `skateBuild()` (projecteurs, fûts, écrans, drapeaux, public, halos, grue, `NFX.skT` pour l'allumage et le mouvement, appelé par `hqUpd`) ; l'enceinte quitte la scène comme pour City, seuls `crowd` et `heads` restent et sont replacés sur les plateformes (mélangés, pour qu'un réglage Public plus bas éclaircisse toutes les tribunes de la même façon ; au moins 75 %) ; plus de quadrillage ni de tags au canvas, sol chargé depuis `maps/skatepark_sol_*` ; `setTod` : branche de l'heure bleue ; ciel `tex/sky_blue.jpg` ; sapins, collines et abords non créés ; feux d'artifice et pluie sans cas Skatepark ; grain d'enrobé atténué dans le shader du sol pour cette arène seulement.
- **[tools/regression/skatepark.gd](tools/regression/skatepark.gd)** et **[skatepark_web.js](tools/regression/skatepark_web.js)** : vues `hall`, `tribune`, `regie`, `secours`, `nord` ; `ARENE=<n>` pour charger une autre arène.
- **Tests** (rendu logiciel : Godot `opengl3` sous xvfb, web Chromium SwiftShader) :
  - Godot Low et xHigh, vues `ensemble`, `depart`, `haut`, `rampe`, `arche`, `village`, `tribune`, `hall`, `regie`, `secours`, `nord`, `porte` regardées une à une ; aucun `SCRIPT ERROR` ; chargement 23 à 35 s en Low, 45 à 61 s en xHigh (machine partagée, valeurs indicatives).
  - Web Low et xHigh, vues `ensemble`, `depart`, `haut`, `porte`, `hall`, `nord`, `village`, `tribune` ; 0 erreur de page.
  - Godot, partie d'IA de 20 s en Low : 7 voitures sur 8 vivantes, 0 blocage de 4 s, 0 s retournée, 0,05 m de haut au plus.
  - Godot, `essais` : 21/21 pour `jp` et 21/21 pour `g1` lancés seuls ; 20/21 pour `jp` lancés à la suite d'une partie dans le même processus (« quarter est rasant » : 0,5 s retournée). Écart non expliqué à ce jalon.
  - Godot Standard sous la pluie : sol mouillé, ciel `blue_b`, pas d'erreur.
  - City et Stade chargés dans les deux clients (`ARENE=7`, `ARENE=0`) : rendu normal, 0 erreur.
- **Limites.** Pas encore vérifié : la nuit, l'allumage pendant le décompte en jeu, une partie web sur le nouveau décor, le rendu Mobile de Godot, les performances Low et xHigh avant/après, les cinq autres arènes. Pas de vraies lumières côté web (trop coûteuses dans three.js r128) : la lumière des façades, des lignes et des halos y est émissive à toutes les qualités. La caméra de poursuite web peut encore sortir de 2,5 m derrière la barrière. Aucun essai sur iPhone, Mac ni carte graphique réelle.
- **Prochaine action.** Finition artistique (arche, village, matières de près), nuit, moment signature, puis parties réelles, mesures et contrôle indépendant.

## 22 décembre 2026 — Skatepark « Urban Fury Festival » · Jalon 3 : moment signature, parité des qualités, corrections du contrôle (web et Godot)

Claude Code · `claude/skatepark-urban-fury` · base `43fc8fb` (jalon 2) · web et Godot · suite de l'entrée « Jalon 2 »

- **Avant (`43fc8fb`).** Pendant le décompte seules les matières lumineuses s'allumaient, la lumière des mâts restait fixe. Mesuré sur captures (même caméra, zone de sol devant l'arche) : le béton sortait à 155 sur 255 en Low Godot et 148 à 160 sur le web, contre 116 à 125 en Standard, High et xHigh Godot : en Low le sol était la zone la plus claire de l'image, à contresens de l'heure bleue. L'arche faisait 17 m.
- **Moment signature.** [scripts/arena/weather.gd](scripts/arena/weather.gd) : `static var key_gain` (1 partout, remis à 1 par `_apply_time_of_day` et par `SkateDecor._exit_tree`) multiplie la lumière directionnelle dans `_apply_weather` ; `set_key()` l'applique tout de suite, car sous High `_process` ne repasse pas par `_apply_weather`. [scripts/arena/skate_decor.gd](scripts/arena/skate_decor.gd), `_apply` : la lumière des mâts monte de 45 % à 100 % avec les projecteurs. Web : `NFX.key`, lu par `wxUpd` (`??1` ailleurs) et appliqué directement sous High. Séquence identique des deux côtés (s = 3,6 − décompte ; écrans 0 à 1 s, panneaux et lignes 0,7 à 1,9 s, projecteurs et lumière 1,6 à 3,2 s).
- **Faisceaux des mâts** (High et xHigh, les deux clients) : famille `beam` de [tools/gen_skate.py](tools/gen_skate.py) (4 cônes), `SkateDecor._beams` (maillage `Backdrop.beam_mesh()`, shader `flood_beam.gdshader`, matériau propre), `bmM` côté web (clone de `BEAMM2`). Leur force suit l'allumage.
- **Arche** : 21 m, enseigne de 33 × 5,5 m, deux lignes ambre par pied, projecteurs au sol. Les quatre halos de taille 0,1 des mâts, inutiles, ne sont plus écrits (38 halos).
- **Parité du sol.** [shaders/ground.gdshader](shaders/ground.gdshader) : `uniform float lo_gain = 1.0`, gain de l'enrobé du chemin sans atlas ; [scripts/arena/arena.gd](scripts/arena/arena.gd) le met à 0,62 au Skatepark seulement. [tools/gen_ground.py](tools/gen_ground.py) : image web × 0,68 ; en-tête complété (sorties `docs/maps/<arène>_sol_*`). Après : 127 (Low Godot), 125 (Standard), 116 (High), 118 (xHigh), 115 (web Low).
- **Corrections issues du contrôle indépendant** (sous-agent, lecture et calcul) :
  - Godot High et xHigh : la sonde de reflets est capturée une seule fois pendant le préchauffage, où l'état est déjà `COUNT` : elle aurait gardé un festival éteint. `SkateDecor._process` n'applique l'allumage que hors `_warming`. Non observé en rendu (les bancs `opengl3` n'utilisent pas la sonde).
  - Web, sans atlas (Low) : un des quatre remplacements du grain cherchait `vec3 ac=…` alors que le shader écrit `…,ac=…` : il ne s'appliquait pas, avec un avertissement `grain` en console. Motif corrigé ; `skatepark_web.js` compte désormais cet avertissement comme une erreur.
  - Vraies lumières : 3 en High, 4 en xHigh (au lieu de 8 et 16). Le rendu Mobile accepte 8 lumières ponctuelles par maillage et `fx.gd` en ajoute jusqu'à 4 pour les feux.
  - Entrée « Jalon 2 » corrigée sur deux faits (83 tours ; gamma de l'image web).
- **Bancs** : vue `allumage` (quatre images du décompte, caméra fixe) dans [tools/regression/skatepark.gd](tools/regression/skatepark.gd) et [skatepark_web.js](tools/regression/skatepark_web.js) ; `set count` ajouté à `window.__derby` (outil de test, sans effet en jeu). [guides/agents/arenes.md](guides/agents/arenes.md) : outils et bancs du Skatepark.
- **Tests** (rendu logiciel : Godot `opengl3` sous xvfb, web Chromium SwiftShader, 960 × 540) :
  - Allumage : sol devant l'arche de 84 à 116 (Godot Low), de 83 à 115 (web Low), de 74 à 107 (Godot xHigh) entre la première et la dernière image du décompte ; captures regardées dans les deux clients.
  - Nuit, Low, deux clients : `ensemble`, `depart`, `porte`, `rampe`/`haut` regardées, 0 erreur.
  - Épreuves de conduite Godot (21 par voiture : chaque module de face, de biais, rasant, à contresens) : `g1` 21/21, `jp` 21/21 (deux fois), `mx` 21/21, `bs` 21/21. Lancées à la suite d'une partie dans le même processus, donc avec une voiture abîmée : `jp` 20/21 puis 19/21 (« quarter est rasant », « quarter sud de biais », « grande rampe à contresens » : 0,5 à 0,7 s sur le toit, la voiture se remet seule) ; `g1` et `mx` 21/21 dans ces mêmes conditions.
  - Épreuves web : `g1` 21/21, `jp` 21/21.
  - Sauts de la grande rampe, Godot : `g1` à 24 m/s 0,37 s en l'air, `bs` à 24 et 29 m/s 0,85 s, assiette de 11° au plus, 0 s retournée, 0 à 3 PV perdus. Web : `g1` lancée à 31 m/s 0,78 s en l'air, assiette 20°, 1 PV ; `jp` n'atteint pas la vitesse d'envol (limite connue du jalon 1).
  - Parties d'IA de 20 s, Low. Godot (joueur `jp`, `g1`, `mx`) : 7 ou 8 voitures vivantes sur 8, 0 s retournée, 0 sortie, 0 ou 1 arrêt de 4 s. Web (`jp`, `g1`) : 0 arrêt, 0 s retournée, 0 sortie, 0 erreur.
  - Temps d'image, voitures figées, même caméra, avant (`1c313e8`) → après ; mesures relatives, rendu logiciel :

  | | Avant | Après |
  |---|---|---|
  | Godot Low | 357 ms, 711 appels, 1,08 M primitives | 310 ms, 632 appels, 1,00 M |
  | Godot High | 8 909 ms, 529 appels, 2,22 M | 9 006 ms, 608 appels, 2,38 M |
  | Web Low | 415 ms, 524 appels, 457 k triangles | 336 ms, 495 appels, 444 k |
  | Web High | 2 589 ms, 477 appels, 594 k | 2 927 ms (médiane 2 704 contre 2 564), 525 appels, 499 k |

  - Chargement jusqu'au départ : Godot Low 28 s → 26 s, High 36 → 40 s, xHigh 66 → 66 s ; web Low 56 → 53 s, High 183 → 160 s (machine partagée, à ± 10 %).
  - Autres arènes, Low : les sept chargent dans les deux clients, 0 `SCRIPT ERROR`, 0 erreur de page ; City avant/après à la même caméra : images identiques (écart 0,0) ; Champ de maïs : écart moyen 1,7 sur 255 (animation).
- **Limites.** xHigh Godot : 120 images de mesure ne tiennent pas dans le temps imparti en rendu logiciel, la qualité supérieure mesurée est High. En High le décor coûte 79 appels de plus côté Godot et 48 côté web (faisceaux, halos, écrans, grue de 8 maillages côté web). Le réglage « Décors » ne réduit pas le quartier (comme City). L'IA n'emprunte presque pas les modules (0 à 10 % du temps). Écarts de réglage connus entre clients, compensant l'absence de tonemap dans les shaders web : émission des façades 1,7 / 1,5, halos 0,5 / 0,3, gain des écrans. Reste du code Skatepark devenu inatteignable dans `arena_decor.gd` (cas de l'ancienne enceinte) et uniform `uA3` de la pluie web figé à 0. Aucun essai sur iPhone, Mac ni carte graphique réelle.
- **Prochaine action.** Aperçu du menu, planche de livraison, note de reprise, PR.

## 22 décembre 2026 — Skatepark « Urban Fury Festival » · Jalon 4 : sol recalé sur le rendu Mobile, aperçu du menu (web et Godot)

Claude Code · `claude/skatepark-urban-fury` · base `e06b3eb` (jalon 3) · web et Godot · corrige le « Parité du sol » de l'entrée « Jalon 3 »

- **Avant (`e06b3eb`).** Le niveau du béton avait été réglé sur les captures Godot en `opengl3` (rendu Compatibilité) : image Godot éclaircie (gamma 0,94), image web assombrie (gamma 1,35 × 0,68), gain `lo_gain` de 0,62 en Low. Premier passage dans le vrai rendu du projet (Mobile, Vulkan logiciel lavapipe) : le sol y sortait à 154 (Low) et 171 (High) contre 97 et 87 sur le web. Mesure de contrôle sur l'ancienne arène (`1c313e8`), même caméra, Low : web 210, Godot Mobile 210, Godot `opengl3` 179. À image égale, le rendu Mobile et le web donnent donc le même sol ; c'est `opengl3` qui l'assombrit, et le réglage du jalon 3 partait du mauvais repère.
- **[tools/gen_ground.py](tools/gen_ground.py)**, `paint_skate()` : une seule image pour les deux clients (gamma 1,35 × 0,82) ; `assets/arenas/ground/skatepark_c.webp` et `docs/maps/skatepark_sol_c.webp` régénérés.
- **[shaders/ground.gdshader](shaders/ground.gdshader)** et **[scripts/arena/arena.gd](scripts/arena/arena.gd)** : `lo_gain` retiré (annule l'ajout du jalon 3 ; le shader ne garde que `grain`).
- **[tools/gen_map_previews.gd](tools/gen_map_previews.gd)** : caméra propre au Skatepark (au-dessus de la halle, vers l'esplanade, la fresque, l'arche et la dernière lueur). `assets/ui/maps/skatepark.webp` et sa copie `docs/maps/skatepark.webp` (menu et écran de chargement des deux clients) refaits, cette fois en rendu Mobile (`--rendering-method mobile --rendering-driver vulkan`).
- **Tests.**
  - Sol devant l'arche, Low, même caméra : Godot Mobile 129, web 130 ; caméra de conduite : Godot Mobile 120, web 119. Allumage en rendu Mobile : 101 → 135.
  - Godot en rendu Mobile (lavapipe) : Low 9 vues et High 2 vues regardées, 0 `SCRIPT ERROR` ; chargement 215 s en Low et 764 s en High dans ce rendu logiciel (sans valeur pour une vraie carte graphique).
  - Web High, 12 vues et 2 images du décompte à 1 280 px : 0 erreur de page.
  - Les épreuves de conduite, parties d'IA, temps d'image et contrôles des autres arènes de l'entrée « Jalon 3 » n'ont pas été relancés : ce commit ne change qu'une image de sol, un uniform de shader et l'aperçu.
- **Limites.** En rendu Compatibilité (`opengl3`, export Web de Godot), le sol du Skatepark sort plus sombre que dans le rendu Mobile et le jeu web (écart du moteur, déjà présent avant : 179 contre 210). Les valeurs propres à Godot réglées sur `opengl3` aux jalons 2 et 3 (émission des façades 1,7, halos 0,5, `lift` du public 0,38) n'ont été revues en rendu Mobile qu'à l'œil, sur ces captures. Reflets de la sonde et plafond de lumières en High : vus sans défaut sur deux captures seulement. Aucun essai sur iPhone, Mac ni carte graphique réelle.

## 22 décembre 2026 — Skatepark « Urban Fury Festival » · Fusion de `main` et note de reprise (web et Godot)

Claude Code · `claude/skatepark-urban-fury` · base `82752fa` (jalon 4) + `origin/main` `44e3ece` · web et Godot

- **Fusion de `main`** (cockpit, Dôme, menu et fiches, véhicules, peintures et éclairage, fluidité Web, nouveau logo). Cinq conflits, les deux côtés gardés :
  - [docs/index.html](docs/index.html) : cinq blocs, fusionnés mot à mot (les ajouts `A3` de cette branche dans les lignes que `main` a aussi modifiées : paramètres de l'enceinte et `rowH`/`KS` du Dôme, chargement du sol peint et `dLo`, retrait de l'enceinte, `wxUpd`, `__derby`).
  - [scripts/arena/arena_decor.gd](scripts/arena/arena_decor.gd) : `VT0`, `KS`, `TR2` de `main` ; `RD` et `OY` sans cas Skatepark.
  - [scripts/arena/weather.gd](scripts/arena/weather.gd), `_apply_weather` : `key_gain` de cette branche et correction d'ombre du rendu Compatibilité de `main`.
  - [shaders/crowd.gdshader](shaders/crowd.gdshader) : `df_out` de `main` et `lift` de cette branche.
  - `log.md` : entrées de `main` puis celles du Skatepark.
- **Mise au format de `main`.** `main` convertit désormais les couleurs pour le rendu Compatibilité (`shaders/inc/rendu.gdshaderinc`, `df_in` / `df_out`) : son constat rejoint celui du jalon 4 (sol trop sombre en `opengl3`). [shaders/skate_screen.gdshader](shaders/skate_screen.gdshader) et [shaders/skate_halo.gdshader](shaders/skate_halo.gdshader) suivent la même convention (neutre en rendu Mobile).
- **Tests après fusion** (Low, rendu logiciel) :
  - Import Godot : 0 `SCRIPT ERROR` au second passage (le premier signale les nouvelles images de `main` pas encore importées).
  - Godot rendu Mobile : `porte` et `depart`, 0 `SCRIPT ERROR`, sol à 129 et 120, comme avant la fusion ; web : 130 et 119, 0 erreur de page. Godot `opengl3` : sol à 163 et 143 avec la conversion de `main` (plus clair que le rendu Mobile, là où il était plus sombre avant).
  - Allumage du décompte : regardé dans les deux clients.
  - Épreuves de conduite : Godot `jp` 21/21 lancées seules, 20/21 à la suite d'une partie (voiture abîmée : « quarter sud rasant », 0,8 s sur le toit) ; web `g1` 21/21. Parties d'IA de 20 s : 0 s retournée, 0 sortie, 0 arrêt de 4 s dans les deux clients.
  - Non relancés après fusion : temps d'image, High et xHigh, nuit, pluie, les sept autres arènes.

### Note de reprise

- **Mission / agent / date.** Refonte du Skatepark en « Urban Fury Festival » (prompt du propriétaire, sept parties) · Claude Code · 22 décembre 2026.
- **État Git.** Branche `claude/skatepark-urban-fury`, à jour de `main` (`44e3ece`), poussée ; PR en brouillon vers `main`, sans fusion (demande du propriétaire).
- **Travail accompli.** Tracé reconstruit pour des voitures (jalon 1) ; enceinte de stade remplacée par un quartier à l'heure bleue, festival, fresque, arche, écrans, public, grue (jalon 2) ; allumage pendant le décompte, faisceaux, corrections du contrôle indépendant (jalon 3) ; sol recalé sur le rendu Mobile, aperçu du menu et de l'écran de chargement (jalon 4).
- **Validation.** Voir les entrées des jalons 1 à 4 et les tests ci-dessus. Tout a été mesuré en rendu logiciel (Godot `opengl3` et Mobile par lavapipe, web par Chromium SwiftShader).
- **Points ouverts.**
  - Aucun essai sur iPhone, Mac ni carte graphique réelle ; les temps d'image ne valent que comparés entre eux.
  - La Jeep abîmée par une partie peut passer 0,5 à 0,8 s sur le toit en longeant un quarter à pleine vitesse ; intacte, elle passe les 21 épreuves.
  - L'IA n'emprunte presque pas les modules ; sur le web la Jeep n'atteint pas la vitesse d'envol de la grande rampe (limite connue du jalon 1).
  - En High, le décor coûte 79 appels de dessin de plus côté Godot et 48 côté web ; le réglage « Décors » ne réduit pas le quartier.
  - Réglages propres à Godot revus en rendu Mobile à l'œil seulement (émission des façades, halos, `lift` du public) ; reflets de la sonde en High vus sur deux captures.
  - Code devenu inatteignable à nettoyer : cas Skatepark de l'ancienne enceinte dans `arena_decor.gd`, uniform `uA3` de la pluie web.
  - La PR 144 (Stade « Sous les projecteurs ») touche les mêmes fichiers (`arena_decor.gd`, `weather.gd`, `index.html`, `gen_ground.py`) : conflits à prévoir pour celle qui passera en second.
- **Prochaine action.** Essai par le propriétaire sur ses appareils, puis décision de fusion.

## 22 décembre 2026 — Skatepark « Urban Fury Festival » · Seconde fusion de `main` avant la fusion de la PR (web et Godot)

Claude Code · `claude/skatepark-urban-fury` · base `433ea8d` + `origin/main` `1adcb19` · web et Godot

- **Pourquoi.** Le propriétaire a demandé la fusion de la PR 179 ; entre-temps `main` avait reçu trois PR (vue intérieure sans freeze, Éclaireur, doigt caméra) et la PR était en conflit.
- **Conflits, les deux côtés gardés.** [docs/index.html](docs/index.html), `updCam` : la caméra au doigt de `main` (`camArm`, `CO`, `vm`) et, de cette branche, `wsdf` / `wsdfN` (barrière et garde-corps de la grande rampe) pour la caméra d'orbite de fin de partie ; fusion mot à mot. `log.md` : entrées de `main` puis celles du Skatepark. Aucun autre fichier du Skatepark n'est touché par `main`.
- **Tests après fusion** (Low, rendu logiciel) : import Godot, 0 `SCRIPT ERROR` au second passage ; Godot `opengl3` : `depart` et `porte` regardées, épreuves `jp` 21/21 ; web : `porte` regardée, épreuves `g1` 21/21, partie d'IA de 20 s (0 s retournée, 0 sortie, 2 arrêts de 4 s, 5 voitures vivantes sur 8), 0 erreur de page ; syntaxe des deux scripts de `docs/index.html` vérifiée.
- **Non relancés** : rendu Mobile, temps d'image, High et xHigh, nuit, pluie, autres arènes, caméra au doigt de `main` sur le Skatepark. Aucun essai sur iPhone, Mac ni carte graphique réelle.

## 22 décembre 2026 — Balèze (rm) · Carrosserie, faces avant et arrière refaites sur plan coté, faux logos, contrôle en jeu des tôles et vitres

Claude Code · `claude/friendly-hopper-g11ej9` · base [27443c6](https://github.com/aqmtsoudage/Destruction-Fury/commit/27443c6) · suite de la PR #88 (ajout de `rm`), même mécanisme que l'entrée « Murmure (mu) et Sillage (my) » · Web et Godot

- **Demande du propriétaire.** Reprendre la face arrière (deux feux difformes) et la face avant (formes, emplacements, bosses), contrôler les profils par IoU, garder les faux logos, puis vérifier en jeu que tôles et vitres n'ont pas le défaut du Cayenne.
- **Avant.** Caisse en bandes et pièces posées : bosses au capot, aux ailes et à la calandre, feux arrière plissés. En jeu, panneaux redécoupés 12 mm au-dessus de la caisse et longerons communs sous l'arrière.
- **Sources.** Plan coté https://www.dimensions.com/element/ram-1500-crew-cab-standard-bed-dt-5th-gen ; photos Wikimedia Commons citées dans `8707979`. Ni plan ni photo dans le dépôt.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)** :
  - `RmCab`, `RmBed`, `RmTail`, `RmGate`, `RmBar`, `RmBpr` (nouveaux) : cabine et capot, benne, hayon et pare-chocs sont des surfaces continues tirées de tables réglées sur le plan, avec nervures de capot et de toit, pli d'épaule, pli bas de porte et arches.
  - `rm_sheet`, `rm_cut`, `RmKit` (nouveaux) : phares, feux, calandre, vitres et ouvertures de pare-chocs découpés dans la tôle le long de leur contour, retour vers l'intérieur compris, et maillage aligné sur les plis (reflets nets sur le chrome).
  - `rm_x`, `rm_head_polys` réécrits : optiques à deux projecteurs et répétiteur, feux arrière à quatre zones, calandre à lames ondulées, antibrouillards, crochets, marchepied, attelage, deux sorties d'échappement, joints, poignées, rétroviseurs.
  - Faux logos : « RAM » sur la calandre et les portières, tête de bélier stylisée au hayon (et aux moyeux, sur les fiches du menu seulement : le jeu garde ses roues), « 1500 » au capot, « BALEZE » et « 4x4 » au hayon.
  - Chrome du Ram moins métallique (`chromeb`) : au Stade, le chrome commun reflétait le sol et virait au brun sur ces grandes surfaces. Les autres véhicules gardent le leur.
  - Fonctions partagées : `ht_corner` (seuil d'arrondi facultatif `thr`), `ht_body` (modificateurs retirés si `libre`), `pk_cut` (hauteurs facultatives `zh`). Valeurs par défaut inchangées.
- **[docs/index.html](docs/index.html)** : `rm` ajouté à `FLUSH`, `OWNTAIL` et `NOSPF` ; nouvelle valeur 3 de `NOSPF`, lue dans le shader de peinture : aucun autocollant de flanc. En xHigh, « FURY OIL » recouvrait le logo des portières. Valeurs 0, 1 et 2 inchangées.
- **[car_damage.gd](scripts/vehicle/car_damage.gd)** (`FLUSH`) et **[car_extras.gd](scripts/vehicle/car_extras.gd)** (`OWN_TAIL`) : `rm` ajouté. Masse, moteur, adhérence et points de vie inchangés.
- **Paquets `rm`** std et xHigh, deux .glb, bloc `rm` de `vehicles_meta.gd` et fiches du menu régénérés. Triangles Standard 62 861 → 86 360, xHigh 363 335 → 267 934 ; groupes 57 → 62. Poids std 482 → 767 Ko, xq 2 284 → 2 209 Ko.
- **Recouvrement du plan**, scène Standard. « Plis doux » : la mesure compte aussi les plis sans arête franche.

  | | profil | face | arrière | dessus |
  |---|---|---|---|---|
  | IoU | .9928 | .9913 | .9925 | .9945 |
  | courbes, écart médian | 2 mm | 2 mm | 0 mm | 2 mm |
  | courbes à moins de 10 mm | 86,5 % | 93,8 % | 90,7 % | 80,0 % |
  | idem, plis doux compris | 93,7 % | 96,3 % | 95,5 % | 88,7 % |

- **Tests.**
  - Web (Chromium, rendu logiciel, Stade) en Low, Standard et xHigh : avant, arrière, deux profils, vitres, phare, feu, vue basse. Vitres entières, phares dégagés, une seule paire d'échappements. Six chocs en Standard : casse normale.
  - Godot 4.7 stable officiel (SHA-512 vérifiée), copie hors dépôt aux textures réduites, Compatibility, OpenGL logiciel : mêmes vues en Low et xHigh, propres. Chocs avant, arrière, côté, tonneau, arrachement et contrôle du vide en Low : 0 morceau flottant, 0 `SCRIPT ERROR`. Plaques sombres au choc latéral : même aspect que `ht`, `mk`, `mu` et `pk`.
  - `CHECKW=1` : `WHEELCLASH` 0 en std et xHigh. `test_dfv_packages.py` : 33 + 33 validés. `test_web_vehicle_packages.js` : 4 cas OK. `node --check` OK.
  - Autres véhicules : paquets non touchés. Export Standard de `pk` et `ml` avec l'ancien et le nouveau code : mêmes sommets, triangles et groupes.
  - Fluidité web, Standard, huit `rm` très abîmés, rendu logiciel, deux passes alternées : 0,59 et 0,65 image/s avant, 0,55 et 0,57 après, soit environ −10 % dans ce cas extrême. Comparaison relative seulement.
- **Limites.**
  - Objectif de 90 % des courbes à moins de 10 mm non atteint de dessus, plis doux compris : nervures de toit et de capot, ligne d'axe, contour du troisième feu stop.
  - Standard est le plus lourd du parc (`pk` : 81 316 triangles).
  - High, rendu Godot Mobile, Standard dans Godot, multijoueur et appareil réel non vérifiés.
- **Fusion de `main` ([1adcb19](https://github.com/aqmtsoudage/Destruction-Fury/commit/1adcb19) : logo, cockpit web, Éclaireur, doigt caméra) dans la branche.** Conflits dans `log.md` (entrées des deux côtés gardées) et sur `FLUSH` de `docs/index.html` et `car_damage.gd` (union : `tg`, `rm`). Rejoué : export Standard de `rm` aux métadonnées identiques, `WHEELCLASH` 0, paquets 33 + 33, 4 cas de chargement web, `--import` Godot sans `SCRIPT ERROR`, vues web Standard et Godot Low sans défaut. Face à `main`, seul le bloc `rm` de `vehicles_meta.gd` change.
- **Seconde fusion de `main` ([d2f3082](https://github.com/aqmtsoudage/Destruction-Fury/commit/d2f3082) : Skatepark).** Conflit dans `log.md` seulement (entrées des deux côtés gardées). Rejoué : paquets 33 + 33, 4 cas de chargement web, `node --check`, `--import` Godot sans `SCRIPT ERROR`, vues du Ram au Stade en web Standard et Godot Low sans défaut.
- **Prochaine action.** Aucune prévue. Fusion dans `main` demandée par le propriétaire le 22 décembre.

## 22 décembre 2026 — Dégâts · Bords nets des ouvrants, fin des pointes de tôle (web et Godot)

Claude Code · `claude/charming-rubin-53hq4w` · base `27443c6` (travail commencé sur `a378ac4`, posé sur `main` avant le commit) · web et Godot · suite de « Bouseux (pk) · Courbes du plan reprises, panneaux arrachés à bords francs » (même défaut traité dans le modèle de `pk` ; ici au chargement, pour tous)

- **Demande du propriétaire.** « Corrige les pointes, puis la vue cockpit sp et p9. »
- **Avant.** Un ouvrant (capot, coffre, porte, aile) était pris triangle par triangle : son bord et celui de son trou suivaient les triangles, en pointes et en dents de scie. Les longues garnitures noires étaient partagées de même entre la caisse et l'ouvrant, en dents de peigne.
- **[docs/index.html](docs/index.html) (web).**
  - `panDefs` (nouvelle) : zones des ouvrants, calculées une fois par modèle ; mêmes limites qu'avant.
  - `cutPan` (nouvelle, appelée par `vGeoJ`) : les triangles à cheval sur une limite sont coupés dessus, leurs voisins au même point (aucune fente), les sommets du bord doublés. Exécutée par tranches.
  - `buildV` (`panel`), `expose`, `supCalc` : utilisent ces zones ; la tôle du bord reste en place quand le reste recule.
  - `supSlice` (nouvelle) et `supMesh` : une longue garniture est coupée en tranches entières de 25 cm au plus, arrêtées au bord des ouvrants ; une pièce rigide n'emporte que les tranches qu'elle touche de près. `supTv` (nouvelle) : le contact serré départage un petit morceau posé entre caisse et ouvrant (lettres de l'insigne de `x4`).
  - `vGeoJ` : doublures de passage de roue (`arch`) affinées à 20 cm. Les restes de tôle dentelés cachaient un écart entre la joue d'aile et la jambe de suspension après trois chocs latéraux très forts ; sans eux il se voyait plus souvent.
- **Godot.**
  - **[scripts/vehicle/panel_cut.gd](scripts/vehicle/panel_cut.gd)** (nouveau, `PanelCut`) : même coupe que `cutPan`.
  - **[scripts/vehicle/car_damage.gd](scripts/vehicle/car_damage.gd)** : `_type_data`, `_cut_panels`, `_panel` passent par `PanelCut` ; `_pan_defs`, `_sup_slice`, `_sup_tv` ajoutées ; `_sup_build` et `_sup_mesh` adaptées ; `_sup_vl` retirée (plus utilisée).
  - **[shaders/car_paint.gdshader](shaders/car_paint.gdshader)** : code de l'ouvrant dans l'alpha des sommets, -0,25 au bord de la zone (en place quand la tôle recule), +0,25 si l'ouvrant ne le couvre pas.
- **Vue cockpit.** `sp`, `p9` et `rr` sont corrigés dans `main` par la PR 170, dans les deux versions. La correction Godot préparée ici a été abandonnée au profit de celle-là ; de même la remise à l'endroit de la cabine de `rm`, déjà faite par la refonte des peintures. Aucun modèle régénéré.
- **Équilibre.** Inchangé (points de vie, seuils, masses, adhérence).
- **Tests réellement effectués.**
  - Contrôle « rien dans le vide », Low, 33 véhicules × 9 chocs (petit, cote, avant, arriere, coin, gros, tonneau, roue, latéral fort), sur `705df9f` : Godot 297 cas, 0 élément ; web 363 cas (deux tirages latéraux de plus), 1 (`tw`, voir limites), 0 erreur de page.
  - Même contrôle sur `27443c6`, Low : web `mu my rm x4 pk rr rv rd ra ht g1 mv`, 132 cas, 0 ; Godot `mu my rm x4 pk rr tw ra ht`, 81 cas, 3 (`mu`, voir limites).
  - Standard, sur `705df9f` : web `x4 ra rm tw`, 20 cas, 0 ; Godot `x4 ra rm tw pk sp`, 30 cas, 0.
  - Latéral fort, 12 tirages sur `rr`, `rv`, `rd` (web) : 1 cas sur 36 avant, 0 après. Godot, 8 tirages sur `rr rv rd ra x3 tg` : 48 cas, 0.
  - Aire de tôle identique avant et après sur les 33 modèles (Godot, à 0,01 m² près, sur `a378ac4`).
  - Captures en choc latéral regardées : web Low et Standard (`ra`, `rm`, `pk`, `mu`, `x4`), Godot Low (`ra ji rm x3 rc`) et Standard (`ra`, `rm`, `mu`) : bords droits, plus de pointes.
  - Vue cockpit de `sp`, `p9`, `rr`, sur `705df9f` : captures web Low (neuf et choc avant) et Godot Standard (neuf), vue dégagée. `cockpit_fit.gd` OK ; `cockpit_match.gd` OK sur les trois, puis sur `sp` après `27443c6` (Standard, Nawak).
  - `crush_box.gd` OK, valeurs de référence retrouvées (`ht` 33,0 et 11,0, `cy` 39,8 et 18,2) ; `wheel_damage.gd` OK ; matchs de 60 s au Stade en Fury et en Classique, 0 anomalie, 0 erreur de script.
  - Coût. Godot, préparation des 33 modèles : 60,8 s contre 63,6 s. Web, première préparation d'un modèle, 12 modèles sur ce poste : 2,62 s contre 2,28 s au total, soit 28 ms de plus par modèle, une fois par session ; triangles + 3 %. Mesuré avant l'affinage des doublures.
- **Limites.**
  - Déjà présents dans `main` sans cette modification, non traités : Godot, `mu`, choc avant, une pièce du compartiment moteur à 10,5 cm (nouveau modèle) ; web, `tw`, choc arrière, un levier de benne à 10 cm (1 tirage sur 24 avant, 1 sur 32 après). Le levier de `tw` est corrigé dans l'entrée suivante.
  - Le rétroviseur de `pk` est à 6 cm de la porte dans le modèle, avant comme après : l'écart se voit de près une fois la vitre cassée.
  - `rm` porte « RAM » sur la calandre et un emblème au hayon, contraires à la règle « aucune marque » : déjà en production, non touché.
  - Non testé : GPU réel, iPhone et Safari, High et xHigh en jeu, fluidité en images par seconde.
- **Prochaine action.** Aucune en attente sur ce sujet.

## 22 décembre 2026 — Dépanneuse (tw) · Leviers tenus par leur pupitre, bouts de longerons sans pointes (web et Godot)

Claude Code · `claude/charming-rubin-53hq4w` · base `d4ca113` + `main` (`1adcb19`) · web et Godot · suite de l'entrée précédente

- **Demande du propriétaire.** « Règle Tw. »
- **Avant.** Les leviers de la dépanneuse reposent sur un pupitre ajouté par le code, un pavé de 12 triangles déformé à ses seuls coins : après un choc arrière la tôle et les leviers se creusaient, le pupitre non, et un levier restait en l'air (jusqu'à 7,0 cm sur le web, 8,4 cm dans Godot). Les longerons (7,7 m d'un seul tenant) et la rambarde perdaient leur bout avec le panneau arrière, en pointes.
- **[docs/index.html](docs/index.html)** : `underbody`, supports ajoutés (pupitre de `tw`, console de `ct`, barres de `bs`) en mailles de 12 cm ; `supSlice`, une pièce de plus de 1,5 m dans le sens de la caisse ne cède plus son bout à une pièce rigide (elle suit toujours les ouvrants).
- **[scripts/vehicle/kit_mesh.gd](scripts/vehicle/kit_mesh.gd)** : `box` accepte un côté de maille `cell` (0 par défaut : comme avant). **[scripts/vehicle/car_extras.gd](scripts/vehicle/car_extras.gd)** : `_build_underbody`, mêmes supports en mailles de 12 cm. **[scripts/vehicle/car_damage.gd](scripts/vehicle/car_damage.gd)** : `_sup_slice`, même règle des longerons.
- **Portée.** Partage des pièces comparé sur les 33 modèles avant et après : il ne change que pour `rc`, `x4`, `tw`, `ct` et, sur le web, `rd`. Équilibre et modèles inchangés.
- **Tests réellement effectués (Low sauf mention).**
  - Écart levier-support, choc arrière. Web : 30 tirages avec les seules mailles fines, 240 leviers restés en place, maximum 7,0 cm avant, 1,4 après ; 15 tirages avec la règle des longerons, maximum 1,6 cm. Godot, 18 tirages, 144 leviers, mailles fines seules : 8,4 cm avant, 1,0 après.
  - « Rien dans le vide », code final, `rc x4 rd tw ct bs` × 11 chocs : web 66 cas, 0 ; Godot 66 cas, 0. Avant la règle des longerons, `tw ct bs tg x4 rm` × 9 chocs : 54 cas dans chaque version, 0.
  - `crush_box.gd`, `wheel_damage.gd` OK ; match de 60 s en Fury, 0 anomalie, 0 erreur de script ; `test_dfv_packages.py` et `test_web_vehicle_packages.js` OK (33 modèles).
  - Captures de l'arrière de `tw` après choc regardées : web Low avant et après, Godot Standard après.
  - Après fusion de `main` (`d2f3082`, Skatepark ; conflit dans `log.md` seul, entrées des deux côtés gardées) : « rien dans le vide » web Low au Skatepark `tw rm` 6 cas, web Standard au Stade `tw ra` 4 cas, Godot Low `tw x4 tg` 9 cas, 0 partout ; match de 60 s au Skatepark en Fury, 0 anomalie, 0 erreur de script ; `crush_box.gd` OK (`ht`).
- **Balèze (rm), après fusion de `main` (`3e48fd2`, modèle refait).** Le capot du nouveau modèle finit à 3,07 m, sa zone s'arrêtait à 2,91 m : après un choc avant, la bande de tôle restante était seule en l'air (web : 3 chocs sur 4 dans `main`, 4 sur 4 avec la coupe nette ; Godot aussi). Bord avant du capot donné pour `rm` : `HOODF` et `panDefs` dans [docs/index.html](docs/index.html), `HOOD_FRONT` et `_pan_defs` dans [car_damage.gd](scripts/vehicle/car_damage.gd). Seul `rm` change (géométrie et partage comparés sur les 33 modèles, web).
  - « Rien dans le vide », `rm`, Low : web 15 cas, Godot 12 cas ; Standard, `rm tw` × arriere, avant, coin : 6 cas dans chaque version ; web Low, `tw x4 mu` × arriere, latf, avant : 9 cas. 0 partout.
  - `crush_box.gd`, `wheel_damage.gd`, match de 60 s au Skatepark en Fury, `test_dfv_packages.py` et `test_web_vehicle_packages.js` repassés : OK, 0 anomalie. Captures regardées : `rm` neuf, web et Godot Standard (web : même aspect qu'avant) ; `rm` après choc avant, Godot Standard.
  - Le conflit de fusion était dans `log.md` seul, entrées des deux côtés gardées. Le nouveau modèle porte toujours « RAM » (calandre, portières), marque réelle : non touché ici.
- **Limites.** GPU réel, iPhone, High et xHigh non testés.
- **Prochaine action.** `mu` dans Godot : pièce du compartiment moteur à 10,5 cm après un choc avant.

## 22 décembre 2026 — La Frondeuse (s5) · Renault 5 Turbo 2 à la place de la Supercinq, intégrée aux deux jeux (Web et Godot)

Claude Code · `feat/classics-supercinq-gt-turbo` · base `d1a1e19` (main), haut précédent de la branche `b05a796` · Web et Godot · [PR 120](https://github.com/aqmtsoudage/Destruction-Fury/pull/120)

- **Demande du propriétaire.** Rendre `s5` jouable comme `g1` et `p9`, avec Blender 5.3 et la méthode de contrôle de `rv` et `rc` ; puis remplacer la Supercinq GT Turbo par la Renault 5 Turbo 2.
- **Avant.** `s5` était une Supercinq présente seulement dans `blend_cars.py`, sans paquet ni fiche de jeu.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)** : bloc `T2-BLOCK-BEGIN` / `T2-BLOCK-END`, `SPEC0['s5']`, `GAME['s5']`, `RK`, `EXH`. Le code de la Supercinq est retiré (il reste dans `b05a796`).
- **Données générées** : `docs/veh/{std,xq}/s5.dfv.gz` et leurs `index.json`, `assets/vehicles/s5.glb`, `assets/vehicles/xq/s5.glb`, bloc `s5` de `vehicles_meta.gd`, `docs/tex/rim_s5.jpg`, `docs/fiches/s5*.webp`, `assets/ui/fiches/s5*.res`.
- **[docs/index.html](docs/index.html)** : `TYPES`, `VNAME`, `CATS`, `SIL`, `ENGP`, `FLUSH`.
- **Godot** : `vehicle_types.gd` (`NAMES`, `REAL`), `shop.gd` (`STATS`, `CATS`), `sound.gd`, `silhouettes.gd`, `car_damage.gd` (`FLUSH`). **[tools/dfv_package.py](tools/dfv_package.py)** : `s5` dans la liste.
- **Documents** : `guides/s5.md` réécrit (sources, cotes estimées, mesures), 34 véhicules dans `AGENTS.md` et `README.md`, `references-vehicules.md` signale que le cas Supercinq est l'ancienne `s5`.
- **Fusion de `main` (`1adcb19`).** Conflits dans `docs/index.html` et `car_damage.gd` (`FLUSH` : listes de `main` et `s5` gardées), `car_cockpit.gd` (version de `main` reprise telle quelle, elle mesure aussi le verre déformable) et ce journal. `s5` réexporté avec le script fusionné : mêmes triangles, mêmes métadonnées, seul l'ordre des sommets du casque du pilote change ; paquets déjà testés conservés.
- **Mesures.** Standard 23 320 triangles, xHigh 99 946, `WHEELCLASH` 0 dans les deux. Recouvrement du plan 0,977 / 0,964 / 0,955 / 0,980 (profil, face, arrière, dessus), **sous la cible de 0,985** ; causes dans `guides/s5.md`.
- **Tests sur l'état fusionné** (rendu logiciel, Stade).
  - Web, Chromium : menu, carte Classics, fiche, garage et achat d'un équipement par les boutons, partie Fury et vue cockpit en Low, partie Nawak et vue cockpit en Standard ; chocs `avant`, `arriere`, `cote`, `tonneau`, `roue` en Low et xHigh. Seul `std/s5.dfv.gz` demandé en Low et Standard, 0 erreur de page.
  - Godot 4.7.2, Compatibility : import sans erreur ; menu, fiche, garage et fenêtre d'achat ; parties Nawak en Low, Fury en Standard et en xHigh avec vue cockpit, `scene_file_path` = `s5.glb` (Low, Standard) et `xq/s5.glb` ; chocs `avant`, `arriere`, `cote`, `gros` en xHigh. `cockpit_fit.gd` complet (34 modèles, High et xHigh) OK, `fury_kits.gd` `s5` en High et xHigh OK, `cockpit_match.gd` `s5` Nawak xHigh OK.
  - `test_dfv_packages.py` 34 + 34. `test_web_vehicle_packages.js` 4 cas OK.
- **Tests avant la fusion, non refaits** : web, partie Nawak en Low et Fury en xHigh (seul `xq/s5.dfv.gz` demandé) ; Godot, six chocs en Low.
- **Conduite, témoins `g1` et `p9`.** Vitesse après 2,7 s pied au plancher : web Fury Low, `s5` 75 km/h, `g1` 62, `p9` 58 (témoins mesurés avant la fusion) ; Godot Nawak Low, `s5` 77, `g1` 61, `p9` 58. `g1` et `p9` rejoués sans erreur (Godot après la fusion ; web, `g1` après, `p9` avant pour la conduite et après pour le choc de côté).
- **Limites.** iPhone, Mac, Godot Mobile et fluidité non mesurés ; qualité High non jouée en partie ; son non écouté ; multijoueur non testé. Godot affiche la jante commune, la jante d'origine n'est visible que sur le web.
- **Suite.** Voir l'entrée suivante.

## 22 décembre 2026 — La Frondeuse (s5) · Faux logos, puis fusion (Web et Godot)

Claude Code · `feat/classics-supercinq-gt-turbo` · base `40a8e1e` (fusion de main `cb38d05`) · Web et Godot · suite de l'entrée précédente, [PR 120](https://github.com/aqmtsoudage/Destruction-Fury/pull/120)

- **Demande du propriétaire.** Mettre de faux logos, puis PR et fusion.
- **Avant.** Turbo 2 sans aucun logo ; sur le web, l'autocollant entre porte et roue arrière couvrait les ouïes.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**, `t2_logos` (nouvelle, appelée par `t2_x`) : emblème inventé au lance-pierre dans une bague sur la calandre, rattaché à la pièce `grille` ; lettrages « FRONDEUSE » et « TURBO » sur le hayon, « TURBO » sur les ailes arrière, posés sur la courbure de la tôle avec `fake_text`. Aucune marque réelle.
- **[docs/index.html](docs/index.html)** : `NOSPF.s5=2`, plus d'autocollant entre la porte et la roue arrière. Sans objet sous Godot.
- **Régénérés** : paquets `s5` std et xHigh, deux .glb, bloc `s5` de `vehicles_meta.gd`, fiches du menu. Triangles 23 320 → 24 810 en Standard, 99 946 → 102 276 en xHigh ; groupes 47 → 51 ; `WHEELCLASH` 0 dans les deux.
- **Fusion de `main` (`cb38d05` : Skatepark, Balèze, Dépanneuse).** Conflits dans `FLUSH` (`rm` et `s5` gardés, web et Godot) et ce journal.
- **Tests sur l'état final** (rendu logiciel, Stade).
  - Web : menu, fiche, garage, achat et partie Nawak en Low, 0 erreur de page ; chocs `avant`, `arriere`, `cote`, `petit` en Low et xHigh : ouïes dégagées, aucune lettre en l'air.
  - Godot 4.7.2 : import sans erreur ; chocs `avant`, `arriere`, `petit` en Low et xHigh, l'emblème part avec la calandre ; partie Nawak en Low ; `cockpit_fit.gd` sur `s5`, `g1`, `p9` et `fury_kits.gd` sur `s5` en High et xHigh OK.
  - `test_dfv_packages.py` 34 + 34. `test_web_vehicle_packages.js` 4 cas OK.
- **Limites.** Celles de l'entrée précédente. En Low, le lettrage du hayon n'est plus lisible à distance de jeu.
- **Prochaine action.** Fusion de la PR 120 dans `main`, demandée par le propriétaire.

## 22 décembre 2026 — La Bavaroise (e3) : modèle refait sous Blender 5.3 et raccordement Web et Godot

Claude Code · `feat/classics-bmw-m3-e30` · départ `5e439b0`, `main` fusionnée jusqu'à `1adcb19` · PR 122 · demande du propriétaire : rendre e3 jouable sur les deux clients, avec Blender 5.3 et la méthode de contrôle de `rv` et `rc`

- **Avant.** Quatre paquets isolés hors dépôt, aucun raccordement, aucun essai en partie. Géométrie à sections (28 148 et 142 332 triangles) à 15 mm de médiane des points photo.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py), e3.** Modèle refait en surface continue : `E3Skin` (caisse, plis des ailes et du capot), `E3Bump` (boucliers), `E3_C` (contours relevés), `e3_x` (vitrages, calandre, optiques, joncs, aileron, rétroviseurs, échappement double), `hullfix_e3`, branche e3 de `SPEC0`. Remplace `e3_faces`, `e3_bumper`, `e3_bay_edge`, `e3_bay_seals`. Badges remplacés par un anneau vide.
- **Même fichier, fonctions communes.** `ht_fold` : coupe des triangles le long des plis déclarés, puis nettoyage. `ht_body` l'appelle, et passe `use_self` au booléen, seulement si le véhicule a `folds`. `wheel` : style `e3`. Les anciennes retouches de `Hull` propres à e3 sont retirées, ces fonctions redeviennent celles de `main`.
- **Paquets e3** régénérés sous Blender 5.3.1 : `docs/veh/{std,xq}/e3.dfv.gz`, `assets/vehicles/e3.glb`, `assets/vehicles/xq/e3.glb`, bloc e3 de `vehicles_meta.gd`, les deux `index.json`, `DEFAULT_IDS` de [tools/dfv_package.py](tools/dfv_package.py). Standard 52 441 triangles, xHigh 155 981, 54 groupes, WHEELCLASH 0. Les valeurs de la demande (28 148, 142 332, 50 groupes) sont celles de l'ancien modèle.
- **Web, [docs/index.html](docs/index.html).** `TYPES.e3`, `VNAME`, `CATS`, `SIL`, `ENGP`, `ENGL`, `FLUSH`.
- **Godot.** `REAL` et `NAMES` de [vehicle_types.gd](scripts/data/vehicle_types.gd), statistiques et `CATS` de [shop.gd](scripts/data/shop.gd), [silhouettes.gd](scripts/ui/silhouettes.gd), `ENGP` de [sound.gd](scripts/core/sound.gd), `FLUSH` de [car_damage.gd](scripts/vehicle/car_damage.gd). La jante passe par `rim_own`, déjà présent dans `main`.
- **Données de conduite.** Masse, rapports, pont, rupteur et Cx réels. Couple 470, soit 240 N·m × 1,96, entre `p9` et `g1`. Adhérence 1,08 comme `ht`. Aucun autre véhicule modifié.
- **Jante et fiche.** Nouveau [tools/blender/jante.py](tools/blender/jante.py), qui rend la jante modelée en `rim_e3.jpg` (Web et Godot). Fiche et vignette : `docs/fiches/e3{,_v}.webp`, `assets/ui/fiches/e3{,_v}.res`.
- **Contrôle de forme.** 55 points triangulés sur quatre photos : médiane 15 → 3 mm, 90 % des points sous 35 → 10 mm, mêmes valeurs en xHigh. Silhouettes recalées sur le plan public : profils 95,0 → 95,4 %, face 95,9 → 96,6 %, dos 92,8 → 95,4 %. Superposition sur deux photos et zébré relus. Détails dans [guides/e3.md](guides/e3.md).
- **Web, Chromium, OpenGL logiciel, Stade.** Parcours réel du menu jusqu'au départ en Low, Standard (Nawak) et xHigh (Fury) : DFV demandé conforme à la qualité, 54 groupes, longueur 5,9961 m, cockpit affiché, jante chargée hors Fury, 0 erreur de page. Fiche, garage et montage d'un aileron ; achat débité (300 points) avec `ADMIN` à faux dans une copie servie pour l'essai, le dépôt ayant `ADMIN=true`. Kits Classique et Fury vus de l'extérieur. 11 chocs (six de référence, pièces, rétroviseur, roue, arrachement, phare) en Low et xHigh.
- **Godot 4.7.2, OpenGL logiciel.** Import et essais sans `SCRIPT ERROR`. Menu, fiche, garage, boutique affichée, départ réel à huit voitures. `e3.glb` chargé en Low, Standard et `xq/e3.glb` en xHigh. `cockpit_fit` (e3, g1, p9, wg), `cockpit_match` (Standard Nawak, xHigh Fury), `fury_kits` 2 et 3, `fury_match` OK. Mêmes 11 chocs en Low et xHigh.
- **Conduite, même exercice.** 0 à 60 km/h en 1,97 s (Web) et 2,00 s (Godot), virage à fond 145 et 147 °/s. L'arrière glisse, comme `rc` et `sp`.
- **Non-régression.** Export de `ht` et `pk` avec cet outil et avec celui de `main` : mêmes triangles un à un (l'ordre des sommets varie d'un export à l'autre, avec le même code aussi). Paquets, GLB, textures et fiches des autres véhicules identiques à `main`. `g1`, `p9`, `wg` vus et conduits sur le Web ou Godot. `tools/test_dfv_packages.py` 34 + 34, `tools/test_web_vehicle_packages.js` 4 cas OK.
- **Fusion de `main`.** Conflits sur `FLUSH` (Web et Godot) et la jante Godot : version de `main` gardée, `e3` ajouté.
- **Seconde fusion de `main` (`d2f3082`, Skatepark).** Conflit sur ce journal seulement, entrées des deux côtés gardées. Repassés sur le résultat : départ et conduite Web en Low Nawak et xHigh Classique, 0 erreur de page ; import Godot, conduite en Standard Classique et xHigh Fury, `cockpit_match` au Skatepark ; paquets 34 + 34 et 4 cas Web OK. Chocs non rejoués à cette étape, le code des dégâts n'y change pas.
- **Troisième fusion de `main` (`3e48fd2`, Balèze).** Conflits : `FLUSH` (Web et Godot, `rm` et `e3` gardés), le booléen de `ht_body` (option `libre` de `main` gardée avec `use_self`), ce journal. Réexport : e3 identique dans les deux qualités, `rm` Standard identique triangle par triangle au paquet de `main`. Départ et conduite en Standard sur les deux clients, import Godot, paquets 34 + 34 et 4 cas Web OK.
- **Quatrième fusion de `main` (`cb38d05`, bords nets des ouvrants).** Conflits : `FLUSH` (Web et Godot, `e3` ajouté à côté de `HOODF` et `HOOD_FRONT`) et ce journal. Le code des dégâts ayant changé, les chocs ont été rejoués.
  - **Défaut trouvé et corrigé.** En Low, capot parti, la bande de tôle au bord avant du capot restait seule en l'air (800 cm², chocs avant, coin, gros et arrachement, Web). Même cause que sur `rm`. `HOODF` dans [docs/index.html](docs/index.html) et `HOOD_FRONT` dans [car_damage.gd](scripts/vehicle/car_damage.gd) : `e3` à 2,92 m. Seul `e3` change.
  - **Lames de calandre.** Isolées les unes des autres, celles du haut suivaient le capot et pendaient dessous (une avant ce réglage, quatre de chaque côté après). `e3_patte`, nouvelle dans [blend_cars.py](tools/blender/blend_cars.py), relie chaque lame au fond de calandre par un triangle caché : la calandre reste d'un seul tenant. Quatre paquets régénérés : Standard 52 459 triangles, xHigh 155 999, 54 groupes, WHEELCLASH 0 (52 441 et 155 981 avant). Bloc e3 de `vehicles_meta.gd` inchangé. Points photo et silhouettes non remesurés, la surface extérieure est la même.
  - **Contrôle « rien dans le vide », Web** (composantes visibles à plus de 3 cm du reste), modèle final : 10 chocs en Low, avant et coin en xHigh, 0 morceau. Tonneau en Low et les chocs avant, coin, gros et arrachement en Standard faits avant l'ajout des pattes : seule l'antenne de toit reste écartée après le tonneau, comme sur `ht`, comportement commun non touché. Non mesuré dans Godot.
  - **Chocs avec captures.** Web : 11 en Low et 11 en xHigh avant ces deux corrections, 0 erreur de page. Godot, modèle final : 11 en Low, 0 `SCRIPT ERROR` ; xHigh, voir la cinquième fusion.
  - Paquets 34 + 34, 4 cas Web, import Godot et conduite Web en Standard OK.
- **Cinquième fusion de `main` (`d941d7a`, La Frondeuse `s5`).** Les deux voitures s'ajoutent aux mêmes listes et tables : les deux sont gardées, `s5` avant `e3`, 35 véhicules. Vérifié sur le résultat : réexport de `e3` et `s5` en Standard identique triangle par triangle à leurs paquets, paquets 35 + 35, 4 cas Web, import Godot sans erreur, conduite de `e3` et `s5` sur les deux clients.
  - Chocs Godot de `e3` avec le modèle final, juste avant cette fusion qui ne change aucun code de dégâts : 11 en Low et 11 en xHigh, 0 `SCRIPT ERROR`, captures regardées.
- **Limites.** Plan public peu précis et sans vue de dessus, recouvrement au millimètre non certifié ; écart maximal aux photos 26 mm, à l'aile arrière. Achat non rejoué dans Godot. FPS, mémoire, iPhone réel, rendu Godot Mobile, multijoueur et rendu dans les arènes autres que le Stade non vérifiés.
- **Prochaine action.** Fusion de la PR 122 dans `main`, demandée par le propriétaire.

## 22 décembre 2026 — Rapace (x3) · Caisse, faces avant et arrière refaites sur plan coté, faux logos, contrôle en jeu des tôles et vitres

Claude Code · `claude/lucid-euler-u0ki21` · base [d941d7a](https://github.com/aqmtsoudage/Destruction-Fury/commit/d941d7a) · suite des commits `fd86c35`, `6daec55` et `d3f4269` (`x3`), même méthode que l'entrée « Éclaireur (tg) » · Web et Godot

- **Demande du propriétaire.** Reprendre la face arrière (les deux feux difformes) et la face avant (formes, emplacements, bosses), contrôler les profils et l'IoU, ajouter de faux logos, puis vérifier en jeu que tôles et vitres n'ont pas le défaut du Cayenne.
- **Avant.** Caisse lofée par stations et pièces posées dessus : bosses au capot, au bouclier et au hayon, feux arrière plissés au coin, aucun emblème. En jeu, panneaux redécoupés 12 mm au-dessus de la caisse : tôle qui dépasse sur les vitres et les phares.
- **Sources.** Plan https://www.dimensions.com/element/bmw-x5-g05 (tracé du G05, ligne M) ; cotes du X5 M : L 4 938, l 2 015, H 1 748, empattement 2 972 mm (fiche technique BMW, 03/2021 ; auto-data.net) ; photos Wikimedia Commons du F95 pour les détails. Ni plan ni photo dans le dépôt.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)** :
  - `EV_X3`, `X3Skin` (dérivée d'`EvSkin`), `x3_nerf`, `x3_flanc`, `x3_face`, `x3_dos`, `x3_capot`, `x3_toit` : la caisse est une seule surface lisse tirée de courbes réglées sur les quatre vues du plan ; nervures du capot, plis de flanc, galbes d'aile et creux du hayon sont du relief continu.
  - `X3_C`, `X3_ARC`, `X3_AR`, `X3_BEC`, `hullfix_x3` : phares, feux, calandre, entrée basse, fentes de coin, ouïes, sorties d'échappement, poignées, vitres et bas noirs découpés dans la tôle le long de leur contour. Ils remplacent `cowl_x3`, `hood_x3` et l'ancien `x3_x`.
  - `x3_x`, `x3_barreaux`, `x3_becquet` réécrits : optiques à deux chevrons, double calandre, nid d'abeille, feux arrière d'un seul tenant sur l'aile et le hayon, becquet et 3e stop, diffuseur, quatre sorties, rétroviseurs, essuie-glaces, plaques.
  - `x3_embleme` : faux logo inventé (un rapace dans un cercle) sur le nez et le hayon ; lettrages « RAPACE » et « V8 ». Aucune marque réelle.
  - `ht_bas` (nouvelle, commune) et une ligne dans `ht_body` : bandes noires du bas de caisse coupées par plans (`kit.bas`). Une zone dont le contour passait sous la caisse déchirait le dessous et supprimait les parois de passage de roue. Sans effet sur un véhicule qui ne définit pas `kit.bas`.
- **[docs/index.html](docs/index.html)** et **[car_damage.gd](scripts/vehicle/car_damage.gd)** : `x3` ajouté à `FLUSH` (panneaux au ras de la caisse). Cotes, masse, moteur, transmission, points de vie et facteur 1,38 inchangés.
- **Paquets `x3`** std et xHigh, deux .glb et bloc `x3` de `vehicles_meta.gd` régénérés. Triangles de la scène Blender Standard 75 183 → 75 019, xHigh 283 616 → 153 418 ; 54 groupes. Paquet std 675 → 586 Ko, xq 1 983 → 1 216 Ko ; .glb std 3,3 → 2,4 Mo, xq 9,9 → 4,6 Mo. `WHEELCLASH` 0 dans les deux qualités.
- **IoU des silhouettes** (ORTHO 400 px/m) :

  | | profil | face | arrière | dessus |
  |---|---|---|---|---|
  | avant | .9902 | .9924 | .9909 | .9905 |
  | après | .9952 | .9903 | .9917 | .9957 |

- **Lignes intérieures** (part du tracé du plan à moins de 5 mm). Avant : calandre 92 %, phares de face 91, entrée basse 91, fentes de coin 94, emblème 99. Arrière : feux 84, lunette 96, diffuseur 88, sorties 98, emblème 100. Profil : bas de caisse, montants et entourage de vitres 100, vitres et arches 92, phares 74, ouïe 72, feux 62.
- **Contrôle en jeu, web** (Chromium, OpenGL logiciel, Stade) : neuf vues en Standard (avant, arrière, deux flancs, vitres, phare, feu, face, dessus) et cinq en xHigh sur l'ancienne base `d2f3082`, puis avant, arrière et flanc gauche dans les deux qualités sur `d941d7a` : bas des vitres nets, phares et feux entiers, joints continus, logos lisibles de près, 0 erreur de page. Chocs avant, latéral et arrière en Standard : panneaux pliés et détachés, vitres brisées, pas de tôle devant les vitres. L'autocollant de publicité reste sur la portière, il ne touche pas l'ouïe.
- **Contrôle en jeu, Godot** (4.7, Compatibility, OpenGL logiciel, copie de travail aux textures de décor réduites à 512 px) : avant, arrière, deux flancs, phare et feu en Standard, avant, arrière, flanc et feu en xHigh sur `d2f3082` ; avant, arrière et flancs revus dans les deux qualités sur `d941d7a` (découpe des ouvrants par `panel_cut.gd`), plus chocs avant, latéral et arrière en Standard. Sans défaut ni `SCRIPT ERROR`.
- **Autres tests.** `tools/test_dfv_packages.py` 34 + 34 validés, `tools/test_web_vehicle_packages.js` 4 cas OK. Export refait avec le générateur de `main` : géométrie identique (écart 0,00 mm dans les deux qualités). Aucun autre véhicule modifié.
- **Fiches du menu** refaites : `docs/fiches/x3{,_v}.webp` par `tools/blender/fiches.py`, `assets/ui/fiches/x3{,_v}.res` par `tools/gen_fiches.gd` ; planche regardée, menu non ouvert.
- **Guides.** [references-vehicules.md](tools/blender/prompts/references-vehicules.md) et [recouvrement-plan.md](tools/blender/prompts/recouvrement-plan.md) : lignes du X5 M mises à jour (nouvelles fonctions, limite de l'IoU, usage de `kit.bas`).
- **Limites.**
  - Le plan se contredit entre ses vues : bas de feu arrière 2 cm plus bas de dos que de profil, joint de bouclier arrière 2 cm, bas de phare 8 mm, coins bas du pare-brise (73 % à moins de 5 mm de face, 84 % de dessus), antenne 17 mm. Tracés moyens retenus.
  - Vitrage 1 cm plus étroit que sur la vue de face, la vue arrière donnant une autre largeur ; la face perd .002 par rapport à l'ancien modèle.
  - Plis du hayon rendus en relief, sans trait ; joint du haut du hayon non tracé dans l'encadrement noir de la lunette.
  - Dans Godot, `x3` garde la jante commune : déjà le cas avant.
  - Chocs en xHigh, web et Godot, non regardés.
  - FPS, mémoire, appareil réel, rendu Godot Mobile et qualité Low non vérifiés.
- **Fusion de `main` (43f17ae : La Bavaroise) dans la branche.** Conflits dans `log.md` et les listes `FLUSH` web et Godot, les deux côtés gardés. Paquets 35 + 35 validés, 4 cas de chargement web OK, export `x3` de géométrie identique dans les deux qualités ; `x3` revu en Standard, web (flanc, arrière) et Godot (flanc, arrière), sans défaut ni erreur.

## 22 décembre 2026 — Paquebot (sd) · Caisse en surface continue, faces avant et arrière refaites sur plan coté, faux logos, contrôle en jeu des tôles et vitres

Claude Code · `claude/upbeat-mayer-cjt1vo` · base [fa50c27](https://github.com/aqmtsoudage/Destruction-Fury/commit/fa50c27) · suite du commit `e459b02` (`sd`), même mécanisme que les entrées « Titan (mk) », « Murmure (mu) et Sillage (my) » et « Éclaireur (tg) » · Web et Godot

- **Demande du propriétaire.** Reprendre la face arrière (les deux feux difformes) et la face avant (formes, emplacements, bosses), contrôler les profils et l'IoU, ajouter de faux logos, puis vérifier en jeu que tôles et vitres n'ont pas le défaut du Cayenne.
- **Avant.** Caisse en bandes et pièces posées dessus : feux arrière plissés, bosses au capot, aux ailes et au bouclier, aucun emblème. En jeu, capot, portes et ailes redécoupés 12 mm au-dessus de la caisse (`sd` absent de `FLUSH`) : même cause que les dents au bas des vitres et les phares mangés du Cayenne.
- **Sources.** Plan coté quatre vues Dimensions.com (Dodge Challenger SRT Hellcat), cotes et photos citées dans `e459b02`. Aucune photo arrière exploitable de plus : l'arrière suit le plan. Ni plan ni photo dans le dépôt.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)** :
  - `EV_SD`, `SD_SM`, `SdSkin` : la caisse est une seule surface lisse tirée de courbes réglées sur les lignes du plan (écart moyen 1,5 mm sur les familles de lignes de caisse). `sd_capot`, `sd_flanc`, `sd_dos` : bossages du capot, ligne de caractère, bords d'aile et cadre des feux en relief continu. Remplacent `hood_sd` et les bandes de l'ancien modèle.
  - `SD_C`, `SD_AR`, `SD_BAV`, `hullfix_sd` : calandre, prise d'air basse, écopes, bandeau de feux, logement de plaque, diffuseur, poignées, vitres et bas noirs découpés dans la tôle le long de leur contour du plan.
  - `sd_x`, `sd_fond`, `sd_puits`, `sd_barres`, `sd_tour`, `sd_phare` réécrits : quatre phares ronds à anneau, tous identiques (choix du propriétaire : la vraie voiture a un phare intérieur creux en prise d'air), trame de calandre en retrait, montants de prise d'air, lame, feux arrière en anneau dans un verre fumé, plaque logée, bavolet, diffuseur, sorties rectangulaires, joints, rétroviseurs, essuie-glaces, toit ouvrant, trappe à carburant.
  - `SD_CHAT`, `sd_chat`, `sd_pose` : faux logos inventés, tête de chat à cornes (calandre et deux ailes), lettrages « HELLCHAT » et « DODGY ». Aucun logo réel.
  - `ht_body` : option `etanche` (seul `SdSkin` l'active), qui referme après chaque zone les fentes laissées aux croisements de contours ; sans elle, la découpe Standard échouait. Chemin des autres véhicules inchangé.
  - Fiche `sd` de `SPEC` : clés de construction seulement (`hullfix`, `skinned`, `ycn`, `wva`, `tcr`).
- **[docs/index.html](docs/index.html)** (`FLUSH`, `OWNTAIL`), **[car_damage.gd](scripts/vehicle/car_damage.gd)** (`FLUSH`), **[car_extras.gd](scripts/vehicle/car_extras.gd)** (`OWN_TAIL`) : `sd` ajouté (panneaux au ras de la caisse, longerons communs arrêtés à l'essieu arrière). Cotes, masse, moteur, transmission, points de vie et facteur 1,38 inchangés.
- **Paquets `sd`** std et xHigh, deux .glb et bloc `sd` de `vehicles_meta.gd` régénérés. Triangles Standard 26 611 → 49 947 (voisins `mu`, `my`, `tg` : 40 à 52 000), xHigh 249 083 → 107 920 ; groupes 38 → 57. Paquet std 198 → 463 Ko, xq 1 529 → 942 Ko ; .glb std 1,1 → 2,0 Mo, xq 8,1 → 3,7 Mo. `WHEELCLASH` 0 dans les deux qualités.
- **IoU des silhouettes** (ORTHO 400 px/m, même masque avant et après) :

  | | profil | face | arrière | dessus |
  |---|---|---|---|---|
  | avant | .9806 | .9628 | .9571 | .9835 |
  | après | .9899 | .9922 | .9892 | .9969 |

- **Lignes intérieures** (IDMAP 800 px/m, xHigh), écart moyen au plan : ouverture de calandre 0,3 mm, phares 0,2, prise d'air 0,1, feux arrière 0,3 (bord intérieur 1,1), plaque arrière 0,0, bavolet 0,0, diffuseur 0,1, sorties d'échappement 0,1, portes 0,2 à 1,0, vitres latérales 0,7 à 1,0, lunette de profil 0,6. Au-dessus de 3 mm : contour des écopes vu de face 3,8, vu de dessus 4,2, pare-brise de face 3,6 à 4,5, lunette vue de dos 4,7 à 4,9.
- **Contrôle en jeu, web** (Chromium, OpenGL logiciel, Stade, Standard et xHigh) : face, dos, trois-quarts, deux flancs, vitres des deux côtés, phare, feu, capot, dessus : bas des vitres nets, phares et feux entiers, joints continus, logos visibles, 0 erreur de page. Chocs avant, latéral et arrière en Standard : panneaux pliés et détachés, vitres brisées normalement ; intérieur de coffre et éclats noirs après trois gros chocs arrière, déjà présents avec l'ancien modèle. Low : trois quarts, arrière et vitre, 0 erreur. Chocs vus avant les dernières retouches des feux et des phares ; face, phare, feu et dos revus sur les paquets définitifs.
- **Contrôle en jeu, Godot** (4.7 stable, site officiel, empreinte SHA-512 non vérifiée faute d'accès à la liste ; Compatibility, OpenGL logiciel, copie de travail hors dépôt aux textures de décor réduites à 256 px) : face, dos, trois-quarts, vitres des deux côtés, phare et feu en Standard et xHigh, capot en Standard, sans défaut ni `SCRIPT ERROR`. Chocs avant et latéral en Standard : panneaux pliés, vitres brisées normalement. Face, dos, phare et feu revus en Standard sur les .glb définitifs.
- **Autres tests.** `tools/test_dfv_packages.py` 33 + 33 validés, `tools/test_web_vehicle_packages.js` 4 cas OK, `node --check` du script de la page OK. Export Standard de `mu` avec le nouveau `ht_body` : mêmes triangles que le paquet publié, ordre des sommets différent. Aucun autre véhicule modifié (seuls les fichiers `sd` changent).
- **Fiches du menu** refaites : `docs/fiches/sd{,_v}.webp` par `tools/blender/fiches.py`, `assets/ui/fiches/sd{,_v}.res` par `tools/gen_fiches.gd` ; planche regardée, menu non ouvert.
- **Limites.**
  - Le plan ne place pas le capot à la même hauteur de face et de profil (2,5 cm) : le profil est suivi, les lignes de capot vues de face s'écartent d'autant.
  - Bord intérieur des rétroviseurs environ 1,5 cm trop court. Dessin des branches de jante non repris (écart de 12 à 18 mm au plan) ; Godot garde sa jante commune.
  - Le Standard compte plus de triangles qu'avant. FPS, mémoire, appareil réel et rendu Godot Mobile non vérifiés.
- **Prochaine action.** Aucune prévue.
- **Fusion de `main`** (2420fa2, 35 véhicules) dans la branche : conflits sur `FLUSH`, `OWN_TAIL`/`OWNTAIL`, `ht_body` (découpe zone par zone puis `ht_bas`) et ce journal, les deux côtés gardés. Contrôles après fusion : `sd` (std et xq) et `rm` (std) réexportés avec l'outil fusionné, mêmes triangles qu'avant ; WHEELCLASH 0 ; `test_dfv_packages.py` 35 + 35 validés ; `test_web_vehicle_packages.js` 4 cas OK ; page web rejouée en Standard et xHigh, choc avant compris, 0 erreur ; Godot 4.7 (Compatibility) en Standard, face, vitre, feu et choc avant, sans `SCRIPT ERROR`.

## 22 décembre 2026 — Chamois (ji) · Caisse, faces avant et arrière refaites sur plan coté, faux logos, contrôle en jeu des tôles et vitres

Claude Code · `claude/bold-heisenberg-zujdr0` · base [08b910e](https://github.com/aqmtsoudage/Destruction-Fury/commit/08b910e) · suite de `cdbd4ff` (ajout du véhicule, PR 89) · Web et Godot

- **Demande du propriétaire.** Reprendre la face arrière (deux feux difformes) et la face avant (formes, emplacements, bosses), contrôler les profils (IoU et formes), ajouter les faux logos, puis vérifier en jeu que tôles et vitres n'ont pas le défaut du Cayenne.
- **Avant.** Caisse en bandes assemblées pièce par pièce : bosses au capot, aux ailes et aux boucliers, feux arrière déformés. Panneaux du jeu posés 12 mm au-dessus de la caisse, tube d'échappement générique en plus du tube modélisé.
- **Sources.** Plan coté et photos cités dans `cdbd4ff`. Ni plan ni photo dans le dépôt.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**
  - Bloc `ji` réécrit (`JiSkin`, `JiGrl`, `JiBump`, `JI_C`, `hullfix_ji`, `ji_x`) : la caisse, le panneau de calandre et les deux pare-chocs sont chacun une surface unique réglée sur le plan ; vitres, phares, feux, fentes et poignées sont découpés dans cette surface.
  - Faux logos inventés : tête de chamois sur la calandre, lettrages « ZOUZOUKI » et « CHAMOIS » sur le hayon.
  - Fond des cuvettes de poignée (portes, hayon) rattaché à la tôle : la poignée arrachée laissait un trou au travers de la portière.
  - `ht_body` (partagé) : sommets d'arête protégés (`K.keep`) et ressoudés (`K.weld`) si la surface le demande ; découpe refaite avec un léger décalage si elle déborde ou si les parois d'arche gauche et droite diffèrent de plus de 3 % ; sens des faces d'une surface à `keep` lu sur sa normale exacte. Avec l'ancien calcul par volume, tout le pare-chocs arrière sortait à l'envers, donc invisible en jeu et normal dans Blender. La reprise de découpe peut aussi se déclencher sur un autre véhicule à sa prochaine reconstruction ; aucun autre n'a été reconstruit.
- **[docs/index.html](docs/index.html)**, **[car_damage.gd](scripts/vehicle/car_damage.gd)**, **[car_extras.gd](scripts/vehicle/car_extras.gd)**
  - `ji` ajouté à `FLUSH` (panneaux au ras de la caisse) et `OWNTAIL` / `OWN_TAIL` (pas d'échappement générique).
  - `UBUP` / `UB_UP` (nouveau) : châssis commun affiché 0,2 m plus haut, il dépassait sous le pare-chocs avant.
  - `LEDGE` (nouveau, `ji` seulement ; découpe des portes et des ailes) : le replat de ceinture et les parois de la cuvette partent avec le panneau. Avant, portière arrachée, un filet de tôle restait en l'air et la poignée flottait.
  - Affichage seulement : masse, moteur, adhérence, points de vie, seuils et facteur 1,38 inchangés.
- **Fichiers régénérés.** Paquets et .glb `ji` std et xHigh, bloc `ji` de `vehicles_meta.gd`, fiches du menu (`docs/fiches/ji{,_v}.webp`, `assets/ui/fiches/ji{,_v}.res`). Triangles Standard 63 849 → 67 560, xHigh 191 135 → 178 953 ; groupes 51 → 57 ; paquets 547 → 611 Ko et 1 376 → 1 559 Ko ; .glb 2,96 → 2,90 Mo et 7,21 → 6,42 Mo.
- **IoU des silhouettes**, avant → après (Standard ; xHigh identique à .0002 près) : profil .9891 → .9901, face .9854 → .9884, arrière .9864 → .9889, dessus .9918 → .9927. Seuil .985 tenu sur les quatre vues.
- **Lignes intérieures** (Standard, écart médian au plan) : phares, panneau, fentes, grille basse, clignotants, feux arrière et leur partie claire 0 à 1,2 mm, 100 % sous 10 mm.
- **Tests.**
  - Sens des faces, 300 000 rayons par qualité : moins de 0,5 % de faces vues de dos sur chaque pièce exportée. Le pneu du modèle est à l'envers mais n'est pas exporté, le jeu dessine le sien.
  - Vitres, 1 500 rayons par vitre dans les paquets définitifs, std et xHigh : tôle devant le verre seulement à moins de 2,1 mm du bord.
  - Moteur web (Chromium, rendu logiciel). Paquets définitifs : neuf et choc latéral en Standard et xHigh, choc arrière en Standard. Juste avant le rattachement des fonds de cuvette : neuf et choc latéral en Low, coin en Standard, avant en xHigh. Tôles, vitres, phares et feux propres, pas de tube en trop.
  - Godot 4.7 stable officiel (SHA-512 vérifiée), copie hors dépôt avec trois vues ajoutées à `damage_test.gd`, Compatibility, OpenGL logiciel, paquets définitifs : `--import`, neuf, choc latéral et ouvrants arrachés en Standard et xHigh, sans `SCRIPT ERROR`, `VIDE` 0 morceau. Même constat.
  - `CHECKW=1` : `WHEELCLASH` 0 en std et xHigh. `test_dfv_packages.py` : 33 + 33 validés. `test_web_vehicle_packages.js` : 4 cas OK. `node --check` du script principal : OK.
  - Zébrures en Standard : bandes régulières sur le capot, les flancs et le hayon ; petite ondulation à l'angle arrière, juste au-dessus du pare-chocs.
- **Limites.**
  - Bas du pare-chocs avant à 12,5 mm du plan de face, une autre ligne avant à 8,8 mm : les vues de face et de profil du plan se contredisent, le profil a été suivi. Cadre de plaque arrière à 5 mm. Bord extérieur du bloc arrière : médiane 1,2 mm, mais 66 à 73 % seulement sous 10 mm.
  - Après un fort choc, des franges fines restent au bord des ailes arrachées, surtout en xHigh : la découpe commune du jeu les produit aussi sur `pk`.
  - FPS, mémoire, iPhone et rendu Godot Mobile non mesurés ; Low non vu dans Godot ; menu non ouvert (planches de la fiche regardées).
- **Fusion de `main` (`2420fa2` : bords nets des ouvrants, Rapace, La Bavaroise, La Frondeuse, Skatepark, doigt caméra) dans la branche.**
  - Conflits : `FLUSH`, `OWNTAIL` / `OWN_TAIL` (union), découpe des ouvrants (version de `main` gardée), `ht_body` et blocs de véhicules de `blend_cars.py` (les deux côtés gardés), ce journal.
  - `LEDGE`, décrit plus haut, est retiré : la nouvelle découpe par zones (`cutPan`, `PanelCut`) emporte déjà le replat de ceinture et la poignée. Elle supprime aussi les franges des ailes citées dans les limites.
  - Reconstruction Standard de `x3` et `rm` avec le générateur de `main` puis avec le fusionné : mêmes triangles. `ji` std et xHigh reconstruit : mêmes triangles que les fichiers déjà contrôlés, qui sont gardés ; `WHEELCLASH` 0.
  - Revu sur le code fusionné : web, neuf, chocs latéral et avant en Standard, chocs latéral et coin en xHigh ; Godot, `--import`, ouvrants arrachés (`VIDE` 0 morceau) et choc latéral en Standard et xHigh, neuf de face en Standard. Ni filet de tôle, ni poignée en l'air, ni frange, aucun `SCRIPT ERROR`. `test_dfv_packages.py` et `test_web_vehicle_packages.js` : OK.
- **Seconde fusion de `main` (`fe20dd5` : Paquebot).** Conflits sur `FLUSH`, `OWNTAIL` / `OWN_TAIL` (union) et ce journal. `sd` et `ji` Standard reconstruits : mêmes triangles que `main` et que le paquet. Standard, `ji` et `sd` : web, neuf et choc latéral ; Godot, `--import`, neuf, choc latéral et ouvrants arrachés (`VIDE` 0 morceau), sans `SCRIPT ERROR`. Paquets 35 + 35 validés, 4 cas de chargement web OK.
- **Prochaine action.** Relecture en jeu par le propriétaire. Pull request et fusion dans `main` demandées par lui.

## 22 décembre 2026 — La Turinoise (d1) · Carrosserie et habitacle refaits sous Blender 5.3

Claude Code · `feat/classics-lancia-delta-evo1` · base `f10adca` (main fusionnée jusqu'à `cb38d05`) · modèle seul, raccordement dans l'entrée suivante · [PR 125](https://github.com/aqmtsoudage/Destruction-Fury/pull/125) · suite des entrées « La Turinoise d1 »

- **Demande du propriétaire.** « Utilise Blender 5.3 et corrige les défauts de forme extérieur et intérieur. »
- **Avant.** Caisse issue de la fonction commune `Hull` : ailes molles sans arête, essieux reculés de 7 cm, toit cassé au-dessus du pare-brise, jours entre boucliers et ailes, pas de trappe à carburant, habitacle générique en boîtes. Aucun plan exploité.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py), d1.**
  - `D1T` (nouvelle) : cotes relevées sur le plan quatre vues de l'Evoluzione et contrôlées sur 68 photos d'une Evo I blanche de 1992. `d1_arch`, `d1_wall`, `d1_green`, `d1_tuck`, `d1_hatch`, `d1_rail`, `d1_section`, `d1_stations`, `d1_body` (nouvelles) : caisse propre au véhicule, ailes élargies à arête, pli de porte, bord oblique de l'élargisseur arrière, montants, hayon, vitrages creusés dans la peau. Remplacent `d1_pillars`, `d1_inner_ends`, `hood_d1`.
  - `D1Wrap`, `d1_cells`, `d1_bumper`, `d1_rib` (nouvelles) : boucliers d'un seul tenant jusqu'aux passages de roue, ouvertures vraies.
  - `d1_front`, `d1_rear`, `d1_profile`, `d1_vents` : optiques, calandre à filet rouge, feux qui tournent sur l'aile, becquet relevé à bouts effilés, échappement ovale à gauche, trappe ronde à gauche, gouttières, volets de custode, rétroviseurs, poignées, ouïes.
  - `d1_cabin` (nouvelle) : baquets matelassés vert-gris à appuis-tête, banquette en deux parties, planche à combiné et aérateurs, console, levier, volant trois branches à gauche, tablette arrière, pilote.
  - `GAME['d1']` : `cgF` 0,552 → 0,524 (essieux au plan). `EXH`, `d1_spec` adaptés.
- **Même fichier, fonctions communes.** `Hull.build` : l'appel `shape_pillars`, propre à l'ancienne d1, est retiré ; la classe redevient celle de `main`. Le commit `8c6a166` avait emporté par erreur la ligne `for r in rings:V.append(r)`, commune à tous les véhicules ; elle est rétablie au commit suivant, et `g1`, `p9`, `s5`, `wg` exportent les mêmes triangles et métadonnées qu'avec le script de `main` (seul l'ordre de quelques sommets varie, comme entre deux exports de `main`). `interior` : clé facultative `cabin` d'une fiche (habitacle propre). Aucun autre véhicule ne l'utilise.
- **Paquets** `docs/veh/{std,xq}/d1.dfv.gz` réexportés sous Blender 5.3.1 : Standard 33 540 → 40 690 triangles, xHigh 251 450 → 235 218, 60 → 66 groupes, `WHEELCLASH` 0 dans les deux. Rosso Monza, cinq portes, volant à gauche et cotes hors tout inchangés.
- **Mesures.** Recouvrement des silhouettes sur le plan (profil, face, dos, dessus) : 0,940 / 0,935 / 0,930 / 0,952 avant, 0,979 / 0,966 / 0,961 / 0,985 après, mêmes valeurs en xHigh à 0,001 près. Cible de 0,985 atteinte sur le dessus seulement : le becquet est relevé comme sur les photos et couché sur le plan, le dos du plan est dessiné en miroir et décentré.
- **Contrôles effectués.** Rendus Cycles trois-quarts, face, dos, profil et gros plans dans les deux qualités, relus à côté des photos ; habitacle rendu seul sous quatre angles.
- **Limites.** Profondeurs de niches et sections entre les vues du plan estimées. Aucun essai en jeu à ce stade.

## 22 décembre 2026 — La Turinoise (d1) · Face avant refaite, blanc par défaut, raccordement Web et Godot

Claude Code · `feat/classics-lancia-delta-evo1` · base `a7af358` (main fusionnée jusqu'à `d941d7a`) · Web et Godot · [PR 125](https://github.com/aqmtsoudage/Destruction-Fury/pull/125) · suite de l'entrée précédente

- **Demandes du propriétaire.** Raccorder d1 dans Classics sur les deux clients ; puis calandre « trop carrée », face avant complète à reprendre sur la Delta blanche des photos Benzin, et cette couleur par défaut pour d1.
- **Avant.** d1 absente des catalogues. Face avant approchée à l'œil : arête de capot trop haute, calandre anguleuse, nervures et barres inexistantes sur la vraie, antibrouillards ronds. Peinture de départ commune à tous les véhicules, par mode.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py), face avant de d1.** Appareil de la photo de face recalé (6,9 m), contours relevés puis superposés au rendu.
  - `D1FA`, `d1_grow`, `d1_dens`, `d1_in`, `d1_net`, `d1_arc`, `d1_quads`, `d1_zlip`, `d1_shield` (nouvelles) : bouclier d'une seule peau à deux niveaux, ouvertures à bords arrondis.
  - `d1_front` réécrite : cadre chromé bombé, filet rouge, maille en quinconce, écusson vierge, masque ajouré, quatre optiques, clignotants ambre, deux barres et cinq montants, antibrouillards jaunes rectangulaires, plaque vierge et ses pattes.
  - `d1_body` : le capot et les ailes tombent de 3 cm sur le masque. `d1_spec` : blanc au lieu du Rosso Monza. `rim_face` : jante `d1`, vingt rayons.
  - `Hull.build` : ligne commune `for r in rings:V.append(r)` rétablie, voir l'entrée précédente.
- **Paquets et images.** `docs/veh/{std,xq}/d1.dfv.gz`, `assets/vehicles/{,xq/}d1.glb`, bloc `d1` de `vehicles_meta.gd`, fiches `d1` du menu (Web et Godot), `rim_d1.jpg`. Standard 40 690 → 42 714 triangles, xHigh 235 218 → 253 046, 66 → 67 groupes, `WHEELCLASH` 0 dans les deux. `fiches.py` : clé `PROPRE`, couleur d'origine par véhicule.
- **Couleur d'origine par véhicule (code commun).** Clé facultative `col` d'un type : prise par défaut dans les trois modes, proposée en premier dans les couleurs gratuites, et le choix du joueur est retenu à part (`base_<id>`). Sans `col`, rien ne change. Seule `d1` l'utilise (`0xe9ecef`). La déco et le numéro restent ceux du mode.
  - Web : `rawCust`, `getCust`, `playerLiv`, `setCust`, `paint`, `toggleKit`, `renderCust`.
  - Godot : `SaveGame.cust`, `set_cust`, `_own_color`, `Livery.player`, `MainMenu._cust`, `_g_paint`, `_g_deco`, `_g_skins`.
- **Raccordement.** Web : `TYPES`, `VNAME`, `CATS.classic`, `SIL`, `ENGP`, `FLUSH`. Godot : `NAMES`, `REAL`, `STATS`, `CATS`, `silhouettes.gd`, `sound.gd`, `car_damage.gd`. Index des paquets et `DEFAULT_IDS`. Clé facultative `drvn` (libellé « Intégrale » au lieu de « 4x4 ») lue par `drvName` et `VehicleTypes.drive_name`. Compacte de route, quatre roues motrices, quatre cylindres, volant à gauche, aucun réglage de franchissement.
- **Mesures.** Recouvrement du plan 0,978 / 0,966 / 0,961 / 0,985 (profil, face, dos, dessus), inchangé. xHigh : 5,9 fois les triangles du Standard et 4,7 fois le poids (1 614 contre 343 ko), mêmes 67 groupes, troisième des paquets xHigh ; qualité conservée.
- **Conduite, pied au plancher, web Low.** 0–50 km/h en 1,14 s, entre `ht` (1,23) et `gt` (1,11), 58 km/h établis comme `gt`. Patinage maximal 0,70, contre 1,23 à 1,54 pour `p9` et `g1`, et 2,1 à 2,2 pour `s5`, `wg` et `rc`.
- **Fusion de `main` (`2420fa2` : La Bavaroise, Rapace).** Conflits dans les listes de véhicules (deux côtés gardés, `d1` après `e3`), `vehicles_meta.gd` (version de `main`, bloc `d1` régénéré), `REPRISE.md` (version de `main`) et ce journal. Aucune ligne de `main` perdue dans `blend_cars.py` ; d1 réexportée avec le script fusionné, mêmes triangles et mêmes métadonnées, paquets conservés. 36 véhicules dans `README.md` et `AGENTS.md`.
- **Contrôles sur l'état fusionné** (rendu logiciel, Stade).
  - Web, Chromium : menu, carte Classics, départ, garage dans les trois modes ; boutique en compte joueur (achat d'un équipement et d'une peinture premium, `g1` garde sa couleur). Parties Nawak et Fury avec vue cockpit en Low et xHigh, `buildV` reçoit bien `d1` et seul le paquet de la qualité choisie est demandé, dimensions ×1,38 une seule fois. Six chocs en Low et xHigh. 0 erreur de page.
  - Godot 4.7, Compatibility : import sans `SCRIPT ERROR` ; menu et garage ; couleur par défaut et retenue à part vérifiées dans les trois modes ; parties Fury en Low et xHigh, Nawak en Standard et xHigh, `scene_file_path` = `d1.glb` puis `xq/d1.glb`. Six chocs en Low et xHigh. `cockpit_fit.gd` (d1, g1, p9, s5, e3, wg en High et xHigh), `fury_kits.gd` (d1, High et xHigh), `cockpit_match.gd` (d1, Standard Nawak et xHigh Fury) OK.
  - Becquet : porté par ses deux pieds, il part avec la zone arrière et au tonneau sur le web, comme ceux de `p9` et `s5` ; sous Godot il tient au tonneau.
  - Autres Classics : `g1`, `p9`, `s5`, `e3`, `wg` jouées en Nawak Standard sous Godot sans erreur ; `g1`, `p9`, `s5`, `wg` conduites sur le web.
  - `test_dfv_packages.py` 36 + 36. `test_web_vehicle_packages.js` 4 cas OK.
- **Limites.** FPS, mémoire, iPhone, Mac et Godot Mobile non mesurés ; son non écouté ; multijoueur non testé. En mode Classique, la déco de départ du mode (double bande noire) reste posée sur le blanc.
- **Seconde fusion de `main` (`fe20dd5` : Paquebot).** Conflits dans `FLUSH` (web et Godot), `blend_cars.py` (bloc `sd` de `main`, bloc `d1` à la suite) et ce journal, les deux côtés gardés. Refait après la fusion : `d1` réexportée (std et xHigh) et `sd` (Standard), triangles et groupes inchangés, `WHEELCLASH` 0 ; paquets 36 + 36, 4 cas de chargement web ; web Low en Nawak et Fury ; import Godot, parties `d1` en Fury Low et Nawak xHigh, `sd` en Nawak Standard, `cockpit_fit.gd` sur `d1` et `sd`. Aucune erreur. Les six chocs n'ont pas été rejoués après cette seconde fusion.

## 22 décembre 2026 — La Turinoise (d1) · Coins du bouclier, faces masquées sur le web, bande de capot

Claude Code · `feat/classics-lancia-delta-evo1` · base `e70ed1f` · Web et Godot · [PR 125](https://github.com/aqmtsoudage/Destruction-Fury/pull/125) · suite de l'entrée précédente

- **Avant.** Bas du bouclier trop étroit aux coins par rapport à la photo de face, maille et antibrouillards peu lisibles. Sur le web en Low et Standard, ouïes de capot et d'aile, avertisseurs et moitié gauche du filet rouge invisibles : faces tournées vers l'intérieur. En Low, capot parti, bande de tôle de 584 cm² en l'air (chocs avant, coin, gros, arrachement), même cause que sur `rm` et `e3`.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py), `d1` seule.**
  - `d1_shield` : retrait propre au flanc (`fl`, `low`), l'arête du coin reste vive jusqu'en bas ; clignotants élargis.
  - `d1_front` : fond de calandre noir (`d1void`), maille plus claire, clignotants plus foncés, avertisseurs à bague noire, optique des antibrouillards en facettes (`d1foglens`).
  - `d1_net` : option `fwd` pour le filet rouge. `d1_vents`, `d1_profile` et avertisseurs : faces tournées vers l'extérieur.
- **[docs/index.html](docs/index.html) `HOODF`, [car_damage.gd](scripts/vehicle/car_damage.gd) `HOOD_FRONT`** : `d1` à 2,72 m. Plus de tôle peinte devant le capot dans les quatre chocs, mesuré sur le web en Low.
- **Essai annulé.** Rétroviseurs rapprochés à 0,90 m de l'axe d'après la photo : recouvrement de face de 0,966 à 0,963. Cote du plan (0,94 m) rétablie.
- **Paquets.** DFV, GLB, bloc `d1` de `vehicles_meta.gd` et fiches refaits. Standard 42 866 triangles, xHigh 253 290, 69 groupes (deux matières de plus), `WHEELCLASH` 0. Fiches rendues avant la correction du sens des faces, sans effet dans Blender. Recouvrement 0,978 / 0,966 / 0,961 / 0,985, mesuré avant cette même correction, qui ne déplace aucun sommet.
- **Contrôles** (rendu logiciel, Stade).
  - Modèle final : six chocs en Low et xHigh sur le web et sous Godot, 0 erreur ; parties web Low Nawak et Fury ; import Godot sans `SCRIPT ERROR`, parties Fury Low, Nawak Standard, Fury xHigh ; `cockpit_fit.gd`, `fury_kits.gd` 2 et 3 ; paquets 36 + 36, 4 cas de chargement web ; comparaison simple face et double face sur sept vues, web Low.
  - Avant la correction du sens des faces : carte, départ et garage web en Standard, face en gros plan web en Low et xHigh.
- **Limites.** Inchangées : FPS, mémoire, iPhone, Mac, Godot Mobile, son et multijoueur non vérifiés.
- **Troisième fusion de `main` (`fc7dfab` : Chamois).** Conflits dans `FLUSH` (web et Godot) et ce journal, les deux côtés gardés. Refait après la fusion : `d1` réexportée, triangles et métadonnées identiques, `WHEELCLASH` 0 ; paquets 36 + 36, 4 cas de chargement web ; six chocs en Low sur le web et sous Godot ; parties web Low Nawak et Fury ; import Godot, parties `d1` en Fury Low et Nawak xHigh, `ji` en Nawak Standard ; `cockpit_fit.gd` sur `d1` et `ji`. Aucune erreur. Chocs xHigh non rejoués après cette fusion.

## 22 décembre 2026 — La Fulgurante (a6) · Modèle refait et voiture jouable sur les deux jeux, conduite à droite

Claude Code · `feat/classics-toyota-ae86` (PR 128) · base de la reprise [4349da2](https://github.com/aqmtsoudage/Destruction-Fury/commit/4349da2), `main` fusionné jusqu'à [2420fa2](https://github.com/aqmtsoudage/Destruction-Fury/commit/2420fa2) · suite des entrées « Classics a6 » · Web et Godot

- **Demande du propriétaire.** Reprendre la voiture avec Blender 5.3, la modéliser à nouveau selon les consignes du dépôt, puis la reprendre vue par vue (profil, face, arrière, dessus), l'intégrer aux Classics avec volant, pilote et caméra à droite et phares fermés.
- **Avant.** Coque à sections, boucliers en boîtes, feux arrière faux (deux rangées séparées), aucune donnée de jeu, aucun paquet dans les index : la voiture n'existait que dans Blender.
- **Sources.** Catalogue Toyota 60009032 (dessin coté p. 29, tableau p. 30, photos), plan drawingdatabase.com de la Trueno trois portes, photos Wikimedia Commons. Détail et écarts dans [guides/a6.md](guides/a6.md). Ni plan ni photo dans le dépôt.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**, bloc `A6-BLOCK` réécrit : `EV_A6`, `A6Skin` (caisse), `A6_C` et `A6_AR` (contours), `a6_teintes` (bas noir, moulure), `A6Bar` (boucliers en une nappe), `a6_x` (pièces), `rim_a6` (jante), `hullfix_a6`. Entrées `SPEC0`, `GAME`, `RK`, `EXH`. Une ligne commune, dans `export` : position du numéro de portière prise dans `doorn` si la fiche la donne ; seul `a6` le définit.
- **[docs/index.html](docs/index.html)** : `TYPES`, `VNAME`, `CATS`, `SIL`, `ENGT`/`ENGP`, `FLUSH`, `NOSPF` (pas d'autocollants sur les portes deux tons) ; `ckSide` (nouvelle) place à droite l'œil, le volant, le filet et la diagonale d'arceau si `rhd`.
- **Godot** : `vehicle_types.gd`, `shop.gd`, `sound.gd`, `silhouettes.gd`, `car_damage.gd` (`FLUSH`) ; `car_cockpit.gd`, `side(id)` (nouvelle), même rôle que `ckSide`. [tools/dfv_package.py](tools/dfv_package.py) : `a6` dans la liste.
- **Paquets `a6`** std et xHigh, deux .glb, bloc `a6` de `vehicles_meta.gd`, `rim_a6.jpg`, fiches du menu. Standard 35 654 triangles, xHigh 96 712, 54 groupes, `WHEELCLASH` 0 et 0. Aucun autre véhicule modifié dans les index.
- **Silhouettes contre plan** : profil 0,9558 → 0,9814, face 0,9375 → 0,9927, dos 0,9400 → 0,9918, dessus 0,9727 → 0,9906. Écart moyen au dessin : capot 5,8 mm, pare-brise 6,5, toit 1,9, hayon 4,0, nez 10,5, poupe 5,9.
- **Défauts trouvés et corrigés en route.**
  - Boucliers invisibles en jeu : faces de la nappe tournées vers l'intérieur. Blender affiche les deux côtés, pas le jeu. Vues de dos : 5 175 sur 45 170 avant, 6 sur 44 916 après.
  - Panneau de soubassement trop large et visible sous la voiture : remplacé par deux longerons à la garde au sol cotée.
- **Tests, sur le modèle final au soubassement près** (longerons et réservoir retouchés ensuite, voir la fusion ci-dessous pour les contrôles rejoués). Chromium et Godot 4.7 en OpenGL logiciel ; Godot sur une copie aux textures de décor réduites à 512 px.
  - Web : partie réelle en Nawak et Fury (Standard) et en Nawak xHigh : paquet `a6` demandé, vrai modèle, propulsion, 5 rapports, 940 kg, 70 à 74 km/h après 9 s de rendu ralenti, cockpit à droite, vue dégagée, 0 erreur de page. Parcours au clic : mode, Classics, carte, fiche, garage, départ. Témoin `s5` : œil toujours à gauche.
  - Godot : matchs à 8 voitures en Classique (Low), Fury et Nawak (Standard et xHigh), 105 à 112 km/h après 7 s, 3 rapports passés, bon `.glb`. Menu : Classics, fiche, vitrine, achat et montage des plaques de blindage.
  - `cockpit_fit.gd` (a6, s5, High et xHigh), `cockpit_match.gd` (1 nawak, 3 fury), `fury_kits.gd` (2 et 3), `wheel_damage.gd` (tw en xHigh, a6 en Low) : OK. `test_dfv_packages.py` 36 + 36, `test_web_vehicle_packages.js` 4 cas.
  - Six chocs en Low et xHigh sur les deux clients, 24 captures regardées : tôle, boucliers, volets de phares, rétroviseurs, échappement et vitres se déforment ou partent, 0 `SCRIPT ERROR`, 0 erreur de page.
  - `crush_box.gd` : **ECHEC** sur `a6` (« mur », 2e choc). Le test pose la voiture à plat au bord du talus du Stade, le nez 2 cm dans le sol : contact frontal et arrêt net. Départ reculé de 0,5 puis 1 m dans une copie : OK. `s5`, `ht`, `e3`, `cy`, `g1`, `sp` OK sans changement. Test commun non modifié.
- **Fusion de `main` ([fc7dfab](https://github.com/aqmtsoudage/Destruction-Fury/commit/fc7dfab) : Paquebot, Chamois).** Conflits dans `log.md` et les listes `FLUSH` web et Godot, les deux côtés gardés. Contrôles rejoués avec le modèle définitif, 0 erreur : réexport identique triangle par triangle dans les deux qualités, `WHEELCLASH` 0 et 0 ; paquets 36 + 36, 4 cas web, import Godot ; matchs Godot Fury (Standard) et Nawak (xHigh), `cockpit_match.gd` (a6, s5), `cockpit_fit.gd` (a6, s5, sd, ji), `fury_kits.gd` (2) ; Web Nawak Standard avec `a6` (œil à droite) et `s5` (œil à gauche) ; chocs avant et arrière en Standard sur les deux jeux. Fiches refaites.
- **Seconde fusion de `main` ([701b4b5](https://github.com/aqmtsoudage/Destruction-Fury/commit/701b4b5) : La Turinoise), sur demande de fusion du propriétaire.** Conflits dans les listes communes (`FLUSH`, `NOSPF`, `ENGP`, `ENGL`, `VNAME`, `CATS`, index des paquets, `DEFAULT_IDS`) et ce journal : version de `main` gardée, `a6` ajoutée. Bloc `a6` de `vehicles_meta.gd` régénéré par `dfv_to_glb.py`, identique. 37 véhicules, comptes d'AGENTS.md et README.md mis à jour. Contrôles rejoués, 0 erreur : réexport `a6` identique triangle par triangle, `WHEELCLASH` 0 et 0, paquets 37 + 37, 4 cas web, import Godot ; Godot : match Fury Standard, `cockpit_match.gd` (a6, d1), `cockpit_fit.gd` (a6, d1, s5) ; Web Standard : partie Fury `a6`, partie Nawak `d1` (œil à gauche), parcours au clic du menu à sept Classics.
- **Équilibrage.** Aucun autre véhicule touché. Pour `a6`, couple, rupteur, rapports, pont, adhérence et Cx sont estimés.
- **Limites.** Profil sous 0,985 : le bas du bouclier avant suit les photos, pas le dessin. Couleur choisie au garage, blanc non imposé. Achat web non rejoué : tout y est acquis (`ADMIN`). FPS, mémoire, appareils réels, rendu Godot Mobile, multijoueur et arènes autres que le Stade non vérifiés.
- **Prochaine action.** Aucune prévue. Fusion de la PR 128 dans `main` demandée par le propriétaire.

## 22 décembre 2026 — Web · Voitures en lots, version de loin, résolution automatique, compteur caché, limite de poids

Claude Code · `claude/beautiful-darwin-3kydvx` · base [2420fa2](https://github.com/aqmtsoudage/Destruction-Fury/commit/2420fa2) · suite de la [PR 164](https://github.com/aqmtsoudage/Destruction-Fury/pull/164) · Web uniquement, guides communs aux deux versions

- **Demande du propriétaire.** Économiser le plus possible de ressources sans perdre en qualité, dans l'ordre validé : résolution automatique et compteur, limite de poids, regroupement des pièces des voitures et des épaves, version de loin.
- **Avant.** Chaque pièce d'une voiture était un dessin (50 à 160 par voiture, ombre en plus), épaves comprises et à toute distance. La résolution automatique réagissait à des à-coups isolés et pouvait rester basse sans gain. Aucun moyen de lire les images par seconde sur le téléphone. Aucune limite chiffrée pour les modèles.
- **[docs/index.html](docs/index.html)**
  - `adapt` réécrite : durée médiane par tranche de 0,75 s, deux tranches lentes avant de baisser, remontée quand la scène s'allège, retour à la résolution de départ si baisser ne rapporte rien, nouvel essai après 20, 40, 80 puis 160 s.
  - `fpsB`, `fpsSet`, `fpsTick`, `setT` : compteur caché, cinq appuis rapides sur le titre « Paramètres », choix mémorisé. Images par seconde, résolution, dessins et triangles, ombres comprises.
  - `Lot`, `lotUpd`, `lotCompile`, `lotLiv` (juste avant « collisions ») : les pièces de même rendu sont recopiées dans un maillage par famille. Les originaux restent en place sur la couche 1 ; positions, couleurs, feux et saleté sont relus à chaque image. Une pièce qui change, se cache ou se détache sort du lot et se dessine elle-même. Lots refaits par tranches de 1,5 ms, une voiture à la fois, après 1,5 s de calme ou 3 s de dégâts. Coupés sans WebGL2 ou sous 512 vecteurs de paramètres : le rendu est alors celui d'avant. Refaits après une perte du contexte graphique.
  - `lotLod`, `Lot.lod` : version de loin faite par le jeu, sans remodeler. Les sommets d'une même case (3 cm, puis 7 cm) de même orientation, teinte et ombre de joint sont confondus. Le niveau change quand une case fait moins d'un demi-pixel à l'écran, soit vers 23 et 55 m sur iPhone. Bosses et pièces perdues suivent.
  - `Car` (fin du constructeur), `carDrop`, `preload` : création, libération et préparation des lots. Lancer de rayon du pare-chocs de secours : `RC.layers.enableAll()`.
  - **Ombre du soleil, défaut corrigé** (présent depuis les deux cadres d'ombre) : les deux cadres partageaient la même caméra, three r128 ne renvoyait donc pas toujours la projection du second, et l'ombre d'un mur pouvait disparaître. Une caméra par cadre (`CA`, `CB`).
- **[tools/regression/lots_web.js](tools/regression/lots_web.js)** (nouveau) : à neuf stades de dégâts, même image avec et sans lots, comparée point par point.
- **Guides.** [vehicules.md](guides/agents/vehicules.md), « Poids d'un modèle » : par véhicule, 50 000 triangles en Standard, 150 000 en xHigh, 25 matières, 55 objets. Seuils proches du milieu du parc actuel, avec la liste de ceux qui dépassent et la commande de comptage. Renvoi dans [modelisation-vehicule.md](tools/blender/prompts/modelisation-vehicule.md) ; règles des lots et compteur dans [performances.md](guides/agents/performances.md).
- **Écarté.** Feu et fumée en plus basse résolution : perte visible et une passe de plus. Textures communes : peu à gagner, elles le sont déjà pour l'essentiel.
- **Mesures avant/après** (Chromium, OpenGL logiciel, `?mob=1`, 426 × 196, huit voitures menées par l'IA, vrai préchargement, dessins GL neutralisés : seul le calcul du navigateur est chronométré). Mêmes images, sans puis avec lots :

  | | dessins par image, médiane | 90 % des images sous | calcul du rendu, médiane |
  |---|---|---|---|
  | Stade, xHigh | 988 → 531 | 1 104 → 605 | 6,6 → 4,2 ms |
  | City, Standard | 909 → 514 | 1 045 → 625 | 7,0 → 4,9 ms |

  Le reste des dessins est surtout le décor. Une épave seule passe de 42-74 dessins à 7-14. Triangles des voitures à 28 m : 341 000 → 253 000 (huit épaves, Standard). Mise à jour des lots : 0,3 ms par image en médiane, 4,6 ms pour 99 % des images, 13,9 ms au pire pendant une réfection. Temps de chargement et de nouveau match du même ordre qu'avant, mémoire stable sur cinq matchs.
- **Images.** `lots_web.js`, 35 véhicules au Stade (12 Classique et 12 Fury en Standard, 11 en xHigh) : 315 états, 312 sans écart, trois avec 4 à 6 points isolés sur 64 000 (`ht`, `x3`), indiscernables à l'œil. Complément sans écart : `s5`, `e3`, `x3` en Standard, High Fury et xHigh dans trois arènes, `ra` en Standard, `wg` en High Fury. Après de vrais matchs en Classique, Fury et Nawak : 0 à 3 points par voiture. Habitacle : 0 écart. Version de loin regardée à 28 et 58 m, à la résolution de l'iPhone, voitures neuves et épaves : pas de différence visible en grossissant deux à trois fois.
- **Autres tests.** Résolution automatique en page avec durées simulées : 60 images/s stable, à-coup ignoré, baisse à 1,75 puis retour à 2 quand la carte graphique est en cause, retour à 2 en 5 s quand c'est le processeur. `look_touch_web.js` 0 échec ; `mais_web.js` 0 erreur ; `paint_check_web.js mode=arene` : voitures identiques, l'écart d'image restant (public, sol) existe aussi entre deux passages de l'ancien code. 0 erreur de page partout.
- **Limites.**
  - Aucune mesure sur un vrai téléphone : le gain en images par seconde sur iPhone reste à lire avec le compteur.
  - Pendant un choc, les pièces touchées se dessinent seules jusqu'à la réfection : le gain est moindre dans la mêlée.
  - Godot n'a ni lots, ni version de loin, ni compteur dans ce lot de travail. Multijoueur non rejoué.
  - Aucun modèle allégé ici : la limite vaut pour les prochains passages.
- **Fusion de `main`** ([fe20dd5](https://github.com/aqmtsoudage/Destruction-Fury/commit/fe20dd5), Paquebot refait) : conflit dans ce journal seulement, les deux côtés gardés. `sd` revu avec `lots_web.js` en Standard, xHigh et High Fury : 27 états sans écart. `ht` relancé en Standard : deux états sur neuf avec 4 et 5 points isolés, comme avant. `test_dfv_packages.py` 35 + 35 validés, `test_web_vehicle_packages.js` OK. `sd` retiré de la liste des dépassements (108 k triangles en xHigh).
- **Seconde fusion de `main`** ([99e8d3f](https://github.com/aqmtsoudage/Destruction-Fury/commit/99e8d3f), 37 véhicules) : conflit dans ce journal seulement, les deux côtés gardés. `ji`, `d1` et `a6` contrôlés avec `lots_web.js` en Standard, xHigh et High Fury : 81 états sans écart. Un match IA au Stade en Standard et `look_touch_web.js` rejoués sur le code fusionné : 0 erreur, 0 échec. Paquets 37 + 37 validés, `test_web_vehicle_packages.js` OK. Liste des dépassements mise à jour (`d1` 253 k en xHigh, `ji` 68 k et 179 k).
- **Prochaine action.** Relever le compteur sur iPhone, au même endroit et à la même qualité, en début de match puis avec plusieurs épaves.

## 22 décembre 2026 — La Tornade (ec) · Raccordement complet, jouable sur Web et Godot

Claude Code · `feat/classics-escort-rs-cosworth` · base `ee6fcba` + `main` (`cb38d05`) · web et Godot · suite des entrées « ec · … » et de la PR 127

- **Demande du propriétaire.** Reprendre la PR 127 sans remodeler, raccorder `ec` dans Classics (compacte sportive trois portes, quatre cylindres turbo, intégrale routière, cinq rapports, volant à gauche), contrôler l'aileron, les roues, le cockpit et les chocs. Aucun rendu studio.
- **Avant.** Quatre paquets isolés, absents des index, des métadonnées et des menus : la voiture n'était pas jouable.
- **Paquets.** Réexport du script fusionné sous Blender 5.3.1 : 24 076 et 129 028 triangles, 57 groupes, en-têtes identiques au sous-millimètre. Les paquets de la PR étaient donc bien ceux de la dernière révision. Trois défauts vus en jeu ont ensuite été corrigés, et `ec` seul réexporté.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py), `ec_x`** : bras de rétroviseur nommés `mir` (rangés avec l'habitacle, ils manquaient hors xHigh et restaient en l'air après l'arrachement) ; joint du haut d'aile arrêté au pied du pare-brise (il traversait la vitre) ; embase de rétroviseur posée sur la tôle au lieu d'un prisme droit qui dépassait. Carrosserie, prises d'air, vitrages, profil et aileron inchangés.
- **Résultat.** Standard 24 046 triangles, xHigh 128 998, 56 groupes (le groupe des bras a disparu), WHEELCLASH 0/0 sur 70 objets, contrôle étendu. Échelle ×1,38 appliquée une seule fois : 4,211 m → 5,811 m dans les deux clients.
- **[docs/index.html](docs/index.html)** : `TYPES.ec`, `VNAME`, `CATS`, `SIL`, `FLUSH`, `ENGP`, `ENGL` ; `KITSP` et `buildV`, l'aileron de la boutique remplace celui d'origine sur `ec` (les deux se traversaient).
- **Godot.** [vehicle_types.gd](scripts/data/vehicle_types.gd) (`NAMES`, `REAL`), [shop.gd](scripts/data/shop.gd) (`STATS`, `CATS`), [silhouettes.gd](scripts/ui/silhouettes.gd), [sound.gd](scripts/core/sound.gd) (`ENGP`), [car_damage.gd](scripts/vehicle/car_damage.gd) (`FLUSH`, nouvelle `remove_part`), [shop_kit.gd](scripts/vehicle/shop_kit.gd) (`OWN_WING`, même règle que `KITSP`).
- **Vue cockpit Fury, Godot, tous les véhicules.** La grille de protection du pare-brise barrait la vue du pilote (à 28 cm de l'œil sur `ec`, 42 à 48 cm sur `g1`, `p9`, `wg`) ; le web la cache déjà (`ckBar`). [mode_kit.gd](scripts/vehicle/mode_kit.gd) (`_meshes`, `build_fury`) prépare le cadre sans grille, [car.gd](scripts/vehicle/car.gd) (`fury_frame`, `set_interior_visible`) l'échange en vue cockpit : aucun appel de dessin de plus, rien ne change vu de l'extérieur. Contrôle ajouté dans [fury_kits.gd](tools/regression/fury_kits.gd).
- **Données.** `rim_ec.jpg` (jante cinq branches modelée, cuite par [jante.py](tools/blender/jante.py)), index, `DEFAULT_IDS`, `vehicles_meta.gd` (ajouts seulement). Fiche et vignette composées avec le modèle affiché par le jeu (Chromium, xHigh), pas avec `fiches.py`.
- **Tests réellement effectués.**
  - Web, parcours réel menu → arène → véhicule → fiche → garage → équipement → départ → conduite → cockpit, Low en Nawak et xHigh en Fury : 0 erreur, modèle réel, 8 voitures. En 2,5 s : 36,7 m et 95 km/h (Nawak), 33,7 m et 87 km/h (Fury).
  - Godot, mêmes écrans en Nawak Low, conduite en Nawak Low (36,1 m, 95 km/h) et Fury xHigh (31,2 m, 82 km/h), quatre roues au sol, 0 erreur de script.
  - Motricité, web, départ dans la boue pendant 2 s : `ec` 58 km/h ; la même voiture forcée en propulsion 54, en traction 44. `gt` 58, `mu` 47, `wg` 39, `g1` 39, `p9` 34.
  - Six chocs de référence, web et Godot, Low et xHigh, sur les paquets définitifs : 24 captures regardées.
  - Aileron (1 038 triangles, supports compris), web et Godot, Low et xHigh : reste en place et suit la tôle au petit choc arrière (4), part d'un seul bloc à 8, 13, 20 et en coin. Toit écrasé : reste en place sur le web et dans Godot Low, est tombé dans Godot xHigh. Choc latéral (3 × 20), Godot, 10 tirages : tombé 4 fois, par la règle commune du gros choc de côté (`_an_rip`), observée aussi sur `p9`.
  - `cockpit_match.gd` (`ec`, Standard Nawak et xHigh Fury), `cockpit_fit.gd` (`ec g1 p9 wg`, High et xHigh), `fury_kits.gd` (34 modèles), `fury_match.gd` (Fury et Nawak), `crush_box.gd` (`ec`), `wheel_damage.gd` (Low et xHigh), `roof_crush.gd`, `test_dfv_packages.py`, `test_web_vehicle_packages.js` : OK. Grille Fury retirée en cockpit et remise dehors : 34 modèles sur 34.
- **Fiche.** `REPRISE.md` devient [guides/ec.md](guides/ec.md), comme pour `e3` et `s5`.
- **Limites.** Recouvrements orthographiques non certifiés (aucun plan quatre vues coté). Aucune mesure sur appareil réel : Chromium SwiftShader et OpenGL logiciel seulement. Masse (1 275 kg), couple et rapports de boîte de série donnés de mémoire, sans nouvelle recherche. Le turbo n'a pas de son propre : il se traduit par le couple et la hauteur du moteur. Le menu affiche « 4x4 » pour toutes les intégrales, `ec` comprise.
- **Seconde fusion de `main` (`2420fa2`, La Frondeuse, La Bavaroise, Rapace).** 14 fichiers en conflit, données des trois voitures gardées : Classics = `g1 s5 p9 e3 ec wg`, 36 véhicules. `vehicles_meta.gd` repris de `main` puis complété par `dfv_to_glb.py` pour `ec` seul (ajouts uniquement). Réexport de `ec` avec le script fusionné : mêmes comptes, en-têtes identiques, seul le groupe du casque change (permutation de sommets) ; paquets déjà testés conservés.
  - Repassés après fusion, tous OK : `test_dfv_packages.py` et `test_web_vehicle_packages.js` (36 modèles), import Godot, `fury_kits.gd` (36 modèles), `cockpit_fit.gd` (`ec g1 s5 p9 e3 wg`), `cockpit_match.gd` (`ec`), `crush_box.gd` (`ec`, `ht`), `wheel_damage.gd` (xHigh), `fury_match.gd` (Fury et Nawak), parcours web complet de `ec` en Standard Classique (33,8 m et 87 km/h en 2,5 s, 0 erreur), départs sur sec et dans la boue des six Classics.
  - Chocs avant, arrière, côté et gros, Low : web `ec s5 e3`, Godot `ec e3`, 20 captures regardées, 0 erreur.
- **Troisième fusion de `main` (`fc7dfab`, Paquebot `sd`, Chamois `ji`).** Trois fichiers en conflit : `docs/index.html` (`FLUSH`, `KITSP`), `car_damage.gd` (`FLUSH`), `log.md`. Entrées des deux côtés gardées. Contrôles repassés avec l'entrée suivante.
- **Prochaine action.** Recouvrement et contrôles restants, voir les deux entrées suivantes.

## 22 décembre 2026 — La Tornade (ec) · Caisse et pièces recalées sur plan coté

Claude Code · `feat/classics-escort-rs-cosworth` · base `3d507f6` · web et Godot · suite de l'entrée « La Tornade (ec) · Raccordement complet »

- **Demande du propriétaire.** « Fais le vérification et les corrections », puis « surtout les recouvrement extérieur et pièce intérieur » ; pull request et fusion si tout est bon.
- **Avant.** Recouvrements jamais mesurés, faute de plan. Sur le plan retrouvé, l'ancien modèle donne un IoU de 0,9191 de profil, 0,9512 de face, 0,9507 de dos et 0,9788 de dessus, sous le seuil de 0,985.
- **Source.** Aperçu public du dessin 7506 de the-blueprints.com, « Ford Escort RS Cosworth 1992-1996 » (quatre vues), recalé sur 807 + 2 552 + 852 = 4 211 mm, 1 738 mm et 1 405 mm. Aperçu tramé, environ 5,7 mm par pixel : une lecture vaut ±2 à 3 mm. Fichier payant non acheté, filigrane laissé, ni plan ni photo dans le dépôt. Formes contrôlées sur six photos Wikimedia Commons.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py), bloc `ec` seul.** Caisse refaite en surface continue (`EcSkin`, `ec_geo`, moteur `HtSkin` et `HtKit` de La Puce) ; vitrages, optiques, calandre, prises d'air, lame, ouïes de capot, feux, plaque, échappement, baguettes, rétroviseurs, aileron à deux plans avec support central, essuie-glaces, antenne et joints posés aux coordonnées du plan (`ec_x`). `EXH` : fumée à la sortie réelle, à gauche. Empattement, voies, roues, jante et réglages de conduite inchangés. Aucun autre véhicule touché.
- **Silhouettes des quatre vues.** IoU 0,9894 de profil, 0,9925 de face, 0,9886 de dos, 0,9921 de dessus.
- **Pièces intérieures.** 85 courbes mesurées : écart moyen 2,05 mm, 97,2 % des points sous 10 mm, 66 courbes à 3 mm ou moins, 84 à 6 mm ou moins. Plus gros écarts : arête du hayon sous l'aileron bas 8,9 mm, fin de la découpe d'échappement 6,0 mm.
- **Exceptions.** La vue de dessus du plan ne dessine pas l'aileron haut, qui cache la lunette sur le modèle : lunette non mesurable de dessus, sa largeur suit la vue arrière et les photos (environ 6 cm de plus en bas que la vue de dessus). Antenne hors des silhouettes. Cinq lignes cachées ou ambiguës non mesurées.
- **Paquets.** Standard 40 173 triangles, xHigh 104 990 (avant 24 046 et 128 998), 52 groupes, WHEELCLASH 0/0 en contrôle étendu. Silhouette de la carte et métadonnées refaites.
- **Contrôles en jeu.** Non faits à ce commit : ils portent sur l'état fusionné avec `main`, voir l'entrée suivante.
- **Quatrième fusion de `main` (`99e8d3f`, La Turinoise, La Fulgurante).** 14 fichiers en conflit, données des deux côtés gardées : Classics = `g1 s5 p9 a6 e3 ec d1 wg`, 38 véhicules. `vehicles_meta.gd` repris de `main` puis complété par `dfv_to_glb.py` pour `ec` seul (404 lignes ajoutées, aucune retirée). Libellé « Intégrale » (`drvn`, arrivé avec `d1`) appliqué à `ec` dans [docs/index.html](docs/index.html) et [vehicle_types.gd](scripts/data/vehicle_types.gd) : le menu n'affiche plus « 4x4 ».

## 22 décembre 2026 — La Tornade (ec) · Contrôles en jeu, couleur des pièces partagées, achat, libellé

Claude Code · `feat/classics-escort-rs-cosworth` · base `85fd4b9` · web et Godot · suite de l'entrée « La Tornade (ec) · Caisse et pièces recalées sur plan coté »

- **Web, tous les véhicules : tôle de la mauvaise couleur.** Constaté sur la fiche grise de `ec` : le logement de plaque restait orange. `partSplit` gardait par modèle la découpe d'un pare-chocs ou d'un rétroviseur, couleur comprise : toute voiture suivante du même modèle prenait la teinte de la première. Mesuré sur les 38 modèles, deux voitures de couleurs différentes : `rc`, `ht`, `tw`, `rv` et `ec` fautifs.
  - [docs/index.html](docs/index.html), `partSplit` : la découpe reste commune, chaque voiture reçoit sa copie avec sa propre couleur. Après correction, 0 modèle fautif sur les dix contrôlés (`rc ht tw rv ec e3 ml cy s5 d1`). Godot n'utilise pas ce cache.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py), `ec_x`** : les quatre caches ronds de remorquage passent du pare-chocs aux joints de caisse. Ils restaient seuls en l'air à côté du pare-chocs tombé, la tôle n'en faisant pas partie. Géométrie inchangée, `ec` seul réexporté : 40 173 et 104 990 triangles, 52 groupes, WHEELCLASH 0/0.
- **Fiche et vignette du menu** refaites avec le nouveau modèle ([docs/fiches/ec.webp](docs/fiches/ec.webp), `ec_v.webp`, `assets/ui/fiches/ec.res`, `ec_v.res`), depuis le modèle affiché par le jeu.
- **Valeurs de série vérifiées** : masse 1 275 kg (poids DIN), couple 304 N·m, pont 3,62, rapports 3,61 / 2,08 / 1,36 / 1,00 / 0,83 ; sources dans [guides/ec.md](guides/ec.md). Aucune valeur changée.
- **Tests réellement effectués**, sur l'état fusionné avec `99e8d3f`.
  - Paquets : `test_dfv_packages.py` et `test_web_vehicle_packages.js`, 38 modèles, OK. Réexport de `ec` avec le script fusionné : mêmes sommets, ordre près.
  - Web, parcours complet menu → fiche → garage → départ → conduite → cockpit : Low Nawak, Standard Nawak, xHigh Fury, 0 erreur ; en 2,5 s, 95, 95 et 89 km/h.
  - Achat réel en boutique : web avec `ADMIN` à faux dans une copie hors dépôt (aileron, 5 000 → 4 700 points), Godot par les boutons du menu (aileron 5 000 → 4 700, crâne 5 000 → 4 780) ; objet possédé et monté, l'aileron acheté remplace celui du modèle.
  - Godot, écrans de sélection, fiche, boutique et achat capturés après la fin du fondu de chargement ; conduite Low Nawak 95 km/h et xHigh Fury 82 km/h en 2,5 s, quatre roues au sol.
  - Six chocs, web et Godot, Low et xHigh : 24 captures regardées, 0 erreur.
  - Aileron (1 916 triangles, une pièce, supports compris) : suit la tôle à 4 et 8 ; web, tombe à 20 et toit écrasé ; Godot Low, tombe à 13, 20 et en coin, tient toit écrasé et choc latéral.
  - Nuit, web, Low et xHigh : phares, antibrouillards et feux allumés, sortie d'échappement à gauche.
  - Départ web, 2,5 s sur sec : `ec` 88 km/h, `d1` 82, `e3` 74, `a6` 71. Boue, 2 s : `ec` 58, `d1` 58, `a6` 45, `e3` 44 ; `ec` forcée en propulsion 54, en traction 44.
  - `fury_kits` (38 modèles), `cockpit_fit` (huit Classics), `cockpit_match` (Standard Nawak et xHigh Fury), `crush_box` (`ec ht`), `wheel_damage` (xHigh), `fury_match` (Fury et Nawak) : OK. `roof_crush` terminé sans erreur (indépendant du modèle).
  - Contrôle final sur les paquets définitifs : tests de paquets, `fury_kits`, `cockpit_fit`, `crush_box`, `cockpit_match` rejoués, OK ; web Low, chocs avant et arrière de `ec`, `rc` et `ht`, pièces tombées à la bonne couleur.
  - Coût du rendu, web, Chromium en rendu logiciel (4 cœurs, 960 × 600), huit voitures du même modèle très abîmées, médiane de neuf images. Low : ancienne caisse 607 et 610 ms, nouvelle 1 026 et 1 206 ms, `ht` 1 125, `e3` 1 126. xHigh : 3 209 ms avant, 3 222 après, `ht` 2 912. Le Standard passe de 24 046 à 40 173 triangles : `ec` coûte plus qu'avant en Low et rejoint les autres modèles refaits.
- **Constaté, non traité** : toit écrasé en xHigh dans Godot, le casque affleure la tôle sur `ec`, `ht`, `e3` et `d1` (comportement commun). Reflets en légères bandes diagonales sur les portes, communs à `ht` : normales recalculées sur des positions arrondies.
- **Limites.** Aucune mesure sur appareil réel, rendu logiciel seulement. Pas de son de turbo propre. Exceptions du recouvrement : voir l'entrée précédente.
- **Cinquième fusion de `main`** ([c024105](https://github.com/aqmtsoudage/Destruction-Fury/commit/c024105), voitures en lots sur le Web) : conflit dans ce journal seulement, les deux côtés gardés. `ec` sous les nouvelles limites : 40 173 et 104 990 triangles, 18 matières, 52 objets. `lots_web.js` : `ec` en Standard, xHigh et High Fury, `rc ht tw rv` en Standard, 63 états sans écart. Rejoués sur le code fusionné : couleur des pièces partagées (cinq modèles, 0 fautif), parcours complet Low Nawak (95 km/h) et xHigh Fury (88 km/h), 0 erreur. Le coût du rendu ci-dessus a été mesuré avant les lots.
- **Prochaine action.** Aucune prévue. Fusion de la PR 127 dans `main` demandée par le propriétaire si tout est bon.

## 22 décembre 2026 — La Baronne (w2) : modèle refait sous Blender 5.3 et raccordement Web et Godot

Claude Code · `feat/classics-mercedes-190e-evo2` · départ `1a3a5de`, `main` fusionnée jusqu'à `fe20dd5` · PR 126 · web et Godot · demandes du propriétaire : finir l'intégration, puis « Utilise BLENDER 5.3 et corrige les défauts de forme extérieur et intérieur » et « N'oublies pas le faux logo à la fin »

- **Avant.** Quatre paquets isolés hors dépôt, aucun raccordement. Carrosserie à sections (23 646 et 133 974 triangles) : vitrage plat, ailes et boucliers rapportés, habitacle commun à toutes les voitures.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py), w2 (entre `W2-BEGIN` et `W2-END`).** Caisse refaite en maillage propre (`w2_stations`, `w2_cote`, `w2_vitre`, `w2_dessus`, `w2_avant`, `w2_arriere`, `w2_body`), élargisseurs soudés à la caisse (`w2_flares`), optiques posées sur le contour (`w2_coque`), boucliers (`w2_fascia`), calandre, aileron et lèvre de toit (`w2_calandre`, `w2_aileron`, `w2_levre_toit`), habitacle propre (`w2_habitacle`). Emblème inventé, une couronne dans une bague, et lettrages « BARONNE » et « 16S » (`w2_ecusson`, `w2_logos`).
- **Même fichier, fonction commune `finish`.** Clé de fiche facultative `interieur` : habitacle propre à un véhicule. Les autres gardent `interior`, comportement inchangé.
- **Paquets w2** : `docs/veh/{std,xq}/w2.dfv.gz`, `assets/vehicles/w2.glb`, `assets/vehicles/xq/w2.glb`, bloc w2 de `vehicles_meta.gd`, les deux `index.json`, `DEFAULT_IDS` de [tools/dfv_package.py](tools/dfv_package.py). Standard 49 518 triangles, xHigh 95 056, 68 groupes, WHEELCLASH 0.
- **Web, [docs/index.html](docs/index.html).** `TYPES.w2`, `VNAME`, `CATS`, `SIL`, `ENGP`, `FLUSH`.
- **Godot.** [vehicle_types.gd](scripts/data/vehicle_types.gd), [shop.gd](scripts/data/shop.gd), [silhouettes.gd](scripts/ui/silhouettes.gd), [sound.gd](scripts/core/sound.gd), `FLUSH` de [car_damage.gd](scripts/vehicle/car_damage.gd).
- **Jante et fiche.** `rim_w2.jpg` (Web et Godot) par [tools/blender/jante.py](tools/blender/jante.py), fiche et vignette `docs/fiches/w2{,_v}.webp`.
- **Recouvrement du plan à 400 px/m.** Profil 0,958, face 0,931, dos 0,908, dessus 0,981. L'objectif de 0,985 n'est pas atteint.
- **Aileron et malle : défaut trouvé et corrigé.** Au deuxième choc arrière, l'aileron se détachait avant la malle (seuil 22 contre 62 sur le Web et 90 dans Godot, et règle des accroches déformées) ; en xHigh, il n'était rattaché à rien dans les deux moteurs.
  - `blend_cars.py`, `export` : clé de fiche facultative `partprop`, qui règle une pièce pour un seul véhicule. w2 donne `th` 999 à `spoiler`. Les autres paquets ne changent pas.
  - `docs/index.html` : `supCalc` (pièce `th` > 900 rattachée à la malle), `chApply` (jamais lâchée seule, suit encore la malle après son départ), `anTilt` (nouvelle : pivote avec ses deux pieds et la pente de la tôle), `panelRoll` (malle raidie : elle saute au lieu de se plier).
  - `car_damage.gd` : mêmes règles dans `_sup_build`, `_an_rip`, `_push`, `_an_tilt` (nouvelle) et `_panel_roll`.
  - Aucune autre voiture n'a de pièce au-dessus de 900 : leur comportement ne change pas.
- **Calandre.** Tôle derrière les lames peinte en noir (`w2_body`) : la couleur de caisse se voyait au travers. Paquets, fiche et vignette refaits.
- **Documentation.** [guides/w2.md](guides/w2.md) réécrit ; 36 véhicules dans [AGENTS.md](AGENTS.md) et [README.md](README.md).
- **Tests, tous en rendu logiciel.**
  - Paquets : `test_dfv_packages.py` 36 + 36, `test_web_vehicle_packages.js` 4 cas. Import Godot sans erreur.
  - Aileron, sur l'état fusionné final : 52 malles arrachées, 0 aileron séparé. Web Low 10 tirages de chocs et 6 de collisions entre voitures, Web xHigh 6 et 5, Godot Low 8 et 6, Godot xHigh 6 et 5.
  - Six chocs dans les deux moteurs en Low et en xHigh, 24 captures regardées (avant la fusion de `fe20dd5`, qui ne touche que sd et x3).
  - Parcours réel (menu, Classics, sélection, fiche, partie à 8, conduite) : Web Low Fury, Low Nawak, Standard Nawak, xHigh Fury ; Godot Low Nawak et Low Fury, avec achat et montage. Garage et achat Web vérifiés à part, y compris après rechargement.
  - Conduite : Fury 0 à 60 en 2,0 s, Nawak 1,8 s, écart de moins de 0,1 s entre les moteurs.
  - Godot : `cockpit_fit` (w2 et cinq autres Classics), `cockpit_match`, `fury_kits`, `crush_box`, `wheel_damage`.
  - Générateur : `w2` (Standard et xHigh), `e3`, `s5`, `sd` et `x3` identiques à leurs paquets au triangle près. `g1` et `pk` diffèrent de leurs paquets avec le générateur de `main` aussi : effet de la version de Blender. Paquets non touchés.
  - Autres Classics (g1, s5, p9, e3, wg) : chocs avant et arrière en Low dans les deux moteurs, sans erreur.
- **Avertissement ObjectDB à la fermeture de Godot.** Quatre instances : deux `AudioStreamWAV` et leurs deux lectures, créées par l'autoload `Sound`. Il apparaît sans aucun véhicule chargé, donc sans rapport avec w2. Non corrigé ici.
- **Limites.** Non testés : iPhone, Safari, carte graphique réelle, images par seconde, rendu Mobile de Godot, multijoueur, autres arènes que le Stade. Aileron rigide sur une tôle froissée : à l'accroche la plus éloignée, jusqu'à 33 cm mesurés sur le Web et 42 cm dans Godot après de gros chocs, contre 8 et 26 cm à l'état neuf (échelle du jeu ; dans Godot, une accroche tombe hors du panneau de malle). `tq`, boîte, `cd` et `grip` sont des valeurs de jeu, sans source.
- **Suite.** Validation de la PR 126 par le propriétaire.

## 22 décembre 2026 — La Baronne (w2) : contours, pieds de l'aileron et rapport de pont

Claude Code · `feat/classics-mercedes-190e-evo2` · départ `cdf3304` (suite de l'entrée précédente) · PR 126 · web et Godot · demande du propriétaire : « Reprend les élément non atteints stp et prête attention à la fidélité / Puis si ok pr et fusion »

- **Avant.** Trois points non atteints : recouvrement du plan sous 0,985, pieds de l'aileron jusqu'à 33 cm (Web) et 42 cm (Godot) de la tôle froissée, valeurs de jeu sans source.
- **Cause des largeurs fausses.** Le dessin est 2,6 % trop large pour les 1720 mm officiels et avait été lu à l'échelle du profil. Chaque vue est maintenant redressée et ramenée aux cotes du constructeur.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py), bloc w2 seulement.**
  - Caisse : vitrage, malle et nez resserrés (`W2_E`, `W2_ZC`, `W2_YM`, `w2_cote`, `w2_vitre`, `w2_body`), élargisseurs (`W2_AILES`, `w2_flares`), bas de caisse, joints de porte plus fins et poignées inclinées avec la tôle.
  - Boucliers (`w2_plan`, `w2_fascia`), calandre plus étroite (`w2_calandre`), aileron abaissé de 4 à 5 cm et lame plus étroite (`w2_aileron`), lèvre de toit plus courte, rétroviseurs différents à gauche et à droite comme sur les photos.
  - Trou triangulaire à côté de la grille basse et maille qui traversait le bouclier : corrigés.
  - `SPEC` : `wva` et `tcr` règlent les roues des rendus seulement ; le jeu garde `track`.
- **Recouvrement, mesure redressée, avant → après.** Profil 0,964 → 0,985, dessus 0,973 → 0,990, face 0,960 → 0,968, dos 0,915 → 0,925. Le seuil de 0,985 est tenu de profil et de dessus, pas de face ni de dos : le dessin comparé à son propre miroir ne donne que 0,984 et 0,973. Détail des contradictions dans [guides/w2.md](guides/w2.md).
- **Pieds de l'aileron.**
  - [docs/index.html](docs/index.html) : `flexInit` (nouvelle, appelée par `supCalc`) et `anFlex` (nouvelle, appelée par `chApply`). [car_damage.gd](scripts/vehicle/car_damage.gd) : `_flex_init` (nouvelle, appelée par `_support`) et `_an_flex` (nouvelle, appelée par `_push`). La lame reste rigide, chaque point du bas suit le triangle de malle qui le porte.
  - `anTilt` et `_an_tilt` : angles comptés depuis la pose neuve. Défaut trouvé : avec des accroches dissymétriques, l'aileron pivotait d'environ 12° au premier choc.
  - Accroches prises aux deux bouts de chaque pied : l'une d'elles tombait hors de la malle dans Godot.
  - Essai abandonné : recul lu sur une grille de 15 cm, jusqu'à 16 cm d'écart sur le Web, les creux sont trop raides.
  - Seules les pièces de seuil supérieur à 900 passent par ce code, et w2 est la seule à en avoir.
- **Pont 3,27 → 3,46**, `TYPES.w2` et [vehicle_types.gd](scripts/data/vehicle_types.gd) : deux sources concordantes, 3,27 étant celui de la 2.5-16 et de l'Evolution I. Boîte et régime maximal confirmés. `tq` et `grip` restent à l'échelle du jeu, `cd` reste sans source.
- **Fichiers régénérés.** Paquets, .glb, métadonnées, silhouette, fiche et vignette de w2. Standard 50 032 triangles, xHigh 95 582, 68 groupes, `WHEELCLASH` 0.
- **Tests, tous en rendu logiciel.**
  - Aileron : 24 malles arrachées (12 par moteur, Low et xHigh, chocs et collisions), 0 aileron séparé, écart maximal 2,5 cm sur le Web et 1,2 cm dans Godot.
  - Coût de la flexion par choc : 0,5 à 0,8 ms sur le Web, 1,5 à 1,9 ms dans Godot. Préparation au chargement : 16 à 30 ms et 91 ms, une fois par modèle.
  - Six chocs dans les deux moteurs en Low et en xHigh, 24 captures regardées, sans erreur (avant la retouche de la grille basse).
  - Parcours réel : Web Fury Low et Nawak xHigh, Godot Fury Low, Nawak Low et Nawak xHigh. Ce dernier sans affichage : avec affichage, il a dépassé deux fois sa limite de temps après l'achat au garage. 0 à 60 km/h en 1,97 s en Fury dans les deux moteurs, 1,77 à 1,88 s en Nawak.
  - Godot : `cockpit_fit` (w2, e3, wg), `cockpit_match`, `fury_kits` (w2), `crush_box`, `wheel_damage` (Low). Import : 0 erreur au second passage ; le premier signale deux textures extraites du .glb encore absentes.
  - Paquets : 36 + 36 validés, 4 cas de chargement Web.
- **Fusion de `main` (`99e8d3f` : La Turinoise d1, La Fulgurante a6) dans la branche.**
  - Conflits d'ajouts parallèles : version de `main` gardée, entrées de w2 ajoutées (`FLUSH`, `ENGP`, `VNAME`, `CATS`, `TYPES`, étoiles, `DEFAULT_IDS`, les deux `index.json`, `vehicles_meta.gd`, compte de 38 véhicules dans [AGENTS.md](AGENTS.md) et [README.md](README.md)), ce journal. Paquets et .glb des autres véhicules identiques à ceux de `main`.
  - w2 réexportée avec le générateur fusionné : mêmes triangles en Standard et en xHigh, métadonnées identiques ; les fichiers déjà contrôlés sont gardés.
  - Refait sur l'état fusionné : syntaxe du script Web, paquets 38 + 38, 4 cas de chargement Web, import Godot sans erreur ; chocs avant et arrière en Low de w2, d1, a6 et wg dans les deux moteurs, 16 captures regardées, sans erreur ; aileron, 6 malles arrachées, 0 aileron séparé, 1,4 cm d'écart au plus ; parcours réel en Fury Low dans les deux moteurs, 0 à 60 km/h en 1,96 s (Web) et 1,97 s (Godot).
- **Fusion de `main` (`c024105` : voitures en lots, limite de poids) dans la branche.** Conflit dans ce journal seulement, les deux côtés gardés.
  - w2 dépassait la nouvelle limite : 50 032 triangles et 68 objets. Elle passe à 49 968 en Standard et 95 454 en xHigh, 55 objets, 21 matières. Forme inchangée.
  - [blend_cars.py](tools/blender/blend_cars.py), `export` : clé de fiche facultative `fusmat`, qui joint des matières voisines d'une même pièce. w2 seule l'utilise : les deux noirs (`dark`, `trim`) du bouclier, de l'échappement, des rétroviseurs, des pièces fixes et de l'habitacle, et le noir des pièces cachées (portes, passages de roue, coffre), qui prend la teinte voisine, un peu plus claire. Fond des sorties d'échappement : 16 côtés au lieu de 24.
  - `lots_web.js` sur w2 en Standard, xHigh et High Fury : 27 états, 26 sans écart, un avec 5 points isolés d'arrondi (Standard, « léger refait »), images identiques à l'œil.
  - Refait sur la version allégée : aileron, 8 malles arrachées, 0 aileron séparé, 1,3 cm d'écart au plus ; six chocs dans les deux moteurs en Low et en xHigh, captures regardées ; d1 et a6 en xHigh dans Godot, chocs avant et arrière ; `cockpit_fit`, `cockpit_match`, `fury_kits`, `wheel_damage`, `crush_box` ; paquets 38 + 38, 4 cas de chargement Web, import Godot sans erreur au second passage.
- **Fusion de `main` (`4b31d8c` : La Tornade ec) dans la branche.** Conflits d'ajouts parallèles, mêmes règles ; 39 véhicules. `wheel_clash` : la clé `checkw_extra` de `main` remplace le cas particulier de w2. w2 réexportée : mêmes triangles, paquets des autres identiques à ceux de `main`.
  - **Aileron de la boutique sur w2, défaut corrigé** : il se mêlait à celui du modèle. Il le remplace maintenant, comme sur ec : `KITSP` dans [docs/index.html](docs/index.html), `OWN_WING` dans [shop_kit.gd](scripts/vehicle/shop_kit.gd).
  - Sur le Web, la pièce de w2 est retirée après `supLate` (valeur 2 de `KITSP`) et non sautée à la construction (valeur 1, ec) : `V.sup` est commun au modèle, et une première w2 sans la pièce privait les suivantes de l'attache de leur aileron. Vérifié dans les deux ordres et dans les deux moteurs. ec garde son code.
  - Refait sur l'état fusionné : syntaxe du script Web, paquets 39 + 39, 4 cas de chargement Web, import Godot sans erreur ; `lots_web.js` sur w2 en Standard, 9 états sans écart ; aileron, 4 malles arrachées, 0 séparé, 1,2 cm au plus ; chocs avant et arrière de w2 et ec en Low dans les deux moteurs ; `cockpit_fit`, `cockpit_match`, `fury_kits` ; parcours réel en Fury Low dans les deux moteurs, 0 à 60 km/h en 1,96 s (Web) et 1,97 s (Godot).
- **Limites.** Non testés : iPhone, Safari, carte graphique réelle, images par seconde, rendu Mobile de Godot, multijoueur, arènes autres que le Stade. Face et dos sous 0,985. `cd` sans source.
- **Suite.** Fusion de la PR 126 dans `main`, demandée par le propriétaire.

## 22 décembre 2026 — Pionnier (dt) · Caisse, faces avant et arrière refaites sur plan coté, faux logos, contrôle en jeu des tôles et vitres

Claude Code · `claude/busy-shannon-ps3vud` · base [5f80591](https://github.com/aqmtsoudage/Destruction-Fury/commit/5f80591) · suite de la PR 52 (`dt`), même méthode que l'entrée « Rapace (x3) » · Web et Godot

- **Demande du propriétaire.** Reprendre la face arrière (les deux feux difformes) et la face avant (formes, emplacements, bosses), contrôler les profils et l'IoU, ajouter de faux logos, puis vérifier en jeu que tôles et vitres n'ont pas le défaut du Cayenne.
- **Avant.** Caisse lofée par stations et pièces posées dessus : bosses, feux déformés, aucun emblème, portière avant sans vitre (tôle pleine, ouverte par une exception dans l'habitacle). En jeu, panneaux redécoupés 12 mm au-dessus de la caisse, comme sur le Cayenne.
- **Sources.** Plan constructeur Dacia (P1310) https://www.dacia.co.uk/hybrid-and-electric-range/duster-suv/dimensions-and-modularity.html, d'où viennent aussi les cotes : L 4 343, l 1 813, H 1 656 avec barres, empattement 2 657, porte-à-faux 857 et 828, voies 1 574 et 1 547 mm. Photos Wikimedia Commons pour les détails : Corvettec6r (CC BY 4.0), © M 93 (CC BY-SA 3.0 de), Mihnea Lazăr (CC BY-SA 4.0), Trop86 (CC0). Ni plan ni photo dans le dépôt.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)** :
  - `EV_DT`, `DtSkin` (dérivée d'`EvSkin`), `dt_flanc`, `dt_face`, `dt_dos`, `dt_capot` : la caisse est une seule surface lisse, réglée sur les quatre vues du plan. Élargisseurs, bas de caisse, becquet, logement de plaque et bossage du capot sont du relief continu.
  - `DT_C`, `DT_ARC`, `DT_AR`, `DT_CAD`, `hullfix_dt` : phares, calandre, cadre gris, prises d'air, feux, vitres (portière avant comprise), montants et bas noirs découpés dans la tôle le long de leur contour.
  - `dt_x` réécrit, `dt_barre` nouvelle : phares et feux en Y, calandre à barrettes, nid d'abeille, antibrouillards, plaques, barres de toit, rétroviseurs, poignées, joints d'ouvrants. `hood_dt` et l'ancien `dt_x` retirés.
  - `dt_embleme` : faux logo inventé (une datcha entre deux paires de barrettes) sur la calandre ; lettrages « DATCHA » au hayon, « DUSTEUR » au hayon et sur les panneaux d'aile. Aucune marque réelle.
  - Fonctions communes : `ht_sens` (nouvelle, active si `sens` est vrai) oriente les facettes vers l'extérieur ; `ht_body` accepte `axe` (plis qui traversent l'axe sans pointe) ; `tg_nid` accepte ses dimensions en paramètres et tire deux rangées de plus. Aucun autre véhicule réexporté.
- **[docs/index.html](docs/index.html)** : `dt` ajouté à `FLUSH` (panneaux au ras de la caisse) et à `NOSPF` (pas d'autocollant sur le panneau d'aile) ; `CKPANE` retirée, la portière a maintenant sa vitre. **[car_damage.gd](scripts/vehicle/car_damage.gd)** : `dt` ajouté à `FLUSH`. **[car_cockpit.gd](scripts/vehicle/car_cockpit.gd)** : `PANE` retirée. Cotes du jeu, masse, moteur, transmission, points de vie et facteur 1,38 inchangés.
- **Poids** (.glb, avant → après) :

  | | Standard | xHigh |
  |---|---|---|
  | Triangles | 31 350 → 49 344 | 224 314 → 108 816 |
  | Objets | 63 → 53 | 63 → 53 |
  | Matières | 21 → 22 | 21 → 22 |
  | .glb | 1,36 → 2,05 Mo | 7,39 → 3,83 Mo |
  | Paquet web | 259 → 491 Ko | 1 422 → 1 023 Ko |

  `WHEELCLASH` 0 dans les deux qualités. Seul le bloc `dt` de `vehicles_meta.gd` change.
- **IoU des silhouettes** (paquets du jeu vus par les caméras retrouvées du plan ; antenne, barres et rétroviseurs exclus de face et de dos) :

  | | profil | face | arrière | dessus |
  |---|---|---|---|---|
  | avant | .8955 | .8933 | .8680 | .9774 |
  | après, Standard | .9921 | .9857 | .9917 | .9933 |
  | après, xHigh | .9922 | .9856 | .9916 | .9933 |

- **Défauts trouvés en jeu et corrigés.** Une grande partie du hayon n'était pas dessinée : facettes tournées vers l'intérieur, invisibles au rendu Blender qui montre les deux faces (`ht_sens`). Pointes sombres en étoile autour des poignées : l'occlusion par sommet s'étalait sur la portière, une couronne de tôle l'arrête. Éclats de peinture sous la ligne du pare-chocs arrière en xHigh.
- **Contrôle en jeu, web** (Chromium, OpenGL logiciel, Stade, sur `4b31d8c`) : en Standard, avant, arrière, deux flancs, vitres des deux côtés, phare, feu et coin arrière ; en xHigh, avant, arrière, vitres, phare et coin arrière. Bas des vitres nets, phares et feux entiers, joints continus, logos lisibles, 0 erreur de page. Chocs avant, latéral et arrière en Standard : pas de tôle devant les vitres ; vitres blanchies après un choc, comme sur `x3`.
- **Contrôle en jeu, Godot** (4.7, Compatibility, OpenGL logiciel, copie de travail aux textures de décor réduites, sur `4b31d8c`) : mêmes vues en Standard, avant, arrière, vitres et feu en xHigh, chocs avant, latéral et arrière en Standard. Sans défaut ni erreur de script.
- **Vues non refaites après la dernière retouche** (couronne des poignées, sans effet ailleurs) : flancs, chocs, avant et arrière en xHigh, fiches du menu.
- **Autres tests.** `lots_web.js ids=dt` : 9 états, 0 écart. `cockpit_fit.gd` : aucune tôle devant les vitres, deux qualités. `fury_kits.gd` : 0 échec, deux qualités. `test_dfv_packages.py` 39 + 39 validés, `test_web_vehicle_packages.js` 4 cas OK. Export refait avec le générateur de `5f80591` : géométrie identique (0,00 mm dans les deux qualités).
- **Fiches du menu** refaites : `docs/fiches/dt{,_v}.webp` et `assets/ui/fiches/dt{,_v}.res` ; planche regardée, menu non ouvert.
- **Guides.** [references-vehicules.md](tools/blender/prompts/references-vehicules.md) : ligne du Duster ajoutée. [vehicules.md](guides/agents/vehicules.md) : `dt` retiré des dépassements en xHigh.
- **Limites.**
  - Le plan montre la voiture chargée : hauteur avec barres 1,62 m au lieu de 1,656 m, caisse plus basse que sur les photos d'environ 2 cm à l'avant et 8 cm à l'arrière. Proportions du plan retenues, hauteur du jeu inchangée.
  - La face reste la vue la moins proche du plan (.986).
  - Icône de silhouette du menu et voitures du décor de parking : ancien dessin, non refaits.
  - Dans Godot, `dt` garde la jante commune : déjà le cas avant.
  - Chocs en xHigh, qualité Low, FPS, mémoire, appareil réel et rendu Godot Mobile non vérifiés.
- **Prochaine action.** Aucune prévue.

## 22 décembre 2026 — Galet (cp) · Caisse, faces avant et arrière refaites sur plan coté, faux logo, contrôle en jeu des tôles et vitres

Claude Code · `claude/determined-hopper-6macy4` · base [4b31d8c](https://github.com/aqmtsoudage/Destruction-Fury/commit/4b31d8c) · suite de la [PR 87](https://github.com/aqmtsoudage/Destruction-Fury/pull/87) (`cp`), même méthode que l'entrée « Rapace (x3) » · Web et Godot

- **Demande du propriétaire.** Reprendre la face arrière (les deux feux difformes) et la face avant (formes, emplacements, bosses), contrôler les profils et l'IoU, remplacer l'emblème par un faux logo, puis vérifier en jeu que tôles et vitres n'ont pas le défaut du Cayenne.
- **Avant.** Caisse lofée par stations et pièces posées dessus : bosses au capot, aux ailes et au bouclier, feux et phares plissés. Emblème à quatre anneaux trop proche d'une vraie marque. En jeu, `cp` absent de `FLUSH` : panneaux redécoupés 12 mm au-dessus de la caisse, comme sur le Cayenne.
- **Sources.** Plan https://www.dimensions.com/element/audi-tt-2009 ; cotes constructeur 4 178 × 1 842 × 1 352 mm, empattement 2 468 mm ; photos du web pour les détails. Ni plan ni photo dans le dépôt.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)** (aucun autre véhicule modifié : seuls `PLCC['cp']`, `cp_x` et la fiche `cp` de `SPEC0` changent parmi l'existant) :
  - `EV_CP`, `CP_SM`, `CP_EVEN`, `CP_FF`, `CP_FR`, `CP_BAS`, `cp_bas`, `cp_bosse`, `CpSkin` (dérivée d'`EvSkin`) : la caisse est une seule surface lisse tirée de courbes réglées sur les quatre vues du plan.
  - `CP_C`, `CP_AR`, `hullfix_cp`, `cp_creux` : phares, feux, calandre, prises d'air, fentes, creux de plaque, niches d'échappement, poignées, vitres et entourages découpés dans la tôle le long de leur contour.
  - `cp_x`, `cp_barres`, `cp_nid`, `cp_plaque` : phares à deux modules, feux à deux optiques, bandeau et recul, calandre quadrillée à jonc clair, nid d'abeille, antibrouillards, troisième feu, diffuseur, deux sorties, rétroviseurs, trappe à carburant.
  - `cp_galet` : emblème inventé, un galet ovale et trois ricochets, sur la calandre et le hayon. Remplace `cp_rings` (quatre anneaux, supprimé). Aucune marque réelle.
  - `cp_dessous` : dessous et parois noires cachées allégés, sans toucher à la silhouette. Une première version, plus forte, faisait perdre .0025 d'IoU de face : écartée.
  - Retirés : `cp_chain`, `cp_mirror`, et 50 courbes de `PLCC['cp']` que plus rien ne lit.
- **[docs/index.html](docs/index.html)**, **[car_damage.gd](scripts/vehicle/car_damage.gd)**, **[car_extras.gd](scripts/vehicle/car_extras.gd)** : `cp` ajouté à `FLUSH` (panneaux au ras de la caisse) et à `UBUP` / `UB_UP` (.2 : le châssis commun dépassait sous le bouclier avant ; affichage seulement). Cotes, masse, moteur, transmission, adhérence, points de vie inchangés.
- **Paquets `cp`** std et xHigh, deux .glb et bloc `cp` de `vehicles_meta.gd` régénérés. Triangles : Standard 43 634 → 49 800, xHigh 145 530 → 120 295 ; 54 objets, 24 matières (limites du guide respectées). `WHEELCLASH` 0 dans les deux qualités.
- **IoU des silhouettes** (ORTHO 400 px/m, Standard) :

  | | profil | face | arrière | dessus |
  |---|---|---|---|---|
  | avant | .9885 | .9803 | .9704 | .9953 |
  | après | .9919 | .9841 | .9745 | .9954 |

- **Lignes du plan** (800 px/m, 51 tracés, écart en mm). Standard : médiane 1,25, moyenne 2,42, 92,7 % sous 10 mm ; moyenne par pièce 3,13, 35 pièces sur 51 à 3 mm ou moins. xHigh : 1,25 / 2,40 / 92,7 %, moyenne par pièce 3,09. Avant : moyenne par pièce 4,05. Mesuré juste avant deux retouches sans effet sur les tracés (liseré du creux de plaque en couleur de caisse, 1 % de triangles en moins en Standard) ; l'IoU, lui, est celui des fichiers livrés.
- **Contrôle en jeu, web** (Chromium, OpenGL logiciel, Stade, base `4b31d8c`).
  - Fichiers livrés : avant, arrière, plaque, phare, feu, vitres et choc arrière en Standard ; avant, arrière, plaque et vitres en xHigh. Bas des vitres nets, optiques entières, joints continus, 0 erreur de page.
  - Versions précédentes de la journée, même caisse avant allègement ou avant la retouche du liseré : flanc, calandre, chocs avant et latéral en Standard ; phare, feu, calandre et choc avant en xHigh. Panneaux pliés et détachés, vitres brisées, pas de tôle devant les vitres.
- **Contrôle en jeu, Godot** (4.7, Compatibility, OpenGL logiciel, copie de travail aux textures de décor réduites à 512 px).
  - Fichiers livrés : avant, arrière et vitres en Standard, 0 `SCRIPT ERROR`.
  - Versions précédentes de la journée : phare, feu, chocs avant, arrière et latéral en Standard ; avant, arrière et feu en xHigh. Sans défaut.
- **Autres tests.** `tools/test_dfv_packages.py` 38 + 38 validés, `tools/test_web_vehicle_packages.js` 4 cas OK, `node --check` de la page OK. `tools/regression/lots_web.js` sur `cp` : 9 états sans écart en Standard et 9 en xHigh, rejoué avant la retouche du liseré.
- **Fiches du menu** refaites : `docs/fiches/cp{,_v}.webp` par `tools/blender/fiches.py`, `assets/ui/fiches/cp{,_v}.res` par `tools/gen_fiches.gd` ; planche regardée, menu non ouvert.
- **Seuils manqués.** IoU de face .9841 et arrière .9745 (objectif .985) : le plan se contredit entre ses vues (pneus avant plus larges de face que de dos, rétroviseurs à 1,013 m ou ,989, épaule à ,912 de dessus et ,895 de face). Contour des feux vu de dos environ 7 mm trop petit : le tracé de dos ne s'accorde ni au profil ni au dessus, qui sont suivis. Joint pare-chocs / aile avant à 10 mm de face, juste de profil. Rétroviseur de profil à 10 mm.
- **Limites.**
  - Dans Godot, `cp` garde la jante commune : déjà le cas avant.
  - FPS, mémoire, appareil réel, rendu Godot Mobile et qualité Low non vérifiés. Chocs en xHigh dans Godot non regardés.
- **Fusion de `main`** ([5f80591](https://github.com/aqmtsoudage/Destruction-Fury/commit/5f80591), La Baronne `w2`) : conflits sur la ligne `FLUSH` (web et Godot) et sur ce journal, les deux côtés gardés ; 39 véhicules.
  - Refait après fusion : paquets 39 + 39 validés, chargement web 4 cas OK, syntaxe de la page OK, avant, arrière et vitres regardés en jeu web Standard. Godot non rejoué après fusion.
  - `cp_dessous` parcourt maintenant points et arêtes dans un ordre fixe : le nombre de triangles variait de 4 d'une génération à l'autre. Les paquets livrés datent d'avant cette retouche ; une nouvelle génération donne 49 800 et 120 305 triangles, et seules des facettes noires des creux et du dessous, plus 6 triangles de peinture bas de face en xHigh, sont découpées autrement. L'ordre reste légèrement variable (4 triangles cachés sur 49 800).
- **Deuxième fusion de `main`** ([571c8f8](https://github.com/aqmtsoudage/Destruction-Fury/commit/571c8f8), Pionnier `dt`) : mêmes conflits (`FLUSH`, `UBUP`, journal), les deux côtés gardés.
  - `EvSkin`, dont dérive `CpSkin`, change dans cette révision : `cp` régénéré, seules des facettes noires cachées diffèrent, `WHEELCLASH` 0.
  - Paquets 39 + 39 validés, chargement web 4 cas OK, syntaxe de la page OK. Avant, arrière et vitres regardés en Standard : `cp` sur le web, `cp` et `dt` dans Godot, 0 `SCRIPT ERROR`.
- **Prochaine action.** Fusion dans `main` demandée par le propriétaire. Ensuite, contrôle sur appareil réel.

## 22 décembre 2026 — Le Facteur (u1) · Première fourgonnette et catégorie « Utilitaires »

Claude Code · `feat/utilitaires-kangoo-i` · base [99e8d3f](https://github.com/aqmtsoudage/Destruction-Fury/commit/99e8d3f) · Web et Godot

- **Demande du propriétaire.** Nouvelle catégorie Utilitaires, liste de travail `u1` à `u8` dans un guide, et premier véhicule : Renault Kangoo I phase 1, fourgonnette tôlée courte, France 2000, portes arrière battantes, 1.9 D. Jaune uni, sans marquage.
- **Avant.** Cinq catégories, aucun utilitaire. ID `u1` libre dans `main` et sur les branches distantes.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**, bloc `U1-BLOCK` : `U1Skin` (caisse), `U1Clad` (habillage bas), `U1Bump` (boucliers), `U1Ray` (rayons lancés depuis la boîte de la caisse, sans dépassement), `U1_C` (contours relevés sur plan et photos), `hullfix_u1`, `u1_x` (pièces), `rim_u1` (jante tôle). Entrées `SPEC0`, `GAME`, `RK`, `EXH`. Une ligne commune : `wheel` reconnaît le style `u1`.
- **[tools/blender/fiches.py](tools/blender/fiches.py)** : couleur d'origine de `u1` dans `PROPRE`. **[tools/dfv_package.py](tools/dfv_package.py)** : `u1` dans la liste.
- **[docs/index.html](docs/index.html)** : `TYPES`, `VNAME`, `CATS` (groupe `util`), `SIL`, `ENGP`, `FLUSH` ; onglets de l'écran Véhicule resserrés sous 410 et 320 px, le sixième débordait de quelques pixels en portrait.
- **Godot** : `vehicle_types.gd` (`REAL`, `NAMES`), `shop.gd` (`STATS`, `CATS`), `sound.gd` (`ENGP`), `silhouettes.gd`, `car_damage.gd` (`FLUSH`).
- **Faux logos (demande du propriétaire, « comme pour la Renault 5 »).** `u1_logos` : emblème au lance-pierre de la Frondeuse au bord du capot, « FACTEUR » en relief à liseré noir en bas du vantail droit. Aucune marque réelle, `t2_logos` (`s5`) inchangé.
- **Famille physique.** `cat` reste `car` et `shape` `wagon` : `util` n'existe que dans le catalogue. Les branches `truck` (châssis, roues jumelées, kits larges) et `car`/`suv` relues dans les deux jeux n'ont demandé aucun changement.
- **Fusions de `main`** (4b31d8c, La Tornade et voitures en lots ; 5f80591, La Baronne ; b1a6d4a, Pionnier et Galet) : les deux côtés gardés, 40 véhicules et 6 catégories. Poids ramené sous la limite commune : 50 841 triangles à 49 755 en Standard (144 983 en xHigh), 53 objets, 20 matières. `checkw_extra` ajouté à la fiche de `u1` : `WHEELCLASH` teste 82 objets au lieu de 5, 0 intersection dans les deux qualités.
- **Mesures du modèle.** IoU au-dessus de 0,36 m : profil 0,9947, face 0,9766 (0,9849 à la largeur officielle), dos 0,9843. Contours : 10 pièces sur 24 à 3 mm de moyenne ou moins, 94 % des points sous 10 mm. Cible par pièce non atteinte sur 14 pièces, détail dans [guides/u1.md](guides/u1.md).
- **Banc de conduite**, Web et Godot, même scénario que `g1`, `p9`, `pk`, `dt` et `ct` : tableau dans [guides/agents/utilitaires.md](guides/agents/utilitaires.md). `u1` tourne le plus court (2,19 m à 15 km/h contre 2,32 pour `g1`), accélère le moins (0-60 en 3,07 s contre 2,59) et perd plus de vie qu'une `g1` face au Hilouxe et au camion-citerne.
- **Pneus**, cylindre contre les pièces du .glb Standard, volant et débattement : rien au repos ; à fond de course, contacts cachés dans l'arche du même ordre que `g1`, moins que `p9`.
- **Essais sur les paquets définitifs.**
  - Paquets : 40 + 40 validés, quatre cas de chargement web. `lots_web ids=u1` : neuf états, 0 écart.
  - Godot sans affichage : import propre, `cockpit_fit`, `cockpit_match` (Standard Nawak, xHigh Fury), `fury_kits` 2 et 3, `crush_box` 0. Parties à huit voitures avec `u1` : Fury et Nawak au Parking (Standard) et au Skatepark (xHigh), modèle attendu à chaque fois ; `g1` en témoin léger sur les deux arènes.
  - Godot avec affichage logiciel : onglet Utilitaires, vitrine et garage Classique, Fury et Nawak montrent bien `u1`.
  - Web, chocs avant et arrière en Low avec les faux logos : aucun morceau d'emblème ni de lettrage ne reste en l'air (emblème non visible sur la tôle tombée).
  - Web, onglets de l'écran Véhicule entiers à 390 × 844 et 320 × 568.
  - Troisième fusion de `main` (b1a6d4a, Pionnier et Galet, `ht_body` modifié) : export de `u1` refait hors dépôt, mêmes groupes et mêmes comptes ; paquets, chargement web, import Godot et parties Nawak Parking / Fury xHigh Skatepark rejoués. Sens des faces du .glb : aire retournée inférieure à 0,001 m² sur 101.
- **Essais faits avant la pose des logos, non rejoués** : six chocs web Low et xHigh, six chocs Godot Low et xHigh, écrans web en quatre tailles, parties web Fury (Parking, Stade) et Nawak (Skatepark), vues poursuite et cockpit. 0 erreur.
- **Limites.** Rendu logiciel seulement : aucun FPS, aucune mémoire, aucun iPhone ni Mac Intel mesuré. Vue de dessus non mesurée. Portes arrière et porte coulissante solidaires de la caisse. Rapports de boîte, garde au sol et voies du fourgon non sourcés.
- **Prochaine action.** Relecture du propriétaire sur la PR brouillon, puis `u2`.


## 22 décembre 2026 — Couleur d'origine pour chaque véhicule

Claude Code · `claude/beautiful-darwin-3kydvx` · base [86648bf](https://github.com/aqmtsoudage/Destruction-Fury/commit/86648bf) · web et Godot · suite de l'entrée « La Turinoise (d1) » (clé `col`)

- **Demande du propriétaire.** « mets à jour pour chaque véhicule une couleur par défaut d'origine : pour la delta c'est le blanc, la golf gti c'est le rouge, la 205 c'est le noir/gris, etc. », vignettes de la liste comprises, puis pull request et fusion.
- **Avant.** Seuls `d1` et `u1` avaient leur couleur (`col`). Les 38 autres prenaient l'orange du mode (rose en Nawak) et leurs vignettes étaient toutes orange.
- **[docs/index.html](docs/index.html), `TYPES` et [scripts/data/vehicle_types.gd](scripts/data/vehicle_types.gd), `REAL`** : clé `col` sur les 40 véhicules, même valeur des deux côtés. Aucun autre code de jeu changé : le mécanisme de `d1` s'applique (couleur prise par défaut dans les trois modes, première pastille du garage, choix retenu par véhicule et par mode).
- **Effet sur les sauvegardes.** Une couleur choisie avant ce changement valait pour tous les véhicules d'un mode ; elle n'est plus reprise, chaque véhicule repart de sa couleur d'origine. Peintures achetées conservées. Motif, numéro et équipements inchangés. Les adversaires gardent leurs couleurs tirées au hasard.
- **Teintes retrouvées dans une source** : `gt` orange du lancement 2017, `ji` Kinetic Yellow, `rv` Giallo Auge, `rd` Pangea Green, `mk` Cactus Gray (4 portes de la présentation), `rc` Racing Yellow, `cy` Arctic Grey, `ra` Lunar Rock, `rm` Patriot Blue, `x3` Marina Bay Blue, `dt` Kaki Lichen, `tg` Bronx Gold, `mv` Grabber Blue, `sd` Plum Crazy, `ml` Obsidian Black, `rr` Belgravia Green, `ec` Pacifica Blue, `s5` Bleu Olympe (palette de la R5 Turbo de 1980, celle de la Turbo 2 non trouvée), `jp` Mojito!, `x4` beige de la version 2023, `p9` Graphite, `a6` blanc et noir, `ht` Deep Blue Pearl, `cp` Ice Silver, `wg` Rose Beige, `w2` bleu-noir DB 199 (source dans [w2.md](guides/w2.md)).
- **Teintes choisies sans source vérifiée** : `g1` rouge, `e3` rouge, `pk` rouge, `sp` bleu, `mu` rouge, `my` blanc, `bs` rouge et crème ; camions, livrés blancs ou à la couleur de l'exploitant : `tr` et `ct` blanc, `dp` bleu, `mx` rouge, `tw` jaune.
- **Valeurs hexadécimales estimées** : les codes de peinture des constructeurs ne donnent pas de valeur écran. Aucune n'est étalonnée.
- **[tools/blender/fiches.py](tools/blender/fiches.py)** : la peinture des fiches est lue dans `TYPES` (`origine`), la table `PROPRE` disparaît. Variable `VUES` : avec `av,ar,pav,par`, `pack` garde les vues grises de la planche en place (seconde compression : 46,9 à 48,8 dB sur `g1`, `tr`, `cp`).
- **`docs/fiches/*.webp` et `assets/ui/fiches/*.res`** : planches et vignettes refaites avec Blender 5.3.1 pour les 38 véhicules hors `d1` et `u1`, déjà dans leur couleur. `cp` et `dt` : leurs modèles refaits dans `main` le même jour.
- **[tools/regression/paint_check.py](tools/regression/paint_check.py), `palette`** : contrôle que chaque véhicule a sa `col`, la même des deux côtés, ni premium ni déjà gratuite.
- **Guides** : [vehicules.md](guides/agents/vehicules.md) (clé `col` obligatoire pour un nouveau véhicule), [a6.md](guides/a6.md), [e3.md](guides/e3.md).
- **Validation.**
  - Page web chargée dans Chromium : 729 contrôles sur 40 véhicules et 3 modes (couleur par défaut, première pastille, livrée appliquée, choix retenu par véhicule), 0 échec, 0 erreur de page. Écran Véhicule regardé pour `g1`, `w2`, `cp`, `u1`.
  - Godot sans affichage : 360 contrôles (couleur, personnalisation, livrée), 0 échec. Écran Véhicule regardé en OpenGL logiciel, onglets Classics et Utilitaires : vignettes dans leurs couleurs, 0 `SCRIPT ERROR`.
  - `paint_check.py palette` : aucune erreur, 40 couleurs. `col` identiques entre `TYPES` et `REAL`. Syntaxe de la page OK.
  - Vignettes des 40 véhicules regardées sur une planche ; planches `cp` et `dt` regardées en grand.
- **Non vérifié.** Aucun appareil réel (iPhone, PC). Vitrine 3D de Godot vue avec `x4` seulement.
- **État Git.** Pull request vers `main`, fusion demandée par le propriétaire.
- **Prochaine action.** Portage des optimisations de la PR 185 dans Godot, sujet séparé.

## 22 décembre 2026 — Le Bricoleur (u2) · Deuxième fourgonnette de la catégorie « Utilitaires »

Claude Code · `feat/utilitaires-berlingo-i` · base [7957751](https://github.com/aqmtsoudage/Destruction-Fury/commit/7957751) · Web et Godot · suite de l'entrée « Le Facteur (u1) »

- **Demande du propriétaire.** Citroën Berlingo I phase 1, fourgonnette tôlée courte, France 2001, 2.0 HDi, traction, blanc cassé à pare-chocs noirs ; profil polyvalent, alternative au Kangoo et non amélioration systématique ; faux logo.
- **Avant.** `u2` réservé dans le guide Utilitaires, libre dans `main` et sur les branches distantes. Travail commencé sur `b1a6d4a`, avant l'arrivée de `u1` ; resynchronisé sur `main` après la fusion de la PR 188, sans recréer le groupe `util`.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**, bloc `U2-BLOCK` : `U2Base`, `U2Skin` (caisse), `U2Bump` (boucliers), `U2_C` (contours), `hullfix_u2`, `u2_x` (pièces), `u2_logos`, `u2_cabine`, `rim_u2` (jante). Entrées `SPEC0`, `GAME`, `RK`, `EXH`. Une ligne commune : `wheel` reconnaît le style `u2`. Aucune ligne existante modifiée.
- **[docs/index.html](docs/index.html)** : `TYPES`, `VNAME`, `CATS`, `SIL`, `ENGP`, `FLUSH`. **Godot** : `vehicle_types.gd` (`REAL`, `NAMES`), `shop.gd` (`STATS`, `CATS`), `sound.gd` (`ENGP`), `silhouettes.gd`, `car_damage.gd` (`FLUSH`). **[tools/dfv_package.py](tools/dfv_package.py)** : `u2` dans la liste.
- **Paquets `u2`** : DFV et .glb en Standard et xHigh, bloc `u2` de `vehicles_meta.gd`, jante, fiche et vignette. Aucun autre paquet modifié. Standard 48 081 triangles, xHigh 144 401 ; 54 objets, 23 matières ; `WHEELCLASH` 0 sur 97 objets dans les deux qualités.
- **Sources et choix de version** : [guides/u2.md](guides/u2.md). Motorisation et caisse confirmées par une fiche de 2000 à 2002 ; 1 186 kg à vide. Pas de porte coulissante : elle n'existait qu'en option sur ce fourgon.
- **Faux logo.** Rondelle de citron sur la calandre, « CITRON PRESSÉ » et « BRICOLEUR ». Aucune marque réelle.
- **Mesures du modèle.** IoU : dessus 0,9856, profil 0,9837, dos 0,9603, face 0,9500. **Cible de 0,985 atteinte seulement de dessus** : le plan est 3,4 % trop haut et ses vues de face et de dos ne concordent entre elles qu'à 0,9640. Contours : phare, feu, bandeau et trappe dans la cible ; vitre de porte (3,7 mm de moyenne), lunette (3,5) et pare-brise (6,3) hors cible.
- **Banc de conduite**, web : 0-60 en 2,92 s (`u1` 3,08, `g1` 2,60), rayon à 15 km/h 2,52 m (`u1` 2,17, `g1` 2,28), chocs de face un peu mieux encaissés que `u1`. Même classement dans Godot. Tableau complet dans la fiche.
- **Essais sur l'intégration définitive.**
  - Paquets : 41 + 41 validés, quatre cas de chargement web. `paint_check.py palette` : couleur d'origine de `u2` identique des deux côtés.
  - Godot sans affichage : import sans `SCRIPT ERROR`, `cockpit_fit`, `cockpit_match` (Standard Nawak, xHigh Fury), `fury_kits` 2 et 3, `crush_box` 0. Parties à huit voitures de 20 s : Fury et Nawak au Parking et à la Casse auto (Standard), au Skatepark (xHigh), modèle attendu à chaque fois ; `g1` en témoin léger.
  - Godot avec affichage logiciel : onglet Utilitaires, vitrine, fiche et garage Classique, Fury et Nawak.
  - Web : écran Véhicule, fiche et garage en 1280 × 720 et 390 × 844 ; vues de poursuite et de cockpit ; parties Fury et Nawak au Parking, Fury à la Casse auto (Standard), Nawak au Skatepark (xHigh). Paquet `u2` de la bonne qualité chargé, 0 erreur de page.
  - Sens des faces des deux .glb : aire retournée inférieure à 0,001 m² sur 101.
  - Pneus contre la caisse : aucun contact jusqu'à 40° de braquage.
  - Export refait dans les deux qualités avec le générateur commité : mêmes points, à 0,00 mm ; seul l'ordre des sommets varie d'un export à l'autre.
- **Essais faits juste avant la resynchronisation, avec les mêmes paquets, non rejoués** : six chocs en Low et xHigh sur les deux jeux, `lots_web ids=u2` (neuf états, 0 écart), Skatepark web (parcours 24 points sur 24, 21 épreuves sur 21, comme `g1`), `crush_box` 3.
- **À savoir pour les bancs.** L'arène 5 est la Casse auto, le Parking est la 6. Dans Godot, `no_save` empêche la vitrine du menu de suivre la sélection. Une seule partie ne prouve rien : `u2` a été éliminé en 9 s dans un essai plein gaz, puis a gardé 58 points de vie en moyenne sur 24 parties (46 pour `g1`, 44 pour `u1`, erreur d'environ 6).
- **Limites.** Rendu logiciel seulement : aucun FPS, aucune mémoire, aucun iPhone ni Mac Intel mesuré. Portes arrière solidaires de la caisse. Teinte, garde au sol et hauteur du centre de gravité estimées.
- **État Git.** Pull request en brouillon vers `main`, non fusionnée.
- **Prochaine action.** Relecture du propriétaire.

## 22 décembre 2026 — Le Combi (u3) · Fourgon tôlé à moteur arrière, fourgon de la catégorie Utilitaires

Claude Code · `feat/utilitaires-transporter-t3` · base [7957751](https://github.com/aqmtsoudage/Destruction-Fury/commit/7957751) (`main`, resynchronisé quatre fois en cours de route) · Web et Godot · suite de l'entrée « Le Facteur (u1) »

- **Demande du propriétaire.** Volkswagen Transporter T3 fourgon tôlé européen de 1988, 2,1 litres à plat, propulsion, surnom Le Combi, catégorie Utilitaires. Complément : le même faux logo que la Golf.
- **Avant.** Aucun véhicule `u3`, identifiant libre dans `main` et toutes les branches. Modélisé et essayé hors catalogue tant que `u1` n'était pas sur `main`, puis intégré au groupe `util` existant.
- **Sources.** Cotes, moteur, boîte, plans et incertitudes dans [guides/u3.md](guides/u3.md). Photos et plans hors du dépôt.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)** :
  - Bloc `U3-BLOCK` : `U3Skin` (caisse en une surface continue, plis et raccords d'angle), `U3Bump` (pare-chocs), `hullfix_u3` (vitres, grilles, optiques, ouïes, rail et poignées découpés dans la tôle), `u3_x` (pièces sur contours mesurés), `u3_cabin` (sièges, planche, doublure), `u3_seam` et `u3_dn` (joints), `u3_badge` (emblème de `g1`), `rim_u3` (jante tôle à vingt trous). Fiche `SPEC0` propre, `rim_u3` dans `wheel`.
  - Deux clés facultatives lues par le code commun, présentes dans la seule fiche `u3` : `moteur` (position du moteur arrière, pas de capot avant dans les métadonnées) et `dinh0` (bas de l'intérieur de porte, qui traversait sinon le passage de roue).
- **Catalogue.** [docs/index.html](docs/index.html) : `TYPES`, `VNAME`, `CATS`, `SIL`, `ENGP`, `ENGL`, `FLUSH`. Godot : `vehicle_types.gd` (`REAL`, `NAMES`), `shop.gd` (`STATS`, `CATS`), `sound.gd` (`ENGP`), `silhouettes.gd`, `car_damage.gd` (`FLUSH`), bloc `u3` de `vehicles_meta.gd` généré. `tools/dfv_package.py` et les deux index : `u3`. Aucune règle commune ni aucun autre véhicule modifié.
- **Famille physique.** `cat` passe de `suv` (essais d'avant l'intégration) à `car`, comme le demande [Utilitaires](guides/agents/utilitaires.md). La recherche des tests `cat` des deux jeux montre une seule différence entre les deux : l'habitacle, rejoué (les livrées filtrées par famille ne concernent que `truck`).
- **Fichiers ajoutés.** `docs/veh/{std,xq}/u3.dfv.gz` (461 245 et 1 234 913 octets), `assets/vehicles/{,xq/}u3.glb` (2 236 472 et 5 259 012 octets), `rim_u3.jpg` (deux dossiers), fiches `u3` et `u3_v` (Web et Godot), [guides/u3.md](guides/u3.md), [planche](guides/vehicules/u3.jpg). Tableau de [Utilitaires](guides/agents/utilitaires.md) complété.
- **Poids.** Standard 49 147 triangles, 53 objets, 23 matières ; xHigh 145 183, 54 et 24. `WHEELCLASH` 0 dans les deux qualités, 130 objets testés (`checkw_extra`).
- **Fidélité.** IoU profil 0,993 et dessus 0,992 sur le dessin coté ; dos 0,984 et face 0,978 sur photos recalées, sans plan orthographique exploitable. Contour du profil : médiane 4,0 mm, moyenne 4,4, P90 10,2. Pièces sur photos : médiane 4,4 à 8,7 mm. **Cibles de 2, 3 et 10 mm non atteintes.** Largeur du modèle 1 843 mm pour 1 845 officiels ; les photos donnaient 1,5 % de plus, la cote a été gardée.
- **Autres véhicules.** `rc` et `ec` exportés en Standard avec le générateur de 7957751 et avec celui-ci : mêmes comptes, mêmes métadonnées, mêmes tailles. Les octets diffèrent autant entre deux exports successifs du générateur de `main` (ordre des sommets non fixe). Fonctions communes modifiées : `wheel`, `hid_parts`, `SPEC0`, `export`, par les seules lignes décrites ci-dessus.
- **Pneus** (boîtier du pneu contre toutes les pièces du GLB) : aucun contact à 0 et 18° ni à 5 cm de débattement. À 36°, 29 mm dans le fond de passage de roue, 61 mm au braquage maximal du jeu (51°) ; `g1`, `s5`, `w2` et `wg` donnent 48 à 61 mm dès 36 à 42°.
- **Essais avant l'intégration**, dans une copie où `u3` était raccordé, dernières retouches (doublure, intérieur de porte) non comprises pour une partie d'entre eux ; rendu logiciel (SwiftShader, llvmpipe) :
  - Web : onglet, fiche, sélection, Fury Low au Stade et Nawak xHigh au Parking, cockpit ; paquet `u3` de la bonne qualité demandé, 0 erreur, 0 fichier manquant. Six chocs en Low et en xHigh. `lots_web.js` : 9 états par qualité, 0 écart.
  - Godot : `fury_match` (Fury et Nawak, Low et xHigh), `cockpit_fit`, `cockpit_match`, `fury_kits` (High et xHigh), `wheel_damage` et `crush_box` (Low), six chocs en Low et en xHigh.
  - Conduite, banc identique pour `u3`, `g1`, `p9`, `wg`, `pk`, `tr`, `bs`, `s5` : 0–60 en 2,68 s (Godot) et 2,66 s (Web), pointe 173 km/h, dérive 17 à 19° contre 2° pour `g1`, choc avant 8,6 à 9,2 PV. Tableau dans le guide.
  - Skatepark : 21 essais sur 21 sans tonneau dans les deux moteurs, comme `g1` ; parcours Godot 24 points sur 24, sauts à 24 et 40 m/s sans dégât notable. Le banc de saut Web n'a pas fait décoller `u3`, ni `g1` sous 40 m/s : sauts Web non validés.
  - Parking : traversée d'îlot, abri et épave dans le jeu Web, traversée et partie dans Godot, `g1` pour témoin.
- **Défauts trouvés en jeu et corrigés.** Reflets accrochés sous le pli du hayon. Doublure du compartiment qui perçait en cadre noir un flanc ou un toit enfoncé (Godot xHigh). Intérieur de porte dans le passage de roue.
- **Numéro de course.** Posé par défaut sur la portière, il était coupé par le passage de roue. `doorn` (clé existante) le place derrière la porte ; regardé en Low sur le Web et dans Godot. Géométrie non touchée : mêmes comptes et mêmes tailles de GLB.
- **Essais avec `u3` au catalogue**, paquets définitifs au déplacement du numéro près ; rejoués après lui : paquets, chargement Web, import, Fury Low Web, Fury Low et Nawak xHigh Godot, `cockpit_match` Low.
  - Paquets 41 + 41 validés, 4 cas de chargement Web, syntaxe de la page, import Godot sans erreur. `paint_check.py palette` : aucune erreur sur la couleur d'origine de `u3` ; le script sort en échec parce qu'il attend de nouvelles peintures, hors sujet ici.
  - Web : onglet Utilitaires, fiche, sélection, Fury Low au Stade (rejoué après le déplacement du numéro) et Nawak xHigh au Parking (avant) ; paquet `u3` de la bonne qualité demandé, 0 erreur, 0 fichier manquant. Cockpit regardé en Low.
  - Godot : `fury_match` (Fury et Nawak, Low et xHigh), `cockpit_fit`, `cockpit_match` (Low Fury Stade, High Nawak Parking, xHigh Fury City), `fury_kits` (High et xHigh), `wheel_damage` Low, `crush_box` Low et xHigh : tous OK. Six chocs Low regardés. Écran Véhicule (Low) et fiche regardés : onglet, vignette et modèle 3D sont bien ceux de `u3`.
  - Banc de la famille Utilitaires : `u3` ajouté au tableau. 0-60 en 2,66 s contre 3,07 pour `u1`, 0-30 en 0,97 s contre 1,26 ; choc de face contre `g1` 17,2 % contre 20,9 ; tourne moins court (2,41 m contre 2,19) et décroche de l'arrière à 45 km/h volant à fond.
- **Fusion de `main`** ([8640e80](https://github.com/aqmtsoudage/Destruction-Fury/commit/8640e80), Le Bricoleur `u2`) : conflits sur les listes du catalogue, les index, le tableau Utilitaires, `vehicles_meta.gd` et ce journal ; les deux côtés gardés, métadonnées de `u3` régénérées à l'identique, 42 véhicules. Rejoué : paquets 42 + 42, quatre cas de chargement Web, syntaxe de la page, import Godot, partie Godot Low avec `u3` (Fury) et `u2` (Nawak), sélection et partie Web Low avec `u3`.
- **Limites.** Non testés : iPhone, Safari, Mac Intel, carte graphique réelle, images par seconde, rendu Mobile de Godot, multijoueur, autres arènes. Dans Godot, la partie Nawak a été conduite sur le banc sans le bonus de puissance du mode. Pas de source fiable pour le 0 à 100 km/h ni le Cx : `cd` calé au banc. Charge avant statique 54 % dans le jeu, environ 50 % en réalité.
- **Entrée de reprise.** Mission : `u3` jouable dans « Utilitaires », faite. État Git : branche `feat/utilitaires-transporter-t3`, [PR 190](https://github.com/aqmtsoudage/Destruction-Fury/pull/190), fusion dans `main` demandée par le propriétaire. Prochaine action : contrôle sur appareil réel.

## 22 décembre 2026 — Godot · Voitures en lots, version de loin, résolution automatique, compteur caché

Claude Code · `claude/beautiful-darwin-3kydvx` · base [7957751](https://github.com/aqmtsoudage/Destruction-Fury/commit/7957751) · portage de l'entrée « Web · Voitures en lots » ([PR 185](https://github.com/aqmtsoudage/Destruction-Fury/pull/185)) · Godot uniquement

- **Demande du propriétaire.** « porte les optimisations sur Godot », après la fusion des couleurs d'origine.
- **Avant.** Chaque pièce de voiture était un dessin, roues et épaves comprises. Les maillages refaits au chargement (caisse, caisson, trains roulants) n'avaient aucune version de loin. La résolution automatique suivait une moyenne : un à-coup isolé la faisait baisser, et elle restait basse même sans gain. Pas de compteur.
- **[scripts/vehicle/car_lot.gd](scripts/vehicle/car_lot.gd)** (nouveau, `CarLot`) : pièces réunies en cinq sortes de dessins (pièces, pièces peintes, logements de phares vides, pièces nées des chocs, roues). Le nœud de chaque pièce reste en place et seul son dessin est masqué ; matrice, pli, matière et ombre sont lus dans un tableau par le shader. Différence voulue avec le web : aucun maillage n'est refait quand une pièce change, sauf les deux petits lots nés des chocs, réunis après 1,2 s de calme.
  - Surveillance : à chaque image les pièces en mouvement et quatre autres à tour de rôle ; toutes à l'image d'un choc. Un premier essai revoyait toutes les pièces pendant une demi-seconde : une pièce qui se balance gardait la voiture entière sous surveillance (62 % du temps), 2,0 ms par image pour huit voitures contre 0,5 à 0,6 ms maintenant.
  - Vue cockpit et vitrine du garage : chaque pièce se dessine elle-même, comme avant.
- **[scripts/vehicle/car_lod.gd](scripts/vehicle/car_lod.gd)** (nouveau, `CarLod.levels`) : cases de 3 puis 7 cm comme sur le web, données au moteur comme niveaux de détail. Utilisé par les lots, `_type_data` et `_fine` (`car_damage.gd`), `_build` (`car_corners.gd`).
- **Shaders.** Corps communs [car_part.gdshaderinc](shaders/car_part.gdshaderinc) et [car_socket.gdshaderinc](shaders/car_socket.gdshaderinc), lus par la version d'une pièce et par celle d'un lot ([car_lot.gdshader](shaders/car_lot.gdshader), [car_socket_lot.gdshader](shaders/car_socket_lot.gdshader)). `car_paint.gdshader` : tableau `lp`, passe d'ombre `ombre`. `car_fold.gdshaderinc` : `fold_vertex` reçoit le pli en paramètre. Tous préchauffés (`warmup.gd`).
- **`car_damage.gd`** : `lot_mat` (matière commune, mêmes bosses et brûlures), `_push`, `_shadow_on` et `on_tire` préviennent le lot. **`main.gd`** : `CarLot.attach` dans `_spawn_cars` et `_spawn_net`. Dégâts, physique et équilibre inchangés.
- **[scripts/core/render_adapt.gd](scripts/core/render_adapt.gd)** : règle du web (`RenderAdapt.step`) ; `Quality.adapt` supprimée, `Quality.dpr_max` ajoutée. Toujours coupée au tactile.
- **[scripts/ui/fps_counter.gd](scripts/ui/fps_counter.gd)** (nouveau) : cinq appuis en 3 s sur le titre « Paramètres » (`main_menu.gd`, `_settings`), choix gardé (préférence `fps`).
- **[tools/regression/lots.gd](tools/regression/lots.gd)** et `lots.tscn` (nouveaux) : même image avec et sans lots, voiture neuve, feux vifs, sous le choc, abîmée, épave.
- **Guides** : [performances.md](guides/agents/performances.md), [architecture.md](guides/agents/architecture.md), [vehicules.md](guides/agents/vehicules.md).
- **Mesures avant/après.** Stade, Standard, OpenGL logiciel, mêmes huit voitures (`ht w2 wg d1 ht bs tr sp`) à la même place, détail réglé comme en 1080p, ombres comprises, voitures seules :

  | | 14 m | 30 m | 60 m |
  |---|---|---|---|
  | Neuves, dessins | 607 → 94 | 516 → 87 | 423 → 71 |
  | Épaves, dessins | 538 → 271 | 489 → 255 | 408 → 234 |
  | Neuves, triangles | 1 187 → 1 256 k | 1 148 → 1 237 k | 971 → 726 k |
  | Épaves, triangles | 1 109 → 1 304 k | 1 077 → 1 299 k | 903 → 787 k |

  De près, les triangles montent de 6 à 21 % : une pièce partie ou cachée reste dans le maillage commun, réduite à un point, et les petites pièces perdent leurs propres versions simplifiées. Images avant et après regardées côte à côte à 14 et 30 m : pas de différence visible.
- **Images avec et sans lots** (`lots.gd`, OpenGL logiciel, deux vues, écart au-delà de 24 sur 255 et de 3 points) :
  - 40 véhicules en Standard Classique, quatre stades : 156 stades sur 160 sans écart. Les quatre autres sont `tr` (13 à 26 points, surfaces superposées du marchepied, même profondeur, ordre de dessin différent).
  - Sept véhicules en xHigh Fury (`tr` : même écart), sept en Low Nawak, quatre en High de nuit : le reste sans écart. Rendu Mobile (Vulkan logiciel, une vue) : `ht`, `sd`, `u1`, `w2` en Standard et `rc` en High Fury sans écart, `tr` 16 à 19 points.
  - **Défaut trouvé en match et corrigé** : un gyrophare (`car_extras.gd`, `Flash`) restait éteint dans son lot, qui ne relisait que les feux stop. Le banc, en pause, ne pouvait pas le voir. `_send` relit maintenant l'éclat de toute matière lumineuse réunie (`_lamps`), et le banc a un stade « feux » : `g1` 62 et 90 points avant, 0 après ; 40 véhicules repassés, seul `tr` garde son écart habituel.
  - Vrais matchs (Casse auto Classique, Dôme Fury, City Nawak) : 13 à 300 points sur 130 000, le long des contours lointains. Niveau de détail coupé (Casse auto et Dôme) : 0 à 1 point. L'écart vient donc de la version de loin.
- **Coût.** 0,5 ms par image en médiane pour huit voitures, 1,0 ms pour 95 % des images, 5,3 ms au pire (2 400 images d'un vrai match, processeur de la machine de test). Réunion après un choc : 0,3 ms, 1 ms au plus. Pièces vues en retard : 21 contrôles sur 67 000, de quelques centimètres et quelques images. Préparation d'un match : 16,9 → 17,6 s.
- **Autres tests.** `roof_crush`, `fury_match` (Fury et Nawak), `cockpit_fit`, `cockpit_match`, `wheel_damage`, `crush_box`, `fury_kits` (40 véhicules), `light_wires`, `look_touch`, `vehicle_lod` : OK, aucune erreur de script. Match à deux processus en local, hôte et client, 20 s : lots des deux côtés, présence d'une pièce lue en retard 0 fois chez l'hôte et 2 chez le client, sur 83 000 contrôles chacun. Résolution automatique : durées simulées sur six machines. Compteur : quatre appuis ne font rien, le cinquième l'affiche, cinq de plus le cachent. Douze voitures en Low : 178 objets à paramètres par instance contre 144, sans saturation.
- **Limites.**
  - Aucune mesure sur une vraie carte graphique : le gain en images par seconde reste à lire avec le compteur.
  - `tr` : ses surfaces superposées sont à séparer dans le modèle.
  - Export Web de Godot, Windows et macOS non refaits. Multijoueur non joué entre deux machines.
- **Fusion de `main`** ([8640e80](https://github.com/aqmtsoudage/Destruction-Fury/commit/8640e80), Le Bricoleur `u2`) : conflit dans ce journal seulement, les deux entrées gardées. `u2` passé au banc en Standard Classique, xHigh Fury et Low Nawak : 15 stades sans écart.
- **Seconde fusion de `main`** ([628d563](https://github.com/aqmtsoudage/Destruction-Fury/commit/628d563), Le Combi `u3`) : conflit dans ce journal seulement, les deux entrées gardées. `u3` passé au même banc : 15 stades sans écart.
- **Passation.** Mission : portage Godot terminé, Web non modifié. État Git : pull request vers `main`, fusion demandée par le propriétaire. Point à ne pas refaire : revoir toutes les pièces à chaque image après un choc (trop cher), voir plus haut. Prochaine action : lire le compteur sur un PC, même match et même qualité, avant puis après cette branche.

## 22 décembre 2026 — Marmotte (ra) · Caisse, faces avant et arrière refaites sur plan coté, faux logos, contrôle en jeu des tôles et vitres

Claude Code · `claude/gallant-lovelace-9xafkx` · base `08b910e` (`main`) · web et Godot · suite de l'ajout de `ra` (PR 90)

- **Demande du propriétaire.** Face arrière (deux feux difformes), face avant (formes, emplacements, bosses), profils conformes au plan, faux logos ; puis vérifier que tôles et vitres ne buguent pas en jeu comme sur la Cayenne.
- **Avant.** Caisse en sections lissées : bosses autour des phares, feux et boucliers, optiques ondulées, pas d'emblème.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**
  - Bloc `RA-SKIN-BEGIN` … `RA-SKIN-END` (nouveau, remplace l'ancien `ra_x`) : `RaSkin` (hérite de `EvSkin`), caisse en surface continue réglée par moindres carrés sur le plan ; `RaGrid`, `ra_rel` : reliefs (moulures d'arche, bas de porte, tour de calandre, marche et pli sous le phare, creux de plaque, bord des feux) ; `RA_C` : contours du plan ; `hullfix_ra`, `ra_x` : vitres, noirs, ouvertures et pièces ; `ra_embleme` : emblème maison (ovale et deux fuseaux, sans lettre), un sur la calandre (groupe `grille`), un sur le hayon.
  - `RaSkin.ferme`, `RaSkin.bouche` : maillage refermé et sans croisement avant les découpes ; sinon une arche ou un feu pouvait rester bouché.
  - `ht_body` (partagé avec `mu`, `my`) : appelle `ferme` si la surface l'a ; ouvertures marquées `z` tracées dans la tôle, sans opération booléenne. `ev_zones` : ignore un sommet déjà supprimé.
  - Fiche `ra` : joints de portes utilisés par le jeu calés sur les joints dessinés ; `EXH` : fumée au bout de l'échappement droit.
- **[docs/index.html](docs/index.html) (`FLUSH`), [scripts/vehicle/car_damage.gd](scripts/vehicle/car_damage.gd) (`FLUSH`)** : `ra` ajouté. Sans cela, le jeu pose capot, portes et ailes 12 mm au-dessus de la caisse et la tôle passe devant le verre et les optiques : c'est le défaut vu sur la Cayenne.
- **Sorties** : `docs/veh/{std,xq}/ra.dfv.gz`, `assets/vehicles/ra.glb`, `assets/vehicles/xq/ra.glb`, bloc `ra` de `vehicles_meta.gd`, fiches web et Godot. Standard 77 953 → 58 807 triangles, xHigh 341 688 → 124 655 ; paquet xHigh 2,2 → 1,1 Mo. Équilibrage inchangé.
- **Sources.** Géométrie : plan coté dimensions.com (RAV4 XA50). Cotes : fiches techniques Toyota Europe. Détail des optiques et des plis : photos Wikimedia Commons (Ethan Llamas, MercurySable99, vues avant et arrière des versions Excel et G ; CC BY-SA 4.0). Ni plan ni photo dans le dépôt.
- **Mesures** (800 px/m, Standard).

  | IoU | profil | face | arrière | dessus |
  |---|---|---|---|---|
  | avant → après | .9836 → .9907 | .9870 → .9935 | .9865 → .9927 | .9909 → .9924 |

  - 41 courbes intérieures : médiane des médianes 1,25 mm, médiane des moyennes 3,2 mm ; 34 sur 41 sous 10 mm de moyenne. Vitres latérales, custode, contour vitré, lunette, barres de calandre, prise basse, hayon : 1 mm au plus en moyenne. Phare 3,2 mm, capot 3,0 mm, antibrouillard 4,9 mm.
  - Au-dessus de 10 mm de moyenne : bas noir avant 45, garniture arrière 38, moulures d'arche 27 et 19, joints de porte 22 et 13, feu vu de dos 11. Médiane de 0 à 4 mm sauf le bas noir avant (40) : l'écart vient surtout de la mesure (contours du plan fermés par une corde, noirs fusionnés, joints cachés sous le noir).
- **Écarts réels restants.** Haut du boîtier de feu 39 mm (local), custode 27 mm (local), coin bas de lunette 21 mm, coin de bouclier arrière 20 mm. Le plan se contredit entre ses vues : voie 1,537 m contre 1,610/1,640 officiels, demi-largeur arrière 0,905 contre 0,927 m, dessous de caisse 0,28 à 0,31 contre 0,244 m. Emblèmes, plaques, essuie-glaces et embouts n'y figurent pas.
- **Tests.**
  - Moteur web (Chromium, rendu logiciel), paquets définitifs, Standard et xHigh, neuf puis quatre chocs : trois-quarts, flancs, face, dos, gros plans phare, feu et vitres. 0 erreur de page ; ni tôle devant le verre, ni optique recouverte, ni panneau décalé.
  - Défauts trouvés en jeu et corrigés : pli bosselé entre calandre et antibrouillard (relief inversé par rapport aux photos, maillage qui ne suivait pas l'arête) ; plaque blanche qui passait sous son cadre après un choc.
  - Godot 4.7 stable officiel (SHA-512 vérifiée), copie du projet hors dépôt, six vues ajoutées à `damage_test.gd`, Compatibility, OpenGL logiciel : `--import` puis captures Standard et xHigh sans `SCRIPT ERROR`, vues avant, arrière, vitres des deux côtés, optiques : propres. Choc latéral : même aspect que `my` et `ht`. Choc avant : la calandre part avec son emblème.
  - Maillage : fermé, 0 croisement, toutes les ouvertures percées des deux côtés. `CHECKW=1` : `WHEELCLASH` 0 en Standard et xHigh. Zébrures regardées, avant et arrière.
  - `test_dfv_packages.py` : 35 + 35 validés (base à jour). `test_web_vehicle_packages.js` : 4 cas OK.
  - `mu` et `my` (fonctions partagées modifiées), Standard : mêmes métadonnées, mêmes triangles et mêmes positions qu'avec l'ancien code. Paquets des autres véhicules non touchés.
- **Report sur `main` (`2420fa2`).** Conflits : `FLUSH` (web et Godot), `blend_cars.py`, ce journal ; côté `main` gardé, blocs de `ra` ajoutés. Générateur fusionné : même nombre de triangles et `WHEELCLASH` 0 pour `ra` ; `x3`, `tg`, `my`, `e3` (Standard) identiques à `main`. Tests de paquets et contrôle en jeu web refaits sur cette base ; contrôle Godot fait avant le report, non refait.
- **Limites.** Rendu Mobile de Godot, vraie carte graphique et iPhone non testés ; FPS non mesurés. Silhouette du menu inchangée (tirée du plan).
- **Prochaine action.** Aucune sur `ra`.

## 23 décembre 2026 — Le Chantier (u4) · Fourgon tôlé court, quatrième utilitaire du catalogue

Claude Code · `feat/utilitaires-trafic-ii` · base [7957751](https://github.com/aqmtsoudage/Destruction-Fury/commit/7957751), puis `main` [028f789](https://github.com/aqmtsoudage/Destruction-Fury/commit/028f789) · Web et Godot · suite de l'entrée « Le Facteur (u1) » (catégorie et règles Utilitaires)

- **Demande du propriétaire.** Renault Trafic II phase 1 (2005), fourgon L1H1 tôlé, 1.9 dCi, traction, volant à gauche, blanc et plastiques anthracite. Puis : « N'oublie pas le faux logo à la fin ». Aucun autre véhicule touché.
- **Avant.** Un seul utilitaire (`u1`) et 40 véhicules au départ ; trois utilitaires et 42 véhicules après la reprise de `main`. ID `u4` libre dans `main` et sur les branches ouvertes, réservé dans le guide Utilitaires.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**, bloc `U4-BLOCK` : `U4Skin` (caisse), `U4Bump` (bouclier avant), `U4_C` (contours relevés), `hullfix_u4` (ouvertures et creux), `u4_x` (pièces), `u4_rail`, `u4_bande`, `u4_decolle`, `u4_tranche`, `u4_nid`, `u4_doux`, `rim_u4`. Entrées `u4` dans `SPEC0`, `GAME`, `RK`, `EXH`. Aucune fonction d'un autre véhicule modifiée. **[tools/dfv_package.py](tools/dfv_package.py)** : `u4` dans la liste.
- **[docs/index.html](docs/index.html)** : `TYPES`, `VNAME`, `CATS`, `SIL`, `ENGP`, `ENGL`, `FLUSH`. **Godot** : `vehicle_types.gd` (`REAL`, `NAMES`), `shop.gd` (`STATS`, `CATS`), `sound.gd`, `silhouettes.gd`, `car_damage.gd` (`FLUSH`).
- **Paquets** : `u4` seul, Standard et xHigh, DFV et .glb, jante, fiche et vignette. Les 42 autres paquets sont identiques à ceux de `main` ; seuls les index et `vehicles_meta.gd` gagnent leur entrée `u4`.
- **Faux logo.** Cône de chantier inventé sur la calandre et la porte arrière droite, « LE CHANTIER » en lettres. Aucune marque réelle.
- **Mesures du modèle.** Silhouette contre le plan : profil 0,990, dessus 0,989, face 0,964, dos 0,953 ; au-dessus de 0,36 m : 0,994, face et dos 0,988. Contours, 66 courbes : médiane 4,2 mm, moyenne 7,7 mm, 79 % des points sous 10 mm. **Cible du projet non atteinte** en face, au dos et sur les contours ; causes pièce par pièce dans [guides/u4.md](guides/u4.md).
- **Réglages.** Masse 1 677 kg à vide, cotes et transmission réelles ; `cat` `car` et `shape` `wagon` selon le guide Utilitaires. Rapports et traînée calés au banc : 187 km/h au premier réglage, 160 maintenant, 155 pour le vrai. Boîte, pont et centre de gravité non sourcés.
- **Banc de conduite**, même scénario que `u1`, `g1`, `p9`, `pk`, `ct`, `dt`, `tr` : 0-60 km/h en 2,73 s (`u1` 3,07), rayon 4,49 m à 15 km/h (`u1` 2,18), 16,9 % de vie perdue contre `g1` (`u1` 21,2). Il pousse plus fort que les fourgonnettes et moins que `tr`. Banc réécrit d'après le guide : il redonne `u1` et `g1` à 7 % près, mais `pk` et `ct` y accélèrent moins fort que dans le tableau.
- **Défaut corrigé avant livraison.** L'occlusion par sommet du rail de la coulissante bavait sur le panneau, une tache sombre dans les deux moteurs. Couronne de tôle à 15 mm autour du rail, comme autour des poignées de `tg` ; +118 triangles en Standard, +208 en xHigh.
- **Essais sur les paquets définitifs.**
  - Export `CHECKW=1` : WHEELCLASH 0 en Standard et en xHigh, 51 objets testés.
  - `test_dfv_packages.py` 43 + 43 et `test_web_vehicle_packages.js`, quatre cas : OK. Import Godot : 0 `SCRIPT ERROR`.
  - `cockpit_fit.gd` (High et xHigh), `fury_kits.gd` (xHigh), `crush_box.gd` (Low), `roof_crush.gd`, `wheel_damage.gd`, `paint_check` mode `fit` (0 surface orpheline, 0 mal peinte) : OK. `paint_check.py palette` : aucune erreur sur la `col` de `u4`.
  - Parties Godot à huit voitures avec `u4` : Fury en High, Nawak en xHigh, OK.
  - Six chocs en Low et en xHigh, Web et Godot, images regardées.
- **Essais faits juste avant la couronne du rail, non rejoués** (même surface, seul le découpage en triangles change autour du rail) : `lots_web.js`, Skatepark (21/21 sur Web et Godot Low, sauts comparables à ceux de `g1`), Parking Low sur Web et Godot. Écrans web de la sélection à la partie en Fury xHigh : faits avant la première reprise de `main`, non rejoués.
- **Limites.** Rendu logiciel seulement : aucun FPS, aucune mémoire, aucun iPhone ni Mac Intel mesuré, rendu Godot Mobile et multijoueur non testés. Portes arrière et porte coulissante solidaires de la caisse. Masse lue dans l'extrait d'un moteur de recherche, page bloquée aux lectures automatiques.
- **Fusion de `main`** ([028f789](https://github.com/aqmtsoudage/Destruction-Fury/commit/028f789) : `u2`, `u3`, voitures en lots Godot). Conflits sur les listes communes seulement : fichiers de `main` repris tels quels, `u4` réappliqué par script, cartes rangées par masse (`u1`, `u2`, `u3`, `u4`). Après fusion :
  - Réexport par le `blend_cars.py` fusionné : mêmes triangles, objets et métadonnées, WHEELCLASH 0. Quelques octets du binaire diffèrent d'un export à l'autre ; les paquets déjà contrôlés sont gardés.
  - Rejoués : tests des paquets, import Godot, `cockpit_fit`, `fury_kits`, `crush_box`, `roof_crush`, `wheel_damage`, parties Fury High et Nawak xHigh : OK.
  - `lots.gd` (nouveau banc Godot, OpenGL logiciel) sur `u4` : Standard Classique, xHigh Fury, Low Nawak, 15 stades sans écart. Neuve, 96 → 23 dessins en Standard.
  - Écrans web de la sélection à la partie, Classique Low au format téléphone et Nawak xHigh : quatre cartes dans l'onglet, seul le paquet `u4` attendu demandé pour lui, 0 erreur.
- **État Git.** PR brouillon vers `main`, sans fusion.
- **Prochaine action.** Relecture du propriétaire.

## 23 décembre 2026 — Menu · Téléphone debout, garage en deux pages

Claude Code · `claude/nice-ritchie-vu9hdf` · base [028f789](https://github.com/aqmtsoudage/Destruction-Fury/commit/028f789) · suite de la refonte des menus (PR 166 et 175) · Web et Godot

- **Avant.** Sur l'iPhone du propriétaire (393 × 852, encoche en haut et barre en bas), l'écran Véhicule ne montrait qu'une rangée coupée de la liste, l'onglet Peinture du garage que son titre, l'écran Départ s'arrêtait après Difficulté et l'écran Arène montrait deux rangées et demie. Les contrôles précédents ne simulaient pas les marges de l'encoche.
- **Garage en deux pages, dans tous les formats.** Page 1 (`pick`) : la liste des véhicules de Jouer, bouton « Personnaliser ». Page 2 (`garage`) : peinture, déco, équipements et skins du véhicule choisi, sans le choix du véhicule. « Personnaliser » depuis Véhicule ou Départ ouvre directement la page 2 ; « Valider » et le retour ramènent d'où l'on vient.
- **Téléphone debout (moins de 600 px de large).** En-tête sur une ligne, véhicule 3D réduit, nom, transmission et fiche sur une ligne, noms des cartes en Barlow Condensed. Les huit arènes se partagent la hauteur, sol et taille dans la barre du bas. Réglages du match : libellés à gauche, le panneau prend sa hauteur et le véhicule garde le reste.
- **[docs/index.html](docs/index.html)** — Styles « téléphone debout ». `renderCards` (titre, retour et boutons selon la page), `renderGsel` (nom et Valider), `vehInfo` (transmission courte), `playSide` (sol et taille), `CAR_SC`, `SCS`, `render`, `goSc`, `menuBack`, `pickVeh`, bouton Garage de fin de partie. Retirés : choix du véhicule dans le garage (flèches, vignettes) et ses styles.
- **[scripts/ui/main_menu.gd](scripts/ui/main_menu.gd)** — `_thin`, écran `pick` ; `_header`, `_steps`, `_opt`, `_vscroll`, `_play`, `_footer`, `_map_card`, `_car_layout` (`snug`), `_veh_info`, `_veh_info_thin` (nouvelle), `_veh`, `_veh_card`, `_ready_scr`, `_garage` ; `_picker` retiré. **[scripts/ui/plaque.gd](scripts/ui/plaque.gd)**, `title` : petite plaque, avec ou sans tirets. **[scripts/main.gd](scripts/main.gd)** : le bouton Garage de fin de partie ouvre la page 1.
- **Guide** : [interface.md](guides/agents/interface.md).
- **Tests web** (Chromium, rendu logiciel). 393 × 852 avec les marges de l'iPhone, 3D affichée : neuf véhicules, huit arènes, les 24 peintures gratuites et tous les réglages, météo comprise, visibles sans glisser. 42 véhicules parcourus (liste, tenue du défilement, fiche, garage, départ), rendu 3D coupé, en 393 × 852, 390 × 664, 375 × 553, 360 × 640, 430 × 932, 844 × 390 et 1280 × 720 : aucun débordement ni texte coupé, réglages du match sans glisser. Parcours réel à 390 × 844 : garage depuis l'accueil, Véhicule et Départ, retours, puis partie lancée, sans erreur.
- **Tests Godot** (4.7.2, OpenGL logiciel, menu seul, météo affichée). 42 véhicules en 393 × 759, 360 × 640, 375 × 553, 320 × 568, 844 × 390, 1280 × 720, 768 × 1024, 820 × 1180 et 600 × 960 : aucun débordement, liste stable. Arènes et réglages sans glisser en portrait dès 360 px de large. Partie lancée dans le jeu complet à 960 × 540.
- **Limites.** Non vérifié sur un vrai iPhone ni dans l'export Web de Godot. À 320 × 568, les réglages du match glissent encore (et les arènes de quelques pixels). À 667 × 331 en paysage, les réglages du match glissent sur le web.
- **Passation.** Mission terminée. État Git : branche poussée, pas de pull request ouverte. Prochaine action : contrôle du propriétaire sur son iPhone.

## 23 décembre 2026 — Marmotte (ra) · Modèle sous les limites de poids, vitres avant claires, sièges visibles dès Standard

Claude Code · `claude/gallant-lovelace-9xafkx` · base [49eebb0](https://github.com/aqmtsoudage/Destruction-Fury/commit/49eebb0) (`main`) · web et Godot · suite de l'entrée « Marmotte (ra) » du 22 décembre

- **Avant.** Le modèle de `main` pesait 77 953 triangles en Standard et 341 688 en xHigh, 64 objets, 27 matières ; celui de la branche 58 807 / 124 655, 71 objets, 28 matières. Vitres opaques et habitacle caché sauf en xHigh ; sièges en simples blocs.
- **Poids.** 49 838 triangles en Standard, 125 821 en xHigh, 54 objets, 25 matières (limites : 50 000 / 150 000, 55, 25). Ce modèle remplace l'ancien aux mêmes chemins : il n'en reste rien.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**
  - `hullfix_ra` : caisse à 13 300 faces en Standard ; `cp_dessous` allège le dessous et les parois cachées (nouveaux paramètres, valeurs par défaut identiques pour `cp`).
  - `hid_parts` : clé facultative `dinn` (finesse des doublures de porte). Fiche `ra` : `dinn`, `fusmat` (matières d'une même pièce réunies), `cabin`.
  - Filets de jour réunis en un feu par phare ; emblème, nid d'abeille, plaques, antibrouillards, échappements et barres de toit moins découpés en Standard.
  - Arête sous la fente de capot : petites dents en Standard, dues à deux lignes de coupe distantes de 6 mm. Corrigé (`perce`, paramètre `gd` ; bande du cadre resserrée).
  - `ra_siege`, `ra_cabine` (nouvelles) : deux sièges avant et banquette à trois appuie-tête, dossiers galbés ; définition réduite en Standard, plus fine en xHigh. Poste de conduite commun gardé.
- **Vitres et habitacle, `ra` seulement.** Pare-brise et vitres de portes avant clairs, sièges et pilote visibles, en Standard, High et xHigh. Derrière le montant central, verre inchangé : opaque en Standard et High, teinté en xHigh. Low inchangé.
  - Web, [docs/index.html](docs/index.html) : `CLAIR` ; `buildV` (matière de vitre, tôle à deux faces, groupes `int`) ; shader de `liveryMat` (`CLR`).
  - Godot : `CLEAR`, `sees_in` et `setup` dans [car_damage.gd](scripts/vehicle/car_damage.gd) ; chargement du modèle et `set_interior_visible` dans [car.gd](scripts/vehicle/car.gd) ; `clear_z` et `tint_a` dans [car_glass.gdshaderinc](shaders/car_glass.gdshaderinc), sans effet par défaut.
- **Fiches** du menu refaites, dans la couleur d'origine. **Guide** : [vehicules.md](guides/agents/vehicules.md) (`ra` retiré des dépassements, clés des vitres claires).
- **Fidélité au plan** (800 px/m). IoU profil 0,9906, face 0,9935, arrière 0,9927, dessus 0,9924. Lignes intérieures : médiane des moyennes 2,6 mm, 34 sur 41 sous 10 mm. Écarts restants inchangés : haut du boîtier de feu 39 mm, custode 27 mm, coin bas de lunette 21 mm, coin de bouclier arrière 20 mm, car les vues du plan se contredisent.
- **Tests.**
  - Web (Chromium, rendu logiciel) : Standard et xHigh neuf puis quatre chocs, Low et High neuf, vue cockpit en Standard (habitacle du modèle masqué au volant, remontré au retour) : 0 erreur de page. `lots_web.js ids=ra q=1` : 9 états, 0 écart.
  - Godot 4.7 (Compatibility, OpenGL logiciel, copie hors dépôt) : captures Standard et xHigh, neuf et après choc, 0 `SCRIPT ERROR`. `cockpit_fit.gd` : OK. `lots.tscn ids=ra` : 0 écart en Standard ; en xHigh, un état dépasse en 480 × 300 (4 points à 27/255 pour 3 admis à 24, sur une pièce vue dans une déchirure), aucun en 640 × 400 ni 800 × 500. `ht`, `cy`, `my`, `x3` en xHigh : 0 écart.
  - `CHECKW=1` : `WHEELCLASH` 0 en Standard et xHigh. Maillage de caisse Standard fermé, sans croisement. `test_dfv_packages.py` : 42 + 42 validés. `test_web_vehicle_packages.js` : 4 cas OK.
  - `cp`, `my`, `x3` (Standard) : mêmes positions et mêmes nombres de triangles qu'avec le générateur de `main`. Aucun autre paquet touché.
- **Limites.** Non vérifié sur iPhone, sur une vraie carte graphique ni en rendu Mobile de Godot ; FPS non mesurés. En Standard et High, le verre clair ajoute à `ra` les pièces de l'habitacle et un dessin transparent.
- **Prochaine action.** Aucune sur `ra`.

## 23 décembre 2026 — Le Déménageur (u6) · Fourgon tôlé L2H2 de la catégorie Utilitaires

Claude Code · `feat/utilitaires-ducato-x250` · base [7957751](https://github.com/aqmtsoudage/Destruction-Fury/commit/7957751) · Web et Godot · suite de l'entrée « Le Facteur (u1) »

- **Demande du propriétaire.** Fiat Ducato X250, France 2009, fourgon tôlé L2H2, 2.3 Multijet 130, traction, volant à gauche, blanc ivoire, surnom Le Déménageur. Puis : faux logos. Puis : vitres avant transparentes, sièges visibles de Standard (version simplifiée) à xHigh, pull request et fusion.
- **Avant.** `u6` prévu dans la liste de [utilitaires.md](guides/agents/utilitaires.md), aucun fichier. ID libre dans `main` et sur les branches distantes. Modèle commencé avant l'arrivée de `u1` dans `main`, puis réinjecté sur la révision à jour : groupe `util` et règles de `u1` réutilisés tels quels.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**, bloc `U6-BLOCK` :
  - `U6Base`, `U6Skin`, `U6Bump`, `U6_C`, `hullfix_u6` : caisse et boucliers en surfaces continues, contours relevés sur plan et photos, ouvertures réelles.
  - `u6_x`, `u6_ouvre`, `u6_nervures`, `u6_retro`, `u6_coins`, `u6_soute`, `u6_dessous`, `u6_cabin`, `rim_u6` : pièces, ouvrants, toit nervuré, rétroviseurs, bouclier avant en trois morceaux, soute, dessous, cabine, jante tôle.
  - `u6_nlis` : normales lues sur la surface exacte. `u6_portes_cachees` : garnitures de porte sorties du passage de roue.
  - `u6_logos` : carton de déménagement cerclé (calandre, battante gauche) et « DUCARTON » (battante droite), inventés, sans matière ni objet de plus.
  - Lignes communes : entrées `SPEC0`, `GAME`, `RK`, `EXH`, style `u6` dans `wheel`, et clé facultative `hidfix` après `hid_parts`, sans effet quand elle manque.
- **[docs/index.html](docs/index.html)** : `TYPES`, `VNAME`, `CATS`, `SIL`, `ENGP`, `ENGL`, `FLUSH`, plaque Fury de flanc reculée pour `u6` seul (elle couvrait la roue avant).
- **Godot** : `vehicle_types.gd` (`REAL`, `NAMES`), `shop.gd` (`STATS`, `CATS`), `sound.gd` (`ENGP`), `silhouettes.gd`, `car_damage.gd` (`FLUSH`), `mode_kit.gd` (`SIDE` cherche d'abord l'identifiant, puis la forme).
- **[tools/dfv_package.py](tools/dfv_package.py)** : `u6` dans la liste. Paquets, .glb, `vehicles_meta.gd` (504 lignes ajoutées, aucune modifiée), jante et fiches propres à `u6`.
- **Poids.** Standard 49 537 triangles, xHigh 141 414 ; 55 objets, 19 matières. Une première version pesait 67 000 et 212 000 triangles pour 92 objets : densités réduites et matières jointes par pièce (`fusmat`).
- **Recouvrement.** Profil 0,9845, face 0,9852, dos 0,9865, dessus 0,9937 ; le profil valait 0,9860 avec les roues du plan. Contours : médiane 1,2 mm, moyenne 3,1 mm, 93,5 % sous 10 mm ; 13 pièces sur 45 au-dessus de 3 mm, détail dans [guides/u6.md](guides/u6.md).
- **Défauts trouvés et corrigés pendant les essais.** Coins du bouclier avant solidaires du centre ; disque de numéro coupé par le pli de ceinture ; châssis commun visible sous le bouclier ; plancher de soute et garnitures de porte qui traversaient les pneus ; éclats de peinture dans le bandeau bas des battantes.
- **Pneus corrigés.** Le plan porte des roues de 0,744 m, les fiches L'Argus de cette caisse (2009 à 2015) donnent 215/70 R15, soit 0,682 m, comme la mesure sur photo. `wr` 0,372 → 0,341, `ww` 0,215, `rk` 0,5587, `archx` compensé pour garder les mêmes arches, rapports de boîte × 0,917 : le banc de conduite redonne les mêmes chiffres.
- **Vitres claires et habitacle dès Standard.** `u6` entre dans le mécanisme de la Marmotte (entrée précédente) : `CLAIR` (web) et `CarDamage.CLEAR` (Godot), valeur 0, toutes ses vitres étant devant. Un mécanisme propre à `u6` (`CLRG`, `Car.CLEAR_GLASS`), écrit avant l'arrivée de `ra` dans `main`, a été retiré.
  - Low garde des vitres opaques. Sièges de `u6_cabin` passés en gris tissu : ils étaient noirs sur noir. `u6_verre` : vitres transparentes dans les rendus Blender.
- **Banc de conduite**, même scénario que `u1`, `g1`, `p9`, `pk`, `tr` et `ct` : 0-60 en 3,26 s (`u1` 3,08), rayon à 15 km/h 5,38 m (`u1` 2,17), 146 km/h, 0-60 en 3,57 s avec le nez à 60 % de dégâts. Tableau dans [guides/u6.md](guides/u6.md).
- **Essais sur les fichiers livrés** (pneus corrigés, logos, vitres claires).
  - `WHEELCLASH` 0 sur 145 objets, deux qualités.
  - Web `lots_web ids=u6` : neuf états, 0 écart en Standard, xHigh et Standard Fury. Chocs regardés en Standard : avant, côté, toit, arrière.
  - Godot `lots.gd q=1` : `u1` inchangé ; `u6` sans écart sauf l'épave, cinq points voisins à 29 sur 255, invisibles. Chocs regardés en Standard : avant, côté, toit. `cockpit_fit` sans erreur, 0 `SCRIPT ERROR` à l'import.
- **Fusion de `main`** ([49eebb0](https://github.com/aqmtsoudage/Destruction-Fury/commit/49eebb0), garage en deux pages) : conflit dans ce journal seulement, les deux entrées gardées. Sur la version fusionnée : paquets 43 + 43 validés, chargement web 4 cas sans substitution, `cockpit_fit`, import Godot sans erreur.
- **Seconde fusion de `main`** ([efd211a](https://github.com/aqmtsoudage/Destruction-Fury/commit/efd211a), Marmotte `ra`) : conflits dans ce journal, `docs/index.html` et `car_damage.gd` (`FLUSH`, `CLAIR`, `CLEAR`), les deux côtés gardés. `u6` réexporté avec le générateur fusionné : mêmes triangles, à l'ordre des sommets près ; paquets livrés inchangés.
  - Essais refaits sur cette version : paquets 43 + 43 validés, import Godot sans erreur, `cockpit_fit`, `lots_web` (`u6` en Standard, xHigh et Fury, `ra` en Standard) 0 écart, `lots.gd ids=u6` même résultat que plus haut, vitres et sièges regardés en Standard sur le web (neuf) et Godot (neuf, avant, toit).
- **Arènes.**
  - Skatepark : 24 points sur 24, sans arrêt ni dégât, en 53,4 s sur Godot Low (`g1` 49,7) et 52,7 s sur le web Standard. Grande rampe jusqu'à 30 m/s : retombe sur ses roues, 1 % de dégâts au plus.
  - Parking Godot Low : `u6` et `g1` lancés contre l'abri à chariots puis partie d'IA de 20 s, sept voitures sur huit en vie, 0 sortie. Web Standard : départ, poursuite et choc sans erreur ; la page tournait trop lentement pour juger une partie complète.
  - City en Nawak, web Standard : vue cockpit et départ sans erreur.
- **Menu web** sur la première version fusionnée : onglet Utilitaires, carte, fiche, départ, 0 erreur.
- **Fiche du menu et planches** refaites avec logos, pneus corrigés et habitacle visible : `docs/fiches/u6*.webp`, `assets/ui/fiches/u6*.res`, `guides/vehicules/u6.jpg`, `guides/vehicules/u6-controles.jpg`.
- **Essais faits juste avant la correction des pneus et les vitres claires, logos posés.** Pneus en cylindre contre les pièces : rien au repos ; à fond de course, contacts cachés dans l'arche. Paquets 43 + 43 validés, chargement web 4 cas sans substitution, `cockpit_match`, `fury_kits` 2, `crush_box`, `roof_crush`, chocs web Low et Godot Low et xHigh (six chacun).
- **Essais faits avant la pose des logos.** `fury_kits` 3, `fury_match` (huit voitures, Fury et Nawak), `wheel_damage` en Low et xHigh, chocs web Low (dix) et xHigh (quatre).
- **Limites.** Rendu logiciel seulement : aucun essai sur iPhone, Mac ou vraie carte graphique, FPS non mesurés. Menu Godot : véhicule choisi et fiche regardée sans erreur, liste des cartes non regardée. Chocs web xHigh limités à avant, arrière, côté et gros choc. Le verre clair ajoute à `u6`, en Standard et High, les pièces de l'habitacle et un dessin transparent. Le 130 ch n'est listé en France qu'à partir de 2011 (120 ch en 2009) ; valeur demandée gardée. Pont 4,867 : une seule source.
- **Passation.** Mission terminée, pull request vers `main` et fusion demandées par le propriétaire. Prochaine action : contrôle sur iPhone.

## 23 décembre 2026 — Hilouxe (pk) · Modèle sous les limites de poids, vitrage de caisse, vrais sièges

Claude Code · `claude/sharp-shannon-1f2uzd` · base [028f789](https://github.com/aqmtsoudage/Destruction-Fury/commit/028f789) (`main`) · Web et Godot · suite de l'entrée « Bouseux (pk) : courbes du plan reprises, panneaux arrachés à bords francs »

- **Demande du propriétaire.** Alléger `pk` sans changer son aspect, passer le verre en vitrage de caisse (`glassx`), lui donner de vrais sièges d'après photos, avec la fonction coussin de `w2` rendue commune. Silhouette, optiques, lignes, pièces détachables et données de jeu inchangées.
- **Avant.** Verre exporté en `static`, donc opaque ; intérieur en simples blocs.

  | | Avant | Après | Limite |
  |---|---:|---:|---:|
  | Triangles Standard | 81 316 | 49 356 | 50 000 |
  | Triangles xHigh | 221 854 | 136 401 | 150 000 |
  | Objets | 51 | 48 | 55 |
  | Matières | 27 | 25 | 25 |
  | Pare-chocs avant (Standard / xHigh) | 9 220 / 34 548 | 3 114 / 10 322 | |
  | Calandre | 8 818 / 30 740 | 2 422 / 9 740 | |
  | Habitacle | | 120 / 8 092 | 10 000 en xHigh |
  | Paquet web (octets) | 718 104 / 1 785 507 | 448 718 / 1 141 223 | |
  | .glb (octets) | 3 261 232 / 7 357 372 | 2 246 072 / 4 915 472 | |

- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**
  - `coussin` (nouvelle, commune) : sortie de `w2_habitacle`. Options ajoutées : `cotes` (coutures dans la longueur), `bord` (arrondi), `creux` (échancrure du levier). `w2_habitacle` l'appelle avec les mêmes valeurs.
  - `pk_habitacle` (nouvelle, clé `interieur`) : banquette d'une pièce à coutures, deux appuie-tête, planche, compteurs, volant à deux branches sans marque, levier au plancher, pare-soleil, pilote. Blocs simples en Standard, où l'intérieur n'est pas affiché.
  - Fiche `pk` : `interieur`, `glassx`, `fusmat` (matières réunies). Nombre de faces visé de `PkCab`, `PkBed`, `PkBar`, `PkSur` abaissé. `hullfix_pk` n'appelle plus `pk_cut` : les deux jeux découpent eux-mêmes les panneaux.
  - `pk_x` : verre transparent dans les rendus Blender (fiche du menu), sans effet sur l'export.
- **Sorties** : paquets web, .glb, bloc `pk` de `vehicles_meta.gd`, fiches du menu. Guides : `pk` retiré des dépassements ([vehicules.md](guides/agents/vehicules.md)), `coussin` cité dans [w2.md](guides/w2.md).
- **Sources de l'intérieur.** Pick-up 1991 simple cabine, [annonce classiccars.com 2057679](https://classiccars.com/listings/view/2057679/1991-toyota-pickup-for-sale-in-kentwood-michigan-49512), photos 018, 023, 055, 061, 072 et 094 ; LN106 de 1990 sur japaneseclassics.com. Aucune photo dans le dépôt.
- **Forme.**
  - Silhouettes avant et après superposées, 800 px/m, quatre vues : recouvrement 0,9999 en Standard et 1,0000 en xHigh, écart maximal 1,3 mm.
  - Contre le plan, avant et après : profil 0,9853, face 0,9896, dos 0,9862, dessus 0,9859 (0,9858 avant). Courbes : médiane 2,45 mm (2,48 avant).
  - Écart à l'ancien modèle xHigh, faces visibles, 99 % des points : 0,9 mm au plus en Standard, 0,4 mm en xHigh. Maximum 3,3 mm, sur la calandre Standard, comme avant.
- **Effets du vitrage de caisse, à connaître.**
  - Godot : la boîte de collision de la cabine suit maintenant les vitres (z de −0,24 à 1,54 m) au lieu de la valeur par défaut (−1,46 à 1,46 m, au-dessus du plateau). Même largeur, 1 cm de moins en hauteur. Les blindages Fury se posent sur la porte et dans le plateau. C'est la règle commune des véhicules à vrai vitrage ; aucune donnée de `vehicle_types.gd` ne change. Web : pas d'effet physique.
  - Vue cockpit en xHigh : le ciel de toit descend de 35 mm au plus et cache une partie du rétroviseur intérieur. `ckFit` et `_fit` prennent le haut d'un pare-brise très incliné pour une vitre de toit. `s5`, `rr`, `u1`, `u2`, `x3` ont déjà cet effet. Non corrigé : cela changerait leur vue. Œil identique ; les essuie-glaces sont maintenant visibles.
- **Tests.**
  - Web (Chromium, rendu logiciel), Standard et xHigh, avant et après aux mêmes places : vues, chocs avant, côté, gros choc latéral, très gros choc, tonneau, arrière, vitres cassées, cockpit. Mêmes dégâts. `lots_web.js` : 0 écart en Standard ; en xHigh, un état en écart (voiture neuve, 10 points), déjà en écart avant (6 points).
  - Godot 4.7 (Compatibility, OpenGL logiciel, copie hors dépôt) : mêmes vues et chocs, sauf profil, côté et arrière non pris en xHigh. `lots.tscn` : 0 écart en Standard et xHigh. Tous les ouvrants arrachés : 0 morceau restant. `cockpit_fit`, `cockpit_match`, `fury_kits`, `crush_box`, `wheel_damage` : OK. Import sans `SCRIPT ERROR`.
  - `CHECKW=1` : `WHEELCLASH` 0. `test_dfv_packages.py` et `test_web_vehicle_packages.js` : OK.
  - `w2` réexporté : mêmes triangles et mêmes groupes. Seul l'ordre des sommets du casque et d'une pièce sombre varie, comme entre deux exports de l'ancien script. Son paquet n'est pas touché.
- **Limites.** Non testé sur iPhone, Mac, vraie carte graphique ni rendu Mobile de Godot ; FPS non mesurés. Pas de garniture de porte modelée : elle resterait en l'air une fois la porte arrachée. Repères de pièces (toit, capot) décalés de moins de 0,2 mm dans les métadonnées.
- **Fusion de `main`** ([335b191](https://github.com/aqmtsoudage/Destruction-Fury/commit/335b191), Marmotte `ra`, Déménageur `u6`, menus) : conflits dans ce journal, `vehicules.md` et `blend_cars.py` (`EXH`), les deux côtés gardés. `pk` n'entre pas dans `CLAIR` / `CLEAR` : son intérieur reste masqué en Standard, comme demandé.
  - Rejoué sur la version fusionnée : export de `pk` (deux qualités) et de `w2` (Standard), mêmes triangles à l'ordre près, `WHEELCLASH` 0 ; paquets 43 + 43 ; chargement web ; `lots_web.js` et `lots.tscn`, mêmes résultats que plus haut ; `cockpit_fit`, `fury_kits` et `crush_box` en xHigh OK ; import Godot sans erreur. Captures avant et après non refaites, sauf la vue de trois quarts et le cockpit web en Standard.
  - `crush_box` en xHigh avec l'ancien et le nouveau `pk` : mêmes dégâts, malgré la nouvelle boîte de collision de cabine.
- **Passation.** Mission terminée, pull request vers `main` sans fusion, demande du propriétaire. Prochaine action : contrôle sur appareil réel.

## 22 décembre 2026 — Le Furieux (u8) · Fourgon de course de 1994, première géométrie

Claude Code · `feat/utilitaires-ford-supervan-3` · base [c024105](https://github.com/aqmtsoudage/Destruction-Fury/commit/c024105) · modèle Blender seul, rien d'intégré aux deux jeux

- **Demande du propriétaire.** Ford Transit SuperVan 3 dans sa présentation de 1994 (V8 atmosphérique central), surnom « Le Furieux », ID `u8`, bleu et blanc à identité fictive Destruction Fury, catégorie Utilitaires.
- **Avant.** ID `u8` libre dans `main` et sur les branches ouvertes. Aucun fourgon de course.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**, bloc `U8-BLOCK` : `U8_C` (contours relevés sur photos), `U8Skin` (caisse en surface continue), `U8Bump` (boucliers), `hullfix_u8`, `u8_liv` (livrée découpée dans la tôle), `u8_txt`, `u8_eclair`, `u8_pose` (lettrages posés par rayons sur la maille réelle), `u8_cabin`, `u8_x` (pièces), `rim_u8` (roue de course). Entrées `SPEC0`, `GAME`, `RK`, `EXH`.
- **Lignes communes touchées, sans effet sur les autres véhicules.** `wheel` reconnaît le style `u8`. `ht_body` lit trois options absentes ailleurs : `yar` (largeur propre à chaque découpe de roue), `croise` (volumes de découpe qui se recouvrent), `coupes` (`ht_coupe`, livrée découpée de profil).
- **Premier contrôle.** Export Standard : 49 317 triangles, 53 groupes, `WHEELCLASH` 0 (caisse seule).
- **Limites.** Travail en cours : exports définitifs, essais en jeu, guide et planche dans les entrées suivantes.

## 23 décembre 2026 — Le Furieux (u8) · Jouable sur les deux jeux, hayon arrachable, sièges visibles dès Standard

Claude Code · `feat/utilitaires-ford-supervan-3` · base [028f789](https://github.com/aqmtsoudage/Destruction-Fury/commit/028f789) (fusionnée dans la branche) · Web et Godot · suite de l'entrée « Le Furieux (u8), première géométrie »

- **Demande du propriétaire.** Terminer le véhicule : exports, intégration dans la catégorie Utilitaires, conduite d'exception sportive (reprise et précision sur asphalte, protection faible, mal à l'aise hors piste), planche, guide. Puis, le 23 décembre : hayon arrière arrachable (et porte coulissante s'il y en a une), sièges visibles par les vitres de Standard, en définition plus grossière, à xHigh, PR et **fusion**.
- **Avant.** `u8` n'existait que dans le générateur Blender. Catalogue : 43 véhicules, `u1`, `u2`, `u3` et `u6` en Utilitaires.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**, bloc `U8-BLOCK` et fiche `SPEC0` de `u8` seulement :
  - `checkw_extra` et `glassx` ajoutés à la fiche. Le premier a révélé 22 contacts entre la cloison arrière et les pneus, invisibles quand `WHEELCLASH` ne testait que la caisse : `cloisonr` ramenée à 0,50 m de demi-largeur.
  - `u8_lisse` (nouvelle) : normales des vitres prises sur une surface polynomiale robuste. La peau ondule près des montants et dentelait les reflets du pare-brise. Positions inchangées.
  - `moteur` (clé apportée par `u3`) : moteur 0,67 m devant l'essieu arrière, comme sur le vrai. Plus en arrière (−1,0 après mise à l'échelle), Godot découperait au dos la trappe moteur de l'autocar. La fumée et le feu partent de l'arrière ; plus de moteur dessiné à l'avant. Contrepartie : le capot avant se plie sans s'arracher.
  - `u8_cabin` : tablier rigide devant les pieds et jambes un peu plus courtes. Une fois le faux moteur avant supprimé, le nez écrasé laissait passer les jambes du pilote.
  - `u8_x` : haut du V8 et tubes du châssis (`moteur`, `chassis`), visibles par la lunette et une fois le hayon parti.
  - `u8_hayon` (nouvelle), appelée par `u8_liv` : livrée coupée au contour du hayon, ce morceau posé 1,3 mm plus haut pour ne jamais être soudé au reste. D'une seule pièce, elle restait sur la caisse quand le hayon partait. Joints du hayon et de la gouttière relevés au-dessus de la livrée, qui les cachait.
  - Clés `gate` (contour du hayon) et `intv` (habitacle visible dès Standard), écrites dans les métadonnées par l'export.
  - `rim_u8` : voile sombre. Boîte de vitesses en matière sombre. Bleu des lettrages assombri. Numéro de portière déplacé pour ne plus couvrir le lettrage.
- **[docs/index.html](docs/index.html)** : `TYPES`, `VNAME`, `CATS` (groupe `util` existant), `SIL`, `ENGP`, `ENGL`, `FLUSH`, `KITSP`.
- **Hayon arrachable (`gate`), web** : `vScale` met la clé à l'échelle ; `panDefs` crée un ouvrant `trunk` vertical ; `cutPan` le découpe selon un contour convexe par hauteur ; `buildV` lui donne une longueur nulle (il s'ouvre, il ne se plie pas) ; `reveal` et `dropPanel` percent la tôle ; `glassDrop` fait éclater la lunette sans reste (état 2, traité dans `GLS_M`) ; `supCalc` donne la lunette au hayon, donc le cadre et l'aileron le suivent.
- **Hayon arrachable (`gate`), Godot** : mêmes règles dans [car_damage.gd](scripts/vehicle/car_damage.gd) (`_pan_defs`, `_add_panel`, `_reveal_engine`, `_drop_part`, `_glass_drop`, `_sup_build`), [panel_cut.gd](scripts/vehicle/panel_cut.gd) (`_one`), [car_glass.gdshaderinc](shaders/car_glass.gdshaderinc) (état 2) ; [tools/dfv_to_glb.py](tools/dfv_to_glb.py) : `gate` dans les cotes mises à l'échelle.
- **Habitacle visible dès Standard (`intv`)** : même mécanisme que `CLAIR` / `CLEAR` de la Marmotte (entrée du 23 décembre), étendu à cette clé : web, `buildV` (`seeIn`, `TR`) et `dropPanel` ; Godot, `CarDamage.sees_in` et `_drop_part` (porte partie). Le verre reste teinté comme en xHigh, sur toutes les vitres. Les sièges, la planche, le volant et le pilote étaient déjà dans le paquet Standard, plus grossiers qu'en xHigh, mais chargés seulement en xHigh. Low inchangé. Seul `u8` porte ces deux clés.
- **Godot** : `vehicle_types.gd` (`REAL`, `NAMES`), `shop.gd` (`STATS`, `CATS`), `sound.gd` (`ENGP`), `silhouettes.gd`, `car_damage.gd` (`FLUSH`), `shop_kit.gd` (`OWN_WING`), `vehicles_meta.gd` (généré).
- **[tools/dfv_package.py](tools/dfv_package.py)** : `u8` dans la liste. Paquets `docs/veh/{std,xq}/u8.dfv.gz`, `assets/vehicles/{,xq/}u8.glb`, `rim_u8.jpg`, fiches du menu web et Godot, [guides/u8.md](guides/u8.md) et ses planches. AGENTS.md et README.md : 44 véhicules. [guides/agents/utilitaires.md](guides/agents/utilitaires.md) : `u8` intégré, colonne au tableau de calibrage.
- **Décisions.**
  - Hayon d'une pièce : les photos du dos (PistonHeads, Flickr 9358727557) montrent des joints verticaux nets et un bord haut continu, jusqu'au bouclier. Aucune porte coulissante sur ce prototype.
  - Aucune règle de catégorie ajoutée : `cat` reste `car`, `shape` `wagon`, comme `u1`. Tout le calibrage tient dans la fiche de `u8`.
  - Masse, dimensions, régime maximal et transmission réels ; couple 300 et vitesse maximale 262 km/h réglés au banc (353 N·m et environ 320 km/h réels) pour rester derrière `rc` et `sp` en reprise.
  - Direction 0,74. Un premier banc à sept angles de volant laissait croire à un décrochage dès 0,80 : un balayage fin du volant est nécessaire pour comparer les rayons.
- **Mesures du modèle.** Aucun plan coté exploitable : IoU non mesurable. 230 repères sur huit photos recalées : médiane 7,8 mm, moyenne 12,2, 90 % sous 27, maximum 136. **Cible de 2, 3 et 10 mm non atteinte.** Largeur 1,914 m contre 1,880 annoncés, suivie sur les photos.
- **Exports.** Standard 49 953 triangles (budget 50 000), xHigh 132 849, 53 groupes, 19 matières, `WHEELCLASH` 0 sur 43 objets dans les deux qualités.
- **Banc Web, Parking** : 0-60 en 1,60 s (`rc` 1,42, `sp` 1,50, `pk` 1,90, `g1` 2,59, `u1` 3,07), rayon à 45 km/h 6,40 m, 24 % de vie perdue de face contre `g1` (`u1` 20). Casse auto : 0-60 en 2,38 s, derrière `pk`, et freinage le plus long. Tableau complet dans le guide.
- **Essais en jeu.**
  - Avant les fusions : paquets 43 + 43 validés, quatre cas de chargement web. `paint_check.py palette` : aucune erreur sur les couleurs des véhicules.
  - Web : parties Classique et Fury au Parking, Nawak au Skatepark et Classique au Stade en Low, Fury au Parking et Nawak au Skatepark en xHigh, `g1` en témoin au Parking et au Skatepark ; 0 erreur, bon paquet chargé. Menu et garage regardés.
  - Web, six chocs en Low et en xHigh regardés : aileron, boucliers et échappements s'arrachent, la livrée suit la tôle.
  - Godot : import propre, `cockpit_fit`, `fury_kits` 2 et 3, `cockpit_match` (Low Fury, Standard et xHigh Nawak), `crush_box` 0 et 3 ; six chocs en Low et xHigh, partie, cockpit, menu et garage regardés en rendu logiciel.
  - Pneus, cylindre contre le .glb Standard : rien au repos ; à fond de course, contacts cachés dans l'arche du même ordre que `g1`, `p9` et `rc`.
  - Hayon, web (Standard et xHigh) et Godot (Low, Standard, xHigh) : neuf, entrouvert, ouvert, arraché, puis chocs arrière répétés jusqu'à l'arrachement (deux chocs de 20 sur le web, trois sur Godot). Livrée, cadre et aileron partent avec lui. Tous les ouvrants arrachés, Godot, trois qualités : `VIDE` 0 morceau flottant.
  - Autres véhicules : supports, ouvrants, verre et peinture calculés par le web comparés avant et après sur `g1`, `u1`, `p9`, `w2`, `sp`, `ct`, en Standard et xHigh : identiques.
  - Coût de l'habitacle en Standard, web, `u8` seul au Stade : 55 appels de dessin au lieu de 54, environ 2 300 triangles de plus.
  - Après ces changements : `lots.tscn` Standard Classique, xHigh Fury et Low Nawak, 15 stades, 0 écart ; `lots_web` Low, Standard et xHigh ; paquets, import, `cockpit_fit`, `fury_kits`, `cockpit_match`, `crush_box` rejoués ; parties web Standard Classique au Parking et Fury au Skatepark, 0 erreur.
- **Fusions de `main`** ([efd211a](https://github.com/aqmtsoudage/Destruction-Fury/commit/efd211a), Marmotte et menus, [335b191](https://github.com/aqmtsoudage/Destruction-Fury/commit/335b191), Le Déménageur, et [066b132](https://github.com/aqmtsoudage/Destruction-Fury/commit/066b132), Hilouxe) : conflits dans les listes, `vehicles_meta.gd`, le générateur et ce journal, entrées des deux côtés gardées ; un seul mécanisme de sièges visibles (`sees_in`, `TR`).
  - Générateur fusionné : `u8` et `u6` réexportés en Standard, mêmes triangles et `WHEELCLASH` 0 ; pour `u8`, métadonnées identiques, seul l'ordre des sommets change.
  - Rejoué après la deuxième fusion : paquets 44 + 44, quatre cas de chargement web, import Godot sans erreur, hayon et habitacle (web xHigh, Godot Standard), `VIDE` 0, `lots.tscn` Standard 0 écart, `cockpit_fit`, `fury_kits`, `cockpit_match`, `crush_box`. `ra`, `u6` et `u1` : mêmes données calculées par le web qu'avec la page de `main`, en Standard et xHigh.
  - Après la première fusion seulement : hayon web en Standard, partie Godot en Standard au Parking avec cockpit, liste, garage et départ du menu web en 393 × 852, menu Godot en Low.
  - Après la troisième, qui ne change que les paquets, les fiches et le générateur de `pk`, deux guides et ce journal : export `u8` Standard refait (mêmes triangles, métadonnées identiques, `WHEELCLASH` 0), paquets 44 + 44, quatre cas de chargement web.
- **Limites.**
  - `lots_web` en Low et en Standard : un état sur neuf (véhicule neuf) dépasse d'un pixel la tolérance (quatre au lieu de trois), au raccord du bouclier et de la caisse. Aucun écart en xHigh.
  - Aileron de boutique non regardé à l'image. `wheel_damage` non joué : le script ne porte que sur `tw`.
  - FPS, mémoire, iPhone, Mac Intel et rendu Godot Mobile non mesurés.
  - Fiches du menu rendues avant l'ajout du hayon : vue avant, le hayon n'y paraît pas.
  - Modèle à 47 triangles du budget Standard : tout ajout demande un retrait.
- **Prochaine action.** Aucune en attente ; PR fusionnée à la demande du propriétaire.

## 23 décembre 2026 — Vitres · Transparentes devant, teintées à 70 % derrière, pour tous les véhicules (web et Godot)

- **Mission.** Demande du propriétaire : « Rend les vitres transparentes à l'avant et opaques à 70 % à l'arrière pour tous les véhicules », puis fusion. Agent : Claude Code. Branche `claude/beautiful-darwin-3kydvx`, travail commencé sur [028f789](https://github.com/aqmtsoudage/Destruction-Fury/commit/028f789), repris sur [066b132](https://github.com/aqmtsoudage/Destruction-Fury/commit/066b132).
- **Avant.** Vitres noires opaques en Low, Standard et High ; en xHigh, un seul verre teinté à 46 % partout, souvent collé sur un panneau sombre et la coque pleine : on ne voyait pas l'habitacle. `ra` et `u6` avaient des vitres avant claires dès Standard, réglées par une abscisse propre à chacun.
- **Règle.** Opacité 14 % pour le pare-brise et les vitres des places avant, 70 % pour tout le reste (vitres arrière, custodes, lunette, verrière). Le verre grisaille avec les dégâts, comme avant. Une vitre latérale est « avant » si son bout avant est à moins de 41 cm du pied du pare-brise. Aucun réglage par véhicule.
- **Low, Standard, High.** La vitre reste un dessin opaque. Son shader calcule l'habitacle sur le rayon du regard (sièges, appuis-tête, banquettes, pilote, planche, vitres d'en face) et le voile selon l'opacité. Ni géométrie, ni transparence, ni dessin en plus. Écarté : la vraie transparence dès Standard pour tous, qui ajoutait un dessin transparent et l'habitacle par voiture.
- **xHigh.** Verre vraiment transparent, reflets ajoutés au fond au lieu de pâlir avec lui, habitacle modélisé visible.
- **`ra` et `u6`.** Ils gardent leur habitacle modélisé dès Standard ([PR 197](https://github.com/aqmtsoudage/Destruction-Fury/pull/197), [PR 198](https://github.com/aqmtsoudage/Destruction-Fury/pull/198)), avec la règle commune : leurs vitres arrière passent d'opaques à 70 % en Standard et High. `CLAIR` et `CarDamage.CLEAR` deviennent de simples listes ; `CLR`, `clear_z` et `tint_a` supprimés.
- **Web, [docs/index.html](docs/index.html)** : `gPanes` (genre 2 « teintée », cotes de cabine `V.pcab`) ; `GLS_F` (`gVit`, `gCab`, `gIn`, `gBx`, `gSg`), `GLS_O`, `GTC`, `GTR` ; `uPz` à trois valeurs ; `MAT.vglass` transparent en xHigh ; `liveryMat`, `buildV` (`TR`, define `GXQ`).
- **Godot** : [car_glass.gd](scripts/vehicle/car_glass.gd) (`prepare`, `cabin`), [car_damage.gd](scripts/vehicle/car_damage.gd) (`setup`, `CLEAR`, vitres fixes avec le même shader que la caisse), [car_glass.gdshaderinc](shaders/car_glass.gdshaderinc) (`bx`, `seat`, `inside`, `cabin`, `fragment`), [car_glass_xq.gdshader](shaders/car_glass_xq.gdshader) (mélange prémultiplié), [car_glass.gdshader](shaders/car_glass.gdshader) (commentaires). Tons de l'habitacle calculé un peu plus clairs que sur le web : le rendu de Godot, plus contrasté, les écrasait.
- **Modèles.** [tools/open_windows.py](tools/open_windows.py) (nouveau) découpe la tôle collée derrière une vitre (0 à 4 cm), en laissant 10 mm de joint. Appliqué à 18 véhicules, paquets web Standard et xHigh : `bs ct cy dp g1 gt jp mk ml mv mx rc rd rm rv tr tw x4`. Les 25 autres étaient déjà ouverts. Le .glb xHigh des 18 est refait ; leur .glb Standard ne l'est pas : Godot n'y montre jamais ce qui est derrière le verre, il suivra au prochain export. Dimensions, pièces, repères et `vehicles_meta.gd` inchangés. Triangles en xHigh : `bs` 229 → 212 k, `x4` 217 → 204, `gt` 171 → 163, `rd` 253 → 247. [pack_veh.py](tools/blender/pack_veh.py) l'applique à chaque export.
- **[cy_glass.py](tools/regression/cy_glass.py)** : une sonde qui ne rencontre pas de tôle derrière le pare-brise est maintenant bonne ; le seuil des autres ne change pas.
- **Guides** : [vehicules.md](guides/agents/vehicules.md) (règle, dépassements), [u6.md](guides/u6.md), [README Blender](tools/blender/README.md).
- **Tests avant la reprise de `main`** (42 véhicules).
  - Web (Chromium, rendu logiciel) : les 42 de face et de dos en Standard et en xHigh, 0 erreur de page ; xHigh sur téléphone émulé (7 véhicules) ; nuit (4 véhicules, dont Fury en xHigh) ; vitres brisées par dix chocs (6 véhicules, Standard et xHigh), aucun trou vers le vide ; cockpit et `look_touch_web.js` ; `lots_web.js` (`gt`, `x4`, `bs`) 0 écart.
  - Godot 4.7 (Compatibility, OpenGL logiciel) : les 42 en Standard et xHigh, match réel (Stade, City sous la pluie), voitures cassées et épaves, 0 erreur de shader ou de script. Rendu Mobile (Vulkan logiciel) : `w2` Standard, `x4` xHigh. `cockpit_fit`, `cockpit_match`, `fury_match`, `wheel_damage`, `crush_box`, `roof_crush`, `light_wires` : OK.
  - Coût d'une image, rendu logiciel, avant → après. Web 844×390 : Low 232 → 234 ms de loin et 253 → 251 de près, Standard 1405 → 1429 (+1,7 %) et 1241 → 1282 (+3,3 %). Godot 640×300, Standard, de près : 1187 → 1221 ms (+2,9 %).
- **Tests refaits sur la version réunie** (43 véhicules) : paquets 43 + 43, chargement web (4 cas), `cy_glass.py`, démarrage de Godot ; web `ra`, `u6`, `pk`, `w2` en Standard et `ra`, `u6`, `pk`, `gt` en xHigh ; `cockpit_fit` (High et xHigh), `cockpit_match` (`ra` Standard, `u6` xHigh Fury), `fury_kits` en High et xHigh (43 modèles, 0 échec) ; `lots.tscn` : `ra` (Standard, xHigh) et `cy` (xHigh) 0 écart, `u6` Standard cinq points sur la calandre et l'optique, hors des vitres.
- **Fusion de `main`** ([0d3b568](https://github.com/aqmtsoudage/Destruction-Fury/commit/0d3b568), Le Furieux `u8`) : conflits dans `docs/index.html` et ce journal, les deux côtés gardés. `u8` garde `intv` (`seeIn`, `sees_in`) et suit la règle commune ; ses vitres étaient déjà ouvertes. Refait ensuite : import Godot sans erreur, paquets 44 + 44, chargement web (4 cas), `cy_glass.py` ; web `u8` et `w2` en Standard, `u8` en xHigh, vitres brisées `u8` et `gt` ; Godot `lots.tscn` `u8` Standard (écart maximal 6 sur 255, sous le seuil de 24), `cockpit_match` `u8` xHigh Fury.
- **Limites.** Aucun essai sur iPhone, Mac ou vraie carte graphique ; aucun export refait. L'habitacle calculé est le même dessin pour tous, adapté aux cotes de chaque cabine : il ne reproduit pas les sièges de chaque modèle. En xHigh, l'habitacle montré est celui du modèle, encore en simples blocs sur les véhicules non repris.
- **Passation.** État Git : pull request vers `main`, fusion demandée par le propriétaire. Point à ne pas refaire : régler les vitres véhicule par véhicule. Prochaine action : regarder les vitres sur un téléphone réel en Standard.

## 23 décembre 2026 — L'Américain (u7) · Fourgon V8 de 1985, jouable sur Web et Godot

Claude Code · `feat/utilitaires-gmc-vandura` · base [028f789](https://github.com/aqmtsoudage/Destruction-Fury/commit/028f789) · Web et Godot · suite de l'entrée « Le Facteur (u1) »

- **Demande du propriétaire.** GMC Vandura G2500 fourgon standard, États-Unis 1985, V8 5.0, propulsion, crème et bordeaux, dans le groupe `util` créé par `u1`. Puis : « N'oublie pas les faux logo à la fin ».
- **Avant.** Trois utilitaires, `u1`, `u2`, `u3`. ID `u7` libre dans `main` et sur les branches distantes.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**, bloc `U7-BLOCK` : `U7Skin` (caisse), `U7_C` et `U7_G` (contours), `u7_dalle`, `u7_bout`, `u7_bar`, `u7_teintes`, `u7_x` (pièces), `rim_u7` (jante), `u7_logos` (faux logos), `u7_garniture`. Entrées `SPEC0`, `GAME`, `RK`, `EXH`. Lignes communes : `wheel` reconnaît le style `u7` ; `ht_body` accepte une caisse aux deux flancs différents (`dissym`, 0 par défaut) ; `hid_parts` appelle `u7_garniture` seulement si la fiche a la clé `dinarch`.
- **[tools/blender/fiches.py](tools/blender/fiches.py)** : la matière `paint_band` (second ton) passe au gris dans les vues grises. Sans effet sur les autres véhicules, qui n'en ont pas.
- **[docs/index.html](docs/index.html)** : `TYPES`, `VNAME`, `CATS`, `SIL`, `ENGP`, `ENGL`, `FLUSH` ; livrée 6 (bande de ceinture) dans le shader de peinture, `LU` et `playerLiv`, réservée aux véhicules qui ont la clé `band`.
- **Godot** : `vehicle_types.gd` (`REAL`, `NAMES`), `shop.gd` (`STATS`, `CATS`), `sound.gd` (`ENGP`), `silhouettes.gd`, `car_damage.gd` (`FLUSH`), `livery.gd` (`player`, `_lu`) et `car_paint.gdshader` (livrée 6). **[tools/dfv_package.py](tools/dfv_package.py)** : `u7` dans la liste.
- **[tools/regression/cockpit_fit.gd](tools/regression/cockpit_fit.gd)** : `side_glass` et `blocked` mesurent chaque flanc à part. Le test repliait les deux flancs l'un sur l'autre et signalait à tort la tôle du flanc plein. Seuils inchangés, contrôle plus strict.
- **Famille physique.** `cat` vaut `car` et `shape` `wagon`, comme `u1`. `util` n'existe que dans le catalogue. Aucun réglage global changé.
- **Faux logos inventés.** Tête de taureau au milieu de la calandre, « AMÉRICAIN » en bas du vantail gauche, « V8 » derrière les répétiteurs. Aucune marque réelle.
- **Poids.** 40 312 triangles en Standard, 113 861 en xHigh, 52 objets, 24 matières. `WHEELCLASH` 0 dans les deux qualités (188 et 204 pièces testées).
- **Mesures du modèle.** IoU sans antenne, butoirs, rétroviseurs ni filigrane : profils 0,9882 et 0,9888, face 0,9856, dos 0,9838, dessus 0,9865 (brut : 0,9825, 0,9835, 0,9712, 0,9628, 0,9840). Le dos reste sous 0,985. Lignes : médiane 5,1 mm, 92 % sous 10 mm ; cibles de 2 et 3 mm non atteintes, un pixel du plan fait 6,8 mm.
- **Banc.** Tableaux dans [guides/u7.md](guides/u7.md) et [guides/agents/utilitaires.md](guides/agents/utilitaires.md). Le banc web redonne les chiffres publiés de `u1` et `g1` avant de mesurer `u7`. Contre `g1` : 0-60 en 2,31 s au lieu de 2,59, rayon de 5,72 m au lieu de 2,32 à 15 km/h mais de 6,84 au lieu de 7,49 à 45 km/h, freinage 5,4 m au lieu de 5,2, vitesse maximale 161 km/h au lieu de 208.
- **Tests après fusion de `main` (43 véhicules).**
  - Paquets : 43 et 43 validés, quatre cas de chargement Web, `paint_check.py palette` sans erreur, import Godot sans erreur de script.
  - Générateur : `u7`, `u1`, `u2` et `u3` ré-exportés en Standard donnent les mêmes triangles que leurs paquets (ordre des triangles seul différent), `WHEELCLASH` 0.
  - Godot : `cockpit_fit` (`u7 u1 u2 u3 g1 dt`), `cockpit_match` (Standard Nawak, xHigh Fury, Low Classique), `fury_kits` en Standard et xHigh, `crush_box`, `wheel_damage` : OK. Parties Standard Classique au Stade, xHigh Nawak au Skatepark et Low Fury au Parking : bon modèle, aucune erreur de script.
  - Lots Godot (`lots.gd`) : 15 stades sur 15 sans écart (Standard Classique, xHigh Fury, Low Nawak) ; `u7` neuf passe de 84 à 19 dessins en Standard.
  - Gabarit, `g1` pour témoin : choc au Parking pour les deux, Skatepark 24 points sur 24 pour les deux, douze essais d'obstacles de `u7` réussis, quatre sauts sans retournement.
  - Web : parties Low Classique et Standard Nawak au Skatepark, Standard Classique au Stade, témoin `g1` en Low au Parking : 0 erreur, seul `/veh/std/u7.dfv.gz` chargé pour `u7`. `lots_web` : 9 états, 0 écart. Menu complet jusqu'à la partie en 390×844 et 360×740 avec les polices du jeu : les quatre utilitaires affichés, aucun nom coupé.
- **Tests avant cette fusion, même modèle.** Chocs avant, arrière, côté et pièces arrachées en Low et xHigh, Web et Godot : la tête de taureau part avec la calandre, aucune lettre ne flotte. Parties Web Fury en Standard et xHigh, Low Classique au Parking : 0 erreur. `cockpit_fit` sur les 41 véhicules d'alors. Menus des deux jeux en 1280×720 et 390×844. Bancs de conduite.
- **Passation.** Mission terminée côté modèle et intégration. État Git : PR brouillon vers `main`, fusion à la demande du propriétaire. Les PR `u4` (194) et `u5` (193) touchent les mêmes listes (`CATS`, `DEFAULT_IDS`, `FLUSH`, `vehicles_meta.gd`) : garder les deux côtés, puis relancer `pack_veh.py` et `dfv_to_glb.py` avec `IDS=u7`. Prochaine action : essai sur un vrai téléphone.
- **Limites.** Rendu logiciel seulement : aucun FPS, aucune mémoire, aucun iPhone ni Mac Intel mesuré ; multijoueur, son à l'oreille et rendu Godot Mobile non essayés. Aucune brochure constructeur consultée (sites refusés par le réseau de l'environnement). Couple réel, pont, deuxième, pneus et voies non sourcés.

## 23 décembre 2026 — L'Américain (u7) · Vitres avant claires et habitacle visible dès Standard

Claude Code · `feat/utilitaires-gmc-vandura` · base `18602f7` (fusion de `main` après les PR 198 et 199) · Web et Godot · suite de l'entrée « L'Américain (u7) »

- **Demande du propriétaire.** Vitres transparentes à l'avant, sièges visibles de Standard (définition plus grossière) à xHigh, puis fusion de la PR 195.
- **Avant.** Vitres de `u7` pleines en Low, Standard et High, habitacle commun affiché en xHigh seulement. Bras des rétroviseurs de `u7` rangés dans l'habitacle, donc invisibles sous xHigh.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**, bloc `U7-BLOCK` : `u7_cabine` (sièges, capot moteur, planche, volant, cloison, pilote ; plis, bourrelets, accoudoir, ceinture et compteurs en xHigh), clé `cabin` de `SPEC0` ; `u7_vitres` (vitres avant claires des rendus d'étude) ; bras de rétroviseur nommés `mir` dans `u7_x` ; `seat`, `dash`, `leg` ajoutés au contrôle `WHEELCLASH` de `u7`.
- **Web et Godot.** Le mécanisme commun de la Marmotte (`ra`) et du Déménageur (`u6`) est repris tel quel : `u7: 0,8` dans `CLAIR` ([docs/index.html](docs/index.html)) et `CLEAR` ([car_damage.gd](scripts/vehicle/car_damage.gd)), inscrit lors de la fusion `111e7db`. Un premier mécanisme propre à `u7`, écrit avant l'arrivée de celui de `main`, est abandonné. Aucune autre ligne de code du jeu.
- **Portée.** Standard, High et xHigh, `u7` seulement. Low garde ses vitres pleines. Vitre latérale et vitres arrière inchangées (avant la PR 201, voir plus bas). Aucun réglage de conduite ni de dégâts changé.
- **Poids.** Standard 40 312 → 40 888 triangles, xHigh 113 861 → 123 945 ; 54 et 55 objets, 25 matières, dans les limites. DFV 359 → 365 Ko et 952 → 1 027 Ko. `WHEELCLASH` 0 dans les deux qualités (213 et 277 pièces testées).
- **Dessins par voiture, Godot, après réunion en lots.** Neuve : 19 en Standard et 39 en xHigh, comme avant.
- **Défaut trouvé et corrigé.** L'habitacle ne se déforme pas : cloison et siège passaient à travers un flanc très enfoncé. Tôle écrasée mesurée dans le jeu, sièges et cloison recalés en deçà. Au choc maximal, un coin de siège paraît encore dans la tôle déchirée derrière la porte.
- **Tests Godot** (4.7, OpenGL logiciel), après fusion de `main`. `lots.gd` : 20 stades sur 20 sans écart (Low Nawak, Standard et High Classique, xHigh Fury). `cockpit_fit` (`u7 u1 u2 u3 u6 ra g1 dt`), `cockpit_match` (Standard Nawak, xHigh Fury, Low Classique), `fury_kits` en High et xHigh, `crush_box`, `wheel_damage` : OK. Parties Standard Classique au Stade, xHigh Nawak au Skatepark et Low Fury au Parking : bon modèle, aucune erreur de script. Gros plans abîmé et toit écrasé au maximum en Standard ; les mêmes en xHigh avant la fusion, avec le même modèle.
- **Tests Web** (Chromium, rendu logiciel), après fusion. Parties Low Classique et Standard Nawak au Skatepark, Standard Classique et High Fury au Stade : 0 erreur ; vue cockpit sans second habitacle. `lots_web` : `u7` en Standard et xHigh, `g1` en Standard, 27 états, 0 écart ; `u7` neuf en Standard reste à 13 dessins. Gros plans Standard et xHigh.
- **Paquets et générateur** : `test_dfv_packages.py` et `test_web_vehicle_packages.js` OK, 44 véhicules par qualité. Générateur fusionné : `u7` (Standard, xHigh) et `u6` (Standard) redonnent les mêmes triangles que leurs paquets ; `ra` (Standard) à 12 triangles de garniture près, 20 avec le générateur de `main` seul.
- **Images** : fiche et vignette du menu, planche et contrôles refaits avec les vitres claires.
- **Limites.** Rendu logiciel : aucun FPS, aucun iPhone ni Mac mesuré, rendu Godot Mobile non essayé. Forme et couleur de l'habitacle non sourcées. Mesures de recouvrement de l'entrée précédente non refaites : caisse inchangée.
- **Reprise après [PR 200](https://github.com/aqmtsoudage/Destruction-Fury/pull/200) (`u8`) et [PR 201](https://github.com/aqmtsoudage/Destruction-Fury/pull/201) (vitres de tous les véhicules).** `CLAIR` et `CLEAR` sont devenus de simples listes : `u7` y est inscrit, sa limite de 0,8 m n'existe plus. Effet de la règle commune sur `u7` : vitre latérale et vitres arrière à 70 % au lieu de pleines, habitacle calculé en Low. `open_windows.py` : aucune vitre de `u7` à découper, paquets inchangés. Conflits dans les listes, les métadonnées, les guides et ce journal : les deux côtés gardés, 45 véhicules.
- **Essais refaits sur cette version.** Paquets 45 + 45, chargement Web (4 cas), import Godot sans erreur. Godot : `lots.gd` 10 stades sur 10 sans écart (Standard, xHigh Fury), `cockpit_fit` (`u7 u8 u6 ra g1`), `cockpit_match` ×3, `fury_kits` High et xHigh, `crush_box`, `wheel_damage`, parties Standard Classique, xHigh Nawak et Low Fury, gros plans abîmés Standard et xHigh. Web : `lots_web` `u7` Standard 9 états sans écart, gros plans Low, Standard et xHigh, parties Standard Nawak et xHigh Classique au Stade.
- **Passation.** État Git : PR 195 vers `main`, fusion demandée par le propriétaire. Pour l'habitacle visible dès Standard sur un autre véhicule : voir [vehicules.md](guides/agents/vehicules.md). Prochaine action : essai sur un vrai téléphone.

## 23 décembre 2026 — Balèze (rm) · Modèle sous les limites de poids, vitres avant claires, sièges visibles dès Standard

Claude Code · `claude/friendly-hopper-g11ej9` · base [efd211a](https://github.com/aqmtsoudage/Destruction-Fury/commit/efd211a) (`main`) · web et Godot · suite de l'entrée « Balèze (rm) » du 22 décembre

- **Avant.** 86 360 triangles en Standard et 267 934 en xHigh, 62 objets, 24 matières. Toutes les vitres étaient du verre fixe opaque ; habitacle sans vrais sièges, caché sauf en xHigh.
- **Poids.** 49 821 triangles en Standard, 147 279 en xHigh, 51 objets, 24 matières, habitacle compris, vitres ouvertes par `open_windows.py` (limites : 50 000 / 150 000, 55, 25). Paquets web : 767 → 471 ko et 2 209 → 1 278 ko.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**
  - `RmCab`, `RmBed`, `RmGate`, `RmBar`, `RmBpr`, `rm_sheet` : tôles et pare-chocs simplifiés ; `rm_x` : petites pièces (arrondis, joints, calandre, feux, échappement) moins découpées, projecteurs et filet de jour réunis en un feu par côté.
  - `rm_cach` (nouvelle) : les facettes jamais visibles du dehors, repérées par rayons, sont fondues en grands triangles. Rien n'est retiré : pas de jour quand une pièce s'arrache. `rm_join` (nouvelle) réunit des pièces de même matière.
  - `RmBed.BX` : la boîte de maillage s'arrêtait sur la tôle avant de la benne ; en Standard, le bas du panneau manquait par endroits. Boîte élargie, panneau complet dans les deux qualités.
  - `rm_siege`, `rm_cabine` (nouvelles) : garnissage sombre sous la tôle, planche de bord, console, deux sièges baquets, banquette arrière, volant et pilote ; sections réduites en Standard, plus fines en xHigh.
  - Fiche `rm` : `cabin`, `glassx` (pare-brise et vitres de portes avant brisables), `fusmat`, `clair`. Nouvelle clé facultative `clair` : les vitres n'assombrissent plus l'habitacle dans l'occultation. `ml_fil` et `rm_half` : paramètre `da`, valeur par défaut inchangée.
- **Vitres et habitacle.** `rm` ajouté à `CLAIR` dans [docs/index.html](docs/index.html) et à `CLEAR` dans [car_damage.gd](scripts/vehicle/car_damage.gd) : règle commune des vitres (entrée « Vitres » du 23 décembre), habitacle modélisé visible en Standard, High et xHigh. Low montre l'habitacle calculé par la vitre.
- **Fiches** du menu refaites. **Guide** : [vehicules.md](guides/agents/vehicules.md) (`rm` retiré des dépassements).
- **Fidélité au plan** (500 px/m), xHigh / Standard. IoU face 0,9915 / 0,9911, arrière 0,9927 / 0,9923, profil 0,9923 / 0,9922, dessus 0,9946 / 0,9945 ; avant l'allègement 0,9913, 0,9925, 0,9928, 0,9945. Lignes à 10 mm ou moins : 94, 91, 86, 82 % en xHigh, 94, 91, 86, 79 % en Standard (avant : 94, 91, 87, 80 %).
- **Tests.**
  - Comparaison par rayons des deux qualités, huit directions : plus de trou de carrosserie en Standard ; xHigh contrôlé de même face au modèle précédent.
  - Web (Chromium, rendu logiciel) : les quatre qualités neuves, chocs avant, latéral et tonneau en Standard, latéral en xHigh, partie réelle en Standard avec vue cockpit : 0 erreur de page. `lots_web.js ids=rm`, q=1 et q=3 : 9 états, 0 écart chacun.
  - Godot 4.7 (Compatibility, OpenGL logiciel, copie hors dépôt, textures réduites) : Standard et xHigh neuf, trois chocs en Standard, 0 `SCRIPT ERROR`. `cockpit_fit.gd` : OK. `lots.tscn ids=rm q=1` : 5 stades, 0 écart.
  - `CHECKW=1` : `WHEELCLASH` 0 dans les deux qualités. `test_dfv_packages.py` et `test_web_vehicle_packages.js` : validés.
  - `my` (Standard) : mêmes triangles qu'avec le générateur de `main`. Aucun autre paquet touché.
  - FPS web, avant → après (Stade, huit `rm`, trois chocs chacun, 960 × 600, rendu logiciel sans carte graphique, valeurs utiles en comparaison seulement) : Standard 0,58 et 0,59 → 0,62 et 0,58 ; xHigh 0,28 → 0,39 (une mesure chacun).
  - Après fusion de `main` (`u6`, `u7`, `u8`, `pk`, règle commune des vitres), refaits : web neuf et choc latéral en Standard, neuf en xHigh, 0 erreur de page ; `lots_web.js` q=1 et q=3, 9 états, 0 écart ; paquets 45 + 45 et chargement web (4 cas) ; Godot neuf en Standard et xHigh, 0 `SCRIPT ERROR` ni `SHADER ERROR` ; `cockpit_fit.gd` : OK ; `lots.tscn ids=rm q=1` : 5 stades, 0 écart. Les autres essais et les FPS datent d'avant cette fusion.
- **Limites.** Non vérifié sur iPhone, sur une vraie carte graphique ni en rendu Mobile de Godot. Dans Godot, pare-brise blanc de face au Stade : reflet du ciel du verre commun, `ra` donne la même image. Dans Godot, le choc latéral le plus fort laisse voir des bandes noires sur les portières ; le modèle précédent donnait déjà la même image.
- **Prochaine action.** Aucune sur `rm`.

## 23 décembre 2026 — Le Chantier (u4) · Portes arrière et coulissante arrachables, face avant refaite, sièges visibles dès Standard

Claude Code · `feat/utilitaires-trafic-ii` · base [a11e50b](https://github.com/aqmtsoudage/Destruction-Fury/commit/a11e50b), puis `main` [fae91c6](https://github.com/aqmtsoudage/Destruction-Fury/commit/fae91c6) · Web et Godot · suite de l'entrée « Le Chantier (u4) · Fourgon tôlé court »

- **Demande du propriétaire.** « Fais arracher les porte arrière et coulissante. Travail correctement la face avant notamment les phare. Intégre les sièges intérieur visible de standard (définition plus grossière) à XHigh puis pr et fusion ».
- **Avant.** Portes arrière et coulissante soudées à la caisse. Optiques plates, collées au plan et non aux photos, sans cuvette ni glace. Habitacle visible en xHigh seulement, en simples blocs.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**, bloc `U4-BLOCK` et fiche `u4` :
  - Face avant : `u4_phare` (cuvette, réflecteur strié, ampoule, glace claire), `u4_cligno` (orange à stries), `u4_nid`, `u4_barre` (prise d'air et grilles basses à lames), `u4_ecusson`. Contour des optiques repris sur les photos.
  - `U4_PAN`, `u4_soute` : contours des ouvrants sur leurs joints, doublures des trois portes, soute à plancher en contreplaqué, cloison et passages de roue.
  - `u4_cabine`, `u4_coussin` : siège conducteur et banquette deux places à appuie-tête, plus grossiers en Standard.
  - Export commun, clés facultatives sans effet pour les autres : `pan`, `hidmat` (pièces cachées ramenées à des matières déjà employées), `verres` (opacité `a` des glaces) ; occlusion du groupe `bay`.
- **[docs/index.html](docs/index.html)** : `panDefs`, `cutPan` (contour convexe par demi-plans), `buildV` (`hang` : axe des portes ; seuils `slide` et `leaf` dans `PK` ; pièces cachées et habitacle réunis en un maillage ; boîte noire remplacée par la soute), `reveal`, `dropPanel` (chaque porte perce sa propre tôle), `vMat` (glace transparente), `vScale` (`pan`).
- **Godot** : [car_damage.gd](scripts/vehicle/car_damage.gd) (`_pan_defs`, `_hang`, `_panel`, `_setup_hid`, `_merge_int`, `_merge_hid`, `_reveal_hid`, `_reveal_engine`, `_add_panel`, `_sup_build`, `_animate_loose`), [panel_cut.gd](scripts/vehicle/panel_cut.gd) (`_one`, `_pass_on`), [car_mats.gd](scripts/vehicle/car_mats.gd) (`v_mat`), [tools/dfv_to_glb.py](tools/dfv_to_glb.py) (`pan` dans les cotes mises à l'échelle).
- **Comportement en jeu.** Jeu, ouverte, puis arrachée, avec les seuils existants des portes et du coffre. Points de vie, masse, couple, adhérence et élimination inchangés. Low : vitres opaques, glace de phare non dessinée.
- **Défauts trouvés et corrigés.**
  - Godot : la tôle percée se confondait avec la porte et scintillait ; elle recule de 12 mm (`back`).
  - Godot Compatibility lit les couleurs de sommets en sRGB : la soute sortait trop sombre. Conversion pour les modèles à clé `pan` seulement.
  - Godot : la vue cockpit gardait des pièces d'habitacle libérées ; liste remise à jour par `_merge_int`.
  - Web : la transparence de la glace était réglée après un `return`, donc jamais.
- **Fusion de `main`** (`u6`, `u7`, `u8`, vitres communes) : mécanismes de `main` gardés pour les sièges et les vitres (`intv`, `sees_in`, `seeIn`), le mien (`ivis`) retiré. Listes communes : `u4` entre `u3` et `u6`, 46 véhicules.
- **Exports.** Standard 48 407 → 49 478 triangles, 55 objets, 25 matières ; xHigh 134 498 → 146 215, 54 objets, 25 matières. `CHECKW=1` : WHEELCLASH 0 sur 53 objets dans les deux qualités. Autres paquets identiques à `main`.
- **Mesures contre le plan.** Silhouette inchangée : profil 0,990, dessus 0,989, face 0,964, dos 0,953. Contours : médiane 4,6 mm (4,2 avant), moyenne 8,6 mm (7,7), 76 % des points sous 10 mm (79). La baisse vient des optiques, qui suivent les photos et s'écartent du plan de 35 mm au plus. **Cible du projet toujours non atteinte.**
- **Essais après la dernière fusion.**
  - `test_dfv_packages.py` 46 + 46 et `test_web_vehicle_packages.js`, quatre cas : OK. Import Godot : 0 erreur.
  - Web (Chromium, rendu logiciel) : chocs arrière et droit croissants en Standard, droit en xHigh ; battants, coulissante et porte avant droite passent par jeu, ouverte, arrachée. 0 erreur de page.
  - Godot 4.7 (Compatibility, OpenGL logiciel) : mêmes chocs en Standard, droit en xHigh ; battants et coulissante arrachés, 0 `SCRIPT ERROR`. La porte avant droite reste ouverte après le troisième choc.
  - `cockpit_fit.gd` (High et xHigh), `cockpit_match.gd` (Standard Nawak), `fury_kits.gd` (xHigh), `crush_box.gd` (Low), `wheel_damage.gd` : OK. `lots.tscn` Standard Classique : 5 stades, 0 écart, 104 → 21 dessins neuve.
  - Menu web en Low, de la sélection à la partie : 0 erreur, seul le paquet `u4` attendu demandé pour lui.
  - Fiches du menu, planches et zébrures refaites et regardées.
- **Essais avant la fusion, non rejoués.** Web en Low, vue cockpit web en Standard et xHigh, `lots_web.js` Low, Standard et xHigh (0 écart), témoin `g1` web ancien contre nouveau ; Godot : ouvrants en Low, `roof_crush`, partie Fury et Nawak, lots Low et xHigh.
- **Écart entre les jeux.** La soute paraît plus sombre sous Godot que sur le web.
- **Limites.** Rendu logiciel seulement : aucun FPS, aucune mémoire, aucun iPhone ni Mac Intel mesuré ; rendu Godot Mobile (Vulkan) et multijoueur non testés. Forme et couleur de l'intérieur d'après photos, sans cotes.
- **Passation.** PR 194 vers `main`, fusion demandée par le propriétaire. Prochaine action : essai sur un vrai téléphone.

## 23 décembre 2026 — La Turinoise (d1) · Modèle sous les limites de poids, aspect inchangé

Claude Code · `claude/intelligent-hypatia-x4uf2y` · départ [066b132](https://github.com/aqmtsoudage/Destruction-Fury/commit/066b132), repris sur [3c39ffa](https://github.com/aqmtsoudage/Destruction-Fury/commit/3c39ffa) (`main`) · Web et Godot, modèle seul · suite des entrées « La Turinoise (d1) » du 22 décembre

- **Demande du propriétaire.** Alléger d1 sans changer son aspect, déjà validé : un niveau de subdivision de moins sur sa seule fiche en gardant les plis nets, matières voisines jointes, sièges gardés en xHigh et remplacés par des blocs en Standard. Silhouette, optiques, lignes, pièces détachables et données de jeu intouchées.
- **Poids** (comptés dans les .glb, hors roues ; limites 50 000 / 150 000 triangles, 55 objets, 25 matières).

  | | Triangles | Objets | Matières | DFV (octets) | GLB (octets) |
  |---|---:|---:|---:|---:|---:|
  | Standard avant | 42 866 | 69 | 28 | 351 979 | 2 084 852 |
  | Standard après | 40 662 | 54 | 24 | 334 875 | 1 883 472 |
  | xHigh avant | 253 290 | 69 | 28 | 1 654 449 | 8 593 976 |
  | xHigh après | 141 426 | 55 | 25 | 997 136 | 4 795 732 |

  En xHigh : peinture de caisse 136 056 → 55 386, garniture noire 39 752 → 17 992, vitres 13 184 → 3 750.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**
  - `subdiv_mix` (nouvelle), appelée par `subdiv_body` si la fiche porte `xqmix` : caisse au niveau de subdivision inférieur, gardée au niveau complet là où l'ombrage s'écarterait de plus de `xqmix` degrés (arêtes, lèvres d'ailes ; 4 201 faces sur 23 624 pour d1). Vitres et bas de caisse noir toujours réduits. Les sommets gardés sont ceux de l'ancienne caisse. Sans la clé, rien ne change.
  - `d1_spec` : `xqmix=2.5` et `fusmat` (doublures de porte réunies en `dcard`, `trim` de l'habitacle en `dark`, panneau de console en `d1quilt` ou `d1cloth`, aiguilles en `suit`, `dark` et fond de calandre, `dark` du bouclier en `trim`).
  - `d1_cabin` : sièges et banquette en blocs en Standard ; sièges xHigh inchangés.
- **Essais écartés.** Un niveau de moins partout : ombrage de la peinture à 8,2° de l'ancien au 99e centile, contre 4,5° retenu. Jonctions `d1fuel` → `chrome` (trappe noircie), `dark` → `trim` sur les pièces fixes (joints et poignées noircis), `dashm` → `dark` (dessus de planche de bord assombri, vu à travers le pare-brise en xHigh), `dark` → `bare` ou l'inverse dans les passages de roue (doublure éclaircie ou noircie sur le web, aile arrachée).
- **Paquets** : `docs/veh/{std,xq}/d1.dfv.gz`, `assets/vehicles/d1.glb`, `assets/vehicles/xq/d1.glb`. `vehicles_meta.gd` inchangé. `open_windows.py` (règle commune des vitres) ne trouve rien à ouvrir. Fiche du menu non refaite : mêmes rendus Blender.
- **Guides** : [guides/d1.md](guides/d1.md) (poids, clés), [guides/agents/vehicules.md](guides/agents/vehicules.md) (`xqmix`, d1 retirée des dépassements).
- **Mesures avant/après, mêmes vues** (conteneur, rendu logiciel, Standard = q1, xHigh = q3)
  - Silhouettes superposées, 4 vues à 400 px/m : Standard 0 pixel d'écart ; xHigh IoU 0,99983 à 0,99996 (24 à 61 pixels). IoU au plan : Standard inchangé, xHigh à 0,0001 près.
  - Surface xHigh : 0,39 mm d'écart au 95e centile.
  - Dessins : Godot 98 → 95 en Standard, 106 → 100 en xHigh ; primitives xHigh 365 190 → 260 682. Web xHigh : triangles 312 902 → 171 558.
  - Vues neuves (flancs et reflets rasants, avant, arrière, calandre, habitacle), vitres fendues et brisées, cockpit : Standard identique, sauf le fond des niches du bouclier et de la calandre, un peu plus clair (26/255 au plus sur le web). xHigh : arêtes et légères ondulations du reflet ; reflet un peu plus doux au bord des vitres latérales (rendu Blender).
  - Chocs avant, arrière, côté, coin, tonneau, gros, arrachement, dans les deux jeux et les deux qualités : mêmes pièces perdues, 0 erreur. Avant, côté et arrachement (et coin sur le web Standard) refaits après la reprise de `main`.
- **Tests** : paquets, chargement web (4 cas), import Godot 0 `SCRIPT ERROR`, `cockpit_fit` d1, `fury_kits` q2 et q3, `cockpit_match` nawak et fury, `lots_web.js` q1 (9 états) et `lots.tscn` q1 (5 stades) sans écart, WHEELCLASH 0. `g1` et `ec` réexportés en xHigh avec l'ancien et le nouveau script : identiques.
- **Vu en passant, non corrigé** : sur le web, le châssis commun est gardé en cache (`UBG`) à la première voiture construite ; si elle l'est avant l'arrivée de son paquet, `V.bot` manque et les traverses restent plus fines jusqu'au rechargement. Reproduit avec l'ancien modèle : l'allègement n'y est pour rien.
- **Limites** : images par seconde, iPhone, Mac, carte graphique réelle et rendu Mobile de Godot non mesurés.
- **Passation** : modèle fini, rien en cours. Compte d'objets à la limite en xHigh (55) : toute pièce ajoutée doit en joindre une autre.

## 22 décembre 2026 — Le Colosse (u5) · Grand fourgon tôlé de la catégorie Utilitaires

Claude Code · `feat/utilitaires-sprinter-ii` · base [7957751](https://github.com/aqmtsoudage/Destruction-Fury/commit/7957751) (mission commencée sur 5f80591, resynchronisée sur b1a6d4a puis 7957751) · Web et Godot · suite de « Le Facteur (u1) »

- **Demande du propriétaire.** Sprinter II W906 première phase de 2008, fourgon tôlé moyen à toit surélevé, propulsion, roues arrière simples, gris acier, ID `u5`. En cours de mission : « faux logo identique au Classe G 63 ».
- **Avant.** Catégorie Utilitaires réduite à `u1`. ID `u5` libre dans `main` et sur toutes les branches distantes, réservé dans la liste de travail.
- **Désignation verrouillée.** 315 CDI (BM 906.633, OM646, 110 kW). Le 316 CDI demandé « si attesté » n'existe qu'à partir du printemps 2009 (OM651) : écarté. Sources, cotes et rejets dans [guides/u5.md](guides/u5.md).
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**, bloc `U5-BEGIN` … `U5-END` : `U5Skin` (caisse continue, panneaux, plis et nervures dans le champ), `U5_C` (contours relevés sur la brochure), `hullfix_u5`, `u5_x` (pièces), `u5_cabine`, `rim_u5`. Entrées `SPEC0`, `GAME`, `RK`, `EXH`.
- **Code commun touché**, sans effet pour les autres véhicules : `wheel` reconnaît `u5` ; `ht_corner` appelle `ncoin` et `nfin` seulement si la caisse les définit ; `ml_star` prend un nombre de segments facultatif (40 par défaut, comme avant) ; l'export écrit la clé `vol` si la fiche la déclare.
- **Volumes de choc `vol`.** Les boîtes de choc se mesuraient sur les vitres. Sur un fourgon sans vitres arrière, la boîte de l'habitacle s'arrêtait derrière la cabine. `vol` déclare la cabine et le chargement ; lu par `scale_header` et `convert` de [tools/dfv_to_glb.py](tools/dfv_to_glb.py), par `vScale` et `vBoxes` de [docs/index.html](docs/index.html).
- **[docs/index.html](docs/index.html)** : `TYPES`, `VNAME`, `CATS` (groupe `util` de `u1`, ordre par masse), `SIL`, `ENGP`, `ENGL`, `FLUSH`. **Godot** : `vehicle_types.gd` (`REAL`, `NAMES`), `shop.gd` (`STATS`, `CATS`), `sound.gd` (`ENGP`), `silhouettes.gd`, `car_damage.gd` (`FLUSH`). **[tools/dfv_package.py](tools/dfv_package.py)** : `u5` dans la liste.
- **Paquets.** `docs/veh/{std,xq}/u5.dfv.gz`, `assets/vehicles/u5.glb`, `assets/vehicles/xq/u5.glb`, `vehicles_meta.gd` et les deux index par les scripts ; `rim_u5.jpg` ; fiches `u5.webp`, `u5_v.webp` et leurs `.res`. Aucun autre paquet changé (empreintes Git comparées).
- **Tablier.** Calandre arrachée, les jambes du pilote se voyaient par la baie : tôle ajoutée entre moteur et cabine.
- **Mesures du modèle.** IoU : profil 0,9951, face 0,9916, dos 0,9871, dessus 0,9929. Contours à 800 px/m : médiane 1,2 mm, moyenne 3,0 mm, 90 % sous 6,7 mm ; 14 pièces sur 30 dépassent la cible de 3 mm de moyenne, liste dans le guide.
- **Banc de conduite**, même scénario que `u1`, `g1`, `p9`, `pk` et `ct` : tableau dans [guides/agents/utilitaires.md](guides/agents/utilitaires.md). `u5` : 0-60 en 3,03 s, rayon 7,22 m à 15 km/h, 16 % de vie perdue de face contre `g1`, 54 % contre `ct`.
- **Essais sur les paquets définitifs.**
  - Paquets : `WHEELCLASH` 0 dans les deux qualités (76 et 80 objets), 41 + 41 validés, quatre cas de chargement web, `lots_web ids=u5` neuf états et 0 écart, import Godot sans erreur.
  - Code commun de Blender : `ml` et `ec` exportés en Standard avec le script de `main` puis celui de la branche. Triangles, normales et occlusion identiques ; seul l'ordre des sommets change, comme entre deux exports du même script.
  - Godot sans affichage : `cockpit_fit`, `cockpit_match` (Low Classique, Standard Nawak, xHigh Fury), `fury_kits` 2 et 3, crevaison et perte de roue en Low et xHigh.
  - Arènes, `u5` et `g1` en témoin léger : parties à huit voitures au Parking et au Skatepark, aucune sortie, aucun tonneau au Skatepark ; au Parking, une voiture arrêtée 4 s dans la partie de `u5`. Skatepark : 21 essais d'obstacles, tour complet de 24 points, saut lancé à 40 m/s avec 15° d'assiette au plus. Partie Fury xHigh au Skatepark.
  - Godot avec affichage logiciel : fiche et garage Classique, Fury et Nawak montrent `u5` ; vues poursuite et cockpit au Parking en Classique Standard et Fury xHigh.
  - Web : onglet Utilitaires, fiche, garages des trois modes, écran téléphone, partie Fury au Parking, partie Nawak au Skatepark, quatre caméras dont le cockpit. 0 erreur de page.
  - Chocs avec le tablier : Web xHigh avant, rétroviseur et petit choc latéral ; Godot xHigh avant. Plus de jambes visibles par la calandre arrachée, 0 erreur.
- **Essais faits avant la pose du tablier, non rejoués** : treize chocs Godot et onze chocs web, en Low et en xHigh. 0 erreur, images relues.
- **Échec connu.** `crush_box` standard échoue avec `u5` : à 9 m du mur, le véhicule de 8,2 m part déjà sur le talus du Stade. Avec 16 m d'élan, cinq passages sur cinq sont bons. Script du dépôt inchangé.
- **Note dépassée relevée.** `parking.gd choc` attend un arrêt sur l'îlot (x < 14) ; `jp`, `g1`, `u1` et `u5` le franchissent tous (x de 23,5 à 25,3). Sans rapport avec `u5`, non modifié.
- **Documentation.** [guides/u5.md](guides/u5.md), planches [u5.jpg](guides/vehicules/u5.jpg) et [u5-controles.jpg](guides/vehicules/u5-controles.jpg), ligne et colonne `u5` du guide Utilitaires, nombre de véhicules dans AGENTS.md et README.md.
- **Limites.** Rendu logiciel seulement : aucun FPS, aucune mémoire, aucun iPhone ni Mac Intel mesuré. Boîte et pont estimés. Portes arrière et porte coulissante solidaires de la caisse. Emblème très proche de l'étoile réelle, voulu par le propriétaire.
- **Fusion de `main`** ([028f789](https://github.com/aqmtsoudage/Destruction-Fury/commit/028f789) : `u2`, `u3`, voitures en lots dans Godot). Conflits sur les listes du catalogue, les index, `vehicles_meta.gd`, `blend_cars.py`, le tableau Utilitaires et ce journal : les deux côtés gardés, 43 véhicules. Rejoué ensuite :
  - paquets 43 + 43, quatre cas de chargement web, import Godot sans erreur ; bloc `u5` de `vehicles_meta.gd` et `u5.glb` régénérés à l'identique ;
  - export Standard de `u5` avec le `blend_cars.py` fusionné : mêmes triangles, `WHEELCLASH` 0 ;
  - `lots.gd` avec `u5` (Standard Classique, xHigh Fury, Low Nawak) : 15 stades sans écart ;
  - web : onglet Utilitaires `u1`, `u2`, `u3`, `u5`, fiche et garages des trois modes ;
  - Godot : `cockpit_match` xHigh Fury, crevaison et perte de roue en Low, chocs avant et latéral en Low, partie Nawak au Parking sans sortie. `u5` y reste le nez au mur, comme `g1` : le banc tient l'accélérateur à fond.
- **Seconde fusion de `main`** ([335b191](https://github.com/aqmtsoudage/Destruction-Fury/commit/335b191) : `u6`, `ra` refaite, vitres claires communes, garage en deux pages). Mêmes listes en conflit, les deux côtés gardés, 44 véhicules. Essais dans l'entrée suivante.
- **Troisième fusion de `main`** ([0d3b568](https://github.com/aqmtsoudage/Destruction-Fury/commit/0d3b568) : `u8`, `pk` allégé, clés `gate` et `intv`). Mêmes listes en conflit, réunies ; 45 véhicules.
- **Quatrième fusion de `main`** ([fae91c6](https://github.com/aqmtsoudage/Destruction-Fury/commit/fae91c6) : `u7`, vitres de tous les véhicules). Mêmes listes en conflit, réunies ; 46 véhicules.
- **Cinquième fusion de `main`** ([7a0da83](https://github.com/aqmtsoudage/Destruction-Fury/commit/7a0da83) : `u4`, `rm` allégé, clés `pan` et `bay`). Mêmes listes en conflit, réunies ; 47 véhicules.
- **État Git.** Branche `feat/utilitaires-sprinter-ii`, PR brouillon vers `main`, non fusionnée.
- **Prochaine action.** Relecture du propriétaire sur la PR brouillon ; essai sur appareil réel.

## 23 décembre 2026 — Le Colosse (u5) · Portes du chargement qui s'ouvrent et s'arrachent, vitres claires, sièges visibles dès Standard

Claude Code · `feat/utilitaires-sprinter-ii` · base [52e9af6](https://github.com/aqmtsoudage/Destruction-Fury/commit/52e9af6) (`main` 7a0da83 fusionnée) · Web et Godot · suite de « Le Colosse (u5) »

- **Demandes du propriétaire.** « Fais pour les porte arrière et coulissant », « Fais les vitre transparente à l'avant », « Intégre les sièges intérieur visible de standard (définition plus grossière) à XHigh puis pr et fusion ».
- **Avant.** Battants arrière et coulissante solidaires de la caisse : ils se déformaient sans s'ouvrir. Vitres opaques en Standard, cabine visible en xHigh seulement ; une plaque noire derrière les vitres de porte la cachait encore.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**, bloc `U5` : `U5_PORTES` (contours des trois portes, donnés à la clé commune `pan`), `u5_soute` (parois, plancher, passages de roue, cloison et marche dans le groupe caché `bay` ; doublures `dinR1`, `dinL2`, `dinR2`), appelée par `hidfix`, `u5_cabine` (cloison en trois pans qui suivent la caisse ; en xHigh, bourrelets, tiges d'appuie-tête et accoudoir), `u5_x` (plaque des vitres de porte réduite à un cadre). Code commun : `HtKit.patch` accepte plusieurs trous.
- **Portes.** Mécanisme commun arrivé avec `u4` (`pan`, `bay`), utilisé tel quel : découpe, seuils, jeu, ouverture. Un premier mécanisme propre à `u5` (clé `ouv`), écrit avant la fusion de `u4`, a été retiré avant livraison.
- **Chute des grandes portes.** `dropBig` et `big` dans [docs/index.html](docs/index.html), `BIG_DOOR` et `_drop_big` dans [car_damage.gd](scripts/vehicle/car_damage.gd) : une porte de plus de 2,5 m de haut tourne autour de son milieu et finit à plat (`fl` dans `updDebris`, paramètre `flat` de `Fx.add_debris` dans [fx.gd](scripts/fx/fx.gd)). Avant, elle restait plantée debout, à moitié dans le sol. Seul `u5` dépasse ce seuil.
- **Vitres et cabine.** Clé commune `intv` : verre vraiment transparent et cabine modélisée visibles dès Standard. Opacités de la règle commune des vitres (14 % devant). En Low, cabine calculée par le shader commun.
- **Ombre des flancs (web).** Peinture à deux faces : l'ombre propre dessinait un quadrillage sur les grands flancs. Pour `u5`, l'ombre de la caisse et des panneaux se prend sur les faces arrière, comme en Low. Il en reste une trace légère sur une porte entrouverte.
- **Paquets.** `docs/veh/{std,xq}/u5.dfv.gz`, `assets/vehicles/u5.glb`, `assets/vehicles/xq/u5.glb`, bloc `u5` de `vehicles_meta.gd`. Standard 49 972 triangles, 54 objets, 25 matières ; xHigh 149 664, 54, 25. Aucun autre paquet changé.
- **Guides.** [u5.md](guides/u5.md), [degats.md](guides/agents/degats.md) et [utilitaires.md](guides/agents/utilitaires.md) : `pan` vaut aussi pour `u5`, règle des grandes portes.
- **Essais sur cette version** (rendu logiciel) :
  - export officiel : `WHEELCLASH` 0 dans les deux qualités (76 et 80 objets) ; paquets 47 + 47 ; chargement web (4 cas) ; import Godot 0 erreur ;
  - portes ouvertes puis tombées, cabine de face et de côté : web et Godot, Low, Standard et xHigh ; porte avant arrachée en Standard ; portes posées à plat au sol en Standard ;
  - trois chocs espacés dans Godot : la porte pend dès le premier, part au troisième. Le premier passage a bloqué sur une erreur du script d'essai (champ `hg` de l'ancien mécanisme), corrigée puis rejouée ;
  - chocs web : 7 en Standard, 3 en xHigh, 3 en Low ; chocs Godot : 7 en Standard, 4 en xHigh, 4 en Low. 0 erreur, images regardées ;
  - lots : web Standard 9 états ; Godot Classique Standard, Nawak Low, Fury xHigh, 5 stades chacun ; 0 écart ;
  - `cockpit_fit` ; partie Nawak au Parking (`cockpit_match`) ; menu et fiche sur téléphone émulé ;
  - autres véhicules, géométrie neuve, choquée et portes ôtées, `main` contre cette version : Godot Standard, 46 identiques ; Godot Low et xHigh, 43 identiques dans chaque qualité, `ji` et `s5`, avec `ht` en Low et `rv` en xHigh, différents au premier passage puis identiques 2 fois sur 2 une fois isolés (tirage du banc sous charge) ; web Standard, 45 identiques, `a6` identique 3 fois sur 3 isolé.
- **Essais d'une version précédente, non refaits** : comparaison web des autres véhicules en Low et xHigh ; `fury_kits` High et xHigh ; roues Low et xHigh ; parties Fury et Classique ; Skatepark web.
- **Mesures non refaites.** IoU et contours : la caisse et les pièces extérieures n'ont pas changé. Banc de conduite : masse, volumes de choc et réglages inchangés.
- **Limites.** Rendu logiciel seulement : aucun FPS, iPhone, Mac Intel ni carte graphique réelle. Rendu Mobile de Godot et multijoueur non essayés. 28 triangles de marge en Standard. La fiche du menu garde des vitres teintées.
- **Fusion suivante de `main`** ([48721f6](https://github.com/aqmtsoudage/Destruction-Fury/commit/48721f6), `d1` seul) : conflit dans ce journal uniquement, les deux entrées gardées. Aucun fichier du jeu commun aux deux branches n'a changé ; bancs non rejoués, paquets et import revérifiés.
- **État Git.** Branche `feat/utilitaires-sprinter-ii`, PR 193 vers `main`, fusion demandée par le propriétaire.
- **Prochaine action.** Essai sur appareil réel.

## 23 décembre 2026 — Zouzouki Jimmi (ji) · Modèle sous les limites de poids, vitrage de caisse, vrais sièges

Claude Code · `claude/bold-heisenberg-zujdr0` · base [fae91c6](https://github.com/aqmtsoudage/Destruction-Fury/commit/fae91c6) (`main`), travail commencé sur [028f789](https://github.com/aqmtsoudage/Destruction-Fury/commit/028f789) · Web et Godot · suite de l'entrée « Chamois (ji) · Caisse, faces avant et arrière refaites sur plan coté »

- **Demande du propriétaire.** Alléger `ji` sans changer son aspect, passer le verre en vitrage de caisse (`glassx`), lui donner deux sièges avant et une banquette d'après photos, même facture que `w2`. Silhouette, optiques, lignes, pièces détachables et données de jeu inchangées.
- **Avant.** Verre exporté en `static`, donc opaque ; intérieur en simples blocs. Le poids venait surtout de faux « plis francs » : `keep` gardait la grille la plus fine partout où deux volumes de la surface se frôlent à plat (bas de porte, bas de caisse, bas du pare-chocs avant).

  | | Avant | Après | Limite |
  |---|---:|---:|---:|
  | Triangles Standard | 67 560 | 49 805 | 50 000 |
  | Triangles xHigh | 178 953 | 138 642 | 150 000 |
  | Objets (Standard / xHigh) | 57 / 57 | 54 / 55 | 55 |
  | Matières (Standard / xHigh) | 27 / 27 | 24 / 25 | 25 |
  | Caisse peinte (Standard / xHigh) | 18 614 / 55 001 | 11 729 / 42 516 | |
  | Pare-chocs avant, coque | 7 054 / 26 312 | 4 250 / 16 308 | |
  | Calandre, panneau | 7 974 / 23 784 | 3 592 / 12 582 | |
  | Pare-chocs arrière, coque | 4 056 / 14 688 | 2 742 / 9 124 | |
  | Pneu de secours | 2 320 / 7 424 | 2 160 / 4 480 | |
  | Habitacle entier, pilote compris | 964 / 1 764 | 908 / 9 076 | 10 000 en xHigh |
  | Paquet web (octets) | 610 870 / 1 559 447 | 481 324 / 1 231 624 | |
  | .glb (octets) | 2 902 600 / 6 422 040 | 2 318 408 / 5 151 624 | |

- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**
  - `ji_pli` (nouvelle) : un sommet n'est gardé comme pli que si les deux surfaces s'y croisent à plus de 14 degrés. Utilisée par `JiSkin.keep` et `JiBump.keep` ; en Standard, un point de pli sur deux ou trois, sauf au pare-chocs arrière, où l'arête du creux de plaque devenait dentelée.
  - `ji_fin` (nouvelle) : allège les contours des arches, le profil du pneu de secours et la gouttière à une tolérance donnée (0,12 à 0,7 mm).
  - `cache` sur `JiSkin`, `JiGrl`, `JiBump` : dessous de caisse, dos du panneau de calandre et des pare-chocs, simplifiés d'abord. Gardés, car visibles quand la pièce tombe. `NT` abaissés en conséquence.
  - `ht_body` (partagé) : lit `cache` si la surface le déclare ; sinon, rien ne change.
  - `coussin` (partagé) : options `centre` (matière du panneau central) et `mi` (sa largeur) ; sans elles, même bloc qu'avant.
  - `ji_habitacle` (nouvelle, clé `interieur`) : deux sièges avant à haut appuie-tête en écusson, banquette à deux dossiers dont l'appuie-tête coiffe le haut, milieu en tissu clair, flancs sombres, socles, console, plancher. Blocs simples en Standard, où l'intérieur n'est pas affiché. Planche, volant et pilote : ceux de `interior`.
  - Fiche `ji` : `glassx` pour les quatre vitrages, `interieur`, `seatdx`, `fusmat` (matières presque identiques réunies : noirs entre eux, garniture intérieure de porte avec les sièges). Essai annulé : les stries métalliques des feux arrière fondues dans la matière de l'emblème, elles disparaissaient.
- **Sorties** : paquets web, .glb, bloc `ji` de `vehicles_meta.gd`. Guide : `ji` retiré des dépassements ([vehicules.md](guides/agents/vehicules.md)). Fiche du menu non refaite, extérieur inchangé.
- **Sources de l'intérieur.** Page du constructeur [suzuki.co.jp, intérieur](https://www.suzuki.co.jp/car/jimny/interior/) (vues 01, 16, 24) ; Wikimedia Commons, CC BY-SA 4.0 : « 2019 Suzuki Jimny AllGrip Interior » (Vauxford), « Suzuki Jimny SIERRA JC (3BA-JB74W-GJCR-J) interior » (Tokumeigakarinoaoshima). Aucune photo dans le dépôt.
- **Forme.**
  - Silhouettes avant et après superposées à 1 000 px/m (profil, face, dessus) : recouvrement 0,9996 à 0,9998 en Standard, 0,9999 en xHigh ; écart maximal 2 mm et 1 mm.
  - Contre le plan, xHigh, avant → après : profil 0,9900 → 0,9901, face 0,9886 → 0,9884, dos 0,9889 → 0,9891, dessus 0,9928 → 0,9926. Courbes intérieures en Standard : médianes égales à 1,3 mm près.
  - Écart à l'ancien modèle xHigh, faces visibles, 95 % des points, ancien Standard → nouveau : caisse 0,92 → 0,63 mm, pare-chocs avant 0,84 → 0,60, pare-chocs arrière 0,18 → 0,25, calandre 0,23 → 0,63. Nouveau xHigh : 0,06, 0,13, 0,02 et 0,43 mm. Au-delà de 3 mm, seulement la cloison derrière le pare-chocs arrière.
- **Effets du vitrage de caisse, à connaître.**
  - Godot : la boîte de collision de la cabine suit maintenant les vitres (z de −2,13 à 0,96 m) au lieu de la valeur par défaut (centrée, 45 % de la longueur). Règle commune des véhicules à vrai vitrage ; aucune donnée de `vehicle_types.gd` ne change. Web : pas d'effet physique.
  - Cockpit : la garniture suit le vrai contour des vitres. La bande de pavillon qui coupait le haut de la vitre latérale a disparu, les pare-soleil aussi ; les essuie-glaces sont visibles. Le ciel de toit cache une partie du rétroviseur intérieur en xHigh, effet déjà connu sur `pk`, `s5`, `rr`. Œil identique.
  - Teinte des vitres : règle commune (avant claires, arrière à 70 %), rien de propre à `ji`. Elles grisaillent maintenant avec les dégâts, ce que l'ancien verre `static` ne faisait pas. En Standard, l'habitacle vu au travers reste celui que calcule le shader ; les sièges modelés se voient en xHigh.
- **Tests**, sur la version fusionnée avec `main` [fae91c6](https://github.com/aqmtsoudage/Destruction-Fury/commit/fae91c6) ; « avant » = ce `main`, « après » = le même avec le nouveau `ji`.
  - Web (Chromium, rendu logiciel) et Godot 4.7 (Compatibility, OpenGL logiciel, copie hors dépôt), Standard et xHigh : mêmes vues neuves, choc latéral, gros choc latéral, vitres cassées, cockpit intact et cassé. Carrosserie, optiques et pièces semblables ; débris à des places différentes, tirées au sort.
  - Choc avant (`gros`) : comparé sur la base 028f789 seulement, avant la nouvelle règle des vitres. Web, Standard et xHigh.
  - Dessins groupés : `lots_web.js` (9 états) et `lots.tscn` (5 stades), Standard et xHigh, 0 écart.
  - Godot, après : `cockpit_fit` OK (vitrage reconnu, aucune tôle devant), `fury_kits` xHigh OK ; `wheel_damage` OK, mais ce test roule avec `tw`, pas `ji`. `crush_box` en xHigh, avant et après : mêmes dégâts, malgré la nouvelle boîte de collision. `cockpit_match` OK en Standard et xHigh sur la base 028f789. Import sans `SCRIPT ERROR`.
  - `CHECKW=1` : `WHEELCLASH` 0. Paquets 45 + 45 et chargement web (4 cas) : OK.
  - Code partagé : `w2` et `u6` (xHigh), `pk` (Standard) exportés avec l'ancien et le nouveau script, base 066b132 : triangles identiques. `ra` (Standard) : 8 triangles sur 49 832 diffèrent ; deux exports de l'ancien script diffèrent autant. Aucun paquet d'un autre véhicule n'est touché.
- **Reprise après la fusion de `main` [53c4a4b](https://github.com/aqmtsoudage/Destruction-Fury/commit/53c4a4b)** (`rm`, `u4`, `d1`, `u5`). Conflits dans ce journal et dans `vehicules.md`, les deux côtés gardés. `ji` n'est pas concerné par les nouveaux ouvrants (clé `pan`).
  - Refait sur cette version : paquets 47 + 47, chargement web (4 cas), import Godot sans erreur, `lots_web.js` et `lots.tscn` en Standard et xHigh (0 écart), `cockpit_fit`, `cockpit_match` (Standard Fury, xHigh Classique), `crush_box` et `fury_kits` xHigh, `wheel_damage` Standard : OK.
  - Export Standard de `ji` avec le script fusionné : mêmes triangles que le paquet livré. `u5` Standard, script de `main` et script fusionné : mêmes triangles.
  - Captures non refaites sur cette version : celles des tests ci-dessus valent pour fae91c6.
- **Limites.** Non testé sur iPhone, Mac, vraie carte graphique ni rendu Mobile de Godot ; FPS et mémoire non mesurés. Cotes de l'habitacle estimées sur photos. Planche, volant et tableau de bord restent ceux de la fonction commune.
- **Passation.** Mission terminée, pull request vers `main` sans fusion, demande du propriétaire. Prochaine action : contrôle sur appareil réel.

## 23 décembre 2026 — Classe Gros 36 (ml) · Modèle allégé, vitres claires, vrais sièges

Claude Code · `claude/amazing-galileo-30lqro` · base `53c4a4b` (fusion de `main` après la PR 193) · Web et Godot

- **Demande du propriétaire.** Alléger `ml` sans changer son aspect, retirer le panneau sombre derrière les vitres, passer le verre en `glassx`, poser deux sièges avant et une banquette. Ni silhouette, ni optiques, ni lignes, ni pièces détachables, ni données de jeu.
- **Avant.** 52 570 triangles en Standard et 147 836 en xHigh, 67 objets, 22 matières. Un panneau noir plein bouchait la vitre de custode ; le verre partait en `static`, donc opaque dans Godot ; l'habitacle était fait de blocs.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**, seul code modifié :
  - `MlSkin.NT` (caisse) 34 000 / 7 800 → 28 500 / 7 000 ; `MlBump` : pare-chocs arrière 8 000 / 2 000 → 4 600 / 1 500, avant inchangé (voir « Défaut trouvé »).
  - `ml_x` : verre sans jupe, joint de custode percé au lieu du panneau plein.
  - `ml_habitacle` et `ml_piqure`, nouvelles : sièges avant et banquette par `coussin`, piqûre en losanges, planche, console, volant, pilote. Blocs simples en Standard.
  - `SPEC0` de `ml` : clés `interieur`, `glassx`, `fusmat` (objets fixes joints à leur support).
  - `ht_body` : clé facultative `prem`, qui range le maillage à partir d'un point. Sans effet sur les véhicules qui ne l'ont pas.
- **Poids.**

| | Standard avant | Standard après | xHigh avant | xHigh après |
|---|---|---|---|---|
| Triangles | 52 570 | 48 611 | 147 836 | 137 930 |
| dont habitacle | 1 052 | 188 | 1 980 | 9 812 |
| Objets | 67 | 54 | 67 | 55 |
| Matières | 22 | 20 | 22 | 20 |
| `.glb` | 2 257 Ko | 2 091 Ko | 5 044 Ko | 4 846 Ko |
| `.dfv.gz` | 461 Ko | 426 Ko | 1 195 Ko | 1 128 Ko |

- **Fidélité.** Silhouettes superposées avant / après, quatre vues : IoU 0,99998 ou plus, écart d'un pixel au plus (2,5 mm). Surfaces, 99,9 % des points : caisse 0,61 mm en Standard et 0,38 en xHigh, pare-chocs arrière 0,48 et 0,39, pare-chocs avant 0,02 et 0,03.
- **Défaut trouvé et corrigé.** Dans Godot, les accroches d'un pare-chocs partent du premier sommet au contact de la caisse (`_sup_anc`). Alléger le maillage déplaçait ce sommet : le pare-chocs arrière partait au choc de l'autre côté, l'avant résistait au choc du coin gauche. Le pare-chocs avant garde donc ses triangles d'origine et `prem` rend les accroches d'avant à trois maillages sur quatre.
- **Pertes de pièces, Godot, avant / après.** Huit tirages sur seize chocs, deux qualités : pare-chocs, marchepieds et échappements identiques. Coins avant à cinq intensités, dix tirages : identiques en Standard, un tirage d'écart sur dix à deux intensités en xHigh. Roue de secours, calandre et rétroviseur droit varient d'un ou deux tirages sur huit.
- **Effets de bord dans Godot.** Le verre a maintenant sa boîte dans `vehicles_meta.gd` (`static` → `glass`). `_build_collision` pose donc la boîte de contact de la cabine sur la vraie cabine vitrée, au lieu d'une boîte par défaut centrée, et `mode_kit.gd` recule les plaques latérales du mode Fury de 0,88 m. Même traitement que les autres véhicules à vitrage de caisse. Masse, inertie et centre de gravité inchangés. Rien de tel sur le web.
- **[guides/agents/vehicules.md](guides/agents/vehicules.md)** : `ml` retiré de la liste des dépassements ; une ligne sur les accroches des pare-chocs.
- **Sources de l'habitacle** (Wikimedia Commons, non versées au dépôt) : `Mercedes-AMG G 63 (W463A) interior.jpg` et `Mercedes-AMG G63 (W464) interior.jpg` (Tokumeigakarinoaoshima, CC BY-SA 4.0) pour l'avant ; `Mercedes-Benz interior G 500, interior, red leather.jpg` (David Adam Kess, CC0) pour la banquette, même cabine.
- **Tests Web** (Chromium, rendu logiciel), avant et après, Standard et xHigh : 19 vues chacune, dont avant, arrière, côté, gros choc latéral (deux vues), tonneau et vitres cassées. 0 erreur ; mêmes zones de dégâts et mêmes pièces perdues à chaque choc. Vue cockpit identique. Le dossier de l'ancienne banquette traversait la tôle arrière écrasée, ce n'est plus le cas.
- **Tests Godot** (4.7, OpenGL logiciel), mêmes 19 vues, avant et après, Standard et xHigh : 0 `SCRIPT ERROR` ; vue cockpit au même œil (au millimètre) ; vue Fury. `cockpit_fit`, `cockpit_match` ×3, `crush_box` Low et xHigh, `wheel_damage`, `fury_kits` High et xHigh (47 véhicules) : OK.
- **Lots.** Godot, avant et après : aucun écart en Low et en xHigh ; en Standard, l'épave dépasse le seuil de 3 points avec le nouveau modèle (5) comme avec l'ancien (4). `lots_web` : Standard sans écart ; en xHigh, dégâts tirés au hasard, 3 passages sur 7 dépassent le seuil à l'état « léger refait » (9 points au plus, isolés sur les arêtes du capot et du pare-chocs), 1 sur 3 avec l'ancien modèle.
- **Dessins, voiture neuve, après lots.** Godot 21 en Standard (21 avant) et 40 en xHigh (45 avant) ; Web 14 en Standard, 17 en xHigh.
- **Paquets.** `test_dfv_packages.py` 47 + 47, `test_web_vehicle_packages.js` quatre cas : OK. `WHEELCLASH` 0 et vitres ouvertes 0 dans les deux qualités.
- **Limites.** L'habitacle ne se déforme pas : au choc latéral maximal, le flanc d'un siège et le bout de la planche paraissent dans la tôle déchirée, comme avant. Rendu logiciel seulement : aucun FPS, aucun iPhone, Mac ni carte graphique réelle ; rendu Godot Mobile et multijoueur non essayés. Fiche du menu non refaite.
- **Fusion suivante de `main`** ([9e13bf5](https://github.com/aqmtsoudage/Destruction-Fury/commit/9e13bf5), PR 205, `ji` seul) : conflits dans ce journal et la liste des dépassements, les deux côtés gardés. Aucun code du jeu changé. Générateur fusionné : `ml` (Standard, xHigh) redonne les mêmes sommets et triangles, `ji` (Standard) ses 49 805 triangles. Paquets, import Godot et `cockpit_fit` (`ml ji`) refaits : OK. Captures, chocs et lots non rejoués.
- **Passation.** PR vers `main`, sans fusion : elle revient au propriétaire. Prochaine action : essai sur un vrai appareil.

## 23 décembre 2026 — Menu web · Mise en page de Paramètres, Pilote, Multijoueur et fenêtre d'achat rétablie

Claude Code · `perf/web-debris-reglages` · base [fae91c6](https://github.com/aqmtsoudage/Destruction-Fury/commit/fae91c6) · Web uniquement

- **Avant.** Depuis la refonte « téléphone debout, garage en deux pages » ([7a8373a](https://github.com/aqmtsoudage/Destruction-Fury/commit/7a8373a), PR 196), 47 lignes de style voisines du choix de véhicule retiré avaient été supprimées avec lui : curseurs des Paramètres à la suite les uns des autres, Pilote et Multijoueur sans marges ni champs, fenêtre d'achat sans cadre.
- **[docs/index.html](docs/index.html)** : bloc `#menu .modal` à `#menu .sopt` remis tel qu'il était en `028f789`. Les styles du choix de véhicule (`.pick`, `.strip`, `.mini`, `#gMode`) restent retirés.
- **Tests.** Paramètres en 852 × 393, 393 × 852 et 1280 × 800, Pilote et Multijoueur en 393 × 852, avant et après : mise en page revenue, aucune erreur de page. Fenêtre d'achat : style remis, non regardée.

## 23 décembre 2026 — Web · Débris regroupés, lampes éteintes ignorées, 35 réglages graphiques

Claude Code · `perf/web-debris-reglages` · base [fae91c6](https://github.com/aqmtsoudage/Destruction-Fury/commit/fae91c6) · suite des PR 164 et 185 · Web uniquement

- **Demande du propriétaire.** Regrouper les débris (point 1), ne plus rien calculer pour les lampes éteintes (point 3), revoir ensuite si l'herbe et le public (2) et la comparaison d'ombre (4) valent la peine ; puis davantage de réglages graphiques, chacun avec une courte explication de son effet, en blanc.
- **Avant.** Une pièce arrachée restait un ou plusieurs dessins, ombre en plus, jusqu'à 130 débris : 57 à 66 % des dessins en fin de partie. Un débris évincé (au-delà de 130) quittait la scène sans libérer sa géométrie. Les lampes ponctuelles éteintes calculaient encore distance et atténuation. 11 réglages sans explication ; sur téléphone, le préréglage xHigh s'affichait « Réglages perso » (textures plafonnées à 2K).
- **[docs/index.html](docs/index.html)**
  - **Débris** (`dbRest`, `dbBake`, `dbKey`, `dbPage`, `dbFree`, `dbZero`, `dbUp`, `dbWarm`, `dbComp`, `DBP`, juste après `addDebris`). Au repos, les sommets d'une pièce sont recopiés à leur place dans une page commune à toutes les pièces de même rendu ; couleur, rugosité, métal, reflets et ombre de joint portés par les sommets. Deux pièces par image au plus. L'original est libéré. Restent seules : tôles peintes, pièces bosselées (`chPatch`), transparentes ou lumineuses ; sous 20 cm, elles ne projettent plus d'ombre une fois posées. Pages vidées par `clearMatch`, réutilisées au match suivant, préparées par `preload`.
  - **Lampes.** `lights_fragment_begin` : `getPointDirectLightIrradiance` seulement si la couleur n'est pas noire.
  - **Réglages** (`QN` communes aux préréglages, `QD` préférences qu'un préréglage ne change pas, `QR` pris en compte au rechargement, `qsSync`). 24 nouveaux sur téléphone, 25 sur ordinateur : résolution auto, images par seconde (30, 60, max), lissage ↻, sol au loin, champ de vision, secousses, compteur, luminosité, contraste, saturation, brume, portée et bords des ombres, faisceaux, vernis ↻, portée de l'herbe, public animé, pluie, traces au sol, feu et fumée, durée des incendies, poussière, débris au sol, voitures au loin, et modèles ↻ (ordinateur). Valeurs par défaut : rendu inchangé. « Particules » devient « Étincelles et terre », « Vue éloignée » devient « Vue de dessus ».
  - `afSet` : plafond du filtrage anisotrope changé sans renvoyer les textures. `sunFast`, `sunShadow` : bords d'ombre nets (4 lectures) et cadre court de 28 m au bord fondu, dits au shader par `shadow.radius`. `brSet`, `FOG` : brume. Couleurs : filtre du navigateur sur l'image finie, aucun à 100 %. `adapt` : tranches lentes jugées d'après la limite de 30 images par seconde.
- **Points 2 et 4 : non faits, après mesure.** Herbe et public rognés au dessin, essayés en page : 0 à 1 % du temps d'image. L'herbe elle-même en prend 27 % au Stade : les réglages Herbe et Portée de l'herbe permettent de l'alléger. Ombres reçues : 8 % au Stade ; le réglage « Bords des ombres » réduit déjà les lectures sans refaire la carte d'ombre.
- **Mesures** (Chromium, rendu logiciel, `?mob=1`, 852 × 393, xHigh, huit voitures lancées les unes sur les autres).
  - Dessins par image en fin de partie, ombres comprises, médiane : Stade 609 → 256, City 458 → 238.
  - Même scène avec 125 à 130 débris, une par une puis regroupés : Stade 700 → 376, Casse 695 → 357, Dôme 787 → 427, City 619 → 298.
  - Lampes : coût restant au Stade 39 → 6 ms sur environ 490.
  - Mémoire après quatre parties avec huit destructions : géométries 164 → 194 (avant : 169 → 207), tas et tableaux stables à 1 ou 2 Mo près.
  - Réglages, du plus haut au plus bas, temps d'image au Stade : résolution 50 % −43 %, herbe 0 % −24 %, sol au loin 1× −18 %, herbe à 25 m −18 %, sans ombres −12 %, ombres à 28 m −7 %, public −3 %, décors −2 %. Bords des ombres, éclairages, textures : dans le bruit de mesure (±5 %).
- **Images.** Débris un par un puis regroupés, lots des voitures figés, cinq vues au ras des zones chargées au Stade, au Dôme, à la Casse et en City : 0 à 38 pixels sur 335 000 au-delà de 2 niveaux, écarts isolés sur des arêtes. Deux fois sur neuf, la toute première image prise après la pause différait en entier ; la version d'origine fait de même sans rien changer. Préréglage xHigh avant et après au Stade : équivalent. De nuit en City, la caméra de comparaison était derrière un mur : non jugé.
- **Autres tests.** Chaque réglage changé par son curseur : effet constaté sur l'image ou sur la valeur du moteur pour bords et portée des ombres, voitures au loin (198 000 → 62 000 triangles), faisceaux, éclairages, brume, champ de vision, sol au loin, feu et fumée, durée des incendies, images par seconde (30 et 60 mesurées), public animé, couleurs, compteur, vernis (demande de rechargement). Parties jouées sans erreur de page : Stade en xHigh, Stade de nuit avec tous les nouveaux réglages au plus bas, City en High, Clairière en Low. Panneau regardé en 852 × 393, 393 × 852 et 1280 × 800. `node --check` OK.
- **Limites.** iPhone et vraie carte graphique non essayés. Pluie, traces au sol, poussière et secousses : branchées et jouées, effet non regardé à l'image. Modèles ↻ non essayé. Polices de remplacement pendant les captures (polices en ligne inaccessibles ici). Godot n'a ni ces réglages ni ces explications. Multijoueur non rejoué.
- **Prochaine action.** Relever le compteur sur iPhone en fin de partie, avec 4 ou 5 épaves ; porter le panneau dans Godot si le propriétaire le demande.

## 23 décembre 2026 — Nuit plus légère et menu Graphismes à 20 réglages

Claude Code · `perf/web-debris-reglages` (PR 202) · base `8aa8310` · suite de l'entrée précédente (35 réglages) · Web uniquement ([docs/index.html](docs/index.html))

- **Demandes du propriétaire.** « Diminue le nombre de réglage, 35 c'est beaucoup trop, passe à 20 max les plus pertinents. Regarde côté nuit aussi où les chutes de FPS sont plus violentes. »
- **Causes relevées la nuit** (xHigh mobile simulé, 8 voitures). Calculs de lampe par pixel, comptés dans le shader : Stade 2,1 le jour et 6,1 la nuit, Casse 5,5, Parking 7,5, Dôme 5,6. Ordres envoyés à la carte graphique, caméra en mouvement : Stade 3 500 le jour et 4 082 la nuit, Casse 4 693, Parking 4 420 ; trois renvoie chaque valeur de chaque lampe à chaque programme. Un dessin par faisceau et par halo de phare. Trois à quatre shaders compilés en plein match, au premier choc, de jour comme de nuit.
- **Lampes, par pixel** (`ShaderChunk`, bloc « lampes ») — Une lampe éteinte, hors de portée, hors du cône ou derrière la surface s'arrête avant l'ombre et les reflets. `RE_Direct_Physical` réécrit avec les mêmes formules, sans demi-vecteur ; ce qui ne dépend que de la vue est calculé une fois (`ltSet`). Sonde de lumière de three retirée (jamais utilisée). Ombre douce : 5 lectures au lieu de 16 quand les quatre coins et le centre concordent.
- **Lampes, envoi** (`LT`, `ltFill`, uniforme `uLt`) — Toutes les lampes partent en un tableau par matériau. Les tableaux `pointLights`, `spotLights`, `directionalLights` et `hemisphereLights` n'existent plus dans les shaders : lire `ltP(i)`, `ltS(i)`, `ltD(i)`, `ltH(i)`. `ckAO` (cockpit) adapté. `qLights` refait la liste des lampes (`LT.L=null`) ; une lampe créée en cours de match devra faire de même.
- **Faisceaux** (`BMK`, `bmUpd`, `beamCut`) — Faisceaux et halos de phare de toutes les voitures en deux dessins ; ceux des mâts en un, sauf au Dôme où le toit transparent impose l'ordre. Bout des cônes coupé là où il ajoutait moins d'un demi-niveau.
- **Casse, ombre de la lampe** (`SHF.sp`, `touche`) — Le décor en instances hors du cône n'est plus dessiné dans sa carte d'ombre.
- **Préchauffage** (`preload`, `dbWarm`) — Ajout du fond de phare, du dessous de caisse, de la garniture coupée de la voiture du joueur et des débris de jante. La clé d'un programme dépend aussi de la présence de couleurs dans la géométrie : une pièce de préchauffage doit en avoir si le matériau les utilise.
- **Menu** — 20 réglages, sur téléphone comme sur ordinateur : Matériaux, Résolution, Résolution auto, Images par s, Lissage, Textures, Sol au loin, Luminosité, Compteur, Ombres, Portée ombres, Éclairages, Reflets, Herbe, Portée herbe, Public, Décors, Voitures au loin, Feu et fumée, Incendies. Retirés avec leur code : modèles, champ de vision, secousses, contraste, saturation, brume, bords d'ombre, faisceaux, vernis, public animé, pluie, traces, poussière, débris. Étincelles et vue de dessus suivent le préréglage. Une ancienne valeur enregistrée pour un réglage retiré est ignorée.
- **Résultats** (Chromium, rendu logiciel, version précédente et nouvelle alternées, 8 voitures dont 4 épaves en feu, nuit). Image : Stade −4,9 %, Casse −5,0 %, Parking −4,1 %, City −5,8 % ; Stade de jour −5,9 %. Préparation des ordres : −4,5 à −16,7 %. Ordres : Stade 3 825 → 3 361, Casse 4 422 → 4 040, Parking 4 130 → 3 470, City 3 415 → 2 981. Calculs de lampe par pixel : Stade 6,1 → 5,3 (mesuré avant le regroupement), Parking 7,5 → 6,1, chacun plus court.
- **Même image.** Ancien et nouvel éclairage comparés dans la même page, scène figée : Stade, Dôme (jour et nuit), Casse, Parking, Skatepark, Maïs xHigh, Maïs Low (jour et nuit), Clairière Standard : 0 à 115 pixels sur 335 000 au-delà d'un niveau. City : caméra dans un mur, non jugée. Faisceaux : 5 niveaux d'écart au plus en High et xHigh. Ombre de la lampe : trois vues, aucun écart.
- **Contrôles.** Aucun shader compilé en plein match au Stade (jour, nuit), à la Casse et au Parking de nuit, avec une seule voiture de joueur. Parties sans erreur de page : Casse nuit xHigh (téléphone et ordinateur), Stade nuit xHigh, Skatepark nuit High, Maïs Low. Les 20 curseurs essayés à leurs extrêmes, panneau regardé en 852 × 393 et 393 × 852.
- **Essayé, non retenu.** Retirer le reflet des projecteurs d'arène sur les surfaces mates : image nettement différente (8 niveaux d'écart moyen).
- **Limites.** Ni iPhone ni carte graphique réelle : le gain en FPS n'est pas connu. La nuit reste plus chère que le jour, les projecteurs d'arène font partie du rendu. Autres voitures de joueur, multijoueur et cockpit de nuit en City non vérifiés. Godot non touché.
- **Fusion de `main`** (`9e13bf5`). Conflit dans `updDebris` : la bascule des grandes portes de fourgon et le regroupement des débris posés sont gardés tous les deux. Relancé ensuite avec u4, u5, d1, ji, tr, ht, u6 et u8 au Stade de nuit : aucun shader compilé en match ; partie en City de nuit xHigh sans erreur.
- **Reprise.** Relever le compteur (Paramètres → Compteur) sur iPhone, Stade et Casse de nuit, avant et après fusion.

## 23 décembre 2026 — Web · L'ancienne carrosserie n'existe plus

Claude Code · `claude/beautiful-darwin-3kydvx` · base `9003412` (PR 202) · Web uniquement : Godot charge toujours le .glb (`car.gd _build_model`) et n'a pas de carrosserie de remplacement

- **Demande du propriétaire.** « Je ne veux plus que les anciennes modélisations apparaissent », capture à l'appui : page Véhicule, Golfe R33 (`ht`) dessinée avec l'ancienne caisse en volumes simples alors que les vignettes montrent le bon modèle.
- **Cause, reproduite.** Après un changement d'arène, le jeu se recharge et rouvre la page Véhicule avant l'arrivée des modèles ; `showGarage` construisait alors l'ancienne carrosserie, et `preload` ne refaisait les voitures que pour la démo de l'accueil. L'ancienne Golfe restait donc affichée alors que les 47 modèles étaient en mémoire. Trois autres cas : un modèle dont le téléchargement échouait une fois restait absent toute la session ; la démo tournait avec les anciennes caisses pendant le chargement ; l'habillage « Toupie béton » les utilisait toujours.
- **Effet caché du même défaut.** Le dessous de caisse et les trains roulants (`UBG`, `CORNG`) sont gardés par modèle. Pour les sept voitures tirées dans la première démo, ils étaient calculés avec l'ancienne caisse et le restaient toute la session. Corrigé du même coup.
- **[docs/index.html](docs/index.html), chargement** — `vehTry` : trois essais par qualité (un seul sur 404), xHigh puis Standard. `vehOk`, `vehNeed` : une voiture n'est créée qu'avec son modèle, redemandé au besoin, une seule fois à la fois. `vehAlt` : en ligne, un modèle resté absent est montré par un autre de sa catégorie. `gunz` : décompression pour les navigateurs sans `DecompressionStream` (Safari avant 16.4), qui n'avaient que les anciennes caisses.
- **Écrans** — `showGarage`, `vehMsg`, `goSc` : zone 3D vide avec « Chargement du véhicule… », puis « Véhicule non chargé : vérifie ta connexion. » et « Réessayer ». `startGame` : attend le modèle du joueur, et tous les modèles s'il y en a moins de 12 ; sans lui, retour à la page Véhicule. `newMatch`, `netMatch`, `preload`, `rules` : tirage parmi les modèles présents, arène vide s'il n'y en a aucun.
- **Construction** — `buildJ` : suppression de l'ancienne carrosserie (toutes les formes, leurs ouvrants, dont ceux de l'entrée « Ouvrants de la carrosserie de secours » du 21 décembre) et de ce qui ne servait qu'à elle (`MOD`, `LKI`, `PLATE`, `MAT.canvas`, `MAT.grille`, `MAT.yel`). Un modèle absent lève une erreur au lieu de dessiner autre chose.
- **« Toupie béton »** (`buildJ`, `mixHide`) — Posée sur le vrai camion, mêmes cotes que `CarExtras.mixer` de Godot. En plus, sur le web : cerclages, rambardes, tringles et ridelles de l'ancienne caisse retirés, barre lumineuse du fourgon (`tr`) ramenée sur le déflecteur.
- **Test** — [tools/test_web_vehicle_packages.js](tools/test_web_vehicle_packages.js) couvre aussi les coupures de réseau et la décompression : deux coupures puis réponse, modèle absent puis redemandé, rien au départ, 94 paquets identiques à l'octet près sans `DecompressionStream`.
- **Contrôles** (Chromium, rendu logiciel). Ancienne et nouvelle version comparées par empreinte (maillages, matières, pièces, feux, gabarit de tonneau), caches ci-dessus vidés côté ancienne : 141 voitures en Standard (47 modèles, Classique, Fury et Nawak) et 94 en xHigh (Classique et Fury), neuves : aucun écart. Après 14 chocs : 12 écarts, tous au premier passage d'un modèle en Classique ; 11 de ces modèles refaits au second passage dans les deux qualités : aucun écart. Démarrage sur la page Véhicule, choix de véhicule, partie, partie en ligne simulée avec un modèle absent, panne totale puis réseau revenu : aucune ancienne caisse, aucune erreur de page. Toupie sur `tr`, `dp`, `tw`, `ct`, `mx`, neuve et après 9 chocs. Message regardé en 852 × 393 et 393 × 852. `lots_web.js` (ht, ra, tr) : 27 états, 0 écart. `look_touch_web.js` : 0 échec. `web_test.js` : 6 captures sur 6.
- **Limites.** Ni iPhone ni vraie partie à plusieurs téléphones. « Toupie béton » non rendue dans Godot : `CarExtras.mixer` n'y cache que les maillages `cargo`, `boom`, `bed`, `gravel` et `deckm`. L'arène « Pacific Fury » en préparation (`claude/kind-bell-jmdyqs`), d'où vient la capture, garde l'ancien défaut jusqu'à ce qu'elle reprenne ce changement.
- **Passation.** Mission : ne plus jamais voir les anciennes modélisations. État : poussé sur la branche, PR non ouverte. Point à surveiller à la fusion : une branche qui modifie encore les formes retirées de `buildJ` doit abandonner ce bloc. Prochaine action : PR et fusion si le propriétaire le demande.

## 23 décembre 2026 — Land Croiseur 67 (x4) · Modèle sous les limites de poids, vitrage de caisse, vrais sièges

Claude Code · `claude/focused-ramanujan-0gaug6` · base [4f68ffc](https://github.com/aqmtsoudage/Destruction-Fury/commit/4f68ffc) (`main`) · Web et Godot · suite des entrées « Land Croiseur 67 (x4) » précédentes

- **Demande du propriétaire.** Alléger `x4` sans changer son aspect, retirer le panneau sombre derrière les vitres et passer le verre en vitrage de caisse (`glassx`), lui donner deux sièges avant et une banquette d'après photos, même facture que `w2`. Silhouette, optiques, lignes, pièces détachables et données de jeu inchangées.
- **Avant.** Verre posé à 1 cm devant un panneau sombre, intérieur en simples blocs, caisse lissée partout au niveau le plus fin en xHigh.

  | | Avant | Après | Limite |
  |---|---:|---:|---:|
  | Triangles Standard | 34 114 | 32 063 | 50 000 |
  | Triangles xHigh | 216 940 | 123 995 | 150 000 |
  | Objets (Standard / xHigh) | 68 / 68 | 54 / 55 | 55 |
  | Matières (Standard / xHigh) | 24 / 24 | 24 / 25 | 25 |
  | Caisse peinte xHigh | 136 348 | 57 637 | |
  | Garniture noire `btrim` xHigh | 26 046 | 13 608 | |
  | Pièces sombres fixes xHigh | 11 306 | environ 7 690 | |
  | Vitres xHigh | 8 696 | 3 480 | |
  | Habitacle, pilote compris (Standard / xHigh) | | 920 / 9 920 | 10 000 en xHigh |
  | Paquet web (octets) | 286 981 / 1 340 150 | 266 418 / 870 036 | |
  | .glb (octets) | 1 764 104 / 7 528 252 | 1 692 408 / 4 343 392 | |

  216 940 est l'export du générateur ; le .glb livré avant en comptait 204 214 après `open_windows.py`.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**, fonctions et fiche de `x4` seulement
  - Fiche : `xqmix=2.5` (un niveau de subdivision de moins sauf sur les arêtes), `glassx` pour les quatre vitrages, `clair`, `interieur`, `fusmat` (pièces fixes et matières presque identiques jointes à leur support) ; `benchk` retiré. Essai annulé : le noir du rétroviseur fondu dans une autre matière, sa glace s'éclaircissait en vue cockpit.
  - `x4_ruban`, `x4_vitres` (nouvelles) : joint percé et verre sans retour, sans panneau derrière.
  - `x4_ouvre` (nouvelle) : ouvre la tôle derrière chaque vitre. La caisse est triangulée comme à l'export avant la coupe ; sans cela, le montant avant bougeait de 25 mm en Standard.
  - `x4_habitacle` (nouvelle) : deux sièges avant à appuie-tête séparé sur tiges, banquette 60/40 à trois appuie-tête, centres en tissu gris, flancs en similicuir noir, console, levier, plancher. Blocs simples en Standard. Planche, volant et pilote : ceux de `interior`.
  - `x4_x` : les bras de rétroviseur sont rangés avec le rétroviseur. Classés avec l'intérieur, ils étaient cachés hors xHigh et le rétroviseur flottait en Standard. Seule différence extérieure visible.
- **Sorties** : paquets web, .glb, bloc `x4` de `vehicles_meta.gd`. Guide : `x4` retiré des dépassements ([vehicules.md](guides/agents/vehicules.md)).
- **Sources de l'intérieur.** Galerie [webCG 50466](https://www.webcg.net/articles/gallery/50466) (AX 2023 : sièges avant, banquette, coffre) ; photos du constructeur et cotes du coffre reproduites sur [cobby.jp](https://cobby.jp/landcruiser70-interior.html) (longueur 835 mm sièges en place, 1 355 mm repliés, largeur 1 440 mm, hauteur 1 120 mm). Aucune photo dans le dépôt.
- **Forme.**
  - Silhouettes avant et après superposées à 2 mm par point (profil, face, dessus) : recouvrement 0,99994, 0,99972 et 1,00000 en Standard ; 0,99974, 0,99939 et 0,99999 en xHigh.
  - Écart de la nouvelle caisse à l'ancienne : 0,5 mm au plus en Standard ; en xHigh 99 % des points sous 1,62 mm, 3,9 mm au plus, en bas de caisse.
  - Habitacle : aucun contact avec la caisse, aucun sommet dans les passages de roue, demi-largeur 0,605 m au plus.
- **Effets du vitrage de caisse, à connaître.**
  - Godot : la boîte de collision de la cabine suit maintenant les vitres, règle commune des véhicules à vrai vitrage ; aucune donnée de `vehicle_types.gd` ne change.
  - Cockpit : essuie-glaces et bras de rétroviseur visibles ; œil identique à 4 mm près.
  - Web : les vitres arrière en Standard montrent les sièges calculés par le shader et moins de reflets qu'avant.
- **Tests**, « avant » = la base, « après » = la même avec le nouveau `x4`, Standard et xHigh.
  - Web (Chromium, rendu logiciel) et Godot 4.7 (Compatibility, OpenGL logiciel, copie hors dépôt) : mêmes vues neuves, chocs avant, arrière, côté, coin, gros choc avant, gros choc latéral, tonneau, vitres cassées, cockpit intact et après choc. Débris à des places tirées au sort. Pour l'habitacle d'avant la dernière retouche des dossiers : vues neuves et chocs de Godot sauf gros choc avant, revues ensuite en xHigh pour neuf et gros choc latéral.
  - Pièces perdues et vitres cassées, mêmes tirages avant et après. Web, 10 chocs sur 10 tirages : mêmes pièces, à quelques tirages près au choc de côté et au coin ; 38 vitres au gros choc latéral dans les deux cas. Godot, 8 chocs sur 6 tirages : identiques, sauf 13 vitres au lieu de 15 au choc arrière en Standard.
  - Dessins groupés : `lots_web.js` (9 états) et `lots.tscn` (5 stades), 0 écart.
  - Godot, après : `cockpit_fit`, `cockpit_match` (Low, Standard, xHigh), `fury_kits` (High, xHigh) OK ; `crush_box` Low et xHigh : mêmes dégâts qu'avant. `wheel_damage` et `roof_crush` passés, sans viser `x4`. Import sans `SCRIPT ERROR`.
  - Godot, voiture neuve : 88 → 84 dessins en Standard, 99 → 92 en xHigh.
  - `CHECKW=1` : `WHEELCLASH` 0. Paquets 47 + 47 et chargement web : OK.
- **Limites.** Non testé sur iPhone, Mac, vraie carte graphique ni rendu Mobile de Godot ; FPS et mémoire non mesurés. Cotes des sièges estimées sur photos.
- **Passation.** Mission terminée, pull request vers `main` sans fusion, demande du propriétaire. Prochaine action : contrôle sur appareil réel.

## 23 décembre 2026 — Baroudeur (rd) · Modèle allégé, vitres ouvertes, vrais sièges

Claude Code · `claude/cool-thompson-lqhhqv` · base `4f68ffc` · Web et Godot

- **Demande du propriétaire.** Alléger `rd` sans changer son aspect, retirer le panneau sombre derrière les vitres, passer le verre en `glassx`, poser deux sièges avant et une banquette. Ni silhouette, ni optiques, ni lignes, ni pièces détachables, ni données de jeu.
- **Avant.** 252 613 triangles exportés en xHigh, 64 objets, 26 matières. Chaque vitre était posée sur un panneau noir plein, le verre partait en `static`, et l'habitacle était fait de blocs.
- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**, seul code modifié :
  - `rd_pose` et `rd_flanc`, nouvelles : vitre ou panneau au contour exact, joint en simple bande. En Standard, l'arête est coupée tant que la tôle bombée s'écarte de sa corde. Remplacent `cpatch`, `side_glass` et la nappe de lunette dans `rd_x` (vitres, custodes, grilles d'aile, trappe).
  - `rd_ouvre`, nouvelle : perce la caisse derrière chaque verre, 10 mm en retrait.
  - `rd_habitacle`, nouvelle : sièges avant et banquette 60/40 par `coussin`, trois appuie-tête, planche, écran, console, volant à emblème inventé, pilote. Blocs simples en Standard.
  - `rd_x` : le triangle noir de la vitre avant, caché par le verre, devient une bande devant elle.
  - `subdiv_mix` : hauteur `zn` facultative sous laquelle le noir reste au niveau réduit, `xqmix=(degrés, zn)`. Défaut inchangé (0,60 m).
  - `SPEC0` de `rd` : `interieur`, `glassx`, `xqmix=(1.6,.25)`, `fusmat` (matières proches jointes à leur support).
- **Poids** (dans les `.glb`).

| | Standard avant | Standard après | xHigh avant | xHigh après |
|---|---|---|---|---|
| Triangles | 47 675 | 41 290 | 246 820 (252 613 avant découpe des vitres) | 146 990 |
| dont habitacle (bras de rétroviseurs compris) | 1 268 | 404 | 2 580 | 8 621 |
| Objets | 64 | 52 | 64 | 53 |
| Matières | 26 | 24 | 26 | 24 |
| `.glb` | 2 121 Ko | 1 903 Ko | 7 895 Ko | 5 017 Ko |
| `.dfv.gz` | 397 Ko | 345 Ko | 1 640 Ko | 1 025 Ko |

- **Fidélité.** Silhouettes superposées, trois vues, deux qualités : IoU 0,99959 ou plus, 4 mm d'écart au plus. Surfaces en xHigh, 99 % des points : caisse 0,64 mm, garniture noire 1,03 mm ; pare-chocs, rétroviseurs, roue de secours et échappement identiques. Matière visible comparée point par point sur cinq vues (400 px/m) : en xHigh, aucun écart de plus de 5 mm de large ; en Standard, un seul, le jour qui séparait la lunette de la caisse, maintenant fermé par le joint.
- **Défauts trouvés et corrigés en route.** Joint de grille d'aile dentelé en Standard (trop peu de points sur une tôle bombée) ; triangle de vitre avant réapparu en xHigh et visible en tige depuis le poste de conduite ; filet de peinture entre ce triangle et le joint. Les silhouettes ne les montraient pas : la comparaison des matières visibles et les captures, si.
- **Pertes de pièces, Godot, avant / après**, douze chocs, quatre tirages : identiques en Standard ; en xHigh identiques sur dix chocs, un tirage d'écart sur quatre au choc de flanc droit (pare-chocs avant, rétroviseur, roue de secours) et au coin avant gauche (rétroviseur). Tonneau et gros choc avant identiques (seize tirages en Standard, six en xHigh) ; gros choc latéral : roue de secours partie 11 fois sur 16 au lieu de 12, et 5 sur 6 au lieu de 4. `vide` : 0 morceau dans les deux qualités.
- **Effets de bord.** Le verre a sa boîte dans `vehicles_meta.gd` (`static` → `glass`, seuls ces champs et les matières de `rd` changent) : boîte de contact de la cabine et plaques latérales du mode Fury posées d'après la vraie cabine, comme sur les autres véhicules à vitrage de caisse. Masse, inertie, centre de gravité et hauteur mesurés identiques. En vue cockpit, les essuie-glaces se voient : le jeu ne découpe plus la caisse à cet endroit. Les vitres reflètent le ciel comme celles des autres véhicules.
- **[guides/agents/vehicules.md](guides/agents/vehicules.md)** : `rd` retiré de la liste des dépassements.
- **Sources de l'habitacle** (non versées au dépôt) : [carbuyer.co.uk](https://www.carbuyer.co.uk/land-rover-defender-suv-review-pictures) pour les sièges avant et la banquette (version 90, même cabine) ; [km77.com](https://www.km77.com/coches/land-rover/defender/2020/5-puertas/informacion/land-rover-defender-2020-impresiones-del-interior) pour la planche.
- **Emblèmes inventés.** Vérifiés dans les deux jeux : calandre, custodes, roue de secours, lettrage du capot et de la porte arrière, et désormais volant. Aucune marque réelle.
- **Tests Web** (Chromium, rendu logiciel), avant et après, Standard et xHigh : 25 vues chacune, dont avant, arrière, côté, coin, tonneau, gros choc avant, gros choc latéral (deux vues), vitres cassées (deux vues) et cockpit (vitres intactes et cassées). `lots_web` Standard et xHigh : 0 écart. Le banc `web_test.js` attend des voitures de démonstration qui ne partent plus sans modèles chargés (`main`, « L'ancienne carrosserie n'existe plus ») et ne démarre pas ; une copie adaptée, non versée, a servi ici.
- **Tests Godot** (4.7, OpenGL logiciel), avant et après : 15 vues en xHigh et 12 en Standard avec les mêmes chocs, plus le cockpit vitres intactes et cassées dans les deux qualités ; 0 `SCRIPT ERROR`. `cockpit_fit` (`rd`), `cockpit_match` xHigh Classique et Standard Fury, `fury_kits` High et xHigh, `crush_box` Low et xHigh, `wheel_damage`, `lots` Standard et xHigh : OK.
- **Paquets et générateur.** `test_dfv_packages.py` 47 + 47, `test_web_vehicle_packages.js` : OK. `WHEELCLASH` 0 et vitres ouvertes 0 dans les deux qualités. `d1`, seul autre véhicule à `xqmix`, réexporté en xHigh : tout identique sauf l'ordre des sommets de l'habitacle, qui varie déjà d'un export à l'autre avec l'ancien code.
- **Limites.** Rendu logiciel seulement : aucun FPS, aucun iPhone, Mac ni carte graphique réelle ; rendu Godot Mobile et multijoueur non essayés. Fiche du menu non refaite, l'extérieur n'ayant pas changé.
- **Fusion de `main`** ([12a81fe](https://github.com/aqmtsoudage/Destruction-Fury/commit/12a81fe), PR 208, `x4` seul) : conflits dans ce journal et la liste des dépassements, les deux côtés gardés. Générateur fusionné : `rd` (Standard, xHigh) et `x4` (Standard) redonnent les mêmes maillages, sommets et triangles que leurs paquets. Paquets, import Godot et `cockpit_fit` (`rd x4`) refaits : OK. Captures, chocs et lots non rejoués.
- **Passation.** Fusion dans `main` demandée par le propriétaire. Prochaine action : essai sur un vrai appareil.


## 23 décembre 2026 — Volvic 242 (wg) · Modèle xHigh allégé, vrais sièges, recouvrements contrôlés

Claude Code · `claude/loving-noether-43bc1m` · base [6ad43cd](https://github.com/aqmtsoudage/Destruction-Fury/commit/6ad43cd) (`main`, PR 209 ; travail commencé sur 4f68ffc) · Web et Godot · xHigh seulement, le Standard n'est pas republié

- **Demande du propriétaire.** Alléger `wg` sans changer son aspect, déjà validé, en essayant un niveau de subdivision de moins sur sa fiche ; deux sièges avant et une banquette d'après photos, appuie-tête compris, même facture que `w2`, 10 000 triangles au plus en xHigh, blocs gardés en Standard. Ni silhouette, ni optiques, ni lignes, ni pièces détachables, ni données de jeu. Recontrôler trous et recouvrements, intérieurs et extérieurs.
- **Avant.** Caisse lissée partout au niveau le plus fin en xHigh. Intérieur en blocs : planche à travers la base du pare-brise, banquette à travers les passages de roue arrière, pilote assis derrière le montant de la porte avant, dos des feux arrière visible dans le coffre.

  | | Avant | Après | Limite |
  |---|---:|---:|---:|
  | Triangles Standard | 22 344 | 22 344 | 50 000 |
  | Triangles xHigh | 205 260 | 115 282 | 150 000 |
  | Objets (Standard / xHigh) | 49 / 49 | 49 / 52 | 55 |
  | Matières (Standard / xHigh) | 16 / 16 | 16 / 17 | 25 |
  | Caisse peinte xHigh | 125 888 | 56 418 | |
  | Garniture noire `btrim` xHigh | 35 136 | 17 084 | |
  | Vitres xHigh | 14 464 | 4 248 | |
  | Habitacle xHigh, pilote et coffre compris | 2 196 | 9 956 | 10 000 |
  | Paquet web xHigh (octets) | 1 271 616 | 746 648 | |
  | .glb xHigh (octets) | 5 900 372 | 3 681 500 | |

- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**
  - Fiche `wg` : `xqmix=2.5`, `xqfin`, `interieur=wg_habitacle`.
  - `subdiv_mix`, `subdiv_body` : paramètre `fin`, ajouté au `zn` de la PR 209, lu dans la clé de fiche `xqfin(x,y,z)`, une zone de tôle gardée au niveau fin. Sans la clé, rien ne change. Raison : la baguette de flanc est à 8 mm de la tôle, la porte découpée à 12 mm à l'échelle du jeu, soit 8,7 mm au modèle. Une tôle plus grossière s'y creuse d'environ 1 mm et la baguette ressortait en sablier noir sur la porte arrière dans Godot, et en petit trait sur l'aile avant.
  - `wg_habitacle` (nouvelle) : sièges avant larges en tissu chiné, coque arrière et jupe en vinyle, appuie-tête à échelle ; banquette d'une pièce devant l'essieu, accoudoir dessiné, deux petits appuie-tête ; planche, console, levier, volant à deux branches, plancher, bavette de planche qui ferme le jour sous la base du pare-brise. En Standard, elle rend la main à `interior`.
  - Garnitures de coffre, qui cachent le dos des feux, dans un objet à part, `coffre`, rangé avec les pièces fixes et non avec l'intérieur : elles s'écrasent avec la caisse. Laissées rigides, elles dépassaient en bac noir après un choc arrière dans Godot.
  - Pilote et volant avancés d'environ 30 cm avec le siège. Visière sans revers : l'œil de la vue cockpit est dans le casque, et le web montre cet habitacle tant que le sien n'est pas chargé.
- **Niveaux essayés** (hors sièges, triangles et écart d'ombrage au 99e centile sur la peinture) : partout un niveau de moins 73 684, 5,7° ; `xqmix` 4 : 93 966, 2,7° ; 2,5 : 100 890, 2,6° ; 1,5 : 108 220, 2,2° ; 1 : 117 230, 1,7°. Retenu : 2,5, comme `d1` et `x4`, plus la zone de la baguette.
- **Sorties** : `docs/veh/xq/wg.dfv.gz`, `assets/vehicles/xq/wg.glb`. Guide : `wg` retiré des dépassements ([vehicules.md](guides/agents/vehicules.md)).
- **Sources de l'intérieur.** [Bilweb Auctions, 245 GL](https://bilwebauctions.se/en/juniauktion-2-2025/volvo-245-gl-54002) (sièges, banquette, planche, coffre) ; [Classic Trader, 240 GL break 1990](https://www.classic-trader.com/uk/cars/listing/volvo/240/240-gl/1990/453989) (dos des dossiers, appuie-tête avant et arrière) ; [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Volvo_240_innen.JPG). Aucune photo dans le dépôt. Cotes des sièges estimées sur photos.
- **Forme.**
  - Silhouettes avant et après superposées à 2,5 mm par point (profil, face, dos, dessus) : recouvrement 0,99957, 0,99926, 0,99959, 0,99979 en xHigh ; 1,00000 en Standard.
  - Écart de surface de la peinture : 0,13 mm en moyenne, 1,24 mm au plus. Garniture noire : 6,8 mm au plus, dans les passages de roue.
  - Standard réexporté : mêmes triangles un à un que l'export d'avant.
- **Trous et recouvrements.** 1,6 million de rayons autour de la voiture : 5 615 touchaient l'intérieur ou un envers, 426 maintenant, tous sur les bras de rétroviseur, l'échappement, la baguette et le bas de caisse. Habitacle : aucune arête ne traverse la caisse ou les vitres (bras de rétroviseur d'origine à part) ; seul contact, 2 mm entre la jupe de la banquette et le plancher du coffre, même matière. `WHEELCLASH` 0.
- **Tests, avant et après, dans les deux jeux et les deux qualités.** Rendu logiciel.
  - Mêmes 29 vues : neuve sous 15 angles, chocs avant, arrière, côté, coin et tonneau, gros choc latéral (trois vues), vitres cassées (quatre vues), cockpit intact et cassé. Standard : images d'avant et d'après identiques à l'œil, éclats au hasard près. xHigh : seul l'habitacle change. 0 erreur de page, 0 `SCRIPT ERROR`.
  - Pièces perdues et vitres cassées en xHigh, mêmes tirages : web 80 sur 80 identiques (8 chocs, 10 tirages), Godot 40 sur 40 (8 chocs, 5 tirages).
  - Web avant chargement du poste de conduite : le modèle montre sa planche et son volant, sans jour sous le pare-brise.
  - Dessins groupés : `lots_web.js` xHigh et Standard (9 états), `lots.tscn` xHigh et Standard (5 stades), 0 écart.
  - Godot : `cockpit_fit`, `cockpit_match` (xHigh Fury, Standard Nawak), `crush_box`, `wheel_damage`, `fury_kits` en xHigh : OK. Import sans erreur.
  - `test_dfv_packages.py` 47 + 47, `test_web_vehicle_packages.js` 94 paquets : OK.
  - `d1`, `rd`, `x4`, seuls autres véhicules à `xqmix`, réexportés en xHigh avec le générateur modifié : mêmes triangles un à un.
- **Défauts d'origine relevés, non corrigés** (ils touchent le Standard ou les optiques, exclus de la demande).
  - `wg` n'est pas dans `FLUSH` (`docs/index.html`, `car_damage.gd`) : portes et aile avant découpées couvrent la baguette de flanc, visible seulement derrière la porte arrière ; il reste une ombre à sa place. L'y ajouter la rendrait visible sur toute la longueur, en Standard comme en xHigh, dans les deux jeux.
  - Les bras de rétroviseur, nommés `arm`, sont rangés avec l'intérieur : absents hors xHigh.
  - Feux arrière et clignotants se confondent sur environ 9 cm² de chaque côté.
- **Limites.** Non testé sur iPhone, Mac, vraie carte graphique ni rendu Mobile de Godot ; FPS et mémoire non mesurés. Bras de rétroviseur, feux et baguette laissés tels quels (défauts ci-dessus).
- **Passation.** Mission terminée. Pull request vers `main` et fusion demandées par le propriétaire. Prochaine action : contrôle sur appareil réel ; décider pour `FLUSH`.

## 23 décembre 2026 — Rapace (x3) · Modèle Standard sous la limite de poids, vrais sièges

Claude Code · `claude/lucid-euler-u0ki21` · base [12a81fe](https://github.com/aqmtsoudage/Destruction-Fury/commit/12a81fe) (`main`) · Web et Godot · suite de l'entrée « Rapace (x3) : faces avant et arrière refaites sur plan coté, faux logos »

- **Demande du propriétaire.** Alléger `x3` sans changer son aspect, lui donner deux sièges avant sport et une banquette d'après photos, même facture que `w2`. Vitres, silhouette, optiques, lignes, pièces détachables et données de jeu inchangées ; extérieur xHigh gardé.
- **Avant.** 59 435 triangles en Standard, intérieur en simples blocs.

  | | Avant | Après | Limite |
  |---|---:|---:|---:|
  | Triangles Standard | 59 435 | 49 043 | 50 000 |
  | Triangles xHigh | 132 042 | 139 604 | 150 000 |
  | Objets (deux qualités) | 54 | 54 | 55 |
  | Matières (deux qualités) | 22 | 22 | 25 |
  | Caisse peinte Standard | 23 961 | 19 790 | |
  | Garniture noire `btrim` Standard | 13 477 | 7 983 | |
  | Vitres Standard | 2 594 | 2 027 | |
  | Habitacle xHigh, pilote compris | 1 980 | 9 534 | 10 000 |

- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**
  - `x3_allege` (nouvelle), appelée par `X3Skin.fin` en Standard seulement : retire les sommets les moins visibles de la caisse finie, sans déplacer les autres. Bornes : 0,4 mm d'écart de forme sur la tôle visible, 2,2 degrés d'écart de reflet, 85 mm d'arête pour que la tôle se froisse encore ; plus larges au dessous, dans les passages de roue et au bord caché des ouvertures.
  - `ht_body` (partagé) : appelle `fin` si la surface le déclare ; sinon rien ne change.
  - `coussin` (partagé) : option `us`, rangs en long donnés par l'appelant, sans couture en travers ; sans elle, même bloc qu'avant.
  - `x3_habitacle` et `x3_alveoles` (nouvelles, clé `interieur`) : sièges à épaules et appuie-tête intégré, banquette 40/20/40, cuir fauve, bande noire à alvéoles, coques, console, plancher. Blocs simples en Standard. Planche, volant et pilote : ceux de `interior`. Aucun logo.
  - Cuir nommé `cuirx3`, corrigé après le premier commit : le jeu web garde une matière par nom pour tous les véhicules (`VMAT`), donc `seatm` prenait la couleur du premier véhicule chargé.
- **Sorties** : paquets web, .glb, bloc `x3` de `vehicles_meta.gd` (matière du cuir seulement). Guide : `x3` retiré des dépassements ([vehicules.md](guides/agents/vehicules.md)). Fiche du menu non refaite.
- **Sources de l'intérieur.** [Dossier de presse du constructeur](https://www.press.bmwgroup.com/usa/article/detail/T0301383EN_US/the-new-2020-bmw-x5-m-and-x6-m), photos P90367329 (siège avant), P90367330 (banquette), P90367318 (coffre ouvert). Aucune photo dans le dépôt.
- **Forme.**
  - Silhouettes avant et après superposées, tirées des .glb livrés (profil, face, dessus, 300 px par mètre du jeu) : identiques en xHigh, recouvrement 0,99995 ou plus en Standard.
  - Écart de l'ancienne caisse Standard à la nouvelle : 0,12 mm pour 95 % des points de tôle peinte, 0,92 mm au plus ; vitres 0,96 mm au plus ; garniture 1,95 mm au plus.
  - xHigh : tous les groupes extérieurs identiques, sauf 8 triangles de plus dans la maille du bouclier avant. Le générateur de `main` sans ce changement les produit aussi.
  - Habitacle : aucun contact entre les sièges ou la console et la caisse.
- **Tests faits.**
  - `CHECKW=1` : `WHEELCLASH` 0 dans les deux qualités. Paquets 47 + 47 et chargement web : OK. Import Godot sans `SCRIPT ERROR`.
  - Web (Chromium, rendu logiciel) et Godot 4.7 (Compatibility, OpenGL logiciel, copie hors dépôt), Standard, avant et après : vues neuves, chocs avant, arrière, côté, gros choc latéral, coin, tonneau, gros choc avant, vitres cassées. Mêmes pièces perdues à chaque choc, un tirage. Cockpit Godot intact, vitres cassées et après choc : même œil.
  - `w2` xHigh exporté avec l'ancien et le nouveau script : même nombre de sommets et de triangles, même description.
  - Fichiers définitifs : `cockpit_fit` OK ; `cockpit_match` OK (Low, Standard, xHigh) ; `fury_kits` OK (High, xHigh) ; `crush_box` OK, mêmes résultats avant et après (Standard, xHigh) ; `lots.tscn` OK, 5 stades sans écart, et `lots_web.js` OK, 9 états sans écart (Standard, xHigh).
  - Godot, 11 chocs, 8 tirages chacun, avant et après : mêmes pièces perdues, à un aileron près au gros choc latéral Standard (7 fois sur 8 avant, 8 sur 8 après). Au même choc, la vitre de custode éclate 7 fois avant et 5 après en Standard, 5 et 5 en xHigh : l'écart vu sur un tirage tient au hasard.
  - Web, 11 chocs, 12 tirages chacun : mêmes pièces perdues et mêmes vitres cassées avant et après, dans les deux qualités. Aucune erreur de page.
  - Captures web et Godot refaites sur les fichiers définitifs, mêmes vues avant et après, Standard et xHigh, cockpit compris : même aspect extérieur, cuir de la bonne couleur.
  - Après fusion de `main` (`f05ccbe`, Baroudeur et Volvic) : `x3` réexporté avec le script fusionné, 49 043 et 139 604 triangles, `WHEELCLASH` 0 ; paquets 47 + 47 et chargement web OK. Tests en jeu non refaits : aucun fichier `x3` ni code de jeu modifié par la fusion.
- **Limites.** Godot xHigh : aux chocs latéraux, la tôle enfoncée passe derrière le pilote et les sièges, qui se voient au travers ; déjà le cas avant avec le pilote et les blocs, et sur la banquette de `w2`. Non testé sur iPhone, Mac, vraie carte graphique ni rendu Mobile de Godot ; FPS et mémoire non mesurés. Cotes des sièges estimées sur photos.
- **Passation.** Prochaine action : relecture de la pull request par le propriétaire ; ne pas fusionner sans sa demande.

## 23 décembre 2026 — Savane (rv) · Modèle allégé, vitres ouvertes, vrais sièges

Claude Code · `claude/loving-meitner-9hygpv` · base `6ad43cd` · Web et Godot

- **Demande du propriétaire.** Alléger `rv` sans changer son aspect, retirer le panneau noir laqué derrière les vitres, ouvrir la tôle, passer le verre en `glassx`, poser deux sièges sport et une banquette. Ni silhouette, ni optiques, ni lignes, ni pièces détachables, ni données de jeu.
- **Avant.** Au-dessus des limites dans les deux qualités (dernière reprise : commit 14d5711). Chaque verre était posé à 1 cm devant un panneau noir plein, l'habitacle était fait de blocs.
- **Poids** (dans les `.glb`, avant : `main`).

| | Standard avant | Standard après | xHigh avant | xHigh après | Limite |
|---|---|---|---|---|---|
| Triangles | 55 882 | 48 611 | 205 083 (208 509 exportés) | 110 612 | 50 000 / 150 000 |
| dont sièges, plancher et console | | 120 | 648 | 9 616 | 10 000 en xHigh |
| Habitacle entier (planche, pilote, bras de rétroviseurs) | | 1 300 | 2 372 | 11 340 | |
| Objets | 60 | 51 | 60 | 52 | 55 |
| Matières | 25 | 24 | 25 | 25 | 25 |
| `.glb` (octets) | 2 577 552 | 2 253 336 | 7 210 188 | 4 377 140 | |
| `.dfv.gz` (octets) | 553 394 | 483 880 | 1 722 583 | 1 006 947 | |

- **[tools/blender/blend_cars.py](tools/blender/blend_cars.py)**, seul code modifié
  - `subdiv_body` : niveau `n` facultatif ; `build` lui passe la clé de fiche `xqs` et garde la cage dans `S['cage0']`. `rv` : `xqs=1`.
  - `RvKit` (sert à `rv` seul) : `dense` repart de la cage au niveau 2, donc la pose des pièces et les reflets restent ceux d'avant ; `cutter(ouv=True)` et `carve` percent la tôle derrière chaque vitre ; `fill(trous=)` évide les encadrements, sans retour au bord du verre ; `band(bouts=False)` retire les bouts cachés.
  - `carve` : dessous et parois intérieures détachés des bas de caisse (2 mm). Soudés, une porte arrachée emportait la tranche entière du plancher ; ce défaut existait déjà.
  - `rv_rear`, `rv_front`, `rv_sides` : encadrements évidés sous le bord des verres, verres sans tranche, ailes et contours moins denses en Standard, embouts d'échappement à 24 côtés au lieu de 32. Essuie-glaces posés sur la peau d'avant découpe : `wipers()` ne trouvait plus de tôle.
  - `rv_piqure` et `rv_habitacle`, nouvelles : sièges sport à épaules resserrées et appuie-tête en trapèze, banquette à trois places, piqûre en nid d'abeille, console, plancher soudé au pied de pare-brise et garniture des passages de roue arrière. Blocs simples en Standard. Planche, volant et pilote : ceux de `interior`.
  - `coussin` : `rangs` facultatif (sections de plus). Défaut inchangé.
  - `SPEC0` de `rv` : `xqs`, `glassx`, `interieur`, `fusmat` (matières proches jointes à leur support).
- **Fidélité.** Silhouettes superposées sur les `.glb` livrés, 3,3 mm par point : Standard 0,99867 (profil), 0,99994 (face), 0,99998 (dessus), 0,99994 (arrière), 3,3 mm d'écart au plus ; xHigh 0,99840, 0,99946, 0,99971, 0,99947, 6,7 mm au plus. L'écart de profil vient du dessous, remonté de 2 mm. Contre le plan coté : 0,9870 / 0,9867 / 0,9944 / 0,9575, contre 0,9871 / 0,9867 / 0,9944 / 0,9574. Tôle peinte en xHigh : 0,10 mm d'écart médian, 1,2 mm pour 99 % des points, 4,1 mm au plus.
- **Peinture devant les vitres** (tir de rayons sur toutes les vues) : aucune tache dans les deux qualités.
- **Défauts trouvés et corrigés en route.** Au gros choc latéral, plancher et sièges partaient avec la porte arrière en xHigh : ils ne touchaient que le bas de la porte. Le pied de rétroviseur bougeait avec les bras du pilote, les deux objets s'appelant `arm`. Dans la vue cockpit, la tranche des verres et le retour des encadrements flottaient en filets brillants : supprimés.
- **Effets de bord.** Le verre a sa boîte dans `vehicles_meta.gd` (`static` → `glass`) : boîte de contact de la cabine et plaques Fury suivent la vraie cabine, comme sur les autres véhicules à vitrage de caisse. Deux cotes de ce fichier bougent de moins de 3 mm. Pare-brise plus clair, il reflète le ciel ; essuie-glaces visibles dans la vue cockpit.
- **Sources de l'habitacle** (non versées au dépôt) : [Auto Express, essai 2018](https://www.autoexpress.co.uk/104598/new-lamborghini-urus-2018-uk-review-pictures) pour le siège avant et la banquette ; [Auto Express, présentation 2017](https://www.autoexpress.co.uk/101947/new-lamborghini-urus-suv-revealed-pictures) pour la vue d'ensemble. Cotes des sièges estimées sur photos. Aucun emblème ni nom de marque.
- **Pertes de pièces, avant / après.** Godot : Standard, 7 chocs sur 10 tirages, identiques ; xHigh, 8 tirages, identiques sauf 16 pare-chocs au lieu de 15 au gros choc latéral. Web, 8 chocs sur 8 tirages : mêmes pièces, à un tirage près en Standard. En xHigh, choc de côté et tonneau repris sur 150 tirages : choc de côté équivalent (grille 64 / 66, échappement 17 / 14, becquet 16 / 12, pare-chocs 3 / 7) ; au tonneau, le becquet part un peu plus souvent (72 / 94).
- **Tests Web** (Chromium, rendu logiciel), avant et après, Standard et xHigh : sept vues neuves, chocs avant, arrière, côté, coin, tonneau, gros choc avant, gros choc latéral, vitres cassées, trois vues cockpit ; 0 erreur. `lots_web` : 0 écart. `web_test.js` non lancé (ne démarre plus sur `main`, voir l'entrée `rd`) ; captures faites par un script non versé.
- **Tests Godot** (4.7, OpenGL logiciel, copie hors dépôt), avant et après, Standard et xHigh : mêmes vues et mêmes chocs, cockpit vitres intactes et cassées, temps clair imposé ; 0 `SCRIPT ERROR` à l'import et en jeu. `cockpit_fit` (`rv`), `cockpit_match` Standard Nawak et xHigh Classique, `fury_kits` High et xHigh, `lots` Standard et xHigh : OK. `crush_box` Low et xHigh : dégâts identiques, à 0,1 point près sur un choc. `wheel_damage` non lancé.
- **Paquets et générateur.** `test_dfv_packages.py` 47 + 47, `test_web_vehicle_packages.js` : OK. `WHEELCLASH` 0 dans les deux qualités. Réexport xHigh de `w2` avant et après ces changements : seul l'ordre des sommets du casque diffère, ce qui arrive déjà d'un export à l'autre. `rd` en xHigh : mêmes groupes et mêmes triangles que son paquet.
- **Limites.** Rendu logiciel seulement : aucun FPS, aucun iPhone, Mac ni carte graphique réelle ; rendu Godot Mobile et multijoueur non essayés. Fiche du menu non refaite, l'extérieur n'ayant pas changé.
- **Guide.** [vehicules.md](guides/agents/vehicules.md) : `rv` retiré de la liste des dépassements, clé `xqs`, deux règles sur l'habitacle et les bords de vitre.
- **Fusion de `main`** (f05ccbe, PR 210, `wg` seul) : conflits dans `subdiv_body` et son appel, ce journal et la liste des dépassements, les deux côtés gardés. Générateur fusionné : `rv` (Standard, xHigh) et `wg` (xHigh) redonnent les sommets et triangles de leurs paquets, `WHEELCLASH` 0. Tests des paquets refaits : OK. Captures, chocs et tests Godot non rejoués, `rv` n'ayant pas changé.
- **Seconde fusion de `main`** (8670611, PR 213, `x3`) : conflits dans `coussin` (`rangs` et `us` gardés tous les deux), ce journal et la liste des dépassements. Générateur fusionné : `rv` et `x3`, Standard et xHigh, redonnent les sommets et triangles de leurs paquets, `WHEELCLASH` 0. Tests des paquets, import Godot et `cockpit_fit` (`rv x3`) refaits : OK. Captures et chocs non rejoués.
- **Passation.** Mission terminée. Fusion de la PR 211 dans `main` demandée ensuite par le propriétaire. Prochaine action : contrôle sur appareil réel.

## 23 décembre 2026 — Coût par pixel en jeu : sol, peinture, herbe

Claude Code · `perf/web-pixel-en-jeu` · base `4f68ffc` · suite de l'entrée « Nuit plus légère » · Web uniquement ([docs/index.html](docs/index.html))

- **Demande du propriétaire.** « Les optimisations à aller chercher sont surtout dans le ingame, toute optimisation augmentant la qualité et les FPS du jeu sont à prendre. »
- **Mesure de départ** (xHigh mobile simulé, rendu logiciel). Le processeur n'est pas la limite : 5 ms par image en médiane, 15 ms au 99e centile pendant les chocs. Par pixel, le sol et les grands décors prenaient 50 à 57 % de l'image, les voitures 33 à 37 %.
- **Sol** (`bTex`, `rTex`, `HEXG`, `HEXC`, fissures, `grime`) — Relief et rugosité lus sans filtrage anisotrope, comme le Dôme le faisait déjà. Mosaïque de détail : une lecture au poids inférieur à 0,5 % est sautée, et plus rien n'est lu au-delà du fondu (80 m) ; 7,4 → 3,9 lectures par pixel au Stade. Boucle des fissures seulement là où elles se voient. Béton : une projection sur trois quand la face est droite.
- **Peinture** (`LIV_GLSL`) — Boue, rayures, apprêt et rouille calculaient dix bruits par pixel, même sur une voiture propre et intacte ; chacun est maintenant conditionné à son effet. Usure : même règle des projections.
- **Herbe et public** (`vLit`, `a2c`, `tuftOrd`) — Projecteurs, phares et feux calculés aux sommets (diffus et reflet), soleil et ombres toujours au pixel ; aussi pour les tiges brisées du maïs (`LEAFM`). Herbe dessinée après le décor, zone la plus proche d'abord. Qualité : bords découpés de l'herbe, du public et des grillages lissés par le MSAA (`alphaToCoverage`), quand Lissage est actif.
- **Mémoire vidéo** — Profondeur de la carte d'ombre invalidée après le tracé (`shNoZ`), écran sans tampon stencil. Sans effet mesurable en rendu logiciel, destiné aux puces de téléphone.
- **Résultats**, image entière, `main` et la branche alternés, 8 voitures dont 4 épaves en feu : Stade nuit −24,9 %, Stade jour −22,5 %, Maïs nuit −21,1 %, Casse nuit −19,6 %, City jour −19,2 %, Parking nuit −18,1 %. Sol seul : −25 à −42 % selon l'arène, sauf au Dôme (déjà fait). Voitures seules : −30 % neuves, −26 % abîmées. Caméra au ras de l'herbe la nuit : −15 % par les seules lampes aux sommets.
- **Même image.** Sol : écart moyen de 0,1 à 0,8 niveau sur 255 (jour, et nuit sans phares dans le champ) ; à la Casse et au Parking de nuit, les écarts restants sont ceux de `main` contre lui-même (phares, traces). Peinture : 35 pixels au-delà de 2 niveaux en neuf, 1 023 en abîmé sur environ 560 000. Lampes aux sommets : 0,3 niveau en moyenne, 0,5 % des pixels au-delà de 3.
- **Contrôles.** Aucun shader compilé en match (Stade et Casse de nuit, Maïs de jour). Parties sans erreur de page : Stade nuit xHigh, Maïs nuit xHigh, Clairière High, Dôme nuit Standard, City xHigh ordinateur. `tools/test_web_vehicle_packages.js` passe.
- **Essayé, non retenu.** Bruit du sol gravé dans une texture : +7 % (le sol est déjà limité par ses lectures). Zones d'herbe de 25 m au lieu de 60 : aucun gain, 16 dessins de plus. Seuil de la mosaïque à 2 % : 1 à 2 % de gain, écart visible sur les chiffres.
- **Limites.** Ni iPhone ni carte graphique réelle : le gain en FPS n'est pas connu. Le rendu logiciel ignore l'anisotropie de `textureGrad`, le détail au loin est à regarder sur un vrai appareil. Godot non touché : `shaders/ground.gdshader` et le shader de peinture ont les mêmes calculs et pourraient recevoir les mêmes conditions.
- **Reprise.** Relever le compteur sur iPhone, puis décider de relever ou non la résolution maximale (`DPRMAX`, 2 aujourd'hui).

## 23 décembre 2026 — Conduite · Transmissions, puissance et couple réels pour les 47 véhicules

Claude Code · `claude/beautiful-darwin-3kydvx` · base `46d5f01` · Web et Godot, mêmes valeurs et mêmes formules

- **Demande du propriétaire.** « Reprendre tous les paramètres des véhicules, contrôler leur motricité (traction, propulsion, 4x4, intégrale), contrôler les couples et puissances […] rendre tout cohérent et également intéressant dans le gameplay, sentir les différences. » L'équilibre des véhicules entre donc dans le périmètre, pour cette mission.
- **Avant.**
  - Transmissions fausses : `mv` et `ht` en traction, `x3` en propulsion, `dp` affiché « 6x6 ». Toutes les intégrales de route affichées « 4x4 », sauf `d1`.
  - Moteurs faux : `sp` et `pk` en V8 (4 cylindres), `rc` et `ht` en 4 cylindres (6), `rv` en 4 et `mv`, `x3` en 6 (V8), `mk` et `x4` en V8 (6 et 4 cylindres), `jp` en 6 (4), `ml` diesel (essence), `dt` diesel (essence, 3 cylindres), `tr` et `tw` en 6 (4 et 8).
  - Masses loin du réel : `mk` 3 400 kg (2 214), `rm` 3 000 (2 405), `pk` 2 350 (1 515), `sp` 1 380 (1 103), `rv` 1 750 (2 200), `x3` 1 900 (2 310), `ht` 1 120 (1 477)…
  - Couple réglé à la main, de 0,49 fois le réel (`mu`) à 4,48 fois (`pk`). Notes de la fiche écrites à la main. Même courbe moteur, même répartition 45/55 et même vivacité pour tous ; à quatre roues motrices, l'adhérence des deux essieux s'additionnait sans tenir compte de leur charge.
- **Changement : une seule loi, des données réelles.** `TYPES` et `REAL` portent `ch`, `rp`, `nm`, `rt`, `wf`, `tf`, `lag`, `vm`, `ev`, `eng`, `tv`, `tt`, `mr`, avec `mass`, `red`, `cyl`, `diesel`, `gears`, `fin` corrigés. `tq`, `stats` et `drvn` sont retirés des données et calculés après la mise à l'échelle. Règle durable, clés et caractère voulu : [vehicules.md](guides/agents/vehicules.md).
  - Couple en jeu : couple réel × 1,6 × (150 / puissance par tonne)^0,4. L'ordre réel est gardé, l'écart est resserré : au réel strict, une `u1` ne pourrait rien contre une `mu`. Écarté : le couple réel seul (petites clouées au départ, grosses incontrôlables) et les coefficients par véhicule (l'état d'avant).
  - Camions : masse de jeu inchangée (4 600 kg au plus), couple ramené par leur masse réelle `mr`.
- **[docs/index.html](docs/index.html)** : `TYPES`, bloc `PWK` / `engT` après `VSC`, `DRV`, `drvName`, `CATS` (ordre par masse réelle), `Car.step` (direction, régime électrique, turbo, vitesse maximale, motricité par essieu avec transfert de charge et report à quatre roues motrices, freins, frein à main, marche arrière, lever de pied, glissade de l'arrière), pétarade réservée aux 4 cylindres à essence, `engBayGeo` (moteur transversal `tv`), `vehInfo`, `openFiche`, conseils de chargement et d'aide.
- **Godot** : [vehicle_types.gd](scripts/data/vehicle_types.gd) (`REAL`, `_drive`, `_note`, `DRV`, `drive_name`, `drive_hint`), [car.gd](scripts/vehicle/car.gd) (`setup`, `_eng_tq`, `_surf`, `_integrate_forces`), [shop.gd](scripts/data/shop.gd) (`STATS` et `DRIVE_HINT` retirés, `CATS`), [main_menu.gd](scripts/ui/main_menu.gd), [loading_screen.gd](scripts/ui/loading_screen.gd), [sound.gd](scripts/core/sound.gd), [engine_bay.gd](scripts/vehicle/engine_bay.gd).
- **Ce que l'on doit sentir**, médianes du banc hors camions :

| | Traction | Propulsion | Quatre roues motrices |
|---|---:|---:|---:|
| 0-50 km/h dans la boue (s) | 3,88 | 3,30 | 1,88 |
| 0-25 km/h en marche arrière (s) | 0,63 | 1,26 | 0,56 |
| Dérive sur terre, volant tourné, plein gaz (°) | 1,9 | 17,6 | 3,9 |

  Dans la boue, un 4x4 met 1,33 fois le temps du goudron, une intégrale 1,68, une propulsion 2,18. En moyenne, 0-30 et 0-50 ne bougent pas (0,93 et 1,70 s) : le rythme des matchs est gardé.
- **Équilibre, matchs entre IA** (web, sans rendu, huit véhicules tirés au sort ; place moyenne de 0, premier, à 100, dernier, puis victoires, 12,5 % au hasard) :

| | Traction | Propulsion | Intégrale | 4x4 | Camions | Véhicule le mieux / le moins bien placé |
|---|---:|---:|---:|---:|---:|---:|
| Avant, 566 matchs | 49 · 8 % | 50 · 8 % | 42 · 12 % | 33 · 26 % | 35 · 25 % | 20 / 73 |
| Après, 186 matchs | 43 · 9 % | 44 · 13 % | 45 · 13 % | 40 · 16 % | 42 · 22 % | 37 / 67 |

  Durée moyenne d'un match : 52 à 65 s selon l'arène, contre 51 à 67. Erreur d'environ 6 points de place par véhicule après, 3 avant. Une série de 261 matchs sur un réglage presque identique (blindage des légères un peu plus bas) donne les mêmes moyennes à 3 points près.
- **Sources.** Zeperfs, fiches 6621, 1025, 6203, 9231, 8742, 1499, 8635, 279, 1820, 1324 ; auto-data.net, pages 46703, 51122, 37719, 32263, 42381, 33121, 25701, 41219, 49888 ; Ultimate Specs 149445 ; L'Argus (RAV4, A110, Mustang) ; brochures Toyota Japon (Land Cruiser 70), Fuso Nouvelle-Zélande (FN2428), Isuzu Australie (FVZ) ; carsales (Hilux 1993) ; Encycarpedia (Bronco, X5 M, Kodiaq, 240) ; Wikipédia (Renault Trucks D, Ikarus 55) ; guides du dépôt pour les Classics et les utilitaires. Valeurs lues dans des résultats de recherche, pages non ouvertes une à une.
- **Estimé, non sourcé** : couple total du `ra` hybride (320 N·m), masses réelles `mr` des camions, puissance et couple du `mx`, couple du `tw`, vitesses au rupteur d'où sont tirés les rapports de boîte des 29 véhicules corrigés, répartition de poids `wf` de `rc`, `mv`, `sd` et de la plupart des anciennes, `tf` de `ec` et `d1`, temps de réponse des turbos. Le `bs` reprend le moteur de l'Ikarus 55.
- **Tests.**
  - Nouveaux : [drive_web.js](tools/regression/drive_web.js) (données complètes et cohérentes, banc, caractère par transmission) : `DRIVE WEB OK (47 véhicules)`. [drive.gd](tools/regression/drive.gd) (la vraie physique de Godot comparée au web) : `DRIVE OK : 47 véhicules comparés au web, 0 avec écart`.
  - Web, Chromium en rendu logiciel : parties Classique (`mu`, Parking), Fury (`mv`, Stade) et Nawak (`ht`, Casse auto), 0 erreur ; carte et fiche en 393 × 740, 760 × 360 et 1280 × 720, aucun texte coupé ; moteur capot retiré sur 14 véhicules ; `look_touch_web`, `lots_web` (`mv`), `test_web_vehicle_packages.js` : OK.
  - Godot 4.7.2 sans affichage : `fury_match` High Fury, Nawak et Classique, `wheel_damage` Low et xHigh, `crush_box` Low et xHigh, `fury_kits` High, `cockpit_fit`, `look_touch` : OK, aucun `SCRIPT ERROR`. Carte et fiche des 47 véhicules : libellé, conseil et notes justes, captures de `gt` et `cp`. `test_dfv_packages.py` : 47 + 47.
- **Limites.** Aucun essai sur iPhone, Mac ni manette : la sensation reste à juger en main. Multijoueur non essayé. Chocs de face et rayons de braquage du guide Utilitaires non rejoués. Foncer droit dans un mur plein gaz élimine un peu plus vite les plus puissantes (`mu` 3,3 s contre 4,1, médiane au Parking), car elles y arrivent plus vite.
- **Vu en passant, non touché.** `rc`, `sp` et `s5` montrent un moteur sous le capot avant alors que le leur est derrière (les deux versions). Dans Godot, `MainMenu._close_sheet` écrit une `SCRIPT ERROR` de tableau non typé à la fermeture d'une fiche, sans effet visible, depuis `0135164`.
- **Passation.** Travail terminé sur la branche, non fusionné. Prochaine action : essai en main par le propriétaire ; pour un véhicule trop fort ou trop faible, régler `armor`, jamais `ch`, `nm` ni `mass`.

## 23 décembre 2026 — Heure et météo par arène, nouveaux ciels de City et de la Casse auto

Claude Code · `claude/laughing-bardeen-0cl6ry` · base `4f68ffc` · Godot et Web · suite des refontes de City, de la Casse auto, du Skatepark et du Champ de maïs

- **Demande du propriétaire.** « Météo dynamique uniquement disponible pour les map stade, clairière et parking. Pas de météo pour la map dôme car en intérieur. Uniquement météo de couché de soleil pour la map skate Park sans pluie. Refaire une météo unique pour la map city, libre court à toi choisi la meilleure météo et ciel possible. Une seule météo pour la map champ de maïs, jour soleil que tu as fais est parfaite. Trouve une météo et ciel parfaite je dirait de nuit au crépuscule. » La dernière phrase ne nomme pas d'arène : appliquée à la Casse auto, la seule non citée.
- **Avant.** Jour ou nuit au choix dans les huit arènes ; en High et xHigh, temps au choix ou évolutif partout sauf au Dôme. City, Skatepark, Champ de maïs et Dôme avaient une nuit sur la photo commune ; la Casse auto, un jour et une nuit de pleine lune.
- **Règle** ([scripts/arena/weather.gd](scripts/arena/weather.gd) `SOLE`, `wants_night`, `start` ; [docs/index.html](docs/index.html) `SOLE`, `setTod`, `wxStart`, `wxUpd`) — Deux tables identiques donnent l'heure (jour ou nuit) et le nom affiché des arènes à lumière unique. Elles passent avant le réglage du joueur et, dans Godot, avant celui de l'hôte. Ces arènes ne construisent plus la pluie, ne changent jamais de temps et ne modifient pas les préférences enregistrées. Stade, Clairière et Parking : rien ne change.
- **Menus et affichage** (`MainMenu._hour_weather`, `Hud.weather_text`, `renderOpts`) — « Heure » et « Météo » au Stade, à la Clairière et au Parking ; ailleurs une seule ligne « Météo » avec le nom de la lumière. La ligne météo en jeu y est masquée.
- **Skatepark, Champ de maïs, Dôme** — Lumière de jour existante gardée telle quelle, nuits retirées. Au Skatepark en High, le voile léger du temps « Soleil » (couverture 0,22, lue aussi par le vent et la fumée) est posé une fois pour toutes.
- **City, « Crépuscule après l'averse »** — Ciel `afterglow` : photo belfast_sunset_puresky (Poly Haven, CC0), lueur dans l'axe du boulevard, nuages cramoisis. Lueur rose orangé basse (15°), ombres violettes. Phares allumés, sans faisceau ni lumière au sol : à cette heure ils n'éclairaient rien de visible. Éclat du soleil bas ramené à 0,3 sur toutes les matières, dans les deux versions. Le sol est mouillé à l'œil seulement (`CITY_WET`, `uWet`) : `Weather.wet` et `WX.wet`, lus par l'adhérence, restent à 0.
  - Lumière des lanternes, des vitrines et du cinéma au sol, arrêtée par les immeubles : calculée par `Ground.city_lamps` ([tools/gen_ground.py](tools/gen_ground.py)), canal B de `city_rt.webp` et de `city_sol_r.webp`. Les vraies lampes de High n'éclairent plus le sol (`Arena.GROUND_LAYER`).
  - Halos et reflets étirés sur la chaussée : [shaders/city_lamp.gdshader](shaders/city_lamp.gdshader) et `cityGlow`, un seul dessin, toutes qualités. Vitrines éclairées avec marchandises en silhouette : [shaders/city_shop.gdshader](shaders/city_shop.gdshader) et son équivalent web.
- **Casse auto, « Nuit au crépuscule »** — Ciel `ember` : photo syferfontein_0d_clear_puresky (Poly Haven, CC0), braise à l'horizon ouest, bleu nuit au-dessus, premières étoiles (scintillantes en High et xHigh, `sky_stars` = 2). Stade éteint (projecteurs, faisceaux et halos ne sont plus construits), l'atelier reste seul allumé. La scène « après la pluie » est permanente.
  - Flaques : miroir du ciel calculé par la même formule dans les deux versions (`ember_sky`, `emS`), au lieu d'une teinte fixe. L'ancien reflet laissait un liseré blanc au bord des flaques face au couchant dans Godot.
- **Reflets web** (`ENV.c6`) — En City et à la Casse, le cube des reflets vient de la photo du ciel (`docs/tex/env_*.jpg`, copie de ceux de Godot) et non plus du cube peint.
- **Compatibilité (Godot).** Mesuré : Godot 4.7 y mélange les couleurs avant la conversion d'écran quand la 3D est réduite (Low), après quand elle est à 100 %. Une addition simple brûlait les reflets de City au blanc. `city_lamp.gdshader` y utilise un fondu « écran », contrôlé dans les deux cas.
- **Outils.** [tools/gen_sky.py](tools/gen_sky.py) : `afterglow`, `ember`, horizon remonté (`lift_haze`), étoiles (`add_stars`), sorties web. [tools/gen_blue_sky.py](tools/gen_blue_sky.py) : un seul ciel, images identiques à l'octet. [tools/gen_map_previews.gd](tools/gen_map_previews.gd) : cadrage de la Casse vers le couchant ; vignettes de City et de la Casse refaites. Bancs [tools/regression/meteo.gd](tools/regression/meteo.gd) (voiture posée au sol, elle flottait à 55 cm) et [meteo_web.js](tools/regression/meteo_web.js).
- **Retirés** (plus lus par le jeu, reconstructibles avec les outils) : `blue_b_*`, `evening_2k`, `evening_env`, `docs/tex/sky_city.jpg`, et le banc `casse_nuit_bascule.py` (bouton Jour/Nuit de la Casse). `evening_4k` reste dans le dépôt, matière des nuages de deux outils, et sort des exports (`export_presets.cfg`).
- **Coût : demande du propriétaire.** « Il ne faut pas que ce soit plus coûteux que l'ancienne version stp optimise autrement. » Repère retenu : l'ancien **jour** de chaque arène, le moins cher des deux.
  - **Godot, Casse** ([scripts/arena/casse_night.gd](scripts/arena/casse_night.gd) `Bati`, [shaders/casse_atelier.gdshader](shaders/casse_atelier.gdshader), [shaders/casse_lampe.gdshader](shaders/casse_lampe.gdshader), [shaders/inc/casse_wet.gdshaderinc](shaders/inc/casse_wet.gdshaderinc)) — Atelier en un seul maillage, lumière intérieure précalculée. Rouille en 2 lectures de texture. Projecteur, atelier et phares calculés aux sommets du sol, pas à chaque pixel. Les vraies lampes n'éclairent que ce qui est proche (`LAMP_MASK`, `Arena.NEAR_LAYER`). Portée des ombres en match : 42 m. Un seul bruit pour le relief et les flaques (`vn2_d`) ; grandes plaques humides calculées aux sommets (`v_bg`).
  - **Godot, City** — Lampes ponctuelles des lanternes retirées (leur lumière est peinte dans le sol) ; 7 lampes de vitrines et du cinéma en High. Reflets sur la chaussée : une seule ondulation calculée au lieu de deux, bandes plus étroites là où rien ne se voyait.
  - **Godot, commun** — Les faisceaux de phares de toutes les voitures partagent un dessin (`CarExtras.BeamPool`), créé quand la première voiture entre en scène (`Beams._ready`). La première écriture (`e615f84`) le demandait à la construction de la voiture, encore sans parent : il n'était jamais créé, et les faisceaux manquaient dans toutes les arènes de nuit. Trouvé sur les captures avant/après du Stade, corrigé. Sol ([shaders/ground.gdshader](shaders/ground.gdshader)), toutes arènes : relief lu sans filtrage anisotrope, comme la PR 212 sur le web ; fissures, bruits de l'herbe et de la terre calculés seulement là où ils se voient ; plus rien de lu au-delà du fondu (80 m).
  - **Web, Casse** — `vNz`, `vLm` : bruits larges et lumière des lampes calculés aux sommets du sol. `RSTG`, `rustM` : même rouille que Godot en 2 lectures. `NSP` : une matière loin des lampes ne les calcule pas. `SHF.ky`, `SHF.kh` : cadre d'ombre réduit à ce que la caméra voit.
  - **Web, City** — Ni herbe ni terre, reflets au sol calculés aux sommets, phares sans lumière au sol.
  - **Web, City et Casse** — Le sol est dessiné après les bâtiments et les voitures (`renderOrder`) : ce qu'ils cachent n'est plus calculé, même image.
  - **Web, sol détaillé** (`PS`, High et xHigh, toutes arènes) — Des deux lectures décalées qui cachent la répétition de la matière, celle dont le poids est nul n'est plus faite : même image à 0,4 % près du mélange. Les reflets de City ne dessinent plus les pixels invisibles (`discard`).
  - **City et Casse, plancher d'ombre** (`FLOOR`, `floorUpd` ; `Car._shadow_floor`, `Weather.low_sun`) — Seules la caisse et les roues projettent une ombre. Le soleil bas entrait par la calandre et ressortait en tache blanche derrière les voitures. Une boîte par voiture, mêmes cotes dans les deux versions, ferme maintenant le plancher dans la carte d'ombre seulement. Coût Godot non mesurable (305 ms de calcul avec et sans).
- **Mesures, ancien jour → nouvelle version** (rendu logiciel, 960 px, huit voitures, mêmes adversaires, même scène, minimum du temps d'image ; bruit de ±3 à 10 %).
  - Web, images alternées, après la fusion de `main` (`46d5f01`), donc PR 212 des deux côtés : City Low −3, −12 et −6 % ; Casse Low −2, −11 et −7 % ; City High −7 et −9 % ; Casse High −17 %.
  - Godot, les deux versions chargées ensemble et alternées (High à 640 px).

    | Vue | Low | High |
    |---|---|---|
    | City, couchant | 179 → 149 ms (−17 %) | 1 075 → 1 071 ms (0 %) |
    | City, place | 215 → 199 ms (−7 %) | 1 450 → 1 087 ms (−25 %) |
    | Casse, est | 197 → 197 ms (0 %) | 831 → 795 ms (−4 %) |
    | Casse, ouest | 203 → 211 ms (+4 %, médiane −2 %) | 953 → 828 ms (−13 %) |
    | Casse, nord | 220 → 198 ms (−10 %) | non mesuré |

    City : face à `4f68ffc`. Casse : refaite face à `46d5f01`, faisceaux des phares compris ; calcul total des processeurs −2, −6 et −9 % en Low (est, ouest, nord), −11 et −16 % en High.

    Mémoire vidéo : City 271 → 273 Mo en Low, 370 → 358 Mo en High ; Casse 228 → 230 et 343 → 330 Mo. Les +2 Mo du Low : les nouveaux ciels n'ont pas de réglage d'import (`*.import` non commités) et restent non compressés.
  - Écarté : comparer les deux versions l'une après l'autre. En High, le bruit dépassait 15 % et donnait des conclusions fausses (City −20 %, en fait +9 % avant l'allègement des reflets).
- **Contrôles faits.**
  - Matrice de 32 cas (8 arènes, Low et High, deux versions, préférences « Nuit » et « Orage » enregistrées) : heure et temps attendus partout. Réglages d'un hôte ignorés en City, suivis au Stade. Menus regardés dans les deux versions. Fait avant la fusion de `main`.
  - Après la fusion, captures regardées : City et Casse en Low et High, dans les deux versions et en rendu Compatibilité.
  - Avant/après, même ciel et même lumière : Skatepark (Low, High), Champ de maïs et Dôme (Low), Stade, Clairière et Parking de nuit (Low), dans les deux versions.
  - Web : éclair du mode Nawak à la Casse, la lumière revient à sa valeur exacte ; boule miroir en City et à la Casse, le couchant se reflète à l'ouest. Aucune erreur de page ni de script.
- **Limites.** Ni carte graphique réelle, ni iPhone, ni téléphone : les pourcentages viennent d'un rendu logiciel. La place des flaques de la Casse n'est pas la même dans Godot et sur le web. En rendu Compatibilité, le toit de la tribune ouest de la Casse ne projette pas son ombre sur la piste (il le fait en rendu Mobile).
- **Fusion de `main`** (`46d5f01`, PR 208 à 213). Conflits dans `docs/index.html` (lampes, cadre d'ombre, shader du sol, atelier de la Casse) : les deux côtés sont gardés, sauf l'ombre de la lampe de l'atelier, qui n'existe plus. Chaque remplacement de texte du sol (`vNz`) retrouve sa cible. Puis `667b381` (PR 215, conduite) : seul ce journal se heurtait, les deux entrées sont gardées.
- **Reprise.** Mission terminée sur `claude/laughing-bardeen-0cl6ry` (départ `4f68ffc`, `main` fusionné à `667b381`), [PR 216](https://github.com/aqmtsoudage/Destruction-Fury/pull/216), fusion demandée par le propriétaire. À prévoir : [PR 214](https://github.com/aqmtsoudage/Destruction-Fury/pull/214) ne se heurte qu'à ce journal (essai de fusion à blanc) ; [PR 144](https://github.com/aqmtsoudage/Destruction-Fury/pull/144) (Stade) touche aussi `weather.gd`, `backdrop.gd`, `gen_sky.py` et `index.html`. Prochaine action : relever le compteur sur iPhone en City et à la Casse.

## 23 décembre 2026 — La Frondeuse (s5) · Moteur à sa vraie place, derrière les sièges

Claude Code · `claude/gracious-noether-yn8bnu` · base `667b381` · Web et Godot · suite de l'entrée « Conduite » (point « Vu en passant ») et de la PR #120

- **Demande du propriétaire.** « Reprend juste la renault 5 pour y placer le moteur à l'arrière comme une vraie. » Seule la `s5` change ; `rc` et `sp` gardent leur moteur sous le capot avant.
- **Avant.** Capot ouvert ou arraché, les deux jeux montraient un moteur à l'avant. Derrière les sièges, une plage plate. Fumée, feu et suie partaient de l'avant, vitres arrière à habitacle calculé en Standard et High.
- **[blend_cars.py](tools/blender/blend_cars.py)** : `t2_moteur`, appelée par `t2_x` à la place de la plage : bloc en long devant l'axe arrière, boîte derrière, admission et échangeur à gauche, collecteur et turbo à droite, sorties d'arbre, tours d'amortisseur, tablettes, cloison et plages de feutre. Fiche `SPEC0['s5']` : `engar` (place du moteur donnée au jeu, lue à l'export), `intv` et `clair` (moteur visible par la lunette dès Standard).
- **[engine_bay.gd](scripts/vehicle/engine_bay.gd)** (`_spare`, `_tb`, `build`) et **[docs/index.html](docs/index.html)** (`engBayGeo`) : capot avant et moteur en arrière (`eng` en z négatif) = roue de secours sur son support à la place du moteur, durites sous la roue ; radiateur, batterie et servofrein restent.
- **Régénérés** : `docs/veh/{std,xq}/s5.dfv.gz`, `assets/vehicles/s5.glb`, `assets/vehicles/xq/s5.glb`, bloc `s5` de `vehicles_meta.gd` (`eng`, `intv`). Mesures et sources : [guides/s5.md](guides/s5.md). Fiche du menu non refaite : ses vitres sont opaques.
- **Effet en jeu à connaître.** Le feu moteur après un gros choc se déclenche maintenant par l'arrière sur la `s5`, plus par l'avant : c'est la règle existante, appliquée à la vraie place du moteur. Points de vie, seuils et usure du moteur par la zone avant non touchés.
- **Tests.**
  - Export : `WHEELCLASH` 0 en Standard et xHigh, 28 816 et 115 060 triangles. Silhouette comparée à `main` : face et dessus identiques au pixel, profil + 0,1 % sous la caisse (descente d'échappement).
  - Web, Chromium en rendu logiciel, banc dérivé de `web_test.js` (hors dépôt), images regardées : Low, Standard et xHigh, vues par la lunette et la custode, lunette brisée, capot retiré, chocs avant et arrière. Feu moteur déclenché par l'arrière, à la place du moteur. Partie Classique en Standard : 0 erreur.
  - Godot 4.7.2, `gl_compatibility`, rendu logiciel, banc dérivé de `damage_test.gd` (hors dépôt) : mêmes vues en Low, Standard et xHigh, feu moteur à l'arrière, `VIDE` 0 morceau en Low et xHigh. Partie Classique en Standard sans `SCRIPT ERROR`.
  - Autres véhicules : seule la `s5` a un capot avant et `eng` en arrière. `engBayGeo` avant et après, 36 combinaisons (cylindres, diesel, transversal, transmission) : géométries identiques. `g1` regardée capot retiré sur le Web.
  - `test_dfv_packages.py` 47 + 47, `test_web_vehicle_packages.js`, `drive_web.js`, `cockpit_fit.gd` (`s5`, `g1`, `p9`), `fury_kits.gd` High et xHigh (`s5`), second import Godot : OK.
  - Après fusion de `main` (`12f1755`) : vues Standard Web et Godot, partie Classique Godot en Standard, import et paquets rejoués, 0 erreur.
- **Limites.** En Low, verre opaque : moteur visible seulement lunette cassée ou caisse ouverte. Le hayon ne s'ouvre pas. Place de la roue de secours estimée. Recouvrement du plan non remesuré. Non essayés : iPhone, Mac, rendu Mobile de Godot, fluidité, multijoueur, partie complète en Low et xHigh.
- **Vu en passant, non touché.** Reflet haché sur le radiateur commun vu du dessus, en xHigh sur le Web (`g1` aussi). Dans Godot xHigh, pneus avant visibles depuis la baie, déjà le cas sur `main`.
- **Passation.** Travail terminé sur la branche, sans PR ni fusion.

## 23 décembre 2026 — Comète (sp) · Moteur à l'arrière, malle à l'avant

Claude Code · `claude/bold-maxwell-7af4yn` · base `12f1755`, puis fusion de `ed80518` (PR 218, La Frondeuse) · Web et Godot · suite de « Conduite · Transmissions, puissance et couple réels », qui signalait le défaut

- **Demande du propriétaire.** « Reprend juste l'alpine pour y placer le moteur à l'arrière comme une vrai ». Seule la Comète est concernée.
- **Avant.** Les données de conduite étaient déjà celles d'un moteur central, mais le capot avant cachait le compartiment moteur commun, la fumée et le feu sortaient de l'avant, et le couvercle arrière n'était pas un ouvrant.
- **[blend_cars.py](tools/blender/blend_cars.py)**
  - `sp_moteur` (nouveau, `hidfix` de `sp`) : groupe caché `trunkin`, quatre cylindres turbo transversal derrière les sièges, boîte à gauche, turbo, catalyseur, silencieux transversal, bac et cloison fermée des deux côtés ; groupe caché `malle`, habillage, bac vide, joint, trousse de gonflage. En xHigh, sous la lunette : cache moteur noir, deux prises d'air, deux ventilateurs.
  - Fiche `sp` : `moteur`, `lid`, `capot`, `fusmat` (matières ramenées à 25).
  - `export` : clés `lid` et `hc` ; `moteur` avec `lid` garde le capot avant ; `malle` reconnue comme groupe caché ; occlusion calculée sur leurs propres parois pour `trunkin` et `malle` des modèles à `lid`, comme `bay`.
- **[docs/index.html](docs/index.html)** : `panDefs` (couvercle `lid`, capot `hc` sur leur vrai joint), `cutPan` (contour vu de dessus), mise à l'échelle de `lid` et `hc`, `hidAttach` et ouverture du capot (`malle`), pas de compartiment moteur commun quand le capot couvre une malle.
- **Godot** : [car_damage.gd](scripts/vehicle/car_damage.gd) (`_pan_defs`, `_top_contour` nouveau, `_setup_engine`, `_setup_hid`, `_reveal_engine`), [panel_cut.gd](scripts/vehicle/panel_cut.gd) (`_one`), [dfv_to_glb.py](tools/dfv_to_glb.py) (`METRIC`). Modèles et `vehicles_meta.gd` : entrée `sp` seule.
- **Règle durable** : clés `lid`, `capot` et groupe `malle` dans [degats.md](guides/agents/degats.md).
- **Effet en match.** Fumée, feu et traces partent de l'arrière ; « Moteur en feu » se déclenche sur un gros choc arrière et non plus avant. Points de vie, seuils, masse, moteur et transmission inchangés.
- **Écartés.** `tz` (coffre ordinaire) raccourcissait la zone d'écrasement arrière ; `pan` changeait le regroupement de l'habitacle. Le petit bac de coffre du vrai modèle est omis : il cacherait le moteur.
- **Poids.** Standard 44 603 → 48 981 triangles, 46 → 50 objets ; xHigh 86 990 → 98 336, 46 → 51 ; 25 matières avant et après.
- **Sources.** Manuel d'utilisation Alpine A110, « compartiment moteur arrière » (user-manual.alpinecars.com, page 787) ; Ultimate Specs (moteur transversal central) ; notice de montage d'admission LIFE110 (barre d'aluminium, conduits). Sans cotes publiées : dimensions des organes estimées d'après la place mesurée dans la caisse.
- **Tests.**
  - Export Standard et xHigh : code 0, `WHEELCLASH` 0, aucun sommet du moteur ni de la malle hors de la caisse. `test_dfv_packages.py` : 47 + 47 ; `test_web_vehicle_packages.js` : OK.
  - Web, Chromium en rendu logiciel : géométrie construite des 47 véhicules comparée avant et après en Standard, seul `sp` change ; `lots_web` Standard et xHigh, 0 écart ; captures Low et xHigh (neuve, couvercles ôtés), chocs avant et arrière en Standard, 0 erreur de page.
  - Godot 4.7, rendu Compatibility : captures Low et xHigh, chocs avant et arrière en Low, témoins `u8` et `rc` ; `crush_box` Low et xHigh, `fury_kits` High et xHigh, `lots` Low, `fury_match` xHigh Fury : OK, aucun `SCRIPT ERROR`.
- **Limites.** Images par seconde non mesurées ; ni iPhone, ni Mac, ni rendu Mobile de Godot, ni multijoueur. Mode Fury : le compresseur chromé commun reste sur le capot avant. `rc` montre toujours son moteur à l'avant.
- **Fusion de `main`.** La PR 218 pose le moteur de `s5` par `engar`, avec la roue de secours sous le capot. Les deux mécanismes cohabitent : `sp` a sa propre `malle` et n'appelle pas `EngineBay`. Rejoué après fusion : géométrie web des 47 véhicules (seul `sp` diffère de `main`), paquets 47 + 47, `lots_web` Low sur `sp` et `s5`, captures web xHigh de `sp` et Godot Low de `sp` et `s5`, sans erreur.
- **Passation.** PR 219, fusion demandée par le propriétaire. Prochaine action : aucune.

## 23 décembre 2026 — Fusée (rc) · Moteur à l'arrière, coffre sous le capot avant

Claude Code · `claude/zealous-johnson-8xwgvh` · départ `667b381`, `main` repris à `ed80518` (PR 216 et 218) puis `80a152e` (PR 219) · Web et Godot · suite de la PR #157 et de l'entrée « La Frondeuse (s5) »

- **Demande du propriétaire.** « Reprend juste la 911 pour y placer le moteur à l'arrière comme une vraie. » Seule la `rc` change.
- **Avant.** Moteur en ligne commun sous le capot avant, bac de coffre vide à l'arrière qui dépassait de l'ouverture, carter et arbre de transmission à l'avant du dessous de caisse, fumée et feu à l'avant.
- **[blend_cars.py](tools/blender/blend_cars.py)** : `rc_coffres` (appelée par `hidfix`). Groupe `trunkin` : six cylindres à plat derrière l'essieu arrière, boîte de vitesses devant, deux collecteurs d'admission, deux échangeurs au-dessus du moteur, un turbo et une boîte à air par côté, silencieux en travers, parois. Groupe `malle` : coffre avant en moquette, habillage, joint, bouchons, gâche. `hid_parts` ne fait plus le bac commun pour `rc`. Fiche : `engar` (clé créée pour la `s5`), `capm`, `hidfix`, `hidao` (occlusion propre à une pièce creuse), `hidmat`. `export` écrit `capm` dans l'en-tête.
- **[add_hid.py](tools/blender/add_hid.py)** : reprend aussi `eng`, `capm` et une matière absente du paquet, pour changer le compartiment sans réexporter la caisse. **[dfv_to_glb.py](tools/dfv_to_glb.py)** (`METRIC`) : `capm` mis à l'échelle.
- **[docs/index.html](docs/index.html)** : `dropPanel` perce la tôle avant de l'abaisser quand le capot couvre une malle, comme pour le moteur commun ; `UBR` place moteur et boîte à l'arrière du dessous de caisse, réservoir devant, sans arbre ; compresseur Fury posé sur le capot arrière (`capm`).
- **Godot, mêmes changements** : [car_extras.gd](scripts/vehicle/car_extras.gd) (`UB_REAR`, `_build_underbody`), [mode_kit.gd](scripts/vehicle/mode_kit.gd) (`blower_pos`, zone 1), [damage_test.gd](tools/damage_test/damage_test.gd) (`malle` comptée comme fixe).
- **Régénérés** : `docs/veh/{std,xq}/rc.dfv.gz`, `assets/vehicles/rc.glb`, `assets/vehicles/xq/rc.glb`, bloc `rc` de `vehicles_meta.gd` (`eng`, `capm`). Règles ajoutées au [guide Dégâts](guides/agents/degats.md).
- **Effet en jeu à connaître.** Le feu moteur se déclenche maintenant sur un gros choc arrière, plus sur un choc avant : règle existante, appliquée à la vraie place du moteur. Points de vie, seuils et usure du moteur par la zone avant non touchés.
- **Essai écarté.** Cloison juste devant le moteur : au gros choc arrière, il passait au travers et on ne voyait plus qu'une paroi. Elle est reculée derrière la boîte, sous une tablette.
- **Source.** [Porsche Newsroom, moteur de la 992](https://newsroom.porsche.com/en/2019/technology/porsche-911-carrera-type-992-powertrain-boxer-engine-16978.html) : échangeurs au-dessus du moteur, au centre sous le capot. Place des boîtes à air, du vase d'expansion et des bouchons, formes et cotes des organes : estimées.
- **Fusion de `main`.** La PR 219 a créé le même coffre avant pour la Comète, sous le nom `malle` : la `rc` reprend ce nom et ce code (`hidAttach`, `reveal`, `_setup_engine`, `_setup_hid`, `_reveal_engine`), son propre groupe `frunk` est retiré.
- **Tests.**
  - Export : `WHEELCLASH` 0 en Standard et xHigh ; 46 753 et 105 262 triangles, 55 objets, aucune matière nouvelle (29, comme avant, au-dessus de la limite de 25). Les 41 groupes visibles sont identiques au bit près à `main` dans les deux qualités ; aucun autre véhicule régénéré. Rayons tirés vers le haut depuis environ 4 000 points par matière du compartiment et du coffre : tous trouvent la tôle, sauf 10 au plus qui passent par un joint au milieu d'un capot ; rien ne dépasse à l'image.
  - Web, Chromium en rendu logiciel, images regardées : capots retirés en Low, Standard, High et xHigh ; capots fermés, dessous de caisse en Standard et xHigh ; kit Fury et feu moteur en Standard ; chocs avant, arrière, coin, gros en Standard et xHigh, côté et pare-chocs en Standard, tonneau et arrachement en xHigh. `s5`, chocs avant et arrière. 0 erreur de page.
  - `test_dfv_packages.py` 47 + 47, `test_web_vehicle_packages.js`, `drive_web.js` : OK. `gdparse` sur les scripts Godot modifiés : OK.
  - Après la fusion de `80a152e`, `rc` réexportée : mêmes triangles, groupes visibles toujours identiques à `main`, seule la fiche `rc` diffère. Rejoués sur le web : chocs avant et arrière de `rc` et `sp` en Standard et xHigh, avant, arrière et arrachement de `rc`, `sp` et `s5` en Standard, capots retirés et kit Fury de `rc` en Standard ; paquets, `drive_web.js` et `gdparse` : OK.
- **Non vérifié.** Godot n'a pas été lancé (absent de la machine) : seule la syntaxe est contrôlée. iPhone, Mac, multijoueur, partie complète et fluidité non essayés.
- **Passation.** PR et fusion demandées par le propriétaire. Prochaine action : lancer `damage_test.tscn` avec `ids=rc` en Low et xHigh dans Godot.

## 23 décembre 2026 — Pacific Fury « La côte sauvage » · Nouvelle arène tout-terrain réservée aux 4x4 et aux buggys (web et Godot)

Claude Code · `claude/kind-bell-jmdyqs` · base `5f80591` · web et Godot

- **Avant (`5f80591`).** Huit arènes (numéros 0 à 8, le 4 restant réservé à l'ancien Stade XL). Aucune arène n'était réservée à une catégorie : tout véhicule partait partout, les adversaires et la démonstration du menu étaient tirés dans tout le catalogue. Pas de catégorie Buggy.
- **Arène 9, fichier `cote`, titre « Pacific Fury ».** Numéro libre, aucun emplacement réutilisé. Aire de 220 × 144 m sans enceinte : une baie au soleil du soir, l'océan au sud, les dunes au nord, la falaise à l'est, le cap à 900 m à l'ouest-sud-ouest dans l'axe du saut.
- **Plan unique**, [tools/cote_plan.py](tools/cote_plan.py) (nouveau) : écrit [scripts/arena/cote_data.gd](scripts/arena/cote_data.gd) et le bloc `/*COTE<*/…/*>COTE*/` de [docs/index.html](docs/index.html) (`CT`) ; importé par `gen_arenas.py`, `gen_ground.py`, `gen_cote_decor.py` et `gen_coast_sky.py`. Tracé : rivage de sable mouillé compact (la ligne rapide, on roule dans 0 à 55 cm d'eau jusqu'à la ligne de bouées), grande plage centrale ouverte, champ de six dunes à 14 % au plus avec des cols, Saignée de sable très mou entre deux dunes, Grande Dune (crête de 5 m, 10 % de chaque versant, piste damée, saut plein ouest, contournement par le rivage ou par le col du nord), plateau rocheux en gradins, Goulet de 3,6 m entre deux affleurements. Rochers pleins et piles de l'arche : cylindres de collision listés dans le plan (`ROCKS`, `PIERS`, `OBST` pour l'IA).
- **Sable sec et sable compact** : uniquement par les cartes de l'arène que la physique commune lit déjà (`mud` : sable meuble, `tar` : roche adhérente), mêmes formules dans les deux clients. Aucun coefficient de véhicule, aucun dégât, aucune autre arène modifiés.
- **Terrain et sol.** [tools/gen_arenas.py](tools/gen_arenas.py) (`ArenaDef` : cas `A9`, relief, `mud` et `tar` pris au plan) → `assets/arenas/cote.tres`. [tools/gen_ground.py](tools/gen_ground.py), `paint_cote()` (nouvelle) : sable sec, mi-ferme et mouillé, rides du vent, traces de pneus, dalle rocheuse à fissures et algues → `assets/arenas/ground/cote_{c,b,rt}.webp` et `docs/maps/cote_sol_{c,b,r}.webp` ; l'argument `essai` compresse vite (même image). Godot : [shaders/ground_cote.gdshader](shaders/ground_cote.gdshader) (nouveau), branché dans `Arena._build_ground` ; web : `coteGround`.
- **Décor**, [tools/gen_cote_decor.py](tools/gen_cote_decor.py) (nouveau, tout procédural, aucun paquet extérieur) : relief jusqu'à 2 km (anneau, dunes du nord, falaise, promontoire, cap), rochers et éboulis, arche « Pacific Fury », barrières, ganivelles, oriflammes, bouées, mâts, camp de course (tentes, remorques, véhicules d'assistance), postes de secours, de police et de sécurité, mirador, cabanes de sauveteurs, équipiers, oyats, buissons, arbres couchés par le vent ; banderoles de commanditaires fictifs (`cote_pub.webp`). Un seul fichier au format CTD1, décrit en tête du script : `docs/maps/cote_decor.bin` (2,1 Mo) et le même contenu dans `assets/arenas/cote_decor_data.gd`. Niveaux de détail par bloc et par instance : 82 000 triangles affichés en Low, 131 000 en Standard, 219 000 en High, 266 000 en xHigh ; relief, mer et silhouette du cap présents dès Low. Lecture : [scripts/arena/cote_decor.gd](scripts/arena/cote_decor.gd) (`CoteDecor`, nouveau) et `coteDecor` dans le web.
- **Océan** (visuel seulement, aucune collision) : [shaders/cote_mer.gdshader](shaders/cote_mer.gdshader) et [shaders/inc/cote_mer.gdshaderinc](shaders/inc/cote_mer.gdshaderinc) (nouveaux), même code dans `coteDecor`. Une nappe plane ; la profondeur vient d'une carte du fond de 640 × 128 points (bloc de type 2 du fichier de décor), d'où les teintes (sable vu par transparence au bord, turquoise, bleu profond), les rouleaux qui se suivent, la dentelle d'écume sur le rivage et les reflets du soleil. Le niveau varie de ± 5 cm (`sea_level`). Limite de jeu : ligne de bouées et sable qui redevient mou, sans mur visible.
- **Lumière, ciel, brume.** [tools/gen_coast_sky.py](tools/gen_coast_sky.py) (nouveau) : ciels `coast` et `coast_b` (`assets/textures/sky/coast*`, `docs/tex/sky_coast.jpg`). [scripts/arena/weather.gd](scripts/arena/weather.gd) (`_init`, `_ready`, `_apply_time_of_day`, `_apply_weather`, `_sky_names`) et `setTod` côté web : soleil chaud à 14° au-dessus du cap, brume marine de 150 à 2 100 m qui se referme sous la pluie et dans le brouillard, éclairement de l'océan. [scripts/arena/backdrop.gd](scripts/arena/backdrop.gd) : couleurs d'horizon des deux ciels.
- **Autres fichiers partagés, cas `COTE` seulement.**
  - [scripts/arena/arena.gd](scripts/arena/arena.gd) : `FILES`, `TITLES`, `KINDS`, valeur `COTE` ; `_ready` et `_build_rocks` (nouvelle) ; `spawn_at` (départs du plan) ; `show_pos` ; `_build_ground` (shader du sable, ni atlas ni textures de détail) ; `_build_wall` (mur invisible porté à 12 m, mur visible retiré).
  - [scripts/arena/arena_decor.gd](scripts/arena/arena_decor.gd) : `_init`, `_ready`, `set_night`, `sky_materials`. [scripts/arena/arena_props.gd](scripts/arena/arena_props.gd), `_placements` : objets renversables du plan (plots, barrières, pneus du Goulet, fûts, caisses).
  - [scripts/camera/car_camera.gd](scripts/camera/car_camera.gd), `_ready`, et caméra du menu dans [scripts/main.gd](scripts/main.gd) : plan éloigné à 1 600 m (600 m coupait le cap).
  - [scripts/vehicle/car_fx.gd](scripts/vehicle/car_fx.gd), `_init` et `_physics_process` : le voile de sable ne se lève que sur le sable sec, gerbes d'embruns dans la nappe d'eau. [scripts/arena/ground_marks.gd](scripts/arena/ground_marks.gd), `_stamp_car` : teinte des traces dans le sable. Mêmes effets dans le web.
  - [docs/index.html](docs/index.html) : `ARN` 9 et drapeau `A9`, `ARD`, `ARNAMES`, `COTED`, `coteGround`, `coteDecor`, `ctSpec`, branche `A9` de `setTod`, effets de roues, objets, départs. Brume de l'arène mélangée avant la conversion des tons (bloc ajouté à `tonemapping_fragment`, `fog_fragment` neutralisé par `DFOG`) : la brume du moteur éclaircissait moins le lointain que celle de Godot.
- **Arène réservée à des catégories du catalogue.**
  - [scripts/data/shop.gd](scripts/data/shop.gd) : `CAT_BUGGY` (identifiant `buggy`, réservé, absent de `CATS` : aucun onglet vide, aucun faux véhicule), `ARENA_CATS` (`{9: ["x4", "buggy"]}`), `CAT_PLURAL`, `cat_of`, `arena_restricted`, `cat_allowed`, `allowed`, `allowed_ids`, `eligible`, `arena_cats_text` (nouvelles). Web : `ARENA_CATS`, `CAT_BUGGY`, `CAT_PL`, `catOf`, `arenaOk`, `arenaCatOk`, `arenaIds`, `arenaCatsTxt`.
  - La catégorie est celle du catalogue : ni la transmission (`drive`), ni le mode de jeu. Un buggy ajouté à `CATS` des deux clients est admis sans autre changement.
  - Joueur, [scripts/ui/main_menu.gd](scripts/ui/main_menu.gd) (`MAP_INFO`, `WARN`, `_veh_ok`, `_try_start`, `go`, `_veh`, `_ready_scr`, `_mp`, carte et fiche de l'arène) et web (`renderPlay`, `playSide`, `renderCards`, `goSc`, `startGame`, clic de `#cards`) : la carte de l'arène annonce « 4x4 et buggys seulement » ; à l'étape Véhicule, un véhicule refusé affiche la raison, un bouton « Prendre <premier véhicule admis> » (« Revenir à … » si le joueur en possédait déjà un) et « Changer d'arène » ; « Suivant » est désactivé, les onglets des catégories refusées sont estompés mais restent consultables. Aucun remplacement d'office.
  - Lancement direct refusé : `Main._ready` et le signal `start` ramènent à l'étape Véhicule ([scripts/main.gd](scripts/main.gd)).
  - Adversaires, démonstration du menu et relances : tirés dans `allowed_ids` / `arenaIds`.
  - Multijoueur, [scripts/core/net.gd](scripts/core/net.gd) (`not_allowed`, nouvelle ; `start_game` ; `_make_game`) et web (`mpRender`, `mpPresence`, `pickVeh`, `mpGo`, `netPeers`) : le salon nomme les joueurs dont le véhicule est refusé, propose « Prendre … » au joueur concerné, bloque « Lancer la partie » tant qu'il en reste un ; bots tirés parmi les véhicules admis. Les autres arènes gardent leur tirage dans tout le catalogue.
- **Menus.** `MAP_INFO[9]` et entrée 9 de `ARD` ; aperçu `assets/ui/maps/cote.webp` (480 × 300, rendu Mobile) et sa copie identique `docs/maps/cote.webp` (menu et écran de chargement des deux clients), caméra propre à l'arène dans [tools/gen_map_previews.gd](tools/gen_map_previews.gd).
- **Bancs** (nouveaux) : [tools/regression/cote.gd](tools/regression/cote.gd) et [tools/regression/cote_web.js](tools/regression/cote_web.js) (captures en caméra de jeu et caméras libres, `accrochage`, `parcours`, `saut`, `sable`, `partie`, temps d'image ; `NUIT`, `TEMPS`, `FIGE`, `ARENE`, `BRUME=0`, `MER=0` dans Godot) ; [tools/regression/cote_regles.gd](tools/regression/cote_regles.gd) et [tools/regression/cote_regles_web.js](tools/regression/cote_regles_web.js) (règles de catégorie, par le vrai menu).
- **Documentation.** [AGENTS.md](AGENTS.md), [README.md](README.md), [guides/agents/arenes.md](guides/agents/arenes.md) (plan, ordre de génération, bancs, règle des arènes réservées), [guides/agents/architecture.md](guides/agents/architecture.md), [tools/blender/PROMPTS.md](tools/blender/PROMPTS.md).
- **Tests, tous en rendu logiciel** (Godot `opengl3` sous Xvfb et Mobile par lavapipe, web par Chromium SwiftShader).
  - Tracé avant le décor, Low, dans les deux clients : traction (`sable`, Jimmi `ji`) 30,4 m/s sur le rivage, 29,6 sur la plage, 26,5 dans le sable meuble ; `saut` : réception sur les roues ; `parcours` : 26 points sur 26 avec un petit 4x4 (`ji`, 47,5 s, 99 points de vie) et un grand (`rm`, 95 points de vie) ; `partie` de 40 s à huit 4x4 : aucun véhicule bloqué, sorti de l'aire ou retourné. Web : résultats équivalents.
  - Règles de catégorie : `cote_regles.gd` 24 contrôles sur 24 ; `cote_regles_web.js` 25 sur 25 (catalogue, refus d'une Voiture, proposition, « Suivant » désactivé, lancement direct refusé, retour à un véhicule admis, démonstration, salon, partie en ligne à cinq bots tous 4x4).
  - Rendu : captures regardées en High dans Godot Mobile (6 vues), Godot `opengl3` et web (5 vues, 0 erreur de page). Mêmes caméras, Godot Mobile contre web : pré 140/125/75 contre 140/126/76, sable 173/145/101 contre 171/143/99, mer 27/145/168 contre 28/144/168, collines dans la brume 190/174/142 contre 177/164/134 (165/152/115 avant la correction de la brume).
  - Import Godot : 0 `SCRIPT ERROR`. Syntaxe du script web : `node --check` sans erreur.
- **Non fait à ce commit.** Après le décor : épreuves de conduite et partie d'IA, temps d'image et chargement par qualité, nuit et pluie, Low, Standard et xHigh, autres arènes. `main` a avancé (`7a0da83`, catégorie Utilitaires) : fusion à faire avant ces contrôles.
- **Limites connues.** Ciel du web environ 6 % plus sombre que celui de Godot près de l'horizon. Au coin sud-est (pied de la falaise, hors des trajectoires), deux dalles qui émergent gardent un contour anguleux vues de haut. Aucun essai sur iPhone, Mac ni carte graphique réelle.

## 23 décembre 2026 — Pacific Fury · Fusion de `main` (catégorie Utilitaires, garage en deux pages)

Claude Code · `claude/kind-bell-jmdyqs` · base `856c439` + `origin/main` `7a0da83` · web et Godot

- **Fusion de `main`** (sept utilitaires et leur catégorie, vitres communes, pièces réunies en lots, garage en deux pages, 46 véhicules). Six fichiers en conflit, les deux côtés gardés :
  - [docs/index.html](docs/index.html), six blocs : boutons de l'étape Véhicule (`bNext2` de cette branche, bouton « Personnaliser ▸ » de `main`) ; `CATS` de `main` suivi de `ARENA_CATS` et de ses fonctions ; `playerLiv` de `main` et position du garage dans Pacific Fury (`showGarage`) ; `renderPlay` et `playSide` (mention de réserve de cette branche, `mSh` de `main`) ; `vehInfo` de `main` et `renderCards` fusionnée ; `goSc` de `main` avec le refus de l'étape Départ.
  - [scripts/ui/main_menu.gd](scripts/ui/main_menu.gd), `_veh` : écran « pick » de `main` et réserve de l'arène de cette branche.
  - [AGENTS.md](AGENTS.md), [README.md](README.md), [guides/agents/architecture.md](guides/agents/architecture.md) : 46 véhicules, 6 catégories, 9 arènes. `log.md` : entrées de `main` puis celles de Pacific Fury.
- **Réserve et nouveaux éléments de `main`.**
  - La catégorie Utilitaires est refusée dans Pacific Fury, sans code propre : elle n'est pas dans `ARENA_CATS[9]`. Libellé `util` ajouté à `CAT_PLURAL` ([scripts/data/shop.gd](scripts/data/shop.gd)) et à `CAT_PL` (web).
  - Garage, page 1 (« pick », même liste que l'étape Véhicule) : la réserve ne s'y applique pas, tout le catalogue reste accessible. Godot : `_veh` prend l'arène -1 dans cet écran ; web : `vArn()` (nouvelle), lue par `renderCards` et par le clic des onglets.
- **Bancs.** [tools/regression/cote_regles.gd](tools/regression/cote_regles.gd) et [tools/regression/cote_regles_web.js](tools/regression/cote_regles_web.js) : les onglets fermés sont comparés au catalogue réel (ils citaient quatre catégories) ; contrôles ajoutés : un utilitaire refusé, garage sans onglet fermé ni message de réserve, réserve de nouveau appliquée au retour à l'étape Véhicule.
- **Tests après fusion** (rendu logiciel, Low) : import Godot, 0 `SCRIPT ERROR` ; `node --check` du script web sans erreur ; `cote_regles.gd` 26 contrôles sur 26 ; `cote_regles_web.js` 27 sur 27.
- **Non relancés à ce commit** : épreuves de conduite, partie d'IA, temps d'image, nuit, pluie, autres arènes (commit suivant).

## 23 décembre 2026 — Pacific Fury · Heure et météo fixes, buses de flammes hors de l'eau

Claude Code · `claude/kind-bell-jmdyqs` · base `af2a7e1` · web et Godot

- **Avant (`af2a7e1`).** Pacific Fury suivait les réglages Heure et Météo du joueur et de l'hôte : nuit, couvert, pluie, orage, brouillard, avec deux ciels (`coast`, `coast_b`). La nuit, toute la baie restait éclairée comme en plein jour sous un ciel étoilé (constat sur captures des deux clients). Les buses de flammes communes à toutes les arènes (`Pyro`, `JETS`) étaient posées à 1,1 m du sol tout autour de l'aire : six sur dix-huit flottaient sur l'eau le long de la ligne de bouées, trois autres en l'air au pied de la falaise.
- **Demande du propriétaire :** « Pas de mode nuit sur cette map un seul et unique météo, choisis la plus adaptée ». Temps retenu : fin d'après-midi, grand soleil (ciel `coast`), celui pour lequel l'arène est composée (soleil bas au-dessus du cap, dans l'axe du saut de la Grande Dune).
- **Heure et météo fixes, Godot.**
  - [scripts/arena/weather.gd](scripts/arena/weather.gd) : `fixed_sky(arène)` (nouvelle, statique : vrai pour `Arena.COTE`). `_init` : `night` reste faux dans une arène à ciel fixe, `_co` ne dépend plus de la nuit. `start` : sortie avant le choix du temps (`clear`, sans nuage, pluie ni brouillard), que le réglage vienne du joueur ou de l'hôte (`force`). `_apply_time_of_day` : la lumière de fin d'après-midi n'est plus conditionnelle. `_apply_weather` : éclairement de l'océan constant, plus de brume qui se referme sous la pluie. `_sky_names` : un seul ciel.
  - [scripts/arena/backdrop.gd](scripts/arena/backdrop.gd), `SKIES` : entrée `coast_b` retirée. Fichiers supprimés : `assets/textures/sky/coast_b_{2k,4k,env}.jpg` (309 Ko). [tools/gen_coast_sky.py](tools/gen_coast_sky.py) : ne compose plus que `coast` ; relancé, il redonne les mêmes fichiers `coast_*` et `docs/tex/sky_coast.jpg` (aucun diff).
  - [scripts/arena/cote_decor.gd](scripts/arena/cote_decor.gd) : `_night` et `set_night` retirés ; [scripts/arena/arena_decor.gd](scripts/arena/arena_decor.gd), `set_night` : sans effet dans Pacific Fury ; [shaders/inc/cote_decor.gdshaderinc](shaders/inc/cote_decor.gdshaderinc) : uniform `night` et émission des lampes retirés (matière 6 : verre éteint).
  - [scripts/ui/main_menu.gd](scripts/ui/main_menu.gd) : constante `FIXED_SKY` ; `_ready_scr` (étape Départ) et `_s_game` (paramètres, onglet Jeu) remplacent les réglages Heure et Météo par la ligne « Heure et météo : Fin d'après-midi, grand soleil » quand l'arène choisie est à ciel fixe. Les préférences `night` et `weather` ne sont ni lues ni réécrites : elles restent valables dans les autres arènes.
- **Heure et météo fixes, web** ([docs/index.html](docs/index.html)).
  - `setTod` : `NIGHT` reste faux dans `A9` et la préférence `night` n'y est pas réécrite ; branche `A9` sans cas de nuit. `wxStart` : `clear` d'office dans `A9`. `wxUpd` : plus de brume ni d'éclairement de l'océan liés au temps. `COTED.light` : ne suit plus que l'exposition. `coteDecor` : uniforms `uN`, `uNt` et émission `cEm` retirés des deux shaders. Chargement des ciels : `sky_night.jpg` (55 Ko) n'est plus demandé dans `A9`.
  - `renderOpts` et les lignes `data-todr`, `data-wxr`, `data-wxn`, `data-fxs` (nouvelle) de l'étape Départ et des paramètres : même mention que Godot. `__derby.NIGHT` exposé aux bancs.
- **Buses de flammes** (cas Pacific Fury seulement, les autres arènes inchangées) : [scripts/fx/pyro.gd](scripts/fx/pyro.gd), `_build_jets`, et `JETS` côté web. Pas de buse au large du rivage (`shore_z` / `ctSh`) : il en reste douze, sur les barrières et les ganivelles ; les trois du pied de la falaise (x > 100, z < 64, pas de barrière) sont posées au sol. La vague de flammes d'une élimination parcourt donc le côté terre.
- **Essai non retenu, jamais versionné.** Une nuit « sous la lune » (mâts de l'épreuve affaiblis, lointain assombri dans `cote_decor.gdshaderinc`, `weather.gd` et `coteDecor`) avait été écrite et regardée sur les deux clients avant la demande ci-dessus ; elle est retirée.
- **Bancs.**
  - [tools/regression/cote.gd](tools/regression/cote.gd) : `MELEE=1` avec `partie` (captures en caméra de poursuite aux quatre premiers chocs reçus par le joueur) ; en-tête : `NUIT` et `TEMPS` ne servent plus qu'avec `ARENE=<n>`. Même note dans [tools/regression/cote_web.js](tools/regression/cote_web.js).
  - [tools/regression/cote_regles.gd](tools/regression/cote_regles.gd) et [tools/regression/cote_regles_web.js](tools/regression/cote_regles_web.js) : le pilote d'essai a désormais réglé « Nuit » et « Pluie » ; quatre contrôles ajoutés (ni nuit ni pluie dans l'arène, étape Départ sans choix d'heure ni de météo, même mention dans les paramètres, préférences du joueur intactes).
- **Documentation.** [guides/agents/arenes.md](guides/agents/arenes.md) : paragraphe « Arène à heure et météo fixes », lignes du plan et des bancs. [tools/gen_cote_decor.py](tools/gen_cote_decor.py) : en-tête (matière 6).
- **Tests, tous en rendu logiciel** (Godot `opengl3` sous Xvfb = llvmpipe, Godot Mobile par lavapipe, web par Chromium SwiftShader) : aucun ne vaut pour un iPhone, un Mac ni une carte graphique réelle.
  - Après la fusion, avant ce changement (jour, temps clair, Low, mêmes bancs dans les deux clients).
    - Godot : `partie` de 40 s à huit 4x4, 4 vivants, aucune sortie de l'aire, aucun véhicule retourné, un seul arrêt de plus de 4 s (véhicule mourant) ; `parcours` 26 points sur 26 avec `ji` (47,4 s, 99 points de vie) et `rm` (47,2 s, 97) ; `sable` : 30,4 m/s sur le rivage, 29,6 sur la plage, 26,5 dans le sable sec ; `saut` : dix réceptions sur les roues.
    - Web : `partie` de 40 s (`rm`), 5 vivants, aucun arrêt, aucune sortie, aucun véhicule retourné, 0 erreur de page ; `parcours` 26 sur 26 avec `ji` (46,5 s, 99) et `rm` (47,4 s, 87, deux chocs dans le Goulet) ; `sable` : 30,4 / 29,6 / 27,0 m/s ; `saut` : réceptions sur les roues ; `accrochage` : 93 → 30 points de vie, reprise à 11,2 m/s.
    - Autres arènes (0, 1, 2, 3, 5, 6, 7, 8), `partie` en Low avec tout le catalogue : aucun `SCRIPT ERROR` dans Godot, 0 erreur de page dans le web, aucune sortie de l'aire.
  - Après le passage à l'heure et à la météo fixes, avant le retrait des buses.
    - Import Godot : 0 `SCRIPT ERROR`. `cote_regles.gd` : 29 contrôles sur 29 ; `cote_regles_web.js` : 30 sur 30 (réglages « Nuit » et « Pluie » posés : ni nuit ni pluie dans l'arène, mention à l'étape Départ, préférences intactes).
    - Banc Godot en Low avec `NUIT=1 TEMPS=rain` : captures de jour par temps clair (regardées) ; `accrochage` seul : 100 → 89 points de vie, reprise à 16,3 m/s.
    - `gen_coast_sky.py` relancé : fichiers `coast_*` et `sky_coast.jpg` identiques.
    - Temps d'image Godot (`opengl3`, llvmpipe, 1280 × 720, véhicules figés, 60 images) : Low, chargement 20,5 s, médiane 216 ms au rivage et 240 ms sur la crête ; Standard, chargement 19,1 s, 832 ms et 757 ms.
  - Syntaxe du script web après toutes les retouches : `node --check` sans erreur.
- **Non testé à ce commit** (commit suivant) : retrait des buses en mer dans les deux clients ; contrôle de l'onglet Jeu des paramètres ajouté aux deux tests de règles ; web en High avec les réglages « Nuit » et « Pluie » ; temps d'image et chargement en xHigh dans Godot et aux trois qualités dans le web ; arène témoin ; captures finales.
- **Limites connues.** Ciel du web environ 6 % plus sombre que celui de Godot près de l'horizon. Au coin sud-est, deux dalles qui émergent gardent un contour anguleux vues de haut. À 26 m/s et plus, le saut de la Grande Dune est plus haut et plus long dans Godot que dans le web. Dans Godot, le dixième saut de l'épreuve `saut` (30 m/s d'ouest en est, vitesse forcée par le banc) finit en accident après la réception. Temps d'image mesurés en rendu logiciel seulement, valables en relatif.

**Note de reprise**

- **Mission, agent, date.** Arène Pacific Fury « La côte sauvage », réservée aux 4x4 et aux buggys, web et Godot · Claude Code · 23 décembre 2026.
- **État Git.** Branche `claude/kind-bell-jmdyqs`, à jour de `main` (`7a0da83`), poussée ; pull request pas encore ouverte.
- **Travail accompli.** Arène 9 jouable dans les deux clients (relief, sables, océan, décor, camp, arche, cap), réserve de catégorie (joueur, IA, démonstration, salon), heure et météo fixes, aperçu et écran de chargement, bancs et tests de règles, guides et journal.
- **Validation.** Voir « Tests » et « Non testé à ce commit » ci-dessus ; tout est en rendu logiciel.
- **Points ouverts.** Essai sur iPhone, Mac et carte graphique réelle ; buggys (la catégorie `buggy` est réservée, aucun véhicule) ; limites ci-dessus.
- **Prochaine action.** Rejouer les contrôles listés « Non testé à ce commit », mesurer xHigh et le web, livrer la planche, ouvrir la pull request (sans fusion).

## 23 décembre 2026 — Pacific Fury · Correction : océan du jeu web après le retrait de la nuit

Claude Code · `claude/kind-bell-jmdyqs` · base `84b1abd` · web (shader) et bancs

- **Avant (`84b1abd`, entrée précédente).** Dans le jeu web, le shader de l'océan ne compilait plus : les déclarations `uN` et `tSN` avaient été retirées de `coteDecor`, mais le reflet du ciel les lisait encore. L'océan n'était pas dessiné et la console signalait l'erreur. Le défaut n'avait pas été vu : `cote_regles_web.js` ne relevait que les exceptions de page, pas les erreurs de console.
- **Correction.** [docs/index.html](docs/index.html), `coteDecor`, shader de l'océan : le reflet ne lit plus que le ciel de jour (`tSD`). Godot n'était pas touché (`cote_mer.gdshader` passe par le ciel commun).
- **Banc.** [tools/regression/cote_regles_web.js](tools/regression/cote_regles_web.js) : les erreurs de console font désormais échouer le contrôle « aucune erreur de page ni de console » (comme `cote_web.js`).
- **Tests après correction** (rendu logiciel, Low, réglages « Nuit » et « Pluie » posés).
  - Import Godot : 0 `SCRIPT ERROR`. `cote_regles.gd` : 30 contrôles sur 30 (onglet Jeu des paramètres compris). `cote_regles_web.js` : 31 sur 31.
  - Godot, `partie` de 40 s à huit 4x4 : 6 vivants, deux éliminations (vagues de flammes sur les douze buses restantes), aucune sortie, aucun véhicule retourné, aucun `SCRIPT ERROR` ; captures `rivage` et `ecume` regardées : jour, temps clair, plus de buse sur la ligne de bouées.
  - Web, `partie` (`rm`, arrêtée à 8 s par l'élimination du joueur) puis captures `ecume` et `rivage` : 0 erreur de page ou de console, océan affiché, jour, temps clair, plus de buse en mer.
- **Mesures écartées.** Les temps d'image du web relevés à `84b1abd` l'ont été sans océan : ils ne valent rien et sont à refaire. Ceux de Godot restent valables (Low et Standard dans l'entrée précédente ; xHigh : chargement 35,2 s, médiane 1 622 ms au rivage et 1 137 ms sur la crête, 1280 × 720, llvmpipe, véhicules figés).
- **Passation.** Branche poussée, pull request pas encore ouverte. Prochaine action : temps d'image et chargement du web aux trois qualités, arène témoin, captures finales et planche, puis pull request sans fusion.

## 23 décembre 2026 — Pacific Fury · Deuxième fusion de `main` (Le Colosse `u5`, modèles allégés)

Claude Code · `claude/kind-bell-jmdyqs` · base `81e5a2f` + `origin/main` `9e13bf5` · web et Godot

- **Fusion de `main`** (PR 204 et 205 et ce qui les précède : huitième utilitaire `u5`, modèles allégés de `d1` et de `ji`, portes arrachables, 47 véhicules). Quatre fichiers en conflit, les deux côtés gardés :
  - [docs/index.html](docs/index.html) : `CATS` de `main` (avec `u5`), suivi de `CAT_BUGGY`, `ARENA_CATS`, `CAT_PL`, `catOf`, `arenaOk`, `arenaCatOk`, `arenaIds`, `arenaCatsTxt` et `vArn` de cette branche.
  - [AGENTS.md](AGENTS.md) et [README.md](README.md) : 47 véhicules (`main`), 9 arènes avec Pacific Fury (cette branche).
  - `log.md` : entrées de `main` puis celles de Pacific Fury.
- **Aucun code propre à Pacific Fury à retoucher** : `u5` est refusé dans l'arène parce que sa catégorie (Utilitaires) n'est pas dans `ARENA_CATS[9]` ; les tests de règles comparent les onglets fermés au catalogue réel.
- **Tests après fusion** (rendu logiciel, Low, réglages « Nuit » et « Pluie » posés) : import Godot, 0 `SCRIPT ERROR` ; `node --check` du script web sans erreur ; `cote_regles.gd` 30 contrôles sur 30 ; `cote_regles_web.js` 31 sur 31 ; Godot, `partie` de 40 s à huit 4x4 : 5 vivants, aucune sortie de l'aire, aucun véhicule retourné, aucun `SCRIPT ERROR`, deux fenêtres de 4 s sans déplacement net (dont un pick-up repassé au même point à 8,7 m/s).
- **Non relancés à ce commit** : temps d'image et chargement du web, arène témoin, captures finales (commit suivant).
- **Passation.** Branche à jour de `main` (`9e13bf5`), poussée, pull request pas encore ouverte. Prochaine action : mesures restantes, planche, pull request sans fusion.

## 23 décembre 2026 — Pacific Fury · Réserve : 4x4 et transmissions intégrales, plus de buggy

Claude Code · `claude/kind-bell-jmdyqs` · base `53578a9` · web et Godot

- **Demande du propriétaire.** « Et pour la map selectionnable uniquement par les véhicules 4x4 et transmissions Integrale, oublie les buggys ».
- **Avant (`53578a9`).** L'arène était réservée aux catégories `x4` et `buggy` du catalogue (`ARENA_CATS = {9: ["x4", CAT_BUGGY]}`), la seconde étant un identifiant réservé sans véhicule : 8 véhicules admis, tous les onglets sauf « 4x4 » fermés. Voir l'entrée « Nouvelle arène » plus haut.
- **Règle retenue, identique dans les deux clients.** Un véhicule est admis s'il est dans la catégorie 4x4 du catalogue **ou** si sa transmission est intégrale (`drive == "awd"`, affichée « 4x4 », « Intégrale » ou « 6x6 »), quelle que soit sa catégorie : 19 véhicules sur 47.
  - Catégorie 4x4 (8) : `ji jp rd x4 pk ml rm mk`. SUV (6) : `dt ra rv my rr cy`. Voitures (2) : `gt mu`. Classics (2) : `ec d1`. Camions (1) : `dp`, la Benne, affichée « 6x6 ».
  - Lecture à confirmer par le propriétaire : la Benne 6x6 est comptée parmi les transmissions intégrales, puisque le jeu la range sous `awd`. La retirer se fait en une ligne (la règle lit `drive`, pas le libellé).
  - Aucune donnée de véhicule n'est modifiée : ni transmission, ni catégorie, ni équilibrage.
- **Godot.**
  - [scripts/data/shop.gd](scripts/data/shop.gd) : `CAT_BUGGY` et l'entrée `buggy` de `CAT_PLURAL` supprimés ; `ARENA_CATS = {9: ["x4"]}` ; nouvelles tables `ARENA_DRIVES = {9: ["awd"]}` et `DRIVE_PLURAL`. `arena_restricted` : catégories ou transmissions. `allowed` : catégorie du catalogue ou champ `drive` de `VehicleTypes`. `cat_allowed` : vrai dès que la catégorie compte un véhicule admis. `allowed_ids` : véhicules admis dans l'ordre du catalogue. `eligible` : premier admis de la catégorie du véhicule refusé, sinon premier d'une catégorie propre à l'arène (un 4x4), sinon premier admis. `arena_cats_text` : « 4x4 et transmissions intégrales ».
  - [scripts/ui/main_menu.gd](scripts/ui/main_menu.gd), `_veh` : un onglet ouvert prend son premier véhicule **admis** ; le message de réserve (raison avec la transmission du véhicule refusé, « Prendre … », « Changer d'arène ») s'affiche au-dessus de la liste dès que le véhicule choisi est refusé, y compris dans un onglet ouvert ; les cartes des véhicules refusés sont estompées (opacité 0,45) et restent sélectionnables ; « Suivant » reste inactif tant que le véhicule est refusé. Commentaires de `_veh_ok`, de [scripts/main.gd](scripts/main.gd) et de [scripts/core/net.gd](scripts/core/net.gd) mis à jour (leur code passe par `Shop` et n'a pas changé).
- **Web** ([docs/index.html](docs/index.html)).
  - `CAT_BUGGY` supprimé ; `ARENA_CATS={9:['x4']}`, nouvelles tables `ARENA_DRV={9:['awd']}` et `DRV_PL` ; nouvelles fonctions `arenaRs` (arène réservée) et `arenaPick` (pendant de `Shop.eligible`) ; `arenaOk`, `arenaCatOk`, `arenaIds`, `arenaCatsTxt` réécrites sur la même règle que Godot.
  - `renderCards` : message de réserve avant la liste dans un onglet ouvert, cartes refusées en `.vc.no` (style ajouté, opacité 0,45) ; `pickVeh` redessine la liste dans une arène réservée (message et « Suivant » suivent le véhicule) ; clic d'onglet : premier véhicule admis ; carte et fiche de l'arène : `arenaRs` ; salon : proposition par `arenaPick`. `__derby` expose `arenaPick` et `arenaCatOk` aux tests.
- **Textes.** « 4x4 et transmissions intégrales seulement » (carte de l'arène, titre du message), « Réservée aux 4x4 et transmissions intégrales. » (fiche), « <véhicule> (traction ou propulsion) n'y est pas admis : aucun véhicule n'est remplacé à ta place. »
- **Tests de règles.** [tools/regression/cote_regles.gd](tools/regression/cote_regles.gd) et [tools/regression/cote_regles_web.js](tools/regression/cote_regles_web.js) réécrits pour la règle : liste des admis recalculée depuis le catalogue (catégorie `x4` ou `awd`), exemples admis et refusés de chaque catégorie, absence de catégorie Buggy (Godot), proposition par catégorie, seul l'onglet Utilitaires fermé, six cartes estompées dans Voitures, onglet Camions qui prend la Benne, véhicule refusé touché dans un onglet ouvert (gardé, expliqué, « Suivant » inactif, retour par la proposition), salon avec un SUV à transmission intégrale.
- **Documentation.** [AGENTS.md](AGENTS.md) (section 1), [guides/agents/arenes.md](guides/agents/arenes.md) (paragraphe « Arène réservée », ligne des bancs), en-tête de [tools/gen_arenas.py](tools/gen_arenas.py).
- **Tests effectués, tous en rendu logiciel et en Low** (Godot `opengl3` sous Xvfb, web par Chromium SwiftShader) : aucun ne vaut pour un iPhone, un Mac ni une carte graphique réelle.
  - `node --check` du script web et de `cote_regles_web.js` : sans erreur. Import Godot : 0 `SCRIPT ERROR`.
  - `cote_regles.gd` : 38 contrôles sur 38. `cote_regles_web.js` : 39 sur 39 (0 erreur de page ou de console). Captures de l'étape Véhicule avec un véhicule refusé regardées dans les deux clients.
  - Véhicules nouvellement admis, épreuve `parcours` (26 points) : Godot, `gt` 26 sur 26 en 45,5 s (98 points de vie), `dp` 26 sur 26 en 53,3 s (68 points de vie, deux chocs dans le Goulet) ; web, `gt` 26 sur 26 en 44,7 s (98), `dp` 26 sur 26 en 52,1 s (76, trois chocs dans le Goulet). Aucun arrêt, aucune marche arrière.
  - `partie` de 40 s avec des adversaires tirés parmi les 19 admis : Godot (`dp ra x4 dp ec rd jp dt`), 2 vivants, aucun arrêt de plus de 4 s, aucune sortie de l'aire, aucun véhicule retourné, aucun `SCRIPT ERROR` ; web (`ec mk ec d1 dp cy x4 rv`), 5 vivants, aucun arrêt, aucune sortie, aucun véhicule retourné, 0 erreur.
- **Constats, sans retouche (équilibrage hors périmètre).** La Benne (2,47 m de large) passe le Goulet (3,6 m) en frottant les rochers : c'est le raccourci prévu pour les véhicules légers, le passage large reste libre. Avec deux Bennes sur huit, le match Godot élimine plus vite (2 vivants à 40 s contre 4 à 6 entre 4x4).
- **Non testé à ce commit.** Tour complet de chacun des onze véhicules nouvellement admis (seuls `gt` et `dp` ont fait `parcours` ; `ra`, `ec`, `dt`, `d1`, `cy`, `rv` ont roulé dans les deux `partie`, `mu`, `my`, `rr` dans aucune) ; qualités au-dessus de Low ; partie en ligne réelle (salon simulé dans le web, hôte local dans Godot). Temps d'image et chargement du web, arène témoin, captures finales : commit suivant.

**Note de reprise**

- **Mission, agent, date.** Arène Pacific Fury « La côte sauvage », réservée aux 4x4 et aux transmissions intégrales, web et Godot · Claude Code · 23 décembre 2026.
- **État Git.** Branche `claude/kind-bell-jmdyqs`, à jour de `main` (`9e13bf5`), poussée ; pull request pas encore ouverte.
- **Travail accompli.** Arène 9 jouable dans les deux clients, heure et météo fixes, réserve par catégorie 4x4 ou transmission intégrale (joueur, IA, démonstration, salon), plus aucune trace de catégorie Buggy dans le code ni les guides.
- **Validation.** Voir « Tests effectués » et « Non testé à ce commit » ci-dessus.
- **Points ouverts.** Confirmation du propriétaire sur la Benne 6x6 ; essai sur iPhone, Mac et carte graphique réelle ; limites des entrées précédentes.
- **Prochaine action.** Mesures restantes (web aux trois qualités, xHigh Godot, arène témoin), captures finales et planche, puis pull request sans fusion.

## 23 décembre 2026 — Pacific Fury · Troisième fusion de `main` (performances web, Classe Gros 36)

Claude Code · `claude/kind-bell-jmdyqs` · base `4c68107` + `origin/main` `9003412` · web et Godot

- **Fusion de `main`** (PR 206 et 202 : débris regroupés, nuit plus légère, menu Graphismes du jeu web, modèle allégé de `ml`). Deux fichiers en conflit, les deux côtés gardés :
  - [docs/index.html](docs/index.html), déclaration de `ARN`, `QP`, `QS`, `AX`, `AZ`, `AR` : texte de `main` (nouveaux réglages `QN`, `QD`, `aa`, `af`, `fm`), auquel sont remis l'arène 9 dans la liste des arènes valides, le drapeau `A9` et la dixième valeur de `AX`, `AZ`, `AR` (110, 72, 32).
  - `log.md` : entrées de `main` puis celles de Pacific Fury.
- **Aucun code propre à Pacific Fury à retoucher.** `ml` (4x4) reste admis par sa catégorie ; l'exposition par arène n'a pas changé (le nouveau réglage de luminosité est un filtre de page).
- **Tests après fusion** (rendu logiciel, Low) : `node --check` du script web sans erreur ; import Godot, 0 `SCRIPT ERROR` ; `cote_regles.gd` 38 contrôles sur 38 ; `cote_regles_web.js` 39 sur 39 ; web, captures `rivage` et `ecume` puis `partie` (`rm dp ec mk mu rm ra ji`, arrêtée à 10 s par l'élimination du joueur) : 0 erreur de page ou de console, capture `rivage` regardée (jour, océan, bouées) ; Godot, `partie` de 40 s (`ml ra x4 dp ec rd jp dt`) : 4 vivants, aucun arrêt de plus de 4 s, aucune sortie, aucun véhicule retourné, aucun `SCRIPT ERROR`.
- **Non relancés à ce commit** : autres arènes après cette fusion ; temps d'image et chargement, arène témoin, captures finales (commit suivant).
- **Passation.** Branche à jour de `main` (`9003412`), poussée, pull request pas encore ouverte. Prochaine action : mesures restantes, planche, pull request sans fusion.

## 23 décembre 2026 — Pacific Fury · Traces en creux et enfoncement dans le sable (code écrit, pas encore exécuté)

Claude Code · `claude/kind-bell-jmdyqs` · base `addbaeb` · web et Godot

- **Demande du propriétaire.** « Je veux voir les traces de pneus et les voiture réellement s'enfoncer dans le sable ».
- **Avant (`addbaeb`).** Dans Pacific Fury, une roue laissait une trace peinte (couleur et sillon dans le relief peint) et creusait la grille d'ornières commune (4 cases par mètre, plafond de (30 + 75 m) mm atteint peu à peu) : la physique lisait bien ce creux, mais rien ne le montrait en volume.
- **Changement, identique dans les deux clients, propre à cette arène.** Pacific Fury reprend la carte de profondeur du Dôme « Pleins feux » (1 octet = 1 mm), à 8 px/m (1792 × 1184, 2,1 Mo : le poids de celle du Dôme, 1,8 Mo, pour une arène 2,6 fois plus grande). La physique et le shader du sol lisent la même carte.
  - Loi du sable : profondeur d'équilibre immédiate (6 + 80 m) mm × (masse / 2 t)^0,3, avec m le sable meuble (terre retournée comprise) ; passages et patinages ajoutent le même incrément que les ornières des autres arènes ; plafond (25 + 85 m) mm. Le creux est prolongé d'un tampon de trajet devant la roue (0,8 m au plus). La roche ne se creuse pas (inchangé). La trace peinte est gardée, sans sillon dans le relief peint.
  - Ni adhérence, ni traînée, ni coefficient de véhicule ne changent : seule la hauteur du sol sous la roue dépend du creux, comme dans le Dôme.
- **Godot.**
  - [scripts/arena/ground_marks.gd](scripts/arena/ground_marks.gd) : constantes `COTE_DQ`, `COTE_EQ0`, `COTE_EQ1`, `COTE_TOP0`, `COTE_TOP1`, `COTE_LEAD` ; variables `cote`, `deep`, `dpm` ; `setup`, `clear`, `rut_at` et `_dig` passent par `deep` et `dpm` (le Dôme garde 12 px/m et sa loi) ; `_stamp_car` : branche Pacific Fury.
  - [scripts/arena/arena.gd](scripts/arena/arena.gd) : le matériau du sol de Pacific Fury reçoit `rut_tex`, `rut_lo`, `rut_steps`, `sh_steps`, `rut_gain` et `key_dir` (vers `CoteData.SUN`).
  - [shaders/ground_cote.gdshader](shaders/ground_cote.gdshader) : lecture de la carte (rien sur le sable intact ni quand le creux passe sous le pixel), parallaxe courte et ombre propre à partir de Standard, pente dans les normales, fond tassé plus sombre, bourrelet clair, rides de vent effacées dans la trace, fond de trace noyé en premier au rivage ; la peinture est lue par `textureGrad` (même image hors des traces).
- **Web** ([docs/index.html](docs/index.html)) : `DQ` (8 dans `A9`), `DEP`, `DLO`, `DEP0`, `DLO0`, `dTex`, `dLo` créés aussi dans `A9` ; `stamp` : branche `A9` (même loi) ; `coteGround` : mêmes formules que le shader Godot.
- **Bancs.** [tools/regression/cote.gd](tools/regression/cote.gd) et [tools/regression/cote_web.js](tools/regression/cote_web.js) : « sable » imprime aussi la profondeur de la trace, le creux sous les roues et la hauteur de la caisse ; nouvelle épreuve « traces » (roulage puis arrêt sur le rivage, dans le sable sec et dans la dune ; captures de l'arrière et d'une roue).
- **Documentation.** [guides/agents/arenes.md](guides/agents/arenes.md) : paragraphe « Traces et enfoncement dans le sable », ligne des bancs.
- **Tests.** `node --check` du script web et du banc web : sans erreur. **Rien d'autre n'a été exécuté à ce commit** : ni import Godot, ni compilation des shaders, ni partie, ni capture, ni mesure. Une mesure tournait (arène témoin) et deux rendus lourds ne tiennent pas ensemble dans ce conteneur.
- **Mesures déjà faites, avant ce changement (`addbaeb`, rendu logiciel, 1280 × 720, véhicules figés, 60 images)** : Pacific Fury, Godot, chargement 30,6 / 29,8 / 37,7 s et médiane au rivage 264 / 918 / 1 359 ms, sur la crête 276 / 763 / 1 072 ms en Low / Standard / xHigh ; web, chargement 61,3 / 107,0 / 129,8 s, rivage 276 / 935 / 1 449 ms, crête 275 / 906 / 1 411 ms, 0 erreur. Arène témoin (Champ de maïs), Godot : chargement 14,4 / 17,7 / 40,2 s, 269 / 3 835 / 6 218 ms et 297 / 4 533 / 7 027 ms. Les temps de Pacific Fury sont à refaire après ce changement.
- **Passation.** Branche poussée, pull request pas encore ouverte. Prochaine action : import Godot et tests de règles, épreuves « sable », « traces », « parcours » et « partie » dans les deux clients, captures regardées en Low et xHigh, temps d'image avant/après avec des traces à l'écran, puis planche et pull request sans fusion.

## 23 décembre 2026 — Pacific Fury · Traces en creux : essais, quatre corrections, contrôles

Claude Code · `claude/kind-bell-jmdyqs` · base `2db5b3c` · web et Godot

Suite de l'entrée précédente (code écrit, non exécuté). Le code a tourné dans les deux clients ; les captures ont montré quatre défauts, corrigés ici.

- **Corrections, identiques dans les deux clients.**
  1. **Le creux s'arrêtait sous la roue à grande vitesse.** Les tampons de roue tombent toutes les 1/30 s : à 30 m/s, la roue atteignait le bout franc de son creux avant le tampon suivant (creux lu sous les roues : 58 mm pour une trace de 91 mm). Le creux précède maintenant la roue d'un tampon de trajet plus 0,2 m, 2 m au plus (`COTE_PAD`, `COTE_LEAD` dans `GroundMarks._stamp_car` ; `ld` dans `stamp`).
  2. **L'ombre de contact ressortait du sable en arc net.** Le plan de `blob.png` suit la voiture ; enfoncée de 10 cm, elle le faisait passer sous le terrain, d'où il ressortait à la moindre pente (défaut déjà là avant, plus petit, avec l'ancienne grille d'ornières). Dans Pacific Fury seulement, l'ombre reste posée 5 cm au-dessus du sable (`GroundMarks._update_blobs` ; mise à jour de `blob` dans `Car`). Les autres arènes gardent leur calcul.
  3. **Chapelet de taches sur le bord des traces.** Le talus dépendait du patinage, qui change à chaque tampon : il ne dépend plus que du sable (pente 0,3 + 0,2 m, soit 17° sur le rivage ferme et 27° dans la dune).
  4. **Chapelet de points sombres sur la paroi à contre-jour** (surtout dans Godot). Sous le soleil à 14°, cette paroi est à la limite de l'ombre : les ondulations peintes, le grain et les rides de vent, encore dessinés dans la trace, la faisaient basculer par points. Le shader les efface dès le bord d'une trace (`intact` dans [shaders/ground_cote.gdshader](shaders/ground_cote.gdshader) ; `dIn` dans `coteGround`, appliqué aussi au relief de `bumpMap` par `dHdxy_fwd`). Cause trouvée par élimination : carte de profondeur relevée (lisse), trace peinte retirée (points toujours là), `rut_gain` à 0 (points disparus).
- **Fichiers.** [scripts/arena/ground_marks.gd](scripts/arena/ground_marks.gd) (`_stamp_car`, `_update_blobs`, constantes, en-tête) ; [shaders/ground_cote.gdshader](shaders/ground_cote.gdshader) ; [docs/index.html](docs/index.html) (`stamp`, `coteGround`, ombre de contact de `Car`, `dig` exposé à `__derby` pour les bancs) ; [tools/regression/cote.gd](tools/regression/cote.gd) et [tools/regression/cote_web.js](tools/regression/cote_web.js) (caméras de « traces » du côté du soleil, attente de 2,5 s que le voile de sable retombe, `SOL=<sol>`, `TRACES=1` pour le temps d'image) ; [guides/agents/arenes.md](guides/agents/arenes.md).
- **Tests exécutés (rendu logiciel : Godot Compatibilité sur llvmpipe, web sur Chromium SwiftShader ; Low sauf mention).**
  - Import Godot : 0 `SCRIPT ERROR`, 0 erreur de shader. Web : 0 erreur de page ou de console dans tous les lancements ci-dessous.
  - **Enfoncement (`traces`, pick-up `rm`, à l'arrêt après roulage)** : Godot 15 mm sur le rivage ferme, 97 mm dans le sable sec, 95 mm dans la dune ; web 15, 98, 93 mm. En xHigh, sable sec : Godot 96 mm, web 98 mm. Petit 4x4 `ji` (`sable`, en roulant) : Godot 10 / 36 / 67 mm, web 10 / 38 / 67 mm (rivage / plage / sable sec). Avant ce travail, la roue reposait sur le sable (capture web du code d'avant, même épreuve).
  - **Le creux sous les roues ne saute pas** : relevé image par image dans le web sur la dernière demi-seconde de `sable` (`ji`, 27 m/s) : 63 mm à l'avant et 70 à l'arrière, constants ; 8 et 10 mm sur le rivage.
  - **Vitesses inchangées (`sable`, `ji`, à 5 s)** : Godot 30,4 / 29,7 / 26,4 m/s (avant : 30,4 / 29,6 / 26,5) ; web 30,5 / 29,7 / 27,1 (avant : 30,4 / 29,6 / 27,0).
  - **`parcours` (26 points sur 26, aucun arrêt, aucune marche arrière)** : Godot `gt` 44,6 s (avant 45,5), `ji` 47,1 s (47,4), `dp` 52,9 s (53,3), points de vie 94 / 98 / 68 ; web `gt` 44,9 s (44,7), `ji` 47,3 s (46,5), `dp` 52,5 s (52,1), points de vie 98 / 99 / 47 (la Benne frotte les rochers du Goulet, limite déjà notée : 76 avant).
  - **`partie` de 40 s à huit** : Godot 8 vivants, web 4 ; aucun arrêt de plus de 4 s, aucune sortie de l'aire, aucun véhicule retourné.
  - **`saut` (`rm`, dix sauts de 14 à 30 m/s)** : dix réceptions sur les roues dans chaque client.
  - **`accrochage`** : web 63 → 32 points de vie, reprise à 12,8 m/s. Godot 100 → 92, 2,0 m/s à la fin : le pick-up poussait encore son adversaire (capture regardée) ; pas comparable aux 16,3 m/s notés plus haut, à refaire sur le code d'avant.
  - **Règles d'admission** : `cote_regles.gd` 38/38, `cote_regles_web.js` 39/39.
  - **Captures regardées** : `traces` et `roue` sur les trois sols en Low dans les deux clients, sur le sable sec en xHigh dans les deux clients. Les deux traces se lisent en creux, la roue est enfoncée dans le sable, les rides de vent sont effacées dans la trace, plus d'arc ni de points.
- **Pas encore fait à ce commit.** Dôme (code partagé : `_dig`, `rut_at`, `dig`) avant/après ; temps d'image avant/après, avec et sans traces à l'écran ; rendu Mobile de Godot ; qualités Standard et High du web ; planche ; pull request.
- **Limites.** Carte à 8 px/m : une trace fait 3 à 4 pixels de large, son bord est doux, sans dessin de sculptures de pneu. Rendu logiciel seulement : rien n'est validé sur iPhone, Mac ou carte graphique réelle.
- **Passation.** Branche poussée, pull request pas encore ouverte. Prochaine action : lot Dôme avant/après, temps d'image (`lot_c` étapes 0 et 1, puis `TRACES=1`), captures finales, planche, pull request sans fusion.

## 23 décembre 2026 — Pacific Fury · Traces en creux : coût mesuré, échantillonnage du sol web corrigé

Claude Code · `claude/kind-bell-jmdyqs` · base `0477827` · web (mesures : web et Godot)

Suite de l'entrée précédente : mesure du coût, avant/après, même scénario (rendu logiciel, 1280 × 720, véhicules figés, 60 images, vues « rivage » et « crête » ; Godot Compatibilité sur llvmpipe, web sur Chromium SwiftShader). Dans le web, l'intervalle entre deux images est très irrégulier en rendu logiciel (le rendu est asynchrone) : c'est la **moyenne** qui est comparée, la médiane n'y a pas de sens.

- **Constat.** Godot ne ralentit pas. Le web ralentissait nettement à `0477827` : Low 471 et 495 ms par image (second lancement : 465 et 525) contre 306 et 289 pour la version d'avant (`addbaeb`) lancée dans le même lot ; Standard 1 658 et 2 015 ms contre 967 et 1 086.
- **Cause, trouvée par deux variantes de diagnostic** (copies du jeu hors dépôt). Bloc de profondeur neutralisé (`if(false)`), le reste inchangé : 422 et 484 ms en Low, 1 624 et 1 951 en Standard : le coût n'est pas la lecture de la carte. `texture2D` à la place de `textureGrad` pour la peinture et la carte de matière, le reste inchangé : 299 et 287 ms en Low, 1 089 et 1 127 en Standard, le niveau d'avant. Les gradients explicites, introduits avec la parallaxe (les dérivées d'écran sautent au bord d'un creux), s'appliquaient à tout le sol, même en Low où il n'y a pas de parallaxe.
- **Correction** ([docs/index.html](docs/index.html), `coteGround`, macro `TG`). La peinture et la carte de matière se lisent par échantillonnage ordinaire au point non déplacé (`dU0`) ; `textureGrad` ne sert plus que là où la parallaxe a déplacé le point (`dMv`), donc dans une trace proche, et le shader Low n'en contient plus. Image attendue inchangée (hors trace, les deux lectures donnent le même résultat). Godot : shader inchangé (`textureGrad` partout, sans coût mesuré sur llvmpipe).
- **Mesures après correction (web, moyenne, rivage et crête).** Low : 291 et 308 ms ; version d'avant dans le même lot : 344 et 324 ; avec seize traces de 6 cm à l'écran et la carte renvoyée à chaque image (`TRACES=1`) : 345 et 338. Standard : 1 113 et 1 096 ms ; avant : 1 045 et 1 067 ; avec traces : 1 122 et 1 165. 0 erreur de page. xHigh : pas encore mesuré après correction.
- **Godot (`0477827`, médiane, rivage et crête, Low / Standard / xHigh).** Sans trace : 205 / 819 / 1 339 ms et 215 / 740 / 1 102 ms (avant : 264 / 918 / 1 359 et 276 / 763 / 1 072) ; chargement 20,8 / 22,1 / 29,9 s. Avec `TRACES=1` : 231 / 875 / 1 459 ms et 234 / 850 / 1 196 ms. L'écart entre deux lancements du même code atteint 10 % dans ce conteneur.
- **Dôme (code partagé `_dig`, `rut_at`, `dig`, `rutAt`).** Godot : `dome_ruts.gd -- x4` donne les mêmes quatre lignes avec `ground_marks.gd` et `arena.gd` d'avant et d'après (0 différence, `ORNIERES OK`). Web : `dome_shots_web.js` en Low charge et joue sans erreur avant comme après ; la coupe de l'ornière de départ diffère d'un lancement à l'autre (46 mm avant, 18 mm après) alors que la branche du Dôme de `stamp`, `dig`, `rutAt` et la résolution (12 px/m) sont identiques au caractère près : le banc n'est pas répétable (la position du mobilier diffère aussi entre les deux lancements). Un second lancement du même code reste à faire pour le chiffrer.
- **`accrochage` Godot** (point laissé ouvert à l'entrée précédente) : rejoué avec le sol d'avant (`ground_marks.gd`, `arena.gd`, shader de `addbaeb`) : 100 → 92 points de vie, 2,1 m/s à la fin, comme après (100 → 92, 2,0 m/s). Pas de régression.
- **Tests.** `node --check` du script web : sans erreur. Les quatre lancements de mesure après correction : 0 erreur de page ou de console. **Captures pas encore regardées après cette correction.**
- **Documentation.** [guides/agents/arenes.md](guides/agents/arenes.md) : échantillonnage du sol web.
- **Limites.** Rendu logiciel seulement : SwiftShader ne dit rien du coût de `textureGrad` sur une carte graphique réelle, ni d'un iPhone. `main` a avancé de 22 commits (dont le coût par pixel du sol web) : fusion à faire, puis mesures et captures finales sur le code fusionné.
- **Passation.** Branche poussée, pull request pas encore ouverte. Prochaine action : fusionner `main`, relancer import, règles, captures « traces » web (Low, xHigh), second passage du Dôme web, temps d'image web contre le nouveau `main`, captures finales, planche, pull request sans fusion.

## 23 décembre 2026 — Pacific Fury · Quatrième fusion de `main` (chargement des véhicules web, coût par pixel, cinq modèles allégés)

Claude Code · `claude/kind-bell-jmdyqs` · base `abddade` · fusion de `main` à `46d5f01` (22 commits, PR 207 à 213) · web et Godot

- **Conflits.** [log.md](log.md) : entrées des deux branches gardées (celles de `main` d'abord). [docs/index.html](docs/index.html), trois lignes, les deux côtés gardés :
  1. `newMatch` : arène vide sans modèle et tirage parmi les modèles présents (`main`), parmi les véhicules admis par l'arène (branche) : `ids=arenaIds(ARN).filter(vehOk)`. Commentaire mis à jour (plus de buggy).
  2. `showGarage` : attente du modèle et message « Chargement du véhicule… » (`main`) ; position du véhicule de la page Véhicule dans Pacific Fury (`CT.SW`, branche).
  3. `startGame` : attente des modèles (`vehNeed`, `main`) ; refus d'un véhicule non admis avant tout chargement (branche).
- **Repris de `main` sans conflit.** Ancienne carrosserie supprimée (`buildJ`), sol lu sans filtrage anisotrope pour le relief et la rugosité, peinture et herbe moins chères au pixel, modèles `x4`, `rd`, `rv`, `x3`, `wg` allégés (Godot et web), `vehicles_meta.gd`, guides.
- **Tests après fusion.** `node --check` du script web : sans erreur. Import Godot : 0 `SCRIPT ERROR`. `cote_regles.gd` : 38/38. `cote_regles_web.js` : 39/39, 0 erreur de page ni de console. `tools/test_web_vehicle_packages.js` : passe.
- **Pas encore fait sur le code fusionné.** Partie, captures, temps d'image (les mesures de l'entrée précédente datent d'avant la fusion ; `main` n'a pas Pacific Fury, la comparaison avant/après des traces reste celle de l'entrée précédente).
- **Passation.** Branche poussée, pull request pas encore ouverte. Prochaine action : captures « traces » web (Low, xHigh), partie web, temps d'image des deux clients sur le code fusionné, arène témoin contre `main`, second passage du Dôme web, captures finales, planche, pull request sans fusion.

## 23 décembre 2026 — Pacific Fury · Contrôles, mesures et captures finales sur le code fusionné

Claude Code · `claude/kind-bell-jmdyqs` · base `af40ff2` · web et Godot · aucun code modifié à ce commit (journal seul)

Suite des trois entrées précédentes (traces en creux, coût, quatrième fusion). Tout est en rendu logiciel : Godot Compatibilité sur llvmpipe (Mobile sur lavapipe pour la mêlée), web sur Chromium SwiftShader, 1280 × 720.

- **Traces et enfoncement, web, code fusionné** (`traces`, pick-up `rm`) : Low 15 mm sur le rivage ferme, 98 mm dans le sable sec, 93 mm dans la dune ; xHigh, sable sec : 97 mm ; 0 erreur. Captures regardées en Low (trois sols) et xHigh après la correction de l'échantillonnage : creux, ombre propre, roue enfoncée, rides effacées dans la trace, pas de couture entre les deux lectures de texture.
- **Jeu, web, code fusionné (Low).** `parcours` `ji` : 26 points sur 26 en 46,8 s, aucun arrêt, 100 points de vie. `saut` (`rm`, lancé seul) : dix réceptions sur les roues, 100 → 89 points de vie. `accrochage` : 89 → 32 points de vie, reprise à 5,4 m/s. `partie` à huit véhicules admis (`rm ml dp rd ec mk rr my`) : joueur détruit à 20 s, 3 vivants, aucun arrêt de plus de 4 s, aucune sortie de l'aire, aucun véhicule retourné, 0 erreur. Étape Départ : « Fin d'après-midi, grand soleil », réglages d'heure et de météo cachés, 0 erreur.
- **Jeu, Godot, code fusionné.** Mêlée en rendu Mobile, High, huit véhicules admis (`rd rd dt mu ml cy jp rr`) : 4 vivants, aucun arrêt, aucune sortie, aucun véhicule retourné ; quatre captures regardées. `parcours`, `saut` et `sable` de Godot datent d'avant la fusion (entrée « essais, quatre corrections ») : la fusion n'a changé côté Godot que cinq modèles et `vehicles_meta.gd`.
- **Temps d'image de Pacific Fury, code fusionné, véhicules figés, 60 images, vues « rivage » et « crête ».**
  - Godot, médiane, sans trace puis avec seize traces de 6 cm à l'écran et la carte renvoyée à chaque image (`TRACES=1`) : Low 215 et 225 ms, puis 236 et 236 ; Standard 939 et 775, puis 915 et 800 ; xHigh 1 493 et 1 200, puis 1 485 et 1 206. Chargement : 24,5 / 29,1 / 32,5 s.
  - Godot xHigh, sol d'avant les traces (`ground_marks.gd`, `arena.gd` et shader de `addbaeb`) contre sol actuel, alternés deux fois, même code par ailleurs : 1 270 et 1 355 ms contre 1 373 et 1 328 au rivage ; 1 094 et 1 084 contre 1 209 et 1 089 sur la crête. Écart moyen de 3 et 5 %, dans la dispersion d'un lancement à l'autre (jusqu'à 10 %). Shader Godot laissé tel quel.
  - Web, moyenne, sans trace puis avec `TRACES=1` : Low 314 et 276 ms, puis 264 et 243 ; Standard 1 028 et 891, puis 1 029 et 875 ; xHigh 1 452 et 1 187, puis 1 523 et 1 242. Chargement : 46,8 / 83,1 / 104,1 s. 0 erreur. `main` n'a pas l'arène : la comparaison avant/après des traces est celle de l'entrée « coût mesuré » (Low et Standard au niveau d'avant).
- **Arène témoin (Champ de maïs), Low.** Web, `main` (`46d5f01`) et la branche alternés deux fois, `mais_web.js`, deux phases : 356 et 315 ms, 367 et 334 ms pour `main` ; 354 et 335 ms, 329 et 310 ms pour la branche. Godot, branche : 247 et 272 ms (269 et 297 avant les traces).
- **Dôme web, suite de l'entrée « coût mesuré ».** `dome_shots_web.js` relancé : 48 mm avec le code d'avant (46 au premier passage), 18 mm deux fois puis 12 mm avec le code d'après. Les captures montrent deux matchs différents (autres adversaires tirés), la coupe est prise après 8 s de match à huit : ce banc ne compare pas la même scène. Essai répétable à la place (banc de la côte lancé sur le Dôme, hors dépôt : rivaux garés, pick-up `rm` seul, 2,5 s en ligne droite sur sable vierge depuis (22 ; 13), deux fois chaque code) : trace de 12 et 13 mm avec le code d'avant (`addbaeb`), 13 et 14 mm avec celui d'après (`0477827`), 13 mm sur le code fusionné ; 0 erreur. La loi du Dôme n'a pas changé, comme le disait déjà la comparaison du texte (branche du Dôme identique au caractère près) et `dome_ruts.gd` côté Godot.
- **Planche** (JPG 2 160 × 4 858, hors dépôt, remise au propriétaire) : panorama, crête de la Grande Dune, caméra de poursuite au rivage, deux vues de mêlée (Godot Mobile), traces en creux (web xHigh), roue enfoncée (Godot xHigh), écume, dunes, roche, arche.
- **Limites.**
  - Rien n'est mesuré ni regardé sur iPhone, Mac ou carte graphique réelle : les temps d'image valent en relatif seulement, et SwiftShader ne dit rien du coût de `textureGrad` ni de la parallaxe sur un vrai appareil.
  - Carte de profondeur à 8 px/m : une trace fait 3 à 5 pixels de large ; pas de dessin de sculptures, et en gros plan le bord d'une trace en biais montre de petites dents sous le soleil rasant (visible dans une capture de mêlée Godot).
  - L'ombre de contact n'est recalée sur le sol que dans Pacific Fury ; les autres arènes à ornières gardent leur calcul.
  - Limites déjà notées, inchangées : ciel du web environ 6 % plus sombre près de l'horizon ; reflet du soleil sur le sable plus blanc dans le web vu du sommet ; deux dalles anguleuses au coin sud-est ; sauts de Godot plus hauts et plus longs que ceux du web à partir de 26 m/s ; la Benne frotte les rochers du Goulet.
  - La Benne (`dp`, « 6x6 ») est admise comme transmission intégrale : lecture de l'agent, à confirmer par le propriétaire.
- **Passation.** Mission : arène Pacific Fury dans les deux clients, réservée aux 4x4 et aux transmissions intégrales, traces en creux et enfoncement. État : branche poussée, à jour de `main` (`46d5f01`), pull request à ouvrir vers `main`, sans fusion. Prochaine action : relever les FPS et regarder les traces sur iPhone et sur une carte graphique réelle ; décider du sort de la Benne ; fusion seulement à la demande du propriétaire.


## 24 décembre 2026 — Pacific Fury · Cinquième fusion de `main` (conduite refaite, heure et météo par arène)

Claude Code · `claude/kind-bell-jmdyqs` · base `7865d33` · fusion de `origin/main` `0b6009c` (21 commits) · web et Godot

Suite de l'entrée « Contrôles, mesures et captures finales ». Comportement antérieur : Pacific Fury fixait sa lumière par un mécanisme à elle (`Weather.fixed_sky`, `MainMenu.FIXED_SKY`, `data-todr` et `data-fxs` dans le web) et sa réserve lisait les transmissions d'avant la refonte de la conduite.

- **Neuf fichiers en conflit, les deux côtés gardés.**
  - `scripts/arena/weather.gd` : structure de `main` ; Pacific Fury devient une ligne de la table `SOLE` (`Arena.COTE: [false, "Fin d'après-midi, grand soleil"]`) ; `fixed_sky()` supprimée ; bloc de lumière de l'arène (brouillard, hémisphère, soleil de `CoteData.SUN`, exposition) replacé après celui du Dôme ; ciel `coast` dans `_sky_names`.
  - `scripts/ui/main_menu.gd` : affichage de `main` (`_hour_weather`) ; `FIXED_SKY` supprimée ; la réserve (`_veh_ok`, `_try_start`, message de refus) lit `VehicleTypes.drive_name`.
  - `scripts/data/shop.gd` : `ARENA_CATS`, `ARENA_DRIVES`, `CAT_PLURAL`, `DRIVE_PLURAL` gardées ; `DRIVE_HINT` retirée comme dans `main`.
  - `scripts/arena/arena.gd` (`KINDS`, couches de `main`, plan caché pour `COTE`), `scripts/arena/backdrop.gd` (teinte `coast`), `tools/gen_ground.py` (`cote_loose` dans `shade`), `guides/agents/arenes.md`, `log.md` (cinq entrées de `main` puis les nôtres).
  - `docs/index.html`, treize conflits : texte de `main`, nos ajouts reposés (`SOLE` clé 9, ciel `coast`, `coteGround`, lumière de l'arène dans `setTod` après le Champ de maïs, réserve `ARENA_CATS`/`ARENA_DRV`/`arenaOk`, `__derby`). L'ancien affichage (`data-fxs`, `data-todr`) est retiré : la ligne « Météo » de `main` (`data-wxr`) le remplace.
- **Hors conflit.** `scripts/arena/arena_decor.gd` (commentaire), `README.md` (lumière unique de Pacific Fury), `tools/regression/cote_regles.gd` et `cote_regles_web.js` (nouvelles transmissions, ligne « Météo » de `main`), `tools/regression/cote.gd` et `cote_web.js` : le minuteur de la règle du contact obligatoire (60 s) est remis à zéro avant chaque épreuve en solitaire (`sable`, `traces`, `saut`) ; `ABIME=1` lance `sable` avec un véhicule abîmé (30 points de vie, roues à 60 %) ; dans `partie` du web, le véhicule du joueur, que personne ne conduit, est maintenu à 100 points de vie et ne compte plus dans les points perdus.
- **Réserve : 20 véhicules.** La règle n'a pas changé (catégorie 4x4 ou `drive == "awd"`) ; la liste suit les transmissions corrigées par `main` : `ji pk jp mk x4 rd rm ml`, `dt ra my rv cy x3 rr`, `ht gt mu`, `ec d1`. La Benne (`dp`), devenue 6x4 en propulsion, n'est plus admise ; la Puce (`ht`) et le Rapace (`x3`) le deviennent. Onglets Camions et Utilitaires fermés. Le point « Benne à confirmer » de l'entrée précédente tombe.
- **La borne d'ombre au soleil bas de `main`** (`Weather.low_sun`, `FLOOR` du web : City et Casse auto) n'est pas étendue à Pacific Fury (soleil à 14°).
- **Tests exécutés sur le code fusionné** (rendu logiciel : Godot Compatibilité sur llvmpipe, web sur Chromium SwiftShader, 1280 × 720) :
  - Godot `--import` : sortie 0, aucune `SCRIPT ERROR`. `node --check` du script de `docs/index.html` : correct. `tools/test_web_vehicle_packages.js` : sortie 0.
  - Règles : `cote_regles.gd` 38/38 ; `cote_regles_web.js` 39/39, aucune erreur de page ; capture du refus regardée (« Oudi Tété (traction) n'y est pas admis », proposition d'un véhicule admis, « Suivant » grisé).
  - `parcours`, Low, 26 points sur 26, aucun arrêt, aucune marche arrière : Godot `gt` 47,1 s, `ji` 49,2 s, `ht` 48,9 s ; web 47,1 s, 48,7 s, 47,8 s ; 93 à 99 points de vie à l'arrivée.
  - `sable` (`rm`, départ arrêté, vitesse à 5 s sur rivage / plage / sable sec) : Godot 32,1 / 30,7 / 27,0 m/s, web 32,2 / 30,8 / 27,3 ; traces de 13 / 55 / 87 mm et 13 / 56 / 86 mm. Avec `ABIME=1` : `rm` 24,0 / 21,8 / 21,6 m/s (Godot) et 23,8 / 22,0 / 21,6 (web) ; `ji` 18,6 / 17,5 / 17,3 et 17,9 / 17,5 / 17,7 : un véhicule abîmé repart dans le sable le plus meuble.
  - `traces` (`rm`, rivage / sable sec / dune) : 19 / 110 / 91 mm (Godot), 19 / 110 / 90 mm (web). Le sable sec atteint le plafond de 110 mm (98 avant) : la nouvelle loi de traction fait davantage patiner au départ. Captures des trois sols regardées dans les deux clients.
  - `saut` (`rm`) : dix réceptions sur les roues dans les deux clients, 100 → 91 points de vie (Godot), 100 → 96 (web).
  - `accrochage`, lancé seul : Godot 100 → 90 points de vie, reprise à 15,2 m/s ; web 100 → 62, reprise à 15,9 m/s.
  - Sortie de l'eau (essai hors dépôt, deux clients, `rm`) : reculé deux secondes contre la ligne de bouées (arrêt à 4 m de la limite, creux de 58 à 88 mm), puis plein gaz : 8,4 à 9,3 m/s après 1 s, 26 à 27 m/s après 4 s ; véhicule abîmé : 3,5 à 4,5 m/s après 1 s, 13 à 18 m/s après 4 s. Reculer contre les bouées coûte 4 à 5 points de vie (loi des murs existante).
  - `partie`, Godot (joueur conduit par l'IA, 40 s, huit véhicules admis), cinq lancements : 7, 5, 5, 2 et 4 vivants ; aucune sortie de l'aire, aucun véhicule retourné ; arrêts de plus de 4 s : 5, 1, 0, 2, 0. Les cinq arrêts du premier lancement sont ceux du véhicule du joueur, presque immobile de 3 s à 40 s après un choc à trois, caisse 0,20 m plus bas : non reproduit dans les quatre suivants, cause non établie.
  - `partie`, web, 40 s, deux lancements (joueur immobile maintenu en vie) : 2 puis 5 vivants, aucun arrêt de plus de 4 s, aucune sortie, aucun véhicule retourné, toutes les zones fréquentées, 0 erreur. Avant ce maintien, le joueur immobile était détruit en 3 s et le banc s'arrêtait là.
  - Temps d'image, véhicules figés, 60 images, « rivage » et « crête », sans trace puis avec `TRACES=1`. Godot, médiane : Low 199 et 205 ms, puis 200 et 213 ; Standard 841 et 716, puis 882 et 782 ; xHigh 1 313 et 971, puis 1 293 et 1 007 ; chargement 14,7 / 15,6 / 24,5 s. Web, moyenne : Low 295 et 247 ms, puis 295 et 263 ; Standard 914 et 743, puis 910 et 821 ; xHigh 1 473 et 1 002, puis 1 308 et 962 ; chargement 48,6 / 76,5 / 92,8 s ; 0 erreur. Captures Low et xHigh des deux clients regardées.
  - Arène témoin (Champ de maïs), Low, web, `main` (`0b6009c`) et la branche alternés deux fois, moyenne des deux phases : 306 et 272 ms, 286 et 263 ms pour `main` ; 293 et 270 ms, 297 et 274 ms pour la branche. Godot, branche : médiane 228 et 235 ms.
- **Deux faux problèmes des bancs, expliqués.** Enchaînés dans un même lancement, `sable`, `traces` et `saut` dépassent 60 s sans contact : le joueur était disqualifié avant les sauts (corrigé dans les bancs), et les rivaux garés le sont toujours, ce qui termine le match. Une fois le match terminé, le véhicule du joueur n'obéit plus aux touches : dans l'enchaînement web, l'« accrochage » finit en marche arrière contre les bouées (relevé : état `end`, rival éliminé). `accrochage` se lance donc seul.
- **Limites.** Celles de l'entrée précédente, moins la Benne. Rien n'est mesuré ni regardé sur iPhone, Mac ou carte graphique réelle. En Low, face au soleil, l'ombre portée des véhicules montre de gros paliers (ombre étalée du jeu, commune aux arènes ; le soleil à 14° l'allonge ici).
- **Passation.** État : cinquième fusion poussée. `main` a de nouveau avancé (`bafed22`, 17 commits) : une autre arène, l'Alaska, y occupe l'identifiant 9, avec sa propre réserve (`Arena.allows`, `arOK`) et ses propres traces creusées. Prochaine action : sixième fusion, Pacific Fury à l'identifiant 10, puis pull request vers `main`, sans fusion.
