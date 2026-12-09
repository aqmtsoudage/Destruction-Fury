class_name Arena
extends Node3D
## Arène : sol (maillage + collision) construit à partir d'un terrain précalculé (ArenaData),
## et mur d'enceinte. Pour l'instant seul le Stade existe (assets/arenas/stade.tres) :
## rectangle de 150 x 100 m aux coins arrondis, piste goudronnée relevée sur le pourtour,
## zones de goudron, flaques de boue, bosses, tôle ondulée et deux tremplins.
##
## Le jeu interroge l'arène avec : height_at(x, z), mud_at(x, z), tar_at(x, z), sdf(x, z).

const WALL_H := 1.4         # hauteur du mur au-dessus du virage relevé (m)

@export var data: ArenaData = preload("res://assets/arenas/stade.tres")


func _ready() -> void:
	_build_ground()
	_build_wall()


# ---------------------------------------------------------------- requêtes

func height_at(x: float, z: float) -> float:
	var hw := data.height_x
	var fx := clampf((x + data.origin_x) * data.height_res, 0.0, hw - 1.001)
	var fz := clampf((z + data.origin_z) * data.height_res, 0.0, data.height_z - 1.001)
	var i := int(fx)
	var j := int(fz)
	var u := fx - i
	var v := fz - j
	var k := j * hw + i
	var h := data.height
	return lerpf(lerpf(h[k], h[k + 1], u), lerpf(h[k + hw], h[k + hw + 1], u), v)


func _cell(x: float, z: float) -> int:
	return clampi(floori(z + data.origin_z), 0, data.cells_z - 1) * data.cells_x \
		+ clampi(floori(x + data.origin_x), 0, data.cells_x - 1)


## Proportion de boue (0 = herbe ou goudron, 1 = boue profonde).
func mud_at(x: float, z: float) -> float:
	return data.mud[_cell(x, z)]


## Proportion de goudron (0 à 1).
func tar_at(x: float, z: float) -> float:
	return data.tar[_cell(x, z)]


## Distance signée au bord de l'arène (négative à l'intérieur).
func sdf(x: float, z: float) -> float:
	var r := data.corner_r
	var qx := absf(x) - (data.half_x - r)
	var qz := absf(z) - (data.half_z - r)
	return Vector2(maxf(qx, 0.0), maxf(qz, 0.0)).length() + minf(maxf(qx, qz), 0.0) - r


func sdf_normal(x: float, z: float) -> Vector2:
	var e := 0.05
	var n := Vector2(sdf(x + e, z) - sdf(x - e, z), sdf(x, z + e) - sdf(x, z - e))
	return n.normalized() if n.length() > 0.0 else Vector2.ZERO


# ---------------------------------------------------------------- construction

func _build_ground() -> void:
	var hw := data.height_x
	var hh := data.height_z
	var hgt := data.height
	var n := hw * hh
	var verts := PackedVector3Array()
	var norms := PackedVector3Array()
	var cols := PackedColorArray()
	verts.resize(n)
	norms.resize(n)
	cols.resize(n)
	var step := 1.0 / data.height_res
	for j in hh:
		var z := j * step - data.origin_z
		for i in hw:
			var k := j * hw + i
			var x := i * step - data.origin_x
			verts[k] = Vector3(x, hgt[k], z)
			var hl := hgt[k - 1] if i > 0 else hgt[k]
			var hr := hgt[k + 1] if i < hw - 1 else hgt[k]
			var hd := hgt[k - hw] if j > 0 else hgt[k]
			var hu := hgt[k + hw] if j < hh - 1 else hgt[k]
			norms[k] = Vector3(hl - hr, 2.0 * step, hd - hu).normalized()
			# r = boue, g = goudron (mélange des textures dans shaders/ground.gdshader)
			var c := _cell(x, z)
			cols[k] = Color(data.mud[c], data.tar[c], 0.0)
	var idx := PackedInt32Array()
	idx.resize((hw - 1) * (hh - 1) * 6)
	var t := 0
	for j in hh - 1:
		for i in hw - 1:
			var a := j * hw + i
			# Godot affiche les faces dont les sommets tournent dans le sens horaire.
			idx[t] = a
			idx[t + 1] = a + 1
			idx[t + 2] = a + hw
			idx[t + 3] = a + 1
			idx[t + 4] = a + hw + 1
			idx[t + 5] = a + hw
			t += 6
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = norms
	arrays[Mesh.ARRAY_COLOR] = cols
	arrays[Mesh.ARRAY_INDEX] = idx
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/ground.gdshader")
	mat.set_shader_parameter("atlas_albedo", preload("res://assets/textures/ground_a2k.jpg"))
	mat.set_shader_parameter("atlas_normal", preload("res://assets/textures/ground_n2k.jpg"))
	mesh.surface_set_material(0, mat)

	var mi := MeshInstance3D.new()
	mi.name = "Sol"
	mi.mesh = mesh
	add_child(mi)

	var body := StaticBody3D.new()
	body.name = "SolCollision"
	var shape := CollisionShape3D.new()
	shape.shape = mesh.create_trimesh_shape()
	body.add_child(shape)
	add_child(body)


## Mur de béton tout autour, posé sur le bord (sdf = 0).
func _build_wall() -> void:
	var r := data.corner_r
	var cx := data.half_x - r
	var cz := data.half_z - r
	var pts := PackedVector2Array()
	var corners := [Vector2(cx, cz), Vector2(-cx, cz), Vector2(-cx, -cz), Vector2(cx, -cz)]
	for q in 4:
		var c: Vector2 = corners[q]
		for s in 13:
			var ang := (q + s / 12.0) * PI * 0.5
			pts.append(c + Vector2(cos(ang), sin(ang)) * r)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var th := 0.5
	var top := data.bank + WALL_H
	var u := 0.0
	for i in pts.size():
		var p0 := pts[i]
		var p1 := pts[(i + 1) % pts.size()]
		var seg := p0.distance_to(p1)
		var o0 := p0 + sdf_normal(p0.x, p0.y) * th
		var o1 := p1 + sdf_normal(p1.x, p1.y) * th
		var y0 := height_at(p0.x, p0.y) - 0.3
		var y1 := height_at(p1.x, p1.y) - 0.3
		# face intérieure, dessus, face extérieure
		_quad(st, Vector3(p0.x, y0, p0.y), Vector3(p1.x, y1, p1.y), Vector3(p1.x, top, p1.y), Vector3(p0.x, top, p0.y), u, seg)
		_quad(st, Vector3(p0.x, top, p0.y), Vector3(p1.x, top, p1.y), Vector3(o1.x, top, o1.y), Vector3(o0.x, top, o0.y), u, seg)
		_quad(st, Vector3(o0.x, top, o0.y), Vector3(o1.x, top, o1.y), Vector3(o1.x, 0.0, o1.y), Vector3(o0.x, 0.0, o0.y), u, seg)
		u += seg
	st.generate_normals()
	var mesh := st.commit()
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = preload("res://assets/textures/concrete.jpg")
	mat.albedo_color = Color(0.85, 0.83, 0.8)
	mat.roughness = 0.9
	mat.uv1_scale = Vector3(0.25, 0.25, 1.0)
	mesh.surface_set_material(0, mat)
	var mi := MeshInstance3D.new()
	mi.name = "Mur"
	mi.mesh = mesh
	add_child(mi)
	var body := StaticBody3D.new()
	body.name = "MurCollision"
	var shape := CollisionShape3D.new()
	shape.shape = mesh.create_trimesh_shape()
	body.add_child(shape)
	add_child(body)


func _quad(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3, u: float, seg: float) -> void:
	var ua := Vector2(u, a.y)
	var ub := Vector2(u + seg, b.y)
	var uc := Vector2(u + seg, c.y)
	var ud := Vector2(u, d.y)
	# Godot affiche les faces dont les sommets tournent dans le sens horaire.
	for pair in [[a, ua], [c, uc], [b, ub], [a, ua], [d, ud], [c, uc]]:
		st.set_uv(pair[1])
		st.add_vertex(pair[0])
