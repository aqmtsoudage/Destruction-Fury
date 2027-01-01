# La Tornade · ec · 1993

Raccordée le 22 décembre 2026 dans Classics, jouable sur Web et Godot (PR 127). Compacte sportive trois portes, quatre cylindres turbo, transmission intégrale routière, volant à gauche, cinq rapports. Échelle ×1,38 appliquée une seule fois, au chargement sur le Web et dans dfv_to_glb pour Godot : 4,211 m → 5,811 m.

## État livré

Caisse du 22 décembre 2026 conservée ; coque étanche, moteur, habitacle, dessous et vue cockpit ajoutés le 1er janvier 2027.

| | Avant | Après | Plafond |
|---|---:|---:|---:|
| Triangles, Standard | 40 173 | 51 851 | 50 000 (tolérance 2 000) |
| Triangles, xHigh | 104 990 | 149 458 | 200 000 (150 000 visés) |
| Objets / matières | 52 / 18 | 55 / 25 | 55 / 25 |
| Habitacle et portes, Standard / xHigh | 2 588 / 4 696 | 7 399 / 22 156 | |
| Moteur, Standard / xHigh | 0 / 0 (moteur commun) | 2 639 / 18 390 | |
| Coque, cadres et doublures, Standard / xHigh | 0 / 0 | 6 740 / 13 118 | |
| DFV gzip, Standard / xHigh (octets) | 382 990 / 943 184 | 530 933 / 1 403 070 | |
| GLB, Standard / xHigh (octets) | 1 656 356 / 3 610 440 | 2 378 752 / 5 713 664 | |
| Vue cockpit | poste commun | propre au modèle : 14 831 triangles, 328 165 octets gzip | |

La tolérance du Standard (1 851 triangles utilisés) sert à garder la tôle visible (18 758 triangles) telle quelle. La réserve xHigh au-dessus de 150 000 n'est pas entamée.

## Coque, moteur et habitacle

Code : bloc `ECI` de `tools/blender/blend_cars.py`, fiche `ec` de `tools/blender/habitacle_ck.py`.

- **Coque** : `eci_coque`, `eci_demibloc`, `eci_cadres`, `eci_joints`, `eci_doublure`, `eci_volet`, `eci_malle`. Les pieds de l'aileron et des rétroviseurs, qui entraient dans la voiture, sont coupés sous la tôle par `eci_rogne` : rien ne bouge dehors. `eci_baguettes` coupe les baguettes de flanc au joint de porte.
- **Moteur** (`eci_moteur`) : quatre cylindres en ligne posé en long à l'avant, 1 993 cm³, double arbre, 16 soupapes, turbocompresseur Garrett hybride T3/T04B, échangeur, injection Weber-Marelli, boîte MT75 à cinq rapports, transmission intégrale permanente 34/66. Sources : [Wikipedia](https://en.wikipedia.org/wiki/Ford_Escort_RS_Cosworth), [evo](https://www.evo.co.uk/ford/ford-escort-rs-cosworth/18710/ford-escort-rs-cosworth-history-specs-and-buying-guide), [Car & Classic](https://www.carandclassic.com/buyer-guides/ford-escort-rs-cosworth-models-and-specs). [WhichCar](https://whichcar.com.au/features/1992-ford-escort-rs-cosworth-quick-history-lesson) annonce une boîte T5 : non retenu.
- **Dessous** (`eci_dessous`) : carter, différentiel avant, boîte de transfert, arbre, ligne, différentiel arrière, bras tirés et réservoir ; il remplace le châssis commun (`UBOWN` web, `OWN_UNDER` Godot).
- **Habitacle** : `eci_sieges`, `eci_planche`, `eci_cadran`, `eci_volant`, `eci_console`, `eci_garnitures`, `eci_divers`, `eci_pilote`. Photos de trois voitures de 1992 et 1993 vendues sur Bring a Trailer (1992-ford-escort-rs-cosworth-5 et -6, 1993-ford-escort-rs-cosworth-15), hors dépôt.
- **Passages de roue** : logement du ressort creusé dans chaque joue (`eci_dessous`), sinon le ressort commun aux voitures perce la garniture ; contremarche du plancher à 10 cm du pneu arrière et arrondi avant plus plein (superellipse, exposant 2,6), pour qu'une roue avancée et inclinée par un choc n'entre pas dans l'habitacle (`eci_coque`).
- **Économies** (`eci_alleger`) : faces enfouies retirées par lancer de 48 rayons.

**Estimé, faute de photo :** face arrière du moteur, tracé des faisceaux, profondeurs de l'habitacle. La barre anti-rapprochement et la soupape de décharge des voitures photographiées sont des accessoires : omises.

## Contrôles de la coque, du moteur et de l'habitacle

[Planche avant / après](vehicules/ec-interieur.jpg). Détail des essais : `log.md`, entrée du 1er janvier 2027.

- `etancheite_web.js`, Standard et xHigh, tirages 4242, 1111 et 7777 : 78 mesures à OK. Au pire 0,71 ‰ (épave, 1,5 admis) et 0,05 ‰ ailes retirées.
- Silhouettes avant et après : IoU de 0,99988 au moins sur les trois projections (xHigh).
- Garde sous le capot fermé : 10,5 mm en Standard, 11,0 mm en xHigh. WHEELCLASH et `vide` : 0.
- Bancs `enfoncement`, `mains`, `miroirs`, `pilote`, `vitres_portes`, `cockpit_fit`, `cockpit_match`, `crush_box`, `roof_crush`, lots et échappement : OK dans les deux jeux.

**Restent ouverts, dans le code commun :**

- Web, Low et vues lointaines : l'habitacle `int` n'est jamais construit, donc une vitre ou un hayon parti montre une cabine vide (aussi `g1` et `ht`).
- Chocs avant : le vase d'expansion et son bouchon, hors de la boîte rigide du moteur, s'étirent avec la tôle.
- Aucune mesure sur appareil réel.

## Recouvrement sur plan coté

Plan : aperçu public du dessin 7506 de the-blueprints.com, « Ford Escort RS Cosworth 1992-1996 », quatre vues, recalé sur 807 + 2 552 + 852 = 4 211 mm, 1 738 mm et 1 405 mm. Aperçu tramé d'environ 5,7 mm par pixel, soit ±2 à 3 mm de lecture. Fichier payant non acheté ; ni plan ni photo dans le dépôt. Formes contrôlées sur six photos Wikimedia Commons.

| Vue | IoU avant | IoU livré | Seuil |
|---|---:|---:|---:|
| Profil | 0,9191 | 0,9894 | 0,985 |
| Face | 0,9512 | 0,9925 | 0,985 |
| Dos | 0,9507 | 0,9886 | 0,985 |
| Dessus | 0,9788 | 0,9921 | 0,985 |

Pièces intérieures : 85 courbes (vitres, joints, optiques, calandre, prises d'air, ouïes, boucliers, feux, plaque, aileron). Écart moyen 2,05 mm, 97,2 % des points sous 10 mm, 66 courbes à 3 mm ou moins et 84 à 6 mm ou moins.

Écarts restants : arête du hayon sous l'aileron bas 8,9 mm, fin de la découpe d'échappement 6,0 mm, bas de l'aileron 5,6 mm, contour du pare-brise de face 5,4 mm, antibrouillard de profil 5,1 mm. La vue de dessus du plan ne dessine pas l'aileron haut, qui cache la lunette sur le modèle : lunette non mesurable de dessus. Sa largeur suit la vue arrière et les photos, environ 6 cm de plus en bas que la vue de dessus. Cinq lignes cachées ou ambiguës non mesurées ; antenne hors des silhouettes.

## Réglages

| Réglage | Valeur | Origine |
|---|---|---|
| Longueur, largeur, empattement | 4,211 / 1,742 / 2,551 m | fiche FIA 5466 |
| Masse | 1 275 kg | [Zeperfs](https://zeperfs.com/fiche509-ford-escort-v-rs-cosworth.htm), poids DIN |
| Couple | 304 N·m à 3 500 tr/min ; le couple en jeu en découle ([Véhicules](agents/vehicules.md)) | [Motor.es](https://www.motor.es/noticias/ford-escort-rs-cosworth-historia-202064507.html) ; Zeperfs donne 290 à 300 selon la version |
| Pont | 3,62 | [Rallycars](https://rallycars.com/cars/ford-escort-rs-cosworth/escort-rs-cosworth-street-version/myspecs) |
| Boîte | 3,61 / 2,08 / 1,36 / 1,00 / 0,83 | [Sunspeed](https://sunspeed.com/cospec1.html) ; Rallycars concorde au millième |
| Transmission | intégrale, 34 % avant et 66 % arrière, affichée « Intégrale » | répartition du modèle réel, non sourcée |
| Jante | cinq branches, rim_ec.jpg | jante modelée, cuite par jante.py ; jante commune en Fury |

Aileron : une seule pièce, deux plans et support central (1 916 triangles). Il suit la tôle aux petits chocs arrière (4 et 8) et s'arrache d'un bloc aux chocs forts. L'aileron de la boutique le remplace au lieu de le traverser (KITSP sur le Web, OWN_WING dans Godot).

Contrôles en jeu, résultats et limites : entrées « La Tornade (ec) » de log.md. Restent ouverts : aucune mesure sur appareil réel, pas de son de turbo propre. La fiche du menu est composée avec le modèle affiché par le jeu, sans rendu studio.

Les sections suivantes sont l'historique de la modélisation ; elles décrivent l'ancienne caisse, sans plan coté.

## Sources

[Base FIA 5466](https://historicdb.fia.com/car/ford-escort-rs-cosworth-1994), [PDF N puis A](https://historicdb.fia.com/sites/default/files/car_attachment/1601050201/homologation_form_number_5466_group_n.pdf). Pages PDF 14–15, fiche de base Ford valable le 1/1/93, photos trois-quarts, 1994,5 cm³, 5 places, 4211 = 807 + 2551 + 853 mm, largeurs aux axes 1735/1742. Volant gauche p.31. Ne pas importer les extensions compétition ni le poids minimal 1185 kg et les voies maximales N 1470/1487 de la page 1 comme valeurs de série.
[Source secondaire](https://en.wikipedia.org/wiki/Ford_Escort_RS_Cosworth) pour hauteur 1405, indique 1738 et 2552, priorité à la fiche pour les axes. Ford Heritage Vault sans brochure récupérée, Dimensions.com /element/ford-escort-rs-cosworth en 404. Bleu métallisé estimé. Manquent plan quatre vues coté, photos axiales appariées, sections et incidence de l’aileron. Recouvrement non certifié.

## Coque grise

FIA PDF p.32 pour le dessin trois-quarts et p.34 pour les deux positions de lame avant, choix rentrée. Jantes cinq branches, hypothèse 225/45 R16. Voies estimées 1465/1480. Axe x Blender positif vers le nez. Revoir les rendus avec DF_TEX=$PWD/assets/textures DF_OUT=/tmp/ec SPP=9 VIEWS=f,r,q,s,rq blender -b -P tools/blender/blend_cars.py -- ec.
Après examen, pavillon élargi, boucliers recentrés, pied de joues avancé, calandre et prises reprises, cinq branches et joints. BBX env. ±2,105, demi-largeur tôle 0,866, toit 1,405, plan supérieur 1,319 m. Contrôle visuel gris, sans validation métrique. Les pièces spoiler restent solidaires, tz nul comme les autres compactes sans hayon détachable. Inspecter encore les reflets des baies.

## Paquets isolés et essais (révision précédente, sous Blender 4.3.2)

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

[Planche JPG](vehicules/ec.jpg) · [Contrôles Blender](vehicules/ec-controles.jpg). Quatre projections IDPASS à 270 px/m puis ONLY=body ZEBRA=1, f,q,rq. Le bruit des reflets limite la lecture fine. Aucun plan ni cliché source dans le dépôt.

## Nouvelle passe sur les faces · comparatif avec 24a9d5d

La vue A du PDF FIA p.14 et le détail p.34 guident les ouvertures et les lamelles, la vue B situe le macaron à droite de la serrure et montre le bombé de l’aileron. Éclair fictif argenté dans un ovale bleu, sans inscription. Avant attaché à grille, arrière sur tôle. Verres segmentés et bandeau de plaque. Les joues, lèvre basse et traverse haute restent groupées. Sommet de traverse ≈ 1,366 m estimé, remplace la première valeur de 1,319 m.

IoU indicatif du contour projeté sur **une photo en perspective** de trois-quarts arrière, de 0,8793 à 0,8950. Même masque manuel et même caméra avant et après. L'essentiel du gain vient du galbe et des joues, pas des détails intérieurs à la silhouette. Incertitudes sur les pneus dans l’ombre, la focale, la hauteur du point de vue et les contours flous. Ne pas comparer ce chiffre au seuil orthographique du dépôt. Les quatre IoU sur plan restent indéterminés.

Reproduction hors dépôt, p.14 rendue par pdftoppm -scale-to 3000 -jpeg, recadrage 910x590+1140+900, largeur 610. VIEWS=camA IDPASS=1, masque alpha > 127 sur 610 × 395. CAM_camA vaut
-7.3523758701014446,-3.6039312821423986,0.666246320515404,0,0,0.666246320515404,68.59384958404581,610,395,0.19196433494784018,-0.11590549970789735,-0.008263711737232858

En décalant la projection de −4 à +4 px sur les deux axes (81 translations communes aux deux rendus), le gain reste compris entre 0,0115 et 0,0174. Ce test ne couvre ni l'incertitude sur le modèle de caméra ni celle du tracé.

[Planche des détails](vehicules/ec-details.jpg). Au jalon da9a44a, les paquets avaient 54 groupes au lieu de 45. Surcoût du Standard de 3 522 triangles et 31 876 octets DFV, xHigh de 6 326 triangles et 56 158 octets DFV. Aucun relevé de performances sur appareil. Les groupes ecblue sont présents dans grille et static. Le contrôle par GLTFDocument et loadVehicle retrouve les valeurs du tableau et un seul aileron.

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

[Comparatif du profil et de la calandre](vehicules/ec-profil.jpg). La passe b15cf68 laissait la ligne basse de caisse remonter trop tôt. À hauteur du bouclier, les rayons de skin_loft atteignaient des surfaces trop reculées. Avant correction le test élargi détectait 154 intersections en Standard et 118 en xHigh. La station ajoutée à 235 mm du nez maintient le bas à 154 mm sur l’avant. Le contrôle élargi est maintenant activé par ec_spec, avec les mêmes critères pour tous les autres véhicules. Vérification du profil par VIEWS=s, RX=880 et SPP=14, éclairage EC_STUDIO=1.

Les paquets contiennent 57 groupes. Par rapport à da9a44a, +1 976 triangles et +16 302 octets de DFV Standard, +124 triangles et +5 681 octets de DFV xHigh. Le tableau de la section « Paquets isolés et essais » donne les résultats de cette passe. L’IoU avec la caméra initiale passe de 90,77 % à 90,75 % après correction du bouclier. Pas de changement des catalogues.

Les quatre fichiers livrés sont ceux chargés sous Godot 4.7.2 et Chromium en isolation, vérifiés par cmp. À la régénération avec CHECKW étendu intégré, les en-têtes JSON sont identiques, les différences de données sont limitées au groupe intérieur helmet (mêmes positions de sommets à permutation près). Les tailles gzip peuvent donc varier légèrement.
