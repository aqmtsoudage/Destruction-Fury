class_name CityDecor
extends Node3D
## Arène City, « Le dernier rayon » : un quartier ancien en fin d'après-midi. Construit le décor décrit
## par CityData.DECOR (généré par tools/gen_city.py, le même que docs/maps/city.json du jeu web) :
## - "body" : corps des immeubles (boîtes mates qui projettent une ombre) ;
## - "bm" : boîtes mates (corniches, bandeaux, balcons, cheminées, toits plats, bordures) ;
## - "bs" : boîtes satinées (vitrines, ferronneries, tôle peinte) qui accrochent la lumière ;
## - "bg" : boîtes lumineuses de jour comme de nuit (vitrine éclairée, marquise du cinéma) ;
## - "bn" : boîtes lumineuses la nuit seulement (lanternes) ;
## - "quad" : travées des façades, tuiles de l'atlas city_fac (tools/gen_city_facade.py), teintées ;
## - "roof" : toits à deux pans ; "awn" : stores en toile (l'un d'eux bouge un peu) ;
## - "cyl" : fûts ; "tree" : arbres d'alignement ; "car" : véhicules garés ; "lamp" : lanternes.
## Formats : voir tools/gen_city.py (classe Decor). Les collisions (îlots, obstacles fixes) sont
## dans Arena._build_blocks : ce script ne pose que de l'image.
## Qualité : tout tient en une quinzaine de commandes de dessin, les mêmes en Low. À partir de High :
## lumière chaude de la vitrine et du cinéma, lanternes qui éclairent la nuit.

const FAC_A := "res://assets/textures/city_fac_a.jpg"
const FAC_E := "res://assets/textures/city_fac_e.jpg"

var decor: ArenaDecor
var _glow: Array[StandardMaterial3D] = []       # lumineux jour et nuit
var _night: Array[StandardMaterial3D] = []      # lumineux la nuit seulement
var _fac: StandardMaterial3D
var _awn_mat: ShaderMaterial
var _lights: Array[OmniLight3D] = []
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
	var glow := ArenaDecor.std()
	glow.vertex_color_use_as_albedo = true
	glow.emission_enabled = true
	glow.emission = Color(1.0, 0.72, 0.4)
	glow.roughness = 0.4
	_glow.append(glow)
	_boxes(_f(d, "bg"), glow, false)
	var lamp := ArenaDecor.std()
	lamp.vertex_color_use_as_albedo = true
	lamp.emission_enabled = true
	lamp.emission = Color(1.0, 0.8, 0.5)
	lamp.roughness = 0.3
	_night.append(lamp)
	_boxes(_f(d, "bn"), lamp, false)
	_facades(_f(d, "quad"))
	_roofs(_f(d, "roof"))
	_awnings(_f(d, "awn"))
	_cylinders(_f(d, "cyl"))
	_trees(_f(d, "tree"), _f(d, "leaf"))
	_cars(_f(d, "car"))
	_lamps(_f(d, "lamp"))
	set_night(Weather.night)


static func _f(d: Dictionary, k: String) -> PackedFloat32Array:
	return PackedFloat32Array(d.get(k, []))


func _process(dt: float) -> void:
	_t += dt
	if _awn_mat:
		_awn_mat.set_shader_parameter("t", _t)


## Jour : la vitrine et le cinéma brillent déjà dans les rues à l'ombre ; nuit : lanternes et fenêtres.
func set_night(on: bool) -> void:
	for m in _glow:
		m.emission_energy_multiplier = 2.6 if on else 1.5
	for m in _night:
		m.emission_energy_multiplier = 3.2 if on else 0.0
	if _fac:
		_fac.emission_energy_multiplier = 1.5 if on else 0.85
	for l in _lights:
		l.visible = on or l.has_meta("day")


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
		_fac.albedo_texture = load(tex_a)
		_fac.emission_enabled = true
		_fac.emission_texture = load(tex_e)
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


## Lanternes en applique : x, y, z, lacet. Le bras et la lanterne sont dans "bs" et "bn" ; ici, la
## flaque de lumière au sol (nuit) et, à partir de High, de vraies lumières pour les plus proches de
## la place. Entrées à lacet > 50 : sources chaudes de jour (vitrine, cinéma), couleur dans y.
func _lamps(a: PackedFloat32Array) -> void:
	var n := a.size() / 4
	if n == 0 or not Quality.hq():
		return
	var budget := 10 if Quality.xq() else 6
	for k in n:
		var i := k * 4
		var day := a[i + 3] > 50.0
		if not day and (budget <= 0 or Vector2(a[i], a[i + 2]).length() > 34.0):
			continue
		var l := OmniLight3D.new()
		l.position = Vector3(a[i], a[i + 1], a[i + 2])
		l.light_color = Color(1.0, 0.62, 0.3) if day else Color(1.0, 0.78, 0.5)
		l.light_energy = 2.4 if day else 1.6
		l.omni_range = 13.0 if day else 11.0
		l.omni_attenuation = 1.4
		l.shadow_enabled = false
		if day:
			l.set_meta("day", true)
		else:
			budget -= 1
		add_child(l)
		_lights.append(l)
