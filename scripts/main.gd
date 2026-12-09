extends Node3D
## Étape 1 du portage : le Stade, une voiture pilotable, la physique et la caméra.
## Toute la scène est construite ici par le code (scenes/main.tscn ne contient que ce nœud).

const START_CAR := "rc"     # Fusée ; essayer "x4", "ht", "tr"... (voir scripts/data/vehicle_types.gd)

var arena: Arena
var car: Car
var cam: CarCamera
var hud: Label
var pause_label: Label
var touch: TouchControls


func _ready() -> void:
	_build_environment()
	arena = Arena.new()
	arena.name = "Stade"
	add_child(arena)

	car = Car.new()
	car.setup(START_CAR, arena, Color(0.5, 0.03, 0.02))
	add_child(car)
	var start := Vector3(0.0, 0.0, -12.0)
	start.y = arena.height_at(start.x, start.z) + 0.15
	car.global_position = start
	car.reset_physics_interpolation()

	cam = CarCamera.new()
	cam.target = car
	cam.arena = arena
	add_child(cam)
	cam.make_current()

	_build_ui()


func _build_environment() -> void:
	var env := Environment.new()
	var sky_mat := PanoramaSkyMaterial.new()
	sky_mat.panorama = preload("res://assets/textures/sky_day.jpg")
	var sky := Sky.new()
	sky.sky_material = sky_mat
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 1.08
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_DEPTH
	env.fog_light_color = Color("4a3426")
	env.fog_depth_begin = 150.0
	env.fog_depth_end = 430.0
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)

	var sun := DirectionalLight3D.new()
	sun.name = "Soleil"
	add_child(sun)
	# Même direction de soleil que le jeu web.
	sun.look_at_from_position(Vector3.ZERO, -Vector3(-0.53, 0.73, -0.36).normalized(), Vector3.UP)
	sun.light_energy = 1.25
	sun.light_color = Color(1.0, 0.95, 0.86)
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 90.0


func _build_ui() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	hud = Label.new()
	hud.position = Vector2(16, 12)
	hud.add_theme_font_size_override("font_size", 20)
	hud.add_theme_color_override("font_outline_color", Color.BLACK)
	hud.add_theme_constant_override("outline_size", 6)
	layer.add_child(hud)

	pause_label = Label.new()
	pause_label.text = "PAUSE"
	pause_label.set_anchors_preset(Control.PRESET_FULL_RECT)
	pause_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	pause_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	pause_label.add_theme_font_size_override("font_size", 64)
	pause_label.add_theme_color_override("font_outline_color", Color.BLACK)
	pause_label.add_theme_constant_override("outline_size", 10)
	pause_label.visible = false
	layer.add_child(pause_label)

	touch = TouchControls.new()
	layer.add_child(touch)
	touch.camera_pressed.connect(cam.next_mode)
	touch.pause_pressed.connect(_toggle_pause)
	layer.process_mode = Node.PROCESS_MODE_ALWAYS   # l'interface reste active pendant la pause


func _toggle_pause() -> void:
	get_tree().paused = not get_tree().paused
	pause_label.visible = get_tree().paused


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("reset_car"):
		car.reset_upright()


func _physics_process(_dt: float) -> void:
	car.in_steer = Controls.steer()
	car.in_thr = Controls.throttle()
	car.in_brk = Controls.brake()
	car.in_hb = Controls.handbrake()


func _process(_dt: float) -> void:
	var g := "R" if car.gear < 0 else str(car.gear)
	hud.text = "%d km/h   rapport %s   %d tr/min\nvue : %s   %d i/s" % [
		roundi(absf(car.speed) * 3.6), g, roundi(car.rpm), CarCamera.NAMES[cam.mode], Engine.get_frames_per_second()]
