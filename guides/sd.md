# Paquebot (sd)

Dodge Challenger SRT Hellcat de 2015 à 2023, caisse étroite, volant à gauche. V8 6,2 l à compresseur en long à l'avant, boîte automatique à huit rapports, propulsion. Catégorie Voitures. Aucun logo ni nom de marque : tête de chat à cornes et lettrages inventés.

**Choix du propriétaire** : quatre phares identiques. Sur la vraie voiture, le feu intérieur gauche est creux et sert de prise d'air.

## Sources

- **Caisse et cotes** : entrée « Paquebot (sd) » du 22 décembre 2026 dans `log.md`.
- **Moteur** : [Mobility Engineering (SAE)](https://www.mobilityengineeringtech.com/component/content/article/41373) (compresseur à vis de 2 380 cm³, échangeurs dans le compresseur, entraînement 2,36:1, papillon de 92 mm, boîte à air à deux entrées, bloc en fonte, boîte à huit rapports), [WardsAuto](https://www.wardsauto.com/news/archive-wards-hemi-hellcat-engine-fully-loaded/785679/) (compresseur mené par l'avant du vilebrequin, circuit d'eau séparé, culasses en aluminium), [communiqué du constructeur](https://media.stellantisnorthamerica.com/newsrelease.do?id=15662) (prise d'air par le feu gauche, deux extracteurs de capot), [Optima](https://www.optimabatteries.com/experience/blog/2015-dodge-challenger-battery) (batterie dans le coffre, à droite, sous le plancher).
- **Habitacle** : photos de presse du constructeur, 2015 et après, et même communiqué. Mesurées, jamais versées au dépôt.

**Estimé, non confirmé** : couleur du bloc (fonte sombre), place exacte des accessoires, bocaux et boîtier de fusibles, cheminement des durites et du faisceau, profondeur des creux de garniture.

## Modèle

`tools/blender/blend_cars.py`, à la fin du bloc `SD`, et fiche `sd`.

| Fonction | Rôle |
|---|---|
| `SdChamp` | peau de la caisse en tables (`fl` flanc, `T` dessus, `av`, `ar`) : chaque paroi s'arrête à quelques millimètres sous la tôle |
| `sd_coque` | tablier, auvent, plancher, tunnel, joues, bas de caisse, quatre passages de roue, cloison arrière |
| `sd_demibloc` | flancs du compartiment, longerons, tours d'amortisseur, face avant et traverse |
| `sd_cadres`, `sd_coffre` | feuillures de porte et pieds de pare-brise ; coffre garni, gouttière du couvercle, plage arrière |
| `sd_porte`, `sd_volet` | garnitures de porte ; dessous du couvercle de coffre et du capot |
| `sd_moteur` | V8 à 90°, compresseur à vis dans le V, papillon et boîte à air à gauche, courroies, collecteurs, boîte, radiateur et ventilateur, circuits d'eau, climatisation, servofrein, fusibles |
| `sd_dash`, `sd_volant`, `sd_console`, `sd_sellerie`, `sd_garnitures`, `sd_divers`, `sd_pilote` | habitacle noir à cuir rouge, réunis par `sd_habitacle` |
| `sd_caches`, `sd_capar`, `sd_enveloppe`, `SD_LID`, `SD_LAT` | faces jamais vues ôtées, contours de découpe des ouvrants |

- **Pas de batterie dans le compartiment** : elle est dans le coffre, sous le plancher. Les bornes de secours sont modelées sous le capot.
- **Pas de frein à main au centre** : le frein de stationnement est une pédale, à gauche.
- **Habitacle rattaché à la caisse** : `tient` envoie `dash`, `seat`, `stw`, `stcol`, `drv` et `helm` vers `int` sans ouvrant, comme `rd`.
- **Vue cockpit** : `hab_sd.glb`, fiche `sd` de `habitacle_ck.py`. Trois pièces changent quand l'outil construit l'habitacle (`'CK_OUT' in globals()`) : jante ronde, glace du rétroviseur en `chrome`, poignée en T raccourcie.

- **Coffre** : `lid` va avec un groupe `trunkin` (tapis et bras de charnière). Sans lui, le jeu enfonce la tôle du couvercle dans le coffre au lieu de la percer.
- **Baguette sous la vitre** : matière « trim.bande », rattachée à la porte par `tient`. Son envers est rangé dans `porte` ; il la déborde de 4 à 7 mm, 3 mm au pied de montant. Sans ce débord, un jour reste au ras du verre.

- **Façade avant** : le cache noir au-dessus du radiateur est dans la coque, pas dans `moteur`. Rigide, il était traversé par la tôle au choc avant (`enfoncement.tscn`, « tôle dans le bloc »).
- **Bas de porte et seuil** : la découpe descend 2 cm sous le bas de porte et le seuil est noir ; sinon des pointes de peinture restent en dents de scie.
- **Planche de bord** : bandeau graphite d'un seul tenant (`sd_graph`), de l'aérateur gauche à l'écran.

## Contrôle mesuré

| | Standard avant | Standard après | xHigh avant | xHigh après |
|---|---:|---:|---:|---:|
| Triangles | 49 947 | 49 999 | 107 920 | 148 869 |
| Objets | 57 | 55 | 57 | 55 |
| Matières | 29 | 25 | 29 | 25 |
| Paquet web | 463 ko | 486 ko | 942 ko | 1 329 ko |
| `.glb` Godot | 2 027 ko | 2 403 ko | 3 736 ko | 5 553 ko |

Parts en xHigh : moteur 16 942, habitacle 18 100 environ, enveloppe et garnitures de porte 8 900 environ. La réserve au-delà de 150 000 n'a pas servi. Vue cockpit : 13 565 triangles, 287 ko compressés. Silhouettes, avant et après : recouvrement de 0,999 en Standard et 1,000 en xHigh.

### Étanchéité

`etancheite_web.js`, tirages 4242, 1111 et 7777, le plus mauvais des trois. En millièmes : depuis l'habitacle / depuis dehors / meuble ou pilote devant la tôle.

| État | Standard | xHigh |
|---|---:|---:|
| neuf | 0,00 / 0,00 / 0,00 | 0,00 / 0,00 / 0,00 |
| capot | 0,00 / 0,00 / 0,00 | 0,01 / 0,00 / 0,00 |
| hayon | 0,00 / 0,00 / 0,00 | 0,00 / 0,00 / 0,00 |
| portes | 0,00 / 0,00 / 0,00 | 0,00 / 0,00 / 0,00 |
| ailes | 0,00 / 0,00 / 0,00 | 0,00 / 0,00 / 0,00 |
| nu | 0,00 / 0,01 / 0,00 | 0,00 / 0,00 / 0,00 |
| avant | 0,01 / 0,01 / 0,00 | 0,00 / 0,01 / 0,00 |
| gros | 0,01 / 0,01 / 0,00 | 0,00 / 0,01 / 0,00 |
| coin | 0,00 / 0,03 / 0,00 | 0,01 / 0,05 / 0,00 |
| tonneau | 0,01 / 0,01 / 0,00 | 0,03 / 0,00 / 0,00 |
| arriere | 0,00 / 0,00 / 0,00 | 0,00 / 0,00 / 0,00 |
| cote | 0,00 / 0,01 / 0,00 | 0,00 / 0,00 / 0,00 |
| epave | 0,03 / 0,00 / 0,00 | 0,06 / 0,00 / 0,00 |

78 essais sur 78. Avant : 951 à 983 ‰ depuis l'habitacle en Standard (tirage 4242, cinq états, refus « coque non modelée » contourné).

### Autres bancs

- Web, OK : `vitres_portes`, `mains_web`, `miroirs_web`, `pilote_web`, `enfoncement_web` en Standard (bloc à 100 %, recul 5 cm), `lots_web`, `chassis_web`, `echappement_web`, `test_web_vehicle_packages.js`, `test_dfv_packages.py`, VIDE à 0 morceau dans les deux qualités.
- Godot, OK : `mains`, `miroirs`, `pilote`, `cockpit_fit`, `cockpit_match`, `enfoncement` (0,2 cm d'écart avec le web), `crush_box`, `roof_crush`, `lots`, `echappement`, `vitres_portes`, VIDE à 0 morceau.
- `WHEELCLASH` 0 ; moteur : aucun croisement avec le capot, la face avant ni la caisse.
- Faces vues de dos, 500 000 rayons depuis dehors : 0,5 %, toutes derrière une vitre ou une grille (garnitures à face simple) ; depuis l'habitacle, 0,1 % (joints de pavillon). Capot entièrement ôté : 4,8 % ; couvercle de coffre ôté : 2,5 % (l'essai enlève aussi la doublure, le jeu non).

### Coût

Web, rendu logiciel SwiftShader sur quatre cœurs, sans carte graphique (valeur relative), City, huit exemplaires, 960 × 540, 24 images, trois passes alternées. Mesuré avant les dernières retouches (moins de 400 triangles d'écart).

| | Avant | Après | Écart |
|---|---:|---:|---:|
| Image, Standard | 1 185 ms | 1 304 ms | +10 % |
| Image, xHigh | 3 525 ms | 3 620 ms | +2,7 % |

En Standard, la troisième passe « après » chevauchait un autre calcul ; sans elle, +7 %. Chargement en xHigh : 43 à 54 s avant, 45 à 48 s après, préparation du jeu comprise ; Standard, environ 6 s dans les deux cas.

## Manques du code commun

- **Jante de la vue cockpit** : toujours ronde (`tore` de `habitacle_ck.py`). Le méplat bas n'existe que sur le volant vu de dehors. Correction proposée : un rayon par angle, lu aussi par la loi des mains (`brLaw`, `CarArms`).
- **Pommeau de la vue cockpit** : `du_levier` ne détache que ce qui tient dans un cône de 36 mm de rayon au sommet. Une poignée en T entière laisse ses bouts dans la planche. Correction proposée : un rayon de pommeau dans la fiche.
- **`enfoncement_web.js q=3`** : « flanc, choc moyen trop profond », 9 cm pour 8 admis. La révision de départ échoue à l'identique, comme `g1`, `ht` et `sp`.

## Limites

- Temps d'image sur carte graphique, iPhone et Mac réels : non mesuré.
- Quatre phares identiques, au choix du propriétaire.
