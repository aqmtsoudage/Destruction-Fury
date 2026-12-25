class_name VolcanDecor
extends Node3D
## « Le réveil du volcan » : tout ce qui entoure l'aire de jeu.
## - Monde : relief jusqu'à 1,9 km, volcan, falaises d'orgues basaltiques, tunnel de lave, poste de contrôle, paddock,
##   glissières ; un seul fichier de maillages (assets/arenas/volcan_decor_data.gd, tools/gen_volcan_decor.py, format
##   VCD1), blocs choisis selon le niveau graphique, modèles répétés en MultiMesh.
## - Lave : rivière et chutes (shaders/volcan_lave.gdshader), coulées peintes sur le flanc du volcan (volcan_flow.webp).
## - Air : panache, nuages, fumerolles (volcan_fumee), gerbes, halos, éclairs (volcan_lueur), cendres (volcan_cendre).
## - Réveil : quatre phases tirées du seul temps de match (VolcanData.phase). Spectacle sans effet sur le jeu ;
##   seuls les effondrements en ont un (volcan_pits.gd).
## Tout est présent en Low ; le niveau graphique règle la finesse des maillages, le nombre de bouffées et de grains.
## Mêmes données et mêmes réglages que volcanDecor dans docs/index.html.

const ASH := [900, 1700, 2800, 4000]      # grains de cendre par niveau graphique
## Éclairs du panache : une série toutes les BOLT_T secondes une fois l'éruption lancée ; instant de chacun (s).
const BOLT_T := 31.0
const BOLTS := [4.0, 14.5, 23.0]

var decor: ArenaDecor
var arena: Arena
var force := -1.0                        # essais : instant du réveil figé (s), sinon négatif
var ph := Vector4(0.28, 0.0, 0.0, 0.22)   # état du réveil (VolcanData.phase), lu par Weather
var fl := Vector4.ZERO                    # éclairs (xyz) et scintillement de l'éruption (w)
var _t := 0.0
var _mats: Array[ShaderMaterial] = []     # tous reçoivent l'horloge et l'état du réveil
var _add: Array[ShaderMaterial] = []      # lumières ajoutées à l'image
var _top: Array[GeometryInstance3D] = []  # dessus du tunnel : caché quand la vue aérienne passe au-dessus
var _top_on := true
var _post := -1.0
var _beam: ShaderMaterial
var _compat := RenderingServer.get_current_rendering_method() == "gl_compatibility"
var _main: Main


func _init(p_decor: ArenaDecor) -> void:
	decor = p_decor
	arena = p_decor.arena
	name = "Decor du volcan"


func _ready() -> void:
	for m: Array in VolcanData.MASTS:
		decor.flood_points.append(Vector3(m[0], arena.height_at(m[0], m[1]) + float(m[2]), m[1]))
	_build()
	_build_ash()
	if arena.ground_mat:
		_mats.append(arena.ground_mat)
	var pv: Array[Vector4] = []
	for q: Array in VolcanData.PITS:
		pv.append(Vector4(q[0], q[1], q[2], q[4]))
	for m in _mats:
		m.set_shader_parameter("pits", pv)
	_step(0.0)


## Matériau d'un shader de l'arène, inscrit à l'horloge commune.
func _mat(path: String, add := false) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load(path)
	_mats.append(m)
	if add:
		_add.append(m)
	return m


func _process(dt: float) -> void:
	if dt > 0.0:
		_step(dt)


## Instant du réveil (s) : le temps du match, le même pour tous les joueurs d'une partie en ligne ; derrière le menu, un
## aller-retour lent entre le sommeil et l'éruption.
func clock() -> float:
	if force >= 0.0:
		return force
	if _main == null:
		_main = arena.get_parent() as Main
	if _main != null and _main.state == Main.State.MENU:
		return 92.0 - 70.0 * cos(_t * TAU / 210.0)
	return Car.sim_t


func _step(dt: float) -> void:
	_t += dt
	var c := clock()
	var menu := _main != null and _main.state == Main.State.MENU
	# Mouvements : même horloge que le réveil pendant un match, prolongée entre deux pas de physique.
	var tm := _t if menu or force >= 0.0 else c + Engine.get_physics_interpolation_fraction() / Engine.physics_ticks_per_second
	ph = VolcanData.phase(c)
	fl = flashes(tm, ph.y)
	var b := VolcanData.burst(c)
	fl.w = lerpf(fl.w, 0.86, 0.7 * b) + 0.5 * b      # gerbe continue : elle tremble moins qu'un cratère au repos
	# Effondrements (VolcanPits) : le même état que la collision du sol, prolongé entre deux pas de physique.
	var pt := arena.pits.clock() if arena.pits else -1.0
	var ps: Array[Vector4] = []
	for i in VolcanData.PITS.size():
		ps.append(VolcanData.pit_state(i, pt + (tm - c if pt >= 0.0 and force < 0.0 else 0.0)))
	for m in _mats:
		m.set_shader_parameter("pit_s", ps)
		m.set_shader_parameter("ph", ph)
		m.set_shader_parameter("t", tm)
		m.set_shader_parameter("fl", fl)
	if _compat:
		var post := 1.0 if get_viewport().scaling_3d_scale < 0.999 else 0.0
		if post != _post:
			_post = post
			for m in _add:
				m.set_shader_parameter("post", post)
	_hide_top()


## Éclairs discrets du panache et scintillement de l'éruption à l'instant t, pour une éruption de force e.
## Même calcul que voFl dans docs/index.html.
static func flashes(t: float, e: float) -> Vector4:
	var o := Vector4(0.0, 0.0, 0.0, 0.80 + 0.10 * sin(t * 2.3) + 0.06 * sin(t * 5.9 + 1.0) + 0.04 * sin(t * 11.3 + 2.0))
	var u := fposmod(t, BOLT_T)
	for i in 3:
		var a: float = u - float(BOLTS[i])
		if a >= 0.0 and a < 0.9:
			o[i] = maxf(exp(-a * 9.0), 0.7 * exp(-absf(a - 0.21) * 24.0)) * smoothstep(0.6, 0.9, e) * smoothstep(0.0, 0.03, a)
	return o


## Vue aérienne : la voûte, le massif et le poste de contrôle s'effacent quand la caméra passe au-dessus d'une voiture qui
## roule dans le tunnel.
func _hide_top() -> void:
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	var p := cam.global_position
	var q := p
	var cc := cam as CarCamera
	if cc and cc.target:
		q = cc.target.global_position
	var on := not (VolcanData.roof(q.x, q.z) < 100.0 and p.y > arena.height_at(p.x, p.z) + 11.0)
	if on != _top_on:
		_top_on = on
		for n in _top:
			n.visible = on


## Faisceaux des projecteurs (Weather) : plus discrets que ceux d'un stade, le ciel n'est pas encore noir.
func beam_mat() -> ShaderMaterial:
	if _beam == null:
		_beam = ShaderMaterial.new()
		_beam.shader = preload("res://shaders/flood_beam.gdshader")
		_beam.set_shader_parameter("intensity", 0.055)
		_beam.set_shader_parameter("post", 1.0 if not _compat else maxf(_post, 0.0))
		_add.append(_beam)
	return _beam


## Caméra dans le tunnel, 0 à 1 (Weather y baisse la lumière du ciel) : le dehors, vu par le portail, garde la sienne.
func set_eye(k: float) -> void:
	for m in _mats:
		m.set_shader_parameter("eye", k)


## Lampes du tunnel (Weather y place ses vraies lumières).
static func lamps() -> Array[Vector3]:
	var o: Array[Vector3] = []
	for l: Array in VolcanData.LAMPS:
		o.append(Vector3(l[0], l[1], l[2]))
	return o


## Texture du décor (assets/arenas/volcan_<n>.webp) avec ses niveaux réduits : l'import par défaut n'en fait pas, et la
## roche scintillerait au loin.
static func tex(n: String) -> Texture2D:
	var t: Texture2D = load("res://assets/arenas/volcan_%s.webp" % n)
	var im := t.get_image()
	if im == null or im.has_mipmaps() or im.is_compressed():
		return t
	im.generate_mipmaps()
	return ImageTexture.create_from_image(im)


# ---------------------------------------------------------------- maillages (format VCD1)

func _build() -> void:
	var data: Script = preload("res://assets/arenas/volcan_decor_data.gd")
	var b := Marshalls.base64_to_raw(data.B64)
	var ql := Quality.level()
	var mtex: Texture2D = tex("mat")
	var solid := _mat("res://shaders/volcan_decor.gdshader")
	var cloth := _mat("res://shaders/volcan_decor_ds.gdshader")
	for m: ShaderMaterial in [solid, cloth]:
		m.set_shader_parameter("pub", tex("pub"))
		m.set_shader_parameter("mat_tex", mtex)
		m.set_shader_parameter("flow", tex("flow"))
		m.set_shader_parameter("flow_map", Vector4(data.FLOW[0], data.FLOW[1], data.FLOW[2], data.FLOW[3]))
		m.set_shader_parameter("hq", ql >= 1)
	var lava := _mat("res://shaders/volcan_lave.gdshader")
	lava.set_shader_parameter("mat_tex", mtex)
	lava.set_shader_parameter("hq", ql >= 1)
	var smoke := _mat("res://shaders/volcan_fumee.gdshader")
	smoke.set_shader_parameter("puff", tex("puff"))
	var glow := _mat("res://shaders/volcan_lueur.gdshader", true)
	var parts: Array[PackedByteArray] = [PackedByteArray(), PackedByteArray()]
	var o := 6
	for ci in b.decode_u16(4):
		var type := b.decode_u8(o)
		var unit := 1.0 / float(1 << b.decode_u8(o + 1))
		var qmin := b.decode_u8(o + 2)
		var qmax := b.decode_u8(o + 3)
		var flags := b.decode_u8(o + 4)
		var nv := b.decode_u32(o + 8)
		var ni := b.decode_u32(o + 12)
		var nins := b.decode_u32(o + 16)
		var vo := o + 20
		var io := vo + nv * 16
		var so := io + ni * 2
		o = so + nins * (48 if type == 3 else 12)
		if ql < qmin or ql > qmax:
			continue
		if type == 3:
			parts[flags].append_array(b.slice(so, o))
			continue
		var arr := _arrays(b, type, unit, vo, nv, io, ni)
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
		var gi: GeometryInstance3D
		if type == 1:
			gi = _repeat(b, mesh, so, nins, ql)
			if gi == null:
				continue
		else:
			var mi := MeshInstance3D.new()
			mi.mesh = mesh
			gi = mi
		gi.name = "Bloc%d" % ci
		gi.material_override = lava if type == 2 else cloth if flags & 1 else solid
		# Seule la voûte porte une ombre : sous elle, la lueur du couchant n'atteint pas les voitures.
		gi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED if type == 0 and flags == 2 and nv < 6000 else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(gi)
		if flags & 2:
			_top.append(gi)
	_particles(parts[0], smoke, "Fumees", 1)
	_particles(parts[1], glow, "Lueurs", 2)


func _arrays(b: PackedByteArray, type: int, unit: float, vo: int, nv: int, io: int, ni: int) -> Array:
	var v := PackedVector3Array()
	var uv := PackedVector2Array()
	var uv2 := PackedVector2Array()
	v.resize(nv)
	uv.resize(nv)
	uv2.resize(nv)
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	if type == 2:
		for i in nv:
			var q := vo + i * 16
			v[i] = Vector3(b.decode_s16(q), b.decode_s16(q + 2), b.decode_s16(q + 4)) * unit
			uv[i] = Vector2(b.decode_s16(q + 6) / 16.0, b.decode_s16(q + 8) / 16384.0)
			uv2[i] = Vector2(b.decode_u8(q + 10), b.decode_u8(q + 11)) / 255.0
	else:
		var nn := PackedVector3Array()
		var c := PackedColorArray()
		nn.resize(nv)
		c.resize(nv)
		for i in nv:
			var q := vo + i * 16
			v[i] = Vector3(b.decode_s16(q), b.decode_s16(q + 2), b.decode_s16(q + 4)) * unit
			nn[i] = Vector3(b.decode_s8(q + 6), b.decode_s8(q + 7), b.decode_s8(q + 8)) / 127.0
			uv[i] = Vector2(b.decode_u8(q + 9) / 255.0, b.decode_u8(q + 13))
			uv2[i] = Vector2(b.decode_u8(q + 15) / 255.0, 0.0)
			c[i] = Color8(b.decode_u8(q + 10), b.decode_u8(q + 11), b.decode_u8(q + 12), b.decode_u8(q + 14))
		arr[Mesh.ARRAY_NORMAL] = nn
		arr[Mesh.ARRAY_COLOR] = c
	var idx := PackedInt32Array()
	idx.resize(ni)
	for i in range(0, ni, 3):              # Godot : faces dans le sens horaire
		idx[i] = b.decode_u16(io + i * 2)
		idx[i + 1] = b.decode_u16(io + i * 2 + 4)
		idx[i + 2] = b.decode_u16(io + i * 2 + 2)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_TEX_UV] = uv
	arr[Mesh.ARRAY_TEX_UV2] = uv2
	arr[Mesh.ARRAY_INDEX] = idx
	return arr


## Modèle répété : seules les instances du niveau graphique sont gardées.
func _repeat(b: PackedByteArray, mesh: ArrayMesh, so: int, nins: int, ql: int) -> MultiMeshInstance3D:
	var xf: Array[Transform3D] = []
	var tint := PackedFloat32Array()
	for i in nins:
		var q := so + i * 12
		if b.decode_u8(q + 10) > ql:
			continue
		var sxz := b.decode_u8(q + 7) / 32.0
		var bs := Basis(Vector3.UP, b.decode_u8(q + 6) / 256.0 * TAU).scaled_local(Vector3(sxz, b.decode_u8(q + 8) / 32.0, sxz))
		xf.append(Transform3D(bs, Vector3(b.decode_s16(q), b.decode_s16(q + 2), b.decode_s16(q + 4)) / 32.0))
		tint.append(b.decode_u8(q + 9) / 255.0)
	if xf.is_empty():
		return null
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = mesh
	mm.instance_count = xf.size()
	for i in xf.size():
		mm.set_instance_transform(i, xf[i])
		mm.set_instance_color(i, Color(tint[i], tint[i], tint[i]))
	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = mm
	return mmi


## Particules du décor : quatre sommets par bouffée ou par lueur, tout le mouvement est dans le shader.
func _particles(raw: PackedByteArray, mat: ShaderMaterial, n: String, prio: int) -> void:
	var f := raw.to_float32_array()
	var cnt := f.size() / 12
	var v := PackedVector3Array()
	var uv := PackedVector2Array()
	var uv2 := PackedVector2Array()
	var c0 := PackedFloat32Array()
	var c1 := PackedFloat32Array()
	var idx := PackedInt32Array()
	for i in cnt:
		var k := i * 12
		for q: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]:
			v.append(Vector3(f[k], f[k + 1], f[k + 2]))
			uv.append(q)
			uv2.append(Vector2(f[k + 3], 0.0))
			c0.append_array([f[k + 4], f[k + 5], f[k + 6], f[k + 7]])
			c1.append_array([f[k + 8], f[k + 9], f[k + 10], f[k + 11]])
		idx.append_array([i * 4, i * 4 + 2, i * 4 + 1, i * 4, i * 4 + 3, i * 4 + 2])
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_TEX_UV] = uv
	arr[Mesh.ARRAY_TEX_UV2] = uv2
	arr[Mesh.ARRAY_CUSTOM0] = c0
	arr[Mesh.ARRAY_CUSTOM1] = c1
	arr[Mesh.ARRAY_INDEX] = idx
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr, [], {},
		(Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT) | (Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT))
	_sprites(mesh, mat, n, prio)


func _sprites(mesh: ArrayMesh, mat: ShaderMaterial, n: String, prio: int) -> void:
	mat.render_priority = prio
	var mi := MeshInstance3D.new()
	mi.name = n
	mi.mesh = mesh
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.custom_aabb = AABB(Vector3(-5000.0, -5000.0, -5000.0), Vector3(10000.0, 10000.0, 10000.0))
	add_child(mi)


func _build_ash() -> void:
	var r := RandomNumberGenerator.new()
	r.seed = 20261224
	var v := PackedVector3Array()
	var uv := PackedVector2Array()
	var uv2 := PackedVector2Array()
	var idx := PackedInt32Array()
	for i: int in ASH[Quality.level()]:
		var o := Vector3(r.randf(), r.randf(), r.randf())
		var s := Vector2(r.randf_range(0.008, 0.022), r.randf())
		for q: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]:
			v.append(o)
			uv.append(q)
			uv2.append(s)
		idx.append_array([i * 4, i * 4 + 2, i * 4 + 1, i * 4, i * 4 + 3, i * 4 + 2])
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_TEX_UV] = uv
	arr[Mesh.ARRAY_TEX_UV2] = uv2
	arr[Mesh.ARRAY_INDEX] = idx
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	_sprites(mesh, _mat("res://shaders/volcan_cendre.gdshader", true), "Cendres", 3)
