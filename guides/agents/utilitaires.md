# Utilitaires

Compléments à [Véhicules](vehicules.md) pour la catégorie Utilitaires. Pilote de la catégorie : [Le Facteur (`u1`)](../u1.md). Pour un utilitaire nouveau ou refait, le niveau et la méthode de modélisation sont ceux de La Gouaille (`g1`) : [attendus par domaine](../../tools/blender/prompts/vehicule-de-reference.md#2-attendus-par-domaine).

## Catalogue et famille physique

- `util` n'est qu'un groupe du catalogue : `CATS` (web) et `Shop.CATS` (Godot). Ne jamais l'écrire dans `cat`.
- `cat` choisit la physique et l'habillage. `truck` donne un châssis de poids lourd, des kits larges et des effets de camion ; `x4` et `suv` ont leurs livrées et leur mécanique visible. Un fourgon à quatre roues simples prend `cat:'car'`, `shape:'wagon'` et aucun `dual`. Une famille différente demande de relire les branches `cat` et `shape` des deux jeux.
- Ordre affiché : masse à vide réelle, du plus léger au plus lourd, jamais la puissance.
- Aucun bonus de catégorie : l'avantage d'un véhicule vient de sa masse, de sa transmission et de ses réglages propres.

## Liste de travail

Rien n'entre dans `CATS`, `TYPES`, `REAL` ou les index avant l'intégration complète du véhicule. Vérifier l'ID libre dans `main` et sur les branches ouvertes au moment de commencer.

| ID | Modèle | Surnom | Profil | État |
|---|---|---|---|---|
| `u1` | Kangoo | Le Facteur | agilité | intégré |
| `u2` | Berlingo | [Le Bricoleur](../u2.md) | polyvalence | intégré |
| `u3` | Transporter T3 | [Le Combi](../u3.md) | propulsion arrière | intégré |
| `u4` | Trafic | [Le Chantier](../u4.md) | couple et équilibre | intégré |
| `u5` | Sprinter | [Le Colosse](../u5.md) | poussée et inertie | intégré |
| `u6` | Ducato | [Le Déménageur](../u6.md) | stabilité et volume | intégré |
| `u7` | Vandura | [L'Américain](../u7.md) | couple V8 | intégré |
| `u8` | SuperVan 3 | [Le Furieux](../u8.md) | vitesse, faible protection | intégré |

## Calibrage

Chaque véhicule a au moins un avantage et un désavantage mesurables ; masse, vitesse et blindage ne se cumulent pas. Le couple ne se règle plus à la main : il découle des chiffres réels ([Conduite](vehicules.md)). Mesures du 23 décembre 2026, sol plat, distances à l'échelle du jeu :

| Mesure | `u1` | `u2` | `u3` | `u4` | `u5` | `u6` | `u7` | `u8` | `g1` | `p9` | `pk` | `ct` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Transmission | trac. | trac. | prop. | trac. | prop. | trac. | prop. | prop. | trac. | trac. | 4x4 | 6x4 |
| 0-30 km/h (s) | 1,42 | 1,33 | 0,81 | 1,32 | 1,08 | 1,45 | 1,13 | 0,74 | 1,29 | 1,31 | 0,73 | 1,12 |
| 0-50 km/h (s) | 2,35 | 2,38 | 1,70 | 2,35 | 1,89 | 2,56 | 1,88 | 1,28 | 2,17 | 2,18 | 1,68 | 2,38 |
| 0-50 km/h dans la boue (s) | 3,88 | 3,90 | 2,88 | 3,89 | 4,03 | 4,18 | 4,26 | 3,78 | 3,61 | 3,63 | 2,07 | 3,24 |
| 0-25 km/h en marche arrière (s) | 0,59 | 0,63 | 1,25 | 0,63 | 1,38 | 0,62 | 1,51 | 0,98 | 0,68 | 0,72 | 0,58 | 1,21 |
| Arrêt depuis 50 km/h (m) | 4,8 | 4,9 | 5,2 | 5,4 | 5,9 | 5,6 | 5,6 | 4,7 | 4,9 | 4,9 | 5,5 | 6,8 |
| Cap pris sur terre, 40 km/h, plein gaz, 1,5 s (°) | 74 | 63 | 94 | 63 | 89 | 58 | 98 | 110 | 67 | 64 | 76 | 61 |
| Dérive dans ce virage (°) | 3 | 2 | 12 | 2 | 16 | 2 | 17 | 17 | 1 | 2 | 4 | 3 |
| Note Blindage (sur 100) | 34 | 40 | 43 | 53 | 69 | 63 | 59 | 24 | 25 | 27 | 63 | 90 |

`node tools/regression/drive_web.js ids=u1,u2,u3,u4,u5,u6,u7,u8,g1,p9,pk,ct` ; Godot redonne les mêmes valeurs (`drive.tscn`). Les rayons de braquage et les chocs de face mesurés avant cette conduite sont dans la révision `46d5f01` et dans les fiches ; ils n'ont pas été rejoués.

## Checklist d'un utilitaire

1. Verrouiller la version : longueur, hauteur, portes, vitrage, moteur, année. Masse **à vide**, pas le PTAC ; un tableau constructeur donne souvent PTAC et charge utile, la différence suffit.
2. Plan coté : comparer son empattement et sa largeur vue par vue aux cotes officielles avant tout recouvrement. Une vue peut être dessinée plus étroite que les autres.
3. Tôle : `hit` part de loin et dépasse la surface sur un champ raide ; lancer les rayons depuis la boîte de la caisse (`U1Ray`). Panneaux emboutis, rail et baguettes suivent la tôle.
4. Fiche `SPEC0` : `glassx` pour toutes les vitres, sinon elles ne se brisent pas ; `lampx`, `partmap` ; `checkw_extra` avec boucliers, bas de caisse et garnitures, sinon `WHEELCLASH` ne teste que la caisse.
   Fourgon sans vitres arrière : déclarer aussi `vol` (volumes de la cabine et du chargement), sinon les boîtes de choc s'arrêtent à la cabine.
5. Portes arrière et hayon font partie de la caisse, comme sur les autres véhicules à hayon : ils se déforment, ils ne s'arrachent pas. Exception : la clé `gate` de la fiche (`u8`) découpe un hayon vertical d'une pièce, articulé en haut et arrachable dans les deux jeux ; il faut alors modéliser ce qu'il découvre et couper la livrée à son contour. La clé `pan` (`u4`, `u5`) trace sur leurs joints une porte coulissante et deux battants, arrachables dans les deux jeux ; elle demande des doublures (`din`) et une soute (`bay`). La clé `intv` montre l'habitacle par les vitres dès Standard. Portes avant, capot, boucliers, optiques et rétroviseurs s'arrachent.
6. Centre de gravité : garder le rapport hauteur du centre / hauteur totale des voitures du catalogue (0,45 environ), un fourgon vide un peu moins (0,40).
7. Motricité : donner la répartition de poids réelle à vide (`wf`), la puissance et le couple réels ; ne jamais monter le couple pour gagner en reprise. `cgF` suit la position des roues dans le modèle, ne pas s'en servir pour charger l'avant.
8. Coque étanche (`tient`, `mur`, `tab`, [Dégâts](degats.md#coque-étanche-modelée)) : dans un fourgon, elle sépare aussi la cabine du chargement, et la soute est fermée derrière chaque porte arrachable. Moteur du modèle sous le capot, ou dans son coffre s'il est à l'arrière ou sous le plancher.
9. Suite commune : [Véhicules](vehicules.md) (export, paquets, fiches, poids), puis essais Standard et xHigh sur les deux jeux, Fury, Nawak, cockpit, six chocs, Parking, Skatepark, témoin léger.
