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

## Manques du code commun

- **Jante de la vue cockpit** : toujours ronde (`tore` de `habitacle_ck.py`). Le méplat bas n'existe que sur le volant vu de dehors. Correction proposée : un rayon par angle, lu aussi par la loi des mains (`brLaw`, `CarArms`).
- **Pommeau de la vue cockpit** : `du_levier` ne détache que ce qui tient dans un cône de 36 mm de rayon au sommet. Une poignée en T entière laisse ses bouts dans la planche. Correction proposée : un rayon de pommeau dans la fiche.
- **`enfoncement_web.js q=3`** : « flanc, choc moyen trop profond », 9 cm pour 8 admis. La révision de départ échoue à l'identique, comme `g1`, `ht` et `sp`.
