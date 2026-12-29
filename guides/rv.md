# La Savane · rv · Lamborghini Urus 2018, conduite à gauche

## État

Jouable sur Web et Godot de Low à PC, modes Classique, Fury et Nawak. Catégorie SUV, transmission intégrale. Méthode : [véhicule de référence](../tools/blender/prompts/vehicule-de-reference.md).

| Qualité | Triangles hors roues | Objets | Matières | DFV gzip (octets) | GLB (octets) | WHEELCLASH |
|---|---:|---:|---:|---:|---:|---:|
| Standard, avant | 48 611 | 51 | 24 | 483 880 | 2 253 336 | 0 |
| Standard | 49 983 | 55 | 25 | 547 396 | 2 537 764 | 0 (426 objets) |
| xHigh, avant | 110 612 | 52 | 25 | 1 006 947 | 4 377 140 | 0 |
| xHigh | 122 732 | 55 | 25 | 1 198 248 | 5 238 444 | 0 (449 objets) |

Vue cockpit : `hab_rv.glb.gz`, 329 760 octets. La réserve au-delà de 150 000 triangles n'est pas utilisée.

![Planche](vehicules/rv.jpg)

## Références

- **Moteur** : [document technique Audi 920493, copie NHTSA](https://static.nhtsa.gov/odi/tsbs/2020/MC-10172005-0001.pdf), [Ultimate Specs](https://www.ultimatespecs.com/car-specs/Lamborghini/123904/2020-Lamborghini-Urus-40-V8.html), [Top Gear](https://topgear.com/car-reviews/lamborghini/urus/40t-fsi-v8-5dr-auto/spec). V8 à 90° de 3 996 cm³ (86 × 86 mm, entraxe 82 mm), longitudinal avant, deux turbos dans le V, injection directe, boîte automatique à 8 rapports.
- **Intérieur** : [Auto Express](https://www.autoexpress.co.uk/104598/new-lamborghini-urus-2018-uk-review-pictures), [Carbuyer](https://www.carbuyer.co.uk/lamborghini-urus-2018-images), [km77](https://www.km77.com/coches/lamborghini/urus/2018/estandar/imagenes/interiores), [Autocar India](https://www.autocarindia.com/auto-images/2018-lamborghini-urus-image-gallery-406745).
- **Carrosserie** : [références véhicules](../tools/blender/prompts/references-vehicules.md).

Photos et plans servent seulement à mesurer : **aucun n'est dans le dépôt**.

**Estimés** : tracé des durites et du faisceau, épaisseur des caches, organes cachés sous eux, cotes de planche lues sur photo.

## Modèle (`tools/blender/blend_cars.py`, blocs `RV-BEGIN` et `RV-COQUE-BEGIN`)

- **Coque** : `rv_coque` (tablier, auvent, plancher, tunnel, joues, seuils, quatre passages de roue, dessous), `rv_cadres` (feuillures et doublures d'ouvrants), `rv_malle` (coffre).
- **Moteur** : `rv_moteur`, `rv_baie`, `rv_capot`.
- **Habitacle** : `rv_planche`, `rv_volant`, `rv_console`, `rv_portes`, `rv_sieges`, `rv_divers`, `rv_pilote`. Visible par les vitres dès Standard (`intv=1`).
- **`rv_revers`** : envers des encadrements de vitres, à 1,2 mm ; en xHigh la tranche est fermée, sinon un regard rasant passe entre les deux faces.
- **`rv_elague`** : retire les facettes jamais vues. Le rayon ignore les triangles de sa propre facette.
- **Vue cockpit** : fiche `rv` de `habitacle_ck.py`, clés `jante=1` (jante à méplat du modèle) et `auto=1` (sélecteur immobile).
- **Pédales** : bras tenus au tablier ; arrêtés sous la planche, ils flottaient (choc `vide` de `web_test.js`).
- **Dessous** : le bord extérieur de la bande plate suit la remontée du bas de caisse ; à hauteur constante, elle dépassait de 4 cm devant la roue arrière.

## Contrôle mesuré

Silhouette avant et après, xHigh : dessus 100 %, profil 99,85 %, face 99,70 %. Écarts : intérieur des passages de roue, derrière les roues (2 cm au plus), et interstice comblé derrière les rétroviseurs.

### Étanchéité (`etancheite_web.js`, pire des trois tirages 4242, 1111 et 7777, en ‰)

Avant : 13 écarts sur 13 états en xHigh, à chaque tirage (neuve 39, coin 44, gros choc 44, épave 29) ; banc inapplicable en Standard.

| État | Standard, dedans | Standard, dehors | xHigh, dedans | xHigh, dehors | Maximum dedans / dehors |
|---|---:|---:|---:|---:|---|
| Neuve | 0,03 | 0 | 0,01 | 0,01 | 0,05 / 0,05 |
| Capot parti | 0,03 | 0,01 | 0,04 | 0,01 | 0,05 / 0,05 |
| Hayon parti | 0 | 0,01 | 0,01 | 0 | 0,05 / 0,05 |
| Portes parties | 0,03 | 0 | 0,01 | 0,01 | 0,05 / 0,05 |
| Ailes parties | 0,01 | 0,01 | 0,01 | 0,03 | 0,05 / 0,05 |
| Tout retiré, sans roues | 0,01 | 0 | 0 | 0 | 0,05 / 0,05 |
| Choc avant | 0,01 | 0,01 | 0,03 | 0,03 | 0,2 / 0,1 |
| Gros choc | 0,05 | 0 | 0,04 | 0,01 | 0,2 / 0,1 |
| Coin | 0,01 | 0 | 0,03 | 0,01 | 0,3 / 0,1 |
| Tonneau | 0,04 | 0,04 | 0,10 | 0,01 | 0,2 / 0,2 |
| Choc arrière | 0,03 | 0,01 | 0,01 | 0,01 | 0,2 / 0,1 |
| Choc de côté | 0,03 | 0,01 | 0,04 | 0,03 | 0,5 / 3 |
| Épave | 0,42 | 0,03 | 0,06 | 0,03 | 1,5 / 3 |

« Percé » : 0 partout.

### Moteur et surfaces

48 vues capot fermé, deux qualités : 0 pixel de moteur visible. Mêmes vues avec deux plages de profondeur : 139 pixels sur 17 millions changent de pièce en Standard, 66 en xHigh, comme `g1` (170 sur 10 millions).

## Coût

Sept exemplaires et un `g1`, arène 6, 960 × 540, deux passages alternés avant et après, conteneur 4 cœurs Xeon à 2,1 GHz, rendu logiciel SwiftShader. Carte graphique réelle, PC et iPhone : **non mesurés**.

| Mesure | Avant | Après |
|---|---:|---:|
| Image xHigh, médianes (ms) | 3 474 et 3 433 | 3 477 et 3 307 |
| Image Standard, médianes (ms) | 1 177 et 1 246 | 1 272 et 1 289 (+6 %) |
| Partie prête, xHigh (s) | 39,2 et 38,8 | 41,8 et 42,3 |
| Partie prête, Standard (s) | 7,4 et 7,1 | 7,1 et 7,2 |

La hausse en Standard comprend coque, moteur et habitacle visible (`intv=1`), non mesurés séparément.

## Données de jeu

Inchangées et conformes au modèle réel : V8, transmission intégrale, 650 ch, 850 N·m, 2 200 kg.

## Limites

- Écran central sans pictogrammes, instrument de gauche simplifié.
- Grille d'auvent sous le pare-brise absente.
- Durites facettées et moyeu de roue un peu olive en Standard.
- Garnitures de porte sans la clé `tient` : avec deux portes par côté, le code commun ne choisit pas la même dans les deux jeux (`supOwn` et `_sup_own`, voir `log.md`).
