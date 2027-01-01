extends SceneTree
## Aperçus des arènes de l'écran Jouer (assets/ui/maps/<arène>.webp, 480 x 300) : chaque arène est
## chargée comme au menu (décor, ciel, match d'IA), puis photographiée en vue aérienne.
## Usage (à la racine du projet, après un premier import) :
##   godot --rendering-driver opengl3 --path . -s tools/gen_map_previews.gd [-- dome skatepark…]
## (sans liste : toutes les arènes)
## Sans écran : xvfb-run -a godot --rendering-driver opengl3 --path . -s tools/gen_map_previews.gd

const OUT := "res://assets/ui/maps/"
## Angle de la vue aérienne autour de chaque arène (rad) et taille de l'image.
const ORBIT := 0.75
const SIZE := Vector2i(480, 300)


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	DisplayServer.window_set_size(Vector2i(1280, 800))
	root.size = Vector2i(1280, 800)
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	# Classes chargées ici (et non nommées dans le script) : les autoloads n'existent pas encore à la compilation.
	var sg: GDScript = load("res://scripts/core/save_game.gd")
	var ar: GDScript = load("res://scripts/arena/arena.gd")
	var qu: GDScript = load("res://scripts/core/quality.gd")
	sg.call("load_game")
	var data: Dictionary = sg.get("data")
	var prefs: Dictionary = data["prefs"]
	prefs["night"] = false
	prefs["weather"] = "clear"
	var profile: Dictionary = data["profile"]
	if profile["name"] == "":
		profile["name"] = "Aperçu"
	var files: Array = ar.get("FILES")
	var only := OS.get_cmdline_user_args()
	for kind in ar.get("KINDS"):
		if not only.is_empty() and not only.has(String(files[kind])):
			continue
		# Vue aérienne : toits et plafonds (Dôme, Skatepark) presque effacés, comme en jeu. Stade et Clairière sont vus du bas des tribunes : toit entier.
		var far: bool = kind > 1
		qu.set("far", far)
		# Low avec ombres, décors et public (sans rien enregistrer) : rendu logiciel supportable. Stade et Clairière en Standard : la
		# lumière du ciel débouche les ombres, sinon noires au pied des madriers.
		var q: Dictionary = qu.call("preset", 0 if far else 1)
		q.merge({"res": 100, "sh": 2, "cr": 70, "dc": 100, "tx": 1, "lod": 0}, true)
		data["quality"] = q
		qu.call("_cache")
		prefs["arena"] = kind
		change_scene_to_file("res://scenes/main.tscn")
		var t0 := Time.get_ticks_msec()
		while current_scene == null or current_scene.get("menu") == null or not (current_scene.get("menu") as Node).is_inside_tree():
			await process_frame
			if Time.get_ticks_msec() - t0 > 300000:
				push_error("arène %d : délai dépassé" % kind)
				quit(1)
				return
		for i in 40:
			await process_frame
		var main: Node = current_scene
		(main.get("menu") as CanvasItem).visible = false
		main.set_process(false)
		qu.set("far", far)
		var cam: Camera3D = main.get("_mcam")
		var s := 1.6 if kind == 4 else 1.0
		cam.fov = 55.0
		cam.global_position = Vector3(sin(ORBIT) * 74.0 * s, 42.0 * s, cos(ORBIT) * 58.0 * s)
		cam.look_at(Vector3(0, -5.0, 0), Vector3.UP)
		if kind == 0:
			# Stade : au ras du premier gradin, vers le rond central, les tribunes et le toit.
			cam.global_position = Vector3(50.0, 13.0, -30.0)
			cam.look_at(Vector3(-30.0, 2.0, 10.0), Vector3.UP)
		if kind == 1:
			# Clairière : devant la tribune sud, vers la forêt, la brume et le soleil de l'aube.
			cam.global_position = Vector3(-46.0, 13.0, -36.0)
			cam.look_at(Vector3(30.0, 3.0, 34.0), Vector3.UP)
		if kind == 7:
			# City : depuis le boulevard, vers la place et le cinéma (la vue d'orbite ne montre que des toits).
			cam.global_position = Vector3(-47.0, 31.0, 2.5)
			cam.look_at(Vector3(12.0, 2.0, 0.0), Vector3.UP)
		if kind == 5:
			# Casse auto : devant l'atelier, vers les épaves en contre-jour et la braise du couchant.
			cam.global_position = Vector3(44.0, 9.0, 22.0)
			cam.look_at(Vector3(-40.0, 5.0, -10.0), Vector3.UP)
		if kind == 2:
			# Skatepark : au-dessus de la halle, vers l'esplanade, la fresque, l'arche et la dernière lueur.
			cam.global_position = Vector3(80.0, 19.0, 30.0)
			cam.look_at(Vector3(-40.0, 7.0, -17.0), Vector3.UP)
		if kind == 8:
			# Champ de maïs : au-dessus des rangs du départ, vers la cuvette, le silo et le front.
			cam.global_position = Vector3(-13.0, 13.5, -69.0)
			cam.look_at(Vector3(4.0, 5.0, 10.0), Vector3.UP)
		if kind == 9:
			# Alaska : depuis la crête du plateau, vers la plaine, le lac gelé, le glacier et l'aurore.
			cam.global_position = Vector3(-8.0, 12.0, -68.0)
			cam.look_at(Vector3(4.0, 17.0, 200.0), Vector3.UP)
		if kind == 11:
			# Une promenade dans les bois : au-dessus de la clairière, vers le pont et la cascade.
			cam.far = 1500.0
			cam.fov = 58.0
			cam.global_position = Vector3(-22.0, 9.5, -16.0)
			cam.look_at(Vector3(66.0, 13.0, 52.0), Vector3.UP)
		if kind == 10:
			# Pacific Fury : du sud, au-dessus de la plage : océan, hôtel et maisons au bord du ravin, dune verte, ville. À lancer en rendu
			# Mobile (--rendering-driver vulkan --rendering-method mobile) : en Compatibilité, la pelouse sort jaune vif.
			cam.far = 2600.0
			cam.fov = 58.0
			cam.global_position = Vector3(-206.0, 52.0, -74.0)
			cam.look_at(Vector3(-40.0, 4.0, 14.0), Vector3.UP)
		if kind == 12:
			# Le réveil du volcan : au-dessus de la corniche sud-est, vers la caldeira, la station, le tunnel et le volcan en éruption.
			# Caméra à part : le décor suit l'horloge du menu, qui déplacerait la sienne.
			cam = cam.duplicate()
			root.add_child(cam)
			cam.current = true
			cam.far = 2600.0
			cam.fov = 58.0
			cam.global_position = Vector3(47.0, 17.0, -74.0)
			cam.look_at(Vector3(-52.0, 20.0, 90.0), Vector3.UP)
			main.get("arena").get("decor").get("volcan").set("force", 160.0)
			main.set_process(true)
		for i in 20:
			await process_frame
		await RenderingServer.frame_post_draw
		var img := root.get_texture().get_image()
		# Recadrage au format 16:10 puis réduction.
		var h := int(img.get_width() * SIZE.y / float(SIZE.x))
		img = img.get_region(Rect2i(0, (img.get_height() - h) / 2, img.get_width(), h))
		img.resize(SIZE.x, SIZE.y, Image.INTERPOLATE_LANCZOS)
		var path: String = OUT + String(files[kind]) + ".webp"
		img.save_webp(ProjectSettings.globalize_path(path), true, 0.82)
		print("aperçu ", path)
	quit(0)
