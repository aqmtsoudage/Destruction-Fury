# AGENTS.md — Destruction Fury !

Consignes communes à tous les agents de code (Codex, Cursor, Gemini CLI, Claude Code…) qui travaillent sur ce dépôt.
Ce fichier est la porte d'entrée unique vers les consignes communes et les guides spécialisés : `CLAUDE.md` l'importe et `.gemini/settings.json` le désigne à Gemini CLI ; Codex et Cursor le lisent directement.
Les modules détaillés (Blender, décors, véhicules, dégâts) sont dans `tools/blender/PROMPTS.md` : ce fichier dit quand s'en servir.
Une consigne donnée dans la conversation par le propriétaire du projet l'emporte sur ce fichier.

**Priorité qualité :** améliorer le réalisme visuel et technique, sans dégrader les performances du jeu. Préserver les exigences de précision, les méthodes de validation et les seuils existants ; mesurer les changements lourds avant/après dans le même scénario, avec le niveau de qualité et le matériel précisés. Ne pas abaisser les exigences pour masquer une régression. L'équilibrage des véhicules, les catégories et les proportions restent hors périmètre sauf demande explicite.

**Archives :** le dossier [archive/](archive/README.md) conserve les règles historiques pour sauvegarde ; ne pas les appliquer comme instructions courantes.

**Parcours de lecture obligatoire :** au début de chaque mission, lire AGENTS.md, [Passation](guides/agents/passation.md), le journal récent et les entrées pertinentes de [log.md](log.md) ainsi que [README.md](README.md). Consulter les audits concernés et vérifier le dépôt, la branche et les PR ouvertes ; charger les guides des domaines touchés et [Validation](guides/agents/validation.md). Pour Blender, lire le bloc commun et le module correspondant via [PROMPTS.md](tools/blender/PROMPTS.md). La séparation réduit le contexte hors sujet ; elle ne dispense d'aucune validation pertinente.

## 1. Le projet en bref

« Destruction Fury ! » est un destruction derby 3D arcade : le dernier véhicule encore capable de rouler gagne. Modes Classique, Fury et Nawak ; IA ; multijoueur ; réglages graphiques Low, Standard, High, xHigh.
58 véhicules répartis en 7 catégories (4x4, Voitures, SUV, Camions, Classics, Old School, Utilitaires), 12 arènes : Stade, Clairière, Skatepark, Dôme, Casse auto, Parking, City, Champ de maïs, Alaska (réservée aux véhicules à transmission intégrale, donnée physique `drive == "awd"`), Pacific Fury (réservée à la catégorie 4x4 et aux véhicules à transmission intégrale des autres catégories), Une promenade dans les bois (ouverte à tous les véhicules), Le Réveil du Volcan (ouverte à tous).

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
- **Ressources volumineuses :** un paquet indépendant par véhicule, par qualité et par arène ; ne regroupe pas les modèles sans nécessité. Garde les textures communes réellement partagées quand les séparer augmenterait les coûts de rendu. Voir [Architecture](guides/agents/architecture.md).
- **Ne change pas l'équilibre du jeu** (points de vie, seuils d'élimination, masses, couples, adhérence) sans demande explicite : on travaille l'aspect, pas les règles.
- **`main` est en production** : tout ce qui y arrive est publié sur GitHub Pages en quelques minutes. Travaille sur une branche, vérifie, puis ouvre une pull request ; ne fusionne que si le propriétaire le demande.
- **Réponds en français**, court et concret. Termine par ce qui est fait, ce qui ne l'est pas et ce qui n'a pas été vérifié.

## 3. Carte du dépôt

[Consignes complètes](guides/agents/architecture.md).

## 4. Charte graphique

[Consignes complètes](guides/agents/interface.md).

## 5. Véhicules

[Consignes complètes](guides/agents/vehicules.md).

**Référence actuelle de la modélisation globale (extérieur, intérieur, étanchéité, moteur) : La Gouaille (`g1`)**, [attendus par domaine et consigne](tools/blender/prompts/vehicule-de-reference.md). Toute nouveauté qu'un véhicule apporte (méthode, clé, fonction, contrôle) s'ajoute à cette consigne et au guide du domaine, dans la même pull request.

## 6. Dégâts

[Consignes complètes](guides/agents/degats.md). La profondeur des chocs est limitée et le moteur reste rigide : lire « Enfoncement limité et moteur rigide » avant de toucher à la tôle, au moteur ou à un seuil de décrochage.

## 7. Textures, ciels, sons et arènes

[Consignes complètes](guides/agents/arenes.md).

## 8. Qualité graphique et performances

[Consignes complètes](guides/agents/performances.md).

## 9. Plateformes et exports

[Consignes complètes](guides/agents/plateformes.md).

## 10. Vérifier avant de rendre

[Consignes complètes](guides/agents/validation.md).

## 11. Code

- GDScript : types explicites, tabulations, commentaires et documentation (`##`) en français, comme le code existant.
- `docs/index.html` : style compact du fichier (une fonction par ligne longue, noms courts) ; garde les noms et les structures existants (`TYPES`, `VEH`, `MAT`, `QP`, `PLACE`…). Les commentaires y sont courts.
- Scripts Python : en-tête avec le rôle, l'usage et les sorties, comme `tools/*.py` ; dépendances : numpy, Pillow (et bpy pour Blender).
- Pas de nouvelle dépendance ni de nouveau service externe sans accord.
- Reste dans le périmètre demandé ; propose le reste en une ligne plutôt que de le faire.

## 12. Git et pull requests

- Une branche par sujet, une pull request par sujet, vers `main`.
- Messages de commit en français : `Domaine : ce qui change` (exemples : `Dégâts : …`, `Web : …`, `Bouseux (pk) : …`), puis le détail en liste. Pour un véhicule, cite les sources (photos, plan coté, cotes) et les écarts restants.
- Fusion de `main` : le même véhicule peut entrer en conflit dans `docs/veh/{std,xq}/<id>.dfv.gz` et ses .glb (section 5) et sur `blend_cars.py` (garde les deux côtés ; les ajouts propres à un véhicule passent par des clés de sa fiche).
- Pas de secret, de jeton ni d'adresse personnelle dans le dépôt.

## 13. Journal commun à tous les agents

Cette règle vaut pour tout agent intervenant sur le code (Codex, Claude Code, Gemini CLI, Cursor et autres).

- Avant toute modification de code, lis `log.md` à la racine et les entrées liées aux fichiers concernés. Vérifie leur état dans la branche de départ. Si le journal manque, crée-le en indiquant le point de départ vérifié.
- Dans **chaque commit qui modifie du code**, complète `log.md` dans le même commit. Ajoute une entrée datée avec l'agent, la branche, la révision de départ, le comportement antérieur, chaque fichier et fonction modifiés, le changement et sa raison, les effets attendus, les tests réellement effectués, leurs résultats et les limites restantes. Précise la portée web ou Godot. Le diff du commit conserve le code exact.
- Relie les corrections aux entrées précédentes. Conserve l'historique, y compris les essais annulés déjà consignés. En cas de fusion, garde les entrées des deux branches. Ne note jamais comme validé un test non exécuté.

## 14. Passation obligatoire entre agents (mémoire du projet)

[Consignes complètes](guides/agents/passation.md).

## Index de lecture par mission

En plus du parcours obligatoire, lire les guides correspondant aux domaines touchés :

- Structure du dépôt : [Architecture](guides/agents/architecture.md).
- Menus, HUD, charte : [Interface](guides/agents/interface.md).
- Véhicule 3D : [Véhicules](guides/agents/vehicules.md), [Véhicule de référence](tools/blender/prompts/vehicule-de-reference.md) (La Gouaille `g1` : attendus par domaine, nouveautés à reprendre), [Commun Blender](tools/blender/prompts/commun.md), [Modélisation](tools/blender/prompts/modelisation-vehicule.md), [Références](tools/blender/prompts/references-vehicules.md) et [Recouvrement](tools/blender/prompts/recouvrement-plan.md) pour voitures, 4x4, SUV et fourgons.
- Utilitaire : en plus, [Utilitaires](guides/agents/utilitaires.md).
- Old School (1960 à 1970) : en plus, [Old School](guides/oldschool.md).
- Matériaux véhicule : [Rendu véhicule](tools/blender/prompts/rendu-vehicule.md), [Véhicule de référence](tools/blender/prompts/vehicule-de-reference.md) (peinture et matières), [Commun Blender](tools/blender/prompts/commun.md) si Blender, [Véhicules](guides/agents/vehicules.md) si intégration/export.
- Pilotes (banque de personnages assis et en pied) : [Pilotes](guides/pilotes.md), [Commun Blender](tools/blender/prompts/commun.md).
- Dégâts : [Dégâts](guides/agents/degats.md) + [Performances](guides/agents/performances.md), guides de modélisation/export si géométrie ou pivots modifiés, [Véhicule de référence](tools/blender/prompts/vehicule-de-reference.md) pour la coque étanche et le moteur.
- Décors, arènes, textures, sons, ciels, animations : [Arènes](guides/agents/arenes.md) et modules de [PROMPTS.md](tools/blender/PROMPTS.md), dont [Nouvelle arène](tools/blender/prompts/nouvelle-arene.md) pour les créations.
- Rochers et pierres, toutes arènes : [Banque de roches](guides/roches.md) (modèles, pose, teinte et dépôt par carte).
- Herbes, fleurs et plantes, toutes arènes : [Banque d'herbes et semoir](guides/herbes.md) (catalogue, une ligne par zone dans `tools/herbes_plan.py`).
- Maisons, immeubles et bâtiments de ferme, toutes arènes : [Banque de bâtiments](guides/batiments.md) (catalogue, style par carte, pose, réglages, contrôles).
- Usine, base militaire, centrales (nucléaire, charbon) et commerces (station essence, restaurant rapide, magasins), toutes arènes : [Banque d'usine](guides/industrie.md) (catalogue, fumée, réglages par ambiance, pose, contrôles).
- Arbres et arbustes, toutes arènes : [Banque d'arbres et d'arbustes](guides/boisement.md) (modèles, pose, collision, teinte et dépôt par carte).
- Plan d'arène du propriétaire (fichier `poses_<arène>.json`), modification d'une arène ou nouvelle banque d'objets : [Éditeur de plan](guides/editeur.md) (format, données à régénérer, catalogue à compléter).
- Rendu, FPS, mémoire : [Performances](guides/agents/performances.md) et guide du système concerné.
- Exports : [Plateformes](guides/agents/plateformes.md).

Pour plusieurs domaines, lire l'union des guides pertinents. Les sections historiques numérotées pointent vers leur texte complet. Modifier la source des règles et le journal, ne pas dupliquer.
