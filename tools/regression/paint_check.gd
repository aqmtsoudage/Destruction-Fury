extends Node
## Contrôle des peintures (finitions, pose sur les carrosseries, toit) : même scénario que paint_check_web.js,
## analysé par paint_check.py.
## godot --path . [--rendering-method gl_compatibility --rendering-driver opengl3] res://tools/regression/paint_check.tscn -- mode=<mode> out=/chemin q=0 [...]
## Modes :
##   wit   : témoin neutre partagé avec paint_finishes_blender.py (pas un étalonnage entre moteurs) : ciel du jeu
##           (clear_env) en fond, en lumière ambiante et en reflets, soleil du jour (énergie 1,6), sans tonemap.
##           Une voiture par finition, vues q, s, rq et gros plan gp ; passe d'identifiants par vue.
##           ids=ht,x3,tr fins=0,1,2,3,4,5,6 (« avant » : peinture sans finition, pour l'arbre d'avant la refonte).
##   arene : Stade, temps clair, jour ou nuit (night=1), reflets rf=0|1|2 : les 7 finitions côte à côte, vues poursuite,
##           aérienne et avant 3/4. ids=ht,x3,tr.
##   fit   : pose sur toutes les carrosseries (ids=all) : matériaux (surfaces « paint » et « cargo », pièces arrachées),
##           deux couleurs témoins en 6 vues, décorations, peintures de guerre et skins (vues de profil, dessus, 3/4),
##           géométrie des bandes et du rond de portière ; écrit fit_<id>.json. part=all|pose (témoins seuls)|deco
##           (décorations seules)|num (numéro de portière seul, profils).
##   roof  : toit (numéro retiré) : vues aérienne, cockpit et après un tonneau ; liste des nœuds du toit.
## Sorties : <out>/<mode>_q<q>_... .png et .json (passes d'identifiants : *_id.png, voir ID_COLORS).

const VIEWS := {"q": [35.0, 18.0, 1.9], "s": [90.0, 5.0, 1.7], "rq": [145.0, 18.0, 1.9]}
## Vues de la pose (point 3) : profils gauche et droit, avant, arrière, dessus, avant 3/4.
const FIT_VIEWS := {"pg": [-90.0, 4.0, 1.7], "pd": [90.0, 4.0, 1.7], "av": [0.0, 6.0, 1.9], "ar": [180.0, 6.0, 1.9], "de": [0.0, 86.0, 1.7], "q": [35.0, 18.0, 1.9]}
## Peinture représentative de chaque finition (Shop.PREMIUM) : couleur, second ton.
const FINS := [[0xc2412d, 0], [0xd4a017, 0], [0x5b2a86, 0x2a6ab0], [0xa8001c, 0x3a0010], [0x8a4a2a, 0], [0x3a4a22, 0], [0xd2551e, 0x6a1a8c]]
const SUN := Vector3(-53.0, 73.0, -36.0)
const WIT_A := 0xd8261c      # couleurs témoins de la pose : rouge et bleu
const WIT_B := 0x1c4fd8
## Passe d'identifiants : peinture, caisson, vitres, roues, optiques, reste de la voiture.
const ID_COLORS := {"paint": Color(1, 0, 0), "cargo": Color(1, 0, 1), "glass": Color(0, 1, 0), "wheel": Color(0, 0, 1), "light": Color(1, 1, 0), "other": Color(0.5, 0.5, 0.5)}
## Face arrière de la tôle peinte ou du caisson (car_paint la peint en intérieur sombre) : cyan dans la passe d'identifiants.
const ID_INTERIOR := Color(0, 1, 1)
const DECOS := [["d1", 1, 0], ["d2", 2, 0], ["d3", 3, 0], ["d4", 4, 0], ["d5", 5, 0], ["w1", 9, 1], ["w2", 9, 2]]

var A := {}
var _q := 0
var _out := "user://paint_check"
var _cam: Camera3D
var _env: Environment
var _main: Node
var _has_fin := false
## Sol du véhicule mesuré une fois par véhicule (fit) : un skin qui ajoute des pièces plus basses ne décale pas le cadrage.
var _g0 := NAN


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.split("=")
		if kv.size() == 2:
			A[kv[0]] = kv[1]
	_q = int(A.get("q", "0"))
	_out = A.get("out", _out)
	DirAccess.make_dir_recursive_absolute(_out)
	SaveGame.load_game()
	SaveGame.data["quality"] = Quality.preset(_q)
	if A.has("rf"):
		SaveGame.data["quality"]["rf"] = int(A["rf"])
	Main.no_save = true
	_has_fin = load("res://scripts/vehicle/livery.gd").get_script_method_list().any(func(m: Dictionary) -> bool: return m["name"] == "finish")
	var w: PackedStringArray = String(A.get("size", "640x360")).split("x")
	get_window().size = Vector2i(int(w[0]), int(w[1]))
	print("PAINT CHECK mode=", A.get("mode", "wit"), " q=", Quality.level(), " rf=", Quality.value("rf"), " rendu=", RenderingServer.get_current_rendering_method(), " finitions=", _has_fin)
	match A.get("mode", "wit"):
		"wit": await _wit()
		"arene": await _arene()
		"fit": await _fit()
		"roof": await _roof()
		"garage": await _garage()
	print("PAINT CHECK OK")
	get_tree().quit()


func _ids(def: String) -> Array:
	var s: String = A.get("ids", def)
	if s == "all":
		return VehicleTypes.TYPES.keys()
	return Array(s.split(","))


func _shot(path: String) -> void:
	for i in 3:
		await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(path)


## Voiture immobile, sans dégâts, avec la peinture liv (Livery.apply) ; num 0 : sans numéro.
func _make(id: String, liv: Dictionary, arena: Arena, mode := "classic", num := 0) -> Car:
	seed(4242)
	var car := Car.new()
	car.setup(id, arena, Shop.color(liv["base"]), mode)
	car.hold = true
	car.process_mode = Node.PROCESS_MODE_DISABLED
	car.freeze = true
	if _main == null:
		add_child(car)
	else:
		_main.add_child(car)
	Livery.apply(car, liv, num)
	for k: String in A:                # réglages de diagnostic : sp_<paramètre>=v ou v1,v2
		if k.begins_with("sp_"):
			var v: PackedFloat64Array = String(A[k]).split_floats(",")
			car.damage.paint.set_shader_parameter(k.substr(3), v[0] if v.size() == 1 else Vector2(v[0], v[1]))
	return car


func _liv_fin(f: String) -> Dictionary:
	if f == "avant":
		return {"base": FINS[0][0], "t": 0, "c2": 0, "c3": 0}
	var k := int(f)
	return {"base": FINS[k][0], "t": 0, "c2": 0, "c3": 0, "f": k, "t2": FINS[k][1]}


## Sol sous la voiture (bas des roues) : bas des boîtes englobantes visibles, dans le repère du monde.
func _ground(car: Car) -> float:
	var lo := 1e9
	for n in car.find_children("*", "VisualInstance3D", true, false):
		var vi := n as VisualInstance3D
		if vi.is_visible_in_tree():
			var bb := vi.global_transform * vi.get_aabb()
			lo = minf(lo, bb.position.y)
	return lo


## Cadrage commun avec paint_finishes_blender.py : distance L × dm, cible à 48 % du haut (ride + H + cabH),
## champ vertical 32° ; gp : gros plan d'aile avant droite (28° de l'avant, 3° au-dessus), champ 28°.
func _view(car: Car, v: String, table := VIEWS) -> void:
	var t: Dictionary = VehicleTypes.TYPES[car.type_id]
	var L := float(t["L"])
	var W := float(t["W"])
	var top := float(t["ride"]) + float(t["H"]) + float(t["cabH"])
	var o := car.global_position
	var g := _g0 if not is_nan(_g0) else _ground(car)
	var tgt := Vector3(o.x, g + top * 0.48, o.z)
	var a: float
	var e: float
	var d: float
	_cam.fov = 32.0
	if v == "gp":
		tgt = Vector3(o.x - W * 0.47, g + top * 0.42, o.z + L * 0.3)
		a = deg_to_rad(28.0)
		e = deg_to_rad(3.0)
		d = L * 0.95
		_cam.fov = 28.0
	else:
		a = deg_to_rad(float(table[v][0]))
		e = deg_to_rad(float(table[v][1]))
		d = L * float(table[v][2])
	var dir := Vector3(-sin(a) * cos(e), sin(e), cos(a) * cos(e))
	_cam.look_at_from_position(tgt + dir * d, tgt, Vector3.FORWARD if e > deg_to_rad(80.0) else Vector3.UP)


## Classe d'une surface : d'après le nom du nœud du modèle (k__clé__matériau) ; « panneau » : ouvrant découpé dans
## la caisse « paint » (car_damage.gd, _add_panel) ; « porte_n » : morceau d'une pièce fixe coupé par un ouvrant, qui
## garde le matériau de sa pièce d'origine ; roues : nœuds de car.wheels.
func _classes(car: Car) -> Dictionary:
	var wheel := {}
	for w in car.wheels:
		for nd in w["nodes"]:
			if nd is GeometryInstance3D:
				wheel[nd] = true
			for g in (nd as Node).find_children("*", "GeometryInstance3D", true, false):
				wheel[g] = true
	# Panneaux de carrosserie et morceaux qui suivent un ouvrant : noms générés (@MeshInstance3D@…) quand le nom est
	# déjà pris (même règle que _mat_check).
	var pan := {}
	for pp in car.damage._parts:
		if pp.get("panel", false) and pp.has("mi"):
			pan[pp["mi"]] = true
		for sb in pp.get("subs", []):
			if sb is GeometryInstance3D and (sb as GeometryInstance3D).material_override == car.damage.paint:
				pan[sb] = true
	var out := {}
	for n in _all_geom(car):
		var gi := n as GeometryInstance3D
		out[gi] = "wheel" if wheel.has(gi) else _cls(gi, car, pan)
	return out


func _cls(gi: GeometryInstance3D, car: Car, pan := {}) -> String:
	var nm := String(gi.name)
	var bits := nm.split("__")
	var mat := bits[2] if bits.size() >= 3 else ""
	if nm == "panneau" or pan.has(gi) or (nm.begins_with("porte_") and gi.material_override == car.damage.paint):
		return "paint"
	if mat == "paint" and bits[0] != "hid":
		return "paint"
	if mat == "cargo":
		return "cargo"
	if mat == "glass" or gi.material_override == car.damage.glass_mat:
		return "glass"
	if bits.size() >= 3 and bits[0] == "light":
		return "light"
	return "other"


## Faces cachées du matériau affiché (BaseMaterial3D.CULL_*) ; shader : d'après son render_mode.
func _cull_of(gi: GeometryInstance3D) -> int:
	var m: Material = gi.material_override
	if m == null and gi is MeshInstance3D and (gi as MeshInstance3D).mesh != null and (gi as MeshInstance3D).mesh.get_surface_count() > 0:
		m = (gi as MeshInstance3D).get_active_material(0)
	if m is BaseMaterial3D:
		return (m as BaseMaterial3D).cull_mode
	if m is ShaderMaterial and (m as ShaderMaterial).shader != null:
		var code := (m as ShaderMaterial).shader.code
		if code.contains("cull_disabled"):
			return BaseMaterial3D.CULL_DISABLED
		if code.contains("cull_front"):
			return BaseMaterial3D.CULL_FRONT
	return BaseMaterial3D.CULL_BACK


## Passe d'identifiants (ID_COLORS) : matériaux remplacés par des couleurs pleines, fond noir, puis remis.
func _id_pass(car: Car, path: String) -> void:
	var keep := {}
	var mats := {}
	var two := Shader.new()
	two.code = "shader_type spatial;\nrender_mode unshaded, cull_disabled;\nuniform vec3 col;\nuniform vec3 back;\nvoid fragment() {\n\tALBEDO = FRONT_FACING ? col : back;\n}\n"
	for k in ID_COLORS:
		if k == "paint" or k == "cargo":
			var sm := ShaderMaterial.new()
			sm.shader = two
			sm.set_shader_parameter("col", Vector3(ID_COLORS[k].r, ID_COLORS[k].g, ID_COLORS[k].b))
			sm.set_shader_parameter("back", Vector3(ID_INTERIOR.r, ID_INTERIOR.g, ID_INTERIOR.b))
			mats[k] = sm
			continue
		# Autres classes : même faces cachées que le matériau d'origine (un ciel de toit tourné vers le bas ne se voit pas
		# du dessus dans le jeu ; en double face, il recouvrait le toit peint de cy).
		for cm in [BaseMaterial3D.CULL_BACK, BaseMaterial3D.CULL_FRONT, BaseMaterial3D.CULL_DISABLED]:
			var m := StandardMaterial3D.new()
			m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			m.albedo_color = ID_COLORS[k]
			m.cull_mode = cm
			mats["%s%d" % [k, cm]] = m
	var cls := _classes(car)
	for gi in cls:
		keep[gi] = gi.material_override
		var k: String = cls[gi]
		gi.material_override = mats[k] if mats.has(k) else mats["%s%d" % [k, _cull_of(gi)]]
	var bm := _env.background_mode
	var bc := _env.background_color
	_env.background_mode = Environment.BG_COLOR
	_env.background_color = Color.BLACK
	var hidden := []
	if _main != null:
		for n in _main.get_children():
			if n is Node3D and n != car and (n as Node3D).visible and not n is Camera3D:
				hidden.append(n)
				(n as Node3D).visible = false
	await _shot(path)
	for n in hidden:
		n.visible = true
	_env.background_mode = bm
	_env.background_color = bc
	for gi in keep:
		if is_instance_valid(gi):
			gi.material_override = keep[gi]


## Monde du témoin neutre : ciel du jeu (cube des reflets « Simples ») en fond, ambiance et reflets ; soleil du jour.
func _neutral_world(night: bool) -> void:
	Weather.night = night
	var cube := Backdrop.arena_cube(0, night, 256)
	Reflections.env_tex = cube
	CarMats.refresh_env()
	var sh := Shader.new()
	sh.code = "shader_type sky;\nuniform samplerCube env : source_color, filter_linear;\nvoid sky() { COLOR = texture(env, EYEDIR).rgb; }\n"
	var sm := ShaderMaterial.new()
	sm.shader = sh
	sm.set_shader_parameter("env", cube)
	var sky := Sky.new()
	sky.sky_material = sm
	_env = Environment.new()
	_env.background_mode = Environment.BG_SKY
	_env.sky = sky
	# Ambiance du jeu (HemisphereLight du jeu web, weather.gd _set_hemi) : moyennes du ciel (haut) et du sol (bas)
	# pondérées par le cosinus, couleur ambiante + deux lumières directionnelles sans reflet (celle du bas négative).
	var hemi := _hemi_colors("night" if night else "clear")
	_env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	_env.ambient_light_color = ((hemi[0] + hemi[1]) * 0.5).linear_to_srgb()
	_env.ambient_light_energy = 1.0
	for k in 2:
		var hl := DirectionalLight3D.new()
		hl.light_color = ((hemi[0] - hemi[1]) * 0.5).linear_to_srgb()
		hl.light_specular = 0.0
		hl.light_negative = k == 1
		hl.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY
		add_child(hl)
		hl.look_at_from_position(Vector3.ZERO, Vector3.DOWN if k == 0 else Vector3.UP, Vector3.FORWARD)
	print("AMBIANCE haut=", hemi[0], " bas=", hemi[1])
	# Compatibilité : reflets faits par les voitures (car_env, comme dans le jeu) ; Mobile : sonde de reflets comme le jeu
	# (Reflections), ici sans aucune géométrie capturée (cull_mask 0) : le ciel seul.
	var compat := RenderingServer.get_current_rendering_method() == "gl_compatibility"
	_env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	if not compat:
		# Comme les reflets « Simples » (Reflections, rf 0) : la boîte du cube vue de l'intérieur, loin sous la scène.
		var pr := ReflectionProbe.new()
		pr.update_mode = ReflectionProbe.UPDATE_ONCE
		pr.ambient_mode = ReflectionProbe.AMBIENT_DISABLED
		pr.size = Vector3(400.0, 2.0 * (Reflections.DEPTH + 60.0), 400.0)
		pr.origin_offset = Vector3(0.0, -Reflections.DEPTH, 0.0)
		pr.cull_mask = Reflections.L_ENV
		pr.interior = true
		pr.max_distance = 50.0
		var box := MeshInstance3D.new()
		var bm := BoxMesh.new()
		bm.size = Vector3(20.0, 20.0, 20.0)
		box.mesh = bm
		var bmat := ShaderMaterial.new()
		bmat.shader = preload("res://shaders/env_box.gdshader")
		bmat.set_shader_parameter("env_cube", cube)
		box.material_override = bmat
		box.layers = Reflections.L_ENV
		box.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		box.position = Vector3(0.0, -Reflections.DEPTH, 0.0)
		add_child(box)
		add_child(pr)
	_env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	_env.tonemap_exposure = 1.0
	var we := WorldEnvironment.new()
	we.environment = _env
	add_child(we)
	var sun := DirectionalLight3D.new()
	sun.light_energy = 1.6
	sun.shadow_enabled = true
	sun.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY
	add_child(sun)
	sun.look_at_from_position(Vector3.ZERO, -SUN.normalized(), Vector3.UP)
	_cam = Camera3D.new()
	add_child(_cam)
	_cam.make_current()


## Moyennes linéaires, pondérées par le cosinus, du haut et du bas du cube des reflets (faces de gen_sky.py).
func _hemi_colors(n: String) -> Array:
	var img := (load("res://assets/textures/sky/%s_env.jpg" % n) as Texture2D).get_image()
	if img.is_compressed():
		img.decompress()
	var fs := img.get_height()
	var acc := [Vector4.ZERO, Vector4.ZERO]
	for k in 6:
		for j in range(0, fs, 2):
			for i in range(0, fs, 2):
				var s := (i + 0.5) / fs * 2.0 - 1.0
				var t := (j + 0.5) / fs * 2.0 - 1.0
				var v: Vector3 = [Vector3(1, -t, -s), Vector3(-1, -t, s), Vector3(s, 1, t), Vector3(s, -1, -t), Vector3(s, -t, 1), Vector3(-s, -t, -1)][k]
				var l := v.length()
				var y := v.y / l
				var w := absf(y) / (l * l * l)
				var c := img.get_pixel(k * fs + i, j).srgb_to_linear()
				var h := 0 if y > 0.0 else 1
				acc[h] += Vector4(c.r * w, c.g * w, c.b * w, w)
	var out := []
	for a in acc:
		out.append(Color(a.x / a.w, a.y / a.w, a.z / a.w))
	return out


func _wit() -> void:
	_neutral_world(A.get("night", "0") == "1")
	var fins: Array = Array(String(A.get("fins", "0,1,2,3,4,5,6")).split(","))
	var views: Array = Array(String(A.get("views", "q,s,rq,gp")).split(","))
	var tag: String = A.get("tag", "")
	for id in _ids("ht,x3,tr"):
		var masked := false
		for f in fins:
			if f != "avant" and not _has_fin:
				continue
			var car := _make(id, _liv_fin(f), null)
			await get_tree().process_frame
			for v in views:
				_view(car, v)
				await _shot("%s/wit%s_q%d_%s_%s_%s.png" % [_out, tag, _q, id, f, v])
				if not masked:
					await _id_pass(car, "%s/wit%s_q%d_%s_%s_id.png" % [_out, tag, _q, id, v])
			masked = true
			car.free()
			await get_tree().process_frame


func _load_arena(night: bool) -> Arena:
	# Main._ready remet Weather.force à zéro (multijoueur) : temps clair et heure passent aussi par les réglages
	# en mémoire (Main.no_save : la sauvegarde n'est pas relue).
	Weather.force = {"wx": "clear", "night": night}
	SaveGame.data["prefs"]["night"] = night
	SaveGame.data["prefs"]["weather"] = "clear"
	Main.arena_kind = 0
	Main.skip_menu = false
	_main = load("res://scenes/main.tscn").instantiate()
	add_child(_main)
	while _main.get("arena") == null:
		await get_tree().process_frame
	for i in 30:
		await get_tree().process_frame
	_main.attract = false
	for c in _main.get_children():
		if c is CanvasLayer:
			c.visible = false
	for c in _main.cars:
		c.queue_free()
	_main.cars.clear()
	await get_tree().process_frame
	_cam = Camera3D.new()
	_cam.fov = 50.0
	add_child(_cam)
	_cam.current = true
	_env = (_main.get_node("WorldEnvironment") as WorldEnvironment).environment
	return _main.arena


## Les 7 finitions côte à côte dans le Stade (ou l'avant : la même peinture d'avant, couleurs des finitions).
func _arene() -> void:
	var night: bool = A.get("night", "0") == "1"
	var arena: Arena = await _load_arena(night)
	var tag: String = A.get("tag", "")
	for id in _ids("ht,x3,tr"):
		var t: Dictionary = VehicleTypes.TYPES[id]
		var W := float(t["W"])
		var L := float(t["L"])
		var cars: Array[Car] = []
		for k in 7:
			var liv := _liv_fin(str(k)) if _has_fin else {"base": FINS[k][0], "t": 0, "c2": 0, "c3": 0}
			var car := _make(id, liv, arena)
			var x := (k - 3) * (W + 1.6)
			car.global_transform = Transform3D(Basis.IDENTITY, Vector3(x, arena.height_at(x, 0.0) + 0.15, 0.0))
			car.process_mode = Node.PROCESS_MODE_INHERIT
			_main.cars.append(car)
			cars.append(car)
		for i in 20:
			Car.sim_t += 1.0 / 60.0
			await get_tree().process_frame
		var g := arena.height_at(0.0, 0.0)
		var span := 7.0 * (W + 1.6)
		var shots := {"pours": [Vector3(0.0, g + 3.2 + L * 0.15, -L * 0.5 - span * 0.55), Vector3(0.0, g + 1.0, L * 0.2)],
			"aer": [Vector3(0.0, g + span * 0.9, -span * 0.25), Vector3(0.0, g, 0.0)],
			"av": [Vector3(span * 0.18, g + 2.2, L * 0.5 + span * 0.5), Vector3(0.0, g + 1.0, 0.0)]}
		for v in shots:
			_cam.look_at_from_position(shots[v][0], shots[v][1])
			await _shot("%s/arene%s_q%d_rf%d_%s_%s_%s.png" % [_out, tag, _q, Quality.value("rf"), "nuit" if night else "jour", id, v])
		for c in cars:
			_main.cars.erase(c)
			c.queue_free()
		await get_tree().process_frame


# ---------------------------------------------------------------- pose sur toutes les carrosseries (point 3)

func _all_geom(root: Node) -> Array:
	return root.find_children("*", "GeometryInstance3D", true, false)


## Matériaux : surfaces « paint » et « cargo » peintes (même matériau, donc même couleur et mêmes liv_*), les autres non.
func _mat_check(car: Car) -> Dictionary:
	var paint := car.damage.paint
	var rep := {"paint": 0, "cargo": 0, "orphan": [], "wrong": [], "hid_paint": [], "cargo_no_tint": []}
	# Panneaux de carrosserie (CarDamage._add_panel) : deux panneaux d'une même pièce reçoivent un nom généré (@MeshInstance3D@…).
	# Morceaux de tôle qui suivent un ouvrant (CarDamage, « porte_<n> », nom généré s'il est pris deux fois) : matériau
	# de leur maillage d'origine.
	var panels := {}
	var subs := {}
	for pp in car.damage._parts:
		if pp.get("panel", false) and pp.has("mi"):
			panels[pp["mi"]] = true
		for sb in pp.get("subs", []):
			subs[sb] = true
	for n in _all_geom(car):
		var gi := n as GeometryInstance3D
		var bits := String(gi.name).split("__")
		var mat := bits[2] if bits.size() >= 3 else ""
		var on := gi.material_override == paint
		if String(gi.name) == "panneau" or panels.has(gi):
			mat = "paint"
			bits = PackedStringArray(["panneau", "", "paint"])
		if mat == "paint" or mat == "cargo":
			if bits[0] == "hid":
				rep["hid_paint"].append(String(gi.name))
			elif on:
				rep[mat] += 1
				if mat == "cargo" and (gi.get_instance_shader_parameter("tint") as Color).a < 0.5:
					rep["cargo_no_tint"].append(String(gi.name))
			else:
				rep["orphan"].append(String(gi.name))
		elif on and not String(gi.name).begins_with("porte_") and not subs.has(gi):
			rep["wrong"].append(String(car.get_path_to(gi)))
	return rep


## Après l'arrachage de tous les ouvrants : les morceaux « paint » tombés gardent la peinture.
func _detach_check(car: Car) -> Dictionary:
	var dm = car.damage
	var n := 0
	# Le banc n'a ni arène ni effets : un Fx muet (hors de l'arbre) reçoit les arrachements, éclats et débris.
	var fx: Fx = null
	if Fx.inst == null:
		fx = FxStub.new()
	for p in dm._parts:
		if p.has("pid") and not p["done"]:
			dm._drop_part(p, Vector3(0.0, 4.0, 0.0))
			n += 1
	await get_tree().process_frame
	var bad: Array = []
	var ok := 0
	for x in _all_geom(get_tree().root):
		var gi := x as GeometryInstance3D
		var bits := String(gi.name).split("__")
		if (bits.size() >= 3 and bits[2] == "paint" and bits[0] == "part") or String(gi.name) == "panneau":
			if gi.material_override == dm.paint:
				ok += 1
			else:
				bad.append(String(gi.name))
	if fx != null:
		Fx.inst = null
		fx.free()
	return {"dropped": n, "paint_ok": ok, "paint_bad": bad}


## Effets du jeu sans arène ni dessin, pour _detach_check (CarDamage._drop_part appelle Fx.inst sans le tester).
class FxStub extends Fx:
	func _init() -> void:
		super(null)

	func add_debris(_node: Node3D, _r: float, _car_vel: Vector3, _wheel := false, _kick := Vector3.ZERO, _dmg: CarDamage = null) -> void:
		pass

	func shards(_pos: Vector3, _vel: Vector3, _n: int, _col: Color, _sz := 0.03) -> void:
		pass

	func tear(_pos: Vector3, _out: Vector3, _k: float, _col: Color) -> void:
		pass


## Géométrie (repère du modèle, lpos du shader) des surfaces « paint » visibles : triangles [a, b, c, normale, aire].
func _paint_tris(car: Car) -> Array:
	var root: Node3D = car.model
	var inv := root.global_transform.affine_inverse()
	var out: Array = []
	var cls := _classes(car)
	for n in _all_geom(root):
		var mi := n as MeshInstance3D
		if mi == null or mi.mesh == null or cls.get(mi, "") != "paint" or not mi.is_visible_in_tree():
			continue
		var bits := String(mi.name).split("__")
		if bits[0] == "int":
			continue
		var xf := inv * mi.global_transform
		for s in mi.mesh.get_surface_count():
			var arr := mi.mesh.surface_get_arrays(s)
			var v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
			var ix: PackedInt32Array = arr[Mesh.ARRAY_INDEX]
			var cnt := ix.size() if ix.size() > 0 else v.size()
			for t in range(0, cnt, 3):
				var a := xf * v[ix[t] if ix.size() > 0 else t]
				var b := xf * v[ix[t + 1] if ix.size() > 0 else t + 1]
				var c := xf * v[ix[t + 2] if ix.size() > 0 else t + 2]
				var cr := (b - a).cross(c - a)
				var ar := cr.length() * 0.5
				if ar > 1e-7:
					out.append([a, b, c, cr.normalized(), ar])
	return out


## Bandes des décorations : aire peinte par la bande, aire étirée (surface rasante pour la projection de la bande :
## étirement > 3, soit moins de 19° entre la surface et l'axe de la bande) ; rond du numéro dans la portière.
func _geo_check(car: Car) -> Dictionary:
	var t: Dictionary = VehicleTypes.TYPES[car.type_id]
	var m: Dictionary = VehicleTypes.meta(car.type_id)
	var W := float(t["W"])
	var l2: Array = m.get("L2", [W * 0.5, float(t["ride"]), float(t["ride"]) + float(t["H"])])
	var hw := float(l2[0])
	var yl := float(l2[1])
	var yh := float(l2[2])
	var tris := _paint_tris(car)
	var rep := {"L2": l2, "tris": tris.size()}
	for d in DECOS:
		var lt: int = d[1]
		var u: Vector4 = Livery._lu(lt, W, 0) if lt != 9 else Vector4.ZERO
		var tot := 0.0
		var st := 0.0
		var ylo := 1e9
		var yhi := -1e9
		for tr in tris:
			var c: Vector3 = (tr[0] + tr[1] + tr[2]) / 3.0
			var n: Vector3 = tr[3]
			var ax := absf(c.x)
			var inb := false
			var axis := 0      # 0 : bande définie par |x| (dessus) ; 1 : par y (flancs)
			match lt:
				1: inb = (ax > u.y - u.w and ax < u.y + u.z + u.w)
				2: inb = ax < u.y + u.w
				3:
					var y0 := lerpf(yl, yh, 0.4) + maxf(0.0, -c.z) * u.z
					inb = ax > hw * 0.8 and c.y > y0 and c.y < y0 + u.y + 0.03 + u.w
					axis = 1
				4:
					var yb := lerpf(yl, yh, u.y)
					inb = c.y > yb and c.y < yb + u.w
					axis = 1
				5:
					var y0 := lerpf(yl, yh, 0.35)
					inb = ax > hw * 0.8 and c.y > y0 and c.y < y0 + 2.0 * u.y
					axis = 1
				9:
					if d[2] == 1:
						inb = ax < hw * 0.22 and c.y > yh - 0.06
					else:
						inb = ax > hw * 0.8 and c.y < yh + 0.02
						axis = 2
			if not inb:
				continue
			# Bandes définies par la hauteur : car_paint les efface sur les faces presque horizontales (même fondu).
			var ar: float = float(tr[4]) * ((1.0 - smoothstep(0.9, 0.97, absf(n.normalized().y))) if lt >= 3 and lt <= 5 else 1.0)
			if ar <= 0.0:
				continue
			tot += ar
			ylo = minf(ylo, c.y)
			yhi = maxf(yhi, c.y)
			# Étirement d'une bande plaquée par projection : 1 / sin(angle entre la surface et l'axe de projection).
			var k := absf(n.x) if axis == 0 else (absf(n.y) if axis == 1 else absf(n.normalized().dot(Vector3(0.0, 0.9, 0.85).normalized())))
			if k > 0.948:
				st += ar
		rep[d[0]] = {"area": snappedf(tot, 0.0001), "stretched": snappedf(st / maxf(tot, 1e-6), 0.0001), "y": [snappedf(ylo, 0.001), snappedf(yhi, 0.001)]}
	# Rond du numéro : dans la découpe de la portière du même côté (repère du modèle).
	if m.has("door"):
		# Rond tel que le jeu le peint (cote du modèle ramenée dans la portière par Livery.door_fit).
		var df := Livery.door_fit(car, Vector3(m["door"][0], m["door"][1], m["door"][2]))
		var dr: Array = [df.x, df.y, df.z]
		var best := {}
		for p in car.damage._parts:
			if p.has("lo") and p["lo"]["k"] == "door" and p.has("box"):
				var box: AABB = p["box"]
				var cz := float(dr[0])
				var cy := float(dr[1])
				var r := float(dr[2])
				var mg := minf(minf(cz - r - box.position.z, box.end.z - cz - r), minf(cy - r - box.position.y, box.end.y - cy - r))
				if best.is_empty() or mg > float(best["marge"]):
					best = {"marge": snappedf(mg, 0.001), "porte": [snappedf(box.position.z, 0.001), snappedf(box.end.z, 0.001), snappedf(box.position.y, 0.001), snappedf(box.end.y, 0.001)], "rond": [cz, cy, r]}
		rep["door"] = best if not best.is_empty() else {"marge": -9.0, "porte": [], "rond": dr}
		rep["door"]["cote"] = m["door"]
	else:
		rep["door"] = {"absent": true}
	return rep


func _fit() -> void:
	_neutral_world(false)
	_env.background_mode = Environment.BG_COLOR
	_env.background_color = Color(0.5, 0.5, 0.5)
	var part: String = A.get("part", "all")       # all, pose, deco, num (numéro de portière seul)
	for id in _ids("all"):
		var rep := {"id": id, "q": _q}
		var cat: String = VehicleTypes.TYPES[id]["cat"]
		# 1. Matériaux, puis pièces arrachées.
		var car := _make(id, {"base": WIT_A, "t": 0, "c2": 0, "c3": 0}, null)
		await get_tree().process_frame
		rep["mat"] = _mat_check(car)
		rep["geo"] = _geo_check(car)
		_g0 = _ground(car)
		# 2. Deux couleurs témoins, 6 vues, et la passe d'identifiants.
		if part != "deco" and part != "num":
			for v in FIT_VIEWS:
				_view(car, v, FIT_VIEWS)
				await _shot("%s/fit_q%d_%s_A_%s.png" % [_out, _q, id, v])
				await _id_pass(car, "%s/fit_q%d_%s_id_%s.png" % [_out, _q, id, v])
			Livery.apply(car, {"base": WIT_B, "t": 0, "c2": 0, "c3": 0}, 0)
			for v in FIT_VIEWS:
				_view(car, v, FIT_VIEWS)
				await _shot("%s/fit_q%d_%s_B_%s.png" % [_out, _q, id, v])
		# 3. Décorations (couleurs franches), numéro de portière, skins ; référence unie de même base.
		if part == "num":
			for nn in [0, 8]:
				Livery.apply(car, {"base": WIT_A, "t": 0, "c2": 0, "c3": 0}, nn)
				for v in ["pg", "pd"]:
					_view(car, v, FIT_VIEWS)
					# référence unie à part (nplain) : celle des décorations garde son passage
					await _shot("%s/fit_q%d_%s_%s_%s.png" % [_out, _q, id, "num" if nn > 0 else "nplain", v])
		elif part != "pose":
			var dv := ["pg", "pd", "de", "q"]
			Livery.apply(car, {"base": WIT_A, "t": 0, "c2": 0, "c3": 0}, 0)
			for v in dv:
				_view(car, v, FIT_VIEWS)
				await _shot("%s/fit_q%d_%s_plain_%s.png" % [_out, _q, id, v])
			for d in DECOS:
				if d[1] == 9:
					continue
				Livery.apply(car, {"base": WIT_A, "t": d[1], "c2": 0xf2e600, "c3": 0x10e0e0}, 0)
				for v in dv:
					_view(car, v, FIT_VIEWS)
					await _shot("%s/fit_q%d_%s_%s_%s.png" % [_out, _q, id, d[0], v])
			Livery.apply(car, {"base": WIT_A, "t": 0, "c2": 0, "c3": 0}, 8)
			for v in ["pg", "pd"]:
				_view(car, v, FIT_VIEWS)
				await _shot("%s/fit_q%d_%s_num_%s.png" % [_out, _q, id, v])
			for s in Shop.SKINS:
				if s.has("cat") and s["cat"] != cat:
					continue
				Livery.apply(car, {"base": s["base"], "t": 0, "c2": 0, "c3": 0}, 0)
				for v in ["pg", "pd"]:
					_view(car, v, FIT_VIEWS)
					await _shot("%s/fit_q%d_%s_skb_%s_%s.png" % [_out, _q, id, s["id"], v])
				Livery.apply(car, {"base": s["base"], "t": 0, "c2": 0, "c3": 0, "sk": s["id"]}, 0)
				for v in ["pg", "pd"]:
					_view(car, v, FIT_VIEWS)
					await _shot("%s/fit_q%d_%s_sk_%s_%s.png" % [_out, _q, id, s["id"], v])
				# Même voiture, accessoires du skin compris (rampe, gyrophares et leur lueur, toupie), image du skin coupée :
				# seule l'image du skin diffère de sk (test hors tôle et symétrie).
				car.damage.paint.set_shader_parameter("skin_on", false)
				for v in ["pg", "pd"]:
					_view(car, v, FIT_VIEWS)
					await _shot("%s/fit_q%d_%s_skn_%s_%s.png" % [_out, _q, id, s["id"], v])
				for n in car.find_children("Gyro*", "", true, false):
					n.free()
			car.free()
			await get_tree().process_frame
			# Peintures de guerre (Fury) : voiture du mode Fury, référence sans peinture de guerre (rouille seule).
			car = _make(id, {"base": WIT_A, "t": 9, "w": 0, "c2": 0xf2e600, "c3": 0}, null, "fury")
			await get_tree().process_frame
			for v in dv:
				_view(car, v, FIT_VIEWS)
				await _shot("%s/fit_q%d_%s_wplain_%s.png" % [_out, _q, id, v])
			for d in DECOS:
				if d[1] != 9:
					continue
				Livery.apply(car, {"base": WIT_A, "t": 9, "w": d[2], "c2": 0xf2e600, "c3": 0}, 0)
				for v in dv:
					_view(car, v, FIT_VIEWS)
					await _shot("%s/fit_q%d_%s_%s_%s.png" % [_out, _q, id, d[0], v])
		# 4. Pièces arrachées (en dernier : la voiture est démontée).
		rep["detach"] = await _detach_check(car)
		var f := FileAccess.open("%s/fit_q%d_%s.json" % [_out, _q, id], FileAccess.WRITE)
		f.store_string(JSON.stringify(rep, " "))
		f.close()
		_g0 = NAN
		print("FIT ", id, " orphelines=", (rep["mat"]["orphan"] as Array).size(), " mal peintes=", (rep["mat"]["wrong"] as Array).size(), " arrachées=", rep["detach"])
		car.free()
		await get_tree().process_frame


# ---------------------------------------------------------------- toit sans numéro (point 2)

func _roof() -> void:
	var arena: Arena = await _load_arena(false)
	var rep := {}
	for id in _ids("ht,x3,tr,jp"):
		var car := _make(id, {"base": 0x2f6fa8, "t": 1, "c2": 0xf3ead8, "c3": 0xb3261e}, arena, "classic", 27)
		car.global_transform = Transform3D(Basis.IDENTITY, Vector3(0.0, arena.height_at(0.0, 0.0) + 0.15, 0.0))
		car.process_mode = Node.PROCESS_MODE_INHERIT
		_main.cars.append(car)
		for i in 10:
			await get_tree().process_frame
		var names: Array = []
		for n in car.find_children("*", "", true, false):
			if String(n.name).to_lower().contains("numero") or String(n.name).to_lower().contains("num"):
				names.append(String(n.name))
		rep[id] = names
		var t: Dictionary = VehicleTypes.TYPES[id]
		var top := float(t["ride"]) + float(t["H"]) + float(t["cabH"])
		var o := car.global_position
		_cam.fov = 50.0
		_cam.look_at_from_position(o + Vector3(0.01, top + float(t["L"]) * 1.4, 0.0), o + Vector3(0.0, top * 0.5, 0.0), Vector3.FORWARD)
		await _shot("%s/roof_q%d_%s_aerien.png" % [_out, _q, id])
		# Cockpit : caméra intérieure du jeu si elle existe, sinon à la place du pilote.
		var ck := car.find_child("*ockpit*", true, false)
		_cam.fov = 75.0
		_cam.look_at_from_position(o + Vector3(-float(t["W"]) * 0.18, float(t["ride"]) + float(t["H"]) + float(t["cabH"]) * 0.45, -float(t["L"]) * 0.02), o + Vector3(-float(t["W"]) * 0.18, top * 1.02, float(t["L"]) * 0.2))
		await _shot("%s/roof_q%d_%s_cockpit.png" % [_out, _q, id])
		# Tonneau : voiture sur le toit (choc de toit, puis retournée), vue de côté et de dessous.
		car.body_hit(car.global_transform * Vector3(0.0, top + 0.05, 0.0), 8.0)
		car.hp = 100.0
		car.global_transform = Transform3D(Basis(Vector3.FORWARD, PI), Vector3(0.0, arena.height_at(0.0, 0.0) + top + 0.1, 0.0))
		for i in 6:
			Car.sim_t += 1.0 / 60.0
			await get_tree().process_frame
		_cam.look_at_from_position(o + Vector3(float(t["W"]) * 1.8, 1.2, float(t["L"]) * 0.9), car.global_position)
		await _shot("%s/roof_q%d_%s_tonneau.png" % [_out, _q, id])
		_main.cars.erase(car)
		car.queue_free()
		await get_tree().process_frame
	print("ROOF NOEUDS ", JSON.stringify(rep))
	var f := FileAccess.open("%s/roof_q%d.json" % [_out, _q], FileAccess.WRITE)
	f.store_string(JSON.stringify(rep, " "))
	f.close()


# ---------------------------------------------------------------- garage (point 4)

## Onglet Peinture du garage, par mode, à la taille de fenêtre demandée (size=720x405, 390x844) : haut de la page,
## puis chaque cadre défilant mené en bas. Rapport : pastilles et cartes premium visibles, débordement
## (élément qui sort de l'écran sans être dans un cadre défilant).
func _garage() -> void:
	var rep := {}
	var sz: String = A.get("size", "720x405")
	for md in String(A.get("modes", "classic,fury,nawak")).split(","):
		SaveGame.data["prefs"]["mode"] = md
		MainMenu.start_screen = "garage"
		Main.skip_menu = false
		_main = load("res://scenes/main.tscn").instantiate()
		add_child(_main)
		for i in 90:
			await get_tree().process_frame
		await _shot("%s/garage_%s_%s.png" % [_out, md, sz])
		var vr := get_viewport().get_visible_rect()
		var dots := 0
		var cards := 0
		var over: Array = []
		var scrolls: Array = []
		for n in _main.find_children("*", "Control", true, false):
			var c := n as Control
			if not c.is_visible_in_tree():
				continue
			var cn := c.get_class()
			if c.get("fin") != null and c.get("tone2") != null and int(c.get("fin")) >= 0:     # ColorDot avec finition
				dots += 1
			if c is ScrollContainer:
				scrolls.append(c)
				continue
			var inside_scroll := false
			var p := c.get_parent()
			while p != null:
				if p is ScrollContainer:
					inside_scroll = true
					break
				p = p.get_parent()
			var r := c.get_global_rect()
			if not inside_scroll and r.size.x > 0.0 and (r.position.x < vr.position.x - 1.0 or r.end.x > vr.end.x + 1.0 or r.end.y > vr.end.y + 1.0):
				over.append("%s %s %s" % [c.name, cn, r])
		for sc: ScrollContainer in scrolls:
			var vb := sc.get_v_scroll_bar()
			if vb and vb.max_value > sc.size.y + 2.0:
				sc.scroll_vertical = int(vb.max_value)
		await _shot("%s/garage_%s_%s_bas.png" % [_out, md, sz])
		rep[md] = {"pastilles": dots, "debordements": over, "cadres_defilants": scrolls.size(), "gratuites": (Shop.BODY[md] as Array).size(), "premium": ((load("res://scripts/data/shop.gd") as GDScript).call("premium", md) as Array).size()}
		print("GARAGE ", md, " ", sz, " pastilles=", dots, " débordements=", over.size())
		_main.free()
		await get_tree().process_frame
	var f := FileAccess.open("%s/garage_%s.json" % [_out, sz], FileAccess.WRITE)
	f.store_string(JSON.stringify(rep, " "))
	f.close()
