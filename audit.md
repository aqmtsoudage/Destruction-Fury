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

## Complément du 18 décembre 2026 · High et xHigh

Reprise sur [a19dd1e](https://github.com/aqmtsoudage/Destruction-Fury/commit/a19dd1e72383e4110a5129a91ecf9d790997b3b4) après la [PR 101](https://github.com/aqmtsoudage/Destruction-Fury/pull/101). Les résultats Godot acquis sur `020dae1` restent applicables aux scènes examinées. Aucun changement dans `scripts/`, `shaders/`, `assets/` ou `scenes/`. La version web utilise désormais les paquets DFV individuels. Les chronos web antérieurs à cette migration restent historiques.

### Départs Godot conservés

24 départs sur 24 atteignent le jeu actif avec huit véhicules. Godot 4.7 sans affichage, graine 4242 avant la génération des adversaires, accélération pendant 120 pas à 60 Hz après le décompte. Les valeurs sont des déplacements en mètres entre deux positions, High puis xHigh. La vitesse de simulation imposée ne mesure pas les FPS.

| Arène et véhicule | Classique | Fury | Nawak |
|---|---:|---:|---:|
| Stade, Comette 611, soleil | 20,50 / 20,50 | 20,48 / 20,49 | 22,55 / 22,56 |
| City, Land Croiseur 67, pluie de nuit | 18,85 / 18,85 | 18,85 / 18,85 | 19,41 / 19,41 |
| Casse auto, Cayenne Piment, soleil | 3,48 / 3,48 | 3,02 / 3,02 | 3,48 / 3,48 |
| Champ de maïs, Renaud D 21, pluie de jour | 13,04 / 13,04 | 13,04 / 13,04 | n. d. / 14,40 |

La valeur High du camion en Nawak n’a pas été conservée après interruption. En Nawak, les huit utilisations du lance-flammes injecté ont consommé l’objet et démarré le minuteur. Le faible déplacement à la Casse mérite un contrôle des obstacles au départ. Arène et véhicule changent ensemble, ce qui empêche d’en isoler la cause.

### Charge graphique Godot

Godot 4.7 Compatibility, OpenGL logiciel Mesa llvmpipe, 960 × 540. Une vue de poursuite par cas au départ, interface masquée. Les primitives comprennent les passes de rendu. La comparaison porte sur toute la scène.

| Scène | High | xHigh | Rapport | Appels de dessin High → xHigh |
|---|---:|---:|---:|---:|
| Stade, Classique | 1 595 716 | 3 065 017 | ×1,92 | 390 → 410 |
| City, Fury | 1 428 190 | 3 777 659 | ×2,65 | 479 → 497 |
| Casse auto, Nawak | 1 715 052 | 4 068 272 | ×2,37 | 421 → 439 |
| Champ de maïs, Fury | 1 535 575 | 2 776 544 | ×1,81 | 667 → 825 |

Le GLB du 4×4 passe de 29 188 à 208 008 triangles. Pour le point 4, mesurer d’abord les véhicules éloignés à caméra et adversaires identiques. Les deux préréglages utilisent la même branche de [sonde de reflets](scripts/core/reflections.gd#L37), hors voitures et particules. À City, les reflets des projecteurs blanchissent les côtés de la piste. Dans le champ, la caisse du camion se détache peu du sol sombre. Contrôler l’exposition sur GPU avant toute retouche de matériau.

### Défauts à traiter avant les interventions 4 à 6

- **Cockpit.** La vue intérieure masque la piste sur les quatre véhicules observés. Sur la Comette en High le défaut persiste après 12,16 m de déplacement.
- **Audio.** Stade, Nawak High, relancer avec `_replay()` une seconde après activation du lance-flammes. À 2,5 s restantes, [sound.gd](scripts/core/sound.gd#L315) tente de typer une référence libérée avant son contrôle de validité. 300 occurrences en 300 pas observés, zéro à cette ligne sans l’objet. Même le témoin signale des erreurs de suivi moteur aux lignes 418 et 423. Les deux relances atteignent le jeu actif. Contrôler le nettoyage à la sortie de scène.
- **Casse auto.** Les six départs signalent un accès à l’indice 5 sur une palette de cinq entrées dans [arena_decor.gd](scripts/arena/arena_decor.gd#L692). La construction des sièges s’interrompt. Vérifier les gradins après correction.

Le scénario `coin` de [damage_test.gd](tools/damage_test/damage_test.gd#L159) injecte trois impacts de 22 unités et rétablit les points de vie. Vue fixe avant et 24 pas après. Déformation du nez et détachement du pare-chocs sur la Comette, capot soulevé sur le SUV, cabine enfoncée sur le camion. Ce contrôle visuel ne valide ni l’équilibrage ni le protocole complet du point 6.

Sur City, le test Fury achevé sur `a19dd1e` montre le capot et le bélier relevés, les éléments avant projetés et le même cumul interne de dégâts (45,91) aux deux niveaux. Le premier essai interrompu sous charge ne démontre pas un plantage du jeu. L’import Godot initial a signalé deux textures avant leur prise en charge. Après import, aucune erreur de script dans les scènes ciblées de reprise.

![City, 4×4 avant et après le choc en High puis xHigh](guides/audit-101/city-fury.jpg)

**Isolation du cockpit sur la Comette.** Vue 3, 90 pas de physique en accélération après le départ, puis quatre images en rendu continu. L’obstruction persiste en mouvement. Dans un essai séparé en pause, masquer les doublures puis le verre intérieur et le kit cockpit laisse encore un obstacle devant la caméra. Masquer le modèle complet redonne la vue sur le terrain. Les roues restent visibles parce qu’elles sont séparées. Cette dernière image est un diagnostic. La pièce responsable reste à isoler, en contrôlant également l’interpolation entre caméra et véhicule.

![Comparaison des caméras à City et diagnostic au Stade](guides/audit-101/cockpit.jpg)

### Web après la PR 101

Chromium 131 et SwiftShader logiciel, 720 × 405, serveur HTTP local, Three.js r128 local et polices distantes neutralisées. Deux profils vierges, `bf_qset` initialisé avec `{"mat":2}` puis `{"mat":3}` pour laisser le jeu appliquer tous les curseurs High et xHigh. Stade, soleil, Comette 611. Un passage par niveau avec d’autres traitements en parallèle. Le menu est chronométré à la disparition de l’écran de chargement, avant instrumentation du rendu.

| Qualité | Menu prêt | Requêtes véhicules et cockpit | Fury | Nawak | Revanche Nawak |
|---|---:|---|---|---|---|
| High | 135,4 s | 31 réussies, dont 30 standard | 8 en jeu | 8 en jeu | 8 en jeu |
| xHigh | 123,7 s | 31 réussies, dont 30 xHigh | 8 en jeu | 8 en jeu | 8 en jeu |

Après le menu, clics programmés sur les commandes de jeu. Pour accélérer les transitions, le banc suspend les dessins Three.js en mode attractif et pendant le décompte. Le jeu effectue sa simulation et reprend le dessin en course. Contrôle de l’état `play`, de l’identifiant `rc`, de huit voitures, de l’accélération et du minuteur du lance-flammes en Nawak après injection de l’objet et activation via la commande tactile. Revanche déclenchée par le gestionnaire de `bAgain` sans attendre la fin d’une manche. Pas d’exception JavaScript relevée. Les chronos isolés ne classent pas les niveaux de qualité. Les cinq rappels d’animation par départ sont trop courts pour estimer les FPS.

**Écart entre moteurs.** [Car.build](docs/index.html#L1863) écarte explicitement le modèle DFV quand Fury est actif (`!F`). La carrosserie est alors générée par code, y compris en xHigh. [Godot](scripts/vehicle/car.gd#L262) charge d’abord le GLB puis ajoute l’équipement Fury. La condition web existait dans `020dae1`. Une retouche Blender seule ne suffirait donc pas à harmoniser les deux versions de Fury. Décider du rendu souhaité avant le point 5.

![Stade, même Comette en Fury et Nawak sur le web](guides/audit-101/web-modes.jpg)

### Suite proposée

Isoler l’obstacle en vue conducteur sur la Comette, puis contrôler le résultat sur le 4×4, le SUV et le camion. Traiter séparément le son et les sièges. Avant les points 4 à 6, comparer sur GPU physique des scènes stables avec plusieurs passages. Restent hors validation les FPS matériels, Safari iOS et Mac Intel réels, le rendu Godot Mobile, le multijoueur, une manche entière, les transitions de qualité en cours de session et les autres arènes web.
