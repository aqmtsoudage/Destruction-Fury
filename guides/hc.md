# La Tranchante · hc · Honda Civic Type R FL5, version européenne 2023

## État

Jouable sur Web et Godot en Low, Standard, High et xHigh, modes Classique, Fury et Nawak. Catégorie Voitures, famille physique `car`, traction avant.

| Qualité | Triangles hors roues | Maillages | Matières | DFV gzip (octets) | GLB (octets) | WHEELCLASH |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 49 145 | 52 | 25 | 504 213 | 2 433 592 | 0 (347 objets) |
| xHigh | 145 733 | 52 | 25 | 1 400 658 | 5 958 388 | 0 (351 objets) |

![Planche](vehicules/hc.jpg)

## Références

- **Constructeur** : [dossier de presse Honda, Civic Type R 2023](https://hondanews.eu/fr/fr/cars/media/pressreleases/429984/2023-honda-civic-type-r). Longueur 4 594 mm, largeur 1 890, hauteur 1 407, empattement 2 735, voies 1 625 et 1 623, garde au sol à vide 121 ; 1 429 kg ; K20C1 de 1 996 cm³, 329 ch à 6 500 tr/min, 420 N·m de 2 200 à 4 000 tr/min ; pont 3,842, rapports 3,625 / 2,115 / 1,529 / 1,125 / 0,911 / 0,735 ; pneus 265/30 R19 ; 275 km/h.
- **Plan quatre vues** : [Dimensions.com, Honda Civic Type R FL5](https://www.dimensions.com/element/honda-civic-type-r-fl5-6th-gen), droits réservés.
- **Photos** : galerie presse Honda Europe (`hondanews.eu`, images 430782 à 430876), face, arrière, profil, trois-quarts et habitacle, © Honda, usage éditorial.
- **Teinte** : code peinture NH-0 (Championship White) confirmé par les fiches de [hybrid-racing.com](https://hybrid-racing.com), [paintscratch.com](https://www.paintscratch.com) et [thespraysource.com](https://thespraysource.com).

Plan et photos servent seulement à mesurer : **aucun n'est dans le dépôt**.

### Incertitudes

- **Largeur du plan** : le dessin place les flancs 2,85 % plus près de l'axe que la cote Honda de 1 890 mm, sur la face, l'arrière et le dessus. Le modèle suit la cote et les photos.
- **Championship White** : aucune valeur RVB officielle. `0xefece0` est **estimé** d'après les photos presse.
- Régime maximal (7 000 tr/min), temps de réponse du turbo (0,3 s), Cx (0,34) et hauteur du centre de gravité (0,60 m) : **estimés**.

## Modèle (`tools/blender/blend_cars.py`, bloc `HC-BLOCK`)

- `HCSkin` : caisse d'une seule surface continue définie par une fonction. `HCBump` : boucliers avant et arrière, même méthode. `hullfix_hc` pose les ouvertures, joints et zones noires.
- `hc_x` : calandre et prise basse en nid d'abeille en relief, conduits latéraux, optiques à modules, sortie d'air de capot, lame, bas de caisse, feux et bandeau, aileron et ses pieds, diffuseur, trois sorties centrales, rétroviseurs, essuie-glaces, antenne.
- `hc_habitacle` : baquets avant rouges, banquette arrière noire, deux écrans, grille horizontale, volant, levier métallique, console, pédalier.
- `rim_hc` : jante modelée puis cuite par `jante.py` dans `rim_hc.jpg` (`JANTE_CLAIR=1 python3 tools/blender/jante.py -- hc`), un peu plus claire que la vraie (noir mat) pour rester lisible en jeu.
- Emblème fictif (écu rouge à lame) ; plaques vides ; aucun nom ni logo.
- `hc_endroit` : remet à l'endroit la coque d'un bouclier que le calcul des normales a retournée (il devenait noir en jeu).
- Standard : ouvertures du bouclier dépendantes de `HCBump.H`. À 0,0115 la prise basse ne se perce plus ; vérifier la face en Low après tout changement de maillage.

## Contrôle mesuré

Rendus orthographiques à 800 px/m, géométrie xHigh finale, contre le plan.

| Vue | IoU brut | IoU, plan remis à la largeur Honda |
|---|---:|---:|
| Profil | 98,95 % | |
| Dessus | 96,73 % | 98,32 % |
| Face | 96,72 % | 98,08 % |
| Arrière | 96,73 % | 98,08 % |

- **IoU de 98,5 %** : atteint de profil seulement.
- **Courbes** (76 comparées) : médiane 4,1 mm, moyenne 5,2 mm, 92 % sous 10 mm. L'objectif de 90 % sous 10 mm est atteint ; **ceux de 2 mm de médiane et 3 mm de moyenne ne le sont pas**.
- Zébrures relues sur la géométrie xHigh : pas d'onde ni de cassure visible sur capot, pavillon, portes et ailes.

## Données de jeu

- 1 429 kg, 329 ch, 420 N·m, pointe 275 km/h, traction. Rangée par masse entre `cp` et `ht`.
- Aucune règle, aucun autre véhicule ni aucun seuil d'élimination modifiés. Alaska et Pacific Fury lui restent fermées.

| Banc de conduite Web | 0-30 | 0-50 | 0-50 boue | Arrêt depuis 50 | Cap | Dérive |
|---|---:|---:|---:|---:|---:|---:|
| `hc` (traction) | 1,13 s | 1,91 s | 3,38 s | 4,9 m | 68° | 2° |
| `cp` (traction) | 1,27 s | 2,17 s | 3,60 s | 4,8 m | 66° | 2° |
| `ht` (intégrale) | 0,69 s | 1,18 s | 1,88 s | 5,1 m | 70° | 4° |
| `sp` (propulsion) | 0,71 s | 1,26 s | 2,93 s | 4,7 m | 121° | 20° |

- **Son** : quatre cylindres turbo existant, hauteur 1,02.
- **Hayon** : clé `gate` déjà employée par `u8`, avec `gaten` (facultative) pour un hayon incliné. Il s'ouvre au premier gros choc arrière puis part avec sa lunette et l'aileron.
- L'aileron de la boutique remplace celui du modèle (`KITSP` web, `OWN_WING` Godot).

## Limites

- En Low, l'intérieur de la caisse n'a pas de parois arrière : hayon parti, on voit au travers.
- Jantes noires : près de la pelouse, elles prennent le vert du sol, surtout sous Godot (reflet commun, visible aussi sur `u8` et `o6`).
- Cockpit : planche commune du jeu, comme les autres véhicules ; l'habitacle propre à `hc` se voit de l'extérieur.
- Lots Godot en Low : épave à 4 points d'écart pour 3 admis, sans différence visible.
- Aucun essai sur iPhone, Mac Intel, PC ou carte graphique réels, ni en multijoueur.
