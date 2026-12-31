class_name SkateDecor
extends CityDecor
## Skatepark, « Urban Fury Festival » : un festival de sports mécaniques sur une ancienne place industrielle, à
## l'heure bleue. Construit le décor décrit par SkateScene.DECOR (tools/gen_skate.py, le même que
## docs/maps/skatepark.json du jeu web) avec les familles de CityDecor (boîtes, travées de l'atlas, toits, fûts,
## arbres, véhicules), et en plus :
## - "bg" : lignes de lumière et intérieurs éclairés ; "bw" : projecteurs (boîtes sans ombrage, couleur d'instance) ;
## - "scr" : écrans géants animés (shaders/skate_screen.gdshader) ;
## - "flag" : drapeaux au vent ; "crowd" : public sur ses plateformes (même atlas et même shader que les tribunes) ;
## - "crane" : grue de retransmission, dont le bras balaie lentement la terrasse du village ;
## - "halo" : halos doux des projecteurs ; "light" : quelques vraies lumières à partir de High ;
## - "beam" : faisceaux des quatre mâts dans l'air du soir, à partir de High (cône et shader de Backdrop).
## Rien n'a de collision ici : le mur et le garde-corps sont dans Arena.
## Avant le départ, les écrans s'allument, puis les panneaux et les lignes de lumière, puis les projecteurs.
## Qualité : mêmes volumes et mêmes repères en Low (une vingtaine de commandes de dessin) ; les vraies lumières
## sont réservées à High et xHigh.

const ATLAS_A := "res://assets/textures/skate_fac_a.jpg"
const ATLAS_E := "res://assets/textures/skate_fac_e.jpg"
const TINTS := [0xc0392b, 0x2e5e8c, 0xe0b12b, 0xdedad0, 0x3f7a3a, 0x7a4a2a, 0x222222, 0xff6a13, 0x6b5b95, 0x1f8f8a]

var _lines: StandardMaterial3D
var _floods: StandardMaterial3D
var _scr: ShaderMaterial
var _halo: ShaderMaterial
var _beam: ShaderMaterial
var _real: Array[OmniLight3D] = []
var _real_e: PackedFloat32Array = []
var _boom: Node3D
var _crane := PackedFloat32Array()
var _last := Vector3(-1.0, -1.0, -1.0)


func _init(p_decor: ArenaDecor) -> void:
	super(p_decor)
	name = "Festival"


func _ready() -> void:
	var d: Dictionary = SkateScene.DECOR
	var wall := ArenaDecor.grime(0xffffff, 0.92, 0.5, 0.2, 0.45, false, true)
	wall.render_priority = 1      # après les façades : le mur caché derrière elles échoue au test de profondeur
	_boxes(_f(d, "body"), wall, true)
	_boxes(_f(d, "bm"), wall, false)
	var satin := ArenaDecor.std()
	satin.vertex_color_use_as_albedo = true
	satin.roughness = 0.3
	satin.metallic = 0.55
	_boxes(_f(d, "bs"), satin, false)
	_lines = _unlit()
	_boxes(_f(d, "bg"), _lines, false)
	_floods = _unlit()
	_boxes(_f(d, "bw"), _floods, false)
	var fac := _f(d, "quad")
	if usee(ATLAS_A):
		fac.append_array(_f(d, "side"))      # murs latéraux des immeubles proches ; Low garde les boîtes unies
	_facades(fac, ATLAS_A, ATLAS_E)
	_roofs(_f(d, "roof"))
	_cylinders(_f(d, "cyl"))
	if Quality.level() > 0 and not Quality._phone():
		_tree_cards(_f(d, "tree"), _f(d, "leaf"))
	else:
		_trees(_f(d, "tree"), _f(d, "leaf"))
	_cars(_f(d, "car"))
	_screens(_f(d, "scr"))
	_flags(_f(d, "flag"))
	_crowd(_f(d, "crowd"), _f(d, "flash"))
	_halos(_f(d, "halo"))
	_crane_build(_f(d, "crane"))
	if Quality.hq():
		_lights_real(_f(d, "light"))
		_beams(_f(d, "beam"))


static func _unlit() -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.vertex_color_use_as_albedo = true
	return m


func _process(dt: float) -> void:
	_t += dt
	if _scr:
		_scr.set_shader_parameter("t", _t)
	if _boom and _crane.size() >= 7:
		_boom.rotation.y = _crane[5] + _crane[6] * sin(_t * 0.11)
	# Allumage avant le départ : écrans, puis panneaux et lignes, puis projecteurs.
	var s := 9.0
	var m := decor.arena.get_parent() as Main
	# Pendant le préchauffage (chargement), tout reste allumé : la sonde de reflets n'est capturée qu'une fois.
	if m != null and m.state == Main.State.COUNT and not m._warming:
		s = 3.6 - m.count
	var on := Vector3(smoothstep(0.0, 1.0, s), smoothstep(0.7, 1.9, s), smoothstep(1.6, 3.2, s))
	if on.is_equal_approx(_last):
		return
	_last = on
	_apply(on)


## Force des lumières : x écrans, y panneaux et lignes, z projecteurs (0 à 1 chacun).
func _apply(on: Vector3) -> void:
	if _scr:
		_scr.set_shader_parameter("on", on.x)
		_scr.set_shader_parameter("gain", 1.5)
	var p := 0.12 + 0.88 * on.y
	if _fac:
		_fac.emission_energy_multiplier = 1.7 * p
	_lines.albedo_color = Color(1.0, 1.0, 1.0) * (1.5 * p)
	var f := 0.06 + 0.94 * on.z
	_floods.albedo_color = Color(1.0, 1.0, 1.0) * (1.9 * f)
	if _halo:
		_halo.set_shader_parameter("on", f)
	if _beam:
		_beam.set_shader_parameter("intensity", 0.075 * f)
	for i in _real.size():
		_real[i].light_energy = _real_e[i] * f
	# Les mâts s'allument : la lumière qui fait les ombres monte de 45 % à 100 %.
	var m := decor.arena.get_parent() as Main
	if m != null and m.weather != null:
		m.weather.set_key(0.45 + 0.55 * on.z)


## Standard et plus, hors téléphone : les feuillus rendus dans Blender de la Clairière (Arbres), à la taille des arbres
## d'alignement, à la place des troncs et des boules de feuillage ; Low et les téléphones gardent ceux-ci (aucune image
## de plus). Troncs : x, y, z, hauteur ; trois masses de feuillage par arbre, la première donne son rayon. Même choix
## que cityBuild dans docs/index.html.
func _tree_cards(a: PackedFloat32Array, lf: PackedFloat32Array) -> void:
	var l: Array = []
	for k in a.size() / 4:
		var i := k * 4
		l.append([a[i], a[i + 1], a[i + 2], (a[i + 3] + lf[k * 21 + 3] * 1.9) / 8.0, [4, 5, 7][k % 3], fmod(k * 0.618, 1.0)])
	decor.arbres = Arbres.new(l, true)
	decor.add_child(decor.arbres)
	for m in decor.arbres.materials():
		decor._time_mats.append(m)
		decor._wind_mats.append(m)


func _exit_tree() -> void:
	Weather.key_gain = 1.0


## Écrans : x, y, z, lacet, largeur, hauteur, phase. Un seul maillage ; la phase est dans la couleur de sommet.
func _screens(a: PackedFloat32Array) -> void:
	var n := a.size() / 7
	if n == 0:
		return
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for k in n:
		var i := k * 7
		var b := Basis(Vector3.UP, a[i + 3])
		var o := Vector3(a[i], a[i + 1], a[i + 2])
		st.set_color(Color(a[i + 6], 0.0, 0.0))
		st.set_normal(b.z)
		for q in [[-1, 1], [1, 1], [1, -1], [-1, 1], [1, -1], [-1, -1]]:
			st.set_uv(Vector2(0.0 if q[0] < 0 else 1.0, 0.0 if q[1] > 0 else 1.0))
			st.add_vertex(o + b.x * a[i + 4] * 0.5 * q[0] + Vector3(0.0, a[i + 5] * 0.5 * q[1], 0.0))
	_scr = ShaderMaterial.new()
	_scr.shader = preload("res://shaders/skate_screen.gdshader")
	if ResourceLoader.exists(ATLAS_A):
		_scr.set_shader_parameter("atlas", atlas(ATLAS_A))
	var mi := MeshInstance3D.new()
	mi.name = "Ecrans"
	mi.mesh = st.commit()
	mi.material_override = _scr
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)


## Drapeaux : x, y (pied du mât), z, hauteur du mât, largeur de l'étoffe, r, g, b, phase.
func _flags(a: PackedFloat32Array) -> void:
	var n := a.size() / 9
	if n == 0:
		return
	var flag := PlaneMesh.new()
	flag.size = Vector2(1.7, 1.05)
	flag.subdivide_width = 9
	flag.subdivide_depth = 2
	flag.orientation = PlaneMesh.FACE_Z
	flag.center_offset = Vector3(0.85, -0.52, 0.0)
	var fm := ShaderMaterial.new()
	fm.shader = preload("res://shaders/flag.gdshader")
	decor._time_mats.append(fm)
	decor._wind_mats.append(fm)
	var flags := _mmi(flag, fm, n, false)
	var pole := CylinderMesh.new()
	pole.top_radius = 0.05
	pole.bottom_radius = 0.07
	pole.height = 1.0
	pole.radial_segments = 6
	pole.rings = 1
	var pm := ArenaDecor.mat(0x55575c, 0.4, 0.6, false)
	var poles := _mmi(pole, pm, n, false, false)
	for k in n:
		var i := k * 9
		var h := a[i + 3]
		var s := a[i + 4] / 1.7
		poles.set_instance_transform(k, Transform3D(Basis().scaled(Vector3(1.0, h, 1.0)), Vector3(a[i], a[i + 1] + h * 0.5, a[i + 2])))
		# L'étoffe part vers le nord-est : le vent vient du couchant.
		flags.set_instance_transform(k, Transform3D(Basis(Vector3.UP, 0.5 + a[i + 8] * 0.5).scaled_local(Vector3.ONE * s), Vector3(a[i], a[i + 1] + h - 0.05, a[i + 2])))
		flags.set_instance_color(k, _col(a, i + 5))


## Public : x, y (pieds), z, lacet, teinte, debout. Mêmes quadrilatères, atlas et shader que les tribunes
## (ArenaDecor._build_crowd) : il saute et fait la ola avec le reste du jeu. flash : points des photographes.
func _crowd(a: PackedFloat32Array, fl: PackedFloat32Array) -> void:
	var n := a.size() / 6
	var xf: Array[Transform3D] = []
	var cols: Array[Color] = []
	var rng := RandomNumberGenerator.new()
	rng.seed = 4107
	for k in n:
		var i := k * 6
		var sx := rng.randf_range(0.9, 1.1)
		# 1 100 personnes en un seul appel : on en garde au moins les trois quarts, même en Low.
		if rng.randf() > lerpf(0.75, 1.0, decor.k_crowd):
			continue
		var up := 1.45 if a[i + 5] > 0.5 else 1.0
		xf.append(Transform3D(Basis(Vector3.UP, a[i + 3]).scaled_local(Vector3(sx, up, 1.0)), Vector3(a[i], a[i + 1] + 0.3 * up + 0.02, a[i + 2])))
		cols.append(ArenaDecor.srgb(TINTS[int(a[i + 4]) % TINTS.size()]))
	if xf.is_empty():
		return
	var q := QuadMesh.new()
	q.size = Vector2(0.64, 1.1)
	q.center_offset = Vector3(0.0, 0.25, 0.0)
	var cm := ShaderMaterial.new()
	cm.shader = preload("res://shaders/crowd.gdshader")
	cm.set_shader_parameter("atlas", preload("res://assets/textures/crowd.png"))
	cm.set_shader_parameter("lift", 0.38)
	decor._crowd_mats.append(cm)
	decor._time_mats.append(cm)
	var mm := _mmi(q, cm, xf.size(), false)
	for k in xf.size():
		mm.set_instance_transform(k, xf[k])
		mm.set_instance_color(k, cols[k])
	for k in fl.size() / 3:
		decor.crowd_points.append(Vector3(fl[k * 3], fl[k * 3 + 1], fl[k * 3 + 2]))


## Halos : x, y, z, taille, r, g, b.
func _halos(a: PackedFloat32Array) -> void:
	var n := a.size() / 7
	if n == 0:
		return
	var q := QuadMesh.new()
	_halo = ShaderMaterial.new()
	_halo.shader = preload("res://shaders/skate_halo.gdshader")
	var mm := _mmi(q, _halo, n, false)
	for k in n:
		var i := k * 7
		mm.set_instance_transform(k, Transform3D(Basis().scaled(Vector3.ONE * a[i + 3]), Vector3(a[i], a[i + 1], a[i + 2])))
		mm.set_instance_color(k, Color(a[i + 4], a[i + 5], a[i + 6]))


## Grue de retransmission : x, y, z du pied, hauteur du mât, longueur de la flèche, cap moyen, demi-balayage.
## Le mât est fixe ; la flèche (caméra au bout, contrepoids derrière) tourne lentement autour de lui.
func _crane_build(a: PackedFloat32Array) -> void:
	if a.size() < 7:
		return
	_crane = a
	var steel := ArenaDecor.mat(0x3c4046, 0.35, 0.6, false)
	var mast := MeshInstance3D.new()
	var mb := BoxMesh.new()
	mb.size = Vector3(0.55, a[3], 0.55)
	mast.mesh = mb
	mast.material_override = steel
	mast.position = Vector3(a[0], a[1] + a[3] * 0.5, a[2])
	add_child(mast)
	_boom = Node3D.new()
	_boom.position = Vector3(a[0], a[1] + a[3], a[2])
	add_child(_boom)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var ln := a[4]
	# Flèche (vers +z), tirant, contrepoids, tête de caméra.
	for b in [[Vector3(0.0, 0.2, ln * 0.5 - 2.0), Vector3(0.3, 0.4, ln + 4.0)], [Vector3(0.0, 1.5, 0.0), Vector3(0.2, 2.6, 0.2)],
			[Vector3(0.0, -0.2, -4.4), Vector3(1.1, 1.0, 1.4)], [Vector3(0.0, -0.45, ln - 0.3), Vector3(0.5, 0.9, 0.5)],
			[Vector3(0.0, -1.0, ln - 0.1), Vector3(0.55, 0.45, 0.9)]]:
		var bm := BoxMesh.new()
		bm.size = b[1]
		var arr := bm.get_mesh_arrays()
		var v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		var nr: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
		for i: int in arr[Mesh.ARRAY_INDEX]:
			st.set_normal(nr[i])
			st.add_vertex(v[i] + b[0])
	for z: float in [ln * 0.55, -3.4]:
		var p0 := Vector3(0.0, 2.7, 0.0)
		var p1 := Vector3(0.0, 0.4, z)
		var mid := (p0 + p1) * 0.5
		var dir := (p1 - p0).normalized()
		var bs := Basis.looking_at(dir, Vector3.RIGHT)
		var bm := BoxMesh.new()
		bm.size = Vector3(0.06, 0.06, p0.distance_to(p1))
		var arr := bm.get_mesh_arrays()
		var v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		var nr: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
		for i: int in arr[Mesh.ARRAY_INDEX]:
			st.set_normal(bs * nr[i])
			st.add_vertex(bs * v[i] + mid)
	var mi := MeshInstance3D.new()
	mi.name = "Fleche"
	mi.mesh = st.commit()
	mi.material_override = steel
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_boom.add_child(mi)


## Faisceaux des mâts (High et xHigh) : x, y, z de la lampe, x, y, z de la cible, échelle. Cône additif de
## Backdrop.beam_mesh() ; matériau propre, pour que sa force suive l'allumage sans toucher aux autres arènes.
func _beams(a: PackedFloat32Array) -> void:
	var n := a.size() / 7
	if n == 0:
		return
	_beam = ShaderMaterial.new()
	_beam.shader = preload("res://shaders/flood_beam.gdshader")
	for k in n:
		var i := k * 7
		var b := MeshInstance3D.new()
		b.mesh = Backdrop.beam_mesh()
		b.material_override = _beam
		b.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(b)
		b.look_at_from_position(Vector3(a[i], a[i + 1], a[i + 2]), Vector3(a[i + 3], a[i + 4], a[i + 5]), Vector3.UP)
		b.scale = Vector3.ONE * a[i + 6]


## Vraies lumières (High et xHigh) : x, y, z, r, g, b, portée, énergie. Sans ombre ; les plus proches de l'aire
## d'abord, huit en High, toutes en xHigh.
func _lights_real(a: PackedFloat32Array) -> void:
	var n := a.size() / 8
	var order: Array = range(n)
	order.sort_custom(func(p: int, q: int) -> bool: return Vector2(a[p * 8], a[p * 8 + 2]).length() < Vector2(a[q * 8], a[q * 8 + 2]).length())
	# Rendu Mobile : 8 lumières ponctuelles par maillage au plus, et fx.gd en ajoute jusqu'à 4 pour les feux.
	var budget := mini(n, 4 if Quality.xq() else 3)
	for k in budget:
		var i: int = order[k] * 8
		var l := OmniLight3D.new()
		l.position = Vector3(a[i], a[i + 1], a[i + 2])
		l.light_color = Color(a[i + 3], a[i + 4], a[i + 5])
		l.light_energy = a[i + 7]
		l.omni_range = a[i + 6]
		l.omni_attenuation = 1.3
		l.shadow_enabled = false
		add_child(l)
		_real.append(l)
		_real_e.append(a[i + 7])
