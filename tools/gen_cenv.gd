extends SceneTree
## Reflets des voitures, Godot : photographie chaque arène, voitures cachées, dans un cube vu du sol et l'écrit en bande de six faces
## (lue par Backdrop.arena_cube). Pendant web : gen_cenv_web.js. À relancer si le décor, le ciel ou la lumière d'une arène change nettement.
## Les ciels de jour des deux jeux diffèrent (Stade, Parking…) : chacun a donc ses bandes.
## Usage (affichage virtuel, rendu logiciel) :
##   xvfb-run -a godot --rendering-method gl_compatibility --path . --script tools/gen_cenv.gd -- [arène:moment …]      sans argument : tout
## Pacific Fury (10:0) : en rendu Mobile, celui du jeu (--rendering-driver vulkan --rendering-method mobile) ; en Compatibilité, son sable
##   sort olive et orange, et les voitures reflétaient un sol vert.
## Moments : 0 jour (ou lumière unique), 1 nuit.
## Sorties : assets/textures/env/cenv_<arène>_<moment>.jpg, 6 × 256 px, faces +X -X +Y -Y +Z -Z d'un cube standard, valeurs = racine carrée
##   de la lumière / 4 (avant la courbe ACES). Relancer ensuite l'import du projet.

const ALL := ["0:0", "0:1", "1:0", "1:1", "2:0", "3:0", "5:0", "6:0", "6:1", "7:0", "8:0", "9:0", "9:1", "10:0", "11:0", "11:1", "12:0"]
const EYE := {0: Vector2(26, 0), 1: Vector2(26, 0), 7: Vector2(-22, 0)}      # point de vue dégagé, 2,2 m au-dessus du sol
const Z := 256
const LOOK := [[Vector3.RIGHT, Vector3.UP], [Vector3.LEFT, Vector3.UP], [Vector3.UP, Vector3.FORWARD], [Vector3.DOWN, Vector3.BACK], [Vector3.BACK, Vector3.UP], [Vector3.FORWARD, Vector3.UP]]


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var todo: Array = Array(OS.get_cmdline_user_args())
	if todo.is_empty():
		todo = ALL
	DirAccess.make_dir_recursive_absolute("res://assets/textures/env")
	var save := load("res://scripts/core/save_game.gd")
	save.load_game()
	save.data["quality"] = load("res://scripts/core/quality.gd").preset(1)
	save.data["prefs"]["weather"] = "clear"
	var main := load("res://scripts/main.gd")
	main.no_save = true
	main.game_mode = "classic"
	main.opponents = 1
	for it: String in todo:
		var a := int(it.get_slice(":", 0))
		var night := it.get_slice(":", 1) == "1"
		save.data["prefs"]["night"] = night
		main.arena_kind = a
		main.skip_menu = true
		main.player_car = "rd" if a == 9 else "g1"      # Alaska : transmission intégrale obligatoire
		seed(4242)
		change_scene_to_file("res://scenes/main.tscn")
		await scene_changed
		RenderingServer.render_loop_enabled = false
		var m = current_scene
		for i in 3600:
			if m.state == 2:
				break
			await physics_frame
		print("prêt ", it)
		if a == 10:      # la correction du sable pour l'écran ne vaut pas pour ces bandes
			m.arena.ground_mat.set_shader_parameter("pale", Vector3.ONE)
		if a == 11:
			m.weather.day_force = 0.12
			# La nuée s'envole au départ : pas d'oiseaux dans le ciel des reflets.
			var bo: Object = m.get("arena").get("decor").get("bois")
			bo.set("bird_t", -1.0)
			var nuee: Node3D = bo.get("_birds_mi")
			if nuee:
				nuee.visible = false
			await physics_frame
			await process_frame
		await _shoot(m, "res://assets/textures/env/cenv_%d_%d.jpg" % [a, int(night)], EYE.get(a, Vector2.ZERO))
		RenderingServer.render_loop_enabled = true
	unload_current_scene()
	await process_frame
	quit()


func _shoot(m: Node, path: String, eye: Vector2) -> void:
	paused = true
	for car in m.cars:
		car.visible = false
	for n in m.get_children():
		if n is CanvasLayer or n.get_script() == load("res://scripts/fx/fx.gd"):
			n.visible = false
	var env: Environment = m.weather.env
	var photo: Material = env.sky.sky_material if env.sky else null      # Dôme : salle fermée, ni ciel ni pixel de ciel
	var flat := ShaderMaterial.new()
	flat.shader = Shader.new()
	flat.shader.code = "shader_type sky; void sky() { COLOR = vec3(1.0, 0.0, 1.0); }"
	var vp := SubViewport.new()
	vp.size = Vector2i(Z, Z)
	vp.msaa_3d = Viewport.MSAA_4X
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	m.add_child(vp)
	var cam := Camera3D.new()
	cam.fov = 90.0
	cam.near = 0.3
	cam.far = 2700.0
	vp.add_child(cam)
	cam.position = Vector3(eye.x, m.arena.height_at(eye.x, eye.y) + 2.2, eye.y)
	m.cam.global_position = cam.position
	cam.make_current()
	root.disable_3d = true
	RenderingServer.render_loop_enabled = true
	var shots: Array[Image] = []
	var masks: Array[Image] = []
	for f in 6:
		cam.look_at(cam.position + LOOK[f][0], LOOK[f][1])
		for sky: bool in [true, false]:       # la même vue sur fond uni, sans courbe, repère les pixels du ciel
			if env.sky:
				env.sky.sky_material = photo if sky else flat
			env.tonemap_mode = Environment.TONE_MAPPER_ACES if sky else Environment.TONE_MAPPER_LINEAR
			for i in 3:
				await RenderingServer.frame_post_draw
			var im := vp.get_texture().get_image()
			im.convert(Image.FORMAT_RGBA8)
			im.flip_x()                 # sens d'une face de cube
			(shots if sky else masks).append(im)
	RenderingServer.render_loop_enabled = false
	vp.queue_free()
	root.disable_3d = false
	print("vues prises")
	paused = false
	_write(m.weather, shots, masks, path)


## Lumière avant la courbe, ciel relevé et sol assombri comme cenvShot et cenvSet du jeu web.
func _write(w: Node, shots: Array[Image], masks: Array[Image], path: String) -> void:
	var s := Z
	var lut := {}
	var lin: Array[PackedVector3Array] = []
	var mean := 0.0
	var wt := 0.0
	var ex: float = w.env.tonemap_exposure
	var wx := load("res://scripts/arena/weather.gd")
	for f in 6:
		var a := PackedVector3Array()
		a.resize(s * s)
		for y in s:
			for x in s:
				var c := shots[f].get_pixel(x, y)
				c *= minf(1.0, 0.92 / maxf(0.01, maxf(c.r, maxf(c.g, c.b))))      # au-delà, la courbe n'est plus réversible
				var k := c.to_rgba32()
				if not lut.has(k):
					var u: Color = wx.untonemap(c, ex)
					lut[k] = Vector3(u.r, u.g, u.b)
				a[y * s + x] = lut[k]
				if f != 3 and _sky(masks[f], x, y):
					var p := Vector2(x + 0.5, y + 0.5) / s * 2.0 - Vector2.ONE
					var l := 1.0 / sqrt(1.0 + p.length_squared())
					var cw := maxf(0.0, l if f == 2 else -p.y * l) * l * l * l
					mean += _lum(lut[k]) * cw
					wt += cw
		lin.append(a)
	mean = mean / wt if wt > 0.0 else 1.0
	var hemi: float = w._hemi_s.r * 0.2126 + w._hemi_s.g * 0.7152 + w._hemi_s.b * 0.0722
	var g := clampf(pow(hemi * w._hemi_i / mean, 0.6), 1.0, 2.2) if wt > 0.0 else 1.0
	var out := Image.create_empty(s * 6, s, false, Image.FORMAT_RGB8)
	for f in 6:
		for y in s:
			for x in s:
				var v := lin[f][y * s + x]
				if _sky(masks[f], x, y):
					var l := _lum(v)
					# × 1,7 : le ciel est la source la plus claire que renvoie une tôle vernie ; plafond relevé (3,9 au lieu de 2,3)
					var k := 1.7 * g * pow(maxf(0.05, l / mean), 0.4)
					v *= 1.15 * k / (1.0 + l * k / 3.4)
				else:
					var p := Vector2(x + 0.5, y + 0.5) / s * 2.0 - Vector2.ONE
					var h := (1.0 if f == 3 else -1.0 if f == 2 else p.y) / sqrt(1.0 + p.length_squared())
					v *= 1.0 - 0.62 * smoothstep(0.03, 0.5, h)
				out.set_pixel(f * s + x, y, Color(sqrt(v.x / 4.0), sqrt(v.y / 4.0), sqrt(v.z / 4.0)))
	out.save_jpg(path, 0.86)
	print("CENV %s ciel : lumière moyenne %.3f gain %.2f, hémisphère %.3f" % [path.get_file(), mean, g, hemi * w._hemi_i])


func _sky(m: Image, x: int, y: int) -> bool:
	var c := m.get_pixel(x, y)
	return c.r > 0.8 and c.g < 0.2 and c.b > 0.8


func _lum(v: Vector3) -> float:
	return v.x * 0.2126 + v.y * 0.7152 + v.z * 0.0722
