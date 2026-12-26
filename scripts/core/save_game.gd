class_name SaveGame
extends RefCounted
## Sauvegarde (étape 6) : profil du pilote, points, achats, victoires, réglages du garage
## et derniers choix du menu. Un seul fichier JSON dans le dossier utilisateur de Godot
## (user://sauvegarde.json ; sous Windows : %APPDATA%\Godot\app_userdata\Destruction Fury !,
## sous macOS : ~/Library/Application Support/Godot/app_userdata/Destruction Fury !).
## Tout est enregistré dès qu'une valeur change.

const PATH := "user://sauvegarde.json"

static var data := {}
static var _loaded := false


static func _defaults() -> Dictionary:
	return {
		"profile": {"name": "", "helmet": 0xff6a13, "motif": 1, "suit": 0x2f6fa8, "accent": 0xece6d8, "pts": 0, "owned": []},
		"wins": {},
		"cust": {},
		"prefs": {"mode": "classic", "arena": 0, "vehicle": "x4", "opponents": 7, "difficulty": "medium",
			"night": false, "weather": "auto", "sounds": true, "music": true, "mpbots": 4, "mpip": "", "cam": 0, "fps": false},
		"quality": Quality.preset(Quality.default_preset()),
	}


static func load_game() -> void:
	if _loaded:
		return
	_loaded = true
	data = _defaults()
	if not FileAccess.file_exists(PATH):
		return
	var txt := FileAccess.get_file_as_string(PATH)
	var d: Variant = JSON.parse_string(txt)
	if d is Dictionary:
		for k in data:
			if (d as Dictionary).get(k) is Dictionary:
				(data[k] as Dictionary).merge(d[k], true)
		# Sauvegarde d'avant le réglage « Pièces au sol » : la valeur du préréglage de ses matériaux.
		var q: Variant = (d as Dictionary).get("quality")
		if q is Dictionary and not (q as Dictionary).has("dl"):
			data["quality"]["dl"] = Quality.preset(int((q as Dictionary).get("mat", 1)))["dl"]
		# Sauvegarde d'avant le réglage « Finition » : de même.
		if q is Dictionary and not (q as Dictionary).has("fi"):
			data["quality"]["fi"] = Quality.preset(int((q as Dictionary).get("mat", 1)))["fi"]


static func save() -> void:
	var f := FileAccess.open(PATH, FileAccess.WRITE)
	if f:
		f.store_string(JSON.stringify(data, " "))


# ---------------------------------------------------------------- profil

static func profile() -> Dictionary:
	load_game()
	return data["profile"]


static func points() -> int:
	return int(profile()["pts"])


static func owns(id: String) -> bool:
	return (profile()["owned"] as Array).has(id)


## Achète un objet : retire les points et l'ajoute aux possessions. false si pas assez de points.
static func buy(id: String, price: int) -> bool:
	if owns(id) or points() < price:
		return false
	profile()["pts"] = points() - price
	(profile()["owned"] as Array).append(id)
	save()
	return true


static func add_points(n: int) -> void:
	profile()["pts"] = points() + n
	save()


static func wins(vehicle := "") -> int:
	load_game()
	var w: Dictionary = data["wins"]
	if vehicle != "":
		return int(w.get(vehicle, 0))
	var n := 0
	for k in w:
		n += int(w[k])
	return n


static func add_win(vehicle: String) -> void:
	load_game()
	data["wins"][vehicle] = wins(vehicle) + 1
	save()


# ---------------------------------------------------------------- réglages du garage

## Réglages du joueur pour un mode : couleur, décoration, numéro, équipements, skin.
## type_id : véhicule choisi ; s'il a une couleur d'origine (« col »), sa peinture est retenue à part (base_<id>).
static func cust(mode: String, type_id := "") -> Dictionary:
	load_game()
	var c: Dictionary = (Shop.DEFAULT[mode] as Dictionary).duplicate(true)
	var s: Variant = data["cust"].get(mode)
	if s is Dictionary:
		c.merge(s, true)
	for k in ["base", "t", "c2", "c3", "w", "num"]:
		if c.has(k):
			c[k] = int(c[k])
	var own := _own_color(type_id)
	if own >= 0:
		c["base"] = int(c.get("base_" + type_id, own))
	return c


## Couleur d'origine du véhicule, -1 s'il n'en a pas.
static func _own_color(type_id: String) -> int:
	return int((VehicleTypes.REAL.get(type_id, {}) as Dictionary).get("col", -1))


static func set_cust(mode: String, key: String, value: Variant, type_id := "") -> void:
	var c := cust(mode)
	c["base_" + type_id if key == "base" and _own_color(type_id) >= 0 else key] = value
	data["cust"][mode] = c
	save()


# ---------------------------------------------------------------- derniers choix du menu

static func pref(key: String) -> Variant:
	load_game()
	return data["prefs"][key]


static func set_pref(key: String, value: Variant) -> void:
	load_game()
	data["prefs"][key] = value
	save()
