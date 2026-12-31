extends SceneTree
## Réalisme en partie, Godot : captures d'un véhicule pilote (g1, o1, e3) dans n'importe quelle arène, caméra de poursuite et gros
## plans, puis temps d'image. Mêmes places, mêmes cadrages que realisme_web.js ; graine 4242.
## Usage (affichage virtuel, rendu logiciel) :
##   xvfb-run -a godot --rendering-method mobile|gl_compatibility --path . --script tools/regression/realisme.gd -- \
##     <arène> <qualité 0-3> <préfixe> <vues> [images_mesurées] [véhicule] [largeur]
## Vues : libre:x/y/z/X/Y/Z (caméra posée, point visé ; image libre<rang>), poursuite, 34, peinture, verre, phares, pneu, profil, arriere, recul (marche arrière imposée : ligne RECUL,
## [image, ms, angle de la caméra autour de la voiture]). FI=<0|1> force le réglage Finition. CAM=<0 à 4> : vue (4 : dynamique). NUIT=1 ; TEMPS=rain (établi tout de suite) ; JOUR=<0 à 1> (bois) ;
## RF=<0 à 2> force le réglage Reflets. Temps d'image : llvmpipe ou lavapipe, valable en relatif seulement.
## SPOT=x,z,cap : place de la scène à la place de celle de l'arène, par exemple près d'un muret. SEUL=1 : les autres voitures
## sont rangées derrière la voiture suivie.

const SPOTS := {5: [-3.0, 3.0, 1.2], 6: [-34.0, 0.0, 1.45], 7: [-50.0, 0.0, 1.57], 9: [-46.0, -34.0, 1.2], 10: [0.0, 0.0, 1.4], 11: [-46.0, -16.0, 1.2], 12: [-20.0, 0.0, 1.2]}
## Repère du véhicule, en fraction de la demi-largeur, de la hauteur et de la demi-longueur : caméra, puis point visé.
const CLOSE := {"34": [2.9, 1.25, 1.75, 0.0, 0.5, 0.12], "peinture": [1.75, 1.15, 0.95, 0.35, 0.62, 0.3], "verre": [1.9, 1.35, 0.75, 0.0, 0.8, 0.0], "phares": [1.1, 0.62, 1.75, 0.55, 0.42, 0.95],
	"pneu": [2.05, 0.34, 0.98, 0.9, 0.24, 0.6], "profil": [4.6, 0.75, 0.0, 0.0, 0.48, 0.0], "arriere": [-2.6, 1.2, -1.85, 0.0, 0.5, -0.2]}


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var a := OS.get_cmdline_user_args()
	var arena := int(a[0])
	var quality := int(a[1])
	var prefix := String(a[2])
	var views := String(a[3]).split(",", false)
	var n_time := int(a[4]) if a.size() > 4 else 0
	var car_id := String(a[5]) if a.size() > 5 else "g1"
	var w := int(a[6]) if a.size() > 6 else 960
	root.size = Vector2i(w, w * 9 / 16)
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	var pre: Dictionary = load("res://scripts/core/quality.gd").preset(quality)
	if OS.get_environment("RF") != "":
		pre["rf"] = int(OS.get_environment("RF"))
	if OS.get_environment("FI") != "":
		pre["fi"] = int(OS.get_environment("FI"))
	save.data["quality"] = pre
	save.data["prefs"]["night"] = OS.get_environment("NUIT") == "1"
	save.data["prefs"]["weather"] = OS.get_environment("TEMPS") if OS.get_environment("TEMPS") != "" else "clear"
	var main := load("res://scripts/main.gd")
	main.no_save = true
	main.skip_menu = true
	main.player_car = car_id
	main.game_mode = OS.get_environment("MODE") if OS.get_environment("MODE") != "" else "classic"
	main.arena_kind = arena
	main.opponents = 7
	var t0 := Time.get_ticks_msec()
	change_scene_to_file("res://scenes/main.tscn")
	await scene_changed
	seed(4242)
	var m = current_scene
	RenderingServer.render_loop_enabled = false
	var waited := 0
	while m.state != 2 and waited < 3600:
		await physics_frame
		waited += 1
	if m.state != 2:
		print("ECHEC : la partie ne démarre pas")
		quit(1)
		return
	print("CHARGEMENT_S %.1f arene=%d q=%d rendu=%s" % [(Time.get_ticks_msec() - t0) / 1000.0, arena, quality, RenderingServer.get_current_rendering_method()])
	if arena == 11:
		m.weather.day_force = float(OS.get_environment("JOUR")) if OS.get_environment("JOUR") != "" else 0.12
	if OS.get_environment("TEMPS") != "":
		var kd: Dictionary = m.weather.KINDS[OS.get_environment("TEMPS")]
		m.weather.c = kd["c"]
		m.weather.r = kd["r"]
		m.weather.f = kd["f"]
	var s: Array = SPOTS.get(arena, [0.0, 0.0, 1.2])
	if OS.get_environment("SPOT") != "":
		s = Array(OS.get_environment("SPOT").split_floats(","))
	var seul := OS.get_environment("SEUL") == "1"
	var k := 0
	for c in m.cars:
		c.hold = true
		if c != m.player:
			if seul:
				_put(m, c, s, -34.0 - 6.0 * (k % 2), -9.0 + 3.0 * k, 0.0)
			else:
				_put(m, c, s, 14.0 + 7.0 * (k % 2), -14.0 + 5.0 * k, 2.0 + k)
			k += 1
	m.player.hold = false
	m.cam.mode = int(OS.get_environment("CAM")) if OS.get_environment("CAM") != "" else 0
	_put(m, m.player, s, -12.0, 0.0, 0.0, 9.0)
	m.cam._ready_once = false
	for i in 70:
		await physics_frame
	m.player.hold = true
	var free := Camera3D.new()
	m.add_child(free)
	free.fov = 60.0
	free.far = 1500.0
	for v in views:
		if v == "recul":
			# Marche arrière : la voiture du joueur recule (6 m/s imposés), puis repart en avant ; angle de la caméra autour
			# d'elle (0 : derrière, 180 : demi-tour fait), relevé toutes les 30 images avec le temps écoulé.
			m.player.hold = false
			var rel: Array = []
			var t1 := Time.get_ticks_msec()
			for i in 420:
				var bz: Vector3 = m.player.global_transform.basis.z
				var sp := -6.0 if i < 240 else 7.0
				m.player.linear_velocity = Vector3(bz.x * sp, m.player.linear_velocity.y, bz.z * sp)
				await physics_frame
				if i % 30 == 29:
					var d: Vector3 = m.cam.global_position - m.player.global_position
					rel.append([i + 1, Time.get_ticks_msec() - t1, roundi(rad_to_deg(wrapf(atan2(d.x, d.z) - atan2(bz.x, bz.z) - PI, -PI, PI)))])
				if i == 239:
					await _shoot(m, m.cam, "%s_%s.png" % [prefix, v])
			print("RECUL ", rel)
			m.player.hold = true
			continue
		if v == "poursuite":
			await _shoot(m, m.cam, "%s_%s.png" % [prefix, v])
			continue
		if v.begins_with("libre:"):
			var w3 := v.trim_prefix("libre:").split_floats("/")
			free.global_position = Vector3(w3[0], w3[1], w3[2])
			free.look_at(Vector3(w3[3], w3[4], w3[5]), Vector3.UP)
			await _shoot(m, free, "%s_libre%d.png" % [prefix, views.find(v)])
			continue
		var t: Dictionary = load("res://scripts/data/vehicle_types.gd").TYPES[car_id]
		var q: Array = CLOSE[v]
		var hf := Vector3(t["W"] * 0.5, t["ride"] + t["H"] + t["cabH"], t["L"] * 0.5)
		var b: Transform3D = m.player.global_transform
		var y0: float = m.arena.height_at(b.origin.x, b.origin.z)
		var pt := func(x: float, y: float, z: float) -> Vector3:
			var r := b.basis.x * x * hf.x + b.basis.z * z * hf.z + b.origin
			return Vector3(r.x, y0 + y * hf.y, r.z)
		free.global_position = pt.call(q[0], q[1], q[2])
		free.look_at(pt.call(q[3], q[4], q[5]), Vector3.UP)
		await _shoot(m, free, "%s_%s.png" % [prefix, v])
	if n_time > 0:
		RenderingServer.render_loop_enabled = true
		m.cam.make_current()
		for i in 6:
			await RenderingServer.frame_post_draw
		var d: Array[float] = []
		var tp := Time.get_ticks_usec()
		for i in n_time:
			await RenderingServer.frame_post_draw
			var tn := Time.get_ticks_usec()
			d.append((tn - tp) / 1000.0)
			tp = tn
		d.sort()
		print("TEMPS_IMAGE_MS arene=%d q=%d mediane %.1f p95 %.1f (%d images, %d x %d) appels %d primitives %d memoire_video %.0f Mo" % [arena, quality, d[n_time / 2], d[int(n_time * 0.95)], n_time, root.size.x, root.size.y,
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576.0])
	unload_current_scene()
	await process_frame
	await process_frame
	quit()


## Pose un véhicule : f mètres le long du cap de la place, sd vers la droite, h ajouté au cap, v m/s.
func _put(m: Node, c: Node, s: Array, f: float, sd: float, h: float, v := 0.0) -> void:
	var x: float = s[0] + sin(s[2]) * f - cos(s[2]) * sd
	var z: float = s[1] + cos(s[2]) * f + sin(s[2]) * sd
	c.global_transform = Transform3D(Basis(Vector3.UP, s[2] + h), Vector3(x, m.arena.height_at(x, z) + 0.15, z))
	c.linear_velocity = Vector3(sin(s[2] + h), 0.0, cos(s[2] + h)) * v
	c.angular_velocity = Vector3.ZERO
	c.reset_physics_interpolation()


func _shoot(m: Node, cam: Camera3D, path: String) -> void:
	paused = true
	for node in m.get_children():
		if node is CanvasLayer:
			node.visible = false
	cam.make_current()
	RenderingServer.render_loop_enabled = true
	for i in 4:
		await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(path)
	print("CAPTURE %s appels %d primitives %d textures %d Mo" % [path.get_file(), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576])
	RenderingServer.render_loop_enabled = false
	paused = false
