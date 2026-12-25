# Izouzou Citerne · ct

Porteur-citerne à eau 6x4 : Isuzu Forward FVZ 260-300 MWB Euro V (gamme australienne), cabine avancée, deux ponts arrière moteurs, roues arrière jumelées, conduite à droite. Catégorie Camions, blanc `0xe6e9e6`. Aucun logo ni lettrage de marque : calandre nue, plaques vierges.

![Planche](vehicules/ct.jpg)

## État

Refonte complète de la géométrie, dans les deux jeux. Identifiant, nom, catégorie, couleur, personnalisations, masse et moteur inchangés.

| Qualité | Triangles | Objets | Matières | DFV gzip (octets) | GLB (octets) | WHEELCLASH |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 49 608 | 55 | 24 | 489 112 | 2 600 904 | 0 (326 objets testés) |
| xHigh | 147 599 | 55 | 24 | 1 301 518 | 6 029 464 | 0 (437 objets testés) |
| Ancien, Standard | 21 886 | 54 | 30 | 183 795 | 1 300 564 | |
| Ancien, xHigh | 74 175 | 54 | 30 | 511 154 | 2 736 956 | |

Le Low charge le paquet Standard. Échelle × 1,38 appliquée une seule fois : au chargement sur le web, dans `dfv_to_glb.py` pour Godot.

## Références (hors dépôt)

- **Cotes et dessins de cabine** : [fiche constructeur ARK1390 v02](https://www.isuzu.com.au/Media/Isuzu_Files/Spec_Sheets/Current_spec_sheets/FVZ%20260-300_FVY%20240-300_ARK1390_v02.pdf). Dessins de face, d'arrière et de profil. Le profil montre un châssis plus long que le MWB : seule sa cabine sert. Aucune vue de dessus.
- **Citerne** : [camion à eau 14 000 L sur FVZ 260-300 MWB, ORH](https://orh.net.au/en/truck-builds/isuzu-water-cart-14000l-fvz-260-300), avec ses cotes carrossées (8,00 m de long, 2,50 m de large, 3,50 m de haut).
- **Photos** : annonces Machines4u 1247512, 1293144, 1294217, 1256364, 1231958 et 1013784 (face, arrière, trois-quarts, cabine, habitacle).
- **Base du dépôt** : [PR 62](https://github.com/aqmtsoudage/Destruction-Fury/pull/62), commit d9800b0c.

Documents et photos sans licence indiquée, donc tous droits réservés : ils ont servi à mesurer. **Ni plan ni photo dans le dépôt.**

| Cote | Valeur | Origine |
|---|---:|---|
| Longueur du châssis-cabine | 7,605 m | constructeur |
| Largeur | 2,445 m | constructeur |
| Hauteur de cabine | 2,850 m | constructeur |
| Empattement au centre du tandem | 4,410 m | constructeur |
| Porte-à-faux avant et arrière | 1,440 et 1,755 m | constructeur |
| Entraxe du tandem | 1,300 m | constructeur |
| Voies avant et arrière | 2,010 et 1,840 m | constructeur |
| Jantes | acier 22,5 × 8,25, 10 goujons | constructeur |
| Pneus | 295/80R22.5 à l'avant, 11R22.5 à l'arrière | constructeur |
| Citerne : longueur, largeur, hauteur | 4,18 × 2,41 × 1,50 m, environ 13 m³ | **photos et cotes hors tout** |
| Hauteur hors tout, garde-corps | 3,50 m | carrossier |

La citerne est l'œuvre d'un carrossier et change d'un camion à l'autre : celle-ci réunit des formes relevées sur plusieurs photos, ce n'est pas un modèle de catalogue.

## Tandem à 1,30 m, et non 1,40

La demande citait 1 400 mm. La fiche constructeur donne **1 300 mm** pour ce châssis, et les photos le confirment : le modèle suit la fiche. C'est la seule donnée de la demande qui s'en écarte. Clé `tsp` de `GAME['ct']`, de `TYPES.ct` et de `vehicle_types.gd` ; pour revenir à 1,40, remettre 1.40 aux trois endroits et réexporter. La physique garde une seule paire de points d'appui au centre du tandem : aucun effet sur la conduite.

## Modèle (`tools/blender/blend_cars.py`, bloc `CT-BLOCK`)

- `CtSkin`, `CtBump` : cabine et pare-chocs en surfaces continues, panneau avant bombé. `hullfix_ct` : vitrages, calandre, optiques et passages de roue creusés dans la tôle.
- `ct_face`, `ct_flancs`, `ct_x` : calandre à deux barres chromées, alvéoles et fond en retrait, optiques d'angle à cavité et réflecteur, clignotants, déflecteur de toit, miroirs, marchepieds.
- `ct_chassis` : longerons, traverses, ressorts à lames, deux ponts, arbres, réservoir de 200 L, deux batteries, réservoirs d'air, échappement, garde-boue, bavettes, protections latérales.
- `ct_citerne` : virole elliptique écrasée (superellipse 2,41 × 1,50 m), fonds bombés, cerclages et tendeurs, berceaux, faux-châssis ; trappes, trémie, passerelle, garde-corps, escalier, coffres, armoire de commande.
- `ct_arriere` : échelle, collecteur, vannes, pompe, flexibles, dévidoir, rampe d'arrosage, feux, chevrons, poutre anti-encastrement. **Purement décoratif** : ni liquide ni projection d'eau.
- `ct_habitacle` : planche, instruments, volant à droite, sièges ; pilote commun.
- `rim_ct` : jante acier à dix goujons, texture `rim_ct.jpg` propre à chaque jeu.

## Dégâts et attaches

Pièces arrachables ajoutées : garde-corps (`gardec`), échelle (`echel`), escalier (`escal`). L'échelle et les garde-corps partent sur un fort choc arrière (seuils 45 et 78), l'escalier sur un choc du côté droit. Un choc de face ou un tonneau les laisse en place.

La virole porte un anneau de sommets à chaque bord de cerclage, et la bande jaune est découpée dans sa tôle : tôle, cerclages et bande se creusent ensemble.

L'ancien lien dessiné par le code entre cabine et marchepieds (`_step_link` dans Godot, son équivalent web) et l'ancien renfort de dessous de caisse sont retirés : ces pièces font partie du modèle.

## Contrôle mesuré

Cabine contre les dessins constructeur, tracé à 800 px/m, objectif de recouvrement 98,5 % :

| Vue | Recouvrement | Contour : médiane | moyenne | 90 % sous |
|---|---:|---:|---:|---:|
| Profil | 98,9 % | 4,9 mm | 9,6 mm | 19,2 mm |
| Face | 99,2 % | 4,7 mm | 10,0 mm | 19,1 mm |
| Arrière | 98,6 % | 3,6 mm | 15,8 mm | 54,3 mm |

**Les courbes à 800 px/m (2 mm, 3 mm, 90 % sous 10 mm) ne sont pas certifiées** : les dessins de la fiche ne donnent qu'environ 60 px par mètre, soit 15 à 18 mm par pixel. Les médianes sont sous le pixel du dessin. L'écart le plus fort, à l'arrière, vient de la prise d'air, absente du masque tiré du dessin.

**Vue de dessus et citerne : non certifiées**, faute de plan. Formes et cotes d'après photos.

Zébrures régulières sur la citerne, continues sur la cabine.

## Données de jeu

S'ajoutent `tsp`, `rhd` et, dans Godot, `rim` (déjà présent sur le web). Masse 4 200 kg, propulsion 6x4, boîte, couple, adhérence et blindage inchangés.

| Banc web, avant puis après | Résultat |
|---|---|
| 0-30, 0-50, 0-50 dans la boue, recul, arrêt | identiques (1,12 / 2,38 / 3,24 / 1,21 s / 6,8) |
| Points de vie perdus sur les six chocs | identiques (49,2 / 25,2 / 37,2 / 54,12 / 0 / 77,9) |

## Coût d'affichage

Huit camions très abîmés dans le champ, rendu logiciel, en images par seconde (relatif seulement) : web Low 1,7 → 1,3, Standard 1,4 → 0,8. Camion plus lourd qu'avant, au niveau de la Fusée Fighteur (1,2 et 0,8). Aucune mesure sur appareil réel.

## Limites

- Sur un choc frontal très violent, l'intérieur de la face écrasée devient visible, comme sur les autres cabines avancées.
- La vue cockpit garde le tableau de bord commun du jeu.
- Aucun essai sur iPhone, PC ou carte graphique réels, ni en multijoueur.
