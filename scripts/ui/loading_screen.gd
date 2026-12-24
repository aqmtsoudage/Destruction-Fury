class_name LoadingScreen
extends Control
## Écran de chargement : la voiture nº 17 (démarrage, réglages) ou l'arène choisie en plein écran, la plaque,
## puis le nom, la progression sur sa plaque et un conseil de conduite.

const TIPS := ["Un contact obligatoire toutes les 60 s : reste dans la mêlée.",
	"Propulsion : l'arrière décroche et craint les chocs arrière.",
	"Traction : elle élargit à pleins gaz et craint les chocs avant.",
	"Intégrale : elle accroche partout, pertes réparties.",
	"4x4 : fort dans la boue, moins vif sur goudron.",
	"Les zones goudronnées accrochent mieux, les bosses font décoller.",
	"Frein maintenu à l'arrêt : marche arrière.",
	"Bottes de paille et plots de chantier se percutent.",
	"Chaque véhicule détruit rapporte 50 ★."]

## Écrans de chargement affichés (les champs de texte du navigateur se cachent dessous).
static var active := 0
var _fill := 0.0
var _shown := 0.0
var _pct: Label
var _bar: Plaque
var _fade := -1.0
var _name: Label
var _tip: Label
var _logo: TextureRect
var _box: MarginContainer
var _arena := false
var _safe := Vector4.ZERO         # marges de sécurité du téléphone (Phone)


func _init(title: String, sub: String, startup := false, arena_kind := -1) -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	theme = UiTheme.theme()
	_arena = _add_arena(arena_kind)
	if not _arena:
		var art := KeyArt.new()
		art.name = "LoadingArt"
		art.drop = 0.4
		add_child(art)
	add_child(_shade())
	_logo = UiTheme.brand_logo(300.0)
	_logo.custom_minimum_size = Vector2.ZERO      # taille donnée par _layout
	add_child(_logo)
	_box = MarginContainer.new()
	_box.set_anchors_preset(Control.PRESET_FULL_RECT)
	_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_box)
	var v := VBoxContainer.new()
	v.alignment = BoxContainer.ALIGNMENT_END
	v.add_theme_constant_override("separation", 4)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_box.add_child(v)
	v.add_child(_text(title.to_upper(), 18, Color("ffb27a"), UiTheme.barlow_bold()))
	_name = _text(sub, 60, UiTheme.INK, UiTheme.anton_lh(60, 1.15))
	_name.visible = not startup and sub != ""
	v.add_child(_name)
	if _arena:
		var mi: Array = MainMenu.MAP_INFO.get(Arena.valid(arena_kind), ["", "", ""])
		v.add_child(_text("%s · %s" % [mi[1], mi[2]], 18, UiTheme.SOFT, UiTheme.barlow()))
	v.add_child(_gap(8))
	_bar = Plaque.new()
	_bar.corners = false
	_bar.add_theme_stylebox_override("panel", Plaque.style(Vector4(20, 9, 20, 9), 9))
	_bar.custom_minimum_size = Vector2(0, 32)
	_bar.draw.connect(_draw_bar)
	v.add_child(_bar)
	v.add_child(_gap(2))
	_pct = _text("Préparation de la scène…", 18, UiTheme.INK, UiTheme.barlow_bold())
	v.add_child(_pct)
	_tip = _text(TIPS[randi() % TIPS.size()], 18, UiTheme.SOFT, UiTheme.barlow())
	var tb := UiTheme.box(Color(0, 0, 0, 0), UiTheme.ORG, 0, 0, Vector4(14, 0, 0, 0))
	tb.border_width_left = 4
	_tip.add_theme_stylebox_override("normal", tb)
	v.add_child(_tip)
	resized.connect(_layout)
	_layout()


static func _text(t: String, fs: int, col: Color, font: Font) -> Label:
	var l := UiTheme.label(t, fs, col, font)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.6))
	l.add_theme_constant_override("shadow_offset_y", 2)
	return l


## Marges, logo et corps du nom selon la taille de l'écran.
func _layout() -> void:
	var s := size if size.x > 0.0 else Vector2(1280, 720)
	var m := clampf(s.x * 0.04, 20.0, 56.0)
	var mv := clampf(s.y * 0.04, 14.0, 36.0)
	_safe = Phone.margins()
	_box.add_theme_constant_override("margin_left", int(_safe.x + m))
	_box.add_theme_constant_override("margin_right", int(maxf(_safe.z + m, s.x - _safe.x - m - 1100.0)))
	_box.add_theme_constant_override("margin_top", int(_safe.y + mv))
	_box.add_theme_constant_override("margin_bottom", int(_safe.w + mv))
	var pw := minf(s.x * 0.62, 420.0) if s.x <= s.y else clampf(minf(s.x * 0.3, s.y * 0.46), 190.0, 420.0)
	_logo.visible = _arena or not KeyArt.shows_logo(s)
	_logo.size = Vector2(pw, UiTheme.logo_height(pw))
	_logo.position = Vector2(_safe.x + m, _safe.y + mv)
	var fs := int(clampf(s.x * 0.08, 38.0, 40.0 if s.y < 440.0 else 76.0))
	_name.add_theme_font_size_override("font_size", fs)
	_name.add_theme_font_override("font", UiTheme.anton_lh(fs, 1.15))
	_tip.visible = s.y >= 440.0


## Arène choisie en plein écran (aperçu de sa carte).
func _add_arena(arena_kind: int) -> bool:
	if arena_kind < 0:
		return false
	var path := "res://assets/ui/maps/%s.webp" % Arena.FILES[Arena.valid(arena_kind)]
	var tex: Texture2D = load(path) if ResourceLoader.exists(path, "Texture2D") else null
	if tex == null:
		return false
	var art := TextureRect.new()
	art.name = "LoadingArt"
	art.texture = tex
	art.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	art.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	art.mouse_filter = Control.MOUSE_FILTER_IGNORE
	art.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(art)
	return true


## Voile sombre en bas, sous le texte (et un peu en haut, sous le logo).
func _shade() -> TextureRect:
	var gr := Gradient.new()
	gr.offsets = PackedFloat32Array([0.0, 0.3, 0.62, 1.0])
	var k := 0.6 if _arena else 0.0
	gr.colors = PackedColorArray([Color(KeyArt.BG, k), Color(KeyArt.BG, 0.0), Color(KeyArt.BG, 0.7 if _arena else 0.35), Color(KeyArt.BG, 0.95)])
	var g := GradientTexture2D.new()
	g.width = 4
	g.height = 256
	g.fill_to = Vector2(0, 1)
	g.gradient = gr
	var t := TextureRect.new()
	t.texture = g
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.stretch_mode = TextureRect.STRETCH_SCALE
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	t.set_anchors_preset(Control.PRESET_FULL_RECT)
	return t


static func _gap(h: float) -> Control:
	var g := Control.new()
	g.custom_minimum_size = Vector2(0, h)
	g.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return g


## Progression en tirets orange, comme ceux de la plaque.
func _draw_bar() -> void:
	var w := (_bar.size.x - 40.0) * _shown
	var x := 0.0
	while x < w:
		_bar.draw_rect(Rect2(20.0 + x, 9.0, minf(20.0, w - x), _bar.size.y - 18.0), UiTheme.ORG)
		x += 25.0


## Progression de 0 à 1.
func set_progress(v: float) -> void:
	_fill = clampf(v, 0.0, 1.0)
	var pc := roundi(minf(0.99, _fill) * 100.0)
	_pct.text = "Prêt" if _fill >= 1.0 else "Préparation de la scène… %d %%" % pc
	if _fill >= 1.0:
		_shown = 1.0
	_bar.queue_redraw()


## Fin du chargement : fondu puis disparition.
func finish() -> void:
	set_progress(1.0)
	_fade = 0.0


func _process(dt: float) -> void:
	if Phone.app() and Phone.margins() != _safe:      # au lancement, les marges peuvent arriver après la première image
		_layout()
	if _shown < _fill:
		_shown = minf(_fill, _shown + dt * 4.0)
		_bar.queue_redraw()
	if _fade >= 0.0:
		# 0,25 s sur « Prêt », puis fondu de 0,45 s.
		_fade += dt
		if _fade > 0.25:
			modulate.a = maxf(0.0, 1.0 - (_fade - 0.25) / 0.45)
			mouse_filter = Control.MOUSE_FILTER_IGNORE
			if modulate.a <= 0.0:
				queue_free()


func _enter_tree() -> void:
	active += 1


func _exit_tree() -> void:
	active -= 1
