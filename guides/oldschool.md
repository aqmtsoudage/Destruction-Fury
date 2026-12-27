# Old School · catégorie et méthode

Sportives et grandes automobiles de 1960 à 1970. Groupe du catalogue, distinct de Classics. Pilote : [La Féline (`o1`)](o1.md), exemple de forme et d'intégration pour la catégorie. Pour une voiture nouvelle ou refaite, le niveau et la méthode de modélisation sont ceux de La Gouaille (`g1`) : [attendus par domaine](../tools/blender/prompts/vehicule-de-reference.md#2-attendus-par-domaine), extérieur, intérieur, étanchéité et moteur.

## Catalogue et famille physique

- `oldschool` n'existe que dans `CATS` (web) et `Shop.CATS` (Godot), après Classics. Ne jamais l'écrire dans `cat` : une Old School garde `cat:'car'`.
- Ambiance de l'habitacle : celle de Classics, par `ckFam` (web) et `CarCockpit.family` (Godot), qui lisent la liste du catalogue. Rien à ajouter par véhicule.
- Ordre affiché : masse à vide réelle, du plus léger au plus lourd.
- Alaska n'admet que les transmissions intégrales, Pacific Fury y ajoute les 4x4 : aucune des huit voitures prévues n'y entre. La règle s'applique seule d'après `drive` ; l'onglet Old School y reste estompé.
- Le menu a sept onglets, sur deux rangées sous 560 px de large. Un huitième demande de revoir `#menu .tabs` et `_veh`.

## Liste de travail

Rien n'entre dans `CATS`, `TYPES`, `REAL` ou les index avant l'intégration complète. Identifiants proposés : vérifier qu'ils sont libres dans `main` et sur les branches ouvertes.

| ID | Modèle | Profil voulu | Contrepartie attendue | État |
|---|---|---|---|---|
| `o1` | Jaguar Type E 3.8 | [La Féline](o1.md) : vitesse, élégance | nez vulnérable, arrière mobile, garde au sol | intégré |
| `o2` | Alpine A110 1600 S | [La Flèche](o2.md) : agilité | très légère, peu protégée | intégré |
| `o3` | Porsche 911 S 2.0 | [La Précieuse](o3.md) : vivacité, motricité arrière | décroche au lever de pied, peu protégée | intégré |
| `o4` | Ferrari 250 GT Lusso | [La Diva](o4.md) : vitesse, reprises | fragile, peu de couple à bas régime | intégré |
| `o5` | Mercedes 280 SL | [La Riviera](o5.md) : équilibre, masse, blindage | aucun point dominant, freinage plus long, vire moins | intégré |
| `o6` | Aston Martin DB5 | [Le Gentleman](o6.md) : couple, stabilité | lourde, tourne large | intégré |
| `o7` | Ford Mustang GT Fastback | [La Sauvage](o7.md) : couple, inertie | motricité, freinage, train avant chargé | intégré |
| `o8` | Citroën DS 21 Pallas | [La Déesse](o8.md) : traction, confort | la moins puissante, élargit à pleins gaz | intégré |

Aucun modèle ne cumule masse, vitesse et blindage. Le caractère vient des données réelles (`wf`, `eng:'r'`, `drive`, `ch`, `nm`), jamais d'un couple calculé retouché : voir [Conduite](agents/vehicules.md).

## Raccorder une voiture

1. **Verrouiller la version** : année, phase, carrosserie, côté du volant, moteur. Lister ce qui la distingue des versions voisines avant de regarder une photo.
2. **Chiffres** : les années 1960 donnent souvent des puissances **brutes** (SAE, bhp gross). Écrire dans `ch` et `nm` une valeur nette, la dire estimée, garder la valeur brute et sa source dans la fiche. Masse et répartition : essai de presse d'époque de préférence.
3. **Plan** : dessin coté d'usine d'abord (catalogue, manuel). Comparer chaque vue aux cotes et les vues entre elles : un plan récent peut contredire l'usine. S'il manque une vue, la recouper par une photo calée et déclarer l'IoU non certifiable.
4. **Photos** : résoudre l'appareil sur les roues **et** le sommet du toit. Sur les seules roues, la distance de l'arrière d'`o1` était fausse de 25 %.
5. **Tôle nue d'abord**, en gris : champ continu, zébrures `ONLY=body`, quatre vues, courbes intérieures. Aucune matière avant. Vérifier aussi les surfaces cachées sous le hayon et le tablier : elles se voient de profil.
6. **Pièces dans des cavités** : phares, feux, bouche et plaque percés dans la tôle ; chromes séparés, tendus d'une seule pièce. Contours de vitres denses et lissés, bord extérieur sur le trait du plan.
7. **Fiche `SPEC0`** : `glassx`, `lampx`, `partmap`, `interieur`, `intv=1` si le modèle tient dans les limites, `verres` pour un carénage transparent. `GAME`, `RK`, `EXH`, `rim_<id>` et son relief `rimp`. Coque étanche, ouvrants tracés et moteur du modèle, d'après `g1` : `tient`, `mur`, `tab`, `lat`, `capot`, `gate` ([nouveautés à reprendre](../tools/blender/prompts/vehicule-de-reference.md#9-nouveautés-à-reprendre)). Un moteur à l'arrière (`o2`, `o3`) reste dans son compartiment (`trunkin`, `engar`).
8. **Export et paquets** : [checklist](agents/vehicules.md), étapes 1 à 6. 50 000 et 150 000 triangles, 25 matières, 55 maillages, `WHEELCLASH` 0.
9. **Inscription** : `TYPES`, `VNAME`, `SIL`, `ENGP`, `FLUSH`, `CATS` dans `docs/index.html` ; `NAMES`, `REAL`, `Shop.CATS`, `silhouettes.gd`, `ENGP` de `sound.gd`, `FLUSH` de `car_damage.gd` ; `DEFAULT_IDS` de `tools/dfv_package.py` ; jante (`jante.py`), fiche et vignette (`fiches.py`, `gen_fiches.gd`). Caisse basse : clé `ub` pour cacher la mécanique commune.
10. **Essais** : `drive_web.js` puis `drive.tscn`, `cockpit_fit`, `cockpit_match`, `fury_kits`, `lots_web.js`, `etancheite_web.js` pour un modèle à coque, six chocs sur les deux jeux, une partie par mode et par qualité.
