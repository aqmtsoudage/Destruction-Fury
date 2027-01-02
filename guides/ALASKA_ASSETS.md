# Alaska — suivi des 66 assets

Inventaire unique des 66 modèles introduits par la PR #367. Les sapins et rochers disposent de leurs propres banques. Les PR #368 et #372 ont ensuite réorganisé la banque commune. Les mêmes identifiants sont proposés dans le catalogue dans chaque arène.

- **01** Village d’altitude. Hôtel, onze chalets, chapelle.
- **02** Base d’expédition. Baraques, antenne, cuves, abri et traîneau.
- **03** Matériel de secours. Tente, table, caisses, fûts et accessoires.
- **04** Commissaires. Anatomie, vêtements et poses.
- **05** Véhicules de secours et motoneiges. Finitions ciblées.
- **06** Congères, cascade et glace. Vérifier en jeu avant une éventuelle reprise.
- **07** Contrôle final des 66. Les modèles déjà validés servent de témoins et se conservent.

**Sources** : B = `tools/alaska_build.py`, G = `tools/gen_alaska.py`, E = `tools/banque_alaska.py`. V = `tools/alaska_village.py`. La palette lit `docs/editeur/catalogue.json` et les paquets de `docs/editeur/banque/`. « Éd. » compte les triangles dans le volume de l’éditeur. Pour les lots futurs, le budget jeu reste à confirmer à leur ouverture.

| Identifiant — nom | Banque / groupe | Lot | Source | Statut, priorité, défaut ou prochaine action | Triangles et matières | PR |
|---|---|---|---|---|---|---|
| `refuge_aurores` — Refuge des Aurores | batiment / refuges | 07 | `B.chalet / Refuge` | Validé historiquement · veille · conserver et contrôler en situation | Éd. 17470. Couleurs par sommet et atlas selon le modèle. | #327 / #367 |
| `trappeur` — Cabane du trappeur | batiment / maisons (GLB, PR #368) | 07 | `batiments_modeles.trappeur (palette), B.small_house (arène)` | Validé historiquement · veille · conserver et contrôler en situation | 114 triangles Low / 442 Standard / 1526 High / 2928 xHigh (GLB). Rondins, moellon, neige. | #364 / #368 / #367 |
| `peche_rouge` — Abri de pêche rouge | batiment / refuges | 07 | `B.small_house` | Validé historiquement · veille · conserver et contrôler en situation | Éd. 1868. Couleurs par sommet et atlas selon le modèle. | #364 / #367 |
| `peche_bleue` — Abri de pêche bleu | batiment / refuges | 07 | `B.small_house` | Validé historiquement · veille · conserver et contrôler en situation | Éd. 1863. Couleurs par sommet et atlas selon le modèle. | #364 / #367 |
| `hotel_alpin` — Hôtel d’altitude | batiment / station | 01 | `V.modele / B.station / E` | À vérifier · haute · galeries et ailes latérales. Contrôles de rendu et de performance du lot. | 1616 Low + 3988 High proche, éd. 5604. Bois, pierre, métal, neige, vitrages. | #367 / #369 |
| `chalet_01` — Chalet alpin 01 | batiment / station | 01 | `V.modele / B.station / E` | À vérifier · haute · rondins. Contrôles de rendu et de performance du lot. | 410 Low + 906 High proche, éd. 1316. Bois, pierre, métal, neige, vitrages. | #367 / #369 |
| `chalet_02` — Chalet alpin 02 | batiment / station | 01 | `V.modele / B.station / E` | À vérifier · haute · galerie. Contrôles de rendu et de performance du lot. | 412 Low + 1034 High proche, éd. 1446. Bois, pierre, métal, neige, vitrages. | #367 / #369 |
| `chalet_03` — Chalet alpin 03 | batiment / station | 01 | `V.modele / B.station / E` | À vérifier · haute · appentis. Contrôles de rendu et de performance du lot. | 496 Low + 1046 High proche, éd. 1542. Bois, pierre, métal, neige, vitrages. | #367 / #369 |
| `chalet_04` — Chalet alpin 04 | batiment / station | 01 | `V.modele / B.station / E` | À vérifier · haute · pignon. Contrôles de rendu et de performance du lot. | 504 Low + 942 High proche, éd. 1446. Bois, pierre, métal, neige, vitrages. | #367 / #369 |
| `chalet_05` — Chalet alpin 05 | batiment / station | 01 | `V.modele / B.station / E` | À vérifier · haute · galerie. Contrôles de rendu et de performance du lot. | 412 Low + 1012 High proche, éd. 1424. Bois, pierre, métal, neige, vitrages. | #367 / #369 |
| `chalet_06` — Chalet alpin 06 | batiment / station | 01 | `V.modele / B.station / E` | À vérifier · haute · rondins. Contrôles de rendu et de performance du lot. | 410 Low + 914 High proche, éd. 1324. Bois, pierre, métal, neige, vitrages. | #367 / #369 |
| `chalet_07` — Chalet alpin 07 | batiment / station | 01 | `V.modele / B.station / E` | À vérifier · haute · appentis. Contrôles de rendu et de performance du lot. | 496 Low + 1010 High proche, éd. 1506. Bois, pierre, métal, neige, vitrages. | #367 / #369 |
| `chalet_08` — Chalet alpin 08 | batiment / station | 01 | `V.modele / B.station / E` | À vérifier · haute · pignon. Contrôles de rendu et de performance du lot. | 504 Low + 966 High proche, éd. 1470. Bois, pierre, métal, neige, vitrages. | #367 / #369 |
| `chalet_09` — Chalet alpin 09 | batiment / station | 01 | `V.modele / B.station / E` | À vérifier · haute · galerie. Contrôles de rendu et de performance du lot. | 412 Low + 972 High proche, éd. 1384. Bois, pierre, métal, neige, vitrages. | #367 / #369 |
| `chalet_10` — Chalet alpin 10 | batiment / station | 01 | `V.modele / B.station / E` | À vérifier · haute · rondins. Contrôles de rendu et de performance du lot. | 410 Low + 866 High proche, éd. 1276. Bois, pierre, métal, neige, vitrages. | #367 / #369 |
| `chalet_11` — Chalet alpin 11 | batiment / station | 01 | `V.modele / B.station / E` | À vérifier · haute · appentis. Contrôles de rendu et de performance du lot. | 496 Low + 968 High proche, éd. 1464. Bois, pierre, métal, neige, vitrages. | #367 / #369 |
| `chapelle` — Chapelle du village | batiment / station | 01 | `V.modele / B.station / E` | À vérifier · haute · nef, abside, clocher et vitraux. Contrôles de rendu et de performance du lot. | 682 Low + 1110 High proche, éd. 1792. Bois, pierre, métal, neige, vitrages. | #367 / #369 |
| `exp_baraque` — Baraque d’expédition | industrie / expedition | 02 | `B.old_base` | À vérifier · normale · inspecter en jeu ; défaut spécifique à confirmer | Éd. 1200. Couleurs par sommet et atlas selon le modèle. | #367 |
| `exp_hangar` — Abri en tôle cintrée | industrie / expedition | 02 | `B.old_base` | À vérifier · normale · inspecter en jeu ; défaut spécifique à confirmer | Éd. 688. Couleurs par sommet et atlas selon le modèle. | #367 |
| `exp_antenne` — Antenne haubanée | industrie / expedition | 02 | `B.old_base` | À vérifier · normale · inspecter en jeu ; défaut spécifique à confirmer | Éd. 588. Couleurs par sommet et atlas selon le modèle. | #367 |
| `exp_cuves` — Cuves sur traverses | industrie / expedition | 02 | `B.old_base` | À vérifier · normale · inspecter en jeu ; défaut spécifique à confirmer | Éd. 260. Couleurs par sommet et atlas selon le modèle. | #367 |
| `exp_meteo` — Abri météo | industrie / expedition | 02 | `B.old_base` | À vérifier · normale · inspecter en jeu ; défaut spécifique à confirmer | Éd. 166. Couleurs par sommet et atlas selon le modèle. | #367 |
| `exp_traineau` — Traîneau d’expédition | industrie / expedition | 02 | `B.old_base` | À vérifier · normale · inspecter en jeu ; défaut spécifique à confirmer | Éd. 84. Couleurs par sommet et atlas selon le modèle. | #367 |
| `deneigeuse` — Chasse-neige | campement / secours | 05 | `B.plough` | À vérifier · normale · finitions en jeu ; défaut spécifique à confirmer | Éd. 3454. Couleurs par sommet et atlas selon le modèle. | #367 |
| `dameuse` — Dameuse | campement / secours | 05 | `B.snowcat` | À vérifier · normale · finitions en jeu ; défaut spécifique à confirmer | Éd. 4690. Couleurs par sommet et atlas selon le modèle. | #367 |
| `liaison` — 4×4 de liaison | campement / secours | 05 | `B.marshal_car` | À vérifier · normale · finitions en jeu ; défaut spécifique à confirmer | Éd. 2940. Couleurs par sommet et atlas selon le modèle. | #367 |
| `intervention` — 4×4 d’intervention | campement / secours | 05 | `B.marshal_car` | À vérifier · normale · finitions en jeu ; défaut spécifique à confirmer | Éd. 2940. Couleurs par sommet et atlas selon le modèle. | #367 |
| `motoneige` — Motoneige de secours | campement / secours | 05 | `B.snowmobile` | À vérifier · normale · finitions en jeu ; défaut spécifique à confirmer | Éd. 807. Couleurs par sommet et atlas selon le modèle. | #367 |
| `motoneige_rouge` — Motoneige rouge | campement / secours | 05 | `B.snowmobile` | À vérifier · normale · finitions en jeu ; défaut spécifique à confirmer | Éd. 767. Couleurs par sommet et atlas selon le modèle. | #367 |
| `poste` — Tente de secours équipée | campement / poste | 03 | `B.tent` | À vérifier · normale · inspecter en jeu ; défaut spécifique à confirmer | Éd. 2816. Couleurs par sommet et atlas selon le modèle. | #367 |
| `commissaire1` — Commissaire 1 | campement / poste | 04 | `B.person` | À vérifier · normale · anatomie et pose en jeu ; défaut spécifique à confirmer | Éd. 921. Couleurs par sommet et atlas selon le modèle. | #349 / #367 |
| `commissaire2` — Commissaire 2 | campement / poste | 04 | `B.person` | À vérifier · normale · anatomie et pose en jeu ; défaut spécifique à confirmer | Éd. 902. Couleurs par sommet et atlas selon le modèle. | #349 / #367 |
| `commissaire3` — Commissaire 3 | campement / poste | 04 | `B.person` | À vérifier · normale · anatomie et pose en jeu ; défaut spécifique à confirmer | Éd. 902. Couleurs par sommet et atlas selon le modèle. | #349 / #367 |
| `commissaire4` — Commissaire 4 | campement / poste | 04 | `B.person` | À vérifier · normale · anatomie et pose en jeu ; défaut spécifique à confirmer | Éd. 924. Couleurs par sommet et atlas selon le modèle. | #349 / #367 |
| `commissaire5` — Commissaire 5 | campement / poste | 04 | `B.person` | À vérifier · normale · anatomie et pose en jeu ; défaut spécifique à confirmer | Éd. 924. Couleurs par sommet et atlas selon le modèle. | #349 / #367 |
| `commissaire6` — Commissaire 6 | campement / poste | 04 | `B.person` | À vérifier · normale · anatomie et pose en jeu ; défaut spécifique à confirmer | Éd. 924. Couleurs par sommet et atlas selon le modèle. | #349 / #367 |
| `commissaire7` — Commissaire 7 | campement / poste | 04 | `B.person` | À vérifier · normale · anatomie et pose en jeu ; défaut spécifique à confirmer | Éd. 921. Couleurs par sommet et atlas selon le modèle. | #349 / #367 |
| `commissaire8` — Commissaire 8 | campement / poste | 04 | `B.person` | À vérifier · normale · anatomie et pose en jeu ; défaut spécifique à confirmer | Éd. 902. Couleurs par sommet et atlas selon le modèle. | #349 / #367 |
| `commissaire9` — Commissaire 9 | campement / poste | 04 | `B.person` | À vérifier · normale · anatomie et pose en jeu ; défaut spécifique à confirmer | Éd. 902. Couleurs par sommet et atlas selon le modèle. | #349 / #367 |
| `table_secours` — Table de secours | campement / poste | 03 | `B.medical_table` | À vérifier · normale · inspecter en jeu ; défaut spécifique à confirmer | Éd. 536. Couleurs par sommet et atlas selon le modèle. | #367 |
| `caisses_expedition` — Caisses d’expédition | campement / poste | 03 | `B.expedition_crates` | À vérifier · normale · inspecter en jeu ; défaut spécifique à confirmer | Éd. 144. Couleurs par sommet et atlas selon le modèle. | #367 |
| `fut_bleu` — Fût bleu givré | campement / poste | 03 | `B.supplies` | À vérifier · normale · inspecter en jeu ; défaut spécifique à confirmer | Éd. 87. Couleurs par sommet et atlas selon le modèle. | #367 |
| `fut_rouge` — Fût rouge givré | campement / poste | 03 | `B.supplies` | À vérifier · normale · inspecter en jeu ; défaut spécifique à confirmer | Éd. 87. Couleurs par sommet et atlas selon le modèle. | #367 |
| `caisse_neige` — Caisse enneigée | campement / poste | 03 | `B.supplies` | À vérifier · normale · inspecter en jeu ; défaut spécifique à confirmer | Éd. 48. Couleurs par sommet et atlas selon le modèle. | #367 |
| `lisse_pont` — Garde-corps du pont à lanternes | campement / piste | 07 | `B.bridge` | Validé historiquement · veille · conserver et contrôler en situation | Éd. 9386. Couleurs par sommet et atlas selon le modèle. | #367 |
| `mat_polaire` — Mât à huit projecteurs | campement / piste | 07 | `B.mast` | Validé historiquement · veille · conserver et contrôler en situation | Éd. 590. Couleurs par sommet et atlas selon le modèle. | #364 / #367 |
| `lanterne` — Lanterne du chemin | campement / piste | 07 | `B.path_lamp` | Validé historiquement · veille · conserver et contrôler en situation | Éd. 232. Couleurs par sommet et atlas selon le modèle. | #364 / #367 |
| `arche_alaska` — Portail des aurores | campement / piste | 07 | `B.arch` | Validé historiquement · veille · conserver et contrôler en situation | Éd. 6459. Couleurs par sommet et atlas selon le modèle. | #363 / #367 |
| `toile_rafale` — Panneau Rafale | campement / signal | 07 | `B.banners` | À vérifier · normale · conserver et contrôler cohérence ; défaut spécifique à confirmer | Éd. 3862. Couleurs par sommet et atlas selon le modèle. | #367 |
| `toile_boulon` — Panneau Boulon | campement / signal | 07 | `B.banners` | À vérifier · normale · conserver et contrôler cohérence ; défaut spécifique à confirmer | Éd. 3861. Couleurs par sommet et atlas selon le modèle. | #367 |
| `toile_fracas` — Panneau Fracas | campement / signal | 07 | `B.banners` | À vérifier · normale · conserver et contrôler cohérence ; défaut spécifique à confirmer | Éd. 3859. Couleurs par sommet et atlas selon le modèle. | #367 |
| `toile_klaxon` — Panneau Klaxon | campement / signal | 07 | `B.banners` | À vérifier · normale · conserver et contrôler cohérence ; défaut spécifique à confirmer | Éd. 3862. Couleurs par sommet et atlas selon le modèle. | #367 |
| `toile_alaska` — Panneau Alaska | campement / signal | 07 | `B.banners` | À vérifier · normale · conserver et contrôler cohérence ; défaut spécifique à confirmer | Éd. 3861. Couleurs par sommet et atlas selon le modèle. | #367 |
| `toile_depart` — Panneau Départ | campement / signal | 07 | `B.banners` | À vérifier · normale · conserver et contrôler cohérence ; défaut spécifique à confirmer | Éd. 3862. Couleurs par sommet et atlas selon le modèle. | #367 |
| `drapeau0` — Drapeau 1 | campement / signal | 07 | `B.flag` | À vérifier · normale · conserver et contrôler cohérence ; défaut spécifique à confirmer | Éd. 480. Couleurs par sommet et atlas selon le modèle. | #367 |
| `drapeau1` — Drapeau 2 | campement / signal | 07 | `B.flag` | À vérifier · normale · conserver et contrôler cohérence ; défaut spécifique à confirmer | Éd. 480. Couleurs par sommet et atlas selon le modèle. | #367 |
| `drapeau2` — Drapeau 3 | campement / signal | 07 | `B.flag` | À vérifier · normale · conserver et contrôler cohérence ; défaut spécifique à confirmer | Éd. 480. Couleurs par sommet et atlas selon le modèle. | #367 |
| `drapeau3` — Drapeau 4 | campement / signal | 07 | `B.flag` | À vérifier · normale · conserver et contrôler cohérence ; défaut spécifique à confirmer | Éd. 480. Couleurs par sommet et atlas selon le modèle. | #367 |
| `congere_ouest` — Neige repoussée | glace / neige | 06 | `G.peripheral_snow` | À vérifier · normale · inspection en jeu avant correction ; défaut spécifique à confirmer | Éd. 912. Couleurs par sommet et atlas selon le modèle. | #354 / #355 / #367 |
| `congere_lac` — Congère de rive | glace / neige | 06 | `G.peripheral_snow` | À vérifier · normale · inspection en jeu avant correction ; défaut spécifique à confirmer | Éd. 1032. Couleurs par sommet et atlas selon le modèle. | #354 / #355 / #367 |
| `congere_est` — Crête ventée | glace / neige | 06 | `G.peripheral_snow` | À vérifier · normale · inspection en jeu avant correction ; défaut spécifique à confirmer | Éd. 1340. Couleurs par sommet et atlas selon le modèle. | #354 / #355 / #367 |
| `cascade_gelee` — Cascade gelée du ravin | glace / glacier | 06 | `G.icefall` | À vérifier · normale · inspection en jeu avant correction ; défaut spécifique à confirmer | Éd. 4561. Couleurs par sommet et atlas selon le modèle. | #354 / #355 / #367 |
| `serac` — Sérac isolé | glace / glacier | 06 | `G.calving_front` | À vérifier · normale · inspection en jeu avant correction ; défaut spécifique à confirmer | Éd. 35. Couleurs par sommet et atlas selon le modèle. | #354 / #355 / #367 |
| `front` — Front de glacier | glace / glacier | 06 | `G.calving_front` | À vérifier · normale · inspection en jeu avant correction ; défaut spécifique à confirmer | Éd. 392. Couleurs par sommet et atlas selon le modèle. | #354 / #355 / #367 |
| `banquise` — Bloc de banquise | glace / glacier | 06 | `G.thin_ice, extraction E.neige` | À vérifier · normale · inspection en jeu avant correction ; défaut spécifique à confirmer | Éd. 49. Couleurs par sommet et atlas selon le modèle. | #354 / #355 / #367 |
| `glacon` — Éclat de glace | glace / glacier | 06 | `G.thin_ice, extraction E.neige` | À vérifier · normale · inspection en jeu avant correction ; défaut spécifique à confirmer | Éd. 56. Couleurs par sommet et atlas selon le modèle. | #354 / #355 / #367 |

## Géométrie du village

Le chalet 01 a servi à comparer les ouvertures, la charpente et le contact avec le sol sous deux angles avant de décliner les quatre familles. Les raccords du porche et des pignons, le soubassement et la neige de rive ont été repris. Le village utilise une fiche locale par identifiant. `alaska_village.modele` fournit deux maillages sans pose ni éclairage, puis `station` applique les coordonnées, le cap et l’échelle historiques. L’éditeur utilise les mêmes maillages avant placement.

Les couleurs par sommet reçoivent le grain de bois, de pierre et de neige en High sur ordinateur. Les fenêtres utilisent la matière lumineuse du paysage, sans lumière dynamique supplémentaire. Le volume de base reste dans le lot lointain. Le lot détaillé ajoute au plus un dessin dans les deux moteurs, en High et xHigh sur ordinateur et à moins de 124 m. Les 13 emprises, hauteurs, rayons, pivots et identifiants historiques sont conservés. Les vignettes de la station rendent ces triangles avec un test de profondeur. Le tri approché de l’ancienne miniature pouvait dessiner la sous-face après la neige et simuler une ouverture, y compris sur les refuges déjà validés. Le volume dans l’éditeur et les captures en jeu permettent de distinguer ce défaut d’affichage de la géométrie.

## Vérification

[Planche HD des treize bâtiments](alaska/planche-lot-01.jpg). Le jour éclaire les maillages isolés en studio. Les vues de jeu sont prises dans les deux ambiances de l’arène, crépuscule et nuit polaire. Le banc de rendu a aussi chargé la scène Web High et capturé le village la nuit à 960 × 540 sans erreur de page. La capture par caméra libre ne mesure pas un temps d’image. Le test Web xHigh reste non concluant sur SwiftShader.

| Profil logiciel à la caméra de piste | Appels avant → après | Primitives avant → après | Tampons du moteur | Temps par image |
|---|---:|---:|---:|---:|
| Godot Low, llvmpipe, 960 × 540 | 56 → 56 | 587 563 → 591 372 | 87 956 702 → 88 208 580 octets | 535 → 515 ms |
| Web Low mobile, SwiftShader, fenêtre 960 × 540 | 51 → 51 | 405 389 → 409 198 | 1 217 548 → 1 405 013 octets (lot du panorama) | 924 → 989 ms |

Godot : médiane de sept images, deux sessions, charge variable. Textures : 165 640 234 octets dans les deux scènes. Chargement du banc : 45,1 s avant et 34,7 s après. Les écarts de temps n’établissent pas un gain matériel. Web : sept mesures pour chaque état dans la même scène figée, avec alternance du lot, temps synchronisé par lecture d’un pixel. Les séries se recouvrent et la médiane mesurée augmente de 65 ms. 40 textures Web dans les deux états. Le preset applique sa résolution interne Low d’origine. Le navigateur a vérifié le profil mobile Low et l’éditeur au toucher simulé. L’appareil physique et le rendu natif Godot Mobile restent à vérifier.

```sh
python3 tools/gen_alaska.py
python3 tools/gen_banque_editeur.py batiment_alaska
python3 tools/regression/alaska_village.py <dossier-témoin>
THREE_JS=/chemin/three.min.js SERIE=1 node tools/regression/editeur_web.js
```

Le témoin doit contenir `alaska_decor.bin` et la paire `batiment_alaska.json/.bin.gz` de la base `ea0485f`. Le contrôle compare les attributs des triangles du décor hors du village, les modèles voisins de la banque et la parité des deux moteurs. Le test de l’éditeur suit aussi les 66 décors en volume et vérifie leur aller-retour. Le banc de conduite Web Low sur `jp` vérifie 14 659 points de relief, 8 160 cases, la montée, le ravin et le pont. Écart de relief maximal 0,113 mm, pont franchi en 1,9 s avec 3 cm d’écart et sans perte de vie. Le banc Godot conserve 21 véhicules à transmission intégrale admis, 37 refusés et une grille valide.
