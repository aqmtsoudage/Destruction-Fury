extends SceneTree
## Régression des références audio après une revanche.
## godot --headless --path . --fixed-fps 60 --script tools/regression/replay_audio.gd -- 2
## Remplacer 2 (High) par 3 (xHigh).

func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	save.data["quality"] = load("res://scripts/core/quality.gd").preset(int(OS.get_cmdline_user_args()[0]))
	var main := load("res://scripts/main.gd")
	main.skip_menu = true
	main.no_save = true
	main.game_mode = "nawak"
	main.arena_kind = 0
	main.player_car = "cy"
	change_scene_to_file("res://scenes/main.tscn")
	await scene_changed
	var snd := root.get_node("Sound")
	for k in 3:
		var m = current_scene
		while m.state != 2:
			await physics_frame
		assert(snd.focus == m.player)
		m.player.item = "fl"
		m.nawak.use_item(m.player)
		for j in 60:
			await physics_frame
		assert(m.player.fl_t > 0.0 and not snd._follow.is_empty())
		print("REPLAY ", k, " cars=", m.cars.size(), " follow=", snd._follow.size())
		if k < 2:
			m._replay()
			await scene_changed
			assert(snd._follow.is_empty())
			print("FOLLOW RESET")
	unload_current_scene()
	await process_frame
	await process_frame
	assert(snd._follow.is_empty() and snd.cars.is_empty())
	print("REPLAY AUDIO OK")
	quit()
