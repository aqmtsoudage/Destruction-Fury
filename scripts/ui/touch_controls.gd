class_name TouchControls
extends Control
## Commandes tactiles du jeu web (#ctrl) :
## - moitié gauche de l'écran (sous les 96 premiers pixels) : poser le pouce puis glisser ;
##   56 px = braquage maximal ; un anneau et un bouton suivent le pouce ;
##   l'indice « Glisse pour braquer » s'efface au premier toucher ;
## - à droite, pédales en tôle larmée : GAZ (bord orange), Frein (maintenu : marche arrière),
##   Frein à main au-dessus du frein, et OBJET (rose, mode Nawak) au-dessus du GAZ ;
## - tout autre doigt posé hors des pédales et des boutons du haut (96 px) fait tourner la caméra
##   autour de la voiture, ou la tête du pilote en vue cockpit (CarCamera.orbit_drag) : à droite, ou un second doigt
##   à gauche ; l'indice « Glisse pour regarder » s'efface au premier toucher.
## Plusieurs doigts à la fois sont gérés (braquer + accélérer + regarder). Cachées quand on joue au clavier.

const STEER_PX := 56.0

## Pixels « CSS » par pixel d'interface (navigateur, petit écran : voir Main.web_scale).
## Les commandes gardent leur taille du jeu web (pouce) même quand l'interface est réduite.
static var ui_k := 1.0

## Indice de braquage déjà effacé (une fois par lancement du jeu, comme le jeu web).
static var hint_gone := false
## Le même pour l'indice de la caméra.
static var look_gone := false

var nawak := false
var item_on := false:
	set(v):
		if item_on != v:
			item_on = v
			if _pedals.has("item"):
				(_pedals["item"] as Control).modulate.a = 1.0 if v else 0.45

var _steer_finger := -1
var _steer_x0 := 0.0
var _look_finger := -1      # doigt qui tourne la caméra autour de la voiture
var _fingers := {}          # index du doigt -> nom de la pédale
var _pedals := {}           # nom -> Pedal
var _ring: Control
var _hint: Control
var _hint2: Control         # indice de la caméra
var _ring_a := 0.0


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	get_viewport().size_changed.connect(_fit)
	_fit()
	_ring = Ring.new()
	_ring.modulate.a = 0.0
	add_child(_ring)
	_hint = Hint.new()
	_hint.modulate.a = 0.0 if hint_gone else 1.0
	add_child(_hint)
	_hint2 = LookHint.new()
	_hint2.modulate.a = 0.0 if look_gone else 1.0
	add_child(_hint2)
	_add_pedal("hb", ["Frein à main"], 14, Vector4(120, 130, 86, 46), Color(1, 1, 1, 0.22))
	_add_pedal("brk", ["Frein", "maintenu : arrière"], 17, Vector4(120, 18, 86, 100), Color(1, 1, 1, 0.22))
	_add_pedal("gas", ["GAZ"], 17, Vector4(16, 18, 94, 136), UiTheme.ORG)
	_add_pedal("item", ["OBJET"], 18, Vector4(16, 166, 94, 58), UiTheme.NAWAK)
	(_pedals["item"] as Control).visible = nawak
	(_pedals["item"] as Control).modulate.a = 1.0 if item_on else 0.45
	resized.connect(_layout)
	_layout()


## Pédale : r = (droite, bas, largeur, hauteur) en px, comme le CSS du jeu web.
func _add_pedal(id: String, lines: Array, fs: int, r: Vector4, border: Color) -> void:
	var p := Pedal.new()
	p.lines = lines
	p.fs = fs
	p.border = border
	p.size = Vector2(r.z, r.w)
	p.set_meta("rb", Vector2(r.x, r.y))
	add_child(p)
	_pedals[id] = p


## Occupe tout le HUD (l'écran moins les marges de sécurité, Phone), à l'échelle 1 / ui_k (unités = pixels « CSS »).
func _fit() -> void:
	var k := ui_k
	scale = Vector2.ONE / k
	position = Vector2.ZERO
	var m := Phone.margins()
	size = (get_viewport().get_visible_rect().size - Vector2(m.x + m.z, m.y + m.w)) * k


func _layout() -> void:
	var s := size
	for id in _pedals:
		var p: Pedal = _pedals[id]
		var rb: Vector2 = p.get_meta("rb")
		p.position = Vector2(s.x - rb.x - p.size.x, s.y - rb.y - p.size.y)
	_hint.position = Vector2(22, s.y - 20 - 46)
	# À gauche des pédales, ou au-dessus en portrait (#lkhint du jeu web).
	_hint2.position = s - _hint2.size - (Vector2(54, 240) if s.y > s.x else Vector2(222, 104))


func _process(dt: float) -> void:
	var want := 1.0 if _steer_finger != -1 else 0.0
	_ring_a = move_toward(_ring_a, want, dt / 0.12)
	_ring.modulate.a = _ring_a
	if hint_gone and _hint.modulate.a > 0.0:
		_hint.modulate.a = maxf(0.0, _hint.modulate.a - dt / 0.4)
	if look_gone and _hint2.modulate.a > 0.0:
		_hint2.modulate.a = maxf(0.0, _hint2.modulate.a - dt / 0.4)


func _pedal_at(pos: Vector2) -> String:
	for id in ["item", "gas", "brk", "hb"]:
		var p: Pedal = _pedals[id]
		if p.visible and Rect2(p.position, p.size).has_point(pos):
			return id
	return ""


func _input(event: InputEvent) -> void:
	if not is_visible_in_tree():
		return
	if event is InputEventScreenTouch:
		var t := (event as InputEventScreenTouch).xformed_by(get_global_transform_with_canvas().affine_inverse()) as InputEventScreenTouch
		if t.pressed:
			var id := _pedal_at(t.position)
			if id != "":
				_fingers[t.index] = id
				_press(id, true)
			elif t.position.x < size.x * 0.5 and t.position.y > 96.0 and _steer_finger == -1:
				_steer_finger = t.index
				_steer_x0 = t.position.x
				_ring.position = t.position - _ring.size * 0.5
				(_ring as Ring).knob = 0.0
				Controls.touch_steer = 0.0
				if not hint_gone:
					hint_gone = true
			elif t.position.y > 96.0 and _look_finger == -1 and not get_tree().paused:
				_look_finger = t.index
				look_gone = true
				_orbit_hold(true)
		else:
			if t.index == _steer_finger:
				_steer_finger = -1
				Controls.touch_steer = 0.0
				(_ring as Ring).knob = 0.0
			if t.index == _look_finger:
				_look_finger = -1
				_orbit_hold(false)
			if _fingers.has(t.index):
				_press(_fingers[t.index], false)
				_fingers.erase(t.index)
	elif event is InputEventScreenDrag:
		var d := (event as InputEventScreenDrag).xformed_by(get_global_transform_with_canvas().affine_inverse()) as InputEventScreenDrag
		if d.index == _steer_finger:
			var v := clampf((d.position.x - _steer_x0) / STEER_PX, -1.0, 1.0)
			Controls.touch_steer = v
			(_ring as Ring).knob = v
		elif d.index == _look_finger and CarCamera.inst and is_instance_valid(CarCamera.inst):
			CarCamera.inst.orbit_drag(d.relative / size)      # part de l'écran parcourue, quelle que soit sa définition


func _orbit_hold(on: bool) -> void:
	if CarCamera.inst and is_instance_valid(CarCamera.inst):
		CarCamera.inst.orbit_hold(on)


func _press(id: String, on: bool) -> void:
	var p: Pedal = _pedals[id]
	p.on = on
	match id:
		"gas":
			Controls.touch_throttle = on
		"brk":
			Controls.touch_brake = on
		"hb":
			Controls.touch_handbrake = on
		"item":
			if on:
				Controls.touch_use = true


## Lâche tout (pause, résultats, commandes cachées).
func release() -> void:
	_steer_finger = -1
	_look_finger = -1
	_orbit_hold(false)
	for f in _fingers:
		(_pedals[_fingers[f]] as Pedal).on = false
	_fingers.clear()
	(_ring as Ring).knob = 0.0
	Controls.release_touch()


# ================================================================ dessins

## Pédale en tôle larmée (repeating-linear-gradient 45° #3b3733 / #2b2824 tous les 6 px).
class Pedal extends Control:
	var lines: Array = []
	var fs := 17
	var border := Color(1, 1, 1, 0.22)
	var on := false:
		set(v):
			on = v
			modulate = Color(1.45, 1.45, 1.45, modulate.a) if v else Color(1, 1, 1, modulate.a)
			queue_redraw()
	var _tex: ImageTexture

	func _ready() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _make_tex() -> void:
		var w := int(size.x)
		var h := int(size.y)
		var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
		var c1 := Color("3b3733")
		var c2 := Color("2b2824")
		# Ligne du dégradé à 45° (vers le haut à droite), centrée sur la pédale.
		var dir := Vector2(0.70710678, -0.70710678)
		var ln := absf(w * dir.x) + absf(h * dir.y)
		var start := Vector2(w, h) * 0.5 - dir * ln * 0.5
		var r := 14.0
		for y in h:
			for x in w:
				var p := Vector2(x + 0.5, y + 0.5)
				var t := fposmod((p - start).dot(dir), 12.0)
				var c := c1 if t < 6.0 else c2
				# Coins arrondis (14 px).
				var q := Vector2(maxf(absf(p.x - w * 0.5) - (w * 0.5 - r), 0.0), maxf(absf(p.y - h * 0.5) - (h * 0.5 - r), 0.0))
				c.a = clampf(r - q.length() + 0.5, 0.0, 1.0)
				img.set_pixel(x, y, c)
		_tex = ImageTexture.create_from_image(img)

	func _draw() -> void:
		if _tex == null:
			_make_tex()
		var dy := 3.0 if on else 0.0
		# Ombre portée pleine (0 5px 0 #000a, 0 2px 0 appuyée).
		draw_colored_polygon(UiBox.outline(Rect2(Vector2(0, dy + (2.0 if on else 5.0)), size), 14.0), Color(0, 0, 0, 0.67))
		draw_texture(_tex, Vector2(0, dy))
		var o := UiBox.outline(Rect2(Vector2(1, 1 + dy), size - Vector2(2, 2)), 13.0)
		o.append(o[0])
		draw_polyline(o, border, 2.0, true)
		draw_line(Vector2(14, 2.5 + dy), Vector2(size.x - 14, 2.5 + dy), Color(1, 1, 1, 0.2), 1.0)
		var f := UiTheme.barlow_bold()
		var f2 := UiTheme.barlow()
		var hs: Array = []
		for i in lines.size():
			var s: int = fs if i == 0 else 12
			hs.append(s * 1.05)
		var th := 0.0
		for v in hs:
			th += v
		var y := (size.y - th) * 0.5 + dy
		for i in lines.size():
			var s: int = fs if i == 0 else 12
			var font: Font = f if i == 0 else f2
			var tw := font.get_string_size(lines[i], HORIZONTAL_ALIGNMENT_LEFT, -1, s).x
			var base: float = y + (float(hs[i]) - font.get_height(s)) * 0.5 + font.get_ascent(s)
			var col := UiTheme.INK if i == 0 else Color(UiTheme.INK, 0.85)
			draw_string(font, Vector2((size.x - tw) * 0.5, base + 1.0), lines[i], HORIZONTAL_ALIGNMENT_LEFT, -1, s, Color(0, 0, 0, 0.8))
			draw_string(font, Vector2((size.x - tw) * 0.5, base), lines[i], HORIZONTAL_ALIGNMENT_LEFT, -1, s, col)
			y += hs[i]


## Anneau de braquage (#ring, 128 px) et son bouton (#knob, 56 px, décalé de 46 px au maximum).
class Ring extends Control:
	var knob := 0.0:
		set(v):
			knob = v
			queue_redraw()

	func _ready() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		size = Vector2(128, 128)

	func _draw() -> void:
		var c := Vector2(64, 64)
		# Fond : transparent jusqu'à 52 % puis assombri vers le bord (radial-gradient).
		for i in 8:
			var r := lerpf(47.0, 63.0, i / 7.0)
			draw_arc(c, r, 0.0, TAU, 48, Color(0, 0, 0, 0.018 * (i + 1)), 2.2, true)
		draw_arc(c, 63.0, 0.0, TAU, 64, Color(1, 1, 1, 0.27), 2.0, true)
		draw_line(Vector2(8, 64), Vector2(120, 64), Color(1, 1, 1, 0.19), 2.0)
		var k := c + Vector2(knob * 46.0, 0.0)
		for i in 4:
			draw_circle(k + Vector2(0, 3), 28.0 + i * 1.6, Color(0, 0, 0, 0.12))
		draw_circle(k, 28.0, Color(UiTheme.INK, 0.85), true, -1.0, true)


## Indice « Glisse pour braquer » (#sthint).
class Hint extends Control:
	func _ready() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		size = Vector2(200, 46)

	func _draw() -> void:
		var col := Color(UiTheme.INK, 0.69)
		var k := 46.0 / 48.0
		draw_arc(Vector2(24, 24) * k, 19.0 * k, 0.0, TAU, 40, col, 3.0 * k, true)
		draw_arc(Vector2(24, 24) * k, 5.0 * k, 0.0, TAU, 20, col, 3.0 * k, true)
		draw_line(Vector2(5, 22) * k, Vector2(19, 22) * k, col, 3.0 * k, true)
		draw_line(Vector2(29, 22) * k, Vector2(43, 22) * k, col, 3.0 * k, true)
		draw_line(Vector2(24, 29) * k, Vector2(24, 43) * k, col, 3.0 * k, true)
		var f := UiTheme.barlow_bold()
		draw_string(f, Vector2(54, 23 + f.get_ascent(15) * 0.5 - 1), "Glisse pour braquer", HORIZONTAL_ALIGNMENT_LEFT, -1, 15, col)


## Indice « Glisse pour regarder » (#lkhint) : un œil au-dessus du texte.
class LookHint extends Control:
	func _ready() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		size = Vector2(124, 64)

	func _draw() -> void:
		var col := Color(UiTheme.INK, 0.69)
		var k := 46.0 / 48.0
		var o := Vector2(size.x * 0.5, 23.0)
		# Paupières : deux courbes de Bézier (Q) du dessin web, de (4, 24) à (44, 24) par (24, 2) et (24, 46).
		var eye := PackedVector2Array()
		for i in 33:
			var t := fmod(i / 16.0, 1.0) if i < 32 else 0.0
			var up := i < 16 or i == 32
			var x := lerpf(-20.0, 20.0, t) if up else lerpf(20.0, -20.0, t)
			eye.append(o + Vector2(x, (-44.0 if up else 44.0) * t * (1.0 - t)) * k)
		draw_polyline(eye, col, 3.0 * k, true)
		draw_arc(o, 6.0 * k, 0.0, TAU, 24, col, 3.0 * k, true)
		var f := UiTheme.barlow_bold()
		var s := "Glisse pour regarder"
		var w := f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, 15).x
		draw_string(f, Vector2((size.x - w) * 0.5, 46.0 + f.get_ascent(15)), s, HORIZONTAL_ALIGNMENT_LEFT, -1, 15, col)
