class_name ArenaGrass
extends Node3D
## Touffes d'herbe et cailloux posés sur le sol, repris du jeu web (« tufts » et « pebbles ») :
## - touffes : Stade, Clairière et Une promenade dans les bois (et le Stade XL, qui n'est plus joué) ; 30 000 (45 000
##   dans le XL, 12 000 × 1,5 aux bois en Low) × réglage Herbe ; pas sur le goudron, le virage relevé, la boue (> 0,26)
##   ni à moins de 1,5 m du mur ; cachées en vue aérienne si « Vue éloignée » ≥ Allégée + ; couchées là où les roues
##   ont retourné la terre (grass_tuft.gdshader) ;
## - Pacific Fury : la dune verte porte les touffes et le tapis du Stade et de la Clairière (PLG du jeu web), là où la peinture a du
##   gazon (canal G de cote_rt.webp) ; ni ailleurs, ni en Low ;
## - pelouse dense (Stade, Clairière, bois, au-delà de Low ; PEL du jeu web) : cartes larges et basses
##   (tuft_dense.webp) semées régulièrement, penchées comme le terrain, sur un tapis d'herbe peint sous elles
##   (ground.gdshader) ; au bois, deux cartes par touffe au lieu de trois (mêmes triangles qu'avant) ; l'usure suit le
##   creux des ornières à chaque passage ;
## - cailloux : 2 600 (1 400 dans le Dôme, aucun au Skatepark) × réglage Décors.
## Les instances sont rangées par carrés de terrain (MultiMesh) pour que la carte graphique
## ne dessine que ceux qui sont dans le champ de la caméra.

const CHUNK := 24.0           # côté des carrés de touffes (m)

var arena: Arena
var _tufts: Array[MultiMeshInstance3D] = []
var _tuft_mat: ShaderMaterial
var _lod := 0
var _hidden := false
var _weather: Node
var _wind := 0.3
var _rt: Image                # goudron (tarFn) précalculé, 4 pixels par mètre (canal G)


## Arènes à pelouse dense (PEL du jeu web).
static func pelouse(kind: int) -> bool:
	return kind in [Arena.STADE, Arena.CLAIRIERE, Arena.BOIS] and Quality.level() > 0


## Herbe sèche (herbeD du jeu web) : grandes plaques et sommets des bosses, la même pour le tapis et les touffes.
static func seche(x: float, z: float, h: float) -> float:
	return maxf(clampf((_vnoise(x * 0.09 + 31.0, z * 0.09 + 7.0) - 0.42) * 2.6, 0.0, 1.0), smoothstep(0.2, 0.75, h) * 0.8)


## Bruit de valeur du jeu web (hash, vnoise) : Math.imul sur 32 bits et décalages non signés.
static func _hash(x: int, y: int) -> float:
	var h := (x * 374761393 + y * 668265263) & 0xFFFFFFFF
	h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
	return float(h ^ (h >> 16)) / 4294967296.0


static func _vnoise(x: float, y: float) -> float:
	var xi := floori(x)
	var yi := floori(y)
	var xf := x - xi
	var yf := y - yi
	var u := xf * xf * (3.0 - 2.0 * xf)
	var v := yf * yf * (3.0 - 2.0 * yf)
	return lerpf(lerpf(_hash(xi, yi), _hash(xi + 1, yi), u), lerpf(_hash(xi, yi + 1), _hash(xi + 1, yi + 1), u), v)


func _init(p_arena: Arena) -> void:
	arena = p_arena
	name = "Herbe"


func _ready() -> void:
	_lod = Quality.value("lod")
	var rng := RandomNumberGenerator.new()
	rng.seed = 5150 + arena.kind
	var k := arena.kind
	if arena.is_concrete() or k == Arena.ALASKA:      # ni herbe ni cailloux sur le béton, la neige et la glace
		return
	_rt = (load("res://assets/arenas/ground/%s_rt.webp" % Arena.FILES[k]) as Texture2D).get_image()
	if _rt.is_compressed():
		_rt.decompress()
	if k == Arena.STADE or k == Arena.CLAIRIERE or k == Arena.STADE_XL or k == Arena.BOIS:
		_build_tufts(rng)
	if k == Arena.COTE and Quality.level() > 0:
		_build_tufts(rng)
	_build_pebbles(rng)
	_rt = null
	_weather = arena.get_parent().get("weather") if arena.get_parent() else null


## Direction du soleil (Weather) : la lumière traverse les brins vus à contre-jour.
func set_sun(d: Vector3) -> void:
	if _tuft_mat:
		_tuft_mat.set_shader_parameter("key_dir", d)
		_wind = -1.0      # vent et force du soleil réglés de nouveau à la prochaine image


func _process(_dt: float) -> void:
	if _tufts.is_empty():
		return
	var hide := Quality.far and _lod >= 2
	if hide != _hidden:
		_hidden = hide
		for t in _tufts:
			t.visible = not hide
	# Dune verte de Pacific Fury : densité entière autour du joueur, un quart des touffes au loin (quelques pixels, sur le tapis). Le
	# semis est régulier : les premières de la liste s'éclaircissent partout pareil. Même loi que tuftOrd du jeu web.
	var cam := get_viewport().get_camera_3d() if arena.kind == Arena.COTE and not hide else null
	if cam:
		var p := cam.global_position
		for t in _tufts:
			if not t.has_meta("rond"):
				var b := t.multimesh.get_aabb()
				var c := b.get_center()
				t.set_meta("rond", Vector3(c.x, c.z, b.size.length() * 0.5))
				t.set_meta("n", t.multimesh.visible_instance_count)
			var q: Vector3 = t.get_meta("rond")
			var n := roundi(int(t.get_meta("n")) * (1.0 - 0.75 * smoothstep(35.0, 100.0, Vector2(q.x - p.x, q.y - p.z).length() - q.z)))
			if n != t.multimesh.visible_instance_count:
				t.multimesh.visible_instance_count = n
	# Vent : plus fort par temps couvert et sous la pluie (CROWDU.uWd du jeu web).
	if _weather and is_instance_valid(_weather):
		var w := 0.3 + float(_weather.get("c")) * 0.5 + float(_weather.get("r")) * 0.4
		if absf(w - _wind) > 0.01:
			_wind = w
			_tuft_mat.set_shader_parameter("wind", w)
			_tuft_mat.set_shader_parameter("soleil", 0.0 if Weather.night else 1.0 - 0.58 * float(_weather.get("c")))


# ---------------------------------------------------------------- touffes

func _build_tufts(rng: RandomNumberGenerator) -> void:
	var gr := Quality.value("gr") / 100.0
	if gr <= 0.0:
		return
	var d := arena.data
	var AX := d.half_x
	var AZ := d.half_z
	var xl := arena.kind == Arena.STADE_XL
	var wood := arena.kind == Arena.BOIS
	var cote := arena.kind == Arena.COTE
	var pel := pelouse(arena.kind) or cote
	# Teinte des touffes : vert moins vif au Stade et à la Clairière, assorti à leur sol.
	var tb := arena.kind in Tribune.KINDS or cote
	# Bois : le vert jaune de la clairière peinte, pour que les nappes se fondent dans le sol.
	var lo := Vector3(1.05, 0.8, 0.85) if tb else Vector3(1.25, 1.12, 0.8) if wood else Vector3(0.85, 0.9, 0.75)
	var hi := Vector3(1.4, 1.0, 1.05) if tb else Vector3(1.6, 1.36, 1.0) if wood else Vector3(1.05, 1.1, 0.95)
	var turf := PackedByteArray()
	turf.resize(d.mud.size())
	var ng := 36000 if cote else 15700 if wood and pel else int((30000.0 if xl else 12000.0 if wood else 20000.0) * 1.5)
	var nap := FastNoiseLite.new()          # bois : herbe haute par nappes, qui raccourcit vers leur bord
	nap.seed = 11
	nap.frequency = 0.075
	var sec := FastNoiseLite.new()          # stades : plaques d'herbe sèche
	sec.seed = 31
	sec.frequency = 0.09
	var nx := ceili(2.0 * AX / CHUNK)
	var nz := ceili(2.0 * AZ / CHUNK)
	var all := PackedFloat32Array()
	var cid := PackedInt32Array()
	var count := 0
	var tries := 0
	var essais := int(18.7 * AX * AZ) if cote else ng * 14      # dune verte : 4,7 touffes par m², densité mesurée au Stade
	while count < ng and tries < essais:
		tries += 1
		var x: float
		var z: float
		if pel:                 # semis régulier (suite R2), à peine dispersé : ni trou ni paquet
			var j := 0.8 if wood else 0.35
			x = (fmod(0.5 + tries * 0.7548776662466927, 1.0) * 2.0 - 1.0) * AX + rng.randf_range(-j, j)
			z = (fmod(0.5 + tries * 0.5698402909980532, 1.0) * 2.0 - 1.0) * AZ + rng.randf_range(-j, j)
		else:
			x = rng.randf_range(-AX, AX)
			z = rng.randf_range(-AZ, AZ)
		if arena.sdf(x, z) > -1.5 or arena.bank_band(x, z) > 0.05:
			continue
		var tall := 1.0
		if wood:                # la clairière seulement, hors tracés (calculé une fois par mètre carré)
			var ci := arena._cell(x, z)
			if turf[ci] == 0:
				turf[ci] = 2 if BoisData.grassy(x, z) else 1
			if turf[ci] == 1:
				continue
			# Bord large et fondu, quelques touffes isolées entre les nappes.
			var ce := 1.0 - smoothstep(0.85, 1.25, Vector2((x + 22.0) / 47.0, (z + 8.0) / 34.0).length())
			tall = smoothstep(-0.22, 0.45, nap.get_noise_2d(x, z)) * ce
			if rng.randf() > (ce if pel else maxf(tall * tall * 1.5, 0.035 * ce)):
				continue
		if cote:                # part de gazon de la peinture, chemins déjà retirés
			if rng.randf() > 1.25 * _tar(x, z) - 0.1:
				continue
		var ta := 0.0 if cote else _tar(x, z)      # l'herbe va jusqu'au bord émietté du bitume, plus courte
		if ta > (0.42 if tb and Quality.level() > 0 else 0.03):
			continue
		var mud := d.mud[arena._cell(x, z)]
		if not cote and mud > (0.4 if wood else 0.3 if pel else 0.26):
			continue
		var s := rng.randf_range(0.85, 1.25) if pel else rng.randf_range(0.7, 1.35)
		var sy := (rng.randf_range(0.75, 1.15) * (1.0 if cote else 1.0 - 0.55 * smoothstep(0.18, 0.3, mud)) * (lerpf(0.55, 1.0, tall) if wood else 1.0) if pel \
			else rng.randf_range(0.8, 1.3) * lerpf(0.4, 1.0, tall)) * (1.0 - 1.3 * ta if Quality.level() > 0 else 1.0)
		var r := rng.randf() * 6.28
		var y := arena.height_at(x, z) - 0.02
		var b := Basis(Vector3.UP, r).scaled(Vector3(s, s * sy, s))
		if pel:                 # la carte suit la pente du terrain
			b = Basis(Vector3.RIGHT, -atan((arena.height_at(x, z + 0.4) - arena.height_at(x, z - 0.4)) / 0.8)) \
				* Basis(Vector3.BACK, atan((arena.height_at(x + 0.4, z) - arena.height_at(x - 0.4, z)) / 0.8)) * b
		var te := Vector3(rng.randf_range(lo.x, hi.x), rng.randf_range(lo.y, hi.y), rng.randf_range(lo.z, hi.z))
		if tb and Quality.level() > 0:      # teinte par plaques : du vert à la paille (tuK du jeu web)
			var pl := clampf((_vnoise(x * 0.09 + 31.0, z * 0.09 + 7.0) - 0.42) * 2.6, 0.0, 1.0) if cote else seche(x, z, y + 0.02) if pel else clampf((sec.get_noise_2d(x, z) * 0.5 + 0.08) * 2.6, 0.0, 1.0)
			te = Vector3(1.2 + 0.6 * pl, 1.02 + 0.12 * pl, 0.86 - 0.16 * pl) \
				* (remap(te.y, lo.y, hi.y, 0.9, 1.1) if pel else remap(te.y, lo.y, hi.y, 0.82, 1.18))
		if pel:          # même teinte à l'écran que la pelouse du jeu web (sans cela : jaune vif)
			te *= Vector3(0.74, 0.72, 0.76) if wood else Vector3(0.82, 0.78, 0.9)
		cid.append(clampi(int((x + AX) / CHUNK), 0, nx - 1) + clampi(int((z + AZ) / CHUNK), 0, nz - 1) * nx)
		all.append_array([b.x.x, b.y.x, b.z.x, x, b.x.y, b.y.y, b.z.y, y, b.x.z, b.y.z, b.z.z, z,
			te.x, te.y, te.z, 1.0])
		count += 1
	# Regroupe les touffes par carré (un MultiMesh chacun).
	var start := PackedInt32Array()
	start.resize(nx * nz + 1)
	for c in cid:
		start[c + 1] += 1
	for i in nx * nz:
		start[i + 1] += start[i]
	var fill := start.duplicate()
	var grouped := PackedFloat32Array()
	grouped.resize(all.size())
	for i in count:
		var o := fill[cid[i]] * 16
		fill[cid[i]] += 1
		var src := i * 16
		for j in 16:
			grouped[o + j] = all[src + j]
	_tuft_mat = ShaderMaterial.new()
	_tuft_mat.shader = preload("res://shaders/grass_tuft.gdshader")
	_tuft_mat.set_shader_parameter("tuft_tex", preload("res://assets/arenas/ground/tuft_dense.webp") if pel else preload("res://assets/arenas/ground/tuft.webp"))
	if pel:
		_tuft_mat.set_shader_parameter("base_ombre", 0.85)
		if arena.marks and arena.marks.dep_tex:
			_tuft_mat.set_shader_parameter("use_on", true)
			_tuft_mat.set_shader_parameter("rut_tex", arena.marks.dep_tex)
		if wood and arena.marks:
			_tuft_mat.set_shader_parameter("sur_vert", true)
			_tuft_mat.set_shader_parameter("sol_col", arena.marks.col_tex)
	_tuft_mat.set_shader_parameter("feuille", 1.0 if Quality.level() > 0 else 0.0)
	_tuft_mat.set_shader_parameter("reflet", 0.12 if tb else 1.0)
	if wood:
		_tuft_mat.set_shader_parameter("pied", Vector4(0.1, 0.115, 0.035, 1.0))
	_tuft_mat.set_shader_parameter("g_origin", Vector2(d.origin_x, d.origin_z))
	_tuft_mat.set_shader_parameter("g_size", Vector2(d.cells_x, d.cells_z))
	if arena.marks:
		_tuft_mat.set_shader_parameter("flat_mask", arena.marks.flat_tex)
	var mesh := _tuft_mesh(pel, 2 if wood and pel else 3, 0.35 if wood and pel else 0.0)
	for c in nx * nz:
		var n := start[c + 1] - start[c]
		if n == 0:
			continue
		var buf := grouped.slice(start[c] * 16, start[c + 1] * 16)
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		mm.mesh = mesh
		mm.instance_count = n
		mm.buffer = buf
		mm.visible_instance_count = roundi(n * gr)
		var mi := MultiMeshInstance3D.new()
		mi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF   # immobile (boîte englobante sûre)
		mi.multimesh = mm
		mi.material_override = _tuft_mat
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)
		_tufts.append(mi)


## Goudron (tarFn du jeu web) lu dans l'image précalculée.
func _tar(x: float, z: float) -> float:
	var d := arena.data
	return _rt.get_pixel(clampi(int((x + d.origin_x) * 4.0), 0, _rt.get_width() - 1), clampi(int((z + d.origin_z) * 4.0), 0, _rt.get_height() - 1)).g


## 3 quads de 0,72 x 0,34 m tournés de 60° et décalés de leur axe, normales vers le haut. Pelouse dense : quads de
## 0,95 x 0,30 m, trois à 60° ou deux à 90°.
static func _tuft_mesh(dense := false, n := 3, large := 0.0) -> ArrayMesh:
	var v := PackedVector3Array()
	var uv := PackedVector2Array()
	var nm := PackedVector3Array()
	var idx := PackedInt32Array()
	var w := large if large > 0.0 else 0.475 if dense else 0.36      # demi-largeur (bois denses : cartes étroites)
	var h := 0.3 if dense else 0.34
	for k in n:
		var b := Basis(Vector3.UP, k * PI / n)
		var o := v.size()
		var dec: float = 0.0 if n == 1 else [0.12, -0.14, 0.09][k] if dense else [0.05, -0.06, 0.04][k]
		for c in [[-w, h, 0.0, 0.0], [w, h, 1.0, 0.0], [-w, 0.0, 0.0, 1.0], [w, 0.0, 1.0, 1.0]]:
			v.append(b * Vector3(c[0], c[1], dec))
			uv.append(Vector2(c[2], c[3]))
			nm.append(Vector3.UP)
		idx.append_array([o, o + 1, o + 2, o + 1, o + 3, o + 2])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = v
	arrays[Mesh.ARRAY_NORMAL] = nm
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_INDEX] = idx
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


# ---------------------------------------------------------------- cailloux

func _build_pebbles(rng: RandomNumberGenerator) -> void:
	# Dôme : pas de cailloux sur le sable ; le détail vient du grain et des rides du sol.
	if arena.kind == Arena.DOME:
		return
	var cote := arena.kind == Arena.COTE
	var d := arena.data
	var dome := arena.is_dirt()
	var np := 1400 if dome else 2600
	var AX := d.half_x
	var AZ := d.half_z
	var buf := PackedFloat32Array()
	var n := 0
	var tr := 0
	while n < np and tr < np * 20:
		tr += 1
		var x := rng.randf_range(-AX, AX)
		var z := rng.randf_range(-AZ, AZ)
		if arena.sdf(x, z) > -1.0 or (arena.tar_at(x, z) if cote else _tar(x, z)) > 0.05:
			continue
		if rng.randf() > (0.6 if dome else 0.05 + d.mud[arena._cell(x, z)] * 1.2):
			continue
		var s := rng.randf_range(0.018, 0.055) * (1.7 if rng.randf() < 0.1 else 1.0)
		var b := Basis.from_euler(Vector3(rng.randf() * 6.0, rng.randf() * 6.0, rng.randf() * 6.0))
		b = b.scaled_local(Vector3(s * rng.randf_range(0.95, 1.6), s * rng.randf_range(0.6, 0.95), s * rng.randf_range(0.95, 1.6)))
		var y := arena.height_at(x, z) - s * 0.05
		var g := (0.028 + 0.075 * pow(rng.randf(), 2.0)) * (1.5 if dome else 1.0)
		buf.append_array([b.x.x, b.y.x, b.z.x, x, b.x.y, b.y.y, b.z.y, y, b.x.z, b.y.z, b.z.z, z,
			g * rng.randf_range(1.0, 1.2), g * 0.9, g * 0.7, 1.0])
		n += 1
	if n == 0:
		return
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = _ico_mesh()
	mm.instance_count = n
	mm.buffer = buf
	mm.visible_instance_count = roundi(n * Quality.amount("dc"))
	var mat := StandardMaterial3D.new()
	mat.vertex_color_use_as_albedo = true
	mat.roughness = 0.82
	mat.diffuse_mode = BaseMaterial3D.DIFFUSE_LAMBERT
	mm.mesh.surface_set_material(0, mat)
	var mi := MultiMeshInstance3D.new()
	mi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	mi.name = "Cailloux"
	mi.multimesh = mm
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)


## Plans de taille des cailloux (normale, distance au centre) : la sphère coupée fait une pierre à facettes. Mêmes valeurs dans
## docs/index.html (PEBP).
const PEBP: Array[Plane] = [Plane(-0.42, 0.83, -0.37, 0.71), Plane(-0.67, -0.49, 0.55, 0.7), Plane(0.91, 0.22, 0.35, 0.68), Plane(0.34, 0.44, -0.83, 0.63), Plane(-0.65, -0.67, -0.34, 0.81), Plane(-0.16, 0.64, 0.75, 0.78), Plane(0.82, -0.54, 0.16, 0.77), Plane(-0.32, 0.02, -0.95, 0.72), Plane(0.18, -0.59, -0.79, 0.78)]


## Icosaèdre subdivisé une fois (IcosahedronGeometry(1, 1) de three.js), taillé par PEBP, normales lissées.
static func _ico_mesh() -> ArrayMesh:
	var t := (1.0 + sqrt(5.0)) / 2.0
	var vs: Array[Vector3] = [Vector3(-1, t, 0), Vector3(1, t, 0), Vector3(-1, -t, 0), Vector3(1, -t, 0),
		Vector3(0, -1, t), Vector3(0, 1, t), Vector3(0, -1, -t), Vector3(0, 1, -t),
		Vector3(t, 0, -1), Vector3(t, 0, 1), Vector3(-t, 0, -1), Vector3(-t, 0, 1)]
	var fs := [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2],
		[10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11],
		[6, 2, 10], [8, 6, 7], [9, 8, 1]]
	var v := PackedVector3Array()
	for f in fs:
		var a: Vector3 = vs[f[0]].normalized()
		var b: Vector3 = vs[f[1]].normalized()
		var c: Vector3 = vs[f[2]].normalized()
		var ab := ((a + b) * 0.5).normalized()
		var bc := ((b + c) * 0.5).normalized()
		var ca := ((c + a) * 0.5).normalized()
		for tri in [[a, ab, ca], [ab, b, bc], [ca, bc, c], [ab, bc, ca]]:
			# Godot affiche les faces dont les sommets tournent dans le sens horaire.
			v.append_array([tri[0], tri[2], tri[1]])
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for q in v:
		var k := 1.0
		for pl in PEBP:
			var t2 := q.dot(pl.normal)
			if t2 > 0.01:
				k = minf(k, pl.d / t2)
		st.add_vertex(q * k)
	st.index()
	st.generate_normals()
	return st.commit()
