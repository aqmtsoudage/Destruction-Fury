# Véhicule de référence : La Gouaille (`g1`)

**Référence actuelle de la modélisation globale du jeu : extérieur, intérieur, étanchéité, moteur** (décision du propriétaire, 27 décembre 2026). Cette consigne vaut pour tout véhicule nouveau ou refait. Elle vient de la reprise complète de `g1` (Golf I GTI 1600 de 1979) : niveau, attendus par domaine, ordre de travail, nouveautés à reprendre, contrôles. Elle s'ajoute au [bloc commun](commun.md), à la [modélisation](modelisation-vehicule.md), au [recouvrement](recouvrement-plan.md), aux guides [Véhicules](../../../guides/agents/vehicules.md) et [Dégâts](../../../guides/agents/degats.md) ; si un seuil diffère, celui d'ici vaut. Mesures, sources et limites de `g1` : [sa fiche](../../../guides/g1.md).

- Reprendre la méthode, les fonctions et les clés, jamais la géométrie. Les lettres « GTI » de `g1` sont une dérogation du propriétaire pour ce seul véhicule : ailleurs, ni marque, ni monogramme.
- Un véhicule qui apporte une méthode, une clé, une fonction ou un contrôle l'ajoute ici (§ 9) et dans le guide du domaine, dans la même pull request.

## 1. Niveau exigé

| Point | Seuil | `g1`, Standard / xHigh | Contrôle |
|---|---|---|---|
| Silhouettes | IoU d'au moins 0,99 sur chacune des quatre vues | profil 99,25 / 99,24, face 99,08 / 99,10, arrière 99,21 / 99,17, dessus 99,38 / 99,36 % | `ORTHO=1 PPM=400`, plan recalé sur les cotes officielles |
| Lignes intérieures | objectifs du [recouvrement](recouvrement-plan.md) : 3 mm de moyenne par pièce principale, médiane de 2 mm, 90 % des courbes sous 10 mm, chaque exception expliquée | médiane 2,5 mm, moyenne 3,6 mm, 61 courbes sur 63 sous 10 mm : médiane manquée de 0,5 mm (plan de la version de base, vues contradictoires) | `IDMAP=1 PPM=800 SPP=1` |
| Reflets | bandes continues sur toute la tôle, aucune facette | oui / oui | `ZEBRA=1 ONLY=body`, trois vues, dans les deux qualités |
| Poids | 50 000 (tolérance 2 000) / 200 000 (150 000 visés, tolérance 5 000) triangles, 55 groupes, 25 matières | 49 875 / 149 772 triangles, 52 / 55 groupes, 24 / 25 matières | journal d'`EXPORT=1` |
| Roues | `WHEELCLASH 0` | 0 / 0 | `CHECKW=1` |
| Coque étanche | aucun jour entre habitacle, moteur, coffre et roues, neuf ou abîmé | OK / OK | `tools/regression/etancheite_web.js`, treize états |
| Pilote | tête sous le toit, assis dans le siège, mains sur le volant | 0 écart | `pilote_web.js`, `pilote.gd` |
| Jeu | 0 erreur, six chocs sans jour, Low à xHigh, deux jeux | 0 erreur, aucun jour | `damage_test`, `web_test.js` |
| Coût | au niveau des véhicules du même budget | huit dans le champ : Low 335 ms, pour 344 (`hc`) et 314 (`aq`) ; Standard 1 437, pour 1 422 et 1 267 | `HUIT=<id>`, `realisme_web.js` |

Un seuil manqué se dit avec son chiffre et sa cause. Un bon IoU ne suffit pas : c'est le reflet, puis le gros plan dans le jeu, qui montrent une bosse ou une pièce mal posée.

## 2. Attendus par domaine

À cocher dans la fiche `guides/<id>.md`, preuve à l'appui. Exemple en image : [planche](../../../guides/vehicules/g1.jpg), [contrôles](../../../guides/vehicules/g1-controles.jpg), [jeu](../../../guides/vehicules/g1-jeu.jpg).

### Extérieur

- **Attendu.** Caisse en une seule surface aux reflets continus. Vraies ouvertures : vitres, phares, calandre, creux de plaque, passages de roue. Phares à cuvette, cannelures, ampoule et glace ; feux en relief, une matière par couleur ; calandre à vraies lames ; pare-chocs, élargisseurs et lèvre en section réelle, sans jour derrière. Chromes, plastiques, caoutchoucs et verres modelés, une matière par aspect. Aucune petite pièce oubliée : rétroviseurs, poignées dans leur cuvette, serrures, trappe à carburant, essuie-glaces et gicleurs, antenne, plaques et éclaireurs, crochets, gouttières. Dessous complet, échappement percé au bout. Jante en relief.
- **Exemple.** `G1Skin`, `g1_x`, `rim_g1` (§ 4 et 5).
- **Preuve.** IoU des quatre vues, écart des lignes intérieures, zébrures dans les deux qualités, gros plans du phare, du feu, de la roue et de l'angle arrière.

### Intérieur

- **Attendu.** L'habitacle du modèle et de l'année, entier : planche, instruments, radio et commandes, volant, colonne et commodos, console, levier, frein à main, pédales, sièges, banquette, ceintures, garnitures de porte, ciel, pare-soleil, rétroviseur, tapis, coffre. Tissu, vinyle, métal et plastique distincts, motif net. Aucune pièce ouverte à l'arrière. Pilote assis, mains au volant. Visible dès Standard (`intv=1`).
- **Exemple.** `g1_habitacle` (§ 6).
- **Preuve.** Planche et sièges à côté des photos, `pilote_web.js` et `pilote.gd` à 0 écart. **Vue cockpit : l'habitacle du modèle, pas le poste commun** (`habitacle_ck.py`, clé `hab`, § 6), instruments vivants, mains sur la jante du modèle : `mains_web.js` et `mains.gd` OK aux quatre qualités.

### Étanchéité

- **Attendu.** Une coque fermée entre moteur, habitacle, coffre et passages de roue, qui touche la tôle partout et plie avec elle. Ni jour, ni tôle transparente : voiture neuve, ouvrants partis, après chaque choc. Rien ne traverse la tôle, ni siège, ni pilote, ni moteur.
- **Exemple.** `g1_coque`, `g1_demibloc`, `g1_doublure`, `g1_cadres`, `g1_malle`, clés `tient`, `mur`, `tab` (§ 7).
- **Preuve.** `etancheite_web.js` à OK dans les deux qualités, faces retournées à 0, six chocs regardés dans les deux jeux.

### Moteur

- **Attendu.** Le moteur du modèle, à sa place et dans son inclinaison : bloc, culasse, admission, allumage, courroie, alternateur, radiateur et ventilateur, durites, batterie, servofrein, faisceau. Compartiment couleur caisse : tablier, tours d'amortisseur, traverse. Dessous de capot nervuré. Rien sous le plancher du compartiment.
- **Exemple.** `g1_moteur`, `g1_capot` (§ 8).
- **Preuve.** Capot ouvert et parti à côté d'une photo ; au gros choc avant, le moteur reste devant le tablier.

### Peinture et matières

- **Attendu.** Couleur d'origine du modèle et sa finition, identiques dans les deux jeux. Ni étoile sombre, ni bande noire là où une pièce est partie, ni quadrillage d'ombre sur les flancs.
- **Exemple.** Rouge `0xc4141c` Métallisée (`col`, `colf`) ; `aolis`, `aopart`, `aofix` (§ 9).
- **Preuve.** `paint_check` dans les deux jeux, captures au Parking puis dans une arène sombre.

### Dégâts et jeu

- **Attendu.** Ouvrants découpés sur leurs vrais joints, chaque pièce rattachée au bon panneau, structure visible derrière chaque pièce partie. Même résultat dans les deux jeux, de Low à xHigh, sous les limites de poids.
- **Exemple.** `capot`, `gate`, `lat`, `tient`, `fixe` (§ 8).
- **Preuve.** Six chocs en Low et xHigh, lots, parties d'une minute sans erreur, coût avant et après.

## 3. Ordre de travail

1. **Sources.** Version exacte, cotes officielles, plan quatre vues, et une photo nette pour chaque zone que le plan ne dit pas : phare, calandre, feux, baie moteur, dessous de capot, coffre ouvert, planche, sièges, garnitures de porte, jante.
2. **Plan recalé** sur les cotes officielles, courbes en millimètres dans un bloc de données du script. Vérifier sur photo quelle ligne est un joint et laquelle est une arête avant de s'y caler.
3. **Caisse seule, en gris**, jusqu'à 0,99 sur les quatre vues, puis zébrures. Aucune pièce avant.
4. **Ouvertures réelles** : baies, phares, calandre, creux de plaque, passages de roue.
5. **Pièces extérieures**, mesurées trait par trait.
6. **Habitacle complet**, pilote assis.
7. **Coque étanche**, moteur, doublures d'ouvrants.
8. **Ouvrants** découpés sur leurs vrais joints, pièces rattachées par clé.
9. **Export, jeu, chocs, étanchéité**, puis retour à l'étape fautive.

Contrôler après chaque étape : une erreur de caisse trouvée à l'étape 6 fait refaire toutes les pièces.

## 4. Caisse

- **Une seule surface** (`G1Skin`) : une fonction négative à l'intérieur, réunie par des maximums lissés (`_smax`) dont le rayon est le congé réel. Ni sections lissées, ni panneaux juxtaposés. Les normales viennent de la surface (`K.nrm`), jamais du maillage, et la clé `nm=1` les garde dans les deux jeux.
- **Tables en millimètres** (`EvTab`), relevées sur le plan recalé. Un lissage de table déborde au-delà de son dernier point : le vérifier là où deux tables se rejoignent.
- **Flanc** : de l'aile avant à l'aile arrière, l'azimut de la normale tourne toujours dans le même sens. Un aller-retour de 1 mm se lit comme un creux (`pn0`, entre aile et porte).
- **Arêtes et pans coupés** : les déclarer dans la surface (`coupe`, `repli`), pas les ajouter dessus. Le bord d'une pièce noire suit l'arête, sinon elle se dédouble.
- **Maillage** : densité par `NT`, contrôlée au zèbre dans les deux qualités. Autour d'un arrondi (rampe d'aile, passage de roue) et de chaque côté d'une arête (panneau du hayon, pan coupé), imposer des boucles de maillage parallèles (`kit.zone`, option `gd`) avant d'ajouter des triangles partout. La bande ne contient que ces boucles (`kit.vide`) : un seul sommet libre entre elles casse le reflet en zigzag.
- **Pli qui bute sur un passage de roue** : la rampe et le pli ont chacun leurs rangées, imposées ensemble (`g1_rampe`). Sinon le reflet se brise à leur rencontre, derrière l'aile avant et devant l'aile arrière.
- **Facettes repliées** : la simplification en laisse une ou deux par qualité. Les redresser (`ferme`) et refermer les fentes (`etanche`) avant toute découpe, sinon l'ouverture de roue sort sans sa paroi noire. `paroi` le vérifie à chaque découpe.

## 5. Pièces extérieures

Chaque pièce se pose sur la surface par projection (`kit.pts`, `kit.patch`, `kit.ring`), à 1 mm au moins de la tôle : en dessous, les paquets du jeu (positions au 1/2048 m) la font scintiller.

| Pièce | Comment | Fonction |
|---|---|---|
| Phare | cuvette cannelée opaque (`lamp`), cache d'ampoule, glace bombée transparente nommée dans `verres` | `g1_optique` |
| Feux | cabochon en relief, une matière par couleur, au fond de son logement | `g1_verre`, `g1_arriere` |
| Calandre | vraies lames devant un fond noir, filet et emblème inventé en relief ; un filet coupé par le phare se coupe parallèle par parallèle, sinon il s'amincit au croisement | `g1_face`, `g1_cercles` |
| Pare-chocs | section réelle balayée, dessus et dessous ramenés contre la caisse : aucun jour derrière. Le rang caché du dessous se pose sur le contour de la caisse à cette hauteur, toujours dans le même sens | `g1_choc` |
| Élargisseurs | courbe de Lamé, à 1-3 mm de la tôle, retour dans le passage de roue. Derrière la roue arrière, ils finissent au ras du bas de caisse, à l'écart de l'échappement | `g1_ailes`, `g1_sup` |
| Vitres | vraie ouverture, caoutchouc profilé, glace séparée en retrait (`glassx`) | `g1_vitres`, `g1_jonc` |
| Reflet du verre | normales d'une seule courbure, calées sur le milieu de la baie : la tôle s'arrondit vers la ceinture, pas le verre | `g1_glace` |
| Joints | ruban noir mat, occlusion imposée (`aofix`) | `g1_joints` |
| Jante | modelée, rendue en texture par `jante.py`, profil de relief `rimp` | `rim_g1`, `g1_rimp` |
| Dessous | longerons, réservoir, carter en tôle noire, boîte en alliage à la garde au sol du modèle, tuyau d'échappement percé au bout. Se juge au ras du sol, devant, derrière et derrière chaque roue | `g1_dessous`, `g1_tige` |

## 6. Habitacle

- Tout est modelé : planche, instruments, volant à trois branches, colonne, console, levier, pédales, sièges, banquette, ceintures, garnitures, ciel, pare-soleil, tapis, coffre. Les cotes viennent de photos, recoupées sur deux pièces connues.
- **Tissu** : le motif est dans le maillage (`g1_ecossais`), une matière par fil, bord fermé par un jonc. Pas de texture floue.
- **Galbes** : ajouter des points sur les arrondis (`g1_rond`). `odata` n'exporte pas les normales personnalisées : un coussin lisse dans Blender peut sortir à facettes dans le jeu.
- **Pilote** : placer `helmet` et `suit` d'après le siège (`g1_pilote`), dos sur le dossier, 3 cm au moins sous le ciel de toit. Aucune autre pièce en matière `helmet` ou `suit`, rien à moins de 18 cm devant la tête.
- **Pièces creuses fermées** : dos du combiné, dessus de la console, moyeu du volant, chant de la tablette, sangles à deux faces. Le pare-brise et le hayon ouvert montrent les faces qu'on croit cachées.
- `intv=1` montre l'habitacle par les vitres dès Standard.
- **Vue cockpit** : une fois le modèle fini, `tools/blender/habitacle_ck.py` en tire `hab_<id>.glb`, commun à toutes les qualités, et la clé `hab` de la fiche (`TYPES` web, `VehicleTypes.TYPES` Godot) le met à la place du poste commun. À préparer dans le modèle : `src=(grandeur, fin d'échelle)` sur chaque `g1_cadran` à aiguille vivante (`rpm`, `kmh`, `temp`) et `S['ckw']`, les places des huit témoins. À remplir dans `FICHES` : centre, inclinaison et rayon du volant, loi des bras, miroir, matières.
  - L'œil est calculé depuis le volant, avec l'échelle qui amène sa jante au rayon du kit : aucune prise nouvelle dans `mains.py`. Vérifier qu'il tombe à hauteur des yeux du pilote et sous le ciel de toit.
  - **Levier de vitesse** : la clé `levier=(base, pommeau)` de la fiche sort soufflet, tige et pommeau dans un nœud `levier` à part, que la main du pilote déplace. Pommeau d'environ 2,6 cm de rayon, à moins de 60 cm de l'épaule ; rien autour sur 5 cm. Sans cette clé, le jeu garde le levier du poste commun.
  - Bout des branches pincé sous la jante (`habitacle_ck.py`) : sinon le gant les touche en se replaçant à mi-braquage.
  - Volant à quatre branches (`u5`) : les bras contournent des branches à 0, 180 et -90 degrés seulement. Les bouts des branches affleurent donc le devant de la jante sur les quatre derniers centimètres, sinon les doigts qui passent derrière les traversent.
  - Deux clés de fiche venues de la Savane (`rv`) : `jante=1` garde la jante du modèle au lieu de l'anneau rond (volant à méplat ; section de 15 à 18 mm de rayon, méplat à moins de 1 cm du cercle, sinon la main le touche en tournant) ; `auto=1` laisse un sélecteur de boîte automatique immobile, la main se pose dessus sans le déplacer.
  - Deux clés de fiche venues de l'Effe-560 (`tw`). `roue='truck'`, avec `bras='truck'`, pour toute la catégorie Camions : le jeu y serre une jante de 47 cm et de 27 mm de section, l'œil est plus haut et les bras plus ouverts ; avec la jante des voitures, les mains la traversent de 8 mm. `colonne=1` : levier de boîte au volant, pris dans `stcol` par morceaux entiers à moins de 4 cm du trait base-pommeau ; il suit la main. Le nom des autres commodos et de la colonne ne change pas, mais aucun ne doit entrer dans ces 4 cm.
  - Clé `meplat=(distance du centre au plat, rayon de raccord, place la plus basse des mains en degrés)`, venue du Galet (`cp`) : la jante du kit est refaite avec un vrai méplat, sans limite de profondeur, et les mains ne descendent pas jusqu'au coin. À préférer à `jante=1` dès que le méplat s'écarte de plus de 1 cm du cercle. `mains_web.js` et `mains.gd` mesurent le contact sur ce contour.
  - Les noirs du modèle sont relevés (`noir`, `ciel`) et l'occlusion est cuite avec la part de dehors vue par les vitres : sans cela, l'intérieur est un aplat noir en plein jour.
  - Rétroviseurs vivants : le jeu remplace la matière `ck_mirror` de l'habitacle et la glace de `mirL` et `mirR` par une image de l'arrière. La glace extérieure a sa propre matière (`glace`, `mirg`…), d'un seul tenant, tournée vers l'arrière et devant sa coque. Preuve : `miroirs_web.js` et `miroirs.gd` à OK, images regardées.
  - Les portes restent celles du véhicule : leurs groupes ont `porte` pour clé, elles partent avec leur panneau.

## 7. Coque étanche

Une coque fermée sépare le moteur, l'habitacle, le coffre et les roues : tablier, auvent, plancher, joues, bas de caisse, passages de roue, cloison arrière (`g1_coque`, `g1_demibloc`, `g1_doublure`, `g1_cadres`, `g1_malle`).

- Elle **touche la tôle partout** et se déforme avec elle : même formule, mêmes bosses. Un jour invisible au repos s'ouvre au premier gros choc.
- Elle est en matière `paint`, dans un groupe nommé par `tient` : le jeu la peint des deux côtés, sans décor. Une tôle d'une seule face devient transparente vue de l'autre côté.
- Chaque ouvrant a son cadre à gradin, qui passe sous le bord du panneau, et sa doublure.
- `mur` donne au jeu la peau de la caisse en cases de 10 cm : l'habitacle et le pilote restent derrière la tôle, si enfoncée soit-elle.
- Le bloc moteur reste rigide et recule de 10 cm au plus ; ce qui l'entoure s'écrase contre le tablier (`tab`) sans le traverser : un point retenu suit celui du tablier qu'il avait en face, de côté comme en long.
- Rien ne perce le plancher : réservoir, tunnel et longerons compris.

**Sens des faces.** Les deux jeux ne dessinent pas une face vue de dos (la matière `paint` exceptée) : une face retournée est un trou. Orienter chaque pièce par morceau entier (`g1_sens`), pas face par face : aux arrondis, `orient_faces` se trompe.

**Ajouts de la Savane (`rv`)**

- **Envers d'une tôle fine** : le décaler de 1,2 mm au moins (`rv_revers`). Les positions des paquets sont au 1/2048 m, environ un demi-millimètre : plus près, les deux faces se confondent. L'envers garde le nom d'objet de l'endroit, sinon ils se séparent au premier choc.
- **`g1_lame` choisit le sens d'un morceau à la majorité des aires** vers le point `vers` : une pièce en caisson peut basculer d'un bloc. Prendre un point lointain du côté regardé, puis contrôler capot et hayon retirés.
- **Une pièce `static` posée au-dessus de l'auvent part avec le capot** : le masque du bas de pare-brise va dans `coque`.
- **Budget Standard** : `rv_elague` retire les faces qu'on ne voit ni de dehors, panneaux retirés, ni depuis l'habitacle, puis fusionne les facettes presque coplanaires (ni la peinture ni la coque). Prévoir les deux familles de points de vue : du dehors seul, il retirait la garniture du coffre. Une facette gauche, coupée en triangles, se cache elle-même : ignorer ses propres triangles dans le rayon, sinon une facette bien visible disparaît (fenêtre dans le cache moteur).
- **Couleur de caisse vue du poste de conduite** : les feuillures de porte, le dessus du seuil et les coins d'auvent sont noirs du côté de l'habitacle, sinon un liseré de la teinte entoure les portes fermées.
- **Garnitures de deux portes d'un même côté** : les nommer `porte`, pas dans `tient`. Avec le genre `door`, le web les rattache à la première porte du côté et Godot à la dernière.

## 8. Ouvrants, doublures, moteur

- **Découpe en jeu sur les vrais joints** : `capot`, `hcb`, `hcr`, `gate`, `gaten`, `lat`. Un joint dessiné et une découpe à 5 mm l'un de l'autre se voient dès que la porte part.
- **Qui part avec quoi** : `tient={objet: (genre, clé, ouvrant)}` ; `fixe` pour une pièce qui touche un ouvrant et doit rester (calandre au bord du capot). Une antenne ou un feu posé à cheval sur un joint part avec le mauvais panneau : le poser franchement d'un côté.
- **Dessous de capot** : cadre en caisson et nervures (`g1_capot`). Une tôle lisse et noire se voit à chaque capot ouvert.
- **Moteur** : objet `moteur`, matières `mo_*`, clé `tab` ; l'export en fait deux finitions et une palette (`pal`), donc deux dessins quel que soit le nombre de teintes. Sans `tab`, un objet `moteur` reste une pièce ordinaire (`u8`, `dp`, `mx`, `ct`). Rien sous le plancher du compartiment : une boîte de vitesses qui dépasse coûte 0,6 point d'IoU de face. Chaque durite, fil ou tuyau part d'une pièce et arrive sur une autre : un bout en l'air se voit capot ouvert.

- **Place du bloc** : le jeu en tire seul une boîte rigide, devant laquelle la tôle bute. Le poser à sa vraie distance de la calandre et du pare-chocs : trop près, l'avant ne plie presque plus (`tw`, `jp`). Moteur modelé dans `moteur`, `trunkin` (arrière) ou `malle` (avant), 400 triangles au moins, sinon le jeu y voit un bac à bagages. Règles : [Dégâts](../../../guides/agents/degats.md#enfoncement-limité-et-moteur-rigide).

Sens de chaque clé : [Dégâts](../../../guides/agents/degats.md#coque-étanche-modelée).

## 9. Nouveautés à reprendre

Ce que le chantier `g1` a ajouté au dépôt. Sans la clé ou l'inscription, un véhicule ne change pas ; un véhicule nouveau ou refait s'en sert.

### Bras du pilote (tous les véhicules)

La manche est un tissu simulé (`tools/blender/manches.py`) sur un bras anatomique, avec ses correctifs selon le coude et la torsion ; un véhicule n'a rien à fournir. Même méthode pour tout autre tissu porté par le pilote : simuler à la pose vue en jeu, garder l'écart aux poses extrêmes, laisser le jeu doser. Pièges rencontrés : un tissu qui ne fait que freiner sur la peau glisse et s'entasse au coude, il lui faut une accroche ; une grille trop fine donne des griffures, simuler vers 4 mm puis affiner en courbes ; un galon qui suit chaque glissement ondule, le redresser.

### Clés de la fiche `SPEC0`

| Besoin | Clés | Effet |
|---|---|---|
| Reflets nets | `nm=1` | les deux jeux gardent les normales de la surface, arrondi fin (`nrm8`), même quand un ouvrant part |
| Jante en relief | `rimp` | profil de révolution, du centre visible au côté caché, en rayons de jante ; la texture de face (`jante.py`) s'y projette ; plate de loin et en Fury |
| Ouvrants sur leurs joints | `capot`, `hcb`, `hcr`, `gate`, `gaten`, `lat` | contours du modèle au lieu de rectangles déduits |
| Écran de caméra ou autre glace vivante | `glace` (`FICHES` de `habitacle_ck.py`) | préfixe de la matière changée en `ck_mirror` près de `miroir` ; par défaut `chrome` |
| Vitesse chiffrée animée | `S['ckn']` (`blend_cars.py`) : par rang (unités, dizaines, centaines), les chiffres 0 à 9 en quadrilatères | pièces `chf_R_D` de `hab_<id>.glb`, une seule montrée par rang dans les deux jeux ; ne rien modeler de fixe à cet endroit |
| Qui part avec quoi | `tient`, `fixe`, matière de face « nom.clé » | plus de recherche de contact |
| Étanchéité | `tient` en matière `paint` | tôle de structure couleur caisse ; l'habitacle est retenu derrière la tôle sur tous les véhicules, `mur` étant mesuré sur le modèle |
| Cellule fixe sans coque complète | `cell` (exemple `o6`) | tablier, coques de roue, plancher et ciel restent sur la caisse, sous sa tôle, et affichés en vue cockpit |
| Tôle mince vue des deux côtés | `deux` (exemple `o6`) | triangles doublés, retournés, à l'export |
| Moteur modelé | objet `moteur`, matières `mo_*`, `tab` | deux finitions et une palette (`pal`, remplie par l'export), bloc rigide, accessoires écrasés contre le tablier |
| Habitacle dès Standard | `intv=1` | vitres transparentes et habitacle du modèle |
| Glace d'optique | `verres` | transparente, non dessinée en Low |
| Ombres propres | `aok`, `aolis`, `aofix`, `aopart`, `aonu`, `aomax`, `hidao` | rayons par sommet, étoiles sombres, joints, bande noire sous une pièce arrachée, tôle vue ouvrant parti, tôle de structure vue de l'habitacle, pièces cachées |
| Moins de groupes | `fusmat` | matières voisines réunies |
| Finition d'origine | `colf` (`TYPES`, `REAL`) | finition et second ton de `col` |

Détail des clés de dégâts : [Dégâts](../../../guides/agents/degats.md#coque-étanche-modelée).

### Vue cockpit

`tools/blender/habitacle_ck.py` (`FICHES`, § 6) ; clé `hab` ; `ckHab`, `ckRdy` et `cockpit` dans `docs/index.html`, `_build_hab` et `_hab_mat` dans `car_cockpit.gd`. Sans la clé, un véhicule garde le poste commun à sa famille.

Combiné sur écran (exemple `x3`) : `curseur=1` dans la fiche remplace les aiguilles par un repère clair qui suit la graduation.

### Outils du script Blender

Fonctions du bloc `G1` sans cote de la Golf, à appeler telles quelles :

| Pour | Fonction |
|---|---|
| Orienter une pièce par morceau entier | `g1_sens` |
| Nappe aux normales imposées, nappe tournée vers un point | `g1_nap`, `g1_lame` |
| Bande, joint ou caoutchouc le long d'une courbe | `g1_ruban` (`bi` : bouts en biais), `g1_jonc` |
| Fil, tube, durite, soufflet, tuyau percé | `g1_tige`, `g1_tuyau` |
| Pièce tournée, bloc chanfreiné, petit relief | `g1_tour`, `g1_rev`, `g1_pave`, `g1_bloc` |
| Plaque, plaque percée, profil extrudé | `g1_plat`, `g1_perce`, `g1_extr` |
| Texte ou motif en relief | `g1_txt`, `g1_relief` |
| Phare rond, cabochon de feu | `g1_optique`, `g1_verre` |
| Reflet d'une glace plane | `g1_glace` |
| Cadran d'instrument, aiguille vivante en vue cockpit (`src`) | `g1_cadran` |
| Coussin, arrondi, tissu à carreaux | `g1_coussin`, `g1_rond`, `g1_ecossais` |
| Points ramenés sous la tôle | `g1_rentre` |
| Peau de la caisse pour le jeu (`mur`) | `g1_mur` |
| Courbe allégée à tolérance donnée | `g1_idx`, `g1_tri` |

Caisse, code commun : `ev_zones` accepte dans `gd` des décalages, des boucles et des lignes ouvertes, et `kit.vide` réduit la bande à ces boucles ; `ferme` et `etanche` de la surface referment le maillage avant découpe ; `paroi` (m²) fait reprendre une découpe qui a perdu la paroi d'un passage de roue.

### Comportements des deux jeux

| Comportement | Web (`docs/index.html`) | Godot (`scripts/vehicle/`, `shaders/`) |
|---|---|---|
| Ouvrants tracés | `panDefs`, `cutPan` | `_pan_defs`, `_contour`, `_side_def`, `panel_cut.gd` |
| Tôle de structure, deux faces, sans décor | `aRig` 2, `gStr` | `dent_k` + 4, `car_paint.gdshader` |
| Pièce rattachée par clé | `supOwn` | `_own_of`, `_sup_own` |
| Habitacle et pilote derrière la tôle, tous les véhicules | `murOf`, `murAttr`, `CH_MUR` | `tools/veh_mur.py`, `wall_uv`, `car_part.gdshaderinc`, `CarPilot.add` |
| Fond de passage de roue arrêté avant l'habitacle | `archIn` | `CarCorners.arch_in` |
| Moteur du modèle, compartiment modelé | `palGeo`, `engBay`, `bayShell` | `_own_engine`, `_coque_bay`, `engine_bay.gd` |
| Moteur retenu par le tablier | `CH_FW`, `uFz` | `tab_z` |
| Feu broyé au-delà de 45 cm | `lightFlat` | `_light_flat` |
| Roue arrêtée au fond de son passage | `vis` | `_wheels_vis` |
| Jante en relief | `wheelGeo`, `wheelLod` | `WheelMesh._relief` |
| Finition d'origine | `finOf` | `Shop.finish` |

Tables à compléter par identifiant quand le modèle en a besoin :

| Web | Godot | Quand |
|---|---|---|
| `UBOWN` | `CarExtras.OWN_UNDER` | dessous de caisse complet dans le modèle : le châssis commun n'est plus dessiné |
| `ARMP` | `CarCorners.ARM_PIVOT` | passage de roue plus bas que le plancher : sinon le bras arrière s'arrête dans le vide |
| `SPRN` | `CarCorners.DARK_SPRING` | ressorts noirs d'origine, visibles entre pneu et aile |
| `FLUSH` | `CarDamage.FLUSH` | détails à fleur de tôle |
| `shadowSide` dans `buildV` | aucune | grands flancs plats avec vitres transparentes : quadrillage d'ombre propre |

### Apports d'autres véhicules

| Véhicule | Apport | Quand |
|---|---|---|
| `o8` (La Déesse) | Cellule fermée sans `tient` ni `mur` (`o8_cellule`, `o8_nappe`) : parois doublées en pièces fixes, tenues à plus de 6 cm des ouvrants, bavettes jusque sous la tôle. L'habitacle passe en pièces fixes pour plier avec elle | fermer un véhicule livré sans refaire sa caisse ni ses ouvrants ; pour un véhicule refait, prendre la coque de `g1` |
| `wg` (Volvic 242) | Quatre portes à garnitures : `porte=('int','porte',None)`, et la base de chaque accessoire de porte à moins de 5 mm de la tôle. À `None`, le contact décide ; depuis la PR 284, une pièce nommée suit aussi la porte à sa hauteur (`supOwn`, `_sup_own`) | berline, break ou SUV à garnitures modelées. Contrôle : aucune pièce en l'air, les quatre portes parties |
| `wg` | Matières de l'habitacle à nom propre (`wg_sol`, `wg_vinyle`, `wg_ciel`) au lieu de `seatm`, `dashm`, `ciel`. Le Web gardait par nom la première teinte chargée ; depuis la correction de `vMat`, un nom commun à deux fiches garde les réglages de chacune. Reprendre les mêmes réglages quand c'est possible : la matière est alors partagée | tout habitacle modelé |
| `wg` | Sens des faces d'une coque de planche pris depuis l'intérieur de la pièce, pas vers le milieu de l'habitacle : `g1_sens` suit la plus grande surface, et le dessus l'emporte sur la façade, alors invisible | planche, console et toute pièce creuse. Contrôle : rayons lancés depuis les sièges, aucune face non peinte touchée de dos |
| `wg` | `wg_caches` : encadrement noir de lunette rangé dans l'objet du hayon par la matière « nom.volet ». Le jeu ne découpe que la tôle peinte ; joints et cadres noirs de la caisse resteraient en l'air. La caisse est dessinée des deux faces, pas le hayon : ajouter la face intérieure, à 1,5 mm (`etancheite_web.js` saute une face exactement confondue) | hayon à lunette encadrée. Contrôle : ouverture nette, hayon parti |
| `wg` | Surfaces confondues cherchées sur le modèle exporté : triangles projetés sur une grille de 4 mm, deux matières de même orientation à moins de 0,6 mm. Repères, glaces et cuvettes à 0,8 mm au moins de leur fond, 1 mm si possible ; flancs de siège plus larges que le coussin sur toute la hauteur | tout habitacle ou moteur modelé. Contrôle : ne reste que ce qui est caché |
| `o8` | Moteur avant dans le groupe `malle` avec `engar` (`o8_moteur`), sans `tab` : le tablier est reculé, le moteur raccourci | même cas |
| `o8` | Facettes jamais vues fondues pour payer les pièces ajoutées (`o8_cache`) | budget de triangles plein |
| `o3` (La Précieuse) | Première coque `tient` à **moteur arrière** (`o3_coque`) : cloison inclinée entre banquette et moteur, tablette sous la lunette, coffre avant et baie arrière chacun avec gouttière et parois. Pas de `tab` : moteur dans `trunkin`, coffre dans `malle`, contour du couvercle dans `lid` | voiture à moteur arrière |
| `o3` | Feuillures intérieures (`o3_feuillures`) : lame noire continue, de 5 mm sous le bord de chaque vitre jusqu'à 45 mm derrière la garniture, moins près d'une autre vitre. À 17 mm, la neuve passait mais pas le tonneau (1 ‰ en xHigh) : pavillon enfoncé, garniture et vitre s'écartent. Sans elle, on voit dehors par le dos des encadrements : 3 à 6 ‰ de jours sur la voiture neuve, 0 après **À ranger avec les joints de vitre (`trim`), pas avec l'habitacle** : au tonneau, l'habitacle se plie moins que la tôle et découvre un jour | vitres posées sur la tôle, encadrements d'une seule face |
| `o3` | Pavillon et montants tirés de la tôle elle-même, retournée et rentrée de 11 mm (`o3_doublure`) : la garniture finit exactement au bord des vitres | garniture proche de la tôle |
| `o3` | Plancher à 0,2995 m (cote réelle), au-dessus des traverses du châssis commun ; `chassis_web.js` : 0,0 % sans hauteur propre dans `UBMAX` | plancher bas, châssis commun gardé |
| `o3` | Parois de la baie (`trunkin`) arrêtées derrière la cloison inclinée : le coin d'une paroi droite dépassait dans l'habitacle, visible couvercle ouvert. `etancheite_web.js` ne le compte pas (moteur classé « habitacle ») : compter aussi les pièces `trunkin` et `malle` vues du siège | cloison inclinée, moteur derrière l'habitacle |
| `o3` | Bord intérieur de l'aile (`lat`) sur sa crête : voir le piège Godot de [Dégâts](../../../guides/agents/degats.md) | ailes galbées, plus hautes que le capot |
| `o3` | Entourage chromé de la vitre de porte dans un groupe `cadre` de `tient`, confié à la porte (`('static','cadre','door')`) : sinon il reste suspendu dans le vide quand elle s'arrache | encadrement qui fait partie de la porte |
| `o3` | Dessous de caisse nommés `trim`, jamais `skid` au-delà du pare-chocs : `skid` range la pièce avec le pare-chocs, qui emportait en tombant tableau de bord et sièges posés sur elle. Contrôle : lire `c.supR` dans la page (cible de chaque morceau) ; aucun groupe `int` hors garniture de porte ne doit suivre une pièce | tôle ou carter sous le plancher |
| `o3` | Pied-de-poule en maillage (`o3_pepita`) : fond clair à colonnes beiges, dents noires de quatre à six triangles posées 1,2 mm au-dessus ; deux fois plus fin qu'une grille de cases au même prix | tissu à motif |
| `o3` | Allègement en fin de construction (`o3_cache`, xHigh) après `HUIT=<id>` ; ne jamais y mettre coque, feuillures ni tissu (`garde`), et rejouer `etancheite_web.js` après | intérieur au-delà de 40 000 triangles |
| `o3` | Branches du volant qui rejoignent l'avant de la jante, à 14 mm au moins devant son plan : les gants la serrent par derrière et touchaient des branches à plat | volant à quatre branches |
| `o2` (La Flèche) | Moteur arrière et cellule complète : `o2_cellule` (cloison entre sièges et moteur, coques des quatre roues, cuves des deux coffres) avec `cell` et un `tient` minimal, qui fait buter les roues repoussées sans refaire la caisse | moteur arrière, ou cellule ajoutée à un véhicule livré |
| `o2` | Paroi vue des deux côtés (`o2_deux`) : envers posé 1,2 mm derrière l'endroit. Deux faces dos à dos au même endroit se masquent l'une l'autre dans `etancheite_web.js` et comptent comme un trou | cellule à parois minces |
| `o2` | Feuillure le long du vrai bord arrière de la porte et lame derrière chaque cadre de vitre, de la vitre au ciel, à la custode ou à la garniture : sans elles, 7,6 ‰ des rayons partis de l'habitacle sortaient par le dos de la tôle, qui n'a qu'une face | tôle d'un seul tenant, vitres posées dessus |
| `o2` | Grille `mur` commencée sous le bas de caisse (`o2_mur`, première rangée à 15 cm, donc nulle) et flancs nuls derrière la cloison : commencée plus haut, elle fait passer le dessous de la voiture et la baie moteur pour de l'habitacle | voiture très basse, moteur arrière |
| `o2` | Parois intérieures qui se recouvrent posées à des niveaux différents : ciel 5 mm sous la doublure des vitres, garniture 4 mm devant la tôle de porte. Au même niveau, ou à 0,5 mm, elles se traversent en dents de scie dans la vue cockpit | tout habitacle à doublures |
| `o2` | Couvercle de moteur arrière (`lid`) arrêté avant la face arrière : le jeu prend toute la tôle du contour, panneau de plaque compris s'il est dedans. Porte sur son joint par `lat`, rendue convexe par `o2_enveloppe` | moteur arrière, poupe verticale |
| `o2` | Branches du volant et base du levier réglées au banc `mains_web.js` : branches à 4° et 176° et tunnel abaissé de 18 mm pour que gants et manche ne les traversent plus | vue cockpit propre |
| `x3` (Rapace) | Feux réunis par projecteur (`x3_feux`) : un groupe par côté au lieu d'un par lampe, sept groupes en tout | limite de 55 objets atteinte |
| `x3` | Garnitures de portes en pièces fixes tenues par contact, faites avant que `tient` vers `door` sache choisir entre deux portes d'un même côté ; pour un nouveau véhicule, `tient` suffit | berline, SUV, tout véhicule à quatre portes |
| `x3` | Caisson caché collé à la peau de porte, derrière la garniture : il suit la porte et entraîne tout ce qu'elle porte ; bords de garniture à 3 cm du bas de caisse et des montants | portes arrachées : poignées et joncs restaient en l'air sans que les bancs de dégâts le voient |
| `x3` | Contour de porte (`lat`) monté jusqu'au toit, bord de vitre compris ; encadrement de vitres coupé au milieu des montants et rangé par porte (`nom.vitav`, `nom.vitar` et clés de `tient`) | vitre et encadrement partent avec la porte, rien ne reste en l'air |
| `x3` | Boîtier de feu arrière coupé au joint du hayon (3 mm, comme le vrai joint) | la moitié portée par le hayon part avec lui |
| `u5` (Le Colosse) | Coque de `g1` limitée à la cabine, cloison pleine, `mur` arrêté à la cloison (`u5_mur` : première case vide, rien n'est retenu derrière) ; ouvrants du chargement (`pan`) gardés à côté de `tient` | fourgon à cabine séparée |
| `u5` | Porte au bas avant creux : dans `lat`, l'aile passe avant la porte. Son bord bombé suit le creux qu'un contour convexe de porte ne sait pas suivre | joint de porte concave |
| `u5` | Tour de vitre côté habitacle (`g1_envers(kit.patch(…))`) : garniture et sérigraphie posées dehors sont invisibles de dos. Son bord passe sous la tôle, la jupe de la glace descend jusqu'à lui | toute vitre à encadrement posé |
| `u5` | Plancher de tôle sous celui de la soute, passages de roue arrière et moitié arrière des passages avant modelés : `tient` retire les fonds communs | fourgon, benne, plateau |
| `u5` | Moteur diesel complet, deux turbos étagés, courroie en enveloppe convexe des poulies (`u5_env`), durites annelées par rayon alterné (`g1_tuyau`) | baie moteur vue de près |
| `u5` | Véhicule à ouvrants tracés (`pan`) : en Standard, le web réunit l'habitacle en un maillage par valeur de `tient` (une clé absente de `tient` reste au calcul de contact ; `fixe` n'y joue pas). Garnitures de porte en genre `static` (Standard seulement), morceaux de l'habitacle reliés par des aiguilles sans largeur (`u5_lien`), `fixe=(…,'int')` en xHigh. Contrôle : arracher une porte et regarder siège, planche et poignée de tirage | fourgon ou véhicule à clé `pan` dont l'habitacle se voit dès Standard |
| `u5` | Loi de bras `fourgon` (`mains_lois.json`, `bras='fourgon'` dans `habitacle_ck.py`) : volant à 34°, même œil que `x4`. Reprendre les courbes d'une autre inclinaison casse le poignet (30° au lieu de 20°) : roulis `fi`, obliquité `be` et coude `co` se recalculent pour chaque `inc`. Contrôle : `mains_web.js` et `mains.gd` | fourgon, utilitaire à volant couché |
| `u5` | Fermeture avant des demi-blocs : derrière le grillage de calandre (6 cm), jamais à 1 cm sous le contour, sinon deux pans de tôle bouchent les coins de la grille. Tout ce qui est posé sur le capot (grille, ouïes) reçoit la clé `tient` du capot | toute calandre ajourée, tout capot à prises d'air |
| `u5` | Encadrement de vitre d'un seul tenant avec une partie fixe (pointe de custode) : le couper au joint et donner la clé `tient` de la porte à la partie mobile ; rebord de l'ouverture (`kit.hole`) en peinture, pas en joint. Contrôle : `vitres_portes` web et Godot | porte qui emporte toute sa vitre |
| `w2` (La Baronne) | Coque à clés `tient` posée dans une caisse d'une seule grille, sans refaire la tôle (`w2_cellule`, `w2_cadres`, `w2_baie`, `w2_malle`, `w2_doublure`) : chaque pièce est calée sur les lois de la caisse (`w2_cote`, `w2_dessus`, `w2_vitre`) ou sur elle (`rtop`, `rfront`) | berline déjà livrée |
| `w2` | Quatre portes : porte arrière découpée avant l'avant dans `lat`, sur le joint milieu exact ; son bord au-dessus de la roue, creux sur la vraie voiture, est remplacé par sa corde (3,6 cm d'écart au plus) | contour de porte non convexe |
| `w2` | Doublure du passage de roue élargie de 2 cm (`W2_JEU`) : après un gros choc, la caisse s'affaisse et la roue monte de 5 cm ; plus serrée, la roue traverse la doublure | pneus larges, peu de jeu |
| `w2` | Pied avant doublé côté dehors, de la charnière au tablier : sans lui, une aile arrachée découvre l'envers de la joue, donc le vide | toute coque à clé `tient` |
| `w2` | Pièces cachées ramenées sous la peau (`w2_rentre`), puis contrôle par rayons lancés du dehors : premier impact du paquet avant et du paquet après, tout écart de 0,4 mm à 30 cm est une pièce qui perce. Ni la silhouette ni l'étanchéité ne le voient | coque, doublure ou moteur ajoutés à une caisse validée |
| `w2` | Hauteur d'assise réglée sur le pilote commun (`docs/veh/pilote.glb`), pas sur le pilote simplifié du modèle : ses cuisses passent 0,64 m sous le centre du casque. Assise trop haute, il ne reste que les genoux | siège vu par une porte arrachée |
| `w2` | Garniture de coffre à plus de 3 cm de la tôle derrière la roue : l'envers du retour d'aile, peint donc dessiné, la traverse | coffre ou panneau bordant un passage de roue |
| `w2` | Platine de rétroviseur plaquée au triangle de vitre : un pied enfoncé de quelques centimètres se voit de l'habitacle | rétroviseur posé sur la vitre |
| `u8` (Le Furieux) | Jambes du modèle = place des pieds du pilote commun (`pilFit`) : les finir avant le passage de roue avant, sinon `etancheite_web.js` compte un percé du pilote que la géométrie du modèle n'explique pas | cabine avancée ou roue près des pieds |
| `u8` | Aucune pièce d'une autre matière que la combinaison dans la teinte `suit` (ici `u8rouge`, harnais à part en `u8sangle`) : le jeu prend les gros morceaux de cette matière pour le pilote | harnais ou extincteur de même couleur que la combinaison |
| `u8` | `mur` au coin du pare-brise : garder le minimum des deux coins de la case (`u8_mur`), sinon un point au-dessus de la vitre compte comme habitacle | pare-brise très incliné ou galbé |
| `u8` | Levier nommé `dash` et pied de tige posé juste au-dessus de la base de la fiche : `habitacle_ck.py` le range alors tout entier dans le levier animé, sinon le bas reste fixe et la main le traverse | levier de course sur le plancher |
| `d1` (La Turinoise) | Coque à quatre portes : quatre entrées `door` dans `lat`, une par porte (`d1_lat`, `d1_contours`). La clé `porte` reste absente de `tient` (valeur `None`) : `tient` rend une pièce au premier ouvrant de son côté, la garniture arrière partirait avec la porte avant. Chaque garniture touche donc sa porte à moins de 3 cm et tout le reste (planche, sièges) en est à plus de 4 cm ; l'écart est comblé par des joues prises dans `coque` | carrosserie à plus de deux portes |
| `d1` | Tôle interrogée par rayons (`D1Peau`) : la coque se pose sur la peau finie, sans recopier sa loi de forme | caisse sans fonction de surface |
| `d1` | Lèvre de joint croisée avec la jupe du hayon (`d1_coque`, `d1_volet`) : une fente droite de 4 mm laisse passer un rayon rasant dans l'angle | jour dans l'angle d'un ouvrant |
| `d1` | Matières `helmet` et `suit` réservées au pilote : une marque de cadran dans l'une d'elles déplace la tête et les mains en jeu (`pilFit`) | combiné modelé |
| `ji` (Zouzouki Jimmi) | Envers des joints de vitre (fin de `ji_volets`) : un joint à une seule face est un trou vu de l'habitacle, même sur une coque étanche. Bande à 5 mm sous la peau, 17 mm sur la vitre, rangée avec l'ouvrant qui la porte | toute caisse à vitres creusées, avec `mur` et `tient` |
| `ji` | Dessous de plancher et face extérieure du pied de montant avant : sans l'aile, une face tournée vers l'habitacle ne ferme rien de dehors | ailes amovibles |
| `ji` | `ji_allege` avec `JI_TOL` : en Standard, chaque pièce rapportée perd les triangles qui ne changent pas sa forme, écart de surface mesuré dans les deux sens. Caisse, verre, coque et doublures exclus. Ici 64 300 triangles ramenés à moins de 50 000, caisse identique | budget Standard plein après ajout du moteur et de l'habitacle |
| `ji` | Pièce portée par un ouvrant (roue de secours du hayon) déclarée dans `tient` avec son ouvrant : elle part avec lui au lieu de rester suspendue | roue de secours, échelle ou porte-bagages de hayon |
| `ji` | `hcb` relevé au niveau du joint dessiné : plus bas, la découpe du capot mord sur la lèvre fixe et son bord se déchiquette | capot à retombée avant |
| `rd` (Baroudeur) | Toit et montants noirs tenus par les ouvrants (`rd_tole`) : `cutPan` ne découpe que la peinture. Le cadre noir devient une pièce à clé (`trim.cadre`, `trim.volet`), doublée d'une peau peinte cachée 4 mm dessous, que la porte ou le hayon emporte | bandeau de vitres, montants ou toit d'une autre couleur que la caisse |
| `rd` | `mur` déclaré par le modèle (`rd_mur`) : `veh_mur.py` et `murOf` ne mesurent que la peinture, les vitres et la benne, donc pas un toit noir, et le pilote le traversait au tonneau | toit noir |
| `rd` | Habitacle rattaché à la caisse : `tient` reçoit `dash`, `seat`, `stw`, `stcol`, `drv` et `helm` vers `int` sans ouvrant, et la planche a des sections serrées, à plus de 2 cm des garnitures. Sinon le jeu devine par contact et la planche part avec les portes. À contrôler portes retirées | habitacle modelé avec des garnitures de porte |
| `rd` | Volant à quatre branches : `mains_web.js` refuse une branche basse à plus de 0,075 du centre ou dont le dos passe derrière la jante ; assise avant sans bourrelet au bout, sinon les manches la touchent braqué à fond | clé `hab` |
| `hc` (La Tranchante) | Moteur modelé dans `moteur` avec `tab`, cellule avec `cell`, sans `tient` : le bloc rigide des deux jeux s'applique et le reste des comportements communs ne change pas | moteur avant d'un véhicule livré ; ne pas ajouter `tient` à moitié, elle retire les parois communes des roues |
| `hc` | Doublure de la caisse (`hc_doublure`) : copie de la tôle finie, retournée, rentrée de 3 à 7 mm, réduite par l'erreur la plus faible, puis repoussée sous la tôle réelle point par point ; arêtes de pavillon de plus de 36 cm recoupées. Une réduction par angle passait au-dessus de la tôle dans les creux | fermer pavillon, montants et angles arrière |
| `hc` | Tôles de flanc, de seuil et de retour de voûte en **deux faces**, à 4 à 6 cm sous la tôle (`garde`) : pliée, une tôle à une face ressortait par un creux et devenait transparente vue de dehors | parois du flanc derrière une porte ou au-dessus d'une roue |
| `hc` | Accoudoir et poignée soudés au panneau de porte par une languette cachée (`LANGUETTE`) | sous Godot, une pièce qui ne touche pas son panneau restait en l'air, porte partie |
| `hc` | Retrait des faces jamais vues par lancer de rayons (`hc_invisibles`), les cadres de doublure ne servant pas d'écran ; points jusqu'aux bords et regards du dehors. Quatre points par triangle ne suffisaient pas : pommeau, bords d'écran et ceintures avaient disparu | budget de triangles plein |
| `ht` (Puce) | Coque, moteur et habitacle ajoutés à une caisse existante sans la redessiner : matières de face « nom.clé » posées par position à la fin de `hullfix_ht`, `hti_bas` (le bas du joint de vitre part avec la porte) | fermer un véhicule dont la caisse est déjà validée |
| `ht` | Dos des joints de vitre (`hti_joints`) : une bande noire du bord de l'ouverture au bord du verre, 13 mm derrière la garniture. Sans elle, l'habitacle voit dehors tout autour des glaces : 20 ‰ des rayons, plus que tout le reste réuni | tout véhicule à coque modelée |
| `ht` | Dessous complet logé dans un creux (`hti_dessous`) : la tôle plate du dessous monte de 5 cm entre les longerons, les pièces restent au-dessus du bas de caisse. Silhouettes inchangées. Va avec `UBOWN` et `OWN_UNDER`, car le châssis commun traverse un plancher bas | caisse à dessous plat |
| `ht` | Branches du volant amincies à 5 mm près de la jante : plus épaisses, les doigts les touchent dès un demi-tour (`mains_web.js`, « branche ») | volant à branches larges |
| `ht` | Logement creusé dans la planche derrière le combiné (`sec(..., e)`) : sinon la face de la planche passe 3 à 5 cm devant les cadrans et le conducteur ne voit que du plastique. Regarder `mains_web.js` `out=` en vue `fixe`, pas seulement les bancs, qui restent OK | combiné posé en retrait |
| `ht` | Baguettes de flanc coupées aux joints de porte et au milieu de la porte (`hti_baguettes`), en morceaux de moins de 1,30 m en jeu : chacun suit en entier son ouvrant. Plus long, le jeu le découpe par tranches et un bout reste en l'air porte arrachée | baguette ou lisse le long d'une porte |
| `ht` | Cadran d'origine gradué de façon non linéaire : le jeu tourne l'aiguille linéairement, donc chiffres d'origine répartis régulièrement | instruments vivants |
| `sp` (La Comète) | Doublure tirée de la caisse elle-même (`sp_doublure`) : faces de la tôle et des noirs, décalées de 14 mm, retournées, puis allégées ; aucun jour au bord des vitres | ciel, montants et tours de vitre sans les redessiner |
| `sp` | Peau interrogée par rayons (`SpPeau`) : chaque paroi de la coque s'arrête sous la tôle sans cote relevée à la main | véhicule déjà modelé auquel on ajoute une coque |
| `sp` | Parois à deux faces écartées de 0,6 mm (`sp_envers`) au lieu de `deux` : deux faces confondues trompent le banc d'étanchéité | coque contrôlée par `etancheite_web.js` |
| `sp` | Moteur central : `mur` à 0 dans la baie, derrière la cloison des sièges | moteur central ou arrière |
| `d1` | Garniture de porte rattachée par contact : patte et liens cachés (`d1_patte`, `d1_lien`) dont les sommets ne touchent que la porte. À contrôler ouvrant par ouvrant, à gauche et à droite : la grille du jeu n'est pas symétrique | porte arrachée, garniture restée en l'air |
| `x4` (Land Croiseur 67) | Envers des encadrements de vitre (`x4_joints`) : leurs facettes tournées vers le dehors, retournées et rentrées de 1,5 mm, ferment la fente entre garniture et verre. Jamais au même plan : le banc et le jeu perdraient la face d'origine | rayons « dedans vide » d'`etancheite_web.js` au coin d'une vitre |
| `x4` | Portes et battants coupés à la ceinture (`x4_sous`) ; doublures des battants qui les suivent ; support de roue de secours aux sommets serrés contre le battant, pour que la roue parte avec lui | break à battants arrière (`pan`, genre `leaf`) |
| `sd` (Paquebot) | Groupe `trunkin` (tapis, bras de charnière) pour tout coffre découpé par `lid` : sans lui, le jeu enfonce la tôle du couvercle dans le coffre au lieu de la percer. Contour `lid` arrêté avant les feux, sinon ils partent avec le couvercle | coffre découpé sur ses joints |
| `sd` | Baguette sous la vitre tenue par la porte (« trim.bande ») et envers rangé dans `porte`, qui la déborde de 4 à 7 mm vers l'extérieur de chaque morceau (`sd_coque`). Sans débord, les rayons passent au ras du verre ; un envers exactement confondu avec la baguette trompe le banc et fait pire | porte découpée sous une baguette fixe |
| `sd` | Fond des passages de roue écarté de l'amortisseur commun (`sd_caches`), puis flancs de banquette resserrés d'autant : aucun banc ne voit le ressort traverser la paroi, seule l'image le montre | passages de roue serrés |
| `rm` (Balèze) | Garnitures de quatre portes : `tient` avec `None` (recherche de contact), et un ruban de points soudé au dos de chaque panneau, à 13 mm sous la tôle. Le genre `door` partage aussi les garnitures entre les portes d'un côté depuis 593f7a42 : le préférer sur un nouveau véhicule. Avec `None` et sans ruban, elles restent sur la caisse quand la porte part. Compter les triangles par porte dans `supR` (web) et `_sup_cache` (Godot) | quatre portes et plus |
| `rm` | Bande entre une vitre et sa garniture, des deux côtés, sur le contour même de la vitre (`rm_embrasure`) | jour autour d'un pare-brise, d'une lunette ou d'une glace de porte |
| `rm` | Radiateur, buse et ventilateur dans l'objet `coque` : ils s'écrasent avec la face avant, hors du bloc rigide | moteur modelé proche de la calandre |
| `rm` | Facettes couvertes par les pièces voisines du même ensemble retirées (`rm_enfouies`). Trianguler avant l'essai, et juger une facette sur ses coins et ses bords, pas sur son seul centre ; sinon des faces visibles partent. Comparer ensuite l'extérieur à `main` par rayons, matière et profondeur : la silhouette seule ne montre rien | budget de triangles plein |
| `rm` | Clé `molette` de `FICHES` : commande de boîte ronde au lieu d'un levier | vue cockpit d'une boîte à molette |
| `cp` (Le Galet) | Dos des entourages noirs de vitre (`cp_envers`) : la bande peinte dans la caisse n'a qu'une face, vue de dedans c'était un jour ; mêmes facettes 3 mm derrière, plus la tranche au bord du verre | vitres entourées d'une bande noire de la caisse |
| `cp` | Ressorts de suspension du jeu enfermés : parois creusées autour d'eux dans le compartiment moteur et le coffre. Aucun banc ne les voit, il faut comparer leur place (`cornGeo` dans `docs/index.html`) à la coque | coque dont les parois de roue sont à moins de 0,69 m de l'axe |
| `cp` | Planche creusée derrière les aérateurs et les cadrans (`cp_perce`). Un fond posé derrière une façade pleine ne se voit pas : lancer un rayon depuis l'œil du pilote vers chaque instrument | planche faite d'un volume plein |
| `cp` | Rayons verticaux, capot ôté, sur les joues : aucune pièce noire de la caisse (logement de phare) ne doit être au-dessus de la doublure | phares dont le logement rentre sous le capot |
| `u3` (Le Combi) | Fourgon à moteur arrière : coque à trois niveaux de plancher, trappe et puits du moteur, portes et coulissante doublées (`u3_coque`, `u3_ouvrants`, `u3_pan`) | fourgon, porte coulissante, moteur sous un plancher de charge |
| `u3` | Doublure des flancs et du toit entre les nervures, à 55 mm de la peau (toit : 60), semelles des nervures à 45, points tous les 10 à 15 cm : sans elle, l'intérieur de la tôle est noir en jeu ; à 26 mm, la tôle froissée la traversait deux fois plus au choc latéral dans Godot. Mailler sous 10 cm n'y change rien | caisse tôlée vue de dedans |
| `u3` | Contour d'ouvrant rentré de 4 mm (`u3_retrait`) : la découpe passe au bord intérieur du ruban noir du joint, qui reste entier sur la caisse. Au milieu du ruban, un triangle sur deux partait avec la porte et le joint se voyait en pointillé | joint dessiné par un ruban |
| `u3` | Bord de l'ouverture d'une vitre d'ouvrant en matière `paint` : noir (`btrim`), le jeu ne le découpe pas et il reste en l'air, hayon parti | vitre dans un hayon ou une porte à contour tracé |
| `u3` | Clé `aomax={(objet, matière): plafond}` : ombre calculée plafonnée sur les tôles de structure ; sinon les montants sont noirs en vue cockpit | habitacle à tôle apparente |
| `u1` (Le Facteur) | Auvent mené jusqu'à 12 mm sous le bord arrière du capot (`u1_coque`, `U1_CAPAR`) : capot ôté, on voyait la planche d'en haut par la bande entre le capot et le tablier | capot au bord arrière creux, cabine avancée |
| `u1` | Planche tenue à 3 cm devant le tablier et tablier à mailles de 7 cm : au choc, la tôle pliée à grosses facettes laissait passer la planche | tablier proche de la planche |
| `u1` | Caissons de coin autour du retour d'arche du bouclier arrière, plancher mené jusqu'au coin | bouclier qui remonte dans le passage de roue |
| `u1` | Coque mince courbe remise à l'endroit par son volume signé (`u1_endroit`) : après `loft_rings`, le recalcul des normales la retourne parfois | casquette, visière |
| `u1` | Long joint plat sur une façade galbée coupé en tronçons : d'un seul tenant, sa corde rejoint la surface et les deux faces se confondent | joint de boîte à gants, baguette sur planche |
| `u1` | Pied de rétroviseur posé 2 mm hors de la tôle (`u1_pose`) : confondu avec elle, il se voyait de l'habitacle (banc en xHigh seulement) | pied à bout plat |
| `u1` | Joint de vitre, anneaux et cache triangulaire de porte dans le groupe `porte`, et bord de la découpe de vitre en tôle (matière peinte) : porte arrachée, rien ne reste en l'air (`lat` n'emporte que la tôle) | portes découpées par `lat` |
| `u1` | Coupelle et bossage de tôle sur les combinés arrière : le ressort dessiné par `car_damage`/`cornGeo` monte 3 cm au-dessus de la voûte et déborde de la paroi. La mesure de voûte (`archTop`, `_arch_top`) compte depuis les tôles fixes peintes, à son seul point de mesure : contrôler le ressort roue partie | chargement ou coffre ouvert au-dessus des roues |
| `u1` | Devant le dos peint du pourtour de pare-brise : ciel en haut, garnitures de montants, copie noire de la tôle au pied, rangée dans le statique (le jeu masque au poste les petits statiques de la coque) ; insonorisant sous la planche | vue cockpit |
| `u1` | Joint de porte reculé sur le montant là où son contour tombe sur le pare-brise (`u1_jamb`, clé `ym`) : sinon il barre la vitre et épaissit le montant au poste | pare-brise enveloppant |
| `u1` | Contour du capot mené jusque devant la face : une coupe tangente à la tôle laisse une lèvre déchiquetée capot arraché | face avant plongeante |
| `u1` | Ouvrant tracé (`pan`) : le jeu n'y découpe que la tôle peinte ; une face noire de la carrosserie dans son contour (tôle sous un habillage) se range dans l'objet de l'ouvrant, sinon elle reste en travers de l'ouverture | bas de porte ou de vantail habillé |
| `u1` | Copie noire contre la tôle, vue du poste : décalée le long de la tôle et jamais vers le haut, sinon elle affleure dehors en dents de scie. Contrôle : rayons venus du dehors, la copie n'est jamais la première face | liseré de peinture au pied du pare-brise |
| `u1` | Branches basses du volant à 40° sous l'horizontale : à 24°, les doigts les traversaient volant braqué (`mains_web.js`, braquage ±0,5) | volant à trois branches modelé |
| `u2` (Le Bricoleur) | Coins de l'auvent : bouts de la planche à 4 cm au moins du tablier, et tablier prolongé jusqu'à la tôle entre le feuillard d'auvent et le montant. Sinon le choc recule la tôle, découvre le coin et on voit dans la cabine, aile arrachée | planche large sous un auvent haut |
| `u2` | Jour qui n'apparaît qu'après un choc : le maillage neuf ne le montre pas. Dans une copie hors dépôt de `etancheite_web.js`, noter pour chaque rayon fautif la suite des triangles traversés sur la voiture pliée | étanchéité qui n'échoue que dans les états à choc |
| `u2` | `engar` sur un moteur avant modelé : fumée, feu et suie partent du bloc, pas du point par défaut (`L/2-.85`, au centre) | bloc décalé ou éloigné de ce point |
| `u2` | Une coque qui remplace les puits de roue communs : silhouette avant/après sur trois plans et distance aux anciennes surfaces, en chiffres. Les anciens puits dépassaient sous le bas de caisse, les nouveaux murs ne doivent pas le faire | véhicule sans coque à fermer |
| `u2` | Joue du cadre de porte : elle s'arrête derrière les garnitures de montant (ici 4 cm sous la tôle) et finit par le joint noir. Plus profonde, elle barre le montant d'une fente sombre en vue cockpit | cadre de porte modelé avec `tient` et `hab` |
| `u2` | Deux battants : les contours `pan` se rejoignent sur l'axe (`y = 0`). Arrêtés chacun à 2 mm de l'axe, ils laissent un fil de tôle en travers de l'ouverture quand les deux sont partis | véhicule à portes arrière battantes |
| `u2` | La vue cockpit masque la doublure fixe : ciel et montants avant repris dans un objet du poste (`dash`) sous `'CK_OUT' in globals()`, décalés de 3 mm vers l'habitacle, sans triangle de plus dans le véhicule (comme `pk`). Sinon le montant montre la doublure commune, à facettes | vue cockpit |
| `u2` | La paroi noire de la découpe commune (`yar`) est dessinée des deux côtés : la joue de la voûte se place en deçà de son départ, côté soute, et la voûte à 4 cm au moins du contour. L'amortisseur commun monte 3 cm au-dessus du premier dessous de tôle et la traverse sinon | soute ou benne au-dessus des passages |
| `u2` | Vitre d'un battant : le bord rentré de l'ouverture, en matière quelconque, devient `btrim` et reste en l'air battant parti (`cutPan` ne coupe que la peinture). Matière du bord nommée `<matière>.<clé de tient>` (`u2noir.vantail`) : il part avec le battant | battants ou hayon vitrés à contour `pan` |
| `u2` | Barreau de moins de 3 cm (grille de cloison) : `car_lod.gd` réunit les sommets par cases de 3 et 7 cm et l'efface de loin en Godot Low (36 → 0 triangles). Code commun, à corriger à part | grilles, arceaux, tringles |
| `bs` (Bahut) | Clé `rug={matière: rugosité}` de `FICHES` : rugosité imposée au cockpit, le reste du modèle ne change pas | cadrans noirs qui blanchissent sous le soleil |
| `bs` | Sans pièce `hood`, le jeu n'affiche jamais l'objet `moteur` : moteur modelé en géométrie fixe (`cellule`), vu par la calandre percée et le dessous ouvert | véhicule sans capot ouvrant |
| `bs` | Base de `levier` placée un peu sous le pied de la tige : le bout incliné d'une tige qui descend sous la base reste dans les pièces fixes et seul le pommeau bouge | levier incliné |
| `cy` (Panthère) | Vitrage latéral posé sur un bandeau noir plein : bandeau percé 8 mm en retrait des glaces et doublé côté habitacle (`cy_ceinture`) ; sans cela on ne voit pas l'habitacle de dehors. Découpé en morceaux par porte, à 6 cm de la vitre au plus, pour partir avec elle ; leur doublure porte `entier` (sinon retirée comme face cachée) et avance de 12 mm sous les verres | pavillon à bandeau noir continu |
| `cy` | Dessous d'un becquet tenu 3 mm au-dessus de la tôle : plus bas, il ressort dans l'habitacle ou le coffre (`etancheite_web.js` ne le voit pas, un rayon tiré de l'intérieur oui) | becquet de toit ou de coffre |
| `cy` | Sélecteur court de boîte automatique : clé `levier` sans `auto`, tige fine et pommeau qui basculent ; fixe et large, la main le traverse (`mains_web.js`, « habitacle » au passage) | sélecteur électronique |
| `cy` | Clé `decoller` (`cy_decoller`) : surfaces confondues écartées sur les tableaux exportés, après les modificateurs ; la pièce de fond recule de 0,8 mm, le détail posé sur la tôle avance, la caisse ne bouge pas | garnitures à fleur les unes des autres |

Pilote et groupe `int` restent sous la tôle écrasée sur tous les véhicules, `mur` étant mesuré sur le paquet par `veh_mur.py` ; les sièges passés en pièces fixes n'ont cette retenue qu'avec la clé `cell`. Détail et contrôle : [Dégâts](../../../guides/agents/degats.md), « Cellule fermée ».

| `mx` (Renaud Touille) | Peau maillée à part (`ml_shell`) sortie entièrement à l'envers : `mx_endroit` retourne chaque morceau dont la face regarde dans sa peau | bouclier ou capot rapporté ; à vérifier par rayons de face, aucun autre banc ne le voit |
| `mx` | Camion à cabine avancée avec `hab` : la jante est celle du kit, pas la jante de camion (`mains.gd`, `mains_web.js`) | volant de camion modelé |
| `mx` | Sans capot, l'objet `moteur` reste sans `tab` (il serait masqué) et `engar` donne le bloc rigide | moteur sous cabine |
| `mx` | `mx_tour_de_porte` : avec des portières `lat`, le jeu ne découpe que la peinture ; les faces noires du tour de vitre (`btrim`) restaient en l'air porte arrachée. Matière « nom.portg » : elles partent avec la porte | tout véhicule à `lat` dont la tôle porte des faces non peintes dans le contour de porte |
| `mx` | Combiné : un fond incliné ou une casquette basse cache les cadrans sans qu'aucun banc ne le voie ; contrôler par un rayon de l'œil vers le haut de chaque cadran | toute vue cockpit modelée |
| `ra` (Marmotte) | Une nappe vue des deux côtés : deux nappes écartées de 2,5 mm avec deux points « vers » placés de part et d'autre de son plan. Deux points du même côté donnent deux faces tournées pareil : vérifier les normales sur le paquet | nappe mince vue de l'habitacle et du compartiment (pied de montant, bac d'auvent) |
| `ra` | Cache noir au dos du pied de rétroviseur, tourné vers l'habitacle : le pied rentre dans la caisse et se voyait de dos | jour au banc `part:mirL` / `part:mirR`, capot ou ailes retirés |
| `ra` | `rh_caches` (`hidfix`) : petites pièces cachées retirées, sommets soudés puis décimation du moteur et de l'intérieur, après l'occlusion (la décimation seule ne fait rien sur des arêtes dédoublées) | moteur ou habitacle au-dessus du budget |
| `ra` | Joints noirs de vitre en faces de caisse (`btrim`) sous une porte découpée par `lat` : les passer à la porte (matière `nom.vitav` / `.vitar`), avec leur face intérieure, et la garniture 5 mm sur le verre | vitre emportée dont le joint reste en l'air (`vitres_portes`), puis jour sous la garniture (`etancheite`) |
| `mu` / `my` | Vitres sans cadre découpées par `lat` : le joint haut entre portes passe au-delà du bord de la vitre avant ; le joint noir de ceinture et le cache du montant milieu de la caisse passent aux portes en `dashm.porte` (leur groupe existant, sans objet de plus), avec une face intérieure 1 mm derrière dont le bord déborde de 2 mm (`ts_joints`), la bordure basse en objet `porte` | porte arrachée : barre à la ceinture et vitre restée en place (aucun banc ne le voit, capture portes arrachées) |
| `ra` | Radiateur, façade, boîtiers et conduit d'air en objets `coque` (matières ramenées par `fusmat`), pas dans `moteur` : ils se plient avec la tôle et la boîte rigide reste celle du groupe motopropulseur | `enfoncement_web` : « tôle sur le bloc » alors que le moteur est à sa place |
| `ra` | Levier de vitesses : tout le pommeau tient dans le gabarit de `habitacle_ck.py` (3,3 cm de rayon à sa hauteur), sinon un morceau reste fixe | `mains_web` : contact `habitacle` au passage de vitesse |
| `ra` | Caisson caché entre la peau et la garniture de porte : il part avec sa porte par la clé `vitav` / `vitar` (renommé après l'allégement), car au seul contact celui de la porte arrière restait sur place | pièce noire debout dans l'embrasure après la porte arrachée (aucun banc ne le voit) |
| `ra` | Passe des joints de vitre : prendre tout le cache noir du montant milieu, au-delà des 7,5 cm autour des vitres | éclats noirs en dents de scie sur le montant milieu, portes arrachées (aucun banc ne le voit) |
| `ra` | Hayon découpé par `gate` : la découpe ne prend que la tôle peinte et le verre ; le pourtour noir de la lunette (`btrim`) passe au hayon par la clé `volet` (matière `nom.volet`) ; une pièce vue de dos de l'habitacle (becquet) reste sur la caisse ou reçoit une face intérieure | cadre de lunette en l'air après le hayon arraché (aucun banc ne le voit) |
| `ra` | Découpe de porte : son haut passe derrière le montant de pare-brise peint ; la part de doublure qui dépasse derrière la découpe part avec la porte (objet `vitav`) | montant arraché avec la porte, filet noir en l'air dans la baie (aucun banc ne le voit) |
| `ra` | Joints d'ouvrants : les rubans du contour d'une porte portent le nom de sa clé (`vitav`, `vitar`) | joints restés en l'air dans l'ouverture |
| `ra` | Feu à cheval sur le joint du hayon : le couper ; la pièce lumineuse intérieure reste un feu (le contact la rattache au hayon), son boîtier passe en objet `volet` ; rester à 55 objets par `fusmat` | moitiés de feux suspendues devant le coffre ouvert |
| `ra` | Cadrans posés par un repère dont la hauteur va vers le conducteur (comme `D` de `g1`), devant tout bandeau de la planche ; le vérifier sur la vue cockpit | combiné invisible : derrière le bandeau et tourné vers l'avant |
| `ra` | Assise avant calée sous les cuisses du pilote commun, porte ouverte, comparée à `g1` | cuisses au travers de l'assise |
| `mu`, `my` (Murmure, Sillage) | Électrique : groupe avant dans `moteur`, groupes arrière dans `trunkin`, batterie plate dans la coque, coffre avant ; plancher sans tunnel (`ts_coque`, `ts_moteur`, `ts_arriere`) | véhicule électrique |
| `mu`, `my` | Voûte de roue qui passe derrière le tablier : seconde voûte côté habitacle, et tablier, marche de seuil et pied de montant rognés devant le pneu (`ts_coque`, `kx`, `lim`) | WHEELCLASH, jour derrière le tablier |
| `mu`, `my` | Montants, cadre de coffre : peinture jusqu'à la ceinture de caisse, garniture au-dessus. Peinte plus haut, la tôle barre les vitres latérales au poste (`cockpit_fit.gd`) | coque qui montre des faces peintes |
| `mu` | Volant en manche : barre basse à la hauteur d'une jante, branches à 45 mm sous l'axe ; plus haut, poignets et pouces les traversent volant braqué (`mains_web.js`) | yoke |
| `mu` | Rétroviseur intérieur sous la ligne du pavillon (rayon vers le haut depuis chaque sommet de l'habitacle) : aucun banc ne le voit traverser le pare-brise | habitacle redessiné |
| `mu`, `my` | `crush_box.gd` : un moteur modelé qui laisse le nez se tasser davantage change le point de contact ; rejouer avec d'autres départs avant de conclure | bloc moteur ajouté |
| `mu`, `my` | `mains_web.js` accepte un combiné sans aiguilles (zone des chiffres) | instruments tout numériques |
| `mu`, `my` | Vue cockpit : regarder la hauteur de la fente de pare-brise sur l'image, aucun banc ne la mesure. L'œil se déduit du volant modelé ; trop près de la traverse haute, descendre volant, siège et console du modèle (et `volant` de la fiche `habitacle_ck.py`), pas l'œil seul (les bras ne suivent pas) | pare-brise réduit à une fente |
| `mu`, `my` | Pilote vu par une porte arrachée : le jeu pose le pilote commun d'après le casque et les pieds du modèle (ses jambes à lui sont ignorées) ; garder le dessus de l'assise 70 cm ou plus sous le centre du casque, sinon les cuisses s'y enfoncent plus que sur `g1` | cuisses qui ressortent sous le siège |
| `mu`, `my` | Pied de montant avant : face tournée vers l'avant à 3 mm de la peau (8 mm laissaient passer des rayons après un choc en coin), revers de la facette d'auvent et paroi au-dessus du tablier : aile et capot arrachés, on les voit de dos ; chant avant des portes avant fermé, la garniture se voyait sinon par son dos (`ts_coque`, `ts_portes`) | face à une seule face au pied du montant |
| `mu`, `my` | Carrosserie fermée : lancer des rayons du dehors, version de départ contre neuve, **toutes pièces comprises** (comparer les seuls groupes déjà présents ne voit pas la coque ni les doublures ajoutées) et regarder la fiche du menu. Cloisons et voûtes de roue finies 12 mm derrière les bords de l'ouverture, montants ramenés hors de l'ouverture et coupés pile à la ceinture, sommets ramenés sous la peau (`ts_rentrer`, dans `hidfix` et `fichefix`) | coque qui dépasse dans un passage de roue, devant une vitre ou au-dessus du toit |
| `gt` (Dragon) | La boîte rigide du moteur va du 6e au 94e centile d'aire : un grand dessus plat ajouté la remonte et la tôle la touche ; rejouer `enfoncement.tscn` | cache ou plénum rapporté |
| `gt` | Platines sous la peau dans `spoiler` : sans elles la règle d'accroche laisse l'aileron en l'air, coffre parti | aileron sur une malle découpée |
| `gt` | Clé `FLUSH` dans les deux jeux : sans elle la tôle découpée est posée 12 mm au-dessus de la caisse et recouvre les détails peu saillants | poignée affleurante sur un ouvrant |
| `gt` | Le pommeau doit tenir dans le cône que la vue cockpit déplace (36 mm de rayon au centre, 29 mm au-delà), sinon la main touche ses sommets restés fixes (`mains_web.js`) | pommeau épais |
| `gt` | Clé `fichefix` (`fiches.py`) : retouche appliquée aux fiches du menu, là où `hidfix` n'agit qu'à l'export ; y brancher l'étape qui rentre les pièces intérieures sous la tôle | habitacle ou coque à rentrer sous la peau |
| `rr` (Duchesse) | `rr_sous_tole` : après la pose de la coque, du moteur et de l'intérieur, tout sommet qui a la tôle entre l'axe de la caisse et lui revient 6 mm dessous (bas de caisse : tir de côté) | pièces posées sur un profil calculé, qui ressortent au pied des montants, au becquet ou sous les optiques |
| `rr` | Aucun banc ne voit une pièce interne qui dépasse : comparer, rayon par rayon et de tout autour, la première face vue avant et après sur les `.glb`, et regarder les fiches du menu | toute coque ou tout intérieur ajouté |
| `rr` | `rr_fendre` : laque d'un seul tenant coupée au joint du hayon, et tôle noire cachée dessous repeinte (le jeu ne découpe que la peinture) | bandeau laqué qui reste en travers du coffre, hayon parti |
| `u4` (Le Chantier) | Clé `cone` de `habitacle_ck.py` : rayons du cône qui prend le levier de boîte. Avec (.072, .036), un pommeau gros ou un levier couché reste en partie dans les pièces fixes, et la main le « traverse » au banc | levier au tableau, gros pommeau |
| `u4` | Branches du volant ramenées dans le plan de la jante à leur bout, assise conducteur basse, façade centrale en retrait du pommeau : `mains_web.js` compte chaque arête de gant ou de manche qui les traverse | volant à larges branches, levier proche de la planche |
| `u4` | `rv_elague` avec `yeux`, `dis`, `clairs` et `hors` : mêmes faces jamais vues retirées, points de vue, seuils de fusion et vitres propres au véhicule | budget Standard plein |
| `u4` | Cloisons d'about de la coque en retrait de 13 cm de la peau arrière : contrôler du dehors le premier impact du paquet avant et après (moins de 0,05 % de rayons changés) | coque près d'un bord de pavillon arrondi |
| `u4` | `aomax` sur la tôle peinte d'une grande soute : sans plafond, l'occlusion par sommet dessine des bandes en diagonale sur les longues facettes | chargement, benne ou coffre à grands aplats |
| `u4` | Bouts de durites et de câbles : contrôler par `find_nearest` que chaque extrémité touche une autre pièce (six étaient dans le vide) | tout moteur modelé |
| `u4` | Joues de tablier arrêtées sous le dessus de planche : plus hautes, elles dépassent en vue cockpit, et aucun banc ne le voit | toute coque avec vue cockpit |
| `a6` (La Fulgurante) | `curseur=(demi-largeur, longueur)` (mètres de Blender) dans la fiche `habitacle_ck.py` : repère de taille fixe au bout du rayon, au lieu d'un repère proportionnel à l'aiguille | compte-tours numérique en arc (`CK_AIG['rpm']`, grand rayon) |
| `a6` | Dans le script du modèle, `'CK_OUT' in globals()` vaut seulement pour la construction de la vue cockpit : branches latérales du volant amincies à la jante pour que les doigts du jeu passent derrière (`a6c_volant`) | `mains_web.js` signale « branche » sur un volant à branches larges |
| `a6` (La Fulgurante) | Noir bas en matière de la tôle (bicolore) découpé sur les joints de porte et d'aile et décollé de 1,5 à 3 mm vers le dehors (le jeu soude au mm), avec deux rangées de sommets juste sous la peinture de porte : sans elles la tranche arrière reste à la caisse (`a6_teintes`). Seuls les triangles entièrement sur le flanc sont découpés (sinon dents de peigne sur l'aile arrachée), et une peau de peinture double le noir des portes, 4 mm en retrait (sinon la porte arrachée ouvre un trou en Low). Se vérifie porte puis aile arrachées, en Low comme en xHigh | caisse à bas noir ou bicolore |
| `a6` (tous) | Cadre de vitre d'une porte `lat` en matière de caisse : le jeu l'emporte avec la porte s'il est d'un seul tenant par porte et tient dans le plan de la vitre (`supFrame`, `_sup_frame`). Le garder séparé d'une vitre à l'autre | cadre resté dans l'ouverture, porte arrachée |
| `p9` (Échappée belle) | Joint noir d'un seul tenant entre la vitre de porte et la custode : il reste en l'air porte arrachée (`vitres_portes.js`). Un filet de tôle de 3 mm sous le joint (zone de `hullfix_p9`) le coupe en deux, sans rien changer à l'aspect | montant milieu noyé sous un joint commun |
| `p9` | Paroi intérieure du passage de roue arrière bossée autour du ressort que le jeu pose (`cornGeo`, `car_corners.gd` : axe à `ww × 0,4 + 0,10` du centre de roue, rayon 0,075, décalé de 0,10 le long de la voiture, unités de jeu) : sinon il sort dans le coffre, et aucun banc ne le voit (`P9_RES`) | coffre ou banquette entre les roues |
| `p9` | Vue cockpit : la feuillure peinte des ouvrants, vue de dos, perçait la garniture de montant de quelques millimètres et y dessinait une fente sombre. Compter, depuis l'œil et huit places autour, les rayons qui rencontrent la tôle avant la garniture (1 592 sur 92 565 avant, 20 après) ; les éventails de raccord suivent le bout bombé des rubans, pas sa corde | toute vue cockpit propre |
| `p9` | Becquet qui descend sous le haut de la lunette : le bord de la doublure de hayon passe dessous, sinon un jour reste entre ciel, hayon et vitre | hayon à becquet ou visière |

### Contrôles nouveaux

- `tools/regression/etancheite_web.js` : jours d'une coque modelée, treize états. Trois tirages au moins (`graine=`), les plis changent avec le hasard : sur `g1`, le premier passait et le deuxième montrait le moteur à travers le tablier.
- `tools/regression/enfoncement_web.js` et `enfoncement.tscn` : profondeur des chocs, bloc moteur ni écrasé ni traversé, mêmes valeurs dans les deux jeux.
- `pilote_web.js` et `pilote.gd` acceptent un pilote plié avec son habitacle (`mur`).
- **Faces à l'envers et surfaces confondues**, par mesure sur le paquet : rayons venus de tout autour et de l'œil du pilote (la première face touchée ne doit pas être vue de dos, peinture exceptée), et couples de triangles de matières différentes à moins de 0,4 mm l'un de l'autre. Sur `mx`, le premier a trouvé un bouclier invisible.
- Jour isolé au banc (un ou deux rayons, lieux dispersés) : c'est une fente d'un bord à l'autre, pas du bruit. Sur `u5`, elles venaient toutes d'un tour de vitre plus court que la baie ou d'une jupe trop courte. Les rayons au hasard disent qu'il y a un trou, pas où : dessiner l'export brut depuis les yeux du pilote, faces simples, fond uni, et compter les pixels de fond par point de sortie ; puis l'inverse, de dehors, en comptant les pixels d'habitacle.
- `ZEBRA=1 ONLY=body` à passer dans les **deux** qualités : chaque simplification a ses propres défauts.
- `DBGPY=<script>` : inspection de la scène construite, pour mesurer un jeu, un perçage ou le sens d'une face sans exporter.
- **Silhouette après ajout de pièces cachées** : projeter tous les triangles des `.glb` avant et après sur trois plans. Sur `hc`, le fond du coffre dépassait de 2 cm sous la caisse, sans qu'aucun contrôle d'étanchéité ne le signale.
- **Rien de neuf devant la peinture** : la silhouette ne suffit pas. Rendre les `.glb` avant et après en profondeur, tout autour, et compter les pixels où une pièce ajoutée passe devant l'ancienne tôle. Sur `hc`, une doublure réduite ressortait dans la gorge du hayon.
- **Rien d'ancien disparu** : même comparaison depuis le poste de conduite et par les ouvrants partis.
- **Traits fins sur la tôle en rendu logiciel** : une tôle perpendiculaire au flanc, vue exactement par la tranche, traverse la peinture sur un pixel avec l'anticrénelage de SwiftShader. Refaire la capture avec `antialias:false` ; si le trait disparaît, ce n'est pas le modèle.
- `HUIT=<id>` de `tools/regression/realisme_web.js` : huit fois le même véhicule dans le champ, coût d'un modèle au pire cas. Se lit à la moyenne.
- **Code commun modifié** (`export`, `ht_body`, `ev_zones`…) : exporter d'autres véhicules avec le script de `main` puis avec celui de la branche, et comparer les triangles et l'occlusion. Aucun écart admis sans la nouvelle clé. Sur `g1`, une garde trop large empêchait `mx` de s'exporter, sans aucun signe dans le jeu.

Venues de l'Effe-560 (`tw`), camion à capot et cabine courte :

- **`mur` sur la seule cabine** : l'arrière d'une dépanneuse n'est pas un volume habitable. `tw_mur` ne garde que la peau de la cabine, prend dans chaque case la hauteur et la demi-largeur les plus faibles, et décale l'origine pour que le dos tombe entre deux cases. Sinon le banc sème des départs entre la lunette et la cloison.
- **Verre un peu plus grand que son ouverture** : 4 mm sous la tôle, 10 mm à la lunette. Le filet de jour entre verre et tôle disparaît, le dessin extérieur ne bouge pas.
- **Cadre de porte à plat sous le pavillon** (`tw_anneau`) : enfoncé suivant la normale, il descendait de 5 cm devant le haut de la vitre latérale. `cockpit_fit.gd -- <id>` le voit (« vitres latérales fermées par la tôle », 3 % au plus). Le retour vers l'ouverture se limite à 12 mm.
- **Auvent et cadre, aux bouts** : ne jamais passer en avant du montant de pare-brise. Comparer les quatre vues avant et après, objet par objet (« gagné », « perdu »), en plus de l'IoU.
- **Organes sur les joues de passage de roue** : dans un camion, filtre à air, vases, batterie de freins sont loin du bloc. Leur donner des pieds jusqu'à la joue, sinon ils flottent capot ouvert (`pieds`, dans `tw_moteur`).
- **Planche contre tablier** : lancer des rayons depuis le compartiment, capot ôté, sur toute la hauteur du tablier. La planche de `tw` le traversait et aucun banc ne le voyait : elle ferme aussi bien le jour que la tôle.
- **Facettes enfouies** (`tw_enfouies`) : n'enlever une facette que si ses coins et le milieu de ses bords sont couverts comme son centre. Avec le centre seul, un cerclage posé sur un panneau garde des dents.
- **Garniture vue de dos** : porte arrachée, on voit l'envers de la garniture de montant. Sans seconde face, elle disparaît et la poignée flotte.
- **Plaques en série** (faisceau de radiateur) : au moins 25 mm devant le fond, sinon le choc les fait passer au travers.

Venues de l'Éclaireur (`tg`), SUV à sept places :

- **Pieds de rétroviseur dans l'habitacle** (`tgi_caches`) : ils entraient de 4 à 10 cm (0,47 ‰ au banc). Pousser les sommets vers la peau ne suffit pas dans les baies de vitre : couper le pied au plan de la porte (`bisect_plane`).
- **Habillage sous la tôle finie** (`tgi_caches`) : sièges, planche, garnitures et doublure du hayon qui passent devant la carrosserie sont rentrés par BVH, au minimum du voisinage.
- **Lampes réunies par bloc** (`tgi_feux`) : un objet par groupe de lampes ; deux objets gagnés quand le moteur et la coque font dépasser 55.
- **Commodo derrière la jante** : à 82 mm sous le moyeu, sinon le gant le traverse roues droites (`mains_web.js`, contact « levier »).
- **Après `habitacle_ck.py`, réimporter** (`godot --headless --import`) : sinon `mains.gd` mesure l'ancien `hab_<id>.glb` et signale un écart avec le web.
- **Face intérieure des joints** (`tgi_envers`) : copie retournée 2 mm derrière, débordant de 5 mm, pour qu'un regard en biais ne passe pas entre les deux. Débord gardé seulement là où une face le recouvre (`couvert`), sinon la silhouette grossit.
- **Dos de la garniture noire en Godot** (`tgi_envers_vus`) : Godot ne dessine de dos que la peinture et les vitres ; des rayons tirés des places désignent les faces à doubler. Écarter de l'arbre le sol et `body_ref`, non exportés, qui masquent ces faces.
- **Puits du combiné** (`tgi_planche`) : planche et bandeau reculés derrière la dalle côté conducteur, sinon ils cachent les instruments en vue cockpit.
- **Coût d'une coque en Standard** : `tient` et `intv` font passer peinture et garniture noire en double face (`docs/index.html`, code commun) ; à mesurer avant et après, machine au repos.

Venues de La Tornade (`ec`), caisse existante fermée sans la redessiner :

- **Pied d'aileron ou de rétroviseur noyé dans la tôle** (`eci_rogne`) : coupe exacte sur la surface de la peau décalée de 3,5 mm. La partie visible garde ses sommets, et plus rien n'entre dans l'habitacle.
- **Motif de tissu en relief** (`eci_motif`) : points du motif projetés par rayon sur les coussins ; il suit la mousse sans texture ni matière de plus par siège.
- **Faces enfouies** (`eci_alleger`) : 48 rayons par face, retirée si aucun ne fait 12 cm sans toucher son groupe de pièces. À faire par groupe solidaire, sinon un ouvrant arraché montre un trou.
- **Branches de volant propres à la vue cockpit** (`'CK_OUT' in globals()`) : abaissées de 20° à 9° et pincées près de la jante, là seulement où les gants les toucheraient (`mains_web.js`, contact « branche »).
- **Logement du ressort** (`eci_dessous`) : le ressort-amortisseur commun penche vers l'axe. Quand la joue du passage de roue passe à moins de 7 cm derrière lui, la creuser à cet endroit, devant la tour de la coque, puis fondre les faces coplanaires (`dissolve_limit`).
- **Butée de roue arrière** (`eci_coque`) : garder 10 cm entre le pneu et la contremarche du plancher, et un arrondi plein (superellipse, exposant 2,6) : un choc peut avancer la roue de 5 cm et l'incliner de 20°. Plus près, une roue repoussée par un coin enfoncé se voit de l'habitacle (`etancheite_web.js`, état `epave`, classe « autre »).
- **Cadrans tronqués** (`eci_cadran`, `coupe=(milieu, demi-angle)`) : combiné dont les cadrans se recouvrent ou sont coupés par la casquette.
- **Creux dans une grande tôle plate** : la couper d'abord au bord du creux (`bisect_plane`), puis extruder ; sinon le bord suit la triangulation, en dents de scie.
- **Contrôles sans image** : silhouettes avant et après comparées en projection (IoU), surfaces confondues, garde du moteur sous le capot fermé, faces vues de dos par rayons. Ils évitent des rendus intermédiaires.

Venues de La Frondeuse (`s5`), moteur central sous le hayon :

- **Couvercles du moteur portés par le hayon** (`t2i_volet`) : deux panneaux moquettés au niveau de la plage, qui partent avec le hayon. Feuillure noire sous leurs bords et entre eux (`t2i_coque`) : un jour de 6 mm se voyait de l'habitacle.
- **Rangée de `mur` au-dessus de l'auvent à 0** (`t2i_habitacle`) : au pied du pare-brise, la case garde la hauteur de son point le plus bas, et la demi-largeur est annulée entre 0,80 et 0,90 m. Sinon `etancheite_web.js` prend des points posés au-dessus du capot pour l'habitacle et compte des « dehors vide » (0,11 ‰ sur une voiture neuve sans trou).
- **Doublure de capot sur une tôle bossée** (`t2i_capot`) : chaque point passe sous le point le plus bas de la tôle dans sa maille, pas seulement sous la tôle à sa verticale.
- **Garniture de passage de roue sous le contour du hayon** : matière « trim.coque », pour qu'elle reste à la caisse au lieu de partir avec le hayon.
- **Dessous d'un moteur central** (`t2i_dessous`) : le châssis commun met un carter et un arbre à l'avant. Creux de 3,5 cm dans la tôle plate, pièces logées dedans, `UBOWN` et `OWN_UNDER`.
- **Branches de volant en vue cockpit** : sur un volant de 18 cm de rayon, 3° au-dessus de l'horizontale et 21 mm d'épaisseur au plus près de la jante, sans fourreau au droit des mains (`t2i_volant`).
- **Casque et visière du pilote réservés** : ne rien réunir dans `helmet` par `fusmat` (`('int','plate')`, par exemple). Les deux jeux mesurent la tête sur toute cette matière : avec une plaque de radio dedans, le pilote était assis trop bas et trop en avant, et sa visière restait seule sous le pavillon. Aucun banc ne le voyait : regarder la vue par la porte ouverte.
- **Bague de cadran** (`t2i_cadran`) : `g1_rev` ferme ses deux bouts. Commencer le profil derrière le cadran, sinon le couvercle noir masque graduations et chiffres, et l'allègement des faces enfouies les supprime. Contrôle : compter les triangles des graduations dans le paquet.
- **Pneu de roue de secours** (`t2i_roue`) : même piège que la bague de cadran. Un pneu fait avec `g1_rev` reçoit un couvercle noir qui cache la jante ; le faire en anneau ouvert (`loft_rings` sur un tour complet).
- **Bac à bagages derrière un moteur central** (`t2i_moteur`) : plancher, cloison et joues moquettés dans l'objet `coque`, pour que la boîte de vitesses ne se voie pas de dessus et que le bac reste à la caisse quand le hayon part.
- **Cuvettes de plancher** : sous un creux du dessous, le bassin du pilote descend à 0,164 m et déborde des longerons ; les cuvettes vont du tunnel au bord du creux.

Venues de La Bavaroise (`e3`), coupé à deux portes :

- **Joint de vitre à deux faces** (`e3i_joints`) : une bande continue sous chaque joint, dessinée des deux côtés à 1 mm. Avec une seule face, le joint intérieur disparaît vu du dehors par la vitre d'en face.
- **Pied de rétroviseur coupé au ras de la tôle** : il entrait de 4 cm dans l'habitacle.
- **Bras de train avant** : il perçait le coin du plancher. Remonter la marche du passage de roue et écarter le pied du tunnel.
- **Fond de passage de roue noir** (`e3i_baie`) : une joue de coque peinte donne un passage rouge au lieu de noir, sans qu'aucun banc d'étanchéité ne le voie.
- **Comparaison du dehors, avant et après** : rayons parallèles depuis sept directions sur les deux `.glb`, silhouette, profondeur et matière touchée. Trois secondes, et c'est elle qui a trouvé le passage rouge.
- **Motif de tissu sur un panneau** : 2,5 mm au moins entre le panneau, le tissu et le motif, sinon les surfaces se confondent en xHigh.
- **Fond caché des rebords d'ouvrants** (`e3_fonds`) : réduit à ses points utiles en Standard.
- **Combiné du jeu** (`cornGeo`, `car_corners.gd`) : il monte à 30 à 35 cm au-dessus du moyeu, 9 à 18,5 cm vers l'intérieur et 2 à 12 cm à côté de l'essieu (en arrière devant, en avant derrière), cotes du modèle. Creuser la tour à l'avant et en poser une dans le coffre, sinon le ressort perce la doublure. Il tourne avec la roue braquée : garder 4 cm de plus.
- **Trou de simplification dans la caisse** : la clé `cache` peut ouvrir la tôle loin de la zone cachée (bas de caisse, sous la porte). Après l'export, tirer des rayons horizontaux et plongeants vers le bas de caisse : rien de `coque` ne doit sortir. Reboucher un côté dans `fin`, puis le copier en miroir.
- **Pied de rétroviseur et levier** : `habitacle_ck.py` prend comme levier tout morceau de `dash` au-dessus du soufflet, même au plafond. Ranger le pied de rétroviseur central dans `seat`, sinon il suit le levier.
- **Chiffre « 1 » seul** (`g1_txt`) : lui donner une largeur de 0,24 fois la hauteur, sinon il devient un carré plein.
- **Dos du bouclier** : un bouclier modelé en coque fermée peut traverser le coffre ou la baie. Un coffre ouvert vu du dessus le montre ; aucun banc d'étanchéité ne le voit. L'ôter dans `fin`.
- **Aileron sur une malle détachable** : il ne part avec elle que si 25 % de ses sommets la touchent. Trop d'anneaux sur la lame font passer sous le seuil, et l'aileron flotte (`VIDE` à 1).

## 10. Contrôles

```bash
# export des deux qualités, puis paquets et .glb : guides/agents/vehicules.md
DF_TEX="$PWD/docs/tex" DF_VEXP="$work/std" EXPORT=1 CHECKW=1 XQ=0 python3 tools/blender/blend_cars.py -- <id>
# reflets de la caisse seule
ZEBRA=1 ONLY=body XQ=0 SPP=24 VIEWS=cam1,cam2,cam3 CAM_cam1="4.6,4.2,1.7,.2,.1,.62,50,1500,800" CAM_cam2="-4.6,4.2,1.7,-.2,.1,.62,50,1500,800" CAM_cam3="0,6.5,1.0,0,0,.70,55,1500,700" python3 tools/blender/blend_cars.py -- <id>
# étanchéité, neuf et abîmé (Standard 10 min, xHigh 25 min en rendu logiciel)
node tools/regression/etancheite_web.js ids=<id> q=1 rayons=160000
node tools/regression/etancheite_web.js ids=<id> q=3 rayons=160000        # puis graine=1111 et graine=7777
# profondeur des chocs et bloc moteur, dans les deux jeux (Godot : avec affichage)
node tools/regression/enfoncement_web.js ids=<id> out=<fichier>
godot --path . --rendering-method gl_compatibility res://tools/regression/enfoncement.tscn -- ids=<id> web=<fichier>
# pilote, dans les deux jeux
node tools/regression/pilote_web.js q=1 ids=<id>
godot --headless --path . --script tools/regression/pilote.gd -- q=1 ids=<id>
# habitacle de la vue cockpit (4 min), puis mains, bras et contacts dans les deux jeux
XQ=1 python3 tools/blender/habitacle_ck.py -- <id>
node tools/regression/mains_web.js ids=<id> q=1 json=<fichier>
godot --headless --path . --fixed-fps 60 --script tools/regression/mains.gd -- id=<id> q=1 web=<fichier>
# coût au pire cas, avant (DOCS=<docs de main>) et après, en alternance, machine au repos
HUIT=<id> MOB=1 LARGEUR=960 node tools/regression/realisme_web.js 6 1 <préfixe> g1 24
```

- Faces retournées : tirer 500 000 rayons sur les triangles exportés, de dehors et depuis l'habitacle, puis sans le capot, sans le hayon et par-dessous. La première face touchée ne doit pas être vue de dos. Les 812 arêtes incohérentes de `g1` ne se voyaient ni dans Blender, qui dessine les deux côtés, ni de loin.
- Structure vue de dehors : sur les mêmes triangles, voiture neuve, 500 000 rayons tirés de 0,1 à 2,6 m de haut. Une pièce de coque, de garniture, de doublure ou de moteur ne doit apparaître que par une vitre, la calandre ou une ouïe.
- Vues à regarder dans chaque jeu, en Low, Standard et xHigh : trois-quarts avant et arrière, flanc rasant, phare, angle arrière, roue, vitre de porte, ouïes, capot ouvert et parti, hayon parti, portes parties, habitacle avant et arrière, puis les six chocs. **Au ras du sol** aussi (œil à 15-30 cm) : sous l'avant, sous le pare-chocs arrière, derrière chaque roue, bas de caisse. Quatre défauts de `g1` ne se voyaient que là.
- Le banc d'étanchéité tire ses rayons sur la voiture pliée comme par la carte graphique. Les passages normaux (vitre, ouvrant parti et ce qu'il emporte) sont comptés à part ; un départ que le choc a poussé hors de la caisse est écarté et compté. `detail=1` donne le point d'entrée de chaque jour.
- Comparer toujours les deux jeux : un défaut vu dans un seul vient de son code, pas du modèle.

## 11. Pièges rencontrés sur `g1`

- **Vues du plan contradictoires** (8 à 14 mm entre profil, face et dos) : prendre la moyenne, noter l'écart. Ne pas déformer la caisse pour une seule vue.
- **Double trait** : le plan dessine souvent les deux bords d'une même bande. Suivre un bord, pas le milieu des deux.
- **Caméra de dessus** : `0,0,300` et non `0,-0.05,300`, qui décale l'image de 5 cm.
- **Pièces que le plan ne dessine pas** (antenne, échappement, lèvre) : les exclure de la vue, et donner aussi le chiffre avec toutes les pièces.
- **Mosaïque sous le bouclier en Standard** : c'est la carte d'ombre du jeu (8 cm par point), pas la pièce. Vérifier en coupant les ombres avant de retoucher un maillage.
- **Côté de pli tiré au sort** (Godot, `lo.s` d'un capot ou d'un hayon) : ne pas s'en servir pour savoir à quel côté appartient une pièce.
- **Étoiles sombres** sur une grande surface unie : l'occlusion d'un sommet isolé, étalée sur ses triangles. Clé `aolis`, pas plus de rayons.
- **Phares blancs sur la fiche du menu** : la glace du phare éclaire (`emit`) ; `.22` suffit.
- **Pare-brise en aplat gris sur la fiche du menu, vue de face** : il renvoyait la rampe du plafond du studio. `fiches.py` mesure ce reflet et décale la rampe pour cette seule vue (`reflet_rampe`) ; l'habitacle doit se voir à travers la vitre.
- **Bande adhésive sur une rampe** : posée à plat, elle laisse percer la peinture au bout. Incliner ses sections comme le joint et la rampe (`g1_ruban`, option `bi`), puis mesurer l'écart à la tôle sur toute sa largeur.
- **Retour de pare-chocs** : ses rangs rentrés restent 2,5 mm sous la tôle entre deux sections, pas seulement sur les sections (`g1_choc`).
- **Bas de la paroi d'un passage de roue** : derrière la roue arrière, la tôle remonte. Une paroi à hauteur constante dépasse dessous en pointe noire de 2 cm, vue seulement de derrière et au ras du sol. Elle suit le dessous de la tôle (`g1_coque`).
- **Pièce cachée dans un passage de roue** : bac de batterie, coin de garniture. Le passage monte plus haut et plus loin que l'arc visible : vérifier ses limites avant de placer une pièce de compartiment ou d'habitacle à côté.
- **Ouïes de capot** : la doublure peinte passe derrière leur fond noir, sinon un liseré couleur caisse brille entre les lames (`g1_capot`).
- **Défaut dans une seule qualité** : la garniture des ailes avant ne manquait qu'en Standard. Regarder chaque vue du § 10 dans les deux, jamais une pour l'autre.
- **Budget** : les triangles se prennent d'abord dans les pièces cachées (dessous, embases, serrures), puis dans la caisse tant que le zèbre reste continu, jamais dans les optiques.
- **Bras du train arrière dans le vide**, sous la roue : le jeu l'accroche à la hauteur du plancher, absent quand le passage de roue descend plus bas. Donner son accroche (`ARMP`, `ARM_PIVOT`).
- **Passage de roue verdâtre dans Godot en Compatibilité** : faux reflet du sol, commun à tous les véhicules dans ce rendu. Comparer à un autre véhicule avant de retoucher la matière.
