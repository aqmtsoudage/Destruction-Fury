# AGENTS.md — Destruction Fury !

Consignes communes à tous les agents de code (Codex, Cursor, Gemini CLI, Claude Code…) qui travaillent sur ce dépôt.
Ce fichier est la source unique : `CLAUDE.md` l'importe et `.gemini/settings.json` le désigne à Gemini CLI ; Codex et Cursor le lisent directement.
Les modules détaillés (Blender, décors, véhicules, dégâts) sont dans `tools/blender/PROMPTS.md` : ce fichier dit quand s'en servir.
Une consigne donnée dans la conversation par le propriétaire du projet l'emporte sur ce fichier.

## 1. Le projet en bref

« Destruction Fury ! » est un destruction derby 3D arcade : le dernier véhicule encore capable de rouler gagne. Modes Classique, Fury et Nawak ; IA ; multijoueur ; réglages graphiques Low, Standard, High, xHigh.
30 véhicules répartis en 4 catégories (4x4, Voitures, SUV, Camions), 8 arènes : Stade, Clairière, Skatepark, Dôme, Casse auto, Parking, City, Champ de maïs.

Le jeu existe en **deux versions à garder cohérentes** :

| Version | Où | Joué sur |
|---|---|---|
| Godot 4.7 (GDScript, rendu Mobile, physique Jolt) | `project.godot`, `scripts/`, `shaders/`, `scenes/`, `assets/` | PC Windows, Linux, macOS (Intel et Apple Silicon) ; export Web de Godot en page hébergée |
| Web (three.js r128, un seul fichier) | `docs/index.html` et ses données `docs/veh`, `docs/tex`, `docs/snd`, `docs/maps`, `docs/icons` | Navigateur, iPhone (Safari) ; publié par GitHub Pages depuis `docs/` sur `main` : https://aqmtsoudage.github.io/Destruction-Fury/ |

Un changement de gameplay, de dégâts, de véhicule ou d'arène se fait **dans les deux versions**, sauf demande contraire ; sinon, dis clairement ce qui ne s'applique qu'à l'une des deux.

## 2. Règles absolues

- **Ne modifie jamais** `reference/web/index.html` (jeu web d'origine, sert de référence) ni `Destruction Fury ! (1).zip`.
- **Aucun logo ni nom de marque réelle** sur les modèles, les textures, les publicités ou les enseignes. Les véhicules ont des surnoms (section 5).
- **Ne commite jamais** : photos et plans de référence (ils servent seulement à mesurer), fichiers de test temporaires (`zz_*`), `__pycache__`, sorties de build (`.exe`, `.pck`, dossiers d'export), fichiers `*.import` et `*.uid` de Godot, le dossier local `prompting-brain/`. Ajoute les fichiers par leur chemin (`git add chemin`), jamais `git add -A`.
- **Ne change pas l'équilibre du jeu** (points de vie, seuils d'élimination, masses, couples, adhérence) sans demande explicite : on travaille l'aspect, pas les règles.
- **`main` est en production** : tout ce qui y arrive est publié sur GitHub Pages en quelques minutes. Travaille sur une branche, vérifie, puis ouvre une pull request ; ne fusionne que si le propriétaire le demande.
- **Réponds en français**, court et concret. Termine par ce qui est fait, ce qui ne l'est pas et ce qui n'a pas été vérifié.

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

## 4. Charte graphique

**Interface (Godot `scripts/ui/ui_theme.gd`, web en tête du `<style>` de `docs/index.html`)**
- Ton : destruction derby de campagne un samedi soir, bruyant et crasseux. Portes peintes à la bombe, numéros sur le toit, tôle larmée.
- Couleurs : fond brun très sombre `#14110d` / `#1c150f` / `#2c2117`, texte crème `#f3ead8`, texte secondaire `#d8c9ad`, filets `#4a3a28`, **un seul orange** `#ff6a13`. Mode Fury : rouge `#d8301c`. Mode Nawak : rose `#ff2fa8`.
- Polices : **Anton** pour les titres et les gros chiffres, **Barlow Condensed** pour le reste ; police de pictogrammes `assets/fonts/Symbols.ttf` en secours.
- Mise en page : jeu en plein écran derrière l'interface, HUD dans les coins (zones sûres), pouce gauche pour diriger, pédales à droite, gros boutons faciles à toucher.

**Décors et nouvelles arènes** : module « Charte graphique des nouvelles maps » de `tools/blender/PROMPTS.md`. Albédo à 0,8 maximum sans éclairage cuit, matières usées ; les couleurs de sécurité (orange, jaune, rouge, blanc) sont réservées à ce qui se renverse ou se casse ; test en niveaux de gris ; un repère visible de partout par arène.

**Véhicules** : modèles d'après de vrais véhicules (cotes réelles, photos et plans cotés), sans logo ; noms en clin d'œil au vrai modèle (« Comette 611 », « Edison Speed », « Fjord Bronchite »…).

## 5. Véhicules

**Données**
- Cotes réelles (mètres) dans `REAL` de `scripts/data/vehicle_types.gd` et dans `TYPES` de `docs/index.html`.
- **Échelle de jeu : × 1,38.** À l'échelle exacte, les véhicules faisaient voitures télécommandées à côté des tribunes. Le facteur est appliqué au chargement : `VSC` dans `docs/index.html`, `VehicleTypes.SCALE` dans Godot, `SCALE` dans `tools/dfv_to_glb.py` (les .glb sortent déjà agrandis). Garde les données sources à l'échelle réelle ; ne les agrandis jamais à la main. Le rapport de pont suit le même facteur : vitesses et accélérations inchangées.
- **Noms affichés** : table `VNAME` (web) et `NAMES` (Godot), séparées des lignes de `TYPES` / `REAL` pour que la retouche d'un véhicule n'entre jamais en conflit avec les noms.
- Catégories et ordre des cartes : `CATS` (web) ; silhouettes des cartes : `SIL` (web) et `scripts/ui/silhouettes.gd`.
- Son moteur : `ENGP` (`scripts/core/sound.gd` et web).

**Chaîne de fabrication** (détails : `tools/blender/README.md`)
1. Modèle : `tools/blender/blend_cars.py`, une fiche `SPEC0` et une fonction `<id>_x` par véhicule ; cotes de jeu dans `GAME`, `RK`, `EXH`.
2. Export : `EXPORT=1 blender -b -P tools/blender/blend_cars.py -- <id>` puis `XQ=1` pour la version xHigh ; `CHECKW=1` doit donner `WHEELCLASH 0`.
3. Paquets : `tools/blender/pack_veh.py` → `docs/veh/cars.json` et `cars_xq.json`.
4. Godot : `python3 tools/dfv_to_glb.py docs/veh/cars.json assets/vehicles docs/tex` (modèles et `vehicles_meta.gd`) ; pour xHigh, convertis `docs/veh/cars_xq.json` dans un dossier temporaire et copie seulement les .glb dans `assets/vehicles/xq/`. Ne retouche jamais un .glb ou `vehicles_meta.gd` à la main.
5. Mets à jour les cotes partout : `GAME` de blend_cars.py, `REAL` (Godot), `TYPES` (web), silhouettes.

**Refaire ou ajouter un véhicule** : bloc commun puis module « Modélisation d'un véhicule (copie d'un modèle réel) » de `tools/blender/PROMPTS.md`, puis module « Recouvrement du plan coté » pour les voitures, 4x4 et SUV. Références réussies citées dans le module (Golf IV R32, Volvo 240, Land Cruiser 76, Wrangler, Urus, 911 « Fusée », X5 M).
Pour un nouvel identifiant, ajoute-le aussi à `CATS`, `VNAME` / `NAMES`, `SIL`, `silhouettes.gd` et `ENGP`.

**Travail en parallèle** : plusieurs agents retouchent souvent des véhicules différents en même temps. À la fusion de `main`, prends les `cars.json` / `cars_xq.json` de `main`, réexporte ton seul véhicule dessus (le module « Recouvrement du plan coté », point 6, explique comment dépaqueter), puis régénère les .glb. Vérifie qu'aucun autre véhicule n'a changé.

## 6. Dégâts

Le système existe et marche : on l'améliore, on ne le refait pas. Module détaillé : « Dégâts réalistes des véhicules » de `tools/blender/PROMPTS.md`.

- Godot : `scripts/vehicle/car_damage.gd` (chocs, bosses, panneaux découpés, pièces, phares, châssis plié), `shaders/car_dent.gdshaderinc` (tôle déformée dans la carte graphique), `scripts/vehicle/body_mesh.gd` (finesse de la caisse selon la qualité), `wheel_mesh.gd`, `engine_bay.gd`, shaders `car_paint`, `car_socket`, `car_glass`.
- Web : même logique dans `docs/index.html` (`CH_GLSL` / `chDisp`, `chUni`, `chInit`, `chApply`, `dent`, panneaux découpés dans `buildV`).
- Textures : `assets/textures/damage/` fabriquées par `tools/gen_car_damage.py` (rayures, écaillage, rouille, salissures) et `tools/gen_car_crumple.py` (tôle froissée).
- Pièces séparées, charnières, intérieurs : à créer dans `blend_cars.py` puis à réexporter (section 5).
- Contraintes : pas de recalcul de sommets par le processeur ; chaque effet doit pouvoir être réduit ou coupé de Low à xHigh ; peu de débris à l'écran.
- Piège connu (web) : `new THREE.Vector4()` vaut (0, 0, 0, **1**). Tout uniforme de déformation doit être créé à zéro explicitement (`new THREE.Vector4(0,0,0,0)`), sinon la caisse est pliée au repos jusqu'au premier choc.
- Test reproductible, mêmes chocs aux mêmes endroits dans les deux versions :
  - Godot : `godot --path . res://tools/damage_test/damage_test.tscn -- out=/tmp/dt q=0 ids=ht,cy,jp` (`q=3` pour xHigh, `fps=1` pour la mesure avec 8 voitures abîmées) ;
  - web : `node tools/damage_test/web_test.js out=/tmp/dw q=0 ids=ht,cy,jp three=/chemin/three.min.js` (Playwright, copie locale de three r128) ;
  - planche Godot | web : `python3 tools/damage_test/sheet.py <dossier_godot> <dossier_web> <préfixe> [ids]`.

## 7. Textures, ciels, sons et arènes

| Quoi | Outil | Sortie |
|---|---|---|
| Terrain des arènes | `python3 tools/gen_arenas.py` | `assets/arenas/<nom>.tres` |
| Peinture du sol | `python3 tools/gen_ground.py [arènes]` | `assets/arenas/ground/` |
| Ciels (HDR Poly Haven CC0) | `python3 tools/gen_sky.py [ciels]` | ciels du jeu ; reporter les couleurs d'horizon dans `SKIES` de `backdrop.gd` |
| Textures à texte du décor | `python3 tools/gen_decor_textures.py` | pancartes, publicités |
| Façades de City | `python3 tools/gen_city_facade.py` | `assets/textures/` et `docs/tex/` |
| Textures Blender (sol, béton, ciel, feu, pneus, jantes, phares, toits, façades, public) | `tools/blender/blend_*.py` puis `post_*.py` | voir `tools/blender/README.md` |
| Aperçus des arènes | `godot --rendering-driver opengl3 --path . -s tools/gen_map_previews.gd` | `assets/ui/maps/*.webp` (copier aussi dans `docs/maps/`) |
| Sons et musique | `node tools/sounds/render_sounds.js` | `assets/sounds/` |

Travail Blender sur les décors : bloc commun de `tools/blender/PROMPTS.md`, puis le module de l'arène ou du thème (Stade, Clairière, Casse auto, City, Mobilier, Campagne, Fonds de paysage, Animations, Ciel).
Textures tuilables avec passes albédo et normale, en 1K et 2K ; pas de 4K dans le web ni dans l'export Web de Godot.
Nouvelle arène : module « Charte graphique des nouvelles maps ». Ajoute-la partout où la liste des arènes existe (`gen_arenas.py`, `arena_decor.gd`, `arena_props.gd`, `backdrop.gd`, `weather.gd`, menus, `docs/index.html` : `ARNAMES`, `FURN`, `PLACE`…) ; pour tout trouver, cherche « parking » dans le dépôt.

## 8. Qualité graphique et performances

- Préréglages `Quality.PRESETS` (`scripts/core/quality.gd`) repris du web (`QP` / `QS`) : Low, Standard, High, xHigh. Matériaux : HQ à partir de High, XQ (modèles `xq/`, `cars_xq.json`) en xHigh.
- Low doit rester fluide sur une puce graphique intégrée : chaque nouvel effet se règle ou se coupe selon la qualité. Mesure les images par seconde avant et après sur un changement lourd.
- Web sur téléphone (`MOB` dans `docs/index.html`) : mémoire limitée, Safari iOS ferme la page au-delà (« Un problème récurrent est survenu »). Pas de modèles xHigh sur mobile, libère la mémoire entre les matchs.

## 9. Plateformes et exports

| Plateforme | Comment |
|---|---|
| Windows | préréglage « Windows » (x86_64, pck intégré) : `godot --headless --path . --export-release "Windows" build/win/DestructionFury.exe` |
| macOS (Intel et Apple Silicon) | préréglage « macOS » (universel, macOS 10.13+ / 11+) : `godot --headless --path . --export-release "macOS" build/mac/DestructionFury.zip`. Problème connu : écran noir sur certains Mac Intel, à tester avec `--rendering-driver opengl3`. |
| Linux | lancement direct de Godot ; pas de préréglage d'export pour l'instant |
| iPhone, iPad | par le navigateur : jeu web `docs/` sur GitHub Pages, ou export Web de Godot. Pas d'application native. |
| Android | abandonné (décembre 2026) |
| Web (Godot) | préréglage « Web » (sans threads), puis `python3 tools/web_pack.py <export> <sortie>` : moteur et données compressés et découpés en morceaux de moins de 32 Mo pour la page hébergée. Retire `assets/vehicles/xq/` de la copie exportée (sinon les données passent de ~58 à ~124 Mo). |

Il faut les modèles d'export de la même version de Godot (4.7.x). Les préréglages excluent déjà `tools/`, `reference/`, `docs/`, `*.zip`, `*.txt`, `*.md`.

## 10. Vérifier avant de rendre

- Godot : `godot --headless --path . --import` puis lancer la scène ou le test concerné ; aucune ligne `SCRIPT ERROR` dans la sortie.
- Web : servir `docs/` (`python3 -m http.server -d docs 8765`) et ouvrir la page ; aucune erreur dans la console. Pour un contrôle automatique, Playwright avec Chromium et rendu logiciel (`--use-angle=swiftshader`). La page charge three r128 depuis un CDN et les polices depuis Google Fonts.
- Véhicule : rendus Blender q, s, rq avant / après, planches de contrôle sur photos et plan coté, `WHEELCLASH 0`, capture en jeu.
- Dégâts : scène de test des deux versions, Low et xHigh.
- Décor : captures aérienne et de poursuite, Low et xHigh, jour et nuit.
- Montre des captures avant / après quand le changement se voit. Dis ce qui n'a pas été vérifié et pourquoi.

## 11. Code

- GDScript : types explicites, tabulations, commentaires et documentation (`##`) en français, comme le code existant.
- `docs/index.html` : style compact du fichier (une fonction par ligne longue, noms courts) ; garde les noms et les structures existants (`TYPES`, `VEH`, `MAT`, `QP`, `PLACE`…). Les commentaires y sont courts.
- Scripts Python : en-tête avec le rôle, l'usage et les sorties, comme `tools/*.py` ; dépendances : numpy, Pillow (et bpy pour Blender).
- Pas de nouvelle dépendance ni de nouveau service externe sans accord.
- Reste dans le périmètre demandé ; propose le reste en une ligne plutôt que de le faire.

## 12. Git et pull requests

- Une branche par sujet, une pull request par sujet, vers `main`.
- Messages de commit en français : `Domaine : ce qui change` (exemples : `Dégâts : …`, `Web : …`, `Bouseux (pk) : …`), puis le détail en liste. Pour un véhicule, cite les sources (photos, plan coté, cotes) et les écarts restants.
- Fusion de `main` : conflits fréquents sur `docs/veh/cars*.json` et les .glb (section 5) et sur `blend_cars.py` (garde les deux côtés ; les ajouts propres à un véhicule passent par des clés de sa fiche).
- Pas de secret, de jeton ni d'adresse personnelle dans le dépôt.

## 13. Journal commun à tous les agents

Cette règle vaut pour tout agent intervenant sur le code (Codex, Claude Code, Gemini CLI, Cursor et autres).

- Avant toute modification de code, lis `log.md` à la racine et les entrées liées aux fichiers concernés. Vérifie leur état dans la branche de départ. Si le journal manque, crée-le en indiquant le point de départ vérifié.
- Dans **chaque commit qui modifie du code**, complète `log.md` dans le même commit. Ajoute une entrée datée avec l'agent, la branche, la révision de départ, le comportement antérieur, chaque fichier et fonction modifiés, le changement et sa raison, les effets attendus, les tests réellement effectués, leurs résultats et les limites restantes. Précise la portée web ou Godot. Le diff du commit conserve le code exact.
- Relie les corrections aux entrées précédentes. Conserve l'historique, y compris les essais annulés déjà consignés. En cas de fusion, garde les entrées des deux branches. Ne note jamais comme validé un test non exécuté.

## 14. Passation obligatoire entre agents (mémoire du projet)

Le dépôt GitHub est la référence commune et vérifiable. Une conversation Claude, un Projet ChatGPT, une session Codex ou une mémoire locale ne constitue pas un état partagé. Le code de la révision effectivement intégrée fait foi pour l'état du jeu ; ce fichier fixe les règles, `log.md` retrace les changements, les audits et les PR conservent les preuves et les travaux en cours. Ne présume jamais qu'un autre agent a reçu le contexte de ta conversation.

### A. Avant toute intervention

1. Vérifie le dépôt, la branche, le SHA de départ, l'état des fichiers locaux (le cas échéant), les dernières modifications de `main` et les PR ouvertes qui peuvent toucher ton sujet. Ne supprime ni n'écrase le travail non intégré d'un autre agent.
2. Lis **ce fichier en entier**, puis `log.md`, `README.md`, les audits et les documents techniques pertinents pour la tâche. Pour Blender, applique également les modules de `tools/blender/PROMPTS.md` indiqués plus haut. Une ancienne note peut être dépassée : compare-la au code et aux commits récents.
3. Identifie précisément l'objectif, les contraintes déjà décidées, le périmètre (Godot / Web / les deux, plateformes, modes et niveaux de qualité concernés), ce qui est terminé et ce qui reste à faire. Si l'historique ou le code contredit une décision importante, signale le conflit au propriétaire avant de choisir une direction irréversible.
4. Travaille sur une branche dédiée, avec une seule mission par PR. Vérifie si une PR ou une branche traite déjà le même sujet. Si le travail doit être repris, poursuis la branche existante autorisée au lieu de recommencer ou de dupliquer sa correction.

### B. Pendant l'intervention

- Préserve les décisions techniques et graphiques déjà validées. Tout nouveau choix durable doit être consigné avec sa raison, les alternatives écartées et les conséquences ; mets à jour la documentation technique ou les règles pertinentes quand elles changent, au lieu de laisser l'information uniquement dans le chat.
- Conserve le lien avec les problèmes précédents : référence d'audit, issue, PR, commit ou entrée du journal. Un résultat simplement proposé n'est pas une décision validée ; un changement sur une branche n'est pas livré sur `main`.
- Évite les conflits entre agents : limite tes modifications aux fichiers nécessaires, inspecte les diffs avant de commiter, vérifie les changements de `main` et applique les règles de fusion des sections 5 et 12. Ne force pas le push de `main` et ne réécris pas l'historique partagé.
- Pour toute modification de code, applique la section 13 : complète `log.md` dans le même commit. Pour les modifications de documentation qui changent les règles ou la mémoire du projet, consigne aussi leur objet dans le journal.
- Toute correction importante doit inclure un test reproductible ou expliquer précisément pourquoi elle n'a pas pu être testée. Quand un résultat est visuel, fournir les captures avant/après si disponibles. Pour un bilan de performances, préciser configuration, scène, qualité, matériel et protocole afin de ne pas confondre des mesures incompatibles.

### C. Avant de terminer ou de transmettre à un autre agent

Inscris une entrée de reprise dans `log.md` (elle peut compléter l'entrée de modification du même commit), et reporte les points utiles dans la description de la PR :

- **Mission / agent / date** : objectif et périmètre convenus.
- **État Git** : branche, SHA de départ, référence du commit de travail ou PR, statut exact (brouillon, prêt, fusionné, abandonné) ; si le travail n'est pas intégré, dire où le retrouver.
- **Travail accompli** : fichiers et fonctions touchés, comportement avant/après, raisons et décisions durables.
- **Validation** : commandes et scénarios exécutés, résultats chiffrés ou captures si pertinents, tests en échec et tests non effectués séparément.
- **Points ouverts** : limites, régressions possibles, essais infructueux à ne pas répéter, dépendances ou décisions attendues.
- **Prochaine action** : une étape concrète pour reprendre exactement au bon endroit, sans deviner ce que l'agent précédent voulait faire.

Avant de livrer, compare le diff de la PR à la demande, vérifie les liens et la cohérence du journal, puis indique franchement ce qui reste non vérifié. Au moment d'une fusion autorisée, actualise la base et re-vérifie la portée du diff ; ne fusionne ni une autre mission ni une modification imprévue. Si une session est interrompue, conserve les avancées sur sa branche et la dernière entrée de reprise dès que possible ; n'annonce jamais que la mission est terminée sans preuve. La reprise suivante doit pouvoir se faire à partir du dépôt seul.

### D. Récupérer une mémoire de conversation (Claude, ChatGPT ou autre)

Lorsqu'une ancienne conversation contient une connaissance absente du dépôt, ne copie pas tout le chat. Extrais les faits utiles : décisions validées, motivations, contraintes, références de fichiers, essais déjà faits et problèmes ouverts. Vérifie-les à la révision courante, date-les et distingue confirmé, hypothèse et proposition. Intègre ensuite chaque information durable à la documentation concernée et ajoute une entrée dans `log.md` avec sa provenance. Ne publie jamais de données personnelles, jetons, secrets, pièces privées ni liens privés de conversation dans le dépôt public. En cas de doute, laisse la décision ouverte plutôt que d'inventer une validation.
