class_name WheelMesh
## Fabrique le maillage d'une roue (axe le long de X) : bande de roulement texturée,
## flancs en caoutchouc et jante. Les maillages sont mis en cache par taille.

const SEG := 24

static var _cache := {}
static var _tread_mat: StandardMaterial3D
static var _side_mat: StandardMaterial3D
static var _rim_mat: StandardMaterial3D


static func get_mesh(radius: float, width: float) -> ArrayMesh:
	var key := "%.3f_%.3f" % [radius, width]
	if _cache.has(key):
		return _cache[key]
	_make_materials()
	var mesh := ArrayMesh.new()
	var hw := width * 0.5
	var rim_r := radius * 0.64

	# Bande de roulement : u autour de la roue, v en travers.
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in SEG:
		var a0 := TAU * i / SEG
		var a1 := TAU * (i + 1) / SEG
		var c0 := Vector3(0, cos(a0), sin(a0))
		var c1 := Vector3(0, cos(a1), sin(a1))
		var v := [
			[Vector3(-hw, 0, 0) + c0 * radius, Vector2(float(i) / SEG, 1.0), c0],
			[Vector3(hw, 0, 0) + c0 * radius, Vector2(float(i) / SEG, 0.0), c0],
			[Vector3(hw, 0, 0) + c1 * radius, Vector2(float(i + 1) / SEG, 0.0), c1],
			[Vector3(-hw, 0, 0) + c1 * radius, Vector2(float(i + 1) / SEG, 1.0), c1],
		]
		for k in [0, 1, 2, 0, 2, 3]:
			st.set_normal(v[k][2])
			st.set_uv(v[k][1])
			st.add_vertex(v[k][0])
	st.generate_tangents()
	st.set_material(_tread_mat)
	st.commit(mesh)

	# Flancs : anneaux entre la jante et la bande de roulement, des deux côtés.
	st = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for s in [-1.0, 1.0]:
		_ring(st, s * hw, s * (hw - 0.02), radius, rim_r, Vector3(s, 0, 0), s)
	st.set_material(_side_mat)
	st.commit(mesh)

	# Jantes : disques texturés (rim_a.jpg) un peu en retrait.
	st = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for s in [-1.0, 1.0]:
		var x: float = s * (hw - 0.03)
		for i in SEG:
			var a0 := TAU * i / SEG
			var a1 := TAU * (i + 1) / SEG
			var p0 := Vector3(x, cos(a0) * rim_r, sin(a0) * rim_r)
			var p1 := Vector3(x, cos(a1) * rim_r, sin(a1) * rim_r)
			var tri := [[Vector3(x, 0, 0), Vector2(0.5, 0.5)],
				[p0, Vector2(0.5 - 0.5 * sin(a0) * s, 0.5 - 0.5 * cos(a0))],
				[p1, Vector2(0.5 - 0.5 * sin(a1) * s, 0.5 - 0.5 * cos(a1))]]
			var order := [0, 2, 1] if s > 0.0 else [0, 1, 2]
			for k in order:
				st.set_normal(Vector3(s, 0, 0))
				st.set_uv(tri[k][1])
				st.add_vertex(tri[k][0])
	st.set_material(_rim_mat)
	st.commit(mesh)

	_cache[key] = mesh
	return mesh


static func _ring(st: SurfaceTool, x_out: float, x_in: float, r_out: float, r_in: float, n: Vector3, s: float) -> void:
	for i in SEG:
		var a0 := TAU * i / SEG
		var a1 := TAU * (i + 1) / SEG
		var o0 := Vector3(x_out, cos(a0) * r_out, sin(a0) * r_out)
		var o1 := Vector3(x_out, cos(a1) * r_out, sin(a1) * r_out)
		var i0 := Vector3(x_in, cos(a0) * r_in, sin(a0) * r_in)
		var i1 := Vector3(x_in, cos(a1) * r_in, sin(a1) * r_in)
		var quad := [o0, o1, i1, o0, i1, i0] if s < 0.0 else [o0, i1, o1, o0, i0, i1]
		for p in quad:
			st.set_normal(n)
			st.set_uv(Vector2.ZERO)
			st.add_vertex(p)


static func _make_materials() -> void:
	if _tread_mat:
		return
	_tread_mat = StandardMaterial3D.new()
	var z := "4k" if Quality.value("tx") >= 3 else ""      # réglage Textures (étape 7)
	_tread_mat.albedo_texture = load("res://assets/textures/tire_a%s.jpg" % z)
	_tread_mat.normal_enabled = true
	_tread_mat.normal_texture = load("res://assets/textures/tire_n%s.jpg" % z)
	_tread_mat.roughness = 0.85
	_side_mat = StandardMaterial3D.new()
	_side_mat.albedo_color = Color(0.035, 0.035, 0.035)
	_side_mat.roughness = 0.8
	_rim_mat = StandardMaterial3D.new()
	_rim_mat.albedo_texture = load("res://assets/textures/rim_a.jpg")
	_rim_mat.metallic = 0.7
	_rim_mat.roughness = 0.35
