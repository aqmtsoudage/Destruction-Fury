# Renaud D 21 · tr

Porteur de distribution (Renault Trucks D 12 LOW, 210 ch, 4x2, cabine courte de 2,1 m, phase 2 de 2023-2024) et caisse fourgon fermée : deux essieux, propulsion, roues arrière jumelées, diesel DTI 5, volant à gauche. Catégorie Camions. Livrée blanche. Aucun logo ni lettrage : le losange est remplacé par une colonne d'ailettes dans la calandre.

![Planche](vehicules/tr.jpg)

## État

Identifiant, nom, catégorie, personnalisations, masse (3 600 kg), moteur, boîte, voies, pneus et points de vie inchangés.

| Qualité | Triangles | Maillages | Matières | WHEELCLASH |
|---|---:|---:|---:|---:|
| Standard, avant | 19 095 | 52 | 27 | |
| Standard | 47 397 | 55 | 24 | 0 (174 objets testés) |
| xHigh, avant | 70 094 | 52 | 27 | |
| xHigh | 132 861 | 55 | 24 | 0 (213 objets testés) |

55 maillages : limite atteinte. Une matière de plus dans un groupe demande une fusion ailleurs (`fusmat` de la fiche). Échelle ×1,38 appliquée une seule fois : au chargement sur le web, dans `dfv_to_glb.py` pour Godot.

## Cotes

| Cote | Jeu | Source |
|---|---:|---|
| Longueur carrossée | 7 100 mm | repère de jeu, première refonte |
| Largeur de caisse | 2 550 mm | repère de jeu |
| Empattement | 3 800 mm | brochure, page 41 |
| Porte-à-faux avant | 1 325 mm | brochure, page 16 |
| Cabine courte | 1 600 mm de long, 2 100 mm de large | brochure, pages 11 et 42 |
| Caisse | 5 250 × 2 550 mm, de 1,00 à 3,45 m du sol | carrosserie indépendante du châssis |
| Pneus | 245/70 R17,5, rayon 0,394 m | repère de jeu ; le plan dessine environ 0,382 m |

La brochure donne le châssis LOW sur roues de 17,5 pouces en 12 t avec le DTI 5 de 210 ch (page 38). La caisse n'est pas au catalogue du constructeur : ses cotes viennent du gabarit du jeu, vérifiées sur les caisses de deux annonces (intérieur 6,65 × 2,25 × 2,46 m et 5,50 × 2,30 × 2,46 m, donc même hauteur utile, plus longues que celle du jeu).

## Références (hors dépôt)

- **Plan** : brochure Renault Trucks D de janvier 2024, [com9852_0.pdf](https://mws-contenthub-prod.renault-trucks.com/sites/default/files/2024-01/com9852_0.pdf), pages 11, 16, 38, 41 et 42 (face, profil et dessus de la cabine), photo de la page 5. Droits réservés au constructeur, mesure seulement.
- **Non lu** : `com9863_1.pdf`, demandé, refusé par le serveur (erreur TLS, non contournée). La brochure ci-dessus couvre la même gamme.
- **Annonces** [74170](https://www.used-renault-trucks.fr/rigid-renault-trucks-d-74170) (D 210, 12 t, 2019, empattement 4 400, châssis Medium, roues de 19,5, hayon rétractable de 1,5 t) et [74130](https://www.used-renault-trucks.fr/rigid-renault-trucks-d-74130) (D 210, 10 t, 2018, empattement 3 500, châssis bas, roues de 17,5) : arrière, caisse, hayon, jantes. Photos du vendeur, licence inconnue, mesure seulement. L'annonce 74509 n'est plus en ligne.
- **Millésime** : ces deux exemplaires sont de la phase 1. Ils ne servent que pour les pièces communes ou de carrossier (caisse, châssis, feux arrière, jantes), jamais pour la face.
- **Écartés** : D Wide et Renault C, cabine de 2,3 m.

## Modèle (`tools/blender/blend_cars.py`, bloc `TR-BLOCK-BEGIN` … `TR-BLOCK-END`)

- `TrSkin`, `TrBou` : cabine et bouclier en surfaces continues, galbes ajustés par des puissances paires de la largeur (`_trp`) : pas d'ondulation aux zébrures. `TR_C` : contours relevés sur le plan. `hullfix_tr` : ouvertures réelles des vitres, de la calandre et des optiques.
- `tr_cabine`, `tr_calandre`, `tr_bouclier`, `tr_marchepied`, `tr_retros` : vitrages séparés, optiques d'angle à feux de jour, antibrouillards, marches ajourées, ailes, essuie-glaces, rétroviseurs principal, grand-angle et d'accostage sur bras.
- Bouclier anthracite, joues autour des optiques à la couleur de la cabine, comme sur la photo de la page 5 ; sa lèvre basse blanche n'est pas reprise.
- `tr_deflecteur` : déflecteur de pavillon et panneaux latéraux, pièce détachable `defl`.
- `tr_caisse`, `tr_arriere` : panneaux de 0,58 m galbés de 3 mm entre joints creux, cornières rivetées, porte latérale droite dans son joint, deux vantaux, crémones, pentures, bandes réfléchissantes, feux, hayon replié sous le châssis.
- `tr_chassis`, `rim_tr` : longerons, pont, réservoir, AdBlue, batteries, protection latérale, jantes acier à six goujons (d'après photos ; le plan en dessine huit).
- `tr_habitacle` : planche, combiné, volant à plat, deux sièges, tunnel moteur, cloison. Clé `intv` : visible dès Standard. Tablier reculé et planche amincie vers l'avant. Sous Godot, l'habitacle suit l'écrasement de la face (`SOFT_CAB` de `car_damage.gd`, `tr` seul) : rigide, la planche passait au travers de la tôle.
- Matières propres au modèle (`tralu`, `trgp`, `trmir`, `trseat`, `trdash`, `trdrl`) : le jeu web garde une seule matière par nom, tous véhicules confondus. `galva` et `cargo` restent partagées.
- Rétroviseur d'accostage nommé `accost`, rangé dans les pièces fixes : sous le nom `mir`, la vue cockpit de Godot en cachait la coque et laissait la glace seule.
- Portes, vantaux et hayon ne s'ouvrent pas, comme avant. Seuls les panneaux blancs se déforment avec la caisse ; pas de fond plein derrière les vantaux, il masquerait leur enfoncement.

## Recouvrement

Modèle xHigh contre le plan, 800 px/m. Silhouettes remplies, trous des bras de rétroviseurs compris ; pour la face, plan et modèle sont rendus symétriques avant comparaison ; bas exclu sous 0,34 m, roues et caisse exclues.

| Vue | IoU | Courbes : médiane | moyenne | sous 10 mm |
|---|---:|---:|---:|---:|
| Face de cabine | 99,17 % | 2,5 mm | 6,3 mm | 85,5 % |
| Profil de cabine | 98,74 % | 1,8 mm | 6,4 mm | 86,1 % |
| Dessus, bord avant seul | non mesuré | 7,2 mm | 10,0 mm | 67 % |
| Arrière | pas de plan | | | |

**Objectif de silhouette (98,5 %) atteint de face et de profil. Objectif de courbes (moyenne 3 mm, 90 % sous 10 mm) non atteint** dans l'ensemble. Pièces dans l'objectif : baie de pare-brise, antibrouillards, plaque, grille basse, aile, marches, feu de gabarit ; optiques et porte aussi, sauf leur médiane (2,5 et 3,5 mm pour 2). Pièces hors objectif, moyenne : traverse 26,6 mm, bas de marchepied 18,4, pavillon et dos 12,6, bouclier de profil 10,4, aile vue de face 9,5, joue de bouclier 8,4, verre 8,0, pare-brise de profil 7,6. Une partie de ces lignes sont des plis sans changement de matière, que la mesure par contours ne voit pas.

La caisse et l'arrière sont calés sur cotes et photos, sans plan : non certifiés.
