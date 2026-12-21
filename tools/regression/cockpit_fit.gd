extends SceneTree
## Contrôle géométrique de l'ouverture du pare-brise des 30 modèles.
## godot --headless --path . --script tools/regression/cockpit_fit.gd

func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	var ck := load("res://scripts/vehicle/car_cockpit.gd")
	var vt := load("res://scripts/data/vehicle_types.gd")
	for q in [2, 3]:
		save.data["quality"] = load("res://scripts/core/quality.gd").preset(q)
		for id in vt.TYPES:
			var start := Time.get_ticks_msec()
			var w: Dictionary = ck._window(id)
			var f: Dictionary = ck._fit(id)
			var e: Vector3 = f["eye"]
			assert(e.is_finite())
			if w.is_empty():
				# Le modèle dont le vitrage est réellement séparé conserve la méthode d'origine.
				assert(id == "wg")
				assert(e == ck.eye(id, false))
			else:
				assert(w.has("opening"))
				assert(w["texture"].get_size() == Vector2(256, 256))
				assert(f["y1"] > f["y0"] and e.y > f["y0"] and e.y < f["y1"])
				assert(e.z <= float(f["zt"]) - 0.29)
				# La correction de vue ne change pas la limite historique utilisée par les dégâts.
				assert(ck.eye(id, false).is_finite())
			print("FIT ", q, " ", id, " ", "NATIVE" if w.is_empty() else "OPEN", " ms=", Time.get_ticks_msec() - start)
	print("COCKPIT FIT OK")
	quit()
