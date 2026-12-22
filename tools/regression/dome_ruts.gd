extends SceneTree
## Dôme : essais d'ornière par véhicule, sans affichage (physique seule, 60 pas par seconde).
## Pour chaque véhicule, sur une zone plane du sable (z = 12), trois cas : sol lisse (témoin), ornières
## de 60 mm (ligne de course la plus profonde) et de 150 mm (près du plafond de 157 mm en sable meuble).
##  - sortie : voiture à l'arrêt, roues dans deux ornières à sa voie ; plein gaz et volant à fond à gauche
##    pendant 2,5 s ; temps mis pour s'écarter de 1 m de l'axe des ornières (« - » si elle n'en sort pas) ;
##  - ligne : plein gaz dans l'axe des ornières pendant 3 s ; distance parcourue ;
##  - franchissement : deux tranchées en travers (1,56 m d'écart) abordées plein gaz à 8 puis 18 m/s ; vitesse
##    4 m plus loin, plus forte vitesse verticale, plus forte inclinaison, voiture sur ses roues à la fin.
## Sur une branche sans carte de profondeur (avant la refonte), les ornières sont écrites dans l'ancienne
## grille (4 cases par mètre) : même essai, pour comparer avant / après.
## Usage : godot --headless --path . --fixed-fps 60 --script tools/regression/dome_ruts.gd -- [véhicules]
##   (par défaut x4 ; lancer une fois par véhicule, par exemple x4, ht, rc, cy, mx, g1 : 4x4, voitures, SUV,
##   camion, Classic — au-delà d'une minute de jeu la partie à deux voitures se termine)
## Sorties : lignes « ORNIERE … » ; code de retour 1 si une voiture reste bloquée (moins de 30 % de la
## distance du témoin) ou finit sur le toit.

const Z0 := 12.0
const DEPTHS := [0.0, 60.0, 150.0]


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	var ids: PackedStringArray = (args[0] if args.size() > 0 else "x4").split(",")
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	save.data["quality"] = load("res://scripts/core/quality.gd").preset(0)
	var main := load("res://scripts/main.gd")
	main.no_save = true
	main.skip_menu = true
	main.player_car = ids[0]
	main.game_mode = "classic"
	main.arena_kind = 3
	main.opponents = 1
	change_scene_to_file("res://scenes/main.tscn")
	await scene_changed
	seed(4242)
	var m = current_scene
	while m.state != 2:
		await physics_frame
	var ok := true
	for id in ids:
		var old: Array = m.cars.duplicate()
		m.cars.clear()
		var p = _car(m, id)
		var o = _car(m, "ht")
		_put(m, o, 50.0, 30.0, 0.0)       # à une seule voiture, la partie finit : elle attend au loin
		m.player = p
		p.is_player = true
		await process_frame
		for c in old:
			c.queue_free()
		var tr := absf(float(p.wheels[0]["x"]))
		var ref_line := 0.0
		var ref_v := [0.0, 0.0]
		for dmm: float in DEPTHS:
			# --- sortie d'ornière à l'arrêt
			_ruts(m, dmm, p.ww * 0.42, true, tr)
			await _rest(m, p, o, -6.0)
			Input.action_press("accelerate")
			Input.action_press("steer_left")
			var t_out := -1.0
			for i in 150:
				await physics_frame
				p.hp = 100.0
				if t_out < 0.0 and absf(p.global_position.z - Z0) > 1.0:
					t_out = (i + 1) / 60.0
			Input.action_release("steer_left")
			Input.action_release("accelerate")
			var v_out: float = p.linear_velocity.length()
			# --- départ arrêté dans l'axe
			_ruts(m, dmm, p.ww * 0.42, true, tr)
			await _rest(m, p, o, -10.0)
			Input.action_press("accelerate")
			for i in 180:
				await physics_frame
				p.hp = 100.0
			Input.action_release("accelerate")
			var line: float = p.global_position.x + 10.0
			if dmm == 0.0:
				ref_line = line
			var stuck := line < 0.3 * ref_line
			# --- franchissement de deux tranchées en travers
			var cross := PackedStringArray()
			var k := 0
			for v0: float in [8.0, 18.0]:
				_ruts(m, dmm, p.ww * 0.42, false, tr)
				await _rest(m, p, o, -5.0)
				p.linear_velocity = Vector3(v0, 0.0, 0.0)
				Input.action_press("accelerate")
				var y0: float = p.global_position.y
				var vy := 0.0
				var tilt := 1.0
				var hop := 0.0
				var v_at := 0.0
				for i in (90 if v0 < 10.0 else 60):
					await physics_frame
					p.hp = 100.0
					if p.global_position.x > -1.0:
						vy = maxf(vy, absf(p.linear_velocity.y))
						tilt = minf(tilt, p.global_transform.basis.y.y)
						hop = maxf(hop, p.global_position.y - y0)
					if v_at == 0.0 and p.global_position.x > 10.0:
						v_at = p.linear_velocity.length()
				Input.action_release("accelerate")
				if dmm == 0.0:
					ref_v[k] = v_at
				var up: bool = p.global_transform.basis.y.y > 0.5
				ok = ok and up
				cross.append("à %.0f m/s : %.1f m/s après (témoin %.1f), vy %.2f, saut %.2f m, %.0f°%s" % [
					v0, v_at, ref_v[k], vy, hop, rad_to_deg(acos(clampf(tilt, -1.0, 1.0))), "" if up else " RETOURNÉE"])
				k += 1
			ok = ok and not stuck and p.alive
			print("ORNIERE %s (%s, %.0f kg) %3.0f mm · sortie %s (%.1f m/s à 2,5 s) · ligne %.1f m (témoin %.1f)%s · %s" % [
				id, VehicleTypes.TYPES[id]["cat"], p.mass_kg, dmm, ("%.2f s" % t_out) if t_out >= 0.0 else "-", v_out, line, ref_line,
				(" BLOQUÉE" if stuck else "") + ("" if p.alive else " HORS SERVICE"), " | ".join(cross)])
	print("ORNIERES ", "OK" if ok else "ECHEC")
	unload_current_scene()
	await process_frame
	await process_frame
	quit(0 if ok else 1)


## Remet le sable à plat puis creuse deux ornières de dmm millimètres : le long de x (along) à la voie tr de
## la voiture, ou en travers (le long de z) à x = 4 et x = 5,56.
func _ruts(m, dmm: float, hw: float, along: bool, tr: float) -> void:
	var mk = m.arena.marks
	var dep: Variant = mk.get("dep")
	var new_map: bool = dep is PackedByteArray and (dep as PackedByteArray).size() > 0
	if new_map:
		mk.dep.fill(0)
	else:
		mk.rut.fill(0.0)
	mk.churn.fill(0.0)
	if dmm <= 0.0:
		return
	var segs: Array = [[-14.0, Z0 - tr, 24.0, Z0 - tr], [-14.0, Z0 + tr, 24.0, Z0 + tr]] if along else [[4.0, Z0 - 8.0, 4.0, Z0 + 8.0], [5.56, Z0 - 8.0, 5.56, Z0 + 8.0]]
	for s: Array in segs:
		if new_map:
			mk._dig(s[0], s[1], s[2], s[3], dmm, hw, 0.65)
		else:
			var n := int(Vector2(s[2] - s[0], s[3] - s[1]).length() * 8.0)
			for i in n + 1:
				var q := Vector2(s[0], s[1]).lerp(Vector2(s[2], s[3]), float(i) / n)
				var ci: int = clampi(floori((q.y + mk.oz) * mk.RQ), 0, mk.rh - 1) * mk.rw + clampi(floori((q.x + mk.ox) * mk.RQ), 0, mk.rw - 1)
				mk.rut[ci] = dmm * 0.001


## Pose la voiture à l'arrêt en (x, Z0), nez vers +x, et la laisse se tasser une seconde.
func _rest(m, p, o, x: float) -> void:
	_put(m, o, 50.0, 30.0, 0.0)
	_put(m, p, x, Z0, PI * 0.5)
	for i in 60:
		await physics_frame
		p.hp = 100.0


func _car(m, id: String):
	var c = load("res://scripts/vehicle/car.gd").new()
	c.setup(id, m.arena, Color(0.17, 0.37, 0.68), "classic")
	m.add_child(c)
	m.cars.append(c)
	return c


func _put(m, c, x: float, z: float, h: float) -> void:
	var b := Basis(Vector3.UP, h)
	c.global_transform = Transform3D(b, Vector3(x, m.arena.height_at(x, z) + 0.12, z))
	c.linear_velocity = Vector3.ZERO
	c.angular_velocity = Vector3.ZERO
	c.reset_physics_interpolation()
