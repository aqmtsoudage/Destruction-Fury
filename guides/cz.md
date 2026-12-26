# La Féroce · cz · Chevrolet Corvette C8 Z06, millésime 2023

## État

Jouable sur Web et Godot en Low, Standard, High et xHigh, modes Classique, Fury et Nawak. Catégorie Voitures, famille physique `car`, propulsion, moteur central arrière.

| Qualité | Triangles hors roues | Maillages | Matières | DFV gzip (octets) | GLB (octets) | WHEELCLASH |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 49 699 | 48 | 23 | 514 907 | 2 379 088 | 0 (264 objets) |
| xHigh | 144 303 | 48 | 23 | 1 345 229 | 5 384 460 | 0 (276 objets) |

![Planche](vehicules/cz.jpg)

Version modélisée : coupé, toit monté, conduite à gauche, route standard. **Ni pack Z07, ni kit carbone** : petit becquet d'origine, pas de grand aileron ni d'ailettes avant.

## Références

- **Cotes et mécanique** : [communiqué Chevrolet](https://news.gm.com/home.detail.html/Pages/news/us/en/2021/oct/1026-corvette-z06.html), [fiche officielle reprise par GM Authority](https://gmauthority.com/blog/2021/10/here-are-the-official-2023-corvette-z06-specs/). Longueur 4 688 mm, largeur 2 025, hauteur 1 235, empattement 2 722, voies 1 685 et 1 678 ; pneus 275/30 ZR20 et 345/25 ZR21 ; V8 LT6 de 5,5 l (104,25 × 80 mm), vilebrequin plat, 670 hp SAE (679 ch) à 8 400 tr/min, 623 N·m à 6 300, régime maximal 8 600 ; double embrayage à huit rapports.
- **Masse** : 1 688 kg (3 721 lb), la Z06 la plus légère du [tableau GM](https://www.corvetteblogger.com/2022/09/13/2023-corvette-z06-has-a-gross-vehicle-weight-rating-of-4021-pounds/), confirmée par [Muscle Cars & Trucks](https://www.musclecarsandtrucks.com/2023-c8-corvette-z06-curb-wieght-heaviest-ever/). Les 1 561 kg (3 434 lb) publiés au lancement sont une masse à sec avec Z07 et jantes en carbone : non repris.
- **Pointe** : 314 km/h (195 mph) sans Z07, [The Drive](https://www.thedrive.com/new-cars/2023-chevy-corvette-z06-review-c8-price-specs-driving-impressions-chevrolet). **Cx** 0,32 : [iSeeCars](https://www.iseecars.com/car/2023-chevrolet-corvette-specs), donnée de la gamme C8, non propre à la Z06.
- **Photos de mesure** : [coupé Z06 3LZ 2023 Rapid Blue, AutoHunter](https://autohunter.com/Listing/Details/90542436/2023-CHEVROLET-CORVETTE-3LZ-Z06-COUPE), série principale (toit déposé sur une partie des vues) ; [Hagerty](https://www.hagerty.com/marketplace/auction/2023-chevrolet-corvette-z06/325BDokeHYoEF01q0S7WWS) et [Carscoops](https://www.carscoops.com/2025/04/someone-snagged-this-corvette-z06-with-538-miles-for-31k-under-sticker/) en complément.

Photos sous droits réservés : mesures seulement, **ni plan ni photo dans le dépôt**.

### Points vérifiés

- **Aucun plan coté quatre vues de la Z06 n'a été trouvé** : ni recouvrement de plan, ni vue de dessus mesurée.
- **Aucun essai chronométré d'un coupé sans Z07 n'a été trouvé** : les accélérations du jeu ne sont pas comparées à un essai réel.
- **Jantes** : dessin à branches dédoublées d'après les photos, 20 pouces à l'avant et 21 à l'arrière. Le jeu n'accepte qu'un diamètre par véhicule : moyenne des deux ; détails du rayon estimés.
- **Répartition des masses** : 39,4 / 60,6 publiée, 40 / 60 dans le jeu.

## Modèle (`tools/blender/blend_cars.py`, bloc `CZ-BLOCK`)

- `CZSkin` : caisse d'une seule surface continue définie par une fonction, découpée ensuite aux contours relevés sur les photos (`hullfix_cz`). Le haut de la tôle arrière monte jusqu'à l'arête du becquet, triangulée sur deux photos (`CZ_SB`).
- Prises d'air latérales creuses, lame noire en Y ; calandre et ouïes arrière en nid d'abeille, bords noirs ; diffuseur et quatre sorties d'échappement au centre ; becquet bas en deux ailerons reliés par une lèvre ; lunette avec ouïes ; coffre avant sous le capot et coffre arrière derrière le moteur.
- V8 visible sous la lunette : couvercles, admission, barres. Volumes d'après photos.
- Habitacle noir à touches rouges : volant à méplats, palettes, deux écrans, console haute avec rangée de touches, sièges baquets.
- `rim_cz` : jante modelée puis cuite dans `rim_cz.jpg`.
- `cz_allege` : allège en Standard les faces peu visibles, sans toucher aux passages de roue.
- Emblème fictif en trois lames ; aucun drapeau, nom ni lettrage ; plaques vides.

## Contrôle mesuré

Méthode : appareils des photos calés sur des repères du modèle, puis rendu par le même appareil. **Tôle peinte** seule comparée, photo détourée par la couleur : la mesure compte donc aussi chaque ouverture, joint, reflet et lettrage. Elle est plus sévère qu'une silhouette et ne se compare pas aux IoU des autres guides. Un pixel vaut 2,9 à 4,1 mm.

| Photo | IoU de tôle | Contours : médiane | moyenne | sous 10 mm |
|---|---:|---:|---:|---:|
| 3/4 avant droit (a015) | 85,9 % | 17,2 mm | 31,3 mm | 35 % |
| Face (a017) | 91,0 % | 12,4 | 41,4 | 44 % |
| 3/4 arrière gauche (a011) | 88,6 % | 14,2 | 35,1 | 42 % |
| 3/4 arrière droit (a013) | 88,9 % | 13,4 | 30,9 | 38 % |
| Dos (a019) | 88,7 % | 8,7 | 26,3 | 58 % |
| Dos, plus haut (a020) | 82,4 % | 14,5 | 26,7 | 40 % |

- **Objectifs non atteints** : 98,5 % d'IoU, médiane 2 mm, moyenne 3 mm, 90 % sous 10 mm. Sans plan coté, la précision par photo reste de l'ordre du centimètre.
- Pièces les moins justes : flancs du bouclier arrière derrière les roues, bord bas du bouclier avant, contour extérieur de la prise d'air latérale.
- Reflets relus sur les rendus : continus sur capot, portes et hanches ; légères ondulations sur les joints du pavillon et autour de la plaque.

## Données de jeu

- 1 688 kg, 679 ch à 8 400 tr/min, 623 N·m à 6 300, pointe 314 km/h, poids sur l'avant 40 %, propulsion. Rangée entre `rc` (1 505 kg) et `gt` dans la liste Voitures, triée par masse.
- Hauteur du centre de gravité 0,60 m du jeu, adhérence et armure : valeurs de la catégorie, **estimées**. Couple en jeu et notes calculés par la loi commune ; aucune règle ni autre véhicule modifiés.

| Banc de conduite | 0-30 | 0-50 | 0-50 boue | Arrêt depuis 50 | Cap | Dérive |
|---|---:|---:|---:|---:|---:|---:|
| `cz` | 0,72 s | 1,13 s | 2,62 s | 5,1 m | 107° | 16° |
| `rc` | 0,64 s | 1,04 s | 2,33 s | 5,0 m | 94° | 13° |
| `mv` | 0,92 s | 1,51 s | 3,30 s | 5,5 m | 104° | 18° |
| `sd` | 0,97 s | 1,57 s | 3,42 s | 5,7 m | 103° | 18° |

- **Son** : clé `fp` (vilebrequin plat) → famille `f8`, chargée par `cz` seule. [gen_f8.py](../tools/sounds/gen_f8.py) fabrique `eng_f8.wav` à partir de l'enregistrement du quatre cylindres : allumages réguliers, ordre 4 dominant, sans le grondement des V8 à vilebrequin en croix de `mv` et `sd`. Approximation, sans prise de son réelle ; non jugée à l'oreille.
- **Arènes** : règles inchangées. Fermées à `cz` : Alaska et Pacific Fury (propulsion, hors catégorie 4x4).
- L'aileron de la boutique remplace le becquet du modèle (`KITSP` web, `OWN_WING` Godot). Pas d'autocollant sur la prise d'air (`NOSPF`, web).

## Limites

- Objectifs de fidélité chiffrés non atteints ; dessus non mesuré.
- Diamètre de roue unique, imposé par le jeu.
- Aucun essai sur iPhone, Mac Intel, PC ou carte graphique réels, ni en multijoueur.
