class_name VehicleTypes
## Valeurs de réglage reprises telles quelles du jeu web (reference/web/index.html, TYPES / DRV / DIFFS).
## Unités : masse en kg, longueurs en m, couple en N·m, régimes en tr/min.
## drive : rwd = propulsion, fwd = traction, awd = 4x4. cyl/diesel choisissent le son moteur.
## col : couleur d'origine propre au véhicule, proposée et prise par défaut au garage (absente : celle du mode).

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
		out[id] = t
	return out


## Noms affichés en jeu : clins d'œil aux vrais modèles. À part de REAL pour que la retouche d'un véhicule
## (sa ligne de REAL) n'entre jamais en conflit avec eux.
const NAMES := {
	"u2": "Le Bricoleur",
	"g1": "La Gouaille",
	"p9": "Échappée belle",
	"s5": "La Frondeuse",
	"a6": "La Fulgurante",
	"o1": "La Féline",
	"e3": "La Bavaroise",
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
	"rc": {"name": "Fusée", "cat": "car", "col": 0xf6be00, "desc": "Coupé sport · moteur arrière, nerveux", "shape": "coupe", "mass": 1180.0, "L": 4.519, "W": 1.852, "H": 0.742, "cabH": 0.426, "ride": 0.13, "wr": 0.355, "ww": 0.27, "rk": 0.78, "wb": 2.45, "ub": 0.2, "cgF": 0.48, "drive": "rwd", "tq": 520.0, "idle": 950.0, "red": 7800.0, "gears": [3.2, 2.1, 1.5, 1.15, 0.92], "fin": 5.0, "cyl": 4, "irr": 0.12, "grip": 1.12, "mudGrip": 0.8, "armor": 1.22, "steer": 0.72, "cd": 0.32, "hcg": 0.682},
	"sd": {"name": "Paquebot", "cat": "car", "col": 0x4d2a70, "desc": "Muscle car V8 · phares ronds, capot à prises d'air", "shape": "sedan", "mass": 1950.0, "L": 5.018, "W": 1.923, "H": 0.82, "cabH": 0.449, "ride": 0.18, "wr": 0.364, "ww": 0.28, "rk": 0.73, "wb": 2.946, "cgF": 0.479, "drive": "rwd", "tq": 740.0, "idle": 650.0, "red": 5200.0, "gears": [2.9, 1.8, 1.25, 1.0], "fin": 3.9, "cyl": 8, "irr": 0.5, "grip": 1.0, "mudGrip": 0.85, "armor": 1.33, "steer": 0.7, "cd": 0.45, "hcg": 0.751},
	"ht": {"name": "Puce", "cat": "car", "col": 0x1a2750, "desc": "Compacte sportive 3 portes · vive", "shape": "hatch", "mass": 1120.0, "L": 4.176, "W": 1.735, "H": 0.751, "cabH": 0.538, "ride": 0.15, "wr": 0.318, "ww": 0.225, "rk": 0.72, "ub": 0.15, "wb": 2.517, "cgF": 0.5199, "drive": "fwd", "tq": 440.0, "idle": 900.0, "red": 7500.0, "gears": [3.4, 2.3, 1.7, 1.3, 1.05], "fin": 4.6, "cyl": 4, "irr": 0.18, "grip": 1.08, "mudGrip": 0.95, "armor": 1.18, "steer": 0.82, "cd": 0.38, "hcg": 0.697},
	"wg": {"name": "Familiale", "cat": "car", "col": 0xb5a08c, "desc": "Grand break familial · increvable", "shape": "wagon", "mass": 1550.0, "L": 4.785, "W": 1.715, "H": 0.745, "cabH": 0.5, "ride": 0.21, "wr": 0.31, "ww": 0.185, "rk": 0.58, "wb": 2.65, "cgF": 0.4443, "drive": "rwd", "tq": 480.0, "idle": 800.0, "red": 6000.0, "gears": [3.3, 2.1, 1.45, 1.1, 0.9], "fin": 4.1, "cyl": 4, "irr": 0.3, "grip": 1.02, "mudGrip": 0.88, "armor": 1.3, "steer": 0.74, "cd": 0.4, "hcg": 0.699},
	"x4": {"name": "Brute", "cat": "x4", "col": 0xbcab86, "desc": "Break 4x4 tôlé 5 portes · costaud", "shape": "suv", "mass": 2150.0, "L": 4.89, "W": 1.87, "H": 0.768, "cabH": 0.61, "ride": 0.54, "wr": 0.389, "ww": 0.265, "rk": 0.55, "wb": 2.73, "cgF": 0.423, "drive": "awd", "tq": 760.0, "idle": 750.0, "red": 5400.0, "gears": [3.4, 2.1, 1.45, 1.05], "fin": 4.1, "cyl": 8, "irr": 0.55, "grip": 1.0, "mudGrip": 1.05, "armor": 1.29, "steer": 0.72, "cd": 0.55, "hcg": 1.074},
	"jp": {"name": "Rocheuse", "cat": "x4", "col": 0x5a9e34, "desc": "Tout-terrain 2 portes · franchisseur", "shape": "jeep", "mass": 1600.0, "L": 4.237, "W": 1.875, "H": 0.617, "cabH": 0.631, "ride": 0.59, "wr": 0.415, "ww": 0.285, "rk": 0.52, "wb": 2.46, "cgF": 0.4403, "drive": "awd", "tq": 580.0, "idle": 800.0, "red": 5600.0, "gears": [3.6, 2.2, 1.5, 1.08], "fin": 4.3, "cyl": 6, "irr": 0.4, "grip": 1.0, "mudGrip": 1.12, "armor": 1.13, "steer": 0.84, "cd": 0.6, "hcg": 1.0},
	"rd": {"name": "Baroudeur", "cat": "x4", "col": 0x45503f, "desc": "4x4 d'expédition 5 portes · robuste", "shape": "raid", "mass": 2050.0, "L": 5.018, "W": 1.996, "H": 0.989, "cabH": 0.553, "ride": 0.339, "wr": 0.407, "ww": 0.255, "rk": 0.65, "wb": 3.022, "cgF": 0.4494, "drive": "awd", "tq": 640.0, "idle": 750.0, "red": 4800.0, "gears": [3.8, 2.2, 1.45, 1.05], "fin": 4.4, "cyl": 6, "irr": 0.45, "diesel": true, "grip": 1.0, "mudGrip": 1.1, "armor": 1.3, "steer": 0.72, "cd": 0.62, "hcg": 1.001},
	"pk": {"name": "Bouseux", "cat": "x4", "col": 0xb02420, "desc": "Pick-up simple cabine 4x4 · benne ouverte", "shape": "pickup", "mass": 2350.0, "L": 4.69, "W": 1.69, "H": 0.722, "cabH": 0.495, "ride": 0.54, "wr": 0.375, "ww": 0.215, "rk": 0.52, "wb": 2.84, "cgF": 0.448, "drive": "awd", "tq": 820.0, "idle": 700.0, "red": 5000.0, "gears": [3.5, 2.1, 1.4, 1.0], "fin": 4.1, "cyl": 8, "irr": 0.6, "grip": 0.98, "mudGrip": 1.02, "armor": 1.34, "steer": 0.7, "cd": 0.6, "hcg": 0.936},
	"tr": {"name": "Mastodonte", "cat": "truck", "col": 0xeef0ee, "desc": "Porteur fourgon · roues AR jumelées", "shape": "box", "mass": 3600.0, "L": 7.1, "W": 2.55, "H": 0.83, "cabH": 0.9, "ride": 0.93, "wr": 0.394, "ww": 0.245, "rk": 0.56, "wb": 3.8, "cgF": 0.4145, "drive": "rwd", "dual": 0.285, "tq": 1300.0, "idle": 600.0, "red": 3000.0, "gears": [5.0, 3.0, 1.9, 1.3, 1.05], "fin": 4.1, "cyl": 6, "irr": 0.3, "diesel": true, "grip": 0.96, "mudGrip": 0.92, "armor": 1.14, "steer": 0.64, "cd": 0.85, "hcg": 1.2975},
	"dp": {"name": "Benne", "cat": "truck", "col": 0x24609a, "desc": "Camion-benne 6x4 · massif", "shape": "dump", "mass": 4000.0, "L": 7.515, "W": 2.47, "H": 0.95, "cabH": 1.005, "ride": 0.72, "wr": 0.527, "ww": 0.28, "rk": 0.56, "wb": 4.3, "cgF": 0.4157, "drive": "awd", "tandem": true, "dual": 0.31, "tq": 1550.0, "idle": 550.0, "red": 2800.0, "gears": [5.5, 3.2, 2.0, 1.4], "fin": 4.3, "cyl": 6, "irr": 0.38, "diesel": true, "grip": 0.96, "mudGrip": 1.0, "armor": 1.2, "steer": 0.6, "cd": 0.95, "hcg": 1.33},
	"tw": {"name": "Dépanneuse", "cat": "truck", "col": 0xf0a80c, "desc": "Dépanneuse à capot · grue et lève-roues", "shape": "tow", "mass": 3500.0, "L": 6.29, "W": 2.456, "H": 0.85, "cabH": 0.58, "ride": 0.84, "wr": 0.527, "ww": 0.28, "rk": 0.54, "wb": 4.013, "cgF": 0.397, "drive": "rwd", "dual": 0.33, "tq": 1250.0, "idle": 600.0, "red": 3000.0, "gears": [5.0, 3.0, 1.9, 1.3, 1.05], "fin": 4.1, "cyl": 6, "irr": 0.3, "diesel": true, "grip": 0.96, "mudGrip": 0.9, "armor": 1.16, "steer": 0.66, "cd": 0.85, "hcg": 1.28},
	"bs": {"name": "Bahut", "cat": "truck", "col": 0xa3282a, "desc": "Vieil autocar à face plate · roues AR jumelées", "shape": "bus", "mass": 3800.0, "L": 8.54, "W": 2.42, "H": 1.24, "cabH": 1.25, "ride": 0.4, "wr": 0.453, "ww": 0.21, "rk": 0.56, "wb": 4.6, "cgF": 0.3152, "drive": "rwd", "dual": 0.27, "tq": 1350.0, "idle": 600.0, "red": 2900.0, "gears": [5.0, 3.0, 1.9, 1.3, 1.05], "fin": 4.2, "cyl": 6, "irr": 0.32, "diesel": true, "grip": 0.94, "mudGrip": 0.85, "armor": 1.06, "steer": 0.68, "cd": 1.0, "hcg": 1.16},
	"mv": {"name": "Tribu", "cat": "car", "col": 0x1478c8, "desc": "Muscle car V8 · fastback à trois barres", "shape": "coupe", "mass": 1750.0, "L": 4.811, "W": 1.916, "H": 0.822, "cabH": 0.435, "ride": 0.14, "wr": 0.343, "ww": 0.255, "rk": 0.7, "wb": 2.719, "ub": 0.24, "cgF": 0.4741, "drive": "fwd", "tq": 520.0, "idle": 800.0, "red": 6200.0, "gears": [3.3, 2.1, 1.45, 1.1, 0.9], "fin": 4.2, "cyl": 6, "irr": 0.3, "grip": 1.0, "mudGrip": 0.9, "armor": 1.28, "steer": 0.74, "cd": 0.42, "hcg": 0.658},
	"ml": {"name": "Bunker", "cat": "x4", "col": 0x14171c, "desc": "4x4 de luxe 5 portes V8 · carré et blindé", "shape": "suv", "mass": 2600.0, "L": 4.873, "W": 1.984, "H": 0.814, "cabH": 0.665, "ride": 0.49, "wr": 0.392, "ww": 0.275, "rk": 0.727, "wb": 2.89, "cgF": 0.4709, "drive": "awd", "tq": 900.0, "idle": 700.0, "red": 4200.0, "gears": [3.9, 2.3, 1.5, 1.05], "fin": 4.3, "cyl": 8, "irr": 0.6, "diesel": true, "grip": 1.0, "mudGrip": 1.15, "armor": 1.42, "steer": 0.68, "cd": 0.7, "hcg": 1.109},
	"ct": {"name": "Citerne", "cat": "truck", "col": 0xe6e9e6, "desc": "Camion-citerne 6x4 · lourd", "shape": "box", "mass": 4200.0, "L": 7.605, "W": 2.445, "H": 1.08, "cabH": 1.05, "ride": 0.72, "wr": 0.527, "ww": 0.28, "rk": 0.56, "wb": 4.41, "cgF": 0.4643, "drive": "rwd", "tandem": true, "dual": 0.31, "tq": 1450.0, "idle": 580.0, "red": 2900.0, "gears": [5.2, 3.1, 1.95, 1.35, 1.05], "fin": 4.2, "cyl": 6, "irr": 0.35, "diesel": true, "grip": 0.95, "mudGrip": 0.9, "armor": 1.18, "steer": 0.62, "cd": 0.9, "hcg": 1.38},
	"sp": {"name": "Comète", "cat": "car", "col": 0x1559b0, "desc": "Berlinette à moteur central · phares ronds à croix lumineuse", "shape": "coupe", "mass": 1380.0, "L": 4.178, "W": 1.798, "H": 0.727, "cabH": 0.395, "ride": 0.13, "wr": 0.316, "ww": 0.22, "rk": 0.77, "wb": 2.419, "ub": 0.2, "cgF": 0.513, "drive": "rwd", "tq": 720.0, "idle": 950.0, "red": 8500.0, "gears": [3.1, 2.1, 1.6, 1.25, 1.0, 0.82], "fin": 3.7, "cyl": 8, "irr": 0.2, "grip": 1.12, "mudGrip": 0.7, "armor": 0.9, "steer": 0.86, "cd": 0.3, "hcg": 0.544},
	"mk": {"name": "Titan", "cat": "x4", "col": 0xa9b2ac, "desc": "4x4 4 portes · toit noir, élargisseurs", "shape": "jeep", "mass": 3400.0, "L": 4.811, "W": 1.928, "H": 0.725, "cabH": 0.627, "ride": 0.5, "wr": 0.407, "ww": 0.265, "rk": 0.592, "rim": "mk", "wb": 2.949, "cgF": 0.4742, "drive": "awd", "tq": 1300.0, "idle": 750.0, "red": 5600.0, "gears": [3.6, 2.2, 1.45, 1.05], "fin": 4.6, "cyl": 8, "irr": 0.45, "grip": 1.05, "mudGrip": 1.3, "armor": 1.3, "steer": 0.7, "cd": 0.8, "hcg": 1.167},
	"rm": {"name": "Balèze", "cat": "x4", "col": 0x1f3354, "desc": "Pick-up 4x4 double cabine · V8 plein format", "shape": "pickup", "mass": 3000.0, "L": 6.14, "W": 2.09, "H": 0.96, "cabH": 0.573, "ride": 0.435, "wr": 0.4158, "ww": 0.275, "rk": 0.68, "wb": 3.9, "cgF": 0.4727, "drive": "awd", "tq": 1040.0, "idle": 700.0, "red": 5600.0, "gears": [3.5, 2.1, 1.4, 1.0], "fin": 4.1, "cyl": 8, "irr": 0.6, "grip": 0.98, "mudGrip": 1.08, "armor": 1.4, "steer": 0.66, "cd": 0.66, "hcg": 1.063},
	"ji": {"name": "Chamois", "cat": "x4", "col": 0xd2dc1e, "desc": "Mini tout-terrain 2 portes · léger et vif", "shape": "jeep", "mass": 1040.0, "L": 3.5855, "W": 1.475, "H": 0.925, "cabH": 0.595, "ride": 0.205, "wr": 0.3485, "ww": 0.19, "rk": 0.623, "wb": 2.25, "cgF": 0.47095, "drive": "awd", "tq": 340.0, "idle": 800.0, "red": 6000.0, "gears": [3.6, 2.2, 1.5, 1.08], "fin": 4.3, "cyl": 3, "irr": 0.4, "grip": 1.0, "mudGrip": 1.15, "armor": 0.95, "steer": 0.88, "cd": 0.5, "hcg": 0.9},
	"mx": {"name": "Toupie", "cat": "truck", "col": 0xb5161f, "desc": "Toupie 6x4 · cabine avancée, 7 m³", "shape": "dump", "mass": 4600.0, "L": 8.18, "W": 2.55, "H": 1.1, "cabH": 1.14, "ride": 1.02, "wr": 0.56, "ww": 0.32, "rk": 0.52, "wb": 4.075, "cgF": 0.3399, "drive": "rwd", "tandem": true, "tsp": 1.35, "dual": 0.36, "tq": 1550.0, "idle": 560.0, "red": 2800.0, "gears": [5.4, 3.2, 2.0, 1.4, 1.05], "fin": 4.3, "cyl": 6, "irr": 0.4, "diesel": true, "grip": 0.95, "mudGrip": 0.95, "armor": 1.25, "steer": 0.6, "cd": 0.95, "hcg": 1.45},
	"cy": {"name": "Panthère", "cat": "suv", "col": 0x8f979d, "desc": "SUV coupé sportif · rapide et lourd", "shape": "suv", "mass": 2250.0, "L": 4.942, "W": 1.995, "H": 0.94, "cabH": 0.466, "ride": 0.23, "wr": 0.377, "ww": 0.3, "rk": 0.74, "wb": 2.895, "cgF": 0.5, "drive": "awd", "tq": 800.0, "idle": 750.0, "red": 6200.0, "gears": [3.3, 2.1, 1.5, 1.12, 0.9], "fin": 4.0, "cyl": 8, "irr": 0.4, "grip": 1.06, "mudGrip": 0.95, "armor": 1.27, "steer": 0.72, "cd": 0.5, "hcg": 0.833},
	"rv": {"name": "Savane", "cat": "suv", "col": 0xf4c80a, "desc": "SUV super-sportif · face en Y", "shape": "suv", "mass": 1750.0, "L": 5.112, "W": 2.016, "H": 1.02, "cabH": 0.408, "ride": 0.21, "wr": 0.393, "ww": 0.3, "rk": 0.775, "wb": 3.003, "cgF": 0.5018, "drive": "awd", "tq": 560.0, "idle": 800.0, "red": 6200.0, "gears": [3.4, 2.1, 1.45, 1.05, 0.85], "fin": 4.2, "cyl": 4, "irr": 0.3, "grip": 1.0, "mudGrip": 1.0, "armor": 1.34, "steer": 0.74, "cd": 0.46, "hcg": 0.866},
	"tg": {"name": "Éclaireur", "cat": "suv", "col": 0x8d8468, "desc": "SUV familial 7 places · calandre chromée", "shape": "suv", "mass": 1650.0, "L": 4.758, "W": 1.864, "H": 0.91, "cabH": 0.465, "ride": 0.28, "wr": 0.359, "ww": 0.235, "rk": 0.71, "wb": 2.791, "cgF": 0.4798, "drive": "fwd", "tq": 520.0, "idle": 800.0, "red": 6400.0, "gears": [3.4, 2.1, 1.45, 1.1, 0.9], "fin": 4.2, "cyl": 4, "irr": 0.3, "grip": 1.02, "mudGrip": 0.9, "armor": 1.26, "steer": 0.76, "cd": 0.44, "hcg": 0.822},
	"x3": {"name": "Rapace", "cat": "suv", "col": 0x1b4a86, "desc": "Grand SUV sportif · double calandre haute", "shape": "suv", "mass": 1900.0, "L": 4.938, "W": 2.015, "H": 0.9, "cabH": 0.548, "ride": 0.3, "wr": 0.3765, "ww": 0.285, "rk": 0.73, "wb": 2.972, "cgF": 0.465, "drive": "rwd", "tq": 680.0, "idle": 750.0, "red": 6800.0, "gears": [3.3, 2.2, 1.6, 1.25, 1.0, 0.82], "fin": 3.9, "cyl": 6, "irr": 0.3, "grip": 1.08, "mudGrip": 0.85, "armor": 1.25, "steer": 0.78, "cd": 0.45, "hcg": 0.857},
	"rr": {"name": "Duchesse", "cat": "suv", "col": 0x26352b, "desc": "Grand SUV de luxe · onctueux", "shape": "suv", "mass": 2050.0, "L": 5.052, "W": 2.0, "H": 0.959, "cabH": 0.601, "ride": 0.3, "wr": 0.408, "ww": 0.285, "rk": 0.765, "wb": 2.997, "cgF": 0.4368, "drive": "awd", "tq": 720.0, "idle": 700.0, "red": 4800.0, "gears": [3.6, 2.2, 1.5, 1.1, 0.85], "fin": 4.0, "cyl": 6, "irr": 0.35, "diesel": true, "grip": 1.0, "mudGrip": 1.05, "armor": 1.3, "steer": 0.72, "cd": 0.48, "hcg": 0.941},
	"dt": {"name": "Pionnier", "cat": "suv", "col": 0x70745c, "desc": "SUV compact · élargisseurs, feux en Y", "shape": "suv", "mass": 1400.0, "L": 4.343, "W": 1.813, "H": 0.852, "cabH": 0.466, "ride": 0.3, "wr": 0.358, "ww": 0.215, "rk": 0.64, "wb": 2.657, "cgF": 0.5053, "drive": "awd", "tq": 400.0, "idle": 800.0, "red": 5600.0, "gears": [3.6, 2.2, 1.5, 1.05, 0.85], "fin": 4.4, "cyl": 4, "irr": 0.4, "diesel": true, "grip": 0.98, "mudGrip": 1.08, "armor": 1.18, "steer": 0.76, "cd": 0.5, "hcg": 0.825},
	"mu": {"name": "Murmure", "cat": "car", "col": 0x9a1420, "desc": "Berline électrique liftback · silencieuse et fulgurante", "shape": "sedan", "xo": true, "mass": 2100.0, "L": 4.979, "W": 1.97, "H": 0.875, "cabH": 0.42, "ride": 0.15, "wr": 0.351, "ww": 0.245, "rk": 0.8333, "wb": 2.962, "cgF": 0.4884, "drive": "awd", "tq": 700.0, "idle": 700.0, "red": 7200.0, "gears": [3.2, 2.1, 1.5, 1.15, 0.92], "fin": 4.0, "cyl": 4, "irr": 0.08, "grip": 1.08, "mudGrip": 0.85, "armor": 1.2, "steer": 0.78, "cd": 0.3, "hcg": 0.64},
	"gt": {"name": "Dragon", "cat": "car", "col": 0xcb5f1c, "desc": "Coupé 4x4 biturbo · feux ronds, grande gueule en V", "shape": "coupe", "mass": 1750.0, "L": 4.71, "W": 1.895, "H": 0.805, "cabH": 0.4, "ride": 0.17, "wr": 0.352, "ww": 0.28, "rk": 0.774, "wb": 2.78, "cgF": 0.502, "drive": "awd", "tq": 700.0, "idle": 800.0, "red": 7000.0, "gears": [3.8, 2.3, 1.6, 1.25, 1.0, 0.8], "fin": 3.7, "cyl": 6, "irr": 0.15, "grip": 1.14, "mudGrip": 0.9, "armor": 1.12, "steer": 0.76, "cd": 0.26, "hcg": 0.6},
	"my": {"name": "Sillage", "cat": "suv", "col": 0xf1f2f2, "desc": "SUV électrique compact · nez fermé, grand hayon vitré", "shape": "suv", "xo": true, "mass": 2030.0, "L": 4.751, "W": 1.921, "H": 0.983, "cabH": 0.474, "ride": 0.167, "wr": 0.3744, "ww": 0.26, "rk": 0.777, "wb": 2.902, "cgF": 0.4861, "drive": "awd", "tq": 660.0, "idle": 700.0, "red": 7200.0, "gears": [3.2, 2.1, 1.5, 1.15, 0.92], "fin": 4.0, "cyl": 4, "irr": 0.08, "grip": 1.04, "mudGrip": 0.9, "armor": 1.25, "steer": 0.76, "cd": 0.34, "hcg": 0.76},
	"ra": {"name": "Marmotte", "cat": "suv", "col": 0x9da39b, "desc": "SUV compact · calandre hexagonale, feux arrière en Z", "shape": "suv", "mass": 1590.0, "L": 4.6, "W": 1.855, "H": 0.955, "cabH": 0.535, "ride": 0.195, "wr": 0.3706, "ww": 0.235, "rk": 0.7356, "wb": 2.69, "cgF": 0.4833, "drive": "awd", "tq": 480.0, "idle": 800.0, "red": 6400.0, "gears": [3.4, 2.1, 1.45, 1.1, 0.9], "fin": 4.2, "cyl": 4, "irr": 0.3, "grip": 1.0, "mudGrip": 1.0, "armor": 1.2, "steer": 0.76, "cd": 0.46, "hcg": 0.83},
	"cp": {"name": "Galet", "cat": "car", "col": 0xc3c8cc, "desc": "Coupé sportif compact · calandre à cadre unique, becquet rétractable", "shape": "coupe", "mass": 1260.0, "L": 4.178, "W": 1.842, "H": 0.805, "cabH": 0.382, "ride": 0.165, "wr": 0.3145, "ww": 0.245, "rk": 0.804, "wb": 2.468, "cgF": 0.5165, "drive": "fwd", "tq": 470.0, "idle": 900.0, "red": 6800.0, "gears": [3.4, 2.2, 1.6, 1.25, 1.0], "fin": 4.5, "cyl": 4, "irr": 0.16, "grip": 1.1, "mudGrip": 0.85, "armor": 1.2, "steer": 0.8, "cd": 0.31, "hcg": 0.69},
	"u2": {"name": "Le Bricoleur", "cat": "car", "desc": "Fourgonnette tôlée de 2001 · 2 places, portes battantes", "shape": "wagon", "mass": 1186.0, "L": 4.108, "W": 1.719, "H": 0.916, "cabH": 0.746, "ride": 0.14, "wr": 0.2916, "ww": 0.175, "rk": 0.67, "rim": "u2", "col": 0xe8e1ce, "wb": 2.69, "cgF": 0.53569, "drive": "fwd", "tq": 420.0, "idle": 800.0, "red": 4600.0, "gears": [3.455, 1.87, 1.148, 0.822, 0.66], "fin": 3.79, "cyl": 4, "irr": 0.3, "diesel": 1, "grip": 1.0, "mudGrip": 0.92, "armor": 1.05, "steer": 0.88, "cd": 0.66, "hcg": 0.7},
	"g1": {"name": "La Gouaille", "cat": "car", "col": 0xb81f24, "desc": "Compacte sportive de 1979 · 3 portes", "shape": "hatch", "mass": 810.0, "L": 3.815, "W": 1.63, "H": 0.742, "cabH": 0.503, "ride": 0.15, "wr": 0.2876, "ww": 0.175, "rk": 0.575, "wb": 2.4, "cgF": 0.521875, "drive": "fwd", "tq": 295.0, "idle": 900.0, "red": 6800.0, "gears": [3.45, 2.12, 1.44, 1.13, 0.91], "fin": 3.94, "cyl": 4, "irr": 0.22, "grip": 1.04, "mudGrip": 0.9, "armor": 1.0, "steer": 0.87, "cd": 0.42, "hcg": 0.64},
	"p9": {"name": "Échappée belle", "cat": "car", "col": 0x3f4246, "desc": "Compacte sportive de 1989 · 3 portes", "shape": "hatch", "mass": 880.0, "L": 3.705, "W": 1.589, "H": 0.657, "cabH": 0.537, "ride": 0.155, "wr": 0.29225, "ww": 0.185, "rk": 0.6518391787852865, "wb": 2.42, "cgF": 0.515495867768595, "drive": "fwd", "tq": 305.0, "idle": 900.0, "red": 6800.0, "gears": [3.25, 1.85, 1.28, 0.97, 0.76], "fin": 3.69, "cyl": 4, "irr": 0.22, "grip": 1.04, "mudGrip": 0.9, "armor": 1.0, "steer": 0.88, "cd": 0.34, "hcg": 0.64},
	"s5": {"name": "La Frondeuse", "cat": "car", "col": 0x2458a6, "desc": "Compacte à moteur central de 1983 · 3 portes", "shape": "hatch", "mass": 970.0, "L": 3.664, "W": 1.752, "H": 0.695, "cabH": 0.478, "ride": 0.15, "wr": 0.289, "ww": 0.205, "rk": 0.66, "wb": 2.43, "xo": true, "cgF": 0.47489711934156376, "drive": "rwd", "tq": 325.0, "idle": 950.0, "red": 6500.0, "gears": [3.36, 2.06, 1.38, 1.06, 0.87], "fin": 3.87, "cyl": 4, "irr": 0.2, "grip": 1.08, "mudGrip": 0.85, "armor": 1.0, "steer": 0.86, "cd": 0.38, "hcg": 0.64},
	"a6": {"name": "La Fulgurante", "cat": "car", "col": 0xf0f0ec, "desc": "Coupé à hayon de 1983 · 3 portes, conduite à droite", "shape": "hatch", "mass": 940.0, "L": 4.205, "W": 1.625, "H": 0.711, "cabH": 0.474, "ride": 0.15, "wr": 0.2946, "ww": 0.185, "rk": 0.5805, "rim": "a6", "xo": true, "rhd": true, "wb": 2.4, "cgF": 0.4752, "drive": "rwd", "tq": 305.0, "idle": 850.0, "red": 7500.0, "gears": [3.587, 2.022, 1.384, 1.0, 0.861], "fin": 4.3, "cyl": 4, "irr": 0.2, "grip": 1.05, "mudGrip": 0.87, "armor": 1.0, "steer": 0.87, "cd": 0.35, "hcg": 0.63},
	"o1": {"name": "La Féline", "cat": "car", "col": 0x0d4024, "desc": "Coupé grand tourisme de 1964 · long capot, conduite à droite", "shape": "coupe", "mass": 1225.0, "L": 4.453, "W": 1.657, "H": 0.675, "cabH": 0.407, "ride": 0.14, "ub": 0.2, "wr": 0.344, "ww": 0.168, "rk": 0.612, "rim": "o1", "rhd": true, "wb": 2.4384, "cgF": 0.46453, "drive": "rwd", "tq": 575.0, "idle": 700.0, "red": 6000.0, "gears": [3.377, 1.86, 1.283, 1.0], "fin": 3.31, "cyl": 6, "irr": 0.18, "grip": 1.05, "mudGrip": 0.8, "armor": 1.0, "steer": 0.72, "cd": 0.36, "hcg": 0.59},
	"e3": {"name": "La Bavaroise", "cat": "car", "col": 0xc41a1c, "desc": "Coupé sportif de 1988 · 2 portes", "shape": "coupe", "mass": 1200.0, "L": 4.345, "W": 1.68, "H": 0.726, "cabH": 0.494, "ride": 0.15, "wr": 0.303, "ww": 0.205, "rk": 0.63, "rim": "e3", "ub": 0.15, "xo": true, "wb": 2.562, "cgF": 0.452576, "drive": "rwd", "tq": 470.0, "idle": 900.0, "red": 7250.0, "gears": [3.72, 2.4, 1.77, 1.26, 1.0], "fin": 3.25, "cyl": 4, "irr": 0.18, "grip": 1.08, "mudGrip": 0.85, "armor": 1.1, "steer": 0.8, "cd": 0.33, "hcg": 0.65},
	"w2": {"name": "La Baronne", "cat": "car", "col": 0x1b2029, "desc": "Berline sportive de 1990 · 4 portes, grand aileron", "shape": "sedan", "mass": 1340.0, "L": 4.543, "W": 1.72, "H": 0.711, "cabH": 0.481, "ride": 0.15, "wr": 0.322, "ww": 0.245, "rk": 0.696, "rim": "w2", "ub": 0.15, "wb": 2.665, "cgF": 0.425, "drive": "rwd", "tq": 480.0, "idle": 900.0, "red": 7700.0, "gears": [4.08, 2.52, 1.77, 1.26, 1.0], "fin": 3.46, "cyl": 4, "irr": 0.18, "grip": 1.1, "mudGrip": 0.84, "armor": 1.15, "steer": 0.78, "cd": 0.31, "hcg": 0.64},
	"ec": {"name": "La Tornade", "cat": "car", "col": 0x1c3f73, "desc": "Compacte turbo de 1993 · 3 portes, transmission intégrale", "shape": "hatch", "mass": 1275.0, "L": 4.211, "W": 1.742, "H": 0.725, "cabH": 0.525, "ride": 0.15, "wr": 0.3045, "ww": 0.225, "rk": 0.668, "rim": "ec", "ub": 0.15, "wb": 2.551, "cgF": 0.490984, "drive": "awd", "drvn": "Intégrale", "tq": 596.0, "idle": 900.0, "red": 6700.0, "gears": [3.61, 2.08, 1.36, 1.0, 0.83], "fin": 3.62, "cyl": 4, "irr": 0.18, "grip": 1.1, "mudGrip": 0.9, "armor": 1.12, "steer": 0.82, "cd": 0.38, "hcg": 0.66},
	"u5": {"name": "Le Colosse", "cat": "car", "desc": "Grand fourgon tôlé de 2008 · toit surélevé, propulsion", "shape": "wagon", "mass": 2185.0, "L": 5.91, "W": 1.993, "H": 1.15, "cabH": 1.25, "ride": 0.3, "wr": 0.356, "ww": 0.235, "rk": 0.6, "rim": "u5", "col": 0x95989d, "wb": 3.665, "cgF": 0.466303, "drive": "rwd", "tq": 500.0, "idle": 800.0, "red": 4500.0, "gears": [4.9, 2.7, 1.65, 1.15, 0.87, 0.7], "fin": 3.92, "cyl": 4, "irr": 0.42, "diesel": true, "grip": 0.95, "mudGrip": 0.86, "armor": 1.15, "steer": 0.58, "cd": 0.89, "hcg": 0.9},
	"d1": {"name": "La Turinoise", "cat": "car", "desc": "Compacte intégrale turbo de 1992 · 5 portes", "shape": "hatch", "mass": 1300.0, "L": 3.898, "W": 1.767, "H": 0.74, "cabH": 0.465, "ride": 0.16, "wr": 0.293, "ww": 0.205, "rk": 0.675, "rim": "d1", "col": 0xe9ecef, "xo": true, "wb": 2.479, "cgF": 0.524, "drive": "awd", "drvn": "Intégrale", "tq": 572.0, "idle": 900.0, "red": 6500.0, "gears": [3.5, 2.18, 1.52, 1.16, 0.92], "fin": 3.11, "cyl": 4, "irr": 0.2, "grip": 1.08, "mudGrip": 0.95, "armor": 1.08, "steer": 0.84, "cd": 0.41, "hcg": 0.64},
	"u6": {"name": "Le Déménageur", "cat": "car", "desc": "Fourgon tôlé de 2009 · porte coulissante, traction avant", "shape": "wagon", "mass": 2000.0, "L": 5.413, "W": 2.05, "H": 0.96, "cabH": 1.244, "ride": 0.32, "wr": 0.341, "ww": 0.215, "rk": 0.5587, "rim": "u6", "wb": 3.45, "cgF": 0.49029, "drive": "fwd", "tq": 690.0, "idle": 750.0, "red": 4000.0, "gears": [3.67, 2.2, 1.47, 1.1, 0.87, 0.733], "fin": 4.867, "cyl": 4, "irr": 0.4, "diesel": true, "grip": 0.98, "mudGrip": 0.88, "armor": 1.16, "steer": 0.68, "cd": 0.72, "hcg": 1.02, "col": 0xefe7d2},
	"u1": {"name": "Le Facteur", "cat": "car", "desc": "Fourgonnette tôlée diesel de 2000 · portes arrière battantes", "shape": "wagon", "mass": 1060.0, "L": 4.035, "W": 1.672, "H": 0.8, "cabH": 0.815, "ride": 0.22, "wr": 0.2933, "ww": 0.165, "rk": 0.6495, "rim": "u1", "col": 0xf7c516, "xo": true, "wb": 2.605, "cgF": 0.5, "drive": "fwd", "tq": 340.0, "idle": 850.0, "red": 4800.0, "gears": [3.73, 2.05, 1.32, 0.97, 0.8], "fin": 4.6, "cyl": 4, "irr": 0.42, "diesel": true, "grip": 1.04, "mudGrip": 0.92, "armor": 1.0, "steer": 0.92, "cd": 0.55, "hcg": 0.74},
	"u7": {"name": "L'Américain", "cat": "car", "desc": "Fourgon américain de 1985 · V8 à couple, propulsion", "shape": "wagon", "mass": 1730.0, "L": 5.136, "W": 2.019, "H": 1.022, "cabH": 0.63, "ride": 0.35, "wr": 0.3593, "ww": 0.215, "rk": 0.6, "rim": "u7", "wb": 3.175, "cgF": 0.429, "drive": "rwd", "tq": 640.0, "idle": 600.0, "red": 4400.0, "gears": [2.52, 1.52, 1.0], "fin": 3.73, "cyl": 8, "irr": 0.5, "grip": 0.95, "mudGrip": 0.84, "armor": 1.1, "steer": 0.62, "cd": 0.72, "hcg": 0.81, "col": 0xe6dfc9, "band": [0.93, 1.163, 0x5e1322]},
	"u8": {"name": "Le Furieux", "cat": "car", "desc": "Fourgon de course de 1994 · V8 central, conduite à droite", "shape": "wagon", "mass": 890.0, "L": 4.6, "W": 1.88, "H": 0.87, "cabH": 0.7, "ride": 0.1, "wr": 0.31, "ww": 0.29, "rk": 0.575, "rim": "u8", "col": 0xeceef0, "xo": true, "rhd": true, "wb": 2.79, "ub": 0.2, "cgF": 0.4928, "drive": "rwd", "tq": 300.0, "idle": 1800.0, "red": 13000.0, "gears": [2.67, 1.9, 1.45, 1.18, 1.0], "fin": 5.86, "cyl": 8, "irr": 0.12, "grip": 1.1, "mudGrip": 0.45, "armor": 0.88, "steer": 0.74, "cd": 0.55, "hcg": 0.6},
	"u3": {"name": "Le Combi", "cat": "car", "desc": "Fourgon tôlé de 1988 · moteur arrière à plat", "shape": "wagon", "mass": 1395.0, "L": 4.57, "W": 1.845, "H": 0.964, "cabH": 0.659, "ride": 0.335, "wr": 0.325, "ww": 0.185, "rk": 0.585, "rim": "u3", "xo": true, "wb": 2.46, "cgF": 0.5397, "drive": "rwd", "tq": 320.0, "idle": 850.0, "red": 5400.0, "gears": [4.11, 2.33, 1.48, 1.02, 0.82], "fin": 4.57, "cyl": 4, "irr": 0.26, "grip": 0.98, "mudGrip": 0.94, "armor": 1.1, "steer": 0.74, "cd": 0.85, "hcg": 0.82, "col": 0xd5c09a},
	"u4": {"name": "Le Chantier", "cat": "car", "desc": "Fourgon tôlé de 2005 · portes battantes, coulissante à droite", "shape": "wagon", "mass": 1677.0, "L": 4.782, "W": 1.904, "H": 0.94, "cabH": 0.79, "ride": 0.21, "wr": 0.33, "ww": 0.195, "rk": 0.655, "rim": "u4", "col": 0xe8ebeb, "xo": true, "wb": 3.098, "cgF": 0.4971, "drive": "fwd", "tq": 740.0, "idle": 800.0, "red": 4500.0, "gears": [3.9, 2.4, 1.6, 1.2, 1.0, 0.86], "fin": 4.2, "cyl": 4, "irr": 0.38, "diesel": true, "grip": 1.0, "mudGrip": 0.92, "armor": 1.12, "steer": 0.72, "cd": 0.72, "hcg": 0.79},
}

## Transmission : couple perdu par % de dégâts arrière (r) et avant (f).
const DRV := {
	"rwd": {"n": "Propulsion", "r": 0.36, "f": 0.07},
	"fwd": {"n": "Traction", "r": 0.06, "f": 0.34},
	"awd": {"n": "4x4", "r": 0.17, "f": 0.17},
}

## Difficulté de l'IA : visée (g, l), acharnement sur le joueur (pl), gaz, puissance,
## dégâts reçus / infligés par le joueur, usage du frein à main (hb).
const DIFFS := {
	"easy": {"g": 0.7, "l": 0.45, "pl": 1.45, "thr": 0.8, "pw": 0.9, "take": 0.7, "deal": 1.2, "hb": 0.3},
	"medium": {"g": 1.0, "l": 1.0, "pl": 1.0, "thr": 1.0, "pw": 1.0, "take": 1.0, "deal": 1.0, "hb": 0.5},
	"hard": {"g": 1.18, "l": 1.3, "pl": 0.72, "thr": 1.0, "pw": 1.08, "take": 1.25, "deal": 0.9, "hb": 0.85},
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


## Transmission affichée : libellé propre au véhicule (« drvn » : d1, voiture de route à transmission intégrale),
## sinon 6x6 en tandem, sinon celui de DRV (drvName du jeu web).
static func drive_name(id: String) -> String:
	var t: Dictionary = REAL[id]
	if t.has("drvn"):
		return t["drvn"]
	return "6x6" if t["drive"] == "awd" and t.get("tandem", false) else String(DRV[t["drive"]]["n"])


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
