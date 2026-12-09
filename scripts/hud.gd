extends CanvasLayer
## Affichage à l'écran : images par seconde (pour juger la fluidité sur l'A34),
## vitesse, rapport engagé, et commandes tactiles.
## Tactile : moitié gauche = glisser pour braquer ; à droite = GAZ, FREIN, FREIN À MAIN.

const Car := preload("res://scripts/car.gd")
const STEER_RANGE := 110.0  # pixels de glissement pour braquer à fond

@export var car_path: NodePath
@export var camera_path: NodePath

var _car: Car
var _cam = null  # caméra (scripts/chase_camera.gd)
var _info: Label
var _pause_label: Label
var _pad: Control
var _touch_ui := false

# Doigt qui braque : index et position de départ.
var _steer_finger := -1
var _steer_origin := Vector2.ZERO
# Doigts posés sur chaque bouton.
var _fingers := {}


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_car = get_node(car_path)
	_cam = get_node(camera_path)
	_touch_ui = DisplayServer.is_touchscreen_available()

	_info = Label.new()
	_info.position = Vector2(16, 12)
	_info.add_theme_font_size_override("font_size", 22)
	_info.add_theme_color_override("font_outline_color", Color.BLACK)
	_info.add_theme_constant_override("outline_size", 6)
	add_child(_info)

	_pause_label = Label.new()
	_pause_label.text = "PAUSE"
	_pause_label.add_theme_font_size_override("font_size", 64)
	_pause_label.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	_pause_label.visible = false
	add_child(_pause_label)

	_pad = Control.new()
	_pad.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_pad.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_pad.draw.connect(_draw_pad)
	add_child(_pad)


func _process(_delta: float) -> void:
	_info.text = "%d img/s   %d km/h   %s" % [
		Engine.get_frames_per_second(),
		absi(roundi(_car.speed_kmh)),
		"R" if _car.gear < 0 else str(_car.gear)]
	if _touch_ui:
		_pad.queue_redraw()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("pause"):
		_toggle_pause()


func _toggle_pause() -> void:
	get_tree().paused = not get_tree().paused
	_pause_label.visible = get_tree().paused


# ---------- commandes tactiles ----------

## Zones des boutons, recalculées selon la taille de l'écran.
func _buttons() -> Dictionary:
	var s := _pad.size
	var r := minf(s.x, s.y) * 0.11
	return {
		"gaz": Rect2(s.x - r * 2.4, s.y - r * 2.6, r * 2.1, r * 2.3),
		"frein": Rect2(s.x - r * 4.8, s.y - r * 2.0, r * 2.1, r * 1.7),
		"main": Rect2(s.x - r * 4.8, s.y - r * 4.0, r * 2.1, r * 1.5),
		"cam": Rect2(s.x - r * 2.4, r * 0.4, r * 2.0, r * 1.0),
		"pause": Rect2(s.x - r * 4.8, r * 0.4, r * 2.0, r * 1.0),
	}


func _input(event: InputEvent) -> void:
	if not _touch_ui:
		return
	if event is InputEventScreenTouch:
		var t := event as InputEventScreenTouch
		if t.pressed:
			var hit := ""
			var btns := _buttons()
			for k in btns:
				if (btns[k] as Rect2).has_point(t.position):
					hit = k
			if hit == "cam":
				_cam.cycle()
			elif hit == "pause":
				_toggle_pause()
			elif hit != "":
				_fingers[t.index] = hit
			elif t.position.x < _pad.size.x * 0.5 and _steer_finger < 0:
				_steer_finger = t.index
				_steer_origin = t.position
		else:
			_fingers.erase(t.index)
			if t.index == _steer_finger:
				_steer_finger = -1
				Controls.touch_steer = 0.0
		_update_buttons()
	elif event is InputEventScreenDrag:
		var d := event as InputEventScreenDrag
		if d.index == _steer_finger:
			Controls.touch_steer = clampf((d.position.x - _steer_origin.x) / STEER_RANGE, -1.0, 1.0)


func _update_buttons() -> void:
	var held: Array = _fingers.values()
	Controls.touch_throttle = "gaz" in held
	Controls.touch_brake = "frein" in held
	Controls.touch_handbrake = "main" in held


func _draw_pad() -> void:
	if not _touch_ui:
		return
	var labels := {"gaz": "GAZ", "frein": "FREIN", "main": "FREIN\nÀ MAIN", "cam": "CAM", "pause": "PAUSE"}
	var held: Array = _fingers.values()
	var font := ThemeDB.fallback_font
	var btns := _buttons()
	for k in btns:
		var r: Rect2 = btns[k]
		var col := Color(1, 1, 1, 0.35 if k in held else 0.15)
		_pad.draw_rect(r, col)
		_pad.draw_rect(r, Color(1, 1, 1, 0.6), false, 2.0)
		var lines: PackedStringArray = labels[k].split("\n")
		for i in lines.size():
			var y := r.position.y + r.size.y * 0.5 + (i - (lines.size() - 1) * 0.5) * 24.0 + 8.0
			_pad.draw_string(font, Vector2(r.position.x, y), lines[i], HORIZONTAL_ALIGNMENT_CENTER, r.size.x, 22)
	if _steer_finger >= 0:
		_pad.draw_circle(_steer_origin, 10.0, Color(1, 1, 1, 0.5))
		_pad.draw_circle(_steer_origin + Vector2(Controls.touch_steer * STEER_RANGE, 0), 26.0, Color(1, 1, 1, 0.3))
