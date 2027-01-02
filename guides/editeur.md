# Éditeur de plan

Page publique de préparation des arènes : https://aqmtsoudage.github.io/Destruction-Fury/editeur/ (`?arene=alaska` ouvre une arène précise).
Le jeu ne la charge jamais, et elle ne change jamais le jeu : elle produit un **fichier d'intentions**, qu'une mission applique ensuite aux deux versions.

## Mode d'emploi

1. Choisir l'arène en haut. Le plan se garde dans le navigateur, arène par arène ; rien n'est envoyé.
2. **Objets** : choisir une famille, toucher un objet, toucher le plan. Glisser l'objet pour le déplacer ; la poignée orange règle le cap. Sa fiche règle cap, échelle, position, obstacle ou décor, et la forme pour un arbre.
   - Cercle ou rectangle orange plein : la collision du jeu. Tirets bleus : décor, on passe au travers. Trait sombre : forme réelle ; pointillé fin : partie enterrée.
   - La voiture repère (4,5 m) sert à juger une taille ; elle n'est pas exportée.
3. **Tracés** : modifier le contour de l'arène (tirer les points, petits `+` pour en ajouter, **Déformer au hasard**, ou redessiner à main levée) ; dessiner une zone d'herbe, d'eau ou de sable ; reprendre une zone existante pour changer sa forme ou son sol.
   - **Relief** : *Monter le sol* ou *Baisser le sol*, entourer l'endroit, puis régler la hauteur (−15 à +15 m) et la largeur du talus. Hauteurs, courbes, pentes, alertes et volume suivent.
   - **Filtre des hauteurs** (aussi dans les couches, avec sa force) : bleu en bas, vert, jaune, brun, blanc en haut ; il s'applique aussi à la vue en volume.
4. **Alertes** : elles préviennent sans interdire. Toucher une ligne amène la vue dessus. Les seuils sont réunis dans `SEUILS` (`docs/editeur/index.html`), une explication par ligne.
5. **ISO / PLAN** : vue en volume pour regarder et choisir ; la pose et les tracés se font sur le plan.
6. **Exporter** : télécharger, partager ou copier `poses_<arène>.json`. **Importer** relit ce fichier.

Clavier : `R` et `Maj+R` tournent, `+` et `−` règlent l'échelle, `O` change le type, `D` duplique, `Suppr` retire, flèches déplacent de 10 cm (`Maj` : 1 m), `Ctrl+Z` annule, `0` montre toute l'arène, `Échap` lâche.

## D'où viennent les données

L'éditeur lit une **copie** de chaque arène, `docs/editeur/plans/<arène>.json` et `.webp`, faite par `tools/gen_plan_editeur.py` à partir d'ArenaDef, du plan Python de l'arène et du jeu web. Si l'arène change dans le jeu, l'éditeur ne le sait pas tant que le script n'est pas relancé :

    THREE_JS=/chemin/three.min.js python3 tools/gen_plan_editeur.py 10

**Règle : toute modification de relief, sol, limites, obstacles, circuits ou départs d'une arène relance ce script dans la même pull request.** L'empreinte du plan est écrite dans chaque export ; l'éditeur prévient quand un fichier a été fait sur une ancienne version.

## Format du fichier

```json
{"version":2,"arene":"cote","plan":"96a97e24ed3d","objets":[
{"type":"roche","modele":5,"x":12.4,"z":-8,"cap":0.5236,"echelle":1,"obstacle":true}
],"traces":[
{"type":"contour","courbe":true,"points":[[190,-50],[170,-64],[100,-58]]},
{"type":"sol","sol":4,"courbe":true,"graine":[128,55],"fond":2,"points":[[20,20],[50,40],[30,60]]}
]}
```

- `version` : 1 sans tracé, 2 avec. L'éditeur relit les deux.
- `x`, `z` en mètres, repère du jeu. `cap` en radians = `rotation.y` de three.js. `echelle` multiplie aussi le rayon de collision. `modele` : numéro (roches, arbres) ou nom (`banque/`). `variante` : forme d'un arbre, absente pour la première ; sa collision est celle de son tronc.
- `contour` : nouvelle limite de l'aire, un seul. `sol` : 0 eau, 1 sable mouillé, 2 ferme, 3 mou, 4 herbe, 5 dur, 6 glace ; les tracés se peignent dans l'ordre.
- `relief` : `{"type":"relief","dh":2.5,"fondu":6,"courbe":true,"points":[…]}` ajoute `dh` mètres au sol d'origine dans la forme. À la distance d du bord, vers l'intérieur : `dh × u²(3 − 2u)`, avec `u = min(1, d / fondu)` ; rien ne change dehors. Les reliefs se cumulent.
- `graine` et `fond` : la zone d'origine qui contient `graine` redevient d'abord du sol `fond`, puis la forme est peinte.
- `courbe` : boucle de Catmull-Rom centripète passant par les points ; sinon segments droits.
- Un lac ou un contour élargi ne change pas le relief tout seul : sans tracé `relief`, la mission qui l'applique doit le choisir. Hors de l'aire, le relief n'est connu que pour les arènes 8 à 12.

Le fichier reçu se range dans `tools/poses/<arène>.json`. Appliquer un plan : placer les objets (roches : [Banque de roches](roches.md)), puis reporter contour et sols dans le plan Python, les deux jeux, les circuits et les départs, et passer les contrôles de l'arène.

## Ajouter une arène ou une banque d'objets

- **Arène** : lancer `gen_plan_editeur.py` avec son numéro. `REPERES`, `SOLS`, `propre_a()` et `relief_loin()` ne servent qu'à nommer ses lieux et à donner le relief hors de l'aire.
- **Banque de fichiers `.glb`** (roches, végétation…) : une entrée dans `docs/editeur/catalogue.json`, sans toucher à la page :

      {"type":"vegetation","titre":"Végétation","donnees":"../vegetation/vegetation.json","modeles":"../vegetation/plante_{nn}.glb",
       "maillage":"n0","couleur":"#5f7a3a","groupes":{"arbre":"Arbres"},"echelle":[0.7,1.3],"obstacle_des":2.5,"dehors":true}

  `donnees` : `{identifiant: {nom, famille, r, h, dim:[x,y,z]}}` ; `boite: true` pour une collision rectangulaire. `{nn}` : identifiant sur deux chiffres, `{n}` : tel quel. `maillage` : nœud du niveau le plus léger, ou `*` pour tous. `couleur` : teinte unie, sinon couleurs des sommets. `vignettes` : facultatif, la page dessine les siennes. `obstacle_des` : hauteur à partir de laquelle l'objet est posé en obstacle. `dehors` : se pose aussi hors de l'aire sans alerte. `renversable` : jamais un obstacle. `couleurs` : `[écorce, feuillage]`, pour la banque d'arbres. `{v}` dans `maillage` : numéro de la forme ; `maillage` peut aussi être une liste de nœuds. `liste` : clé du fichier `donnees` où sont rangés les objets. `suite` : second fichier `{donnees, maillages}` de la même famille. Par objet, `collision` : rectangles `[x, z, demi-largeur, demi-profondeur, cap]` à la place de l'emprise entière, et `couleurs` : quatre couleurs par matière (bâtiments). `plie` : groupe d'objets que les voitures traversent en les pliant, sans alerte. `palette: false` : lisible dans un plan, mais plus proposé.
- **Objets fabriqués par le code du jeu** (arbres, camp, décors d'Alaska, mobilier) : `tools/gen_banque_editeur.py` ; une ligne par objet. Le mobilier suit tout seul la table `FURN` du jeu web.
- **Règle : toute nouvelle banque s'ajoute au catalogue dans la même pull request.** Maisons, immeubles et ferme viennent de la [banque de bâtiments](batiments.md) ; `banque/batiment_alaska` n'ajoute que le refuge et la station. Usine, base militaire, centrales et commerces viennent de la [banque d'usine](industrie.md) ; `banque/industrie_alaska` n'ajoute que la base d'expédition. Ces objets gardent leurs identifiants : un ancien plan se rouvre au même endroit, avec les nouveaux modèles. La cabane du trappeur (`trappeur`) est dans Maisons et se pose en obstacle. Arbres et arbustes viennent de la [banque](boisement.md) (`type` : `boisement`). L'ancienne famille `arbre` est hors palette (`palette: false`) mais reste au catalogue : les plans qui la contiennent s'ouvrent toujours.

## Décors d’Alaska

Dans **Objets**, ouvrir la famille puis le groupe « Alaska ». Les 65 modèles sont disponibles sur toutes les arènes.

| Famille | Modèles | Contenu |
|---|---:|---|
| Bâtiments | 16 | Refuge des Aurores, deux abris de pêche, hôtel, chapelle et onze chalets |
| Industrie | 6 | Deux bâtiments cintrés, antenne, cuves, abri météo et traîneau |
| Camp et service | 35 | Six véhicules, neuf commissaires, tente équipée et matériel séparé, fûts, caisse, garde-corps du pont, mât, lanterne, portail, six panneaux et quatre drapeaux |
| Neige et glace | 8 | Trois congères, cascade à deux ressauts, sérac, front de glacier et deux blocs de glace |

Les nouvelles poses commencent en **décor** (`decor: true`). La fiche permet de demander un obstacle. Les plans déjà enregistrés conservent leur choix et les références `trappeur`, `deneigeuse`, `dameuse` et `motoneige`. Pour le portail, laisser le passage libre. Une boîte de collision unique fermerait l’ouverture.

Ces aperçus statiques utilisent les couleurs des maillages et de l’atlas. Le pont fournit son garde-corps à lanternes. Sa chaussée relève du terrain. Les congères représentent trois profils prélevés en périphérie. Leur pose ne modifie ni le relief ni les collisions. La rupture de la glace, les ornières et les effets lumineux restent propres au jeu. Les sapins et rochers restent dans leurs banques. Les 13 bâtiments du village partagent leurs volumes avec Web et Godot. Les vignettes de la station sont des rendus de ces maillages avec test de profondeur. Le champ `suite.vignettes` associe un groupe de la suite à son gabarit d’image. Voir le [suivi des décors Alaska](ALASKA_ASSETS.md).

Après une modification des modèles Alaska, actualiser l’atlas avec `python3 tools/gen_alaska.py` puis relancer à la racine du dépôt

    python3 tools/gen_banque_editeur.py batiment_alaska industrie_alaska campement glace

`tools/banque_alaska.py` prélève les pièces avant placement ou les ramène sur un sol plat, échantillonne les enseignes et élimine les triangles aplatis au centimètre. Livrer ensemble chaque paire JSON et BIN.GZ de `docs/editeur/banque/`. Les décalages de triangles changent avec les modèles.

## Contrôle

    THREE_JS=/chemin/three.min.js node tools/regression/editeur_web.js

Lectures contre `cote_plan.py`, cap, export et import, chaque alerte, tracés, toutes les banques et arènes, 200 roches, souris et toucher simulé. Le contrôle Alaska vérifie aussi le volume, le cap, l’échelle et la relecture des obstacles. Sur une machine à peu de cœurs, ajouter `SERIE=1` devant la commande. Le vrai iPhone se teste à la main.
