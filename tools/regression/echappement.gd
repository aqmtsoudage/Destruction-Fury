extends SceneTree
## Rien ne sort des pots d'échappement : douze voitures à l'arrêt, plein gaz, 10 s d'effets, Classique et Fury : aucune fumée ni flamme.
## godot --headless --path . --script tools/regression/echappement.gd
## Témoin : le compteur de bouffées doit bouger quand on en émet une. Une minute. Code de sortie 1 au premier écart.


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var bad := 0
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	save.data["quality"] = load("res://scripts/core/quality.gd").preset(0)
	save.data["quality"]["pt"] = 100
	save.data["quality"]["fm"] = 100
	var main := load("res://scripts/main.gd")
	main.no_save = true
	main.skip_menu = true
	main.arena_kind = 0
	main.opponents = 11
	for mode: String in ["classic", "fury"]:
		main.game_mode = mode
		change_scene_to_file("res://scenes/main.tscn")
		await scene_changed
		var m = current_scene
		while m.player == null or m._warming:
			await physics_frame
		m.process_mode = Node.PROCESS_MODE_DISABLED
		var fx = load("res://scripts/fx/fx.gd").inst
		for c in m.cars:
			c.linear_velocity = Vector3.ZERO
			c.spin = 0.0
			var at := [fx.smoke._i, fx.fire._i]
			for i in 600:
				c.engine_load = 1.0
				c.shift_t = 0.1 if i % 60 < 8 else 0.0
				c.particles._physics_process(1.0 / 60.0)
				c._mode_fx(1.0 / 60.0)
			if at != [fx.smoke._i, fx.fire._i]:
				bad += 1
				print("ECART ", c.type_id, " ", mode, " : fumée ou flamme à l'échappement")
		var before: int = fx.smoke._i
		fx.smoke.emit(Vector3.UP, Vector3.UP, 1.0, 0.3, 1.0, Color.WHITE, 0.0)
		if fx.smoke._i == before:
			bad += 1
			print("ECART témoin : bouffée non comptée")
	print("ECHAPPEMENT %s : %d écart(s)" % ["ECHEC" if bad else "OK", bad])
	quit(1 if bad else 0)
