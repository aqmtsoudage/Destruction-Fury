class_name Shout
extends Control
## Texte avec plusieurs ombres pleines décalées (text-shadow du jeu web, ex. « 3px 3px 0 orange,
## 6px 6px 0 #0009 ») : titres du menu, gros texte au centre de l'écran.
## Le texte peut être fait de morceaux de couleurs différentes (parts).

var font: Font
var font_size := 30
var color := UiTheme.INK
## Ombres : [[décalage, couleur], ...], dessinées de la dernière à la première.
var shadows: Array = []
## Morceaux : [[texte, couleur, ombres (ou null : celles du texte)], ...]. Vide : text.
var parts: Array = []
var text := "":
	set(v):
		text = v
		update_minimum_size()
		queue_redraw()
var align := HORIZONTAL_ALIGNMENT_LEFT


static func make(p_text: String, size: int, col: Color, p_shadows: Array, p_font: Font = null) -> Shout:
	var s := Shout.new()
	s.font = p_font if p_font else UiTheme.anton()
	s.font_size = size
	s.color = col
	s.shadows = p_shadows
	s.text = p_text
	s.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return s


func _parts() -> Array:
	return parts if not parts.is_empty() else [[text, color, null]]


func _get_minimum_size() -> Vector2:
	if font == null:
		return Vector2.ZERO
	var w := 0.0
	for p in _parts():
		w += font.get_string_size(p[0], HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x
	var ext := Vector2.ZERO
	for s in shadows:
		ext = ext.max(s[0])
	return Vector2(w, font.get_height(font_size)) + ext


func _draw() -> void:
	if font == null:
		return
	var w := 0.0
	for p in _parts():
		w += font.get_string_size(p[0], HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x
	var x0 := 0.0
	if align == HORIZONTAL_ALIGNMENT_CENTER:
		x0 = (size.x - w) * 0.5
	elif align == HORIZONTAL_ALIGNMENT_RIGHT:
		x0 = size.x - w
	var base := font.get_ascent(font_size)
	# Toutes les ombres d'abord (de la plus éloignée à la plus proche), puis le texte.
	var all_sh: Array = []
	for p in _parts():
		var sh: Array = p[2] if p[2] != null else shadows
		if sh.size() > all_sh.size():
			all_sh = sh
	for si in range(all_sh.size() - 1, -1, -1):
		var x := x0
		for p in _parts():
			var sh: Array = p[2] if p[2] != null else shadows
			var tw := font.get_string_size(p[0], HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x
			if si < sh.size():
				var o: Vector2 = sh[si][0]
				draw_string(font, Vector2(x, base) + o, p[0], HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, sh[si][1])
			x += tw
	var x := x0
	for p in _parts():
		draw_string(font, Vector2(x, base), p[0], HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, p[1])
		x += font.get_string_size(p[0], HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x
