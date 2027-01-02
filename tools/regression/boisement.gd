extends SceneTree
## Banque d'arbres et d'arbustes (guides/boisement.md), Godot. Pendant de boisement_web.js : mêmes places, mêmes caméras, même soleil.
## Usage (affichage virtuel, rendu logiciel) :
##   xvfb-run -a godot --rendering-driver opengl3 --path . --script tools/regression/boisement.gd -- vues <qualités, ex. 0,1,2,3> <préfixe>
##   (rendu du jeu sur PC : --rendering-method mobile à la place de --rendering-driver opengl3)
##   POSES='[[n,[[x,z,cap,échelle,variante,teinte],…],{depot,dq,pied,mousse,teinte}],…]'  VUES='{"nom":[x,y,z,X,Y,Z]}'
##   une vue « …_pres » force le maillage proche, « …_loin » la carte de loin ; SOL=herbe|sable|neige, LARG, CHAMP, SOLEIL='x,y,z'
##   godot --headless --path . --script tools/regression/boisement.gd -- controle [fichier json écrit par boisement_web.js cotes]
##   xvfb-run -a godot --rendering-method mobile --fixed-fps 60 --path . --script tools/regression/boisement.gd -- arene <arène> <qualité> <préfixe>
## arene : dans une vraie partie, POSES posé sur le relief, VUES (hauteurs au-dessus du sol) ; CHOC=1 (marche aussi en --headless) : une voiture
## lancée à 12 m/s sur chaque plante, un tronc l'arrête au bord de l'écorce, un arbuste la laisse passer et plie.
## controle : triangles, tailles et rayons de chaque modèle et de chaque forme contre boisement.json et contre le jeu web, balle arrêtée
## au bord de chaque tronc, arbustes sans collision qui plient, se redressent à moitié et reviennent entiers au match suivant.

const SOLS := {"herbe": Color(0.30, 0.36, 0.17), "sable": Color(0.74, 0.62, 0.46), "neige": Color(0.86, 0.89, 0.94)}

var _ko := 0


func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	if a.size() > 0 and a[0] == "controle":
		_controle(a[1] if a.size() > 1 else "")
	elif a.size() > 0 and a[0] == "arene":
		_arene.call_deferred(int(a[1]), int(a[2]), a[3])
	else:
		_vues((a[1] if a.size() > 1 else "2").split(","), a[2] if a.size() > 2 else "/tmp/boisement")


func _env(n: String, d: String) -> String:
	return OS.get_environment(n) if OS.has_environment(n) else d


func _ok(n: String, v: bool) -> void:
	_ko += 0 if v else 1
	print(("OK    " if v else "ECHEC ") + n)


func _vec(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])


func _vues(qs: PackedStringArray, pre: String) -> void:
	await process_frame
	var banque: GDScript = load("res://scripts/arena/boisement.gd")
	var larg := int(_env("LARG", "960"))
	root.size = Vector2i(larg, larg * 9 / 16)
	root.msaa_3d = Viewport.MSAA_4X
	for qt in qs:
		var monde := Node3D.new()
		root.add_child(monde)
		var env := Environment.new()
		env.background_mode = Environment.BG_COLOR
		env.background_color = Color(0.62, 0.74, 0.88)
		env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
		env.ambient_light_color = Color(0.72, 0.77, 0.84)
		env.ambient_light_energy = 0.5
		env.tonemap_mode = Environment.TONE_MAPPER_ACES
		env.tonemap_white = 14.2611                                # celui du jeu (Weather.TONEMAP_WHITE)
		var we := WorldEnvironment.new()
		we.environment = env
		monde.add_child(we)
		var l := DirectionalLight3D.new()
		l.light_color = Color(1.0, 0.94, 0.85)
		l.light_energy = 1.6
		l.shadow_enabled = true
		l.directional_shadow_max_distance = 120.0
		monde.add_child(l)
		var so := _env("SOLEIL", "-30,34,24").split_floats(",")
		l.look_at_from_position(Vector3(so[0], so[1], so[2]), Vector3.ZERO)
		var g := MeshInstance3D.new()
		var pl := PlaneMesh.new()
		pl.size = Vector2(800, 800)
		var gm := StandardMaterial3D.new()
		gm.albedo_color = SOLS[_env("SOL", "herbe")]
		gm.roughness = 0.95
		g.mesh = pl
		g.material_override = gm
		monde.add_child(g)
		var lots: Array = []
		for p: Array in JSON.parse_string(_env("POSES", "[]")):
			var places: Array = []
			for q: Array in p[1]:
				places.append([q[0], 0.0, q[1]] + q.slice(2))
			var o: Dictionary = (p[2] as Dictionary).duplicate() if p.size() > 2 else {}
			for k: String in ["depot", "teinte"]:
				if o.has(k):
					o[k] = _vec(o[k])
			var b: Node3D = banque.poser(int(p[0]), places, o, int(qt))
			b.souffle(0.3)
			monde.add_child(b)
			lots.append([b, b.portee])
		var cam := Camera3D.new()
		cam.fov = float(_env("CHAMP", "50"))
		cam.far = 700.0
		monde.add_child(cam)
		cam.make_current()
		var vues: Dictionary = JSON.parse_string(_env("VUES", "{}"))
		for v: String in vues:
			var c: Array = vues[v]
			cam.look_at_from_position(_vec(c), _vec(c.slice(3)))
			for b: Array in lots:
				b[0].portee = Vector2(900, 999) if v.ends_with("_pres") else Vector2(0.01, 0.02) if v.ends_with("_loin") else b[1]
				for k in 2:
					b[0]._mats[k].set_shader_parameter("portee", b[0].portee)
			for i in 4:
				await process_frame
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png("%s_q%s_%s.png" % [pre, qt, v])
			print("q", qt, " ", v, " dessins ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), " triangles ",
				RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
		monde.queue_free()
		await process_frame
	quit()


## Forêt des lointains (modèle 11) : une carte par pin, posée sur le sol donné, sans ombre ni collision.
func _foret(banque: GDScript) -> void:
	for v in 3:
		var p := [[100.0, 0.0, 50.0, 0.7, 1.1, v, 1.0]]
		var b: Node3D = banque.poser(11, p, {"sol": func(x: float, _z: float) -> float: return x * 0.1}, 3)
		var nb := 0
		var bon := true
		for m: MultiMeshInstance3D in b.find_children("*", "MultiMeshInstance3D", true, false):
			nb += m.multimesh.instance_count
			bon = bon and m.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var l: Array = banque._lire(11)["e"]["semis"][v]
		var q: Array = banque._semis(banque._lire(11)["e"], p, {"sol": func(x: float, _z: float) -> float: return x * 0.1})
		for i in q.size():                             # tourné comme tout objet de cap 0,7 ; lu à la source : --headless ne garde pas les copies
			var w := Vector3(100, 0, 50) + Basis(Vector3.UP, 0.7) * Vector3(l[i][0], 0, l[i][1]) * 1.1
			bon = bon and absf(q[i][0] - w.x) + absf(q[i][2] - w.z) + absf(q[i][1] - w.x * 0.1) < 0.01
		_ok("forêt de pins, semis %d : %d pins sur le relief, sans ombre" % [v, nb], bon and nb == l.size())
		b.free()
	_ok("forêt de pins : aucune collision", (banque.collision(11, [[0.0, 0.0, 0.0]]) as Node).get_child_count() == 0)


func _controle(web: String) -> void:
	await process_frame
	var banque: GDScript = load("res://scripts/arena/boisement.gd")
	var cotes: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(web)) if web != "" else {}
	_foret(banque)
	for n in range(1, 11):
		var f: Dictionary = banque.fiche(n)
		var g: Dictionary = banque._lire(n)
		var nv: int = (f["hv"] as Array).size()
		var tri := [0, 0, 0, 0]
		var ec := 0.0                                      # plus grand écart de taille avec le jeu web (m)
		for v in nv:
			for k: String in ["n0", "n1", "n2", "n3", "l"]:
				var m: ArrayMesh = g["v%d%s" % [v, k]]
				var t := m.surface_get_array_index_len(0) / 3
				if k != "l":
					tri[int(k.substr(1))] = maxi(tri[int(k.substr(1))], t)
				if cotes.has(str(n)):
					var w: Array = cotes[str(n)]["v%d%s" % [v, k]]
					var bb := m.get_aabb()
					ec = maxf(ec, maxf((bb.position - _vec(w)).abs()[(bb.position - _vec(w)).abs().max_axis_index()], (bb.end - _vec(w.slice(3))).abs()[(bb.end - _vec(w.slice(3))).abs().max_axis_index()]))
					if t != int(w[6]):
						ec = 99.0
		_ok("%s : triangles %s%s" % [f["nom"], tri, ", taille du jeu web à %.4f m près" % ec if cotes.has(str(n)) else ""], tri == (f["tri"] as Array).map(func(x: float) -> int: return int(x)) and ec < 0.002)
		# Une balle de 10 cm lancée vers l'axe du tronc, à 1 m du sol.
		var monde := Node3D.new()
		root.add_child(monde)
		var places: Array = []
		for v in nv:
			places.append([v * 60.0, 0.0, 0.0, 0.4, 1.2, v])
		var b: Node3D = banque.poser(n, places, {}, 0)
		monde.add_child(b)
		monde.add_child(banque.collision(n, places))
		await physics_frame
		await physics_frame
		var sp := monde.get_world_3d().direct_space_state
		for v in nv:
			var q := PhysicsRayQueryParameters3D.create(Vector3(v * 60.0 - 20.0, 1.0, 0.0), Vector3(v * 60.0 + 20.0, 1.0, 0.0))
			var h := sp.intersect_ray(q)
			if f["famille"] == "arbre":
				_ko += 0 if h and absf(v * 60.0 - h["position"].x - float(f["rv"][v]) * 1.2) < 0.01 else 1
			else:
				_ko += 1 if h else 0
		if f["famille"] == "arbre":
			_ok("  arrêt au bord de l'écorce, %d formes" % nv, _ko == 0)
		else:
			b.passer(Vector3(-0.5, 0.5, 0.0), Vector3.RIGHT, Vector3(9, 0, 0), 2.0, 0.9)
			var mx := 0.0
			for i in 240:
				b._process(1.0 / 60.0)
				mx = maxf(mx, b.plis[0].a)
			var ap: float = b.plis[0].a
			var voisin: float = b.plis[1].a
			b.match_neuf()
			_ok("  traversé, plié à %.2f puis redressé à %.2f, voisin intact, entier au match suivant" % [mx, ap], mx > 1.0 and ap > 0.45 and ap < 0.75 and voisin == 0.0 and b.plis[0].a == 0.0 and _ko == 0)
		monde.queue_free()
		await process_frame
	print("TOUT EST BON" if _ko == 0 else "%d échec(s)" % _ko)
	quit(1 if _ko else 0)


func _put(m: Node, c: Node, p: Vector2, cap: float, v: float) -> void:
	c.global_transform = Transform3D(Basis(Vector3.UP, cap), Vector3(p.x, m.arena.height_at(p.x, p.y) + 0.15, p.y))
	c.linear_velocity = Vector3(sin(cap), 0.0, cos(cap)) * v
	c.angular_velocity = Vector3.ZERO
	c.reset_physics_interpolation()


func _arene(k: int, q: int, pre: String) -> void:
	var larg := int(_env("LARG", "960"))
	root.size = Vector2i(larg, larg * 9 / 16)
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	save.data["quality"] = load("res://scripts/core/quality.gd").preset(q)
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
	_ok("partie lancée", m.state == 2)
	var i := 0
	for c in m.cars:
		c.hold = true
		_put(m, c, Vector2(-60.0 + 17.0 * i, -36.0), 0.0, 0.0)
		i += 1
	var banque: GDScript = load("res://scripts/arena/boisement.gd")
	var essais: Array = []
	for p: Array in JSON.parse_string(_env("POSES", "[]")):
		var places: Array = []
		for s: Array in p[1]:
			places.append([s[0], m.arena.height_at(s[0], s[1]), s[1]] + s.slice(2))
		var o: Dictionary = (p[2] as Dictionary).duplicate() if p.size() > 2 else {}
		for c: String in ["depot", "teinte"]:
			if o.has(c):
				o[c] = _vec(o[c])
		var b: Node3D = banque.poser(int(p[0]), places, o)
		m.arena.add_child(b)
		m.arena.add_child(banque.collision(int(p[0]), places))
		essais.append([int(p[0]), places, b])
	if OS.has_environment("CHOC"):
		var c = m.player
		for e: Array in essais:
			for j: int in e[1].size():
				var s: Array = e[1][j]
				var tr: Array = banque.troncs(e[0], [s])
				c.hold = false
				_put(m, c, Vector2(float(s[0]) - 9.0, s[2]), PI * 0.5, 12.0)
				var d := 99.0
				var pli := 0.0
				for n in 110:
					await physics_frame
					d = minf(d, Vector2(c.global_position.x - s[0], c.global_position.z - s[2]).length())
					if tr.is_empty():
						pli = maxf(pli, e[2].plis[j].a)
				var fin: float = c.global_position.x - float(s[0])
				if tr.is_empty():
					_ok("modèle %d : traversé, arrivée %.1f m plus loin, pli %.2f" % [e[0], fin, pli], fin > 2.0 and pli > 1.0)
				else:
					_ok("modèle %d : avant de la voiture à %.2f m de l'axe, écorce à %.2f m" % [e[0], d - c.hf, tr[0][3]], fin < 0.0 and absf(d - c.hf - float(tr[0][3])) < 0.45)
		_put(m, c, Vector2(-60.0, -36.0), 0.0, 0.0)
		c.hold = true
	var cam := Camera3D.new()
	m.add_child(cam)
	cam.fov = float(_env("CHAMP", "60"))
	cam.far = 1500.0
	var vues: Dictionary = JSON.parse_string(_env("VUES", "{}"))
	for v: String in vues:
		var c: Array = vues[v]
		cam.global_position = Vector3(c[0], m.arena.height_at(c[0], c[2]) + c[1], c[2])
		cam.look_at(Vector3(c[3], m.arena.height_at(c[3], c[5]) + c[4], c[5]), Vector3.UP)
		for n in m.get_children():
			if n is CanvasLayer:
				n.visible = false
		cam.make_current()
		RenderingServer.render_loop_enabled = true
		for n in 5:
			await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png("%s_%s.png" % [pre, v])
		print(v, " dessins ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), " triangles ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
		RenderingServer.render_loop_enabled = false
	quit(1 if _ko else 0)
