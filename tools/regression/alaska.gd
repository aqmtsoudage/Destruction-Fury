extends SceneTree
## Alaska : captures en caméra de jeu, essais de conduite sur neige et sur glace, partie d'IA, règle « transmission
## intégrale » et temps d'image, avec la même caméra, la même graine et les mêmes voitures avant et après un
## changement. Pendant web : alaska_web.js.
## Usage (affichage virtuel, rendu logiciel) :
##   xvfb-run -a godot --rendering-driver opengl3 --path . --script tools/regression/alaska.gd -- <qualité 0-3> <préfixe> <vues> [images_mesurées] [voiture] [largeur]
## Vues, séparées par des virgules : une clé de POSES (voiture posée, une demi-seconde de roulage, caméra de poursuite),
## une clé de CAMS (caméra libre), « accrochage » (choc de face sur la plaine puis retour dans la course),
## « parcours » (la voiture suit PARCOURS au pilote automatique : hauteur au-dessus du sol, temps en l'air, assiette),
## « glace » (même virage à fond sur la neige tassée puis sur la glace du lac : dérive et rayon comparés),
## « crete » (la crête de la trouée centrale prise à fond dans les deux sens : temps en l'air, assiette à la réception),
## « partie » (60 s de jeu des IA : voitures bloquées, sorties, tonneaux, trajectoires dans <préfixe>_partie.csv),
## « partie_lac » (la même, les douze voitures posées en cercle sur la glace du lac),
## « regle » (transmissions : véhicules admis et refusés, grilles tirées).
## « parcours », « glace », « crete » et « partie » abîment la voiture : à lancer à part des poses.
## NUIT=1 : nuit polaire (sinon crépuscule polaire). NEIGE=1 : chutes de neige déjà pleines. FIGE=1 : temps d'image avec les voitures à l'arrêt.
## Douze voitures, graine 4242. Temps d'image : llvmpipe, valable en relatif seulement.

## Voiture du joueur : [x, z, cap, vitesse m/s] ; cap 0 = vers +z (le lac et le glacier).
const POSES := {
	"plaine": [0.0, -8.0, 0.0, 14.0],
	"revelation": [0.0, -63.0, 0.0, 15.0],
	"crete_vue": [0.0, -52.0, 0.0, 12.0],
	"lac": [-34.0, 54.0, PI * 0.5, 16.0],
	"lac_nord": [10.0, 44.0, 0.3, 14.0],
	"pont": [91.0, -18.0, 0.0, 12.0],
	"montee": [0.0, -20.0, PI, 14.0],
	"boucle": [-60.0, -70.0, PI * 0.5, 18.0],
	"ravin": [74.0, 26.0, -2.3, 12.0],
	"refuge": [-84.0, 14.0, -1.9, 9.0],
}
const CAMS := {
	"ensemble": [Vector3(-78.0, 46.0, -104.0), Vector3(10.0, 0.0, 22.0)],
	"dessus": [Vector3(0.0, 190.0, -0.1), Vector3(0.0, 0.0, 0.0)],
	"panorama": [Vector3(0.0, 9.5, -72.0), Vector3(4.0, 16.0, 200.0)],
	"glacier": [Vector3(-24.0, 3.2, 22.0), Vector3(6.0, 26.0, 300.0)],
	"chalet": [Vector3(-98.5, 3.4, -24.0), Vector3(-128.0, 4.5, -4.0)],
	"paddock": [Vector3(-92.0, 5.0, 26.0), Vector3(-116.0, 2.0, 4.0)],
	"gouffre_vue": [Vector3(58.0, 15.0, -36.0), Vector3(90.0, -3.0, -50.0)],
	"balcon": [Vector3(66.0, 9.0, -66.0), Vector3(92.0, 2.0, -30.0)],
	"talus": [Vector3(-66.0, 3.2, 26.0), Vector3(-99.0, 2.0, 2.0)],
	"paroi": [Vector3(10.0, 9.0, -50.0), Vector3(-20.0, 8.0, -78.0)],
	"base": [Vector3(88.0, 3.0, 56.0), Vector3(122.0, 3.0, 84.0)],
	"arche": [Vector3(-78.0, 2.4, 4.0), Vector3(-101.0, 4.5, 12.0)],
	"station": [Vector3(-60.0, 4.0, 10.0), Vector3(-236.0, 44.0, 262.0)],
	"foret": [Vector3(30.0, 8.0, -40.0), Vector3(60.0, 9.0, -62.0)],
	"glace_detail": [Vector3(-12.0, 1.3, 50.0), Vector3(2.0, 0.0, 62.0)],
	"neige_detail": [Vector3(-33.0, 1.5, -33.0), Vector3(-33.0, 1.6, -41.0)],
	"pont_vue": [Vector3(80.0, 3.0, -8.0), Vector3(92.0, 0.6, 7.0)],
}
## Rivaux posés sur la plaine et le lac pour les poses (x, z, cap).
const RIVALS := [[7.0, 12.0, 2.6], [-13.0, 19.0, 1.2], [21.0, 22.0, -2.2], [-30.0, 6.0, 1.8], [34.0, 2.0, -1.2], [-6.0, 34.0, 3.0], [48.0, 14.0, -1.6],
	[-20.0, 52.0, 1.6], [16.0, 58.0, -1.0], [-50.0, 24.0, 0.6], [60.0, 40.0, -2.4]]
## Tour d'essai : plaine, lac, ravin, pont, boucle damée, replat de la forêt, les trois trouées dans les deux sens.
const PARCOURS := [[0, -8], [0, 30], [-28, 50], [10, 64], [44, 60], [70, 40], [86, 28], [91, 8], [91, -5], [82, -11], [78, -26], [76, -42], [68, -57], [56, -68], [30, -67], [0, -66], [-30, -67], [-60, -68], [-71, -54], [-80, -28], [-90, 0], [-90, 22], [-84, 40], [-66, 58], [-56, 48], [-20, 40], [0, 10], [0, -30], [0, -62], [30, -66], [46, -66], [52, -62], [52, -30], [20, -4], [-20, -4], [-52, -30], [-52, -62], [-40, -66], [-20, -66], [0, -60], [0, -20], [40, 0], [70, 24], [50, 40], [0, 40]]

var _csv: FileAccess


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	var quality := int(args[0])
	var prefix := String(args[1])
	var views := String(args[2]).split(",", false)
	var n_time := int(args[3]) if args.size() > 3 else 0
	var car_id := String(args[4]) if args.size() > 4 else "jp"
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
	main.arena_kind = int(OS.get_environment("ARENE")) if OS.get_environment("ARENE") != "" else 9
	main.opponents = 11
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
	# NEIGE=0 à 1 : avance les chutes de neige (0,5 : à mi-course ; 1 : pleines) pour les captures et les essais.
	if OS.get_environment("NEIGE") != "":
		m.weather._snow_t = m.weather.SNOW_AT + m.weather.SNOW_RAMP * float(OS.get_environment("NEIGE"))
		m.weather._snow_said = true
		m.weather._process(0.016)
	if "regle" in views:
		_regle(m)
	if "partie" in views:
		await _partie(m, prefix, false)
	if "partie_lac" in views:
		await _partie(m, prefix, true)
	if "parcours" in views:
		await _parcours(m, car_id)
	if "glace" in views:
		await _glace(m, car_id)
	if "gouffre" in views:
		await _gouffre(m, car_id)
	if "crete" in views:
		await _crete(m, car_id)
	for c in m.cars:
		c.hold = c != m.player
	for v0 in views:
		if v0 in ["partie", "partie_lac", "parcours", "glace", "crete", "regle", "gouffre"]:
			continue
		var v := v0
		if v == "accrochage":
			await _accrochage(m, prefix)
			continue
		_rivals(m)
		var nm := "%s_%s.png" % [prefix, v0]
		if POSES.has(v):
			await _pose(m, POSES[v])
			await _shoot(m, m.cam, nm)
		else:
			var free := Camera3D.new()
			m.add_child(free)
			free.fov = 62.0
			free.far = 900.0
			free.global_position = CAMS[v][0]
			free.look_at(CAMS[v][1], Vector3.UP if v != "dessus" else Vector3(0, 0, 1))
			await _shoot(m, free, nm)
			free.queue_free()
	if n_time > 0:
		# Conduite normale (départ sur la plaine, les onze IA roulent, caméra de poursuite), puis mêlée : les douze
		# voitures groupées devant la caméra, toutes en mouvement.
		for ph in ["conduite", "melee"]:
			_rivals(m)
			for c in m.cars:
				c.hold = c != m.player
			await _pose(m, POSES["plaine"])
			if ph == "melee":
				var k := 0
				for c in m.cars:
					if c != m.player:
						_put(m, c, -9.0 + 6.0 * (k % 4), 4.0 + 7.0 * (k / 4), PI + 0.3 * (k % 3 - 1), 6.0)
						k += 1
			for c in m.cars:
				c.hold = OS.get_environment("FIGE") != ""       # FIGE=1 : voitures à l'arrêt, même image avant et après
			RenderingServer.render_loop_enabled = true
			m.cam.make_current()
			for i in 6:
				await RenderingServer.frame_post_draw
			var dts: Array[float] = []
			var tp := Time.get_ticks_usec()
			for i in n_time:
				await RenderingServer.frame_post_draw
				var tn := Time.get_ticks_usec()
				dts.append((tn - tp) / 1000.0)
				tp = tn
			var s := 0.0
			for x in dts:
				s += x
			dts.sort()
			print("TEMPS_IMAGE_MS q=%d %s moyenne %.1f mediane %.1f p95 %.1f max %.1f (%d images, %d x %d) appels %d primitives %d" % [quality, ph, s / n_time, dts[n_time / 2], dts[int(n_time * 0.95)], dts[-1], n_time, root.size.x, root.size.y,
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
			_put(m, c, RIVALS[k % RIVALS.size()][0], RIVALS[k % RIVALS.size()][1], RIVALS[k % RIVALS.size()][2], 0.0)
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


## Choc de face sur la plaine, puis cinq secondes pour repartir : le joueur recule, braque et reprend la course.
func _accrochage(m: Node, prefix: String) -> void:
	_rivals(m)
	var o = m.cars[1] if m.cars[1] != m.player else m.cars[2]
	m.cam.mode = 0
	m.cam._ready_once = false
	_put(m, m.player, 0.0, -12.0, 0.0, 12.0)
	_put(m, o, 0.6, 14.0, PI, 11.0)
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
			_put(m, c, -40.0 + 3.5 * m.cars.find(c), 20.0, 0.0, 0.0)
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
	var hpp: float = p.hp
	var hits := ""
	while k < PARCOURS.size() and n < 6000:
		var pos: Vector3 = p.global_position
		var t := Vector2(PARCOURS[k][0], PARCOURS[k][1])
		var d := t - Vector2(pos.x, pos.z)
		if d.length() < 7.0:
			k += 1
			continue
		var f: Vector3 = p.global_basis.z
		var e := wrapf(atan2(d.x, d.y) - atan2(f.x, f.z), -PI, PI)
		var sp: float = p.linear_velocity.length()
		for a in ["accelerate", "brake", "steer_left", "steer_right"]:
			Input.action_release(a)
		if absf(e) > 0.06:
			Input.action_press("steer_left" if e > 0.0 else "steer_right", clampf(absf(e) * 2.2, 0.0, 1.0))
		# Freine comme un joueur : la vitesse au point suivant dépend de l'angle du virage qui y commence.
		var vc := 26.0
		# Comme un joueur : moins vite et freinage plus tôt sur la glace (adhérence réduite de 45 %).
		var ic: float = m.arena.ice_at(pos.x, pos.z)
		var dec := 12.0 * (1.0 - 0.6 * ic)
		if k + 1 < PARCOURS.size():
			var d2 := Vector2(PARCOURS[k + 1][0], PARCOURS[k + 1][1]) - t
			vc = maxf(9.0, 26.0 - 17.0 * minf(1.0, absf(d.angle_to(d2)) / 1.5)) * (1.0 - 0.3 * ic)
		if back > 0:
			back -= 1
			Input.action_release("steer_left")
			Input.action_release("steer_right")
			Input.action_press("steer_right" if e > 0.0 else "steer_left")
			Input.action_press("brake")
		elif sp > sqrt(vc * vc + dec * maxf(0.0, d.length() - 7.0)) or (absf(e) > 0.7 and sp > 11.0 * (1.0 - 0.3 * ic)):
			Input.action_press("brake")
		else:
			Input.action_press("accelerate")
		still = still + 1 if sp < 0.8 and back == 0 else 0
		if still > 60:
			still = 0
			back = 75 + int(90.0 * ic)
			backs += 1
		await physics_frame
		n += 1
		p.last_hit_t = p.get_script().sim_t        # essai en solo : pas de disqualification pour 60 s sans contact
		var h: float = p.global_position.y - m.arena.height_at(p.global_position.x, p.global_position.z)
		if h > 0.45:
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
		if p.hp < hpp - 2.0 and hits.length() < 400:
			hits += " %.0f pv en (%.0f ; %.0f) à %.0f m/s" % [hpp - p.hp, p.global_position.x, p.global_position.z, sp]
		hpp = p.hp
		if not p.alive:
			break
	for a in ["accelerate", "brake", "steer_left", "steer_right"]:
		Input.action_release(a)
	print("PARCOURS_CHOCS voiture=%s :%s" % [car_id, hits if hits != "" else " aucun"])
	print("PARCOURS voiture=%s points=%d/%d duree=%.1f s vmax=%.1f m/s en_l_air=%.2f s plus_long=%.2f s en %s hauteur_max=%.2f assiette_max=%.0f deg choc_vertical=%.1f g arret=%d marches_arriere=%d pv=%.0f" % [car_id, k, PARCOURS.size(), n / 60.0, vmax, air / 60.0, airmax / 60.0, worst, hmax, tilt, gmax, stuck, backs, p.hp])
	for c in m.cars:
		c.freeze = false


## 60 s de jeu : les IA poursuivent, le joueur est confié à une IA lui aussi.
func _partie(m: Node, prefix: String, lac: bool) -> void:
	var ar = m.arena
	if lac:
		# Mêlée lancée sur la glace : les douze voitures en cercle sur le lac, tournées vers son milieu.
		for i in m.cars.size():
			var a: float = TAU * float(i) / float(m.cars.size())
			_put(m, m.cars[i], -4.0 + sin(a) * 30.0, 56.0 + cos(a) * 13.0, a + PI, 0.0)
	m.player.ai = load("res://scripts/ai/ai_driver.gd").new(m.player, ar, "medium")
	_csv = FileAccess.open("%s_partie%s.csv" % [prefix, "_lac" if lac else ""], FileAccess.WRITE)
	_csv.store_line("t,voiture,type,x,z,v,hauteur")
	var last := {}
	var stuck := {}
	var hmax := 0.0
	var outs := 0
	var hits := 0
	var _ad = load("res://scripts/arena/alaska_data.gd")
	var zone := {"plaine": 0, "lac": 0, "boucle": 0, "foret": 0, "ravin": 0}
	var rolls := 0
	var vsum := 0.0
	var vn := 0
	var hp0 := 0.0
	for c in m.cars:
		last[c] = c.global_position
		stuck[c] = 0
		hp0 += c.hp
	for f in 3600:
		m.player.ai.think(m.cars, 1.0 / 60.0)
		await physics_frame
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
				zone["lac" if _ad.lake_d(p.x, p.z) < 0.0 else "boucle" if ar.sdf(p.x, p.z) > -13.0 else "foret" if p.z < -44.0 else "ravin" if ar.ice_at(p.x, p.z) > 0.5 else "plaine"] += 1
				vsum += c.linear_velocity.length()
				vn += 1
				if c.global_basis.y.y < 0.3:
					rolls += 1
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
	var types: Array[String] = []
	for c in m.cars:
		types.append(c.type_id)
	print("PARTIE%s voitures=%d vivantes=%d arrets_4s=%d sorties=%d hauteur_max=%.2f pv_perdus=%.0f vitesse_moy=%.1f m/s releves_couche=%d presence=%s types=%s" % ["_LAC" if lac else "", m.cars.size(), alive, st, outs, hmax, hp0 - hp1, vsum / maxf(1.0, vn), rolls, str(zone), ",".join(types)])


## Même manœuvre sur la neige tassée de la plaine puis sur la glace vive du lac : lancé à 15 m/s, volant braqué à fond
## à gauche pendant 2,5 s, gaz maintenus. La glace doit glisser plus (dérive, rayon), sans tête-à-queue brutal.
func _glace(m: Node, car_id: String) -> void:
	var p = m.player
	for c in m.cars:
		if c != p:
			c.hold = true
			c.freeze = true
			c.global_position.y = -40.0
	for t: Array in [["neige", -30.0, -2.0], ["glace", -4.0, 62.0]]:
		# Cherche autour du point un endroit franc (glace vive ou neige sans glace).
		var x0: float = t[1]
		var z0: float = t[2]
		_put(m, p, x0 - 14.0, z0, PI * 0.5, 15.0)
		for a in ["accelerate", "brake", "steer_left", "steer_right"]:
			Input.action_release(a)
		Input.action_press("accelerate")
		for i in 20:
			await physics_frame
		Input.action_press("steer_left")
		var p0: Vector3 = p.global_position
		var h0 := atan2(p.global_basis.z.x, p.global_basis.z.z)
		var drift := 0.0
		var ice := 0.0
		var mud := 0.0
		for i in 150:
			await physics_frame
			var v: Vector3 = p.linear_velocity
			var f: Vector3 = p.global_basis.z
			if v.length() > 2.0:
				drift = maxf(drift, absf(rad_to_deg(wrapf(atan2(v.x, v.z) - atan2(f.x, f.z), -PI, PI))))
			ice += p.ice
			mud += p.mud
		var h1 := atan2(p.global_basis.z.x, p.global_basis.z.z)
		var d: Vector3 = p.global_position - p0
		print("GLACE voiture=%s sol=%s glace_moy=%.2f neige_moy=%.2f cap_tourne=%.0f deg derive_max=%.0f deg deplacement=%.1f m vitesse_fin=%.1f m/s assiette=%.0f deg" % [car_id, t[0], ice / 150.0, mud / 150.0,
			absf(rad_to_deg(wrapf(h1 - h0, -PI, PI))), drift, Vector2(d.x, d.z).length(), p.linear_velocity.length(), rad_to_deg(acos(clampf(p.global_basis.y.y, -1.0, 1.0)))])
		Input.action_release("steer_left")
		Input.action_release("accelerate")
	for c in m.cars:
		c.freeze = false


## Crête de la trouée centrale à fond : montée depuis la plaine (vers le sud), puis descente depuis la forêt (vers le
## nord, le moment signature). Temps en l'air, hauteur, assiette la plus forte, points de vie perdus.
func _crete(m: Node, car_id: String) -> void:
	var p = m.player
	for c in m.cars:
		if c != p:
			c.hold = true
			c.freeze = true
			c.global_position.y = -40.0
	# Départ de la descente à 9 m de la barrière : le plus long véhicule (8 m) ne doit pas être posé dedans.
	for t: Array in [["montee", 4.0, PI, 16.0], ["descente", -69.0, 0.0, 18.0]]:
		_put(m, p, 0.0, t[1], t[2], t[3])
		var hp0: float = p.hp
		for a in ["accelerate", "brake", "steer_left", "steer_right"]:
			Input.action_release(a)
		Input.action_press("accelerate")
		var air := 0
		var run_ := 0
		var airmax := 0
		var hmax := 0.0
		var tilt := 0.0
		var vmax := 0.0
		for i in 420:
			await physics_frame
			var h: float = p.global_position.y - m.arena.height_at(p.global_position.x, p.global_position.z)
			if h > 0.45:
				air += 1
				run_ += 1
				airmax = maxi(airmax, run_)
			else:
				run_ = 0
			hmax = maxf(hmax, h)
			tilt = maxf(tilt, rad_to_deg(acos(clampf(p.global_basis.y.y, -1.0, 1.0))))
			vmax = maxf(vmax, p.linear_velocity.length())
			p.last_hit_t = p.get_script().sim_t
			if absf(p.global_position.z - float(t[1])) > 62.0:
				break
		Input.action_release("accelerate")
		print("CRETE voiture=%s sens=%s vmax=%.1f m/s en_l_air=%.2f s plus_long=%.2f s hauteur_max=%.2f assiette_max=%.0f deg pv %.0f -> %.0f arrivee (%.0f ; %.0f)" % [car_id, t[0], vmax, air / 60.0, airmax / 60.0, hmax, tilt, hp0, p.hp,
			p.global_position.x, p.global_position.z])
	for c in m.cars:
		c.freeze = false


## Gouffre : une voiture lancée dedans est détruite ; une voiture poussée dedans aussi, au crédit de celle qui pousse ;
## longer le bord à 3 m ne fait tomber personne ; l'épave reste dans l'aire.
func _gouffre(m: Node, car_id: String) -> void:
	var p = m.player
	var other = null
	for c in m.cars:
		if c != p:
			c.hold = true
			if other == null:
				other = c
			else:
				c.freeze = true
				c.global_position.y = -60.0
	other.freeze = true
	other.global_position = Vector3(-60.0, 0.6, 30.0)
	# 1. Longer le bord, à 3,5 m, plein gaz : personne ne tombe.
	_put(m, p, 80.2, -24.0, PI, 14.0)
	for a in ["accelerate", "brake", "steer_left", "steer_right"]:
		Input.action_release(a)
	Input.action_press("accelerate")
	var dmin := 1e9
	for i in 150:
		await physics_frame
		p.last_hit_t = p.get_script().sim_t
		dmin = minf(dmin, AlaskaData.gorge_d(p.global_position.x, p.global_position.z))
		if p.global_position.z < -46.0:
			break
	print("GOUFFRE voiture=%s essai=bord vivant=%s distance_min_au_vide=%.1f m pv=%.0f arrivee (%.0f ; %.0f)" % [car_id, p.alive, dmin, p.hp, p.global_position.x, p.global_position.z])
	# 2. Poussée : le joueur pousse une rivale à l'arrêt, posée à 4 m du bord, puis freine.
	other.freeze = false
	_put(m, other, 81.0, -42.0, PI * 0.5, 0.0)
	_put(m, p, 70.0, -42.0, PI * 0.5, 14.0)
	var k0: int = p.kills
	var t_dead := -1
	for i in 360:
		await physics_frame
		p.last_hit_t = p.get_script().sim_t
		if AlaskaData.gorge_d(p.global_position.x, p.global_position.z) < 5.0:
			Input.action_release("accelerate")
			Input.action_press("brake")
		if not other.alive and t_dead < 0:
			t_dead = i
			break
	Input.action_release("brake")
	print("GOUFFRE voiture=%s essai=poussee rivale_detruite=%s tombee=%s a %.2f s y=%.1f | joueur vivant=%s pv=%.0f eliminations +%d distance_au_vide=%.1f m" % [car_id, not other.alive, other.fell, t_dead / 60.0,
		other.global_position.y, p.alive, p.hp, p.kills - k0, AlaskaData.gorge_d(p.global_position.x, p.global_position.z)])
	# 3. Chute : le joueur fonce dans le vide.
	_put(m, p, 68.0, -50.0, PI * 0.5, 16.0)
	Input.action_press("accelerate")
	var t_fall := -1
	var y_dead := 0.0
	for i in 300:
		await physics_frame
		if not p.alive and t_fall < 0:
			t_fall = i
			y_dead = p.global_position.y
			Input.action_release("accelerate")
		if t_fall >= 0 and i > t_fall + 150:
			break
	print("GOUFFRE voiture=%s essai=chute detruite=%s tombee=%s a %.2f s y=%.1f | epave en (%.1f ; %.1f ; %.1f) dans_l_aire=%s" % [car_id, not p.alive, p.fell, t_fall / 60.0, y_dead,
		p.global_position.x, p.global_position.y, p.global_position.z, m.arena.sdf(p.global_position.x, p.global_position.z) < 0.6])
	for c in m.cars:
		c.freeze = false


## Règle « transmission intégrale » : ce que dit Arena.allows pour chaque véhicule, et la grille réellement posée.
func _regle(m: Node) -> void:
	var A = load("res://scripts/arena/arena.gd")
	var T: Dictionary = load("res://scripts/data/vehicle_types.gd").TYPES
	var ok: Array[String] = []
	var no: Array[String] = []
	for id: String in T.keys():
		if A.allows(A.ALASKA, id):
			ok.append(id)
		else:
			no.append("%s(%s)" % [id, T[id].get("drive", "?")])
	var bad := 0
	for id in ok:
		if T[id].get("drive", "") != "awd":
			bad += 1
	var grid: Array[String] = []
	var gbad := 0
	for c in m.cars:
		grid.append(c.type_id)
		if not A.allows(m.arena.kind, c.type_id):
			gbad += 1
	var other := 0
	for k in 9:
		for id: String in T.keys():
			if not A.allows(k, id):
				other += 1
	print("REGLE admis=%d [%s] refuses=%d [%s] admis_non_integrale=%d g1=%s e3=%s d1=%s grille=[%s] grille_non_admis=%d refus_autres_arenes=%d" % [ok.size(), ",".join(ok), no.size(), ",".join(no), bad,
		str(A.allows(A.ALASKA, "g1")), str(A.allows(A.ALASKA, "e3")), str(A.allows(A.ALASKA, "d1")), ",".join(grid), gbad, other])
