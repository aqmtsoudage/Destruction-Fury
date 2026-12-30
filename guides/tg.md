# Éclaireur · tg

SUV familial à sept places (Škoda Kodiaq de deuxième génération, 2024), sans marque : cinq portes, traction avant, quatre cylindres 1.5 turbo transversal à hybridation légère 48 V, boîte à double embrayage à sept rapports, volant à gauche. Catégorie SUV.

## État

Jouable sur Web et Godot de Low à xHigh. Extérieur livré par les PR 80 et 177 ; coque étanche, moteur, habitacle et vue cockpit ajoutés ensuite. La carrosserie fermée garde sa forme : la tôle Standard est allégée (bornes de forme de 0,7 mm sur la tôle visible, plus larges sur les parties cachées), la xHigh garde la sienne.

| Qualité | Triangles | Groupes | Matières | DFV gzip (octets) | GLB (octets) | WHEELCLASH |
|---|---:|---:|---:|---:|---:|---:|
| Standard, avant | 51 710 | 55 | 25 | 503 505 | 2 109 616 | 0 |
| Standard | 51 882 | 55 | 25 | 531 180 | 2 433 544 | 0 |
| xHigh, avant | 113 072 | 55 | 25 | 1 051 717 | 4 003 096 | 0 |
| xHigh | 177 039 | 55 | 25 | 1 663 672 | 6 675 756 | 0 |

Vue cockpit : `hab_tg.glb`, 20 836 triangles, 909 700 octets (440 148 compressés pour le web), chargé seulement pour le véhicule conduit.

Triangles au-delà de 150 000 en xHigh (27 039) : habitacle 29 216 (1 980 avant) et garnitures de portes 2 652, moteur 15 362, coque et capot 6 236, joints et entourages rangés par ouvrant avec leur face intérieure (groupes `jport` 9 628 et `volet` 6 514).

Standard au-delà de 50 000 (1 882, dans la tolérance de 2 000) : faces intérieures des joints et des garnitures noires de caisse ; sans elles l'étanchéité échoue sur 10 états sur 13 et Godot laisse 2,3 ‰ de jours.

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
- Matières : 25 sur 25, objets 55 sur 55. `dashm` (plastiques et moquette) rendu mat (rugosité 0,85).
- `TGI_VO` (volant) et `volant` de la fiche `tg` de `habitacle_ck.py` doivent rester identiques : sinon les mains touchent les branches.
- `tgi_caches` (clé `hidfix`) : pieds de rétroviseur coupés au ras de la porte (ils entraient de 4 cm), habillage rentré sous la tôle finie.
- `tgi_joints`, `tgi_envers` (appelés par `TgSkin.fin`) et `tgi_envers_vus` (appelé par `tgi_caches`) : joints et entourages noirs découpés sur le joint des portes et du hayon puis rangés dans `jport` et `volet`, faces intérieures des joints et des faces noires de caisse vues de dos depuis les places ; fond noir des passages de roue reculé à 59 cm de l'axe (le jeu ne le recule pas sur une coque modelée).
- `TgSkin.fin` : caisse Standard réduite de 39 340 à 20 073 triangles.

Garnitures de portes dans l'objet `porte` et joints dans `jport` (`tient` : `door`), doublure du hayon dans `volet`, du capot dans `capot`.

Vue cockpit : fiche `tg` de `habitacle_ck.py`, `curseur=1` (combiné sur écran), `auto=1` (sélecteur immobile).

## Contrôle mesuré

- **Silhouette** : profil, dessus et face identiques à la version précédente à un pixel de 4 mm près.
- **Étanchéité** : 78 sur 78 (13 états, Standard et xHigh, graines 4242, 1111, 7777). Avec la règle de Godot (dos de la garniture noire non dessiné), contrôle hors dépôt : 0,01 ‰ en Standard, 0 en xHigh. En Low, aucun trou vu du dehors ; le banc y compte « dedans » un habitacle non dessiné (`g1` aussi).
- **Arches et baie** : sonde hors dépôt, aucune peinture visible dans les quatre passages de roue ; aucun sommet du moteur au-dessus du capot fermé.
- **Dégâts et cockpit** : enfoncement Low, Standard et xHigh, web et Godot, bloc moteur à 99 ou 100 % ; VIDE 0 morceau ; mains, miroirs, pilote, cockpit, écrasement, échappement, lots et paquets au code 0.
- **Coût** (huit `tg`, forêt, web, 960 × 540, deux passages alternés avant/après, Xeon 4 cœurs à 2,1 GHz, rendu logiciel sans carte graphique), mesuré avant la retouche des dossiers (4 triangles d'écart) :

| Réglage | Temps d'image, médiane | moyenne | Chargement de la partie | Tas JavaScript |
|---|---|---|---|---|
| xHigh | 3 604 → 3 826 ms (+ 6 %) | 3 607 → 3 890 ms (+ 8 %) | 44,5 → 51,8 s (+ 16 %) | 238 → 302 Mo |
| Standard | 1 250 → 1 482 ms (+ 19 %) | 1 238 → 1 481 ms (+ 20 %) | 9,4 → 9,4 s | 173 → 197 Mo (mesure bruitée) |

Le surcoût Standard vient du code commun, qui passe peinture et garniture noire en double face pour un modèle à coque (`tient`, `intv`) ; forcées en simple face (essai sur la géométrie précédente), l'écart tombait à 3 ou 4 %.
- **Non vérifié** : iPhone, PC et Mac réels, images par seconde sur carte graphique, temps d'image Godot, multijoueur.
