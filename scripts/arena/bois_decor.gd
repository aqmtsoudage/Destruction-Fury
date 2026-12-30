class_name BoisDecor
extends Node3D
## Une promenade dans les bois : tout ce qui entoure et peuple l'aire de jeu, lu dans assets/arenas/bois_decor_data.gd (format
## BOD1 de tools/gen_bois_decor.py, mêmes données que docs/maps/bois_decor.bin) :
##  - pièces pleines (écorce, roche, bois, humus, teintes unies, shaders/bois_dur.gdshader) ; feuillages et toiles
##    (bois_feuille.gdshader) ; rivière (bois_eau) et cascade (bois_chute) ;
##  - ombre des houppiers : une image (ombre.webp, plan à 22 m) que lit le décor, et qu'un plan invisible projette sur les
##    voitures, le sol et le pont par la carte d'ombres ;
##  - lanternes, rayons, brume, lucioles, fumée : un seul dessin (bois_voile) ; feuilles soulevées par le vent (bois_tourbillon).
## step() déroule le match : le soir qui vient, les rafales, l'envol des oiseaux et la vague dorée, les cervidés à la lisière, la
## cascade qui se dévoile, les lucioles. Mêmes règles que BOD.tick dans docs/index.html. Rien n'a de collision ici (voir Arena).

const RES := "res://assets/arenas/bois/"
const G_LEAF := 4
const G_SIGN := 5
const G_PLAIN := 6
const G_WATER := 7
const G_FALLS := 8
const G_BEAST := 9
const G_POINT := 20
const PATH := 10                   # étiquettes 10 et suivantes des points : trajets des cervidés
const SMOKE := 4
## Par niveau (Low, Standard, High, xHigh) : portée des herbes et fougères (m), oiseaux de la nuée, feuilles au vent.
const NEAR := [46.0, 75.0, 110.0, 170.0]
const BIRDS := [16, 26, 40, 52]
const LEAVES := [70, 160, 320, 460]
const HERD := [1.45, 1.2, 1.16, 0.92, 1.28]          # tailles des cinq cervidés
const LEAF_CELLS := [Vector4(512, 768, 64, 64), Vector4(576, 768, 64, 64), Vector4(512, 832, 64, 64), Vector4(576, 832, 64, 64)]

var decor: ArenaDecor
var arena: Arena
var _ql := 0
var _all: Array[ShaderMaterial] = []            # reçoivent le temps, le vent et la lumière
var _leafy: Array[ShaderMaterial] = []           # et la lumière du sol et de l'appoint
var _lampy: Array[ShaderMaterial] = []           # lanternes
var _water: ShaderMaterial
var _falls: ShaderMaterial
var _veil: ShaderMaterial
var _whirl: ShaderMaterial
var _canopy: ShaderMaterial
var _points: Array = []                          # [étiquette, transformations]
var _paths: Array = []                           # trajets des cervidés
var _deer: MultiMesh
var _deer_mi: MultiMeshInstance3D
var _deer_mat: ShaderMaterial
var _birds: MultiMesh
var _birds_mi: MultiMeshInstance3D
var _eagle: MultiMesh
var _eagle_mi: MultiMeshInstance3D
var _rng := RandomNumberGenerator.new()

# État des événements (mêmes noms que BOD.s)
var t := 0.0
var gust_in := 9.0
var gust_x := -400.0
var gust_a := 0.0
var gold := -400.0
var gold_k := 0.0
var wake_in := 2.5
var deer_in := 38.0
var deer_t := -1.0
var _deer_d := 0.0
var _path: PackedVector3Array
var bird_t := -1.0
var _bird_o := Vector3.ZERO
var _bird_h := 0.0
var falls_k := 0.0
var _falls_in := 0.0
var _falls_see := 0.0
var _falls_v := 0.0
var wind := 0.2
var _air := Vector3.ZERO
var _snd := {}                                   # nappes sonores : nom -> lecteur
var _call_in := 2.0


func _init(p_decor: ArenaDecor) -> void:
	decor = p_decor
	arena = p_decor.arena
	name = "Decor des bois"


func _ready() -> void:
	_ql = Quality.level()
	_rng.randomize()
	var shade := _tex("ombre")
	var leaves := _tex("feuilles")
	var mats := []
	for f: String in ["ecorce", "roche", "planche", "humus", "", "", "uni"]:
		if f == "":
			mats.append(null)
			continue
		var m := _mat(preload("res://shaders/bois_dur.gdshader"), shade)
		if f == "uni":
			m.set_shader_parameter("uni", true)
			_lampy.append(m)
		else:
			m.set_shader_parameter("detail", _tex(f))
		m.set_shader_parameter("recv", 1.0 if f == "planche" else 0.0)
		m.set_shader_parameter("hq", _ql >= 1)
		mats.append(m)
	mats[G_LEAF] = _leaf_mat(leaves, shade, 0.0, false)
	mats[G_SIGN] = _leaf_mat(_tex("panneaux"), shade, 0.0, true)
	var near := _leaf_mat(leaves, shade, NEAR[_ql], false)
	_water = _mat(preload("res://shaders/bois_eau.gdshader"), shade)
	_water.set_shader_parameter("lq", _ql == 0)
	Tribune.eau(_water)
	_falls = _mat(preload("res://shaders/bois_chute.gdshader"), shade)
	_build(mats, near)
	_build_canopy(shade)
	_build_veil(shade)
	_build_whirl(leaves, shade)


## Matériaux qui reflètent le ciel (Weather leur donne ses photos) : la rivière.
func sky_materials() -> Array[ShaderMaterial]:
	return [_water] if _water else []


## Image de l'arène avec ses niveaux de détail (l'import par défaut n'en fabrique pas).
func _tex(n: String) -> ImageTexture:
	var im := (load(RES + n + ".webp") as Texture2D).get_image()
	if im.is_compressed():
		im.decompress()
	if not im.has_mipmaps():
		im.generate_mipmaps()
	return ImageTexture.create_from_image(im)


func _mat(sh: Shader, shade: Texture2D) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = sh
	m.set_shader_parameter("ombre", shade)
	m.set_shader_parameter("b_sd", BoisData.SUN.normalized())
	m.set_shader_parameter("b_gv", BoisData.GUST)
	_all.append(m)
	return m


func _leaf_mat(tex: Texture2D, shade: Texture2D, near: float, cloth: bool) -> ShaderMaterial:
	var m := _mat(preload("res://shaders/bois_feuille.gdshader"), shade)
	m.set_shader_parameter("image", tex)
	m.set_shader_parameter("loin", near)
	m.set_shader_parameter("toile", cloth)
	m.set_shader_parameter("olive", not cloth and Quality.level() > 0)
	_leafy.append(m)
	return m


# ---------------------------------------------------------------- maillages (format BOD1)

func _build(mats: Array, near: ShaderMaterial) -> void:
	var b := Marshalls.base64_to_raw(preload("res://assets/arenas/bois_decor_data.gd").B64)
	if b.size() < 6 or b.slice(0, 4).get_string_from_ascii() != "BOD1":
		push_error("Bois : décor illisible")
		return
	var meshes := {}
	var o := 6
	for bi in b.decode_u16(4):
		var gr := b.decode_u8(o)
		var un := 1.0 / float(1 << b.decode_u8(o + 1))
		var uu := 1.0 / float(1 << b.decode_u8(o + 2))
		var q0 := b.decode_u8(o + 3)
		var q1 := b.decode_u8(o + 4)
		var fl := b.decode_u8(o + 5)
		var tag := b.decode_u16(o + 6)
		var ref := b.decode_u16(o + 8)
		var nv := b.decode_u32(o + 12)
		var ni := b.decode_u32(o + 16)
		var nn := b.decode_u32(o + 20)
		var vo := o + 24
		var io := vo + nv * 18
		var so := io + ni * 2
		o = so + nn * 14
		var here := _ql >= q0 and _ql <= q1
		if nv > 0 and here:
			meshes[bi] = _mesh(b, vo, nv, io, ni, un, uu)
		if not here:
			continue
		var xf: Array[Transform3D] = []
		var hue := PackedFloat32Array()
		for i in nn:
			var q := so + i * 14
			if b.decode_u8(q + 10) > _ql:
				continue
			var sc := Vector3(b.decode_u8(q + 7) / 64.0, b.decode_u8(q + 8) / 64.0, b.decode_u8(q + 7) / 64.0)
			var yaw := b.decode_u8(q + 6) / 256.0 * TAU
			var p := Vector3(b.decode_s16(q), b.decode_s16(q + 2), b.decode_s16(q + 4)) / 32.0
			if gr == G_POINT:             # l'angle sert de tirage, l'échelle de taille
				xf.append(Transform3D(Basis(Vector3(sc.x, 0, 0), Vector3(0, sc.y, 0), Vector3(0, 0, yaw / TAU)), p))
			else:
				var rot := Vector3(b.decode_s8(q + 11) / 127.0 * 0.6, yaw, b.decode_s8(q + 12) / 127.0 * 0.6)
				xf.append(Transform3D(Basis.from_euler(rot, EULER_ORDER_YXZ).scaled_local(sc), p))
			hue.append(b.decode_u8(q + 9) / 255.0)
		if gr == G_POINT:
			if tag >= PATH:
				var pts := PackedVector3Array()
				for x in xf:
					pts.append(x.origin)
				_paths.append(pts)
			else:
				_points.append([tag, xf, hue])
			continue
		var mesh: ArrayMesh = meshes.get(ref if ref < 65535 else bi)
		if mesh == null:
			continue
		if gr == G_BEAST:
			_beast(tag, mesh)
			continue
		var mat: ShaderMaterial = _water if gr == G_WATER else _falls if gr == G_FALLS else near if gr == G_LEAF and fl & 2 else mats[gr]
		var gi: GeometryInstance3D
		if nn == 0:
			var mi := MeshInstance3D.new()
			mi.mesh = mesh
			gi = mi
		else:
			if xf.is_empty():
				continue
			var mm := _multi(mesh, xf.size())
			for i in xf.size():
				mm.set_instance_transform(i, xf[i])
				mm.set_instance_custom_data(i, Color(1.0 + hue[i], 0.0, 0.0, 0.0))
			var mmi := MultiMeshInstance3D.new()
			mmi.multimesh = mm
			gi = mmi
		gi.name = "Bloc%d" % bi
		gi.material_override = mat
		if gr == G_LEAF or gr == G_SIGN:
			gi.extra_cull_margin = 2.0          # le vent
		if gr == G_FALLS:
			mat.render_priority = 1
		gi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if fl & 1 and gr != G_LEAF and gr != 3 else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(gi)


## n exemplaires de mesh. En rendu Compatibilité, un tirage sans couleur par exemplaire met la couleur des sommets à zéro
## (tout sort noir) : on y donne du blanc.
static func _multi(mesh: Mesh, n: int) -> MultiMesh:
	var gl := Quality.compat()
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = gl
	mm.use_custom_data = true
	mm.mesh = mesh
	mm.instance_count = n
	if gl:
		for i in n:
			mm.set_instance_color(i, Color.WHITE)
	return mm


static func _mesh(b: PackedByteArray, vo: int, nv: int, io: int, ni: int, un: float, uu: float) -> ArrayMesh:
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var uv := PackedVector2Array()
	var c := PackedColorArray()
	v.resize(nv)
	n.resize(nv)
	uv.resize(nv)
	c.resize(nv)
	for i in nv:
		var q := vo + i * 18
		v[i] = Vector3(b.decode_s16(q), b.decode_s16(q + 2), b.decode_s16(q + 4)) * un
		uv[i] = Vector2(b.decode_s16(q + 6), b.decode_s16(q + 8)) * uu
		c[i] = Color8(b.decode_u8(q + 10), b.decode_u8(q + 11), b.decode_u8(q + 12), b.decode_u8(q + 13))
		n[i] = Vector3(b.decode_s8(q + 14), b.decode_s8(q + 15), b.decode_s8(q + 16)) / 127.0
	var idx := PackedInt32Array()
	idx.resize(ni)
	for i in range(0, ni, 3):                  # Godot : faces dans le sens horaire
		idx[i] = b.decode_u16(io + i * 2)
		idx[i + 1] = b.decode_u16(io + i * 2 + 4)
		idx[i + 2] = b.decode_u16(io + i * 2 + 2)
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_NORMAL] = n
	arr[Mesh.ARRAY_TEX_UV] = uv
	arr[Mesh.ARRAY_COLOR] = c
	arr[Mesh.ARRAY_INDEX] = idx
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return mesh


## Cervidés (1), oiseaux (2), aigle (3) : une instance par bête, placée par step().
func _beast(tag: int, mesh: ArrayMesh) -> void:
	var m := _mat(preload("res://shaders/bois_bete.gdshader"), _all[0].get_shader_parameter("ombre"))
	m.set_shader_parameter("aile", [0.0, 0.0, 0.52, 0.4][tag])
	var n: int = [0, HERD.size(), BIRDS[_ql], 1][tag]
	var mm := _multi(mesh, n)
	for i in n:
		mm.set_instance_custom_data(i, Color(1.0 + fmod(i * 0.618034, 1.0), 0.0, 0.0, 0.0))
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.custom_aabb = AABB(Vector3(-400, -20, -400), Vector3(800, 200, 800))
	mi.visible = false
	mi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF     # posées à chaque image, pas à chaque pas de physique
	add_child(mi)
	match tag:
		1:
			_deer = mm
			_deer_mi = mi
			_deer_mat = m
		2:
			_birds = mm
			_birds_mi = mi
		3:
			_eagle = mm
			_eagle_mi = mi


## Ombre des houppiers sur les voitures, le sol et le pont : un plan à 22 m qui n'existe que dans la carte d'ombres.
func _build_canopy(shade: Texture2D) -> void:
	_canopy = ShaderMaterial.new()
	_canopy.shader = preload("res://shaders/bois_houppier.gdshader")
	_canopy.set_shader_parameter("ombre", shade)
	var pm := PlaneMesh.new()
	pm.size = Vector2(340.0, 260.0)
	var mi := MeshInstance3D.new()
	mi.name = "Houppiers"
	mi.mesh = pm
	mi.position.y = 22.0
	mi.material_override = _canopy
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	add_child(mi)


static func _quad() -> ArrayMesh:
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3(-1, -1, 0), Vector3(1, -1, 0), Vector3(1, 1, 0), Vector3(-1, 1, 0)])
	arr[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 0, 2, 3])
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return m


## Lanternes, rayons de soleil, brume, lucioles et fumée : un seul dessin.
func _build_veil(shade: Texture2D) -> void:
	_veil = _mat(preload("res://shaders/bois_voile.gdshader"), shade)
	_veil.render_priority = 2
	_lampy.append(_veil)
	var at: Array[Vector3] = []
	var col: Array[Color] = []
	var cus: Array[Color] = []
	for e: Array in _points:
		var k: int = e[0]
		var xf: Array[Transform3D] = e[1]
		for i in xf.size():
			if k == SMOKE:
				var n := 5 if _ql == 0 else 9
				for j in n:
					at.append(xf[i].origin)
					col.append(Color(0.25, 0.25, 0.0))
					cus.append(Color(k, float(j) / n, 0.0, 0.0))
				continue
			if k > SMOKE:
				continue
			at.append(xf[i].origin)
			col.append(Color(xf[i].basis.x.x / 4.0, xf[i].basis.y.y / 4.0, 0.0))
			cus.append(Color(k, xf[i].basis.z.z, e[2][i], 0.0))
	at.append(Vector3(float(BoisData.FALL[0]) - 9.0, 12.0, float(BoisData.FALL[1]) - 8.0))      # nuée au pied de la cascade
	col.append(Color(5.5 / 4.0, 4.5 / 4.0, 0.0))
	cus.append(Color(2.0, 0.3, 0.1, 0.0))
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.use_custom_data = true
	mm.mesh = _quad()
	mm.instance_count = at.size()
	for i in at.size():
		mm.set_instance_transform(i, Transform3D(Basis(), at[i]))
		mm.set_instance_color(i, col[i])
		mm.set_instance_custom_data(i, cus[i])
	_free_draw("Voiles", mm, _veil)


## Feuilles que le vent soulève : une boîte de 52 m qui suit la caméra.
func _build_whirl(leaves: Texture2D, shade: Texture2D) -> void:
	_whirl = _mat(preload("res://shaders/bois_tourbillon.gdshader"), shade)
	_whirl.set_shader_parameter("image", leaves)
	var cells: Array[Vector4] = []
	for c: Vector4 in LEAF_CELLS:
		cells.append(c / 1024.0)
	_whirl.set_shader_parameter("cases", cells)
	var mm := _multi(_quad(), LEAVES[_ql])
	for i in mm.instance_count:
		mm.set_instance_transform(i, Transform3D())
		mm.set_instance_custom_data(i, Color(_rng.randf(), _rng.randf(), _rng.randf(), _rng.randf()))
	_free_draw("Feuilles au vent", mm, _whirl)


func _free_draw(n: String, mm: MultiMesh, m: ShaderMaterial) -> void:
	var mi := MultiMeshInstance3D.new()
	mi.name = n
	mi.multimesh = mm
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.custom_aabb = AABB(Vector3(-600, -100, -600), Vector3(1200, 400, 1200))
	add_child(mi)


# ---------------------------------------------------------------- déroulé du match

static func _ramp(a: float, b: float, x: float) -> float:
	return smoothstep(a, b, x)


## Une image du décor : lumière de l'heure (w), vent, événements, sons.
func step(dt: float, w: Weather) -> void:
	t = fmod(t + dt, 4096.0)
	var cam := get_viewport().get_camera_3d()
	var cp := cam.global_position if cam else Vector3.ZERO
	var night := Weather.night
	# Rafales : une toutes les 26 à 48 s.
	gust_in -= dt
	if gust_in <= 0.0:
		gust_in = _rng.randf_range(26.0, 48.0)
		gust_x = -190.0
		gust_a = _rng.randf_range(0.75, 1.15)
	if gust_a > 0.0:
		gust_x += dt * 17.0
		if gust_x > 230.0:
			gust_a = maxf(0.0, gust_a - dt * 0.6)
	var base := 0.2 + 0.12 * sin(t * 0.13) + 0.25 * (w.c * 0.5 + w.r * 0.6)
	var sg := cp.x * BoisData.GUST.x + cp.z * BoisData.GUST.y - gust_x
	wind = base + gust_a * exp(-maxf(sg, 0.0) / 7.0) * exp(minf(sg, 0.0) / 55.0)
	_air += Vector3(BoisData.GUST.x, 0.0, BoisData.GUST.y) * dt * (1.0 + 7.0 * wind)
	_canopy.set_shader_parameter("glisse", Vector2(sin(t * 0.8) * 0.0011, cos(t * 0.63) * 0.0013) * (0.4 + wind))
	# La forêt s'éveille : l'envol et la vague dorée, au départ puis de temps en temps le jour.
	wake_in -= dt
	if wake_in <= 0.0:
		wake_in = _rng.randf_range(70.0, 115.0)
		if not night:
			gold = -150.0
		bird_t = 0.0
		# La nuée quitte les houppiers devant le joueur et s'éloigne de biais.
		var f := -cam.global_basis.z if cam else Vector3.RIGHT
		var a := atan2(f.z, f.x)
		var b := a + _rng.randf_range(-0.25, 0.25)
		var d := _rng.randf_range(34.0, 48.0)
		_bird_o = Vector3(clampf(cp.x + cos(b) * d, -135.0, 135.0), 13.0, clampf(cp.z + sin(b) * d, -108.0, 108.0))
		_bird_h = a + (-1.0 if _rng.randf() < 0.5 else 1.0) * _rng.randf_range(0.35, 1.1)
		_flutter()
	if gold > -400.0:
		gold += dt * 26.0
		gold_k = _ramp(-150.0, -60.0, gold) * (1.0 - _ramp(150.0, 240.0, gold)) * (1.0 - w.c)
		if gold > 240.0:
			gold = -400.0
			gold_k = 0.0
	var sun := Vector2(BoisData.SUN.x, BoisData.SUN.z).normalized()
	w.gold = gold_k * exp(-absf(-Vector2(cp.x, cp.z).dot(sun) - gold) / 45.0)
	_step_birds(dt)
	_step_eagle(night, w.c)
	_step_deer(dt)
	# La cascade se dévoile quand on sort du bois face à elle : lumière, brume et grondement montent.
	_falls_in -= dt
	if cam:
		var d := Vector2(float(BoisData.FALL[0]) - cp.x, float(BoisData.FALL[1]) - cp.z)
		var f := -cam.global_basis.z
		var see := Vector2(f.x, f.z).dot(d.normalized()) > 0.8 and d.length() < 150.0 and cp.z > 20.0 and cp.x > -60.0
		_falls_see = _falls_see + dt if see else 0.0
		if _falls_see > 0.5 and _falls_in <= 0.0:
			_falls_in = 55.0
			falls_k = 1.0
	falls_k = maxf(0.0, falls_k - dt * 0.11)
	_falls_v += (_ramp(0.0, 0.6, falls_k) - _falls_v) * (1.0 - exp(-dt * 1.4))
	_light(w, base, night)
	_ambience(dt, cp, w, night)


## Lumière de l'heure (Weather) et état des événements, donnés aux shaders.
func _light(w: Weather, base: float, night: bool) -> void:
	var lin3 := func(q: Color, k: float) -> Vector3: return Vector3(q.r, q.g, q.b) * k
	var su: Vector3 = lin3.call(w.sun.light_color.srgb_to_linear(), w._sun_i * (1.0 - 0.58 * w.c))
	var hk := w._hemi_i * (1.0 - 0.25 * w.c)
	var am: Vector3 = lin3.call(w._hemi_s, hk)
	var gu := Vector4(gust_x, gust_a, base, 0.0)
	var go := Vector4(gold, gold_k, 0.0, 0.0)
	for m in _all:
		m.set_shader_parameter("b_t", t)
		m.set_shader_parameter("b_gu", gu)
		m.set_shader_parameter("b_go", go)
		m.set_shader_parameter("b_su", su)
		m.set_shader_parameter("b_am", am)
		m.set_shader_parameter("b_cl", w.c)
		m.set_shader_parameter("b_nt", 1.0 if night else 0.0)
		m.set_shader_parameter("b_wet", Weather.wet)
	var ag: Vector3 = lin3.call(w._hemi_g, hk)
	var fi: Vector3 = lin3.call(w.fill.light_color.srgb_to_linear(), w.fill.light_energy)
	var fd := w.fill.global_basis.z
	for m in _leafy:
		m.set_shader_parameter("ag", ag)
		m.set_shader_parameter("fi", fi)
		m.set_shader_parameter("fd", fd)
	var k := w._dusk
	for m in _lampy:
		m.set_shader_parameter("lp", 1.5 if night else 0.25 + 1.15 * _ramp(0.2, 0.75, k))
	_falls.set_shader_parameter("fv", _falls_v)
	_veil.set_shader_parameter("fv", _falls_v)
	_veil.set_shader_parameter("sh", (0.42 if night else 1.1 - 0.25 * k) * (1.0 - 0.92 * w.c) * (1.0 - w.r))
	_veil.set_shader_parameter("fy", (1.0 if night else 0.85 * _ramp(0.45, 0.9, k)) * (1.0 - 0.85 * w.r))
	# Image convertie avant le mélange (Compatibilité à pleine résolution) ou après : voir bois_voile.gdshader.
	_veil.set_shader_parameter("post", 0.0 if Quality.compat() and is_equal_approx(get_viewport().scaling_3d_scale, 1.0) else 1.0)
	_veil.set_shader_parameter("mi", (1.3 if night else 0.2 + 0.9 * k) + 0.4 * w.r)
	_whirl.set_shader_parameter("lo", _air)


func _step_birds(dt: float) -> void:
	if _birds == null:
		return
	_birds_mi.visible = bird_t >= 0.0
	if bird_t < 0.0:
		return
	bird_t += dt
	for i in _birds.instance_count:
		var h := fmod(i * 0.618034, 1.0)
		var j := fmod(i * 0.7548777, 1.0)
		var q := fmod(i * 0.5698403, 1.0)
		var d := maxf(0.0, bird_t - h * 1.8)
		var go := d * (9.0 + 3.0 * j)
		var a := _bird_h + 0.5 * sin(d * 0.35 + j * 2.0) * minf(1.0, d * 0.25)
		var p := _bird_o + Vector3((h - 0.5) * 26.0 + cos(a) * go + sin(d * 0.9 + q * 20.0) * 3.0, j * 8.0 + minf(26.0, d * 4.4) + sin(d * 1.1 + h * 30.0) * 1.6,
			(q - 0.5) * 22.0 + sin(a) * go + cos(d * 0.8 + h * 20.0) * 3.0)
		var r := Basis.from_euler(Vector3(-0.25 * exp(-d * 0.3), atan2(cos(a), sin(a)), sin(d * 0.7 + j * 9.0) * 0.35), EULER_ORDER_YXZ)
		_birds.set_instance_transform(i, Transform3D(r.scaled(Vector3.ONE * (1.5 + 0.8 * q if d > 0.0 else 0.001)), p))
	if bird_t > 26.0:
		bird_t = -1.0


## Un aigle tourne au-dessus de la cascade, le jour, par temps ouvert.
func _step_eagle(night: bool, clouds: float) -> void:
	if _eagle == null:
		return
	_eagle_mi.visible = not night and clouds < 0.8
	var a := t * 0.14
	var r := Basis.from_euler(Vector3(0.0, atan2(-sin(a) * 44.0, cos(a) * 36.0), -0.32), EULER_ORDER_YXZ)
	_eagle.set_instance_transform(0, Transform3D(r.scaled(Vector3.ONE * 1.7), Vector3(84.0 + cos(a) * 44.0, 58.0 + sin(t * 0.05) * 7.0, 64.0 + sin(a) * 36.0)))


## Prairie que la caméra regarde, à moins de 95 m ; -1 : aucune.
func _glade_ahead() -> int:
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return -1
	var f := Vector2(-cam.global_basis.z.x, -cam.global_basis.z.z).normalized()
	var best := 0.72
	var g := -1
	for i in _paths.size():
		var p: PackedVector3Array = _paths[i]
		var m := p[p.size() >> 1] - cam.global_position
		var l := Vector2(m.x, m.z).length()
		var k := f.dot(Vector2(m.x, m.z)) / maxf(l, 0.01)
		if l > 20.0 and l < 95.0 and k > best:
			best = k
			g = i
	return g


## Cinq cervidés longent une lisière hors de l'aire, s'arrêtent, lèvent la tête, s'en vont.
func _step_deer(dt: float) -> void:
	if _deer == null or _paths.is_empty():
		return
	deer_in -= dt
	if deer_in <= 0.0 and deer_t < 0.0:
		# Ils attendent que le joueur regarde vers une des prairies, 40 s au plus.
		var g := _glade_ahead()
		if g < 0 and deer_in < -40.0:
			g = _rng.randi() % _paths.size()
		if g >= 0:
			deer_t = 0.0
			_deer_d = 0.0
			_path = (_paths[g] as PackedVector3Array).duplicate()
			if _rng.randf() < 0.5:
				_path.reverse()
	_deer_mi.visible = deer_t >= 0.0
	if deer_t < 0.0:
		return
	deer_t += dt
	var n := _path.size() - 1
	var still := _ramp(11.0, 12.2, deer_t) * (1.0 - _ramp(17.0, 18.4, deer_t))
	_deer_d += dt * 2.6 * (1.0 - still)
	_deer_mat.set_shader_parameter("marche", 1.0 - still)
	var out := true
	for i in HERD.size():
		var s := (_deer_d - i * 3.4 - (i % 2) * 0.8) / 3.0
		var k := clampi(floori(s), 0, n - 1)
		var p := _path[k]
		var q := _path[k + 1]
		if s < n:
			out = false
		var z: float = 0.001 if s < 0.0 or s > n else HERD[i]
		var at := p.lerp(q, clampf(s - k, 0.0, 1.0)) + Vector3(1.1 if i % 2 else -0.6, 0.0, 0.8 if i % 3 else -0.7)
		_deer.set_instance_transform(i, Transform3D(Basis(Vector3.UP, atan2(q.x - p.x, q.z - p.z)).scaled(Vector3.ONE * z), at))
	if out:
		deer_t = -1.0
		deer_in = _rng.randf_range(70.0, 120.0)


# ---------------------------------------------------------------- sons

const RATE := 22050


static func _wave(s: PackedFloat32Array, looped: bool) -> AudioStreamWAV:
	var b := PackedByteArray()
	b.resize(s.size() * 2)
	for i in s.size():
		b.encode_s16(i * 2, int(clampf(s[i], -1.0, 1.0) * 32000.0))
	var w := AudioStreamWAV.new()
	w.format = AudioStreamWAV.FORMAT_16_BITS
	w.mix_rate = RATE
	w.data = b
	if looped:
		w.loop_mode = AudioStreamWAV.LOOP_FORWARD
		w.loop_end = s.size()
	return w


## Souffle en boucle (2 s) : bruit passé entre deux filtres du premier ordre, bas (lo) et haut (hi), en Hz ; la fin se fond dans le début.
func _noise(lo: float, hi: float, amp: float) -> AudioStreamWAV:
	var n := RATE * 2
	var x := RATE / 4
	var r := PackedFloat32Array()
	r.resize(n + x)
	var a := 1.0 - exp(-TAU * hi / RATE)
	var d := 1.0 - exp(-TAU * lo / RATE)
	var y := 0.0
	var y2 := 0.0
	var z := 0.0
	var m := 0.0
	for i in n + x:
		y += (_rng.randf_range(-1.0, 1.0) - y) * a
		y2 += (y - y2) * a
		z += (y2 - z) * d
		r[i] = y2 - z
		m = maxf(m, absf(r[i]))
	var s := PackedFloat32Array()
	s.resize(n)
	for i in n:
		s[i] = r[i] / m * amp
		if i < x:
			s[i] = lerpf(r[n + i], r[i], float(i) / x) / m * amp
	return _wave(s, true)


## Notes d'oiseau ou de hibou : [début, fréquence de départ, d'arrivée, durée, force].
func _notes(l: Array) -> AudioStreamWAV:
	var end := 0.0
	for e: Array in l:
		end = maxf(end, float(e[0]) + float(e[3]))
	var s := PackedFloat32Array()
	s.resize(int(end * RATE) + 8)
	for e: Array in l:
		var i0 := int(float(e[0]) * RATE)
		var n := int(float(e[3]) * RATE)
		var ph := 0.0
		for i in n:
			var u := float(i) / n
			ph += TAU * float(e[1]) * pow(float(e[2]) / float(e[1]), u) / RATE
			s[i0 + i] += sin(ph) * float(e[4]) * minf(u * 5.0, 1.0) * (1.0 - u) * (1.0 - u)
	return _wave(s, false)


func _play(st: AudioStreamWAV, at: Vector3, db: float) -> void:
	if not Sound.sounds_on:
		return
	var p := AudioStreamPlayer3D.new()
	p.stream = st
	p.unit_size = 14.0
	p.max_distance = 160.0
	p.volume_db = db
	p.bus = "Sfx" if AudioServer.get_bus_index("Sfx") >= 0 else "Master"
	add_child(p)
	p.global_position = at
	p.finished.connect(p.queue_free)
	p.play()


## Battements d'ailes et cris de la nuée qui s'envole.
func _flutter() -> void:
	if not Sound.sounds_on or DisplayServer.get_name() == "headless" or not _audible():
		return
	var l := []
	for i in 7:
		var f := _rng.randf_range(1900.0, 2700.0)
		l.append([0.2 + _rng.randf() * 2.6, f, f * 0.72, 0.13, 0.22])
	for i in 26:                      # coups d'aile : souffles brefs, presque sans hauteur
		l.append([_rng.randf() * 1.9, _rng.randf_range(300.0, 520.0), 160.0, 0.035, 0.3])
	_play(_notes(l), _bird_o, 0.0)


## Vrai pendant un match : les menus restent calmes.
func _audible() -> bool:
	var m := arena.get_parent()
	return m != null and m.get("attract") != true


## Cascade et rivière selon leur distance, vent dans les cimes, oiseaux le jour, hibou et grillons le soir.
func _ambience(dt: float, cp: Vector3, w: Weather, night: bool) -> void:
	if DisplayServer.get_name() == "headless":
		return
	if _snd.is_empty():
		for e: Array in [["chute", _noise(40.0, 620.0, 0.9)], ["eau", _noise(700.0, 2100.0, 0.8)], ["vent", _noise(900.0, 3400.0, 0.7)]]:
			var p := AudioStreamPlayer.new()
			p.stream = e[1]
			p.volume_db = -80.0
			p.bus = "Sfx" if AudioServer.get_bus_index("Sfx") >= 0 else "Master"
			add_child(p)
			_snd[e[0]] = p
	var q := (1.0 if _audible() else 0.35) if Sound.sounds_on else 0.0
	var df := Vector2(cp.x - float(BoisData.FALL[0]), cp.z - float(BoisData.FALL[1])).length()
	var r := BoisData.river(cp.x, cp.z)
	var v := {
		"chute": q * (0.02 + 0.62 * pow(clampf(1.0 - (df - 12.0) / 150.0, 0.0, 1.0), 2.2)) * (1.0 + 0.5 * falls_k),
		"eau": q * 0.09 * pow(clampf(1.0 - (r[0] - r[2]) / 38.0, 0.0, 1.0), 1.6),
		"vent": q * (0.004 + 0.06 * wind),
	}
	for k: String in v:
		var p: AudioStreamPlayer = _snd[k]
		if v[k] > 0.002 and not p.playing:
			p.play(_rng.randf() * 1.9)
		p.volume_db = lerpf(p.volume_db, linear_to_db(maxf(v[k], 0.0001)), 1.0 - exp(-dt * 3.0))
	_call_in -= dt
	if _call_in > 0.0 or not _audible():
		return
	var a := _rng.randf() * TAU
	var at := cp + Vector3(cos(a) * 18.0, 8.0, sin(a) * 18.0)
	var l := []
	if night or w._dusk > 0.75:
		_call_in = _rng.randf_range(3.5, 9.0)
		if _rng.randf() < 0.4:
			l = [[0.0, 430.0, 400.0, 0.32, 0.5], [0.55, 430.0, 395.0, 0.5, 0.6], [1.15, 430.0, 385.0, 0.6, 0.5]]
		else:
			for i in 9:
				l.append([i * 0.07, 4300.0, 4200.0, 0.035, 0.12])
	else:
		_call_in = _rng.randf_range(1.6, 5.5)
		var f := _rng.randf_range(2300.0, 4200.0)
		var up := 1.25 if _rng.randf() < 0.5 else 0.8
		for i in _rng.randi_range(2, 6):
			var g := f * _rng.randf_range(0.92, 1.1)
			l.append([i * _rng.randf_range(0.09, 0.16), g, g * up, _rng.randf_range(0.06, 0.12), 0.25])
	_play(_notes(l), at, -4.0)
