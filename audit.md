# Destruction Fury ! — Audit du lancement, du rendu et des performances

18 décembre 2026 · [Révision testée d77bac1](https://github.com/aqmtsoudage/Destruction-Fury/commit/d77bac1cbed722946f8b71e70be6fa319f72332e)

**Décision proposée.** Commencer par les erreurs de shaders, le chargement et les artefacts du sol. Les autres arènes et modes peuvent être testés progressivement. Avant de modifier les véhicules, les matériaux ou les dégâts, conserver une référence visuelle et chronométrée du cas concerné.

## Périmètre et méthode

Partie Classique dans le Stade, véhicule du joueur et sept adversaires. Essais sur une copie du dépôt, sans changement du jeu.

- **Godot 4.7 stable** sous Linux, fenêtre de 960 × 540, OpenGL Compatibility avec Mesa llvmpipe, son désactivé. Après import, un script externe a chargé la scène principale, attendu le préchauffage du profil puis déclenché le signal de départ du menu. La saisie du profil et les choix manuels ont été contournés. Accélération au clavier après le décompte.
- **Web** sous Chromium avec SwiftShader. Le HTML publié sur GitHub Pages et celui du dépôt avaient la même empreinte SHA-256. Les essais utilisaient les fichiers locaux, Three.js r128 et des polices locales. Format mobile simulé de 844 × 390 avec `?mob=1`, canevas de 506 px de large en Low, clics automatisés et accélération au clavier. Les commandes tactiles restent à tester.
- **Limites** — rendu logiciel sans GPU matériel, un passage par configuration, météo et adversaires non figés. Une partie du démarrage Low a coïncidé avec Chromium. Le second passage a pu profiter des caches. Ces chiffres ne prédisent ni les performances du Mac Intel ni celles d’un iPhone. Ils ne permettent pas d’attribuer l’écart à un seul réglage.

## Mesures

| Configuration | Étape du menu | Cadence moyenne | Échantillon | Appels de dessin par image |
|---|---:|---:|---:|---:|
| Web Low simulé | 99,6 s | ≈ 3,30 i/s | 41 rappels en 12,4 s | 392 |
| Godot Low | 121,7 s | 6,42 i/s | 78 images en 12,1 s | 336 |
| Godot Standard | 180,3 s | 0,28 i/s | 24 images en 87,2 s | 414 |
| Web Standard, 960 × 540 | Délai de contrôle dépassé | — | — | — |

Le temps web correspond à la détection du menu après disparition du chargement. Godot mesure la fin du préchauffage du menu depuis le démarrage du moteur, hors import et avant la fin du fondu. Le contrôle Standard web a expiré après 75 s d’attente supplémentaire après une première capture, pendant l’import Godot. Il faut relancer ce test seul avant de conclure à un blocage.

- **Godot** — Le 95e centile du temps par image atteint 182 ms en Low et 4 012 ms en Standard. Le relevé Low inclut une collision, un moteur en feu et l’élimination du joueur après un choc affiché à 98 km/h. En Standard, la voiture roule encore à la fin de la mesure. La capture indique 67 km/h.
- **Web** — Le bouton d’entrée devient disponible vers 96,6 s. En course, le compteur atteint 38 km/h. La simulation avance de 1,01 s en 12,4 s réelles. La cadence compte les rappels `requestAnimationFrame`. La [boucle web](docs/index.html#L3747-L3750) plafonne le temps écoulé et le nombre de pas physiques par image. Mesurer séparément le temps simulé et le temps réel avant toute intervention sur la physique.
- **Téléchargements séparés** — GitHub Pages a répondu HTTP 200 pour `cars.json` (14,23 Mo, 5,0 s) et `cockpit.glb` (1,08 Mo, 3,9 s). Ces requêtes ponctuelles ne mesurent pas le démarrage complet en ligne.

## Diagnostic

### 1. Saturation des paramètres de shaders sous OpenGL

Le pilote annonce une limite de 4 096 emplacements. Le journal relève 192 erreurs « Too many instances using shader instance variables » en Low et 231 en Standard. Elles apparaissent dès la préparation des véhicules du menu. Les deux parties ont néanmoins démarré.

En Low, 186 traces passent par [CarCockpit._fit](scripts/vehicle/car_cockpit.gd#L488-L513), appelé depuis [la préparation des déformations](scripts/vehicle/car_damage.gd#L842). Cette fonction instancie le modèle pour mesurer les vitres et le toit, puis conserve le résultat par modèle. La trace désigne un point d’investigation. Elle ne prouve pas que le cockpit est seul responsable de la saturation.

### 2. Deux chargements coûteux

Le [préchargement web](docs/index.html#L3782-L3805) prépare les 30 modèles en Classique et en Fury avant d’activer l’entrée. Godot crée une scène de démonstration puis reconstruit l’arène et les véhicules au départ. [Warmup.run](scripts/core/warmup.gd) prépare plusieurs vues, éclairages et effets. L’indication « Chargement des textures » reste affichée pendant ces opérations.

### 3. Rendu et interface

- Des rangées de taches noires traversent le sol en Standard au décompte et en mouvement. Elles ne sont pas visibles sur la capture Low. Tester les ombres, le matériau du sol et le pilote séparément, à caméra et météo fixes.
- Les projecteurs présentent de grands halos. Le « GO ! » masque une partie du véhicule. Les contours et les textures lointaines perdent en netteté en Low.
- En paysage web 844 × 390, les tuiles Multijoueur et Paramètres sont partiellement hors champ à l’ouverture. Vérifier le défilement au doigt.
- Godot signale une erreur de focus au premier écran pilote. Contrôler [la mise au point différée du champ](scripts/ui/main_menu.gd#L1533). Les erreurs initiales de préchargement de deux textures ont disparu après import.

### 4. Géométrie des véhicules

| Mesure sur les GLB | Standard | xHigh |
|---|---:|---:|
| Fichiers | 30 | 30 |
| Triangles moyens par fichier | 44 569 | 207 877 |
| Maximum | 97 741 | 363 335 |
| Poids cumulé | 57,2 Mo | 204,1 Mo |
| Paquet web correspondant | 14,2 Mo | 54,4 Mo |

Ces valeurs décrivent les fichiers sources. La caméra, le découpage des panneaux et les passes de rendu modifient le coût réel par image.

### Points fonctionnels à traiter séparément

- La [version publique](docs/index.html#L564) active `ADMIN=true`. La boutique considère les équipements comme acquis et la progression normale est contournée. Confirmer l’intention avant de changer ce mode de test.
- Le [salon web](docs/index.html#L3393-L3405) dépend de `window.claude.use('room')`. Sans ce service, les boutons sont désactivés. Le nom du Champ de maïs manque à l’index 8 de `ARNAMES`. Ces deux comportements ont été reproduits sur le code isolé du salon. Aucune partie réseau réelle n’a été validée.

## Plan des six interventions

| Ordre | Travail | Contrôle avant et après |
|---|---|---|
| 1 | Isoler la saturation des shaders Godot | Stade, mêmes véhicules, 1 puis 8 voitures, Low et Standard. Compter les erreurs et vérifier peinture, vitres, cockpit et déformations. |
| 2 | Réduire les attentes web et Godot | Mesurer séparément premier menu, première course et revanche, à froid puis à chaud. Surveiller les saccades au premier choc. |
| 3 | Supprimer les marques au sol | Refaire la même vue du Stade en ne changeant qu’un réglage à la fois. Contrôler jour, nuit et pluie sur une seconde arène. |
| 4 | Optimiser les modèles et les niveaux de détail | Mesurer les appels de dessin et les transitions de distance sur une compacte, un 4×4 et un camion. Vérifier les silhouettes et les roues sur les deux moteurs. |
| 5 | Améliorer les matériaux Blender | Comparer un véhicule témoin sous éclairage identique dans Blender, Godot et le web. Vérifier peinture, verre, pneus et coût mémoire avant généralisation. |
| 6 | Affiner les dégâts | Utiliser [les tests du dépôt](tools/damage_test/) avec les mêmes chocs sur ht, cy et jp en Low et xHigh. Vérifier la déformation et les performances sans modifier l’équilibrage. |

Avant diffusion générale, compléter la couverture des sept autres arènes, de Fury et Nawak, de High et xHigh, du multijoueur, du rendu Mobile de Godot et des appareils réels. Refaire les mesures sur le matériel cible avec une scène reproductible et plusieurs passages. Suivre [les consignes du projet](AGENTS.md) pour les branches, les tests et la parité entre versions.
