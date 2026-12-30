class_name FpsCounter
extends CanvasLayer
## Compteur caché (cinq appuis sur le titre « Paramètres », comme le jeu web) : images par seconde, résolution de l'image 3D,
## dessins et triangles d'une image, ombres comprises. Le choix est gardé (préférence « fps »).

static var _taps: Array[int] = []

var _l: Label
var _n := 0
var _t0 := 0


## Pose le compteur dans la scène s'il est demandé.
static func attach(main: Node) -> void:
	var c := main.get_node_or_null("CompteurImages")
	var on := bool(SaveGame.pref("fps"))
	if on and c == null:
		main.add_child(FpsCounter.new())
	elif not on and c != null:
		c.queue_free()


## Un appui sur le titre : cinq en 3 s montrent ou cachent le compteur.
static func tap(main: Node) -> void:
	var t := Time.get_ticks_msec()
	_taps = _taps.filter(func(q: int) -> bool: return t - q < 3000)
	_taps.append(t)
	if _taps.size() < 5:
		return
	_taps.clear()
	SaveGame.set_pref("fps", not bool(SaveGame.pref("fps")))
	attach(main)


func _init() -> void:
	name = "CompteurImages"
	layer = 60
	process_mode = Node.PROCESS_MODE_ALWAYS


func _ready() -> void:
	_l = UiTheme.label("…", 14, UiTheme.INK, UiTheme.barlow_bold())
	var bg := StyleBoxFlat.new()
	bg.bg_color = Color(0.0, 0.0, 0.0, 0.67)
	bg.set_corner_radius_all(6)
	bg.set_content_margin_all(3)
	bg.content_margin_left = 7
	bg.content_margin_right = 7
	_l.add_theme_stylebox_override("normal", bg)
	_l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_l)
	_l.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT, Control.PRESET_MODE_MINSIZE, 6)
	_l.grow_vertical = Control.GROW_DIRECTION_BEGIN
	var m := Phone.margins()
	_l.position += Vector2(m.x, -m.w)
	_t0 = Time.get_ticks_usec()


func _process(_dt: float) -> void:
	_n += 1
	var t := (Time.get_ticks_usec() - _t0) * 1e-6
	if t < 0.5:
		return
	var vp := get_viewport()
	var s := Vector2(vp.get_window().size) * vp.scaling_3d_scale
	_l.text = "%d img/s · %d×%d · %d dessins · %d k triangles" % [roundi(_n / t), int(s.x), int(s.y),
		int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)), roundi(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME) / 1000.0)]
	_n = 0
	_t0 = Time.get_ticks_usec()
