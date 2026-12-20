# La Tornade · ec · 1993

Base 050f853, branche feat/classics-escort-rs-cosworth. Catégorie Classics absente (classic est un mode). Paquets isolés, sans toucher aux catalogues. À raccorder ensuite comme compacte AWD, volant gauche, deux portes et hayon. Laisser ×1,38 au chargement du jeu.

[Base FIA 5466](https://historicdb.fia.com/car/ford-escort-rs-cosworth-1994), [PDF N puis A](https://historicdb.fia.com/sites/default/files/car_attachment/1601050201/homologation_form_number_5466_group_n.pdf). Pages PDF 14–15, fiche de base Ford valable le 1/1/93, photos trois-quarts, 1994,5 cm³, 5 places, 4211 = 807 + 2551 + 853 mm, largeurs aux axes 1735/1742. Volant gauche p.31. Ne pas importer les extensions compétition ni le poids minimal 1185 kg et les voies maximales N 1470/1487 de la page 1 comme valeurs de série.
[Source secondaire](https://en.wikipedia.org/wiki/Ford_Escort_RS_Cosworth) pour hauteur 1405, indique 1738 et 2552, priorité à la fiche pour les axes. Ford Heritage Vault sans brochure récupérée, Dimensions.com /element/ford-escort-rs-cosworth en 404. Bleu métallisé estimé. Manquent plan quatre vues coté, photos axiales appariées, sections et incidence de l’aileron. Recouvrement non certifié.

## Coque grise

FIA PDF p.32 pour le dessin trois-quarts et p.34 pour les deux positions de lame avant, choix rentrée. Jantes cinq branches, hypothèse 225/45 R16. Voies estimées 1465/1480. Axe x Blender positif vers le nez. Revoir les rendus avec DF_TEX=$PWD/assets/textures DF_OUT=/tmp/ec SPP=9 VIEWS=f,r,q,s,rq blender -b -P tools/blender/blend_cars.py -- ec.
Après examen, pavillon élargi, boucliers recentrés, pied de joues avancé, calandre et prises reprises, cinq branches et joints. BBX env. ±2,105, demi-largeur tôle 0,866, toit 1,405, plan supérieur 1,319 m. Contrôle visuel gris, sans validation métrique. Les pièces spoiler restent solidaires, tz nul comme les autres compactes sans hayon détachable. Inspecter encore les reflets des baies.

## Paquets isolés et essais

| Qualité | Triangles | DFV gzip (octets) | GLB (octets) | WHEELCLASH |
|---|---:|---:|---:|---:|
| Standard | 18 570 | 151 314 | 864 572 | 0 |
| xHigh | 122 570 | 824 835 | 3 839 320 | 0 |

Blender 4.3.2 Linux Cycles CPU. Contrôle du dépôt sur body puis nouvelle exécution en ajoutant sill, bumper, bumpr et trim à la liste locale de candidats (28 objets), zéro dans les deux qualités. Jantes à cinq branches pour Blender seulement, roues assemblées par le jeu à raccorder. Verre adouci, émission des phares réduite, essuie-glaces ajoutés. Volant en +Y Blender. Groupe part__spoiler__paint unique avec les supports.

Godot 4.7.2 headless, GLTFDocument.append_from_file puis generate_scene, comptage des faces des MeshInstance3D. Chromium headless, extrait inchangé de docs/index.html (vScale, loadVehicle et VSC), HTTP local sur les deux DFV. Même compte de triangles et un groupe spoiler partout. Longueur brute DFV 4,211 m, 5,81118 après vScale et dans les métadonnées générées par dfv_to_glb, qui applique déjà le facteur aux GLB.

Pour reproduire depuis la racine, mettre q=std puis q=xq, XQ=0 puis 1. Exécuter avec ces variables exportées dans un shell.
```sh
export DF_TEX=$PWD/assets/textures DF_VEXP=/tmp/data-$q DF_VEH=/tmp/pkg-$q IDS=ec
CHECKW=1 EXPORT=1 blender -b -P tools/blender/blend_cars.py -- ec
python tools/blender/pack_veh.py
python tools/dfv_to_glb.py "$DF_VEH" /tmp/glb-$q docs/tex
```
Les quatre fichiers seuls sont copiés sous docs/veh/{std,xq} et assets/vehicles/{,xq/}. À l’arrivée de Classics, ajouter les index, vehicles_meta.gd Standard, fiches, réglages AWD voiture, jantes, silhouettes, boutique, sélection et essais jeu des deux clients, y compris dégâts et caméra. Aucun test matériel Mac Intel ou iPhone.
