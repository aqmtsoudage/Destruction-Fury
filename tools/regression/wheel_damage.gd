extends SceneTree
## Contrôle du maillage LOD après crevaison et arrachement en partie réelle.
## godot --headless --path . --fixed-fps 60 --script tools/regression/wheel_damage.gd -- 3
## Remplacer 3 par 0 pour Low.

func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	save.data["quality"] = load("res://scripts/core/quality.gd").preset(int(OS.get_cmdline_user_args()[0]))
	var main := load("res://scripts/main.gd")
	main.no_save = true
	main.skip_menu = true
	main.player_car = "tw"
	main.game_mode = "fury"
	main.arena_kind = 0
	change_scene_to_file("res://scenes/main.tscn")
	await scene_changed
	seed(4242)
	var m = current_scene
	while m.state != 2:
		await physics_frame
	var car = m.player
	var tire: MeshInstance3D = car.wheels[0]["tires"][0]
	var mesh := tire.mesh
	assert(mesh.surface_get_array_index_len(0) == 832 * 3)
	car.tire(0, 1)
	assert(tire.scale == Vector3(1.12, 0.92, 0.92) and tire.mesh == mesh)
	car.tire(0, 2)
	car.lose_wheel(1, Vector3.LEFT, 1.0)
	for i in 12:
		await physics_frame
	assert(not car.wheels[0]["tires"].has(tire) and is_instance_valid(tire) and tire.mesh == mesh)
	assert(car.tf[0] == 2 and car.lost[1] and car.wheels[1]["nodes"].is_empty())
	print("WHEEL DAMAGE OK")
	unload_current_scene()
	await process_frame
	await process_frame
	quit()
