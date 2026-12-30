class_name Tribune
extends Node3D
## Tribunes du Stade, du Stade XL, de la Clairière et du Dôme : un rang continu de sièges et de spectateurs par gradin (rendu Blender de
## 120 personnes, tools/blender/blend_tribune.py ; shaders/tribune.gdshader), travées, escaliers, bouches d'accès et
## garde-corps. Un seul dessin pour tout le public, moins de triangles que les figurines. Mêmes mesures que le bloc des rangs
## (RGS) de docs/index.html. Les autres arènes gardent les gradins d'ArenaDecor. KINDS : les arènes de stade (sol usé, murets,
## lumière du jour) ; le Dôme a les mêmes rangs sans en faire partie.

const Structures := preload("res://scripts/arena/structures.gd")
const SEAT := 0.55          # largeur d'une place (m)
const VT := 4               # premier rang d'une bouche d'accès, qui en occupe trois
const KINDS := [Arena.STADE, Arena.CLAIRIERE, Arena.STADE_XL]

var dec: ArenaDecor
var mat: ShaderMaterial
## Têtes de spectateurs (flashs, confettis), pancartes [position, lacet] et drapeaux [position, nx, nz].
var heads := PackedVector3Array()
var signs: Array = []
var flags: Array = []

var _r0: Array
var _tot := 0.0
var _a := 0.0               # début et fin des gradins le long du premier rang (Clairière : côté sud seulement)
var _n := 0                 # nombre d'escaliers
var _open := false          # gradins qui ne font pas le tour
var _rng := RandomNumberGenerator.new()


## Textures déjà préparées, gardées d'une partie à l'autre dans ces arènes et au Dôme ; ArenaDecor les libère dans les autres.
static var cache: Dictionary = {}
static var _cache_tx := -1         # réglage Textures de ces copies


## Eau réaliste (shaders/inc/eau.gdshaderinc) : ses images, dès Standard (dès High sur téléphone) ; en dessous, l'eau calculée.
static func eau(m: ShaderMaterial, ecume := true) -> void:
	if Quality.level() == 0 or Quality._phone() and not Quality.hq():
		return
	m.set_shader_parameter("eau", true)
	m.set_shader_parameter("eau_hq", Quality.xq())
	m.set_shader_parameter("eau_tex", tex("eau.jpg"))
	if ecume:
		m.set_shader_parameter("ecume_tex", tex("ecume.jpg"))


## Texture avec ses niveaux de détail (l'import par défaut n'en fabrique pas toujours). n : nom sans extension (.webp), ou complet.
static func tex(n: String) -> Texture2D:
	var tx := Quality.value("tx")
	if tx != _cache_tx:
		cache.clear()
		_cache_tx = tx
	if cache.has(n):
		return cache[n]
	var t := load("res://assets/textures/" + (n if n.contains(".") else n + ".webp")) as Texture2D
	var im := t.get_image()
	if im != null and not im.has_mipmaps():
		if im.is_compressed():
			im.decompress()
		im.generate_mipmaps()
		t = ImageTexture.create_from_image(im)
	cache[n] = t
	return t


func _init(p_dec: ArenaDecor) -> void:
	dec = p_dec
	name = "Tribune"
	_rng.seed = 500 + dec.kind
	_open = dec.kind == Arena.CLAIRIERE
	_r0 = dec.ring(dec.D0)
	_tot = _r0[_r0.size() - 1][4]
	_a = _r0[2 * (ArenaDecor.NC + 1)][4] if _open else 0.0
	_n = roundi((_tot - _a) / (16.0 if dec.kind == Arena.STADE_XL else 13.0))
	_rows()
	_stairs()
	_rail()
	_people()


## Abscisse de l'escalier k.
func _ax(k: int) -> float:
	return _a + (k + 0.5) * (_tot - _a) / _n


static func _has_gate(k: int) -> bool:
	return k % 3 == 1


## Point [x, z, nx, nz] à d mètres du bord, à l'abscisse x du premier rang (les anneaux ont les mêmes segments).
func _at(d: float, x: float) -> Array:
	var j := 0
	while j < _r0.size() - 2 and float(_r0[j + 1][4]) < x:
		j += 1
	var den := float(_r0[j + 1][4]) - float(_r0[j][4])
	var f := clampf((x - float(_r0[j][4])) / (den if den > 0.0 else 1.0), 0.0, 1.0)
	var r := dec.ring(d)
	return range(4).map(func(i: int) -> float: return lerpf(r[j][i], r[j + 1][i], f))


## Rangs : une bande de 2,2 m de haut par gradin et par bloc, posée au droit des sièges.
func _rows() -> void:
	var v := PackedVector3Array()
	var nm := PackedVector3Array()
	var uv := PackedVector2Array()
	var cd := PackedFloat32Array()
	var ix := PackedInt32Array()
	var prev := {}
	for t in dec.NT:
		var d: float = dec.D0 + (t + 0.55) * dec.TD
		var h := dec.row_h(t)
		var rg := dec.ring(d)
		for k in range(-1 if _open else 0, _n):
			var gap := func(q: int) -> float: return 1.75 if _has_gate(q) and t >= VT and t < VT + 3 else 0.62
			var a: float = _a + 0.1 if k < 0 else _ax(k) + float(gap.call(k))
			var b: float
			if k == _n - 1:
				b = _tot - 0.1 if _open else _ax(0) + _tot - float(gap.call(0))
			else:
				b = _ax(k + 1) - float(gap.call(k + 1))
			var pt: Array = [_at(d, a)]
			for q in 2:
				for i in _r0.size() - 1:
					var x: float = float(_r0[i][4]) + q * _tot
					if x > a + 0.05 and x < b - 0.05 and (q > 0 or i > 0):
						pt.append(rg[i])
			pt.append(_at(d, b - _tot if b > _tot else b))
			var cu := PackedFloat32Array([0.0])
			for i in range(1, pt.size()):
				cu.append(cu[i - 1] + Vector2(pt[i][0] - pt[i - 1][0], pt[i][1] - pt[i - 1][1]).length())
			var ln := cu[cu.size() - 1]
			var n := maxi(1, roundi(ln / SEAT))
			var o := _rng.randi() % 32
			var st: int = (int(prev.get(k, 3)) + 1 + _rng.randi() % 3) % 4      # jamais la même bande que le rang du dessous
			prev[k] = st
			var sd := st + (floorf(_rng.randf() * 60.0) + 2.5) / 64.0
			for i in pt.size():
				var p: Array = pt[i]
				var c := v.size()
				var u := (o + cu[i] / ln * n) / 32.0
				for e in 2:
					v.append(Vector3(p[0], h - 0.01 + e * 2.2, p[1]))
					nm.append(Vector3(-float(p[2]) * 0.7, 0.72, -float(p[3]) * 0.7))
					uv.append(Vector2(u, 1.0 - (st + e) * 0.25))
					cd.append_array([sd, float(t) / (dec.NT - 1), (a + cu[i] / ln * (b - a)) / _tot])
				if i > 0:
					ix.append_array([c - 2, c + 1, c, c - 2, c - 1, c + 1])
	var arr: Array = []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_NORMAL] = nm
	arr[Mesh.ARRAY_TEX_UV] = uv
	arr[Mesh.ARRAY_CUSTOM0] = cd
	arr[Mesh.ARRAY_INDEX] = ix
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr, [], {}, Mesh.ARRAY_CUSTOM_RGB_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
	mat = ShaderMaterial.new()
	mat.shader = preload("res://shaders/tribune.gdshader")
	mat.set_shader_parameter("image", tex("tribune" + ("4k" if Quality.pc() else "2k" if Quality.value("tx") >= 2 else "1k")))
	var k_cr := dec.k_crowd * 100.0
	mat.set_shader_parameter("part", minf(0.86, k_cr * 0.0095) if _open else minf(0.95, k_cr * 0.0115))
	if dec.kind == Arena.DOME:
		mat.set_shader_parameter("gain", 0.74)      # gradins dans la pénombre, la piste ressort
	_add(mesh, mat, "Rangs")


func _add(mesh: Mesh, m: Material, n: String) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = n
	mi.mesh = mesh
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	return mi


## Escaliers : une pente par travée, marches peintes ; une bouche d'accès toutes les trois travées.
func _stairs() -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var kf := float(dec.KS) / dec.NT
	var gates: Array[Transform3D] = []
	for k in _n:
		var a := _at(dec.D0, _ax(k))
		var b := _at(dec.DB, _ax(k))
		var runs: Array = []
		for s: Array in ([[0.0, float(VT) / dec.NT], [float(VT + 3) / dec.NT, 1.0]] if _has_gate(k) else [[0.0, 1.0]]):
			# Dôme : la pente change au rang KS, l'escalier se plie au même endroit.
			if float(s[0]) < kf and kf < float(s[1]):
				runs.append([s[0], kf])
				runs.append([kf, s[1]])
			else:
				runs.append(s)
		for s: Array in runs:
			var q: Array = []
			for f: float in s:
				for e: float in [-0.62, 0.62]:
					q.append([Vector3(lerpf(a[0], b[0], f) - float(a[3]) * e, dec.row_hf(f * dec.NT) + 0.03, lerpf(a[1], b[1], f) + float(a[2]) * e),
						Vector2(1.0 if e > 0.0 else 0.0, -f * dec.NT)])
			for i in [0, 2, 1, 1, 2, 3]:
				st.set_uv(q[i][1])
				st.set_normal(Vector3(-float(a[2]) * 0.5, 0.86, -float(a[3]) * 0.5))
				st.add_vertex(q[i][0])
		if not _has_gate(k):
			continue
		# Bouche d'accès : deux joues, un linteau, un garde-corps au-dessus, un passage sombre éclairé du fond.
		var y := dec.row_h(VT)
		var d0: float = VT * dec.TD - 0.12
		for c: Array in [[2.1, -1.45, y + 1.2, 0.45, 2.4, 4.2], [2.1, 1.45, y + 1.2, 0.45, 2.4, 4.2], [2.1, 0.0, y + 2.42, 3.35, 0.3, 4.2], [0.12, 0.0, y + 3.02, 3.35, 0.9, 0.16]]:
			dec._box(a, d0 + float(c[0]), c[2], c[3], c[4], c[5], 0x57524c if dec.kind == Arena.DOME else 0x8b867c, c[1])
		var nrm := Vector3(a[2], 0.0, a[3])
		gates.append(Transform3D(Basis(Vector3(-nrm.z, 0.0, nrm.x) * 1.25, Vector3.UP * 1.1, -nrm), Vector3(a[0], y + 1.1, a[1]) + nrm * (d0 + 0.9)))
	var sm: Material
	if Structures.actif():
		sm = Structures.marches(0.2 if dec.kind == Arena.DOME else 1.0)
	else:
		var uni := ArenaDecor.std()
		uni.albedo_texture = tex("stade_escalier")
		uni.roughness = 0.9
		uni.cull_mode = BaseMaterial3D.CULL_DISABLED
		sm = uni
	_add(st.commit(), sm, "Escaliers")
	var gm := ArenaDecor.std()
	gm.albedo_texture = tex("stade_bouche")
	gm.emission_enabled = true
	gm.emission_texture = gm.albedo_texture
	gm.emission_energy_multiplier = 0.25
	gm.roughness = 0.95
	gm.cull_mode = BaseMaterial3D.CULL_DISABLED
	var qm := QuadMesh.new()
	qm.size = Vector2(2.0, 2.1)
	var mm := dec._multimesh(qm, gm, gates.size())
	for i in gates.size():
		mm.set_instance_transform(i, gates[i])


## Garde-corps du premier rang : un panneau à jour de 1,6 m, répété.
func _rail() -> void:
	var m := ArenaDecor.std()
	m.albedo_texture = Structures.tex("garde") if Structures.actif() else tex("stade_garde")
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	m.alpha_scissor_threshold = 0.5
	if Quality.a2c():
		m.alpha_antialiasing_mode = BaseMaterial3D.ALPHA_ANTIALIASING_ALPHA_TO_COVERAGE
		m.alpha_antialiasing_edge = 0.3
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.roughness = 0.5
	m.metallic = 0.3
	m.uv1_scale = Vector3(1.0, -1.0, 1.0)
	dec.sweep([[[dec.D0 + 0.03, dec.H0], [dec.D0 + 0.03, dec.H0 + 1.0]]], m, 1.6)


## Places d'où partent les flashs et les confettis ; pancartes et drapeaux brandis.
func _people() -> void:
	for t in dec.NT:
		var x := _a + _rng.randf_range(1.0, 4.0)
		while x < _tot:
			var p := _at(dec.D0 + (t + 0.5) * dec.TD, x)
			x += _rng.randf_range(4.0, 9.0)
			var o := Vector3(p[0], dec.row_h(t) + 1.2, p[1])
			if _rng.randf() < 0.5:
				heads.append(o + Vector3.UP * 0.2)
			var w := _rng.randf()
			if w < (0.05 if dec.hq else 0.025):
				signs.append([o, atan2(-float(p[2]), -float(p[3]))])
			elif dec.hq and w < 0.065:
				flags.append([o, p[2], p[3]])
