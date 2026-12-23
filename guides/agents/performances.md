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
- Godot, voitures en lots (`CarLot`, `scripts/vehicle/car_lot.gd`) : même but, autre moyen. Chaque pièce garde son nœud, seul son dessin est masqué (`RenderingServer.instance_set_visible`) ; un maillage commun reprend ses sommets avec son rang dans `UV2.y`, et le shader lit matrice, pli et matière dans un tableau. Rien n'est refait quand une pièce bouge, tombe ou s'éteint : seule sa case change.
  - Lots : pièces (64 au plus, `car_lot.gdshader`), pièces peintes (32, `car_paint.gdshader`), logements de phares vides (24, `car_socket_lot.gdshader`), pièces nées des chocs (réunies après 1,2 s de calme) et roues (`MultiMesh`). Au-delà, la pièce se dessine seule. Changer une limite : `KINDS` et la taille du tableau dans le shader.
  - Une matière que `CarLot._look` ne sait pas rendre (transparente, shader inconnu, texture propre) se dessine seule, sans défaut. Un effet ajouté à `car_part.gdshader` ou `car_socket.gdshader` se met dans le `.gdshaderinc` commun, lu aussi par le lot.
  - Un code qui décroche une pièce sans passer par `CarDamage._push` ou `_shadow_on` appelle `car.lot.poke()` (tout revoir) ou `car.lot.wake(nœud)` ; sinon elle est vue avec quelques images de retard. Changer son parent ou sa visibilité est repéré seul.
  - Seul l'éclat (`emission_energy_multiplier`) d'une matière déjà en place est relu à chaque image (stops, gyrophares). Pour changer autre chose en cours de partie, donner une nouvelle matière à la pièce.
  - Un nœud de pièce masqué le reste pour le moteur, pas pour les scripts : `visible` ne dit pas s'il est dessiné par le lot.
  - En vue cockpit et dans la vitrine du garage, les pièces se dessinent elles-mêmes.
  - Après un changement sur les pièces, les dégâts ou les shaders de voiture : `godot --path . res://tools/regression/lots.tscn -- ids=<id> q=1 mode=classic out=<dossier hors dépôt>` (avec affichage) compare l'image avec et sans lots, voiture neuve, feux vifs, sous le choc, abîmée puis épave.
- Godot, version de loin (`CarLod`, `scripts/vehicle/car_lod.gd`) : mêmes cases que le web (3 cm, puis 7 cm), données au moteur comme niveaux de détail du maillage. À utiliser pour tout maillage de voiture construit au chargement ; les modèles importés ont déjà les leurs.
- Résolution automatique : même règle dans les deux jeux (`adapt` dans `docs/index.html`, `RenderAdapt.step` dans Godot) ; un changement se fait des deux côtés. Coupée au tactile dans l'export Web de Godot.
- Compteur caché, Web et Godot : cinq appuis rapides sur le titre « Paramètres » affichent images par seconde, résolution de l'image, dessins et triangles (ombres comprises). C'est la mesure à relever sur un vrai téléphone ou un vrai PC.
