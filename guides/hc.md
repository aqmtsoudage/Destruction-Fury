# La Tranchante · hc · Honda Civic Type R FL5, version européenne 2023

## État

Jouable sur Web et Godot en Low, Standard, High et xHigh, modes Classique, Fury et Nawak. Catégorie Voitures, famille physique `car`, traction avant.

| Qualité | Triangles hors roues | Maillages | Matières | DFV gzip (octets) | GLB (octets) | WHEELCLASH |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 49 969 | 52 | 25 | 528 832 | 2 500 904 | 0 (337 objets) |
| xHigh | 149 937 | 52 | 25 | 1 475 471 | 6 264 580 | 0 (341 objets) |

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

## Habitacle fermé et moteur

### Cellule (`hc_cellule`, `hc_doublure`, `hc_cadre`)

Toujours affichée et pliée avec la caisse (clé `cell`), jamais emportée par un ouvrant. Pas de clé `tient`.

- Tablier de bord à bord, du plancher à la base du pare-brise, puis auvent ; plancher, bas de caisse, pieds de porte et montant central.
- Quatre passages de roue : voûte, joue pleine et retour vers le haut derrière l'aile ; parois du flanc arrière en deux faces.
- Baie moteur : gouttière, doublures d'aile, façade ; cloison derrière la banquette, plage arrière jusque sous la lunette, plancher, côtés et fond de coffre.
- Doublure de pavillon, montants et angles arrière : copie retournée de la tôle, allégée ; celle du hayon part avec lui.
- Garnitures de porte repliées jusqu'à la tôle ; accoudoirs et poignées tenus au panneau par une languette cachée, pour partir avec la porte sous Godot.
- `hc_invisibles` retire les faces que rien ne peut voir : points tous les 2 à 3 cm jusqu'aux bords, regards du poste de conduite et du dehors, ouvrants partis. Une tôle marquée `garde` y échappe : elle ne sert qu'une fois la caisse pliée.

### Moteur (`hc_moteur`, objet `moteur`, `tab=.946`)

K20C1 : quatre cylindres en ligne, transversal à l'avant, 1 996 cm³ (86,0 × 85,9 mm), 16 soupapes, double arbre à chaîne, injection directe, un turbo à une volute, collecteur d'échappement coulé dans la culasse, échangeur air-air.

- Sources : [Honda, moteur VTEC TURBO de la Civic Type R](https://global.honda/jp/tech/engine/car/K20C_civictyper_vtecturbo/), [dossier de presse Honda Europe](https://hondanews.eu/fr/fr/cars/media/pressreleases/429984/2023-honda-civic-type-r), [Wikipedia, Honda K](https://en.wikipedia.org/wiki/Honda_K_engine), [PRL Motorsports, turbo FL5](https://prlmotorsports.com/blogs/news/2023-honda-civic-type-r-fl5-turbocharger-upgrade-talk), [Hybrid Racing, cache K20C1](https://www.hybrid-racing.com/products/honda-k20c1-engine-cover-12500-5bf-a03).
- Modelé : bloc, culasse, cache rouge et noir sans inscription, plaque noire, conduit d'air passant dessous vers le compresseur, turbo, catalyseur sous son écran d'aluminium, entonnoir d'air ouvert vers le haut, admission, papillon, boîte à air, boîte de vitesses, carter de chaîne, courroie d'accessoires, échangeur, radiateur, batterie, vase, réservoirs, durites, faisceaux, supports, traverse avant.
- Relevé sur photo de la baie : boîte à gauche, chaîne à droite, compresseur à droite, catalyseur au milieu devant, batterie à l'arrière gauche, boîte à air et coffret de fusibles à gauche, vase à droite. Un seul ventilateur, un tiers du radiateur libre : [Motor1](https://www.motor1.com/features/711587/type-r-engineering-deep-dive/). Entrée d'air : [27WON](https://perform27won.squarespace.com/blog/fl5-air-intake-design-blog-pt1-how-the-k20c1-breathes).
- **Estimé** : cotes des organes, côté du ventilateur, alternateur et compresseur de climatisation, bloc d'antiblocage, forme des tours d'amortisseur ; baie en apprêt gris, alors que la vraie est couleur caisse.
- Données du jeu (traction, quatre cylindres, 420 N·m) conformes au vrai modèle.

### Étanchéité mesurée

Habitacle peint en magenta, vitres opaques, 40 vues extérieures, 13 vues du cockpit, rayons depuis neuf points de l'habitacle, 21 états. Banc hors dépôt, même protocole avant et après.

| État | Web Standard | Web xHigh | Godot Standard | Godot xHigh |
|---|---|---|---|---|
| Neuf | 1 561 → 0 | 1 228 → 0 | 1 280 → 0 | 1 122 → 1 |
| Choc avant | 72 823 → 0 | 74 814 → 0 | 32 348 → 1 | 54 293 → 0 |
| Choc arrière | 85 404 → 0 | 86 946 → 0 | 75 174 → 24 | 61 608 → 31 |
| Choc de côté | 16 679 → 18 | 19 288 → 22 | 5 697 → 36 | 9 804 → 28 |
| Choc de coin | 74 146 → 0 | 75 670 → 0 | 18 343 → 37 | 25 434 → 85 |
| Toit | 1 884 → 1 | 1 407 → 1 | 1 372 → 14 | 1 235 → 23 |
| Gros choc avant | 72 727 → 0 | 74 774 → 0 | 54 622 → 0 | 57 182 → 0 |
| Tout décroché (`vide`) | 144 547 → 0 | 147 688 → 0 | 147 966 → 0 | 147 430 → 1 |
| Capot ôté | 49 774 → 0 | 52 491 → 0 | 49 476 → 0 | 52 515 → 1 |
| Hayon ôté | 75 635 → 0 | 76 125 → 0 | 78 856 → 0 | 75 605 → 1 |
| Neuf chocs cumulés | 159 368 → 29 | 157 939 → 2 | 132 960 → 115 | 98 936 → 104 |
| Cumul, tout ôté | 160 166 → 29 | 158 283 → 2 | 158 086 → 113 | 148 703 → 457 |

Temps d'image en rendu logiciel, avant et après, dans la même scène : aucun écart au-delà de la dispersion entre passages (détail dans log.md).

Pixels d'habitacle vus du dehors, avant → après. Rayons traversants, voiture neuve : 12 863 → 0 (web Standard), 11 896 → 0 (web xHigh), 29 092 → 0 (Godot Standard), 31 275 → 25 (Godot xHigh, pixels isolés au bord des glaces). Moteur visible capot fermé : 0 pixel. Low et High : 0 pixel neuf dans les deux jeux ; au plus 18 (web High, choc de côté) et 108 (Godot High, cumul). Du poste de conduite, extérieur vu ailleurs que par les vitres : 0 ou 1 pixel neuf (50 en Low sur le web) ; au pire, après cumul, 688 sous Godot (High), 152 sur le web (991 en Low). Rayons au pire : 541 (Godot Low, choc de côté). Les plis de Godot sont tirés au hasard : les restes varient d'un passage à l'autre (xHigh : 0 à 85 au choc de coin, 104 à 259 au cumul, 225 à 457 tout ôté). Mesuré après fusion de la PR 277 en Standard et xHigh, avant elle en Low et High.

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

- Restes après choc : surtout le bord des glaces, dont le cadre plie alors que la vitre témoin reste en place ; plus de petites fentes au bord d'une porte partie (au pire 104 pixels, pied de porte avant gauche vu par le passage de roue, tout ôté après neuf chocs), au pied du montant de pare-brise, à l'avant du pavillon et près des feux arrière.
- En Low sur le web, l'intérieur n'est pas affiché et les glaces n'ont qu'une face : les rayons lancés depuis l'habitacle les traversent, ce n'est pas un trou.
- Gros choc : le bloc moteur reste rigide, mais ce qui dépasse au-dessus de lui plie avec la caisse.
- Jantes noires : près de la pelouse, elles prennent le vert du sol, surtout sous Godot (reflet commun, visible aussi sur `u8` et `o6`).
- Cockpit : planche commune du jeu, comme les autres véhicules ; l'habitacle propre à `hc` se voit de l'extérieur.
- Aucun essai sur iPhone, Mac Intel, PC ou carte graphique réels, ni en multijoueur.
