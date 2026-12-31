class_name CityDecor
extends Node3D
## Arène City, « Le dernier rayon » : un quartier ancien au crépuscule, après l'averse. Construit le décor décrit
## par CityData.DECOR (généré par tools/gen_city.py, le même que docs/maps/city.json du jeu web) :
## - "body" : corps des immeubles (boîtes mates qui projettent une ombre) ;
## - "bm" : boîtes mates (corniches, bandeaux, balcons, cheminées, toits plats, bordures) ;
## - "bs" : boîtes satinées (vitrines, ferronneries, tôle peinte) qui accrochent la lumière ;
## - "bg" : vitrines éclairées et marquise du cinéma ;
## - "bn" : lanternes ;
## - "quad" : travées des façades, tuiles de l'atlas city_fac (tools/gen_city_facade.py), teintées ;
## - "roof" : toits à deux pans ; "awn" : stores en toile (l'un d'eux bouge un peu) ;
## - "cyl" : fûts ; "tree" : arbres d'alignement ; "car" : véhicules garés ; "lamp" : lanternes.
## - "smoke" : cheminées qui fument (x, y du sommet, z).
## Formats : voir tools/gen_city.py (classe Decor). Les collisions (îlots, obstacles fixes) sont
## dans Arena._build_blocks : ce script ne pose que de l'image.
## Lumières du soir : la flaque de chaque lanterne est peinte dans le sol (canal B de city_rt.webp, gen_ground.py),
## son halo et son reflet sur la chaussée mouillée sont dans city_lamp.gdshader, à tous les niveaux.
## Qualité : tout tient en une quinzaine de commandes de dessin, les mêmes en Low. À partir de High : de vraies
## lumières chaudes devant les vitrines et le cinéma, pour les façades et les voitures.

const FAC_A := "res://assets/textures/city_fac_a.jpg"
const FAC_E := "res://assets/textures/city_fac_e.jpg"

var decor: ArenaDecor
var _fac: StandardMaterial3D
var _awn_mat: ShaderMaterial
var _glow_mat: ShaderMaterial          # vitrines et marquise : ampoules qui courent (Standard et plus)
var _fumees: Array[ShaderMaterial] = []
var _t := 0.0


func _init(p_decor: ArenaDecor) -> void:
	decor = p_decor
	name = "Quartier"


func _ready() -> void:
	var d: Dictionary = CityData.DECOR
	var wall := ArenaDecor.grime(0xffffff, 0.92, 0.5, 0.2, 0.45, false, true)
	wall.render_priority = 1      # après les façades : le mur caché derrière elles échoue au test de profondeur
	_boxes(_f(d, "body"), wall, true)
	_boxes(_f(d, "bm"), wall, false)
	var satin := ArenaDecor.std()
	satin.vertex_color_use_as_albedo = true
	satin.roughness = 0.22
	satin.metallic = 0.35
	_boxes(_f(d, "bs"), satin, false)
	var glow := ShaderMaterial.new()
	glow.shader = preload("res://shaders/city_shop.gdshader")
	if Quality.level() > 0:
		glow.set_shader_parameter("anime", true)
		_glow_mat = glow
	_boxes(_f(d, "bg"), glow, false)
	var lamp := ArenaDecor.std()
	lamp.vertex_color_use_as_albedo = true
	lamp.emission_enabled = true
	lamp.emission = Color(1.0, 0.8, 0.5)
	lamp.emission_energy_multiplier = 3.2
	lamp.roughness = 0.3
	_boxes(_f(d, "bn"), lamp, false)
	_facades(_f(d, "quad"))
	_roofs(_f(d, "roof"))
	_awnings(_f(d, "awn"))
	_cylinders(_f(d, "cyl"))
	if Quality.level() > 0 and not Quality._phone():
		_tree_cards(_f(d, "tree"), _f(d, "leaf"))
	else:
		_trees(_f(d, "tree"), _f(d, "leaf"))
	_smoke(_f(d, "smoke"))
	_cars(_f(d, "car"))
	_lamps(_f(d, "lamp"))
	_glows(_f(d, "lamp"))


static func _f(d: Dictionary, k: String) -> PackedFloat32Array:
	return PackedFloat32Array(d.get(k, []))


func _process(dt: float) -> void:
	_t += dt
	if _awn_mat:
		_awn_mat.set_shader_parameter("t", _t)
	if _glow_mat:
		_glow_mat.set_shader_parameter("t", _t)
	for m: ShaderMaterial in _fumees:
		m.set_shader_parameter("t", _t)


func _mmi(mesh: Mesh, m: Material, n: int, cast: bool, colors := true, custom := false) -> MultiMesh:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = colors
	mm.use_custom_data = custom
	mm.mesh = mesh
	mm.instance_count = n
	var mi := MultiMeshInstance3D.new()
	mi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	mi.multimesh = mm
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if cast else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	return mm


static func _col(a: PackedFloat32Array, i: int) -> Color:
	return Color(a[i], a[i + 1], a[i + 2]).srgb_to_linear()


## Boîtes : x, y, z, largeur, hauteur, profondeur, lacet, tangage, r, g, b.
func _boxes(a: PackedFloat32Array, m: Material, cast: bool) -> void:
	var n := a.size() / 11
	if n == 0:
		return
	var mm := _mmi(BoxMesh.new(), m, n, cast)
	for k in n:
		var i := k * 11
		var b := Basis(Vector3.UP, a[i + 6]) * Basis(Vector3.RIGHT, a[i + 7])
		mm.set_instance_transform(k, Transform3D(b.scaled_local(Vector3(a[i + 3], a[i + 4], a[i + 5])), Vector3(a[i], a[i + 1], a[i + 2])))
		mm.set_instance_color(k, _col(a, i + 8))


## Atlas de couleur des façades. Matières usées (« _a_u ») quand l'arène en a, dès Standard (dès High sur téléphone) ;
## sinon l'image d'origine. En 4096 pixels pour le préréglage PC. Même choix que tx() dans docs/index.html.
static func atlas(p: String) -> Texture2D:
	var f := p.get_file()
	var u := f.replace("_a.jpg", "_a_u.jpg")
	if usee(p):
		var g := u.replace("_u.jpg", "_u4k.jpg")
		return Tribune.tex(g if Quality.pc() and ResourceLoader.exists("res://assets/textures/" + g) else u)
	f = f.replace("_a.jpg", "_a4k.jpg")
	return Tribune.tex(f) if Quality.pc() and ResourceLoader.exists("res://assets/textures/" + f) else load(p)


## Vrai si l'arène lit ses matières usées.
static func usee(p: String) -> bool:
	return Quality.value("tx") >= (2 if Quality.mobile() else 1) and ResourceLoader.exists(p.replace("_a.jpg", "_a_u.jpg"))


## Travées : x, y, z, lacet, largeur, hauteur, u0, v0, u1, v1, r, g, b. Un seul maillage, un seul matériau.
## tex_a, tex_e : atlas de couleur et de lumière (celui de City par défaut ; SkateDecor passe le sien).
func _facades(a: PackedFloat32Array, tex_a := FAC_A, tex_e := FAC_E) -> void:
	var n := a.size() / 13
	if n == 0:
		return
	var v := PackedVector3Array()
	var nr := PackedVector3Array()
	var uv := PackedVector2Array()
	var col := PackedColorArray()
	for k in n:
		var i := k * 13
		var b := Basis(Vector3.UP, a[i + 3])
		var o := Vector3(a[i], a[i + 1], a[i + 2])
		var rx := b.x * a[i + 4] * 0.5
		var uy := Vector3(0.0, a[i + 5] * 0.5, 0.0)
		var c := _col(a, i + 10)
		# Deux triangles, sens horaire vu de la rue (la façade regarde +z local).
		for q in [[-1, 1], [1, 1], [1, -1], [-1, 1], [1, -1], [-1, -1]]:
			v.append(o + rx * q[0] + uy * q[1])
			nr.append(b.z)
			uv.append(Vector2(a[i + 6] if q[0] < 0 else a[i + 8], a[i + 7] if q[1] > 0 else a[i + 9]))
			col.append(c)
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_NORMAL] = nr
	arr[Mesh.ARRAY_TEX_UV] = uv
	arr[Mesh.ARRAY_COLOR] = col
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	_fac = ArenaDecor.std()
	_fac.vertex_color_use_as_albedo = true
	_fac.roughness = 0.9
	_fac.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	if ResourceLoader.exists(tex_a):
		_fac.albedo_texture = atlas(tex_a)
		_fac.emission_enabled = true
		_fac.emission_texture = load(tex_e)
		_fac.emission_energy_multiplier = 1.5
	var mi := MeshInstance3D.new()
	mi.name = "Facades"
	mi.mesh = mesh
	mi.material_override = _fac
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)


## Toits à deux pans : x, y (égout), z, longueur, profondeur, hauteur du faîte, lacet, r, g, b.
func _roofs(a: PackedFloat32Array) -> void:
	var n := a.size() / 10
	if n == 0:
		return
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var P: Array[Vector3] = [Vector3(-0.5, 0, 0.5), Vector3(0.5, 0, 0.5), Vector3(0.5, 0, -0.5), Vector3(-0.5, 0, -0.5), Vector3(-0.5, 1, 0), Vector3(0.5, 1, 0)]
	for f in [[0, 4, 5], [0, 5, 1], [2, 5, 4], [2, 4, 3], [0, 3, 4], [1, 5, 2]]:
		var nn: Vector3 = (P[f[2]] - P[f[0]]).cross(P[f[1]] - P[f[0]]).normalized()
		for i in f:
			st.set_normal(nn)
			st.add_vertex(P[i])
	var mm := _mmi(st.commit(), ArenaDecor.grime(0xffffff, 0.85, 1.4, 0.3, 0.0, true, true), n, true)
	for k in n:
		var i := k * 10
		var b := Basis(Vector3.UP, a[i + 6]).scaled_local(Vector3(a[i + 3], a[i + 5], a[i + 4]))
		mm.set_instance_transform(k, Transform3D(b, Vector3(a[i], a[i + 1], a[i + 2])))
		mm.set_instance_color(k, _col(a, i + 7))


## Stores en toile : x, y, z (bord haut, contre la façade), largeur, avancée, lacet, r, g, b, phase.
## Un rectangle incliné à deux faces et son lambrequin ; le vent soulève un peu le bord libre.
func _awnings(a: PackedFloat32Array) -> void:
	var n := a.size() / 10
	if n == 0:
		return
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var top := [Vector3(-0.5, 0.0, 0.0), Vector3(0.5, 0.0, 0.0), Vector3(0.5, -0.36, 1.0), Vector3(-0.5, -0.36, 1.0)]
	var val := [top[3], top[2], top[2] + Vector3(0, -0.14, 0), top[3] + Vector3(0, -0.14, 0)]
	for quad: Array in [top, val]:
		var nn: Vector3 = (quad[2] - quad[0]).cross(quad[1] - quad[0]).normalized()
		for i in [0, 1, 2, 0, 2, 3]:
			st.set_normal(nn)
			st.set_uv(Vector2(quad[i].x + 0.5, quad[i].z))
			st.add_vertex(quad[i])
	_awn_mat = ShaderMaterial.new()
	_awn_mat.shader = preload("res://shaders/city_awning.gdshader")
	var mm := _mmi(st.commit(), _awn_mat, n, false, true, true)
	for k in n:
		var i := k * 10
		var b := Basis(Vector3.UP, a[i + 5]).scaled_local(Vector3(a[i + 3], a[i + 4], a[i + 4]))
		mm.set_instance_transform(k, Transform3D(b, Vector3(a[i], a[i + 1], a[i + 2])))
		mm.set_instance_color(k, _col(a, i + 6))
		# Un store sur sept bouge (les autres sont tendus) : le mouvement reste une exception.
		mm.set_instance_custom_data(k, Color(a[i + 9], 1.0 if k % 7 == 3 else 0.0, 0.0, 0.0))


## Fûts : x, y (centre), z, rayon, hauteur, r, g, b.
func _cylinders(a: PackedFloat32Array) -> void:
	var n := a.size() / 8
	if n == 0:
		return
	var cm := CylinderMesh.new()
	cm.top_radius = 1.0
	cm.bottom_radius = 1.0
	cm.height = 1.0
	cm.radial_segments = 8
	cm.rings = 1
	var m := ArenaDecor.std()
	m.vertex_color_use_as_albedo = true
	m.roughness = 0.7
	var mm := _mmi(cm, m, n, true)
	for k in n:
		var i := k * 8
		mm.set_instance_transform(k, Transform3D(Basis().scaled(Vector3(a[i + 3], a[i + 4], a[i + 3])), Vector3(a[i], a[i + 1], a[i + 2])))
		mm.set_instance_color(k, _col(a, i + 5))


## Standard et plus sur ordinateur : les feuillus rendus dans Blender de la Clairière (Arbres), à la taille des arbres
## d'alignement ; ils sont au bord de la chaussée, donc en pleine définition. Low et téléphones gardent troncs et
## boules (aucune image de plus). Le tronc reste l'obstacle fixe de CityData.FIXED. Même choix que cityBuild
## dans docs/index.html.
func _tree_cards(a: PackedFloat32Array, lf: PackedFloat32Array) -> void:
	var l: Array = []
	for k in a.size() / 4:
		var i := k * 4
		l.append([a[i], a[i + 1], a[i + 2], (a[i + 3] + lf[k * 21 + 3] * 1.9) / 8.0, [4, 5, 7][k % 3], fmod(k * 0.618, 1.0)])
	decor.arbres = Arbres.new(l, false, true)
	decor.add_child(decor.arbres)
	for m in decor.arbres.materials():
		decor._time_mats.append(m)
		decor._wind_mats.append(m)


## Fumée de quelques cheminées (Standard et plus) : x, y du sommet, z. Plans tournés vers la caméra par le shader
## (shaders/fumee.gdshader, celui du Parking), teinte du crépuscule. Mêmes cotes que le jeu web.
func _smoke(a: PackedFloat32Array) -> void:
	if Quality.level() == 0 or a.is_empty():
		return
	var q := QuadMesh.new()
	q.size = Vector2(5.0, 11.0)
	q.center_offset = Vector3(0.0, 5.5, 0.0)
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/fumee.gdshader")
	m.set_shader_parameter("k", 0.55)
	m.set_shader_parameter("a", 0.5)
	m.set_shader_parameter("carte", true)
	m.set_shader_parameter("taille", q.size)
	m.set_shader_parameter("teinte", Vector3(0.4, 0.34, 0.34))
	_fumees.append(m)
	for i in range(0, a.size(), 3):
		var mi := MeshInstance3D.new()
		mi.mesh = q
		mi.material_override = m
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.position = Vector3(a[i], a[i + 1] - 0.3, a[i + 2])
		mi.extra_cull_margin = 6.0
		add_child(mi)


## Arbres d'alignement. Troncs : x, y, z, hauteur. Feuillage : x, y, z, taille, r, g, b (trois masses
## par arbre, tirées par le générateur : les mêmes sur le Web) ; il se balance en High.
func _trees(a: PackedFloat32Array, lf: PackedFloat32Array) -> void:
	var n := a.size() / 4
	if n == 0:
		return
	var trunk := CylinderMesh.new()
	trunk.top_radius = 0.2
	trunk.bottom_radius = 0.3
	trunk.height = 1.0
	trunk.radial_segments = 7
	trunk.rings = 1
	var tm := ArenaDecor.std()
	tm.albedo_color = Color(0.24, 0.21, 0.18)
	tm.roughness = 0.95
	var tr := _mmi(trunk, tm, n, true, false)
	for k in n:
		var i := k * 4
		var h := a[i + 3] + 0.6
		tr.set_instance_transform(k, Transform3D(Basis().scaled(Vector3(1.0, h, 1.0)), Vector3(a[i], a[i + 1] + h * 0.5, a[i + 2])))
	var blob := SphereMesh.new()
	blob.radius = 1.0
	blob.height = 1.7
	blob.radial_segments = 9
	blob.rings = 5
	var nl := lf.size() / 7
	var mm := _mmi(blob, decor._sway_mat(0xffffff, 1.0), nl, true)
	for k in nl:
		var i := k * 7
		mm.set_instance_transform(k, Transform3D(Basis().scaled(Vector3.ONE * lf[i + 3]), Vector3(lf[i], lf[i + 1], lf[i + 2])))
		mm.set_instance_color(k, _col(lf, i + 4))


## Véhicules garés : x, y, z, lacet, r, g, b, genre (0 berline, 1 fourgon, 2 police, 3 ambulance).
## Volumes simples, aucune préparation de voiture jouable ; les bandes des véhicules de secours sont
## des boîtes du générateur.
func _cars(a: PackedFloat32Array) -> void:
	var n := a.size() / 8
	if n == 0:
		return
	var m := ArenaDecor.std()
	m.vertex_color_use_as_albedo = true
	m.roughness = 0.38
	m.metallic = 0.3
	var kinds := [[], []]
	for k in n:
		kinds[0 if int(a[k * 8 + 7]) in [0, 2] else 1].append(k)
	for t in 2:
		var list: Array = kinds[t]
		if list.is_empty():
			continue
		var mm := _mmi(_car_mesh(t == 1), m, list.size(), true)
		for j in list.size():
			var i: int = list[j] * 8
			mm.set_instance_transform(j, Transform3D(Basis(Vector3.UP, a[i + 3]).scaled_local(Vector3.ONE * 1.1), Vector3(a[i], a[i + 1], a[i + 2])))
			mm.set_instance_color(j, _col(a, i + 4))


## Berline ou fourgon en boîtes : caisse, pavillon vitré, quatre roues. La couleur d'instance teinte
## la tôle ; vitres et pneus restent sombres (couleur de sommet).
static func _car_mesh(van: bool) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var parts: Array
	if van:
		parts = [[2.0, 1.5, 4.9, 0.0, 1.2, -0.15, "b"], [1.9, 0.75, 1.1, 0.0, 0.82, 2.2, "b"], [1.84, 0.62, 0.7, 0.0, 1.5, 2.05, "c"]]
	else:
		parts = [[1.8, 0.56, 4.2, 0.0, 0.58, 0.0, "b"], [1.54, 0.5, 2.15, 0.0, 1.1, -0.22, "c"], [1.7, 0.1, 4.0, 0.0, 0.3, 0.0, "u"]]
	var wz := 1.55 if van else 1.3
	for sx in [-1.0, 1.0]:
		for sz in [-1.0, 1.0]:
			parts.append([0.26, 0.64, 0.64, sx * (0.9 if van else 0.8), 0.32, sz * wz, "w"])
	for p in parts:
		var bm := BoxMesh.new()
		bm.size = Vector3(p[0], p[1], p[2])
		var arr := bm.get_mesh_arrays()
		var v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		var nrm: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
		for i: int in arr[Mesh.ARRAY_INDEX]:
			var nn := nrm[i]
			var c := 1.0
			if p[6] == "w" or p[6] == "u":
				c = 0.05
			elif p[6] == "c":
				c = 1.0 if nn.y > 0.5 else 0.08
			elif nn.y < -0.5:
				c = 0.15
			st.set_color(Color(c, c, c))
			st.set_normal(nn)
			st.add_vertex(v[i] + Vector3(p[3], p[4], p[5]))
	return st.commit()


## Vitrines et cinéma (entrées à lacet > 50 ; les autres sont les lanternes, sans vraie lumière) : à partir de High, une
## lumière chacun pour les façades et les voitures ; celle du sol est peinte (Arena.GROUND_LAYER).
func _lamps(a: PackedFloat32Array) -> void:
	if not Quality.hq():
		return
	for i in range(0, a.size(), 4):
		if a[i + 3] < 50.0:
			continue
		var l := OmniLight3D.new()
		l.position = Vector3(a[i], a[i + 1], a[i + 2])
		l.light_color = Color(1.0, 0.62, 0.3)
		l.light_energy = 2.4
		l.omni_range = 13.0
		l.omni_attenuation = 1.4
		l.shadow_enabled = false
		l.light_cull_mask = ~Arena.GROUND_LAYER
		add_child(l)


## Halo et reflet mouillé de chaque source (city_lamp.gdshader) : lanternes, vitrines, marquise du cinéma (une rampe
## de 12 m) et son enseigne rouge. Une seule commande de dessin.
func _glows(a: PackedFloat32Array) -> void:
	var warm := Color(1.0, 0.5, 0.2)
	var src: Array = []                          # [position, couleur, force du reflet, rayon du halo, force du halo]
	for i in range(0, a.size(), 4):
		var p := Vector3(a[i], a[i + 1], a[i + 2])
		if a[i + 3] < 50.0:
			src.append([p, warm, 60.0, 1.5, 0.5])
		elif p.y < 3.0:
			src.append([p, warm, 24.0, 0.0, 0.0])
		else:
			for k in 5:
				src.append([p + Vector3(-0.6, 0.6, (k - 2) * 2.4), warm, 30.0, 0.0, 0.0])
			src.append([p + Vector3(-0.2, 7.2, 0.0), Color(1.0, 0.1, 0.05), 90.0, 6.0, 0.12])
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for kind in 2:                               # 0 : halo, 1 : reflet
		for c: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
			st.set_uv(c)
			st.set_uv2(Vector2(kind, 0.0))
			st.add_vertex(Vector3(c.x - 0.5, c.y - 0.5, 0.0))
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/city_lamp.gdshader")
	for k in ["ground_rt", "g_origin", "g_size"]:
		m.set_shader_parameter(k, decor.arena.ground_mat.get_shader_parameter(k))
	m.set_shader_parameter("wet", Weather.CITY_WET)
	var mm := _mmi(st.commit(), m, src.size(), false, true, true)
	for k in src.size():
		var s: Array = src[k]
		mm.set_instance_transform(k, Transform3D(Basis.IDENTITY, s[0]))
		mm.set_instance_color(k, s[1])
		mm.set_instance_custom_data(k, Color(s[2], s[3], s[4]))
	(get_child(-1) as MultiMeshInstance3D).custom_aabb = AABB(Vector3(-80.0, -1.0, -60.0), Vector3(160.0, 30.0, 120.0))
