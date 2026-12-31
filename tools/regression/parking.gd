extends SceneTree
## Parking : captures, partie d'essai et temps d'image (jour / nuit), même caméra, même graine, mêmes voitures.
## Usage (affichage virtuel, rendu logiciel) :
##   xvfb-run -a godot --rendering-driver opengl3 --path . --script tools/regression/parking.gd -- <qualité 0-3> <nuit 0|1> <préfixe> <vues> [images_mesurées]
## Vues (séparées par des virgules) : poursuite (caméra basse), cockpit, ensemble (vue d'ensemble),
## portail (vers l'entrée de zone), ilot (au ras d'un îlot), rangee (vers les rangées), choc (le joueur lancé contre
## un îlot : bilan CHOC), abri, choc_abri, choc_epave, combat (choc entre deux voitures, caméra de
## poursuite), partie (20 s de jeu des IA : bilan PARTIE sur la sortie standard, voitures bloquées, sorties,
## hauteur des roues), seq (24 images en course). Huit voitures, graine 4242, 960 x 540, météo « soleil ».
## Avec un dernier argument N, mesure les N images suivantes (ms/image, rendu logiciel Mesa
## llvmpipe : valable en relatif avant / après, pas en valeur absolue).

const SIZE := Vector2i(960, 540)
## Positions des caméras libres : [position, point visé] (repère monde, y vers le haut).
const CAMS := {
	"ensemble": [Vector3(-96.0, 26.0, 70.0), Vector3(20.0, 0.0, -6.0)],
	"portail": [Vector3(30.0, 3.0, 6.0), Vector3(100.0, 4.0, -2.0)],
	"ilot": [Vector3(-6.0, 2.2, 6.0), Vector3(-30.0, 1.0, 22.0)],
	"rangee": [Vector3(20.0, 2.6, 26.0), Vector3(-10.0, 1.2, 42.0)],
	"abri": [Vector3(13.0, 2.6, 7.0), Vector3(24.0, 1.0, 16.5)],
	"epave": [Vector3(34.0, 2.2, 8.0), Vector3(28.5, 0.6, 15.7)],
	# Zone industrielle (mêmes caméras que parking_web.py).
	"est": [Vector3(34.0, 4.2, 4.0), Vector3(120.0, 8.0, -2.0)],
	"nord": [Vector3(6.0, 4.2, 6.0), Vector3(-8.0, 7.0, -100.0)],
	"sud": [Vector3(-6.0, 4.2, -6.0), Vector3(8.0, 7.0, 100.0)],
	"ouest": [Vector3(-34.0, 4.2, -4.0), Vector3(-120.0, 8.0, 2.0)],
	"est_large": [Vector3(-24.0, 30.0, 12.0), Vector3(136.0, 0.0, 0.0)],
	"ouest_large": [Vector3(24.0, 30.0, -12.0), Vector3(-136.0, 0.0, 0.0)],
	"nord_large": [Vector3(0.0, 34.0, 40.0), Vector3(0.0, 0.0, -100.0)],
	"sud_large": [Vector3(0.0, 34.0, -40.0), Vector3(0.0, 0.0, 100.0)],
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
	main.arena_kind = 6
	main.opponents = 7
	var t_load := Time.get_ticks_msec()
	change_scene_to_file("res://scenes/main.tscn")
	await scene_changed
	seed(4242)
	var m = current_scene
	var waited := 0
	while m.state != 2 and waited < 3600:
		await physics_frame
		waited += 1
	assert(m.state == 2 and m.cars.size() == 8)
	print("CHARGEMENT_S %.1f (scène jusqu'au compte à rebours, llvmpipe)" % ((Time.get_ticks_msec() - t_load) / 1000.0))
	var player = m.player
	Input.action_press("accelerate")
	for i in 90:
		await physics_frame
	Input.action_release("accelerate")
	var pxf: Transform3D = player.global_transform
	var free: Camera3D = _free_cam(m)
	for v in views:
		if v == "combat" or v == "seq" or v == "partie" or v.begins_with("choc") or v == "traverse" or v == "arbre":
			continue
		if v == "poursuite" or v == "cockpit":
			# « Proche » (1) : caméra basse ; cockpit (3) par next_mode, qui montre aussi l'habitacle.
			m.cam.mode = 0 if v == "poursuite" else 2
			m.cam.next_mode()
			for i in 6:
				await process_frame
			await _shoot(m, m.cam, "%s_%s.png" % [prefix, v])
			if v == "cockpit":
				m.cam.next_mode()
				m.cam.next_mode()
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
	if "choc" in views:
		# Choc contre un îlot : le joueur lancé à 12 m/s vers le bout ouest de l'îlot (15,3 ; 18,5) doit être
		# arrêté par la bordure (CHOC x_max < 14), pas la traverser ; capture en poursuite juste après.
		player.global_transform = Transform3D(Basis(Vector3.UP, PI * 0.5), Vector3(4.0, 0.4, 18.5))
		player.linear_velocity = Vector3(12.0, 0.0, 0.0)
		player.angular_velocity = Vector3.ZERO
		player.reset_physics_interpolation()
		m.cam.mode = 1
		Input.action_press("accelerate")
		var xmax := -1e9
		for i in 100:
			await physics_frame
			xmax = maxf(xmax, player.global_position.x)
		Input.action_release("accelerate")
		print("CHOC x_max=%.2f x_fin=%.2f z_fin=%.2f vivant=%s" % [xmax, player.global_position.x, player.global_position.z, str(player.alive)])
		await _shoot(m, m.cam, "%s_choc.png" % prefix)
	for v in ["choc_abri", "choc_epave"]:
		if v in views:
			await _choc2(m, v, prefix)
	for v in ["traverse", "arbre"]:
		if v in views:
			await _choc3(m, v, prefix)
	if "partie" in views:
		await _partie(m)
	if n_time > 0:
		paused = false
		m.cam.make_current()
		for i in 10:
			await RenderingServer.frame_post_draw
		var t0 := Time.get_ticks_usec()
		var dts: Array[float] = []
		var tp := t0
		for i in n_time:
			await RenderingServer.frame_post_draw
			var tn := Time.get_ticks_usec()
			dts.append((tn - tp) / 1000.0)
			tp = tn
		var ms := (Time.get_ticks_usec() - t0) / 1000.0 / n_time
		dts.sort()
		print("TEMPS_IMAGE_MS %.1f (%d images, llvmpipe, q=%d nuit=%s) max %.1f p90 %.1f" % [ms, n_time, quality, night, dts[-1], dts[int(dts.size() * 0.9)]])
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
	for i in 3:
		await RenderingServer.frame_post_draw
	assert(root.get_texture().get_image().save_png(path) == OK)
	print("CAPTURE ", path)
	if pause:
		paused = false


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


## Partie d'essai : 20 s de jeu des IA (le joueur roule tout droit puis tourne). Bilan sur la sortie standard :
## voitures bloquées (moins de 1 m parcouru en 4 s), sorties du terrain, hauteur maximale du châssis (bosse,
## rampe ou collision fantôme), nombre de voitures encore en course.
func _partie(m: Node) -> void:
	paused = false
	var ar = m.arena
	var n: int = m.cars.size()
	var last: Array = []
	var stuck: Array = []
	var maxy := 0.0
	var outs := 0
	for c in m.cars:
		last.append(c.global_position)
		stuck.append(0)
	Input.action_press("accelerate")
	for f in 1200:
		if f == 300:
			Input.action_press("steer_left")
		if f == 420:
			Input.action_release("steer_left")
		await physics_frame
		for i in n:
			var c = m.cars[i]
			if not is_instance_valid(c):
				continue
			var p: Vector3 = c.global_position
			maxy = maxf(maxy, p.y - ar.height_at(p.x, p.z))
			if ar.sdf(p.x, p.z) > 0.5:
				outs += 1
			if f % 240 == 239:
				if p.distance_to(last[i]) < 1.0 and c.alive:
					stuck[i] += 1
				last[i] = p
	Input.action_release("accelerate")
	var alive := 0
	for c in m.cars:
		if is_instance_valid(c) and c.alive:
			alive += 1
	print("PARTIE voitures=%d vivantes=%d bloquees_4s=%s sorties=%d haut_max=%.2f" % [n, alive, str(stuck), outs, maxy])


## Choc contre un abri de chariots (22,3 ; 15,7) ou contre la carcasse brûlée de (28,55 ; 15,7) : le joueur part de
## z = 4 vers +z à 14 m/s. Bilan CHOC_ABRI (morceaux libérés) ou CHOC_EPAVE (z maximal atteint : l'arrière de la
## carcasse est à z = 12,5).
func _choc2(m: Node, v: String, prefix: String) -> void:
	var player = m.player
	var x := 22.3 if v == "choc_abri" else 28.55
	player.global_transform = Transform3D(Basis(), Vector3(x, 0.4, 4.0))
	player.linear_velocity = Vector3(0.0, 0.0, 14.0)
	player.angular_velocity = Vector3.ZERO
	player.reset_physics_interpolation()
	m.cam.mode = 1
	paused = false
	Input.action_press("accelerate")
	var zmax := -1e9
	for i in 75:
		await physics_frame
		zmax = maxf(zmax, player.global_position.z)
	Input.action_release("accelerate")
	await _shoot(m, m.cam, "%s_%s.png" % [prefix, v])
	if v == "choc_abri":
		var sh = m.arena.props.get_node_or_null("AbrisChariots")
		var n := 0
		for p in sh._pc:
			if p["out"]:
				n += 1
		print("CHOC_ABRI morceaux_liberes=%d/%d z_joueur=%.2f" % [n, sh._pc.size(), player.global_position.z])
	else:
		print("CHOC_EPAVE z_max=%.2f pv_joueur=%.1f" % [zmax, player.hp])


## Îlot franchissable (15,3 ; 18,5) : « traverse », le joueur le coupe en largeur à 14 m/s (vers +x, à z 18,4, à
## travers un bloc de haie) ; « arbre », il fonce vers -z sur l'arbre de l'îlot (15,3 ; 22,5). Bilan TRAVERSE / ARBRE.
func _choc3(m: Node, v: String, prefix: String) -> void:
	var player = m.player
	var zone = m.arena.decor.zone
	var hp0: float = player.hp
	if v == "traverse":
		player.global_transform = Transform3D(Basis(Vector3.UP, PI * 0.5), Vector3(5.0, 0.4, 18.4))
		player.linear_velocity = Vector3(14.0, 0.0, 0.0)
	else:
		player.global_transform = Transform3D(Basis(Vector3.UP, PI), Vector3(15.3, 0.4, 32.0))
		player.linear_velocity = Vector3(0.0, 0.0, -14.0)
	player.angular_velocity = Vector3.ZERO
	player.reset_physics_interpolation()
	m.cam.mode = 1
	paused = false
	Input.action_press("accelerate")
	var xm := -1e9
	var zm := 1e9
	var ym := 0.0
	for i in 70:
		await physics_frame
		xm = maxf(xm, player.global_position.x)
		zm = minf(zm, player.global_position.z)
		ym = maxf(ym, player.global_position.y)
		if i == 40:
			await _shoot(m, m.cam, "%s_%s.png" % [prefix, v], false)
	Input.action_release("accelerate")
	var nt := 0
	for t in zone._tufts:
		if t["f"]:
			nt += 1
	var nh := 0
	for hd in zone._hedges:
		if float(hd["h"]) < 0.25:
			nh += 1
	var b: Dictionary = zone._bend[6]
	print("%s x_max=%.2f z_min=%.2f y_max=%.2f touffes_couchees=%d haies_ecrasees=%d arbre_pli=%.2f rad pv=%.1f->%.1f" % [v.to_upper(), xm, zm, ym, nt, nh, (b["t"] as Vector2).length(), hp0, player.hp])
