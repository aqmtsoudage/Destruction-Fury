# Prompts Blender pour les décors et les véhicules

Prompts à donner à Claude (ou Codex) pour améliorer les décors et les véhicules du jeu avec les scripts de ce dossier.
Coller le **bloc commun**, puis le ou les modules voulus.

Structure tirée des patterns de Prompting Master Brain (rôle et objectif, pourquoi, étapes, aller au-delà du minimum, vérification).
Réglages Cycles tirés du manuel officiel de Blender, section Cycles : https://docs.blender.org/manual/en/latest/render/cycles/index.html (consulté le 14/12/2026).

Arènes du jeu (tools/gen_arenas.py) : Stade, Clairière, Skatepark, Dôme, Casse auto, Parking, City, Champ de maïs, Alaska, Pacific Fury, Une promenade dans les bois, Le Réveil du Volcan.

**Index modulaire.** Ce fichier remplace le grand fichier de prompts : ouvre le bloc commun et les seuls modules utiles. Pour une nouvelle arène, lire aussi le module de charte et les modules thématiques nécessaires. Pour tout véhicule nouveau ou refait, lire d'abord le véhicule de référence, La Gouaille (`g1`) : attendus extérieur, intérieur, étanchéité et moteur. Le recouvrement est obligatoire pour les catégories prévues par le protocole. Pour les dégâts in-game, lire le guide Dégâts ; ajouter le bloc commun uniquement si Blender est concerné. Les titres historiques sont conservés pour permettre la reprise des anciens liens.

## Bloc commun (toujours en premier)

[Ouvrir les consignes complètes](prompts/commun.md).

## Module Stade / Stade XL

[Ouvrir les consignes complètes](prompts/decors.md).

## Module Clairière

[Ouvrir les consignes complètes](prompts/decors.md).

## Module Casse auto

[Ouvrir les consignes complètes](prompts/decors.md).

## Module City

[Ouvrir les consignes complètes](prompts/decors.md).

## Module Mobilier

[Ouvrir les consignes complètes](prompts/decors.md).

## Module Campagne

[Ouvrir les consignes complètes](prompts/decors.md).

## Module Fonds de paysage

[Ouvrir les consignes complètes](prompts/ciel-paysage.md).

## Module Animations

[Ouvrir les consignes complètes](prompts/animations.md).

## Module Ciel

[Ouvrir les consignes complètes](prompts/ciel-paysage.md).

## Module Charte graphique des nouvelles maps

[Ouvrir les consignes complètes](prompts/nouvelle-arene.md).

## Module Rendu des véhicules

[Ouvrir les consignes complètes](prompts/rendu-vehicule.md).

## Module Peintures des carrosseries

[Ouvrir les consignes complètes](prompts/peintures-vehicule.md).

## Module Modélisation d'un véhicule (copie d'un modèle réel)

[Ouvrir les consignes complètes](prompts/modelisation-vehicule.md) ; [références des véhicules](prompts/references-vehicules.md).

## Véhicule de référence (niveau exigé pour tout véhicule nouveau ou refait)

La Gouaille (`g1`), référence actuelle de la modélisation globale : [attendus par domaine](prompts/vehicule-de-reference.md#2-attendus-par-domaine), [nouveautés à reprendre](prompts/vehicule-de-reference.md#9-nouveautés-à-reprendre), [contrôles](prompts/vehicule-de-reference.md#10-contrôles).

[Ouvrir les consignes complètes](prompts/vehicule-de-reference.md).

## Module Recouvrement du plan coté (voitures, 4x4 et SUV)

[Ouvrir les consignes complètes](prompts/recouvrement-plan.md).

## Module Dégâts réalistes des véhicules

[Ouvrir les consignes complètes](../../guides/agents/degats.md).
