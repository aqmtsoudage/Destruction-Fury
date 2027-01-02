extends SceneTree
## Banques de bâtiments et d'usine (guides/batiments.md, guides/industrie.md), Godot : pendant de batiments_web.js, mêmes caméras, même soleil, mêmes vues.
## Usage (affichage virtuel, rendu logiciel) :
##   xvfb-run -a godot --rendering-driver opengl3 --path . --script tools/regression/batiments.gd -- <qualité 0 à 3> <sortie.png> <vue> [<vue>…]
##   (rendu du jeu sur PC : --rendering-method mobile à la place de --rendering-driver opengl3)
## Vue : id:cadrage[:option…]. Cadrages : face, quart, pres, dos, haut, loin<m>, rue (douze bâtiments), cour (douze objets
## d'usine de cour_industrie.json), centrale et commerces (idem, leur fichier), cinq (cinq copies réglées
## d'elles-mêmes). Options : nuit, neige, sable, usure<0 à 1>, q<niveau>, g<graine>, cap<degrés>.
## COL=3 : images par ligne ; LARG=640 : largeur d'une image. « table » à la place des vues : réglages reçus par les douze
## copies de la rue et aux objets des trois scènes d'usine, à comparer à ceux du jeu web (batiments_web.js … table).

const RUE := ["maison1", "maison4", "maison2", "maison1", "maison5", "maison3", "maison1", "maison6", "maison3", "maison1", "maison2", "maison5"]

const VUES := {"cour": [Vector3(-6, 1.7, 27), Vector3(3, 6.5, -20)], "centrale": [Vector3(2, 2.2, 62), Vector3(-1, 21, -20)], "commerces": [Vector3(2, 2.2, 36), Vector3(3, 5.5, -10)]}


func _initialize() -> void:
	_banc()


static func rue(cat: Dictionary) -> Dictionary:
	var r: Dictionary = {}
	var x := [0.0, 0.0]
	for i in RUE.size():
		var k := i % 2
		var w: float = cat[RUE[i]]["dim"][0]
		var d: float = cat[RUE[i]]["dim"][2]
		var p := Vector3(-(7.5 + d / 2) if k == 0 else 7.5 + d / 2, 0, -(x[k] + w / 2))
		x[k] += w + 3.0
		if not r.has(RUE[i]):
			r[RUE[i]] = []
		r[RUE[i]].append([Transform3D(Basis(Vector3.UP, PI / 2 if k == 0 else -PI / 2), p), {} if RUE[i] != "maison1" else variete(i)])
	return r


static func cour(nom: String = "cour") -> Dictionary:
	var r: Dictionary = {}
	for e: Array in JSON.parse_string(FileAccess.get_file_as_string("res://tools/regression/" + nom + "_industrie.json")):
		if not r.has(e[0]):
			r[e[0]] = []
		r[e[0]].append([Transform3D(Basis(Vector3.UP, deg_to_rad(e[3])), Vector3(e[1], 0, e[2])), e[4]])
	return r


## Réglages de démonstration : les mêmes que dans batiments_web.js.
static func variete(i: int) -> Dictionary:
	return [{}, {"mur": Vector3(0.70, 0.50, 0.33), "volets": Vector3(0.05, 0.16, 0.20), "usure": 0.8}, {"mur": Vector3(0.74, 0.73, 0.70), "volets": Vector3(0.17, 0.035, 0.025), "usure": 0.2},
			{"mur": Vector3(0.62, 0.60, 0.47), "volets": Vector3(0.07, 0.12, 0.06), "usure": 0.6}, {"mur": Vector3(0.72, 0.58, 0.50), "volets": Vector3(0.34, 0.33, 0.30), "usure": 0.4}][i % 5]


func _banc() -> void:
	await process_frame
	var a := OS.get_cmdline_user_args()
	var ql := int(a[0])
	var bat: GDScript = load("res://scripts/arena/batiments.gd")
	bat.horloge = 100.0 # fumée figée : deux passages donnent la même image
	var cat: Dictionary = bat.catalogue()["batiments"].duplicate()
	var usine: Dictionary = bat.catalogue("industrie")["industrie"]
	cat.merge(usine)
	var pose := func(id: String, p: Array, o: Dictionary, q: int) -> Node3D: return bat.industrie(id, p, o, q) if usine.has(id) else bat.poser(id, p, o, q)
	var vues := a.slice(2)
	if vues[0] == "table":
		var l: Array = []
		var tout: Array = []
		for r: Dictionary in [rue(cat), cour(), cour("centrale"), cour("commerces")]:
			for id: String in r:
				tout.append([id, r[id]])
		for e: Array in tout:
			var id: String = e[0]
			var r := {id: e[1]}
			var n: Node3D = pose.call(id, r[id], {}, ql)
			var im: Image = ((n.get_child(0) as MultiMeshInstance3D).material_override as ShaderMaterial).get_shader_parameter("copies").get_image()
			for i in r[id].size():
				var t: Transform3D = r[id][i][0]
				var v := [t.origin.x, t.origin.z, t.basis.get_euler().y]
				for k in 3:
					var c := im.get_pixel(i * 3 + k, 0)
					v += [c.r, c.g, c.b] if k == 2 else [c.r, c.g, c.b, c.a]
				l.append(id + " " + " ".join(v.map(func(x: float) -> String: return "%.3f" % x)))
			n.free()
		l.sort()
		print("TABLE ", "\nTABLE ".join(l))
		quit()
		return
	var larg := int(OS.get_environment("LARG")) if OS.has_environment("LARG") else 640
	var col := int(OS.get_environment("COL")) if OS.has_environment("COL") else 3
	var haut := larg * 9 / 16
	root.size = Vector2i(larg, haut)
	root.msaa_3d = Viewport.MSAA_4X
	root.anisotropic_filtering_level = Viewport.ANISOTROPY_8X
	RenderingServer.directional_shadow_atlas_set_size(4096, true)
	var planche := Image.create(larg * mini(col, vues.size()), haut * ceili(float(vues.size()) / col), false, Image.FORMAT_RGB8)
	for i in vues.size():
		var op := vues[i].split(":")
		var id := op[0]
		var cad := op[1]
		var d: Dictionary = cat.get(id, cat["maison1"])
		var nuit := op.has("nuit")
		var neige := op.has("neige")
		var sable := op.has("sable")
		var q := ql
		var o := {}
		var cap := 0.0
		if neige:
			o = {"depot": Vector3(0.72, 0.77, 0.85), "dq": 0.8, "pied": 0.8}
		if sable:
			o = {"depot": Vector3(0.5, 0.36, 0.2), "dq": 0.15, "pied": 0.8}
		for e in op.slice(2):
			if e.begins_with("usure"):
				o["usure"] = float(e.substr(5))
			elif e.begins_with("cap"):
				cap = deg_to_rad(float(e.substr(3)))
			elif e.begins_with("q"):
				q = int(e.substr(1))
			elif e.begins_with("g"):
				o["graine"] = float(e.substr(1))
		var monde := Node3D.new()
		root.add_child(monde)
		bat.nuit = 1.0 if nuit else 0.0
		bat.ciel = Vector3(0.02, 0.03, 0.06) if nuit else Vector3(0.45, 0.55, 0.72)
		_scene(monde, nuit, neige, sable)
		var cam := Camera3D.new()
		cam.fov = 50.0
		cam.far = 900.0
		monde.add_child(cam)
		cam.current = true
		if cad == "rue":
			var r := rue(cat)
			for k: String in r:
				monde.add_child(bat.poser(k, r[k], o, q))
		elif cad in VUES:
			var r := cour(cad)
			for k: String in r:
				monde.add_child(pose.call(k, r[k], o, q))
		elif cad == "cinq":
			var p: Array = []
			for k in 5:
				p.append([Transform3D(Basis.IDENTITY, Vector3((k - 2) * (d["dim"][0] + 3.0), 0, 0)), variete(k)])
			monde.add_child(pose.call(id, p, o, q))
		else:
			monde.add_child(pose.call(id, [Transform3D(Basis(Vector3.UP, cap), Vector3.ZERO)], o, q))
		var w: float = d["dim"][0]
		var h: float = d["dim"][1]
		var z: float = d["dim"][2]
		var c := [Vector3(0, h * 0.45, z / 2 + maxf(w * 0.72, h * 1.25)), Vector3(0, h * 0.46, 0)]
		if cad == "dos":
			c = [Vector3(-w * 0.55, h * 0.5, -z / 2 - maxf(w * 0.7, h * 1.1)), Vector3(0, h * 0.44, 0)]
		elif cad == "quart":
			var r := maxf(w * 0.62, h * 0.95)
			c = [Vector3(-w * 0.42 - r * 0.35, 1.45, z / 2 + r), Vector3(w * 0.02, h * 0.47, 0)]
		elif cad == "pres":
			c = [Vector3(-1.0, 1.6, z / 2 + 3 - 0.45), Vector3(0, 1.55, 0)]
		elif cad == "haut":
			c = [Vector3(-w * 0.7, h * 1.7, z / 2 + w * 0.75), Vector3(0, h * 0.4, 0)]
		elif cad.begins_with("loin"):
			var m := float(cad.substr(4))
			c = [Vector3(-m * 0.35, 1.5, m * 0.94), Vector3(0, h * 0.45, 0)]
		elif cad in VUES:
			c = VUES[cad]
		elif cad == "rue":
			c = [Vector3(1.5, 1.7, 9), Vector3(-1.5, 2.6, -30)]
		elif cad == "cinq":
			c = [Vector3(-w * 1.9, 3.2, z / 2 + w * 2.1), Vector3(0, h * 0.35, 0)]
		cam.look_at_from_position(c[0], c[1])
		for k in 4:
			await process_frame
		await RenderingServer.frame_post_draw
		var im := root.get_texture().get_image()
		im.convert(Image.FORMAT_RGB8)
		planche.blit_rect(im, Rect2i(0, 0, larg, haut), Vector2i(i % col * larg, i / col * haut))
		print("VUE %s dessins=%d primitives=%d" % [vues[i], RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
				RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)])
		monde.queue_free()
		await process_frame
	if a[1].ends_with(".jpg"):
		planche.save_jpg(a[1], 0.9)
	else:
		planche.save_png(a[1])
	quit()


func _scene(monde: Node3D, nuit: bool, neige: bool, sable: bool) -> void:
	var env := Environment.new()
	var ciel := Sky.new()
	var sm := ProceduralSkyMaterial.new()
	sm.sky_top_color = Color(0.02, 0.03, 0.07) if nuit else Color(0.22, 0.42, 0.72)
	sm.sky_horizon_color = Color(0.05, 0.06, 0.11) if nuit else Color(0.66, 0.76, 0.86)
	sm.ground_horizon_color = sm.sky_horizon_color
	sm.ground_bottom_color = Color(0.03, 0.03, 0.03) if nuit else Color(0.34, 0.33, 0.31)
	ciel.sky_material = sm
	env.background_mode = Environment.BG_SKY
	env.sky = ciel
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.30, 0.36, 0.55) if nuit else Color(0.72, 0.77, 0.84)
	env.ambient_light_energy = 0.6 if nuit else 0.5
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_white = 14.2611                                           # celui du jeu (Weather.TONEMAP_WHITE)
	var we := WorldEnvironment.new()
	we.environment = env
	monde.add_child(we)
	var l := DirectionalLight3D.new()
	l.light_color = Color(0.75, 0.82, 1.0) if nuit else Color(1.0, 0.92, 0.80)
	l.light_energy = 0.5 if nuit else 0.8
	l.shadow_enabled = true
	l.directional_shadow_max_distance = 120.0
	monde.add_child(l)
	l.look_at_from_position(Vector3(-46, 58, 62), Vector3.ZERO)
	var g := MeshInstance3D.new()
	var pl := PlaneMesh.new()
	pl.size = Vector2(900, 900)
	var gm := StandardMaterial3D.new()
	gm.albedo_color = Color(0.92, 0.94, 0.97) if neige else Color(0.80, 0.68, 0.50) if sable else Color(0.42, 0.415, 0.40)
	gm.roughness = 0.95
	g.mesh = pl
	g.material_override = gm
	monde.add_child(g)
