extends SceneTree
## Captures de comparaison de la Clairière (avant / après une passe de décor), dans Godot avec affichage.
## Scénario fixe : huit voitures (x4 joueur), Classique, jour, temps dégagé, graine 4242, 1280 x 720.
## Quatre vues : départ (poursuite, compte à rebours fini), poursuite après 3 s d'accélération,
## cockpit au même instant, puis virage à gauche pied au plancher pendant 4 s (poursuite). Mesure le
## chargement, le temps par image (90 images en ligne droite, 240 en virage) et les à-coups (images
## de plus de deux fois la médiane).
## Usage (racine du projet, après un import) :
##   xvfb-run -a godot --rendering-driver opengl3 --fixed-fps 60 --path . -s tools/regression/clairiere_shots.gd -- <qualité 0-3> <dossier> <étiquette>
## Sorties : <dossier>/godot_<étiquette>_q<qualité>_{depart,poursuite,cockpit,virage}.png et une ligne « CLAIRIERE … » (mesures).

const SIZE := Vector2i(1280, 720)


func _initialize() -> void:
	run.call_deferred()


func _shot(path: String) -> void:
	for i in 3:
		await process_frame
	await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	if img.get_size() != SIZE:
		img.resize(SIZE.x, SIZE.y, Image.INTERPOLATE_LANCZOS)
	assert(img.save_png(path) == OK)
	print("capture ", path)


func run() -> void:
	var args := OS.get_cmdline_user_args()
	var q := int(args[0])
	var out: String = args[1]
	var tag: String = args[2]
	DisplayServer.window_set_size(SIZE)
	root.size = SIZE
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	save.data["quality"] = load("res://scripts/core/quality.gd").preset(q)
	var prefs: Dictionary = save.data["prefs"]
	prefs["night"] = false
	prefs["weather"] = "clear"
	var main := load("res://scripts/main.gd")
	main.no_save = true
	main.skip_menu = true
	main.player_car = "x4"
	main.game_mode = "classic"
	main.arena_kind = 1
	main.opponents = 7
	var t0 := Time.get_ticks_msec()
	change_scene_to_file("res://scenes/main.tscn")
	await scene_changed
	seed(4242)
	var m = current_scene
	while m.state != 2:
		await physics_frame
		if Time.get_ticks_msec() - t0 > 2400000:
			push_error("délai dépassé")
			quit(1)
			return
	var load_s := (Time.get_ticks_msec() - t0) / 1000.0
	for node in m.get_children():
		if node is CanvasLayer:
			node.visible = false
	var base := "%s/godot_%s_q%d_" % [out, tag, q]
	await _shot(base + "depart.png")
	Input.action_press("accelerate")
	var times: Array[float] = []
	var last := Time.get_ticks_usec()
	for i in 180:
		await process_frame
		var now := Time.get_ticks_usec()
		if i >= 90:
			times.append((now - last) / 1000.0)
		last = now
	Input.action_release("accelerate")
	await _shot(base + "poursuite.png")
	var mode0: int = m.cam.mode
	m.cam.mode = 3
	m.player.set_interior_visible(true)
	await _shot(base + "cockpit.png")
	m.cam.mode = mode0
	m.player.set_interior_visible(false)
	Input.action_press("accelerate")
	Input.action_press("steer_left")
	var turn: Array[float] = []
	last = Time.get_ticks_usec()
	for i in 240:
		await process_frame
		var now := Time.get_ticks_usec()
		turn.append((now - last) / 1000.0)
		last = now
	Input.action_release("steer_left")
	Input.action_release("accelerate")
	await _shot(base + "virage.png")
	turn.sort()
	var med := turn[turn.size() / 2]
	var jerks := turn.filter(func(v: float) -> bool: return v > 2.0 * med).size()
	var ttot := 0.0
	for t in turn:
		ttot += t
	times.sort()
	var tot := 0.0
	for t in times:
		tot += t
	print("CLAIRIERE %s q%d chargement %.1f s · image moyenne %.1f ms · p95 %.1f ms · max %.1f ms" % [tag, q, load_s,
		tot / times.size(), times[int(times.size() * 0.95)], times[times.size() - 1]])
	print("CLAIRIERE %s q%d virage : image moyenne %.1f ms · médiane %.1f ms · p95 %.1f ms · max %.1f ms · à-coups %d/240" % [tag, q,
		ttot / turn.size(), med, turn[int(turn.size() * 0.95)], turn[turn.size() - 1], jerks])
	unload_current_scene()
	await process_frame
	quit()
