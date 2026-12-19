extends SceneTree
## Témoin ht sous lumière directionnelle et ambiance neutre (comparaison avec Blender/web).
## godot --path . --rendering-method gl_compatibility --audio-driver Dummy --script tools/regression/material_witness.gd -- 3 /tmp/temoin
## Remplacer 3 par 0 pour Low. Paramètres nominaux, pas de comparaison photométrique entre moteurs.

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
	env.environment.background_color = Color(0.8, 0.8, 0.8).linear_to_srgb()
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color.WHITE
	env.environment.ambient_light_energy = 0.8
	world.add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-44, 35, 0)
	sun.shadow_enabled = true
	sun.light_energy = 1.5
	world.add_child(sun)
	var floor_mesh := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(120, 120)
	var mat := StandardMaterial3D.new()
	mat.roughness = 0.9
	mat.albedo_color = Color(0.3, 0.3, 0.3).linear_to_srgb()
	plane.material = mat
	floor_mesh.mesh = plane
	world.add_child(floor_mesh)
	var camera := Camera3D.new()
	camera.fov = 60.0
	world.add_child(camera)
	camera.make_current()
	var img := Image.create_empty(32, 32, false, Image.FORMAT_RGBA8)
	img.fill(Color(0.8, 0.8, 0.8).linear_to_srgb())
	var cube := Cubemap.new()
	cube.create_from_images([img, img, img, img, img, img])
	load("res://scripts/core/reflections.gd").env_tex = cube
	var car_script := load("res://scripts/vehicle/car.gd")
	for id in ["ht"]:
		seed(4242)
		var car = car_script.new()
		car.setup(id, null, Color(0.02, 0.07, 0.34).linear_to_srgb(), "classic")
		car.process_mode = Node.PROCESS_MODE_DISABLED
		car.freeze = true
		world.add_child(car)
		for view in [["q",35.0,18.0,1.9],["s",90.0,5.0,1.7],["rq",145.0,18.0,1.9]]:
			var a := deg_to_rad(float(view[1]))
			var e := deg_to_rad(float(view[2]))
			var d := 4.176 * float(view[3])
			camera.position = Vector3(-sin(a)*cos(e),sin(e),cos(a)*cos(e))*d + Vector3(0,0.68,0)
			camera.look_at(Vector3(0,0.68,0))
			for frame in 3:
				await RenderingServer.frame_post_draw
			var draws := root.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME)
			var tris := root.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME)
			print("LOD ", q, " ", id, " view=", view[0], " draws=", draws, " tris=", tris)
			root.get_texture().get_image().save_png("%s/%s-%s.png" % [out, id, view[0]])
		car.free()
		await process_frame
	print("MATERIAL WITNESS OK")
	quit()
