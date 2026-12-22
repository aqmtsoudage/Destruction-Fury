extends SceneTree
## Vérifier le montage Fury (et les accessoires de capot du garage), sur les 30 modèles.
## godot --headless --path . --script tools/regression/fury_kits.gd -- 2
## Remplacer 2 par 3 pour xHigh ; ajouter un identifiant pour isoler un modèle.

var failures := 0


func _initialize() -> void:
	run.call_deferred()


func check(ok: bool, label: String) -> void:
	if not ok:
		failures += 1
		push_error(label)


func kit_parts(car, threshold: float) -> Array:
	return car.damage._parts.filter(func(p: Dictionary) -> bool:
		return p["key"] == "kit" and p["th"] == threshold)


func run() -> void:
	var args := OS.get_cmdline_user_args()
	var q := int(args[0])
	var save := load("res://scripts/core/save_game.gd")
	var vt := load("res://scripts/data/vehicle_types.gd")
	var car_script := load("res://scripts/vehicle/car.gd")
	var mode_kit := load("res://scripts/vehicle/mode_kit.gd")
	var shop_kit := load("res://scripts/vehicle/shop_kit.gd")
	save.load_game()
	save.data["quality"] = load("res://scripts/core/quality.gd").preset(q)
	load("res://scripts/arena/weather.gd").night = false
	for malformed: Variant in [null, [], [null, 3.45], [1.0, null], [1.0], [1.0, 2.0, 3.0], ["1", 2], [NAN, 2], [1, INF], "capot"]:
		check(vt.hood_anchor({"hood": malformed}).is_empty(), "Ancrage malformé accepté")
	check(vt.hood_anchor({}).is_empty(), "Ancrage absent accepté")
	check(vt.hood_anchor({"hood": [1, 2.0]}) == [1, 2.0], "Ancrage numérique refusé")
	var ids: Array = vt.TYPES.keys() if args.size() == 1 else [args[1]]
	var blowers := 0
	var count := 0
	for id: String in ids:
		seed(4242)
		var car = car_script.new()
		car.setup(id, null, Color.WHITE, "fury")
		var hood: Variant = vt.meta(id).get("hood")
		var has_hood: bool = hood is Array and hood.size() == 2 and hood[0] != null and hood[1] != null
		var d: Dictionary = mode_kit._cache.get("fury_" + id, {})
		var complete := true
		for key in ["ram", "plate_l", "plate_r", "frame", "extras"]:
			var mesh := d.get(key) as Mesh
			complete = complete and mesh != null and mesh.get_surface_count() > 0 and mesh.get_aabb().size.is_finite()
		check(complete, id + " : kit incomplet")
		if complete:
			# Vue cockpit : même cadre sans la grille du pare-brise (Car.set_interior_visible).
			check(d["frame_ck"].get_faces().size() > 0 and d["frame_ck"].get_faces().size() < d["frame"].get_faces().size(), id + " : grille du pare-brise")
		check(car.ram and kit_parts(car, 88.0).size() == 1, id + " : bélier absent")
		check(kit_parts(car, 34.0).size() == 2, id + " : blindage absent")
		check(car.flame_pipes.size() == 2, id + " : échappements absents")
		for pipe: Array in car.flame_pipes:
			check(pipe[0].is_finite() and pipe[1].is_finite() and is_equal_approx(pipe[1].length(), 1.0), id + " : sortie invalide")
		check(d.has("blower") == has_hood and kit_parts(car, 48.0).size() == int(has_hood), id + " : compresseur incorrect")
		if has_hood and d.has("blower_pos"):
			blowers += 1
			check(d["blower_pos"] == Vector3(0.0, float(hood[0]) - 0.04, float(hood[1])), id + " : ancrage modifié")
		if complete and kit_parts(car, 88.0).size() == 1:
			var ram: MeshInstance3D = kit_parts(car, 88.0)[0]["m"]
			var collision := false
			for c in car.get_children():
				if c is CollisionShape3D and c.shape is BoxShape3D:
					collision = collision or (c.position == ram.position + Vector3(0, 0, 0.02) and c.shape.size == d["ram_box"])
			check(collision, id + " : collision du bélier absente")
			check(mode_kit._meshes(id, car)["ram"] == d["ram"], id + " : cache non réutilisé")
		# Le crâne conserve le repli existant sur le toit lorsque le capot n'est pas mesuré.
		shop_kit.build(car, ["skull"], {})
		var skull := kit_parts(car, 30.0)
		var roof: Array = vt.meta(id)["roof"]
		var expected := Vector3(0.0, float(roof[0]), float(roof[1]) + 0.6)
		if has_hood:
			expected = Vector3(0.0, float(hood[0]), float(vt.meta(id)["fz"]) - 0.42)
		check(not skull.is_empty() and skull.back()["p0"] == expected, id + " : crâne incorrect")
		check(car.hp == 100.0 and car.mass == float(vt.TYPES[id]["mass"]), id + " : valeurs de départ incorrectes")
		car.free()
		# Prise d'air : même donnée de capot, sur le mode Nawak.
		var nawak = car_script.new()
		nawak.setup(id, null, Color.WHITE, "nawak")
		shop_kit.build(nawak, ["scoop"], {})
		check(kit_parts(nawak, 20.0).size() == 1, id + " : yeux Nawak absents")
		check(kit_parts(nawak, 40.0).size() == int(has_hood), id + " : prise d'air incorrecte")
		nawak.free()
		count += 1
		print("KIT ", q, " ", id, " blower=", has_hood)
		await process_frame
	print("FURY KITS ", "OK" if failures == 0 else "FAIL", " q=", q, " models=", count, " blowers=", blowers, " failures=", failures)
	quit(0 if failures == 0 else 1)
