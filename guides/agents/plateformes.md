# 9. Plateformes et exports

Lire pour les plateformes, les exports ou le déploiement.

## 9. Plateformes et exports

| Plateforme | Comment |
|---|---|
| Windows | préréglage « Windows » (x86_64, pck intégré) : `godot --headless --path . --export-release "Windows" build/win/DestructionFury.exe` |
| macOS (Intel et Apple Silicon) | préréglage « macOS » (universel, macOS 10.13+ / 11+) : `godot --headless --path . --export-release "macOS" build/mac/DestructionFury.zip`. Problème connu : écran noir sur certains Mac Intel, à tester avec `--rendering-driver opengl3`. |
| Linux | lancement direct de Godot ; pas de préréglage d'export pour l'instant |
| iPhone, iPad (navigateur) | jeu web `docs/` sur GitHub Pages, ou export Web de Godot |
| iPhone, iPad (application) | préréglage « iOS » : Godot écrit un projet Xcode, qui se compile et s'installe depuis un Mac (voir plus bas) |
| Android | abandonné (décembre 2026) |
| Web (Godot) | préréglage « Web » (sans threads), puis `python3 tools/web_pack.py <export> <sortie>` : moteur et données compressés et découpés en morceaux de moins de 32 Mo pour la page hébergée. Retire `assets/vehicles/xq/` de la copie exportée (sinon les données passent de ~58 à ~124 Mo). |

Il faut les modèles d'export de la même version de Godot (4.7.x). Les préréglages excluent déjà `tools/`, `reference/`, `docs/`, `*.zip`, `*.txt`, `*.md` et `evening_4k.jpg` (matière de nuages des outils). « iOS » et « Windows » excluent aussi `guides/` et `archive/` : leurs images de travail ajoutaient 134 Mo au jeu. « macOS » et « Web » ne les excluent pas encore. Celui du Web exclut en plus les images de xHigh et de PC (`*4k.jpg`, `*4k.webp`, `*_pc.webp`, `concrete2k.jpg`, `sable2k.jpg`).

Windows : le `.exe` unique pèse environ 665 Mo (554 Mo compressé). Pour un envoi limité en taille, passer `binary_format/embed_pck` à `false` le temps de l'export : le `.exe` et le `.pck` de même nom se posent dans le même dossier.

### Application iPhone et iPad

Il faut un Mac avec Xcode, Godot 4.7.x et ses modèles d'export. Un compte Apple gratuit suffit pour jouer sur son propre iPhone (application à réinstaller tous les 7 jours) ; TestFlight et l'App Store demandent le compte développeur payant.

1. Ouvrir le projet dans Godot, puis Projet > Exporter > iOS > Exporter le projet, dans un dossier hors du dépôt. En ligne de commande : `godot --headless --path . --export-release "iOS" <dossier>/DestructionFury.ipa`. Le projet Xcode est écrit à côté ; l'avertissement « .ipa can only be built on macOS » n'apparaît que sous Linux ou Windows et n'empêche rien.
2. Ouvrir `DestructionFury.xcodeproj` dans Xcode, onglet Signing & Capabilities : choisir son compte dans Team. Si l'identifiant `com.destructionfury.game` est déjà pris, en mettre un autre.
3. Brancher l'iPhone, activer Réglages > Confidentialité et sécurité > Mode développeur, le choisir en haut de Xcode, puis ▶.
4. Au premier lancement avec un compte gratuit : Réglages > Général > VPN et gestion de l'appareil > faire confiance au développeur.

#### Sans Mac, depuis un PC Windows

GitHub compile l'application sur un de ses Mac ([.github/workflows/iphone.yml](../../.github/workflows/iphone.yml)), puis Sideloadly la signe avec un compte Apple et l'installe par câble. Sideloadly est un logiciel tiers, sans lien avec Apple ni avec le projet : il demande l'identifiant et le mot de passe Apple, d'où l'intérêt d'un compte Apple secondaire.

1. Sur GitHub, onglet Actions > Application iPhone : ouvrir le dernier lancement réussi, télécharger « DestructionFury-ipa » en bas de page (compte GitHub nécessaire, fichier gardé 14 jours) et extraire `DestructionFury.ipa`. Nouveau lancement : bouton Run workflow, visible une fois le fichier sur `main`.
2. Sur le PC, installer iTunes et iCloud depuis le site d'Apple, pas depuis le Microsoft Store (liens sur [sideloadly.io](https://sideloadly.io/)), puis Sideloadly.
3. Brancher l'iPhone, le déverrouiller, accepter « Faire confiance à cet ordinateur ».
4. Dans Sideloadly : déposer `DestructionFury.ipa`, saisir le compte Apple, lancer l'installation.
5. Sur l'iPhone : Réglages > Confidentialité et sécurité > Mode développeur (l'iPhone redémarre), puis Réglages > Général > VPN et gestion de l'appareil > faire confiance au compte.

Compte gratuit : l'application s'arrête au bout de 7 jours, et trois applications au plus par appareil. Réinstaller par-dessus avec le même compte, sans la supprimer, pour garder la progression.

#### Réglages propres à l'application

- `application/app_store_team_id` vaut `0000000000` : Godot refuse d'exporter sans identifiant, et Xcode le remplace à l'étape 2. Ne jamais commiter le vrai (dépôt public).
- `scripts/core/phone.gd` (`Phone`) : échelle de l'écran, marges de sécurité, clavier. L'interface garde les tailles du jeu web (points) ; tout élément posé au bord de l'écran doit tenir compte de `Phone.margins()`. Paysage seulement.
- Qualité : Standard au premier lancement, xHigh comprise (contrairement au jeu web sur mobile) : l'application n'a pas la limite de mémoire de Safari. 3D à 2 pixels par point, sans résolution automatique, comme dans le navigateur au tactile.
- Contrôle sans iPhone : `tools/regression/iphone.gd`.
