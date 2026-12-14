class_name ArenaProps
extends Node3D
## Bottes de paille et plots de chantier que les voitures renversent (« props » du jeu web).
## Chaque accessoire est un petit RigidBody3D (couche 3) : il ne gêne ni les rayons de suspension
## ni les dégâts des voitures (main.gd ignore les contacts avec les accessoires).
## Comme dans le jeu web (propStep / propHit) : une botte heurtée à plus de 9 m/s éclate en paille,
## et un accessoire presque arrêté se repose sur sa face la plus proche (redressement).
## Placements repris du jeu web (PLACE), pour chaque arène.

const LAYER_PROPS := 4
const BURST_SPEED := 9.0

var arena: Arena
var _bale_mesh: BoxMesh
var _bale_shape: BoxShape3D
var _cone_mesh: ArrayMesh
var _cone_shape: CylinderShape3D
var _bale_mat: StandardMaterial3D
var _cone_mat: StandardMaterial3D


## Un accessoire : relève ses chocs avec les voitures et se redresse quand il ralentit.
class Prop extends RigidBody3D:
	var bale := false
	var props: ArenaProps
	var _pv := Vector3.ZERO        # vitesse au pas précédent (avant le choc)
	var _gone := false

	func _integrate_forces(st: PhysicsDirectBodyState3D) -> void:
		var dt := st.step
		var lv := st.linear_velocity
		var nc := st.get_contact_count()
		if bale and not _gone:
			for i in nc:
				if not (st.get_contact_collider_object(i) is Car):
					continue
				# Vitesse de choc le long de la normale, dans le plan (propHit du jeu web).
				var n := st.get_contact_local_normal(i)
				var nh := Vector2(n.x, n.z)
				if nh.length() < 0.2:
					continue
				var cv := st.get_contact_collider_velocity_at_position(i)
				var vn := absf(Vector2(cv.x - _pv.x, cv.z - _pv.z).dot(nh.normalized()))
				if vn > ArenaProps.BURST_SPEED:
					_gone = true
					props._burst.call_deferred(self, st.transform.origin, Vector3(cv.x, 0.0, cv.z))
					break
		# Redressement : posé et lent, il tourne vers sa face la plus proche (5 /s, comme le jeu web),
		# face posée à plat sur le sol (normale du contact, pour ne pas lutter contre les virages relevés).
		if nc > 0 and lv.length_squared() < 2.5:
			var up := Vector3.ZERO
			for i in nc:
				if not (st.get_contact_collider_object(i) is RigidBody3D):
					var n := st.get_contact_local_normal(i)
					up += n if n.y >= 0.0 else -n
			if up.length_squared() > 1e-6:
				up = up.normalized()
				var b := st.transform.basis
				var ax: Array[Vector3] = [b.x.normalized(), b.y.normalized(), b.z.normalized()]
				var k := 0
				for j in 3:
					if absf(ax[j].dot(up)) > absf(ax[k].dot(up)):
						k = j
				var pa := ax[k] * signf(ax[k].dot(up))
				var axis := pa.cross(up)
				var s := axis.length()
				if s > 0.02:
					var ang := atan2(s, pa.dot(up))
					var w := axis / s * ang * minf(1.0, dt * 5.0) / dt
					var av := st.angular_velocity
					st.angular_velocity = w + up * av.dot(up) * exp(-dt * 4.0)
		_pv = st.linear_velocity


func _init(p_arena: Arena) -> void:
	arena = p_arena
	name = "Accessoires"


func _ready() -> void:
	_bale_mesh = BoxMesh.new()
	_bale_mesh.size = Vector3(0.9, 0.42, 0.46)
	_bale_shape = BoxShape3D.new()
	_bale_shape.size = _bale_mesh.size
	_bale_mat = ArenaDecor.std()
	_bale_mat.albedo_texture = preload("res://assets/textures/bale_a.jpg")
	_bale_mat.normal_enabled = true
	_bale_mat.normal_texture = preload("res://assets/textures/bale_n.jpg")
	_bale_mat.normal_scale = 1.2
	_bale_mat.roughness = 0.95
	_cone_mesh = _make_cone()
	_cone_shape = CylinderShape3D.new()
	_cone_shape.radius = 0.17
	_cone_shape.height = 0.66
	_cone_mat = ArenaDecor.std()
	_cone_mat.vertex_color_use_as_albedo = true
	_cone_mat.roughness = 0.55
	_cone_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	for p in _placements():
		_spawn(p[0] == "bale", p[1], p[2], p[3])


func _spawn(bale: bool, x: float, z: float, ang: float) -> void:
	# Un accessoire posé hors de l'arène (Dôme) est ramené contre le mur, comme dans le jeu web.
	var r := 0.5 if bale else 0.24
	var sd := arena.sdf(x, z)
	if sd > -r:
		var nn := arena.sdf_normal(x, z)
		x -= nn.x * (sd + r)
		z -= nn.y * (sd + r)
	var b := Prop.new()
	b.bale = bale
	b.props = self
	b.mass = 18.0 if bale else 4.0
	b.collision_layer = LAYER_PROPS
	b.collision_mask = Car.LAYER_WORLD | Car.LAYER_CARS | LAYER_PROPS
	b.linear_damp = 0.4
	b.angular_damp = 0.8
	b.contact_monitor = true
	b.max_contacts_reported = 4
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
	# Un plot ne vaut pas un appel de dessin d'ombre ; au-delà de 80 m, un accessoire fait moins de 3 pixels.
	if not bale:
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.visibility_range_end = 80.0
	b.add_child(mi)
	var hy := 0.21 if bale else 0.33
	b.transform = Transform3D(Basis(Vector3.UP, ang), Vector3(x, arena.height_at(x, z) + hy + 0.02, z))
	b.can_sleep = true
	b.sleeping = true
	add_child(b)


## Botte de paille éclatée : 46 brins de paille et 8 bouffées de poussière, puis elle disparaît.
func _burst(b: Prop, p: Vector3, v: Vector3) -> void:
	var fx := Fx.inst
	if fx:
		for i in 46:
			var a := randf() * TAU
			var s := randf_range(1.0, 5.0)
			fx.mud.emit(p + Vector3(randf_range(-0.4, 0.4), 0.0, randf_range(-0.4, 0.4)),
				Vector3(v.x * 0.4 + cos(a) * s, randf_range(1.5, 5.0), v.z * 0.4 + sin(a) * s),
				randf_range(1.0, 2.0), randf_range(0.07, 0.16), 0.0, Color(0.82, 0.66, 0.32, 1.0), 6.0)
		for i in 8:
			fx.smoke.emit(p, Vector3(randf_range(-1.0, 1.0), randf_range(0.5, 1.5), randf_range(-1.0, 1.0)),
				randf_range(1.0, 1.8), 0.6, 2.0, Color(0.72, 0.62, 0.4, 0.4), -0.2)
	if is_instance_valid(b):
		b.queue_free()


## Plot de chantier orange à bandes blanches sur un socle noir (géométrie du jeu web :
## cône ouvert de 18 côtés et 31 rangées, couleur par sommet, socle de 0,42 m).
static func _make_cone() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var o := Color.hex(0xff5a0aff).srgb_to_linear()
	var w := Color.hex(0xf2efe6ff).srgb_to_linear()
	var k := Color.hex(0x141312ff).srgb_to_linear()
	var seg := 18
	var rows := 31
	var rt := 0.035
	var rb := 0.17
	var h := 0.62
	var slope := (rb - rt) / h
	var col := func(y: float) -> Color:
		return w if ((y > 0.04 and y < 0.12) or (y > 0.18 and y < 0.25)) else o
	for r in rows:
		# rangée r : du haut (r = 0) vers le bas, comme CylinderGeometry, puis décalée de 0,04
		var y0 := h * 0.5 - h * r / rows + 0.04
		var y1 := h * 0.5 - h * (r + 1) / rows + 0.04
		var r0 := lerpf(rt, rb, float(r) / rows)
		var r1 := lerpf(rt, rb, float(r + 1) / rows)
		for i in seg:
			var t0 := TAU * i / seg
			var t1 := TAU * (i + 1) / seg
			var a := Vector3(sin(t0) * r0, y0, cos(t0) * r0)
			var b := Vector3(sin(t0) * r1, y1, cos(t0) * r1)
			var c := Vector3(sin(t1) * r1, y1, cos(t1) * r1)
			var d := Vector3(sin(t1) * r0, y0, cos(t1) * r0)
			var na := Vector3(sin(t0), slope, cos(t0)).normalized()
			var nd := Vector3(sin(t1), slope, cos(t1)).normalized()
			# Godot affiche les faces dont les sommets tournent dans le sens horaire.
			for e in [[a, na], [d, nd], [b, na], [b, na], [d, nd], [c, nd]]:
				var p: Vector3 = e[0]
				st.set_color(col.call(p.y))
				st.set_normal(e[1])
				st.add_vertex(p)
	var bm := BoxMesh.new()
	bm.size = Vector3(0.42, 0.04, 0.42)
	var arr := bm.get_mesh_arrays()
	var bv: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var bn: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
	var bi: PackedInt32Array = arr[Mesh.ARRAY_INDEX]
	for i in bi:
		st.set_color(k)
		st.set_normal(bn[i])
		st.add_vertex(bv[i] + Vector3(0.0, -0.29, 0.0))
	return st.commit()


## Liste de [type, x, z, angle].
func _placements() -> Array:
	var L: Array = []
	var kind := arena.kind
	var AS := 1.6 if kind == Arena.STADE_XL else 1.0
	var ramps := [[12.0, -44.0, 1.0], [-12.0, 44.0, -1.0]] if kind == Arena.SKATEPARK else [[-40.0, 0.0, 1.0], [40.0, 0.0, -1.0]] if kind == Arena.PARKING else [[-46.0 * AS, -4.0 * AS, 1.0], [46.0 * AS, 4.0 * AS, -1.0]]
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
	if kind == Arena.PARKING:
		for z in [-9.0, 9.0]:
			for k in 7:
				L.append(["cone", -24.0 + k * 8.0, z, 0.0])
		for sx in [-1.0, 1.0]:
			for sz in [-1.0, 1.0]:
				L.append(["cone", sx * 64.0, sz * 8.0, 0.0])
		return L
	if kind == Arena.CASSE:
		for i in 8:
			var a := i / 8.0 * TAU
			L.append(["cone", cos(a) * 10.0, sin(a) * 10.0, 0.0])
		for sx in [-1.0, 1.0]:
			for k in 4:
				L.append(["bale", sx * (10.0 + k * 1.7), -sx * 38.0, 0.0])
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
	# Stade, Dôme, Stade XL (le Dôme garde tous les placements du Stade, comme le jeu web)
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
	return L
