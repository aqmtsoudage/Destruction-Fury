# La Comète (sp)

Alpine A110 de 2017 à 2022, version de base (ni S ni GT), volant à gauche. Quatre cylindres 1,8 l turbo posé en travers derrière les sièges, boîte à double embrayage à sept rapports, propulsion. Catégorie Voitures, famille physique `car`. Aucun logo ni nom de marque : le disque du volant est bleu uni, l'écran montre une page inventée.

## Sources

- Caisse et cotes : entrées de `log.md` (cherchez « Comète »).
- Moteur : dossier de presse du constructeur (1,8 l, 16 soupapes, turbo, boîte Getrag à sept rapports et double embrayage à bain d'huile, moteur devant l'essieu arrière, réservoir de 45 l derrière l'essieu avant), [auto-data.net](https://www.auto-data.net/en/alpine-a110-2017-gt-1.8-300hp-dct-45124) (transversal, central, injection directe, turbo et échangeur), [manuel d'utilisation](https://www.user-manual.alpinecars.com/ka/node/787) (compartiment moteur arrière).
- Habitacle, volant à gauche, 2017-2018 : [km77](https://www.km77.com/coches/alpine/a110/2018/imagenes/interiores), Auto Express ([essai](https://www.autoexpress.co.uk/101943/new-alpine-a110-2018-review-pictures), [prise en main](https://www.autoexpress.co.uk/100022/alpine-a110-ride-review-pictures)). Photos non versées au dépôt.

**Estimé, non confirmé** : place du radiateur, de l'échangeur et de la batterie, cheminement des durites et du faisceau, profondeur des creux de garniture.

## Modèle

`tools/blender/blend_cars.py`, de `# SP-BEGIN` à `# SP-END`, et `SPEC0['sp']`. Entrée : `sp_habitacle`.

| Fonction | Rôle |
|---|---|
| `SpPeau` | peau de la caisse interrogée par rayons (`fl` flanc, `to` dessus) : chaque paroi s'arrête à quelques millimètres sous la tôle ; `mur` |
| `sp_dessous` | voûtes, parois de roue et dessous plat, raccordés à l'ourlet de la caisse (`S['bas']`) |
| `sp_coque` | tablier, auvent, plancher, bas de caisse, cloison inclinée derrière les sièges, plage au-dessus du moteur, baie moteur, joues et cloison avant ; cadres de porte couleur caisse |
| `sp_doublure` | ciel, montants, tours de vitre : la caisse elle-même vue de dedans, décalée de 14 mm, sans jour au bord des vitres |
| `sp_ouvrants`, `sp_porte` | dessous du capot et du couvercle, gouttière et joint ; garnitures de porte |
| `sp_sieges`, `sp_planche`, `sp_volant`, `sp_console`, `sp_divers` | habitacle |
| `sp_moteur` | moteur, boîte, turbo, collecteurs, courroie, alternateur, échappement (`trunkin`) ; malle avant et batterie (`malle`) ; radiateur, échangeur et ventilateurs (`coque`) |
| `sp_envers` | envers des parois, 0,6 mm derrière : deux faces confondues (clé `deux`) trompent le banc d'étanchéité |

- **Découpes** : `SP_LAT` donne les contours de porte et d'aile. Le jeu n'accepte que des contours convexes (`sp_env`).
- **`mur` et moteur central** : la baie, derrière la cloison des sièges, vaut 0. Sinon le banc d'étanchéité y place des occupants et compte la baie moteur comme un habitacle percé.
- **Moteur visible sous le couvercle arrière** : choix du propriétaire. Le bac à bagages arrière de la vraie voiture le cacherait ; il est omis.
- **Vue cockpit** : `hab_sp.glb`, fiche `sp` de `habitacle_ck.py`. La vraie boîte n'a pas de levier, mais les deux jeux en attendent un : la pièce « levier » est la touche D de la console, qui bouge de moins de 2 mm.

## Manques du code commun

- Pas de clé pour une boîte à touches ou à palettes : la main quitte le volant pour la touche D à chaque rapport, alors que la vraie voiture passe seule ou aux palettes. À prévoir dans `box` et `ckHab` (`docs/index.html`), `_box` (`car_cockpit.gd`), avec une valeur de `hab` qui supprime le geste.
- La jante de la vue cockpit est ronde, commune à tous (`tore` de `habitacle_ck.py`). Le méplat de l'A110 n'existe que sur le volant vu de dehors.
- `etancheite_web.js` reprend son rayon 30 µm après une face vue de dos : il saute la jumelle d'une face doublée par `deux`. Correction proposée : dans `voir`, reprendre au même `t` en ignorant la seule face touchée.

## Mesures

| | Standard avant | Standard après | xHigh avant | xHigh après |
|---|---|---|---|---|
| Triangles | 48 981 | 49 815 | 98 336 | 119 281 |
| Matières / objets | 25 / 50 | 25 / 52 | 25 / 51 | 25 / 53 |
| Paquet web (octets) | 465 602 | 492 318 | 870 214 | 1 106 999 |
| Temps d'image, sept `sp` (rendu logiciel) | 886 ms | 969 ms | pas de hausse mesurable | |

Standard est à 185 triangles de sa limite et à celle de 25 matières : tout ajout se paie par un retrait.
