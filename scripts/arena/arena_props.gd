class_name ArenaProps
extends Node3D
## Bottes de paille, plots de chantier et mobilier urbain (arène City) que les voitures renversent
## (« props » du jeu web).
## Chaque accessoire est un petit RigidBody3D (couche 3) : il ne gêne ni les rayons de suspension
## ni les dégâts des voitures (main.gd ignore les contacts avec les accessoires).
## Comme dans le jeu web (propStep / propHit) : une botte heurtée à plus de 9 m/s éclate en paille,
## et un accessoire presque arrêté se repose sur sa face la plus proche (redressement).
## Placements repris du jeu web (PLACE), pour chaque arène.

const LAYER_PROPS := 4
const BURST_SPEED := 9.0

## Mobilier urbain de la City. h = demi-dimensions, m = masse (kg), r = rayon au sol, cyl = collision
## en cylindre ; pièces : ["b", largeur, hauteur, profondeur, x, y, z, couleur] (boîte) ou
## ["c", rayon, hauteur, 0, x, y, z, couleur] (cylindre), y compté depuis le sol.
const FURN := {
	# Champ de maïs ("h" : cylindre couché le long de x).
	"rbale": {"h": Vector3(0.65, 0.6, 0.6), "m": 200.0, "r": 0.8, "cyl": false, "parts": [
		["h", 0.6, 1.3, 0.0, 0.0, 0.6, 0.0, 0xc9a24e], ["h", 0.605, 0.06, 0.0, 0.3, 0.6, 0.0, 0x6b4a22],
		["h", 0.605, 0.06, 0.0, -0.3, 0.6, 0.0, 0x6b4a22]]},
	"barrel": {"h": Vector3(0.3, 0.45, 0.3), "m": 20.0, "r": 0.32, "cyl": true, "parts": [
		["c", 0.3, 0.9, 0.0, 0.0, 0.45, 0.0, 0x2f5f9a], ["c", 0.31, 0.05, 0.0, 0.0, 0.25, 0.0, 0x333333],
		["c", 0.31, 0.05, 0.0, 0.0, 0.65, 0.0, 0x333333]]},
	"crate": {"h": Vector3(0.4, 0.4, 0.4), "m": 15.0, "r": 0.45, "cyl": false, "burst": Color(0.62, 0.45, 0.26, 1.0), "parts": [
		["b", 0.8, 0.8, 0.8, 0.0, 0.4, 0.0, 0xa87a46], ["b", 0.82, 0.1, 0.82, 0.0, 0.4, 0.0, 0x7a5430]]},
	"scarecrow": {"h": Vector3(0.12, 0.95, 0.12), "m": 8.0, "r": 0.5, "cyl": true, "parts": [
		["b", 0.08, 1.9, 0.08, 0.0, 0.95, 0.0, 0x6b4a22], ["b", 1.1, 0.07, 0.07, 0.0, 1.45, 0.0, 0x6b4a22],
		["b", 0.5, 0.55, 0.22, 0.0, 1.3, 0.0, 0x8a2f24], ["b", 0.24, 0.26, 0.22, 0.0, 1.72, 0.0, 0xd8c08a],
		["c", 0.22, 0.04, 0.0, 0.0, 1.86, 0.0, 0x4a3a22], ["c", 0.11, 0.14, 0.0, 0.0, 1.94, 0.0, 0x4a3a22]]},
	"pumpkin": {"h": Vector3(0.28, 0.2, 0.28), "m": 6.0, "r": 0.3, "cyl": true, "burst": Color(0.88, 0.45, 0.11, 1.0), "parts": [
		["c", 0.28, 0.36, 0.0, 0.0, 0.2, 0.0, 0xe0741c], ["c", 0.03, 0.1, 0.0, 0.0, 0.42, 0.0, 0x3d5a22]]},
	# Champ de maïs : bidon de lait galvanisé, sac de grain en jute (éclate au-delà de 6 m/s), brouette.
	"churn": {"h": Vector3(0.18, 0.34, 0.18), "m": 12.0, "r": 0.2, "cyl": true, "parts": [
		["c", 0.17, 0.5, 0.0, 0.0, 0.25, 0.0, 0x9aa0a4], ["c", 0.11, 0.14, 0.0, 0.0, 0.57, 0.0, 0x8e9498],
		["c", 0.15, 0.04, 0.0, 0.0, 0.66, 0.0, 0xaab0b4], ["b", 0.03, 0.1, 0.06, 0.17, 0.5, 0.0, 0x6e7478],
		["b", 0.03, 0.1, 0.06, -0.17, 0.5, 0.0, 0x6e7478]]},
	"sack": {"h": Vector3(0.38, 0.14, 0.21), "m": 25.0, "r": 0.4, "cyl": false, "burst": Color(0.78, 0.66, 0.42, 1.0), "bv": 6.0, "parts": [
		["b", 0.7, 0.24, 0.42, 0.0, 0.12, 0.0, 0x9a7e52], ["b", 0.5, 0.06, 0.34, 0.0, 0.26, 0.0, 0xa88c5e],
		["b", 0.1, 0.16, 0.2, 0.4, 0.13, 0.0, 0x7a6240], ["b", 0.04, 0.25, 0.43, -0.12, 0.12, 0.0, 0x6e5838]]},
	"barrow": {"h": Vector3(0.33, 0.36, 0.68), "m": 16.0, "r": 0.5, "cyl": false, "parts": [
		["b", 0.44, 0.12, 0.58, 0.0, 0.4, 0.02, 0x35604a], ["b", 0.62, 0.16, 0.8, 0.0, 0.54, 0.02, 0x3d6a4a],
		["b", 0.66, 0.03, 0.84, 0.0, 0.635, 0.02, 0x2f5238], ["h", 0.2, 0.09, 0.0, 0.0, 0.2, 0.6, 0x1c1c1e],
		["h", 0.08, 0.1, 0.0, 0.0, 0.2, 0.6, 0x8a8e92], ["b", 0.03, 0.2, 0.03, 0.07, 0.29, 0.6, 0x2a2a2c],
		["b", 0.03, 0.2, 0.03, -0.07, 0.29, 0.6, 0x2a2a2c], ["b", 0.17, 0.03, 0.26, 0.0, 0.385, 0.5, 0x2a2a2c],
		["b", 0.04, 0.04, 1.3, 0.27, 0.36, -0.32, 0x7a5a38], ["b", 0.04, 0.04, 1.3, -0.27, 0.36, -0.32, 0x7a5a38],
		["b", 0.04, 0.34, 0.04, 0.25, 0.17, -0.3, 0x2a2a2c], ["b", 0.04, 0.34, 0.04, -0.25, 0.17, -0.3, 0x2a2a2c]]},
	# Stade : pneu couché et barrière de chantier légère (rail à bandes rouges et blanches).
	"tire": {"h": Vector3(0.34, 0.11, 0.34), "m": 9.0, "r": 0.36, "cyl": true, "parts": [
		["c", 0.34, 0.22, 0.0, 0.0, 0.11, 0.0, 0x1a1918], ["c", 0.19, 0.225, 0.0, 0.0, 0.11, 0.0, 0x3a3836]]},
	"cbar": {"h": Vector3(0.9, 0.47, 0.25), "m": 12.0, "r": 0.5, "cyl": false, "parts": [
		["b", 0.6, 0.2, 0.04, -0.6, 0.82, 0.0, 0xd8301c], ["b", 0.6, 0.2, 0.04, 0.0, 0.82, 0.0, 0xf2efe6],
		["b", 0.6, 0.2, 0.04, 0.6, 0.82, 0.0, 0xd8301c], ["b", 0.05, 0.9, 0.05, 0.8, 0.45, 0.0, 0x5a5a5a],
		["b", 0.05, 0.9, 0.05, -0.8, 0.45, 0.0, 0x5a5a5a], ["b", 0.12, 0.06, 0.5, 0.8, 0.03, 0.0, 0x4a4a4a],
		["b", 0.12, 0.06, 0.5, -0.8, 0.03, 0.0, 0x4a4a4a]]},
	# Clairière : rondin couché (renversable) et palette en bois (éclate).
	"log": {"h": Vector3(0.6, 0.12, 0.12), "m": 30.0, "r": 0.6, "cyl": false, "parts": [
		["h", 0.12, 1.2, 0.0, 0.0, 0.12, 0.0, 0x5a4030], ["h", 0.1, 0.01, 0.0, 0.6, 0.12, 0.0, 0xb8925e],
		["h", 0.1, 0.01, 0.0, -0.6, 0.12, 0.0, 0xb8925e]]},
	"pallet": {"h": Vector3(0.6, 0.072, 0.4), "m": 20.0, "r": 0.65, "cyl": false, "burst": Color(0.72, 0.6, 0.41, 1.0), "parts": [
		["b", 1.2, 0.022, 0.12, 0.0, 0.133, -0.34, 0xb89868], ["b", 1.2, 0.022, 0.12, 0.0, 0.133, -0.17, 0xb89868],
		["b", 1.2, 0.022, 0.12, 0.0, 0.133, 0.0, 0xb89868], ["b", 1.2, 0.022, 0.12, 0.0, 0.133, 0.17, 0xb89868],
		["b", 1.2, 0.022, 0.12, 0.0, 0.133, 0.34, 0xb89868], ["b", 1.2, 0.1, 0.1, 0.0, 0.072, -0.35, 0x9a7a52],
		["b", 1.2, 0.1, 0.1, 0.0, 0.072, 0.0, 0x9a7a52], ["b", 1.2, 0.1, 0.1, 0.0, 0.072, 0.35, 0x9a7a52],
		["b", 0.1, 0.022, 0.8, -0.55, 0.011, 0.0, 0xb89868], ["b", 0.1, 0.022, 0.8, 0.0, 0.011, 0.0, 0xb89868],
		["b", 0.1, 0.022, 0.8, 0.55, 0.011, 0.0, 0xb89868]]},
	"bench": {"h": Vector3(0.8, 0.42, 0.28), "m": 35.0, "r": 0.85, "cyl": false, "parts": [
		["b", 1.6, 0.06, 0.45, 0.0, 0.44, 0.03, 0x8a5a2b], ["b", 1.6, 0.34, 0.05, 0.0, 0.67, -0.22, 0x8a5a2b],
		["b", 0.06, 0.42, 0.45, 0.65, 0.21, 0.03, 0x1f3a2a], ["b", 0.06, 0.42, 0.45, -0.65, 0.21, 0.03, 0x1f3a2a]]},
	"bin": {"h": Vector3(0.26, 0.4, 0.26), "m": 9.0, "r": 0.3, "cyl": true, "parts": [
		["c", 0.24, 0.72, 0.0, 0.0, 0.36, 0.0, 0x1f3a2a], ["c", 0.26, 0.08, 0.0, 0.0, 0.76, 0.0, 0x2c2c2c]]},
	"bollard": {"h": Vector3(0.09, 0.5, 0.09), "m": 7.0, "r": 0.14, "cyl": true, "parts": [
		["c", 0.07, 1.0, 0.0, 0.0, 0.5, 0.0, 0x2a2a2a], ["c", 0.085, 0.08, 0.0, 0.0, 0.9, 0.0, 0xe8e4d8]]},
	"table": {"h": Vector3(0.38, 0.37, 0.38), "m": 8.0, "r": 0.42, "cyl": true, "parts": [
		["c", 0.38, 0.04, 0.0, 0.0, 0.72, 0.0, 0xd8d2c4], ["c", 0.035, 0.68, 0.0, 0.0, 0.36, 0.0, 0x333333],
		["c", 0.22, 0.03, 0.0, 0.0, 0.015, 0.0, 0x333333]]},
	# Parking : chariot de supermarché (grille d'acier, poignée rouge, quatre roulettes) ; il éclate en
	# éclats de métal au-delà de 7 m/s ("bv"), sinon il se renverse et glisse.
	"cart": {"h": Vector3(0.3, 0.5, 0.48), "m": 16.0, "r": 0.5, "cyl": false, "burst": Color(0.62, 0.65, 0.68, 1.0), "bv": 7.0, "parts": [
		["b", 0.52, 0.03, 0.8, 0.0, 0.42, 0.05, 0x8e959a], ["b", 0.02, 0.38, 0.82, 0.27, 0.62, 0.05, 0xaab1b6],
		["b", 0.02, 0.38, 0.82, -0.27, 0.62, 0.05, 0xaab1b6], ["b", 0.5, 0.36, 0.02, 0.0, 0.62, 0.46, 0xaab1b6],
		["b", 0.56, 0.42, 0.02, 0.0, 0.64, -0.36, 0xaab1b6], ["b", 0.6, 0.05, 0.05, 0.0, 0.98, -0.44, 0xc0281c],
		["b", 0.46, 0.02, 0.6, 0.0, 0.16, 0.0, 0x8e959a], ["b", 0.03, 0.4, 0.03, 0.22, 0.22, 0.4, 0x7d8489],
		["b", 0.03, 0.4, 0.03, -0.22, 0.22, 0.4, 0x7d8489], ["b", 0.03, 0.4, 0.03, 0.24, 0.22, -0.36, 0x7d8489],
		["b", 0.03, 0.4, 0.03, -0.24, 0.22, -0.36, 0x7d8489], ["b", 0.04, 0.1, 0.1, 0.22, 0.05, 0.4, 0x1e1e20],
		["b", 0.04, 0.1, 0.1, -0.22, 0.05, 0.4, 0x1e1e20], ["b", 0.04, 0.1, 0.1, 0.24, 0.05, -0.36, 0x1e1e20],
		["b", 0.04, 0.1, 0.1, -0.24, 0.05, -0.36, 0x1e1e20]]},
	# Casse auto : fût rouillé, siège de voiture déposé, bidon d'essence (léger : il part loin).
	"drum": {"h": Vector3(0.29, 0.445, 0.29), "m": 18.0, "r": 0.31, "cyl": true, "parts": [
		["c", 0.29, 0.88, 0.0, 0.0, 0.44, 0.0, 0x7a4326], ["c", 0.3, 0.045, 0.0, 0.0, 0.3, 0.0, 0x4d2d1c],
		["c", 0.3, 0.045, 0.0, 0.0, 0.6, 0.0, 0x4d2d1c], ["c", 0.25, 0.012, 0.0, 0.0, 0.884, 0.0, 0x35241c]]},
	"seat": {"h": Vector3(0.26, 0.56, 0.27), "m": 14.0, "r": 0.38, "cyl": false, "parts": [
		["b", 0.5, 0.14, 0.5, 0.0, 0.3, 0.02, 0x4a3326], ["b", 0.5, 0.62, 0.13, 0.0, 0.66, -0.2, 0x4a3326],
		["b", 0.26, 0.17, 0.1, 0.0, 1.03, -0.2, 0x3a2820], ["b", 0.42, 0.18, 0.36, 0.0, 0.16, 0.02, 0x1c1c1e],
		["b", 0.05, 0.05, 0.5, 0.2, 0.045, 0.02, 0x2a2a2c], ["b", 0.05, 0.05, 0.5, -0.2, 0.045, 0.02, 0x2a2a2c]]},
	"jerry": {"h": Vector3(0.175, 0.25, 0.09), "m": 4.0, "r": 0.2, "cyl": false, "parts": [
		["b", 0.35, 0.44, 0.17, 0.0, 0.22, 0.0, 0x8a2a1c], ["b", 0.2, 0.035, 0.05, -0.03, 0.475, 0.0, 0x6e2016],
		["c", 0.03, 0.06, 0.0, 0.12, 0.47, 0.0, 0x1e1e1e]]},
	# Parking : bac roulant, séparateur de voie en plastique, panneau sur pied lesté.
	"wbin": {"h": Vector3(0.3, 0.53, 0.37), "m": 13.0, "r": 0.42, "cyl": false, "parts": [
		["b", 0.56, 0.86, 0.66, 0.0, 0.57, 0.03, 0x2f5a3a], ["b", 0.6, 0.06, 0.74, 0.0, 1.03, 0.02, 0x244a2e],
		["b", 0.5, 0.04, 0.06, 0.0, 1.0, -0.38, 0x244a2e], ["h", 0.1, 0.06, 0.0, 0.25, 0.1, -0.27, 0x18181a],
		["h", 0.1, 0.06, 0.0, -0.25, 0.1, -0.27, 0x18181a], ["b", 0.5, 0.05, 0.05, 0.0, 0.1, -0.27, 0x3a3a3c],
		["b", 0.08, 0.14, 0.08, 0.2, 0.07, 0.28, 0x244a2e], ["b", 0.08, 0.14, 0.08, -0.2, 0.07, 0.28, 0x244a2e]]},
	"sepa": {"h": Vector3(0.5, 0.3, 0.2), "m": 9.0, "r": 0.5, "cyl": false, "parts": [
		["b", 1.0, 0.18, 0.4, 0.0, 0.09, 0.0, 0xc8321e], ["b", 0.96, 0.42, 0.24, 0.0, 0.39, 0.0, 0xc8321e],
		["b", 0.98, 0.1, 0.26, 0.0, 0.42, 0.0, 0xf0ece2]]},
	"sign": {"h": Vector3(0.3, 0.9, 0.25), "m": 9.0, "r": 0.32, "cyl": false, "parts": [
		["b", 0.5, 0.06, 0.5, 0.0, 0.03, 0.0, 0x1e1e20], ["b", 0.05, 1.7, 0.05, 0.0, 0.88, 0.0, 0x8a8e92],
		["b", 0.6, 0.6, 0.03, 0.0, 1.5, 0.03, 0xf2efe6], ["b", 0.5, 0.5, 0.035, 0.0, 1.5, 0.032, 0x1f4fa0]]},
	# City : chevalet de trottoir (cadre en bois, ardoise, traits de craie, aucune inscription) et jardinière en bois au buis taillé.
	"aboard": {"h": Vector3(0.3, 0.52, 0.13), "m": 6.0, "r": 0.34, "cyl": false, "parts": [
		["b", 0.58, 0.86, 0.035, 0.0, 0.57, 0.09, 0x7a5a38], ["b", 0.58, 0.86, 0.035, 0.0, 0.57, -0.09, 0x7a5a38],
		["b", 0.58, 0.04, 0.2, 0.0, 1.01, 0.0, 0x6a4c2e], ["b", 0.48, 0.66, 0.012, 0.0, 0.6, 0.112, 0x20262a],
		["b", 0.3, 0.03, 0.006, 0.0, 0.8, 0.121, 0xe8e4d8], ["b", 0.36, 0.02, 0.006, 0.0, 0.68, 0.121, 0xd8d2c4],
		["b", 0.24, 0.02, 0.006, -0.05, 0.6, 0.121, 0xd8d2c4], ["b", 0.3, 0.02, 0.006, 0.02, 0.52, 0.121, 0xd8d2c4],
		["b", 0.48, 0.66, 0.012, 0.0, 0.6, -0.112, 0x20262a]]},
	"planter": {"h": Vector3(0.47, 0.5, 0.24), "m": 28.0, "r": 0.5, "cyl": false, "parts": [
		["b", 0.9, 0.42, 0.44, 0.0, 0.25, 0.0, 0x6e4a2c], ["b", 0.94, 0.05, 0.48, 0.0, 0.47, 0.0, 0x5a3c24],
		["b", 0.06, 0.05, 0.4, 0.36, 0.025, 0.0, 0x3a2a1c], ["b", 0.06, 0.05, 0.4, -0.36, 0.025, 0.0, 0x3a2a1c],
		["b", 0.82, 0.36, 0.36, 0.0, 0.67, 0.0, 0x2f5a2a], ["b", 0.6, 0.16, 0.26, 0.0, 0.92, 0.0, 0x3a6a30]]},
	"chair": {"h": Vector3(0.22, 0.43, 0.22), "m": 4.0, "r": 0.28, "cyl": false, "parts": [
		["b", 0.4, 0.04, 0.4, 0.0, 0.45, 0.0, 0xb03a2e], ["b", 0.4, 0.4, 0.04, 0.0, 0.66, -0.19, 0xb03a2e],
		["b", 0.03, 0.44, 0.03, 0.17, 0.22, 0.17, 0x333333], ["b", 0.03, 0.44, 0.03, -0.17, 0.22, 0.17, 0x333333],
		["b", 0.03, 0.44, 0.03, 0.17, 0.22, -0.17, 0x333333], ["b", 0.03, 0.44, 0.03, -0.17, 0.22, -0.17, 0x333333]]},
	# Pacific Fury : terrasse de l'hôtel de plage, toute blanche : table, chaise, parasol fermé, fauteuil, palmier en pot, panneau de
	# verre du garde-corps, travée de la pergola, bar rond (les trois derniers éclatent). Mêmes mesures que dans docs/index.html.
	"hotab": {"h": Vector3(0.42, 0.375, 0.42), "m": 11.0, "r": 0.5, "cyl": false, "parts": [
		["b", 0.84, 0.05, 0.84, 0.0, 0.725, 0.0, 0xf4f3ee], ["b", 0.07, 0.7, 0.07, 0.36, 0.35, 0.36, 0xe6e5e0],
		["b", 0.07, 0.7, 0.07, -0.36, 0.35, 0.36, 0xe6e5e0], ["b", 0.07, 0.7, 0.07, 0.36, 0.35, -0.36, 0xe6e5e0],
		["b", 0.07, 0.7, 0.07, -0.36, 0.35, -0.36, 0xe6e5e0]]},
	"hocha": {"h": Vector3(0.24, 0.43, 0.25), "m": 4.0, "r": 0.3, "cyl": false, "parts": [
		["b", 0.46, 0.05, 0.46, 0.0, 0.45, 0.0, 0xf6f5f0], ["b", 0.46, 0.42, 0.05, 0.0, 0.67, -0.21, 0xf0efea],
		["b", 0.05, 0.44, 0.44, 0.21, 0.23, 0.0, 0xdedcd6], ["b", 0.05, 0.44, 0.44, -0.21, 0.23, 0.0, 0xdedcd6],
		["b", 0.05, 0.04, 0.4, 0.22, 0.64, 0.0, 0xf0efea], ["b", 0.05, 0.04, 0.4, -0.22, 0.64, 0.0, 0xf0efea],
		["b", 0.34, 0.05, 0.34, 0.0, 0.49, 0.02, 0x4a4478]]},
	"hopar": {"h": Vector3(0.3, 1.4, 0.3), "m": 16.0, "r": 0.34, "cyl": false, "parts": [
		["c", 0.03, 2.8, 0.0, 0.0, 1.4, 0.0, 0xd8d6d0], ["c", 0.15, 1.5, 0.0, 0.0, 1.75, 0.0, 0xe9e5dc],
		["c", 0.1, 0.35, 0.0, 0.0, 2.6, 0.0, 0xe2ded4], ["c", 0.19, 0.18, 0.0, 0.0, 1.02, 0.0, 0xdcd8ce],
		["b", 0.6, 0.08, 0.6, 0.0, 0.04, 0.0, 0xbfbdb6]]},
	"hofau": {"h": Vector3(0.42, 0.38, 0.42), "m": 15.0, "r": 0.5, "cyl": false, "parts": [
		["b", 0.84, 0.3, 0.84, 0.0, 0.2, 0.0, 0xf2f1ec], ["b", 0.84, 0.42, 0.16, 0.0, 0.55, -0.34, 0xf2f1ec],
		["b", 0.14, 0.26, 0.7, 0.35, 0.46, 0.06, 0xebe9e3], ["b", 0.14, 0.26, 0.7, -0.35, 0.46, 0.06, 0xebe9e3],
		["b", 0.54, 0.1, 0.6, 0.0, 0.4, 0.06, 0xfbfaf6]]},
	"hopot": {"h": Vector3(0.36, 0.75, 0.36), "m": 32.0, "r": 0.42, "cyl": false, "parts": [
		["c", 0.36, 0.62, 0.0, 0.0, 0.31, 0.0, 0xf3f2ed], ["c", 0.4, 0.08, 0.0, 0.0, 0.64, 0.0, 0xffffff],
		["c", 0.05, 0.4, 0.0, 0.0, 0.85, 0.0, 0x6a5238], ["b", 0.9, 0.03, 0.1, 0.0, 1.12, 0.0, 0x5c7a3a],
		["b", 0.1, 0.03, 0.9, 0.0, 1.16, 0.0, 0x66843f], ["b", 0.1, 0.6, 0.03, 0.1, 1.25, 0.05, 0x6c8a44],
		["b", 0.03, 0.55, 0.1, -0.08, 1.24, -0.05, 0x587638]]},
	"hovit": {"h": Vector3(1.22, 0.5, 0.05), "m": 22.0, "r": 0.7, "cyl": false, "burst": Color(0.66, 0.84, 0.82, 1.0), "bv": 2.5, "parts": [
		["b", 2.36, 0.86, 0.03, 0.0, 0.5, 0.0, 0xa9c8c4], ["b", 2.44, 0.04, 0.05, 0.0, 0.96, 0.0, 0xdfe6e4],
		["b", 0.05, 1.0, 0.07, 1.2, 0.5, 0.0, 0xc9cdcc], ["b", 0.05, 1.0, 0.07, -1.2, 0.5, 0.0, 0xc9cdcc]]},
	"hoper": {"h": Vector3(1.46, 1.3, 2.0), "m": 60.0, "r": 1.5, "cyl": false, "burst": Color(0.95, 0.94, 0.9, 1.0), "bv": 2.0, "parts": [
		["b", 0.12, 2.5, 0.12, 1.4, 1.25, 1.9, 0xf4f3ef], ["b", 0.12, 2.5, 0.12, -1.4, 1.25, 1.9, 0xf4f3ef],
		["b", 0.12, 2.5, 0.12, 1.4, 1.25, -1.9, 0xf4f3ef], ["b", 0.12, 2.5, 0.12, -1.4, 1.25, -1.9, 0xf4f3ef],
		["b", 0.1, 0.16, 4.1, 1.4, 2.52, 0.0, 0xf4f3ef], ["b", 0.1, 0.16, 4.1, -1.4, 2.52, 0.0, 0xf4f3ef],
		["b", 2.96, 0.07, 0.12, 0.0, 2.62, -1.8, 0xe9e8e3], ["b", 2.96, 0.07, 0.12, 0.0, 2.62, -1.2, 0xe9e8e3],
		["b", 2.96, 0.07, 0.12, 0.0, 2.62, -0.6, 0xe9e8e3], ["b", 2.96, 0.07, 0.12, 0.0, 2.62, 0.0, 0xe9e8e3],
		["b", 2.96, 0.07, 0.12, 0.0, 2.62, 0.6, 0xe9e8e3], ["b", 2.96, 0.07, 0.12, 0.0, 2.62, 1.2, 0xe9e8e3],
		["b", 2.96, 0.07, 0.12, 0.0, 2.62, 1.8, 0xe9e8e3]]},
	"hobar": {"h": Vector3(1.5, 0.55, 1.5), "m": 90.0, "r": 1.55, "cyl": true, "burst": Color(0.94, 0.93, 0.9, 1.0), "bv": 2.5, "parts": [
		["c", 1.5, 1.0, 0.0, 0.0, 0.5, 0.0, 0xf4f3ef], ["c", 1.6, 0.08, 0.0, 0.0, 1.04, 0.0, 0xffffff],
		["c", 1.15, 0.05, 0.0, 0.0, 1.07, 0.0, 0x33363a], ["c", 0.04, 2.4, 0.0, 0.0, 1.9, 0.0, 0xd8d6d0],
		["c", 0.17, 1.3, 0.0, 0.0, 2.3, 0.0, 0xe9e5dc]]},
}

var arena: Arena
## Maillage et collision de chaque type de mobilier déjà construit.
var _furn := {}
var _bale_mesh: Mesh
var _bale_shape: BoxShape3D
var _cone_mesh: ArrayMesh
var _cone_shape: CylinderShape3D
var _bale_mat: StandardMaterial3D
var _cone_mat: StandardMaterial3D


## Un accessoire : relève ses chocs avec les voitures et se redresse quand il ralentit.
class Prop extends RigidBody3D:
	var bale := false              # éclate au-delà de bv (botte, cagette, citrouille, chariot)
	var bv := ArenaProps.BURST_SPEED
	var bcol := Color(0.82, 0.66, 0.32, 1.0)
	var props: ArenaProps
	var _pv := Vector3.ZERO        # vitesse au pas précédent (avant le choc)
	var _gone := false

	func _integrate_forces(st: PhysicsDirectBodyState3D) -> void:
		var dt := st.step
		var lv := st.linear_velocity
		var nc := st.get_contact_count()
		if bale and not _gone:
			for i in nc:
				if not (st.get_contact_collider_object(i) is Car):
					continue
				# Vitesse de choc le long de la normale, dans le plan (propHit du jeu web).
				var n := st.get_contact_local_normal(i)
				var nh := Vector2(n.x, n.z)
				if nh.length() < 0.2:
					continue
				var cv := st.get_contact_collider_velocity_at_position(i)
				var vn := absf(Vector2(cv.x - _pv.x, cv.z - _pv.z).dot(nh.normalized()))
				if vn > bv:
					_gone = true
					props._burst.call_deferred(self, st.transform.origin, Vector3(cv.x, 0.0, cv.z))
					break
		# Redressement : posé et lent, il tourne vers sa face la plus proche (5 /s, comme le jeu web),
		# face posée à plat sur le sol (normale du contact, pour ne pas lutter contre les virages relevés).
		if nc > 0 and lv.length_squared() < 2.5:
			var up := Vector3.ZERO
			for i in nc:
				if not (st.get_contact_collider_object(i) is RigidBody3D):
					var n := st.get_contact_local_normal(i)
					up += n if n.y >= 0.0 else -n
			if up.length_squared() > 1e-6:
				up = up.normalized()
				var b := st.transform.basis
				var ax: Array[Vector3] = [b.x.normalized(), b.y.normalized(), b.z.normalized()]
				var k := 0
				for j in 3:
					if absf(ax[j].dot(up)) > absf(ax[k].dot(up)):
						k = j
				var pa := ax[k] * signf(ax[k].dot(up))
				var axis := pa.cross(up)
				var s := axis.length()
				if s > 0.02:
					var ang := atan2(s, pa.dot(up))
					var w := axis / s * ang * minf(1.0, dt * 5.0) / dt
					var av := st.angular_velocity
					st.angular_velocity = w + up * av.dot(up) * exp(-dt * 4.0)
		_pv = st.linear_velocity


func _init(p_arena: Arena) -> void:
	arena = p_arena
	name = "Accessoires"


func _ready() -> void:
	var bx := BoxMesh.new()
	bx.size = Vector3(0.9, 0.42, 0.46)
	_bale_mesh = bx
	_bale_shape = BoxShape3D.new()
	_bale_shape.size = bx.size
	_bale_mat = ArenaDecor.std()
	_bale_mat.albedo_texture = preload("res://assets/textures/bale_a.jpg")
	_bale_mat.normal_enabled = true
	_bale_mat.normal_texture = preload("res://assets/textures/bale_n.jpg")
	_bale_mat.normal_scale = 1.2
	_bale_mat.roughness = 0.95
	if arena.kind == Arena.DOME:
		# Dôme : bottes sous bâche turquoise, pour se détacher du sable blond (même valeur de gris sinon).
		_bale_mat.albedo_color = Color("22c7c0")
	if arena.kind == Arena.CLAIRIERE:
		_bale_mesh = _damp(bx)
		_bale_mat.vertex_color_use_as_albedo = true
	_cone_mesh = _make_cone()
	_cone_shape = CylinderShape3D.new()
	_cone_shape.radius = 0.17
	_cone_shape.height = 0.66
	_cone_mat = ArenaDecor.std()
	_cone_mat.vertex_color_use_as_albedo = true
	_cone_mat.roughness = 0.55
	_cone_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	for p in placements(arena.kind):
		_spawn(p[0], p[1], p[2], p[3])
	if arena.kind == Arena.MAIS:
		add_child(ArenaBarn.new(arena))
	if arena.kind == Arena.PARKING:
		add_child(CartShelters.new(arena))


## Clairière : bas des bottes plus sombre (paille humide), en couleur par sommet.
static func _damp(bx: BoxMesh) -> ArrayMesh:
	var a := bx.get_mesh_arrays()
	var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var c := PackedColorArray()
	c.resize(v.size())
	for i in v.size():
		c[i] = Color(0.62, 0.56, 0.46) if v[i].y < 0.0 else Color.WHITE
	a[Mesh.ARRAY_COLOR] = c
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	return m


func _spawn(type: String, x: float, z: float, ang: float) -> void:
	var bale := type == "bale"
	var fu: Dictionary = FURN.get(type, {})
	if not fu.is_empty() and not _furn.has(type):
		_furn[type] = _make_furn(fu)
	# Un accessoire posé hors de l'arène (Dôme) est ramené contre le mur, comme dans le jeu web.
	var r: float = fu["r"] if not fu.is_empty() else (0.5 if bale else 0.24)
	var sd := arena.psdf(x, z)
	if sd > -r:
		var nn := arena.psdf_normal(x, z)
		x -= nn.x * (sd + r)
		z -= nn.y * (sd + r)
	var b := Prop.new()
	b.bale = bale or fu.has("burst")
	if fu.has("burst"):
		b.bcol = fu["burst"]
		b.bv = fu.get("bv", BURST_SPEED)
	b.props = self
	b.mass = fu["m"] if not fu.is_empty() else (18.0 if bale else 4.0)
	b.collision_layer = LAYER_PROPS
	b.collision_mask = Car.LAYER_WORLD | Car.LAYER_CARS | LAYER_PROPS
	b.linear_damp = 0.4
	b.angular_damp = 0.8
	b.contact_monitor = true
	b.max_contacts_reported = 4
	var pm := PhysicsMaterial.new()
	pm.friction = 0.8
	pm.bounce = 0.05
	b.physics_material_override = pm
	var cs := CollisionShape3D.new()
	cs.shape = _furn[type][1] if not fu.is_empty() else (_bale_shape if bale else _cone_shape)
	b.add_child(cs)
	var mi := MeshInstance3D.new()
	mi.mesh = _furn[type][0] if not fu.is_empty() else (_bale_mesh if bale else _cone_mesh)
	mi.material_override = _bale_mat if bale else _cone_mat
	# Un plot ne vaut pas un appel de dessin d'ombre ; au-delà de 80 m, un accessoire fait moins de 3 pixels.
	if not bale:
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.visibility_range_end = 80.0
	b.add_child(mi)
	var hy: float = fu["h"].y if not fu.is_empty() else (0.21 if bale else 0.33)
	b.transform = Transform3D(Basis(Vector3.UP, ang), Vector3(x, arena.height_at(x, z) + hy + 0.02, z))
	b.can_sleep = true
	b.sleeping = true
	add_child(b)


## Mobilier urbain : [maillage (couleur par sommet, centré sur le milieu de l'objet), collision].
static func _make_furn(fu: Dictionary) -> Array:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var h: Vector3 = fu["h"]
	for p in fu["parts"]:
		var pm: PrimitiveMesh
		if p[0] == "b":
			var bm := BoxMesh.new()
			bm.size = Vector3(p[1], p[2], p[3])
			pm = bm
		else:
			var cm := CylinderMesh.new()
			cm.top_radius = p[1]
			cm.bottom_radius = p[1]
			cm.height = p[2]
			cm.radial_segments = 12
			cm.rings = 1
			pm = cm
		var arr := pm.get_mesh_arrays()
		var v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		var nrm: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
		var idx: PackedInt32Array = arr[Mesh.ARRAY_INDEX]
		var col := Color.hex((int(p[7]) << 8) | 0xff).srgb_to_linear()
		var rot := Basis(Vector3.BACK, PI * 0.5) if p[0] == "h" else Basis()
		for i in idx:
			st.set_color(col)
			st.set_normal(rot * nrm[i])
			st.add_vertex(rot * v[i] + Vector3(p[4], p[5] - h.y, p[6]))
	var shape: Shape3D
	if fu["cyl"]:
		var cy := CylinderShape3D.new()
		cy.radius = h.x
		cy.height = h.y * 2.0
		shape = cy
	else:
		var bx := BoxShape3D.new()
		bx.size = h * 2.0
		shape = bx
	return [st.commit(), shape]


## Botte de paille, cagette ou citrouille éclatée : 46 éclats (couleur bcol) et 8 bouffées de poussière, puis elle disparaît.
func _burst(b: Prop, p: Vector3, v: Vector3) -> void:
	var fx := Fx.inst
	if fx:
		for i in 46:
			var a := randf() * TAU
			var s := randf_range(1.0, 5.0)
			fx.mud.emit(p + Vector3(randf_range(-0.4, 0.4), 0.0, randf_range(-0.4, 0.4)),
				Vector3(v.x * 0.4 + cos(a) * s, randf_range(1.5, 5.0), v.z * 0.4 + sin(a) * s),
				randf_range(1.0, 2.0), randf_range(0.07, 0.16), 0.0, b.bcol if is_instance_valid(b) else Color(0.82, 0.66, 0.32, 1.0), 6.0)
		for i in 8:
			fx.smoke.emit(p, Vector3(randf_range(-1.0, 1.0), randf_range(0.5, 1.5), randf_range(-1.0, 1.0)),
				randf_range(1.0, 1.8), 0.6, 2.0, Color(0.72, 0.62, 0.4, 0.4), -0.2)
	if is_instance_valid(b):
		b.queue_free()


## Plot de chantier orange à bandes blanches sur un socle noir (géométrie du jeu web :
## cône ouvert de 18 côtés et 31 rangées, couleur par sommet, socle de 0,42 m).
static func _make_cone() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var o := Color.hex(0xff5a0aff).srgb_to_linear()
	var w := Color.hex(0xf2efe6ff).srgb_to_linear()
	var k := Color.hex(0x141312ff).srgb_to_linear()
	var seg := 18
	var rows := 31
	var rt := 0.035
	var rb := 0.17
	var h := 0.62
	var slope := (rb - rt) / h
	var col := func(y: float) -> Color:
		return w if ((y > 0.04 and y < 0.12) or (y > 0.18 and y < 0.25)) else o
	for r in rows:
		# rangée r : du haut (r = 0) vers le bas, comme CylinderGeometry, puis décalée de 0,04
		var y0 := h * 0.5 - h * r / rows + 0.04
		var y1 := h * 0.5 - h * (r + 1) / rows + 0.04
		var r0 := lerpf(rt, rb, float(r) / rows)
		var r1 := lerpf(rt, rb, float(r + 1) / rows)
		for i in seg:
			var t0 := TAU * i / seg
			var t1 := TAU * (i + 1) / seg
			var a := Vector3(sin(t0) * r0, y0, cos(t0) * r0)
			var b := Vector3(sin(t0) * r1, y1, cos(t0) * r1)
			var c := Vector3(sin(t1) * r1, y1, cos(t1) * r1)
			var d := Vector3(sin(t1) * r0, y0, cos(t1) * r0)
			var na := Vector3(sin(t0), slope, cos(t0)).normalized()
			var nd := Vector3(sin(t1), slope, cos(t1)).normalized()
			# Godot affiche les faces dont les sommets tournent dans le sens horaire.
			for e in [[a, na], [d, nd], [b, na], [b, na], [d, nd], [c, nd]]:
				var p: Vector3 = e[0]
				st.set_color(col.call(p.y))
				st.set_normal(e[1])
				st.add_vertex(p)
	var bm := BoxMesh.new()
	bm.size = Vector3(0.42, 0.04, 0.42)
	var arr := bm.get_mesh_arrays()
	var bv: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var bn: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
	var bi: PackedInt32Array = arr[Mesh.ARRAY_INDEX]
	for i in bi:
		st.set_color(k)
		st.set_normal(bn[i])
		st.add_vertex(bv[i] + Vector3(0.0, -0.29, 0.0))
	return st.commit()


## Clairière : accessoires en plus selon les réglages (positions avant l'agrandissement de 10 %).
## Mêmes listes que clairiereExtras dans docs/index.html.
static func clairiere_extras(xq: bool) -> Array:
	var E: Array = []
	for s in [-1.0, 1.0]:
		if not xq:
			for k in 3:
				E.append(["log", s * 56.0, s * (12.0 + k * 0.5), 0.0])
			for k in 2:
				E.append(["log", s * 18.0, s * 18.0 + k * 0.45, 0.0])
			for k in 3:
				E.append(["pallet", (k - 1) * 1.4, s * 52.0, 0.0])
			for k in 2:
				E.append(["pallet", s * 40.0, s * 40.0 + k * 1.0, 0.0])
		else:
			for k in 2:
				E.append(["log", s * 48.0, -s * 22.0 + k * 0.45, 0.0])
				E.append(["pallet", s * 22.0 + k * 1.4, -s * 46.0, 0.0])
			E.append(["log", s * 14.0, -s * 6.0, 0.5])
	return E


## Stade : accessoires en plus selon les réglages (positions avant l'agrandissement de 10 %).
## Mêmes listes que stadeExtras dans docs/index.html.
static func stade_extras(xq: bool) -> Array:
	var E: Array = []
	var tri := func(x: float, z: float) -> void:
		E.append(["tire", x, z, 0.0])
		E.append(["tire", x + 0.8, z + 0.5, 0.0])
		E.append(["tire", x + 0.2, z + 0.9, 0.0])
	for s in [-1.0, 1.0]:
		if not xq:
			tri.call(s * 20.0, s * 14.0)
			tri.call(s * 66.0, 0.0)
			for k in 3:
				E.append(["cbar", (k - 1) * 2.1, s * 44.0, 0.0])
			E.append(["cbar", s * 60.0, -s * 7.0, 0.5])
			E.append(["cbar", s * 60.0, -s * 9.2, -0.5])
		else:
			E.append(["cbar", s * 30.0, -1.2, 0.3])
			E.append(["cbar", s * 30.0, 1.2, -0.3])
			tri.call(s * 40.0, 36.0)
			tri.call(s * 40.0, -36.0)
	return E


## Casse auto : fûts, bidons, pneus, palettes et sièges en plus selon les réglages. Mêmes listes que casseExtras dans
## docs/index.html : part du réglage « Décors », puis une série en xHigh. Posés au pied des murs et au bout des piles.
static func casse_extras(xq: bool) -> Array:
	if xq:
		return [
			["tire", -60.0, 37.2, 0.0], ["tire", -59.2, 37.7, 0.0], ["tire", -59.8, 38.1, 0.0], ["tire", 60.0, -37.2, 0.0],
			["tire", 59.2, -37.7, 0.0], ["tire", 59.8, -38.1, 0.0], ["drum", 0.7, 24.4, 0.0], ["barrel", -0.5, 24.8, 0.0],
			["jerry", 1.5, 25.2, 0.3], ["drum", -0.7, -24.4, 0.0], ["barrel", 0.5, -24.8, 0.0], ["jerry", -1.5, -25.2, 3.442],
			["seat", -62.3, 23.0, 1.2], ["seat", 62.2, -24.5, -1.9], ["pallet", -20.0, 43.1, 0.0], ["pallet", 20.0, -43.1, 0.0]]
	return [
		["drum", -13.8, 15.3, 0.0], ["drum", -13.2, 16.3, 0.0], ["barrel", -14.7, 16.4, 0.0], ["jerry", -12.5, 15.0, 0.6],
		["drum", 13.8, -15.3, 0.0], ["drum", 13.2, -16.3, 0.0], ["barrel", 14.7, -16.4, 0.0], ["jerry", 12.5, -15.0, 3.742],
		["tire", 60.0, 38.0, 0.0], ["tire", 60.8, 38.5, 0.0], ["tire", 60.2, 38.9, 0.0], ["tire", -60.0, -38.0, 0.0],
		["tire", -60.8, -38.5, 0.0], ["tire", -60.2, -38.9, 0.0], ["pallet", 30.0, -42.8, 0.1], ["pallet", 31.7, -42.5, -0.25],
		["pallet", -30.0, 42.8, 3.242], ["pallet", -31.7, 42.5, 2.892], ["seat", -58.3, 17.8, 2.2], ["seat", -57.5, 19.2, 2.7],
		["seat", 29.5, 36.4, -0.4], ["seat", 30.4, 35.0, 0.3], ["barrel", 62.4, -9.6, 0.0], ["drum", 62.9, -8.5, 0.0],
		["drum", 61.9, -8.3, 0.0], ["jerry", 61.2, -9.9, 1.1], ["jerry", 62.6, 9.0, -0.4], ["pallet", 62.3, 10.5, 0.25],
		["seat", 61.1, 8.6, -1.9], ["drum", -62.6, -6.6, 0.0], ["drum", -62.9, -5.5, 0.0], ["barrel", -61.8, -5.8, 0.0],
		["tire", -62.6, 5.9, 0.0], ["tire", -61.8, 6.4, 0.0], ["tire", -62.4, 6.8, 0.0], ["drum", -6.5, 42.9, 0.0],
		["drum", -5.5, 43.4, 0.0], ["jerry", -4.6, 42.6, 0.9], ["pallet", -8.5, 43.2, 0.15], ["tire", 8.0, -43.5, 0.0],
		["tire", 8.8, -43.0, 0.0], ["tire", 8.2, -42.6, 0.0], ["seat", 5.6, -43.2, 0.2]]


## Parking : palettes, caisses et bacs de l'aire de livraison, barrières devant les épaves, séparateurs de l'accès ouest,
## panneaux, potelets du portail. Mêmes listes que parkingExtras dans docs/index.html.
static func parking_extras(xq: bool) -> Array:
	if xq:
		return [
			["crate", 20.0, -43.4, 0.1], ["crate", 21.0, -43.1, -0.2], ["crate", 20.4, -42.2, 0.4], ["pallet", -40.0, 43.2, 0.2],
			["pallet", -41.6, 43.0, -0.1], ["wbin", 30.0, 43.4, 0.0], ["wbin", 31.1, 43.3, 0.0], ["sepa", 40.0, 43.0, 0.15],
			["sepa", 41.2, 43.1, -0.1], ["sepa", 42.4, 42.9, 0.08], ["sepa", 43.6, 43.0, 0.0], ["sign", -20.0, 43.2, 0.0],
			["sign", 45.0, -43.2, 3.142]]
	return [
		["pallet", 62.0, -2.2, 0.05], ["pallet", 63.6, -2.0, -0.1], ["pallet", 62.6, 1.9, 0.2], ["crate", 65.2, -3.4, 0.2],
		["crate", 65.9, -2.4, -0.3], ["crate", 65.0, 2.8, 0.1], ["crate", 66.0, 3.7, 0.5], ["wbin", 67.4, -4.9, 1.571],
		["wbin", 67.5, 4.9, 1.571], ["cbar", 28.55, 11.0, 0.0], ["cbar", -48.35, 25.7, 0.0], ["cbar", -45.05, 25.9, 0.0],
		["cbar", -28.55, -10.9, 0.0], ["cbar", 48.35, -25.7, 0.0], ["cbar", 18.65, -25.9, 0.0], ["sepa", -67.6, -15.0, 1.571],
		["sepa", -67.6, -13.9, 1.571], ["sepa", -67.6, -12.8, 1.571], ["sepa", -67.6, -11.7, 1.571], ["sepa", -67.6, -10.6, 1.571],
		["sepa", -67.6, -9.5, 1.571], ["sepa", -67.6, -8.4, 1.571], ["sepa", -67.6, -7.3, 1.571], ["wbin", 15.3, 25.7, 0.0],
		["wbin", -15.3, -25.7, 3.142], ["wbin", 51.7, -25.7, 3.142], ["wbin", -51.7, 25.7, 0.0], ["wbin", -5.0, -43.3, 3.142],
		["wbin", -3.8, -43.4, 3.142], ["sign", -66.3, -17.3, 1.571], ["sign", -66.3, -4.9, 1.571], ["sign", 59.2, -7.5, -1.571],
		["sign", 59.2, 7.5, -1.571], ["sign", 30.6, 10.7, 0.0], ["sign", -30.6, -10.6, 3.142], ["bollard", 68.9, -3.0, 0.0],
		["bollard", 68.9, -1.5, 0.0], ["bollard", 68.9, 0.0, 0.0], ["bollard", 68.9, 1.5, 0.0], ["bollard", 68.9, 3.0, 0.0]]


## Garde une part f d'une liste, toujours les mêmes éléments (comme le jeu web).
static func _thin(E: Array, f: float) -> Array:
	var out: Array = []
	for j in E.size():
		if fmod(j * 0.618034, 1.0) < f:
			out.append(E[j])
	return out


## Liste de [type, x, z, angle] des objets de l'arène kind ; all : tous, quels que soient les réglages.
static func placements(kind: int, all := false) -> Array:
	var L: Array = []
	var dc := 1.0 if all else Quality.amount("dc")
	var xq := all or Quality.xq()
	var AS := 1.6 if kind == Arena.STADE_XL else 1.1 if (kind == Arena.STADE or kind == Arena.CLAIRIERE) else 1.0   # Stade et Clairière : +10 %
	var ramps := [] if (kind == Arena.SKATEPARK or kind == Arena.PARKING) else [[-39.0, -3.4, 1.0], [39.0, 3.4, -1.0]] if kind == Arena.CASSE else [[-46.0 * AS, -4.0 * AS, 1.0], [46.0 * AS, 4.0 * AS, -1.0]]
	if kind == Arena.MAIS:
		# Liste de tools/mais_plan.py (la même sur le Web) : toujours, part du réglage « Décors », puis xHigh.
		L.append_array(MaisData.PROPS)
		L.append_array(_thin(MaisData.PROPS_DC, dc))
		if xq:
			L.append_array(MaisData.PROPS_XQ)
		return L
	if kind == Arena.ALASKA:
		# Liste de tools/alaska_plan.py (la même sur le Web) : toujours, part du réglage « Décors », puis xHigh.
		L.append_array(AlaskaData.PROPS)
		L.append_array(_thin(AlaskaData.PROPS_DC, dc))
		if xq:
			L.append_array(AlaskaData.PROPS_XQ)
		return L
	if kind == Arena.COTE:
		# Liste de tools/cote_plan.py (la même sur le Web) : plots et barrières de la piste damée, pneus du Goulet,
		# fûts et caisses de l'épreuve.
		L.append_array(CoteData.PROPS)
		L.append_array(_thin(CoteData.PROPS_DC, dc))
		if xq:
			L.append_array(CoteData.PROPS_XQ)
		return L
	if kind == Arena.BOIS:
		# Liste de tools/bois_plan.py (la même sur le Web) : plots et barrières de l'épreuve, caisses et fûts du chantier forestier.
		L.append_array(BoisData.PROPS)
		L.append_array(_thin(BoisData.PROPS_DC, Quality.amount("dc")))
		if Quality.xq():
			L.append_array(BoisData.PROPS_XQ)
		return L
	if kind == Arena.VOLCAN:
		# Liste de tools/volcan_plan.py (la même sur le Web) : plots du tremplin, barrières, fûts, pneus et caisses.
		L.append_array(VolcanData.PROPS)
		L.append_array(_thin(VolcanData.PROPS_DC, dc))
		if xq:
			L.append_array(VolcanData.PROPS_XQ)
		return L
	if kind == Arena.CITY:
		# Mobilier du quartier : listes générées par tools/gen_city.py (les mêmes sur le Web) : toujours, la part du
		# réglage « Décors », puis xHigh.
		for e: Array in CityData.PROPS:
			L.append([e[0], e[1], e[2], e[3]])
		L.append_array(_thin(CityData.PROPS_DC, dc))
		if xq:
			L.append_array(CityData.PROPS_XQ)
		return L
	# Bottes de chaque côté des tremplins (toutes les arènes).
	for r in ramps:
		for sd in [-1.0, 1.0]:
			for k in 3:
				L.append(["bale", r[0] - r[2] * (5.2 - k * 1.7), r[1] + sd * 4.3, 0.0])
	if kind == Arena.SKATEPARK:
		# Liste de tools/skate_plan.py (la même sur le Web) : fûts au bout du garde-corps, plots, dépôts de régie.
		L.append_array(SkateData.PROPS)
		return L
	if kind == Arena.PARKING:
		# Plots au nez des îlots extérieurs (hors des trajectoires) et autour de l'aire de livraison hachurée
		# du bout est (ParkingZone et tools/gen_ground.py).
		for sx in [-1.0, 1.0]:
			for sz in [-1.0, 1.0]:
				for k in 2:
					L.append(["cone", sx * (51.7 - 0.9 + k * 1.8), sz * 11.6, 0.0])
			L.append(["cone", 61.5, sx * 6.5, 0.0])
			L.append(["cone", 66.5, sx * 6.5, 0.0])
		# Chariots : rangés sous les abris (CartShelters), trois par abri, et quelques-uns laissés sur les allées.
		for sh in ParkingZone.SHELTERS:
			for dx in [-1.9, -0.85, 1.2]:
				L.append(["cart", sh[0] + dx, sh[1], PI * 0.5])
		for c in ParkingZone.CARTS:
			L.append(["cart", c[0], c[1], c[2]])
		L.append_array(_thin(parking_extras(false), dc))
		if xq:
			L.append_array(parking_extras(true))
		return L
	if kind == Arena.CASSE:
		for i in 8:
			var a := i / 8.0 * TAU
			L.append(["cone", cos(a) * 8.5, sin(a) * 8.5, 0.0])
		for sx in [-1.0, 1.0]:
			for k in 4:
				L.append(["bale", sx * (8.5 + k * 1.7), -sx * 32.3, 0.0])
		L.append_array(_thin(casse_extras(false), dc))
		if xq:
			L.append_array(casse_extras(true))
		return L
	if kind == Arena.CLAIRIERE:
		for i in 10:
			var a := i / 10.0 * TAU
			L.append(["cone", cos(a) * 10.0 * AS, sin(a) * 10.0 * AS, 0.0])
		for c in [-1.0, 1.0]:
			for k in 6:
				var a: float = c * PI * 0.5 + (k - 2.5) * 0.12
				L.append(["bale", cos(a) * 24.0 * AS, sin(a) * 24.0 * AS, a + PI * 0.5])
		for z in [-40.0, 40.0]:
			for k in 5:
				L.append(["cone", (k - 2) * 5.0 * AS, z * AS, 0.0])
		for p in [[38, 30], [-38, 30], [38, -30], [-38, -30], [44, 26], [-44, -26]]:
			L.append(["cone", p[0] * AS, p[1] * AS, 0.0])
		# Selon le réglage « Décors » : rondins et palettes en plus (part dc), puis une série en xHigh.
		for e in _thin(clairiere_extras(false), dc) + (clairiere_extras(true) if xq else []):
			L.append([e[0], e[1] * AS, e[2] * AS, e[3]])
		return L
	# Stade, Dôme, Stade XL (le Dôme garde tous les placements du Stade, comme le jeu web)
	for i in range(-3, 4):
		L.append(["cone", i * 3.6 * AS, -5.8 * AS, 0.0])
		L.append(["cone", (i * 3.6 + 1.8) * AS, 5.8 * AS, 0.0])
	for p in [[-17, 33], [-14, 33], [34, 33], [37, 33], [-37, -33], [-34, -33], [14, -33], [17, -33]]:
		L.append(["cone", p[0] * AS, p[1] * AS, 0.0])
	for p in [[-30, 7, 0.4], [-29, 8.4, 0.4], [-28, 9.8, 0.4], [30, -7, 0.4], [29, -8.4, 0.4], [28, -9.8, 0.4]]:
		L.append(["bale", p[0] * AS, p[1] * AS, p[2]])
	for k in 6:
		var a := k / 6.0 * TAU
		L.append(["bale", (-42.0 + cos(a) * 15.0) * AS, (16.0 + sin(a) * 10.0) * AS, a + PI * 0.5])
		L.append(["bale", (44.0 + cos(a) * 15.0) * AS, (-14.0 + sin(a) * 10.0) * AS, a + PI * 0.5])
	for p in [[-62, -30], [-60, -31.5], [62, 30], [60, 31.5], [-8, -24], [8, 24]]:
		L.append(["cone", p[0] * AS, p[1] * AS, 0.0])
	if kind == Arena.STADE:
		# Selon le réglage « Décors » : pneus seuls et barrières de chantier en plus (part dc),
		# puis une dernière série en xHigh.
		for e in _thin(stade_extras(false), dc) + (stade_extras(true) if xq else []):
			L.append([e[0], e[1] * AS, e[2] * AS, e[3]])
	return L
