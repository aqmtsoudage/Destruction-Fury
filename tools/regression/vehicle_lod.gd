extends SceneTree
## Banc visuel des niveaux de détail : compacte, 4x4, camion, caméra identique.
## godot --path . --rendering-method gl_compatibility --audio-driver Dummy --script tools/regression/vehicle_lod.gd -- 3 /tmp/lod
## Environnement réduit (véhicules réels, soleil, sol) : compteurs de rendu, pas FPS matériels.

func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	var q := int(args[0])
	var out := args[1]
	DirAccess.make_dir_recursive_absolute(out)
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	save.data["quality"] = load("res://scripts/core/quality.gd").preset(q)
	load("res://scripts/arena/weather.gd").night = false
	root.size = Vector2i(960, 540)
	var world := Node3D.new()
	root.add_child(world)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.23, 0.30, 0.39)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color.WHITE
	env.environment.ambient_light_energy = 0.8
	world.add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-44, 35, 0)
	sun.light_energy = 1.5
	world.add_child(sun)
	var floor_mesh := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(220, 220)
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.23, 0.24, 0.25)
	plane.material = mat
	floor_mesh.mesh = plane
	world.add_child(floor_mesh)
	var camera := Camera3D.new()
	camera.fov = 60.0
	world.add_child(camera)
	camera.make_current()
	var car_script := load("res://scripts/vehicle/car.gd")
	for id in ["ht", "x4", "tw"]:
		seed(4242)
		var car = car_script.new()
		car.setup(id, null, Color(0.2, 0.4, 0.65), "classic")
		car.process_mode = Node.PROCESS_MODE_DISABLED
		car.freeze = true
		world.add_child(car)
		for d in [9, 28, 65, 28, 9]:
			camera.position = Vector3(0.72, 0.25, 0.65).normalized() * d + Vector3(0, 1.25, 0)
			camera.look_at(Vector3(0, 1.25, 0))
			for frame in 3:
				await RenderingServer.frame_post_draw
			var draws := root.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME)
			var tris := root.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME)
			print("LOD ", q, " ", id, " d=", d, " draws=", draws, " tris=", tris)
			root.get_texture().get_image().save_png("%s/%s-%d.png" % [out, id, d])
		car.free()
		await process_frame
	print("LOD OK")
	quit()
