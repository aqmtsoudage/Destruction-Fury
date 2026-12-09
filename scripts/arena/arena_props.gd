class_name ArenaProps
extends Node3D
## Bottes de paille et plots de chantier que les voitures renversent (« props » du jeu web).
## Chaque accessoire est un petit RigidBody3D (couche 3) : il ne gêne ni les rayons de suspension
## ni les dégâts des voitures (main.gd ignore les contacts avec les accessoires).
## Placements repris du jeu web (PLACE), pour chaque arène.

const LAYER_PROPS := 4

var arena: Arena
var _bale_mesh: BoxMesh
var _bale_shape: BoxShape3D
var _cone_mesh: ArrayMesh
var _cone_shape: CylinderShape3D
var _bale_mat: StandardMaterial3D
var _cone_mat: StandardMaterial3D


func _init(p_arena: Arena) -> void:
	arena = p_arena
	name = "Accessoires"


func _ready() -> void:
	_bale_mesh = BoxMesh.new()
	_bale_mesh.size = Vector3(0.9, 0.42, 0.46)
	_bale_shape = BoxShape3D.new()
	_bale_shape.size = _bale_mesh.size
	_bale_mat = StandardMaterial3D.new()
	_bale_mat.albedo_texture = preload("res://assets/textures/bale_a.jpg")
	_bale_mat.normal_enabled = true
	_bale_mat.normal_texture = preload("res://assets/textures/bale_n.jpg")
	_bale_mat.roughness = 0.95
	_cone_mesh = _make_cone()
	_cone_shape = CylinderShape3D.new()
	_cone_shape.radius = 0.17
	_cone_shape.height = 0.66
	_cone_mat = StandardMaterial3D.new()
	_cone_mat.vertex_color_use_as_albedo = true
	_cone_mat.roughness = 0.55
	for p in _placements():
		_spawn(p[0] == "bale", p[1], p[2], p[3])


func _spawn(bale: bool, x: float, z: float, ang: float) -> void:
	var b := RigidBody3D.new()
	b.mass = 18.0 if bale else 4.0
	b.collision_layer = LAYER_PROPS
	b.collision_mask = Car.LAYER_WORLD | Car.LAYER_CARS | LAYER_PROPS
	b.linear_damp = 0.4
	b.angular_damp = 0.8
	var pm := PhysicsMaterial.new()
	pm.friction = 0.8
	pm.bounce = 0.05
	b.physics_material_override = pm
	var cs := CollisionShape3D.new()
	cs.shape = _bale_shape if bale else _cone_shape
	b.add_child(cs)
	var mi := MeshInstance3D.new()
	mi.mesh = _bale_mesh if bale else _cone_mesh
	mi.material_override = _bale_mat if bale else _cone_mat
	b.add_child(mi)
	var hy := 0.21 if bale else 0.33
	b.transform = Transform3D(Basis(Vector3.UP, ang), Vector3(x, arena.height_at(x, z) + hy + 0.02, z))
	b.can_sleep = true
	b.sleeping = true
	add_child(b)


## Plot de chantier orange à bandes blanches, sur un socle noir.
static func _make_cone() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var o := Color.hex(0xff5a0aff).srgb_to_linear()
	var w := Color.hex(0xf2efe6ff).srgb_to_linear()
	var k := Color.hex(0x141312ff).srgb_to_linear()
	var seg := 14
	var rows := 10
	for r in rows:
		var y0 := -0.27 + 0.62 * float(r) / rows
		var y1 := -0.27 + 0.62 * float(r + 1) / rows
		var r0 := lerpf(0.17, 0.035, float(r) / rows)
		var r1 := lerpf(0.17, 0.035, float(r + 1) / rows)
		var ym := (y0 + y1) * 0.5 + 0.0
		var c := w if ((ym > 0.04 and ym < 0.12) or (ym > 0.18 and ym < 0.25)) else o
		for i in seg:
			var a0 := TAU * i / seg
			var a1 := TAU * (i + 1) / seg
			var p := [Vector3(cos(a0) * r0, y0, sin(a0) * r0), Vector3(cos(a1) * r0, y0, sin(a1) * r0),
				Vector3(cos(a1) * r1, y1, sin(a1) * r1), Vector3(cos(a0) * r1, y1, sin(a0) * r1)]
			for j in [0, 2, 1, 0, 3, 2]:
				st.set_color(c)
				st.add_vertex(p[j])
	var bm := BoxMesh.new()
	bm.size = Vector3(0.42, 0.04, 0.42)
	var arr := bm.get_mesh_arrays()
	var bv: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var bi: PackedInt32Array = arr[Mesh.ARRAY_INDEX]
	for i in bi:
		st.set_color(k)
		st.add_vertex(bv[i] + Vector3(0.0, -0.29, 0.0))
	st.generate_normals()
	return st.commit()


## Liste de [type, x, z, angle].
func _placements() -> Array:
	var L: Array = []
	var kind := arena.kind
	var AS := 1.6 if kind == Arena.STADE_XL else 1.0
	var ramps := [[12.0, -44.0, 1.0], [-12.0, 44.0, -1.0]] if kind == Arena.SKATEPARK else [[-46.0 * AS, -4.0 * AS, 1.0], [46.0 * AS, 4.0 * AS, -1.0]]
	# Bottes de chaque côté des tremplins (toutes les arènes).
	for r in ramps:
		for sd in [-1.0, 1.0]:
			for k in 3:
				L.append(["bale", r[0] - r[2] * (5.2 - k * 1.7), r[1] + sd * 4.3, 0.0])
	if kind == Arena.SKATEPARK:
		for bw in [[-40.0, -30.0, 13.0], [40.0, 30.0, 13.0]]:
			for k in 8:
				var a := k / 8.0 * TAU + 0.2
				L.append(["bale", bw[0] + cos(a) * (bw[2] + 1.6), bw[1] + sin(a) * (bw[2] + 1.6), a + PI * 0.5])
		for z in [-14.0, 14.0]:
			for k in 7:
				L.append(["cone", -30.0 + k * 10.0, z, 0.0])
		for bx in [[-40.0, 30.0], [40.0, -30.0]]:
			for sd in [-1.0, 1.0]:
				L.append(["cone", bx[0] + sd * 12.0, bx[1], 0.0])
		return L
	if kind == Arena.CLAIRIERE:
		for i in 10:
			var a := i / 10.0 * TAU
			L.append(["cone", cos(a) * 10.0, sin(a) * 10.0, 0.0])
		for c in [-1.0, 1.0]:
			for k in 6:
				var a: float = c * PI * 0.5 + (k - 2.5) * 0.12
				L.append(["bale", cos(a) * 24.0, sin(a) * 24.0, a + PI * 0.5])
		for z in [-40.0, 40.0]:
			for k in 5:
				L.append(["cone", (k - 2) * 5.0, z, 0.0])
		for p in [[38, 30], [-38, 30], [38, -30], [-38, -30], [44, 26], [-44, -26]]:
			L.append(["cone", float(p[0]), float(p[1]), 0.0])
		return L
	# Stade, Dôme, Stade XL
	for i in range(-3, 4):
		L.append(["cone", i * 3.6 * AS, -5.8 * AS, 0.0])
		L.append(["cone", (i * 3.6 + 1.8) * AS, 5.8 * AS, 0.0])
	for p in [[-17, 33], [-14, 33], [34, 33], [37, 33], [-37, -33], [-34, -33], [14, -33], [17, -33]]:
		L.append(["cone", p[0] * AS, p[1] * AS, 0.0])
	for p in [[-30, 7, 0.4], [-29, 8.4, 0.4], [-28, 9.8, 0.4], [30, -7, 0.4], [29, -8.4, 0.4], [28, -9.8, 0.4]]:
		L.append(["bale", p[0] * AS, p[1] * AS, p[2]])
	for k in 6:
		var a := k / 6.0 * TAU
		L.append(["bale", (-42.0 + cos(a) * 15.0) * AS, (16.0 + sin(a) * 10.0) * AS, a + PI * 0.5])
		L.append(["bale", (44.0 + cos(a) * 15.0) * AS, (-14.0 + sin(a) * 10.0) * AS, a + PI * 0.5])
	for p in [[-62, -30], [-60, -31.5], [62, 30], [60, 31.5], [-8, -24], [8, 24]]:
		L.append(["cone", p[0] * AS, p[1] * AS, 0.0])
	# Dôme : les placements du Stade qui sortent de l'arène plus petite sont retirés.
	return L.filter(func(p: Array) -> bool: return arena.sdf(p[1], p[2]) < -2.0)
