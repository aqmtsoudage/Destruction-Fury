# 8. Qualité graphique et performances

Lire lorsqu'une tâche touche le rendu, la mémoire, les performances ou les préréglages graphiques.

## 8. Qualité graphique et performances

- Préréglages `Quality.PRESETS` (`scripts/core/quality.gd`) repris du web (`QP` / `QS`) : Low, Standard, High, xHigh. Matériaux : HQ à partir de High, XQ (modèles `xq/`, `docs/veh/xq/<id>.dfv.gz`) en xHigh.
- Low doit rester fluide sur une puce graphique intégrée : chaque nouvel effet se règle ou se coupe selon la qualité. Mesure les images par seconde avant et après sur un changement lourd.
- Web sur téléphone (`MOB` dans `docs/index.html`) : mémoire limitée, Safari iOS ferme la page au-delà (« Un problème récurrent est survenu »). Pas de modèles xHigh sur mobile, libère la mémoire entre les matchs.
- Web, ombre du soleil : deux cadres côte à côte dans une seule carte (`sun.shadow`, `SHF`, `sunShadow` dans `docs/index.html`). three r128 n'écarte jamais les `InstancedMesh` hors champ : pour un grand nombre d'exemplaires, découpe en zones avec leur propre `boundingSphere` et `frustumCulled=true` (comme l'herbe). Leurs ombres sont triées par l'accesseur `castShadow`.
- Poids des modèles : limites de triangles, de matières et d'objets par véhicule dans [Véhicules](vehicules.md).
- Web, voitures en lots (`Lot`, `lotUpd` dans `docs/index.html`) : les pièces d'une voiture sont recopiées dans un maillage par famille de rendu. Les pièces d'origine restent la référence (dégâts, habitacle, physique) sur la couche 1, que la caméra ne dessine pas. Une pièce abîmée, cachée ou arrachée sort de son lot et se dessine seule ; le lot est refait par tranches de 1,5 ms quand la voiture se calme. De loin, le lot passe sur une version allégée calculée au chargement.
  - Au plus 48 repères mobiles (`LOTN`) et 40 matières (`LOTM`) par voiture : au-delà, la pièce reste dessinée seule, sans défaut visible.
  - Une matière au shader particulier (transparente, physique, `onBeforeCompile` inconnu de `Lot.key`) se dessine seule : sans défaut, mais au prix d'un dessin. Un effet ajouté au shader commun des pièces (`chPatch`) est à reporter dans `lotCompile`.
  - Des sommets ou des triangles modifiés sans `needsUpdate` ne suivent pas : marquer l'attribut. Une pièce qui bouge à l'intérieur de son groupe est repérée seule et reçoit son propre repère (`LOTV`).
  - Après un changement sur les pièces, les dégâts ou les shaders de voiture : `node tools/regression/lots_web.js ids=<id>` compare l'image avec et sans lots à chaque stade de dégâts. Au plus quelques points isolés d'arrondi ; regarder les images écrites pour tout écart signalé.
  - Un lancer de rayon sur les pièces doit activer toutes les couches (`RC.layers.enableAll()`).
- Web, compteur caché : cinq appuis rapides sur le titre « Paramètres » affichent images par seconde, résolution de l'image, dessins et triangles (ombres comprises). C'est la mesure à relever sur un vrai téléphone.
