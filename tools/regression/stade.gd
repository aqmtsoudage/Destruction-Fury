extends SceneTree
## Stade : captures, départ groupé, croisement, choc près du muret, partie d'essai et temps d'image.
## Même caméra, même graine, mêmes voitures d'une version à l'autre (banc jumeau : tools/regression/stade_web.py).
## Usage (affichage virtuel, rendu logiciel) :
##   xvfb-run -a godot --rendering-driver opengl3 --path . --script tools/regression/stade.gd -- <qualité 0-3> <nuit 0|1> <préfixe> <vues> [images_mesurées]
## Vues (séparées par des virgules) :
##   ensemble (vue d'ensemble, cadrage fixe), aerien (vue de dessus, sol), repere (au ras du capot vers la tribune
##   principale), tunnel (vers le tunnel des stands), virage (virage est), technique (zone technique),
##   depart (pendant le compte à rebours : les voitures sur leurs places), poursuite (caméra basse), cockpit,
##   peloton (3 s après le départ, vue haute : bilan PELOTON), croisement (le joueur sur la ligne extérieure,
##   un adversaire qui coupe par l'intérieur : bilan CROISEMENT), muret (deux voitures lancées contre le muret
##   nord : captures 0,4 s et 1,5 s après le choc, bilan MURET), partie (20 s de jeu des IA : bilan PARTIE, capture
##   <préfixe>_enpartie.png en poursuite à 10 s). STADE_HIDE=haze : sans le voile de poussière (mesure de son coût).
## Le départ groupé (peloton) abîme le joueur : le lancer dans une exécution à part de croisement et muret.
## Huit voitures, graine 4242, 960 x 540, météo « soleil » ; véhicule du joueur : jp, ou STADE_CAR (ex. ht, petite voiture) ;
## STADE_ARENA=n : une autre arène, pour vérifier qu'elle n'a pas changé (vues libres seulement). Avec un dernier argument N, mesure les N images
## suivantes (ms/image, rendu logiciel Mesa llvmpipe : valable en relatif avant / après, pas en valeur absolue).

const SIZE := Vector2i(960, 540)
## Positions des caméras libres : [position, point visé] (repère monde, y vers le haut).
const CAMS := {
	"ensemble": [Vector3(-40.0, 58.0, -78.0), Vector3(4.0, 0.0, 4.0)],
	"aerien": [Vector3(0.0, 175.0, -0.1), Vector3(0.0, 0.0, 0.0)],
	"repere": [Vector3(-6.0, 1.15, 8.0), Vector3(0.0, 6.0, 70.0)],
	"tunnel": [Vector3(14.0, 2.4, 40.0), Vector3(0.0, 2.5, 62.0)],
	"virage": [Vector3(42.0, 2.2, -10.0), Vector3(80.0, 3.0, 30.0)],
	"technique": [Vector3(-30.0, 9.0, 48.0), Vector3(-6.0, 1.0, 80.0)],
	"bouche": [Vector3(0.0, 3.6, 42.0), Vector3(0.0, 3.4, 70.0)],
}


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	var quality := int(args[0])
	var night := args[1] == "1"
	var prefix := String(args[2])
	var views := String(args[3]).split(",")
	var n_time := int(args[4]) if args.size() > 4 else 0
	root.size = SIZE
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	save.data["quality"] = load("res://scripts/core/quality.gd").preset(quality)
	save.data["prefs"]["night"] = night
	save.data["prefs"]["weather"] = "clear"
	var main := load("res://scripts/main.gd")
	main.no_save = true
	main.skip_menu = true
	main.player_car = OS.get_environment("STADE_CAR") if OS.has_environment("STADE_CAR") else "jp"
	main.game_mode = "classic"
	main.arena_kind = int(OS.get_environment("STADE_ARENA")) if OS.has_environment("STADE_ARENA") else 0
	main.opponents = 7
	seed(4242)
	var t_load := Time.get_ticks_msec()
	change_scene_to_file("res://scenes/main.tscn")
	await scene_changed
	var m = current_scene
	var waited := 0
	while m.state != 2 and waited < 3600:
		await physics_frame
		waited += 1
	assert(m.state == 2 and m.cars.size() == 8)
	print("CHARGEMENT_S %.1f (scène jusqu'au compte à rebours, llvmpipe)" % ((Time.get_ticks_msec() - t_load) / 1000.0))
	var ids: Array[String] = []
	for c in m.cars:
		ids.append("%s(%s)" % [c.type_id, VehicleTypes.TYPES[c.type_id]["cat"]])
	print("VEHICULES ", ", ".join(ids))
	var player = m.player
	var free: Camera3D = _free_cam(m)
	# STADE_HIDE=haze : sans le voile de poussière (mesure de son coût).
	var deco = m.arena.decor
	if OS.get_environment("STADE_HIDE").contains("haze") and deco.get("stade") != null:
		for h in deco.stade._haze:
			h.visible = false
	if "depart" in views:
		_aim(free, Vector3(0.0, 7.0, -47.0), Vector3(0.0, 0.0, 0.0))
		await _shoot(m, free, "%s_depart.png" % prefix)
	if "peloton" in views:
		# Départ groupé : toutes les voitures foncent 3 s ; bilan des contacts avec le muret et des voitures
		# sorties ou retournées, capture d'en haut.
		Input.action_press("accelerate")
		var walls := 0
		var flips := 0
		for i in 180:
			await physics_frame
			for c in m.cars:
				var p: Vector3 = c.global_position
				if m.arena.sdf(p.x, p.z) > -2.2:
					walls += 1
				if c.global_basis.y.y < 0.2:
					flips += 1
		Input.action_release("accelerate")
		_aim(free, Vector3(0.0, 62.0, -70.0), Vector3(0.0, 0.0, 0.0))
		await _shoot(m, free, "%s_peloton.png" % prefix)
		print("PELOTON images_pres_du_muret=%d images_retournees=%d" % [walls, flips])
	Input.action_press("accelerate")
	for i in 90:
		await physics_frame
	Input.action_release("accelerate")
	for v in views:
		if v in ["depart", "peloton", "croisement", "muret", "partie"]:
			continue
		if v == "poursuite" or v == "cockpit":
			m.cam.mode = 0 if v == "poursuite" else 2
			m.cam.next_mode()
			for i in 6:
				await process_frame
			await _shoot(m, m.cam, "%s_%s.png" % [prefix, v])
			if v == "cockpit":
				m.cam.next_mode()
				m.cam.next_mode()
			continue
		_aim(free, CAMS[v][0], CAMS[v][1])
		await _shoot(m, free, "%s_%s.png" % [prefix, v])
	if "croisement" in views:
		await _croisement(m, prefix)
	if "muret" in views:
		await _muret(m, prefix)
	if "partie" in views:
		await _partie(m, prefix)
	if n_time > 0:
		paused = false
		m.cam.mode = 0
		m.cam.next_mode()
		m.cam.make_current()
		for i in 10:
			await RenderingServer.frame_post_draw
		var t0 := Time.get_ticks_usec()
		var dts: Array[float] = []
		var tp := t0
		for i in n_time:
			await RenderingServer.frame_post_draw
			var tn := Time.get_ticks_usec()
			dts.append((tn - tp) / 1000.0)
			tp = tn
		var ms := (Time.get_ticks_usec() - t0) / 1000.0 / n_time
		dts.sort()
		print("TEMPS_IMAGE_MS %.1f (%d images, llvmpipe, q=%d nuit=%s) max %.1f p90 %.1f" % [ms, n_time, quality, night, dts[-1], dts[int(dts.size() * 0.9)]])
		print("DESSIN appels=%d primitives=%d objets=%d memoire_video_Mo=%.0f" % [Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME), Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME), Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0])
	unload_current_scene()
	await process_frame
	await process_frame
	quit()


## Place une voiture (cap h : 0 = vers +z) à la vitesse v (m/s).
func _put(c: Node, x: float, z: float, h: float, v: float, ar: Node) -> void:
	c.global_transform = Transform3D(Basis(Vector3.UP, h), Vector3(x, ar.height_at(x, z) + 0.4, z))
	c.linear_velocity = Vector3(sin(h), 0.0, cos(h)) * v
	c.angular_velocity = Vector3.ZERO
	c.reset_physics_interpolation()


## Croisement : le joueur roule sur la ligne extérieure (virage relevé sud, vers +x), un adversaire coupe par
## l'intérieur vers le muret sud ; capture en poursuite quand leurs trajectoires se croisent.
func _croisement(m: Node, prefix: String) -> void:
	var p = m.player
	var o = m.cars[1]
	_put(p, -34.0, -48.5, PI * 0.5, 17.0, m.arena)
	_put(o, -4.0, -18.0, PI, 10.0, m.arena)
	m.cam.mode = 0
	m.cam.next_mode()
	paused = false
	Input.action_press("accelerate")
	var dmin := 1e9
	for i in 150:
		await physics_frame
		dmin = minf(dmin, p.global_position.distance_to(o.global_position))
		if i == 95:
			await _shoot(m, m.cam, "%s_croisement.png" % prefix, false)
	Input.action_release("accelerate")
	print("CROISEMENT distance_min=%.1f joueur=%s adversaire=%s" % [dmin, str(p.global_position), str(o.global_position)])


## Choc près du muret : le joueur et un adversaire lancés côte à côte vers le muret nord (14 m/s) ; captures 0,4 s
## et 1,5 s après le contact pour juger la reprise de visibilité dans la poussière. Bilan MURET.
func _muret(m: Node, prefix: String) -> void:
	var p = m.player
	var o = m.cars[2]
	_put(p, 8.0, 26.0, 0.0, 14.0, m.arena)
	_put(o, 13.0, 25.0, -0.15, 14.0, m.arena)
	m.cam.mode = 0
	m.cam.next_mode()
	paused = false
	Input.action_press("accelerate")
	var hit := -1
	var ymax := 0.0
	for i in 300:
		await physics_frame
		var q: Vector3 = p.global_position
		ymax = maxf(ymax, q.y - m.arena.height_at(q.x, q.z))
		if hit < 0 and m.arena.sdf(q.x, q.z) > -2.6:
			hit = i
		if hit >= 0 and i == hit + 24:
			Input.action_release("accelerate")
			await _shoot(m, m.cam, "%s_muret_04.png" % prefix, false)
		if hit >= 0 and i == hit + 90:
			await _shoot(m, m.cam, "%s_muret_15.png" % prefix, false)
			break
	Input.action_release("accelerate")
	print("MURET contact_image=%d haut_max=%.2f joueur=%s pv=%.1f" % [hit, ymax, str(p.global_position), p.hp])


## Photographie la caméra donnée (jeu en pause pour une vue fixe, sinon en marche).
func _shoot(m: Node, cam: Camera3D, path: String, pause := true) -> void:
	if pause:
		paused = true
	for node in m.get_children():
		if node is CanvasLayer:
			node.visible = false
	cam.make_current()
	for i in 3:
		await RenderingServer.frame_post_draw
	assert(root.get_texture().get_image().save_png(path) == OK)
	print("CAPTURE ", path)
	if pause:
		paused = false


func _free_cam(m: Node) -> Camera3D:
	var v := Camera3D.new()
	m.add_child(v)
	v.fov = 62.0
	v.near = 0.1
	v.far = 900.0
	return v


func _aim(v: Camera3D, pos: Vector3, target: Vector3) -> void:
	v.global_position = pos
	v.look_at(target, Vector3.UP)


## Partie d'essai : 20 s de jeu des IA (le joueur roule tout droit puis tourne). Bilan : voitures bloquées (moins de
## 1 m parcouru en 4 s), sorties du terrain, hauteur maximale du châssis, voitures encore en course.
func _partie(m: Node, prefix := "") -> void:
	paused = false
	var ar = m.arena
	var n: int = m.cars.size()
	var last: Array = []
	var stuck: Array = []
	var maxy := 0.0
	var haut_ou := ""
	var outs := 0
	for c in m.cars:
		last.append(c.global_position)
		stuck.append(0)
	Input.action_press("accelerate")
	for f in 1200:
		if f == 600 and prefix != "":
			m.cam.mode = 0
			m.cam.next_mode()
			await _shoot(m, m.cam, "%s_enpartie.png" % prefix, false)
		if f == 300:
			Input.action_press("steer_left")
		if f == 420:
			Input.action_release("steer_left")
		await physics_frame
		for i in n:
			var c = m.cars[i]
			if not is_instance_valid(c):
				continue
			var p: Vector3 = c.global_position
			if p.y - ar.height_at(p.x, p.z) > maxy:
				maxy = p.y - ar.height_at(p.x, p.z)
				haut_ou = "%s (%.0f ; %.0f) image %d" % [c.type_id, p.x, p.z, f]
			if ar.sdf(p.x, p.z) > 0.5:
				outs += 1
			if f % 240 == 239:
				if p.distance_to(last[i]) < 1.0 and c.alive:
					stuck[i] += 1
				last[i] = p
	Input.action_release("accelerate")
	var alive := 0
	for c in m.cars:
		if is_instance_valid(c) and c.alive:
			alive += 1
	print("PARTIE voitures=%d vivantes=%d bloquees_4s=%s sorties=%d haut_max=%.2f (%s)" % [n, alive, str(stuck), outs, maxy, haut_ou])
