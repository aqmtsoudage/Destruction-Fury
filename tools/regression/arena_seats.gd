extends SceneTree
## Vérifier les tribunes dans toutes les arènes et aux deux extrêmes de qualité.
## godot --headless --path . --script tools/regression/arena_seats.gd

func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	var quality := load("res://scripts/core/quality.gd")
	var arena_script := load("res://scripts/arena/arena.gd")
	for q in [0, 3]:
		save.data["quality"] = quality.preset(q)
		for kind in arena_script.KINDS:
			var a = arena_script.new()
			a.setup(kind)
			root.add_child(a)
			var seats := a.decor.get_node_or_null("Sieges") as MultiMeshInstance3D
			if kind == arena_script.CITY or kind == arena_script.MAIS:
				assert(seats == null)
			else:
				assert(seats != null and seats.multimesh.instance_count > 0)
			print("SEATS ", q, " ", arena_script.TITLES[kind], " ", seats.multimesh.instance_count if seats else 0)
			a.free()
			await process_frame
	print("ARENA SEATS OK")
	quit()
