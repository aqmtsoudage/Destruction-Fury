# 9. Plateformes et exports

Lire pour les plateformes, les exports ou le déploiement.

## 9. Plateformes et exports

| Plateforme | Comment |
|---|---|
| Windows | préréglage « Windows » (x86_64, pck intégré) : `godot --headless --path . --export-release "Windows" build/win/DestructionFury.exe` |
| macOS (Intel et Apple Silicon) | préréglage « macOS » (universel, macOS 10.13+ / 11+) : `godot --headless --path . --export-release "macOS" build/mac/DestructionFury.zip`. Problème connu : écran noir sur certains Mac Intel, à tester avec `--rendering-driver opengl3`. |
| Linux | lancement direct de Godot ; pas de préréglage d'export pour l'instant |
| iPhone, iPad | par le navigateur : jeu web `docs/` sur GitHub Pages, ou export Web de Godot. Pas d'application native. |
| Android | abandonné (décembre 2026) |
| Web (Godot) | préréglage « Web » (sans threads), puis `python3 tools/web_pack.py <export> <sortie>` : moteur et données compressés et découpés en morceaux de moins de 32 Mo pour la page hébergée. Retire `assets/vehicles/xq/` de la copie exportée (sinon les données passent de ~58 à ~124 Mo). |

Il faut les modèles d'export de la même version de Godot (4.7.x). Les préréglages excluent déjà `tools/`, `reference/`, `docs/`, `*.zip`, `*.txt`, `*.md` et `evening_4k.jpg` (matière de nuages des outils). Celui du Web exclut en plus les images de xHigh et de PC (`*4k.jpg`, `*4k.webp`, `*_pc.webp`, `concrete2k.jpg`, `sable2k.jpg`).
