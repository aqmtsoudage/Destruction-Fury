# Classics · méthode et sélection

Décision de Quentin du 19 décembre 2026. Classics est une nouvelle catégorie de véhicules. Le mode de jeu Classique conserve sa fonction. Le modèle existant `ht` et son essai de vernis de la PR 108 restent indépendants. La première Classics aura sa propre géométrie et son propre identifiant.

**État au 27 décembre 2026.** Le pilote ci-dessous est livré, puis entièrement refait : [La Gouaille (`g1`)](g1.md) est la référence de modélisation de tout le jeu (extérieur, intérieur, étanchéité, moteur). Toute Classics nouvelle ou refaite suit sa [consigne](../tools/blender/prompts/vehicule-de-reference.md). Les sections suivantes gardent le cahier des charges d'origine.

## Premier modèle à valider

Volkswagen Golf I GTI de 1979, trois portes, version européenne comme référence de travail. Utiliser un surnom original en jeu et aucun badge de marque. La [fiche FIA 5731](https://historicdb.fia.com/car/volkswagen-golf-gti-typ-17-0) identifie le type 17 homologué en janvier 1979, 1 588 cm³, quatre cylindres et traction. Les extensions de compétition ne définissent pas la carrosserie de série. La [chronologie Volkswagen](https://www.volkswagen-newsroom.com/en/golf-1-gti-19761983-19498) permet de distinguer les pare-chocs à habillage plastique introduits en 1978 et les petits feux arrière antérieurs à leur agrandissement. Écarter les doubles optiques de la série spéciale de 1983.

1. Réunir le plan quatre vues coté et les photos de cette phase suivant le [guide de modélisation](../tools/blender/prompts/modelisation-vehicule.md). Consigner provenance, cotes et divergences. Les deux fiches ci-dessus ne suffisent pas à valider le plan. Conserver les références externes hors du dépôt.
2. Construire la silhouette nue dans Blender. Contrôler le profil du hayon, le montant arrière, le décrochement du capot, les vitrages, les arches et les proportions de la face avant. Livrer profil, face, arrière et dessus orthographiques avec [recouvrement](../tools/blender/prompts/recouvrement-plan.md) et vues trois-quarts sans peinture ni badge. Vérifier la reconnaissance de la Golf à cette étape.
3. Valider les ouvrants, le raccord toit/vitrage, les optiques, les points d’attache et les roues avec WHEELCLASH 0. Produire les deux qualités du seul nouvel identifiant. Vérifier le [parcours d’intégration](agents/vehicules.md) dans les deux moteurs, en particulier la catégorie, le garage, la sélection, la sauvegarde, le cockpit et les kits Fury et Nawak. Conserver les 30 modèles existants. Séparer les décisions d’équilibrage.
4. Capturer dans le jeu la base neutre et les matières finales à caméra et lumière constantes. Puis comparer véhicule intact et endommagé sur les six [chocs de référence](agents/degats.md), Low et xHigh, Godot et web. Contrôler les déformations de baie après tonneau. Conserver les captures et mesures avant toute extension à d’autres modèles.

## Après validation de la Golf

Le noyau est de six voitures, Golf comprise. La **Peugeot 205 GTI 1.9** vérifie que la méthode se transpose à une autre compacte avec son propre profil. La **Ford Escort RS Cosworth** éprouve les ailes et le grand aileron. Viennent aussi la Renault 5 GT Turbo, la BMW M3 E30 deux portes et la Lancia Delta HF Integrale Evoluzione. Leur ordre reste ouvert.

Deux extensions possibles portent le total à huit. La Toyota Sprinter Trueno AE86 introduit les phares escamotables et l’Opel Manta B GSi un coupé à capot long. Ne pas lancer ces modèles en parallèle du pilote.

Dixième Classics, livrée le 25 décembre 2026 : **La Catapulte** (`aq`), Audi Sport quattro de route de 1984. Mesures, sources et limites dans [aq.md](aq.md).
