extends SceneTree
## Doigt caméra (TouchControls, CarCamera) : vrais événements tactiles, plusieurs doigts à la fois.
## godot --headless --path . --fixed-fps 60 --script tools/regression/look_touch.gd [-- <véhicule> <qualité> <largeur> <hauteur> <dossier> <arène>]
## Tour à 360° en poursuite, braquage et gaz tenus pendant le tour, retour derrière la voiture qui roule,
## tête tournée à gauche et à droite dans le cockpit (80° au plus). Captures si un dossier est donné (sans --headless ; « - » : aucune).

var m: Node             # scène Main ; scripts du jeu non nommés ici : ils ne se chargent qu'une fois les autoloads prêts
var pad: Node           # autoload Controls
var W := 844.0
var H := 390.0
var bad := 0
var out := ""


func _initialize() -> void:
	run.call_deferred()


func check(what: String, ok: bool, v: Variant = "") -> void:
	print("LOOK ", "OK " if ok else "ECHEC ", what, " ", v)
	if not ok:
		bad += 1


## Position en part des commandes (0 à 1) -> pixels de la fenêtre.
func touch(i: int, p: Vector2, down: bool) -> void:
	var e := InputEventScreenTouch.new()
	e.index = i
	e.pressed = down
	e.position = root.get_final_transform() * (p * Vector2(root.get_visible_rect().size))
	Input.parse_input_event(e)


func drag(i: int, a: Vector2, b: Vector2, n := 12) -> void:
	var t := root.get_final_transform()
	var s := Vector2(root.get_visible_rect().size)
	for k in n:
		var e := InputEventScreenDrag.new()
		e.index = i
		e.position = t * (a.lerp(b, (k + 1.0) / n) * s)
		e.relative = t.basis_xform((b - a) / n * s)
		Input.parse_input_event(e)
		await process_frame


func frames(n: int) -> void:
	for i in n:
		await process_frame


func shot(n: String) -> void:
	if out != "":
		RenderingServer.render_loop_enabled = true
		await frames(2)
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png("%s/look_%s.png" % [out, n])
		RenderingServer.render_loop_enabled = false      # rendu logiciel lent : seules les captures sont dessinées


func heading() -> float:
	var b: Basis = m.player.get_global_transform_interpolated().basis
	return atan2(b.z.x, b.z.z)


## Angle de la caméra autour de la voiture, 0 = derrière elle.
func around() -> float:
	var d: Vector3 = m.cam.global_position - m.player.get_global_transform_interpolated().origin
	return wrapf(atan2(d.x, d.z) - heading() - PI, -PI, PI)


## Angle du regard par rapport à l'avant de la voiture (positif : à gauche).
func gaze() -> float:
	var f: Vector3 = -m.cam.global_transform.basis.z
	return wrapf(atan2(f.x, f.z) - heading(), -PI, PI)


## Le tour reste dans l'arène, au-dessus du sol et hors de la voiture : aux places de départ et au plus près des bords,
## 24 angles, trois élévations, trois vues (caméra calculée image par image, sans attendre le rendu).
func sweep() -> void:
	var p: Node3D = m.player
	var ar: Node = m.arena
	var o := p.global_transform
	var spots: Array[Vector2] = []
	for c: Node3D in m.cars:
		var q := Vector2(c.global_position.x, c.global_position.z)
		spots.append(q)
		for i in 400:
			if ar.psdf(q.x, q.y) >= -2.5:
				break
			q += ar.psdf_normal(q.x, q.y) * 0.5
		spots.append(q)
	var cam: Node3D = m.cam
	var city: bool = not ar.blocks.is_empty()
	var far := -1e9
	var low := 1e9
	var near := 1e9
	var half := float(load("res://scripts/data/vehicle_types.gd").TYPES[p.type_id]["L"]) * 0.5
	cam._ob_down = true
	m.set_physics_process(false)
	p.set_physics_process(false)
	p.freeze = true
	p.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	for q in spots:
		p.global_position = Vector3(q.x, ar.height_at(q.x, q.y) + 0.05, q.y)
		p.reset_physics_interpolation()
		for i in 3:                      # la position interpolée suit au pas de physique suivant
			await physics_frame
		var at: Vector3 = p.get_global_transform_interpolated().origin
		if at.distance_to(p.global_position) > 0.05:
			check("véhicule posé", false, at - p.global_position)
		for md in 3:
			cam.mode = md
			for el: float in [-0.1, 0.2, 1.2]:
				cam._ob = Vector2.ZERO
				cam.shake = 0.0          # posée sur la place d'une autre voiture : le choc secouerait la caméra
				for i in 90:
					cam._process(1.0 / 60.0)
				for k in 24:
					cam._ob = Vector2(wrapf(cam._ob.x + PI / 12.0, -PI, PI), clampf(el, -0.1 - cam._el0, 1.45 - cam._el0))
					for i in 6:
						cam._process(1.0 / 60.0)
					var g := cam.global_position
					far = maxf(far, ar.psdf(g.x, g.z))
					low = minf(low, g.y - ar.height_at(g.x, g.z))
					near = minf(near, g.distance_to(at) - half)
	check("tour dans l'arène, au-dessus du sol, hors de la voiture", far < (-1.4 if city else 4.1) and low > 0.45 and near > 1.0, [far, low, near])
	p.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_INHERIT
	p.global_transform = o
	p.freeze = false
	p.set_physics_process(true)
	m.set_physics_process(true)
	cam.mode = 0
	cam._ob_down = false
	cam._ob = Vector2.ZERO
	await frames(60)


func run() -> void:
	var a := OS.get_cmdline_user_args()
	if a.size() > 3:
		W = float(a[2])
		H = float(a[3])
	if a.size() > 4 and a[4] != "-":
		out = a[4]
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	save.data["quality"] = load("res://scripts/core/quality.gd").preset(int(a[1]) if a.size() > 1 else 0)
	var main := load("res://scripts/main.gd")
	main.skip_menu = true
	main.no_save = true
	main.arena_kind = int(a[5]) if a.size() > 5 else 0
	main.game_mode = "classic"
	main.player_car = a[0] if a.size() > 0 else "ht"
	root.size = Vector2i(int(W), int(H))
	RenderingServer.render_loop_enabled = false
	change_scene_to_file("res://scenes/main.tscn")
	await scene_changed
	m = current_scene
	pad = root.get_node("Controls")
	while m.cam == null or m.player == null or m.state != 2:
		await physics_frame
	for c: Node3D in m.cars:
		c.hold = true
	await frames(90)
	var ctl: Control = m.hud.touch
	pad._set_kb(false)
	await frames(5)
	check("commandes tactiles visibles", ctl.is_visible_in_tree())
	await shot("depart")
	# ---- poursuite : un tour complet en quatre glissements, voiture à l'arrêt
	var x0 := 0.55
	var seen := []
	for k in 4:
		touch(1, Vector2(x0, 0.45), true)
		await drag(1, Vector2(x0, 0.45), Vector2(x0 + 0.25, 0.45))
		touch(1, Vector2(x0 + 0.25, 0.45), false)
		await frames(60)
		seen.append(snappedf(rad_to_deg(around()), 0.1))
		await shot("tour%d" % k)
	check("tour à 360°, 90° par quart d'écran", absf(seen[0] + 90.0) < 4.0 and absf(absf(seen[1]) - 180.0) < 4.0 and absf(seen[2] - 90.0) < 4.0 and absf(seen[3]) < 4.0, seen)
	await sweep()
	# ---- pouce gauche au braquage et gaz tenus pendant qu'un troisième doigt regarde, puis second doigt à gauche
	var g: Control = ctl._pedals["gas"]
	var gp := (g.position + g.size * 0.5) / ctl.size
	touch(0, Vector2(0.2, 0.7), true)
	await drag(0, Vector2(0.2, 0.7), Vector2(0.2 - 40.0 / ctl.size.x, 0.7), 4)
	touch(2, gp, true)
	touch(1, Vector2(0.55, 0.4), true)
	await drag(1, Vector2(0.55, 0.4), Vector2(0.7, 0.4))
	check("braquage et gaz tenus pendant le tour", pad.touch_steer < -0.6 and pad.touch_throttle and absf(rad_to_deg(m.cam._ob.x) + 54.0) < 3.0, [pad.touch_steer, pad.touch_throttle, rad_to_deg(m.cam._ob.x)])
	touch(1, Vector2(0.7, 0.4), false)
	touch(3, Vector2(0.3, 0.4), true)
	var b0: float = m.cam._ob.x
	await drag(3, Vector2(0.3, 0.4), Vector2(0.2, 0.4))
	check("second doigt à gauche : tourne aussi", m.cam._ob.x > b0 + 0.3 and pad.touch_steer < -0.6, m.cam._ob.x - b0)
	touch(3, Vector2(0.2, 0.4), false)
	touch(0, Vector2(0.15, 0.7), false)
	# ---- la voiture roule : la caméra revient derrière elle
	m.player.hold = false
	for i in 240:
		await physics_frame
	check("retour derrière la voiture qui roule", m.cam._ob == Vector2.ZERO and absf(rad_to_deg(around())) < 25.0, rad_to_deg(around()))
	touch(2, gp, false)
	m.player.hold = true
	m.player.linear_velocity = Vector3.ZERO
	await frames(60)
	# ---- cockpit
	m.cam.mode = 2
	m.cam.next_mode()
	await frames(30)
	var y0 := gaze()
	await shot("cockpit_avant")
	for sd: float in [1.0, -1.0]:
		var p := Vector2(0.75 - 0.1 * sd, 0.4)
		touch(1, p, true)
		await drag(1, p, p + Vector2(0.1 * sd, 0.2))
		var g1 := rad_to_deg(gaze() - y0)
		check("cockpit, glisser à %s : 36° du même côté" % ("droite" if sd > 0.0 else "gauche"), absf(g1 + 36.0 * sd) < 4.0 and m.cam._ck_on and m.cam._ob.y == 0.0, g1)
		await drag(1, p + Vector2(0.1 * sd, 0.2), p + Vector2(0.45 * sd, 0.2))
		var g2 := rad_to_deg(gaze() - y0)
		check("cockpit, butée à 80°", absf(absf(g2) - rad_to_deg(m.cam.LOOK_MAX)) < 4.0 and m.cam._ck_on, g2)
		await shot("cockpit_%s" % ("droite" if sd > 0.0 else "gauche"))
		touch(1, p, false)
		await frames(20)
		check("cockpit, à l'arrêt le regard reste", absf(rad_to_deg(gaze() - y0) - g2) < 2.0)
		m.cam._ob = Vector2.ZERO
		await frames(5)
	touch(1, Vector2(0.6, 0.4), true)
	await drag(1, Vector2(0.6, 0.4), Vector2(0.7, 0.4))
	touch(1, Vector2(0.7, 0.4), false)
	m.player.hold = false
	touch(2, gp, true)
	for i in 200:
		await physics_frame
	check("cockpit, le regard revient devant en roulant", m.cam._ob == Vector2.ZERO and m.cam._ck_on)
	touch(2, gp, false)
	m.cam._ob.x = 1.0
	m.cam.next_mode()
	check("changement de vue : regard remis à zéro", m.cam.mode == 0 and m.cam._ob == Vector2.ZERO)
	print("LOOK FIN echecs=", bad)
	OS.kill(OS.get_process_id())
