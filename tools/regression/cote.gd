extends SceneTree
## Pacific Fury (la côte sauvage) : captures en caméra de jeu, essais de conduite, saut de la Grande Dune, partie
## d'IA et temps d'image, avec la même caméra, la même graine et les mêmes véhicules avant et après un changement.
## Pendant web : cote_web.js.
## Usage (affichage virtuel, rendu logiciel) :
##   xvfb-run -a godot --rendering-driver opengl3 --path . --script tools/regression/cote.gd -- <qualité 0-3> <préfixe> <vues> [images_mesurées] [véhicule] [largeur]
## Vues, séparées par des virgules : une clé de POSES (véhicule posé, une demi-seconde de roulage, caméra de
## poursuite), une clé de CAMS (caméra libre), « accrochage » (choc de face sur la plage puis retour dans la course),
## « parcours » (le véhicule suit PARCOURS au pilote automatique : hauteur au-dessus du sol, temps en l'air,
## assiette), « saut » (la Grande Dune à cinq vitesses, dans les deux sens : temps en l'air, réception), « sable »
## (accélération et vitesse sur le rivage compact, le plateau et le sable sec ; profondeur de la trace laissée, creux
## sous les roues, hauteur de la caisse), « traces » (le véhicule roule 2,5 s puis s'arrête sur le rivage, dans le
## sable sec et dans la dune : captures <préfixe>_traces_<sol>.png de l'arrière et <préfixe>_roue_<sol>.png d'une
## roue, profondeurs), « partie » (40 s de jeu des IA :
## véhicules bloqués, sorties, retournements, zones fréquentées, trajectoires dans <préfixe>_partie.csv).
## « tsunami » : la vague de l'arène (Tsunami, CoteData.TSU), à lancer seule. Six véhicules posés (sur le
## sable à 5 m du rivage, sur le plateau entre les buttes, au fond, sur la crête de la Grande Dune ; au sec : deux places
## sur le plateau de l'hôtel) et deux IA lâchées au bord de l'eau et au coin nord-ouest ; l'horloge de la vague est avancée à
## 2 s de l'alerte. Contrôle les deux cartes de l'inondation en vingt et un points, l'alerte et la ligne du HUD, la fuite des IA, le sort d'une épave endormie laissée à 10 m du rivage, les véhicules pris et épargnés, l'extinction des noyés, le retour de la mer au calme.
## Captures <préfixe>_tsu_<moment>.png ; images_mesurées > 0 : temps d'image mer calme, puis vague sur le sable.
## « parcours », « saut » et « partie » abîment le véhicule : à lancer à part des poses.
## FIGE=1 : temps d'image avec les véhicules à l'arrêt (scène identique avant et après un changement).
## TRACES=1 : avec le temps d'image, seize traces de 6 cm creusées devant la caméra (de 6 m derrière le véhicule à
##   70 m devant) et la carte de profondeur renvoyée à la carte graphique comme pendant une mêlée (cas le plus lourd).
## SOL=rivage, sec ou dune : l'épreuve « traces » sur ce seul sol.
## ABIME=1 : l'épreuve « sable » avec un véhicule abîmé (30 points de vie, quatre roues à 60 % de dégâts) : il doit
##   encore partir de l'arrêt dans le sable le plus meuble.
## BRUME=0 : sans brume (son poids dans l'image). MER=0 : sans l'océan (le relief sous l'eau, les raccords du rivage).
## MELEE=1, avec « partie » : captures en caméra de poursuite aux premiers chocs reçus par le joueur.
## Huit 4x4 (les adversaires sont tirés dans la catégorie 4x4), graine 4242. Pacific Fury n'a qu'une heure et qu'un
## temps (éclaircie de tempête) : NUIT=1 et TEMPS=<temps> ne servent qu'avec ARENE=<n> (autre arène, même banc).
## Temps d'image : llvmpipe ou lavapipe, valable en relatif seulement.

## Véhicule du joueur : [x, z, cap, vitesse m/s] ; cap 0 = vers +z (les dunes), PI = vers l'océan.
const POSES := {
	"depart": [-20.0, 15.0, PI, 0.0],
	"plage": [10.0, -2.0, -1.75, 14.0],
	"rivage": [-52.0, -53.0, PI * 0.5, 18.0],
	"rivage_o": [30.0, -53.5, -PI * 0.5, 18.0],
	"eau": [-10.0, -63.0, -1.4, 12.0],
	"elan": [75.5, 40.3, -1.7453, 17.0],
	"crete": [45.9, 35.0, -1.7453, 15.0],
	"reception": [19.3, 30.4, -1.7453, 14.0],
	"arche": [-48.0, 18.5, -1.7453, 14.0],
	"dunes": [-30.0, 38.0, -0.9, 12.0],
	"saignee": [-47.0, 38.0, 0.0, 10.0],
	"rochers": [92.0, 10.0, -2.6, 11.0],
	"goulet": [70.0, -23.0, -PI * 0.5, 11.0],
	"talus": [-30.0, -24.0, 3.14159, 10.0],
}
const CAMS := {
	"ensemble": [Vector3(96.0, 50.0, -126.0), Vector3(-8.0, 8.0, 6.0)],
	"baie": [Vector3(118.0, 40.0, 70.0), Vector3(-40.0, 8.0, -30.0)],
	"dessus": [Vector3(0.0, 190.0, -0.1), Vector3(0.0, 0.0, 0.0)],
	"sommet": [Vector3(49.5, 18.6, 36.4), Vector3(-72.8, 12.0, 14.0)],
	"mer": [Vector3(-24.0, 1.3, -50.0), Vector3(-60.0, 0.2, -66.0)],
	"ecume": [Vector3(6.0, 2.2, -54.0), Vector3(2.0, 0.0, -62.0)],
	"grain": [Vector3(-42.0, 13.5, 34.0), Vector3(-50.0, 12.4, 42.0)],
	"roche": [Vector3(72.0, 13.0, -4.0), Vector3(82.0, 11.4, 1.0)],
	"camp": [Vector3(-10.0, 15.0, 30.0), Vector3(-30.0, 14.0, 92.0)],
	"falaise": [Vector3(40.0, 13.0, -20.0), Vector3(130.0, 26.0, -10.0)],
	"coin": [Vector3(70.0, 5.0, -80.0), Vector3(60.0, 0.0, -62.0)],
	"bord": [Vector3(6.0, 1.2, -57.0), Vector3(3.0, 0.0, -61.5)],
	"oyats": [Vector3(-40.0, 14.5, 38.0), Vector3(-47.0, 12.8, 47.0)],
	"recif": [Vector3(96.0, 20.0, -96.0), Vector3(88.0, 0.0, -70.0)],
	"apercu": [Vector3(104.0, 28.0, -96.0), Vector3(-70.0, 10.0, -10.0)],
	"haute": [Vector3(-236.0, 92.0, -60.0), Vector3(20.0, -10.0, 20.0)],
	"verte": [Vector3(84.0, 21.0, 18.0), Vector3(118.0, 19.0, 44.0)],
	"pelouse": [Vector3(112.0, 21.6, 36.0), Vector3(124.0, 20.4, 42.0)],
	"ravin": [Vector3(-96.0, 7.0, -27.0), Vector3(-130.0, 7.0, -4.0)],
	"cretes": [Vector3(22.0, 16.5, 20.0), Vector3(50.0, 14.0, 44.0)],
	"panneau": [Vector3(143.0, 21.0, 20.0), Vector3(152.0, 20.0, 26.0)],
	"zone": [Vector3(122.0, 26.0, 22.0), Vector3(190.0, 14.0, 34.0)],
	"village": [Vector3(-60.0, 14.0, 30.0), Vector3(-130.0, 13.0, 20.0)],
}
## Rivaux posés sur la plage pour les poses (x, z, cap).
const RIVALS := [[-28.0, -8.0, 2.6], [-46.0, 2.0, 1.2], [-6.0, -14.0, -2.2], [-62.0, -18.0, 1.8], [4.0, 8.0, -1.2], [-36.0, -48.0, 3.0], [-74.0, 0.0, -1.6]]
## Tour d'essai : plage, rivage compact, arche, Saignée, couloir du nord, col, élan et saut de la Grande Dune,
## passage du rivage au sud des rochers, plateau rocheux, Goulet pris dans l'axe.
const PARCOURS := [[-20.0, 12.0], [-22.0, -48.0], [-60.0, -52.0], [-90.0, -36.0], [-88.0, -6.0], [-94.0, 6.0], [-98.0, 48.0], [-150.0, 47.0], [-190.0, 42.0], [-150.0, 54.0], [-102.0, 54.0], [-90.0, 24.0], [-72.8, 14.1], [-56.0, 22.0],
	[-47.0, 34.0], [-46.5, 50.0], [-46.0, 62.0], [-8.0, 58.0], [26.0, 66.0], [64.0, 64.0], [100.0, 60.0], [128.0, 43.0], [96.0, 42.0], [64.0, 38.2], [40.0, 34.0], [-7.0, 25.7], [8.0, 0.0], [38.0, -54.0],
	[62.0, -56.0], [84.0, -57.0], [91.0, -47.0], [90.0, -31.0], [83.0, -23.0], [73.0, -23.0], [50.0, -23.0], [20.0, -10.0]]
## Saut : élan depuis u = -34 m (est) ou +34 m (ouest) dans l'axe de la Grande Dune, aux vitesses d'entrée données (m/s).
const SAUT_V := [14.0, 18.0, 22.0, 26.0, 30.0]

## Direction horizontale du soleil (CoteData.SUN) : les captures de « traces » se placent de son côté.
const SUN_XZ := Vector2(-0.906, -0.423)

var _csv: FileAccess


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	var quality := int(args[0])
	var prefix := String(args[1])
	var views := String(args[2]).split(",", false)
	var n_time := int(args[3]) if args.size() > 3 else 0
	var car_id := String(args[4]) if args.size() > 4 else "ji"
	var w := int(args[5]) if args.size() > 5 else 960
	root.size = Vector2i(w, w * 9 / 16)
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	save.data["quality"] = load("res://scripts/core/quality.gd").preset(quality)
	save.data["prefs"]["night"] = OS.get_environment("NUIT") == "1"
	save.data["prefs"]["weather"] = OS.get_environment("TEMPS") if OS.get_environment("TEMPS") != "" else "clear"
	var main := load("res://scripts/main.gd")
	main.no_save = true
	main.skip_menu = true
	main.player_car = car_id
	main.game_mode = "classic"
	main.arena_kind = int(OS.get_environment("ARENE")) if OS.get_environment("ARENE") != "" else 10
	main.opponents = 7
	var t_load := Time.get_ticks_msec()
	change_scene_to_file("res://scenes/main.tscn")
	await scene_changed
	seed(4242)
	var m = current_scene
	var waited := 0
	RenderingServer.render_loop_enabled = false
	while m.state != 2 and waited < 3600:
		await physics_frame
		waited += 1
	if m.state != 2:
		print("ECHEC : la partie ne démarre pas")
		quit(1)
		return
	print("CHARGEMENT_S %.1f q=%d" % [(Time.get_ticks_msec() - t_load) / 1000.0, quality])
	if OS.get_environment("BRUME") == "0":
		# Sans brume : pour mesurer son poids dans l'image.
		(m.find_child("WorldEnvironment", false, false) as WorldEnvironment).environment.fog_enabled = false
	if OS.get_environment("MER") == "0":
		# Sans l'océan : pour voir le relief sous l'eau (raccords du rivage).
		(m.find_child("Ocean", true, false) as Node3D).visible = false
	var ts = load("res://scripts/arena/tsunami.gd").inst
	if ts != null and not ("tsunami" in views or "partie" in views):
		ts.t = -1e6                     # pas de vague pendant les autres épreuves : elle noierait le véhicule après 45 s
	if "tsunami" in views:
		await _tsunami(m, prefix, n_time)
		unload_current_scene()
		await process_frame
		await process_frame
		quit()
		return
	if "partie" in views:
		await _partie(m, prefix)
	if "parcours" in views:
		await _parcours(m, car_id)
	if "sable" in views:
		await _sable(m, car_id)
	if "traces" in views:
		await _traces(m, prefix, car_id)
	if "saut" in views:
		await _saut(m, car_id)
	for c in m.cars:
		c.hold = c != m.player
	for v0 in views:
		if v0 in ["partie", "parcours", "saut", "sable", "traces"]:
			continue
		var v := v0.get_slice("@", 0)
		if v0.contains("@"):
			m.weather.set("front_force", float(v0.get_slice("@", 1)))
		if v == "accrochage":
			await _accrochage(m, prefix)
			continue
		_rivals(m)
		var nm := "%s_%s.png" % [prefix, v0.replace("@", "_f").replace(".", "")]
		if POSES.has(v):
			await _pose(m, POSES[v])
			await _shoot(m, m.cam, nm)
		else:
			var free := Camera3D.new()
			m.add_child(free)
			free.fov = 62.0
			free.far = 1600.0
			free.global_position = CAMS[v][0]
			free.look_at(CAMS[v][1], Vector3.UP if v != "dessus" else Vector3(0, 0, 1))
			# Rivaux posés à plat 15 cm au-dessus du sable : une seconde et demie pour retomber, sinon la photo les montre en l'air.
			for c in m.cars:
				c.hold = true
			for i in 90:
				await physics_frame
			await _shoot(m, free, nm)
			for c in m.cars:
				c.hold = false
			free.queue_free()
	if n_time > 0:
		# Le long du rivage : les sept IA roulent, caméra de poursuite ; puis du haut de la Grande Dune, toute la baie.
		for ph in ["rivage", "crete"]:
			_rivals(m)
			for c in m.cars:
				c.hold = c != m.player
			await _pose(m, POSES[ph])
			for c in m.cars:
				c.hold = OS.get_environment("FIGE") != ""       # FIGE=1 : voitures à l'arrêt, même image avant et après
			var dug := OS.get_environment("TRACES") != ""
			var px: Transform3D = m.player.global_transform
			if dug:
				for i in 16:
					var o: Vector3 = px.origin + px.basis.x * ((i - 7.5) * 1.2)
					m.arena.marks._dig(o.x - px.basis.z.x * 6.0, o.z - px.basis.z.z * 6.0, o.x + px.basis.z.x * 70.0, o.z + px.basis.z.z * 70.0, 60.0, 0.13, 0.5)
			RenderingServer.render_loop_enabled = true
			m.cam.make_current()
			for i in 6:
				await RenderingServer.frame_post_draw
			var dts: Array[float] = []
			var tp := Time.get_ticks_usec()
			for i in n_time:
				if dug:
					m.arena.marks._dig(px.origin.x, px.origin.z, px.origin.x, px.origin.z, 60.0, 0.13, 0.5)     # carte à renvoyer
				await RenderingServer.frame_post_draw
				var tn := Time.get_ticks_usec()
				dts.append((tn - tp) / 1000.0)
				tp = tn
			var s := 0.0
			for x in dts:
				s += x
			dts.sort()
			print("TEMPS_IMAGE_MS q=%d vue=%s moyenne %.1f mediane %.1f p95 %.1f max %.1f (%d images, %d x %d) appels %d primitives %d" % [quality, ph, s / n_time, dts[n_time / 2], dts[int(n_time * 0.95)], dts[-1], n_time, root.size.x, root.size.y,
				RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)])
			RenderingServer.render_loop_enabled = false
	unload_current_scene()
	await process_frame
	await process_frame
	quit()


func _put(m: Node, c: Node, x: float, z: float, h: float, v: float) -> void:
	c.global_transform = Transform3D(Basis(Vector3.UP, h), Vector3(x, m.arena.height_at(x, z) + 0.15, z))
	c.linear_velocity = Vector3(sin(h), 0.0, cos(h)) * v
	c.angular_velocity = Vector3.ZERO
	c.reset_physics_interpolation()


func _rivals(m: Node) -> void:
	var k := 0
	for c in m.cars:
		if c != m.player:
			_put(m, c, RIVALS[k][0], RIVALS[k][1], RIVALS[k][2], 0.0)
			k += 1


func _pose(m: Node, p: Array) -> void:
	m.cam.mode = 0
	m.player.hold = false
	_put(m, m.player, p[0], p[1], p[2], p[3])
	m.cam._ready_once = false
	if p[3] > 0.0:
		Input.action_press("accelerate")
	for i in 30:
		await physics_frame
	Input.action_release("accelerate")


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
	print("CAPTURE ", path)
	RenderingServer.render_loop_enabled = false
	paused = false


## Choc de face sur la plage, puis cinq secondes pour repartir : le joueur recule, braque et reprend la course.
func _accrochage(m: Node, prefix: String) -> void:
	_rivals(m)
	var o = m.cars[1] if m.cars[1] != m.player else m.cars[2]
	m.cam.mode = 0
	m.cam._ready_once = false
	_put(m, m.player, -20.0, 2.0, 0.0, 12.0)
	_put(m, o, -19.4, 28.0, PI, 11.0)
	var hp0: float = m.player.hp
	Input.action_press("accelerate")
	var hit := -1
	for i in 90:
		var v0: Vector3 = m.player.linear_velocity
		await physics_frame
		if hit < 0 and (m.player.linear_velocity - v0).length() > 2.0:
			hit = i
			for k in 4:
				await physics_frame
			break
	await _shoot(m, m.cam, "%s_choc.png" % prefix)
	Input.action_release("accelerate")
	Input.action_press("brake")
	for i in 80:
		await physics_frame
	Input.action_release("brake")
	Input.action_press("accelerate")
	Input.action_press("steer_left")
	for i in 45:
		await physics_frame
	Input.action_release("steer_left")
	for i in 130:
		await physics_frame
	Input.action_release("accelerate")
	await _shoot(m, m.cam, "%s_reprise.png" % prefix)
	print("ACCROCHAGE choc_image=%d pv %.0f -> %.0f vitesse_reprise %.1f m/s position (%.0f ; %.0f)" % [hit, hp0, m.player.hp, m.player.linear_velocity.length(), m.player.global_position.x, m.player.global_position.z])


## Pilote automatique : vise les points de PARCOURS l'un après l'autre à pleine vitesse. Mesure ce qui secoue la voiture.
func _parcours(m: Node, car_id: String) -> void:
	var p = m.player
	for c in m.cars:
		if c != p:
			_put(m, c, -84.0 + 3.5 * m.cars.find(c), -2.0, 0.0, 0.0)
			c.hold = true
			c.freeze = true
			c.global_position.y = -40.0
	_put(m, p, PARCOURS[0][0], PARCOURS[0][1], 0.0, 6.0)
	var k := 1
	var air := 0
	var airmax := 0
	var run_ := 0
	var hmax := 0.0
	var tilt := 0.0
	var vmax := 0.0
	var gmax := 0.0
	var n := 0
	var stuck := 0
	var worst := ""
	var pv := Vector3.ZERO
	var back := 0
	var still := 0
	var backs := 0
	var hp_seen: float = p.hp
	while k < PARCOURS.size() and n < 6000:
		# Seul à rouler : ni lui ni les rivaux ne tombent sous la règle des 60 s sans choc
		for c in m.cars:
			c.last_hit_t = c.sim_t
		var pos: Vector3 = p.global_position
		var t := Vector2(PARCOURS[k][0], PARCOURS[k][1])
		var d := t - Vector2(pos.x, pos.z)
		if d.length() < 7.0:
			print("PARCOURS_POINT %d (%d ; %d) t=%.1f s pv=%.0f" % [k, PARCOURS[k][0], PARCOURS[k][1], n / 60.0, p.hp])
			k += 1
			continue
		if p.hp < hp_seen - 2.0:
			print("PARCOURS_CHOC en (%.0f ; %.0f) vers le point %d : pv %.0f -> %.0f, vitesse %.0f m/s" % [pos.x, pos.z, k, hp_seen, p.hp, p.linear_velocity.length()])
			hp_seen = p.hp
		var f: Vector3 = p.global_basis.z
		var e := wrapf(atan2(d.x, d.y) - atan2(f.x, f.z), -PI, PI)
		var sp: float = p.linear_velocity.length()
		for a in ["accelerate", "brake", "steer_left", "steer_right"]:
			Input.action_release(a)
		if absf(e) > 0.06:
			Input.action_press("steer_left" if e > 0.0 else "steer_right", clampf(absf(e) * 2.2, 0.0, 1.0))
		# Freine comme un joueur : la vitesse au point suivant dépend de l'angle du virage qui y commence.
		var vc := 26.0
		if k + 1 < PARCOURS.size():
			var d2 := Vector2(PARCOURS[k + 1][0], PARCOURS[k + 1][1]) - t
			vc = maxf(9.0, 26.0 - 17.0 * minf(1.0, absf(d.angle_to(d2)) / 1.5))
		if back > 0:
			back -= 1
			Input.action_release("steer_left")
			Input.action_release("steer_right")
			Input.action_press("steer_right" if e > 0.0 else "steer_left")
			Input.action_press("brake")
		elif sp > sqrt(vc * vc + 12.0 * maxf(0.0, d.length() - 7.0)) or (absf(e) > 0.7 and sp > 11.0):
			Input.action_press("brake")
		else:
			Input.action_press("accelerate")
		still = still + 1 if sp < 0.8 and back == 0 else 0
		if still > 60:
			still = 0
			back = 75
			backs += 1
		await physics_frame
		n += 1
		var h: float = p.global_position.y - m.arena.height_at(p.global_position.x, p.global_position.z)
		if p.in_air:
			air += 1
			run_ += 1
			if run_ > airmax:
				airmax = run_
				worst = "(%.0f ; %.0f)" % [p.global_position.x, p.global_position.z]
		else:
			run_ = 0
		hmax = maxf(hmax, h)
		tilt = maxf(tilt, rad_to_deg(acos(clampf(p.global_basis.y.y, -1.0, 1.0))))
		vmax = maxf(vmax, p.linear_velocity.length())
		gmax = maxf(gmax, absf(p.linear_velocity.y - pv.y) * 60.0 / 9.81)
		pv = p.linear_velocity
		if sp < 0.8 and n > 60:
			stuck += 1
	for a in ["accelerate", "brake", "steer_left", "steer_right"]:
		Input.action_release(a)
	print("PARCOURS voiture=%s points=%d/%d duree=%.1f s vmax=%.1f m/s en_l_air=%.2f s plus_long=%.2f s en %s hauteur_max=%.2f assiette_max=%.0f deg choc_vertical=%.1f g arret=%d marches_arriere=%d pv=%.0f" % [car_id, k, PARCOURS.size(), n / 60.0, vmax, air / 60.0, airmax / 60.0, worst, hmax, tilt, gmax, stuck, backs, p.hp])
	for c in m.cars:
		c.freeze = false


## 20 s de jeu : les IA poursuivent, le joueur est confié à une IA lui aussi.
func _partie(m: Node, prefix: String) -> void:
	var ar = m.arena
	m.player.ai = load("res://scripts/ai/ai_driver.gd").new(m.player, ar, "medium")
	_csv = FileAccess.open("%s_partie.csv" % prefix, FileAccess.WRITE)
	_csv.store_line("t,voiture,type,x,z,v,hauteur")
	var last := {}
	var stuck := {}
	var hmax := 0.0
	var outs := 0
	var hits := 0
	var zone := {"plage": 0, "rivage": 0, "eau": 0, "dunes": 0, "grande_dune": 0, "roche": 0}
	var flips := 0
	var airmax := 0
	var air := {}
	var hp0 := 0.0
	for c in m.cars:
		last[c] = c.global_position
		stuck[c] = 0
		air[c] = 0
		hp0 += c.hp
	# MELEE=1 : captures en caméra de poursuite aux quatre premiers chocs que reçoit le joueur (<préfixe>_melee<n>.png).
	var melee := OS.get_environment("MELEE") == "1"
	var shots := 0
	var shot_f := -1000
	var php: float = m.player.hp
	for f in 2400:
		m.player.ai.think(m.cars, 1.0 / 60.0)
		await physics_frame
		if melee and shots < 4 and f - shot_f > 150 and m.player.alive and m.player.hp < php - 2.0:
			shots += 1
			shot_f = f
			for i in 5:
				await physics_frame
			await _shoot(m, m.cam, "%s_melee%d.png" % [prefix, shots])
		php = m.player.hp
		for i in m.cars.size():
			var c = m.cars[i]
			if not is_instance_valid(c) or not c.alive:
				continue
			var p: Vector3 = c.global_position
			var h: float = p.y - ar.height_at(p.x, p.z)
			hmax = maxf(hmax, h)
			if ar.sdf(p.x, p.z) > 0.5:
				outs += 1
			if f % 12 == 0:
				_csv.store_line("%.2f,%d,%s,%.2f,%.2f,%.1f,%.2f" % [f / 60.0, i, c.type_id, p.x, p.z, c.linear_velocity.length(), h])
				zone[_zone(ar, p)] += 1
				if c.global_basis.y.y < 0.35:
					flips += 1
			air[c] = air[c] + 1 if c.in_air else 0
			airmax = maxi(airmax, air[c])
			if f % 240 == 239:
				if p.distance_to(last[c]) < 1.0:
					stuck[c] += 1
				last[c] = p
	_csv.close()
	m.player.ai = null
	var alive := 0
	var hp1 := 0.0
	var st := 0
	for c in m.cars:
		if is_instance_valid(c):
			alive += 1 if c.alive else 0
			hp1 += maxf(0.0, c.hp)
			st += stuck.get(c, 0)
	var types := ""
	for c in m.cars:
		if is_instance_valid(c):
			types += c.type_id + " "
	print("PARTIE vehicules=%d (%s) vivants=%d arrets_4s=%d sorties=%d hauteur_max=%.2f plus_long_vol=%.2f s retournes_x0.2s=%d pv_perdus=%.0f presence=%s" % [m.cars.size(), types.strip_edges(), alive, st, outs, hmax, airmax / 60.0, flips, hp0 - hp1, str(zone)])


func _zone(ar: Node, p: Vector3) -> String:
	var t: float = p.z - CoteData.shore_z(p.x)
	if ar.tar_at(p.x, p.z) > 0.4:
		return "roche"
	if t < 0.0:
		return "eau"
	if t < 13.0:
		return "rivage"
	var b: Array = CoteData.BIG
	var u: float = (p.x - b[0]) * b[2] + (p.z - b[1]) * b[3]
	var v: float = (p.x - b[0]) * b[3] - (p.z - b[1]) * b[2]
	if absf(u) < 42.0 and absf(v) < 34.0:
		return "grande_dune"
	return "dunes" if ar.mud_at(p.x, p.z) > 0.48 else "plage"


## Saut de la Grande Dune : le véhicule part à 34 m de la crête, plein gaz, à chaque vitesse de SAUT_V, d'est en ouest
## puis d'ouest en est. Temps en l'air, hauteur, assiette à la réception, véhicule retourné ou non, points de vie.
func _saut(m: Node, car_id: String) -> void:
	var p = m.player
	for c in m.cars:
		if c != p:
			c.hold = true
			c.freeze = true
			c.global_position.y = -40.0
	var b: Array = CoteData.BIG
	for dir in [1.0, -1.0]:
		for v0: float in SAUT_V:
			var hd := atan2(b[2] * dir, b[3] * dir)
			var hp0: float = p.hp
			p.last_hit_t = p.sim_t          # épreuve en solitaire : la règle du contact obligatoire (60 s) n'est pas en cause
			_put(m, p, b[0] - 34.0 * dir * b[2], b[1] - 34.0 * dir * b[3], hd, v0)
			Input.action_press("accelerate")
			var air := 0
			var airmax := 0
			var hmax := 0.0
			var vtop := 0.0
			var pitch := 0.0
			var land := 0.0
			var was := false
			var pmax := 0.0
			for f in 420:
				await physics_frame
				var pos: Vector3 = p.global_position
				var h: float = pos.y - m.arena.height_at(pos.x, pos.z)
				var u: float = ((pos.x - b[0]) * b[2] + (pos.z - b[1]) * b[3]) * dir
				if absf(u) < 2.0:
					vtop = maxf(vtop, p.linear_velocity.length())
				if u > 56.0:
					break
				if p.in_air and u > -6.0:
					air += 1
					hmax = maxf(hmax, h)
					pmax = maxf(pmax, rad_to_deg(asin(clampf(p.global_basis.z.y, -1.0, 1.0))))
					was = true
				else:
					if was and air > airmax:
						airmax = air
						land = u
						pitch = pmax
					air = 0
					was = false
			Input.action_release("accelerate")
			var up: float = p.global_basis.y.y
			print("SAUT vehicule=%s sens=%s entree=%.0f m/s crete=%.1f m/s vol=%.2f s hauteur=%.2f m reception=%.0f m apres la crete cabrage_max=%.0f deg debout=%s pv %.0f -> %.0f" % [car_id, "est-ouest" if dir > 0.0 else "ouest-est", v0, vtop, airmax / 60.0, hmax, land, pitch, "oui" if up > 0.6 else "NON", hp0, p.hp])
			p.global_basis = Basis.IDENTITY
			p.angular_velocity = Vector3.ZERO
			p.linear_velocity = Vector3.ZERO
			for f in 30:
				await physics_frame
	for c in m.cars:
		c.freeze = false


## Sable : départ arrêté plein gaz sur 5 s, cap à l'ouest, sur trois sols. Vitesse à 1,7 s, 3,3 s et 5 s, sable moyen.
func _sable(m: Node, car_id: String) -> void:
	var p = m.player
	for c in m.cars:
		if c != p:
			c.hold = true
			c.freeze = true
			c.global_position.y = -40.0
	for s: Array in [["rivage compact", 52.0, -53.0], ["plateau", 40.0, 4.0], ["sable sec", 12.0, 46.0]]:
		_put(m, p, s[1], s[2], -PI * 0.5, 0.0)
		p.last_hit_t = p.sim_t
		if OS.get_environment("ABIME") == "1":
			p.hp = 30.0
			for k in 4:
				p.wd[k] = 60.0
		for f in 20:
			await physics_frame
		Input.action_press("accelerate")
		var v := [0.0, 0.0, 0.0]
		var mud := 0.0
		var mid := Vector3.ZERO          # une roue arrière à mi-course : la trace qu'elle laisse
		var body := 0.0                  # hauteur de la caisse au-dessus du relief, dernière seconde
		for f in 300:
			await physics_frame
			mud += m.arena.mud_at(p.global_position.x, p.global_position.z)
			if f % 100 == 99:
				v[f / 100] = p.linear_velocity.length()
			if f == 150:
				mid = p.global_transform * Vector3(float(p.wheels[2]["x"]), 0.0, float(p.wheels[2]["z"]))
			if f >= 240:
				body += p.global_position.y - m.arena.height_at(p.global_position.x, p.global_position.z)
		var d5 := absf(p.global_position.x - float(s[1]))
		Input.action_release("accelerate")
		print("SABLE vehicule=%s sol=%s sable_meuble=%.2f v1,7s=%.1f v3,3s=%.1f v5s=%.1f m/s distance=%.0f m trace=%.0f mm sous_les_roues=%.0f mm caisse=%.3f m" % [car_id, s[0], mud / 300.0,
			v[0], v[1], v[2], d5, m.arena.rut_at(mid.x, mid.z) * 1000.0, _under(m, p), body / 60.0])
		p.linear_velocity = Vector3.ZERO
		p.angular_velocity = Vector3.ZERO
	for c in m.cars:
		c.freeze = false


## Creux moyen sous les quatre roues (mm) : ce que lit la physique à cet instant.
func _under(m: Node, c: Node) -> float:
	var s := 0.0
	for w: Dictionary in c.wheels:
		var q: Vector3 = c.global_transform * Vector3(float(w["x"]), 0.0, float(w["z"]))
		s += m.arena.rut_at(q.x, q.z)
	return s * 250.0


## Traces et enfoncement : le véhicule roule 2,5 s vers l'ouest (vers le soleil) puis freine jusqu'à l'arrêt, sur le
## sable ferme du rivage, dans le sable sec et dans la dune. Une capture de l'arrière (les deux traces vers la
## caméra), une d'une roue arrière de près, et les profondeurs lues par la physique.
func _traces(m: Node, prefix: String, car_id: String) -> void:
	var p = m.player
	for c in m.cars:
		if c != p:
			c.hold = true
			c.freeze = true
			c.global_position.y = -40.0
	for s: Array in [["rivage", 40.0, -53.0], ["sec", -14.0, 42.0], ["dune", -26.0, 52.0]]:
		if OS.get_environment("SOL") not in ["", s[0]]:
			continue
		p.hold = false
		p.last_hit_t = p.sim_t
		_put(m, p, s[1], s[2], -PI * 0.5, 0.0)
		for f in 20:
			await physics_frame
		Input.action_press("accelerate")
		var mid := Vector3.ZERO
		for f in 150:
			await physics_frame
			if f == 75:
				mid = p.global_transform * Vector3(float(p.wheels[2]["x"]), 0.0, float(p.wheels[2]["z"]))
		Input.action_release("accelerate")
		Input.action_press("brake")
		var rolling := _under(m, p)
		for f in 240:
			await physics_frame
			if p.linear_velocity.length() < 0.4:
				break
		Input.action_release("brake")
		p.hold = true
		for f in 150:            # le voile de sable levé par les roues est retombé
			await physics_frame
		var xf: Transform3D = p.global_transform
		var pos: Vector3 = xf.origin
		var fw: Vector3 = xf.basis.z
		var sd: Vector3 = xf.basis.x
		print("TRACES vehicule=%s sol=%s sable_meuble=%.2f trace=%.0f mm sous_les_roues=%.0f mm (en roulant %.0f mm) caisse=%.3f m" % [car_id, s[0],
			m.arena.mud_at(pos.x, pos.z), m.arena.rut_at(mid.x, mid.z) * 1000.0, _under(m, p), rolling, pos.y - m.arena.height_at(pos.x, pos.z)])
		# Caméras posées par rapport au sol, du côté du soleil (hors de l'ombre du véhicule), mêmes cotes que
		# cote_web.js : 9 m derrière et 2,5 m de côté, à 2 m ; à 2,1 m de la roue arrière de ce côté, à 0,75 m.
		var gy: float = m.arena.height_at(pos.x, pos.z)
		var sun := sd * signf(sd.x * SUN_XZ.x + sd.z * SUN_XZ.y)
		var wk := 2 if signf(float(p.wheels[2]["x"])) == signf(sd.dot(sun)) else 3
		var wl: Vector3 = xf * Vector3(float(p.wheels[wk]["x"]), 0.0, float(p.wheels[wk]["z"]))
		wl.y = m.arena.height_at(wl.x, wl.z)
		for shot: Array in [["traces", Vector3(pos.x, gy + 2.0, pos.z) - fw * 9.0 + sun * 2.5, Vector3(pos.x, gy, pos.z) - fw * 2.5, 58.0],
				["roue", wl + sun * 2.1 - fw * 1.1 + Vector3(0.0, 0.75, 0.0), wl - fw * 0.5 + Vector3(0.0, 0.15, 0.0), 40.0]]:
			var free := Camera3D.new()
			m.add_child(free)
			free.fov = shot[3]
			free.far = 1600.0
			free.global_position = shot[1]
			free.look_at(shot[2], Vector3.UP)
			await _shoot(m, free, "%s_%s_%s.png" % [prefix, shot[0], s[0]])
			free.queue_free()
		p.hold = false
	for c in m.cars:
		c.freeze = false


## Capture en gardant le HUD (annonce et compte à rebours du tsunami).
func _hud_shot(m: Node, path: String) -> void:
	paused = true
	for node in m.get_children():
		if node is CanvasLayer:
			node.visible = true          # _shoot les cache
	m.cam.make_current()
	RenderingServer.render_loop_enabled = true
	for i in 3:                          # peu d'images : le grand texte ne dure qu'une seconde
		await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(path)
	print("CAPTURE ", path)
	RenderingServer.render_loop_enabled = false
	paused = false


## Temps d'image, jeu en pause (même image d'un tirage à l'autre) : médiane de n images.
func _frame_ms(cam: Camera3D, n: int) -> float:
	paused = true
	cam.make_current()
	RenderingServer.render_loop_enabled = true
	for i in 6:
		await RenderingServer.frame_post_draw
	var dts: Array[float] = []
	var tp := Time.get_ticks_usec()
	for i in n:
		await RenderingServer.frame_post_draw
		var tn := Time.get_ticks_usec()
		dts.append((tn - tp) / 1000.0)
		tp = tn
	RenderingServer.render_loop_enabled = false
	paused = false
	dts.sort()
	return dts[n / 2]


## La vague de Pacific Fury : voir l'en-tête.
func _tsunami(m: Node, prefix: String, n_time: int) -> void:
	var T: Array = CoteData.TSU
	# Classes du jeu chargées ici : nommées en tête de script, elles se compileraient avant les autoloads.
	var tsu_class = load("res://scripts/arena/tsunami.gd")
	var ts = tsu_class.inst
	if ts == null:
		print("TSUNAMI ECHEC : pas de vague dans cette arène")
		return
	var t1: float = float(T[0]) + float(T[1])
	var others: Array = []
	for c in m.cars:
		if c != m.player:
			others.append(c)
	# [véhicule, x, z, cap, noyé attendu, nom]
	var sh := func(x: float, d: float) -> float: return CoteData.shore_z(x) + d
	var set_up := [[m.player, -20.0, sh.call(-20.0, 5.0), PI * 0.5, true, "sable à 5 m"], [others[0], -30.0, 30.0, PI * 0.5, true, "plateau, entre les buttes"],
		[others[1], -172.0, 40.0, 0.0, false, "plateau de l'hôtel, derrière les maisons"], [others[2], -45.0, 65.0, PI * 0.5, true, "fond du plateau"],
		[others[3], 40.0, 40.0, 0.17, true, "crête de la Grande Dune"], [others[4], -172.0, 60.0, 0.0, false, "plateau de l'hôtel, au fond"],
		[others[5], 22.0, sh.call(22.0, 3.0), PI, false, "IA au bord de l'eau"], [others[6], -104.0, 50.0, PI, false, "IA au coin nord-ouest"]]
	# Lecture des deux cartes : [x, z, inondé attendu] ; mêmes points dans cote_web.js, mêmes valeurs attendues à l'écran.
	var spots := [[-30.0, -20.0, true], [40.0, -34.0, true], [40.0, -8.0, true], [40.0, 34.0, true], [40.0, 50.0, true], [-28.0, 17.0, true], [-22.0, 54.0, true], [-107.0, 0.0, true], [-68.0, 50.0, true], [-90.0, 20.0, true], [-120.0, 50.0, false],
		[-45.0, 66.0, true], [-4.0, 70.0, true], [128.0, 43.0, false], [108.0, 43.0, false], [-172.0, 61.0, false], [-150.0, -9.0, true], [60.0, 60.0, true], [78.0, -56.0, true], [92.0, -44.0, true], [92.0, -10.0, true]]
	m.cam.mode = 0
	m.cam._ready_once = false
	for q: Array in set_up:
		_put(m, q[0], q[1], q[2], q[3], 0.0)
		q[0].hold = true
		q[0].last_hit_t = q[0].sim_t
	var fails := 0
	var txt := PackedStringArray()
	for q: Array in spots:
		txt.append("%.0f;%.0f %.2f %.1f" % [q[0], q[1], tsu_class.edge(q[0], q[1]), tsu_class.path(q[0], q[1])])
		if tsu_class.floods(q[0], q[1]) != q[2]:
			fails += 1
			print("TSUNAMI ECHEC : carte de l'inondation en (%.0f ; %.0f)" % [q[0], q[1]])
	print("TSUNAMI cartes (x;z bord chemin) : ", " | ".join(txt))
	var caught := {}
	var step := func(sec: float) -> void:
		for i in roundi(sec * 60.0):
			await physics_frame
			for q: Array in set_up:
				q[0].last_hit_t = q[0].sim_t          # pas de disqualification pendant l'essai
				if q[0].alive and q[0].hold:
					q[0].hp = 100.0                   # les IA lâchées chargent les véhicules posés : ils ne doivent périr que noyés
				if q[0].drowned and not caught.has(q[0]):
					caught[q[0]] = ts.t - t1
	var free := Camera3D.new()
	m.add_child(free)
	free.fov = 62.0
	free.far = 1600.0
	var views := {"plage": [Vector3(-46.0, 4.2, -46.0), Vector3(-8.0, 0.4, -57.0)], "large": [Vector3(-22.0, 24.0, -6.0), Vector3(-12.0, 2.0, -64.0)], "roche": [Vector3(70.0, 17.0, 4.0), Vector3(80.0, 6.0, -44.0)], "creux": [Vector3(-2.0, 16.0, 24.0), Vector3(-34.0, 10.0, 0.0)], "ouest": [Vector3(-96.0, 18.0, 20.0), Vector3(-150.0, 12.0, 16.0)], "fond": [Vector3(-8.0, 18.0, 50.0), Vector3(-52.0, 10.0, 69.0)]}
	var snap := func(v: String, tag: String) -> void:
		free.global_position = views[v][0]
		free.look_at(views[v][1], Vector3.UP)
		await _shoot(m, free, "%s_tsu_%s_%s.png" % [prefix, tag, v])
	var calm := 0.0
	if n_time > 0:
		free.global_position = views["plage"][0]
		free.look_at(views["plage"][1], Vector3.UP)
		calm = await _frame_ms(free, n_time)
	await step.call(0.5)
	if ts.phase != 0 or ts.hud_line(m.player)[0] != "":
		fails += 1
		print("TSUNAMI ECHEC : alerte avant l'heure (phase %d)" % ts.phase)
	await snap.call("plage", "0_calme")
	# ---- alerte
	ts.t = float(T[0]) - 0.4
	for i in 60:
		await step.call(1.0 / 60.0)
		if ts.phase == 1:
			break
	var line: Array = ts.hud_line(m.player)
	print("TSUNAMI alerte : phase %d, t %.2f s, HUD « %s » (joueur en danger : %s)" % [ts.phase, ts.t, line[0], line[1]])
	if ts.phase != 1 or not line[1] or not String(line[0]).contains("PRENDS DE LA HAUTEUR"):
		fails += 1
		print("TSUNAMI ECHEC : alerte ou ligne du HUD")
	var safe: Array = ts.hud_line(others[4])
	if safe[1] or not String(safe[0]).contains("abri"):
		fails += 1
		print("TSUNAMI ECHEC : la dune est annoncée en danger (« %s »)" % safe[0])
	await _hud_shot(m, "%s_tsu_1_eau.png" % prefix)
	await step.call(1.3)
	await _hud_shot(m, "%s_tsu_1_alerte.png" % prefix)
	others[5].hold = false
	others[6].hold = false
	# ---- la mer se retire, la vague approche
	await step.call(float(T[0]) + 10.0 - ts.t)
	await snap.call("large", "2_retrait")
	await snap.call("plage", "2_retrait")
	await step.call(t1 - 3.5 - ts.t)
	# Le véhicule de la dune devient une épave éteinte et endormie, laissée à 10 m du rivage.
	var wreck = others[4]
	wreck.hold = false
	_put(m, wreck, -60.0, sh.call(-60.0, 10.0), 0.4, 0.0)
	wreck.die()
	for q: Array in set_up:
		if q[0] == wreck:
			q[1] = -60.0
			q[2] = sh.call(-60.0, 10.0)
			q[4] = true
			q[5] = "épave endormie à 10 m"
	await step.call(1.0)
	wreck.cool()
	wreck._sleep(true)
	await step.call(t1 - 2.0 - ts.t)
	for q: Array in set_up:
		if q[0].hold:                   # une IA qui fuit a pu pousser un véhicule posé : remis à sa place avant la vague
			_put(m, q[0], q[1], q[2], q[3], 0.0)
	print("TSUNAMI épave endormie avant la vague : %s" % wreck.asleep)
	await step.call(t1 - 1.5 - ts.t)
	await snap.call("large", "3_approche")
	await snap.call("plage", "3_approche")
	var wall := 0.0
	if n_time > 0:                      # la grande vague occupe le haut de l'image
		free.global_position = views["plage"][0]
		free.look_at(views["plage"][1], Vector3.UP)
		wall = await _frame_ms(free, n_time)
	await step.call(t1 - 0.35 - ts.t)
	await snap.call("plage", "4_deferle")
	await snap.call("roche", "4_deferle")
	# ---- la vague court sur le sable
	await step.call(t1 + 0.6 - ts.t)
	await snap.call("plage", "5_front")
	if not m.arena.decor.cote.vague.visible or tsu_class.state(ts.t)[9] < 0.99:
		fails += 1
		print("TSUNAMI ECHEC : la grande vague n'est pas dessinée")
	await step.call(t1 + 1.9 - ts.t)
	await snap.call("plage", "6_inonde")
	await snap.call("large", "6_inonde")
	await snap.call("roche", "6_inonde")
	if n_time > 0:
		free.global_position = views["plage"][0]
		free.look_at(views["plage"][1], Vector3.UP)
		var wet: float = await _frame_ms(free, n_time)
		print("TSUNAMI TEMPS_IMAGE_MS mer calme %.1f, grande vague %.1f, plage inondée %.1f (médiane de %d images, vue « plage », jeu en pause)" % [calm, wall, wet, n_time])
	await step.call(t1 + 2.9 - ts.t)
	await snap.call("creux", "6_inonde")
	await step.call(t1 + 5.0 - ts.t)
	await snap.call("ouest", "6_inonde")
	# Le front n'est pas encore aux buttes : les IA doivent avoir gagné une butte.
	await step.call(t1 + 6.8 - ts.t)
	for k in [5, 6]:
		var c = others[k]
		var p: Vector3 = c.global_position
		print("TSUNAMI IA %d en (%.0f ; %.0f) à l'arrivée de la vague, à %.1f m du bord de l'eau (sol inondable : %s)" % [k, p.x, p.z, -tsu_class.edge(p.x, p.z), tsu_class.floods(p.x, p.z)])
		if tsu_class.floods(p.x, p.z):
			fails += 1
			print("TSUNAMI ECHEC : une IA est restée dans la bande inondable")
		c.hold = true                   # la suite se joue véhicules à l'arrêt : même bilan d'un tirage à l'autre
	await step.call(t1 + 11.0 - ts.t)
	await snap.call("fond", "6_inonde")
	await step.call(t1 + float(T[5]) + 6.0 - ts.t)
	await snap.call("creux", "7_reflux")
	await snap.call("plage", "7_reflux")
	await step.call(t1 + float(T[5]) + float(T[6]) + 2.5 - ts.t)
	await snap.call("plage", "8_apres")
	await snap.call("large", "8_apres")
	# ---- bilan
	for q: Array in set_up:
		var c = q[0]
		var p: Vector3 = c.global_position
		var off: bool = not c.visible and c.asleep and c.freeze
		var ok: bool = c.drowned == q[4] and c.alive != q[4] and (off if q[4] else c.visible)
		print("TSUNAMI %s : %s%s, pv %.0f, sol %.2f m, position (%.1f ; %.1f ; %.1f)%s" % [q[5], "noyé" if c.drowned else "épargné",
			(" %.2f s après le rivage, caché et éteint : %s" % [caught.get(c, -99.0), off]) if c.drowned else "", c.hp,
			m.arena.height_at(q[1], q[2]), p.x, p.y, p.z, "" if ok else "   <-- ECHEC"])
		if not ok:
			fails += 1
	var u: Vector4 = m.arena.ground_mat.get_shader_parameter("tsu")
	var alive := 0
	for c in m.cars:
		if c.alive:
			alive += 1
	print("TSUNAMI fin : phase %d, mer (%.2f ; %.2f ; %.0f ; %.2f), %d véhicules en course, état du match %d" % [ts.phase, u.x, u.y, u.z, u.w, alive, m.state])
	if ts.phase != 4 or u.z < 9000.0 or absf(u.x) + absf(u.y) + absf(u.w) > 0.0 or alive != 3 or m.arena.decor.cote.vague.visible:
		fails += 1
		print("TSUNAMI ECHEC : fin de vague")
	print("TSUNAMI conforme" if fails == 0 else "TSUNAMI ECHECS %d" % fails)
	free.queue_free()
