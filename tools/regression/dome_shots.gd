extends SceneTree
## Captures et mesures du Dôme (avant / après une passe sur le sable et les ornières), dans Godot avec affichage.
## Scénario fixe : huit voitures (x4 joueur), Classique, jour, temps dégagé, graine 4242, 1280 x 720.
## Vues : départ (poursuite), poursuite après 3 s d'accélération, cockpit au même instant, virage à gauche
## pied au plancher pendant 4 s, rasante (caméra à 0,5 m du sol, en travers de l'ornière laissée par la roue
## arrière droite du joueur au départ), aérienne, mobilier (bottes et plots, Dôme seulement) ; puis, si <sim_s> > 0, match d'IA (joueur confié à l'IA) et de
## nouveau aérienne et rasante (suffixe _fin). Mesure le chargement, le temps par image (90 images en ligne
## droite, 240 en virage), les à-coups (images de plus de deux fois la médiane), les commandes de dessin, le
## mobilier et les corps physiques au départ, et
## pendant le match d'IA les demi-secondes passées à l'arrêt (voitures vivantes sous 0,6 m/s, comme city.gd).
## Usage (racine du projet, après un import) :
##   xvfb-run -a godot --rendering-driver opengl3 --fixed-fps 60 --path . -s tools/regression/dome_shots.gd -- <qualité 0-3> <dossier> <étiquette> [sim_s] [nuit 0|1] [arène] [pas]
## [nuit] n'agit qu'au Stade, à la Clairière et au Parking (lumière unique ailleurs).
## [pas] « parallaxe,ombre » (par exemple 8,4) force la technique d'ornière du Dôme quel que soit le niveau, pour
## comparer à qualité égale les normales seules (0,0) et la parallaxe courte avec ombre propre.
## Sorties : <dossier>/godot_<étiquette>_q<qualité>_{depart,poursuite,cockpit,virage,rasante,mobilier,aerien,aerien_fin,rasante_fin}.png
## et des lignes « DOME … » (mesures). [arène] (3 par défaut) sert à contrôler qu'une autre arène n'a pas changé.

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
	var sim_s := float(args[3]) if args.size() > 3 else 0.0
	var night := args.size() > 4 and args[4] == "1"
	var kind := int(args[5]) if args.size() > 5 else 3
	var pas: String = args[6] if args.size() > 6 else ""
	DisplayServer.window_set_size(SIZE)
	root.size = SIZE
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	save.data["quality"] = load("res://scripts/core/quality.gd").preset(q)
	var prefs: Dictionary = save.data["prefs"]
	prefs["night"] = night
	prefs["weather"] = "clear"
	var main := load("res://scripts/main.gd")
	main.no_save = true
	main.skip_menu = true
	main.player_car = "x4"
	main.game_mode = "classic"
	main.arena_kind = kind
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
	if pas != "" and m.arena.ground_mat:
		m.arena.ground_mat.set_shader_parameter("rut_steps", int(pas.get_slice(",", 0)))
		m.arena.ground_mat.set_shader_parameter("sh_steps", int(pas.get_slice(",", 1)))
		tag += "_p" + pas.replace(",", "-")
	for node in m.get_children():
		if node is CanvasLayer:
			node.visible = false
	var base := "%s/godot_%s_q%d_" % [out, tag, q]
	# Mobilier (accessoires renversables) et corps physiques de la scène, au départ.
	var np := 0
	var nb := 0
	var sx := 0.0
	var sz := 0.0
	if m.arena.props:
		for ch in m.arena.props.get_children():
			if ch is RigidBody3D:
				np += 1
				nb += 1 if ch.get("bale") else 0
				sx += absf(ch.position.x)
				sz += absf(ch.position.z)
	var bodies := [0, 0, 0]
	var todo: Array[Node] = [m]
	while not todo.is_empty():
		var nd: Node = todo.pop_back()
		if nd is RigidBody3D:
			bodies[0] += 1
		elif nd is StaticBody3D:
			bodies[1] += 1
		elif nd is CollisionObject3D:
			bodies[2] += 1
		todo.append_array(nd.get_children())
	print("DOME %s q%d mobilier %d (dont %d qui éclatent) · somme |x| %.1f · somme |z| %.1f · corps rigides %d · statiques %d · autres %d" % [
		tag, q, np, nb, sx, sz, bodies[0], bodies[1], bodies[2]])
	await _shot(base + "depart.png")
	var xf0: Transform3D = m.player.global_transform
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
	var p1: Vector3 = m.player.global_position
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
	# Vues libres : rasante en travers de la trace de départ, puis aérienne.
	var free := Camera3D.new()
	m.add_child(free)
	free.fov = 62.0
	free.near = 0.05
	free.far = 600.0
	var fwd: Vector3 = p1 - xf0.origin
	fwd.y = 0.0
	fwd = fwd.normalized()
	var right := fwd.cross(Vector3.UP)
	var w: Dictionary = m.player.wheels[3]
	var rut_p: Vector3 = xf0.origin + fwd * 7.0 + right * absf(float(w["x"]))
	var views := {"rasante": [rut_p + right * 2.2 - fwd * 1.2, rut_p + fwd * 0.6], "aerien": [Vector3(0.0, 86.0, 58.0), Vector3(0.0, 0.0, 4.0)],
		"mobilier": [Vector3(-37.0, 2.2, 15.0), Vector3(-29.0, 0.3, 8.4)]}
	var free_shot := func(v: String, suf: String) -> void:
		var a: Array = views[v]
		var pos: Vector3 = a[0]
		var tgt: Vector3 = a[1]
		if v == "rasante":
			pos.y = m.arena.ground_y(pos.x, pos.z, 50.0) + 0.5
			tgt.y = m.arena.ground_y(tgt.x, tgt.z, 50.0)
		free.global_position = pos
		free.look_at(tgt, Vector3.UP)
		free.make_current()
		# Vue aérienne : le toit du Dôme (tout ce qui commence à plus de 13 m) est masqué le temps de la capture.
		var hid: Array = []
		if v == "aerien":
			for n: Node in m.arena.find_children("*", "VisualInstance3D", true, false):
				var vi := n as VisualInstance3D
				if vi.visible and (vi.global_transform * vi.get_aabb()).position.y > 13.0:
					vi.visible = false
					hid.append(vi)
		await _shot(base + v + suf + ".png")
		for vi: VisualInstance3D in hid:
			vi.visible = true
	# Dôme : carte de profondeur des ornières au départ (lignes de course), pour la comparer au jeu web et à Python.
	var dep: Variant = m.arena.marks.get("dep")
	if dep is PackedByteArray and (dep as PackedByteArray).size() > 0:
		Image.create_from_data(m.arena.marks.dw, m.arena.marks.dh, false, Image.FORMAT_R8, m.arena.marks._dep0).save_png(base + "profondeur.png")
	await free_shot.call("rasante", "")
	if kind == 3:
		await free_shot.call("mobilier", "")      # bottes et plots sur le sable (test de valeurs, tools/regression/dome_values.py)
	await free_shot.call("aerien", "")
	print("DOME %s q%d dessins %d · primitives %d (vue aérienne)" % [tag, q,
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)])
	# Coupe en travers de l'ornière de départ : profondeur lue par la physique (Arena.rut_at), tous les 5 cm.
	var cut := PackedStringArray()
	for i in 25:
		var cp := rut_p + right * (i - 12) * 0.05
		cut.append("%.3f" % m.arena.rut_at(cp.x, cp.z))
	print("DOME %s q%d coupe rut_at (m, -0,6 à +0,6 m) : %s" % [tag, q, " ".join(cut)])
	m.cam.make_current()
	if sim_s > 0.0:
		var AI = load("res://scripts/ai/ai_driver.gd")
		m.player.ai = AI.new(m.player, m.arena, "medium")
		m.player.is_player = false
		var still := 0
		var steps := int(sim_s * 60.0)
		for i in steps:
			await physics_frame
			if i % 30 == 0:
				for c in m.cars:
					if c.alive and c.linear_velocity.length() < 0.6:
						still += 1
		print("DOME %s q%d match d'IA %.0f s : arrêts %d demi-secondes · vivantes %d/%d" % [tag, q, sim_s, still, m.cars.filter(func(c): return c.alive).size(), m.cars.size()])
		await free_shot.call("aerien", "_fin")
		await free_shot.call("rasante", "_fin")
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
	print("DOME %s q%d chargement %.1f s · image moyenne %.1f ms · p95 %.1f ms · max %.1f ms" % [tag, q, load_s,
		tot / times.size(), times[int(times.size() * 0.95)], times[times.size() - 1]])
	print("DOME %s q%d virage : image moyenne %.1f ms · médiane %.1f ms · p95 %.1f ms · max %.1f ms · à-coups %d/240" % [tag, q,
		ttot / turn.size(), med, turn[int(turn.size() * 0.95)], turn[turn.size() - 1], jerks])
	unload_current_scene()
	await process_frame
	quit()
