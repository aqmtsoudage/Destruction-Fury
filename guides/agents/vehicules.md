# 5. Véhicules

Lire obligatoirement pour toute intervention sur la géométrie, les données, les groupes exportés ou les modèles de véhicules. Les références aux sections numérotées pointent vers l'index d'AGENTS.md.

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
3. Paquets : `IDS=<id> DF_VEH=docs/veh/std python3 tools/blender/pack_veh.py` (export Standard), puis `DF_VEH=docs/veh/xq` avec le dossier d’export XQ correspondant. Chaque qualité contient `<id>.dfv.gz` et un petit `index.json` ; conserver les autres paquets à l’identique. Préciser `DF_VEXP` si nécessaire.
4. Godot : `IDS=<id> python3 tools/dfv_to_glb.py docs/veh/std assets/vehicles docs/tex` (modèle et `vehicles_meta.gd` mis à jour en conservant les autres entrées) ; pour xHigh, convertis avec `IDS=<id>`, `docs/veh/xq` et un dossier temporaire, puis copie seulement le .glb correspondant dans `assets/vehicles/xq/`. Ne retouche jamais un .glb ou `vehicles_meta.gd` à la main.
5. Mets à jour les cotes partout : `GAME` de blend_cars.py, `REAL` (Godot), `TYPES` (web), silhouettes.

**Refaire ou ajouter un véhicule** : bloc commun puis module « Modélisation d'un véhicule (copie d'un modèle réel) » de `tools/blender/PROMPTS.md`, puis module « Recouvrement du plan coté » pour les voitures, 4x4 et SUV. Références réussies citées dans le module (Golf IV R32, Volvo 240, Land Cruiser 76, Wrangler, Urus, 911 « Fusée », X5 M).
Pour un nouvel identifiant, ajoute-le aussi à `CATS`, `VNAME` / `NAMES`, `SIL`, `silhouettes.gd` et `ENGP`.

**Travail en parallèle** : plusieurs agents retouchent souvent des véhicules différents en même temps. À la fusion de `main`, conserve les paquets des autres véhicules, réexporte uniquement ton identifiant dans les deux qualités et régénère uniquement ses .glb. Vérifie qu'aucun autre véhicule n'a changé.
