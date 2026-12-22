class_name Shop
extends RefCounted
## Données du garage et de la boutique (étape 6), reprises du jeu web :
## couleurs de carrosserie, décorations, équipements à acheter, peintures premium, skins,
## couleurs de casque et points gagnés à chaque victoire.

## Couleurs de carrosserie gratuites, par mode.
const BODY := {
	"classic": [0xff6a13, 0xc2412d, 0xe0b12b, 0x2f6fa8, 0x1d4f9c, 0x3f7a3a, 0x15703d, 0x1f8f8a, 0x7b3fa0, 0x9c1e4a, 0xece6d8, 0x9a9a96, 0x1d1d1f],
	"fury": [0xff6a13, 0x6e6a64, 0xa58a62, 0x26241f, 0x7a3420, 0x5b5e3a, 0xc2a878, 0x4f5d68, 0xcfc6ae, 0x3b2f27, 0x8a7a5a, 0x5a2a1a],
	"nawak": [0xff2fa8, 0x39e61a, 0x00c8ff, 0xffe11a, 0xff6a13, 0xa64dff, 0x00e0b0, 0xff3b3b, 0xece6d8, 0x1d1d1f],
}
## Peintures premium (à acheter) : [couleur, nom].
const PREMIUM := {
	"classic": [[0xd4a017, "Or"], [0x39e61a, "Vert néon"], [0x5b2a86, "Violet nacré"], [0x0b0b0d, "Noir profond"], [0xff2fa8, "Rose fluo"]],
	"fury": [[0x8a8f96, "Acier brut"], [0x3a4a22, "Kaki militaire"], [0xb87333, "Cuivre"], [0x6a0a0a, "Sang séché"]],
	"nawak": [[0xd4a017, "Or"], [0x39e61a, "Vert néon"], [0x5b2a86, "Violet nacré"], [0x0b0b0d, "Noir profond"], [0xff2fa8, "Rose fluo"]],
}
const PREMIUM_PRICE := 150
## Couleurs des décorations (bandes) et du liseré.
const DECO := [0x161412, 0xf3ead8, 0xf2c418, 0xb3261e, 0x1d4f9c, 0xff6a13, 0x15703d, 0x9a9a96]
## Décorations : [numéro, nom]. En Fury : peinture de guerre.
const LIVERIES := {
	"classic": [[0, "Unie"], [1, "Double bande"], [2, "Bande centrale"], [3, "Bande latérale"], [4, "Deux tons"], [5, "Damier"]],
	"fury": [[0, "Rouille seule"], [1, "Bande de guerre"], [2, "Griffures"]],
	"nawak": [[0, "Unie"], [1, "Double bande"], [2, "Bande centrale"], [3, "Bande latérale"], [4, "Deux tons"], [5, "Damier"]],
}
## Équipements à acheter : id, nom, prix.
const ITEMS := {
	"classic": [{"id": "spoiler", "n": "Aileron", "p": 300}, {"id": "scoop", "n": "Prise d'air capot", "p": 200},
		{"id": "skirts", "n": "Jupes latérales", "p": 250}, {"id": "splitter", "n": "Lame avant", "p": 180},
		{"id": "lightbar", "n": "Rampe de phares", "p": 350}, {"id": "goldrims", "n": "Jantes dorées", "p": 280},
		{"id": "pipes", "n": "Échappements chromés", "p": 150}],
	"fury": [{"id": "studs", "n": "Clous sur les pneus", "p": 300}, {"id": "roofspikes", "n": "Crête de pointes", "p": 250},
		{"id": "plates", "n": "Plaques de blindage", "p": 400}, {"id": "skull", "n": "Crâne de capot", "p": 220},
		{"id": "blueflame", "n": "Flammes bleues", "p": 350}],
}
## Réglages de départ de chaque mode.
const DEFAULT := {
	"classic": {"base": 0xff6a13, "t": 1, "c2": 0x161412, "c3": 0xf3ead8, "num": 1, "kit": [], "sk": ""},
	"fury": {"base": 0xff6a13, "w": 2, "c2": 0x141210, "num": 1, "kit": [], "sk": ""},
	"nawak": {"base": 0xff2fa8, "t": 5, "c2": 0x1d1d1f, "c3": 0xffe11a, "num": 1, "kit": [], "sk": ""},
}
## Couleurs de casque du pilote.
const HELMETS := [0xff6a13, 0xc2412d, 0xe0b12b, 0x2f6fa8, 0x3f7a3a, 0x7b3fa0, 0xece6d8, 0x1d1d1f]
## Points gagnés par victoire (selon la difficulté), plus 50 par voiture détruite.
const WIN_POINTS := {"easy": 150, "medium": 300, "hard": 500}
const KILL_POINTS := 50

## Notes des véhicules sur l'écran Jouer et leur fiche (0 à 1).
const STATS := {
	"x4": {"Vitesse": 0.6, "Couple": 0.75, "Poids": 0.55, "Blindage": 0.65, "Boue": 0.9},
	"jp": {"Vitesse": 0.55, "Couple": 0.7, "Poids": 0.4, "Blindage": 0.5, "Boue": 1.0},
	"rd": {"Vitesse": 0.45, "Couple": 0.75, "Poids": 0.55, "Blindage": 0.7, "Boue": 0.95},
	"pk": {"Vitesse": 0.55, "Couple": 0.8, "Poids": 0.6, "Blindage": 0.7, "Boue": 0.85},
	"rc": {"Vitesse": 1.0, "Couple": 0.6, "Poids": 0.2, "Blindage": 0.3, "Boue": 0.35},
	"sd": {"Vitesse": 0.75, "Couple": 0.65, "Poids": 0.5, "Blindage": 0.7, "Boue": 0.45},
	"g1": {"Vitesse": 0.69, "Couple": 0.48, "Poids": 0.12, "Blindage": 0.16, "Boue": 0.62},
	"p9": {"Vitesse": 0.72, "Couple": 0.5, "Poids": 0.14, "Blindage": 0.16, "Boue": 0.62},
	"s5": {"Vitesse": 0.74, "Couple": 0.53, "Poids": 0.16, "Blindage": 0.16, "Boue": 0.5},
	"ht": {"Vitesse": 0.8, "Couple": 0.7, "Poids": 0.2, "Blindage": 0.25, "Boue": 0.7},
	"wg": {"Vitesse": 0.65, "Couple": 0.55, "Poids": 0.4, "Blindage": 0.6, "Boue": 0.5},
	"tr": {"Vitesse": 0.4, "Couple": 0.65, "Poids": 0.75, "Blindage": 0.8, "Boue": 0.6},
	"dp": {"Vitesse": 0.3, "Couple": 0.7, "Poids": 0.85, "Blindage": 0.9, "Boue": 0.8},
	"tw": {"Vitesse": 0.42, "Couple": 0.65, "Poids": 0.72, "Blindage": 0.78, "Boue": 0.55},
	"bs": {"Vitesse": 0.4, "Couple": 0.65, "Poids": 0.8, "Blindage": 0.7, "Boue": 0.45},
	"mv": {"Vitesse": 0.6, "Couple": 0.5, "Poids": 0.5, "Blindage": 0.55, "Boue": 0.45},
	"ml": {"Vitesse": 0.45, "Couple": 0.85, "Poids": 0.7, "Blindage": 0.9, "Boue": 1.0},
	"ct": {"Vitesse": 0.32, "Couple": 0.72, "Poids": 0.9, "Blindage": 0.82, "Boue": 0.6},
	"sp": {"Vitesse": 1.0, "Couple": 0.7, "Poids": 0.3, "Blindage": 0.3, "Boue": 0.25},
	"mk": {"Vitesse": 0.55, "Couple": 1.0, "Poids": 0.8, "Blindage": 0.75, "Boue": 1.0},
	"rm": {"Vitesse": 0.5, "Couple": 0.9, "Poids": 0.75, "Blindage": 0.8, "Boue": 0.85},
	"mx": {"Vitesse": 0.28, "Couple": 0.78, "Poids": 1.0, "Blindage": 0.88, "Boue": 0.62},
	"cy": {"Vitesse": 0.85, "Couple": 0.8, "Poids": 0.65, "Blindage": 0.6, "Boue": 0.5},
	"rv": {"Vitesse": 0.6, "Couple": 0.55, "Poids": 0.5, "Blindage": 0.65, "Boue": 0.7},
	"tg": {"Vitesse": 0.62, "Couple": 0.5, "Poids": 0.45, "Blindage": 0.55, "Boue": 0.5},
	"x3": {"Vitesse": 0.8, "Couple": 0.65, "Poids": 0.55, "Blindage": 0.55, "Boue": 0.4},
	"rr": {"Vitesse": 0.6, "Couple": 0.72, "Poids": 0.62, "Blindage": 0.68, "Boue": 0.75},
	"dt": {"Vitesse": 0.5, "Couple": 0.4, "Poids": 0.38, "Blindage": 0.45, "Boue": 0.75},
	"mu": {"Vitesse": 0.85, "Couple": 0.75, "Poids": 0.6, "Blindage": 0.6, "Boue": 0.3},
	"gt": {"Vitesse": 0.92, "Couple": 0.75, "Poids": 0.55, "Blindage": 0.55, "Boue": 0.4},
	"my": {"Vitesse": 0.75, "Couple": 0.72, "Poids": 0.6, "Blindage": 0.62, "Boue": 0.4},
	"cp": {"Vitesse": 0.8, "Couple": 0.65, "Poids": 0.25, "Blindage": 0.3, "Boue": 0.45},
	"ji": {"Vitesse": 0.5, "Couple": 0.5, "Poids": 0.15, "Blindage": 0.3, "Boue": 0.95},
	"ra": {"Vitesse": 0.6, "Couple": 0.46, "Poids": 0.43, "Blindage": 0.5, "Boue": 0.62},
}
## Catalogue du menu (CATS du jeu web) : catégories, puis véhicules du plus léger au plus lourd (mass).
const CATS := [["car", "Voitures", ["ht", "rc", "cp", "sp", "gt", "mv", "sd", "mu"]], ["classic", "Classics", ["g1", "s5", "p9", "wg"]],
	["suv", "SUV", ["dt", "ra", "tg", "rv", "x3", "my", "rr", "cy"]], ["x4", "4x4", ["ji", "jp", "rd", "x4", "pk", "ml", "rm", "mk"]],
	["truck", "Camions", ["tw", "tr", "bs", "dp", "ct", "mx"]]]
const DRIVE_HINT := {"rwd": "arrière glissant, craint les chocs arrière", "fwd": "sous-vireuse, craint les chocs avant",
	"awd": "motricité, pertes réparties"}

## Skins (modes Classique et Nawak) : dessin sur les flancs, couleur de base, rampe de gyrophares.
## Le dessin est décrit par une liste d'opérations, lues par LiveryArt :
##   ["band", bas, haut, couleur]   ["text", texte, u, v, taille, couleur]
##   ["checker", bas, haut, c1, c2] ["box", u, v, largeur, hauteur, couleur]
##   ["hazard", bas, haut]  ["camo"]  ["dots"]  ["flames"]  ["cab_text", texte, v, taille, couleur]
## (u : 0 à 1 le long de la voiture, v : 0 à 1 du bas au haut de la caisse.)
const SKINS := [
	{"id": "police", "n": "Police", "p": 400, "base": 0xf4f4f2, "bar": "blue", "d": [
		["band", 0.36, 0.62, "1f3c8f"], ["band", 0.62, 0.67, "d81e2a"], ["band", 0.31, 0.36, "cfd6e6"], ["text", "POLICE", 0.5, 0.49, 0.19, "ffffff"]]},
	{"id": "gend", "n": "Gendarmerie", "p": 400, "base": 0x22356b, "bar": "blue", "d": [
		["band", 0.38, 0.42, "ffffff"], ["band", 0.42, 0.47, "5d8fd6"], ["text", "GENDARMERIE", 0.5, 0.62, 0.13, "ffffff"]]},
	{"id": "ambu", "n": "Ambulance", "p": 450, "base": 0xf4f4f2, "bar": "blue", "d": [
		["checker", 0.3, 0.56, "1f5bd0", "f4f4f2"], ["band", 0.56, 0.6, "1f5bd0"], ["text", "AMBULANCE", 0.5, 0.75, 0.14, "c81e1e"]]},
	{"id": "fire", "n": "Pompiers", "p": 450, "base": 0xc8102e, "bar": "blue", "d": [
		["band", 0.24, 0.3, "f4f4f2"], ["band", 0.3, 0.35, "f6d70f"], ["text", "POMPIERS", 0.5, 0.57, 0.2, "ffffff"], ["text", "18", 0.86, 0.84, 0.14, "ffffff"]]},
	{"id": "trash", "n": "Éboueur", "p": 350, "base": 0xeeeeea, "bar": "orange", "d": [
		["band", 0.0, 0.32, "2a8a3e"], ["band", 0.32, 0.37, "ff7a00"], ["text", "PROPRETÉ", 0.5, 0.6, 0.17, "2a8a3e"], ["text", "VILLE DE DERBY", 0.5, 0.17, 0.09, "ffffff"]]},
	{"id": "taxi", "n": "Taxi", "p": 300, "base": 0xf2c418, "d": [
		["checker", 0.64, 0.74, "141414", "f4f4f2"], ["text", "TAXI", 0.5, 0.42, 0.2, "141414"]]},
	{"id": "tow", "n": "Dépannage", "p": 350, "base": 0xf7b500, "bar": "orange", "d": [
		["hazard", 0.0, 0.26], ["text", "DÉPANNAGE 24/24", 0.5, 0.56, 0.14, "141414"]]},
	{"id": "vigil", "n": "Justicier", "p": 600, "base": 0x0e0f12, "d": [
		["band", 0.0, 0.3, "1d1f24"], ["band", 0.3, 0.315, "8f1010"], ["band", 0.7, 0.71, "8f1010"]]},
	{"id": "cop70", "n": "Flic 70s", "p": 500, "base": 0xb3261e, "d": [
		["band", 0.56, 0.7, "f4f1ea"], ["band", 0.72, 0.76, "f4f1ea"]]},
	{"id": "army", "n": "Militaire", "p": 450, "base": 0x4f5530, "d": [
		["camo"], ["text", "DERBY-ARMÉE", 0.5, 0.55, 0.11, "1c1f12"]]},
	{"id": "rally", "n": "Rallye", "p": 300, "base": 0x1d4f9c, "d": [
		["band", 0.12, 0.2, "f4f4f2"], ["box", 0.42, 0.36, 0.2, 0.42, "f4f4f2"], ["text", "PNEUS GÉGÉ", 0.24, 0.74, 0.09, "ffd21a"],
		["text", "CASSE AUTO DU PONT", 0.74, 0.28, 0.07, "ffffff"], ["text", "FRITERIE MOMO", 0.72, 0.74, 0.08, "ffffff"]]},
	{"id": "ice", "n": "Glacier", "p": 350, "base": 0xf7c6d9, "d": [
		["band", 0.12, 0.2, "7cc8e8"], ["band", 0.2, 0.27, "ffffff"], ["band", 0.27, 0.34, "f28cb1"], ["text", "GLACES", 0.5, 0.6, 0.2, "d6336c"], ["dots"]]},
	{"id": "pizza", "n": "Pizza express", "p": 300, "base": 0xf3ead8, "d": [
		["band", 0.24, 0.3, "1f8f3a"], ["band", 0.3, 0.36, "f4f4f2"], ["band", 0.36, 0.42, "c8102e"], ["text", "PIZZA EXPRESS", 0.5, 0.62, 0.14, "c8102e"]]},
	{"id": "flames", "n": "Hot rod", "p": 400, "base": 0x111111, "dir": true, "d": [["flames"]]},
	{"id": "mixer", "n": "Toupie béton", "p": 500, "base": 0xf2f2ee, "cat": "truck", "bar": "orange", "d": [
		["band", 0.0, 0.2, "ff7a00"], ["band", 0.2, 0.25, "5a5f66"], ["cab_text", "BÉTON", 0.55, 0.2, "ff7a00"]]},
]


static func skin(id: String) -> Dictionary:
	for s in SKINS:
		if s["id"] == id:
			return s
	return {}


static func item(mode: String, id: String) -> Dictionary:
	for it in ITEMS["fury" if mode == "fury" else "classic"]:
		if it["id"] == id:
			return it
	return {}


static func premium_name(mode: String, col: int) -> String:
	for p in PREMIUM[mode]:
		if int(p[0]) == col:
			return p[1]
	return ""


static func color(v: int) -> Color:
	return Color.hex((v << 8) | 0xff)
