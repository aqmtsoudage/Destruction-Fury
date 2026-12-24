extends SceneTree
## Le réveil du volcan : captures en caméra de jeu à une phase choisie, essais de conduite (tour, tunnel, tremplin), parties
## d'IA dans les trois modes et temps d'image, avec la même caméra, la même graine et les mêmes véhicules avant et après un
## changement. Pendant web : volcan_web.js.
## Usage (affichage virtuel, rendu logiciel) :
##   xvfb-run -a godot --rendering-driver opengl3 --path . --script tools/regression/volcan.gd -- <qualité 0-3> <préfixe> <vues> [images_mesurées] [véhicules] [largeur]
## Vues, séparées par des virgules : une clé de POSES (véhicule posé, une demi-seconde de roulage, caméra de poursuite ; suffixe
## « #a » : vue aérienne, « #k » : cockpit) ou de CAMS (caméra libre), suivie au besoin de « @s » : instant du réveil figé (s ;
## VolcanData.PHASE : 10 sommeil, 40 premiers signes, 75 réveil, 160 grand spectacle) ; « tour » et « tour_inverse » (le véhicule suit
## TOUR au pilote automatique : corniche, tunnel, caldeira, belvédère), « saut » (le tremplin à cinq vitesses), « gabarit »
## (chaque véhicule traverse le tunnel dans les deux sens, à 0,8 m de chaque paroi), « trou » (cinq voitures garées, lancées ou
## arrêtées au bord du premier effondrement, une épave endormie sur le deuxième : qui est englouti, quand elle disparaît), « bombes » (cinq voitures arrêtées à une
## distance connue des premières bombes de lave : points de vie perdus, lieux et rythme des tirs), « partie » (75 s de jeu des
## IA, les cinq effondrements compris ; DEBUT=<s> : la partie commence à cet instant du match, 118 pour le grand spectacle ; DEBUT=132 avec « bombes » : captures seules). Tour, saut et gabarit se courent sur le sol entier (réveil figé à 10 s).
## [véhicules] : un ou plusieurs identifiants séparés par des virgules ; chacun passe toutes les épreuves de conduite.
## MODE=classic, fury ou nawak ; FIGE=1 : temps d'image avec les véhicules à l'arrêt ; ARENE=<n> : autre arène, même banc ;
## DEFILE=<n> : <n> captures de « film » le long du tour, une toutes les 0,5 s (mouvement, éclairage, tunnel).
## Temps d'image : llvmpipe ou lavapipe, valable en relatif seulement.

## Véhicule du joueur : [x, z, cap, vitesse m/s] ; cap 0 = vers +z (le volcan).
const POSES := {
	"depart": [17.0, -21.0, -0.2, 0.0],
	"caldeira": [14.0, -34.0, -0.25, 13.0],
	"corniche_s": [18.0, -67.0, 1.57, 17.0],
	"corniche_e": [91.0, -14.0, 0.12, 17.0],
	"corniche_n": [62.0, 58.0, -1.05, 15.0],
	"belvedere": [24.0, 64.0, -1.5, 13.0],
	"descente": [70.0, 20.0, -1.9, 14.0],
	"tremplin": [79.0, -37.2, -1.0455, 17.0],
	"envol": [60.0, -26.2, -1.0455, 19.0],
	"tunnel_s": [-80.0, -45.0, -0.42, 11.0],
	"tunnel": [-90.6, -16.0, -0.06, 13.0],
	"tunnel_n": [-88.4, 18.0, 0.22, 13.0],
	"sortie": [-82.0, 34.0, 0.42, 12.0],
	"ilot": [-38.0, 12.0, -1.7, 12.0],
	"gouffre": [14.0, -4.0, -0.71, 0.0],
	"bord": [16.5, 27.5, -2.55, 0.0],
}
const CAMS := {
	"ensemble": [Vector3(20.0, 34.0, -104.0), Vector3(-34.0, 26.0, 60.0)],
	"dessus": [Vector3(0.0, 205.0, -0.1), Vector3(0.0, 0.0, 0.0)],
	"panorama": [Vector3(26.0, 8.5, -50.0), Vector3(-40.0, 36.0, 190.0)],
	"gorge": [Vector3(98.0, 13.0, -40.0), Vector3(130.0, -4.0, 20.0)],
	"chute": [Vector3(97.0, 8.5, -26.0), Vector3(150.0, 3.0, -4.0)],
	"station": [Vector3(-30.0, 9.0, -18.0), Vector3(-72.0, 17.0, 0.0)],
	"orgues": [Vector3(-46.0, 3.2, 8.0), Vector3(-62.0, 6.0, -4.0)],
	"portail": [Vector3(-68.0, 4.6, -58.0), Vector3(-88.0, 6.0, -30.0)],
	"interieur": [Vector3(-90.4, 6.6, -26.0), Vector3(-91.2, 5.2, 6.0)],
	"paddock": [Vector3(58.0, 7.0, 58.0), Vector3(80.0, 4.0, 96.0)],
	"effondrement": [Vector3(19.0, 7.0, -8.0), Vector3(0.0, -2.0, 11.0)],
	"trou": [Vector3(11.5, 3.0, 2.0), Vector3(1.0, -2.0, 12.0)],
	"lave": [Vector3(98.5, 7.5, 30.0), Vector3(128.0, -5.5, 52.0)],
	"basalte": [Vector3(-27.5, 4.4, -34.0), Vector3(-34.0, 4.6, -41.0)],
	"cratere": [Vector3(-20.0, 12.0, 60.0), Vector3(-170.0, 250.0, 1030.0)],
	"sud": [Vector3(30.0, 14.0, 60.0), Vector3(-10.0, 0.0, -120.0)],
	"apercu": [Vector3(47.0, 17.0, -74.0), Vector3(-52.0, 20.0, 90.0)],
}
const RIVALS := [[15.0, 1.0, 2.6], [-16.0, 10.0, 1.2], [20.0, 15.0, -2.2], [-3.0, 27.0, 1.8], [-19.0, -13.0, -1.2], [30.0, -10.0, 3.0], [-14.0, -20.0, -1.6]]
## Corniche par le sud et l'est, descente du nord-est, belvédère, tunnel, caldeira.
const TOUR := [[-40, -58], [-10, -66], [26, -66], [56, -60], [80, -46], [92, -20], [94, 8], [87, 34], [70, 54], [42, 64], [8, 67], [-24, 65], [-50, 58], [-70, 47], [-80, 36],
	[-88, 18], [-91.5, -4], [-88, -24], [-80, -40], [-64, -50], [-44, -36], [-14, -14], [18, 6], [44, 22], [28, 40], [-6, 34], [-38, 22], [-46, -4], [-30, -30], [0, -44], [34, -40]]
const SAUT_V := [10.0, 14.0, 18.0, 22.0, 27.0]

var _csv: FileAccess
var _film := 0


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	var quality := int(args[0])
	var prefix := String(args[1])
	var views := String(args[2]).split(",", false)
	var n_time := int(args[3]) if args.size() > 3 else 0
	var ids := String(args[4]).split(",", false) if args.size() > 4 else PackedStringArray(["g1"])
	var w := int(args[5]) if args.size() > 5 else 960
	root.size = Vector2i(w, w * 9 / 16)
	_film = int(OS.get_environment("DEFILE"))
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	save.data["quality"] = load("res://scripts/core/quality.gd").preset(quality)
	save.data["prefs"]["night"] = false
	save.data["prefs"]["weather"] = "clear"
	for id in ids:
		await _session(id, quality, prefix if ids.size() == 1 else "%s_%s" % [prefix, id], views, n_time)
	quit()


func _session(car_id: String, quality: int, prefix: String, views: PackedStringArray, n_time: int) -> void:
	var main := load("res://scripts/main.gd")
	main.no_save = true
	main.skip_menu = true
	main.player_car = car_id
	main.game_mode = OS.get_environment("MODE") if OS.get_environment("MODE") != "" else "classic"
	main.arena_kind = int(OS.get_environment("ARENE")) if OS.get_environment("ARENE") != "" else 12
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
	print("CHARGEMENT_S %.1f q=%d mode=%s" % [(Time.get_ticks_msec() - t_load) / 1000.0, quality, main.game_mode])
	if "trou" in views:
		await _trou(m)
	if "bombes" in views:
		await _bombes(m, prefix)
	if "partie" in views:
		await _partie(m, prefix)
	if m.arena.decor.volcan:
		m.arena.decor.volcan.force = 10.0
	if "tour" in views:
		await _tour(m, car_id, prefix, TOUR, "tour")
	if "tour_inverse" in views:
		var r := TOUR.duplicate()
		r.reverse()
		await _tour(m, car_id, prefix, r, "tour_inverse")
	if "gabarit" in views:
		await _gabarit(m, car_id)
	if "saut" in views:
		await _saut(m, car_id)
	for c in m.cars:
		c.hold = c != m.player
	for v0 in views:
		if v0 in ["partie", "tour", "tour_inverse", "saut", "gabarit", "trou", "bombes"]:
			continue
		var v := v0.get_slice("@", 0)
		var mode := 2 if v.ends_with("#a") else 3 if v.ends_with("#k") else 0
		v = v.get_slice("#", 0)
		if m.arena.decor.volcan:
			m.arena.decor.volcan.force = float(v0.get_slice("@", 1)) if v0.contains("@") else 10.0
			m.arena.decor.volcan._t = 118.0
		_rivals(m)
		var nm := "%s_%s.png" % [prefix, v0.replace("@", "_").replace("#", "_")]
		if POSES.has(v):
			await _pose(m, POSES[v], mode)
			await _shoot(m, m.cam, nm)
		else:
			var free := Camera3D.new()
			m.add_child(free)
			free.fov = 62.0
			free.far = 2600.0
			free.global_position = CAMS[v][0]
			free.look_at(CAMS[v][1], Vector3.UP if v != "dessus" else Vector3(0, 0, 1))
			for i in 4:
				await physics_frame
			for i in 2:
				await process_frame          # les halos des phares, posés à chaque image, suivent les rivaux qu'on vient de déplacer
			await _shoot(m, free, nm)
			free.queue_free()
	if n_time > 0:
		await _times(m, quality, n_time)
	unload_current_scene()
	await process_frame
	await process_frame


## Temps d'image : départ (caldeira et volcan), corniche, tunnel ; éruption en cours (INSTANT=<s> : un autre instant du réveil).
func _times(m: Node, quality: int, n: int) -> void:
	for ph in ["depart", "corniche_e", "tunnel"]:
		if m.arena.decor.volcan:
			m.arena.decor.volcan.force = float(OS.get_environment("INSTANT")) if OS.get_environment("INSTANT") != "" else 160.0
		_rivals(m)
		for c in m.cars:
			c.hold = c != m.player
		await _pose(m, POSES[ph], 0)
		for c in m.cars:
			c.hold = OS.get_environment("FIGE") != ""
		RenderingServer.render_loop_enabled = true
		m.cam.make_current()
		for i in 6:
			await RenderingServer.frame_post_draw
		var dts: Array[float] = []
		var tp := Time.get_ticks_usec()
		for i in n:
			await RenderingServer.frame_post_draw
			var tn := Time.get_ticks_usec()
			dts.append((tn - tp) / 1000.0)
			tp = tn
		var s := 0.0
		for x in dts:
			s += x
		dts.sort()
		print("TEMPS_IMAGE_MS q=%d vue=%s moyenne %.1f mediane %.1f p95 %.1f (%d images, %d x %d) appels %d primitives %d memoire_video %.0f Mio" % [quality, ph, s / n, dts[n / 2], dts[int(n * 0.95)], n, root.size.x, root.size.y,
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576.0])
		RenderingServer.render_loop_enabled = false


func _put(m: Node, c: Node, x: float, z: float, h: float, v: float) -> void:
	c.global_transform = Transform3D(Basis(Vector3.UP, h), Vector3(x, m.arena.height_at(x, z) + 0.15, z))
	c.linear_velocity = Vector3(sin(h), 0.0, cos(h)) * v
	c.angular_velocity = Vector3.ZERO
	c.reset_physics_interpolation()


func _rivals(m: Node) -> void:
	var k := 0
	for c in m.cars:
		if c != m.player and k < RIVALS.size():
			_put(m, c, RIVALS[k][0], RIVALS[k][1], RIVALS[k][2], 0.0)
			k += 1


## Les adversaires hors du monde : épreuve en solitaire.
func _alone(m: Node, on: bool) -> void:
	for c in m.cars:
		if c != m.player:
			c.hold = on
			c.freeze = on
			c.last_hit_t = 1e9 if on else c.sim_t      # dispensés de « sans choc = éliminé », qui finirait la partie
			if on:
				c.global_position.y = -60.0


func _pose(m: Node, p: Array, mode: int) -> void:
	m.cam.mode = mode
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
	for i in 3:
		m.weather._process(0.0001)              # lumières de la phase demandée, image figée
		if m.arena.decor.volcan:
			m.arena.decor.volcan._process(0.0001)
		await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(path)
	print("CAPTURE ", path)
	RenderingServer.render_loop_enabled = false
	paused = false


## Pilote automatique : vise les points de path l'un après l'autre. Mesure ce qui secoue la voiture ou l'arrête.
func _tour(m: Node, car_id: String, prefix: String, path: Array, title: String) -> void:
	var p = m.player
	_alone(m, true)
	var d0 := Vector2(path[1][0] - path[0][0], path[1][1] - path[0][1])
	_put(m, p, path[0][0], path[0][1], atan2(d0.x, d0.y), 8.0)
	m.cam.mode = 0
	m.cam._ready_once = false
	var k := 1
	var n := 0
	var air := 0
	var airmax := 0
	var tilt := 0.0
	var vmax := 0.0
	var gmax := 0.0
	var dist := 0.0
	var back := 0
	var still := 0
	var backs := 0
	var shocks := 0
	var cam_in := 0
	var shots := 0
	var hp0: float = p.hp
	var hp_seen: float = p.hp
	var pv: Vector3 = p.linear_velocity
	while k < path.size() and n < 9000:
		p.last_hit_t = p.sim_t                    # en solitaire : la règle du contact obligatoire (60 s) n'est pas en cause
		var pos: Vector3 = p.global_position
		var t := Vector2(path[k][0], path[k][1])
		var d := t - Vector2(pos.x, pos.z)
		if d.length() < 7.0:
			k += 1
			continue
		if p.hp < hp_seen - 2.0:
			print("  CHOC en (%.0f ; %.0f) vers le point %d : pv %.0f -> %.0f, %.0f m/s" % [pos.x, pos.z, k, hp_seen, p.hp, p.linear_velocity.length()])
			shocks += 1
			hp_seen = p.hp
		var f: Vector3 = p.global_basis.z
		var e := wrapf(atan2(d.x, d.y) - atan2(f.x, f.z), -PI, PI)
		var sp: float = p.linear_velocity.length()
		for a in ["accelerate", "brake", "steer_left", "steer_right"]:
			Input.action_release(a)
		if absf(e) > 0.05:
			Input.action_press("steer_left" if e > 0.0 else "steer_right", clampf(absf(e) * 2.2, 0.0, 1.0))
		var vc := 26.0
		if k + 1 < path.size():
			var d2 := Vector2(path[k + 1][0], path[k + 1][1]) - t
			vc = maxf(9.0, 26.0 - 17.0 * minf(1.0, absf(d.angle_to(d2)) / 1.3))
		if back > 0:
			back -= 1
			Input.action_release("steer_left")
			Input.action_release("steer_right")
			Input.action_press("steer_right" if e > 0.0 else "steer_left")
			Input.action_press("brake")
		elif sp > sqrt(vc * vc + 11.0 * maxf(0.0, d.length() - 7.0)) or (absf(e) > 0.7 and sp > 11.0):
			Input.action_press("brake")
		else:
			Input.action_press("accelerate")
		still = still + 1 if sp < 0.8 and back == 0 else 0
		if still > 60:
			still = 0
			back = 75
			backs += 1
			print("  ARRET en (%.0f ; %.0f) vers le point %d" % [pos.x, pos.z, k])
		await physics_frame
		n += 1
		dist += sp / 60.0
		air = air + 1 if p.in_air else 0
		airmax = maxi(airmax, air)
		tilt = maxf(tilt, rad_to_deg(acos(clampf(p.global_basis.y.y, -1.0, 1.0))))
		vmax = maxf(vmax, sp)
		gmax = maxf(gmax, absf(p.linear_velocity.y - pv.y) * 60.0 / 9.81)
		pv = p.linear_velocity
		# Caméra dans la roche ? (paroi, voûte)
		var cp: Vector3 = m.cam.global_position
		if m.arena.kind == 12 and (m.arena.psdf(cp.x, cp.z) > 2.6 or (absf(cp.z + 4.0) < 30.0 and cp.x < -80.0 and cp.y > m.arena.height_at(cp.x, cp.z) + VolcanData.roof(cp.x, cp.z) - 0.2)):
			cam_in += 1
		if shots < _film and n % 30 == 0:
			shots += 1
			m.arena.decor.volcan.force = -1.0
			await _shoot(m, m.cam, "%s_%s%03d.png" % [prefix, title, shots])
	for a in ["accelerate", "brake", "steer_left", "steer_right"]:
		Input.action_release(a)
	print("%s voiture=%s points=%d/%d duree=%.1f s distance=%.0f m vmoy=%.1f vmax=%.1f m/s plus_long_vol=%.2f s assiette_max=%.0f deg choc_vertical=%.1f g chocs=%d arrets=%d camera_dans_roche=%d pv %.0f -> %.0f" % [title.to_upper(), car_id, k, path.size(), n / 60.0, dist,
		dist / maxf(n / 60.0, 0.1), vmax, airmax / 60.0, tilt, gmax, shocks, backs, cam_in, hp0, p.hp])
	_alone(m, false)
	_rivals(m)


## Tunnel dans les deux sens, au ras de chaque paroi : aucun véhicule ne doit accrocher ni s'arrêter.
func _gabarit(m: Node, car_id: String) -> void:
	var p = m.player
	_alone(m, true)
	var half: float = float(load("res://scripts/data/vehicle_types.gd").TYPES[car_id]["W"]) * 0.5
	for dir in [1.0, -1.0]:
		for side in [-1.0, 0.0, 1.0]:
			var off: float = side * (float(VolcanData.TUN[6]) - half - 0.8)
			var z: float = -30.0 * dir - 4.0
			var hp0: float = p.hp
			p.last_hit_t = p.sim_t
			var x0 := VolcanData.tun_x(z) + off
			_put(m, p, x0, z, atan2((VolcanData.tun_x(z + dir) - VolcanData.tun_x(z)), dir), 9.0)
			var n := 0
			while (p.global_position.z - 26.0) * dir < 0.0 if dir > 0.0 else p.global_position.z > -32.0:
				var pos: Vector3 = p.global_position
				var tz: float = pos.z + float(dir) * 9.0
				var d := Vector2(VolcanData.tun_x(tz) + off - pos.x, tz - pos.z)
				var f: Vector3 = p.global_basis.z
				var e := wrapf(atan2(d.x, d.y) - atan2(f.x, f.z), -PI, PI)
				for a in ["accelerate", "steer_left", "steer_right"]:
					Input.action_release(a)
				if absf(e) > 0.02:
					Input.action_press("steer_left" if e > 0.0 else "steer_right", clampf(absf(e) * 2.5, 0.0, 1.0))
				if p.linear_velocity.length() < 14.0:
					Input.action_press("accelerate")
				await physics_frame
				n += 1
				if n > 900:
					break
			print("GABARIT voiture=%s sens=%s ecart=%.1f m duree=%.1f s pv %.0f -> %.0f %s" % [car_id, "nord" if dir > 0.0 else "sud", off, n / 60.0, hp0, p.hp, "BLOQUE" if n > 900 else "ok"])
	for a in ["accelerate", "steer_left", "steer_right"]:
		Input.action_release(a)
	_alone(m, false)
	_rivals(m)


## Tremplin : élan plein gaz à chaque vitesse de SAUT_V. Vol, hauteur, réception, assiette.
func _saut(m: Node, car_id: String) -> void:
	var p = m.player
	_alone(m, true)
	var b: Array = VolcanData.KICK
	for v0: float in SAUT_V:
		var hp0: float = p.hp
		p.last_hit_t = p.sim_t
		_put(m, p, b[0] - 27.0 * b[2], b[1] - 27.0 * b[3], atan2(b[2], b[3]), v0)
		Input.action_press("accelerate")
		var air := 0
		var airmax := 0
		var hmax := 0.0
		var vtop := 0.0
		var land := 0.0
		var pmax := 0.0
		var gmax := 0.0
		var pv: Vector3 = p.linear_velocity
		for f in 300:
			await physics_frame
			var pos: Vector3 = p.global_position
			var u: float = (pos.x - b[0]) * b[2] + (pos.z - b[1]) * b[3]
			if absf(u) < 2.0:
				vtop = maxf(vtop, p.linear_velocity.length())
			gmax = maxf(gmax, absf(p.linear_velocity.y - pv.y) * 60.0 / 9.81)
			pv = p.linear_velocity
			if u > 62.0:
				break
			if p.in_air and u > -4.0:
				air += 1
				hmax = maxf(hmax, pos.y - m.arena.height_at(pos.x, pos.z))
				pmax = maxf(pmax, rad_to_deg(acos(clampf(p.global_basis.y.y, -1.0, 1.0))))
			else:
				if air > airmax:
					airmax = air
					land = u
				air = 0
		Input.action_release("accelerate")
		print("SAUT voiture=%s entree=%.0f sommet=%.1f m/s vol=%.2f s hauteur=%.2f m reception=%.0f m assiette=%.0f deg choc=%.1f g debout=%s pv %.0f -> %.0f" % [car_id, v0, vtop, airmax / 60.0, hmax, land, pmax, gmax, str(p.global_basis.y.y > 0.6), hp0, p.hp])
		p.linear_velocity = Vector3.ZERO
		for f in 20:
			await physics_frame
	_alone(m, false)
	_rivals(m)


## Premier effondrement (rayon 9 m) : [distance au centre au départ, vitesse vers le centre, instant de la mise en place (s),
## cap ajouté]. Toutes sont englouties, sauf la dernière, arrêtée frein serré à 3 m du bord.
const TROU := [[0.0, 0.0, 31.0, 0.0], [5.5, 0.0, 31.0, 1.57], [26.0, 11.0, 37.0, 0.0], [24.0, 27.0, 37.0, 0.0], [12.5, 0.0, 31.0, 0.0]]


func _trou(m: Node) -> void:
	var v = m.arena.decor.volcan
	var q: Array = VolcanData.PITS[0]
	var cs := []
	for c in m.cars:
		c.hold = c == m.player or cs.size() >= TROU.size() - 1   # la dernière reste frein serré au bord ; les autres rivaux ne gênent pas
		if c != m.player and cs.size() < TROU.size():
			cs.append(c)
			c.ai = null                    # moteur au ralenti, roues libres : un véhicule retenu (hold) ne roulerait pas
			c.in_thr = 0.0
			c.in_brk = 0.0
			c.in_steer = 0.0
			c.in_hb = false
	_rivals(m)
	_put(m, m.player, 70.0, 20.0, 0.0, 0.0)
	var dead := {}
	var gone := {}
	var pos := {}
	var w = m.cars[-1]                     # une épave endormie là où s'ouvre le deuxième trou
	_put(m, w, VolcanData.PITS[1][0], VolcanData.PITS[1][1], 0.0, 0.0)
	var slept := false
	for f in 780:
		v.force = 31.0 + f / 60.0
		if f == 60:
			w.die()
			w.cool()
			w._sleep(true)
		elif f == 280:
			slept = w.asleep and w.sunk < 0
		m.player.last_hit_t = m.player.sim_t
		for k in cs.size():
			var T: Array = TROU[k]
			var a := 0.6 + k * TAU / TROU.size()
			if v.force >= T[2] and not pos.has(k):
				pos[k] = true
				_put(m, cs[k], q[0] + sin(a) * T[0], q[1] + cos(a) * T[0], a + PI + T[3], T[1])
			if OS.get_environment("TRACE") != "" and f % 20 == 0:
				print("  %d t=%.1f x=%.1f y=%.2f z=%.1f v=%.1f pv=%.0f" % [k, v.force, cs[k].global_position.x, cs[k].global_position.y, cs[k].global_position.z, cs[k].linear_velocity.length(), cs[k].hp])
			if not cs[k].alive and not dead.has(k):
				dead[k] = v.force
			if not cs[k].visible and not gone.has(k):
				gone[k] = v.force
		await physics_frame
	for k in cs.size():
		print("TROU voiture=%s depart=%.1f m a %.0f m/s mise_en_place=%.0f s : %s, eliminee a %s, disparue a %s, y=%.1f" % [cs[k].type_id, TROU[k][0], TROU[k][1], TROU[k][2], "en vie" if cs[k].alive else "englouti" if cs[k].fell else "hors service", dead.get(k, "-"), gone.get(k, "-"), cs[k].global_position.y])
	print("TROU epave endormie=%s : %s" % [slept, "engloutie, disparue" if w.sunk == 1 and not w.visible else "RESTEE"])
	for c in m.cars:
		c.hold = false
	for c in cs:
		c.ai = load("res://scripts/ai/ai_driver.gd").new(c, m.arena, "medium")
	v.force = 10.0


## Distance entre la carrosserie et le point d'impact (m), pour les cinq premières bombes.
const BOMBES := [0.0, 1.5, 3.0, 4.5, 8.0]


func _bombes(m: Node, prefix: String) -> void:
	var v = m.arena.decor.volcan
	var bo = m.arena.bombs
	var cs := []
	for c in m.cars:
		c.hold = true
		if c != m.player and cs.size() < BOMBES.size():
			cs.append(c)
	_rivals(m)
	_put(m, m.player, 0.0, -66.0, 0.0, 0.0)
	# DEBUT=132 : seulement les images du deuxième impact (133,5 s), sans la suite des tirs
	var t0 := float(OS.get_environment("DEBUT")) if OS.get_environment("DEBUT") != "" else 122.0
	v.force = t0
	await physics_frame
	bo.draw_seed = 4242
	bo._next = 0
	bo.list.clear()
	var hits := []
	var hp0 := []
	var seen := {}
	var free := Camera3D.new()
	m.add_child(free)
	free.fov = 62.0
	free.far = 2600.0
	for f in (2700 if t0 == 122.0 else 200):
		v.force = t0 + f / 60.0
		for c in m.cars:
			c.last_hit_t = c.sim_t
		for b in bo.list:
			if not seen.has(b["t"]):
				seen[b["t"]] = b
		if f == (100 if t0 == 122.0 else 10):
			for k in cs.size():
				var b: Dictionary = bo.list[k]
				var p: Vector3 = b["p"]
				var dx := 0.0 if BOMBES[k] == 0.0 else float(BOMBES[k]) + 0.5 * float(VehicleTypes.TYPES[cs[k].type_id]["W"])
				_put(m, cs[k], p.x + (dx if bo.open(p.x + dx, p.z) else -dx), p.z, 0.0, 0.0)      # jamais dans un effondrement
				hp0.append(cs[k].hp)
				hits.append(b)
		await physics_frame
		if hits.size() > 1 and prefix != "-":
			var t1: float = hits[1]["t"]
			for q: Array in [[t1 - 0.45, "lueur"], [t1 - 0.12, "chute"], [t1 + 0.2, "impact"], [t1 + 0.9, "apres"]]:
				if absf(v.force - float(q[0])) < 0.5 / 60.0:
					var p: Vector3 = hits[1]["p"]
					free.global_position = p + Vector3(7.0, 3.4, -13.0)
					free.look_at(p + Vector3(0.0, 2.6, 0.0))
					for i in 2:
						await process_frame
					await _shoot(m, free, "%s_bombe_%s.png" % [prefix, q[1]])
	free.queue_free()
	for k in cs.size():
		print("BOMBE voiture=%s distance=%.1f m souffle=%.1f m impact=%.1f s pv %.0f -> %.0f vivante=%s" % [cs[k].type_id, BOMBES[k], hits[k]["r"], hits[k]["t"], hp0[k], cs[k].hp, cs[k].alive])
	var where := ""
	var bad := 0
	var cald := 0
	for t in seen:
		var p: Vector3 = seen[t]["p"]
		if where.length() < 420:
			where += "%.1f(%.0f;%.0f) " % [t, p.x, p.z]
		bad += 0 if bo.open(p.x, p.z) else 1
		cald += 1 if p.y < 1.2 else 0
	print("BOMBES n=%d de 122 a 167 s, hors de l'aire=%d, caldeira=%d : %s" % [seen.size(), bad, cald, where])
	for c in m.cars:
		c.hold = false
	v.force = 10.0


## 75 s de jeu : les IA poursuivent, le joueur est confié à une IA lui aussi.
func _partie(m: Node, prefix: String) -> void:
	var ar = m.arena
	m.player.ai = load("res://scripts/ai/ai_driver.gd").new(m.player, ar, "medium")
	_csv = FileAccess.open("%s_partie.csv" % prefix, FileAccess.WRITE)
	_csv.store_line("t,voiture,type,x,z,v,hauteur")
	var last := {}
	var stuck := 0
	var where := ""
	var hmax := 0.0
	var outs := 0
	var flips := 0
	var zone := {"caldeira": 0, "corniche": 0, "tunnel": 0, "tremplin": 0}
	var tun := {}
	var hp0 := 0.0
	for c in m.cars:
		last[c] = c.global_position
		hp0 += c.hp
	var lava := ""
	var n := 0
	if ar.decor.volcan:
		ar.decor.volcan.force = -1.0
	if OS.get_environment("DEBUT") != "":
		load("res://scripts/vehicle/car.gd").sim_t = float(OS.get_environment("DEBUT"))
		for c in m.cars:
			c.last_hit_t = c.sim_t
	while n < 4500 and m._alive_count() > 1:
		var f := n
		n += 1
		if m.player.alive:
			m.player.hp = 100.0
			m.player.ai.think(m.cars, 1.0 / 60.0)
		await physics_frame
		for c in m.cars:
			if c.fell and not c.has_meta("vu"):
				c.set_meta("vu", true)
				lava += "%s@%.0f(%d) " % [c.type_id, c.sim_t, c.sunk]
		for i in m.cars.size():
			var c = m.cars[i]
			if not is_instance_valid(c) or not c.alive:
				continue
			var p: Vector3 = c.global_position
			var h: float = p.y - ar.height_at(p.x, p.z)
			hmax = maxf(hmax, h)
			if ar.psdf(p.x, p.z) > 0.5:
				outs += 1
			if f % 12 == 0:
				_csv.store_line("%.2f,%d,%s,%.2f,%.2f,%.1f,%.2f" % [f / 60.0, i, c.type_id, p.x, p.z, c.linear_velocity.length(), h])
				var z := _zone(p)
				zone[z] += 1
				if z == "tunnel":
					tun[i] = true
				if c.global_basis.y.y < 0.35:
					flips += 1
			if f % 240 == 239:
				if p.distance_to(last[c]) < 1.0:
					stuck += 1
					where += "%s(%.0f;%.0f) " % [c.type_id, p.x, p.z]
				last[c] = p
	_csv.close()
	m.player.ai = null
	var alive := 0
	var hp1 := 0.0
	var types := ""
	for c in m.cars:
		if is_instance_valid(c):
			alive += 1 if c.alive else 0
			hp1 += maxf(0.0, c.hp)
			types += c.type_id + " "
	print("PARTIE mode=%s duree=%.0f s vehicules=%d (%s) vivants=%d arrets_4s=%d %s sorties=%d hauteur_max=%.2f retournes_x0.2s=%d pv_perdus=%.0f presence=%s vehicules_passes_au_tunnel=%d engloutis=%s" % [load("res://scripts/main.gd").game_mode, n / 60.0, m.cars.size(), types.strip_edges(), alive, stuck, where, outs, hmax, flips, hp0 - hp1, str(zone), tun.size(), lava if lava != "" else "aucun"])


func _zone(p: Vector3) -> String:
	if p.x < -78.0 and p.z > -34.0 and p.z < 26.0:
		return "tunnel"
	if Vector2(p.x - 58.0, p.z + 25.0).length() < 16.0:
		return "tremplin"
	return "corniche" if p.y > 1.6 else "caldeira"
