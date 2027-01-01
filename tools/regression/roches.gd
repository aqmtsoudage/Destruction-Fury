extends SceneTree
## Banque de roches (guides/roches.md), Godot : les modèles livrés, sur sable, neige et herbe, aux quatre niveaux.
## Pendant de roches_web.js : mêmes places, mêmes caméras, même soleil.
## Usage (affichage virtuel, rendu logiciel) :
##   xvfb-run -a godot --rendering-driver opengl3 --path . --script tools/regression/roches.gd -- <qualités, ex. 0,1,2,3> <préfixe> [vues]
##   (rendu du jeu sur PC : --rendering-method mobile à la place de --rendering-driver opengl3)
## Vues (liste à virgules) : « banque » (défaut), « pres<n> », « loin<n> » (à 15 m), « tour<n> » (0, 120 et 240 degrés).
## SOLS=sable,neige,herbe : sols à montrer ; LARG=960 : largeur des images.
## Sorties : <préfixe>_<sol>_q<q>_<vue>.png et une ligne par image (dessins, primitives).

const SOLS := {
	"sable": {"c": Color(0.74, 0.62, 0.46), "depot": Vector3(0.5, 0.34, 0.18), "dq": 0.4, "pied": 0.9, "hum": 0.3},
	"neige": {"c": Color(0.86, 0.89, 0.94), "depot": Vector3(0.7, 0.76, 0.86), "dq": 0.6, "pied": 0.9, "hum": 0.0},
	"herbe": {"c": Color(0.30, 0.36, 0.17), "depot": Vector3(0.07, 0.1, 0.022), "dq": 0.3, "pied": 0.7, "hum": 0.6},
}


## Places (x, z), celles du banc web : les hauts derrière, les bas devant.
const PLACES := {1: Vector2(-14.5, -4), 7: Vector2(-9, -4), 3: Vector2(-5, -4), 6: Vector2(0, -4.5), 4: Vector2(5.2, -4), 8: Vector2(10.3, -4), 5: Vector2(15.8, -4), 2: Vector2(-10.5, 4), 9: Vector2(-2.5, 4), 10: Vector2(6, 4), 11: Vector2(9.2, 8), 12: Vector2(2, 9.5)}

var _cat: Dictionary = {}


func _initialize() -> void:
	_banc()


func _banc() -> void:
	await process_frame
	var a := OS.get_cmdline_user_args()
	var qs := (a[0] if a.size() > 0 else "2").split(",")
	var pre := a[1] if a.size() > 1 else "/tmp/roches"
	var vues := (a[2] if a.size() > 2 else "banque").split(",")
	var larg := int(OS.get_environment("LARG")) if OS.has_environment("LARG") else 960
	var sols := (OS.get_environment("SOLS") if OS.has_environment("SOLS") else "sable,neige,herbe").split(",")
	var roches: GDScript = load("res://scripts/arena/roches.gd")
	_cat = JSON.parse_string(FileAccess.get_file_as_string("res://assets/roches/roches.json"))
	var nums: Array = PLACES.keys()
	root.size = Vector2i(larg, larg * 9 / 16)
	root.msaa_3d = Viewport.MSAA_4X
	for qt in qs:
		for sol in sols:
			var s: Dictionary = SOLS[sol]
			var monde := Node3D.new()
			root.add_child(monde)
			var env := Environment.new()
			env.background_mode = Environment.BG_COLOR
			env.background_color = Color(0.70, 0.80, 0.90)
			env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
			env.ambient_light_color = Color(0.72, 0.77, 0.84)
			env.ambient_light_energy = 0.5
			env.tonemap_mode = Environment.TONE_MAPPER_ACES
			env.tonemap_white = 14.2611                                # celui du jeu (Weather.TONEMAP_WHITE)
			env.tonemap_exposure = 1.0
			var we := WorldEnvironment.new()
			we.environment = env
			monde.add_child(we)
			var l := DirectionalLight3D.new()
			l.light_color = Color(1.0, 0.94, 0.85)
			l.light_energy = 1.35
			l.shadow_enabled = true
			l.directional_shadow_max_distance = 70.0
			monde.add_child(l)
			l.look_at_from_position(Vector3(-34, 34, 26), Vector3.ZERO)
			var g := MeshInstance3D.new()
			var pl := PlaneMesh.new()
			pl.size = Vector2(400, 400)
			var gm := StandardMaterial3D.new()
			gm.albedo_color = s["c"]
			gm.roughness = 0.95
			g.mesh = pl
			g.material_override = gm
			monde.add_child(g)
			for n: int in nums:
				monde.add_child(roches.poser(n, [Transform3D(Basis(Vector3.UP, 0.4), _place(n))], s, int(qt)))
			for v in vues:
				if v.begins_with("tour"):
					var p: Array = []
					for k in 3:
						p.append(Transform3D(Basis(Vector3.UP, k * TAU / 3.0), Vector3((k - 1) * 8.5, 0, 60)))
					monde.add_child(roches.poser(int(v.substr(4)), p, s, int(qt)))
			var cam := Camera3D.new()
			cam.fov = 42.0
			monde.add_child(cam)
			cam.current = true
			for v in vues:
				var c := _place(v.to_int()) if v.to_int() > 0 else Vector3.ZERO
				if v == "banque":
					cam.look_at_from_position(Vector3(0, 6.5, 24), Vector3(0, 0.3, 1.5))
				elif v.begins_with("pres"):
					var m: Dictionary = _cat[str(v.to_int())]
					var h: float = m["h"]
					var d := 1.5 + 1.75 * maxf(m["r"], 0.8 * h)
					cam.look_at_from_position(c + Vector3(-0.52 * d, 0.35 + 0.5 * h, 0.855 * d), c + Vector3(0, 0.42 * h, 0))
				elif v.begins_with("loin"):
					cam.look_at_from_position(c + Vector3(-6, 2.2, 13.7), c + Vector3(0, 1.6, 0))
				else:
					cam.look_at_from_position(Vector3(0, 3, 78), Vector3(0, 1.6, 60))
				for k in 4:
					await process_frame
				await RenderingServer.frame_post_draw
				root.get_texture().get_image().save_png("%s_%s_q%s_%s.png" % [pre, sol, qt, v])
				print("IMAGE %s q=%s vue=%s dessins=%d primitives=%d" % [sol, qt, v, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
						RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)])
			monde.queue_free()
			await process_frame
	quit()


func _place(n: int) -> Vector3:
	var p: Vector2 = PLACES[n]
	return Vector3(p.x, 0.0, p.y)
