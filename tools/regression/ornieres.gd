extends SceneTree
## Ornières de la boue (GroundMarks.mire) et du sable (arene=3 Dôme, arene=10 Pacific Fury) : creux mesuré, sortie et image. Pendant
## de ornieres_web.js, dans la vraie arène : la bande la plus boueuse de 26 m, plate, loin des murs, du goudron et de l'eau.
## godot --headless --path . --fixed-fps 60 --script tools/regression/ornieres.gd -- arene=5 [ids=ht,sp,tr]
## Alaska : arene=9, chaque roue doit s'enfoncer d'au moins 10 cm (138 mm sur la carte) à l'arrêt et au premier passage sur neige.
## Trois véhicules au plus par lancement : au-delà, la partie à deux se termine et les suivants ne démarrent plus (« sortie NON »).
## Avec image (sans --headless) : … -- arene=5 ids=ht q=1 vues=/tmp/orn [nuit=1] [temps=rain]
## Par véhicule : creux sous les roues (mm) après un passage à 40 km/h puis cinq ; temps pour 24 m, départ arrêté plein
## gaz, sur sol vierge ; creux sous la roue la moins enfoncée, véhicule posé à l'arrêt ; secondes pour s'écarter d'un mètre, arrêté dans ses ornières au plafond, volant à fond.
## Code de sortie 1 : pas de creux (sable : moins de 137 mm, 10 cm à l'échelle 1,38, à l'arrêt ou au premier passage), véhicule qui ne sort pas en 4 s, ou retourné.

var m
var bx := 0.0
var bz := 0.0
var bh := 0.0


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var a := {"arene": "5", "ids": "ht,sp,tr", "q": "0", "vues": "", "nuit": "0", "temps": "clear"}
	for s in OS.get_cmdline_user_args():
		a[s.get_slice("=", 0)] = s.get_slice("=", 1)
	root.size = Vector2i(960, 540)
	var ids: PackedStringArray = str(a["ids"]).split(",")
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	save.data["quality"] = load("res://scripts/core/quality.gd").preset(int(a["q"]))
	save.data["prefs"]["night"] = a["nuit"] == "1"
	save.data["prefs"]["weather"] = a["temps"]
	var main := load("res://scripts/main.gd")
	main.no_save = true
	main.skip_menu = true
	main.player_car = ids[0]
	main.game_mode = "classic"
	main.arena_kind = int(a["arene"])
	main.opponents = 1
	change_scene_to_file("res://scenes/main.tscn")
	await scene_changed
	seed(4242)
	m = current_scene
	RenderingServer.render_loop_enabled = false
	while m.state != 2:
		await physics_frame
	var ok := _bande()
	var neige: bool = m.arena.kind == 9
	var sable: bool = m.arena.kind == 3 or m.arena.kind == 10
	print("BANDE arène %s : (%.0f ; %.0f) cap %.2f, boue %.2f" % [a["arene"], bx, bz, bh, _boue(bx, bz)])
	var far: Array = m.cars.duplicate()
	m.cars.clear()
	var o = _car("ht")
	o.hold = true
	if neige:
		o.freeze = true
		m.weather.set_process(false)
		m.weather.snow = 0.0
		ok = _snow_refill(ids[0]) and ok
	for id in ids:
		if neige:
			o.last_hit_t = 1e9
		var p = _car(id)
		if neige:
			p.last_hit_t = 1e9
		m.player = p
		p.is_player = true
		await process_frame
		for c in far:
			c.queue_free()
		far.clear()
		var d: PackedStringArray = []
		var d1 := 0.0
		var mini_roue := INF
		for n in 5:
			if n == 0:
				m.arena.marks.clear()
			await _file(p, 0.0, 11.0)
			if n == 0 or n == 4:
				var e := _creux(p, 0.0)
				d.append("%.0f" % e)
				if n == 0:
					d1 = e
					if neige:
						for w: Dictionary in p.wheels:
							var wp: Vector3 = p.global_transform * Vector3(float(w["x"]), 0.0, float(w["z"]))
							mini_roue = minf(mini_roue, m.arena.rut_at(wp.x, wp.z) * 1000.0)
		m.arena.marks.clear()
		_put(p, -11.0, 0.0, bh, 0.0)
		if neige:
			p.hold = true
		for i in 120 if neige else 40:
			await physics_frame
		var pose := 1e9
		for w: Dictionary in p.wheels:
			var wp: Vector3 = p.global_transform * Vector3(float(w["x"]), 0.0, float(w["z"]))
			pose = minf(pose, m.arena.rut_at(wp.x, wp.z) * 1000.0)
		if neige:
			print("NEIGE %s roue_min arrêt %.2f mm, roulage %.2f mm" % [id, pose, mini_roue])
			ok = ok and pose >= 137.999 and mini_roue >= 137.999
		p.hold = false
		var t24 := 0.0
		Input.action_press("accelerate")
		for i in 240:
			await physics_frame
			p.hp = 100.0
			t24 = (i + 1) / 60.0
			if _local(p).x > 13.0:
				break
		var vit: float = p.linear_velocity.length()
		Input.action_release("accelerate")
		m.arena.marks.clear()
		var tr := absf(float(p.wheels[0]["x"]))
		var u := Vector2(sin(bh), cos(bh))
		var w := Vector2(cos(bh), -sin(bh))
		for s: float in [-tr, tr]:
			var p1 := Vector2(bx, bz) - u * 12.0 + w * s
			var p2 := Vector2(bx, bz) + u * 13.0 + w * s
			if neige:
				m.arena.marks._dig(p1.x, p1.y, p2.x, p2.y, 180.0, p.ww * 0.5 + 0.035, 1.0)
			else:
				m.arena.marks._dig(p1.x, p1.y, p2.x, p2.y, 160.0 if sable else 110.0, p.ww * 0.42, 0.95 if sable else 0.45)
		_put(p, -6.0, 0.0, bh, 0.0)
		for i in 60:
			await physics_frame
		Input.action_press("accelerate")
		Input.action_press("steer_left")
		var t_out := -1.0
		for i in 240:
			await physics_frame
			p.hp = 100.0
			if absf(_local(p).y) > 1.0:
				t_out = (i + 1) / 60.0
				break
		Input.action_release("steer_left")
		Input.action_release("accelerate")
		var up: bool = p.global_transform.basis.y.y > 0.5
		ok = ok and d1 > (137.0 if sable else 5.0) and (not sable or pose > 137.0) and t_out > 0.0 and up
		print("ORNIERE %s %5.0f kg · arrêt %.0f mm · creux %s mm · 24 m en %.2f s, %.0f km/h · sortie %s%s" % [id, p.mass_kg, pose, " puis ".join(d), t24, vit * 3.6, "%.2f s" % t_out if t_out > 0.0 else "NON", "" if up else " RETOURNÉE"])
		if a["vues"] != "":
			await _vues(p, "%s_%s_%s" % [a["vues"], a["arene"], id])
		m.cars.erase(p)
		far.append(p)
	print("ORNIERES ", "OK" if ok else "ECHEC")
	RenderingServer.render_loop_enabled = true
	unload_current_scene()
	await process_frame
	await process_frame
	quit(0 if ok else 1)


## Horloge accélérée à pas fixe, voiture posée dans la vraie arène et tampons de production.
func _snow_refill(id: String) -> bool:
	var marks = m.arena.marks
	var p = _car(id)
	p.freeze = true
	p.hold = true
	_put(p, 0.0, 0.0, bh, 0.0)
	p.gnd = 1.0
	var old := _monde(0.0, -4.0)
	var recent := _monde(0.0, -2.0)
	marks.clear()
	marks._stamp_car(p)
	marks._dig(old.x - 0.8, old.z, old.x + 0.8, old.z, 120.0, 0.2, 1.0)
	for _i in 600:
		marks._refill_snow(1.0 / 60.0, 0.0)
	var dry := roundi(marks.rut_at(old.x, old.z) * 1000.0)
	var untouched := 0
	for i in 1080:
		if i % 2 == 0:
			marks._stamp_car(p)
		marks._refill_snow(1.0 / 60.0, 1.0)
		if i == 179:
			untouched = roundi(marks.rut_at(old.x, old.z) * 1000.0)
	var half := roundi(marks.rut_at(old.x, old.z) * 1000.0)
	var parked := INF
	for wheel: Dictionary in p.wheels:
		var wp: Vector3 = p.global_transform * Vector3(float(wheel["x"]), 0.0, float(wheel["z"]))
		parked = minf(parked, marks.rut_at(wp.x, wp.z) * 1000.0)
	marks._dig(recent.x - 0.8, recent.z, recent.x + 0.8, recent.z, 120.0, 0.2, 1.0)
	for _i in 120:
		marks._refill_snow(1.0 / 60.0, 1.0)
	var fresh := roundi(marks.rut_at(recent.x, recent.z) * 1000.0)
	m.cars.erase(p)
	p.queue_free()
	for _i in 2400:
		marks._refill_snow(1.0 / 60.0, 1.0)
	var clean: bool = marks._snow_tiles.is_empty() and marks.dlo.count(0) == marks.dlo.size() and marks.dep.count(0) == marks.dep.size()
	marks.clear()
	print("COMBLEMENT GODOT sec %d, 3 s %d, 18 s %d, repassage %d, pneus arrêtés %.1f mm" % [dry, untouched, half, fresh, parked])
	return dry == 120 and untouched == 120 and half == 60 and parked >= 137.999 and fresh == 120 and clean


## Images : un passage à gauche, cinq à droite, vus de derrière (près et plus loin), véhicule arrêté au bout.
func _vues(p, prefix: String) -> void:
	m.arena.marks.clear()
	await _file(p, -1.6, 11.0)
	for n in 5:
		await _file(p, 1.6, 11.0)
	p.hold = true
	for node in m.get_children():
		if node is CanvasLayer:
			node.visible = false
	var cam := Camera3D.new()
	cam.far = m.cam.far
	cam.fov = 60.0
	m.add_child(cam)
	cam.make_current()
	RenderingServer.render_loop_enabled = true
	var k := 0
	for v: Array in [[-10.0, 1.7, -1.0], [-4.0, 0.9, -0.5]]:
		var c := _monde(v[0], 0.0)
		var t := _monde(v[2], 0.0)
		cam.look_at_from_position(c + Vector3(0.0, v[1], 0.0), t)
		for i in 4:
			await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png("%s_%d.png" % [prefix, k])
		k += 1
	RenderingServer.render_loop_enabled = false
	cam.queue_free()
	p.hold = false


## Passage à vitesse constante sur la bande, décalé de off mètres sur le côté.
func _file(p, off: float, v: float) -> void:
	_put(p, -12.0, off, bh, v)
	var u := Vector3(sin(bh), 0.0, cos(bh))
	for i in ceili(23.0 / v * 60.0):
		await physics_frame
		p.hp = 100.0
		p.linear_velocity = u * v + Vector3(0.0, p.linear_velocity.y, 0.0)
		p.angular_velocity.y = 0.0


## Creux moyen (mm) au fond des deux traces, à trois endroits de la bande.
func _creux(p, off: float) -> float:
	var tr := absf(float(p.wheels[0]["x"]))
	var s := 0.0
	for t: float in [-5.0, 0.0, 5.0]:
		for g: float in [-tr, tr]:
			var best := 0.0
			for d in 13:
				var q := _monde(t, off + g + (d - 6) * 0.05)
				best = maxf(best, m.arena.rut_at(q.x, q.z))
			s += best
	return s / 6.0 * 1000.0


func _monde(t: float, w: float) -> Vector3:
	var x := bx + sin(bh) * t + cos(bh) * w
	var z := bz + cos(bh) * t - sin(bh) * w
	return Vector3(x, m.arena.height_at(x, z), z)


func _local(p) -> Vector2:
	var d := Vector2(p.global_position.x - bx, p.global_position.z - bz)
	return Vector2(d.dot(Vector2(sin(bh), cos(bh))), d.dot(Vector2(cos(bh), -sin(bh))))


func _boue(x: float, z: float) -> float:
	var ar = m.arena
	return ar.data.mud[clampi(floori(z + ar.data.origin_z), 0, ar.data.cells_z - 1) * ar.data.cells_x + clampi(floori(x + ar.data.origin_x), 0, ar.data.cells_x - 1)]


## Cherche la bande la plus boueuse : 26 m droits, moins de 1,4 m de dénivelé.
func _bande() -> bool:
	var ar = m.arena
	var best := -1.0
	var x: float = -ar.data.half_x + 14.0
	while x < ar.data.half_x - 14.0:
		var z: float = -ar.data.half_z + 12.0
		while z < ar.data.half_z - 12.0:
			for k in 8:
				var h := k * PI / 8.0
				var sum := 0.0
				var y0 := 1e9
				var y1 := -1e9
				var good := true
				var t := -13.0
				while t <= 13.0:
					var px := x + sin(h) * t
					var pz := z + cos(h) * t
					var y: float = ar.height_at(px, pz)
					if ar.tar_at(px, pz) > 0.3 or ar.ice_at(px, pz) > 0.5 or ar.clearance(px, pz) < 3.5 or (ar.kind == 11 and load("res://scripts/arena/bois_data.gd").no_marks(px, pz, y + 0.3)):
						good = false
						break
					sum += _boue(px, pz)
					y0 = minf(y0, y)
					y1 = maxf(y1, y)
					t += 2.0
				if good and y1 - y0 < 1.4 and sum > best:
					best = sum
					bx = x
					bz = z
					bh = h
			z += 3.0
		x += 3.0
	return best >= 0.0


func _car(id: String):
	var c = load("res://scripts/vehicle/car.gd").new()
	c.setup(id, m.arena, Color(0.17, 0.37, 0.68), "classic")
	m.add_child(c)
	m.cars.append(c)
	if m.cars.size() == 1:
		c.global_position = Vector3(-m.arena.data.half_x + 12.0, m.arena.height_at(-m.arena.data.half_x + 12.0, 0.0) + 0.3, 0.0)
	return c


func _put(p, t: float, w: float, h: float, v: float) -> void:
	var q := _monde(t, w)
	p.global_transform = Transform3D(Basis(Vector3.UP, h), q + Vector3(0.0, 0.3 if v == 0.0 else 0.05, 0.0))
	p.linear_velocity = Vector3(sin(h), 0.0, cos(h)) * v
	p.angular_velocity = Vector3.ZERO
	m.arena.marks._prev.erase(p.get_instance_id())
