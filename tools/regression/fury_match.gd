extends SceneTree
## Départ reproductible avec tw comme joueur (huit voitures).
## godot --headless --path . --fixed-fps 60 --script tools/regression/fury_match.gd -- 2 fury
## Remplacer par 3 fury, 2 nawak, 3 nawak ou 2 classic.
## Option : un chemin PNG en troisième argument, dans Godot avec affichage, pour
## capturer la dépanneuse dans l'arène après la conduite (vue de contrôle avant).

func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	var capture := args.size() > 2
	if capture:
		root.size = Vector2i(960, 540)
		# La simulation est identique ; éviter les dessins intermédiaires du banc logiciel.
		RenderingServer.render_loop_enabled = false
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	save.data["quality"] = load("res://scripts/core/quality.gd").preset(int(args[0]))
	var main := load("res://scripts/main.gd")
	main.no_save = true
	main.skip_menu = true
	main.player_car = "tw"
	main.game_mode = args[1]
	main.arena_kind = 0
	main.opponents = 7
	change_scene_to_file("res://scenes/main.tscn")
	await scene_changed
	seed(4242)
	var m = current_scene
	var wait_steps := 0
	while m.state != 2 and wait_steps < 1800:
		await physics_frame
		wait_steps += 1
	assert(m.state == 2 and m.cars.size() == 8 and m.player.type_id == "tw")
	var player = m.player
	if args[1] == "fury":
		for car in m.cars:
			assert(car.fury and car.ram and car.flame_pipes.size() == 2)
	elif args[1] == "nawak":
		player.item = "fl"
		m.nawak.use_item(player)
		assert(player.item != "fl" and player.fl_t > 0.0)
	var pos: Vector3 = player.global_position
	Input.action_press("accelerate")
	for i in 120:
		await physics_frame
	Input.action_release("accelerate")
	assert(player.global_position.is_finite() and player.global_position.distance_to(pos) > 0.5)
	print("FURY MATCH OK ", args, " cars=", m.cars.size(), " distance=", player.global_position.distance_to(pos))
	if capture:
		paused = true
		for node in m.get_children():
			if node is CanvasLayer:
				node.visible = false
		var view := Camera3D.new()
		m.add_child(view)
		view.global_position = player.global_transform * Vector3(7.5, 4.0, 9.5)
		view.look_at(player.global_transform * Vector3(0, 1.5, 0))
		view.make_current()
		RenderingServer.render_loop_enabled = true
		for i in 4:
			await RenderingServer.frame_post_draw
		var img := root.get_texture().get_image()
		assert(img.save_png(args[2]) == OK)
		paused = false
	unload_current_scene()
	await process_frame
	await process_frame
	quit()
