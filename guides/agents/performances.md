# 8. Qualité graphique et performances

Lire lorsqu'une tâche touche le rendu, la mémoire, les performances ou les préréglages graphiques.

## 8. Qualité graphique et performances

- Préréglages `Quality.PRESETS` (`scripts/core/quality.gd`) repris du web (`QP` / `QS`) : Low, Standard, High, xHigh. Matériaux : HQ à partir de High, XQ (modèles `xq/`, `docs/veh/xq/<id>.dfv.gz`) en xHigh.
- Low doit rester fluide sur une puce graphique intégrée : chaque nouvel effet se règle ou se coupe selon la qualité. Mesure les images par seconde avant et après sur un changement lourd.
- Web sur téléphone (`MOB` dans `docs/index.html`) : mémoire limitée, Safari iOS ferme la page au-delà (« Un problème récurrent est survenu »). Pas de modèles xHigh sur mobile, libère la mémoire entre les matchs.
- Web, ombre du soleil : deux cadres côte à côte dans une seule carte (`sun.shadow`, `SHF`, `sunShadow` dans `docs/index.html`). three r128 n'écarte jamais les `InstancedMesh` hors champ : pour un grand nombre d'exemplaires, découpe en zones avec leur propre `boundingSphere` et `frustumCulled=true` (comme l'herbe). Leurs ombres sont triées par l'accesseur `castShadow`.
