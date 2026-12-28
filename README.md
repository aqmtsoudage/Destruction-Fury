# Destruction-Fury
Destruction Fury ! — destruction derby 3D arcade sous Godot 4.7 (PC : Windows, Linux ; Mac : macOS Intel et Apple Silicon ; Android abandonné). 58 véhicules déformables, 12 arènes, modes Classique, Fury et Nawak, IA, multijoueur, réglages graphiques Low à xHigh.

## Reprendre le travail avec Claude, Codex ou un autre agent

Lire d'abord [AGENTS.md](AGENTS.md) (règles communes et index des guides), [Passation](guides/agents/passation.md) puis [log.md](log.md). Pour Blender, ouvrir [l'index des prompts](tools/blender/PROMPTS.md) et les modules correspondant à la mission. Référence de modélisation des véhicules : La Gouaille (`g1`), [consigne et attendus](tools/blender/prompts/vehicule-de-reference.md). Le dépôt est la mémoire partagée ; vérifier `main`, la branche et les PR avant une nouvelle mission. Toutes les décisions durables, modifications, validations et étapes de reprise doivent y être consignées.

## Lancer le jeu

Ouvrir `project.godot` avec Godot 4.7 (GDScript, rendu Mobile), puis F5. Les 8 étapes du plan de portage (`Destruction Fury - portage Godot.txt`) sont faites.

Le jeu web d'origine et ses fichiers (textures, sons, véhicules) sont dans `Destruction Fury ! (1).zip`. Les scripts Blender qui ont fabriqué les textures et les véhicules sont dans `tools/blender/` (voir son README).

## Étape 8 : multijoueur

- Menu **Multijoueur** : un joueur clique sur **Héberger une partie** et donne l'adresse IP affichée ; les autres l'entrent et cliquent sur **Rejoindre**. L'hôte choisit le mode, l'arène et le nombre de bots, puis lance la partie. Chacun garde son véhicule (Jouer) et son look (Garage).
- Réseau de Godot (ENet), port **UDP 7777**. Sur le même réseau (box, wifi), il suffit d'autoriser le jeu dans le pare-feu de l'ordinateur qui héberge. Par Internet, l'hôte doit ouvrir ce port sur sa box.
- Comme dans le jeu web, chaque ordinateur calcule sa voiture et envoie son état 20 fois par seconde ; l'hôte calcule aussi les bots. Les dégâts reçus s'affichent chez tout le monde (tôle, pièces, pneus, roues, feu). Un joueur qui part : sa voiture est HS.
- Code : `scripts/core/net.gd` (autoload `Net`), `Car.net_state` / `net_receive` / `_net_follow`, `Main._spawn_net`, écran `MainMenu._mp`.
- Corrections : les adversaires restaient immobiles en Classique et en Fury depuis l'étape 5 (IA créée seulement en Nawak, et aussi pour le joueur) ; la météo faisait recalculer le ciel à chaque image (ralentissement sur puce graphique intégrée).
- Dégâts réalistes (déformations calculées par la carte graphique, `shaders/car_dent.gdshaderinc`) : bosses nettes à contour irrégulier avec plis en V et petits creux autour du choc (carrosserie découpée plus finement selon la qualité, `scripts/vehicle/body_mesh.gd`), avant et arrière qui se tassent et se plissent, puis butent devant un bloc moteur et des longerons rigides, flancs enfoncés de 20 cm au plus, toit écrasé et affaissé, caisse vrillée, châssis qui fléchit et roues qui prennent du carrossage ; rayures, éclats (apprêt puis métal nu, surtout sur les arêtes des plis), rouille, suie et boue (`assets/textures/damage/`, `tools/gen_car_damage.py` pour les masques, `tools/gen_car_crumple.py` pour la tôle froissée) ; vitres en toile d'araignée ou qui éclatent ; phares fêlés, pendants puis arrachés (logement vide) ; pièces qui pendent, raclent le sol puis tombent, ou arrachées d'un coup par un choc violent près d'elles (portes, ailes, capot, coffre, pare-chocs, rétroviseurs, échappement, roues), projetées dans le sens du choc ; capot qui bat au vent ; pneus qui éclatent et quittent la jante.
- Véhicules moins « jeu vidéo » (rendu Compatibilité : navigateur, téléphone, où il n'y a ni sonde de reflets ni reflets du ciel) : faux reflets du ciel et des nuages sur la peinture, les vitres, les chromes et les jantes (`shaders/car_env.gdshaderinc`, lit le cube des reflets de `Reflections` ; `car_paint`, `car_glass`, `car_part`, `car_metal`), peinture un peu moins exposée (le capot ne vire plus au crème), jantes à vrais trous avec disque de frein strié et étrier visibles derrière (`WheelMesh`), phares éteints de jour (cannelures du verre et réflecteur visibles).

## Étape 7 : finitions

- **Paramètres** : préréglages Low / Standard / High / xHigh / PC (ordinateur seulement : xHigh avec les textures les plus fines) et curseurs (résolution, ombres, reflets, public, décors, particules, éclairages, textures, vue éloignée, durée des pièces arrachées au sol). Les réglages marqués * s'appliquent au match suivant. Version web : 21 réglages, chacun avec une courte explication ; ceux marqués ↻ demandent un rechargement.
- **Jour / Nuit** et **Météo** (Auto, Soleil, Couvert, Pluie, Orage, Brouillard) au choix au Stade, à la Clairière et au Parking. La pluie mouille la piste (flaques, moins d'adhérence).
- Les autres arènes ont une seule lumière : coucher de soleil au Skatepark, crépuscule après l'averse en City, nuit au crépuscule à la Casse auto, jour au soleil rasant au Champ de maïs, fin d'après-midi au grand soleil à Pacific Fury, crépuscule au Réveil du Volcan (réveil en quatre phases pendant le match : sol qui s'effondre dans la lave dès 30 s, puis, à 50 s, éruptions et bombes de lave qui tombent au hasard sur la carte). Le Dôme, couvert, n'a pas de météo.
- Une promenade dans les bois : heure et météo au choix. De jour, la partie commence dans l'après-midi et glisse vers le soir en quatre minutes, à tous les niveaux graphiques.
- **Sons** : moteurs, chocs, vitres, pneus, public, pluie, tonnerre, objets Nawak et musique. Sons et musique se coupent dans les Paramètres ou dans la pause.
- Les fichiers de `assets/sounds/sfx/` et `assets/sounds/music.ogg` sont fabriqués à partir du code audio du jeu web : `node tools/sounds/render_sounds.js`.
