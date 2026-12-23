class_name Plaque
extends PanelContainer
## Plaque de course de la charte (fond noir, filet crème, quatre vis, tirets orange), comme le logo :
## titres des écrans du menu et barre de progression du chargement.

const CREAM := Color("efe0bd")
const BLACK := Color("0b0907")

## Vis aux quatre coins (titres) ou une de chaque côté (barre).
var corners := true


static func style(pad := Vector4(18, 3, 18, 5), r := 10) -> StyleBoxFlat:
	var s := UiTheme.box(BLACK, CREAM, 3, r, pad)
	s.shadow_color = Color(0, 0, 0, 0.55)
	s.shadow_size = 5
	s.shadow_offset = Vector2(0, 3)
	return s


## Titre d'écran sur sa plaque, entre deux tirets orange.
static func title(text: String, fs := 28, small := false, dashes := true) -> Plaque:
	var p := Plaque.new()
	p.add_theme_stylebox_override("panel", style(Vector4(13, 3, 13, 4)) if small else style())
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var h := HBoxContainer.new()
	h.alignment = BoxContainer.ALIGNMENT_CENTER
	h.add_theme_constant_override("separation", 8 if small else 12)
	if dashes:
		h.add_child(_dash())
	h.add_child(UiTheme.label(text.to_upper(), fs, Color("f6e7c4"), UiTheme.anton_lh(fs, 1.2)))
	if dashes:
		h.add_child(_dash())
	p.add_child(h)
	return p


static func _dash() -> ColorRect:
	var d := ColorRect.new()
	d.color = UiTheme.ORG
	d.custom_minimum_size = Vector2(16, 6)
	d.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	d.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return d


static func screw(ci: CanvasItem, c: Vector2) -> void:
	ci.draw_circle(c, 3.0, Color("5d543f"), true, -1.0, true)
	ci.draw_circle(c, 1.5, Color("cfc3a6"), true, -1.0, true)


func _draw() -> void:
	if corners:
		for c in [Vector2(8, 8), Vector2(size.x - 8, 8), Vector2(8, size.y - 8), Vector2(size.x - 8, size.y - 8)]:
			screw(self, c)
	else:
		screw(self, Vector2(10, size.y * 0.5))
		screw(self, Vector2(size.x - 10, size.y * 0.5))
