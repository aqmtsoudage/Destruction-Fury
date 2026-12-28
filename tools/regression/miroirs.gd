extends SceneTree
## Miroirs de la vue cockpit, Godot : pendant de miroirs_web.js.
## godot --headless --path . --fixed-fps 60 --script tools/regression/miroirs.gd -- [id=ht,x4 | id=tous] [q=1] [nuit=1] [arene=0] [web=/fichier.json]
##   [out=/dossier hors dépôt : captures, sans --headless]
## Par véhicule : un miroir intérieur et un par rétroviseur extérieur du modèle, tous tournés vers l'arrière ; un seul
## refait par image, chacun à son tour, aucun hors de la vue cockpit ; un rétroviseur plié suit, un rétroviseur arraché n'a
## plus de miroir. web : json de miroirs_web.js (même qualité) : mêmes places (5 mm), normales (1 degré) et champs (2 %).
## Finit par « MIROIRS OK » ou « MIROIRS ECHEC n ».

var _bad := 0
var _a := {}


func _initialize() -> void:
	run.call_deferred()


func _ko(id: String, t: String) -> void:
	_bad += 1
	print("MIROIRS ECHEC ", id, " : ", t)


func _wait(n: int) -> void:
	for i in n:
		await process_frame


func run() -> void:
	for a in OS.get_cmdline_user_args():
		var i := a.find("=")
		_a[a.substr(0, i)] = a.substr(i + 1)
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	save.data["quality"] = load("res://scripts/core/quality.gd").preset(int(_a.get("q", "1")))
	save.data["prefs"]["night"] = _a.get("nuit", "0") == "1"
	save.data["prefs"]["weather"] = "clear"
	var ms := load("res://scripts/main.gd")
	ms.skip_menu = true
	ms.no_save = true
	ms.arena_kind = int(_a.get("arene", "0"))
	ms.opponents = 2
	# Rien à dessiner hors des captures (--fixed-fps 60 demandé avec out).
	RenderingServer.render_loop_enabled = false
	var types: Dictionary = load("res://scripts/data/vehicle_types.gd").TYPES
	var ids: Array = types.keys() if _a.get("id", "ht") == "tous" else Array(String(_a.get("id", "ht")).split(","))
	var web: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(_a["web"])) if _a.has("web") else {}
	for id: String in ids:
		await _one(ms, id, web.get(id, []))
	print("MIROIRS OK" if _bad == 0 else "MIROIRS ECHEC %d" % _bad)
	quit(0 if _bad == 0 else 1)


func _one(ms: Object, id: String, web: Array) -> void:
	ms.player_car = id
	change_scene_to_file("res://scenes/main.tscn")
	await scene_changed
	seed(4242)
	var m: Node = current_scene
	while m.state != 2:                  # départ donné : la préparation sous l'écran de chargement est finie
		await physics_frame
	var car: Node3D = m.player
	var cam: Camera3D = m.cam
	cam.mode = 3
	await _wait(4)
	if car.cockpit == null:
		_ko(id, "habitacle absent")
		return
	var mi: Node = car.cockpit.mirrors
	var parts: Array = car.damage._parts.filter(func(p: Dictionary) -> bool: return String(p["key"]).to_lower() in ["mirl", "mirr"])
	if mi.list.size() != 1 + parts.size():
		_ko(id, "%d miroirs au lieu de %d" % [mi.list.size(), 1 + parts.size()])
	# Une voiture arrêtée à 9 m derrière.
	for o: Node in m.cars:
		if o != car:
			o.global_position = car.global_position - car.global_basis.z * 9.0 + Vector3.UP * 0.1
			o.global_basis = car.global_basis
			break
	mi.warm(true)
	await _wait(8)
	if _a.has("out"):
		# Rendu logiciel lent : les quatre dernières images seulement (--fixed-fps 60 demandé).
		mi.set_shown(true)
		RenderingServer.render_loop_enabled = true
		await _wait(4)
	var back := -car.global_basis.z
	var desc := []
	for k in mi.list.size():
		var u: Dictionary = mi.list[k]
		var c3: Camera3D = u["cam"]
		if not u["ok"]:
			_ko(id, "miroir %d jamais dessiné" % k)
		if (-c3.global_basis.z).dot(back) < 0.9:
			_ko(id, "miroir %d ne regarde pas derrière" % k)
		desc.append("[%d %s fov %.1f]" % [int(u["s"]), u["vp"].size, c3.fov])
	for w: Dictionary in web:
		var hit: Array = mi.list.filter(func(u: Dictionary) -> bool: return int(u["s"]) == int(w["s"]))
		if hit.is_empty():
			_ko(id, "miroir web %d absent" % int(w["s"]))
			continue
		var u: Dictionary = hit[0]
		var c := Vector3(w["C"][0], w["C"][1], w["C"][2])
		var n := Vector3(w["n"][0], w["n"][1], w["n"][2])
		if c.distance_to(u["c"]) > 0.005 or rad_to_deg(n.angle_to(u["n"])) > 1.0 or absf(u["cam"].fov / float(w["fov"]) - 1.0) > 0.02:
			_ko(id, "écart avec le web, côté %d : %s %s %.2f / %s %s %.2f" % [int(w["s"]), u["c"], u["n"], u["cam"].fov, c, n, w["fov"]])
	if web.size() > 0 and web.size() != mi.list.size():
		_ko(id, "nombre de miroirs : web %d" % web.size())
	if _a.has("out") and DisplayServer.get_name() != "headless":
		await RenderingServer.frame_post_draw
		# Coût : dessins et milliers de triangles (vue + ombres) de la vue directe, puis de chaque miroir.
		var cost := []
		for v: Viewport in [root] + mi.list.map(func(u: Dictionary) -> Viewport: return u["vp"]):
			var t := []
			for ty in [Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_TYPE_SHADOW]:
				t.append("%d/%d" % [v.get_render_info(ty, Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME), v.get_render_info(ty, Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME) / 1000])
			cost.append(" + ".join(t))
		print(id, " dessins/k triangles [", "] [".join(cost), "]")
		root.get_texture().get_image().save_jpg("%s/%s.jpg" % [_a["out"], id], 0.93)
		var h := 0
		for u: Dictionary in mi.list:
			h += u["vp"].size.y + 4
		var im := Image.create(520, h, false, Image.FORMAT_RGBA8)
		h = 0
		for u: Dictionary in mi.list:
			var x: Image = u["vp"].get_texture().get_image()
			x.convert(Image.FORMAT_RGBA8)
			x.flip_x()
			im.blit_rect(x, Rect2i(Vector2i.ZERO, x.get_size()), Vector2i(0, h))
			h += x.get_height() + 4
		im.save_png("%s/%s_m.png" % [_a["out"], id])
		RenderingServer.render_loop_enabled = false
	# Un seul miroir refait par image, chacun à son tour.
	for u: Dictionary in mi.list:
		u["vp"].render_target_update_mode = SubViewport.UPDATE_DISABLED
	for i in 12:
		mi._process(0.0)
		var n := 0
		for u: Dictionary in mi.list:
			if u["vp"].render_target_update_mode == SubViewport.UPDATE_ONCE:
				n += 1
			u["vp"].render_target_update_mode = SubViewport.UPDATE_DISABLED
		if n != 1:
			_ko(id, "%d miroirs dans la même image" % n)
			break
	# Rétroviseur plié puis arraché.
	if not parts.is_empty():
		var u: Dictionary = mi.list[1]
		var b0: Basis = u["cam"].global_basis
		var me: Node3D = u["me"]
		var part: Dictionary = parts[0]
		car.damage._bend_part(part)
		await _wait(8)
		if rad_to_deg(b0.get_rotation_quaternion().angle_to(u["cam"].global_basis.get_rotation_quaternion())) < 5.0:
			_ko(id, "le miroir ne plie pas")
		if not me.visible:
			_ko(id, "le miroir plié a disparu")
		car.damage._drop_part(part)
		await _wait(6)
		if is_instance_valid(me) and me.is_visible_in_tree():
			_ko(id, "miroir encore là après la chute")
	mi.warm(false)
	cam.mode = 0
	await _wait(3)
	if mi.is_processing():
		_ko(id, "miroirs encore calculés hors de la vue cockpit")
	print(id, " ", " ".join(desc))
