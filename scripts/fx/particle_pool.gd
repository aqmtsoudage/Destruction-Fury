class_name ParticlePool
extends MultiMeshInstance3D
## Réserve de particules calculées par le processeur et dessinées en une seule fois
## (MultiMesh de carrés tournés vers la caméra). Port de la classe PS du jeu web :
## emit(position, vitesse, durée, taille, croissance, couleur, gravité).
## Seules les particules vivantes sont envoyées à la carte graphique.

const STRIDE := 20   # par instance : transformation (12) + couleur (4) + données (4)

var n := 0
var drag := 0.5
var arena: Arena

var _i := 0
var _live := false
var _p := PackedVector3Array()
var _v := PackedVector3Array()
var _l := PackedFloat32Array()     # vie restante
var _ml := PackedFloat32Array()    # durée de vie
var _s0 := PackedFloat32Array()    # taille de départ
var _gr := PackedFloat32Array()    # croissance sur la vie
var _gv := PackedFloat32Array()    # gravité (négative = monte)
var _a0 := PackedFloat32Array()    # opacité
var _sd := PackedFloat32Array()    # graine (variante dans l'atlas)
var _c := PackedColorArray()
var _buf := PackedFloat32Array()


func _init(count: int, shader: Shader, p_drag: float, tex: Texture2D = null) -> void:
	n = count
	drag = p_drag
	# (les tableaux « Packed » se copient à l'affectation : on les dimensionne un par un)
	_p.resize(n)
	_v.resize(n)
	_l.resize(n)
	_ml.resize(n)
	_s0.resize(n)
	_gr.resize(n)
	_gv.resize(n)
	_a0.resize(n)
	_sd.resize(n)
	_c.resize(n)
	_buf.resize(n * STRIDE)
	var q := QuadMesh.new()
	q.size = Vector2.ONE
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.use_custom_data = true
	mm.mesh = q
	mm.instance_count = n
	mm.visible_instance_count = 0
	mm.custom_aabb = AABB(Vector3(-400.0, -50.0, -400.0), Vector3(800.0, 300.0, 800.0))
	multimesh = mm
	var mat := ShaderMaterial.new()
	mat.shader = shader
	if tex:
		mat.set_shader_parameter("fx_tex", tex)
	material_override = mat
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	custom_aabb = mm.custom_aabb


## Lance une particule. gravity > 0 : retombe et s'arrête au sol ; < 0 : monte et ralentit.
func emit(pos: Vector3, vel: Vector3, life: float, size: float, grow: float, col: Color, gravity: float) -> void:
	if Quality.particles < 1.0 and randf() > Quality.particles:
		return                     # réglage Particules (étape 7)
	var i := _i
	_i = (i + 1) % n
	_p[i] = pos
	_v[i] = vel
	_l[i] = life
	_ml[i] = life
	_s0[i] = size
	_gr[i] = grow
	_gv[i] = gravity
	_a0[i] = col.a
	_c[i] = col
	_sd[i] = randf()
	_live = true


func update(dt: float) -> void:
	if not _live:
		return
	var dr := exp(-drag * dt)
	var k := 0
	for i in n:
		var li := _l[i]
		if li <= 0.0:
			continue
		li -= dt
		_l[i] = li
		if li <= 0.0:
			continue
		var t := 1.0 - li / _ml[i]
		var g := _gv[i]
		var vv := _v[i]
		vv.y -= g * dt
		vv.x *= dr
		vv.z *= dr
		if g < 0.0:
			vv.y *= dr
		var pp := _p[i] + vv * dt
		if g > 0.0 and arena:
			var gy := arena.height_at(pp.x, pp.z) + 0.04
			if pp.y < gy:
				pp.y = gy
				vv = Vector3.ZERO
		_p[i] = pp
		_v[i] = vv
		var sz := maxf(0.0, _s0[i] + _gr[i] * t)
		var o := k * STRIDE
		_buf[o] = 1.0
		_buf[o + 1] = 0.0
		_buf[o + 2] = 0.0
		_buf[o + 3] = pp.x
		_buf[o + 4] = 0.0
		_buf[o + 5] = 1.0
		_buf[o + 6] = 0.0
		_buf[o + 7] = pp.y
		_buf[o + 8] = 0.0
		_buf[o + 9] = 0.0
		_buf[o + 10] = 1.0
		_buf[o + 11] = pp.z
		var c := _c[i]
		_buf[o + 12] = c.r
		_buf[o + 13] = c.g
		_buf[o + 14] = c.b
		_buf[o + 15] = _a0[i] * minf(1.0, t * 12.0) * (1.0 - t * t)
		_buf[o + 16] = _sd[i]
		_buf[o + 17] = t
		_buf[o + 18] = sz
		_buf[o + 19] = 0.0
		k += 1
	multimesh.buffer = _buf
	multimesh.visible_instance_count = k
	if k == 0:
		_live = false


func clear() -> void:
	_l.fill(0.0)
	multimesh.visible_instance_count = 0
	_live = false


func live_count() -> int:
	return multimesh.visible_instance_count
