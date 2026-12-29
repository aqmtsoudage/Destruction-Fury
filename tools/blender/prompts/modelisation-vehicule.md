# Modélisation fidèle d'un véhicule

Lire obligatoirement [le bloc commun](commun.md), [les références de réalisations](references-vehicules.md), [le guide d'intégration véhicules](../../../guides/agents/vehicules.md) et, pour voitures, 4x4 et SUV, [le protocole de recouvrement](recouvrement-plan.md). Les noms de fonctions, commandes, seuils et vérifications restent ceux du prompt d'origine.

## Photographies axiales et planche véhicule

### Le millésime cible ne borne pas la recherche

Garder le millésime, la version et le marché demandés comme cible du modèle. Pour les photos, brochures et plans, commencer par les années voisines de la même phase, puis élargir autant que nécessaire. Vérifier la compatibilité **pièce par pièce** avant de transposer une référence : les volumes et cotes confirmés communs sont réutilisables ; optiques, boucliers, jantes, finitions ou accessoires d'une autre phase ne le sont pas sans preuve. Documenter les sources retenues et les écarts encore incertains. L'année d'une première immatriculation, d'une photo ou d'un dessin ne suffit pas à identifier la phase. Ne pas changer le millésime cible pour l'adapter à une source et ne pas certifier un recouvrement sur un dessin dont la version ou l'échelle est incertaine.

Appliquer cette méthode à toute création ou refonte 3D de véhicule ; voir [les cas BMW M3 E30, Supercinq et Golf I GTI](references-vehicules.md#classics--références-pour-les-deux-faces-et-la-planche).

1. **Réunir une vraie photo de face et une de dos**, si possible de la même voiture, d'origine et du bon millésime. Choisir les vues les plus centrées, de niveau et peu déformées ; noter les écarts de phase, la perspective et les modifications visibles. Utiliser les cotes et le plan indépendant pour les mesures ; les rapports tirés d'une photo orientent les formes, ils ne certifient pas des millimètres ni l'IoU.
2. **Reconstituer le cadrage photo pour corriger**, puis produire deux rendus studio dans l'axe du véhicule, avant et arrière. Sur la face, contrôler l'implantation et le relief des optiques, de la calandre et des boucliers ; au dos, contrôler les coins d'ailes, les feux, le bandeau, le hayon ou le coffre et les retours du pare-chocs. Contrôler aussi les raccords en trois-quarts, pour éviter de réussir seulement la projection de face. Utiliser le gris neutre avant la couleur. Si une vue manque, documenter le manque et poursuivre les contrôles possibles.
3. **Remettre une planche finale par véhicule** (exemple actuel : [`g1`](../../../guides/vehicules/g1.jpg), avec habitacle, moteur et coque), réalisée avec les rendus Blender du dernier état vérifié : en-tête avec surnom, identifiant, modèle et millésime ; grandes vues avant et arrière ; grille de trois-quarts avant/arrière en gris à gauche et en matières finales à droite, avec cadrage, focale et éclairage identiques entre colonnes. Indiquer en pied les triangles Standard/xHigh, `WHEELCLASH`, l'échelle et les limites (studio ≠ jeu, teinte estimée ou recouvrement non certifié). Livrer un JPG lisible sur téléphone comme fichier téléchargeable si possible, et les contrôles détaillés séparément. Ne pas remplacer les rendus finaux par les photos sources, ni commiter ces photos : elles restent en référence hors dépôt.

## Module Modélisation d'un véhicule (copie d'un modèle réel)

Utilisation : coller le bloc commun, puis ce module en remplaçant `<MODÈLE>` par le véhicule voulu (marque, modèle, génération, carrosserie, version), par exemple « Volkswagen Golf IV R32 3 portes (2002-2004) », et `<ID>` par l'identifiant du véhicule dans le jeu.

Consulter les [exemples de référence](references-vehicules.md) avant de modéliser. **Consigne à suivre pour une création ou une reprise complète : [véhicule de référence, La Gouaille `g1`](vehicule-de-reference.md)**, référence actuelle pour l'extérieur, l'intérieur, l'étanchéité et le moteur (attendus par domaine, ordre des étapes, nouveautés à reprendre, contrôles). Autre cas détaillé, sur une caisse à reprendre : [Lamborghini Urus « Savane »](references-vehicules.md#lamborghini-urus--savane---reprise-complète-sur-plan-et-photos).

```
Cible : refaire le véhicule <ID> de tools/blender/blend_cars.py pour qu'il reproduise fidèlement <MODÈLE> : formes, proportions et accessoires.
Pourquoi : les joueurs reconnaissent une voiture à sa silhouette et à ses proportions avant ses détails ; une erreur d'empattement ou de hauteur de vitrage se voit tout de suite.

1. Photos de référence (recherche sur le web autorisée en permanence)
- Cherche sur tout le web, pas seulement sur Wikimedia Commons : photos de presse et site du constructeur, essais de la presse automobile, annonces de véhicules, sites spécialisés, Wikimedia Commons. Recherche web et téléchargement des photos sont autorisés sans me demander.
- Cherche des photos du modèle exact (bonne génération, bonne carrosserie, bonne phase) : profil strict, face, arrière, trois-quarts avant et arrière, gros plans (optiques, feux, calandre, pare-chocs, jupes, jantes).
- Préfère les photos nettes, en grande taille, prises de loin, bien de face ou bien de profil (moins de déformation de perspective) ; garde les données EXIF (focale) quand elles existent.
- En plus des quatre vues du plan du point 2, prends toujours 3 à 4 photos du web du modèle exact, téléchargées et regardées avant de modéliser : trois-quarts avant, trois-quarts arrière, profil ou face bien de niveau, et un gros plan (face avant, feux ou jantes). Elles aident à lire ce que le plan ne dit pas (relief des flancs et du capot, calandre ou bandeau, intérieur des optiques, dessin des jantes, teintes et matières, ce que représente chaque trait du dessin) et à recouper le plan. Le plan reste la référence de géométrie.
- Note pour chaque photo l'URL et le site source, et l'auteur et la licence quand ils sont connus. Les photos servent uniquement de référence : ne les commite pas dans le dépôt.

2. Plans cotés (voitures, 4x4 et SUV ; pas les camions), en complément des photos
- Cherche le plan coté du modèle exact (bonne génération, bonne carrosserie, bonne phase), du type de ceux de dimensions.com : un dessin au trait avec cotes, présenté en vignettes sur la page du modèle (vues avant, arrière, profil, dessus). Ouvre chaque vignette et récupère le dessin en pleine taille, en SVG de préférence (toutes les vues sur une même planche, à la même échelle). Si dimensions.com n'a pas le modèle, cherche un plan coté équivalent ailleurs sur le web. Recherche et téléchargement sont autorisés sans me demander.
- Priorité aux plans 2D de dimensions.com (face, arrière, profil, dessus) : ils font foi pour toute la géométrie (silhouettes, proportions, position et contour de chaque pièce). En cas d'écart entre un plan et une photo, le plan l'emporte, sauf erreur manifeste (autre génération, autre phase). Les 3 à 4 photos du point 1 ne donnent que ce que le plan ne montre pas (calandre, optiques, jantes, reliefs, teintes) et servent à le recouper. Le plan s'ajoute aux photos, il ne les remplace pas, et les photos ne se passent pas du plan.
- Mets le dessin à l'échelle avant de mesurer : px/m tiré de la longueur hors tout, de l'empattement et du diamètre des roues, puis contrôle que la largeur et la hauteur retombent sur les cotes officielles. Prends le milieu du trait de contour, pas son bord extérieur, et nettoie le dessin (traits de sol, cotations, antenne) avant de mesurer.
- Relève sur le plan le profil (bas de caisse, capot, pied et haut du pare-brise, pavillon, lunette, croupe, passages de roue, vitrages), la face et l'arrière (largeur, épaules, pavillon, rétroviseurs, optiques, pare-chocs) et le dessus (largeur le long de la voiture, capot, ailes, habitacle, rétroviseurs), puis reporte-les dans le SPEC comme au point 4.
- Si le plan n'est pas de la bonne version (autre motorisation, avant ou après restylage), dis-le : les détails propres à la version viennent des photos, et l'écart est signalé dans le compte rendu et le message de commit.
- Note l'URL de la page et celle du dessin. Le plan sert uniquement de référence : ne le commite pas dans le dépôt. Si les photos en grande taille sont inaccessibles (limite de débit, blocage), prends-en des moyennes ou cherche une autre source pour avoir tout de même 3 à 4 vues ; si aucune n'est accessible, construis sur le plan et dis-le honnêtement (pas de caméras calibrées sur photos) dans le compte rendu et le message de commit.
- Une fois la silhouette posée, règle le recouvrement avec le plan, silhouettes puis lignes intérieures (phares, calandre, pare-chocs, vitrages, joints, feux, échappements), selon le module « Recouvrement du plan coté ». Un contour extérieur propre ne suffit pas : chaque pièce doit tomber sur son trait du dessin, mesurée en millimètres.

3. Cotes réelles
- Relève les cotes officielles : longueur, largeur (sans rétroviseurs), hauteur, empattement, voies avant et arrière, porte-à-faux, garde au sol, dimension des pneus et des jantes.
- Donne la source de chaque cote. En cas de doute entre deux sources, dis-le.

4. Scan des photos (relevé des formes)
- Avec un plan coté (point 2), pars de ses silhouettes pour le profil, la largeur et le dessus, puis recoupe-les et complète-les avec les photos.
- Reconstitue la caméra de la photo de profil plutôt que de supposer une vue orthographique : position, point visé, focale et résolution de la photo, à partir de l'empattement en pixels (distance entre les centres des roues), de la ligne de sol sous les pneus et de la forme des roues (ellipses). Rends avec cette caméra : VIEWS=cam1 et CAM_cam1="cx,cy,cz,tx,ty,tz,focale,largeur,hauteur" (mètres et millimètres, repère de blend_cars.py).
- Ajuste la caméra jusqu'à ce que les deux roues et la ligne de sol tombent exactement sur la photo (1 à 3 pixels) avant de toucher à la carrosserie. Utilise la focale des données EXIF quand elle est connue.
- Reconstitue de la même façon une caméra de face (cam2) et une caméra d'arrière (cam3), de préférence sur des photos au téléobjectif : elles servent à relever et contrôler la largeur, les épaules, le pavillon, les optiques, les feux et les pare-chocs.
- Relève le contour en points (distance depuis le nez, hauteur) : bas de caisse, bouclier, capot, pied et haut du pare-brise, pavillon, lunette, hayon ou malle, ligne de ceinture, montants, passages de roue, lignes de caractère.
- Sur la face et l'arrière : largeur aux épaules, rétrécissement du pavillon, bombé des flancs, position et forme des optiques, de la calandre, des entrées d'air et des feux.
- Relève aussi le contour exact des vitrages (pare-brise, vitres de portes, custodes, lunette) et l'épaisseur des montants, et les lignes d'ouvrants (capot, portes, boucliers, hayon).
- Vérifie l'échelle de chaque photo sur une cote officielle (largeur ou empattement) avant d'y relever un contour, et refais la caisse avant les pièces si elle ne suit pas le plan.
- Applique le scan zone par zone, comme sur l'Urus (cas détaillé dans tools/blender/prompts/references-vehicules.md) : profil et flancs, jupes latérales et bas de caisse, pare-chocs avant et arrière, phares et feux, coffre ou hayon, vitrages et montants, ouïes, poignées, rétroviseurs, jantes. Face avant et face arrière méritent exactement la même attention.
- Reporte ces points dans le SPEC du véhicule (SPEC0 : V2, DS, DR, DX, stx pour les sections supplémentaires aux extrémités, profils du capot hood_*, extras <ID>_x) : profil (topx, beltx, botx), plan (widx), vitrages au contour exact (noglass + side_glass, cpatch avec xtop pour pare-brise et lunette), lignes d'ouvrants (seam_side, seam_top, seam_face), pare-chocs en volume, jantes du modèle (style rim et texture dédiée). Pour la face arrière et les pièces de bouclier, utilise cframe et cstrip (avec fwd) et ypatch. Garde le style du code existant.

5. Accessoires (liste à vérifier un par un sur les photos)
Optiques (boîtier, projecteurs, feux de jour), clignotants avant et latéraux, calandre et ses lames, entrées d'air et grilles, antibrouillards, boucliers, lèvre et diffuseur, jupes et élargisseurs, plaques, rétroviseurs, poignées, trappe à carburant, essuie-glaces, antenne, becquet, barres de toit, feux arrière et réflecteurs, sorties d'échappement (nombre, forme, position), marchepieds, roue de secours, jantes (diamètre, nombre et forme des branches), disques et étriers, profil des pneus, joints et montants noirs, vitres teintées.
Aucun logo, aucun nom de marque ni monogramme sur le modèle : le jeu garde ses surnoms.

6. Habitacle (référence : g1_habitacle)
Relève sur photos, du bon millésime et du bon côté de volant : planche et instruments, volant, colonne, console, levier, pédales, sièges, banquette, ceintures, garnitures de porte, ciel de toit, coffre. Modélise tout ; tissu à motif dans le maillage, une matière par fil ; aucune pièce ouverte à l'arrière, le pare-brise et le hayon ouvert la montreraient. Place le pilote d'après le siège. Compare la vue de la planche et celle des sièges à des photos, puis contrôle la vue cockpit dans les deux jeux.

7. Moteur et compartiment (référence : g1_moteur, g1_capot)
Cherche une photo du compartiment du modèle exact, capot ouvert. Modélise le bloc et ses organes à leur place et dans leur inclinaison, le compartiment couleur caisse (tablier, tours d'amortisseur, traverse) et le dessous de capot nervuré. Rien ne dépasse sous la caisse. Pose le bloc à sa vraie distance de la calandre : dans le jeu il est rigide et la tôle bute devant lui. Moteur à l'arrière ou au centre : groupes cachés du guide Dégâts.

8. Coque étanche et ouvrants (référence : g1_coque et les fonctions voisines)
Sépare moteur, habitacle, coffre et passages de roue par une coque fermée qui touche la tôle partout et plie avec elle : aucun trou ni espace vide, voiture neuve, ouvrants partis ou très abîmée. Découpe capot, hayon ou coffre, portes et ailes sur leurs vrais joints, et déclare ce qui part avec chacun. Clés et règles : guide Dégâts, « Coque étanche modelée ».

9. Données du jeu
Mets à jour les cotes du véhicule partout où elles servent : dictionnaire GAME de blend_cars.py (wb, cgF, wr, ww), RK, EXH, docs/veh/std/<ID>.dfv.gz et docs/veh/xq/<ID>.dfv.gz (web), données Godot dans scripts/data/vehicle_types.gd (L, W, empattement, garde au sol, H, cabH, roues, jante, centre de gravité), docs/index.html (cotes, jante, description, silhouette) et scripts/ui/silhouettes.gd ; masse, moteur et transmission inchangés, sauf demande. Mets aussi à jour la description et la silhouette de la carte. Ne touche pas au facteur d'agrandissement global des véhicules. Ne modifie que les valeurs que les cotes relevées changent (par exemple rayon et largeur de roue, voies) et dis lesquelles dans le message de commit.

Va au-delà du minimum : modélise les détails qui font reconnaître le modèle (forme exacte des optiques, galbe des ailes, ligne des vitres, signature des feux), pas seulement le volume général.

Vérification
- Planche de contrôle, comme pour la Golf IV R32 et l'Urus : photo en haut, rendu avec la caméra reconstituée au milieu, contours du rendu (détection des contours avec numpy ou Pillow) tracés en vert sur la photo en bas. Une planche pour le profil, une pour la face, une pour l'arrière, avec gros plans de la face avant et de la face arrière. Montre les planches et liste les écarts zone par zone en pixels (pavillon, montants, vitrages, capot, boucliers, passages de roue, bas de caisse, jupes, optiques, feux, accessoires).
- Pour les voitures, 4x4 et SUV, ajoute les planches sur le plan coté (en plus de celles des photos quand il y en a) : une par vue (profil, face, arrière, dessus), dessin en haut, rendu orthographique à la même échelle au milieu, contours du rendu en vert sur le dessin en bas. Écarts par zone en pixels (avec l'échelle, par exemple 1 px = 2,5 mm à 400 px/m) et recouvrement des silhouettes (intersection sur union) pour chaque vue. Les plans de dimensions.com sont la référence prioritaire pour ces quatre vues. Objectif : au moins 0,99 sur chacune des quatre vues, puis lignes intérieures du dessin mesurées une à une (module « Recouvrement du plan coté »).
- Recommence relevé, rendu et planche jusqu'à ce que les contours verts suivent la photo partout ; donne l'écart sur la longueur, la hauteur et l'empattement (objectif : moins de 2 %).
- Rendus q, s, rq comparés côte à côte avec les photos de face, de profil et de trois-quarts.
- Gros plans des deux faces en Standard et en xHigh : trous, tôle qui traverse une vitre et plis n'apparaissent parfois que dans l'une des deux qualités.
- CHECKW=1 pour contrôler les roues : WHEELCLASH doit être à 0.
- Reflets : zébrures de la caisse seule (ZEBRA=1 ONLY=body), trois vues, dans les deux qualités ; bandes continues, aucune facette.
- Étanchéité : node tools/regression/etancheite_web.js ids=<ID> q=1, puis q=3, doivent finir par OK. Contrôle aussi le sens des faces sur les triangles exportés : une face vue de dos est un trou dans les deux jeux.
- Pilote : pilote_web.js et pilote.gd à 0 écart.
- Poids : triangles, matières et objets sous les limites de [guides/agents/vehicules.md](../../../guides/agents/vehicules.md) (« Poids d'un modèle ») dans les deux qualités ; donne les trois chiffres avant et après.
- Chaîne complète : EXPORT=1 (puis XQ=1) blender -b -P blend_cars.py -- <ID>, pack_veh.py, tools/dfv_to_glb.py, puis capture dans le jeu.
- Après l'export, compare les groupes du jeu (feux, pièces détachables, statique) avec ceux de la version précédente du véhicule : un objet renommé part dans `static`, ses feux ne s'allument plus et sa grille ou son diffuseur restent en place quand le pare-chocs s'arrache. export() reconnaît lamp, hl, tl et rlamp pour les feux, et la liste PARTS pour les pièces détachables ; pour un nouvel objet, ajoute lampx ou partmap dans le SPEC du véhicule. Relève aussi le nombre de triangles en std et en XQ, avant et après.
- Liste les sources (plans cotés, les 3 à 4 photos avec ce que chacune a servi à relever, et cotes) dans le message de commit, ainsi que les écarts restants.
```
