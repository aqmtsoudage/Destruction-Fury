class_name VehicleTypes
## Véhicules, transmissions et difficultés : mêmes valeurs que le jeu web (docs/index.html, TYPES / DRV / DIFFS).
## Unités : masse en kg, longueurs en m, couple en N·m, régimes en tr/min.
## drive : rwd = propulsion, fwd = traction, awd = quatre roues motrices. cyl/diesel choisissent le son moteur.
## Conduite (une seule loi pour tous, _drive, la même que le jeu web) : REAL porte les données réelles du modèle.
## ch/rp : puissance (ch) et son régime ; nm/rt : couple (N·m) et son régime ; vm : vitesse maxi (km/h) ;
## wf : part du poids sur l'avant ; tf : part du couple à l'avant (quatre roues motrices) ; lag : réponse du turbo (s) ;
## ev : électrique ; eng : moteur central (c) ou arrière (r) ; tv : moteur transversal (quatre roues motrices) ;
## tt : 4x4 hors catégorie 4x4 ; mr : masse réelle des camions, allégés en jeu.
## col : couleur d'origine propre au véhicule, proposée et prise par défaut au garage (absente : celle du mode).
## colf : finition (Shop.FINISHES) et second ton de cette couleur d'origine, hors Fury (absente : Vernie).

## Agrandissement des véhicules par rapport à leurs cotes réelles (REAL) : à l'échelle exacte, ils font voitures
## télécommandées à côté des tribunes. Même facteur que VSC du jeu web et que SCALE de tools/dfv_to_glb.py (modèles
## et vehicles_meta.gd déjà agrandis). Le rapport de pont (fin) suit, pour garder la même force aux roues et la
## même vitesse par régime : accélérations et vitesses de pointe inchangées.
const SCALE := 1.38
const SCALED_KEYS := ["L", "W", "H", "cabH", "ride", "wr", "ww", "wb", "hcg", "fin", "dual", "tsp"]
static var TYPES: Dictionary = _scaled(REAL)


static func _scaled(src: Dictionary) -> Dictionary:
	var out := {}
	for id in src:
		var t: Dictionary = (src[id] as Dictionary).duplicate(true)
		if NAMES.has(id):
			t["name"] = NAMES[id]
		for k in SCALED_KEYS:
			if t.has(k):
				t[k] = float(t[k]) * SCALE
		_drive(t)
		out[id] = t
	return out


## Force générale : garde le rythme des matchs d'avant les données réelles (PWK du jeu web).
const PWK := 1.6


## Conduite calculée depuis les données réelles, après la mise à l'échelle :
## dk clé de DRV ; tq couple en jeu, rapport puissance/poids resserré autour de 150 ch/t sans changer l'ordre réel ;
## qp part du couple maxi restant à rp ; ld creux du turbo ; yr vivacité (l'inertie d'un long véhicule le retient) ;
## bk freinage (un lourd s'arrête plus loin) ; hbk adhérence arrière au frein à main ; lo effet du lever de pied ;
## tg adhérence sur goudron ; rg rapport de marche arrière (25 km/h au moins au rupteur) ; stats notes de la fiche (0 à 1).
static func _drive(t: Dictionary) -> void:
	var mass: float = t["mass"]
	var mr: float = t.get("mr", mass)
	var pw: float = float(t["ch"]) / mr * 1000.0
	var fw: bool = t["drive"] == "fwd"
	var aw: bool = t["drive"] == "awd"
	var tandem: bool = t.get("tandem", false)
	var eng: String = t.get("eng", "")
	var ev: bool = t.get("ev", false)
	var nm: float = t["nm"]
	t["dk"] = ("x4" if t["cat"] == "x4" or t.get("tt", false) else "awd") if aw else ("b64" if tandem and not fw else String(t["drive"]))
	if not aw:
		t["tf"] = 1.0 if fw else 0.0
	t["tq"] = nm * mass / mr * PWK * pow(150.0 / pw, 0.4)
	if ev:
		t["rt"] = float(t["ch"]) * 7024.0 / nm
		t["rp"] = t["rt"]
	t["qp"] = 1.0 if ev else minf(1.0, float(t["ch"]) * 7024.0 / (float(t["rp"]) * nm))
	t["ld"] = minf(0.5, 0.2 + float(t["lag"]) * 0.5) if t.has("lag") else 0.0
	var l: float = t["L"]
	var w: float = t["W"]
	t["yr"] = clampf(6.0 * SCALE * sqrt(22.8 / (l * l + w * w)) * (1.12 if eng == "c" else 1.0), 3.0, 7.5)
	t["bk"] = clampf(pow(1600.0 / mass, 0.3), 0.7, 1.1)
	t["hbk"] = 0.22 if fw else (0.42 if aw else 0.3)
	t["lo"] = 0.12 if fw or eng == "r" else 0.04
	t["tg"] = 1.2 if t["dk"] == "x4" else 1.3
	t["rg"] = minf(float(t["gears"][0]) * 1.15, float(t["red"]) / 9.549 * float(t["wr"]) * 3.6 / (float(t["fin"]) * 25.0))
	var share: float = 1.0 if aw else 0.35 + 0.65 * (float(t["wf"]) if fw else 1.0 - float(t["wf"]))
	t["stats"] = {"Vitesse": _note(0.45 * (float(t["vm"]) - 60.0) / 260.0 + 0.55 * sqrt(pw / 400.0), 0.0, 1.0),
		"Couple": _note(sqrt(nm / 1800.0), 0.0, 1.0), "Poids": _note(mass / 4600.0, 0.0, 1.0),
		"Blindage": _note(float(t["armor"]) * pow(mass, 0.32), 7.5, 16.5), "Boue": _note(float(t["mudGrip"]) * share, 0.2, 1.2)}


static func _note(v: float, lo: float, hi: float) -> float:
	return snappedf(clampf((v - lo) / (hi - lo), 0.06, 1.0), 0.01)


## Noms affichés en jeu : clins d'œil aux vrais modèles. À part de REAL pour que la retouche d'un véhicule
## (sa ligne de REAL) n'entre jamais en conflit avec eux.
const NAMES := {
	"u2": "Le Bricoleur",
	"g1": "La Gouaille",
	"p9": "Échappée belle",
	"s5": "La Frondeuse",
	"a6": "La Fulgurante",
	"o2": "La Flèche",
	"o1": "La Féline",
	"o3": "La Précieuse",
	"o4": "La Diva",
	"o5": "La Riviera",
	"o7": "La Sauvage",
	"o6": "Le Gentleman",
	"o8": "La Déesse",
	"e3": "La Bavaroise",
	"aq": "La Catapulte",
	"hc": "La Tranchante",
	"cz": "La Féroce",
	"w2": "La Baronne",
	"ec": "La Tornade",
	"u5": "Le Colosse",
	"d1": "La Turinoise",
	"u1": "Le Facteur",
	"u8": "Le Furieux",
	"u3": "Le Combi",
	"u4": "Le Chantier",
	"u6": "Le Déménageur",
	"rc": "Comette 611",
	"sp": "Alpage A101",
	"ht": "Golfe R33",
	"wg": "Volvic 242",
	"sd": "Dodgy Hellchat",
	"mv": "Mustangue GT",
	"cy": "Cayenne Piment",
	"rv": "Lambourgini Ourus",
	"tg": "Kodiaque",
	"x3": "BMV X5 Meuh",
	"rr": "Rance Rover",
	"dt": "Datcha Dusteur",
	"x4": "Land Croiseur 67",
	"jp": "Wrangleur",
	"rd": "Défendeur 011",
	"pk": "Hilouxe",
	"ml": "Classe Gros 36",
	"mk": "Fjord Bronchite",
	"rm": "Ramier 1500",
	"mu": "Edison Speed",
	"gt": "Nissane Godziller",
	"my": "Edison Yeti",
	"ra": "Toyotte Ravage 4",
	"cp": "Oudi Tété",
	"ji": "Zouzouki Jimmi",
	"tr": "Renaud D 21",
	"dp": "Fusée Fighteur",
	"tw": "Effe-560",
	"bs": "Icarus 113",
	"ct": "Izouzou Citerne",
	"mx": "Renaud Touille",
	"u7": "L'Américain",
}


## Cotes réelles (m) et réglages de chaque véhicule.
const REAL := {
	"rc": {"name": "Fusée", "cat": "car", "col": 0xf6be00, "desc": "Coupé sport · moteur arrière, nerveux", "shape": "coupe", "mass": 1505.0, "L": 4.519, "W": 1.852, "H": 0.742, "cabH": 0.426, "ride": 0.13, "wr": 0.355, "ww": 0.27, "rk": 0.78, "wb": 2.45, "ub": 0.2, "cgF": 0.48, "drive": "rwd", "wf": 0.38, "eng": "r", "ch": 385.0, "rp": 6500.0, "nm": 450.0, "rt": 1950.0, "lag": 0.2, "vm": 293.0, "idle": 950.0, "red": 7500.0, "gears": [3.35, 2.27, 1.59, 1.15, 0.853, 0.653, 0.515, 0.418], "fin": 5.0, "cyl": 6, "irr": 0.12, "grip": 1.12, "mudGrip": 0.8, "armor": 1.22, "steer": 0.72, "cd": 0.32, "hcg": 0.682},
	"sd": {"name": "Paquebot", "cat": "car", "col": 0x4d2a70, "desc": "Muscle car V8 · phares ronds, capot à prises d'air", "shape": "sedan", "mass": 2018.0, "L": 5.018, "W": 1.923, "H": 0.82, "cabH": 0.449, "ride": 0.18, "wr": 0.364, "ww": 0.28, "rk": 0.73, "wb": 2.946, "cgF": 0.479, "drive": "rwd", "wf": 0.57, "ch": 717.0, "rp": 6000.0, "nm": 881.0, "rt": 4000.0, "vm": 320.0, "idle": 650.0, "red": 6200.0, "gears": [3.16, 2.21, 1.58, 1.17, 0.884, 0.689, 0.552, 0.454], "fin": 3.9, "cyl": 8, "irr": 0.5, "grip": 1.0, "mudGrip": 0.82, "armor": 1.28, "steer": 0.7, "cd": 0.45, "hcg": 0.751, "hab": true},
	"ht": {"name": "Puce", "cat": "car", "col": 0x1a2750, "desc": "Compacte sportive 3 portes · vive", "shape": "hatch", "mass": 1477.0, "L": 4.176, "W": 1.735, "H": 0.751, "cabH": 0.538, "ride": 0.15, "wr": 0.318, "ww": 0.225, "rk": 0.72, "ub": 0.15, "hab": true, "wb": 2.517, "cgF": 0.5199, "drive": "awd", "tf": 0.5, "wf": 0.6, "tv": true, "ch": 241.0, "rp": 6250.0, "nm": 320.0, "rt": 2800.0, "vm": 247.0, "idle": 900.0, "red": 6800.0, "gears": [3.11, 2.1, 1.48, 1.09, 0.834, 0.669], "fin": 4.6, "cyl": 6, "irr": 0.18, "grip": 1.08, "mudGrip": 0.88, "armor": 1.22, "steer": 0.82, "cd": 0.38, "hcg": 0.697},
	"wg": {"name": "Familiale", "cat": "car", "col": 0xb5a08c, "desc": "Grand break familial · increvable", "shape": "wagon", "mass": 1400.0, "L": 4.785, "W": 1.715, "H": 0.745, "cabH": 0.5, "ride": 0.21, "wr": 0.31, "ww": 0.185, "rk": 0.58, "hab": true, "wb": 2.65, "cgF": 0.4443, "drive": "rwd", "wf": 0.53, "ch": 116.0, "rp": 5400.0, "nm": 185.0, "rt": 2750.0, "vm": 175.0, "idle": 800.0, "red": 6000.0, "gears": [3.3, 2.1, 1.45, 1.1, 0.9], "fin": 4.1, "cyl": 4, "irr": 0.3, "grip": 1.02, "mudGrip": 0.88, "armor": 1.26, "steer": 0.74, "cd": 0.4, "hcg": 0.699},
	"x4": {"name": "Brute", "cat": "x4", "col": 0xbcab86, "desc": "Break 4x4 tôlé 5 portes · costaud", "shape": "suv", "mass": 2300.0, "L": 4.89, "W": 1.87, "H": 0.768, "cabH": 0.61, "ride": 0.54, "wr": 0.389, "ww": 0.265, "rk": 0.55, "hab": true, "wb": 2.73, "cgF": 0.423, "drive": "awd", "tf": 0.5, "wf": 0.52, "ch": 204.0, "rp": 3400.0, "nm": 500.0, "rt": 1600.0, "lag": 0.25, "vm": 160.0, "idle": 750.0, "red": 4400.0, "gears": [3.75, 2.4, 1.61, 1.14, 0.843, 0.656], "fin": 4.1, "cyl": 4, "irr": 0.55, "diesel": true, "grip": 1.0, "mudGrip": 1.12, "armor": 1.27, "steer": 0.72, "cd": 0.55, "hcg": 1.074},
	"jp": {"name": "Rocheuse", "cat": "x4", "col": 0x5a9e34, "desc": "Tout-terrain 2 portes · franchisseur", "shape": "jeep", "mass": 1900.0, "L": 4.237, "W": 1.875, "H": 0.617, "cabH": 0.631, "ride": 0.59, "wr": 0.415, "ww": 0.285, "rk": 0.52, "hab": true, "wb": 2.46, "cgF": 0.4403, "drive": "awd", "tf": 0.5, "wf": 0.53, "ch": 272.0, "rp": 5250.0, "nm": 400.0, "rt": 3000.0, "lag": 0.2, "vm": 159.0, "idle": 800.0, "red": 6000.0, "gears": [4.55, 3.18, 2.28, 1.69, 1.28, 1.0, 0.802, 0.662], "fin": 4.3, "cyl": 4, "irr": 0.4, "grip": 1.0, "mudGrip": 1.18, "armor": 1.22, "steer": 0.84, "cd": 0.6, "hcg": 1.0},
	"rd": {"name": "Baroudeur", "cat": "x4", "col": 0x45503f, "desc": "4x4 d'expédition 5 portes · robuste", "shape": "raid", "mass": 2303.0, "L": 5.018, "W": 1.996, "H": 0.989, "cabH": 0.553, "ride": 0.339, "wr": 0.407, "ww": 0.255, "rk": 0.65, "hab": true, "wb": 3.022, "cgF": 0.4494, "drive": "awd", "tf": 0.5, "wf": 0.5, "ch": 300.0, "rp": 4000.0, "nm": 650.0, "rt": 1500.0, "lag": 0.25, "vm": 191.0, "idle": 750.0, "red": 4800.0, "gears": [3.99, 2.78, 2.0, 1.48, 1.12, 0.873, 0.7, 0.577], "fin": 4.4, "cyl": 6, "irr": 0.45, "diesel": true, "grip": 1.0, "mudGrip": 1.14, "armor": 1.28, "steer": 0.72, "cd": 0.62, "hcg": 1.001},
	"pk": {"name": "Bouseux", "cat": "x4", "col": 0xb02420, "desc": "Pick-up simple cabine 4x4 · benne ouverte", "shape": "pickup", "mass": 1515.0, "L": 4.69, "W": 1.69, "H": 0.722, "cabH": 0.495, "ride": 0.54, "wr": 0.375, "ww": 0.215, "rk": 0.52, "hab": true, "wb": 2.84, "cgF": 0.448, "drive": "awd", "tf": 0.5, "wf": 0.58, "ch": 82.0, "rp": 4000.0, "nm": 183.0, "rt": 2400.0, "vm": 138.0, "idle": 700.0, "red": 4600.0, "gears": [4.67, 2.83, 1.84, 1.29, 0.961], "fin": 4.1, "cyl": 4, "irr": 0.6, "diesel": true, "grip": 0.98, "mudGrip": 1.1, "armor": 1.26, "steer": 0.7, "cd": 0.6, "hcg": 0.936},
	"tr": {"name": "Mastodonte", "cat": "truck", "col": 0xeef0ee, "desc": "Porteur fourgon · roues AR jumelées", "shape": "box", "mass": 3600.0, "L": 7.1, "W": 2.55, "H": 0.83, "cabH": 0.9, "ride": 0.93, "wr": 0.394, "ww": 0.245, "rk": 0.56, "wb": 3.8, "cgF": 0.4145, "drive": "rwd", "dual": 0.285, "wf": 0.42, "ch": 210.0, "rp": 2200.0, "nm": 800.0, "rt": 1200.0, "lag": 0.35, "vm": 90.0, "mr": 6500.0, "idle": 600.0, "red": 2600.0, "gears": [5.89, 3.73, 2.49, 1.74, 1.28, 0.992], "fin": 4.1, "cyl": 4, "irr": 0.3, "diesel": true, "grip": 0.96, "mudGrip": 0.92, "armor": 1.12, "steer": 0.64, "cd": 0.85, "hcg": 1.2975},
	"dp": {"name": "Benne", "cat": "truck", "col": 0x24609a, "desc": "Camion-benne 6x4 · massif", "shape": "dump", "mass": 4000.0, "L": 7.515, "W": 2.47, "H": 0.95, "cabH": 1.005, "ride": 0.72, "wr": 0.527, "ww": 0.28, "rk": 0.56, "rim": "dp", "rhd": true, "wb": 4.3, "cgF": 0.4157, "drive": "rwd", "tandem": true, "tsp": 1.32, "dual": 0.31, "wf": 0.38, "ch": 281.0, "rp": 2200.0, "nm": 802.0, "rt": 1200.0, "lag": 0.35, "vm": 90.0, "mr": 9000.0, "idle": 550.0, "red": 2700.0, "gears": [8.32, 5.18, 3.4, 2.35, 1.71, 1.31], "fin": 4.3, "cyl": 6, "irr": 0.38, "diesel": true, "grip": 0.96, "mudGrip": 1.0, "armor": 1.14, "steer": 0.6, "cd": 0.95, "hcg": 1.33},
	"tw": {"name": "Dépanneuse", "cat": "truck", "col": 0xf0a80c, "desc": "Dépanneuse à capot · grue et lève-roues", "shape": "tow", "mass": 3500.0, "L": 6.29, "W": 2.456, "rim": "tw", "H": 0.85, "cabH": 0.7, "ride": 0.84, "wr": 0.527, "ww": 0.28, "rk": 0.54, "hab": true, "wb": 4.013, "cgF": 0.472, "drive": "rwd", "dual": 0.33, "wf": 0.42, "ch": 274.0, "rp": 2400.0, "nm": 915.0, "rt": 1600.0, "lag": 0.35, "vm": 120.0, "mr": 6000.0, "idle": 600.0, "red": 2900.0, "gears": [7.03, 4.42, 2.93, 2.04, 1.49, 1.15], "fin": 4.1, "cyl": 8, "irr": 0.3, "diesel": true, "grip": 0.96, "mudGrip": 0.9, "armor": 1.14, "steer": 0.66, "cd": 0.85, "hcg": 1.28},
	"bs": {"name": "Bahut", "cat": "truck", "col": 0xa3282a, "desc": "Vieil autocar à face plate · roues AR jumelées", "shape": "bus", "mass": 3800.0, "L": 8.54, "W": 2.42, "H": 1.24, "cabH": 1.25, "ride": 0.4, "wr": 0.453, "ww": 0.21, "rk": 0.655, "rim": "bs", "hab": true, "wb": 4.6, "cgF": 0.3152, "drive": "rwd", "dual": 0.27, "wf": 0.4, "ch": 145.0, "rp": 2200.0, "nm": 490.0, "rt": 1300.0, "vm": 85.0, "mr": 8500.0, "idle": 600.0, "red": 2500.0, "gears": [5.98, 3.56, 2.28, 1.56, 1.16], "fin": 4.2, "cyl": 6, "irr": 0.32, "diesel": true, "grip": 0.94, "mudGrip": 0.85, "armor": 1.1, "steer": 0.68, "cd": 1.0, "hcg": 1.16},
	"cz": {"name": "La Féroce", "cat": "car", "col": 0x0a71d4, "desc": "Coupé à moteur central · V8 atmosphérique hurlant, propulsion", "shape": "coupe", "mass": 1688.0, "L": 4.688, "W": 2.025, "H": 0.755, "cabH": 0.338, "ride": 0.142, "ub": 0.142, "wr": 0.345, "ww": 0.3, "rk": 0.7465, "rim": "cz", "wb": 2.722, "cgF": 0.5261, "drive": "rwd", "wf": 0.4, "eng": "c", "ch": 679.0, "rp": 8400.0, "nm": 623.0, "rt": 6300.0, "vm": 314.0, "idle": 800.0, "red": 8600.0, "gears": [2.91, 1.76, 1.22, 0.88, 0.65, 0.51, 0.4, 0.33], "fin": 5.56, "cyl": 8, "fp": true, "irr": 0.1, "grip": 1.14, "mudGrip": 0.7, "armor": 1.2, "steer": 0.74, "cd": 0.32, "hcg": 0.6},
	"mv": {"name": "Tribu", "cat": "car", "col": 0x1478c8, "desc": "Muscle car V8 · fastback à trois barres", "shape": "coupe", "mass": 1761.0, "L": 4.811, "W": 1.916, "H": 0.822, "cabH": 0.435, "ride": 0.14, "wr": 0.343, "ww": 0.255, "rk": 0.7, "wb": 2.719, "ub": 0.24, "cgF": 0.4741, "drive": "rwd", "wf": 0.53, "ch": 446.0, "rp": 7150.0, "nm": 540.0, "rt": 4900.0, "vm": 250.0, "idle": 800.0, "red": 7500.0, "gears": [3.4, 2.27, 1.58, 1.15, 0.878, 0.7], "fin": 4.2, "cyl": 8, "irr": 0.3, "grip": 1.0, "mudGrip": 0.84, "armor": 1.24, "steer": 0.74, "cd": 0.42, "hcg": 0.658, "hab": true},
	"ml": {"name": "Bunker", "cat": "x4", "col": 0x14171c, "desc": "4x4 de luxe 5 portes V8 · carré et blindé", "shape": "suv", "mass": 2485.0, "L": 4.873, "W": 1.984, "H": 0.814, "cabH": 0.665, "ride": 0.49, "wr": 0.392, "ww": 0.275, "rk": 0.727, "hab": true, "wb": 2.89, "cgF": 0.4709, "drive": "awd", "tf": 0.4, "wf": 0.53, "ch": 585.0, "rp": 6000.0, "nm": 850.0, "rt": 2500.0, "lag": 0.2, "vm": 220.0, "idle": 700.0, "red": 7000.0, "gears": [4.08, 2.88, 2.08, 1.54, 1.16, 0.9, 0.714, 0.579, 0.481], "fin": 4.3, "cyl": 8, "irr": 0.6, "grip": 1.0, "mudGrip": 1.15, "armor": 1.32, "steer": 0.68, "cd": 0.7, "hcg": 1.109},
	"ct": {"name": "Citerne", "cat": "truck", "col": 0xe6e9e6, "desc": "Camion-citerne 6x4 · lourd", "shape": "box", "mass": 4200.0, "L": 7.605, "W": 2.445, "H": 1.08, "cabH": 1.05, "ride": 0.72, "wr": 0.527, "ww": 0.28, "rk": 0.56, "rim": "ct", "rhd": true, "wb": 4.41, "cgF": 0.4643, "drive": "rwd", "tandem": true, "tsp": 1.3, "dual": 0.31, "wf": 0.38, "ch": 300.0, "rp": 2400.0, "nm": 981.0, "rt": 1450.0, "lag": 0.35, "vm": 95.0, "mr": 9000.0, "idle": 580.0, "red": 2700.0, "gears": [7.98, 4.99, 3.29, 2.28, 1.66, 1.28], "fin": 4.2, "cyl": 6, "irr": 0.35, "diesel": true, "grip": 0.95, "mudGrip": 0.9, "armor": 1.08, "steer": 0.62, "cd": 0.9, "hcg": 1.38},
	"sp": {"name": "Comète", "cat": "car", "col": 0x1559b0, "desc": "Berlinette à moteur central · phares ronds à croix lumineuse", "shape": "coupe", "mass": 1103.0, "L": 4.178, "W": 1.798, "H": 0.727, "cabH": 0.395, "ride": 0.13, "wr": 0.316, "ww": 0.22, "rk": 0.77, "hab": true, "wb": 2.419, "ub": 0.2, "cgF": 0.513, "drive": "rwd", "wf": 0.44, "eng": "c", "ch": 252.0, "rp": 6000.0, "nm": 320.0, "rt": 2000.0, "lag": 0.2, "vm": 250.0, "idle": 950.0, "red": 6800.0, "gears": [4.21, 2.91, 2.08, 1.53, 1.17, 0.925, 0.755], "fin": 3.7, "cyl": 4, "irr": 0.2, "grip": 1.12, "mudGrip": 0.7, "armor": 1.18, "steer": 0.86, "cd": 0.3, "hcg": 0.544},
	"mk": {"name": "Titan", "cat": "x4", "col": 0xa9b2ac, "desc": "4x4 4 portes · toit noir, élargisseurs", "shape": "jeep", "mass": 2214.0, "L": 4.811, "W": 1.928, "H": 0.725, "cabH": 0.627, "ride": 0.5, "wr": 0.407, "ww": 0.265, "rk": 0.592, "rim": "mk", "hab": true, "wb": 2.949, "cgF": 0.4742, "drive": "awd", "tf": 0.5, "wf": 0.53, "ch": 330.0, "rp": 5250.0, "nm": 563.0, "rt": 3100.0, "lag": 0.2, "vm": 177.0, "idle": 750.0, "red": 6000.0, "gears": [4.26, 3.19, 2.43, 1.89, 1.49, 1.2, 0.976, 0.811, 0.685, 0.589], "fin": 4.6, "cyl": 6, "irr": 0.45, "grip": 1.05, "mudGrip": 1.3, "armor": 1.28, "steer": 0.7, "cd": 0.8, "hcg": 1.167},
	"rm": {"name": "Balèze", "cat": "x4", "col": 0x1f3354, "desc": "Pick-up 4x4 double cabine · V8 plein format", "shape": "pickup", "mass": 2405.0, "L": 6.14, "W": 2.09, "H": 0.96, "cabH": 0.573, "ride": 0.435, "wr": 0.4158, "ww": 0.275, "rk": 0.68, "hab": true, "wb": 3.9, "cgF": 0.4727, "drive": "awd", "tf": 0.5, "wf": 0.57, "ch": 395.0, "rp": 5600.0, "nm": 556.0, "rt": 3950.0, "vm": 175.0, "idle": 700.0, "red": 5800.0, "gears": [4.62, 3.23, 2.32, 1.71, 1.3, 1.02, 0.815, 0.672], "fin": 4.1, "cyl": 8, "irr": 0.6, "grip": 0.98, "mudGrip": 1.08, "armor": 1.3, "steer": 0.66, "cd": 0.66, "hcg": 1.063},
	"ji": {"name": "Chamois", "cat": "x4", "col": 0xd2dc1e, "desc": "Mini tout-terrain 2 portes · léger et vif", "hab": true, "shape": "jeep", "mass": 1040.0, "L": 3.5855, "W": 1.475, "H": 0.925, "cabH": 0.595, "ride": 0.205, "wr": 0.3485, "ww": 0.19, "rk": 0.623, "wb": 2.25, "cgF": 0.47095, "drive": "awd", "tf": 0.5, "wf": 0.53, "ch": 64.0, "rp": 6000.0, "nm": 96.0, "rt": 3500.0, "lag": 0.2, "vm": 140.0, "idle": 800.0, "red": 7000.0, "gears": [5.63, 3.54, 2.38, 1.7, 1.3], "fin": 4.3, "cyl": 3, "irr": 0.4, "grip": 1.0, "mudGrip": 1.16, "armor": 1.1, "steer": 0.88, "cd": 0.5, "hcg": 0.9},
	"mx": {"name": "Toupie", "cat": "truck", "col": 0xb5161f, "desc": "Toupie 6x4 · cabine avancée, 7 m³", "shape": "dump", "mass": 4600.0, "L": 8.18, "W": 2.55, "H": 1.1, "cabH": 1.14, "ride": 1.02, "wr": 0.56, "ww": 0.32, "rk": 0.52, "rim": "mx", "hab": true, "mixcab": true, "wb": 4.075, "cgF": 0.3399, "drive": "rwd", "tandem": true, "tsp": 1.35, "dual": 0.36, "wf": 0.36, "ch": 380.0, "rp": 1800.0, "nm": 1800.0, "rt": 1000.0, "lag": 0.35, "vm": 90.0, "mr": 12500.0, "idle": 560.0, "red": 2300.0, "gears": [7.53, 4.69, 3.08, 2.13, 1.55, 1.19], "fin": 4.3, "cyl": 6, "irr": 0.4, "diesel": true, "grip": 0.95, "mudGrip": 0.95, "armor": 1.08, "steer": 0.6, "cd": 0.95, "hcg": 1.45},
	"cy": {"name": "Panthère", "cat": "suv", "col": 0x8f979d, "desc": "SUV coupé sportif · rapide et lourd", "shape": "suv", "mass": 2220.0, "L": 4.942, "W": 1.995, "H": 0.94, "cabH": 0.466, "ride": 0.23, "wr": 0.377, "ww": 0.3, "rk": 0.74, "hab": true, "wb": 2.895, "cgF": 0.5, "drive": "awd", "tf": 0.4, "wf": 0.56, "ch": 640.0, "rp": 6000.0, "nm": 850.0, "rt": 2300.0, "lag": 0.2, "vm": 300.0, "idle": 750.0, "red": 6800.0, "gears": [3.66, 2.55, 1.83, 1.35, 1.02, 0.796, 0.638, 0.525], "fin": 4.0, "cyl": 8, "irr": 0.4, "grip": 1.06, "mudGrip": 0.86, "armor": 1.22, "steer": 0.72, "cd": 0.5, "hcg": 0.833},
	"rv": {"name": "Savane", "cat": "suv", "col": 0xf4c80a, "desc": "SUV super-sportif · face en Y", "shape": "suv", "mass": 2200.0, "L": 5.112, "W": 2.016, "H": 1.02, "cabH": 0.408, "ride": 0.21, "wr": 0.393, "ww": 0.3, "rk": 0.775, "hab": true, "wb": 3.003, "cgF": 0.5018, "drive": "awd", "tf": 0.4, "wf": 0.57, "ch": 650.0, "rp": 6000.0, "nm": 850.0, "rt": 2250.0, "lag": 0.2, "vm": 305.0, "idle": 800.0, "red": 6800.0, "gears": [3.58, 2.49, 1.79, 1.31, 0.995, 0.775, 0.62, 0.51], "fin": 4.2, "cyl": 8, "irr": 0.3, "grip": 1.0, "mudGrip": 0.88, "armor": 1.24, "steer": 0.74, "cd": 0.46, "hcg": 0.866},
	"tg": {"name": "Éclaireur", "cat": "suv", "col": 0x8d8468, "desc": "SUV familial 7 places · calandre chromée", "shape": "suv", "mass": 1610.0, "L": 4.758, "W": 1.864, "H": 0.91, "cabH": 0.465, "ride": 0.28, "wr": 0.359, "ww": 0.235, "rk": 0.71, "hab": true, "wb": 2.791, "cgF": 0.4798, "drive": "fwd", "wf": 0.58, "ch": 150.0, "rp": 5000.0, "nm": 250.0, "rt": 1500.0, "lag": 0.2, "vm": 205.0, "idle": 800.0, "red": 6400.0, "gears": [4.58, 3.07, 2.13, 1.53, 1.14, 0.886, 0.711], "fin": 4.2, "cyl": 4, "irr": 0.3, "grip": 1.02, "mudGrip": 0.94, "armor": 1.26, "steer": 0.76, "cd": 0.44, "hcg": 0.822},
	"x3": {"name": "Rapace", "cat": "suv", "col": 0x1b4a86, "desc": "Grand SUV sportif · double calandre haute", "shape": "suv", "mass": 2310.0, "L": 4.938, "W": 2.015, "H": 0.9, "cabH": 0.548, "ride": 0.3, "wr": 0.3765, "ww": 0.285, "rk": 0.73, "hab": true, "wb": 2.972, "cgF": 0.465, "drive": "awd", "tf": 0.35, "wf": 0.52, "ch": 625.0, "rp": 6000.0, "nm": 750.0, "rt": 1800.0, "lag": 0.2, "vm": 250.0, "idle": 750.0, "red": 7200.0, "gears": [3.97, 2.75, 1.95, 1.43, 1.08, 0.835, 0.666, 0.546], "fin": 3.9, "cyl": 8, "irr": 0.3, "grip": 1.08, "mudGrip": 0.84, "armor": 1.22, "steer": 0.78, "cd": 0.45, "hcg": 0.857},
	"rr": {"name": "Duchesse", "cat": "suv", "col": 0x26352b, "desc": "Grand SUV de luxe · onctueux", "shape": "suv", "mass": 2505.0, "L": 5.052, "W": 2.0, "H": 0.959, "cabH": 0.601, "ride": 0.3, "wr": 0.408, "ww": 0.285, "rk": 0.765, "hab": true, "wb": 2.997, "cgF": 0.4368, "drive": "awd", "tf": 0.5, "wf": 0.51, "tt": true, "ch": 350.0, "rp": 4000.0, "nm": 700.0, "rt": 1500.0, "lag": 0.25, "vm": 234.0, "idle": 700.0, "red": 4800.0, "gears": [4.39, 3.06, 2.19, 1.61, 1.22, 0.95, 0.76, 0.626], "fin": 4.0, "cyl": 6, "irr": 0.35, "diesel": true, "grip": 1.0, "mudGrip": 1.05, "armor": 1.27, "steer": 0.72, "cd": 0.48, "hcg": 0.941},
	"dt": {"name": "Pionnier", "cat": "suv", "col": 0x70745c, "desc": "SUV compact · élargisseurs, feux en Y", "hab": true, "shape": "suv", "mass": 1465.0, "L": 4.343, "W": 1.813, "H": 0.852, "cabH": 0.466, "ride": 0.3, "wr": 0.358, "ww": 0.215, "rk": 0.64, "wb": 2.657, "cgF": 0.5053, "drive": "awd", "tf": 0.55, "wf": 0.59, "tv": true, "tt": true, "ch": 130.0, "rp": 4500.0, "nm": 230.0, "rt": 2250.0, "lag": 0.2, "vm": 180.0, "idle": 800.0, "red": 6000.0, "gears": [5.11, 3.16, 2.06, 1.42, 1.03, 0.783], "fin": 4.4, "cyl": 3, "irr": 0.4, "grip": 0.98, "mudGrip": 1.06, "armor": 1.2, "steer": 0.76, "cd": 0.5, "hcg": 0.825},
	"mu": {"name": "Murmure", "cat": "car", "col": 0x9a1420, "desc": "Berline électrique liftback · silencieuse et fulgurante", "shape": "sedan", "xo": true, "hab": true, "mass": 2162.0, "L": 4.979, "W": 1.97, "H": 0.875, "cabH": 0.42, "ride": 0.15, "wr": 0.351, "ww": 0.245, "rk": 0.8333, "wb": 2.962, "cgF": 0.4884, "drive": "awd", "tf": 0.35, "wf": 0.48, "ch": 1020.0, "nm": 1420.0, "ev": true, "vm": 262.0, "idle": 700.0, "red": 18000.0, "gears": [1.0], "fin": 8.89, "cyl": 4, "irr": 0.08, "grip": 1.08, "mudGrip": 0.76, "armor": 1.24, "steer": 0.78, "cd": 0.3, "hcg": 0.64},
	"gt": {"name": "Dragon", "cat": "car", "col": 0xcb5f1c, "desc": "Coupé intégral biturbo · feux ronds, grande gueule en V", "shape": "coupe", "mass": 1752.0, "L": 4.71, "W": 1.895, "H": 0.805, "cabH": 0.4, "ride": 0.17, "wr": 0.352, "ww": 0.28, "rk": 0.774, "hab": true, "wb": 2.78, "cgF": 0.502, "drive": "awd", "tf": 0.4, "wf": 0.53, "ch": 570.0, "rp": 6800.0, "nm": 637.0, "rt": 3300.0, "lag": 0.25, "vm": 315.0, "idle": 800.0, "red": 7000.0, "gears": [3.8, 2.3, 1.6, 1.25, 1.0, 0.8], "fin": 3.7, "cyl": 6, "irr": 0.15, "grip": 1.14, "mudGrip": 0.8, "armor": 1.22, "steer": 0.76, "cd": 0.26, "hcg": 0.6},
	"my": {"name": "Sillage", "cat": "suv", "col": 0xf1f2f2, "desc": "SUV électrique compact · nez fermé, grand hayon vitré", "shape": "suv", "xo": true, "hab": true, "mass": 1990.0, "L": 4.751, "W": 1.921, "H": 0.983, "cabH": 0.474, "ride": 0.167, "wr": 0.3744, "ww": 0.26, "rk": 0.777, "wb": 2.902, "cgF": 0.4861, "drive": "awd", "tf": 0.4, "wf": 0.48, "ch": 351.0, "nm": 493.0, "ev": true, "vm": 217.0, "idle": 700.0, "red": 18000.0, "gears": [1.0], "fin": 11.44, "cyl": 4, "irr": 0.08, "grip": 1.04, "mudGrip": 0.82, "armor": 1.25, "steer": 0.76, "cd": 0.34, "hcg": 0.76},
	"ra": {"name": "Marmotte", "cat": "suv", "col": 0x9da39b, "desc": "SUV compact · calandre hexagonale, feux arrière en Z", "shape": "suv", "mass": 1720.0, "L": 4.6, "W": 1.855, "H": 0.955, "cabH": 0.535, "ride": 0.195, "wr": 0.3706, "ww": 0.235, "rk": 0.7356, "hab": true, "wb": 2.69, "cgF": 0.4833, "drive": "awd", "tf": 0.6, "wf": 0.58, "tv": true, "ch": 222.0, "rp": 5700.0, "nm": 320.0, "rt": 1500.0, "vm": 180.0, "idle": 800.0, "red": 6400.0, "gears": [4.44, 3.02, 2.15, 1.59, 1.23, 0.99], "fin": 4.2, "cyl": 4, "irr": 0.3, "grip": 1.0, "mudGrip": 0.96, "armor": 1.22, "steer": 0.76, "cd": 0.46, "hcg": 0.83},
	"cp": {"name": "Galet", "cat": "car", "col": 0xc3c8cc, "desc": "Coupé sportif compact · calandre à cadre unique, becquet rétractable", "shape": "coupe", "mass": 1260.0, "L": 4.178, "W": 1.842, "H": 0.805, "cabH": 0.382, "ride": 0.165, "wr": 0.3145, "ww": 0.245, "rk": 0.804, "hab": true, "wb": 2.468, "cgF": 0.5165, "drive": "fwd", "wf": 0.59, "ch": 200.0, "rp": 5100.0, "nm": 280.0, "rt": 1800.0, "lag": 0.2, "vm": 240.0, "idle": 900.0, "red": 6800.0, "gears": [2.99, 2.01, 1.42, 1.04, 0.799, 0.64], "fin": 4.5, "cyl": 4, "irr": 0.16, "grip": 1.1, "mudGrip": 0.85, "armor": 1.2, "steer": 0.8, "cd": 0.31, "hcg": 0.69},
	"u2": {"name": "Le Bricoleur", "cat": "car", "desc": "Fourgonnette tôlée de 2001 · 2 places, portes battantes", "shape": "wagon", "mass": 1186.0, "L": 4.108, "W": 1.719, "H": 0.916, "cabH": 0.746, "ride": 0.14, "wr": 0.2916, "ww": 0.175, "rk": 0.67, "rim": "u2", "hab": true, "col": 0xe8e1ce, "wb": 2.69, "cgF": 0.53569, "drive": "fwd", "wf": 0.6, "ch": 90.0, "rp": 4000.0, "nm": 205.0, "rt": 1900.0, "lag": 0.25, "vm": 160.0, "idle": 800.0, "red": 4600.0, "gears": [3.455, 1.87, 1.148, 0.822, 0.66], "fin": 3.79, "cyl": 4, "irr": 0.3, "diesel": true, "grip": 1.0, "mudGrip": 0.92, "armor": 1.15, "steer": 0.88, "cd": 0.66, "hcg": 0.7},
	"g1": {"name": "La Gouaille", "cat": "car", "col": 0xc4141c, "colf": [1, 0], "desc": "Compacte sportive de 1979 · 3 portes", "shape": "hatch", "mass": 810.0, "L": 3.815, "W": 1.63, "H": 0.742, "cabH": 0.503, "ride": 0.15, "wr": 0.2876, "ww": 0.175, "rk": 0.6328, "rim": "g1", "hab": true, "wb": 2.4, "cgF": 0.521875, "drive": "fwd", "wf": 0.62, "ch": 110.0, "rp": 6100.0, "nm": 140.0, "rt": 5000.0, "vm": 182.0, "idle": 900.0, "red": 6800.0, "gears": [3.45, 2.12, 1.44, 1.13, 0.91], "fin": 3.94, "cyl": 4, "irr": 0.22, "grip": 1.04, "mudGrip": 0.9, "armor": 1.14, "steer": 0.87, "cd": 0.42, "hcg": 0.64},
	"p9": {"name": "Échappée belle", "cat": "car", "col": 0x3f4246, "desc": "Compacte sportive de 1989 · 3 portes", "shape": "hatch", "mass": 880.0, "L": 3.705, "W": 1.589, "H": 0.657, "cabH": 0.537, "ride": 0.155, "wr": 0.29225, "ww": 0.185, "rk": 0.70317, "rim": "p9", "hab": true, "wb": 2.42, "cgF": 0.515495867768595, "drive": "fwd", "wf": 0.62, "ch": 130.0, "rp": 6000.0, "nm": 164.0, "rt": 4750.0, "vm": 206.0, "idle": 900.0, "red": 6800.0, "gears": [3.25, 1.85, 1.28, 0.97, 0.76], "fin": 3.69, "cyl": 4, "irr": 0.22, "grip": 1.04, "mudGrip": 0.9, "armor": 1.13, "steer": 0.88, "cd": 0.34, "hcg": 0.64},
	"s5": {"name": "La Frondeuse", "cat": "car", "col": 0x2458a6, "desc": "Compacte à moteur central de 1983 · 3 portes", "shape": "hatch", "mass": 970.0, "L": 3.664, "W": 1.752, "H": 0.695, "cabH": 0.478, "ride": 0.15, "wr": 0.289, "ww": 0.205, "rk": 0.66, "hab": true, "wb": 2.43, "xo": true, "cgF": 0.47489711934156376, "drive": "rwd", "wf": 0.4, "eng": "c", "ch": 160.0, "rp": 6000.0, "nm": 221.0, "rt": 3250.0, "lag": 0.55, "vm": 200.0, "idle": 950.0, "red": 6500.0, "gears": [3.36, 2.06, 1.38, 1.06, 0.87], "fin": 3.87, "cyl": 4, "irr": 0.2, "grip": 1.08, "mudGrip": 0.85, "armor": 1.13, "steer": 0.86, "cd": 0.38, "hcg": 0.64},
	"o2": {"name": "La Flèche", "cat": "car", "col": 0x0a4b85, "desc": "Berlinette à moteur arrière de 1970 · quatre phares ronds", "shape": "coupe", "mass": 685.0, "L": 3.845, "W": 1.52, "H": 0.635, "cabH": 0.35, "ride": 0.135, "wr": 0.29, "ww": 0.168, "rk": 0.6, "rim": "o2", "hab": true, "wb": 2.1, "ub": 0.22, "cgF": 0.454048, "drive": "rwd", "wf": 0.41, "eng": "r", "ch": 125.0, "rp": 6000.0, "nm": 147.0, "rt": 5000.0, "vm": 215.0, "idle": 900.0, "red": 7000.0, "gears": [3.61, 2.37, 1.7, 1.3, 1.03], "fin": 3.37, "cyl": 4, "irr": 0.22, "grip": 1.06, "mudGrip": 0.84, "armor": 1.1, "steer": 0.9, "cd": 0.34, "hcg": 0.5},
	"o1": {"name": "La Féline", "cat": "car", "col": 0x0d4024, "desc": "Coupé grand tourisme de 1964 · long capot, conduite à droite", "shape": "coupe", "mass": 1225.0, "L": 4.453, "W": 1.657, "H": 0.675, "cabH": 0.407, "ride": 0.14, "ub": 0.2, "wr": 0.344, "ww": 0.168, "rk": 0.612, "rim": "o1", "rhd": true, "wb": 2.4384, "cgF": 0.46453, "drive": "rwd", "wf": 0.5, "ch": 225.0, "rp": 5500.0, "nm": 305.0, "rt": 4000.0, "vm": 240.0, "idle": 700.0, "red": 6100.0, "gears": [3.377, 1.86, 1.283, 1.0], "fin": 3.31, "cyl": 6, "irr": 0.18, "grip": 1.05, "mudGrip": 0.8, "armor": 1.1, "steer": 0.72, "cd": 0.36, "hcg": 0.59},
	"o3": {"name": "La Précieuse", "cat": "car", "col": 0xe0981a, "desc": "Coupé sportif de 1967 · moteur arrière, empattement court", "shape": "coupe", "mass": 1030.0, "L": 4.163, "W": 1.61, "H": 0.745, "cabH": 0.446, "ride": 0.13, "ub": 0.2, "wr": 0.318, "ww": 0.165, "rk": 0.63, "rim": "o3", "wb": 2.211, "cgF": 0.47286, "drive": "rwd", "eng": "r", "wf": 0.42, "ch": 160.0, "rp": 6600.0, "nm": 178.0, "rt": 5200.0, "vm": 225.0, "idle": 900.0, "red": 7300.0, "gears": [3.091, 1.889, 1.318, 1.04, 0.793], "fin": 4.4286, "cyl": 6, "irr": 0.12, "grip": 1.06, "mudGrip": 0.83, "armor": 1.03, "steer": 0.9, "cd": 0.38, "hcg": 0.56, "hab": true},
	"o4": {"name": "La Diva", "cat": "car", "col": 0x881012, "desc": "Berlinette grand tourisme de 1963 · V12 à l'avant, ligne fuyante", "shape": "coupe", "mass": 1125.0, "L": 4.41, "W": 1.75, "H": 0.745, "cabH": 0.415, "ride": 0.13, "ub": 0.2, "wr": 0.338, "ww": 0.175, "rk": 0.622, "rim": "o4", "wb": 2.4, "cgF": 0.43125, "drive": "rwd", "wf": 0.5, "ch": 240.0, "rp": 7500.0, "nm": 245.0, "rt": 5000.0, "vm": 240.0, "idle": 800.0, "red": 7600.0, "gears": [2.667, 1.791, 1.319, 1.0], "fin": 4.0, "cyl": 12, "irr": 0.08, "grip": 1.08, "mudGrip": 0.78, "armor": 1.04, "steer": 0.66, "cd": 0.34, "hcg": 0.57},
	"o5": {"name": "La Riviera", "cat": "car", "col": 0xa9adb0, "desc": "Roadster de 1968 · toit rigide creux, six cylindres", "shape": "coupe", "mass": 1360.0, "L": 4.285, "W": 1.76, "H": 0.725, "cabH": 0.43, "ride": 0.15, "ub": 0.24, "wr": 0.3185, "ww": 0.178, "rk": 0.597, "rim": "o5", "wb": 2.4, "cgF": 0.43646, "drive": "rwd", "wf": 0.533, "ch": 170.0, "rp": 5750.0, "nm": 240.0, "rt": 4500.0, "vm": 200.0, "idle": 750.0, "red": 6500.0, "gears": [4.05, 2.23, 1.4, 1.0], "fin": 3.92, "cyl": 6, "irr": 0.18, "grip": 1.04, "mudGrip": 0.84, "armor": 1.16, "steer": 0.72, "cd": 0.42, "hcg": 0.6},
	"o7": {"name": "La Sauvage", "cat": "car", "col": 0x15213f, "desc": "Fastback américain de 1967 · V8, deux projecteurs dans la calandre", "shape": "coupe", "mass": 1337.0, "L": 4.663, "W": 1.801, "H": 0.745, "cabH": 0.431, "ride": 0.14, "ub": 0.3, "wr": 0.33, "ww": 0.187, "rk": 0.5758, "rim": "o7", "wb": 2.743, "cgF": 0.46537, "drive": "rwd", "idle": 650.0, "red": 5200.0, "gears": [2.78, 1.93, 1.36, 1.0], "fin": 3.25, "cyl": 8, "irr": 0.32, "wf": 0.58, "ch": 191.0, "rp": 4800.0, "nm": 358.0, "rt": 3200.0, "vm": 190.0, "grip": 1.0, "mudGrip": 0.82, "armor": 1.17, "steer": 0.72, "cd": 0.44, "hcg": 0.64},
	"o6": {"name": "Le Gentleman", "cat": "car", "col": 0xaaaba5, "desc": "Coupé grand tourisme de 1964 · 2+2, long capot, conduite à droite", "shape": "coupe", "mass": 1468.0, "L": 4.57, "W": 1.676, "H": 0.74, "cabH": 0.42, "ride": 0.16, "ub": 0.2, "wr": 0.335, "ww": 0.185, "rk": 0.6209, "rim": "o6", "rhd": true, "wb": 2.49, "cgF": 0.40261, "drive": "rwd", "wf": 0.51, "ch": 240.0, "rp": 5500.0, "nm": 330.0, "rt": 3850.0, "vm": 229.0, "idle": 700.0, "red": 6000.0, "gears": [2.73, 1.76, 1.23, 1.0, 0.834], "fin": 3.77, "cyl": 6, "irr": 0.18, "grip": 1.04, "mudGrip": 0.8, "armor": 1.14, "steer": 0.71, "cd": 0.38, "hcg": 0.62},
	"o8": {"name": "La Déesse", "cat": "car", "col": 0xdee1d1, "desc": "Berline traction de 1967 · suspension hydropneumatique", "shape": "sedan", "mass": 1280.0, "L": 4.838, "W": 1.79, "H": 0.79, "cabH": 0.535, "ride": 0.145, "ub": 0.2, "wr": 0.333, "ww": 0.18, "rk": 0.628, "rim": "o8", "wb": 3.125, "cgF": 0.53952, "drive": "fwd", "idle": 750.0, "red": 6000.0, "gears": [3.25, 1.941, 1.273, 0.852], "fin": 4.375, "cyl": 4, "irr": 0.24, "wf": 0.65, "ch": 100.0, "rp": 5500.0, "nm": 160.0, "rt": 3500.0, "vm": 175.0, "grip": 1.04, "mudGrip": 0.95, "armor": 1.17, "steer": 0.7, "cd": 0.38, "hcg": 0.58},
	"a6": {"name": "La Fulgurante", "cat": "car", "col": 0xf0f0ec, "desc": "Coupé à hayon de 1983 · 3 portes, conduite à droite", "shape": "hatch", "mass": 940.0, "L": 4.205, "W": 1.625, "H": 0.711, "cabH": 0.474, "ride": 0.15, "wr": 0.2946, "ww": 0.185, "rk": 0.5805, "rim": "a6", "hab": true, "xo": true, "rhd": true, "wb": 2.4, "cgF": 0.4752, "drive": "rwd", "wf": 0.53, "ch": 130.0, "rp": 6600.0, "nm": 149.0, "rt": 5200.0, "vm": 195.0, "idle": 850.0, "red": 7500.0, "gears": [3.587, 2.022, 1.384, 1.0, 0.861], "fin": 4.3, "cyl": 4, "irr": 0.2, "grip": 1.05, "mudGrip": 0.87, "armor": 1.13, "steer": 0.87, "cd": 0.35, "hcg": 0.63},
	"hc": {"name": "La Tranchante", "cat": "car", "col": 0xefece0, "desc": "Compacte sportive de 2023 · traction, grand aileron, trois sorties centrales", "shape": "hatch", "mass": 1429.0, "L": 4.594, "W": 1.89, "H": 0.8, "cabH": 0.486, "ride": 0.121, "ub": 0.14, "wr": 0.3208, "ww": 0.265, "rk": 0.7521, "rim": "hc", "wb": 2.735, "cgF": 0.5073, "drive": "fwd", "idle": 850.0, "red": 7000.0, "gears": [3.625, 2.115, 1.529, 1.125, 0.911, 0.735], "fin": 3.842, "cyl": 4, "irr": 0.2, "wf": 0.62, "ch": 329.0, "rp": 6500.0, "nm": 420.0, "rt": 2200.0, "lag": 0.3, "vm": 275.0, "grip": 1.12, "mudGrip": 0.78, "armor": 1.2, "steer": 0.88, "cd": 0.34, "hcg": 0.6},
	"aq": {"name": "La Catapulte", "cat": "car", "col": 0xb11219, "desc": "Coupé turbo de 1984 · empattement court, transmission intégrale", "shape": "coupe", "mass": 1298.0, "L": 4.16, "W": 1.79, "H": 0.705, "cabH": 0.465, "ride": 0.15, "ub": 0.15, "wr": 0.29, "ww": 0.235, "rk": 0.691, "rim": "aq", "wb": 2.204, "cgF": 0.4982, "drive": "awd", "idle": 900.0, "red": 7300.0, "gears": [3.5, 2.083, 1.368, 0.962, 0.821], "fin": 3.875, "cyl": 5, "irr": 0.3, "tf": 0.5, "wf": 0.577, "ch": 306.0, "rp": 6700.0, "nm": 350.0, "rt": 3700.0, "lag": 0.65, "vm": 248.0, "grip": 1.1, "mudGrip": 1.0, "armor": 1.15, "steer": 0.86, "cd": 0.43, "hcg": 0.64},
	"e3": {"name": "La Bavaroise", "cat": "car", "col": 0xc41a1c, "desc": "Coupé sportif de 1988 · 2 portes", "shape": "coupe", "mass": 1200.0, "L": 4.345, "W": 1.68, "H": 0.726, "cabH": 0.494, "ride": 0.15, "wr": 0.303, "ww": 0.205, "rk": 0.63, "rim": "e3", "hab": true, "ub": 0.15, "xo": true, "wb": 2.562, "cgF": 0.452576, "drive": "rwd", "wf": 0.52, "ch": 200.0, "rp": 6750.0, "nm": 240.0, "rt": 4750.0, "vm": 235.0, "idle": 900.0, "red": 7250.0, "gears": [3.72, 2.4, 1.77, 1.26, 1.0], "fin": 3.25, "cyl": 4, "irr": 0.18, "grip": 1.08, "mudGrip": 0.85, "armor": 1.15, "steer": 0.8, "cd": 0.33, "hcg": 0.65},
	"w2": {"name": "La Baronne", "cat": "car", "col": 0x1b2029, "desc": "Berline sportive de 1990 · 4 portes, grand aileron", "shape": "sedan", "mass": 1340.0, "L": 4.543, "W": 1.72, "H": 0.711, "cabH": 0.481, "ride": 0.15, "wr": 0.322, "ww": 0.245, "rk": 0.696, "rim": "w2", "hab": true, "ub": 0.15, "wb": 2.665, "cgF": 0.425, "drive": "rwd", "wf": 0.53, "ch": 235.0, "rp": 7200.0, "nm": 245.0, "rt": 5000.0, "vm": 250.0, "idle": 900.0, "red": 7700.0, "gears": [4.08, 2.52, 1.77, 1.26, 1.0], "fin": 3.46, "cyl": 4, "irr": 0.18, "grip": 1.1, "mudGrip": 0.84, "armor": 1.18, "steer": 0.78, "cd": 0.31, "hcg": 0.64},
	"ec": {"name": "La Tornade", "cat": "car", "col": 0x1c3f73, "desc": "Compacte turbo de 1993 · 3 portes, transmission intégrale", "shape": "hatch", "mass": 1275.0, "L": 4.211, "W": 1.742, "H": 0.725, "cabH": 0.525, "ride": 0.15, "wr": 0.3045, "ww": 0.225, "rk": 0.668, "rim": "ec", "ub": 0.15, "hab": true, "wb": 2.551, "cgF": 0.490984, "drive": "awd", "tf": 0.34, "wf": 0.57, "ch": 227.0, "rp": 6250.0, "nm": 304.0, "rt": 3500.0, "lag": 0.5, "vm": 232.0, "idle": 900.0, "red": 6700.0, "gears": [3.61, 2.08, 1.36, 1.0, 0.83], "fin": 3.62, "cyl": 4, "irr": 0.18, "grip": 1.1, "mudGrip": 1.0, "armor": 1.16, "steer": 0.82, "cd": 0.38, "hcg": 0.66},
	"u5": {"name": "Le Colosse", "cat": "car", "desc": "Grand fourgon tôlé de 2008 · toit surélevé, propulsion", "shape": "wagon", "mass": 2185.0, "L": 5.91, "W": 1.993, "H": 1.15, "cabH": 1.25, "ride": 0.3, "wr": 0.356, "ww": 0.235, "rk": 0.6, "rim": "u5", "hab": true, "col": 0x95989d, "wb": 3.665, "cgF": 0.466303, "drive": "rwd", "wf": 0.55, "ch": 150.0, "rp": 3800.0, "nm": 330.0, "rt": 1800.0, "lag": 0.3, "vm": 155.0, "idle": 800.0, "red": 4500.0, "gears": [4.9, 2.7, 1.65, 1.15, 0.87, 0.7], "fin": 3.92, "cyl": 4, "irr": 0.42, "diesel": true, "grip": 0.95, "mudGrip": 0.86, "armor": 1.17, "steer": 0.58, "cd": 0.89, "hcg": 0.9},
	"d1": {"name": "La Turinoise", "cat": "car", "desc": "Compacte intégrale turbo de 1992 · 5 portes", "shape": "hatch", "mass": 1300.0, "L": 3.898, "W": 1.767, "H": 0.74, "cabH": 0.465, "ride": 0.16, "wr": 0.293, "ww": 0.205, "rk": 0.675, "rim": "d1", "hab": true, "col": 0xe9ecef, "xo": true, "wb": 2.479, "cgF": 0.524, "drive": "awd", "tf": 0.47, "wf": 0.6, "tv": true, "ch": 210.0, "rp": 5750.0, "nm": 298.0, "rt": 3500.0, "lag": 0.45, "vm": 220.0, "idle": 900.0, "red": 6500.0, "gears": [3.5, 2.18, 1.52, 1.16, 0.92], "fin": 3.11, "cyl": 4, "irr": 0.2, "grip": 1.08, "mudGrip": 1.0, "armor": 1.14, "steer": 0.84, "cd": 0.41, "hcg": 0.64},
	"u6": {"name": "Le Déménageur", "cat": "car", "desc": "Fourgon tôlé de 2009 · porte coulissante, traction avant", "shape": "wagon", "mass": 2000.0, "L": 5.413, "W": 2.05, "H": 0.96, "cabH": 1.244, "ride": 0.32, "wr": 0.341, "ww": 0.215, "rk": 0.5587, "rim": "u6", "wb": 3.45, "cgF": 0.49029, "drive": "fwd", "wf": 0.6, "ch": 130.0, "rp": 3600.0, "nm": 320.0, "rt": 1800.0, "lag": 0.3, "vm": 145.0, "idle": 750.0, "red": 4000.0, "gears": [3.67, 2.2, 1.47, 1.1, 0.87, 0.733], "fin": 4.867, "cyl": 4, "irr": 0.4, "diesel": true, "grip": 0.98, "mudGrip": 0.88, "armor": 1.16, "steer": 0.68, "cd": 0.72, "hcg": 1.02, "col": 0xefe7d2},
	"u1": {"name": "Le Facteur", "cat": "car", "desc": "Fourgonnette tôlée diesel de 2000 · portes arrière battantes", "shape": "wagon", "mass": 1060.0, "L": 4.035, "W": 1.672, "H": 0.8, "cabH": 0.815, "ride": 0.22, "wr": 0.2933, "ww": 0.165, "rk": 0.6495, "rim": "u1", "col": 0xf7c516, "xo": true, "hab": true, "wb": 2.605, "cgF": 0.5, "drive": "fwd", "wf": 0.6, "ch": 64.0, "rp": 4500.0, "nm": 120.0, "rt": 2250.0, "vm": 145.0, "idle": 850.0, "red": 4800.0, "gears": [3.73, 2.05, 1.32, 0.97, 0.8], "fin": 4.6, "cyl": 4, "irr": 0.42, "diesel": true, "grip": 1.04, "mudGrip": 0.92, "armor": 1.14, "steer": 0.92, "cd": 0.55, "hcg": 0.74},
	"u7": {"name": "L'Américain", "cat": "car", "desc": "Fourgon américain de 1985 · V8 à couple, propulsion", "shape": "wagon", "mass": 1730.0, "L": 5.136, "W": 2.019, "H": 1.022, "cabH": 0.63, "ride": 0.35, "wr": 0.3593, "ww": 0.215, "rk": 0.6, "rim": "u7", "wb": 3.175, "cgF": 0.429, "drive": "rwd", "wf": 0.55, "ch": 168.0, "rp": 4000.0, "nm": 332.0, "rt": 2000.0, "vm": 161.0, "idle": 600.0, "red": 4400.0, "gears": [2.52, 1.52, 1.0], "fin": 3.73, "cyl": 8, "irr": 0.5, "grip": 0.95, "mudGrip": 0.84, "armor": 1.18, "steer": 0.62, "cd": 0.72, "hcg": 0.81, "col": 0xe6dfc9, "band": [0.93, 1.163, 0x5e1322]},
	"u8": {"name": "Le Furieux", "cat": "car", "desc": "Fourgon de course de 1994 · V8 central, conduite à droite", "shape": "wagon", "mass": 890.0, "L": 4.6, "W": 1.88, "H": 0.87, "cabH": 0.7, "ride": 0.1, "wr": 0.31, "ww": 0.29, "rk": 0.575, "rim": "u8", "col": 0xeceef0, "xo": true, "rhd": true, "hab": true, "wb": 2.79, "ub": 0.2, "cgF": 0.4928, "drive": "rwd", "wf": 0.42, "eng": "c", "ch": 650.0, "rp": 13000.0, "nm": 353.0, "rt": 11000.0, "vm": 320.0, "idle": 1800.0, "red": 13000.0, "gears": [2.67, 1.9, 1.45, 1.18, 1.0], "fin": 5.86, "cyl": 8, "irr": 0.12, "grip": 1.1, "mudGrip": 0.45, "armor": 1.1, "steer": 0.74, "cd": 0.55, "hcg": 0.6},
	"u3": {"name": "Le Combi", "cat": "car", "desc": "Fourgon tôlé de 1988 · moteur arrière à plat", "shape": "wagon", "mass": 1395.0, "L": 4.57, "W": 1.845, "H": 0.964, "cabH": 0.659, "ride": 0.335, "wr": 0.325, "ww": 0.185, "rk": 0.585, "rim": "u3", "hab": true, "xo": true, "wb": 2.46, "cgF": 0.5397, "drive": "rwd", "wf": 0.45, "eng": "r", "ch": 112.0, "rp": 4800.0, "nm": 174.0, "rt": 2800.0, "vm": 150.0, "idle": 850.0, "red": 5400.0, "gears": [4.11, 2.33, 1.48, 1.02, 0.82], "fin": 4.57, "cyl": 4, "irr": 0.26, "grip": 0.98, "mudGrip": 0.94, "armor": 1.12, "steer": 0.74, "cd": 0.85, "hcg": 0.82, "col": 0xd5c09a},
	"u4": {"name": "Le Chantier", "cat": "car", "desc": "Fourgon tôlé de 2005 · portes battantes, coulissante à droite", "shape": "wagon", "mass": 1677.0, "L": 4.782, "W": 1.904, "H": 0.94, "cabH": 0.79, "ride": 0.21, "wr": 0.33, "ww": 0.195, "rk": 0.655, "rim": "u4", "hab": true, "col": 0xe8ebeb, "xo": true, "wb": 3.098, "cgF": 0.4971, "drive": "fwd", "wf": 0.6, "ch": 100.0, "rp": 3500.0, "nm": 240.0, "rt": 2000.0, "lag": 0.25, "vm": 155.0, "idle": 800.0, "red": 4500.0, "gears": [3.9, 2.4, 1.6, 1.2, 1.0, 0.86], "fin": 4.2, "cyl": 4, "irr": 0.38, "diesel": true, "grip": 1.0, "mudGrip": 0.92, "armor": 1.14, "steer": 0.72, "cd": 0.72, "hcg": 0.79},
}

## Transmission (clé dk) : nom, conseil de la carte et de la fiche, couple perdu par % de dégâts arrière (r) et avant (f).
const DRV := {
	"rwd": {"n": "Propulsion", "t": "arrière glissant, craint les chocs arrière", "r": 0.36, "f": 0.07},
	"fwd": {"n": "Traction", "t": "élargit à pleins gaz, craint les chocs avant", "r": 0.06, "f": 0.34},
	"awd": {"n": "Intégrale", "t": "accroche partout, pertes réparties", "r": 0.17, "f": 0.17},
	"x4": {"n": "4x4", "t": "fort dans la boue, moins vif sur goudron", "r": 0.17, "f": 0.17},
	"b64": {"n": "6x4", "t": "deux ponts moteurs, craint les chocs arrière", "r": 0.36, "f": 0.07},
}

## Difficulté de l'IA : visée (g, l), acharnement sur le joueur (pl), gaz, puissance,
## dégâts reçus / infligés par le joueur, usage du frein à main (hb), réflexe d'esquive (ex).
const DIFFS := {
	"easy": {"g": 0.7, "l": 0.45, "pl": 1.45, "thr": 0.8, "pw": 0.9, "take": 0.7, "deal": 1.2, "hb": 0.3, "ex": 0.25},
	"medium": {"g": 1.0, "l": 1.0, "pl": 1.0, "thr": 1.0, "pw": 1.0, "take": 1.0, "deal": 1.0, "hb": 0.5, "ex": 0.5},
	"hard": {"g": 1.18, "l": 1.3, "pl": 0.72, "thr": 1.0, "pw": 1.08, "take": 1.25, "deal": 0.9, "hb": 0.85, "ex": 0.8},
}

## État des pneus par roue : facteur d'adhérence, tirage, résistance au roulement.
const TFK := [1.0, 0.7, 0.45]
const TFP := [0.0, 1.0, 1.8]
const TFR := [0.0, 0.035, 0.08]

const META := preload("res://assets/vehicles/vehicles_meta.gd")


## Données géométriques issues du convertisseur (tools/dfv_to_glb.py) : empattement réel,
## voie (wx), cabine, boîtes englobantes de la carrosserie, matériaux.
static func meta(id: String) -> Dictionary:
	return META.DATA.get(id, {})


## Transmission affichée et son conseil (drvName et DRV[dk].t du jeu web).
static func drive_name(id: String) -> String:
	return DRV[TYPES[id]["dk"]]["n"]


static func drive_hint(id: String) -> String:
	return DRV[TYPES[id]["dk"]]["t"]


## Ancrage [hauteur, z] mesuré sur le capot pour les accessoires optionnels.
## Un rayon d'export sans intersection peut laisser une composante nulle (ex. tw).
## Ne pas inventer de hauteur ni modifier les données de découpe des panneaux.
static func hood_anchor(m: Dictionary) -> Array:
	var hood: Variant = m.get("hood")
	if not hood is Array or hood.size() != 2:
		return []
	for v: Variant in hood:
		if not (v is float or v is int) or not is_finite(float(v)):
			return []
	return hood
