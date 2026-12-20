# La Tornade · ec · 1993

Base 050f853, branche feat/classics-escort-rs-cosworth. Catégorie Classics absente (classic est un mode). Paquets isolés, sans toucher aux catalogues. À raccorder ensuite comme compacte AWD, volant gauche, deux portes et hayon. Conserver ×1,38 dans vScale pour le Web et dans dfv_to_glb pour Godot.

[Base FIA 5466](https://historicdb.fia.com/car/ford-escort-rs-cosworth-1994), [PDF N puis A](https://historicdb.fia.com/sites/default/files/car_attachment/1601050201/homologation_form_number_5466_group_n.pdf). Pages PDF 14–15, fiche de base Ford valable le 1/1/93, photos trois-quarts, 1994,5 cm³, 5 places, 4211 = 807 + 2551 + 853 mm, largeurs aux axes 1735/1742. Volant gauche p.31. Ne pas importer les extensions compétition ni le poids minimal 1185 kg et les voies maximales N 1470/1487 de la page 1 comme valeurs de série.
[Source secondaire](https://en.wikipedia.org/wiki/Ford_Escort_RS_Cosworth) pour hauteur 1405, indique 1738 et 2552, priorité à la fiche pour les axes. Ford Heritage Vault sans brochure récupérée, Dimensions.com /element/ford-escort-rs-cosworth en 404. Bleu métallisé estimé. Manquent plan quatre vues coté, photos axiales appariées, sections et incidence de l’aileron. Recouvrement non certifié.

## Coque grise

FIA PDF p.32 pour le dessin trois-quarts et p.34 pour les deux positions de lame avant, choix rentrée. Jantes cinq branches, hypothèse 225/45 R16. Voies estimées 1465/1480. Axe x Blender positif vers le nez. Revoir les rendus avec DF_TEX=$PWD/assets/textures DF_OUT=/tmp/ec SPP=9 VIEWS=f,r,q,s,rq blender -b -P tools/blender/blend_cars.py -- ec.
Après examen, pavillon élargi, boucliers recentrés, pied de joues avancé, calandre et prises reprises, cinq branches et joints. BBX env. ±2,105, demi-largeur tôle 0,866, toit 1,405, plan supérieur 1,319 m. Contrôle visuel gris, sans validation métrique. Les pièces spoiler restent solidaires, tz nul comme les autres compactes sans hayon détachable. Inspecter encore les reflets des baies.

## Paquets isolés et essais

| Qualité | Triangles | DFV gzip (octets) | GLB (octets) | WHEELCLASH |
|---|---:|---:|---:|---:|
| Standard | 24 076 | 199 731 | 1 121 344 | 0 |
| xHigh | 129 028 | 887 851 | 4 150 696 | 0 |

Blender 4.3.2 Linux Cycles CPU. CHECKW=1 inclut pour ec les objets sill, bumper, bumpr, trim, ind et exh en plus des candidats communs. Zéro conflit sur 70 objets dans les deux qualités. Jantes à cinq branches pour Blender seulement, roues assemblées par le jeu à raccorder. Verre adouci, émission des phares réduite, essuie-glaces ajoutés. Volant en +Y Blender. Groupe part__spoiler__paint unique avec les supports.

Godot 4.7.2 headless, GLTFDocument.append_from_file puis generate_scene, comptage des faces des MeshInstance3D. Chromium headless, extrait inchangé de docs/index.html (vScale, loadVehicle et VSC), HTTP local sur les deux DFV. Même compte de triangles et un groupe spoiler partout. Longueur brute DFV 4,211 m, 5,81118 après vScale et dans les métadonnées générées par dfv_to_glb, qui applique déjà le facteur aux GLB.

Pour reproduire depuis la racine, mettre q=std puis q=xq, XQ=0 puis 1. Exécuter avec ces variables exportées dans un shell.
```sh
export DF_TEX=$PWD/assets/textures DF_VEXP=/tmp/data-$q DF_VEH=/tmp/pkg-$q IDS=ec
CHECKW=1 EXPORT=1 blender -b -P tools/blender/blend_cars.py -- ec
python tools/blender/pack_veh.py
python tools/dfv_to_glb.py "$DF_VEH" /tmp/glb-$q docs/tex
```
Les quatre fichiers seuls sont copiés sous docs/veh/{std,xq} et assets/vehicles/{,xq/}. À l’arrivée de Classics, ajouter les index, vehicles_meta.gd Standard, fiches, réglages AWD voiture, jantes, silhouettes, boutique, sélection et essais jeu des deux clients, y compris dégâts et caméra. Aucun test matériel Mac Intel ou iPhone.

## Reprise après inspection en grand

La planche emploie EC_STUDIO=1 (AgX, reflets des deux lampes de studio masqués pour lire le pare-brise). RX=1520 pour f,r et 880 pour q,rq, SPP=14, EC_GREY=1 pour les deux vues grises seulement. Les images grises et peintes utilisent les mêmes caméras. Logements des antibrouillards rentrés et texture des optiques recadrée après lecture de la première face grand format. Baguettes allongées, +8 triangles dans chaque qualité. Nouvelle conversion et essais sur les deux formats.

Pour poursuivre, rechercher en priorité une brochure Ford 1992–94 et deux photos axiales nivelées de la même routière. NetCarShow 1992/93 sans résultat exploitable et page 1994 générique. Aucun emprunt de pièce tardive. Les vues FIA p.14 et 32 ne permettent pas de mesurer les contours en projection orthogonale. Manquent notamment la hauteur des appuis, le profil du bord de fuite, la largeur du jour sous la traverse, les courbes des baies, du capot et des deux boucliers. IoU ≥ 0,985 par vue, moyenne ≤ 3 mm par pièce, médiane ≤ 2 mm et 90 % sous 10 mm non évaluables. Inspecter encore les transitions d’ailes et de montants sur un rendu zébré à plus d’échantillons avant validation définitive.

[Planche JPG](https://github.com/aqmtsoudage/Destruction-Fury/blob/feat/classics-escort-rs-cosworth/guides/vehicules/ec.jpg) · [Contrôles Blender](https://github.com/aqmtsoudage/Destruction-Fury/blob/feat/classics-escort-rs-cosworth/guides/vehicules/ec-controles.jpg). Quatre projections IDPASS à 270 px/m puis ONLY=body ZEBRA=1, f,q,rq. Le bruit des reflets limite la lecture fine. Aucun plan ni cliché source dans le dépôt.

## Nouvelle passe sur les faces · comparatif avec 24a9d5d

La vue A du PDF FIA p.14 et le détail p.34 guident les ouvertures et les lamelles, la vue B situe le macaron à droite de la serrure et montre le bombé de l’aileron. Éclair fictif argenté dans un ovale bleu, sans inscription. Avant attaché à grille, arrière sur tôle. Verres segmentés et bandeau de plaque. Les joues, lèvre basse et traverse haute restent groupées. Sommet de traverse ≈ 1,366 m estimé, remplace la première valeur de 1,319 m.

IoU indicatif du contour projeté sur **une photo en perspective** de trois-quarts arrière, de 0,8793 à 0,8950. Même masque manuel et même caméra avant et après. L'essentiel du gain vient du galbe et des joues, pas des détails intérieurs à la silhouette. Incertitudes sur les pneus dans l’ombre, la focale, la hauteur du point de vue et les contours flous. Ne pas comparer ce chiffre au seuil orthographique du dépôt. Les quatre IoU sur plan restent indéterminés.

Reproduction hors dépôt, p.14 rendue par pdftoppm -scale-to 3000 -jpeg, recadrage 910x590+1140+900, largeur 610. VIEWS=camA IDPASS=1, masque alpha > 127 sur 610 × 395. CAM_camA vaut
-7.3523758701014446,-3.6039312821423986,0.666246320515404,0,0,0.666246320515404,68.59384958404581,610,395,0.19196433494784018,-0.11590549970789735,-0.008263711737232858

En décalant la projection de −4 à +4 px sur les deux axes (81 translations communes aux deux rendus), le gain reste compris entre 0,0115 et 0,0174. Ce test ne couvre ni l'incertitude sur le modèle de caméra ni celle du tracé.

[Planche des détails](https://github.com/aqmtsoudage/Destruction-Fury/blob/feat/classics-escort-rs-cosworth/guides/vehicules/ec-details.jpg). Au jalon da9a44a, les paquets avaient 54 groupes au lieu de 45. Surcoût du Standard de 3 522 triangles et 31 876 octets DFV, xHigh de 6 326 triangles et 56 158 octets DFV. Aucun relevé de performances sur appareil. Les groupes ecblue sont présents dans grille et static. Le contrôle par GLTFDocument et loadVehicle retrouve les valeurs du tableau et un seul aileron.

## Profils et calandres · passe après da9a44a

Prises haute et basse à double rebord, lamelles à retour en L. Reprise des épaules, du toit, des vitrages, des rétroviseurs et des deux plans d’aileron. Seuils élargis aux ailes, moulures inclinées et répétiteurs. Empattement, voies, pneumatiques et échelle inchangés. Traverse supérieure autour de 1,393 m, estimation visuelle. Pas de nouvel emprunt de millésime.

Comparatif sur la silhouette entière de la vue B FIA p.14 (même masque manuel de 610 × 395 que précédemment, pneu et ombres difficiles à séparer). Les deux modèles ont été rendus à caméra identique dans chaque ligne.

| Caméra | da9a44a | Nouvelle géométrie |
|---|---:|---:|
| Initiale du jalon précédent | 89,50 % | 90,75 % |
| Recalée en perspective | 91,17 % | 95,09 % |

La deuxième caméra est ajustée numériquement sur les triangles projetés de versions intermédiaires, puis figée avant la dernière passe. Modèle sténopé, focale, pose, roulis et décentrement libres, aucune déformation de la photo ni du modèle à la mesure. La vue de réglage sert aussi au calcul de l’IoU. Ce score ne mesure donc pas la précision sur une autre photo. Pour refaire les rendus Blender utiliser IDPASS=1 VIEWS=camA avec

`CAM_camA=-6.770997463273913,-2.9523365694320853,0.8791132286524375,0,0,0.8791132286524375,63.43130585191731,610,395,-0.8936666617499016,-0.12205637232958846,-0.05665335353434568`

Sensibilité à 81 translations communes des rendus de −4 à +4 px sur les deux axes. Gain toujours positif de 1,18 à 4,47 points. Score final de 91,67 à 95,24 %. L’objectif de 95 % est atteint sur la projection recalée uniquement. Aucune certification des quatre orthographies sans plan de référence. Les masques et les photos restent hors dépôt.

## Paquets finaux et contrôle des pneus

[Comparatif du profil et de la calandre](https://github.com/aqmtsoudage/Destruction-Fury/blob/feat/classics-escort-rs-cosworth/guides/vehicules/ec-profil.jpg). La passe b15cf68 laissait la ligne basse de caisse remonter trop tôt. À hauteur du bouclier, les rayons de skin_loft atteignaient des surfaces trop reculées. Avant correction le test élargi détectait 154 intersections en Standard et 118 en xHigh. La station ajoutée à 235 mm du nez maintient le bas à 154 mm sur l’avant. Le contrôle élargi est maintenant activé par ec_spec, avec les mêmes critères pour tous les autres véhicules. Vérification du profil par VIEWS=s, RX=880 et SPP=14, éclairage EC_STUDIO=1.

Les paquets contiennent 57 groupes. Par rapport à da9a44a, +1 976 triangles et +16 302 octets de DFV Standard, +124 triangles et +5 681 octets de DFV xHigh. Le tableau en tête donne les derniers résultats. L’IoU avec la caméra initiale passe de 90,77 % à 90,75 % après correction du bouclier. Pas de changement des catalogues.

Les quatre fichiers livrés sont ceux chargés sous Godot 4.7.2 et Chromium en isolation, vérifiés par cmp. À la régénération avec CHECKW étendu intégré, les en-têtes JSON sont identiques, les différences de données sont limitées au groupe intérieur helmet (mêmes positions de sommets à permutation près). Les tailles gzip peuvent donc varier légèrement.
