extends SceneTree
## City, « Le dernier rayon » : captures, temps par image et trace des voitures de la version Godot.
## Banc jumeau de tools/regression/city_web.py (mêmes vues, 960 x 540, graine fixe, 8 voitures ; lumière unique de l'arène : <nuit> est sans effet).
## Usage : godot --rendering-driver opengl3 --path . --script tools/regression/city.gd -- <qualité 0-3> <nuit 0|1> <préfixe> <vues> [n_images] [sim_s]
## Vues (séparées par des virgules, « aucune » pour n'en prendre aucune) : poursuite, cockpit, place, aerien, rue, rue2,
## nord, courte, cine, est, ouest, toits. Variables : CITY_CAR (véhicule du joueur, « jp » par défaut), CITY_MODE
## (classic, fury, nawak), CITY_OPP (adversaires, 7 par défaut).
## Sorties : <préfixe>_<vue>.png ; avec sim_s, <préfixe>_sim.csv (deux lignes par seconde : x;z;en vie;points de vie de
## chaque voiture, joueur confié à l'IA) et le nombre de demi-secondes passées à l'arrêt ; sur la sortie standard
## CHARGEMENT_MS et TEMPS_IMAGE_MS (moyenne, médiane, pire ; rendu logiciel llvmpipe : valeurs relatives seulement).
const SIZE := Vector2i(960, 540)
const CAMS := {
	"place": [Vector3(-22.0, 9.0, 15.0), Vector3(14.0, 4.0, -2.0)],
	"aerien": [Vector3(0.0, 120.0, 55.0), Vector3(0.0, 0.0, 4.0)],
	"rue": [Vector3(-52.0, 1.5, 1.5), Vector3(0.0, 4.0, 0.0)],
	"rue2": [Vector3(-30.0, 1.5, 39.0), Vector3(40.0, 3.5, 39.5)],
	"nord": [Vector3(-50.0, 1.6, -40.0), Vector3(40.0, 3.5, -39.0)],
	"courte": [Vector3(11.0, 1.6, -41.0), Vector3(8.0, 3.0, 0.0)],
	"cine": [Vector3(-8.0, 2.2, 3.0), Vector3(23.0, 7.0, 0.0)],
	"est": [Vector3(63.0, 1.6, -36.0), Vector3(63.0, 3.0, 30.0)],
	"ouest": [Vector3(-63.0, 1.6, 36.0), Vector3(-62.0, 4.0, -30.0)],
	"toits": [Vector3(-75.0, 30.0, 50.0), Vector3(10.0, 5.0, 0.0)],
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
	var sim_s := float(args[5]) if args.size() > 5 else 0.0
	root.size = SIZE
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	save.data["quality"] = load("res://scripts/core/quality.gd").preset(quality)
	save.data["prefs"]["night"] = night
	save.data["prefs"]["weather"] = "clear"
	var main := load("res://scripts/main.gd")
	main.no_save = true
	main.skip_menu = true
	main.player_car = OS.get_environment("CITY_CAR") if OS.get_environment("CITY_CAR") != "" else "jp"
	main.game_mode = OS.get_environment("CITY_MODE") if OS.get_environment("CITY_MODE") != "" else "classic"
	main.arena_kind = 7
	main.opponents = int(OS.get_environment("CITY_OPP")) if OS.get_environment("CITY_OPP") != "" else 7
	var t_load := Time.get_ticks_msec()
	change_scene_to_file("res://scenes/main.tscn")
	await scene_changed
	seed(4242)
	var m = current_scene
	var waited := 0
	while m.state != 2 and waited < 3600:
		await physics_frame
		waited += 1
	print("CHARGEMENT_MS ", Time.get_ticks_msec() - t_load, " voitures ", m.cars.size())
	var player = m.player
	var free: Camera3D = _free_cam(m)
	if sim_s > 0.0:
		# Simulation : le joueur est confié à l'IA, on note les positions deux fois par seconde.
		var AI = load("res://scripts/ai/ai_driver.gd")
		player.ai = AI.new(player, m.arena, "medium")
		player.is_player = false
		var log := FileAccess.open(prefix + "_sim.csv", FileAccess.WRITE)
		var steps := int(sim_s * 60.0)
		var still := {}
		for i in steps:
			await physics_frame
			if i % 30 == 0:
				var row := PackedStringArray()
				for c in m.cars:
					row.append("%.1f;%.1f;%d;%.0f" % [c.global_position.x, c.global_position.z, 1 if c.alive else 0, c.hp])
					if c.alive and c.linear_velocity.length() < 0.6:
						still[c] = still.get(c, 0) + 1
				log.store_line(",".join(row))
		var tot := 0
		for c in still:
			tot += still[c]
		print("SIM %.0f s : arrêts (demi-secondes à moins de 0,6 m/s, voitures vivantes) %d ; vivantes %d" % [sim_s, tot, m.cars.filter(func(c): return c.alive).size()])
	else:
		Input.action_press("accelerate")
		for i in 90:
			await physics_frame
		Input.action_release("accelerate")
	for v in views:
		if v == "" or v == "aucune":
			continue
		if v == "poursuite" or v == "cockpit":
			m.cam.mode = 1 if v == "poursuite" else 3
			await physics_frame
			await _shoot(m, m.cam, "%s_%s.png" % [prefix, v])
			continue
		_aim(free, CAMS[v][0], CAMS[v][1])
		await _shoot(m, free, "%s_%s.png" % [prefix, v])
	if n_time > 0:
		paused = false
		m.cam.mode = 0
		m.cam.make_current()
		for i in 10:
			await RenderingServer.frame_post_draw
		var ts: Array[float] = []
		var t0 := Time.get_ticks_usec()
		for i in n_time:
			await RenderingServer.frame_post_draw
			var t1 := Time.get_ticks_usec()
			ts.append((t1 - t0) / 1000.0)
			t0 = t1
		ts.sort()
		var sum := 0.0
		for x in ts:
			sum += x
		print("TEMPS_IMAGE_MS moy %.1f med %.1f max %.1f (%d images, llvmpipe, q=%d nuit=%s) ; dessins %d ; primitives %d" % [sum / n_time, ts[n_time / 2], ts[-1], n_time, quality, night,
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)])
	unload_current_scene()
	await process_frame
	await process_frame
	quit()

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
	v.far = 600.0
	return v

func _aim(v: Camera3D, pos: Vector3, target: Vector3) -> void:
	v.global_position = pos
	v.look_at(target, Vector3.UP)
