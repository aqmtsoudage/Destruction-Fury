extends Node3D
## Arène « Stade » : sol en terre avec bosses, deux tremplins, bords relevés
## en goudron (comme un ovale) et un mur de béton tout autour.
## Le relief est calculé avec les mêmes formules que le jeu web, puis transformé
## en maillage (ce qu'on voit) et en forme de collision (ce que touchent les roues).

# Dimensions du Stade dans le jeu web (demi-longueur, demi-largeur, rayon des coins).
const AX := 75.0
const AZ := 50.0
const AR := 21.0
const BANK := 2.6          # hauteur des bords relevés
const STEP := 0.5          # un point de relief tous les 50 cm
const MARGIN := 6.0        # sol plat au-delà du mur
const WALL_H := 1.6
const WALL_T := 0.6

# Bosses rondes [x, z, rayon x, rayon z, hauteur], ondulations et tremplins [x, z, sens].
const MOUNDS := [[-30, -17, 7, 7, 0.95], [30, 17, 7, 7, 0.95], [-22, 25, 5.6, 8.4, 0.7], [22, -25, 5.6, 8.4, 0.7],
	[-58, 24, 8.4, 5.6, 0.78], [58, -24, 8.4, 5.6, 0.78], [-62, -14, 5.6, 5.6, 0.6], [62, 14, 5.6, 5.6, 0.6]]
const WASH := [[-6, -19], [0, -19], [6, -19], [-6, 19], [0, 19], [6, 19]]
const RAMPS := [[-46, -4, 1], [46, 4, -1]]
# Zones goudronnées [cx, cz, demi-x, demi-z, rayon de coin].
const TAR_ZONES := [[0, 0, 15, 9.5, 4], [10, 33, 30, 3.5, 2], [-10, -33, 30, 3.5, 2]]

const GROUND_TEX := preload("res://assets/textures/ground_a1k.jpg")
const CONCRETE_TEX := preload("res://assets/textures/concrete.jpg")
const GROUND_SHADER := preload("res://scripts/ground.gdshader")


func _ready() -> void:
	add_to_group("arena")
	_build_ground()
	_build_walls()


# ---------- formules du relief (identiques au jeu web) ----------

static func _smooth(a: float, b: float, x: float) -> float:
	return smoothstep(a, b, x)


## Distance signée au bord de l'arène : négative dedans, positive dehors.
static func sdf(x: float, z: float) -> float:
	var qx := absf(x) - (AX - AR)
	var qz := absf(z) - (AZ - AR)
	return Vector2(maxf(qx, 0.0), maxf(qz, 0.0)).length() + minf(maxf(qx, qz), 0.0) - AR


static func _bank_w(x: float, z: float) -> float:
	return lerpf(11.0, 7.5, _smooth(-6, 0, absf(x) - (AX - AR)) * _smooth(-6, 0, absf(z) - (AZ - AR)))


static func _bank_fn(x: float, z: float) -> float:
	var w := _bank_w(x, z)
	var t := clampf((sdf(x, z) + w) / w, 0.0, 1.0)
	return BANK * pow(t, 1.7)


static func _bank_band(x: float, z: float) -> float:
	var w := _bank_w(x, z)
	return _smooth(-w - 1.6, -w - 1.0, sdf(x, z))


## Part de goudron au point (0 = terre, 1 = goudron). Le goudron accroche plus.
static func tar_at(x: float, z: float) -> float:
	var t := 0.0
	for zn in TAR_ZONES:
		var qx: float = absf(x - zn[0]) - (zn[2] - zn[4])
		var qz: float = absf(z - zn[1]) - (zn[3] - zn[4])
		var d: float = Vector2(maxf(qx, 0.0), maxf(qz, 0.0)).length() + minf(maxf(qx, qz), 0.0) - zn[4]
		t = maxf(t, clampf(0.5 - d / 1.2, 0.0, 1.0))
	return maxf(t, _bank_band(x, z))


## Hauteur du sol au point (x, z).
static func height_at(x: float, z: float) -> float:
	var h := 0.0
	for m in MOUNDS:
		var u: float = (x - m[0]) / m[2]
		var v: float = (z - m[1]) / m[3]
		h += m[4] * exp(-2.0 * (u * u + v * v))
	for w in WASH:
		var u: float = (x - w[0]) / 1.4
		var v: float = (z - w[1]) / 4.5
		h += 0.32 * exp(-2.0 * (u * u + v * v * v * v))
	for r in RAMPS:
		var u: float = (x - r[0]) * r[2]
		var lat: float = 1.0 - _smooth(2.2, 3.6, absf(z - r[1]))
		if lat > 0.0:
			h += 1.25 * lat * (_smooth(-7, 0, u) if u < 0.0 else 1.0 - _smooth(0, 2.4, u))
	return maxf(0.0, h) * clampf(-sdf(x, z) / 9.0, 0.0, 1.0) * (1.0 - tar_at(x, z)) + _bank_fn(x, z)


# ---------- construction ----------

func _build_ground() -> void:
	var x0 := -AX - MARGIN
	var z0 := -AZ - MARGIN
	var nx := int((2.0 * (AX + MARGIN)) / STEP) + 1
	var nz := int((2.0 * (AZ + MARGIN)) / STEP) + 1

	var heights := PackedFloat32Array()
	heights.resize(nx * nz)
	for j in nz:
		for i in nx:
			heights[j * nx + i] = height_at(x0 + i * STEP, z0 + j * STEP)

	var verts := PackedVector3Array()
	var norms := PackedVector3Array()
	var cols := PackedColorArray()
	var uvs := PackedVector2Array()
	verts.resize(nx * nz)
	norms.resize(nx * nz)
	cols.resize(nx * nz)
	uvs.resize(nx * nz)
	for j in nz:
		for i in nx:
			var x := x0 + i * STEP
			var z := z0 + j * STEP
			var k := j * nx + i
			verts[k] = Vector3(x, heights[k], z)
			# Pente du sol, mesurée avec les points voisins, pour l'éclairage.
			var hl := heights[j * nx + maxi(i - 1, 0)]
			var hr := heights[j * nx + mini(i + 1, nx - 1)]
			var hd := heights[maxi(j - 1, 0) * nx + i]
			var hu := heights[mini(j + 1, nz - 1) * nx + i]
			norms[k] = Vector3(hl - hr, 2.0 * STEP, hd - hu).normalized()
			cols[k] = Color(tar_at(x, z), 0, 0)
			uvs[k] = Vector2(x, z)

	# Deux triangles par case de la grille.
	var idx := PackedInt32Array()
	idx.resize((nx - 1) * (nz - 1) * 6)
	var n := 0
	for j in nz - 1:
		for i in nx - 1:
			var a := j * nx + i
			var c := a + nx
			idx[n] = a
			idx[n + 1] = a + 1
			idx[n + 2] = c
			idx[n + 3] = a + 1
			idx[n + 4] = c + 1
			idx[n + 5] = c
			n += 6

	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = norms
	arrays[Mesh.ARRAY_COLOR] = cols
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = idx
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)

	var mat := ShaderMaterial.new()
	mat.shader = GROUND_SHADER
	mat.set_shader_parameter("atlas", GROUND_TEX)
	mesh.surface_set_material(0, mat)

	var mi := MeshInstance3D.new()
	mi.name = "Sol"
	mi.mesh = mesh
	add_child(mi)

	var body := StaticBody3D.new()
	body.name = "SolCollision"
	var cs := CollisionShape3D.new()
	cs.shape = mesh.create_trimesh_shape()
	body.add_child(cs)
	add_child(body)


## Mur de béton qui suit le bord arrondi de l'arène.
func _build_walls() -> void:
	var pts: Array[Vector2] = []
	var seg := 10
	var corners := [Vector2(AX - AR, AZ - AR), Vector2(-(AX - AR), AZ - AR), Vector2(-(AX - AR), -(AZ - AR)), Vector2(AX - AR, -(AZ - AR))]
	for c in 4:
		for s in seg + 1:
			var a := c * PI * 0.5 + s * (PI * 0.5) / seg
			pts.append(corners[c] + Vector2(cos(a), sin(a)) * (AR + WALL_T * 0.5))

	var mat := StandardMaterial3D.new()
	mat.albedo_texture = CONCRETE_TEX
	mat.uv1_triplanar = true
	mat.uv1_scale = Vector3(0.25, 0.25, 0.25)

	var body := StaticBody3D.new()
	body.name = "Murs"
	add_child(body)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in pts.size():
		var p0: Vector2 = pts[i]
		var p1: Vector2 = pts[(i + 1) % pts.size()]
		var length := p0.distance_to(p1)
		if length < 0.01:
			continue
		var mid := (p0 + p1) * 0.5
		var size := Vector3(WALL_T, WALL_H + BANK + 1.0, length + 0.3)
		var xf := Transform3D(Basis(Vector3.UP, atan2(p1.x - p0.x, p1.y - p0.y)), Vector3(mid.x, BANK - 1.0 + size.y * 0.5, mid.y))
		var box := BoxMesh.new()
		box.size = size
		st.append_from(box, 0, xf)
		var cs := CollisionShape3D.new()
		var shape := BoxShape3D.new()
		shape.size = size
		cs.shape = shape
		cs.transform = xf
		body.add_child(cs)
	var mi := MeshInstance3D.new()
	mi.name = "MursVisuel"
	mi.mesh = st.commit()
	mi.material_override = mat
	add_child(mi)
