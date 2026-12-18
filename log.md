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
