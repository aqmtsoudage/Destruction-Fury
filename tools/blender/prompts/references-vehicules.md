# Références des modélisations réussies

Études de cas extraites du module Modélisation. **La référence actuelle est La Gouaille (`g1`)** ; les autres cas gardent leur intérêt pour une méthode ou une forme particulière. Les références servent à reproduire les méthodes réussies, non à remplacer les mesures du véhicule en cours.

Exemples de référence :
- **Volkswagen Golf I GTI 1979 « La Gouaille »** (`g1`) : **modèle de référence du jeu**. Niveau exigé, ordre de travail et contrôles dans [vehicule-de-reference.md](vehicule-de-reference.md) ; mesures, sources et limites dans sa [fiche](../../../guides/g1.md). Ne pas copier sa géométrie. L'état de la [PR 117](https://github.com/aqmtsoudage/Destruction-Fury/pull/117) n'est plus la référence.
  - Verrouiller le millésime et les cotes avec les sources d'époque ; distinguer cotes vérifiées, formes estimées et contrôles impossibles sur des aperçus peu définis. Un plan d'une autre version se recale sur les cotes officielles, et ses pièces propres (élargisseurs, lèvre, calandre) se relèvent sur les photos.
  - Construire une coque neutre reconnaissable, avec ses détails caractéristiques. Vérifier les raccords difficiles, notamment optiques/calandre et toit–montants C–hayon. Corriger la cause sur la pièce source, puis contrôler l'avant/après à cadrage constant sans déformer les pièces adjacentes.
  - Appliquer la couleur et les matières ensuite. Comparer gris et couleur à caméra et lumière identiques. La dérogation sur les inscriptions de cette Golf ne s'étend pas aux autres véhicules.
  - À reprendre, par domaine : extérieur (`G1Skin`, `g1_optique`, `g1_face`, `g1_vitres`, `g1_choc`, jante en relief `rim_g1`), intérieur (`g1_habitacle`), étanchéité (`g1_coque` et les clés `tient`, `mur`), moteur (`g1_moteur`, `g1_capot`). Clés, fonctions et comportements des jeux : [nouveautés](vehicule-de-reference.md#9-nouveautés-à-reprendre).
  - Résultats : IoU de 99,1 à 99,4 % (94,5 à 95,6 % avant), lignes intérieures à 2,5 mm de médiane, treize états étanches dans les deux qualités, `WHEELCLASH` 0, 49 875 et 149 772 triangles.
- Golf IV R32 (commit 34c4683 : SPEC0 `ht`, fonction ht_x de blend_cars.py), refaite d'après photos. Planche de contrôle de son scan : photo de profil en haut, rendu Blender avec la caméra reconstituée au milieu, contours du rendu en vert superposés à la photo en bas. Outils du scan, dans blend_cars.py : vues `cam*` de render() avec les variables CAM_*, side_glass, rpoly, seam_side, seam_top, seam_face, sections supplémentaires `stx`, `noglass`, jantes par type `rim`.
- Volvo 240 break (commit 53c60ae : SPEC0 `wg`, fonctions wg_x et hood_vv de blend_cars.py), bien réalisée : caisse carrée, long capot plat à plateau, calandre droite, gros pare-chocs noirs, hayon presque vertical.
- Toyota Land Cruiser 76 break 5 portes (commit 00c6ac4 : SPEC0 `x4`, fonction x4_x de blend_cars.py), refait d'après photos : référence pour les 4x4 carrés en tôle.
- Jeep Wrangler Rubicon 2 portes JL (commit a79516b : SPEC0 `jp`, fonction jp_x de blend_cars.py), refait d'après photos : référence pour les tout-terrain à ailes détachées, charnières apparentes et roue sur le hayon.
- **Lamborghini Urus « Savane »** (`rv`, commit 14d5711) : référence pour reprendre un véhicule dont des pièces sont difformes ou mal placées, avec le plan coté et les photos ensemble. Méthode, pièges et résultats dans [le cas détaillé](#lamborghini-urus--savane---reprise-complète-sur-plan-et-photos).
- Porsche 911 Carrera coupé (992) « Fusée » (commits 161130d, cf128e5, 7519cde, f77b3ee : SPEC0 `rc`, fonctions rc_x, hood_rc, deck_rc et nose_rc de blend_cars.py), référence pour le recouvrement du plan coté : silhouettes à 0,986 (profil), 0,988 (face), 0,988 (arrière) et 0,994 (dessus), et 109 lignes intérieures du plan (phares, calandre, pare-chocs, feux, vitrages, joints, échappements, becquet) mesurées pièce par pièce, écart moyen médian 2,0 mm. Méthode dans le module « Recouvrement du plan coté ».
- BMW X5 M (F95), blocs `EV_X3`, `X3Skin`, `X3_C`, `hullfix_x3` et `x3_x` de blend_cars.py : caisse en une seule surface lisse réglée sur le plan coté, phares, feux, calandre, vitres et bas noirs découpés dans la tôle (même méthode que l'Éclaireur). Silhouettes de 0,990 à 0,996 sur les quatre vues. L'ancienne version (commits fd86c35, 6daec55 et d3f4269 : caisse lofée et pièces posées) avait les mêmes IoU mais des bosses et des feux plissés : un bon IoU ne suffit pas, regarder aussi les gros plans et le reflet. Zone noire qui descend sous la caisse : utiliser `kit.bas` (`ht_bas`, coupe par plans) et non `kit.zone`, dont le contour déchire le dessous et fait disparaître les parois de passage de roue.
- Dacia Duster 3 « Pionnier », blocs `EV_DT`, `DtSkin`, `DT_C`, `hullfix_dt` et `dt_x` de blend_cars.py : même méthode que le X5 M, avec un plan constructeur dessiné en perspective légère. La caméra de chaque vue est retrouvée sur des repères communs aux quatre vues, puis les contours sont projetés sur la caisse par ces caméras. Silhouettes de 0,986 à 0,993. Un plan de constructeur montre la voiture chargée : l'assiette et la hauteur diffèrent des photos. Contrôler les facettes à l'export (`sens`, `ht_sens`) : le rendu Blender montre les deux faces et cache un panneau retourné, le jeu non.

## Lamborghini Urus « Savane » : reprise complète sur plan et photos

SPEC0 `rv`, bloc `RV-BEGIN` / `RV-END` de blend_cars.py : `rv_body` (caisse), `rv_creases` (plis), `RvKit` (pose et découpe des pièces), `rv_x` (assemblage). Première version : commits 622861e et f6041a6 ; reprise : commit 14d5711. Reproduire la méthode, pas la géométrie.

**Départ.** Échappements et feux arrière difformes, face avant approximative, IoU de 0,90 à 0,94. Corriger les pièces une par une ne suffisait pas : posées sur une caisse fausse, elles en suivaient les défauts. La caisse a été refaite d'abord.

**Méthode, dans l'ordre**

1. **Trois caméras calées sur les roues** (profil, face, arrière), à 1 à 3 pixels près, les deux dernières sur des photos au téléobjectif.
2. **Échelle de chaque photo vérifiée sur une cote officielle avant tout relevé.** La vue arrière donnait 2,048 m de large au lieu de 2,016 : tous les contours relevés dessus étaient dilatés de 1,8 % et ont été convertis.
3. **Sources départagées pièce par pièce.** Le dessin arrière du plan est 3 cm trop bas ; son propre profil et la photo arrière concordent, ce sont eux qui font foi. Noter chaque contradiction, ne pas déformer la caisse pour satisfaire une seule vue.
4. **Caisse nappée sur les courbes du plan** (clé `bodyf` du SPEC) quand les sections de `Hull` ne suivent plus le dessin, puis plis de tôle avec `body_creases` (vues `side`, `top`, `rear`, `front`).
5. **Pièces construites sur leur contour relevé**, dans de vraies cavités : échappements en cylindres dans leur logement, feux et optiques en couches (fond, barre lumineuse, verre), lames et cadres en rubans. Vitres et optiques reposent sur une surface lissée (`K.sm`), avec la tôle creusée dessous.
6. **Zone par zone, au même cadrage** : photo à gauche, rendu à droite, agrandis deux fois, pour les feux, les échappements, les optiques et les boucliers. Avant et arrière avec la même attention.
7. **Mesures sur la version finale** : IoU des quatre vues, traits intérieurs en mm sur la carte d'identifiants, plis sur les arêtes vives du maillage, contours sur photo.

**Pièges rencontrés**

| Symptôme | Cause | Correction |
|---|---|---|
| Feu arrière plié, éclats noirs à la pointe | Les deux derniers anneaux de la caisse n'avaient pas le même arrondi et se croisaient | Même loi d'arrondi pour les deux anneaux |
| Trous au creux de plaque, visibles seulement en xHigh | Fond de cavité décalé selon la normale, qui bascule sur une arête | Creuser et enfoncer dans l'axe de la vue (`ax=True`, `dx`) |
| Point de carrosserie à travers la lunette en xHigh | Tôle non creusée sous la vitre | Découpe sous chaque vitre |
| Vitre avant devenue noire opaque | Test inversé entre custode et vitre avant, peu visible sur le rendu | Lire le nom des pièces sur la carte d'identifiants |
| Traits du plan « perdus » à la mesure | Deux pièces voisines avec le même nom et le même matériau | Un nom distinct par pièce |

Contrôler donc toujours Standard **et** xHigh, y compris en gros plan : plusieurs défauts n'existent que dans l'un des deux.

**Résultats**

| Mesure | Avant | Après |
|---|---|---|
| IoU profil | 0,923 | 0,987 |
| IoU face | 0,927 | 0,986 |
| IoU dessus | 0,939 | 0,994 |
| IoU arrière | 0,897 | 0,955 |
| Triangles Standard | 46 545 | 53 611 |
| Triangles xHigh | 295 930 | 213 628 |

- L'IoU arrière reste sous l'objectif de 0,985 : la lame avant dépasse sous la caisse et le dessin arrière ne la montre pas. Il atteint 0,988 sans cette bande. Donner les deux chiffres et la cause, jamais le meilleur seul.
- Traits principaux du profil : 2,2 mm en moyenne, 96 % sous 10 mm. Plis : 0,8 mm. Sur photo : arrière 4,8 mm de médiane, avant 5,6 mm.
- `WHEELCLASH` à 0 dans les deux qualités.

**Non validé à cet état.** Godot non lancé, aucune capture en jeu, FPS non mesurés. Feux sans groupe `light`, donc ni cassables ni animés : ne pas reproduire ce point, nommer les feux comme indiqué dans la vérification du module Modélisation. Reflets un peu hachés sous les phares avant en Standard.

**Suite, 28 décembre 2026** : coque étanche, V8 biturbo, habitacle et vue cockpit selon la [consigne](vehicule-de-reference.md) ; détail et mesures dans le [guide du véhicule](../../../guides/rv.md).

## Classics : références pour les deux faces et la planche

Ces quatre cas sont des exemples de méthode et de présentation, pas des modèles à copier. `a6`, `e3`, `g1` et `s5` sont jouables. Reprendre leurs preuves de l'état indiqué ; ne pas étendre leurs éventuelles dérogations de marque.

- **Toyota Sprinter Trueno AE86 GT APEX « La Fulgurante »** (`a6`, [PR #128](https://github.com/aqmtsoudage/Destruction-Fury/pull/128), [fiche et mesures](../../../guides/a6.md)) : dessin coté du constructeur pour le profil, plan d'une autre phase réservé aux silhouettes, photos du catalogue (appareils résolus) pour les lignes intérieures. Bouclier en une seule nappe à bandes (`A6Bar`). Leçon : Blender affiche les deux côtés d'une face, le jeu non ; contrôler le sens des faces du paquet exporté, une nappe retournée disparaît en jeu sans rien montrer au rendu.
- **BMW M3 E30 « La Bavaroise »** (`e3`, [PR #122](https://github.com/aqmtsoudage/Destruction-Fury/pull/122), [fiche et mesures](../../../guides/e3.md)) : plan public trop grossier, donc calage sur quatre photos résolues ensemble (appareils et 55 points triangulés), puis distance de ces points à la surface exportée comme juge de la forme ; le plan ne sert plus qu'à l'allure. Caisse en surface continue avec plis déclarés (`folds`, `ht_fold`) pour garder l'arête des ailes nette sans dents.
- **Renault Supercinq GT Turbo phase 2** (ancienne `s5`, remplacée depuis par la [Renault 5 Turbo 2](../../../guides/s5.md) ; [PR #120](https://github.com/aqmtsoudage/Destruction-Fury/pull/120), [fiche et contrôles](https://github.com/aqmtsoudage/Destruction-Fury/blob/b05a7966f0294a6a08108b3a47db8a765bbeaf5b/guides/s5.md)) : les vues avant/arrière servent à vérifier les raccords des phares, clignotants, grille et feux autour du bandeau de serrure. La planche à grandes vues axiales et grille gris/blanc à deux trois-quarts sert de gabarit visuel ; blanc estimé et détails de studio signalés.
- **Volkswagen Golf I GTI « La Gouaille »** (`g1`, [PR #117](https://github.com/aqmtsoudage/Destruction-Fury/pull/117), [reprise des faces](https://github.com/aqmtsoudage/Destruction-Fury/commit/60a5aed04345e28fcca2b8715521b11138484022)) : photos de la même GTI de 1979 presque dans l'axe, recoupées avec la FIA pour la phase ; elles guident les rapports visuels des phares ronds, de la calandre et des petits feux. Présentation : deux grandes vues Blender strictement axiales, puis trois-quarts gris et rouge sous le même éclairage. Modèle refait depuis : voir [vehicule-de-reference.md](vehicule-de-reference.md).

[Retour à la méthode et à la planche à livrer](modelisation-vehicule.md#photographies-axiales-et-planche-véhicule).
