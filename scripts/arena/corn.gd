class_name ArenaCorn
extends Node3D
## Maïs du Champ de maïs : des touffes plantées sur des rangs qui vont du sud au nord, vers le silo
## (MaisData.corn_d, tracé de tools/mais_plan.py). Aucune collision : une voiture qui roule dedans couche les
## touffes dans son sens de marche, jusqu'au match suivant (reset).
## Le champ est découpé en carrés de CHUNK m, chacun en deux MultiMesh : plants complets de près, silhouette
## simple (10 triangles) au loin ; les ombres viennent d'un seul volume invisible (_shadow_mesh), pas des plants.
## Dès Standard (High sur téléphone) et hors textures « Simples », le plant proche porte une image
## (tools/gen_mais_feuille.py) jusqu'à quelques mètres de la caméra, puis redevient plein : un seul lot (_lot), rempli avec
## les plants proches, les dessine découpés.
## S'y ajoutent les roseaux de la mare (couchables aussi) et les tiges cassées (décor seul).
## Même construction que CORNF dans docs/index.html.

const CELL := 2.0           # taille des cases de la grille de recherche (m)
const CHUNK := 20.0
const HEIGHT := 2.35        # hauteur d'un plant, panicule comprise (m)
const NU := Vector2(0.875, 0.125)     # coin plein de mais_feuille.webp : la tige (v compté du bas)

var arena: Arena
var _near: Array[MultiMesh] = []
var _far: Array[MultiMesh] = []
var _lot: MultiMesh = null            # plants découpés autour de la caméra (null sans image)
var _plein: ShaderMaterial = null      # leur version pleine, des carrés : elle se cache là où le lot les dessine
var _xf: Array[Transform3D] = []       # place et couleurs de chaque touffe, telles que posées (_put)
var _cd := PackedColorArray()
var _rayon := 0.0
var _repere := Vector2(1e9, 1e9)       # position de la caméra au dernier remplissage du lot
var _a_refaire := true
var _eclaires: Array[ShaderMaterial] = []     # matériaux à contre-jour : _process leur donne le soleil
var _pos: PackedVector3Array = PackedVector3Array()
var _yaw: PackedFloat32Array = PackedFloat32Array()
var _sc: PackedFloat32Array = PackedFloat32Array()
var _dry: PackedFloat32Array = PackedFloat32Array()
var _flat: PackedByteArray = PackedByteArray()
var _at: PackedInt32Array = PackedInt32Array()     # numéro du carré * 4096 + rang dans le carré
var _cen: PackedVector3Array = PackedVector3Array()     # centre de chaque carré
var _grid := {}             # Vector2i -> PackedInt32Array des touffes de la case
var _tick := 0


func _init(p_arena: Arena) -> void:
	arena = p_arena
	name = "Mais"


func _ready() -> void:
	var lv := Quality.level()
	var rng := RandomNumberGenerator.new()
	rng.seed = 2026
	var step: float = [1.0, 0.85, 0.8, 0.7][lv]
	var chunks := {}        # Vector2i -> indices
	var d := arena.data
	for r in ceili(d.half_x * 2.0 / MaisData.ROW):
		var x0 := -d.half_x + r * MaisData.ROW
		var z := -d.half_z + 1.5 + step * fmod(r * 0.618, 1.0)
		while z < d.half_z:
			var px := x0 + MaisData.row_x(z) + rng.randf_range(-0.07, 0.07)
			var pz := z + rng.randf_range(-0.14, 0.14)
			z += step
			var s := arena.sdf(px, pz)
			if s > -MaisData.LOOP + 2.5 or Vector2(px / MaisData.BOWL[0], pz / MaisData.BOWL[1]).length() < 0.98:
				continue
			var cd := MaisData.corn_d(px, pz, s)
			# Lisière : quelques manques et des plants plus courts et plus secs.
			if cd > 0.0 or (cd > -1.0 and rng.randf() < 0.16):
				continue
			var edge := clampf(1.0 + cd / 1.8, 0.0, 1.0)
			var i := _plant(Vector3(px, arena.height_at(px, pz) - 0.04, pz), rng.randf() * TAU,
				(0.93 + 0.09 * sin(px * 0.13 + pz * 0.07) + 0.07 * sin(pz * 0.17 - px * 0.05 + 2.0) + rng.randf_range(-0.05, 0.05)) * (1.0 - 0.14 * edge),
				clampf(edge * rng.randf_range(0.2, 0.9) + (0.5 if rng.randf() < 0.06 else 0.0), 0.0, 1.0))
			var ck := Vector2i(floori(px / CHUNK), floori(pz / CHUNK))
			if not chunks.has(ck):
				chunks[ck] = PackedInt32Array()
			var ca: PackedInt32Array = chunks[ck]
			ca.append(i)
			chunks[ck] = ca
	var reeds := _reeds(rng, lv)
	_at.resize(_pos.size())
	_xf.resize(_pos.size())
	_cd.resize(_pos.size())
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/corn.gdshader")
	# Feuilles en image : dès Standard sur ordinateur, dès High sur téléphone, textures 1K au moins.
	var fl := lv > 0 and (not Quality._phone() or lv >= 2) and Quality.value("tx") > 0
	# Rayon (m) de la découpe autour de la caméra : au-delà, le plant plein, que la carte graphique rejette sans le calculer.
	var rc: float = ([0.0, 0.0, 9.0, 11.0] if Quality._phone() else [0.0, 10.0, 12.0, 14.0])[lv] if fl else 0.0
	# Au-delà de Low et hors téléphones : la touffe lointaine porte l'image des mêmes plants (tools/gen_mais_carte.py).
	var carte := lv > 0 and not Quality._phone()
	var mat_loin := mat
	if carte:
		mat_loin = ShaderMaterial.new()
		mat_loin.shader = preload("res://shaders/mais_carte.gdshader")
		mat_loin.set_shader_parameter("image", preload("res://assets/textures/mais_carte.webp"))
	if fl:
		_plein = _mat_jour(rc)
		if not carte:
			mat_loin = _mat_jour(0.0)
	var pm := _plant_mesh(rng, lv, fl)
	var mesh := [pm[1] if fl else pm[0], _card_mesh() if carte else _far_mesh()]
	var reach: float = [24.0, 32.0, 42.0, 58.0][lv]
	for ck: Vector2i in chunks:
		var ids: PackedInt32Array = chunks[ck]
		var cen := Vector3((ck.x + 0.5) * CHUNK, 0.0, (ck.y + 0.5) * CHUNK)
		var near := _chunk(ids, cen, mesh[0], _plein if fl else mat, CHUNK)
		var far := _chunk(ids, cen, mesh[1], mat_loin, CHUNK)
		near.visibility_range_end = reach
		far.visibility_range_begin = reach
		for k in ids.size():
			_at[ids[k]] = _near.size() * 4096 + k
		_near.append(near.multimesh)
		_far.append(far.multimesh)
		_cen.append(cen)
	# Roseaux : un seul lot, sans version lointaine.
	var rc2 := Vector3(MaisData.POND[0], 0.0, MaisData.POND[1])
	var rm := _chunk(reeds, rc2, _reed_mesh(rng, lv), mat, 10.0)
	for k in reeds.size():
		_at[reeds[k]] = _near.size() * 4096 + k
	_near.append(rm.multimesh)
	_far.append(rm.multimesh)
	_cen.append(rc2)
	_build_stalks(rng, lv)
	if fl:
		var mf := ShaderMaterial.new()
		mf.shader = preload("res://shaders/corn_feuille.gdshader")
		mf.set_shader_parameter("image", _image("mais_feuille"))
		_rayon = rc
		# De quoi tenir tous les plants à portée, semis le plus serré compris.
		var all := PackedInt32Array()
		all.resize(ceili(PI * pow(rc / 0.9 + 1.0, 2.0) * 2.5))
		var lot := _chunk(all, Vector3.ZERO, pm[0], mf, 400.0)
		_lot = lot.multimesh
		_lot.visible_instance_count = 0
		_eclaires = [mf, _plein, mat_loin]
		# Juste avant chaque image : après la caméra, et aussi quand le jeu est en pause.
		RenderingServer.frame_pre_draw.connect(_avant_image)
	var sh := MeshInstance3D.new()
	sh.name = "Ombre des rangs"
	sh.mesh = _shadow_mesh()
	sh.material_override = StandardMaterial3D.new()
	sh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	add_child(sh)
	reset()


## Plant sans image, à contre-jour comme une feuille d'épaisseur moyenne, caché à moins de mini m de la caméra (repere).
func _mat_jour(mini: float) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/corn.gdshader")
	m.set_shader_parameter("rayon", mini)
	m.set_shader_parameter("contre", 0.7)
	return m


## Image avec ses niveaux de détail (l'import par défaut n'en fabrique pas).
static func _image(n: String) -> ImageTexture:
	var im := (load("res://assets/textures/" + n + ".webp") as Texture2D).get_image()
	if im.is_compressed():
		im.decompress()
	if not im.has_mipmaps():
		im.generate_mipmaps()
	return ImageTexture.create_from_image(im)


## Le lot des plants proches, repris quand la caméra a bougé de 75 cm ou qu'un plant s'est couché ; le soleil (direction,
## couleur et force du moment, nul la nuit) pour le contre-jour des feuilles.
func _avant_image() -> void:
	if not is_inside_tree():
		return
	var cam := get_viewport().get_camera_3d()
	if cam:
		var q := Vector2(cam.global_position.x, cam.global_position.z)
		if _a_refaire or q.distance_to(_repere) > 0.75:
			_remplir(q)
	var m := arena.get_parent()
	var w: Variant = m.get("weather") if m else null
	if not (w is Weather):
		return
	var s := (w as Weather).sun
	var c := s.light_color.srgb_to_linear() * (0.0 if Weather.night else s.light_energy)
	for mat: ShaderMaterial in _eclaires:
		mat.set_shader_parameter("soleil_dir", s.global_basis.z.normalized())
		mat.set_shader_parameter("soleil_c", Vector3(c.r * 0.43, c.g * 0.47, c.b * 0.13))


## Met dans le lot les touffes à moins de _rayon de q (hors roseaux) ; les carrés pleins cachent les mêmes (repere).
func _remplir(q: Vector2) -> void:
	_repere = q
	_a_refaire = false
	_plein.set_shader_parameter("repere", q)
	var r := _rayon / 0.9
	var roseaux := _near.size() - 1
	var proches := PackedVector2Array()      # (distance, numéro du plant)
	for gx in range(floori((q.x - r) / CELL), floori((q.x + r) / CELL) + 1):
		for gz in range(floori((q.y - r) / CELL), floori((q.y + r) / CELL) + 1):
			var key := Vector2i(gx, gz)
			if not _grid.has(key):
				continue
			for i in _grid[key]:
				if (_at[i] >> 12) == roseaux:
					continue
				var dist := Vector2(_pos[i].x, _pos[i].z).distance_to(q)
				if dist * (0.9 + 0.2 * _cd[i].g) < _rayon:
					proches.append(Vector2(dist, i))
	proches.sort()          # du plus proche au plus loin : les plants cachés échouent au test de profondeur
	var n := mini(proches.size(), _lot.instance_count)
	for k in n:
		var i := int(proches[k].y)
		_lot.set_instance_transform(k, _xf[i])
		_lot.set_instance_custom_data(k, _cd[i])
	_lot.visible_instance_count = n


## Un lot de plants autour de cen (côté size).
func _chunk(ids: PackedInt32Array, cen: Vector3, mesh: ArrayMesh, mat: ShaderMaterial, size: float) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.use_colors = true           # sans elles, COLOR vaut zéro en Compatibility : maïs noir
	mm.mesh = mesh
	mm.instance_count = ids.size()
	for k in ids.size():
		mm.set_instance_color(k, Color.WHITE)
	var mi := MultiMeshInstance3D.new()
	mi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	mi.position = cen
	mi.multimesh = mm
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.custom_aabb = AABB(Vector3(-size * 0.5 - 1.0, -2.5, -size * 0.5 - 1.0), Vector3(size + 2.0, 6.5, size + 2.0))
	add_child(mi)
	return mi


## Inscrit un plant (couchable) dans la grille ; renvoie son numéro.
func _plant(p: Vector3, yaw: float, sc: float, dry: float) -> int:
	var i := _pos.size()
	_pos.append(p)
	_yaw.append(yaw)
	_sc.append(sc)
	_dry.append(dry)
	_flat.append(0)
	var key := Vector2i(floori(p.x / CELL), floori(p.z / CELL))
	if not _grid.has(key):
		_grid[key] = PackedInt32Array()
	var a: PackedInt32Array = _grid[key]
	a.append(i)
	_grid[key] = a
	return i


## Roseaux de la mare, en bouquets sur la rive ; le côté de la cuvette (est) reste ouvert sur l'eau.
func _reeds(rng: RandomNumberGenerator, lv: int) -> PackedInt32Array:
	var out := PackedInt32Array()
	var n: int = [44, 64, 90, 120][lv]
	var px: float = MaisData.POND[0]
	var pz: float = MaisData.POND[1]
	while out.size() < n:
		var a := rng.randf() * TAU
		if cos(a - 0.35) > 0.35 or sin(a * 3.0 + 0.6) < -0.45:
			continue
		var r := MaisData.POND[2] + rng.randf_range(-0.9, 0.9)
		var x := px + cos(a) * r
		var z := pz + sin(a) * r
		var e := MaisData.pond_edge(x, z)
		if e < -0.45 or e > 0.5:
			continue
		out.append(_plant(Vector3(x, arena.height_at(x, z) - 0.04, z), rng.randf() * TAU, rng.randf_range(0.7, 1.1), rng.randf_range(0.0, 0.45)))
	return out


## Bouquet de roseaux : lames fines, et un ou deux épis bruns.
static func _reed_mesh(rng: RandomNumberGenerator, lv: int) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for k in ([6, 7, 9, 11][lv] as int):
		var a := rng.randf() * TAU
		var d := Vector3(cos(a), 0.0, sin(a))
		var o := Vector3(rng.randf_range(-0.16, 0.16), 0.0, rng.randf_range(-0.16, 0.16))
		var h := rng.randf_range(1.0, 1.7)
		var w := Vector3(-d.z, 0.0, d.x) * 0.026
		var m := o + d * 0.1 * h + Vector3(0.0, h * 0.62, 0.0)
		_quad(st, o - w, o + w, m + w * 0.8, m - w * 0.8, STEM, LEAF, d)
		_tri(st, m - w * 0.8, m + w * 0.8, o + d * 0.34 * h + Vector3(0.0, h, 0.0), LEAF, LEAF, TIP, d)
		if k < 2:
			var e := Vector3(-d.z, 0.0, d.x) * 0.034
			var b := o - d * 0.05 + Vector3(0.0, 1.45 + 0.2 * k, 0.0)
			_quad(st, o - w * 0.4, o + w * 0.4, b + w * 0.4, b - w * 0.4, STEM, STEM, d)
			_quad(st, b - e, b + e, b + e + Vector3(0.0, 0.2, 0.0), b - e + Vector3(0.0, 0.2, 0.0), REED, REED, d)
			_quad(st, b - d * 0.034, b + d * 0.034, b + d * 0.034 + Vector3(0.0, 0.2, 0.0), b - d * 0.034 + Vector3(0.0, 0.2, 0.0), REED, REED, w)
	return st.commit()


## Tiges cassées : chaume en rangs devant la grange, tiges couchées et pâles au bord des masses de maïs. Décor seul,
## affiché jusqu'à 45 m.
func _build_stalks(rng: RandomNumberGenerator, lv: int) -> void:
	var n: int = [260, 450, 800, 1200][lv]
	var d := arena.data
	var by := {}             # Vector2i -> [transform, couleur] à la suite
	var got := 0
	var tries := 0
	while got < n and tries < 60000:
		tries += 1
		var stub := tries % 2 == 0
		var x := rng.randf_range(-d.half_x, d.half_x)
		var z := rng.randf_range(-d.half_z, d.half_z)
		if stub:             # chaume : sur les rangs de la moissonneuse (0,8 m)
			x = MaisData.STUBBLE[0] + rng.randf_range(-1.0, 1.0) * MaisData.STUBBLE[2]
			z = MaisData.STUBBLE[1] + rng.randf_range(-1.0, 1.0) * MaisData.STUBBLE[3]
			x = roundf(x / MaisData.ROW) * MaisData.ROW + MaisData.row_x(z)
		var s := arena.sdf(x, z)
		if s > -1.2 or MaisData.pond_edge(x, z) < 0.4:
			continue
		var cd := MaisData.corn_d(x, z, s)
		var chaume := Vector2((x - MaisData.STUBBLE[0]) / MaisData.STUBBLE[2], (z - MaisData.STUBBLE[1]) / MaisData.STUBBLE[3]).length()
		if cd < 0.05 or (stub and (chaume > 0.97 or s > -MaisData.LOOP + 3.0)) or (not stub and cd > 1.5):
			continue
		var y := arena.height_at(x, z)
		var b := Basis(Vector3.UP, rng.randf() * TAU)
		if stub:
			b = b * Basis(Vector3.RIGHT, rng.randf_range(-0.35, 0.35))
			b = b.scaled_local(Vector3(1.0, rng.randf_range(0.6, 1.25), 1.0))
		else:
			b = b * Basis(Vector3.RIGHT, rng.randf_range(1.25, 1.5))
			b = b.scaled_local(Vector3(1.0, rng.randf_range(2.2, 4.5), 1.0))
		var c := Color.hex(0xb79a62ff).lerp(Color.hex(0x7d6740ff), rng.randf()).srgb_to_linear()
		var ck := Vector2i(floori(x / 30.0), floori(z / 30.0))
		if not by.has(ck):
			by[ck] = []
		(by[ck] as Array).append([Transform3D(b, Vector3(x, y - 0.02, z)), c])
		got += 1
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for w: Vector3 in [Vector3(0.022, 0.0, 0.0), Vector3(0.0, 0.0, 0.022)]:
		var t := Vector3(0.0, 0.26, 0.0)
		for v: Vector3 in [-w, w, w * 0.8 + t, -w, w * 0.8 + t, -w * 0.8 + t * 0.86]:
			st.set_normal(Vector3.UP)
			st.add_vertex(v)
	for v: Vector3 in [Vector3(0.0, 0.1, -0.03), Vector3(0.0, 0.14, 0.03), Vector3(0.2, 0.05, 0.02)]:      # une feuille qui pend
		st.set_normal(Vector3.UP)
		st.add_vertex(v)
	var mesh := st.commit()
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/leaf.gdshader")
	for ck: Vector2i in by:
		var it: Array = by[ck]
		var cen := Vector3((ck.x + 0.5) * 30.0, 0.0, (ck.y + 0.5) * 30.0)
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		mm.mesh = mesh
		mm.instance_count = it.size()
		for k in it.size():
			var t: Transform3D = it[k][0]
			t.origin -= cen
			mm.set_instance_transform(k, t)
			mm.set_instance_color(k, it[k][1])
		var mi := MultiMeshInstance3D.new()
		mi.position = cen
		mi.multimesh = mm
		mi.material_override = mat
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.visibility_range_end = 45.0
		add_child(mi)


## Relève toutes les touffes (nouveau match).
func reset() -> void:
	for i in _pos.size():
		_flat[i] = 0
		_put(i, Basis(Vector3.UP, _yaw[i]).scaled(Vector3(1.0, _sc[i], 1.0)), 0.0, 0.0)


func _put(i: int, b: Basis, up: float, lay: float) -> void:
	var c := _at[i] >> 12
	var k := _at[i] & 4095
	var p := _pos[i]
	var t := Transform3D(b, p - _cen[c] + Vector3(0.0, up, 0.0))
	var cd := Color(lay, fmod(i * 0.618, 1.0), _dry[i], 0.0)
	_xf[i] = Transform3D(b, p + Vector3(0.0, up, 0.0))
	_cd[i] = cd
	_a_refaire = true
	for mm: MultiMesh in [_near[c], _far[c]]:
		mm.set_instance_transform(k, t)
		mm.set_instance_custom_data(k, cd)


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


## Couche les touffes sous la voiture c (boîte de la carrosserie, un peu élargie).
func _crush(c: Car) -> void:
	var p := c.global_position
	if p.y - arena.height_at(p.x, p.z) > 2.0:
		return                      # passe au-dessus (saut)
	var t: Dictionary = VehicleTypes.TYPES[c.type_id]
	var hl: float = (c.hf + c.hr) * 0.5 + 0.3      # longueur actuelle, tôle enfoncée comprise
	var hw: float = float(t["W"]) * 0.5 + 0.3
	var fwd := c.global_basis.z
	fwd.y = 0.0
	if fwd.length_squared() < 1e-4:
		return
	fwd = fwd.normalized()
	var side := Vector3(fwd.z, 0.0, -fwd.x)
	var bc := p + fwd * (c.hf - c.hr) * 0.5         # milieu de la boîte de contact
	var r := float(t["L"]) * 0.5 + 0.8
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
				_put(i, b.scaled(Vector3(1.0, 0.92, 1.0)), 0.1, 1.0)
	# Quelques feuilles qui volent.
	if n > 0 and Fx.inst:
		for k in mini(n, 6):
			var q := p + side * randf_range(-hw, hw) + fwd * randf_range(-hl, hl) + Vector3(0.0, 0.4, 0.0)
			Fx.inst.mud.emit(q, Vector3(v.x * 0.3 + randf_range(-1.5, 1.5), randf_range(1.5, 3.5), v.z * 0.3 + randf_range(-1.5, 1.5)),
				randf_range(0.8, 1.5), randf_range(0.08, 0.16), 0.0, Color(0.55, 0.5, 0.18, 1.0), 5.0)


# Couleurs de fin d'été : vert olive en bas, feuilles qui sèchent, panicules dorées.
const STEM := Color(0.40, 0.46, 0.16)
const LEAF := Color(0.33, 0.42, 0.13)
const TIP := Color(0.66, 0.55, 0.27)
const TASSEL := Color(0.74, 0.58, 0.32)
const COB := Color(0.78, 0.66, 0.40)
const REED := Color(0.42, 0.26, 0.14)


## Couleur d'un sommet : assombrie vers le pied (les rangs se font de l'ombre).
static func _shade(c: Color, y: float) -> Color:
	var k := lerpf(0.3, 1.0, clampf(y / 1.9, 0.0, 1.0))
	var l := c.srgb_to_linear()
	return Color(l.r * k, l.g * k, l.b * k)


## Une touffe : 1 plant en Low et Standard, 2 en High et xHigh ; tige, feuilles arquées, épi et panicule. Rend
## [plant proche, plant plein] : avec fl, le premier est élargi et porte les UV de mais_feuille.webp, le second (mêmes
## tirages, mêmes triangles, aux largeurs d'avant) sert au-delà de la découpe ; sans fl, le second est nul.
static func _plant_mesh(rng: RandomNumberGenerator, lv: int, fl: bool) -> Array:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var pl: SurfaceTool = null
	if fl:
		pl = SurfaceTool.new()
		pl.begin(Mesh.PRIMITIVE_TRIANGLES)
	var nu: Array = [NU, NU, NU, NU] if fl else []
	var np: int = [1, 1, 2, 2][lv]
	var nl: int = [6, 7, 6, 8][lv]
	for q in np:
		var o := Vector3(0.0, 0.0, (q - (np - 1) * 0.5) * 0.4)
		var h := 2.0 - q * 0.16
		var a0 := rng.randf() * TAU
		for a: float in ([a0] if lv < 2 else [a0, a0 + PI * 0.5]):
			var w := Vector3(cos(a), 0.0, sin(a)) * 0.03
			var top := Vector3(0.0, h, 0.0)
			_quad(st, o - w, o + w, o + w * 0.6 + top, o - w * 0.6 + top, STEM, STEM, w, nu)
			if fl:
				_quad(pl, o - w, o + w, o + w * 0.6 + top, o - w * 0.6 + top, STEM, STEM, w)
		for k in nl:
			var f := float(k) / (nl - 1)
			var y := lerpf(0.35, h - 0.25, f)
			var a := a0 + k * PI + rng.randf_range(-0.6, 0.6)
			var dir := Vector3(cos(a), 0.0, sin(a))
			var across := Vector3(-dir.z, 0.0, dir.x)
			var side := across * (0.062 if lv > 0 else 0.085) * (1.35 if fl else 1.0)
			var ln := lerpf(0.72, 0.5, absf(f - 0.45) * 2.0)
			var p0 := o + Vector3(0.0, y, 0.0)
			var p1 := p0 + dir * ln * 0.5 + Vector3(0.0, 0.24, 0.0)
			var p2 := p0 + dir * ln + Vector3(0.0, -0.02 - 0.2 * (1.0 - f), 0.0)
			var tip := LEAF.lerp(TIP, (0.45 + 0.55 * (1.0 - f)) * (0.6 if fl else 1.0))
			var uq: Array = []
			var ut: Array = []
			var nq: Array = []
			var nt: Array = []
			if fl:
				# Une des trois feuilles de l'image, retournée une fois sur deux ; normales cambrées : l'angle se casse.
				var col := float((k + q) % 3)
				var sg := -1.0 if k % 2 == 1 else 1.0
				var uv := func(x: float, v: float) -> Vector2: return Vector2((col + 0.5 + sg * x * 0.49) / 4.0, v)
				var nm := func(fw: float, up: float, sd: float) -> Vector3: return (dir * fw + Vector3.UP * up + across * sd).normalized()
				uq = [uv.call(-0.5, 0.0), uv.call(0.5, 0.0), uv.call(1.0, 0.46), uv.call(-1.0, 0.46)]
				ut = [uv.call(-1.0, 0.46), uv.call(1.0, 0.46), uv.call(0.0, 1.0)]
				nq = [nm.call(0.15, 1.0, -0.35), nm.call(0.15, 1.0, 0.35), nm.call(0.6, 0.8, 0.5), nm.call(0.6, 0.8, -0.5)]
				nt = [nq[3], nq[2], nm.call(1.0, 0.35, 0.0)]
			_quad(st, p0 - side * 0.5, p0 + side * 0.5, p1 + side, p1 - side, LEAF, LEAF.lerp(tip, 0.4), dir, uq, nq)
			_tri(st, p1 - side, p1 + side, p2, LEAF.lerp(tip, 0.4), LEAF.lerp(tip, 0.4), tip, dir, ut, nt)
			if fl:
				var v := side / 1.35
				var t0 := LEAF.lerp(TIP, 0.45 + 0.55 * (1.0 - f))
				var m0 := LEAF.lerp(t0, 0.4)
				_quad(pl, p0 - v * 0.5, p0 + v * 0.5, p1 + v, p1 - v, LEAF, m0, dir, [], nq)
				_tri(pl, p1 - v, p1 + v, p2, m0, m0, t0, dir, [], nt)
		# Épi : un quadrilatère ; en image, élargi et allongé, découpé sous ses spathes.
		var cb := o + Vector3(cos(a0) * 0.07, 1.0, sin(a0) * 0.07)
		var cw := Vector3(-sin(a0), 0.0, cos(a0)) * 0.045
		var cd := Vector3(cos(a0), 0.0, sin(a0))
		var haut := Vector3(0.0, 0.27, 0.0)
		if fl:
			var e := cw * 1.6
			var b := cb - Vector3(0.0, 0.02, 0.0)
			var t := cb + Vector3(0.0, 0.34, 0.0)
			var vert := COB.lerp(LEAF, 0.72)          # spathes vert paille
			_quad(st, b - e, b + e, t + e, t - e, vert, vert, cd, [Vector2(0.754, 0.64), Vector2(0.996, 0.64), Vector2(0.996, 0.996), Vector2(0.754, 0.996)])
			_quad(pl, cb - cw, cb + cw, cb + cw + haut, cb - cw + haut, vert, vert, cd)
		else:
			_quad(st, cb - cw, cb + cw, cb + cw + haut, cb - cw + haut, COB, COB, cd)
		# Panicule : deux triangles par branche ; en image, épaissis et découpés en épillets.
		for a: float in ([a0 + 0.8] if lv == 0 else [a0 + 0.8, a0 + 2.4]):
			var w := Vector3(cos(a), 0.0, sin(a)) * 0.13
			var t0 := o + Vector3(0.0, h - 0.06, 0.0)
			var p := t0 + w + Vector3(0.0, 0.36, 0.0)
			var r := t0 - w + Vector3(0.0, 0.32, 0.0)
			var i1 := t0 + w * 0.2 + Vector3(0.0, 0.2, 0.0)
			var i2 := t0 - w * 0.2 + Vector3(0.0, 0.2, 0.0)
			if fl:
				var ua := Vector2(0.875, 0.27)
				var ub := Vector2(0.9875, 0.62)
				var uc := Vector2(0.77, 0.55)
				_tri(st, t0, p, t0 - w * 0.12 + Vector3(0.0, 0.27, 0.0), TASSEL, TASSEL, TASSEL, w, [ua, ub, uc])
				_tri(st, t0, t0 + w * 0.12 + Vector3(0.0, 0.25, 0.0), r, TASSEL, TASSEL, TASSEL, -w, [ua, uc, ub])
				_tri(pl, t0, p, i1, TASSEL, TASSEL, TASSEL, w)
				_tri(pl, t0, i2, r, TASSEL, TASSEL, TASSEL, -w)
			else:
				_tri(st, t0, p, i1, TASSEL, TASSEL, TASSEL, w)
				_tri(st, t0, i2, r, TASSEL, TASSEL, TASSEL, -w)
	return [st.commit(), pl.commit() if fl else null]


## Silhouette d'une touffe au loin : deux plans croisés, sommet en trois pointes.
static func _far_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	# Plus sombre que les vraies feuilles : la silhouette est pleine, sans les trous d'ombre d'un plant (55 % en linéaire).
	var leaf := LEAF * 0.76
	var mid := LEAF.lerp(TIP, 0.15) * 0.76
	var high := LEAF.lerp(TIP, 0.25) * 0.76
	var tassel := LEAF.lerp(TASSEL, 0.6) * 0.76
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for a: float in [0.35, 1.9]:
		var d := Vector3(cos(a), 0.0, sin(a))
		var n := Vector3(-d.z, 0.0, d.x)
		var up := Vector3.UP
		_quad(st, -d * 0.3, d * 0.3, d * 0.52 + up * 1.45, -d * 0.52 + up * 1.45, leaf, mid, n)
		for k in 3:
			var c := d * (k - 1) * 0.35
			_tri(st, c - d * 0.19 + up * 1.45, c + d * 0.19 + up * 1.45, c * 1.15 + up * (2.32 - 0.14 * absf(k - 0.8)), mid, high, tassel, n)
	return st.commit()


## Touffe au loin en image : deux plans croisés de 1,6 × 2,4 m, chacun sur une moitié de mais_carte.webp (4 triangles).
static func _card_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in 2:
		var a: float = [0.35, 1.9][i]
		var d := Vector3(cos(a), 0.0, sin(a)) * 0.8
		var n := Vector3(-sin(a) * 0.3, 0.95, cos(a) * 0.3)
		for q: Array in [[-1.0, 0.0], [1.0, 0.0], [1.0, 2.4], [-1.0, 0.0], [1.0, 2.4], [-1.0, 2.4]]:
			st.set_normal(n)
			st.set_uv(Vector2(i * 0.5 + (q[0] + 1.0) * 0.25, 1.0 - q[1] / 2.4))
			st.add_vertex(d * q[0] + Vector3(0.0, q[1], 0.0))
	return st.commit()


## Volume des masses de maïs (cases de 2 m), qui ne sert qu'à projeter les ombres.
func _shadow_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var g := 2.0
	var hit := {}
	var nx := ceili(arena.data.half_x / g)
	var nz := ceili(arena.data.half_z / g)
	for i in range(-nx, nx):
		for j in range(-nz, nz):
			var c := Vector2((i + 0.5) * g, (j + 0.5) * g)
			if MaisData.corn_d(c.x, c.y, arena.sdf(c.x, c.y)) < -0.5:
				hit[Vector2i(i, j)] = true
	var top := func(i: int, j: int) -> Vector3:
		var x := i * g
		var z := j * g
		return Vector3(x, arena.height_at(x, z) + 1.75 + 0.35 * fposmod(sin(i * 12.99 + j * 78.23) * 437.58, 1.0), z)
	for k: Vector2i in hit:
		var t := [top.call(k.x, k.y), top.call(k.x + 1, k.y), top.call(k.x + 1, k.y + 1), top.call(k.x, k.y + 1)]
		for v: Vector3 in [t[0], t[1], t[2], t[0], t[2], t[3]]:
			st.add_vertex(v)
		var nb := [Vector2i(0, -1), Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0)]
		for e in 4:
			if hit.has(k + nb[e]):
				continue
			var a: Vector3 = t[e]
			var b: Vector3 = t[(e + 1) % 4]
			var a1 := Vector3(a.x, a.y - 1.75, a.z)
			var b1 := Vector3(b.x, b.y - 1.75, b.z)
			for v: Vector3 in [a, a1, b1, a, b1, b]:
				st.add_vertex(v)
	return st.commit()


## Faces avec une normale à moitié tournée vers le ciel : le champ prend le soleil rasant comme une masse. uv (v compté du
## bas de l'image) et nv (normale de chaque sommet) sont facultatifs.
static func _tri(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, ca: Color, cb: Color, cc: Color, out: Vector3,
		uv: Array = [], nv: Array = []) -> void:
	var n := (Vector3.UP * 0.7 + Vector3(out.x, 0.0, out.z).normalized() * 0.7).normalized()
	var k := 0
	for e: Array in [[a, ca], [b, cb], [c, cc]]:
		st.set_color(_shade(e[1], (e[0] as Vector3).y))
		st.set_normal(n if nv.is_empty() else nv[k])
		if not uv.is_empty():
			st.set_uv(Vector2((uv[k] as Vector2).x, 1.0 - (uv[k] as Vector2).y))
		st.add_vertex(e[0])
		k += 1


static func _quad(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3, c0: Color, c1: Color, out: Vector3,
		uv: Array = [], nv: Array = []) -> void:
	_tri(st, a, b, c, c0, c0, c1, out, [] if uv.is_empty() else [uv[0], uv[1], uv[2]], [] if nv.is_empty() else [nv[0], nv[1], nv[2]])
	_tri(st, a, c, d, c0, c1, c1, out, [] if uv.is_empty() else [uv[0], uv[2], uv[3]], [] if nv.is_empty() else [nv[0], nv[2], nv[3]])
