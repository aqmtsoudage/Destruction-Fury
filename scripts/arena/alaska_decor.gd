class_name AlaskaDecor
extends Node3D
## Décor de l'arène Alaska (« Sous les aurores ») : tout ce qui entoure l'aire de jeu, lu dans
## assets/arenas/alaska_decor_data.gd (fichier AKD1 de tools/gen_alaska.py, mêmes données que le jeu web, AKD) :
##  - lointain (vallée, grand lac gelé, glacier, montagnes, station d'altitude) : un maillage dont la lumière est
##    calculée en couleur affichée (shaders/alaska_far.gdshader), avec le scan de roche sur ordinateur en High et xHigh ;
##  - constructions (barrière de rondins, arche, pont, chalet, paddock, ancienne station, mâts) : lumière du moteur ;
##  - fenêtres et lampes, nappes de lumière chaude sur la neige, halos, panneaux à texte (alaska_atlas.webp) ;
##  - sapins en instances : ceux de l'aire (lumière du moteur, ombres), ceux des alentours (shader du lointain) ;
##  - neige légère : flocons qui s'allument dans les faisceaux des projecteurs et des phares.
## Le niveau de qualité règle le nombre de sapins détaillés, de flocons et les détails des constructions ; les
## montagnes, le glacier, l'aurore et la composition sont les mêmes en Low.

const ICE_TEX := "res://assets/arenas/alaska_glace.webp"      # fissures de la glace fragile
const K_FAR := 0
const K_NEAR := 1                              # variante 1 pour la paroi sud, 2 pour le paddock, 3 pour le refuge, 4 pour le pont
const K_ROCK := 9                              # rochers de l'aire : variante 0 à facettes (Low, Standard), 1 détaillée (High et au-delà)
const K_LIT := 2
const K_TREE := 3
const K_TREE_FAR := 4
const K_INST := 5
const K_SPRITE := 6
const K_PANEL := 7
const K_ADD := 8
## Par niveau de qualité (Low, Standard, High, xHigh) : sapins détaillés jusqu'à cette distance de la barrière (m),
## part des sapins lointains gardée, nombre de flocons.
const TREE_NEAR := [14.0, 35.0, 60.0, 200.0]
const TREE_KEEP := [0.62, 0.82, 1.0, 1.0]
## Sapins à branches séparées (variantes 4 à 7 du fichier, High et au-delà) : ceux de l'aire, et ceux des alentours
## jusqu'à cette distance de la barrière (m).
const TREE_HERO := [0.0, 0.0, 14.0, 35.0]
const FLAKES := [2400, 5200, 9000, 13000]      # flocons au plus fort des chutes de neige ; un sur quatre par temps clair
## Lumière du lointain, en couleur affichée : crépuscule polaire, puis nuit polaire.
const LIGHT := [{
	"amb_sky": Vector3(0.44, 0.50, 0.70), "amb_gnd": Vector3(0.26, 0.30, 0.46), "moon_c": Vector3(0.36, 0.40, 0.46),
	"twi_c": Vector3(0.62, 0.27, 0.25), "aur_c": Vector3(0.0, 0.0, 0.0), "haze_k": 0.0011, "aurora_k": 0.8,
}, {
	"amb_sky": Vector3(0.15, 0.21, 0.36), "amb_gnd": Vector3(0.09, 0.12, 0.22), "moon_c": Vector3(0.34, 0.40, 0.50),
	"twi_c": Vector3(0.0, 0.0, 0.0), "aur_c": Vector3(0.03, 0.10, 0.07), "haze_k": 0.0012, "aurora_k": 1.0,
}]

var decor: ArenaDecor
var _cliff_color: Texture2D
var _ice_depth: Texture2D
var _bank_tex: Texture2D
var _far_mats: Array[ShaderMaterial] = []
var _flakes: ShaderMaterial
var _add_mats: Array[ShaderMaterial] = []     # lumières ajoutées à l'image (lampes, halos, flocons)
var _post := -1.0
var _compat := RenderingServer.get_current_rendering_method() == "gl_compatibility"
var _beam: ShaderMaterial
var _tree_mats: Array[ShaderMaterial] = []
var _tw := true
## Rubalise, fissures et trous de la glace fragile.
var thin: AlaskaThin


func _init(p_decor: ArenaDecor) -> void:
	decor = p_decor


func _ready() -> void:
	for m: Array in AlaskaData.MASTS:
		decor.flood_points.append(Vector3(m[0], decor.arena.height_at(m[0], m[1]) + m[2], m[1]))
	var ql: int = Quality.level()
	var raw: PackedByteArray = Marshalls.base64_to_raw(load("res://assets/arenas/alaska_decor_data.gd").B64)
	raw = raw.decompress_dynamic(-1, FileAccess.COMPRESSION_GZIP)
	if raw.size() < 8 or raw.slice(0, 4).get_string_from_ascii() != "AKD1":
		push_error("Alaska : décor illisible")
		return
	var near_mat := ArenaDecor.std()
	near_mat.vertex_color_use_as_albedo = true
	near_mat.roughness = 0.9
	near_mat.metallic_specular = 0.3
	var lit_mat := ShaderMaterial.new()
	lit_mat.shader = preload("res://shaders/alaska_lit.gdshader")
	var add_mat := ShaderMaterial.new()
	add_mat.shader = preload("res://shaders/alaska_glow.gdshader")
	add_mat.set_shader_parameter("mode", 0)
	_add_mats.append(add_mat)
	var panel_mat := ArenaDecor.std()
	panel_mat.albedo_texture = load("res://assets/arenas/alaska_atlas.webp")
	panel_mat.roughness = 0.8
	panel_mat.emission_enabled = true
	panel_mat.emission_texture = panel_mat.albedo_texture
	panel_mat.emission_energy_multiplier = 0.12
	var world_mat: Material = near_mat
	var bark_scan: Texture2D
	var wall: Material = near_mat
	var fleet: Material = near_mat
	var lodge: Material = near_mat
	var bridge: Material = near_mat
	var detailed := ql >= 2 and not Quality._phone() and not Phone.app()
	_bank_tex = _detail_map("bank_hd" if detailed else "bank")
	decor.arena.ground_mat.set_shader_parameter("bank_tex", _bank_tex)
	if detailed:
		bark_scan = _detail_map("fir_diff")
		var wood_bark := ShaderMaterial.new()
		wood_bark.shader = preload("res://shaders/alaska_ouvrage.gdshader")
		wood_bark.set_shader_parameter("fir_bark", bark_scan)
		world_mat = wood_bark
		_ice_depth = _detail_map("depth")
		decor.arena.ground_mat.set_shader_parameter("ice_depth_map", _ice_depth)
		decor.arena.ground_mat.set_shader_parameter("depth_enabled", true)
		var scan := ShaderMaterial.new()
		scan.shader = preload("res://shaders/alaska_cliff.gdshader")
		_cliff_color = _detail_map("cliff_color")
		decor.arena.ground_mat.set_shader_parameter("cliff_color", _cliff_color)
		scan.set_shader_parameter("cliff_color", _cliff_color)
		scan.set_shader_parameter("cliff_normal", _detail_map("cliff_normal"))
		scan.set_shader_parameter("cliff_ao", _detail_map("cliff_ao"))
		_tree_mats.append(scan)   # neige fraîche
		wall = scan
		var satin := ShaderMaterial.new()
		satin.shader = preload("res://shaders/alaska_fleet.gdshader")
		_tree_mats.append(satin)
		fleet = satin
		var wood := ShaderMaterial.new()
		wood.shader = preload("res://shaders/alaska_lodge.gdshader")
		_tree_mats.append(wood)
		lodge = wood
		var span := ShaderMaterial.new()
		span.shader = preload("res://shaders/alaska_bridge.gdshader")
		_tree_mats.append(span)
		bridge = span
	var far_mat := _far_material(0.0)
	var tree_far_mat := _far_material(1.0 if ql >= 1 else 0.0)
	var tree_mat := ShaderMaterial.new()
	tree_mat.shader = preload("res://shaders/alaska_tree.gdshader")
	tree_mat.set_shader_parameter("sway", 1.0 if ql >= 1 else 0.0)
	_tree_mats.append(tree_mat)
	var rock_mat := ShaderMaterial.new()
	rock_mat.shader = preload("res://shaders/alaska_rock.gdshader")
	_tree_mats.append(rock_mat)                 # reçoit la neige fraîche comme les sapins (set_snow)
	var trees: Array[ArrayMesh] = []
	trees.resize(12)    # 0..3 simples, 4..7 forêt, 8..11 piste avec aiguilles
	var trees_far: Array[ArrayMesh] = [null, null]
	var inst := {}
	var n: int = raw.decode_u32(4)
	var o := 8
	for _k in n:
		var kind: int = raw.decode_u8(o)
		var lod: int = raw.decode_u8(o + 1)
		var sc: float = 1.0 / float(1 << raw.decode_u8(o + 2))
		var variant: int = raw.decode_u8(o + 3)
		var nv: int = raw.decode_u32(o + 4)
		var ni: int = raw.decode_u32(o + 8)
		var op := o + 16
		var on := op + nv * 6
		var oc := on + nv * 3 + ((nv * 3) & 1)
		var oe := oc + nv * 4
		var oi := oe + nv + (nv & 1)
		o = oi + ni * 2
		var fir := kind == K_TREE and variant >= 8
		if ((fir or (kind == K_FAR and variant > 0)) and not detailed) or lod > ql or (kind == K_ROCK and variant == 0 and ql >= 2):
			continue
		if kind == K_INST or kind == K_SPRITE:
			inst[kind] = [raw, op, on, oc, oe, nv, sc]
			continue
		var layered := kind == K_NEAR and variant in [2, 3, 4]
		var decor_detail := kind == K_NEAR and variant == 0 and lod == 1
		if layered or (decor_detail and not detailed):
			# e = 8 × niveau minimal + matière. Le premier indice de chaque
			# couche pointe vers son premier sommet. Conserver un seul dessin.
			var limit := 8 if decor_detail else 8 * (1 + (ql if detailed else mini(ql, 1)))
			for j in range(0, ni, 3):
				var first := raw.decode_u16(oi + j * 2)
				if raw[oe + first] >= limit:
					nv = first
					ni = j
					break
		var pos := PackedVector3Array()
		pos.resize(nv)
		for i in nv:
			pos[i] = _p3(raw, op, i) * sc
		var nor := PackedVector3Array()
		nor.resize(nv)
		for i in nv:
			nor[i] = Vector3(raw.decode_s8(on + i * 3), raw.decode_s8(on + i * 3 + 1), raw.decode_s8(on + i * 3 + 2)) / 127.0
		var arr: Array = []
		arr.resize(Mesh.ARRAY_MAX)
		arr[Mesh.ARRAY_VERTEX] = pos
		arr[Mesh.ARRAY_NORMAL] = nor
		arr[Mesh.ARRAY_INDEX] = _tris(raw, oi, ni)
		if kind == K_PANEL or fir:
			var uv := PackedVector2Array()
			uv.resize(nv)
			for i in nv:
				uv[i] = Vector2(raw.decode_u8(oc + i * 4) * 256 + raw.decode_u8(oc + i * 4 + 1), raw.decode_u8(oc + i * 4 + 2) * 256 + raw.decode_u8(oc + i * 4 + 3)) / 65535.0
			arr[Mesh.ARRAY_TEX_UV] = uv
			if fir:
				var layers := PackedVector2Array()
				layers.resize(nv)
				for i in nv:
					layers[i] = Vector2(raw.decode_u8(oe + i), 0.0)
				arr[Mesh.ARRAY_TEX_UV2] = layers
		else:
			var col := PackedColorArray()
			col.resize(nv)
			# StandardMaterial3D : couleurs de sommets linéaires (voir Quality.srgb_colors). Les rochers détaillés ont leur
			# shader, qui fait la conversion lui-même.
			var lin := kind == K_NEAR or (kind == K_ROCK and variant == 0)
			for i in nv:
				var c := Color(raw.decode_u8(oc + i * 4) / 255.0, raw.decode_u8(oc + i * 4 + 1) / 255.0, raw.decode_u8(oc + i * 4 + 2) / 255.0, raw.decode_u8(oc + i * 4 + 3) / 255.0)
				col[i] = c.srgb_to_linear() if lin else c
			arr[Mesh.ARRAY_COLOR] = col
			if kind == K_NEAR and detailed and (layered or variant == 0):
				var parts := PackedVector2Array()
				parts.resize(nv)
				for i in nv:
					parts[i] = Vector2(raw[oe + i] & 7, 0)
				arr[Mesh.ARRAY_TEX_UV] = parts
			elif kind == K_FAR:
				var uv := PackedVector2Array()
				uv.resize(nv)
				for i in nv:
					var e: int = raw.decode_u8(oe + i)
					uv[i] = Vector2(float(e >> 4) / 15.0, float(e & 15))
				arr[Mesh.ARRAY_TEX_UV] = uv
			elif kind == K_TREE_FAR or kind == K_TREE:      # matière 4 (sapin) quand le shader du lointain les dessine
				var uv := PackedVector2Array()
				uv.resize(nv)
				uv.fill(Vector2(0.0, 4.0))
				arr[Mesh.ARRAY_TEX_UV] = uv
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
		if kind == K_TREE:
			trees[variant] = mesh
			continue
		if kind == K_TREE_FAR:
			trees_far[variant] = mesh
			continue
		var mi := MeshInstance3D.new()
		mi.mesh = mesh
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if kind == K_NEAR or kind == K_ROCK else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		match kind:
			K_FAR:
				mi.material_override = far_mat
				if variant == 3:
					mi.visibility_range_end = 124.0
			K_NEAR:
				mi.material_override = [world_mat, wall, fleet, lodge, bridge][variant]
			K_ROCK:
				mi.material_override = rock_mat if variant == 1 else near_mat
			K_LIT:
				mi.material_override = lit_mat
			K_ADD:
				mi.material_override = add_mat
			K_PANEL:
				mi.material_override = panel_mat
		add_child(mi)
	if inst.has(K_INST):
		if trees[8] != null:
			tree_mat.shader = preload("res://shaders/alaska_fir.gdshader")
			tree_mat.set_shader_parameter("fir_twigs", _detail_map("fir_twigs"))
			tree_mat.set_shader_parameter("fir_bark", bark_scan)
			tree_mat.set_shader_parameter("fir_grain", _detail_map("fir_nor_gl"))
		_trees(inst[K_INST], trees, trees_far, tree_mat, tree_far_mat, ql)
	if inst.has(K_SPRITE):
		_sprites(inst[K_SPRITE])
	_build_flakes(FLAKES[ql], ql >= 2 and not Quality._phone() and not Phone.app())
	thin = AlaskaThin.new(self)
	add_child(thin)
	set_time(_tw)


static func _p3(raw: PackedByteArray, o: int, i: int) -> Vector3:
	return Vector3(raw.decode_s16(o + i * 6), raw.decode_s16(o + i * 6 + 2), raw.decode_s16(o + i * 6 + 4))


## Indices des triangles. Le fichier les donne dans le sens trigonométrique vu de l'extérieur (three.js) ; Godot
## attend le sens horaire : deux sommets de chaque triangle sont échangés.
static func _tris(raw: PackedByteArray, o: int, n: int) -> PackedInt32Array:
	var out := PackedInt32Array()
	out.resize(n)
	for i in range(0, n, 3):
		out[i] = raw.decode_u16(o + i * 2)
		out[i + 1] = raw.decode_u16(o + i * 2 + 4)
		out[i + 2] = raw.decode_u16(o + i * 2 + 2)
	return out


## Éviter le scintillement des strates avec l’import par défaut sans mipmaps.
static func _detail_map(channel: String) -> Texture2D:
	var tex := load("res://assets/arenas/alaska_" + channel + ".webp") as Texture2D
	var img := tex.get_image()
	if img == null or img.has_mipmaps():
		return tex
	if img.is_compressed():
		img.decompress()
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)


func _far_material(sway: float) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/alaska_far.gdshader")
	m.set_shader_parameter("bank_tex", _bank_tex)
	if _cliff_color:
		m.set_shader_parameter("cliff_color", _cliff_color)
		m.set_shader_parameter("scan_rock", true)
		m.set_shader_parameter("ice_depth_map", _ice_depth)
	m.set_shader_parameter("moon_dir", AlaskaData.MOON)
	m.set_shader_parameter("q_lv", Quality.level())
	m.set_shader_parameter("sway", sway)
	m.set_shader_parameter("ice_tex", load(ICE_TEX))
	_far_mats.append(m)
	return m


## Matériau de la glace brisée et des fissures (AlaskaThin) : mêmes lumières que le lointain.
func add_far_mat(m: ShaderMaterial) -> void:
	m.set_shader_parameter("moon_dir", AlaskaData.MOON)
	m.set_shader_parameter("q_lv", Quality.level())
	m.set_shader_parameter("ice_tex", load(ICE_TEX))
	_far_mats.append(m)


## Crépuscule polaire (tw) ou nuit polaire : lumière du lointain et brume de la couleur de l'horizon (Weather).
func set_time(tw: bool) -> void:
	_tw = tw
	var l: Dictionary = LIGHT[0 if tw else 1]
	var hz: Color = Backdrop.SKIES["polar" if tw else "polar_n"]
	for m in _far_mats:
		for k: String in l:
			m.set_shader_parameter(k, l[k])
		m.set_shader_parameter("haze", Vector3(hz.r, hz.g, hz.b))
	if _flakes:
		_flakes.set_shader_parameter("base", 0.11 if tw else 0.08)


## Chutes de neige (Weather.snow, 0 à 1) : flocons serrés, neige fraîche sur le lointain et les sapins, brume hz plus proche.
func set_snow(s: float, hz: Color) -> void:
	var l: Dictionary = LIGHT[0 if _tw else 1]
	for m in _far_mats:
		m.set_shader_parameter("fresh", s)
		m.set_shader_parameter("haze", Vector3(hz.r, hz.g, hz.b))
		m.set_shader_parameter("haze_k", lerpf(float(l["haze_k"]), 0.0036, s))
		m.set_shader_parameter("aurora_k", float(l["aurora_k"]) * (1.0 - 0.5 * s))
	for m in _tree_mats:
		m.set_shader_parameter("fresh", s)
	if _flakes:
		_flakes.set_shader_parameter("fall", s)


## Sapins : ceux de l'aire (classe 0) avec la lumière du moteur et des ombres ; ceux des alentours avec le shader
## du lointain, détaillés près de la barrière, simplifiés au-delà.
func _trees(d: Array, trees: Array[ArrayMesh], trees_far: Array[ArrayMesh], tree_mat: ShaderMaterial, far_mat: ShaderMaterial, ql: int) -> void:
	var raw: PackedByteArray = d[0]
	var sc: float = d[6]
	var lists: Array = [[], [], [], [], [], [], [], [], [], [], [], [], [], []]      # 0 à 3 : aire ; 4 à 7 : alentours détaillés ; 8, 9 : simplifiés ; 10 à 13 : alentours, branches séparées
	for i: int in d[5]:
		var variant: int = raw.decode_s8(d[2] + i * 3)
		var yaw: float = raw.decode_s8(d[2] + i * 3 + 1) / 126.0 * TAU
		var rank: float = raw.decode_s8(d[2] + i * 3 + 2) / 126.0
		var size: float = raw.decode_u8(d[3] + i * 4) / 64.0
		var dist: float = raw.decode_u8(d[3] + i * 4 + 1) * 0.5
		var cls: int = raw.decode_u8(d[3] + i * 4 + 2)
		var t := Transform3D(Basis(Vector3.UP, yaw).scaled(Vector3(size, size, size)), _p3(raw, d[1], i) * sc)
		if cls == 0:
			lists[variant & 3].append(t)
		elif cls == 1 and dist < TREE_HERO[ql] and trees[4 + (variant & 3)] != null:
			lists[10 + (variant & 3)].append(t)
		elif cls == 1 and dist < TREE_NEAR[ql]:
			lists[4 + (variant & 3)].append(t)
		elif cls == 1 or rank < TREE_KEEP[ql]:
			lists[8 + (variant & 1)].append(t)
	for k in lists.size():
		var l: Array = lists[k]
		if l.is_empty():
			continue
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		if k < 4:
			mm.mesh = trees[8 + k] if trees[8 + k] != null else trees[4 + k] if trees[4 + k] != null else trees[k]
		elif k < 8:
			mm.mesh = trees[k & 3]
		else:
			mm.mesh = trees_far[k - 8] if k < 10 else trees[k - 6]
		mm.instance_count = l.size()
		for i in l.size():
			mm.set_instance_transform(i, l[i])
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.material_override = tree_mat if k < 4 else far_mat
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if k < 4 else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)


## Matériau des faisceaux des projecteurs (weather.gd) : celui du stade, noir affiché retranché comme les autres
## lumières ajoutées de l'arène (paramètre post).
func beam_mat() -> ShaderMaterial:
	if _beam == null:
		_beam = Backdrop.beam_material().duplicate() as ShaderMaterial
		_add_mats.append(_beam)
		_post = -1.0
	return _beam


## Halos : un carré face à la caméra par lampe (taille et nature dans les données de l'instance).
func _sprites(d: Array) -> void:
	var raw: PackedByteArray = d[0]
	var sc: float = d[6]
	var quad := ArrayMesh.new()
	var arr: Array = []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3.ZERO, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO])
	arr[Mesh.ARRAY_TEX_UV] = PackedVector2Array([Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)])
	arr[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 0, 2, 3])
	quad.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.use_custom_data = true
	mm.mesh = quad
	mm.instance_count = d[5]
	for i: int in d[5]:
		mm.set_instance_transform(i, Transform3D(Basis.IDENTITY, _p3(raw, d[1], i) * sc))
		mm.set_instance_color(i, Color(raw.decode_u8(d[3] + i * 4) / 255.0, raw.decode_u8(d[3] + i * 4 + 1) / 255.0, raw.decode_u8(d[3] + i * 4 + 2) / 255.0))
		mm.set_instance_custom_data(i, Color(raw.decode_u8(d[3] + i * 4 + 3) / 8.0, float(raw.decode_u8(d[4] + i)), 0.0, 0.0))
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/alaska_glow.gdshader")
	mat.set_shader_parameter("mode", 1)
	mat.set_shader_parameter("gain", 0.55)
	_add_mats.append(mat)
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.extra_cull_margin = 16.0
	mi.custom_aabb = AABB(Vector3(-520.0, -10.0, -520.0), Vector3(1040.0, 400.0, 1040.0))
	add_child(mi)


## Flocons dans une boîte autour de la caméra ; en High, une part du même lot dérive au sol.
func _build_flakes(n: int, spindrift: bool) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 1907
	var pos := PackedVector3Array()
	var uv := PackedVector2Array()
	var uv2 := PackedVector2Array()
	var idx := PackedInt32Array()
	for i in n:
		var p := Vector3(rng.randf(), rng.randf(), rng.randf())
		var s := Vector2(rng.randf_range(0.016, 0.034), rng.randf())
		if spindrift and i % 6 == 0:
			var j := int(i / 6.0) % AlaskaData.DRIFT.size()
			var center: Array = AlaskaData.DRIFT[j]
			var travel := AlaskaData.DRIFT_TRAVEL * 0.5
			var x := float(center[0]) + (p.x - 0.5) * 4.0
			var z := float(center[1]) + (p.z - 0.5) * 3.2
			var y0 := decor.arena.height_at(x - travel.x, z - travel.y)
			var y1 := decor.arena.height_at(x + travel.x, z + travel.y)
			p = Vector3(x, (y0 + y1) * 0.5, z)
			s.x = -1.0 - (y1 - y0)             # UV2.x négatif : dénivelé du parcours, au lieu de la taille
		for c: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]:
			pos.append(p)
			uv.append(c)
			uv2.append(s)
		idx.append_array(PackedInt32Array([i * 4, i * 4 + 1, i * 4 + 2, i * 4, i * 4 + 2, i * 4 + 3]))
	var arr: Array = []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = pos
	arr[Mesh.ARRAY_TEX_UV] = uv
	arr[Mesh.ARRAY_TEX_UV2] = uv2
	arr[Mesh.ARRAY_INDEX] = idx
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	_flakes = ShaderMaterial.new()
	_flakes.shader = preload("res://shaders/alaska_flakes.gdshader")
	_flakes.set_shader_parameter("drift_travel", AlaskaData.DRIFT_TRAVEL)
	var masts: Array[Vector4] = []
	for p: Vector3 in decor.flood_points:
		masts.append(Vector4(p.x, p.y, p.z, 0.0))
	_flakes.set_shader_parameter("masts", masts)
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = _flakes
	_add_mats.append(_flakes)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.custom_aabb = AABB(Vector3(-1000.0, -100.0, -1000.0), Vector3(2000.0, 600.0, 2000.0))
	add_child(mi)


## Les flocons s'allument dans les phares de la voiture suivie par la caméra.
func _process(_dt: float) -> void:
	# Lumières ajoutées (shaders/inc/alaska_ajout.gdshaderinc) : l'image est convertie après le mélange en Mobile et
	# en Forward+ ; en Compatibilité, seulement si la 3D passe par un tampon intermédiaire (résolution 3D réduite :
	# Low, vue aérienne).
	var post := 0.0 if _compat and is_equal_approx(get_viewport().scaling_3d_scale, 1.0) else 1.0
	if post != _post:
		_post = post
		for am in _add_mats:
			am.set_shader_parameter("post", post)
	if _flakes == null:
		return
	var cam := get_viewport().get_camera_3d() as CarCamera
	var car: Car = cam.target if cam else null
	if car == null or not is_instance_valid(car) or not car.alive:
		_flakes.set_shader_parameter("head", Vector4.ZERO)
		return
	var f: Vector3 = car.global_basis.z
	var p: Vector3 = car.global_position + f * 1.6 + Vector3(0.0, 0.7, 0.0)
	_flakes.set_shader_parameter("head", Vector4(p.x, p.y, p.z, 1.0))
	_flakes.set_shader_parameter("head_dir", f.normalized())
