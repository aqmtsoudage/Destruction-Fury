extends SceneTree
## Champ de maïs : captures en caméra de jeu, essais de conduite, partie d'IA et temps d'image, avec la même caméra,
## la même graine et les mêmes voitures avant et après un changement. Pendant web : mais_web.js.
## Usage (affichage virtuel, rendu logiciel) :
##   xvfb-run -a godot --rendering-driver opengl3 --path . --script tools/regression/mais.gd -- <qualité 0-3> <préfixe> <vues> [images_mesurées] [voiture] [largeur]
## Vues, séparées par des virgules : une clé de POSES (voiture posée, une demi-seconde de roulage, caméra de poursuite),
## une clé de CAMS (caméra libre), « accrochage » (choc de face dans la cuvette puis retour dans la course),
## « parcours » (la voiture suit PARCOURS au pilote automatique : hauteur au-dessus du sol, temps en l'air, assiette),
## « partie » (20 s de jeu des IA : voitures bloquées, sorties, trajectoires dans <préfixe>_partie.csv).
## « parcours » et « partie » abîment la voiture : à lancer à part des poses.
## « @0.35 » après une vue fige le passage du front à cette phase (0 à 1, voir Weather.front_force).
## FIGE=1 : temps d'image avec les voitures à l'arrêt (scène identique avant et après un changement).
## Huit voitures, graine 4242, temps « clear », jour. Temps d'image : llvmpipe, valable en relatif seulement.

## Voiture du joueur : [x, z, cap, vitesse m/s] ; cap 0 = vers +z (le silo).
const POSES := {
	"depart": [0.0, -44.0, 0.0, 0.0],
	"rangs": [0.0, -53.0, 0.0, 14.0],
	"debouche": [0.0, -42.0, 0.0, 14.0],
	"cuvette": [0.0, -20.0, 0.0, 14.0],
	"boucle": [-34.0, -56.0, PI * 0.5, 18.0],
	"virage": [74.0, 46.0, 2.35, 14.0],
	"raccourci": [64.0, -45.0, 0.0, 14.0],
	"ouest": [-22.0, 0.0, -PI * 0.5, 14.0],
}
const CAMS := {
	"ensemble": [Vector3(-34.0, 34.0, -92.0), Vector3(6.0, 0.0, 8.0)],
	"dessus": [Vector3(0.0, 150.0, -0.1), Vector3(0.0, 0.0, 0.0)],
	"mare": [Vector3(-49.0, 2.6, -17.0), Vector3(-63.0, 0.0, -23.0)],
	"grange": [Vector3(-52.0, 3.0, 6.0), Vector3(-73.0, 2.6, -7.0)],
	"silo": [Vector3(-20.0, 3.0, 20.0), Vector3(24.0, 9.0, 96.0)],
}
## Rivaux posés dans la cuvette pour les poses (x, z, cap).
const RIVALS := [[7.0, 2.0, 2.6], [-13.0, 9.0, 1.2], [21.0, 12.0, -2.2], [-30.0, -4.0, 1.8], [34.0, -8.0, -1.2], [-6.0, 24.0, 3.0], [48.0, 4.0, -1.6]]
## Tour d'essai : boucle, raccourci, traversées, entrée et sortie de la cuvette, butte ouest.
const PARCOURS := [[0, -42], [0, -10], [0, 30], [0, 48], [18, 56], [52, 53], [64, 40], [64, 0], [64, -40], [52, -53], [18, -56], [-28, -56], [-66, -50],
	[-86, -20], [-86, 20], [-60, 6], [-30, 0], [10, 6], [44, 0], [84, 0], [80, 40], [54, 38], [24, 14], [-24, -14], [-50, -36], [-28, -56]]

var _csv: FileAccess


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	var quality := int(args[0])
	var prefix := String(args[1])
	var views := String(args[2]).split(",", false)
	var n_time := int(args[3]) if args.size() > 3 else 0
	var car_id := String(args[4]) if args.size() > 4 else "jp"
	var w := int(args[5]) if args.size() > 5 else 960
	root.size = Vector2i(w, w * 9 / 16)
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	save.data["quality"] = load("res://scripts/core/quality.gd").preset(quality)
	save.data["prefs"]["night"] = OS.get_environment("NUIT") == "1"
	save.data["prefs"]["weather"] = OS.get_environment("TEMPS") if OS.get_environment("TEMPS") != "" else "clear"
	var main := load("res://scripts/main.gd")
	main.no_save = true
	main.skip_menu = true
	main.player_car = car_id
	main.game_mode = "classic"
	main.arena_kind = int(OS.get_environment("ARENE")) if OS.get_environment("ARENE") != "" else 8
	main.opponents = 7
	var t_load := Time.get_ticks_msec()
	change_scene_to_file("res://scenes/main.tscn")
	await scene_changed
	seed(4242)
	var m = current_scene
	var waited := 0
	RenderingServer.render_loop_enabled = false
	while m.state != 2 and waited < 3600:
		await physics_frame
		waited += 1
	if m.state != 2:
		print("ECHEC : la partie ne démarre pas")
		quit(1)
		return
	print("CHARGEMENT_S %.1f q=%d" % [(Time.get_ticks_msec() - t_load) / 1000.0, quality])
	if "partie" in views:
		await _partie(m, prefix)
	if "parcours" in views:
		await _parcours(m, car_id)
	for c in m.cars:
		c.hold = c != m.player
	for v0 in views:
		if v0 == "partie" or v0 == "parcours":
			continue
		var v := v0.get_slice("@", 0)
		if v0.contains("@"):
			m.weather.set("front_force", float(v0.get_slice("@", 1)))
		if v == "accrochage":
			await _accrochage(m, prefix)
			continue
		_rivals(m)
		var nm := "%s_%s.png" % [prefix, v0.replace("@", "_f").replace(".", "")]
		if POSES.has(v):
			await _pose(m, POSES[v])
			await _shoot(m, m.cam, nm)
		else:
			var free := Camera3D.new()
			m.add_child(free)
			free.fov = 62.0
			free.far = 600.0
			free.global_position = CAMS[v][0]
			free.look_at(CAMS[v][1], Vector3.UP if v != "dessus" else Vector3(0, 0, 1))
			await _shoot(m, free, nm)
			free.queue_free()
	if n_time > 0:
		# Départ vers la cuvette : les sept IA roulent, caméra de poursuite. Au calme, puis pendant la rafale.
		for ph in [0.0, 0.36]:
			m.weather.set("front_force", ph)
			_rivals(m)
			for c in m.cars:
				c.hold = c != m.player
			await _pose(m, POSES["debouche"])
			for c in m.cars:
				c.hold = OS.get_environment("FIGE") != ""       # FIGE=1 : voitures à l'arrêt, même image avant et après
			RenderingServer.render_loop_enabled = true
			m.cam.make_current()
			for i in 6:
				await RenderingServer.frame_post_draw
			var dts: Array[float] = []
			var tp := Time.get_ticks_usec()
			for i in n_time:
				await RenderingServer.frame_post_draw
				var tn := Time.get_ticks_usec()
				dts.append((tn - tp) / 1000.0)
				tp = tn
			var s := 0.0
			for x in dts:
				s += x
			dts.sort()
			print("TEMPS_IMAGE_MS q=%d phase=%.2f moyenne %.1f mediane %.1f p95 %.1f max %.1f (%d images, %d x %d) appels %d primitives %d" % [quality, ph, s / n_time, dts[n_time / 2], dts[int(n_time * 0.95)], dts[-1], n_time, root.size.x, root.size.y,
				RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)])
			RenderingServer.render_loop_enabled = false
	unload_current_scene()
	await process_frame
	await process_frame
	quit()


func _put(m: Node, c: Node, x: float, z: float, h: float, v: float) -> void:
	c.global_transform = Transform3D(Basis(Vector3.UP, h), Vector3(x, m.arena.height_at(x, z) + 0.15, z))
	c.linear_velocity = Vector3(sin(h), 0.0, cos(h)) * v
	c.angular_velocity = Vector3.ZERO
	c.reset_physics_interpolation()


func _rivals(m: Node) -> void:
	var k := 0
	for c in m.cars:
		if c != m.player:
			_put(m, c, RIVALS[k][0], RIVALS[k][1], RIVALS[k][2], 0.0)
			k += 1


func _pose(m: Node, p: Array) -> void:
	m.cam.mode = 0
	m.player.hold = false
	_put(m, m.player, p[0], p[1], p[2], p[3])
	m.cam._ready_once = false
	if p[3] > 0.0:
		Input.action_press("accelerate")
	for i in 30:
		await physics_frame
	Input.action_release("accelerate")


func _shoot(m: Node, cam: Camera3D, path: String) -> void:
	paused = true
	for node in m.get_children():
		if node is CanvasLayer:
			node.visible = false
	cam.make_current()
	RenderingServer.render_loop_enabled = true
	for i in 4:
		await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(path)
	print("CAPTURE ", path)
	RenderingServer.render_loop_enabled = false
	paused = false


## Choc de face au fond de la cuvette, puis cinq secondes pour repartir : le joueur recule, braque et reprend la course.
func _accrochage(m: Node, prefix: String) -> void:
	_rivals(m)
	var o = m.cars[1] if m.cars[1] != m.player else m.cars[2]
	m.cam.mode = 0
	m.cam._ready_once = false
	_put(m, m.player, 0.0, -17.0, 0.0, 12.0)
	_put(m, o, 0.6, 9.0, PI, 11.0)
	var hp0: float = m.player.hp
	Input.action_press("accelerate")
	var hit := -1
	for i in 90:
		var v0: Vector3 = m.player.linear_velocity
		await physics_frame
		if hit < 0 and (m.player.linear_velocity - v0).length() > 2.0:
			hit = i
			for k in 4:
				await physics_frame
			break
	await _shoot(m, m.cam, "%s_choc.png" % prefix)
	Input.action_release("accelerate")
	Input.action_press("brake")
	for i in 80:
		await physics_frame
	Input.action_release("brake")
	Input.action_press("accelerate")
	Input.action_press("steer_left")
	for i in 45:
		await physics_frame
	Input.action_release("steer_left")
	for i in 130:
		await physics_frame
	Input.action_release("accelerate")
	await _shoot(m, m.cam, "%s_reprise.png" % prefix)
	print("ACCROCHAGE choc_image=%d pv %.0f -> %.0f vitesse_reprise %.1f m/s position (%.0f ; %.0f)" % [hit, hp0, m.player.hp, m.player.linear_velocity.length(), m.player.global_position.x, m.player.global_position.z])


## Pilote automatique : vise les points de PARCOURS l'un après l'autre à pleine vitesse. Mesure ce qui secoue la voiture.
func _parcours(m: Node, car_id: String) -> void:
	var p = m.player
	for c in m.cars:
		if c != p:
			_put(m, c, -84.0 + 3.5 * m.cars.find(c), -59.0, 0.0, 0.0)
			c.hold = true
			c.freeze = true
			c.global_position.y = -40.0
	_put(m, p, PARCOURS[0][0], PARCOURS[0][1], 0.0, 6.0)
	var k := 1
	var air := 0
	var airmax := 0
	var run_ := 0
	var hmax := 0.0
	var tilt := 0.0
	var vmax := 0.0
	var gmax := 0.0
	var n := 0
	var stuck := 0
	var worst := ""
	var pv := Vector3.ZERO
	var back := 0
	var still := 0
	var backs := 0
	while k < PARCOURS.size() and n < 6000:
		var pos: Vector3 = p.global_position
		var t := Vector2(PARCOURS[k][0], PARCOURS[k][1])
		var d := t - Vector2(pos.x, pos.z)
		if d.length() < 7.0:
			k += 1
			continue
		var f: Vector3 = p.global_basis.z
		var e := wrapf(atan2(d.x, d.y) - atan2(f.x, f.z), -PI, PI)
		var sp: float = p.linear_velocity.length()
		for a in ["accelerate", "brake", "steer_left", "steer_right"]:
			Input.action_release(a)
		if absf(e) > 0.06:
			Input.action_press("steer_left" if e > 0.0 else "steer_right", clampf(absf(e) * 2.2, 0.0, 1.0))
		# Freine comme un joueur : la vitesse au point suivant dépend de l'angle du virage qui y commence.
		var vc := 26.0
		if k + 1 < PARCOURS.size():
			var d2 := Vector2(PARCOURS[k + 1][0], PARCOURS[k + 1][1]) - t
			vc = maxf(9.0, 26.0 - 17.0 * minf(1.0, absf(d.angle_to(d2)) / 1.5))
		if back > 0:
			back -= 1
			Input.action_release("steer_left")
			Input.action_release("steer_right")
			Input.action_press("steer_right" if e > 0.0 else "steer_left")
			Input.action_press("brake")
		elif sp > sqrt(vc * vc + 12.0 * maxf(0.0, d.length() - 7.0)) or (absf(e) > 0.7 and sp > 11.0):
			Input.action_press("brake")
		else:
			Input.action_press("accelerate")
		still = still + 1 if sp < 0.8 and back == 0 else 0
		if still > 60:
			still = 0
			back = 75
			backs += 1
		await physics_frame
		n += 1
		var h: float = p.global_position.y - m.arena.height_at(p.global_position.x, p.global_position.z)
		if h > 0.45:
			air += 1
			run_ += 1
			if run_ > airmax:
				airmax = run_
				worst = "(%.0f ; %.0f)" % [p.global_position.x, p.global_position.z]
		else:
			run_ = 0
		hmax = maxf(hmax, h)
		tilt = maxf(tilt, rad_to_deg(acos(clampf(p.global_basis.y.y, -1.0, 1.0))))
		vmax = maxf(vmax, p.linear_velocity.length())
		gmax = maxf(gmax, absf(p.linear_velocity.y - pv.y) * 60.0 / 9.81)
		pv = p.linear_velocity
		if sp < 0.8 and n > 60:
			stuck += 1
	for a in ["accelerate", "brake", "steer_left", "steer_right"]:
		Input.action_release(a)
	print("PARCOURS voiture=%s points=%d/%d duree=%.1f s vmax=%.1f m/s en_l_air=%.2f s plus_long=%.2f s en %s hauteur_max=%.2f assiette_max=%.0f deg choc_vertical=%.1f g arret=%d marches_arriere=%d pv=%.0f" % [car_id, k, PARCOURS.size(), n / 60.0, vmax, air / 60.0, airmax / 60.0, worst, hmax, tilt, gmax, stuck, backs, p.hp])
	for c in m.cars:
		c.freeze = false


## 20 s de jeu : les IA poursuivent, le joueur est confié à une IA lui aussi.
func _partie(m: Node, prefix: String) -> void:
	var ar = m.arena
	m.player.ai = load("res://scripts/ai/ai_driver.gd").new(m.player, ar, "medium")
	_csv = FileAccess.open("%s_partie.csv" % prefix, FileAccess.WRITE)
	_csv.store_line("t,voiture,type,x,z,v,hauteur")
	var last := {}
	var stuck := {}
	var hmax := 0.0
	var outs := 0
	var hits := 0
	var zone := {"cuvette": 0, "mais": 0, "boucle": 0}
	var hp0 := 0.0
	for c in m.cars:
		last[c] = c.global_position
		stuck[c] = 0
		hp0 += c.hp
	for f in 1200:
		m.player.ai.think(m.cars, 1.0 / 60.0)
		await physics_frame
		for i in m.cars.size():
			var c = m.cars[i]
			if not is_instance_valid(c) or not c.alive:
				continue
			var p: Vector3 = c.global_position
			var h: float = p.y - ar.height_at(p.x, p.z)
			hmax = maxf(hmax, h)
			if ar.sdf(p.x, p.z) > 0.5:
				outs += 1
			if f % 12 == 0:
				_csv.store_line("%.2f,%d,%s,%.2f,%.2f,%.1f,%.2f" % [f / 60.0, i, c.type_id, p.x, p.z, c.linear_velocity.length(), h])
				zone["cuvette" if Vector2(p.x / 50.0, p.z / 33.0).length() < 1.0 else "boucle" if ar.sdf(p.x, p.z) > -14.0 else "mais"] += 1
			if f % 240 == 239:
				if p.distance_to(last[c]) < 1.0:
					stuck[c] += 1
				last[c] = p
	_csv.close()
	m.player.ai = null
	var alive := 0
	var hp1 := 0.0
	var st := 0
	for c in m.cars:
		if is_instance_valid(c):
			alive += 1 if c.alive else 0
			hp1 += maxf(0.0, c.hp)
			st += stuck.get(c, 0)
	print("PARTIE voitures=%d vivantes=%d arrets_4s=%d sorties=%d hauteur_max=%.2f pv_perdus=%.0f presence=%s" % [m.cars.size(), alive, st, outs, hmax, hp0 - hp1, str(zone)])
