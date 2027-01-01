class_name CoteDecor
extends Node3D
## Pacific Fury, « La côte sauvage » : tout ce qui entoure l'aire de jeu.
## - Côte : relief jusqu'à 2 km (plage et dunes qui filent droit, aucune falaise), arche, hôtel de plage et maisons jumelles
##   (tools/cote_village.py), ville et pinède (tools/cote_ville.py), base militaire (tools/cote_base.py), ganivelles, bouées,
##   oyats ; un seul fichier de maillages (assets/arenas/cote_decor_data.gd, tools/gen_cote_decor.py, format CTD1), blocs choisis
##   selon le niveau graphique, modèles répétés en MultiMesh.
## - Océan : une nappe (shaders/cote_mer.gdshader), sans simulation ni collision ; l'écume suit le vrai bord de l'eau
##   grâce à la carte des hauteurs de l'aire, que le sol lit aussi pour son sable mouillé.
## Mêmes données et mêmes réglages que coteDecor dans docs/index.html.

var decor: ArenaDecor
var arena: Arena
var _mat: ShaderMaterial               # pièces à une face
var _mat_ds: ShaderMaterial            # toiles et oyats : deux faces
var _mat_ar: ShaderMaterial            # pièces arrachées par le tsunami : une face, deux faces
var _mat_ar_ds: ShaderMaterial
var _crew: MultiMeshInstance3D          # équipiers : ils partent à l'alerte
var _oyats: Array[MultiMesh] = []       # oyats, par carrés de 24 m, et le centre de chaque carré
var _oyats_c := PackedVector2Array()
var barrieres: Array[MultiMesh] = []    # zone militaire : tronçons de barrière, puis leurs panneaux (CoteZone les déplace)
var _land := PackedFloat32Array()       # nappe du tsunami hors de l'aire : sol et épaisseur d'eau (m), bloc 4
var _land_g := Vector4()                # coin (x, z), pas, points par rangée
var _sable: ShaderMaterial              # sable soufflé au ras du sol (High et au-delà)
var _sea: ShaderMaterial
var _ocean: MeshInstance3D
var vague: CoteVague          # la grande vague du tsunami
var _calm: ArrayMesh          # nappe de la mer calme
var _wave: ArrayMesh          # nappe du tsunami : zone inondée comprise, plus fine au large
var _sun_c := Color(1.5, 1.14, 0.72)    # dernier réglage de Weather (appliqué dès que les matériaux existent)
var _light_c := Color(1.0, 0.95, 0.86)
var _gust := 0.7
var _floor: ImageTexture                # carte du fond : hauteur du sol près du rivage (16 bits sur deux canaux)
var _floor_map := Vector4(-320.0, -140.0, 1.0 / 640.0, 1.0 / 128.0)
var _floor_step := 1.0                  # pas de la carte du fond (m)


func _init(p_decor: ArenaDecor) -> void:
	decor = p_decor
	arena = p_decor.arena
	name = "Decor de la cote"


func _ready() -> void:
	var pub: Texture2D = load("res://assets/arenas/cote_pub.webp")
	var ville: Texture2D = load("res://assets/arenas/cote_ville.webp")
	_mat = ShaderMaterial.new()
	_mat.shader = preload("res://shaders/cote_decor.gdshader")
	_mat_ds = ShaderMaterial.new()
	_mat_ds.shader = preload("res://shaders/cote_decor_ds.gdshader")
	_mat_ar = ShaderMaterial.new()
	_mat_ar.shader = preload("res://shaders/cote_decor_arrache.gdshader")
	_mat_ar_ds = ShaderMaterial.new()
	_mat_ar_ds.shader = preload("res://shaders/cote_decor_arrache_ds.gdshader")
	for m: ShaderMaterial in [_mat, _mat_ds, _mat_ar, _mat_ar_ds]:
		m.set_shader_parameter("pub", pub)
		m.set_shader_parameter("ville", ville)
	_build_meshes()
	_build_sea()
	set_light(_sun_c, _light_c, _gust)


## Matériaux qui affichent le ciel (Weather leur donne ses photos) : l'océan le reflète.
func sky_materials() -> Array[ShaderMaterial]:
	return [_sea, vague.mat, vague.mist] if _sea else []


## Lumière reçue par l'eau (Weather) : sun = couleur du soleil sur l'eau,
## light = éclairement de l'eau, gust = force du vent (toiles et oyats).
func set_light(sun: Color, light: Color, gust: float) -> void:
	_sun_c = sun
	_light_c = light
	_gust = gust
	if _sea:
		for m: ShaderMaterial in [_sea, vague.mat, vague.mist]:
			m.set_shader_parameter("sun_col", Vector3(sun.r, sun.g, sun.b))
			m.set_shader_parameter("light", Vector3(light.r, light.g, light.b))
	for m: ShaderMaterial in [_mat, _mat_ds]:
		if m:
			m.set_shader_parameter("gust", gust)
	if _sable:
		_sable.set_shader_parameter("lum", Vector3(sun.r, sun.g, sun.b) * 0.42 + Vector3(light.r, light.g, light.b) * 0.42)


## Brume (Weather), couleurs linéaires : au large, vers le soleil, et sa densité. Mer et décor la calculent au pixel.
func set_haze(far: Color, warm: Color, density: float) -> void:
	for m: ShaderMaterial in [_mat, _mat_ds, _mat_ar, _mat_ar_ds, _sea]:
		if m:
			m.set_shader_parameter("brume_a", Vector3(far.r, far.g, far.b))
			m.set_shader_parameter("brume_b", Vector3(warm.r, warm.g, warm.b))
			m.set_shader_parameter("brume_n", density)


## Tsunami (s : Tsunami.state) : l'océan et le sol (film d'eau sur le sable) reçoivent les niveaux devant et derrière le
## front, sa position, le bourrelet de la nappe et l'écume ; la grande vague avance avec lui (CoteVague) ;
## t : heure du tsunami (s), pour ce qu'il arrache.
func set_tsunami(s: PackedFloat32Array, t: float) -> void:
	for m: ShaderMaterial in [_mat_ar, _mat_ar_ds]:
		m.set_shader_parameter("tsu_t", t)
	if _crew:
		_crew.visible = s[0] < 1.0
	if _sable:
		_sable.set_shader_parameter("calme", s[3] > 9000.0)
	if _ocean:
		_ocean.mesh = _wave if s[3] < 9000.0 else _calm
	for m: ShaderMaterial in [_sea, arena.ground_mat]:
		if m:
			m.set_shader_parameter("tsu", Vector4(s[1], s[2], s[3], s[4]))
			m.set_shader_parameter("tsu_f", s[5])
			m.set_shader_parameter("tsu_h", s[7] * (1.0 - 0.38 * smoothstep(2.3, 6.5, s[8])) * (1.0 - smoothstep(56.0, 88.0, -s[3])))       # l'ombre suit la vague sur la plage
	if _sea:
		_sea.set_shader_parameter("tsu_r", s[6])
		vague.update(s)


## Rivage et carte du fond (bloc 2 du fichier) : donnés à l'océan.
func _sea_params(mat: ShaderMaterial) -> void:
	mat.set_shader_parameter("sea_h", _floor)
	mat.set_shader_parameter("sea_map", _floor_map)
	mat.set_shader_parameter("sea_step", _floor_step)
	var s: Array = CoteData.SHORE
	mat.set_shader_parameter("shore_a", Vector4(s[0], s[1], s[2], s[3]))
	mat.set_shader_parameter("shore_b", Vector3(s[4], s[5], s[6]))


# ---------------------------------------------------------------- maillages (format CTD1)

func _build_meshes() -> void:
	var b := Marshalls.base64_to_raw(preload("res://assets/arenas/cote_decor_data.gd").B64)
	var ql := Quality.level()
	var n := b.decode_u16(4)
	var o := 6
	for ci in n:
		var type := b.decode_u8(o)
		var unit := 1.0 / float(1 << b.decode_u8(o + 1))
		var qmin := b.decode_u8(o + 2)
		var qmax := b.decode_u8(o + 3)
		var flags := b.decode_u8(o + 4)
		var nv := b.decode_u32(o + 8)
		var ni := b.decode_u32(o + 12)
		var nins := b.decode_u32(o + 16)
		if type == 2:
			# Carte du fond : nv x ni points, précédés du coin (x, z), du pas et de la demi-amplitude.
			var st := b.decode_float(o + 28)
			_floor = ImageTexture.create_from_image(Image.create_from_data(nv, ni, false, Image.FORMAT_RG8, b.slice(o + 36, o + 36 + nv * ni * 2)))
			_floor_map = Vector4(b.decode_float(o + 20), b.decode_float(o + 24), 1.0 / (nv * st), 1.0 / (ni * st))
			_floor_step = st
			o += 36 + nv * ni * 2
			continue
		if type == 3:
			# Pièces que le tsunami arrache : pivot, puis chemin de l'eau, rendu en heure du front (Tsunami.state).
			var ts: Array = CoteData.TSU
			var reach: float = float(ts[3]) + 4.0
			var pieces := PackedVector4Array()
			pieces.resize(120)
			pieces.fill(Vector4(0.0, 0.0, 0.0, 1e9))
			for i in nv:
				var q := o + 20 + i * 16
				var a := clampf(b.decode_float(q + 12) - 2.0, 0.0, reach - 2.0)
				pieces[i + 1] = Vector4(b.decode_float(q), b.decode_float(q + 4), b.decode_float(q + 8),
					float(ts[0]) + float(ts[1]) + 1.4 * reach / float(ts[9]) * (1.0 - pow(1.0 - a / reach, 1.0 / 1.4)))
			for m: ShaderMaterial in [_mat_ar, _mat_ar_ds]:
				m.set_shader_parameter("piece", pieces)
			o += 20 + nv * 16
			continue
		if type == 4:
			# Sol et épaisseur d'eau du tsunami autour de l'aire (front de mer, camp).
			_land_g = Vector4(b.decode_float(o + 20), b.decode_float(o + 24), b.decode_float(o + 28), nv)
			var sc := b.decode_float(o + 32)
			_land.resize(nv * ni * 2)
			for i in nv * ni * 2:
				_land[i] = b.decode_s16(o + 36 + i * 2) * sc
			o += 36 + nv * ni * 4
			continue
		var vo := o + 20
		var io := vo + nv * 14
		var so := io + ni * 2
		o = so + nins * 12
		if ql < qmin or ql > qmax:
			continue
		var v := PackedVector3Array()
		var nn := PackedVector3Array()
		var c := PackedColorArray()
		var uv := PackedVector2Array()
		v.resize(nv)
		nn.resize(nv)
		c.resize(nv)
		uv.resize(nv)
		for i in nv:
			var q := vo + i * 14
			v[i] = Vector3(b.decode_s16(q), b.decode_s16(q + 2), b.decode_s16(q + 4)) * unit
			nn[i] = Vector3(b.decode_s8(q + 6), b.decode_s8(q + 7), b.decode_s8(q + 8)) / 127.0
			uv[i] = Vector2(b.decode_u8(q + 9) / 255.0, b.decode_u8(q + 13))
			c[i] = Color8(b.decode_u8(q + 10), b.decode_u8(q + 11), b.decode_u8(q + 12))
		var idx := PackedInt32Array()
		idx.resize(ni)
		for i in range(0, ni, 3):              # Godot : faces dans le sens horaire
			idx[i] = b.decode_u16(io + i * 2)
			idx[i + 1] = b.decode_u16(io + i * 2 + 4)
			idx[i + 2] = b.decode_u16(io + i * 2 + 2)
		var arr := []
		arr.resize(Mesh.ARRAY_MAX)
		arr[Mesh.ARRAY_VERTEX] = v
		arr[Mesh.ARRAY_NORMAL] = nn
		arr[Mesh.ARRAY_COLOR] = c
		arr[Mesh.ARRAY_TEX_UV] = uv
		arr[Mesh.ARRAY_INDEX] = idx
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
		var mat := (_mat_ar_ds if flags & 1 else _mat_ar) if flags & 4 else _mat_ds if flags & 1 else _mat
		if type == 0:
			var mi := MeshInstance3D.new()
			mi.name = "Bloc%d" % ci
			mi.mesh = mesh
			mi.material_override = mat
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(mi)
			continue
		# Modèle répété : seules les instances du niveau graphique sont gardées.
		var xf: Array[Transform3D] = []
		var tint := PackedFloat32Array()
		for i in nins:
			var q := so + i * 12
			if b.decode_u8(q + 10) > ql:
				continue
			var yaw := b.decode_u8(q + 6) / 256.0 * TAU
			var sxz := b.decode_u8(q + 7) / 32.0
			var sy := b.decode_u8(q + 8) / 32.0
			var bs := Basis(Vector3.UP, yaw).scaled_local(Vector3(sxz, sy, sxz))
			xf.append(Transform3D(bs, Vector3(b.decode_s16(q), b.decode_s16(q + 2), b.decode_s16(q + 4)) / 32.0))
			tint.append(b.decode_u8(q + 9) / 255.0)
		if xf.is_empty():
			continue
		if b.decode_u8(vo + 13) == 3:
			_add_oyats(ci, mesh, mat, xf, tint)
			continue
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		mm.mesh = mesh
		mm.instance_count = xf.size()
		for i in xf.size():
			mm.set_instance_transform(i, xf[i])
			mm.set_instance_color(i, Color(tint[i], tint[i], tint[i]))
		var mmi := MultiMeshInstance3D.new()
		mmi.name = "Repete%d" % ci
		mmi.multimesh = mm
		mmi.material_override = mat
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mmi)
		if flags & 8:
			_crew = mmi
		if flags & 16:
			barrieres.append(mm)
			mmi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
			if ql > 0:
				mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON


## Oyats : carrés de 24 m sautés hors du champ, éclaircis au loin (_process). Ordre mélangé : les premières touffes d'un carré le
## couvrent en entier. Même loi que le jeu web (coteDecor, tuftOrd).
func _add_oyats(ci: int, mesh: ArrayMesh, mat: Material, xf: Array[Transform3D], tint: PackedFloat32Array) -> void:
	var cells := {}
	for i in xf.size():
		var k := Vector2i(floori(xf[i].origin.x / 24.0), floori(xf[i].origin.z / 24.0))
		if not cells.has(k):
			cells[k] = []
		cells[k].append(i)
	for k: Vector2i in cells:
		var ids: Array = cells[k]
		ids.sort_custom(func(p: int, q: int) -> bool: return fposmod(p * 0.618034, 1.0) < fposmod(q * 0.618034, 1.0))
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		mm.mesh = mesh
		mm.instance_count = ids.size()
		for i in ids.size():
			var t := tint[ids[i]]
			mm.set_instance_transform(i, xf[ids[i]])
			mm.set_instance_color(i, Color(t, t, t))
		var mmi := MultiMeshInstance3D.new()
		mmi.name = "Oyats%d_%d_%d" % [ci, k.x, k.y]
		mmi.multimesh = mm
		mmi.material_override = mat
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mmi)
		_oyats.append(mm)
		_oyats_c.append(Vector2(k.x * 24.0 + 12.0, k.y * 24.0 + 12.0))


func _process(_dt: float) -> void:
	var cam := get_viewport().get_camera_3d()
	if not cam:
		return
	var p := Vector2(cam.global_position.x, cam.global_position.z)
	for i in _oyats.size():
		var n := ceili(_oyats[i].instance_count * (1.0 - 0.7 * smoothstep(40.0, 120.0, _oyats_c[i].distance_to(p) - 17.0)))
		if n != _oyats[i].visible_instance_count:
			_oyats[i].visible_instance_count = n


# ---------------------------------------------------------------- océan

## Nappe d'eau : mailles de 1 m en travers du rivage près de l'aire (les crêtes des rouleaux s'y gonflent), puis de
## plus en plus larges jusqu'à l'horizon.
## Maillage de la nappe : une rangée de sommets par z, une colonne par x.
static func _sheet(xs: PackedFloat32Array, zs: PackedFloat32Array) -> ArrayMesh:
	var nx := xs.size()
	var nz := zs.size()
	var v := PackedVector3Array()
	v.resize(nx * nz)
	for j in nz:
		for i in nx:
			v[j * nx + i] = Vector3(xs[i], 0.0, zs[j])
	var idx := PackedInt32Array()
	for j in nz - 1:
		for i in nx - 1:
			var a := j * nx + i
			idx.append_array([a, a + nx, a + 1, a + 1, a + nx, a + nx + 1])      # sens horaire vu du dessus
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_INDEX] = idx
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	mesh.custom_aabb = AABB(Vector3(-4200.0, -1.0, -4200.0), Vector3(8400.0, 8.0, 4200.0))
	return mesh


## Sol et épaisseur d'eau (m) du tsunami hors de l'aire ; x = -1e9 hors de la carte.
func _land_at(x: float, z: float) -> Vector2:
	var nx := int(_land_g.w)
	if nx == 0:
		return Vector2(-1e9, 0.0)
	var fx := (x - _land_g.x) / _land_g.z
	var fz := (z - _land_g.y) / _land_g.z
	if fx < 0.0 or fz < 0.0 or fx >= nx - 1 or fz >= _land.size() / (2.0 * nx) - 1.0:
		return Vector2(-1e9, 0.0)
	var i := int(fx)
	var j := int(fz)
	var p := func(a: int, b: int) -> Vector2: return Vector2(_land[(b * nx + a) * 2], _land[(b * nx + a) * 2 + 1])
	return (p.call(i, j) as Vector2).lerp(p.call(i + 1, j), fx - i).lerp((p.call(i, j + 1) as Vector2).lerp(p.call(i + 1, j + 1), fx - i), fz - j)


## Nappe du tsunami : la mer, puis toute la zone inondée (Tsunami.edge), posée sur le sol. Sommets de la zone inondée :
## hauteur du sol en y, UV = (épaisseur d'eau au plus fort, chemin de l'eau), UV2 = sens du courant (tsu_land du shader).
## Seules les mailles mouillées sont gardées.
func _flood_sheet(xs: PackedFloat32Array, zs: PackedFloat32Array) -> ArrayMesh:
	var nx := xs.size()
	var nz := zs.size()
	var id := PackedInt32Array()          # numéro du sommet gardé, -1 sinon
	id.resize(nx * nz)
	id.fill(-1)
	var pos := PackedVector3Array()
	pos.resize(nx * nz)
	var fl := PackedVector2Array()
	fl.resize(nx * nz)
	var hors := PackedByteArray()         # 1 : sommet hors de l'aire
	hors.resize(nx * nz)
	for j in nz:
		var z := zs[j]
		for i in nx:
			var x := xs[i]
			var k := j * nx + i
			fl[k].x = -0.5
			pos[k] = Vector3(x, -2.0, z)
			# Hors de l'aire : bloc 4 du fichier.
			if z > -82.0 and arena.sdf(x, z) > 0.0:
				var l := _land_at(x, z)
				if l.x > -1e8:
					var ta := z - CoteData.shore_z(x)
					hors[k] = 1
					pos[k].y = l.x
					fl[k] = Vector2(maxf(minf(l.y, float(CoteData.TSU[2]) - l.x + 0.3 * ta) if ta < 0.0 else l.y, -0.5), ta)
					continue
			if absf(x) > 206.0 or z < -80.0:
				continue
			var e := Tsunami.edge(x, z)
			var sd := arena.sdf(x, z)
			if e < -4.0 or sd > 7.0:
				continue
			var h := arena.height_at(x, z)
			var d := minf(Tsunami.depth(e), (4.0 - sd) * 0.35)           # au-delà de l'enceinte, l'eau s'arrête à 4 m
			var t := z - CoteData.shore_z(x)
			if t < 0.0:
				d = minf(d, float(CoteData.TSU[2]) - h + 0.3 * t)      # la mer prend le relais
			pos[k].y = h
			fl[k] = Vector2(maxf(d, -0.5), Tsunami.path(x, z))
	var v := PackedVector3Array()
	var uv := PackedVector2Array()
	var uv2 := PackedVector2Array()
	var idx := PackedInt32Array()
	for j in nz - 1:
		for i in nx - 1:
			var a := j * nx + i
			if zs[j] > -45.9 and maxf(maxf(fl[a].x, fl[a + 1].x), maxf(fl[a + nx].x, fl[a + nx + 1].x)) < -0.3:
				continue
			for k: int in [a, a + nx, a + 1, a + nx + 1]:
				if id[k] < 0:
					id[k] = v.size()
					v.append(pos[k])
					uv.append(fl[k])
					uv2.append(Tsunami.flow(pos[k].x, pos[k].z) if fl[k].x > -0.5 and hors[k] == 0 else Vector2(0.0, 1.0))
			idx.append_array([id[a], id[a + nx], id[a + 1], id[a + 1], id[a + nx], id[a + nx + 1]])
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_TEX_UV] = uv
	arr[Mesh.ARRAY_TEX_UV2] = uv2
	arr[Mesh.ARRAY_INDEX] = idx
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	mesh.custom_aabb = AABB(Vector3(-4200.0, -3.0, -4200.0), Vector3(8400.0, 26.0, 4330.0))
	return mesh


func _build_sea() -> void:
	var xs := PackedFloat32Array([-4200.0, -2400.0, -1400.0, -900.0, -620.0, -440.0, -320.0, -260.0, -230.0, -214.0])
	var x := -204.0
	while x <= 204.01:
		xs.append(x)
		x += 4.0
	for e: float in [214.0, 230.0, 260.0, 320.0, 440.0, 620.0, 900.0, 1400.0, 2400.0, 4200.0]:
		xs.append(e)
	# Mer calme : jusqu'à z = -46. Nappe du tsunami, dessinée le temps de la vague seulement : elle couvre la zone inondée
	# (_flood_sheet) ; au large, mailles de 2 m puis de 4 m jusqu'à 180 m du rivage, où la crête se dessine pendant son
	# approche.
	var fine := 1.0 if Quality.level() > 0 else 2.0
	var zs := PackedFloat32Array()
	var z := -46.0
	while z >= -112.01:
		zs.append(z)
		z -= fine
	for e: float in [-118.0, -126.0, -138.0, -156.0, -184.0, -230.0, -300.0, -420.0, -620.0, -950.0, -1500.0, -2500.0, -4200.0]:
		zs.append(e)
	var zw := PackedFloat32Array()
	z = 178.0
	while z > 78.0:
		zw.append(z)
		z -= 4.0
	z = 78.0
	while z >= -112.01:
		zw.append(z)
		z -= fine
	while z >= -160.01:
		zw.append(z)
		z -= 2.0
	while z >= -240.01:
		zw.append(z)
		z -= 4.0
	for e: float in [-256.0, -280.0, -320.0, -380.0, -460.0, -620.0, -950.0, -1500.0, -2500.0, -4200.0]:
		zw.append(e)
	_calm = _sheet(xs, zs)
	var xw := xs.slice(0, 6)
	xw.append_array([-400.0, -360.0])
	x = -344.0
	while x < -210.0:
		xw.append(x)
		x += 6.0
	x = -205.0
	while x <= 205.01:
		xw.append(x)
		x += 2.5
	x = 211.0
	while x < 250.0:
		xw.append(x)
		x += 6.0
	xw.append_array(xs.slice(xs.size() - 8))
	_wave = _flood_sheet(xw, zw)
	_sea = ShaderMaterial.new()
	_sea.shader = preload("res://shaders/cote_mer.gdshader")
	_sea.set_shader_parameter("lq", Quality.level() == 0)
	_sea.set_shader_parameter("sun_dir", CoteData.SUN.normalized())
	_sea_params(_sea)
	Tribune.eau(_sea)
	if Quality.level() > 0 and (Quality.hq() or not Quality._phone()):
		# Fond vu à travers l'eau : l'image du sable de la plage ; en textures « Simples », la plus petite.
		if arena.sable_vif():
			_sea.set_shader_parameter("sable_tex", Tribune.tex("sable_mottes%s.jpg" % ("512" if Quality.value("tx") == 1 else "1k")))
			_sea.set_shader_parameter("sable_moy", 0.44)
		else:
			_sea.set_shader_parameter("sable_tex", Tribune.tex("sable512.jpg"))
	var mi := MeshInstance3D.new()
	mi.name = "Ocean"
	mi.mesh = _calm
	_ocean = mi
	mi.material_override = _sea
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	vague = CoteVague.new(arena)
	add_child(vague)
	if Quality.hq():
		_build_sable()


## Sable soufflé au ras du sol ferme : rubans posés dans le sens du vent, un seul maillage immobile ; seules les traînées y
## courent (shaders/cote_sable.gdshader). Même tirage que docs/index.html.
func _build_sable() -> void:
	var v := PackedVector3Array()
	var c := PackedFloat32Array()
	var idx := PackedInt32Array()
	var wind := Vector2(0.45, 0.893)
	var sd := 77
	var n := 0
	for essai in 900:
		if n >= 64:
			break
		var r := PackedFloat32Array()
		for i in 4:
			sd = sd * 16807 % 2147483647
			r.append(sd / 2147483647.0)
		var p0 := Vector2((r[0] - 0.5) * 206.0, -57.0 + r[1] * 104.0)
		var len := 18.0 + r[2] * 16.0
		var w := 1.6 + r[3] * 2.2
		var m := ceili(len / 1.5)
		var pts := PackedVector3Array()
		var q := PackedFloat32Array()
		var ok := true
		for i in m + 1:
			for j in range(-1, 2):
				var a := float(i) / m * len
				var p := p0 + wind * a + Vector2(wind.y, -wind.x) * (j * w * 0.5)
				var y := arena.height_at(p.x, p.y)
				if arena.sdf(p.x, p.y) > -2.0 or p.y - CoteData.shore_z(p.x) < 2.5 or (i > 0 and absf(y + 0.045 - pts[pts.size() - 3].y) > 0.5):
					ok = false
					break
				pts.append(Vector3(p.x, y + 0.045, p.y))
				q.append_array([a, float(j), float(i) / m, n * 7.3])
			if not ok:
				break
		if not ok:
			continue
		var o := v.size()
		v.append_array(pts)
		c.append_array(q)
		for i in m:
			for j in 2:
				var a := o + i * 3 + j
				idx.append_array([a, a + 3, a + 1, a + 1, a + 3, a + 4])
		n += 1
	if n == 0:
		return
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_CUSTOM0] = c
	arr[Mesh.ARRAY_INDEX] = idx
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr, [], {}, Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
	_sable = ShaderMaterial.new()
	_sable.shader = preload("res://shaders/cote_sable.gdshader")
	var mi := MeshInstance3D.new()
	mi.name = "Sable"
	mi.mesh = mesh
	mi.material_override = _sable
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
