class_name Fx
extends Node3D
## Effets visuels partagés par toutes les voitures (étape 3) :
## - particules : feu, fumée, étincelles, feux d'artifice, boue et confettis (PSY du jeu web) ;
## - débris : pièces arrachées qui volent, rebondissent et restent au sol (addDebris / updDebris) ;
## - deux lumières orangées posées sur les feux les plus proches de la caméra (fireLights).
## Un seul nœud Fx par match, accessible par Fx.inst.

const MAX_DEBRIS := 130
const G := 9.81

static var inst: Fx

var arena: Arena
var fire: ParticlePool
var smoke: ParticlePool
var spark: ParticlePool
var fw: ParticlePool       # feux d'artifice et jets de flammes (additif)
var mud: ParticlePool      # boue, paille, éclats (texChunk)
var conf: ParticlePool     # confettis (texChunk, freinage fort)
## Voitures en feu, remplies chaque image par CarDamage : [{pos, power}].
var burning: Array[Dictionary] = []

var _debris: Array[Dictionary] = []
var _lights: Array[OmniLight3D] = []


func _init(p_arena: Arena) -> void:
	name = "Fx"
	arena = p_arena
	inst = self
	var tex: Texture2D = preload("res://assets/textures/fx.png")
	# Tailles du jeu web (PSY) ; HQ = réglage Matériaux High ou xHigh.
	var hq := Quality.hq()
	fire = ParticlePool.new(2200 if hq else 1400, preload("res://shaders/fx_fire.gdshader"), 1.2, tex)
	smoke = ParticlePool.new(1100 if hq else 700, preload("res://shaders/fx_smoke.gdshader"), 0.9, tex)
	spark = ParticlePool.new(360, preload("res://shaders/fx_spark.gdshader"), 0.4)
	fw = ParticlePool.new(2600, preload("res://shaders/fx_spark.gdshader"), 0.55)
	var chunk: Shader = preload("res://shaders/fx_chunk.gdshader")
	mud = ParticlePool.new(900, chunk, 0.25)
	conf = ParticlePool.new(1300, chunk, 1.6)
	for p in [smoke, mud, conf, fire, spark, fw]:
		(p as ParticlePool).arena = arena
		add_child(p)
	# La fumée (mélange) est dessinée avant le feu (additif).
	smoke.sorting_offset = -1.0
	mud.sorting_offset = -1.0
	conf.sorting_offset = -1.0
	for i in 2:
		var l := OmniLight3D.new()
		l.light_color = Color(1.0, 0.54, 0.16)
		l.omni_range = 16.0
		l.omni_attenuation = 2.0
		l.light_energy = 0.0
		l.shadow_enabled = false
		l.visible = false
		add_child(l)
		_lights.append(l)


func _exit_tree() -> void:
	if inst == self:
		inst = null


func _process(dt: float) -> void:
	fire.update(dt)
	smoke.update(dt)
	spark.update(dt)
	fw.update(dt)
	mud.update(dt)
	conf.update(dt)
	_update_debris(dt)
	_update_lights()
	burning.clear()


# ---------------------------------------------------------------- débris

## Détache un nœud de la voiture et le laisse tomber (r = rayon pour rebondir au sol).
func add_debris(node: Node3D, r: float, car_vel: Vector3, wheel := false) -> void:
	var xf := node.global_transform
	node.get_parent().remove_child(node)
	add_child(node)
	node.global_transform = xf
	for mi in node.find_children("*", "GeometryInstance3D", true, false):
		(mi as GeometryInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	if node is GeometryInstance3D:
		(node as GeometryInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	var vel := Vector3(car_vel.x * 0.7 + randf_range(-2.5, 2.5), randf_range(2.0, 4.5), car_vel.z * 0.7 + randf_range(-2.5, 2.5))
	var av := Vector3.ZERO if wheel else Vector3(randf_range(-7.0, 7.0), randf_range(-4.0, 4.0), randf_range(-7.0, 7.0))
	_debris.append({"o": node, "r": r, "v": vel, "av": av, "wheel": wheel, "rest": false})
	if _debris.size() > MAX_DEBRIS:
		var d: Dictionary = _debris.pop_front()
		(d["o"] as Node3D).queue_free()


func _update_debris(dt: float) -> void:
	for d in _debris:
		if d["rest"]:
			continue
		var o: Node3D = d["o"]
		var v: Vector3 = d["v"]
		var r: float = d["r"]
		v.y -= G * dt
		var p := o.global_position + v * dt
		var wheel: bool = d["wheel"]
		if wheel:
			# Roue qui roule : elle tourne autour de son axe (X local).
			o.rotate_object_local(Vector3.RIGHT, Vector2(v.x, v.z).length() / maxf(r, 0.05) * dt)
		else:
			var av: Vector3 = d["av"]
			o.rotate_object_local(Vector3.RIGHT, av.x * dt)
			o.rotate_object_local(Vector3.UP, av.y * dt)
			o.rotate_object_local(Vector3.BACK, av.z * dt)
		var gy := arena.height_at(p.x, p.z) + r
		if p.y < gy:
			p.y = gy
			v.y = -v.y * 0.3 if v.y < -1.5 else 0.0
			var fr := 0.99 if wheel else 0.8
			v.x *= fr
			v.z *= fr
			d["av"] = (d["av"] as Vector3) * 0.7
			if Vector2(v.x, v.z).length() < 0.3 and v.y == 0.0:
				d["rest"] = true
				if wheel:
					# Roue couchée à plat.
					var yaw := o.global_rotation.y
					o.global_basis = Basis(Vector3.UP, yaw) * Basis(Vector3.BACK, PI * 0.5)
					p.y = arena.height_at(p.x, p.z) + 0.2
		# Mur d'enceinte.
		var s := arena.sdf(p.x, p.z)
		if s > -0.5:
			var nn := arena.sdf_normal(p.x, p.z)
			p.x -= nn.x * (s + 0.5)
			p.z -= nn.y * (s + 0.5)
			var vn := v.x * nn.x + v.z * nn.y
			if vn > 0.0:
				v.x -= 1.5 * vn * nn.x
				v.z -= 1.5 * vn * nn.y
		d["v"] = v
		o.global_position = p


# ---------------------------------------------------------------- lumières des feux

func _update_lights() -> void:
	var cam := get_viewport().get_camera_3d()
	if burning.size() > 1 and cam:
		var cp := cam.global_position
		burning.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
			return cp.distance_squared_to(a["pos"]) < cp.distance_squared_to(b["pos"]))
	var t := Car.sim_t
	var on := Quality.value("li") >= 1          # réglage Éclairages : « Feux » ou « Tous »
	for i in _lights.size():
		var l := _lights[i]
		if i >= burning.size() or not on:
			l.visible = false
			continue
		var b: Dictionary = burning[i]
		l.visible = true
		l.global_position = b["pos"]
		l.light_energy = float(b["power"]) * (2.2 + 0.8 * sin(t * 23.0 + i) + 0.5 * sin(t * 37.0)) * (1.1 if Weather.night else 0.6)
