class_name ArenaCorn
extends Node3D
## Maïs de l'arène Champ de maïs : des plants de 2 m plantés en rangs (0,75 m entre les rangs)
## dans les zones Arena.CORN. Une voiture qui roule dedans les couche dans son sens de marche ;
## ils restent couchés jusqu'au match suivant (reset). Un seul MultiMesh pour tous les plants.

const ROW := 0.75           # écart entre deux rangs (m)
const CELL := 2.0           # taille des cases de la grille de recherche (m)
const HEIGHT := 2.0         # hauteur d'un plant (m)

var arena: Arena
var _mm: MultiMesh
var _pos: PackedVector3Array = PackedVector3Array()
var _yaw: PackedFloat32Array = PackedFloat32Array()
var _flat: PackedByteArray = PackedByteArray()
var _grid := {}             # Vector2i -> PackedInt32Array des plants de la case
var _tick := 0
var _mat: ShaderMaterial


func _init(p_arena: Arena) -> void:
	arena = p_arena
	name = "Mais"


func _ready() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 2026
	# Plus serré avec les matériaux High / xHigh (un plant tous les 0,5 m dans le rang, sinon 0,75 m).
	var step := 0.5 if Quality.hq() else 0.75
	for zi in Arena.CORN.size():
		var c: Array = Arena.CORN[zi]
		# Rangs qui serpentent (Arena.corn_row), coupés au bord ondulé de la zone (Arena.corn_edge).
		var z: float = c[1] - c[3] * 1.25 + ROW * 0.5
		while z < c[1] + c[3] * 1.25:
			var x: float = c[0] - c[2] * 1.25 + step * 0.5
			while x < c[0] + c[2] * 1.25:
				var px := x + rng.randf_range(-0.12, 0.12)
				var pz := z + Arena.corn_row(zi, x) + rng.randf_range(-0.08, 0.08)
				x += step
				if Arena.corn_edge(zi, px, pz) > 0.0 or arena.sdf(px, pz) > -1.5:
					continue
				var i := _pos.size()
				_pos.append(Vector3(px, arena.height_at(px, pz) - 0.05, pz))
				_yaw.append(rng.randf() * TAU)
				_flat.append(0)
				var key := Vector2i(floori(px / CELL), floori(pz / CELL))
				if not _grid.has(key):
					_grid[key] = PackedInt32Array()
				var a: PackedInt32Array = _grid[key]
				a.append(i)
				_grid[key] = a
			z += ROW
	_mm = MultiMesh.new()
	_mm.transform_format = MultiMesh.TRANSFORM_3D
	_mm.use_custom_data = true
	_mm.mesh = _plant_mesh(rng)
	_mm.instance_count = _pos.size()
	var mi := MultiMeshInstance3D.new()
	mi.name = "Plants"
	mi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	mi.multimesh = _mm
	_mat = ShaderMaterial.new()
	_mat.shader = preload("res://shaders/corn.gdshader")
	mi.material_override = _mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	reset()


## Relève tous les plants (nouveau match).
func reset() -> void:
	for i in _pos.size():
		_flat[i] = 0
		var s := 0.9 + 0.2 * fmod(i * 0.618, 1.0)
		_mm.set_instance_transform(i, Transform3D(Basis(Vector3.UP, _yaw[i]).scaled(Vector3(1.0, s, 1.0)), _pos[i]))
		_mm.set_instance_custom_data(i, Color(0, 0, 0, 0))


func _physics_process(_dt: float) -> void:
	_tick += 1
	if _tick % 3 != 0:
		return
	var m := arena.get_parent()
	var cs: Variant = m.get("cars") if m else null
	if not (cs is Array):
		return
	for c in cs:
		if is_instance_valid(c) and c is Car:
			_crush(c as Car)


## Couche les plants sous la voiture c (boîte de la carrosserie, un peu élargie).
func _crush(c: Car) -> void:
	var p := c.global_position
	if p.y - arena.height_at(p.x, p.z) > HEIGHT:
		return                      # passe au-dessus (saut)
	var t: Dictionary = VehicleTypes.TYPES[c.type_id]
	var hl: float = (c.hf + c.hr) * 0.5 + 0.25      # longueur actuelle, tôle enfoncée comprise
	var hw: float = float(t["W"]) * 0.5 + 0.25
	var fwd := c.global_basis.z
	fwd.y = 0.0
	if fwd.length_squared() < 1e-4:
		return
	fwd = fwd.normalized()
	var side := Vector3(fwd.z, 0.0, -fwd.x)
	var bc := p + fwd * (c.hf - c.hr) * 0.5         # milieu de la boîte de contact
	var r := float(t["L"]) * 0.5 + 0.75
	var v := c.linear_velocity
	var dir := Vector3(v.x, 0.0, v.z)
	if dir.length_squared() < 0.25:
		dir = fwd
	dir = dir.normalized()
	var n := 0
	for gx in range(floori((p.x - r) / CELL), floori((p.x + r) / CELL) + 1):
		for gz in range(floori((p.z - r) / CELL), floori((p.z + r) / CELL) + 1):
			var key := Vector2i(gx, gz)
			if not _grid.has(key):
				continue
			for i in _grid[key]:
				if _flat[i] != 0:
					continue
				var d := _pos[i] - bc
				if absf(d.dot(fwd)) > hl or absf(d.dot(side)) > hw:
					continue
				_flat[i] = 1
				n += 1
				# Couché dans le sens de marche (un peu de désordre), presque à plat.
				var ax := Vector3.UP.cross(dir.rotated(Vector3.UP, randf_range(-0.35, 0.35))).normalized()
				var b := Basis(ax, randf_range(1.3, 1.5)) * Basis(Vector3.UP, _yaw[i])
				_mm.set_instance_transform(i, Transform3D(b.scaled(Vector3(1.0, 0.92, 1.0)), _pos[i] + Vector3(0.0, 0.08, 0.0)))
				_mm.set_instance_custom_data(i, Color(1, 0, 0, 0))
	# Quelques feuilles qui volent.
	if n > 0 and Fx.inst:
		for k in mini(n, 6):
			var q := p + side * randf_range(-hw, hw) + fwd * randf_range(-hl, hl) + Vector3(0.0, 0.4, 0.0)
			Fx.inst.mud.emit(q, Vector3(v.x * 0.3 + randf_range(-1.5, 1.5), randf_range(1.5, 3.5), v.z * 0.3 + randf_range(-1.5, 1.5)),
				randf_range(0.8, 1.5), randf_range(0.08, 0.16), 0.0, Color(0.42, 0.55, 0.16, 1.0), 5.0)


## Un plant : tige, 6 feuilles retombantes, épi et panicule (couleur par sommet), base en y = 0.
static func _plant_mesh(rng: RandomNumberGenerator) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var stem := Color(0.36, 0.52, 0.16).srgb_to_linear()
	var leaf := Color(0.30, 0.50, 0.12).srgb_to_linear()
	var leaf_tip := Color(0.62, 0.62, 0.26).srgb_to_linear()
	var tassel := Color(0.80, 0.68, 0.38).srgb_to_linear()
	var cob := Color(0.70, 0.72, 0.36).srgb_to_linear()
	# Tige : deux bandes croisées.
	for a in [0.0, PI * 0.5]:
		var o := Vector3(cos(a), 0.0, sin(a)) * 0.035
		_quad(st, -o, o, o + Vector3(0.0, HEIGHT, 0.0), -o + Vector3(0.0, HEIGHT, 0.0), stem, stem)
	# Feuilles : partent de la tige, montent un peu puis retombent.
	for k in 6:
		var y := 0.45 + k * 0.22
		var a := k * 2.4 + rng.randf_range(-0.3, 0.3)
		var dir := Vector3(cos(a), 0.0, sin(a))
		var side := Vector3(-dir.z, 0.0, dir.x) * 0.055
		var ln := 0.75 - k * 0.05
		var p0 := Vector3(0.0, y, 0.0)
		var p1 := p0 + dir * ln * 0.5 + Vector3(0.0, 0.18, 0.0)
		var p2 := p0 + dir * ln + Vector3(0.0, -0.05, 0.0)
		_quad(st, p0 - side * 0.5, p0 + side * 0.5, p1 + side, p1 - side, leaf, leaf)
		_quad(st, p1 - side, p1 + side, p2, p2, leaf, leaf_tip)
	# Épi, panicule.
	var cb := Vector3(0.06, 1.05, 0.0)
	_quad(st, cb + Vector3(-0.04, 0.0, 0.0), cb + Vector3(0.04, 0.0, 0.0), cb + Vector3(0.05, 0.28, 0.0), cb + Vector3(-0.03, 0.28, 0.0), cob, cob)
	for a in [0.0, PI * 0.5]:
		var o := Vector3(cos(a), 0.0, sin(a)) * 0.1
		var t0 := Vector3(0.0, HEIGHT - 0.05, 0.0)
		_quad(st, t0 - o, t0 + o, t0 + o * 0.4 + Vector3(0.0, 0.32, 0.0), t0 - o * 0.4 + Vector3(0.0, 0.32, 0.0), tassel, tassel)
	st.generate_normals()
	return st.commit()


static func _quad(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3, c0: Color, c1: Color) -> void:
	for e in [[a, c0], [c, c1], [b, c0], [a, c0], [d, c1], [c, c1]]:
		st.set_color(e[1])
		st.add_vertex(e[0])
