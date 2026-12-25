class_name CoteVague
extends MeshInstance3D
## La grande vague du tsunami de Pacific Fury : un ruban de 250 m et plus, qui avance avec le front (Tsunami.state) et suit
## les courbes du chemin de l'eau sur la plage (Tsunami.path). Son profil en travers est fondu entre cinq dessins (SHAPES),
## au sommet près : houle, face dressée, lèvre qui s'enroule, lèvre qui retombe, rouleau d'écume (shaders/cote_vague.gdshader).
## Aucune simulation ; caché hors du tsunami. Au-delà de la grande plage, la nappe d'inondation porte seule le front.
## Même dessin et mêmes tables que vague() dans docs/index.html.

const N_COL := 63              # colonnes de la table, tous les 4 m de x = -124 à 124
const ROWS := 43               # rangées de la table : avancée sur la plage, tous les 2 m
const BACK := 20.0             # l'arrière du ruban repose sur l'eau, 20 m derrière le front
## Profils, de l'arrière au pied : [avancée, hauteur], pour une crête de 1 m. Points 5 à 8 : crête puis lèvre ; 9 à 11 :
## dessous de la lèvre et haut de la face ; 12 à 15 : face et pied.
const SHAPES := [
	[-3.6, -0.06, -2.7, 0.10, -2.0, 0.34, -1.5, 0.64, -1.15, 0.87, -0.85, 0.985, -0.65, 1.0, -0.5, 0.975, -0.38, 0.92, -0.28, 0.84, -0.18, 0.74, -0.06, 0.6, 0.1, 0.42, 0.32, 0.2, 0.62, 0.05, 0.95, -0.05],
	[-3.4, -0.06, -2.5, 0.14, -1.8, 0.40, -1.25, 0.69, -0.9, 0.89, -0.62, 0.985, -0.46, 1.0, -0.34, 0.985, -0.27, 0.94, -0.25, 0.87, -0.27, 0.77, -0.28, 0.62, -0.24, 0.42, -0.12, 0.2, 0.14, 0.05, 0.5, -0.05],
	[-3.2, -0.06, -2.3, 0.16, -1.6, 0.44, -1.05, 0.72, -0.68, 0.90, -0.34, 0.985, -0.02, 0.97, 0.24, 0.86, 0.40, 0.66, 0.30, 0.70, 0.10, 0.80, -0.2, 0.78, -0.42, 0.54, -0.36, 0.24, -0.06, 0.05, 0.35, -0.05],
	[-3.2, -0.06, -2.3, 0.18, -1.6, 0.44, -1.05, 0.70, -0.68, 0.85, -0.32, 0.91, 0.06, 0.86, 0.42, 0.62, 0.66, 0.06, 0.50, 0.24, 0.24, 0.56, -0.12, 0.66, -0.36, 0.46, -0.32, 0.2, -0.04, 0.04, 0.3, -0.05],
	[-3.4, -0.06, -2.4, 0.3, -1.7, 0.52, -1.15, 0.68, -0.78, 0.78, -0.5, 0.82, -0.28, 0.8, -0.1, 0.73, 0.02, 0.64, 0.09, 0.55, 0.14, 0.45, 0.17, 0.35, 0.18, 0.25, 0.18, 0.15, 0.19, 0.05, 0.22, -0.05],
]

var arena: Arena
var mat: ShaderMaterial               # le ruban d'eau
var mist: ShaderMaterial              # les deux voiles d'embruns
var _tab := PackedFloat32Array()       # par rangée puis colonne : avancée du pied, part de la hauteur, sol au pied, eau derrière
var _east := PackedFloat32Array()      # part de la hauteur près du rivage : la dalle rocheuse de l'est brise la vague
var _col := PackedVector4Array()


func _init(p_arena: Arena) -> void:
	arena = p_arena
	name = "Grande vague"
	mat = _material(preload("res://shaders/cote_vague.gdshader"), 1)       # après la nappe, où l'arrière de la vague se fond
	mist = _material(preload("res://shaders/cote_embrun.gdshader"), 2)
	material_override = mat
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	visible = false
	_build_mesh()
	_build_mist()
	_build_table()


func _material(sh: Shader, prio: int) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = sh
	m.render_priority = prio
	var s: Array = CoteData.SHORE
	m.set_shader_parameter("shore_a", Vector4(s[0], s[1], s[2], s[3]))
	m.set_shader_parameter("shore_b", Vector3(s[4], s[5], s[6]))
	m.set_shader_parameter("sun_dir", CoteData.SUN.normalized())
	m.set_shader_parameter("lq", Quality.level() == 0)
	return m


## Point du profil k au rang u (0 à 1) et sa dérivée : courbe de Catmull-Rom par les 16 points de SHAPES.
static func _curve(k: int, u: float) -> Vector4:
	var a: Array = SHAPES[k]
	var t := clampf(u * 15.0, 0.0, 14.999)
	var i := int(t)
	var f := t - i
	var g := func(j: int) -> Vector2:
		j = clampi(j, 0, 15)
		return Vector2(a[j * 2], a[j * 2 + 1])
	var p0: Vector2 = g.call(i - 1)
	var p1: Vector2 = g.call(i)
	var p2: Vector2 = g.call(i + 1)
	var p3: Vector2 = g.call(i + 2)
	var c1 := p2 - p0
	var c2 := 2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3
	var c3 := 3.0 * (p1 - p2) + p3 - p0
	var p := p1 + 0.5 * f * (c1 + f * (c2 + f * c3))
	var d := (0.5 * (c1 + f * (2.0 * c2 + f * 3.0 * c3))).normalized()
	return Vector4(p.x, p.y, d.x, d.y)


## Le ruban : x en mètres, y = rang dans le profil, z = longueur le long du profil ; les cinq profils et leurs tangentes
## dans CUSTOM0 à CUSTOM3, UV et UV2.
func _build_mesh() -> void:
	var low := Quality.level() == 0
	var pas: float = [4.0, 2.0, 1.0, 1.0][Quality.level()]
	var xs := PackedFloat32Array([-900.0, -700.0, -540.0, -420.0, -330.0, -260.0, -210.0, -180.0, -160.0, -145.0, -134.0])
	var x := -124.0
	while x <= 124.01:
		xs.append(x)
		x += pas
	xs.append_array([134.0, 145.0, 160.0, 180.0, 210.0, 260.0, 330.0, 420.0, 540.0, 700.0, 900.0])
	# Rangs serrés sur la crête, la lèvre et la face.
	var us := PackedFloat32Array()
	var nu := 26 if low else 40
	for i in nu:
		var f := float(i) / (nu - 1)
		us.append(f + 0.055 * sin(TAU * f))      # plus serré au milieu (la lèvre)
	var arc := PackedFloat32Array()
	var last := _curve(2, 0.0)
	var sum := 0.0
	var j := 0
	for i in 241:
		var u := i / 240.0
		var c := _curve(2, u)
		sum += Vector2(c.x - last.x, c.y - last.y).length()
		last = c
		while j < nu and us[j] <= u + 1e-6:
			arc.append(sum)
			j += 1
	var v := PackedVector3Array()
	var uv := PackedVector2Array()
	var uv2 := PackedVector2Array()
	var cu: Array[PackedFloat32Array] = [PackedFloat32Array(), PackedFloat32Array(), PackedFloat32Array(), PackedFloat32Array()]
	for i in xs.size():
		for r in nu:
			var u := us[r]
			var c: Array[Vector4] = []
			for k in 5:
				c.append(_curve(k, u))
			v.append(Vector3(xs[i], u, arc[r]))
			uv.append(Vector2(c[4].x, c[4].y))
			uv2.append(Vector2(c[4].z, c[4].w))
			cu[0].append_array([c[0].x, c[0].y, c[1].x, c[1].y])
			cu[1].append_array([c[2].x, c[2].y, c[3].x, c[3].y])
			cu[2].append_array([c[0].z, c[0].w, c[1].z, c[1].w])
			cu[3].append_array([c[2].z, c[2].w, c[3].z, c[3].w])
	var idx := PackedInt32Array()
	# Du pied vers l'arrière : la lèvre est dessinée avant ce qu'elle cache.
	for r in range(nu - 2, -1, -1):
		for i in xs.size() - 1:
			var a := i * nu + r
			idx.append_array([a, a + nu, a + 1, a + 1, a + nu, a + nu + 1])      # sens horaire vu de l'extérieur
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_TEX_UV] = uv
	arr[Mesh.ARRAY_TEX_UV2] = uv2
	arr[Mesh.ARRAY_INDEX] = idx
	var fmt := 0
	for k in 4:
		arr[Mesh.ARRAY_CUSTOM0 + k] = cu[k]
		fmt |= Mesh.ARRAY_CUSTOM_RGBA_FLOAT << (Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT + k * Mesh.ARRAY_FORMAT_CUSTOM_BITS)
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr, [], {}, fmt)
	m.custom_aabb = AABB(Vector3(-1200.0, -8.0, -1100.0), Vector3(2400.0, 30.0, 1200.0))
	mesh = m


## Les deux voiles : x en mètres, y = hauteur dans le voile (0 à 1), z = 0 pour la crête, 1 pour le pied.
func _build_mist() -> void:
	var v := PackedVector3Array()
	var idx := PackedInt32Array()
	var nx := 63
	for foot in 2:
		var o := v.size()
		for i in nx:
			for r in 5:
				v.append(Vector3(-124.0 + 4.0 * i, r * 0.25, foot))
		for i in nx - 1:
			for r in 4:
				var a := o + i * 5 + r
				idx.append_array([a, a + 5, a + 1, a + 1, a + 5, a + 6])
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_INDEX] = idx
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	m.custom_aabb = mesh.custom_aabb
	var mi := MeshInstance3D.new()
	mi.name = "Embruns"
	mi.mesh = m
	mi.material_override = mist
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)


## Table des colonnes : où est le pied de la vague quand le front a parcouru P mètres sur la plage, et ce qui reste de sa
## hauteur (elle s'abaisse vers les dunes et la roche).
func _build_table() -> void:
	_tab.resize(ROWS * N_COL * 4)
	_east.resize(N_COL)
	_col.resize(N_COL)
	for i in N_COL:
		var x := -124.0 + 4.0 * i
		var sh := CoteData.shore_z(x)
		_east[i] = 1.0 - 0.94 * smoothstep(36.0, 76.0, x)
		var out := 1.0 - smoothstep(110.0, 124.0, absf(x))
		var xm := clampf(x, -108.0, 108.0)          # hors de l'enceinte, la vague prolonge celle du bord
		var z := sh
		for r in ROWS:
			var want := r * 2.0
			while z < 78.0 and Tsunami.path(xm, z) < want:
				z += 0.25
			var e := Tsunami.edge(xm, z)
			var ok := absf(Tsunami.path(xm, z) - want) < 1.5
			var k := (r * N_COL + i) * 4
			_tab[k] = z - sh
			_tab[k + 1] = (smoothstep(0.0, 13.0, e) if ok else 0.0) * out
			_tab[k + 2] = arena.height_at(xm, z)
			var zb := z - BACK
			var eb := Tsunami.edge(xm, zb)
			_tab[k + 3] = maxf(float(CoteData.TSU[2]), arena.height_at(xm, zb) + Tsunami.depth(eb)) if zb > sh else float(CoteData.TSU[2])
	# Adoucie d'une colonne à l'autre : pas de marche au passage des dunes.
	for pass_i in 2:
		for r in ROWS:
			var row := PackedFloat32Array()
			for i in N_COL:
				var a := maxi(i - 1, 0)
				var b := mini(i + 1, N_COL - 1)
				row.append(0.25 * (_tab[(r * N_COL + a) * 4 + 1] + 2.0 * _tab[(r * N_COL + i) * 4 + 1] + _tab[(r * N_COL + b) * 4 + 1]))
			for i in N_COL:
				_tab[(r * N_COL + i) * 4 + 1] = minf(row[i], _tab[(r * N_COL + i) * 4 + 1] + 0.12)


## Colonne à l'abscisse x (m), pour les embruns : avancée du pied depuis le rivage, part de la hauteur, sol au pied.
func at(x: float) -> Vector4:
	var t := clampf((x + 124.0) * 0.25, 0.0, N_COL - 1.001)
	return _col[int(t)].lerp(_col[int(t) + 1], t - int(t))


## Place la vague (s : Tsunami.state).
func update(s: PackedFloat32Array) -> void:
	var on := s[3] < 9000.0 and s[9] > 0.0
	visible = on
	if not on:
		return
	var f := s[3]
	if f >= 0.0:
		var near := 1.0 - smoothstep(4.0, 60.0, f)
		for i in N_COL:
			_col[i] = Vector4(-f, lerpf(1.0, _east[i], near), s[1], s[2])
	else:
		var t := clampf(-f * 0.5, 0.0, ROWS - 1.001)
		var r := int(t)
		var u := t - r
		var ed := smoothstep(0.0, 6.0, -f)
		for i in N_COL:
			var a := (r * N_COL + i) * 4
			var b := a + N_COL * 4
			_col[i] = Vector4(lerpf(_tab[a], _tab[b], u), lerpf(1.0, lerpf(_tab[a + 1], _tab[b + 1], u), ed) * _east[i],
				lerpf(s[1], lerpf(_tab[a + 2], _tab[b + 2], u), smoothstep(0.0, 4.0, -f)), lerpf(_tab[a + 3], _tab[b + 3], u))
	for m: ShaderMaterial in [mat, mist]:
		m.set_shader_parameter("col", _col)
		m.set_shader_parameter("vg", Vector4(s[7], s[8], smoothstep(2.0, -10.0, f), s[9]))
