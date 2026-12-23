extends SceneTree
## Météo et ciel de chaque arène : état obtenu selon les réglages du joueur, captures en caméra de jeu, temps d'image.
## Pendant web : meteo_web.js (mêmes vues, mêmes voitures).
## Usage (affichage virtuel, rendu logiciel) :
##   xvfb-run -a godot --rendering-method mobile --rendering-driver vulkan --path . --script tools/regression/meteo.gd -- <qualité 0-3> <préfixe> <arène> <vues> [images_mesurées] [largeur]
##   godot --headless --path . --script tools/regression/meteo.gd -- 2 - <arène> -      (l'état seul, sans image)
## Vues, séparées par des virgules : une clé de POSES (voiture lancée une demi-seconde, caméra de poursuite), une clé de
## CAMS (caméra libre), « depart » (la voiture à sa place de départ). « - » : aucune.
## NUIT=1, TEMPS=auto|clear|cloudy|rain|storm|fog : réglages Heure et Météo du joueur. FIGE=1 : voitures à l'arrêt pour
## la mesure. ADV=n : adversaires (7 par défaut). Graine 4242. La ligne ETAT donne heure, temps, nuages, pluie, brouillard,
## sol mouillé, photo du ciel et texte affiché en jeu ; FIN : tout est fait (le rendu logiciel peut se figer en quittant).

## Voiture du joueur : [x, z, cap, vitesse m/s] ; cap 0 = vers +z (sud), PI = nord, PI/2 = est, -PI/2 = ouest.
const POSES := {
	0: {"nord": [0.0, 30.0, PI, 14.0], "ouest": [40.0, 0.0, -PI * 0.5, 14.0]},
	1: {"nord": [0.0, 30.0, PI, 14.0], "ouest": [30.0, 0.0, -PI * 0.5, 14.0]},
	2: {"arche": [-30.0, 10.0, -PI * 0.5, 14.0], "esplanade": [-34.0, 14.0, PI * 0.5, 14.0]},
	3: {"nord": [0.0, 20.0, PI, 10.0], "ouest": [30.0, 0.0, -PI * 0.5, 10.0]},
	5: {"ouest": [34.0, 6.0, -PI * 0.5, 12.0], "est": [-6.0, 5.0, PI * 0.5, 12.0], "nord": [8.0, 26.0, PI, 12.0], "sud": [-6.0, -26.0, 0.0, 12.0], "no": [30.0, 26.0, -2.2, 12.0]},
	6: {"nord": [0.0, 30.0, PI, 12.0], "ouest": [40.0, 0.0, -PI * 0.5, 12.0]},
	7: {"boulevard": [-46.0, 0.0, PI * 0.5, 12.0], "couchant": [-8.0, 2.0, -PI * 0.5, 12.0], "place": [-14.0, 10.0, 1.9, 10.0], "rue_nord": [-34.0, -39.5, PI * 0.5, 12.0], "ceinture": [-63.0, 28.0, PI, 12.0]},
	8: {"nord": [0.0, 30.0, PI, 14.0], "ouest": [40.0, 0.0, -PI * 0.5, 14.0]},
}
const CAMS := {
	5: {"entree": [Vector3(54.0, 3.2, -9.0), Vector3(78.0, 2.6, 1.0)], "large": [Vector3(-58.0, 6.0, 22.0), Vector3(60.0, 3.5, -2.0)],
		"couchant": [Vector3(40.0, 4.0, 14.0), Vector3(-60.0, 7.0, -10.0)], "aerien": [Vector3(66.0, 42.0, 52.0), Vector3(0.0, -4.0, 0.0)]},
	7: {"cine": [Vector3(-8.0, 2.2, 3.0), Vector3(23.0, 7.0, 0.0)], "large": [Vector3(-22.0, 9.0, 15.0), Vector3(14.0, 4.0, -2.0)],
		"rue2": [Vector3(-30.0, 1.5, 39.0), Vector3(40.0, 3.5, 39.5)], "toits": [Vector3(-75.0, 30.0, 50.0), Vector3(10.0, 5.0, 0.0)],
		"apercu": [Vector3(-47.0, 31.0, 2.5), Vector3(12.0, 2.0, 0.0)], "ouest_haut": [Vector3(16.0, 7.0, 3.0), Vector3(-70.0, 11.0, 0.0)]},
}


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	var quality := int(args[0])
	var prefix := String(args[1])
	var kind := int(args[2])
	var views := String(args[3]).split(",", false)
	var n_time := int(args[4]) if args.size() > 4 else 0
	var w := int(args[5]) if args.size() > 5 else 960
	root.size = Vector2i(w, w * 9 / 16)
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	save.data["quality"] = load("res://scripts/core/quality.gd").preset(quality)
	save.data["prefs"]["night"] = OS.get_environment("NUIT") == "1"
	save.data["prefs"]["weather"] = OS.get_environment("TEMPS") if OS.get_environment("TEMPS") != "" else "auto"
	var main := load("res://scripts/main.gd")
	main.no_save = true
	main.skip_menu = true
	main.player_car = "jp"
	main.game_mode = "classic"
	main.arena_kind = kind
	main.opponents = int(OS.get_environment("ADV")) if OS.get_environment("ADV") != "" else 7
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
	_state(m, kind, "au départ")
	for c in m.cars:
		c.hold = c != m.player
	for v in views:
		if v == "-":
			continue
		var cam: Camera3D = m.cam
		if (CAMS.get(kind, {}) as Dictionary).has(v):
			cam = Camera3D.new()
			m.add_child(cam)
			cam.fov = 62.0
			cam.far = 600.0
			cam.look_at_from_position(CAMS[kind][v][0], CAMS[kind][v][1], Vector3.UP)
			cam.reset_physics_interpolation()
			cam.make_current()
		elif v != "depart":
			if not (POSES.get(kind, {}) as Dictionary).has(v):
				print("VUE INCONNUE ", v)
				continue
			await _pose(m, POSES[kind][v])
		await _shoot(m, "%s_%s.png" % [prefix, v])
		m.cam.make_current()
	if n_time > 0:
		await _time(m, n_time, quality)
	print("FIN")
	unload_current_scene()
	await process_frame
	await process_frame
	quit()


## État de la météo, tel que le jeu l'applique.
func _state(m: Node, kind: int, label: String) -> void:
	var w = m.weather
	var hud := load("res://scripts/ui/hud.gd")
	print("ETAT %s arene=%d nuit=%s temps=%s nuages=%.2f pluie=%.2f brouillard=%.2f mouille=%.2f fixe=%s ciel=%s texte=%s" % [label, kind, w.night, w.kind, w.c, w.r, w.f, w.wet,
		w._fixed, w._sky_names()[0], hud.weather_text(w, m.arena)])


## Voiture menée à vitesse constante pendant une seconde et demie : la caméra de poursuite se cale derrière elle.
func _pose(m: Node, p: Array) -> void:
	var car = m.player
	var dir := Vector3(sin(p[2]), 0.0, cos(p[2]))
	for i in 90:
		var q := Vector3(p[0], 0.0, p[1]) + dir * float(p[3]) * (i - 89) / 60.0
		q.y = m.arena.height_at(q.x, q.z) + 0.55
		car.global_transform = Transform3D(Basis(Vector3.UP, p[2]), q)
		car.linear_velocity = dir * float(p[3])
		car.angular_velocity = Vector3.ZERO
		if i == 0:
			car.reset_physics_interpolation()
		await physics_frame


func _shoot(m: Node, path: String) -> void:
	paused = true
	RenderingServer.render_loop_enabled = true
	for i in 3:
		await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(path)
	RenderingServer.render_loop_enabled = false
	paused = false
	print("CAPTURE ", path.get_file())


func _time(m: Node, n: int, quality: int) -> void:
	if OS.get_environment("FIGE") == "1":
		for c in m.cars:
			c.hold = true
	RenderingServer.render_loop_enabled = true
	for i in 6:
		await RenderingServer.frame_post_draw
	var ms := PackedFloat32Array()
	var last := Time.get_ticks_usec()
	for i in n:
		await RenderingServer.frame_post_draw
		var t := Time.get_ticks_usec()
		ms.append((t - last) / 1000.0)
		last = t
	var s := 0.0
	for v in ms:
		s += v
	ms.sort()
	print("TEMPS_IMAGE_MS q=%d moyenne %.0f mediane %.0f pire %.0f appels %d primitives %d" % [quality, s / n, ms[n / 2], ms[n - 1],
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)])
	RenderingServer.render_loop_enabled = false
