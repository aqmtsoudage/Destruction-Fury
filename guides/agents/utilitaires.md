# Utilitaires

Compléments à [Véhicules](vehicules.md) pour la catégorie Utilitaires. Pilote : [Le Facteur (`u1`)](../u1.md).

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

Quatre critères, mesurés avec le même scénario pour toute la famille. Chaque véhicule a au moins un avantage et un désavantage mesurables ; masse, vitesse et blindage ne se cumulent pas.

| Critère | Mesure | `u1` | `u2` | `u3` | `u4` | `u5` | `u6` | `u7` | `u8` | `g1` | `p9` | `pk` | `ct` |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Accélération | 0-30 km/h (s) | 1,26 | 1,23 | 0,97 | 1,05 | 1,12 | 1,34 | 1,08 | 0,81 | 1,15 | 1,27 | 0,77 | 1,05 |
| | 20-50 km/h (s) | 1,57 | 1,55 | 1,32 | 1,40 | 1,47 | 1,80 | 1,09 | 0,78 | 1,22 | 1,35 | 0,96 | 1,61 |
| | 0-60 km/h (s) | 3,07 | 2,92 | 2,66 | 2,73 | 3,03 | 3,26 | 2,31 | 1,60 | 2,59 | 2,78 | 1,90 | 2,87 |
| Maniabilité | rayon à 15 km/h, volant à fond (m) | 2,19 | 2,52 | 2,41 | 4,49 | 7,22 | 5,38 | 5,72 | 3,40 | 2,32 | 2,29 | 4,31 | 8,01 |
| | rayon à 45 km/h (m) | 6,98 | — | 2,81 * | 7,91 | 7,37 | 7,80 | 6,84 | 6,40 | 7,49 | 7,42 | 7,27 | 8,03 |
| Freinage | 50-0 km/h (m) | 5,2 | 5,3 | 5,4 | 5,3 | 4,9 | 5,4 | 5,4 | 5,1 | 5,2 | 5,2 | 5,4 | 5,4 |
| Résistance | vie perdue, face contre `g1` (%) | 20,9 | — | 17,2 | 16,9 | 16,0 | 15,5 | 17,1 | 24,4 | 21,0 | 21,0 | 11,0 | 11,3 |
| | vie perdue, face contre `pk` (%) | 43,1 | — | 40,1 | 41,2 | 41,1 | 40,5 | 41,6 | 48,1 | 40,0 | 41,0 | 31,9 | 37,3 |
| | vie perdue, face contre `ct` (%) | 51,3 | — | 49,2 | 51,9 | 54,0 | 52,1 | 52,6 | 59,4 | 46,0 | 47,6 | 41,8 | 53,8 |
| Motricité | 0-60 au Stade / Parking (s) | 3,35 / 3,07 | 3,28 / 2,92 | – / 2,66 | 2,83 / 2,73 | | – | – / 2,31 | 1,62 / 1,60 | 2,73 / 2,59 | 2,94 / 2,78 | | |

Web, physique appelée sans rendu à 120 pas par seconde, Parking (sec). Chocs de face à 40 km/h chacun. Distances à l'échelle du jeu. `u7` : même description, script qui redonne les chiffres de `u1` et `g1` (chocs à 0,2 près). `u2` : banc rejoué avec un script qui redonne les chiffres de `u1` à 0,04 près sur les lignes remplies ; ses chocs et son rayon à 45 km/h suivent un autre protocole, comparés à `u1`, `g1`, `p9`, `pk` et `ct` dans [sa fiche](../u2.md). `u8` : balayage plus fin du volant, `u1`, `g1`, `p9`, `pk` et `ct` rejoués avec lui dans [sa fiche](../u8.md). `pk` : Hilouxe, 2 350 kg ; `ct` : camion-citerne, 4 200 kg.

\* `u3` décroche de l'arrière à 45 km/h volant à fond (14° de dérive) et finit en virage serré à 19 km/h ; `g1` tient 43 km/h. Colonne `u3` mesurée plus tard par un banc réécrit sur la même description, qui redonne pour les cinq autres les valeurs du tableau à 3 % près, sauf le rayon de `u1` à 45 km/h (7,39 m).

`u4` : banc réécrit lui aussi. Il redonne `u1`, `g1` et `p9` à 7 % près (rayon de `u1` à 45 km/h : 7,42 m), mais `pk` et `ct` y accélèrent moins fort que dans le tableau (0-60 en 2,12 et 3,41 s). Son rayon à basse vitesse est proche de celui de `pk` : empattement long et direction réduite, voulus.

Colonne `u5` : banc rejoué avec le même scénario. Il retrouve les valeurs de `u1`, `g1`, `p9`, `pk` et `ct` à 5 % près, sauf le freinage (4,7 m au lieu de 5,2 pour `u1`) : comparer les freinages à ce décalage près.

`u6` : mesuré par un autre script sur la même description, sol plat et sec ; il redonne les autres colonnes à 7 % près, sauf les rayons à 45 km/h (jusqu'à 11 % au-dessus). Tableau complet dans [sa fiche](../u6.md).

Contrôle prévu une fois les huit intégrés : rejouer ce tableau sur toute la famille et vérifier le classement des quatre critères, sans retoucher les huit géométries.

## Checklist d'un utilitaire

1. Verrouiller la version : longueur, hauteur, portes, vitrage, moteur, année. Masse **à vide**, pas le PTAC ; un tableau constructeur donne souvent PTAC et charge utile, la différence suffit.
2. Plan coté : comparer son empattement et sa largeur vue par vue aux cotes officielles avant tout recouvrement. Une vue peut être dessinée plus étroite que les autres.
3. Tôle : `hit` part de loin et dépasse la surface sur un champ raide ; lancer les rayons depuis la boîte de la caisse (`U1Ray`). Panneaux emboutis, rail et baguettes suivent la tôle.
4. Fiche `SPEC0` : `glassx` pour toutes les vitres, sinon elles ne se brisent pas ; `lampx`, `partmap` ; `checkw_extra` avec boucliers, bas de caisse et garnitures, sinon `WHEELCLASH` ne teste que la caisse.
   Fourgon sans vitres arrière : déclarer aussi `vol` (volumes de la cabine et du chargement), sinon les boîtes de choc s'arrêtent à la cabine.
5. Portes arrière et hayon font partie de la caisse, comme sur les autres véhicules à hayon : ils se déforment, ils ne s'arrachent pas. Exception : la clé `gate` de la fiche (`u8`) découpe un hayon vertical d'une pièce, articulé en haut et arrachable dans les deux jeux ; il faut alors modéliser ce qu'il découvre et couper la livrée à son contour. La clé `pan` (`u4`, `u5`) trace sur leurs joints une porte coulissante et deux battants, arrachables dans les deux jeux ; elle demande des doublures (`din`) et une soute (`bay`). La clé `intv` montre l'habitacle par les vitres dès Standard. Portes avant, capot, boucliers, optiques et rétroviseurs s'arrachent.
6. Centre de gravité : garder le rapport hauteur du centre / hauteur totale des voitures du catalogue (0,45 environ), un fourgon vide un peu moins (0,40).
7. Traction : à vide, l'essieu avant patine dès le premier rapport. Le couple joue peu ; mesurer 0-30 et 20-50 avant de le monter. `cgF` suit la position des roues dans le modèle, ne pas s'en servir pour charger l'avant.
8. Suite commune : [Véhicules](vehicules.md) (export, paquets, fiches, poids), puis essais Standard et xHigh sur les deux jeux, Fury, Nawak, cockpit, six chocs, Parking, Skatepark, témoin léger.
