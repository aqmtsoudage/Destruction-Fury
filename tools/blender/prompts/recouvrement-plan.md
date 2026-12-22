# Recouvrement du plan coté

Lire [le bloc commun](commun.md) si la tâche utilise Blender. Choisir uniquement les modules correspondant à la mission. Les règles et les références d'origine sont conservées.

## Module Recouvrement du plan coté (voitures, 4x4 et SUV)

Utilisation : coller le bloc commun, puis ce module, en remplaçant `<ID>` par l'identifiant du véhicule dans le jeu. À lancer sur un véhicule déjà modélisé (module Modélisation d'un véhicule) dont le plan coté est disponible, puis à répéter après chaque passe de correction.
Référence : Porsche 911 Carrera (992) « Fusée », SPEC0 `rc` (commits 161130d, cf128e5, 7519cde, f77b3ee), refaite en passes successives : photos, profil et phares d'après le plan, correction des écarts, recouvrement des lignes intérieures, courbes du capot.

```
Cible : faire coïncider le véhicule <ID> avec son plan coté, d'abord les silhouettes, puis, pièce par pièce, les lignes intérieures du dessin : phares, calandre, entrées d'air, pare-chocs, jupes, vitrages, pare-brise, lunette, joints d'ouvrants, poignées, rétroviseurs, feux, échappements, becquet.
Pourquoi : quand on superpose le dessin, un contour extérieur propre ne suffit pas : si le phare, la calandre ou la vitre ne tombent pas sur le trait, on le voit tout de suite. L'écart se mesure donc en millimètres, pièce par pièce, et pas à l'œil. Tout se mesure sur des rendus Blender, sans passer par le jeu.

1. Le plan dans le repère du modèle
- Les traits du SVG (contours et détails) sont des courbes, numérotées par vue dans l'ordre du fichier : profil, face, arrière, dessus. Passe-les dans le repère de blend_cars.py (x vers le nez, origine au milieu de la longueur hors tout, y à gauche, z en haut, sol à z = 0) : profil (x, z), face et arrière (y, z), dessus (x, y), en mètres.
- Échelle : unités du dessin par mètre = empattement du dessin (entre les centres des roues) / empattement officiel. Contrôle ensuite la longueur, la largeur et la hauteur du contour.
- Recale le plan sur les cotes officielles (« plan recalé ») : un facteur sur y et sur z pour retomber sur la largeur et la hauteur officielles, puis, en avant de l'essieu avant et en arrière de l'essieu arrière, un étirement linéaire en x (cote officielle / cote du dessin) pour que les porte-à-faux soient les porte-à-faux officiels. Un dessin est rarement exact à 1 % : mesure le recouvrement du plan brut et du plan recalé ; l'écart entre les deux vient du dessin, pas du modèle.
- Le fichier du plan n'est jamais commité. Les courbes utiles sont relevées en mm entiers et simplifiées (Douglas-Peucker, tolérance 0,4 mm), puis placées dans un bloc de données du script (PLC dans blend_cars.py : clé « vue + indice » comme front8 ou top5, lue par PL('front8')). Les pièces posées sur la caisse se construisent directement sur ces courbes.

2. Rendus de mesure (strictement orthographiques)
- ORTHO=1 PPM=400 : caméras orthographiques cam1 (profil droit, nez à droite), cam2 (face), cam3 (arrière) et cam4 (dessus, nez à droite), fond transparent, à la même échelle que le plan. L'image fait 6 m de large en profil et en dessus, 2,6 m en face et en arrière. Exemple : VIEWS=cam1,cam2,cam3,cam4 CAM_cam1="0,-300,0.65,0,0,0.65,1800,2400,1000" CAM_cam2="300,0,0.65,0,0,0.65,4154,1040,720" CAM_cam3="-300,0,0.65,0,0,0.65,4154,1040,720" CAM_cam4="0,-0.05,300,0,0,0,1800,2400,1000" (position, point visé, focale ignorée en ORTHO, largeur et hauteur en pixels).
- IDMAP=1 IDHIDE=lens PPM=800 SPP=1 : vue d'identifiants. Chaque couple (objet, matériau) est rendu en couleur unie, avec une légende idlegend.json (couleur → « objet|matériau »), le verre des optiques écarté pour voir ce qu'il y a derrière. ONLY=body rend la coque seule.
- Les scripts de mesure (IoU, table des écarts, planches) ne sont pas dans le dépôt : écris-les avec numpy, Pillow ou OpenCV dans ton répertoire de travail ; seuls les rendus (ORTHO, IDMAP, ONLY) sont dans blend_cars.py.

3. Silhouettes
- IoU = (masque alpha du rendu ∩ polygone plein du contour du plan recalé, tracé sur les mêmes pixels) / union, sur les quatre vues. Objectif : au moins 0,985 sur chaque vue.
- Avant de toucher à la coque, cherche où se trouve l'écart (colonnes et lignes où le masque dépasse ou manque). Causes fréquentes : pneus (le plan donne la largeur et la voie de chaque essieu, le jeu n'a qu'un pneu par véhicule : règle largeur et voie visuelles du rendu seulement, wva et tcr), rétroviseurs, lame et lèvre avant, bas de caisse, becquet, profil de lunette.

4. Lignes intérieures
- Table de correspondance : pour chaque courbe utile du plan (vue, indice), la ou les clés « objet|matériau » dont le bord doit tomber sur elle (plusieurs jeux = union ; au besoin, une portion de la courbe seulement). Écarte les courbes qui ne désignent aucune pièce (cotations, lignes de sol, reflets). Une courbe n'est mesurée que dans sa propre vue.
- Mesure sur la vue d'identifiants à 800 px/m (1 px = 1,25 mm) : bord de l'union des pièces, carte des distances (distance L2), courbe rééchantillonnée tous les 1,5 px, puis moyenne, p90 et maximum en mm par courbe. Table triée par écart.
- Objectifs : écart moyen d'au plus 3 mm sur chaque pièce principale ; médiane de toutes les courbes d'au plus 2 mm ; au moins 90 % des courbes sous 10 mm ; chaque exception expliquée (plan contradictoire entre deux vues, pièce absente du modèle, trait d'arche qui continue sous le bas de caisse). Fusée : médiane 1,9 mm, 55 courbes sur 108 sous 2 mm, 107 sous 10 mm (moyenne 2,8 mm).
- Planches de contrôle, à montrer à chaque itération, une par vue (face, arrière, profil, dessus) : rendu ombré à 800 px/m avec les courbes du plan en cyan (liseré noir dessous), gros plans par zone, numéro de la courbe et écart mesuré en légende.

5. Corriger
- Commence par les plus grands écarts. Pour une courbe : repère la pièce (vue d'identifiants avec les courbes numérotées, zoom sur la zone) et la fonction qui la crée, puis corrige à la source :
  - pièces plaquées sur la caisse (phare, calandre, grille, plaque, feu, échappement, évent) : ypatch, ystrip, yring (face et arrière : contour (y, z) projeté le long de x), cpatch avec poly, lamp3 ; le contour est la courbe PL(k), pas un contour tracé à la main ;
  - joints, plis, lignes d'ouvrants : seam_side, seam_top, seam_face le long de la courbe (sm lisse le tracé ; seamsplit coupe le ruban aux trous du tir de rayons et aux sauts de x, sans corde dans le vide) ; pas de rainure générique absente du plan (nogroove) ;
  - joints sur surfaces rasantes (angles arrière, bas de caisse) : variante conforme de seam_side et seam_top (cseam, cseam_side, cseam_top) : largeur constante dans le plan tangent, ruban décalé le long de la normale lissée, coupé aux tirs ratés ; une projection rasante déchire les rubans ;
  - phare : contour 3D de compromis entre les boucles de la face, du dessus et du profil (lamp3d), car les trois vues ne décrivent jamais exactement le même contour ;
  - vitrages : la coque passe par le contour du vitrage (gfl pour les vitres latérales ; wssw, crown, crownx et hcap pour le pare-brise), le verre se pose sur une surface lissée (gsurf, wspatch), la lunette suit ses courbes de face et de dessus ;
  - rétroviseurs : coque balayée (mirror_swept) et pied (mirror_foot) sur les boucles du dessus et du profil ;
  - volumes (capot, ailes, épaules, toit) : fonctions de profil du SPEC (topx, beltx, botx, widx, hoodf, deckf) ; le nez et le capot forment une seule surface lisse (B-spline, nosef), pas des pièces juxtaposées.
- Après chaque lot : relance les quatre recouvrements de silhouette (modifier la coque déplace les silhouettes), puis la table des courbes. Garde un changement seulement s'il améliore sans dégrader le reste. Régressions rencontrées : plafond de capot (hcap) qui abaissait le pont arrière de 11 cm, cordes de ruban au coin d'une face.
- Courbes galbées (capot, ailes, épaules, toit) : juge-les au rendu zébré, coque seule (ONLY=body) sous un ciel à bandes noires et blanches (texture Wave, motif Bands, profil Saw, échelle 1,3 à 1,6), de face, de trois-quarts avant et de trois-quarts arrière. Des bandes cassées ou ondulées signalent une surface bosselée : à reprendre avant de montrer quoi que ce soit.
- Plan contradictoire entre deux vues (Fusée : pointe du vitrage latéral à x = 0,49 au profil et 0,555 au-dessus, joint aile / bouclier) : mesure chaque courbe dans sa vue, retiens un compromis 3D, liste l'écart. Ne déforme pas la caisse pour une seule vue. Une déformation qui rapproche les deux vues est acceptable : X5 M, pied de pare-brise plat en face mais cintré de 24 cm en dessus, coque creusée aux angles du cowl par le crochet hullfix du SPEC (cowl_x3), contour vu de dessus passé de 20 à 12,5 mm d'écart médian sans dégrader la face.
- Une pièce vue sur les photos mais absente du plan (capteurs de stationnement) reste sur le modèle, signalée comme telle.

6. Fin d'itération
- Données du jeu et export : points 6 et Vérification du module Modélisation (CHECKW=1, WHEELCLASH 0, EXPORT=1 puis XQ=1, pack_veh.py, dfv_to_glb.py). Pour refaire <ID> seul : exporte <ID> en Standard puis XQ, empaquette avec IDS=<ID> et DF_VEH=docs/veh/std ou docs/veh/xq, convertis uniquement <ID> (guide Véhicules). Chaque paquet gzip contient DFV1 : signature « DFV1 », longueur du JSON d’en-tête sur 4 octets, JSON {"v":[{"id","b",…}]}, bloc binaire au décalage b. Seuls <ID>.glb (std et XQ), <ID>.dfv.gz (std et XQ), les lignes de <ID> dans vehicles_meta.gd et la silhouette de carte (docs/index.html, scripts/ui/silhouettes.gd) doivent changer. Modifier index.json uniquement pour un ajout ou une suppression de véhicule.
- Fusion de main : conserver les paquets des autres véhicules dans les deux qualités ; si l’identifiant travaillé a changé, réexporter uniquement cet ID depuis la version fusionnée. Conflits possibles dans blend_cars.py (garde les deux côtés ; les ajouts propres à un véhicule passent par des clés de SPEC, pour que les autres véhicules restent identiques). Vérifie qu’aucun autre véhicule n’a changé : refais-en plusieurs avec le script fusionné et compare leur géométrie à celle de leur paquet (positions en int16 × 2048 relatives au pivot p du groupe, triées : l’ordre des sommets, l’occlusion et le groupe « int|helmet » changent d’une exécution à l’autre, même sans modification).
- Message de commit : recouvrement des quatre silhouettes (avant / après), statistique des courbes (médiane, nombre sous 2, 4 et 10 mm), ce qui est corrigé, données du jeu, sources, écarts restants (courbe, mm, cause). Ni photos ni plan dans le dépôt.
```
