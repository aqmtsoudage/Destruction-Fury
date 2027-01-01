# 6. Dégâts

Lire pour toute intervention sur les dégâts ou les pièces détachables dans le jeu. Le module issu de l'ancien PROMPTS.md figure ci-dessous ; pour une modification de géométrie ou d'export Blender, lire aussi [Véhicules](vehicules.md), [le bloc commun Blender](../../tools/blender/prompts/commun.md) et [la modélisation](../../tools/blender/prompts/modelisation-vehicule.md). Lire [Performances](performances.md) pour les limites de qualité. Les indications d'effet physique ne constituent pas une autorisation de changer l'équilibre du jeu.

## 6. Dégâts

Le système existe et marche : on l'améliore, on ne le refait pas. Module détaillé : « Dégâts réalistes des véhicules » de `tools/blender/PROMPTS.md`.

- Godot : `scripts/vehicle/car_damage.gd` (chocs, bosses, panneaux découpés, pièces, phares, châssis plié), `shaders/car_dent.gdshaderinc` (tôle déformée dans la carte graphique), `scripts/vehicle/body_mesh.gd` (finesse de la caisse selon la qualité), `wheel_mesh.gd`, `engine_bay.gd`, shaders `car_paint`, `car_socket`, `car_glass`.
- Web : même logique dans `docs/index.html` (`CH_GLSL` / `chDisp`, `chUni`, `chInit`, `chApply`, `dent`, panneaux découpés dans `buildV`).
- Textures : `assets/textures/damage/` fabriquées par `tools/gen_car_damage.py` (rayures, écaillage, rouille, salissures) et `tools/gen_car_crumple.py` (tôle froissée).
- Pièces séparées, charnières, intérieurs : à créer dans `blend_cars.py` puis à réexporter (section 5).
- Ouvrants au-delà du capot, du coffre et des portes, par clés de la fiche `SPEC0` :
  - `gate` (`u8`) : hayon vertical d'une pièce, articulé en haut.
  - `pan` (`u4`, `u5`) : liste de `[nom, a, y, a, y…]`, contour convexe en mètres. `slideL` / `slideR` : porte coulissante, a = z du jeu ; `leafL` / `leafR` : porte arrière battante, a = x. L gauche, R droite. Seuils des portes et du coffre. Une porte de plus de 2,5 m de haut (`u5`) tombe autour de son milieu et finit à plat au sol (`BIG_DOOR`, `big` sur le web).
  - `lid` et `capot` (`sp`) : couvercle arrière horizontal et capot avant découpés sur leur vrai joint, vus de dessus. Liste de `(z du jeu, demi-largeur)` en mètres, z croissant, contour convexe ; `capot` devient `hc` dans les métadonnées et remplace le rectangle par défaut (ou `hy`).
  - Moteur arrière sous un couvercle (`sp`) : `moteur` (position, d'où partent fumée et feu) et `lid` ensemble. Le moteur se modélise dans le groupe caché `trunkin`, la malle avant dans `malle`, montrée par le capot à la place du compartiment moteur commun. Sans `lid`, `moteur` seul retire le capot avant (`u3`, `u8`).
  - Groupe caché `bay` : compartiment commun à ces ouvrants, montré dès que l'un s'ouvre ; la boîte noire `cargo` n'est alors plus dessinée. `din` : doublure, rattachée à l'ouvrant dont le contour contient son centre.
  - Moteur arrière, capot et coffre ordinaires (`rc`) : `engar` donne la place du moteur (fumée, feu, suie) et garde les deux couvercles par défaut, sans `lid`. Moteur dans `trunkin`, coffre avant dans `malle` ; sans `malle` (`s5`), le jeu pose une roue de secours. `capm` : le compresseur Fury se pose sur le capot arrière. `hidao` : pièces cachées creuses, ombrées par leurs propres parois.
  - Cloison d'un compartiment écrasable : donner la place du tablier (`tab`, référence `g1`), ce qui entoure le bloc s'écrase alors contre lui ; le bloc lui-même reste rigide ([moteur rigide](#enfoncement-limité-et-moteur-rigide)). Sans cette clé, la reculer loin derrière le moteur : au gros choc, les pièces proches du pare-chocs avancent plus qu'elle et passent au travers (`rc_coffres`).
  - **Cellule fermée** (exemple `o8`, `o8_cellule` et `o8_nappe`), pour un véhicule livré dont la caisse ne change pas ; un véhicule refait prend la [coque étanche](#coque-étanche-modelée) de `g1` : tablier, plancher, pieds, coques de roues, cloison arrière et coffre dans un groupe fixe, toujours dessiné. Les groupes cachés n'apparaissent qu'avec leur ouvrant et ne ferment rien le reste du temps.
    - Moteur arrière (exemple `rc`, `rc_cellule` et `rc_nappe`) : le capot moteur ne donne pas sur l'habitacle. La tablette remonte sous le bandeau de la lunette **sur les points mêmes** de son doublage, sinon les deux tôles s'écartent au gros choc arrière. Le doublage des bandeaux du pare-brise et de la lunette a deux faces : un capot qui part emporte un bout du bandeau. Le haut de la cloison de la baie s'arrête sous la tablette, le fond du coffre avant s'arrête au pied du pare-brise.
    - Pour mesurer, ne pas excuser ce qui se voit par le capot moteur, compter le moteur et le coffre vus du siège, et ajouter un gros choc arrière : sans cela, les fuites de `rc` à ces endroits donnaient zéro.
  - **Châssis commun** (`underbody`) : il reste sous le plancher grâce à `UBMAX` (web) et `UB_MAX` (`car_extras.gd`). Nouveau véhicule ou plancher déplacé : lancer `node tools/regression/chassis_web.js ids=<id>`, et régler la hauteur dans les deux tables, 8 mm sous le plancher.
    - Paroi tendue sur une grille de 17 cm (xHigh) à 30 cm (Standard), doublée dos à dos : elle plie avec la caisse et se voit des deux côtés.
    - Le jeu rattache chaque morceau soudé à ce qu'il touche à moins de 3 cm. Souder les parois entre elles par des sommets communs et les tenir à plus de 6 cm des portes, ailes et capots ; sinon elles partent avec eux. Un siège qui ne touche pas le plancher part avec une porte : lui donner un socle.
    - Garder un groupe `trunkin`, même réduit à un tapis : sans lui, le jeu rabat la tôle de la malle devant la plaque au lieu de l'ouvrir.
    - Bavettes : la tôle n'a qu'une face, vue de dedans elle disparaît. Du haut des parois de la baie et du coffre, monter une bande jusqu'à 2 mm sous la tôle, 6 mm en dehors de la découpe du capot ou de la malle ; sinon le sol se voit entre paroi et aile. Une lèvre transversale (auvent, tablette) demande des points serrés, relevés sur la tôle : une corde de six points laisse un liseré de 2 pixels. La prolonger vers l'avant sous la tôle.
    - Fonds de passage de roue : pièce fixe, hors de la garniture `btrim`. Les deux jeux reculent de 20 cm vers l'axe les sommets de `btrim` proches de la roue (`arch_in`, `archIn`), et ils ressortiraient dans la baie ou le coffre.
    - Triangles repris sur les facettes sans aucune vue vers le dehors (`o8_cache`). Épargner le haut du toit : l'export y relève `roof`, qui pose les accessoires.
  - Moteur avant modélisé (exemple `o8`, `o8_moteur`) : le mettre dans `malle`, avec `engar` à z positif. Le moteur commun n'est plus posé, fumée et feu partent du bon endroit, la voiture reste à moteur avant et le compresseur Fury reste sur le capot avant.
  - Contrôle d'étanchéité, avant et après : habitacle en couleur témoin sans lumière, vitres opaques, compte des pixels vus du dehors, des pixels de fond vus du poste de conduite et des rayons partis de l'habitacle ; neuf, chaque choc du banc, chaque ouvrant et chaque roue retirés, puis tout cumulé. Une porte arrachée est une ouverture normale : la boucher par un écran qui plie avec la caisse. Vérifier à part à quel ouvrant le jeu rattache chaque morceau fixe (`CarDamage._sup_build`). Compter aussi, capot puis malle retirés, les rayons entrés par l'ouverture qui ressortent de la voiture : le sol vu par la baie ne montre pas l'habitacle et échappe au premier compte. Désigner les pièces témoins par leur matière, pas par leur groupe : des sièges passés de `int` à `static` sortiraient du compte et le feraient baisser sans rien fermer. Ajouter une vue à la verticale de la baie et une vue rasante du coffre.
  - `hidmat` : ramène les pièces cachées à des matières déjà employées, pour tenir la limite de 25. `verres` : matières de glace transparentes, exportées avec leur opacité `a`, non dessinées en Low.
- **Habitacle fermé** (exemple `o6_cellule`, `o6_arche`, avec contrôle avant et après dans [o6](../o6.md)). Les groupes cachés ne se montrent qu'à l'ouverture : une cloison placée seulement là ne ferme rien le reste du temps.
  - La cellule (tablier, plancher, tunnel, bas de caisse, coques de roue, cloison arrière, fond de coffre) est un maillage fixe, nom hors de `PARTS`, `dash`, `seat`, `drv`… (`cellule` pour `o6`) : toujours dessinée, elle suit la caisse et ne part avec aucune pièce.
  - Le jeu rattache une pièce fixe au panneau ou au pare-chocs qu'elle touche (`_support` dans `car_damage.gd`, `supMesh` sur le web), et elle part avec lui. Entière sous 0,94 m réel (1,3 en unités du jeu), par tranches au-delà ; passé 1,09 m de long (1,5), un pare-chocs ne l'emporte plus. Écarter les tôles des panneaux, les souder entre elles, vérifier porte et ailes retirées.
  - Une tranche ne suit l'ouvrant que si elle le touche une fois et demie plus que la caisse. Un noir bas bicolore se découpe sur les joints, ses bords décollés de plus d'un millimètre (soudure du jeu) ; si sa tranche de bout reste en l'air, ajouter des rangées de sommets près de la peinture de l'ouvrant (`a6_teintes`, `a6`). Ne découper que les triangles **entièrement** sur le flanc (tous les sommets) : au centre seul, la doublure d'un passage de roue part un triangle sur deux (dents de peigne). Sous le noir d'une porte, garder une peau de peinture 4 mm en retrait : en Low la porte arrachée laisse sa tôle sur la caisse, et sans elle le trou se voit.
  - Les matières du paquet n'ont qu'une face : doubler chaque tôle (`ep` dans `o6_nappe`), l'autre côté se voit sinon à travers.
  - Sièges, planche de bord et rétroviseur intérieur : les laisser dans le groupe `int`. Il plie avec la caisse et reste sous sa tôle dans les deux jeux, pilote compris (clé `mur`, mesurée pour chaque véhicule). Les sortir du groupe leur ferait perdre cette retenue.
  - Cellule sans coque couleur caisse : ajouter à la fiche un `tient` minimal, `tient=dict(cellule=('static','cell',''))` (exemple `o2`). Dans les deux jeux, la roue repoussée bute alors au fond de son passage au lieu de traverser le tablier, les parois communes de remplacement ne doublent plus celles du modèle, et `tools/regression/etancheite_web.js` accepte le véhicule. Effet mesuré sur `o2` en Standard, rayons passés par un jour : gros choc 1,19 → 0,01 ‰, coin 2,79 → 0,40 ‰.
  - Joint entre deux tôles de la cellule : les faire se croiser d'au moins 1 cm (retour, cornière) ; bord à bord, il s'ouvre au premier choc fort.
  - Pli creux de la tôle (pied de montant, épaulement) : une nappe tendue entre deux rangs passe devant la peinture. Ajouter un rang au creux, puis comparer l'extérieur de près dans les deux qualités : le Standard, plus grossier, perce là où le xHigh ne perce pas.
  - Faces superposées : deux faces de même sens et de matières différentes à moins de 0,3 mm scintillent. Les compter par points tirés sur le `.glb` (un par cm²), avant et après. Tenir la garniture de cellule au moins 3 mm derrière `dinL` et `dinR`, et les joues du compartiment moteur hors du plan des flancs de pneu. Sur `o2` : 739 → 44 cm².
  - Réservoir ou organe long contre le tablier : le garder à 6 cm et lui donner des points intermédiaires, sinon il plie moins que la paroi et la traverse.
  - Contrôle de perçage : lancer sur le modèle exporté, capots et ailes retirés compris, des rayons parallèles dans une douzaine de directions, et relever ceux qui touchent une paroi de cellule avec la peinture moins de 6 cm derrière (vitres comptées comme pleines). Sur `o2`, il a montré quatre tôles qui perçaient sans qu'aucun compte de pixels d'habitacle ne bouge.
  - Encadrement intérieur des vitres : le verre affleure la tôle, l'encadrement se pose à 3 mm dessous. Plus profond, il laisse un jour autour de la vitre.
  - Une tôle longue et peu découpée plie moins que celle d'à côté et se laisse traverser : même densité de part et d'autre, ou une seconde couche derrière elle, au ras du siège et découpée aussi fin que lui.
  - Une petite tôle isolée (façade avant du compartiment moteur) part avec le capot : lui donner les mêmes points que le bout des joues la soude à elles.
  - Poser les fonds au-dessus des pièces du soubassement (réservoir, échappement) et des retours de tôle de la caisse, d'au moins 4 mm : à moins de 1 mm elles se traversent en dents de scie, coffre ouvert.
  - Vue cockpit : le jeu cache une pièce fixe qui touche l'habitacle si elle reste en deçà de `body_in` de chaque côté de l'axe (0,748 m réel pour `o6` ; `inner` et `bi` dans `docs/index.html` et `car_cockpit.gd`). Il juge l'objet entier, donc une matière à la fois : une seule tôle de cette matière qui déborde fait réapparaître sièges et garnitures du modèle au milieu du cockpit commun. À l'inverse, une matière entièrement en avant du pilote (façade de planche) n'est pas touchée et perce la planche commune : lui donner la matière des sièges. Garder les matières de garniture en deçà, et mettre en `dark` ce qui rejoint la tôle et se voit de l'habitacle.
  - Tôle posée juste sous la peinture (auvent, bord de lunette) : prendre la hauteur exacte de la caisse (`K.hit`), pas un relevé interpolé, et compter la marge pour les deux faces : sur une pente, la seconde, décalée, remonte. Comparer ensuite l'extérieur de près, avant et après, image contre image : une tôle qui perce de 1 mm ne se voit pas dans les vues éloignées.
  - Contrôle : habitacle en couleur unie sans lumière, vitres opaques, portes bouchées par leur forme déformée ; pixels vus du dehors sur toutes les vues et par les passages de roue, puis rayons depuis l'habitacle, à neuf, après chaque choc du banc et pièce par pièce. Dents tirées au sort : la première voiture créée et les suivantes ne se plient pas pareil, comparer à rang égal.
- Piège connu (Godot) : une pièce pliée par le shader (`_part_mat`) garde sa boîte de départ. Toute pièce créée en jeu reçoit donc `extra_cull_margin` (0,6), sinon son ombre, ou la pièce, disparaît une fois la caisse écrasée. `lots.tscn` le montre par un écart entre pièces réunies et pièces seules.
- Piège connu (Godot) : le rendu Compatibility lit les couleurs de sommets en sRGB, le rendu Mobile en linéaire. `_merge_hid` les convertit pour les modèles à clé `pan` seulement ; les autres gardent leur aspect.
- Piège connu (Godot) : une tôle percée sans recul (`push` nul) se confond avec le panneau et scintille ; elle recule de 12 mm dans l'axe du panneau (`back`).
- Piège connu (Godot) : la tôle cachée sous une aile (`FLUSH`) recule de 12 mm à l'horizontale (`push`, `_panel` dans `car_damage.gd`). Sur le versant intérieur d'une aile galbée, elle passe devant le panneau : bande noire au sommet de l'aile, voiture neuve comprise. Dans la fiche, faire passer le bord intérieur de `lat` par la crête de l'aile et non par le joint du capot ; le contour doit rester convexe (`o3` : une droite).
- Contraintes : pas de recalcul de sommets par le processeur ; chaque effet doit pouvoir être réduit ou coupé de Low à xHigh ; peu de débris à l'écran.
- Piège connu (web) : `new THREE.Vector4()` vaut (0, 0, 0, **1**). Tout uniforme de déformation doit être créé à zéro explicitement (`new THREE.Vector4(0,0,0,0)`), sinon la caisse est pliée au repos jusqu'au premier choc.
- Test reproductible, mêmes chocs aux mêmes endroits dans les deux versions :
  - Godot : `godot --path . res://tools/damage_test/damage_test.tscn -- out=/tmp/dt q=0 ids=ht,cy,jp` (`q=3` pour xHigh, `fps=1` pour la mesure avec 8 voitures abîmées) ;
  - web : `node tools/damage_test/web_test.js out=/tmp/dw q=0 ids=ht,cy,jp three=/chemin/three.min.js` (Playwright, copie locale de three r128) ;
  - planche Godot | web : `python3 tools/damage_test/sheet.py <dossier_godot> <dossier_web> <préfixe> [ids]`.

## Coque étanche modelée

**Attendue pour tout véhicule nouveau ou refait** (demande du propriétaire : aucun trou ni espace vide entre l'habitacle et le coffre, le moteur ou les passages de roue, même après de gros dégâts). Référence : `g1`, [consigne](../../tools/blender/prompts/vehicule-de-reference.md#7-coque-étanche). Les modèles plus anciens gardent les parois communes jusqu'à leur reprise.

Modèle à clé `tient` : une tôle de structure sépare le moteur, l'habitacle, le coffre et les roues, et aucun jour ne s'ouvre entre eux, même après de gros dégâts. Les deux jeux n'ajoutent alors plus leurs parois de remplacement (passages de roue, plancher, cloison et tourelles du compartiment moteur, structure d'aile). Sans la clé, rien ne change.

| Clé de la fiche `SPEC0` | Sens |
|---|---|
| `tient` | `{objet: (genre, clé de groupe, ouvrant)}` : la pièce part avec `hood`, `trunk`, `door` ou `fender` ; `''` : elle reste sur la caisse. Le jeu ne cherche plus son contact. En matière `paint`, le groupe est une tôle de structure : couleur caisse des deux côtés, sans décor, pliée comme la caisse. |
| `fixe` | pièces détachables gardées entières sur la caisse, même si elles touchent un ouvrant (calandre) |
| `capot`, `hcb`, `hcr` | contour du capot vu de dessus ; hauteur basse de sa retombée avant ; bord arrière creux, `[[z, \|x\|], …]` du milieu au coin |
| `gate`, `gaten` | contour du hayon ; seuil de normale de la tôle prise (`-2.` : toute la tôle du contour) |
| `lat` | portes et ailes sur leurs vrais joints : `[genre, demi-largeur mini ou bord intérieur vu de dessus, z, y, z, y, …]`, contours convexes, dans l'ordre portes puis ailes |
| `mur` | peau de la caisse en cases de 10 cm (`g1_mur`) : demi-largeurs du flanc et hauteurs du toit ; l'habitacle et le pilote restent derrière elle, si enfoncée soit-elle. **Inutile dans la fiche** : elle est mesurée sur le modèle de chaque véhicule (voir ci-dessous) ; une fiche qui la déclare la garde. À déclarer si le toit ou les flancs sont en matière noire (`btrim`), que la mesure ignore (`rd_mur`) |
| objet `moteur`, `pal`, `tab` | moteur modelé : matières `mo_*`, réduites à deux finitions et une palette ; `tab` est le x du tablier. Sans `tab`, l'objet `moteur` reste une pièce ordinaire (`u8`, `dp`, `mx`, `ct`) et le jeu pose le moteur commun entre les tôles du modèle. |
| objet `capot` | doublure du capot, à déclarer dans `tient` |
| `aonu`, `hidao` | occlusion d'une tôle vue seulement un ouvrant parti, calculée sans le panneau qui la couvre ; pièces cachées ombrées par leurs propres parois |
| `aopart`, `aok`, `aofix`, `aolis` | part gardée de l'ombre des pièces détachables ; rayons par sommet ; occlusion imposée à un objet (joints) ; écart maximal d'un sommet isolé avec ses voisins (`.10`), contre les étoiles sombres au milieu des grands triangles |
| `fusmat` | `{(début de clé de groupe, matière): matière}` : fusions qui font tenir le modèle sous 55 groupes |

Attendu derrière chaque pièce partie : sous l'aile, le demi-bloc et le passage de roue ; sous la porte, la feuillure et l'habitacle ; sous le capot, le compartiment couleur caisse et le moteur ; sous le hayon, son cadre et le coffre garni ; derrière un feu, son logement fermé.

Règles des deux jeux pour ces modèles :
- Ce qui entoure le bloc moteur s'écrase contre le tablier et ne le traverse pas (`CH_FW` et `uFz` sur le web, `tab_z` dans Godot) : un point retenu suit celui du tablier qu'il avait en face, de côté comme en long, à 2,5 cm devant lui plus 0,7 fois son enfoncement. Cette marge couvre les facettes de 16 cm du tablier ; elle est nulle au repos, les durites et le faisceau y touchent donc la tôle.
- L'habitacle et le pilote reculent avec la tôle (`murAttr` et `CH_MUR`, `CarDamage.wall_uv` et `car_part.gdshaderinc`).
- Un phare ou un feu dont le recul avant réduction dépasse 45 cm (`amz`, `_an_mz`) est broyé et disparaît (`lightFlat`, `_light_flat`). La tôle visible recule bien moins : ne pas comparer ce seuil au recul affiché.
- Une roue repoussée bute au fond de son passage.
- Une pièce du capot ou du hayon part entière : `lo.s` y est le côté de pli, tiré au sort, pas un côté d'appartenance.
- **Vitre emportée par une porte** : quand le contour de l'ouvrant monte jusqu'au toit (`lat`), la vitre part en entier avec la porte, sans éclats suspendus, et le joint d'un seul tenant qui en fait le tour la suit (`panTakes`, `_takes_pane`, `_sup_seal`). Une porte coupée sous la vitre laisse le cadre sur la caisse : la vitre y reste.
- **Cadre resté dans l'ouverture** : un morceau d'un seul tenant resté à la caisse, tout entier à moins de 8 cm du plan d'une vitre qu'une porte emporte et à moins de 12 cm de son pourtour, et qui touche cette porte, part avec elle (`supFrame`, `_sup_frame`). La règle n'ajoute que des étiquettes : aucune pièce, aucun feu ni point d'accroche ne change. Un cadre d'un seul tenant autour de plusieurs vitres n'entre pas dans la règle et reste sur la caisse.
- **Quatre portes** : une matière déclarée `door` dans `tient` est partagée entre les portes d'un même côté, morceau par morceau, selon la longueur (`supOwn`, `_sup_own`).

Une clé en mètres s'ajoute à `METRIC` (`tools/dfv_to_glb.py`) et à la liste de `vScale` (`docs/index.html`), sinon elle reste à l'échelle réelle. Contrôle : `node tools/regression/etancheite_web.js ids=<id> q=1`, puis `q=3`, chacun sur trois tirages (`graine=4242`, `1111`, `7777`) : les plis dépendent du hasard.

### Refermer un véhicule livré, sans `tient` (exemple `hc`)

`cell` garde les parois sur la caisse et `moteur` avec `tab` donne le bloc rigide ; ne pas ajouter `tient` à moitié. Pièges mesurés :

- Une tôle à une seule face qui ressort par un pli est vue de dos, donc transparente : deux faces, ou au moins 4 cm sous la tôle.
- Les parois se recouvrent d'au moins 5 cm là où la caisse plie : retour de voûte derrière l'aile, seuil derrière la porte.
- Un toit doublé par de grandes facettes s'ouvre quand il s'enfonce : recouper les arêtes longues.
- Un contrôle sur la voiture pliée doit rendre opaques les vitres cassées et garder la vitre à sa place d'origine : sinon l'habitacle vu par la fenêtre compte comme un trou.
- Mesurer dans les deux jeux : les fentes de `hc` au choc de côté n'existaient que sous Godot, où les plis tombent ailleurs.

## Habitacle retenu sous la tôle (tous les véhicules)

Vaut pour les 58 véhicules, sans clé de fiche ni paquet refait, dès que l'habitacle est dessiné (xHigh, et Standard pour `intv` ou `CLEAR` : `sees_in` dans Godot, `seeInt` sur le web). Aspect seulement : ni les dégâts, ni les contacts n'en dépendent.

- **Peau mesurée.** `tools/veh_mur.py` relève la tôle et les vitres du modèle et l'encombrement de l'habitacle (`h`). `dfv_to_glb.py` l'écrit dans `vehicles_meta.gd` ; le web refait le même calcul au premier montage (`murOf`). Changer l'un impose de changer l'autre. Contrôle : `python3 tools/veh_mur.py --check`, qui doit finir par `MUR OK`.
- **Habitacle souple.** Dans Godot, le groupe `int` suit la tôle comme sur le web, siège, planche et pilote compris. L'ancienne liste `SOFT_CAB` n'existe plus. Sa matière (`_part_mat`, `cab`) ne prend ni neige, ni faux reflet de ciel hors métal : l'intérieur garde l'aspect qu'il avait rigide.
- **Fond des passages de roue** (`arch_in`, `archIn`) : il recule de 27 cm pour montrer l'arbre et le bras, mais s'arrête à 1,5 cm de l'habitacle. Il ne va jamais plus loin vers la roue que dans le modèle.
- **Clé `cell`** : `cell=('objet', …)` dans la fiche `SPEC0`. Tablier, coques de roue, plancher, ciel : la pièce reste sur la caisse quel que soit l'ouvrant qui la touche, passe sous la peau et reste affichée en vue cockpit. À prendre quand le modèle n'a pas la coque complète de `tient`. Exemple : `o6_cellule`. Une garniture de porte ou un cadre de vitre n'y va pas : il doit partir avec sa porte.
- **Clé `deux`** : `deux=('objet', …)`. Une matière de paquet n'a qu'une face ; l'export double les triangles de ces objets, retournés. Pour une tôle mince vue des deux côtés seulement : elle coûte le double.
- **Limite** : une garniture qui traverse déjà la tôle du passage de roue sur le modèle neuf reste visible. Cela se corrige dans Blender.

## Enfoncement limité et moteur rigide

La déformation est écrite à quatre endroits, à modifier ensemble : `chDisp` et `chLim` (shader web), `dispAt` et `chLimA` (`docs/index.html`), `dent_disp` et `dent_limit` (`shaders/car_dent.gdshaderinc`), `disp_at` et `_limit` (`car_damage.gd`).

- Deux parts séparées. L'enfoncement voulu (`M`, `m`) additionne bosses et tassement ; les plis, bourrelets, ailes gonflées et capot en toit (`W`, `w`) s'y ajoutent ensuite. Seul l'enfoncement est réduit et saturé. Un choc peu lisible se corrige sur les plis, pas sur la profondeur.
- L'état des dégâts (`cru`, `_crush`, bosses) garde son ancienne échelle : peinture écaillée, petites pièces (0,3), feux et décrochages en dépendent et partent au même choc qu'avant. Il ne donne plus le recul de la tôle : pour cela, `nose(k)`, `CarDamage.nose` ou `dispAt`, `disp_at`. `ks`, `_crush_k` : rapport entre tassement affiché et état, différent de 1 sur les avants courts, dont la zone est élargie.
- Un seuil qui décide d'un décrochage (`anRip`, `lightRip`, `lightFlat` ; `_an_rip`, `_light_rip`, `_light_flat`) lit le recul avant réduction (`ripAt`, `_rip_at`), calculé sur la zone d'origine (`g0`, `_zone0`), jamais le recul affiché : sinon les pièces tiennent plus longtemps à chaque baisse de profondeur.
- Saturation `x / (1 + (x/c)^4)^¼` : presque linéaire au début, jamais de coupure. Limite au bout : 40 % de la distance entre le bout et la charnière du côté du moteur, 50 % de l'autre, 70 % de ces valeurs pour les camions ; flancs 20 cm. Zone d'au moins 0,9 m (0,6 m pour une cabine avancée), mêmes valeurs dans les deux jeux.
- Longerons : bandes à la moitié de la demi-largeur, à 40 % de la hauteur de caisse, 30 % plus raides en long. Montants, aux bords des portes : 35 % plus raides de côté. Transitions sur 15 à 20 cm.
- Bloc moteur (`b0`, `b1` ; `_core_a`, `_core_b`) : boîte prise au chargement sur le moteur affiché. Moteur commun : bloc et boîte de vitesses, sans l'arbre ni les accessoires (`engBayGeo`, `EngineBay.build`). Moteur modelé (`moteur` ; avec `malle` : `trunkin` si le moteur est derrière, `malle` s'il est devant, comme `o8`) : 6 à 94 % de la surface sur chaque axe (`coreOf`, `core_own`) ; moins de 400 triangles, c'est un bac à bagages. Sinon, boîte autour de `eng`.
- Le bloc recule d'un seul tenant, 10 cm au plus, 60 % au plus de la place jusqu'à la cloison, et pivote de 0,05 rad au plus. La tôle s'arrête devant lui ; radiateur, ventilateur, batterie et durites, hors de la boîte, s'écrasent. Presque toute la largeur est retenue devant le bloc : les grands panneaux plats n'ont de sommets qu'à leurs bords et le couperaient sinon.
- Pas de mur plat : la place devant le bloc ondule de 25 % en largeur, et pare-chocs et traverses se tordent en hauteur (`.08-.17*abs(sin…)`), même quand la tôle bute.
- Choc de coin : le côté touché se tasse davantage (`er[2]`, `er[3]` ; `core_r.z`, `core_r.w`).
- Bruits du shader multipliés par `nz` (0 quand les plis sont coupés) : sans plis, processeur et carte graphique donnent le même point.

Contrôle, après toute retouche : `node tools/regression/enfoncement_web.js out=<json>` (`part=0/3` pour découper, sept minutes en trois parts), puis `enfoncement.tscn` avec `web=<json>` (une minute en trois parts, rendu OpenGL sous `xvfb-run`). Les profondeurs se lisent avec les plis de référence dans les deux jeux, à toutes les qualités ; en xHigh, les plis fins ajoutent 1 à 3 cm de relief, affichés à part. Trop profond est un échec ; trop faible est seulement signalé (« sous la moitié de la cible ») et se juge à l'image. Coût du calcul : 8 % d'images par seconde en moins sur le web (huit épaves, Low, rendu logiciel). Les 58 véhicules doivent finir par OK : cibles, bloc à 95 % au moins, tôle jamais au travers, processeur et carte graphique à moins de 5 mm, web et Godot à moins de 2 cm.

## Module Dégâts réalistes des véhicules

```
Cible : réalisme des dégâts de tous les véhicules : enfoncement de la carrosserie, pièces qui s'arrachent (phares avant et arrière, pare-chocs, portières, roues, capot, ailes, coffre, rétroviseurs), châssis qui se plie sur les gros chocs.
Où c'est fait : le système existe déjà, il faut l'améliorer, pas le refaire.
- Godot : scripts/vehicle/car_damage.gd (chocs, bosses, panneaux découpés, pièces, phares, châssis), shaders/car_dent.gdshaderinc (déformation de la tôle dans la carte graphique), scripts/vehicle/body_mesh.gd (finesse de la caisse selon la qualité), scripts/vehicle/wheel_mesh.gd (roues, pneus), shaders/car_paint, car_socket (logement de phare vide), car_glass.gdshaderinc (vitres), scripts/vehicle/engine_bay.gd (moteur sous le capot).
- Textures : assets/textures/damage/ (tools/gen_car_damage.py : rayures, écaillage, rouille, salissures ; tools/gen_car_crumple.py : tôle froissée).
- Blender : tools/blender/blend_cars.py (pièces exportées séparément avec leurs pivots, logements, intérieurs de portes et de coffre).
- Web : docs/index.html (version web du jeu). Garde Godot et web cohérents, ou dis-moi ce qui ne s'applique qu'à l'un des deux.
Pourquoi : dans un destruction derby, les dégâts sont la récompense de chaque choc ; ils doivent ressembler à de vraies voitures accidentées, pas à de la pâte à modeler, et rester lisibles à pleine vitesse.

Références : cherche sur Wikimedia Commons des photos de vraies voitures accidentées et de démolition derby (catégories « Demolition derby », « Car crashes », « Wrecked cars »). Note l'URL, l'auteur et la licence de chaque photo, sans les commiter. Décris ce qu'elles montrent avant de coder : comment la tôle plie, ce qui part en premier, ce qui reste attaché.

Attendu, élément par élément :
- Résistance selon le mode, dans les deux versions : dégâts divisés par 1,125 en Classique, 1 en Fury, 3 en Nawak (`resOf` dans docs/index.html, `Car.CLASSIC_RES` et `Car.res`). C'est une règle de jeu : ne pas la changer sans demande.
- Carrosserie : bosses à bord net et fond froissé, plis en V qui suivent la direction du choc, tôle qui se tend autour de la zone enfoncée ; avant et arrière qui se tassent en accordéon (le capot se plie en toit, les ailes gonflent), puis butent devant le bloc moteur, qui ne s'écrase pas ; profondeur limitée, des plis plutôt que du recul (« Enfoncement limité et moteur rigide ») ; toit qui s'écrase en tonneau ; montants et cadres de vitres qui se déforment avec la caisse.
- Peinture : rayures dans le sens du frottement, vernis puis apprêt puis métal nu sur les arêtes des plis, rouille légère, boue et suie.
- Phares et feux arrière : verre fêlé, puis bloc qui pend par ses fils et clignote, puis arraché avec éclats de verre au sol, logement vide sombre (réflecteur cassé visible).
- Pare-chocs : se décroche d'un côté d'abord, pend et racle le sol avec des étincelles, puis tombe ; mousse et renfort visibles derrière.
- Portières : jeu qui s'ouvre, porte qui baille puis bat sur ses charnières, puis tombe ; intérieur de porte (tôle et garniture) visible.
- Capot et coffre : se soulèvent, se plient en deux ou s'ouvrent en grand puis partent ; moteur ou coffre vide visibles dessous.
- Ailes : se déforment avec la tôle, se décollent au bord puis s'arrachent en laissant la structure (passage de roue, renfort) visible.
- Rétroviseurs : se rabattent sur un choc léger, s'arrachent sur un choc moyen (ils cassent avant les ailes), coque et miroir séparés au sol.
- Roues : pneu qui éclate puis se déchire en lambeaux, jante qui frotte le sol (étincelles), roue arrachée sur un très gros choc avec le moyeu visible.
- Châssis : sur un gros choc, la caisse se plie et se tient de travers, les roues prennent du carrossage et du pincement, l'empattement change d'un côté ; la conduite s'en ressent (tire d'un côté).

Contraintes :
- Pas de nouveau recalcul de sommets par le processeur : la tôle reste déformée dans la carte graphique (car_dent.gdshaderinc).
- Garde les performances en Low (Android abandonné, mais puces graphiques intégrées) : chaque amélioration doit pouvoir être réduite ou coupée selon la qualité (Low à xHigh).
- Les pièces arrachées restent peu nombreuses à l'écran (durée de vie, limite par voiture) ; physique simple pour les débris.
- Une pièce qui quitte la voiture est figée dans sa forme (`dbFrz` ; `CarDamage.freeze`, avec ses propres listes de bosses) et tombe sur ses points extrêmes, bosses et plis compris (`dbHull`, `dbStep` ; `DebrisShape`, `Fx._fall`). Une formule de déformation changée dans le shader se change aussi dans `dispAt` et `disp_at`, sinon les pièces flottent ou s'enfoncent. Godot : ne pas relire un maillage en pleine partie, `DebrisShape.prepare` le fait au montage.
- Ne change pas les points de vie, les seuils d'élimination ni l'équilibre du jeu sans me le demander : on travaille l'aspect, pas les règles.
- Blender : si une pièce doit être séparée, avoir un pivot (charnière) ou un intérieur visible, ajoute-la dans blend_cars.py pour tous les véhicules de la liste courante (58 le 28 décembre 2026 ; vérifier le nombre avant un changement transversal), puis refais la chaîne d'export (EXPORT=1 puis XQ=1, pack_veh.py, dfv_to_glb.py).

Va au-delà du minimum : variété d'un choc à l'autre (pas deux bosses identiques), ordre crédible de ce qui part en premier, sons et étincelles synchronisés avec l'arrachement.

Vérification :
- Scène de test scriptée et reproductible : mêmes chocs aux mêmes endroits (avant, arrière, côté, coin avant, tonneau, très gros choc frontal) sur au moins une voiture, un SUV et un 4x4.
- Captures avant/après pour chaque choc, en Low et en xHigh, mises côte à côte avec les photos de référence.
- Mesure de l'image par seconde avec 8 voitures très abîmées, avant et après le changement.
```
