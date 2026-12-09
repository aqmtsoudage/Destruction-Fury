class_name TouchControls
extends Control
## Commandes tactiles (affichées seulement sur un écran tactile) :
## moitié gauche de l'écran : glisser à gauche / à droite pour braquer ;
## à droite : GAZ, FREIN (marche arrière à l'arrêt) et FREIN À MAIN ;
## en haut à droite : CAM (change de vue) et PAUSE.
## Plusieurs doigts à la fois sont gérés (braquer + accélérer).

signal camera_pressed
signal pause_pressed

const STEER_RANGE := 0.11   # glisser de 11 % de la largeur d'écran = braquage maximal

var _steer_finger := -1
var _steer_origin := 0.0
var _fingers := {}          # index du doigt -> nom du bouton
var _buttons := {}          # nom -> Panel


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	visible = DisplayServer.is_touchscreen_available()
	_add_button("gaz", "GAZ", Color(0.15, 0.6, 0.2, 0.45))
	_add_button("frein", "FREIN", Color(0.7, 0.15, 0.1, 0.45))
	_add_button("fam", "FREIN\nÀ MAIN", Color(0.8, 0.55, 0.1, 0.45))
	_add_button("cam", "CAM", Color(0.2, 0.2, 0.2, 0.5))
	_add_button("pause", "II", Color(0.2, 0.2, 0.2, 0.5))
	resized.connect(_layout)
	_layout()


func _add_button(id: String, text: String, col: Color) -> void:
	var p := Panel.new()
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var sb := StyleBoxFlat.new()
	sb.bg_color = col
	sb.set_corner_radius_all(18)
	sb.border_color = Color(1, 1, 1, 0.35)
	sb.set_border_width_all(2)
	p.add_theme_stylebox_override("panel", sb)
	var l := Label.new()
	l.text = text
	l.set_anchors_preset(Control.PRESET_FULL_RECT)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.add_theme_font_size_override("font_size", 22)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p.add_child(l)
	add_child(p)
	_buttons[id] = p


func _layout() -> void:
	var s := size
	var u := minf(s.x, s.y) / 720.0 * 1.0   # unité qui suit la taille de l'écran
	var big := 170.0 * u
	var mid := 130.0 * u
	var m := 28.0 * u
	_place("gaz", Rect2(s.x - big - m, s.y - big - m, big, big))
	_place("frein", Rect2(s.x - big - mid - m * 2.0, s.y - mid - m, mid, mid))
	_place("fam", Rect2(s.x - mid - m, s.y - big - mid - m * 2.0, mid, mid * 0.8))
	_place("cam", Rect2(s.x - 2.0 * (90.0 * u + m), m, 90.0 * u, 60.0 * u))
	_place("pause", Rect2(s.x - 90.0 * u - m, m, 90.0 * u, 60.0 * u))


func _place(id: String, r: Rect2) -> void:
	var p: Panel = _buttons[id]
	p.position = r.position
	p.size = r.size


func _button_at(pos: Vector2) -> String:
	for id in _buttons:
		var p: Panel = _buttons[id]
		if p.get_global_rect().grow(12.0).has_point(pos):
			return id
	return ""


func _unhandled_input(event: InputEvent) -> void:
	# Ce nœud tourne même en pause : c'est lui qui relance le jeu avec Échap.
	if event.is_action_pressed("pause"):
		pause_pressed.emit()


func _input(event: InputEvent) -> void:
	if not visible:
		return
	if event is InputEventScreenTouch:
		var t := event as InputEventScreenTouch
		if t.pressed:
			var id := _button_at(t.position)
			if id != "":
				_fingers[t.index] = id
				_press(id, true)
			elif t.position.x < size.x * 0.5 and _steer_finger == -1:
				_steer_finger = t.index
				_steer_origin = t.position.x
		else:
			if t.index == _steer_finger:
				_steer_finger = -1
				Controls.touch_steer = 0.0
			if _fingers.has(t.index):
				_press(_fingers[t.index], false)
				_fingers.erase(t.index)
	elif event is InputEventScreenDrag:
		var d := event as InputEventScreenDrag
		if d.index == _steer_finger:
			var v := (d.position.x - _steer_origin) / (size.x * STEER_RANGE)
			if absf(v) > 1.0:
				# l'origine suit le doigt : revenir en arrière redresse tout de suite
				_steer_origin = d.position.x - signf(v) * size.x * STEER_RANGE
				v = signf(v)
			Controls.touch_steer = v
		elif _fingers.has(d.index):
			# le doigt glisse d'un bouton à l'autre (ex. de GAZ à FREIN)
			var id := _button_at(d.position)
			if id != "" and id != _fingers[d.index] and id in ["gaz", "frein", "fam"]:
				_press(_fingers[d.index], false)
				_fingers[d.index] = id
				_press(id, true)


func _press(id: String, on: bool) -> void:
	var p: Panel = _buttons[id]
	p.modulate = Color(1.4, 1.4, 1.4) if on else Color.WHITE
	match id:
		"gaz":
			Controls.touch_throttle = on
		"frein":
			Controls.touch_brake = on
		"fam":
			Controls.touch_handbrake = on
		"cam":
			if on:
				camera_pressed.emit()
		"pause":
			if on:
				pause_pressed.emit()
