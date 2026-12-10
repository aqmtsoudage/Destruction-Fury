class_name ParticlePool
extends MultiMeshInstance3D
## Réserve de particules dessinées en une seule fois (MultiMesh de carrés tournés vers la caméra).
## Port de la classe PS du jeu web : emit(position, vitesse, durée, taille, croissance, couleur, gravité).
## Le mouvement du jeu web est analytique (amortissement, gravité, arrêt au sol) : il est calculé
## par la carte graphique (shaders/fx_particle.gdshaderinc). Le processeur n'écrit une particule
## qu'une fois, à son émission ; à chaque image il n'envoie la réserve que si elle a changé.

const STRIDE := 20   # par instance : transformation (12) + couleur (4) + données (4)

var n := 0
var drag := 0.5
var arena: Arena
## Horloge des particules (s), avancée par update().
var now := 0.0

var _i := 0
var _used := 0            # instances déjà écrites (les suivantes sont vides)
var _dirty := false
var _t_end := -1.0        # date de mort de la dernière particule
var _buf := PackedFloat32Array()
var _mat: ShaderMaterial


func _init(count: int, shader: Shader, p_drag: float, tex: Texture2D = null) -> void:
	n = count
	drag = p_drag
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
	_mat = ShaderMaterial.new()
	_mat.shader = shader
	_mat.set_shader_parameter("drag", drag)
	if tex:
		_mat.set_shader_parameter("fx_tex", tex)
	material_override = _mat
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	custom_aabb = mm.custom_aabb


## Lance une particule. gravity > 0 : retombe et s'arrête au sol ; < 0 : monte et ralentit.
func emit(pos: Vector3, vel: Vector3, life: float, size: float, grow: float, col: Color, gravity: float) -> void:
	if Quality.particles < 1.0 and randf() > Quality.particles:
		return                     # réglage Particules (étape 7)
	var i := _i
	_i = (i + 1) % n
	var o := i * STRIDE
	_buf[o] = pos.x
	_buf[o + 1] = pos.y
	_buf[o + 2] = pos.z
	_buf[o + 3] = now
	_buf[o + 4] = vel.x
	_buf[o + 5] = vel.y
	_buf[o + 6] = vel.z
	_buf[o + 7] = life
	_buf[o + 8] = size
	_buf[o + 9] = grow
	_buf[o + 10] = gravity
	_buf[o + 11] = (arena.height_at(pos.x, pos.z) + 0.04) if (gravity > 0.0 and arena) else -1e6
	_buf[o + 12] = col.r
	_buf[o + 13] = col.g
	_buf[o + 14] = col.b
	_buf[o + 15] = col.a
	_buf[o + 16] = randf()
	if i >= _used:
		_used = i + 1
	_t_end = maxf(_t_end, now + life)
	_dirty = true


func update(dt: float) -> void:
	now += dt
	if _dirty:
		_dirty = false
		RenderingServer.multimesh_set_buffer(multimesh.get_rid(), _buf)
		multimesh.visible_instance_count = _used
	elif _used > 0 and now > _t_end:
		# Tout est mort : plus rien à dessiner jusqu'à la prochaine émission.
		multimesh.visible_instance_count = 0
		_used = 0
		_i = 0
	_mat.set_shader_parameter("now", now)


## Rendu de l'image (tonemap ACES ou non, exposition, blanc ACES) : les couleurs du jeu web
## sont converties pour s'afficher pareil (fx_web dans fx_particle.gdshaderinc).
func set_tone(aces: bool, expo: float, white: float) -> void:
	_mat.set_shader_parameter("tm_aces", aces)
	_mat.set_shader_parameter("tm_expo", expo)
	_mat.set_shader_parameter("tm_white", white)


func clear() -> void:
	_buf.fill(0.0)
	_used = 0
	_i = 0
	_t_end = -1.0
	_dirty = false
	multimesh.visible_instance_count = 0


## Nombre de particules encore en vie (approximatif : particules écrites et pas toutes mortes).
func live_count() -> int:
	return _used if now <= _t_end else 0
