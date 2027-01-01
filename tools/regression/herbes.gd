extends SceneTree
## Banque d'herbes et semoir, Godot (guides/herbes.md). Pendant web : herbes_web.js, mêmes épreuves, mêmes caméras.
## Usage (affichage virtuel, rendu logiciel) ; semis écrits d'abord :
##   python3 tools/herbes_plan.py --banc <dossier> [--controle]
##   xvfb-run -a godot --rendering-method gl_compatibility --fixed-fps 60 --path . --script tools/regression/herbes.gd -- \
##     <places|vues|passe> <arène> <qualité 0-3> <préfixe> <dossier> [largeur]
## places : écrit <préfixe>_godot_<arène>.json, à comparer avec herbes_compare.py. vues : VUES='{"nom":[x,haut,z,X,haut,Z]}'.
## passe : une voiture traverse les nappes, puis nouveau match ; AVANT et APRES : plants couchés ; image <préfixe>_passe.png.


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var a := OS.get_cmdline_user_args()
	var mode := a[0]
	var k := int(a[1])
	var pre := a[3]
	var w := int(a[5]) if a.size() > 5 else 640
	root.size = Vector2i(w, w * 9 / 16)
	var herbes: GDScript = load("res://scripts/arena/herbes.gd")
	herbes.dossier = a[4]
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	save.data["quality"] = load("res://scripts/core/quality.gd").preset(int(a[2]))
	save.data["prefs"]["night"] = false
	save.data["prefs"]["weather"] = "clear"
	var main := load("res://scripts/main.gd")
	main.no_save = true
	main.skip_menu = true
	main.player_car = "x4" if k in [9, 10] else "g1"
	main.game_mode = "classic"
	main.arena_kind = k
	main.opponents = 3
	RenderingServer.render_loop_enabled = false
	change_scene_to_file("res://scenes/main.tscn")
	await scene_changed
	seed(4242)
	var m = current_scene
	var att := 0
	while m.state != 2 and att < 3600:
		await physics_frame
		att += 1
	var h = m.arena.herbes
	if m.state != 2 or h == null:
		print("ECHEC : partie ou semis absent (%s)" % herbes.chemin(k))
		quit(1)
		return
	print("SEMIS arene=%d plants %d refus %s lots %d caches %d" % [k, h.plants.size(), h.refus, h._lots.size(), _nb(h, "cache")])
	if mode == "places":
		var l := []
		for q in h.plants:
			l.append([roundi(q.p.x * 100.0), roundi(q.p.z * 100.0), q.t, q.v, snappedf(q.s, 0.001), snappedf(q.p.y, 0.01)])
		var f := FileAccess.open("%s_godot_%d.json" % [pre, k], FileAccess.WRITE)
		f.store_string(JSON.stringify({"refus": h.refus, "P": l}))
		f.close()
		quit()
		return
	var i := 0
	for c in m.cars:
		c.hold = true
		_put(m, c, Vector2(-60.0 + 17.0 * i, -36.0), 0.0, 0.0)
		i += 1
	var cam := Camera3D.new()
	m.add_child(cam)
	cam.fov = 60.0
	cam.far = 1500.0
	if mode == "vues":
		h.match_neuf([] as Array[Vector3])      # aucune clairière de départ dans les nappes
		var v: Dictionary = JSON.parse_string(OS.get_environment("VUES"))
		for n: String in v:
			await _shoot(m, cam, v[n], "%s_%s.png" % [pre, n])
	if mode == "passe":
		print("AVANT %d" % _nb(h, "couche"))
		m.player.hold = false
		for s in 180:
			_put(m, m.player, Vector2(-24.0 + s * 8.0 / 30.0, 22.0), PI * 0.5, 8.0)
			await physics_frame
		m.player.hold = true
		print("APRES %d" % _nb(h, "couche"))
		_put(m, m.player, Vector2(-5.0, 22.0), PI * 0.5, 0.0)
		await _shoot(m, cam, [-20.0, 2.6, 29.0, -11.0, 0.3, 21.5], pre + "_passe.png")
		m.arena.clear_marks()
		h.match_neuf(m.arena.starts(4, false, 7))
		print("MATCH SUIVANT %d" % _nb(h, "couche"))
	quit()


func _nb(h: Node, k: String) -> int:
	return h.plants.filter(func(q: Object) -> bool: return q.get(k)).size()


func _put(m: Node, c: Node, p: Vector2, cap: float, v: float) -> void:
	c.global_transform = Transform3D(Basis(Vector3.UP, cap), Vector3(p.x, m.arena.height_at(p.x, p.y) + 0.15, p.y))
	c.linear_velocity = Vector3(sin(cap), 0.0, cos(cap)) * v
	c.angular_velocity = Vector3.ZERO
	c.reset_physics_interpolation()


func _shoot(m: Node, cam: Camera3D, c: Array, chemin: String) -> void:
	cam.global_position = Vector3(c[0], m.arena.height_at(c[0], c[2]) + c[1], c[2])
	cam.look_at(Vector3(c[3], m.arena.height_at(c[3], c[5]) + c[4], c[5]), Vector3.UP)
	for n in m.get_children():
		if n is CanvasLayer:
			n.visible = false
	cam.make_current()
	RenderingServer.render_loop_enabled = true
	for i in 5:
		await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(chemin)
	print("CAPTURE %s appels %d primitives %d" % [chemin.get_file(), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)])
	RenderingServer.render_loop_enabled = false
