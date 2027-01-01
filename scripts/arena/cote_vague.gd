class_name CoteVague
extends MeshInstance3D
## La grande vague du tsunami de Pacific Fury : un ruban de 250 m et plus, qui avance avec le front (Tsunami.state) et suit
## les courbes du chemin de l'eau sur la plage (Tsunami.path). Son profil en travers vient d'une table (CoteData.WAVE_B64,
## tools/cote_vague.py), lue par le shader à l'heure de chaque colonne : la houle se dresse, sa lèvre tombe en chute libre,
## rejaillit, puis le bourrelet d'écume traverse la plage, monte sur les rampes des dunes et y meurt.
## Aucune simulation ; caché hors du tsunami. Au fond du couloir de l'ouest, la nappe d'inondation porte seule le front.
## Même table et mêmes calculs que vague() dans docs/index.html.

const N_COL := 63              # colonnes de la table, tous les 4 m de x = -124 à 124
const ROWS := 71               # rangées de la table : avancée sur la plage, tous les 2 m
const BACK := 20.0             # l'arrière du ruban repose sur l'eau, 20 m derrière le front

static var _prof: ImageTexture        # profil : un texel par rang et par instant (x, y, tangente)
static var _pts := PackedVector2Array()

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
	if _pts.is_empty():
		_load()
	mat.set_shader_parameter("prof", _prof)
	mist.set_shader_parameter("prof", _prof)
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


## Lit la table du profil, une fois pour toutes.
static func _load() -> void:
	var w: Array = CoteData.WAVE
	var nt := int(w[2])
	var nr := int(w[3])
	var raw := Marshalls.base64_to_raw(CoteData.WAVE_B64)
	_pts.resize(nt * nr)
	for i in nt * nr:
		_pts[i] = Vector2(float(w[7]) + float(w[8]) * (raw[i * 4] * 256 + raw[i * 4 + 1]) / 65535.0,
			float(w[9]) + float(w[10]) * (raw[i * 4 + 2] * 256 + raw[i * 4 + 3]) / 65535.0)
	var dat := PackedFloat32Array()
	for t in nt:
		for r in nr:
			var p := _pts[t * nr + r]
			var d := (_pts[t * nr + mini(r + 1, nr - 1)] - _pts[t * nr + maxi(r - 1, 0)]).normalized()
			dat.append_array([p.x, p.y, d.x, d.y])
	_prof = ImageTexture.create_from_image(Image.create_from_data(nr, nt, false, Image.FORMAT_RGBAF, dat.to_byte_array()))


## Point du profil (en hauteurs de crête) au rang r, k secondes après le départ de la lèvre.
static func point(k: float, r: int) -> Vector2:
	var w: Array = CoteData.WAVE
	var f := clampf((k - float(w[0])) / float(w[1]), 0.0, float(w[2]) - 1.001)
	var i := int(f)
	var nr := int(w[3])
	return _pts[i * nr + r].lerp(_pts[(i + 1) * nr + r], f - i)


## Avance (s) de la colonne x sur le milieu de la vague : la lèvre court le long de la crête (wave_t du shader).
static func lead(x: float) -> float:
	return 0.72 * sin(x * 0.047 + 1.3) + 0.45 * sin(x * 0.101 + 4.0) + 0.22 * sin(x * 0.23 + 2.0)


## Le ruban : x en mètres, y = rang du profil, z = longueur le long du profil, pour une crête de 1 m.
func _build_mesh() -> void:
	var low := Quality.level() == 0
	var w: Array = CoteData.WAVE
	var nr := int(w[3])
	var crest := int(w[4])
	var tip := crest + int(w[5])
	var pas: float = [4.0, 2.0, 1.25, 1.0][Quality.level()]
	var xs := PackedFloat32Array([-900.0, -700.0, -540.0, -420.0, -330.0, -260.0, -210.0, -180.0, -160.0, -145.0, -134.0])
	var x := -124.0
	while x <= 124.01:
		xs.append(x)
		x += pas
	xs.append_array([134.0, 145.0, 160.0, 180.0, 210.0, 260.0, 330.0, 420.0, 540.0, 700.0, 900.0])
	# Low : un rang sur trois à l'arrière, un sur deux ailleurs.
	var rs := PackedInt32Array()
	for r in nr:
		if not low or (r % 3 == 0 if r < crest else r % 2 == 0):
			rs.append(r)
	var nu := rs.size()
	var arc := PackedFloat32Array([0.0])
	for r in range(1, nr):
		arc.append(arc[r - 1] + point(2.0, r).distance_to(point(2.0, r - 1)))
	var v := PackedVector3Array()
	for i in xs.size():
		for r in rs:
			v.append(Vector3(xs[i], r, arc[r]))
	var idx := PackedInt32Array()
	# La lèvre, du bout vers la crête, avant la face et l'arrière qu'elle cache.
	var order := PackedInt32Array()
	for k in range(nu - 2, -1, -1):
		if rs[k] >= crest and rs[k] < tip:
			order.append(k)
	for k in range(nu - 2, -1, -1):
		if rs[k] < crest or rs[k] >= tip:
			order.append(k)
	for r in order:
		for i in xs.size() - 1:
			var a := i * nu + r
			idx.append_array([a, a + nu, a + 1, a + 1, a + nu, a + nu + 1])      # sens horaire vu de l'extérieur
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_INDEX] = idx
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	m.custom_aabb = AABB(Vector3(-1200.0, -8.0, -1100.0), Vector3(2400.0, 44.0, 1240.0))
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
## hauteur. Au bas des rampes, elle commence à s'affaisser ; arrivée à la limite de l'eau, elle finit de s'y étaler.
func _build_table() -> void:
	_tab.resize(ROWS * N_COL * 4)
	_east.resize(N_COL)
	_col.resize(N_COL)
	for i in N_COL:
		var x := -124.0 + 4.0 * i
		var sh := CoteData.shore_z(x)
		_east[i] = 1.0 - 0.68 * smoothstep(54.0, 90.0, x)
		var out := 1.0 - smoothstep(110.0, 124.0, x)      # à l'ouest, elle court sur le front de mer
		var xm := clampf(x, -108.0, 108.0)          # hors de l'enceinte, la vague prolonge celle du bord
		var last := sh                             # limite de l'eau dans cette colonne
		while last < 76.0 and Tsunami.edge(xm, last + 0.25) > 0.0:
			last += 0.25
		var stop := Tsunami.path(xm, last)
		var z := sh
		for r in ROWS:
			var want := r * 2.0
			while z < last and Tsunami.path(xm, z) < want:
				z += 0.25
			var k := (r * N_COL + i) * 4
			_tab[k] = z - sh
			_tab[k + 1] = (1.0 - smoothstep(stop - 30.0, stop + 24.0, want)) * smoothstep(0.0, 8.0, Tsunami.edge(xm, z - 8.0)) * out \
				* (1.0 - 0.6 * clampf(arena.height_at(xm, z) / float(CoteData.TSU[8]), 0.0, 1.0))      # ce qu'elle grimpe, elle le perd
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
		var ed := smoothstep(0.0, 12.0, -f)
		for i in N_COL:
			var a := (r * N_COL + i) * 4
			var b := a + N_COL * 4
			_col[i] = Vector4(lerpf(_tab[a], _tab[b], u), lerpf(1.0, lerpf(_tab[a + 1], _tab[b + 1], u), ed) * _east[i],
				lerpf(s[1], lerpf(_tab[a + 2], _tab[b + 2], u), smoothstep(0.0, 4.0, -f)), lerpf(_tab[a + 3], _tab[b + 3], u))
	for m: ShaderMaterial in [mat, mist]:
		m.set_shader_parameter("col", _col)
		m.set_shader_parameter("vg", Vector4(s[7], s[8], smoothstep(2.0, -10.0, f), s[9]))
