# 5. Véhicules

Lire obligatoirement pour toute intervention sur la géométrie, les données, les groupes exportés ou les modèles de véhicules. Les références aux sections numérotées pointent vers l'index d'AGENTS.md.

## 5. Véhicules

**Données**
- Cotes réelles (mètres) dans `REAL` de `scripts/data/vehicle_types.gd` et dans `TYPES` de `docs/index.html`.
- **Échelle de jeu : × 1,38.** À l'échelle exacte, les véhicules faisaient voitures télécommandées à côté des tribunes. Le facteur est appliqué au chargement : `VSC` dans `docs/index.html`, `VehicleTypes.SCALE` dans Godot, `SCALE` dans `tools/dfv_to_glb.py` (les .glb sortent déjà agrandis). Garde les données sources à l'échelle réelle ; ne les agrandis jamais à la main. Le rapport de pont suit le même facteur : vitesses et accélérations inchangées.
- **Noms affichés** : table `VNAME` (web) et `NAMES` (Godot), séparées des lignes de `TYPES` / `REAL` pour que la retouche d'un véhicule n'entre jamais en conflit avec les noms.
- Catégories et ordre des cartes : `CATS` (web) et `Shop.CATS` (Godot, seule liste, reprise par le menu), identiques, du plus léger au plus lourd (`mass`) ; la famille physique reste dans `cat`.
- **Couleur d'origine** : clé `col` de `TYPES` (web) et de `REAL` (Godot), même valeur des deux côtés, obligatoire pour chaque véhicule. C'est la teinte de série ou de lancement du modèle réel. Elle est prise par défaut dans les trois modes, proposée en premier au garage, et sert à la fiche du menu. Le choix du joueur est retenu par véhicule et par mode (`base_<id>`). Ne pas prendre une couleur déjà gratuite ou premium : `tools/regression/paint_check.py palette` le contrôle. Une teinte d'origine métallisée, nacrée ou autre porte aussi `colf`, `[finition, second ton]` (rang dans `Shop.FINISHES` / `FIN`, hors Fury), des deux côtés ; sans elle, la peinture est Vernie (exemple : `g1`, rouge métallisé, `colf` `[1, 0]`).
- Cartes et fiche du véhicule : `docs/fiches/<id>.webp` (planche avant, arrière, coque grise, peinture) et `<id>_v.webp` (vignette), fabriquées par `tools/blender/fiches.py`, converties pour Godot par `tools/gen_fiches.gd` (`assets/ui/fiches/*.res`). Sans vignette, la silhouette `SIL` (web) ou `scripts/ui/silhouettes.gd` la remplace.
- Son moteur : `ENGP` (`scripts/core/sound.gd` et web) ; la famille de son suit `cyl` et `diesel`.

**Conduite : une seule loi, des données réelles**
- `TYPES` et `REAL` ne portent que les chiffres du modèle réel ; tout le reste se calcule, à l'identique, juste après `VSC` (web) et dans `VehicleTypes._drive` (Godot). Une voiture se conduit mal ou se note mal : corriger la donnée réelle, ou la loi pour tous, jamais un chiffre calculé.

| Clé | Sens |
|---|---|
| `mass`, `mr` | masse à vide ; `mr`, masse réelle d'un poids lourd, allégé dans le jeu (`mass` 4 600 au plus) |
| `drive`, `tf` | `fwd`, `rwd` ou `awd` ; à quatre roues motrices, part du couple à l'avant |
| `wf` | part du poids sur l'essieu avant, pour la motricité (`cgF` reste la position des roues) |
| `ch` à `rp`, `nm` à `rt`, `red` | puissance, couple et leurs régimes ; rupteur |
| `cyl`, `diesel`, `lag` | cylindres ; diesel ; temps de réponse du turbo (s), absent sans turbo |
| `ev` | électrique : plein couple dès l'arrêt, un seul rapport |
| `vm`, `gears`, `fin` | vitesse maximale réelle, boîte, pont |
| `eng`, `tv` | moteur arrière (`r`) ou central (`c`) ; moteur transversal d'une quatre roues motrices |
| `tt`, `tandem` | vrai 4x4 hors catégorie `x4` ; deux ponts arrière |

- Restent des réglages de jeu : `armor`, `grip`, `mudGrip`, `steer`, `cd`. `armor` (1,08 à 1,32) équilibre les matchs, sans effet sur la conduite.
- Transmission affichée (`dk`) : Traction, Propulsion, Intégrale (voiture ou SUV de route), 4x4 (catégorie `x4` ou `tt`), 6x4 (`tandem`). Son nom, son conseil et ses pertes de puissance sont dans `DRV`.
- Caractère voulu, contrôlé par le banc : la traction démarre moins fort et élargit à pleins gaz, mais ne décroche pas et recule bien ; la propulsion glisse de l'arrière et recule mal ; l'intégrale accroche partout ; le 4x4 domine dans la boue et perd un peu sur goudron ; l'électrique part d'un coup ; un turbo répond avec retard ; long et lourd, un véhicule tourne et freine moins vite.
- Banc, après toute modification : `node tools/regression/drive_web.js out=<json>`, puis `godot --headless --path . --fixed-fps 60 res://tools/regression/drive.tscn -- web=<json>` (les deux versions doivent donner les mêmes chiffres).

**Chaîne de fabrication** (détails : `tools/blender/README.md`)
1. Modèle : `tools/blender/blend_cars.py`, une fiche `SPEC0` et une fonction `<id>_x` par véhicule ; cotes de jeu dans `GAME`, `RK`, `EXH`.
   Jante : `rim_<id>`, cuite de face en `rim_<id>.jpg` par `tools/blender/jante.py`. Clé `rimp` : le jeu la pose en relief au lieu d'un disque plat (exemple : `g1_rimp`).
   Voies avant et arrière différentes : clé `voies=1` dans `SPEC0`, qui exporte `wxa` (demi-voies avant, arrière) depuis `wyA`. Les deux jeux posent alors chaque essieu à sa voie ; sans elle, `wx` sert aux deux (exemple : `o8`).
2. Export : `EXPORT=1 blender -b -P tools/blender/blend_cars.py -- <id>` puis `XQ=1` pour la version xHigh ; `CHECKW=1` doit donner `WHEELCLASH 0`.
   Clé `decoller` (`S['decoller']`, fonction propre au véhicule) : retouche les groupes juste avant l'occlusion, pour écarter les surfaces confondues (exemple : `cy_decoller`).
3. Paquets : `IDS=<id> DF_VEH=docs/veh/std python3 tools/blender/pack_veh.py` (export Standard), puis `DF_VEH=docs/veh/xq` avec le dossier d’export XQ correspondant. Chaque qualité contient `<id>.dfv.gz` et un petit `index.json` ; conserver les autres paquets à l’identique. Préciser `DF_VEXP` si nécessaire.
4. Godot : `IDS=<id> python3 tools/dfv_to_glb.py docs/veh/std assets/vehicles docs/tex` (modèle et `vehicles_meta.gd` mis à jour en conservant les autres entrées ; la peau `mur` y est mesurée au passage, `tools/veh_mur.py`) ; pour xHigh, convertis avec `IDS=<id>`, `docs/veh/xq` et un dossier temporaire, puis copie seulement le .glb correspondant dans `assets/vehicles/xq/`. Ne retouche jamais un .glb ou `vehicles_meta.gd` à la main.
5. Mets à jour les cotes partout : `GAME` de blend_cars.py, `REAL` (Godot), `TYPES` (web), silhouettes (`SIL`, `silhouettes.gd`), tracées sur le profil du modèle final et identiques des deux côtés.
6. Refais la fiche : `XQ=1 DF_TEX=docs/tex DF_OUT=<dossier hors dépôt> python3 tools/blender/fiches.py -- <id>`, puis `-- pack` avec le même `DF_OUT`, puis `godot --headless --path . -s tools/gen_fiches.gd -- <id>`. La peinture suit `col`. Pour un simple changement de couleur, `VUES=av,ar,pav,par` garde les vues grises en place. Vue de face : le script écarte la rampe du studio du reflet du pare-brise (`RAMPE` au journal, décalage en mètres) ; l'habitacle doit se voir à travers la vitre.

**Refaire ou ajouter un véhicule** : la référence actuelle est La Gouaille (`g1`), pour l'extérieur, l'intérieur, l'étanchéité et le moteur. Lire d'abord [sa consigne](../../tools/blender/prompts/vehicule-de-reference.md), puis le bloc commun, le module « Modélisation d'un véhicule (copie d'un modèle réel) » de `tools/blender/PROMPTS.md` et le module « Recouvrement du plan coté » pour les voitures, 4x4 et SUV. Autres réalisations citées dans le module (Golf IV R32, Volvo 240, Land Cruiser 76, Wrangler, Urus, 911 « Fusée », X5 M).

| Domaine | Attendu | Preuve |
|---|---|---|
| Extérieur | IoU d'au moins 0,99 sur les quatre vues, reflets continus, vraies ouvertures, toutes les pièces modelées | recouvrement, zébrures des deux qualités, gros plans |
| Intérieur | habitacle complet du modèle, tissus nets, pilote assis, visible dès Standard | photos en regard, `pilote_web.js`, `pilote.gd` |
| Étanchéité | aucun jour entre moteur, habitacle, coffre et roues, même après de gros dégâts | `etancheite_web.js` à OK en Standard et xHigh |
| Moteur | moteur du modèle, compartiment couleur caisse, dessous de capot nervuré ; bloc rigide, jamais écrasé ni traversé par la tôle | capot ouvert et parti, gros choc avant ; `enfoncement_web.js` et `enfoncement.tscn` à OK |

Une nouveauté apportée par un véhicule (clé, fonction, comportement des jeux, contrôle) s'ajoute au § 9 de cette consigne et au guide du domaine.

Tables par identifiant à compléter au besoin (web | Godot) : `UBOWN` | `OWN_UNDER`, dessous complet dans le modèle ; `ARMP` | `ARM_PIVOT`, accroche du bras arrière quand le passage de roue descend plus bas que le plancher ; `SPRN` | `DARK_SPRING`, ressorts noirs ; `FLUSH`, détails à fleur de tôle.

Pour un nouvel identifiant, ajoute-le aussi à `CATS`, `VNAME` / `NAMES`, `SIL`, `silhouettes.gd` et `ENGP`.

**Poids d'un modèle** (à respecter pour tout véhicule nouveau ou refait) :

| Par véhicule, dans le .glb exporté | Standard | xHigh |
|---|---|---|
| Triangles | 50 000 (tolérance 2 000) | 200 000 (150 000 visés, tolérance 5 000) |
| Matières | 25 au plus | les mêmes |
| Objets (maillages séparés) | 55 au plus | les mêmes |

- Les matières et les objets comptent plus que les triangles : chacun coûte un dessin par voiture, doublé par l'ombre, et il y en a huit en piste. Les deux jeux les regroupent (« lots », [Performances](performances.md)), dans la limite de leurs tableaux : un modèle léger y reste plus facilement.
- Un objet séparé se justifie s'il bouge, s'arrache, s'allume ou se casse ; sinon, joins-le à son support. Une matière se justifie si son aspect diffère vraiment ; une simple nuance passe par la couleur des sommets.
- Où prendre les triangles : faces cachées, dessous, intérieur des roues, boulons et lettrages d'abord. Ni la silhouette, ni les optiques, ni les lignes du plan : l'IoU et les contrôles de fidélité restent les mêmes. Caisse lissée par subdivision en xHigh : clé de fiche `xqmix` (degrés), un niveau de moins sauf sur les arêtes (`subdiv_mix`, exemple `d1`) ; clé `xqs` : niveau unique pour toute la caisse (exemple `rv`, 1 au lieu de 2, avec reflets et pose des pièces repris de la peau au niveau 2).
- Alléger un pare-chocs peut changer le choc qui l'arrache dans Godot : ses accroches partent du premier sommet au contact de la caisse (`_sup_anc`). Compare les pertes avant et après sur plusieurs chocs ; `prem` (`MlBump` dans `blend_cars.py`) range le maillage depuis un point choisi et rend les accroches d'origine.
- Au 23 décembre 2026 dépassent en triangles, en Standard : `gt` 57 k, `e3` 53, `tg` 52, `mv` 50,5 ; en xHigh : `gt` 163, `e3` 156. À ramener sous la limite quand le véhicule est repris, pas avant. Un dépassement se justifie dans `log.md`.
- **Vitres, règle commune à tous les véhicules et à toutes les qualités** : pare-brise et vitres des places avant transparents (opacité 14 %), tout ce qui est derrière (vitres arrière, custodes, lunette, verrière) teinté à 70 %. Le jeu classe chaque vitre tout seul d'après sa place (`gPanes` et `GTC` / `GTR` dans `docs/index.html`, `CarGlass.prepare` et `car_glass.gdshaderinc` dans Godot, mêmes valeurs) : rien à régler dans la fiche, sauf poser chaque vitre comme une pièce séparée (`glassx`).
- **Réalisme en partie, règles communes aux deux jeux** (sans toucher aux modèles) :
  - *Peinture.* Une unie est un diélectrique : métal 0, fond mat, un seul reflet net, celui du vernis. Du métal dans une unie la fait virer au plastique. Seules Métallisée, Nacrée, Candy et Caméléon en ont. Valeurs : `FIN` (web) et `Shop.FINISHES` (Godot), identiques.
  - *Reflets.* Ils viennent de l'arène où l'on roule, jamais d'un ciel générique, et restent sous la couleur de la voiture en vue de poursuite : un toit pris de derrière reflète l'horizon et devient vite laiteux.
  - *Feux.* De jour, un phare ou un feu éteint n'émet presque rien : on voit la parabole et les cannelures. Il ne s'allume que la nuit ou au freinage.
  - *Pneus et plastiques.* Caoutchouc sombre et mat (rugosité proche de 0,9), plus foncé que le bitume. Les chromes reflètent l'arène, sans émission.
  - *Contact au sol.* L'ombre portée est pleine sous la caisse (`FLOOR`, `floorUpd` sur le web) et la tache de contact reste franche sous les roues.
  - *Jugement.* À la distance normale du joueur, en mouvement ; les gros plans servent seulement à trouver un défaut. Hauteur, distance et champ de la caméra ne changent qu'avec l'accord du propriétaire.
  - *Ciel des reflets.* Le ciel est la source la plus claire que renvoie une tôle vernie : dans le cube des voitures il vaut 1,7 fois la lumière du ciel de l'arène (`cenvShot`, `tools/gen_cenv.gd`), le sol restant sombre. En dessous (0,3 pour 1 de tôle au soleil) le vernis ne se voit pas ; à 2,5 un voile laiteux couvre les flancs, à 6 les capots. Après tout changement de cette valeur, du ciel ou de la lumière d'une arène : régénérer les bandes des deux jeux.
  - *Teinte des livrées.* En jeu, chaque couleur de livrée est ramenée de 14 % vers son gris, en linéaire (`LC` sur le web, `Livery.tone` dans Godot) : une peinture réelle n'a jamais la saturation d'un nuancier. La même fonction sert aux couleurs de sommets et aux uniformes que le shader compare (`uPb`) ; les pastilles du menu gardent la couleur choisie. La couleur de la caisse d'un utilitaire n'est pas touchée.
  - *Salissure de route.* En partie seulement, un dégradé de salissure couvre le bas de caisse (`uDr.w` sur le web, `grime` dans Godot, 0,24 au seuil, nul à 42 % de la hauteur) : ni bruit ni lecture de texture, donc aucun coût, et la voiture du garage reste propre. En Alaska la salissure a la couleur de la neige collée dès le départ. Ne pas l'obtenir en partant d'une boue (`dirt`) non nulle : dans Godot elle déclenche les lectures de textures de dégâts qu'une voiture propre évite.
  - *Vitrages et chromes.* Un vitrage renvoie le ciel plus nettement que la peinture (rugosité 0,04 dans les deux jeux ; web : `envMapIntensity` 1,15 ; Godot : `SPECULAR` 0,8, Fresnel 0,08 en Compatibilité). Un chrome est un miroir clair (couleur e6e6e8, rugosité 0,07 ; web : `envMapIntensity` 1,3), jamais un gris peint.
  - *Cache de phare transparent.* Dans Godot, un groupe fixe dont le matériau est transparent (cache de phare de o1, tw, o5, o6) garde son matériau d'origine : `car_part.gdshader` n'écrit pas la transparence et le rendait blanc opaque. Il n'est pas dessiné en Low, comme sur le web.
  - *Sol sous les voitures.* Tache de contact plus dense (web 0,95 voiture vivante, Godot 0,84). Sur le goudron, la gomme marque aussi au freinage appuyé en marche avant (au-delà de 5 m/s) et au frein à main (roues arrière), en plus du patinage et de la glisse (`stamp`, `GroundMarks._stamp_car`). Stade, Champ de maïs et Bois lèvent un voile de terre sèche à vive allure, hors goudron, hors boue, hors de l'eau et jamais sous la pluie ni en Low (`Car.emit`, `car_fx.gd`) ; le goudron sec reste propre.
  - *Vue dynamique (vue 4, demandée par le propriétaire).* Deuxième vue du bouton « Vue » ; la vue de poursuite d'origine reste celle par défaut et n'a pas changé. Distance `L × 0,9 + 4,4`, hauteur `2 + H × 0,85`, champ 55° (69° en portrait), regard 8 m devant à 1,2 m du sol ; à pleine vitesse le champ s'ouvre de 4° et la caméra recule de 3 % ; en glisse le regard penche de 30 % vers la trajectoire. Mêmes cotes dans `updCam` (web) et `CarCamera._process` (Godot). Son numéro est 4 pour garder les réglages enregistrés ; l'ordre du bouton est dans `CAMO` et `CarCamera.ORDER`.
  - *Marche arrière.* Vues de poursuite de la voiture du joueur : après 1 s de recul continu (plus de 1,5 m/s) la caméra pivote d'un demi-tour en 0,9 s, du côté du braquage, et revient en 0,6 s dès que la voiture repart en avant ; un arrêt avant la seconde remet le compte à zéro (`camRev`, `CarCamera._rev`). Pendant le pivot, le bras se raccourcit contre un mur comme pendant un tour au doigt (City, tunnel du Volcan). L'état repart de zéro au compte à rebours, en vue aérienne et en cockpit, qui ne pivotent pas. Les commandes ne changent pas : caméra retournée, le volant paraît inversé à l'écran, comme dans une voiture qu'on regarde de face.
  - *Rugosité d'usure.* Les variations de rugosité de la peinture restent faibles (0,06 sur le web, 0,05 dans Godot) : sous un reflet plus clair, des taches plus fortes se lisent comme un défaut de texture.
  - *Lumière avant matière.* Une voiture plate se corrige d'abord par la lumière de l'arène (soleil de côté ou bas, plus fort que le ciel, ombres longues), ensuite seulement par ses matériaux. Le reflet rasant du soleil sur le sol ne doit jamais effacer le marquage (`uGs` au Parking).
  - Low, Standard, High : la vitre reste un dessin opaque, l'habitacle vu au travers (sièges, banquette, pilote, planche) est calculé dans son shader.
  - xHigh : la vitre est vraiment transparente et montre l'habitacle modélisé (groupes `int`). Il faut donc un vrai habitacle (`interieur` dans la fiche `SPEC0`, référence `g1_habitacle` ; `cabin` pour les seuls sièges) et aucune tôle derrière le verre. `CLAIR` (`docs/index.html`) et `CarDamage.CLEAR` (Godot), même liste, ou la clé `intv` de la fiche (`g1`, `u8`), donnent ce rendu dès Standard ; il coûte un dessin transparent et l'habitacle : réservé aux modèles sous les limites ci-dessus.
  - Habitacle modélisé : dans les deux jeux, chaque morceau séparé suit ce qu'il touche. Un siège ou un plancher qui ne touche que le bas d'une porte part avec elle au gros choc latéral. Déclarer chaque pièce dans `tient` (référence `g1` : garnitures avec leur porte, coque et sièges sur la caisse) : le jeu ne cherche plus de contact. Sans cette clé, faire toucher le plancher et le pied de pare-brise, l'écarter des bas de porte, puis contrôler le gros choc latéral (exemple `rv_habitacle`). Sans coque complète, la clé `cell` suffit à garder tablier, plancher et coques de roue sur la caisse ([Dégâts](degats.md#habitacle-retenu-sous-la-tôle-tous-les-véhicules), exemple `o6`).
  - **Pilote : un seul modèle pour tous les véhicules** (`tools/blender/blend_pilote.py` → `docs/veh/pilote.glb` et `assets/vehicles/cockpit/pilote.glb`, 878 triangles, deux pièces). Le pilote simplifié de chaque modèle reste obligatoire dans l'habitacle : il n'est plus affiché, il marque la place (casque, dossier, volant, plancher). Les deux jeux le retirent au chargement et posent le pilote commun au même endroit (`pilFit` dans `docs/index.html`, `CarPilot` dans Godot). Ils le reconnaissent à ses matières, `helmet` pour le casque et `suit` pour le corps (`u8rouge` pour `u8`), et à sa visière, devant le casque et à moins de 18 cm de son centre : rien d'autre à cette distance, et pas de `suit` sur un siège ou un tapis. Ne pas lui ajouter de détail ; contrôler avec `tools/regression/pilote_web.js` et `pilote.gd`.
  - **Mains, bras et volant de la vue cockpit** : un seul bras modelé (`tools/blender/mains.py`, 20 os), un fichier par qualité (`bras_lo`, `bras_md`, `bras_hi`, `bras_xh`), recopié en miroir par les deux jeux ; un gant par famille d'habitacle. Le mouvement est une loi unique, écrite deux fois à l'identique : `brLaw` (`docs/index.html`) et `CarArms` (`scripts/vehicle/car_arms.gd`), avec les constantes de `tools/blender/mains_lois.json` recopiées dans `bras.json`. Quatre lois selon le volant : `car` (incliné à 22°), `x4` (26°), `fourgon` (34°) et `truck` (38°, grande jante) ; une loi nouvelle s'ajoute aussi aux listes de `brLaw` et de `CarArms`. Changer une constante dans ce fichier, relancer `mains.py`, puis les deux bancs `mains_web.js` et `mains.gd` : ils doivent finir par OK. La loi lit la voiture et n'y écrit rien.
    - **Geste humain** : une main libre va à sa place sur une trajectoire à secousse minimale (`ha`, `_ha`), accélération plafonnée (`force`) ; coude et épaule suivent avec leur inertie (`limb`, `_limb`). Aucune position ne saute, aucune vitesse n'est imposée d'une image à l'autre.
    - **Manche et avant-bras** : un vrai tissu, simulé sur un bras anatomique (`tools/blender/manches.py`, sortie `manches.npz`) à la pose habituelle au volant puis à quatre extrêmes : coude tendu, coude plié, avant-bras tordu dans chaque sens. Ces quatre écarts sont des correctifs que le jeu dose selon l'angle du coude et la torsion (`mc`, constante `manche` de `mains_lois.json`) : attributs `ckP0` à `ckN3` et `ckCor` sur le web, formes du maillage dans Godot. Low : la forme de base seule. Pour changer un pli, une ampleur ou une pose, régler `manches.py`, le relancer (moins d'une minute), puis `mains.py bras=1`. Ne jamais dessiner les plis à la main : une ondulation régulière donne un bras gonflé.
    - **Galon et coutures** : dessinés dans le tissu par le shader (`CK_GAL`, `gal`), pas de matière ni de maillage à part ; ils prennent les deux couleurs du pilote.
    - **Triangles des bras, des mains et du corps du pilote** : 200 000 au plus en xHigh sur PC (décision du propriétaire, 28 décembre 2026), en plus du budget du véhicule. `bras_xh` (155 000 pour les deux bras) n'est chargé que là ; téléphone et export web de Godot restent à `bras_hi` (31 000), Standard et High à `bras_md` (12 000), Low à `bras_lo` (4 000).
    - **Volant retenu** : une main qui tient ne sort jamais de sa portée (`bute`) ; la jante affichée attend que l'autre main reprenne, plutôt que de tordre le bras. Les roues, elles, n'attendent pas : la conduite est inchangée.
    - **Passage de vitesse** (`box`, `_box`) : la main du côté du centre part un peu avant le changement s'il se voit venir au régime, saisit le pommeau, pousse ou tire le levier dans sa grille (en H jusqu'à six rapports, séquentiel au-delà, deux crans sans boîte), puis revient. Le levier ne bouge que tenu. Si le volant demande cette main, elle lâche et revient. Réglages : bloc `levier` de `mains_lois.json`.
    - Avant d'essayer dans le jeu, éprouver une constante sur une conduite aléatoire (chocs, freinages, rapports) : les scénarios réglés du banc ne montrent pas les cas tordus. Une nouvelle jante (rayon, section, branches) demande sa prise dans `WHEELS` de `mains.py`.
  - **Habitacle modelé en vue cockpit** (clé `hab` : `hab:1` dans `TYPES`, `"hab": true` dans `VehicleTypes.TYPES`) : `tools/blender/habitacle_ck.py` tire du modèle xHigh `assets/vehicles/cockpit/hab_<id>.glb` et `docs/veh/hab_<id>.glb.gz` (nœuds `fixe`, `volant`, `pilote`, `aig_*`), à refaire à chaque changement de l'habitacle, puis réimporter dans Godot. Il remplace planche, volant, siège, arceau, filet, ciel et rétroviseur du kit, pas les bras. Matières : grain de la fiche `CK.M` / `MATS` du même nom, couleur et rugosité du fichier. Premier exemple : `g1` ; marche à suivre dans [vehicule-de-reference.md](../../tools/blender/prompts/vehicule-de-reference.md), § 6.
  - **Miroirs vivants de la vue cockpit** (rétroviseur intérieur et `mirL`, `mirR`) : une petite image par miroir, rendue vers l'arrière, mêmes lois et mêmes constantes dans les deux jeux, à changer ensemble : `CKR`, `ckGlace`, `ckMiroir`, `ckMirUpd` (`docs/index.html`) et `CarMirrors` (`scripts/vehicle/car_mirrors.gd`, `shaders/cockpit_mirror.gdshader`). Aucune fiche à remplir. Glace intérieure : la matière `ck_mirror` du kit ou de l'habitacle modelé. Glace extérieure : les triangles tournés vers l'arrière de la pièce, dans une matière dont le nom contient `glac`, `mirg`, `mirr`, `reflec`, `trmir` ou `lensc` ; à défaut `dark`, puis la face la plus grande et la plus plate. Sur un véhicule nouveau ou refait, donner sa propre matière à la glace. L'angle vu ne dépend pas du modèle : c'est celui d'un miroir réglé par son pilote. La plaque est fille de la pièce : elle plie, tombe et disparaît avec elle. Contrôle : `miroirs_web.js` et `miroirs.gd`.
  - Vitre opaque : le même pilote est dessiné dans le shader du verre (`gPl` web, `pilot()` dans `car_glass.gdshaderinc`), mêmes formes et mêmes couleurs, sans géométrie.
  - Tranche d'un verre et retour de son encadrement : à ne pas modéliser. Invisibles du dehors, ils flottent en filets brillants dans la vue cockpit une fois la tôle ouverte.
  - `tools/open_windows.py` ouvre la tôle collée derrière une vitre (0 à 4 cm) en laissant 10 mm de joint. `pack_veh.py` l'applique à chaque export ; un second passage ne change rien.
- Compter (triangles, objets, matières) :

```bash
python3 -c "
import json,struct,sys
for p in sys.argv[1:]:
    b=open(p,'rb').read(); j=json.loads(b[20:20+struct.unpack('<I',b[12:16])[0]]); P=[q for m in j['meshes'] for q in m['primitives']]
    print(p, sum(j['accessors'][q['indices']]['count']//3 for q in P), len(j['meshes']), len({q.get('material') for q in P}))
" assets/vehicles/<id>.glb assets/vehicles/xq/<id>.glb
```

**Travail en parallèle** : plusieurs agents retouchent souvent des véhicules différents en même temps. À la fusion de `main`, conserve les paquets des autres véhicules, réexporte uniquement ton identifiant dans les deux qualités et régénère uniquement ses .glb. Vérifie qu'aucun autre véhicule n'a changé.

**Utilitaires** : liste de travail `u1` à `u8`, profils de conduite, banc et checklist dans [Utilitaires](utilitaires.md).

**Old School** (1960 à 1970) : liste de travail `o1` à `o8`, profils et raccordement dans [Old School](../oldschool.md).

### Checklist Classics après le pilote g1

Pilote de la catégorie, `g1` est depuis le 27 décembre 2026 la référence de modélisation de tout le jeu : les attendus ci-dessus s'ajoutent à cette liste.

1. Dans `tools/blender/blend_cars.py`, contrôler `SPEC0`, `GAME`, `RK`, `EXH` et les groupes. Vérifier les vitrages rapportés (`glassx`), optiques (`lampx`) et supports (`partmap`). Un objet parenté dans Blender ne suit pas forcément son support dans le jeu.
2. Depuis la racine, définir `id` et `work` (dossier absolu hors Git), puis exporter uniquement cet ID. Contrôler deux fois `WHEELCLASH 0`, triangles, groupes et poids.

```bash
for tier in std xq; do
  xq=0
  if [ "$tier" = xq ]; then xq=1; fi
  mkdir -p "$work/$tier"
  DF_TEX="$PWD/docs/tex" DF_VEXP="$work/$tier" EXPORT=1 CHECKW=1 XQ="$xq" blender -b --factory-startup --python-exit-code 1 -P tools/blender/blend_cars.py -- "$id" || exit 1
  IDS="$id" DF_VEXP="$work/$tier" DF_VEH="docs/veh/$tier" python3 tools/blender/pack_veh.py || exit 1
done
IDS="$id" python3 tools/dfv_to_glb.py docs/veh/std assets/vehicles docs/tex
IDS="$id" python3 tools/dfv_to_glb.py docs/veh/xq "$work/glb" docs/tex
cp "$work/glb/$id.glb" assets/vehicles/xq/
```

3. Ajouter l’ID dans `tools/dfv_package.py` et aux listes **Classics** existantes de `scripts/data/shop.gd` et `docs/index.html`, avec sa fiche (`tools/blender/fiches.py`). Garder la famille physique dans `cat`. Préserver le mode `classic` et les prix. Compléter `REAL/NAMES` de `scripts/data/vehicle_types.gd` (données de conduite réelles comprises, les notes se calculent), `scripts/ui/silhouettes.gd`, `scripts/core/sound.gd` et les équivalents Web `TYPES/VNAME/SIL/ENGP`.
4. Comparer les deux index, les quatre fichiers et les métadonnées Standard avec la base. Aucun autre modèle modifié. Tester `python3 tools/test_dfv_packages.py`, `node tools/test_web_vehicle_packages.js` et `godot --headless --path . --import`.
5. Sélectionner la carte, ouvrir le garage et conduire sur chaque client en Low, Standard et xHigh. Vérifier le chemin réel `car.model.scene_file_path` et, à froid sur Web, le DFV demandé, son ID et le passage dans `buildV`. Un HTTP 200 seul ne prouve pas que le modèle s’affiche. Contrôler dimensions ×1,38 une seule fois, roues, son, cockpit, kits et témoin. Rejouer les six chocs du [guide dégâts](degats.md) en Low et xHigh, dont vitrages et insignes, puis `etancheite_web.js`, les zébrures des deux qualités et le sens des faces ([contrôles](../../tools/blender/prompts/vehicule-de-reference.md#10-contrôles)). Consigner résultats et limites dans le journal et la PR.
6. Tester aussi Fury. Aucun des deux jeux n’a de carrosserie de remplacement : une voiture Web n’est créée que si son modèle est en mémoire (`vehOk`), sinon `vehNeed` le redemande et l’écran affiche « Chargement du véhicule… » ou « Réessayer ». Ne pas réintroduire de forme procédurale ; tout nouvel endroit qui crée une voiture passe par ces deux fonctions. Si le pare-brise est posé sur une coque fermée, contrôler l’ouverture réelle sur les deux moteurs, puis son retrait en vue externe. Voir `scripts/vehicle/car_cockpit.gd`, `ckWin` et `ckCut` (web, contours mesurés sur le modèle) et `godot --headless --path . --fixed-fps 60 --script tools/regression/cockpit_match.gd -- 1 "$id" 0 nawak`. Relever les contours propres au modèle.
