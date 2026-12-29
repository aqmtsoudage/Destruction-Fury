# Le Galet (cp)

Audi TT coupé 8J phase 1, année 2009, 2.0 TFSI de 200 ch à roues avant, boîte manuelle à six rapports, volant à gauche. Catégorie Voitures. Aucun logo ni nom de marque : l'emblème « m » de la caisse est inventé, le volant et le cache moteur sont lisses.

## Sources

- Caisse : [plan coté](https://www.dimensions.com/element/audi-tt-2009), entrées de `log.md` (cherchez « Galet »).
- Moteur (EA113, quatre cylindres 1 984 cm³, injection directe, turbo, 200 ch et 280 Nm, avant transversal, traction) : [auto-data.net](https://www.auto-data.net/en/audi-tt-coupe-8j-2.0-tfsi-200hp-s-tronic-4879), [fiche technique 2009](https://www.audiworld.com/wp-content/uploads/2014/03/09TT_20-specs.pdf), [codes moteur BWA et BPY](https://www.autodoc.de/autoteile/luftfilter-10360/audi/tt/tt-8j3/6441-2-0-tfsi). Implantation capot ouvert : photos [avec](https://vuduperformance.com/products/2-0-tfsi-audi-tt-8j-performance-intake-kit-ramair) et [sans cache](https://www.akstuning.co.uk/shop/home/330-genuine-audi-tts-tfsi-ea113-engine-cover-upgrade-kit-06f103925j.html).
- Habitacle : [autozine](https://www.autozine.org/Archive/Audi/old/TT_Mk2.html), [australiancar.reviews](https://australiancar.reviews/?p=44533), [Wikimedia](https://commons.wikimedia.org/wiki/File:2007_Audi_TT_Roadster_Interior.JPG). Photos non versées au dépôt.

**Estimé, non confirmé** : profondeur du turbo, de la boîte, du radiateur et de l'échangeur, axe du vilebrequin (x = 1,335 m), cheminement des durites.

Les données du jeu (`eng`, `tv`, `cyl`, `drive`) correspondent au vrai véhicule.

## Modèle

`tools/blender/blend_cars.py`, de `# CP-BLOC` à `# CP-BLOC-FIN`, et `SPEC0['cp']`.

| Fonction | Rôle |
|---|---|
| `cp_nappe`, `cp_pose` | parois dont les bords suivent la tôle (`f` flanc, `t` dessus, `n` nez) ; la moitié droite est le miroir de la gauche |
| `cp_coque` | tablier, plancher, tunnel, seuils, cadres de porte et de hayon, passages de roue, flancs et plancher du coffre |
| `cp_baie` | compartiment moteur : joues, tours d'amortisseur, logements de phare, façade noire derrière la calandre, écran du pare-chocs |
| `cp_capot`, `cp_volet` | dessous du capot avec isolant ; garniture du hayon |
| `cp_envers` | dos de l'entourage noir des vitres, qui n'a qu'une face |
| `cp_moteur` | moteur, accessoires, boîte, turbo, admission, radiateur, batterie, vase, durites, auvent |
| `cp_doublure`, `cp_portes`, `cp_sieges`, `cp_planche`, `cp_volant`, `cp_console`, `cp_divers`, `cp_pilote` | habitacle |
| `cp_perce` | creuse la planche derrière les aérateurs et le combiné |

- **Ressorts de suspension** : le jeu les dessine à y = 0,64 m devant et 0,62 m derrière. Les parois sont creusées de 3 à 4,5 cm à cet endroit pour les enfermer ; sinon ils traversent le moteur et le coffre.
- **Vue cockpit** : `hab_cp.glb`, fiche `cp` de `habitacle_ck.py`. Jante à méplat : clé `meplat=(.1514, .0225, -40)`, même contour que `cp_volant` ; les mains s'arrêtent à 40° sous l'horizontale, avant le coin. En paysage, le bas du volant droit est sous le cadre : le méplat se voit volant tourné, ou en portrait.

## Manques du code commun

- `etancheite_web.js` ignore les ressorts communs (`userData.corn`) : un ressort qui traverse une paroi n'est pas signalé.
- `enfoncement_web.js`, xHigh : « flanc, choc moyen trop profond », déjà présent avant ce travail et sur d'autres voitures. Correction à chercher dans la profondeur du choc latéral de `docs/index.html`.
- En Low, l'habitacle n'est pas dessiné : porte partie, on voit un panneau sombre.

## Mesures

| | Standard avant | Standard après | xHigh avant | xHigh après |
|---|---|---|---|---|
| Triangles | 49 800 | 49 958 | 120 295 | 152 925 |
| Matières / objets | 24 / 54 | 23 / 55 | 24 / 54 | 23 / 55 |
| Paquet web (octets) | 491 434 | 514 446 | 1 090 525 | 1 414 008 |
| Temps d'image moyen, sept `cp` et une `g1` | 1 276 ms | 1 308 ms (+2,5 %) | 3 582 ms | 3 731 ms (+4,2 %) |
| Chargement jusqu'à la partie | 7,7 s | 7,9 s | 43,2 s | 44,8 s |

Temps relevés sur trois paires alternées de 40 images, 960 × 540, Stade, rendu logiciel sur quatre cœurs, sans carte graphique : valables en comparaison seulement.

- **Triangles au-delà de 150 000** : 2 925, pris par le relief de la planche (bouches et cadrans creusés) et par les parois autour des ressorts.
- **Standard** : 42 triangles de marge. Le nombre d'objets est à sa limite : aucune pièce ne peut s'ajouter sans en réunir deux.
- **Étanchéité** : `etancheite_web.js`, 13 états, Standard et xHigh, tirages 4242, 1111 et 7777, 160 000 rayons : 78 contrôles sur 78 sans écart. Avant, le banc refusait le véhicule, sans coque modelée.
- **Ouvrants** : avant, portes, ailes et hayon ne se détachaient pas ; ils le font.
- **Silhouette fermée** : recouvrement avant/après de 0,9992 à 0,9999.
