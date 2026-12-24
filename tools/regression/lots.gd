extends Node3D
## Pièces de voiture réunies (scripts/vehicle/car_lot.gd) : à chaque stade de dégâts, la même image avec et sans lots,
## comparée point par point (pendant de lots_web.js).
## godot --path . --rendering-method gl_compatibility --rendering-driver opengl3 [ou --rendering-method mobile] res://tools/regression/lots.tscn --
##   [ids=ht,tr|all] [q=0..3] [mode=classic|fury|nawak] [vues=2] [seuil=24] [max=3] [size=480x300] [out=/dossier] [nuit=0] [neige=0 à 1 : neige sur la tôle peinte]
##   [neuve=1 : voiture neuve seulement, feux au repos puis vifs] [liste=1 : ce que la voiture dessine encore elle-même] [diag=1 : pièces du lot]
## Une ligne par véhicule et par stade : dessins de la voiture sans → avec lots, puis par vue « points au-dessus du seuil /
## écart maximal ». Au-delà de « max » points : écart, images écrites si out est donné. Code de sortie 1 s'il y en a un.
## La version de loin est coupée (seuil de détail 0) : seul le regroupement est comparé.

var A := {}
var _cam: Camera3D
var _bad := 0
var _n := 0


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.split("=")
		if kv.size() == 2:
			A[kv[0]] = kv[1]
	SaveGame.load_game()
	SaveGame.data["quality"] = Quality.preset(int(A.get("q", "1")))
	Main.no_save = true
	Weather.night = A.get("nuit", "0") == "1"
	var w: PackedStringArray = String(A.get("size", "480x300")).split("x")
	get_window().size = Vector2i(int(w[0]), int(w[1]))
	get_viewport().mesh_lod_threshold = 0.0
	_world()
	RenderingServer.global_shader_parameter_set("df_car_snow", float(A.get("neige", "0")))
	print("LOTS q=", Quality.level(), " mode=", A.get("mode", "classic"), " rendu=", RenderingServer.get_current_rendering_method())
	var ids: Array = VehicleTypes.TYPES.keys() if A.get("ids", "ht") == "all" else Array(String(A.get("ids", "ht")).split(","))
	for id: String in ids:
		await _essai(id)
	print("LOTS ", "OK" if _bad == 0 else "ECART", " : ", _n, " stades, ", _bad, " avec écart")
	get_tree().quit(0 if _bad == 0 else 1)


func _world() -> void:
	var cube := Backdrop.sky_env_cube("night" if Weather.night else "clear", 256)
	Reflections.env_tex = cube
	CarMats.refresh_env()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.45, 0.5, 0.55)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.75, 0.8, 0.9)
	env.ambient_light_energy = 0.5
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	var sun := DirectionalLight3D.new()
	sun.light_energy = 1.6
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 40.0
	add_child(sun)
	sun.look_at_from_position(Vector3(-53.0, 73.0, -36.0), Vector3.ZERO)
	RenderingServer.directional_shadow_atlas_set_size(2048, true)
	var ground := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(60.0, 60.0)
	ground.mesh = pm
	var gm := StandardMaterial3D.new()
	gm.albedo_color = Color(0.5, 0.48, 0.45)
	ground.material_override = gm
	add_child(ground)
	_cam = Camera3D.new()
	_cam.fov = 50.0
	_cam.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(_cam)


func _image() -> Array:
	for i in 2:
		await RenderingServer.frame_post_draw
	return [get_viewport().get_texture().get_image(), int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))]


func _essai(id: String) -> void:
	seed(4242)
	var mode: String = A.get("mode", "classic")
	var arena := Arena.new()
	arena.setup(0)
	var fx := Fx.new(arena)
	add_child(fx)
	var car := Car.new()
	var liv := {"base": 0xc03020, "t": 1, "c2": 0xf3ead8, "c3": 0x22344d}
	car.setup(id, arena, Shop.color(liv["base"]), mode)
	Livery.apply(car, liv, 7)
	if mode == "fury":
		ShopKit.build(car, (Shop.ITEMS["fury"] as Array).map(func(i: Variant) -> String: return i["id"] if i is Dictionary else i[0]), liv)
	car.hold = true
	car.freeze = true
	add_child(car)
	car.global_position = Vector3.ZERO
	car.reset_physics_interpolation()
	CarLot.attach(car)
	if car.lot == null:
		print(id, " PAS DE LOT")
		_bad += 1
	else:
		await _pas(4)
		if A.has("diag"):
			for p in car.lot._p:
				print("  ", p.slot, " ", p.mi.name if is_instance_valid(p.mi) else "DETRUITE", " ", p.mat.shader.resource_path.get_file() if p.mat is ShaderMaterial else "std", " on=", p.on, " ombre=", p.cast, " ", CarLot._look(p.mat) if p.kind == CarLot.PART else [])
		await _compare(id, car, "neuve")
		# Feux stop, gyrophares : la même matière change d'éclat en cours de partie.
		var lum := {}
		for mi: MeshInstance3D in car.model.find_children("*", "MeshInstance3D", true, false):
			var m := mi.material_override as StandardMaterial3D
			if m and m.emission_enabled:
				lum[m] = m.emission_energy_multiplier
		for m: StandardMaterial3D in lum:
			m.emission_energy_multiplier = lum[m] + 3.2
		await _compare(id, car, "feux")
		for m: StandardMaterial3D in lum:
			m.emission_energy_multiplier = lum[m]
		if not A.has("neuve"):
			await _abime(id, car)
	car.queue_free()
	fx.queue_free()
	Fx.inst = null
	await get_tree().process_frame
	arena.free()


## Sous le choc, abîmée, puis épave.
func _abime(id: String, car: Car) -> void:
	var hl: float = car._hl
	var y := float(VehicleTypes.TYPES[id]["ride"]) + float(VehicleTypes.TYPES[id]["H"]) * 0.6
	_choc(car, Vector3(0.35, y, hl), Vector3(0, 0, -1), 0, 14.0)
	await _pas(3)
	await _compare(id, car, "choc")          # pièces encore en mouvement
	for k in 3:
		_choc(car, Vector3(-0.4, y, hl), Vector3(0, 0, -1), 0, 22.0)
		_choc(car, Vector3(-car.wx, y, 0.5), Vector3(1, 0, 0), 3, 20.0)
		_choc(car, Vector3(0.3, y, -hl), Vector3(0, 0, 1), 1, 18.0)
		await _pas(6)
	await _pas(30)
	await _compare(id, car, "abîmée")
	for k in 4:
		_choc(car, Vector3(car.wx, y, -0.4), Vector3(-1, 0, 0), 2, 24.0)
		_choc(car, Vector3(0.0, y, hl), Vector3(0, 0, -1), 0, 26.0)
		_choc(car, Vector3(0.0, y, -hl), Vector3(0, 0, 1), 1, 26.0)
		await _pas(6)
	car.tire(1, 1)
	car.tire(2, 2)
	car.lose_wheel(0)
	await _pas(120)
	await _compare(id, car, "épave")


func _choc(car: Car, p: Vector3, n: Vector3, zone: int, d: float) -> void:
	car.zd[zone] = minf(100.0, car.zd[zone] + d)
	car.damage.on_hurt(p, n, d, zone, 0.5, null, 9.0)


func _pas(n: int) -> void:
	for i in n:
		Car.sim_t += 1.0 / 60.0
		await get_tree().physics_frame


func _compare(id: String, car: Car, stade: String) -> void:
	_n += 1
	get_tree().paused = true
	# Débris et particules : hors comparaison (ils n'appartiennent plus à la voiture).
	Fx.inst.visible = false
	var l: float = VehicleTypes.TYPES[id]["L"]
	var line := "%s %s " % [id, stade]
	var bad := false
	# Les derniers réglages de dégâts, qui attendent l'image suivante, partent maintenant ; un tour de chaque dessin avant de mesurer.
	car.damage._push()
	for k in 2:
		car.lot.solo = k == 0
		car.lot._process(0.0)
		if k == 1:
			car.lot.refresh()
		await _image()
	for v in int(A.get("vues", "2")):
		var a: float = [0.7, 3.8, 2.2, 5.4][v]
		var d := l * 0.8 + 1.8
		_cam.look_at_from_position(Vector3(sin(a) * d, 1.9, cos(a) * d), Vector3(0.0, 0.7, 0.0))
		var im := []
		for k in 2:
			car.lot.solo = k == 0
			car.lot._process(0.0)
			if k == 1:
				car.lot.refresh()
			im.append(await _image())
		if v == 0:
			line += "%d→%d" % [im[0][1], im[1][1]]
		var r := _diff(im[0][0], im[1][0])
		line += "  %d/%d" % [r[0], r[1]]
		if r[0] > int(A.get("max", "3")):
			bad = true
			if A.has("out"):
				DirAccess.make_dir_recursive_absolute(A["out"])
				for k in 2:
					(im[k][0] as Image).save_png("%s/%s_%s_%d_%s.png" % [A["out"], id, stade, v, "sans" if k == 0 else "avec"])
	print(line, "  ECART" if bad else "")
	if A.has("liste"):
		_liste(car)
	_bad += int(bad)
	Fx.inst.visible = true
	get_tree().paused = false


## Ce que la voiture dessine encore elle-même avec les lots, par matière.
func _liste(car: Car) -> void:
	var hid := {}
	for p in car.lot._p:
		if p.masked and is_instance_valid(p.mi):
			hid[p.mi] = true
	for l: Array in car.lot._wm:
		for e: Array in l:
			if e[2]:
				hid[e[1]] = true
	var by := {}
	for g: GeometryInstance3D in car.find_children("*", "GeometryInstance3D", true, false):
		if hid.has(g) or not g.is_visible_in_tree():
			continue
		var m: Material = g.material_override
		var k: String = g.get_class() if not g is MeshInstance3D else m.shader.resource_path.get_file() if m is ShaderMaterial else "std"
		k += " (ombre)" if g.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF else ""
		if not by.has(k):
			by[k] = []
		(by[k] as Array).append("%s/%s" % [g.get_parent().name, g.name])
	for k: String in by:
		print("    ", k, " ", (by[k] as Array).size(), " ", ", ".join(by[k]).left(400))


func _diff(a: Image, b: Image) -> Array:
	a.convert(Image.FORMAT_RGB8)
	b.convert(Image.FORMAT_RGB8)
	var x := a.get_data()
	var y := b.get_data()
	if x == y:
		return [0, 0]
	var lim := int(A.get("seuil", "24"))
	var n := 0
	var mx := 0
	for i in range(0, x.size(), 3):
		var e := maxi(absi(x[i] - y[i]), maxi(absi(x[i + 1] - y[i + 1]), absi(x[i + 2] - y[i + 2])))
		mx = maxi(mx, e)
		n += int(e > lim)
	return [n, mx]
