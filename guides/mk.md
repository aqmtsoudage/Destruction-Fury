# Titan · mk

4x4 quatre portes (Ford Bronco 4 portes, sixième génération U725, 2021 à 2024), finition Outer Banks sur roues de 18 pouces, volant à gauche, transmission intégrale, V6 2,7 l biturbo de 330 ch, boîte automatique à dix rapports. Aucune marque ni emblème réel.

## État

Jouable sur Web et Godot de Low à xHigh. Extérieur fermé : [journal](../log.md), entrées `mk` du 22 décembre 2026. Coque étanche, moteur, habitacle et vue cockpit : 29 décembre 2026, méthode de la [consigne](../tools/blender/prompts/vehicule-de-reference.md), géométrie propre.

| Qualité | Triangles | Objets | Matières | DFV gzip (octets) | GLB (octets) | WHEELCLASH |
|---|---:|---:|---:|---:|---:|---:|
| Standard, avant | 29 955 | 69 | 31 | 237 037 | 1 413 464 | 0 |
| Standard | 36 774 | 55 | 24 | 338 725 | 1 989 144 | 0 |
| xHigh, avant | 133 453 | 69 | 31 | 883 672 | 4 553 232 | 0 |
| xHigh | 165 638 | 55 | 24 | 1 226 875 | 6 218 436 | 0 |

Vue cockpit : `hab_mk.glb`, 10 688 triangles (212 500 octets en gzip pour le web).

Répartition des triangles exportés (paquet DFV, avant → après) :

| Partie | Standard | xHigh |
|---|---:|---:|
| Caisse | 3 881 → 3 806 | 81 248 → 79 436 |
| Détails extérieurs et anciennes doublures | 23 354 → 19 447 | 47 145 → 39 670 |
| Feux | 1 144 → 1 144 | 2 864 → 2 864 |
| Habitacle et garnitures de porte | 1 140 → 4 585 | 2 196 → 21 117 |
| Coque étanche, capot et porte de coffre | 0 → 4 876 | 0 → 11 995 |
| Moteur | 0 → 2 916 | 0 → 10 556 |

En xHigh, les 15 600 triangles environ au-delà de 150 000 vont à l'habitacle, au moteur et à la coque ; la caisse visible n'a pas changé (le noir du bas de la face arrière compte avec le hayon).

## Moteur

V6 à 60 degrés de 2 694 cm³ (EcoBoost « Nano »), 24 soupapes, injection, deux turbos (un par banc, bas sur les flancs), échangeur air-air à l'avant, longitudinal à l'avant, boîte 10R60 à dix rapports. Sources : [fiche technique Ford 2022](https://www.fromtheroad.ford.com/content/dam/fordmediasite/us/en/library/2022/specs/2022-Ford-Bronco-Technical-Specifications.pdf), [boîte 10R60, Ford Authority](https://fordauthority.com/2021/07/2021-ford-bronco-will-feature-10r60-transmission-from-ford-explorer), [auto-data](https://www.auto-data.net/en/ford-bronco-vi-four-door-2.7-ecoboost-v6-310hp-4x4-automatic-40692), [entretien sous le capot, The Bronco Nation](https://thebronconation.com/maintenance-locations-under-the-hood-2021-ford-bronco/), [baie 2,7 l, Mishimoto](https://www.mishimoto.com/engineering/2022/07/2021-ford-bronco-performance-intake-kit-rd-part-6-abt-mmai-br27-21).

- Implantation d'après la vue de dessus du manuel Ford (2,3 l, baie voisine) : batterie et boîte à fusibles à gauche, servofrein au tablier à gauche, filtre à air et vases à droite.
- **Estimé** : cotes du cache et des accessoires, cheminement des durites d'air et place des turbos (aucune cote publiée, aucune vue de dessus du 2,7 l trouvée).
- Données de jeu inchangées et cohérentes avec ce moteur (`cyl` 6, 330 ch, 563 Nm, `awd`).
- Tablier à 1,0055 m de l'origine (`tab`).

## Habitacle

D'après des photos d'une Outer Banks **deux portes** 2021 à volant à gauche (Capital One) : aucune photo de l'intérieur quatre portes n'a été trouvée.

- Planche à dessus plat, combiné (compteur à aiguille et jauge, écran avec compte-tours), écran central entre deux aérateurs verticaux, bandeau argent, poignées aux deux bouts, rangée d'interrupteurs, commandes de chauffage.
- Console haute : sélecteur à poignée, molette des modes, porte-gobelets, accoudoir, lève-vitres, poignée côté passager ; pédales, tapis, rétroviseur.
- Sièges en vinyle noir à empiècements de cuir fauve, ceintures, pare-soleil, console de pavillon, arceau et sacoches de poignées.
- **Estimé** : banquette 60/40 et garnitures des portes arrière.

## Modèle

`tools/blender/blend_cars.py`, bloc `MK-BLOCK` / `MK-BLOCK-END` :

- `mk_coque`, `mk_doublure`, `mk_capot`, `mk_volet` : coque étanche, ciel tiré de la caisse, dessous du capot, porte de coffre.
- `mk_portes`, `mk_sieges`, `mk_planche`, `mk_console`, `mk_volant`, `mk_plafond`, `mk_pilote` : habitacle.
- `mk_moteur` : V6 (objet `moteur`) ; radiateur, ventilateurs, échangeur, filtre, batterie et vases (coque, ils s'écrasent).
- `mk_bas_volet` : le noir du bas de la face arrière passe au hayon au-dessus du joint (le découpage du jeu ne prend que la peinture).
- Rétroviseurs : la coque et la glace ont la même matière, la face arrière de la coque reste un cadre pour que le jeu prenne la glace.
- Garnitures de porte en groupe `static` dans les deux qualités : un groupe `int` n'est pas percé aux vitres (`tools/open_windows.py`).
- `mk_ceinture` : le bandeau noir au bas des vitres part avec sa porte.
- Combiné : un compteur à aiguille à gauche, écran à droite avec compte-tours en barres ([Bronco Nation](https://thebronconation.com/the-instrument-cluster-of-the-2021-ford-bronco/)).
- `mk_cache` : retrait des doublures communes, pieds des barres de toit arasés sous la tôle, ressorts arrière, `mur` mesuré à part (toit en vinyle noir).

Vue cockpit : fiche `mk` de `tools/blender/habitacle_ck.py`, clé `hab` dans les deux jeux.

## Contrôles

Étanchéité : `etancheite_web.js` à OK en q=1 et q=3 sur les tirages 4242, 1111 et 7777. Le choc `coin` est le plus juste (maximum 0,1 ‰ vu de dehors) : joué seul en q=1 sur d'autres tirages, il a donné jusqu'à 0,14 ‰.

## Pièges rencontrés

- Découpe des ailes : sa ligne haute passe devant le pied de pare-brise ; plus en arrière, l'aile arrachée emporte le coin d'auvent et la planche de bord se voit du dehors.
- `lat` : chaque ligne commence par le genre puis le seuil de largeur ; sans le seuil, le découpage des ouvrants échoue sous Godot sans erreur sur le web.
- Tablier : le choc écarte la face peinte de l'insonorisant et enfonce le pied avant ; ses deux bords et la tranche du tablier sont fermés jusqu'à la tôle.
- `fusmat` : ne pas fondre la matière `helmet`, le jeu place le pilote commun d'après elle.
- Les tiges de rétroviseur se nomment `arm`, comme les bras du pilote : elles sont renommées avant l'export.
