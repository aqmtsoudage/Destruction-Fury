extends SceneTree
## Contrôler que la découpe ne concerne que le véhicule suivi en vue 3.
## godot --headless --path . --fixed-fps 60 --script tools/regression/cockpit_match.gd -- 2 rc 5 nawak
## Autres exemples : 3 x4 7 fury ; 0 wg 0 nawak.

func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var a := OS.get_cmdline_user_args()
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	save.data["quality"] = load("res://scripts/core/quality.gd").preset(int(a[0]))
	var main := load("res://scripts/main.gd")
	main.skip_menu = true
	main.no_save = true
	main.arena_kind = int(a[2])
	main.game_mode = a[3]
	main.player_car = a[1]
	change_scene_to_file("res://scenes/main.tscn")
	await scene_changed
	seed(4242)
	var m = current_scene
	while m.state != 2:
		await physics_frame
	var car = m.player
	m.cam.mode = 3
	Input.action_press("accelerate")
	for i in 45:
		await physics_frame
	Input.action_release("accelerate")
	assert(car.cockpit != null and car.cockpit.visible)
	var cut: Array = car.cockpit._cut_mats
	assert(not cut.is_empty())
	# Vitrage posé sur une coque pleine : découpe ; coque déjà percée : teinte des montants seule.
	var solid: bool = car.cockpit._window(car.type_id).has("texture")
	for mat in cut:
		assert(mat.get_shader_parameter("ck_cut") == true)
		assert((mat.get_shader_parameter("ck_win") != null) == solid)
	for opponent in m.cars:
		if opponent != car:
			assert(opponent.damage.paint.get_shader_parameter("ck_cut") != true)
	m.cam.mode = 0
	for i in 45:
		await physics_frame
	assert(not car.cockpit.visible)
	for mat in cut:
		assert(mat.get_shader_parameter("ck_cut") == false)
	print("COCKPIT MATCH OK ", a, " materials=", cut.size())
	unload_current_scene()
	await process_frame
	await process_frame
	quit()
