# Duchesse · rr

Grand SUV de luxe de 2022 à 2024, empattement court (Range Rover L460 D350) : diesel 3.0 à six cylindres en ligne longitudinal à l'avant, deux turbos, hybridation légère 48 V, transmission intégrale, boîte à huit rapports, volant à gauche. Catégorie SUV.

Surnom « Rance Rover » ; aucun logo sur le volant, les instruments ni le moteur.

## État

Jouable sur Web et Godot de Low à PC. Capot, portes, ailes, pare-chocs et hayon s'arrachent. Habitacle fermé, moteur et intérieur modelés le 29 décembre 2026, sur la méthode de [La Gouaille](g1.md).

| Qualité | Triangles (avant) | Objets | Matières | WHEELCLASH |
|---|---:|---:|---:|---:|
| Standard | 51 888 (39 636) | 55 | 22 | 0 |
| xHigh | 133 157 (84 354) | 55 | 22 | 0 |

Standard : 1 888 triangles sur la tolérance de 2 000, pour la coque, le moteur et l'habitacle, visibles par les vitres et les ouvrants arrachés.

xHigh : moteur 19 610, coque 15 522, intérieur 16 051 (1 980 avant) ; sous les 150 000 visés.

Vue cockpit : `hab_rr.glb`, chargée seulement pour le véhicule du joueur.

## Références

- **Cotes et carrosserie** : entrées `rr` de [log.md](../log.md).
- **Moteur D350** : Ingenium 3.0 I6, deux turbos séquentiels, 48 V ([fiche technique JLR](https://media.jlr.com/range-rover/en/tech-specs) ; [dossier Ingenium diesel](https://cdn.uc.assets.prezly.com/fda5a695-bb92-4630-932b-c9ab6780b298/-/inline/no/New%20Straight-Six%20Ingenium%20Diesel%20Engine_150720.pdf) ; [communiqué JLR 48 V](https://media.jlr.com/corporate/news/2020/07/new-48v-mild-hybrid-diesel-joins-plug-electric-range-rover)).
- Photos hors dépôt. **Estimés** : côtés de l'admission et de l'échappement, hauteur du démarreur-alternateur 48 V, échangeur eau-air.
- **Données de jeu** : `cyl` 6, `diesel`, `drive` awd conformes au vrai véhicule ; rien n'est changé.

## Modèle

`tools/blender/blend_cars.py`, blocs `RR-COQUE`, `RR-MOTEUR`, `RR-INT`, `RR-HAB` :

- `rr_coque`, `rr_doublure`, `rr_capot_dessous` : tablier, auvent, plancher, tunnel, seuils, cadres de porte, passages de roue, coffre et cadre de hayon. Clés `tient`, `capot`, `hcb`, `hcr`, `gate`, `gaten`, `intv`, `fusmat`.
- `rr_moteur`, `rr_baie` : bloc, culasses, admission, collecteurs, turbos, courroies, boîte, radiateur et ventilateur, batterie, durites et faisceaux.
- `rr_planche`, `rr_volant`, `rr_console`, `rr_sieges`, `rr_portes`, `rr_divers` : planche à combiné numérique et grand écran central, volant à deux branches, console à sélecteur, sièges avant et banquette, garnitures, ciel, tablette.
- `tient` déclare `dash`, `seat`, `stw`, `stcol` et le pilote sur la caisse : ils ne partent pas avec une porte.
- `rr_sous_tole` ramène sous la carrosserie tout sommet intérieur qui la dépasse ; `rr_fendre` coupe la laque arrière au joint du hayon.
- Vue cockpit : fiche `rr` de `tools/blender/habitacle_ck.py`, clé `hab` dans les deux jeux.

## Limites connues

- Surfaces confondues restantes sur le cadre de calandre et le jonc arrière (déjà sur `main`).
- Porte arrachée et très déformée : étirée (code commun, `supBuild`/`drop` de `docs/index.html`, déjà sur `main`).
- Vitre de porte brisée : des éclats en dents de scie restent sur la caisse (maillage vitre du jeu).
- Fidélité restante vue en relecture : cache moteur (échancrure, nervures), barre anti-rapprochement en tube, boutons du volant, combiné à deux petits cadrans au lieu d'un écran large, baie moteur peinte au lieu de plastique noir, moquette trop claire.
