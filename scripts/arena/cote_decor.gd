class_name CoteDecor
extends Node3D
## Pacific Fury, « La côte sauvage » : tout ce qui entoure l'aire de jeu.
## - Côte : relief jusqu'à 2 km (plage et dunes qui filent droit, aucune falaise), arche, hôtel de plage et maisons jumelles
##   (tools/cote_village.py), ville et pinède (tools/cote_ville.py), base militaire (tools/cote_base.py), ganivelles, bouées,
##   un seul fichier de maillages (assets/arenas/cote_decor_data.gd, tools/gen_cote_decor.py, format CTD1), blocs choisis
##   selon le niveau graphique, modèles répétés en MultiMesh.
## - Roches, pins et bâtiments : banques communes, places de tools/poses/cote.json (CoteData). Oyats et herbes : semoir (Herbes).
## - Océan : une nappe (shaders/cote_mer.gdshader), sans simulation ni collision ; l'écume suit le vrai bord de l'eau
##   grâce à la carte des hauteurs de l'aire, que le sol lit aussi pour son sable mouillé.
## Mêmes données et mêmes réglages que coteDecor dans docs/index.html.

var decor: ArenaDecor
var arena: Arena
var _mat: ShaderMaterial               # pièces à une face
var _mat_ds: ShaderMaterial            # toiles : deux faces
var barrieres: Array[MultiMesh] = []    # zone militaire : tronçons de barrière, puis leurs panneaux (CoteZone les déplace)
var _sable: ShaderMaterial              # sable soufflé au ras du sol (High et au-delà)
var _sea: ShaderMaterial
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
	for m: ShaderMaterial in [_mat, _mat_ds]:
		m.set_shader_parameter("pub", pub)
		m.set_shader_parameter("ville", ville)
		if arena.sable_vif():                  # sable autour de l'arène : les images du sol de l'aire
			var ts := "512" if Quality.value("tx") == 1 else "1k"
			m.set_shader_parameter("grains", true)
			m.set_shader_parameter("leger", Quality._phone())
			m.set_shader_parameter("mottes_tex", Tribune.tex("sable_mottes%s.jpg" % ts))
			m.set_shader_parameter("grains_tex", Tribune.tex("sable_grains%s.jpg" % ts))
	_build_meshes()
	_build_sea()
	_roches_et_pins()
	_batiments()
	set_light(_sun_c, _light_c, _gust)


## Roches, pins de l'aire et de ses abords, forêt derrière la ville et jusqu'au camp. Teintes : les trois familles de roche ramenées au
## même grès beige, plus gris que le sable. Collision et obstacles : Arena._build_rocks. Mêmes réglages que le jeu web.
func _roches_et_pins() -> void:
	var dep := Vector3(0.40, 0.30, 0.18)
	var teintes := {"gres": Vector3(0.84, 1.0, 1.12), "claire": Vector3(1.3, 1.1, 0.8), "commune": Vector3(1.36, 1.14, 0.84)}
	for n: int in CoteData.ROCHES:
		var xf: Array[Transform3D] = []
		for q: Array in CoteData.ROCHES[n]:
			xf.append(Transform3D(Basis(Vector3.UP, q[3]).scaled(Vector3.ONE * float(q[4])), Vector3(q[0], q[1], q[2])))
		add_child(Roches.poser(n, xf, {"teinte": teintes[Roches.famille(n)], "depot": dep, "dq": 0.45, "pied": 0.75, "hum": 0.25}))
	var o := {"teinte": Vector3(1.0, 0.98, 0.92), "depot": dep, "pied": 0.8}
	add_child(Boisement.poser(1, CoteData.PINS, o))
	o["sol"] = CoteData.fond
	add_child(Boisement.poser(11, CoteData.FORET, o))


## Ville, front de mer, maisons derrière l'hôtel et cabanes : banque de bâtiments (CoteData.BATIMENTS), décor sans collision.
## Seules les cabanes, près de l'aire, portent une ombre ; les autres ont la leur peinte au sol. Mêmes réglages que le jeu web.
func _batiments() -> void:
	for b: Array in CoteData.BATIMENTS:
		var places: Array = []
		for q: Array in b[2]:
			var r := {"usure": q[7]}
			if q[5] >= 0:
				r["mur"] = CoteData.MURS[q[5]]
				r["volets"] = CoteData.VOLETS[q[6]]
			places.append([Transform3D(Basis(Vector3.UP, q[3]).scaled(Vector3.ONE * float(q[4])), Vector3(q[0], q[1], q[2])), r])
		var cab: bool = b[0] == "cabane"
		add_child(Batiments.poser(b[0], places, {"loin": b[1], "sobre": true, "ombre": cab, "depot": Vector3(0.55, 0.45, 0.3), "pied": 0.6 if cab else 0.35, "dq": 0.1 if cab else 0.0}))


## Matériaux qui affichent le ciel (Weather leur donne ses photos) : l'océan le reflète.
func sky_materials() -> Array[ShaderMaterial]:
	return [_sea] if _sea else []


## Lumière reçue par l'eau (Weather) : sun = couleur du soleil sur l'eau,
## light = éclairement de l'eau, gust = force du vent (toiles).
func set_light(sun: Color, light: Color, gust: float) -> void:
	_sun_c = sun
	_light_c = light
	_gust = gust
	if _sea:
		_sea.set_shader_parameter("sun_col", Vector3(sun.r, sun.g, sun.b))
		_sea.set_shader_parameter("light", Vector3(light.r, light.g, light.b))
	for m: ShaderMaterial in [_mat, _mat_ds]:
		if m:
			m.set_shader_parameter("gust", gust)
	if _sable:
		_sable.set_shader_parameter("lum", Vector3(sun.r, sun.g, sun.b) * 0.42 + Vector3(light.r, light.g, light.b) * 0.42)


## Brume (Weather), couleurs linéaires : au large, vers le soleil, et sa densité. Mer et décor la calculent au pixel.
func set_haze(far: Color, warm: Color, density: float) -> void:
	for m: ShaderMaterial in [_mat, _mat_ds, _sea]:
		if m:
			m.set_shader_parameter("brume_a", Vector3(far.r, far.g, far.b))
			m.set_shader_parameter("brume_b", Vector3(warm.r, warm.g, warm.b))
			m.set_shader_parameter("brume_n", density)


## Rivage et carte du fond (bloc 2 du fichier) : donnés à l'océan.
func _sea_params(mat: ShaderMaterial) -> void:
	mat.set_shader_parameter("sea_h", _floor)
	mat.set_shader_parameter("sea_map", _floor_map)
	mat.set_shader_parameter("sea_step", _floor_step)
	var s: Array = CoteData.SHORE
	mat.set_shader_parameter("shore_a", Vector4(s[0], s[1], s[2], s[3]))
	mat.set_shader_parameter("shore_b", Vector3(s[4], s[5], s[6]))
	var c: Array = CoteData.COVE
	mat.set_shader_parameter("anse_a", Vector4(c[0], c[1], c[3], c[4]))
	mat.set_shader_parameter("anse_r", float(c[2]))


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
		if flags & 16:
			barrieres.append(mm)
			mmi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
			if ql > 0:
				mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON


func _process(dt: float) -> void:
	CoteEau.t += dt
	for m: ShaderMaterial in [_sea, arena.ground_mat, _mat, _mat_ds]:
		if m:
			m.set_shader_parameter("mer_t", CoteEau.t)


# ---------------------------------------------------------------- océan

## Maillage de la nappe : une rangée de sommets par z, une colonne par x ; triangles rangés de la plage vers le large,
## et la nappe écrit la profondeur : ce qu'une vague cache n'est jamais calculé.
static func _sheet(xs: PackedFloat32Array, zs: PackedFloat32Array) -> ArrayMesh:
	var nx := xs.size()
	var nz := zs.size()
	var v := PackedVector3Array()
	v.resize(nx * nz)
	for j in nz:
		for i in nx:
			v[j * nx + i] = Vector3(xs[i], 0.0, zs[j])
	var idx := PackedInt32Array()
	for j in range(nz - 2, -1, -1):
		for i in nx - 1:
			var a := j * nx + i
			idx.append_array([a, a + 1, a + nx, a + 1, a + nx + 1, a + nx])      # sens horaire vu du dessus
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_INDEX] = idx
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	mesh.custom_aabb = AABB(Vector3(-4200.0, -2.0, -4200.0), Vector3(8400.0, 9.0, 4200.0))
	return mesh


func _build_sea() -> void:
	# Mailles de 1,5 m en travers du rivage, puis de 2 à 17 m jusqu'à 420 m (plus fines, elles tombent sous le pixel et coûtent
	# cher) : la houle s'y dresse (houle, dans le shader) ; au-delà,
	# elle n'est que peinte. Mêmes rangées que docs/index.html.
	var run := func(l: PackedFloat32Array, a: float, b: float, d: float) -> PackedFloat32Array:
		while a <= b + 0.01:
			l.append(a)
			a += d
		return l
	var xs := PackedFloat32Array([-4200.0, -2400.0, -1400.0, -900.0, -620.0, -460.0])
	xs = run.call(xs, -400.0, -220.0, 20.0)
	xs = run.call(xs, -200.0, 200.0, 5.0)
	xs = run.call(xs, 220.0, 400.0, 20.0)
	xs.append_array([460.0, 620.0, 900.0, 1400.0, 2400.0, 4200.0])
	var zs := PackedFloat32Array([-4200.0, -2500.0, -1500.0, -950.0, -700.0, -560.0])
	zs = run.call(zs, -480.0, -310.0, 17.0)
	zs = run.call(zs, -300.0, -128.0, 4.0)
	zs = run.call(zs, -125.0, -77.0, 2.0)
	zs = run.call(zs, -75.0, -15.0, 1.5)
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
	mi.mesh = _sheet(xs, zs)
	mi.material_override = _sea
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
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
