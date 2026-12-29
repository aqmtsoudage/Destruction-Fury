extends SceneTree
## IA (scripts/ai/ai_driver.gd) : la place que prennent les adversaires. Mêmes contrôles que ia_web.js.
## godot --headless --path . --fixed-fps 10 --script tools/regression/ia.gd -- [arene=0,5] [lim=20 : secondes de matchs par arène]
##   [mode=classic] [diff=medium] [n=8 : voitures] [graine=1] [web=/tmp/ia_web.json : circuits du jeu web (ia_web.js out=…)]
## Carte et circuits : la carte donne la vraie distance au mur, à l'îlot, au gouffre ou à l'obstacle ; chaque circuit est fermé,
## ses points sont réguliers et passent à 2,5 m au moins de tout ; avec web=, ce sont ceux du jeu web, à 5 cm près.
## Matchs entre IA : présence et chocs au centre / au milieu / à l'extérieur (trois zones de même surface), durée, vitesse, voitures
## éliminées pour 60 s sans choc. En moyenne sur les arènes jouées, part des chocs au centre moins part à l'extérieur sous
## 20 points (55 à City et au Champ de maïs, dont la place et la cuvette sont au milieu).
## Un ou deux matchs par arène, cinq minutes pour les dix : en lancer plusieurs à la fois avec arene=, trois arènes au moins
## chacune. Code de sortie 1 au premier écart.

var _bad := 0
var _car: GDScript       # chargés à l'exécution : leurs classes n'existent pas encore quand ce script est lu
var _ai: GDScript


func _initialize() -> void:
	run.call_deferred()


func _ko(kind: int, t: String) -> void:
	_bad += 1
	if _bad < 12:
		print("ECART arène ", kind, " : ", t)


func run() -> void:
	var a := {"arene": "0,1,2,3,5,6,7,8,9,10,11,12", "lim": "20", "mode": "classic", "diff": "medium", "n": "8", "graine": "1"}
	for s in OS.get_cmdline_user_args():
		a[s.get_slice("=", 0)] = s.get_slice("=", 1)
	_car = load("res://scripts/vehicle/car.gd")
	_ai = load("res://scripts/ai/ai_driver.gd")
	var arena_script: GDScript = load("res://scripts/arena/arena.gd")
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	save.data["quality"] = load("res://scripts/core/quality.gd").preset(0)
	var main := load("res://scripts/main.gd")
	main.no_save = true
	main.skip_menu = true
	main.game_mode = a["mode"]
	main.difficulty = a["diff"]
	main.opponents = int(a["n"]) - 1
	var web := {}
	if a.has("web"):
		web = JSON.parse_string(FileAccess.get_file_as_string(a["web"]))
	var list: PackedStringArray = a["arene"].split(",")
	var gap := 0.0
	var most := 0.0
	for k in list:
		var kind := int(k)
		main.arena_kind = kind
		var ids: Array = arena_script.allowed_types(kind)
		if load("res://scripts/data/shop.gd").arena_restricted(kind):
			ids = load("res://scripts/data/shop.gd").allowed_ids(kind)
		var o := {"m": 0, "dur": 0.0, "n": 0, "v": 0.0, "stop": 0, "pos": [0, 0, 0], "hit": [0, 0, 0], "dq": 0, "fell": 0, "sunk": 0, "pou": 0}
		var t0 := Time.get_ticks_msec()
		while Time.get_ticks_msec() - t0 < float(a["lim"]) * 1000.0:
			seed(int(a["graine"]) * 7919 + o["m"] * 104729)
			main.player_car = ids[randi() % ids.size()]
			change_scene_to_file("res://scenes/main.tscn")
			await scene_changed
			while current_scene.arena == null or current_scene.arena.rings.is_empty():
				await process_frame
			if o["m"] == 0:
				_map(current_scene.arena, kind, web.get(k, []))
			await _match(current_scene, o)
			o["m"] += 1
		var h: Array = _pc(o["hit"])
		gap += float(h[0] - h[2]) / list.size()
		most += (55.0 if kind == 7 or kind == 8 else 20.0) / list.size()
		print("arène %2d : %d matchs de %.0f s · présence %s · chocs %s · %.0f km/h, arrêt %.0f %% · 60 s sans choc %d et chutes %d" % [kind, o["m"],
			o["dur"] / o["m"], "/".join(_pc(o["pos"])), "/".join(h), o["v"] / o["n"] * 3.6, 100.0 * o["stop"] / o["n"], o["dq"], o["fell"]] + (", sous la glace %d (%d des deux, poussées par un autre)" % [o["sunk"], o["pou"]] if kind == 9 else ""))
	if gap >= most:
		_bad += 1
		print("ECART : trop de chocs au centre")
	print("IA %s %s %s : %d arènes, chocs au centre moins à l'extérieur %.0f points (moins de %.0f attendus), %d écart(s)" % ["OK" if _bad == 0 else "ECHEC",
		a["mode"], a["diff"], list.size(), gap, most, _bad])
	unload_current_scene()
	await process_frame
	await process_frame
	quit(0 if _bad == 0 else 1)


static func _pc(v: Array) -> Array:
	var t := maxf(1.0, v[0] + v[1] + v[2])
	return v.map(func(x: int) -> int: return roundi(x / t * 100.0))


func _map(ar: Node3D, kind: int, web: Array) -> void:
	var real := func(x: float, z: float) -> float:
		var d: float = -ar.asdf(x, z)
		for q: Vector3 in ar.obstacles:
			d = minf(d, Vector2(x - q.x, z - q.y).length() - q.z)
		return d
	var worst := 0.0
	for i in 4000:
		var x: float = (fmod(i * 0.6180339887, 1.0) * 2.0 - 1.0) * ar.data.half_x
		var z: float = (fmod(i * 0.7548776662, 1.0) * 2.0 - 1.0) * ar.data.half_z
		var d: float = real.call(x, z)
		if d > 0.3 and d < 6.0:
			worst = maxf(worst, absf(ar.clearance(x, z) - d))
	if worst > 0.6:
		_ko(kind, "carte, %.2f m d'écart avec la vraie distance" % worst)
	for k in ar.rings.size():
		var r: PackedVector3Array = ar.rings[k]
		for i in r.size():
			var p := r[i]
			var l := Vector2(p.x, p.y).distance_to(Vector2(r[(i + 1) % r.size()].x, r[(i + 1) % r.size()].y))
			var d: float = real.call(p.x, p.y)
			if d < 2.5:
				_ko(kind, "circuit %d, point %d à %.1f m d'un mur ou d'un obstacle" % [k, i, d])
			if l < 2.8 or l > 4.8 or p.z <= 5.0:
				_ko(kind, "circuit %d, point %d, pas de %.1f m, vitesse %.1f" % [k, i, l, p.z])
	if web.is_empty():
		return
	if web.size() != ar.rings.size():
		_ko(kind, "%d circuits, %d sur le web" % [ar.rings.size(), web.size()])
		return
	for k in web.size():
		var r: PackedVector3Array = ar.rings[k]
		if web[k].size() != r.size():
			_ko(kind, "circuit %d de %d points, %d sur le web" % [k, r.size(), web[k].size()])
			continue
		for i in r.size():
			if Vector2(web[k][i][0] - r[i].x, web[k][i][1] - r[i].y).length() > 0.05 or absf(web[k][i][2] - r[i].z) > 0.2:
				_ko(kind, "circuit %d, point %d différent du web : %s, %s" % [k, i, r[i], web[k][i]])


func _match(m: Node, o: Dictionary) -> void:
	var wait := 0
	while m.state != 2 and wait < 3000:
		await physics_frame
		wait += 1
	seed(4242 + o["m"])
	var ar: Node3D = m.arena
	var kind9: bool = ar.kind == 9       # Alaska : chutes, glace fragile, et celles où un autre l'a poussée
	var half := Vector2(ar.data.half_x, ar.data.half_z)
	# Trois zones de même surface autour du centre.
	var rr: Array[float] = []
	for x in range(-int(half.x), int(half.x), 2):
		for z in range(-int(half.y), int(half.y), 2):
			if ar.asdf(x + 1.0, z + 1.0) < -1.5:
				rr.append((Vector2(x + 1.0, z + 1.0) / half).length())
	rr.sort()
	var zone := func(c: Node3D) -> int:
		var r := (Vector2(c.global_position.x, c.global_position.z) / half).length()
		return 0 if r < rr[rr.size() / 3] else (1 if r < rr[rr.size() * 2 / 3] else 2)
	m.player.ai = _ai.new(m.player, ar, m.difficulty)
	var last := {}
	for c in m.cars:
		last[c] = [c.last_hit_t, _car.sim_t]
	var t0: float = _car.sim_t
	var step := 0
	var left: int = m.cars.size()
	while left > 1 and _car.sim_t - t0 < 240.0:
		await physics_frame
		step += 1
		left = 0
		for c in m.cars:
			if not c.alive:
				if last.has(c):
					o["dq"] += 1 if _car.sim_t - c.last_hit_t > 59.5 else 0
					var f: bool = c.fell_t >= 0.0 if kind9 else c.global_position.y < -2.5
					o["fell"] += 1 if f else 0
					o["sunk"] += 1 if kind9 and c.drowned else 0
					if kind9 and (f or c.drowned) and c.last_by and c.last_by != c and _car.sim_t - c.last_by_t < (9.0 if c.drowned else 5.0):
						o["pou"] += 1
					last.erase(c)
				continue
			left += 1
			if c.last_hit_t != last[c][0]:
				if c.last_hit_t - last[c][1] > 0.5:
					o["hit"][zone.call(c)] += 1
				last[c] = [c.last_hit_t, c.last_hit_t]
			if step % 6:
				continue
			var v := Vector2(c.linear_velocity.x, c.linear_velocity.z).length()
			o["n"] += 1
			o["v"] += v
			o["stop"] += 1 if v < 2.0 else 0
			o["pos"][zone.call(c)] += 1
	o["dur"] += _car.sim_t - t0
