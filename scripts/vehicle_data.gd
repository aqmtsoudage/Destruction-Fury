extends RefCounted
## Lit les réglages des 12 véhicules depuis data/vehicles.json.
## Ce fichier contient les valeurs du jeu web, reprises telles quelles.

const PATH := "res://data/vehicles.json"

static var _cache: Dictionary = {}


static func _load() -> void:
	if not _cache.is_empty():
		return
	var text := FileAccess.get_file_as_string(PATH)
	var data: Dictionary = JSON.parse_string(text)
	_cache = data


## Réglages d'un véhicule par son identifiant (ex. "rc" pour la Fusée).
static func vehicle(id: String) -> Dictionary:
	_load()
	for v in _cache["vehicles"]:
		if v["id"] == id:
			return v
	push_error("Véhicule inconnu : %s" % id)
	return _cache["vehicles"][0]

