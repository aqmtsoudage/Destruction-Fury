extends SceneTree
## Captures et temps d'image de la Casse auto, même caméra, même graine, mêmes voitures. L'arène a une seule lumière :
## le réglage nuit n'agit plus que sur une version antérieure.
## Usage (affichage virtuel, rendu logiciel) :
##   xvfb-run -a godot --rendering-driver opengl3 --fixed-fps 60 --path . --script tools/regression/casse_nuit.gd -- <qualité 0-3> <nuit 0|1> <préfixe> <vues> [images_mesurées]
## Chaque vue affiche ses dessins et ses triangles (ombres comprises) ; MESURES_SANS_VOITURES : la même, voitures
## cachées, pour comparer deux versions à décor seul.
## Vues (séparées par des virgules) : pied (au pied du rempart, côté sud), aerienne, poursuite (près du sol), entree (entrée du hangar), large (autre
## bout de l'arène), combat (choc entre deux voitures, caméra de poursuite), seq (séquence de 24
## images d'un combat, <préfixe>_seq_NN.png). Huit voitures, graine 4242, 960 x 540, météo « soleil ».
## Avec un dernier argument N, mesure les N images suivantes (ms/image, rendu logiciel Mesa
## llvmpipe : valable en relatif avant / après, pas en valeur absolue).

const SIZE := Vector2i(960, 540)
## Positions des caméras libres : [position, point visé] (repère monde, y vers le haut).
const CAMS := {
	"entree": [Vector3(54.0, 3.2, -9.0), Vector3(78.0, 2.6, 1.0)],
	"atelier": [Vector3(60.0, 3.0, -3.0), Vector3(80.0, 2.0, 3.0)],
	"large": [Vector3(-58.0, 6.0, 22.0), Vector3(60.0, 3.5, -2.0)],
	"pile": [Vector3(-9.0, 2.4, -5.0), Vector3(-17.0, 1.1, -11.9)],
	"bord": [Vector3(30.0, 3.4, 36.0), Vector3(10.0, 2.2, 46.5)],
	"bord2": [Vector3(-40.0, 3.4, -33.0), Vector3(-52.0, 2.4, -44.0)],
	"pile2": [Vector3(8.0, 3.0, 24.0), Vector3(0.0, 1.2, 20.4)],
	"pied": [Vector3(-6.0, 2.2, 30.0), Vector3(6.0, 3.6, 52.0)],
	"aerienne": [Vector3(-105.0, 62.0, 92.0), Vector3(8.0, 0.0, -4.0)],
	# Silhouettes de la zone industrielle au-dessus des tribunes (mêmes caméras que casse_nuit_web.py).
	"haut": [Vector3(-60.0, 30.0, 40.0), Vector3(120.0, 0.0, -40.0)],
	"vers_est": [Vector3(-62.0, 4.0, 0.0), Vector3(200.0, 12.0, 0.0)],
	"vers_ouest": [Vector3(62.0, 4.0, 0.0), Vector3(-200.0, 12.0, 0.0)],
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
	root.size = SIZE
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	save.data["quality"] = load("res://scripts/core/quality.gd").preset(quality)
	# Heure et météo : réglages du joueur (main.gd efface Weather.force hors multijoueur).
	save.data["prefs"]["night"] = night
	save.data["prefs"]["weather"] = "clear"
	var main := load("res://scripts/main.gd")
	main.no_save = true
	main.skip_menu = true
	main.player_car = "jp"
	main.game_mode = "classic"
	main.arena_kind = 5
	main.opponents = 7
	seed(4242)          # mêmes voitures d'une version à l'autre
	RenderingServer.render_loop_enabled = false     # les images d'attente ne sont pas dessinées (--fixed-fps)
	change_scene_to_file("res://scenes/main.tscn")
	await scene_changed
	seed(4242)
	var m = current_scene
	var waited := 0
	while m.state != 2 and waited < 3600:
		await physics_frame
		waited += 1
	assert(m.state == 2 and m.cars.size() == 8)
	var player = m.player
	Input.action_press("accelerate")
	for i in 90:
		await physics_frame
	Input.action_release("accelerate")
	var pxf: Transform3D = player.global_transform
	var free: Camera3D = _free_cam(m)
	for v in views:
		if v == "combat" or v == "seq":
			continue
		if v == "poursuite":
			m.cam.mode = 1          # vue « Proche » : caméra basse derrière la voiture
			await physics_frame
			await _shoot(m, m.cam, "%s_%s.png" % [prefix, v])
			continue
		else:
			_aim(free, CAMS[v][0], CAMS[v][1])
		await _shoot(m, free, "%s_%s.png" % [prefix, v])
	if "combat" in views or "seq" in views:
		# Deux voitures lancées l'une sur l'autre : le choc a lieu devant la caméra de poursuite.
		var other = m.cars[1] if m.cars[1] != player else m.cars[2]
		# Retour au point de départ de la poursuite : le jeu garde la voiture au milieu du terrain.
		player.global_transform = pxf
		player.linear_velocity = Vector3.ZERO
		player.angular_velocity = Vector3.ZERO
		player.reset_physics_interpolation()
		var fwd: Vector3 = player.global_transform.basis.z   # l'avant des voitures du jeu est +Z local
		m.cam.mode = 0
		print("POS_JOUEUR ", player.global_position, " CAP ", fwd)
		other.global_position = player.global_position + fwd * 14.0 + Vector3(0.4, 0.3, 0)
		other.look_at(player.global_position, Vector3.UP)
		other.reset_physics_interpolation()
		other.linear_velocity = -fwd * 8.0
		player.linear_velocity = fwd * 8.0
		Input.action_press("accelerate")
		paused = false
		print("DIST_AVANT ", player.global_position.distance_to(other.global_position))
		if "combat" in views:
			for i in 52:
				await physics_frame
			print("DIST_COMBAT ", player.global_position.distance_to(other.global_position))
			print("POS_FIN joueur ", player.global_position, " autre ", other.global_position, " cam ", m.cam.global_position, " mode ", m.cam.mode)
			await _shoot(m, m.cam, "%s_combat.png" % prefix)
			var mid: Vector3 = (player.global_position + other.global_position) * 0.5
			_aim(free, mid + Vector3(14.0, 5.0, 4.0), mid)
			await _shoot(m, free, "%s_combat_libre.png" % prefix)
		if "seq" in views:
			paused = false
			for i in 30:
				await physics_frame
			for k in 24:
				for i in 3:
					await physics_frame
				await _shoot(m, m.cam, "%s_seq_%02d.png" % [prefix, k], false)
		Input.action_release("accelerate")
	if n_time > 0:
		RenderingServer.render_loop_enabled = true
		paused = false
		m.cam.make_current()
		for i in 10:
			await RenderingServer.frame_post_draw
		var t0 := Time.get_ticks_usec()
		for i in n_time:
			await RenderingServer.frame_post_draw
		var ms := (Time.get_ticks_usec() - t0) / 1000.0 / n_time
		print("TEMPS_IMAGE_MS %.1f (%d images, llvmpipe, q=%d nuit=%s)" % [ms, n_time, quality, night])
	unload_current_scene()
	await process_frame
	await process_frame
	quit()


## Photographie la caméra donnée (jeu en pause pour une vue fixe, sinon en marche).
func _shoot(m: Node, cam: Camera3D, path: String, pause := true) -> void:
	if pause:
		paused = true
	for node in m.get_children():
		if node is CanvasLayer:
			node.visible = false
	cam.make_current()
	RenderingServer.render_loop_enabled = true
	for i in 3:
		await RenderingServer.frame_post_draw
	assert(root.get_texture().get_image().save_png(path) == OK)
	print("CAPTURE ", path, " ", _cout())
	if pause:
		for c in m.cars:
			c.visible = false
		for i in 3:
			await RenderingServer.frame_post_draw
		print("MESURES_SANS_VOITURES ", path.get_file(), " ", _cout())
		for c in m.cars:
			c.visible = true
	RenderingServer.render_loop_enabled = false
	if pause:
		paused = false


## Dessins et triangles de la dernière image, ombres comprises.
func _cout() -> String:
	return "dessins=%d triangles=%d" % [RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)]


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
