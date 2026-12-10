class_name Weather
extends Node3D
## Jour / nuit et météo (étape 7), repris de setTod / wxStart / wxUpd du jeu web.
## - Nuit : ciel étoilé, soleil remplacé par une lumière froide plus faible, brouillard sombre,
##   phare de la voiture suivie, projecteurs du stade (Éclairages « Tous »).
## - Météo : soleil, couvert, pluie, orage, brouillard. En « Auto », elle change toute seule
##   pendant le match. La pluie mouille le sol (flaques, ronds de gouttes) et fait glisser :
##   l'adhérence baisse de 10 % sur la terre et de 22 % sur le goudron mouillé (Car._surf).
## Le Dôme est couvert : jamais de pluie dedans.

signal message(text: String)

const KINDS := {
	"clear": {"c": 0.22, "r": 0.0, "f": 0.0},
	"cloudy": {"c": 0.62, "r": 0.0, "f": 0.12},
	"rain": {"c": 0.82, "r": 0.62, "f": 0.28},
	"storm": {"c": 1.0, "r": 1.0, "f": 0.38},
	"fog": {"c": 0.45, "r": 0.0, "f": 1.0},
}
const NEXT := {"clear": ["cloudy", "fog"], "cloudy": ["clear", "rain"], "rain": ["cloudy", "storm"], "storm": ["rain"], "fog": ["clear", "cloudy"]}
const MSG := {"clear": "Éclaircie !", "cloudy": "Le ciel se couvre", "rain": "La pluie arrive : ça glisse !", "storm": "Orage sur l'arène !", "fog": "Le brouillard tombe"}
## Choix du menu : [clé, texte].
const CHOICES := [["auto", "Auto"], ["clear", "Soleil"], ["cloudy", "Couvert"], ["rain", "Pluie"], ["storm", "Orage"], ["fog", "Brouillard"]]
const RAIN_DROPS := 2400

## Lus par les voitures et les effets.
static var night := false
## Multijoueur (étape 8) : météo et heure imposées par l'hôte : {"wx": type, "night": bool}.
static var force := {}
static var wet := 0.0

var arena: Arena
var env: Environment
var sun: DirectionalLight3D
var sky_mat: PanoramaSkyMaterial
var kind := "clear"
var c := 0.0                 # nuages (0 à 1)
var r := 0.0                 # pluie
var f := 0.0                 # brouillard
var flash := 0.0
var running := false         # false dans les menus : la météo ne change pas
var _next := 1e9
var _fixed := false
var _base := {}
var _rain_mi: MeshInstance3D
var _rain_mat: ShaderMaterial
var _rain_t := 0.0
var _floods: Array[SpotLight3D] = []
var _heads: Array[SpotLight3D] = []
var _fog_wx := Color("6f7478")


func _init(p_arena: Arena, p_env: Environment, p_sun: DirectionalLight3D, p_sky: PanoramaSkyMaterial) -> void:
	name = "Meteo"
	arena = p_arena
	env = p_env
	sun = p_sun
	sky_mat = p_sky
	night = bool(force["night"]) if force.has("night") else bool(SaveGame.pref("night"))
	wet = 0.0


func _ready() -> void:
	_apply_time_of_day()
	_build_rain()
	_build_lights()
	start()


func _dome() -> bool:
	return arena.kind == Arena.DOME


# ---------------------------------------------------------------- jour / nuit (setTod)

func _apply_time_of_day() -> void:
	var dome := _dome()
	var xl := arena.kind == Arena.STADE_XL
	if night:
		sky_mat.panorama = preload("res://assets/textures/sky_night.jpg")
		sun.light_color = Color("dfe8ff")
		sun.light_energy = 0.8
		var sd := Vector3(-20.0, 92.0, -13.0).normalized()
		sun.look_at_from_position(Vector3.ZERO, -sd, Vector3.UP)
		env.fog_light_color = Color("0a0c15")
		env.fog_depth_begin = 130.0 * (1.4 if xl else 1.0)
		env.fog_depth_end = 470.0 * (1.35 if xl else 1.0)
		# Le ciel de nuit est presque noir : lumière ambiante bleutée (HEMI du jeu web).
		env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
		env.ambient_light_color = Color("5d6c98")
		env.ambient_light_energy = 0.42
		env.tonemap_exposure = 1.1
	if dome:
		env.fog_light_color = Color("141210")
		if night:
			sun.light_color = Color("e6edff")
			sun.light_energy = 0.72
			env.ambient_light_energy = 0.31
	if arena.decor:
		arena.decor.set_night(night)
	_base = {"sun": sun.light_energy, "amb": env.ambient_light_energy, "f0": env.fog_depth_begin,
		"f1": env.fog_depth_end, "fc": env.fog_light_color, "sky": sky_mat.energy_multiplier}


## Projecteurs du stade (nuit, Éclairages « Tous ») et phares de la voiture suivie.
func _build_lights() -> void:
	var li := Quality.value("li")
	if night and li >= 2 and arena.decor and not _dome():
		for p: Vector3 in arena.decor.flood_points:
			var s := SpotLight3D.new()
			s.light_color = Color("fff0d8")
			s.light_energy = 6.0
			s.spot_range = 240.0 * arena.decor.AS
			s.spot_attenuation = 0.4
			s.spot_angle = 36.0
			s.spot_angle_attenuation = 0.75
			s.shadow_enabled = false
			add_child(s)
			s.look_at_from_position(p, Vector3(p.x * 0.3, 0.0, p.z * 0.3), Vector3.UP)
			_floods.append(s)
	if night:
		for i in (2 if li >= 2 else 1):
			var h := SpotLight3D.new()
			h.light_color = Color("fff0d4")
			h.light_energy = 6.0
			h.spot_range = 48.0 if i == 0 else 40.0
			h.spot_angle = 29.0
			h.spot_angle_attenuation = 1.1
			h.shadow_enabled = false
			h.visible = false
			add_child(h)
			_heads.append(h)


## Place les phares sur la voiture suivie par la caméra (appelé chaque image par main.gd).
func update_headlights(car: Car) -> void:
	for i in _heads.size():
		var h := _heads[i]
		h.visible = car != null and is_instance_valid(car) and car.alive
		if not h.visible:
			continue
		var t: Dictionary = VehicleTypes.TYPES[car.type_id]
		var xf := car.global_transform
		var side := 0.0 if _heads.size() == 1 else (-0.5 if i == 0 else 0.5) * float(t["W"])
		var p := xf * Vector3(side, float(t["ride"]) + float(t["H"]) * 0.6, float(t["L"]) * 0.5 + 0.1)
		var tgt := xf * Vector3(side, -1.5, float(t["L"]) * 0.5 + 14.0)
		h.look_at_from_position(p, tgt, Vector3.UP)


# ---------------------------------------------------------------- météo (wxStart / wxUpd)

func start() -> void:
	if _dome():
		kind = "clear"
		c = 0.0
		r = 0.0
		f = 0.0
		wet = 0.0
		_next = 1e9
		return
	var pr: String = str(force["wx"]) if force.has("wx") else SaveGame.pref("weather")
	_fixed = KINDS.has(pr)
	kind = pr if _fixed else (["clear", "clear", "cloudy", "rain", "storm", "fog"] as Array).pick_random()
	var t: Dictionary = KINDS[kind]
	c = t["c"]
	r = t["r"]
	f = t["f"]
	wet = 0.55 if r > 0.0 else 0.0
	_next = 1e9 if _fixed else randf_range(35.0, 70.0)


func icon_text() -> String:
	if night and kind == "clear":
		return "Nuit dégagée"
	return {"clear": "Soleil", "cloudy": "Couvert", "rain": "Pluie", "storm": "Orage", "fog": "Brouillard"}[kind]


func _process(dt: float) -> void:
	if dt <= 0.0:
		return
	if running and not _dome():
		_next -= dt
		if _next <= 0.0:
			kind = (NEXT[kind] as Array).pick_random()
			_next = randf_range(40.0, 80.0)
			message.emit(MSG[kind])
	var t: Dictionary = KINDS[kind]
	var k := 1.0 - exp(-dt * 0.12)
	c += (float(t["c"]) - c) * k
	r += (float(t["r"]) - r) * k
	f += (float(t["f"]) - f) * k
	wet = clampf(wet + (r * dt * 0.05 if r > 0.1 else -dt * 0.008), 0.0, 1.0)
	if kind == "storm" and r > 0.6 and randf() < dt * 0.13:
		flash = 1.0
		Sound.thunder()
	flash = maxf(0.0, flash - dt * (5.0 if flash > 0.5 else 2.2))
	var fl := flash if (flash > 0.15 and randf() < 0.7) else flash * 0.3

	# Lumière, ciel et brouillard (le Dôme garde sa lumière).
	if not _dome():
		sun.light_energy = float(_base["sun"]) * (1.0 - (0.35 if night else 0.58) * c)
		env.ambient_light_energy = float(_base["amb"]) * (1.0 - 0.25 * c) + fl * 1.6
		# Le ciel n'est retouché que s'il change vraiment : chaque retouche oblige Godot à
		# recalculer ses reflets (très coûteux sur une puce graphique intégrée).
		var se := float(_base["sky"]) * (1.0 - 0.45 * c) + fl * 0.8
		if absf(se - sky_mat.energy_multiplier) > (0.0 if fl > 0.05 else 0.03):
			sky_mat.energy_multiplier = se
		env.fog_depth_begin = float(_base["f0"]) * (1.0 - 0.75 * f)
		env.fog_depth_end = float(_base["f1"]) * (1.0 - 0.62 * f - 0.15 * r)
		var fc: Color = _base["fc"]
		env.fog_light_color = fc if night else fc.lerp(_fog_wx, maxf(c * 0.55, f * 0.8))
	if arena.ground_mat:
		arena.ground_mat.set_shader_parameter("wet", wet)
		arena.ground_mat.set_shader_parameter("rain", r if not _dome() else 0.0)
		_rain_t = fmod(_rain_t + dt, 64.0)
		arena.ground_mat.set_shader_parameter("rain_t", _rain_t)
	Sound.rain = r

	# Gouttes autour de la caméra et éclaboussures au sol.
	if _rain_mi:
		_rain_mi.visible = r > 0.02
		_rain_mat.set_shader_parameter("t", _rain_mat.get_shader_parameter("t") + dt)
		_rain_mat.set_shader_parameter("amount", r)
	var cam := get_viewport().get_camera_3d()
	if r > 0.02 and cam and Fx.inst:
		var n := r * 90.0 * dt
		var cp := cam.global_position
		while n > 0.0:
			if randf() < n:
				var a := randf() * TAU
				var rr := sqrt(randf()) * 22.0
				var x := cp.x + cos(a) * rr
				var z := cp.z + sin(a) * rr
				if arena.sdf(x, z) < 0.0 and not (arena.kind == Arena.SKATEPARK and (absf(x) > 56.0 or absf(z) > 25.0)):
					Fx.inst.spark.emit(Vector3(x, arena.height_at(x, z) + 0.05, z),
						Vector3(randf_range(-0.4, 0.4), randf_range(0.8, 1.6), randf_range(-0.4, 0.4)),
						randf_range(0.12, 0.22), randf_range(0.04, 0.07), 0.0, Color(0.8, 0.85, 0.95, 0.7), 9.8)
			n -= 1.0


## Traits de pluie : des segments qui tombent dans une boîte qui suit la caméra (RAIN du jeu web).
func _build_rain() -> void:
	if _dome():
		return
	var n := int(RAIN_DROPS * clampf(Quality.particles, 0.4, 1.0))
	var v := PackedVector3Array()
	var uv := PackedVector2Array()
	v.resize(n * 2)
	uv.resize(n * 2)
	for i in n:
		var s := Vector3(randf(), randf(), randf())
		for k in 2:
			v[i * 2 + k] = s
			uv[i * 2 + k] = Vector2(k, 0.0)
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_TEX_UV] = uv
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_LINES, arr)
	_rain_mat = ShaderMaterial.new()
	_rain_mat.shader = preload("res://shaders/rain.gdshader")
	_rain_mat.set_shader_parameter("t", 0.0)
	_rain_mat.set_shader_parameter("skate", arena.kind == Arena.SKATEPARK)
	_rain_mi = MeshInstance3D.new()
	_rain_mi.mesh = mesh
	_rain_mi.material_override = _rain_mat
	_rain_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_rain_mi.custom_aabb = AABB(Vector3(-5000, -5000, -5000), Vector3(10000, 10000, 10000))
	_rain_mi.visible = false
	add_child(_rain_mi)
