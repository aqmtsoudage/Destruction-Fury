# Alaska — suivi des 66 assets

Base : PR #367, révision `6bda727`. Inventaire initial : aucune validation visuelle nouvelle. Les nombres sont les triangles de la représentation éditeur existante, pas un budget de rendu jeu ni un objectif. Matériaux et budgets cibles restent à mesurer. Les défauts indiqués comme hypothèses attendent un rendu réel.

Sources communes : `tools/alaska_build.py`, `tools/gen_alaska.py`, extraction `tools/banque_alaska.py`, catalogue `docs/editeur/catalogue.json` et fichiers `docs/editeur/banque/`. Couleurs de sommets et atlas échantillonné dans l’éditeur ; matériaux jeu à inventorier par modèle. Identifiants, dimensions et poses à conserver. Sapins et rochers exclus.

Lots : 01 village ; 02 base ; 03 secours ; 04 commissaires ; 05 véhicules ; 06 neige et glace ; 07 contrôle final. Les éléments déjà retravaillés restent à vérifier, sans reprise présumée.

| Identifiant — nom | Banque / groupe | Lot | Statut, priorité et prochaine action | Triangles éditeur | Référence |
|---|---|---|---|---:|---|
| `refuge_aurores` — Refuge des Aurores | batiment / refuges | 07 | À vérifier · normale · conserver et contrôler cohérence | 17470 | #367 |
| `trappeur` — Cabane du trappeur | batiment / refuges | 07 | À vérifier · normale · conserver et contrôler cohérence | 2330 | #367 |
| `peche_rouge` — Abri de pêche rouge | batiment / refuges | 07 | À vérifier · normale · conserver et contrôler cohérence | 1868 | #367 |
| `peche_bleue` — Abri de pêche bleu | batiment / refuges | 07 | À vérifier · normale · conserver et contrôler cohérence | 1863 | #367 |
| `hotel_alpin` — Hôtel d’altitude | batiment / station | 01 | À reprendre · haute · rendu réel puis architecture | 859 | #367 |
| `chalet_01` — Chalet alpin 01 | batiment / station | 01 | À reprendre · haute · rendu réel puis architecture | 170 | #367 |
| `chalet_02` — Chalet alpin 02 | batiment / station | 01 | À reprendre · haute · rendu réel puis architecture | 282 | #367 |
| `chalet_03` — Chalet alpin 03 | batiment / station | 01 | À reprendre · haute · rendu réel puis architecture | 198 | #367 |
| `chalet_04` — Chalet alpin 04 | batiment / station | 01 | À reprendre · haute · rendu réel puis architecture | 170 | #367 |
| `chalet_05` — Chalet alpin 05 | batiment / station | 01 | À reprendre · haute · rendu réel puis architecture | 282 | #367 |
| `chalet_06` — Chalet alpin 06 | batiment / station | 01 | À reprendre · haute · rendu réel puis architecture | 198 | #367 |
| `chalet_07` — Chalet alpin 07 | batiment / station | 01 | À reprendre · haute · rendu réel puis architecture | 226 | #367 |
| `chalet_08` — Chalet alpin 08 | batiment / station | 01 | À reprendre · haute · rendu réel puis architecture | 282 | #367 |
| `chalet_09` — Chalet alpin 09 | batiment / station | 01 | À reprendre · haute · rendu réel puis architecture | 198 | #367 |
| `chalet_10` — Chalet alpin 10 | batiment / station | 01 | À reprendre · haute · rendu réel puis architecture | 170 | #367 |
| `chalet_11` — Chalet alpin 11 | batiment / station | 01 | À reprendre · haute · rendu réel puis architecture | 198 | #367 |
| `chapelle` — Chapelle du village | batiment / station | 01 | À reprendre · haute · rendu réel puis architecture | 218 | #367 |
| `exp_baraque` — Baraque d’expédition | industrie / expedition | 02 | À vérifier · normale · inspecter en jeu | 1200 | #367 |
| `exp_hangar` — Abri en tôle cintrée | industrie / expedition | 02 | À vérifier · normale · inspecter en jeu | 688 | #367 |
| `exp_antenne` — Antenne haubanée | industrie / expedition | 02 | À vérifier · normale · inspecter en jeu | 588 | #367 |
| `exp_cuves` — Cuves sur traverses | industrie / expedition | 02 | À vérifier · normale · inspecter en jeu | 260 | #367 |
| `exp_meteo` — Abri météo | industrie / expedition | 02 | À vérifier · normale · inspecter en jeu | 166 | #367 |
| `exp_traineau` — Traîneau d’expédition | industrie / expedition | 02 | À vérifier · normale · inspecter en jeu | 84 | #367 |
| `deneigeuse` — Chasse-neige | campement / secours | 05 | À vérifier · normale · finitions en jeu | 3454 | #367 |
| `dameuse` — Dameuse | campement / secours | 05 | À vérifier · normale · finitions en jeu | 4690 | #367 |
| `liaison` — 4×4 de liaison | campement / secours | 05 | À vérifier · normale · finitions en jeu | 2940 | #367 |
| `intervention` — 4×4 d’intervention | campement / secours | 05 | À vérifier · normale · finitions en jeu | 2940 | #367 |
| `motoneige` — Motoneige de secours | campement / secours | 05 | À vérifier · normale · finitions en jeu | 807 | #367 |
| `motoneige_rouge` — Motoneige rouge | campement / secours | 05 | À vérifier · normale · finitions en jeu | 767 | #367 |
| `poste` — Tente de secours équipée | campement / poste | 03 | À vérifier · normale · inspecter en jeu | 2816 | #367 |
| `commissaire1` — Commissaire 1 | campement / poste | 04 | À vérifier · normale · anatomie et pose en jeu | 921 | #349 / #367 |
| `commissaire2` — Commissaire 2 | campement / poste | 04 | À vérifier · normale · anatomie et pose en jeu | 902 | #349 / #367 |
| `commissaire3` — Commissaire 3 | campement / poste | 04 | À vérifier · normale · anatomie et pose en jeu | 902 | #349 / #367 |
| `commissaire4` — Commissaire 4 | campement / poste | 04 | À vérifier · normale · anatomie et pose en jeu | 924 | #349 / #367 |
| `commissaire5` — Commissaire 5 | campement / poste | 04 | À vérifier · normale · anatomie et pose en jeu | 924 | #349 / #367 |
| `commissaire6` — Commissaire 6 | campement / poste | 04 | À vérifier · normale · anatomie et pose en jeu | 924 | #349 / #367 |
| `commissaire7` — Commissaire 7 | campement / poste | 04 | À vérifier · normale · anatomie et pose en jeu | 921 | #349 / #367 |
| `commissaire8` — Commissaire 8 | campement / poste | 04 | À vérifier · normale · anatomie et pose en jeu | 902 | #349 / #367 |
| `commissaire9` — Commissaire 9 | campement / poste | 04 | À vérifier · normale · anatomie et pose en jeu | 902 | #349 / #367 |
| `table_secours` — Table de secours | campement / poste | 03 | À vérifier · normale · inspecter en jeu | 536 | #367 |
| `caisses_expedition` — Caisses d’expédition | campement / poste | 03 | À vérifier · normale · inspecter en jeu | 144 | #367 |
| `fut_bleu` — Fût bleu givré | campement / poste | 03 | À vérifier · normale · inspecter en jeu | 87 | #367 |
| `fut_rouge` — Fût rouge givré | campement / poste | 03 | À vérifier · normale · inspecter en jeu | 87 | #367 |
| `caisse_neige` — Caisse enneigée | campement / poste | 03 | À vérifier · normale · inspecter en jeu | 48 | #367 |
| `lisse_pont` — Garde-corps du pont à lanternes | campement / piste | 07 | À vérifier · normale · conserver et contrôler cohérence | 9386 | #367 |
| `mat_polaire` — Mât à huit projecteurs | campement / piste | 07 | À vérifier · normale · conserver et contrôler cohérence | 590 | #367 |
| `lanterne` — Lanterne du chemin | campement / piste | 07 | À vérifier · normale · conserver et contrôler cohérence | 232 | #367 |
| `arche_alaska` — Portail des aurores | campement / piste | 07 | À vérifier · normale · conserver et contrôler cohérence | 6459 | #367 |
| `toile_rafale` — Panneau Rafale | campement / signal | 07 | À vérifier · normale · conserver et contrôler cohérence | 3862 | #367 |
| `toile_boulon` — Panneau Boulon | campement / signal | 07 | À vérifier · normale · conserver et contrôler cohérence | 3861 | #367 |
| `toile_fracas` — Panneau Fracas | campement / signal | 07 | À vérifier · normale · conserver et contrôler cohérence | 3859 | #367 |
| `toile_klaxon` — Panneau Klaxon | campement / signal | 07 | À vérifier · normale · conserver et contrôler cohérence | 3862 | #367 |
| `toile_alaska` — Panneau Alaska | campement / signal | 07 | À vérifier · normale · conserver et contrôler cohérence | 3861 | #367 |
| `toile_depart` — Panneau Départ | campement / signal | 07 | À vérifier · normale · conserver et contrôler cohérence | 3862 | #367 |
| `drapeau0` — Drapeau 1 | campement / signal | 07 | À vérifier · normale · conserver et contrôler cohérence | 480 | #367 |
| `drapeau1` — Drapeau 2 | campement / signal | 07 | À vérifier · normale · conserver et contrôler cohérence | 480 | #367 |
| `drapeau2` — Drapeau 3 | campement / signal | 07 | À vérifier · normale · conserver et contrôler cohérence | 480 | #367 |
| `drapeau3` — Drapeau 4 | campement / signal | 07 | À vérifier · normale · conserver et contrôler cohérence | 480 | #367 |
| `congere_ouest` — Neige repoussée | glace / neige | 06 | À vérifier · normale · inspection en jeu avant correction | 912 | #354 / #355 / #367 |
| `congere_lac` — Congère de rive | glace / neige | 06 | À vérifier · normale · inspection en jeu avant correction | 1032 | #354 / #355 / #367 |
| `congere_est` — Crête ventée | glace / neige | 06 | À vérifier · normale · inspection en jeu avant correction | 1340 | #354 / #355 / #367 |
| `cascade_gelee` — Cascade gelée du ravin | glace / glacier | 06 | À vérifier · normale · inspection en jeu avant correction | 4561 | #354 / #355 / #367 |
| `serac` — Sérac isolé | glace / glacier | 06 | À vérifier · normale · inspection en jeu avant correction | 35 | #354 / #355 / #367 |
| `front` — Front de glacier | glace / glacier | 06 | À vérifier · normale · inspection en jeu avant correction | 392 | #354 / #355 / #367 |
| `banquise` — Bloc de banquise | glace / glacier | 06 | À vérifier · normale · inspection en jeu avant correction | 49 | #354 / #355 / #367 |
| `glacon` — Éclat de glace | glace / glacier | 06 | À vérifier · normale · inspection en jeu avant correction | 56 | #354 / #355 / #367 |

## Reprise du lot 01

1. Lire les entrées récentes du journal et les guides actuels. Faire des captures de référence réelles des 13 bâtiments et des vues de piste dans les deux moteurs, en conditions identiques.
2. Réaliser et critiquer un chalet témoin avant de décliner quatre architectures en onze modèles. Conserver les identifiants `hotel_alpin`, `chalet_01` à `chalet_11` et `chapelle`.
3. Régénérer les données et la banque selon `guides/editeur.md`, vérifier les lots inchangés et les reflets. Contrôler les plans, les performances et les autres arènes.
4. Documenter les budgets et matériaux mesurés, les défauts réellement observés et les résultats. Produire la planche à partir de rendus véritables ; ouvrir une PR après validation.

Aucun rendu, test de performance ou test sur iPhone physique n’a encore été effectué pour ce chantier.

## Essai du chalet 01 — en cours

Un premier essai non validé dans `station` ajoute bardage, fenêtres sur les faces aveugles et porche à `chalet_01`. [Comparaison de deux angles](alaska/chalet-01-etude.jpg) : rendu Three.js isolé du maillage de la banque, couleurs simplifiées, pas une capture du jeu. Avant : murs et pignons uniformes, faces aveugles, toit régulier. Essai : volume plus lisible, mais pignons et neige encore uniformes ; porche et raccords à affiner. Extraction éditeur 170 → 852 triangles ; impact réel et budget non mesurés. Ne pas décliner cet essai avant validation visuelle et performance.

La PR ouverte #368 remanie le catalogue des bâtiments et sépare les 16 modèles Alaska ; intégrer sa version finale sans dupliquer ou écraser ses changements. Les données générées du jeu et de l’éditeur n’ont pas encore été régénérées pour cet essai : la branche est un chantier incomplet, non livrable.
