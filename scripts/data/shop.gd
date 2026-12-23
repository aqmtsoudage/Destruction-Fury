class_name Shop
extends RefCounted
## Données du garage et de la boutique (étape 6), reprises du jeu web :
## couleurs de carrosserie, décorations, équipements à acheter, peintures premium, skins,
## couleurs de casque et points gagnés à chaque victoire.

## Couleurs de carrosserie gratuites, par mode (finition Vernie, Patinée en Fury : voir free_finish).
## Les dix dernières (six en Fury) sont celles de la refonte des peintures : écart CIEDE2000 d'au moins
## 12 avec toutes les autres couleurs du mode (tools/regression/paint_check.py palette).
const BODY := {
	"classic": [0xff6a13, 0xc2412d, 0xe0b12b, 0x2f6fa8, 0x1d4f9c, 0x3f7a3a, 0x15703d, 0x1f8f8a, 0x7b3fa0, 0x9c1e4a, 0xece6d8, 0x9a9a96, 0x1d1d1f,
		0xf0dc3c, 0x88bb3a, 0x3ba6e3, 0xe8907c, 0x5e1626, 0x563723, 0xc9ae80, 0x292944, 0x6e6b2c, 0xa690d4],
	"fury": [0xff6a13, 0x6e6a64, 0xa58a62, 0x26241f, 0x7a3420, 0x5b5e3a, 0xc2a878, 0x4f5d68, 0xcfc6ae, 0x3b2f27, 0x8a7a5a, 0x5a2a1a,
		0x356fa8, 0xd6b021, 0x264b40, 0x4a2a3e, 0x4f8a80, 0x8a5a6a],
	"nawak": [0xff2fa8, 0x39e61a, 0x00c8ff, 0xffe11a, 0xff6a13, 0xa64dff, 0x00e0b0, 0xff3b3b, 0xece6d8, 0x1d1d1f,
		0x2a4bff, 0xc8ff2a, 0xff8fd0, 0x7d06db, 0xfe9e33, 0xd8ffb0, 0xd2f2fb, 0xe8d0ff, 0x7a0030, 0x008080],
}
## Finitions de la peinture (FIN du jeu web) : métal, rugosité, vernis et rugosité du vernis, paillettes
## (force du bruit de normale, qualité High et plus), second ton (quantité et exposant de l'angle rasant,
## High et plus), faux reflets du rendu Compatibilité (force du reflet du vernis, rugosité du flou).
## La Vernie garde le métal, la rugosité et le vernis d'avant la refonte ; la Patinée est celle du mode Fury.
## Force des faux reflets calée sur les rendus Blender de référence (tools/regression/paint_check.py parite).
const VERNIE := 0
const PATINEE := 7
const FINISHES := [
	{"n": "Vernie", "m": 0.35, "r": 0.38, "c": 0.85, "cr": 0.12, "fl": 0.14, "s": 0.0, "e": 1.0, "es": 0.35, "eb": 0.38},
	{"n": "Métallisée", "m": 0.62, "r": 0.3, "c": 1.0, "cr": 0.07, "fl": 0.32, "s": 0.0, "e": 1.0, "es": 0.4, "eb": 0.14},
	{"n": "Nacrée", "m": 0.28, "r": 0.3, "c": 1.0, "cr": 0.07, "fl": 0.18, "s": 0.6, "e": 2.2, "es": 1.0, "eb": 0.18},
	{"n": "Candy", "m": 0.7, "r": 0.2, "c": 1.0, "cr": 0.04, "fl": 0.22, "s": 0.75, "e": 1.4, "es": 1.5, "eb": 0.2},
	{"n": "Satinée", "m": 0.18, "r": 0.56, "c": 0.3, "cr": 0.5, "fl": 0.0, "s": 0.0, "e": 1.0, "es": 0.19, "eb": 0.56},
	{"n": "Mate", "m": 0.04, "r": 0.86, "c": 0.0, "cr": 0.5, "fl": 0.0, "s": 0.0, "e": 1.0, "es": 0.0, "eb": 0.86},
	{"n": "Caméléon", "m": 0.55, "r": 0.24, "c": 1.0, "cr": 0.06, "fl": 0.26, "s": 1.0, "e": 1.0, "es": 1.25, "eb": 0.16},
	{"n": "Patinée", "m": 0.3, "r": 0.7, "c": 0.0, "cr": 0.12, "fl": 0.14, "s": 0.0, "e": 1.0, "es": 1.0, "eb": 0.7},
]
## Peintures premium (à acheter) : [couleur, nom, finition, second ton]. La couleur reste la clé d'achat
## (« col:<couleur> ») : unique par mode, jamais celle d'une couleur gratuite du même mode (sauf les deux
## néons d'origine, aussi gratuits en Nawak). Second ton : nacre et caméléon (teinte à l'angle rasant),
## candy (teinte profonde dans les creux du reflet) ; 0 sinon.
const PREMIUM := {
	"classic": [[0xd4a017, "Or", 1, 0], [0x39e61a, "Vert néon", 0, 0], [0x5b2a86, "Violet nacré", 2, 0x2a6ab0],
		[0x0b0b0d, "Noir profond", 0, 0], [0xff2fa8, "Rose fluo", 0, 0],
		[0x16307a, "Bleu nuit", 1, 0], [0x5a5e66, "Gris canon", 1, 0], [0xb06a4f, "Cuivre rosé", 1, 0],
		[0xf4f2ec, "Blanc nacré", 2, 0xe2c6d8], [0x8fc6e0, "Bleu glacier", 2, 0xcbb8ee],
		[0xa8001c, "Griotte", 3, 0x3a0010], [0x0f8f5a, "Vert sirop", 3, 0x02301c],
		[0x8a4a2a, "Sienne", 4, 0], [0x2a2a2c, "Noir mat", 5, 0],
		[0x14584a, "Scarabée", 6, 0x5a2a8a], [0xd2551e, "Crépuscule", 6, 0x6a1a8c]],
	"fury": [[0x8a8f96, "Acier brut", 1, 0], [0x3a4a22, "Kaki militaire", 5, 0], [0xb87333, "Cuivre", 1, 0], [0x6a0a0a, "Sang séché", 4, 0],
		[0x7a6338, "Bronze", 1, 0], [0x0e0d0c, "Noir de suie", 5, 0], [0xc42a10, "Incendie", 3, 0x3a0a04],
		[0x2c2c3a, "Vidange", 6, 0x2a6a5a], [0xa87a78, "Poussière", 2, 0x7a8aa8], [0x2a3a5a, "Salopette", 4, 0]],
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
	"u2": {"Vitesse": 0.52, "Couple": 0.52, "Poids": 0.21, "Blindage": 0.2, "Boue": 0.62},
	"g1": {"Vitesse": 0.69, "Couple": 0.48, "Poids": 0.12, "Blindage": 0.16, "Boue": 0.62},
	"p9": {"Vitesse": 0.72, "Couple": 0.5, "Poids": 0.14, "Blindage": 0.16, "Boue": 0.62},
	"s5": {"Vitesse": 0.74, "Couple": 0.53, "Poids": 0.16, "Blindage": 0.16, "Boue": 0.5},
	"a6": {"Vitesse": 0.72, "Couple": 0.5, "Poids": 0.15, "Blindage": 0.16, "Boue": 0.52},
	"e3": {"Vitesse": 0.8, "Couple": 0.64, "Poids": 0.22, "Blindage": 0.24, "Boue": 0.48},
	"w2": {"Vitesse": 0.82, "Couple": 0.65, "Poids": 0.28, "Blindage": 0.3, "Boue": 0.46},
	"ec": {"Vitesse": 0.86, "Couple": 0.72, "Poids": 0.25, "Blindage": 0.26, "Boue": 0.6},
	"d1": {"Vitesse": 0.79, "Couple": 0.68, "Poids": 0.25, "Blindage": 0.23, "Boue": 0.68},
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
	"u5": {"Vitesse": 0.45, "Couple": 0.52, "Poids": 0.62, "Blindage": 0.5, "Boue": 0.42},
	"rr": {"Vitesse": 0.6, "Couple": 0.72, "Poids": 0.62, "Blindage": 0.68, "Boue": 0.75},
	"dt": {"Vitesse": 0.5, "Couple": 0.4, "Poids": 0.38, "Blindage": 0.45, "Boue": 0.75},
	"mu": {"Vitesse": 0.85, "Couple": 0.75, "Poids": 0.6, "Blindage": 0.6, "Boue": 0.3},
	"gt": {"Vitesse": 0.92, "Couple": 0.75, "Poids": 0.55, "Blindage": 0.55, "Boue": 0.4},
	"my": {"Vitesse": 0.75, "Couple": 0.72, "Poids": 0.6, "Blindage": 0.62, "Boue": 0.4},
	"cp": {"Vitesse": 0.8, "Couple": 0.65, "Poids": 0.25, "Blindage": 0.3, "Boue": 0.45},
	"ji": {"Vitesse": 0.5, "Couple": 0.5, "Poids": 0.15, "Blindage": 0.3, "Boue": 0.95},
	"ra": {"Vitesse": 0.6, "Couple": 0.46, "Poids": 0.43, "Blindage": 0.5, "Boue": 0.62},
	"u6": {"Vitesse": 0.42, "Couple": 0.6, "Poids": 0.52, "Blindage": 0.5, "Boue": 0.4},
	"u1": {"Vitesse": 0.45, "Couple": 0.42, "Poids": 0.18, "Blindage": 0.16, "Boue": 0.62},
	"u7": {"Vitesse": 0.48, "Couple": 0.66, "Poids": 0.42, "Blindage": 0.42, "Boue": 0.35},
	"u8": {"Vitesse": 0.84, "Couple": 0.4, "Poids": 0.12, "Blindage": 0.1, "Boue": 0.14},
	"u3": {"Vitesse": 0.45, "Couple": 0.52, "Poids": 0.3, "Blindage": 0.26, "Boue": 0.62},
	"u4": {"Vitesse": 0.5, "Couple": 0.55, "Poids": 0.45, "Blindage": 0.5, "Boue": 0.5},
}
## Catalogue du menu (CATS du jeu web) : catégories, puis véhicules du plus léger au plus lourd (mass).
const CATS := [["car", "Voitures", ["ht", "rc", "cp", "sp", "gt", "mv", "sd", "mu"]], ["classic", "Classics", ["g1", "s5", "p9", "a6", "e3", "w2", "ec", "d1", "wg"]],
	["suv", "SUV", ["dt", "ra", "tg", "rv", "x3", "my", "rr", "cy"]], ["x4", "4x4", ["ji", "jp", "rd", "x4", "pk", "ml", "rm", "mk"]],
	["util", "Utilitaires", ["u8", "u1", "u2", "u3", "u4", "u6", "u5", "u7"]],
	["truck", "Camions", ["tw", "tr", "bs", "dp", "ct", "mx"]]]
## Arènes réservées ; les autres admettent tout. Un véhicule y est admis s'il est dans une des catégories du catalogue
## listées par ARENA_CATS (identifiants de CATS) ou s'il a une des transmissions listées par ARENA_DRIVES (champ drive de
## VehicleTypes). Pacific Fury : la catégorie 4x4 et toutes les transmissions intégrales (awd : 4x4, Intégrale, 6x6),
## quelle que soit la catégorie. Le mode de jeu ne compte pas.
const ARENA_CATS := {9: ["x4"]}
const ARENA_DRIVES := {9: ["awd"]}
const CAT_PLURAL := {"car": "voitures", "classic": "Classics", "suv": "SUV", "x4": "4x4", "util": "utilitaires", "truck": "camions"}
const DRIVE_PLURAL := {"awd": "transmissions intégrales", "rwd": "propulsions", "fwd": "tractions"}
const DRIVE_HINT := {"rwd": "arrière glissant, craint les chocs arrière", "fwd": "sous-vireuse, craint les chocs avant",
	"awd": "motricité, pertes réparties"}

## Catégorie du catalogue (identifiant de CATS) d'un véhicule ; "" s'il n'y figure pas.
static func cat_of(id: String) -> String:
	for c: Array in CATS:
		if (c[2] as Array).has(id):
			return c[0]
	return ""


## Vrai si l'arène est réservée (catégories ou transmissions).
static func arena_restricted(arena_kind: int) -> bool:
	return ARENA_CATS.has(arena_kind) or ARENA_DRIVES.has(arena_kind)


## Vrai si le véhicule est admis dans l'arène : par sa catégorie du catalogue ou par sa transmission.
static func allowed(arena_kind: int, id: String) -> bool:
	if not arena_restricted(arena_kind):
		return true
	if (ARENA_CATS.get(arena_kind, []) as Array).has(cat_of(id)):
		return true
	return VehicleTypes.TYPES.has(id) and (ARENA_DRIVES.get(arena_kind, []) as Array).has(VehicleTypes.TYPES[id]["drive"])


## Vrai si la catégorie du catalogue compte au moins un véhicule admis dans l'arène (son onglet reste ouvert).
static func cat_allowed(arena_kind: int, cat: String) -> bool:
	if not arena_restricted(arena_kind):
		return true
	for c: Array in CATS:
		if c[0] == cat:
			for id: String in c[2]:
				if allowed(arena_kind, id):
					return true
	return false


## Véhicules admis dans l'arène, dans l'ordre du catalogue.
static func allowed_ids(arena_kind: int) -> Array:
	var out: Array = []
	for c: Array in CATS:
		for id: String in c[2]:
			if allowed(arena_kind, id):
				out.append(id)
	return out


## Véhicule admis à proposer à la place de id : le premier admis de sa catégorie ; sinon le premier d'une catégorie
## propre à l'arène (un 4x4 dans Pacific Fury) ; sinon le premier admis du catalogue.
static func eligible(arena_kind: int, id: String) -> String:
	if allowed(arena_kind, id):
		return id
	var own := cat_of(id)
	var home: Array = ARENA_CATS.get(arena_kind, [])
	var best := ""
	for c: Array in CATS:
		for v: String in c[2]:
			if not allowed(arena_kind, v):
				continue
			if c[0] == own:
				return v
			if best == "" or (home.has(c[0]) and not home.has(cat_of(best))):
				best = v
	return best if best != "" else id


## « 4x4 et transmissions intégrales » : ce que l'arène admet, pour les messages ("" si tout est admis).
static func arena_cats_text(arena_kind: int) -> String:
	if not arena_restricted(arena_kind):
		return ""
	var names: Array = []
	for c: String in ARENA_CATS.get(arena_kind, []):
		names.append(CAT_PLURAL.get(c, c))
	for dr: String in ARENA_DRIVES.get(arena_kind, []):
		names.append(DRIVE_PLURAL.get(dr, dr))
	return " et ".join(names) if names.size() < 3 else ", ".join(names.slice(0, -1)) + " et " + str(names[-1])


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


## Peintures premium du mode (Nawak : celles de Classique, comme le jeu web).
static func premium(mode: String) -> Array:
	return PREMIUM["fury" if mode == "fury" else "classic"]


static func premium_name(mode: String, col: int) -> String:
	for p in premium(mode):
		if int(p[0]) == col:
			return p[1]
	return ""


## Finition par défaut d'une couleur gratuite (et des adversaires) : Vernie, Patinée en Fury.
static func free_finish(mode: String) -> int:
	return PATINEE if mode == "fury" else VERNIE


## Finition et second ton d'une couleur de carrosserie : ceux de la peinture premium de cette couleur,
## sinon la finition des couleurs gratuites du mode. Renvoie [finition, second ton].
static func finish(mode: String, col: int) -> Array:
	for p in premium(mode):
		if int(p[0]) == col:
			return [int(p[2]), int(p[3])]
	return [free_finish(mode), 0]


static func color(v: int) -> Color:
	return Color.hex((v << 8) | 0xff)
