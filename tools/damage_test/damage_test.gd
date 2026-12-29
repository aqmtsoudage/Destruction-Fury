extends Node
## Scène de test des dégâts (Godot) : mêmes chocs aux mêmes endroits que tools/damage_test/web_test.js.
## godot --path . res://tools/damage_test/damage_test.tscn -- out=/chemin q=0 ids=ht,cy,jp [shocks=avant,gros] [oneframe=1]
## Écrit <out>/<id>_q<q>_<n>_<choc>.png (960×600), puis quitte.

const SHOCKS := ["avant", "arriere", "cote", "coin", "tonneau", "gros", "phare", "pc", "retro", "roue", "arrach", "vide", "petit", "train"]   # les 6 premiers : scène standard ; les autres, gros plans par élément
var _out := "user://damage_test"
var _q := 0
var _ids := ["ht", "cy", "jp"]
var _sh: Array = SHOCKS.slice(0, 6)
var _main: Node
var _cam: Camera3D
var _one_frame := false   # dessine uniquement les captures, garde les pas du test ; pas une mesure FPS
var _fps := false           # fps=1 : 8 voitures très abîmées, mesure des images par seconde (rendu logiciel : seule la comparaison avant/après a un sens)
var _aim := Vector3.ZERO      # point visé (repère de la voiture) par les gros plans


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.split("=")
		if kv.size() != 2:
			continue
		match kv[0]:
			"out": _out = kv[1]
			"q": _q = int(kv[1])
			"ids": _ids = Array(kv[1].split(","))
			"shocks": _sh = Array(kv[1].split(","))
			"fps": _fps = kv[1] == "1"
			"oneframe": _one_frame = kv[1] == "1"
	if _one_frame and _fps:
		push_error("oneframe incompatible avec fps")
		get_tree().quit(1)
		return
	if _one_frame:
		RenderingServer.render_loop_enabled = false
	DirAccess.make_dir_recursive_absolute(_out)
	SaveGame.load_game()
	SaveGame.data["quality"] = Quality.preset(_q)
	print("QUALITE DEMANDEE ", _q, " ACTUELLE ", Quality.level())
	assert(Quality.level() == _q)
	Main.no_save = true
	Main.skip_menu = false
	Main.arena_kind = 0
	get_window().size = Vector2i(960, 600)
	_main = load("res://scenes/main.tscn").instantiate()
	add_child(_main)
	print("scène chargée")
	while _main.get("arena") == null:
		await get_tree().process_frame
	print("arène prête")
	for i in 30:
		await get_tree().process_frame
	_run()


func _frames(n: int) -> void:
	for i in n:
		Car.sim_t += 1.0 / 60.0      # le match de fond est arrêté : on fait avancer l'horloge des dégâts (clignotements, pièces qui pendent)
		await get_tree().process_frame


func _run() -> void:
	_main.attract = false      # sinon le match de fond remplace les voitures de test
	for c in _main.get_children():
		if c is CanvasLayer:
			c.visible = false
	_cam = Camera3D.new()
	_cam.fov = 60.0
	add_child(_cam)
	_cam.current = true
	var arena: Arena = _main.arena
	if _fps:
		await _fps_run(arena)
		get_tree().quit()
		return
	for id in _ids:
		for k in _sh.size():
			var sh: String = _sh[k]
			seed(4242)
			for c in _main.cars:
				c.queue_free()
			_main.cars.clear()
			# Plus de match d'IA de fond : sinon il en relance un (et retire la voiture de test) quand il n'en reste qu'une.
			_main.set("attract", false)
			await _frames(2)
			var car := Car.new()
			car.setup(id, arena, Color(0.17, 0.37, 0.68), "classic")
			car.hold = true
			_main.add_child(car)
			car.global_transform = Transform3D(Basis.IDENTITY, Vector3(0.0, arena.height_at(0.0, 0.0) + 0.15, 0.0))
			car.reset_physics_interpolation()
			_main.cars.append(car)
			await _frames(10)
			_shock(car, sh)
			await _frames(24)
			var t: Dictionary = VehicleTypes.TYPES[id]
			var L := float(t["L"])
			var V := {"avant": Vector3(2.2, 1.5, L * 0.5 + 2.6), "arriere": Vector3(-2.2, 1.5, -L * 0.5 - 2.6), "cote": Vector3(3.9, 1.4, 0.4), "petit": Vector3(5.2, 1.5, 0.4),
				"coin": Vector3(2.9, 1.4, L * 0.5 + 1.9), "tonneau": Vector3(2.7, 3.0, 2.7), "gros": Vector3(1.6, 1.2, L * 0.5 + 2.6),
				"phare": Vector3(1.4, 0.7, L * 0.5 + 1.1), "pc": Vector3(2.1, 0.8, L * 0.5 + 2.1), "retro": Vector3(0.0, 1.9, L * 0.5 + 2.2), "roue": Vector3(2.9, 0.8, L * 0.25 + 2.3), "arrach": Vector3(3.2, 1.5, L * 0.5 + 2.2), "vide": Vector3(3.6, 1.4, 2.4),
				"train": _aim + Vector3(0.95, 0.12, 0.62)}
			var o := car.global_position
			if sh == "phare":
				_cam.global_position = o + car.global_basis * (_aim + Vector3(0.9, -0.05, 1.0))
				_cam.look_at(o + car.global_basis * _aim)
			elif sh == "train":
				_cam.global_position = o + car.global_basis * V[sh]
				_cam.look_at(o + car.global_basis * _aim)
			else:
				_cam.global_position = o + car.global_basis * V[sh]
				_cam.look_at(o + Vector3(0.0, float(t["ride"]) + float(t["H"]) * 0.5, 0.0))
			await _frames(4)
			if _one_frame:
				RenderingServer.render_loop_enabled = true
				for frame in 3:
					await RenderingServer.frame_post_draw
			var img := get_viewport().get_texture().get_image()
			var draws := get_viewport().get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME)
			var primitives := get_viewport().get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME)
			if _one_frame:
				RenderingServer.render_loop_enabled = false
			var n := SHOCKS.find(sh)
			var saved := img.save_png("%s/%s_q%d_%d_%s.png" % [_out, id, _q, n, sh])
			assert(saved == OK)
			print("ok ", id, " ", _q, " ", sh, " draws=", draws, " primitives=", primitives)
	get_tree().quit()


func _fps_run(arena: Arena) -> void:
	seed(99)
	for c in _main.cars:
		c.queue_free()
	_main.cars.clear()
	await _frames(2)
	for i in 8:
		var car := Car.new()
		car.setup(_ids[i % _ids.size()], arena, Color(0.17, 0.37, 0.68), "classic")
		car.hold = true
		_main.add_child(car)
		var x := (i % 4 - 1.5) * 5.0
		var z := (i >> 2) * 7.0 - 3.0
		car.global_transform = Transform3D(Basis.IDENTITY, Vector3(x, arena.height_at(x, z) + 0.15, z))
		car.reset_physics_interpolation()
		_main.cars.append(car)
		await _frames(4)
		var t: Dictionary = VehicleTypes.TYPES[car.type_id]
		for k in 14:
			var a := k * 1.9
			var lx := cos(a) * float(t["W"]) * 0.5
			var lz := sin(a) * float(t["L"]) * 0.5
			var p := car.global_transform * Vector3(lx, float(t["ride"]) + float(t["H"]) * 0.55, lz)
			var n := car.global_basis * Vector3(-cos(a), 0.0, -sin(a)).normalized()
			car.hurt(p, 24.0 * car.armor * pow(car.mass_kg, 0.32) * 205.0, null, false, car.mass_kg * 8.0, n, 1.0, 8.0)
			car.hp = 100.0
	_cam.global_position = Vector3(0.0, arena.height_at(0.0, 0.0) + 14.0, 16.0)
	_cam.look_at(Vector3(0.0, arena.height_at(0.0, 0.0), 0.0))
	await _frames(40)
	var t0 := Time.get_ticks_usec()
	await _frames(120)
	print("FPS Godot (8 voitures très abîmées, rendu logiciel) : ", "%.2f" % (120.0 * 1e6 / float(Time.get_ticks_usec() - t0)))


func _shock(c: Car, sh: String) -> void:
	var t: Dictionary = VehicleTypes.TYPES[c.type_id]
	var L := float(t["L"])
	var W := float(t["W"])
	var ry := float(t["ride"])
	var hh := float(t["H"])
	var e := func(d: float) -> float: return d * c.armor * pow(c.mass_kg, 0.32) * 205.0
	var hit := func(lx: float, lz: float, nx: float, nz: float, d: float, fy := 0.55) -> void:
		var p := c.global_transform * Vector3(lx, ry + hh * fy, c.z_now(lz))     # même tôle à chaque choc, nez déjà enfoncé compris
		var n := c.global_basis * Vector3(nx, 0.0, nz).normalized()
		c.hurt(p, e.call(d), null, false, c.mass_kg * maxf(4.0, d * 0.35), n, 1.0, 8.0)
		c.hp = 100.0
	match sh:
		"avant":
			for i in 3: hit.call(0.0, L / 2, 0.0, -1.0, 20.0)
		"arriere":
			for i in 3: hit.call(0.0, -L / 2, 0.0, 1.0, 20.0)
		"petit":
			hit.call(W / 2, 0.1, -1.0, 0.0, 5.0)      # petit choc de flanc : une seule section marquée
		"cote":
			for i in 3: hit.call(W / 2, 0.1, -1.0, 0.0, 20.0)
		"coin":
			for i in 3: hit.call(W * 0.42, L * 0.46, -0.6, -0.8, 22.0)
		"tonneau":
			for i in 2:
				c.body_hit(c.global_transform * Vector3(0.0, ry + hh + float(t["cabH"]) + 0.05, 0.0), 8.0)
				c.hp = 100.0
		"gros":
			hit.call(0.0, L / 2, 0.0, -1.0, 60.0)
			hit.call(0.2, L / 2, 0.0, -1.0, 35.0)
		"phare":      # gros plans : seuls les blocs optiques, la pièce ou le rétroviseur touché encaissent (pas de capot qui s'ouvre au hasard)
			var best := {}
			for l in c.damage.lights():
				if l["front"] and not l["bar"] and (best.is_empty() or (l["p0"] as Vector3).x > (best["p0"] as Vector3).x):
					best = l
			_aim = best["p0"]
			c.damage._hurt_lights(_aim, 27.0)
		"pc":
			_part_hit(c, Vector3(W * 0.3, ry + hh * 0.2, L / 2), Vector3(0.0, 0.0, -1.0), 15.5)
		"retro":      # rétroviseur gauche : choc léger (rabattu) ; rétroviseur droit : choc moyen (arraché) ; l'aile ne bouge pas
			_part_hit(c, Vector3(W * 0.5, ry + hh * 0.95, L * 0.12), Vector3(-1.0, 0.0, 0.0), 9.0)
			_part_hit(c, Vector3(-W * 0.5, ry + hh * 0.95, L * 0.12), Vector3(1.0, 0.0, 0.0), 22.0)
		"arrach":      # pare-chocs avant, capot et porte (côté +x) arrachés : phares et rétroviseur du côté doivent partir avec
			var dm = c.damage
			for p in dm._parts:
				if p["done"] or not p.has("lo"):
					continue
				var k: String = p["lo"]["k"]
				var ctr: Vector3 = (p["box"] as AABB).get_center()
				if (k == "bump" and ctr.z > 0.0) or k == "hood" or (k == "door" and ctr.x > 0.0):
					dm._drop_part(p, Vector3(1.5, 2.5, 1.0))
			for l in dm.lights():
				if not l["bar"]:
					print("CONTROLE phare front=", l["front"], " x=", snappedf((l["p0"] as Vector3).x, 0.01), " visible=", (l["mi"] as Node3D).visible, " st=", l["st"])
			for q in dm._parts:
				if String(q["key"]).begins_with("mir"):
					print("CONTROLE retro x=", snappedf((q["p0"] as Vector3).x, 0.01), " fixe=", not q["done"])
		"roue":
			c.tire(2, 2)
			c.lose_wheel(0, Vector3(-1.0, 0.0, -0.3), 0.5)
		"train":      # roue avant gauche partie, sans son débris : gros plan sur l'arbre, le bras et le moyeu (car_corners.gd)
			var w: Dictionary = c.wheels[0]
			var piv: Node3D = w["nodes"][0]
			c.lose_wheel(0, Vector3(-1.0, 0.0, 0.0), 0.5)
			piv.visible = false
			_aim = Vector3(float(w["x"]) - 0.2, c.wr + 0.02, float(w["z"]))
		"vide":       # tous les ouvrants arrachés : rien ne doit rester sur la voiture sans rien toucher (VIDE = 0 morceau)
			var dm = c.damage
			var before := _vide_scan(c)
			for p in dm._parts:
				if p.has("pid") and not p["done"]:
					dm._drop_part(p, Vector3(0.0, 4.0, 0.0))
			var left: Array = []
			for x in _vide_scan(c):
				if not before.has(x):
					left.append(x)
			print("VIDE ", c.type_id, " q", _q, " : ", left.size(), " morceau(x) ", left)


func _part_hit(c: Car, lp: Vector3, n: Vector3, d: float) -> void:
	c.damage._hurt_parts(lp, n, d, 6.0)
	c.damage._check_parts()


## Morceaux (sommets soudés au mm) des maillages du modèle qui ne touchent rien de fixe (caisse visible, vitres, benne,
## moteur), directement ou par d'autres morceaux qui la touchent ; clé : nom du nœud et premier triangle.
func _vide_scan(c: Car) -> Array:
	var dm = c.damage
	var root: Node3D = dm._sup_root
	if root == null:
		return []
	var H := 0.05
	var G := {}
	var keyf := func(q: Vector3) -> int: return (floori(q.x / H) + 2000) + (floori(q.y / H) + 2000) * 4096 + (floori(q.z / H) + 2000) * 16777216
	var near := func(q: Vector3) -> bool:
		var k: int = keyf.call(q)
		for dz in [-16777216, 0, 16777216]:
			for dy in [-4096, 0, 4096]:
				for dx in [-1, 0, 1]:
					if G.has(k + dx + dy + dz):
						return true
		return false
	var add_tri := func(a: Vector3, b: Vector3, d: Vector3) -> void:
		var u := b - a
		var v := d - a
		var n := clampi(ceili(maxf(maxf(u.length(), v.length()), (v - u).length()) / H), 1, 60)
		for i in n + 1:
			for j in n + 1 - i:
				G[keyf.call(a + u * (float(i) / n) + v * (float(j) / n))] = true
	var fixed: Array = []
	var comps: Array = []
	var pnl: PackedVector4Array = dm._pnl
	for n in root.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		if not mi.is_visible_in_tree() or mi.mesh == null:
			continue
		var nm := String(mi.name)
		var xf: Transform3D = CarDamage._rel_xf(mi, root)
		var mt: Array = CarDamage._mesh_tris(mi.mesh, xf)
		var P: PackedVector3Array = mt[0]
		var I: PackedInt32Array = mt[1]
		# caisse, vitres, benne, moteur et passages de roue / coffre vide (structure dévoilée sous l'ouvrant) : fixes
		if nm.begins_with("def__paint") or nm.begins_with("def__glass") or nm.begins_with("def__cargo") or mi == dm._engine or nm.begins_with("cache_arch") or nm.begins_with("cache_trunkin") or nm.begins_with("cache_malle"):
			var col := PackedColorArray()
			if nm.begins_with("def__paint") and mi.mesh.get_surface_count() == 1:
				var cc = mi.mesh.surface_get_arrays(0)[Mesh.ARRAY_COLOR]
				if cc != null:
					col = cc
			for t in I.size() / 3:
				var hole := false
				for q in 3:
					if not col.is_empty():
						var pid := int((1.0 - col[I[t * 3 + q]].a) * 16.0 + 0.5)
						if pid > 0 and pid <= 12 and pnl[pid - 1].w > 1.5:
							hole = true
				if not hole:
					add_tri.call(P[I[t * 3]], P[I[t * 3 + 1]], P[I[t * 3 + 2]])
			continue
		# morceaux
		var par := PackedInt32Array()
		par.resize(P.size())
		var pk := {}
		for i in P.size():
			var kq := Vector3i(roundi(P[i].x * 1000.0), roundi(P[i].y * 1000.0), roundi(P[i].z * 1000.0))
			par[i] = pk.get(kq, i)
			if par[i] == i:
				pk[kq] = i
		for t in I.size() / 3:
			for e in 2:
				var a := I[t * 3]
				var b := I[t * 3 + 1 + e]
				while par[a] != a:
					a = par[a]
				while par[b] != b:
					b = par[b]
				if a != b:
					par[b] = a
		var cm := {}
		for t in I.size() / 3:
			var r := I[t * 3]
			while par[r] != r:
				r = par[r]
			if not cm.has(r):
				cm[r] = {"k": "%s#%d" % [String(root.get_path_to(mi)), t], "t": [], "P": P, "I": I}
			(cm[r]["t"] as Array).append(t)   # Array : un tableau compact serait copié par « as », le morceau resterait vide
		comps.append_array(cm.values())
	var ch := true
	var left: Array = comps
	while ch:
		ch = false
		var nx: Array = []
		for o in left:
			var P: PackedVector3Array = o["P"]
			var I: PackedInt32Array = o["I"]
			var ok := false
			for t in o["t"]:
				for q in 3:
					if near.call(P[I[t * 3 + q]]):
						ok = true
						break
				if ok:
					break
			if ok:
				ch = true
				for t in o["t"]:
					add_tri.call(P[I[t * 3]], P[I[t * 3 + 1]], P[I[t * 3 + 2]])
			else:
				nx.append(o)
		left = nx
	var out: Array = []
	for o in left:
		out.append(o["k"])
	return out
