extends SceneTree
## Une promenade dans les bois : captures (caméra de jeu ou libre), essais de conduite sur tous les itinéraires, grand saut, partie
## d'IA, événements et temps d'image, avec la même caméra, la même graine et les mêmes véhicules. Pendant web : bois_web.js.
## Usage (affichage virtuel, rendu logiciel) :
##   xvfb-run -a godot --rendering-method mobile --path . --script tools/regression/bois.gd -- <qualité 0-3> <préfixe> <vues> [images_mesurées] [véhicule] [largeur]
## Vues, séparées par des virgules : une clé de POSES (véhicule posé, une demi-seconde de roulage, caméra de poursuite) ; une clé
## de CAMS (caméra libre) ; « itineraires » (pilote automatique : boucle dans les deux sens, puis chaque sentier dans les deux
## sens, dont le pont, le dessous du tronc couché et le gué ; durée, vitesse, temps en l'air, arrêts, points de vie) ; « saut »
## (le grand saut à cinq vitesses, dans l'axe puis à contresens) ; « partie » (40 s de jeu des IA : véhicules bloqués, sorties,
## retournements, zones fréquentées, trajectoires dans <préfixe>_partie.csv) ; « evenements » (rafale, envol, vague dorée,
## cervidés, cascade : une capture chacun).
## « itineraires », « saut » et « partie » abîment le véhicule : à lancer à part des captures.
## JOUR=<0 à 1> fige l'heure (0,12 par défaut : après-midi ; 1 : soir), NUIT=1, TEMPS=rain ou fog. FIGE=1 : temps d'image avec les
## véhicules à l'arrêt. ITI=<n,n> : seulement ces itinéraires. Huit véhicules tirés dans toutes les catégories, graine 4242.
## Temps d'image : llvmpipe ou lavapipe, valable en relatif seulement.

## Véhicule du joueur : [x, z, cap, vitesse m/s] ; cap 0 = vers +z, PI/2 = vers +x.
const POSES := {
	"depart": [-46.0, -20.0, 1.1, 0.0],
	"clairiere": [-50.0, -14.0, 1.35, 12.0],
	"boucle_o": [-93.4, -4.0, 0.0, 15.0],
	"tronc_o": [-92.4, 8.0, 0.1, 15.0],
	"boucle_n": [-70.0, 54.4, 1.0, 14.0],
	"panorama": [28.0, 69.4, 1.5, 15.0],
	"pont_o": [55.0, 60.8, 2.35, 12.0],
	"elan": [-12.0, 0.5, 1.64, 20.0],
	"envol": [6.0, -0.7, 1.64, 24.0],
	"gue_o": [60.0, -52.0, -1.6, 11.0],
	"refuge_o": [91.2, 12.0, 3.1, 13.0],
}
const CAMS := {
	"pano": [Vector3(-70, 34, -60), Vector3(70, 4, 70)],
	"cascade": [Vector3(70, 9, 40), Vector3(142, 34, 118)],
	"cascade2": [Vector3(96, 5, 66), Vector3(142, 30, 118)],
	"clair": [Vector3(-60, 7, -30), Vector3(20, 3, 20)],
	"clair2": [Vector3(20, 3, -30), Vector3(-40, 6, 10)],
	"boucle": [Vector3(-93, 3.2, -4), Vector3(-90, 3, 50)],
	"tronc": [Vector3(-100, 4, 2), Vector3(-80, 4, 34)],
	"pont": [Vector3(48, 8, 30), Vector3(70, 4, 50)],
	"gue": [Vector3(30, 4, -58), Vector3(60, 1, -44)],
	"refuge": [Vector3(107, 7.4, 9), Vector3(125, 7.0, -6)],
	"tremplin": [Vector3(-10, 4, -12), Vector3(30, 3, 0)],
	"porte": [Vector3(-34, 4, -42), Vector3(-34, 5, -70)],
	"dessus": [Vector3(0, 190, -0.1), Vector3(0, 0, 0)],
	"sol": [Vector3(-72, 4.2, -47), Vector3(-66, 2.2, -38)],
	"apercu": [Vector3(-22, 9.5, -16), Vector3(66, 13, 52)],
}
## Rivaux posés dans la clairière pour les captures (x, z, cap).
const RIVALS := [[-24.0, -16.0, 2.6], [-32.0, 2.0, 1.2], [-8.0, -20.0, -2.2], [-40.0, -4.0, 1.8], [2.0, -14.0, -1.2], [-14.0, 8.0, 3.0], [-28.0, 14.0, -1.6]]
const SAUT_V := [9.0, 13.0, 17.0, 21.0, 25.0]

var _csv: FileAccess


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	var quality := int(args[0])
	var prefix := String(args[1])
	var views := String(args[2]).split(",", false)
	var n_time := int(args[3]) if args.size() > 3 else 0
	var car_id := String(args[4]) if args.size() > 4 else "x4"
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
	main.arena_kind = 11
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
	m.weather.day_force = float(OS.get_environment("JOUR")) if OS.get_environment("JOUR") != "" else 0.12
	if OS.get_environment("TEMPS") != "":      # le temps demandé, établi tout de suite
		var kd: Dictionary = m.weather.KINDS[OS.get_environment("TEMPS")]
		m.weather.c = kd["c"]
		m.weather.r = kd["r"]
		m.weather.f = kd["f"]
	if "partie" in views:
		await _partie(m, prefix)
	if "itineraires" in views:
		await _routes(m, car_id)
	if "saut" in views and not "elan" in views:
		await _saut(m, car_id)
	for c in m.cars:
		c.hold = c != m.player
	for v in views:
		if v in ["partie", "itineraires", "saut"]:
			continue
		if v == "evenements":
			await _events(m, prefix)
			continue
		_rivals(m)
		var nm := "%s_%s.png" % [prefix, v]
		if POSES.has(v):
			await _pose(m, POSES[v])
			await _shoot(m, m.cam, nm)
		else:
			await _free_shot(m, CAMS[v][0], CAMS[v][1], nm, v == "dessus")
	if n_time > 0:
		# Dans la clairière, tous les véhicules dans l'image ; puis face à la cascade ; puis dans la futaie.
		for ph in ["clairiere", "panorama", "boucle_n"]:
			_rivals(m)
			for c in m.cars:
				c.hold = c != m.player
			await _pose(m, POSES[ph])
			for c in m.cars:
				c.hold = OS.get_environment("FIGE") != ""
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


## Les rivaux sortent de la scène : épreuve en solitaire.
func _alone(m: Node, on: bool) -> void:
	for c in m.cars:
		if c != m.player:
			c.freeze = on
			if on:
				c.hold = true
				c.global_position.y = -40.0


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


func _free_shot(m: Node, from: Vector3, to: Vector3, path: String, top := false) -> void:
	var free := Camera3D.new()
	m.add_child(free)
	free.fov = 62.0
	free.far = 1500.0
	free.global_position = from
	free.look_at(to, Vector3(0, 0, 1) if top else Vector3.UP)
	await _shoot(m, free, path)
	free.queue_free()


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
	print("CAPTURE %s appels %d primitives %d" % [path, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)])
	RenderingServer.render_loop_enabled = false
	paused = false


## Avance le décor de s secondes sans dessiner, caméra posée, puis photographie.
func _advance(m: Node, s: float) -> void:
	for i in int(s * 30.0):
		m.arena.decor.bois.step(1.0 / 30.0, m.weather)


func _events(m: Node, prefix: String) -> void:
	_rivals(m)
	var b = m.arena.decor.bois
	var free := Camera3D.new()
	m.add_child(free)
	free.fov = 62.0
	free.far = 1500.0
	free.make_current()
	# [nom, caméra, visée, réglage de l'événement, secondes]
	for e: Array in [["envol", Vector3(-62, 5, -26), Vector3(0, 11, 8), "wake_in", 0.0, 3.2], ["doree", Vector3(-62, 5, -26), Vector3(0, 11, 8), "", 0.0, 3.7],
			["rafale", Vector3(-62, 5, -26), Vector3(0, 11, 8), "gust_in", 0.0, 10.5], ["cervides", Vector3(-50, 5.6, -63), Vector3(-108, 4.5, -66), "deer_in", 0.0, 14.0],
			["cascade_voilee", Vector3(36, 8, 69), Vector3(142, 34, 118), "_falls_in", 99.0, 4.0], ["cascade_devoilee", Vector3(36, 8, 69), Vector3(142, 34, 118), "_falls_in", 0.0, 2.6]]:
		free.global_position = e[1]
		free.look_at(e[2])
		if e[3] != "":
			b.set(e[3], e[4])
		if e[0] == "cervides":           # ce trajet-là, dans ce sens-là
			b._paths = [b._paths[0]]
		_advance(m, e[5])
		print("EVENEMENT %s oiseaux=%.1f doree=%.0f/%.2f rafale=%.0f/%.2f cervides=%.1f cascade=%.2f" % [e[0], b.bird_t, b.gold, b.gold_k, b.gust_x, b.gust_a, b.deer_t, b._falls_v])
		await _shoot(m, free, "%s_%s.png" % [prefix, e[0]])
	free.queue_free()


## Pilote automatique le long d'une ligne ; rend [points atteints, durée, vitesse max, plus long vol, arrêts, marches arrière, assiette max].
func _drive(m: Node, line: Array, tag: String) -> void:
	var p = m.player
	var d0 := Vector2(line[1][0] - line[0][0], line[1][1] - line[0][1])
	_put(m, p, line[0][0], line[0][1], atan2(d0.x, d0.y), 6.0)
	p.last_hit_t = p.sim_t
	var k := 1
	var n := 0
	var run_ := 0
	var airmax := 0
	var still := 0
	var back := 0
	var backs := 0
	var stops := 0
	var tilt := 0.0
	var vmax := 0.0
	var hp0: float = p.hp
	var off := -99.0
	var seen: float = p.hp
	var lim := 60 * (20 + line.size() * 2)
	while k < line.size() and n < lim:
		for c in m.cars:                 # règle des 60 s sans contact neutralisée pour tous : sinon la partie se termine en route
			c.last_hit_t = p.sim_t
		var pos: Vector3 = p.global_position
		var t := Vector2(line[k][0], line[k][1])
		var d := t - Vector2(pos.x, pos.z)
		var u := Vector2(line[k][0] - line[k - 1][0], line[k][1] - line[k - 1][1])
		if d.length() < 5.0 or (d.length() < 14.0 and d.dot(u) < 0.0):      # atteint, ou dépassé de près
			k += 1
			continue
		var f: Vector3 = p.global_basis.z
		var e := wrapf(atan2(d.x, d.y) - atan2(f.x, f.z), -PI, PI)
		var sp: float = p.linear_velocity.length()
		var fsp: float = p.linear_velocity.dot(f)
		for a in ["accelerate", "brake", "steer_left", "steer_right"]:
			Input.action_release(a)
		if absf(e) > 0.05:
			Input.action_press("steer_left" if e > 0.0 else "steer_right", clampf(absf(e) * 2.2, 0.0, 1.0))
		# Vitesse que la courbe à venir permet (les cinq points suivants).
		var bend := 0.0
		for q in range(k, mini(k + 4, line.size() - 1)):
			var a0 := Vector2(line[q][0] - line[q - 1][0], line[q][1] - line[q - 1][1])
			var a1 := Vector2(line[q + 1][0] - line[q][0], line[q + 1][1] - line[q][1])
			bend += absf(a0.angle_to(a1))
		var vc := maxf(8.0, 24.0 - 15.0 * bend)
		if back > 0:
			back -= 1
			Input.action_release("steer_left")
			Input.action_release("steer_right")
			Input.action_press("steer_right" if e > 0.0 else "steer_left")
			Input.action_press("brake")
		elif fsp > vc or (absf(e) > 0.7 and fsp > 9.0):      # frein seulement en marche avant : maintenu à l'arrêt, il recule
			Input.action_press("brake")
		else:
			Input.action_press("accelerate")
		still = still + 1 if sp < 0.8 and back == 0 else 0
		if still > 60:
			still = 0
			back = 75
			backs += 1
			if backs < 4:
				print("BLOQUE %s en (%.1f ; %.1f) cap %.2f point %d (%.0f ; %.0f)" % [tag, pos.x, pos.z, atan2(f.x, f.z), k, t.x, t.y])
			if backs > 8:
				break
		await physics_frame
		n += 1
		if p.hp < seen - 3.0:
			print("CHOC %s en (%.0f ; %.0f) point %d : pv %.0f -> %.0f, vitesse %.0f m/s" % [tag, pos.x, pos.z, k, seen, p.hp, sp])
		seen = p.hp
		run_ = run_ + 1 if p.in_air else 0
		airmax = maxi(airmax, run_)
		if sp < 0.8 and n > 60:
			stops += 1
		tilt = maxf(tilt, rad_to_deg(acos(clampf(p.global_basis.y.y, -1.0, 1.0))))
		vmax = maxf(vmax, sp)
		off = maxf(off, m.arena.sdf(pos.x, pos.z))
	for a in ["accelerate", "brake", "steer_left", "steer_right"]:
		Input.action_release(a)
	print("ITINERAIRE %s %s points=%d/%d duree=%.1f s vmax=%.1f m/s plus_long_vol=%.2f s assiette=%.0f deg arrets=%.1f s marches_arriere=%d sortie=%.1f m pv %.0f -> %.0f" % [tag, "OK" if k >= line.size() else "NON FINI", k, line.size(), n / 60.0, vmax, airmax / 60.0, tilt, stops / 60.0, backs, off, hp0, p.hp])


func _routes(m: Node, car_id: String) -> void:
	_alone(m, true)
	var bd := load("res://scripts/arena/bois_data.gd")
	var names := ["raccourci_ouest", "clairiere_nord", "portique", "sentier_sud_ouest", "sentier_nord", "reception_est", "rive_est_nord", "rive_est_sud"]
	var only := OS.get_environment("ITI").split(",", false)
	var loop: Array = (bd.LOOP as Array).duplicate()
	loop.append(loop[0])
	var all := [["boucle", loop]]
	for i in bd.TRAILS.size():
		all.append([names[i], bd.TRAILS[i][0]])
	for i in all.size():
		if not only.is_empty() and not only.has(str(i)):
			continue
		for rev in [false, true]:
			var l: Array = (all[i][1] as Array).duplicate()
			if rev:
				l.reverse()
			m.player.hp = 100.0
			await _drive(m, l, "%s %d %s %s" % [car_id, i, all[i][0], "retour" if rev else "aller"])
	_alone(m, false)


## 40 s de jeu : les IA poursuivent, le joueur est confié à une IA lui aussi.
func _partie(m: Node, prefix: String) -> void:
	var ar = m.arena
	var bd := load("res://scripts/arena/bois_data.gd")
	m.player.ai = load("res://scripts/ai/ai_driver.gd").new(m.player, ar, "medium")
	_csv = FileAccess.open("%s_partie.csv" % prefix, FileAccess.WRITE)
	_csv.store_line("t,voiture,type,x,z,v,hauteur")
	var last := {}
	var stuck := {}
	var air := {}
	var hmax := 0.0
	var outs := 0
	var flips := 0
	var airmax := 0
	var hp0 := 0.0
	var zone := {"clairiere": 0, "boucle": 0, "sentiers": 0, "pont": 0, "eau": 0, "foret": 0}
	for c in m.cars:
		last[c] = c.global_position
		stuck[c] = 0
		air[c] = 0
		hp0 += c.hp
	for f in 2400:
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
				var uv: Vector2 = bd.bridge_uv(p.x, p.z)
				var z := "foret"
				if absf(uv.x) < 21.0 and absf(uv.y) < 4.7:
					z = "pont"
				elif bd.water(p.x, p.z, ar.height_at(p.x, p.z)) > 0.05:
					z = "eau"
				elif Vector2((p.x + 22.0) / 47.0, (p.z + 8.0) / 34.0).length() < 1.05:
					z = "clairiere"
				elif bd.line_d(p.x, p.z, bd.LOOP, true) < 6.0:
					z = "boucle"
				elif bd.track(p.x, p.z) > 0.3:
					z = "sentiers"
				zone[z] += 1
				if c.global_basis.y.y < 0.35:
					flips += 1
			air[c] = air[c] + 1 if c.in_air else 0
			airmax = maxi(airmax, air[c])
			if f % 240 == 239:
				if p.distance_to(last[c]) < 1.0:
					stuck[c] += 1
					print("ARRET_4S %s en (%.0f ; %.0f) t=%.0f s" % [c.type_id, p.x, p.z, f / 60.0])
				last[c] = p
	_csv.close()
	m.player.ai = null
	var alive := 0
	var hp1 := 0.0
	var st := 0
	var types := ""
	for c in m.cars:
		if is_instance_valid(c):
			alive += 1 if c.alive else 0
			hp1 += maxf(0.0, c.hp)
			st += stuck.get(c, 0)
			types += c.type_id + " "
	print("PARTIE vehicules=%d (%s) vivants=%d arrets_4s=%d sorties=%d hauteur_max=%.2f plus_long_vol=%.2f s retournes_x0.2s=%d pv_perdus=%.0f presence=%s" % [m.cars.size(), types.strip_edges(), alive, st, outs, hmax, airmax / 60.0, flips, hp0 - hp1, str(zone)])


## Le grand saut : départ à 34 m de la lèvre, plein gaz, à chaque vitesse de SAUT_V, dans l'axe puis à contresens.
func _saut(m: Node, car_id: String) -> void:
	var p = m.player
	_alone(m, true)
	var j: Array = load("res://scripts/arena/bois_data.gd").JUMP
	for dir in [1.0, -1.0]:
		for v0: float in SAUT_V:
			p.hp = 100.0
			p.last_hit_t = p.sim_t
			var s := -36.0 if dir > 0.0 else 44.0
			_put(m, p, j[0] + s * j[2], j[1] + s * j[3], atan2(j[2] * dir, j[3] * dir), v0)
			Input.action_press("accelerate")
			var air := 0
			var airmax := 0
			var hmax := 0.0
			var lip := 0.0
			var land := 0.0
			var u0 := 0.0
			var minup := 1.0
			for f in 420:
				await physics_frame
				var pos: Vector3 = p.global_position
				var u: float = (pos.x - j[0]) * j[2] + (pos.z - j[1]) * j[3]
				if absf(u) < 1.5:
					lip = maxf(lip, p.linear_velocity.length())
				if u * dir > 62.0 or m.arena.sdf(pos.x, pos.z) > -4.0:
					break
				if p.in_air:
					if air == 0:
						u0 = u
					air += 1
					hmax = maxf(hmax, pos.y - m.arena.height_at(pos.x, pos.z))
				else:
					if air > airmax:
						airmax = air
						land = absf(u - u0)
					air = 0
				minup = minf(minup, p.global_basis.y.y)
			Input.action_release("accelerate")
			print("SAUT vehicule=%s sens=%s depart=%.0f m/s levre=%.1f m/s vol=%.2f s longueur=%.0f m hauteur=%.2f m assiette_max=%.0f deg debout=%s pv=%.0f" % [car_id, "aller" if dir > 0.0 else "retour", v0, lip, airmax / 60.0, land, hmax, rad_to_deg(acos(clampf(minup, -1.0, 1.0))), "oui" if p.global_basis.y.y > 0.6 else "NON", p.hp])
	_alone(m, false)
