extends SceneTree
## Pilote (scripts/vehicle/car_pilot.gd) : mêmes contrôles que pilote_web.js, sur tous les véhicules.
## godot --headless --path . --script tools/regression/pilote.gd -- [q=1] [ids=ht,u7] [part=1/3 : un tiers des véhicules]
## Tenues tirées du nom (mêmes valeurs que le web), tenue reçue invalide corrigée, ancien pilote retiré partout, casque posé
## sur le col et dans la cabine, une pièce de tissu et une de casque, cachées en vue cockpit ; vitre opaque : couleurs
## envoyées au shader. Un maillage de pilote doit disparaître avec sa voiture. Code de sortie 1 au premier écart.

## Nom -> rang du casque, motif, rang de la combinaison, rang des détails (Shop.HELMETS).
const LOOKS := {"": [3, 0, 0, 1], "Toi": [5, 4, 2, 1], "Pilote": [0, 5, 1, 7], "Gégé la Tôle": [7, 0, 1, 4],
	"BIG JOE": [4, 1, 6, 1], "Zoé 27": [7, 1, 4, 5], "ÀÉÎÕÜ ŒÆ": [0, 2, 6, 5], "Rémi 🦊": [4, 1, 3, 6]}
const TRIS := 878

var _bad := 0


func _initialize() -> void:
	run.call_deferred()


func _ko(t: String) -> void:
	_bad += 1
	print("ECART ", t)


func run() -> void:
	var a := {}
	for s in OS.get_cmdline_user_args():
		a[s.get_slice("=", 0)] = s.get_slice("=", 1)
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	save.data["quality"] = load("res://scripts/core/quality.gd").preset(int(a.get("q", "1")))
	load("res://scripts/main.gd").no_save = true
	var pil := load("res://scripts/vehicle/car_pilot.gd")
	var pal: Array = load("res://scripts/data/shop.gd").HELMETS
	for n: String in LOOKS:
		var l: Dictionary = pil.look_for(n)
		var got := [pal.find(l["h"]), l["m"], pal.find(l["s"]), pal.find(l["a"])]
		if got != LOOKS[n]:
			_ko("tenue de « %s » : %s au lieu de %s" % [n, got, LOOKS[n]])
	for x: Variant in [null, 7, "x", [], {"h": -1, "m": 99, "s": "rouge", "a": null}, {"h": 0x123456, "m": 2.0, "s": pal[2], "a": {}}]:
		var l: Dictionary = pil.sane(x, "Toi")
		if not (pal.has(l["h"]) and pal.has(l["s"]) and pal.has(l["a"]) and l["m"] is int and l["m"] >= 0 and l["m"] < pil.MOTIFS.size()):
			_ko("tenue reçue %s acceptée : %s" % [x, l])

	var types: Dictionary = load("res://scripts/data/vehicle_types.gd").TYPES
	var ids: Array = Array(String(a["ids"]).split(",")) if a.has("ids") else types.keys()
	if a.has("part"):
		var i := int(String(a["part"]).get_slice("/", 0)) - 1
		var n := int(String(a["part"]).get_slice("/", 1))
		ids = range(i, ids.size(), n).map(func(k: int) -> String: return ids[k])
	var arena: Node3D = load("res://scripts/arena/arena.gd").new()
	arena.setup(0)
	root.add_child(load("res://scripts/fx/fx.gd").new(arena))
	var seen := 0
	for k in ids.size():
		seen += 1 if _car(ids[k], arena, pal, k) else 0
		await process_frame
	print("PILOTE ", "OK" if _bad == 0 else "ECHEC", " q=", a.get("q", "1"), " : ", ids.size(), " véhicules, ", seen, " habitacles modélisés, ", _bad, " écart(s)")
	quit(0 if _bad == 0 else 1)


func _car(id: String, arena: Node3D, pal: Array, k: int) -> bool:
	var car: Node3D = load("res://scripts/vehicle/car.gd").new()
	var look := {"h": pal[k % 8], "m": k % 6, "s": pal[(k + 3) % 8], "a": pal[(k + 5) % 8]}
	car.pilot = look
	car.setup(id, arena, Color("c03020"), "classic")
	root.add_child(car)
	var sees: bool = load("res://scripts/vehicle/car_damage.gd").sees_in(id)
	var parts := {}
	for n in car.model.find_children("int__*", "MeshInstance3D", true, false):
		if String(n.name).ends_with("__helmet"):
			_ko("%s : ancien casque encore là" % id)
		if String(n.name).begins_with("int__pilote__"):
			parts[String(n.name).trim_prefix("int__pilote__")] = n
	if not sees:
		if not parts.is_empty():
			_ko("%s : pilote modélisé derrière des vitres opaques" % id)
		var want: PackedVector4Array = load("res://scripts/vehicle/car_pilot.gd").tints(look)
		for m: ShaderMaterial in car.damage._glass_mats:
			if m.get_shader_parameter("crew") != want:
				_ko("%s : couleurs du pilote non envoyées à la vitre" % id)
	elif parts.size() != 2:
		_ko("%s : %d pièces de pilote au lieu de 2" % [id, parts.size()])
	else:
		var suit: AABB = parts["tissu"].mesh.get_aabb()
		var hel: AABB = parts["casque"].mesh.get_aabb()
		var t: Dictionary = load("res://scripts/data/vehicle_types.gd").TYPES[id]
		var tris := 0
		for n: String in parts:
			tris += (parts[n].mesh.surface_get_array_index_len(0)) / 3
			if not car.interior.has(parts[n]):
				_ko("%s : %s hors de l'habitacle, visible en vue cockpit" % [id, n])
			var mat: Material = load("res://scripts/vehicle/car_pilot.gd")._mat(0 if n == "tissu" else 1)
			if car.damage._m.has("mur"):      # retenu sous la tôle : la matière pliée de l'habitacle, une seule par voiture
				mat = car.damage._part_mat(mat, false, false, true)
			if parts[n].material_override != mat:
				_ko("%s : matière de %s non partagée" % [id, n])
		if tris != TRIS:
			_ko("%s : %d triangles au lieu de %d" % [id, tris, TRIS])
		if suit.end.y < hel.position.y + 0.03:             # le col entre de 3,9 cm dans le casque
			_ko("%s : casque détaché du corps (%.3f sous %.3f)" % [id, suit.end.y, hel.position.y])
		var c := hel.get_center()
		if absf(c.x) > float(t["W"]) * 0.5 or absf(c.z) > float(t["L"]) * 0.5 or suit.position.y < 0.0:
			_ko("%s : pilote hors du véhicule (%s)" % [id, c])
	# Le lot de pièces ne doit pas garder le maillage du pilote après la voiture.
	load("res://scripts/vehicle/car_lot.gd").attach(car)
	var ref: WeakRef = weakref(parts["casque"].mesh) if parts.has("casque") else null
	parts.clear()
	if k < 2:
		car.set_interior_visible(true)
		for n in car.model.find_children("int__*", "MeshInstance3D", true, false):
			# habitacle modelé en vue cockpit (clé hab) : les garnitures de porte du véhicule restent, elles seules
			var door: bool = load("res://scripts/data/vehicle_types.gd").TYPES[id].has("hab") and String(n.name).contains("int__porte")
			if n.visible != door:
				_ko("%s : %s %s en vue cockpit" % [id, n.name, "visible" if n.visible else "caché"])
		car.set_interior_visible(false)
	car.free()
	if ref and ref.get_ref() != null:
		_ko("%s : maillage du pilote gardé en mémoire" % id)
	return sees
