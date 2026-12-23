extends Node3D
## Conduite des véhicules de Godot sur sol plat (pendant de drive_web.js), comparée à celle du jeu web.
## node tools/regression/drive_web.js out=/tmp/drive_web.json
## godot --headless --path . --fixed-fps 60 res://tools/regression/drive.tscn -- web=/tmp/drive_web.json [ids=ht,mv|all] [tol=0.12]
## Tous les véhicules roulent en même temps, chacun sur sa ligne, avec la vraie physique (Car, cadence du jeu).
## Mesures : 0-30, 0-50 et 0-50 dans la boue (s), 0-25 en marche arrière (s), arrêt depuis 50 km/h (m),
## cap pris (°) et dérive maximale (°) sur terre, lancé à 40 km/h, volant à 0,7 et plein gaz pendant 1,5 s.
## Écart si une mesure s'éloigne du web de plus de tol (et de 0,12 s, 0,6 m, 12° ou 5°), ou si une donnée calculée
## (couple, notes, transmission) diffère. Code de sortie 1 s'il y en a un.

const GAP := 30.0         # le sol de Jolt ne va que de -1000 à +1000 m
## Mesures et écart toujours admis (unité de la mesure).
const FIELDS := {"t30": 0.12, "t50": 0.12, "b50": 0.12, "r25": 0.12, "f50": 0.6, "cap": 12.0, "der": 5.0}


## Sol uniforme : ni ornières, ni public.
class Flat extends Arena:
	var mud := 0.0
	var tar := 1.0

	func mud_at(_x: float, _z: float) -> float:
		return mud

	func tar_at(_x: float, _z: float) -> float:
		return tar

	## Sol plat sans glace (la glace de l'Alaska est mesurée par alaska.gd).
	func ice_at(_x: float, _z: float) -> float:
		return 0.0

	func rut_at(_x: float, _z: float) -> float:
		return 0.0

	func height_at(_x: float, _z: float) -> float:
		return 0.0

	func cheer(_amount: float) -> void:
		pass


var A := {}
var _flat := Flat.new()
var _cars: Array[Car] = []
var _out := {}
var _bad := 0


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.split("=")
		if kv.size() == 2:
			A[kv[0]] = kv[1]
	SaveGame.load_game()
	SaveGame.data["quality"] = Quality.preset(0)
	Main.no_save = true
	Weather.night = false
	var body := StaticBody3D.new()
	body.collision_layer = Car.LAYER_WORLD
	var cs := CollisionShape3D.new()
	cs.shape = WorldBoundaryShape3D.new()
	body.add_child(cs)
	add_child(body)
	var ids: Array = VehicleTypes.TYPES.keys() if A.get("ids", "all") == "all" else Array(String(A["ids"]).split(","))
	for id: String in ids:
		var c := Car.new()
		c.setup(id, _flat, Color.WHITE)
		add_child(c)
		c.set_process(false)           # l'affichage ne sert pas ici
		c.set_physics_process(false)
		_cars.append(c)
		_out[id] = {"dk": VehicleTypes.TYPES[id]["dk"]}
	await _reach({"t30": 30.0, "t50": 50.0}, 0.0, 1.0, 1.0, 0.0, 9.0)
	await _reach({"b50": 50.0}, 0.8, 0.0, 1.0, 0.0, 10.0)
	await _reach({"r25": 25.0}, 0.0, 1.0, 0.0, 1.0, 5.0)
	await _stop()
	await _turn()
	_report()
	_flat.free()
	get_tree().quit(0 if _bad == 0 else 1)


## Repart de zéro : voitures posées sur leurs roues, moteur au ralenti, vitesse v (m/s) droit devant.
func _place(mud: float, tar: float, v := 0.0) -> void:
	_flat.mud = mud
	_flat.tar = tar
	for i in _cars.size():
		var c := _cars[i]
		c.in_steer = 0.0
		c.in_thr = 0.0
		c.in_brk = 0.0
		c.hold = true
		c.global_transform = Transform3D(Basis(), Vector3((i - _cars.size() * 0.5) * GAP, 0.0, 0.0))
		c.linear_velocity = Vector3.ZERO
		c.angular_velocity = Vector3.ZERO
	for k in 40:         # la caisse se pose sur ses ressorts
		await get_tree().physics_frame
	for c in _cars:
		c.hold = false
		c.steer = 0.0
		c.gear = 1
		c.rpm = c.idle
		c.shift_t = 0.0
		c.spin = 0.0
		c.boost = 0.0
		c._ax_l = 0.0
		c._ay_x = 0.0
		c.linear_velocity = Vector3(0.0, 0.0, v)


static func _kmh(c: Car) -> float:
	return Vector2(c.linear_velocity.x, c.linear_velocity.z).length() * 3.6


## Temps pour atteindre chaque vitesse demandée (clé : km/h), relevé entre deux pas de physique.
func _reach(keys: Dictionary, mud: float, tar: float, thr: float, brk: float, limit: float) -> void:
	await _place(mud, tar)
	var dt := 1.0 / Engine.physics_ticks_per_second
	var last := {}
	for c in _cars:
		c.in_thr = thr
		c.in_brk = brk
		if brk > 0.0:
			c.gear = -1
		last[c] = 0.0
	for k in int(limit / dt):
		await get_tree().physics_frame
		var left := 0
		for c in _cars:
			var o: Dictionary = _out[c.type_id]
			var s := _kmh(c)
			for key: String in keys:
				var v: float = keys[key]
				if o.has(key):
					continue
				if s >= v:
					o[key] = (k - 1 + (v - last[c]) / maxf(s - last[c], 1e-3)) * dt
				else:
					left += 1
			last[c] = s
		if left == 0:
			break


## Lancé à v (km/h) : une demi-seconde à vitesse tenue.
func _launch(mud: float, tar: float, v: float) -> void:
	await _place(mud, tar, v / 3.6)
	for k in Engine.physics_ticks_per_second / 2:
		for c in _cars:
			c.in_thr = clampf((v - _kmh(c)) / 3.6 * 2.0 + 0.2, 0.0, 1.0)
		await get_tree().physics_frame


func _stop() -> void:
	await _launch(0.0, 1.0, 50.0)
	var z := {}
	for c in _cars:
		c.in_thr = 0.0
		c.in_brk = 1.0
		z[c] = c.global_position.z
	for k in Engine.physics_ticks_per_second * 5:
		await get_tree().physics_frame
		for c in _cars:
			if z.has(c) and _kmh(c) <= 1.0:
				_out[c.type_id]["f50"] = c.global_position.z - z[c]
				z.erase(c)
		if z.is_empty():
			break


func _turn() -> void:
	await _launch(0.0, 0.0, 40.0)
	var cap := {}
	var der := {}
	for c in _cars:
		c.in_thr = 1.0
		c.in_steer = 0.7
		cap[c] = 0.0
		der[c] = 0.0
	for k in Engine.physics_ticks_per_second * 3 / 2:
		await get_tree().physics_frame
		for c in _cars:
			cap[c] += c.angular_velocity.y / Engine.physics_ticks_per_second
			var f := c.global_transform.basis.z
			var g := Vector2(f.x, f.z).normalized()
			var v := Vector2(c.linear_velocity.x, c.linear_velocity.z)
			der[c] = maxf(der[c], absf(rad_to_deg(atan2(v.cross(g), maxf(1.0, absf(v.dot(g)))))))
	for c in _cars:
		_out[c.type_id]["cap"] = absf(rad_to_deg(cap[c]))
		_out[c.type_id]["der"] = der[c]


func _report() -> void:
	var web := {}
	if A.has("web"):
		web = JSON.parse_string(FileAccess.get_file_as_string(A["web"]))
	var tol := float(A.get("tol", "0.12"))
	print("id transm.     |  0-30  0-50   boue  recul | arrêt |  cap dérive", "   (web entre parenthèses si écart)" if not web.is_empty() else "")
	for id: String in _out:
		var o: Dictionary = _out[id]
		var w: Dictionary = web.get(id, {})
		var s := ""
		var err: Array[String] = []
		for k: String in FIELDS:
			var v: float = o.get(k, 99.0)
			s += "%6.2f" % v if FIELDS[k] < 1.0 else "%6.0f" % v
			if w.is_empty():
				continue
			var r: float = w[k]
			if absf(v - r) > maxf(FIELDS[k], tol * r):
				s += "(%.2f)" % r
				err.append(k)
		if not w.is_empty():
			var t: Dictionary = VehicleTypes.TYPES[id]
			if w["dk"] != o["dk"]:
				err.append("transmission " + String(w["dk"]))
			if absf(float(w["tq"]) - float(t["tq"])) > 0.5:
				err.append("couple %.1f" % float(w["tq"]))
			for n: String in t["stats"]:
				if absf(float(w["stats"][n]) - float(t["stats"][n])) > 0.011:
					err.append("note " + n)
		print(id, " ", VehicleTypes.drive_name(id).rpad(11), "|", s, "" if err.is_empty() else "   ECART " + ", ".join(err))
		_bad += 0 if err.is_empty() else 1
	print("DRIVE ", "OK" if _bad == 0 else "ECART", " : ", _out.size(), " véhicules", "" if web.is_empty() else " comparés au web", ", ", _bad, " avec écart")
