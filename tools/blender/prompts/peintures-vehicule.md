# Peintures des carrosseries

Lire [le bloc commun](commun.md) si la tâche utilise Blender. Lire aussi [Rendu véhicule](rendu-vehicule.md), [Véhicules](../../../guides/agents/vehicules.md) si l'intégration ou l'export est concerné, [Performances](../../../guides/agents/performances.md) et [Validation](../../../guides/agents/validation.md).

## Module Peintures des carrosseries (textures, reflets, pose, nouvelles peintures)

Utilisation : coller le bloc commun, puis ce module. Les points 2 (chiffre du toit) et 4 (nouvelles peintures) décrivent des changements précis : si `log.md` montre qu'ils sont faits, ne garde que leur contrôle.
État de départ décrit : 21 décembre 2026, 30 véhicules, 13 couleurs gratuites et 5 peintures premium en Classique (12 et 4 en Fury, 10 et 5 en Nawak).
Référence : entrée « Audit, intervention 5 · Peinture Blender, véhicule témoin ht » de `log.md` ; bancs `tools/regression/material_witness_*` et `tools/damage_test`.
Depuis le 27 décembre 2026, la couleur d'origine d'un véhicule peut avoir sa propre finition : clé `colf`, `[finition, second ton]`, à côté de `col` dans `TYPES` (web, lue par `finOf`) et `REAL` (Godot, lue par `Shop.finish`), hors Fury. Exemple : La Gouaille (`g1`), rouge métallisé d'origine. Contrôle : `paint_check` (mode `fit`) dans les deux jeux.

```
Refais la peinture des carrosseries de Destruction-Fury (texture, reflets, finitions) dans le jeu Godot et dans la version web, avec des rendus de référence Blender. Retire le chiffre sur le toit, prouve que les peintures et décorations se posent bien sur toutes les carrosseries, et ajoute des peintures. Tout est cosmétique : aucun changement de masse, couple, adhérence, points de vie, ni du prix des peintures.

# Lecture obligatoire (AGENTS.md)
AGENTS.md, guides/agents/passation.md, log.md (notamment l'entrée « Audit, intervention 5 · Peinture Blender, véhicule témoin ht »), README.md, guides/agents/vehicules.md, validation.md, performances.md, interface.md, puis tools/blender/prompts/commun.md et rendu-vehicule.md.
Travaille sur une branche dédiée depuis main à jour, après avoir vérifié les PR ouvertes sur le même sujet. Une PR, sans fusion sans mon accord. Complète log.md dans chaque commit de code. Utilise git add par chemin. Ne commite ni photos ni références.

# Pourquoi
La voiture est au premier plan pendant toute la partie : sa peinture doit sembler réelle sous le ciel du jeu, sur le matériel modeste comme en xHigh. Au départ toutes les couleurs partagent le même vernis (métal 0,35, rugosité 0,38, vernis 0,85). Le choix est court : 13 couleurs gratuites et 5 premium en Classique. Les décorations sont projetées en repère objet sans avoir été contrôlées carrosserie par carrosserie.

# Où c'est (à relire avant de coder)
- Godot : shaders/car_paint.gdshader (paint_color, paint_metallic, paint_roughness, clearcoat_amount, paillettes HQ, liv_*, skin_*, num, faux reflets de car_env.gdshaderinc), scripts/vehicle/car_damage.gd (matériau paint ; pas de vernis en Low), livery.gd (apply), livery_art.gd, scripts/core/reflections.gd (reflets Simples, Nets, Ultra), scripts/data/shop.gd (BODY, PREMIUM, PREMIUM_PRICE, LIVERIES, SKINS), scripts/ui/main_menu.gd (garage, onglet Peinture : couleurs gratuites et peintures premium).
- Web : docs/index.html : LIV_GLSL, liveryMat, ENV (cube de reflets), PREM et PREM_P, SKINS, CUST_COL, onglet Peinture du garage. LQ, HQ et XQ y suivent les niveaux de qualité.
- Blender : tools/blender/blend_cars.py, paint_mat (variante témoin ht : bruit en coordonnées objet, distance 0,15 mm). La peinture exportée est colorée à l'exécution par les shaders : Blender ne sert qu'aux rendus de référence.
- Bancs existants à réutiliser : tools/regression/material_witness_blender.py, material_witness.gd, material_witness_web.py ; tools/damage_test (damage_test.gd, web_test.js, sheet.py ; fps=1 pour la mesure).

# 1. Textures de peinture et reflets
a) Référence Blender (réglages du bloc commun : Noise Threshold, OpenImageDenoise avec Albedo + Normal, Filter Glossy, albédo ≤ 0,8, ciel du jeu de tools/gen_sky.py en Background avec MIS). Pour chaque finition, un matériau Principled complet : base, métal, rugosité, Coat, Coat Roughness, relief de vernis en mètres (Distance du Bump), paillettes, second ton ou film mince pour la nacre et le caméléon. Rends-les sur trois véhicules témoins (ht, un SUV, un camion) en vues q, s, rq, avec un gros plan capot ou aile montrant le reflet de l'horizon. Montre la planche avant/après.
   Finitions : unie vernie (référence actuelle), métallisée (paillettes fines), nacrée (teinte qui glisse vers un second ton à l'incidence rasante), candy (couche teintée sur fond métal clair), satinée, mate (sans vernis), caméléon.
b) Port Godot : une finition = quelques paramètres du shader, posés par Livery.apply selon la peinture (métal, rugosité, vernis, quantité de paillettes, second ton). Pas de nouvelle texture ni de nouvelle variante de shader si un paramètre suffit. Low : pas de vernis ni de paillettes, pas de lecture de texture en plus. Standard et plus : reflet du vernis. HQ et plus : paillettes et nacre. Les faux reflets de car_env (rendu Compatibilité) suivent la finition : nets sur le vernis, flous sur le satiné, nuls sur le mat.
c) Port web : mêmes paramètres dans liveryMat et LIV_GLSL. LQ garde son matériau standard sans vernis, et le mobile reste léger.
d) Reflets : cohérents avec le ciel et la météo actifs, de jour et de nuit, sur les trois niveaux de reflets. Toujours aucun reflet sur la tôle abîmée, rayée, sale ou brûlée. Les dégâts, la boue et la suie restent au-dessus de la finition, inchangés. Les reflets restent lisibles à pleine vitesse, en caméra de poursuite et aérienne.
e) Parité : même vue pour chaque finition dans Blender, Godot (Low et xHigh) et web (Low et xHigh). Objectifs : teinte reconnaissable à ±10°, luminance moyenne de la caisse à ±15 % de Blender, même ordre de brillance entre finitions. Ce n'est pas une calibration colorimétrique entre moteurs : dis-le et chiffre chaque écart.

# 2. Supprimer le chiffre sur le toit
- Godot : CarExtras.roof_number (scripts/vehicle/car_extras.gd) et son appel dans Livery.apply ; nœud NumeroToit ; shaders/car_num.gdshader (seul usage) à supprimer.
- Web : numTex et le décalque « dec » posé sur le toit dans Car.build.
- Garde le numéro des portières (uniform num de car_paint, uNum et uDoor du web) et le sélecteur « Numéro » du garage.
- Mets à jour guides/agents/interface.md (« numéros sur le toit » devient « numéros sur les portières ») et log.md.
- Vérifie : plus aucune référence (grep NumeroToit, roof_number, car_num, numTex), toit propre en Low et xHigh, en vue aérienne, en cockpit et après un tonneau, dans les deux versions.

# 3. Vérifier la pose des peintures sur toutes les carrosseries
Périmètre : tous les véhicules de VehicleTypes.TYPES (30 au départ, plus ceux fusionnés d'ici là, Classics compris). Liste-les d'abord.
Écris un test reproductible dans tools/regression/ (Godot et web, même scénario, sur le modèle de tools/damage_test) qui contrôle, pour chaque véhicule :
1. Les matériaux : toutes les surfaces dont le matériau d'origine est « paint » ou « cargo » portent la peinture (même couleur, mêmes liv_*), y compris les panneaux détachables (capot, coffre, portes, ailes, pare-chocs, rétroviseurs) avant et après arrachement. Vitres, optiques, pneus, jantes, chromes et garnitures noires ne sont jamais peints. Signale toute surface orpheline.
2. La pose visuelle : rendu à deux couleurs-témoins très différentes, sans dégâts, lumière identique, 6 vues par véhicule (profil gauche et droit, face, arrière, dessus, trois-quarts avant), en Low et xHigh. Mesure le pourcentage de pixels de caisse non peints ou d'une autre couleur (masque érodé de 2 px pour écarter l'anticrénelage).
3. Les décorations : pour chaque décoration (double bande, bande centrale, bande latérale, deux tons, damier, peinture de guerre 1 et 2) et chaque skin de Shop.SKINS (le skin « mixer » est réservé aux camions), la bande est au bon niveau de caisse (ni sur les vitres, ni sur les passages de roue, ni dans le vide), symétrique entre les flancs, continue d'un panneau à l'autre, sans étirement sur les surfaces rasantes. Le numéro de portière tombe sur la porte (meta door). Contrôle en priorité les camions (cabine + caisson ou benne), les pick-up, les 4x4 hauts, les SUV à toit étagé, les voitures basses et le Wrangler (jp).
4. Le compte rendu : mosaïque véhicules × vues, tableau des échecs (véhicule, vue, décoration, % de pixels fautifs, cause). Corrige à la source (L2, door, roof dans blend_cars.py avec réexport ciblé du seul véhicule concerné, ou paramètres de livery), jamais à la main dans un .glb ou vehicles_meta.gd.
Objectifs : 0 surface orpheline, moins de 0,5 % de pixels de caisse non peints par vue, aucune décoration hors caisse.

# 4. Ajouter des peintures
- Couleurs gratuites : au moins +10 en Classique et Nawak, +6 en Fury (Shop.BODY et CUST_COL). Elles doivent être bien distinctes entre elles et des existantes (test en teinte et en niveaux de gris), et lisibles sur toutes les arènes, de jour comme de nuit.
- Peintures premium : au moins +10 en Classique et Nawak, +6 en Fury (Shop.PREMIUM et PREM), réparties sur les finitions du point 1. Noms français dans le ton du jeu, sans nom de marque ni code de peinture réel. Prix inchangé : PREMIUM_PRICE, 150 ★.
- Données : la finition devient une donnée de la peinture (par exemple un troisième champ). La clé d'achat reste « col:<couleur> », donc chaque peinture garde une couleur de base unique, et les anciennes sauvegardes se chargent à l'identique.
- Garde les mêmes données dans Godot et dans le web.
- Garage : chaque pastille montre sa finition (reflet). Le sélecteur reste utilisable en 720×405 et 390×844 (défilement, aucun débordement).
- Les adversaires (Livery.random) et l'équilibre du jeu sont inchangés.

# Contraintes
- Les deux versions, sauf mention contraire ; dis clairement ce qui ne s'applique qu'à une.
- Performances : FPS avant/après sur la même scène (huit voitures, Low et xHigh, matériel noté). Chaque effet se règle ou se coupe selon la qualité. Pas de surcoût mémoire notable sur le web mobile. Ne baisse aucune exigence pour masquer une régression.
- Aucun .glb, paquet .dfv.gz ni vehicles_meta.gd ne change, sauf correction ciblée du point 3, avec export du seul véhicule et comparaison avec les autres.
- Aucun logo ni nom de marque réel.

# Vérification et livraison
- Planches avant/après Blender, Godot et web (finitions × 3 véhicules × Low/xHigh, jour et nuit, trois niveaux de reflets), mosaïque et tableau du point 3, captures du garage.
- Vérifications de guides/agents/validation.md : Godot --import sans SCRIPT ERROR, console web sans erreur.
- Messages de commit « Peinture : … ». log.md complété (agent, branche, base, avant, fichiers et fonctions, tests réels, limites, portée web/Godot) et entrée de reprise.
- Dis franchement ce qui n'est pas vérifié (Safari iOS, GPU réels, calibration des couleurs entre moteurs).
```
