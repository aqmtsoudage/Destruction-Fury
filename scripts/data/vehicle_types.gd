class_name VehicleTypes
## Valeurs de réglage reprises telles quelles du jeu web (reference/web/index.html, TYPES / DRV / DIFFS).
## Unités : masse en kg, longueurs en m, couple en N·m, régimes en tr/min.
## drive : rwd = propulsion, fwd = traction, awd = 4x4. cyl/diesel choisissent le son moteur.

const TYPES := {
	"rc": {"name": "Fusée", "cat": "car", "desc": "Coupé de course · nerveux", "shape": "coupe", "mass": 1180.0, "L": 4.55, "W": 1.9, "H": 0.54, "cabH": 0.48, "ride": 0.2, "wr": 0.34, "ww": 0.28, "wb": 2.72, "cgF": 0.48, "drive": "rwd", "tq": 520.0, "idle": 950.0, "red": 7800.0, "gears": [3.2, 2.1, 1.5, 1.15, 0.92], "fin": 5.0, "cyl": 4, "irr": 0.12, "grip": 1.12, "mudGrip": 0.8, "armor": 1.22, "steer": 0.72, "cd": 0.32, "hcg": 0.641},
	"sd": {"name": "Paquebot", "cat": "car", "desc": "Vieille berline V8 · lourde", "shape": "sedan", "mass": 1950.0, "L": 5.4, "W": 2.0, "H": 0.62, "cabH": 0.56, "ride": 0.28, "wr": 0.36, "ww": 0.3, "wb": 3.05, "cgF": 0.52, "drive": "rwd", "tq": 740.0, "idle": 650.0, "red": 5200.0, "gears": [2.9, 1.8, 1.25, 1.0], "fin": 3.9, "cyl": 8, "irr": 0.5, "grip": 1.0, "mudGrip": 0.85, "armor": 1.33, "steer": 0.7, "cd": 0.45, "hcg": 0.756},
	"ht": {"name": "Puce", "cat": "car", "desc": "Citadine de rallye · vive", "shape": "hatch", "mass": 1120.0, "L": 3.95, "W": 1.8, "H": 0.62, "cabH": 0.64, "ride": 0.26, "wr": 0.33, "ww": 0.27, "wb": 2.5, "cgF": 0.58, "drive": "fwd", "tq": 440.0, "idle": 900.0, "red": 7500.0, "gears": [3.4, 2.3, 1.7, 1.3, 1.05], "fin": 4.6, "cyl": 4, "irr": 0.18, "grip": 1.08, "mudGrip": 0.95, "armor": 1.18, "steer": 0.82, "cd": 0.38, "hcg": 0.745},
	"wg": {"name": "Familiale", "cat": "car", "desc": "Break suédois · increvable", "shape": "wagon", "mass": 1550.0, "L": 4.8, "W": 1.82, "H": 0.62, "cabH": 0.62, "ride": 0.28, "wr": 0.33, "ww": 0.28, "wb": 2.75, "cgF": 0.52, "drive": "rwd", "tq": 480.0, "idle": 800.0, "red": 6000.0, "gears": [3.3, 2.1, 1.45, 1.1, 0.9], "fin": 4.1, "cyl": 4, "irr": 0.3, "grip": 1.02, "mudGrip": 0.88, "armor": 1.3, "steer": 0.74, "cd": 0.4, "hcg": 0.73},
	"x4": {"name": "Brute", "cat": "x4", "desc": "SUV V8 · costaud", "shape": "suv", "mass": 2150.0, "L": 4.9, "W": 2.02, "H": 0.84, "cabH": 0.7, "ride": 0.42, "wr": 0.44, "ww": 0.34, "wb": 2.92, "cgF": 0.5, "drive": "awd", "tq": 760.0, "idle": 750.0, "red": 5400.0, "gears": [3.4, 2.1, 1.45, 1.05], "fin": 4.1, "cyl": 8, "irr": 0.55, "grip": 1.0, "mudGrip": 1.05, "armor": 1.29, "steer": 0.72, "cd": 0.55, "hcg": 1.0825},
	"jp": {"name": "Rocheuse", "cat": "x4", "desc": "Tout-terrain court · agile", "shape": "jeep", "mass": 1600.0, "L": 3.95, "W": 1.88, "H": 0.7, "cabH": 0.8, "ride": 0.48, "wr": 0.43, "ww": 0.34, "wb": 2.4, "cgF": 0.5, "drive": "awd", "tq": 580.0, "idle": 800.0, "red": 5600.0, "gears": [3.6, 2.2, 1.5, 1.08], "fin": 4.3, "cyl": 6, "irr": 0.4, "grip": 1.0, "mudGrip": 1.12, "armor": 1.13, "steer": 0.84, "cd": 0.6, "hcg": 1.073},
	"rd": {"name": "Baroudeur", "cat": "x4", "desc": "Raid 4x4 diesel · tôle épaisse", "shape": "raid", "mass": 2050.0, "L": 4.6, "W": 1.9, "H": 0.76, "cabH": 0.86, "ride": 0.5, "wr": 0.44, "ww": 0.32, "wb": 2.8, "cgF": 0.5, "drive": "awd", "tq": 640.0, "idle": 750.0, "red": 4800.0, "gears": [3.8, 2.2, 1.45, 1.05], "fin": 4.4, "cyl": 6, "irr": 0.45, "diesel": true, "grip": 1.0, "mudGrip": 1.1, "armor": 1.3, "steer": 0.72, "cd": 0.62, "hcg": 1.08},
	"pk": {"name": "Bouseux", "cat": "x4", "desc": "Pick-up V8 · benne arrière", "shape": "pickup", "mass": 2350.0, "L": 5.6, "W": 2.18, "H": 0.84, "cabH": 0.72, "ride": 0.44, "wr": 0.46, "ww": 0.36, "wb": 3.4, "cgF": 0.5, "drive": "awd", "tq": 820.0, "idle": 700.0, "red": 5000.0, "gears": [3.5, 2.1, 1.4, 1.0], "fin": 4.1, "cyl": 8, "irr": 0.6, "grip": 0.98, "mudGrip": 1.02, "armor": 1.34, "steer": 0.7, "cd": 0.6, "hcg": 1.066},
	"tr": {"name": "Mastodonte", "cat": "truck", "desc": "Fourgon diesel · 6 roues", "shape": "box", "mass": 3600.0, "L": 6.8, "W": 2.4, "H": 1.0, "cabH": 1.0, "ride": 0.66, "wr": 0.54, "ww": 0.38, "wb": 4.0, "cgF": 0.46, "drive": "rwd", "tandem": true, "tq": 1300.0, "idle": 600.0, "red": 3000.0, "gears": [5.0, 3.0, 1.9, 1.3, 1.05], "fin": 4.1, "cyl": 6, "irr": 0.3, "diesel": true, "grip": 0.96, "mudGrip": 0.92, "armor": 1.14, "steer": 0.64, "cd": 0.85, "hcg": 1.2975},
	"dp": {"name": "Benne", "cat": "truck", "desc": "Camion-benne · massif", "shape": "dump", "mass": 4000.0, "L": 7.2, "W": 2.45, "H": 0.98, "cabH": 1.02, "ride": 0.72, "wr": 0.58, "ww": 0.42, "wb": 4.2, "cgF": 0.5, "drive": "awd", "tandem": true, "tq": 1550.0, "idle": 550.0, "red": 2800.0, "gears": [5.5, 3.2, 2.0, 1.4], "fin": 4.3, "cyl": 6, "irr": 0.38, "diesel": true, "grip": 0.96, "mudGrip": 1.0, "armor": 1.2, "steer": 0.6, "cd": 0.95, "hcg": 1.33},
	"tw": {"name": "Dépanneuse", "cat": "truck", "desc": "Camion de remorquage · grue", "shape": "tow", "mass": 3500.0, "L": 6.6, "W": 2.4, "H": 1.0, "cabH": 1.0, "ride": 0.7, "wr": 0.52, "ww": 0.38, "wb": 3.9, "cgF": 0.47, "drive": "rwd", "tq": 1250.0, "idle": 600.0, "red": 3000.0, "gears": [5.0, 3.0, 1.9, 1.3, 1.05], "fin": 4.1, "cyl": 6, "irr": 0.3, "diesel": true, "grip": 0.96, "mudGrip": 0.9, "armor": 1.16, "steer": 0.66, "cd": 0.85, "hcg": 1.28},
	"bs": {"name": "Bahut", "cat": "truck", "desc": "Vieil autocar · long et lourd", "shape": "bus", "mass": 3800.0, "L": 8.4, "W": 2.45, "H": 1.15, "cabH": 1.1, "ride": 0.42, "wr": 0.5, "ww": 0.34, "wb": 4.9, "cgF": 0.5, "drive": "rwd", "tq": 1350.0, "idle": 600.0, "red": 2900.0, "gears": [5.0, 3.0, 1.9, 1.3, 1.05], "fin": 4.2, "cyl": 6, "irr": 0.32, "diesel": true, "grip": 0.94, "mudGrip": 0.85, "armor": 1.06, "steer": 0.68, "cd": 1.0, "hcg": 1.16},
	"mv": {"name": "Tribu", "cat": "car", "desc": "Monospace familial · haut et lourd", "shape": "wagon", "mass": 1750.0, "L": 4.75, "W": 1.86, "H": 0.66, "cabH": 0.78, "ride": 0.3, "wr": 0.33, "ww": 0.28, "wb": 2.9, "cgF": 0.55, "drive": "fwd", "tq": 520.0, "idle": 800.0, "red": 6200.0, "gears": [3.3, 2.1, 1.45, 1.1, 0.9], "fin": 4.2, "cyl": 6, "irr": 0.3, "grip": 1.0, "mudGrip": 0.9, "armor": 1.28, "steer": 0.74, "cd": 0.42, "hcg": 0.82},
	"ml": {"name": "Bunker", "cat": "x4", "desc": "Utilitaire militaire · large et blindé", "shape": "suv", "mass": 2600.0, "L": 4.85, "W": 2.2, "H": 0.86, "cabH": 0.5, "ride": 0.5, "wr": 0.47, "ww": 0.38, "wb": 3.3, "cgF": 0.5, "drive": "awd", "tq": 900.0, "idle": 700.0, "red": 4200.0, "gears": [3.9, 2.3, 1.5, 1.05], "fin": 4.3, "cyl": 8, "irr": 0.6, "diesel": true, "grip": 1.0, "mudGrip": 1.15, "armor": 1.42, "steer": 0.68, "cd": 0.7, "hcg": 1.05},
	"ct": {"name": "Citerne", "cat": "truck", "desc": "Camion-citerne · 6 roues, lourd", "shape": "box", "mass": 4200.0, "L": 7.0, "W": 2.45, "H": 1.0, "cabH": 1.0, "ride": 0.68, "wr": 0.54, "ww": 0.38, "wb": 4.1, "cgF": 0.47, "drive": "rwd", "tandem": true, "tq": 1450.0, "idle": 580.0, "red": 2900.0, "gears": [5.2, 3.1, 1.95, 1.35, 1.05], "fin": 4.2, "cyl": 6, "irr": 0.35, "diesel": true, "grip": 0.95, "mudGrip": 0.9, "armor": 1.18, "steer": 0.62, "cd": 0.9, "hcg": 1.38},
	"sp": {"name": "Comète", "cat": "car", "desc": "Supercar V8 · basse et furieuse", "shape": "coupe", "mass": 1380.0, "L": 4.45, "W": 1.95, "H": 0.5, "cabH": 0.48, "ride": 0.17, "wr": 0.33, "ww": 0.3, "wb": 2.6, "cgF": 0.42, "drive": "rwd", "tq": 720.0, "idle": 950.0, "red": 8500.0, "gears": [3.1, 2.1, 1.6, 1.25, 1.0, 0.82], "fin": 3.7, "cyl": 8, "irr": 0.2, "grip": 1.12, "mudGrip": 0.7, "armor": 0.9, "steer": 0.86, "cd": 0.3, "hcg": 0.5},
	"mk": {"name": "Titan", "cat": "x4", "desc": "Monster truck · roues géantes", "shape": "pickup", "mass": 3400.0, "L": 4.9, "W": 2.6, "H": 0.8, "cabH": 0.62, "ride": 1.05, "wr": 0.82, "ww": 0.62, "wb": 3.1, "cgF": 0.5, "drive": "awd", "tq": 1300.0, "idle": 750.0, "red": 5600.0, "gears": [3.6, 2.2, 1.45, 1.05], "fin": 4.6, "cyl": 8, "irr": 0.45, "grip": 1.05, "mudGrip": 1.3, "armor": 1.3, "steer": 0.7, "cd": 0.8, "hcg": 1.55},
	"mx": {"name": "Toupie", "cat": "truck", "desc": "Bétonnière · 6 roues, toupie lourde", "shape": "dump", "mass": 4600.0, "L": 7.0, "W": 2.45, "H": 1.0, "cabH": 1.0, "ride": 0.68, "wr": 0.58, "ww": 0.42, "wb": 4.2, "cgF": 0.5, "drive": "rwd", "tandem": true, "tq": 1550.0, "idle": 560.0, "red": 2800.0, "gears": [5.4, 3.2, 2.0, 1.4, 1.05], "fin": 4.3, "cyl": 6, "irr": 0.4, "diesel": true, "grip": 0.95, "mudGrip": 0.95, "armor": 1.25, "steer": 0.6, "cd": 0.95, "hcg": 1.45},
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
