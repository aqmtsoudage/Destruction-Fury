class_name UiTheme
extends RefCounted
## Thème des menus (étape 6) : couleurs du jeu web (brun sombre, crème, orange),
## gros boutons faciles à toucher, et petites fonctions pour construire les écrans.

const INK := Color("f3ead8")       # texte
const SOFT := Color("d8c9ad")      # texte secondaire
const ORG := Color("ff6a13")       # orange du jeu
const BG := Color("2c2117")
const BG2 := Color("1c150f")
const LINE := Color("5a4632")

static var _theme: Theme
static var _title_font: Font


static func _box(bg: Color, border: Color, bw := 2, r := 12) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.border_color = border
	s.set_border_width_all(bw)
	s.set_corner_radius_all(r)
	s.content_margin_left = 14
	s.content_margin_right = 14
	s.content_margin_top = 8
	s.content_margin_bottom = 8
	return s


static func theme() -> Theme:
	if _theme:
		return _theme
	var t := Theme.new()
	t.default_font_size = 20
	t.set_color("font_color", "Label", INK)
	t.set_color("font_color", "Button", INK)
	t.set_color("font_hover_color", "Button", Color.WHITE)
	t.set_color("font_pressed_color", "Button", Color("1a0f05"))
	t.set_color("font_hover_pressed_color", "Button", Color("1a0f05"))
	t.set_color("font_focus_color", "Button", INK)
	t.set_color("font_disabled_color", "Button", Color(INK, 0.35))
	t.set_stylebox("normal", "Button", _box(Color("3a2d20"), Color(1, 1, 1, 0.12)))
	t.set_stylebox("hover", "Button", _box(Color("4a3826"), Color(ORG, 0.8)))
	t.set_stylebox("pressed", "Button", _box(ORG, ORG))
	t.set_stylebox("hover_pressed", "Button", _box(ORG.lightened(0.1), Color.WHITE))
	t.set_stylebox("disabled", "Button", _box(Color("2a2119"), Color(1, 1, 1, 0.05)))
	t.set_stylebox("focus", "Button", _box(Color(0, 0, 0, 0), Color(INK, 0.6), 2))
	t.set_stylebox("panel", "PanelContainer", _box(Color(BG2, 0.94), LINE, 2, 16))
	t.set_stylebox("normal", "LineEdit", _box(Color("120d09"), LINE))
	t.set_stylebox("focus", "LineEdit", _box(Color("120d09"), ORG))
	t.set_color("font_color", "LineEdit", INK)
	t.set_font_size("font_size", "LineEdit", 22)
	_theme = t
	return t


## Police des titres (grasse, condensée si disponible).
static func title_font() -> Font:
	if _title_font == null:
		var f := SystemFont.new()
		f.font_names = PackedStringArray(["Anton", "Impact", "Arial Black", "DejaVu Sans"])
		f.font_weight = 900
		_title_font = f
	return _title_font


static func label(text: String, size := 20, col := INK) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", col)
	return l


static func title(text: String, size := 40) -> Label:
	var l := label(text, size)
	l.add_theme_font_override("font", title_font())
	l.add_theme_color_override("font_shadow_color", ORG)
	l.add_theme_constant_override("shadow_offset_x", 3)
	l.add_theme_constant_override("shadow_offset_y", 3)
	return l


static func button(text: String, cb: Callable, size := 20, h := 46.0) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(0, h)
	b.add_theme_font_size_override("font_size", size)
	b.pressed.connect(cb)
	return b


## Bouton principal (orange).
static func cta(text: String, cb: Callable, size := 28, h := 60.0) -> Button:
	var b := button(text, cb, size, h)
	b.add_theme_font_override("font", title_font())
	b.add_theme_stylebox_override("normal", _box(ORG, ORG))
	b.add_theme_stylebox_override("hover", _box(ORG.lightened(0.12), Color.WHITE))
	b.add_theme_stylebox_override("disabled", _box(Color(ORG, 0.35), Color(ORG, 0.2)))
	b.add_theme_color_override("font_color", Color("1a0f05"))
	b.add_theme_color_override("font_hover_color", Color("1a0f05"))
	b.add_theme_color_override("font_focus_color", Color("1a0f05"))
	return b


## Pastille de couleur (choix de peinture, de casque).
static func swatch(col: Color, on: bool, locked: bool, cb: Callable) -> Button:
	var b := Button.new()
	b.custom_minimum_size = Vector2(38, 38)
	var s := _box(col, Color.WHITE if on else Color(0, 0, 0, 0.5), 3 if on else 2, 19)
	b.add_theme_stylebox_override("normal", s)
	b.add_theme_stylebox_override("hover", _box(col.lightened(0.12), ORG, 3, 19))
	b.add_theme_stylebox_override("pressed", s)
	if locked:
		b.text = "🔒"
		b.add_theme_font_size_override("font_size", 14)
	b.pressed.connect(cb)
	return b


static func row(parent: Control, text: String, content: Control) -> void:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 12)
	var l := label(text, 18, SOFT)
	l.custom_minimum_size = Vector2(130, 0)
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	h.add_child(l)
	content.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.add_child(content)
	parent.add_child(h)


static func flow() -> HFlowContainer:
	var f := HFlowContainer.new()
	f.add_theme_constant_override("h_separation", 6)
	f.add_theme_constant_override("v_separation", 6)
	return f
