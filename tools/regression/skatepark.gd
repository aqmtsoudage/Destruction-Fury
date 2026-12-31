extends SceneTree
## Skatepark (« Urban Fury Festival ») : captures en caméra de jeu, essais de conduite, saut de la grande rampe,
## partie d'IA et temps d'image, avec la même caméra, la même graine et les mêmes voitures avant et après un
## changement. Pendant web : skatepark_web.js.
## Usage (affichage virtuel, rendu logiciel) :
##   xvfb-run -a godot --rendering-driver opengl3 --path . --script tools/regression/skatepark.gd -- <qualité 0-3, 4 : PC> <préfixe> <vues> [images_mesurées] [voiture] [largeur]
## Vues, séparées par des virgules : une clé de POSES (voiture posée, une demi-seconde de roulage, caméra de poursuite),
## une clé de CAMS (caméra libre), « parcours » (la voiture suit PARCOURS au pilote automatique : hauteur au-dessus
## du sol, temps en l'air, assiette), « essais » (ESSAIS : la voiture est lancée plein gaz sur chaque module, sous
## plusieurs angles : tonneaux, arrêts, dégâts), « saut » (grande rampe à 16, 20 et 24 m/s puis à fond : temps en l'air,
## hauteur, réception ; capture au sommet dans <préfixe>_saut.png), « partie » (20 s de jeu des IA : voitures bloquées
## ou retournées, sorties, trajectoires dans <préfixe>_partie.csv).
## « parcours », « essais », « saut » et « partie » abîment la voiture : à lancer à part des poses.
## TRACE=<nom> : ne joue que les essais dont le nom contient ce texte et imprime la trajectoire (10 lignes par seconde).
## TX=0 : textures « Simples ». NUIT=1, TEMPS=rain|cloudy|fog : nuit et météo, avec ARENE=0, 1 ou 6 seulement (lumière unique ailleurs). FIGE=1 : temps d'image avec les voitures à l'arrêt.
## Huit voitures, graine 4242, temps « clear », jour. Temps d'image : llvmpipe, valable en relatif seulement.

## Voiture du joueur : [x, z, cap, vitesse m/s] ; cap 0 = vers +z (le village), PI = vers la fresque.
const POSES := {
	"depart": [0.0, 24.0, PI, 0.0],
	"esplanade": [-34.0, 14.0, PI * 0.5, 14.0],
	"boucle": [-34.0, 45.0, PI * 0.5, 18.0],
	"virage": [66.0, 40.0, 2.2, 14.0],
	"canal": [44.0, -45.0, -PI * 0.5, 16.0],
	"arche": [-30.0, 10.0, -PI * 0.5, 14.0],
	"fresque": [14.0, -8.0, PI, 10.0],
	"facade": [36.0, 8.0, PI * 0.5, 14.0],
	"rampe": [20.0, -59.0, -PI * 0.5, 12.0],
}
const CAMS := {
	"reprise": [Vector3(54, 3, -39), Vector3(42, 0, -48)],
	"sol": [Vector3(-47, 1, 51), Vector3(-33, 0, 33)],
	"ensemble": [Vector3(80.0, 46.0, 104.0), Vector3(-4.0, 0.0, -6.0)],
	"dessus": [Vector3(0.0, 150.0, -0.1), Vector3(0.0, 0.0, 0.0)],
	"village": [Vector3(4.0, 5.0, 30.0), Vector3(30.0, 4.0, 76.0)],
	"porte": [Vector3(-52.0, 6.0, 4.0), Vector3(-104.0, 9.0, 0.0)],
	"matiere": [Vector3(12.0, 2.4, -30.0), Vector3(-2.0, 1.4, -52.0)],
	"haut": [Vector3(10.0, 6.0, -59.0), Vector3(-70.0, 4.0, -24.0)],
	"hall": [Vector3(46.0, 5.0, 14.0), Vector3(110.0, 9.0, -4.0)],
	"tribune": [Vector3(6.0, 6.5, 52.0), Vector3(34.0, 5.0, 80.0)],
	"regie": [Vector3(60.0, 9.0, 40.0), Vector3(96.0, 6.0, 72.0)],
	"secours": [Vector3(-70.0, 5.0, 12.0), Vector3(-112.0, 2.5, -8.0)],
	"nord": [Vector3(-10.0, 5.0, -30.0), Vector3(-40.0, 8.0, -76.0)],
}
## Caméra fixe de la vue « allumage » (position, cible) : de l'esplanade vers l'arche et le village.
const ALLUMAGE := [Vector3(34.0, 5.5, -4.0), Vector3(-70.0, 8.0, 34.0)]
## Rivaux posés sur l'esplanade pour les poses (x, z, cap).
const RIVALS := [[7.0, 10.0, 2.6], [-13.0, 16.0, 1.2], [21.0, 20.0, -2.2], [-30.0, 4.0, 1.8], [34.0, 0.0, -1.2], [-6.0, 28.0, 3.0], [48.0, 12.0, -1.6]]
## Tour d'essai au sol : boucle complète, puis traversées de l'esplanade, sans monter sur un module.
## Tour sur le relevé, à 5 m de la barrière : virages relevés, quarters est et sud, puis boucle nord au pied de la rampe.
const RELEVE := [[0, 61], [30, 61], [54, 61], [70.5, 56.6], [82.6, 44.5], [87, 28], [87, 0], [87, -28], [82.6, -44.5], [70.5, -56.6], [52, -58], [38, -47], [0, -45], [-38, -47],
	[-54, -61], [-70.5, -56.6], [-82.6, -44.5], [-87, -28], [-87, 0], [-87, 28], [-82.6, 44.5], [-70.5, 56.6], [-54, 61], [0, 61]]
const PARCOURS := [[0, 45], [40, 45], [66, 40], [76, 20], [76, -20], [66, -40], [40, -45], [0, -45], [-40, -45], [-66, -40], [-76, -20], [-76, 20],
	[-66, 40], [-40, 45], [0, 45], [0, 30], [-40, 12], [-60, -25], [-40, 0], [0, 12], [44, 2], [60, -25], [50, 22], [0, 26]]
## Essais plein gaz, bouclier levé : [nom, x, z, cap, vitesse, durée s]. Chaque module, de face, de biais et en le longeant.
## Échec : tonneau, ou arrêt à plus de 4 m d'une barrière (finir contre la barrière ou le garde-corps, gaz maintenus, est attendu).
const ESSAIS := [
	["quarter est de face", 60.0, 0.0, PI * 0.5, 18.0, 4.0], ["quarter est de biais", 62.0, -22.0, 0.9, 20.0, 4.0], ["quarter est rasant", 87.0, -26.0, 0.0, 22.0, 2.0],
	["quarter sud de face", 0.0, 36.0, 0.0, 18.0, 4.0], ["quarter sud de biais", -30.0, 40.0, 0.9, 20.0, 4.0], ["quarter sud rasant", -50.0, 61.0, PI * 0.5, 22.0, 3.6],
	["virage nord-est tout droit", 44.0, -47.0, PI * 0.5, 24.0, 3.0], ["virage sud-ouest tout droit", -44.0, 59.0, -PI * 0.5, 24.0, 3.0], ["virage de face", 60.0, 34.0, 0.9, 22.0, 4.0],
	["barrière ouest de face", -50.0, 0.0, -PI * 0.5, 22.0, 4.0], ["relevé ouest rasant", -87.0, 26.0, PI, 22.0, 2.0],
	["funbox de face", -40.0, -25.0, PI * 0.5, 22.0, 4.0], ["funbox de biais", -22.0, -48.0, 0.75, 20.0, 4.0], ["funbox par le côté", 0.0, 2.0, PI, 20.0, 4.0],
	["garde-corps de face", 10.0, -24.0, PI, 20.0, 3.0], ["garde-corps longé côté piste", 48.0, -50.2, -PI * 0.5, 22.0, 5.0], ["bout du garde-corps de face", 50.0, -52.0, -PI * 0.5, 20.0, 3.0],
	["grande rampe de biais par le pied", 50.0, -40.0, -2.16, 20.0, 4.0], ["grande rampe à contresens", -50.0, -59.0, PI * 0.5, 22.0, 5.0], ["plateau vers le garde-corps", 2.0, -61.0, 0.0, 8.0, 3.0],
	["boucle nord", 60.0, -45.0, -PI * 0.5, 24.0, 5.0],
]
## Mêmes essais sur l'ancien tracé (ESSAIS=avant) : talus de 4,6 m, ponts, piles, cuvettes, spines.
const ESSAIS_AVANT := [
	["talus nord de face", 0.0, -30.0, PI, 16.0, 4.0], ["talus nord de biais", -30.0, -40.0, 2.5, 20.0, 4.0], ["talus nord rasant", -44.0, -50.0, 1.75, 22.0, 4.0],
	["talus est de face", 60.0, 0.0, PI * 0.5, 18.0, 4.0], ["virage nord-est", 44.0, -52.0, PI * 0.5, 24.0, 5.0],
	["pont central par la rampe", -66.0, 0.0, PI * 0.5, 20.0, 5.0], ["pile du pont central", -13.0, -24.0, 0.0, 18.0, 4.0], ["sous le pont de biais", -24.0, -20.0, 0.75, 18.0, 4.0],
	["cuvette ouest", -62.0, -30.0, PI * 0.5, 20.0, 4.0], ["cuvette est de biais", 22.0, 14.0, 0.85, 18.0, 4.0], ["spine nord", 0.0, -8.0, PI, 18.0, 4.0],
	["funbox", -62.0, 30.0, PI * 0.5, 20.0, 4.0], ["culée du pont est", 76.0, -30.0, 0.0, 18.0, 4.0],
]
## Grande rampe : pied du tremplin vers +x, élan pris depuis l'est, saut vers l'arche (−x).
const SAUT := [52.0, -59.0, -PI * 0.5]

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
	if OS.get_environment("TX") != "":      # TX=0 : textures « Simples », les autres réglages gardés
		save.data["quality"]["tx"] = int(OS.get_environment("TX"))
	save.data["prefs"]["night"] = OS.get_environment("NUIT") == "1"
	save.data["prefs"]["weather"] = OS.get_environment("TEMPS") if OS.get_environment("TEMPS") != "" else "clear"
	var main := load("res://scripts/main.gd")
	main.no_save = true
	main.skip_menu = true
	main.player_car = car_id
	main.game_mode = "classic"
	# ARENE=<n> : une autre arène, pour vérifier que le code partagé ne l'a pas changée (vues ensemble et depart).
	main.arena_kind = int(OS.get_environment("ARENE")) if OS.get_environment("ARENE") != "" else 2       # Arena.SKATEPARK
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
	if "partie" in views:
		await _partie(m, prefix)
	if "releve" in views:
		await _parcours(m, car_id, RELEVE, "RELEVE")
	if "parcours" in views:
		await _parcours(m, car_id)
	if "essais" in views:
		await _essais(m, car_id)
	if "saut" in views:
		await _saut(m, car_id, prefix)
	for c in m.cars:
		c.hold = c != m.player
	for v0 in views:
		if v0 in ["partie", "parcours", "releve", "essais", "saut"]:
			continue
		if v0 == "allumage":
			# Moment signature : quatre images du décompte (3,3 ; 2,5 ; 1,7 ; 0,6 s avant le départ), caméra fixe.
			var fx := Camera3D.new()
			m.add_child(fx)
			fx.fov = 62.0
			fx.far = 600.0
			fx.global_position = ALLUMAGE[0]
			fx.look_at(ALLUMAGE[1], Vector3.UP)
			for k in 4:
				m.state = 1
				m.count = [3.3, 2.5, 1.7, 0.6][k]
				await process_frame
				await process_frame
				await _shoot(m, fx, "%s_allumage_%d.png" % [prefix, k])
			m.state = 2
			fx.queue_free()
			continue
		var v := v0
		_rivals(m)
		var nm := "%s_%s.png" % [prefix, v0]
		if POSES.has(v):
			await _pose(m, POSES[v])
			await _shoot(m, m.cam, nm)
		else:
			var free := Camera3D.new()
			m.add_child(free)
			free.fov = 62.0
			free.far = 600.0
			free.global_position = CAMS[v][0]
			free.look_at(CAMS[v][1], Vector3.UP if v != "dessus" else Vector3(0, 0, 1))
			await _shoot(m, free, nm)
			free.queue_free()
	if n_time > 0:
		# Sur l'esplanade : les sept IA roulent, caméra de poursuite.
		_rivals(m)
		for c in m.cars:
			c.hold = c != m.player
		await _pose(m, POSES["esplanade"])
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
		print("TEMPS_IMAGE_MS q=%d moyenne %.1f mediane %.1f p95 %.1f max %.1f (%d images, %d x %d) appels %d primitives %d" % [quality, s / n_time, dts[n_time / 2], dts[int(n_time * 0.95)], dts[-1], n_time, root.size.x, root.size.y,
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


## Écarte les rivaux (figés sous le sol) pour un essai où le joueur roule seul. La règle des 60 s sans contact est
## suspendue : personne n'est disqualifié pendant les essais.
func _seul(m: Node) -> void:
	for c in m.cars:
		c.last_hit_t = 1e12
		if c != m.player:
			c.hold = true
			c.freeze = true
			c.global_position = Vector3(-80.0 + 3.5 * m.cars.find(c), -40.0, 0.0)


## Essais plein gaz sur chaque module : assiette, tonneaux, arrêts, temps en l'air et dégâts.
func _essais(m: Node, car_id: String) -> void:
	var p = m.player
	_seul(m)
	var bad := 0
	var list: Array = ESSAIS_AVANT if OS.get_environment("ESSAIS") == "avant" else ESSAIS
	var sk = load("res://scripts/arena/skate_data.gd") if ResourceLoader.exists("res://scripts/arena/skate_data.gd") else null
	for e: Array in list:
		if OS.get_environment("TRACE") != "" and not String(e[0]).contains(OS.get_environment("TRACE")):
			continue
		p.reset_upright()
		p.shield_t = 1e9
		_put(m, p, e[1], e[2], e[3], e[4])
		var tilt := 0.0
		var flip := 0
		var still := 0
		var air := 0
		var hmax := 0.0
		var gone := false
		var z0: float = p.global_position.z
		var rl: Array = sk.RAIL if sk else []
		Input.action_press("accelerate")
		for i in int(float(e[5]) * 60.0):
			await physics_frame
			# Sortie de l'aire, ou garde-corps traversé (passage d'un côté à l'autre entre ses deux bouts).
			var q: Vector3 = p.global_position
			if m.arena.sdf(q.x, q.z) > 1.0:
				gone = true
			if not rl.is_empty() and q.x > float(rl[0]) + 1.0 and q.x < float(rl[1]) - 1.0 and (z0 - float(rl[2])) * (q.z - float(rl[2])) < 0.0:
				gone = true
			if not rl.is_empty() and (q.x <= float(rl[0]) + 1.0 or q.x >= float(rl[1]) - 1.0):
				z0 = q.z
			var up: float = p.global_basis.y.y
			tilt = maxf(tilt, rad_to_deg(acos(clampf(up, -1.0, 1.0))))
			flip += 1 if up < 0.35 else 0
			still += 1 if p.linear_velocity.length() < 0.8 and i > 30 and m.arena.psdf(p.global_position.x, p.global_position.z) < -(2.5 + 0.5 * float(VehicleTypes.TYPES[p.type_id]["L"])) else 0
			var h: float = p.global_position.y - m.arena.height_at(p.global_position.x, p.global_position.z)
			air += 1 if h > 0.45 else 0
			hmax = maxf(hmax, h)
			if OS.get_environment("TRACE") != "" and String(e[0]).contains(OS.get_environment("TRACE")) and i % 6 == 0:
				print("TRACE t=%.1f x=%.1f z=%.1f y=%.2f sol=%.2f v=%.1f vy=%.1f nez=%.0f deg haut=%.2f roues=%s" % [i / 60.0, p.global_position.x, p.global_position.z, p.global_position.y, h, p.linear_velocity.length(), p.linear_velocity.y, rad_to_deg(asin(clampf(p.global_basis.z.y, -1.0, 1.0))), up, str(not p.in_air)])
		Input.action_release("accelerate")
		var ko := flip > 20 or still > 60 or gone
		bad += 1 if ko else 0
		print("ESSAI %s voiture=%s %s : assiette_max=%.0f deg retournee=%.1f s arret_hors_barriere=%.1f s traverse=%s en_l_air=%.1f s hauteur_max=%.1f fin (%.0f ; %.0f) v=%.1f" % ["ECHEC" if ko else "ok", car_id, e[0], tilt, flip / 60.0, still / 60.0, "oui" if gone else "non", air / 60.0, hmax, p.global_position.x, p.global_position.z, p.linear_velocity.length()])
	print("ESSAIS voiture=%s %d/%d sans tonneau, arrêt ni traversée" % [car_id, list.size() - bad, list.size()])
	p.shield_t = 0.0
	for c in m.cars:
		c.freeze = false


## Grande rampe : élan depuis l'est à vitesse donnée, puis à fond. Mesure l'envol et la réception ; capture au sommet.
func _saut(m: Node, car_id: String, prefix: String) -> void:
	var p = m.player
	_seul(m)
	for v0: float in [16.0, 20.0, 24.0, 40.0]:
		p.reset_upright()
		p.hp = 100.0
		for i in 4:
			p.zd[i] = 0.0
		_put(m, p, SAUT[0], SAUT[1], SAUT[2], minf(v0, 26.0))
		m.cam.mode = 0
		m.cam._ready_once = false
		var hp0: float = p.hp
		var air := 0
		var hmax := 0.0
		var ymax := 0.0
		var tilt := 0.0
		var vlip := 0.0
		var vland := 0.0
		var xland := 0.0
		var was := false
		var vy := 0.0
		var shot := false
		var flip := 0
		var landed := 0
		# Nez du tremplin, lu sans citer la classe : le banc doit aussi se compiler sur l'ancien dépôt.
		var sk = load("res://scripts/arena/skate_data.gd") if ResourceLoader.exists("res://scripts/arena/skate_data.gd") else null
		var lip: float = float(sk.BIG[1]) if sk else 4.0
		for i in 600:
			# Régulateur : la vitesse voulue jusqu'au pied de la rampe, puis gaz maintenus.
			var sp: float = p.linear_velocity.length()
			var on: bool = sp < v0 or p.global_position.x < lip + 4.0
			if on:
				Input.action_press("accelerate")
			else:
				Input.action_release("accelerate")
			var e := wrapf(SAUT[2] - atan2(p.global_basis.z.x, p.global_basis.z.z), -PI, PI)
			for a in ["steer_left", "steer_right"]:
				Input.action_release(a)
			if absf(e) > 0.02 and not p.in_air:
				Input.action_press("steer_left" if e > 0.0 else "steer_right", clampf(absf(e) * 3.0, 0.0, 1.0))
			vy = p.linear_velocity.y
			await physics_frame
			var pos: Vector3 = p.global_position
			var h: float = pos.y - m.arena.height_at(pos.x, pos.z)
			var up: float = p.global_basis.y.y
			tilt = maxf(tilt, rad_to_deg(acos(clampf(up, -1.0, 1.0))))
			flip += 1 if up < 0.35 else 0
			var fly: bool = h > 0.45
			if fly and not was and pos.x < 12.0 and pos.x > -8.0 and vlip == 0.0:
				vlip = sp
			if fly:
				air += 1
				hmax = maxf(hmax, h)
				ymax = maxf(ymax, pos.y)
				if not shot and vy > 0.0 and p.linear_velocity.y <= 0.0 and pos.x < 6.0 and v0 == 20.0:
					shot = true
					await _shoot(m, m.cam, "%s_saut.png" % prefix)
			elif was and vland == 0.0 and vlip > 0.0:
				vland = -vy
				xland = pos.x
			was = fly
			# Fin de la mesure une seconde après s'être posé, ou au bout de la réception : le choc contre la barrière ne compte pas.
			landed = landed + 1 if (vland > 0.0 and not fly) else 0
			if pos.x < -48.0 or landed > 60:
				break
		for a in ["accelerate", "steer_left", "steer_right"]:
			Input.action_release(a)
		print("SAUT voiture=%s consigne=%.0f m/s envol=%.1f m/s en_l_air=%.2f s hauteur_sol_max=%.1f altitude_max=%.1f reception x=%.0f vitesse_verticale=%.1f m/s assiette_max=%.0f deg retournee=%.1f s pv %.0f -> %.0f" % [car_id, v0, vlip, air / 60.0, hmax, ymax, xland, vland, tilt, flip / 60.0, hp0, p.hp])
	for c in m.cars:
		c.freeze = false


## Pilote automatique : vise les points de PARCOURS l'un après l'autre à pleine vitesse. Mesure ce qui secoue la voiture.
func _parcours(m: Node, car_id: String, pts: Array = PARCOURS, label := "PARCOURS") -> void:
	var p = m.player
	_seul(m)
	p.reset_upright()
	_put(m, p, pts[0][0], pts[0][1], PI * 0.5, 6.0)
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
	while k < pts.size() and n < 6000:
		var pos: Vector3 = p.global_position
		var t := Vector2(pts[k][0], pts[k][1])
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
		if k + 1 < pts.size():
			var d2 := Vector2(pts[k + 1][0], pts[k + 1][1]) - t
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
	for a in ["accelerate", "brake", "steer_left", "steer_right"]:
		Input.action_release(a)
	print(label + " voiture=%s points=%d/%d duree=%.1f s vmax=%.1f m/s en_l_air=%.2f s plus_long=%.2f s en %s hauteur_max=%.2f assiette_max=%.0f deg choc_vertical=%.1f g arret=%d marches_arriere=%d pv=%.0f" % [car_id, k, pts.size(), n / 60.0, vmax, air / 60.0, airmax / 60.0, worst, hmax, tilt, gmax, stuck, backs, p.hp])
	for c in m.cars:
		c.freeze = false


## 20 s de jeu (DUREE secondes si la variable est donnée) : les IA poursuivent, le joueur est confié à une IA lui aussi.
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
	var zone := {"esplanade": 0, "module": 0, "boucle": 0}
	var flips := 0
	var airmax := 0.0
	var hp0 := 0.0
	for c in m.cars:
		last[c] = c.global_position
		stuck[c] = 0
		hp0 += c.hp
	for f in (int(OS.get_environment("DUREE")) * 60 if OS.get_environment("DUREE") != "" else 1200):
		await physics_frame      # main.gd fait déjà réfléchir l'IA posée sur le joueur
		for i in m.cars.size():
			var c = m.cars[i]
			if not is_instance_valid(c) or not c.alive:
				continue
			var p: Vector3 = c.global_position
			var h: float = p.y - ar.height_at(p.x, p.z)
			hmax = maxf(hmax, h)
			flips += 1 if c.global_basis.y.y < 0.35 else 0
			if ar.sdf(p.x, p.z) > 0.5:
				outs += 1
			if f % 12 == 0:
				_csv.store_line("%.2f,%d,%s,%.2f,%.2f,%.1f,%.2f" % [f / 60.0, i, c.type_id, p.x, p.z, c.linear_velocity.length(), h])
				zone["module" if absf(ar.height_at(p.x, p.z)) > 0.25 else "boucle" if ar.sdf(p.x, p.z) > -14.0 else "esplanade"] += 1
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
	print("PARTIE voitures=%d vivantes=%d arrets_4s=%d retournees_s=%.1f sorties=%d hauteur_max=%.2f pv_perdus=%.0f presence=%s" % [m.cars.size(), alive, st, flips / 60.0, outs, hmax, hp0 - hp1, str(zone)])
