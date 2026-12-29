# Éclaireur · tg

SUV familial à sept places (Škoda Kodiaq de deuxième génération, 2024), sans marque : cinq portes, traction avant, quatre cylindres 1.5 turbo transversal à hybridation légère 48 V, boîte à double embrayage à sept rapports, volant à gauche. Catégorie SUV.

## État

Jouable sur Web et Godot de Low à xHigh. Extérieur livré par les PR 80 et 177 ; coque étanche, moteur, habitacle et vue cockpit ajoutés ensuite. La carrosserie fermée garde sa forme : la tôle Standard est allégée (bornes de forme de 0,7 mm sur la tôle visible, plus larges sur les parties cachées), la xHigh garde la sienne.

| Qualité | Triangles | Groupes | Matières | DFV gzip (octets) | GLB (octets) | WHEELCLASH |
|---|---:|---:|---:|---:|---:|---:|
| Standard, avant | 51 710 | 55 | 25 | 503 505 | 2 109 616 | 0 |
| Standard | 51 564 | 54 | 24 | 524 392 | 2 415 760 | 0 |
| xHigh, avant | 113 072 | 55 | 25 | 1 051 717 | 4 003 096 | 0 |
| xHigh | 173 908 | 54 | 24 | 1 628 466 | 6 532 444 | 0 |

Vue cockpit : `hab_tg.glb`, 20 800 triangles, 907 048 octets (437 398 compressés pour le web), chargé seulement pour le véhicule conduit.

Triangles au-delà de 150 000 en xHigh (23 908) : habitacle 29 046 (1 980 avant) et garnitures de portes 2 652, moteur 15 362, coque et capot 5 058, joints et entourages rangés par ouvrant avec leur face intérieure (groupes `jport` 9 628 et `volet` 6 514).

Standard au-delà de 50 000 (1 564, dans la tolérance de 2 000) : faces intérieures des joints des portes et du hayon ; sans elles l'étanchéité échoue sur 10 états sur 13.

## Références (hors dépôt)

- **Moteur, boîte** : [Škoda, caractéristiques techniques du Kodiaq](https://cdn.skoda-storyboard.com/2024/04/TD-Kodiaq-en_eda330ec.pdf) (1 498 cm³, 74,5 × 85,9 mm, 110 kW, 250 Nm, transversal avant, DSG 7) ; [famille EA211](https://en.wikipedia.org/wiki/List_of_Volkswagen_Group_petrol_engines) (collecteur intégré à la culasse, refroidisseur d'air dans l'admission) ; photos de baies MQB sur Wikimedia Commons (distribution à droite, boîte à gauche).
- **Batteries** : [fiche de secours Škoda](https://skoda-auto.com/_doc/68dee4af-505c-40d2-a0b2-1adbce899f2a) (12 V à gauche dans la baie, 48 V sous le siège avant droit).
- **Planche, combiné, console, sièges, garnitures, coffre** : photos de presse Škoda du Kodiaq 2024, sellerie cognac. Elles servent à mesurer et ne sont pas dans le dépôt.
- **Estimé** : cotes du bloc et de la boîte, inclinaison du moteur, place des organes de la baie, dessous du capot, plancher et fixations des sièges, faute de photo cotée.

Données de jeu conformes au vrai véhicule : `drive` traction avant, `cyl` 4, 150 ch, 250 Nm, moteur avant.

## Modèle

`tools/blender/blend_cars.py`, bloc `TG-HAB-BEGIN` / `TG-HAB-END`, plus `tg_x` pour l'extérieur :

- `tgi_coque`, `tgi_demibloc`, `tgi_doublure`, `tgi_volet`, `tgi_capot_d` : tablier, auvent, plancher, passages de roue, bas de caisse, montants, cadre et doublure du hayon, dessous du capot. `tgi_demil`, `tgi_dessus`, `tgi_joint` mesurent la tôle.
- `tgi_moteur` : quatre cylindres, courroie et alterno-démarreur 48 V, turbo et catalyseur derrière, admission devant, boîte, filtre à air, batterie, bocaux, durites, faisceaux (objet `moteur`, matières `mo_*` en palette).
- `tgi_planche`, `tgi_volant`, `tgi_console`, `tgi_sieges`, `tgi_garnitures`, `tgi_malle`, `tgi_divers`, `tgi_pilote` : habitacle. Combiné à deux cadrans, écran central de 13 pouces, trois molettes à affichage, sélecteur au volant, sept places.
- `tgi_feux` : lampes réunies par bloc, sept groupes, pour tenir sous 55 objets.
- `tgi_caches` (clé `hidfix`) : pieds de rétroviseur coupés au ras de la porte (ils entraient de 4 cm), habillage rentré sous la tôle finie.
- `tgi_joints`, `tgi_envers` (appelés par `TgSkin.fin`) : joints et entourages noirs découpés sur le joint des portes et du hayon puis rangés dans `jport` et `volet`, avec leur face intérieure ; fond noir des passages de roue reculé à 59 cm de l'axe (le jeu ne le recule pas sur une coque modelée).
- `TgSkin.fin` : caisse Standard réduite de 39 340 à 20 073 triangles.

Garnitures de portes dans l'objet `porte` et joints dans `jport` (`tient` : `door`), doublure du hayon dans `volet`, du capot dans `capot`.

Vue cockpit : fiche `tg` de `habitacle_ck.py`, `curseur=1` (combiné sur écran), `auto=1` (sélecteur immobile).

## Contrôle mesuré

- **Silhouette** : profil, dessus et face identiques à la version précédente à un pixel de 4 mm près.
- Étanchéité, dégâts et coût ci-dessous : mesurés avant le rangement des joints par ouvrant ; nouvelle passe en cours.
- **Étanchéité** : 78 sur 78 (13 états, Standard et xHigh, graines 4242, 1111, 7777).
- **Dégâts** : enfoncement Low, Standard et xHigh, web et Godot, bloc moteur à 99 ou 100 % ; VIDE 0 morceau.
- **Coût** (huit `tg`, forêt, web, 960 × 540, rendu logiciel, sans carte graphique) : xHigh 3 603 → 3 755 ms par image (+ 4,2 %), Standard 1 399 → 1 475 ms (+ 5,4 %).
- **Non vérifié** : iPhone, PC et Mac réels, images par seconde sur carte graphique, multijoueur.
