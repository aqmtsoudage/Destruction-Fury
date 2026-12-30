class_name MaisDecor
extends Node3D
## Champ de maïs, « L'œil du champ » : tout ce qui entoure l'aire de jeu et bouge avec le temps.
## - Lointain : un seul maillage (campagne en pente, masses de maïs, arbres, silo, hangar, bâche), tiré de
##   assets/arenas/mais_loin_data.gd (tools/gen_mais_loin.py), avec son sol peint.
## - Mare : eau trouble qui reflète le ciel affiché (pond.gdshader). Les roseaux sont dans ArenaCorn.
## - Feuilles sèches que la rafale pousse au ras du sol, autour de la caméra.
## - Arbres ronds du lointain en images (Arbres), à partir de Standard sur ordinateur.
## Mêmes données et mêmes réglages que MAISD dans docs/index.html.

const LEAVES := [26, 50, 90, 140]      # feuilles en vol selon le niveau graphique
const LEAF_R := 26.0                   # rayon autour de la caméra (m)

var decor: ArenaDecor
var arena: Arena
var _far: ShaderMaterial
var _pond: ShaderMaterial
var _mm: MultiMesh
var _gust := 0.25
var _p := PackedVector3Array()         # x, hauteur au-dessus du sol, z
var _s := PackedVector3Array()         # vitesse propre, phase, taille
var _rng := RandomNumberGenerator.new()


func _init(p_decor: ArenaDecor) -> void:
	decor = p_decor
	arena = p_decor.arena
	name = "Decor du champ"


## Le public n'est que de part et d'autre de la cour, devant la ferme : l'axe du silo et le reste de la clôture
## restent vides.
static func crowd_at(x: float, z: float) -> bool:
	return z > 60.0 and ((x > 24.0 and x < 48.0) or (x > -44.0 and x < -14.0))


func _ready() -> void:
	_rng.seed = 41
	_build_far()
	_build_pond()
	_build_leaves()


func sky_materials() -> Array[ShaderMaterial]:
	return [_pond]


## sun : part de soleil (ombres peintes du lointain) ; gust : force du vent (Weather).
func set_light(sun: float, gust: float) -> void:
	_far.set_shader_parameter("shade_k", sun)
	_gust = gust


func _build_far() -> void:
	var b := Marshalls.base64_to_raw(preload("res://assets/arenas/mais_loin_data.gd").B64)
	var nv := b.decode_u32(4)
	var ni := b.decode_u32(8)
	var nb := b.decode_u32(12)             # indices avant les arbres ronds
	var nt := b.decode_u32(16)             # arbres ronds
	# Standard et plus sur ordinateur : les arbres ronds (derniers indices) laissent la place aux feuillus rendus dans
	# Blender de la Clairière, petites images ; les peupliers restent en volume. Low et téléphones gardent le maillage
	# entier (aucune image de plus). Même choix que MAISD dans docs/index.html.
	var cartes := Quality.level() > 0 and not Quality._phone() and nt > 0
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var c := PackedColorArray()
	var uv := PackedVector2Array()
	v.resize(nv)
	n.resize(nv)
	c.resize(nv)
	uv.resize(nv)
	for i in nv:
		var o := 20 + i * 14
		v[i] = Vector3(b.decode_s16(o), b.decode_s16(o + 2), b.decode_s16(o + 4)) / 64.0
		n[i] = Vector3(b.decode_s8(o + 6), b.decode_s8(o + 7), b.decode_s8(o + 8)) / 127.0
		uv[i] = Vector2(b.decode_u8(o + 9) / 255.0, b.decode_u8(o + 13))
		c[i] = Color8(b.decode_u8(o + 10), b.decode_u8(o + 11), b.decode_u8(o + 12))
	var idx := PackedInt32Array()
	idx.resize(nb if cartes else ni)
	var q := 20 + nv * 14
	for i in range(0, idx.size(), 3):      # Godot : faces dans le sens horaire
		idx[i] = b.decode_u16(q + i * 2)
		idx[i + 1] = b.decode_u16(q + i * 2 + 4)
		idx[i + 2] = b.decode_u16(q + i * 2 + 2)
	# Peupliers (seules faces mates qui bougent encore au vent) : à part, avec leur feuillage calculé.
	var peupliers := PackedInt32Array()
	if cartes:
		var reste := PackedInt32Array()
		for i in range(0, idx.size(), 3):
			var w := uv[idx[i]]
			if w.x > 0.0 and w.x < 0.25 and is_equal_approx(w.y, 1.0):      # au-delà : pan de bâche libre
				peupliers.append_array(idx.slice(i, i + 3))
			else:
				reste.append_array(idx.slice(i, i + 3))
		idx = reste
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_NORMAL] = n
	arr[Mesh.ARRAY_COLOR] = c
	arr[Mesh.ARRAY_TEX_UV] = uv
	arr[Mesh.ARRAY_INDEX] = idx
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	_far = ShaderMaterial.new()
	_far.shader = preload("res://shaders/mais_loin.gdshader")
	_far.set_shader_parameter("ground", preload("res://assets/arenas/ground/mais_loin.webp"))
	_far.set_shader_parameter("shade_k", 1.0)
	var mi := MeshInstance3D.new()
	mi.name = "Lointain"
	mi.mesh = mesh
	mi.material_override = _far
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	if cartes and not peupliers.is_empty():
		var pv := PackedVector3Array()
		var pn := PackedVector3Array()
		var pc := PackedColorArray()
		var pu := PackedVector2Array()
		for i in peupliers:
			pv.append(v[i])
			pn.append(n[i])
			pc.append(c[i])
			pu.append(uv[i])
		var pa := []
		pa.resize(Mesh.ARRAY_MAX)
		pa[Mesh.ARRAY_VERTEX] = pv
		pa[Mesh.ARRAY_NORMAL] = pn
		pa[Mesh.ARRAY_COLOR] = pc
		pa[Mesh.ARRAY_TEX_UV] = pu
		var pm := ArrayMesh.new()
		pm.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, pa)
		var pi := MeshInstance3D.new()
		pi.name = "Peupliers"
		pi.mesh = pm
		var ps := ShaderMaterial.new()
		ps.shader = preload("res://shaders/mais_peuplier.gdshader")
		pi.material_override = ps
		pi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(pi)
	if cartes:
		var l: Array = []
		var t := q + ni * 2
		for k in nt:
			var o := t + k * 8
			l.append([b.decode_s16(o) / 64.0, b.decode_s16(o + 2) / 64.0, b.decode_s16(o + 4) / 64.0, b.decode_u16(o + 6) / 64.0 / 8.0, [4, 5, 7][k % 3], fmod(k * 0.618, 1.0)])
		decor.arbres = Arbres.new(l, true)
		decor.arbres.lointain()
		decor.add_child(decor.arbres)
		for m in decor.arbres.materials():
			decor._time_mats.append(m)
			decor._wind_mats.append(m)


## Eau de la mare : un plan au bord irrégulier (MaisData.pond_edge, 15 cm plus large), posé 3 cm au-dessus du point
## le plus bas du bord.
func _build_pond() -> void:
	var lvl := 1e9
	var n := 40
	var px: float = MaisData.POND[0]
	var pz: float = MaisData.POND[1]
	var rs := PackedFloat32Array()
	for i in n:
		var a := TAU * i / n
		var r := 0.5
		while r < 9.0 and MaisData.pond_edge(px + cos(a) * r, pz + sin(a) * r) < 0.0:
			r += 0.05
		rs.append(r + 0.15)
		lvl = minf(lvl, arena.height_at(px + cos(a) * r, pz + sin(a) * r))
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in n:
		for e: Array in [[0.0, 0, 0.0], [rs[(i + 1) % n], i + 1, 1.0], [rs[i], i, 1.0]]:
			var a: float = TAU * float(e[1]) / n
			st.set_uv(Vector2(e[2], 0.0))
			st.add_vertex(Vector3(cos(a) * float(e[0]), 0.0, sin(a) * float(e[0])))
	_pond = ShaderMaterial.new()
	_pond.shader = preload("res://shaders/pond.gdshader")
	Tribune.eau(_pond, false)
	var mi := MeshInstance3D.new()
	mi.name = "Mare"
	mi.mesh = st.commit()
	mi.material_override = _pond
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.position = Vector3(px, lvl + 0.03, pz)
	add_child(mi)


# ---------------------------------------------------------------- feuilles

func _build_leaves() -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)     # feuille pliée : deux bandes de 13 x 5 cm
	var w := 0.028
	for v: Vector3 in [Vector3(-0.13, 0.03, -w), Vector3(0, 0, -w), Vector3(0, 0, w), Vector3(-0.13, 0.03, -w), Vector3(0, 0, w), Vector3(-0.13, 0.03, w),
			Vector3(0, 0, -w), Vector3(0.14, 0.05, 0.0), Vector3(0, 0, w)]:
		st.set_normal(Vector3.UP)
		st.add_vertex(v)
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/leaf.gdshader")
	_mm = MultiMesh.new()
	_mm.transform_format = MultiMesh.TRANSFORM_3D
	_mm.use_colors = true
	_mm.mesh = st.commit()
	_mm.instance_count = LEAVES[Quality.level()]
	_mm.visible_instance_count = 0
	for i in _mm.instance_count:
		_p.append(Vector3(1e6, 0.0, 0.0))
		_s.append(Vector3(_rng.randf_range(0.75, 1.25), _rng.randf() * TAU, _rng.randf_range(0.8, 1.7)))
		_mm.set_instance_color(i, Color(0.80, 0.66, 0.38).lerp(Color(0.52, 0.36, 0.18), _rng.randf()).srgb_to_linear())
	var mi := MultiMeshInstance3D.new()
	mi.name = "Feuilles"
	mi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	mi.multimesh = _mm
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.custom_aabb = AABB(Vector3(-120.0, -4.0, -90.0), Vector3(240.0, 12.0, 180.0))
	add_child(mi)


func _process(dt: float) -> void:
	var k := smoothstep(0.4, 0.85, _gust)
	var n := int(_mm.instance_count * k)
	_mm.visible_instance_count = n
	var cam := get_viewport().get_camera_3d()
	if n == 0 or cam == null or dt <= 0.0:
		return
	var f := -cam.global_basis.z
	var c := cam.global_position + Vector3(f.x, 0.0, f.z).normalized() * 14.0
	var sp := 4.0 + 7.0 * _gust
	var wd := Weather.FRONT_WIND
	for i in n:
		var p := _p[i]
		var s := _s[i]
		s.y += dt * (5.0 + 4.0 * s.x)
		p.x += (wd.x * sp * s.x + 1.3 * sin(s.y * 0.31)) * dt
		p.z += (wd.y * sp * s.x + 1.0 * cos(s.y * 0.23)) * dt
		if Vector2(p.x - c.x, p.z - c.z).length_squared() > LEAF_R * LEAF_R:
			var a := _rng.randf() * TAU
			var r := LEAF_R * 0.98 * sqrt(_rng.randf())
			p = Vector3(c.x + cos(a) * r, 0.0, c.z + sin(a) * r)
		_p[i] = p
		_s[i] = s
		# Au ras du sol, avec un bond de temps en temps ; hors de l'enceinte ou dans le maïs, rien.
		var b := maxf(0.0, sin(s.y * 0.37 + i))
		var y := arena.height_at(p.x, p.z) + 0.05 + 0.10 * absf(sin(s.y)) + 0.55 * b * b * b
		var h := s.z if arena.sdf(p.x, p.z) < -0.5 else 0.0
		_mm.set_instance_transform(i, Transform3D(Basis.from_euler(Vector3(s.y * 1.1, s.y * 0.4 + i, s.y * 0.7)).scaled(Vector3.ONE * maxf(h, 0.001)), Vector3(p.x, y, p.z)))
