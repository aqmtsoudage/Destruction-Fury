extends SceneTree
## La zone de contact suit la tôle enfoncée : chocs répétés de face contre une voiture puis contre le mur.
## godot --headless --path . --fixed-fps 60 --script tools/regression/crush_box.gd -- 0 ht,cy,jp
## 0 = Low (3 = xHigh), puis les véhicules. « vide » = distance entre les tôles visibles au moment du contact (m).

func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	var q := int(args[0]) if args.size() > 0 else 0
	var ids: PackedStringArray = (args[1] if args.size() > 1 else "ht,cy,jp").split(",")
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	save.data["quality"] = load("res://scripts/core/quality.gd").preset(q)
	var main := load("res://scripts/main.gd")
	main.no_save = true
	main.skip_menu = true
	main.player_car = ids[0]
	main.game_mode = "classic"
	main.arena_kind = 0
	change_scene_to_file("res://scenes/main.tscn")
	await scene_changed
	seed(4242)
	var m = current_scene
	while m.state != 2:
		await physics_frame
	var ok := true
	for id in ids:
		for wall in [false, true]:
			var old: Array = m.cars.duplicate()
			m.cars.clear()
			var p = _car(m, id)
			var o = _car(m, "ht")
			_put(m, o, -12.0, 0.0, 0.0)          # contre le mur, elle attend au loin (à une seule voiture, la partie finit)
			m.player = p
			await process_frame
			for c in old:
				c.queue_free()
			var gaps: Array[float] = []
			var dmg: Array[float] = []
			var zw := 0.0
			while m.arena.psdf(0.0, zw) < 0.0:
				zw += 0.01
			for k in 5:
				var hp: float = p.dmg_tot + (0.0 if wall else o.dmg_tot)
				if wall:
					_put(m, p, zw - 9.0, 0.0, 12.0)
				else:
					_put(m, p, -4.6, 0.0, 9.0)
					_put(m, o, 4.6, PI, 9.0)
				var best := 1e9
				for i in 75:
					await physics_frame
					p.hp = 100.0
					var d: float
					if wall:
						d = zw - p.global_position.z - _nose(p)
					else:
						o.hp = 100.0
						d = p.global_position.distance_to(o.global_position) - _nose(p) - _nose(o)
					best = minf(best, d)
				gaps.append(snappedf(best, 0.01))
				dmg.append(snappedf(p.dmg_tot + (0.0 if wall else o.dmg_tot) - hp, 0.1))
			print(id, " ", "mur" if wall else "face", " vide ", gaps, " dégâts ", dmg, " zones ", p.zd, " z ", snappedf(p.global_position.z, 0.1))
			# Après deux chocs la tôle est tassée : le contact doit se faire sur elle, pas devant.
			for g in gaps.slice(2):
				ok = ok and g < 0.25
	print("CRUSH BOX ", "OK" if ok else "ECHEC")
	unload_current_scene()
	await process_frame
	await process_frame
	quit(0 if ok else 1)


func _car(m, id: String):
	var c = load("res://scripts/vehicle/car.gd").new()
	c.setup(id, m.arena, Color(0.17, 0.37, 0.68), "classic")
	m.add_child(c)
	m.cars.append(c)
	return c


## 20 cm au-dessus du sol : plus bas, le nez d'un camion un peu tassé touchait la pente du mur et bloquait la voiture sur place.
func _put(m, c, z: float, h: float, v: float) -> void:
	var b := Basis(Vector3.UP, h)
	c.global_transform = Transform3D(b, Vector3(0.0, m.arena.height_at(0.0, z) + 0.2, z))
	c.linear_velocity = b.z * v
	c.angular_velocity = Vector3.ZERO
	c.reset_physics_interpolation()


## Nez visible : tôle tassée, ou roues avant si elle a reculé derrière elles.
func _nose(c) -> float:
	var hl: float = c.damage._crush_g.w
	return maxf(hl - c.damage.nose(1.0), c.a + c.wr)
