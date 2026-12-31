# Tribu · mv

Coupé quatre places d'après la Ford Mustang GT S650 (2024) : V8 5,0 l atmosphérique à double admission, propulsion, boîte manuelle à six rapports, volant à gauche, finition noire à surpiqûres claires. Aucun logo ni nom de marque : bison sur la calandre et TRIBU sur le hayon.

## Références

- Cotes : longueur 4 811 mm, largeur 1 916 mm, empattement 2 719 mm, voies 1 575 et 1 643 mm. [Plan coté](https://www.dimensions.com/element/ford-mustang-7th-gen).
- Extérieur : photos [Auto Express](https://images.autoexpress.co.uk/autoexpress/2024/05/New%20Ford%20Mustang%20GT%202024-2.jpg) et [Motor1](https://cdn.motor1.com/images/mgl/3WA8EY/s1/2024-ford-mustang-gt-exterior.jpg).
- Intérieur : [photos Jalopnik](https://jalopnik.com/new-2024-ford-mustang-gt-ecoboost-s650-photos-interior-1849537000).
- Compartiment moteur : [Test Driven, sous le capot de la Mustang GT 2024](http://testdriven.tv/2023/10/under-the-hood-2024-ford-mustang-gt/), [Wikipédia](https://en.wikipedia.org/wiki/Ford_Mustang_(seventh_generation)).

Les photos restent hors dépôt.

## Modèle

`tools/blender/blend_cars.py`, bloc `MV-BEGIN` / `MV-END`.

- Carrosserie : surface implicite `mv_f`, pièces posées par `MvKit`.
- Coque étanche : `mv_cloisons`, `mv_demibloc`, `mv_cadres`, `mv_coffre`, `mv_volet`, `mv_porte`. `mv_rentre` la garde sous la tôle, `mv_derriere` la garde derrière les optiques et le fond d'arche, `mv_dedans` rentre les garnitures sous la tôle, `mv_cuves` ferme le dessus des boîtiers de phare, `mv_decale` écarte les faces confondues.
- Moteur (`mv_moteur`, `mv_dessus`) : V8 à 90° en long à l'avant, deux culasses à double arbre, huit bobines, deux papillons, deux boîtes à air derrière la calandre, accessoires et courroie, radiateur et ventilateur, boîte manuelle, liquide de frein côté conducteur, batterie et fusibles côté passager, barre entre les tours.
- Habitacle (`mv_garnitures`, `mv_sieges`, `mv_planche`, `mv_volant`, `mv_console`, `mv_divers`, `mv_pilote`) : dalle unique à combiné à aiguilles (8 000 tr/min, 160 mph) et écran central, volant à méplat, levier à boule, frein à main à levier, deux sièges avant et banquette.
- Vue cockpit : fiche `mv` de `tools/blender/habitacle_ck.py`, fichier `hab_mv.glb`, clé `hab` dans les deux jeux.

## Estimé

Positions et formes des accessoires moteur, longueur du bloc (0,96 à 1,46 m devant le centre), dessous de planche, garnitures de coffre, plancher et passages de roue : d'après photos ou par construction, sans cote publiée.

## Budget

| Qualité | Triangles | Objets | Matières | WHEELCLASH |
|---|---:|---:|---:|---:|
| Standard | 51 950 (tolérance : pièces visibles par les vitres) | 54 | 25 | 0 |
| xHigh | 161 745 | 54 | 25 | 0 |

Au-delà de 150 000 en xHigh : habitacle, moteur et coque.

## Refaire

```bash
XQ=0 EXPORT=1 CHECKW=1 DF_TEX=docs/tex python3 tools/blender/blend_cars.py -- mv
XQ=1 EXPORT=1 CHECKW=1 DF_TEX=docs/tex python3 tools/blender/blend_cars.py -- mv
XQ=1 DF_TEX=docs/tex python3 tools/blender/habitacle_ck.py -- mv
```

Puis paquets (`tools/pack_veh.py`, `tools/dfv_to_glb.py`) et bancs de [Validation](agents/validation.md).
