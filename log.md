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
