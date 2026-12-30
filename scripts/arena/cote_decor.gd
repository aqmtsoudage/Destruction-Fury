class_name CoteDecor
extends Node3D
## Pacific Fury, « La côte sauvage » : tout ce qui entoure l'aire de jeu.
## - Baie : relief jusqu'à 2 km (dunes, falaise de l'est, cap de l'ouest-sud-ouest), rochers, arche, camp, postes,
##   mirador, cabanes, barrières, bouées, oyats ; un seul fichier de maillages (assets/arenas/cote_decor_data.gd,
##   tools/gen_cote_decor.py, format CTD1), blocs choisis selon le niveau graphique, modèles répétés en MultiMesh.
## - Océan : une nappe (shaders/cote_mer.gdshader), sans simulation ni collision ; l'écume suit le vrai bord de l'eau
##   grâce à la carte des hauteurs de l'aire, que le sol lit aussi pour son sable mouillé.
## Mêmes données et mêmes réglages que coteDecor dans docs/index.html.

var decor: ArenaDecor
var arena: Arena
var _mat: ShaderMaterial               # pièces à une face
var _mat_ds: ShaderMaterial            # toiles et oyats : deux faces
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
	_mat = ShaderMaterial.new()
	_mat.shader = preload("res://shaders/cote_decor.gdshader")
	_mat_ds = ShaderMaterial.new()
	_mat_ds.shader = preload("res://shaders/cote_decor_ds.gdshader")
	for m: ShaderMaterial in [_mat, _mat_ds]:
		m.set_shader_parameter("pub", pub)
		m.set_shader_parameter("hq", Quality.level() >= 1)
		m.set_shader_parameter("hq2", Quality.hq())
		if Quality.level() >= 1 and not Quality._phone():      # téléphones : roche calculée, aucune image de plus
			m.set_shader_parameter("scan", true)
			m.set_shader_parameter("roche", load("res://assets/textures/falaise1k.webp"))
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


## Tsunami (s : Tsunami.state) : l'océan et le sol (film d'eau sur le sable) reçoivent les niveaux devant et derrière le
## front, sa position, le bourrelet de la nappe et l'écume ; la grande vague avance avec lui (CoteVague).
func set_tsunami(s: PackedFloat32Array) -> void:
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
		var mat := _mat_ds if flags & 1 else _mat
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
			# À l'ouest, la baie s'incurve vers le cap : la nappe suit le rivage (shore_z de inc/cote_mer.gdshaderinc).
			var sh := -0.00042 * pow(clampf(xs[i] + 150.0, -1000.0, 0.0), 2.0) * (1.0 - smoothstep(300.0, 2500.0, -zs[j]))
			v[j * nx + i] = Vector3(xs[i], 0.0, zs[j] + sh)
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
	for j in nz:
		var z := zs[j]
		for i in nx:
			var x := xs[i]
			var k := j * nx + i
			fl[k].x = -0.5
			pos[k] = Vector3(x, -2.0, z - 0.00042 * pow(clampf(x + 150.0, -1000.0, 0.0), 2.0) * (1.0 - smoothstep(300.0, 2500.0, -z)))
			if absf(x) > 124.0 or z < -80.0:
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
					uv2.append(Tsunami.flow(pos[k].x, pos[k].z) if fl[k].x > -0.5 else Vector2(0.0, 1.0))
			idx.append_array([id[a], id[a + nx], id[a + 1], id[a + 1], id[a + nx], id[a + nx + 1]])
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_TEX_UV] = uv
	arr[Mesh.ARRAY_TEX_UV2] = uv2
	arr[Mesh.ARRAY_INDEX] = idx
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	mesh.custom_aabb = AABB(Vector3(-4200.0, -3.0, -4200.0), Vector3(8400.0, 12.0, 4290.0))
	return mesh


func _build_sea() -> void:
	var xs := PackedFloat32Array([-4200.0, -2400.0, -1400.0, -900.0, -620.0, -440.0, -320.0, -240.0, -190.0, -150.0])
	var x := -124.0
	while x <= 124.01:
		xs.append(x)
		x += 4.0
	for e: float in [150.0, 190.0, 240.0, 320.0, 440.0, 620.0, 900.0, 1400.0, 2400.0, 4200.0]:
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
	var xw := xs.slice(0, 10)
	x = -124.0
	while x <= 124.01:
		xw.append(x)
		x += 2.0
	xw.append_array(xs.slice(xs.size() - 10))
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
